"""Study flashcards inside the main app: the module picker, a review session that survives a reload,
and browse with search and type filter. Cards come from study-cards.json; progress lives in app state."""
import datetime

from playwright.sync_api import sync_playwright


def _open(browser, url):
    page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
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


def _open_flashcards(page):
    page.evaluate("() => setNav('studycards')")
    page.wait_for_selector(".fc-pick")


def test_picker_lists_modules_with_cards(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _open_flashcards(page)
        assert page.locator(".fc-pick").count() == 4
        for pick in ["sdq", "agx", "dbml", "dsa"]:
            assert page.locator(f"[data-pick='{pick}']").count() == 1, pick
        assert page.locator("[data-pick='checklists']").count() == 0
        assert not errors, errors
        browser.close()


def test_review_grades_and_progress_survives_reload(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _open_flashcards(page)
        page.click("[data-pick='sdq']")
        page.wait_for_selector("button:has-text('Review')")
        page.click("button:has-text('Review')")
        page.wait_for_selector(".fc-card")
        assert page.inner_text(".fc-q").strip()
        page.keyboard.press("Space")
        page.wait_for_selector(".fc-grade")
        page.keyboard.press("2")
        page.wait_for_timeout(200)
        assert "1 of" in page.inner_text(".fc-wrap")
        page.click("button:has-text('Stop')")
        page.wait_for_timeout(1200)  # let the workspace save finish before reloading
        page.reload(wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        _open_flashcards(page)
        page.click("[data-pick='sdq']")
        page.wait_for_selector(".fc-stats")
        learning = page.locator(".fc-stat", has_text="Learning").inner_text()
        assert not learning.startswith("0"), learning
        assert not errors, errors
        browser.close()


def test_browse_search_and_type_filter(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _open_flashcards(page)
        page.click("[data-pick='dsa']")
        page.wait_for_selector("text=Browse all")
        page.click("button:has-text('Browse all')")
        page.wait_for_selector("#fc-search")
        page.fill("#fc-search", "binary search")
        page.wait_for_timeout(150)
        assert page.locator(".fc-row").count() >= 1
        page.click("[data-browse-kind='Quiz']")
        page.wait_for_timeout(150)
        assert page.locator(".fc-row").count() >= 1
        assert not errors, errors
        browser.close()


def test_skip_moves_to_another_card_without_grading(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _open_flashcards(page)
        page.click("[data-pick='sdq']")
        page.click("button:has-text('Review')")
        page.wait_for_selector(".fc-card")
        first = page.inner_text(".fc-q")
        page.click("button:has-text('Skip')")
        page.wait_for_timeout(200)
        assert page.inner_text(".fc-q") != first
        assert "0 of" in page.inner_text(".fc-wrap")
        assert not errors, errors
        browser.close()
