// Bucketed statistics queries and the buckets the card accepts (statistics lane, 14 Dec 2026).
// Home Assistant (2026.12.2, measured in an isolated instance) aligns the END of a day, month or year bucket query up to the end of the bucket that contains it:
// an end at the next local midnight also returns the next day. Without the guard "Yesterday" summed yesterday AND today so far, and a previous week, month or
// Last year included the first bucket after it, drawn beyond the right edge of the plot.
import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, ENERGY, IDS, NOW, TZ, day, stats } from './helpers.mjs';

test('bucketed statistics queries end one millisecond inside the period; hourly and history queries are unchanged', () => {
  for (const [kind, off] of [['day', 0], ['day', -1], ['week', 0], ['week', -1], ['month', 0], ['month', -1], ['year', 0], ['year', -1]]) {
    const p = day(kind, off);
    for (const m of card.queryPlan(CFG, p).messages) {
      if (m.name === 'history' || m.name === 'hourly') {
        assert.equal(m.msg.end_time, new Date(p.endMs).toISOString(), `${kind} ${off} ${m.name}`);
      } else {
        assert.equal(m.msg.end_time, new Date(p.endMs - 1).toISOString(), `${kind} ${off} ${m.name}`);
        assert.ok(['hour', 'day', 'month'].includes(m.msg.period));
      }
    }
  }
});

test('Yesterday: totals are yesterday only, even if the day after is in the rows', () => {
  const p = day('day', -1);
  const ids = ENERGY;
  const rows = stats([p.startMs, p.endMs], (t) => t + 86400000, 'change', (i) => (i === 0 ? 10 : 7));
  const m = card.buildModel(CFG, p, { dayChange: { [ids.solar]: rows, [ids.house]: rows }, history: {}, hourly: {} }, { nowMs: NOW, tz: TZ, states: {} });
  assert.equal(m.totals.solar, 10);
  assert.equal(m.totals.house, 10);
});

test('a previous week: a bucket after the period is neither drawn nor summed', () => {
  const p = day('week', -1);
  const starts = [...p.edges.slice(0, 7), p.edges[7]];                 // seven days and the Monday after
  const rows = stats(starts, (t) => t + 86400000, 'change', (i) => (i === 7 ? 100 : 1));
  const m = card.buildModel(CFG, p, { change: { [ENERGY.solar]: rows }, socMean: { [IDS.soc]: stats(starts, (t) => t + 86400000, 'mean', () => 50) } }, { nowMs: NOW, tz: TZ });
  assert.equal(m.series.solar.length, 7);
  assert.equal(m.totals.solar, 7);
  assert.equal(m.series.soc.length, 7);
});

test('Last year: January of this year is not part of last year', () => {
  const p = day('year', -1);
  const starts = [...p.edges.slice(0, 12), p.edges[12]];
  const rows = stats(starts, (t) => t + 2678400000, 'change', (i) => (i === 12 ? 500 : 10));
  const m = card.buildModel(CFG, p, { change: { [ENERGY.solar]: rows } }, { nowMs: NOW, tz: TZ });
  assert.equal(m.series.solar.length, 12);
  assert.equal(m.totals.solar, 120);
});
