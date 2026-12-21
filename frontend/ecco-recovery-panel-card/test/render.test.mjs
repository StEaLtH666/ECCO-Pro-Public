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
  // UI3: the recovery controls now sit directly under the top (UI_SPEC 4.3: controls above the record), so the F4 region ends where the controls begin
  const em = h.slice(h.indexOf('data-part="emergency"'), h.indexOf('data-part="controls"'));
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
  // CHANGED DELIBERATELY (VC-12 / F9): ten checks since FIRMWARE_IDENTITY was removed, so nine pass when one fails (was ten of eleven)
  assert.equal((failing.match(/<li class="pass">/g) || []).length, 9);
  assert.doesNotMatch(failing, /Firmware is the expected release/);
  assert.doesNotMatch(failing, /The dongle is checking the inverter again/, 'the sentence belongs to the verification check only');
  assert.match(html({ ...RECOVERED, recovery_readiness: 'READY' }), /Every re-activation check passes\./);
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
  assert.match(h, /Review and save a new profile on the Saved profile card below\./);   // UI3 RP-13 (was: the Fallback / Recovery card next to this panel)
  assert.doesNotMatch(h, /[Ff]allback/, 'no V1 name on the panel');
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
  assert.match(idle, /data-act="ask" data-id="restore"><b>Restore saved profile<\/b><small>Puts your saved settings back/);   // UI3 RP-07 (was: Restore fallback profile)
  assert.doesNotMatch(idle, /<a /);
  // UI3 RP-12: one group, named by what it does to the inverter (was: Gentle recovery tools (arm lasts 60 seconds)); the arm time is still said
  assert.match(idle, /<summary><span class="fold-h"><b>Lease recovery tools \(rarely needed\)<\/b><small>The arm lasts 60 seconds\./);
  assert.match(idle, /<b>Put the original charging current back \(Gentle\)<\/b>/);
  assert.match(idle, /<b>Keep the current state and close the Gentle session<\/b>/);
  assert.doesNotMatch(idle, /force restore original|accept current state/i);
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
  assert.match(rest, /Restore the saved profile \(generation 7\)\?/);   // UI3 RP-07 (was: the saved fallback profile)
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

test('UI-05: every sink of entity text is escaped: the journal event, the held-back list, the record cells and the profile cells', () => {
  const evil = '<img src=x onerror=alert(1)>';
  const bare = (h) => assert.doesNotMatch(h, /<img|<script|<i>|<u>|<s>|<b>k|<b>z/, 'no markup from an entity survives');
  // the journal event line: every field of EV/1 (the kind was printed raw by a mutant that passed every test)
  let h = html({ last_event: `EV/1;seq=<i>1</i>;up=2;k=${evil};r=<u>r</u>;x=<s>x</s>;d=<b>z</b>` });
  assert.match(part(h, 'event'), /Last safety event: <b>&lt;img src=x onerror=alert\(1\)&gt;<\/b>/);
  assert.match(part(h, 'event'), /reason &lt;u&gt;r&lt;\/u&gt;/);
  assert.match(part(h, 'event'), /result &lt;s&gt;x&lt;\/s&gt;/);
  assert.match(part(h, 'event'), /\(&lt;b&gt;z&lt;\/b&gt;\)/);
  assert.match(part(h, 'event'), /number &lt;i&gt;1&lt;\/i&gt;/);
  bare(h);
  // the held-back list: an unknown key and a markup reason
  h = html({ ...HOLD, recovery_held_back: '<b>k</b>:<i>why</i>;r230:<u>x</u>' });
  assert.match(part(h, 'held'), /setting &lt;b&gt;k&lt;\/b&gt;: &lt;i&gt;why&lt;\/i&gt;/);
  assert.match(part(h, 'held'), /grid charge current: &lt;u&gt;x&lt;\/u&gt;/);
  bare(h);
  // the record, the last stop and the profile cells (state tokens are upper-cased by the card before they are shown)
  h = html({ recovery_reason: '<i>why</i>', recovery_result: '<u>res</u>', recovery_fault_code: '<s>f</s>', f4_last_reason: '<b>z</b>', f4_last_slots: '<i>1</i>',
    profile_state: '<u>p</u>', profile_live_match: 'm=<s>q</s>;u=<i>1</i>;t=1' });
  for (const frag of ['&lt;I&gt;WHY&lt;/I&gt;', '&lt;U&gt;RES&lt;/U&gt;', '&lt;S&gt;F&lt;/S&gt;', '&lt;B&gt;Z&lt;/B&gt;', '&lt;i&gt;1&lt;/i&gt;', '&lt;U&gt;P&lt;/U&gt;', '&lt;s&gt;q&lt;/s&gt;']) {
    assert.ok(h.includes(frag), frag);
  }
  assert.doesNotMatch(h, /<[ius]>/i, 'no italic, underline or strike tag can come from an entity');
  assert.doesNotMatch(h, /<B>Z/, 'no bold tag can come from an entity');
});

