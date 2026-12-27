import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, IDS, ENERGY, TODAY, NOW, TZ, day, hist, stats } from './helpers.mjs';

test('config validation', () => {
  assert.equal(card.validateConfig(CFG).ok, true);
  assert.equal(card.validateConfig({ entities: { solar: IDS.solar } }).ok, true);
  assert.equal(card.validateConfig(null).ok, false);
  assert.equal(card.validateConfig({}).ok, false);
  assert.match(card.validateConfig({ entities: {} }).errors.join(' '), /at least one/);
  assert.equal(card.validateConfig({ entities: { bogus: 'sensor.x' } }).ok, false);
  assert.equal(card.validateConfig({ entities: { solar: 'nope' } }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, energy: { solar: 'x' } }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, energy: { nonsense: 'sensor.a' } }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, today: [] }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, default_period: 'decade' }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, default_period: 'lastyear' }).ok, true);
  assert.equal(card.validateConfig({ ...CFG, grid_import_positive: 'yes' }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, refresh_s: 5 }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, refresh_s: 600 }).ok, true);
});

test('periods: today and yesterday in London winter', () => {
  const t = day('day', 0);
  assert.equal(t.startMs, Date.UTC(2026, 11, 12, 0, 0));
  assert.equal(t.endMs, Date.UTC(2026, 11, 13, 0, 0));
  assert.match(t.label, /Sat.*12.*Dec.*2026/);
  const y = day('day', -1);
  assert.equal(y.startMs, Date.UTC(2026, 11, 11, 0, 0));
  assert.equal(y.endMs, t.startMs);
});

test('periods: a 25 hour and a 23 hour day (clock changes) and the local midnight of summer time', () => {
  const dstEnd = card.periodBounds('day', 0, Date.UTC(2026, 9, 25, 12, 0), TZ); // 25 Oct 2026: clocks go back
  assert.equal((dstEnd.endMs - dstEnd.startMs) / 3600000, 25);
  const dstStart = card.periodBounds('day', 0, Date.UTC(2026, 2, 29, 12, 0), TZ); // 29 Mar 2026: clocks go forward
  assert.equal((dstStart.endMs - dstStart.startMs) / 3600000, 23);
  const summer = card.periodBounds('day', 0, Date.UTC(2026, 6, 10, 12, 0), TZ);
  assert.equal(summer.startMs, Date.UTC(2026, 6, 9, 23, 0), 'local midnight in BST is 23:00 UTC the day before');
  const ticks = card.xTicks(dstEnd, TZ);
  assert.equal(ticks.length, 9, '25 hours: ticks every 3 hours from the start');
  assert.equal(ticks[0].label, '00:00');
  assert.equal(ticks[8].label, '23:00', 'the label is the local hour of the instant');
});

test('periods: week starts on Monday, month and year edges', () => {
  const w = day('week', 0);
  assert.equal(w.startMs, Date.UTC(2026, 11, 7), '7 Dec 2026 is a Monday');
  assert.equal(w.endMs, Date.UTC(2026, 11, 14));
  assert.equal(w.edges.length, 8);
  assert.match(w.label, /7.*Dec.*to.*13.*Dec/);
  const lw = day('week', -1);
  assert.equal(lw.startMs, Date.UTC(2026, 11, 0), '30 Nov');
  const m = day('month', 0);
  assert.equal(m.startMs, Date.UTC(2026, 11, 1));
  assert.equal(m.edges.length, 32);
  assert.match(m.label, /December 2026/);
  const feb = card.periodBounds('month', 0, Date.UTC(2028, 1, 10), TZ);
  assert.equal(feb.edges.length, 30, 'February 2028 has 29 days');
  const prevYearMonth = card.periodBounds('month', -2, Date.UTC(2026, 0, 15), TZ);
  assert.match(prevYearMonth.label, /November 2025/);
  const y = day('year', 0);
  assert.equal(y.startMs, Date.UTC(2026, 0, 1));
  assert.equal(y.edges.length, 13);
  assert.equal(y.label, '2026');
  assert.equal(day('year', -1).label, '2025');
  assert.throws(() => card.periodBounds('decade', 0, NOW, TZ));
});

