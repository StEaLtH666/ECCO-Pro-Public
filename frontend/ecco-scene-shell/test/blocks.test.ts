// The Today dock, the navigation tiles, the protections row, the title chip and the small helpers.
import { test } from "node:test";
import assert from "node:assert/strict";
import { buildNav, readHealth } from "../src/model/nav.ts";
import { buildProtections, PROTECTIONS_BY_MODE } from "../src/model/protections.ts";
import { buildToday, tariffWord } from "../src/model/today.ts";
import { buildTitle, temperatureText, weatherWord } from "../src/model/title.ts";
import { readNodes } from "../src/model/nodes.ts";
import { dateLabel, hhmm, localParts, parseStamp, powerText } from "../src/model/format.ts";
import { browserNavEnv, navigateTo, plainLeftClick } from "../src/model/navigate.ts";
import { cssUrl } from "../src/model/css.ts";
import { refsChanged, stateRefs } from "../src/model/fingerprint.ts";
import { MODES } from "../src/config.ts";
import { NIGHT_MS, NODES, PROT, STRIP, TODAY, baseConfig, calmStates } from "./helpers.ts";

const cfg = baseConfig();

// ---- Today dock ---------------------------------------------------------------------------------------------------------------
test("Today dock: six Measured counters in kWh, the Forecast chip and the tariff chip (UI_SPEC 5.1.2)", () => {
  const t = buildToday(calmStates(), cfg.today)!;
  assert.equal(t.eyebrow, "Today so far");
  assert.deepEqual(t.tiles.map((x) => [x.label, x.value]), [["Solar", "0.0"], ["Home use", "2.1"], ["Grid import", "7.3"], ["Grid export", "0.0"], ["Battery in", "5.3"], ["Battery out", "0.0"]]);
  assert.ok(t.tiles.every((x) => x.kind === "Measured" && x.unit === "kWh"));
  assert.deepEqual(t.forecast, { text: "Solar forecast 3.8 kWh", kind: "Forecast", tone: "solar" });
  assert.deepEqual(t.tariff, { text: "Tariff now: Cheap, 7.5p per kWh", kind: null, tone: "ok" });
});

test("Today dock: a counter that cannot be read is -- with a reason, never 0 and never subtracted", () => {
  for (const bad of ["unknown", "unavailable", "", "abc"]) {
    const t = buildToday(calmStates({ [TODAY.grid_import]: bad, [TODAY.solar_forecast]: bad, [TODAY.tariff_band]: bad === "abc" ? "unknown" : bad, [TODAY.import_rate]: bad }), cfg.today)!;
    const tile = t.tiles.find((x) => x.key === "grid_import")!;
    assert.equal(tile.value, null, bad);
    assert.equal(tile.sub, "not reporting");
    assert.equal(t.forecast!.text, "Solar forecast: not available");
    assert.equal(t.tariff!.text, "Tariff now: not available");
  }
});

test("Today dock: a negative counter is a broken reading (never shown); a negative import RATE is a real price (plunge pricing) and is shown", () => {
  const t = buildToday(calmStates({ [TODAY.grid_import]: "-3", [TODAY.solar_forecast]: "-1", [TODAY.import_rate]: "-1" }), cfg.today)!;
  assert.equal(t.tiles.find((x) => x.key === "grid_import")!.value, null);
  assert.equal(t.forecast!.text, "Solar forecast: not available");
  assert.equal(t.tariff!.text, "Tariff now: Cheap, -1.0p per kWh");
});

test("Today dock: the tariff band word is cleaned; a band alone, or a rate alone, still reads", () => {
  assert.equal(tariffWord("peak"), "Peak");
  assert.equal(tariffWord(" STANDARD "), "Standard");
  assert.equal(tariffWord("<b>x</b>"), null);
  assert.equal(tariffWord(null), null);
  assert.equal(buildToday(calmStates({ [TODAY.import_rate]: "unavailable" }), cfg.today)!.tariff!.text, "Tariff now: Cheap");
  assert.equal(buildToday(calmStates({ [TODAY.tariff_band]: "unavailable" }), cfg.today)!.tariff!.text, "Tariff now: 7.5p per kWh");
  assert.equal(buildToday(calmStates({ [TODAY.tariff_band]: "Peak" }), cfg.today)!.tariff!.tone, "warn");
  assert.equal(buildToday({}, {}), null, "nothing configured: no Today dock");
});

// ---- navigation tiles ---------------------------------------------------------------------------------------------------------
const nav = (over: Parameters<typeof calmStates>[0] = {}, navCfg = cfg.nav, health?: Parameters<typeof buildNav>[5]) => Object.fromEntries(buildNav(calmStates(over), STRIP, navCfg, NIGHT_MS, "Europe/London", health).map((t) => [t.key, t]));

