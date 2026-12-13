import test from 'node:test';
import assert from 'node:assert/strict';
import { card, CFG, IDS, NOW, pack, getter, derive } from './helpers.mjs';

test('config: the two required keys, unknown keys and shapes', () => {
  assert.equal(card.validateConfig(CFG).ok, true);
  assert.equal(card.validateConfig(null).ok, false);
  assert.equal(card.validateConfig({}).ok, false);
  const minimal = card.validateConfig({ entities: { recovery_latch: IDS.recovery_latch, f4_button: IDS.f4_button } });
  assert.equal(minimal.ok, true);
  const noLatch = card.validateConfig({ entities: { f4_button: IDS.f4_button } });
  assert.equal(noLatch.ok, false);
  assert.match(noLatch.errors.join(' '), /recovery_latch is required/);
  assert.equal(card.validateConfig({ entities: { ...IDS, bogus: 'sensor.x' } }).ok, false);
  assert.equal(card.validateConfig({ entities: { ...IDS, readiness: 'not an id' } }).ok, false);
  assert.equal(card.validateConfig({ entities: { ...IDS, f4_button: 'switch.example' } }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, f4_always: 'yes' }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, f4_always: true }).ok, true);
});

test('calm evening: all clear, nothing needs the owner, F4 hidden', () => {
  const m = derive();
  assert.equal(m.level, 'ok');
  assert.match(m.headline, /^All clear/);
  assert.equal(m.f4.visible, false);
  assert.equal(m.latched, false);
  assert.equal(m.tonight.target, 80);
  assert.equal(m.tonight.windowText, 'tonight 00:30 to 05:30');
  assert.equal(m.tonight.basis, 'your configured target');
  assert.equal(m.tonight.readinessText, 'Ready to run unattended');
  assert.deepEqual(m.chips.map((c) => c.text), ['Ready to run unattended', 'Intelligence suggests 85 %']);
});

test('the latch: on shows the banner; NONE banner falls back to the status sentence; both missing gives a safe default', () => {
  let m = derive({ recovery_latch: 'on', recovery_banner: 'Grid charging was stopped (supervision lost). Restoring the saved profile.' });
  assert.equal(m.level, 'critical');
  assert.equal(m.headline, 'Grid charging was stopped (supervision lost). Restoring the saved profile.');
  assert.equal(m.latched, true);
  assert.equal(m.f4.visible, true);
  assert.equal(m.f4.why, 'A recovery is open.');
  m = derive({ recovery_latch: 'on', recovery_banner: 'NONE', recovery_status: 'R3 step 4 of 9: waiting for headroom.' });
  assert.equal(m.headline, 'R3 step 4 of 9: waiting for headroom.');
  m = derive({ recovery_latch: 'on', recovery_banner: 'unknown', recovery_status: 'unavailable' });
  assert.match(m.headline, /waiting for a recovery to finish/);
  assert.equal(m.level, 'critical');
});

test('unknown is never off: an unreadable, unavailable or missing latch counts as latched', () => {
  for (const v of ['unknown', 'unavailable', null]) {
    const m = derive({ recovery_latch: v });
    assert.equal(m.latched, true, String(v));
    assert.equal(m.level, 'critical');
    assert.match(m.headline, /cannot read its recovery state/);
    assert.equal(m.f4.visible, true);
  }
  // a state object whose state is undefined behaves the same
  const states = pack();
  states[IDS.recovery_latch] = { attributes: {} };
  const m = card.deriveStatus(CFG, getter(states), NOW, { timeZone: 'UTC' });
  assert.equal(m.latched, true);
});

test('F4 progress: pending is attention, unconfirmed is critical, verified is quiet', () => {
  let m = derive({ f4_state: 'PENDING' });
  assert.equal(m.level, 'attention');
  assert.equal(m.f4.visible, true);
  assert.match(m.f4.stateText, /in progress/);
  m = derive({ f4_state: 'UNCONFIRMED' });
  assert.equal(m.level, 'critical');
  assert.match(m.headline, /could not be confirmed/);
  m = derive({ f4_state: 'VERIFIED' });
  assert.equal(m.level, 'ok');
  assert.equal(m.f4.visible, false);
  assert.match(m.f4.stateText, /two clear reads/);
});

