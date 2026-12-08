// Gentle night planner, CURRENT adapter (src/gentleAmps.ts), unit, property and closed-loop tests. READ ONLY: these drive a pure function. Seeded, so a failure reproduces.
// Independence note: the numbers marked "by hand" are worked out here from the stated plant (battery amps = min(gain x register amps, plateau), power = amps x
// voltage), not copied from the code. The closed-loop part runs against the independent truth battery (test/support/gentleNightTruth.ts, which imports nothing
// from src/) with the register value in the loop: the truth's charge power is min(gain x register, plateau) x voltage with the truth's OWN knee and tail.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { planGentleNightAmps, ampsToBatteryW, batteryWToRegisterA, GENTLE_AMPS_PARAMS, GENTLE_AMPS_CODES, GENTLE_AMPS_ACTUATION_NOTE, BATTERY_VOLTAGE_RANGE_V, IMPORT_SIZING_VOLTAGE_V } from "../src/gentleAmps.ts";
import type { GentleAmpsInput, GentleAmpsPlan } from "../src/gentleAmps.ts";
import * as AMPS_MODULE from "../src/gentleAmps.ts";
import { planGentleNight, NIGHT_CODES } from "../src/gentleNight.ts";
import { CONTROLLER_LABEL } from "../src/gentleController.ts";
import { createTruth } from "./support/gentleNightTruth.ts";
import type { Truth, TruthParams } from "./support/gentleNightTruth.ts";
import { rng } from "./fixtures.ts";

const ORD = { changeAtMin: 0, deltaMin: 0 } as const;
const base: GentleAmpsInput = {
  targetSocPct: 60, chargeWindow: { startMin: 30, endMin: 330 }, clockDay: ORD, elapsedMin: 0, socPct: 20, socAgeMin: 1, capacityKwh: 31.7,
  household: { demandPeakW: 1000, demandAgeMin: 1 },
  reg230OriginalA: 185, reg210A: 190, reg210AgeMin: 1, reg230NowA: null, lastWrittenA: null, batteryVoltageV: 54.5, batteryVoltageAgeMin: 1,
  // 60 A is the lowest value the floor may be configured to: most tests use it to see the whole range of values; the default floor (120 A) has its own tests below
  floorA: 60,
};
/** The same night with the DEFAULT floor (the owner's 120 A). */
const runDefault = (over: Partial<GentleAmpsInput> = {}): GentleAmpsPlan => planGentleNightAmps({ ...base, floorA: undefined, ...over });
const run = (over: Partial<GentleAmpsInput> = {}): GentleAmpsPlan => planGentleNightAmps({ ...base, ...over });
const mid = (over: Partial<GentleAmpsInput> = {}): GentleAmpsPlan =>
  run({ reg230NowA: 80, lastWrittenA: 80, socPct: 20, elapsedMin: 120, inForce: { lastChangeAtMin: 0, changesUsed: 0 }, ...over });
const GAIN = 0.95;
const PLATEAU = 157;
/** The charger efficiency of the import model (AC to battery DC): the default. */
const EFF = 0.93;
const near = (a: number | null | undefined, b: number, tol: number, what: string): void => assert.ok(typeof a === "number" && Math.abs(a - b) <= tol, what + ": " + a + " against " + b);

function assertRefused(p: GentleAmpsPlan, code: string, what: string): void {
  assert.equal(p.status, "NO_RECOMMENDATION", what);
  assert.equal(p.register230A, null, what);
  assert.equal(p.change, "NONE", what);
  assert.equal(p.ordinaryChange, false, what);
  assert.equal(p.holdReachesTarget, null, what);
  assert.ok(p.codes[0] === code || p.plannerCodes[0] === code, what + ": expected " + code + ", got " + p.codes.join(",") + " / " + p.plannerCodes.join(","));
  assert.ok(p.explanation.startsWith(code + ": "), what + ": explanation " + p.explanation);
  assert.equal(p.actuationSupported, false);
}

// ---- the table, the label, the honest "applies nothing" ------------------------------------------------------------------------------------------------

test("the parameter table: the stated values, kinds and units, frozen, and every code has a text", () => {
  const v = (k: keyof typeof GENTLE_AMPS_PARAMS): number | null => GENTLE_AMPS_PARAMS[k].value;
  assert.deepEqual([v("stepA"), v("floorA"), v("maxOrdinaryChanges"), v("dwellMin"), v("settleSeconds"), v("gain"), v("plateauA"), v("importCeilingW"), v("bufferMin")], [5, 120, 8, 10, 90, 0.95, 157, 11000, 60]);
  assert.equal(GENTLE_AMPS_PARAMS.chargerEfficiency.value, 0.93);
  assert.equal(GENTLE_AMPS_PARAMS.chargerEfficiency.kind, "PROVISIONAL");
  assert.deepEqual([v("maxReg210AgeMin"), v("maxVoltageAgeMin"), v("holdMarginMin"), v("maxReg230A"), v("slewA")], [15, 15, 10, 185, 40]);
  assert.equal(IMPORT_SIZING_VOLTAGE_V, 56, "the import is sized at the higher of the reading and 56 V");
  assert.equal(GENTLE_AMPS_PARAMS.floorA.kind, "OWNER_SET");
  assert.match(GENTLE_AMPS_PARAMS.floorA.meaning, /Nothing below 120 A is measured/);
  assert.equal(GENTLE_AMPS_PARAMS.gain.kind, "MEASURED");
  assert.equal(GENTLE_AMPS_PARAMS.plateauA.kind, "MEASURED");
  assert.equal(GENTLE_AMPS_PARAMS.bufferMin.kind, "OWNER_SET");
  assert.equal(GENTLE_AMPS_PARAMS.importCeilingW.kind, "PROVISIONAL");
  for (const [k, p] of Object.entries(GENTLE_AMPS_PARAMS)) {
    assert.ok(["PROVISIONAL", "OWNER_SET", "MEASURED"].includes(p.kind), k);
    assert.ok(p.unit !== "" && p.meaning !== "" && p.replacedBy !== "", k);
    assert.ok(Object.isFrozen(p), k);
  }
  assert.ok(Object.isFrozen(GENTLE_AMPS_PARAMS));
  assert.deepEqual([...BATTERY_VOLTAGE_RANGE_V], [30, 80]);
  assert.equal(new Set(GENTLE_AMPS_CODES).size, GENTLE_AMPS_CODES.length);
});

test("every result is labelled 'model, not a command', says it applies nothing, and carries one 'CODE: text' explanation", () => {
  const cases: GentleAmpsPlan[] = [run(), run({ socPct: 5, targetSocPct: 90 }), run({ socPct: 60 }), run({ reg210A: null }), run({ socPct: null }), planGentleNightAmps(null as never), mid({ socPct: 22 })];
  for (const p of cases) {
    assert.equal(p.label, CONTROLLER_LABEL);
    assert.equal(p.label, "model, not a command");
    assert.equal(p.actuationSupported, false);
    assert.equal(p.actuationNote, GENTLE_AMPS_ACTUATION_NOTE);
    assert.match(p.explanation, /^[A-Z0-9_]+: [A-Z]/);
    assert.ok(p.codes.length >= 1 && p.codes.every((c) => (GENTLE_AMPS_CODES as readonly string[]).includes(c)));
    for (const c of p.plannerCodes) assert.ok((NIGHT_CODES as readonly string[]).includes(c));
    if (p.planner !== null) {
      assert.equal(p.planner.actuationSupported, false);
      assert.equal(p.planner.guarantee, "NONE");
    }
  }
});

// ---- the conversions, by hand --------------------------------------------------------------------------------------------------------------------------

test("by hand: register amps to battery power (min(gain x amps, plateau) x volts)", () => {
  // 120 A x 0.95 = 114 A (the measured 114.4 A at 120 A is the same within a percent) x 54.5 V = 6213 W
  assert.deepEqual(ampsToBatteryW(120, 54.5, GAIN, PLATEAU), { value: 6213, reason: null });
  near(ampsToBatteryW(120, 54.5, GAIN, PLATEAU).value, 114 * 54.5, 1e-9, "114 A at 54.5 V");
  // 185 A x 0.95 = 175.75 A is above the plateau: the plateau (157 A x 54.5 V = 8556.5 W) limits, the register does not bind
  assert.deepEqual(ampsToBatteryW(185, 54.5, GAIN, PLATEAU), { value: 8556.5, reason: null });
  // the crossover is plateau / gain = 165.263 A: just below it the register binds, just above it the plateau does
  near(ampsToBatteryW(165, 54.5, GAIN, PLATEAU).value, 165 * 0.95 * 54.5, 1e-9, "165 A");
  assert.equal(ampsToBatteryW(166, 54.5, GAIN, PLATEAU).value, 157 * 54.5);
  assert.equal(ampsToBatteryW(0, 54.5, GAIN, PLATEAU).value, 0);
  // another voltage and gain: 100 A x 1.0 x 52 V = 5200 W
  assert.equal(ampsToBatteryW(100, 52, 1, 157).value, 5200);
});

test("by hand: battery power to register amps rounds UP to the step, then clamps to [floor, ceiling]", () => {
  const f = (w: number, floor = 60, ceil = 185, step = 5, volts = 54.5) => batteryWToRegisterA(w, volts, GAIN, PLATEAU, floor, ceil, step);
  // 54.5 V x 0.95 = 51.775 W per register amp: 6213 W is exactly 120 A, so no round up; one watt more needs 120.02 A, which rounds up to 125
  assert.deepEqual(f(6213), { value: 120, reason: null, clamp: null });
  assert.equal(f(6214).value, 125);
  assert.equal(f(6000).value, 120, "115.9 A rounds up to 120");
  assert.equal(f(4000).value, 80, "77.26 A rounds up to 80");
  assert.equal(f(8000).value, 155, "154.5 A rounds up to 155");
  // never under-delivers: the power of the answer is at least the power asked, for every watt of a sweep
  for (let w = 3200; w <= 8500; w += 37) {
    const r = f(w).value as number;
    assert.ok(r % 5 === 0 && r >= w / 51.775 - 1e-9 && r < w / 51.775 + 5 + 1e-9, "w " + w + " -> " + r);
  }
  // the floor: 1000 W is 19.3 A and the floor is 60 A
  assert.deepEqual(f(1000), { value: 60, reason: null, clamp: "FLOOR" });
  assert.equal(f(1000, 62).value, 65, "a floor off the step is rounded UP: 65 A");
  assert.equal(f(0).value, 60, "0 W is the floor, never below it");
  // the ceiling: 8000 W needs 155 A, the ceiling 150 A wins; one that is off the step is rounded DOWN (162 -> 160)
  assert.deepEqual(f(8000, 60, 150), { value: 150, reason: null, clamp: "CEILING" });
  assert.equal(f(8200, 60, 162).value, 160);
  // power the plant can never deliver (above plateau x volts = 8556.5 W): the ceiling
  assert.deepEqual(f(8600), { value: 185, reason: null, clamp: "PLATEAU" });
  assert.equal(f(8556.5).value, 170, "exactly the plateau power is 165.26 A, rounded up to 170");
  // a ceiling just above the floor works, a ceiling below it is refused (never above the ceiling)
  assert.equal(f(5000, 60, 62).value, 60);
  assert.deepEqual(f(5000, 60, 55), { value: null, reason: "CEILING_BELOW_FLOOR", clamp: null });
  assert.equal(f(5000, 60, 60).value, 60);
  // another step: 10 A
  assert.equal(f(6214, 60, 185, 10).value, 130);
  assert.equal(f(4000, 60, 185, 10).value, 80);
  // another voltage: 4000 W at 50 V x 0.95 = 47.5 W per amp = 84.2 A -> 85 A
  assert.equal(f(4000, 60, 185, 5, 50).value, 85);
});

test("unknown, negative or non-numeric inputs are never guessed: null and a reason code", () => {
  const bad = [null, undefined, NaN, Infinity, -Infinity, -1, "5", {}, []] as unknown[];
  for (const x of bad) {
    assert.deepEqual(ampsToBatteryW(x as number, 54.5, GAIN, PLATEAU), { value: null, reason: "AMPS_INVALID" }, String(x));
    assert.deepEqual(batteryWToRegisterA(x as number, 54.5, GAIN, PLATEAU, 60, 185), { value: null, reason: "POWER_INVALID", clamp: null }, String(x));
    if (x !== undefined) assert.equal(ampsToBatteryW(100, x as number, GAIN, PLATEAU).reason, x === -1 ? "VOLTAGE_IMPLAUSIBLE" : "VOLTAGE_UNKNOWN", "voltage " + String(x));
  }
  for (const volts of [0, 29.99, 80.01, 500]) assert.equal(ampsToBatteryW(100, volts, GAIN, PLATEAU).reason, "VOLTAGE_IMPLAUSIBLE", "voltage " + volts);
  for (const volts of [30, 80]) assert.equal(ampsToBatteryW(100, volts, GAIN, PLATEAU).reason, null, "voltage " + volts);
  for (const g of [0, -0.5, NaN, 0.49, 1.11, Infinity, null]) assert.equal(ampsToBatteryW(100, 54.5, g as number, PLATEAU).reason, "PARAMS_INVALID", "gain " + g);
  for (const pl of [0, -1, NaN, 19, 401, null]) assert.equal(ampsToBatteryW(100, 54.5, GAIN, pl as number).reason, "PARAMS_INVALID", "plateau " + pl);
  const conv = (floor: unknown, ceil: unknown, step: unknown) => batteryWToRegisterA(5000, 54.5, GAIN, PLATEAU, floor as number, ceil as number, step as number);
  for (const c of [NaN, 0, -5, null, undefined, Infinity]) assert.equal(conv(60, c, 5).reason, "PARAMS_INVALID", "ceiling " + c);
  for (const fl of [NaN, -1, null, undefined]) assert.equal(conv(fl, 185, 5).reason, "PARAMS_INVALID", "floor " + fl);
  for (const st of [0, -5, NaN, 2.5, 26, null]) assert.equal(conv(60, 185, st).reason, "PARAMS_INVALID", "step " + st);
  assert.equal(batteryWToRegisterA(5000, null, GAIN, PLATEAU, 60, 185).reason, "VOLTAGE_UNKNOWN");
  assert.equal(batteryWToRegisterA(5000, 20, GAIN, PLATEAU, 60, 185).reason, "VOLTAGE_IMPLAUSIBLE");
});

