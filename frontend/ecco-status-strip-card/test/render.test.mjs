import test from 'node:test';
import assert from 'node:assert/strict';
import { card, derive, IDS, NOW, pack, getter } from './helpers.mjs';

const html = (over, ui) => card.renderStatus(derive(over), ui);

test('calm evening: the window and target chip and the readiness chip are drawn; no F4, no button at all', () => {
  const h = html();
  assert.match(h, /data-level="ok"/);
  // UI3 restyle (UI_SPEC 3.2 and copy deck 5.1.1): the ring of the first version became one chip "Tonight 00:30 to 05:30, to 80 %"
  assert.match(h, /<span class="ecco-chip ecco-chip--tone ecco-t-info" data-part="tonight" title="your configured target">Tonight 00:30 to 05:30, to 80 %<\/span>/);
  assert.doesNotMatch(h, /class="ring"/);
  assert.match(h, /Ready to run unattended/);
  assert.match(h, /class="ecco-strip ecco-t-ok ecco-strip--calm"/);
  assert.doesNotMatch(h, /<button/);
  assert.match(h, /role="status" aria-live="polite"/);
});

test('every level has a label, one of the six drawn states and an icon; the stylesheet carries the reduced-motion rule', () => {
  // UI3 restyle: the colour of a level comes from the tone class of the design package, not from a data-level rule of the card
  const seen = new Set();
  for (const l of card.LEVELS) {
    assert.ok(card.LEVEL_LABEL[l], l);
    const cls = card.stripClass({ level: l, accent: 'info' });
    seen.add(cls);
    assert.match(cls, /^ecco-strip ecco-(t-ok|t-info|t-warn|t-alert)/, l);
    assert.ok(card.STYLE.includes(`.${cls.split(' ')[1]}`), `${l}: the design stylesheet defines ${cls.split(' ')[1]}`);
    assert.match(card.renderOrb(l), /<svg class="ecco-icon ecco-icon--lg"/, l);
  }
  assert.equal(seen.size, 4, 'five levels draw four frames: note and needs a look share the warn frame and differ in words (the sixth state, stop not confirmed, is the critical frame with its own text)');
  assert.match(card.STYLE, /prefers-reduced-motion/);
});

test('UI3: the accent of a working strip follows the running feature (Gentle violet, Free Power mint, Dump orange, else info)', () => {
  assert.match(html({ gentle_active: 'on', f4_button: 'x' }), /class="ecco-strip ecco-a-gentle"/);
  assert.match(html({ free_power_active: 'on', f4_button: 'x' }), /class="ecco-strip ecco-a-free"/);
  assert.match(html({ dump_active: 'on', f4_button: 'x' }), /class="ecco-strip ecco-a-dump"/);
  assert.equal(card.stripClass({ level: 'active', accent: 'info' }), 'ecco-strip ecco-t-info');
});

test('UI3: a stopped strip (latched, unreadable latch, stop not confirmed) is an alert with the loud frame; every other state is a polite status', () => {
  for (const over of [{ recovery_latch: 'on' }, { recovery_latch: 'unknown' }, { recovery_latch: null }, { f4_state: 'UNCONFIRMED', f4_button: 'x' }]) {
    const h = html(over);
    assert.match(h, /class="ecco-strip ecco-t-alert ecco-strip--loud"/, JSON.stringify(over));
    assert.match(h, /data-level="critical" role="alert"/, JSON.stringify(over));
    assert.doesNotMatch(h, /aria-live="polite"/, JSON.stringify(over));
  }
  for (const over of [{}, { f4_state: 'PENDING', f4_button: 'x' }, { gentle_active: 'on', f4_button: 'x' }, { start_inhibit: 'SKIP_TONIGHT' }]) {
    assert.match(html(over), /role="status" aria-live="polite"/, JSON.stringify(over));
    assert.doesNotMatch(html(over), /role="alert"/, JSON.stringify(over));
  }
});

test('the title is optional and escaped', () => {
  assert.doesNotMatch(html({}, { title: '' }), /opacity:.6/);
  assert.match(html({}, { title: 'My <b>home</b>' }), /My &lt;b&gt;home&lt;\/b&gt;/);
});

