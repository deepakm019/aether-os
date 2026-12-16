"""Delete is available from the task popup and from the Work bulk-select bar."""
import urllib.parse

from playwright.sync_api import sync_playwright


def _open(browser, base, width=1440):
    page = browser.new_context(viewport={"width": width, "height": 900}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(urllib.parse.urljoin(base, "index.html"), wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    return page, errors


def test_task_popup_has_delete_and_removes_task(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        task_id = page.evaluate("() => userTasks()[0].id")
        before = page.evaluate("() => userTasks().length")
        page.evaluate("(id) => refreshTaskPopup(id)", task_id)
        page.wait_for_timeout(300)
        delete_btn = page.locator("#modal .task-popup .actions button", has_text="Delete")
        assert delete_btn.count() == 1
        page.once("dialog", lambda d: d.accept())
        delete_btn.click()
        page.wait_for_timeout(300)
        assert page.evaluate("() => userTasks().length") == before - 1
        assert not errors, errors
        browser.close()


def test_work_bulk_bar_deletes_selected_tasks(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => { window.workTab = 'To Do'; setNav('work'); }")
        page.wait_for_timeout(300)
        bar_delete = page.locator(".bulk-bar button", has_text="Delete")
        assert bar_delete.is_disabled()
        boxes = page.locator(".task-pick input[type=checkbox]")
        assert boxes.count() >= 2
        boxes.nth(0).check()
        boxes.nth(1).check()
        page.wait_for_timeout(200)
        before = page.evaluate("() => userTasks().length")
        page.once("dialog", lambda d: d.accept())
        bar_delete.click()
        page.wait_for_timeout(300)
        assert page.evaluate("() => userTasks().length") == before - 2
        assert not errors, errors
        browser.close()
