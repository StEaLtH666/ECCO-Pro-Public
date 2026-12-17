// The Intelligence read (the Intelligence card's own guards, reshaped) and the local-time helpers.
import assert from "node:assert/strict";
import { test } from "node:test";
import { adviceNumber, readIntel, stripFigures } from "../src/model/intel.ts";
import { absMinute, dayLabel, dayNumber, fmtClock, hhmm, isValidTimeZone, localDateKey, localMinute, localStamp, parseLocalStamp, tomorrowKey } from "../src/model/time.ts";
import { FIXTURES, NOW, TZ, baseStates, generatedMs, intelStates, richAdvice, statesWith, withAttr } from "./support.ts";

const at = (name: (typeof FIXTURES)[number]): number => generatedMs(name) + 120000;

test("each golden contract fixture reads as the contract says: kind, status, and the null rule", () => {
  const ok = readIntel(intelStates("synthetic_ok"), at("synthetic_ok"));
  assert.deepEqual([ok.kind, ok.status, ok.withheld, ok.numbersAllowed, ok.dataQuality], ["live", "OK", "", true, "OK"]);
  assert.equal(ok.items.charge_target.value, 80);
  assert.equal(ok.items.charge_target.confidence, "MEDIUM");
  assert.equal(ok.items.pv_tomorrow.confidence, "LOW");
  assert.equal(ok.items.overnight_demand.confidence, "HIGH");
  assert.equal(ok.items.export_event.status, "NO_ADVICE");
  assert.equal(ok.items.export_event.value, null, "no figure for an item without advice");
  assert.equal(ok.items.dump_to_grid.status, "INSUFFICIENT_DATA");
  assert.ok(ok.items.charge_target.advice);
  assert.equal(adviceNumber(ok.items.charge_target, "target_soc_pct"), 80);
  assert.equal(adviceNumber(ok.items.charge_target, "nope"), null);

  for (const name of ["stale", "paused", "self_test_failed", "starting"] as const) {
    const r = readIntel(intelStates(name), at(name));
    assert.equal(r.kind, "null", name);
    assert.equal(r.numbersAllowed, false, name);
    for (const i of Object.values(r.items)) {
      assert.equal(i.value, null, `${name}: ${i.key} has no figure under the null rule`);
      assert.equal(i.advice, null, `${name}: ${i.key} has no advice summary`);
    }
  }
  const blocked = readIntel(intelStates("all_open_blocked"), at("all_open_blocked"));
  assert.deepEqual([blocked.kind, blocked.status], ["live", "BLOCKED"]);
  assert.ok(blocked.blockers.length > 0);
  assert.equal(blocked.items.charge_target.value, null);
});

test("a result is not current when the clock is past its validity, ahead of it, or the watchdog says no", () => {
  const gen = generatedMs("synthetic_ok");
  assert.equal(readIntel(intelStates("synthetic_ok"), gen + 31 * 60000).withheld, "expired");
  assert.equal(readIntel(intelStates("synthetic_ok"), gen - 5 * 60000).withheld, "clock_ahead");
  assert.equal(readIntel(intelStates("synthetic_ok", { watchdog: "off" }), gen + 60000).withheld, "watchdog_off");
  for (const w of [31 * 60000, -5 * 60000]) assert.equal(readIntel(intelStates("synthetic_ok"), gen + w).items.charge_target.value, null);
  assert.equal(readIntel(intelStates("synthetic_ok", { paused: "on" }), gen + 60000).pause, "on");
  assert.equal(readIntel(intelStates("synthetic_ok", { paused: null }), gen + 60000).pause, "missing");
});

test("a missing or foreign status entity is 'not publishing' or 'not recognised', and shows nothing", () => {
  const none = readIntel({}, NOW);
  assert.equal(none.kind, "not_publishing");
  assert.equal(none.status, null);
  for (const i of Object.values(none.items)) assert.equal(i.status, null);
  const foreign = readIntel(withAttr(intelStates("synthetic_ok"), "sensor.ecco_intel_status", { mode: "ASSISTED" }), at("synthetic_ok"));
  assert.equal(foreign.kind, "not_recognised");
  const noApplies = readIntel(withAttr(intelStates("synthetic_ok"), "sensor.ecco_intel_status", { applies_nothing: false }), at("synthetic_ok"));
  assert.equal(noApplies.kind, "not_recognised", "output that does not say it applies nothing is never shown");
});

