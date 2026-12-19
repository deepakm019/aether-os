"""Flashcards built from each study module's content: buttons, review, persistence, browse."""
import re
import urllib.parse

from playwright.sync_api import sync_playwright


def _open(browser, base):
    page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(urllib.parse.urljoin(base, "study.html"), wait_until="load")
    page.wait_for_selector("#home .card")
    page.wait_for_timeout(400)
    return page, errors


def test_every_module_has_a_flashcard_button(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        buttons = page.locator("[data-cards]")
        assert buttons.count() == 5
        for name in ["sdq", "agx", "dbml", "dsa", "checklists"]:
            assert page.locator(f"[data-cards='{name}']").count() == 1
        assert not errors, errors
        browser.close()


def test_review_grades_and_progress_survives_reload(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.click("[data-cards='sdq']")
        page.wait_for_selector("text=Review")
        page.click("button:has-text('Review')")
        page.wait_for_selector(".fc-card")
        first = page.inner_text(".fc-q")
        assert first.strip()
        page.keyboard.press("Space")
        page.wait_for_selector(".fc-grade")
        page.keyboard.press("2")
        page.wait_for_timeout(200)
        assert "1 of" in page.inner_text(".fc-wrap")
        page.click("button:has-text('Stop')")
        page.wait_for_timeout(200)
        assert "learning" in page.inner_text(".fc-wrap").lower()
        page.reload(wait_until="load")
        page.wait_for_selector(".fc-stats")
        page.wait_for_timeout(300)
        learning = page.locator(".fc-stat", has_text="Learning").inner_text()
        assert not learning.startswith("0"), learning
        assert not errors, errors
        browser.close()


def test_browse_search_and_type_filter(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.click("[data-cards='dsa']")
        page.wait_for_selector("text=Browse all")
        page.click("button:has-text('Browse all')")
        page.wait_for_selector("#fc-search")
        page.fill("#fc-search", "binary search")
        page.wait_for_timeout(150)
        rows = page.locator(".fc-row").count()
        assert rows >= 1
        page.click("[data-browse-kind='Quiz']")
        page.wait_for_timeout(150)
        assert page.locator(".fc-row").count() >= 1
        assert not errors, errors
        browser.close()
