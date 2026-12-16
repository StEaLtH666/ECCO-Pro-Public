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

// ---- VD-04 (independent review of 15 Dec 2026): no value is held through a stretch in which the recorder wrote nothing at all --------------------------------------------------
// A Home Assistant that is not running writes no row for ANY series. Holding the last value across that silence drew an unbroken 3 kW charge over the hours in which the dongle's dead-man
// had already ended it. A series that merely stays at one value (a solar sensor at 0 W all night, the battery at exactly 3 kW) is still held, because the OTHER series keep recording.
const MIN = 60000;
const hhmm = (ms) => new Date(ms).toISOString().slice(11, 16);

/** The reviewer's world: the battery charges at 3 kW from 00:30; Home Assistant stops at 01:05 and starts again at 03:30 (every entity gets a row at the start: unavailable, then a reading). */
function outageWorld(extra = {}) {
  const house = [...hist(T0, T0 + 65 * MIN, 5, (i) => 450 + (i % 3)), ...hist(T0 + 210 * MIN, NOW, 5, (i) => 470 + (i % 3))];
  const battery = [{ s: '0', lu: T0 / 1000 }, { s: '-3000', lu: (T0 + 30 * MIN) / 1000 }, { s: 'unavailable', lu: (T0 + 210 * MIN) / 1000 }, { s: '-120', lu: (T0 + 211 * MIN) / 1000 }];
  const solar = [{ s: '0', lu: T0 / 1000 }, { s: 'unavailable', lu: (T0 + 210 * MIN) / 1000 }, { s: '0', lu: (T0 + 211 * MIN) / 1000 }];
  const results = { history: { [IDS.battery]: battery, [IDS.house]: house, [IDS.solar]: solar, ...extra }, hourly: {}, dayChange: {} };
  return card.buildModel({ ...CFG, battery_charge_positive: false }, day('day', 0), results, { nowMs: NOW, tz: TZ, states: {} });
}

test('VD-04 recorderSilences: the stretches in which NONE of the series recorded anything, and nothing else', () => {
  const a = [{ t: T0, v: 1 }, { t: T0 + 10 * MIN, v: 1 }, { t: T0 + 40 * MIN, v: 2 }];
  const b = [{ t: T0 + 20 * MIN, v: 5 }, { t: T0 + 30 * MIN, v: null }];
  // the union is 0, 10, 20, 30, 40: no stretch above 15 minutes
  assert.deepEqual(card.recorderSilences([a, b], T0 + 50 * MIN), []);
  // exactly the bound is not a silence, a minute more is
  assert.deepEqual(card.recorderSilences([[{ t: T0, v: 1 }, { t: T0 + 15 * MIN, v: 1 }]], T0 + 15 * MIN), []);
  assert.deepEqual(card.recorderSilences([[{ t: T0, v: 1 }, { t: T0 + 16 * MIN, v: 1 }]], T0 + 16 * MIN), [{ from: T0, to: T0 + 16 * MIN }]);
  // a series that is quiet for hours while another one records is NOT a silence
  const quiet = [{ t: T0, v: 0 }];
  const busy = hist(T0, T0 + 6 * HOUR, 5, (i) => 400 + (i % 4)).map((r) => ({ t: r.lu * 1000, v: Number(r.s) }));
  assert.deepEqual(card.recorderSilences([quiet, busy], T0 + 6 * HOUR), []);
  // the tail after the last row, up to the end the caller names, is one when it is longer than the bound
  assert.deepEqual(card.recorderSilences([busy], T0 + 7 * HOUR), [{ from: T0 + 6 * HOUR, to: T0 + 7 * HOUR }]);
  // a null row is a recording (the entity went unavailable: Home Assistant was running), an empty input and a missing end give nothing
  assert.deepEqual(card.recorderSilences([[{ t: T0, v: 1 }, { t: T0 + 10 * MIN, v: null }]], T0 + 20 * MIN), []);
  assert.deepEqual(card.recorderSilences([], T0 + HOUR), []);
  assert.deepEqual(card.recorderSilences([[{ t: T0, v: 1 }]], NaN), []);
});

