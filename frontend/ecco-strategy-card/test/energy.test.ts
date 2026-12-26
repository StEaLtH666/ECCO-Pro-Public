// Energy tiles, cost bounds and every honest fallback; the Gentle working figures; confidence; the sun curve; tomorrow's weather.
import assert from "node:assert/strict";
import { test } from "node:test";
import { readAutoInputs } from "../src/model/autoInputs.ts";
import { LEVEL_BARS, LEVEL_WORD, lowestOf, notRated } from "../src/model/confidence.ts";
import { costBounds, gridKwhOf, solarTomorrow, todayTiles, tomorrowTiles, tomorrowWeather } from "../src/model/energy.ts";
import type { WeatherInputs } from "../src/model/energy.ts";
import { readIntel, stripFigures } from "../src/model/intel.ts";
import { sunCurve } from "../src/model/sun.ts";
import { COPY } from "../src/copy.ts";
import { ENTITIES, NOW, TZ, autoInputs, baseStates, config, richAdvice, s, withAttr } from "./support.ts";
import type { States } from "../../ecco-design/src/types.ts";

const ID = ENTITIES.gentle_auto_inputs;

// ---- the Gentle working figures ---------------------------------------------------------------------------------------------------------

test("auto_inputs: exactly 23 fields with an OK first field, else not read", () => {
  const ok = readAutoInputs({ [ID]: s(autoInputs()) }, ID);
  assert.deepEqual(ok, { ok: true, targetPct: 80, levelPct: 57, kwhToAdd: 7.3, efficiency: 0.9, done: false });
  const done = readAutoInputs({ [ID]: s(autoInputs({ done: 1 })) }, ID);
  assert.ok(done.ok && done.done === true);
  const bad = readAutoInputs({ [ID]: s("BAD;SOC_UNKNOWN;the battery level is not known") }, ID);
  assert.equal(bad.ok, false);
  const fields = autoInputs().split(";");
  assert.equal(readAutoInputs({ [ID]: s(fields.slice(0, 22).join(";")) }, ID).ok, false, "22 fields: the positional order cannot be trusted");
  assert.equal(readAutoInputs({ [ID]: s([...fields, "9"].join(";")) }, ID).ok, false, "24 fields");
  assert.equal(readAutoInputs({ [ID]: s(["BAD", ...fields.slice(1)].join(";")) }, ID).ok, false);
  assert.equal(readAutoInputs({ [ID]: s("unavailable") }, ID).ok, false);
  assert.equal(readAutoInputs({}, ID).ok, false);
  assert.equal(readAutoInputs({}, undefined).ok, false);
});

test("auto_inputs: a field that is not a plain decimal is null, never a number", () => {
  const f = autoInputs().split(";");
  f[10] = "7300 Wh";
  f[3] = "";
  f[17] = "1.5";
  const r = readAutoInputs({ [ID]: s(f.join(";")) }, ID);
  assert.ok(r.ok);
  if (r.ok) {
    assert.equal(r.kwhToAdd, null);
    assert.equal(r.levelPct, null);
    assert.equal(r.efficiency, null, "an efficiency above 1 is not an efficiency");
  }
});

// ---- Today's tiles ------------------------------------------------------------------------------------------------------------------------

const tile = (tiles: ReturnType<typeof todayTiles>, key: string) => tiles.find((t) => t.key === key) as NonNullable<ReturnType<typeof todayTiles>[number]>;

test("Today: charged and import are Measured, still to add is an Estimate with the points to go, solar so far sits beside the forecast", () => {
  const states = baseStates(NOW);
  const t = todayTiles(states, config(), readAutoInputs(states, ID));
  assert.deepEqual(t.map((x) => x.key), ["charged", "to-add", "import", "solar"]);
  assert.equal(tile(t, "charged").figure.n, "5.3");
  assert.equal(tile(t, "charged").kindLabel, "Measured");
  assert.equal(tile(t, "import").figure.n, "7.3");
  assert.equal(tile(t, "import").kindLabel, "Measured");
  const add = tile(t, "to-add");
  assert.equal(add.figure.n, "7.3");
  assert.equal(add.figure.state, "estimate", "an estimate carries the tilde and the dotted underline");
  assert.equal(add.kindLabel, "Estimate");
  assert.equal(add.sub, "23 points to go");
  const sol = tile(t, "solar");
  assert.equal(sol.figure.n, "0.4");
  assert.equal(sol.sub, "of 3.8 kWh forecast today");
});

