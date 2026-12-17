// data-stopped: set on the shell when ECCO has stopped, from the SAME deriveStatus the status strip uses (UI_SPEC 3.1.5, I6).
// "Stopped" is the strip's `critical` level: the recovery latch on or unreadable, or a stop that could not be confirmed. The rim
// light, the grey ring and the dead routes are information only: they never hide a control and never replace the strip.
//
// The strip card is plain JavaScript (no declaration file in its folder, which this lane does not edit), so the import is
// declared untyped here and its shape is pinned by test/stopped.test.ts.

// @ts-ignore TS7016: untyped JavaScript module (ecco-status-strip-card.js); the used exports are typed below and tested
import * as stripModule from "../../../ecco-status-strip-card/ecco-status-strip-card.js";
import type { StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";

export interface StripStatusLike {
  level: "ok" | "active" | "notice" | "attention" | "critical";
  levelLabel: string;
  headline: string;
  latched: boolean;
  f4: { visible: boolean };
}

interface StripApi {
  validateConfig(cfg: unknown): { ok: boolean; errors: string[] };
  deriveStatus(cfg: unknown, getState: (id: string) => unknown, nowMs: number, opts?: { timeZone?: string }): StripStatusLike;
}
const strip = stripModule as unknown as StripApi;

export interface StoppedResult {
  /** False when the strip entities are missing or invalid: nothing could be derived (the diagnostics line says so). */
  computed: boolean;
  stopped: boolean;
  level: StripStatusLike["level"] | null;
}

export function computeStopped(stripEntities: Record<string, string> | null, states: StatesLike, nowMs: number, timeZone: string | undefined, f4Always = false): StoppedResult {
  if (!stripEntities) return { computed: false, stopped: false, level: null };
  const cfg = { entities: stripEntities, f4_always: f4Always };
  if (!strip.validateConfig(cfg).ok) return { computed: false, stopped: false, level: null };
  const s = strip.deriveStatus(cfg, (id) => states[id], nowMs, { timeZone });
  return { computed: true, stopped: s.level === "critical", level: s.level };
}
