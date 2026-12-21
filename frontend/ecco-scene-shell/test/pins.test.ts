import { test } from "node:test";
import assert from "node:assert/strict";
import { MODES, type ShellMode } from "../src/config.ts";
import { PIN_FOOT_GAP, rectsOverlap, type Rect } from "../src/model/geometry.ts";
import { classifyGrid, readNodes } from "../src/model/nodes.ts";
import { DROP_ORDER, PIN_PRIORITY, buildPins, selectPins, titleChipBox } from "../src/model/pins.ts";
import { buildShellModel } from "../src/model/shellModel.ts";
import { COPY } from "../src/copy.ts";
import { NIGHT_MS, NODES, baseConfig, calmStates } from "./helpers.ts";

const configured = { solar: true, house: true, battery: true, grid: true, forecast: true };
const pinsFor = (mode: ShellMode, over: Parameters<typeof calmStates>[0] = {}) => buildPins(mode, readNodes(calmStates(over), baseConfig().nodes), configured);
const byKey = (mode: ShellMode, over: Parameters<typeof calmStates>[0] = {}) => Object.fromEntries(pinsFor(mode, over).map((p) => [p.key, p]));

test("the Real House pill idiom: label, value with unit, sub-line, accent per energy (home and gentle: home, solar, battery, grid)", () => {
  const p = byKey("home");
  assert.deepEqual(Object.keys(p).sort(), ["battery", "grid", "home", "solar"]);
  assert.equal(p.home!.label, "Home load");
  assert.deepEqual(p.home!.value, { text: "1.4", unit: "kW" });
  assert.equal(p.battery!.label, "Battery storage");
  assert.deepEqual(p.battery!.value, { text: "3.0", unit: "kW" });
  assert.equal(p.battery!.sub, "Charging");
  assert.deepEqual(p.battery!.ring, { pct: 57 });
  assert.deepEqual(p.grid!.value, { text: "4.4", unit: "kW" });
  assert.equal(p.grid!.sub, "Importing");
  assert.equal(p.solar!.sub, "No generation");
  assert.deepEqual(p.solar!.value, { text: "0", unit: "W" });
  assert.deepEqual([p.home!.tone, p.solar!.tone, p.battery!.tone, p.grid!.tone], ["house", "solar", "battery", "import"]);
});

test("masters: battery and grid only; strategy: the solar forecast pin with the word Forecast; history: none", () => {
  assert.deepEqual(Object.keys(byKey("masters")).sort(), ["battery", "grid"]);
  const f = byKey("strategy").forecast!;
  assert.equal(f.kind, "Forecast");
  assert.deepEqual(f.value, { text: "3.8", unit: "kWh" });
  assert.equal(f.sub, "Tomorrow 4.4 kWh");
  assert.deepEqual(pinsFor("history"), []);
});

test("watts below 1,000 W, kW to one decimal above", () => {
  assert.deepEqual(byKey("home", { [NODES.house]: "640" }).home!.value, { text: "640", unit: "W" });
  assert.deepEqual(byKey("home", { [NODES.house]: "999.6" }).home!.value, { text: "1.0", unit: "kW" });
  assert.deepEqual(byKey("home", { [NODES.house]: "12600" }).home!.value, { text: "12.6", unit: "kW" });
});

test("a pin with an unreadable value shows -- and not reporting, never 0 (unknown, unavailable, blank, not a plain decimal, missing)", () => {
  for (const bad of ["unknown", "unavailable", "", "1e", "12 W", undefined]) {
    const p = byKey("home", { [NODES.house]: bad, [NODES.solar]: bad, [NODES.battery_power]: bad });
    for (const k of ["home", "solar", "battery"]) {
      assert.deepEqual(p[k]!.value, { text: "--", unit: null }, `${k} ${bad}`);
      assert.equal(p[k]!.sub, "not reporting");
      assert.equal(p[k]!.unknown, true);
    }
  }
});

