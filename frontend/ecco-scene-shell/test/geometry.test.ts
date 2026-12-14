import { test } from "node:test";
import assert from "node:assert/strict";
import { V4_ROUTING, mergeRouting } from "../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import { CROP_MARGIN, coverPlate, cropPlate, gaugeOnScene, gaugeRect, isWall, layoutClass, lipFor, requiredRows, rectsOverlap, stageHeightFor, toStage, type Anchors } from "../src/model/geometry.ts";

const CANVAS = V4_ROUTING.canvas;
const anchors = V4_ROUTING.anchors as Anchors;

test("layout classes follow the shell width: narrow below 640, mid to 999, wide from 1000 (R5)", () => {
  assert.deepEqual([0, 390, 639, 640, 999, 1000, 1184, 1600].map(layoutClass), ["narrow", "narrow", "narrow", "mid", "mid", "wide", "wide", "wide"]);
});

test("wall density from 1600 px unless forced", () => {
  assert.equal(isWall(1599, "auto"), false);
  assert.equal(isWall(1600, "auto"), true);
  assert.equal(isWall(500, true), true);
  assert.equal(isWall(1900, false), false);
});

test("the lip: 52 px on mid, 44 px on a phone, none beside the dock column (side layout from 1000 px)", () => {
  assert.equal(lipFor("side", "wide"), 0);
  assert.equal(lipFor("side", "mid"), 52);
  assert.equal(lipFor("side", "narrow"), 44);
  assert.equal(lipFor("band", "wide"), 52);
  assert.equal(lipFor("band", "mid"), 52);
  assert.equal(lipFor("band", "narrow"), 44);
});

test("stage heights: the reference table of UI_SPEC 3.1.5 (270 / 220 / 176 for the bands, 340 on a phone garden)", () => {
  assert.equal(stageHeightFor("band", "corridor", "wide"), 270);
  assert.equal(stageHeightFor("band", "sky", "mid"), 220);
  assert.equal(stageHeightFor("band", "sky", "narrow"), 176);
  assert.equal(stageHeightFor("side", "garden", "narrow"), 340);
  assert.ok(stageHeightFor("side", "garden", "wide") >= 560);
});

test("cover maths: the plate always covers the stage, at any stage shape", () => {
  for (const stage of [{ w: 350, h: 340 }, { w: 800, h: 220 }, { w: 960, h: 600 }, { w: 1390, h: 270 }, { w: 400, h: 900 }]) {
    for (const focus of [{ x: 0, y: 0 }, { x: 467, y: 553 }, { x: 1448, y: 1086 }]) {
      const t = coverPlate(stage, CANVAS, focus);
      assert.ok(t.pw >= stage.w - 1e-9, "wide enough");
      assert.ok(t.ph >= stage.h - 1e-9, "tall enough");
      assert.ok(t.pl <= 1e-9 && t.pl >= stage.w - t.pw - 1e-9, "no empty left or right edge");
      assert.ok(t.pt <= 1e-9 && t.pt >= stage.h - t.ph - 1e-9, "no empty top or bottom edge");
      assert.ok(Math.abs(t.pw / t.ph - CANVAS.width / CANVAS.height) < 1e-9, "aspect kept");
      assert.ok(Math.abs(t.s - t.pw / CANVAS.width) < 1e-12);
    }
  }
});

test("cover maths: pw = max(stageW, stageH x 1448 / 1086) and the focus is centred when the plate is larger than the stage", () => {
  const stage = { w: 1000, h: 1000 };
  const t = coverPlate(stage, CANVAS, { x: 724, y: 543 });
  assert.ok(Math.abs(t.pw - (1000 * 1448) / 1086) < 1e-9);
  const p = toStage(t, { x: 724, y: 543 });
  assert.ok(Math.abs(p.x - 500) < 1e-6 && Math.abs(p.y - 500) < 1e-6);
});

test("garden crop on a phone: 1.15 x the stage width at least, left edge 4 % in, house and cabinet in view", () => {
  const stage = { w: 350, h: 340 };
  const c = cropPlate("garden", stage, CANVAS, V4_ROUTING, "narrow");
  assert.ok(c.transform.pw >= 1.15 * stage.w - 1e-9);
  assert.ok(Math.abs(c.transform.pl - -0.04 * stage.w) < 1e-6);
  const cab = toStage(c.transform, anchors.battery_cabinet);
  const house = toStage(c.transform, anchors.house);
  for (const p of [cab, house]) assert.ok(p.x > 0 && p.x < stage.w && p.y > 0 && p.y < stage.h, JSON.stringify(p));
  assert.equal(c.stageH, stage.h);
});

