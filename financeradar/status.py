"""data/status.json, derived from the raw folder and the rebuilt history."""

import json
from collections import Counter
from pathlib import Path

from . import history, snapshot

# The keys the assignment names, followed by an additional summary of degraded coverage.
KEYS = ("run_time", "first_run_date", "days_with_success", "open", "new_today", "removed_today", "sources")


def coverage(sources):
    failed = [s["name"] for s in sources if not s["ok"]]
    return {"configured": len(sources), "succeeded": len(sources) - len(failed),
            "failed": failed, "degraded": bool(failed)}


def build_status(config, data_dir, rows, run_time):
    raw_dir = Path(data_dir) / "raw"
    today = run_time[:10]
    dates = snapshot.raw_dates(raw_dir)
    seen_today = Counter(r["source"] for r in rows if r["last_seen"] == today)
    sources = []
    for source in config.enabled:
        ok = snapshot.snapshot_path(raw_dir, today, source.id).exists()
        sources.append({"name": source.id, "ok": ok, "count": seen_today[source.id] if ok else 0})
    return {
        "run_time": run_time,
        "first_run_date": dates[0] if dates else None,
        "days_with_success": len(dates),
        "open": sum(r["status"] == "open" for r in rows),
        "new_today": sum(r["first_seen"] == today and r["first_run"] == "false" for r in rows),
        "removed_today": sum(r["removed_date"] == today for r in rows),
        "sources": sources,
        "coverage": coverage(sources),
    }


def write_status(config, data_dir, rows, run_time):
    document = build_status(config, data_dir, rows, run_time)
    text = json.dumps(document, indent=2) + "\n"
    snapshot.atomic_write(Path(data_dir) / "status.json", text.encode("utf-8"))
    return document


def verify(data_dir):
    """Check that the committed outputs follow from the raw files. Returns problems."""
    data_dir = Path(data_dir)
    problems = []
    rows = history.build_rows(data_dir / "raw")
    expected = history.render(rows)
    if expected != history.render(history.build_rows(data_dir / "raw")):
        problems.append("two rebuilds of history.csv differ")
    csv_path, status_path = data_dir / "history.csv", data_dir / "status.json"
    if not csv_path.exists() or not status_path.exists():
        if snapshot.raw_dates(data_dir / "raw"):
            problems.append("raw snapshots exist but history.csv or status.json is missing")
        return problems
    if csv_path.read_bytes() != expected:
        problems.append("history.csv does not match a rebuild from raw files")
    status = json.loads(status_path.read_text(encoding="utf-8"))
    missing = [k for k in KEYS if k not in status]
    if missing:
        return problems + [f"status.json lacks keys: {missing}"]
    today = status["run_time"][:10]
    dates = snapshot.raw_dates(data_dir / "raw")
    checks = {
        "first_run_date": dates[0] if dates else None,
        "days_with_success": len(dates),
        "open": sum(r["status"] == "open" for r in rows),
        "new_today": sum(r["first_seen"] == today and r["first_run"] == "false" for r in rows),
        "removed_today": sum(r["removed_date"] == today for r in rows),
    }
    problems += [f"status.json {k} is {status[k]!r}, expected {v!r}" for k, v in checks.items() if status[k] != v]
    seen_today = Counter(r["source"] for r in rows if r["last_seen"] == today)
    for entry in status["sources"]:
        ok = snapshot.snapshot_path(data_dir / "raw", today, entry["name"]).exists()
        if entry["ok"] != ok or entry["count"] != (seen_today[entry["name"]] if ok else 0):
            problems.append(f"status.json entry for {entry['name']} disagrees with raw files")
    if status.get("coverage") != coverage(status["sources"]):
        problems.append("status.json coverage disagrees with its sources")
    return problems
