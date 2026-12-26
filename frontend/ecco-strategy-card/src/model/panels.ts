// Three read-only panels of the card, each built ONLY from sensors that exist now (pure; no call, no storage, no clock but the injected one):
//   solar    "Solar trust": today's solar made so far against its forecast, tomorrow's one figure, the forecast accuracy record when ECCO publishes one,
//            the data quality and the confidence. Advice only.
//   morning  "Morning report": what last night looked like: the nightly start's last result, who controlled the charge, the battery level, and the grid and
//            battery energy counted since midnight (said so, never passed off as the whole night).
//   road     "Road to everyday use": for each feature (Gentle Charging, Free Power, Dump to Grid, Solar Intelligence) what it does NOW (read from live sensors),
//            plus the proof and the next step the owner's team wrote down in the dashboard configuration. The written lines are labelled as recorded, never
//            as measured, and no gate or automation reads them.
// EXTENSION POINT (energy plan): the read-only energy plan panel does not exist yet because its plan sensors do not. When they do, a new builder goes beside these
// three, takes the same inputs (states, cfg, the day models) and returns its own model; the card adds one view name and one case in view/panels.ts. Until then this
// file names no plan sensor and the card draws no plan.
import { known, notAvailable } from "../../../ecco-design/src/honest.ts";
import { readEntity, readNumber } from "../../../ecco-design/src/read.ts";
import type { States } from "../../../ecco-design/src/types.ts";
import { COPY, fill } from "../copy.ts";
import type { RoadFeature, StrategyConfig } from "../config.ts";
import { ROAD_FEATURES } from "../config.ts";
import type { GentleStartRead, Sources } from "./actions.ts";
import type { AdviceState } from "./state.ts";
import { tile } from "./energy.ts";
import type { Tile } from "./energy.ts";
import type { AutoInputsRead } from "./autoInputs.ts";
import { MAX_TEXT, clean } from "../../../ecco-design/src/text.ts";
import { productionViolations, productionWords } from "../../../ecco-design/src/wording.ts";
import { DAY_MIN, absMinute, dayLabel, dayNumber, fmtClock, localDateKey, localStamp } from "./time.ts";

// ---- Solar trust ----------------------------------------------------------------------------------------------------------------------------

export interface SolarTrustModel {
  eyebrow: string;
  headline: string;
  tiles: Tile[];
  /** The three small facts under the tiles: Intelligence's state, the data quality and the time of the last result (already printed words). */
  facts: { label: string; value: string }[];
}

export interface SolarTrustInput {
  states: States;
  cfg: StrategyConfig;
  todayKey: string;
  todayTiles: readonly Tile[];
  tomorrowTiles: readonly Tile[];
  solar: { kind: "corrected" | "uncorrected" | "none"; kwh: number | null } | null;
  confidenceWord: string;
  status: { intelligence: string; quality: string; updated: string };
}

