"""Rebuilds data/history.csv from raw snapshots and nothing else.

No previous CSV, status file, network access or current date is consulted.
"""

import csv
import io
from pathlib import Path

from . import snapshot
from .classify import in_role

COLUMNS = ("posting_id", "source", "source_id", "employer", "title", "location", "department",
           "posted_date", "url", "in_role", "first_run", "first_seen", "last_seen", "status",
           "removed_date")


def flag(value):
    return "true" if value else "false"


def build_rows(raw_dir):
    """Replay every snapshot in date order. Returns rows sorted by posting_id."""
    rows = {}
    open_by_source = {}
    seen_sources = set()
    for directory in snapshot.dated_directories(raw_dir):
        date = directory.name
        for path in snapshot.snapshot_files(directory):
            data = snapshot.read(path)
            source = path.name.removesuffix(snapshot.SUFFIX)
            if data.get("source") != source or data.get("run_date") != date:
                raise snapshot.SnapshotError(f"{path}: contents do not match its location")
            postings = snapshot.postings_of(data, str(path))
            is_first = source not in seen_sources
            seen_sources.add(source)

            present = set()
            for source_id, posting in postings.items():
                posting_id = f"{source}:{source_id}"
                present.add(posting_id)
                row = rows.get(posting_id)
                if row is None:
                    row = rows[posting_id] = {
                        "posting_id": posting_id, "source": source, "source_id": source_id,
                        "first_run": flag(is_first), "first_seen": date, "posted_date": "",
                    }
                # A date worked out from "Posted N days ago" is kept once known,
                # so it does not drift between snapshots.
                posted = posting.posted_date
                if posting.posted_relative and row["posted_date"]:
                    posted = row["posted_date"]
                row.update(
                    employer=data["employer"], title=posting.title, location=posting.location,
                    department=posting.department, posted_date=posted, url=posting.url,
                    in_role=flag(in_role(posting.title)), last_seen=date, status="open",
                    removed_date="")

            # Only a source with a snapshot on this date can lose postings.
            for posting_id in open_by_source.get(source, set()) - present:
                rows[posting_id].update(status="removed", removed_date=date)
            open_by_source[source] = present
    return [rows[key] for key in sorted(rows)]


def render(rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def rebuild(data_dir):
    data_dir = Path(data_dir)
    rows = build_rows(data_dir / "raw")
    snapshot.atomic_write(data_dir / "history.csv", render(rows))
    return rows


def load_csv(path):
    with open(path, encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))
