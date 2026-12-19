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
    assert.ok(cards.length > 0, `${m.key} has cards`);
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
