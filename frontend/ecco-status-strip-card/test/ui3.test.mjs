// UI3 round 1: the restyled strip. Grid outage honesty (owner direction 14 Dec 2026, item 1), the emergency control, the region path
// of the element (no rebuild on an unrelated push, the pressed button is never replaced), the Production wording lint, the design region.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { card, derive, IDS, CFG, NOW, pack, cardDir, getter } from './helpers.mjs';
import { installRegionDom } from './fakedom2.mjs';
import { actTarget } from './fakedom.mjs';
import { productionViolations } from '../../ecco-design/src/wording.ts';

const GRID = 'binary_sensor.example_grid_connected';
const CFG_GRID = { ...CFG, entities: { ...IDS, grid_connected: GRID } };
const withGrid = (state, over = {}) => {
  const st = pack(over);
  if (state !== null) st[GRID] = { state, attributes: {} };
  return card.deriveStatus(CFG_GRID, getter(st), NOW, { timeZone: 'UTC' });
};

test('grid_connected is a known optional key and not a required one', () => {
  assert.ok(card.ENTITY_KEYS.includes('grid_connected'));
  assert.deepEqual(card.REQUIRED_KEYS, ['recovery_latch', 'f4_button']);
  assert.equal(card.validateConfig(CFG_GRID).ok, true);
  assert.equal(card.validateConfig({ ...CFG, entities: { ...IDS, grid_connected: 'nonsense' } }).ok, false);
});

test('GRID OUTAGE only when the flag reads exactly off (owner direction 14 Dec 2026, item 1)', () => {
  const out = withGrid('off');
  assert.equal(out.grid, 'outage');
  assert.equal(out.level, 'attention');
  assert.equal(out.headline, 'Grid outage: the mains supply is lost.');
  assert.equal(out.chips.some((c) => /GRID OUTAGE/.test(c.text)), false, 'said once: the headline carries it');
  // everything else is NOT an outage claim: connected, unknown, unavailable, missing, any other word
  assert.equal(withGrid('on').grid, 'connected');
  for (const s of ['unknown', 'unavailable', null, 'maybe', '', 'OFF']) {
    const m = withGrid(s);
    assert.equal(m.grid, 'unknown', String(s));
    assert.notEqual(m.headline, 'Grid outage: the mains supply is lost.', String(s));
    assert.equal(m.level, 'ok', `${s}: an unreadable flag alone does not change the level`);
    assert.ok(m.chips.some((c) => c.text === 'Grid power unknown'), `${s}: said as unknown`);
    assert.ok(!m.chips.some((c) => /OUTAGE/i.test(c.text)), `${s}: no outage chip`);
  }
  assert.equal(derive().grid, 'unset', 'not configured: nothing is said');
  assert.ok(!derive().chips.some((c) => /Grid|OUTAGE/.test(c.text)));
});

test('an outage never hides a stop: the latch and an F4 stop in progress still win the headline, and the chip names the outage', () => {
  const m = withGrid('off', { recovery_latch: 'on' });
  assert.equal(m.level, 'critical');
  assert.notEqual(m.headline, 'Grid outage: the mains supply is lost.');
  assert.ok(m.chips.some((c) => c.text === 'GRID OUTAGE: mains supply lost'));
  const h = withGrid('off', { gentle_active: 'on', f4_button: 'x' });
  assert.equal(h.level, 'active', 'a running lease is still the headline');
  assert.ok(h.chips.some((c) => /GRID OUTAGE/.test(c.text)));
});

