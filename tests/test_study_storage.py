"""Study progress lives in the app's own IndexedDB (astralsurge.os.v2, store kv, keys study:<game key>).
Old localStorage progress is copied across once. Saves from a game show on the home cards and in the database."""
import json

from playwright.sync_api import sync_playwright

DB_READ = """async (key) => new Promise((resolve, reject) => {
  const req = indexedDB.open('astralsurge.os.v2', 1);
  req.onupgradeneeded = () => { const db = req.result; if (!db.objectStoreNames.contains('kv')) db.createObjectStore('kv'); if (!db.objectStoreNames.contains('assets')) db.createObjectStore('assets'); };
  req.onsuccess = () => {
    const db = req.result;
    const tx = db.transaction('kv', 'readonly');
    const g = tx.objectStore('kv').get(key);
    g.onsuccess = () => { resolve(g.result === undefined ? null : g.result); db.close(); };
    g.onerror = () => reject(g.error);
  };
  req.onerror = () => reject(req.error);
})"""


def test_study_progress_uses_app_database(app_server):
    study = app_server.rsplit("/", 1)[0] + "/study.html"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        # Old progress sits in localStorage. It should move across on first open.
        page.goto(study, wait_until="load")
        page.evaluate("() => localStorage.setItem('sdq-v1', JSON.stringify({xp: 7, read: [1, 2]}))")
        page.reload(wait_until="load")
        page.wait_for_timeout(700)
        card = page.locator("article.card", has_text="System Design Quest")
        assert "7" in card.locator(".stats").inner_text(), card.inner_text()
        migrated = page.evaluate(DB_READ, "study:sdq-v1")
        assert migrated and json.loads(migrated)["xp"] == 7, migrated

        # Progress saved from inside a game goes to the app database and shows on the card.
        card.locator("button.card-open").click()
        page.wait_for_timeout(900)
        page.wait_for_timeout(300)
        game = [f for f in page.frames if f.url.startswith("about:srcdoc")][0]
        game.evaluate("() => localStorage.setItem('sdq-v1', JSON.stringify({xp: 9, read: []}))")
        page.wait_for_timeout(400)
        saved = page.evaluate(DB_READ, "study:sdq-v1")
        assert saved and json.loads(saved)["xp"] == 9, saved

        page.goto(study, wait_until="load")
        page.wait_for_timeout(700)
        assert "9" in page.locator("article.card", has_text="System Design Quest").locator(".stats").inner_text()

        # The app still opens on the same database with no errors.
        page.goto(app_server, wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        assert not errors, errors
        browser.close()
