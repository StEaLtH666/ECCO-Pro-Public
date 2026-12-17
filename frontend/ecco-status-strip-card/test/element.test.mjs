import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { installFakeDom, actTarget, plainTarget } from './fakedom.mjs';
import { IDS, CFG, NOW, pack, cardDir } from './helpers.mjs';

const dom = installFakeDom();
const mod = await import('../ecco-status-strip-card.js?element');

function makeCard(overStates = {}, cfg = CFG) {
  const el = new mod.EccoStatusStripCard();
  el.connectedCallback();
  const calls = [];
  el._now = () => NOW;
  el.setConfig(cfg);
  el.hass = { states: pack(overStates), config: { time_zone: 'UTC' }, callService: (d, s, data) => calls.push([d, s, data]) };
  return { el, calls, root: el.shadowRoot };
}

test('registers the element and the picker entry once', () => {
  assert.equal(dom.defs[mod.TAG], mod.EccoStatusStripCard);
  assert.equal(globalThis.window.customCards.filter((c) => c.type === mod.TAG).length, 1);
});

test('invalid configuration renders one visible error and no card', () => {
  const el = new mod.EccoStatusStripCard();
  el.connectedCallback();
  el.setConfig({ entities: { f4_button: IDS.f4_button } });
  assert.match(el.shadowRoot.innerHTML, /role="alert"/);
  assert.match(el.shadowRoot.innerHTML, /recovery_latch is required/);
});

test('renders the status, escapes entity text, and calls nothing while rendering', () => {
  const { root, calls } = makeCard({ recovery_latch: 'on', recovery_banner: '<script>alert(1)</script> stopped' });
  assert.match(root.innerHTML, /data-level="critical"/);
  assert.doesNotMatch(root.innerHTML, /<script>alert/);
  assert.match(root.innerHTML, /&lt;script&gt;alert\(1\)&lt;\/script&gt; stopped/);
  assert.equal(calls.length, 0, 'render and hass updates never call a service');
});

test('F4: an untrusted click and a click elsewhere do nothing; a trusted click presses the button once', () => {
  const { el, root, calls } = makeCard({ gentle_active: 'on', f4_button: '2026-12-12T19:00:00+00:00' });
  assert.match(root.innerHTML, /data-act="f4"/);
  root.click(actTarget('f4'), false);
  root.click(plainTarget(), true);
  root.click(actTarget('something-else'), true);
  assert.equal(calls.length, 0);
  root.click(actTarget('f4'), true);
  assert.deepEqual(calls, [['button', 'press', { entity_id: IDS.f4_button }]]);
  assert.match(root.innerHTML, /Stop sent\. Waiting for the dongle to confirm\./);
  root.click(actTarget('f4'), true); // inside the debounce window
  assert.equal(calls.length, 1);
  el.disconnectedCallback();
});

test('F4: no call when the button is unavailable or missing, and the button is drawn disabled', () => {
  // UI-01: 'unknown' was in this list. A never-pressed button reads unknown and must be pressable (next test).
  for (const f4 of ['unavailable', null]) {
    const { el, root, calls } = makeCard({ gentle_active: 'on', f4_button: f4 });
    assert.match(root.innerHTML, /<button class="ecco-btn ecco-btn--emergency" type="button" data-act="f4" disabled aria-disabled="true">/);
    assert.equal(el.pressF4(), false);
    root.click(actTarget('f4'), true);
    assert.equal(calls.length, 0, String(f4));
  }
});