test('latch unreadable is said as latched, in red', () => {
  const h = html({ recovery_required: 'unavailable' });
  assert.match(h, /Latch unreadable \(treated as latched\)/);
});

test('style: the card reads no Home Assistant text or surface variable and has no raw colour of its own, so the tints stay readable in both themes (UI3 restyle: the first version mixed its tints with --primary-text-color; the design tokens own every colour now)', () => {
  const css = card.STYLE;
  for (const v of ['--primary-text-color', '--card-background-color', '--ha-card-background', '--secondary-text-color']) assert.ok(!css.includes(v), `${v} is a Home Assistant variable`);
  assert.match(css, /\[data-ecco-theme="light"\]/, 'the light theme is in the tokens');
  const own = css.slice(css.lastIndexOf(':host{display:block}'));
  assert.doesNotMatch(own, /#[0-9a-fA-F]{3,8}\b|rgba?\(/, 'the card-specific rules use tokens only');
  for (const pale of ['#8ff0c3', '#ffd88a', '#9fd2ff', '#ff8d98', '#ff9aa5', '#ffb3bb', '#3ddc97', '#ff5c6c']) assert.ok(!own.includes(pale), `${pale} was a fixed colour`);
});

test('readiness: a failing RESULT_NOT_VERIFIED says in plain words that the dongle is checking the inverter again, once, under the checks (FAILS on 4515eb5)', () => {
  const h = html({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'RESULT_NOT_VERIFIED' });
  assert.match(h, /<li class="fail"><span class="mk">&#10007;<\/span><span>Restore verified \(or live state matches\)<\/span><\/li>/, 'the row itself is unchanged');
  assert.equal((h.match(/The dongle is checking the inverter again\./g) || []).length, 1);
  assert.match(part(h, 'readiness'), /<div class="sub" data-part="readiness-hint">The dongle is checking the inverter again\. This usually clears within one to two minutes after a stop or a restore\.<\/div>/);
  assert.doesNotMatch(html({ ...RECOVERED, recovery_readiness: 'READY' }), /checking the inverter again/);
  assert.doesNotMatch(html({ recovery_readiness: 'unknown' }), /checking the inverter again/);
});

test('UI5 L7 C6: with nothing latched the readiness fold says the checks apply only while a recovery is open, and PROFILE_GENERATION_CHANGED has its own plain sentence', () => {
  const idle = html({ recovery_readiness: 'PROFILE_GENERATION_CHANGED' });
  assert.match(idle, /Re-activation checks apply only while a recovery is open\./);
  assert.doesNotMatch(idle, /1 check failing\./);
  assert.match(idle, /data-part="readiness-hint">You saved a newer profile after the last recovery\. This clears itself when the next recovery starts\. Nothing to do\./);
  // the ten checks are still all listed, the failing one marked
  assert.equal((idle.match(/<li class="(pass|fail)">/g) || []).length, 10);
  assert.match(idle, /<li class="fail"><span class="mk">&#10007;<\/span><span>Profile generation unchanged<\/span><\/li>/);
  // an unreadable readiness is still said to be unreadable
  assert.match(html({ recovery_readiness: 'unknown' }), /Readiness cannot be read\./);
  // with a recovery open the same failing check is a real blocker: counted, and no "nothing to do"
  const open = html({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'PROFILE_GENERATION_CHANGED' });
  assert.match(open, /1 check failing\./);
  assert.doesNotMatch(open, /Nothing to do/);
});
