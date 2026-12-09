"""Today card: the next best action is the first open task from nextTasks() (overdue first, then priority,
importance and due date). The Then list shows the next two, and Mark done promotes the next one."""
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
    page.evaluate("() => setNav('today')")
    page.wait_for_timeout(400)
    return page, errors


def test_today_card_follows_next_tasks_and_promotes_the_next_after_done(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        order = page.evaluate("() => nextTasks(10).map(t => t.title || 'Untitled task')")
        assert order, "demo data has no open tasks"
        # Rule recommendations (for example "important, due today") take priority over the task order.
        # Dismiss any that are active, the same as the Dismiss button, so the order itself is what is checked.
        for _ in range(4):
            rule = page.evaluate("() => { const r = recommendation(); return r ? r.ruleId : null }")
            if not rule:
                break
            page.evaluate("(id) => dismissRecommendation(id)", rule)
            page.wait_for_timeout(200)
        page.evaluate("() => setNav('today')")
        page.wait_for_timeout(400)
        card = page.locator(".focus-title").first.text_content().strip()
        assert card == order[0], (card, order[:3])
        then = page.locator(".nba-queue li").all_text_contents()
        for got, want in zip(then, order[1:3]):
            assert got.startswith(want), (then, order[:3])
        page.locator(".focus-panel button", has_text="Mark done").click()
        page.wait_for_timeout(500)
        after = page.evaluate("() => nextTasks(10).map(t => t.title || 'Untitled task')")
        card2 = page.locator(".focus-title").first.text_content().strip()
        assert card2 == after[0], (card2, after[:3])
        assert not errors, errors
        browser.close()
