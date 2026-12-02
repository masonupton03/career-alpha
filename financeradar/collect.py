"""Collects complete snapshots from every enabled source."""

import json
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

from . import SCHEMA_VERSION, snapshot
from .adapters import ADAPTERS, SchemaError
from .http import AccessRefused, Client, FetchError, stamp, utcnow

# After this many refusals in a row on one platform, the rest of it is skipped.
REFUSALS_BEFORE_SKIP = 2


class CollectionError(Exception):
    pass


class IncompleteCollection(CollectionError):
    pass


class DuplicatePagination(CollectionError):
    pass


class SuspiciousResult(CollectionError):
    pass


@dataclass
class Result:
    source: str
    ok: bool
    count: int = 0
    requests: int = 0
    passes: int = 0
    response_bytes: int = 0
    stored_bytes: int = 0
    seconds: float = 0.0
    error: str = ""


def collect_source(source, client):
    """Fetch every page. Returns (pages, postings, passes) or raises."""
    adapter = ADAPTERS[source.ats]
    pages, parsed = [], []

    def get(offset, number):
        url, body = adapter.request(source, offset)
        text, data, meta = client.fetch(source, url, body)
        page = adapter.parse(data)
        pages.append({"pass": number, "offset": offset, **meta, "body": text})
        parsed.append((data, meta["fetched_at"]))
        ids = [adapter.normalize(i, source.params, source.url_template, meta["fetched_at"]).source_id
               for i in page.items]
        return page, ids

    def check_size(total):
        if source.total_cap and total >= source.total_cap:
            raise CollectionError(f"reported total {total} is at the platform cap; narrow the search term")
        if total > source.max_postings and not source.search_term:
            raise CollectionError(f"{total} postings exceed {source.max_postings}; configure a search term")

    def merged():
        return snapshot.merge_pages(adapter, source.params, source.url_template, parsed)

    if source.pagination == "none":
        page, ids = get(0, 1)
        check_size(page.total if page.total is not None else len(ids))
        if len(ids) != len(set(ids)):
            raise DuplicatePagination("response repeats posting identifiers")
        if page.total is not None and page.total != len(ids):
            raise IncompleteCollection(f"response holds {len(ids)} postings but reports {page.total}")
        return pages, merged(), 1

    reason = ""
    for number in range(1, source.max_passes + 1):
        first, ids = get(0, number)
        total = first.total
        check_size(total)
        totals, previous, offset = {total}, ids, source.page_size
        if total and not ids:
            raise IncompleteCollection(f"first page is empty but {total} postings are reported")
        while offset < total:
            page, ids = get(offset, number)
            if ids and ids == previous:
                raise DuplicatePagination(f"page at offset {offset} repeats the previous page")
            if not ids:
                reason = f"empty page at offset {offset} of {total}"
                break
            if not adapter.total_on_first_page_only:
                totals.add(page.total)
            previous, offset = ids, offset + source.page_size
        else:
            if adapter.total_on_first_page_only and total > source.page_size:
                totals.add(get(0, number)[0].total)  # closing check for drift
            found = len(merged())
            if number == 1:
                if len(totals) == 1 and found == total:
                    return pages, merged(), number
                reason = f"totals seen {sorted(totals)}, unique postings {found}"
            # Later passes accumulate: anything skipped by a shifting page turns up again.
            elif found >= total:
                return pages, merged(), number
            else:
                reason = f"unique postings {found} below reported total {total}"
    raise IncompleteCollection(f"incomplete after {source.max_passes} passes: {reason}")


def previous_count(raw_dir, source_id):
    """Posting count of the most recent stored snapshot, or None."""
    for directory in reversed(snapshot.dated_directories(raw_dir)):
        path = snapshot.snapshot_path(raw_dir, directory.name, source_id)
        if path.exists():
            return snapshot.read(path)["posting_count"]
    return None


def check_plausible(source, count, previous):
    if previous is None:
        return
    if count == 0 and previous >= source.zero_guard_floor:
        raise SuspiciousResult(f"zero postings after {previous}; rejected")
    if previous >= source.drop_guard_floor and count < previous * source.drop_guard_ratio:
        raise SuspiciousResult(f"count fell from {previous} to {count}; rejected")