test('navigation: presets, previous, next, never beyond the present', () => {
  assert.equal(card.presetFor({ kind: 'day', offset: 0 }), 'today');
  assert.equal(card.presetFor({ kind: 'day', offset: -1 }), 'yesterday');
  assert.equal(card.presetFor({ kind: 'week', offset: 0 }), 'week');
  assert.equal(card.presetFor({ kind: 'month', offset: 0 }), 'month');
  assert.equal(card.presetFor({ kind: 'year', offset: 0 }), 'year');
  assert.equal(card.presetFor({ kind: 'year', offset: -1 }), 'lastyear');
  assert.equal(card.presetFor({ kind: 'day', offset: -5 }), null);
  assert.deepEqual(card.stepPeriod({ kind: 'day', offset: 0 }, -1), { kind: 'day', offset: -1 });
  assert.deepEqual(card.stepPeriod({ kind: 'day', offset: -1 }, +1), { kind: 'day', offset: 0 });
  assert.deepEqual(card.stepPeriod({ kind: 'day', offset: 0 }, +1), { kind: 'day', offset: 0 });
  assert.equal(card.canGoNext({ kind: 'week', offset: 0 }), false);
  assert.equal(card.canGoNext({ kind: 'week', offset: -3 }), true);
  assert.deepEqual(card.periodFromPreset('lastyear'), { kind: 'year', offset: -1 });
  assert.deepEqual(card.periodFromPreset('nonsense'), { kind: 'day', offset: 0 });
  assert.equal(card.PRESETS.map((p) => p.label).join('|'), 'Today|Yesterday|This week|This month|This year|Last year');
});

test('toMs accepts seconds, milliseconds and ISO strings and rejects junk', () => {
  assert.equal(card.toMs(1_800_000_000), 1_800_000_000_000);
  assert.equal(card.toMs(1_800_000_000_000), 1_800_000_000_000);
  assert.equal(card.toMs(1_800_000_000.5), 1_800_000_000_500);
  assert.equal(card.toMs('2026-12-12T00:00:00Z'), Date.UTC(2026, 11, 12));
  assert.equal(card.toMs('nope'), null);
  assert.equal(card.toMs(null), null);
  assert.equal(card.toMs(NaN), null);
});

test('parseHistory: compressed and full rows, unknown and unavailable become gaps, junk is dropped, order is restored', () => {
  const rows = [
    { s: '5', lu: 1_800_000_100 }, { s: 'unavailable', lu: 1_800_000_200 }, { s: '7.5', lu: 1_800_000_050 },
    { state: '9', last_updated: '2027-01-15T08:00:00Z' }, null, 'x', { s: '1' }, { s: 'unknown', lc: 1_800_000_300 },
  ];
  const p = card.parseHistory(rows);
  assert.deepEqual(p.map((x) => x.v), [9, 7.5, 5, null, null]);
  assert.ok(p.every((x, i) => i === 0 || p[i - 1].t <= x.t));
  assert.deepEqual(card.parseHistory(undefined), []);
});

test('parseStatistics: ms starts, change and mean, null where the field is missing', () => {
  const p = card.parseStatistics([{ start: Date.UTC(2026, 11, 2), end: Date.UTC(2026, 11, 3), change: 4.5 }, { start: Date.UTC(2026, 11, 1), change: null }, { start: 'bad' }], 'change');
  assert.deepEqual(p.map((x) => x.v), [null, 4.5]);
  assert.equal(p[1].e, Date.UTC(2026, 11, 3));
  assert.equal(card.sumChange(p), 4.5);
  assert.equal(card.sumChange([{ v: null }]), null);
});

test('bucketize keeps short series, reduces long ones, and a column of only gaps stays a gap', () => {
  const short = [{ t: 1, v: 1 }, { t: 2, v: 2 }];
  assert.deepEqual(card.bucketize(short, 0, 10, 480), short);
  const long = Array.from({ length: 5000 }, (_, i) => ({ t: i * 1000, v: i % 10 }));
  const b = card.bucketize(long, 0, 5_000_000, 100);
  assert.ok(b.length <= 100 && b.length >= 95);
  assert.ok(b.every((p) => p.v >= 0 && p.v <= 9));
  const gappy = Array.from({ length: 200 }, (_, i) => ({ t: i * 1000, v: i >= 100 && i < 150 ? null : 5 }));
  const g = card.bucketize(gappy, 0, 200_000, 20);
  assert.ok(g.some((p) => p.v === null), 'the gap survives');
});