test("Today: a counter or the Gentle figures that cannot be read print no digit, say why at figure size, and carry no kind label", () => {
  const states = baseStates(NOW, {
    [ENTITIES.energy_battery_charge_today]: s("unavailable"),
    [ENTITIES.energy_grid_import_today]: s("unknown"),
    [ENTITIES.energy_pv_today]: s("12 kWh"),
    [ENTITIES.gentle_auto_inputs]: s("BAD;HOUSE_UNKNOWN;the house load is not known"),
  });
  const t = todayTiles(states, config(), readAutoInputs(states, ID));
  for (const k of ["charged", "to-add", "import", "solar"]) {
    const x = tile(t, k);
    assert.equal(x.figure.hasValue, false, k);
    assert.equal(x.figure.n, "Not available", k);
    assert.equal(x.kindLabel, null, k);
    assert.ok(x.sub.length > 5, `${k}: the reason is printed`);
    assert.ok(!/\d/.test(x.figure.n), k);
  }
  assert.equal(tile(t, "import").figure.state, "unknown", "unknown is not unavailable");
  assert.equal(tile(t, "charged").figure.state, "unavailable");
  const noForecast = todayTiles(baseStates(NOW, { [ENTITIES.solar_today]: s("unavailable") }), config(), { ok: false, reason: "x" });
  assert.equal(tile(noForecast, "solar").sub, COPY.tiles.solarSoFar.subNoForecast, "no forecast to compare: said, not defaulted to 0");
});

test("Today: the target already reached is 0.0 kWh still to add; no entity set up is 'not set up', never a zero", () => {
  const states = baseStates(NOW, { [ENTITIES.gentle_auto_inputs]: s(autoInputs({ done: 1 })) });
  assert.equal(tile(todayTiles(states, config(), readAutoInputs(states, ID)), "to-add").sub, COPY.tiles.toAdd.subDone);
  const bare = config({ entities: {} });
  const t = todayTiles({}, bare, readAutoInputs({}, undefined));
  for (const x of t) assert.equal(x.figure.hasValue, false);
  assert.equal(tile(t, "charged").sub, COPY.tiles.notSetUp);
});

// ---- Tomorrow's tiles ---------------------------------------------------------------------------------------------------------------------

const WEATHER: WeatherInputs = { daily: [{ datetime: "2030-01-16T12:00:00+00:00", condition: "sunny", temperature: 4, templow: 1 }, { datetime: "2030-01-17T12:00:00+00:00", condition: "cloudy", temperature: 9.4, templow: 5.6, precipitation: 3.44 }], tz: TZ, tempUnit: "\u00b0C", precipUnit: "mm" };

test("tomorrowWeather: the entry for tomorrow's own date, with the unit stripped to ASCII; none is none", () => {
  const w = tomorrowWeather(WEATHER, "2030-01-17");
  assert.deepEqual(w, { condition: "Cloudy", highText: "9", lowText: "6", rainText: ", rain 3.4 mm", detail: "9 / 6 C, rain 3.4 mm" });
  assert.equal(tomorrowWeather(WEATHER, "2030-01-20"), null, "no entry for that day is never replaced by another day's");
  assert.equal(tomorrowWeather({ ...WEATHER, daily: null }, "2030-01-17"), null);
  const noUnit = tomorrowWeather({ ...WEATHER, tempUnit: null, precipUnit: null }, "2030-01-17");
  assert.equal(noUnit?.detail, null, "a number with no unit is not printed");
  const bad = tomorrowWeather({ ...WEATHER, daily: [{ datetime: "garbage", condition: "sunny" }] }, "2030-01-17");
  assert.equal(bad, null);
});

