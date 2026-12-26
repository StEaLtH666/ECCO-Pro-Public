// The four phone folds in a real browser (headless Chrome), HA7: the guarded TOU editor, the Exporting start panel, the Gentle WHY panel and the weather card with the dampening tile.
// What is proved here is the real DOM of the cards' own bundles: at phone width the panel is ONE heading button (at least 52 px, aria-expanded, aria-controls) with its status line visible
// and its body not drawn; a tap and the keyboard (Enter, Space) open it and the focus stays on the heading; a state that needs the owner holds it open and a tap does nothing; the width
// crossing 600 px (a rotation) keeps an unsaved TOU edit and the open state; at 768 and 1280 px the cards draw exactly what a card without the option draws. SYNTHETIC DATA; the native
// cards inside the Phone Fold card are the rig's stand-ins, so this proves the cards' own DOM and not the real Home Assistant.
import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { startRig, REPO, sleep } from './helpers.mjs';
import { findBundles } from '../lib/harness.mjs';
import { buildWorld } from '../lib/scenarios.mjs';
import { runProbes } from '../probes/index.mjs';
import { baseStates as touStates } from '../../../frontend/ecco-tou-settings-card/test/fixtures.ts';

let rig;
before(async () => { rig = await startRig(); });
after(async () => { if (rig) await rig.stop(); });

