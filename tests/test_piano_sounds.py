"""Piano sounds, sustain pedal, practice options and learn wrong-press counting."""
from playwright.sync_api import sync_playwright


def _open(page, app_server):
    page.goto(app_server, wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    page.evaluate("() => setNav('instruments')")
    page.wait_for_timeout(300)


def test_each_piano_sound_plays_and_is_listed_with_its_code(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        _open(page, app_server)
        options = page.locator("#ins-sound option").all_inner_texts()
        assert len(options) == 6
        assert options[0].startswith("PS-01")
        assert options[5].startswith("PS-06")
        for sid in page.evaluate("() => INS_PIANO_IDS"):
            page.select_option("#ins-sound", sid)
            page.wait_for_timeout(120)
            assert page.evaluate("() => INS.sound") == sid
            page.locator('[data-midi="60"][data-inst="piano"]').first.click()
            page.wait_for_timeout(120)
        assert errors == []
        browser.close()


def test_learn_counts_wrong_presses_and_finishes(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        _open(page, app_server)
        page.evaluate("() => insSongStart('twinkle','learn')")
        page.wait_for_timeout(200)
        page.locator('[data-midi="61"][data-inst="piano"]').first.click()   # C sharp, wrong
        page.wait_for_timeout(150)
        assert page.evaluate("() => INS.learn.miss") == 1
        notes = page.evaluate("() => insSteps(INS_SONGS.find(s=>s.id==='twinkle')).map(s=>s.m[0])")
        for m in notes[:-1]:
            page.locator(f'[data-midi="{m}"][data-inst="piano"]').first.click()
            page.wait_for_timeout(120)
        assert page.evaluate("() => INS.learn && INS.learn.miss") == 1
        page.locator(f'[data-midi="{notes[-1]}"][data-inst="piano"]').first.click()
        page.wait_for_timeout(150)
        assert page.evaluate("() => INS.learn") is None
        browser.close()


def test_sustain_pedal_keeps_a_note_ringing(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        _open(page, app_server)
        page.keyboard.down(" ")
        page.wait_for_timeout(50)
        assert page.evaluate("() => INS.pedal") is True
        assert page.locator("[data-pedal].on").count() == 1
        page.locator('[data-midi="60"][data-inst="piano"]').first.click()
        page.wait_for_timeout(100)
        assert page.evaluate("() => INS.sustained.length") == 1
        page.keyboard.up(" ")
        page.wait_for_timeout(50)
        assert page.evaluate("() => INS.pedal") is False
        assert page.evaluate("() => INS.sustained.length") == 0
        browser.close()


def test_song_rows_show_codes_and_practice_options_open_in_learn(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        _open(page, app_server)
        codes = page.locator(".ins-songs .ins-song .ins-code").all_inner_texts()
        assert codes[0] == "PN-01"
        assert len(codes) == 10
        assert page.locator(".ins-practice").count() == 1
        assert page.locator(".ins-practice[open]").count() == 0
        page.evaluate("() => insSongStart('twinkle','learn')")
        page.wait_for_timeout(200)
        assert page.locator(".ins-practice[open]").count() == 1
        browser.close()
