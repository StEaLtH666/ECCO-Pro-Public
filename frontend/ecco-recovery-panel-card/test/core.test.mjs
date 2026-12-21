import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { card, CFG, IDS, SCRIPTS, NOW, pack, getter, derive, HOLD, RECOVERED } from './helpers.mjs';

test('config validation: required keys, unknown keys, domains and scripts', () => {
  assert.equal(card.validateConfig(CFG).ok, true);
  const minimal = { entities: { recovery_state: IDS.recovery_state, recovery_required: IDS.recovery_required, f4_button: IDS.f4_button } };
  assert.equal(card.validateConfig(minimal).ok, true);
  assert.equal(card.validateConfig(null).ok, false);
  assert.match(card.validateConfig({ entities: {} }).errors.join(' '), /recovery_state is required/);
  assert.equal(card.validateConfig({ entities: { ...IDS, bogus: 'sensor.x' } }).ok, false);
  assert.equal(card.validateConfig({ entities: { ...IDS, f4_button: 'switch.example' } }).ok, false);
  assert.equal(card.validateConfig({ entities: { ...IDS, gentle_recovery_arm: 'button.example' } }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, scripts: { restore_profile: 'sensor.x' } }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, scripts: { bogus: 'script.x' } }).ok, false);
  assert.equal(card.validateConfig({ ...CFG, scripts: [] }).ok, false);
});

test('idle house: clear, nothing held, controls limited to what makes sense', () => {
  const m = derive();
  assert.equal(m.level, 'clear');
  assert.equal(m.latched, false);
  assert.equal(m.state, 'NONE');
  assert.match(m.stateText, /idle and supervised/);
  assert.equal(m.mode, 'PROTECT_ONLY');
  assert.deepEqual(m.held, []);
  assert.equal(m.readiness.ok, true);
  assert.equal(m.actions.reactivate.enabled, false, 'nothing is latched');
  assert.equal(m.actions.accept.enabled, false);
  assert.equal(m.actions.restore.enabled, true);
  assert.equal(m.actions.restore.phrase, 'Restore the saved profile (generation 7)');
  assert.equal(m.actions.mode_full.enabled, true);
  assert.equal(m.actions.mode_protect.enabled, false, 'already PROTECT_ONLY');
  assert.equal(m.actions.end_lease.enabled, true);
  assert.equal(m.actions.gentle_force.enabled, false);
  assert.match(m.actions.gentle_force.why, /Arm first/);
});

test('unknown is never off: an unreadable latch is latched', () => {
  for (const v of ['unknown', 'unavailable', null]) {
    const m = derive({ recovery_required: v });
    assert.equal(m.latched, true, String(v));
    assert.equal(m.latchDown, true);
  }
  assert.equal(derive({ recovery_state: 'unavailable', recovery_required: 'off' }).level, 'unknown');
});

test('UI-05: a latched or unreadable latch is never a clear card, whatever the state sensor says', () => {
  // the mutant "level clear when the state reads NONE, whatever the latch" passed every earlier test
  assert.equal(derive().level, 'clear', 'the idle house is clear');
  for (const v of ['unknown', 'unavailable', null, 'on']) {
    const m = derive({ recovery_state: 'NONE', recovery_required: v });
    assert.equal(m.level, 'hold', `state NONE with latch ${v}`);
    assert.equal(m.latched, true, String(v));
  }
  assert.match(card.renderPanel(derive({ recovery_state: 'NONE', recovery_required: 'unavailable' })), /data-level="hold"/);
  assert.doesNotMatch(card.renderPanel(derive({ recovery_state: 'NONE', recovery_required: 'unknown' })), /data-level="clear"/);
});