test('leases make the F4 region visible and the sentence says what is running', () => {
  let m = derive({ gentle_active: 'on', auto_status: 'Charging at 60 A towards 80 %.' });
  assert.equal(m.level, 'active');
  assert.equal(m.headline, 'Gentle charging is running.');
  assert.equal(m.detail, 'Charging at 60 A towards 80 %.');
  assert.equal(m.f4.visible, true);
  assert.equal(m.f4.why, 'Gentle charging is open.');
  m = derive({ free_power_active: 'on' });
  assert.equal(m.headline, 'Free Power is running.');
  m = derive({ dump_active: 'on' });
  assert.equal(m.headline, 'Dump to Grid is running.');
  m = derive({ free_power_active: 'on', dump_active: 'on' });
  assert.equal(m.headline, 'Free Power and Dump to Grid are running.');
  assert.equal(m.f4.why, 'Free Power and Dump to Grid are open.');
});

test('the dead-man, an owed stop and unreadable flags each keep F4 visible', () => {
  assert.equal(derive({ deadman_armed: 'on' }).f4.visible, true);
  assert.equal(derive({ deadman_armed: 'on' }).f4.why, 'The dead-man timer is armed.');
  assert.equal(derive({ planned_stop_owed: 'on' }).f4.visible, true);
  for (const k of ['deadman_armed', 'gentle_active', 'free_power_active', 'dump_active']) {
    for (const v of ['unknown', 'unavailable', null]) {
      const m = derive({ [k]: v });
      assert.equal(m.f4.visible, true, `${k}=${v}`);
      assert.ok(m.notes.length >= 1, `${k}=${v}`);
    }
  }
});

test('F4 stays visible when always is configured, and is disabled when the button is down', () => {
  const m = derive({}, { ...CFG, f4_always: true });
  assert.equal(m.f4.visible, true);
  assert.equal(m.f4.why, 'Always available.');
  assert.equal(m.f4.enabled, false, 'fixture button state is unknown');
  const up = card.deriveStatus(CFG, getter(pack({ gentle_active: 'on', f4_button: '2026-12-12T19:00:00+00:00' })), NOW);
  assert.equal(up.f4.enabled, true);
  const missing = card.deriveStatus(CFG, getter(pack({ gentle_active: 'on', f4_button: null })), NOW);
  assert.equal(missing.f4.enabled, false);
  assert.match(missing.f4.disabledText, /not available/);
});

test('alerts, owed and overdue stops, inhibits and overrides', () => {
  assert.equal(derive({ alert_active: 'on' }).level, 'attention');
  let m = derive({ planned_stop_owed: 'on' });
  assert.equal(m.level, 'notice');
  m = derive({ planned_stop_owed: 'on', baseline_tick_overdue: 'on' });
  assert.equal(m.level, 'attention');
  assert.match(m.headline, /overdue/);
  m = derive({ start_inhibit: 'SKIP_TONIGHT' });
  assert.equal(m.level, 'notice');
  assert.equal(m.headline, 'Skip tonight is on: no charge will start tonight.');
  m = derive({ start_inhibit: 'HOLD_BATTERY,CT_UNTRUSTED,SOMETHING_NEW' });
  assert.equal(m.headline, 'Hold battery is on: the battery is being kept where it is.');
  assert.equal(m.detail, '2 more reasons are on the Geek dashboard.');
  m = derive({ start_inhibit: 'SOMETHING_NEW' });
  assert.equal(m.headline, 'A start inhibit is active (SOMETHING_NEW).');
  m = derive({ plan_export_hold: { state: 'held', attributes: { held_by: ['Skip tonight', 'Hold battery'] } } });
  assert.equal(m.headline, 'Override on: Skip tonight, Hold battery.');
  m = derive({ plan_export_hold: { state: 'held', attributes: {} } });
  assert.equal(m.headline, 'An override is on.');
});