test('runs split on nulls and on long gaps', () => {
  const pts = [{ t: 0, v: 1 }, { t: 60000, v: 2 }, { t: 120000, v: null }, { t: 180000, v: 3 }, { t: 180000 + 21 * 60000, v: 4 }];
  const r = card.runs(pts);
  assert.deepEqual(r.map((x) => x.length), [2, 1, 1]);
});

test('nearestAt finds the closest point, honours the limit and handles an empty series', () => {
  const pts = [{ t: 0, v: 1 }, { t: 100, v: 2 }, { t: 1000, v: 3 }];
  assert.equal(card.nearestAt(pts, 90).v, 2);
  assert.equal(card.nearestAt(pts, 900).v, 3);
  assert.equal(card.nearestAt(pts, 400, 100), null);
  assert.equal(card.nearestAt([], 5), null);
  assert.equal(card.nearestAt(pts, -50).v, 1);
});

test('self-sufficiency, formats and domains', () => {
  assert.equal(card.selfSufficiency({ house: 10, import: 2.5 }), 75);
  assert.equal(card.selfSufficiency({ house: 10, import: 12 }), 0);
  assert.equal(card.selfSufficiency({ house: 0, import: 0 }), null);
  assert.equal(card.selfSufficiency({ house: 10 }), null);
  assert.equal(card.fmtPower(850), '850 W');
  assert.equal(card.fmtPower(-3420), '-3.4 kW');
  assert.equal(card.fmtPower(null), 'no data');
  assert.equal(card.fmtEnergy(4.567), '4.6 kWh');
  assert.equal(card.fmtEnergy(45.67), '45.7 kWh');
  assert.equal(card.fmtEnergy(1234.5), '1234.5 kWh');
  assert.equal(card.fmtEnergy(-0.04), '0.0 kWh');
  const d = card.niceDomain(-120, 3300, 5, { lo: -500, hi: 500 });
  assert.ok(d.lo <= -500 && d.hi >= 3300);
  assert.ok(d.ticks.length >= 4 && d.ticks.length <= 12);
  assert.deepEqual(card.niceDomain(0, 0, 5).ticks.length >= 2, true);
});

test('the query plan: day views read history, hourly means and day changes; long views read statistics only', () => {
  const day0 = card.queryPlan(CFG, day('day', 0));
  assert.equal(day0.mode, 'power');
  assert.deepEqual(day0.messages.map((m) => m.name), ['history', 'hourly', 'dayChange']);
  assert.equal(day0.messages[0].msg.type, 'history/history_during_period');
  assert.equal(day0.messages[0].msg.minimal_response, true);
  assert.deepEqual(day0.messages[0].msg.entity_ids, Object.values(IDS));
  assert.equal(day0.messages[1].msg.period, 'hour');
  assert.deepEqual(day0.messages[1].msg.types, ['mean']);
  assert.equal(day0.messages[2].msg.period, 'hour', 'L4-C2: the day changes are read per hour so the Self-powered split can be made per hour');
  assert.deepEqual(day0.messages[2].msg.types, ['change']);
  const week = card.queryPlan(CFG, day('week', 0));
  assert.equal(week.mode, 'energy');
  assert.deepEqual(week.messages.map((m) => m.name), ['change', 'socMean']);
  assert.equal(week.messages[0].msg.period, 'day');
  assert.deepEqual(week.messages[0].msg.statistic_ids, Object.values(ENERGY));
  const year0 = card.queryPlan(CFG, day('year', 0));
  assert.equal(year0.messages[0].msg.period, 'month');
  assert.deepEqual(year0.messages.map((m) => m.name), ['change', 'splitDay', 'socMean'], 'a year also reads the daily change of the four counters of the split');
  assert.equal(year0.messages[1].msg.period, 'day');
  assert.deepEqual(year0.messages[1].msg.statistic_ids, [ENERGY.solar, ENERGY.house, ENERGY.import, ENERGY.charge]);
  assert.deepEqual(card.queryPlan(CFG, day('month', 0)).messages.map((m) => m.name), ['change', 'socMean'], 'a month already reads days: no extra message');
  assert.equal(card.queryPlan(CFG, day('month', -1)).messages[0].msg.period, 'day');
  for (const p of [day('day', 0), day('week', 0), day('month', 0), day('year', -1)]) {
    for (const m of card.queryPlan(CFG, p).messages) {
      assert.ok(['history/history_during_period', 'recorder/statistics_during_period'].includes(m.msg.type), m.msg.type);
      assert.match(m.msg.start_time, /^\d{4}-\d\d-\d\dT.*Z$/);
    }
  }
  const noEnergy = card.queryPlan({ entities: IDS }, day('week', 0));
  assert.deepEqual(noEnergy.messages.map((m) => m.name), ['socMean']);
});