test('F4 region: separate container, honest text, enabled and disabled forms', () => {
  const on = html({ gentle_active: 'on', f4_button: 'x' });
  // UI3 restyle: its own bordered emergency box (UI_SPEC I7), the 56 px emergency button, the copy deck sentence SS-22
  assert.match(on, /<div class="ecco-emergency" data-part="f4" role="group" aria-label="Emergency stop">/);
  assert.match(on, /<p class="ecco-emergency__label">Emergency stop<\/p>/);
  assert.match(on, /STOP GRID CHARGING/);
  assert.match(on, /It stops grid charging only; it changes nothing else\./);
  assert.match(on, /else\. No stop in progress\./);   // a sentence start is capitalised (was lower case after the full stop)
  const off = html({ gentle_active: 'on', f4_button: 'unavailable' });
  assert.match(off, /disabled aria-disabled="true"/);
  assert.match(off, /inverter display/);
  const pend = html({ gentle_active: 'on', f4_button: 'x' }, { f4PendingText: 'Stop sent.' });
  assert.match(pend, /<p class="ecco-emergency__why" role="status">Stop sent\./);
});

test('no tonight block when nothing is known', () => {
  assert.equal(card.renderTonight({ has: false }), '');
  const bare = { entities: { recovery_latch: IDS.recovery_latch, f4_button: IDS.f4_button } };
  const m = card.deriveStatus(bare, getter(pack()), NOW, { timeZone: 'UTC' });
  assert.equal(m.tonight.has, false);
  assert.doesNotMatch(card.renderStatus(m), /data-part="tonight"/);
  assert.doesNotMatch(card.renderStatus(m), /data-part="chips"/);
  // a CONFIGURED entity that is missing is said, not hidden
  assert.match(html({ readiness: null }), /Readiness cannot be read/);
});

test('notes and detail are escaped', () => {
  const h = html({ recovery_latch: 'on', recovery_banner: 'a', recovery_status: '<i>b</i>' });
  assert.match(h, /&lt;i&gt;b&lt;\/i&gt;/);
});

test('config error markup', () => {
  assert.match(card.renderConfigError(['one', '<two>']), /role="alert">ECCO status strip: one &lt;two&gt;/);
});

