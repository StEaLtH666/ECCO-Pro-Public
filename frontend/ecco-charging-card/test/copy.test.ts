import { test } from "node:test";
import assert from "node:assert/strict";
import { violations } from "./support/lint.ts";
import { isPlainAscii } from "../../ecco-design/src/text.ts";
import {
  BASIS_WORDS, BINDING_WORDS, BLOCKER_UNKNOWN, BLOCKER_WORDS, COPY, F, INHIBIT_PHRASE, INHIBIT_UNKNOWN, INHIBIT_WORDS, OVERRIDE_DETAIL, OVERRIDE_NAME, REASON_CLAUSES, REFUSAL_UNKNOWN, REFUSAL_WORDS, T,
} from "../src/copy.ts";
import { stripTables } from "../src/model/stripFloor.ts";

/** lintCopy of the design package over a copy object, with this lane's one allowance (see support/lint.ts). */
function lintAll(copy: unknown, path: string): string[] {
  const lines: string[] = [];
  const walk = (v: unknown, p: string): void => {
    if (typeof v === "string") for (const x of violations(v)) lines.push(`${p}: ${x.rule}: ${x.match}`);
    else if (Array.isArray(v)) v.forEach((e, i) => walk(e, `${p}[${i}]`));
    else if (v && typeof v === "object") for (const [k, e] of Object.entries(v as Record<string, unknown>)) walk(e, `${p}.${k}`);
  };
  walk(copy, path);
  return lines;
}

test("the static copy has no word Production forbids, is plain ASCII, and is at most 200 characters", () => {
  assert.deepEqual(lintAll(COPY, "COPY"), []);
  for (const [name, table] of Object.entries({ BLOCKER_WORDS, INHIBIT_WORDS, INHIBIT_PHRASE, OVERRIDE_DETAIL, OVERRIDE_NAME, BASIS_WORDS, REFUSAL_WORDS, BINDING_WORDS, REASON_CLAUSES })) {
    assert.deepEqual(lintAll(table, name), [], name);
  }
  for (const s of [BLOCKER_UNKNOWN, INHIBIT_UNKNOWN, REFUSAL_UNKNOWN]) assert.deepEqual(violations(s), [], s);
});

test("the copy functions, called with sample values, give clean Production text", () => {
  const strings: string[] = [];
  const add = (...s: string[]): number => strings.push(...s);
  add(T.plannedHeadline(80, "05:30"), T.plannedAttendedHeadline, T.plannedAttendedDetail(80, "05:30", "00:30 to 05:30"), T.plannedDetail("00:30 to 05:30", "your configured target", "About 30 A, chosen by ECCO (Auto)."));
  add(T.notReadyHeadline, T.notReadyDetail([]), T.notReadyDetail(["a"]), T.notReadyDetail(["a", "b"]), T.notReadyDetail(["a", "b", "c", "d"]));
  add(T.chargingHeadline(57, 80), T.chargingHeadline(null, 80), T.chargingHeadline(null, null), T.chargingDetailFallback(60, "Auto"), T.chargingDetailFallback(null, null));
  add(T.noChargeHeadline, T.noChargeDetail("120 W going in"), T.noChargeDetail(null), T.reducedHeadline(40), T.reducedHeadline(null), T.reducedDetail);
  add(T.heldHeadline(T.heldUntil.recovery), T.heldHeadline(T.heldUntil.link), T.heldHeadline(T.heldUntil.override), T.heldHeadline(T.heldUntil.generic), T.heldDetail);
  add(T.endingHeadline, T.endingDetailFallback, T.stoppingHeadline, T.stoppingDetail, T.reachedHeadline(80), T.reachedDetail, T.overHeadline("05:30", 64), T.overHeadline("05:30", null));
  add(T.skippedHeadline, T.skippedDetail, T.heldOffHeadline("Hold battery"), T.heldOffTail, T.stoppedHeadline("a recovery is open"), T.stoppedDetail, T.latchUnreadableDetail);
  add(T.faultHeadline, T.faultDetail.unconfirmed, T.faultDetail.needsOwner, T.faultDetail.untrusted, T.faultDetail.inverterLink, T.tickOverdue);
  add(T.offHeadline, T.offDetail, T.noPlanHeadline, T.noPlanDetail, T.zeroTargetDetail, T.unknownHeadline, T.unknownDetail, T.tonightCharging(80), T.tonightPlanned(80, "05:30"), T.manualFinish("06:00"));
  add(F.chipCurrent(60, true), F.chipCurrent(60, false), F.chipCurrentNext(60, true), F.chipCurrentNone, F.chipPoints(23, "3.5"), F.chipPoints(23, null), F.chipWindow("00:30", "05:30"), F.chipOpens("2 h 50 min"), F.chipAdvice(85));
  add(F.predicted(76), F.pointsToGo(23), F.reachSub(76, "05:30", 80), F.finishLine("05:30"), F.railNow("02:10"), F.railEst("03:22"), F.railFinishBy("05:30"), F.railAim("05:15"), F.railOpens("2 h 50 min"));
  add(F.meterValue("4.4", "11"), F.meterValueW("850", "11"), F.tonightSummary("00:30 to 05:30", 80, 60, "Auto", COPY.master.ready), F.tonightSummary(null, null, null, null, COPY.master.notReady), F.goalAria("57 %", "80 %", "76 %"), F.goalAria(null, null, null));
  add(F.assumptions(53.5, 0.9), F.askingLimited(60), F.askingGentlest(5), F.askingLowest(60, "05:15"), F.windowAim("00:30 to 05:30", "05:15"), F.houseAllowance("1.4"), F.intelLimited("x"), F.intelClause("the target"));
  for (const s of strings) {
    assert.equal(isPlainAscii(s), true, s);
    assert.ok(s.length <= 200, `${s.length}: ${s}`);
    assert.deepEqual(violations(s), [], s);
  }
  assert.ok(strings.length > 80);
});

