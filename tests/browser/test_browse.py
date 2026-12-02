import csv
import io

import pytest

import fixtures
import oracle
from conftest import real_data, visit


def count(page):
    return int(page.inner_text("#result-count").split(" of ")[0].replace(",", ""))


def ids(page):
    """Identifiers across every result page, in order."""
    found = []
    while True:
        found += page.eval_on_selector_all(".result", "r => r.map(x => x.dataset.id)")
        following = page.locator("#pager button", has_text="Next")
        if not following.count() or following.is_disabled():
            return found
        following.click()


def expect(rows, scope="role", q="", employer="", location="", days=""):
    def days_ok(n):
        if not days:
            return True
        if days == "0":
            return n == 0
        limit = int(days[3:])
        return n <= limit if days.startswith("max") else n >= limit

    return {r["posting_id"] for r in oracle.open_rows(rows)
            if (scope == "all" or r["in_role"] == "true")
            and all(w in r["title"].lower() for w in q.lower().split())
            and (not employer or r["employer"] == employer)
            and location.lower() in r["location"].lower()
            and days_ok(r["days"])}


def test_finance_postings_only_by_default(page, real_site):
    rows = oracle.read(real_data()[0])
    visit(page, real_site.url + "browse.html")
    assert page.is_checked("input[name=scope][value=role]")
    assert count(page) == len(expect(rows))
    assert page.locator(".result").count() == min(50, count(page))
    page.check("input[name=scope][value=all]", force=True)
    assert count(page) == len(expect(rows, "all"))
    assert page.locator(".result").count() == 50


def test_filters_on_real_data(page, real_site):
    rows = oracle.read(real_data()[0])
    employer = oracle.employers(rows, "role")[0][0]
    visit(page, real_site.url + "browse.html")
    page.select_option("select[name=employer]", employer)
    assert count(page) == len(expect(rows, employer=employer))
    page.fill("input[name=location]", "new york")
    assert count(page) == len(expect(rows, employer=employer, location="new york"))
    page.fill("input[name=q]", "ANALYST")
    assert count(page) == len(expect(rows, employer=employer, location="new york", q="analyst"))
    page.click("#reset")
    assert count(page) == len(expect(rows))
    page.fill("input[name=q]", "credit risk")
    assert count(page) == len(expect(rows, q="credit risk"))


@pytest.mark.parametrize("days", ["0", "max3", "max7", "max14", "max30", "min8", "min31"])
def test_days_open_filter(page, fake_site, days):
    rows = oracle.read(fixtures.multi_day()[0])
    visit(page, fake_site.url + "browse.html?scope=all")
    page.select_option("select[name=days]", days)
    assert set(ids(page)) == expect(rows, "all", days=days)


def test_combined_filters_chips_and_reset(page, fake_site):
    rows = oracle.read(fixtures.multi_day()[0])
    visit(page, fake_site.url + "browse.html")
    page.check("input[name=scope][value=all]", force=True)
    page.select_option("select[name=employer]", "Charlie Example")
    page.fill("input[name=location]", "remote")
    page.fill("input[name=q]", "analyst")
    assert set(ids(page)) == expect(rows, "all", "analyst", "Charlie Example", "remote")
    assert "employer=Charlie" in page.url
    assert page.locator("#chips button").count() == 4
    page.click("#chips button[aria-label^='Remove filter Title']")
    assert set(ids(page)) == expect(rows, "all", "", "Charlie Example", "remote")
    assert page.input_value("input[name=q]") == ""
    page.reload()
    page.wait_for_selector("body[data-ready='1']")
    assert set(ids(page)) == expect(rows, "all", "", "Charlie Example", "remote")
    page.click("#reset")
    assert page.locator("#chips button").count() == 0 and "?" not in page.url
    assert set(ids(page)) == expect(rows)
    page.fill("input[name=q]", "no such title")
    assert "No postings match" in page.inner_text("#list") and page.is_disabled("#export")


SORTS = {
    "first-new": lambda r: (inverted(r["first_seen"]), inverted(r["posted_date"])),
    "first-old": lambda r: (r["first_seen"], r["posted_date"] or "~"),
    "posted": lambda r: (inverted(r["posted_date"]),),
    "posted-old": lambda r: (r["posted_date"] or "~",),
    "days": lambda r: (-r["days"], r["posted_date"] or "~"),
    "employer": lambda r: (r["employer"].lower(),),
    "title": lambda r: (r["title"].lower(),),
}


def inverted(text):
    """Newest first, with missing dates last."""
    return -int(text.replace("-", "")) if text else 1


