import { test } from "node:test";
import assert from "node:assert/strict";
import { SLOW_FRAME_MS, framesAreSlow, lowReason, resolvePerf } from "../src/model/perf.ts";

const GOOD = { reducedTransparency: false, deviceMemory: 8, hardwareConcurrency: 8, frameMs: [16, 16] };

test("auto: a capable device stays full", () => {
  assert.equal(resolvePerf("auto", GOOD, false), "full");
  assert.equal(lowReason(GOOD), null);
});

test("auto goes low on reduced transparency, a device memory of 2 GB or less, 4 cores or fewer, or two slow first frames", () => {
  assert.equal(resolvePerf("auto", { ...GOOD, reducedTransparency: true }, false), "low");
  assert.equal(resolvePerf("auto", { ...GOOD, deviceMemory: 2 }, false), "low");
  assert.equal(resolvePerf("auto", { ...GOOD, deviceMemory: 4 }, false), "full");
  assert.equal(resolvePerf("auto", { ...GOOD, hardwareConcurrency: 4 }, false), "low");
  assert.equal(resolvePerf("auto", { ...GOOD, hardwareConcurrency: 6 }, false), "full");
  assert.equal(resolvePerf("auto", { ...GOOD, frameMs: [80, 90] }, false), "low");
});

test("the frame test: BOTH of the first two frames must take longer than 50 ms; fewer than two frames is no verdict", () => {
  assert.equal(SLOW_FRAME_MS, 50);
  assert.equal(framesAreSlow([51, 60]), true);
  assert.equal(framesAreSlow([51, 50]), false);
  assert.equal(framesAreSlow([10, 90]), false);
  assert.equal(framesAreSlow([90]), false);
  assert.equal(framesAreSlow(undefined), false);
});

test("a signal the browser does not report is not a reason (undefined memory and cores)", () => {
  assert.equal(resolvePerf("auto", { reducedTransparency: false }, false), "full");
});

test("once low, auto stays low for the session; the YAML can force either way", () => {
  assert.equal(resolvePerf("auto", GOOD, true), "low");
  assert.equal(resolvePerf("low", GOOD, false), "low");
  assert.equal(resolvePerf("full", { ...GOOD, deviceMemory: 1 }, true), "full");
});