test("four tiles with real hrefs: Charge and export, Intelligence, Power flow, System health", () => {
  const t = nav();
  assert.deepEqual(Object.values(t).map((x) => x.title), ["Charge and export", "Intelligence", "Power flow", "System health"]);
  assert.deepEqual(Object.values(t).map((x) => x.href), ["ecco-charge-export", "intelligence", "ecco-power-flow", "ecco-system-health"]);
  assert.equal(t.history!.line, "Today, yesterday, week, month and year.");
});

test("Charge and export line: running, armed, held, idle; unreadable flags never read as 'nothing running'", () => {
  const free = { ...cfg.nav, free_power_ends_at: "sensor.ecco_free_power_ends_at" };
  assert.equal(nav({ [STRIP.gentle_active]: "on" }).masters!.line, "Gentle Charging is running.");
  assert.equal(nav({ [STRIP.gentle_active]: "off", [STRIP.free_power_active]: "on", "sensor.ecco_free_power_ends_at": "2026-12-13 02:50:00" }, free).masters!.line, "Free Power is running, 40 min left.");
  assert.equal(nav({ [STRIP.gentle_active]: "off", [STRIP.free_power_active]: "on" }, free).masters!.line, "Free Power is running.");
  assert.equal(nav({ [STRIP.gentle_active]: "off", [STRIP.dump_active]: "on" }).masters!.line, "Dump to Grid is running.");
  const armed = { ...cfg.nav, dump_armed: "input_boolean.ecco_dump_to_grid_schedule_armed", dump_start: "input_datetime.ecco_dump_to_grid_schedule_start" };
  assert.equal(nav({ [STRIP.gentle_active]: "off", "input_boolean.ecco_dump_to_grid_schedule_armed": "on", "input_datetime.ecco_dump_to_grid_schedule_start": "2026-12-13 16:30:00" }, armed).masters!.line, "Dump to Grid is armed for 16:30.");
  assert.equal(nav({ [STRIP.gentle_active]: "off", [STRIP.plan_export_hold]: { state: "held", attributes: { held_by: ["HOLD_BATTERY", "SKIP_TONIGHT"] } } }).masters!.line, "Held: Hold battery, Skip tonight.");
  assert.equal(nav({ [STRIP.gentle_active]: "off", [STRIP.plan_export_hold]: "held" }).masters!.line, "Held: an override is on.");
  assert.equal(nav({ [STRIP.gentle_active]: "off" }).masters!.line, "Nothing running. Free Power ready.");
  for (const flag of ["gentle_active", "free_power_active", "dump_active"] as const) {
    assert.equal(nav({ [STRIP.gentle_active]: "off", [STRIP[flag]]: "unavailable" }).masters!.line, "Open Charge and export.", flag);
  }
  assert.equal(buildNav(calmStates(), null, {}, NIGHT_MS, "UTC")[0]!.line, "Open Charge and export.", "no strip entities: no claim");
});

test("Intelligence line: advice only with the target, out of date, none, unreadable", () => {
  assert.equal(nav().strategy!.line, "Advice only. Tomorrow: charge to 80 %.");
  assert.equal(nav({ [STRIP.intent_status]: "STALE" }).strategy!.line, "Advice is out of date.");
  assert.equal(nav({ [STRIP.intent_status]: "BLOCKED" }).strategy!.line, "No advice to show right now.");
  assert.equal(nav({ [STRIP.intent_status]: "unavailable" }).strategy!.line, "Advice cannot be read right now.");
  assert.equal(nav({ [STRIP.intent_target]: "abc" }).strategy!.line, "No advice to show right now.");
});

test("System health line from the health word hook, or the optional text sensor; unknown says so honestly", () => {
  assert.equal(nav().health!.line, "Open System health.");
  const withSensor = { ...cfg.nav, health: "sensor.ecco_health_word" };
  assert.equal(nav({ "sensor.ecco_health_word": "healthy" }, withSensor).health!.line, "All systems healthy.");
  assert.equal(nav({ "sensor.ecco_health_word": { state: "attention", attributes: { count: 2, first: "Dongle diagnostics" } } }, withSensor).health!.line, "2 need a look: Dongle diagnostics.");
  assert.equal(nav({ "sensor.ecco_health_word": "partial" }, withSensor).health!.line, "Some readings are missing.");
  assert.equal(nav({ "sensor.ecco_health_word": "garbage" }, withSensor).health!.line, "Open System health.");
  assert.equal(nav({}, cfg.nav, () => ({ word: "healthy" })).health!.line, "All systems healthy.");
  assert.equal(readHealth(calmStates(), {}), null);
});

test("custom view paths replace the defaults", () => {
  const t = buildNav(calmStates(), STRIP, { paths: { masters: "view-a" } }, NIGHT_MS, "UTC");
  assert.equal(t[0]!.href, "view-a");
  assert.equal(t[1]!.href, "intelligence");
});