test("Tomorrow: solar (Forecast), the morning level (Forecast, estimate styling), grid energy (Forecast) and the weather (Forecast)", () => {
  const states = richAdvice(baseStates(NOW), { grid_charge_kwh: 3.8 });
  const intel = readIntel(states, NOW);
  const w = tomorrowWeather(WEATHER, "2030-01-17");
  const t = tomorrowTiles(states, config(), intel, w, true);
  const by = (k: string) => t.find((x) => x.key === k) as (typeof t)[number];
  assert.deepEqual(t.map((x) => x.key), ["solar", "morning", "grid", "weather"]);
  assert.equal(by("solar").figure.n, "9.8", "ECCO's own corrected figure, not the weather services' 4.4");
  assert.equal(by("solar").sub, "ECCO's corrected figure. Likely 6.1 to 12.4 kWh. Weather services say 4.4 kWh. Confidence: Low.");
  assert.equal(by("solar").kindLabel, "Forecast");
  assert.equal(by("morning").figure.n, "72");
  assert.equal(by("morning").figure.unit, "%");
  assert.equal(by("morning").figure.state, "estimate");
  assert.equal(by("grid").figure.n, "3.8");
  assert.equal(by("weather").figure.n, "Cloudy");
  assert.equal(by("weather").sub, "9 / 6 C, rain 3.4 mm");
  for (const x of t) assert.equal(x.kindLabel, "Forecast");
});

test("Tomorrow: grid energy not stated is 'Not available' with the window-start explanation, not a zero", () => {
  const states = baseStates(NOW);
  const intel = readIntel(states, NOW);
  assert.equal(gridKwhOf(intel), null, "the fixture's advice states no grid energy");
  const t = tomorrowTiles(states, config(), intel, null, false);
  const g = t.find((x) => x.key === "grid") as (typeof t)[number];
  assert.equal(g.figure.n, "Not available");
  assert.equal(g.sub, COPY.tiles.gridEnergy.na);
  assert.equal(g.kindLabel, null);
  const wx = t.find((x) => x.key === "weather") as (typeof t)[number];
  assert.equal(wx.figure.hasValue, false);
  assert.match(wx.sub, /not arrived yet/);
});

test("Tomorrow: with no current advice (stale, paused, blocked) no morning figure and no grid figure is printed", () => {
  const states = baseStates(NOW);
  states["sensor.ecco_intel_status"] = { state: "STALE", attributes: { ...(states["sensor.ecco_intel_status"]?.attributes as object), status: "STALE" } };
  const intel = readIntel(states, NOW);
  const t = tomorrowTiles(states, config(), intel, null, false);
  for (const k of ["morning", "grid"]) {
    const x = t.find((y) => y.key === k) as (typeof t)[number];
    assert.equal(x.figure.hasValue, false, k);
    assert.ok(!/\d/.test(x.figure.n), k);
  }
});

test("Tomorrow: a solar forecast that cannot be read is not available, and one that is not set up says so", () => {
  // neither the corrected figure nor the weather services' figure can be read: nothing is printed
  const noPv = baseStates(NOW, { [ENTITIES.solar_tomorrow]: s("unavailable") });
  delete noPv["sensor.ecco_intel_pv_tomorrow"];
  const bad = tomorrowTiles(noPv, config(), readIntel(noPv, NOW), null, false);
  const badSolar = bad.find((x) => x.key === "solar") as (typeof bad)[number];
  assert.equal(badSolar.figure.hasValue, false);
  assert.equal(badSolar.sub, COPY.tiles.solarForecast.cannotRead);
  const bare = tomorrowTiles({}, config({ entities: {} }), readIntel({}, NOW), null, false);
  assert.equal((bare.find((x) => x.key === "solar") as (typeof bare)[number]).sub, COPY.tiles.notSetUp);
  // the weather services' figure cannot be read but ECCO's corrected one can: the corrected figure stands alone, with no secondary text
  const only = tomorrowTiles(baseStates(NOW, { [ENTITIES.solar_tomorrow]: s("unavailable") }), config(), readIntel(baseStates(NOW), NOW), null, false);
  const o = only.find((x) => x.key === "solar") as (typeof only)[number];
  assert.equal(o.figure.n, "9.8");
  assert.equal(o.sub, "ECCO's corrected figure. Likely 6.1 to 12.4 kWh. Confidence: Low.");
});

