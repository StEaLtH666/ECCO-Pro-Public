import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { installFakeDom } from './fakedom.mjs';
import { IDS, CFG, NOW, pack, cardDir, RECOVERED } from './helpers.mjs';

const dom = installFakeDom();
const mod = await import('../ecco-recovery-panel-card.js?element');
const target = (act, id) => ({ closest: (sel) => (sel === '[data-act]' ? { dataset: { act, id } } : null) });

function make(over = {}, cfg = CFG) {
  const el = new mod.EccoRecoveryPanelCard();
  el.connectedCallback();
  let t = NOW;
  el._now = () => t;
  const calls = [];
  el.setConfig(cfg);
  const push = (o) => { el.hass = { states: pack(o), config: { time_zone: 'UTC' }, callService: (d, s, data) => calls.push([d, s, data]) }; };
  push(over);
  return { el, calls, root: el.shadowRoot, push, advance: (ms) => { t += ms; } };
}

test('registers once; a bad configuration shows one visible error', () => {
  assert.equal(dom.defs[mod.TAG], mod.EccoRecoveryPanelCard);
  assert.equal(globalThis.window.customCards.filter((c) => c.type === mod.TAG).length, 1);
  const el = new mod.EccoRecoveryPanelCard();
  el.connectedCallback();
  el.setConfig({ entities: {} });
  assert.match(el.shadowRoot.innerHTML, /recovery_state is required/);
});

test('rendering and state updates call no service', () => {
  const { calls, push } = make();
  push(RECOVERED); push({ recovery_required: 'unavailable' });
  assert.equal(calls.length, 0);
});

test('F4: one trusted tap presses the button, untrusted does nothing, no dialog, debounced', () => {
  const { el, calls, root, advance } = make();
  root.click(target('f4'), false);
  assert.equal(calls.length, 0);
  root.click(target('f4'), true);
  assert.deepEqual(calls, [['button', 'press', { entity_id: IDS.f4_button }]]);
  assert.doesNotMatch(root.innerHTML, /data-part="confirm"/);
  root.click(target('f4'), true);
  assert.equal(calls.length, 1, 'debounced');
  advance(1500);
  root.click(target('f4'), true);
  assert.equal(calls.length, 2);
  el.disconnectedCallback();
});

test('F4: nothing when the button is unavailable or missing', () => {
  for (const v of ['unavailable', null]) {
    const { el, calls, root } = make({ f4_button: v });
    assert.equal(el.pressF4(), false);
    root.click(target('f4'), true);
    assert.equal(calls.length, 0, String(v));
  }
});

test('UI-01: a never-pressed F4 button (state unknown) is drawn enabled and one trusted tap presses it', () => {
  const { el, calls, root } = make({ f4_button: 'unknown' });
  assert.match(root.innerHTML, /<button class="f4btn ecco-btn ecco-btn--emergency" type="button" data-act="f4">STOP GRID CHARGING<\/button>/);
  root.click(target('f4'), false);
  assert.equal(calls.length, 0, 'untrusted click');
  root.click(target('f4'), true);
  assert.deepEqual(calls, [['button', 'press', { entity_id: IDS.f4_button }]]);
  el.disconnectedCallback();
});

test('UI-01: the END buttons and the Gentle recovery buttons work while they read unknown (never pressed)', () => {
  const fresh = { end_lease: 'unknown', end_keep_stopped: 'unknown', gentle_force_restore: 'unknown', gentle_accept: 'unknown' };
  const { calls, root, push, advance } = make(fresh);
  for (const [id, entity] of [['end_lease', IDS.end_lease], ['end_keep', IDS.end_keep_stopped]]) {
    root.click(target('ask', id), true);
    assert.match(root.innerHTML, /data-part="confirm"/, `${id} offers its confirmation`);
    assert.equal(calls.length, 0, 'asking never calls');
    root.click(target('go', id), true);
    assert.deepEqual(calls.pop(), ['button', 'press', { entity_id: entity }], id);
    advance(2000);
  }
  push({ ...fresh, gentle_recovery_arm: 'on' });
  for (const [id, entity] of [['gentle_force', IDS.gentle_force_restore], ['gentle_accept', IDS.gentle_accept]]) {
    root.click(target('ask', id), true);
    root.click(target('go', id), true);
    assert.deepEqual(calls.pop(), ['button', 'press', { entity_id: entity }], id);
    advance(2000);
  }
  // an unavailable END button still cannot even ask
  push({ ...fresh, end_lease: 'unavailable' });
  root.click(target('ask', 'end_lease'), true);
  assert.doesNotMatch(root.innerHTML, /data-part="confirm"/);
});

