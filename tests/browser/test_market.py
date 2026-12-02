"""All six Market sections, compared with the independent calculations in oracle.py."""

import json
import re

import pytest

import fixtures
import oracle
from conftest import real_data, visit

SECTIONS = ["new", "removed", "employers", "days-open", "seven-day", "locations"]
STATES = {"baseline": "Baseline", "missed": "No run", "unknown": "Not known"}


def table(page, section):
    return page.eval_on_selector_all(f"#{section} .data-table tbody tr",
                                     "r => r.map(x => [...x.children].map(c => c.textContent))")


def heading(page, section):
    return page.inner_text(f"#{section} h2")


def insufficient(page, section):
    return page.locator(f"#{section} [data-insufficient]").count() == 1


def data_for(which):
    history, status = real_data() if which == "real" else fixtures.multi_day()
    return oracle.read(history), json.loads(status)


@pytest.fixture(params=["real", "fake"])
def report(request, page):
    rows, status = data_for(request.param)
    visit(page, request.getfixturevalue(f"{request.param}_site").url + "market.html")
    return page, rows, status


def test_six_sections_each_with_heading_paragraph_and_figure(report):
    page = report[0]
    assert page.eval_on_selector_all(".finding", "a => a.map(x => x.id)") == SECTIONS
    for section in SECTIONS:
        assert heading(page, section)
        assert len(page.inner_text(f"#{section} .explain")) > 40
        assert page.locator(f"#{section} .figure > *").count() >= 1


@pytest.mark.parametrize("section, counter", [("new", oracle.new_on), ("removed", oracle.removed_on)])
def test_sections_1_and_2_daily_counts(report, section, counter):
    page, rows, status = report
    days = oracle.calendar(rows, status["days_with_success"])
    measured = [d for d, state in days if state == "collected"]
    if not measured:
        assert insufficient(page, section)
        assert not table(page, section)  # no misleading zeros
        return
    expected = [[d, f"{counter(rows, d):,}", f"{counter(rows, d, True):,}"] if state == "collected"
                else [d, STATES[state], STATES[state]] for d, state in days]
    assert table(page, section) == expected
    total = sum(counter(rows, d) for d in measured)
    assert heading(page, section).startswith(f"{total:,} ") or total == 0


def test_section_3_open_postings_per_employer(report):
    page, rows, _ = report
    for rank in ("all", "role"):
        page.click(f'#employers [aria-label="Rank employers by"] [data-value={rank}]')
        expected = oracle.employers(rows, rank)
        assert table(page, "employers") == [[k, f"{a:,}", f"{r:,}"] for k, a, r in expected]
        assert heading(page, "employers").startswith(expected[0][0])


def test_section_4_median_days_open(report):
    page, rows, _ = report
    median = oracle.median_days(rows)
    if median is None:
        assert insufficient(page, "days-open")
        assert page.locator("#median-value").count() == 0
        return
    assert float(page.inner_text("#median-value")) == median
    assert sum(int(r[1].replace(",", "")) for r in table(page, "days-open")) == len(oracle.days_open_values(rows))


def test_section_5_share_removed_within_seven_days(report):
    page, rows, _ = report
    eligible, removed = oracle.seven_day(rows)
    if not eligible:
        assert insufficient(page, "seven-day")
        assert "Insufficient historical data" in page.inner_text("#seven-day")
        assert "0%" not in page.inner_text("#seven-day")
        return
    shown = table(page, "seven-day")
    for line, (n, k) in zip(shown, [(eligible, removed), oracle.seven_day(rows, True)]):
        assert line[1:3] == [f"{n:,}", f"{k:,}"]
    assert float(page.inner_text("#seven-value").rstrip("%")) == pytest.approx(100 * removed / eligible, abs=0.051)


@pytest.mark.parametrize("rank", ["all", "role"])
@pytest.mark.parametrize("mode", ["published", "split"])
def test_section_6_top_locations(report, rank, mode):
    page, rows, _ = report
    page.click(f'#locations [aria-label="Which postings to count"] [data-value={rank}]')
    page.click(f'#locations [aria-label="How to count locations"] [data-value={mode}]')
    expected = oracle.locations(rows, rank, mode == "split")
    assert table(page, "locations") == [[k, f"{a:,}", f"{r:,}"] for k, a, r in expected]


def test_the_fixture_exercises_the_boundaries():
    """Guards the comparisons above against passing on trivial data."""
    rows, status = data_for("fake")
    eligible, removed = oracle.seven_day(rows)
    assert 0 < removed < eligible
    assert any(r["status"] == "open" and r["posting_id"] == "charlie:14" for r in rows)
    states = {state for _, state in oracle.calendar(rows, status["days_with_success"])}
    assert states == {"baseline", "collected", "missed"}
    assert oracle.median_days(rows) == 5.5


def test_baseline_history_shows_insufficient_data_not_zero(page, make_site):
    visit(page, make_site(fixtures.baseline_only()).url + "market.html")
    for section in ("new", "removed", "days-open", "seven-day"):
        assert insufficient(page, section), section
        assert page.locator(f"#{section} .bar").count() == 0
    for section in ("employers", "locations"):
        assert not insufficient(page, section)
    assert "Mar 9, 2030" in page.inner_text("#seven-day")


def test_a_true_zero_is_shown_as_zero(page, make_site):
    rows = [fixtures.row(0, "alpha", 0), fixtures.row(1, "alpha", 8)]
    data = oracle.write(rows), fixtures.status(rows, days_with_success=16, failed=())
    visit(page, make_site(data).url + "market.html")
    assert oracle.seven_day(rows) == (1, 0)
    assert page.inner_text("#seven-value") == "0.0%"
    assert "No postings were removed" in heading(page, "removed")


