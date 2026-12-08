// Gentle charging controls (pure data): the entities, the closed list of calls and the view model of the Gentle block of the plan section.
//
//   * The card only writes the SETTINGS the package reads (home-assistant/packages/ecco_gentle_charge.yaml): the Auto/Manual selector, the
//     manual current, the target battery level and the finish time. Nothing here starts a charge, writes a charge current to the inverter or
//     presses a button: the guarded Gentle start and the plan hand-over stay the only path to the dongle.
//   * `isGentleServiceCall` is the allow-list for these calls (planActions.ts `isPlanServiceCall` delegates to it): exactly one of four
//     helper writes, with exactly the data below, and a value inside the helper's own range. Home Assistant checks the range again.
//   * In Auto mode the current is the package's automatic request (read only here); the manual helper is not offered.
// Pure: no DOM, no Lit, no Home Assistant object, no clock, no storage.

// The entities the Gentle block reads and writes. The block between the markers is strict JSON (a Python test reads it and checks that the
// package defines exactly these).
// BEGIN GENTLE_IDS_JSON
export const GENTLE_IDS = {
  "mode": "input_select.ecco_gentle_mode",
  "manual_current": "input_number.ecco_gentle_request_manual",
  "target_soc": "input_number.ecco_gentle_manual_target_soc",
  "finish_time": "input_datetime.ecco_gentle_manual_window_end",
  "auto_request": "sensor.ecco_gentle_auto_request",
  "status": "sensor.ecco_gentle_auto_status"
} as const;
// END GENTLE_IDS_JSON

// The same range as the package's manual current helper: 5 A to 185 A in steps of 5 A (37 values).
export const GENTLE_CURRENT_MIN = 5;
export const GENTLE_CURRENT_MAX = 185;
export const GENTLE_CURRENT_STEP = 5;

export type GentleMode = "Manual" | "Auto";
export const GENTLE_MODES: readonly GentleMode[] = ["Manual", "Auto"];

/** One helper write, as data. The domain / service pair is one of exactly three; the data is built here and checked again by `isGentleServiceCall`. */
export interface GentleServiceCall {
  readonly domain: "input_select" | "input_number" | "input_datetime";
  readonly service: "select_option" | "set_value" | "set_datetime";
  readonly data: Readonly<Record<string, string | number>>;
}

const validCurrent = (v: unknown): v is number =>
  typeof v === "number" && Number.isInteger(v) && v >= GENTLE_CURRENT_MIN && v <= GENTLE_CURRENT_MAX && v % GENTLE_CURRENT_STEP === 0;
const validTarget = (v: unknown): v is number => typeof v === "number" && Number.isInteger(v) && v >= 0 && v <= 100;
const TIME_RE = /^([01][0-9]|2[0-3]):[0-5][0-9](?::00)?$/;

/** The selector write. Anything but "Manual" or "Auto" is refused (null). */
export function gentleModeCall(option: string): GentleServiceCall | null {
  return option === "Manual" || option === "Auto" ? { domain: "input_select", service: "select_option", data: { entity_id: GENTLE_IDS.mode, option } } : null;
}

/** The manual current: a whole multiple of 5 A from 5 A to 185 A, as text or number (a form control gives text). */
export function gentleCurrentCall(raw: string | number): GentleServiceCall | null {
  const v = typeof raw === "number" ? raw : /^[0-9]{1,3}$/.test(raw.trim()) ? Number(raw.trim()) : NaN;
  return validCurrent(v) ? { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.manual_current, value: v } } : null;
}

/** The target battery level: a whole percent, 0 (not set) to 100. */
export function gentleTargetCall(raw: string | number): GentleServiceCall | null {
  const v = typeof raw === "number" ? raw : /^[0-9]{1,3}$/.test(raw.trim()) ? Number(raw.trim()) : NaN;
  return validTarget(v) ? { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.target_soc, value: v } } : null;
}

/** The finish time of day: "HH:MM" (or "HH:MM:00") from a time field, sent as "HH:MM:00". */
export function gentleFinishCall(raw: string): GentleServiceCall | null {
  const t = raw.trim();
  return TIME_RE.test(t) ? { domain: "input_datetime", service: "set_datetime", data: { entity_id: GENTLE_IDS.finish_time, time: t.slice(0, 5) + ":00" } } : null;
}