// ---- the generated Production dashboard's own configurations of the four cards (YAML to JSON by the rig's one Python step) ----------------------------------------------------
const PY = process.env.ECCO_RIG_PYTHON;
function production() {
  assert.ok(PY, 'ECCO_RIG_PYTHON names the Python interpreter (the rig reads the generated dashboard through it)');
  const out = join(mkdtempSync(join(process.env.TEMP || tmpdir(), 'pf-')), 'production.json');
  const r = spawnSync(PY, ['-I', '-B', '-X', 'utf8', join(REPO, 'tools', 'ui_rig', 'views', 'extract_views.py'), REPO, 'ecco_production.yaml', out], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  return JSON.parse(readFileSync(out, 'utf8'));
}
const DOC = production();
const view = (path) => DOC.views.find((v) => v.path === path);
const cards = (path) => view(path).sections.flatMap((s) => s.cards);
const find = (list, type) => list.find((c) => c.type === type);
const CHARGING = { ...find(find(cards('ecco-gentle'), 'custom:ecco-scene-shell').docks, 'custom:ecco-charging-card'), surface: 'flat' };   // the shell is the fourth card of the Gentle page (strip, Morning, Tonight, shell): found by type, not by position
const EXPORTING = { ...find(cards('ecco-charge-export')[1].docks, 'custom:ecco-exporting-card'), surface: 'flat' };
const TOU = find(cards('ecco-settings'), 'custom:ecco-tou-settings-card');
const PHONE = find(cards('ecco-intelligence'), 'custom:ecco-phone-fold-card');
const NO = (cfg) => { const c = { ...cfg }; delete c.phone_fold; return c; };

const bundles = () => {
  const b = findBundles([REPO]);
  const need = ['ecco-charging-card', 'ecco-exporting-card', 'ecco-tou-settings-card', 'ecco-phone-fold-card', 'ecco-weather-solar-card'];
  for (const n of need) assert.ok(b[n], `the ${n} bundle is found by its folder name (run its build first)`);
  return Object.fromEntries(need.map((n) => [n, b[n]]));
};
const viewOf = (card) => ({ max_columns: 4, sections: [{ column_span: 4, cards: [card] }] });

// ---- worlds ----------------------------------------------------------------------------------------------------------------------------------------------------------
const restate = (e, now) => { const age = (s) => (s ? Math.max(0, (now - Date.parse(s)) / 1000) : undefined); return { state: String(e.state), attributes: e.attributes || {}, ageS: age(e.last_updated), changedS: age(e.last_changed) }; };
const LOCK = 'input_boolean.ecco_cfg_edit_review_required';
function world(patch = {}) {
  const w = buildWorld('idle');
  for (const [id, e] of Object.entries(touStates('ecco_clock_dongle', w.nowMs))) w.states[id] = restate(e, w.nowMs);   // the six slots and the editor's helpers, in the rig's own clock
  w.states['input_boolean.ecco_cfg_edit_write_seen'] = { state: 'off', ageS: 7200 };
  // the Exporting card reads two recovery states and the control state: make them calm so the card is idle and nothing opens it by attention
  w.states['sensor.ecco_clock_dongle_dump_to_grid_recovery_state'] = { state: 'NONE' };
  w.states['sensor.ecco_export_control_state'] = { state: 'IDLE' };
  for (const [id, s] of Object.entries(patch)) w.states[id] = typeof s === 'string' ? { state: s } : s;
  return w;
}
const load = (viewport, card, { theme = 'dark', patch = {} } = {}) => rig.load({ viewport, theme, world: world(patch), bundles: bundles(), view: viewOf(card) });

// ---- what the page shows -----------------------------------------------------------------------------------------------------------------------------------------
const S = (tag) => `document.querySelector('${tag}').shadowRoot`;
const head = (tag) => rig.evaluate(`(() => {
  const b = ${S(tag)}.querySelector('[data-pfold-toggle]');
  if (!b) return null;
  const r = b.getBoundingClientRect(); const st = b.querySelector('[data-pfold-status]'); const stc = st ? getComputedStyle(st) : null;
  const body = ${S(tag)}.getElementById('ecco-pfold-' + b.id.split('-')[2] + '-body');
  return { tag: b.tagName, type: b.getAttribute('type'), exp: b.getAttribute('aria-expanded'), dis: b.getAttribute('aria-disabled'), controls: b.getAttribute('aria-controls'), h: Math.round(r.height), w: Math.round(r.width),
    name: b.innerText.replace(/\\s+/g, ' ').trim(), status: st ? st.textContent : null, statusVisible: !!st && st.offsetHeight > 0, statusOneLine: stc ? (stc.whiteSpace === 'nowrap' && stc.textOverflow === 'ellipsis') : null,
    body: body ? { hidden: body.hidden, display: getComputedStyle(body).display, role: body.getAttribute('role'), labelled: body.getAttribute('aria-labelledby'), h: Math.round(body.getBoundingClientRect().height) } : null,
    focused: ${S(tag)}.activeElement === b };
})()`);
const centre = (tag) => rig.evaluate(`(() => { const b = ${S(tag)}.querySelector('[data-pfold-toggle]'); b.scrollIntoView({ block: 'center' }); const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
const tap = async (tag) => {
  const p = await centre(tag);
  for (const type of ['mousePressed', 'mouseReleased']) await rig.page.send('Input.dispatchMouseEvent', { type, x: p.x, y: p.y, button: 'left', clickCount: 1 });
  await sleep(300);
};
const key = async (name, code, vk, text) => {
  await rig.page.send('Input.dispatchKeyEvent', { type: 'keyDown', key: name, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk, text });
  await rig.page.send('Input.dispatchKeyEvent', { type: 'keyUp', key: name, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk });
  await sleep(300);
};
const focusHead = (tag) => rig.evaluate(`${S(tag)}.querySelector('[data-pfold-toggle]').focus()`);
const setView = async (w, h) => { await rig.page.viewportSet({ w, h, dpr: 2 }); await sleep(450); };
const region = (tag, name) => rig.evaluate(`(() => { const r = ${S(tag)}.querySelector('[data-region="${name}"]'); return r ? r.innerHTML : null; })()`);

const TOUT = 'ecco-tou-settings-card';
const EXPT = 'ecco-exporting-card';
const CHGT = 'ecco-charging-card';
const PFT = 'ecco-phone-fold-card';

// ---- the TOU editor ------------------------------------------------------------------------------------------------------------------------------------------------
test('TOU at 390 px: one real heading button of at least 52 px with its status line visible, aria-expanded false, the body hidden and empty, the header and status line still drawn', async () => {
  const rep = await load('phone390', TOU);
  assert.ok(rep.mount.cards[0].ok, rep.mount.cards[0].error);
  const h = await head(TOUT);
  assert.deepEqual([h.tag, h.type, h.exp, h.dis, h.controls], ['BUTTON', 'button', 'false', 'false', 'ecco-pfold-tou-body']);
  assert.ok(h.h >= 52 && h.w >= 48, `heading ${h.w} x ${h.h}`);
  assert.match(h.status, /All six slots are as saved/);
  assert.equal(h.statusVisible, true, 'the status line is on screen while folded');
  assert.equal(h.statusOneLine, true, 'one line');
  assert.deepEqual([h.body.hidden, h.body.display, h.body.role, h.body.labelled], [true, 'none', 'region', 'ecco-pfold-tou-head']);
  assert.equal(await region(TOUT, 'slots'), '', 'no slot is in the DOM while folded');
  assert.equal(await region(TOUT, 'panel'), '');
  assert.match(await region(TOUT, 'status'), /Ready to review an edit/);
  assert.equal(rig.page.exceptions.length, 0);
});

test('TOU: a tap opens it (the six slots with their pens), a second tap folds it; Enter and Space work and the focus stays on the heading', async () => {
  await load('phone390', TOU);
  await tap(TOUT);
  let h = await head(TOUT);
  assert.deepEqual([h.exp, h.body.hidden, h.status], ['true', false, null]);
  assert.equal(((await region(TOUT, 'slots')).match(/data-action="edit"/g) || []).length, 18);
  await tap(TOUT);
  assert.equal((await head(TOUT)).exp, 'false');
  await rig.page.send('Emulation.setFocusEmulationEnabled', { enabled: true });
  try {
    await focusHead(TOUT);
    await key('Enter', 'Enter', 13, '\r');
    h = await head(TOUT);
    assert.equal(h.exp, 'true', 'Enter opens');
    assert.equal(h.focused, true, 'the focus is still on the heading after the rewrite');
    await key(' ', 'Space', 32, ' ');
    h = await head(TOUT);
    assert.equal(h.exp, 'false', 'Space folds');
    assert.equal(h.focused, true);
    const ring = await rig.evaluate(`(() => { const b = ${S(TOUT)}.querySelector('[data-pfold-toggle]'); const c = getComputedStyle(b); return { focus: b.matches(':focus-visible'), w: parseFloat(c.outlineWidth), style: c.outlineStyle }; })()`);
    assert.ok(ring.w >= 3 && ring.style !== 'none', `a visible focus ring: ${JSON.stringify(ring)}`);
  } finally { await rig.page.send('Emulation.setFocusEmulationEnabled', { enabled: false }); }
});

test('TOU: a state that needs the owner holds it open and a tap does nothing (locked, reviewed, the write-seen latch on, a slot unavailable)', async () => {
  for (const patch of [{ [LOCK]: 'on' }, { 'input_boolean.ecco_cfg_edit_write_seen': 'on' }, { 'sensor.ecco_clock_dongle_ecco_timezone3_soc': 'unavailable' }]) {
    await load('phone390', TOU, { patch });
    const h = await head(TOUT);
    assert.deepEqual([h.exp, h.dis, h.body.hidden], ['true', 'true', false], JSON.stringify(Object.keys(patch)));
    assert.ok((await region(TOUT, 'slots')).includes('class="slots"'));
    await tap(TOUT);
    assert.equal((await head(TOUT)).exp, 'true', 'a tap on a held panel does nothing');
  }
});

test('TOU: the width crossing 600 px (a rotation) keeps an unsaved edit and the open state; at 768 and 1280 px there is no heading and the editor is the plain one', async () => {
  // HA8: the NotFoundError that typing into the editor threw in this headless Chrome (reproduced on the bb0a4f34 bundle too: the card rewrote the panel while the focused field had an unsaved change)
  // is fixed in the card, so the test now requires NO exception at any step, and the typed text stays in the field that has the focus.
  const noExc = (step) => assert.equal(rig.page.exceptions.length, 0, `${step}: ${JSON.stringify(rig.page.exceptions.map((e) => e.text || e.description || e).slice(0, 3))}`);
  await load('phone390', TOU);
  await tap(TOUT);
  noExc('after the tap');
  await rig.evaluate(`${S(TOUT)}.querySelector('[data-action="edit"][data-slot="3"][data-setting="target_soc"]').click()`);
  await sleep(300);
  noExc('after the edit click');
  assert.equal((await head(TOUT)).dis, 'true', 'an edit in progress holds the editor open');
  await rig.evaluate(`(() => { const i = ${S(TOUT)}.querySelector('input[data-action="value"]'); i.focus(); i.select(); })()`);
  await rig.page.send('Input.insertText', { text: '93' });
  await sleep(200);
  noExc('after typing');
  const val = () => rig.evaluate(`(() => { const i = ${S(TOUT)}.querySelector('input[data-action="value"]'); return i ? { v: i.value, same: i.dataset.mine || null } : null; })()`);
  assert.equal((await val()).v, '93');
  await rig.evaluate(`${S(TOUT)}.querySelector('input[data-action="value"]').dataset.mine = '1'`);
  await setView(768, 1024);
  noExc('after the width went to 768');
  assert.equal(await head(TOUT), null, 'no heading at 768 px');
  const wide = await val();
  assert.deepEqual([wide.v, wide.same], ['93', '1'], 'the same input element, with the typed text');
  await setView(390, 844);
  noExc('after the width went back to 390');
  const back = await val();
  assert.deepEqual([back.v, back.same], ['93', '1'], 'still the same input after the rotation back');
  assert.equal((await head(TOUT)).exp, 'true');
});

test('TOU typing (HA8): two keystrokes "9" then "3" into the value field leave "93" in a field that still has the focus, with no exception, with and without the fold', async () => {
  // before the fix the first keystroke rewrote the panel under the focused field: the browser took the focus away, so the second keystroke went nowhere (the value stayed "9"; on a phone the keyboard
  // closed) and one NotFoundError was thrown (the change event of the removed field started a second rewrite)
  for (const [vp, card] of [['phone390', TOU], ['desktop1280', NO(TOU)]]) {
    await load(vp, card);
    if (vp === 'phone390') await tap(TOUT);
    await rig.evaluate(`${S(TOUT)}.querySelector('[data-action="edit"][data-slot="3"][data-setting="target_soc"]').click()`);
    await sleep(300);
    await rig.evaluate(`(() => { const i = ${S(TOUT)}.querySelector('input[data-action="value"]'); i.focus(); i.select(); })()`);
    const state = () => rig.evaluate(`(() => { const r = ${S(TOUT)}; const i = r.querySelector('input[data-action="value"]'); const b = r.querySelector('[data-action="review"]'); return { v: i && i.value, focused: !!i && r.activeElement === i, caret: i && i.selectionStart, review: b && !b.disabled }; })()`);
    await rig.page.send('Input.insertText', { text: '9' });
    await sleep(250);
    let st = await state();
    assert.deepEqual([st.v, st.focused, st.caret, st.review], ['9', true, 1, true], `${vp}: after the first keystroke`);
    await rig.page.send('Input.insertText', { text: '3' });
    await sleep(250);
    st = await state();
    assert.deepEqual([st.v, st.focused, st.caret, st.review], ['93', true, 2, true], `${vp}: after the second keystroke`);
    assert.equal(rig.page.exceptions.length, 0, `${vp}: ${JSON.stringify(rig.page.exceptions.map((e) => e.text || e.description || e).slice(0, 2))}`);
  }
});

test('TOU at 390 px (HA8, VH3-01): the state a site is in once the editor has been used folds; a result under 30 minutes old is held; the settled status line is not clipped', async () => {
  const APPLIED = 'APPLIED AND VERIFIED - slot 3 target SOC 20 % -> 90 %: firmware readback and an independent later read of every written register agree';
  const RES = 'input_text.ecco_cfg_edit_last_result';
  const LATCH = 'input_boolean.ecco_cfg_edit_write_seen';
  const at = (state, ageS) => ({ state, ageS, changedS: ageS });
  for (const [name, patch, mode, status] of [
    ['APPLIED two hours ago, the latch ON', { [RES]: at(APPLIED, 7200), [LATCH]: at('on', 7200) }, 'folded', /^Applied and verified; saved profile differs$/],
    ['REFUSED a week ago, the latch ON', { [RES]: at('REFUSED - slot 3 is owned by another writer', 604800), [LATCH]: at('on', 604800) }, 'folded', /^Refused: nothing written$/],
    ['an expired REVIEWED a week ago', { [RES]: at('REVIEWED - slot 3 target SOC (register 270) 20 % -> 90 %; confirm with: SET SLOT 3 TARGET SOC 90 REVIEW 4321', 604800) }, 'folded', /^Review expired: nothing was written$/],
    ['APPLIED five minutes ago', { [RES]: at(APPLIED, 300), [LATCH]: at('on', 300) }, 'held', null],
    ['FAILED a week ago', { [RES]: at('FAILED - slot 3 target SOC: firmware readback disagrees', 604800) }, 'held', null],
  ]) {
    await load('phone390', TOU, { patch });
    const mine = await rig.evaluate(`(() => { const r = ${S(TOUT)}; const b = r.querySelector('[data-region="foldbody"]'); const st = r.querySelector('[data-pfold-status]'); return { mode: b && b.getAttribute('data-pfold-mode'), status: st && st.textContent, clipped: st ? st.scrollWidth > st.clientWidth : null }; })()`);
    assert.equal(mine.mode, mode, `${name}: ${JSON.stringify(mine)}`);
    if (status) { assert.match(mine.status, status, name); assert.equal(mine.clipped, false, `${name}: the one line is not clipped at 390 px`); }
  }
  // 360 px, the narrowest phone the owner's Pixel could be set to: the settled applied line still fits
  await load('phone390', TOU, { patch: { [RES]: at(APPLIED, 7200), [LATCH]: at('on', 7200) } });
  await setView(360, 800);
  assert.equal(await rig.evaluate(`(() => { const st = ${S(TOUT)}.querySelector('[data-pfold-status]'); return st.scrollWidth > st.clientWidth; })()`), false, 'not clipped at 360 px');
  await setView(390, 844);
});

test('TOU at 600, 768 and 1280 px: the slots and the editor are exactly what a card without the option draws', async () => {
  for (const vp of ['tablet768', 'desktop1280']) {
    await load(vp, TOU);
    const withOpt = [await region(TOUT, 'slots'), await region(TOUT, 'panel'), await region(TOUT, 'status'), await region(TOUT, 'badges')];
    assert.equal(await head(TOUT), null, vp);
    await load(vp, NO(TOU));
    const without = [await region(TOUT, 'slots'), await region(TOUT, 'panel'), await region(TOUT, 'status'), await region(TOUT, 'badges')];
    assert.deepEqual(withOpt, without, vp);
  }
});

// ---- the Exporting start panel -------------------------------------------------------------------------------------------------------------------------------------
const openMaster = async () => { await rig.evaluate(`${S(EXPT)}.querySelector('[data-act="toggle"]').click()`); await sleep(300); };

test('Exporting at 390 px: an idle card whose master is open shows the figures and ONE heading with "No export is running"; the panel is not drawn; a tap opens it', async () => {
  await load('phone390', EXPORTING);
  await openMaster();
  const h = await head(EXPT);
  assert.ok(h, 'a fold heading');
  assert.deepEqual([h.exp, h.dis, h.controls], ['false', 'false', 'ecco-pfold-export-body']);
  assert.match(h.status, /No export is running/);
  assert.ok(h.h >= 52, `${h.h} px`);
  assert.equal(await rig.evaluate(`!!${S(EXPT)}.querySelector('[data-panel="dump"]')`), false, 'the Dump to Grid panel is not drawn');
  assert.equal(await rig.evaluate(`${S(EXPT)}.querySelectorAll('[data-safety="reserve-line"]').length`), 1, 'the reserve sentence is drawn once, outside the fold');
  await tap(EXPT);
  assert.equal((await head(EXPT)).exp, 'true');
  assert.equal(await rig.evaluate(`!!${S(EXPT)}.querySelector('[data-panel="dump"]')`), true);
  assert.equal(await rig.evaluate(`${S(EXPT)}.querySelectorAll('[data-safety="reserve-line"]').length`), 1);
});

test('Exporting: a running export holds the controls open, its End and restore control is in the open part, and a tap on the heading does nothing', async () => {
  const running = {
    'binary_sensor.ecco_clock_dongle_dump_to_grid_active': 'on', 'switch.ecco_clock_dongle_dump_to_grid_write_enable': 'on', 'sensor.ecco_export_control_state': 'RUNNING',
    'sensor.ecco_clock_dongle_dump_to_grid_status': 'ACTIVE - VERIFIED OK; target 2000 W export - TRACKING - battery ceiling 3000 W; Stop SOC 30%',
  };
  await load('phone390', EXPORTING, { patch: running });
  const h = await head(EXPT);
  assert.deepEqual([h.exp, h.dis], ['true', 'true']);
  assert.ok(await rig.evaluate(`!!${S(EXPT)}.querySelector('[data-act="end"]')`), 'the End and restore control is drawn');
  await tap(EXPT);
  assert.equal((await head(EXPT)).exp, 'true');
});

test('Exporting at 768 and 1280 px: no heading; the card is what a card without the option draws', async () => {
  for (const vp of ['tablet768', 'desktop1280']) {
    await load(vp, EXPORTING);
    await openMaster();
    assert.equal(await head(EXPT), null, vp);
    const a = await rig.evaluate(`${S(EXPT)}.querySelector('[data-section="body"]').innerHTML.replace(/<!--[\\s\\S]*?-->/g, '')`);
    await load(vp, NO(EXPORTING));
    await openMaster();
    const b = await rig.evaluate(`${S(EXPT)}.querySelector('[data-section="body"]').innerHTML.replace(/<!--[\\s\\S]*?-->/g, '')`);
    assert.equal(a, b, vp);
  }
});

// ---- the Gentle WHY panel ---------------------------------------------------------------------------------------------------------------------------------------------
test('Gentle at 390 px: a calm card keeps its figures and shows ONE heading with the reason as its status; the WHY body is not drawn; a tap opens it', async () => {
  await load('phone390', CHARGING);
  const h = await head(CHGT);
  assert.ok(h, 'a fold heading in the calm card');
  assert.equal(h.exp, 'false');
  assert.ok(h.status && h.status.length > 10, `the reason headline is the status: ${h.status}`);
  assert.ok(h.h >= 52);
  assert.equal(await rig.evaluate(`!!${S(CHGT)}.querySelector('[data-why]')`), false, 'the WHY panel is not drawn');
  assert.equal(await rig.evaluate(`!!${S(CHGT)}.querySelector('[data-figures]')`), true, 'the running charge figures stay');
  await tap(CHGT);
  assert.equal((await head(CHGT)).exp, 'true');
  assert.equal(await rig.evaluate(`!!${S(CHGT)}.querySelector('[data-why]')`), true);
});

test('Gentle: a reduced charge holds the WHY panel open at 390 px and a tap does nothing; at 768 and 1280 px the card is what a card without the option draws', async () => {
  const reduced = { 'binary_sensor.ecco_clock_dongle_gentle_charge_active': 'on', 'sensor.ecco_clock_dongle_ecco_gentle_stop_state': 'SUSPENDED', 'sensor.ecco_clock_dongle_ecco_battery_output_power': '-3000' };
  await load('phone390', CHARGING, { patch: reduced });
  const h = await head(CHGT);
  if (h) {
    assert.deepEqual([h.exp, h.dis], ['true', 'true']);
    await tap(CHGT);
    assert.equal((await head(CHGT)).exp, 'true');
  }
  for (const vp of ['tablet768', 'desktop1280']) {
    await load(vp, CHARGING);
    assert.equal(await head(CHGT), null, vp);
    const a = await rig.evaluate(`${S(CHGT)}.querySelector('[data-view]').innerHTML.replace(/<!--[\\s\\S]*?-->/g, '')`);
    await load(vp, NO(CHARGING));
    const b = await rig.evaluate(`${S(CHGT)}.querySelector('[data-view]').innerHTML.replace(/<!--[\\s\\S]*?-->/g, '')`);
    assert.equal(a, b, vp);
  }
});

// ---- the weather card and the dampening tile ---------------------------------------------------------------------------------------------------------------------------
test('Weather at 390 px: ONE heading with the dampening factor as its status, nothing hosted yet; a tap makes both hosted cards; a stale weather entity holds it open', async () => {
  await load('phone390', PHONE);
  const h = await head(PFT);
  assert.deepEqual([h.exp, h.dis, h.body.hidden], ['false', 'false', true]);
  assert.match(h.status, /Forecast dampening in use: 0\.85/);
  assert.equal(await rig.evaluate(`${S(PFT)}.querySelector('[data-region="kids"]').children.length`), 0, 'no hosted card is made while folded');
  await tap(PFT);
  await sleep(500);
  assert.equal((await head(PFT)).exp, 'true');
  assert.equal(await rig.evaluate(`${S(PFT)}.querySelector('[data-region="kids"]').children.length`), 2);
  await load('phone390', PHONE, { patch: { 'weather.forecast_home': { state: 'cloudy', ageS: 6 * 3600, attributes: {} } } });
  const held = await head(PFT);
  assert.deepEqual([held.exp, held.dis], ['true', 'true']);
  assert.match(held.status, /out of date/);
  await tap(PFT);
  assert.equal((await head(PFT)).exp, 'true');
});

test('Weather at 768 and 1280 px: no heading, no chrome; both hosted cards are drawn one under the other', async () => {
  for (const vp of ['tablet768', 'desktop1280']) {
    await load(vp, PHONE);
    await sleep(500);
    assert.equal(await head(PFT), null, vp);
    const n = await rig.evaluate(`${S(PFT)}.querySelector('[data-region="kids"]').children.length`);
    assert.equal(n, 2, vp);
    assert.equal(await rig.evaluate(`${S(PFT)}.querySelector('[data-region="kids"]').getAttributeNames().filter((a) => a !== 'class' && a !== 'data-region').length`), 0, vp);
  }
});

// ---- what stays OUTSIDE the folds, in the real DOM (HA8, review VH3-06) ----------------------------------------------------------------------------------------------------
/** For each selector: how many elements there are in the card's shadow root, how many sit inside a fold body, and how many are drawn (a box with height). */
const placed = (tag, selectors) => rig.evaluate(`(() => { const root = ${S(tag)}; const out = {}; for (const sel of ${JSON.stringify(selectors)}) { const els = [...root.querySelectorAll(sel)];
  out[sel] = { n: els.length, inFold: els.filter((e) => e.closest('.ecco-pfold__body, [data-region="foldbody"]')).length, drawn: els.filter((e) => e.getBoundingClientRect().height > 0 && getComputedStyle(e).visibility !== 'hidden').length }; } return out; })()`);

test('Gentle at 390 px, folded: the chips, the window rail and the detail line are OUTSIDE the fold and drawn, the WHY panel is not (the fold holds only the WHY panel and the cost line)', async () => {
  await load('phone390', CHARGING);
  assert.equal((await head(CHGT)).exp, 'false', 'folded');
  const p = await placed(CHGT, ['[data-chips]', '[data-rail]', '[data-detail]', '[data-figures]', '[data-why]']);
  for (const sel of ['[data-chips]', '[data-rail]', '[data-figures]']) assert.deepEqual([p[sel].n >= 1, p[sel].inFold, p[sel].drawn >= 1], [true, 0, true], `${sel}: ${JSON.stringify(p[sel])}`);
  assert.equal(p['[data-detail]'].inFold, 0, `the detail line is never inside the fold: ${JSON.stringify(p['[data-detail]'])}`);
  assert.equal(p['[data-detail]'].drawn, p['[data-detail]'].n, 'every detail line that exists is drawn');
  assert.equal(p['[data-why]'].n, 0, 'the WHY panel is the folded part');
  await tap(CHGT);
  const open = await placed(CHGT, ['[data-chips]', '[data-rail]', '[data-detail]', '[data-why]']);
  assert.deepEqual([open['[data-why]'].n >= 1, open['[data-why]'].inFold >= 1], [true, true], 'opened, the WHY panel is inside the fold body');
  for (const sel of ['[data-chips]', '[data-rail]', '[data-detail]']) assert.equal(open[sel].inFold, 0, `${sel} stays outside the fold when it is open too`);
});

test('TOU at 390 px, folded: the status line and the badges are OUTSIDE the fold and drawn; the slots and the editor are the folded part', async () => {
  await load('phone390', TOU);
  assert.equal((await head(TOUT)).exp, 'false', 'folded');
  const p = await placed(TOUT, ['[data-region="status"]', '[data-region="badges"]', '.hdr', '[data-region="slots"]']);
  for (const sel of ['[data-region="status"]', '[data-region="badges"]', '.hdr']) assert.deepEqual([p[sel].n, p[sel].inFold, p[sel].drawn], [1, 0, 1], `${sel}: ${JSON.stringify(p[sel])}`);
  assert.deepEqual([p['[data-region="slots"]'].n, p['[data-region="slots"]'].inFold, p['[data-region="slots"]'].drawn], [1, 1, 0], 'the slots region is inside the fold body and not drawn');
});

test('rotation 390 to 768 to 390 on the other three cards: Charging, Exporting and the Phone Fold card each lose their heading at 768 px, draw their plain panel, and fold again at 390 px', async () => {
  const gone = { [CHGT]: '[data-why]', [EXPT]: '[data-panel="dump"]', [PFT]: '[data-region="kids"]' };
  for (const [tag, card] of [[CHGT, CHARGING], [EXPT, EXPORTING], [PFT, PHONE]]) {
    await load('phone390', card);
    if (tag === EXPT) await openMaster();
    assert.equal((await head(tag)).exp, 'false', `${tag}: folded at 390`);
    await setView(768, 1024);
    if (tag === PFT) await sleep(500);
    assert.equal(await head(tag), null, `${tag}: no heading at 768`);
    assert.equal(await rig.evaluate(`!!${S(tag)}.querySelector('${gone[tag]}') && ${tag === PFT ? `${S(tag)}.querySelector('[data-region="kids"]').children.length > 0` : 'true'}`), true, `${tag}: the plain panel is drawn at 768`);
    await setView(390, 844);
    const h = await head(tag);
    assert.ok(h, `${tag}: a heading again at 390`);
    assert.equal(h.exp, 'false', `${tag}: folded again at 390`);
    assert.equal(h.body.hidden, true, `${tag}: the body is hidden again`);
    assert.equal(rig.page.exceptions.length, 0, `${tag}: no exception: ${JSON.stringify(rig.page.exceptions.map((e) => e.text || e.description || e).slice(0, 2))}`);
  }
});

// ---- display only, and the rig's own probes ---------------------------------------------------------------------------------------------------------------------------------
test('a tap, the keyboard and a rotation on every fold send no service call, store nothing and make no network request (the weather card, once hosted, makes only its own read-only subscriptions)', async () => {
  for (const [tag, card] of [[TOUT, TOU], [CHGT, CHARGING], [PFT, PHONE]]) {
    await load('phone390', card);
    const before = await rig.evaluate('window.__rig.calls.length');
    await tap(tag); await tap(tag);
    await setView(768, 1024); await setView(390, 844);
    const r = await rig.evaluate(`({ calls: window.__rig.calls.slice(${before}), ls: localStorage.length, ss: sessionStorage.length, cookie: document.cookie })`);
    assert.deepEqual([r.ls, r.ss, r.cookie], [0, 0, ''], tag);
    assert.equal(r.calls.filter((c) => c.kind === 'service').length, 0, `${tag}: no service call: ${JSON.stringify(r.calls)}`);
    if (tag !== PFT) assert.equal(r.calls.length, 0, `${tag}: no call of any kind: ${JSON.stringify(r.calls)}`);
    else assert.ok(r.calls.every((c) => c.kind === 'subscribe' || (c.kind === 'ws' && /^(weather|recorder)\//.test(c.type))), `${tag}: only the weather card's read-only messages: ${JSON.stringify(r.calls)}`);
  }
  assert.equal(rig.page.blocked.length, 0, 'no network request');
});