// ---- protections ----------------------------------------------------------------------------------------------------------------
const prot = (mode: (typeof MODES)[number], over: Parameters<typeof calmStates>[0] = {}, pcfg = cfg.protections) => {
  const s = calmStates(over);
  return buildProtections(mode, { states: s, config: pcfg, readings: readNodes(s, cfg.nodes), deadmanId: STRIP.deadman_armed });
};

test("each view lists its own protections: Overview and Charge and export [dongle, ceiling, timer]; Gentle [dongle, timer, reserve]; the rest none", () => {
  assert.deepEqual(prot("home").map((p) => p.key), ["dongle", "ceiling", "timer"]);
  assert.deepEqual(prot("masters").map((p) => p.key), ["dongle", "ceiling", "timer"]);
  assert.deepEqual(prot("gentle").map((p) => p.key), ["dongle", "timer", "reserve"]);
  assert.deepEqual(prot("strategy"), []);
  assert.deepEqual(prot("history"), []);
  assert.deepEqual(Object.keys(PROTECTIONS_BY_MODE).sort(), [...MODES].sort());
});

test("the four protection sentences, verbatim (UI_SPEC 5.4)", () => {
  const p = Object.fromEntries([...prot("home"), ...prot("gentle")].map((x) => [x.key, x]));
  assert.equal(p.dongle!.title, "The dongle protects itself.");
  assert.equal(p.dongle!.text, "It refuses an unsafe start and keeps its own limits running.");
  assert.equal(p.ceiling!.title, "11 kW import limit, never raised.");
  assert.equal(p.ceiling!.text, "Right now the house imports 4.4 kW.");
  assert.equal(p.timer!.title, "5-minute safety timer.");
  assert.equal(p.timer!.text, "If Home Assistant is lost, the dongle stops grid charging after 5 minutes. This is not a guarantee that export stops. Armed.");
  assert.equal(p.reserve!.title, "Your reserve, 5 %, is a planning limit");
  assert.equal(p.reserve!.text, "inside ECCO. It is not a guaranteed emergency reserve.");
});

test("ceiling: a distrusted or unreadable import figure is never shown; exporting is 'imports 0 W'; no trust flag, no live figure", () => {
  assert.equal(prot("home", { [PROT.import_trusted]: "off" })[1]!.text, "The house import reading is not trusted right now.");
  assert.equal(prot("home", { [PROT.import_trusted]: "unavailable" })[1]!.text, "The house import reading is not trusted right now.");
  assert.equal(prot("home", { [NODES.grid_power]: "unavailable" })[1]!.text, "The house import reading is not trusted right now.");
  assert.equal(prot("home", { [NODES.grid_power]: "-2000" })[1]!.text, "Right now the house imports 0 W.");
  assert.equal(prot("home", { [NODES.grid_power]: "640" })[1]!.text, "Right now the house imports 640 W.");
  assert.equal(prot("home", {}, {})[1]!.text, "", "the always-true statement stands alone");
});

test("timer: armed, not armed, or 'cannot check' (a condition that cannot be checked is never silence)", () => {
  assert.match(prot("home", { [STRIP.deadman_armed]: "off" })[2]!.text, /Not armed: no charging session is open\.$/);
  assert.match(prot("home", { [STRIP.deadman_armed]: "unavailable" })[2]!.text, /Cannot check this right now\.$/);
  assert.match(prot("home", { [STRIP.deadman_armed]: undefined })[2]!.text, /Cannot check this right now\.$/);
});

test("reserve: the number is shown only when it reads; the planning-limit sentence is always there", () => {
  const r = prot("gentle", { [PROT.reserve]: "unavailable" })[2]!;
  assert.equal(r.title, "Your reserve is a planning limit");
  assert.match(r.text, /not a guaranteed emergency reserve\.$/);
  assert.equal(prot("gentle", { [PROT.reserve]: "120" })[2]!.title, "Your reserve is a planning limit");
});

test("no protection sentence guarantees anything the dongle cannot (owner decision J)", () => {
  const all = [...prot("home"), ...prot("gentle")].map((p) => `${p.title} ${p.text}`).join(" ");
  assert.doesNotMatch(all, /guarantees|will stop|always stops|even if the dongle|if the dongle fails/i);
  assert.match(all, /not a guarantee that export stops/);
});

