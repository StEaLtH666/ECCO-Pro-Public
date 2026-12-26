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
  // UI3 (copy deck 5.1.1, SS-03): the headline is the honest 'may NOT have stopped' and the text names the inverter display action
  assert.equal(m.headline, 'Grid charging may NOT have stopped. ECCO is retrying.');
  assert.equal(m.detail, 'At the inverter display, untick Grid on every slot now.');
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
  // UI3 (Production words, copy deck 5.1.1 SS-23): 'dead-man' is the 5-minute safety timer
  assert.equal(derive({ deadman_armed: 'on' }).f4.why, 'The 5-minute safety timer is armed. It stops grid charging by itself if Home Assistant is lost.');
  assert.equal(derive({ planned_stop_owed: 'on' }).f4.visible, true);
  for (const k of ['deadman_armed', 'gentle_active', 'free_power_active', 'dump_active']) {
    for (const v of ['unknown', 'unavailable', null]) {
      const m = derive({ [k]: v });
      assert.equal(m.f4.visible, true, `${k}=${v}`);
      assert.ok(m.notes.length >= 1, `${k}=${v}`);
    }
  }
});

test('F4 stays visible when always is configured; the button is enabled unless it is missing or unavailable', () => {
  // UI-01: this test used to pin "unknown = disabled", which greyed STOP GRID CHARGING from the flash until its first press.
  const m = derive({}, { ...CFG, f4_always: true });
  assert.equal(m.f4.visible, true);
  assert.equal(m.f4.why, 'Always available.');
  assert.equal(m.f4.enabled, true, 'the fixture button reads unknown (never pressed): pressable');
  assert.equal(m.f4.disabledText, '');
  const up = card.deriveStatus(CFG, getter(pack({ gentle_active: 'on', f4_button: '2026-12-12T19:00:00+00:00' })), NOW);
  assert.equal(up.f4.enabled, true);
  for (const v of ['unavailable', null]) {
    const down = card.deriveStatus(CFG, getter(pack({ gentle_active: 'on', f4_button: v })), NOW);
    assert.equal(down.f4.enabled, false, String(v));
    assert.match(down.f4.disabledText, /not available/);
  }
});