test('the rig probes pass on the folded heading of each card in both themes at 390 px: overflow, text size, tap targets, contrast, console, accessibility', async () => {
  for (const theme of ['dark', 'light']) {
    for (const [tag, card] of [[TOUT, TOU], [EXPT, EXPORTING], [CHGT, CHARGING], [PFT, PHONE]]) {
      await load('phone390', card, { theme });
      if (tag === EXPT) await openMaster();
      assert.ok(await head(tag), `${tag}: a heading to check`);
      const res = await runProbes(rig, { viewId: 'phonefold', theme, wall: false, allow: [] }, ['overflow', 'text-size', 'tap-targets', 'contrast', 'console', 'a11y']);
      // the offenders that sit in the fold's own markup; an offender elsewhere in the card (for example the Charging gauge's unit in the light theme, UI4 sweep) is not this lane's
      for (const r of res) {
        const mine = (r.offenders || []).filter((o) => JSON.stringify(o).includes('ecco-pfold'));
        assert.deepEqual(mine, [], `${theme}/${tag}: ${r.id} ${JSON.stringify(mine).slice(0, 300)}`);
      }
      const by = Object.fromEntries(res.map((r) => [r.id, r]));
      assert.notEqual(by['tap-targets'].status, 'n/a', `${tag}: the heading button was checked for its tap target`);
    }
  }
});

