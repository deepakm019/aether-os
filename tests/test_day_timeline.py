"""Day timeline: meals and snacks, indirect work, one sleep pair a day, alerts, weekly review and retro.
Flags never block an entry."""
import datetime
import urllib.parse

from playwright.sync_api import sync_playwright


def _open(p, base, at):
    browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, timezone_id="UTC")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept("Review one") if d.type == "prompt" else d.accept())
    page.clock.install(time=at)
    page.goto(urllib.parse.urljoin(base, "index.html"), wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    return browser, page, errors


EVENING = datetime.datetime(2026, 12, 12, 21, 30, tzinfo=datetime.timezone.utc)
MORNING = datetime.datetime(2026, 12, 12, 8, 0, tzinfo=datetime.timezone.utc)


def test_late_snacks_flag_and_alert_once_per_day(app_server):
    with sync_playwright() as p:
        browser, page, errors = _open(p, app_server, EVENING)
        page.evaluate("() => setNav('timeline')")
        page.wait_for_timeout(300)
        page.get_by_role("button", name="Snack", exact=True).click()
        page.wait_for_timeout(250)
        assert page.locator(".tl-row .chip.warn", has_text="Late").count() == 1
        page.locator("#tl-time").fill("22:00")
        page.get_by_role("button", name="Meal", exact=True).click()
        page.wait_for_timeout(250)
        assert page.locator(".tl-row").count() == 2
        page.evaluate("() => checkReminders()")
        page.evaluate("() => setNav('reminders')")
        page.wait_for_timeout(300)
        assert page.get_by_text("Outside your windows · 2 items today").count() >= 1
        assert not errors, errors
        browser.close()


def test_work_done_outside_work_hours_is_indirect(app_server):
    with sync_playwright() as p:
        browser, page, errors = _open(p, app_server, EVENING)
        page.evaluate("""() => { const t = userTasks().find(x => x.status !== 'Completed' && !x.retroId); completeTask(t.id); }""")
        page.wait_for_timeout(300)
        page.evaluate("() => setNav('timeline')")
        page.wait_for_timeout(300)
        row = page.locator(".tl-row").filter(has_text="Indirect")
        assert row.count() == 1
        assert not errors, errors
        browser.close()


def test_sleep_is_one_pair_per_day_and_flags_late_bedtime(app_server):
    with sync_playwright() as p:
        browser, page, errors = _open(p, app_server, MORNING)
        page.evaluate("() => setNav('timeline')")
        page.wait_for_timeout(300)
        form = page.locator("form.tl-form", has=page.locator('input[name="bed"]'))
        form.locator('input[name="bed"]').fill("00:30")
        form.locator('input[name="wake"]').fill("07:00")
        form.get_by_role("button", name="Save sleep").click()
        page.wait_for_timeout(250)
        assert page.locator(".tl-sleep", has_text="6h 30m").count() == 1
        assert page.locator(".tl-sleep .chip.warn", has_text="late sleep").count() == 1
        form = page.locator("form.tl-form", has=page.locator('input[name="bed"]'))
        form.locator('input[name="bed"]').fill("23:00")
        form.get_by_role("button", name="Save sleep").click()
        page.wait_for_timeout(250)
        assert page.locator(".tl-sleep", has_text="8h 0m").count() == 1
        assert page.locator(".tl-sleep .chip.warn").count() == 0
        assert not errors, errors
        browser.close()


def test_weekly_review_and_retro_pick_up_the_timeline(app_server):
    with sync_playwright() as p:
        browser, page, errors = _open(p, app_server, EVENING)
        page.evaluate("() => setNav('timeline')")
        page.wait_for_timeout(300)
        for _ in range(3):
            page.get_by_role("button", name="Snack", exact=True).click()
            page.wait_for_timeout(200)
        page.evaluate("() => weeklyReviewModal()")
        page.wait_for_timeout(300)
        card = page.locator(".modal-inner .feature-card", has_text="Late meals and snacks")
        assert card.count() == 1
        assert "3" in card.inner_text()
        page.keyboard.press("Escape")
        page.evaluate("() => setNav('retro')")
        page.wait_for_timeout(300)
        page.get_by_role("button", name="+ New retro").first.click()
        page.wait_for_timeout(300)
        panel = page.locator(".retro-col", has_text="From your day timeline")
        assert panel.count() == 1
        assert panel.get_by_text("Plan an evening snack before 20:00").count() == 1
        panel.get_by_role("button", name="Add").first.click()
        page.wait_for_timeout(300)
        assert page.locator(".retro-improve .retro-text", has_text="Plan an evening snack before 20:00").count() == 1
        assert not errors, errors
        browser.close()


def test_weekly_review_shows_habits_per_day(app_server):
    with sync_playwright() as p:
        browser, page, errors = _open(p, app_server, EVENING)
        result = page.evaluate("() => { const d = habitDailyAverage('2026-12-07', '2026-12-12'); return d; }")
        assert result["days"] == 6  # Monday 7 Dec to Saturday 12 Dec
        assert abs(result["avg"] - result["hits"] / result["days"]) < 1e-9
        page.evaluate("() => weeklyReviewModal()")
        page.wait_for_timeout(300)
        card = page.locator(".modal-inner .feature-card", has_text="Habits per day")
        assert card.count() == 1
        expected = f"{result['avg']:.1f}"
        assert expected in card.inner_text()
        assert not errors, errors
        browser.close()


def test_meal_and_snack_are_on_the_first_page(app_server):
    with sync_playwright() as p:
        browser, page, errors = _open(p, app_server, EVENING)
        card = page.locator(".day-card")
        assert card.count() == 1
        card.get_by_role("button", name="+ Snack").click()
        page.wait_for_timeout(300)
        assert page.locator(".day-mini-row", has_text="Snack").count() == 1
        assert page.locator(".day-mini-row .chip.warn", has_text="Late").count() == 1
        page.locator(".day-card").get_by_role("button", name="Open timeline").click()
        page.wait_for_timeout(300)
        assert page.locator(".tl-row", has_text="Snack").count() == 1
        assert not errors, errors
        browser.close()
