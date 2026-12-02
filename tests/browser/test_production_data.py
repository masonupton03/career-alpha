"""Every statistic and posting shown on Today and Browse, against the committed data.

The expected values come from the files in data/ using only the standard library.
"""

import gzip
import json
from collections import Counter

import pytest

import oracle
from conftest import real_data, visit
from financeradar.config import ROOT


@pytest.fixture(scope="module")
def data():
    history, status = real_data()
    return oracle.read(history), json.loads(status)


def latest_raw_ids():
    """Posting identifiers in each source's most recent raw snapshot, read directly."""
    found = {}
    for path in sorted((ROOT / "data/raw").glob("????-??-??/*.json.gz")):
        snapshot = json.loads(gzip.decompress(path.read_bytes()))
        ids = set()
        for page in snapshot["pages"]:
            body = json.loads(page["body"])
            ids |= {str(job["id"]) for job in (body["jobs"] if isinstance(body, dict) else body)}
        found[path.name.removesuffix(".json.gz")] = ids
    return found


def test_open_postings_are_exactly_those_in_the_latest_raw_snapshots(data):
    rows, status = data
    raw = latest_raw_ids()
    assert {s["name"] for s in status["sources"]} <= set(raw)
    for source, ids in raw.items():
        assert {r["source_id"] for r in rows if r["source"] == source and r["status"] == "open"} == ids, source
    assert status["open"] == sum(map(len, raw.values()))
    for entry in status["sources"]:
        assert entry["count"] == (len(raw[entry["name"]]) if entry["ok"] else 0)


def test_every_today_figure(page, real_site, data):
    rows, status = data
    opened = oracle.open_rows(rows)
    role = [r for r in opened if r["in_role"] == "true"]
    visit(page, real_site.url + "index.html")
    employers = len({r["employer"] for r in opened})
    assert page.inner_text('[data-kpi="open"] .kpi-detail') == f"at {employers} employer{'' if employers == 1 else 's'}"
    coverage = page.inner_text("#coverage")
    with_role = len({r["source"] for r in role})
    assert f"{len(status['sources'])} employers on the watch list. {with_role} ha" in coverage
    by_employer = Counter(r["employer"] for r in role)
    shown = page.eval_on_selector_all("#coverage .shares li", "l => l.map(x => x.querySelector('.share-row').innerText)")
    top = sorted(by_employer.values(), reverse=True)[:3]
    for line, expected in zip(shown, top, strict=True):
        name, figures = line.split("\n")
        count, share = figures.split(" · ")
        assert int(count) == by_employer[name] == expected
        assert float(share.rstrip("%")) == pytest.approx(100 * expected / len(role), abs=0.51)
    recent = page.eval_on_selector_all("#recent-list a.job-title", "a => a.map(x => x.getAttribute('href'))")
    dates = {r["url"]: r["posted_date"] for r in role}
    assert [dates[u] for u in recent] == sorted((r["posted_date"] for r in role), reverse=True)[:8]


def test_every_posting_card_on_browse(page, real_site, data):
    rows, _ = data
    expected = {r["posting_id"]: r for r in oracle.open_rows(rows)}
    visit(page, real_site.url + "browse.html?scope=all")
    cards = {}
    while True:
        for card in page.eval_on_selector_all(".result", """list => list.map((c) => ({
            id: c.dataset.id,
            title: c.querySelector('.job-title').firstChild.textContent,
            line: c.querySelector('.result-employer').textContent,
            employer: c.querySelector('.result-employer strong').textContent,
            dates: [...c.querySelectorAll('.result-dates dd')].map((d) => d.textContent),
            url: c.querySelector('a.apply')?.getAttribute('href') ?? '',
            finance: !!c.querySelector('.tag.role'),
        }))"""):
            assert card["id"] not in cards
            cards[card["id"]] = card
        following = page.locator("#pager button", has_text="Next")
        if not following.count() or following.is_disabled():
            break
        following.click()
    assert set(cards) == set(expected)
    pretty = page.evaluate("""dates => Object.fromEntries(dates.map(d => [d, new Date(d + 'T00:00:00Z')
        .toLocaleDateString('en-US', {month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC'})]))""",
        sorted({d for r in expected.values() for d in (r["posted_date"], r["first_seen"]) if d}))
    for key, row in expected.items():
        card = cards[key]
        assert card["title"] == (row["title"] or "(untitled posting)"), key
        assert card["employer"] == row["employer"]
        assert card["line"] == f"{row['employer']} · {row['location'] or 'Location not given'}"
        assert card["dates"] == [pretty.get(row["posted_date"], "Not given"), pretty[row["first_seen"]],
                                 f"{row['days']:,}" + ("+" if row["first_run"] == "true" else "")], key
        assert card["url"] == row["url"], key
        assert card["finance"] == (row["in_role"] == "true")


def test_browse_counts_for_every_employer(page, real_site, data):
    opened = oracle.open_rows(data[0])
    visit(page, real_site.url + "browse.html")
    offered = page.eval_on_selector_all("select[name=employer] option", "o => o.map(x => x.value).filter(Boolean)")
    assert sorted(offered) == sorted({r["employer"] for r in opened})
    for scope in ("role", "all"):
        page.check(f"input[name=scope][value={scope}]", force=True)
        for employer in offered:
            page.select_option("select[name=employer]", employer)
            matching = [r for r in opened if r["employer"] == employer and (scope == "all" or r["in_role"] == "true")]
            total = sum(scope == "all" or r["in_role"] == "true" for r in opened)
            assert page.inner_text("#result-count").startswith(f"{len(matching):,} of {total:,} open"), (scope, employer)
