"""Split: export a group as a PDF or a full PNG image, made on the device."""
import datetime
import re

from playwright.sync_api import sync_playwright


def _open(browser, url):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.clock.set_fixed_time(datetime.datetime(2026, 11, 29, 19, 30))
    page.goto(url, wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    return page, errors


def _open_goa(page):
    page.evaluate("() => { location.hash = '#/split/grp_goa'; }")
    page.wait_for_selector(".split-page")
    page.wait_for_timeout(200)


def test_export_pdf_has_valid_structure_and_content(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _open_goa(page)
        page.click("button:has-text('Export')")
        page.wait_for_selector("text=Save as PDF")
        with page.expect_download() as info:
            page.click("button:has-text('Save as PDF')")
        download = info.value
        assert download.suggested_filename.endswith(".pdf")
        data = open(download.path(), "rb").read()
        assert data.startswith(b"%PDF-1.4")
        assert data.rstrip().endswith(b"%%EOF")
        text = data.decode("latin-1")
        assert "Goa trip" in text
        assert "Balances" in text and "Settle up" in text and "Expenses" in text
        # xref offsets must point at "N 0 obj" for every object
        start = int(re.search(r"startxref\n(\d+)", text).group(1))
        assert text[start:start + 4] == "xref"
        for m in re.finditer(r"^(\d{10}) 00000 n $", text, re.M):
            off = int(m.group(1))
            assert re.match(r"\d+ 0 obj", text[off:off + 12]), off
        assert not errors, errors
        browser.close()


def test_export_full_image_png(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _open_goa(page)
        page.click("button:has-text('Export')")
        page.wait_for_selector("text=Save as full image")
        with page.expect_download() as info:
            page.click("button:has-text('Save as full image')")
        download = info.value
        assert download.suggested_filename.endswith(".png")
        data = open(download.path(), "rb").read()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
        assert width == 1190
        assert height > 400
        assert not errors, errors
        browser.close()
