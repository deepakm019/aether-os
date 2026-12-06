"""Day planner: drag a block to another hour, mark blocks done, move unfinished blocks to tomorrow,
the + menu (a calendar event also lands in To Do), tap-to-edit blocks with subtasks that can be
reordered by drag, and the Day planner shortcut on Home. No sideways scroll at 390 and 320 px."""
import datetime
import os

from playwright.sync_api import sync_playwright


def _open(browser, url, width=390, height=844):
    ctx = browser.new_context(viewport={"width": width, "height": height})
    page = ctx.new_page()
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


def _overflow(page):
    return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")


def _add_block(page, title, time, duration="30"):
    page.evaluate("() => setNav('plan')")
    page.wait_for_selector(".plan-grid")
    page.fill('.plan-add input[name="title"]', title)
    page.fill('.plan-add input[name="time"]', time)
    page.select_option('.plan-add select[name="duration"]', duration)
    page.click('.plan-add button[type="submit"]')
    page.wait_for_timeout(200)


def _drag_to(page, source, target_locator, frac=0.5):
    source.scroll_into_view_if_needed()
    page.wait_for_timeout(100)
    box = source.bounding_box()
    target = target_locator.bounding_box()
    x = box["x"] + box["width"] / 2
    y = box["y"] + box["height"] / 2
    ty = target["y"] + target["height"] * frac
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x, (y + ty) / 2, steps=6)
    page.mouse.move(x, ty, steps=10)
    page.mouse.up()
    page.wait_for_timeout(450)


