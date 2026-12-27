// The strategy model (pure): states in, view model out. No DOM, no Lit, no storage, no clock but the injected `nowMs`. Every number on screen
// comes from here, and an unreadable input is a "Not available" with a reason, never a digit. Nothing here describes advice as something
// ECCO has done: Today shows what is running and what ECCO has been told; Tomorrow shows what ECCO Intelligence advises, as advice only.
import { KIND_LABEL } from "../../../ecco-design/src/honest.ts";
import { readNumber, readText } from "../../../ecco-design/src/read.ts";
import type { States } from "../../../ecco-design/src/types.ts";
import { DEFAULT_ENTITIES } from "../../../ecco-intelligence-card/ecco-intelligence-card.js";
import { COPY, fill } from "../copy.ts";
import type { StrategyConfig } from "../config.ts";
import { buildLanes, buildSteps, nextPlannedToday, readSources, saysWhoStarts, stepsFootnote } from "./actions.ts";
import type { DayCtx, GentleStartRead, LanesModel, StepModel } from "./actions.ts";
import type { GridWindow, RunningRead } from "./schedule.ts";
import { readAutoInputs } from "./autoInputs.ts";
import { LEVEL_WORD, lowestOf, notRated } from "./confidence.ts";
import type { ConfidenceView } from "./confidence.ts";
import { costBounds, gridKwhOf, solarTomorrow, todayTiles, tomorrowTiles, tomorrowWeather } from "./energy.ts";
import type { CostView, SolarTomorrow, Tile, TomorrowWeather, WeatherInputs } from "./energy.ts";
import { adviceNumber, readIntel, stripFigures } from "./intel.ts";
import type { IntelRead, Level } from "./intel.ts";
import { activityOf, adviceLines, adviceState, expectedLine, runningHeadline, targetLine } from "./state.ts";
import type { Activity, AdviceState, DayStateKey } from "./state.ts";
import { sunCurve } from "./sun.ts";
import { absMinute, dayLabel, dayNumber, fmtClock, hhmm, isValidTimeZone, localDateKey, localMinute, localStamp, tomorrowKey } from "./time.ts";
import { safeSentence, strategyOpens, todayWhy, tomorrowWhy } from "./why.ts";
import { buildMorning, buildRoad, buildSolarTrust } from "./panels.ts";
import type { MorningModel, RoadModel, SolarTrustModel } from "./panels.ts";
import type { WhyModel } from "./why.ts";

export type Tone = "gentle" | "free" | "dump" | "info" | "neutral" | "warn" | "ok" | "alert";
export interface Pill {
  text: string;
  tone: Tone;
  live: boolean;
}

export interface DockSummary {
  eyebrow: string;
  headline: string;
  weatherLine: string | null;
  solarChip: string | null;
  confidenceWord: string;
  confidenceNote: string | null;
  confidenceN: number;
}

export interface DayModel {
  which: "today" | "tomorrow";
  key: string;
  dateLabel: string;
  eyebrow: string;
  state: DayStateKey;
  /** For Today: what is running (or none / unknown). */
  activity: Activity | null;
  headline: string;
  detail: string[];
  pills: Pill[];
  accent: "gentle" | "free" | "dump" | "accent";
  confidence: ConfidenceView;
  confidenceCaption: string;
  why: WhyModel;
  lanes: LanesModel;
  steps: StepModel[];
  stepsFootnote: string | null;
  tiles: Tile[];
  cost: CostView;
  dock: DockSummary;
  /** Who starts the charge in the cheap-rate window (from the Gentle settings); the lanes and steps are worded from it. */
  gentle: GentleStartRead;
  /** Tomorrow only: the one solar figure that the headline sentence, the tile and the chip print; null on Today. */
  solar: SolarTomorrow | null;
}

export interface StatusLine {
  intelligence: string;
  quality: string;
  updated: string;
  tone: "ok" | "warn" | "alert";
  stale: boolean;
}

export interface GeekModel {
  status: string | null;
  generated: string | null;
  valid: string | null;
  withheld: string;
  pause: string;
  watchdog: string;
  integration: string | null;
  items: { key: string; status: string | null; confidence: string | null; reasons: string[]; blockers: string[] }[];
  ids: string[];
}

/** The one read-only panel of a view that is not a day dock: Solar trust, the Morning report or the Road to everyday use (null for every other view). */
export type PanelModel = { kind: "solar"; solar: SolarTrustModel } | { kind: "morning"; morning: MorningModel } | { kind: "road"; road: RoadModel } | null;