test("grid: importing, exporting, no flow around zero, GRID OUTAGE, grid power unknown (UI_SPEC 5.1.2)", () => {
  const g = (over: Parameters<typeof calmStates>[0]) => byKey("home", over).grid!;
  assert.equal(g({ [NODES.grid_power]: "-1800" }).sub, "Exporting");
  assert.equal(g({ [NODES.grid_power]: "-1800" }).tone, "export");
  assert.deepEqual(g({ [NODES.grid_power]: "-1800" }).value, { text: "1.8", unit: "kW" });
  assert.equal(g({ [NODES.grid_power]: "25" }).sub, "No flow");
  assert.equal(g({ [NODES.grid_power]: "-40" }).sub, "No flow");
  assert.equal(g({ [NODES.grid_power]: "41" }).sub, "Importing");
  const out = g({ [NODES.grid_outage]: "off" });
  assert.equal(out.tone, "alert");
  assert.deepEqual(out.value, { text: "GRID OUTAGE", unit: null });
  assert.equal(out.sub, "Mains supply lost");
  const unk = g({ [NODES.grid_power]: "unavailable", [NODES.grid_outage]: "on" });
  assert.equal(unk.tone, "warn");
  assert.deepEqual(unk.value, { text: "--", unit: null });
  assert.equal(unk.sub, "Grid power unknown");
  assert.equal(unk.detail, "The grid power reading is not available");
});

test("an unreadable grid-connected flag is neither an outage claim nor 'grid fine' (documented difference from the legacy card)", () => {
  for (const flag of ["unavailable", "unknown", undefined]) {
    const r = readNodes(calmStates({ [NODES.grid_outage]: flag }), baseConfig().nodes);
    assert.equal(r.gridConnected, null);
    assert.equal(classifyGrid(r), "importing", "classified by the power it can read");
    assert.equal(classifyGrid({ ...r, gridW: null }), "unknown");
  }
  assert.equal(classifyGrid({ gridW: 5000, gridConnected: false }), "outage");
});

test("aria labels carry what, how much and the state", () => {
  const p = byKey("home");
  assert.equal(p.battery!.aria, "Battery storage: 3.0 kW, Charging. 57 %");
  assert.equal(p.grid!.aria, "Grid: 4.4 kW, Importing");
  assert.match(byKey("home", { [NODES.grid_power]: "unavailable" }).grid!.aria, /not available/);
});

// ---- placement (R11) ---------------------------------------------------------------------------------------------------------
const WIDTHS = [390, 600, 820, 1000, 1184, 1440, 1920];
const GAUGE_MODEL = { level: 57, target: 80, predicted: 76, caption: "23 points to go", ariaLabel: "Charging 57 percent" };

function matrix() {
  const rows: Array<{ label: string; w: number; mode: ShellMode; m: ReturnType<typeof buildShellModel>; chip: Rect }> = [];
  for (const mode of MODES) {
    for (const w of WIDTHS) {
      for (const [sname, states] of [["calm", calmStates()], ["outage", calmStates({ [NODES.grid_outage]: "off" })], ["unknown", calmStates({ [NODES.grid_power]: "unavailable", [NODES.battery_power]: "unavailable", [NODES.house]: "unavailable", [NODES.solar]: "unavailable" })]] as const) {
        const m = buildShellModel({ config: baseConfig({ mode }), states, nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: w, gauge: mode === "gentle" ? GAUGE_MODEL : null });
        rows.push({ label: `${mode}@${w}/${sname}`, w, mode, m, chip: m.chip });
      }
    }
  }
  return rows;
}

