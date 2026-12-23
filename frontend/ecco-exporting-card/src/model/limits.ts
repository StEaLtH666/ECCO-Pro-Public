// The Dump to Grid limits as the Exporting card reads them (pure): what the dongle permits, what Home Assistant already works out from it, and what is held back.
//
// EVERY name here is one that already exists. The four sensors are the ones `home-assistant/packages/ecco_dump_limits.yaml` and `ecco_schedule_gate.yaml` create (a test reads both
// files and checks each id and each attribute below against them, so a rename there cannot slip past this card):
//
//   sensor.ecco_dump_limits_state          VALID, NOT CONFIGURED, INVALID, AWAITING CONFIRMATION, UNKNOWN or UNAVAILABLE; attributes max_grid_export_w (the permitted export, 0 = not
//                                          set) and power_ceiling_w (the highest battery power the dongle will command)
//   sensor.ecco_dump_ceiling_assessment    ABOVE PROVEN LEVEL, AT PROVEN LEVEL, BELOW PROVEN LEVEL or UNAVAILABLE; attributes proven_w (the owner's record of the highest supervised
//                                          test) and power_ceiling_w
//   sensor.ecco_schedule_dump_power_cap    the most a scheduled export may ask for, in watts (-1 when it cannot be read); the card applies it to Start now as well, and calls it the export power cap
//   sensor.ecco_schedule_gate_dump         CLEAR or the first reason Home Assistant would switch an armed schedule off
//
// THIS IS A CHECK ON THE CARD, NEVER THE LIMIT. The dongle enforces the limits and Home Assistant's schedule gate switches an armed schedule off; this card only reads what they say and holds
// its own Start and Arm schedule back. It can therefore only ever be stricter than before: a source the card was not given is not judged (an old configuration reads exactly as it did),
// but a source it WAS given that cannot be read, is not set, or says the limits are not in order always holds the start. Ready is never said for those.
//
// The ceiling setting itself is NOT a hold (review SC-1): the dongle and the Home Assistant gate judge the asked power, and a ceiling above the proven level is only noted beside its row.
// The power asked for is held against the permitted export (and the margin the dongle keeps below it), the proven level, the schedule cap and the ceiling, so a supervised test of a higher
// ceiling can still run at the proven power and no run above the proven level can be started from here.
import { readEntity, readNumber } from "../../../ecco-design/src/read.ts";
import { fill, kwText } from "../../../ecco-session-kit/src/format.ts";
import type { StatesLike } from "../../../ecco-session-kit/src/types.ts";
import type { ExportingSources } from "../config.ts";
import { LIMITS, LIMIT_HOLD } from "../copy.ts";

/** The existing sensors, under the card's source names: the dashboard generator wires exactly these. */
export const LIMIT_SOURCE_IDS = {
  limits_state: "sensor.ecco_dump_limits_state",
  ceiling_assessment: "sensor.ecco_dump_ceiling_assessment",
  schedule_power_cap: "sensor.ecco_schedule_dump_power_cap",
  schedule_gate: "sensor.ecco_schedule_gate_dump",
} as const;

/** The attributes the card reads (each is named in the YAML of the sensor that carries it). */
export const LIMIT_ATTRS = {
  permitted: "max_grid_export_w",
  ceiling: "power_ceiling_w",
  proven: "proven_w",
} as const;

/** The state words of the sensors above, as the YAML writes them. */
export const LIMITS_STATE_WORDS = ["VALID", "NOT CONFIGURED", "INVALID", "AWAITING CONFIRMATION", "UNKNOWN", "UNAVAILABLE"] as const;
export const ASSESSMENT_WORDS = ["ABOVE PROVEN LEVEL", "AT PROVEN LEVEL", "BELOW PROVEN LEVEL", "UNAVAILABLE"] as const;
export const GATE_WORDS = ["CLEAR", "RECOVERY_LATCH", "OTHER_LEASE", "POWER_CAP_UNREADABLE", "POWER_UNREADABLE", "POWER_ABOVE_CAP"] as const;

export type LimitsWord = "valid" | "not_set" | "invalid" | "awaiting" | "unknown" | "unreadable";
export type AssessmentWord = "above" | "at" | "below" | "unreadable";
export type GateWord = "clear" | "recovery_latch" | "other_lease" | "cap_unreadable" | "power_unreadable" | "above_cap" | "unreadable";

