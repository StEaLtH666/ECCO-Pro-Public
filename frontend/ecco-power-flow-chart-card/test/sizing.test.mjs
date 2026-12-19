// UI5 lane D (L4-C3 to L4-C6): one chart height rule, margins, axis labels, the pointer only over the plot, phone compaction.
import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, ENERGY, NOW, TZ, day, stats } from './helpers.mjs';

test('chartHeight: one rule by card width, never shorter for a wider card, capped on a landscape phone, overridable', () => {
  const at = (w, vh) => card.chartHeight(w, vh);
  assert.equal(at(360), 300);
  assert.equal(at(419), 300);
  assert.equal(at(420), 300, '0.62 x 420 = 260 is lifted to the 300 px floor');
  assert.equal(at(600), 372);
  assert.equal(at(699), 380);
  assert.equal(at(700), 380);
  assert.equal(at(1000), 400);
  assert.equal(at(1199), 440);
  assert.equal(at(1200), 440);
  assert.equal(at(1920), 520, 'a wide screen is capped at 520 px');
  let last = 0;
  for (let w = 280; w <= 2400; w += 7) { const h = at(w); assert.ok(h >= last, `${w}: ${h} < ${last}`); assert.ok(h >= 300 && h <= 520); last = h; }
  assert.equal(at(800, 390), 273, 'a landscape phone: 70 percent of a 390 px viewport');
  assert.equal(at(800, 200), 220, 'never under 220 px');
  assert.equal(at(800, 2000), 380, 'a tall viewport does not cap');
  assert.equal(card.chartHeight(800, 0, 450), 450, 'chart_height overrides');
  assert.equal(card.chartHeight(800, 390, 450), 450);
  assert.equal(card.chartHeight(800, 0, 100), 380, 'an out-of-range override is ignored');
  assert.equal(card.chartHeight(undefined), 380, 'no width: the 640 px default');
});

test('the card draws at the one rule: the drawing, the viewBox and the pointer height all come from chartHeight', () => {
  const p = day('day', 0);
  const m = card.buildModel(CFG, p, { history: { [CFG.entities.house]: [{ s: '500', lu: p.startMs / 1000 }] } }, { nowMs: NOW, tz: TZ });
  assert.match(card.renderCard(m, { width: 1200 }), /viewBox="0 0 1200 440"/);
  assert.match(card.renderCard(m, { width: 390 }), /viewBox="0 0 390 300"/);
  assert.match(card.renderCard(m, { width: 800, viewportH: 390 }), /viewBox="0 0 800 273"/);
  assert.match(card.renderCard(m, { width: 800, chartHeight: 500 }), /viewBox="0 0 800 500"/);
  assert.match(card.renderCard(m, { width: 800, height: 333 }), /viewBox="0 0 800 333"/, 'an explicit height still wins');
});

test('chart_height is a validated optional key, 200 to 800 px', () => {
  assert.equal(card.validateConfig({ ...CFG, chart_height: 420 }).ok, true);
  for (const bad of [199, 801, '400', NaN, null]) assert.equal(card.validateConfig({ ...CFG, chart_height: bad }).ok, false, String(bad));
  assert.match(card.validateConfig({ ...CFG, chart_height: 5 }).errors.join(' '), /chart_height must be between 200 and 800/);
});

test('margins: the right one is only kept when the Level axis is drawn, and both are narrower on a phone', () => {
  assert.deepEqual(card.chartMargins(640, true), { l: 46, r: 40, t: 24, b: 26 });
  assert.deepEqual(card.chartMargins(640, false), { l: 46, r: 12, t: 24, b: 26 });
  assert.deepEqual(card.chartMargins(390, true), { l: 40, r: 34, t: 24, b: 26 });
  assert.deepEqual(card.chartMargins(390, false), { l: 40, r: 12, t: 24, b: 26 });
  const p = day('day', 0);
  const base = { mode: 'power', period: p, tz: TZ, hidden: new Set(), nowMs: NOW, series: { solar: [{ t: p.startMs, v: 0 }, { t: p.startMs + 3600000, v: 120 }] } };
  assert.equal(card.buildChart(base, 640, 300).plot.r, 628, 'no Level series: the plot reaches 12 px from the edge');
  const withSoc = { ...base, series: { ...base.series, soc: [{ t: p.startMs, v: 50 }] } };
  assert.equal(card.buildChart(withSoc, 640, 300).plot.r, 600);
  assert.equal(card.buildChart({ ...withSoc, hidden: new Set(['soc']) }, 640, 300).plot.r, 628, 'hidden Level: the margin is given back');
});

