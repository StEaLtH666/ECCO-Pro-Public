import { test } from "node:test";
import assert from "node:assert/strict";
import { AUTO_INPUT_FIELDS, parseAutoInputs } from "../src/model/autoInputs.ts";
import { autoInputs } from "./support/fixtures.ts";

test("exactly 23 fields and OK: every field is read by position", () => {
  const r = parseAutoInputs(autoInputs({ src: "manual", tgt: 90, soc: 41.5, whneed: 4321, wpa: 53.5, eff: 0.9, house: 1700, done: 1, over: 0 }));
  assert.equal(r.ok, true);
  if (!r.ok) return;
  assert.equal(r.src, "manual");
  assert.equal(r.tgt, 90);
  assert.equal(r.soc, 41.5);
  assert.equal(r.whneed, 4321);
  assert.equal(r.wpa, 53.5);
  assert.equal(r.eff, 0.9);
  assert.equal(r.house, 1700);
  assert.equal(r.done, true);
  assert.equal(r.over, false);
  assert.equal(AUTO_INPUT_FIELDS, 23);
});

test("BAD keeps its code and text and is never a number", () => {
  const r = parseAutoInputs("BAD;WINDOW_UNDERIVABLE;no grid-charge slot of the live table contains now");
  assert.equal(r.ok, false);
  if (r.ok) return;
  assert.equal(r.code, "WINDOW_UNDERIVABLE");
  assert.match(r.text, /no grid-charge slot/);
});

test("anything that is not exactly 23 fields, or has a bad number, is BAD (data map F-9)", () => {
  const good = autoInputs();
  const f = good.split(";");
  assert.equal(parseAutoInputs(f.slice(0, 22).join(";")).ok, false);
  assert.equal(parseAutoInputs([...f, "7"].join(";")).ok, false);
  const bad = [...f];
  bad[10] = "12 Wh";
  assert.equal(parseAutoInputs(bad.join(";")).ok, false);
  const nan = [...f];
  nan[3] = "nan";
  assert.equal(parseAutoInputs(nan.join(";")).ok, false);
  const src = [...f];
  src[1] = "none";
  assert.equal(parseAutoInputs(src.join(";")).ok, false);
  const flag = [...f];
  flag[20] = "2";
  assert.equal(parseAutoInputs(flag.join(";")).ok, false);
  const range = [...f];
  range[3] = "140";
  assert.equal(parseAutoInputs(range.join(";")).ok, false);
});

test("unreadable or empty text is BAD with the UNREADABLE code", () => {
  for (const raw of [null, undefined, "", "   "]) {
    const r = parseAutoInputs(raw);
    assert.equal(r.ok, false);
    if (!r.ok) assert.equal(r.code, "UNREADABLE");
  }
  assert.equal(parseAutoInputs("hello").ok, false);
});
