// Gentle night planner, CURRENT adapter (read only, offline, unreleased): `planGentleNightAmps(input)` answers "which value of the grid-charge current (inverter
// register 230, in amps) should the charge run at now?" by asking the existing night planner for a power setpoint and converting it. Pure data in, data out: no
// I/O, no clock, no state between calls. It applies and sends NOTHING (`actuationSupported` is false; the label is "model, not a command"). It is NOT exported
// by the package index (the Energy Actions card bundle is pinned and would change).
//
// The plant (PROVISIONAL, one site, one measurement session: see GENTLE_AMPS_PARAMS). With the slot powers high the battery-side charge current is
//     chargeA = min(gain * reg230A, plateauA)
// so a register value above plateauA / gain does not bind. Battery-side power is chargeA times the battery voltage. The taper near full is NOT modelled here:
// the night planner's own plateau-knee-tail model decides it (one taper model only).
//
// How the planner is used (choices, each with its reason):
//  * Setpoint unit. The planner's setpoint S is the MODELLED battery-side power of the register value (BATTERY_DC watts): S(reg) = min(gain*reg, plateauA) * V.
//    `setpointOvershoot` is fixed at 1: the gain already is the commanded-to-realised ratio of this plant, so the planner's overshoot allowance would count it
//    twice and, worse, would divide the ceilings but not the value in force (a value at the ceiling would look 10 % above it on every tick). The planner still
//    credits only its own efficiency band (0.90 pessimistic .. 0.97) on S: a deliberate cushion of about 10 % that covers a gain or voltage error.
//  * Path. UNCONSTRAINED, with the owner's change budget and dwell passed as `params`: every other profile would tighten them (RATE_CONTROLLER_PROPOSED is
//    6 changes at 30 minutes, FREE_POWER_LEASE has no change after the start, TOU_SLOT_EDITOR one at 60 minutes) and that is not this path. UNCONSTRAINED keeps
//    every other check of the planner intact (STOP on a rate above a ceiling, forced decreases, held changes, the knee rules, every refusal).
//  * Ceilings. The two register limits become named BATTERY_DC ceilings, each as the modelled power of the value rounded DOWN to the 5 A step (a limit that is
//    not on the step is never exceeded). The planner's 8000 W firmware setpoint bound stays (the planner cannot go above it): a night that needs more than that
//    is AT_RISK and runs at the ceiling.
//  * Grid import. The planner's own household cap (a fresh demand is required, never guessed) is not enough: when its 8000 W bound binds first it does not limit
//    the value. So the import limit is turned into amps here, on its own, with the planner's own formula (limit minus the margined demand peak, times the charger
//    efficiency), at the higher of the voltage reading and IMPORT_SIZING_VOLTAGE_V (the charge voltage rises while charging), rounded DOWN to the step. The charger
//    efficiency (`chargerEfficiency`, default 0.93, measured 0.944 to 0.954 at one site) is handed to the planner as its own conversion efficiency, so its household cap
//    and this headroom agree exactly. The ceiling is the smallest of the two register limits and that headroom, so no recommended value is modelled above the import limit.
//  * Floor. Default 120 A (owner, 1 Dec 2026: nothing below 120 A is measured), configurable from 60 to 185. The planner's lowest setpoint is the modelled power of the
//    floor current rounded down to 100 W, so the lowest candidate converts back to the floor. A floor whose power is above the planner's own 8000 W bound is refused by it.
//  * Buffer. The planner's buffer is at least `holdMarginMin` (default 10): then "the recommended value held to the window end finishes by the window end minus
//    holdMarginMin" follows from the planner's own OK, and is still checked from its pessimisticHeld world.
//  * Rounding. S is on a 100 W grid; amps are rounded UP to the 5 A step (never under-delivers), then clamped to [floor, ceiling]. A clamp that cuts the
//    delivered power below S means the plan cannot be shown to reach the target: AT_RISK at the ceiling.
//  * Slew. The executor limits a change to `slewA` (40 A) from the value in force. A larger jump is recommended as a step of that size (code SLEWED) and the plan is
//    judged on holding THAT step: AT_RISK when it would not reach the target. A decrease to the ceiling (the value in force is above it) is never slewed: the ceiling
//    outranks the slew, and the executor must not clamp it silently. The executor's other limits (no reduction in the last hour, none in the taper, three forced
//    decreases a night) are the executor's: a refused request leaves reg230NowA unchanged, so the next call asks again.
//  * A change the planner does not hold is made only if the dwell and the change budget (from `inForce`) allow it; a held change keeps the value in force, AT_RISK.
// Voltage is taken at its latest reading for the whole horizon (a rising voltage near full only raises the real power at a fixed current).
import { planGentleNight, DEFAULT_NIGHT_PARAMS } from "./gentleNight.ts";
import type { GentleNightInput, GentleNightPlan, NightCode } from "./gentleNight.ts";
import { CONTROLLER_LABEL } from "./gentleController.ts";
import type { NamedCeiling } from "./gentleController.ts";

export type AmpsParamKind = "PROVISIONAL" | "OWNER_SET" | "MEASURED";

export interface AmpsParam {
  value: number | null;
  kind: AmpsParamKind;
  unit: string;
  meaning: string;
  /** What would replace the value. */
  replacedBy: string;
}