test("garden crop beside the dock column: the whole canvas, covering the stage", () => {
  const c = cropPlate("garden", { w: 960, h: 600 }, CANVAS, V4_ROUTING, "wide");
  assert.ok(c.transform.pw >= 960 && c.transform.ph >= 600);
  assert.equal(c.rows.y0 >= 0 && c.rows.y1 <= CANVAS.height + 1e-6, true);
});

test("corridor and sky are full-width bands: pl = 0, pw = stage width", () => {
  for (const crop of ["corridor", "sky"] as const) {
    const c = cropPlate(crop, { w: 1390, h: 270 }, CANVAS, V4_ROUTING, "wide");
    assert.equal(c.transform.pl, 0);
    assert.equal(c.transform.pw, 1390);
  }
});

test("corridor: the rows contain the battery cabinet anchor and the end of the grid route with at least 8 % of the band as margin", () => {
  const need = requiredRows("corridor", V4_ROUTING)!;
  assert.equal(need.y0, Math.min(anchors.battery_cabinet.y, V4_ROUTING.power.grid.at(-1)!.y));
  for (const [w, h, cls] of [[1390, 270, "wide"], [790, 220, "mid"], [350, 176, "narrow"], [1920, 270, "wide"]] as const) {
    const c = cropPlate("corridor", { w, h }, CANVAS, V4_ROUTING, cls);
    const band = c.rows.y1 - c.rows.y0;
    assert.ok(c.rows.y0 <= need.y0 - CROP_MARGIN * band + 1e-6, `top margin at ${w}`);
    assert.ok(c.rows.y1 >= need.y1 + CROP_MARGIN * band - 1e-6, `bottom margin at ${w}`);
    assert.ok(Math.abs(band * c.transform.s - c.stageH) < 1e-6, "rows x scale = stage height");
  }
});

test("a band GROWS when its required rows plus margin would not fit (it never crops them away)", () => {
  // an override that puts the cabinet and the grid route end far apart
  const wide = mergeRouting(V4_ROUTING, { anchors: { battery_cabinet: { x: 150, y: 150 } } });
  const need = requiredRows("corridor", wide)!;
  const c = cropPlate("corridor", { w: 1390, h: 270 }, CANVAS, wide, "wide");
  assert.ok(c.stageH > 270);
  const band = c.rows.y1 - c.rows.y0;
  assert.ok(c.rows.y0 <= need.y0 - CROP_MARGIN * band + 1e-6 && c.rows.y1 >= need.y1 + CROP_MARGIN * band - 1e-6);
});

test("sky: a band centred on the main_pv anchor", () => {
  const c = cropPlate("sky", { w: 1390, h: 270 }, CANVAS, V4_ROUTING, "wide");
  assert.ok(Math.abs((c.rows.y0 + c.rows.y1) / 2 - anchors.main_pv.y) < 1e-6);
  assert.ok(c.rows.y0 >= 0 && c.rows.y1 <= CANVAS.height);
});

test("the gauge is drawn on the scene only in gentle mode, from 640 px, with a model", () => {
  assert.equal(gaugeOnScene("gentle", "mid", true), true);
  assert.equal(gaugeOnScene("gentle", "wide", true), true);
  assert.equal(gaugeOnScene("gentle", "narrow", true), false);
  assert.equal(gaugeOnScene("gentle", "wide", false), false);
  for (const m of ["home", "masters", "strategy", "history"] as const) assert.equal(gaugeOnScene(m, "wide", true), false);
});

test("the docked gauge stays inside the stage and above the lip", () => {
  const stage = { w: 900, h: 420 };
  const c = cropPlate("garden", stage, CANVAS, V4_ROUTING, "mid");
  const r = gaugeRect(stage, c.transform, anchors, 52);
  assert.ok(r.x >= 8 && r.x + r.w <= stage.w - 8 && r.y >= 8 && r.y + r.h <= stage.h - 52 - 8 + 1e-9);
  assert.equal(rectsOverlap({ x: 0, y: 0, w: 10, h: 10 }, { x: 10, y: 0, w: 5, h: 5 }), false);
  assert.equal(rectsOverlap({ x: 0, y: 0, w: 10, h: 10 }, { x: 9, y: 0, w: 5, h: 5 }), true);
  assert.equal(rectsOverlap({ x: 0, y: 0, w: 10, h: 10 }, { x: 12, y: 0, w: 5, h: 5 }, 4), true, "a gap counts");
});
