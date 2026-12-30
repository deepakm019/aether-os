"""Retro: wins, improvements and actions. Actions are tasks, but they stay out of the task lists.
Completing an action earns XP, and a new retro can carry over open actions."""
import urllib.parse

from playwright.sync_api import sync_playwright

NO_OVERFLOW = "() => document.documentElement.scrollWidth <= window.innerWidth + 1"


def _open(browser, base, width=390):
    page = browser.new_context(viewport={"width": width, "height": 844}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept("Sprint one") if d.type == "prompt" else d.accept())
    page.goto(urllib.parse.urljoin(base, "index.html"), wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    page.evaluate("() => setNav('retro')")
    page.wait_for_timeout(400)
    return page, errors


def _item(page, text):
    return page.locator(".retro-actions .retro-item").filter(has=page.locator(".retro-text", has_text=text))


def _add(page, section, text, horizon=None):
    form = page.locator(f".retro-{section} form.retro-add")
    form.locator('input[name="text"]').fill(text)
    if horizon:
        form.locator('select[name="horizon"]').select_option(horizon)
    form.locator('button[type="submit"]').click()
    page.wait_for_timeout(250)


def test_wins_improvements_and_actions_flow(app_server):
    import datetime
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        # Pin mid-December: short term actions are due on the next review day (15th or month end),
        # which must fall in the month the calendar shows.
        page.clock.set_fixed_time(datetime.datetime(2026, 12, 16, 10, 0, tzinfo=datetime.timezone.utc))
        page.wait_for_timeout(200)
        page.get_by_role("button", name="+ New retro").first.click()
        page.wait_for_timeout(300)
        _add(page, "good", "Standups ran on time")
        _add(page, "improve", "Plan the sprint earlier")
        page.locator(".retro-improve").get_by_role("button", name="Make it an action").click()
        page.wait_for_timeout(250)
        _add(page, "actions", "Ship CSV export", horizon="long")
        assert page.locator(".retro-good .retro-text", has_text="Standups ran on time").count() == 1
        assert page.locator(".retro-actions .retro-item").count() == 2
        assert page.locator(".retro-improve .retro-item").count() == 0
        # Action tasks exist but are hidden from the task list.
        page.evaluate("() => setNav('work')")
        page.wait_for_timeout(300)
        assert page.get_by_text("Ship CSV export", exact=True).count() == 0
        page.evaluate("() => setNav('retro')")
        page.wait_for_timeout(300)
        # Dependency: the CSV export waits on the sprint plan.
        ship = _item(page, "Ship CSV export")
        ship.locator("summary").click()
        ship.locator('label:has-text("Depends on") select').select_option(label="Plan the sprint earlier")
        page.wait_for_timeout(300)
        ship = _item(page, "Ship CSV export")
        assert ship.locator(".chip.warn", has_text="Waits on: Plan the sprint earlier").count() == 1
        # Open short term actions show on the calendar on their due day.
        # Short term actions also show on the calendar on their due day.
        page.evaluate("() => setNav('calendar')")
        page.wait_for_timeout(300)
        assert page.get_by_text("retro action", exact=False).count() >= 1
        page.evaluate("() => setNav('retro')")
        page.wait_for_timeout(300)
        # Finishing the plan clears the wait and earns XP.
        _item(page, "Plan the sprint earlier").locator(".retro-check").click()
        # Read the XP toast straight after the click: a habit reminder can replace it a moment later.
        page.wait_for_function("() => (document.querySelector('#toast')||{}).textContent?.includes('+10 XP')", timeout=2000)
        ship = _item(page, "Ship CSV export")
        assert ship.locator(".chip.warn").count() == 0
        assert "1/2" in page.locator(".retro-stats div").nth(1).inner_text()
        assert page.evaluate(NO_OVERFLOW), "retro page overflows at phone width"
        assert not errors, errors
        browser.close()


def test_new_review_carries_over_open_actions(app_server):
    import datetime
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="UTC")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept("Review one") if d.type == "prompt" else d.accept())
        page.clock.install(time=datetime.datetime(2026, 12, 11, 10, 0, tzinfo=datetime.timezone.utc))
        page.goto(urllib.parse.urljoin(app_server, "index.html"), wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => setNav('retro')")
        page.wait_for_timeout(300)
        page.get_by_role("button", name="+ New retro").first.click()
        page.wait_for_timeout(300)
        _add(page, "actions", "Write the release notes", horizon="short")
        _add(page, "actions", "Cut the 2.0 tag", horizon="long")
        # The 15th has a review now, so the next one is the 30th.
        page.clock.set_fixed_time(datetime.datetime(2026, 12, 16, 10, 0, tzinfo=datetime.timezone.utc))
        page.evaluate("() => render()")
        page.wait_for_timeout(300)
        page.get_by_role("button", name="+ New retro").first.click()
        page.wait_for_timeout(300)
        assert page.locator(".retro-actions .retro-item").count() == 2
        assert page.locator(".retro-picker .chip").count() == 2
        assert page.locator(".retro-head small", has_text="Started 16 Dec").count() == 1
        assert not errors, errors
        browser.close()


def test_review_reminders_appear_on_the_15th_and_30th(app_server):
    import datetime
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="UTC")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        page.clock.install(time=datetime.datetime(2026, 12, 11, 10, 0, tzinfo=datetime.timezone.utc))
        page.goto(urllib.parse.urljoin(app_server, "index.html"), wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => checkReminders()")
        page.evaluate("() => setNav('reminders')")
        page.wait_for_timeout(300)
        assert page.get_by_text("Life review due · 15 Dec").count() >= 1
        assert page.get_by_text("Life review due · 30 Dec").count() >= 1
        assert not errors, errors
        browser.close()


def test_retro_can_be_renamed_and_shows_the_15_day_cycle(app_server):
    import urllib.parse as up
    answers = ["Sprint one", "Life review · 1 to 15 Dec"]
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept(answers.pop(0) if answers else "") if d.type == "prompt" else d.accept())
        page.goto(up.urljoin(app_server, "index.html"), wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => setNav('retro')")
        page.wait_for_timeout(300)
        page.get_by_role("button", name="+ New retro").first.click()
        page.wait_for_timeout(300)
        page.get_by_role("button", name="Rename").click()
        page.wait_for_timeout(300)
        assert page.locator(".retro-head h2", has_text="Life review · 1 to 15 Dec").count() == 1
        assert page.get_by_text("Before next review (short term)").count() == 1
        assert not errors, errors
        browser.close()
