// The Overrides panel's view model (pure). The models of the Energy Actions card (`buildControlsVM`, `readInstall`, the plan snapshot) decide what is
// offered and which call each button carries; this file only puts that in Production words, applies the one change of this card (Skip tonight is
// started from the Gentle card, never here: here it is a status line and a Cancel while it is on) and chooses the Start-button statement by data.
import { OVERRIDE_KINDS, OVERRIDE_LABELS } from "../../../ecco-plan-core/src/index.ts";
import type { OverrideKind } from "../../../ecco-plan-core/src/index.ts";
import { BACKEND_SENSOR_IDS, buildControlsVM } from "../../../ecco-energy-actions-card/src/plan/controlsModel.ts";
import type { CancelLedger, ControlsVM, KindControlVM } from "../../../ecco-energy-actions-card/src/plan/controlsModel.ts";
import { clockContextFrom, localClockContext } from "../../../ecco-energy-actions-card/src/plan/clock.ts";
import { buildPlanSnapshotWithHelpers } from "../../../ecco-energy-actions-card/src/plan/helpers.ts";
import type { PlanSnapshotWithHelpers } from "../../../ecco-energy-actions-card/src/plan/helpers.ts";
import type { PlanScriptCall } from "../../../ecco-energy-actions-card/src/plan/planActions.ts";
import { PLAN_CONTROL_IDS } from "../../../ecco-energy-actions-card/src/plan/planActions.ts";
import { readPlanHold } from "../../../ecco-session-kit/src/vm.ts";
import { durText, fill } from "../../../ecco-session-kit/src/format.ts";
import { clockText, dayClockText, parseNaive, wallClock } from "../../../ecco-session-kit/src/time.ts";
import type { StatesLike } from "../../../ecco-session-kit/src/types.ts";
import { legacyConfig } from "../config.ts";
import type { ControlsConfig } from "../config.ts";
import { LINES, ONE_LINER, READINESS, SCRIPT_ANSWERS, SCRIPT_ANSWER_UNKNOWN, START_SENTENCE } from "../copy.ts";
import { readStartFacts, startSentence } from "./startSentence.ts";

export interface ChoiceView {
  id: string;
  label: string;
  isDefault: boolean;
  call: PlanScriptCall;
}

export interface KindPanel {
  kind: OverrideKind;
  label: string;
  running: boolean;
  /** "Override on until 07:00 (2 h left)." or "Not on." */
  status: string;
  oneLiner: string;
  /** The Start-button statement for this override, chosen by data. */
  sentence: string;
  /** Prepare for power cut only: "Your reserve 5 %. Power cut target 80 %." */
  reserveLine: string | null;
  /** The battery is below the reserve this override raised. */
  belowReserve: string | null;
  /** The chips (empty for Skip tonight, which is started on the Gentle card, and while starting is not offered). */
  choices: ChoiceView[];
  /** Why no start is offered, in words, or null. */
  notOffered: string | null;
  cancel: PlanScriptCall | null;
  /** The owner's last Cancel read back, in words. */
  readback: { outcome: "pending" | "confirmed" | "not_confirmed"; text: string } | null;
}

export interface OverridesPanel {
  installed: boolean;
  /** The one line shown when the panel is closed. */
  summary: string;
  /** Why overrides cannot be started (plain), or null. */
  notice: string | null;
  kinds: KindPanel[];
  running: number;
  /** The records cannot be read: ECCO starts nothing (row 5 of 5.1.6). */
  unreadable: boolean;
  /** When no override is on: the one Start-button statement for all three (an idle override says what it would do). A running override carries its own, chosen by data. */
  generalSentence: string | null;
  /** The standing statement under the panel (rows 4 of 5.1.6). */
  administrator: string;
  /** The answer of the last override script run, in words, but only as the answer to a click of THIS page. */
  lastAnswer: string | null;
  autoOpen: boolean;
}

/** The offset (minutes WEST of UTC) of a zone at an instant: what the plan clock needs, taken from the Home Assistant zone, never the browser's. */
export function offsetWestMin(ms: number, timeZone: string): number {
  const w = wallClock(ms, timeZone);
  if (w === null) return new Date(ms).getTimezoneOffset();
  return Math.round((ms - Date.UTC(w.y, w.mo - 1, w.d, w.h, w.mi, w.s)) / 60000);
}

const untilWords = (ms: number | null, nowMs: number, tz?: string): string => {
  if (ms === null) return "--";
  const a = dayClockText(nowMs, tz);
  const b = dayClockText(ms, tz);
  // the same calendar day: the time alone; another day: the day and the time
  return a !== null && b !== null && a.slice(0, a.lastIndexOf(" ")) === b.slice(0, b.lastIndexOf(" ")) ? (clockText(ms, tz) as string) : (b as string);
};

/** The script's own last answer in plain words, or null when it is not an answer worth printing. */
export function plainAnswer(raw: string | null, labelOf: (kind: string) => string): string | null {
  if (raw === null) return null;
  const t = raw.trim();
  const refused = /^REFUSED ([A-Z][A-Z0-9_]*)\b/.exec(t);
  if (refused) return SCRIPT_ANSWERS[refused[1] as string] ?? SCRIPT_ANSWER_UNKNOWN;
  const started = /^STARTED ([a-z_]+)\b/.exec(t);
  if (started) return fill(LINES.started, { label: labelOf(started[1] as string) });
  const cancelled = /^CANCELLED ([a-z_]+)\b/.exec(t);
  if (cancelled) return fill(LINES.cancelled, { label: labelOf(cancelled[1] as string) });
  return null;
}

