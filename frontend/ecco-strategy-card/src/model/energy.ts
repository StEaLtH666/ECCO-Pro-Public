// Estimated energy and cost (pure). Every figure carries what kind of number it is (Measured, Estimate, Forecast); a figure with no source says
// so at figure size ("Not available") with its reason and never prints a digit (UI_SPEC 1.4 I8, data map 2.3). Nothing is defaulted to 0.
//
// Cost (data map D05): there is no cost entity and the half-hourly rate list is outside the contract, so the only honest price is
//   grid energy x the day's lowest rate and x the day's highest rate  =  "between GBP a and GBP b"   (Estimate, 0.90 charge efficiency assumed)
// and only when the energy and BOTH rates of the right day read. Otherwise "Not available" with the reason. Money saved and last
// night's outcome are not shown (gaps G5 and G7).
import { KIND_LABEL, estimate, fmtPct, known, notAvailable } from "../../../ecco-design/src/honest.ts";
import type { Figure, Kind } from "../../../ecco-design/src/honest.ts";
import { readEntity, readNumber, readOn } from "../../../ecco-design/src/read.ts";
import type { States } from "../../../ecco-design/src/types.ts";
import { clean } from "../../../ecco-design/src/text.ts";
import { condition } from "../../../ecco-weather-solar-card/src/model.ts";
import type { ForecastEntry } from "../../../ecco-weather-solar-card/src/types.ts";
import { COPY, fill } from "../copy.ts";
import type { StrategyConfig } from "../config.ts";
import type { AutoInputsRead } from "./autoInputs.ts";
import { LEVEL_WORD } from "./confidence.ts";
import { adviceNumber, adviceText } from "./intel.ts";
import type { IntelRead, Level } from "./intel.ts";
import { fmtClock, localDateKey } from "./time.ts";

export type Accent = "solar" | "battery" | "import" | "house" | "gentle" | "export";

export interface Tile {
  key: string;
  label: string;
  accent: Accent;
  kind: Kind | null;
  /** The kind word printed in the label row, or null when the tile is a plain fact. */
  kindLabel: string | null;
  figure: Figure;
  sub: string;
}

export const kwh1 = (v: number): Figure => known(v.toFixed(1), "kWh");

const cannot = (what: string): string => `${what} cannot be read right now.`;

/** A kWh counter that must be a plain non-negative decimal; anything else is not a number (never 0). */
function counter(states: States, id: string | undefined, label: string): Figure {
  if (!id) return notAvailable(COPY.tiles.notSetUp);
  const r = readEntity(states, id);
  if (r.status !== "ok") return notAvailable(cannot(label), { state: r.status === "unknown" ? "unknown" : "unavailable" });
  const v = readNumber(states, id);
  if (v === null || v < 0) return notAvailable(cannot(label));
  return kwh1(v);
}

export function tile(key: string, label: string, accent: Accent, kind: Kind | null, figure: Figure, sub: string): Tile {
  return { key, label, accent, kind: figure.hasValue ? kind : null, kindLabel: figure.hasValue && kind ? KIND_LABEL[kind] : null, figure, sub: figure.hasValue ? sub : figure.reason || sub };
}

// ---- Today ------------------------------------------------------------------------------------------------------------------------------

export function todayTiles(states: States, cfg: StrategyConfig, auto: AutoInputsRead): Tile[] {
  const e = cfg.entities;
  const out: Tile[] = [];

  out.push(tile("charged", COPY.tiles.charged.label, "battery", "measured", counter(states, e.energy_battery_charge_today, "The battery energy counter"), COPY.tiles.charged.sub));

  // Still to add: the Gentle plan's own figure (battery energy between the level now and the target), an estimate
  if (auto.ok) {
    if (auto.done === true) out.push(tile("to-add", COPY.tiles.toAdd.label, "gentle", "estimate", estimate(kwh1(0)), COPY.tiles.toAdd.subDone));
    else if (auto.kwhToAdd !== null) {
      const pts = auto.targetPct !== null && auto.levelPct !== null && auto.targetPct >= auto.levelPct ? Math.round(auto.targetPct - auto.levelPct) : null;
      out.push(tile("to-add", COPY.tiles.toAdd.label, "gentle", "estimate", estimate(kwh1(auto.kwhToAdd)), pts !== null ? fill(COPY.tiles.toAdd.sub, { n: pts }) : COPY.tiles.toAdd.subNoPoints));
    } else out.push(tile("to-add", COPY.tiles.toAdd.label, "gentle", "estimate", notAvailable("The energy still to add cannot be worked out right now."), ""));
  } else out.push(tile("to-add", COPY.tiles.toAdd.label, "gentle", "estimate", notAvailable(auto.reason), ""));

  out.push(tile("import", COPY.tiles.importSoFar.label, "import", "measured", counter(states, e.energy_grid_import_today, "The grid import counter"), COPY.tiles.importSoFar.sub));

  // Solar so far: the measured figure, with the forecast beside it (the spec labels this tile Forecast; the number is a measurement, the kind word follows the number)
  const pv = counter(states, e.energy_pv_today, "The solar counter");
  const fc = e.solar_today ? readNumber(states, e.solar_today) : null;
  out.push(tile("solar", COPY.tiles.solarSoFar.label, "solar", "measured", pv, fc !== null && fc >= 0 ? fill(COPY.tiles.solarSoFar.sub, { x: fc.toFixed(1) }) : COPY.tiles.solarSoFar.subNoForecast));
  return out;
}