/** The allow-list for the Gentle block: true only for a call `gentleModeCall` / `gentleCurrentCall` / `gentleTargetCall` / `gentleFinishCall` could build. */
export function isGentleServiceCall(call: unknown): boolean {
  if (typeof call !== "object" || call === null || Array.isArray(call)) return false;
  const c = call as { domain?: unknown; service?: unknown; data?: unknown };
  if (Object.keys(call).sort().join(",") !== "data,domain,service") return false;
  if (typeof c.data !== "object" || c.data === null || Array.isArray(c.data)) return false;
  const d = c.data as { entity_id?: unknown; option?: unknown; value?: unknown; time?: unknown };
  const keys = Object.keys(c.data).sort().join(",");
  if (c.domain === "input_select" && c.service === "select_option") return keys === "entity_id,option" && d.entity_id === GENTLE_IDS.mode && (d.option === "Manual" || d.option === "Auto");
  if (c.domain === "input_number" && c.service === "set_value") {
    if (keys !== "entity_id,value") return false;
    return (d.entity_id === GENTLE_IDS.manual_current && validCurrent(d.value)) || (d.entity_id === GENTLE_IDS.target_soc && validTarget(d.value));
  }
  if (c.domain === "input_datetime" && c.service === "set_datetime") return keys === "entity_id,time" && d.entity_id === GENTLE_IDS.finish_time && typeof d.time === "string" && /^([01][0-9]|2[0-3]):[0-5][0-9]:00$/.test(d.time);
  return false;
}

// ---- the view model -----------------------------------------------------------------------------------------------------------------

type StatesIn = Record<string, { state: string } | undefined>;

export interface GentleVM {
  mode: GentleMode;
  /** False when the selector reads unavailable or unknown: the package then behaves as Manual, and the card says so. */
  modeReadable: boolean;
  /** The manual helper, or null when it cannot be read as a multiple of 5 A from 5 A to 185 A. */
  manualCurrent: number | null;
  /** The package's automatic request in Auto mode; null when it has none (waiting for measurements, or not in Auto). */
  autoCurrent: number | null;
  /** The target battery level in percent (0 = not set), or null when unreadable. */
  targetSoc: number | null;
  /** The finish time of day "HH:MM", or null when unreadable. */
  finishTime: string | null;
  /** The package's own sentence, or a fixed fallback when it cannot be read. */
  status: string;
}

export const GENTLE_STATUS_FALLBACK = "The Gentle charge status is not available.";

const text = (s: StatesIn, id: string): string | null => {
  const v = s[id]?.state;
  return typeof v === "string" && v !== "unknown" && v !== "unavailable" && v !== "" ? v : null;
};

function numberIn(s: StatesIn, id: string): number | null {
  const v = text(s, id);
  if (v === null || !/^-?[0-9]+(?:\.[0-9]+)?$/.test(v.trim())) return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
}

/** The Gentle block, or null when the package is not installed (any of the four settings entities missing): the section is then what it was. */
export function buildGentleVM(states: StatesIn): GentleVM | null {
  for (const id of [GENTLE_IDS.mode, GENTLE_IDS.manual_current, GENTLE_IDS.target_soc, GENTLE_IDS.finish_time]) if (states[id] === undefined) return null;
  const rawMode = text(states, GENTLE_IDS.mode);
  const mode: GentleMode = rawMode === "Auto" ? "Auto" : "Manual";
  const cur = numberIn(states, GENTLE_IDS.manual_current);
  const auto = numberIn(states, GENTLE_IDS.auto_request);
  const tgt = numberIn(states, GENTLE_IDS.target_soc);
  const fin = text(states, GENTLE_IDS.finish_time);
  const status = text(states, GENTLE_IDS.status);
  return {
    mode,
    modeReadable: rawMode === "Auto" || rawMode === "Manual",
    manualCurrent: cur !== null && validCurrent(cur) ? cur : null,
    autoCurrent: mode === "Auto" && auto !== null && validCurrent(auto) ? auto : null,
    targetSoc: tgt !== null && validTarget(tgt) ? tgt : null,
    finishTime: fin !== null && /^([01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?$/.test(fin) ? fin.slice(0, 5) : null,
    status: status !== null ? status : GENTLE_STATUS_FALLBACK,
  };
}

/** The values the manual current can take, lowest first (37 of them). */
export function gentleCurrentOptions(): number[] {
  const out: number[] = [];
  for (let a = GENTLE_CURRENT_MIN; a <= GENTLE_CURRENT_MAX; a += GENTLE_CURRENT_STEP) out.push(a);
  return out;
}