test('buildModel (day): history drawn, sign conventions, today totals from the running counters', () => {
  const p = day('day', 0);
  const results = { history: {
    [IDS.solar]: hist(p.startMs + 8 * 3600000, NOW, 10, (i) => 100 + i * 20),
    [IDS.house]: hist(p.startMs, NOW, 5, () => 600),
    [IDS.battery]: hist(p.startMs, NOW, 30, () => 250),
    [IDS.grid]: hist(p.startMs, NOW, 30, () => -100),
    [IDS.soc]: hist(p.startMs, NOW, 30, (i) => 40 + i / 4),
  } };
  const states = { [TODAY.solar]: { state: '6.4' }, [TODAY.house]: { state: '9.1' }, [TODAY.import]: { state: '2.3' } };
  const m = card.buildModel(CFG, p, results, { nowMs: NOW, tz: TZ, states });
  assert.equal(m.mode, 'power');
  assert.equal(m.hasData, true);
  assert.deepEqual(Object.keys(m.series).sort(), ['battery', 'grid', 'house', 'soc', 'solar']);
  assert.equal(m.series.solar[0].t, p.startMs + 8 * 3600000, 'a series is drawn only where it has data: no invented start');
  assert.ok(m.series.house[0].t === p.startMs);
  assert.deepEqual(m.totals, { solar: 6.4, house: 9.1, import: 2.3 });
  assert.equal(m.sourceText, 'Recorder history.');
  assert.deepEqual(m.notes, []);
  const flipped = card.buildModel({ ...CFG, battery_charge_positive: false, grid_import_positive: false }, p, results, { nowMs: NOW, tz: TZ, states });
  assert.equal(flipped.series.battery[0].v, -250);
  assert.equal(flipped.series.grid[0].v, 100);
  assert.equal(flipped.series.soc[0].v, 40, 'SOC is never sign-flipped');
});

test('buildModel (day): a day the recorder no longer holds falls back to hourly means and says so', () => {
  const p = day('day', -20);
  const starts = Array.from({ length: 24 }, (_, i) => p.startMs + i * 3600000);
  const results = { history: { [IDS.solar]: [], [IDS.house]: [] }, hourly: {
    [IDS.solar]: stats(starts, (t) => t + 3600000, 'mean', (i) => i * 100),
    [IDS.house]: stats(starts, (t) => t + 3600000, 'mean', () => 500),
  }, dayChange: { [ENERGY.solar]: [{ start: p.startMs, end: p.endMs, change: 11.2 }] } };
  const m = card.buildModel({ entities: { solar: IDS.solar, house: IDS.house }, energy: { solar: ENERGY.solar } }, p, results, { nowMs: NOW, tz: TZ });
  assert.equal(m.hasData, true);
  assert.equal(m.series.solar.length, 24);
  assert.equal(m.series.solar[0].t, p.startMs + 30 * 60000, 'plotted at the middle of the hour');
  assert.match(m.notes[0], /recorder no longer holds this day/);
  assert.equal(m.sourceText, 'Hourly averages.');
  assert.deepEqual(m.totals, { solar: 11.2 }, 'a past day takes its totals from the one-day statistics change');
});

test('buildModel (day): nothing at all gives an empty model with an honest sentence', () => {
  const m = card.buildModel(CFG, day('day', -30), { history: {}, hourly: {} }, { nowMs: NOW, tz: TZ });
  assert.equal(m.hasData, false);
  assert.match(m.emptyText, /No history for/);
});

