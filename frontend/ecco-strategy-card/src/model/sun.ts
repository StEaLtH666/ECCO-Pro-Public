// The sun-forecast curve (pure). Source: the Solcast sensor's hourly detail (attribute detailedHourly, else the half-hourly
// detailedForecast), read by the Weather and Solar card's own parser (solcastHourly). The ECCO blend sensors
// (sensor.ecco_solar_forecast_today and _tomorrow) carry only the daily total and the two source totals, no hourly attribute, so the
// curve is the SHAPE of one provider's forecast and is labelled as a forecast shape; the figure shown beside it is the ECCO blend.
import { hourKey, hourStartsOfDay, solcastHourly, zonedParts } from "../../../ecco-weather-solar-card/src/model.ts";
import type { EntityLike } from "../../../ecco-weather-solar-card/src/types.ts";
import type { States } from "../../../ecco-design/src/types.ts";

export interface SunPoint {
  /** Minute of the local day at the start of the hour. */
  minute: number;
  /** Forecast energy in that hour, kWh. */
  kwh: number;
}
export interface SunCurve {
  points: SunPoint[];
  peakKwh: number;
  /** The sum of the hours, kWh (the provider's own total for the day; the ECCO blend total is shown separately). */
  totalKwh: number;
}

/** The curve of one local day from a Solcast sensor, or null when the sensor holds no usable hourly detail for that day. */
export function sunCurve(states: States, id: string | undefined, dayKey: string, tz: string): SunCurve | null {
  if (!id) return null;
  const entity = states[id] as EntityLike | undefined;
  if (!entity || typeof entity.state !== "string") return null;
  const hours = solcastHourly(entity, tz);
  if (hours.size === 0) return null;
  const points: SunPoint[] = [];
  for (const start of hourStartsOfDay(dayKey, tz)) {
    const h = hours.get(hourKey(start, tz));
    if (!h || !Number.isFinite(h.estimate) || h.estimate < 0) continue;
    const p = zonedParts(start, tz);
    points.push({ minute: p.hour * 60 + p.minute, kwh: h.estimate });
  }
  if (points.length === 0) return null;
  return { points, peakKwh: Math.max(...points.map((p) => p.kwh)), totalKwh: points.reduce((s, p) => s + p.kwh, 0) };
}
