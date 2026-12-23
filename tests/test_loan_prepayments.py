"""Loans: logged prepayments after the balance date lower the balance, the balance chart and the drawer
show a with-and-without comparison, and the interest saved and months saved are stated."""
from playwright.sync_api import sync_playwright


def test_logged_prepayment_updates_schedule_and_shows_savings(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        page.goto(app_server, wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        if page.locator("#beta-ack").count():
            page.check("#beta-ack")
            page.click("#beta-demo")
            page.wait_for_timeout(400)
        page.evaluate("() => setNav('loans')")
        page.wait_for_timeout(300)
        page.evaluate("() => openModal(loanModal)")
        page.wait_for_timeout(300)
        page.fill("#ln-name", "Home loan test")
        page.fill("#ln-p", "2000000")
        page.fill("#ln-r", "9")
        page.fill("#ln-n", "240")
        page.locator("#ln-name").evaluate("el => el.form.requestSubmit()")
        page.wait_for_timeout(400)
        page.locator(".row", has_text="Home loan test").locator("button:has-text('Schedule')").first.click()
        page.wait_for_timeout(400)
        drawer = page.locator(".drawer, #drawer").first
        assert "Prepayments you have made" in drawer.inner_text()
        assert "Log a prepayment above" in drawer.inner_text()
        page.fill("#lp-date", page.evaluate("() => new Date().toISOString().slice(0,10)"))
        page.fill("#lp-amt", "500000")
        page.locator("#lp-amt").evaluate("el => el.form.requestSubmit()")
        page.wait_for_timeout(500)
        text = drawer.inner_text()
        assert "with your prepayments" in text
        assert "saves" in text and "sooner" in text
        assert "₹17,994.52" in text, "the test loan's EMI, not the demo loan's"
        assert "With and without your prepayments" in text
        assert page.locator("text=Remove").count() >= 1
        assert not errors, errors
        ctx.close()
        browser.close()
