import { test } from "node:test";
import assert from "node:assert/strict";
import { parseAutoInputs } from "../src/model/autoInputs.ts";
import type { AutoInputsOk } from "../src/model/autoInputs.ts";
import { alignWithSentence, computeEta, etaCurrent, sentenceFinish } from "../src/model/gentleEta.ts";
import { pyRound } from "../src/model/time.ts";
import { TZ, autoInputs } from "./support/fixtures.ts";
import type { Auto } from "./support/fixtures.ts";

// A port of the package's sentence (home-assistant/packages/ecco_gentle_charge.yaml, sensor.ecco_gentle_auto_status), written independently of
// the card's own time code: it formats time with toISOString (the test zone is UTC, as London is in December), so the card's Intl formatting
// and the template's strftime meet in the middle.
function oracle(ai: AutoInputsOk, current: number, nowMs: number): { onTrack: boolean; eta: string; reach: number; end: string; sentence: string } {
  const rate = current * ai.wpa * ai.eff;
  const hhmm = (ms: number): string => new Date(ms).toISOString().slice(11, 16);
  const end = hhmm(ai.endS * 1000);
  const eta = ai.whneed > 0 && rate > 0 ? hhmm(nowMs + (ai.whneed / rate) * 3600 * 1000) : end;
  const onTrack = ai.whneed > 0 && rate > 0 && (rate * ai.lendS) / 3600 >= ai.whneed;
  const reach = ai.whneed > 0 && rate > 0 ? pyRound(Math.min(ai.soc + (((rate * ai.lendS) / 3600) / ai.whneed) * (ai.tgt - ai.soc), ai.tgt)) : ai.tgt;
  const sentence = onTrack
    ? `Charging at ${current} A (Auto), on track to reach ${ai.tgt}% by ${eta}.`
    : `Charging at ${current} A (Auto); at this rate it will reach about ${reach}% by ${end}, not ${ai.tgt}%.`;
  return { onTrack, eta, reach, end, sentence };
}

interface Fx {
  name: string;
  a: Auto;
  current: number;
  now: string;
}

// twelve fixtures: on track and not, several currents and times, a half-way reach, a 100 % target, second offsets either side of a minute
const FIXTURES: Fx[] = [
  { name: "60 A, 3.5 kWh, 02:10", a: { whneed: 3500 }, current: 60, now: "2026-12-14T02:10:00Z" },
  { name: "60 A, seconds into the minute", a: { whneed: 3500 }, current: 60, now: "2026-12-14T02:10:41Z" },
  { name: "120 A, 6 kWh", a: { whneed: 6000, soc: 40.2, tgt: 80 }, current: 120, now: "2026-12-14T01:15:20Z" },
  { name: "35 A, 4.5 kWh, not in time", a: { whneed: 4500, soc: 50, tgt: 85, lendS: 10_800 }, current: 35, now: "2026-12-14T02:30:00Z" },
  { name: "5 A, the gentlest", a: { whneed: 800, soc: 76, tgt: 80, lendS: 20_000 }, current: 5, now: "2026-12-14T00:45:30Z" },
  { name: "185 A, tiny need", a: { whneed: 120, soc: 79, tgt: 80 }, current: 185, now: "2026-12-14T04:59:59Z" },
  { name: "100 % target, 90 A", a: { whneed: 5200, soc: 62.1, tgt: 100, lendS: 14_000 }, current: 90, now: "2026-12-14T01:00:10Z" },
  { name: "not in time, half rounds to even", a: { whneed: 1000, soc: 70, tgt: 80, lendS: 3600 }, current: 5, now: "2026-12-14T04:30:00Z" },
  { name: "exactly on the limit", a: { whneed: 2889, soc: 70, tgt: 80, lendS: 3600 }, current: 60, now: "2026-12-14T04:30:00Z" },
  { name: "55 A, 2.4 kWh", a: { whneed: 2400, soc: 65.5, tgt: 80 }, current: 55, now: "2026-12-14T03:03:03Z" },
  { name: "over midnight clock edge", a: { whneed: 3000, soc: 60, tgt: 80, endS: Date.parse("2026-12-14T00:20:00Z") / 1000, lendS: 4_800 }, current: 80, now: "2026-12-13T23:59:30Z" },
  { name: "150 A, 8 kWh", a: { whneed: 8000, soc: 20, tgt: 80, lendS: 17_000 }, current: 150, now: "2026-12-14T00:31:00Z" },
];