test("stripFigures keeps the why (status, confidence, reasons, blockers) and drops every figure", () => {
  const r = readIntel(richAdvice(intelStates("synthetic_ok")), at("synthetic_ok"));
  assert.equal(r.items.charge_target.value, 80);
  const s = stripFigures(r);
  for (const i of Object.values(s.items)) {
    assert.equal(i.value, null);
    assert.equal(i.advice, null);
  }
  assert.equal(s.items.charge_target.confidence, "MEDIUM");
  assert.deepEqual(s.items.charge_target.reasons, r.items.charge_target.reasons);
  assert.equal(s.numbersAllowed, false);
  assert.equal(r.items.charge_target.value, 80, "the original read is untouched");
});

test("a state fixture plus the healthy base reads as a live result at the card's clock", () => {
  assert.equal(readIntel(baseStates(NOW), NOW).kind, "live");
  assert.equal(readIntel(statesWith("paused", NOW), NOW).status, "PAUSED");
});

// ---- time ------------------------------------------------------------------------------------------------------------------------

test("day numbers, minutes of the day and clock times follow the Home Assistant time zone (GMT and BST)", () => {
  assert.equal(dayNumber("1970-01-01"), 0);
  assert.equal(dayNumber("1970-01-02"), 1);
  assert.equal((dayNumber("2030-01-17") as number) - (dayNumber("2030-01-16") as number), 1);
  assert.equal(dayNumber("garbage"), null);
  const winter = Date.parse("2030-01-16T10:00:00Z");
  const summer = Date.parse("2030-07-16T10:00:00Z");
  assert.equal(localMinute(winter, TZ), 600);
  assert.equal(localMinute(summer, TZ), 660, "BST is an hour ahead");
  assert.equal(fmtClock(summer, TZ), "11:00");
  assert.equal(localMinute(summer, "UTC"), 600);
  assert.deepEqual(localStamp(summer, TZ), { key: "2030-07-16", minute: 660 });
});

test("today and tomorrow across a month end and across the clock change", () => {
  assert.equal(localDateKey(Date.parse("2030-01-31T23:30:00Z"), TZ), "2030-01-31");
  assert.equal(tomorrowKey(Date.parse("2030-01-31T23:30:00Z"), TZ), "2030-02-01");
  assert.equal(tomorrowKey(Date.parse("2030-03-30T23:30:00Z"), TZ), "2030-03-31");
  // 23:30 GMT on 31 March is already 00:30 BST on 1 April
  assert.equal(localDateKey(Date.parse("2030-03-31T23:30:00Z"), TZ), "2030-04-01");
  assert.equal(localMinute(Date.parse("2030-03-31T01:30:00Z"), TZ), 150, "02:30 BST on the day the clocks go forward");
  assert.equal(dayLabel("2030-01-16"), "Wed 16 Jan");
  assert.equal(isValidTimeZone("Europe/London"), true);
  assert.equal(isValidTimeZone("Mars/Olympus"), false);
});

test("local stamps parse strictly, and a stamp without a real time is no stamp", () => {
  assert.deepEqual(parseLocalStamp("2030-01-16 12:00:00"), { key: "2030-01-16", minute: 720 });
  assert.deepEqual(parseLocalStamp("2030-01-16T05:30"), { key: "2030-01-16", minute: 330 });
  for (const bad of ["2030-01-16 24:00:00", "2030-01-16 12:60:00", "16/01/2030 12:00", "", null, undefined, "unknown", "2030-01-16"]) assert.equal(parseLocalStamp(bad as string), null, String(bad));
  assert.equal(absMinute("2030-01-16", 90), (dayNumber("2030-01-16") as number) * 1440 + 90);
  assert.equal(absMinute("nope", 1), null);
  assert.equal(hhmm(0), "00:00");
  assert.equal(hhmm(1439), "23:59");
});