// ---- tomorrow's solar: one figure for one day --------------------------------------------------------------------------------------------

const PV = "sensor.ecco_intel_pv_tomorrow";
const UNC = "Weather services' figure, not corrected by ECCO.";
const solarOf = (st: States, tmw: string | null = "2030-01-17") => solarTomorrow(st, config(), readIntel(st, NOW), tmw);
const solarTile = (st: States, tmw: string | null = "2030-01-17") => {
  const intel = readIntel(st, NOW);
  const t = tomorrowTiles(st, config(), intel, null, true, TZ, solarTomorrow(st, config(), intel, tmw));
  return t.find((x) => x.key === "solar") as (typeof t)[number];
};

test("Tomorrow's solar, corrected item OK: the corrected figure with its range and confidence; the weather services' figure is secondary text only", () => {
  const sol = solarOf(baseStates(NOW));
  assert.deepEqual([sol.kind, sol.kwh, sol.range, sol.basis, sol.confidence, sol.degraded, sol.providerKwh, sol.reason], ["corrected", 9.8, [6.1, 12.4], "corrected", "LOW", false, 4.4, null]);
  const t = solarTile(baseStates(NOW));
  assert.deepEqual([t.figure.n, t.figure.unit, t.kindLabel, t.label], ["9.8", "kWh", "Forecast", "Solar forecast"]);
  assert.equal(t.sub, "ECCO's corrected figure. Likely 6.1 to 12.4 kWh. Weather services say 4.4 kWh. Confidence: Low.");
  // the day the figure states is checked when it states one: tomorrow's own date is fine
  const day = withAttr(baseStates(NOW), PV, { advice: { day: "2030-01-17", source: "forecast_source", ratio: 0.62, usable: true } });
  assert.equal(solarOf(day).kind, "corrected");
  assert.equal(solarOf(day).basis, "corrected");
});

test("Tomorrow's solar, no corrected figure: the weather services' figure, marked as not corrected, with the reason (blocked, not enough data, withheld, no advice, missing)", () => {
  const reasons: [string, States, string][] = [
    ["blocked", withAttr(baseStates(NOW), PV, { status: "BLOCKED", blockers: [{ code: "INPUT_NOT_FRESH", text: "x" }] }), "ECCO Intelligence has this figure blocked."],
    ["not enough data", withAttr(baseStates(NOW), PV, { status: "INSUFFICIENT_DATA" }), COPY.tiles.why.insufficient],
    ["withheld", withAttr(baseStates(NOW), PV, { status: "WITHHELD" }), COPY.tiles.why.withheld],
    ["no advice", withAttr(baseStates(NOW), PV, { status: "NO_ADVICE" }), COPY.tiles.why.noAdvice],
    ["missing", (() => { const m = baseStates(NOW); delete m[PV]; return m; })(), COPY.tiles.why.none],
    ["figure says it is not usable", withAttr(baseStates(NOW), PV, { advice: { usable: false } }), COPY.tiles.why.insufficient],
    ["figure is for another day", withAttr(baseStates(NOW), PV, { advice: { day: "2030-01-16" } }), COPY.tiles.why.otherDay],
  ];
  for (const [name, st, why] of reasons) {
    const sol = solarOf(st);
    assert.equal(sol.kind, "uncorrected", name);
    assert.equal(sol.kwh, 4.4, name);
    assert.deepEqual([sol.range, sol.basis, sol.confidence], [null, null, null], name);
    assert.equal(sol.reason, why, name);
    const t = solarTile(st);
    assert.equal(t.figure.n, "4.4", name);
    assert.equal(t.kindLabel, "Forecast", name);
    assert.equal(t.sub, `${UNC} ${why}`, name);
    assert.ok(t.sub.length <= 200, name);
  }
  // an item whose figure is withheld by the card's own null rule (a state without advice) reads the same way
  const stripped = stripFigures(readIntel(baseStates(NOW), NOW));
  const sol = solarTomorrow(baseStates(NOW), config(), stripped, "2030-01-17");
  assert.deepEqual([sol.kind, sol.kwh], ["uncorrected", 4.4]);
});

