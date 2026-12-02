import json

import pytest

import fixtures
import oracle
from conftest import real_data, visit


def kpi(page, key):
    return page.inner_text(f'[data-kpi="{key}"] .kpi-value')


@pytest.mark.parametrize("which", ["real", "fake"])
def test_headline_figures_match_the_data(page, which, request):
    site = request.getfixturevalue(f"{which}_site")
    history, status_text = real_data() if which == "real" else fixtures.multi_day()
    rows, status = oracle.read(history), json.loads(status_text)
    visit(page, site.url + "index.html")
    end = status["run_time"][:10]
    opened = oracle.open_rows(rows)
    role = sum(r["in_role"] == "true" for r in opened)
    baseline = status["first_run_date"] == end
    assert kpi(page, "open") == f"{len(opened):,}"
    assert kpi(page, "role") == f"{role:,}"
    share = float(page.inner_text('[data-kpi="role"] .kpi-detail').split("%")[0])
    assert share == pytest.approx(100 * role / len(opened), abs=0.051)
    # The four counts come from the status file, which must itself agree with the history.
    for key, field in (("open", "open"), ("new", "new_today"), ("removed", "removed_today"), ("days", "days_with_success")):
        assert kpi(page, key) == f"{status[field]:,}"
    assert status["new_today"] == oracle.new_on(rows, end) and status["removed_today"] == oracle.removed_on(rows, end)
    assert ("nothing can be new yet" in page.inner_text('[data-kpi="new"]')) == baseline
    assert kpi(page, "days") == str(status["days_with_success"])
    ok = sum(s["ok"] for s in status["sources"])
    assert kpi(page, "sources") == f"{ok}/{len(status['sources'])}"
    assert page.get_attribute("#run-time", "datetime") == status["run_time"]
    assert "disagree" not in page.inner_text("#notices")


@pytest.mark.parametrize("which", ["real", "fake"])
def test_source_health_lists_every_employer(page, which, request):
    site = request.getfixturevalue(f"{which}_site")
    history, status_text = real_data() if which == "real" else fixtures.multi_day()
    rows, status = oracle.read(history), json.loads(status_text)
    visit(page, site.url + "index.html")
    shown = page.eval_on_selector_all("#health tbody tr", """rows => rows.map(r =>
        [r.dataset.source, r.dataset.ok, ...[...r.querySelectorAll('td')].slice(1).map(c => c.textContent)])""")
    expected = {}
    for source in status["sources"]:
        role = sum(r["source"] == source["name"] and r["status"] == "open" and r["in_role"] == "true" for r in rows)
        expected[source["name"]] = [str(source["ok"]).lower(), f"{source['count']:,}" if source["ok"] else "—", f"{role:,}"]
    assert {s[0]: s[1:] for s in shown} == expected


def test_new_and_removed_lists_with_application_links(page, fake_site):
    rows = oracle.read(fixtures.multi_day()[0])
    end = fixtures.when(fixtures.LAST)
    visit(page, fake_site.url + "index.html")
    for kind, field in (("new", "first_seen"), ("removed", "removed_date")):
        expected = [r for r in rows if r[field] == end and (kind == "removed" or r["first_run"] == "false")]
        role = [r for r in expected if r["in_role"] == "true"]
        assert page.locator(f"#{kind}-list .posting").count() == len(expected)  # the whole list by default
        if role:
            page.click(f"#{kind}-scope >> text=Finance ({len(role)})")
            assert page.locator(f"#{kind}-list .posting").count() == len(role)
            page.click(f"#{kind}-scope >> text=All ({len(expected)})")
        links = page.locator(f"#{kind}-list a.job-title")
        assert sorted(links.evaluate_all("a => a.map(x => x.href)")) == sorted(r["url"] for r in expected)
        assert set(links.evaluate_all("a => a.map(x => x.target + ' ' + x.rel)")) == {"_blank noopener noreferrer"}
    assert "1 of 3 sources failed" in page.inner_text("#notices")


def test_baseline_run_explains_itself(page, make_site):
    site = make_site(fixtures.baseline_only())
    visit(page, site.url + "index.html")
    assert kpi(page, "new") == "0" and kpi(page, "removed") == "0" and kpi(page, "days") == "1"
    assert "Days with a successful run" in page.inner_text('[data-kpi="days"]')
    assert "first collection" in page.inner_text("#new-list")
    assert "first collection" in page.inner_text("#removed-list")


def test_disagreement_between_status_and_history_is_reported(page, make_site):
    history, status = fixtures.multi_day()
    wrong = json.loads(status) | {"open": 1}
    visit(page, make_site((history, json.dumps(wrong))).url + "index.html")
    assert "disagree on open" in page.inner_text("#notices")
    assert kpi(page, "open") == "1"  # shown as the status file records it


def test_navigation_reaches_every_page(page, fake_site):
    visit(page, fake_site.url + "index.html")
    for name in ("Browse", "Market", "Today"):
        page.click(f"nav[aria-label=Primary] >> text={name}")
        page.wait_for_selector("body[data-ready='1']")
        assert page.title() == f"{name} · CareerAlpha"
        assert page.inner_text("nav [aria-current=page]") == name
    page.click("a.jump >> text=Read the market report")
    page.wait_for_selector("body[data-page=market][data-ready='1']")


def test_every_internal_link_resolves(page, fake_site):
    seen = set()
    for name in ("index.html", "browse.html", "market.html"):
        visit(page, fake_site.url + name)
        seen |= set(page.eval_on_selector_all("a[href]", "(a, base) => a.map(x => x.href)", fake_site.url))
    internal = {link.split("#")[0] for link in seen if link.startswith(fake_site.url)}
    assert internal
    for link in internal:
        assert page.request.get(link).ok, link
