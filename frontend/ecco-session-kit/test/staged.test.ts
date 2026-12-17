import { test } from "node:test";
import assert from "node:assert/strict";
import { STAGED_TTL_MS, stagedValues } from "../src/staged.ts";

test("a staged value shows at once, and an unreadable entity is null (never 0, never the minimum)", () => {
  const s = stagedValues();
  assert.equal(s.value("power", null, 0), null);
  assert.equal(s.value("power", 5000, 0), 5000);
  s.set("power", 3000, 0);
  assert.equal(s.value("power", 5000, 10), 3000);
  assert.equal(s.value("power", null, 10), 3000);
  assert.equal(s.value("duration", 60, 10), 60, "another key is untouched");
});

test("the entity echo drops the staged value, so a later external change shows again", () => {
  const s = stagedValues();
  s.set("power", 3000, 0);
  assert.equal(s.reconcile("power", "5000", 1), false, "a different number is not an echo");
  assert.equal(s.value("power", 5000, 1), 3000);
  assert.equal(s.reconcile("power", "3000", 2), true);
  assert.equal(s.value("power", 3500, 3), 3500);
  assert.equal(s.size, 0);
});

test("unavailable, unknown and blank states are never an echo", () => {
  const s = stagedValues();
  s.set("stop_soc", 30, 0);
  for (const bad of ["unavailable", "unknown", "", undefined, null, "30 %"]) assert.equal(s.reconcile("stop_soc", bad as string | undefined, 1), false, String(bad));
  assert.equal(s.value("stop_soc", null, 1), 30);
});

test("a value the entity never echoes is dropped after the time to live, so the card never shows a number the system does not hold", () => {
  const s = stagedValues();
  assert.equal(STAGED_TTL_MS, 15_000);
  s.set("duration", 90, 0);
  assert.equal(s.value("duration", 60, STAGED_TTL_MS), 90);
  assert.equal(s.value("duration", 60, STAGED_TTL_MS + 1), 60);
  assert.equal(s.size, 0);
});

test("a number that is not finite is never staged; reconcileAll handles many keys; clear empties", () => {
  const s = stagedValues();
  s.set("power", Number.NaN, 0);
  s.set("power", Number.POSITIVE_INFINITY, 0);
  assert.equal(s.size, 0);
  s.set("power", 1000, 0);
  s.set("duration", 30, 0);
  s.set("schedule_power", 2000, 0);
  s.reconcileAll({ power: "1000", duration: "45", schedule_power: undefined }, 1);
  assert.equal(s.get("power", 1), undefined);
  assert.equal(s.get("duration", 1), 30);
  assert.equal(s.get("schedule_power", 1), 2000);
  s.clear();
  assert.equal(s.size, 0);
});