test("Tomorrow's solar, degraded inputs and an estimate from recent days: still the corrected item's figure, with the caution said", () => {
  const degraded = withAttr(baseStates(NOW), "sensor.ecco_intel_data_quality", {}, "DEGRADED");
  const d = solarOf(degraded);
  assert.deepEqual([d.kind, d.kwh, d.degraded], ["corrected", 9.8, true]);
  assert.equal(solarTile(degraded).sub, "ECCO's corrected figure. Likely 6.1 to 12.4 kWh. Weather services say 4.4 kWh. Confidence: Low. Data quality is degraded.");
  const recent = withAttr(baseStates(NOW), PV, { advice: { source: "persistence", usable: true } });
  const r = solarOf(recent);
  assert.deepEqual([r.kind, r.basis], ["corrected", "recent_days"]);
  assert.equal(solarTile(recent).sub, "ECCO's estimate from recent days, not corrected from a forecast. Likely 6.1 to 12.4 kWh. Weather services say 4.4 kWh. Confidence: Low.");
});

test("Tomorrow's solar, odd inputs: a range that does not hold the figure is not printed; a negative or unreadable blend is not used; neither readable is not available", () => {
  const off = withAttr(baseStates(NOW), PV, { p10: 11, p90: 12 });
  assert.equal(solarOf(off).range, null, "a median outside its own range is not a range");
  assert.equal(solarTile(off).sub, "ECCO's corrected figure. Weather services say 4.4 kWh. Confidence: Low.");
  const noBand = withAttr(baseStates(NOW), PV, { p10: null, p90: null });
  assert.equal(solarOf(noBand).range, null);
  const negative = baseStates(NOW, { [ENTITIES.solar_tomorrow]: s("-3") });
  assert.equal(solarOf(negative).providerKwh, null, "a negative weather figure is not a figure");
  assert.ok(!solarTile(negative).sub.includes("Weather services say"));
  const negBlendNoPv = withAttr(negative, PV, { status: "BLOCKED" });
  assert.deepEqual([solarOf(negBlendNoPv).kind, solarOf(negBlendNoPv).kwh], ["none", null]);
  assert.equal(solarTile(negBlendNoPv).figure.hasValue, false);
  assert.ok(!/\d/.test(solarTile(negBlendNoPv).figure.n));
  const zero = baseStates(NOW, { [ENTITIES.solar_tomorrow]: s("0") });
  assert.equal(solarOf(withAttr(zero, PV, { status: "BLOCKED" })).kwh, 0, "zero kWh is a figure, not a missing one");
  // without the card's own date of tomorrow the day cannot be checked: a figure that states no day is accepted, one that states a day is judged only against a date
  assert.equal(solarOf(withAttr(baseStates(NOW), PV, { advice: { day: "2030-01-16" } }), null).kind, "corrected");
});

// ---- cost -----------------------------------------------------------------------------------------------------------------------------