export interface GentleAmpsValues {
  stepA: number;
  floorA: number;
  maxOrdinaryChanges: number;
  dwellMin: number;
  settleSeconds: number;
  gain: number;
  plateauA: number;
  importCeilingW: number | null;
  bufferMin: number;
  maxReg210AgeMin: number;
  maxVoltageAgeMin: number;
  holdMarginMin: number;
  maxReg230A: number;
  slewA: number;
  chargerEfficiency: number;
}

const param = (value: number | null, kind: AmpsParamKind, unit: string, meaning: string, replacedBy: string): Readonly<AmpsParam> => Object.freeze({ value, kind, unit, meaning, replacedBy });

/** One table for every number of this module, in the style of the README's parameter table. MEASURED values come from one installation and one session: treat them as PROVISIONAL defaults. */
export const GENTLE_AMPS_PARAMS: Readonly<Record<keyof GentleAmpsValues, Readonly<AmpsParam>>> = Object.freeze({
  stepA: param(5, "PROVISIONAL", "A", "granularity of register 230 values; every recommendation is a multiple of it", "the executor's proven write granularity"),
  floorA: param(120, "OWNER_SET", "A", "lowest recommended value; 120 A for the first live commissioning (owner, 1 Dec 2026). Nothing below 120 A is measured: configurable from 60 to 185, a lower default needs its own validation first", "measurements at lower currents and the owner's decision"),
  maxOrdinaryChanges: param(8, "PROVISIONAL", "changes", "ordinary changes per window after the start (the start and a forced decrease are free)", "the write budget of the proven executor"),
  dwellMin: param(10, "PROVISIONAL", "min", "least minutes between two changes", "the executor's proven settle time"),
  settleSeconds: param(90, "MEASURED", "s", "seconds the charge current took to settle after a register change (documented only: not used by the code)", "more measurements"),
  gain: param(0.95, "MEASURED", "A/A", "battery amps per register amp while the register binds (114.4 A for 120 A at one site)", "measurements at several values and temperatures"),
  plateauA: param(157, "MEASURED", "A", "battery-side current at which the charge is power limited (about 157 to 158 A, 8.5 kW at 54.5 V, with a register of 185 A)", "measurements at several voltages"),
  importCeilingW: param(11000, "PROVISIONAL", "W", "grid import limit used for the planner's headroom cap (null = none); the real supply limit is a 63 A fuse", "the owner's or installer's figure"),
  bufferMin: param(60, "OWNER_SET", "min", "finish-early buffer before the window end (0 to 120 in steps of 5)", "the owner's setting"),
  maxReg210AgeMin: param(15, "PROVISIONAL", "min", "register 210 readings older than this are stale", "the real update rate of the reading"),
  maxVoltageAgeMin: param(15, "PROVISIONAL", "min", "battery voltage readings older than this are stale", "the real update rate of the reading"),
  holdMarginMin: param(10, "OWNER_SET", "min", "a recommended value held to the window end must finish this long before it (also the least planner buffer)", "the owner's decision"),
  maxReg230A: param(185, "OWNER_SET", "A", "register 230 above this is refused (the inverter's own range)", "the inverter's documented range"),
  slewA: param(40, "PROVISIONAL", "A", "largest change from the value in force per recommendation (the executor's slew limit); a larger jump is recommended as a step of this size", "the proven executor"),
  chargerEfficiency: param(0.93, "PROVISIONAL", "W/W", "charger AC to battery DC efficiency of the import model, 0.80 to 0.99 (measured 0.944 at 114 A and 0.954 at the 157 A plateau at one site, keeping a 1 to 2 percent margin)", "measurements at more currents, voltages and temperatures"),
});

/** The overrides an input may carry. Gain, plateau and floor have their own input fields; the maximum and the settle time are fixed. */
export type GentleAmpsOverrides = Partial<Pick<GentleAmpsValues, "stepA" | "maxOrdinaryChanges" | "dwellMin" | "importCeilingW" | "chargerEfficiency" | "bufferMin" | "maxReg210AgeMin" | "maxVoltageAgeMin" | "holdMarginMin">>;

/**
 * The voltage the grid import is sized at when the reading is lower (PROVISIONAL): the charge voltage rises by about 1.5 to 3 V during a charge, so the import of a
 * value is modelled at the higher of the reading and this. A reading of 48 V would otherwise allow 135 A against a modelled import of 10842 W at 48 V and 12049 W at 56 V.
 */
export const IMPORT_SIZING_VOLTAGE_V = 56.0;

/** Plausible battery voltage for a 48 V class pack, volts (PROVISIONAL): anything else is a bad reading, never used. */
export const BATTERY_VOLTAGE_RANGE_V: readonly [number, number] = Object.freeze([30, 80] as const);

