// Reading the entities (pure). Every entity is read ONLY through stateText, stateNumber and readTouTable of the plan adapter (UI_SPEC 3.0
// item 3 and 3.3.3): a value that cannot be read is null, never 0, and the model prints "Not available" or "--" with a reason for it.
//
// "Unknown is never off": a flag reads true only for exactly `on`, false only for exactly `off`, and null for anything else (unavailable,
// unknown, missing, or a word that is neither).
import { DEFAULT_ADVICE_IDS, readTouTable, stateNumber, stateText } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import { GENTLE_IDS } from "../../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import { parseAutoInputs } from "./autoInputs.ts";
import type { AutoInputs } from "./autoInputs.ts";
import { readRatesAhead } from "./cost.ts";
import type { RatesAhead } from "./cost.ts";
import type { GentleIds } from "./ids.ts";
import { parseIso, parseStamp } from "./time.ts";

export type { StatesLike };

/** Telemetry older than this (while the clock is trusted) is stale (data map FR-TEL). */
export const TELEMETRY_MAX_AGE_MS = 90_000;
/** A stamp this far in the future means the clocks disagree: not fresh either. */
export const TELEMETRY_MAX_SKEW_MS = 30_000;

export const flag = (states: StatesLike, id: string | null | undefined): boolean | null => {
  const t = stateText(states, id ?? undefined);
  return t === "on" ? true : t === "off" ? false : null;
};

/** Comma or semicolon separated tokens; NONE is not a token. null when unreadable. */
export function tokens(states: StatesLike, id: string): string[] | null {
  const t = stateText(states, id);
  if (t === null) return null;
  return t
    .split(/[,;]/)
    .map((x) => x.trim())
    .filter((x) => x !== "" && x.toUpperCase() !== "NONE");
}

export interface Telemetry {
  /** binary_sensor telemetry_online: true, false or null (unreadable). */
  online: boolean | null;
  /** Fresh: online, and (while the clock is trusted) the last update is not older than 90 s. Anything else is stale. */
  fresh: boolean;
  /** Why it is not fresh, in plain words, or "" when it is. */
  reason: string;
}

export interface IntelLive {
  /** Intelligence's charge-target advice is usable: status OK, fresh, not paused. */
  usable: boolean;
  binding: string | null;
  reasonCodes: string[];
}

export interface GentleInputs {
  nowMs: number;
  tz: string;
  // ---- safety floor (the strip's own entities)
  latch: boolean | null;
  banner: string | null;
  recoveryStatus: string | null;
  f4State: string | null;
  alertActive: boolean | null;
  plannedStopOwed: boolean | null;
  baselineOverdue: boolean | null;
  deadmanArmed: boolean | null;
  // ---- the Gentle charge session (the dongle)
  leaseActive: boolean | null;
  leaseStatus: string | null;
  holding: boolean | null;
  operatorNeeded: boolean | null;
  stopNeedsOwner: boolean | null;
  stopState: string | null;
  commandedA: number | null;
  endsAtMs: number | null;
  importCeilingW: number | null;
  lastReason: string | null;
  freePowerActive: boolean | null;
  dumpActive: boolean | null;
  // ---- readiness and gates
  readiness: string | null;
  blockers: string[] | null;
  inhibits: string[] | null;
  hold: "held" | "clear" | null;
  heldBy: string[];
  automation: boolean | null;
  // ---- the automatic law
  autoStatus: string | null;
  autoInputs: AutoInputs;
  requestA: number | null;
  /** The Auto / Manual selector; null when it cannot be read (the package then behaves as Manual and the card says so). */
  mode: "Auto" | "Manual" | null;
  // ---- target and window
  targetEffective: number | null;
  targetConfigured: number | null;
  targetBasis: string | null;
  windowStartMs: number | null;
  windowEndMs: number | null;
  // ---- Intelligence's suggestion
  intentStatus: string | null;
  intentTarget: number | null;
  intentFinishMs: number | null;
  intel: IntelLive;
  // ---- telemetry (every number blanks when not fresh)
  telemetry: Telemetry;
  socPct: number | null;
  /** Watts INTO the battery (positive while charging), 0 while discharging or idle; null when not readable or not fresh. */
  chargeW: number | null;
  /** The battery power as the sensor reads it (positive = discharging), for the "no charge is measured" detail; null when not fresh. */
  batteryW: number | null;
  gridW: number | null;
  importTrusted: boolean | null;
  inverterLinkOk: boolean | null;
  importCeilingHelperW: number | null;
  /** The six inverter slots as the TOU settings card reads them. */
  tou: ReturnType<typeof readTouTable>;
  // ---- UI5 lane C: what the Gentle page needs to say what is in use
  /** Amps into the battery as measured (positive while charging), 0 while discharging or idle; null when not readable or not fresh. */
  chargeA: number | null;
  /** The battery size in kWh from the model helper (above 0 and at most 1,000), or null. */
  capacityKwh: number | null;
  /** The largest current the start gate would allow now (readiness), A; null when unreadable. */
  startHeadroomA: number | null;
  /** The inverter's own grid charge current limit (what it charges at when ECCO asks for nothing), A; null when unreadable. */
  gridChargeA: number | null;
  /** The owner's manual pair: the target battery level (0 = not set) and the finish time "HH:MM"; null when unreadable. */
  manualTargetPct: number | null;
  manualFinish: string | null;
  /** The price lists of the tariff layer (the one price source of the cost). */
  rates: RatesAhead;
}

