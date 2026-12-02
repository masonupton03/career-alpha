"""Raw snapshots: data/raw/YYYY-MM-DD/<source>.json.gz.

A snapshot holds the exact text of every response collected for one source,
plus the settings needed to interpret it. It exists only for a complete
collection, so history can be rebuilt from these files alone.
"""

import gzip
import json
import os
import re
import tempfile
from pathlib import Path

from . import SCHEMA_VERSION
from .adapters import ADAPTERS, SchemaError

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SUFFIX = ".json.gz"


class SnapshotError(ValueError):
    pass


def atomic_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp, 0o644)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink(missing_ok=True)
        raise


def encode(snapshot):
    text = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":"))
    return gzip.compress(text.encode("utf-8"), compresslevel=9, mtime=0)


def snapshot_path(raw_dir, date, source_id):
    return Path(raw_dir) / date / f"{source_id}{SUFFIX}"


def read(path):
    try:
        data = json.loads(gzip.decompress(Path(path).read_bytes()).decode("utf-8"))
    except (OSError, EOFError, UnicodeDecodeError, json.JSONDecodeError, gzip.zlib.error) as exc:
        raise SnapshotError(f"{path}: unreadable snapshot ({type(exc).__name__})") from exc
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise SnapshotError(f"{path}: unknown snapshot format")
    if data.get("complete") is not True:
        raise SnapshotError(f"{path}: snapshot is not marked complete")
    return data


def merge_pages(adapter, params, url_template, pages, supplements=None):
    """Union of postings across pages, keyed by identifier; later pages win.

    `pages` yields (parsed_json, fetched_at).
    """
    postings = {}
    for data, fetched_at in pages:
        for item in adapter.parse(data).items:
            posting = adapter.normalize(item, params, url_template, fetched_at)
            postings[posting.source_id] = posting
    adapter.apply_supplements(postings, supplements or {})
    return postings


def postings_of(snapshot, label="snapshot"):
    try:
        adapter = ADAPTERS[snapshot["ats"]]
        pages = [(json.loads(p["body"]), p["fetched_at"]) for p in snapshot["pages"]]
        supplements = {s["name"]: json.loads(s["body"]) for s in snapshot.get("supplements", [])}
        postings = merge_pages(adapter, snapshot["params"], snapshot["url_template"], pages, supplements)
        expected = snapshot["posting_count"]
    except (KeyError, TypeError, json.JSONDecodeError, SchemaError) as exc:
        raise SnapshotError(f"{label}: cannot interpret snapshot ({exc})") from exc
    if len(postings) != expected:
        raise SnapshotError(f"{label}: expected {expected} postings, found {len(postings)}")
    return postings


def dated_directories(raw_dir):
    raw_dir = Path(raw_dir)
    if not raw_dir.is_dir():
        return []
    return sorted(p for p in raw_dir.iterdir() if p.is_dir() and DATE_PATTERN.match(p.name))


def snapshot_files(directory):
    return sorted(p for p in Path(directory).glob(f"*{SUFFIX}") if not p.name.startswith("."))


def raw_dates(raw_dir):
    """Distinct dates that contain at least one raw snapshot."""
    return [d.name for d in dated_directories(raw_dir) if snapshot_files(d)]
