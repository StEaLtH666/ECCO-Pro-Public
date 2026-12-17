// UIFIX (round 3; owner direction 4, coordinator decision D2): the always-visible STOP GRID CHARGING is a compact bar at rest and the full region as soon as something is open.
// What these tests prove (each fails on the release candidate 419a49e, where the model had no `mode`, the frame no `data-f4mode` and the stylesheet no compact form):
//   the MODE: rest only when the region is visible just because it is always on and the button can be pressed; open for every charge, export, recovery, stop in progress, owed stop,
//   unreadable charging flag and for a button that is not available (its refusal text keeps the whole region);
//   the markup of the button never changes with the mode (a press or a focus survives the change), the text is complete in both modes, a never-pressed (unknown) button still works at rest;
//   the stylesheet keeps the 56 px emergency button, the 12 px caption and the label of the group, and spans the strip at every width (the 768 px orb-column defect).
import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, IDS, NOW, pack, getter } from './helpers.mjs';
import { installRegionDom } from './fakedom2.mjs';
import { actTarget } from './fakedom.mjs';

installRegionDom();
const mod = await import('../ecco-status-strip-card.js?uifix');
const ALWAYS = { ...CFG, f4_always: true };
const model = (over = {}, cfg = ALWAYS) => card.deriveStatus(cfg, getter(pack(over)), NOW, { timeZone: 'UTC' });

test('MODE: rest only when the region is visible just because it is always on and the button can be pressed', () => {
  for (const b of ['unknown', '2026-12-12T19:00:00+00:00']) {
    const m = model({ f4_button: b });
    assert.equal(m.f4.visible, true, b);
    assert.equal(m.f4.mode, 'rest', `a never-pressed (unknown) or an earlier-pressed button at rest: ${b}`);
    assert.equal(m.f4.enabled, true);
  }
  const notAlways = model({ f4_button: 'unknown' }, CFG);
  assert.equal(notAlways.f4.visible, false, 'not configured always-on: hidden at rest, as before');
});

test('MODE: every open obligation, a recovery, a stop in progress, an unreadable charging flag and an unavailable button give the open region', () => {
  const open = {
    'recovery latch': { recovery_latch: 'on' }, 'recovery latch unreadable': { recovery_latch: 'unknown' }, 'Gentle running': { gentle_active: 'on' }, 'Free Power running': { free_power_active: 'on' },
    'Dump to Grid running': { dump_active: 'on' }, 'safety timer armed': { deadman_armed: 'on' }, 'planned stop owed': { planned_stop_owed: 'on' }, 'stop in progress': { f4_state: 'PENDING' },
    'stop not confirmed': { f4_state: 'UNCONFIRMED' }, 'Gentle flag unreadable': { gentle_active: 'unavailable' }, 'Free Power flag unreadable': { free_power_active: 'unknown' },
    'safety timer flag unreadable': { deadman_armed: 'unavailable' }, 'button unavailable (refusal text)': { f4_button: 'unavailable' }, 'button missing': { f4_button: null },
  };
  for (const [name, over] of Object.entries(open)) {
    const m = model({ f4_button: 'unknown', ...over });
    assert.equal(m.f4.visible, true, name);
    assert.equal(m.f4.mode, 'open', name);
  }
  // not configured always-on: the same obligations still show the region, in the open form
  const g = model({ gentle_active: 'on', f4_button: 'unknown' }, CFG);
  assert.equal(g.f4.visible, true);
  assert.equal(g.f4.mode, 'open');
});

test('MARKUP: the frame carries the mode after the live attributes; the button markup is the same in both modes and the text is complete in both', () => {
  const rest = card.renderStatus(model({ f4_button: 'unknown' }));
  const open = card.renderStatus(model({ f4_button: 'unknown', gentle_active: 'on' }));
  assert.match(rest, /role="status" aria-live="polite" data-f4mode="rest">/);
  assert.match(open, /role="status" aria-live="polite" data-f4mode="open">/);
  const btn = (h) => h.match(/<button class="ecco-btn ecco-btn--emergency"[^>]*>STOP GRID CHARGING<\/button>/)[0];
  assert.equal(btn(rest), btn(open), 'the same button markup, so a mode change never replaces the pressed or focused button');
  assert.equal(card.renderF4Button(model({ f4_button: 'unknown' }).f4), card.renderF4Button(model({ f4_button: 'unknown', gentle_active: 'on' }).f4));
  for (const h of [rest, open]) {
    assert.match(h, /It stops grid charging only; it changes nothing else\./);
    assert.match(h, /No stop in progress\./);
    assert.match(h, /aria-label="Emergency stop"/);
    assert.match(h, /<p class="ecco-emergency__label">Emergency stop<\/p>/, 'the eyebrow stays in the markup (hidden by the stylesheet at rest), so no text is removed');
  }
  assert.match(rest, /Always available\./);
  const stopped = card.renderStatus(model({ recovery_latch: 'on', f4_button: 'unknown' }));
  assert.match(stopped, /data-level="critical" role="alert" data-f4mode="open">/, 'the stopped strip keeps the pinned data-level then role order');
  const off = card.renderStatus(model({ f4_button: 'unavailable' }));
  assert.match(off, /data-f4mode="open"/);
  assert.match(off, /inverter display/, 'the refusal text is in the open region');
  assert.match(off, /disabled aria-disabled="true"/);
});