test('UI-01: a never-pressed button reads unknown and is pressable; only a missing or unavailable button is not', () => {
  const one = (key, state) => card.readEntity(CFG, getter(pack({ [key]: state })), key);
  assert.equal(card.buttonAvailable(one('f4_button', 'unknown')), true, 'never pressed');
  assert.equal(card.buttonAvailable(one('f4_button', '2026-12-12T19:00:00+00:00')), true, 'pressed before');
  assert.equal(card.buttonAvailable(one('f4_button', 'unavailable')), false);
  assert.equal(card.buttonAvailable(one('f4_button', null)), false, 'missing entity');
  assert.equal(card.buttonAvailable(card.readEntity({ entities: {} }, getter({}), 'end_lease')), false, 'not configured');
  assert.equal(card.buttonAvailable(null), false);
  assert.equal(card.buttonStatePressable({ state: 'unknown' }), true);
  assert.equal(card.buttonStatePressable({ state: 'unavailable' }), false);
  assert.equal(card.buttonStatePressable({ state: null }), false);
  assert.equal(card.buttonStatePressable({ state: undefined }), false);
  assert.equal(card.buttonStatePressable(undefined), false);
});

test('UI-01: STOP GRID CHARGING, both END buttons and the two Gentle recovery buttons are enabled while they read unknown (install day)', () => {
  // the install-day house: every new button entity has never been pressed
  const fresh = { f4_button: 'unknown', end_lease: 'unknown', end_keep_stopped: 'unknown', gentle_force_restore: 'unknown', gentle_accept: 'unknown' };
  const m = derive(fresh);
  assert.equal(m.f4.enabled, true, 'F4');
  assert.equal(m.actions.end_lease.enabled, true, 'END lease');
  assert.equal(m.actions.end_keep.enabled, true, 'END and keep grid stopped');
  assert.equal(m.actions.gentle_force.enabled, false, 'force needs the arm first');
  assert.equal(m.actions.gentle_accept.enabled, false, 'accept needs the arm first');
  const armed = derive({ ...fresh, gentle_recovery_arm: 'on' });
  assert.equal(armed.actions.gentle_force.enabled, true, 'force, armed, never pressed');
  assert.equal(armed.actions.gentle_accept.enabled, true, 'accept, armed, never pressed');
  // unavailable and missing stay disabled, each with its own reason
  for (const [key, id, arm] of [['f4_button', null, false], ['end_lease', 'end_lease', false], ['end_keep_stopped', 'end_keep', false], ['gentle_force_restore', 'gentle_force', true], ['gentle_accept', 'gentle_accept', true]]) {
    for (const v of ['unavailable', null]) {
      const d = derive({ [key]: v, ...(arm ? { gentle_recovery_arm: 'on' } : {}) });
      if (id === null) assert.equal(d.f4.enabled, false, `${key}=${v}`);
      else {
        assert.equal(d.actions[id].enabled, false, `${key}=${v}`);
        assert.match(d.actions[id].why, /not available/, `${key}=${v}`);
      }
    }
  }
  // the arm is a SWITCH: unknown there is still an unreadable value, so the arm and the tools behind it stay off
  assert.equal(derive({ gentle_recovery_arm: 'unknown' }).actions.gentle_arm.enabled, false);
  assert.equal(derive({ gentle_recovery_arm: 'unknown', gentle_force_restore: 'unknown' }).actions.gentle_force.enabled, false);
});

test('states map to levels and plain sentences', () => {
  assert.equal(derive({ recovery_state: 'PROTECTING', recovery_required: 'on', recovery_step: 'R1 step 2 of 3' }).level, 'active');
  assert.equal(derive({ recovery_state: 'RESTORING', recovery_required: 'on' }).level, 'active');
  assert.equal(derive({ recovery_state: 'PROTECTED', recovery_required: 'on' }).level, 'hold');
  assert.equal(derive(RECOVERED).level, 'hold');
  assert.equal(derive(HOLD).level, 'fault');
  assert.equal(derive({ recovery_unresolved_fault: 'on' }).level, 'fault', 'an unresolved fault always wins');
  assert.equal(derive({ recovery_state: 'FUTURE_STATE', recovery_required: 'on' }).level, 'hold', 'an unknown token is treated as the restrictive reading');
  assert.match(derive({ recovery_state: 'FUTURE_STATE', recovery_required: 'on' }).stateText, /FUTURE_STATE/);
  for (const s of ['NONE', 'PROTECTING', 'RESTORING', 'PROTECTED', 'PROTECTIVE_HOLD', 'RECOVERED']) assert.ok(card.STATE_TEXT[s], s);
});