def test_drag_block_to_another_hour_and_mark_done(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _add_block(page, "Walk test", "16:00")
        assert page.locator('.plan-hour[data-hour="16"] .plan-block', has_text="Walk test").count() == 1

        grip = page.locator('.plan-hour[data-hour="16"] .plan-block:has-text("Walk test") .plan-grip')
        _drag_to(page, grip, page.locator('.plan-hour[data-hour="18"]'))
        assert page.locator('.plan-hour[data-hour="18"] .plan-block', has_text="Walk test").count() == 1, "drag did not move the block"
        assert page.locator('.plan-hour[data-hour="16"] .plan-block', has_text="Walk test").count() == 0
        assert "18:00" in page.locator('.plan-hour[data-hour="18"] .plan-block').first.text_content()

        # Done toggle strikes the block through
        page.click('.plan-block:has-text("Walk test") button[role="checkbox"]')
        page.wait_for_timeout(200)
        assert page.locator(".plan-block.is-done", has_text="Walk test").count() == 1

        assert _overflow(page) <= 0, f"sideways scroll after drag: {_overflow(page)}"
        assert not errors, errors
        browser.close()


def test_drag_onto_a_clash_snaps_back(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _add_block(page, "Mover", "16:00", "60")
        grip = page.locator('.plan-hour[data-hour="16"] .plan-block:has-text("Mover") .plan-grip')
        _drag_to(page, grip, page.locator('.plan-hour[data-hour="12"]'))
        assert page.locator('.plan-hour[data-hour="16"] .plan-block', has_text="Mover").count() == 1, "clashing drop was not refused"
        assert page.locator('.plan-hour[data-hour="12"] .plan-block', has_text="Mover").count() == 0
        assert not errors, errors
        browser.close()


def test_unfinished_blocks_move_to_tomorrow(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _add_block(page, "Finished item", "15:00")
        _add_block(page, "Open item", "17:00")
        page.click('.plan-block:has-text("Finished item") button[role="checkbox"]')
        page.wait_for_timeout(150)

        move = page.locator(".plan-move-all")
        assert move.count() == 1 and "unfinished to tomorrow" in move.inner_text(), move.inner_text()
        move.click()
        page.wait_for_timeout(600)
        assert page.locator(".plan-block", has_text="Open item").count() == 0, "unfinished block still on today"
        assert page.locator(".plan-block", has_text="Finished item").count() == 1, "done block should stay today"

        page.click('.plan-daybar button[aria-label="Next day"]')
        page.wait_for_timeout(400)
        assert page.locator('.plan-hour[data-hour="17"] .plan-block', has_text="Open item").count() == 1, "not on tomorrow at 17:00"
        assert not errors, errors
        browser.close()


def test_plus_menu_calendar_event_also_lands_in_todo(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('plan')")
        page.wait_for_selector(".plan-grid")
        page.click('button[aria-label="Add to plan"]')
        page.wait_for_selector(".plan-menu-item")
        assert page.locator(".plan-menu-item").count() == 3
        page.click('.plan-menu-item:has-text("Calendar event")')
        page.wait_for_selector('input[name="title"][placeholder*="Dentist"]')
        page.fill('input[name="title"][placeholder*="Dentist"]', "Dentist visit")
        page.fill('#modal input[name="time"]', "18:00")
        page.click('button:has-text("Add event")')
        page.wait_for_timeout(300)
        assert page.locator('.plan-hour[data-hour="18"] .plan-block', has_text="Dentist visit").count() == 1, "event not on the plan"

        page.evaluate("() => setNav('work')")
        page.wait_for_timeout(400)
        assert page.get_by_text("Dentist visit").count() >= 1, "calendar event did not reach To Do"
        assert not errors, errors
        browser.close()


def test_block_editor_edits_subtasks_and_reorders_by_drag(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _add_block(page, "Subtask block", "16:00")
        page.click('.plan-block:has-text("Subtask block") .plan-body')
        page.wait_for_selector(".plan-editor")

        page.fill("#plan-sub-new", "First")
        page.press("#plan-sub-new", "Enter")
        page.wait_for_timeout(150)
        page.fill("#plan-sub-new", "Second")
        page.press("#plan-sub-new", "Enter")
        page.wait_for_timeout(150)
        values = page.locator(".plan-sub-text").evaluate_all("els => els.map(e => e.value)")
        assert values == ["First", "Second"], values

        # Drag "Second" above "First"
        grip = page.locator(".plan-sub").nth(1).locator(".plan-grip")
        first = page.locator(".plan-sub").nth(0)
        _drag_to(page, grip, first, frac=0.2)
        values = page.locator(".plan-sub-text").evaluate_all("els => els.map(e => e.value)")
        assert values == ["Second", "First"], f"subtask not reordered: {values}"

        # Edit a subtask inline, tick it, then save the block
        page.fill(".plan-sub-text >> nth=0", "Second renamed")
        page.press(".plan-sub-text >> nth=0", "Tab")
        page.check(".plan-sub-check >> nth=0")
        page.click('.plan-editor button:has-text("Save")')
        page.wait_for_timeout(300)

        page.click('.plan-block:has-text("Subtask block") .plan-body')
        page.wait_for_selector(".plan-editor")
        values = page.locator(".plan-sub-text").evaluate_all("els => els.map(e => e.value)")
        assert values == ["Second renamed", "First"], values
        assert page.locator(".plan-sub.is-done").count() == 1
        assert "1/2 subtasks" in page.locator('.plan-block:has-text("Subtask block")').inner_text()
        page.keyboard.press("Escape")
        assert not errors, errors
        browser.close()


def test_home_shortcut_and_phone_width(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for width in (390, 320):
            page, errors = _open(browser, app_server, width=width, height=740)
            shortcut = page.locator(".quick-actions button", has_text="Day planner")
            assert shortcut.count() == 1, "Day planner shortcut missing on Home"
            assert page.locator(".quick-actions button", has_text="Shopping list").count() == 1
            assert _overflow(page) <= 0, f"sideways scroll on Home at {width}px"
            shortcut.click()
            page.wait_for_selector(".plan-grid")
            _add_block(page, "Long block name that should wrap nicely on a phone", "16:00")
            assert _overflow(page) <= 0, f"sideways scroll on Plan at {width}px"
            assert not errors, errors
            page.close()
        browser.close()


def _block_time(page, title):
    text = page.locator(".plan-block", has_text=title).first.locator(".plan-body span").inner_text()
    return text.split(" · ")[0].strip()


def test_slipped_blocks_show_red_banner_and_readjust_after_now(app_server):
    # The fixture clock is 19:30. A 16:00 block that is not done has already passed.
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _add_block(page, "Late task", "16:00")
        banner = page.locator(".plan-behind")
        assert banner.count() == 1, "no red banner for a block that has passed"
        assert "Late task" in banner.inner_text()
        assert banner.evaluate("el => getComputedStyle(el).color") != "rgb(0, 0, 0)"

        page.click('.plan-behind button:has-text("Readjust")')
        page.wait_for_timeout(500)
        new_time = _block_time(page, "Late task")
        assert new_time >= "19:30", f"not moved to after now: {new_time}"
        assert page.locator(".plan-behind", has_text="Late task").count() == 0, "banner still lists the readjusted block"

        assert not errors, errors
        browser.close()


def test_shuffle_reorders_slipped_blocks(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _add_block(page, "Slip one", "15:00")
        _add_block(page, "Slip two", "16:00")
        page.click('.plan-behind button:has-text("Shuffle")')
        page.wait_for_timeout(400)
        assert "Shuffled" in (page.evaluate("() => document.getElementById('toast')?.textContent") or ""), "shuffle did not run"
        for title in ("Slip one", "Slip two"):
            assert _block_time(page, title) >= "19:30", f"{title} not moved after now"
        assert not errors, errors
        browser.close()


def _add_todo_for_today(page, title):
    page.click('button[aria-label="Add to plan"]')
    page.click('.plan-menu-item:has-text("Calendar event")')
    page.fill('input[name="title"][placeholder*="Dentist"]', title)
    page.click('button:has-text("Add event")')
    page.wait_for_timeout(300)


def test_red_now_line_sits_at_the_current_time(app_server):
    # Fixture clock is 19:30: the line sits halfway through the 19:00 row.
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('plan')")
        page.wait_for_selector(".plan-grid")
        assert page.locator(".plan-now").count() == 1, "no red now line"
        row = page.locator('.plan-hour[data-hour="19"] .plan-now')
        assert row.count() == 1, "now line is not in the 19:00 row"
        assert "top:50.00%" in row.get_attribute("style")
        assert not errors, errors
        browser.close()


def test_auto_plan_fits_due_tasks_after_now(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('plan')")
        page.wait_for_selector(".plan-grid")
        _add_todo_for_today(page, "Email reply")
        _add_todo_for_today(page, "Pay bill")
        page.click('.plan-page button:has-text("Auto plan")')
        page.wait_for_timeout(500)
        for title in ("Email reply", "Pay bill"):
            t = _block_time(page, title)
            assert "19:30" <= t <= "22:00", f"{title} not placed in the remaining day: {t}"
        assert not errors, errors
        browser.close()


def test_subtasks_can_become_todo_tasks(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _add_block(page, "Errands block", "16:00")
        page.click('.plan-block:has-text("Errands block") .plan-body')
        page.wait_for_selector(".plan-editor")
        page.fill("#plan-sub-new", "Buy milk")
        page.press("#plan-sub-new", "Enter")
        page.fill("#plan-sub-new", "Book room")
        page.press("#plan-sub-new", "Enter")
        page.wait_for_timeout(150)

        # One subtask: its own To Do button
        page.click('.plan-sub:has(.plan-sub-text[value="Buy milk"]) button:has-text("To Do")')
        page.wait_for_timeout(200)
        values = page.locator(".plan-sub-text").evaluate_all("els => els.map(e => e.value)")
        assert values == ["Book room"], values

        # The rest: the subtasks header button
        page.click('.plan-editor button:has-text("Open to To Do")')
        page.wait_for_timeout(200)
        assert page.locator(".plan-sub-text").count() == 0, "subtasks left on the block"
        page.click('.plan-editor button:has-text("Cancel")')
        page.wait_for_timeout(200)

        page.evaluate("() => setNav('work')")
        page.wait_for_timeout(400)
        assert page.get_by_text("Buy milk").count() >= 1, "Buy milk did not reach To Do"
        assert page.get_by_text("Book room").count() >= 1, "Book room did not reach To Do"
        assert not errors, errors
        browser.close()


def test_block_start_alert_fires_once_when_the_time_is_crossed(app_server):
    # The fixture clock is 19:30. A block starting 19:31 is alerted when the clock crosses 19:31.
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _add_block(page, "Crossing", "19:31", "30")
        page.clock.set_fixed_time(datetime.datetime(2026, 11, 29, 19, 31, 30))
        page.evaluate("() => planAlertCheck()")
        page.wait_for_timeout(150)
        toast = page.evaluate("() => document.getElementById('toast')?.textContent || ''")
        assert "Now: Crossing" in toast, toast
        assert "Start focus" in toast
        page.evaluate("() => planAlertCheck()")
        page.wait_for_timeout(50)
        assert not errors, errors
        browser.close()


def test_auto_plan_order_is_chosen_on_the_plan_screen(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('plan')")
        page.wait_for_selector(".plan-grid")
        order = page.locator(".plan-order select")
        assert order.count() == 1
        assert order.input_value() == "priority", "priority should be the default"
        _add_todo_for_today(page, "Due task")
        order.select_option("due")
        page.wait_for_timeout(100)
        assert order.input_value() == "due", "choice was lost on refresh"
        page.click('.plan-page button:has-text("Auto plan")')
        page.wait_for_timeout(400)
        assert _block_time(page, "Due task") >= "19:30"
        sw_path = os.path.join(os.path.dirname(__file__), "..", "sw.js")
        assert "notificationclick" in open(sw_path, encoding="utf-8").read(), "service worker has no notification click handler"
        assert not errors, errors
        browser.close()


def test_upcoming_is_a_stacked_list_on_phone(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for width in (390, 320):
            page, errors = _open(browser, app_server, width=width, height=740)
            page.evaluate("() => setNav('plan')")
            page.wait_for_selector(".plan-upcoming")
            assert page.locator(".plan-page table").count() == 0, "upcoming should not be a table on phone"
            rows = page.locator(".plan-up-row")
            assert rows.count() >= 1, "no upcoming rows to check"
            box = rows.first.locator(".plan-up-open").bounding_box()
            assert box["height"] >= 44, f"Open button too small at {width}px: {box}"
            assert box["width"] >= 60, f"Open button too narrow at {width}px: {box}"
            assert _overflow(page) <= 0, f"sideways scroll at {width}px"
            assert not errors, errors
            page.close()
        browser.close()