export interface LimitsReading {
  /** The limits state source was given to the card. Without it nothing here is judged or shown. */
  configured: boolean;
  /** What the limits state says (null: not configured). */
  word: LimitsWord | null;
  /** The permitted grid export in watts: 0 is "not set", null cannot be read. */
  permittedW: number | null;
  /** The dongle's power ceiling in watts, null when it cannot be read or is not positive. */
  ceilingW: number | null;
  /** The ceiling against the owner's proven level (null: that source was not given). */
  assessment: AssessmentWord | null;
  /** The owner's record of the highest supervised level in watts, null when it cannot be read or is not positive. */
  provenW: number | null;
  capConfigured: boolean;
  /** The most a scheduled export may ask for, in watts; null when it cannot be read (the sensor says -1) or is not positive. */
  capW: number | null;
  /** What the schedule gate says (null: that source was not given). */
  gate: GateWord | null;
}

/** A plain decimal from an attribute (a number, or the text a template wrote), or null. */
export function attrNumber(v: unknown): number | null {
  if (typeof v === "number") return Number.isFinite(v) ? v : null;
  if (typeof v !== "string") return null;
  const t = v.trim();
  if (!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(t)) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
}

const positive = (n: number | null): number | null => (n !== null && n > 0 ? n : null);

/**
 * The room the dongle keeps below the permitted export (review SC-2): it refuses a start whose export power is above `permitted - max(100 W, 3 percent of permitted)`
 * (firmware/ecco_clock_dongle_stage3_4_free_power.yaml: ecco_dump_export_margin_min_w and the 0.03 factor; a test reads both so they cannot drift).
 */
export const EXPORT_MARGIN_MIN_W = 100;
export const EXPORT_MARGIN_FRACTION = 0.03;

/** The most export power the dongle accepts under this permitted export, in watts (not rounded: the text rounds it DOWN). */
export function exportRoomW(permittedW: number): number {
  return permittedW - Math.max(EXPORT_MARGIN_MIN_W, EXPORT_MARGIN_FRACTION * permittedW);
}

/**
 * A limit in plain kilowatts without ever showing a figure larger than it is (review SC-4): whole hundreds as before ("3.0 kW"), other values to the 10 W the limits are set in ("3.68 kW"),
 * and a derived "at most" figure rounded DOWN to 10 W ("3.56 kW"). Below 1 kW whole watts.
 */
export function limitKwText(w: number | null, roundDown = false): string {
  if (w === null || !Number.isFinite(w)) return kwText(null);
  const v = roundDown ? Math.floor(w / 10) * 10 : Math.round(w);
  if (v < 1000 || v % 100 === 0) return kwText(v);
  return `${Number((v / 1000).toFixed(3))} kW`;
}

function limitsWord(text: string | null): LimitsWord {
  switch ((text ?? "").trim().toUpperCase()) {
    case "VALID":
      return "valid";
    case "NOT CONFIGURED":
      return "not_set";
    case "INVALID":
      return "invalid";
    case "AWAITING CONFIRMATION":
      return "awaiting";
    case "UNKNOWN":
      return "unknown";
    default:
      return "unreadable"; // UNAVAILABLE, missing, blank or a word this card does not know: never judged as fine
  }
}

function assessmentWord(text: string | null): AssessmentWord {
  switch ((text ?? "").trim().toUpperCase()) {
    case "ABOVE PROVEN LEVEL":
      return "above";
    case "AT PROVEN LEVEL":
      return "at";
    case "BELOW PROVEN LEVEL":
      return "below";
    default:
      return "unreadable";
  }
}

function gateWord(text: string | null): GateWord {
  switch ((text ?? "").trim().toUpperCase()) {
    case "CLEAR":
      return "clear";
    case "RECOVERY_LATCH":
      return "recovery_latch";
    case "OTHER_LEASE":
      return "other_lease";
    case "POWER_CAP_UNREADABLE":
      return "cap_unreadable";
    case "POWER_UNREADABLE":
      return "power_unreadable";
    case "POWER_ABOVE_CAP":
      return "above_cap";
    default:
      return "unreadable";
  }
}