export const GENTLE_AMPS_CODES = [
  "INPUT_INVALID", "PARAMS_INVALID", "AMPS_INVALID", "POWER_INVALID",
  "REG230_ORIGINAL_UNKNOWN", "REG230_ORIGINAL_BELOW_FLOOR", "REG230_ORIGINAL_ABOVE_MAX", "REG210_UNKNOWN", "REG210_STALE",
  "VOLTAGE_UNKNOWN", "VOLTAGE_STALE", "VOLTAGE_IMPLAUSIBLE", "CEILING_BELOW_FLOOR",
  "REG230_NOW_INVALID", "FOREIGN_CHANGE", "READBACK_MISSING",
  "PLANNER_REFUSED", "PLANNER_STOP", "NO_NEED_AT_TARGET", "CONVERSION_FAILED",
  "OK_LOWEST_STEP", "OK_AT_FLOOR", "OK_KEEP", "AT_RISK_RUN_AT_CEILING", "AT_RISK_CHANGE_HELD", "AT_RISK_HOLD_MISSES", "FORCED_TO_CEILING", "SLEWED",
] as const;
export type AmpsCode = (typeof GENTLE_AMPS_CODES)[number];

const CODE_TEXT: Readonly<Record<AmpsCode, string>> = Object.freeze({
  INPUT_INVALID: "The input or a required record is missing or unreadable: nothing is recommended.",
  PARAMS_INVALID: "A parameter, override, gain, plateau or floor is not a number inside its bounds (or an override is unknown): nothing is recommended.",
  AMPS_INVALID: "A current is not a finite number of at least 0.",
  POWER_INVALID: "A power is not a finite number of at least 0.",
  REG230_ORIGINAL_UNKNOWN: "The value of register 230 at lease start is unknown or not a positive number: nothing is recommended (it is the upper limit and the value to restore).",
  REG230_ORIGINAL_BELOW_FLOOR: "The value of register 230 at lease start is below the floor: refused, because no value would be both at least the floor and at most that limit.",
  REG230_ORIGINAL_ABOVE_MAX: "The value of register 230 at lease start is above the inverter's range: refused (a reading that cannot be right is never used).",
  REG210_UNKNOWN: "Register 210 (battery maximum charge current) is unknown or not a positive number: nothing is recommended (it is a safety ceiling, never guessed).",
  REG210_STALE: "Register 210 was read longer ago than the limit, or its age is unknown: nothing is recommended.",
  VOLTAGE_UNKNOWN: "The battery voltage is unknown: nothing is recommended (amps cannot be turned into power).",
  VOLTAGE_STALE: "The battery voltage was read longer ago than the limit, or its age is unknown: nothing is recommended.",
  VOLTAGE_IMPLAUSIBLE: "The battery voltage is outside the plausible range: nothing is recommended.",
  CEILING_BELOW_FLOOR: "The ceiling (the smaller of register 230 at lease start and register 210, and the grid headroom, on the current step) is below the floor: no value is both safe and above the floor, so no value is recommended (with a value in force: stop).",
  REG230_NOW_INVALID: "The value in force is not a multiple of the step inside the floor and the inverter's range: nothing is recommended.",
  FOREIGN_CHANGE: "Register 230 is not what the controller last wrote (or changed before the first write): someone else changed it, so nothing is recommended until the owner resolves it.",
  READBACK_MISSING: "Register 230 could not be read back although a value was written: nothing is recommended.",
  PLANNER_REFUSED: "The night planner cannot plan from these inputs (see its codes): nothing is recommended.",
  PLANNER_STOP: "The night planner recommends a stop: the value in force is above a ceiling that no allowed value can respect.",
  NO_NEED_AT_TARGET: "The battery reading is at or above the target: nothing to charge, no value is recommended.",
  CONVERSION_FAILED: "The planner's setpoint could not be turned into a current: nothing is recommended.",
  OK_LOWEST_STEP: "The lowest step of the current whose pessimistic simulation reaches the target by the deadline, and held for the rest of the window it still finishes before the hold margin.",
  OK_AT_FLOOR: "The floor already reaches the target by the deadline and nothing gentler is offered.",
  OK_KEEP: "The value in force still reaches the target by the deadline: it stays.",
  AT_RISK_RUN_AT_CEILING: "The target is at risk or cannot be reached: the highest allowed value is recommended (or the step toward it), the target is never lowered.",
  AT_RISK_CHANGE_HELD: "The target is at risk but the change is held (the dwell, the change budget or the knee): the value in force stays for now, and the held value does not reach the target.",
  AT_RISK_HOLD_MISSES: "The planner's value cannot be recommended as it stands (the allowed step delivers less, or the slew limit cuts the jump) and the value recommended, held for the rest of the window, cannot be shown to finish before the hold margin: the plan is at risk.",
  SLEWED: "The change is larger than the executor's slew limit: the recommendation is a step of that size toward it, and the plan is judged on holding that step.",
  FORCED_TO_CEILING: "The value in force is above the ceiling (a register limit or the grid headroom): it must come down to the ceiling at the latest, whatever the change budget and the dwell say.",
});

export type AmpsStatus = "OK" | "AT_RISK" | "NO_NEED" | "STOP_RECOMMENDED" | "NO_RECOMMENDATION";
export type AmpsChange = "START" | "KEEP" | "INCREASE" | "DECREASE" | "STOP" | "NONE";
export type AmpsLimit = "REG230_AT_LEASE_START" | "REG210_BATTERY_MAX_CHARGE" | "GRID_HEADROOM";

export const GENTLE_AMPS_ACTUATION_NOTE = "This module only computes a recommendation. It applies and sends nothing; a separate executor (not part of this package) would have to write the value, restore the original one and keep its own write budget.";