test('priority: latch beats F4 beats alert beats lease beats inhibit', () => {
  const all = { recovery_latch: 'on', f4_state: 'PENDING', alert_active: 'on', gentle_active: 'on', start_inhibit: 'SKIP_TONIGHT' };
  assert.equal(derive(all).level, 'critical');
  assert.equal(derive({ ...all, recovery_latch: 'off' }).level, 'attention');
  assert.match(derive({ ...all, recovery_latch: 'off' }).headline, /Stopping grid charging/);
  assert.match(derive({ ...all, recovery_latch: 'off', f4_state: 'NONE' }).headline, /alert is active/);
  assert.match(derive({ ...all, recovery_latch: 'off', f4_state: 'NONE', alert_active: 'off' }).headline, /Gentle charging is running/);
  assert.match(derive({ ...all, recovery_latch: 'off', f4_state: 'NONE', alert_active: 'off', gentle_active: 'off' }).headline, /Skip tonight/);
});

test('readiness texts and blockers in plain words, with unknown tokens tolerated', () => {
  let m = derive({ readiness: 'NOT_READY', readiness_blockers: 'AUTOMATION_DISABLED,LEGACY_NOT_RETIRED,NO_HEADROOM' });
  assert.equal(m.tonight.readinessText, 'Not ready: Gentle automation is switched off; an older writer (SmartDeye) is not yet confirmed retired (and 1 more)');
  m = derive({ readiness: 'NOT_READY', readiness_blockers: 'SOME_FUTURE_TOKEN' });
  assert.equal(m.tonight.readinessText, 'Not ready: condition SOME_FUTURE_TOKEN');
  m = derive({ readiness: 'ATTENDED_READY' });
  assert.equal(m.tonight.readinessText, 'Ready when you are (attended)');
  m = derive({ readiness: 'unavailable' });
  assert.equal(m.tonight.readinessText, 'Readiness cannot be read');
  m = derive({ readiness: 'WEIRD' });
  assert.match(m.tonight.readinessText, /^Readiness WEIRD$/);
  for (const t of Object.keys(card.BLOCKER_TEXT)) assert.ok(card.BLOCKER_TEXT[t].length < 90, t);
  assert.equal(Object.keys(card.BLOCKER_TEXT).length, 17, 'the contract lists 17 readiness tokens');
});

test('tonight: target range, basis texts and the intelligence chip', () => {
  assert.equal(derive({ target_soc: '101' }).tonight.target, null);
  assert.equal(derive({ target_soc: '-1' }).tonight.target, null);
  assert.equal(derive({ target_soc: 'abc' }).tonight.target, null);
  assert.equal(derive({ target_soc: '0' }).tonight.target, 0, '0 is a valid owner target');
  assert.equal(derive({ target_soc: '79.6' }).tonight.target, 80);
  for (const [k, v] of Object.entries(card.BASIS_TEXT)) assert.equal(derive({ target_basis: k }).tonight.basis, v);
  assert.equal(derive({ target_basis: 'NEW_BASIS' }).tonight.basis, 'new_basis');
  assert.equal(derive({ intent_status: 'STALE' }).tonight.intentText, '');
  assert.equal(derive({ intent_target: '120' }).tonight.intentText, '');
  assert.equal(derive({ intent_target: '85' }).tonight.intentText, 'Intelligence suggests 85 %');
  const gone = derive({ target_soc: null, window_start: null, window_end: null, readiness: null }).tonight;
  assert.equal(gone.target, null);
  assert.equal(gone.windowText, null);
  assert.equal(gone.readinessText, 'Readiness cannot be read', 'a configured entity that is missing is said, not hidden');
});

