import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, IDS, NOW, TZ, day, hist, stats } from './helpers.mjs';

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

// ---- H-03 and H-04 (independent review of 16 Dec 2026) ----------------------------------------------------------------------------------------------------------------------------------------
// H-03: a recorder pause of 15 to 20 minutes with no unavailable row was drawn as a straight line (the line breaks only after 20 minutes) and its tooltip read the old value, while the note under the
// chart said the lines stop there; and a series with no row after a silence had its old value drawn again after it. H-04: the "nothing is drawn here" tooltip rule was switched off for EVERY series when
// ANY series was drawn from hourly statistics, and the silence note went with it. Probes P1, P2 and P3 of the review are the first three tests; each FAILS on 4515eb5.
const SEC = 1000;
const rowsEvery = (t0, t1, stepMs, f) => { const r = []; let i = 0; for (let t = t0; t <= t1; t += stepMs) { r.push({ s: String(f(i)), lu: t / 1000 }); i += 1; } return r; };

/** P1: the battery charges at 3 kW from 00:30; the recorder writes nothing from 01:05 to 01:22 (17 minutes), with NO unavailable row; the battery's next row is 0 W at 01:22. */
function pauseWorld({ stepMs = 5 * MIN, hourly = {}, history = {} } = {}) {
  const house = [...rowsEvery(T0, T0 + 65 * MIN, stepMs, (i) => 450 + (i % 3)), ...rowsEvery(T0 + 82 * MIN, NOW, stepMs, (i) => 470 + (i % 3))];
  const battery = [{ s: '0', lu: T0 / 1000 }, { s: '-3000', lu: (T0 + 30 * MIN) / 1000 }, { s: '0', lu: (T0 + 82 * MIN) / 1000 }];
  const solar = [{ s: '0', lu: T0 / 1000 }];
  const results = { history: { [IDS.battery]: battery, [IDS.house]: house, [IDS.solar]: solar, ...history }, hourly, dayChange: {} };
  return card.buildModel({ ...CFG, battery_charge_positive: false }, day('day', 0), results, { nowMs: NOW, tz: TZ, states: {} });
}
const tipAt = (m, hh, mm, name) => card.tooltipFor(m, T0 + (hh * 60 + mm) * MIN).rows.find((r) => r.name === name).value;

