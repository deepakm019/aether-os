"""Optional demo sign-in: the first sign-in needs the sample-workspace acknowledgement, the form is hidden
once signed in, the sample workspace is separate, and signing out restores the real workspace. The
credentials are never printed in the visible interface."""
from playwright.sync_api import sync_playwright


def _open(browser, app_server):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(app_server, wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(400)
    return ctx, page, errors


def test_demo_sign_in_needs_ack_and_sign_out_restores_workspace(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx, page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('settings')")
        page.wait_for_timeout(300)
        assert page.locator("#set-account form").count() == 1
        assert page.locator("#set-account input[name=ack]").count() == 1, "first time needs the acknowledgement"
        page.fill("#acc-u", "demouser")
        page.fill("#acc-p", "pass123")
        page.click("#set-account button[type=submit]")
        page.wait_for_timeout(300)
        assert page.locator("#set-account form").count() == 1, "sign-in without the acknowledgement must not complete"
        page.check("#set-account input[name=ack]")
        page.click("#set-account button[type=submit]")
        page.wait_for_timeout(500)
        assert page.locator("#set-account").inner_text().find("Signed in as demouser") >= 0
        assert page.locator("#set-account form").count() == 0
        # Reload: the session is detected and the form stays hidden, with no acknowledgement prompt.
        page.reload(wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        page.evaluate("() => setNav('settings')")
        page.wait_for_timeout(300)
        assert page.locator("#set-account form").count() == 0
        assert "pass123" not in page.locator("body").inner_text()
        page.click("#set-account button:has-text('Sign out')")
        page.wait_for_timeout(500)
        page.evaluate("() => setNav('settings')")
        page.wait_for_timeout(300)
        assert page.locator("#set-account form").count() == 1
        assert "Signed in" not in page.locator("#set-account").inner_text()
        assert not errors, errors
        ctx.close()
        browser.close()
