import test from "node:test";
import assert from "node:assert/strict";
import {
  KINDS,
  KIND_LABEL,
  estimate,
  fmtDuration,
  fmtKw,
  fmtPct,
  fmtPence,
  fmtPounds,
  fmtRange,
  fmtTime,
  kind,
  known,
  notAvailable,
  stale,
} from "../src/honest.ts";
import type { Figure } from "../src/honest.ts";
import { productionViolations } from "../src/wording.ts";

const BAD_NUMBERS = [null, undefined, Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY, "12" as never, {} as never, [] as never, true as never];

test("kind labels are the five plain words of UI_SPEC 2.6; only an estimate is marked on the number itself", () => {
  assert.deepEqual([...KINDS], ["measured", "reported", "setting", "estimate", "forecast"]);
  assert.deepEqual(KINDS.map((k) => kind(k).label), ["Measured", "Reported", "Setting", "Estimate", "Forecast"]);
  assert.deepEqual(KINDS.map((k) => kind(k).valueState), ["known", "known", "known", "estimate", "known"]);
  assert.equal(KIND_LABEL.estimate, "Estimate");
  assert.throws(() => kind("guess" as never), RangeError);
  assert.throws(() => kind("__proto__" as never), RangeError);
});

test("fmtKw: kW to one decimal from 1,000 W, whole watts below, rounding across the boundary, signs kept", () => {
  const cases: Array<[number, string, string]> = [
    [0, "0", "W"],
    [850, "850", "W"],
    [999.4, "999", "W"],
    [999.6, "1.0", "kW"],
    [1000, "1.0", "kW"],
    [1049, "1.0", "kW"],
    [1050, "1.1", "kW"],
    [3000, "3.0", "kW"],
    [6412, "6.4", "kW"],
    [11000, "11.0", "kW"],
    [-3000, "-3.0", "kW"],
    [-850, "-850", "W"],
    [-0.2, "0", "W"],
  ];
  for (const [w, n, unit] of cases) {
    const f = fmtKw(w);
    assert.equal(f.n, n, `${w}`);
    assert.equal(f.unit, unit, `${w}`);
    assert.equal(f.state, "known");
    assert.equal(f.text, `${n} ${unit}`);
    assert.equal(f.hasValue, true);
  }
  assert.equal(fmtKw(-3000, { abs: true }).n, "3.0");
  assert.equal(fmtKw(-0.4, { abs: true }).n, "0");
});

test("fmtPct: a space before the sign, whole numbers by default, digits on request, out-of-range is not a number", () => {
  assert.equal(fmtPct(80).text, "80 %");
  assert.equal(fmtPct(80).n, "80");
  assert.equal(fmtPct(80).unit, "%");
  assert.equal(fmtPct(57.4).n, "57");
  assert.equal(fmtPct(57.46, { digits: 1 }).n, "57.5");
  assert.equal(fmtPct(0).n, "0");
  assert.equal(fmtPct(100).n, "100");
  for (const p of [-1, 100.5, 250]) {
    const f = fmtPct(p);
    assert.equal(f.hasValue, false, String(p));
    assert.equal(f.reason, "the reading is out of range");
  }
  assert.equal(fmtPct(120, { max: 150 }).n, "120");
});

test("fmtTime: 24 hour clock in the given zone, GMT and BST, midnight is 00:00 never 24:00", () => {
  const z = "Europe/London";
  assert.equal(fmtTime(Date.UTC(2026, 11, 14, 0, 30), z).n, "00:30", "winter: GMT");
  assert.equal(fmtTime(Date.UTC(2026, 6, 1, 23, 30), z).n, "00:30", "summer: BST (UTC+1)");
  assert.equal(fmtTime(Date.UTC(2026, 6, 1, 23, 0), z).n, "00:00");
  assert.equal(fmtTime(Date.UTC(2026, 11, 14, 17, 5), z).n, "17:05");
  assert.equal(fmtTime(Date.UTC(2026, 11, 14, 5, 30), "UTC").text, "05:30");
  assert.equal(fmtTime(Date.UTC(2026, 11, 14, 5, 30), "Europe/London").unit, "");
});

test("fmtTime with an unknown zone is not a time (never the browser's zone by accident)", () => {
  const f = fmtTime(Date.UTC(2026, 11, 14, 5, 30), "Not/AZone");
  assert.equal(f.hasValue, false);
  assert.equal(f.reason, "the time zone is not known");
});

test("fmtRange: both ends or nothing", () => {
  const a = Date.UTC(2026, 11, 14, 0, 30);
  const b = Date.UTC(2026, 11, 14, 5, 30);
  assert.equal(fmtRange(a, b, "Europe/London").text, "00:30 to 05:30");
  assert.equal(fmtRange(a, null, "Europe/London").hasValue, false);
  assert.equal(fmtRange(undefined, b, "Europe/London").hasValue, false);
});

