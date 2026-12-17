// Fixtures: a complete, readable set of states for the Charging card, and named scenarios (one per row of the ladder). Entity ids are the
// repository placeholder form (ecco_clock_dongle). December: Europe/London is GMT, so local time equals UTC and a test can read the clock.
import { DEFAULT_ADVICE_IDS } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import { GENTLE_IDS } from "../../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import { HELPER_IDS } from "../../../ecco-energy-actions-card/src/plan/helpers.ts";
import { PLAN_CONTROL_IDS } from "../../../ecco-energy-actions-card/src/plan/planActions.ts";
import { validateConfig } from "../../src/config.ts";
import type { CardConfig } from "../../src/config.ts";
import { resolveGentleIds } from "../../src/model/ids.ts";
import type { GentleIds } from "../../src/model/ids.ts";
import type { StatesLike } from "../../src/model/inputs.ts";

export const DEV = "ecco_clock_dongle";
export const TZ = "Europe/London";
/** 14 Dec 2026, 02:10:00 local (GMT). */
export const NOW = Date.parse("2026-12-14T02:10:00Z");
export const MIN = 60_000;

export const IDS: GentleIds = resolveGentleIds(DEV, undefined);

export function config(patch: Record<string, unknown> = {}): CardConfig {
  const r = validateConfig({ type: "custom:ecco-charging-card", view: "gentle", device: DEV, ...patch });
  if (!r.config) throw new Error("fixture config invalid: " + r.errors.join("; "));
  return r.config;
}

export type States = Record<string, { state: string; attributes?: Record<string, unknown> } | undefined>;

export const iso = (ms: number): string => new Date(ms).toISOString().replace(".000Z", "+00:00");
export const local = (ms: number): string => new Date(ms).toISOString().slice(0, 19).replace("T", " ");

export interface Auto {
  src?: string;
  tgt?: number;
  soc?: number;
  aimS?: number;
  endS?: number;
  leftS?: number;
  lendS?: number;
  lo?: number;
  hi?: number;
  whneed?: number;
  needw?: number;
  needwe?: number;
  capw?: number;
  needa?: number;
  capa?: number;
  wpa?: number;
  eff?: number;
  rstep?: number;
  house?: number;
  done?: number;
  over?: number;
  dwell?: number;
}

/** The 23-field text. Defaults: 57.4 % of 80 %, 3,500 Wh to add, a window that ends at 05:30 with a 15 minute aim buffer, 60 A allowed. */
export function autoInputs(a: Auto = {}): string {
  const endS = a.endS ?? Date.parse("2026-12-14T05:30:00Z") / 1000;
  const f = [
    "OK", a.src ?? "tou", a.tgt ?? 80, a.soc ?? 57.4, a.aimS ?? endS - 900, endS, a.leftS ?? 11_100, a.lendS ?? 12_000, a.lo ?? 5, a.hi ?? 185,
    a.whneed ?? 3500, a.needw ?? 2800, a.needwe ?? 2600, a.capw ?? 6000, a.needa ?? 60, a.capa ?? 110, a.wpa ?? 53.5, a.eff ?? 0.9, a.rstep ?? 10,
    a.house ?? 1400, a.done ?? 0, a.over ?? 0, a.dwell ?? 600,
  ];
  return f.join(";");
}

export const TOU_TABLE = [
  { t: "00:30", power: 3000, soc: 80, charge: "Grid" },
  { t: "05:30", power: 3000, soc: 20, charge: "None" },
  { t: "12:00", power: 3000, soc: 20, charge: "None" },
  { t: "16:00", power: 3000, soc: 20, charge: "None" },
  { t: "19:00", power: 3000, soc: 20, charge: "None" },
  { t: "22:00", power: 3000, soc: 20, charge: "None" },
] as const;

