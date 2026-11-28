"""Plan shows an hour timeline with free gaps, adds real time blocks (refusing clashes) and removes them.
Dog training cards show the exercise prop on a plain tile, with no cartoon dog body. No sideways scroll at 390 px."""
import datetime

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


def test_plan_blocks_and_timeline(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('plan')")
        page.wait_for_selector(".plan-grid")
        assert page.locator(".plan-hour").count() == 12, "expected 12 hour rows from 08:00 to 19:00"
        assert page.locator(".plan-hour-label").first.text_content() == "08:00"
        assert "Free" in page.locator(".plan-summary").text_content()

        # Add a block with the form
        page.fill('.plan-add input[name="title"]', "Deep work test")
        page.fill('.plan-add input[name="time"]', "11:00")
        page.select_option('.plan-add select[name="duration"]', "45")
        page.click('.plan-add button[type="submit"]')
        page.wait_for_timeout(250)
        assert page.locator(".plan-block", has_text="Deep work test").count() == 1, "block not added"

        # A clashing block is refused
        page.fill('.plan-add input[name="title"]', "Clash test")
        page.fill('.plan-add input[name="time"]', "11:20")
        page.click('.plan-add button[type="submit"]')
        page.wait_for_timeout(250)
        assert page.locator(".plan-block", has_text="Clash test").count() == 0, "clash was not refused"

        # Remove the block again
        page.click('.plan-block:has-text("Deep work test") button:has-text("Remove")')
        page.wait_for_timeout(250)
        assert page.locator(".plan-block", has_text="Deep work test").count() == 0

        assert _overflow(page) <= 0, f"sideways scroll on plan: {_overflow(page)}"
        assert not errors, errors
        browser.close()


def test_dog_cards_have_no_cartoon_dog(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('dog')")
        page.wait_for_timeout(300)
        arts = page.evaluate("() => [...document.querySelectorAll('.dog-art')].map(s => s.innerHTML)")
        assert arts, "no training artwork rendered"
        assert not any('#c9a27a' in html for html in arts), "cartoon dog body still drawn"
        assert _overflow(page) <= 0, f"sideways scroll on dog: {_overflow(page)}"
        assert not errors, errors
        browser.close()