// ---- a plan, by hand -------------------------------------------------------------------------------------------------------------------------------------

test("by hand: a plateau-only night (reading 20, target 60, 300 min window, 60 min buffer) needs 4000 W, which is 80 A at 54.5 V", () => {
  // the planner's own hand check (test/gentleNight.test.ts): the pessimistic start is 19 points of 31.7 kWh x 1.06 / 0.97 / 100 = 0.34641 kWh each, so 14.203 kWh;
  // at 0.9 x S for the 240 minutes to the deadline S >= 3945 W: the 100 W step is 4000 W. At 54.5 V x 0.95 = 51.775 W per register amp that is 77.26 A, rounded up to 80 A.
  const p = run();
  assert.equal(p.status, "OK");
  assert.equal(p.register230A, 80);
  assert.equal(p.change, "START");
  assert.equal(p.ordinaryChange, false, "a start is free");
  assert.equal(p.neededA, 80);
  assert.equal(p.planner?.now.neededMeetsDeadline, true);
  assert.equal(p.holdReachesTarget, true);
  // the ceiling by hand: the grid import limit leaves (11000 - 1.2 x 1000) x 0.93 = 9114 W, sized at 56 V x 0.95 = 53.2 W per register amp: 171.3 A, so 170 A (the
  // register limits, 185 A and 190 A, are higher)
  assert.equal(p.ceilingA, 170);
  assert.equal(p.bindingLimit, "GRID_HEADROOM");
  assert.equal(p.forced, false);
  assert.deepEqual(p.codes, ["OK_LOWEST_STEP"]);
  assert.ok(p.explanation.startsWith("OK_LOWEST_STEP: "));
  assert.equal(p.plannerStatus, "OK");
  assert.equal(p.planner?.now.setpointW, 4000);
  assert.ok(p.plannerCodes.includes("RATE_GENTLEST") && p.plannerReasons.length === p.plannerCodes.length);
  assert.equal(p.planner?.deadlineMin, 240);
  assert.ok(p.expectedFinish !== null && p.expectedFinish.atMin < 240);
  // 4000 W held for the rest of the window: the pessimistic world finishes before 300 - 10
  const held = p.planner?.band?.pessimisticHeld.finishMin as number;
  assert.ok(held > 230 && held <= 240, "pessimistic held finish " + held);
  // at 50 V the same power needs 84.2 A: 85 A
  assert.equal(run({ batteryVoltageV: 50 }).register230A, 85);
  // the one-step-lower value does NOT reach: 75 A held is 75 x 51.775 = 3883 W, under the 3945 W needed
  const low = planGentleNight({
    targetSocPct: 60, chargeWindow: { startMin: 30, endMin: 330 }, clockDay: ORD, elapsedMin: 0, socPct: 20, socAgeMin: 1, capacityKwh: 31.7, actuatorProfile: "FREE_POWER_LEASE",
    ceilings: [{ name: "x", watts: 8000 }], inForce: { setpointW: 3800, lastChangeAtMin: 0, changesUsed: 0 },
  });
  assert.equal(low.status, "TARGET_AT_RISK");
});

test("the adapter equals the by-hand conversion of the planner's own setpoint on a mid-night grid of states", () => {
  const r = rng(11);
  let compared = 0;
  for (let i = 0; i < 300; i++) {
    const volts = 50 + 6 * r();
    const soc = 15 + Math.floor(60 * r());
    const target = [60, 70, 80, 85, 90][Math.floor(r() * 5)] as number;
    const elapsed = Math.floor(120 * r());
    const p = run({ socPct: soc, targetSocPct: target, batteryVoltageV: volts, elapsedMin: elapsed });
    if (p.status !== "OK" || p.planner === null) continue;
    const sW = p.planner.now.setpointW as number;
    const stepped = Math.max(60, Math.min(185, 5 * Math.ceil(sW / (volts * GAIN) / 5 - 1e-9)));
    assert.equal(p.register230A, stepped, "soc " + soc + " target " + target + " volts " + volts + " S " + sW);
    compared++;
  }
  assert.ok(compared >= 150, "compared " + compared);
});

// ---- fail closed ------------------------------------------------------------------------------------------------------------------------------------------------

test("fail closed: a missing, stale or implausible register 210, voltage or SOC gives no recommendation and says why", () => {
  for (const x of [null, NaN, 0, -5, Infinity]) assertRefused(run({ reg210A: x as number }), "REG210_UNKNOWN", "reg210 " + x);
  for (const x of [null, NaN, -1, 15.01, 16, 1000]) assertRefused(run({ reg210AgeMin: x as number }), "REG210_STALE", "reg210 age " + x);
  assert.equal(run({ reg210AgeMin: 15 }).status, "OK", "exactly at the limit is fresh");
  assert.equal(run({ reg210AgeMin: 0 }).status, "OK");
  assert.equal(run({ reg210AgeMin: 20, overrides: { maxReg210AgeMin: 30 } }).status, "OK", "the limit is an override");
  assertRefused(run({ reg210AgeMin: 31, overrides: { maxReg210AgeMin: 30 } }), "REG210_STALE", "above the overridden limit");
  for (const x of [null, NaN, Infinity]) assertRefused(run({ batteryVoltageV: x as number }), "VOLTAGE_UNKNOWN", "voltage " + x);
  for (const x of [0, -50, 29.9, 80.1, 540]) assertRefused(run({ batteryVoltageV: x }), "VOLTAGE_IMPLAUSIBLE", "voltage " + x);
  for (const x of [null, NaN, -1, 15.01, 16]) assertRefused(run({ batteryVoltageAgeMin: x as number }), "VOLTAGE_STALE", "voltage age " + x);
  assert.equal(run({ batteryVoltageAgeMin: 15 }).status, "OK");
  assertRefused(run({ socPct: null }), "NO_SOC", "no SOC");
  assertRefused(run({ socPct: NaN }), "NO_SOC", "NaN SOC");
  assertRefused(run({ socAgeMin: 16 }), "STALE_SOC", "stale SOC");
  assertRefused(run({ socAgeMin: null }), "STALE_SOC", "SOC age unknown");
  assertRefused(run({ socPct: 140 }), "SOC_IMPLAUSIBLE", "SOC above 100");
  assertRefused(run({ capacityKwh: null }), "CAPACITY_UNUSABLE", "no capacity");
  // a planner refusal keeps the planner's code and text as the explanation
  const p = run({ socAgeMin: 16 });
  assert.deepEqual(p.codes, ["PLANNER_REFUSED"]);
  assert.equal(p.plannerStatus, "INPUTS_UNUSABLE");
  assert.ok(p.explanation.startsWith("STALE_SOC: The SOC reading is older"));
  // no demand while a grid import limit is set (the default): the planner never guesses a demand
  assertRefused(run({ household: undefined }), "DEMAND_UNKNOWN", "no demand");
  assertRefused(run({ household: { demandPeakW: 1000, demandAgeMin: 20 } }), "DEMAND_UNKNOWN", "stale demand");
  // with the import limit switched off (an owner choice) no demand is needed, and the plan says there is no cap
  const open = run({ household: undefined, overrides: { importCeilingW: null } });
  assert.equal(open.status, "OK");
  assert.ok(open.plannerCodes.includes("GRID_LIMIT_UNKNOWN_NO_CAP"));
  // a window that is over, and a call before the window with no drain bound
  assertRefused(run({ elapsedMin: 400 }), "WINDOW_OVER", "window over");
  assertRefused(run({ elapsedMin: -30 }), "PRE_WINDOW_DRAIN_UNKNOWN", "pre-window without a drain bound");
  assert.equal(run({ elapsedMin: -30, drainBoundW: 2500 }).status, "OK");
  // input that is not an object
  for (const x of [null, undefined, 42, "x", true]) assertRefused(planGentleNightAmps(x as never), "INPUT_INVALID", String(x));
});

test("fail closed: register 230 at lease start is required, at least the floor and at most 185 A", () => {
  for (const x of [null, NaN, 0, -185, Infinity, undefined]) assertRefused(run({ reg230OriginalA: x as number }), "REG230_ORIGINAL_UNKNOWN", "original " + x);
  for (const x of [185.01, 186, 190, 230, 1000]) assertRefused(run({ reg230OriginalA: x }), "REG230_ORIGINAL_ABOVE_MAX", "original " + x);
  for (const x of [59.99, 59, 30, 5]) assertRefused(run({ reg230OriginalA: x }), "REG230_ORIGINAL_BELOW_FLOOR", "original " + x);
  assert.equal(run({ reg230OriginalA: 185 }).status, "OK", "185 is allowed");
  assert.equal(run({ reg230OriginalA: 60, socPct: 40 }).register230A, 60, "the floor itself is allowed");
  assert.equal(run({ reg230OriginalA: 70, floorA: 70, socPct: 40 }).register230A, 70, "the floor follows the configuration");
  assertRefused(run({ reg230OriginalA: 70, floorA: 75, socPct: 40 }), "REG230_ORIGINAL_BELOW_FLOOR", "the floor follows the configuration");
  // the ceiling is the smaller of the two registers; below the floor nothing is both safe and allowed
  assertRefused(run({ reg210A: 59 }), "CEILING_BELOW_FLOOR", "reg210 below the floor");
  assertRefused(run({ reg210A: 62, floorA: 65 }), "CEILING_BELOW_FLOOR", "reg210 62 rounds down to 60, under a floor of 65");
  assert.equal(run({ reg210A: 60, socPct: 40 }).register230A, 60);
  assert.equal(run({ reg210A: 64, socPct: 40 }).ceilingA, 60, "a limit off the step rounds down");
});

test("fail closed: parameters outside their bounds and unknown overrides are refused", () => {
  // the floor: 60 to 185 in steps of 5; below 60 or above 185 is refused with a reason
  for (const x of [0, 30, 55, 59.99, 62, 61, 185.5, 190, 400, NaN, Infinity, -60, "60"]) assertRefused(run({ floorA: x as number }), "PARAMS_INVALID", "floor " + x);
  assert.equal(run({ floorA: 60, socPct: 40 }).register230A, 60);
  assert.equal(run({ floorA: 120, socPct: 40 }).register230A, 120);
  assert.equal(run({ floorA: 150, socPct: 40 }).register230A, 150);
  assert.ok(run({ floorA: 55 }).explanation.includes("floorA is not a number inside 60 to 185"), "the reason names the bounds: " + run({ floorA: 55 }).explanation);
  // a floor whose modelled power (185 A is 8556.5 W at 54.5 V) is above the planner's own 8000 W bound cannot be planned: the planner refuses, nothing is recommended
  const top = run({ floorA: 185, socPct: 40 });
  assertRefused(top, "PARAMS_INVALID", "a floor above the planner's 8000 W bound");
  assert.equal(top.plannerStatus, "INPUTS_UNUSABLE");
  for (const x of [0, 0.49, 1.11, NaN, -1, Infinity]) assertRefused(run({ gain: x }), "PARAMS_INVALID", "gain " + x);
  for (const x of [0, 19, 401, NaN, -157]) assertRefused(run({ plateauA: x }), "PARAMS_INVALID", "plateau " + x);
  assertRefused(run({ bufferMin: 7 }), "PARAMS_INVALID", "buffer off the 5 minute grid");
  assertRefused(run({ bufferMin: 125 }), "PARAMS_INVALID", "buffer above 120");
  assertRefused(run({ bufferMin: -5 }), "PARAMS_INVALID", "negative buffer");
  assertRefused(run({ bufferMin: NaN }), "PARAMS_INVALID", "NaN buffer");
  const overrides = (o: Record<string, unknown>): GentleAmpsPlan => run({ overrides: o as never });
  assertRefused(overrides({ gain: 0.9 }), "PARAMS_INVALID", "gain is not an override");
  assertRefused(overrides({ settleSeconds: 60 }), "PARAMS_INVALID", "settle time is documented only");
  assertRefused(overrides({ stepAA: 5 }), "PARAMS_INVALID", "a typo is not silently ignored");
  for (const o of [{ stepA: 0 }, { stepA: 2.5 }, { stepA: 26 }, { maxOrdinaryChanges: -1 }, { maxOrdinaryChanges: 21 }, { maxOrdinaryChanges: 1.5 }, { dwellMin: -1 }, { dwellMin: 241 }, { importCeilingW: -1 }, { importCeilingW: NaN },
    { maxReg210AgeMin: 0 }, { maxVoltageAgeMin: 121 }, { holdMarginMin: 61 }, { bufferMin: 130 }]) assertRefused(overrides(o), "PARAMS_INVALID", JSON.stringify(o));
  assertRefused(run({ overrides: 5 as never }), "PARAMS_INVALID", "overrides not an object");
  // a valid step override: 10 A
  const ten = run({ overrides: { stepA: 10 }, reg230OriginalA: 180 });
  assert.equal(ten.register230A, 80, "77.26 A rounds up to 80 on a 10 A step");
  assert.equal(run({ overrides: { stepA: 10 }, batteryVoltageV: 50 }).register230A, 90, "84.2 A rounds up to 90 on a 10 A step");
});

// ---- a changed-by-someone-else value ----------------------------------------------------------------------------------------------------------------------------

