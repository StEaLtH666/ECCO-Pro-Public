// The Gentle hero model (UI_SPEC 3.3.4; data map 4.1, A01 to A13). Pure: states in (as GentleInputs), view model out. No DOM, no Lit, no clock
// (`nowMs` is in the inputs), no storage. Every number on screen comes from here; a value that cannot be read is `Not available` or `--`
// with a reason, never 0, never the last good value.
//
// THE LADDER (data map 4.1, first match wins; rows keep their numbers in `ladderRow`):
//    1 latch unreadable      2 latch on              3 stop not confirmed     4 stopping            5 needs you (and the loud faults)
//    6 reduced (house load)  7 held                  8 ending                 9 charging           10 open, no charge measured
//   11 target reached       12 window over          14 an override           16 switched off      15 not ready
//   13 planned              17 no window or target  18 unknown
// Two small departures, both toward the calmer reading being proved, never assumed (see the handover): a charge session that is held is
// "held" even when the stop state also reads suspended (the package says "paused and stays paused" in that case), and "switched off" is
// tested before "not ready" because the readiness sensor lists the switched-off automation as a blocker, so the order of the data map
// would never reach row 16.
//
// THE FLOOR: the hero is never calmer than the status strip. The strip's own `deriveStatus` is run over the same entities and the more
// severe of the two wins; when the strip is more severe the hero shows the strip's state (stopped, fault, stopping) or, for a strip
// "needs a look" that no ladder row names, the state `needs_look` with the strip's own sentence.
import { clean } from "../../../ecco-design/src/text.ts";
import { estimate as markEstimate, fmtKw, fmtPct, fmtDuration, known, notAvailable } from "../../../ecco-design/src/honest.ts";
import type { Figure } from "../../../ecco-design/src/honest.ts";
import { productionViolations, productionWords } from "../../../ecco-design/src/wording.ts";
import {
  BASIS_WORDS, BLOCKER_UNKNOWN, BLOCKER_WORDS, COPY, F, INHIBIT_PHRASE, OVERRIDE_DETAIL, OVERRIDE_NAME, OVERRIDE_TOKENS, PLAN_WORDS, REFUSAL_UNKNOWN, REFUSAL_WORDS, T,
} from "../copy.ts";
import type { AutoInputs, AutoInputsOk } from "./autoInputs.ts";
import { alignWithSentence, computeEta } from "./gentleEta.ts";
import type { EtaResult } from "./gentleEta.ts";
import { blockerWord, buildInUse } from "./inUse.ts";
import type { CostTile, InUseModel } from "./inUse.ts";
import type { GentleInputs } from "./inputs.ts";
import { railModel } from "./rail.ts";
import type { RailModel } from "./rail.ts";
import { severityOf } from "./stripFloor.ts";
import type { StripStatus } from "./stripFloor.ts";
import { hm } from "./time.ts";
import type { SlotState, SlotStatus } from "../slot.ts";
import { readWindow } from "./window.ts";
import type { WindowInfo } from "./window.ts";
import { buildWhy } from "./why.ts";
import type { WhyModel } from "./why.ts";

export type HeroState =
  | "planned" | "planned_not_ready" | "charging" | "charging_no_charge" | "reduced" | "held" | "ending" | "stopping"
  | "target_reached" | "window_over" | "skipped" | "held_off" | "stopped" | "fault" | "off" | "no_plan" | "unknown" | "needs_look";

export const HERO_STATES: readonly HeroState[] = [
  "planned", "planned_not_ready", "charging", "charging_no_charge", "reduced", "held", "ending", "stopping",
  "target_reached", "window_over", "skipped", "held_off", "stopped", "fault", "off", "no_plan", "unknown", "needs_look",
];

export type Tone = "gentle" | "ok" | "info" | "warn" | "alert" | "neutral";

/** 0 ok, 1 active, 2 notice, 3 attention, 4 critical: the strip's own five levels. */
export type Severity = 0 | 1 | 2 | 3 | 4;

interface Meta { severity: Severity; tone: Tone; live: boolean; grey: boolean; dim: boolean; frozen: boolean; cap: string | null }

const META: Readonly<Record<HeroState, Meta>> = {
  planned: { severity: 0, tone: "ok", live: false, grey: false, dim: false, frozen: false, cap: null },
  planned_not_ready: { severity: 2, tone: "warn", live: false, grey: false, dim: true, frozen: false, cap: null },
  charging: { severity: 1, tone: "gentle", live: true, grey: false, dim: false, frozen: false, cap: null },
  charging_no_charge: { severity: 2, tone: "warn", live: false, grey: false, dim: true, frozen: false, cap: null },
  reduced: { severity: 2, tone: "warn", live: false, grey: false, dim: true, frozen: false, cap: null },
  held: { severity: 2, tone: "warn", live: false, grey: false, dim: true, frozen: false, cap: "Held" },
  ending: { severity: 1, tone: "info", live: false, grey: false, dim: false, frozen: true, cap: null },
  stopping: { severity: 3, tone: "warn", live: false, grey: true, dim: false, frozen: false, cap: null },
  target_reached: { severity: 0, tone: "ok", live: false, grey: false, dim: false, frozen: false, cap: null },
  window_over: { severity: 0, tone: "ok", live: false, grey: false, dim: true, frozen: false, cap: null },
  skipped: { severity: 2, tone: "warn", live: false, grey: false, dim: true, frozen: false, cap: null },
  held_off: { severity: 2, tone: "warn", live: false, grey: false, dim: true, frozen: false, cap: null },
  stopped: { severity: 4, tone: "alert", live: false, grey: true, dim: false, frozen: false, cap: null },
  fault: { severity: 4, tone: "alert", live: false, grey: true, dim: false, frozen: false, cap: null },
  off: { severity: 0, tone: "neutral", live: false, grey: false, dim: true, frozen: false, cap: null },
  no_plan: { severity: 0, tone: "neutral", live: false, grey: false, dim: true, frozen: false, cap: null },
  unknown: { severity: 3, tone: "warn", live: false, grey: true, dim: false, frozen: false, cap: null },
  needs_look: { severity: 3, tone: "warn", live: false, grey: true, dim: false, frozen: false, cap: null },
};

