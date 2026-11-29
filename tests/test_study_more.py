"""The More page has a Study & research item. It opens study.html in an iframe, and a game opens inside it."""
import datetime

from playwright.sync_api import sync_playwright


def test_study_item_opens_and_plays(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        page.clock.set_fixed_time(datetime.datetime(2026, 11, 29, 19, 30))
        page.goto(app_server, wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => setNav('more')")
        page.wait_for_timeout(300)
        assert page.get_by_role("button", name="Study & research Games and notes to learn from").count() == 1
        page.get_by_role("button", name="Study & research Games and notes to learn from").click()
        page.wait_for_timeout(1500)
        frame = page.frame_locator('iframe[title="Study and research"]')
        assert "System Design Quest" in frame.locator("body").inner_text()
        frame.locator("button, a").filter(has_text="Open").first.click()
        page.wait_for_timeout(800)
        assert "All games" in frame.locator("body").inner_text()
        assert not errors, errors
        browser.close()
