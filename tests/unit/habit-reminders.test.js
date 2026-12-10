// Unit tests for habit reminder rules. Run with: npm run test:unit
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

function load() {
  const html = fs.readFileSync(path.join(__dirname, '..', '..', 'index.html'), 'utf8');
  const m = html.match(/<script id="habit-reminders">([\s\S]*?)<\/script>/);
  if (!m) throw new Error('habit-reminders block not found');
  const win = {};
  new Function('window', 'globalThis', m[1])(win, win);
  return win.HabitReminders;
}
const H = load();

test('daily habits are done only for the day they were logged', () => {
  assert.equal(H.periodDone({ frequency: 'daily' }, { '2026-12-10': 1 }, '2026-12-10'), true);
  assert.equal(H.periodDone({ frequency: 'daily' }, { '2026-12-09': 1 }, '2026-12-10'), false);
});

test('weekly habits count any day from Monday to today', () => {
  // 2026-12-10 is a Thursday, so the week starts Monday 2026-12-07.
  assert.equal(H.weekStart('2026-12-10'), '2026-12-07');
  assert.equal(H.periodDone({ frequency: 'weekly' }, { '2026-12-08': 1 }, '2026-12-10'), true);
  assert.equal(H.periodDone({ frequency: 'weekly' }, { '2026-12-06': 1 }, '2026-12-10'), false);
});

test('monthly and yearly habits count any day in the month or year', () => {
  assert.equal(H.periodDone({ frequency: 'monthly' }, { '2026-12-01': 1 }, '2026-12-10'), true);
  assert.equal(H.periodDone({ frequency: 'monthly' }, { '2026-11-30': 1 }, '2026-12-10'), false);
  assert.equal(H.periodDone({ frequency: 'yearly' }, { '2026-01-05': 1 }, '2026-12-10'), true);
});

test('a weekly habit with a day is due only on that day', () => {
  const h = { frequency: 'weekly', onDay: 'tuesday' };
  assert.equal(H.dueToday(h, '2026-12-08'), true);  // Tuesday
  assert.equal(H.dueToday(h, '2026-12-10'), false); // Thursday
});

test('a monthly habit with a day is due only on that day of the month', () => {
  const h = { frequency: 'monthly', onDay: 15 };
  assert.equal(H.dueToday(h, '2026-12-15'), true);
  assert.equal(H.dueToday(h, '2026-12-10'), false);
});

test('habits without a day are due every day', () => {
  assert.equal(H.dueToday({ frequency: 'weekly', onDay: null }, '2026-12-10'), true);
  assert.equal(H.dueToday({ frequency: 'daily' }, '2026-12-10'), true);
});

test('pending lists only what is still to do today', () => {
  const habits = [
    { id: 'a', title: 'Read', frequency: 'daily' },
    { id: 'b', title: 'Stretch', frequency: 'daily' },
    { id: 'c', title: 'Gym', frequency: 'weekly', onDay: 'tuesday' },
    { id: 'd', title: 'Review budget', frequency: 'monthly', onDay: 10 },
  ];
  const logs = { a: { '2026-12-10': 1 }, b: { '2026-12-09': 1 } };
  const pending = H.pendingFor(habits, logs, '2026-12-10').map(h => h.title);
  // Stretch was last done on the 9th, and the budget review is due on the 10th.
  assert.deepEqual(pending, ['Stretch', 'Review budget']);
  // On the 8th (a Tuesday) Read is not logged yet, Stretch is not logged for the 8th, and the weekly gym habit is due.
  assert.deepEqual(H.pendingFor(habits, logs, '2026-12-08').map(h => h.title), ['Read', 'Stretch', 'Gym']);
});

test('reminder slots run every three hours from 8 am to 9 pm', () => {
  assert.equal(H.slotFor(7), null);
  assert.equal(H.slotFor(8), 0);
  assert.equal(H.slotFor(10), 0);
  assert.equal(H.slotFor(11), 1);
  assert.equal(H.slotFor(20), 4);
  assert.equal(H.slotFor(21), null);
});