test("cost bounds: grid energy times the day's lowest and highest rate, as pounds with two decimals", () => {
  const states = baseStates(NOW);
  const c = costBounds(states, config(), "tomorrow", 4, "next");
  assert.equal(c.between, "between GBP 0.30 and GBP 1.19");
  assert.equal(c.reason, null);
  assert.equal(c.note, COPY.cost.note);
  assert.equal(c.label, COPY.cost.labelTomorrow);
  const t = costBounds(states, config(), "today", 3, "today");
  assert.equal(t.between, "between GBP 0.23 and GBP 0.89");
  assert.equal(t.label, COPY.cost.labelToday);
});

test("cost fallbacks: no tariff, rates not published, energy not stated, a negative rate; each says why and prints no price", () => {
  const cfg = config();
  const cases: [string, States, number | null, "next" | "today", "today" | "tomorrow", string][] = [
    ["tomorrow: not all published and today's rates unreadable", baseStates(NOW, { [ENTITIES.tariff_ready]: s("off"), [ENTITIES.today_peak_rate]: s("unavailable") }), 4, "next", "tomorrow", COPY.cost.noTariffTomorrow],
    ["tomorrow: ready flag unreadable and today's rates unreadable", baseStates(NOW, { [ENTITIES.tariff_ready]: s("unavailable"), [ENTITIES.today_cheap_rate]: s("unknown") }), 4, "next", "tomorrow", COPY.cost.noTariffTomorrow],
    ["tomorrow: not all published, today's highest below its lowest", baseStates(NOW, { [ENTITIES.tariff_ready]: s("off"), [ENTITIES.today_peak_rate]: s("5") }), 4, "next", "tomorrow", COPY.cost.noTariffTomorrow],
    ["tomorrow: ready, but a rate is unreadable", baseStates(NOW, { [ENTITIES.next_day_max_rate]: s("unknown") }), 4, "next", "tomorrow", COPY.cost.noTariffTomorrowRead],
    ["tomorrow: ready, but highest below lowest", baseStates(NOW, { [ENTITIES.next_day_max_rate]: s("5") }), 4, "next", "tomorrow", COPY.cost.noTariffTomorrowRead],
    ["tomorrow: energy not stated", baseStates(NOW), null, "next", "tomorrow", COPY.cost.noEnergy],
    ["tomorrow: negative energy", baseStates(NOW), -1, "next", "tomorrow", COPY.cost.noEnergy],
    ["tomorrow: a negative rate", baseStates(NOW, { [ENTITIES.next_day_min_rate]: s("-2.5") }), 4, "next", "tomorrow", COPY.cost.negative],
    ["today: no verified tariff", baseStates(NOW, { [ENTITIES.today_cheap_rate]: s("unavailable") }), 3, "today", "today", COPY.cost.noTariffToday],
    ["today: energy not stated", baseStates(NOW), null, "today", "today", COPY.cost.noEnergy],
  ];
  for (const [name, st, kwh, pair, which, reason] of cases) {
    const c = costBounds(st, cfg, which, kwh, pair);
    assert.equal(c.between, null, name);
    assert.equal(c.reason, reason, name);
    assert.equal(c.note, null, name);
  }
  const bare = costBounds({}, config({ entities: {} }), "tomorrow", 4, "next");
  assert.equal(bare.between, null, "nothing set up: no price");
  assert.equal(bare.reason, COPY.cost.notSetUpTomorrow);
});

