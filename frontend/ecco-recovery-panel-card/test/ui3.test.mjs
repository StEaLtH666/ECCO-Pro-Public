// UI3: the emergency button of the Recovery panel is the 56 px emergency control (UI_SPEC I11: 44 px taps, 56 px for the emergency button).
// The render rig measured 48 px on the release candidate (lane F, section 2): the one STOP GRID CHARGING of the Geek dashboard now matches the strip's.
import test from 'node:test';
import assert from 'node:assert/strict';
import { card } from './helpers.mjs';

test('STOP GRID CHARGING on the Recovery panel is at least 56 px high', () => {
  const m = /button\.f4btn\{[^}]*min-height:(\d+)px/.exec(card.STYLE);
  assert.ok(m, 'the f4 button rule is in the stylesheet');
  assert.ok(Number(m[1]) >= 56, `min-height ${m[1]} px`);
});

test('every other control of the panel keeps at least the 44 px tap target', () => {
  for (const cls of ['act', 'go', 'no']) {
    const m = new RegExp(`button\\.${cls}\\{[^}]*min-height:(\\d+)px`).exec(card.STYLE);
    assert.ok(m && Number(m[1]) >= 44, `${cls}: ${m && m[1]}`);
  }
});

// ---- the design package restyle (UI_SPEC 4.3 and 3.8): folds, order, tokens, strings ----
import { derive, HOLD, RECOVERED } from './helpers.mjs';
const html = (over, ui) => card.renderPanel(derive(over), ui);
const part = (h, name) => { const i = h.indexOf(`data-part="${name}"`); return i < 0 ? '' : h.slice(i, i + 4500); };

