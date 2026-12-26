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
import { clean } from "../../../ecco-design/src/text.ts";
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
 * Every first word the nightly start writes into its result (ecco_gentle_nightly.yaml): "STARTED - ...", "SKIPPED <CODE> - ...", "SKIPPED BY DESIGN <CODE> - ...", "GAVE UP for tonight - ...",
 * "FIX INPUT <CODE> - ...", "BLOCKED <CODE> - ..." and the pending "ASKED - ..." (the request is made, no answer yet). A text that starts with none of them is "other": it is never read as a start.
 */
export type ResultKind = "started" | "not_started" | "pending" | "other";
export interface ResultClass {
  kind: ResultKind;
  line: string;
  /** The reason code after the first word (NOT_READY, ALREADY_ACTIVE, ...), or null. Never printed. */
  code: string | null;
  /** True when the night was left alone on purpose or because something else already held the inverter: the inverter's own schedule is not shown to be what charged. */
  notBySchedule: boolean;
}

/** Reasons after which nothing shows that the inverter's own schedule did the charging: a session was already open, or an override of the owner's was on. */
const NOT_BY_SCHEDULE: ReadonlySet<string> = new Set(["ALREADY_ACTIVE", "SKIP_TONIGHT", "OVERRIDE_ACTIVE", "OVERRIDE_UNREADABLE"]);

/** What a reason code says in plain words, used only when the package's own sentence has a technical word the Production dashboards may not print. */
const CODE_WORDS: Readonly<Record<string, string>> = {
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

export function classifyResult(text: string): ResultClass {
  const t = clean(text, 250);
  const up = t.toUpperCase();
  const m = /^(?:SKIPPED BY DESIGN|SKIPPED|FIX INPUT|BLOCKED)\s+([A-Z0-9_]+)/.exec(up);
  const code = m && m[1] ? m[1] : null;
  const byDesign = up.startsWith("SKIPPED BY DESIGN");
  const notBySchedule = byDesign || (code !== null && NOT_BY_SCHEDULE.has(code));
  const why = (): string => {
    const k = t.indexOf(" - ");
    const own = thatNight(withoutCodes(k >= 0 ? t.slice(k + 3) : ""));
    const worded = productionWords(own);
    // a sentence that the Production word swap had to rewrite (a technical word in it) is replaced by the card's own plain sentence for the code, when there is one
    const rewritten = worded !== own && code !== null && CODE_WORDS[code] !== undefined;
    const usable = worded.length > 0 && !rewritten && productionViolations(worded).length === 0;
    const sentence = usable ? worded : code !== null && CODE_WORDS[code] ? (CODE_WORDS[code] as string) : "";
    if (sentence === "") return "";
    const cut = clean(sentence, 160).replace(/[.]*$/, ".");
    return cut.charAt(0).toUpperCase() + cut.slice(1);
  };
  const skipped = (): ResultClass => {
    const w = why();
    return { kind: "not_started", line: w === "" ? COPY.morning.resultSkippedNoWhy : fill(COPY.morning.resultSkipped, { why: w }), code, notBySchedule };
  };
  if (up.startsWith("STARTED")) return { kind: "started", line: COPY.morning.resultStarted, code: null, notBySchedule: false };
  if (up.startsWith("ASKED")) return { kind: "pending", line: COPY.morning.resultAsked, code: null, notBySchedule: false };
  if (up.startsWith("SKIPPED") || up.startsWith("BLOCKED") || up.startsWith("FIX") || up.startsWith("GAVE UP")) return skipped();
  return { kind: "other", line: fill(COPY.morning.resultOther, { text: clean(t, 160) }), code: null, notBySchedule: false };
}

/**
 * The window the nightly start last attempted: its start as epoch seconds, read as the local time of the window. Null when it is not a number. `recent` is true only when that
 * start falls in LAST NIGHT: from 18:00 the evening before to 08:00 this morning (the night under way, when it is not yet 08:00). A start from the night before that, or from a
 * daytime window, is not last night's, so a night with no attempt is never told with the previous night's result. `later` is true when the attempt is for a window that began after
 * last night ended (a daytime or evening window of today, already begun): the record then belongs to that window and last night's result is gone. `ageMin` is the whole minutes
 * since that window began (null while it has not begun): the pending text ASKED is an attempt under way only while an answer can still arrive (see ASK_ANSWER_WITHIN_MIN).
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
  const askedUnderWay = recent && cls !== null && cls.kind === "pending" && attempt !== null && attempt.ageMin !== null && attempt.ageMin <= ASK_ANSWER_WITHIN_MIN;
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
  } else if (cls && recent && cls.kind === "not_started") {
    // the inverter's own schedule is named only when ECCO's result is a plain "not started": a session that was already open, or an override of the owner's, is not shown to be the schedule
    headline = T.headlineNotStarted;
    who = cls.notBySchedule ? unknown : { kind: "inverter", word: T.whoWords.inverter };
  } else if (cls && recent && cls.kind === "pending") {
    // ECCO's request is recorded but its answer is not: nothing says the charge was started, or not. Inside the answer time it is an attempt under way, after it no answer came.
    headline = askedUnderWay ? T.headlineAskedNow : T.headlineAsked;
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
    resultLine: cls && recent ? (askedUnderWay ? T.resultAskedNow : cls.line) : null,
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

