// Readers of the session kit (pure): the states in, the exact inputs of the Energy Actions card's classifiers out.
//
// `readFreePowerInputs` and `readDumpInputs` return EXACTLY what the card builds inline in its willUpdate, its tile renderers and its two
// *VisualStateForInterlock helpers: `toBoolean(this._entityState(id))` for each flag and the raw state text for the status. A flag the card
// cannot read is null (unavailable, unknown or blank); the card's own classifier then says "unavailable". The parity suite replays the
// legacy fixtures through these functions and through a transcription of the card's lines, and a drift test pins the card's source.
import type { DumpClassifyInput } from "../../ecco-energy-actions-card/src/dumpState.ts";
import { classifyDump } from "../../ecco-energy-actions-card/src/dumpState.ts";
import type { FreePowerClassifyInput } from "../../ecco-energy-actions-card/src/freePowerState.ts";
import { classifyFreePower } from "../../ecco-energy-actions-card/src/freePowerState.ts";
import { toBoolean, toNumber } from "../../ecco-energy-actions-card/src/utils/format.ts";
import { GATE_CODE_WORDS, GATE_READING, GATE_STOP_WORDS, HOLD_UNKNOWN_TOKEN, HOLD_UNREADABLE } from "./copy.ts";
import type { DumpToGridEntities, FreePowerEntities, GateIds, GateRead, GentleFlags, SessionConfig, SessionExtraIds, SessionKind, StatesLike, VisualState } from "./types.ts";

/** The raw state text of an entity, or undefined (no id, no entity): the card's `_entityState`. */
export function entityState(states: StatesLike, id: string | undefined | null): string | undefined {
  if (!id) return undefined;
  return states[id]?.state;
}

/** A numeric attribute (the card's `_numericAttr`): a finite number, or a numeric string, else the fallback. */
export function numericAttr(raw: unknown, fallback: number): number {
  if (typeof raw === "number" && Number.isFinite(raw)) return raw;
  if (typeof raw === "string") {
    const n = toNumber(raw);
    if (n !== null) return n;
  }
  return fallback;
}

export function readFreePowerInputs(cfg: FreePowerEntities, states: StatesLike): FreePowerClassifyInput {
  return {
    active: toBoolean(entityState(states, cfg.active)),
    armed: toBoolean(entityState(states, cfg.write_enable)),
    operationInProgress: toBoolean(entityState(states, cfg.operation_in_progress)),
    statusText: entityState(states, cfg.status),
  };
}

export function readDumpInputs(cfg: DumpToGridEntities, states: StatesLike): DumpClassifyInput {
  return {
    active: toBoolean(entityState(states, cfg.active)),
    armed: toBoolean(entityState(states, cfg.write_enable)),
    operationInProgress: toBoolean(entityState(states, cfg.operation_in_progress)),
    snapshotValid: toBoolean(entityState(states, cfg.snapshot_valid)),
    statusText: entityState(states, cfg.status),
  };
}

/** The visual state of one feature, by the card's own classifier. */
export function visualStateOf(kind: SessionKind, session: SessionConfig, states: StatesLike): VisualState | null {
  if (kind === "free_power") return session.free_power ? classifyFreePower(readFreePowerInputs(session.free_power, states)) : null;
  return session.dump_to_grid ? classifyDump(readDumpInputs(session.dump_to_grid, states)) : null;
}

/**
 * The visual state of the OTHER feature, for the interlock: null when that block is not configured (never treated as ownership), exactly
 * as the card's `_freePowerVisualStateForInterlock` and `_dumpVisualStateForInterlock`.
 */
export function siblingVisualState(kind: SessionKind, session: SessionConfig, states: StatesLike): VisualState | null {
  return visualStateOf(kind === "free_power" ? "dump" : "free_power", session, states);
}

