import test from "node:test";
import assert from "node:assert/strict";
import { PerfSession, lowReasons, measureFrames, normalisePerf, readPerfEnv, resolvePerf } from "../src/perf.ts";

test("low and full are the owner's explicit choice and win over every signal", () => {
  const worst = { reducedTransparency: true, deviceMemory: 1, hardwareConcurrency: 2, frameMs: [200, 200] };
  assert.equal(resolvePerf("full", worst), "full");
  assert.equal(resolvePerf("low", {}), "low");
  assert.equal(resolvePerf("low", { deviceMemory: 8, hardwareConcurrency: 16 }), "low");
});

test("auto with no signal is full; an unknown setting is auto (never full by accident)", () => {
  assert.equal(resolvePerf("auto", {}), "full");
  assert.equal(resolvePerf(undefined), "full");
  assert.equal(normalisePerf("LOW"), "auto");
  assert.equal(resolvePerf("LOW", { deviceMemory: 1 }), "low", "a misspelt setting still auto-detects");
  assert.equal(resolvePerf("fast", {}), "full");
});

test("auto is low on each signal alone, at the exact limits of UI_SPEC 2.5", () => {
  assert.equal(resolvePerf("auto", { reducedTransparency: true }), "low");
  assert.equal(resolvePerf("auto", { deviceMemory: 2 }), "low");
  assert.equal(resolvePerf("auto", { deviceMemory: 2.1 }), "full");
  assert.equal(resolvePerf("auto", { deviceMemory: 4 }), "full");
  assert.equal(resolvePerf("auto", { hardwareConcurrency: 4 }), "low");
  assert.equal(resolvePerf("auto", { hardwareConcurrency: 5 }), "full");
  assert.equal(resolvePerf("auto", { hardwareConcurrency: 8 }), "full");
  assert.equal(resolvePerf("auto", { frameMs: [51, 60] }), "low");
  assert.equal(resolvePerf("auto", { frameMs: [50, 60] }), "full", "exactly 50 ms is not slower than 50 ms");
  assert.equal(resolvePerf("auto", { frameMs: [51, 40] }), "full", "one slow frame is a start-up hitch, not a slow device");
  assert.equal(resolvePerf("auto", { frameMs: [80] }), "full", "one frame measured so far is not enough");
});

test("missing or false signals are no signal: they never make a device low", () => {
  for (const env of [{}, { reducedTransparency: false }, { reducedTransparency: null }, { deviceMemory: null }, { hardwareConcurrency: null }, { frameMs: null }, { frameMs: [] }, { deviceMemory: Number.NaN }, { hardwareConcurrency: Number.POSITIVE_INFINITY }]) {
    assert.equal(resolvePerf("auto", env as never), "full", JSON.stringify(env));
  }
});

test("lowReasons names every reason that applies, in a fixed order", () => {
  assert.deepEqual(lowReasons({}), []);
  assert.deepEqual(lowReasons({ reducedTransparency: true, deviceMemory: 1, hardwareConcurrency: 2, frameMs: [90, 90] }), ["reduced-transparency", "device-memory", "hardware-threads", "slow-frames"]);
});

test("PerfSession: once an auto session has gone low it stays low; an explicit setting resets it", () => {
  const s = new PerfSession();
  assert.equal(s.resolve("auto", {}), "full");
  assert.equal(s.resolve("auto", { frameMs: [70, 70] }), "low");
  assert.equal(s.isLow, true);
  assert.equal(s.resolve("auto", {}), "low", "stays low");
  assert.equal(s.resolve("auto", { deviceMemory: 8 }), "low");
  assert.equal(s.resolve("full", {}), "full", "the owner's explicit choice wins");
  assert.equal(s.isLow, false);
  assert.equal(s.resolve("auto", {}), "full");
});

test("readPerfEnv reads the three static signals from a window-like object, and tolerates missing APIs", () => {
  const asked: string[] = [];
  const win = {
    matchMedia: (q: string) => {
      asked.push(q);
      return { matches: true };
    },
    navigator: { deviceMemory: 2, hardwareConcurrency: 4 },
  };
  assert.deepEqual(readPerfEnv(win), { reducedTransparency: true, deviceMemory: 2, hardwareConcurrency: 4 });
  assert.deepEqual(asked, ["(prefers-reduced-transparency: reduce)"]);
  assert.deepEqual(readPerfEnv({}), {});
  assert.deepEqual(readPerfEnv(null), {});
  assert.deepEqual(readPerfEnv({ navigator: {} }), {});
  const throwing = {
    matchMedia: () => {
      throw new Error("unsupported feature");
    },
  };
  assert.deepEqual(readPerfEnv(throwing), {}, "an engine that throws on the media feature gives no signal");
});

test("measureFrames reports the first two frame durations through an injected requestAnimationFrame", () => {
  const queue: Array<(t: number) => void> = [];
  const raf = (cb: (t: number) => void): number => queue.push(cb);
  let clock = 1000;
  let got: number[] | null = null;
  measureFrames(raf, () => clock, (ms) => (got = ms));
  assert.equal(queue.length, 1);
  (queue.shift() as (t: number) => void)(1060); // first frame 60 ms after the call
  assert.equal(got, null);
  assert.equal(queue.length, 1);
  (queue.shift() as (t: number) => void)(1130); // 70 ms later
  assert.deepEqual(got, [60, 70]);
  assert.equal(queue.length, 0, "stops after two frames");
  assert.equal(resolvePerf("auto", { frameMs: got }), "low");
});

test("measureFrames never reports until frames really arrive (a background tab gets none)", () => {
  let called = false;
  measureFrames(() => 0, () => 0, () => (called = true));
  assert.equal(called, false);
});
