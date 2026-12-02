import csv
import io
import json

import pytest

from financeradar import history, snapshot, status
from financeradar.config import Config

from helpers import Response, board, greenhouse, paged, run

ACME, OTHER = greenhouse("acme"), greenhouse("other")
API, OTHER_API = "https://api.test/acme", "https://api.test/other"


def day(tmp_path, date, acme=None, other=None, **kwargs):
    sources, routes = [], {}
    for source, url, body in ((ACME, API, acme), (OTHER, OTHER_API, other)):
        if body is not None:
            sources.append(source)
            routes[url] = body
    return run(tmp_path, date, sources, routes, **kwargs)


def rows(tmp_path):
    return {r["posting_id"]: r for r in history.build_rows(tmp_path / "raw")}


def test_columns_order_and_formats(tmp_path):
    day(tmp_path, "2026-01-01", board((2, 'Analyst, "Finance"'), (1, "Credit Analyst")))
    history.rebuild(tmp_path)
    parsed = list(csv.reader(io.StringIO((tmp_path / "history.csv").read_text())))
    assert parsed[0] == ("posting_id,source,source_id,employer,title,location,department,posted_date,"
                         "url,in_role,first_run,first_seen,last_seen,status,removed_date").split(",")
    assert [r[0] for r in parsed[1:]] == ["acme:1", "acme:2"]
    assert parsed[1][9:] == ["true", "true", "2026-01-01", "2026-01-01", "open", ""]


def test_first_and_last_seen(tmp_path):
    for date in ("2026-01-01", "2026-01-02", "2026-01-05"):
        day(tmp_path, date, board(1))
    row = rows(tmp_path)["acme:1"]
    assert (row["first_seen"], row["last_seen"], row["first_run"]) == ("2026-01-01", "2026-01-05", "true")


def test_latest_snapshot_values_win(tmp_path):
    day(tmp_path, "2026-01-01", board((1, "Analyst")))
    day(tmp_path, "2026-01-02", board((1, "Credit Analyst")))
    row = rows(tmp_path)["acme:1"]
    assert row["title"] == "Credit Analyst" and row["in_role"] == "true"


def test_removal_and_reappearance(tmp_path):
    day(tmp_path, "2026-01-01", board(1, 2))
    day(tmp_path, "2026-01-02", board(2))
    day(tmp_path, "2026-01-03", board(2))
    row = rows(tmp_path)["acme:1"]
    assert (row["status"], row["removed_date"], row["last_seen"]) == ("removed", "2026-01-02", "2026-01-01")
    day(tmp_path, "2026-01-04", board(1, 2))
    row = rows(tmp_path)["acme:1"]
    assert (row["status"], row["removed_date"], row["first_seen"], row["first_run"]) == (
        "open", "", "2026-01-01", "true")


def test_failed_or_missing_snapshots_never_remove(tmp_path):
    day(tmp_path, "2026-01-01", board(1), board(9))
    day(tmp_path, "2026-01-02", Response(500), board(9))
    day(tmp_path, "2026-01-04", None, board(9))
    row = rows(tmp_path)["acme:1"]
    assert (row["status"], row["last_seen"]) == ("open", "2026-01-01")


def test_removal_is_dated_at_the_next_complete_snapshot(tmp_path):
    day(tmp_path, "2026-01-01", board(1, 2))
    day(tmp_path, "2026-01-02", Response(500))
    day(tmp_path, "2026-01-03", board(2))
    assert rows(tmp_path)["acme:1"]["removed_date"] == "2026-01-03"


def test_valid_empty_snapshot_removes(tmp_path):
    day(tmp_path, "2026-01-01", board(1))
    day(tmp_path, "2026-01-02", board())
    assert rows(tmp_path)["acme:1"]["status"] == "removed"


def test_source_added_later_has_its_own_first_run(tmp_path):
    day(tmp_path, "2026-01-01", board(1))
    day(tmp_path, "2026-01-02", board(1, 2), board(9))
    result = rows(tmp_path)
    assert result["other:9"]["first_run"] == "true"
    assert result["acme:2"]["first_run"] == "false"


def test_relative_posted_date_does_not_drift(tmp_path):
    source = paged("wd", ats="workday", method="POST", params={"tenant": "wd"}, page_size=20,
                   endpoint="https://api.test/{tenant}", url_template="https://x.test{path}")

    def jobs(phrase):
        return {"total": 1, "jobPostings": [{"title": "t", "externalPath": "/job/t_R1", "postedOn": phrase}]}

    for date, phrase in [("2026-01-01", "Posted 30+ Days Ago"), ("2026-01-02", "Posted 3 Days Ago"),
                         ("2026-01-03", "Posted 30+ Days Ago")]:
        run(tmp_path, date, [source], {"https://api.test/wd": jobs(phrase)})
        expected = "" if date == "2026-01-01" else "2025-12-30"
        assert rows(tmp_path)["wd:R1"]["posted_date"] == expected


