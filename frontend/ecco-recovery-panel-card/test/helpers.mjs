// Shared helpers for the node tests (not a test file: the test glob is test/*.test.mjs).
import { fileURLToPath } from 'node:url';
import path from 'node:path';

export const here = path.dirname(fileURLToPath(import.meta.url));
export const cardDir = path.resolve(here, '..');
export const card = await import('../ecco-recovery-panel-card.js');

/** Placeholder ids only: the real ids live in the dashboard YAML. */
export const IDS = Object.freeze({
  recovery_state: 'sensor.example_recovery_state', recovery_required: 'binary_sensor.example_recovery_required', recovery_reason: 'sensor.example_recovery_reason',
  recovery_result: 'sensor.example_recovery_result', recovery_held_back: 'sensor.example_recovery_held_back', recovery_unresolved_fault: 'binary_sensor.example_recovery_unresolved_fault',
  recovery_fault_code: 'sensor.example_recovery_fault_code', recovery_event_seq: 'sensor.example_recovery_event_seq', recovery_event_epoch: 'sensor.example_recovery_event_epoch',
  recovery_step: 'sensor.example_recovery_step', recovery_mode: 'sensor.example_recovery_mode', recovery_readiness: 'sensor.example_recovery_readiness',
  recovery_ready: 'binary_sensor.example_recovery_ready', urm_ready: 'binary_sensor.example_urm_ready', recovery_status: 'sensor.example_recovery_status',
  f4_state: 'sensor.example_f4_state', f4_last_reason: 'sensor.example_f4_last_reason', f4_last_slots: 'sensor.example_f4_last_slots', f4_last_epoch: 'sensor.example_f4_last_epoch',
  f4_button: 'button.example_stop_grid_charging', profile_state: 'sensor.example_profile_state', profile_summary: 'sensor.example_profile_summary',
  profile_live_match: 'sensor.example_profile_live_match', profile_targets: 'sensor.example_profile_targets', profile_normal_current: 'sensor.example_profile_normal_current',
  live_match: 'binary_sensor.example_live_match', last_event: 'sensor.example_last_event', counter_recoveries: 'sensor.example_counter_recoveries',
  counter_f4_runs: 'sensor.example_counter_f4_runs', counter_unexplained_changes: 'sensor.example_counter_unexplained',
  end_lease: 'button.example_end_lease', end_keep_stopped: 'button.example_end_keep', gentle_recovery_arm: 'switch.example_gentle_arm',
  gentle_force_restore: 'button.example_force_restore', gentle_accept: 'button.example_gentle_accept',
});
export const SCRIPTS = Object.freeze({ restore_profile: 'script.example_restore', reactivate: 'script.example_reactivate', accept: 'script.example_accept', set_mode: 'script.example_set_mode' });
export const CFG = Object.freeze({ entities: IDS, scripts: SCRIPTS });
export const NOW = Date.UTC(2026, 11, 12, 20, 0, 0);

/** An idle, healthy house. Overrides are {key: state | {state, attributes}}; null removes the entity. */
export function pack(over = {}) {
  const base = {
    recovery_state: 'NONE', recovery_required: 'off', recovery_reason: 'NONE', recovery_result: 'NONE', recovery_held_back: 'NONE', recovery_unresolved_fault: 'off',
    recovery_fault_code: 'NONE', recovery_event_seq: '4', recovery_event_epoch: '1797000000', recovery_step: 'idle', recovery_mode: 'PROTECT_ONLY', recovery_readiness: 'READY',
    recovery_ready: 'off', urm_ready: 'on', recovery_status: 'ECCO is idle and supervised.', f4_state: 'NONE', f4_last_reason: 'NONE', f4_last_slots: 'NONE', f4_last_epoch: '0',
    f4_button: '2026-12-12T19:00:00+00:00', profile_state: 'VALID', profile_summary: 'g=7;id=a1b2c3d4e5f60718;hw=7;v=2;n230=185;sv=3', profile_live_match: 'm=MATCH;u=0;t=12',
    profile_targets: '100,5,5,0,5,5', profile_normal_current: '185', live_match: 'on', last_event: 'EV/1;seq=9;up=1234;k=F4;r=OWNER_STOP;x=VERIFIED;d=slots 1',
    counter_recoveries: '4', counter_f4_runs: '6', counter_unexplained_changes: '0',
    end_lease: '2026-12-12T19:00:00+00:00', end_keep_stopped: '2026-12-12T19:00:00+00:00', gentle_recovery_arm: 'off', gentle_force_restore: '2026-12-12T19:00:00+00:00', gentle_accept: '2026-12-12T19:00:00+00:00',
  };
  const merged = { ...base, ...over };
  const states = {};
  for (const [k, v] of Object.entries(merged)) {
    if (v === null) continue;
    const o = typeof v === 'object' ? v : { state: v };
    states[IDS[k]] = { state: o.state, attributes: o.attributes || {} };
  }
  return states;
}
export const getter = (states) => (id) => states[id];
export const derive = (over = {}, cfg = CFG) => card.deriveRecovery(cfg, getter(pack(over)), NOW, { timeZone: 'UTC' });
export const HOLD = { recovery_state: 'PROTECTIVE_HOLD', recovery_required: 'on', recovery_unresolved_fault: 'on', recovery_held_back: 'r230:R_RAISE_NO_HEADROOM;s1src:CT_UNTRUSTED', recovery_fault_code: 'R_RAISE_NO_HEADROOM', recovery_reason: 'SUPERVISION_LOST', recovery_result: 'PROTECTED_PARTIAL' };
export const RECOVERED = { recovery_state: 'RECOVERED', recovery_required: 'on', recovery_result: 'APPLIED_VERIFIED', recovery_reason: 'SUPERVISION_LOST', recovery_ready: 'on' };