// ---- Tomorrow ---------------------------------------------------------------------------------------------------------------------------

export interface WeatherInputs {
  /** The daily forecast entries, or null when none has arrived (the card subscribes to them). */
  daily: readonly ForecastEntry[] | null;
  tz: string;
  tempUnit: string | null;
  precipUnit: string | null;
}

export interface TomorrowWeather {
  condition: string;
  highText: string | null;
  lowText: string | null;
  rainText: string | null;
  /** "9 / 6 C, rain 3.4 mm" or null. */
  detail: string | null;
}

/** Tomorrow's weather from the daily forecast: the entry whose local date is tomorrow. Null when there is none (never guessed from today's). */
export function tomorrowWeather(w: WeatherInputs, tomorrowKey: string): TomorrowWeather | null {
  if (!w.daily) return null;
  const entry = w.daily.find((f) => {
    const t = typeof f.datetime === "string" ? Date.parse(f.datetime) : NaN;
    return Number.isFinite(t) && localDateKey(t, w.tz) === tomorrowKey;
  });
  if (!entry) return null;
  const unit = w.tempUnit ? clean(w.tempUnit.replace(/[^A-Za-z]/g, ""), 3) : "";
  const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
  const hi = num(entry.temperature);
  const lo = num(entry.templow);
  const rain = num(entry.precipitation);
  const cond = condition(entry.condition).label;
  const t = unit && hi !== null ? (lo !== null ? fill(COPY.tiles.weather.subTemp, { hi: Math.round(hi), lo: Math.round(lo), unit }) : fill(COPY.tiles.weather.subTempOnly, { hi: Math.round(hi), unit })) : null;
  const r = rain !== null && rain >= 0 && w.precipUnit ? fill(COPY.tiles.weather.subRain, { x: rain.toFixed(1), punit: clean(w.precipUnit, 6) }) : null;
  return {
    condition: cond,
    highText: hi !== null ? String(Math.round(hi)) : null,
    lowText: lo !== null ? String(Math.round(lo)) : null,
    rainText: r,
    detail: t ? `${t}${r ?? ""}` : r ? r.replace(/^, /, "") : null,
  };
}

/** The morning tile's line: the time the level is read for, the likely range and the confidence, each only when the advice states it. */
export function morningSub(item: IntelRead["items"]["predicted_morning_soc"], tz: string | null): string {
  const at = adviceText(item, "at");
  const ms = at !== null ? Date.parse(at) : NaN;
  let sub = tz && Number.isFinite(ms) ? fill(COPY.tiles.morning.subAt, { time: fmtClock(ms, tz) }) : COPY.tiles.morning.subNoTime;
  if (item.band) sub += fill(COPY.tiles.morning.subRange, { lo: Math.round(item.band[0]), hi: Math.round(item.band[1]) });
  if (item.confidence) sub += fill(COPY.tiles.morning.subConfidence, { word: LEVEL_WORD[item.confidence] });
  return sub;
}

// ---- tomorrow's solar: one figure for one day ------------------------------------------------------------------------------------------

/**
 * Tomorrow's solar, ONE figure that the headline sentence, the tile and the Home chip all print.
 *   corrected    ECCO Intelligence states the corrected forecast (item OK, a figure, the right day, usable): its median, its own range and its
 *                confidence; the weather services' figure (the configured blend sensor) rides along as secondary text only.
 *   uncorrected  there is no usable corrected figure: the weather services' figure, plainly marked as not corrected, with the reason.
 *   none         neither can be read.
 * Display only: nothing here feeds any advice or any control.
 */