test('month axis: every fifth day shows (1, 5, 10 ... 30), in 28, 30 and 31 day months; a narrow plot shows 1, 10, 20, 30', () => {
  const labels = (now, w) => card.xTicks(card.periodBounds('month', 0, now, TZ), TZ, w).filter((t) => t.label).map((t) => t.label);
  assert.deepEqual(labels(Date.UTC(2026, 11, 12), 560), ['1', '5', '10', '15', '20', '25', '30']);          // December: 31 days
  assert.deepEqual(labels(Date.UTC(2026, 10, 12), 560), ['1', '5', '10', '15', '20', '25', '30']);          // November: 30 days
  assert.deepEqual(labels(Date.UTC(2026, 1, 12), 560), ['1', '5', '10', '15', '20', '25']);                 // February 2026: 28 days
  assert.deepEqual(labels(Date.UTC(2028, 1, 12), 560), ['1', '5', '10', '15', '20', '25']);                 // February 2028: 29 days
  assert.deepEqual(labels(Date.UTC(2026, 11, 12), 316), ['1', '10', '20', '30']);
  assert.deepEqual(labels(Date.UTC(2026, 11, 12)), ['1', '5', '10', '15', '20', '25', '30'], 'no width given: the wide rule');
});

test('the drawn month axis shows all of them (the old thinning kept only days 1, 10 and 25)', () => {
  const p = day('month', 0);
  const starts = p.edges.slice(0, 31);
  const mk = (f) => stats(starts, (t) => t + 86400000, 'change', f);
  const m = card.buildModel(CFG, p, { change: { [ENERGY.solar]: mk(() => 3), [ENERGY.house]: mk(() => 9) } }, { nowMs: NOW, tz: TZ });
  const h = card.renderSvg(m, 700, 380);
  for (const d of ['1', '5', '10', '15', '20', '25', '30']) assert.match(h, new RegExp(`y="\\d+(\\.\\d+)?" text-anchor="middle">${d}</text>`), `day ${d}`);
});

test('day axis: every 3 hours on a wide plot, every 6 on a phone, also on a 25 hour and a 23 hour day', () => {
  const p = day('day', 0);
  assert.deepEqual(card.xTicks(p, TZ, 600).map((t) => t.label), ['00:00', '03:00', '06:00', '09:00', '12:00', '15:00', '18:00', '21:00']);
  assert.deepEqual(card.xTicks(p, TZ, 316).map((t) => t.label), ['00:00', '06:00', '12:00', '18:00']);
  const back = card.periodBounds('day', 0, Date.UTC(2026, 9, 25, 12, 0), TZ);   // 25 hours
  assert.deepEqual(card.xTicks(back, TZ, 316).map((t) => t.label), ['00:00', '05:00', '11:00', '17:00', '23:00'], 'every 6 hours of the 25: the label is the local hour of the instant');
  const fwd = card.periodBounds('day', 0, Date.UTC(2026, 2, 29, 12, 0), TZ);    // 23 hours
  assert.deepEqual(card.xTicks(fwd, TZ, 316).map((t) => t.label), ['00:00', '07:00', '13:00', '19:00'], 'the clocks went forward after 01:00: six hours later it is 07:00');
  assert.equal(card.xTicks(back, TZ).length, 9, 'no width given: the 3 hourly rule, unchanged');
});