/** Everything readable: nothing charging, ready, window ahead (the sensors read the 00:30 to 05:30 window), no override. */
export function base(): States {
  const s: States = {};
  const set = (id: string, state: string, attributes?: Record<string, unknown>): void => {
    s[id] = attributes ? { state, attributes } : { state };
  };
  set(IDS.latch, "off");
  set(IDS.recovery_banner, "none");
  set(IDS.recovery_status, "none");
  set(IDS.f4_state, "NONE");
  set(IDS.deadman_armed, "off");
  set(IDS.alert_active, "off");
  set(IDS.planned_stop_owed, "off");
  set(IDS.baseline_tick_overdue, "off");
  set(IDS.lease_active, "off");
  set(IDS.lease_status, "Inactive");
  set(IDS.lease_holding, "off");
  set(IDS.operator_needed, "off");
  set(IDS.stop_needs_owner, "off");
  set(IDS.stop_state, "NONE");
  set(IDS.commanded_current, "0");
  set(IDS.ends_at, "Inactive");
  set(IDS.import_ceiling, "unavailable");
  set(IDS.last_reason, "none");
  set(IDS.free_power_active, "off");
  set(IDS.dump_active, "off");
  set(IDS.readiness, "UNATTENDED_READY");
  set(IDS.readiness_blockers, "NONE");
  set(IDS.start_inhibit, "NONE");
  set(IDS.plan_export_hold, "clear", { held_by: [] });
  set(IDS.automation_enabled, "on");
  set(IDS.nightly_last_result, "none");
  set(IDS.auto_status, "Ready: will charge to 80% by 05:30, about 60 A (Auto).");
  set(IDS.auto_inputs, autoInputs());
  set(IDS.request_current, "60");
  set(IDS.mode, "Auto");
  set(IDS.target_effective, "80");
  set(IDS.target_configured, "80");
  set(IDS.target_basis, "CONFIGURED");
  set(IDS.window_start, iso(Date.parse("2026-12-14T00:30:00Z")));
  set(IDS.window_end, iso(Date.parse("2026-12-14T05:30:00Z")));
  set(IDS.intent_status, "NO_ADVICE");
  set(IDS.intent_target, "unavailable");
  set(IDS.intent_latest_finish, iso(Date.parse("2026-12-14T05:15:00Z")));
  set(IDS.battery_soc, "57.4");
  set(IDS.battery_power, "0");
  set(IDS.battery_current, "0");
  set(IDS.grid_power, "1400");
  set(IDS.house_power, "1400");
  set(IDS.telemetry_online, "on");
  set(IDS.telemetry_updated, local(NOW - 10_000));
  set(IDS.time_trusted, "on");
  set(IDS.import_trusted, "on");
  set(IDS.inverter_link_ok, "on");
  set(IDS.import_ceiling_helper, "11000");
  // the Gentle settings block (Energy Actions package ids)
  set(GENTLE_IDS.manual_current, "60");
  set(GENTLE_IDS.target_soc, "80");
  set(GENTLE_IDS.finish_time, "05:30:00");
  set(GENTLE_IDS.auto_request, "60");
  // the six inverter slots
  TOU_TABLE.forEach((r, i) => {
    const n = i + 1;
    set(`sensor.${DEV}_ecco_timezone${n}_time`, r.t);
    set(`sensor.${DEV}_ecco_timezone${n}_power`, String(r.power));
    set(`sensor.${DEV}_ecco_timezone${n}_soc`, String(r.soc));
    set(`sensor.${DEV}_ecco_timezone${n}_charge`, r.charge);
  });
  // Intelligence
  set(DEFAULT_ADVICE_IDS.status, "OK");
  set(DEFAULT_ADVICE_IDS.fresh, "on");
  set(DEFAULT_ADVICE_IDS.paused, "off");
  set(DEFAULT_ADVICE_IDS.charge_target, "80", { advice: { binding_constraint: "DEMAND" }, reason_codes: ["TARGET"] });
  return s;
}

export function patch(s: States, p: Record<string, string | { state: string; attributes?: Record<string, unknown> } | null>): States {
  for (const [id, v] of Object.entries(p)) {
    if (v === null) delete s[id];
    else s[id] = typeof v === "string" ? { state: v } : v;
  }
  return s;
}

/** The charging night: session open at 60 A, 3.0 kW into the battery, on track for 03:22. */
export function charging(over: Record<string, string | { state: string; attributes?: Record<string, unknown> } | null> = {}): States {
  return patch(base(), {
    [IDS.lease_active]: "on",
    [IDS.lease_status]: "ACTIVE - VERIFIED OK",
    [IDS.commanded_current]: "60",
    [IDS.deadman_armed]: "on",
    [IDS.battery_power]: "-3000",
    [IDS.import_ceiling]: "11000",
    [IDS.grid_power]: "4400",
    [IDS.auto_status]: "Charging at 60 A (Auto), on track to reach 80% by 03:22.",
    ...over,
  });
}

/** The plan helpers of the Energy Actions package: confirmed policy, no override running (the shape the plan reader expects). */
export function helpers(s: States, extra: Record<string, unknown> = {}): States {
  const w = s as Record<string, unknown>;
  const set = (k: keyof typeof HELPER_IDS, v: unknown): void => {
    w[HELPER_IDS[k]] = v;
  };
  const zero = { state: "1970-01-01 00:00:00", attributes: { timestamp: 0 } };
  set("confirmed", { state: "on" });
  set("revision", { state: "12" });
  set("min_expiry", { state: "15" });
  set("hold_default", { state: "240" });
  set("hold_cap", { state: "1440" });
  set("skip_until", { state: "07:00:00" });
  set("skip_cap", { state: "1440" });
  set("cut_default", { state: "1440" });
  set("cut_cap", { state: "4320" });
  set("cut_reserve", { state: "80" });
  for (const k of ["hold_battery", "skip_tonight", "prepare_power_cut"] as const) {
    set((k + "_start") as keyof typeof HELPER_IDS, zero);
    set((k + "_expires") as keyof typeof HELPER_IDS, zero);
    w[`input_number.ecco_plan_override_${k}_expires_epoch`] = { state: "0" };
  }
  set("prepare_power_cut_reserve", { state: "10" });
  w[PLAN_CONTROL_IDS.start_script] = { state: "off" };
  w[PLAN_CONTROL_IDS.cancel_script] = { state: "off" };
  w["sensor.ecco_plan_effective_reserve"] = { state: "5" };
  w["sensor.ecco_plan_export_hold"] = (w["sensor.ecco_plan_export_hold"] as unknown) ?? { state: "clear", attributes: { held_by: [] } };
  w["input_number.ecco_minimum_reserve_soc"] = { state: "5" };
  for (const [k, v] of Object.entries(extra)) {
    if (v === undefined) delete w[k];
    else w[k] = v;
  }
  return s;
}

export const asStates = (s: States): StatesLike => s as StatesLike;