test('VD-04 holdSteps: with the silences the held points stop at the last recorded moment and resume after the silence; without them nothing changes', () => {
  const pts = [{ t: T0 + 30 * MIN, v: 3000 }, { t: T0 + 210 * MIN, v: null }];
  const silences = [{ from: T0 + 65 * MIN, to: T0 + 210 * MIN }];
  const plain = card.holdSteps(pts, T0 + 4 * HOUR);
  assert.equal(plain.filter((p) => p.v === 3000).length, 19, 'the earlier behaviour (the review probe, here over 3 h): the 3000 W row, 17 held points and one just before the next row');
  const held = card.holdSteps(pts, T0 + 4 * HOUR, card.GAP_MS, silences).filter((p) => p.v === 3000);
  assert.deepEqual(held.map((p) => hhmm(p.t)), ['00:30', '00:40', '00:50', '01:00', '01:05'], 'the line runs to the last moment anything was recorded, then stops');
  assert.equal(card.runs(card.holdSteps(pts, T0 + 4 * HOUR, card.GAP_MS, silences)).length, 1, 'one run: the null row breaks the line after it');
  // a value after a silence is held again from the next row
  const after = card.holdSteps([{ t: T0 + 30 * MIN, v: 3000 }, { t: T0 + 210 * MIN, v: 0 }, { t: T0 + 230 * MIN, v: 7 }], T0 + 4 * HOUR, card.GAP_MS, silences);
  assert.equal(after.filter((p) => p.t > T0 + 65 * MIN && p.t < T0 + 210 * MIN).length, 0, 'nothing is drawn inside the silence');
  assert.ok(after.some((p) => p.t === T0 + 210 * MIN), 'the row that ends the silence is kept');
  assert.equal(card.runs(after).length, 2, 'the silence is a break in the line');
  // a silence the value is not held across anyway changes nothing, and an empty list is the earlier behaviour
  assert.deepEqual(card.holdSteps(pts, T0 + 4 * HOUR, card.GAP_MS, []), plain);
});

test('VD-04 buildModel: Home Assistant stops 01:05 to 03:30 during a 3 kW charge: the chart does NOT draw the charge through it (FAILS on 9a8ef71)', () => {
  const m = outageWorld();
  const bat = m.series.battery;
  assert.ok(bat.filter((p) => p.t > T0 + 65 * MIN && p.t < T0 + 210 * MIN).length === 0, 'no battery point inside the silence');
  assert.ok(card.runs(bat).length >= 2, 'the silence is a break in the line');
  const tip = (hh, mm, name) => card.tooltipFor(m, T0 + (hh * 60 + mm) * MIN).rows.find((r) => r.name === name).value;
  assert.equal(tip(0, 50, 'Battery'), '3.00 kW', 'before the outage the charge reads above zero');
  assert.equal(tip(1, 3, 'Battery'), '3.00 kW', 'to the last moment anything was recorded');
  for (const [hh, mm] of [[1, 20], [2, 0], [3, 0], [3, 20]]) assert.equal(tip(hh, mm, 'Battery'), 'no data', `${hh}:${mm} lies inside the silence: no data, not the held 3 kW`);
  assert.equal(tip(3, 31, 'Solar'), '0 W', 'after the restart the series read again');
  assert.equal(tip(3, 45, 'Battery'), '120 W', 'charging reads above zero after the restart too (the sign is the same in every period)');
  assert.equal(m.notes.length, 1);
  assert.match(m.notes[0], /^Nothing was recorded from 01:05 to 03:30 \(Home Assistant was probably not running, or the house was perfectly still\), so the lines stop there/);
  assert.equal(card.clean(m.notes[0]), m.notes[0], 'the note survives the card text limit whole');
});

