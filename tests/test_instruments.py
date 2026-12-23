"""Instruments: piano keys (mouse and keyboard), record and play a take, guitar fretboard and chords."""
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


def test_instruments_piano_record_and_guitar(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        _open(page, app_server)

        # Two octaves: 15 white keys and 10 black keys.
        assert page.locator(".ins-white").count() == 15
        assert page.locator(".ins-black").count() == 10

        # Black keys sit between white keys: a tap on the middle of a white key hits the white key.
        white = page.locator(".ins-white").nth(0).bounding_box()
        hit = page.evaluate(
            "([x,y]) => document.elementFromPoint(x,y).classList.contains('ins-white')",
            [white["x"] + white["width"] / 2, white["y"] + white["height"] * 0.85],
        )
        assert hit, "a tap on the lower part of a white key should hit the white key"

        # Record three white keys, stop, and play the take back.
        page.locator("button", has_text="● Record").click()
        for i in (0, 2, 4):
            page.locator(".ins-white").nth(i).click(position={"x": 5, "y": 150})
            page.wait_for_timeout(200)
        page.locator("button", has_text="Stop recording").click()
        assert page.locator(".instruments-page .panel-header small").first.inner_text().startswith("Take: 3 notes")
        page.locator("button", has_text="Play take").click()
        assert page.evaluate("() => INS.playing") is True
        page.wait_for_timeout(2500)
        assert page.evaluate("() => INS.playing") is False

        # Computer keyboard: A plays the first white key and records when recording.
        page.keyboard.down("a")
        page.keyboard.up("a")
        page.wait_for_timeout(100)
        assert page.evaluate("() => INS.held.size") == 0

        # Guitar: a chord highlights its frets; strumming does not error.
        page.locator("button", has_text="Guitar").first.click()
        page.locator(".ins-chords button", has_text="G").first.click()
        assert page.locator(".ins-fret.on").count() == 6
        page.locator("button", has_text="Strum up").click()
        page.locator(".ins-fret").nth(3).click()
        page.wait_for_timeout(150)

        # Clear the take.
        page.locator("button", has_text="Clear take").click()
        assert page.locator("button", has_text="Play take").is_disabled()

        assert not errors, errors
        browser.close()


def test_instruments_is_on_the_more_page(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        _open(page, app_server)
        page.evaluate("() => setNav('more')")
        page.wait_for_timeout(300)
        assert page.locator("text=Instruments").count() >= 1
        browser.close()


def test_instruments_landscape_phone_keeps_keys_on_screen(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 844, "height": 390})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        _open(page, app_server)
        keys = page.locator(".ins-keys").bounding_box()
        assert keys["y"] >= 0 and keys["y"] < 260, f"keys start too low: {keys['y']}"
        assert keys["height"] >= 110, f"keys too short: {keys['height']}"
        assert keys["y"] + keys["height"] <= 390 + 5, "the keyboard should fit the screen height"
        assert not page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth")
        assert page.locator(".ins-exit").is_visible()
        page.locator("button", has_text="Exit").click()
        page.wait_for_timeout(200)
        assert page.evaluate("() => window.nav && window.nav()") == "today"
        assert not errors, errors
        browser.close()


def test_guitar_strings_are_in_tune_and_ring_out(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        _open(page, app_server)
        result = page.evaluate(
            """() => {
              insAudio();
              const out = {};
              for (const m of [40, 52, 64, 76]) {
                const buf = insPluckBuffer(m), x = buf.getChannelData(0), sr = buf.sampleRate;
                const W = Math.floor(sr * 0.4), s0 = Math.floor(sr * 0.25);
                let best = -1, lag = 0;
                for (let L = Math.floor(sr / 1000); L < Math.floor(sr / 60); L++) {
                  let c = 0;
                  for (let i = s0; i < s0 + W; i++) c += x[i] * x[i + L];
                  if (c > best) { best = c; lag = L; }
                }
                const target = 440 * Math.pow(2, (m - 69) / 12);
                const rms = (s, e) => { let q = 0; for (let i = s; i < e; i++) q += x[i] * x[i]; return Math.sqrt(q / (e - s)); };
                out[m] = { cents: 1200 * Math.log2((sr / lag) / target), early: rms(0, sr * 0.1), late: rms(sr * 1.0, sr * 1.1) };
              }
              return out;
            }"""
        )
        for m, v in result.items():
            assert abs(v["cents"]) < 8, f"note {m} is {v['cents']:.1f} cents off"
            assert v["late"] < v["early"] * 0.5, f"note {m} does not die away"
            assert v["late"] > 0.0005, f"note {m} dies too fast"
        browser.close()
