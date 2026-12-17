import { test } from "node:test";
import assert from "node:assert/strict";
import { parseAutoInputs } from "../src/model/autoInputs.ts";
import { readGentleInputs } from "../src/model/inputs.ts";
import { PLAN_SEND_HORIZON_MS, readWindow } from "../src/model/window.ts";
import { railModel } from "../src/model/rail.ts";
import { DEV, IDS, NOW, TZ, asStates, autoInputs, base, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";

const win = (s: States, nowMs = NOW) => {
  const inp = readGentleInputs(IDS, DEV, asStates(s), nowMs, TZ);
  return readWindow(inp, inp.autoInputs);
};
const slotsNoSensors = (s: States): States =>
  patch(s, { [IDS.window_start]: "unavailable", [IDS.window_end]: "unavailable", [IDS.target_effective]: "unavailable", [IDS.target_configured]: "unavailable" });

test("the window sensors win while they are readable", () => {
  const w = win(base());
  assert.equal(w.known, true);
  assert.equal(w.source, "sensors");
  assert.equal(w.phase, "open");
  assert.equal(w.startMs, Date.parse("2026-12-14T00:30:00Z"));
  assert.equal(w.endMs, Date.parse("2026-12-14T05:30:00Z"));
});

test("the sensors are unavailable for about 7 hours a day (F-4): the six slots show tonight's window instead", () => {
  const w = win(slotsNoSensors(base()), Date.parse("2026-12-14T10:00:00Z"));
  assert.equal(w.source, "table");
  assert.equal(w.phase, "ahead");
  assert.equal(w.startMs, Date.parse("2026-12-15T00:30:00Z"));
  assert.equal(w.endMs, Date.parse("2026-12-15T05:30:00Z"));
  assert.equal(w.tableTargetPct, 80);
  assert.equal(w.gridSlotCount, 1);
  // a 5 hour window can be planned from its start: the plan horizon is 5 h 38 min before the end
  assert.equal(w.opensMs, w.startMs);
  assert.equal(PLAN_SEND_HORIZON_MS, 20_280_000);
});

test("a long window opens its plan 5 h 38 min before its end, not at its start", () => {
  const ok = slotsNoSensors(base());
  patch(ok, { [`sensor.${DEV}_ecco_timezone1_time`]: "00:00", [`sensor.${DEV}_ecco_timezone2_time`]: "08:00", [`sensor.${DEV}_ecco_timezone3_time`]: "12:00", [`sensor.${DEV}_ecco_timezone4_time`]: "16:00", [`sensor.${DEV}_ecco_timezone5_time`]: "19:00", [`sensor.${DEV}_ecco_timezone6_time`]: "22:00" });
  const w = win(ok, Date.parse("2026-12-14T10:00:00Z"));
  assert.equal(w.source, "table");
  assert.equal(w.startMs, Date.parse("2026-12-15T00:00:00Z"));
  assert.equal(w.endMs, Date.parse("2026-12-15T08:00:00Z"));
  assert.equal(w.opensMs, Date.parse("2026-12-15T08:00:00Z") - PLAN_SEND_HORIZON_MS);
});

test("the table window wraps past midnight and follows the zone's clock (BST)", () => {
  const w = win(slotsNoSensors(base()), Date.parse("2026-07-14T10:00:00Z"));
  // 00:30 BST is 23:30 UTC the evening before
  assert.equal(w.startMs, Date.parse("2026-07-14T23:30:00Z"));
  assert.equal(w.endMs, Date.parse("2026-07-15T04:30:00Z"));
  const wrap = slotsNoSensors(base());
  patch(wrap, { [`sensor.${DEV}_ecco_timezone1_charge`]: "None", [`sensor.${DEV}_ecco_timezone6_charge`]: "Grid", [`sensor.${DEV}_ecco_timezone6_soc`]: "70" });
  const w2 = win(wrap, Date.parse("2026-12-14T10:00:00Z"));
  assert.equal(w2.startMs, Date.parse("2026-12-14T22:00:00Z"));
  assert.equal(w2.endMs, Date.parse("2026-12-15T00:30:00Z"));
  assert.equal(w2.tableTargetPct, 70);
});

test("inside a table window that the sensors do not report, the window is open now", () => {
  const w = win(slotsNoSensors(base()), Date.parse("2026-12-14T03:00:00Z"));
  assert.equal(w.phase, "open");
  assert.equal(w.startMs, Date.parse("2026-12-14T00:30:00Z"));
});

test("two Grid slots: the next one that has not ended", () => {
  const s = slotsNoSensors(base());
  patch(s, { [`sensor.${DEV}_ecco_timezone4_charge`]: "Grid", [`sensor.${DEV}_ecco_timezone4_soc`]: "90" });
  const w = win(s, Date.parse("2026-12-14T10:00:00Z"));
  assert.equal(w.gridSlotCount, 2);
  assert.equal(w.startMs, Date.parse("2026-12-14T16:00:00Z"));
  assert.equal(w.endMs, Date.parse("2026-12-14T19:00:00Z"));
  assert.equal(w.tableTargetPct, 90);
});

test("a table that cannot be read is not drawn (never a partial table), and says why", () => {
  const s = slotsNoSensors(base());
  patch(s, { [`sensor.${DEV}_ecco_timezone3_time`]: "unavailable" });
  const w = win(s);
  assert.equal(w.known, false);
  assert.equal(w.source, "none");
  assert.equal(w.reason, "The inverter's time slots cannot be read, so tonight's window is not shown.");
  // an invalid cycle is not drawn either
  const bad = slotsNoSensors(base());
  patch(bad, { [`sensor.${DEV}_ecco_timezone3_time`]: "03:00" });
  assert.equal(win(bad).known, false);
});

test("no Grid slot at all: 'No charging window is set.'", () => {
  const s = slotsNoSensors(base());
  for (let n = 1; n <= 6; n += 1) s[`sensor.${DEV}_ecco_timezone${n}_charge`] = { state: "None" };
  const w = win(s);
  assert.equal(w.known, false);
  assert.equal(w.reason, "No charging window is set.");
  assert.equal(w.gridSlotCount, 0);
});

test("the manual pair gives a finish time and no start", () => {
  const s = slotsNoSensors(base());
  for (let n = 1; n <= 6; n += 1) s[`sensor.${DEV}_ecco_timezone${n}_charge`] = { state: "None" };
  patch(s, { [IDS.auto_inputs]: autoInputs({ src: "manual" }) });
  const w = win(s);
  assert.equal(w.source, "manual");
  assert.equal(w.startMs, null);
  assert.equal(w.endMs, Date.parse("2026-12-14T05:30:00Z"));
  assert.equal(parseAutoInputs(autoInputs({ src: "manual" })).ok, true);
});

test("a sensor window that has already ended is not used", () => {
  const w = win(base(), Date.parse("2026-12-14T06:00:00Z"));
  assert.equal(w.source, "table");
  assert.equal(w.phase, "ahead");
  assert.equal(w.startMs, Date.parse("2026-12-15T00:30:00Z"));
});

// ---- the rail --------------------------------------------------------------------------------------------------------------------------

const START = Date.parse("2026-12-14T00:30:00Z");
const END = Date.parse("2026-12-14T05:30:00Z");

test("the rail: now, the diamond and the flag sit on the axis; the hours are ticked", () => {
  const r = railModel({ startMs: START, endMs: END, nowMs: Date.parse("2026-12-14T02:10:00Z"), tz: TZ, etaMs: Date.parse("2026-12-14T03:22:00Z"), cannotFinish: false, finishByMs: Date.parse("2026-12-14T05:15:00Z"), opensIn: null });
  assert.ok(r);
  if (!r) return;
  assert.equal(r.phase, "open");
  assert.equal(r.n, Math.round((4 + (100 / 300) * 92) * 10) / 10);
  assert.equal(r.est, Math.round((4 + (172 / 300) * 92) * 10) / 10);
  assert.equal(r.p, r.est);
  assert.equal(r.nowLabel, "now 02:10");
  assert.equal(r.estLabel, "03:22 est.");
  assert.equal(r.finishByLabel, "aim 05:15", "the aim is 15 minutes before the window closes");
  assert.equal(r.startLabel, "00:30");
  assert.equal(r.endLabel, "05:30");
  // ticks: the two edges and the whole hours between (01:00 to 05:00)
  assert.equal(r.ticks.length, 2 + 5);
  assert.equal(r.ticks[0], 4);
  assert.equal(r.ticks[r.ticks.length - 1], 96);
});

test("the flag reads 'finish by' when the aim is the window end", () => {
  const r = railModel({ startMs: START, endMs: END, nowMs: Date.parse("2026-12-14T02:10:00Z"), tz: TZ, etaMs: null, cannotFinish: false, finishByMs: END, opensIn: null });
  assert.equal(r?.finishByLabel, "finish by 05:30");
});

test("before the window: nothing is done, no now flag, and it says when it opens", () => {
  const r = railModel({ startMs: START, endMs: END, nowMs: Date.parse("2026-12-13T21:40:00Z"), tz: TZ, etaMs: Date.parse("2026-12-14T03:00:00Z"), cannotFinish: false, finishByMs: null, opensIn: "2 h 50 min" });
  assert.equal(r?.phase, "ahead");
  assert.equal(r?.n, null);
  assert.equal(r?.est, null, "no finish is placed before the charge starts");
  assert.equal(r?.p, null);
  assert.equal(r?.opensLabel, "Opens in 2 h 50 min");
});

test("after the window: dim, nothing projected", () => {
  const r = railModel({ startMs: START, endMs: END, nowMs: Date.parse("2026-12-14T06:00:00Z"), tz: TZ, etaMs: null, cannotFinish: false, finishByMs: null, opensIn: null });
  assert.equal(r?.phase, "over");
  assert.equal(r?.dim, true);
  assert.equal(r?.n, null);
});

test("a finish that cannot be reached: hatched to the end, no diamond; a marker outside the window is not drawn", () => {
  const r = railModel({ startMs: START, endMs: END, nowMs: Date.parse("2026-12-14T02:10:00Z"), tz: TZ, etaMs: null, cannotFinish: true, finishByMs: Date.parse("2026-12-14T09:00:00Z"), opensIn: null });
  assert.equal(r?.p, 96);
  assert.equal(r?.est, null);
  assert.equal(r?.d, null);
  const late = railModel({ startMs: START, endMs: END, nowMs: Date.parse("2026-12-14T02:10:00Z"), tz: TZ, etaMs: Date.parse("2026-12-14T07:00:00Z"), cannotFinish: false, finishByMs: null, opensIn: null });
  assert.equal(late?.est, null);
  assert.equal(railModel({ startMs: END, endMs: START, nowMs: START, tz: TZ, etaMs: null, cannotFinish: false, finishByMs: null, opensIn: null }), null);
});

test("rail labels never run off the card or sit on a neighbour: they anchor to the nearer end, and a colliding word is left to the figure and the aria label", () => {
  const at = (nowIso: string, etaIso: string | null, byIso: string | null) =>
    railModel({ startMs: START, endMs: END, nowMs: Date.parse(nowIso), tz: TZ, etaMs: etaIso ? Date.parse(etaIso) : null, cannotFinish: false, finishByMs: byIso ? Date.parse(byIso) : null, opensIn: null });
  // just after the window opens, the now flag hugs the left end
  const early = at("2026-12-14T00:40:00Z", "2026-12-14T03:00:00Z", "2026-12-14T05:15:00Z");
  assert.equal(early?.place.now, "l");
  assert.equal(early?.place.est?.side, "below");
  assert.equal(early?.place.finishBy, "r");
  // near the end of the window the now flag is anchored to the right end and the finish word would sit on it: it is dropped, the flag is not
  const late = at("2026-12-14T05:05:00Z", "2026-12-14T05:20:00Z", "2026-12-14T05:15:00Z");
  assert.equal(late?.place.now, "r");
  assert.equal(late?.place.finishBy, null);
  assert.notEqual(late?.d, null, "the flag is still drawn");
  assert.notEqual(late?.finishByLabel, null, "and its words stay in the model for the aria label");
  // a diamond in an end zone speaks above the track when nothing is close, else it keeps quiet
  const edge = at("2026-12-14T02:00:00Z", "2026-12-14T05:10:00Z", "2026-12-14T05:15:00Z");
  assert.equal(edge?.place.est, null, "the diamond is next to the finish flag: one of the two words only");
  const alone = at("2026-12-14T02:00:00Z", "2026-12-14T05:10:00Z", null);
  assert.equal(alone?.place.est?.side, "above");
  assert.equal(alone?.place.est?.anchor, "r");
});
