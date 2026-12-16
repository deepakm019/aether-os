"""Night moons in the Tsushima Night and Desert Night scenes are partly covered by drifting clouds."""
import urllib.parse

from playwright.sync_api import sync_playwright


def test_night_moon_is_partly_covered_by_clouds(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_context(viewport={"width": 1440, "height": 900}).new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(urllib.parse.urljoin(app_server, "index.html"), wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        for scene in ("Tsushima Night", "Desert Night"):
            page.evaluate("(s) => setAmbientEffect(s)", scene)
            page.wait_for_timeout(500)
            samples = page.evaluate(
                """async () => {
                  const W = innerWidth, H = innerHeight, u = Math.min(W, H);
                  const mr = u * .065, mx = W * .72, my = H * .2, S = Math.round(mr * 1.8);
                  const ctx = document.getElementById('ambient-canvas').getContext('2d');
                  const out = [];
                  for (let i = 0; i < 16; i++) {
                    const d = ctx.getImageData(Math.round(mx - mr * .9), Math.round(my - mr * .9), S, S).data;
                    let bright = 0, total = 0;
                    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
                      const dx = x - mr * .9, dy = y - mr * .9;
                      if (dx * dx + dy * dy > mr * mr) continue;
                      const j = (y * S + x) * 4, L = .3 * d[j] + .59 * d[j + 1] + .11 * d[j + 2];
                      total++; if (L > 140) bright++;
                    }
                    out.push(total ? 100 * bright / total : 0);
                    await new Promise(r => setTimeout(r, 1000));
                  }
                  return out;
                }"""
            )
            assert min(samples) < 60, (scene, samples)
        assert not errors, errors
        browser.close()
