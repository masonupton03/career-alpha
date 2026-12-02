"""Synthetic history for browser tests. Every employer and posting is invented."""

import json
from datetime import date, timedelta

import oracle

START = date(2030, 3, 1)
MISSED = 5  # day offset with no collection
LAST = 15
HOSTILE = '<img src=x onerror="window.__pwned=1">, "Analyst"'
EMPLOYERS = {"alpha": "Alpha Example", "bravo": "Bravo Example", "charlie": "Charlie Example"}


def when(offset):
    return (START + timedelta(offset)).isoformat()


def row(n, source, first, removed=None, role=False, title=None, location="Testville", url=None, posted=None):
    last = LAST if removed is None else removed - 1
    if last == MISSED:
        last -= 1
    return {
        "posting_id": f"{source}:{n}", "source": source, "source_id": str(n), "employer": EMPLOYERS[source],
        "title": title or f"Role {n:03d}", "location": location, "department": "",
        "posted_date": when(first - 3) if posted is None else posted,
        "url": f"https://example.com/jobs/{n}" if url is None else url,
        "in_role": "true" if role else "false", "first_run": "true" if first == 0 else "false",
        "first_seen": when(first), "last_seen": when(last),
        "status": "open" if removed is None else "removed", "removed_date": "" if removed is None else when(removed),
    }


def history():
    spec = [
        # source, first, removed, role
        ("alpha", 0, None, True), ("alpha", 0, 2, True), ("alpha", 0, 9, False), ("bravo", 0, None, False),
        ("alpha", 1, 2, False), ("alpha", 1, 8, True),    # removed after exactly 7 days
        ("bravo", 1, 9, False),                            # removed after 8 days
        ("bravo", 2, None, True), ("bravo", 3, 4, True), ("charlie", 3, 14, False),
        ("charlie", 4, None, False), ("alpha", 6, 10, False), ("alpha", 6, 13, True),
        ("bravo", 7, 15, False), ("charlie", 8, None, True),  # first seen exactly 7 days before the last run
        ("charlie", 9, 11, True),                          # removed quickly but too recent to be eligible
        ("alpha", 12, None, False), ("alpha", 15, None, True), ("bravo", 15, None, False),
        ("alpha", 12, 15, False),                          # makes an even count, so the median is averaged
    ]
    places = ["New York, NY; Chicago, IL", "Chicago, IL", "Remote", "New York, NY", ""]
    rows = [row(n, s, first, removed, role, location=places[n % 5]) for n, (s, first, removed, role) in enumerate(spec)]
    rows += [
        row(100, "charlie", 10, role=True, title=HOSTILE, url="javascript:window.__pwned=2", location="Remote"),
        row(101, "charlie", 11, role=True, title="=SUM(A1) Treasury Analyst", posted="", location="Remote"),
    ]
    # Enough open postings for a second page.
    rows += [row(200 + n, "bravo", 0, role=n % 2 == 0, location="Chicago, IL") for n in range(70)]
    return rows


def status(rows, days_with_success=None, failed=("bravo",), run=LAST):
    end = when(run)
    counts = {s: sum(r["source"] == s and r["status"] == "open" for r in rows) for s in EMPLOYERS}
    return json.dumps({
        "run_time": f"{end}T11:20:00Z", "first_run_date": when(0),
        "days_with_success": LAST if days_with_success is None else days_with_success,
        "open": sum(counts.values()),
        "new_today": oracle.new_on(rows, end), "removed_today": oracle.removed_on(rows, end),
        "sources": [{"name": s, "ok": s not in failed, "count": counts[s]} for s in EMPLOYERS],
    })


def multi_day():
    rows = history()
    return oracle.write(rows), status(rows)


def baseline_only():
    rows = [row(n, "alpha", 0, role=n < 2) for n in range(5)]
    for r in rows:
        r["last_seen"] = when(0)
    return oracle.write(rows), status(rows, days_with_success=1, failed=(), run=0)
