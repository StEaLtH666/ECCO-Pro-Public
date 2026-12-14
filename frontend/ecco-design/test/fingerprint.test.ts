import test from "node:test";
import assert from "node:assert/strict";
import { RenderGate, fingerprint, sameFingerprint } from "../src/fingerprint.ts";
import { patch, states } from "./support.ts";

const IDS = ["sensor.a", "binary_sensor.latch", "button.f4", undefined, "sensor.missing"];
const base = states({ "sensor.a": "1", "binary_sensor.latch": "off", "button.f4": "unknown", "sensor.other": "7" });

test("fingerprint holds the state objects of the configured ids, in order, undefined for a missing or unconfigured id", () => {
  const fp = fingerprint(base, IDS);
  assert.equal(fp.length, 5);
  assert.equal(fp[0], base["sensor.a"]);
  assert.equal(fp[1], base["binary_sensor.latch"]);
  assert.equal(fp[3], undefined);
  assert.equal(fp[4], undefined);
  assert.deepEqual(fingerprint(null, IDS), [undefined, undefined, undefined, undefined, undefined]);
});

test("sameFingerprint is identity per slot, and false for null or a different length", () => {
  const a = fingerprint(base, IDS);
  assert.equal(sameFingerprint(a, fingerprint(base, IDS)), true);
  assert.equal(sameFingerprint(a, null), false);
  assert.equal(sameFingerprint(null, null), false);
  assert.equal(sameFingerprint(a, a.slice(1)), false);
  assert.equal(sameFingerprint(a, fingerprint(patch(base, { "sensor.a": "1" }), IDS)), false, "a new object with the same content is a change: identity is the test");
});

test("RenderGate: the first update renders, then 100 pushes about unrelated entities cause 0 rebuilds (spec test)", () => {
  const gate = new RenderGate(IDS);
  assert.equal(gate.update(base), true);
  let rebuilds = 0;
  let current = base;
  for (let i = 0; i < 100; i += 1) {
    current = patch(current, { "sensor.other": String(i), [`sensor.noise_${i}`]: "x" }); // HA hands a NEW hass on every push; configured objects stay the same
    if (gate.update(current)) rebuilds += 1;
  }
  assert.equal(rebuilds, 0);
});

test("RenderGate: a change of a configured entity renders once, then is quiet again", () => {
  const gate = new RenderGate(IDS);
  gate.update(base);
  const next = patch(base, { "binary_sensor.latch": "on" });
  assert.equal(gate.update(next), true);
  assert.equal(gate.update(next), false);
  assert.equal(gate.update({ ...next }), false, "a new states map holding the same objects is not a change");
});

test("RenderGate: an attribute-only change replaces the state object and is seen; a missing entity that appears is seen", () => {
  const gate = new RenderGate(["sensor.a", "sensor.late"]);
  const s1 = states({ "sensor.a": { state: "1", attributes: { x: 1 } } });
  gate.update(s1);
  assert.equal(gate.update(patch(s1, { "sensor.a": { state: "1", attributes: { x: 2 } } })), true);
  const s2 = patch(s1, { "sensor.a": { state: "1", attributes: { x: 2 } } });
  gate.update(s2);
  assert.equal(gate.update(patch(s2, { "sensor.late": "on" })), true, "missing to present");
});

test("RenderGate: extras (theme, perf, config revision) are part of the fingerprint; setIds and reset force a render", () => {
  const gate = new RenderGate(["sensor.a"]);
  assert.equal(gate.update(base, ["dark", "full"]), true);
  assert.equal(gate.update(base, ["dark", "full"]), false);
  assert.equal(gate.update(base, ["light", "full"]), true);
  assert.equal(gate.update(base, ["light", "low"]), true);
  gate.setIds(["sensor.a", "sensor.b"]);
  assert.equal(gate.update(base, ["light", "low"]), true);
  assert.equal(gate.update(base, ["light", "low"]), false);
  gate.reset();
  assert.equal(gate.update(base, ["light", "low"]), true);
});

test("RenderGate tolerates hass with no states", () => {
  const gate = new RenderGate(["sensor.a"]);
  assert.equal(gate.update(undefined), true);
  assert.equal(gate.update(null), false);
  assert.equal(gate.update(base), true);
});