test("UI5 D5: tomorrow's import rates not all published gives a labelled ESTIMATE from today's lowest and highest rate; never a number from nothing", () => {
  const cfg = config();
  for (const ready of ["off", "unavailable", "unknown"]) {
    const c = costBounds(baseStates(NOW, { [ENTITIES.tariff_ready]: s(ready) }), cfg, "tomorrow", 4, "next");
    assert.equal(c.between, "between GBP 0.30 and GBP 1.19", ready);   // 4 kWh x 7.5p and x 29.8p: today's pair
    assert.equal(c.kindWord, "Estimate, today's rates", ready);
    assert.equal(c.note, COPY.cost.noteTodayRates, ready);
    assert.equal(c.reason, null);
  }
  const full = costBounds(baseStates(NOW), cfg, "tomorrow", 4, "next");
  assert.equal(full.kindWord, "Estimate", "complete rates: the plain label and note");
  assert.equal(full.note, COPY.cost.note);
  // tomorrow's own pair is used whenever it is complete, whatever today's was
  const other = costBounds(baseStates(NOW, { [ENTITIES.next_day_min_rate]: s("10"), [ENTITIES.next_day_max_rate]: s("20") }), cfg, "tomorrow", 4, "next");
  assert.equal(other.between, "between GBP 0.40 and GBP 0.80");
  // no ready sensor set up on the dashboard: that is said, not guessed from today's rates
  const unset = costBounds(baseStates(NOW), config({ entities: { ...ENTITIES, tariff_ready: undefined } }), "tomorrow", 4, "next");
  assert.equal(unset.between, null);
  assert.equal(unset.reason, COPY.cost.notSetUpTomorrow);
  // no energy: nothing to price, whatever the rates
  assert.equal(costBounds(baseStates(NOW, { [ENTITIES.tariff_ready]: s("off") }), cfg, "tomorrow", null, "next").reason, COPY.cost.noEnergy);
  // a negative rate today is not priced either
  assert.equal(costBounds(baseStates(NOW, { [ENTITIES.tariff_ready]: s("off"), [ENTITIES.today_cheap_rate]: s("-1") }), cfg, "tomorrow", 4, "next").reason, COPY.cost.negative);
});

test("UI5 L6-E: the morning tile says when the level is read for, the likely range and the confidence, each only when published", () => {
  const withMorning = (attrs: Record<string, unknown>, advice: Record<string, unknown> | null): States => {
    const id = "sensor.ecco_intel_predicted_morning_soc";
    const st = baseStates(NOW);
    const cur = st[id] as { state: string; attributes: Record<string, unknown> };
    return { ...st, [id]: { state: cur.state, attributes: { ...cur.attributes, ...attrs, ...(advice ? { advice } : {}) } } };
  };
  const tile = (st: States, tz: string | null = TZ) => tomorrowTiles(st, config(), readIntel(st, NOW), null, true, tz).find((x) => x.key === "morning") as ReturnType<typeof tomorrowTiles>[number];
  const full = tile(withMorning({ p10: 85.4, p90: 92.6 }, { at: "2030-01-17T09:00:00+00:00", status: "OK" }));
  assert.equal(full.figure.n, "72");
  assert.equal(full.sub, "At 09:00, after the charge. Likely 85 to 93 %. Confidence: Medium.");
  const noBand = tile(withMorning({ p10: null, p90: null }, { at: "2030-01-17T09:00:00+00:00" }));
  assert.equal(noBand.sub, "At 09:00, after the charge. Confidence: Medium.");
  const noAt = tile(withMorning({ p10: 70, p90: 75 }, { blocker_codes: [] }));
  assert.equal(noAt.sub, "After the charge. Likely 70 to 75 %. Confidence: Medium.");
  const noTz = tile(withMorning({}, { at: "2030-01-17T09:00:00+00:00" }), null);
  assert.equal(noTz.sub, "After the charge. Confidence: Medium.");
  const summer = tile(withMorning({}, { at: "2030-07-17T08:00:00+00:00" }));
  assert.equal(summer.sub, "At 09:00, after the charge. Confidence: Medium.", "the time is the local clock of the zone (BST)");
  // an inverted or half band is not a range
  assert.equal(tile(withMorning({ p10: 90, p90: 80 }, null)).sub, "After the charge. Confidence: Medium.");
  assert.equal(tile(withMorning({ p10: 80, p90: null }, null)).sub, "After the charge. Confidence: Medium.");
  // no figure: no range either, the reason stays
  const gone = baseStates(NOW, { [ENTITIES.gentle_active]: s("off") });
  gone["sensor.ecco_intel_predicted_morning_soc"] = { state: "unknown", attributes: { ...(gone["sensor.ecco_intel_predicted_morning_soc"] as { attributes: Record<string, unknown> }).attributes, status: "INSUFFICIENT_DATA", p10: 1, p90: 2 } };
  assert.equal(tile(gone).figure.hasValue, false);
});

