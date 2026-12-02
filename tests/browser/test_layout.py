import pytest

from conftest import visit

PAGES = ["index.html", "browse.html", "market.html", "market.html?demo=1"]


def overflow(page):
    return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


@pytest.mark.parametrize("site", ["real_site", "fake_site"])
@pytest.mark.parametrize("width", [320, 375, 768, 1280])
@pytest.mark.parametrize("name", PAGES)
def test_no_horizontal_overflow(make_page, request, site, width, name):
    page = visit(make_page(width, 812), request.getfixturevalue(site).url + name)
    assert overflow(page) <= 0


def test_mobile_navigation_and_filters(make_page, fake_site):
    page = visit(make_page(375, 812, has_touch=True), fake_site.url + "index.html")
    for name in ("Browse", "Market", "Today"):
        link = page.locator("nav[aria-label=Primary] a", has_text=name)
        assert link.is_visible() and link.bounding_box()["height"] >= 44
    page.tap("nav >> text=Browse")
    page.wait_for_selector("body[data-page=browse][data-ready='1']")
    assert page.locator("select[name=employer]").is_hidden()
    page.tap("#filter-panel summary")
    page.select_option("select[name=employer]", "Alpha Example")
    assert overflow(page) <= 0


def test_theme_follows_the_system_then_persists(make_page, fake_site):
    page = visit(make_page(scheme="light"), fake_site.url + "index.html")
    theme = "document.documentElement.dataset.theme"
    assert page.evaluate(theme) == "light"
    page.click("#theme-toggle")
    assert page.evaluate(theme) == "dark"
    for name in ("browse.html", "market.html", "index.html"):
        visit(page, fake_site.url + name)
        assert page.evaluate(theme) == "dark"
    assert page.get_attribute("meta[name=theme-color]", "content") == "#0b1220"


CONTRAST = """() => {
  const parse = (c) => { const v = c.match(/[\\d.]+/g).map(Number); return c.startsWith('color(') ? [v[0]*255, v[1]*255, v[2]*255, v[3] ?? 1] : [v[0], v[1], v[2], v[3] ?? 1]; };
  const lum = (c) => { const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126*r + 0.7152*g + 0.0722*b; };
  const background = (node) => { for (; node; node = node.parentElement) { const c = parse(getComputedStyle(node).backgroundColor); if (c[3] > 0.5) return c; } return [255,255,255,1]; };
  const bad = [];
  for (const node of document.querySelectorAll('body *')) {
    const own = [...node.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!own || !node.checkVisibility() || node.closest('.visually-hidden, .skip, :disabled, option, noscript, svg')) continue;
    const style = getComputedStyle(node);
    const a = lum(parse(style.color).slice(0, 3)), b = lum(background(node).slice(0, 3));
    const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const size = parseFloat(style.fontSize);
    const need = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700) ? 3 : 4.5;
    if (ratio < need) bad.push(`${node.tagName}.${node.className} "${node.textContent.trim().slice(0, 30)}" ${ratio.toFixed(2)}`);
  }
  return [...new Set(bad)].slice(0, 20);
}"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("name", PAGES)
def test_text_contrast(make_page, fake_site, scheme, name):
    page = visit(make_page(scheme=scheme, reduced_motion="reduce"), fake_site.url + name)
    assert page.evaluate(CONTRAST) == []


@pytest.mark.parametrize("name", PAGES)
def test_controls_have_names_and_structure_is_sound(page, fake_site, name):
    visit(page, fake_site.url + name)
    unnamed = page.evaluate("""() => [...document.querySelectorAll('input, select, button, a[href]')].filter((n) =>
        !(n.getAttribute('aria-label') || n.textContent.trim() || [...(n.labels || [])].some((l) => l.textContent.trim())))
        .map((n) => n.outerHTML.slice(0, 80))""")
    assert unnamed == []
    assert page.locator("h1").count() == 1 and page.locator("main").count() == 1
    assert page.evaluate("(() => { const ids = [...document.querySelectorAll('[id]')].map(n => n.id); return ids.length - new Set(ids).size })()") == 0
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.className") == "skip"


@pytest.mark.parametrize("name", PAGES[:3])
def test_missing_history_shows_an_error_with_retry(make_page, make_site, name):
    site = make_site()
    (site.out / "data/history.csv").rename(site.out / "history.bak")
    page = make_page()
    visit(page, site.url + name)
    assert "could not be loaded" in page.inner_text("#notices")
    assert page.locator(".loading").count() == 0
    (site.out / "history.bak").rename(site.out / "data/history.csv")
    page.click("text=Retry")
    page.wait_for_selector("body[data-ready='1']")
    page.problems[:] = [p for p in page.problems if "404" not in p]


@pytest.mark.parametrize("name", PAGES[:3])
def test_malformed_data_is_handled(page, make_site, name):
    site = make_site()
    history = (site.out / "data/history.csv").read_text()
    site.write(history + "broken,row\n", "{not json")
    visit(page, site.url + name)
    notices = page.inner_text("#notices")
    assert "1 malformed row" in notices and "Run status is unavailable" in notices
    assert page.locator("#content").is_visible()
    site.write("a,b\n1,2\n")
    page.reload()
    page.wait_for_selector("body[data-ready='error']")
    assert "lacks columns" in page.inner_text("#notices")


def test_long_daily_charts_open_at_the_latest_date_on_a_phone(make_page, fake_site):
    page = visit(make_page(375, 812), fake_site.url + "market.html?demo=1")
    page.wait_for_function("""() => { const s = document.querySelector('#new .chart-scroll');
        return s.scrollWidth > s.clientWidth && s.scrollLeft >= s.scrollWidth - s.clientWidth - 2; }""")
