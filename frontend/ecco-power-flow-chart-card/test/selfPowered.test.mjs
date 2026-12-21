// UI5 lane D (L4-C1, L4-C2): Self-powered counts the battery. Grid energy that only charges the battery is not house use, so a night of grid charge no longer reads 0 percent.
import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, ENERGY, TODAY, NOW, TZ, day, stats } from './helpers.mjs';

const b = (solar, house, imp, charge) => ({ solar, house, import: imp, charge });

test('the night of grid charge: 14.5 kWh imported, 12 of them into the battery, 4 used by the house, reads about 38 percent, not 0', () => {
  const night = [b(0, 4, 14.5, 12)];
  assert.equal(card.selfSufficiency({ house: 4, import: 14.5 }), 0, 'the old naive ratio is the 0 percent of the owner screenshot');
  assert.deepEqual(card.selfPowered(night, { house: 4, import: 14.5 }), { pct: 38, basis: 'split' });   // 1 - 2.5 / 4 = 0.375
});

test('a pure solar day is 100 percent; a day the battery alone supplied is 100 percent; a grid-only day is 0', () => {
  assert.equal(card.selfPowered([b(10, 6, 0, 0)]).pct, 100);
  assert.equal(card.selfPowered([b(0, 5, 0, 0)]).pct, 100, 'battery discharge needs no input: no import, so nothing came from the grid');
  assert.equal(card.selfPowered([b(0, 5, 5, 0)]).pct, 0);
  assert.equal(card.selfPowered([b(5, 1, 0, 3)]).pct, 100, 'solar that charges the battery is not grid energy either');
});

test('solar that charges the battery is taken off the charge before the grid is: only the rest of the charge came from the grid', () => {
  // solar 4, house 1: 3 kWh of solar surplus go into the 5 kWh charge, so only 2 kWh of the charge came from the grid; import 2.5 -> 0.5 kWh fed the house
  assert.equal(card.selfPowered([b(4, 1, 2.5, 5)]).pct, 50);
});

test('buckets are SUMMED, never averaged: a bad hour does not weigh as much as a big good one', () => {
  const r = card.selfPowered([b(0, 1, 1, 0), b(0, 9, 0, 0)]);   // 0 percent of 1 kWh and 100 percent of 9 kWh
  assert.equal(r.pct, 90);                                       // an average of the two percentages would say 50
});

test('the result is always a whole number from 0 to 100, whatever the counters say', () => {
  for (const x of [b(0, 2, 50, 0), b(100, 1, 0, 0), b(0, 0.1, 0.1, 0), b(3, 3, 3, 3), b(0, 5, 2, 9)]) {
    const r = card.selfPowered([x]);
    assert.ok(r === null || (Number.isInteger(r.pct) && r.pct >= 0 && r.pct <= 100), JSON.stringify(x));
  }
  assert.equal(card.selfPowered([b(0, 2, 50, 0)]).pct, 0);
});

test('no house use, or no usable counters, gives no number', () => {
  assert.equal(card.selfPowered([b(0, 0, 0, 0)]), null);
  assert.equal(card.selfPowered([]), null);
  assert.equal(card.selfPowered(null), null);
  assert.equal(card.selfPowered([b(0, 0, 0, 0)], { house: 0, import: 0 }), null);
});

test('without the battery-in or solar counter the old ratio is shown, as a LOWER BOUND (never invented)', () => {
  const noCharge = [{ solar: 0, house: 10, import: 4, charge: null }];
  assert.deepEqual(card.selfPowered(noCharge, { house: 10, import: 4 }), { pct: 60, basis: 'ratio' });
  assert.deepEqual(card.selfPowered([], { house: 10, import: 2.5 }), { pct: 75, basis: 'ratio' });
  assert.deepEqual(card.selfPowered([{ solar: null, house: 10, import: 4, charge: 0 }], { house: 10, import: 4 }), { pct: 60, basis: 'ratio' });
  assert.equal(card.selfPowered([], { house: 10 }), null, 'no import figure: nothing to show');
});

test('negative or missing values leave a bucket out; a split that covers too little of the period falls back to the ratio', () => {
  const r = card.selfPowered([b(0, 4, 14.5, 12), b(0, 5, -1, 0), { solar: 0, house: null, import: 1, charge: 0 }]);
  assert.deepEqual(r, { pct: 38, basis: 'split' });
  // the good buckets hold 4 of the 20 kWh of the period: below 90 percent coverage, so the whole-period ratio is shown instead
  assert.deepEqual(card.selfPowered([b(0, 4, 14.5, 12)], { house: 20, import: 10 }), { pct: 50, basis: 'ratio' });
  assert.deepEqual(card.selfPowered([b(0, 18, 3, 0), b(0, 1, 0, 0)], { house: 20, import: 3 }), { pct: 84, basis: 'split' });   // 19 of 20 kWh
});

