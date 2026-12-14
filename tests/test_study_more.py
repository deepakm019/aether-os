"""The More page has a Study & research item. Opening it replaces the app screen with the study page itself."""
import datetime

from playwright.sync_api import sync_playwright


def test_study_item_replaces_the_screen(app_server):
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
        page.locator("summary", has_text="Learn and make").click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Study & research Games and notes to learn from").click()
        page.wait_for_url("**/study.html", timeout=10000)
        page.wait_for_timeout(500)
        assert page.locator("#app").count() == 0, "the app shell should not wrap the study page"
        assert "System Design Quest" in page.locator("body").inner_text()
        page.get_by_role("button", name="Open").first.click()
        page.wait_for_timeout(800)
        assert "Games" in page.locator("#back").inner_text(), "a game should open"
        assert not errors, errors
        browser.close()
