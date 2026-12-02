import os

import pytest

import fixtures
from financeradar.config import ROOT
from site_server import Site

# Printed by Playwright itself in the tests that switch service workers off.
BLOCKED_NOTICE = "Service Worker registration blocked by Playwright"


@pytest.fixture(scope="session")
def browser():
    required = os.environ.get("FINANCERADAR_REQUIRE_BROWSER") == "1"
    try:
        from playwright import sync_api
    except ImportError:
        if required:
            raise
        pytest.skip("Playwright is not installed")
    with sync_api.sync_playwright() as playwright:
        try:
            instance = playwright.chromium.launch()
        except sync_api.Error as error:
            if required:
                raise
            pytest.skip(f"Chromium is not installed: {str(error).splitlines()[0]}")
        yield instance
        instance.close()


def real_data():
    return tuple((ROOT / name).read_text(encoding="utf-8") for name in ("data/history.csv", "data/status.json"))


@pytest.fixture(scope="session")
def real_site(tmp_path_factory):
    site = Site(tmp_path_factory.mktemp("real"), real_data())
    yield site
    site.stop()


@pytest.fixture(scope="session")
def fake_site(tmp_path_factory):
    site = Site(tmp_path_factory.mktemp("fake"), fixtures.multi_day())
    yield site
    site.stop()


@pytest.fixture
def make_site(tmp_path):
    made = []

    def factory(data=None, subdirectory=""):
        site = Site(tmp_path / f"site{len(made)}", data or fixtures.multi_day(), subdirectory)
        made.append(site)
        return site

    yield factory
    for site in made:
        site.stop()


@pytest.fixture
def make_page(browser):
    """New isolated browser pages. Any script error or console error fails the test."""
    contexts, problems = [], []

    def factory(width=1280, height=900, scheme="dark", workers="block", **options):
        context = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme,
                                      service_workers=workers, **options)
        context.set_default_timeout(10000)
        page = context.new_page()
        page.on("pageerror", lambda error: problems.append(str(error)))
        page.on("console", lambda m: problems.append(m.text)
                if m.type in ("error", "warning") and m.text != BLOCKED_NOTICE else None)
        page.problems = problems
        contexts.append(context)
        return page

    yield factory
    for context in contexts:
        context.close()
    assert not problems, problems


@pytest.fixture
def page(make_page):
    return make_page()


def visit(page, url):
    page.goto(url)
    page.wait_for_selector("body[data-ready]")
    return page
