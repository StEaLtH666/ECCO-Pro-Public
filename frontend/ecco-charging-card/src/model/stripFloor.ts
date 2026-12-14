// The floor of the hero state: the status strip's own derivation (UI_SPEC 3.3.3 and 3.3.4).
//
// The Gentle hero is never calmer than the strip. The model calls the strip's `deriveStatus` over the SAME entities (the ids come from
// ./ids.ts `stripEntityMap`) and takes the more severe of the two. The strip is a plain JavaScript module with no types, so this file
// is the one typed doorway to it. The Charging card's bundle carries only the strip's pure core (tools/strip-core-plugin.mjs): it never
// registers the strip's custom element.
//
// @ts-ignore: ecco-status-strip-card.js is plain JavaScript without a declaration file (lane D owns the file and may add one later)
import * as strip from "../../../ecco-status-strip-card/ecco-status-strip-card.js";
import { stripEntityMap } from "./ids.ts";
import type { GentleIds } from "./ids.ts";
import type { StatesLike } from "./inputs.ts";

export type StripLevel = "ok" | "active" | "notice" | "attention" | "critical";
export const STRIP_LEVELS: readonly StripLevel[] = ["ok", "active", "notice", "attention", "critical"];

export interface StripStatus {
  level: StripLevel;
  levelLabel: string;
  headline: string;
  detail: string;
  latched: boolean;
  /** The strip's F4 progress word (PENDING, UNCONFIRMED, VERIFIED, NONE) or null. */
  f4State: string | null;
  inhibits: string[];
  notes: string[];
}

export const severityOf = (level: StripLevel): number => STRIP_LEVELS.indexOf(level);

const NOT_READ: StripStatus = {
  level: "critical",
  levelLabel: "Stopped for safety",
  headline: "ECCO cannot read its recovery state, so it treats ECCO as stopped until it can.",
  detail: "",
  latched: true,
  f4State: null,
  inhibits: [],
  notes: [],
};

/** The strip's reading of these states. A strip core that throws or returns nonsense reads as the most severe state (fail closed). */
export function stripStatus(ids: GentleIds, states: StatesLike, nowMs: number, tz: string): StripStatus {
  try {
    const s = (strip as unknown as { deriveStatus: (cfg: unknown, get: (id: string) => unknown, now: number, opts: unknown) => Record<string, unknown> }).deriveStatus(
      { entities: stripEntityMap(ids), f4_always: false },
      (id: string) => states[id],
      nowMs,
      { timeZone: tz },
    );
    const level = s["level"] as StripLevel;
    if (!STRIP_LEVELS.includes(level)) return NOT_READ;
    const f4 = (s["f4"] ?? {}) as { state?: unknown };
    return {
      level,
      levelLabel: String(s["levelLabel"] ?? ""),
      headline: String(s["headline"] ?? ""),
      detail: String(s["detail"] ?? ""),
      latched: s["latched"] === true,
      f4State: typeof f4.state === "string" ? f4.state : null,
      inhibits: Array.isArray(s["inhibits"]) ? (s["inhibits"] as unknown[]).filter((x): x is string => typeof x === "string") : [],
      notes: Array.isArray(s["notes"]) ? (s["notes"] as unknown[]).filter((x): x is string => typeof x === "string") : [],
    };
  } catch {
    return NOT_READ;
  }
}

/** The strip's own closed word tables, for the test that keeps this card's tables in step with them. */
export const stripTables = (): { blockers: string[]; inhibits: string[]; basis: string[] } => {
  const m = strip as unknown as { BLOCKER_TEXT: Record<string, string>; INHIBIT_TEXT: Record<string, string>; BASIS_TEXT: Record<string, string> };
  return { blockers: Object.keys(m.BLOCKER_TEXT), inhibits: Object.keys(m.INHIBIT_TEXT), basis: Object.keys(m.BASIS_TEXT) };
};