// ---- confidence -----------------------------------------------------------------------------------------------------------------------

test("confidence: the lowest of the parts, with the parts' own words; any part not rated makes the whole not rated", () => {
  const c = lowestOf([{ label: "charge target", level: "HIGH" }, { label: "solar", level: "MEDIUM" }, { label: "overnight use", level: "MEDIUM" }]);
  assert.equal(c.level, "MEDIUM");
  assert.equal(c.n, LEVEL_BARS.MEDIUM);
  assert.equal(c.word, "Medium");
  assert.deepEqual(c.parts.map((p) => `${p.label} ${p.word}`), ["charge target High", "solar Medium", "overnight use Medium"]);
  assert.equal(c.rated, true);
  assert.equal(lowestOf([{ label: "a", level: "HIGH" }, { label: "b", level: "LOW" }, { label: "c", level: "MEDIUM" }]).word, "Low");
  assert.equal(lowestOf([{ label: "a", level: "HIGH" }, { label: "b", level: "INSUFFICIENT" }]).word, LEVEL_WORD.INSUFFICIENT);
  const missing = lowestOf([{ label: "a", level: "HIGH" }, { label: "b", level: null }]);
  assert.equal(missing.word, "Not rated");
  assert.equal(missing.n, 0);
  assert.equal(missing.level, null, "a missing part is never read as high");
  assert.equal(missing.rated, false);
  assert.deepEqual(missing.parts.map((p) => p.word), ["High", "not rated"]);
  assert.equal(lowestOf([]).word, "Not rated");
  const n = notRated();
  assert.deepEqual([n.n, n.word, n.level, n.rated], [0, "Not rated", null, false]);
});

// ---- the sun curve -----------------------------------------------------------------------------------------------------------------------

function solcastEntity(day: string, kwhByHour: Record<number, number>, extra: unknown[] = []): States {
  const rows = Object.entries(kwhByHour).map(([h, v]) => ({ period_start: `${day}T${String(h).padStart(2, "0")}:00:00+00:00`, pv_estimate: v, pv_estimate10: v * 0.7, pv_estimate90: v * 1.2 }));
  return { [ENTITIES.solcast_tomorrow]: s("4.4", { detailedHourly: [...rows, ...extra] }) };
}

test("sun curve: the hourly shape of the day from the Solcast sensor; malformed rows are skipped; no data is no curve", () => {
  const st = solcastEntity("2030-01-17", { 8: 0.2, 9: 0.6, 10: 1.1, 11: 1.4, 12: 1.5, 13: 1.2, 14: 0.7 }, [null, { period_start: "garbage", pv_estimate: 3 }, { period_start: "2030-01-17T15:00:00+00:00", pv_estimate: -1 }]);
  const c = sunCurve(st, ENTITIES.solcast_tomorrow, "2030-01-17", TZ);
  assert.ok(c);
  if (!c) return;
  assert.equal(c.points.length, 7);
  assert.deepEqual(c.points[0], { minute: 480, kwh: 0.2 });
  assert.equal(c.peakKwh, 1.5);
  assert.ok(Math.abs(c.totalKwh - 6.7) < 1e-9);
  assert.equal(sunCurve(st, ENTITIES.solcast_tomorrow, "2030-01-18", TZ), null, "another day's rows are not this day's curve");
  assert.equal(sunCurve({}, ENTITIES.solcast_tomorrow, "2030-01-17", TZ), null);
  assert.equal(sunCurve(st, undefined, "2030-01-17", TZ), null);
  assert.equal(sunCurve({ [ENTITIES.solcast_tomorrow]: s("4.4") }, ENTITIES.solcast_tomorrow, "2030-01-17", TZ), null, "no hourly attribute: no curve, no invented shape");
});