test('buildModel (long): energy per bucket, battery and grid nets, SOC mean, totals and self-sufficiency', () => {
  const p = day('week', 0);
  const starts = p.edges.slice(0, 7);
  const mk = (f) => stats(starts, (t) => t + 86400000, 'change', f);
  const results = { change: {
    [ENERGY.solar]: mk((i) => 2 + i), [ENERGY.house]: mk(() => 10), [ENERGY.import]: mk(() => 4), [ENERGY.export]: mk((i) => i % 2),
    [ENERGY.charge]: mk(() => 3), [ENERGY.discharge]: mk(() => 1),
  }, socMean: { [IDS.soc]: stats(starts, (t) => t + 86400000, 'mean', (i) => 50 + i) } };
  const m = card.buildModel(CFG, p, results, { nowMs: NOW, tz: TZ });
  assert.equal(m.mode, 'energy');
  assert.equal(m.series.solar.length, 7);
  assert.equal(m.series.solar[0].t, starts[0] + 43200000, 'plotted at the middle of the day');
  assert.equal(m.series.battery[0].v, 2, 'charge minus discharge');
  assert.equal(m.series.grid[1].v, 4 - 1, 'import minus export');
  assert.equal(m.series.soc[6].v, 56);
  assert.equal(m.totals.house, 70);
  assert.equal(m.totals.import, 28);
  assert.equal(card.selfSufficiency(m.totals), 60);
  assert.match(m.sourceText, /Long-term statistics/);
});

test('buildModel (long): no counters configured says so; a counter with no statistics is dropped, not zero', () => {
  const p = day('month', 0);
  const none = card.buildModel({ entities: IDS }, p, {}, { nowMs: NOW, tz: TZ });
  assert.equal(none.hasData, false);
  assert.match(none.notes[0], /No energy counters/);
  const partial = card.buildModel(CFG, p, { change: { [ENERGY.solar]: [{ start: p.edges[0], end: p.edges[1], change: null }] } }, { nowMs: NOW, tz: TZ });
  assert.equal(partial.hasData, false);
});

test('the period cache: LRU, past periods never expire, the current one refreshes', () => {
  const c = new card.PeriodCache(2);
  const a = { kind: 'day', offset: 0 }; const b = { kind: 'day', offset: -1 }; const d = { kind: 'week', offset: 0 };
  c.set(a, { fetchedMs: 1000 }); c.set(b, { fetchedMs: 1000 }); c.set(d, { fetchedMs: 1000 });
  assert.equal(c.get(a), undefined, 'oldest evicted');
  assert.equal(c.fresh(b, 1000 + 99 * 3600000, 300), true);
  assert.equal(c.fresh(d, 1000 + 100 * 1000, 300), true);
  assert.equal(c.fresh(d, 1000 + 301 * 1000, 300), false);
  assert.equal(c.fresh({ kind: 'month', offset: 0 }, 5, 300), false);
});

test('loadPeriod runs the plan in order, keeps what worked and reports what failed', async () => {
  const seen = [];
  const callWS = async (m) => { seen.push(m.type); if (m.type.startsWith('recorder') && m.period === 'hour' && m.types[0] === 'mean') throw new Error('boom \u2014 bad'); return { ok: m.type }; };
  const got = await card.loadPeriod(callWS, CFG, day('day', 0), NOW);
  assert.deepEqual(seen, ['history/history_during_period', 'recorder/statistics_during_period', 'recorder/statistics_during_period']);
  assert.deepEqual(Object.keys(got.results).sort(), ['dayChange', 'history']);   // the hourly means failed
  assert.deepEqual(got.errors, ['boom bad']);
  assert.equal(got.fetchedMs, NOW);
});

