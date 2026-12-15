"""Deep link #/capture?text=... adds an Inbox task, clears the hash, and ignores empty text."""
import urllib.parse

from playwright.sync_api import sync_playwright


def _open(browser, base):
    page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(urllib.parse.urljoin(base, "index.html"), wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    return page, errors


def _inbox_text(page):
    page.evaluate("() => { setNav('work'); }")
    page.wait_for_timeout(300)
    page.evaluate("() => { setWorkTab('Inbox'); }")
    page.wait_for_timeout(300)
    return page.evaluate("() => document.querySelector('.list') ? document.querySelector('.list').innerText : ''")


def test_capture_link_adds_inbox_task_and_clears_hash(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => { location.hash = '#/capture?text=' + encodeURIComponent('Buy milk & eggs'); }")
        page.wait_for_timeout(500)
        assert "Buy milk & eggs" in _inbox_text(page)
        assert "capture" not in page.evaluate("() => location.hash")
        assert not errors, errors
        browser.close()


def test_empty_or_control_character_text_is_cleaned_and_empty_is_ignored(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        before = _inbox_text(page)
        page.evaluate("() => { location.hash = '#/capture?text='; }")
        page.wait_for_timeout(300)
        assert _inbox_text(page) == before
        page.evaluate("() => { location.hash = '#/capture?text=' + encodeURIComponent('  a\\u0001b   c  '); }")
        page.wait_for_timeout(300)
        assert "a b c" in _inbox_text(page)
        assert not errors, errors
        browser.close()
