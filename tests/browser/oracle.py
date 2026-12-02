"""Independent calculations used to check the website.

Written from the assignment's definitions with the standard library only. This
module must not import the pipeline package or reuse any website code.
"""

import csv
import io
import statistics
from collections import Counter
from datetime import date, timedelta

FIELDS = ["posting_id", "source", "source_id", "employer", "title", "location", "department", "posted_date",
          "url", "in_role", "first_run", "first_seen", "last_seen", "status", "removed_date"]


def read(text):
    return list(csv.DictReader(io.StringIO(text.lstrip("﻿"), newline="")))


def write(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def flag(row, name):
    return row[name] == "true"


def day(text):
    return date.fromisoformat(text)


def last_run(rows):
    return max(max(r["last_seen"], r["removed_date"]) for r in rows)


def first_run_date(rows):
    return min(r["first_seen"] for r in rows)


def calendar(rows, days_with_success):
    """[(date, 'baseline' | 'collected' | 'missed' | 'unknown')].

    A date that leaves no trace in the history was either quiet or missed; the
    count of successful dates settles it only if all such dates are alike.
    """
    start, end = day(first_run_date(rows)), day(last_run(rows))
    evidence = {r[k] for r in rows for k in ("first_seen", "last_seen", "removed_date") if r[k]}
    dates = [(start + timedelta(n)).isoformat() for n in range((end - start).days + 1)]
    silent = [d for d in dates if d not in evidence]
    quiet_runs = days_with_success - (len(dates) - len(silent))
    quiet = "missed" if quiet_runs == 0 else "collected" if quiet_runs == len(silent) else "unknown"
    return [(d, "baseline" if i == 0 else "collected" if d in evidence else quiet)
            for i, d in enumerate(dates)]


def new_on(rows, when, role=False):
    return sum(r["first_seen"] == when and not flag(r, "first_run") and (not role or flag(r, "in_role")) for r in rows)


def removed_on(rows, when, role=False):
    return sum(r["removed_date"] == when and (not role or flag(r, "in_role")) for r in rows)


def grouped(rows, keys):
    total, role = Counter(), Counter()
    for r in rows:
        if r["status"] == "open":
            for key in keys(r):
                total[key] += 1
                role[key] += flag(r, "in_role")
    return total, role


def ranking(total, role, rank="all"):
    labels = [k for k in total if rank == "all" or role[k]]
    labels.sort(key=lambda k: (-(role[k] if rank == "role" else total[k]), -total[k], k))
    return [(k, total[k], role[k]) for k in labels]


def employers(rows, rank="all"):
    return ranking(*grouped(rows, lambda r: [r["employer"]]), rank=rank)


def locations(rows, rank="all", split=False):
    keys = lambda r: [k for k in (set(r["location"].split("; ")) if split else [r["location"]]) if k]
    return ranking(*grouped(rows, keys), rank=rank)[:15]


def days_open_values(rows, role=False):
    return [(day(r["removed_date"]) - day(r["first_seen"])).days for r in rows
            if r["removed_date"] and not flag(r, "first_run") and (not role or flag(r, "in_role"))]


def median_days(rows):
    values = days_open_values(rows)
    return statistics.median(values) if values else None


def seven_day(rows, role=False):
    """(eligible, removed within seven days). Open postings stay in the denominator."""
    end = day(last_run(rows))
    eligible = [r for r in rows if not flag(r, "first_run") and (end - day(r["first_seen"])).days >= 7
                and (not role or flag(r, "in_role"))]
    removed = [r for r in eligible if r["removed_date"] and (day(r["removed_date"]) - day(r["first_seen"])).days <= 7]
    return len(eligible), len(removed)


def open_rows(rows):
    end = day(last_run(rows))
    return [{**r, "days": (end - day(r["first_seen"])).days} for r in rows if r["status"] == "open"]
