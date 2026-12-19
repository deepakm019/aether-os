"""Mood/energy check-in on Today and Progress, flashcard decks, and packing lists."""
import urllib.parse

from playwright.sync_api import sync_playwright


def _open(browser, base):
    page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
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


def _go(page, route):
    page.evaluate("(r) => { location.hash = '#/' + r; }", route)
    page.wait_for_timeout(300)


def test_mood_check_in_logs_and_shows_trend(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _go(page, "today")
        page.locator(".mood-card .mood-row").first.locator(".mood-btn").nth(3).click()
        page.wait_for_timeout(200)
        pressed = page.locator(".mood-card .mood-btn.on").count()
        assert pressed == 1
        _go(page, "progress")
        assert "1 of 7 days logged" in page.inner_text(".mood-trend")
        assert not errors, errors
        browser.close()


def test_flashcards_create_study_and_grade(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _go(page, "cards")
        page.fill(".deck-form input[name=name]", "Spanish verbs")
        page.click("text=Create deck")
        page.wait_for_timeout(200)
        page.click(".deck-tile:has-text('Spanish verbs')")
        page.wait_for_timeout(200)
        page.fill("textarea[name=front]", "ser")
        page.fill("textarea[name=back]", "to be (permanent)")
        page.click("text=Add card")
        page.wait_for_timeout(200)
        assert "1 cards" in page.inner_text(".page") or "1 card" in page.inner_text(".page")
        page.click("text=Study 1 due")
        page.wait_for_timeout(200)
        assert "ser" in page.inner_text(".study-card")
        page.click("text=Show answer")
        page.click("button:has-text('Good')")
        page.wait_for_timeout(200)
        assert "All caught up" in page.inner_text(".page")
        assert not errors, errors
        browser.close()


def test_packing_list_from_starter_template_and_tick_off(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        _go(page, "packing")
        page.fill("input[name=name]", "Lisbon")
        page.select_option("select[name=tpl]", "s:city")
        page.click("text=Create list")
        page.wait_for_timeout(200)
        assert "0 of 10 packed" in page.inner_text(".page")
        page.click(".pack-row:has-text('Umbrella') input[type=checkbox]")
        page.wait_for_timeout(200)
        assert "1 of 10 packed" in page.inner_text(".page")
        assert not errors, errors
        browser.close()
