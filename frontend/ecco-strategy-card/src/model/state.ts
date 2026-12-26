// The seven states of a strategy dock (UI_SPEC 3.6.2): idle, planned, running (Today only), paused, stale, blocked or failed, not enough data.
// Pure: it turns the Intelligence read, what is running and what is planned into one state, one headline and the detail lines. Never an
// invented number, and never advice described as something ECCO has done.
import { readNumber, readText } from "../../../ecco-design/src/read.ts";
import type { States } from "../../../ecco-design/src/types.ts";
import { COPY, fill } from "../copy.ts";
import type { StrategyConfig } from "../config.ts";
import { adviceNumber } from "./intel.ts";
import type { IntelRead } from "./intel.ts";
import { conditionWords } from "./reasonWords.ts";
import type { RunningRead, SessionKind, WindowsRead } from "./schedule.ts";

export type DayStateKey = "idle" | "planned" | "running" | "paused" | "stale" | "blocked" | "nodata";
export const DAY_STATES: readonly DayStateKey[] = ["idle", "planned", "running", "paused", "stale", "blocked", "nodata"];

/** What ECCO Intelligence's advice is doing, before it is applied to a day. */
export type AdviceState =
  | { state: "paused" }
  | { state: "stale"; why: "stale" | "expired" | "clock_ahead" | "watchdog_off"; lastMs: number | null }
  | { state: "blocked"; variant: "blocked" | "failed" | "not_publishing" | "not_recognised"; condition: string | null }
  | { state: "nodata"; variant: "nodata" | "starting" | "updating" }
  | { state: "idle" }
  | { state: "planned"; targetPct: number };

function firstCondition(...lists: ReadonlyArray<ReadonlyArray<{ code: string }>>): string | null {
  for (const l of lists) if (l.length > 0 && l[0]) return conditionWords(l[0].code).text;
  return null;
}

/** Classify the advice. Fails closed: anything not clearly current advice is a state that shows no figure. */
export function adviceState(intel: IntelRead): AdviceState {
  if (intel.pause === "on") return { state: "paused" };
  if (intel.kind === "not_publishing") return { state: "blocked", variant: "not_publishing", condition: null };
  if (intel.kind === "not_recognised") return { state: "blocked", variant: "not_recognised", condition: null };
  if (intel.kind === "null") {
    switch (intel.status) {
      case "PAUSED":
        return { state: "paused" };
      case "STALE":
        return { state: "stale", why: "stale", lastMs: intel.lastGoodMs };
      case "SELF_TEST_FAILED":
        return { state: "blocked", variant: "failed", condition: null };
      default:
        return { state: "nodata", variant: "starting" };
    }
  }
  if (intel.withheld === "expired") return { state: "stale", why: "expired", lastMs: intel.generatedMs };
  if (intel.withheld === "clock_ahead") return { state: "stale", why: "clock_ahead", lastMs: intel.generatedMs };
  if (intel.withheld === "watchdog_off") return { state: "stale", why: "watchdog_off", lastMs: intel.generatedMs };
  const ct = intel.items.charge_target;
  switch (intel.status) {
    case "BLOCKED":
      return { state: "blocked", variant: "blocked", condition: firstCondition(intel.blockers, ct.blockers) };
    case "INSUFFICIENT_DATA":
      return { state: "nodata", variant: "nodata" };
    case "NO_ADVICE":
      return { state: "idle" };
    case "OK":
      if (ct.value !== null) return { state: "planned", targetPct: ct.value };
      if (ct.status === "NO_ADVICE") return { state: "idle" };
      if (ct.status === "BLOCKED") return { state: "blocked", variant: "blocked", condition: firstCondition(ct.blockers, intel.blockers) };
      if (ct.status === "INSUFFICIENT_DATA") return { state: "nodata", variant: "nodata" };
      return { state: "nodata", variant: "updating" };
    default:
      return { state: "nodata", variant: "nodata" };
  }
}

/** The headline and the detail lines of an advice problem (paused, stale, blocked, no data) or of an idle day. */
export function adviceLines(a: AdviceState, fmtClock: (ms: number) => string, dayWord: string): { headline: string; detail: string[] } | null {
  switch (a.state) {
    case "paused":
      return { headline: COPY.state.paused.headline, detail: [COPY.state.paused.detail] };
    case "stale": {
      const t = a.lastMs !== null ? fmtClock(a.lastMs) : null;
      const detail: string[] = [COPY.state.stale.detail];
      if (a.why === "clock_ahead") detail.unshift(COPY.state.stale.clockAhead);
      if (a.why === "watchdog_off") detail.unshift(COPY.state.stale.watchdog);
      return { headline: t ? fill(COPY.state.stale.headline, { time: t }) : COPY.state.stale.headlineNoTime, detail };
    }
    case "blocked": {
      const headline =
        a.variant === "failed" ? COPY.state.blocked.failed
        : a.variant === "not_publishing" ? COPY.state.blocked.notPublishing
        : a.variant === "not_recognised" ? COPY.state.blocked.notRecognised
        : a.condition ? fill(COPY.state.blocked.headline, { condition: a.condition }) : COPY.state.blocked.headlineNoCondition;
      return { headline, detail: [COPY.state.blocked.detail] };
    }
    case "nodata":
      return a.variant === "starting"
        ? { headline: COPY.state.nodata.headline, detail: [COPY.state.nodata.starting, COPY.state.nodata.startingDetail] }
        : a.variant === "updating"
          ? { headline: COPY.state.nodata.headline, detail: [COPY.state.nodata.updating, COPY.state.nodata.detail] }
          : { headline: COPY.state.nodata.headline, detail: [COPY.state.nodata.detail] };
    case "idle":
      return { headline: fill(COPY.state.idle.headline, { day: dayWord }), detail: [COPY.state.idle.detail] };
    default:
      return null;
  }
}

