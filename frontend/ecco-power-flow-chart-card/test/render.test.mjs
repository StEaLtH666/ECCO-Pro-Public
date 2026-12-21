import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, IDS, ENERGY, NOW, TZ, day, hist, stats } from './helpers.mjs';

function dayModel(over = {}) {
  const p = day('day', 0);
  const results = { history: {
    [IDS.solar]: hist(p.startMs + 8 * 3600000, NOW, 10, (i) => 100 + i * 20), [IDS.house]: hist(p.startMs, NOW, 10, () => 600),
    [IDS.battery]: hist(p.startMs, NOW, 10, () => 250), [IDS.grid]: hist(p.startMs, NOW, 10, () => -100), [IDS.soc]: hist(p.startMs, NOW, 10, () => 55),
  }, dayChange: { [ENERGY.solar]: [{ start: p.startMs, end: p.endMs, change: 6.4 }], [ENERGY.house]: [{ start: p.startMs, end: p.endMs, change: 9.1 }], [ENERGY.import]: [{ start: p.startMs, end: p.endMs, change: 2.3 }] } };
  return { ...card.buildModel(CFG, p, results, { nowMs: NOW, tz: TZ }), ...over };
}

test('a day view draws every series, the legend, the totals and the Now marker', () => {
  const h = card.renderCard(dayModel(), { width: 640 });
  for (const k of ['solar', 'house', 'battery', 'grid', 'soc']) assert.match(h, new RegExp(`data-series="${k}"`));
  assert.match(h, /data-series="solar-fill"/);
  assert.match(h, /<text class="nowt"[^>]*>Now<\/text>/);
  assert.equal((h.match(/data-act="legend"/g) || []).length, 5);
  assert.match(h, /Self-powered/);
  assert.match(h, /Solar<\/span><b>6\.40 kWh/);
  assert.match(h, /viewBox="0 0 640 380"/, 'L4-C3: 640 px wide gets chartHeight(640) = 380 px');
  assert.match(h, /role="img" aria-label="Power flow, /);
  assert.match(h, /Recorder history\./);
  assert.match(h, /Updated 15:00/);
});

test('preset chips: exactly one pressed, six labels, previous and next with next disabled now', () => {
  const h = card.renderCard(dayModel(), {});
  assert.equal((h.match(/data-act="preset"/g) || []).length, 6);
  assert.equal((h.match(/aria-pressed="true"[^>]*>(Today|Yesterday|This week|This month|This year|Last year)</g) || []).length, 1);
  assert.match(h, /data-id="today" aria-pressed="true">Today</);
  assert.match(h, /data-act="prev" aria-label="Previous period"/);
  assert.match(h, /data-act="next" aria-label="Next period" disabled aria-disabled="true"/);
  const past = card.renderHead({ period: day('day', -3) }, {});
  assert.doesNotMatch(past, /disabled/);
  const none = card.renderPresets({ kind: 'day', offset: -3 });
  assert.doesNotMatch(none, /aria-pressed="true"/);
});

test('legend toggles reflect hidden series and hidden series leave the drawing', () => {
  const m = dayModel();
  m.hidden = new Set(['soc', 'grid']);
  const h = card.renderCard(m, {});
  assert.match(h, /data-key="soc" aria-pressed="false"/);
  assert.match(h, /data-key="solar" aria-pressed="true"/);
  assert.doesNotMatch(h, /data-series="soc"/);
  assert.doesNotMatch(h, /data-series="grid"/);
  assert.doesNotMatch(h, /% *<\/text>/, 'no SOC axis when SOC is hidden');
});

test('loading, empty, notes and errors are said plainly and escaped', () => {
  const loading = card.renderCard({ ...dayModel(), hasData: false, loading: true, series: {} }, {});
  assert.match(loading, /data-part="loading" role="status">Loading the chart/);
  const empty = card.renderCard({ ...dayModel(), hasData: false, loading: false, series: {}, emptyText: 'Nothing <here>' }, {});
  assert.match(empty, /Nothing &lt;here&gt;/);
  const noted = card.renderCard({ ...dayModel(), notes: ['Could not load: <b>x</b> \u2014 ok'] }, {});
  assert.match(noted, /Could not load: &lt;b&gt;x&lt;\/b&gt; ok/);
  assert.match(card.renderConfigError(['a', '<b>']), /role="alert">ECCO Power Flow chart: a &lt;b&gt;/);
  const titled = card.renderCard(dayModel(), { title: 'Mine <x>' });
  assert.match(titled, /Mine &lt;x&gt;/);
});

test('long views: markers, week labels, no Now line, totals row and the honest source line', () => {
  const p = day('week', 0);
  const starts = p.edges.slice(0, 7);
  const mk = (f) => stats(starts, (t) => t + 86400000, 'change', f);
  const m = card.buildModel(CFG, p, { change: { [ENERGY.solar]: mk((i) => 2 + i), [ENERGY.house]: mk(() => 10), [ENERGY.import]: mk(() => 4) } }, { nowMs: NOW, tz: TZ });
  const h = card.renderCard(m, { width: 360 });
  assert.match(h, /<circle /);
  assert.doesNotMatch(h, /class="nowt"/);
  assert.match(h, />Mon</);
  assert.match(h, /kWh<\/text>/, 'the y axis says kWh');
  assert.match(h, /Long-term statistics \(the latest hour may still be filling in\)\./);
  assert.match(h, /viewBox="0 0 360 300"/, 'phone width: 300 px (was 260, which left about 210 px of plot)');
  assert.match(h, /Self-powered<\/span><b>60%/);
});

test('the SVG has a transparent hit area and a hidden crosshair for the pointer', () => {
  const h = card.renderSvg(dayModel(), 640, 300);
  assert.match(h, /data-part="hit"[^>]*fill="transparent"/);
  assert.match(h, /data-part="cross"[^>]*style="display:none"/);
});

test('every number written into the drawing is finite and inside the viewBox', () => {
  const h = card.renderSvg(dayModel(), 640, 300);
  const nums = (h.match(/[ML]-?\d+(\.\d+)?,-?\d+(\.\d+)?/g) || []).map((s) => s.slice(1).split(',').map(Number));
  assert.ok(nums.length > 100);
  for (const [x, y] of nums) { assert.ok(x >= 0 && x <= 640, `x ${x}`); assert.ok(y >= 0 && y <= 300, `y ${y}`); }
  assert.doesNotMatch(h, /NaN|Infinity|undefined/);
});

test('style: reduced-motion safe, focus ring, tap targets of at least 44 px (UI3 restyle: from the design stylesheet, was a 38 px card rule)', () => {
  assert.match(card.STYLE, /\.ecco-scope :focus-visible \{\s*outline: 3px solid var\(--ecco-focus\)/);
  assert.match(card.STYLE, /--ecco-tap: 44px/);
  assert.match(card.STYLE, /\.ecco-nav > \.ecco-btn \{\s*min-width: var\(--ecco-tap\);/);
  assert.match(card.STYLE, /prefers-reduced-motion/);
});

test('style: the card reads no Home Assistant text or surface variable and has no raw colour of its own (UI_SPEC I14); the light theme is in the tokens', () => {
  // UI3 restyle: the first version mixed its warning tint with --primary-text-color; the design tokens own every colour now, in both themes
  const css = card.STYLE;
  for (const v of ['--primary-text-color', '--card-background-color', '--ha-card-background', '--secondary-text-color']) assert.ok(!css.includes(v), `${v} is a Home Assistant variable`);
  assert.match(css, /\[data-ecco-theme="light"\]/);
  const own = css.slice(css.lastIndexOf(':host{display:block}'));
  assert.doesNotMatch(own, /#[0-9a-fA-F]{3,8}\b|rgba?\(/, 'the card-specific rules use tokens only');
  for (const pale of ['#ffd88a', '#ffbd3d', '#ff6376', '#b36cff']) assert.ok(!own.includes(pale), pale);
});

test('UI-03: the card says which way the battery and the grid are drawn, once, in every period, and only for the series it draws', () => {
  const h = card.renderCard(dayModel(), { width: 640 });
  assert.equal((h.match(/data-part="signs"/g) || []).length, 1);
  assert.match(h, /Battery: above zero is charging, below zero is discharging\./);
  assert.match(h, /Grid: above zero is import, below zero is export\./);
  assert.ok(h.indexOf('data-part="legend"') < h.indexOf('data-part="signs"') && h.indexOf('data-part="signs"') < h.indexOf('data-part="totals"'), 'between the legend and the totals');
  // the long views draw net charge and net import: the same sentence
  const p = day('week', 0);
  const starts = p.edges.slice(0, 7);
  const mk = (f) => stats(starts, (t) => t + 86400000, 'change', f);
  const week = card.buildModel(CFG, p, { change: { [ENERGY.charge]: mk(() => 3), [ENERGY.discharge]: mk(() => 1), [ENERGY.import]: mk(() => 4), [ENERGY.export]: mk(() => 1) } }, { nowMs: NOW, tz: TZ });
  assert.match(card.renderCard(week, { width: 640 }), /Battery: above zero is charging, below zero is discharging\./);
  // a series that is not drawn is not described
  const noBattery = dayModel();
  delete noBattery.series.battery;
  const t1 = card.renderCard(noBattery, {});
  assert.doesNotMatch(t1, /Battery: above zero/);
  assert.match(t1, /Grid: above zero is import/);
  const solarOnly = dayModel();
  delete solarOnly.series.battery;
  delete solarOnly.series.grid;
  assert.doesNotMatch(card.renderCard(solarOnly, {}), /data-part="signs"/);
  assert.equal(card.renderSigns({ series: {} }), '');
  assert.match(card.STYLE, /\.signs\{/);
});