/** The hero state word that lane D's attention() takes (GENTLE_WHY_OPEN) to open the Why box by itself. */
const ATTENTION_WORD: Readonly<Partial<Record<HeroState, string>>> = {
  held: "held", reduced: "reduced", planned_not_ready: "blocked", charging_no_charge: "degraded", skipped: "start_inhibited",
  held_off: "start_inhibited", stopped: "stopped", fault: "fault", needs_look: "fault", unknown: "degraded",
};

export interface HeroFigure {
  label: string;
  kind: string;
  figure: Figure;
  sub: string;
  /** Set at the smaller "Not available" size (a text, or no number). */
  na: boolean;
}

export interface HeroChip {
  text: string;
  tone: "plain" | "ok" | "warn" | "advice";
}

export interface GaugeModel {
  levelPct: number | null;
  targetPct: number | null;
  /** Where the predicted arc ends (a percent), or null: no arc. */
  predictedPct: number | null;
  live: boolean;
  grey: boolean;
  dim: boolean;
  frozen: boolean;
  cap: string | null;
  /** The sub-line under the number: "23 points to go", "Predicted 76 %", or "". */
  caption: string;
  aria: string;
}

export interface MeterModel {
  visible: boolean;
  /** When not visible: why (never silence, UI_SPEC 5.4). */
  hiddenWhy: string;
  importW: number | null;
  /** The ceiling in watts (never above 11,000), or null. */
  limitW: number | null;
  /** True when the limit is the owner's helper value, not the one the dongle latched. */
  setByYou: boolean;
  /** The fill as a percent of the limit (0 to 100). */
  fillPct: number;
  valueText: string;
  importKw: string | null;
}

export interface TonightFigure {
  label: string;
  text: string;
  sub: string;
  estimate: boolean;
  na: boolean;
}

export interface HeroModel {
  state: HeroState;
  ladderRow: number | null;
  severity: Severity;
  tone: Tone;
  live: boolean;
  /** True when the strip was more severe than the ladder and its state was taken. */
  floor: boolean;
  pill: string;
  headline: string;
  detail: string;
  /** The headline of the Home dock (UI_SPEC 5.1.2: "Charging to 80 %", "Charge to 80 % by 05:30"), else the same as `headline`. */
  tonightHeadline: string;
  /** The head of the master Charging card (UI_SPEC 3.3.6): without the Free Power panel only what the Gentle flags and the other sessions' flags say. */
  master: { headline: string; sub: string; pill: string; autoOpen: boolean };
  /** The strip's own line, shown under the headline when the strip is more severe than a state the floor keeps. */
  note: string | null;
  /** Why a start was refused, in plain words (stopped states only), or null. */
  refusal: string | null;
  attentionWord: string | null;
  figures: { power: HeroFigure; finish: HeroFigure; target: HeroFigure };
  /**
   * The cost tile (UI5): a figure only when EVERY half-hour of the window has a price in the tariff layer's lists (an estimate from today's rates says so); otherwise "Not available, No verified
   * tariff" and, when it is known, why. null only in the states that stay quiet on purpose (stopped, fault, stopping, needs a look, unknown).
   */
  cost: CostTile | null;
  /** UI5: "In use now" and your manual settings, kept apart (owner item 5). */
  inUse: InUseModel;
  chips: HeroChip[];
  gauge: GaugeModel;
  window: WindowInfo;
  rail: RailModel | null;
  meter: MeterModel;
  why: WhyModel;
  tonight: TonightFigure;
  mode: "Auto" | "Manual" | null;
  /** Where tonight's window and target come from: the inverter table, or the manual pair; null when not known. */
  src: "tou" | "manual" | null;
  /** Skip tonight is offered (a planned state). */
  planned: boolean;
  /** The one line of the master card (data map B05). */
  summary: string;
  eta: EtaResult | null;
  /** The package sentence after the wording swaps, or null when it is missing or not fit for Production. */
  sentence: string | null;
  target: number | null;
}

// ---------------------------------------------------------------------------------------------------------------------------------
// small helpers
// ---------------------------------------------------------------------------------------------------------------------------------

/** A sentence that came from an entity, made fit for Production: plain ASCII, one line, the wording swaps, "80 %". null when it still breaks the lint. */
export function safeSentence(raw: string | null | undefined, max = 200): string | null {
  if (raw === null || raw === undefined) return null;
  let t = clean(raw, max);
  if (!t) return null;
  // the swap table maps "lease is active" to "a charge session is open", which does not read after "The": say it in one piece
  t = t.replace(/\bThe lease is (?:active|open)\b/g, "The charge session is open").replace(/\bthe lease is (?:active|open)\b/g, "the charge session is open");
  t = productionWords(t);
  return productionViolations(t).length === 0 ? t : null;
}

/** The states in which the Gentle package's own sentence is shown as the first layer of the explanation. */
const WHY_STATES: readonly HeroState[] = ["planned", "charging", "charging_no_charge", "reduced", "held", "ending", "target_reached", "window_over"];

/** The states that show no window, no rail and no second-row chips: nothing is being planned or run. */
const QUIET: readonly HeroState[] = ["stopped", "fault", "unknown", "needs_look", "stopping", "off", "no_plan"];

const trimStop = (s: string): string => s.replace(/[.\s]+$/, "");

const upper = (s: string): string => s.toUpperCase();

const ENDING_PREFIXES = ["RESTORING", "END REQUESTED", "END DEFERRED", "END HELD", "RESTORE VERIFIED", "RESTORE DEFERRED"];
const OWNER_PREFIXES = ["OPERATOR DECISION REQUIRED", "RECOVERY BLOCKED"];
const startsWithAny = (status: string | null, list: readonly string[]): boolean => {
  if (status === null) return false;
  const s = upper(status.trim());
  return list.some((p) => s.startsWith(p));
};

