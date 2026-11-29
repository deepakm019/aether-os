"""Study progress is part of the plain JSON backup and comes back on restore.
Restoring a backup replaces the saved study progress with the backup's copy."""
import json

from playwright.sync_api import sync_playwright

SEED_AND_READ = """async (entries) => new Promise((resolve, reject) => {
  const req = indexedDB.open('astralsurge.os.v2', 1);
  req.onupgradeneeded = () => { const db = req.result; if (!db.objectStoreNames.contains('kv')) db.createObjectStore('kv'); if (!db.objectStoreNames.contains('assets')) db.createObjectStore('assets'); };
  req.onsuccess = () => {
    const db = req.result;
    const clear = db.transaction('kv', 'readwrite');
    const cur = clear.objectStore('kv').openCursor();
    cur.onsuccess = () => { const c = cur.result; if (c) { if (typeof c.key === 'string' && c.key.startsWith('study:')) c.delete(); c.continue(); } };
    clear.oncomplete = () => {
      const tx = db.transaction('kv', 'readwrite');
      const store = tx.objectStore('kv');
      for (const [k, v] of Object.entries(entries.put || {})) store.put(v, 'study:' + k);
      tx.oncomplete = () => { db.close(); resolve(true); };
      tx.onerror = () => reject(tx.error);
    };
    clear.onerror = () => reject(clear.error);
  };
  req.onerror = () => reject(req.error);
})"""

LIST_STUDY = """async () => new Promise((resolve, reject) => {
  const req = indexedDB.open('astralsurge.os.v2', 1);
  req.onsuccess = () => {
    const db = req.result;
    const out = {};
    const tx = db.transaction('kv', 'readonly');
    const cur = tx.objectStore('kv').openCursor();
    cur.onsuccess = () => { const c = cur.result; if (c) { if (typeof c.key === 'string' && c.key.startsWith('study:')) out[c.key.slice(6)] = c.value; c.continue(); } };
    tx.oncomplete = () => { db.close(); resolve(out); };
    tx.onerror = () => reject(tx.error);
  };
  req.onerror = () => reject(req.error);
})"""


def test_study_progress_round_trips_through_backup(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = browser.new_context(accept_downloads=True, viewport={"width": 390, "height": 844})
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())

        page.goto(app_server, wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)

        # Save two study games, then take a readable backup.
        page.evaluate(SEED_AND_READ, {"delete": True, "put": {"sdq-v1": '{"xp":5}', "agx-v1": '{"xp":2}'}})
        with page.expect_download() as info:
            page.evaluate("() => window.backupWorkspace()")
        download = info.value
        path = download.path()
        backup = json.loads(open(path, encoding="utf-8").read())
        study = backup["workspace"]["study"]
        assert study == {"sdq-v1": '{"xp":5}', "agx-v1": '{"xp":2}'}, study

        # Progress changes after the backup, and an extra game appears.
        page.evaluate(SEED_AND_READ, {"put": {"sdq-v1": '{"xp":99}', "extra-v1": "x"}})

        # Restore the backup through the app's own file picker and confirm.
        text = open(path, encoding="utf-8").read()
        page.evaluate(
            """(text) => {
              HTMLInputElement.prototype.click = function () {
                const dt = new DataTransfer();
                dt.items.add(new File([text], 'backup.json', { type: 'application/json' }));
                this.files = dt.files;
                if (this.onchange) this.onchange();
              };
              window.fileRestore();
            }""",
            text,
        )
        page.wait_for_timeout(500)
        page.evaluate("() => window.applyRestore()")
        page.wait_for_timeout(800)

        restored = page.evaluate(LIST_STUDY)
        assert restored == {"sdq-v1": '{"xp":5}', "agx-v1": '{"xp":2}'}, restored
        assert not errors, errors
        browser.close()


def test_backup_without_study_keeps_saved_progress(app_server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.goto(app_server, wait_until="load")
        page.wait_for_selector("#app")
        page.wait_for_timeout(300)
        # A backup file from before study progress existed has no study field.
        page.evaluate(SEED_AND_READ, {"delete": True, "put": {"dsa-v1": '{"xp":4}'}})
        legacy = json.dumps({"format": "astralsurge-backup", "schema": 1, "workspace": {"tasks": [], "settings": {}}})
        page.evaluate(
            """(text) => {
              HTMLInputElement.prototype.click = function () {
                const dt = new DataTransfer();
                dt.items.add(new File([text], 'old.json', { type: 'application/json' }));
                this.files = dt.files;
                if (this.onchange) this.onchange();
              };
              window.fileRestore();
            }""",
            legacy,
        )
        page.wait_for_timeout(500)
        page.evaluate("() => window.applyRestore()")
        page.wait_for_timeout(800)
        assert page.evaluate(LIST_STUDY) == {"dsa-v1": '{"xp":4}'}
        browser.close()


def test_study_page_follows_app_theme(app_server):
    study = app_server.rsplit("/", 1)[0] + "/study.html"
    expected = {"Dark": "dark", "Light": "light", "Reading": "light", "Paper": "paper", "Glacier": "light", "Night": "oled", "Contrast": "dark", "Sakura": "dark"}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.goto(study, wait_until="load")
        for name, attr in expected.items():
            page.evaluate("(t) => localStorage.setItem('astralsurge.appearance.v1', JSON.stringify({theme: t}))", name)
            page.reload(wait_until="load")
            page.wait_for_timeout(200)
            got = page.evaluate("() => document.documentElement.getAttribute('data-theme')")
            assert got == attr, (name, got)
        browser.close()
