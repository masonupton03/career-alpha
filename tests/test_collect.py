import gzip
import json

import pytest

from financeradar import collect, snapshot

from helpers import Response, board, greenhouse, page, paged, run

ACME = greenhouse("acme")
API = "https://api.test/acme"
PAGED = paged()


def url(offset):
    return f"https://api.test/paged?start={offset}"


def stored(tmp_path, day, source_id):
    return snapshot.read(snapshot.snapshot_path(tmp_path / "raw", day, source_id))


def result(report, source_id):
    return next(r for r in report["sources"] if r["source"] == source_id)


def only_result(tmp_path, routes, source=PAGED):
    report = run(tmp_path, "2026-01-01", [source], routes)
    return report["sources"][0]


def test_snapshot_preserves_every_page_and_metadata(tmp_path):
    routes = {url(0): page(3, 1, 2), url(2): page(3, 3)}
    outcome = only_result(tmp_path, routes)
    assert outcome["ok"] and outcome["count"] == 3 and outcome["requests"] == 2
    data = stored(tmp_path, "2026-01-01", "paged")
    assert [json.loads(p["body"]) for p in data["pages"]] == [page(3, 1, 2), page(3, 3)]
    assert data["captured_at"] == "2026-01-01T12:00:00Z"
    assert data["pages"][1]["request"] == {"method": "GET", "url": url(2), "body": None}
    assert not list((tmp_path / "raw").glob(".*"))


def test_postings_outside_the_target_role_are_kept(tmp_path):
    run(tmp_path, "2026-01-01", [ACME], {API: board((1, "Line Cook"), (2, "Credit Analyst"))})
    assert stored(tmp_path, "2026-01-01", "acme")["posting_count"] == 2


def test_valid_empty_board_differs_from_failure(tmp_path):
    other = greenhouse("other")
    report = run(tmp_path, "2026-01-01", [ACME, other],
                 {API: board(), "https://api.test/other": Response(500)})
    assert result(report, "acme")["ok"] and result(report, "acme")["count"] == 0
    assert not result(report, "other")["ok"]
    assert stored(tmp_path, "2026-01-01", "acme")["posting_count"] == 0
    assert not snapshot.snapshot_path(tmp_path / "raw", "2026-01-01", "other").exists()


@pytest.mark.parametrize("routes, error", [
    ({url(0): page(4, 1, 2), url(2): Response(500)}, "FetchError"),
    ({url(0): page(4, 1, 2), url(2): Response(429)}, "AccessRefused"),
    ({url(0): page(4, 1, 2), url(2): Response(200, "nope")}, "MalformedResponse"),
    ({url(0): page(4, 1, 2), url(2): {"data": {}}}, "SchemaError"),
    ({url(0): page(4, 1, 2), url(2): page(4)}, "IncompleteCollection"),
    ({url(0): page(4, 1, 2), url(2): page(4, 1, 2)}, "DuplicatePagination"),
    ({url(0): page(4, 1, 2), url(2): page(4, 2, 3)}, "IncompleteCollection"),
])
def test_partial_collections_are_never_published(tmp_path, routes, error):
    outcome = only_result(tmp_path, routes)
    assert not outcome["ok"] and outcome["error"].startswith(error), outcome["error"]
    assert snapshot.raw_dates(tmp_path / "raw") == []


def test_a_shifted_page_is_recovered_by_another_pass(tmp_path):
    routes = {url(0): [page(4, 1, 2), page(4, 1, 2)], url(2): [page(4, 2, 3), page(4, 3, 4)]}
    outcome = only_result(tmp_path, routes)
    assert outcome["ok"] and outcome["count"] == 4 and outcome["passes"] == 2


def test_a_changing_total_forces_another_pass(tmp_path):
    routes = {url(0): [page(4, 1, 2), page(3, 2, 3)], url(2): [page(3, 3, 4), page(3, 4)]}
    outcome = only_result(tmp_path, routes)
    assert outcome["ok"] and outcome["passes"] == 2


def test_oversized_board_requires_a_search_term(tmp_path):
    outcome = only_result(tmp_path, {url(0): page(6000, 1, 2)})
    assert "search term" in outcome["error"]


def test_total_at_platform_cap_is_rejected(tmp_path):
    source = paged(total_cap=10000, search_term="finance")
    outcome = only_result(tmp_path, {url(0): page(10000, 1, 2)}, source)
    assert "cap" in outcome["error"]


def test_workday_style_total_only_on_first_page(tmp_path):
    source = paged("wd", ats="workday", method="POST", params={"tenant": "wd"},
                   endpoint="https://api.test/{tenant}", url_template="https://x.test{path}")

    def jobs(total, *ids):
        return {"total": total, "jobPostings": [{"title": "t", "externalPath": f"/job/t_R{i}"} for i in ids]}

    outcome = only_result(tmp_path, {"https://api.test/wd": [jobs(3, 1, 2), jobs(0, 3), jobs(3, 1, 2)]}, source)
    assert outcome["ok"] and outcome["count"] == 3 and outcome["requests"] == 3