test("fmtDuration, fmtPounds, fmtPence", () => {
  assert.equal(fmtDuration(0).text, "0 min");
  assert.equal(fmtDuration(45).text, "45 min");
  assert.equal(fmtDuration(59.6).text, "1 h");
  assert.equal(fmtDuration(90).text, "1 h 30 min");
  assert.equal(fmtDuration(120).text, "2 h");
  assert.equal(fmtDuration(-1).hasValue, false);
  assert.equal(fmtPounds(0.434).text, "GBP 0.43");
  assert.equal(fmtPounds(12).text, "GBP 12.00");
  assert.equal(fmtPounds(-1).hasValue, false);
  assert.equal(fmtPence(12.345).text, "12.35p");
  assert.equal(fmtPence(7).text, "7.00p");
  assert.equal(fmtPence(-0.1).hasValue, false);
});

test("an unreadable input never prints a digit, for every formatter and every kind of bad number (UI_SPEC I8)", () => {
  const formatters: Array<[string, (v: never) => Figure]> = [
    ["fmtKw", (v) => fmtKw(v)],
    ["fmtPct", (v) => fmtPct(v)],
    ["fmtTime", (v) => fmtTime(v, "Europe/London")],
    ["fmtDuration", (v) => fmtDuration(v)],
    ["fmtPounds", (v) => fmtPounds(v)],
    ["fmtPence", (v) => fmtPence(v)],
  ];
  for (const [name, fmt] of formatters) {
    for (const bad of BAD_NUMBERS) {
      const f = fmt(bad as never);
      assert.equal(f.hasValue, false, `${name}(${String(bad)})`);
      assert.ok(!/\d/.test(f.n), `${name}(${String(bad)}) prints no digit: ${f.n}`);
      assert.ok(f.reason.length > 0, `${name} says why`);
      assert.ok(f.state === "unavailable" || f.state === "unknown");
    }
  }
  assert.equal(fmtRange(null, null, "UTC").hasValue, false);
});

test("notAvailable: figure size words and the reason; dashes and the unknown state on request; never a digit; reason cleaned and bounded", () => {
  const f = notAvailable("no battery reading");
  assert.deepEqual({ ...f }, { n: "Not available", unit: "", state: "unavailable", reason: "no battery reading", text: "Not available: no battery reading", hasValue: false });
  const d = notAvailable("sensor says unknown", { dashes: true, state: "unknown" });
  assert.equal(d.n, "--");
  assert.equal(d.state, "unknown");
  assert.equal(notAvailable("").reason, "no reading available");
  assert.equal(notAvailable("   ").reason, "no reading available");
  assert.equal(notAvailable("caf\u00e9\nline").reason, "caf line");
  assert.ok(notAvailable("x".repeat(500)).text.length <= 200);
});

test("estimate: a known number becomes an estimate (about, state estimate); nothing stays nothing; an estimate of an estimate is the same", () => {
  const e = estimate(fmtKw(3000));
  assert.equal(e.state, "estimate");
  assert.equal(e.text, "about 3.0 kW");
  assert.equal(e.n, "3.0");
  assert.equal(e.unit, "kW");
  assert.deepEqual({ ...estimate(e) }, { ...e });
  const na = notAvailable("no reading");
  assert.equal(estimate(na), na);
});

test("stale: with a last-reading time the number stays, grey, labelled; without one it is not shown at all", () => {
  const s = stale(fmtPct(57), "12:04");
  assert.equal(s.state, "stale");
  assert.equal(s.text, "57 % (last reading 12:04)");
  assert.equal(s.hasValue, true);
  for (const none of [null, undefined, "", "   \n"]) {
    const g = stale(fmtPct(57), none);
    assert.equal(g.hasValue, false);
    assert.equal(g.n, "--");
    assert.ok(!/\d/.test(g.n));
  }
  const na = notAvailable("x");
  assert.equal(stale(na, "12:04"), na);
});

test("known() is a plain fact: no marker, no reason", () => {
  assert.deepEqual({ ...known("3.0", "kW") }, { n: "3.0", unit: "kW", state: "known", reason: "", text: "3.0 kW", hasValue: true });
  assert.equal(known("00:30").text, "00:30");
});

test("every string a formatter produces is Production-clean (ASCII, no forbidden word, no 80% without a space)", () => {
  const all: Figure[] = [fmtKw(850), fmtKw(6412), fmtPct(80), fmtTime(Date.UTC(2026, 11, 14, 5, 30), "UTC"), fmtDuration(90), fmtPounds(1.2), fmtPence(12), notAvailable("no reading"), estimate(fmtKw(3000)), stale(fmtPct(50), "12:04")];
  for (const f of all) assert.deepEqual(productionViolations(f.text), [], f.text);
});