test('VD-04 buildModel: the steady series that D2-10 was about stay unbroken while the others keep recording', () => {
  // the night charge of the existing test, with a busy house: one row for the battery for hours, none for solar, the house changes every five minutes
  const rows = [{ s: '0', lu: T0 / 1000 }, { s: '-3000', lu: (T0 + 30 * MIN) / 1000 }, { s: '0', lu: (T0 + 205 * MIN) / 1000 }, { s: '485', lu: (T0 + 360 * MIN) / 1000 }];
  const results = { history: { [IDS.battery]: rows, [IDS.solar]: [{ s: '0', lu: T0 / 1000 }], [IDS.house]: hist(T0, NOW, 5, (i) => 400 + (i % 7)) }, hourly: {}, dayChange: {} };
  const m = card.buildModel({ ...CFG, battery_charge_positive: false }, day('day', 0), results, { nowMs: NOW, tz: TZ, states: {} });
  assert.equal(card.runs(m.series.battery).length, 1, 'the battery is one unbroken run');
  assert.equal(card.runs(m.series.solar).length, 1, 'a solar sensor at 0 W all night is one unbroken run');
  assert.deepEqual(m.notes, [], 'no note: the recorder was never silent');
  assert.equal(card.tooltipFor(m, T0 + 94 * MIN).rows.find((r) => r.name === 'Battery').value, '3.00 kW');
  assert.equal(card.tooltipFor(m, T0 + 4 * HOUR).rows.find((r) => r.name === 'Solar').value, '0 W');
});

test('VD-04 buildModel: a chart with ONE series cannot compare, so a silence of that series is a gap (the safe reading)', () => {
  const rows = [{ s: '-3000', lu: (T0 + 30 * MIN) / 1000 }, { s: '0', lu: (T0 + 205 * MIN) / 1000 }];
  const only = card.buildModel({ entities: { battery: IDS.battery }, battery_charge_positive: false }, day('day', 0), { history: { [IDS.battery]: rows }, hourly: {}, dayChange: {} }, { nowMs: NOW, tz: TZ, states: {} });
  assert.ok(card.runs(only.series.battery).length >= 2, 'a hole in the middle of the charge (honest: nothing recorded, nothing to compare with)');
  assert.ok(only.notes.length >= 1 && /Nothing was recorded/.test(only.notes[0]));
});

test('VD-04 tooltip: inside a stretch where the line is not drawn the value is no data, however near the nearest point is; hourly statistics keep their nearest-hour reading', () => {
  const pts = [{ t: T0, v: 100 }, { t: T0 + 10 * MIN, v: 110 }, { t: T0 + 50 * MIN, v: 200 }, { t: T0 + 60 * MIN, v: 210 }];
  assert.equal(card.insideBreak(pts, T0 + 5 * MIN), false, 'ten minutes apart: the line is drawn');
  assert.equal(card.insideBreak(pts, T0 + 30 * MIN), true, 'forty minutes apart: the line is not drawn');
  assert.equal(card.insideBreak(pts, T0 + 12 * MIN), true, 'two minutes after a point, but inside the break');
  assert.equal(card.insideBreak(pts, T0 + 10 * MIN), false, 'exactly on a point');
  assert.equal(card.insideBreak(pts, T0 + 2 * HOUR), false, 'after the last point there is no break to be in');
  assert.equal(card.insideBreak(pts, T0 - HOUR), false);
  assert.equal(card.insideBreak([], T0), false);
  const model = (extra) => ({ mode: 'power', series: { house: pts }, hidden: new Set(), tz: TZ, period: day('day', 0), ...extra });
  const row = (m, t) => card.tooltipFor(m, t).rows[0].value;
  assert.equal(row(model(), T0 + 12 * MIN), 'no data');
  assert.equal(row(model(), T0 + 8 * MIN), '110 W');
  assert.equal(row(model({ fromStats: 1 }), T0 + 12 * MIN), '110 W', 'a day drawn from hourly statistics keeps its nearest-hour reading');
});

test('VD-04: the README and the source say what the card does now, in the same words', async () => {
  const { readFileSync } = await import('node:fs');
  const { cardDir } = await import('./helpers.mjs');
  const readme = readFileSync(`${cardDir}/README.md`, 'utf8').replace(/\r\n/g, '\n');
  assert.doesNotMatch(readme, /never invents a value/i, 'the old claim is gone');
  assert.match(readme, /holds that last VALUE across the quiet.*only while the recorder was running/is);
  assert.match(readme, /stops there/i);
  assert.match(readme, /15 minutes/);
  assert.match(readme, /perfectly still/);
  assert.equal(card.SILENCE_MS, 15 * 60 * 1000);
});