test('energyBuckets: the hours of a day view, the days of a week, the extra daily message of a year; only rows inside the period', () => {
  const p = day('day', 0);
  const hours = [p.startMs, p.startMs + 3600000, p.endMs];   // the last one is after the period
  const mk = (f) => stats(hours, (t) => t + 3600000, 'change', f);
  const rows = card.energyBuckets(CFG, p, { dayChange: { [ENERGY.house]: mk((i) => 1 + i), [ENERGY.import]: mk(() => 2), [ENERGY.charge]: mk(() => 1), [ENERGY.solar]: mk(() => 0) } });
  assert.equal(rows.length, 2);
  assert.deepEqual(rows[1], { t: p.startMs + 3600000, solar: 0, house: 2, import: 2, charge: 1 });
  const wk = day('week', 0);
  const days = wk.edges.slice(0, 7);
  const wmk = (f) => stats(days, (t) => t + 86400000, 'change', f);
  assert.equal(card.energyBuckets(CFG, wk, { change: { [ENERGY.house]: wmk(() => 10) } }).length, 7);
  const yr = day('year', 0);
  const months = yr.edges.slice(0, 12);
  const yd = stats([yr.startMs, yr.startMs + 86400000], (t) => t + 86400000, 'change', () => 5);
  const monthRows = stats(months, (t) => t + 2678400000, 'change', () => 150);
  const got = card.energyBuckets(CFG, yr, { change: { [ENERGY.house]: monthRows }, splitDay: { [ENERGY.house]: yd } });
  assert.equal(got.length, 2, 'the year reads the daily rows, not the month rows');
  assert.equal(card.energyBuckets(CFG, yr, { change: { [ENERGY.house]: monthRows } }).length, 12, 'without the daily message it falls back to the months');
  assert.deepEqual(card.energyBuckets({ entities: {} }, p, {}), []);
});

test('buildModel (day): the night charge in hourly rows gives the split, and the total tile says Estimate and carries the one-line definition', () => {
  const p = day('day', 0);
  const hours = Array.from({ length: 6 }, (_, i) => p.startMs + i * 3600000);
  const mk = (f) => stats(hours, (t) => t + 3600000, 'change', f);
  const results = { dayChange: {
    [ENERGY.solar]: mk(() => 0), [ENERGY.house]: mk(() => 0.4), [ENERGY.import]: mk((i) => (i >= 1 && i <= 5 ? 2.5 : 0.3)), [ENERGY.charge]: mk((i) => (i >= 1 && i <= 5 ? 2.4 : 0)),
  } };
  const states = { [TODAY.house]: { state: '2.4' }, [TODAY.import]: { state: '12.8' }, [TODAY.solar]: { state: '0' } };
  const m = card.buildModel(CFG, p, results, { nowMs: NOW, tz: TZ, states });
  assert.equal(card.selfSufficiency(m.totals), 0, 'the old ratio: 12.8 imported against 2.4 used');
  assert.equal(m.selfPowered.basis, 'split');
  assert.equal(m.selfPowered.pct, 67);   // the 12 kWh of charge are not house use: 0.8 of the 2.4 kWh the house used came from the grid
  const h = card.renderTotals({ ...m, hasData: true });
  assert.match(h, /data-part="selfpowered" data-basis="split"[^>]*><span>Self-powered<\/span><b>\d+%<\/b><small>Estimate<\/small>/);
  assert.match(h, /data-part="selfnote">Self-powered is an estimate of the share of the house&#39;s use that did not come from the grid \(solar and battery both count\)\. Grid energy that only charges the battery is not counted as house use\./);
  assert.match(h, /title="Self-powered is an estimate/, 'the same words are the title of the tile (a pointer user)');
});

test('the lower-bound case says so on the tile and in the line under the totals', () => {
  const p = day('week', 0);
  const starts = p.edges.slice(0, 7);
  const mk = (f) => stats(starts, (t) => t + 86400000, 'change', f);
  const m = card.buildModel(CFG, p, { change: { [ENERGY.solar]: mk(() => 3), [ENERGY.house]: mk(() => 10), [ENERGY.import]: mk(() => 4) } }, { nowMs: NOW, tz: TZ });
  assert.deepEqual(m.selfPowered, { pct: 60, basis: 'ratio' });
  const h = card.renderTotals(m);
  assert.match(h, /data-basis="ratio"[^>]*><span>Self-powered<\/span><b>60%<\/b><small>Lower bound<\/small>/);
  assert.match(h, /Self-powered is shown as a lower bound: the battery counters are not available for this period/);
});

test('a week with the battery counters: the split is made per day and summed', () => {
  const p = day('week', 0);
  const starts = p.edges.slice(0, 7);
  const mk = (f) => stats(starts, (t) => t + 86400000, 'change', f);
  const m = card.buildModel(CFG, p, { change: { [ENERGY.solar]: mk(() => 2), [ENERGY.house]: mk(() => 10), [ENERGY.import]: mk(() => 14), [ENERGY.charge]: mk(() => 8) } }, { nowMs: NOW, tz: TZ });
  assert.equal(card.selfSufficiency(m.totals), 0, 'import beats use over the week: the naive ratio is 0');
  assert.equal(m.selfPowered.basis, 'split');
  assert.equal(m.selfPowered.pct, 40);   // per day: solar to house 2, solar to battery 0, grid to battery 8, grid to house 6 of 10 -> 40 percent
});

test('no totals and no buckets: no Self-powered tile and no definition line', () => {
  const p = day('week', 0);
  const m = card.buildModel({ entities: { solar: 'sensor.example_pv_power' } }, p, {}, { nowMs: NOW, tz: TZ });
  assert.equal(m.selfPowered, null);
  assert.doesNotMatch(card.renderTotals({ ...m, totals: { solar: 3 } }), /Self-powered/);
});
