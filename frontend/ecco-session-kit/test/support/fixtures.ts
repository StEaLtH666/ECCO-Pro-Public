// Fixtures of the session kit tests: the Energy Actions entity blocks (placeholder slug `ecco_clock_dongle` only), a states builder and the
// fake host. No real site prefix, no address, no token.
import type { DumpToGridEntities, FreePowerEntities, ScheduleEntities, SessionConfig, SessionExtraIds, StatesLike } from "../../src/types.ts";

const D = "ecco_clock_dongle";

export const FP: FreePowerEntities = {
  active: `binary_sensor.${D}_free_power_active`,
  operation_in_progress: `binary_sensor.${D}_free_power_operation_in_progress`,
  snapshot_valid: `binary_sensor.${D}_free_power_snapshot_valid`,
  status: `sensor.${D}_free_power_status`,
  ends_at: `sensor.${D}_free_power_ends_at`,
  write_enable: `switch.${D}_free_power_write_enable`,
  max_charge_power: `number.${D}_free_power_max_charge_power`,
  duration: `number.${D}_free_power_duration`,
  start: `button.${D}_start_free_power_charge_now`,
  end_restore: `button.${D}_end_free_power_restore_now`,
};

export const FP_SCHEDULE: ScheduleEntities = {
  armed: "input_boolean.ecco_free_power_schedule_armed",
  start: "input_datetime.ecco_free_power_schedule_start",
  duration: "input_number.ecco_free_power_schedule_duration",
  power: "input_number.ecco_free_power_schedule_power",
  last_result: "input_text.ecco_free_power_schedule_last_result",
  status: "sensor.ecco_free_power_schedule_status",
  cancel: "script.ecco_free_power_cancel_schedule",
};

export const GUARDED = "script.ecco_dump_to_grid_start_guarded";

export const DUMP: DumpToGridEntities = {
  active: `binary_sensor.${D}_dump_to_grid_active`,
  operation_in_progress: `binary_sensor.${D}_dump_to_grid_operation_in_progress`,
  snapshot_valid: `binary_sensor.${D}_dump_to_grid_snapshot_valid`,
  status: `sensor.${D}_dump_to_grid_status`,
  ends_at: `sensor.${D}_dump_to_grid_ends_at`,
  battery_soc: "sensor.ecco_battery_soc",
  write_enable: `switch.${D}_dump_to_grid_write_enable`,
  export_power: `number.${D}_dump_to_grid_export_power`,
  stop_soc: `number.${D}_dump_to_grid_stop_soc`,
  duration: `number.${D}_dump_to_grid_duration`,
  start: `button.${D}_start_dump_to_grid_now`,
  end_restore: `button.${D}_end_dump_to_grid_restore_now`,
  active_export_power: `sensor.${D}_dump_to_grid_active_export_power`,
  active_stop_soc: `sensor.${D}_dump_to_grid_active_stop_soc`,
  last_end_reason: `sensor.${D}_dump_to_grid_last_end_reason`,
  schedule: {
    armed: "input_boolean.ecco_dump_to_grid_schedule_armed",
    start: "input_datetime.ecco_dump_to_grid_schedule_start",
    duration: "input_number.ecco_dump_to_grid_schedule_duration",
    power: "input_number.ecco_dump_to_grid_schedule_power",
    stop_soc: "input_number.ecco_dump_to_grid_schedule_stop_soc",
    last_result: "input_text.ecco_dump_to_grid_schedule_last_result",
    status: "sensor.ecco_dump_to_grid_schedule_status",
    cancel: "script.ecco_dump_to_grid_cancel_schedule",
  },
  guarded_start: GUARDED,
};

export const CONFIG: SessionConfig = { free_power: FP, schedule: FP_SCHEDULE, dump_to_grid: DUMP };

export const EXTRA: SessionExtraIds = {
  start_inhibit: `sensor.${D}_ecco_start_inhibit`,
  request_ack: `sensor.${D}_ecco_request_ack`,
  plan_export_hold: "sensor.ecco_plan_export_hold",
  gentle: {
    active: `binary_sensor.${D}_gentle_charge_active`,
    snapshot_valid: `binary_sensor.${D}_gentle_charge_snapshot_valid`,
    operation_in_progress: `binary_sensor.${D}_gentle_charge_operation_in_progress`,
  },
};