test("a value that is not what the controller last wrote is FOREIGN_CHANGE: no recommendation, nothing guessed", () => {
  const inForce = { lastChangeAtMin: 0, changesUsed: 0 };
  const same = mid({ reg230NowA: 80, lastWrittenA: 80, inForce });
  assert.notEqual(same.status, "NO_RECOMMENDATION");
  for (const now of [85, 79, 60, 185, 80.5, 0]) {
    const p = mid({ reg230NowA: now, lastWrittenA: 80, inForce });
    assertRefused(p, "FOREIGN_CHANGE", "now " + now);
    assert.equal(p.planner, null, "the planner is not even asked");
    assert.equal(p.ceilingA, 185, "the register ceiling is still reported");
  }
  assertRefused(mid({ reg230NowA: null, lastWrittenA: 80, inForce }), "READBACK_MISSING", "no read-back");
  assertRefused(mid({ reg230NowA: NaN, lastWrittenA: 80, inForce }), "READBACK_MISSING", "NaN read-back");
  assertRefused(mid({ reg230NowA: 80, lastWrittenA: NaN, inForce }), "REG230_NOW_INVALID", "last written is not a number");
  // nothing written yet (lastWrittenA null): the register must still hold the original value (or be unread)
  const first = run({ reg230NowA: 185, lastWrittenA: null });
  assert.deepEqual([first.status, first.change, first.ordinaryChange, first.register230A], ["OK", "START", false, 80], "the original value in the register is a START, not a decrease from 185 A");
  assert.equal(run({ reg230NowA: null, lastWrittenA: null }).change, "START");
  assertRefused(run({ reg230NowA: 150, lastWrittenA: null }), "FOREIGN_CHANGE", "someone else's 150 A before the first write is not accepted");
  assertRefused(run({ reg230NowA: NaN, lastWrittenA: null }), "REG230_NOW_INVALID", "NaN before the first write");
  // lastWrittenA is REQUIRED: leaving it out would switch the foreign-change check off
  assertRefused(mid({ lastWrittenA: undefined }), "INPUT_INVALID", "lastWrittenA missing, a value in force");
  assertRefused(run({ lastWrittenA: undefined }), "INPUT_INVALID", "lastWrittenA missing, nothing in force");
  assertRefused(run({ reg230NowA: 150, lastWrittenA: undefined }), "INPUT_INVALID", "someone else's value with lastWrittenA missing is not accepted");
  // the value in force must be a multiple of the step inside the floor and the inverter's range
  for (const now of [58, 62, 187, 190, 100.5, NaN, -5, 0]) assertRefused(mid({ reg230NowA: now, lastWrittenA: now }), "REG230_NOW_INVALID", "in force " + now);
});

// ---- the change rules: dwell, budget, forced decreases, at risk --------------------------------------------------------------------------------------------------------

test("mid-night: KEEP, INCREASE, DECREASE and the planner's holds, as amps", () => {
  const keep = mid({ socPct: 30, elapsedMin: 60 });
  assert.deepEqual([keep.status, keep.register230A, keep.change, keep.codes[0], keep.ordinaryChange], ["OK", 80, "KEEP", "OK_KEEP", false]);
  const up = mid({ socPct: 22, elapsedMin: 60 });
  assert.deepEqual([up.status, up.register230A, up.change, up.ordinaryChange], ["OK", 100, "INCREASE", true]);
  assert.ok(up.plannerCodes.includes("INCREASE_NEEDED"));
  // the planner wants 155 A, a 75 A jump; the executor accepts 40 A at most: the step is recommended (SLEWED) and the plan is judged on holding the step, which misses
  const jump = mid({ socPct: 20, elapsedMin: 120 });
  assert.deepEqual([jump.status, jump.register230A, jump.change, jump.codes, jump.holdReachesTarget, jump.ordinaryChange], ["AT_RISK", 120, "INCREASE", ["AT_RISK_HOLD_MISSES", "SLEWED"], false, true]);
  assert.equal(jump.planner?.status, "OK", "the planner itself says OK at 155 A");
  assert.equal(jump.neededA, 155);
  // ten minutes later the plan is still behind and the ceiling is 170 A: the next step is 40 A again, and the one after that reaches it (10 A, inside the slew limit)
  const next = mid({ reg230NowA: 120, lastWrittenA: 120, socPct: 21, elapsedMin: 130, inForce: { lastChangeAtMin: 120, changesUsed: 1 } });
  assert.deepEqual([next.register230A, next.change, next.codes.includes("SLEWED")], [160, "INCREASE", true]);
  const last = mid({ reg230NowA: 160, lastWrittenA: 160, socPct: 22, elapsedMin: 140, inForce: { lastChangeAtMin: 130, changesUsed: 2 } });
  assert.deepEqual([last.register230A, last.change, last.codes.includes("SLEWED")], [170, "INCREASE", false]);
  // exactly 40 A is not slewed, 45 A is
  const exact = mid({ reg230NowA: 115, lastWrittenA: 115 });
  assert.deepEqual([exact.status, exact.register230A, exact.codes.includes("SLEWED")], ["OK", 155, false]);
  const over = mid({ reg230NowA: 110, lastWrittenA: 110 });
  assert.deepEqual([over.status, over.register230A, over.codes.includes("SLEWED")], ["AT_RISK", 150, true]);
  // a decrease is slewed too: 150 A in force, the planner would go to 70 A, the step is 110 A, and it still reaches the target (a higher value delivers more)
  const down = mid({ reg230NowA: 150, lastWrittenA: 150, socPct: 45, elapsedMin: 120 });
  assert.deepEqual([down.status, down.register230A, down.change, down.ordinaryChange, down.codes], ["OK", 110, "DECREASE", true, ["OK_LOWEST_STEP", "SLEWED"]]);
  assert.ok(down.plannerCodes.includes("DECREASE_SAVES"));
  assert.equal(down.planner?.now.setpointW !== null && (down.planner?.now.setpointW as number) < 4000, true);
  assert.equal(down.neededA, 60, "the lowest step that reaches it is the floor");
  const small = mid({ reg230NowA: 100, lastWrittenA: 100, socPct: 45, elapsedMin: 120 });
  assert.ok(small.register230A !== null && Math.abs(small.register230A - 100) <= 40, "never more than 40 A from the value in force");
  // the dwell (10 minutes): an increase that is needed is held, the value in force stays, the plan is AT_RISK and says why
  const dwell = mid({ inForce: { lastChangeAtMin: 115, changesUsed: 0 } });
  assert.deepEqual([dwell.status, dwell.register230A, dwell.change, dwell.codes[0], dwell.ordinaryChange], ["AT_RISK", 80, "KEEP", "AT_RISK_CHANGE_HELD", false]);
  assert.ok(dwell.plannerCodes.includes("HELD_DWELL"));
  assert.equal(dwell.holdReachesTarget, false);
  assert.equal(mid({ inForce: { lastChangeAtMin: 110, changesUsed: 0 } }).change, "INCREASE", "exactly at the dwell it may change");
  assert.equal(mid({ inForce: { lastChangeAtMin: 111, changesUsed: 0 } }).change, "KEEP");
  // the change budget (8): at the limit no ordinary change; one below it still is
  const spent = mid({ inForce: { lastChangeAtMin: 0, changesUsed: 8 } });
  assert.deepEqual([spent.status, spent.register230A, spent.change, spent.ordinaryChange], ["AT_RISK", 80, "KEEP", false]);
  assert.ok(spent.plannerCodes.includes("HELD_BUDGET"));
  assert.equal(mid({ inForce: { lastChangeAtMin: 0, changesUsed: 7 } }).change, "INCREASE");
  assert.equal(mid({ inForce: { lastChangeAtMin: 0, changesUsed: 2 }, overrides: { maxOrdinaryChanges: 2 } }).change, "KEEP", "the budget is an override");
  assert.equal(mid({ inForce: { lastChangeAtMin: 108, changesUsed: 0 }, overrides: { dwellMin: 5 } }).change, "INCREASE", "the dwell is an override");
});

test("a ceiling that falls under the value in force forces it down, free of the budget and the dwell; the ceiling is never exceeded", () => {
  // register 210 read at 100 A while 150 A is in force and the battery is on plan: a forced decrease, and the planner may go lower still (an ordinary one)
  const f = mid({ reg230NowA: 150, lastWrittenA: 150, reg210A: 100, socPct: 45, elapsedMin: 120, inForce: { lastChangeAtMin: 118, changesUsed: 8 } });
  assert.equal(f.status, "OK");
  assert.ok(f.plannerCodes.includes("FORCED_BELOW_CEILING"));
  assert.ok((f.register230A as number) <= 100 && f.change === "DECREASE", "value " + f.register230A);
  // behind plan: it goes to the ceiling, which is a forced decrease and does not draw on the budget
  const g = mid({ reg230NowA: 150, lastWrittenA: 150, reg210A: 100, socPct: 22, targetSocPct: 90, inForce: { lastChangeAtMin: 118, changesUsed: 8 } });
  assert.deepEqual([g.status, g.register230A, g.change, g.ordinaryChange, g.ceilingA, g.bindingLimit, g.codes[0]], ["AT_RISK", 100, "DECREASE", false, 100, "REG210_BATTERY_MAX_CHARGE", "AT_RISK_RUN_AT_CEILING"]);
  // the original at lease start is the other limit, and a tie names register 230
  assert.equal(run({ reg230OriginalA: 120, reg210A: 150, socPct: 5, targetSocPct: 90 }).bindingLimit, "REG230_AT_LEASE_START");
  assert.equal(run({ reg230OriginalA: 150, reg210A: 120, socPct: 5, targetSocPct: 90 }).bindingLimit, "REG210_BATTERY_MAX_CHARGE");
  assert.equal(run({ reg230OriginalA: 120, reg210A: 120, socPct: 5, targetSocPct: 90 }).bindingLimit, "REG230_AT_LEASE_START");
  assert.equal(run({ reg230OriginalA: 120, reg210A: 150, socPct: 5, targetSocPct: 90 }).register230A, 120, "at risk: the ceiling is min(register 230 at lease start, register 210)");
  assert.equal(run({ reg230OriginalA: 150, reg210A: 120, socPct: 5, targetSocPct: 90 }).register230A, 120);
});

test("a register value above the ceiling is forced down even where the plateau hides it from the power model (175 A in force, 170 A allowed)", () => {
  // 0.95 x 170 = 161.5 A and 0.95 x 175 = 166 A are both above the 157 A plateau, so both deliver 8556.5 W: the planner sees no breach; the register limit still does
  const low = { household: { demandPeakW: 200, demandAgeMin: 1 } };
  const over = mid({ ...low, reg230OriginalA: 170, reg230NowA: 175, lastWrittenA: 175, socPct: 57, targetSocPct: 60, elapsedMin: 114, inForce: { lastChangeAtMin: 112, changesUsed: 9 } });
  assert.equal(over.status, "OK");
  assert.equal(over.ceilingA, 170);
  assert.equal(over.register230A, 170, "down to the ceiling");
  assert.equal(over.change, "DECREASE");
  assert.equal(over.ordinaryChange, false, "forced: free of the budget (9 used) and of the dwell (2 minutes since the last change)");
  assert.equal(over.forced, true);
  assert.deepEqual(over.codes, ["OK_LOWEST_STEP", "FORCED_TO_CEILING"]);
  assert.ok(over.explanation.startsWith("OK_LOWEST_STEP: "));
  const atRisk = mid({ ...low, reg230OriginalA: 170, reg230NowA: 175, lastWrittenA: 175, socPct: 20, targetSocPct: 90, elapsedMin: 114, inForce: { lastChangeAtMin: 112, changesUsed: 9 } });
  assert.deepEqual([atRisk.status, atRisk.register230A, atRisk.change, atRisk.ordinaryChange], ["AT_RISK", 170, "DECREASE", false]);
  assert.ok(atRisk.codes.includes("FORCED_TO_CEILING"));
  // at the ceiling exactly nothing is forced
  const at = mid({ ...low, reg230OriginalA: 170, reg230NowA: 170, lastWrittenA: 170, socPct: 57, targetSocPct: 60, elapsedMin: 114, inForce: { lastChangeAtMin: 0, changesUsed: 0 } });
  assert.ok(!at.codes.includes("FORCED_TO_CEILING") && at.forced === false);
});

