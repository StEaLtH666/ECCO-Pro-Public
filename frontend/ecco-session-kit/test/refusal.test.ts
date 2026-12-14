import { test } from "node:test";
import assert from "node:assert/strict";
import { REFUSALS, REFUSAL_UNKNOWN } from "../src/copy.ts";
import { ANSWER_WAIT_MS, AttemptTracker, REFUSAL_CODES, parseRequestAck, parseScriptRefusal, refusalSentence } from "../src/refusal.ts";

// the twelve rows of UI_SPEC 5.1.5, word for word
const DECK: Record<string, string> = {
  R_START_RECOVERY_REQUIRED: "Not started: a recovery is open. Clear it on the Geek dashboard first.",
  R_START_SKIP_TONIGHT: "Not started: Skip tonight is on.",
  R_START_OVERRIDE_ACTIVE: "Not started: Hold battery or Prepare for power cut is on.",
  R_START_PROFILE_NOT_VALID: "Not started: there is no valid saved profile. Review and save it on the Geek dashboard.",
  R_START_PROFILE_MISMATCH: "Not started: the inverter no longer matches the saved profile (Gentle only).",
  R_START_SUPERVISION_NOT_STABLE: "Not started: the Home Assistant link is not steady yet.",
  R_START_CT_UNTRUSTED: "Not started: the grid measurement is not trusted.",
  R_START_NO_HEADROOM: "Not started: there is not enough spare grid import room right now.",
  R_START_OTHER_LATCH: "Not started: another operation is waiting to be put back.",
  R_DUMP_START_CLOCK_MARGIN: "Not started: a cheap-rate charging slot starts within 5 minutes.",
  R_RAISE_NO_HEADROOM: "Held: not enough spare import room to raise the current safely. Nothing was changed.",
  R_F4_LATCHED: "Not changed: a recovery is open.",
};

test("twelve reason names map to the deck's sentences, and any other name to the honest fallback", () => {
  assert.equal(REFUSAL_CODES.length, 12);
  assert.deepEqual({ ...REFUSALS }, DECK);
  for (const [code, text] of Object.entries(DECK)) assert.equal(refusalSentence(code), text, code);
  assert.equal(REFUSAL_UNKNOWN, "Not started: refused, retry later. Tell the owner if it persists.");
  for (const bad of ["R_SOMETHING_NEW", "", null, undefined, "constructor", "__proto__", "toString"]) assert.equal(refusalSentence(bad as string), REFUSAL_UNKNOWN, String(bad));
});

test("the dongle's acknowledgement line is parsed strictly", () => {
  assert.deepEqual(parseRequestAck("seq=0;feat=DUMP;res=REFUSED;rc=R_START_SKIP_TONIGHT;up=123"), { seq: 0, feat: "DUMP", res: "REFUSED", rc: "R_START_SKIP_TONIGHT", up: 123 });
  assert.deepEqual(parseRequestAck(" feat=FREE_POWER ; res=ACCEPTED ; rc=NONE "), { seq: null, feat: "FREE_POWER", res: "ACCEPTED", rc: "NONE", up: null });
  for (const bad of ["", "REFUSED", "feat=DUMP;res=REFUSED", "feat=;res=REFUSED;rc=x", "x;y", null, undefined, "unknown", "unavailable"]) assert.equal(parseRequestAck(bad as string), null, String(bad));
});

test("a script refusal is read from 'REFUSED CODE - text' only", () => {
  assert.equal(parseScriptRefusal("REFUSED STOP_SOC_BELOW_RESERVE - The staged Stop SOC is below"), "STOP_SOC_BELOW_RESERVE");
  assert.equal(parseScriptRefusal("STARTED hold_battery until 2026-12-13 07:00."), null);
  assert.equal(parseScriptRefusal("CANCELLED hold_battery."), null);
  assert.equal(parseScriptRefusal(undefined), null);
});

const ACK_OLD = "seq=1;feat=DUMP;res=REFUSED;rc=R_START_CT_UNTRUSTED;up=10";

test("yesterday's refusal is never shown: only a CHANGE after this page's Start counts", () => {
  const t = new AttemptTracker("dump");
  assert.equal(t.result(ACK_OLD, null, 0).phase, "none", "no Start sent, no claim");
  t.begin(ACK_OLD, null, 1000);
  assert.equal(t.result(ACK_OLD, null, 2000).phase, "waiting");
  const now = "seq=2;feat=DUMP;res=REFUSED;rc=R_START_SKIP_TONIGHT;up=20";
  const r = t.result(now, null, 3000);
  assert.equal(r.phase, "refused");
  assert.equal(r.code, "R_START_SKIP_TONIGHT");
  assert.equal(r.text, "Not started: Skip tonight is on.");
  assert.equal(r.source, "dongle");
});

test("an answer about another feature is not this feature's", () => {
  const t = new AttemptTracker("dump");
  t.begin(ACK_OLD, null, 0);
  assert.equal(t.result("seq=3;feat=GENTLE;res=REFUSED;rc=R_START_SKIP_TONIGHT;up=5", null, 1).phase, "waiting");
  assert.equal(t.result("seq=3;feat=FREE_POWER;res=REFUSED;rc=R_START_SKIP_TONIGHT;up=5", null, 1).phase, "waiting");
  const fp = new AttemptTracker("free_power");
  fp.begin(ACK_OLD, null, 0);
  assert.equal(fp.result("seq=3;feat=FREE_POWER;res=REFUSED;rc=R_START_OTHER_LATCH;up=5", null, 1).text, "Not started: another operation is waiting to be put back.");
});

test("an accepted start is accepted, an unknown reason name reads as the fallback, and a silent dongle is 'no answer' after 30 seconds", () => {
  const t = new AttemptTracker("free_power");
  t.begin(null, null, 0);
  assert.equal(t.result("seq=4;feat=FREE_POWER;res=ACCEPTED;rc=NONE;up=1", null, 5).phase, "accepted");
  const u = new AttemptTracker("dump");
  u.begin(null, null, 0);
  const unknown = u.result("seq=5;feat=DUMP;res=REFUSED;rc=R_NEW_ONE;up=1", null, 5);
  assert.equal(unknown.text, REFUSAL_UNKNOWN);
  const quiet = new AttemptTracker("dump");
  quiet.begin(ACK_OLD, null, 0);
  assert.equal(quiet.result(ACK_OLD, null, ANSWER_WAIT_MS).phase, "waiting");
  assert.equal(quiet.result(ACK_OLD, null, ANSWER_WAIT_MS + 1).phase, "no_answer");
});

test("the guarded script's own refusal counts, through the card's table; an unmapped code is the fallback; reset forgets", () => {
  const t = new AttemptTracker("dump", (c) => (c === "STOP_SOC_BELOW_RESERVE" ? "Not started: the stop level is below your reserve." : null));
  t.begin(null, "CANCELLED hold_battery.", 0);
  assert.equal(t.result(null, "REFUSED STOP_SOC_BELOW_RESERVE - low", 1).text, "Not started: the stop level is below your reserve.");
  assert.equal(t.result(null, "REFUSED SOMETHING_ELSE - x", 1).text, REFUSAL_UNKNOWN);
  assert.equal(t.result(null, "REFUSED STOP_SOC_BELOW_RESERVE - low", 1).source, "script");
  t.reset();
  assert.equal(t.pending, false);
  assert.equal(t.result(null, "REFUSED STOP_SOC_BELOW_RESERVE - low", 2).phase, "none");
});