test('window text: tonight, tomorrow, now, over, later dates, time zones', () => {
  const t = (iso) => Date.parse(iso);
  const wt = (s, e, now, tz = 'UTC') => card.windowText(t(s), t(e), t(now), tz);
  assert.equal(wt('2026-12-13T00:30:00Z', '2026-12-13T05:30:00Z', '2026-12-12T20:00:00Z'), 'tonight 00:30 to 05:30');
  assert.equal(wt('2026-12-13T00:30:00Z', '2026-12-13T05:30:00Z', '2026-12-12T09:00:00Z'), 'tomorrow 00:30 to 05:30');
  assert.equal(wt('2026-12-12T23:00:00Z', '2026-12-13T05:30:00Z', '2026-12-12T20:00:00Z'), 'today 23:00 to 05:30');
  assert.equal(wt('2026-12-13T00:30:00Z', '2026-12-13T05:30:00Z', '2026-12-13T01:00:00Z'), 'now until 05:30');
  assert.equal(wt('2026-12-13T00:30:00Z', '2026-12-13T05:30:00Z', '2026-12-13T07:00:00Z'), 'last window ended 05:30');
  assert.match(wt('2026-12-15T00:30:00Z', '2026-12-15T05:30:00Z', '2026-12-12T20:00:00Z'), /^Tue 15\/12 00:30 to 05:30$/);
  // the same instants in a zone one hour ahead (summer time): 00:30 UTC is 01:30 local
  assert.equal(wt('2026-07-13T00:30:00Z', '2026-07-13T05:30:00Z', '2026-07-12T20:00:00Z', 'Europe/London'), 'tonight 01:30 to 06:30');
  assert.equal(card.windowText(null, 5, 1), null);
  assert.equal(card.parseTime('not a time'), null);
  assert.equal(card.parseTime(''), null);
});

test('text hygiene: sentences are plain ASCII, bounded, and never advise END, Force, Accept or a raise', () => {
  const scenarios = [
    {}, { recovery_latch: 'on', recovery_banner: 'x'.repeat(500) }, { recovery_latch: 'on', recovery_banner: 'caf\u00e9 \u2014 tea' },
    { f4_state: 'PENDING' }, { f4_state: 'UNCONFIRMED' }, { gentle_active: 'on' }, { free_power_active: 'on', dump_active: 'on' },
    { alert_active: 'on' }, { planned_stop_owed: 'on' }, { planned_stop_owed: 'on', baseline_tick_overdue: 'on' },
    { start_inhibit: 'RECOVERY_LATCH,SKIP_TONIGHT' }, { readiness: 'NOT_READY', readiness_blockers: Object.keys(card.BLOCKER_TEXT).join(',') },
    { plan_export_hold: { state: 'held', attributes: { held_by: ['Skip tonight'] } } },
  ];
  const advice = /\b(END|Force|Accept|START|raise|increase)\b/;
  for (const s of scenarios) {
    const m = derive(s);
    for (const text of [m.headline, m.detail, m.tonight.readinessText, ...m.chips.map((c) => c.text), ...m.notes, m.f4.why]) {
      assert.match(text, /^[\x20-\x7e]*$/, `ASCII: ${JSON.stringify(s)}`);
      assert.ok(text.length <= 260, `bounded: ${JSON.stringify(s)}`);
      assert.doesNotMatch(text, advice, `no advice: ${text}`);
    }
    assert.ok(m.headline.length <= card.MAX_TEXT, 'headline is at most 200 characters');
  }
  for (const t of Object.values(card.INHIBIT_TEXT)) assert.doesNotMatch(t, advice);
});

test('clean() strips non-ASCII, collapses space, bounds the length', () => {
  assert.equal(card.clean('a\u2014b  c\n d'), 'a b c d');
  assert.equal(card.clean('x'.repeat(300)).length, 200);
  assert.equal(card.clean(null), '');
  assert.equal(card.esc('<a href="x">&\'</a>'), '&lt;a href=&quot;x&quot;&gt;&amp;&#39;&lt;/a&gt;');
});