test('year axis: three-letter months on a wide plot, one initial each on a phone', () => {
  const p = day('year', 0);
  assert.deepEqual(card.xTicks(p, TZ, 600).map((t) => t.label), ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sept', 'Oct', 'Nov', 'Dec']);
  assert.deepEqual(card.xTicks(p, TZ, 316).map((t) => t.label), ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']);
});

test('the unit sign is a 12 px class, not an inline 9 px style; on a phone the Level axis says % once, at its top', () => {
  const p = day('day', 0);
  const results = { history: { [CFG.entities.solar]: [{ s: '500', lu: p.startMs / 1000 }], [CFG.entities.soc]: [{ s: '55', lu: p.startMs / 1000 }] } };
  const m = card.buildModel(CFG, p, results, { nowMs: NOW, tz: TZ });
  const wide = card.renderSvg(m, 640, 380);
  assert.doesNotMatch(wide, /font-size:9px/);
  assert.match(wide, /<text class="unit" x="[\d.]+" y="[\d.]+" text-anchor="end">W<\/text>/);
  assert.match(wide, />50 %<\/text>/);
  const phone = card.renderSvg(m, 390, 300);
  assert.doesNotMatch(phone, />50 %<\/text>/);
  assert.match(phone, /class="soc-axis">50<\/text>/);
  assert.match(phone, /class="soc-axis unit">%<\/text>/);
  assert.doesNotMatch(phone, /NaN|Infinity|undefined/);
  assert.match(card.STYLE, /\.axis text\.unit\{font-size:12px\}/);
});

test('the Level of a long period is a daily (or monthly) average and says so; a day view keeps the plain name', () => {
  const soc = card.SERIES.find((s) => s.key === 'soc');
  assert.equal(card.seriesName(soc, { mode: 'energy', period: { kind: 'week' } }), 'Level (day average)');
  assert.equal(card.seriesName(soc, { mode: 'energy', period: { kind: 'year' } }), 'Level (month average)');
  assert.equal(card.seriesName(soc, { mode: 'power', period: { kind: 'day' } }), 'Level');
  assert.equal(card.seriesName(card.SERIES[0], { mode: 'energy', period: { kind: 'week' } }), 'Solar');
  const p = day('week', 0);
  const starts = p.edges.slice(0, 7);
  const m = card.buildModel(CFG, p, { socMean: { [CFG.entities.soc]: stats(starts, (t) => t + 86400000, 'mean', () => 50) } }, { nowMs: NOW, tz: TZ });
  assert.match(card.renderLegend(m), /Level \(day average\)/);
  assert.equal(card.tooltipFor(m, p.edges[2] + 100).rows[0].name, 'Level (day average)');
});

test('pointerTime: only a point over the plot reads a time (not the buttons above, the legend below or the margins)', () => {
  const p = day('day', 0);
  const g = card.buildChart({ mode: 'power', period: p, tz: TZ, hidden: new Set(), nowMs: NOW, series: { solar: [{ t: p.startMs, v: 1 }] } }, 640, 380);
  const mid = (g.plot.l + g.plot.r) / 2; const midY = (g.plot.t + g.plot.b) / 2;
  assert.equal(card.pointerTime(g, p, mid, midY), p.startMs + (p.endMs - p.startMs) / 2);
  assert.equal(card.pointerTime(g, p, g.plot.l, g.plot.t), p.startMs);
  assert.equal(card.pointerTime(g, p, mid, -30), null, 'above the chart (the period buttons)');
  assert.equal(card.pointerTime(g, p, mid, g.plot.t - 1), null);
  assert.equal(card.pointerTime(g, p, mid, g.plot.b + 1), null, 'the axis labels and below (the legend, the totals)');
  assert.equal(card.pointerTime(g, p, g.plot.l - 1, midY), null);
  assert.equal(card.pointerTime(g, p, g.plot.r + 1, midY), null);
  assert.equal(card.pointerTime(g, p, NaN, midY), null);
});

test('placeTip: on a touch screen the tip sits above the finger when there is room, and falls back to the side', () => {
  const box = { w: 400, h: 300 };
  const above = card.placeTip(box, { w: 150, h: 100 }, { x: 200, y: 220 }, 14, { above: true });
  assert.deepEqual(above, { x: 125, y: 92 });
  assert.ok(above.y + 100 < 220, 'it does not cover the finger');
  const edge = card.placeTip(box, { w: 150, h: 100 }, { x: 10, y: 220 }, 14, { above: true });
  assert.equal(edge.x, 4, 'kept inside the box');
  assert.deepEqual(card.placeTip(box, { w: 150, h: 100 }, { x: 50, y: 60 }, 14, { above: true }), card.placeTip(box, { w: 150, h: 100 }, { x: 50, y: 60 }), 'no room above: the side placement');
  assert.deepEqual(card.placeTip(box, { w: 150, h: 100 }, { x: 50, y: 150 }), { x: 64, y: 100 }, 'the mouse placement is unchanged');
});

test('phone compaction: the legend as three columns, the signs as one short line, the totals as two columns, below a 420 px card; the tip never outgrows the chart', () => {
  const css = card.STYLE.slice(card.STYLE.lastIndexOf(':host{display:block}'));
  assert.match(css, /@container \(max-width:419px\)\{[^@]*\.ecco-live\{display:grid;grid-template-columns:repeat\(3,minmax\(0,1fr\)\)\}/);
  assert.match(css, /@container \(max-width:419px\)\{[^@]*\.sg-full\{display:none\}[^@]*\.sg-short\{display:inline\}/);
  assert.match(css, /@container \(max-width:419px\)\{[^@]*\.totals\{grid-template-columns:repeat\(2,minmax\(0,1fr\)\)\}/);
  assert.match(css, /\.sg-short\{display:none\}/, 'the short line is hidden unless the card is narrow');
  assert.match(css, /\.tip\{[^}]*max-width:min\(220px,calc\(100% - 8px\)\)/);
  assert.doesNotMatch(css, /#[0-9a-fA-F]{3,8}\b|rgba?\(/, 'tokens only');
  // the phone line is shorter than the two sentences, in each of the three cases, and says the same thing
  const sig = (s) => card.renderSigns({ series: s });
  const both = sig({ battery: [1], grid: [1] });
  assert.match(both, /class="sg-full">Battery: above zero is charging, below zero is discharging\. Grid: above zero is import, below zero is export\.<\/span>/);
  assert.match(both, /class="sg-short" aria-hidden="true">Up: battery charging, grid import\. Down: discharging, export\.<\/span>/);
  assert.match(sig({ battery: [1] }), /Up: battery charging\. Down: discharging\./);
  assert.match(sig({ grid: [1] }), /Up: grid import\. Down: export\./);
  assert.equal(sig({}), '');
});
