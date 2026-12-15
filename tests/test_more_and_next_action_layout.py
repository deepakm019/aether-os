"""The More groups show their counts in one aligned column, and the Today next-best-action buttons share one height and gap."""
import urllib.parse

from playwright.sync_api import sync_playwright


def _open(browser, base, width):
    page = browser.new_context(viewport={"width": width, "height": 844}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("dialog", lambda d: d.accept())
    page.goto(urllib.parse.urljoin(base, "index.html"), wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    return page, errors


def test_more_group_counts_align_in_one_column(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for width in (390, 1440):
            page, errors = _open(browser, app_server, width)
            page.evaluate("() => setNav('more')")
            page.wait_for_timeout(400)
            right_edges = page.evaluate(
                "() => [...document.querySelectorAll('.more-group-count')].map(c => Math.round(c.getBoundingClientRect().right))"
            )
            assert len(right_edges) >= 5, right_edges
            assert max(right_edges) - min(right_edges) <= 1, right_edges
            assert not errors, errors
            page.context.close()
        browser.close()


def test_next_best_action_buttons_share_height_and_gap(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for width in (390, 1440):
            page, errors = _open(browser, app_server, width)
            page.evaluate("() => setNav('today')")
            page.wait_for_timeout(400)
            boxes = page.evaluate(
                "() => [...document.querySelectorAll('.today-hero .actions > .btn')].map(b => { const r = b.getBoundingClientRect(); return {h: Math.round(r.height), t: Math.round(r.top), l: Math.round(r.left), r: Math.round(r.right)} })"
            )
            if boxes:
                assert len({b["h"] for b in boxes}) == 1, boxes
                gaps = [round(boxes[i + 1]["t"] - boxes[i]["t"] - boxes[i]["h"]) for i in range(len(boxes) - 1) if boxes[i + 1]["t"] > boxes[i]["t"]]
                assert all(g == 10 for g in gaps), gaps
            assert not errors, errors
            page.context.close()
        browser.close()
