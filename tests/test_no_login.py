"""The optional demo sign-in has been removed from Settings."""
from playwright.sync_api import sync_playwright


def test_settings_has_no_sign_in(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(app_server, wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => setNav('settings')")
        page.wait_for_timeout(300)
        assert page.locator("#set-account").count() == 0
        assert page.locator("text=Sign in").count() == 0
        assert page.evaluate("() => typeof accountSignIn") == "undefined"
        assert errors == []
        browser.close()