const makeCard = (over = {}, cfg = ALWAYS) => {
  const el = new mod.EccoStatusStripCard();
  el.connectedCallback();
  const calls = [];
  el._now = () => NOW;
  el.setConfig(cfg);
  el.hass = { states: pack(over), config: { time_zone: 'UTC' }, themes: { darkMode: true }, callService: (d, s, data) => calls.push([d, s, data]) };
  return { el, calls, root: el.shadowRoot };
};

test('REGION PATH: rest to open to rest changes the frame attribute and never rewrites the button region; a trusted press at rest sends one button.press for an unknown button', () => {
  const { el, root, calls } = makeCard({ f4_button: 'unknown' });
  assert.equal(root.regions.frame.attrs['data-f4mode'], 'rest');
  assert.equal(root.regions.f4.hidden, false, 'always on: visible at rest');
  const btnNode = root.regions.f4btn.id;
  const btnWrites = root.regions.f4btn.writes;
  el.hass = { ...el.hass, states: pack({ f4_button: 'unknown', gentle_active: 'on' }) };
  assert.equal(root.regions.frame.attrs['data-f4mode'], 'open');
  assert.equal(root.regions.f4btn.id, btnNode);
  assert.equal(root.regions.f4btn.writes, btnWrites, 'the button region is not rewritten when the region opens');
  el.hass = { ...el.hass, states: pack({ f4_button: 'unknown' }) };
  assert.equal(root.regions.frame.attrs['data-f4mode'], 'rest');
  assert.equal(root.regions.f4btn.writes, btnWrites, 'nor when it returns to rest');
  root.click(actTarget('f4'), true);
  assert.deepEqual(calls, [['button', 'press', { entity_id: IDS.f4_button }]], 'a never-pressed (unknown) button still works at rest (UI-01)');
  const untrusted = makeCard({ f4_button: 'unknown' });
  untrusted.root.click(actTarget('f4'), false);
  assert.equal(untrusted.calls.length, 0, 'an untrusted click sends nothing');
  el.disconnectedCallback();
});

test('STYLE: the compact bar keeps the 56 px button, the 12 px caption and the red region; it spans the strip at every width; the phone puts the chips under the text', () => {
  const css = card.STYLE;
  assert.match(css, /--ecco-tap-lg: 56px/);
  assert.match(css, /\.ecco-btn--emergency \{\s*min-height: var\(--ecco-tap-lg\);/, 'the design rule of the 56 px emergency button is untouched');
  const own = css.slice(css.indexOf('/* UIFIX (round 3; owner direction 4'));
  assert.ok(own.length > 500, 'the UIFIX block is present');
  const emergencyRules = own.split('}').filter((r) => /ecco-emergency|btn--emergency/.test(r.split('{')[0] || ''));
  assert.ok(emergencyRules.length >= 5, 'the emergency rules of the block are found');
  assert.doesNotMatch(emergencyRules.join('}'), /(?:min-)?height\s*:\s*(?:[0-9]|[1-4][0-9]|5[0-5])px/, 'no emergency rule of the block lowers a height below 56 px (the chips are not controls)');
  assert.match(own, /\[data-f4mode="rest"\] \.ecco-emergency\{[^}]*grid-template-columns:minmax\(0,1fr\) auto/);
  assert.match(own, /\[data-f4mode="rest"\] \.ecco-emergency__why\{font-size:var\(--ecco-fs-caption\)/, '12 px caption, never smaller');
  assert.match(own, /\[data-f4mode="rest"\] \.ecco-emergency__label\{display:none\}/);
  assert.doesNotMatch(own, /\.ecco-emergency__why\{[^}]*display:none/, 'the sentence and the refusal text are never hidden');
  assert.match(own, /\.ecco-scope \.ecco-strip--calm \.ecco-emergency,\.ecco-scope \.ecco-strip\[data-f4mode="rest"\] \.ecco-emergency\{grid-column:1\/-1\}/, 'the region spans a calm strip and the compact bar (it used to land in the orb column of a calm strip from 640 px)');
  assert.doesNotMatch(own, /\.ecco-scope \.ecco-strip \.ecco-emergency\{grid-column:1\/-1\}/, 'an open region of a busy strip keeps the design third column from 640 px (UIFIX first spanned every strip, which made a running strip 110 px taller at 768 px)');
  assert.match(own, /@container \(min-width: 640px\) and \(max-width: 859px\)\{\s*\.ecco-scope \.ecco-strip--calm\[data-f4mode="open"\]/, 'the two-column open form is for a region that spans the row');
  assert.match(own, /\.ecco-scope \.ecco-strip\[data-f4mode="rest"\]\{grid-template-columns:auto minmax\(0,1fr\)\}/, 'a busy strip at rest (a notice or an alert) has two columns too, so the row-1 text does not lose 330 px to an empty third column');
  assert.match(own, /@container \(min-width: 860px\)\{[^@]*\.ecco-strip\[data-f4mode\]\{grid-template-columns:auto minmax\(0,1fr\) minmax\(320px,400px\)[^@]*\.ecco-strip\[data-f4mode\] \.ecco-emergency\{grid-column:3;grid-row:1\}/, 'from 860 px every state is one row with the region as the third column (the selectors out-rank the rest-mode rules above)');
  assert.match(own, /@container \(max-width: 639px\)\{[^@]*\.ecco-strip__body\{display:contents\}[^@]*\.ecco-strip__chips\{grid-column:1\/-1/);
  assert.doesNotMatch(own, /#[0-9a-fA-F]{3,8}\b|rgba?\(/, 'tokens only: no raw colour');
});
