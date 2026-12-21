"""Run with `python -m pytest tests/test_website.py` and Playwright Chromium.

Set BROWSER_CHANNEL to use a local browser and AXE_SCRIPT to a local axe.min.js
for additional accessibility checks. No production servers or credentials needed.
"""
import json
import os
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import sync_playwright

from handover.site import DOCS, SiteHandler


def data(name):
    return json.loads((Path(DOCS) / "data" / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def site():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SiteHandler, directory=DOCS)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/tiger-shell/"
        finally:
            server.shutdown()
            thread.join()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as engine:
        instance = engine.chromium.launch(channel=os.getenv("BROWSER_CHANNEL"))
        yield instance
        instance.close()


def test_pages_and_links(browser, site):
    page = browser.new_page(reduced_motion="reduce")
    errors, links, targets = [], set(), {}
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    for file in Path(DOCS).rglob("*.html"):
        path = file.relative_to(DOCS).as_posix().removesuffix("index.html")
        assert page.goto(site + path).ok
        assert page.locator("h1").count() == 1
        if path == "roadmap/":
            page.wait_for_selector("#m9")
            assert page.locator(".progress h2").count() == 2
        if path.startswith("manual/") and path != "manual/":
            page.wait_for_selector(".adjacent")
            assert page.locator(".chapters-nav a[aria-current]").count() == 1
        if path == "toolbox/":
            page.locator("#more").click()
            page.locator(".tool > button").evaluate_all("buttons => buttons.forEach(b => b.click())")
            assert page.locator(".detail").count() == len(data("tools")["tools"])
        page.evaluate("document.fonts.ready")
        for width in (320, 360, 390, 760, 768, 860, 861, 960, 961, 1024, 1100, 1280, 1440, 1920):
            page.set_viewport_size({"width": width, "height": 850})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (path, width)
        if script := os.getenv("AXE_SCRIPT"):
            page.add_script_tag(path=script)
            assert not page.evaluate("async () => (await axe.run()).violations.map(v => v.id)"), path
        links.update(page.locator("a[href]").evaluate_all("all => all.map(a => a.href)"))
        ids = page.locator("[id]").evaluate_all("all => all.map(el => el.id)")
        assert len(set(ids)) == len(ids), path
        targets[site + path] = set(ids)
    assert not errors
    for link in links:
        url = urlsplit(link)
        assert url.scheme in ("https", "http") and url.hostname, link
        if url.hostname == "127.0.0.1":
            key = link.split("#")[0].split("?")[0]
            assert key in targets or key == site + "data/tools.json", link
            if url.fragment:
                assert url.fragment in targets[key], link
        else:
            assert url.scheme == "https" and not url.path.endswith((".gz", ".zip", ".exe", ".deb")), link
    page.close()


def test_without_scripts(browser, site):
    page = browser.new_page(java_script_enabled=False, viewport={"width": 320, "height": 700})
    page.goto(site + "manual/")
    assert page.locator(".nav a:visible").count() == 8
    assert not page.locator(".menu").is_visible()
    assert not page.locator("input").is_visible()
    written = [p["slug"] + "/" for c in data("manual")["chapters"] for p in c["pages"] if p["written"]]
    assert page.locator("#chapters a").evaluate_all("all => all.map(a => a.getAttribute('href'))") == written
    page.goto(site + "toolbox/")
    assert page.locator("#basic a:visible").count() == 2
    assert not page.locator("input").is_visible()
    page.goto(site + "download/")
    assert page.locator("#apk .mono").inner_text() == data("android-release")["size"]
    assert not page.locator("#apk a").count()
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(site + "manual/security/")
    assert page.locator("article").bounding_box()["width"] == 680
    page.close()


def test_keyboard(browser, site):
    page = browser.new_page(viewport={"width": 360, "height": 720}, reduced_motion="reduce")
    press = page.keyboard.press
    page.goto(site)
    for selector in (".skip", ".brand", ".menu"):
        press("Tab")
        assert page.locator(f"{selector}:focus").count() == 1
    press("Enter")
    press("Tab")
    assert page.locator("#links a:focus").inner_text() == "The desk"
    press("Escape")
    assert page.locator(".menu:focus").get_attribute("aria-expanded") == "false"
    for key in ("Enter", "Tab", "Tab", "Enter"):
        press(key)
    page.wait_for_url(site + "toolbox/")
    page.wait_for_selector("#tools button")
    press("/")
    assert page.locator("#query:focus").count() == 1
    press("ArrowDown")
    press("Enter")
    assert page.locator(".tool button:focus").get_attribute("aria-expanded") == "true"
    press("ArrowUp")
    page.keyboard.type("exiv2")
    press("Enter")
    assert page.locator(".tool button:focus strong").inner_text().lower() == "exiv2"
    assert "?q=exiv2" in page.url
    page.goto(site + "manual/")
    page.wait_for_selector("#query")
    press("/")
    page.keyboard.type("desk command terminal")
    press("Tab")
    assert page.locator("#chapters a:focus").get_attribute("href") == "desk-command/"
    press("Enter")
    page.wait_for_selector(".chapters-nav summary")
    labels = page.locator(".snippet button").evaluate_all("all => all.map(b => b.getAttribute('aria-label'))")
    assert len(labels) == len(set(labels)) == 3
    page.goto(site + "roadmap/#m4")
    page.wait_for_selector("#m4-items")
    assert page.locator("#m4 button").get_attribute("aria-expanded") == "true"
    page.close()


def test_later_links_and_catalogue(browser, site):
    page = browser.new_page()
    count = len(data("tools")["tools"])
    page.goto(site, wait_until="networkidle")
    assert page.locator("[data-tool-count]").inner_text() == str(count)
    assert "Each catalogue entry counts once" in page.locator(".numbers").inner_text()
    for key, total in {"L01": 2, "L02": 6, "L03": 1, "L06": 2, "L07": 4, "L09": 1, "ingle": 2}.items():
        marks = page.locator(f'a.later[href="roadmap/#{key}"]')
        assert marks.all_inner_texts() == ["Later"] * total
    page.locator('a.later[href="roadmap/#L01"]').first.click()
    page.wait_for_selector("#L01.linked")
    assert page.url == site + "roadmap/#L01"
    assert 0 <= page.locator("#L01").bounding_box()["y"] < 160
    page.goto(site + "toolbox/", wait_until="networkidle")
    assert page.locator("#title").inner_text() == f"Everything, {count} tools"
    page.close()


def test_tool_questions(browser, site):
    page = browser.new_page()
    page.goto(site + "toolbox/", wait_until="networkidle")
    catalogue = data("tools")
    names = {tool["id"]: tool["name"] for tool in catalogue["tools"]}
    for question in catalogue["asks"]:
        page.fill("#query", question["say"].replace("'", "’") + "?")
        assert page.locator(".tool button strong").all_text_contents() == [names[k] for k in question["tools"]]
    page.close()


@pytest.mark.parametrize("mirror", ["", "https://example.org/system.iso",
                                    "https://huggingface.co/buckets/example/test/resolve/0.1.0/system.iso"])
def test_unsigned_iso(browser, site, mirror):
    page = browser.new_page(viewport={"width": 320, "height": 720})
    release = dict(data("release"), available=True, signed=False, parts=15,
                   file="tiger-shell-0.1.0-amd64.iso", sha256="a" * 64, bytes=14_650_000_000,
                   version="0.1.0", date="2026-12-20", url=mirror, size="14.65 GB",
                   backup="https://example.org/backup", checksums="https://example.org/checksums",
                   partChecksums="https://example.org/parts", notes="https://example.org/notes",
                   packages="https://example.org/packages")
    page.route("**/data/release.json?*", lambda route: route.fulfill(json=release))
    page.goto(site + "download/", wait_until="networkidle")
    assert "Unsigned preview" in page.locator("#lead").inner_text()
    assert page.locator("#actions a").count() == (2 if mirror else 1)
    assert page.locator("#actions a").first.get_attribute("href") == (mirror or release["backup"])
    assert page.locator("#actions a").last.get_attribute("href") == release["backup"]
    assert ("Hugging Face" in page.locator("#download-help").inner_text()) == ("huggingface.co" in mirror)
    assert page.locator("#check-image p a").bounding_box()["width"] > 60
    assert page.locator("#image a").get_attribute("href") == (mirror or release["backup"])
    assert page.locator("#checks a").all_text_contents() == ["ISO", "Parts"]
    assert "15 numbered parts" in page.locator("#check-image").inner_text()
    assert "gpg" not in page.locator("#check-image").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.goto(site + "manual/security/#check-a-download", wait_until="networkidle")
    assert "unsigned preview" in page.locator("#release-key").inner_text()
    assert not page.locator("#signed-checks").is_visible()
    page.close()


@pytest.mark.parametrize("desktop,phone,signed,apk_label", [
    (False, False, False, None),
    (True, False, True, None),
    (False, True, True, "Download the APK"),
    (True, True, True, "Download the APK"),
    (False, True, False, "Unsigned APK"),
    (True, True, False, "Unsigned APK"),
    (False, "true", False, None),
    (True, True, None, None),
    (True, True, "false", None),
])
def test_release_states(browser, site, desktop, phone, signed, apk_label):
    page = browser.new_page(viewport={"width": 320, "height": 720})

    def handler(obj):
        return lambda route: route.fulfill(json=obj)

    for name, enabled in (("release", desktop), ("android-release", phone)):
        release = dict(data(name), available=enabled, version="1.2.3", date="2026-01-02",
                       file="tiger-shell-1.2.3-amd64.iso", sha256="a" * 64, fingerprint="B" * 40)
        for key in ("url", "checksums", "signature", "torrent", "publicKey", "packages", "notes"):
            release[key] = f"https://example.org/{key}"
        if name == "release":
            release["signed"] = True
        if name == "android-release":
            release["url"] = "https://example.org/phone.apk"
            release.pop("signed", None)
            if signed is not None:
                release["signed"] = signed
        page.route(f"**/data/{name}.json?*", handler(release))
    page.goto(site + "download/", wait_until="networkidle")
    assert page.locator("#image a").count() == int(desktop)
    apk = page.locator("#apk a")
    if apk_label:
        assert apk.all_text_contents() == [apk_label]
        assert apk.get_attribute("href") == "https://example.org/phone.apk"
        assert page.locator("#files").inner_text() == "Downloads"
    else:
        assert not apk.count()
        status = "Planned" if signed is True else "Being signed. Not installable yet"
        assert page.locator("#apk .file").inner_text() == status
    assert page.locator("#fingerprint").is_visible() == desktop
    assert page.locator("#checks a").count() == int(desktop) * 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if desktop:
        assert page.locator("#write-image").inner_text() == "tiger-shell-1.2.3-amd64.iso"
        page.goto(site + "manual/security/#check-a-download", wait_until="networkidle")
        assert page.locator("#release-key code").inner_text() == "B" * 40
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.goto(site, wait_until="networkidle")
        assert page.locator("a[data-release]").first.inner_text() == "Get Tiger Shell 1.2.3"
    page.close()
