"""Study chapter tiles and content cards use a fixed neutral surface, whatever the app theme is."""
from playwright.sync_api import sync_playwright


def _bg(frame, selector):
    return frame.evaluate(
        "(s) => { const el = document.querySelector(s); return el ? getComputedStyle(el).backgroundColor : null; }",
        selector,
    )


def test_chapter_tiles_keep_a_neutral_background_in_every_theme(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        base = app_server.rsplit("/", 1)[0] + "/study.html"
        tiles = {"sdq": ".chtile", "dbml": ".agx-card"}
        for game, tile_sel in tiles.items():
            page.goto(f"{base}#{game}", wait_until="load")
            page.wait_for_timeout(1500)
            frame = page.frame_locator("#frame")
            frame.locator('[data-tab="chapters"]').first.wait_for(timeout=15000)
            frame.locator('[data-tab="chapters"]').first.click()
            page.wait_for_timeout(400)
            win = page.locator("#frame").element_handle().content_frame()
            tile = _bg(win, tile_sel)
            assert tile, f"{game}: no chapter tile rendered"
            # Force a light palette onto the frame; the neutral card must not follow it.
            win.evaluate(
                "() => { document.documentElement.setAttribute('data-theme','light');"
                " document.documentElement.style.setProperty('--surface','#ffffff');"
                " document.documentElement.style.setProperty('--q-surface','#ffffff');"
                " document.documentElement.style.setProperty('--panel','#ffffff'); }"
            )
            page.wait_for_timeout(150)
            assert _bg(win, tile_sel) == tile, f"{game}: tile background changed with the theme"
        assert not errors, errors
        browser.close()