test('the record: a protective hold lists what is held back and why, in words', () => {
  const m = derive(HOLD);
  assert.deepEqual(m.held.map((h) => h.label), ['grid charge current', 'slot 1 grid source']);
  assert.deepEqual(m.held.map((h) => h.reasonText), ['raise no headroom', 'ct untrusted']);
  assert.equal(m.fault, 'R_RAISE_NO_HEADROOM');
  assert.equal(m.seq, 4);
  assert.match(m.started, /Dec/);
  assert.match(m.reasonText, /silent for 5 minutes/);
  assert.match(m.resultText, /part of the restore is held back/);
});

test('re-activation: only when latched AND the firmware says ready; the reason says why not', () => {
  const ok = derive(RECOVERED);
  assert.equal(ok.actions.reactivate.enabled, true);
  assert.equal(ok.actions.reactivate.phrase, 'Re-activate after event 4');
  assert.equal(ok.actions.accept.enabled, true);
  const notReady = derive({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'SUPERVISION_NOT_STABLE,CT_NOT_FRESH' });
  assert.equal(notReady.actions.reactivate.enabled, false);
  assert.match(notReady.actions.reactivate.why, /Not ready: SUPERVISION_NOT_STABLE, CT_NOT_FRESH/);
  assert.deepEqual(notReady.readiness.checks.filter((c) => c.state === 'fail').map((c) => c.token), ['SUPERVISION_NOT_STABLE', 'CT_NOT_FRESH']);
  assert.equal(derive({ ...RECOVERED, recovery_readiness: 'unavailable' }).readiness.checks.every((c) => c.state === 'unknown'), true);
  assert.deepEqual(derive({ ...RECOVERED, recovery_readiness: 'NEW_CHECK' }).readiness.extra, ['NEW_CHECK']);
  assert.equal(derive({ ...RECOVERED, recovery_ready: 'unavailable' }).actions.reactivate.enabled, false);
  assert.equal(derive({ ...RECOVERED, recovery_event_seq: 'x' }).actions.accept.enabled, false, 'no event number, no typed-in confirmation');
});

test('restore needs a valid profile with a readable generation; the configured script', () => {
  assert.equal(derive({ profile_state: 'INVALIDATED' }).actions.restore.enabled, false);
  assert.match(derive({ profile_state: 'INVALIDATED' }).actions.restore.why, /no valid saved profile/);
  assert.equal(derive({ profile_summary: 'id=zz' }).actions.restore.enabled, false);
  assert.match(derive({ profile_summary: 'id=zz' }).actions.restore.why, /generation cannot be read/);
  const noScripts = card.deriveRecovery({ entities: IDS }, getter(pack()), NOW);
  for (const id of ['restore', 'reactivate', 'accept', 'mode_full', 'mode_protect']) assert.equal(noScripts.actions[id].enabled, false, id);
});

test('modes: the one that is not current can be chosen', () => {
  const full = derive({ recovery_mode: 'FULL' });
  assert.equal(full.actions.mode_full.enabled, false);
  assert.equal(full.actions.mode_protect.enabled, true);
  assert.match(full.modeText, /FULL: restoring runs by itself/);
});

test('Gentle recovery tools need the arm to read on, and the arm itself only when it is off', () => {
  const armed = derive({ gentle_recovery_arm: 'on' });
  assert.equal(armed.actions.gentle_arm.enabled, false);
  assert.equal(armed.actions.gentle_force.enabled, true);
  assert.equal(armed.actions.gentle_accept.enabled, true);
  assert.equal(derive({ gentle_recovery_arm: 'unavailable' }).actions.gentle_arm.enabled, false);
  assert.equal(derive({ gentle_recovery_arm: 'unavailable' }).actions.gentle_force.enabled, false);
});