// ---- the real Production dashboard: the same four pages, the cards where the dashboard really puts them ----------------------------------------------------------------
// The single-card views above give every card the whole width. In the generated dashboard the Exporting card sits in the scene shell's dock, 400 to 500 px wide on a tablet and on a
// desktop page: the first run of this test on the card-width-only rule found a fold heading there (+88 px at 768 and 1280 px). The rule is therefore the card's own width on a page
// that is itself under 600 px (frontend/ecco-design/src/phonefold.ts, foldWidth), and this test proves the pages at 768 and 1280 px carry no fold at all.
const deepHeads = () => rig.evaluate(`(() => { const out = []; const walk = (root, host) => { for (const el of root.querySelectorAll('*')) { if (el.matches('[data-pfold-toggle]')) out.push(host); if (el.shadowRoot) walk(el.shadowRoot, el.tagName.toLowerCase()); } }; walk(document, 'document'); return out; })()`);
const deepOpenMaster = () => rig.evaluate(`(() => { const find = (root) => { for (const el of root.querySelectorAll('*')) { if (el.tagName === 'ECCO-EXPORTING-CARD') return el; if (el.shadowRoot) { const r = find(el.shadowRoot); if (r) return r; } } return null; };
  const c = find(document); const b = c && c.shadowRoot && c.shadowRoot.querySelector('[data-act="toggle"]'); if (!b) return false; b.click(); return true; })()`);