export interface OverridesInput {
  cfg: ControlsConfig;
  states: StatesLike;
  nowMs: number;
  timeZone?: string;
  cancels: CancelLedger;
  /** The text of the script's last answer when the page last sent a call (what stood before the click); null: nothing sent yet. */
  answerBefore: string | null | undefined;
}

export function buildOverridesPanel(inp: OverridesInput): OverridesPanel {
  const { cfg, states, nowMs, timeZone } = inp;
  const snap: PlanSnapshotWithHelpers = buildPlanSnapshotWithHelpers(legacyConfig(cfg), states, Math.floor(nowMs / 60000));
  const clock = timeZone ? clockContextFrom(nowMs, (ms) => offsetWestMin(ms, timeZone)) : localClockContext(nowMs);
  const vm: ControlsVM | null = buildControlsVM({ snap, states, nowMs, clock, guardedStart: null, cancels: inp.cancels });
  const empty: OverridesPanel = { installed: false, summary: LINES.summaryNone, notice: READINESS["not_installed"] ?? null, kinds: [], running: 0, unreadable: false, generalSentence: null, administrator: START_SENTENCE.administrator, lastAnswer: null, autoOpen: false };
  if (vm === null) return { ...empty, summary: READINESS["not_installed"] ?? "" };

  const facts = readStartFacts(states, cfg);
  const hold = readPlanHold(states, BACKEND_SENSOR_IDS.export_hold);
  const unreadable = hold.status === "unreadable" || (snap.helpers?.records ?? []).some((r) => r.read === "unreadable");
  const offered = vm.readiness.kind === "ready" || vm.readiness.kind === "ready_with_gaps";
  const notice = unreadable ? START_SENTENCE.unreadable : READINESS[vm.readiness.kind] ?? null;

  const kinds: KindPanel[] = OVERRIDE_KINDS.map((kind) => {
    const k: KindControlVM = vm.kinds.find((x) => x.kind === kind) as KindControlVM;
    const label = OVERRIDE_LABELS[kind];
    const row = snap.helpers?.active.find((r) => r.override.kind === kind) ?? null;
    const running = k.active || k.held;
    let status: string;
    if (row) {
      const endMs = parseNaive(`${row.expiresText}:00`, timeZone);
      status = fill(LINES.running, { until: untilWords(endMs, nowMs, timeZone), left: durText(row.remainingMin) });
    } else if (k.held) status = LINES.runningUnknown;
    else status = kind === "skip_tonight" ? LINES.skipIdle : LINES.idle;

    // Skip tonight is started on the Gentle card; here only its Cancel. Start chips only while the whole backend is ready to take a start.
    const choices: ChoiceView[] = kind === "skip_tonight" || !offered ? [] : k.choices.map((c) => ({ id: c.id, label: c.label, isDefault: c.isDefault, call: c.call }));
    let notOffered: string | null = null;
    if (kind !== "skip_tonight" && offered && choices.length === 0) {
      if (kind === "prepare_power_cut" && k.reserve?.nowPct === null) notOffered = LINES.prepareReserveUnknown;
      else if (kind === "prepare_power_cut" && k.reserve?.canRaise === false) notOffered = LINES.prepareNotRaising;
      else notOffered = fill(LINES.notOffered, { label });
    }
    const soc = snap.helpers?.socPct ?? null;
    const raised = row && typeof row.override.reservePct === "number" ? row.override.reservePct : null;
    const belowReserve = kind === "prepare_power_cut" && raised !== null && soc !== null && soc < raised ? fill(LINES.belowReserve, { level: String(Math.round(soc)), res: String(Math.round(raised)) }) : null;
    const reserveLine = kind === "prepare_power_cut" && k.reserve ? fill(LINES.reserveNow, { now: k.reserve.nowPct === null ? "--" : `${k.reserve.nowPct} %`, target: k.reserve.targetPct === null ? "--" : `${k.reserve.targetPct} %` }) : null;
    let readback: KindPanel["readback"] = null;
    if (k.readback) {
      const text = k.readback.outcome === "pending" ? LINES.cancelPending : k.readback.outcome === "confirmed" ? (/^Nothing to cancel/.test(k.readback.text) ? LINES.cancelNothing : LINES.cancelConfirmed) : LINES.cancelNotConfirmed;
      readback = { outcome: k.readback.outcome, text: fill(text, { label }) };
    }
    return { kind, label, running, status, oneLiner: ONE_LINER[kind] ?? "", sentence: startSentence(kind, running, facts), reserveLine, belowReserve, choices, notOffered, cancel: k.cancel, readback };
  });

  const on = kinds.filter((k) => k.running);
  const lastRaw = states[PLAN_CONTROL_IDS.last_result]?.state ?? null;
  const answerRaw = inp.answerBefore !== undefined && lastRaw !== null && lastRaw !== inp.answerBefore && lastRaw !== "unknown" && lastRaw !== "unavailable" && lastRaw !== "" ? lastRaw : null;
  return {
    installed: true,
    summary: on.length ? fill(LINES.summaryOn, { names: on.map((k) => k.label).join(", ") }) : LINES.summaryNone,
    notice,
    kinds,
    running: on.length,
    unreadable,
    generalSentence: on.length === 0 ? startSentence("hold_battery", false, facts) : null,
    administrator: START_SENTENCE.administrator,
    lastAnswer: plainAnswer(answerRaw, (k) => OVERRIDE_LABELS[k as OverrideKind] ?? k),
    autoOpen: on.length > 0 || unreadable,
  };
}
