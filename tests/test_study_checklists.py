"""Study checklists: there are no built-in samples (Dark Souls 3 was removed), New checklist is always visible,
a checklist can be created at any time, and the phone top bar has no extra gap above it."""
import urllib.parse

from playwright.sync_api import sync_playwright


def _open_checklists(page, base):
    page.goto(urllib.parse.urljoin(base, "study.html"), wait_until="load")
    page.wait_for_timeout(400)
    card = page.locator("article,section,div").filter(has_text="Checklists").filter(
        has=page.get_by_role("button", name="Open")).last
    card.get_by_role("button", name="Open").first.click()
    page.wait_for_timeout(700)
    return page.frame_locator("#frame")


def test_no_builtin_samples_and_new_checklist_is_visible(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        f = _open_checklists(page, app_server)
        tabs = f.locator("#tabs").inner_text()
        assert "Dark Souls" not in tabs and "Bloodborne" not in tabs and "GTA" not in tabs, tabs
        assert f.locator("#listhead").is_visible() or f.locator("#ltitle").is_visible()
        assert f.locator("#newtop").is_visible(), "New checklist should be visible without scrolling the tabs"
        assert not errors, errors
        browser.close()


def test_new_checklist_can_be_made_at_any_time(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        f = _open_checklists(page, app_server)
        f.locator("#newtop").click()
        assert f.locator("#builder").is_visible(), "the builder should open"
        f.locator("#bt").fill("My errands")
        f.locator("#bx").fill("# Shop\nMilk | fridge\nBread")
        f.locator("#bsave").click()
        page.wait_for_timeout(300)
        assert "My errands" in f.locator("#tabs").inner_text()
        assert not errors, errors
        browser.close()


def test_top_bar_has_no_extra_gap_on_phone(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        page.goto(urllib.parse.urljoin(app_server, "study.html"), wait_until="load")
        page.wait_for_timeout(300)
        box = page.locator(".topbar").bounding_box()
        # No safe-area inset in a desktop browser, so the bar should start at the top of the page.
        assert box["y"] < 4, f"gap above the top bar: {box}"
        assert box["height"] <= 60, f"top bar too tall: {box}"
        browser.close()