test('buildChart: domain floor of 500 W each way, SOC axis only when drawn, hidden series removed, gaps split paths', () => {
  const p = day('day', 0);
  const mk = (arr) => arr;
  const base = { mode: 'power', period: p, tz: TZ, hidden: new Set(), nowMs: NOW,
    series: { solar: mk([{ t: p.startMs, v: 0 }, { t: p.startMs + 3600000, v: 120 }]), soc: mk([{ t: p.startMs, v: 50 }, { t: p.startMs + 3600000, v: 55 }]) } };
  let g = card.buildChart(base, 640, 300);
  assert.ok(g.domain.lo <= -500 && g.domain.hi >= 500);
  assert.equal(g.ticksS.length, 5);
  assert.equal(g.paths.length, 2);
  g = card.buildChart({ ...base, hidden: new Set(['soc']) }, 640, 300);
  assert.equal(g.ticksS.length, 0);
  assert.equal(g.paths.length, 1);
  const gap = card.buildChart({ ...base, series: { house: [{ t: p.startMs, v: 1 }, { t: p.startMs + 600000, v: 2 }, { t: p.startMs + 5 * 3600000, v: 3 }] }, hidden: new Set() }, 640, 300);
  assert.equal((gap.paths[0].line.match(/M/g) || []).length, 2, 'a four hour hole is a gap, not a line');
  for (const s of g.paths) for (const n of s.line.match(/-?\d+(\.\d+)?/g).map(Number)) assert.ok(Number.isFinite(n));
  assert.ok(g.x(p.startMs) === g.plot.l && Math.abs(g.x(p.endMs) - g.plot.r) < 1e-9);
  assert.ok(g.yP(0) < g.plot.b && g.yP(0) > g.plot.t);
});

