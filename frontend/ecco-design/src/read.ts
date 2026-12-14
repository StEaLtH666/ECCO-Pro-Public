// Strict entity readers (pure). Same strictness as stateText and stateNumber of ecco-energy-actions-card/src/plan/adapter.ts
// (a parity test replays both over one fixture matrix) plus the one thing a card must not lose: WHY a value is unreadable.
//
// A reading is never invented: unavailable, unknown, blank, missing and non-numeric are all "no value", and the difference between
// them is kept, because a button that was never pressed reads `unknown` and is NOT unavailable (review finding UI-01), while a
// missing or unavailable safety input must fail closed.
import type { States } from "./types.ts";

export type ReadStatus = "ok" | "unconfigured" | "missing" | "unavailable" | "unknown" | "empty";

export interface Reading {
  id: string | null;
  status: ReadStatus;
  /** The raw state text when status is "ok", otherwise null. */
  state: string | null;
  attrs: Record<string, unknown>;
}

const DECIMAL_RE = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;

/** Read one configured entity. `id` empty or undefined means the card was not given this entity: "unconfigured". */
export function readEntity(states: States, id: string | null | undefined): Reading {
  if (!id) return { id: null, status: "unconfigured", state: null, attrs: {} };
  const o = states[id];
  const s = o?.state;
  const attrs = o && o.attributes && typeof o.attributes === "object" ? o.attributes : {};
  if (typeof s !== "string") return { id, status: "missing", state: null, attrs };
  if (s === "") return { id, status: "empty", state: null, attrs };
  if (s === "unavailable") return { id, status: "unavailable", state: null, attrs };
  if (s === "unknown") return { id, status: "unknown", state: null, attrs };
  return { id, status: "ok", state: s, attrs };
}

/** True when the reading carries a value. */
export const isReadable = (r: Reading): boolean => r.status === "ok";

/** The state text, or null when there is no value (same result as `stateText` of the plan adapter). */
export function readText(states: States, id: string | null | undefined): string | null {
  const r = readEntity(states, id);
  return r.status === "ok" ? r.state : null;
}

/** A strict plain decimal, or null (same result as `stateNumber` of the plan adapter: "1e3" counts, "12 W" and "0x10" do not). */
export function readNumber(states: States, id: string | null | undefined): number | null {
  const t = readText(states, id)?.trim();
  if (t === undefined || !DECIMAL_RE.test(t)) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
}

/** "on" is true, "off" is false, anything else (unreadable, or a word that is neither) is null: unknown is never off. */
export function readOn(states: States, id: string | null | undefined): boolean | null {
  const t = readText(states, id);
  if (t === "on") return true;
  if (t === "off") return false;
  return null;
}

/** Comma or semicolon separated tokens (the readiness blockers, the start inhibits). The word NONE is not a token. null when unreadable. */
export function readTokens(states: States, id: string | null | undefined): string[] | null {
  const t = readText(states, id);
  if (t === null) return null;
  return t
    .split(/[,;]/)
    .map((x) => x.trim())
    .filter((x) => x !== "" && x.toUpperCase() !== "NONE");
}
