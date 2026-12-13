import test from 'node:test';
import assert from 'node:assert/strict';
import { card, derive, HOLD, RECOVERED } from './helpers.mjs';

const html = (over, ui) => card.renderPanel(derive(over), ui);
const part = (h, name) => { const i = h.indexOf(`data-part="${name}"`); return i < 0 ? '' : h.slice(i, i + 4000); };

test('idle: clear level, state pill, latch off, mode chip, recovery-ready chip', () => {
  const h = html();
  assert.match(h, /data-level="clear"/);
  assert.match(h, /data-part="state">NONE</);
  assert.match(h, /Latch off/);
  assert.match(h, /Mode PROTECT ONLY/);
  assert.match(h, /Safety recovery ready/);   // the pre-failure URM readiness chip (renamed from 'Recovery ready', which read like the re-activation check)
  assert.match(h, /Nothing is held back\./);
});

test('F4 has its own region at the top with exactly one control, away from every END and RESTORE control', () => {
  const h = html();
  const em = h.slice(h.indexOf('data-part="emergency"'), h.indexOf('data-part="record"'));
  assert.equal((em.match(/<button/g) || []).length, 1);
  assert.match(em, /data-act="f4"/);
  assert.doesNotMatch(em, /data-act="ask"/);
  const ctl = part(h, 'controls');
  assert.doesNotMatch(ctl, /data-act="f4"/);
  assert.ok(h.indexOf('data-part="emergency"') < h.indexOf('data-part="controls"'));
  assert.match(html({ f4_button: 'unavailable' }), /data-act="f4" disabled aria-disabled="true"/);
  assert.match(html({}, { f4Pending: true }), /Stop sent\. Waiting for the dongle to confirm\./);
});

test('a protective hold: fault level, unresolved chip, held-back list in words', () => {
  const h = html(HOLD);
  assert.match(h, /data-level="fault"/);
  assert.match(h, /Unresolved fault/);
  assert.match(h, /Latch ON/);
  assert.match(h, /<li>grid charge current: raise no headroom<\/li>/);
  assert.match(h, /<li>slot 1 grid source: ct untrusted<\/li>/);
  assert.match(h, /Fault code<\/span><b>R_RAISE_NO_HEADROOM/);
});

test('readiness: ticks, crosses and question marks, with the failing count', () => {
  const failing = html({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'CT_NOT_FRESH' });
  assert.match(failing, /1 check failing\./);
  assert.match(failing, /<li class="fail"><span class="mk">&#10007;<\/span><span>Grid measurement fresh<\/span><\/li>/);
  assert.equal((failing.match(/<li class="pass">/g) || []).length, 10);
  assert.match(html({ recovery_readiness: 'READY' }), /Every re-activation check passes\./);
  assert.match(html({ recovery_readiness: 'unknown' }), /Readiness cannot be read\./);
  assert.match(html({ recovery_readiness: 'unknown' }), /<li class="unknown">/);
});

test('profile: slots exactly as saved (including a deliberate 0), the honest footnote and the live match', () => {
  const h = html();
  assert.match(h, /<div class="slot">Slot 1<b>100%<\/b><\/div>/);
  assert.match(h, /<div class="slot">Slot 4<b>0%<\/b><\/div>/);
  assert.match(h, /shown exactly as saved\. They are never replaced by defaults\./);
  assert.match(h, /Generation<\/span><b>7 \(saved 3 times\)/);
  assert.match(h, /Normal charge current<\/span><b>185 A/);
  assert.match(html({ profile_targets: 'x' }), /Saved targets cannot be read\./);
  assert.match(h, /Fallback \/ Recovery card next to this panel/);
});

test('journal text and the planned or emergency label of the last stop', () => {
  const h = html();
  assert.match(h, /Last safety event: <b>F4<\/b>, reason OWNER_STOP, result VERIFIED \(slots 1\), number 9\./);
  assert.match(h, /Last stop: you pressed STOP GRID CHARGING|No stop has been recorded\./);
  assert.match(html({ f4_last_reason: 'TARGET_REACHED', f4_last_slots: '1', f4_last_epoch: '1797000000' }), /Last stop: the target was reached \(planned\) \(planned\), slots 1/);
  assert.match(html({ f4_last_reason: 'OWNER_STOP', f4_last_slots: '1,4', f4_last_epoch: '1797000000' }), /\(emergency\), slots 1,4/);
  assert.match(html({ last_event: 'garbage' }), /No safety event line has been published\./);
});

test('controls: disabled ones say why; enabled ones say what they do; nothing is a link', () => {
  const idle = html();
  assert.match(idle, /data-act="ask" data-id="reactivate" disabled aria-disabled="true"><b>Re-activate ECCO<\/b><small>Nothing is latched\./);
  assert.match(idle, /data-act="ask" data-id="restore"><b>Restore fallback profile<\/b><small>Puts your saved settings back/);
  assert.doesNotMatch(idle, /<a /);
  assert.match(idle, /<details><summary>Gentle recovery tools \(arm lasts 60 seconds\)/);
});

test('the confirmation names the event or generation, says what the control does and does not do, and has Cancel', () => {
  const r = html(RECOVERED, { confirm: 'reactivate' });
  assert.match(r, /role="alertdialog"/);
  assert.match(r, /<b>Re-activate after event 4\?<\/b>/);
  assert.match(r, /Clears the latch so automation can resume/);
  assert.match(r, /It does not restore anything\./);
  assert.match(r, /data-act="go" data-id="reactivate">Confirm: Re-activate ECCO</);
  assert.match(r, /data-act="cancel">Cancel</);
  const rest = html({}, { confirm: 'restore' });
  assert.match(rest, /Restore the saved fallback profile \(generation 7\)\?/);
  assert.match(rest, /never writes over the saved profile and never writes protection limits/);
  const acc = html(RECOVERED, { confirm: 'accept' });
  assert.match(acc, /It does NOT restore your saved profile\./);
  assert.equal((html({}, { confirm: 'nonsense' }).match(/data-part="confirm"/g) || []).length, 0);
  const endl = html({}, { confirm: 'end_lease' });
  assert.match(endl, /It is NOT an emergency stop/);
});

test('pending note and escaping of entity text', () => {
  assert.match(html({}, { pending: 'Sent: x.' }), /role="status">Sent: x\./);
  const h = html({ recovery_status: '<img src=x onerror=1>', recovery_step: '<b>step</b>' });
  assert.doesNotMatch(h, /<img/);
  assert.match(h, /&lt;img src=x onerror=1&gt;/);
  assert.match(card.renderConfigError(['a<b']), /role="alert">ECCO recovery panel: a&lt;b/);
});

test('latch unreadable is said as latched, in red', () => {
  const h = html({ recovery_required: 'unavailable' });
  assert.match(h, /Latch unreadable \(treated as latched\)/);
});

test('style: text tints follow the theme text colour, so they stay readable on a light theme (no fixed pale text colours)', () => {
  const css = card.STYLE;
  assert.match(css, /color-mix\(in srgb,#3ddc97 50%,var\(--primary-text-color/, 'the good tint is mixed with the theme text colour');
  for (const pale of ['#8ff0c3', '#ffd88a', '#9fd2ff', '#ff8d98', '#ff9aa5', '#ffb3bb']) assert.ok(!css.includes(pale), `${pale} was a fixed pale text colour`);
});
