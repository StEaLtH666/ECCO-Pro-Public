// The four navigation tiles at the foot of Home (Charge and export, Intelligence, Power flow, System health): a real link, an icon
// badge, a title and ONE live line (UI_SPEC 5.1.2). The lines are built from the strip entities the shell already reads plus a few
// optional ids; a line that cannot be worked out says so ("Open Charge and export.") and never claims "nothing running".

import { stateText, type StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import { DEFAULT_NAV_PATHS, type NavConfig } from "../config.ts";
import { COPY, fill } from "../copy.ts";
import { hhmm, localParts, parseStamp } from "./format.ts";

export type NavKey = "masters" | "strategy" | "history" | "health";
export type NavAccent = "free" | "gentle" | "dump" | "import" | "ok" | "warn" | "neutral";

export interface NavTile {
  key: NavKey;
  title: string;
  line: string;
  accent: NavAccent;
  icon: "swap" | "sparkle" | "chart" | "heart";
  href: string;
}

export interface HealthWord {
  word: "healthy" | "attention" | "partial";
  count?: number;
  first?: string;
}

/** The hook for lane D's pure healthWord(states) (ecco-design/src/health.ts); until it exists a text sensor named in `nav.health` is read. */
export type HealthWordFn = (states: StatesLike) => HealthWord | null;

const clean = (s: string, max = 60): string => s.replace(/[^\x20-\x7e]/g, " ").replace(/\s+/g, " ").trim().slice(0, max);

export function readHealth(states: StatesLike, c: NavConfig): HealthWord | null {
  const word = stateText(states, c.health);
  if (word !== "healthy" && word !== "attention" && word !== "partial") return null;
  const a = (c.health ? states[c.health]?.attributes : undefined) ?? {};
  const count = typeof a.count === "number" && Number.isFinite(a.count) && a.count > 0 ? Math.round(a.count) : undefined;
  const first = typeof a.first === "string" && a.first.trim() ? clean(a.first) : undefined;
  return { word, count, first };
}

function mastersLine(states: StatesLike, strip: Record<string, string> | null, c: NavConfig, nowMs: number, tz: string | undefined): { line: string; accent: NavAccent } {
  const N = COPY.nav;
  const flag = (key: string): "on" | "off" | null => {
    const v = strip ? stateText(states, strip[key]) : null;
    return v === "on" ? "on" : v === "off" ? "off" : null;
  };
  const gentle = flag("gentle_active");
  const free = flag("free_power_active");
  const dump = flag("dump_active");
  if (gentle === "on") return { line: N.mastersGentle, accent: "gentle" };
  if (free === "on") {
    const end = parseStamp(stateText(states, c.free_power_ends_at), tz);
    const min = end === null ? null : Math.max(0, Math.round((end - nowMs) / 60000));
    return { line: min === null ? N.mastersFreePowerNoTime : fill(N.mastersFreePower, { min }), accent: "free" };
  }
  if (dump === "on") return { line: N.mastersDumpRunning, accent: "dump" };
  const hold = strip ? stateText(states, strip.plan_export_hold) : null;
  if (hold !== null && hold !== "clear") {
    const by = strip ? states[strip.plan_export_hold!]?.attributes?.held_by : undefined;
    const tokens = Array.isArray(by) ? by.map(String) : typeof by === "string" ? by.split(/[,;]/).map((t) => t.trim()) : [];
    const names = tokens.map((t) => COPY.heldNames[t.toUpperCase()]).filter((x): x is string => !!x);
    return { line: fill(N.mastersHeld, { reason: names.length ? names.join(", ") : COPY.heldGeneric }), accent: "warn" };
  }
  if (stateText(states, c.dump_armed) === "on") {
    const start = parseStamp(stateText(states, c.dump_start), tz);
    return { line: start === null ? N.mastersDumpArmedNoTime : fill(N.mastersDumpArmed, { time: hhmm(localParts(start, tz)) }), accent: "dump" };
  }
  if (gentle === "off" && free === "off" && dump === "off") return { line: N.mastersIdle, accent: "free" };
  return { line: N.mastersUnknown, accent: "neutral" };
}

function strategyLine(states: StatesLike, strip: Record<string, string> | null): { line: string; accent: NavAccent } {
  const N = COPY.nav;
  const status = strip ? stateText(states, strip.intent_status) : null;
  if (status === null) return { line: N.strategyUnknown, accent: "neutral" };
  const s = status.toUpperCase();
  if (s === "VALID") {
    const t = strip ? Number(stateText(states, strip.intent_target)) : NaN;
    if (Number.isFinite(t) && t >= 0 && t <= 100) return { line: fill(N.strategyAdvice, { pct: Math.round(t) }), accent: "gentle" };
    return { line: N.strategyNone, accent: "gentle" };
  }
  if (s === "STALE" || s === "EXPIRED") return { line: N.strategyStale, accent: "warn" };
  return { line: N.strategyNone, accent: "neutral" };
}

function healthLine(h: HealthWord | null): { line: string; accent: NavAccent } {
  const N = COPY.nav;
  if (h === null) return { line: N.healthUnknown, accent: "neutral" };
  if (h.word === "healthy") return { line: N.healthOk, accent: "ok" };
  if (h.word === "partial") return { line: N.healthPartial, accent: "warn" };
  return { line: h.first ? fill(N.healthAttention, { count: h.count ?? 1, first: h.first }) : fill(N.healthAttentionNoName, { count: h.count ?? 1 }), accent: "warn" };
}

export function buildNav(states: StatesLike, strip: Record<string, string> | null, c: NavConfig, nowMs: number, tz: string | undefined, healthFn?: HealthWordFn): NavTile[] {
  const paths = { ...DEFAULT_NAV_PATHS, ...(c.paths ?? {}) };
  const m = mastersLine(states, strip, c, nowMs, tz);
  const s = strategyLine(states, strip);
  const h = healthLine(healthFn ? healthFn(states) : readHealth(states, c));
  return [
    { key: "masters", title: COPY.nav.masters.title, line: m.line, accent: m.accent, icon: "swap", href: paths.masters },
    { key: "strategy", title: COPY.nav.strategy.title, line: s.line, accent: s.accent, icon: "sparkle", href: paths.strategy },
    { key: "history", title: COPY.nav.history.title, line: COPY.nav.history.line, accent: "import", icon: "chart", href: paths.history },
    { key: "health", title: COPY.nav.health.title, line: h.line, accent: h.accent, icon: "heart", href: paths.health },
  ];
}