test('UI-01: a never-pressed F4 button (state unknown) is drawn enabled and one trusted tap presses it once', () => {
  for (const over of [{ gentle_active: 'on' }, { free_power_active: 'on' }, { dump_active: 'on' }, { recovery_latch: 'on' }, { planned_stop_owed: 'on' }, { deadman_armed: 'on' }]) {
    const { el, root, calls } = makeCard({ ...over, f4_button: 'unknown' });
    assert.match(root.innerHTML, /<button class="ecco-btn ecco-btn--emergency" type="button" data-act="f4">STOP GRID CHARGING<\/button>/, JSON.stringify(over));
    assert.doesNotMatch(root.innerHTML, /<button[^>]*disabled/, JSON.stringify(over));
    root.click(actTarget('f4'), false);
    assert.equal(calls.length, 0, 'an untrusted click still does nothing');
    root.click(actTarget('f4'), true);
    assert.deepEqual(calls, [['button', 'press', { entity_id: IDS.f4_button }]], JSON.stringify(over));
    el.disconnectedCallback();
  }
  // always-on region on a calm evening (f4_always) with the same never-pressed button
  const { root, calls } = makeCard({ f4_button: 'unknown' }, { ...CFG, f4_always: true });
  root.click(actTarget('f4'), true);
  assert.equal(calls.length, 1);
});

test('F4: hidden on a calm evening, shown while latched, with no END or RESTORE wording in the strip', () => {
  assert.doesNotMatch(makeCard().root.innerHTML, /data-act="f4"/);
  const { root } = makeCard({ recovery_latch: 'on', f4_button: '2026-12-12T19:00:00+00:00' });
  assert.match(root.innerHTML, /STOP GRID CHARGING/);
  assert.doesNotMatch(root.innerHTML, />\s*(END|RESTORE|ACCEPT|FORCE|REACTIVATE)/i);
  assert.equal((root.innerHTML.match(/<button/g) || []).length, 1, 'F4 is the only control');
});

test('the pending note clears once the dongle reports the stop', () => {
  const { el, root } = makeCard({ gentle_active: 'on', f4_button: '2026-12-12T19:00:00+00:00' });
  root.click(actTarget('f4'), true);
  assert.match(root.innerHTML, /Stop sent/);
  el.hass = { ...el.hass, states: pack({ gentle_active: 'on', f4_button: '2026-12-12T19:00:00+00:00', f4_state: 'VERIFIED' }) };
  assert.doesNotMatch(root.innerHTML, /Stop sent/);
  el.disconnectedCallback();
});

test('grid options and card size are declared', () => {
  const { el } = makeCard();
  assert.equal(el.getCardSize(), 3);
  assert.deepEqual(el.getGridOptions().columns, 'full');
  assert.equal(mod.EccoStatusStripCard.getStubConfig().entities.f4_button.startsWith('button.'), true);
});

test('source guards: one service call, no network, no storage, no eval, no entity id, ASCII, LF', () => {
  const src = readFileSync(path.join(cardDir, 'ecco-status-strip-card.js'), 'utf8');
  assert.equal((src.match(/callService\(/g) || []).length, 1, 'exactly one callService');
  assert.match(src, /callService\('button', 'press'/);
  for (const bad of ['fetch(', 'XMLHttpRequest', 'WebSocket', 'eval(', 'new Function', 'localStorage', 'sessionStorage', 'indexedDB',
    'document.cookie', 'callWS', 'sendMessage', 'import(']) assert.ok(!src.includes(bad), bad);
  assert.match(src, /^[\x09\x0a\x20-\x7e]*$/, 'ASCII only');
  assert.ok(!src.includes('\r'), 'LF only');
  const ids = src.match(/\b(?:sensor|binary_sensor|button|switch|script|input_boolean|input_number|input_select|input_text|input_datetime)\.[a-z0-9_]+/g) || [];
  const real = [...new Set(ids)].filter((i) => i !== 'button.f4btn' && i !== 'button.press').sort(); // a CSS class and the service name in prose
  assert.deepEqual(real, ['binary_sensor.example_latch', 'button.example_stop'], 'only the stub config ids');
  assert.doesNotMatch(src, /ecco_clock_dongle|_ecco_/, 'no slug, no ECCO entity id');
  assert.doesNotMatch(src, /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/, 'no IP address');
});