export interface GentleAmpsInput extends Pick<GentleNightInput, "targetSocPct" | "chargeWindow" | "clockDay" | "elapsedMin" | "drainBoundW" | "socPct" | "socAgeMin" | "previousSoc" | "capacityKwh" | "learnedCapacityKwh"> {
  /** Finish-early buffer (0 to 120 in steps of 5); missing = 60. The planner uses at least `holdMarginMin`. */
  bufferMin?: number;
  /** Household demand peak over the rest of the window, excluding the charger (the planner's own fields). Required while a grid import limit is set. */
  household?: { demandPeakW?: number | null; demandAgeMin?: number | null } | null;
  /** The executor's bookkeeping: when the value in force was set (null = long ago) and the ordinary changes used since the start. REQUIRED, and valid, whenever a value of the controller's own is in force (a missing or garbage record would reset the dwell and the budget). */
  inForce?: { lastChangeAtMin: number | null; changesUsed: number } | null;
  /** Register 230 at lease start: the upper limit and the value to restore. Required. */
  reg230OriginalA: number | null;
  /** Register 210 (battery maximum charge current) read now, and how many minutes ago. Required. */
  reg210A: number | null;
  reg210AgeMin: number | null;
  /** Register 230 read back now; null until the controller has written its first value (nothing of its own is in force). */
  reg230NowA: number | null;
  /** What the controller last wrote in this lease. REQUIRED: null = nothing written yet (the register must then still hold the original value, or be unread). */
  lastWrittenA: number | null;
  /** The battery voltage and its age. Required. */
  batteryVoltageV: number | null;
  batteryVoltageAgeMin: number | null;
  gain?: number;
  plateauA?: number;
  floorA?: number;
  overrides?: GentleAmpsOverrides;
}

export interface GentleAmpsPlan {
  label: typeof CONTROLLER_LABEL;
  actuationSupported: false;
  actuationNote: string;
  status: AmpsStatus;
  /** The value of register 230 to write now: a multiple of the step inside [floor, ceiling], or null when nothing is recommended. */
  register230A: number | null;
  change: AmpsChange;
  /** True when the change draws on the ordinary change budget (a start and a forced decrease to the ceiling do not). */
  ordinaryChange: boolean;
  /** True for a forced decrease: the value in force was above the ceiling and the recommendation is the ceiling (the executor's cap of forced decreases a night applies). */
  forced: boolean;
  /** The lowest step that delivers the planner's needed power, clamped to the floor and the ceiling (`planner.now.neededMeetsDeadline` says whether that power reaches the target by the deadline). */
  neededA: number | null;
  /** The highest allowed value: the register limits and, when it is the lowest, the grid headroom, each rounded down to the step. */
  ceilingA: number | null;
  bindingLimit: AmpsLimit | null;
  /** The recommended value held for the rest of the window finishes by the window end minus the hold margin in the planner's pessimistic world; null when no plan. */
  holdReachesTarget: boolean | null;
  plannerStatus: GentleNightPlan["status"] | null;
  plannerCodes: NightCode[];
  plannerReasons: string[];
  codes: AmpsCode[];
  /** "CODE: text" */
  explanation: string;
  expectedFinish: GentleNightPlan["expectedFinish"];
  planner: GentleNightPlan | null;
}

// ---- numbers --------------------------------------------------------------------------------------------------------------------------------------

const isNum = (x: unknown): x is number => typeof x === "number" && Number.isFinite(x);
const EPS = 1e-9;
const ceilStep = (x: number, step: number): number => Math.ceil(x / step - EPS) * step;
const floorStep = (x: number, step: number): number => Math.floor(x / step + EPS) * step;
const SAME_A = 1e-6;
const PLANNER_STEP_W = 100;

type Bound = readonly [number, number];
const BOUNDS: Readonly<Record<string, Bound>> = Object.freeze({
  stepA: [1, 25], floorA: [60, 185], maxOrdinaryChanges: [0, 20], dwellMin: [0, 240], gain: [0.5, 1.1], plateauA: [20, 400], importCeilingW: [0, 100000],
  bufferMin: [0, 120], maxReg210AgeMin: [1, 120], maxVoltageAgeMin: [1, 120], holdMarginMin: [0, 60], chargerEfficiency: [0.8, 0.99],
});
const INTEGER_PARAMS: readonly string[] = ["stepA", "maxOrdinaryChanges"];

function inBound(name: string, v: unknown): v is number {
  const b = BOUNDS[name] as Bound;
  return isNum(v) && v >= b[0] && v <= b[1] && (!INTEGER_PARAMS.includes(name) || Number.isInteger(v));
}

// ---- the pure conversions -------------------------------------------------------------------------------------------------------------------------

export interface AmpsValueResult {
  value: number | null;
  reason: AmpsCode | null;
}

export interface RegisterAResult extends AmpsValueResult {
  /** What cut the value: the floor, the ceiling, or the plateau (the power asked is more than the plant can ever deliver, so the ceiling is returned). */
  clamp: "FLOOR" | "CEILING" | "PLATEAU" | null;
}