export function buildSolarTrust(i: SolarTrustInput): SolarTrustModel {
  const T = COPY.solarTrust;
  const e = i.cfg.entities;
  const tiles: Tile[] = [];
  const soFar = i.todayTiles.find((t) => t.key === "solar");
  if (soFar) tiles.push({ ...soFar, label: T.todaySoFar });
  // today's forecast, the weather services' figure for the whole day (never the corrected one: Intelligence corrects tomorrow only)
  if (!e.solar_today) tiles.push(tile("forecast-today", T.todayForecast, "solar", "forecast", notAvailable(T.todayForecastNotSetUp), ""));
  else {
    const v = readNumber(i.states, e.solar_today);
    tiles.push(v !== null && v >= 0 ? tile("forecast-today", T.todayForecast, "solar", "forecast", known(v.toFixed(1), "kWh"), T.todayForecastSub) : tile("forecast-today", T.todayForecast, "solar", "forecast", notAvailable(T.todayForecastNone), ""));
  }
  const tmw = i.tomorrowTiles.find((t) => t.key === "solar");
  if (tmw) tiles.push({ ...tmw, label: `${T.tomorrow}: ${tmw.label}` });
  // how good the advice has been: only a record ECCO publishes. Nothing is worked out here and nothing is assumed.
  if (!e.solar_accuracy) tiles.push(tile("accuracy", T.accuracy, "solar", null, notAvailable(T.accuracyNone), ""));
  else {
    const v = readNumber(i.states, e.solar_accuracy);
    // configured means ECCO publishes a record: a figure that cannot be read is said to be unreadable, never shown as a good score
    tiles.push(v !== null && v >= 0 && v <= 100 ? tile("accuracy", T.accuracy, "solar", "reported", known(String(Math.round(v)), "%"), T.accuracySub) : tile("accuracy", T.accuracy, "solar", null, notAvailable(T.accuracyUnreadable), ""));
  }
  // the correction ECCO applies to the weather services' figure, as the share it counts on: a factor outside 0 to 1 is not a share and is not shown
  if (e.solar_dampening) {
    const f = readNumber(i.states, e.solar_dampening);
    tiles.push(f !== null && f >= 0 && f <= 1 ? tile("dampening", T.dampening, "solar", "reported", known(String(Math.round(f * 100)), "%"), T.dampeningSub) : tile("dampening", T.dampening, "solar", null, notAvailable(T.dampeningUnreadable), ""));
  }
  const s = i.solar;
  let headline: string = T.headlineNone;
  if (s && s.kind === "corrected" && s.kwh !== null) headline = fill(T.headlineCorrected, { x: s.kwh.toFixed(1) });
  else if (s && s.kind === "uncorrected" && s.kwh !== null) headline = fill(T.headlineUncorrected, { x: s.kwh.toFixed(1) });
  return {
    eyebrow: fill(T.eyebrow, { date: dayLabel(i.todayKey) }),
    headline,
    tiles,
    facts: [
      { label: T.confidence, value: i.confidenceWord },
      { label: T.intelligence, value: i.status.intelligence },
      { label: T.quality, value: i.status.quality },
      { label: "", value: i.status.updated },
    ].filter((f) => f.value !== ""),
  };
}

// ---- Morning report -------------------------------------------------------------------------------------------------------------------------

export type MorningWho = "ecco" | "inverter" | "unknown";

export interface MorningModel {
  eyebrow: string;
  headline: string;
  who: { kind: MorningWho; word: string };
  /** The last result sentence in plain words, or null when none is recorded or readable. */
  resultLine: string | null;
  tiles: Tile[];
  note: string;
}

export interface MorningInput {
  states: States;
  cfg: StrategyConfig;
  nowMs: number;
  tz: string;
  todayKey: string;
  auto: AutoInputsRead;
  gentleRunning: boolean;
}

/**
 * Every first word the nightly start writes into its result (ecco_gentle_nightly.yaml):
 *   "STARTED - ..." (started), "SKIPPED <CODE> - ...", "SKIPPED BY DESIGN <CODE> - ...", "GAVE UP for tonight - ...", "FIX INPUT <CODE> - ...", "BLOCKED <CODE> - ..." (not started),
 *   "ASKED hh:mm - ..." (the start is being checked, nothing is asked yet), "REQUESTING hh:mm - ..." (the request is made, no answer yet), "WAITING hh:mm - ... (REASON) ..." (the first try ended
 *   with a refusal, or with START_FAILED which is a start that was not confirmed; one more try follows) (all three pending), and the outcome of a night that ran: "FINISHED hh:mm - ...", "ENDED hh:mm - ...", "ENDED EARLY hh:mm - ...", "ENDED NOT SEEN hh:mm - ..." (ended).
 * "not_confirmed" is a result after which nobody can say that nothing was started: the package's own words say the start was interrupted, did not complete, or was refused for a reason it could not read.
 * A text that starts with none of them is "other": it is never read as a start.
 */