test('UI-01: a button that was never pressed reads unknown and is pressable; only missing and unavailable are not', () => {
  const one = (state) => card.readEntity(CFG, getter(pack({ f4_button: state })), 'f4_button');
  assert.equal(card.buttonAvailable(one('unknown')), true, 'never pressed');
  assert.equal(card.buttonAvailable(one('2026-12-12T19:00:00+00:00')), true, 'pressed before');
  assert.equal(card.buttonAvailable(one('unavailable')), false);
  assert.equal(card.buttonAvailable(one(null)), false, 'missing entity');
  assert.equal(card.buttonAvailable(card.readEntity({ entities: {} }, getter({}), 'f4_button')), false, 'not configured');
  assert.equal(card.buttonAvailable(null), false);
  assert.equal(card.buttonStatePressable({ state: 'unknown' }), true);
  assert.equal(card.buttonStatePressable({ state: 'unavailable' }), false);
  assert.equal(card.buttonStatePressable({ state: undefined }), false);
  assert.equal(card.buttonStatePressable({ state: null }), false);
  assert.equal(card.buttonStatePressable(undefined), false);
  // the rule is for the button only: an unreadable LATCH is still latched, an unknown sensor is still down
  assert.equal(derive({ recovery_latch: 'unknown' }).latched, true);
  assert.equal(card.readEntity(CFG, getter(pack({ f4_state: 'unknown' })), 'f4_state').down, true);
  // an install-day house: every lease off, the F4 button never pressed, a lease opens -> the stop is enabled at once
  for (const lease of ['gentle_active', 'free_power_active', 'dump_active']) {
    const m = derive({ [lease]: 'on', f4_button: 'unknown' });
    assert.equal(m.f4.visible, true, lease);
    assert.equal(m.f4.enabled, true, lease);
  }
  assert.equal(derive({ recovery_latch: 'on', f4_button: 'unknown' }).f4.enabled, true);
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

test('UI-02: a configured safety input that cannot be read withholds the green All clear and says what it cannot read', () => {
  const keys = ['alert_active', 'f4_state', 'planned_stop_owed', 'baseline_tick_overdue', 'start_inhibit', 'plan_export_hold',
    'gentle_active', 'free_power_active', 'dump_active', 'deadman_armed'];
  assert.deepEqual(card.WATCHED_INPUTS.map((w) => w[0]).sort(), [...keys].sort(), 'the watched list is exactly the ten inputs');
  for (const key of keys) {
    for (const v of ['unknown', 'unavailable', null]) {
      const m = derive({ [key]: v });
      assert.equal(m.level, 'attention', `${key}=${v}`);
      assert.match(m.headline, /^ECCO cannot read /, `${key}=${v}`);
      assert.match(m.headline, /so it cannot say that all is clear\.$/);
      assert.doesNotMatch(m.headline, /All clear|nothing needs you/, `${key}=${v}`);
      assert.match(m.detail, /Geek dashboard shows which sensor/);
    }
  }
  // several at once are listed, at most three named
  let m = derive({ alert_active: 'unavailable', planned_stop_owed: null });
  assert.equal(m.headline, 'ECCO cannot read the alert flag and the owed-stop flag, so it cannot say that all is clear.');
  m = derive({ alert_active: null, planned_stop_owed: null, baseline_tick_overdue: null, start_inhibit: null, plan_export_hold: null });
  assert.equal(m.headline, 'ECCO cannot read the alert flag, the owed-stop flag, the overdue-stop flag and 2 more, so it cannot say that all is clear.');
  // an input that is not configured is not an input the strip depends on
  const bare = card.deriveStatus({ entities: { recovery_latch: IDS.recovery_latch, f4_button: IDS.f4_button } }, getter(pack()), NOW, { timeZone: 'UTC' });
  assert.equal(bare.level, 'ok');
  // a real state still wins over the unreadable-input sentence, which then only adds a note
  m = derive({ gentle_active: 'on', alert_active: 'unavailable' });
  assert.equal(m.level, 'active');
  assert.equal(m.headline, 'Gentle charging is running.');
  assert.ok(m.notes.includes('Cannot be read right now: the alert flag.'), m.notes.join('|'));
  m = derive({ alert_active: 'on', planned_stop_owed: 'unknown' });
  assert.equal(m.level, 'attention');
  assert.match(m.headline, /alert is active/);
  assert.ok(m.notes.some((n) => /owed-stop flag/.test(n)));
  m = derive({ start_inhibit: 'SKIP_TONIGHT', baseline_tick_overdue: 'unavailable' });
  assert.equal(m.level, 'notice');
  assert.ok(m.notes.some((n) => /overdue-stop flag/.test(n)));
  // the latch rule above all: a latched strip stays critical and says its own sentence
  m = derive({ recovery_latch: 'on', alert_active: 'unavailable' });
  assert.equal(m.level, 'critical');
  assert.equal(m.notes.length, 0);
  // everything readable again: the calm evening is green again
  assert.equal(derive().level, 'ok');
});

test('UI-02: while readiness lists a profile, recovery or data-trust blocker the strip does not say nothing needs you', () => {
  for (const b of card.SAFETY_BLOCKERS) {
    const m = derive({ readiness: 'NOT_READY', readiness_blockers: b });
    assert.equal(m.level, 'notice', b);
    assert.equal(m.headline, `ECCO is watching, but Gentle charging is not ready: ${card.BLOCKER_TEXT[b]}.`, b);
    assert.doesNotMatch(m.headline, /nothing needs you/);
  }
  let m = derive({ readiness: 'NOT_READY', readiness_blockers: 'OUTSIDE_WINDOW,PROFILE_NOT_VALID,URM_NOT_READY' });
  assert.equal(m.headline, 'ECCO is watching, but Gentle charging is not ready: the saved profile is not valid.');
  assert.equal(m.detail, '1 more reason are on the Geek dashboard.');
  // UI5 (D3): an ordinary blocker with automation ON is a note with its first reason: never a green All clear beside an amber Not ready
  for (const b of ['OUTSIDE_WINDOW', 'LEGACY_NOT_RETIRED', 'OWNER_NOT_PRESENT', 'UNATTENDED_NOT_ALLOWED', 'ALERT_DRILL_STALE', 'PLAN_INVALID']) {
    const n = derive({ readiness: 'NOT_READY', readiness_blockers: b });
    assert.equal(n.level, 'notice', b);
    assert.equal(n.headline, `ECCO is watching, but Gentle charging is not ready: ${card.BLOCKER_TEXT[b]}.`, b);
    assert.equal(n.posture, null, b);
    assert.equal(n.levelLabel, 'Note', b);
  }
  // ... and automation switched OFF is the calm protection posture: still the closed ok level, never amber, no Not ready chip
  for (const list of ['AUTOMATION_DISABLED', 'AUTOMATION_DISABLED,PLAN_INVALID,LEGACY_NOT_RETIRED,OWNER_NOT_PRESENT,UNATTENDED_NOT_ALLOWED']) {
    const n = derive({ readiness: 'NOT_READY', readiness_blockers: list });
    assert.equal(n.level, 'ok', list);
    assert.equal(n.posture, 'protection', list);
    assert.equal(n.levelLabel, 'Protection on', list);
    assert.equal(n.headline, card.POSTURE_TEXT, list);
    assert.deepEqual(n.chips.filter((c) => /Not ready/.test(c.text)), [], list);
    assert.ok(n.chips.some((c) => c.text === 'Automatic charging: off' && c.tone === 'info'), list);
  }
  // a ready house, and a blocker token that is only listed while READY (never), stay green
  assert.equal(derive({ readiness: 'UNATTENDED_READY', readiness_blockers: 'PROFILE_NOT_VALID' }).level, 'ok');
  // unreadable inputs come first when both apply
  m = derive({ readiness: 'NOT_READY', readiness_blockers: 'PROFILE_NOT_VALID', alert_active: 'unavailable' });
  assert.match(m.headline, /^ECCO cannot read the alert flag/);
  // a safety blocker beside automation OFF is not calm: the safety sentence wins and there is no protection posture
  m = derive({ readiness: 'NOT_READY', readiness_blockers: 'AUTOMATION_DISABLED,PROFILE_NOT_VALID' });
  assert.equal(m.level, 'notice');
  assert.equal(m.posture, null);
  assert.match(m.headline, /the saved profile is not valid/);
  // a real lease or inhibit sentence is not replaced
  assert.match(derive({ readiness: 'NOT_READY', readiness_blockers: 'PROFILE_NOT_VALID', start_inhibit: 'SKIP_TONIGHT' }).headline, /Skip tonight/);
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
  // the contract lists 17 readiness tokens and, since ramp25 round 3, an 18th for the unattended list: RESTORE_MODE_NOT_FULL (see the next test)
  assert.equal(Object.keys(card.BLOCKER_TEXT).length, 18, 'the 17 contract tokens and RESTORE_MODE_NOT_FULL');
});

test('RESTORE_MODE_NOT_FULL (unattended list only): plain words in the headline and the tonight line; an ordinary note, never a safety alarm', () => {
  const words = 'the dongle recovery mode is not FULL (set it to FULL in the Recovery panel)';
  assert.equal(card.BLOCKER_TEXT.RESTORE_MODE_NOT_FULL, words);
  // the owner's word is recovery mode (the Recovery panel button reads "Set recovery mode FULL"): no blocker sentence says restore mode
  assert.match(words, /recovery mode/);
  for (const w of Object.values(card.BLOCKER_TEXT)) assert.doesNotMatch(w, /restore mode/i, w);
  assert.equal(card.blockerText('RESTORE_MODE_NOT_FULL'), words);
  assert.doesNotMatch(card.blockerText('RESTORE_MODE_NOT_FULL'), /condition|RESTORE_MODE/);
  // alone: the first reason in the headline, the same words in the tonight line
  const m = derive({ readiness: 'NOT_READY', readiness_blockers: 'RESTORE_MODE_NOT_FULL' });
  assert.equal(m.level, 'notice');
  assert.equal(m.headline, `ECCO is watching, but Gentle charging is not ready: ${words}.`);
  assert.equal(m.tonight.readinessText, `Not ready: ${words}`);
  assert.equal(m.posture, null);
  // listed last, as the package lists it: it is the first reason only when nothing before it fails, and it is counted when it is not the first
  const last = derive({ readiness: 'NOT_READY', readiness_blockers: 'ALERT_DRILL_STALE,RESTORE_MODE_NOT_FULL' });
  assert.equal(last.tonight.readinessText, `Not ready: the alert drill is more than 30 days old; ${words}`);
  const third = derive({ readiness: 'NOT_READY', readiness_blockers: 'UNATTENDED_NOT_ALLOWED,ALERT_DRILL_STALE,RESTORE_MODE_NOT_FULL' });
  assert.match(third.tonight.readinessText, /\(and 1 more\)$/);
  // it is not one of the safety-footing blockers: the owner's calm protection posture (Gentle automation off) is not turned amber by it
  assert.equal(card.SAFETY_BLOCKERS.includes('RESTORE_MODE_NOT_FULL'), false);
  const calm = derive({ readiness: 'NOT_READY', readiness_blockers: 'AUTOMATION_DISABLED,RESTORE_MODE_NOT_FULL' });
  assert.equal(calm.level, 'ok');
  assert.equal(calm.posture, 'protection');
  // ready states never print it
  assert.equal(derive({ readiness: 'UNATTENDED_READY', readiness_blockers: 'NONE' }).tonight.readinessText, 'Ready to run unattended');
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
    { alert_active: 'unavailable' }, { gentle_active: 'on', alert_active: null, planned_stop_owed: 'unknown' },
    { readiness: 'NOT_READY', readiness_blockers: 'PROFILE_NOT_VALID,URM_NOT_READY,IMPORT_DATA_UNTRUSTED' },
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

test('UI5 D3: real alarms keep priority over the protection posture (latch, stop, alert, lease, outage, inhibit, unreadable input)', () => {
  const off = { readiness: 'NOT_READY', readiness_blockers: 'AUTOMATION_DISABLED' };
  assert.equal(derive(off).posture, 'protection');
  for (const [name, over, level] of [
    ['latch', { recovery_latch: 'on' }, 'critical'],
    ['stop unconfirmed', { f4_state: 'UNCONFIRMED' }, 'critical'],
    ['stop pending', { f4_state: 'PENDING' }, 'attention'],
    ['alert', { alert_active: 'on' }, 'attention'],
    ['overdue stop', { baseline_tick_overdue: 'on' }, 'attention'],
    ['lease', { gentle_active: 'on' }, 'active'],
    ['owed stop', { planned_stop_owed: 'on' }, 'notice'],
    ['start inhibit', { start_inhibit: 'SKIP_TONIGHT' }, 'notice'],
    ['unreadable input', { alert_active: 'unavailable' }, 'attention'],
  ]) {
    const m = derive({ ...off, ...over });
    assert.equal(m.level, level, name);
    assert.equal(m.posture, null, name);
    assert.notEqual(m.levelLabel, 'Protection on', name);
  }
  // a grid outage (the grid-connected flag exactly off) beats the posture too
  const GRID = 'binary_sensor.example_grid_connected';
  const cfg = { ...CFG, entities: { ...IDS, grid_connected: GRID } };
  const states = pack(off);
  states[GRID] = { state: 'off', attributes: {} };
  const out = card.deriveStatus(cfg, getter(states), NOW, { timeZone: 'UTC' });
  assert.equal(out.level, 'attention');
  assert.equal(out.posture, null);
  assert.match(out.headline, /Grid outage/);
});

test('UI5 D3: a ready house stays All clear; readiness that cannot be read is a note, not a green All clear', () => {
  for (const r of ['UNATTENDED_READY', 'ATTENDED_READY']) {
    const m = derive({ readiness: r });
    assert.equal(m.level, 'ok', r);
    assert.equal(m.posture, null, r);
    assert.equal(m.levelLabel, 'All clear', r);
  }
  const unreadable = derive({ readiness: 'unavailable' });
  assert.equal(unreadable.level, 'notice');
  assert.match(unreadable.headline, /cannot be read/);
  assert.equal(derive({ readiness: 'WEIRD' }).level, 'notice');
});

test('UI5 C5: hide_chips accepts only tonight and intent', () => {
  assert.equal(card.validateConfig({ ...CFG, hide_chips: ['tonight', 'intent'] }).ok, true);
  assert.equal(card.validateConfig({ ...CFG, hide_chips: [] }).ok, true);
  assert.equal(card.validateConfig({ ...CFG, hide_chips: ['readiness'] }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, hide_chips: 'tonight' }).ok, false);
  assert.deepEqual([...card.HIDEABLE_CHIPS], ['tonight', 'intent']);
});
