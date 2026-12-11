// Unit tests for retro rules. Run with: npm run test:unit
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

function load() {
  const html = fs.readFileSync(path.join(__dirname, '..', '..', 'index.html'), 'utf8');
  const m = html.match(/<script id="retro-rules">([\s\S]*?)<\/script>/);
  if (!m) throw new Error('retro-rules block not found');
  const win = {};
  new Function('window', 'globalThis', m[1])(win, win);
  return win.RetroRules;
}
const R = load();
const doneIds = new Set();
const isDone = (it) => doneIds.has(it.id);

test('short term actions are due in the 15-day cycle, long term in a quarter', () => {
  assert.equal(R.CYCLE_DAYS, 15);
  assert.equal(R.dueFor('short', '2026-12-11'), '2026-12-26');
  assert.equal(R.dueFor('long', '2026-12-11'), '2027-03-11');
});

test('dates roll over month and year boundaries', () => {
  assert.equal(R.addDays('2026-12-28', 7), '2027-01-04');
  assert.equal(R.daysBetween('2026-12-11', '2026-12-08'), -3);
});

test('an action waits on its dependency until that is done', () => {
  const items = [
    { id: 'a', section: 'action', text: 'Ship CSV export', horizon: 'short', due: '2026-12-26' },
    { id: 'b', section: 'action', text: 'Write docs', horizon: 'short', dependsOn: 'a' },
  ];
  assert.equal(R.blockerOf(items[1], items, isDone).id, 'a');
  doneIds.add('a');
  assert.equal(R.blockerOf(items[1], items, isDone), null);
  doneIds.clear();
});

test('summary counts wins, actions, overdue and blocked items', () => {
  doneIds.clear();
  const items = [
    { id: 'g1', section: 'good', text: 'Daily standup ran on time' },
    { id: 'g2', section: 'good', text: 'Review turnaround fell to a day' },
    { id: 'i1', section: 'improve', text: 'Planning could start earlier' },
    { id: 'a1', section: 'action', horizon: 'short', due: '2026-12-08' },
    { id: 'a2', section: 'action', horizon: 'long', due: '2027-03-11', dependsOn: 'a1' },
    { id: 'a3', section: 'action', horizon: 'short', due: '2026-12-18' },
  ];
  doneIds.add('a3');
  const s = R.summarize(items, isDone, '2026-12-11');
  assert.equal(s.wins, 2);
  assert.equal(s.improve, 1);
  assert.equal(s.actions, 3);
  assert.equal(s.done, 1);
  assert.equal(s.open, 2);
  assert.equal(s.overdue, 1);
  assert.equal(s.blocked, 1);
  assert.equal(s.pct, 33);
  doneIds.clear();
});

test('carry over copies only open actions and drops dependencies', () => {
  doneIds.clear();
  doneIds.add('a3');
  const items = [
    { id: 'a1', section: 'action', text: 'Open one', horizon: 'long', risk: 'Vendor slips', mitigation: 'Get a second quote', dependsOn: 'x' },
    { id: 'a3', section: 'action', text: 'Finished', horizon: 'short' },
    { id: 'g1', section: 'good', text: 'A win' },
  ];
  const out = R.carryOver(items, isDone);
  assert.deepEqual(out, [{ text: 'Open one', horizon: 'long', risk: 'Vendor slips', mitigation: 'Get a second quote' }]);
  doneIds.clear();
});

test('action groups keep short term before long term', () => {
  const g = R.actionGroups([
    { id: 'l', section: 'action', horizon: 'long', text: 'L' },
    { id: 's', section: 'action', horizon: 'short', text: 'S' },
    { id: 'w', section: 'good', text: 'W' },
  ]);
  assert.deepEqual(g.short.map((x) => x.id), ['s']);
  assert.deepEqual(g.long.map((x) => x.id), ['l']);
});
