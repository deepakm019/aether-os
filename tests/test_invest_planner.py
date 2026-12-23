"""Loan start dates and start-date comparison, the best-option questionnaire, and the Invest screen
(growth planner with step-ups, and goal backtracking). Also checks layout at 320, 390, 768 and 1280 px."""
import urllib.parse

from playwright.sync_api import sync_playwright

NO_OVERFLOW = "() => document.documentElement.scrollWidth <= window.innerWidth + 1"


def _open(browser, base, width=1280, height=900):
    page = browser.new_context(viewport={"width": width, "height": height}).new_page()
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


def test_loan_start_date_moves_the_last_emi_and_compare_shows_two_starts(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('loans')")
        page.locator("button", has_text="Calculator").first.click()
        page.wait_for_timeout(150)
        page.wait_for_timeout(300)
        before = page.locator("#loan-calc-out").text_content()
        page.locator("#lc-start").fill("2027-03-01")
        page.locator("#lc-start").dispatch_event("change")
        page.wait_for_timeout(200)
        after = page.locator("#loan-calc-out").text_content()
        assert "Mar 2027" in after, after[:300]
        assert before != after
        # Comparison table: two rows, second start defaults to six months later.
        cmp = page.locator("#loan-start-cmp-out").text_content()
        assert "First" in cmp and "Second" in cmp, cmp[:300]
        assert "later" in cmp, cmp[:300]
        assert not errors, errors
        browser.close()


def test_best_option_questionnaire_gives_a_recommendation(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('loans')")
        page.wait_for_timeout(200)
        page.get_by_role("button", name="Find my best option").click()
        page.wait_for_timeout(200)
        modal = page.locator("#modal")
        assert modal.is_visible()
        page.locator("#bo-income").fill("120000")
        page.locator("#bo-expenses").fill("40000")
        page.locator("#bo-loan-emi").fill("20000")
        page.locator("#bo-loan-rate").fill("14")
        page.locator("#bo-emergency").fill("5")
        page.locator("#bo-spare").fill("200000")
        page.locator("#bo-horizon").fill("10")
        modal.get_by_role("button", name="Get my recommendation").click()
        page.wait_for_timeout(250)
        text = modal.text_content()
        assert "Recommendation" in text, text[:300]
        assert "Prepay the loan with spare cash" in text, text[:400]
        assert "Plan this in Invest" in text
        assert not errors, errors
        browser.close()


def test_invest_step_up_and_goal_backtrack(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page, errors = _open(browser, app_server)
        page.evaluate("() => setNav('invest')")
        page.wait_for_timeout(300)
        assert page.get_by_text("Invest, step by step", exact=True).is_visible()
        assert page.locator("#inv-growth-out").locator("svg").count() >= 1
        # Step-up slider changes the result.
        before = page.locator("#inv-growth-out").text_content()
        page.evaluate("""() => { const el=document.getElementById('iv-s'); el.value='0'; el.dispatchEvent(new Event('input')); }""")
        page.wait_for_timeout(100)
        assert page.locator("#inv-growth-out").text_content() != before
        # Goal backtrack: solve for the yearly step-up with a fixed monthly amount.
        page.locator("#ig-solve").select_option("stepup")
        page.wait_for_timeout(300)
        assert "Yearly step-up needed" in page.locator("#inv-goal-out").text_content()
        # Solve for years with a fixed monthly amount.
        page.locator("#ig-solve").select_option("years")
        page.wait_for_timeout(300)
        assert "Years needed" in page.locator("#inv-goal-out").text_content()
        # Solve for the monthly amount: the default target is reached and shown.
        page.locator("#ig-solve").select_option("monthly")
        page.wait_for_timeout(300)
        assert "Monthly amount needed" in page.locator("#inv-goal-out").text_content()
        assert not errors, errors
        browser.close()


def test_invest_and_loans_fit_phone_and_tablet_widths(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for width in (320, 390, 768, 1280):
            page, errors = _open(browser, app_server, width=width, height=844)
            for screen in ("loans", "invest"):
                page.evaluate(f"() => setNav('{screen}')")
                page.wait_for_timeout(250)
                assert page.evaluate(NO_OVERFLOW), f"{screen} overflows at {width}px"
            assert not errors, (width, errors)
            page.context.close()
        browser.close()