test('buildChart: energy mode has markers, a zero floor and week ticks', () => {
  const p = day('week', 0);
  const series = { solar: p.edges.slice(0, 7).map((t, i) => ({ t: t + 43200000, v: 2 + i })), battery: p.edges.slice(0, 7).map((t) => ({ t: t + 43200000, v: -1.5 })) };
  const g = card.buildChart({ mode: 'energy', period: p, tz: TZ, hidden: new Set(), series }, 640, 300);
  assert.equal(g.paths[0].dots.length, 7);
  assert.ok(g.domain.lo <= -1.5);
  assert.deepEqual(g.ticksX.map((t) => t.label), ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']);
});

test('tooltip content and placement', () => {
  const p = day('day', 0);
  const model = { mode: 'power', period: p, tz: TZ, hidden: new Set(['soc']), series: {
    solar: [{ t: p.startMs + 12 * 3600000, v: 3420 }], soc: [{ t: p.startMs + 12 * 3600000, v: 80 }], house: [{ t: p.startMs + 6 * 3600000, v: 500 }] } };
  const tip = card.tooltipFor(model, p.startMs + 12 * 3600000 + 60000);
  assert.equal(tip.title, '12:01');
  assert.deepEqual(tip.rows.map((r) => `${r.name}=${r.value}`), ['Solar=3.4 kW', 'House=no data']);
  assert.match(card.renderTip({ title: '<x>', rows: [{ color: '#fff', name: 'A', value: '1 W' }] }), /&lt;x&gt;/);
  const box = { w: 400, h: 300 };
  assert.deepEqual(card.placeTip(box, { w: 150, h: 100 }, { x: 50, y: 150 }), { x: 64, y: 100 });
  const right = card.placeTip(box, { w: 150, h: 100 }, { x: 380, y: 10 });
  assert.ok(right.x + 150 <= 396 && right.x < 380 - 14 + 1, 'flips to the left of the pointer and stays inside');
  assert.ok(right.y >= 4);
  const wm = { mode: 'energy', period: day('week', 0), tz: TZ, hidden: new Set(), unit: 'kWh', series: { solar: [{ t: day('week', 0).edges[2] + 43200000, v: 4.5 }] } };
  const wt = card.tooltipFor(wm, day('week', 0).edges[2] + 100);
  assert.match(wt.title, /Wed/);
  assert.equal(wt.rows[0].value, '4.5 kWh');
});

test('long views: the period still in progress is a hollow dot and "(so far)" in the tooltip; finished periods are solid', () => {
  const p = day('week', 0);                                    // Mon 7 to Sun 13 Dec 2026, NOW is Saturday 12 Dec 15:00
  const starts = p.edges.slice(0, 7);
  const mk = (f) => stats(starts, (t) => t + 86400000, 'change', f);
  const results = { change: { [ENERGY.solar]: mk((i) => 2 + i), [ENERGY.house]: mk(() => 10) } };
  const m = card.buildModel({ entities: IDS, energy: { solar: ENERGY.solar, house: ENERGY.house } }, p, results, { nowMs: NOW, tz: TZ });
  assert.equal(m.series.solar[5].e, starts[5] + 86400000, 'the bucket end travels with the point');
  const g = card.buildChart(m, 640, 300);
  const live = g.paths[0].dots.map((d) => d.live);
  assert.deepEqual(live, [false, false, false, false, false, true, false], 'only Saturday, the bucket that holds now, is in progress (Sunday is still to come)');
});

test('long views: the tooltip says "(so far)" only for the bucket that holds now, and the SVG draws that one dot hollow', () => {
  const p = day('week', 0);
  const starts = p.edges.slice(0, 7);
  const results = { change: { [ENERGY.solar]: stats(starts, (t) => t + 86400000, 'change', (i) => 2 + i) } };
  const m = card.buildModel({ entities: IDS, energy: { solar: ENERGY.solar } }, p, results, { nowMs: NOW, tz: TZ });
  assert.match(card.tooltipFor(m, starts[5] + 3600000).title, /\(so far\)$/);
  assert.doesNotMatch(card.tooltipFor(m, starts[4] + 3600000).title, /so far/);
  const svg = card.renderSvg(m, 640, 300);
  assert.equal((svg.match(/class="live"/g) || []).length, 1);
  assert.match(svg, /<circle class="live"[^>]*fill="none"/);
});

test('UI-03: with a discharge-positive battery sensor flipped, the same physical state is drawn the same way in the day view and the long views', () => {
  // The dongle's battery sensor (and its alias) report DISCHARGE as positive. Production flips it (battery_charge_positive: false), so that
  // "above zero" means charging in Today and in This week alike. d61ffb4 did not flip it: 2000 W discharging was +2000 in Today while a net-charging
  // week was +8 in This week.
  const cfg = { ...CFG, battery_charge_positive: false };
  const dayP = day('day', 0);
  const discharging = { history: { [IDS.battery]: hist(dayP.startMs, NOW, 30, () => 2000), [IDS.grid]: hist(dayP.startMs, NOW, 30, () => 500) } };
  const dayM = card.buildModel(cfg, dayP, discharging, { nowMs: NOW, tz: TZ });
  assert.equal(dayM.series.battery[0].v, -2000, 'discharging 2000 W is below zero in the day view');
  assert.equal(dayM.series.grid[0].v, 500, 'importing 500 W is above zero in the day view');
  const dayCharging = card.buildModel(cfg, dayP, { history: { [IDS.battery]: hist(dayP.startMs, NOW, 30, () => -3000) } }, { nowMs: NOW, tz: TZ });
  assert.equal(dayCharging.series.battery[0].v, 3000, 'charging 3000 W (the raw sensor reads -3000) is above zero');
  const wp = day('week', 0);
  const starts = wp.edges.slice(0, 7);
  const mk = (f) => stats(starts, (t) => t + 86400000, 'change', f);
  const week = (charge, discharge) => card.buildModel(cfg, wp, { change: { [ENERGY.charge]: mk(() => charge), [ENERGY.discharge]: mk(() => discharge) } }, { nowMs: NOW, tz: TZ });
  assert.equal(week(10, 2).series.battery[0].v, 8, 'a net-charging day is above zero in the long views');
  assert.equal(week(1, 5).series.battery[0].v, -4, 'a net-discharging day is below zero in the long views');
  // the two modes agree on the direction of every physical state
  for (const [what, raw, charge, discharge] of [['charging', -3000, 10, 2], ['discharging', 2000, 1, 5]]) {
    const d = card.buildModel(cfg, dayP, { history: { [IDS.battery]: hist(dayP.startMs, NOW, 30, () => raw) } }, { nowMs: NOW, tz: TZ }).series.battery[0].v;
    const w = week(charge, discharge).series.battery[0].v;
    assert.equal(Math.sign(d), Math.sign(w), `${what}: day and week have the same sign`);
  }
  // without the flip the two modes disagree (this is why the dashboards must set it)
  const raw = card.buildModel(CFG, dayP, discharging, { nowMs: NOW, tz: TZ });
  assert.equal(raw.series.battery[0].v, 2000);
});
