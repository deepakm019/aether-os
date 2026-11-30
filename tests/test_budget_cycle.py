"""Budget categories reset on a chosen day of the month (1st to 28th).
Spending before the current cycle start drops out, and "Reset to this month"
removes only transactions from before that date."""
import datetime
import json

from playwright.sync_api import sync_playwright

from test_today_polish import open_app


def cycle_start(today):
    day = 7
    if today.day >= day:
        return datetime.date(today.year, today.month, day)
    if today.month > 1:
        return datetime.date(today.year, today.month - 1, day)
    return datetime.date(today.year - 1, 12, day)


def test_budget_cycle_reset(app_server):
    today = datetime.date.today()
    start = cycle_start(today)
    old_day = (start - datetime.timedelta(days=12)).isoformat()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = open_app(browser)
        page.set_viewport_size({"width": 390, "height": 844})
        with page.expect_download() as info:
            page.evaluate("() => window.backupWorkspace()")
        ws = json.loads(open(info.value.path(), encoding="utf-8").read())["workspace"]
        bud = ws["budgets"][0]
        cat = bud["name"]
        bud.update({"resetDay": 7, "cycleKey": "2000-01-01", "spent": 9999})
        ws["transactions"] = [
            {"id": "tx_old", "title": "Old", "amount": 500, "category": cat, "date": old_day},
            {"id": "tx_new", "title": "New", "amount": 300, "category": cat, "date": today.isoformat()},
        ]
        text = json.dumps({"format": "astralsurge-backup", "schema": ws.get("schema", 1), "workspace": ws})
        page.evaluate(
            """(text) => { HTMLInputElement.prototype.click = function () {
                const dt = new DataTransfer(); dt.items.add(new File([text], 'b.json', { type: 'application/json' }));
                this.files = dt.files; if (this.onchange) this.onchange(); }; window.fileRestore(); }""",
            text,
        )
        page.wait_for_timeout(500)
        page.evaluate("() => window.applyRestore()")
        page.wait_for_timeout(800)
        page.evaluate("() => setNav('money')")
        page.wait_for_timeout(400)
        page.evaluate("(bid) => openBudgetPopup(bid)", bud["id"])
        page.evaluate("(bid) => bpSet(bid, 'cat')", bud["id"])
        page.wait_for_timeout(200)
        assert page.evaluate("() => document.getElementById('bp-cat-day').value") == "7"
        assert page.evaluate("() => document.querySelectorAll('#bp-cat-day option').length") == 28

        page.evaluate("(bid) => resetBudgetToMonth(bid)", bud["id"])
        page.wait_for_timeout(400)
        kept = page.evaluate("() => document.body.innerText")
        assert "Old" not in kept, "transaction from before the cycle should be removed"
        assert not errors, errors
        browser.close()