test("R11: no two pins overlap, none overlaps the title chip or the docked gauge, none lies lower than stage - lip - 8, every pin is inside the stage", () => {
  for (const { label, m } of matrix()) {
    const boxes = m.placement.placed.map((p) => p.box);
    const floor = m.stage.h - m.lip - PIN_FOOT_GAP;
    assert.equal(m.placement.floor, floor, label);
    boxes.forEach((b, i) => {
      assert.ok(b.x >= 0 && b.x + b.w <= m.stage.w + 1e-6, `${label} pin ${i} inside horizontally`);
      assert.ok(b.y >= 0 && b.y + b.h <= floor + 1e-6, `${label} pin ${i} above the lip (${b.y + b.h} <= ${floor})`);
      assert.equal(rectsOverlap(b, m.chip), false, `${label} pin ${i} vs title chip`);
      if (m.gauge) assert.equal(rectsOverlap(b, m.gauge.rect), false, `${label} pin ${i} vs gauge`);
      boxes.slice(i + 1).forEach((c, j) => assert.equal(rectsOverlap(b, c), false, `${label} pins ${i} and ${i + 1 + j}`));
    });
    assert.ok(m.placement.placed.every((p) => !p.forced), `${label} no pin was forced onto another`);
  }
});

test("a phone shows at most four pins; Battery and Grid are never dropped, only Solar then Home load can be", () => {
  for (const { label, w, mode, m } of matrix()) {
    if (w < 640) assert.ok(m.placement.placed.length <= 4, label);
    for (const d of m.placement.dropped) assert.ok((DROP_ORDER as readonly string[]).includes(d) || d === "forecast", `${label} dropped ${d}`);
    const keys = m.placement.placed.map((p) => p.key);
    if (mode === "home" || mode === "gentle" || mode === "masters") {
      assert.ok(keys.includes("battery") && keys.includes("grid"), `${label} keeps battery and grid`);
    }
  }
});

test("the drop order is Solar first, then Home load; importance puts Battery and Grid first", () => {
  assert.deepEqual([...DROP_ORDER], ["solar", "home"]);
  assert.ok(PIN_PRIORITY.battery > PIN_PRIORITY.grid && PIN_PRIORITY.grid > PIN_PRIORITY.home && PIN_PRIORITY.home > PIN_PRIORITY.solar);
});

test("a pin that cannot be placed without overlap moves along its leader (24 px at most) before anything is dropped", () => {
  let moved = 0;
  for (const { m } of matrix()) for (const p of m.placement.placed) {
    if (p.moved > 0) moved += 1;
    if (!(p.key === "battery" || p.key === "grid")) assert.ok(p.moved <= 24 + 1e-6, `${p.key} moved ${p.moved}`);
  }
  assert.ok(moved >= 0);
});

