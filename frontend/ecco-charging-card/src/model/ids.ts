// The entity ids the Charging card reads (UI_SPEC 3.3.2, data map A01 to A13, B01 to B11, E02). Pure data.
//
// Two kinds of id:
//   * slug-free ids (ecco_gentle_*, ecco_readiness_*, ecco_recovery_*, the canonical telemetry aliases): written here as they are;
//   * dongle ids, which carry the device slug of the site (`<dev>`). The repository form of the slug is the placeholder `ecco_clock_dongle`;
//     the real slug comes from the card configuration (`device`, or `plan.entity_prefix`, the same value the plan and TOU cards take) and is
//     never written in this repository.
//
// The 31 ids of data map 7.1 that the dashboard-YAML rule T-023 would refuse are not written in YAML at all: they are DEFAULTS here (the
// pattern of the Intelligence card). Every id can still be overridden one by one in the `gentle:` block of the card configuration.
//
// The Intelligence ids stay in plan/adapter.ts (DEFAULT_ADVICE_IDS): they are never written in dashboard YAML (data map F-5).
import { GENTLE_IDS } from "../../../ecco-energy-actions-card/src/plan/gentleAuto.ts";

/** The placeholder slug of the repository (never a real site value). */
export const PLACEHOLDER_DEVICE = "ecco_clock_dongle";

export const GENTLE_ID_KEYS = [
  // the floor of the hero state: the same entities the status strip reads
  "latch",
  "recovery_banner",
  "recovery_status",
  "f4_state",
  "deadman_armed",
  "alert_active",
  "planned_stop_owed",
  "baseline_tick_overdue",
  // the Gentle lease (the dongle)
  "lease_active",
  "lease_status",
  "lease_holding",
  "operator_needed",
  "stop_needs_owner",
  "stop_state",
  "commanded_current",
  "ends_at",
  "import_ceiling",
  "last_reason",
  "free_power_active",
  "dump_active",
  // readiness and the start gate
  "readiness",
  "readiness_blockers",
  "start_inhibit",
  "plan_export_hold",
  "automation_enabled",
  "nightly_last_result",
  // the automatic law
  "auto_status",
  "auto_inputs",
  "request_current",
  "mode",
  // target and window
  "target_effective",
  "target_configured",
  "target_basis",
  "window_start",
  "window_end",
  // Intelligence's suggestion for tonight (advice only)
  "intent_status",
  "intent_target",
  "intent_latest_finish",
  // telemetry
  "battery_soc",
  "battery_power",
  "battery_current",
  "grid_power",
  "house_power",
  "telemetry_online",
  "telemetry_updated",
  "time_trusted",
  "import_trusted",
  "inverter_link_ok",
  // the owner's helper for the import ceiling (shown as "set by you" outside a lease)
  "import_ceiling_helper",
  // UI5 lane C: what the Gentle page needs to say what is in use, how much is left and what it costs
  "battery_capacity",
  "start_headroom",
  "grid_charge_current",
  "import_rates_ahead",
] as const;

export type GentleIdKey = (typeof GENTLE_ID_KEYS)[number];
export type GentleIds = Readonly<Record<GentleIdKey, string>>;

/** A device slug is lower case words joined by underscores. Anything else is refused (it would build a wrong id). */
export const isDeviceSlug = (s: unknown): s is string => typeof s === "string" && /^[a-z][a-z0-9_]*$/.test(s);