test('profile: targets shown as saved, bad lists refused, live match, defaults never substituted', () => {
  const p = derive().profile;
  assert.deepEqual(p.targets, [100, 5, 5, 0, 5, 5]);
  assert.equal(p.generation, 7);
  assert.equal(p.saves, '3');
  assert.equal(p.idShort, 'a1b2c3d4');
  assert.equal(p.normalA, 185);
  assert.equal(p.matchText, 'Inverter matches the saved profile');
  assert.equal(derive({ profile_targets: '100,5,5' }).profile.targets, null);
  assert.equal(derive({ profile_targets: '100,5,5,0,5,101' }).profile.targets, null);
  assert.equal(derive({ profile_targets: '0,0,0,0,0,0' }).profile.targets.join(), '0,0,0,0,0,0', 'deliberate zeros are shown, not replaced');
  assert.equal(derive({ profile_live_match: 'm=DRIFT;u=2;t=40' }).profile.unexplained, '2');
  assert.equal(derive({ profile_normal_current: 'unavailable' }).profile.normalA, null);
});

test('journal: the last event line and the last stop, planned versus emergency', () => {
  const j = derive().journal;
  assert.deepEqual(j.event, { seq: '9', up: '1234', kind: 'F4', reason: 'OWNER_STOP', result: 'VERIFIED', detail: 'slots 1' });
  assert.equal(derive({ last_event: 'garbage' }).journal.event, null);
  const planned = derive({ f4_last_reason: 'TARGET_REACHED', f4_last_slots: '1', f4_last_epoch: '1797000000' }).journal.f4;
  assert.equal(planned.planned, true);
  assert.match(planned.reasonText, /planned/);
  assert.equal(derive({ f4_last_reason: 'OWNER_STOP' }).journal.f4.planned, false);
  assert.equal(derive({ f4_last_reason: 'NONE' }).journal.f4.planned, null);
  assert.equal(derive({ f4_state: 'UNCONFIRMED' }).journal.f4.stateText, 'Last stop NOT confirmed, retrying');
  assert.deepEqual(derive().journal.counters.map((c) => `${c.label}=${c.value}`), ['Recoveries=4', 'F4 runs=6', 'Unexplained changes=0']);
});

test('parsers', () => {
  assert.deepEqual(card.parseKv('g=7;id=ab;x'), { g: '7', id: 'ab' });
  assert.deepEqual(card.parseKv(null), {});
  assert.deepEqual(card.parseHeldBack('NONE'), []);
  assert.deepEqual(card.parseHeldBack('r230:A;s2pwr:B'), [{ key: 'r230', reason: 'A' }, { key: 's2pwr', reason: 'B' }]);
  assert.equal(card.heldLabel('s3soc'), 'slot 3 target SOC');
  assert.equal(card.heldLabel('r244'), 'export mode');
  assert.equal(card.heldLabel('zzz'), 'setting zzz');
  assert.equal(card.epochText('0'), 'clock was not trusted');
  assert.equal(card.epochText('abc'), 'clock was not trusted');
  assert.match(card.epochText('1797000000', 'Europe/London'), /^\d\d \w{3}, \d\d:\d\d$/);
  assert.equal(card.parseEvent('nope'), null);
  assert.deepEqual(card.tokens('A, B;C'), ['A', 'B', 'C']);
});