def test_figures_change_when_the_history_changes(page, make_site):
    site = make_site(fixtures.baseline_only())
    visit(page, site.url + "market.html")
    before = heading(page, "employers")
    site.write(*fixtures.multi_day())
    page.reload()
    page.wait_for_selector("body[data-ready='1']")
    assert heading(page, "employers") != before and not insufficient(page, "seven-day")


def test_chart_marks_have_keyboard_tooltips(page, fake_site):
    visit(page, fake_site.url + "market.html")
    mark = page.locator("#new .bars >> nth=1")
    mark.focus()
    assert "All postings:" in page.inner_text("#chart-tooltip")
    assert "All postings:" in mark.get_attribute("aria-label")
    page.keyboard.press("Escape")
    assert page.locator("#chart-tooltip").is_hidden()
    page.hover("#employers .ranked-row >> nth=0")
    assert "Finance-related:" in page.inner_text("#chart-tooltip")


def test_synthetic_demo_is_opt_in_labelled_and_separate(page, make_site):
    site = make_site(fixtures.baseline_only())
    visit(page, site.url + "market.html")
    assert page.locator(".demo-banner").count() == 0 and "Synthetic" not in page.inner_text("h1 >> xpath=../..")
    assert not any("demo-fixture" in p for p in site.server.paths if "/data/" in p)
    site.server.paths.clear()
    page.click("#seven-day >> text=synthetic demonstration data")
    page.wait_for_selector("body.demo[data-ready='1']")
    assert "synthetic" in page.inner_text(".demo-banner").lower()
    for section in SECTIONS:
        assert heading(page, section).startswith("Synthetic demo:")
        assert "SYNTHETIC DATA" in page.inner_text(f"#{section} .watermark")
        assert not insufficient(page, section)
    assert not any("/data/" in p for p in site.server.paths)
    assert page.locator("#content a[href^=http]").count() == 0
    assert not re.search("Alpha|2030", page.inner_text("#content"))
    page.click("text=Return to live data")
    page.wait_for_selector("body[data-ready='1']:not(.demo)")


def test_live_report_offers_the_historical_demo(page, make_site):
    visit(page, make_site(fixtures.baseline_only()).url + "market.html")
    invite = page.locator(".demo-invite")
    assert invite.is_visible()
    text = invite.inner_text()
    assert "still accumulating" in text and "invented data" in text and "4 of the six sections" in text
    button = invite.get_by_role("link", name="Explore Historical Demo")
    assert button.bounding_box()["y"] < page.locator("#new").bounding_box()["y"]
    button.click()
    page.wait_for_selector("body.demo[data-ready='1']")
    assert page.locator(".demo-invite").count() == 0
    assert page.title().startswith("Synthetic demo")
    assert page.inner_text("#coverage-note").startswith("Synthetic history")
    assert set(page.locator(".data-table summary").all_text_contents()) == {"View synthetic data table"}
    for mark in ("#new .bars >> nth=1", "#employers .ranked-row >> nth=0", "#seven-day .split .segment >> nth=0",
                 "#days-open .bars >> nth=0", "#locations .ranked-row >> nth=0", "#removed .bars >> nth=1"):
        assert page.get_attribute(mark, "aria-label").startswith("Synthetic · "), mark
    back = page.get_by_role("link", name="Return to live data")
    page.locator("#locations").scroll_into_view_if_needed()
    assert back.is_visible() and back.bounding_box()["y"] < 300      # the banner stays in view
    back.click()
    page.wait_for_selector("body[data-ready='1']:not(.demo)")
    assert page.title() == "Market · CareerAlpha" and "Synthetic" not in page.inner_text("#employers")


def test_demo_return_control_is_reachable_on_a_phone(make_page, fake_site):
    page = visit(make_page(375, 812), fake_site.url + "market.html?demo=1")
    assert page.get_by_role("link", name="Return to live data").is_visible()
    assert page.locator(".watermark").count() == 6


def test_first_run_postings_are_left_out_where_the_definitions_say(page, make_site):
    """Same history plus extra first-run postings: sections 1, 4 and 5 must not move."""
    base = fixtures.history()
    # Removal dates avoid the missed day, which must stay without any record.
    extra = base + [fixtures.row(900 + n, "alpha", 0, removed=day) for n, day in enumerate((2, 3, 4, 7, 8, 9))]
    seen = []
    for rows in (base, extra):
        visit(page, make_site((oracle.write(rows), fixtures.status(rows))).url + "market.html")
        seen.append((page.locator("#new .data-table tbody").text_content(), page.inner_text("#median-value"),
                     page.inner_text("#seven-value"), page.locator("#removed .data-table tbody").text_content()))
    assert seen[0][:3] == seen[1][:3]
    assert seen[0][3] != seen[1][3]   # section 2 counts every removal


@pytest.mark.parametrize("name", ["baseline", "real"])
def test_every_section_has_a_chart_and_empty_ones_plot_nothing(page, make_site, name):
    visit(page, make_site(fixtures.baseline_only() if name == "baseline" else real_data()).url + "market.html")
    for section in SECTIONS:
        assert page.locator(f"#{section} .chart").first.is_visible(), section
        if insufficient(page, section):
            assert page.locator(f"#{section} .chart-empty").count() == 1
            assert page.locator(f"#{section} .bar, #{section} .segment").count() == 0
            assert page.locator(f"#{section} .tick:visible").count() == 0
            assert "Insufficient historical data" in page.inner_text(f"#{section}")