test("at risk: the highest allowed value, the target is never lowered, and it says so", () => {
  const deep = run({ socPct: 5, targetSocPct: 90, chargeWindow: { startMin: 30, endMin: 270 } });
  assert.deepEqual([deep.status, deep.register230A, deep.change, deep.codes[0], deep.holdReachesTarget, deep.plannerStatus], ["AT_RISK", 170, "START", "AT_RISK_RUN_AT_CEILING", false, "UNREACHABLE"]);
  assert.ok(deep.explanation.startsWith("AT_RISK_RUN_AT_CEILING: "));
  assert.equal(deep.planner?.targetSocPct, 90, "the target is never lowered");
  assert.equal(deep.planner?.now.neededMeetsDeadline, false);
  assert.equal(deep.ceilingA, 170, "the grid import headroom (171.3 A, rounded down) is the lowest limit at 1000 W of demand");
  // with no import limit (an owner choice) the ceiling is a register limit: 185 A
  const open = run({ socPct: 5, targetSocPct: 90, chargeWindow: { startMin: 30, endMin: 270 }, overrides: { importCeilingW: null } });
  assert.deepEqual([open.status, open.register230A, open.ceilingA, open.bindingLimit], ["AT_RISK", 185, 185, "REG230_AT_LEASE_START"]);
  // the ceiling is a register limit: never above min(register 230 at lease start, register 210), whatever the planner's own 8000 W bound says
  assert.equal(run({ socPct: 5, targetSocPct: 90, chargeWindow: { startMin: 30, endMin: 270 }, reg210A: 150 }).register230A, 150);
  assert.equal(run({ socPct: 5, targetSocPct: 90, chargeWindow: { startMin: 30, endMin: 270 }, reg210A: 152 }).register230A, 150, "152 rounds down to the step");
  // a 100 % target is at risk by the planner's own design (the knee); it runs at the ceiling and says so
  const full = run({ socPct: 20, targetSocPct: 100, chargeWindow: { startMin: 30, endMin: 510 } });
  assert.equal(full.status, "AT_RISK");
  assert.equal(full.register230A, 170);
  assert.equal(full.holdReachesTarget, true, "inside the buffer: the held value still finishes before the hold margin");
  assert.equal(full.codes[0], "AT_RISK_RUN_AT_CEILING");
  // the grid import limit is the third ceiling: 6350 W of demand leaves (11000 - 1.2 x 6350) x 0.93 = 3143 W, which is 59.1 A at 56 V x 0.95: under the floor (60 A), so
  // nothing; 6100 W leaves 3422 W, 64.3 A, so 60 A
  const house = run({ socPct: 20, targetSocPct: 90, household: { demandPeakW: 6100, demandAgeMin: 1 } });
  assert.deepEqual([house.status, house.register230A, house.ceilingA, house.bindingLimit], ["AT_RISK", 60, 60, "GRID_HEADROOM"]);
  // less than the floor of headroom: no recommendation (the planner refuses; nothing runs under the floor)
  assertRefused(run({ socPct: 20, targetSocPct: 90, household: { demandPeakW: 6350, demandAgeMin: 1 } }), "CEILING_BELOW_FLOOR", "headroom below the floor");
  assertRefused(run({ socPct: 20, targetSocPct: 90, household: { demandPeakW: 7000, demandAgeMin: 1 } }), "HEADROOM_BELOW_MIN", "headroom below the planner's lowest setpoint");
  // the import limit is an override: a lower one lowers the ceiling
  const small = run({ socPct: 20, targetSocPct: 90, overrides: { importCeilingW: 9000 } });
  assert.equal(small.bindingLimit, "GRID_HEADROOM");
  assert.equal(small.register230A, small.ceilingA);
  assert.equal(small.ceilingA, 135, "(9000 - 1.2 x 1000) x 0.93 = 7254 W, 136.4 A at 56 V x 0.95, rounded down: 135 A");
});

test("the hold flag: at risk, the held value is reported as reaching the target only when the pessimistic world finishes before the window end minus 10 minutes", () => {
  // a sweep of the reading over a night that is just about feasible: the highest rate finishes later and later in the pessimistic world as the reading falls
  let insideMargin = 0;
  let insideBuffer = 0;
  let ok = 0;
  for (let soc = 0; soc <= 40; soc += 0.02) {
    const p = run({ socPct: soc, targetSocPct: 90, bufferMin: 60, chargeWindow: { startMin: 30, endMin: 270 } });
    const w = p.planner?.windowRealMin;
    const finish = p.planner?.band?.pessimisticHeld.finishMin;
    if (p.status === "OK") {
      ok++;
      assert.equal(p.holdReachesTarget, true, "soc " + soc);
      continue;
    }
    assert.equal(p.status, "AT_RISK", "soc " + soc);
    const expected = typeof finish === "number" && typeof w === "number" && finish <= w - 10 + 1e-9;
    assert.equal(p.holdReachesTarget, expected, "soc " + soc + " finish " + finish + " window " + w);
    if (typeof finish === "number" && typeof w === "number") {
      if (finish > w - 10) insideMargin++;
      else insideBuffer++;
    }
  }
  assert.ok(ok > 100 && insideBuffer > 100 && insideMargin > 100, "OK " + ok + ", at risk inside the buffer " + insideBuffer + ", at risk inside the margin " + insideMargin);
});

test("the planner's refusals and its stop pass through: a clock-change night is refused, and a ceiling below the lowest value with a value in force is a STOP", () => {
  const night = run({ clockDay: { changeAtMin: 120, deltaMin: 60 }, chargeWindow: { startMin: 60, endMin: 360 } });
  assertRefused(night, "CLOCK_CHANGE_NIGHT", "a window across the clock change");
  assert.equal(night.plannerStatus, "CLOCK_CHANGE_NIGHT_REFUSED");
  assert.equal(run({ clockDay: { changeAtMin: 120, deltaMin: 60 }, chargeWindow: { startMin: 400, endMin: 700 } }).status, "OK", "a window clear of it is planned");
  // 150 A in force and the house takes (11000 - 1.2 x 6500) x 0.93 = 2976 W of headroom, which is below the lowest value (about 3100 W): nothing allowed remains, stop
  const stop = mid({ reg230NowA: 150, lastWrittenA: 150, household: { demandPeakW: 6500, demandAgeMin: 1 } });
  assert.deepEqual([stop.status, stop.register230A, stop.change, stop.codes[0], stop.ordinaryChange, stop.holdReachesTarget], ["STOP_RECOMMENDED", null, "STOP", "PLANNER_STOP", false, null]);
  assert.ok(stop.plannerCodes.includes("FORCED_BELOW_CEILING") && stop.plannerCodes.includes("HEADROOM_BELOW_MIN"));
  assert.ok(stop.explanation.startsWith("PLANNER_STOP: "));
  // the same headroom with nothing in force: no recommendation, not a stop
  assertRefused(run({ household: { demandPeakW: 6500, demandAgeMin: 1 } }), "HEADROOM_BELOW_MIN", "nothing in force");
});

test("the planner buffer is at least the hold margin: a buffer of 0 or 5 is raised to 10 and the plan says the deadline it uses", () => {
  for (const b of [0, 5, 10]) {
    const p = run({ bufferMin: b });
    assert.equal(p.status, "OK");
    assert.equal(p.planner?.bufferMin, 10, "buffer " + b);
    assert.equal(p.planner?.deadlineMin, 290);
    assert.equal(p.holdReachesTarget, true);
  }
  assert.equal(run({ bufferMin: 60 }).planner?.bufferMin, 60);
  assert.equal(run({ bufferMin: 120 }).planner?.bufferMin, 120);
  assert.equal(run({ bufferMin: 0, overrides: { holdMarginMin: 0 } }).planner?.bufferMin, 0, "the hold margin is an override");
  assert.equal(run({ bufferMin: 0, overrides: { holdMarginMin: 25 } }).planner?.bufferMin, 25);
  assert.equal(run({ bufferMin: 0, overrides: { holdMarginMin: 12 } }).planner?.bufferMin, 15, "rounded up to the 5 minute grid");
  // the default buffer is 60 and an override changes it
  assert.equal(run().planner?.bufferMin, 60);
  assert.equal(run({ overrides: { bufferMin: 30 } }).planner?.bufferMin, 30);
  assert.equal(run({ bufferMin: 90, overrides: { bufferMin: 30 } }).planner?.bufferMin, 90, "the input's own buffer wins over the override");
  // a later deadline gives a gentler value than an earlier one
  assert.ok((run({ bufferMin: 0 }).register230A as number) <= (run({ bufferMin: 60 }).register230A as number));
});

test("no need: at or above the target nothing is recommended, with or without a lease in force", () => {
  for (const p of [run({ socPct: 60 }), run({ socPct: 99, targetSocPct: 90 }), mid({ socPct: 70 })]) {
    assert.equal(p.status, "NO_NEED");
    assert.equal(p.register230A, null);
    assert.equal(p.change, "NONE");
    assert.equal(p.codes[0], "NO_NEED_AT_TARGET");
    assert.equal(p.holdReachesTarget, null);
    assert.equal(p.ceilingA, 185);
  }
});

test("the floor: a night the floor already covers runs at the floor, never below it", () => {
  const p = run({ socPct: 55, targetSocPct: 60, bufferMin: 60 });
  assert.equal(p.register230A, 60);
  assert.equal(p.codes[0], "OK_AT_FLOOR");
  for (const floor of [60, 75, 90, 120, 150]) {
    const q = run({ socPct: 55, targetSocPct: 60, floorA: floor });
    assert.equal(q.register230A, floor, "floor " + floor);
    assert.equal(q.codes[0], "OK_AT_FLOOR");
  }
  // a night that needs more than the floor is above it, never below it
  assert.ok((run({ socPct: 20 }).register230A as number) > 60);
});

// ---- input is never changed; the same input gives the same answer; junk never throws ---------------------------------------------------------------------------------

test("the default floor is 120 A: nothing below it is recommended, a lease start or ceiling under it is refused, and the headroom must leave room for it", () => {
  // by hand: 0.95 x 120 A x 54.5 V = 6213 W, so the planner's lowest setpoint is 6200 W; the night of the by-hand test, which needs only 80 A, runs at the floor
  const p = runDefault();
  assert.deepEqual([p.status, p.register230A, p.change, p.codes[0], p.neededA, p.planner?.now.minW], ["OK", 120, "START", "OK_AT_FLOOR", 120, 6200]);
  assert.equal(p.holdReachesTarget, true);
  for (const soc of [5, 10, 20, 30, 40, 50, 55, 58]) {
    const q = runDefault({ socPct: soc });
    assert.ok(q.register230A !== null && q.register230A >= 120, "soc " + soc + ": " + q.register230A);
  }
  assert.equal(runDefault({ socPct: 5, targetSocPct: 90, chargeWindow: { startMin: 30, endMin: 270 } }).register230A, 170, "at risk it still runs at the ceiling");
  assert.equal(runDefault({ socPct: 5, targetSocPct: 90, chargeWindow: { startMin: 30, endMin: 270 }, overrides: { importCeilingW: null } }).register230A, 185);
  // a lease start or register 210 under the floor: refused, nothing is recommended
  assertRefused(runDefault({ reg230OriginalA: 115 }), "REG230_ORIGINAL_BELOW_FLOOR", "original 115 A");
  assert.equal(runDefault({ reg230OriginalA: 120 }).register230A, 120);
  assertRefused(runDefault({ reg210A: 119 }), "CEILING_BELOW_FLOOR", "register 210 at 119 A");
  assert.equal(runDefault({ reg210A: 124 }).register230A, 120);
  // the headroom must leave room for 120 A at the import sizing voltage (56 V x 0.95 = 53.2 W per amp, 6384 W): demand 3400 W leaves (11000 - 4080) x 0.93 = 6436 W,
  // 121 A, so 120 A; demand 3500 W leaves 6324 W, 118.9 A, so 115 A: under the floor
  const tight = runDefault({ household: { demandPeakW: 3400, demandAgeMin: 1 } });
  assert.deepEqual([tight.status, tight.register230A, tight.ceilingA, tight.bindingLimit], ["OK", 120, 120, "GRID_HEADROOM"]);
  assertRefused(runDefault({ household: { demandPeakW: 3500, demandAgeMin: 1 } }), "CEILING_BELOW_FLOOR", "headroom 118.9 A");
  assertRefused(runDefault({ household: { demandPeakW: 3500, demandAgeMin: 1 }, batteryVoltageV: 52 }), "CEILING_BELOW_FLOOR", "a low reading does not buy headroom: sized at 56 V");
  assertRefused(runDefault({ household: { demandPeakW: 4000, demandAgeMin: 1 } }), "HEADROOM_BELOW_MIN", "headroom under the lowest setpoint");
  // configured down to the lowest allowed floor the same night is the 80 A of the by-hand test
  assert.equal(run().register230A, 80);
});

test("a value the highest allowed step cannot deliver is AT_RISK, never OK: the planner's 6300 W or 6400 W needs more than the 120 A the ceiling allows", () => {
  // the default floor and 3400 W of demand: the headroom is 6436 W, 6400 W on the planner's grid, 121 A, so the highest allowed value is 120 A (6213 W). A night whose
  // lowest feasible setpoint is 6300 W or 6400 W is OK for the planner, but the value that can be written delivers 6213 W of it: that cannot be shown to reach the target.
  let cannot = 0;
  let fine = 0;
  for (let soc = 40; soc <= 45; soc += 0.01) {
    const p = runDefault({ socPct: soc, targetSocPct: 90, chargeWindow: { startMin: 30, endMin: 270 }, household: { demandPeakW: 3400, demandAgeMin: 1 } });
    if (p.plannerStatus !== "OK") continue;
    if ((p.planner?.now.setpointW as number) > 6213) {
      cannot++;
      assert.deepEqual([p.status, p.register230A, p.holdReachesTarget, p.codes[0], p.ceilingA], ["AT_RISK", 120, false, "AT_RISK_HOLD_MISSES", 120], "soc " + soc);
    } else {
      fine++;
      assert.deepEqual([p.status, p.register230A, p.holdReachesTarget], ["OK", 120, true], "soc " + soc);
    }
  }
  assert.ok(cannot > 10 && fine > 10, "cannot " + cannot + ", fine " + fine);
});