export interface SolarTomorrow {
  kind: "corrected" | "uncorrected" | "none";
  /** The one figure, kWh; null when kind is none. */
  kwh: number | null;
  /** Corrected only: the forecast's own range (lowest, highest) around the figure, kWh. */
  range: [number, number] | null;
  /** Corrected only: "corrected" for a forecast corrected from a weather service, "recent_days" for an estimate from recent days alone. */
  basis: "corrected" | "recent_days" | null;
  /** Corrected only: the forecast's confidence as Intelligence states it. */
  confidence: Level | null;
  /** Corrected only: Intelligence reports its inputs as degraded. */
  degraded: boolean;
  /** The weather services' figure (the configured blend sensor), kWh, when it reads. */
  providerKwh: number | null;
  /** Why there is no corrected figure (uncorrected and none); null when corrected. */
  reason: string | null;
}

/** `tomorrowKey` is the card's own date of tomorrow: a corrected figure that states another day is not used (it would be today's, just after midnight). */
export function solarTomorrow(states: States, cfg: StrategyConfig, intel: IntelRead, tomorrowKey: string | null = null): SolarTomorrow {
  const e = cfg.entities;
  const blend = e.solar_tomorrow ? readNumber(states, e.solar_tomorrow) : null;
  const providerKwh = blend !== null && blend >= 0 ? blend : null;
  const it = intel.items.pv_tomorrow;
  let reason: string;
  if (it.status === "OK" && it.value !== null && it.value >= 0) {
    const adv = it.advice;
    const day = adv && typeof adv.day === "string" ? adv.day : null;
    if (day !== null && tomorrowKey !== null && day !== tomorrowKey) reason = COPY.tiles.why.otherDay;
    else if (adv && adv.usable === false) reason = COPY.tiles.why.insufficient;
    else {
      const band = it.band && it.band[0] <= it.value && it.value <= it.band[1] ? it.band : null;
      return {
        kind: "corrected",
        kwh: it.value,
        range: band,
        basis: adv && adv.source === "persistence" ? "recent_days" : "corrected",
        confidence: it.confidence,
        degraded: intel.kind === "live" && intel.dataQuality === "DEGRADED",
        providerKwh,
        reason: null,
      };
    }
  } else reason = it.status === null ? COPY.tiles.why.none : itemWhy(it.status, it.note, intel);
  return { kind: providerKwh !== null ? "uncorrected" : "none", kwh: providerKwh, range: null, basis: null, confidence: null, degraded: false, providerKwh, reason };
}

/** The tile of tomorrow's solar. */
function solarTile(cfg: StrategyConfig, s: SolarTomorrow): Tile {
  const label = COPY.tiles.solarForecast.label;
  const T = COPY.tiles.solarForecast;
  if (s.kind === "corrected" && s.kwh !== null) {
    let sub: string = s.basis === "recent_days" ? T.recent : T.corrected;
    if (s.range) sub += fill(T.range, { lo: s.range[0].toFixed(1), hi: s.range[1].toFixed(1) });
    if (s.providerKwh !== null) sub += fill(T.provider, { x: s.providerKwh.toFixed(1) });
    if (s.confidence) sub += fill(T.confidence, { word: LEVEL_WORD[s.confidence] });
    if (s.degraded) sub += T.degraded;
    return tile("solar", label, "solar", "forecast", kwh1(s.kwh), sub);
  }
  if (s.kind === "uncorrected" && s.kwh !== null) return tile("solar", label, "solar", "forecast", kwh1(s.kwh), `${T.uncorrected} ${s.reason ?? ""}`.trim());
  return tile("solar", label, "solar", "forecast", notAvailable(!cfg.entities.solar_tomorrow ? COPY.tiles.notSetUp : T.cannotRead), "");
}

export function tomorrowTiles(states: States, cfg: StrategyConfig, intel: IntelRead, weather: TomorrowWeather | null, weatherLoaded: boolean, tz: string | null = null, solar: SolarTomorrow | null = null): Tile[] {
  const e = cfg.entities;
  const out: Tile[] = [];

  out.push(solarTile(cfg, solar ?? solarTomorrow(states, cfg, intel)));

  const ms = intel.items.predicted_morning_soc;
  out.push(
    tile("morning", COPY.tiles.morning.label, "battery", "forecast", ms.value !== null ? estimate(fmtPct(ms.value)) : notAvailable(itemWhy(ms.status, ms.note, intel)), morningSub(ms, tz)),
  );

  const grid = gridKwhOf(intel);
  out.push(tile("grid", COPY.tiles.gridEnergy.label, "import", "forecast", grid !== null ? kwh1(grid) : notAvailable(intel.items.charge_target.value !== null ? COPY.tiles.gridEnergy.na : itemWhy(intel.items.charge_target.status, intel.items.charge_target.note, intel)), COPY.tiles.gridEnergy.sub));

  if (weather) out.push({ key: "weather", label: COPY.tiles.weather.label, accent: "house", kind: "forecast", kindLabel: KIND_LABEL.forecast, figure: known(weather.condition), sub: weather.detail ?? "" });
  else out.push(tile("weather", COPY.tiles.weather.label, "house", "forecast", notAvailable(weatherLoaded ? "The forecast for tomorrow is not in the weather data." : e.weather ? "The weather forecast has not arrived yet." : COPY.tiles.notSetUp), ""));
  return out;
}

