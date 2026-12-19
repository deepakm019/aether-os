"""Meditate: the practices list renders with sources, a breathing session runs and shows phases,
a guided session shows its steps, and ending a session works without page errors."""
import datetime

from playwright.sync_api import sync_playwright


def _open(browser, url):
    page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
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


def test_meditate_lists_practices_and_runs_sessions(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('meditate')")
        page.wait_for_timeout(300)
        body = page.inner_text("body")
        for name in ["Box breathing", "Coherent breathing", "Body scan", "5-4-3-2-1 grounding", "Loving-kindness"]:
            assert name in body, name
        assert page.locator("a[href^='https://']").count() >= 3
        page.evaluate("() => medStart('box')")
        page.wait_for_timeout(600)
        assert page.inner_text("#med-phase") == "Breathe in"
        page.evaluate("() => medStart('scan')")
        page.wait_for_timeout(600)
        assert "Sit or lie down" in page.inner_text("#med-step")
        page.click("text=End session")
        page.wait_for_timeout(300)
        assert page.locator("#med-clock").count() == 0
        assert not errors, errors
        browser.close()