/** "R_START_SKIP_TONIGHT: text" or "R_START_SKIP_TONIGHT (92) ..." to its plain words; null when the text names no refusal at all. */
export function refusalWords(lastReason: string | null): string | null {
  if (lastReason === null) return null;
  const m = /^\s*(R_[A-Z0-9_]+)/.exec(lastReason);
  if (!m) return null;
  const code = m[1] as string;
  if (!code.startsWith("R_START_") && !code.startsWith("R_DUMP_START_") && code !== "R_RAISE_NO_HEADROOM" && code !== "R_F4_LATCHED") return null;
  return REFUSAL_WORDS[code] ?? REFUSAL_UNKNOWN;
}

type FaultCause = "unconfirmed" | "needsOwner" | "untrusted" | "inverterLink";

interface Classified {
  row: number | null;
  state: HeroState;
  cause?: FaultCause;
  stoppedWhy?: "open" | "unreadable";
  heldUntil?: "recovery" | "link" | "override" | "generic";
  override?: string;
  notReady?: string[];
  zeroTarget?: boolean;
}

interface Derived {
  inp: GentleInputs;
  ai: AutoInputsOk | null;
  aiRaw: AutoInputs;
  win: WindowInfo;
  target: number | null;
  targetWords: string;
  sentence: string | null;
  mode: "Auto" | "Manual" | null;
  src: "tou" | "manual" | null;
}