test('the emergency control: 56 px emergency button inside its own bordered region, always when f4_always, never beside another button', () => {
  assert.match(card.STYLE, /--ecco-tap-lg: 56px/);
  assert.match(card.STYLE, /\.ecco-btn--emergency \{\s*min-height: var\(--ecco-tap-lg\);/);
  assert.match(card.STYLE, /\.ecco-emergency \{[^}]*border: 1px solid var\(--ecco-alert-line\)/);
  const m = card.deriveStatus({ ...CFG, f4_always: true }, getter(pack({ f4_button: 'unknown' })), NOW, { timeZone: 'UTC' });
  const h = card.renderStatus(m);
  assert.match(h, /<button class="ecco-btn ecco-btn--emergency" type="button" data-act="f4">STOP GRID CHARGING<\/button>/);
  assert.equal((h.match(/<button/g) || []).length, 1);
  assert.match(h, /A recovery|Always available/);
  assert.match(h, /aria-label="Emergency stop"/);
});

test('the wording of every text the strip prints is clean Production wording (UI_SPEC 5.3 and 6.4)', () => {
  const texts = new Set([...Object.values(card.BLOCKER_TEXT), ...Object.values(card.INHIBIT_TEXT), ...Object.values(card.BASIS_TEXT)]);
  for (const [, l] of card.WATCHED_INPUTS) texts.add(`ECCO cannot read ${l}, so it cannot say that all is clear.`);
  const scenes = [{}, { recovery_latch: 'on' }, { recovery_latch: 'unknown' }, { f4_state: 'UNCONFIRMED', f4_button: 'x' }, { f4_state: 'PENDING', f4_button: 'x' }, { alert_active: 'on' },
    { baseline_tick_overdue: 'on' }, { gentle_active: 'on', f4_button: 'x' }, { free_power_active: 'on' }, { dump_active: 'on' }, { planned_stop_owed: 'on' }, { start_inhibit: 'SKIP_TONIGHT' },
    { plan_export_hold: { state: 'held', attributes: { held_by: ['Hold battery'] } } }, { readiness: 'NOT_READY', readiness_blockers: 'PROFILE_NOT_VALID' }, { readiness: 'ATTENDED_READY' },
    { deadman_armed: 'on' }, { alert_active: 'unknown' }];
  for (const s of scenes) {
    for (const g of [null, 'on', 'off', 'unknown']) {
      const m = withGrid(g, s);
      for (const t of [m.headline, m.detail, m.tonight.readinessText, ...m.chips.map((c) => c.text), ...m.notes, m.f4.why, m.f4.disabledText, m.f4.stateText]) if (t) texts.add(t);
    }
  }
  for (const t of ['Stop sent. Waiting for the dongle to confirm.', 'Emergency stop', 'STOP GRID CHARGING']) texts.add(t);
  const bad = [];
  for (const t of texts) { const v = productionViolations(t); if (v.length) bad.push([t, v.map((x) => `${x.rule}:${x.match}`)]); }
  assert.deepEqual(bad, []);
  assert.ok(texts.size > 60, 'a real sample');
});

// ---- the element's region path (a DOM with querySelector, as every real browser has) ----
const dom = installRegionDom();
const mod = await import('../ecco-status-strip-card.js?regions');
const makeCard = (over = {}, cfg = CFG, now = NOW) => {
  const el = new mod.EccoStatusStripCard();
  el.connectedCallback();
  const calls = [];
  el._now = () => now;
  el.setConfig(cfg);
  const states = pack(over);
  el.hass = { states, config: { time_zone: 'UTC' }, themes: { darkMode: true }, callService: (d, s, data) => calls.push([d, s, data]) };
  return { el, calls, root: el.shadowRoot, states };
};

test('region path: the skeleton is built once; a calm strip writes the orb and the body and keeps the emergency region hidden', () => {
  const { el, root } = makeCard();
  assert.ok(root._skeleton.includes('data-region="frame"'), 'the skeleton stands (the earlier two writes were the two configuration messages)');
  const builds = root.builds;
  el.hass = { ...el.hass, states: { ...el.hass.states, [IDS.auto_status]: { state: 'Waiting.', attributes: {} } } };
  assert.equal(root.builds, builds, 'a later render never rebuilds the skeleton');
  assert.equal(root.regions.f4.hidden, true);
  assert.equal(root.regions.f4btn.innerHTML, '');
  assert.match(root.regions.body.innerHTML, /All clear/);
  assert.match(root.regions.frame.attrs.class, /ecco-t-ok ecco-strip--calm/);
  assert.equal(root.regions.frame.attrs.role, 'status');
  assert.equal(root.regions.frame.attrs['aria-live'], 'polite');
  el.disconnectedCallback();
});

test('region path: 100 pushes of unrelated entities cause 0 renders and 0 writes', () => {
  const { el, root, states } = makeCard();
  const before = el.renderCount;
  const writes = Object.values(root.regions).map((r) => r.writes);
  const builds = root.builds;
  for (let i = 0; i < 100; i += 1) el.hass = { ...el.hass, states: { ...states, [`sensor.unrelated_${i}`]: { state: String(i), attributes: {} } } };
  assert.equal(el.renderCount, before, 'no render');
  assert.deepEqual(Object.values(root.regions).map((r) => r.writes), writes, 'no region written');
  assert.equal(root.builds, builds);
});

test('region path: a change of one configured entity writes only the regions whose markup changed', () => {
  const { el, root, states } = makeCard({ gentle_active: 'on', f4_button: 'unknown' });
  const btn = root.regions.f4btn;
  const btnWrites = btn.writes;
  const f4id = btn.id;
  // the headline changes (an alert arrives): the body is rewritten, the frame class stays, the emergency BUTTON node is untouched
  el.hass = { ...el.hass, states: { ...states, [IDS.auto_status]: { state: 'Charging at 60 A.', attributes: {} } } };
  assert.match(root.regions.body.innerHTML, /Charging at 60 A\./);
  assert.equal(root.regions.f4btn.writes, btnWrites, 'the button region was not rewritten');
  assert.equal(root.regions.f4btn.id, f4id, 'the same node');
  assert.equal(root.regions.f4btn.innerHTML.includes('data-act="f4"'), true);
});

test('region path: pressing F4 adds the pending note WITHOUT replacing the button that holds the focus', () => {
  const { el, root, calls } = makeCard({ gentle_active: 'on', f4_button: '2026-12-12T19:00:00+00:00' });
  const btnWrites = root.regions.f4btn.writes;
  const textWrites = root.regions.f4text.writes;
  root.click(actTarget('f4'), true);
  assert.equal(calls.length, 1);
  assert.equal(root.regions.f4btn.writes, btnWrites, 'the button region is not rewritten by a press');
  assert.equal(root.regions.f4text.writes, textWrites + 1, 'only the text region carries the note');
  assert.match(root.regions.f4text.innerHTML, /Stop sent\./);
  el.disconnectedCallback();
});

test('region path: the stopped strip is an alert; the emergency region shows with its button and hides again when nothing is open', () => {
  const { el, root, states } = makeCard({ recovery_latch: 'on', f4_button: 'unknown' });
  assert.equal(root.regions.frame.attrs.role, 'alert');
  assert.equal('aria-live' in root.regions.frame.attrs, false);
  assert.match(root.regions.frame.attrs.class, /ecco-strip--loud/);
  assert.equal(root.regions.f4.hidden, false);
  assert.match(root.regions.f4btn.innerHTML, /STOP GRID CHARGING/);
  el.hass = { ...el.hass, states: pack({ f4_button: 'unknown' }) };
  assert.equal(root.regions.frame.attrs.role, 'status');
  assert.equal(root.regions.f4.hidden, true);
  assert.equal(root.regions.f4btn.innerHTML, '');
  el.disconnectedCallback();
});

test('region path: a new wall-clock minute re-renders (the window words move on) and a theme change re-renders', () => {
  let now = NOW;
  const { el, root, states } = makeCard();
  el._now = () => now;
  const n = el.renderCount;
  el.hass = { ...el.hass, states: { ...states } };
  assert.equal(el.renderCount, n, 'same minute, same objects: no render');
  now += 61000;
  el.hass = { ...el.hass, states: { ...states } };
  assert.equal(el.renderCount, n + 1, 'a new minute renders once');
  el.hass = { ...el.hass, themes: { darkMode: false } };
  assert.equal(el.getAttribute('data-ecco-theme'), 'light', 'a flat strip follows the Home Assistant theme');
  assert.equal(el.renderCount, n + 2);
  void root;
});

test('look attributes: theme, surface, motion and perf are set on the host and only written when they changed; scene and dock are always dark', () => {
  const { el } = makeCard();
  assert.equal(el.getAttribute('data-ecco-theme'), 'dark');
  assert.equal(el.getAttribute('data-surface'), 'flat');
  assert.equal(el.getAttribute('data-ecco-motion'), null);
  el.setConfig({ ...CFG, theme: 'light', motion: 'off', perf: 'low' });
  el.hass = { ...el.hass };
  assert.equal(el.getAttribute('data-ecco-theme'), 'light');
  assert.equal(el.getAttribute('data-ecco-motion'), 'off');
  assert.equal(el.getAttribute('data-ecco-perf'), 'low');
  el.setConfig({ ...CFG, theme: 'light', surface: 'scene' });
  assert.equal(el.getAttribute('data-ecco-theme'), 'dark', 'a scene surface is always dark');
  assert.equal(el.getAttribute('data-ecco-motion'), null, 'removed again');
  assert.equal(card.validateConfig({ ...CFG, theme: 'blue' }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, surface: 'x' }).ok, false);
});

