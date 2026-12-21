// UI5 lane C (owner item 5, decision D5): the cost of tonight's charge, worked out half-hour by half-hour from the tariff layer's price lists (sensor.ecco_import_rates_ahead) and from
// nothing else. A figure only when EVERY half-hour of the window has a price; an estimate (a slot of today's rates standing in for tomorrow's) always says "Estimate, today's rates";
// otherwise "Not available, No verified tariff" and, when it is known, why. No number is ever invented.
import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCardModel } from "../src/model/card.ts";
import type { CardModel } from "../src/model/card.ts";
import { COPY } from "../src/copy.ts";
import { ASSUMED_EFFICIENCY, GRID_W_MAX, GRID_W_PER_A, readRatesAhead, windowCost } from "../src/model/cost.ts";
import type { RateSlot, RatesAhead } from "../src/model/cost.ts";
import { IDS, TZ, asStates, autoInputs, base, config, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";
import { violations } from "./support/lint.ts";

const T = (s: string): number => Date.parse(s) / 1000;
const HALF = 1800;

/** One slot per half-hour from `from` (epoch seconds) for `n` half-hours, at the prices in `p` (cycled). */
function slots(from: number, n: number, p: readonly number[]): RateSlot[] {
  return Array.from({ length: n }, (_, i) => ({ s: from + i * HALF, e: from + (i + 1) * HALF, p: p[i % p.length] as number }));
}
const rates = (published: RateSlot[], estimated: RateSlot[] = [], state: RatesAhead["state"] = "partial"): RatesAhead => ({ state, published, estimated });

// 20 Dec 2026, window 00:30 to 05:30 (GMT, so local = UTC): ten half-hours
const START = T("2026-12-20T00:30:00Z") * 1000;
const END = T("2026-12-20T05:30:00Z") * 1000;
const NOW_EARLY = T("2026-12-19T20:00:00Z") * 1000;
const FROM = T("2026-12-20T00:30:00Z");
const base2 = { startMs: START, endMs: END, nowMs: NOW_EARLY };

test("complete: every half-hour has a published price, the energy is spread at the charge power and costed slot by slot", () => {
  // 3 kWh at 2,000 W is 1,000 Wh a half-hour: three half-hours at 7, 7 and 30 p/kWh = 7 + 7 + 30 = 44 p
  const r = windowCost({ ...base2, rates: rates(slots(FROM, 10, [7, 7, 30, 7, 7, 7, 7, 7, 7, 7]), [], "complete"), gridKwh: 3, gridW: 2000 });
  assert.deepEqual(r, { kind: "priced", gbp: 0.44, estimate: false, short: false, windowSlots: 10 });
  // all of it in the first half-hour (6 kW for 30 min is 3 kWh)
  const fast = windowCost({ ...base2, rates: rates(slots(FROM, 10, [7])), gridKwh: 3, gridW: 6000 });
  assert.deepEqual(fast, { kind: "priced", gbp: 0.21, estimate: false, short: false, windowSlots: 10 });
});

test("partial with an estimate: a half-hour with no published price is priced by the estimated slot; the figure is an estimate only when money is taken from one", () => {
  const published = slots(FROM, 4, [7]); // 00:30 to 02:30
  const estimated = slots(FROM + 4 * HALF, 6, [20]); // 02:30 to 05:30
  // 3 kWh at 2,000 W is 1,000 Wh a half-hour: the charge is done by 02:00 on published prices; the estimated hours are priced (the window is covered) but carry no energy
  const early = windowCost({ ...base2, rates: rates(published, estimated), gridKwh: 3, gridW: 2000 });
  assert.deepEqual(early, { kind: "priced", gbp: 0.21, estimate: false, short: false, windowSlots: 10 });
  // 5 kWh at 1,000 W is 500 Wh a half-hour for ten half-hours: 4 x (0.5 kWh at 7 p) + 6 x (0.5 kWh at 20 p) = 14 + 60 = 74 p, and the estimated slots carry energy
  const slow = windowCost({ ...base2, rates: rates(published, estimated), gridKwh: 5, gridW: 1000 });
  assert.deepEqual(slow, { kind: "priced", gbp: 0.74, estimate: true, short: false, windowSlots: 10 });
});

test("a published price wins over an estimated one for the same half-hour; an estimated slot never replaces a published one", () => {
  const r = windowCost({ ...base2, rates: rates(slots(FROM, 10, [7]), slots(FROM, 10, [99])), gridKwh: 3, gridW: 6000 });
  assert.deepEqual(r, { kind: "priced", gbp: 0.21, estimate: false, short: false, windowSlots: 10 });
});

test("a hole in the window is Not available, even when the charge would be done before it (every half-hour needs a price)", () => {
  const list = slots(FROM, 10, [7]).filter((_, i) => i !== 6); // 03:30 to 04:00 is missing
  assert.deepEqual(windowCost({ ...base2, rates: rates(list), gridKwh: 3, gridW: 6000 }), { kind: "na", why: "gap" });
  // a slot that stops half-way through a half-hour leaves the rest unpriced too
  const short = slots(FROM, 10, [7]);
  short[9] = { ...(short[9] as RateSlot), e: (short[9] as RateSlot).s + 600 };
  assert.deepEqual(windowCost({ ...base2, rates: rates(short), gridKwh: 3, gridW: 6000 }), { kind: "na", why: "gap" });
});

test("no rates at all, or rates that cannot be read: Not available (no tariff); nothing is taken from another day", () => {
  assert.deepEqual(windowCost({ ...base2, rates: rates([], [], "none"), gridKwh: 3, gridW: 6000 }), { kind: "na", why: "no_tariff" });
  assert.deepEqual(windowCost({ ...base2, rates: rates([], [], "unavailable"), gridKwh: 3, gridW: 6000 }), { kind: "na", why: "no_tariff" });
  assert.deepEqual(windowCost({ ...base2, rates: rates([], [], "unreadable"), gridKwh: 3, gridW: 6000 }), { kind: "na", why: "no_tariff" });
  assert.deepEqual(windowCost({ ...base2, rates: rates([], []), gridKwh: 3, gridW: 6000 }), { kind: "na", why: "no_tariff" });
  // yesterday's prices at the same hours are not tonight's
  const other = slots(FROM - 86400, 10, [7]);
  assert.deepEqual(windowCost({ ...base2, rates: rates(other), gridKwh: 3, gridW: 6000 }), { kind: "na", why: "gap" });
});

test("a window that crosses midnight is walked across both days, each half-hour at its own day's price", () => {
  const start = T("2026-12-19T23:00:00Z") * 1000;
  const end = T("2026-12-20T02:00:00Z") * 1000;
  const today = slots(T("2026-12-19T23:00:00Z"), 2, [10]); // 23:00 to 24:00
  const tomorrow = slots(T("2026-12-20T00:00:00Z"), 4, [20]); // 00:00 to 02:00
  // 2 kWh at 1,000 W: 500 Wh a half-hour for four half-hours: 2 at 10 p and 2 at 20 p = 5 + 5 + 10 + 10 = 30 p
  const r = windowCost({ startMs: start, endMs: end, nowMs: T("2026-12-19T18:00:00Z") * 1000, rates: rates([...today, ...tomorrow]), gridKwh: 2, gridW: 1000 });
  assert.deepEqual(r, { kind: "priced", gbp: 0.3, estimate: false, short: false, windowSlots: 6 });
});

test("the walk starts now when the window is already open, and from the window's start when it has not opened", () => {
  const open = windowCost({ startMs: START, endMs: END, nowMs: T("2026-12-20T03:10:00Z") * 1000, rates: rates(slots(FROM + 5 * HALF, 5, [7])), gridKwh: 1, gridW: 1000 });
  assert.equal(open.kind, "priced", "03:10 to 05:30 is all that has to be priced");
  assert.equal((open as { windowSlots: number }).windowSlots, 5, "03:10 to 03:30, then four half-hours");
  // no start time (a manual finish): the walk starts now
  const manual = windowCost({ startMs: null, endMs: END, nowMs: T("2026-12-20T04:30:00Z") * 1000, rates: rates(slots(FROM + 8 * HALF, 2, [7])), gridKwh: 1, gridW: 1000 });
  assert.equal(manual.kind, "priced");
  assert.equal((manual as { windowSlots: number }).windowSlots, 2);
});

test("a window too short to add it all costs what it can add, and says so", () => {
  const r = windowCost({ ...base2, rates: rates(slots(FROM, 10, [10])), gridKwh: 100, gridW: 1000 });
  assert.equal(r.kind, "priced");
  assert.equal((r as { short: boolean }).short, true);
  assert.equal((r as { gbp: number }).gbp, 0.5, "5 kWh at 10 p");
});

test("a negative rate, no window, no energy and no charge power are Not available with their own reason, never a number", () => {
  const neg = slots(FROM, 10, [7]);
  neg[2] = { ...(neg[2] as RateSlot), p: -1 };
  assert.deepEqual(windowCost({ ...base2, rates: rates(neg), gridKwh: 3, gridW: 2000 }), { kind: "na", why: "negative" });
  assert.deepEqual(windowCost({ ...base2, endMs: null, rates: rates(slots(FROM, 10, [7])), gridKwh: 3, gridW: 2000 }), { kind: "na", why: "no_window" });
  assert.deepEqual(windowCost({ ...base2, nowMs: END + 1, rates: rates(slots(FROM, 10, [7])), gridKwh: 3, gridW: 2000 }), { kind: "na", why: "no_window" });
  assert.deepEqual(windowCost({ ...base2, rates: rates(slots(FROM, 10, [7])), gridKwh: null, gridW: 2000 }), { kind: "na", why: "no_energy" });
  assert.deepEqual(windowCost({ ...base2, rates: rates(slots(FROM, 10, [7])), gridKwh: 0, gridW: 2000 }), { kind: "na", why: "no_energy" });
  assert.deepEqual(windowCost({ ...base2, rates: rates(slots(FROM, 10, [7])), gridKwh: 3, gridW: null }), { kind: "na", why: "no_power" });
});

test("the sensor is read as the contract says: published always, estimated only while the sensor says estimates may be used; a state it does not know is unreadable", () => {
  const id = "sensor.ecco_import_rates_ahead";
  const st = (state: string, attributes: Record<string, unknown> = {}) => asStates({ [id]: { state, attributes } });
  const pub = [{ s: 1, e: 2, p: 7 }, { s: 3, e: 2, p: 7 }, { s: "x", e: 2, p: 7 }];
  const a = readRatesAhead(st("partial", { published: pub, estimated: [{ s: 5, e: 6, p: 9 }], estimate_reason: "OK" }), id);
  assert.equal(a.state, "partial");
  assert.deepEqual(a.published, [{ s: 1, e: 2, p: 7 }], "a slot that ends before it starts, or is not numbers, is dropped");
  assert.deepEqual(a.estimated, [{ s: 5, e: 6, p: 9 }]);
  assert.deepEqual(readRatesAhead(st("partial", { published: pub, estimated: [{ s: 5, e: 6, p: 9 }], estimate_reason: "TODAY_INCOMPLETE" }), id).estimated, []);
  assert.deepEqual(readRatesAhead(st("complete", { published: pub, estimated: [{ s: 5, e: 6, p: 9 }], estimate_reason: "NOT_NEEDED" }), id).estimated, []);
  assert.equal(readRatesAhead(st("unavailable"), id).state, "unavailable");
  assert.equal(readRatesAhead(asStates({}), id).state, "unavailable");
  assert.equal(readRatesAhead(st("weird"), id).state, "unreadable");
  assert.equal(readRatesAhead(st("none"), id).state, "none");
  assert.deepEqual(readRatesAhead(st("complete", { published: "no" }), id).published, []);
});

// ---- through the card: the tile ----------------------------------------------------------------------------------------------------------------

const D14 = Date.parse("2026-12-14T02:10:00Z");
const run = (s: States): CardModel => buildCardModel(config(), asStates(s), D14, TZ);
const withRates = (published: RateSlot[], estimated: RateSlot[], state: string, reason: string): States =>
  patch(base(), { [IDS.import_rates_ahead]: { state, attributes: { published, estimated, estimate_reason: reason, estimate_label: COPY.cost.estimateLabel } } });
const DAY = T("2026-12-14T00:00:00Z"); // 00:00 to 06:00 of the fixture night (the window 00:30 to 05:30, open now at 02:10)

test("the tile with complete published prices: a figure, 'At the published rates', battery charge only", () => {
  // 57.4 % to 80 %: 3,500 Wh into the battery, 3,889 Wh from the grid at 60 A (3,210 W) from 02:10
  const m = run(withRates(slots(DAY, 12, [7]), [], "complete", "NOT_NEEDED"));
  assert.deepEqual(m.hero.cost, { label: "Cost of tonight", value: "about GBP 0.27", sub: "At the published rates", why: "Battery charge only, no standing charge and no house use." });
});

test("the tile with an estimate: 'Estimate, today's rates' whenever an estimated slot is used, and why", () => {
  const m = run(withRates(slots(DAY, 6, [7]), slots(DAY + 6 * HALF, 6, [7]), "partial", "OK"));
  assert.equal(m.hero.cost?.sub, "Estimate, today's rates");
  assert.equal(m.hero.cost?.value, "about GBP 0.27");
  assert.equal(m.hero.cost?.why, "Battery charge only, no standing charge and no house use. Tomorrow's rates are not all published yet.");
});

test("the tile never replaces 'No verified tariff' without a price for every half-hour: a hole, no list, an unavailable sensor, a state it does not know", () => {
  const hole = slots(DAY, 12, [7]).filter((_, i) => i !== 8);
  const gap = run(withRates(hole, [], "partial", "NOT_NEEDED"));
  assert.deepEqual(gap.hero.cost, { label: "Cost of tonight", value: "Not available", sub: "No verified tariff", why: "Rates are missing for part of the charging window, so no cost is worked out." });
  for (const s of [base(), withRates([], [], "none", "NOT_NEEDED"), patch(base(), { [IDS.import_rates_ahead]: "unavailable" }), patch(base(), { [IDS.import_rates_ahead]: "weird" })]) {
    assert.deepEqual(run(s).hero.cost, { label: "Cost of tonight", value: "Not available", sub: "No verified tariff" });
  }
});

test("the tile says why when the energy or the current is unknown, and shows no figure for a finished or empty plan", () => {
  const priced = (extra: Record<string, string | null>) => run(patch(withRates(slots(DAY, 12, [7]), [], "complete", "NOT_NEEDED"), extra));
  // no battery size and no automatic-law inputs: the points are known, the kWh are not
  const noCapacity = priced({ [IDS.auto_inputs]: "BAD;WINDOW_UNDERIVABLE;x", [IDS.battery_capacity]: "unavailable" });
  assert.equal(noCapacity.hero.cost?.value, "Not available");
  assert.equal(noCapacity.hero.cost?.why, "The energy to add cannot be worked out: the battery size or level is not known.");
  assert.equal(priced({ [IDS.request_current]: "unavailable" }).hero.cost?.why, "The charging current is not known, so the cost cannot be worked out.");
  // the target is reached: nothing to add and no cost line
  const done = priced({ [IDS.auto_inputs]: autoInputs({ done: 1, soc: 80.2, whneed: 0 }) });
  assert.deepEqual(done.hero.cost, { label: "Cost of tonight", value: "Not available", sub: "No verified tariff" });
});

test("the tile shows no figure while Skip tonight or Hold battery is on, or the charge is held: the plain Not available tile, as with the Expected finish row", () => {
  const full = withRates(slots(DAY, 12, [7]), [], "complete", "NOT_NEEDED");
  assert.equal(run(full).hero.cost?.value, "about GBP 0.27", "without an override the same rates give a figure");
  const legacy = { label: "Cost of tonight", value: "Not available", sub: "No verified tariff" };
  const skip = run(patch(full, { [IDS.start_inhibit]: "SKIP_TONIGHT" }));
  assert.equal(skip.hero.state, "skipped");
  assert.deepEqual(skip.hero.cost, legacy);
  const hold = run(patch(full, { [IDS.start_inhibit]: "HOLD_BATTERY" }));
  assert.equal(hold.hero.state, "held_off");
  assert.deepEqual(hold.hero.cost, legacy);
  const held = run(patch(full, { [IDS.plan_export_hold]: { state: "held", attributes: { held_by: ["hold_battery"] } } }));
  assert.equal(held.hero.state, "held_off");
  assert.deepEqual(held.hero.cost, legacy);
});

test("the cost tile is Production text, and its figure carries the Estimate kind in the card", () => {
  const m = run(withRates(slots(DAY, 6, [7]), slots(DAY + 6 * HALF, 6, [7]), "partial", "OK"));
  for (const t of [m.hero.cost?.label, m.hero.cost?.value, m.hero.cost?.sub, m.hero.cost?.why]) assert.deepEqual(violations(t ?? ""), [], t);
  for (const w of Object.values(COPY.cost.why)) assert.deepEqual(violations(w), [], w);
  assert.equal(COPY.cost.estimateLabel, "Estimate, today's rates");
  assert.equal(GRID_W_PER_A, 53.5);
  assert.equal(GRID_W_MAX, 8985);
  assert.equal(ASSUMED_EFFICIENCY, 0.9);
});