test("at 390 px the pins use the four corners of the stage (Solar top right, Grid bottom right, Battery bottom left, Home left)", () => {
  const m = buildShellModel({ config: baseConfig({ mode: "home" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 390 });
  const at = Object.fromEntries(m.placement.placed.map((p) => [p.key, p.box]));
  assert.ok(at.solar!.x > m.stage.w / 2 && at.solar!.y < m.stage.h / 3);
  assert.ok(at.grid!.x > m.stage.w / 2 && at.grid!.y > m.stage.h / 3);
  assert.ok(at.battery!.x < m.stage.w / 2 && at.battery!.y > at.home!.y);
  assert.ok(at.home!.x < m.stage.w / 2);
});

test("a wide stage places pins by their equipment: Solar above the array, Grid left of the pylon, Battery by the cabinet", () => {
  const m = buildShellModel({ config: baseConfig({ mode: "home" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1440, measured: { stage: { w: 960, h: 600 } } });
  const at = Object.fromEntries(m.placement.placed.map((p) => [p.key, p]));
  const solarCentre = at.solar!.box.x + at.solar!.box.w / 2;
  assert.ok(Math.abs(solarCentre - at.solar!.anchorAt.x) < 60, "solar pin is over the array");
  assert.ok(at.solar!.box.y + at.solar!.box.h <= at.solar!.anchorAt.y + 1, "solar pin sits above its array");
  assert.ok(at.grid!.box.x + at.grid!.box.w <= at.grid!.anchorAt.x + 1, "grid pin is left of the pylon");
  assert.ok(at.battery!.box.x <= at.battery!.anchorAt.x + 60);
});

test("measured pin sizes replace the estimates", () => {
  const m = buildShellModel({ config: baseConfig({ mode: "home" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1440, measured: { stage: { w: 960, h: 600 }, pins: { battery: { w: 300, h: 80 } } } });
  const b = m.placement.placed.find((p) => p.key === "battery")!.box;
  assert.equal(b.w, 300);
  assert.equal(b.h, 80);
});

test("the title chip is a compact box in a narrow band (no subtitle) so the pins keep their room", () => {
  assert.equal(titleChipBox("Charge and export", "narrow", true).compact, true);
  assert.equal(titleChipBox("Charge and export", "narrow", false).compact, false);
  assert.equal(titleChipBox("Charge and export", "wide", true).compact, false);
  assert.ok(titleChipBox("Charge and export", "narrow", true).h < titleChipBox("Charge and export", "narrow", false).h);
});

test("pin text never advises anything and stays within 200 ASCII characters", () => {
  for (const mode of MODES) for (const p of pinsFor(mode)) {
    for (const t of [p.label, p.value.text, p.value.unit ?? "", p.sub ?? "", p.detail ?? "", p.kind ?? "", p.aria]) {
      assert.ok(t.length <= 200 && !/[^\x20-\x7e]/.test(t), t);
    }
  }
  assert.ok(COPY.pins.gridOutageSub.length > 0);
});

// ---- chrome.pins (L2-C2): a subset of the pins; a grid fault is never hidden ----------------------------------------------------------
test("chrome.pins keeps only the named pins; no list keeps all; an empty list keeps none", () => {
  const specs = pinsFor("home");
  assert.equal(selectPins(specs, undefined), specs);
  assert.deepEqual(selectPins(specs, ["battery", "grid"]).map((p) => p.key).sort(), ["battery", "grid"]);
  assert.deepEqual(selectPins(specs, []).map((p) => p.key), []);
});

test("chrome.pins never hides a grid outage or an unreadable grid reading: that is safety information", () => {
  const outage = pinsFor("home", { [NODES.grid_outage]: "off" });
  assert.ok(selectPins(outage, []).some((p) => p.key === "grid" && p.tone === "alert"), "an outage stays");
  const unknown = pinsFor("home", { [NODES.grid_power]: "unavailable", [NODES.grid_outage]: "unavailable" });
  assert.ok(selectPins(unknown, ["solar"]).some((p) => p.key === "grid" && p.tone === "warn"), "an unreadable grid stays");
  assert.equal(selectPins(pinsFor("home"), ["solar"]).some((p) => p.key === "grid"), false, "a calm grid pin may be left out by the page");
});

test("the model applies chrome.pins and chrome.aura; an outage stays on the scene whatever the page asks", () => {
  const model = (chrome: Record<string, unknown>, over: Parameters<typeof calmStates>[0] = {}) =>
    buildShellModel({ config: baseConfig({ mode: "masters", chrome }), states: calmStates(over), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1200 });
  assert.deepEqual(model({ pins: ["battery"] }).specs.map((p) => p.key), ["battery"]);
  assert.deepEqual(model({ pins: [] }, { [NODES.grid_outage]: "off" }).specs.map((p) => p.key), ["grid"]);
  assert.notEqual(model({}).aura, null, "masters has an aura by default");
  assert.equal(model({ aura: false }).aura, null);
  const strategy = buildShellModel({ config: baseConfig({ mode: "strategy", chrome: { aura: true } }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1200 });
  assert.notEqual(strategy.aura, null, "a page may ask for the aura");
});

test("the title chip is compact (no subtitle, 50 px) at every width when the view asks for it (the Power flow panorama)", () => {
  assert.equal(titleChipBox("Power flow", "wide", true).compact, false);
  assert.equal(titleChipBox("Power flow", "wide", true).h, 88);
  for (const cls of ["narrow", "mid", "wide"] as const) {
    const c = titleChipBox("Power flow", cls, true, true);
    assert.equal(c.compact, true);
    assert.equal(c.h, 50);
  }
  assert.equal(titleChipBox("Power flow", "narrow", true).compact, true, "a narrow band is compact as before");
});
