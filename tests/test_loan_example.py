"""Loans: the plain Example tab (change any number, see the saving) and the Prepay strategy tab."""
from playwright.sync_api import sync_playwright


def _open_loans(page, app_server):
    page.goto(app_server, wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)
    page.evaluate("() => setNav('loans')")
    page.wait_for_timeout(300)


def test_example_and_strategy_tabs(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        _open_loans(page, app_server)

        page.locator("button", has_text="Example").first.click()
        page.wait_for_timeout(200)
        out = page.locator("#loan-ex-out")
        text = out.inner_text()
        assert "Prepaying ₹20 lakh right away saves you" in text, text[:300]
        assert "Without prepaying" in text and "With prepaying" in text, text[:300]
        assert "₹42,77,713" in text or "42,77" in text, text[:400]

        # Change the prepayment: zero means no saving, and the result says so.
        page.fill("#lx-prepay", "0")
        page.wait_for_timeout(150)
        assert "Enter an amount to prepay" in out.inner_text()

        # Back to 20 lakh, then lower the EMI instead of shortening the loan.
        page.fill("#lx-prepay", "2000000")
        page.wait_for_timeout(150)
        page.check("input[name=lx-mode][value=lowerEmi]")
        page.wait_for_timeout(150)
        assert "Your EMI drops from" in out.inner_text(), out.inner_text()[:300]

        # Changing the amount in words follows the input.
        page.fill("#lx-amount", "10000000")
        page.wait_for_timeout(150)
        assert page.locator("#lx-amount-h").inner_text() == "₹1 crore", page.locator("#lx-amount-h").inner_text()

        # Strategy tab: the biggest saving is named and the table is there.
        page.locator("button", has_text="Prepay strategy").first.click()
        page.wait_for_timeout(200)
        strat = page.locator("#loan-st-out").inner_text().lower()
        assert "biggest saving here" in strat, strat[:300]
        assert "prepay the lump sum right away" in strat and "add an extra amount every month" in strat, strat[:400]

        # Phone width: no horizontal page scroll on either tab.
        for tab in ["Example", "Prepay strategy"]:
            page.locator("button", has_text=tab).first.click()
            page.wait_for_timeout(150)
            wide = page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
            assert not wide, f"{tab} scrolls sideways on a phone"

        assert not errors, errors
        browser.close()