test('the text tables cover every token of the contract', () => {
  const results = ['NONE', 'PREEMPTED_ONLY', 'PREEMPTED_NO_PROFILE', 'ALREADY_AT_PROFILE', 'APPLIED_VERIFIED', 'BLOCKED_LEASE_RESTORE_LOCKED', 'BLOCKED_MARKER_DIVERGENCE', 'BLOCKED_PROFILE_UNAVAILABLE',
    'BLOCKED_CONTEXT_MISMATCH', 'BLOCKED_LIVE_OUT_OF_DOMAIN', 'BLOCKED_SITE_CEILING', 'BLOCKED_APPLY_FAILED', 'PROTECTED_ONLY_BLOCKED_RAISE', 'PROTECTED_COMPLETE', 'PROTECTED_PARTIAL', 'BLOCKED_HEADROOM',
    'BLOCKED_CT', 'BLOCKED_PROTECT_UNCONFIRMED', 'BLOCKED_DUAL_OBLIGATION', 'DURABLE_LOST', 'ACCEPTED_BY_OWNER'];
  for (const r of results) assert.ok(card.RESULT_TEXT[r], r);
  const reasons = ['NONE', 'SUPERVISION_LOST', 'OPERATOR_APPLY', 'BOOT_OPEN_OBLIGATION', 'PLAN_LOST', 'SAFETY_TRIP', 'OWNER_STOP', 'OWNER_RESTORE', 'GRID_LOSS', 'PROTECTION_DATA_UNTRUSTED', 'OWNER_END_KEEP', 'BREACH_AT_FLOOR', 'HA_HAZARD',
    'RUNNER_HAZARD', 'TARGET_REACHED', 'WINDOW_END'];
  for (const r of reasons) assert.ok(card.REASON_TEXT[r], r);
  // CHANGED DELIBERATELY (VC-12 / F9, 16 Dec 2026): FIRMWARE_IDENTITY is gone. Round 4 removed the token from the firmware's readiness (it was never emitted); ten tokens remain.
  assert.deepEqual(card.READINESS_CHECKS.map((c) => c[0]), ['SUPERVISION_NOT_STABLE', 'PROFILE_NOT_VALID', 'PROFILE_GENERATION_CHANGED', 'RESULT_NOT_VERIFIED', 'OBLIGATION_OPEN', 'UNEXPLAINED_CHANGE', 'CT_NOT_FRESH',
    'CLOCK_NOT_TRUSTED', 'GRID_DISCONNECTED', 'PROTECTION_UNTRUSTED']);
  for (const s of ['NOT_CAPTURED', 'VALID', 'INVALIDATED', 'CORRUPT', 'CORRUPT_DOMAIN', 'UNREADABLE', 'PROFILE_LOST', 'SAVE_UNCONFIRMED', 'PROFILE_STALE']) assert.ok(card.PROFILE_STATE_TEXT[s], s);
  for (const s of ['MATCH', 'DRIFT', 'CONTEXT', 'EXPORT', 'OUT_OF_DOMAIN', 'PAUSED', 'PAUSED_IO', 'UNKNOWN']) assert.ok(card.MATCH_TEXT[s], s);
});

test('texts are plain ASCII and bounded; state and result sentences never advise a raise, START or a control', () => {
  const advice = /\b(press|click|raise|increase|start)\b/i;
  for (const t of [...Object.values(card.STATE_TEXT), ...Object.values(card.RESULT_TEXT), ...Object.values(card.MATCH_TEXT)]) {
    assert.match(t, /^[\x20-\x7e]+$/);
    assert.ok(t.length <= 110, t);
    assert.doesNotMatch(t, advice, t);
  }
  for (const a of Object.values(card.ACTIONS)) {
    for (const t of [a.label, a.does, a.doesNot]) assert.match(t, /^[\x20-\x7e]+$/, a.label);
  }
});

test('serviceFor: the one place that makes a service call spec', () => {
  assert.deepEqual(card.serviceFor(CFG, 'restore'), { domain: 'script', service: 'example_restore', data: {} });
  assert.deepEqual(card.serviceFor(CFG, 'reactivate'), { domain: 'script', service: 'example_reactivate', data: {} });
  assert.deepEqual(card.serviceFor(CFG, 'accept'), { domain: 'script', service: 'example_accept', data: {} });
  assert.deepEqual(card.serviceFor(CFG, 'mode_full'), { domain: 'script', service: 'example_set_mode', data: { mode: 'FULL' } });
  assert.deepEqual(card.serviceFor(CFG, 'mode_protect'), { domain: 'script', service: 'example_set_mode', data: { mode: 'PROTECT_ONLY' } });
  assert.deepEqual(card.serviceFor(CFG, 'end_lease'), { domain: 'button', service: 'press', data: { entity_id: IDS.end_lease } });
  assert.deepEqual(card.serviceFor(CFG, 'end_keep'), { domain: 'button', service: 'press', data: { entity_id: IDS.end_keep_stopped } });
  assert.deepEqual(card.serviceFor(CFG, 'gentle_arm'), { domain: 'switch', service: 'turn_on', data: { entity_id: IDS.gentle_recovery_arm } });
  assert.deepEqual(card.serviceFor(CFG, 'gentle_force'), { domain: 'button', service: 'press', data: { entity_id: IDS.gentle_force_restore } });
  assert.equal(card.serviceFor(CFG, 'nonsense'), null);
  assert.equal(card.serviceFor({ entities: IDS }, 'restore'), null);
  assert.equal(Object.keys(card.ACTIONS).length, 10);
  assert.ok(SCRIPTS);
});