def collect_one(source, client, raw_dir, staging, run_date, accept_drop):
    started, requests_before = time.monotonic(), client.request_count
    result = Result(source.id, False)
    captured_at = stamp(client.clock())
    try:
        previous = previous_count(raw_dir, source.id)
        pages, postings, passes = collect_source(source, client)
        if source.id not in accept_drop:
            check_plausible(source, len(postings), previous)
        document = {
            "schema_version": SCHEMA_VERSION, "source": source.id, "employer": source.employer,
            "ats": source.ats, "params": source.params, "url_template": source.url_template,
            "search_term": source.search_term, "run_date": run_date, "captured_at": captured_at,
            "finished_at": stamp(client.clock()), "complete": True, "passes": passes,
            "posting_count": len(postings), "pages": pages,
        }
        encoded = snapshot.encode(document)
        snapshot.atomic_write(staging / f"{source.id}{snapshot.SUFFIX}", encoded)
        result.ok, result.count, result.passes = True, len(postings), passes
        result.response_bytes = sum(len(p["body"].encode("utf-8")) for p in pages)
        result.stored_bytes = len(encoded)
    except (FetchError, SchemaError, CollectionError, snapshot.SnapshotError) as exc:
        result.error = f"{type(exc).__name__}: {exc}"
    except Exception as exc:  # one broken source must never end the run
        result.error = f"unexpected {type(exc).__name__}: {exc}"
    result.requests = client.request_count - requests_before
    result.seconds = round(time.monotonic() - started, 1)
    return result


def collect_group(sources, client_factory, log, *args):
    client, refusals, results = client_factory(), 0, []
    for source in sources:
        if refusals >= REFUSALS_BEFORE_SKIP:
            result = Result(source.id, False, error="skipped: platform refused earlier requests")
        else:
            result = collect_one(source, client, *args)
            refusals = refusals + 1 if result.error.startswith(AccessRefused.__name__) else 0
        log(f"{'ok  ' if result.ok else 'FAIL'} {source.id:16} {result.count:6} postings "
            f"{result.requests:4} requests {result.seconds:7.1f}s {result.error}")
        results.append(result)
    return results


def publish(staging, day_dir, replaced_ids):
    """Move staged snapshots into the day folder.

    With replaced_ids=None the whole day is replaced; otherwise only those sources are.
    """
    if replaced_ids is not None and day_dir.exists():
        for path in snapshot.snapshot_files(day_dir):
            if path.name.removesuffix(snapshot.SUFFIX) not in replaced_ids:
                shutil.copy2(path, staging / path.name)
    retired = day_dir.with_name(f".retired-{day_dir.name}")
    shutil.rmtree(retired, ignore_errors=True)
    if day_dir.exists():
        day_dir.rename(retired)
    if snapshot.snapshot_files(staging):
        staging.rename(day_dir)
    else:
        shutil.rmtree(staging)
    shutil.rmtree(retired, ignore_errors=True)


def collect(config, data_dir, only=None, accept_drop=(), client_factory=Client, clock=utcnow, log=print):
    """Run one collection for the current UTC date and return a report."""
    started_at, started = clock(), time.monotonic()
    run_date = stamp(started_at)[:10]
    raw_dir = Path(data_dir) / "raw"
    later = [d for d in snapshot.raw_dates(raw_dir) if d > run_date]
    if later:
        raise CollectionError(f"snapshots dated after today exist ({later[-1]}); check the system clock")

    sources = [s for s in config.enabled if only is None or s.id in only]
    unknown = set(only or ()) - {s.id for s in sources}
    if unknown:
        raise CollectionError(f"not enabled sources: {sorted(unknown)}")

    staging = raw_dir / f".staging-{run_date}"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)

    groups = {}
    for source in sources:
        groups.setdefault(source.ats, []).append(source)
    try:
        with ThreadPoolExecutor(max_workers=max(1, len(groups))) as pool:
            futures = [pool.submit(collect_group, group, client_factory, log,
                                   raw_dir, staging, run_date, set(accept_drop))
                       for group in groups.values()]
            by_id = {r.source: r for f in futures for r in f.result()}
        publish(staging, raw_dir / run_date, None if only is None else set(only))
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    results = [by_id[s.id] for s in sources]
    return {
        "run_date": run_date, "started_at": stamp(started_at), "finished_at": stamp(clock()),
        "runtime_seconds": round(time.monotonic() - started, 1),
        "requests": sum(r.requests for r in results),
        "response_bytes": sum(r.response_bytes for r in results),
        "stored_bytes": sum(r.stored_bytes for r in results),
        "succeeded": sum(r.ok for r in results), "attempted": len(results),
        "sources": [asdict(r) for r in results],
    }


def write_report(report, path):
    snapshot.atomic_write(path, (json.dumps(report, indent=2) + "\n").encode("utf-8"))
