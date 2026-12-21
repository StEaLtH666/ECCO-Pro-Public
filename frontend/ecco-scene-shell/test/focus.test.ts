// The focus engine (L2-C2): the five named views, their stage heights, their regions from the anchors, and what each keeps in sight.
import { test } from "node:test";
import assert from "node:assert/strict";
import { V4_ROUTING, mergeRouting } from "../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import { FOCUSES, CROP_OF_FOCUS, MODES, parseConfig } from "../src/config.ts";
import { FOCUS_PRESETS, GRID_PYLON_MAX_SPAN, cropFocus, dimmedRoutes, focusRegion, focusStageHeight } from "../src/model/focus.ts";
import { cropPlate, fitPlate, layoutClass, toStage, type Anchors, type LayoutClass } from "../src/model/geometry.ts";
import { buildShellModel } from "../src/model/shellModel.ts";
import { NIGHT_MS, baseConfig, calmStates } from "./helpers.ts";

const CANVAS = V4_ROUTING.canvas;
const A = V4_ROUTING.anchors as Anchors;
const CLASSES: LayoutClass[] = ["narrow", "mid", "wide"];
const WIDTHS: Array<[number, LayoutClass]> = [[390, "narrow"], [820, "mid"], [1440, "wide"], [1920, "wide"]];

test("the stage heights per width class: full 340/420/560, battery 300/380/520, grid 176/230/270, solar 190/240/300, panorama 150/190/240", () => {
  const rows: Record<(typeof FOCUSES)[number], number[]> = { full: [340, 420, 560], battery: [300, 380, 520], grid: [176, 230, 270], solar: [190, 240, 300], panorama: [150, 190, 240] };
  for (const f of FOCUSES) assert.deepEqual(CLASSES.map((c) => focusStageHeight(f, c)), rows[f], f);
  for (const f of FOCUSES) assert.ok(FOCUS_PRESETS[f].heights.narrow < FOCUS_PRESETS[f].heights.mid && FOCUS_PRESETS[f].heights.mid < FOCUS_PRESETS[f].heights.wide, f);
});

test("the Power flow panorama is the most compact view at every width, so it fits above the chart on a tablet and a phone", () => {
  for (const c of CLASSES) for (const f of FOCUSES) if (f !== "panorama") assert.ok(focusStageHeight("panorama", c) < focusStageHeight(f, c), `${f} ${c}`);
  assert.equal(focusStageHeight("panorama", "mid"), 190, "tablet");
  assert.equal(focusStageHeight("panorama", "narrow"), 150, "phone");
  assert.equal(FOCUS_PRESETS.panorama.compactChip, true);
});

test("every focus names a legacy crop (the alias the UI rig reads from the DOM)", () => {
  assert.deepEqual(CROP_OF_FOCUS, { full: "garden", battery: "garden", grid: "corridor", solar: "sky", panorama: "sky" });
});

test("full is the garden crop, exactly", () => {
  for (const [w, cls] of WIDTHS) {
    const stage = { w, h: focusStageHeight("full", cls) };
    assert.deepEqual(cropFocus("full", stage, CANVAS, V4_ROUTING, cls), cropPlate("garden", stage, CANVAS, V4_ROUTING, cls));
  }
  assert.equal(focusRegion("full", V4_ROUTING), null);
});

test("grid: the cabinet row and the grid route end; the pylon joins the band only when it is near enough to share it", () => {
  const r = focusRegion("grid", V4_ROUTING)!;
  const gridEnd = V4_ROUTING.power.grid.at(-1)!.y;
  assert.equal(r.y0, Math.min(A.battery_cabinet.y, gridEnd));
  assert.equal(r.y1, Math.max(A.battery_cabinet.y, gridEnd));
  assert.ok(A.pylon_light.y < r.y0 - GRID_PYLON_MAX_SPAN / 2, "in the V4 geometry the pylon light is far above the corridor: it is not required (its pin is clamped to the edge)");
  // a house whose pylon stands near the corridor gets it inside the band
  const near = mergeRouting(V4_ROUTING, { anchors: { pylon_light: { x: 1319.5, y: 700 } } });
  const n = focusRegion("grid", near)!;
  assert.equal(n.y1, 700);
  assert.ok(n.y1 - n.y0 <= GRID_PYLON_MAX_SPAN);
  const farRouting = mergeRouting(V4_ROUTING, { anchors: { pylon_light: { x: 1319.5, y: 90 } } });
  assert.equal(focusRegion("grid", farRouting)!.y0, r.y0);
});