/** Read the limits from the states, for the sources the card was given. Pure: a source that is not configured reads as `null`/`false`, one that is configured but unreadable reads as unreadable. */
export function readLimits(states: StatesLike, sources: ExportingSources | undefined): LimitsReading {
  const s = sources ?? {};
  const state = readEntity(states, s.limits_state);
  const assessment = readEntity(states, s.ceiling_assessment);
  const gate = readEntity(states, s.schedule_gate);
  const attrOf = (r: { attrs: Record<string, unknown> }, k: string): number | null => attrNumber(r.attrs[k]);
  return {
    configured: !!s.limits_state,
    word: s.limits_state ? limitsWord(state.state) : null,
    permittedW: s.limits_state && state.status === "ok" ? attrOf(state, LIMIT_ATTRS.permitted) : null,
    // the ceiling comes from the limits state; where only the assessment was given, from the assessment's own copy of it
    ceilingW: s.limits_state ? (state.status === "ok" ? positive(attrOf(state, LIMIT_ATTRS.ceiling)) : null) : s.ceiling_assessment && assessment.status === "ok" ? positive(attrOf(assessment, LIMIT_ATTRS.ceiling)) : null,
    assessment: s.ceiling_assessment ? assessmentWord(assessment.state) : null,
    provenW: s.ceiling_assessment && assessment.status === "ok" ? positive(attrOf(assessment, LIMIT_ATTRS.proven)) : null,
    capConfigured: !!s.schedule_power_cap,
    capW: s.schedule_power_cap ? positive(readNumber(states, s.schedule_power_cap)) : null,
    gate: s.schedule_gate ? gateWord(gate.state) : null,
  };
}

/** True when the card was given any limits source at all. */
export const limitsGiven = (sources: ExportingSources | undefined): boolean => !!(sources?.limits_state || sources?.ceiling_assessment || sources?.schedule_power_cap || sources?.schedule_gate);

/**
 * The power the owner is asking for, for the check: the number the slider shows (a value sent and not yet echoed) or the one the helper holds, whichever is HIGHER, so that neither can
 * slip past a limit. null when the helper itself cannot be read (nothing can be judged, so nothing starts).
 */
export function askedPowerW(staged: number | undefined, entityW: number | null): number | null {
  if (entityW === null || !Number.isFinite(entityW)) return null;
  return typeof staged === "number" && Number.isFinite(staged) ? Math.max(staged, entityW) : entityW;
}

export type PowerKind = "start" | "schedule";

/**
 * The reason a start (or an Arm schedule) is held back by the limits, in plain words with no full stop, or null for none. Order: the limits themselves (cannot be read, not set, invalid), then the
 * figures that must be readable, then the asked power against each limit that applies, then (a schedule only) the schedule gate's own answer. A source the card was not given is not judged.
 */