test("regression B1: the grid import limit is honoured when the planner's 8000 W bound binds first (the modelled import never exceeds the limit)", () => {
  // the planner's own bound (8000 W) binds before its household cap while the demand is under about 1.7 kW; the import must still be limited. At the default efficiency a
  // register of 185 A would model 157 A x 56 V / 0.93 = 9455 W plus 1.2 x the demand: over 11000 W from 1290 W of demand upward
  const modelledImport = (a: number, volts: number, peak: number, eff = EFF): number => (Math.min(GAIN * a, PLATEAU) * Math.max(volts, 56)) / eff + 1.2 * peak;
  const deep = { socPct: 5, targetSocPct: 90, chargeWindow: { startMin: 30, endMin: 270 } };
  for (const [peak, expected, firmware] of [[1300, 165, true], [1500, 160, true], [2000, 150, false], [2500, 135, false]] as const) {
    const p = run({ ...deep, household: { demandPeakW: peak, demandAgeMin: 1 } });
    assert.equal(p.status, "AT_RISK", "demand " + peak);
    if (firmware) assert.equal(p.planner?.now.ceilingName, "firmware_setpoint_bound", "the planner's own bound binds first, which is the case that used to slip through");
    assert.equal(p.register230A, expected, "demand " + peak);
    assert.equal(p.ceilingA, expected, "demand " + peak);
    assert.equal(p.bindingLimit, "GRID_HEADROOM", "demand " + peak);
    assert.ok(modelledImport(p.register230A as number, 54.5, peak) <= 11000, "demand " + peak + ": modelled import " + modelledImport(p.register230A as number, 54.5, peak));
    // one step more would cross it (the limit is the binding one, not a coarse bound)
    if (GAIN * ((p.register230A as number) + 5) < PLATEAU) assert.ok(modelledImport((p.register230A as number) + 5, 54.5, peak) > 11000, "demand " + peak + ": one more step would cross the limit");
  }
  // the register ceiling would have crossed the limit: 185 A models 11015 W at 1300 W of demand
  assert.ok(modelledImport(185, 54.5, 1300) > 11000);
  // at low demand the register is the lowest limit, and the import is inside the limit anyway
  const open = run({ ...deep, household: { demandPeakW: 0, demandAgeMin: 1 } });
  assert.deepEqual([open.register230A, open.ceilingA, open.bindingLimit], [185, 185, "REG230_AT_LEASE_START"], "11000 x 0.93 = 10230 W, 192 A: the register binds");
  // a low reading does not buy headroom: 48 V with 3000 W of demand would allow 150 A at the 48 V reading (12181 W modelled at 56 V); the headroom is sized at 56 V
  const low = run({ ...deep, batteryVoltageV: 48, household: { demandPeakW: 3000, demandAgeMin: 1 } });
  assert.equal(low.register230A, 125);
  assert.ok(modelledImport(low.register230A as number, 48, 3000) <= 11000);
  assert.ok(modelledImport(150, 48, 3000) > 11000, "the reading-sized value would have crossed the limit");
});

test("regression M1: a planner KEEP is not a hold; the value goes to the ceiling unless the planner, the dwell or the budget hold it", () => {
  // 155 A in force, the plan at risk, 185 A allowed (200 W of demand): the planner keeps 155 A at its own 8000 W bound with no HELD code, but 185 A is allowed
  const m1 = { reg230NowA: 155, lastWrittenA: 155, socPct: 10, targetSocPct: 95, elapsedMin: 60, household: { demandPeakW: 200, demandAgeMin: 1 } };
  const go = run({ ...m1, inForce: { lastChangeAtMin: 0, changesUsed: 0 } });
  assert.deepEqual([go.status, go.register230A, go.change, go.ordinaryChange, go.codes, go.ceilingA], ["AT_RISK", 185, "INCREASE", true, ["AT_RISK_RUN_AT_CEILING"], 185]);
  assert.ok(!go.plannerCodes.some((c) => c.startsWith("HELD_")), "the planner held nothing: " + go.plannerCodes.join(","));
  // the dwell (10 minutes) and the budget (8) hold it, by the adapter's own check: the value in force stays, at risk, and says so
  for (const rec of [{ lastChangeAtMin: 55, changesUsed: 0 }, { lastChangeAtMin: 51, changesUsed: 0 }, { lastChangeAtMin: 0, changesUsed: 8 }, { lastChangeAtMin: 0, changesUsed: 11 }]) {
    const p = run({ ...m1, inForce: rec });
    assert.deepEqual([p.status, p.register230A, p.change, p.ordinaryChange, p.codes[0], p.holdReachesTarget], ["AT_RISK", 155, "KEEP", false, "AT_RISK_CHANGE_HELD", false], JSON.stringify(rec));
  }
  assert.equal(run({ ...m1, inForce: { lastChangeAtMin: 50, changesUsed: 0 } }).register230A, 185, "exactly at the dwell it may raise");
  assert.equal(run({ ...m1, inForce: { lastChangeAtMin: 0, changesUsed: 7 } }).register230A, 185, "one under the budget it may raise");
  assert.equal(run({ ...m1, inForce: { lastChangeAtMin: null, changesUsed: 0 } }).register230A, 185, "no last change: no dwell");
  assert.equal(run({ ...m1, inForce: { lastChangeAtMin: 55, changesUsed: 0 }, overrides: { dwellMin: 5 } }).register230A, 185, "the dwell is an override");
  assert.equal(run({ ...m1, inForce: { lastChangeAtMin: 0, changesUsed: 3 }, overrides: { maxOrdinaryChanges: 3 } }).register230A, 155, "the budget is an override");
  // the planner's own holds still keep the value in force (dwell, budget, past the knee)
  assert.ok(mid({ inForce: { lastChangeAtMin: 115, changesUsed: 0 } }).plannerCodes.includes("HELD_DWELL"));
  // at the ceiling already: a KEEP, not a held change
  const top = run({ ...m1, reg230NowA: 185, lastWrittenA: 185, inForce: { lastChangeAtMin: 0, changesUsed: 8 } });
  assert.deepEqual([top.status, top.register230A, top.change, top.codes[0]], ["AT_RISK", 185, "KEEP", "AT_RISK_RUN_AT_CEILING"]);
});

test("regression M2: a value in force needs a valid inForce record; a missing or garbage one would reset the dwell and the budget", () => {
  assertRefused(mid({ inForce: null }), "INPUT_INVALID", "inForce null");
  assertRefused(mid({ inForce: undefined }), "INPUT_INVALID", "inForce missing");
  assert.equal(mid({ inForce: null }).planner, null, "the planner is not asked");
  const junk: unknown[] = [5, "x", {}, [], { lastChangeAtMin: 0 }, { changesUsed: 0 }, { lastChangeAtMin: "0", changesUsed: 0 }, { lastChangeAtMin: NaN, changesUsed: 0 }, { lastChangeAtMin: Infinity, changesUsed: 0 },
    { lastChangeAtMin: 0, changesUsed: -1 }, { lastChangeAtMin: 0, changesUsed: 1.5 }, { lastChangeAtMin: 0, changesUsed: NaN }, { lastChangeAtMin: 0, changesUsed: "1" }, { lastChangeAtMin: 0, changesUsed: 12 }, { lastChangeAtMin: 0, changesUsed: null }];
  // refused by the adapter itself, before the planner is asked (the planner would refuse most of them too, but with its own code)
  for (const rec of junk) {
    const p = mid({ inForce: rec as never });
    assertRefused(p, "INPUT_INVALID", JSON.stringify(rec));
    assert.deepEqual([p.codes[0], p.planner], ["INPUT_INVALID", null], JSON.stringify(rec));
  }
  for (const rec of [{ lastChangeAtMin: 0, changesUsed: 0 }, { lastChangeAtMin: null, changesUsed: 0 }, { lastChangeAtMin: -60, changesUsed: 11 }, { lastChangeAtMin: 120, changesUsed: 8 }]) {
    assert.notEqual(mid({ inForce: rec }).status, "NO_RECOMMENDATION", JSON.stringify(rec));
  }
  assert.equal(mid({ inForce: { lastChangeAtMin: 0, changesUsed: 10 }, overrides: { maxOrdinaryChanges: 7 } }).status, "AT_RISK", "10 = 7 + 3 is still valid");
  assertRefused(mid({ inForce: { lastChangeAtMin: 0, changesUsed: 11 }, overrides: { maxOrdinaryChanges: 7 } }), "INPUT_INVALID", "7 + 3 + 1");
  // before the first write nothing is in force: no record is needed, and one that is given is not used
  assert.equal(run({ inForce: null }).change, "START");
  assert.equal(run({ inForce: undefined }).change, "START");
  assert.equal(run({ inForce: { lastChangeAtMin: 0, changesUsed: 99 } }).change, "START");
  // the probe: 80 A in force with no record gave OK and an INCREASE to 155 A; now nothing is recommended
  assertRefused(mid({ inForce: null, socPct: 20 }), "INPUT_INVALID", "the probe");
});

test("regression Q3: a value in force above a ceiling that is below the floor is a STOP; with nothing in force there is no recommendation", () => {
  const inForce = { lastChangeAtMin: 0, changesUsed: 0 };
  // register 210 read at 100 A, the default floor 120 A, 150 A in force
  const stop = runDefault({ reg230NowA: 150, lastWrittenA: 150, reg210A: 100, elapsedMin: 60, inForce });
  assert.deepEqual([stop.status, stop.register230A, stop.change, stop.codes[0], stop.ordinaryChange, stop.forced, stop.ceilingA, stop.bindingLimit, stop.holdReachesTarget],
    ["STOP_RECOMMENDED", null, "STOP", "CEILING_BELOW_FLOOR", false, false, 100, "REG210_BATTERY_MAX_CHARGE", null]);
  assert.ok(stop.explanation.startsWith("CEILING_BELOW_FLOOR: ") && stop.explanation.includes("stop"));
  assertRefused(runDefault({ reg210A: 100 }), "CEILING_BELOW_FLOOR", "nothing in force");
  assert.equal(runDefault({ reg210A: 100 }).status, "NO_RECOMMENDATION");
  // the grid headroom below the floor: found after the planner has run
  const head = runDefault({ reg230NowA: 150, lastWrittenA: 150, household: { demandPeakW: 3500, demandAgeMin: 1 }, elapsedMin: 60, inForce });
  assert.deepEqual([head.status, head.register230A, head.change, head.ceilingA, head.bindingLimit], ["STOP_RECOMMENDED", null, "STOP", 115, "GRID_HEADROOM"]);
  assert.equal(runDefault({ household: { demandPeakW: 3500, demandAgeMin: 1 } }).status, "NO_RECOMMENDATION");
  // a value in force that is NOT above the ceiling (120 A, ceiling 100 A is below the floor, so any value in force is above it): the floor itself
  assert.equal(runDefault({ reg230NowA: 120, lastWrittenA: 120, reg210A: 100, elapsedMin: 60, inForce }).status, "STOP_RECOMMENDED");
  // a foreign value is refused before the ceiling is looked at
  assertRefused(runDefault({ reg230NowA: 150, lastWrittenA: 140, reg210A: 100, elapsedMin: 60, inForce }), "FOREIGN_CHANGE", "foreign first");
});

test("the forced flag: true only for a forced decrease to the ceiling, which never draws on the budget; a slewed step is an ordinary change", () => {
  const inForce = { lastChangeAtMin: 118, changesUsed: 8 };
  const low = { household: { demandPeakW: 200, demandAgeMin: 1 } };
  // 185 A in force, register 210 falls to 100 A: straight to the ceiling (never slewed: the ceiling outranks the 40 A step), forced, free of the budget and the dwell
  const f = mid({ ...low, reg230NowA: 185, lastWrittenA: 185, reg210A: 100, socPct: 22, targetSocPct: 90, inForce });
  assert.deepEqual([f.register230A, f.change, f.forced, f.ordinaryChange, f.codes.includes("FORCED_TO_CEILING"), f.codes.includes("SLEWED")], [100, "DECREASE", true, false, true, false]);
  // the same fall with a ceiling only 30 A under the value in force: forced as well
  const g = mid({ ...low, reg230NowA: 130, lastWrittenA: 130, reg210A: 100, socPct: 22, targetSocPct: 90, inForce });
  assert.deepEqual([g.register230A, g.forced, g.ordinaryChange], [100, true, false]);
  // an ordinary slewed decrease is not forced
  const down = mid({ reg230NowA: 150, lastWrittenA: 150, socPct: 45, elapsedMin: 120 });
  assert.deepEqual([down.forced, down.ordinaryChange, down.codes.includes("FORCED_TO_CEILING")], [false, true, false]);
  for (const p of [run(), mid({ socPct: 30, elapsedMin: 60 }), run({ socPct: 60 })]) assert.equal(p.forced, false);
});

test("the entry point never throws: a throwing getter or a Proxy gives NO_RECOMMENDATION with INPUT_INVALID", () => {
  const thrower = { ...base } as GentleAmpsInput;
  Object.defineProperty(thrower, "socPct", { get() { throw new Error("no"); }, enumerable: true });
  const a = planGentleNightAmps(thrower);
  assertRefused(a, "INPUT_INVALID", "throwing getter");
  const proxy = new Proxy({}, { get() { throw new Error("no"); }, has() { throw new Error("no"); } });
  assertRefused(planGentleNightAmps(proxy as never), "INPUT_INVALID", "proxy");
  const nested = { ...base, household: new Proxy({}, { get() { throw new Error("no"); } }) } as GentleAmpsInput;
  assertRefused(planGentleNightAmps(nested), "INPUT_INVALID", "throwing household");
  assert.equal(a.actuationSupported, false);
});

