"""Synthetic raw responses on several dates, run through the real pipeline and
read back from the website. Expected values are worked out by hand below.

    date      acme            other
    01-01     1 2 3           1
    01-02     1 2 3 4 5       request fails
    01-03     (no run)
    01-04     1   3 4   6     1 2
    01-09     1       4 6       2
    01-12     1 2     4 6       2
"""

import pytest

from conftest import visit
from financeradar import history, status
from financeradar.config import Config
from helpers import Response, board, greenhouse, run

ACME, OTHER = greenhouse("acme"), greenhouse("other")
DAYS = {
    "2026-01-01": ((1, 2, 3), (1,)),
    "2026-01-02": ((1, 2, 3, 4, 5), None),
    "2026-01-04": ((1, 3, 4, 6), (1, 2)),
    "2026-01-09": ((1, 4, 6), (2,)),
    "2026-01-12": ((1, 2, 4, 6), (2,)),
}


@pytest.fixture(scope="module")
def pipeline_output(tmp_path_factory):
    folder = tmp_path_factory.mktemp("pipeline")
    for date, (acme, other) in DAYS.items():
        routes = {"https://api.test/acme": board(*[(n, "Credit Analyst") for n in acme]),
                  "https://api.test/other": Response(status=500) if other is None else board(*other)}
        run(folder, date, [ACME, OTHER], routes)
        rows = history.rebuild(folder)
        status.write_status(Config((ACME, OTHER)), folder, rows, f"{date}T12:00:00Z")
    assert status.verify(folder) == []
    return folder


@pytest.fixture
def site(pipeline_output, make_site):
    return make_site(((pipeline_output / "history.csv").read_text(), (pipeline_output / "status.json").read_text()))


def test_history_follows_the_definitions(pipeline_output):
    rows = {r["posting_id"]: r for r in history.load_csv(pipeline_output / "history.csv")}
    summary = {k: (r["first_run"], r["first_seen"], r["status"], r["removed_date"]) for k, r in rows.items()}
    assert summary == {
        "acme:1": ("true", "2026-01-01", "open", ""),
        "acme:2": ("true", "2026-01-01", "open", ""),                  # removed, then reappeared
        "acme:3": ("true", "2026-01-01", "removed", "2026-01-09"),
        "acme:4": ("false", "2026-01-02", "open", ""),
        "acme:5": ("false", "2026-01-02", "removed", "2026-01-04"),
        "acme:6": ("false", "2026-01-04", "open", ""),
        "other:1": ("true", "2026-01-01", "removed", "2026-01-09"),    # not removed by the failure
        "other:2": ("false", "2026-01-04", "open", ""),
    }


def test_the_market_page_reports_what_the_pipeline_recorded(page, site):
    visit(page, site.url + "market.html")

    def table(section):
        return page.eval_on_selector_all(f"#{section} .data-table tbody tr",
                                         "r => r.map(x => [...x.children].map(c => c.textContent))")

    missed = {"01-03", "01-05", "01-06", "01-07", "01-08", "01-10", "01-11"}
    for section, counts in (("new", {"01-02": "2", "01-04": "2", "01-09": "0", "01-12": "0"}),
                            ("removed", {"01-02": "0", "01-04": "1", "01-09": "2", "01-12": "0"})):
        shown = {r[0][5:]: r[1] for r in table(section)}
        assert shown == {"01-01": "Baseline", **{d: "No run" for d in missed}, **counts}, section
    assert table("employers") == [["Acme", "4", "4"], ["Other", "1", "0"]]
    assert page.inner_text("#median-value") == "2"                  # only acme:5 qualifies
    assert table("seven-day")[0] == ["All postings", "4", "1", "25.0%"]  # three eligible ones are still open
    assert table("locations") == [["Tulsa, OK", "5", "4"]]


@pytest.mark.parametrize("zone", ["Pacific/Kiritimati", "America/Los_Angeles"])
def test_dates_are_utc_whatever_the_visitors_time_zone(make_page, site, zone):
    page = visit(make_page(timezone_id=zone), site.url + "index.html")
    assert "Jan 12, 2026, 12:00 UTC" in page.inner_text("#freshness")
    visit(page, site.url + "browse.html?scope=all&sort=first-old")
    assert "First seen\nJan 1, 2026" in page.inner_text(".result >> nth=0")
    visit(page, site.url + "market.html")
    assert "from Jan 1, 2026 to Jan 12, 2026 (UTC dates)" in page.inner_text("#coverage-note")
    assert page.eval_on_selector_all("#new .data-table tbody th", "c => c.map(x => x.textContent)")[0] == "2026-01-01"