@pytest.mark.parametrize("body", [
    {"jobs": [{"id": 1}], "meta": {"total": 2}},
    {"jobs": [{"id": 1}, {"id": 1}], "meta": {"total": 2}},
])
def test_single_response_boards_are_validated(tmp_path, body):
    report = run(tmp_path, "2026-01-01", [ACME], {API: body})
    assert not report["sources"][0]["ok"]


@pytest.mark.parametrize("before, after", [(40, 10), (6, 0)])
def test_suspicious_drops_are_rejected_unless_accepted(tmp_path, before, after):
    run(tmp_path, "2026-01-01", [ACME], {API: board(*range(before))})
    report = run(tmp_path, "2026-01-02", [ACME], {API: board(*range(after))})
    assert report["sources"][0]["error"].startswith("SuspiciousResult")
    report = run(tmp_path, "2026-01-02", [ACME], {API: board(*range(after))}, accept_drop=["acme"])
    assert report["sources"][0]["ok"]


def test_one_failure_does_not_stop_other_sources(tmp_path):
    sources = [greenhouse("bad"), ACME]
    report = run(tmp_path, "2026-01-01", sources,
                 {"https://api.test/bad": ValueError("boom"), API: board(1)})
    assert [r["ok"] for r in report["sources"]] == [False, True]
    assert report["succeeded"] == 1 and report["attempted"] == 2


def test_platform_is_abandoned_after_repeated_refusals(tmp_path):
    sources = [greenhouse(n) for n in ("a", "b", "c")]
    report = run(tmp_path, "2026-01-01", sources,
                 {f"https://api.test/{n}": Response(403) for n in "abc"})
    assert result(report, "c")["requests"] == 0 and "skipped" in result(report, "c")["error"]


def test_same_day_rerun_replaces_and_removes_stale_files(tmp_path):
    other = greenhouse("other")
    other_url = "https://api.test/other"
    run(tmp_path, "2026-01-01", [ACME, other], {API: board(1), other_url: board(2)})
    run(tmp_path, "2026-01-01", [ACME, other], {API: board(1, 3), other_url: Response(500)},
        time="18:00:00")
    assert stored(tmp_path, "2026-01-01", "acme")["posting_count"] == 2
    assert [p.name for p in snapshot.snapshot_files(tmp_path / "raw" / "2026-01-01")] == ["acme.json.gz"]


def test_rerun_where_everything_fails_leaves_no_files_for_the_day(tmp_path):
    run(tmp_path, "2026-01-01", [ACME], {API: board(1)})
    run(tmp_path, "2026-01-01", [ACME], {API: Response(500)})
    assert snapshot.raw_dates(tmp_path / "raw") == []


def test_only_replaces_just_the_named_sources(tmp_path):
    other = greenhouse("other")
    routes = {API: board(1), "https://api.test/other": board(2)}
    run(tmp_path, "2026-01-01", [ACME, other], routes)
    run(tmp_path, "2026-01-01", [ACME, other], {API: board(1, 5)}, only=["acme"])
    assert len(snapshot.snapshot_files(tmp_path / "raw" / "2026-01-01")) == 2


def test_earlier_dates_are_never_touched(tmp_path):
    run(tmp_path, "2026-01-01", [ACME], {API: board(1)})
    path = snapshot.snapshot_path(tmp_path / "raw", "2026-01-01", "acme")
    before = path.read_bytes()
    run(tmp_path, "2026-01-02", [ACME], {API: board(2)})
    assert path.read_bytes() == before


def test_clock_behind_existing_data_is_refused(tmp_path):
    run(tmp_path, "2026-01-02", [ACME], {API: board(1)})
    with pytest.raises(collect.CollectionError, match="clock"):
        run(tmp_path, "2026-01-01", [ACME], {API: board(1)})


def test_run_date_is_utc(tmp_path):
    report = run(tmp_path, "2026-01-01", [ACME], {API: board(1)}, time="23:59:59")
    assert report["run_date"] == "2026-01-01"


def test_atomic_write_leaves_the_old_file_on_failure(tmp_path, monkeypatch):
    target = tmp_path / "f"
    snapshot.atomic_write(target, b"old")

    def fail(*_):
        raise OSError("disk")

    monkeypatch.setattr(snapshot.os, "replace", fail)
    with pytest.raises(OSError):
        snapshot.atomic_write(target, b"new")
    assert target.read_bytes() == b"old" and list(tmp_path.iterdir()) == [target]


@pytest.mark.parametrize("content", [
    b"not gzip", gzip.compress(b"{"), gzip.compress(b"[]"),
    gzip.compress(b'{"schema_version":1,"complete":false}'),
    snapshot.encode({"schema_version": 1, "complete": True})[:20],
])
def test_corrupt_snapshots_are_rejected(tmp_path, content):
    path = tmp_path / "x.json.gz"
    path.write_bytes(content)
    with pytest.raises(snapshot.SnapshotError):
        snapshot.read(path)
