import test from "node:test";
import assert from "node:assert/strict";
import { COUNT_PROPERTY, registerCountProperty } from "../src/motion.ts";

test("--ecco-n is registered once, as a non-inheriting integer starting at 0", () => {
  const calls: unknown[] = [];
  const css = { registerProperty: (d: unknown) => calls.push(d) };
  assert.equal(registerCountProperty(css), true);
  assert.equal(registerCountProperty(css), true);
  assert.equal(calls.length, 1);
  assert.deepEqual(calls[0], { name: "--ecco-n", syntax: "<integer>", inherits: false, initialValue: "0" });
  assert.equal(COUNT_PROPERTY, "--ecco-n");
});

test("a registration that throws (another card's copy got there first) counts as registered", () => {
  let n = 0;
  const css = {
    registerProperty: () => {
      n += 1;
      throw new Error("InvalidModificationError");
    },
  };
  assert.equal(registerCountProperty(css), true);
  assert.equal(registerCountProperty(css), true);
  assert.equal(n, 1, "it does not try again");
});

test("a browser without CSS.registerProperty gets false and nothing throws", () => {
  assert.equal(registerCountProperty(null), false);
  assert.equal(registerCountProperty(undefined), false);
  assert.equal(registerCountProperty({}), false);
  assert.equal(registerCountProperty({ registerProperty: 3 as never }), false);
});
