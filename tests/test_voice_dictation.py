"""Voice to text: the mic button appears on a text field and types the spoken words in at the cursor."""
from playwright.sync_api import sync_playwright

FAKE_SPEECH = """
class FakeSpeechRecognition {
  constructor(){ this.lang=''; this.interimResults=false; }
  start(){ setTimeout(()=>{
    const r=[{transcript:'buy milk'}]; r.isFinal=true;
    if(this.onresult) this.onresult({resultIndex:0, results:[r]});
    if(this.onend) this.onend();
  }, 60); }
  stop(){ if(this.onend) this.onend(); }
}
window.SpeechRecognition = FakeSpeechRecognition;
"""


def _open(page, app_server):
    page.goto(app_server, wait_until="load")
    page.wait_for_selector("#app")
    page.wait_for_timeout(300)
    if page.locator("#beta-ack").count():
        page.check("#beta-ack")
        page.click("#beta-demo")
        page.wait_for_timeout(300)


def test_mic_dictates_into_focused_field_at_cursor(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script(FAKE_SPEECH)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        _open(page, app_server)
        page.evaluate("""() => { const t = document.createElement('textarea'); t.id = 'dict-test'; document.body.appendChild(t); t.value = 'Call '; t.focus(); t.setSelectionRange(5, 5); }""")
        page.wait_for_timeout(100)
        mic = page.locator("#voice-mic")
        assert mic.is_visible()
        mic.click()
        page.wait_for_timeout(400)
        assert page.input_value("#dict-test") == "Call buy milk"
        assert page.locator("#voice-mic.on").count() == 0
        assert errors == []
        browser.close()


def test_mic_stays_hidden_without_speech_support(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_init_script("window.SpeechRecognition = undefined; window.webkitSpeechRecognition = undefined;")
        page = ctx.new_page()
        _open(page, app_server)
        page.evaluate("""() => { const i = document.createElement('input'); i.id = 'plain'; document.body.appendChild(i); i.focus(); }""")
        page.wait_for_timeout(100)
        assert page.locator("#voice-mic").count() == 0
        browser.close()