def test_rebuild_is_byte_identical_and_ignores_existing_outputs(tmp_path):
    day(tmp_path, "2026-01-01", board(1, 2), board(9))
    day(tmp_path, "2026-01-02", board(2, 3))
    history.rebuild(tmp_path)
    first = (tmp_path / "history.csv").read_bytes()
    (tmp_path / "history.csv").write_text("garbage")
    (tmp_path / "status.json").write_text("garbage")
    history.rebuild(tmp_path)
    assert (tmp_path / "history.csv").read_bytes() == first
    assert b"\r" not in first


def test_corrupt_raw_file_stops_the_rebuild(tmp_path):
    day(tmp_path, "2026-01-01", board(1))
    snapshot.snapshot_path(tmp_path / "raw", "2026-01-01", "acme").write_bytes(b"junk")
    with pytest.raises(snapshot.SnapshotError):
        history.rebuild(tmp_path)


def test_misfiled_snapshot_stops_the_rebuild(tmp_path):
    day(tmp_path, "2026-01-01", board(1))
    (tmp_path / "raw" / "2026-01-01").rename(tmp_path / "raw" / "2026-01-02")
    with pytest.raises(snapshot.SnapshotError, match="location"):
        history.rebuild(tmp_path)


def produce(tmp_path, run_time, sources=(ACME, OTHER)):
    built = history.rebuild(tmp_path)
    return status.write_status(Config(tuple(sources)), tmp_path, built, run_time)


def test_status_counts(tmp_path):
    day(tmp_path, "2026-01-01", board(1, 2))
    first = produce(tmp_path, "2026-01-01T12:00:00Z")
    assert (first["open"], first["new_today"], first["removed_today"], first["days_with_success"]) == (2, 0, 0, 1)

    day(tmp_path, "2026-01-02", board(2, 3), board(9))
    second = produce(tmp_path, "2026-01-02T12:00:00Z")
    assert tuple(second) == status.KEYS
    assert status.KEYS == ("run_time", "first_run_date", "days_with_success", "open", "new_today",
                           "removed_today", "sources")
    assert second["first_run_date"] == "2026-01-01"
    # 3 is new; 9 belongs to a source on its first run.
    assert (second["open"], second["new_today"], second["removed_today"]) == (3, 1, 1)
    assert second["days_with_success"] == 2
    assert second["sources"] == [{"name": "acme", "ok": True, "count": 2},
                                 {"name": "other", "ok": True, "count": 1}]
    assert status.verify(tmp_path) == []


def test_reruns_do_not_add_days_and_failures_show(tmp_path):
    day(tmp_path, "2026-01-01", board(1), board(9))
    day(tmp_path, "2026-01-01", board(1), Response(500), time="20:00:00")
    document = produce(tmp_path, "2026-01-01T20:00:00Z")
    assert document["days_with_success"] == 1
    assert document["sources"][1] == {"name": "other", "ok": False, "count": 0}


def test_a_date_with_no_success_is_not_counted(tmp_path):
    day(tmp_path, "2026-01-01", board(1))
    day(tmp_path, "2026-01-02", Response(500))
    document = produce(tmp_path, "2026-01-02T12:00:00Z", [ACME])
    assert (document["days_with_success"], document["open"], document["removed_today"]) == (1, 1, 0)


def test_verify_detects_edited_outputs(tmp_path):
    day(tmp_path, "2026-01-01", board(1))
    produce(tmp_path, "2026-01-01T12:00:00Z", [ACME])
    document = json.loads((tmp_path / "status.json").read_text())
    document["open"] = 99
    (tmp_path / "status.json").write_text(json.dumps(document))
    assert any("open" in p for p in status.verify(tmp_path))
    (tmp_path / "history.csv").write_text("x")
    assert any("history.csv" in p for p in status.verify(tmp_path))


def test_verify_rejects_extra_keys_and_hidden_failures(tmp_path):
    day(tmp_path, "2026-01-01", board(1), Response(500))
    document = produce(tmp_path, "2026-01-01T12:00:00Z")
    assert status.verify(tmp_path) == []
    path = tmp_path / "status.json"
    path.write_text(json.dumps({**document, "extra": 1}))
    assert any("keys" in p for p in status.verify(tmp_path))
    document["sources"][1]["ok"] = True
    path.write_text(json.dumps(document))
    assert any("other" in p for p in status.verify(tmp_path))
