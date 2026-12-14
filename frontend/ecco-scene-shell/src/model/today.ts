// The Today dock (UI_SPEC 5.1.2): the day's energy so far (six running counters, Measured), the solar forecast chip (Forecast) and
// the tariff now chip. A counter that cannot be read prints "--" and "not reporting" and is never subtracted from or defaulted to 0.

import { stateNumber, stateText, type StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { TodayConfig } from "../config.ts";
import { COPY } from "../copy.ts";
import { kwhText, penceText } from "./format.ts";

export type TileTone = "solar" | "house" | "import" | "export" | "battery";

export interface TodayTile {
  key: "pv" | "load" | "grid_import" | "grid_export" | "battery_charge" | "battery_discharge";
  label: string;
  tone: TileTone;
  value: string | null;
  unit: string;
  sub: string | null;
  kind: string;
}

export interface TodayChip {
  text: string;
  kind: string | null;
  tone: "ok" | "warn" | "info" | "solar" | "neutral";
}

export interface TodayVM {
  eyebrow: string;
  tiles: TodayTile[];
  forecast: TodayChip | null;
  tariff: TodayChip | null;
}

const TILES: ReadonlyArray<[TodayTile["key"], TileTone]> = [
  ["pv", "solar"],
  ["load", "house"],
  ["grid_import", "import"],
  ["grid_export", "export"],
  ["battery_charge", "battery"],
  ["battery_discharge", "battery"],
];

/** A daily running counter cannot be negative: a negative reading is a broken reading, not a number. */
function counter(states: StatesLike, id: string | undefined): number | null {
  const v = stateNumber(states, id);
  return v === null || v < 0 ? null : v;
}

const BAND_RE = /^[A-Za-z][A-Za-z -]{0,20}$/;
const BAND_TONE: Record<string, TodayChip["tone"]> = { cheap: "ok", peak: "warn", standard: "info" };

export function tariffWord(raw: string | null): string | null {
  if (raw === null) return null;
  const t = raw.trim();
  if (!BAND_RE.test(t)) return null;
  return t.charAt(0).toUpperCase() + t.slice(1).toLowerCase();
}

export function buildToday(states: StatesLike, c: TodayConfig): TodayVM | null {
  const tiles: TodayTile[] = [];
  for (const [key, tone] of TILES) {
    if (!c[key]) continue;
    const v = kwhText(counter(states, c[key]));
    tiles.push({ key, label: COPY.today.tiles[key], tone, value: v, unit: COPY.pins.unitKwh, sub: v === null ? COPY.today.notReporting : null, kind: COPY.today.kind });
  }
  let forecast: TodayChip | null = null;
  if (c.solar_forecast) {
    const v = kwhText(counter(states, c.solar_forecast));
    forecast =
      v === null
        ? { text: COPY.today.forecastNone, kind: null, tone: "neutral" }
        : { text: `${COPY.today.forecastLabel} ${v} ${COPY.pins.unitKwh}`, kind: COPY.today.forecastKind, tone: "solar" };
  }
  let tariff: TodayChip | null = null;
  if (c.tariff_band || c.import_rate) {
    const band = tariffWord(stateText(states, c.tariff_band));
    const rate = penceText(stateNumber(states, c.import_rate));
    if (band === null && rate === null) tariff = { text: COPY.today.tariffUnknown, kind: null, tone: "neutral" };
    else {
      const parts = [band, rate === null ? null : `${rate} ${COPY.today.perKwh}`].filter((x): x is string => x !== null);
      tariff = { text: `${COPY.today.tariffNow}: ${parts.join(", ")}`, kind: null, tone: band ? BAND_TONE[band.toLowerCase()] ?? "neutral" : "neutral" };
    }
  }
  if (tiles.length === 0 && !forecast && !tariff) return null;
  return { eyebrow: COPY.today.eyebrow, tiles, forecast, tariff };
}

