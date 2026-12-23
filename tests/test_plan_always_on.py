"""Plan: Auto plan is always available, and a task taken off the plan can be put back from the list."""
from playwright.sync_api import sync_playwright


def _open_plan(page, app_server):
    page.goto(app_server, wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    page.evaluate("() => setNav('plan')")
    page.wait_for_timeout(300)


def test_auto_plan_stays_on_and_tasks_can_be_added_back(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        _open_plan(page, app_server)

        auto = page.locator(".plan-page button", has_text="Auto plan").first
        assert auto.is_enabled(), "Auto plan should be enabled"

        # Due tasks that are not on the plan can be added one by one.
        rows = page.locator(".plan-unplanned-row")
        assert rows.count() >= 1, "due tasks should be listed under Not on your plan yet"
        title = rows.first.locator("b").inner_text()
        rows.first.locator("button", has_text="Add").click()
        page.wait_for_timeout(300)
        assert page.locator(".plan-page", has_text=title).count() >= 1, "Add should put the task on the timeline"
        assert page.locator(".plan-unplanned-row", has_text=title).count() == 0

        # Clear the plan: the task goes back to the list, so it can be added again.
        page.locator(".plan-clear").click()
        page.wait_for_timeout(300)
        assert page.locator(".plan-unplanned-row", has_text=title).count() == 1, "cleared task should come back to the list"

        # Auto plan still works from the button after a clear.
        auto = page.locator(".plan-page button", has_text="Auto plan").first
        assert auto.is_enabled(), "Auto plan should stay enabled"

        assert not errors, errors
        browser.close()
