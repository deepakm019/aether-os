"""Work list: select tasks with checkboxes or Select all, then set or clear the due date for all of them.
Switching tabs clears the selection, and the bar fits phone widths."""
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
    page.evaluate("() => setNav('work')")
    page.wait_for_timeout(400)
    return page, errors


def test_select_all_then_set_and_clear_due_date(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        boxes = page.locator(".task-pick input")
        total = boxes.count()
        assert total >= 1, "demo To Do list has no tasks"
        page.get_by_role("button", name=f"Select all {total}").click()
        page.wait_for_timeout(200)
        assert page.locator(".bulk-count").text_content().strip() == f"{total} selected"
        before = page.locator(".task-card .row-meta").all_text_contents()
        page.locator("#bulk-due").fill("2027-01-15")
        page.get_by_role("button", name="Set due date").click()
        page.wait_for_timeout(300)
        toast = page.locator("#toast").text_content()
        assert f"set on {total} task" in toast, toast
        after = page.locator(".task-card .row-meta").all_text_contents()
        assert before != after, "due dates on the rows did not change"
        # Clear the due date on the same selection.
        page.get_by_role("button", name="Select all").click()
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Clear due date").click()
        page.wait_for_timeout(300)
        assert "Due date cleared" in page.locator("#toast").text_content()
        # Switching tabs clears the selection.
        page.locator(".tab", has_text="Completed").click()
        page.wait_for_timeout(300)
        assert page.locator(".bulk-count").text_content().strip() == "0 selected"
        assert not errors, errors
        browser.close()


def test_bulk_bar_fits_phone_widths(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for width in (320, 390):
            page, errors = _open(browser, app_server, width=width)
            assert page.evaluate(NO_OVERFLOW), f"work list overflows at {width}px"
            assert not errors, (width, errors)
            page.context.close()
        browser.close()
