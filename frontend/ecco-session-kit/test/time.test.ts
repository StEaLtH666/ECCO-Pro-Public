import { test } from "node:test";
import assert from "node:assert/strict";
import { parseLocalTimestamp } from "../../ecco-energy-actions-card/src/utils/time.ts";
import { clockText, dayClockText, minutesBetween, parseNaive, wallClock } from "../src/time.ts";
import { fromDatetimeLocal, nowDatetimeLocal, toDatetimeLocal } from "../src/vm.ts";

test("with no zone the parse is exactly the legacy browser-local parse", () => {
  for (const t of ["2026-12-13 12:00:00", "2026-07-13 01:02:03", "2026-12-13T12:00:00", "Inactive", "", "2026-13-40 99:99:99"]) {
    const legacy = parseLocalTimestamp(t);
    assert.equal(parseNaive(t), legacy === null ? null : legacy.getTime(), t);
  }
  assert.equal(parseNaive(undefined), null);
});

test("with a zone the wall clock is the zone's: GMT in December, BST in July", () => {
  assert.equal(parseNaive("2026-12-13 12:00:00", "Europe/London"), Date.UTC(2026, 11, 13, 12, 0, 0));
  assert.equal(parseNaive("2026-07-13 12:00:00", "Europe/London"), Date.UTC(2026, 6, 13, 11, 0, 0));
});

test("a clock change: the first pass of the repeated hour, and a time inside the skipped hour still reads as an instant", () => {
  // 25 Oct 2026 01:30 happens twice in London; the data cannot say which, the first pass is read (a known limitation)
  const first = parseNaive("2026-10-25 01:30:00", "Europe/London") as number;
  assert.equal(first, Date.UTC(2026, 9, 25, 0, 30, 0));
  const gap = parseNaive("2026-03-29 01:30:00", "Europe/London");
  assert.equal(typeof gap, "number");
});

test("bad text or a bad zone is null, never a guess", () => {
  assert.equal(parseNaive("not a time", "Europe/London"), null);
  assert.equal(parseNaive("2026-12-13 25:00:00", "Europe/London"), null);
  assert.equal(parseNaive("2026-12-13 12:00:00", "Nowhere/Land"), null);
  assert.equal(wallClock(Number.NaN, "Europe/London"), null);
});

test("clock and day texts are 24 hour, ASCII, in the zone", () => {
  const ms = Date.UTC(2026, 11, 13, 12, 0, 0);
  assert.equal(clockText(ms, "Europe/London"), "12:00");
  assert.equal(dayClockText(ms, "Europe/London"), "Sun 13 Dec 12:00");
  assert.equal(dayClockText(Date.UTC(2026, 6, 13, 11, 5, 0), "Europe/London"), "Mon 13 Jul 12:05");
  assert.equal(dayClockText(Date.UTC(2026, 8, 4, 0, 0, 0), "Europe/London"), "Fri 4 Sep 01:00");
  assert.equal(clockText(null, "Europe/London"), null);
  assert.equal(dayClockText(undefined, "Europe/London"), null);
  assert.match(String(dayClockText(ms)), /^[A-Z][a-z]{2} \d{1,2} [A-Z][a-z]{2} \d{2}:\d{2}$/);
});

test("minutes between", () => {
  assert.equal(minutesBetween(0, 150_000), 3);
  assert.equal(minutesBetween(10, 0), 0);
  assert.equal(minutesBetween(null, 5), null);
});

test("datetime-local conversions keep the owner's wall clock and refuse a bad value", () => {
  assert.equal(toDatetimeLocal("2026-12-13 12:00:00"), "2026-12-13T12:00");
  assert.equal(toDatetimeLocal("Inactive"), "");
  assert.equal(toDatetimeLocal(undefined), "");
  assert.equal(fromDatetimeLocal("2026-12-13T12:00"), "2026-12-13 12:00:00");
  assert.equal(fromDatetimeLocal("2026-12-13T12:00:30"), "2026-12-13 12:00:30");
  assert.equal(fromDatetimeLocal(""), null);
  assert.equal(fromDatetimeLocal("2026-12-13T25:00"), null);
  assert.equal(fromDatetimeLocal("tomorrow"), null);
  assert.equal(nowDatetimeLocal(Date.UTC(2026, 6, 13, 11, 5, 0), "Europe/London"), "2026-07-13T12:05");
});