/** The reason a voltage / gain / plateau triple cannot be used, or null. Nothing is guessed: unknown, non-numeric or implausible values are refused. */
function plantProblem(voltageV: unknown, gain: unknown, plateauA: unknown): AmpsCode | null {
  if (!isNum(voltageV)) return "VOLTAGE_UNKNOWN";
  if (voltageV < BATTERY_VOLTAGE_RANGE_V[0] || voltageV > BATTERY_VOLTAGE_RANGE_V[1]) return "VOLTAGE_IMPLAUSIBLE";
  if (!inBound("gain", gain) || !inBound("plateauA", plateauA)) return "PARAMS_INVALID";
  return null;
}

/**
 * Battery-side power in W of a register 230 value: min(gain * regA, plateauA) * voltage. null with a reason code for an unknown, negative or non-numeric
 * current, voltage, gain or plateau (never guessed).
 */
export function ampsToBatteryW(regA: number | null | undefined, voltageV: number | null | undefined, gain: number, plateauA: number): AmpsValueResult {
  if (!isNum(regA) || regA < 0) return { value: null, reason: "AMPS_INVALID" };
  const problem = plantProblem(voltageV, gain, plateauA);
  if (problem !== null || !isNum(voltageV)) return { value: null, reason: problem ?? "VOLTAGE_UNKNOWN" };
  return { value: Math.min(gain * regA, plateauA) * voltageV, reason: null };
}

/**
 * The register 230 value that delivers at least `batteryW`: the power over (voltage * gain), ROUNDED UP to the step so the plan never under-delivers, then
 * clamped into [floor, ceiling] (the floor rounded up, the ceiling rounded down to the step: the result is a multiple of the step and never above the ceiling).
 * Power above what the plant can deliver (plateau * voltage) returns the ceiling. null with a reason code for an unknown, negative or non-numeric input, or a
 * ceiling below the floor.
 */
export function batteryWToRegisterA(batteryW: number | null | undefined, voltageV: number | null | undefined, gain: number, plateauA: number, floorA: number, ceilingA: number, stepA = 5): RegisterAResult {
  const none = (reason: AmpsCode): RegisterAResult => ({ value: null, reason, clamp: null });
  if (!isNum(batteryW) || batteryW < 0) return none("POWER_INVALID");
  const problem = plantProblem(voltageV, gain, plateauA);
  if (problem !== null || !isNum(voltageV)) return none(problem ?? "VOLTAGE_UNKNOWN");
  if (!inBound("stepA", stepA) || !isNum(floorA) || floorA < 0 || !isNum(ceilingA) || ceilingA <= 0) return none("PARAMS_INVALID");
  const lo = ceilStep(floorA, stepA);
  const hi = floorStep(ceilingA, stepA);
  if (lo > hi) return none("CEILING_BELOW_FLOOR");
  if (batteryW > plateauA * voltageV + EPS) return { value: hi, reason: null, clamp: "PLATEAU" };
  const wanted = ceilStep(batteryW / (voltageV * gain), stepA);
  if (wanted > hi) return { value: hi, reason: null, clamp: "CEILING" };
  if (wanted < lo) return { value: lo, reason: null, clamp: "FLOOR" };
  return { value: wanted, reason: null, clamp: null };
}

// ---- the plan -------------------------------------------------------------------------------------------------------------------------------------

type Resolved = GentleAmpsValues;

function resolveParams(input: GentleAmpsInput): { ok: true; v: Resolved } | { ok: false; code: AmpsCode; detail: string } {
  const v: Resolved = {} as Resolved;
  for (const k of Object.keys(GENTLE_AMPS_PARAMS) as (keyof GentleAmpsValues)[]) (v as unknown as Record<string, number | null>)[k] = GENTLE_AMPS_PARAMS[k].value;
  const over = input.overrides;
  if (over !== undefined && over !== null) {
    if (typeof over !== "object") return { ok: false, code: "PARAMS_INVALID", detail: "overrides is not an object." };
    for (const k of Object.keys(over)) {
      if (!["stepA", "maxOrdinaryChanges", "dwellMin", "importCeilingW", "chargerEfficiency", "bufferMin", "maxReg210AgeMin", "maxVoltageAgeMin", "holdMarginMin"].includes(k)) return { ok: false, code: "PARAMS_INVALID", detail: "Unknown override " + k + "." };
      const x = (over as Record<string, unknown>)[k];
      if (x === undefined) continue;
      if (k === "importCeilingW" && x === null) v.importCeilingW = null;
      else if (inBound(k, x)) (v as unknown as Record<string, number>)[k] = x;
      else return { ok: false, code: "PARAMS_INVALID", detail: "Override " + k + " is not a number inside " + (BOUNDS[k] as Bound)[0] + " to " + (BOUNDS[k] as Bound)[1] + "." };
    }
  }
  for (const k of ["gain", "plateauA", "floorA"] as const) {
    const x = input[k];
    if (x === undefined) continue;
    if (!inBound(k, x)) return { ok: false, code: "PARAMS_INVALID", detail: k + " is not a number inside " + (BOUNDS[k] as Bound)[0] + " to " + (BOUNDS[k] as Bound)[1] + "." };
    v[k] = x;
  }
  // the buffer: the input's, else the override or the default; the planner's own rule (a multiple of 5 from 0 to 120), checked here because the effective buffer is derived from it
  const buffer = input.bufferMin === undefined ? v.bufferMin : input.bufferMin;
  if (!inBound("bufferMin", buffer) || buffer % 5 !== 0) return { ok: false, code: "PARAMS_INVALID", detail: "bufferMin is not a multiple of 5 from 0 to 120." };
  v.bufferMin = buffer;
  if (v.floorA % v.stepA !== 0 || v.floorA > v.maxReg230A) return { ok: false, code: "PARAMS_INVALID", detail: "floorA is not a multiple of stepA inside the inverter's range." };
  return { ok: true, v };
}

