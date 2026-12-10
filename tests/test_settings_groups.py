"""Settings is grouped by kind: a Backup group with Back up and Restore side by side, a jump bar to each group,
and the Back up button downloads a backup file. The layout fits at phone widths."""
import urllib.parse

from playwright.sync_api import sync_playwright

NO_OVERFLOW = "() => document.documentElement.scrollWidth <= window.innerWidth + 1"


def _open(browser, base, width=390):
    page = browser.new_context(viewport={"width": width, "height": 844}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(urllib.parse.urljoin(base, "index.html"), wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    page.evaluate("() => setNav('settings')")
    page.wait_for_timeout(400)
    return page, errors


def test_backup_and_restore_sit_together_and_back_up_downloads(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        group = page.locator("#set-backup")
        assert group.get_by_role("button", name="Back up", exact=True).is_visible()
        assert group.get_by_role("button", name="Restore backup").is_visible()
        with page.expect_download() as info:
            group.get_by_role("button", name="Back up", exact=True).click()
        assert info.value.suggested_filename.startswith("astralsurge-backup-")
        assert not errors, errors
        browser.close()


def test_jump_bar_scrolls_to_each_group(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.locator(".set-jump button", has_text="Privacy").click()
        page.wait_for_timeout(900)
        top = page.locator("#set-privacy").bounding_box()["y"]
        assert top < 200, top
        page.locator(".set-jump button", has_text="Device").click()
        page.wait_for_timeout(900)
        assert page.locator("#set-device").bounding_box()["y"] < 200
        assert not errors, errors
        browser.close()


def test_settings_fit_phone_widths(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for width in (320, 390):
            page, errors = _open(browser, app_server, width=width)
            assert page.evaluate(NO_OVERFLOW), f"settings overflows at {width}px"
            assert not errors, (width, errors)
            page.context.close()
        browser.close()