test('the design region: the card carries the specification stylesheets exactly (the sync tool checks it) and the markers keep their places', () => {
  const src = readFileSync(path.join(cardDir, 'ecco-status-strip-card.js'), 'utf8');
  assert.equal((src.match(/^\/\/ <ecco-design:begin>$/gm) || []).length, 1);
  assert.equal((src.match(/^\/\/ <ecco-design:end>$/gm) || []).length, 1);
  assert.match(src, /^\/\/ 5\. renderers \(pure: they return strings\)$/m, 'lane A cuts the file at this banner');
  assert.match(src, /^\/\/ 6\. the custom element$/m, 'lane G cuts the file at this heading');
  assert.ok(src.indexOf('<ecco-design:begin>') > src.indexOf('// 5. renderers'), 'the stylesheet sits after the cut of lane A: the charging bundle does not carry it');
});

test('the strip frame sits inside its own container: the design stylesheet\'s narrow layout (a container query on the strip) needs a container ABOVE the strip, never the strip itself', () => {
  // a render of the Overview at 390 px showed the three-column grid squeezed into a phone: the query never matched because nothing above the strip was a container
  assert.match(card.STYLE, /\.ecco-scope\{display:block;container-type:inline-size\}/);
  assert.match(card.STYLE, /@container \(max-width: 639px\) \{\s*\.ecco-strip,\s*\.ecco-strip--calm \{\s*grid-template-columns: auto minmax\(0, 1fr\);/);
  assert.match(card.renderStatus(derive()), /^<div class="ecco-scope"><div class="ecco-strip /);
});

test('UI3 render-rig findings: the emergency button keeps its dark on-solid text (the design reset is more specific than the component class) and the orb states its flat accent colour', () => {
  assert.match(card.STYLE, /\.ecco-scope \.ecco-btn--emergency\{color:var\(--ecco-on-solid\)\}/);
  assert.match(card.STYLE, /\.ecco-scope \.ecco-orb\{background-color:var\(--ecco-a\)\}/);
  // the rule sits after the design region, so it also wins on source order for equal specificity
  assert.ok(card.STYLE.lastIndexOf('.ecco-scope .ecco-btn--emergency{') > card.STYLE.lastIndexOf('.ecco-btn--emergency {'));
});
