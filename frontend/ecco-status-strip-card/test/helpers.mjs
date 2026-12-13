// Shared helpers for the node tests (not a test file: the test glob is test/*.test.mjs).
import { fileURLToPath } from 'node:url';
import path from 'node:path';

export const here = path.dirname(fileURLToPath(import.meta.url));
export const cardDir = path.resolve(here, '..');
export const repoRoot = path.resolve(cardDir, '..', '..');

export const card = await import('../ecco-status-strip-card.js');

/** Placeholder ids only: the real ids live in the dashboard YAML. */
export const IDS = Object.freeze({
  recovery_latch: 'binary_sensor.example_recovery_latch',
  recovery_banner: 'sensor.example_recovery_banner',
  recovery_status: 'sensor.example_recovery_status',
  f4_state: 'sensor.example_f4_state',
  f4_button: 'button.example_stop_grid_charging',
  deadman_armed: 'binary_sensor.example_deadman_armed',
  gentle_active: 'binary_sensor.example_gentle_active',
  free_power_active: 'binary_sensor.example_free_power_active',
  dump_active: 'binary_sensor.example_dump_active',
  readiness: 'sensor.example_readiness',
  readiness_blockers: 'sensor.example_readiness_blockers',
  target_soc: 'sensor.example_target_soc',
  target_basis: 'sensor.example_target_basis',
  window_start: 'sensor.example_window_start',
  window_end: 'sensor.example_window_end',
  auto_status: 'sensor.example_auto_status',
  start_inhibit: 'sensor.example_start_inhibit',
  alert_active: 'binary_sensor.example_alert_active',
  plan_export_hold: 'sensor.example_plan_export_hold',
  intent_status: 'sensor.example_intent_status',
  intent_target: 'sensor.example_intent_target',
  planned_stop_owed: 'binary_sensor.example_planned_stop_owed',
  baseline_tick_overdue: 'binary_sensor.example_baseline_tick_overdue',
});

export const CFG = Object.freeze({ entities: IDS });

/** 12 Dec 2026 20:00 UTC (a winter evening: UTC equals London time). */
export const NOW = Date.UTC(2026, 11, 12, 20, 0, 0);

/** A calm evening before a night charge. Overrides are {key: state | {state, attributes}}; null removes the entity. */
export function pack(over = {}) {
  const base = {
    recovery_latch: 'off', recovery_banner: 'NONE', recovery_status: 'ECCO is idle and supervised.', f4_state: 'NONE',
    f4_button: 'unknown', deadman_armed: 'off', gentle_active: 'off', free_power_active: 'off', dump_active: 'off',
    readiness: 'UNATTENDED_READY', readiness_blockers: 'NONE', target_soc: '80', target_basis: 'CONFIGURED',
    window_start: '2026-12-13T00:30:00+00:00', window_end: '2026-12-13T05:30:00+00:00', auto_status: 'Waiting for the window.',
    start_inhibit: 'NONE', alert_active: 'off', plan_export_hold: 'clear', intent_status: 'VALID', intent_target: '85',
    planned_stop_owed: 'off', baseline_tick_overdue: 'off',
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
export const derive = (over = {}, cfg = CFG, now = NOW) => card.deriveStatus(cfg, getter(pack(over)), now, { timeZone: 'UTC' });
