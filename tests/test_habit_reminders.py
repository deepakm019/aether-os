"""Habit reminders: the Settings controls exist and persist, and an in-app reminder shows a toast with its title
and body (the chime is generated only when audio is allowed, so it is not asserted here)."""
import urllib.parse

from playwright.sync_api import sync_playwright


def _open(browser, base):
    page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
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
    return page, errors


def test_habit_reminder_settings_persist(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('settings')")
        page.evaluate("() => document.querySelectorAll('.more-group').forEach(d => d.open = true)")
        page.wait_for_timeout(300)
        reminders = page.locator('select[aria-label="Habit reminders"]')
        sound = page.locator('select[aria-label="Reminder sound"]')
        assert reminders.count() == 1 and sound.count() == 1
        reminders.select_option("Off")
        sound.select_option("Off")
        page.wait_for_timeout(300)
        page.evaluate("() => setNav('today')")
        page.evaluate("() => setNav('settings')")
        page.evaluate("() => document.querySelectorAll('.more-group').forEach(d => d.open = true)")
        page.wait_for_timeout(300)
        assert page.locator('select[aria-label="Habit reminders"]').input_value() == "Off"
        assert page.locator('select[aria-label="Reminder sound"]').input_value() == "Off"
        assert not errors, errors
        browser.close()


def test_in_app_habit_reminder_shows_a_toast(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => { const el=document.getElementById('toast');el.classList.remove('show');el.textContent=''; }")
        page.wait_for_timeout(50)
        page.evaluate("() => habitAlertFire('2 habits still to do', 'Read 20 pages · Stretch', 'test-key')")
        page.wait_for_timeout(300)
        toast = page.locator("#toast").text_content()
        assert "2 habits still to do" in toast and "Read 20 pages" in toast, toast
        assert not errors, errors
        browser.close()


def test_reminder_fires_in_the_window_and_not_outside_it(app_server):
    import datetime
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="UTC")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        # 07:00 is before the window: no reminder.
        page.clock.install(time=datetime.datetime(2026, 12, 10, 7, 0, tzinfo=datetime.timezone.utc))
        page.goto(urllib.parse.urljoin(app_server, "index.html"), wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => habitReminderCheck()")
        page.wait_for_timeout(200)
        assert "still to do" not in (page.locator("#toast").text_content() or "")
        # 09:05 is inside the first slot: the pending habits are announced once.
        page.clock.set_fixed_time(datetime.datetime(2026, 12, 10, 9, 5, tzinfo=datetime.timezone.utc))
        page.evaluate("() => { const el=document.getElementById('toast');el.classList.remove('show');el.textContent=''; habitReminderCheck(); }")
        page.wait_for_timeout(200)
        first = page.locator("#toast").text_content() or ""
        assert "still to do" in first, first
        # A second check in the same slot does not repeat it.
        page.evaluate("() => { document.getElementById('toast').textContent = ''; habitReminderCheck(); }")
        page.wait_for_timeout(200)
        assert "still to do" not in (page.locator("#toast").text_content() or "")
        assert not errors, errors
        browser.close()