test('VC-12 / F9: the readiness checks the card lists are exactly the tokens of the entity contract (FW-031), token for token and in order; FIRMWARE_IDENTITY is not one of them (FAILS on 4515eb5)', () => {
  const doc = JSON.parse(readFileSync(new URL('../../../registry/ecco_entity_contract.json', import.meta.url), 'utf8'));
  const fw031 = doc.firmware_entities.find((e) => e.id === 'FW-031');
  assert.ok(fw031, 'FW-031 is in the contract');
  const contract = fw031.values.split(': ')[1].split('|');
  assert.equal(contract.length, 10);
  assert.deepEqual(card.READINESS_CHECKS.map((c) => c[0]), contract);
  assert.ok(!card.READINESS_CHECKS.some((c) => c[0] === 'FIRMWARE_IDENTITY' || /firmware is the expected release/i.test(c[1])));
  // a dongle that still reported the old token would show it honestly as an other failing check, never as a ticked or crossed row of its own
  const old = derive({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'FIRMWARE_IDENTITY' });
  assert.deepEqual(old.readiness.extra, ['FIRMWARE_IDENTITY']);
  assert.equal(old.readiness.checks.length, 10);
  assert.ok(old.readiness.checks.every((c) => c.state === 'pass'));
});

test('RESULT_NOT_VERIFIED has one plain owner sentence: the dongle is checking the inverter again, one to two minutes after a stop or a restore; only one other check has one (UI5: PROFILE_GENERATION_CHANGED) (FAILS on 4515eb5)', () => {
  assert.deepEqual(Object.keys(card.READINESS_HINTS), ['RESULT_NOT_VERIFIED', 'PROFILE_GENERATION_CHANGED']);
  const t = card.READINESS_HINTS.RESULT_NOT_VERIFIED;
  assert.match(t, /^The dongle is checking the inverter again\. /);
  assert.match(t, /one to two minutes after a stop or a restore/);
  assert.match(t, /^[\x20-\x7e]+$/);
  assert.ok(t.length <= 140, String(t.length));
  assert.doesNotMatch(t, /\b(press|click|raise|increase|start)\b/i, 'it advises nothing');
  assert.deepEqual(derive({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'RESULT_NOT_VERIFIED' }).readiness.hints, [t]);
  assert.deepEqual(derive({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'CT_NOT_FRESH,RESULT_NOT_VERIFIED' }).readiness.hints, [t]);
  assert.deepEqual(derive({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'CT_NOT_FRESH' }).readiness.hints, []);
  assert.deepEqual(derive({ ...RECOVERED, recovery_readiness: 'READY' }).readiness.hints, []);
  assert.deepEqual(derive({ ...RECOVERED, recovery_readiness: 'unavailable' }).readiness.hints, [], 'an unreadable readiness says nothing about a check');
});

test('UI5 L7 C6: the PROFILE_GENERATION_CHANGED hint is plain, advises nothing, and shows only while nothing is latched', () => {
  const t = card.READINESS_HINTS.PROFILE_GENERATION_CHANGED;
  assert.match(t, /^You saved a newer profile after the last recovery\. This clears itself when the next recovery starts\. Nothing to do\.$/);
  assert.match(t, /^[\x20-\x7e]+$/);
  assert.ok(t.length <= 140, String(t.length));
  assert.doesNotMatch(t, /\b(press|click|raise|increase)\b/i);
  assert.deepEqual(derive({ recovery_readiness: 'PROFILE_GENERATION_CHANGED' }).readiness.hints, [t]);
  assert.deepEqual(derive({ ...RECOVERED, recovery_ready: 'off', recovery_readiness: 'PROFILE_GENERATION_CHANGED' }).readiness.hints, []);
  assert.deepEqual(derive({ recovery_readiness: 'CT_NOT_FRESH' }).readiness.hints, []);
  assert.deepEqual(card.IDLE_ONLY_HINTS, ['PROFILE_GENERATION_CHANGED']);
  // the ten contract tokens are unchanged
  assert.equal(card.READINESS_CHECKS.length, 10);
});