test("the charger efficiency (default 0.93) sizes the grid import: the ceilings by demand, a lower configured efficiency gives a lower ceiling, and the planner agrees with it", () => {
  const deep = { socPct: 5, targetSocPct: 90, chargeWindow: { startMin: 30, endMin: 270 } };
  const at = (demand: number, eff?: number): GentleAmpsPlan =>
    run({ ...deep, household: { demandPeakW: demand, demandAgeMin: 1 }, ...(eff === undefined ? {} : { overrides: { chargerEfficiency: eff } }) });
  // by hand, at 56 V x 0.95 = 53.2 W per register amp: (11000 - 1.2 x demand) x 0.93 W over 53.2
  //    0 W: 10230 W, 192.3 A: the register limit (185 A) is lower;  1000 W: 9114 W, 171.3 A, 170;  1890 W: 8121 W, 152.6 A, 150;  2900 W: 6994 W, 131.5 A, 130
  assert.deepEqual([0, 1000, 1890, 2900].map((d) => at(d).ceilingA), [185, 170, 150, 130]);
  assert.deepEqual([0, 1000, 1890, 2900].map((d) => at(d).register230A), [185, 170, 150, 130], "at risk, the plan runs at the ceiling");
  assert.deepEqual([0, 1000, 1890, 2900].map((d) => at(d).bindingLimit), ["REG230_AT_LEASE_START", "GRID_HEADROOM", "GRID_HEADROOM", "GRID_HEADROOM"]);
  // the house at 1.89 kW: at least 150 A at the default efficiency (close to the 157 A plateau); the fixed 0.85 of the planner gave 135 A
  assert.ok((at(1890).ceilingA as number) >= 150);
  assert.equal(at(1890, 0.85).ceilingA, 135);
  assert.ok((at(1890, 0.85).ceilingA as number) < (at(1890).ceilingA as number), "a lower configured efficiency gives a lower ceiling");
  let previous = 0;
  for (const e of [0.8, 0.85, 0.9, 0.93, 0.96, 0.99]) {
    const c = at(1890, e).ceilingA as number;
    assert.ok(c >= previous, "efficiency " + e + ": " + c + " after " + previous);
    previous = c;
  }
  assert.deepEqual([0.8, 0.9, 0.99].map((e) => at(1890, e).ceilingA), [130, 145, 160]);
  // the efficiency is an owner-visible parameter between 0.80 and 0.99; anything else is refused
  for (const x of [0.79, 0.7999, 1, 1.01, 0, -0.9, NaN, Infinity, "0.9", null]) assertRefused(run({ overrides: { chargerEfficiency: x as never } }), "PARAMS_INVALID", "efficiency " + x);
  assert.equal(at(1890, 0.8).status, "AT_RISK");
  assert.equal(at(1890, 0.99).status, "AT_RISK");
  // the planner is handed the same efficiency for its own household cap, so it agrees with the headroom: its ceiling is the same watts, rounded down to 100 W
  assert.deepEqual([at(2000).planner?.now.ceilingW, at(2000).planner?.now.ceilingName], [7900, "grid_headroom"], "(11000 - 2400) x 0.93 = 7998 W");
  assert.equal(at(2000, 0.85).planner?.now.ceilingW, 7300, "(11000 - 2400) x 0.85 = 7310 W");
  // and it does not refuse a night the headroom allows: 3200 W of demand leaves (11000 - 3840) x 0.93 = 6659 W, 125 A, enough for the default floor of 120 A; at 0.85 it would not
  const roomy = runDefault({ household: { demandPeakW: 3200, demandAgeMin: 1 } });
  assert.deepEqual([roomy.status, roomy.register230A, roomy.ceilingA], ["OK", 120, 125]);
  assertRefused(runDefault({ household: { demandPeakW: 3200, demandAgeMin: 1 }, overrides: { chargerEfficiency: 0.85 } }), "HEADROOM_BELOW_MIN", "(11000 - 3840) x 0.85 = 6086 W is under the lowest value");
  // the import limit is configurable: raised toward a larger supply it raises the ceiling; null = no cap
  const wide = run({ ...deep, household: { demandPeakW: 1890, demandAgeMin: 1 }, overrides: { importCeilingW: 14000 } });
  assert.deepEqual([wide.ceilingA, wide.bindingLimit], [185, "REG230_AT_LEASE_START"], "(14000 - 2268) x 0.93 = 10911 W, 205 A: the register binds");
  assert.equal(run({ ...deep, household: undefined, overrides: { importCeilingW: null } }).ceilingA, 185);
});

test("no memory and no side effects: the input is never changed, the same input gives the same plan, junk never throws", () => {
  const input: GentleAmpsInput = { ...base, reg230NowA: 100, lastWrittenA: 100, inForce: { lastChangeAtMin: 0, changesUsed: 1 }, overrides: { dwellMin: 12 }, floorA: 60 };
  const before = JSON.stringify(input);
  const a = planGentleNightAmps(input);
  const b = planGentleNightAmps(input);
  assert.equal(JSON.stringify(input), before);
  assert.deepEqual(a, b);
  const frozen = JSON.parse(before) as GentleAmpsInput;
  for (const o of [frozen, frozen.household as object, frozen.chargeWindow, frozen.inForce as object, frozen.overrides as object, frozen.clockDay]) Object.freeze(o);
  assert.deepEqual(planGentleNightAmps(frozen), a, "a deeply frozen input gives the same plan (nothing is written to it)");
  const r = rng(5);
  const junk = [null, undefined, NaN, Infinity, -1, 0, "x", [], {}, { a: 1 }, true, () => 1, 1e9];
  let refused = 0;
  for (let i = 0; i < 600; i++) {
    const o: Record<string, unknown> = { ...input };
    for (const k of Object.keys(o)) if (r() < 0.2) o[k] = junk[Math.floor(r() * junk.length)];
    const p = planGentleNightAmps(o as unknown as GentleAmpsInput);
    assert.equal(p.actuationSupported, false);
    assert.ok(p.codes.every((c) => (GENTLE_AMPS_CODES as readonly string[]).includes(c)), p.codes.join(","));
    if (p.status === "NO_RECOMMENDATION") refused++;
    if (p.register230A !== null) assert.ok(Number.isInteger(p.register230A / 5) && p.register230A >= 60 && p.register230A <= 185, "value " + p.register230A);
  }
  assert.ok(refused >= 300, "most junk is refused: " + refused);
});

// ---- the property sweeps ---------------------------------------------------------------------------------------------------------------------------------------------

interface Drawn {
  input: GentleAmpsInput;
  floorA: number;
  limit: number;
  good: boolean;
  foreign: boolean;
  volts: number;
  gain: number;
  plateau: number;
  demand: number;
  /** The charger efficiency of the import model for this state (the default, or a configured one). */
  eff: number;
}

/** One random state of the night. `good` = every input is fresh and the three ceilings leave room for the floor, so a recommendation must exist (the headroom is worked out here by hand). */
function draw(r: () => number): Drawn {
  const u = (a: number, b: number): number => a + (b - a) * r();
  const int = (a: number, b: number): number => Math.floor(u(a, b + 1));
  const pick = <T,>(xs: readonly T[]): T => xs[Math.floor(r() * xs.length) % xs.length] as T;
  // the floor: the default (120 A) in 40 % of the states, else a configured one
  const floorChoice = r() < 0.4 ? undefined : pick([60, 60, 75, 90, 120, 150, 185] as const);
  const floorA = floorChoice === undefined ? 120 : floorChoice;
  const volts = u(48, 57);
  const orig = Math.min(185, Math.max(floorA, pick([185, 185, 170, 160, 150, 120, 100, 80] as const) - (r() < 0.3 ? int(0, 4) : 0)));
  const reg210 = r() < 0.05 ? int(20, floorA) : int(floorA, 210);
  const windowMin = 5 * int(36, 120);
  const startMin = int(0, 1439);
  const elapsed = r() < 0.15 ? -int(1, 60) : int(0, windowMin - 20);
  const demand = u(0, 3500);
  const inForceOn = r() < 0.55 && elapsed >= 0;
  const regNow = inForceOn ? Math.min(185, floorA + 5 * int(0, Math.floor((185 - floorA) / 5))) : null;
  const foreign = inForceOn && r() < 0.1;
  const input: GentleAmpsInput = {
    targetSocPct: pick([50, 60, 70, 80, 85, 90, 90, 95, 100] as const), bufferMin: 5 * int(0, 24), chargeWindow: { startMin, endMin: (startMin + windowMin) % 1440 }, clockDay: ORD, elapsedMin: elapsed,
    socPct: int(5, 99), socAgeMin: u(0, 14.9), capacityKwh: u(20, 40), drainBoundW: u(300, 3000),
    household: { demandPeakW: demand, demandAgeMin: u(0, 14.9) },
    reg230OriginalA: orig, reg210A: reg210, reg210AgeMin: u(0, 14.9), batteryVoltageV: volts, batteryVoltageAgeMin: u(0, 14.9),
    reg230NowA: regNow, lastWrittenA: regNow === null ? null : foreign ? regNow + 5 : regNow,
    inForce: inForceOn ? { lastChangeAtMin: r() < 0.3 ? null : elapsed - int(0, 90), changesUsed: int(0, 9) } : null,
    gain: u(0.88, 1.0), plateauA: u(130, 170), floorA: floorChoice,
  };
  // the charger efficiency: the default (0.93) in half of the states, else a configured one from 0.80 to 0.99
  const eff = r() < 0.5 ? EFF : 0.8 + 0.19 * r();
  if (eff !== EFF) input.overrides = { chargerEfficiency: eff };
  // the headroom by hand: (11000 - 1.2 x demand) x efficiency W, as register amps at gain x max(reading, 56 V), rounded down to 5 A
  const gain = input.gain as number;
  const headW = (11000 - 1.2 * demand) * eff;
  const headA = 5 * Math.floor(headW / (Math.max(volts, 56) * gain) / 5 + 1e-9);
  const floorW = 100 * Math.floor((Math.min(gain * floorA, input.plateauA as number) * volts) / 100 + 1e-9);
  const regCeil = 5 * Math.floor(Math.min(orig, reg210) / 5 + 1e-9);
  const good = !foreign && reg210 >= floorA && regCeil >= floorA && headA >= floorA && headW >= floorW && floorW <= 8000;
  return { input, floorA, limit: Math.min(orig, reg210), good, foreign, volts, gain, plateau: input.plateauA as number, demand, eff };
}

test("sweep over 4000 random nights: a multiple of 5, never above min(register 230 at lease start, register 210), never above the import limit, never below the floor, never null when the inputs are good, change rules kept", () => {
  const r = rng(2026);
  const tally: Record<string, number> = {};
  let values = 0;
  let slewed = 0;
  let forced = 0;
  let held = 0;
  let headroomBinds = 0;
  for (let i = 0; i < 4000; i++) {
    const d = draw(r);
    const p = planGentleNightAmps(d.input);
    const what = "state " + i + " " + p.status + " " + p.codes.join(",") + "/" + p.plannerCodes.join(",");
    tally[p.status] = (tally[p.status] ?? 0) + 1;
    assert.equal(p.actuationSupported, false);
    assert.ok(p.explanation.startsWith(((p.status === "NO_RECOMMENDATION" && p.plannerCodes[0] !== undefined && p.codes[0] === "PLANNER_REFUSED") ? p.plannerCodes[0] : p.codes[0]) + ": "), what + " " + p.explanation);
    // a value that is not what was last written is foreign, wherever the other limits stand
    if (d.foreign) {
      assert.equal(p.status, "NO_RECOMMENDATION", what);
      assert.equal(p.codes[0], "FOREIGN_CHANGE", what);
    }
    if (p.register230A === null) {
      assert.ok(["NO_RECOMMENDATION", "NO_NEED", "STOP_RECOMMENDED"].includes(p.status), what);
      assert.equal(p.change, p.status === "STOP_RECOMMENDED" ? "STOP" : "NONE", what);
      assert.equal(p.ordinaryChange, false, what);
      assert.equal(p.forced, false, what);
      if (d.good) assert.notEqual(p.status, "NO_RECOMMENDATION", "good inputs always give a recommendation (" + what + ")");
      if (d.good) assert.notEqual(p.status, "STOP_RECOMMENDED", what);
      continue;
    }
    values++;
    const a = p.register230A;
    assert.ok(p.status === "OK" || p.status === "AT_RISK", what);
    assert.ok(Number.isInteger(a / 5), "a multiple of 5: " + a + " " + what);
    assert.ok(a <= d.limit, "never above min(register 230 at lease start, register 210) = " + d.limit + ": " + a + " " + what);
    assert.ok(a >= d.floorA, "never below the floor " + d.floorA + ": " + a + " " + what);
    assert.ok(typeof p.ceilingA === "number" && a <= p.ceilingA && p.ceilingA <= d.limit && Number.isInteger(p.ceilingA / 5), "the ceiling: " + p.ceilingA + " " + what);
    assert.ok(p.bindingLimit !== null, what);
    if (p.bindingLimit === "GRID_HEADROOM") headroomBinds++;
    // the grid import limit: the modelled import (the planner's own formula under the SAME charger efficiency, at the higher of the reading and 56 V) of every recommended value is at most the limit
    const modelled = (Math.min(d.gain * a, d.plateau) * Math.max(d.volts, IMPORT_SIZING_VOLTAGE_V)) / d.eff + 1.2 * d.demand;
    assert.ok(modelled <= 11000 + 1e-6, "modelled import " + modelled + " against 11000 W " + what);
    // the hold property: whenever the plan is not AT_RISK the value, held for the rest of the window, finishes before the window end minus 10 minutes
    const w = p.planner?.windowRealMin as number;
    const heldFinish = p.planner?.band?.pessimisticHeld.finishMin;
    if (p.status === "OK") {
      assert.equal(p.holdReachesTarget, true, what);
      assert.ok(typeof heldFinish === "number" && heldFinish <= w - 10 + 1e-9, "held finish " + heldFinish + " against " + (w - 10) + " " + what);
    }
    if (p.holdReachesTarget === false) assert.equal(p.status, "AT_RISK", what);
    const rec = d.input.inForce;
    const inForce = d.input.reg230NowA;
    // the dwell and the budget as the adapter must see them (an independent reading of the record)
    const cannotChange = rec !== null && rec !== undefined && (rec.changesUsed >= 8 || (rec.lastChangeAtMin !== null && d.input.elapsedMin - rec.lastChangeAtMin < 10 - 1e-9));
    const plannerHeld = p.plannerCodes.some((c) => c === "HELD_DWELL" || c === "HELD_BUDGET" || c === "HELD_PAST_KNEE");
    // at risk the value is the ceiling, or the step toward it (SLEWED), or the value in force while the change is really held: by the planner (a HELD code), the dwell or the budget
    if (p.status === "AT_RISK" && a !== p.ceilingA) {
      assert.ok(p.codes.includes("SLEWED") || (p.change === "KEEP" && (plannerHeld || cannotChange)), "at risk, off the ceiling, and not slewed or held: " + what);
      if (p.change === "KEEP" && !p.codes.includes("SLEWED")) held++;
    }
    // the change rules: an ordinary change needs the dwell and the budget; a change is at most 40 A from the value in force unless it is the forced decrease to the ceiling
    if (p.ordinaryChange) {
      assert.ok(rec !== null && rec !== undefined && rec.changesUsed < 8, "at most 8 ordinary changes " + what);
      assert.ok((rec as { lastChangeAtMin: number | null }).lastChangeAtMin === null || d.input.elapsedMin - ((rec as { lastChangeAtMin: number }).lastChangeAtMin) >= 10 - 1e-9, "dwell " + what);
    }
    if (inForce !== null) assert.ok(p.forced || Math.abs(a - inForce) <= 40 + 1e-9, "slew: " + inForce + " to " + a + " " + what);
    assert.equal(p.codes.includes("SLEWED"), p.codes.includes("SLEWED") && p.change !== "START" && p.change !== "KEEP", what);
    if (p.codes.includes("SLEWED")) slewed++;
    // the forced flag: a decrease to the ceiling from above it, never an ordinary change
    assert.equal(p.forced, p.codes.includes("FORCED_TO_CEILING"), what);
    if (p.forced) {
      forced++;
      assert.ok(p.change === "DECREASE" && !p.ordinaryChange && a === p.ceilingA && inForce !== null && inForce > a, what);
    }
    // the change label follows the value in force
    if (inForce === null) assert.equal(p.change, "START", what);
    else assert.equal(p.change, a > inForce ? "INCREASE" : a < inForce ? "DECREASE" : "KEEP", what);
    assert.equal(p.ordinaryChange && p.change !== "INCREASE" && p.change !== "DECREASE", false, what);
  }
  assert.ok(values >= 1500, "recommended values: " + values);
  assert.ok((tally.OK ?? 0) >= 500 && (tally.AT_RISK ?? 0) >= 100 && (tally.NO_NEED ?? 0) >= 20 && (tally.NO_RECOMMENDATION ?? 0) >= 100, JSON.stringify(tally));
  assert.ok(slewed >= 20 && forced >= 20 && held >= 10 && headroomBinds >= 200, "slewed " + slewed + ", forced " + forced + ", held " + held + ", headroom binds " + headroomBinds);
});

