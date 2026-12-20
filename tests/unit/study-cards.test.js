const test = require('node:test');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const root = path.resolve(__dirname, '..', '..');

test('study-cards.json matches the content in study.html', () => {
  const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'study-cards-')), 'out.json');
  execFileSync(process.execPath, [path.join(root, 'scripts', 'build-study-cards.mjs'), tmp], { stdio: 'pipe' });
  const fresh = fs.readFileSync(tmp, 'utf8');
  const committed = fs.readFileSync(path.join(root, 'study-cards.json'), 'utf8');
  assert.equal(committed, fresh, 'run: npm run build:study-cards');
});

test('every study module has cards, every topic is used, and answers are valid', () => {
  const data = JSON.parse(fs.readFileSync(path.join(root, 'study-cards.json'), 'utf8'));
  const ids = new Set();
  for (const m of data.modules) {
    const cards = data.cards.filter(c => c.m === m.key);
    // A module with no built-in samples (checklists) has no cards and is left out of the app's picker.
    if (cards.length === 0) continue;
    for (const t of m.topics) assert.ok(cards.some(c => c.t === t.id), `${m.key}/${t.id} has cards`);
  }
  for (const c of data.cards) {
    assert.ok(!ids.has(c.id), `unique id ${c.id}`);
    ids.add(c.id);
    assert.ok(c.q && c.a, `card ${c.id} has text`);
    assert.ok(data.kinds[c.k], `card ${c.id} has a known type`);
    if (c.k === 'Quiz') assert.ok(c.o.includes(c.a), `quiz ${c.id} answer is one of its options`);
  }
});

test('index.html embeds the same flashcard data as study-cards.json', () => {
  const committed = fs.readFileSync(path.join(root, 'study-cards.json'), 'utf8').trim();
  const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
  const open = '<script type="application/json" id="study-cards-data">';
  const start = html.indexOf(open);
  assert.ok(start >= 0, 'index.html has the study-cards-data block');
  const end = html.indexOf('</script>', start + open.length);
  const embedded = html.slice(start + open.length, end).replace(/\\u003c/g, '<');
  assert.equal(embedded, committed, 'run: npm run build:study-cards');
});
