// Unit tests for the investment and goal maths. Run with: npm run test:unit
// The module lives inline in index.html (<script id="invest-math">), so the tests read it from there.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

function loadInvestMath() {
  const html = fs.readFileSync(path.join(__dirname, '..', '..', 'index.html'), 'utf8');
  const m = html.match(/<script id="invest-math">([\s\S]*?)<\/script>/);
  if (!m) throw new Error('invest-math script block not found in index.html');
  const win = {};
  new Function('window', 'globalThis', m[1])(win, win);
  return win.InvestMath;
}
const I = loadInvestMath();
const near = (a, b, tol) => assert.ok(Math.abs(a - b) <= tol, `expected ${b}, got ${a}`);

test('a monthly SIP with no step-up matches the annuity-due formula', () => {
  // 10,000 a month at 12% for 10 years, paid at the start of each month: FV = c * ((1+r)^n - 1) / r * (1+r).
  const r = 0.01, n = 120;
  const fv = 10000 * (Math.pow(1 + r, n) - 1) / r * (1 + r);
  near(I.project({ monthly: 10000, annualReturnPct: 12, years: 10 }).corpus, fv, 0.5);
});

test('zero years and zero amounts give zero growth', () => {
  const p = I.project({ monthly: 10000, annualReturnPct: 12, years: 0 });
  assert.equal(p.corpus, 0);
  assert.equal(p.invested, 0);
  assert.equal(I.project({ monthly: 0, lumpSum: 0, annualReturnPct: 12, years: 5 }).corpus, 0);
});

test('a lump sum grows monthly at the annual rate', () => {
  near(I.project({ lumpSum: 100000, annualReturnPct: 12, years: 1 }).corpus, 100000 * Math.pow(1.01, 12), 0.01);
});

test('step-up raises each year and invested totals include it', () => {
  const flat = I.project({ monthly: 10000, annualReturnPct: 10, years: 5 });
  const up = I.project({ monthly: 10000, stepUpPct: 10, annualReturnPct: 10, years: 5 });
  assert.ok(up.corpus > flat.corpus);
  assert.equal(up.rows[0].monthly, 10000);
  near(up.rows[1].monthly, 11000, 1e-6);
  near(up.rows[4].monthly, 14641, 1e-6);
  near(up.invested, 12 * (10000 + 11000 + 12100 + 13310 + 14641), 0.01);
  assert.ok(Math.abs(up.gains - (up.corpus - up.invested)) < 1e-6);
});

test('real value is discounted by inflation', () => {
  const p = I.project({ monthly: 10000, annualReturnPct: 12, years: 10, inflationPct: 6 });
  near(p.realCorpus, p.corpus / Math.pow(1.06, 10), 0.01);
});

test('required monthly reaches the target exactly', () => {
  const target = 10000000;
  const need = I.requiredMonthly({ target: target, years: 15, annualReturnPct: 12 });
  assert.equal(need.reachable, true);
  near(I.project({ monthly: need.monthly, years: 15, annualReturnPct: 12 }).corpus, target, 1);
});

test('a lump sum that already covers the target needs no monthly saving', () => {
  const need = I.requiredMonthly({ target: 100000, lumpSum: 500000, years: 5, annualReturnPct: 8 });
  assert.equal(need.monthly, 0);
  assert.ok(need.surplusLump > 0);
});

test('required step-up is found and reaches the target', () => {
  const o = { target: 10000000, years: 15, annualReturnPct: 12, monthly: 10000 };
  const s = I.requiredStepUp(o);
  assert.equal(s.reachable, true);
  near(I.project(Object.assign({}, o, { stepUpPct: s.stepUpPct })).corpus, o.target, 5000);
});

test('step-up is zero when the flat plan already reaches the target, and unreachable when even 100% is not enough', () => {
  assert.equal(I.requiredStepUp({ target: 100000, years: 5, annualReturnPct: 12, monthly: 10000 }).stepUpPct, 0);
  const far = I.requiredStepUp({ target: 1e12, years: 2, annualReturnPct: 5, monthly: 1000 });
  assert.equal(far.reachable, false);
  assert.equal(far.stepUpPct, null);
});

