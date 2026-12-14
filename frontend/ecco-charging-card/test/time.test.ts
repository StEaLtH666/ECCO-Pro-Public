import { test } from "node:test";
import assert from "node:assert/strict";
import { hm, isKnownZone, minuteOfDay, offsetWestMin, parseHaLocal, parseIso, pyRound, wallMinuteOnDay, zonedWallToEpoch } from "../src/model/time.ts";

const TZ = "Europe/London";

test("hm prints the 24 hour clock of the given zone, truncating seconds", () => {
  assert.equal(hm(Date.parse("2026-12-14T03:21:59Z"), TZ), "03:21");
  assert.equal(hm(Date.parse("2026-12-14T00:00:00Z"), TZ), "00:00");
  // BST: 23:30Z is half past midnight in London in July
  assert.equal(hm(Date.parse("2026-07-14T23:30:00Z"), TZ), "00:30");
  assert.equal(hm(Date.parse("2026-07-14T23:30:00Z"), "UTC"), "23:30");
});

test("parseHaLocal reads naive local text in the Home Assistant zone, never the browser's", () => {
  assert.equal(parseHaLocal("2026-12-14 02:10:00", TZ), Date.parse("2026-12-14T02:10:00Z"));
  assert.equal(parseHaLocal("2026-07-14 00:30:00", TZ), Date.parse("2026-07-13T23:30:00Z"));
  assert.equal(parseHaLocal("2026-12-14T02:10:00", TZ), Date.parse("2026-12-14T02:10:00Z"));
  for (const bad of ["Inactive", "", "2026-12-14", "2026-13-14 00:00:00", "2026-12-14 24:00:00", null, undefined]) assert.equal(parseHaLocal(bad as never, TZ), null);
});

test("parseIso needs an offset: a naive timestamp would be read in the browser's zone", () => {
  assert.equal(parseIso("2026-12-14T00:30:00+00:00"), Date.parse("2026-12-14T00:30:00Z"));
  assert.equal(parseIso("2026-07-14T00:30:00+01:00"), Date.parse("2026-07-13T23:30:00Z"));
  assert.equal(parseIso("2026-12-14T00:30:00Z"), Date.parse("2026-12-14T00:30:00Z"));
  for (const bad of ["2026-12-14T00:30:00", "unavailable", "", "2026-12-14 00:30:00", null]) assert.equal(parseIso(bad as never), null);
});

test("zonedWallToEpoch settles the clock change: spring forward skips an hour, autumn repeats one (first pass)", () => {
  // 29 Mar 2026: 01:00 GMT jumps to 02:00 BST. 01:30 local does not exist; it reads as 02:30 BST (the hour after)
  const t = zonedWallToEpoch(2026, 3, 29, 1, 30, 0, TZ);
  assert.equal(hm(t, TZ), "02:30");
  // the wall time just after the change is exact
  assert.equal(zonedWallToEpoch(2026, 3, 29, 3, 0, 0, TZ), Date.parse("2026-03-29T02:00:00Z"));
  // 25 Oct 2026: 02:00 BST falls back to 01:00 GMT. 03:00 local is plain GMT.
  assert.equal(zonedWallToEpoch(2026, 10, 25, 3, 0, 0, TZ), Date.parse("2026-10-25T03:00:00Z"));
});

test("wallMinuteOnDay finds a wall-clock minute on a day, and past midnight", () => {
  const now = Date.parse("2026-12-14T10:00:00Z");
  assert.equal(wallMinuteOnDay(now, 30, 1, TZ), Date.parse("2026-12-15T00:30:00Z"));
  assert.equal(wallMinuteOnDay(now, 1440 + 330, 0, TZ), Date.parse("2026-12-15T05:30:00Z"));
  assert.equal(wallMinuteOnDay(now, 30, -1, TZ), Date.parse("2026-12-13T00:30:00Z"));
  assert.equal(minuteOfDay(now, TZ), 600);
});

test("offsetWestMin is minus the offset: BST is -60", () => {
  assert.equal(offsetWestMin(Date.parse("2026-07-14T12:00:00Z"), TZ), -60);
  assert.equal(offsetWestMin(Date.parse("2026-12-14T12:00:00Z"), TZ), 0);
});

test("isKnownZone", () => {
  assert.equal(isKnownZone("Europe/London"), true);
  assert.equal(isKnownZone("Nowhere/Land"), false);
  assert.equal(isKnownZone(""), false);
  assert.equal(isKnownZone(undefined), false);
});

test("pyRound is Python's round: halves go to the even neighbour", () => {
  assert.equal(pyRound(0.5), 0);
  assert.equal(pyRound(1.5), 2);
  assert.equal(pyRound(2.5), 2);
  assert.equal(pyRound(76.5), 76);
  assert.equal(pyRound(77.5), 78);
  assert.equal(pyRound(76.4999), 76);
  assert.equal(pyRound(76.5001), 77);
  assert.ok(Number.isNaN(pyRound(Number.NaN)));
});

test("parseStamp takes the dongle's naive local text or an ISO timestamp with an offset, and nothing else", async () => {
  const { parseStamp } = await import("../src/model/time.ts");
  assert.equal(parseStamp("2026-12-14 02:10:00", TZ), Date.parse("2026-12-14T02:10:00Z"));
  assert.equal(parseStamp("2026-07-14 00:30:00", TZ), Date.parse("2026-07-13T23:30:00Z"));
  assert.equal(parseStamp("2026-12-14T02:10:00+00:00", TZ), Date.parse("2026-12-14T02:10:00Z"));
  assert.equal(parseStamp("2026-07-14T00:30:00+01:00", TZ), Date.parse("2026-07-13T23:30:00Z"));
  for (const bad of ["Waiting", "Inactive", "", "unknown", "02:10", null, undefined]) assert.equal(parseStamp(bad as never, TZ), null, String(bad));
});