for (const fx of FIXTURES) {
  test(`ETA equals the package sentence to the minute: ${fx.name}`, () => {
    const parsed = parseAutoInputs(autoInputs(fx.a));
    assert.equal(parsed.ok, true);
    if (!parsed.ok) return;
    const nowMs = Date.parse(fx.now);
    const want = oracle(parsed, fx.current, nowMs);
    const got = computeEta({ ai: parsed, leaseActive: true, commandedA: fx.current, requestA: null, nowMs, tz: TZ });
    if (want.onTrack) {
      assert.equal(got.kind, "on_track");
      if (got.kind !== "on_track") return;
      assert.equal(got.hm, want.eta, "the time on screen is the time in the sentence");
      assert.equal(sentenceFinish(want.sentence), want.eta, "the sentence parser reads the time the template wrote");
      const al = alignWithSentence(got, want.sentence);
      assert.equal(al.hm, want.eta);
      assert.equal(al.agrees, true);
    } else {
      assert.equal(got.kind, "short");
      if (got.kind !== "short") return;
      assert.equal(got.reachPct, want.reach, "the reach is rounded the way Python rounds");
      assert.equal(got.endHm, want.end);
      assert.equal(got.targetPct, parsed.tgt);
      assert.match(want.sentence, new RegExp(`about ${want.reach}% by ${want.end}, not ${parsed.tgt}%`));
    }
  });
}

test("a reach of exactly 76.5 % reads 76 (Python rounds half to even; Math.round would say 77)", () => {
  // 5 A x 50 W x 1.0 = 250 W for 3600 s is 250 Wh; 500 Wh are needed; so half of the 13 points are reached: 70 + 6.5 = 76.5
  const a = parseAutoInputs(autoInputs({ whneed: 500, soc: 70, tgt: 83, lendS: 3600, wpa: 50, eff: 1 }));
  assert.equal(a.ok, true);
  if (!a.ok) return;
  const got = computeEta({ ai: a, leaseActive: true, commandedA: 5, requestA: null, nowMs: Date.parse("2026-12-14T02:00:00Z"), tz: TZ });
  assert.equal(got.kind, "short");
  if (got.kind !== "short") return;
  assert.equal(got.reachPct, 76);
  assert.equal(Math.round(76.5), 77, "the trap this test guards");
});

test("the current is the commanded one while a session is open, else the request; unreadable is never zero", () => {
  assert.equal(etaCurrent(true, 60, 90), 60);
  assert.equal(etaCurrent(false, 60, 90), 90);
  assert.equal(etaCurrent(null, 60, 90), 90, "an unreadable flag is not read as open");
  assert.equal(etaCurrent(true, 0, 90), 90, "a commanded current below 5 A is not a current");
  assert.equal(etaCurrent(true, null, null), null);
  assert.equal(etaCurrent(false, 60, null), null);
  assert.equal(etaCurrent(false, null, 3), null);
});

test("no inputs, no current, target reached and window over give no time, with a reason", () => {
  const ok = parseAutoInputs(autoInputs());
  assert.equal(ok.ok, true);
  if (!ok.ok) return;
  const now = Date.parse("2026-12-14T02:10:00Z");
  assert.deepEqual(computeEta({ ai: null, leaseActive: true, commandedA: 60, requestA: 60, nowMs: now, tz: TZ }), { kind: "none", reason: "no_inputs" });
  assert.deepEqual(computeEta({ ai: ok, leaseActive: false, commandedA: null, requestA: null, nowMs: now, tz: TZ }), { kind: "none", reason: "no_current" });
  const done = parseAutoInputs(autoInputs({ done: 1 }));
  const over = parseAutoInputs(autoInputs({ over: 1 }));
  if (done.ok) assert.deepEqual(computeEta({ ai: done, leaseActive: true, commandedA: 60, requestA: 60, nowMs: now, tz: TZ }), { kind: "none", reason: "target_reached" });
  if (over.ok) assert.deepEqual(computeEta({ ai: over, leaseActive: true, commandedA: 60, requestA: 60, nowMs: now, tz: TZ }), { kind: "none", reason: "window_over" });
  const zero = parseAutoInputs(autoInputs({ whneed: 0 }));
  if (zero.ok) assert.deepEqual(computeEta({ ai: zero, leaseActive: true, commandedA: 60, requestA: 60, nowMs: now, tz: TZ }), { kind: "none", reason: "nothing_to_add" });
});

test("the figure takes the sentence's time when the two differ by one minute, and keeps its own (disagreeing) beyond that", () => {
  const ok = parseAutoInputs(autoInputs({ whneed: 3500 }));
  assert.equal(ok.ok, true);
  if (!ok.ok) return;
  const got = computeEta({ ai: ok, leaseActive: true, commandedA: 60, requestA: null, nowMs: Date.parse("2026-12-14T02:10:00Z"), tz: TZ });
  assert.equal(got.kind, "on_track");
  if (got.kind !== "on_track") return;
  assert.equal(got.hm, "03:22");
  assert.deepEqual(alignWithSentence(got, "Charging at 60 A (Auto), on track to reach 80% by 03:21."), { hm: "03:21", agrees: true });
  assert.deepEqual(alignWithSentence(got, "Charging at 60 A (Auto), on track to reach 80 % by 03:23."), { hm: "03:23", agrees: true });
  assert.deepEqual(alignWithSentence(got, "Charging at 60 A (Auto), on track to reach 80% by 03:30."), { hm: "03:22", agrees: false });
  assert.deepEqual(alignWithSentence(got, "Reduced to 40 A because the house is using more power."), { hm: "03:22", agrees: null });
  assert.deepEqual(alignWithSentence(got, null), { hm: "03:22", agrees: null });
});