export function limitsHold(r: LimitsReading, askedW: number | null, kind: PowerKind): string | null {
  if (!r.configured && r.assessment === null && !r.capConfigured && r.gate === null) return null;
  if (r.configured) {
    switch (r.word) {
      case "unreadable":
        return LIMIT_HOLD.unreadable;
      case "not_set":
        return LIMIT_HOLD.notSet;
      case "invalid":
        return LIMIT_HOLD.invalid;
      case "awaiting":
        return LIMIT_HOLD.awaiting;
      case "unknown":
        return LIMIT_HOLD.cannotCheck;
      default:
        break;
    }
    if (r.permittedW === null) return LIMIT_HOLD.permittedUnreadable;
    if (r.permittedW <= 0) return LIMIT_HOLD.notSet;
    if (r.ceilingW === null) return LIMIT_HOLD.ceilingUnreadable;
  }
  if (r.assessment !== null) {
    // the ceiling being above the proven level is noted beside its row and is not a hold (SC-1): the asked power is held against the proven level below
    if (r.assessment === "unreadable" || r.provenW === null) return LIMIT_HOLD.provenUnreadable;
  }
  if (r.capConfigured && r.capW === null) return LIMIT_HOLD.capUnreadable;
  // the asked power is judged only against a power limit the card was given (the schedule gate alone says nothing about a manual start)
  if (r.configured || r.assessment !== null || r.capConfigured) {
    if (askedW === null) return kind === "start" ? LIMIT_HOLD.startPowerUnreadable : LIMIT_HOLD.schedulePowerUnreadable;
    const aboveText = (what: string, limitW: number): string => fill(kind === "start" ? LIMIT_HOLD.startAbove : LIMIT_HOLD.scheduleAbove, { what, kw: limitKwText(limitW) });
    if (r.permittedW !== null) {
      if (askedW > r.permittedW) return aboveText(LIMIT_HOLD.what.permitted, r.permittedW);
      // SC-2: the dongle also refuses an export too close to the permitted export (the larger of 100 W and 3 percent below it)
      const room = exportRoomW(r.permittedW);
      if (askedW > room) return fill(kind === "start" ? LIMIT_HOLD.startTooClose : LIMIT_HOLD.scheduleTooClose, { kw: limitKwText(room, true) });
    }
    const above: [number | null, string][] = [
      [r.provenW, LIMIT_HOLD.what.proven],
      [r.capW, LIMIT_HOLD.what.cap],
      [r.ceilingW, LIMIT_HOLD.what.ceiling],
    ];
    for (const [limit, what] of above) {
      if (limit !== null && askedW > limit) return aboveText(what, limit);
    }
  }
  if (kind === "schedule" && r.gate !== null) {
    switch (r.gate) {
      case "unreadable":
        return LIMIT_HOLD.gateUnreadable;
      case "recovery_latch":
        return LIMIT_HOLD.gateLatch;
      case "cap_unreadable":
        return LIMIT_HOLD.capUnreadable;
      case "power_unreadable":
        return LIMIT_HOLD.schedulePowerUnreadable;
      case "above_cap":
        return LIMIT_HOLD.gateAboveCap;
      default:
        break; // clear, and a lease that only matters near the start time (the gate's own enforcement counts it then)
    }
  }
  return null;
}

// ---- what the card shows -------------------------------------------------------------------------------------------------------------------------

export interface LimitRow {
  key: "permitted" | "ceiling" | "proven" | "cap";
  label: string;
  /** "3.0 kW", "Not set" or "--". */
  text: string;
  kind: "Reported" | "Setting";
  state: "known" | "unknown";
  /** A short clause after the kind, or null. */
  note: string | null;
}

export interface LimitsView {
  rows: LimitRow[];
  /** The one line that says whose limits these are. */
  note: string;
}

const known = (w: number | null): LimitRow["state"] => (w === null ? "unknown" : "known");

/** The rows of the limits block, for the sources the card was given; null when it was given none (then nothing is drawn). */
export function limitsView(r: LimitsReading): LimitsView | null {
  const rows: LimitRow[] = [];
  if (r.configured) {
    const notSet = r.permittedW !== null && r.permittedW <= 0;
    rows.push({
      key: "permitted",
      label: LIMITS.permitted,
      text: notSet ? LIMITS.notSet : r.permittedW === null ? "--" : limitKwText(r.permittedW),
      kind: "Reported",
      state: notSet ? "unknown" : known(r.permittedW),
      note: notSet ? LIMITS.notePermittedNotSet : r.permittedW === null ? LIMITS.noteUnreadable : null,
    });
    rows.push({
      key: "ceiling",
      label: LIMITS.ceiling,
      text: r.ceilingW === null ? "--" : limitKwText(r.ceilingW),
      kind: "Reported",
      state: known(r.ceilingW),
      note: r.ceilingW === null ? LIMITS.noteUnreadable : r.assessment === "above" ? LIMITS.noteCeilingAbove : null,
    });
  }
  if (r.assessment !== null) {
    rows.push({ key: "proven", label: LIMITS.proven, text: r.provenW === null ? "--" : limitKwText(r.provenW), kind: "Setting", state: known(r.provenW), note: r.provenW === null ? LIMITS.noteUnreadable : LIMITS.noteProven });
  }
  if (r.capConfigured) {
    rows.push({ key: "cap", label: LIMITS.cap, text: r.capW === null ? "--" : limitKwText(r.capW), kind: "Reported", state: known(r.capW), note: r.capW === null ? LIMITS.noteUnreadable : LIMITS.noteCap });
  }
  return rows.length === 0 ? null : { rows, note: LIMITS.noteDongle };
}