@pytest.mark.parametrize("order", list(SORTS))
def test_every_sort_order(page, fake_site, order):
    rows = oracle.open_rows(oracle.read(fixtures.multi_day()[0]))
    by_id = {r["posting_id"]: r for r in rows}
    visit(page, fake_site.url + "browse.html?scope=all")
    page.select_option("#sort", order)
    shown = ids(page)
    assert sorted(shown) == sorted(by_id)
    keys = [SORTS[order](by_id[i]) for i in shown]
    # Titles beginning with punctuation sort by locale rules, so they are skipped here.
    if order == "title":
        keys = [k for k in keys if k[0][0].isalpha()]
    assert keys == sorted(keys)


def test_default_sort_is_newest_first_seen(page, fake_site):
    visit(page, fake_site.url + "browse.html")
    assert page.input_value("#sort") == "first-new"
    assert "Mar 16, 2030" in page.inner_text(".result >> nth=0")


def test_pagination(page, fake_site):
    rows = oracle.read(fixtures.multi_day()[0])
    visit(page, fake_site.url + "browse.html?scope=all")
    assert page.locator(".result").count() == 50
    shown = ids(page)
    assert len(shown) == len(set(shown)) == len(expect(rows, "all"))
    page.fill("input[name=q]", "role")
    assert "Page 1 of" in page.inner_text("#pager")


def test_posting_and_first_seen_dates_are_distinct_and_nothing_is_invented(page, fake_site):
    visit(page, fake_site.url + "browse.html?q=treasury")
    text = page.inner_text(".result")
    assert "Posted\nNot given" in text and "First seen\nMar 12, 2030" in text
    for word in ("salary", "remote-friendly", "requirements"):
        assert word not in page.inner_text("#app").lower()


def test_external_text_and_links_are_not_executed(page, fake_site):
    visit(page, fake_site.url + "browse.html")
    result = page.locator('.result[data-id="charlie:100"]')
    assert fixtures.HOSTILE in result.inner_text()
    assert result.locator("img, a").count() == 0
    assert page.evaluate("window.__pwned") is None


def test_shortlist_persists_and_filters(page, fake_site):
    visit(page, fake_site.url + "browse.html")
    star = page.locator('.result[data-id="alpha:0"] .star')
    star.focus()
    page.keyboard.press("Enter")
    assert star.get_attribute("aria-pressed") == "true"
    page.locator('.result[data-id="charlie:101"] .star').click()
    page.reload()
    page.wait_for_selector("body[data-ready='1']")
    assert star.get_attribute("aria-pressed") == "true"
    assert page.inner_text("#shortlist-count") == "2"
    page.check("input[name=shortlist]")
    assert sorted(ids(page)) == ["alpha:0", "charlie:101"]
    star.click()
    assert ids(page) == ["charlie:101"]
    page.locator(".result .star").click()
    assert "shortlist is empty" in page.inner_text("#list")


def test_removed_shortlisted_postings_are_reported_not_listed(page, fake_site):
    visit(page, fake_site.url + "browse.html")
    page.evaluate("localStorage.setItem('financeradar.shortlist.v1', JSON.stringify(['alpha:1']))")
    page.reload()
    page.wait_for_selector("body[data-ready='1']")
    assert "1 shortlisted posting has since been removed" in page.inner_text("#tracking-note")
    assert 'alpha:1' not in ids(page)


def test_corrupt_or_blocked_storage_is_tolerated(page, fake_site):
    page.add_init_script("localStorage.setItem('financeradar.shortlist.v1', 'not json')")
    visit(page, fake_site.url + "browse.html")
    assert page.inner_text("#shortlist-count") == "0"
    page.add_init_script("Storage.prototype.setItem = () => { throw new Error('blocked') }; Storage.prototype.getItem = () => null")
    page.reload()
    page.wait_for_selector("body[data-ready='1']")
    page.locator(".result .star >> nth=0").click()
    assert "blocking storage" in page.inner_text("#tracking-note")


def test_csv_export_matches_the_filtered_list(page, fake_site):
    visit(page, fake_site.url + "browse.html")
    page.select_option("select[name=employer]", "Charlie Example")
    shown = count(page)
    with page.expect_download() as download:
        page.click("#export")
    text = open(download.value.path(), encoding="utf-8", newline="").read()
    exported = list(csv.DictReader(io.StringIO(text.lstrip("﻿"), newline="")))
    assert len(exported) == shown
    titles = {r["title"] for r in exported}
    assert fixtures.HOSTILE in titles                       # commas and quotes survive
    assert "'=SUM(A1) Treasury Analyst" in titles           # formulas are neutralised
    assert download.value.suggested_filename == f"financeradar-{fixtures.when(fixtures.LAST)}.csv"
