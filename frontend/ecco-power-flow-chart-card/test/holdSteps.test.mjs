import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, IDS, NOW, TZ, day, hist } from './helpers.mjs';

const HOUR = 3600000;
const T0 = Date.UTC(2026, 11, 12, 0, 0);

test('holdSteps: one row that holds for hours becomes an unbroken run', () => {
  const pts = [{ t: T0, v: 0 }, { t: T0 + 30 * 60000, v: -3000 }, { t: T0 + 205 * 60000, v: 0 }, { t: T0 + 360 * 60000, v: 485 }];
  assert.equal(card.runs(pts).length, 4, 'without the step every long silence is a hole');
  const held = card.holdSteps(pts, T0 + 15 * HOUR);
  assert.equal(card.runs(held).length, 1, 'with it the run is unbroken');
  assert.ok(held.length > pts.length);
  // every repeated point carries the value of the row before it and no new value
  for (let i = 1; i < held.length; i += 1) assert.ok(held[i].v === held[i - 1].v || pts.some((p) => p.t === held[i].t && p.v === held[i].v));
  // after the last row the value is held up to the end the caller names, not beyond
  assert.equal(held[held.length - 1].t, T0 + 15 * HOUR - 1);
});

test('holdSteps: rows closer than the gap are left alone, and a null row still breaks the line', () => {
  const close = [{ t: T0, v: 5 }, { t: T0 + 5 * 60000, v: 6 }, { t: T0 + 10 * 60000, v: 7 }];
  assert.deepEqual(card.holdSteps(close, T0 + 12 * 60000), close);
  const withNull = [{ t: T0, v: 100 }, { t: T0 + 2 * HOUR, v: null }, { t: T0 + 4 * HOUR, v: 200 }];
  const held = card.holdSteps(withNull, T0 + 6 * HOUR);
  const rs = card.runs(held);
  assert.equal(rs.length, 2, 'the unavailable stretch stays a break');
  assert.ok(held.every((p) => p.v === null || p.v === 100 || p.v === 200), 'no value is invented');
  assert.ok(card.holdSteps([], T0 + HOUR).length === 0 && card.holdSteps([{ t: T0, v: null }], T0 + 9 * HOUR).length === 1);
});

test('buildModel (day): a steady battery value is drawn through the night and its tooltip reads it', () => {
  const p = day('day', 0);
  // the recorder answer for a night charge: the start-of-day state, one change when the charge starts, one when it ends, one at 06:00
  const rows = [{ s: '0', lu: T0 / 1000 }, { s: '-3000', lu: (T0 + 30 * 60000) / 1000 }, { s: '0', lu: (T0 + 205 * 60000) / 1000 }, { s: '485', lu: (T0 + 360 * 60000) / 1000 }];
  const results = { history: { [IDS.battery]: rows, [IDS.house]: hist(T0, NOW, 5, () => 450) }, hourly: {}, dayChange: {} };
  const m = card.buildModel({ ...CFG, battery_charge_positive: false }, p, results, { nowMs: NOW, tz: TZ, states: {} });
  assert.equal(card.runs(m.series.battery).length, 1);
  const at = (hh, mm) => card.tooltipFor(m, T0 + (hh * 60 + mm) * 60000).rows.find((r) => r.name === 'Battery').value;
  assert.equal(at(1, 34), '3.00 kW', 'charging reads above zero in the middle of the charge');
  assert.equal(at(4, 14), '0 W', 'the idle hour after it reads 0 W, not no data');
  assert.equal(at(12, 0), '-485 W', 'discharging reads below zero');
});