test('a recovery control asks first, then calls its one service on the confirming trusted click', () => {
  const { el, calls, root } = make(RECOVERED);
  root.click(target('ask', 'reactivate'), true);
  assert.equal(calls.length, 0, 'asking never calls');
  assert.match(root.innerHTML, /Re-activate after event 4\?/);
  root.click(target('go', 'reactivate'), false);
  assert.equal(calls.length, 0, 'an untrusted confirm does nothing');
  root.click(target('go', 'reactivate'), true);
  assert.deepEqual(calls, [['script', 'example_reactivate', {}]]);
  assert.doesNotMatch(root.innerHTML, /data-part="confirm"/);
  assert.match(root.innerHTML, /Sent: Re-activate ECCO\. Waiting for the dongle to answer\./);
  root.click(target('go', 'reactivate'), true);
  assert.equal(calls.length, 1, 'the confirmation is used up');
  el.disconnectedCallback();
});

test('confirming a different control than the one asked about does nothing', () => {
  const { el, calls, root } = make(RECOVERED);
  root.click(target('ask', 'reactivate'), true);
  root.click(target('go', 'accept'), true);
  assert.equal(calls.length, 0);
  assert.equal(el.confirmAction('restore'), false);
});

test('cancel clears the confirmation; a change of situation withdraws it', () => {
  const { calls, root, push } = make(RECOVERED);
  root.click(target('ask', 'accept'), true);
  assert.match(root.innerHTML, /data-part="confirm"/);
  root.click(target('cancel'), true);
  assert.doesNotMatch(root.innerHTML, /data-part="confirm"/);
  root.click(target('ask', 'reactivate'), true);
  assert.match(root.innerHTML, /data-part="confirm"/);
  push({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'CT_NOT_FRESH' }); // no longer ready
  assert.doesNotMatch(root.innerHTML, /data-part="confirm"/);
  root.click(target('go', 'reactivate'), true);
  assert.equal(calls.length, 0);
});

test('a disabled control cannot even ask', () => {
  const { calls, root } = make();
  root.click(target('ask', 'reactivate'), true);
  assert.doesNotMatch(root.innerHTML, /data-part="confirm"/);
  root.click(target('go', 'reactivate'), true);
  assert.equal(calls.length, 0);
});

test('set mode FULL passes its field; the END buttons press their own buttons', () => {
  const { calls, root, advance } = make();
  root.click(target('ask', 'mode_full'), true); root.click(target('go', 'mode_full'), true);
  assert.deepEqual(calls.pop(), ['script', 'example_set_mode', { mode: 'FULL' }]);
  advance(2000);
  root.click(target('ask', 'end_keep'), true); root.click(target('go', 'end_keep'), true);
  assert.deepEqual(calls.pop(), ['button', 'press', { entity_id: IDS.end_keep_stopped }]);
  advance(2000);
  root.click(target('ask', 'end_lease'), true); root.click(target('go', 'end_lease'), true);
  assert.deepEqual(calls.pop(), ['button', 'press', { entity_id: IDS.end_lease }]);
});

test('Gentle tools: arming is one confirmed switch.turn_on; force and accept are disabled until the arm reads on', () => {
  const { calls, root, push, advance } = make();
  root.click(target('ask', 'gentle_force'), true);
  assert.doesNotMatch(root.innerHTML, /data-part="confirm"/);
  root.click(target('ask', 'gentle_arm'), true); root.click(target('go', 'gentle_arm'), true);
  assert.deepEqual(calls.pop(), ['switch', 'turn_on', { entity_id: IDS.gentle_recovery_arm }]);
  push({ gentle_recovery_arm: 'on' });
  advance(2000);
  root.click(target('ask', 'gentle_force'), true); root.click(target('go', 'gentle_force'), true);
  assert.deepEqual(calls.pop(), ['button', 'press', { entity_id: IDS.gentle_force_restore }]);
});

test('source guards: two service-call sites, no network, no storage, no eval, no entity id, ASCII, LF', () => {
  const src = readFileSync(path.join(cardDir, 'ecco-recovery-panel-card.js'), 'utf8');
  assert.equal((src.match(/callService\(/g) || []).length, 2, 'F4 and the confirmed action');
  for (const bad of ['fetch(', 'XMLHttpRequest', 'WebSocket', 'eval(', 'new Function', 'localStorage', 'sessionStorage', 'indexedDB', 'document.cookie', 'callWS', 'sendMessage', 'import(']) {
    assert.ok(!src.includes(bad), bad);
  }
  assert.match(src, /^[\x09\x0a\x20-\x7e]*$/, 'ASCII only');
  assert.ok(!src.includes('\r'), 'LF only');
  const ids = src.match(/\b(?:sensor|binary_sensor|button|switch|script|input_boolean|input_number|input_select|input_text|input_datetime)\.[a-z0-9_]+/g) || [];
  const real = [...new Set(ids)].filter((i) => !/^(button\.(f4btn|act|go|no|press)|switch\.turn_on|script\.<name>|script\.turn_on)$/.test(i) && i !== 'button.press').sort();
  assert.deepEqual(real, ['binary_sensor.example_recovery_required', 'button.example_stop', 'sensor.example_recovery_state']);
  assert.doesNotMatch(src, /ecco_clock_dongle|_ecco_/);
  assert.doesNotMatch(src, /\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b/);
  // the typed phrases of the firmware are never typed by this card
  assert.doesNotMatch(src, /'(RESTORE|REACTIVATE|ACCEPT) /);
});
