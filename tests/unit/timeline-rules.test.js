// Unit tests for the day timeline rules. Run with: npm run test:unit
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

function load() {
  const html = fs.readFileSync(path.join(__dirname, '..', '..', 'index.html'), 'utf8');
  const m = html.match(/<script id="timeline-rules">([\s\S]*?)<\/script>/);
  if (!m) throw new Error('timeline-rules block not found');
  const win = {};
  new Function('window', 'globalThis', m[1])(win, win);
  return win.TimelineRules;
}
const T = load();

test('times parse, and bedtimes before noon belong to the night', () => {
  assert.equal(T.toMin('08:00'), 480);
  assert.equal(T.toMin('25:00'), null);
  assert.equal(T.toMin('7am'), null);
  assert.equal(T.nightMin('01:30'), 1530);
  assert.equal(T.nightMin('23:00'), 1380);
});

test('meals and snacks are late outside 08:00 to 20:00', () => {
  assert.equal(T.flagFor('meal', '07:59'), 'late');
  assert.equal(T.flagFor('snack', '08:00'), null);
  assert.equal(T.flagFor('snack', '19:59'), null);
  assert.equal(T.flagFor('meal', '20:00'), 'late');
});

test('work outside work hours is indirect, and windows can be changed', () => {
  assert.equal(T.flagFor('work', '18:00'), 'indirect');
  assert.equal(T.flagFor('work', '17:59'), null);
  assert.equal(T.flagFor('work', '22:30', { workEnd: '23:00' }), null);
});

test('sleep flags: late sleep past the bedtime target, early wake over an hour early', () => {
  assert.deepEqual(T.sleepFlags({ bed: '00:30', wake: '07:00' }), ['late sleep']);
  assert.deepEqual(T.sleepFlags({ bed: '22:50', wake: '07:00' }), []);
  assert.deepEqual(T.sleepFlags({ bed: '23:00', wake: '05:30' }), ['early wake']);
  assert.deepEqual(T.sleepFlags(null), []);
});

test('minutes asleep wrap past midnight and reject impossible pairs', () => {
  assert.equal(T.sleepMinutes({ bed: '23:00', wake: '07:00' }), 480);
  assert.equal(T.sleepMinutes({ bed: '00:30', wake: '07:00' }), 390);
  assert.equal(T.sleepMinutes({ bed: '07:00', wake: '07:00' }), null);
});

test('summary counts flags and averages sleep over the dates given', () => {
  const days = {
    '2026-12-10': { entries: [{ kind: 'snack', t: '21:30' }, { kind: 'work', t: '22:10' }], sleep: { bed: '00:30', wake: '07:00' } },
    '2026-12-11': { entries: [{ kind: 'meal', t: '12:00' }], sleep: { bed: '23:00', wake: '07:00' } },
    '2026-12-12': { entries: [], sleep: { bed: '22:45', wake: '07:00' } },
    '2026-12-13': { entries: [{ kind: 'meal', t: '07:30' }], sleep: null },
  };
  const s = T.summarize(days, ['2026-12-10', '2026-12-11', '2026-12-12', '2026-12-13']);
  assert.equal(s.lateFood, 2);
  assert.equal(s.indirect, 1);
  assert.equal(s.lateSleepNights, 1);
  assert.equal(s.sleepNights, 3);
  assert.equal(s.avgSleep, Math.round((390 + 480 + 495) / 3));
  assert.equal(s.loggedDays, 4);
  assert.equal(s.daysWithFlags, 2);
});

test('suggestions come from thresholds and feed the retro', () => {
  const quiet = { lateFood: 0, indirect: 0, lateSleepNights: 0, earlyWakeNights: 0, sleepNights: 4, avgSleep: 470, loggedDays: 4, daysWithFlags: 0 };
  const texts = T.suggestions(quiet).map((x) => [x.section, x.text]);
  assert.deepEqual(texts, [
    ['good', 'Averaged 7 hours or more of sleep'],
    ['good', 'Kept meals, work and sleep inside their windows'],
  ]);
  const busy = Object.assign({}, quiet, { lateFood: 3, indirect: 3, lateSleepNights: 3, daysWithFlags: 3 });
  const out = T.suggestions(busy);
  assert.equal(out.filter((x) => x.section === 'improve').length, 3);
  assert.equal(out.some((x) => x.section === 'good' && x.text.startsWith('Kept')), false);
});