function build(over: Partial<GentleAmpsPlan> & Pick<GentleAmpsPlan, "status" | "codes">, detail = "", primary?: string, primaryText?: string): GentleAmpsPlan {
  const head = over.codes[0] as AmpsCode;
  const code = primary ?? head;
  const text = primaryText ?? CODE_TEXT[head];
  return {
    label: CONTROLLER_LABEL, actuationSupported: false, actuationNote: GENTLE_AMPS_ACTUATION_NOTE, register230A: null, change: "NONE", ordinaryChange: false, forced: false, neededA: null,
    ceilingA: null, bindingLimit: null, holdReachesTarget: null, plannerStatus: null, plannerCodes: [], plannerReasons: [],
    expectedFinish: null, planner: null, ...over, explanation: code + ": " + text + (detail === "" ? "" : " " + detail),
  };
}

const refuse = (code: AmpsCode, bits: Partial<GentleAmpsPlan> = {}, detail = ""): GentleAmpsPlan => build({ status: "NO_RECOMMENDATION", codes: [code], ...bits }, detail);

/**
 * The night plan in amps. Never throws: anything unreadable gives NO_RECOMMENDATION with INPUT_INVALID. The input is never changed. Fail closed: a stale or missing
 * register 210, voltage or SOC, a register 230 at lease start outside the floor and 185 A, a value that is not what was last written (FOREIGN_CHANGE), a missing
 * `lastWrittenA` or `inForce` record, and every planner refusal give no recommendation.
 */
export function planGentleNightAmps(input: GentleAmpsInput): GentleAmpsPlan {
  try {
    return planInner(input);
  } catch {
    return refuse("INPUT_INVALID", {}, "The input could not be read.");
  }
}

