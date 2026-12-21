// What tonight's charge costs, worked out honestly (UI5 lane C, owner item 5; decision D5). Pure: rates in, a cost or the reason there is none out.
//
// The ONLY price source is sensor.ecco_import_rates_ahead (the contract of the HA tariff layer, lane E): its `published` list holds every valid half-hour of today and tomorrow
// that the supplier has published (epoch seconds and p/kWh, VAT included), and its `estimated` list holds, only while tomorrow is incomplete, the same hours of today moved one
// day on. The cost is worked out half-hour by half-hour from the start of the window:
//   * a half-hour is priced by the published slot that contains it, else by the estimated slot (then the whole figure is an estimate and says "Estimate, today's rates"), else it
//     has NO price and the cost is "Not available": no number is ever invented, no slot of another day is borrowed;
//   * EVERY half-hour of the window (from now, or from its start) must have a price, not only the ones the charge needs: a window with a hole in it is "Not available";
//   * a rate below zero is "Not available" (the card does not turn it into a credit);
//   * the energy is the grid energy of the charge (battery energy over the efficiency), taken at the grid power of the charge current (53.5 W an amp, at most 8,985 W) until it is
//     used up; the window may be too short to finish, and then the figure is for what the window can add (and says so).
// The figure is the battery charge only: no standing charge and no house use.
import { stateText } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";

export interface RateSlot {
  /** Epoch seconds, start of the slot. */
  s: number;
  /** Epoch seconds, end of the slot (exclusive). */
  e: number;
  /** Pence per kWh, VAT included. */
  p: number;
}

export type RatesState = "complete" | "partial" | "none" | "unavailable" | "unreadable";

export interface RatesAhead {
  state: RatesState;
  published: RateSlot[];
  estimated: RateSlot[];
}

/** The grid power a charge current takes: 53.5 W an amp, at most 8,985 W (the plateau of the readiness package). */
export const GRID_W_PER_A = 53.5;
export const GRID_W_MAX = 8985;
/** The grid-to-battery efficiency the package assumes. */
export const ASSUMED_EFFICIENCY = 0.9;
export const HALF_HOUR_S = 1800;

const NONE_RATES: RatesAhead = { state: "unavailable", published: [], estimated: [] };

const slotOf = (v: unknown): RateSlot | null => {
  if (typeof v !== "object" || v === null) return null;
  const o = v as Record<string, unknown>;
  const s = o["s"];
  const e = o["e"];
  const p = o["p"];
  if (typeof s !== "number" || typeof e !== "number" || typeof p !== "number") return null;
  if (!Number.isFinite(s) || !Number.isFinite(e) || !Number.isFinite(p) || e <= s) return null;
  return { s, e, p };
};

const listOf = (v: unknown): RateSlot[] => (Array.isArray(v) ? v.map(slotOf).filter((x): x is RateSlot => x !== null) : []);

/** The rates sensor, or "unavailable" when it is missing or unavailable (never a guess). An estimate list is used only while the sensor says it may be (`estimate_reason` OK). */
export function readRatesAhead(states: StatesLike, id: string): RatesAhead {
  const raw = stateText(states, id);
  if (raw === null) return NONE_RATES;
  const state = raw.toLowerCase();
  if (state !== "complete" && state !== "partial" && state !== "none") return { state: "unreadable", published: [], estimated: [] };
  const a = states[id]?.attributes;
  const attrs = a && typeof a === "object" ? (a as Record<string, unknown>) : {};
  const published = listOf(attrs["published"]);
  const estimateOk = attrs["estimate_reason"] === "OK";
  return { state, published, estimated: estimateOk ? listOf(attrs["estimated"]) : [] };
}

export type CostWhy = "no_tariff" | "no_window" | "no_energy" | "no_power" | "gap" | "negative";

export type CostResult = { kind: "priced"; gbp: number; estimate: boolean; short: boolean; windowSlots: number } | { kind: "na"; why: CostWhy };

export interface CostInput {
  rates: RatesAhead;
  /** The window start, or null (a finish time only: the walk starts now). */
  startMs: number | null;
  endMs: number | null;
  nowMs: number;
  /** The energy to take from the grid, kWh (above 0). null: not known. */
  gridKwh: number | null;
  /** The power the charge takes from the grid, watts (above 0). null: not known. */
  gridW: number | null;
}

const find = (list: readonly RateSlot[], a: number, b: number): RateSlot | null => {
  for (const x of list) if (x.s <= a && b <= x.e) return x;
  return null;
};

/** The cost of the charge in pounds, to the penny, or the reason there is none. */
export function windowCost(i: CostInput): CostResult {
  const r = i.rates;
  if (r.state === "unavailable" || r.state === "unreadable" || r.state === "none") return { kind: "na", why: "no_tariff" };
  if (r.published.length === 0 && r.estimated.length === 0) return { kind: "na", why: "no_tariff" };
  if (i.endMs === null) return { kind: "na", why: "no_window" };
  const startS = Math.floor(Math.max(i.startMs ?? i.nowMs, i.nowMs) / 1000);
  const endS = Math.floor(i.endMs / 1000);
  if (!(endS > startS)) return { kind: "na", why: "no_window" };
  if (i.gridKwh === null || !(i.gridKwh > 0) || !Number.isFinite(i.gridKwh)) return { kind: "na", why: "no_energy" };
  if (i.gridW === null || !(i.gridW > 0) || !Number.isFinite(i.gridW)) return { kind: "na", why: "no_power" };
  let remainingWh = i.gridKwh * 1000;
  let pence = 0;
  let estimate = false;
  let n = 0;
  for (let t = startS; t < endS; ) {
    const boundary = (Math.floor(t / HALF_HOUR_S) + 1) * HALF_HOUR_S;
    const u = Math.min(boundary, endS);
    const published = find(r.published, t, u);
    const slot = published ?? find(r.estimated, t, u);
    if (slot === null) return { kind: "na", why: "gap" };
    if (slot.p < 0) return { kind: "na", why: "negative" };
    // the figure is an estimate only when money is taken from an estimated slot (a half-hour that needs a price but carries no energy does not change what the charge costs)
    if (published === null && remainingWh > 0) estimate = true;
    if (remainingWh > 0) {
      const wh = Math.min(remainingWh, (i.gridW * (u - t)) / 3600);
      pence += (wh / 1000) * slot.p;
      remainingWh -= wh;
    }
    n += 1;
    t = u;
  }
  return { kind: "priced", gbp: Math.round(pence) / 100, estimate, short: remainingWh > 1e-6, windowSlots: n };
}
