"""Five extra palette themes apply their palette, and five extra screen animations draw pixels on the
ambient canvas. Each animation is chosen through the real Settings dropdown."""
import datetime

from playwright.sync_api import sync_playwright

NEW_THEMES = ["Sakura", "Desert", "Midnight", "Paper", "Glacier"]
NEW_ANIMATIONS = ["Fireflies", "Rain", "Bubbles", "Petals", "Aurora"]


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


def test_new_palette_themes_apply(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('settings')")
        page.evaluate("() => document.querySelectorAll('.more-group').forEach(d => d.open = true)")
        page.wait_for_timeout(200)
        sel = 'select[aria-label="Theme"]'
        if page.locator(sel).count() == 0:
            sel = page.evaluate("""() => { const s = [...document.querySelectorAll('select')].find(x => [...x.options].some(o => o.text === 'Sakura')); if (s) { s.setAttribute('data-test-theme', '1'); } return s ? 'select[data-test-theme="1"]' : ''; }""")
        for name in NEW_THEMES:
            page.select_option(sel, name)
            page.wait_for_timeout(120)
            pal = page.evaluate("() => document.documentElement.getAttribute('data-palette')")
            assert pal == name.lower(), f"{name}: data-palette={pal}"
            bg = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
            assert bg.startswith("rgb"), f"{name}: body background {bg}"
        assert not errors, errors
        browser.close()


def test_new_animations_draw(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('settings')")
        page.evaluate("() => document.querySelectorAll('.more-group').forEach(d => d.open = true)")
        page.wait_for_timeout(200)
        sel = 'select[aria-label="Ambient atmosphere"]'
        for name in NEW_ANIMATIONS:
            page.select_option(sel, name)
            page.wait_for_timeout(900)
            drawn = page.evaluate("""() => {
                const c = document.getElementById('ambient-canvas');
                if (!c || c.style.display === 'none') return -1;
                const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
                let n = 0;
                for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++;
                return n;
            }""")
            assert drawn > 0, f"{name}: nothing drawn (value {drawn})"
        assert not errors, errors
        browser.close()
