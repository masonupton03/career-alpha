"""The product name, and what carries over from the project's earlier name."""

import json
import re

import pytest

from conftest import visit
from careeralpha.config import ROOT

SUBTITLE = "Finance Career Intelligence"
TAGLINE = "Discover opportunities. Analyze the market. Find your edge."
OLD = "finance" + "radar"


@pytest.mark.parametrize("name, title", [("index.html", "Today"), ("browse.html", "Browse"), ("market.html", "Market")])
def test_every_page_carries_the_brand(page, fake_site, name, title):
    visit(page, fake_site.url + name)
    assert page.title() == f"{title} · CareerAlpha"
    assert page.inner_text(".brand-name") == "CareerAlpha" and page.inner_text(".brand-name b") == "Alpha"
    assert page.inner_text(".brand-sub") == SUBTITLE
    assert TAGLINE in page.inner_text("footer")
    assert page.get_attribute("meta[name=application-name]", "content") == "CareerAlpha"
    assert "radar" not in page.inner_text("body").lower()
    colour = page.evaluate("getComputedStyle(document.querySelector('.brand-name b')).color")
    assert colour == "rgb(52, 199, 148)"  # emerald, dark theme


def test_manifest_names():
    manifest = json.loads((ROOT / "site/manifest.webmanifest").read_text())
    assert manifest["name"] == manifest["short_name"] == "CareerAlpha"
    assert manifest["description"] == f"{SUBTITLE}. {TAGLINE}"


def test_the_earlier_name_survives_only_for_migration():
    found = {}
    for path in (ROOT / "site").rglob("*"):
        if path.is_file() and path.suffix != ".png":
            lines = [l for l in path.read_text().splitlines() if re.search("(?i)finance[-_ ]?radar", l)]
            if lines:
                found[path.name] = len(lines)
    assert found == {"theme.js": 1, "sw.js": 1}


def test_saved_theme_and_shortlist_are_migrated(page, fake_site):
    visit(page, fake_site.url + "browse.html")
    page.evaluate("""old => { localStorage.clear();
        localStorage.setItem(old + '.theme', 'light');
        localStorage.setItem(old + '.shortlist.v1', JSON.stringify(['alpha:0'])); }""", OLD)
    page.reload()
    page.wait_for_selector("body[data-ready='1']")
    assert page.evaluate("document.documentElement.dataset.theme") == "light"
    assert page.inner_text("#shortlist-count") == "1"
    assert page.get_attribute('.result[data-id="alpha:0"] .star', "aria-pressed") == "true"
    assert page.evaluate("Object.keys(localStorage).sort()") == ["careeralpha.shortlist.v1", "careeralpha.theme"]


def test_newer_preferences_are_never_overwritten(page, fake_site):
    visit(page, fake_site.url + "browse.html")
    page.evaluate("""old => { localStorage.setItem(old + '.theme', 'light');
        localStorage.setItem('careeralpha.theme', 'dark'); }""", OLD)
    page.reload()
    page.wait_for_selector("body[data-ready='1']")
    assert page.evaluate("document.documentElement.dataset.theme") == "dark"


def test_caches_from_the_earlier_name_are_cleared(make_page, make_site):
    site = make_site()
    page = make_page(workers="allow")
    page.goto(site.url + "manifest.webmanifest")  # same origin, no worker yet
    page.evaluate("old => Promise.all([caches.open(old + '-shell-abc'), caches.open(old + '-data-v1'), caches.open('other')])", OLD)
    visit(page, site.url + "index.html")
    page.evaluate("navigator.serviceWorker.ready.then(() => true)")
    page.wait_for_function("() => navigator.serviceWorker.controller !== null")
    names = page.evaluate("caches.keys()")
    assert not any(n.startswith(OLD) for n in names) and "other" in names
    assert "careeralpha-data-v1" in names
