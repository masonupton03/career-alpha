import json
import struct

import fixtures
import oracle
from conftest import visit
from financeradar.config import ROOT

READY = "navigator.serviceWorker.ready.then(() => true)"
CONTROLLED = "() => navigator.serviceWorker.controller !== null"


def install(page, url):
    visit(page, url)
    page.evaluate(READY)
    page.wait_for_function(CONTROLLED)


def reload(page):
    page.reload()
    page.wait_for_selector("body[data-ready]")


def tolerate_network_errors(page):
    page.problems[:] = [p for p in page.problems if "ERR_CONNECTION_REFUSED" not in p and "ERR_INTERNET_DISCONNECTED" not in p]


def test_manifest_and_icons():
    site = ROOT / "site"
    manifest = json.loads((site / "manifest.webmanifest").read_text())
    assert manifest["name"] == "FinanceRadar" and manifest["display"] == "standalone"
    assert manifest["start_url"].startswith("./") and manifest["scope"] == "./"
    sizes = {}
    for icon in manifest["icons"]:
        assert not icon["src"].startswith("/")
        data = (site / icon["src"]).read_bytes()
        if icon["src"].endswith(".png"):
            width, height = struct.unpack(">II", data[16:24])
            assert f"{width}x{height}" == icon["sizes"]
            sizes[icon["purpose"], width] = True
    assert {("any", 192), ("any", 512), ("maskable", 512)} <= set(sizes)
    for page in ("index.html", "browse.html", "market.html"):
        assert 'rel="manifest" href="manifest.webmanifest"' in (site / page).read_text()


def test_chromium_accepts_the_app_as_installable(make_page, make_site):
    page = make_page(workers="allow")
    install(page, make_site().url + "index.html")
    session = page.context.new_cdp_session(page)
    assert session.send("Page.getAppManifest")["errors"] == []
    errors = session.send("Page.getInstallabilityErrors")["installabilityErrors"]
    assert [e["errorId"] for e in errors if e["errorId"] != "in-incognito"] == []


def test_every_page_works_offline_after_one_visit(make_page, make_site):
    site = make_site()
    page = make_page(workers="allow")
    install(page, site.url + "index.html")
    online = page.inner_text('[data-kpi="open"] .kpi-value')
    assert page.locator("#offline-pill").is_hidden()
    site.stop()
    reload(page)
    assert page.inner_text('[data-kpi="open"] .kpi-value') == online
    assert "saved from the run of Mar 16, 2030" in page.inner_text("#notices")
    assert page.locator("#offline-pill").is_visible()
    # Pages never opened while online, including with filters in the address.
    for name in ("browse.html?scope=all", "market.html", "market.html?demo=1", ""):
        visit(page, site.url + name)
        assert page.get_attribute("body", "data-ready") == "1", name
        assert page.locator("#content").is_visible()
    tolerate_network_errors(page)


def test_offline_event_shows_the_indicator(make_page, make_site):
    page = make_page(workers="allow")
    install(page, make_site().url + "index.html")
    page.context.set_offline(True)
    page.wait_for_selector("#offline-pill", state="visible")
    page.context.set_offline(False)
    page.wait_for_selector("#offline-pill", state="hidden")


def test_new_data_replaces_the_saved_copy(make_page, make_site):
    site = make_site(fixtures.baseline_only())
    page = make_page(workers="allow")
    install(page, site.url + "index.html")
    assert page.inner_text('[data-kpi="open"] .kpi-value') == "5"
    history, status = fixtures.multi_day()
    site.write(history, status)
    expected = f"{len(oracle.open_rows(oracle.read(history)))}"
    reload(page)  # a single reload while online must show the new run
    assert page.inner_text('[data-kpi="open"] .kpi-value') == expected
    assert "Offline" not in page.inner_text("#notices")
    site.stop()
    reload(page)  # and offline now serves the newest copy that was loaded
    assert page.inner_text('[data-kpi="open"] .kpi-value') == expected
    tolerate_network_errors(page)


def test_a_new_release_replaces_old_caches_only(make_page, make_site):
    site = make_site()
    page = make_page(workers="allow")
    install(page, site.url + "index.html")
    page.evaluate("Promise.all([caches.open('someone-elses-cache'), caches.open('financeradar-shell-old')])")
    before = page.evaluate("caches.keys()")
    worker = site.out / "sw.js"
    version = worker.read_text().split('const VERSION = "')[1].split('"')[0]
    worker.write_text(worker.read_text().replace(version, "nextrelease"))
    page.evaluate("navigator.serviceWorker.ready.then((r) => r.update())")
    page.evaluate("""async () => {
        for (let i = 0; i < 100; i++) {
            const k = await caches.keys();
            if (k.includes('financeradar-shell-nextrelease') && !k.includes('financeradar-shell-old')) return;
            await new Promise((r) => setTimeout(r, 100));
        }
        throw new Error('the new release never replaced the old cache: ' + await caches.keys());
    }""")
    after = page.evaluate("caches.keys()")
    assert f"financeradar-shell-{version}" in before and f"financeradar-shell-{version}" not in after
    assert "someone-elses-cache" in after and "financeradar-data-v1" in after


def test_build_gives_the_worker_a_content_version(make_site):
    first, second = make_site(), make_site(fixtures.baseline_only())
    text = (first.out / "sw.js").read_text()
    assert "__VERSION__" not in text and "__FILES__" not in text
    assert text == (second.out / "sw.js").read_text()  # data changes do not force a reinstall
    listed = json.loads(text.split("const FILES = ")[1].split(";\n")[0])
    shipped = {p.relative_to(first.out).as_posix() for p in first.out.rglob("*") if p.is_file()}
    assert set(listed) == shipped - {"sw.js", "data/history.csv", "data/status.json"}


def test_works_under_a_project_subdirectory(make_page, make_site):
    site = make_site(subdirectory="finance-radar")
    page = make_page(workers="allow")
    install(page, site.url + "index.html")
    assert page.evaluate("navigator.serviceWorker.ready.then((r) => r.scope)") == site.url
    for name in ("Browse", "Market", "Today"):
        page.click(f"nav >> text={name}")
        page.wait_for_selector(f"body[data-page={name.lower()}][data-ready='1']")
        assert page.url.startswith(site.url)
    visit(page, site.url)
    assert all(p.startswith("/finance-radar/") for p in site.server.paths), site.server.paths
    site.stop()
    visit(page, site.url + "market.html")
    assert page.get_attribute("body", "data-ready") == "1"
    tolerate_network_errors(page)