test('H-03 (P1): a 17 minute pause of the recorder with no unavailable row breaks the line and reads no data, as the note says (FAILS on 4515eb5: one run, 3.00 kW at 01:10)', () => {
  const m = pauseWorld();
  const bat = m.series.battery;
  assert.equal(card.runs(bat).length, 2, 'the charge up to 01:05 and the row at 01:22 are two runs, not one straight line');
  assert.equal(bat.filter((p) => p.t > T0 + 65 * MIN && p.t < T0 + 82 * MIN && p.v !== null).length, 0, 'no value is drawn inside the pause');
  assert.equal(tipAt(m, 1, 4, 'Battery'), '3.00 kW', 'to the last moment anything was recorded');
  assert.equal(tipAt(m, 1, 5, 'Battery'), '3.00 kW', 'exactly on the last recorded moment');
  for (const [hh, mm] of [[1, 6], [1, 10], [1, 15], [1, 20], [1, 21]]) assert.equal(tipAt(m, hh, mm, 'Battery'), 'no data', `${hh}:${mm} lies inside the pause`);
  assert.equal(tipAt(m, 1, 22, 'Battery'), '0 W', 'the row that ends the pause reads again');
  assert.equal(tipAt(m, 1, 30, 'Battery'), '0 W');
  assert.equal(m.notes.length, 1);
  assert.match(m.notes[0], /^Nothing was recorded from 01:05 to 01:22 \(/);
  assert.deepEqual(m.silences, [{ from: T0 + 65 * MIN, to: T0 + 82 * MIN }], 'the model carries the silences it drew');
});

test('H-03: the break survives bucketing: a busy house (a row every 20 s, thousands of points) still shows the 17 minute pause as two runs and no data inside it', () => {
  const m = pauseWorld({ stepMs: 20 * SEC });
  const house = m.series.house;
  assert.ok(house.length <= card.MAX_POINTS + 4, `bucketed (${house.length} points)`);
  assert.equal(card.runs(house).length, 2, 'two runs: bucketing must not swallow the break');
  assert.equal(tipAt(m, 1, 12, 'House'), 'no data');
  assert.match(tipAt(m, 0, 40, 'House'), /W$/);
  assert.match(tipAt(m, 3, 0, 'House'), /W$/);
});

test('H-03 (P3): a series with no row after a silence is NOT held again after it; the next row of its own starts the hold again (FAILS on 4515eb5: 10 held points after the silence)', () => {
  const pts = [{ t: T0 + 30 * MIN, v: 3000 }, { t: T0 + 300 * MIN, v: 0 }];
  const sil = [{ from: T0 + 65 * MIN, to: T0 + 210 * MIN }];
  const out = card.holdSteps(pts, T0 + 6 * HOUR, card.GAP_MS, sil);
  assert.deepEqual(out.filter((p) => p.v === 3000).map((p) => hhmm(p.t)), ['00:30', '00:40', '00:50', '01:00', '01:05'], 'held up to the last recorded moment');
  assert.equal(out.filter((p) => p.t > T0 + 65 * MIN && p.t < T0 + 300 * MIN).length, 0, 'no point after the silence until the series has a row of its own');
  assert.equal(card.runs(out).length, 2, 'the row at 05:00 starts a new run');
  assert.ok(out.some((p) => p.t === T0 + 300 * MIN && p.v === 0) && out[out.length - 1].t === T0 + 6 * HOUR - 1 && out[out.length - 1].v === 0, 'and the hold runs on from that row to the end');
  // two silences before the next row: the first one ends the hold
  const two = card.holdSteps(pts, T0 + 8 * HOUR, card.GAP_MS, [...sil, { from: T0 + 240 * MIN, to: T0 + 270 * MIN }]);
  assert.equal(two.filter((p) => p.t > T0 + 65 * MIN && p.t < T0 + 300 * MIN).length, 0);
});

test('H-03: a value is held up to the last recorded moment even when the next row is closer than the gap (a silence of 15 to 20 minutes)', () => {
  const pts = [{ t: T0 + 64 * MIN, v: 3000 }, { t: T0 + 82 * MIN, v: 0 }];
  const sil = [{ from: T0 + 65 * MIN, to: T0 + 82 * MIN }];
  const out = card.holdSteps(pts, T0 + 2 * HOUR, card.GAP_MS, sil);
  assert.ok(out.some((p) => p.t === T0 + 65 * MIN && p.v === 3000), 'the line runs to 01:05');
  assert.equal(out.filter((p) => p.t > T0 + 65 * MIN && p.t < T0 + 82 * MIN).length, 0);
  // a silence that starts exactly at the series' own last row needs no held point
  const own = card.holdSteps([{ t: T0 + 65 * MIN, v: 3000 }, { t: T0 + 82 * MIN, v: 0 }], T0 + 2 * HOUR, card.GAP_MS, sil);
  assert.deepEqual(own.map((p) => hhmm(p.t)).slice(0, 3), ['01:05', '01:22', '01:32'], 'the two rows, then the hold after the second');
  assert.equal(own.filter((p) => p.t > T0 + 65 * MIN && p.t < T0 + 82 * MIN).length, 0);
});

test('H-03 breakAtSilences: a null point at the last point before each silence, so runs() always breaks; nothing is added where there is nothing to break', () => {
  const pts = [{ t: T0, v: 1 }, { t: T0 + 10 * MIN, v: 2 }, { t: T0 + 27 * MIN, v: 3 }, { t: T0 + 37 * MIN, v: 4 }];
  const sil = [{ from: T0 + 10 * MIN, to: T0 + 27 * MIN }];
  const out = card.breakAtSilences(pts, sil);
  assert.deepEqual(out.map((p) => [p.t - T0, p.v]), [[0, 1], [10 * MIN, 2], [10 * MIN, null], [27 * MIN, 3], [37 * MIN, 4]]);
  assert.equal(card.runs(pts).length, 1, 'before: the 17 minutes are inside the gap bound, one straight line');
  assert.equal(card.runs(out).length, 2, 'after: two runs');
  assert.equal(pts.length, 4, 'the input is not changed');
  assert.deepEqual(card.breakAtSilences(pts, []), pts);
  assert.deepEqual(card.breakAtSilences([], sil), []);
  // already broken (the point before the silence is a null): left alone
  const broken = [{ t: T0, v: 1 }, { t: T0 + 10 * MIN, v: null }, { t: T0 + 27 * MIN, v: 3 }];
  assert.deepEqual(card.breakAtSilences(broken, sil), broken);
  // nothing was drawn before the silence: nothing to break
  assert.deepEqual(card.breakAtSilences([{ t: T0 + 27 * MIN, v: 3 }], sil), [{ t: T0 + 27 * MIN, v: 3 }]);
  // a silence at the end (to = the end of the day so far): the line ends and nothing is drawn after it
  const tail = card.breakAtSilences([{ t: T0, v: 1 }, { t: T0 + 10 * MIN, v: 2 }], [{ from: T0 + 10 * MIN, to: T0 + 40 * MIN }]);
  assert.deepEqual(tail.map((p) => p.v), [1, 2, null]);
  // two silences, each broken once, in time order
  const many = card.breakAtSilences([{ t: 0, v: 1 }, { t: 10, v: 1 }, { t: 100, v: 2 }, { t: 110, v: 2 }, { t: 300, v: 3 }], [{ from: 10, to: 100 }, { from: 110, to: 300 }]);
  assert.deepEqual(many.map((p) => p.v), [1, 1, null, 2, 2, null, 3]);
});

test('H-03 insideBreak: after a point that broke the line (a null) nothing is drawn up to the next point, however close it is; a value exactly on a point still reads', () => {
  const pts = [{ t: T0, v: 100 }, { t: T0 + 10 * MIN, v: 110 }, { t: T0 + 10 * MIN, v: null }, { t: T0 + 27 * MIN, v: 5 }];
  assert.equal(card.insideBreak(pts, T0 + 15 * MIN), true, 'seventeen minutes apart, the first of them a break');
  assert.equal(card.insideBreak(pts, T0 + 26 * MIN), true);
  assert.equal(card.insideBreak(pts, T0 + 10 * MIN), false, 'exactly on the last recorded moment');
  assert.equal(card.insideBreak(pts, T0 + 5 * MIN), false, 'before it the line is drawn');
  assert.equal(card.insideBreak(pts, T0 + 27 * MIN), false);
  assert.equal(card.insideBreak(pts.slice(0, 3), T0 + 20 * MIN), true, 'after a break at the end of the series there is nothing to read');
});

test('H-04 (P2): in a mixed world (one series from hourly statistics) the other series keep their no data rule and the silence note stays (FAILS on 4515eb5: 3.00 kW at 01:15, 01:20, 01:30; one note)', () => {
  const gridHourly = stats(Array.from({ length: 15 }, (_, h) => T0 + h * HOUR), (t) => t + HOUR, 'mean', () => 100);
  const house = [...hist(T0, T0 + 65 * MIN, 5, (i) => 450 + (i % 3)), ...hist(T0 + 210 * MIN, NOW, 5, (i) => 470 + (i % 3))];
  const battery = [{ s: '0', lu: T0 / 1000 }, { s: '-3000', lu: (T0 + 30 * MIN) / 1000 }, { s: 'unavailable', lu: (T0 + 210 * MIN) / 1000 }, { s: '-120', lu: (T0 + 211 * MIN) / 1000 }];
  const solar = [{ s: '0', lu: T0 / 1000 }, { s: 'unavailable', lu: (T0 + 210 * MIN) / 1000 }, { s: '0', lu: (T0 + 211 * MIN) / 1000 }];
  const results = { history: { [IDS.battery]: battery, [IDS.house]: house, [IDS.solar]: solar, [IDS.grid]: [] }, hourly: { [IDS.grid]: gridHourly }, dayChange: {} };
  const m = card.buildModel({ ...CFG, battery_charge_positive: false }, day('day', 0), results, { nowMs: NOW, tz: TZ, states: {} });
  assert.equal(m.fromStats, 1);
  assert.deepEqual(m.statsKeys, ['grid'], 'the model says which series are drawn from statistics');
  for (const [hh, mm] of [[1, 15], [1, 20], [1, 30], [2, 0]]) assert.equal(tipAt(m, hh, mm, 'Battery'), 'no data', `battery ${hh}:${mm}`);
  assert.equal(tipAt(m, 1, 4, 'Battery'), '3.00 kW');
  assert.equal(tipAt(m, 1, 20, 'Grid'), '100 W', 'the series drawn from hourly statistics keeps its nearest-hour reading');
  assert.equal(m.notes.length, 2);
  assert.match(m.notes[0], /^The recorder no longer holds this day in full, so hourly averages are shown\.$/);
  assert.match(m.notes[1], /^Nothing was recorded from 01:05 to 03:30 /);
  assert.equal(m.sourceText, 'Hourly averages.');
});

test('H-04: the tooltip rule is decided per series: a series named in statsKeys keeps its nearest reading, every other series reads no data in a break and inside a silence', () => {
  const pts = [{ t: T0, v: 100 }, { t: T0 + 10 * MIN, v: 110 }, { t: T0 + 50 * MIN, v: 200 }, { t: T0 + 60 * MIN, v: 210 }];
  const hourlyPts = [{ t: T0 + 30 * MIN, v: 300 }, { t: T0 + 90 * MIN, v: 310 }];
  const model = (extra) => ({ mode: 'power', series: { house: pts, grid: hourlyPts }, hidden: new Set(), tz: TZ, period: day('day', 0), ...extra });
  const rows = (m, t) => Object.fromEntries(card.tooltipFor(m, t).rows.map((r) => [r.name, r.value]));
  assert.deepEqual(rows(model({ fromStats: 1, statsKeys: ['grid'] }), T0 + 12 * MIN), { House: 'no data', Grid: '300 W' });
  assert.deepEqual(rows(model({ fromStats: 1, statsKeys: ['house'] }), T0 + 12 * MIN), { House: '110 W', Grid: '300 W' }, 'the other way round: house from statistics, grid keeps the break rule');
  assert.deepEqual(rows(model({ fromStats: 0, statsKeys: [] }), T0 + 50 * MIN), { House: '200 W', Grid: 'no data' }, 'no series from statistics: the rule applies to all (a point under the pointer still reads)');
  assert.equal(rows(model({ fromStats: 1 }), T0 + 12 * MIN).House, '110 W', 'a model that does not say which series (an older caller) keeps the earlier all-or-nothing reading');
  // inside a silence of the model: no data for a series drawn from the recorder, even with a point close by; not for one from statistics
  const sil = model({ fromStats: 1, statsKeys: ['grid'], silences: [{ from: T0 + 10 * MIN, to: T0 + 50 * MIN }] });
  assert.deepEqual(rows(sil, T0 + 12 * MIN), { House: 'no data', Grid: '300 W' });
  assert.deepEqual(rows(sil, T0 + 10 * MIN), { House: '110 W', Grid: '300 W' }, 'the last recorded moment itself still reads');
  assert.deepEqual(rows(sil, T0 + 50 * MIN), { House: '200 W', Grid: '300 W' }, 'and so does the first row after it');
  assert.deepEqual(rows(model({ fromStats: 0, statsKeys: [], silences: [{ from: T0 + 10 * MIN, to: T0 + 50 * MIN }] }), T0 + 49 * MIN), { House: 'no data', Grid: 'no data' });
});

test('H-03 and H-04: the README says the same: the pause of 15 minutes or more breaks the line, nothing is held again without a row, the rule is per series', async () => {
  const { readFileSync } = await import('node:fs');
  const { cardDir } = await import('./helpers.mjs');
  const readme = readFileSync(`${cardDir}/README.md`, 'utf8').replace(/\r\n/g, '\n').replace(/\n/g, ' ');
  assert.match(readme, /never drawn as a straight line across it/i, 'also when the pause is shorter than the 20 minute gap');
  assert.match(readme, /not held again after the pause until that series has a row of its own/i);
  assert.match(readme, /decided for each series/i);
  assert.match(readme, /hourly statistics/i);
});