test('years to target is the first year that reaches it', () => {
  const y = I.yearsToTarget({ target: 5000000, monthly: 10000, annualReturnPct: 12 });
  assert.ok(y > 0 && y <= 50);
  assert.ok(I.project({ monthly: 10000, annualReturnPct: 12, years: y }).corpus >= 5000000);
  assert.ok(I.project({ monthly: 10000, annualReturnPct: 12, years: y - 1 }).corpus < 5000000);
  assert.equal(I.yearsToTarget({ target: 1e12, monthly: 1, annualReturnPct: 0 }), null);
});

test('expected return uses the risk level and falls back to medium', () => {
  assert.equal(I.expectedReturn('Low'), 7);
  assert.equal(I.expectedReturn('High'), 12);
  assert.equal(I.expectedReturn('Nonsense'), 10);
});

test('a high-rate loan is prepaid when savings cannot beat it', () => {
  const r = I.recommendPlan({ income: 100000, expenses: 30000, loanEmi: 25000, loanRate: 14, emergencyMonths: 6, horizonYears: 10, risk: 'Medium', goal: 'Balanced' });
  assert.equal(r.headline.text, 'Prepay the loan with spare cash');
});

test('a low-rate loan is kept and the cash invested', () => {
  const r = I.recommendPlan({ income: 100000, expenses: 30000, loanEmi: 25000, loanRate: 8, emergencyMonths: 6, horizonYears: 10, risk: 'High', goal: 'Balanced' });
  assert.equal(r.headline.text, 'Invest and keep the loan running');
});

test('"Debt free sooner" lowers the bar for prepaying', () => {
  // Medium risk assumes 10%. At 9% the loan sits under the balanced bar and above the debt-free bar.
  const base = { income: 100000, expenses: 30000, loanEmi: 25000, loanRate: 9, emergencyMonths: 6, horizonYears: 10, risk: 'Medium' };
  assert.equal(I.recommendPlan(Object.assign({}, base, { goal: 'Balanced' })).headline.text, 'Invest and keep the loan running');
  assert.equal(I.recommendPlan(Object.assign({}, base, { goal: 'Debt free sooner' })).headline.text, 'Prepay the loan with spare cash');
});

test('an emergency fund under three months comes first', () => {
  const r = I.recommendPlan({ income: 100000, expenses: 30000, loanEmi: 25000, loanRate: 14, emergencyMonths: 1, horizonYears: 10, risk: 'Medium', goal: 'Balanced' });
  assert.equal(r.headline.text, 'Build an emergency fund first');
});

test('EMIs above 40% of take-home pay are flagged as watch, and above 50% as stretched', () => {
  const watch = I.recommendPlan({ income: 100000, expenses: 20000, loanEmi: 45000, loanRate: 9, emergencyMonths: 6, horizonYears: 10, risk: 'Medium' });
  assert.equal(watch.numbers.verdict, 'Watch');
  assert.equal(watch.headline.tone, 'hold');
  const stretched = I.recommendPlan({ income: 100000, expenses: 20000, loanEmi: 60000, loanRate: 9, emergencyMonths: 6, horizonYears: 10, risk: 'Medium' });
  assert.equal(stretched.numbers.verdict, 'Stretched');
});

test('spending more than income is the first warning', () => {
  const r = I.recommendPlan({ income: 50000, expenses: 40000, loanEmi: 20000, loanRate: 9, emergencyMonths: 6, horizonYears: 10, risk: 'Medium' });
  assert.equal(r.headline.text, 'Your monthly outflow is more than your income');
  assert.ok(r.numbers.surplus < 0);
});

test('no income gives a prompt, not a recommendation', () => {
  const r = I.recommendPlan({ income: 0 });
  assert.equal(r.numbers, null);
  assert.match(r.headline.text, /take-home/);
});

test('a short horizon warns against equities', () => {
  const r = I.recommendPlan({ income: 100000, expenses: 20000, loanEmi: 0, emergencyMonths: 6, horizonYears: 2, risk: 'High', goal: 'Grow wealth' });
  assert.ok(r.points.some(p => /under 3 years/.test(p.text)));
});