test('style: the card reads no Home Assistant text or surface variable and carries no raw colour of its own (UI_SPEC I14); a light theme is defined by the tokens', () => {
  // UI3 restyle: the first version mixed its tints with --primary-text-color; the design tokens own every colour now, in both themes
  const css = card.STYLE;
  for (const v of ['--primary-text-color', '--card-background-color', '--ha-card-background', '--secondary-text-color', '--primary-color']) assert.ok(!css.includes(v), `${v} is a Home Assistant variable`);
  assert.match(css, /\[data-ecco-theme="light"\]/, 'the light theme tokens are in the stylesheet');
  assert.match(css, /--ecco-text:/, 'the text token is defined');
  const cardOnly = css.slice(css.lastIndexOf(':host{display:block}'));
  assert.doesNotMatch(cardOnly, /#[0-9a-fA-F]{3,8}\b|rgba?\(/, 'the card-specific rules use tokens only');
  for (const pale of ['#8ff0c3', '#ffd88a', '#9fd2ff', '#ff8d98', '#ff9aa5', '#ffb3bb']) assert.ok(!css.includes(pale), `${pale} was a fixed pale text colour`);
});

test('UI-05: every sink of entity text is escaped: chips, headline, detail, tonight lines and the stop-state text', () => {
  const evil = '<img src=x onerror=alert(1)>';
  const escaped = '&lt;img src=x onerror=alert(1)&gt;';
  const bare = (h) => assert.doesNotMatch(h, /<img|onerror=alert\(1\)>|<script|<i>|<u>|<b>x/, 'no markup from an entity survives');
  // the override chip (a lease keeps the headline on the lease, so the chip is the only sink of held_by)
  let h = html({ gentle_active: 'on', plan_export_hold: { state: 'held', attributes: { held_by: [evil] } } });
  assert.match(h, new RegExp(`<span class="ecco-chip ecco-chip--tone ecco-t-warn">Override on: ${escaped.replace(/[()]/g, '\\$&')}\\.</span>`));
  bare(h);
  // the readiness chip with an unknown blocker token, the inhibit headline, the stop-state text
  h = html({ readiness: 'NOT_READY', readiness_blockers: '<i>b</i>' });
  assert.match(h, /Not ready: condition &lt;i&gt;b&lt;\/i&gt;/);
  bare(h);
  h = html({ start_inhibit: '<b>x</b>' });
  assert.match(h, /A start inhibit is active \(&lt;b&gt;x&lt;\/b&gt;\)/);
  bare(h);
  h = html({ gentle_active: 'on', f4_state: '<b>x</b>', f4_button: 'x' });
  assert.match(h, /Stop state &lt;b&gt;x&lt;\/b&gt;/i);
  bare(h);
  // the plan headline and detail from the latch banner, the status sentence and the Gentle status line
  h = html({ recovery_latch: 'on', recovery_banner: evil, recovery_status: '<u>y</u>' });
  assert.match(h, new RegExp(escaped.replace(/[()]/g, '\\$&')));
  assert.match(h, /&lt;u&gt;y&lt;\/u&gt;/);
  bare(h);
  h = html({ gentle_active: 'on', auto_status: '<u>z</u>' });
  assert.match(h, /&lt;u&gt;z&lt;\/u&gt;/);
  bare(h);
  // the tonight block: the basis text of an unknown basis token
  h = html({ target_basis: '<u>q</u>' });
  assert.match(h, /&lt;u&gt;q&lt;\/u&gt;/);
  bare(h);
});

test('UI5 D3: the protection posture is calm blue with its own icon and no amber Not ready chip; the level stays the closed ok', () => {
  const off = { readiness: 'NOT_READY', readiness_blockers: 'AUTOMATION_DISABLED,PLAN_INVALID' };
  const h = html(off);
  assert.match(h, /data-level="ok"/);
  assert.match(h, /class="ecco-strip ecco-t-info ecco-strip--calm"/);
  assert.match(h, /Protection on/);
  assert.match(h, /Protection only\. ECCO is watching and protecting your system\. Automatic charging is off by your choice\./);
  assert.match(h, /<span class="ecco-chip ecco-chip--tone ecco-t-info">Automatic charging: off<\/span>/);
  assert.doesNotMatch(h, /All clear|Not ready|ecco-t-warn/);
  assert.ok(h.includes(card.renderOrb('ok', 'protection')) && !card.renderOrb('ok', 'protection').includes(card.renderOrb('ok')), 'a shield, not the tick');
  const plan = card.regionPlan(derive(off), {});
  assert.equal(plan.attrs['data-posture'], 'protection');
  assert.equal(plan.attrs['data-level'], 'ok');
  assert.equal(card.regionPlan(derive(), {}).attrs['data-posture'], null);
  // all clear stays green and says All clear when automation is on and ready
  const ready = html();
  assert.match(ready, /All clear/);
  assert.match(ready, /ecco-t-ok ecco-strip--calm/);
  // automation on but not ready: a note (amber) with the reason, no All clear
  const note = html({ readiness: 'NOT_READY', readiness_blockers: 'PLAN_INVALID' });
  assert.doesNotMatch(note, /All clear/);
  assert.match(note, /data-level="notice"/);
  assert.match(note, /Not ready: the plan is not valid/);
});

test('UI5 C5: hide_chips removes the plan chip and the Intelligence suggestion, never a readiness, hold, inhibit or grid chip', () => {
  const over = { readiness: 'NOT_READY', readiness_blockers: 'PLAN_INVALID', plan_export_hold: { state: 'held', attributes: { held_by: ['Skip tonight'] } } };
  const full = html(over);
  assert.match(full, /data-part="tonight"/);
  assert.match(full, /Intelligence suggests 85 %/);
  const hidden = html(over, { hideChips: ['tonight', 'intent'] });
  assert.doesNotMatch(hidden, /data-part="tonight"/);
  assert.doesNotMatch(hidden, /Intelligence suggests/);
  assert.match(hidden, /Not ready: the plan is not valid/);
  assert.match(hidden, /Override on: Skip tonight\./);
  // only the one named is removed
  assert.doesNotMatch(html(over, { hideChips: ['tonight'] }), /data-part="tonight"/);
  assert.match(html(over, { hideChips: ['tonight'] }), /Intelligence suggests 85 %/);
  assert.match(html(over, { hideChips: ['intent'] }), /data-part="tonight"/);
  // a strip with nothing left to show draws no chip row
  const calm = html({ intent_status: 'NONE', readiness: 'UNATTENDED_READY' }, { hideChips: ['tonight', 'intent'] });
  assert.match(calm, /Ready to run unattended/);
  const bare = card.renderChips([], { has: true, windowText: 'tonight 00:30 to 05:30', target: 80, basis: '' }, ['tonight']);
  assert.equal(bare, '');
});