export interface StrategyModel {
  ready: boolean;
  /** One plain line when the card cannot place today and tomorrow (no time zone, no clock). */
  notice: string | null;
  nowMs: number;
  tz: string | null;
  todayKey: string | null;
  tomorrowKey: string | null;
  advice: AdviceState["state"];
  intelOk: boolean;
  status: StatusLine;
  today: DayModel | null;
  tomorrow: DayModel | null;
  panel: PanelModel;
  /** The cheap-rate windows of the six inverter slots (null when the table cannot be read), for the Tonight list: a window that is open now is a fact even when no step names it. */
  windows: GridWindow[] | null;
  /** The three running flags (Gentle, Free Power, Dump to Grid) as read now; null when the card cannot place the day. The Tonight list needs a run started by hand and a flag that cannot be read. */
  running: RunningRead | null;
  /** When the nightly start is due (the window start plus the owner's offset), as the card's wall-clock minute and its clock; null when the sensor is not set up or cannot be read. */
  nightlyAsk: { abs: number; clock: string } | null;
  geek: GeekModel;
}

export interface StrategyInput {
  states: States;
  cfg: StrategyConfig;
  nowMs: number;
  /** hass.config.time_zone */
  tz: string | null | undefined;
  /** The daily weather forecast and the units; null before the forecast has arrived. */
  weather: WeatherInputs | null;
}

function statusLine(intel: IntelRead, adv: AdviceState, clock: (ms: number) => string): StatusLine {
  const w = COPY.status.word;
  let word: string;
  let tone: StatusLine["tone"] = "warn";
  if (intel.kind === "not_publishing") (word = w.notPublishing), (tone = "alert");
  else if (intel.kind === "not_recognised") (word = w.notRecognised), (tone = "alert");
  else if (adv.state === "paused") word = w.paused;
  else if (adv.state === "stale") word = w.stale;
  else if (intel.kind === "null") (word = intel.status === "SELF_TEST_FAILED" ? w.failed : w.starting), (tone = intel.status === "SELF_TEST_FAILED" ? "alert" : "warn");
  else if (intel.status === "OK") (word = w.ok), (tone = "ok");
  else if (intel.status === "NO_ADVICE") (word = w.okNothing), (tone = "ok");
  else if (intel.status === "BLOCKED") word = w.blocked;
  else word = w.noData;
  const q = intel.kind === "live" ? (COPY.status.quality as Record<string, string>)[intel.dataQuality] ?? COPY.status.quality.UNKNOWN : COPY.status.quality.UNKNOWN;
  const stale = adv.state === "stale";
  const at = stale && adv.state === "stale" && adv.lastMs !== null ? adv.lastMs : intel.generatedMs;
  const updated = at === null ? COPY.status.noResult : fill(stale ? COPY.status.updatedStale : COPY.status.updated, { time: clock(at) });
  return { intelligence: word, quality: q, updated, tone, stale };
}

const lvl = (v: Level | null): string | null => (v ? LEVEL_WORD[v] : null);

/**
 * buildStrategy that never throws: a card must not go blank because one entity carried something unexpected. On an error it returns the
 * not-ready model with one plain line, and no day is shown (nothing is guessed).
 */
export function safeStrategy(inp: StrategyInput): StrategyModel {
  try {
    return buildStrategy(inp);
  } catch {
    const empty: GeekModel = { status: null, generated: null, valid: null, withheld: "", pause: "unknown", watchdog: "unknown", integration: null, items: [], ids: [] };
    return {
      ready: false,
      notice: COPY.notes.failed,
      nowMs: inp.nowMs,
      tz: null,
      todayKey: null,
      tomorrowKey: null,
      advice: "blocked",
      intelOk: false,
      status: { intelligence: COPY.status.word.notPublishing, quality: COPY.status.quality.UNKNOWN, updated: COPY.status.noResult, tone: "alert", stale: false },
      today: null,
      tomorrow: null,
      panel: null,
      windows: null,
      running: null,
      nightlyAsk: null,
      geek: empty,
    };
  }
}

