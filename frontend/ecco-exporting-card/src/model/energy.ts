// Energy still to export and what it is worth (data map C05, pure). Both are ESTIMATES with stated assumptions and say so; a missing input
// gives no figure, never a guess and never 0.
//
//   energy to the stop level = (level - stop) / 100 x capacity x one-way efficiency      (one-way = square root of the round trip)
//                              rounded DOWN to 0.1 kWh, the same sum as the Intelligence export advice
//   worth                    = that energy x the export rate (p/kWh), only when the rate reads
import { estimate, fmtPounds, known } from "../../../ecco-design/src/honest.ts";
import type { Figure } from "../../../ecco-design/src/honest.ts";

const finite = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** kWh rounded DOWN to one decimal, or null when an input cannot be used (level and stop 0 to 100, capacity above 0 up to 1000, round trip above 0 up to 100). */
export function energyToStopKwh(levelPct: number | null, stopPct: number | null, capacityKwh: number | null, roundTripPct: number | null): number | null {
  if (!finite(levelPct) || !finite(stopPct) || !finite(capacityKwh) || !finite(roundTripPct)) return null;
  if (levelPct < 0 || levelPct > 100 || stopPct < 0 || stopPct > 100) return null;
  if (capacityKwh <= 0 || capacityKwh > 1000 || roundTripPct <= 0 || roundTripPct > 100) return null;
  const above = Math.max(0, levelPct - stopPct);
  const kwh = (above / 100) * capacityKwh * Math.sqrt(roundTripPct / 100);
  return Math.floor(kwh * 10 + 1e-9) / 10;
}

/** Pounds, to the penny, from kWh and the rate in pence per kWh; null when either is missing or negative. */
export function worthGbp(kwh: number | null, ratePence: number | null): number | null {
  if (!finite(kwh) || !finite(ratePence) || kwh < 0 || ratePence < 0) return null;
  return Math.round((kwh * ratePence) / 100 * 100) / 100;
}

export const kwhFigure = (kwh: number | null): Figure => (kwh === null ? known("--") : estimate(known(kwh.toFixed(1), "kWh")));

export interface EnergyView {
  kwh: number | null;
  /** "about 2.1 kWh" or "--" */
  kwhText: string;
  gbp: number | null;
  /** "about GBP 0.43" or null when the rate (or the energy) is not there */
  gbpText: string | null;
}

export function energyView(levelPct: number | null, stopPct: number | null, capacityKwh: number | null, roundTripPct: number | null, ratePence: number | null): EnergyView {
  const kwh = energyToStopKwh(levelPct, stopPct, capacityKwh, roundTripPct);
  const gbp = worthGbp(kwh, ratePence);
  return {
    kwh,
    kwhText: kwh === null ? "--" : kwhFigure(kwh).text,
    gbp,
    gbpText: gbp === null ? null : estimate(fmtPounds(gbp)).text,
  };
}