test("sweep: a higher SOC never raises the recommended value, a later deadline never raises it, a lower voltage never lowers it (a first call, 300 bases)", () => {
  const r = rng(77);
  let compared = 0;
  for (let i = 0; i < 300; i++) {
    const d = draw(r);
    const floor = ([60, 60, 75, 90] as const)[Math.floor(r() * 4)] as number;
    const common: GentleAmpsInput = { ...d.input, floorA: floor, elapsedMin: 0, inForce: null, reg230NowA: null, lastWrittenA: null, drainBoundW: undefined, reg210A: Math.max(d.input.reg210A as number, floor + 20), reg230OriginalA: Math.max(d.input.reg230OriginalA as number, floor + 20) };
    const at = (over: Partial<GentleAmpsInput>): number | null => {
      const p = planGentleNightAmps({ ...common, ...over });
      return p.register230A;
    };
    let last: number | null = null;
    for (let soc = 10; soc <= 70; soc += 10) {
      const v = at({ socPct: soc });
      if (v === null) continue;
      if (last !== null) assert.ok(v <= last, "state " + i + ": soc " + soc + " gave " + v + " after " + last);
      last = v;
      compared++;
    }
    const early = at({ bufferMin: 60 });
    const late = at({ bufferMin: 0 });
    if (early !== null && late !== null) assert.ok(late <= early, "state " + i + ": buffer 0 gave " + late + ", buffer 60 gave " + early);
    const low = at({ batteryVoltageV: 49 });
    const high = at({ batteryVoltageV: 56 });
    if (low !== null && high !== null) assert.ok(low >= high, "state " + i + ": 49 V gave " + low + ", 56 V gave " + high);
  }
  assert.ok(compared >= 200, "compared " + compared);
});

// ---- the hold property against the independent truth battery -----------------------------------------------------------------------------------------------------------

/** The truth's commanded battery power for a register value: min(gain x register, plateau) x voltage (the truth plant, written here independently). */
const truthW = (reg: number, gain: number, plateau: number, volts: number): number => Math.min(gain * reg, plateau) * volts;

test("hold against the truth battery (300 nights inside the declared envelope): whenever the first call is OK, the value held to the window end reaches the target by the window end minus 10 minutes", () => {
  const r = rng(404);
  let ok = 0;
  let atRisk = 0;
  let worst = Infinity;
  let firmwareBound = 0;
  for (let i = 0; i < 300; i++) {
    const u = (a: number, b: number): number => a + (b - a) * r();
    const pick = <T,>(xs: readonly T[]): T => xs[Math.floor(r() * xs.length) % xs.length] as T;
    const helperKwh = Math.round(u(20, 40) * 10) / 10;
    const sensorErr = u(-0.03, 0.03);
    const startClean = pick([5, 10, 20, 30, 40, 50, 60, 70, 80] as const);
    const target = pick([50, 60, 70, 80, 85, 90, 90, 95, 100] as const);
    const windowMin = 5 * Math.round(u(150, 480) / 5);
    const bufferMin = pick([0, 5, 15, 30, 60, 60, 90, 120] as const);
    const volts = u(51, 56);
    const gainT = GAIN * u(0.95, 1.05);
    const plateauT = PLATEAU * u(0.97, 1.03);
    const p: TruthParams = {
      seed: i + 1, family: "IN_ENVELOPE", helperKwh, capKwh: helperKwh * u(0.94, 1.06), unit: "DC", effAc: 0.95, dcOver: 1, sensorErr, kneeTrue: u(91, 99), tailFrac: u(0.125, 0.35), dropMin: u(1, 5),
      trickleDecayPerHour: 0, noiseAmp: u(0.1, 0.45), startTrueSoc: 100 - (100 - startClean) / (1 + sensorErr), windowMin, bufferMin, targetPct: target, ownerLimitW: 8000, profile: "UNCONSTRAINED",
    };
    const truth = createTruth(p);
    const origA = pick([185, 185, 185, 150, 130] as const);
    const floorA = pick([60, 120] as const);
    const demand = pick([300, 300, 900, 1500, 2500] as const);
    const plan = planGentleNightAmps({
      targetSocPct: target, bufferMin, chargeWindow: { startMin: 30, endMin: (30 + windowMin) % 1440 }, clockDay: ORD, elapsedMin: 0, socPct: truth.reading(), socAgeMin: 1, capacityKwh: helperKwh,
      household: { demandPeakW: demand, demandAgeMin: 1 }, reg230OriginalA: origA, reg210A: 190, reg210AgeMin: 1, reg230NowA: null, lastWrittenA: null, batteryVoltageV: volts, batteryVoltageAgeMin: 1, floorA,
    });
    if (plan.status === "NO_NEED" || plan.status === "NO_RECOMMENDATION") continue;
    const reg = plan.register230A as number;
    assert.ok(reg >= floorA && reg <= origA && reg % 5 === 0, "value " + reg);
    // the import limit holds whichever limit binds the planner, the 8000 W bound included
    assert.ok((Math.min(GAIN * reg, PLATEAU) * Math.max(volts, 56)) / EFF + 1.2 * demand <= 11000 + 1e-6, "night " + i + ": modelled import of " + reg + " A at " + demand + " W of demand");
    if (plan.planner?.now.ceilingName === "firmware_setpoint_bound") firmwareBound++;
    truth.runTo(windowMin, truthW(reg, gainT, plateauT, volts));
    const reached = truth.reachedAt();
    if (plan.status === "OK") {
      ok++;
      assert.equal(plan.holdReachesTarget, true);
      assert.ok(reached !== null && reached <= windowMin - 10 + 1e-6, "night " + i + ": OK with " + reg + " A but the truth reached " + reached + " against " + (windowMin - 10) + " (" + JSON.stringify(p) + ")");
      worst = Math.min(worst, windowMin - 10 - (reached as number));
    } else {
      atRisk++;
      assert.equal(reg, plan.ceilingA, "at risk at the first call: the ceiling");
    }
  }
  assert.ok(ok >= 120 && atRisk >= 15, "OK nights " + ok + ", at-risk nights " + atRisk);
  assert.ok(firmwareBound >= 20, "nights on which the planner's 8000 W bound, not the headroom, binds the planner: " + firmwareBound);
  assert.ok(worst >= -1e-6, "the smallest margin to the window end minus 10 minutes: " + worst);
});

// ---- the closed loop: the register value in the loop, against the truth battery ---------------------------------------------------------------------------------------------------

interface Night {
  name: string;
  startSoc: number;
  target: number;
  windowMin: number;
  bufferMin: number;
  /** Elapsed minute of the first call (negative = before the window opens). */
  firstCallAt: number;
  /** The capacity the planner is told; the truth's own is `capKwh`. */
  helperKwh: number;
  capKwh: number;
  /** The true household demand, and the peak the planner is told (at least the demand). */
  demandW: number;
  demandPeakW: number;
  /** Before the window: the drain bound the planner gets and the battery-side power the house really draws. */
  drain?: { boundW: number; actualW: number };
  /** The truth plant against the model: gain, plateau, and the voltage as a function of the true SOC. */
  gainT: number;
  plateauT: number;
  voltage: (trueSoc: number) => number;
  reg230OriginalA: number;
  reg210A: number;
  /** What the first call must say. */
  expect: "OK" | "AT_RISK" | "ANY";
  /** False when the planner is told something outside its declared bands (its capacity too small): only the safety invariants are claimed. */
  inEnvelope?: boolean;
}

const NIGHT_BASE = { windowMin: 480, bufferMin: 60, firstCallAt: 0, helperKwh: 31.7, capKwh: 31.7 * 0.97, demandW: 1500, demandPeakW: 1800, gainT: GAIN * 0.98, plateauT: PLATEAU, voltage: (s: number): number => 52.5 + (3.5 * s) / 100, reg230OriginalA: 185, reg210A: 190 };
const NIGHTS: readonly Night[] = [
  { ...NIGHT_BASE, name: "20 to 100", startSoc: 20, target: 100, expect: "AT_RISK" },
  { ...NIGHT_BASE, name: "20 to 90", startSoc: 20, target: 90, expect: "OK" },
  { ...NIGHT_BASE, name: "40 to 100", startSoc: 40, target: 100, expect: "ANY" },
  { ...NIGHT_BASE, name: "40 to 90", startSoc: 40, target: 90, expect: "OK" },
  { ...NIGHT_BASE, name: "60 to 100", startSoc: 60, target: 100, expect: "ANY" },
  { ...NIGHT_BASE, name: "60 to 90", startSoc: 60, target: 90, expect: "OK" },
  { ...NIGHT_BASE, name: "deep start 5 to 90 in 4 h (at risk)", startSoc: 5, target: 90, windowMin: 240, expect: "AT_RISK" },
  { ...NIGHT_BASE, name: "late start: the first call at minute 150", startSoc: 35, target: 90, firstCallAt: 150, windowMin: 480, demandW: 800, demandPeakW: 1000, expect: "OK" },
  { ...NIGHT_BASE, name: "a drain before the window (call 30 min early, house 2 kW)", startSoc: 45, target: 90, firstCallAt: -30, drain: { boundW: 3000, actualW: 2000 }, demandW: 2200, demandPeakW: 2500, expect: "OK" },
  { ...NIGHT_BASE, name: "step down: the planner is told 40 kWh, the battery is 28", startSoc: 20, target: 85, helperKwh: 40, capKwh: 28, windowMin: 420, expect: "OK", inEnvelope: false },
  { ...NIGHT_BASE, name: "step up: the planner is told 22 kWh, the battery is 31", startSoc: 20, target: 90, helperKwh: 22, capKwh: 31, windowMin: 420, expect: "OK", inEnvelope: false },
  { ...NIGHT_BASE, name: "house load leaves little headroom (4.5 kW demand)", startSoc: 20, target: 90, windowMin: 360, demandW: 4300, demandPeakW: 4500, expect: "AT_RISK" },
  { ...NIGHT_BASE, name: "register 210 and the original at 120 A", startSoc: 30, target: 90, reg230OriginalA: 120, reg210A: 130, expect: "OK" },
  { ...NIGHT_BASE, name: "the voltage sags 3 % below its reading and the gain is 5 % low", startSoc: 25, target: 90, voltage: (s) => 0.97 * (52.5 + (3.5 * s) / 100), gainT: GAIN * 0.95, expect: "OK" },
];

interface TickLog {
  t: number;
  status: string;
  value: number | null;
  change: string;
  code: string;
  reading: number;
  ceiling: number | null;
}

interface NightRun {
  log: TickLog[];
  reachedAt: number | null;
  firstStatus: string;
  firstValue: number | null;
  firstCeiling: number | null;
  ordinaryChanges: number;
  writes: number;
  decreases: number;
  increases: number;
  peakGridW: number;
}

const TICK = 10;