test("the card's word tables carry every key of the strip's own closed lists (a new token there fails here)", () => {
  const t = stripTables();
  for (const k of t.blockers) assert.ok(k in BLOCKER_WORDS, `blocker ${k}`);
  for (const k of t.inhibits) assert.ok(k in INHIBIT_WORDS, `inhibit ${k}`);
  for (const k of t.basis) assert.ok(k in BASIS_WORDS, `basis ${k}`);
});

test("the dongle's refusal words are the twelve of the deck, each plain ASCII with no code in it", () => {
  assert.equal(Object.keys(REFUSAL_WORDS).length, 12);
  for (const [k, v] of Object.entries(REFUSAL_WORDS)) assert.doesNotMatch(v, /R_[A-Z]|\(\d+\)/, k);
  assert.equal(REFUSAL_WORDS["R_START_NO_HEADROOM"], "Not started: there is not enough spare grid import room right now.");
  assert.equal(REFUSAL_UNKNOWN, "Not started: refused, retry later. Tell the owner if it persists.");
});

test("what the card says about the reserve, the dongle's protection and the 11 kW limit never overstates", () => {
  const all = JSON.stringify([COPY, BLOCKER_WORDS, INHIBIT_WORDS, OVERRIDE_DETAIL, REFUSAL_WORDS, T, F]);
  assert.match(COPY.meter.note, /^The limit is never raised\./);
  assert.match(INHIBIT_WORDS["PREPARE_POWER_CUT"] ?? "", /This is not a guaranteed backup\./);
  // "guarantee" appears only to deny one ("not a guaranteed backup"): the dongle is never said to guarantee that export or charging stops
  assert.doesNotMatch(all, /(?<!not a )(?<!not )guarantee/i);
});

test("no text advises the owner to end, restore, force, accept or arm anything", () => {
  const strings: string[] = [];
  const walk = (v: unknown): void => {
    if (typeof v === "string") strings.push(v);
    else if (v && typeof v === "object") Object.values(v as Record<string, unknown>).forEach(walk);
  };
  walk(COPY);
  walk(BLOCKER_WORDS);
  walk(INHIBIT_WORDS);
  walk(OVERRIDE_DETAIL);
  walk(REFUSAL_WORDS);
  for (const s of strings) assert.doesNotMatch(s, /\b(END|RESTORE|ACCEPT|FORCE|ARM RECOVERY|Force|Accept|Arm Recovery|Force Restore)\b/, s);
});