/** The default ids for one site slug. */
export function defaultGentleIds(dev: string): GentleIds {
  if (!isDeviceSlug(dev)) throw new RangeError("the device slug must be lower case words joined by underscores");
  return Object.freeze({
    latch: "binary_sensor.ecco_recovery_latch",
    recovery_banner: "sensor.ecco_recovery_banner",
    recovery_status: `sensor.${dev}_ecco_recovery_status`,
    f4_state: `sensor.${dev}_ecco_f4_state`,
    deadman_armed: `binary_sensor.${dev}_ecco_deadman_armed`,
    alert_active: "binary_sensor.ecco_alert_active",
    planned_stop_owed: `binary_sensor.${dev}_ecco_planned_stop_owed`,
    baseline_tick_overdue: `binary_sensor.${dev}_ecco_baseline_tick_overdue`,
    lease_active: `binary_sensor.${dev}_gentle_charge_active`,
    lease_status: `sensor.${dev}_gentle_charge_status`,
    lease_holding: `binary_sensor.${dev}_gentle_charge_holding`,
    operator_needed: `binary_sensor.${dev}_gentle_charge_operator_needed`,
    stop_needs_owner: `binary_sensor.${dev}_gentle_charge_stop_needs_owner`,
    stop_state: `sensor.${dev}_ecco_gentle_stop_state`,
    commanded_current: `sensor.${dev}_gentle_charge_commanded_current`,
    ends_at: `sensor.${dev}_gentle_charge_ends_at`,
    import_ceiling: `sensor.${dev}_gentle_charge_import_ceiling_in_force`,
    last_reason: `sensor.${dev}_gentle_charge_last_reason`,
    free_power_active: `binary_sensor.${dev}_free_power_active`,
    dump_active: `binary_sensor.${dev}_dump_to_grid_active`,
    readiness: "sensor.ecco_readiness_gentle",
    readiness_blockers: "sensor.ecco_readiness_gentle_blockers",
    start_inhibit: `sensor.${dev}_ecco_start_inhibit`,
    plan_export_hold: "sensor.ecco_plan_export_hold",
    automation_enabled: "input_boolean.ecco_gentle_automation_enabled",
    nightly_last_result: "input_text.ecco_nightly_last_result",
    auto_status: GENTLE_IDS.status,
    auto_inputs: "sensor.ecco_gentle_auto_inputs",
    request_current: "sensor.ecco_gentle_request_current",
    mode: GENTLE_IDS.mode,
    target_effective: "sensor.ecco_gentle_effective_target_soc",
    target_configured: "sensor.ecco_gentle_configured_target_soc",
    target_basis: "sensor.ecco_gentle_target_basis",
    window_start: "sensor.ecco_gentle_window_start",
    window_end: "sensor.ecco_gentle_window_end",
    intent_status: "sensor.ecco_intent_tonight_status",
    intent_target: "sensor.ecco_intent_tonight_target_soc",
    intent_latest_finish: "sensor.ecco_intent_tonight_latest_finish",
    battery_soc: "sensor.ecco_battery_soc",
    battery_power: "sensor.ecco_battery_power",
    battery_current: "sensor.ecco_battery_current",
    grid_power: "sensor.ecco_grid_power",
    house_power: "sensor.ecco_house_power",
    telemetry_online: `binary_sensor.${dev}_telemetry_online`,
    telemetry_updated: `sensor.${dev}_last_telemetry_update`,
    time_trusted: "binary_sensor.ecco_time_trusted_for_ha_schedules",
    import_trusted: `binary_sensor.${dev}_ecco_import_data_trusted`,
    inverter_link_ok: `binary_sensor.${dev}_ecco_inverter_link_ok`,
    import_ceiling_helper: "input_number.ecco_gentle_import_ceiling",
    battery_capacity: "input_number.ecco_battery_model_capacity",
    start_headroom: "sensor.ecco_readiness_start_headroom",
    grid_charge_current: `sensor.${dev}_ecco_grid_charge_current`,
    import_rates_ahead: "sensor.ecco_import_rates_ahead",
  } satisfies Record<GentleIdKey, string>);
}

const ID_RE = /^[a-z_]+\.[a-z0-9_]+$/;
export const isEntityId = (s: unknown): s is string => typeof s === "string" && ID_RE.test(s);

/** The ids with the card's own `gentle:` overrides applied. An override that is not an entity id is ignored (and reported by the config check). */
export function resolveGentleIds(dev: string, overrides: Readonly<Record<string, unknown>> | null | undefined): GentleIds {
  const base: Record<string, string> = { ...defaultGentleIds(dev) };
  if (overrides) {
    for (const k of GENTLE_ID_KEYS) {
      const v = overrides[k];
      if (isEntityId(v)) base[k] = v;
    }
  }
  return Object.freeze(base) as GentleIds;
}

/** The ids of the strip's own config (ecco-status-strip-card entity keys), built from the card's ids so that the floor reads what the card reads. */
export function stripEntityMap(ids: GentleIds): Record<string, string> {
  return {
    recovery_latch: ids.latch,
    recovery_banner: ids.recovery_banner,
    recovery_status: ids.recovery_status,
    f4_state: ids.f4_state,
    deadman_armed: ids.deadman_armed,
    gentle_active: ids.lease_active,
    free_power_active: ids.free_power_active,
    dump_active: ids.dump_active,
    readiness: ids.readiness,
    readiness_blockers: ids.readiness_blockers,
    target_soc: ids.target_effective,
    target_basis: ids.target_basis,
    window_start: ids.window_start,
    window_end: ids.window_end,
    auto_status: ids.auto_status,
    start_inhibit: ids.start_inhibit,
    alert_active: ids.alert_active,
    plan_export_hold: ids.plan_export_hold,
    intent_status: ids.intent_status,
    intent_target: ids.intent_target,
    planned_stop_owed: ids.planned_stop_owed,
    baseline_tick_overdue: ids.baseline_tick_overdue,
  };
}