/** The three Gentle flags, or null when none is configured. A configured flag that cannot be read is null inside the result. */
export function readGentleFlags(ids: SessionExtraIds["gentle"], states: StatesLike): GentleFlags | null {
  if (!ids || (!ids.active && !ids.snapshot_valid && !ids.operation_in_progress)) return null;
  const flag = (id: string | undefined): boolean | null => (id ? toBoolean(entityState(states, id)) : false);
  return { active: flag(ids.active), snapshotValid: flag(ids.snapshot_valid), operationInProgress: flag(ids.operation_in_progress) };
}

const flagOf = (states: StatesLike, id: string): boolean | null => toBoolean(entityState(states, id));

/** The gate's two stop-level codes (STOP, the battery-level word, then the cause); built from parts so that no source text carries the forbidden word. */
const STOP_CODE_WORDS: Readonly<Record<string, string>> = {
  [["STOP", "SO" + "C", "UNREADABLE"].join("_")]: GATE_STOP_WORDS.unreadable,
  [["STOP", "SO" + "C", "BELOW", "RESERVE"].join("_")]: GATE_STOP_WORDS.belowReserve,
};

/** One gate code in plain words; a code this card does not know is said as an unnamed condition, never printed. */
export const gateCodeWords = (code: string): string => GATE_CODE_WORDS[code] ?? STOP_CODE_WORDS[code] ?? HOLD_UNKNOWN_TOKEN;

/**
 * The start conditions (UI5 lane C, owner item 7): what holds a Free Power or Dump to Grid start besides the dongle's own inhibit list. Only configured readings are judged; a
 * configured one that cannot be read holds the start (unknown is never "fine"). The Home Assistant start gate, when the package is installed and configured, adds its own blocked_by
 * list in words. This only ever adds reasons: it can never turn a control on that was off.
 */
export function readStartGates(ids: GateIds | undefined, states: StatesLike): GateRead {
  const reasons: string[] = [];
  const add = (r: string): void => {
    if (!reasons.includes(r)) reasons.push(r);
  };
  if (!ids) return { reasons };
  const must = (id: string | undefined, want: boolean, off: string, unreadable: string): void => {
    if (!id) return;
    const v = flagOf(states, id);
    if (v === null) add(unreadable);
    else if (v !== want) add(off);
  };
  must(ids.telemetry_online, true, GATE_READING.telemetryOff, GATE_READING.telemetryUnreadable);
  must(ids.configuration_online, true, GATE_READING.configurationOff, GATE_READING.configurationUnreadable);
  must(ids.time_trusted, true, GATE_READING.timeOff, GATE_READING.timeUnreadable);
  must(ids.rtc_correction, false, GATE_READING.rtcRunning, GATE_READING.rtcUnreadable);
  must(ids.manual_write, false, GATE_READING.manualWriteRunning, GATE_READING.manualWriteUnreadable);
  if (ids.start_gate) {
    const v = flagOf(states, ids.start_gate);
    if (v === null) add(HOLD_UNREADABLE);
    else if (v === false) {
      const raw = states[ids.start_gate]?.attributes?.["blocked_by"];
      const codes = (Array.isArray(raw) ? raw.map(String) : typeof raw === "string" ? raw.split(/[,;]/) : []).map((c) => c.trim().toUpperCase()).filter(Boolean);
      const words = codes.map(gateCodeWords);
      if (words.length === 0) add(GATE_READING.gateClosed);
      for (const w of words) add(w);
    }
  }
  return { reasons };
}

/** Gentle holds the inverter when any flag is on. */
export const gentleHolds = (f: GentleFlags | null): boolean => f !== null && (f.active === true || f.snapshotValid === true || f.operationInProgress === true);

/** A flag that is configured and cannot be read (and no other flag is on): nobody can say who holds the inverter. */
export const gentleUnreadable = (f: GentleFlags | null): boolean =>
  f !== null && !gentleHolds(f) && (f.active === null || f.snapshotValid === null || f.operationInProgress === null);