test('the generated design region is present, ASCII, and the card has no Home Assistant variable and no raw colour of its own', () => {
  assert.match(card.STYLE, /--ecco-ok-ink:/);
  assert.match(card.STYLE, /\.ecco-emergency \{/);
  assert.match(card.STYLE, /^[\x09\x0a\x20-\x7e]*$/);
  assert.doesNotMatch(card.STYLE, /--primary-text-color|--card-background-color|--ha-card-background/);
});

test('the order is: state and the F4 region, then the recovery controls, then the folded record, journal, readiness and saved profile', () => {
  const h = html();
  const at = (k) => h.indexOf(`data-part="${k}"`);
  for (const [a, b] of [['emergency', 'controls'], ['controls', 'record'], ['record', 'journal'], ['journal', 'readiness'], ['readiness', 'profile']]) assert.ok(at(a) > 0 && at(a) < at(b), `${a} before ${b}`);
  assert.match(h, /<div class="ecco-scope"><div class="ecco-card card ecco-t-ok" data-level="clear" data-surface="flat">/);
});

test('the four folds are closed on a calm panel and open by themselves on a latch, a held-back item or an unresolved fault; a fold the user set keeps its state', () => {
  const calm = html();
  for (const k of ['record', 'journal', 'readiness']) assert.doesNotMatch(calm.slice(calm.indexOf(`data-part="${k}"`) - 40, calm.indexOf(`data-part="${k}"`) + 60), / open>/, `${k} closed when calm`);
  assert.match(part(calm, 'profile').slice(0, 100), /data-part="profile" data-fold="profile">/, 'a valid profile stays folded');
  for (const over of [{ recovery_required: 'on' }, HOLD, { recovery_unresolved_fault: 'on' }, { recovery_held_back: 'r230:R_RAISE_NO_HEADROOM' }]) {
    const h = html(over);
    for (const k of ['record', 'journal']) assert.match(h.slice(h.indexOf(`data-part="${k}"`), h.indexOf(`data-part="${k}"`) + 60), /data-fold="[a-z]+" open>/, `${k} opens on ${JSON.stringify(over).slice(0, 40)}`);
  }
  const forced = html({ recovery_required: 'on' }, { open: { record: false } });
  assert.doesNotMatch(forced.slice(forced.indexOf('data-part="record"'), forced.indexOf('data-part="record"') + 60), / open>/, 'the user closed the record');
  const opened = html({}, { open: { journal: true } });
  assert.match(opened.slice(opened.indexOf('data-part="journal"'), opened.indexOf('data-part="journal"') + 60), / open>/, 'the user opened the journal');
  assert.match(html({ profile_state: 'INVALID' }), /data-part="profile" data-fold="profile" open>/, 'a profile that is not valid opens');
});

test('every summary is a 44 px row; the lease tools fold opens by itself only while the arm is on', () => {
  assert.match(card.STYLE, /\.ecco-details > summary \{\s*display: flex;[^}]*min-height: var\(--ecco-tap\);/);
  const idle = html();
  assert.doesNotMatch(idle.slice(idle.indexOf('data-part="lease"'), idle.indexOf('data-part="lease"') + 60), / open>/);
  const armed = html({ gentle_recovery_arm: 'on' });
  assert.match(armed.slice(armed.indexOf('data-part="lease"'), armed.indexOf('data-part="lease"') + 60), / open>/);
});

test('the F4 region is a labelled group with exactly one 56 px emergency button named STOP GRID CHARGING', () => {
  const h = html();
  const em = h.slice(h.indexOf('data-part="emergency"'), h.indexOf('data-part="controls"'));
  assert.match(em, /role="group" aria-label="Emergency stop"/);
  assert.equal((em.match(/<button/g) || []).length, 1);
  assert.match(em, /class="f4btn ecco-btn ecco-btn--emergency"/);
  assert.match(card.STYLE, /--ecco-tap-lg: 56px/);
});

test('no V1 or fallback name is left in any rendered text or action label (COPY_AUDIT RP-07, RP-12, RP-13)', () => {
  for (const over of [{}, HOLD, RECOVERED]) assert.doesNotMatch(html(over), /[Ff]allback|known-good|V1\b/);
  for (const id of ['restore', 'gentle_force', 'gentle_accept']) assert.doesNotMatch(JSON.stringify(card.ACTIONS[id]), /[Ff]allback|force restore original|accept current state/);
  assert.equal(card.ACTIONS.restore.label, 'Restore saved profile');
});

test('the validated look keys: surface, theme, perf and motion', () => {
  const base = { entities: { recovery_state: 'sensor.a', recovery_required: 'binary_sensor.b', f4_button: 'button.c' } };
  assert.equal(card.validateConfig({ ...base, surface: 'dock', theme: 'dark', perf: 'low', motion: 'off' }).ok, true);
  for (const bad of [{ surface: 'x' }, { theme: 'blue' }, { perf: 'fast' }, { motion: 'slow' }]) assert.equal(card.validateConfig({ ...base, ...bad }).ok, false, JSON.stringify(bad));
});

test('UI3 render-rig finding: the emergency button keeps its dark on-solid text (the design reset is more specific than the component class)', () => {
  assert.match(card.STYLE, /\.ecco-scope \.ecco-btn--emergency\{color:var\(--ecco-on-solid\)\}/);
  assert.ok(card.STYLE.lastIndexOf('.ecco-scope .ecco-btn--emergency{') > card.STYLE.lastIndexOf('.ecco-btn--emergency {'), 'after the design region');
});

test('UI3 render-rig findings: show_f4 false leaves the panel without its own stop region (the strip above has the one STOP GRID CHARGING of a Geek page); the emergency region is one column whatever the card width; a disabled control keeps its reason legible', () => {
  const h = html({}, { showF4: false });
  assert.doesNotMatch(h, /data-act="f4"|data-part="emergency"/);
  assert.match(h, /<div class="top solo">/);
  assert.match(h, /data-part="controls"/, 'the recovery controls are still there');
  assert.match(html(), /<div class="top"><div class="hero">/);
  assert.match(html(), /data-act="f4"/, 'the default keeps the panel own F4');
  const base = { entities: { recovery_state: 'sensor.a', recovery_required: 'binary_sensor.b', f4_button: 'button.c' } };
  assert.equal(card.validateConfig({ ...base, show_f4: false }).ok, true);
  assert.equal(card.validateConfig({ ...base, show_f4: 'no' }).ok, false);
  assert.match(card.STYLE, /\.emerg\.ecco-emergency\{grid-template-columns:minmax\(0,1fr\)\}/);
  assert.match(card.STYLE, /button\.act\[disabled\]\{opacity:1;border-style:dashed;/);
  assert.match(card.STYLE, /button\.act\[disabled\] small\{color:var\(--ecco-text-2\)\}/);
});

test('UI3 render-rig finding: the fold body is border-box (the content of a details element is content-box in Chromium and the design reset inherits it), so the three lease buttons stay inside the card', () => {
  assert.match(card.STYLE, /details\.ecco-details>\.ecco-details__body\{box-sizing:border-box;/);
});