function planInner(input: GentleAmpsInput): GentleAmpsPlan {
  if (input === null || typeof input !== "object") return refuse("INPUT_INVALID");
  const pr = resolveParams(input);
  if (!pr.ok) return refuse(pr.code, {}, pr.detail);
  const v = pr.v;
  const step = v.stepA;

  // the registers and the voltage: required, fresh, plausible (never guessed)
  const orig = input.reg230OriginalA;
  if (!isNum(orig) || orig <= 0) return refuse("REG230_ORIGINAL_UNKNOWN");
  if (orig > v.maxReg230A) return refuse("REG230_ORIGINAL_ABOVE_MAX");
  if (orig < v.floorA) return refuse("REG230_ORIGINAL_BELOW_FLOOR");
  const r210 = input.reg210A;
  if (!isNum(r210) || r210 <= 0) return refuse("REG210_UNKNOWN");
  const r210Age = input.reg210AgeMin;
  if (!isNum(r210Age) || r210Age < 0 || r210Age > v.maxReg210AgeMin) return refuse("REG210_STALE");
  const volts = input.batteryVoltageV;
  if (!isNum(volts)) return refuse("VOLTAGE_UNKNOWN");
  if (volts < BATTERY_VOLTAGE_RANGE_V[0] || volts > BATTERY_VOLTAGE_RANGE_V[1]) return refuse("VOLTAGE_IMPLAUSIBLE");
  const voltAge = input.batteryVoltageAgeMin;
  if (!isNum(voltAge) || voltAge < 0 || voltAge > v.maxVoltageAgeMin) return refuse("VOLTAGE_STALE");
  const regCeilA = floorStep(Math.min(orig, r210), step);
  const regLimit: AmpsLimit = floorStep(orig, step) <= floorStep(r210, step) ? "REG230_AT_LEASE_START" : "REG210_BATTERY_MAX_CHARGE";
  const regInfo = { ceilingA: regCeilA, bindingLimit: regLimit };

  // the value in force: only the controller's own value counts; a value that is not what it last wrote is someone else's (lastWrittenA is required)
  const last = input.lastWrittenA;
  if (last === undefined) return refuse("INPUT_INVALID", regInfo, "lastWrittenA is required (null = nothing written yet).");
  const nowRaw = input.reg230NowA === undefined ? null : input.reg230NowA;
  let inForceA: number | null = null;
  if (last !== null) {
    if (!isNum(last)) return refuse("REG230_NOW_INVALID", regInfo);
    if (!isNum(nowRaw)) return refuse("READBACK_MISSING", regInfo);
    if (Math.abs(nowRaw - last) > SAME_A) return refuse("FOREIGN_CHANGE", regInfo);
    inForceA = nowRaw;
  } else if (nowRaw !== null) {
    if (!isNum(nowRaw)) return refuse("REG230_NOW_INVALID", regInfo);
    if (Math.abs(nowRaw - orig) > SAME_A) return refuse("FOREIGN_CHANGE", regInfo);
  }
  if (inForceA !== null && (inForceA < v.floorA || inForceA > v.maxReg230A || Math.abs(inForceA - Math.round(inForceA / step) * step) > SAME_A)) return refuse("REG230_NOW_INVALID", regInfo);
  // the executor's record of the value in force: without a valid one the dwell and the change budget would silently reset
  let rec: { lastChangeAtMin: number | null; changesUsed: number } = { lastChangeAtMin: null, changesUsed: 0 };
  if (inForceA !== null) {
    const r = input.inForce;
    if (r === undefined || r === null || typeof r !== "object" || !(r.lastChangeAtMin === null || isNum(r.lastChangeAtMin)) || !Number.isInteger(r.changesUsed) || r.changesUsed < 0 || r.changesUsed > v.maxOrdinaryChanges + 3) {
      return refuse("INPUT_INVALID", regInfo, "inForce is missing or not {lastChangeAtMin, changesUsed} (whole number from 0 to " + (v.maxOrdinaryChanges + 3) + "), and a value is in force.");
    }
    rec = { lastChangeAtMin: r.lastChangeAtMin, changesUsed: r.changesUsed };
  }
  // a ceiling below the floor: nothing is both safe and allowed; with a value in force that is a stop
  const belowFloor = (ceilingA: number, bindingLimit: AmpsLimit, bits: Partial<GentleAmpsPlan> = {}): GentleAmpsPlan =>
    inForceA === null ? refuse("CEILING_BELOW_FLOOR", { ceilingA, bindingLimit, ...bits }) : build({ status: "STOP_RECOMMENDED", codes: ["CEILING_BELOW_FLOOR"], change: "STOP", ceilingA, bindingLimit, ...bits }, "A value is in force: stop.");
  if (regCeilA < v.floorA) return belowFloor(regCeilA, regLimit);

  // amps to the planner's units (battery-side watts)
  const toW = (a: number): number => ampsToBatteryW(a, volts, v.gain, v.plateauA).value as number;
  const floorW = Math.max(100, floorStep(toW(v.floorA), PLANNER_STEP_W));
  const ceilings: NamedCeiling[] = [
    { name: "reg230_at_lease_start", watts: toW(floorStep(orig, step)), basis: "BATTERY_DC" },
    { name: "reg210_battery_max_charge", watts: toW(floorStep(r210, step)), basis: "BATTERY_DC", ageMin: r210Age },
  ];
  const hh = input.household !== undefined && input.household !== null && typeof input.household === "object" ? input.household : {};
  const planned: GentleNightInput = {
    targetSocPct: input.targetSocPct, bufferMin: Math.max(v.bufferMin, ceilStep(v.holdMarginMin, 5)), chargeWindow: input.chargeWindow, clockDay: input.clockDay, elapsedMin: input.elapsedMin,
    drainBoundW: input.drainBoundW, socPct: input.socPct, socAgeMin: input.socAgeMin, previousSoc: input.previousSoc, capacityKwh: input.capacityKwh, learnedCapacityKwh: input.learnedCapacityKwh,
    ceilings, household: { gridImportLimitW: v.importCeilingW, demandPeakW: hh.demandPeakW, demandAgeMin: hh.demandAgeMin },
    // the value in force as a planner setpoint: rounded DOWN to its 100 W grid (never credits more than is delivered) and at most the planner's firmware setpoint
    // bound (a register value that delivers more than 8000 W is not a breach of a bound that only limits the planner's own candidates)
    inForce: { setpointW: inForceA === null ? null : Math.min(floorStep(toW(inForceA), PLANNER_STEP_W), DEFAULT_NIGHT_PARAMS.hardMaxW), lastChangeAtMin: rec.lastChangeAtMin, changesUsed: rec.changesUsed },
    actuatorProfile: "UNCONSTRAINED",
    // the charger efficiency is the planner's own grid-to-battery conversion efficiency for its household cap: the planner and the headroom below agree exactly
    params: { minW: floorW, setpointOvershoot: 1, dwellMin: v.dwellMin, maxChanges: v.maxOrdinaryChanges, setpointConversionEff: v.chargerEfficiency },
  };
  const plan = planGentleNight(planned);
  const passed = { plannerStatus: plan.status, plannerCodes: plan.codes.slice(), plannerReasons: plan.reasons.slice(), expectedFinish: plan.expectedFinish, planner: plan };

  if (plan.status === "INPUTS_UNUSABLE" || plan.status === "CLOCK_CHANGE_NIGHT_REFUSED") {
    return build({ status: "NO_RECOMMENDATION", codes: ["PLANNER_REFUSED"], ...regInfo, ...passed }, "", plan.codes[0], plan.reasons[0]);
  }
  if (plan.status === "NO_NEED") return build({ status: "NO_NEED", codes: ["NO_NEED_AT_TARGET"], ...regInfo, ...passed });
  if (plan.status === "STOP_RECOMMENDED") return build({ status: "STOP_RECOMMENDED", codes: ["PLANNER_STOP"], change: "STOP", ...regInfo, ...passed });

  // the ceiling in amps: the register limits and the grid import headroom, each rounded down to the step. The headroom is worked out here, whatever limit binds the
  // planner (its 8000 W bound can bind first), with the planner's own formula, and sized at the higher charge voltage.
  const setpointW = plan.now.setpointW;
  if (!isNum(setpointW)) return refuse("CONVERSION_FAILED", { ...regInfo, ...passed });
  let ceilingA = regCeilA;
  let bindingLimit = regLimit;
  if (v.importCeilingW !== null) {
    const peak = hh.demandPeakW;
    if (!isNum(peak)) return refuse("CONVERSION_FAILED", { ...regInfo, ...passed });
    const headW = Math.max(0, (v.importCeilingW - peak * (1 + DEFAULT_NIGHT_PARAMS.demandMarginPct / 100)) * v.chargerEfficiency);
    const headA = floorStep(headW / (Math.max(volts, IMPORT_SIZING_VOLTAGE_V) * v.gain), step);
    if (headA < ceilingA) {
      ceilingA = headA;
      bindingLimit = "GRID_HEADROOM";
    }
  }
  if (ceilingA < v.floorA) return belowFloor(ceilingA, bindingLimit, passed);
  const conv = batteryWToRegisterA(setpointW, volts, v.gain, v.plateauA, v.floorA, ceilingA, step);
  const need = batteryWToRegisterA(isNum(plan.now.neededW) ? plan.now.neededW : null, volts, v.gain, v.plateauA, v.floorA, ceilingA, step);
  if (conv.value === null) return refuse("CONVERSION_FAILED", { ceilingA, bindingLimit, ...passed });

  // A register value above the ceiling must come down whatever the planner says: where the plateau limits the power, a value above the register ceiling delivers the
  // same power as the ceiling itself, so the planner (which sees watts) cannot see the breach. Such a decrease is forced: free of the budget and the dwell.
  const aboveCeiling = inForceA !== null && inForceA > ceilingA + SAME_A;
  // the planner keeps the value in force; it HOLDS a change only when it says so (a keep at its own ceiling carries no such code)
  const planKeep = plan.now.change === "KEEP" && inForceA !== null;
  const plannerHeld = planKeep && plan.codes.some((c) => c === "HELD_DWELL" || c === "HELD_BUDGET" || c === "HELD_PAST_KNEE");
  // a change the planner did not plan (a raise to the ceiling) still needs the dwell and the change budget
  const canChange = rec.changesUsed < v.maxOrdinaryChanges && (rec.lastChangeAtMin === null || input.elapsedMin - rec.lastChangeAtMin >= v.dwellMin - EPS);
  // the pessimistic world with the planner's first rate held finishes before the window end minus the hold margin, and the value really delivers that rate
  const held = plan.band === null ? null : plan.band.pessimisticHeld;
  const windowMin = plan.windowRealMin;
  const bandHolds = held !== null && isNum(windowMin) && held.finishMin !== null && held.finishMin <= windowMin - v.holdMarginMin + EPS;
  const delivers = (a: number): boolean => toW(a) + EPS >= setpointW;
  let value = planKeep ? (aboveCeiling ? ceilingA : (inForceA as number)) : conv.value;
  let ok = plan.status === "OK" && bandHolds;
  if (!ok) {
    // at risk: the highest allowed value, unless the change is held (the planner's hold, or the dwell or the budget): then the value in force stays
    value = ceilingA;
    if (inForceA !== null && !aboveCeiling && (plannerHeld || !canChange)) value = inForceA;
  }
  // the slew limit: a jump larger than the executor accepts is recommended as a step of that size; the ceiling outranks it
  let slewed = false;
  if (inForceA !== null) {
    const stepped = Math.min(Math.min(Math.max(value, inForceA - v.slewA), inForceA + v.slewA), ceilingA);
    slewed = stepped !== value;
    value = stepped;
  }
  value = Math.min(Math.max(value, v.floorA), ceilingA);
  ok = ok && delivers(value);   // judged on the value that will really be held: the allowed step, or the slewed step
  const change: AmpsChange = inForceA === null ? "START" : value > inForceA + SAME_A ? "INCREASE" : value < inForceA - SAME_A ? "DECREASE" : "KEEP";
  // forced: the value in force is above the ceiling and the recommendation is the ceiling itself (a decrease the budget and the dwell never hold back)
  const forced = aboveCeiling && value === ceilingA;
  const code: AmpsCode = ok
    ? (planKeep && !aboveCeiling ? "OK_KEEP" : value <= v.floorA ? "OK_AT_FLOOR" : "OK_LOWEST_STEP")
    : plan.status === "OK" ? "AT_RISK_HOLD_MISSES" : value === ceilingA || slewed ? "AT_RISK_RUN_AT_CEILING" : "AT_RISK_CHANGE_HELD";
  const codes: AmpsCode[] = [code];
  if (slewed) codes.push("SLEWED");
  if (forced) codes.push("FORCED_TO_CEILING");
  return build({
    status: ok ? "OK" : "AT_RISK", codes, register230A: value, change, ordinaryChange: (change === "INCREASE" || change === "DECREASE") && !forced, forced, neededA: need.value,
    ceilingA, bindingLimit, holdReachesTarget: bandHolds && delivers(value), ...passed,
  });
}