test("band views keep their required rows in sight with at least 8 % margin at every width, and grow rather than crop them away", () => {
  for (const f of ["grid", "solar", "panorama"] as const) {
    const region = focusRegion(f, V4_ROUTING)!;
    for (const [w, cls] of WIDTHS) {
      const base = focusStageHeight(f, cls);
      const c = cropFocus(f, { w, h: base }, CANVAS, V4_ROUTING, cls);
      const band = c.rows.y1 - c.rows.y0;
      assert.ok(c.stageH >= base, `${f}@${w} never shorter than its table height`);
      assert.ok(c.rows.y0 <= region.y0 - 0.08 * band + 1e-6, `${f}@${w} top margin`);
      assert.ok(c.rows.y1 >= region.y1 + 0.08 * band - 1e-6, `${f}@${w} bottom margin`);
      assert.equal(c.transform.pl, 0, "a band is the full width");
      assert.ok(Math.abs(band * c.transform.s - c.stageH) < 1e-6);
    }
  }
});

test("the panorama never grows: its table height holds at every width (it asks for a 100 row strip only)", () => {
  for (const [w, cls] of WIDTHS) assert.equal(cropFocus("panorama", { w, h: focusStageHeight("panorama", cls) }, CANVAS, V4_ROUTING, cls).stageH, focusStageHeight("panorama", cls), `@${w}`);
  const mid = (A.main_pv.y + A.house.y) / 2;
  const c = cropFocus("panorama", { w: 1440, h: 240 }, CANVAS, V4_ROUTING, "wide");
  assert.ok(Math.abs((c.rows.y0 + c.rows.y1) / 2 - mid) < 1e-6, "centred between the array and the house");
});

test("solar: the main array anchor is in sight with its roof, in a band no taller than about 300 px up to 1440 px of width", () => {
  for (const [w, cls] of WIDTHS.slice(0, 3)) {
    const c = cropFocus("solar", { w, h: focusStageHeight("solar", cls) }, CANVAS, V4_ROUTING, cls);
    const p = toStage(c.transform, A.main_pv);
    assert.ok(p.y > 0 && p.y < c.stageH, `main_pv in sight @${w}`);
    assert.ok(c.stageH <= 300 + 1, `@${w} stage ${c.stageH}`);
  }
});

test("battery: the cabinet, the inverter and every point of the battery route stand inside the stage at each width class", () => {
  const stages: Array<[number, number, LayoutClass]> = [[350, 300, "narrow"], [900, 380, "mid"], [730, 520, "wide"], [1100, 520, "wide"], [1380, 560, "wide"]];
  const pts = [A.battery_cabinet, A.inverter, ...V4_ROUTING.power.battery];
  for (const [w, h, cls] of stages) {
    const c = cropFocus("battery", { w, h }, CANVAS, V4_ROUTING, cls);
    assert.equal(c.stageH, h, "a fit view never changes the stage height");
    assert.ok(c.transform.pw >= w - 1e-9 && c.transform.ph >= h - 1e-9, "the plate covers the stage");
    for (const p of pts) {
      const s = toStage(c.transform, p);
      assert.ok(s.x >= 0 && s.x <= w && s.y >= 0 && s.y <= h, `${w}x${h} ${JSON.stringify(p)} -> ${JSON.stringify(s)}`);
    }
  }
});

test("fitPlate: never an empty edge, never above 1:1, and a very wide region in a tall stage gives way to cover", () => {
  const region = { x0: 100, y0: 400, x1: 1100, y1: 800 };
  for (const stage of [{ w: 350, h: 300 }, { w: 700, h: 600 }, { w: 1400, h: 500 }, { w: 300, h: 900 }, { w: 2000, h: 300 }]) {
    const c = fitPlate(stage, CANVAS, region);
    const t = c.transform;
    assert.ok(t.pw >= stage.w - 1e-9 && t.ph >= stage.h - 1e-9, JSON.stringify(stage));
    assert.ok(t.pl <= 1e-9 && t.pl >= stage.w - t.pw - 1e-9 && t.pt <= 1e-9 && t.pt >= stage.h - t.ph - 1e-9, "no empty edge");
    assert.ok(t.s <= Math.max(1, stage.w / CANVAS.width, stage.h / CANVAS.height) + 1e-9, "not magnified past the plate's own pixels");
  }
  // a region that fits is fully in sight
  const c = fitPlate({ w: 700, h: 600 }, CANVAS, region);
  for (const p of [{ x: 100, y: 400 }, { x: 1100, y: 800 }]) {
    const s = toStage(c.transform, p);
    assert.ok(s.x >= 0 && s.x <= 700 && s.y >= 0 && s.y <= 600);
  }
});

