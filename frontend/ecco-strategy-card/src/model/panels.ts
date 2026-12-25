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
import { readEntity, readNumber, readText } from "../../../ecco-design/src/read.ts";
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

/** The nightly start writes "STARTED - ...", "SKIPPED <CODE> - ...", "SKIPPED BY DESIGN ...", "FIX INPUT ..." or "BLOCKED ...". Its own sentence follows " - " and is already plain. */
export function classifyResult(text: string): { kind: "started" | "not_started" | "other"; line: string } {
  const t = clean(text, 250);
  const up = t.toUpperCase();
  const why = (): string => {
    const k = t.indexOf(" - ");
    const body = k >= 0 ? t.slice(k + 3) : t;
    return clean(body, 160).replace(/[.]*$/, ".");
  };
  if (up.startsWith("STARTED")) return { kind: "started", line: COPY.morning.resultStarted };
  if (up.startsWith("SKIPPED") || up.startsWith("BLOCKED") || up.startsWith("FIX")) return { kind: "not_started", line: fill(COPY.morning.resultSkipped, { why: why() }) };
  return { kind: "other", line: fill(COPY.morning.resultOther, { text: clean(t, 160) }) };
}

/**
 * The window the nightly start last attempted: its start as epoch seconds, read as the local time of the window. Null when it is not a number. `recent` is true only when that
 * start falls in LAST NIGHT: from 18:00 the evening before to 08:00 this morning (the night under way, when it is not yet 08:00). A start from the night before that, or from a
 * daytime window, is not last night's, so a night with no attempt is never told with the previous night's result.
 */
export function attemptedWindow(text: string | null, nowMs: number, tz: string): { clock: string; recent: boolean } | null {
  if (text === null) return null;
  const t = text.trim();
  if (!/^\d{9,11}$/.test(t)) return null;
  const ms = Number(t) * 1000;
  if (!Number.isFinite(ms)) return null;
  const dn = dayNumber(localDateKey(nowMs, tz));
  const at = localStamp(ms, tz);
  const abs = absMinute(at.key, at.minute);
  const recent = dn !== null && abs !== null && abs >= (dn - 1) * DAY_MIN + 18 * 60 && abs < dn * DAY_MIN + 8 * 60 && ms <= nowMs;
  return { clock: fmtClock(ms, tz), recent };
}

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
    headline = T.headlineNotStarted;
    who = { kind: "inverter", word: T.whoWords.inverter };
  } else if (cls && recent) {
    headline = T.headlineUnreadable;
    who = unknown;
  } else {
    headline = T.headlineNoRecord;
    who = { kind: "inverter", word: T.whoWords.inverter };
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
    resultLine: cls && recent ? cls.line : null,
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

function gentleNow(i: RoadInput): { text: string; tone: RoadRow["nowTone"] } {
  const G = COPY.road.gentle;
  if (i.src.running.unreadable.includes("gentle")) return { text: G.unknown, tone: "warn" };
  if (i.gentleRunning) return { text: G.running, tone: "ok" };
  const s = i.gentleStart;
  if (s.who === "ecco") return { text: s.why === "attended" || s.why === "attended_pending" ? G.attended : G.ecco, tone: "ok" };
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

