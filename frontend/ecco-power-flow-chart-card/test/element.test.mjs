import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { installFakeDom, actTarget } from './fakedom.mjs';
import { IDS, ENERGY, CFG, NOW, hist, cardDir } from './helpers.mjs';

const dom = installFakeDom();
const mod = await import('../ecco-power-flow-chart-card.js?element');
const tick = () => new Promise((r) => setImmediate(r));
const presetTarget = (id) => ({ closest: (sel) => (sel === '[data-act]' ? { dataset: { act: 'preset', id } } : null) });
const legendTarget = (key) => ({ closest: (sel) => (sel === '[data-act]' ? { dataset: { act: 'legend', key } } : null) });

function make(cfg = CFG, wsImpl) {
  const el = new mod.EccoPowerFlowChartCard();
  el.connectedCallback();
  el._now = () => NOW;
  const calls = [];
  const callWS = wsImpl || (async (m) => {
    if (m.type === 'history/history_during_period') return Object.fromEntries(m.entity_ids.map((id) => [id, hist(Date.parse(m.start_time), NOW, 15, () => 300)]));
    return {};
  });
  el.setConfig(cfg);
  el.hass = { states: {}, config: { time_zone: 'Europe/London' }, callWS: async (m) => { calls.push(m); return callWS(m); }, callService: () => { throw new Error('a read-only card must never call a service'); } };
  return { el, calls, root: el.shadowRoot };
}

test('registers once; a bad configuration renders one visible error and queries nothing', async () => {
  assert.equal(dom.defs[mod.TAG], mod.EccoPowerFlowChartCard);
  assert.equal(globalThis.window.customCards.filter((c) => c.type === mod.TAG).length, 1);
  const el = new mod.EccoPowerFlowChartCard();
  el.connectedCallback();
  const calls = [];
  el.setConfig({ entities: { solar: 'oops' } });
  el.hass = { states: {}, callWS: async (m) => { calls.push(m); return {}; } };
  await tick();
  assert.match(el.shadowRoot.innerHTML, /role="alert"/);
  assert.equal(calls.length, 0);
});

test('first hass loads Today once (history, hourly means, day change) and draws it', async () => {
  const { calls, root, el } = make();
  await tick(); await tick();
  assert.deepEqual(calls.map((c) => c.type), ['history/history_during_period', 'recorder/statistics_during_period', 'recorder/statistics_during_period']);
  assert.match(root.innerHTML, /data-series="solar"/);
  assert.match(root.innerHTML, /data-id="today" aria-pressed="true"/);
  el.hass = { ...el.hass, states: { x: { state: '1' } } }; // a state update never re-queries
  await tick();
  assert.equal(calls.length, 3);
  el.disconnectedCallback();
});

test('previous, preset and next navigate, query the new period and serve a cached past period without a new query', async () => {
  const { calls, root, el } = make();
  await tick(); await tick();
  root.click(actTarget('prev'));
  await tick(); await tick();
  assert.match(root.innerHTML, /data-act="next" aria-label="Next period"(?! disabled)/);
  const afterPrev = calls.length;
  assert.equal(afterPrev, 6);
  assert.equal(calls[3].start_time, new Date(Date.UTC(2026, 11, 11)).toISOString());
  root.click(presetTarget('week'));
  await tick(); await tick();
  assert.deepEqual(calls.slice(afterPrev).map((c) => c.period), ['day', 'day'], 'a week reads the day buckets of the change and the SOC mean');
  assert.match(root.innerHTML, /data-id="week" aria-pressed="true"/);
  const n = calls.length;
  root.click(presetTarget('yesterday'));
  await tick(); await tick();
  assert.equal(calls.length, n, 'yesterday was fetched before and a past period never expires');
  assert.match(root.innerHTML, /data-id="yesterday" aria-pressed="true"/);
  root.click(actTarget('next'));
  await tick(); await tick();
  assert.match(root.innerHTML, /data-id="today" aria-pressed="true"/);
  root.click(actTarget('next')); // already at the present: no effect
  await tick();
  assert.match(root.innerHTML, /data-id="today" aria-pressed="true"/);
  el.disconnectedCallback();
});

test('a slow answer for an old period never overwrites the one the owner moved to', async () => {
  const waiters = [];
  const { calls, root, el } = make(CFG, (m) => new Promise((resolve) => waiters.push({ m, resolve })));
  await tick();
  assert.equal(waiters.length, 1, 'the first query of Today is waiting');
  root.click(presetTarget('lastyear'));
  await tick();
  // answer the Today history now: it is stale and must be ignored by the model
  waiters[0].resolve({});
  await tick();
  assert.match(root.innerHTML, /data-id="lastyear" aria-pressed="true"/);
  assert.match(root.innerHTML, />2025</);
  el.disconnectedCallback();
  assert.ok(calls.length >= 1);
});

test('legend toggles hide a series without any query', async () => {
  const { calls, root, el } = make();
  await tick(); await tick();
  const n = calls.length;
  assert.match(root.innerHTML, /data-series="solar"/);
  root.click(legendTarget('solar'));
  assert.doesNotMatch(root.innerHTML, /data-series="solar"/);
  assert.match(root.innerHTML, /data-key="solar" aria-pressed="false"/);
  root.click(legendTarget('solar'));
  assert.match(root.innerHTML, /data-series="solar"/);
  root.click(legendTarget('nonsense'));
  assert.equal(calls.length, n);
  el.disconnectedCallback();
});

test('a failed query is said on the card and the rest still draws', async () => {
  const { root, el } = make(CFG, async (m) => { if (m.period === 'hour' && m.types[0] === 'change') throw new Error('totals not available'); if (m.type === 'history/history_during_period') return { [IDS.house]: hist(NOW - 3600000, NOW, 10, () => 400) }; return {}; });
  await tick(); await tick();
  assert.match(root.innerHTML, /Could not load part of the history: totals not available/);
  assert.match(root.innerHTML, /data-series="house"/);
  el.disconnectedCallback();
});

test('source guards: read-only, two query types, no service call, no network, no storage, no eval, no entity id, ASCII, LF', () => {
  const src = readFileSync(path.join(cardDir, 'ecco-power-flow-chart-card.js'), 'utf8');
  for (const bad of ['callService', 'fetch(', 'XMLHttpRequest', 'WebSocket', 'eval(', 'new Function', 'localStorage', 'sessionStorage', 'indexedDB', 'document.cookie', 'sendMessage', 'import(']) {
    assert.ok(!src.includes(bad), bad);
  }
  assert.equal((src.match(/\.callWS\(/g) || []).length, 1, 'hass.callWS is called in one place (loadPeriod runs the plan through it)');
  const types = [...new Set((src.match(/type: '([a-z_]+\/[a-z_]+)'/g) || []))].sort();
  assert.deepEqual(types, ["type: 'history/history_during_period'", "type: 'recorder/statistics_during_period'"]);
  assert.match(src, /^[\x09\x0a\x20-\x7e]*$/, 'ASCII only');
  assert.ok(!src.includes('\r'), 'LF only');
  const ids = src.match(/\b(?:sensor|binary_sensor|button|switch|script|input_boolean|input_number|input_select|input_text|input_datetime)\.[a-z0-9_]+/g) || [];
  const real = [...new Set(ids)].filter((i) => !/^button\.(lg|nb|pc)$/.test(i)).sort(); // CSS selectors, not ids
  assert.deepEqual(real, ['sensor.example_house_power', 'sensor.example_solar_power']);
  assert.doesNotMatch(src, /ecco_clock_dongle|_ecco_/);
  assert.doesNotMatch(src, /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/);
  assert.ok(ENERGY && NOW);
});
