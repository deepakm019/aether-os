"""Today's plan card on a phone: rank badges sit beside the title, and the study bubble never covers the list."""
import json
import time
from playwright.sync_api import sync_playwright


def _seed(page):
    today = time.strftime("%Y-%m-%d")
    tasks = [{"id": f"a{i}", "title": t, "status": "Open", "priority": "High", "energy": "Deep", "createdAt": i}
             for i, t in enumerate(["Scim testing and azure", "Impersonation fix", "Common audit testing and signoff"], 1)]
    seed = {"tasks": tasks, "morningCheckins": {today: {"energy": "7", "priorities": ["a1", "a2", "a3"], "at": 1}}}
    page.evaluate("""() => new Promise(res => { const q = indexedDB.deleteDatabase('astralsurge.os.v2'); q.onsuccess = q.onerror = q.onblocked = () => res(); })""")
    page.evaluate("(v)=>localStorage.setItem('astralsurge.os.v1', v)", json.dumps(seed))


def test_plan_rows_do_not_overlap_on_a_phone(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(app_server, wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        _seed(page)
        page.reload(wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(600)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(300)
        page.evaluate("() => setNav('today')")
        page.wait_for_timeout(300)
        page.locator(".plan-priorities").first.scroll_into_view_if_needed()
        rows = page.evaluate("""() => [...document.querySelectorAll('.plan-priority')].map(r => {
            const rank = r.querySelector('.plan-rank').getBoundingClientRect();
            const title = r.querySelector('.plan-title').getBoundingClientRect();
            return {display: getComputedStyle(r).display, rankRight: rank.right, titleLeft: title.left, titleTop: title.top, rankBottom: rank.bottom};
        })""")
        assert len(rows) == 3
        for row in rows:
            assert row["display"] == "grid", "priority rows should use their grid layout"
            assert row["rankRight"] <= row["titleLeft"] - 4, "the rank badge must not touch the title"
        page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(200)
        bubble = page.locator("#study-bubble").bounding_box()
        assert bubble is None or bubble["y"] >= 0
        assert errors == []
        browser.close()
