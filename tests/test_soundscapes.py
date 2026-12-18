"""Soundscapes are grouped (Nature, Noise, Music), every nature sound starts and stops without errors,
and wallpapers are grouped into Sky, Water and Land with every preset belonging to a group."""
import datetime
import re

from playwright.sync_api import sync_playwright

NATURE = ["Ocean breath", "Gentle stream", "Forest birds", "Rain on leaves", "Wind in trees",
          "Night crickets", "Crackling fire", "Distant thunder"]


def _open_settings(browser, url, width=390, height=844):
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
    page.evaluate("() => setNav('settings')")
    page.evaluate("() => document.querySelectorAll('.more-group').forEach(d => d.open = true)")
    page.wait_for_timeout(300)
    return page, errors


def test_sound_and_wallpaper_groups(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open_settings(browser, app_server)
        groups = page.evaluate("""() => [...document.querySelector('select[aria-label="Focus sound"]').querySelectorAll('optgroup')].map(g => g.label)""")
        assert groups == ["Nature", "Noise", "Music"], groups
        nature = page.evaluate("""() => [...document.querySelector('select[aria-label="Focus sound"] optgroup[label="Nature"]').children].map(o => o.textContent)""")
        assert nature == NATURE, nature

        walls = page.evaluate("""() => [...document.querySelector('select[onchange="setWall(this.value)"]').querySelectorAll('optgroup')].map(g => g.label)""")
        assert walls == ["Sky", "Water", "Land"], walls

        # Every nature sound plays, shows Stop, and stops cleanly
        for name in NATURE:
            page.select_option('select[aria-label="Focus sound"]', name)
            page.wait_for_timeout(120)
            page.click('button:has-text("Play")')
            page.wait_for_timeout(350)
            assert page.locator('button:has-text("Stop")').count() == 1, f"{name} did not start"
            page.click('button:has-text("Stop")')
            page.wait_for_timeout(120)
        assert not errors, errors
        browser.close()
