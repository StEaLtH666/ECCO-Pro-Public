import test from 'node:test';
import assert from 'node:assert/strict';
import { card, derive, IDS, NOW, pack, getter } from './helpers.mjs';

const html = (over, ui) => card.renderStatus(derive(over), ui);

test('calm evening: the ring, the window and the chips are drawn; no F4, no button at all', () => {
  const h = html();
  assert.match(h, /data-level="ok"/);
  assert.match(h, /class="ring" style="--p:80"/);
  assert.match(h, /aria-label="Target 80 percent"/);
  assert.match(h, /tonight 00:30 to 05:30/);
  assert.match(h, /Tonight's charge/);
  assert.match(h, /Ready to run unattended/);
  assert.doesNotMatch(h, /<button/);
  assert.match(h, /role="status" aria-live="polite"/);
});

test('every level has a label and a colour rule in the stylesheet', () => {
  for (const l of card.LEVELS) {
    assert.ok(card.LEVEL_LABEL[l], l);
    assert.ok(card.STYLE.includes(`data-level="${l}"`) || l === 'ok', l);
  }
  assert.match(card.STYLE, /prefers-reduced-motion/);
});

test('the title is optional and escaped', () => {
  assert.doesNotMatch(html({}, { title: '' }), /opacity:.6/);
  assert.match(html({}, { title: 'My <b>home</b>' }), /My &lt;b&gt;home&lt;\/b&gt;/);
});

test('F4 region: separate container, honest text, enabled and disabled forms', () => {
  const on = html({ gentle_active: 'on', f4_button: 'x' });
  assert.match(on, /<div class="f4" data-part="f4">/);
  assert.match(on, /STOP GRID CHARGING/);
  assert.match(on, /Stops grid charging only; it changes nothing else\./);
  assert.match(on, /else\. No stop in progress\./);   // a sentence start is capitalised (was lower case after the full stop)
  const off = html({ gentle_active: 'on', f4_button: 'unavailable' });
  assert.match(off, /disabled aria-disabled="true"/);
  assert.match(off, /inverter display/);
  const pend = html({ gentle_active: 'on', f4_button: 'x' }, { f4PendingText: 'Stop sent.' });
  assert.match(pend, /role="status">Stop sent\./);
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

test('style: text tints follow the theme text colour, so they stay readable on a light theme (no fixed pale text colours)', () => {
  const css = card.STYLE;
  assert.match(css, /color-mix\(in srgb,#3ddc97 50%,var\(--primary-text-color/, 'the good tint is mixed with the theme text colour');
  for (const pale of ['#8ff0c3', '#ffd88a', '#9fd2ff', '#ff8d98', '#ff9aa5', '#ffb3bb']) assert.ok(!css.includes(pale), `${pale} was a fixed pale text colour`);
});

test('UI-05: every sink of entity text is escaped: chips, headline, detail, tonight lines and the stop-state text', () => {
  const evil = '<img src=x onerror=alert(1)>';
  const escaped = '&lt;img src=x onerror=alert(1)&gt;';
  const bare = (h) => assert.doesNotMatch(h, /<img|onerror=alert\(1\)>|<script|<i>|<u>|<b>x/, 'no markup from an entity survives');
  // the override chip (a lease keeps the headline on the lease, so the chip is the only sink of held_by)
  let h = html({ gentle_active: 'on', plan_export_hold: { state: 'held', attributes: { held_by: [evil] } } });
  assert.match(h, new RegExp(`<span class="chip notice">Override on: ${escaped.replace(/[()]/g, '\\$&')}\\.</span>`));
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