// ---- Today: what is running -------------------------------------------------------------------------------------------------------

export type Activity = SessionKind | "several" | "none" | "unknown";

export function activityOf(r: RunningRead): Activity {
  if (r.on.length > 1) return "several";
  if (r.on.length === 1) return r.on[0] as SessionKind;
  if (r.notSetUp || r.unreadable.length > 0) return "unknown";
  return "none";
}

export function runningHeadline(a: Activity): string {
  return a === "gentle" ? COPY.state.running.gentle
    : a === "free_power" ? COPY.state.running.free_power
    : a === "dump" ? COPY.state.running.dump
    : a === "several" ? COPY.state.running.several
    : a === "none" ? COPY.state.running.none
    : COPY.state.running.unknown;
}

// ---- Tomorrow: which target will Gentle use ----------------------------------------------------------------------------------------

export interface TargetLine {
  line: string;
  /** True when the advice and the target that will run are known and differ; null when that cannot be said. */
  differs: boolean | null;
}

/**
 * The one line that compares the advice with the target Gentle will use (data map A03, D02). It says which one is used only when the basis sensor
 * says so; otherwise it states both and points at the Gentle card. Intelligence never changes the target unless the owner chose assisted mode.
 * `gentleRuns` is false when ECCO is not simply set to start Gentle (it only checks at the opening, the switch is off, not ready, unreadable, needs you): the lines that say "Gentle will use" are then
 * replaced by one that says the target is used only if Gentle runs, so the line never promises a charge the settings do not back.
 */
export function targetLine(states: States, cfg: StrategyConfig, advicePct: number, windows: WindowsRead, gentleRuns = true): TargetLine {
  const e = cfg.entities;
  const effective = e.gentle_target ? readNumber(states, e.gentle_target) : null;
  const basis = e.gentle_target_basis ? readText(states, e.gentle_target_basis) : null;
  const slot = windows.readable ? (windows.windows.find((w) => w.targetPct !== null)?.targetPct ?? null) : null;
  const used = effective !== null && effective >= 0 && effective <= 100 ? effective : null;
  const a = Math.round(advicePct);
  const same = (x: number | null): boolean | null => (x === null ? null : Math.round(x) !== a);
  const ifRuns = (x: number): string => fill(COPY.state.planned.ifGentleRuns, { advice: a, target: Math.round(x) });
  if (basis === "CONFIGURED" && used !== null) {
    if (used === advicePct || Math.round(used) === a) return { line: fill(COPY.state.planned.agree, { advice: a, target: Math.round(used) }), differs: false };
    return { line: gentleRuns ? fill(COPY.state.planned.usesYours, { advice: a, target: Math.round(used) }) : ifRuns(used), differs: true };
  }
  if (basis === "INTENT_ACCEPTED" && used !== null) return { line: gentleRuns ? fill(COPY.state.planned.usesAdvice, { advice: a, used: Math.round(used) }) : ifRuns(used), differs: same(used) };
  if (basis === "INTENT_CLAMPED" && used !== null) return { line: gentleRuns ? fill(COPY.state.planned.usesClamped, { advice: a, used: Math.round(used) }) : ifRuns(used), differs: same(used) };
  if (basis === "INTENT_INVALID_FALLBACK" && used !== null) return { line: gentleRuns ? fill(COPY.state.planned.usesYoursFallback, { advice: a, target: Math.round(used) }) : ifRuns(used), differs: same(used) };
  // no usable Gentle target (Gentle is off, or its target cannot be read): the number that is left is the inverter schedule's own, never "your Gentle target"
  if (used === null && slot !== null) return { line: fill(COPY.state.planned.scheduleOnly, { advice: a, target: Math.round(slot) }), differs: same(slot) };
  if (used !== null) return { line: fill(COPY.state.planned.unsure, { advice: a, target: Math.round(used) }), differs: same(used) };
  return { line: fill(COPY.state.planned.noTarget, { advice: a }), differs: null };
}

/** The expected-energy line of a planned day: grid import and solar, each only when it is known. */
export function expectedLine(gridKwh: number | null, solarKwh: number | null, solarUncorrected = false): string | null {
  const parts: string[] = [];
  if (gridKwh !== null) parts.push(fill(COPY.state.planned.partImport, { x: gridKwh.toFixed(1) }));
  if (solarKwh !== null) parts.push(fill(solarUncorrected ? COPY.state.planned.partSolarUncorrected : COPY.state.planned.partSolar, { x: solarKwh.toFixed(1) }));
  return parts.length ? fill(COPY.state.planned.expected, { parts: parts.join(", ") }) : null;
}

/** The charge target of the advice, for tests and the model: advice.target_soc_pct when the item's figure is allowed. */
export function adviceTargetOf(intel: IntelRead): number | null {
  return adviceNumber(intel.items.charge_target, "target_soc_pct") ?? intel.items.charge_target.value;
}