/** `floor` null = the default floor (120 A). */
function runNight(n: Night, seed: number, floor: number | null = 60): NightRun {
  const floorEff = floor === null ? 120 : floor;
  const r = rng(seed * 7919 + n.startSoc * 13 + n.target);
  const u = (a: number, b: number): number => a + (b - a) * r();
  const sensorErr = u(-0.03, 0.03);
  const p: TruthParams = {
    seed, family: "IN_ENVELOPE", helperKwh: n.helperKwh, capKwh: n.capKwh, unit: "DC", effAc: 0.95, dcOver: 1, sensorErr, kneeTrue: u(91, 99), tailFrac: u(0.125, 0.35), dropMin: u(1, 5),
    trickleDecayPerHour: 0, noiseAmp: u(0.1, 0.45), startTrueSoc: 100 - (100 - n.startSoc) / (1 + sensorErr), windowMin: n.windowMin, bufferMin: n.bufferMin, targetPct: n.target,
    ownerLimitW: 8000, profile: "UNCONSTRAINED",
  };
  const truth: Truth = createTruth(p);
  const regCeil = 5 * Math.floor(Math.min(n.reg230OriginalA, n.reg210A) / 5);
  let reg: number | null = null;
  let lastChangeAt: number | null = null;
  let changesUsed = 0;
  const run: NightRun = { log: [], reachedAt: null, firstStatus: "", firstValue: null, firstCeiling: null, ordinaryChanges: 0, writes: 0, decreases: 0, increases: 0, peakGridW: 0 };
  let previous: { socPct: number; elapsedMin: number } | null = null;
  const off = n.firstCallAt < 0 ? -n.firstCallAt : 0;
  // the truth's clock is the window clock plus `off`; before the first call (late start) the house drains the battery
  if (n.firstCallAt > 0) truth.drainTo(n.firstCallAt, 500);
  for (let t = n.firstCallAt; t < n.windowMin; t += TICK) {
    const reading = truth.reading();
    const volts = n.voltage(truth.trueSoc());
    const inForce = reg === null ? null : { lastChangeAtMin: lastChangeAt, changesUsed };
    const plan = planGentleNightAmps({
      targetSocPct: n.target, bufferMin: n.bufferMin, chargeWindow: { startMin: 1350, endMin: (1350 + n.windowMin) % 1440 }, clockDay: ORD, elapsedMin: t, socPct: reading, socAgeMin: 1, previousSoc: previous,
      capacityKwh: n.helperKwh, drainBoundW: n.drain === undefined ? undefined : n.drain.boundW, household: { demandPeakW: n.demandPeakW, demandAgeMin: 1 },
      reg230OriginalA: n.reg230OriginalA, reg210A: n.reg210A, reg210AgeMin: 1, reg230NowA: reg, lastWrittenA: reg, inForce, batteryVoltageV: volts, batteryVoltageAgeMin: 1,
      floorA: floor === null ? undefined : floor,
    });
    const what = n.name + " seed " + seed + " minute " + t;
    assert.equal(plan.actuationSupported, false);
    assert.notEqual(plan.status, "NO_RECOMMENDATION", what + ": " + plan.codes.join(",") + "/" + plan.plannerCodes.join(","));
    assert.notEqual(plan.status, "STOP_RECOMMENDED", what);
    previous = { socPct: reading, elapsedMin: t };
    run.log.push({ t, status: plan.status, value: plan.register230A, change: plan.change, code: plan.codes[0] as string, reading, ceiling: plan.ceilingA });
    if (t === n.firstCallAt) {
      run.firstStatus = plan.status;
      run.firstValue = plan.register230A;
      run.firstCeiling = plan.ceilingA;
    }
    if (plan.register230A !== null) {
      const v = plan.register230A;
      assert.ok(v % 5 === 0 && v >= floorEff && v <= regCeil && v <= (plan.ceilingA as number), what + ": value " + v + " ceiling " + plan.ceilingA + " regCeil " + regCeil);
      if (plan.change === "KEEP") assert.equal(v, reg, what);
      else {
        if (reg !== null && !plan.forced) assert.ok(Math.abs(v - reg) <= 40, what + ": a change of " + (v - reg) + " A, the executor accepts 40");
        if (plan.ordinaryChange) {
          assert.ok(changesUsed < 8, what + ": a ninth ordinary change was recommended");
          assert.ok(lastChangeAt === null || t - lastChangeAt >= 10 - 1e-9, what + ": a change inside the dwell was recommended");
          changesUsed++;
          run.ordinaryChanges++;
        }
        if (plan.change === "DECREASE") run.decreases++;
        if (plan.change === "INCREASE") run.increases++;
        run.writes++;
        reg = v;
        lastChangeAt = t;
      }
    }
    // the truth runs a tick on: before the window the house drains the battery, then the plant charges at min(gain x register, plateau) x voltage
    const until = t + TICK;
    if (t < 0) truth.drainTo(Math.min(until, 0) + off, n.drain === undefined ? 0 : n.drain.actualW);
    if (until > 0) {
      const w = reg === null ? 0 : truthW(reg, n.gainT, n.plateauT, volts);
      truth.runTo(Math.max(until, 0) + off, w);
      if (w > 0) {
        // the planner's own model of the import: battery power over the charger efficiency 0.93, plus the demand peak with its 20 % margin
        run.peakGridW = Math.max(run.peakGridW, w / EFF + 1.2 * n.demandPeakW);
        assert.ok(w / volts <= 210 + 1e-9, what + ": battery current above register 210");
        assert.ok(w / volts <= Math.min(n.gainT * regCeil, n.plateauT) + 1e-9, what + ": battery current above the plant's limit at the ceiling");
      }
    }
  }
  run.reachedAt = truth.reachedAt();
  return run;
}

test("closed loop with the register value in the loop: reachable nights finish early enough, every limit holds, the changes stay in budget, and it is deterministic", (t) => {
  let nights = 0;
  let okNights = 0;
  let atRiskNights = 0;
  let steppedDown = 0;
  let steppedUp = 0;
  for (const n of NIGHTS) {
    for (const seed of [1, 2, 3]) {
      const run1 = runNight(n, seed);
      const run2 = runNight(n, seed);
      assert.deepEqual(run1, run2, n.name + " seed " + seed + ": the same night gives the same log");
      nights++;
      const what = n.name + " seed " + seed;
      if (n.expect === "OK") assert.equal(run1.firstStatus, "OK", what + " first status");
      if (n.expect === "AT_RISK") {
        assert.equal(run1.firstStatus, "AT_RISK", what + " first status");
        assert.equal(run1.firstValue, run1.firstCeiling, what + ": at risk runs at the ceiling");
      }
      assert.ok(run1.ordinaryChanges <= 8, what + ": ordinary changes " + run1.ordinaryChanges);
      assert.ok(run1.peakGridW <= 11000, what + ": grid import " + run1.peakGridW);
      if (n.inEnvelope === false) {
        // outside the declared bands only the safety invariants (checked tick by tick in runNight) and the change budget are claimed
        if (n.name.startsWith("step down")) {
          assert.ok(run1.decreases >= 2 && run1.increases === 0, what + ": decreases " + run1.decreases + ", increases " + run1.increases);
          steppedDown++;
          assert.ok(run1.reachedAt !== null && run1.reachedAt <= n.windowMin - n.bufferMin, what + ": a wrong estimate on the safe side still makes the deadline");
        }
        if (n.name.startsWith("step up")) {
          assert.ok(run1.increases >= 1, what + ": the first value was too low, so it rises (" + run1.increases + ")");
          steppedUp++;
        }
      } else if (run1.firstStatus === "OK") {
        okNights++;
        // reachable: the target is reached at least (buffer - 10) minutes before the window end, and in these envelope nights by the deadline itself
        assert.ok(run1.reachedAt !== null, what + ": never reached");
        const lead = n.windowMin - (run1.reachedAt as number);
        assert.ok(lead >= Math.max(n.bufferMin, 10) - 10 - 1e-6, what + ": reached with " + lead + " minutes to the window end");
        assert.ok(lead >= Math.max(n.bufferMin, 10) - 1e-6, what + ": reached with " + lead + " minutes to the window end, the deadline needs " + n.bufferMin);
      } else atRiskNights++;
      t.diagnostic(what.padEnd(88) + " first " + run1.firstStatus + "/" + run1.firstValue + " A, reached " + (run1.reachedAt === null ? "never" : (run1.reachedAt as number).toFixed(0)) + " of " + n.windowMin + ", writes " + run1.writes + " (" + run1.ordinaryChanges + " ordinary, " + run1.increases + " up, " + run1.decreases + " down), peak grid " + run1.peakGridW.toFixed(0) + " W");
    }
  }
  assert.ok(nights >= 30, "nights " + nights);
  assert.ok(okNights >= 15 && atRiskNights >= 6, "OK " + okNights + ", at risk " + atRiskNights);
  assert.equal(steppedDown, 3, "the step-down night steps down on every seed");
  assert.equal(steppedUp, 3, "the step-up night steps up on every seed");
});

test("closed loop with the DEFAULT floor (120 A): no value below 120 A, reachable nights finish early enough, every limit holds, and it is deterministic", (t) => {
  let nights = 0;
  let atFloor = 0;
  let ok = 0;
  for (const n of NIGHTS.filter((x) => x.inEnvelope !== false && x.demandPeakW <= 2500)) {
    for (const seed of [1, 2]) {
      const a = runNight(n, seed, null);
      assert.deepEqual(a, runNight(n, seed, null), n.name + " seed " + seed + ": deterministic");
      nights++;
      const what = n.name + " seed " + seed;
      assert.ok(a.ordinaryChanges <= 8 && a.peakGridW <= 11000, what);
      for (const x of a.log) if (x.value !== null) assert.ok(x.value >= 120, what + ": " + JSON.stringify(x));
      if (a.log.some((x) => x.value === 120)) atFloor++;
      if (a.firstStatus === "OK") {
        ok++;
        assert.ok(a.reachedAt !== null && n.windowMin - a.reachedAt >= Math.max(n.bufferMin, 10) - 1e-6, what + ": reached " + a.reachedAt + " of " + n.windowMin);
      } else assert.equal(a.firstValue, a.firstCeiling, what + ": at risk runs at the ceiling");
      t.diagnostic(what.padEnd(80) + " first " + a.firstStatus + "/" + a.firstValue + " A, reached " + (a.reachedAt === null ? "never" : a.reachedAt.toFixed(0)) + " of " + n.windowMin + ", writes " + a.writes);
    }
  }
  assert.ok(nights >= 14 && atFloor >= 8 && ok >= 8, "nights " + nights + ", at the floor " + atFloor + ", OK " + ok);
});

test("closed loop: a deep start that cannot make it runs at the ceiling from the first call to the end, says so every tick, and never exceeds a limit", () => {
  const night = NIGHTS.find((x) => x.name.startsWith("deep start")) as Night;
  for (const seed of [1, 2]) {
    const run1 = runNight(night, seed);
    assert.equal(run1.firstValue, run1.firstCeiling);
    const live = run1.log.filter((x) => x.status !== "NO_NEED");
    assert.ok(live.length > 5);
    for (const x of live) assert.ok(x.status === "AT_RISK" && x.value === x.ceiling, JSON.stringify(x));
    assert.ok(run1.writes <= 4, "the ceiling only moves with the headroom: " + run1.writes + " writes");
    // honest: it was called at risk, and the truth does miss the deadline even at the ceiling
    assert.ok(run1.reachedAt === null || run1.reachedAt > night.windowMin - night.bufferMin, "reached " + run1.reachedAt + " against the deadline " + (night.windowMin - night.bufferMin));
  }
  // with a lower register 210 the ceiling is the register: 150 A, and it never moves
  const low = runNight({ ...night, reg210A: 150, demandW: 300, demandPeakW: 400 }, 1);
  assert.equal(low.firstValue, 150);
  assert.equal(low.writes, 1, "one write at the start, then it stays");
  for (const x of low.log) if (x.value !== null) assert.ok(x.value === 150 && x.ceiling === 150, JSON.stringify(x));
});

// ---- static pins -------------------------------------------------------------------------------------------------------------------------------------------------------------

test("static: no service call, write, network, file, clock or randomness; imports only the night planner and the controller model; never exported by the package index; actuationSupported is false everywhere", () => {
  const raw = readFileSync(new URL("../src/gentleAmps.ts", import.meta.url), "utf8");
  const code = raw.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:"'])\/\/.*$/gm, "$1").replace(/"(?:[^"\\\n]|\\.)*"/g, '""');
  for (const banned of [/callService/, /callWS/, /\bhass\b/i, /\bfetch\s*\(/, /XMLHttpRequest|WebSocket|EventSource|sendBeacon/, /\bDate\b/, /Math\.random/, /performance\.now/, /setTimeout|setInterval/,
    /\bwrite/i, /turn_on|set_value|press|modbus/i, /\bimport\s*\(/, /\bclass\s/, /\basync\b|\bawait\b|\bPromise\b/, /\bprocess\b/, /\bwindow\./, /\bdocument\b|\bglobalThis\b/,
    /localStorage|sessionStorage|indexedDB/, /\bthis\b/, /\bnew\s+(Date|Function|Worker)/, /\beval\b/, /require\s*\(/, /\bconsole\./, /node:/, /readFile|writeFile|createWriteStream|\bfs\b/, /\.(set|delete|clear)\s*\(/]) {
    assert.doesNotMatch(code, banned, "matches " + banned);
  }
  const imports = [...raw.matchAll(/^import\s+(?:type\s+)?\{[^}]*\}\s*from\s+"([^"]+)"/gm)].map((m) => m[1]).sort();
  assert.deepEqual(imports, ["./gentleController.ts", "./gentleController.ts", "./gentleNight.ts", "./gentleNight.ts"]);
  assert.doesNotMatch(raw, /actuationSupported:\s*true/);
  assert.equal((raw.match(/actuationSupported:\s*false/g) ?? []).length, 2, "the type and the one place it is set, both false");
  for (const name of Object.keys(AMPS_MODULE)) assert.doesNotMatch(name, /^(write|send|call|post|put|set[A-Z]|execute|dispatch|publish|save|push|apply|actuate)/, "export " + name + " sounds like a write");
  // The Energy Actions card bundle is declared by a pin-chain entry (epc4) and any module the package index exports changes it (measured): export this one only together with a new chain entry.
  const index = readFileSync(new URL("../src/index.ts", import.meta.url), "utf8");
  assert.doesNotMatch(index, /gentleAmps/, "exporting the current adapter from the package index changes the pinned card bundle; add a chain entry first");
  assert.doesNotMatch(index, /gentleNight/);
});