type Put = [id: string, state: string, attrs?: Record<string, unknown>];

/** A states map holding a calm, idle pair of features: every flag off, status Inactive, staged numbers readable. */
export function idleStates(extra: readonly Put[] = []): StatesLike {
  const s: StatesLike = {};
  const put = (id: string, state: string, attributes?: Record<string, unknown>): void => {
    s[id] = attributes ? { state, attributes } : { state };
  };
  for (const [flags, status, ends] of [
    [[FP.active, FP.operation_in_progress, FP.snapshot_valid, FP.write_enable], FP.status, FP.ends_at],
    [[DUMP.active, DUMP.operation_in_progress, DUMP.snapshot_valid, DUMP.write_enable], DUMP.status, DUMP.ends_at],
  ] as const) {
    for (const f of flags) put(f, "off");
    put(status, "Inactive");
    put(ends, "Inactive");
  }
  put(FP.max_charge_power, "5000", { min: 500, max: 8000, step: 100 });
  put(FP.duration, "60", { min: 1, max: 240, step: 1 });
  put(DUMP.export_power, "2000", { min: 500, max: 8000, step: 100 });
  put(DUMP.stop_soc, "30", { min: 10, max: 90, step: 1 });
  put(DUMP.duration, "40", { min: 1, max: 240, step: 1 });
  put(DUMP.battery_soc as string, "52");
  put(DUMP.last_end_reason as string, "unknown");
  put(FP_SCHEDULE.armed, "off");
  put(FP_SCHEDULE.start, "2026-12-13 12:00:00");
  put(FP_SCHEDULE.duration, "60", { min: 1, max: 240, step: 1 });
  put(FP_SCHEDULE.power, "5000", { min: 500, max: 8000, step: 100 });
  put(FP_SCHEDULE.last_result, "");
  put(FP_SCHEDULE.status, "IDLE", { effective_power_limit_w: 6000 });
  const ds = DUMP.schedule!;
  put(ds.armed, "off");
  put(ds.start, "2026-12-13 16:30:00");
  put(ds.duration, "40", { min: 1, max: 240, step: 1 });
  put(ds.power, "2000", { min: 500, max: 8000, step: 100 });
  put(ds.stop_soc, "30", { min: 10, max: 90, step: 1 });
  put(ds.last_result, "");
  put(ds.status, "IDLE");
  put(EXTRA.start_inhibit as string, "NONE");
  put(EXTRA.request_ack as string, "seq=0;feat=DUMP;res=ACCEPTED;rc=NONE;up=10");
  put(EXTRA.plan_export_hold as string, "clear", { held_by: [] });
  for (const id of [EXTRA.gentle?.active, EXTRA.gentle?.snapshot_valid, EXTRA.gentle?.operation_in_progress]) put(id as string, "off");
  for (const [id, state, attrs] of extra) put(id, state, attrs);
  return s;
}

export function withStates(base: StatesLike, extra: readonly Put[]): StatesLike {
  const s: StatesLike = { ...base };
  for (const [id, state, attrs] of extra) s[id] = attrs ? { state, attributes: attrs } : { state };
  return s;
}

/** A recording host: the calls it was given, a mutable clock and a redraw counter. */
export function fakeHost(states: StatesLike, nowMs: number, timeZone?: string) {
  const calls: { domain: string; service: string; data: Record<string, unknown> }[] = [];
  const host = {
    state: { states, nowMs, redraws: 0 },
    calls,
    states: () => host.state.states,
    call: (domain: string, service: string, data: Record<string, unknown>) => void calls.push({ domain, service, data }),
    now: () => host.state.nowMs,
    requestUpdate: () => void (host.state.redraws += 1),
    timeZone: () => timeZone,
  };
  return host;
}

/** 13 Dec 2026, 11:00 UTC (GMT in December): the day the specification's examples use. */
export const NOW = Date.UTC(2026, 11, 13, 11, 0, 0);