/** The grid energy Intelligence plans for the overnight charge, kWh; null when it is not stated (the start level is not known yet). */
export function gridKwhOf(intel: IntelRead): number | null {
  const v = adviceNumber(intel.items.charge_target, "grid_charge_kwh");
  return v !== null && v >= 0 ? v : null;
}

function itemWhy(status: string | null, note: string, intel: IntelRead): string {
  if (status === "NO_ADVICE") return COPY.tiles.why.noAdvice;
  if (status === "BLOCKED") return COPY.tiles.why.blocked;
  if (status === "INSUFFICIENT_DATA") return COPY.tiles.why.insufficient;
  if (status === "WITHHELD") return COPY.tiles.why.withheld;
  if (!intel.numbersAllowed) return COPY.tiles.why.noFigures;
  return note ? `${note}.` : COPY.tiles.why.none;
}

// ---- Cost -------------------------------------------------------------------------------------------------------------------------------

export interface CostView {
  label: string;
  /** "between GBP 0.34 and GBP 1.17", or null when there is no honest price. */
  between: string | null;
  /** The estimate note under a price. */
  note: string | null;
  /** The kind word printed beside the label: "Estimate", or "Estimate, today's rates" when tomorrow's rates are not all published. */
  kindWord: string;
  /** The reason there is no price (figure-size "Not available" is printed with it). */
  reason: string | null;
}

const pounds = (x: number): string => `GBP ${x.toFixed(2)}`;

/**
 * The cost bounds. `energyKwh` is the grid energy of the charge (Tomorrow: the advice's grid_charge_kwh; Today: the energy still to add divided
 * by the planner's efficiency). `pair` says which day's rates apply: "next" (tomorrow's pair, once binary_sensor ready is on) or "today"
 * (the current day's lowest and highest rate).
 */
export function costBounds(states: States, cfg: StrategyConfig, which: "today" | "tomorrow", energyKwh: number | null, pair: "next" | "today"): CostView {
  const label = which === "today" ? COPY.cost.labelToday : COPY.cost.labelTomorrow;
  const none = (reason: string): CostView => ({ label, between: null, note: null, reason, kindWord: KIND_LABEL.estimate });
  const e = cfg.entities;
  const noTariff = which === "today" ? COPY.cost.noTariffToday : COPY.cost.noTariffTomorrow;
  if (energyKwh === null || !(energyKwh >= 0)) return none(COPY.cost.noEnergy);
  let lo: number | null;
  let hi: number | null;
  if (pair === "next") {
    if (!e.tariff_ready) return none(COPY.cost.notSetUpTomorrow);
    const ready = readOn(states, e.tariff_ready);
    if (ready !== true) {
      // Tomorrow's import rates are not all published (or that cannot be told): an estimate from today's lowest and highest rate, labelled as such. Never a number from nothing.
      const tlo = e.today_cheap_rate ? readNumber(states, e.today_cheap_rate) : null;
      const thi = e.today_peak_rate ? readNumber(states, e.today_peak_rate) : null;
      if (tlo === null || thi === null || thi < tlo) return none(noTariff);
      if (tlo < 0) return none(COPY.cost.negative);
      return { label, between: fill(COPY.cost.between, { a: pounds((energyKwh * tlo) / 100), b: pounds((energyKwh * thi) / 100) }), note: COPY.cost.noteTodayRates, reason: null, kindWord: COPY.cost.estimateToday };
    }
    lo = e.next_day_min_rate ? readNumber(states, e.next_day_min_rate) : null;
    hi = e.next_day_max_rate ? readNumber(states, e.next_day_max_rate) : null;
    if (lo === null || hi === null || hi < lo) return none(COPY.cost.noTariffTomorrowRead);
  } else {
    lo = e.today_cheap_rate ? readNumber(states, e.today_cheap_rate) : null;
    hi = e.today_peak_rate ? readNumber(states, e.today_peak_rate) : null;
  }
  if (lo === null || hi === null || hi < lo) return none(noTariff);
  if (lo < 0) return none(COPY.cost.negative);
  return { label, between: fill(COPY.cost.between, { a: pounds((energyKwh * lo) / 100), b: pounds((energyKwh * hi) / 100) }), note: COPY.cost.note, reason: null, kindWord: KIND_LABEL.estimate };
}
