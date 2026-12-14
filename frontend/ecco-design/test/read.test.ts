import test from "node:test";
import assert from "node:assert/strict";
import { isReadable, readEntity, readNumber, readOn, readText, readTokens } from "../src/read.ts";
import { stateNumber, stateText } from "../../ecco-energy-actions-card/src/plan/adapter.ts";
import { states } from "./support.ts";

const MATRIX: Array<[string, string | undefined]> = [
  ["plain integer", "42"],
  ["decimal", "3.5"],
  ["negative", "-1200"],
  ["exponent", "1e3"],
  ["leading dot", ".5"],
  ["padded", " 7 "],
  ["unit suffix", "12 W"],
  ["hex", "0x10"],
  ["words", "on"],
  ["unknown", "unknown"],
  ["unavailable", "unavailable"],
  ["blank", ""],
  ["capital UNAVAILABLE", "UNAVAILABLE"],
  ["nan", "NaN"],
  ["infinity", "Infinity"],
  ["missing", undefined],
];

test("parity with the plan adapter: readText equals stateText and readNumber equals stateNumber over a fixture matrix", () => {
  for (const [name, v] of MATRIX) {
    const s = v === undefined ? {} : states({ "sensor.x": v });
    assert.equal(readText(s, "sensor.x"), stateText(s, "sensor.x"), `text: ${name}`);
    assert.equal(readNumber(s, "sensor.x"), stateNumber(s, "sensor.x"), `number: ${name}`);
  }
  assert.equal(readText({}, undefined), stateText({}, undefined));
  assert.equal(readNumber({}, undefined), stateNumber({}, undefined));
});

test("readEntity keeps WHY a value is unreadable: unknown is not unavailable is not missing (review UI-01)", () => {
  const s = states({ "button.never_pressed": "unknown", "sensor.gone": "unavailable", "sensor.blank": "", "sensor.ok": "on" });
  assert.equal(readEntity(s, "button.never_pressed").status, "unknown");
  assert.equal(readEntity(s, "sensor.gone").status, "unavailable");
  assert.equal(readEntity(s, "sensor.blank").status, "empty");
  assert.equal(readEntity(s, "sensor.absent").status, "missing");
  assert.equal(readEntity(s, undefined).status, "unconfigured");
  assert.equal(readEntity(s, "").status, "unconfigured");
  assert.equal(readEntity(s, "sensor.ok").status, "ok");
  assert.equal(isReadable(readEntity(s, "sensor.ok")), true);
  assert.equal(isReadable(readEntity(s, "button.never_pressed")), false);
});

test("readEntity returns the attributes object, and an empty one when there is none", () => {
  const s = states({ "sensor.a": { state: "held", attributes: { held_by: "hold_battery" } }, "sensor.b": "1" });
  assert.deepEqual(readEntity(s, "sensor.a").attrs, { held_by: "hold_battery" });
  assert.deepEqual(readEntity(s, "sensor.b").attrs, {});
});

test("readOn: only exactly on or off count; unknown is never off", () => {
  const s = states({ "x.a": "on", "x.b": "off", "x.c": "unknown", "x.d": "ON", "x.e": "open", "x.f": "unavailable" });
  assert.equal(readOn(s, "x.a"), true);
  assert.equal(readOn(s, "x.b"), false);
  for (const id of ["x.c", "x.d", "x.e", "x.f", "x.missing"]) assert.equal(readOn(s, id), null, id);
});

test("readTokens splits on comma or semicolon, drops NONE and blanks, and is null when unreadable", () => {
  const s = states({
    "x.a": "A, B;C",
    "x.b": "NONE",
    "x.c": "none",
    "x.d": " , ;",
    "x.e": "unknown",
  });
  assert.deepEqual(readTokens(s, "x.a"), ["A", "B", "C"]);
  assert.deepEqual(readTokens(s, "x.b"), []);
  assert.deepEqual(readTokens(s, "x.c"), []);
  assert.deepEqual(readTokens(s, "x.d"), []);
  assert.equal(readTokens(s, "x.e"), null);
  assert.equal(readTokens(s, "x.missing"), null);
});
