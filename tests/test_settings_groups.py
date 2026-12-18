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


def test_settings_groups_match_the_more_page(app_server):
    """Each settings group is a collapsible row like the More page: Backup opens first, the rest start closed,
    and each count matches the number of settings in the group, aligned in one column."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for width in (390, 1440):
            page, errors = _open(browser, app_server, width=width)
            groups = page.evaluate(
                """() => [...document.querySelectorAll('.more-group')].map(d => ({
                     id: d.id, open: d.open,
                     count: d.querySelector('.more-group-count').textContent.trim(),
                     rows: d.querySelectorAll('.settings-group-body .row').length,
                     right: Math.round(d.querySelector('.more-group-count').getBoundingClientRect().right)
                   }))"""
            )
            assert [g["id"] for g in groups] == [
                "set-backup", "set-profile", "set-look", "set-appearance", "set-tasks", "set-device", "set-privacy",
            ], groups
            assert groups[0]["open"] and not any(g["open"] for g in groups[1:]), groups
            for g in groups:
                assert g["count"] == str(g["rows"]), g
            assert len({g["right"] for g in groups}) == 1, groups
            assert not errors, errors
            page.context.close()
        browser.close()


def test_jump_bar_opens_a_collapsed_group(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        assert not page.locator("#set-tasks").evaluate("d => d.open")
        page.locator(".set-jump button", has_text="Tasks").click()
        page.wait_for_timeout(900)
        assert page.locator("#set-tasks").evaluate("d => d.open")
        assert page.locator("#set-tasks").bounding_box()["y"] < 200
        assert not errors, errors
        browser.close()


def test_open_group_stays_open_after_a_change(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server, width=1440)
        page.locator("#set-tasks summary").click()
        page.wait_for_timeout(200)
        page.locator('select[aria-label="Habit reminders"]').select_option("Off")
        page.wait_for_timeout(400)
        assert page.locator("#set-tasks").evaluate("d => d.open")
        assert page.locator('select[aria-label="Habit reminders"]').input_value() == "Off"
        assert not errors, errors
        browser.close()
