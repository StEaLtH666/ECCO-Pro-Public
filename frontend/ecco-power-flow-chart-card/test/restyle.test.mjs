// UI3: the chart on the design package (UI_SPEC 3.7): energy-token series colours, no purple grid line and no red SOC line, SOC a dashed text-colour line,
// the six periods as one segmented bar, 44 px previous and next, live legend chips that toggle AND show the value now, the dock or flat surface.
import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, IDS, ENERGY, NOW, TZ, day, hist, stats } from './helpers.mjs';

function dayModel() {
  const p = day('day', 0);
  const results = { history: {
    [IDS.solar]: hist(p.startMs + 8 * 3600000, NOW, 10, () => 1400), [IDS.house]: hist(p.startMs, NOW, 10, () => 600),
    [IDS.battery]: hist(p.startMs, NOW, 10, () => 3000), [IDS.grid]: hist(p.startMs, NOW, 10, () => -100), [IDS.soc]: hist(p.startMs, NOW, 10, () => 57),
  }, dayChange: {} };
  return card.buildModel(CFG, p, results, { nowMs: NOW, tz: TZ });
}

test('the series use the energy tokens; no purple grid, no red level line; the level is a dashed text-colour line on its own axis', () => {
  const by = Object.fromEntries(card.SERIES.map((s) => [s.key, s]));
  assert.equal(by.solar.color, 'var(--ecco-solar)');
  assert.equal(by.house.color, 'var(--ecco-house)');
  assert.equal(by.battery.color, 'var(--ecco-battery)');
  assert.equal(by.grid.color, 'var(--ecco-import)');
  assert.equal(by.soc.color, 'var(--ecco-text)');
  assert.equal(by.soc.axis, 'soc');
  assert.ok(by.soc.dash, 'the level is dashed');
  for (const s of card.SERIES) assert.doesNotMatch(s.color, /#|rgb/, `${s.key}: no raw colour`);
  const h = card.renderSvg(dayModel(), 640, 300);
  assert.match(h, /data-series="soc" stroke-dasharray="7 5"|stroke-dasharray="7 5"[^>]*data-series="soc"/);
  assert.doesNotMatch(h, /#b36cff|#ff6376|#ffbd3d|#42aaff|#39d27a/i, 'no raw series colour is drawn');
  assert.doesNotMatch(h, /color-mix/, 'no raw colour mix on the level axis');
  assert.match(h, /class="soc-axis"/);
});

test('the legend chips toggle a series AND show its value now (Solar, House, Battery, Grid in kW or W, Level in percent)', () => {
  const h = card.renderLegend(dayModel());
  assert.equal((h.match(/class="ecco-livechip /g) || []).length, 5);
  assert.match(h, /data-key="solar" aria-pressed="true"><i><\/i>Solar <b>1\.4 kW<\/b>/);
  assert.match(h, /data-key="house"[^>]*><i><\/i>House <b>600 W<\/b>/);
  assert.match(h, /data-key="battery"[^>]*><i><\/i>Battery <b>3\.0 kW<\/b>/);
  assert.match(h, /data-key="soc"[^>]*><i data-dash><\/i>Level <b>57 %<\/b>/);
  const m = dayModel();
  m.hidden = new Set(['solar']);
  assert.match(card.renderLegend(m), /data-key="solar" aria-pressed="false"/);
});

test('a value that is not a current reading is not printed as one: a long period has no "now", and a series older than 45 minutes shows no number', () => {
  const week = day('week', 0);
  const starts = week.edges.slice(0, 7);
  const mk = (f) => stats(starts, (t) => t + 86400000, 'change', f);
  const m = card.buildModel(CFG, week, { change: { [ENERGY.charge]: mk(() => 3), [ENERGY.discharge]: mk(() => 1), [ENERGY.import]: mk(() => 4), [ENERGY.export]: mk(() => 1) } }, { nowMs: NOW, tz: TZ });
  assert.doesNotMatch(card.renderLegend(m), /<b>/);
  const stale = dayModel();
  stale.nowMs = NOW + 3 * 3600000;
  assert.doesNotMatch(card.renderLegend(stale), /<b>/);
  assert.equal(card.nowText({ series: { x: [{ t: NOW, v: null }] }, mode: 'power', nowMs: NOW }, { key: 'x', axis: 'power' }), null, 'an unreadable newest value is no number');
});

test('the period bar is one segmented control of six; previous and next are 44 px emergency-free buttons; the title is a head', () => {
  const h = card.renderCard(dayModel(), { width: 640 });
  assert.match(h, /<div class="ecco-periods ecco-seg presets" data-part="presets" role="group" aria-label="Period">/);
  assert.equal((h.match(/class="ecco-seg__opt pc"/g) || []).length, 6);
  assert.equal((h.match(/class="ecco-seg__opt pc" type="button" data-act="preset" data-id="[a-z_]+" aria-pressed="true"/g) || []).length, 1);
  assert.match(h, /class="ecco-btn nb" type="button" data-act="prev"/);
  assert.match(h, /class="ecco-btn nb" type="button" data-act="next"[^>]*disabled/);
  assert.match(h, /<p class="ecco-eyebrow title">Power Flow<\/p><p class="plabel" data-part="plabel"/);
});

test('the surface: a dock (Night, heavy glass) inside the scene shell, the flat card otherwise; the look keys are validated', () => {
  assert.match(card.renderCard(dayModel(), { surface: 'dock' }), /^<div class="ecco-scope"><div class="ecco-dock ecco-chart card" data-surface="dock">/);
  assert.match(card.renderCard(dayModel(), {}), /^<div class="ecco-scope"><div class="ecco-card ecco-chart card" data-surface="flat">/);
  assert.equal(card.validateConfig({ ...CFG, surface: 'dock', theme: 'dark', perf: 'low', motion: 'off' }).ok, true);
  for (const bad of [{ surface: 'x' }, { theme: 'blue' }, { perf: 'fast' }, { motion: 'slow' }]) assert.equal(card.validateConfig({ ...CFG, ...bad }).ok, false, JSON.stringify(bad));
  assert.match(card.renderConfigError(['one', '<two>']), /role="alert">ECCO Power Flow chart: one &lt;two&gt;/);
});

test('the design region is present, ASCII and carries no Home Assistant variable', () => {
  assert.match(card.STYLE, /--ecco-solar:/);
  assert.match(card.STYLE, /\.ecco-livechip \{/);
  assert.match(card.STYLE, /\.ecco-periods \{/);
  assert.doesNotMatch(card.STYLE, /--primary-text-color|--card-background-color|--ha-card-background/);
  assert.match(card.STYLE, /^[\x09\x0a\x20-\x7e]*$/);
});

test('UI3 render-rig findings: the six periods are two rows of three on a narrow card and one row from 600 px (they overlapped at 390 px), every option is 44 px wide, and no chart text is under 12 px', () => {
  assert.match(card.STYLE, /\.ecco-periods\{grid-auto-flow:row;grid-template-columns:repeat\(3,minmax\(0,1fr\)\)\}/);
  assert.match(card.STYLE, /@container \(min-width:600px\)\{\.ecco-periods\{grid-template-columns:repeat\(6,minmax\(0,1fr\)\)\}\}/);
  assert.match(card.STYLE, /\.ecco-periods \.ecco-seg__opt\{min-width:44px;white-space:nowrap\}/);
  assert.match(card.STYLE, /\.axis text\{font-size:12px/);
  assert.match(card.STYLE, /\.nowt\{font-size:12px/);
});
