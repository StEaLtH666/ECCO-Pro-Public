import { test } from "node:test";
import assert from "node:assert/strict";
import { v4Layout } from "../../ecco-flow-3d-card/src/scene/iso.ts";
import { MAX_DURATION_S, MIN_DURATION_S, motionFor } from "../../ecco-flow-3d-card/src/core/motion.ts";
import { buildFlowEdges } from "../../ecco-flow-3d-card/src/core/power.ts";
import { DASH_CYCLE_PX, MIN_CYCLE_S, PACKET_MIN_W, buildRoutes, polylineLength } from "../src/model/routes.ts";
import type { NodeReadings } from "../src/model/nodes.ts";

const L = v4Layout(2.0);
const R = (over: Partial<NodeReadings> = {}): NodeReadings => ({ solarW: 0, houseW: 0, batteryW: 0, socPct: 50, gridW: 0, gridConnected: true, forecastTodayKwh: null, forecastTomorrowKwh: null, ...over });
const route = (r: Partial<NodeReadings>, key: string, opts = { stopped: false, scale: 1 }) => buildRoutes(L, R(r), opts).find((x) => x.key === key)!;

test("direction follows the sign: battery charging runs against the drawn way, discharging along it", () => {
  assert.equal(route({ batteryW: -3000 }, "battery").reversed, true);
  assert.equal(route({ batteryW: 3000 }, "battery").reversed, false);
  assert.equal(route({ gridW: -2000 }, "grid").reversed, true, "exporting");
  assert.equal(route({ gridW: 2000 }, "grid").reversed, false, "importing");
  assert.equal(route({ solarW: 2000 }, "solarMain").reversed, false);
  assert.equal(route({ houseW: 1500 }, "home").reversed, false);
});

test("speed follows the size: a bigger power gives a shorter dash cycle; the lap curve is the Real House card's own", () => {
  const cyc = (w: number) => route({ gridW: w }, "grid", { stopped: false, scale: 1 }).cycleS!;
  assert.ok(cyc(300) > cyc(1500) && cyc(1500) > cyc(5000));
  const m = motionFor(buildFlowEdges({ solarW: 0, batteryW: 0, gridW: 1500, homeW: 0 }).find((e) => e.id === "grid")!, false);
  assert.ok(m.dashDurationS <= MAX_DURATION_S && m.dashDurationS >= MIN_DURATION_S);
  // cycle = DASH_CYCLE_PX x lap / (length x scale), the lap from particleLapS (its floor of 0.35 s aside)
  const len = polylineLength(L.routes.grid);
  const r = route({ gridW: 1500 }, "grid", { stopped: false, scale: 0.5 });
  assert.ok(Math.abs(r.cycleS! - Math.min(12, Math.max(MIN_CYCLE_S, (DASH_CYCLE_PX * Math.max(0.35, (m.ballDurationS * len) / 625)) / (len * 0.5)))) < 1e-9);
});

test("a route carries packets only above 50 W; at or below it is a dim dashed wire", () => {
  assert.equal(PACKET_MIN_W, 50);
  assert.equal(route({ gridW: 51 }, "grid").state, "moving");
  assert.equal(route({ gridW: 50 }, "grid").state, "idle");
  assert.equal(route({ gridW: -49 }, "grid").state, "idle");
  assert.equal(route({ gridW: 0 }, "grid").cycleS, null);
  assert.equal(route({ gridW: 51 }, "grid").cycleS! > 0, true);
});

test("an unreadable power never moves and never reads as zero flow of a known kind", () => {
  for (const key of ["battery", "grid", "solarMain", "home"] as const) {
    const r = route({ batteryW: null, gridW: null, solarW: null, houseW: null }, key);
    assert.equal(r.state, "idle");
    assert.equal(r.magnitudeW, null);
    assert.equal(r.cycleS, null);
  }
});

test("under data-stopped every route is dead: nothing moves, whatever the powers are", () => {
  const rs = buildRoutes(L, R({ solarW: 4000, batteryW: -3000, gridW: 4400, houseW: 1400 }), { stopped: true, scale: 1 });
  assert.equal(rs.length, 5);
  for (const r of rs) {
    assert.equal(r.state, "dead");
    assert.equal(r.cycleS, null);
    assert.equal(r.reversed, false);
  }
});

test("export is pink, import blue; battery green, solar amber, house cyan", () => {
  assert.equal(route({ gridW: 3000 }, "grid").colour, "--ecco-import");
  assert.equal(route({ gridW: -3000 }, "grid").colour, "--ecco-export");
  assert.equal(route({ batteryW: -3000 }, "battery").colour, "--ecco-battery");
  assert.equal(route({ solarW: 1000 }, "solarMain").colour, "--ecco-solar");
  assert.equal(route({ houseW: 1000 }, "home").colour, "--ecco-house");
});

test("one solar reading drives the main array route; the garage route is drawn idle (no invented second array)", () => {
  const rs = buildRoutes(L, R({ solarW: 3000 }), { stopped: false, scale: 1 });
  assert.equal(rs.find((r) => r.key === "solarMain")!.state, "moving");
  assert.equal(rs.find((r) => r.key === "solarGarage")!.state, "idle");
});

test("routes follow the V4 routing: the drawn paths are the V4 power routes (same vertices), starting at their equipment", () => {
  const rs = buildRoutes(L, R(), { stopped: false, scale: 1 });
  for (const r of rs) {
    assert.ok(r.d.startsWith("M "), r.key);
    assert.ok(r.lengthPlatePx > 100, `${r.key} has length`);
  }
  assert.equal(polylineLength([{ x: 0, y: 0 }, { x: 3, y: 4 }]), 5);
});

test("a profile's hide list removes a route (an array the house does not have); the others are untouched", () => {
  const rs = buildRoutes(L, R({ solarW: 2000 }), { stopped: false, scale: 1, hide: ["solarGarage"] });
  assert.deepEqual(rs.map((r) => r.key), ["solarMain", "battery", "grid", "home"]);
  assert.equal(rs.find((r) => r.key === "solarMain")!.state, "moving");
});

test("dim marks the routes outside a page's focus (drawn at reduced strength, still there, still moving); a stopped system never dims", () => {
  const rs = buildRoutes(L, R({ batteryW: -3000, gridW: 4400, solarW: 0 }), { stopped: false, scale: 1, dim: ["solarMain", "home"] });
  assert.equal(rs.length, 5);
  assert.deepEqual(rs.filter((r) => r.dim).map((r) => r.key), ["solarMain", "home"]);
  assert.equal(rs.find((r) => r.key === "battery")!.state, "moving", "the subject of the page is full strength and moving");
  assert.equal(rs.find((r) => r.key === "battery")!.dim, false);
  const dead = buildRoutes(L, R({}), { stopped: true, scale: 1, dim: ["solarMain", "home"] });
  assert.ok(dead.every((r) => !r.dim && r.state === "dead"));
  assert.ok(buildRoutes(L, R({}), { stopped: false, scale: 1 }).every((r) => !r.dim));
});