// ---- title chip -------------------------------------------------------------------------------------------------------------------
test("title chip: ECCO wordmark, the view headline and 'Sun 13 Dec, 02:10, clear night, 3 C' built from the clock and the weather", () => {
  const states = { ...calmStates(), "weather.forecast_home": { state: "clear-night", attributes: { temperature: 3.2, temperature_unit: "\u00b0C" } } };
  const t = buildTitle("home", null, states, { weather: "weather.forecast_home" }, NIGHT_MS, "Europe/London");
  assert.deepEqual(t.brand, { first: "E", rest: "CCO" });
  assert.equal(t.headline, "Tonight at home");
  assert.equal(t.subtitle, "Sun 13 Dec, 02:10, clear night, 3 C");
  assert.equal(buildTitle("gentle", "Mine", states, {}, NIGHT_MS, "Europe/London").headline, "Mine");
  assert.equal(buildTitle("gentle", null, states, {}, NIGHT_MS, "Europe/London").subtitle, "Sun 13 Dec, 02:10", "no weather entity: nothing invented");
});

test("title chip: the time zone is the Home Assistant one (BST in June); a Fahrenheit reading is left out", () => {
  const june = Date.UTC(2026, 5, 15, 23, 30);
  assert.equal(buildTitle("home", null, {}, {}, june, "Europe/London").subtitle, "Tue 16 Jun, 00:30");
  assert.equal(buildTitle("home", null, {}, {}, june, "UTC").subtitle, "Mon 15 Jun, 23:30");
  assert.equal(temperatureText({ "weather.x": { state: "sunny", attributes: { temperature: 60, temperature_unit: "\u00b0F" } } }, "weather.x"), null);
  assert.equal(weatherWord("partlycloudy"), "partly cloudy");
  assert.equal(weatherWord("zzz"), null);
});

// ---- helpers ------------------------------------------------------------------------------------------------------------------------
test("format helpers: power, local parts, naive stamps in the Home Assistant time zone", () => {
  assert.equal(powerText(null), null);
  assert.deepEqual(powerText(-2500), { value: "2.5", unit: "kW" });
  const p = localParts(NIGHT_MS, "Europe/London");
  assert.deepEqual([hhmm(p), dateLabel(p), p.mo], ["02:10", "Sun 13 Dec", 12]);
  assert.equal(parseStamp("2026-12-13 02:50:00", "Europe/London"), Date.UTC(2026, 11, 13, 2, 50));
  assert.equal(parseStamp("2026-06-15 12:00:00", "Europe/London"), Date.UTC(2026, 5, 15, 11, 0), "BST is UTC+1");
  assert.equal(parseStamp("2026-12-13T02:50:00+00:00", "UTC"), Date.UTC(2026, 11, 13, 2, 50));
  assert.equal(parseStamp("nonsense", "UTC"), null);
  assert.equal(parseStamp(null, "UTC"), null);
});

test("navigation: a plain left click navigates (pushState and location-changed); modified clicks and bad paths do not", () => {
  const calls: unknown[] = [];
  const env = { pushState: (u: string) => calls.push(["push", u]), dispatch: (n: string, d: unknown) => calls.push([n, d]) };
  assert.equal(navigateTo("ecco-charge-export", env), true);
  assert.deepEqual(calls, [["push", "ecco-charge-export"], ["location-changed", { replace: false }]]);
  for (const bad of ["../x", "//evil.invalid/x", ["https:", "evil.invalid"].join("//"), "a b", "", "x".repeat(200), "javascript:alert(1)"]) assert.equal(navigateTo(bad, env), false, bad);
  assert.equal(plainLeftClick({ button: 0 }), true);
  for (const mod of [{ button: 1 }, { button: 0, ctrlKey: true }, { button: 0, metaKey: true }, { button: 0, shiftKey: true }, { button: 0, altKey: true }, { button: 0, defaultPrevented: true }]) assert.equal(plainLeftClick(mod), false);
  assert.equal(typeof browserNavEnv, "function");
});

test("cssUrl escapes quotes, backslashes and line breaks", () => {
  assert.equal(cssUrl("/a/b.png?x=1&y=2"), 'url("/a/b.png?x=1&y=2")');
  assert.equal(cssUrl('a"b\\c\nd'), 'url("a\\22 b\\5c c\\a d")');
});

test("the render gate: a re-render only when a state OBJECT of a read entity changed", () => {
  const a = { state: "1" };
  const b = { state: "2" };
  const ids = ["sensor.a", "sensor.b"];
  const r1 = stateRefs({ "sensor.a": a, "sensor.b": b, "sensor.other": { state: "x" } }, ids);
  assert.equal(refsChanged(null, r1), true);
  assert.equal(refsChanged(r1, stateRefs({ "sensor.a": a, "sensor.b": b, "sensor.other": { state: "y" } }, ids)), false, "an unrelated entity changed");
  assert.equal(refsChanged(r1, stateRefs({ "sensor.a": a, "sensor.b": { state: "2" } }, ids)), true, "a read entity was replaced");
  assert.equal(refsChanged(r1, stateRefs({ "sensor.a": a }, ids)), true, "a read entity vanished");
  assert.equal(refsChanged(stateRefs(undefined, ids), stateRefs(undefined, ids)), false);
});