export type ResultKind = "started" | "ended" | "not_started" | "not_confirmed" | "pending" | "other";
/** The three pending texts: the start is still being checked, the request was made, the first request was refused and one more try follows. */
export type PendingStage = "checking" | "asked" | "retry";
export interface ResultClass {
  kind: ResultKind;
  line: string;
  /** The reason code after the first word (NOT_READY, ALREADY_ACTIVE, ...), or in brackets after GAVE UP or WAITING, or null. Never printed. */
  code: string | null;
  /** True when the night was left alone on purpose or because something else already held the inverter: the inverter's own schedule is not shown to be what charged. */
  notBySchedule: boolean;
  /** For a pending text, which one; null otherwise. */
  stage: PendingStage | null;
}

/** Reasons after which nothing shows that the inverter's own schedule did the charging: a session was already open, or an override of the owner's was on. */
export const NOT_BY_SCHEDULE: ReadonlySet<string> = new Set(["ALREADY_ACTIVE", "SKIP_TONIGHT", "OVERRIDE_ACTIVE", "OVERRIDE_UNREADABLE"]);

/**
 * Reasons after which the card never says "did not start" and never names the inverter's schedule, because the start may have been made: Home Assistant stopped during it (INTERRUPTED),
 * the start did not complete and the package itself says it cannot tell that nothing changed (START_FAILED), or the answer to the request could not be read (UNKNOWN).
 */
export const NOT_CONFIRMED: ReadonlySet<string> = new Set(["INTERRUPTED", "START_FAILED", "UNKNOWN"]);

/** Reasons whose package sentence is long or says less than the card must: the card's own sentence is always used. */
const OWN_SENTENCE: ReadonlySet<string> = new Set(["START_FAILED", "UNKNOWN"]);

/** What a reason code says in plain words, used only when the package's own sentence has a technical word the Production dashboards may not print. */
const CODE_WORDS: Readonly<Record<string, string>> = {
  INTERRUPTED: "Home Assistant stopped while the start was being checked or requested. Look at the Gentle status.",
  START_FAILED: "The start did not complete, and ECCO cannot say that nothing changed. Look at the inverter display and the Gentle status.",
  UNKNOWN: "The answer to the request could not be read. Look at the inverter display and the Gentle status.",
  WINDOW_UNAVAILABLE: "The charging window could not be worked out.",
  MISSED: "The start time passed before Home Assistant had started.",
  CLOCK_CHANGE: "The window spans a clock change.",
  AUTOMATION_DISABLED: "Gentle automation was switched off.",
  RECOVERY_LATCH: "A recovery was waiting to be cleared, or its state could not be read.",
  TIME_NOT_TRUSTED: "The clock was not trusted yet.",
  NOT_READY: "Gentle was not ready.",
  SKIP_TONIGHT: "You had chosen to skip tonight.",
  OVERRIDE_ACTIVE: "One of your overrides was on.",
  OVERRIDE_UNREADABLE: "The override records could not be read.",
  ALREADY_ACTIVE: "A charge session was already open.",
  TARGET_INVALID: "The charge target was not a usable number.",
  START_SCRIPT_UNAVAILABLE: "The start routine was not available.",
};