export function buildStrategy(inp: StrategyInput): StrategyModel {
  const { states, cfg, nowMs } = inp;
  const raw = readIntel(states, nowMs);
  const adv = adviceState(raw);
  // advice figures exist only on a planned day: any other state reads the intelligence without them
  const intel = adv.state === "planned" ? raw : stripFigures(raw);
  const intelOk = adv.state === "planned" || adv.state === "idle";
  const geek = geekModel(intel, cfg);
  const tz = typeof inp.tz === "string" && isValidTimeZone(inp.tz) ? inp.tz : null;
  const clockOk = typeof nowMs === "number" && Number.isFinite(nowMs) && nowMs > 0;
  const base = { nowMs, tz, advice: adv.state, intelOk, geek };
  if (!tz || !clockOk) {
    const st = statusLine(intel, adv, () => "--:--");
    return { ...base, ready: false, notice: !tz ? COPY.notes.noTimeZone : COPY.notes.noClock, todayKey: null, tomorrowKey: null, status: st, today: null, tomorrow: null, panel: null, windows: null, running: null, nightlyAsk: null };
  }
  const clock = (ms: number): string => fmtClock(ms, tz);
  const todayKey = localDateKey(nowMs, tz);
  const tmwKey = tomorrowKey(nowMs, tz);
  const dnToday = dayNumber(todayKey) as number;
  const nowMinute = localMinute(nowMs, tz);
  const nowAbs = (absMinute(todayKey, nowMinute) as number);
  const e = cfg.entities;

  const src = readSources(states, cfg, intel, nowMs, tz);
  const auto = readAutoInputs(states, e.gentle_auto_inputs);
  const sentence = safeSentence(e.gentle_status ? readText(states, e.gentle_status) : null);
  const ctxToday: DayCtx = { which: "today", key: todayKey, dn: dnToday, nowMs, nowAbs, nowMinute, tz };
  const ctxTomorrow: DayCtx = { which: "tomorrow", key: tmwKey, dn: dnToday + 1, nowMs, nowAbs, nowMinute, tz };

  // ---------------------------------------------------------------- Today
  const activity = activityOf(src.running);
  const lanesToday = buildLanes(src, ctxToday, sunCurve(states, e.solcast_today, todayKey, tz));
  const stepsToday = buildSteps(src, ctxToday, { gentleSentence: sentence, gentleTargetPct: auto.ok ? auto.targetPct : null, gridKwh: null });
  let tState: DayStateKey;
  let tHead: string;
  let tDetail: string[];
  if (activity === "gentle" || activity === "free_power" || activity === "dump" || activity === "several" || activity === "unknown") {
    tState = "running";
    tHead = runningHeadline(activity);
    tDetail = [COPY.state.running.detail];
  } else {
    const lines = adviceLines(adv, clock, COPY.dayWord.today);
    if (adv.state === "paused" || adv.state === "stale" || adv.state === "blocked" || adv.state === "nodata") {
      tState = adv.state;
      tHead = (lines as NonNullable<typeof lines>).headline;
      tDetail = (lines as NonNullable<typeof lines>).detail;
    } else {
      const next = nextPlannedToday(stepsToday);
      if (next) {
        tState = "planned";
        tHead = fill(COPY.state.planned.today, { Day: COPY.day.today, what: next.title, time: next.time });
        // a window that opens is "what ECCO has been told" only when ECCO is set to start Gentle in it; otherwise (or while it only checks at the opening) the line says who starts it
        tDetail = [next.id.startsWith("win-open") && saysWhoStarts(src.gentleStart) ? COPY.plan.who.detail[src.gentleStart.why] : COPY.state.planned.todayDetail];
      } else if (adv.state === "idle") {
        tState = "idle";
        tHead = (lines as NonNullable<typeof lines>).headline;
        tDetail = (lines as NonNullable<typeof lines>).detail;
      } else {
        tState = "running";
        tHead = runningHeadline("none");
        tDetail = [COPY.state.running.detail];
      }
    }
  }

  const autoOk = auto.ok ? auto : null;
  const windowToday = src.windows.readable ? src.windows.windows : null;
  // which day's rates price the charge of tonight (the one running or next): the current day's pair while that charge falls on today's date, else tomorrow's
  let todayPair: "next" | "today" | null = null;
  if (windowToday) {
    let occ: number | null = null;
    for (const w of windowToday) {
      for (const d of [dnToday - 1, dnToday, dnToday + 1]) {
        const startAbs = d * 1440 + w.startMin;
        if (startAbs + w.lengthMin > nowAbs && (occ === null || startAbs < occ)) occ = startAbs;
      }
    }
    if (occ !== null) todayPair = Math.floor(occ / 1440) <= dnToday ? "today" : "next";
  }
  const todayEnergy = autoOk && autoOk.kwhToAdd !== null && autoOk.efficiency !== null ? autoOk.kwhToAdd / autoOk.efficiency : null;
  const todayCost = todayPair === null ? { label: COPY.cost.labelToday, between: null, note: null, reason: COPY.cost.noWindow, kindWord: KIND_LABEL.estimate } : costBounds(states, cfg, "today", autoOk && autoOk.done === true ? 0 : todayEnergy, todayPair);

  const outlook = e.battery_time_to_reserve ? readNumber(states, e.battery_time_to_reserve) : null;
  const band = e.tariff_band ? readText(states, e.tariff_band) : null;
  const rate = e.import_rate ? readNumber(states, e.import_rate) : null;
  const untilOf = (o: { dayKey: string; minute: number }): string => (o.dayKey === todayKey ? hhmm(o.minute) : `${dayLabel(o.dayKey)} ${hhmm(o.minute)}`);
  const todayWhyModel = todayWhy({
    gentleRunning: activity === "gentle",
    gentleSentence: e.gentle_status ? readText(states, e.gentle_status) : null,
    overrides: src.overrides.rows,
    tariffBand: band && band !== "Unknown" ? band : null,
    ratePence: rate,
    outlookMin: outlook,
    open: false,
    fmtUntil: untilOf,
  });

  const todayAccent: DayModel["accent"] = activity === "gentle" ? "gentle" : activity === "free_power" ? "free" : activity === "dump" ? "dump" : "accent";
  const runTone: Tone = activity === "free_power" ? "free" : activity === "dump" ? "dump" : "gentle";
  const adviceOnly: Pill = { text: COPY.pill.advice, tone: "info", live: false };
  const todayPills: Pill[] = activity === "gentle" || activity === "free_power" || activity === "dump" ? [{ text: COPY.pill.running, tone: runTone, live: true }, adviceOnly] : [adviceOnly];

  const today: DayModel = {
    which: "today",
    key: todayKey,
    dateLabel: dayLabel(todayKey),
    eyebrow: `${COPY.day.today}, ${dayLabel(todayKey)}`,
    state: tState,
    activity,
    headline: tHead,
    detail: tDetail,
    pills: todayPills,
    accent: todayAccent,
    confidence: notRated(),
    confidenceCaption: COPY.confidence.todayCaption,
    why: todayWhyModel,
    lanes: lanesToday,
    steps: stepsToday,
    stepsFootnote: stepsFootnote(src),
    tiles: todayTiles(states, cfg, auto),
    cost: todayCost,
    dock: { eyebrow: `${COPY.day.today}, ${dayLabel(todayKey)}`, headline: tHead, weatherLine: null, solarChip: null, confidenceWord: notRated().word, confidenceNote: null, confidenceN: 0 },
    gentle: src.gentleStart,
    solar: null,
  };

  // ---------------------------------------------------------------- Tomorrow
  const gridKwh = gridKwhOf(intel);
  const weather = inp.weather ? tomorrowWeather(inp.weather, tmwKey) : null;
  const lanesTomorrow = buildLanes(src, ctxTomorrow, sunCurve(states, e.solcast_tomorrow, tmwKey, tz));
  // one solar figure for tomorrow: the corrected one when Intelligence states it, else the weather services' own, marked as not corrected
  // On an idle day (nothing to advise) the advice figures are removed, but the corrected solar forecast is its own item and is still current: it is read from the full read.
  // Every other state that has no advice (paused, stale, blocked, no data) keeps the figures removed, so no corrected figure is printed there.
  const solarFigure = solarTomorrow(states, cfg, adv.state === "idle" ? raw : intel, tmwKey);
  const gentleTarget = (() => {
    if (adv.state !== "planned") return null;
    // "Gentle will use ..." is said only when ECCO is simply set to start Gentle; while it only checks at the opening, or is not set to start it, the line says the target is used only if Gentle runs
    return targetLine(states, cfg, adv.targetPct, src.windows, !saysWhoStarts(src.gentleStart));
  })();
  // the target Gentle will use is its effective target; the slot's own target is the fallback only when that cannot be read
  const effective = e.gentle_target ? readNumber(states, e.gentle_target) : null;
  const stepsTomorrow = buildSteps(src, ctxTomorrow, { gentleSentence: null, gentleTargetPct: effective !== null && effective >= 1 && effective <= 100 ? effective : null, gridKwh: adv.state === "planned" ? gridKwh : null });
  let mState: DayStateKey;
  let mHead: string;
  let mDetail: string[] = [];
  let mDockHead: string;
  if (adv.state === "planned") {
    mState = "planned";
    const w0 = src.windows.readable ? src.windows.windows.find((w) => !w.whole) : undefined;
    const target = Math.round(adv.targetPct);
    if (w0) {
      const from = hhmm(w0.startMin);
      const to = hhmm(w0.endMin);
      mHead = fill(COPY.state.planned.headline, { Day: COPY.day.tomorrow, target, from, to });
      mDockHead = fill(COPY.state.planned.dock, { target, from, to });
    } else {
      mHead = fill(COPY.state.planned.headlineNoWindow, { Day: COPY.day.tomorrow, target });
      mDockHead = fill(COPY.state.planned.dockNoWindow, { target });
      mDetail.push(COPY.state.planned.detailNoWindow);
    }
    if (gentleTarget) mDetail.push(gentleTarget.line);
    // the time horizon of the figure: what the charge covers (UI5 L6-E); only with a named window, since the "next charge" time is that window's start
    if (w0) {
      const pvUsed = adviceNumber(intel.items.charge_target, "pv_credit_used_kwh");
      const solar = pvUsed === null ? "" : pvUsed > 0 ? fill(COPY.state.planned.coversSolar, { x: pvUsed.toFixed(1) }) : COPY.state.planned.coversSolarNone;
      mDetail.push(fill(COPY.state.planned.covers, { time: hhmm(w0.startMin), solar }));
    }
    const exp = expectedLine(gridKwh, solarFigure.kwh, solarFigure.kind === "uncorrected");
    if (exp) mDetail.push(exp);
    // the advice names a window; whether ECCO starts Gentle in it is said here, unless it is set to (then the steps say so)
    if (w0 && saysWhoStarts(src.gentleStart)) mDetail.push(COPY.plan.who.detail[src.gentleStart.why]);
    mDetail.push(COPY.state.planned.actual);
  } else {
    const lines = adviceLines(adv, clock, COPY.dayWord.tomorrow) as NonNullable<ReturnType<typeof adviceLines>>;
    mState = adv.state;
    mHead = lines.headline;
    mDockHead = lines.headline;
    mDetail = lines.detail;
    if (adv.state === "stale" && intel.lastGoodMs !== null && adv.lastMs !== intel.lastGoodMs) mDetail.push(fill(COPY.state.stale.lastGood, { time: clock(intel.lastGoodMs) }));
  }

  // confidence: the lowest of the three items the headline rests on
  const parts = [
    { label: COPY.confidence.part.charge, level: intel.items.charge_target.confidence },
    { label: COPY.confidence.part.solar, level: intel.items.pv_tomorrow.confidence },
    { label: COPY.confidence.part.overnight, level: intel.items.overnight_demand.confidence },
  ];
  const conf: ConfidenceView = adv.state === "planned" ? lowestOf(parts) : notRated(parts);
  let confCaption: string;
  if (adv.state !== "planned") confCaption = COPY.confidence.noAdvice;
  else if (conf.rated) confCaption = fill(COPY.confidence.tomorrowCaption, { n: parts.length, parts: conf.parts.map((p) => `${p.label} ${p.word}`).join(", ") });
  else confCaption = fill(COPY.confidence.notRatedParts, { parts: parts.filter((p) => p.level === null).map((p) => p.label).join(", ") });

  const opens = strategyOpens({ confidence: conf.level ? conf.level.toLowerCase() : null, intelligenceOk: intelOk, adviceDiffers: gentleTarget ? gentleTarget.differs : null });
  const lowOrUnrated = adv.state === "planned" && (conf.level === null || conf.level === "LOW" || conf.level === "INSUFFICIENT");
  // the reasoning names the solar figure only when it is the corrected one the tile prints (never another day's)
  const pvItem = intel.items.pv_tomorrow;
  const whyIntel: IntelRead = solarFigure.kind === "corrected" || pvItem.value === null ? intel : { ...intel, items: { ...intel.items, pv_tomorrow: { ...pvItem, value: null, band: null, advice: null } } };
  const whyTomorrow = tomorrowWhy({ intel: whyIntel, open: opens || lowOrUnrated });

  const tomorrowPills: Pill[] = [adviceOnly];
  const cost = costBounds(states, cfg, "tomorrow", adv.state === "planned" ? gridKwh : null, "next");
  const tomorrowLabel = `${COPY.day.tomorrow}, ${dayLabel(tmwKey)}`;
  const weatherLine = weather ? (weather.detail ? fill(COPY.dock.weatherLine, { cond: weather.condition, temps: weather.detail }) : weather.condition) : null;
  const tomorrow: DayModel = {
    which: "tomorrow",
    key: tmwKey,
    dateLabel: dayLabel(tmwKey),
    eyebrow: tomorrowLabel,
    state: mState,
    activity: null,
    headline: mHead,
    detail: mDetail,
    pills: tomorrowPills,
    accent: "gentle",
    confidence: conf,
    confidenceCaption: confCaption,
    why: whyTomorrow,
    lanes: lanesTomorrow,
    steps: stepsTomorrow,
    stepsFootnote: stepsFootnote(src),
    tiles: tomorrowTiles(states, cfg, intel, weather, inp.weather !== null && inp.weather.daily !== null, tz, solarFigure),
    cost,
    dock: {
      eyebrow: tomorrowLabel,
      headline: mDockHead,
      weatherLine,
      solarChip: solarFigure.kwh !== null ? fill(solarFigure.kind === "corrected" ? COPY.dock.solarForecast : COPY.dock.solarUncorrected, { x: solarFigure.kwh.toFixed(1) }) : null,
      confidenceWord: conf.word,
      confidenceNote: conf.rated ? fill(COPY.dock.lowestOf, { n: parts.length }) : null,
      confidenceN: conf.n,
    },
    gentle: src.gentleStart,
    solar: solarFigure,
  };
  // the read-only panels of the views that are not a day dock: built only for the view that asks, from the same reads
  const status = statusLine(intel, adv, clock);
  let panel: PanelModel = null;
  if (cfg.view === "solar") {
    panel = { kind: "solar", solar: buildSolarTrust({ states, cfg, todayKey, todayTiles: today.tiles, tomorrowTiles: tomorrow.tiles, solar: solarFigure, confidenceWord: conf.word, status }) };
  } else if (cfg.view === "morning") {
    panel = { kind: "morning", morning: buildMorning({ states, cfg, nowMs, tz, todayKey, auto, gentleRunning: activity === "gentle" }) };
  } else if (cfg.view === "road") {
    panel = { kind: "road", road: buildRoad({ cfg, src, advice: adv.state, gentleStart: src.gentleStart, gentleRunning: activity === "gentle" }) };
  }
  return { ...base, ready: true, notice: null, todayKey, tomorrowKey: tmwKey, status, today, tomorrow, panel, windows: src.windows.readable ? src.windows.windows : null, running: src.running, nightlyAsk: nightlyAsk(states, e.nightly_next_start, tz) };
}

