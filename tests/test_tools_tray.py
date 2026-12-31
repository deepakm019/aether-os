"""Tools tray on Today: 3D tiles open calculator, compass and voice-note panes; voice notes save to Notes."""
import urllib.parse

from playwright.sync_api import sync_playwright


def close_tool(page):
    # the open tool float covers the dock column, so close it before the next tile
    if page.locator("#tool-float").is_visible():
        page.locator("#tool-float .icon-btn").click()
        page.wait_for_timeout(200)


def test_tools_tray_calculator_and_voice_note_save(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(urllib.parse.urljoin(app_server, "index.html"), wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => setNav('today')")
        page.wait_for_timeout(300)
        page.locator("#tool-dock .tool-dock-handle").click()
        page.wait_for_timeout(400)
        assert page.locator("#tool-dock .tool-tile").count() == 11
        page.locator("#tool-dock .tool-tile").first.click()
        page.wait_for_timeout(300)
        for k in ["7", "×", "6", "="]:
            page.locator(f'.calc-key[data-k="{k}"]').click()
        assert page.locator("#tool-float #calc-out").inner_text().strip() == "42"
        assert page.locator("#tool-float").is_visible()

        page.locator("#tool-dock .tool-dock-handle").click()
        page.wait_for_timeout(300)
        page.locator("#tool-dock .tool-tile", has_text="Voice note").click()
        page.wait_for_timeout(300)
        page.fill("#voice-note-text", "Buy batteries for the smoke alarm")
        before = page.evaluate("() => toolsNoteInfo().n")
        page.locator("button.btn", has_text="Save to Notes").click()
        page.wait_for_timeout(300)
        assert page.evaluate("() => toolsNoteInfo().n") == before + 1
        assert "voice" in page.evaluate("() => toolsNoteInfo().tags")
        assert not errors, errors
        browser.close()


def test_tools_dock_converter_timer_and_stopwatch(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(urllib.parse.urljoin(app_server, "index.html"), wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => setNav('today')")
        page.wait_for_timeout(300)
        # converter: 1 ft in metres
        page.locator("#tool-dock .tool-dock-handle").click()
        page.wait_for_timeout(300)
        page.locator("#tool-dock .tool-tile", has_text="Converter").click()
        page.wait_for_timeout(300)
        assert "0.3048" in page.locator("#conv-result").inner_text()
        close_tool(page)
        # timer: a 1 minute preset starts counting down
        page.locator("#tool-dock .tool-dock-handle").click()
        page.wait_for_timeout(300)
        page.locator("#tool-dock .tool-tile", has_text="Timer").click()
        page.wait_for_timeout(300)
        page.locator("#tool-pane .btn", has_text="1 min").click()
        page.locator("#tm-go").click()
        page.wait_for_timeout(1200)
        assert page.locator("#tm-disp").inner_text().strip() in ("00:58", "00:59", "00:57")
        page.locator("#tm-go").click()
        close_tool(page)
        # stopwatch: start, stop, and a lap
        page.locator("#tool-dock .tool-dock-handle").click()
        page.wait_for_timeout(300)
        page.locator("#tool-dock .tool-tile", has_text="Stopwatch").click()
        page.wait_for_timeout(300)
        page.locator("#sw-go").click()
        page.wait_for_timeout(400)
        page.locator("#sw-go").click()
        assert page.locator("#sw-disp").inner_text().strip() != "00:00.00"
        page.locator("#tool-pane .btn", has_text="Lap").click()
        assert page.locator("#sw-laps .sw-lap").count() == 1
        assert not errors, errors
        browser.close()


def test_tools_breathing_pomodoro_and_screen_light(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(urllib.parse.urljoin(app_server, "index.html"), wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => setNav('today')")
        page.wait_for_timeout(300)
        # breathing: starts, shows a phase, and stops
        page.locator("#tool-dock .tool-dock-handle").click()
        page.wait_for_timeout(300)
        page.locator("#tool-dock .tool-tile", has_text="Breathing").click()
        page.wait_for_timeout(300)
        page.locator("#breath-go").click()
        page.wait_for_timeout(300)
        assert page.locator("#breath-label").inner_text().strip() == "Breathe in"
        page.locator("#breath-go").click()
        assert page.locator("#breath-label").inner_text().strip() == "Ready"
        close_tool(page)
        # pomodoro: starts at 25 minutes, skip moves to the 5 minute break
        page.locator("#tool-dock .tool-dock-handle").click()
        page.wait_for_timeout(300)
        page.locator("#tool-dock .tool-tile", has_text="Pomodoro").click()
        page.wait_for_timeout(300)
        assert page.locator("#pomo-disp").inner_text().strip() == "25:00"
        page.locator("#tool-pane .btn", has_text="Skip").click()
        assert page.locator("#pomo-disp").inner_text().strip() == "05:00"
        # screen light fills the screen and closes on tap
        page.evaluate("() => screenLight()")
        assert page.locator("#screen-light").count() == 1
        page.locator("#screen-light").click()
        assert page.locator("#screen-light").count() == 0
        assert not errors, errors
        browser.close()