/** A reason sentence without the reason codes the package prints in brackets (and without a bracket that the 250 character limit cut off). */
function withoutCodes(body: string): string {
  return body
    .replace(/\s*\([^()]*\b(?:[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+|[A-Z]{4,})\b[^()]*\)/g, "")
    .replace(/\s*\([^()]*$/, "")
    .replace(/\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b/g, "")
    .replace(/\s*\(\s*\)/g, "")
    .replace(/\s+([,;.])/g, "$1")
    .replace(/\s+/g, " ")
    .trim();
}

/** The package words its sentences for the night they are written in ("tonight's Gentle charge"); the report is read the next morning, so they say "that night's". */
const thatNight = (t: string): string => t.replace(/\b([Tt])onight(?:'s)?(?= Gentle charge)/g, (_m: string, c: string) => `${c === "T" ? "That" : "that"} night's`);

/**
 * A sentence shortened to at most `max` characters (the full stop included) at the last whole sentence, else the last whole clause, else the last whole word: never inside a word, never with
 * a bracket left open, and always ending in one full stop. Text that already fits is only given its full stop. The cut keeps at least 20 characters when it can; a text with no space at all
 * is cut hard. Bounded: it reads each character a fixed number of times.
 */
export function fitText(text: string, max: number): string {
  const t = String(text).replace(/\s+/g, " ").trim();
  const body = t.replace(/[\s;:,.]+$/, "");
  if (body === "" || max < 2) return "";
  if (body.length + 1 <= max) return `${body}.`;
  // a boundary character at index i is replaced by the full stop, so i + 1 characters are left: i <= max - 1; it counts when a space follows it
  const last = (marks: string, from: number): number => {
    for (let i = Math.min(max - 1, body.length - 1); i >= from; i -= 1) if (marks.includes(body.charAt(i)) && body.charAt(i + 1) === " ") return i;
    return -1;
  };
  let cut = last(".", 20);
  if (cut < 0) cut = last(";:,", 20);
  if (cut < 0) for (let i = Math.min(max - 1, body.length - 1); i >= 1; i -= 1) if (body.charAt(i) === " ") { cut = i; break; }
  let out = cut > 0 ? body.slice(0, cut) : body.slice(0, max - 1);
  // a bracket the cut left open goes with the text that followed it
  while ((out.match(/\(/g) ?? []).length > (out.match(/\)/g) ?? []).length) {
    const open = out.lastIndexOf("(");
    out = open > 0 ? out.slice(0, open) : "";
    if (out === "") break;
  }
  out = out.replace(/[\s;:,.]+$/, "");
  return out === "" ? "" : `${out}.`;
}

const capital = (s: string): string => (s === "" ? s : s.charAt(0).toUpperCase() + s.slice(1));

/** How much of a line is left for {why} after the card's own words around it. */
const roomFor = (template: string): number => MAX_TEXT - (template.length - "{why}".length);

const ENDED_RE = /^(?:FINISHED|ENDED(?: EARLY| NOT SEEN)?)\b/;

export function classifyResult(text: string): ResultClass {
  const t = clean(text, 250);
  const up = t.toUpperCase();
  const m = /^(?:SKIPPED BY DESIGN|SKIPPED|FIX INPUT|BLOCKED)\s+([A-Z0-9_]+)/.exec(up);
  const gaveUp = up.startsWith("GAVE UP");
  const waiting = up.startsWith("WAITING");
  // GAVE UP and WAITING name their reason in brackets: "the request was refused (R_BUS_BUSY) and one retry ..." (the text has at most 250 characters, so the scan is bounded).
  // A text can name two reasons (the first try and the retry): then a reason after which the start is not confirmed wins over a refusal, so that the card never tells a start that
  // may have been made as a plain refusal and never names the inverter's schedule for it (DASH-R3F-2: the first try refused, the retry ended START_FAILED).
  const bracketCodes: string[] = [];
  if (gaveUp || waiting) for (const b of up.matchAll(/\(([A-Z][A-Z0-9_]*)\)/g)) if (b[1]) bracketCodes.push(b[1]);
  const bracketCode = bracketCodes.find((c) => NOT_CONFIRMED.has(c)) ?? bracketCodes[0] ?? null;
  const code = m && m[1] ? m[1] : bracketCode;
  const byDesign = up.startsWith("SKIPPED BY DESIGN");
  const notBySchedule = byDesign || (code !== null && NOT_BY_SCHEDULE.has(code));
  // the package's own words say the start was not confirmed (a GAVE UP after a start that did not complete): never "did not start"
  const notConfirmed = (code !== null && NOT_CONFIRMED.has(code)) || (gaveUp && /\bNOT CONFIRMED\b/.test(up));
  const sentenceAfterDash = (): string => {
    const k = t.indexOf(" - ");
    return thatNight(withoutCodes(k >= 0 ? t.slice(k + 3) : ""));
  };
  const why = (room: number): string => {
    const own = sentenceAfterDash();
    const worded = productionWords(own);
    const card = code !== null ? CODE_WORDS[code] : undefined;
    // a sentence that the Production word swap had to rewrite (a technical word in it) is replaced by the card's own plain sentence for the code, when there is one
    const rewritten = worded !== own && card !== undefined;
    const fitted = fitText(worded, room);
    const usable = fitted !== "" && !rewritten && !(code !== null && OWN_SENTENCE.has(code)) && productionViolations(fitted).length === 0;
    const sentence = usable ? fitted : card !== undefined ? fitText(card, room) : "";
    return capital(sentence);
  };
  const skipped = (): ResultClass => {
    if (notConfirmed) {
      const w = why(roomFor(COPY.morning.resultNotConfirmed));
      return { kind: "not_confirmed", line: w === "" ? COPY.morning.resultNotConfirmedNoWhy : fill(COPY.morning.resultNotConfirmed, { why: w }), code, notBySchedule: false, stage: null };
    }
    const w = why(roomFor(COPY.morning.resultSkipped));
    return { kind: "not_started", line: w === "" ? COPY.morning.resultSkippedNoWhy : fill(COPY.morning.resultSkipped, { why: w }), code, notBySchedule, stage: null };
  };
  const pending = (stage: PendingStage): ResultClass => {
    const line = stage === "checking" ? COPY.morning.resultCheckingLate : stage === "asked" ? COPY.morning.resultAsked : COPY.morning.resultRetry;
    // only the wait for the second try names a reason (the reason of the first try); the card reads it to tell a refusal from a start that was not confirmed (DASH-R3F-1)
    return { kind: "pending", line, code: stage === "retry" ? code : null, notBySchedule: false, stage };
  };
  if (up.startsWith("STARTED")) return { kind: "started", line: COPY.morning.resultStarted, code: null, notBySchedule: false, stage: null };
  if (ENDED_RE.test(up)) {
    // the outcome of a night that ran is the package's own plain report ("the battery reached its target ... your inverter settings were put back"): the clock and the first word are dropped
    const fitted = fitText(productionWords(sentenceAfterDash()), MAX_TEXT);
    const line = fitted !== "" && productionViolations(fitted).length === 0 ? capital(fitted) : COPY.morning.resultEndedNoText;
    return { kind: "ended", line, code: null, notBySchedule: false, stage: null };
  }
  // the pending texts of the nightly start: the check (ASKED), the request (REQUESTING) and the wait for the second try (WAITING). None of them is a start, and none is printed as it is.
  if (up.startsWith("ASKED")) return pending("checking");
  if (up.startsWith("REQUESTING")) return pending("asked");
  if (waiting) return pending("retry");
  if (up.startsWith("SKIPPED") || up.startsWith("BLOCKED") || up.startsWith("FIX") || gaveUp) return skipped();
  return { kind: "other", line: fill(COPY.morning.resultOther, { text: clean(t, 160) }), code: null, notBySchedule: false, stage: null };
}

/**
 * The window the nightly start last attempted: its start as epoch seconds, read as the local time of the window. Null when it is not a number. `recent` is true only when that
 * start falls in LAST NIGHT: from 18:00 the evening before to 08:00 this morning (the night under way, when it is not yet 08:00). A start from the night before that, or from a
 * daytime window, is not last night's, so a night with no attempt is never told with the previous night's result. `later` is true when the attempt is for a window that began after
 * last night ended (a daytime or evening window of today, already begun): the record then belongs to that window and last night's result is gone. `ageMin` is the whole minutes
 * since that window began (null while it has not begun): a pending text (ASKED, REQUESTING, WAITING) is an attempt under way only while an answer can still arrive (see ASK_ANSWER_WITHIN_MIN).
 */
export function attemptedWindow(text: string | null, nowMs: number, tz: string): { clock: string; recent: boolean; later: boolean; ageMin: number | null } | null {
  if (text === null) return null;
  const t = text.trim();
  if (!/^\d{9,11}$/.test(t)) return null;
  const ms = Number(t) * 1000;
  if (!Number.isFinite(ms)) return null;
  const dn = dayNumber(localDateKey(nowMs, tz));
  const at = localStamp(ms, tz);
  const abs = absMinute(at.key, at.minute);
  const recent = dn !== null && abs !== null && abs >= (dn - 1) * DAY_MIN + 18 * 60 && abs < dn * DAY_MIN + 8 * 60 && ms <= nowMs;
  const later = dn !== null && abs !== null && abs >= dn * DAY_MIN + 8 * 60 && ms <= nowMs;
  return { clock: fmtClock(ms, tz), recent, later, ageMin: ms <= nowMs ? Math.floor((nowMs - ms) / 60000) : null };
}

/**
 * How long after its window began an attempt can still be waiting for its answer, in minutes. The nightly start asks at the window start plus the owner's start delay (the package
 * accepts 0 to 60 minutes) and its own run, with the one retry, is over 660 seconds (11 minutes) after the due time: 71 minutes, and a margin to 75. Display only: this decides
 * whether the card says "waiting" or "no answer recorded"; it never starts, stops or changes anything, and the package keeps its own bounds.
 */
export const ASK_ANSWER_WITHIN_MIN = 75;

export function buildMorning(i: MorningInput): MorningModel {
  const T = COPY.morning;
  const e = i.cfg.entities;
  const tiles: Tile[] = [];
  const resultRead = e.nightly_last_result ? readEntity(i.states, e.nightly_last_result) : null;
  const attemptRead = e.nightly_last_attempt ? readEntity(i.states, e.nightly_last_attempt) : null;
  const resultText = resultRead && resultRead.status === "ok" ? (resultRead.state as string) : null;
  const attempt = attemptRead && attemptRead.status === "ok" ? attemptedWindow(attemptRead.state, i.nowMs, i.tz) : null;
  const cls = resultText !== null && resultText.trim() !== "" ? classifyResult(resultText) : null;
  // "last night" is claimed only from a window that was attempted in last night (18:00 the evening before to 08:00 this morning): an older result never reads as last night's
  const recent = attempt !== null && attempt.recent;
  const pendingUnderWay = recent && cls !== null && cls.kind === "pending" && attempt !== null && attempt.ageMin !== null && attempt.ageMin <= ASK_ANSWER_WITHIN_MIN;
  // a pending text is told in the words of its own step: the check (nothing is asked yet), the request (asked, no answer) or the wait for the second try; under way or past the answer time
  // the wait for the second try is told as a refusal only when the first try was refused; a first try that ended START_FAILED was never confirmed either way (DASH-R3F-1), and nobody is named
  const retryNotConfirmed = cls !== null && cls.kind === "pending" && cls.stage === "retry" && cls.code !== null && NOT_CONFIRMED.has(cls.code);
  const pendingWords = (stage: PendingStage | null, underWay: boolean): { headline: string; line: string } => {
    if (stage === "checking") return underWay ? { headline: T.headlineChecking, line: T.resultChecking } : { headline: T.headlineCheckingLate, line: T.resultCheckingLate };
    if (stage === "retry" && retryNotConfirmed) return underWay ? { headline: T.headlineRetryNotConfirmedNow, line: T.resultRetryNotConfirmedNow } : { headline: T.headlineRetryNotConfirmed, line: T.resultRetryNotConfirmed };
    if (stage === "retry") return underWay ? { headline: T.headlineRetryNow, line: T.resultRetryNow } : { headline: T.headlineRetry, line: T.resultRetry };
    return underWay ? { headline: T.headlineAskedNow, line: T.resultAskedNow } : { headline: T.headlineAsked, line: T.resultAsked };
  };
  const pendingSaid = cls !== null && cls.kind === "pending" ? pendingWords(cls.stage, pendingUnderWay) : null;
  const unreadableRead = (r: ReturnType<typeof readEntity> | null): boolean => r !== null && r.status !== "ok" && r.status !== "empty";
  const unknown: MorningModel["who"] = { kind: "unknown", word: T.whoWords.unknown };
  let headline: string;
  let who: MorningModel["who"];
  if (!e.nightly_last_result || !e.nightly_last_attempt) {
    headline = T.headlineNotSetUp;
    who = unknown;
  } else if (unreadableRead(resultRead) || unreadableRead(attemptRead) || (attemptRead !== null && attemptRead.status === "ok" && attempt === null)) {
    headline = T.headlineUnreadable;
    who = unknown;
  } else if (i.gentleRunning) {
    headline = T.headlineRunning;
    who = cls && cls.kind === "started" && recent ? { kind: "ecco", word: T.whoWords.ecco } : unknown;
  } else if (cls && recent && cls.kind === "started") {
    headline = T.headlineRan;
    who = { kind: "ecco", word: T.whoWords.ecco };
  } else if (cls && recent && cls.kind === "ended") {
    // a night that ran and ended (the package's own report): the charge was a Gentle charge, which is ECCO's; the package does not say who pressed start, so the card does not say "started it"
    headline = T.headlineEnded;
    who = { kind: "ecco", word: T.whoWords.eccoCharge };
  } else if (cls && recent && cls.kind === "not_started") {
    // the inverter's own schedule is named only when ECCO's result is a plain "not started": a session that was already open, or an override of the owner's, is not shown to be the schedule
    headline = T.headlineNotStarted;
    who = cls.notBySchedule ? unknown : { kind: "inverter", word: T.whoWords.inverter };
  } else if (cls && recent && cls.kind === "not_confirmed") {
    // the start was interrupted, did not complete or could not be read back: nothing is said to have been left alone, and nobody is named
    headline = T.headlineNotConfirmed;
    who = unknown;
  } else if (cls && recent && pendingSaid !== null) {
    // ECCO's step is recorded but its answer is not: nothing says the charge was started, or not. Inside the answer time it is an attempt under way, after it no answer came.
    headline = pendingSaid.headline;
    who = unknown;
  } else if (cls && recent) {
    headline = T.headlineUnreadable;
    who = unknown;
  } else if (attempt && attempt.later) {
    // a window that began after last night ended has replaced the record: last night's result is not kept
    headline = T.headlineReplaced;
    who = unknown;
  } else {
    // no attempt is recorded for last night: nothing shows who charged
    headline = T.headlineNoRecord;
    who = unknown;
  }
  // the window ECCO last looked at, only when it is recent
  if (attempt && attempt.recent) tiles.push(tile("window", T.window, "gentle", null, known(attempt.clock), T.windowSub));
  // the battery and the Gentle target, from the Gentle working figures
  if (i.auto.ok && i.auto.levelPct !== null && i.auto.levelPct >= 0 && i.auto.levelPct <= 100) {
    tiles.push(tile("battery", T.batteryNow, "battery", "measured", known(String(Math.round(i.auto.levelPct)), "%"), i.auto.targetPct !== null ? `${T.batteryTarget} ${Math.round(i.auto.targetPct)} %.` : ""));
  } else tiles.push(tile("battery", T.batteryNow, "battery", "measured", notAvailable(i.auto.ok ? COPY.tiles.notSetUp : i.auto.reason), ""));
  for (const [key, label, id, accent] of [["bought", T.bought, e.energy_grid_import_today, "import"], ["charged", T.charged, e.energy_battery_charge_today, "battery"]] as const) {
    if (!id) {
      tiles.push(tile(key, label, accent, "measured", notAvailable(COPY.tiles.notSetUp), ""));
      continue;
    }
    const v = readNumber(i.states, id);
    tiles.push(tile(key, label, accent, "measured", v !== null && v >= 0 ? known(v.toFixed(1), "kWh") : notAvailable(`${label} cannot be read right now.`), T.sinceMidnight));
  }
  return {
    eyebrow: fill(T.eyebrow, { date: dayLabel(i.todayKey) }),
    headline,
    who,
    resultLine: cls && recent ? (pendingSaid !== null ? pendingSaid.line : cls.line) : null,
    tiles,
    note: T.sinceMidnightNote,
  };
}

// ---- Road to everyday use -------------------------------------------------------------------------------------------------------------------

export interface RoadRow {
  feature: RoadFeature;
  name: string;
  /** What the feature does now, read from live sensors. */
  now: string;
  nowTone: "ok" | "warn" | "neutral";
  proof: string | null;
  next: string | null;
}

export interface RoadModel {
  eyebrow: string;
  intro: string;
  rows: RoadRow[];
  note: string;
}

export interface RoadInput {
  cfg: StrategyConfig;
  src: Sources;
  advice: AdviceState["state"];
  gentleStart: GentleStartRead;
  gentleRunning: boolean;
}

/** What Gentle Charging does now, in the words of its own settings: "pending" and "attended_pending" are only a check at the opening, never a promise that it starts. */
export function gentleNow(i: RoadInput): { text: string; tone: RoadRow["nowTone"] } {
  const G = COPY.road.gentle;
  if (i.src.running.unreadable.includes("gentle")) return { text: G.unknown, tone: "warn" };
  if (i.gentleRunning) return { text: G.running, tone: "ok" };
  const s = i.gentleStart;
  if (s.who === "ecco") {
    const word = s.why === "attended" ? G.attended : s.why === "attended_pending" ? G.attendedPending : s.why === "pending" ? G.pending : G.ecco;
    return { text: word, tone: "ok" };
  }
  if (s.who === "you") return { text: G.needsYou, tone: "warn" };
  if (s.who === "inverter") return { text: G.inverter, tone: "neutral" };
  return { text: G.unknown, tone: "warn" };
}

function sessionNow(i: RoadInput, kind: "free_power" | "dump"): { text: string; tone: RoadRow["nowTone"] } {
  const S = COPY.road.session;
  const read = kind === "free_power" ? i.src.free : i.src.dump;
  if (i.src.running.unreadable.includes(kind) || !read.readable) return { text: S.unknown, tone: "warn" };
  if (i.src.running.on.includes(kind)) return { text: S.running, tone: "ok" };
  if (read.event) return { text: S.armed, tone: "ok" };
  return { text: S.idle, tone: "neutral" };
}

function solarNow(i: RoadInput): { text: string; tone: RoadRow["nowTone"] } {
  const S = COPY.road.solar;
  switch (i.advice) {
    case "planned":
    case "idle": return { text: `${S.ok} ${S.adviceOnly}`, tone: "ok" };
    case "paused": return { text: `${S.paused} ${S.adviceOnly}`, tone: "neutral" };
    case "stale": return { text: `${S.stale} ${S.adviceOnly}`, tone: "warn" };
    case "blocked": return { text: `${S.blocked} ${S.adviceOnly}`, tone: "warn" };
    case "nodata": return { text: `${S.nodata} ${S.adviceOnly}`, tone: "neutral" };
    default: return { text: S.unknown, tone: "warn" };
  }
}

export function buildRoad(i: RoadInput): RoadModel {
  const T = COPY.road;
  const now: Record<RoadFeature, { text: string; tone: RoadRow["nowTone"] }> = {
    gentle: gentleNow(i),
    free_power: sessionNow(i, "free_power"),
    dump: sessionNow(i, "dump"),
    solar: solarNow(i),
  };
  const rows: RoadRow[] = ROAD_FEATURES.map((f) => ({
    feature: f,
    name: T.feature[f],
    now: now[f].text,
    nowTone: now[f].tone,
    proof: i.cfg.road[f].proof,
    next: i.cfg.road[f].next,
  }));
  return { eyebrow: T.eyebrow, intro: T.intro, rows, note: T.recordedNote };
}

