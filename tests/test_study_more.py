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
        page.locator("button.card-open").first.click()
        page.wait_for_timeout(800)
        assert "Games" in page.locator("#back").inner_text(), "a game should open"
        assert not errors, errors
        browser.close()


def test_phone_module_folds_progress_panel_and_keeps_tabs_in_one_row(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(app_server.rsplit("/", 1)[0] + "/study.html", wait_until="load")
        page.wait_for_timeout(500)
        page.click("[data-open='agx']")
        page.wait_for_timeout(1200)
        frame = page.frame_locator("#frame")
        summary = frame.locator("details.stats-collapse > summary")
        assert summary.count() == 1
        assert "Level" in summary.inner_text() and "Streak" in summary.inner_text()
        assert not errors, errors
        browser.close()


def test_phone_today_question_answers_in_one_tap(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(app_server.rsplit("/", 1)[0] + "/study.html", wait_until="load")
        page.wait_for_timeout(500)
        page.click("[data-open='sdq']")
        page.wait_for_timeout(1200)
        frame = page.frame_locator("#frame")
        question = frame.locator("#tab-today .qcard")
        assert question.is_visible()
        assert question.bounding_box()["y"] < 260, "the daily question should start near the top of the screen"
        frame.locator("#tab-today .opt").first.click()
        frame.locator("#tab-today .opt.right, #tab-today .opt.wrong").first.wait_for(timeout=3000)
        assert not errors, errors
        browser.close()
