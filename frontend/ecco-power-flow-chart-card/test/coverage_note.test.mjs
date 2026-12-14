// Honest coverage of the long periods (statistics lane, 14 Dec 2026): when the statistics start inside a period the card says when.
import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, ENERGY, NOW, TZ, day, stats } from './helpers.mjs';

const buckets = (p, from) => stats(p.edges.slice(from, p.edges.length - 1), (t) => t + 86400000, 'change', () => 4);

test('a year whose statistics start in September says so and counts only what exists', () => {
  const p = day('year', 0);
  const rows = stats(p.edges.slice(8, 12), (t) => t + 2678400000, 'change', () => 100);       // September to December
  const m = card.buildModel(CFG, p, { change: { [ENERGY.solar]: rows } }, { nowMs: NOW, tz: TZ });
  assert.equal(m.notes.length, 1);
  assert.match(m.notes[0], /^Statistics for these counters start on .*Sep.* 2026\./);
  assert.match(m.notes[0], /only the later part of 2026/);
  assert.equal(m.totals.solar, 400);
});

test('a full year, a full week and a period that starts on its first or second bucket give no note', () => {
  const y = day('year', 0);
  assert.deepEqual(card.buildModel(CFG, y, { change: { [ENERGY.solar]: stats(y.edges.slice(0, 12), (t) => t + 2678400000, 'change', () => 1) } }, { nowMs: NOW, tz: TZ }).notes, []);
  const w = day('week', -1);
  assert.deepEqual(card.buildModel(CFG, w, { change: { [ENERGY.solar]: buckets(w, 0) } }, { nowMs: NOW, tz: TZ }).notes, []);
  assert.deepEqual(card.buildModel(CFG, w, { change: { [ENERGY.solar]: buckets(w, 1) } }, { nowMs: NOW, tz: TZ }).notes, []);
});

test('a week whose statistics start on the fourth day says so', () => {
  const w = day('week', -1);
  const m = card.buildModel(CFG, w, { change: { [ENERGY.solar]: buckets(w, 3) } }, { nowMs: NOW, tz: TZ });
  assert.equal(m.notes.length, 1);
});
