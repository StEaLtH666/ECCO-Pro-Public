import test from 'node:test';
import assert from 'node:assert/strict';
import { SD } from '../lib/entities.mjs';
import { autoInputs, parseAutoInputs, etaMs, hhmm, sentence } from '../lib/gentle_math.mjs';

test('the synthetic day reproduces the figures of the earlier renders at 02:10 on 13 Dec', () => {
  const rows = SD.simDay(SD.D13);
  assert.equal(rows.length, 288);
  const now = SD.D13 + (2 * 60 + 10) * 60000;
  const n = SD.rowAt(rows, now);
  assert.equal(Math.round(n.house), 1400);
  assert.equal(Math.round(n.bat), 3000);
  assert.equal(Math.round(n.grid), 4400);
  assert.equal(Math.round(n.soc), 57);
  assert.equal(Math.round(n.pv), 0);
  assert.equal(SD.kwhOf(rows, 'import', now).toFixed(2), '7.35');
  assert.equal(SD.kwhOf(rows, 'charge', now).toFixed(2), '5.25');
  assert.equal(SD.kwhOf(rows, 'house', now).toFixed(2), '2.10');
});
test('and at 12:00 on 12 Dec', () => {
  const y = SD.simDay(SD.D12);
  const m = SD.rowAt(y, SD.D12 + 12 * 3600000);
  assert.equal(Math.round(m.pv), 850);
  assert.equal(Math.round(m.house), 1400);
  assert.equal(Math.round(m.bat), -550);
  assert.equal(m.soc.toFixed(1), '53.9');
});
test('every day is deterministic and the same on a second call', () => {
  const a = SD.simDay(SD.D12 - 3 * SD.DAY), b = SD.simDay(SD.D12 - 3 * SD.DAY);
  assert.deepEqual(a, b);
  assert.notDeepEqual(a.map((r) => r.pv), SD.simDay(SD.D12 - 4 * SD.DAY).map((r) => r.pv));
});
test('the sun is below the horizon at 02:10 and above it at noon in December', () => {
  assert.ok(SD.sunAt(SD.D13 + 2 * 3600000).el < -0.833);
  assert.ok(SD.sunAt(SD.D12 + 12 * 3600000).el > 0);
});

test('the 23 fields of auto_inputs and the ETA agree with the package arithmetic (03:22 for 3450 Wh at 60 A)', () => {
  const now = SD.D13 + (2 * 60 + 10) * 60000, end = SD.D13 + 5.5 * 3600000;
  const s = autoInputs({ src: 'tou', target: 80, soc: 57, endMs: end, bufferMin: 30, nowMs: now, lo: 60, hi: 185, capacityKwh: 15, houseW: 1400, ceilingW: 11000, done: false, over: false });
  const p = parseAutoInputs(s);
  assert.equal(p.ok, true); assert.equal(p.fields, 23);
  assert.equal(p.whneed, 3450); assert.equal(p.needa, 30); assert.equal(p.capa, 160); assert.equal(p.capw, 8820); assert.equal(p.wpa, 53.5); assert.equal(p.eff, 0.9);
  assert.equal(hhmm(etaMs(now, p.whneed, 60)), '03:22');
  assert.equal(sentence({ kind: 'charging', amps: 60, targetPct: 80, nowMs: now, whneed: p.whneed }), 'Charging at 60 A (Auto), on track to reach 80% by 03:22.');
});
test('a BAD auto_inputs string has three fields and parses as not ok', () => {
  const p = parseAutoInputs('BAD;WINDOW_UNDERIVABLE;No window.');
  assert.deepEqual([p.ok, p.code, p.text], [false, 'WINDOW_UNDERIVABLE', 'No window.']);
  assert.equal(parseAutoInputs('OK;tou;80').ok, false);
});