const pct = (n: number | null): number | null => (n !== null && n >= 0 && n <= 100 ? n : null);

function readTelemetry(states: StatesLike, ids: GentleIds, nowMs: number, tz: string): Telemetry {
  const online = flag(states, ids.telemetry_online);
  if (online !== true) {
    return { online, fresh: false, reason: online === false ? "the dongle is not sending readings" : "the dongle's readings cannot be read" };
  }
  const trusted = flag(states, ids.time_trusted);
  if (trusted !== true) return { online, fresh: true, reason: "" }; // the age check needs a trusted clock (data map FR-TEL)
  const at = parseStamp(stateText(states, ids.telemetry_updated), tz);
  if (at === null) return { online, fresh: false, reason: "the time of the last reading cannot be read" };
  const age = nowMs - at;
  if (age > TELEMETRY_MAX_AGE_MS || age < -TELEMETRY_MAX_SKEW_MS) return { online, fresh: false, reason: "the last reading is out of date" };
  return { online, fresh: true, reason: "" };
}

function readIntel(states: StatesLike): IntelLive {
  const ids = DEFAULT_ADVICE_IDS;
  const status = stateText(states, ids.status);
  const usable = status === "OK" && stateText(states, ids.fresh) === "on" && stateText(states, ids.paused) !== "on";
  if (!usable) return { usable: false, binding: null, reasonCodes: [] };
  const a = states[ids.charge_target]?.attributes;
  const advice = a && typeof a === "object" ? (a as Record<string, unknown>)["advice"] : null;
  const binding = advice && typeof advice === "object" && !Array.isArray(advice) ? (advice as Record<string, unknown>)["binding_constraint"] : null;
  const codes = a && typeof a === "object" ? (a as Record<string, unknown>)["reason_codes"] : null;
  return {
    usable: true,
    binding: typeof binding === "string" && /^[A-Z_]{3,40}$/.test(binding) ? binding : null,
    reasonCodes: Array.isArray(codes) ? codes.filter((c): c is string => typeof c === "string" && /^[A-Z_]{3,40}$/.test(c)).slice(0, 8) : [],
  };
}