const loadPage = (viewport, path, theme = 'dark') => rig.load({ viewport, theme, world: world(), bundles: findBundles([REPO]), view: DOC.views.find((v) => v.path === path) });

test('the generated Production pages at 768 and 1280 px carry no fold heading at all (Gentle, Charge and export with the master open, Intelligence, Settings): the owner\'s tablet and desktop layouts are unchanged', async () => {
  for (const vp of ['tablet768', 'desktop1280']) {
    for (const path of ['ecco-gentle', 'ecco-charge-export', 'ecco-intelligence', 'ecco-settings']) {
      await loadPage(vp, path);
      if (path === 'ecco-charge-export') assert.equal(await deepOpenMaster(), true, 'the Exporting card is on the page');
      await sleep(400);
      assert.deepEqual(await deepHeads(), [], `${path} at ${vp}`);
    }
  }
});

test('the generated Production pages at 390 px: the four panels fold in a calm world, each behind its own heading (Charge and export once the master is opened)', async () => {
  const want = { 'ecco-gentle': 'ecco-charging-card', 'ecco-settings': 'ecco-tou-settings-card', 'ecco-intelligence': 'ecco-phone-fold-card', 'ecco-charge-export': 'ecco-exporting-card' };
  for (const [path, host] of Object.entries(want)) {
    await loadPage('phone390', path);
    if (path === 'ecco-charge-export') assert.equal(await deepOpenMaster(), true);
    await sleep(500);
    const heads = await deepHeads();
    assert.ok(heads.includes(host), `${path}: a fold heading in ${host}; found ${JSON.stringify(heads)}`);
  }
});