/** The instant the nightly start is due, from sensor.ecco_nightly_next_start (an ISO time); null when it is not set up, unavailable or not a time. */
function nightlyAsk(states: States, id: string | undefined, tz: string): StrategyModel["nightlyAsk"] {
  const t = id ? readText(states, id) : null;
  const ms = t === null ? NaN : Date.parse(t);
  if (!Number.isFinite(ms)) return null;
  const at = localStamp(ms, tz);
  const abs = absMinute(at.key, at.minute);
  return abs === null ? null : { abs, clock: hhmm(at.minute) };
}

function geekModel(intel: IntelRead, cfg: StrategyConfig): GeekModel {
  const ids = [...Object.values(DEFAULT_ENTITIES as Record<string, string>), ...Object.values(cfg.entities).filter((v): v is string => typeof v === "string")];
  if (cfg.entity_prefix) ids.push(`sensor.${cfg.entity_prefix}_ecco_timezone1_time (to 6)`);
  return {
    status: intel.status,
    generated: intel.generatedMs === null ? null : new Date(intel.generatedMs).toISOString(),
    valid: intel.validMs === null ? null : new Date(intel.validMs).toISOString(),
    withheld: intel.withheld,
    pause: intel.pause,
    watchdog: intel.watchdog,
    integration: intel.integrationVersion,
    items: Object.values(intel.items).map((i) => ({ key: i.key, status: i.status, confidence: lvl(i.confidence), reasons: i.reasons, blockers: i.blockers.map((b) => b.code) })),
    ids,
  };
}
