// Fixtures: the repository form of the entity ids (the placeholder slug ecco_clock_dongle) and the calm states of a healthy house.
import type { AttentionIds } from "../src/attention.ts";
import { DEFAULT_HEALTH_IDS } from "../src/health.ts";
import type { States } from "../src/types.ts";
import { states } from "./support.ts";

export const H = DEFAULT_HEALTH_IDS;

export const HEALTHY: States = states({
  [H.communications]: "HEALTHY",
  [H.runtime_configuration]: "HEALTHY",
  [H.telemetry_online]: "on",
  [H.configuration_online]: "on",
  [H.ntp_synced]: "on",
  [H.raw_cache_valid]: "on",
  [H.inverter_state]: "Normal",
  [H.inverter_warning]: "00000000",
  [H.inverter_fault]: "0000000000000000",
  [H.manual_write]: "off",
  [H.rtc_correction]: "off",
  [H.free_operation]: "off",
  [H.free_active]: "off",
  [H.free_snapshot]: "off",
  [H.dump_operation]: "off",
  [H.dump_active]: "off",
  [H.dump_snapshot]: "off",
  [H.free_recovery]: "NONE",
  [H.dump_recovery]: "NONE",
  [H.supervision]: "Healthy",
  [H.start_failures]: "OK",
  [H.fallback]: "Ready",
});

// the strip's own keys (build_product_dashboards.py STRIP_ENTITIES), plus the roles the other scopes read
export const IDS: AttentionIds = {
  recovery_latch: "binary_sensor.ecco_recovery_latch",
  f4_state: "sensor.ecco_clock_dongle_ecco_f4_state",
  deadman_armed: "binary_sensor.ecco_clock_dongle_ecco_deadman_armed",
  alert_active: "binary_sensor.ecco_alert_active",
  gentle_active: "binary_sensor.ecco_clock_dongle_gentle_charge_active",
  free_power_active: "binary_sensor.ecco_clock_dongle_free_power_active",
  dump_active: "binary_sensor.ecco_clock_dongle_dump_to_grid_active",
  readiness: "sensor.ecco_readiness_gentle",
  readiness_blockers: "sensor.ecco_readiness_gentle_blockers",
  start_inhibit: "sensor.ecco_clock_dongle_ecco_start_inhibit",
  plan_export_hold: "sensor.ecco_plan_export_hold",
  planned_stop_owed: "binary_sensor.ecco_clock_dongle_ecco_planned_stop_owed",
  baseline_tick_overdue: "binary_sensor.ecco_clock_dongle_ecco_baseline_tick_overdue",
  charge_control_state: "sensor.ecco_charge_control_state",
  export_control_state: "sensor.ecco_export_control_state",
  free_power_recovery_state: H.free_recovery,
  dump_recovery_state: H.dump_recovery,
  reserve_floor_status: "sensor.ecco_reserve_floor_status",
  plan_effective_reserve: "sensor.ecco_plan_effective_reserve",
  reserve_setting: "input_number.ecco_minimum_reserve_soc",
  intel_status: "sensor.ecco_" + "intel_status",
  fallback_status: H.fallback,
  held_back: "sensor.ecco_held_back_items",
};

/** Everything calm: latch off, nothing running, nothing held, floor matches, reserve equal, Intelligence OK, profile ready. */
export const CALM: States = {
  ...HEALTHY,
  ...states({
    [IDS.recovery_latch as string]: "off",
    [IDS.f4_state as string]: "NONE",
    [IDS.deadman_armed as string]: "off",
    [IDS.alert_active as string]: "off",
    [IDS.gentle_active as string]: "off",
    [IDS.free_power_active as string]: "off",
    [IDS.dump_active as string]: "off",
    [IDS.readiness as string]: "ATTENDED_READY",
    [IDS.readiness_blockers as string]: "NONE",
    [IDS.start_inhibit as string]: "NONE",
    [IDS.plan_export_hold as string]: { state: "clear", attributes: { held_by: "" } },
    [IDS.planned_stop_owed as string]: "off",
    [IDS.baseline_tick_overdue as string]: "off",
    [IDS.charge_control_state as string]: "IDLE",
    [IDS.export_control_state as string]: "IDLE",
    [IDS.reserve_floor_status as string]: "MATCH",
    [IDS.plan_effective_reserve as string]: "5",
    [IDS.reserve_setting as string]: "5",
    [IDS.intel_status as string]: "OK",
    [IDS.held_back as string]: "NONE",
  }),
};