test("a profile's own region replaces the computed one (battery by rectangle, bands by rows)", () => {
  const own = { x0: 200, y0: 600, x1: 900, y1: 900 };
  assert.deepEqual(focusRegion("battery", V4_ROUTING, own), own);
  assert.deepEqual(focusRegion("solar", V4_ROUTING, own), own);
  const c = cropFocus("solar", { w: 1440, h: 300 }, CANVAS, V4_ROUTING, "wide", own);
  assert.ok(c.rows.y0 <= 600 && c.rows.y1 >= 900, "the band holds the profile's rows");
});

test("dimming: the routes outside the page's subject are named (toned down, never removed); full and panorama dim nothing", () => {
  assert.deepEqual(dimmedRoutes("battery", undefined), ["solarMain", "solarGarage", "home"]);
  assert.deepEqual(dimmedRoutes("grid", undefined), ["solarMain", "solarGarage", "home"]);
  assert.deepEqual(dimmedRoutes("solar", undefined), ["battery", "grid", "home"]);
  assert.deepEqual(dimmedRoutes("full", true), []);
  assert.deepEqual(dimmedRoutes("panorama", true), []);
  assert.deepEqual(dimmedRoutes(null, true), []);
  assert.deepEqual(dimmedRoutes("battery", false), [], "a page can switch it off");
});

test("the model: a page with no focus keeps the heights and crops of the mode, exactly as before focus existed", () => {
  const old: Array<[(typeof MODES)[number], number, number]> = [["masters", 1440, 270], ["masters", 820, 220], ["masters", 390, 176], ["strategy", 1440, 270], ["history", 820, 220], ["history", 390, 176], ["home", 390, 340], ["home", 820, 420]];
  for (const [mode, w, h] of old) {
    const m = buildShellModel({ config: baseConfig({ mode }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: w });
    assert.equal(m.focus, null);
    assert.ok(m.sh >= h && m.sh <= h * 1.5, `${mode}@${w}`);
    assert.ok(m.routes.every((r) => !r.dim), "nothing dimmed");
  }
});

test("the model: each focus sets its table height, its crop and (for the compact strip) a compact title chip", () => {
  const model = (mode: (typeof MODES)[number], focus: string, w: number, extra: Record<string, unknown> = {}) =>
    buildShellModel({ config: baseConfig({ mode, focus, ...extra }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: w });
  for (const [w] of WIDTHS) {
    const cls = layoutClass(w);
    const p = model("history", "panorama", w);
    assert.equal(p.focus, "panorama");
    assert.equal(p.stage.h, focusStageHeight("panorama", cls), `panorama@${w}`);
    assert.equal(p.chip.compact, true);
    assert.equal(p.transform.pl, 0);
  }
  assert.equal(model("history", "panorama", 820).sh, 190);
  assert.equal(model("history", "panorama", 390).sh, 150);
  assert.equal(model("gentle", "battery", 820).sh, 380);
  assert.equal(model("gentle", "battery", 390).sh, 300);
  assert.equal(model("gentle", "battery", 1440).sh, 520, "beside the dock column --sh is the minimum height of the table");
  assert.equal(model("masters", "grid", 820).sh >= 230, true);
  assert.equal(model("strategy", "solar", 820).sh, 240);
  assert.equal(model("home", "full", 820).sh, 420);
});

test("the model: the focus changes the dimmed routes only; a stopped system never dims anything", () => {
  const m = buildShellModel({ config: baseConfig({ mode: "gentle", focus: "battery" }), states: calmStates(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 820 });
  assert.deepEqual(m.routes.filter((r) => r.dim).map((r) => r.key), ["solarMain", "solarGarage", "home"]);
  assert.equal(m.routes.length, 5, "dimmed, not removed");
  const stopped = buildShellModel({ config: baseConfig({ mode: "gentle", focus: "battery" }), states: calmStates({ "binary_sensor.ecco_recovery_latch": "on" }), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 820 });
  assert.equal(stopped.stopped.stopped, true);
  assert.ok(stopped.routes.every((r) => !r.dim && r.state === "dead"));
});

test("config: focus and crop are two names of one thing; an explicit focus names its crop, an explicit crop stays", () => {
  const c = (raw: Record<string, unknown>) => parseConfig(raw).config!;
  assert.equal(c({ mode: "history", focus: "panorama" }).crop, "sky");
  assert.equal(c({ mode: "gentle", focus: "battery" }).crop, "garden");
  assert.equal(c({ mode: "masters", focus: "grid" }).crop, "corridor");
  assert.equal(c({ mode: "history", focus: "panorama", crop: "garden" }).crop, "garden");
  assert.equal(c({ mode: "history" }).focus, null);
  assert.equal(parseConfig({ focus: "wide" }).ok, false);
});