function deriveBase(inp: GentleInputs): Derived {
  const aiRaw = inp.autoInputs;
  // the numbers of the automatic law come from the battery level, so they are trusted only while the telemetry is fresh
  const ai = aiRaw.ok && inp.telemetry.fresh ? aiRaw : null;
  const win = readWindow(inp, aiRaw);
  let target: number | null = inp.targetEffective ?? inp.targetConfigured ?? (aiRaw.ok ? aiRaw.tgt : null);
  let words: string = inp.targetBasis ? (BASIS_WORDS[inp.targetBasis] ?? BASIS_WORDS["CONFIGURED"] ?? "") : (BASIS_WORDS["CONFIGURED"] ?? "");
  if (target === null && win.tableTargetPct !== null) {
    target = win.tableTargetPct;
    words = COPY.targetSub.table;
  }
  const src = aiRaw.ok ? aiRaw.src : win.source === "table" || (inp.tou.table !== null && win.gridSlotCount === 1) ? "tou" : null;
  return { inp, ai, aiRaw, win, target, targetWords: words, sentence: safeSentence(inp.autoStatus), mode: inp.mode, src };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// the ladder
// ---------------------------------------------------------------------------------------------------------------------------------

function overrideTokens(inp: GentleInputs): string[] {
  const all = new Set<string>();
  for (const t of inp.inhibits ?? []) all.add(upper(t));
  for (const t of inp.heldBy) all.add(upper(t));
  return OVERRIDE_TOKENS.filter((t) => all.has(t));
}

function nonOverrideInhibits(inp: GentleInputs): string[] {
  return (inp.inhibits ?? []).map(upper).filter((t) => !OVERRIDE_TOKENS.includes(t));
}

export function classify(d: Derived): Classified {
  const { inp } = d;
  // 1, 2: the recovery latch. Unknown is never off.
  if (inp.latch === null) return { row: 1, state: "stopped", stoppedWhy: "unreadable" };
  if (inp.latch) return { row: 2, state: "stopped", stoppedWhy: "open" };
  // 3, 4: the stop in progress
  if (inp.f4State === "UNCONFIRMED") return { row: 3, state: "fault", cause: "unconfirmed" };
  if (inp.f4State === "PENDING") return { row: 4, state: "stopping" };
  // 5: the dongle needs the owner
  if (inp.operatorNeeded === true || inp.stopNeedsOwner === true || startsWithAny(inp.leaseStatus, OWNER_PREFIXES)) return { row: 5, state: "fault", cause: "needsOwner" };
  if (inp.leaseActive === null || inp.operatorNeeded === null || inp.stopNeedsOwner === null) return { row: 18, state: "unknown" };
  // the loud faults of an open charge session: the grid measurement or the inverter link
  if (inp.leaseActive) {
    if (inp.importTrusted === false) return { row: 5, state: "fault", cause: "untrusted" };
    if (inp.inverterLinkOk === false) return { row: 5, state: "fault", cause: "inverterLink" };
    if (inp.holding === null || inp.stopState === null) return { row: 18, state: "unknown" };
    // 7 (before 6, see the header), 6
    if (inp.holding) {
      const tokens = new Set([...(inp.inhibits ?? []).map(upper), ...inp.heldBy.map(upper)]);
      const until = tokens.has("RECOVERY_LATCH") ? "recovery" : overrideTokens(inp).length ? "override" : tokens.has("SUPERVISION_NOT_STABLE") || tokens.has("DEADMAN_SUSPECT") ? "link" : "generic";
      return { row: 7, state: "held", heldUntil: until };
    }
    if (inp.stopState.toUpperCase() === "SUSPENDED" || inp.stopState.toUpperCase() === "AT_MINIMUM_NOT_SUSPENDED") return { row: 6, state: "reduced" };
  }
  // 8: putting the inverter settings back (the session flag may already read off)
  if (startsWithAny(inp.leaseStatus, ENDING_PREFIXES)) return { row: 8, state: "ending" };
  if (inp.leaseActive) {
    // 9 and 10: a charge counts as measured only above 300 W into the battery
    const measured = inp.chargeW !== null && inp.chargeW > 300;
    if (!measured) return { row: 10, state: "charging_no_charge" };
    if (d.sentence !== null && /^Reduced to \d+ A/.test(d.sentence)) return { row: 9, state: "reduced" };
    return { row: 9, state: "charging" };
  }
  // no charge session: 11, 12
  if (d.ai && d.ai.done) return { row: 11, state: "target_reached" };
  if (d.ai && d.ai.over) return { row: 12, state: "window_over" };
  // 14: an override holds tonight's charge back
  if (inp.hold === null && inp.inhibits === null) return { row: 18, state: "unknown" };
  const overrides = overrideTokens(inp);
  if (overrides.length > 0 || inp.hold === "held") {
    if (overrides.includes("SKIP_TONIGHT")) return { row: 14, state: "skipped", override: "SKIP_TONIGHT" };
    return { row: 14, state: "held_off", override: overrides[0] ?? "" };
  }
  // 16: switched off (tested before 15)
  if (inp.automation === null) return { row: 18, state: "unknown" };
  if (!inp.automation) return { row: 16, state: "off" };
  // 15: not ready
  if (inp.readiness === null) return { row: 18, state: "unknown" };
  const ready = inp.readiness === "UNATTENDED_READY" || inp.readiness === "ATTENDED_READY";
  const others = nonOverrideInhibits(inp);
  if (!ready || others.length > 0) {
    const words: string[] = [];
    for (const b of inp.blockers ?? []) words.push(blockerWord(b, d.aiRaw, BLOCKER_WORDS, PLAN_WORDS, BLOCKER_UNKNOWN));
    for (const o of others) {
      const w = INHIBIT_PHRASE[o];
      if (w && !words.includes(w)) words.push(w);
    }
    return { row: 15, state: "planned_not_ready", notReady: words };
  }
  // 13 and 17
  if (d.win.known && d.target !== null && d.target > 0) return { row: 13, state: "planned" };
  if (!d.win.known && d.win.source === "none" && inp.tou.table === null && !d.aiRaw.ok) return { row: 18, state: "unknown" };
  return { row: 17, state: "no_plan", zeroTarget: d.target === 0 };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// the figures
// ---------------------------------------------------------------------------------------------------------------------------------

const na = (reason: string, sub: string): { figure: Figure; sub: string } => ({ figure: notAvailable(reason, { dashes: true }), sub });

function powerFigure(inp: GentleInputs, leaseOpen: boolean): HeroFigure {
  const base = { label: COPY.figure.power, kind: COPY.kind.measured };
  if (!inp.telemetry.fresh || inp.chargeW === null) {
    const x = na("the battery power is not reporting", COPY.powerSub.notReporting);
    return { ...base, figure: x.figure, sub: x.sub, na: true };
  }
  if (inp.chargeW > 300) return { ...base, figure: fmtKw(inp.chargeW), sub: COPY.powerSub.charging, na: false };
  const x = na("no charge is being measured", leaseOpen ? COPY.powerSub.none : COPY.powerSub.notStarted);
  return { ...base, figure: x.figure, sub: x.sub, na: true };
}

function targetFigure(d: Derived): HeroFigure {
  const base = { label: COPY.figure.target, kind: COPY.kind.setting };
  if (d.target === null) return { ...base, figure: notAvailable("no target is set"), sub: COPY.targetSub.none, na: true };
  const f = fmtPct(d.target);
  if (!f.hasValue) return { ...base, figure: notAvailable("the target is not a percentage"), sub: COPY.targetSub.none, na: true };
  return { ...base, figure: f, sub: d.target === 0 ? COPY.targetSub.zero : d.targetWords, na: false };
}

interface FinishCalc {
  fig: HeroFigure;
  eta: EtaResult | null;
  etaHm: string | null;
}

function finishFigure(d: Derived, state: HeroState): FinishCalc {
  const base = { label: COPY.figure.finish, kind: COPY.kind.estimate };
  const inp = d.inp;
  const none = (reason: string, sub: string, eta: EtaResult | null = null): FinishCalc => {
    const x = na(reason, sub);
    return { fig: { ...base, figure: x.figure, sub: x.sub, na: true }, eta, etaHm: null };
  };
  if (state === "target_reached") return { fig: { ...base, figure: known("Done"), sub: COPY.finishSub.done, na: true }, eta: null, etaHm: null };
  if (state === "charging_no_charge") return none("no charge is measured", COPY.finishSub.noChargeMeasured);
  if (state === "held") return none("the charge is held", COPY.finishSub.held);
  if (state === "planned" || state === "planned_not_ready" || state === "skipped" || state === "held_off") return none("the charge has not started", COPY.finishSub.notStarted);
  if (state !== "charging" && state !== "reduced") return none("not charging", COPY.finishSub.notCharging);
  const eta = computeEta({ ai: d.ai, leaseActive: inp.leaseActive, commandedA: inp.commandedA, requestA: inp.requestA, nowMs: inp.nowMs, tz: inp.tz });
  if (eta.kind === "on_track") {
    const al = alignWithSentence(eta, inp.autoStatus);
    return { fig: { ...base, figure: markEstimate(known(al.hm)), sub: COPY.finishSub.estimate, na: false }, eta, etaHm: al.hm };
  }
  if (eta.kind === "short") {
    return { fig: { ...base, figure: known(COPY.finishSub.notInTime), sub: F.reachSub(eta.reachPct, eta.endHm, eta.targetPct), na: true }, eta, etaHm: null };
  }
  const reason = eta.reason === "no_inputs" ? COPY.finishSub.noForecast : eta.reason === "no_current" ? COPY.finishSub.noCurrent : eta.reason === "window_over" ? COPY.finishSub.over : COPY.finishSub.nothing;
  return none(reason, reason, eta);
}

// ---------------------------------------------------------------------------------------------------------------------------------
// the house import meter
// ---------------------------------------------------------------------------------------------------------------------------------

export function meterModel(inp: GentleInputs): MeterModel {
  const hidden = (why: string): MeterModel => ({ visible: false, hiddenWhy: why, importW: null, limitW: null, setByYou: false, fillPct: 0, valueText: "", importKw: null });
  if (inp.importTrusted !== true) return hidden(COPY.meter.notTrusted + ". " + COPY.meter.notTrustedWhy);
  if (!inp.telemetry.fresh || inp.gridW === null) return hidden(COPY.meter.notReporting);
  const importW = Math.max(0, inp.gridW);
  const fromDongle = inp.leaseActive === true ? inp.importCeilingW : null;
  const limitW = fromDongle ?? inp.importCeilingHelperW ?? inp.importCeilingW;
  const setByYou = fromDongle === null && inp.importCeilingHelperW !== null;
  const f = fmtKw(importW);
  const kw = f.unit === "kW" ? f.n : (importW / 1000).toFixed(1);
  const limit = limitW === null ? null : String(limitW / 1000 === Math.round(limitW / 1000) ? limitW / 1000 : (limitW / 1000).toFixed(1));
  const fill = limitW === null ? 0 : Math.min(100, Math.max(0, (importW / limitW) * 100));
  return { visible: true, hiddenWhy: "", importW, limitW, setByYou, fillPct: Math.round(fill * 10) / 10, importKw: kw, valueText: limit === null ? `${kw} kW` : F.meterValue(kw, limit) };
}

// ---------------------------------------------------------------------------------------------------------------------------------
// compose one state
// ---------------------------------------------------------------------------------------------------------------------------------

function plainStoppedReason(d: Derived, cl: Classified): string {
  if (cl.stoppedWhy === "unreadable") return T.stoppedWhy.unreadable;
  // the strip above already says the recovery banner in full: here only a short, single-sentence reason is worth repeating
  for (const raw of [d.inp.banner, d.inp.recoveryStatus]) {
    const s = safeSentence(raw, 120);
    if (s && s.toUpperCase() !== "NONE" && s.length <= 60 && !/[.!?]\s/.test(s)) return trimStop(s);
  }
  return T.stoppedWhy.open;
}

function currentChip(d: Derived, state: HeroState): HeroChip | null {
  const inp = d.inp;
  if (!["planned", "planned_not_ready", "charging", "charging_no_charge", "reduced", "held"].includes(state)) return null;
  const auto = inp.mode === "Auto";
  if (inp.leaseActive === true && inp.commandedA !== null && inp.commandedA >= 5) return { text: F.chipCurrent(inp.commandedA, auto), tone: "plain" };
  if (inp.requestA !== null) return { text: F.chipCurrentNext(inp.requestA, auto), tone: "plain" };
  return { text: F.chipCurrentNone, tone: "plain" };
}

function pointsChip(d: Derived, state: HeroState): HeroChip | null {
  const inp = d.inp;
  if (!["planned", "planned_not_ready", "charging", "charging_no_charge", "reduced", "held"].includes(state)) return null;
  if (inp.socPct === null || d.target === null || d.target <= 0) return null;
  const points = Math.round(d.target - inp.socPct);
  if (points <= 0) return null;
  const kwh = d.ai ? (d.ai.whneed / 1000).toFixed(1) : null;
  return { text: F.chipPoints(points, kwh), tone: "plain" };
}

function windowText(win: WindowInfo, tz: string): string | null {
  if (!win.known || win.endMs === null) return null;
  if (win.startMs === null) return T.manualFinish(hm(win.endMs, tz));
  return T.windowText(hm(win.startMs, tz), hm(win.endMs, tz));
}

function railFor(d: Derived, state: HeroState, fin: FinishCalc): RailModel | null {
  const w = d.win;
  if (!w.known || w.startMs === null || w.endMs === null) return null;
  if (QUIET.includes(state)) return null;
  const inp = d.inp;
  const cannot = fin.eta?.kind === "short";
  let etaMs: number | null = null;
  if (fin.eta?.kind === "on_track") etaMs = fin.eta.etaMs;
  const aimMs = inp.intentFinishMs !== null && inp.intentFinishMs >= w.startMs && inp.intentFinishMs <= w.endMs ? inp.intentFinishMs : d.ai ? d.ai.aimS * 1000 : null;
  const opensIn = w.phase === "ahead" && w.opensMs !== null ? fmtDuration(Math.max(0, Math.round((w.opensMs - inp.nowMs) / 60000))).text : null;
  const r = railModel({ startMs: w.startMs, endMs: w.endMs, nowMs: inp.nowMs, tz: inp.tz, etaMs, cannotFinish: cannot, finishByMs: aimMs, opensIn, etaHm: fin.etaHm });
  if (!r) return null;
  if (state === "window_over") return { ...r, phase: "over", dim: true, n: null, p: null, est: null };
  return r;
}

function gaugeFor(d: Derived, state: HeroState, fin: FinishCalc): GaugeModel {
  const m = META[state];
  const inp = d.inp;
  const level = inp.socPct;
  const target = d.target !== null && d.target > 0 ? d.target : null;
  let predicted: number | null = null;
  let caption = "";
  if ((state === "charging" || state === "reduced") && fin.eta) {
    if (fin.eta.kind === "on_track" && target !== null) predicted = target;
    else if (fin.eta.kind === "short") {
      predicted = fin.eta.reachPct;
      caption = F.predicted(fin.eta.reachPct);
    }
  }
  if (caption === "" && level !== null && target !== null && target > level) caption = F.pointsToGo(Math.round(target - level));
  return {
    levelPct: level,
    targetPct: target,
    predictedPct: predicted,
    live: m.live,
    grey: m.grey || level === null,
    dim: m.dim,
    frozen: m.frozen,
    cap: m.cap,
    caption: level === null ? F.gaugeCaptionNone : caption,
    aria: F.goalAria(level === null ? null : `${Math.round(level)} %`, target === null ? null : `${target} %`, predicted !== null && predicted !== target ? `${predicted} %` : null),
  };
}

function summaryLine(d: Derived, state: HeroState): string {
  const inp = d.inp;
  const w = windowText(d.win, inp.tz);
  const cur = inp.requestA;
  const readiness =
    inp.readiness === "UNATTENDED_READY" ? COPY.master.ready
    : inp.readiness === "ATTENDED_READY" ? COPY.master.readyAttended
    : inp.readiness === null ? COPY.master.readinessUnknown
    : COPY.master.notReady;
  if (state === "off") return `${T.offHeadline}`;
  return F.tonightSummary(w, d.target !== null && d.target > 0 ? d.target : null, cur, inp.mode, readiness);
}

const heldUntilWords = (k: NonNullable<Classified["heldUntil"]>): string => T.heldUntil[k];

function compose(d: Derived, cl: Classified, strip: StripStatus | null): HeroModel {
  const inp = d.inp;
  const state = cl.state;
  const meta = META[state];
  const leaseOpen = inp.leaseActive === true;
  const fin = finishFigure(d, state);
  const power = powerFigure(inp, leaseOpen);
  const target = targetFigure(d);
  const win = d.win;
  const wtxt = windowText(win, inp.tz);
  const end = win.endMs !== null ? hm(win.endMs, inp.tz) : null;
  const mode = inp.mode;
  const autoTag = mode === "Auto";
  const requestLine = inp.requestA !== null ? (autoTag ? T.aboutCurrentAuto(inp.requestA) : T.aboutCurrentManual(inp.requestA)) : null;

  let headline = "";
  let detail = "";
  let refusal: string | null = null;
  let pill: string = COPY.pill[state];

  switch (state) {
    case "planned": {
      const t = d.target ?? 0;
      if (inp.readiness === "ATTENDED_READY") {
        headline = T.plannedAttendedHeadline;
        detail = T.plannedAttendedDetail(t, end ?? "--:--", wtxt);
      } else {
        headline = T.plannedHeadline(t, end ?? "--:--");
        detail = T.plannedDetail(wtxt, d.targetWords, requestLine);
      }
      break;
    }
    case "planned_not_ready":
      headline = T.notReadyHeadline;
      detail = T.notReadyDetail(cl.notReady ?? []);
      break;
    case "charging": {
      headline = T.chargingHeadline(inp.socPct === null ? null : Math.round(inp.socPct), d.target !== null && d.target > 0 ? d.target : null);
      detail = d.sentence ?? T.chargingDetailFallback(inp.commandedA !== null && inp.commandedA >= 5 ? inp.commandedA : null, mode);
      break;
    }
    case "charging_no_charge": {
      headline = T.noChargeHeadline;
      let shows: string | null = null;
      if (inp.telemetry.fresh && inp.batteryW !== null) {
        const f = fmtKw(Math.abs(inp.batteryW));
        shows = `${f.n} ${f.unit}${inp.batteryW < 0 ? " going in" : inp.batteryW > 0 ? " coming out" : ""}`.trim();
      }
      detail = T.noChargeDetail(shows);
      break;
    }
    case "reduced": {
      const a = inp.commandedA !== null && inp.commandedA >= 5 ? inp.commandedA : null;
      headline = T.reducedHeadline(a);
      detail = T.reducedDetail;
      break;
    }
    case "held":
      headline = T.heldHeadline(heldUntilWords(cl.heldUntil ?? "generic"));
      detail = T.heldDetail;
      break;
    case "ending": {
      headline = T.endingHeadline;
      detail = safeSentence(inp.leaseStatus) ?? T.endingDetailFallback;
      break;
    }
    case "stopping":
      headline = T.stoppingHeadline;
      detail = T.stoppingDetail;
      break;
    case "target_reached":
      headline = T.reachedHeadline(d.ai ? d.ai.tgt : d.target ?? 0);
      detail = T.reachedDetail;
      break;
    case "window_over":
      headline = T.overHeadline(d.ai ? hm(d.ai.endS * 1000, inp.tz) : end ?? "--:--", inp.socPct === null ? null : Math.round(inp.socPct));
      detail = "";
      break;
    case "skipped":
      headline = T.skippedHeadline;
      detail = T.skippedDetail;
      break;
    case "held_off": {
      const name = cl.override ? (OVERRIDE_NAME[cl.override] ?? "An override") : "An override";
      headline = T.heldOffHeadline(name);
      detail = `${cl.override ? (OVERRIDE_DETAIL[cl.override] ?? "") : ""} ${T.heldOffTail}`.trim();
      break;
    }
    case "stopped": {
      headline = T.stoppedHeadline(plainStoppedReason(d, cl));
      detail = cl.stoppedWhy === "unreadable" ? T.latchUnreadableDetail : T.stoppedDetail;
      refusal = refusalWords(inp.lastReason);
      break;
    }
    case "fault":
      headline = T.faultHeadline;
      detail =
        cl.cause === "unconfirmed" ? T.faultDetail.unconfirmed
        : cl.cause === "untrusted" ? T.faultDetail.untrusted
        : cl.cause === "inverterLink" ? T.faultDetail.inverterLink
        : T.faultDetail.needsOwner;
      break;
    case "off":
      headline = T.offHeadline;
      detail = T.offDetail;
      break;
    case "no_plan":
      headline = T.noPlanHeadline;
      detail = cl.zeroTarget ? T.zeroTargetDetail : T.noPlanDetail;
      break;
    case "unknown":
      headline = T.unknownHeadline;
      detail = T.unknownDetail;
      break;
    case "needs_look": {
      const s = strip ? safeSentence(strip.headline) : null;
      headline = s ?? "ECCO needs a look.";
      const sd = strip ? safeSentence(strip.detail) : null;
      detail = sd ?? COPY.detailsGeek;
      break;
    }
  }
  if (state === "needs_look") pill = COPY.pill.needs_look;

  const chips: HeroChip[] = [];
  const cc = currentChip(d, state);
  if (cc) chips.push(cc);
  const pc = pointsChip(d, state);
  if (pc) chips.push(pc);
  if (win.known && win.endMs !== null && !QUIET.includes(state)) {
    chips.push({ text: win.startMs === null ? T.manualFinish(hm(win.endMs, inp.tz)) : F.chipWindow(hm(win.startMs, inp.tz), hm(win.endMs, inp.tz)), tone: "plain" });
  }
  const intentFollowed = inp.targetBasis === "INTENT_ACCEPTED" || inp.targetBasis === "INTENT_CLAMPED";
  if (inp.intentStatus === "VALID" && inp.intentTarget !== null && !intentFollowed && Math.round(inp.intentTarget) !== d.target && ["planned", "planned_not_ready", "charging", "reduced", "held", "skipped", "held_off"].includes(state)) {
    chips.push({ text: F.chipAdvice(Math.round(inp.intentTarget)), tone: "advice" });
  }

  const rail = railFor(d, state, fin);
  const gauge = gaugeFor(d, state, fin);
  const opensText = win.phase === "ahead" && win.opensMs !== null ? fmtDuration(Math.max(0, Math.round((win.opensMs - inp.nowMs) / 60000))).text : null;

  let tonight: TonightFigure;
  if (fin.eta?.kind === "on_track" && fin.etaHm) {
    tonight = { label: COPY.figure.finish, text: F.finishTilde(fin.etaHm), sub: d.target !== null && end ? `Expected to reach ${d.target} %. ${F.finishLine(end)}.` : COPY.finishSub.estimate, estimate: true, na: false };
  } else if (state === "planned" && wtxt) {
    tonight = { label: "Charging window", text: wtxt, sub: opensText ? F.chipOpens(opensText) : "Window is open", estimate: false, na: false };
  } else {
    tonight = { label: COPY.figure.finish, text: COPY.dashes, sub: fin.fig.sub, estimate: false, na: true };
  }

  const running = ["charging", "charging_no_charge", "reduced", "held", "ending"].includes(state);
  const loud = ["stopping", "stopped", "fault", "needs_look", "unknown"].includes(state);
  // K1 (F5): the Charging head reports CHARGING operations only (Gentle, Free Power). Dump to Grid is an export and has its own card: while only Dump to Grid runs, this head says no charging session
  // is running and the pill says Standby (it used to say "Dump to Grid is running." with a green RUNNING pill while Gentle and Free Power were idle)
  const masterHeadline = running || loud ? headline : inp.freePowerActive === true ? COPY.master.freePowerRunning : COPY.master.idle;
  const tonightHeadline =
    state === "charging" && d.target !== null && d.target > 0 ? T.tonightCharging(d.target)
    : state === "planned" && inp.readiness !== "ATTENDED_READY" && d.target !== null && end ? T.tonightPlanned(d.target, end)
    : headline;

  const masterPill =
    state === "held" ? COPY.master.pillHeld
    : running ? COPY.master.pillRunning
    : loud ? COPY.master.pillNeedsYou
    : inp.freePowerActive === true ? COPY.master.pillRunning
    // UI5 (owner item 7): "Ready" only when Gentle Charging really would start tonight (planned); the Free Power panel adds its own Ready in the master view. An override that holds tonight's
    // charge is Held, a charge that is not ready is Not ready, and nothing planned and nothing running is Standby: never Ready beside "Not ready." or while Gentle is off.
    : state === "planned" ? COPY.master.pillReady
    : state === "skipped" || state === "held_off" ? COPY.master.pillHeld
    : state === "planned_not_ready" ? COPY.master.pillNotReady
    : COPY.master.pillStandby;

  const why = buildWhy({ inp, ai: d.ai, aiRaw: d.aiRaw, state, sentence: d.sentence, target: d.target, win, openByAttention: ATTENTION_WORD[state] !== undefined, eta: fin.eta });
  const inUse = buildInUse({ inp, win, aiRaw: d.aiRaw, ai: d.ai, target: d.target, targetWords: d.targetWords, state, eta: fin.eta, etaHm: fin.etaHm, rate: why.rate });

  const model: HeroModel = {
    state,
    ladderRow: cl.row,
    severity: meta.severity,
    tone: meta.tone,
    live: meta.live,
    floor: false,
    pill,
    headline,
    detail,
    tonightHeadline,
    // while Gentle Charging is off the head says so and says what still happens, as far as it is true: the inverter charges in any time slot that has grid charging ticked (the Gentle page's `summary` stays the bare sentence)
    master: { headline: masterHeadline, sub: state === "off" ? `${T.offHeadline} ${T.offInverter}` : summaryLine(d, state), pill: masterPill, autoOpen: running || loud || inp.freePowerActive === true || inp.dumpActive === true },
    note: null,
    refusal,
    attentionWord: ATTENTION_WORD[state] ?? null,
    figures: { power, finish: fin.fig, target },
    cost: inUse.visible ? inUse.cost : null,
    inUse,
    chips,
    gauge,
    window: win,
    rail,
    meter: meterModel(inp),
    why: undefined as unknown as WhyModel,
    tonight,
    mode,
    src: d.src,
    planned: state === "planned" || state === "planned_not_ready",
    summary: summaryLine(d, state),
    eta: fin.eta,
    sentence: d.sentence,
    target: d.target,
  };
  model.why = why;
  // the package sentence is a statement of what is happening only in these states; in the others ("Ready: will charge ..." while stopped, skipped or
  // not ready) it would contradict the state, so the state's own words above stand alone
  if (!WHY_STATES.includes(state)) model.why = { ...model.why, visible: false, open: false };
  return model;
}

// ---------------------------------------------------------------------------------------------------------------------------------
// the public entry
// ---------------------------------------------------------------------------------------------------------------------------------

/** The hero model. `strip` is the status strip's own derivation over the same entities (the floor); null only in tests of the bare ladder. */
export function buildHero(inp: GentleInputs, strip: StripStatus | null): HeroModel {
  const d = deriveBase(inp);
  const cl = classify(d);
  let hero = compose(d, cl, strip);
  if (!strip) return hero;
  const stripSev = severityOf(strip.level);
  if (stripSev <= hero.severity) return hero;
  // the strip is more severe: never calmer than the strip
  if (stripSev >= 4) {
    const forced: Classified = strip.latched
      ? { row: null, state: "stopped", stoppedWhy: inp.latch === null ? "unreadable" : "open" }
      : { row: null, state: "fault", cause: strip.f4State === "UNCONFIRMED" ? "unconfirmed" : "needsOwner" };
    hero = compose(d, forced, strip);
  } else if (stripSev === 3) {
    hero = compose(d, strip.f4State === "PENDING" ? { row: null, state: "stopping" } : { row: null, state: "needs_look" }, strip);
  } else {
    // active or notice: keep the state, raise the severity, say the strip's own sentence
    hero = { ...hero, severity: stripSev as Severity, note: safeSentence(strip.headline) ?? COPY.detailsGeek, tone: hero.tone === "ok" || hero.tone === "neutral" ? (stripSev === 2 ? "warn" : "info") : hero.tone };
  }
  hero.floor = true;
  if (hero.severity < stripSev) hero.severity = stripSev as Severity;
  return hero;
}

export const severityOfHero = (h: HeroModel): number => h.severity;

// ---------------------------------------------------------------------------------------------------------------------------------
// the head of the master card: Gentle Charging, or a Free Power session that is running, scheduled or has failed
// ---------------------------------------------------------------------------------------------------------------------------------

/** How much each Gentle state deserves the head (higher wins). A stop in progress or a recovery stays above everything; a quiet Gentle (off, nothing planned, done) is the lowest. */
const GENTLE_WEIGHT: Readonly<Record<HeroState, number>> = {
  stopped: 90, fault: 90, stopping: 80, needs_look: 70, unknown: 60,
  charging: 50, charging_no_charge: 50, reduced: 50, held: 50, ending: 50,
  planned: 30, planned_not_ready: 25, skipped: 25, held_off: 25,
  off: 10, no_plan: 10, target_reached: 10, window_over: 10,
};

/**
 * How much each Free Power state deserves the head. A failed session beats Standby, Ready and the Gentle needs-a-look states, and loses only to a stop in progress or a recovery of Gentle's
 * own; a running one beats Gentle's tonight plan; an unreadable one beats Standby and a Gentle that is not ready or held, but never a Gentle that really would start (its Ready is true:
 * the body, which opens by itself, says that Free Power cannot be read); a scheduled one beats only a quiet Gentle. A tie keeps Gentle. An idle Free Power never takes the head.
 */
const SLOT_WEIGHT: Readonly<Record<SlotState, number>> = { needs_you: 75, running: 55, held: 52, stopped: 40, unknown: 28, planned: 20, idle: 0 };

/**
 * A session whose own flag is ON while it cannot be shown as running (its restore waits for the inverter, the inverter is busy with it, a reading is missing) weighs as much as a running one:
 * its settings may still be in force and grid charging may go on, so it must never read as "Nothing will start" or sink below a Gentle plan. An armed schedule whose start is held weighs as
 * much as a scheduled one: above a quiet Gentle, below every Gentle that has something to say (a true Ready included).
 */
const STILL_ON_WEIGHT = 55;
const ARMED_HOLD_WEIGHT = 20;
const slotWeight = (s: SlotStatus): number => (s.stillOn ? STILL_ON_WEIGHT : s.armedHold ? ARMED_HOLD_WEIGHT : SLOT_WEIGHT[s.state]);

/** What the master head shows. `source` says who speaks: Gentle Charging (as ever) or the Free Power session. */
export interface MasterHead {
  source: "gentle" | "free_power";
  /** The state the pill stands for: the hero state, or `free_power_<state>` while the Free Power session speaks. */
  state: string;
  headline: string;
  /** The line under the headline ("" for none). */
  sub: string;
  pill: string;
  tone: Tone;
  live: boolean;
}

/** A charge counts as measured only above 300 W into the battery (the same line the Gentle ladder draws). */
const MEASURED_MIN_W = 300;

/**
 * The words that go under a running Free Power head when the measured power does not agree with "charging": null (no reading or old telemetry) and a reading at or under 300 W are both said
 * in words. The figure in the head is the measured one or "--": a requested power is never put in its place. null when there is nothing to add.
 */
export function freePowerPowerNote(slot: SlotStatus | null, measuredW: number | null): string | null {
  if (slot === null || slot.state !== "running") return null;
  if (measuredW === null) return COPY.master.freePowerPowerNotReporting;
  return measuredW <= MEASURED_MIN_W ? COPY.master.freePowerNoCharge : null;
}

const STILL_ON_PILL = { pill: COPY.master.pillStillOn, tone: "warn" as Tone, live: false };

const SLOT_PILL: Readonly<Record<Exclude<SlotState, "idle">, { pill: string; tone: Tone; live: boolean }>> = {
  needs_you: { pill: COPY.master.pillNeedsYou, tone: "alert", live: false },
  running: { pill: COPY.master.pillRunning, tone: "gentle", live: true },
  held: { pill: COPY.master.pillHeld, tone: "warn", live: false },
  stopped: { pill: COPY.master.pillEnded, tone: "warn", live: false },
  unknown: { pill: COPY.master.pillUnavailable, tone: "warn", live: false },
  planned: { pill: COPY.master.pillScheduled, tone: "ok", live: false },
};

/**
 * Who speaks in the master head. Gentle Charging keeps it (headline, line and pill exactly as the hero says them, the pill word is then upgraded by the view as before) unless the Free
 * Power session is engaged and deserves it more (see the two weights). The Free Power head is the kit's own deck sentence; its measured power or "--" is in it, and a running session whose
 * measured power says no charge is said in the line under it. `measuredW` is the measured charging power (null: unreadable or old): the card never puts a requested number there.
 */
export function masterHead(hero: HeroModel, slot: SlotStatus | null, measuredW: number | null): MasterHead {
  const gentle: MasterHead = { source: "gentle", state: hero.state, headline: hero.master.headline, sub: hero.master.sub, pill: hero.master.pill, tone: hero.tone, live: hero.live };
  if (slot === null || !slot.engaged || slot.state === "idle") return gentle;
  if (slotWeight(slot) <= GENTLE_WEIGHT[hero.state]) return gentle;
  const look = slot.stillOn ? STILL_ON_PILL : SLOT_PILL[slot.state];
  return { source: "free_power", state: slot.stillOn ? "free_power_still_on" : `free_power_${slot.state}`, headline: slot.headline, sub: freePowerPowerNote(slot, measuredW) ?? "", pill: look.pill, tone: look.tone, live: look.live };
}