/** Read every input of the card. `devPrefix` is the dongle slug the six TOU slot entities are named after. */
export function readGentleInputs(ids: GentleIds, devPrefix: string, states: StatesLike, nowMs: number, tz: string): GentleInputs {
  const telemetry = readTelemetry(states, ids, nowMs, tz);
  const fresh = telemetry.fresh;
  const soc = fresh ? pct(stateNumber(states, ids.battery_soc)) : null;
  const bp = fresh ? stateNumber(states, ids.battery_power) : null;
  const grid = fresh ? stateNumber(states, ids.grid_power) : null;
  const holdText = stateText(states, ids.plan_export_hold);
  const heldByRaw = states[ids.plan_export_hold]?.attributes?.["held_by"];
  const heldBy = Array.isArray(heldByRaw)
    ? heldByRaw.filter((x): x is string => typeof x === "string")
    : typeof heldByRaw === "string" && heldByRaw
      ? heldByRaw.split(/[,;]/).map((x) => x.trim()).filter(Boolean)
      : [];
  const ceilingInForce = stateNumber(states, ids.import_ceiling);
  const helperCeiling = stateNumber(states, ids.import_ceiling_helper);
  const okCeiling = (w: number | null): number | null => (w !== null && w > 0 && w <= 11000 ? w : null);
  const intentTarget = stateNumber(states, ids.intent_target);
  return {
    nowMs,
    tz,
    latch: flag(states, ids.latch),
    banner: stateText(states, ids.recovery_banner),
    recoveryStatus: stateText(states, ids.recovery_status),
    f4State: (() => {
      const t = stateText(states, ids.f4_state);
      return t === null ? null : t.toUpperCase();
    })(),
    alertActive: flag(states, ids.alert_active),
    plannedStopOwed: flag(states, ids.planned_stop_owed),
    baselineOverdue: flag(states, ids.baseline_tick_overdue),
    deadmanArmed: flag(states, ids.deadman_armed),
    leaseActive: flag(states, ids.lease_active),
    leaseStatus: stateText(states, ids.lease_status),
    holding: flag(states, ids.lease_holding),
    operatorNeeded: flag(states, ids.operator_needed),
    stopNeedsOwner: flag(states, ids.stop_needs_owner),
    stopState: stateText(states, ids.stop_state),
    commandedA: stateNumber(states, ids.commanded_current),
    endsAtMs: parseStamp(stateText(states, ids.ends_at), tz),
    importCeilingW: okCeiling(ceilingInForce),
    lastReason: stateText(states, ids.last_reason),
    freePowerActive: flag(states, ids.free_power_active),
    dumpActive: flag(states, ids.dump_active),
    readiness: stateText(states, ids.readiness)?.toUpperCase() ?? null,
    blockers: tokens(states, ids.readiness_blockers),
    inhibits: tokens(states, ids.start_inhibit),
    hold: holdText === "held" ? "held" : holdText === "clear" ? "clear" : null,
    heldBy,
    automation: flag(states, ids.automation_enabled),
    autoStatus: stateText(states, ids.auto_status),
    autoInputs: parseAutoInputs(stateText(states, ids.auto_inputs)),
    requestA: (() => {
      const v = stateNumber(states, ids.request_current);
      return v !== null && v >= 5 && v <= 185 ? v : null;
    })(),
    mode: (() => {
      const t = stateText(states, ids.mode);
      return t === "Auto" || t === "Manual" ? t : null;
    })(),
    targetEffective: pct(stateNumber(states, ids.target_effective)),
    targetConfigured: pct(stateNumber(states, ids.target_configured)),
    targetBasis: stateText(states, ids.target_basis)?.toUpperCase() ?? null,
    windowStartMs: parseIso(stateText(states, ids.window_start)),
    windowEndMs: parseIso(stateText(states, ids.window_end)),
    intentStatus: stateText(states, ids.intent_status)?.toUpperCase() ?? null,
    intentTarget: pct(intentTarget),
    intentFinishMs: parseIso(stateText(states, ids.intent_latest_finish)),
    intel: readIntel(states),
    telemetry,
    socPct: soc,
    chargeW: bp === null ? null : bp < 0 ? -bp : 0,
    batteryW: bp,
    gridW: grid,
    importTrusted: flag(states, ids.import_trusted),
    inverterLinkOk: flag(states, ids.inverter_link_ok),
    importCeilingHelperW: okCeiling(helperCeiling),
    tou: readTouTable(states, devPrefix),
    chargeA: (() => {
      const a = fresh ? stateNumber(states, ids.battery_current) : null;
      return a === null ? null : a < 0 ? -a : 0;
    })(),
    capacityKwh: (() => {
      const c = stateNumber(states, ids.battery_capacity);
      return c !== null && c > 0 && c <= 1000 ? c : null;
    })(),
    startHeadroomA: (() => {
      const a = stateNumber(states, ids.start_headroom);
      return a !== null && a >= 0 && a <= 1000 ? a : null;
    })(),
    gridChargeA: (() => {
      const a = stateNumber(states, ids.grid_charge_current);
      return a !== null && a >= 5 && a <= 185 ? a : null;
    })(),
    manualTargetPct: pct(stateNumber(states, GENTLE_IDS.target_soc)),
    manualFinish: (() => {
      const t = stateText(states, GENTLE_IDS.finish_time);
      return t !== null && /^([01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$/.test(t) ? t.slice(0, 5) : null;
    })(),
    rates: readRatesAhead(states, ids.import_rates_ahead),
  };
}
