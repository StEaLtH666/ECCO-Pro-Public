// The Overrides panel's model: what is offered, what each override says, the data-driven Start-button statement (UI_SPEC 5.1.6, five rows) and the
// script answers in plain words. The models of the Energy Actions card decide the offer; these tests pin that this card puts it in Production words
// and changes only what UI_SPEC 3.5 says (Skip tonight is never started here).
import { test } from "node:test";
import assert from "node:assert/strict";
import { productionViolations } from "../../ecco-design/src/wording.ts";
import { START_SENTENCE } from "../src/copy.ts";
import * as copy from "../src/copy.ts";
import { buildOverridesPanel, offsetWestMin, plainAnswer } from "../src/model/overrides.ts";
import { KIND_TOKEN, SYNC_AGE_MAX_S, r1Ok, readStartFacts, startSentence } from "../src/model/startSentence.ts";
import type { StartFacts } from "../src/model/startSentence.ts";
import { AGE, CFG, CONTRACT, HOLD, INHIBIT, LAST_RESULT, MIN, NOW_MS, SYNC, TZ, calm, running, withStates } from "./support/fixtures.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";

const panel = (s: StatesLike, o: { answerBefore?: string | null } = {}) => buildOverridesPanel({ cfg: CFG, states: s, nowMs: NOW_MS, timeZone: TZ, cancels: {}, answerBefore: o.answerBefore });
const kind = (p: ReturnType<typeof panel>, k: string) => p.kinds.find((x) => x.kind === k)!;

test("idle: three overrides, none on, chips for Hold battery and Prepare for power cut, none for Skip tonight", () => {
  const p = panel(calm());
  assert.equal(p.installed, true);
  assert.equal(p.summary, "No override is on.");
  assert.deepEqual(p.kinds.map((k) => k.label), ["Hold battery", "Skip tonight", "Prepare for power cut"]);
  assert.equal(p.running, 0);
  assert.equal(p.autoOpen, false);
  const hold = kind(p, "hold_battery");
  assert.deepEqual(hold.choices.map((c) => c.label).slice(0, 4), ["30 min", "1 h", "2 h", "4 h"]);
  assert.ok(hold.choices.some((c) => c.label === "until 07:00"), "the until-a-time choice");
  assert.equal(hold.choices.find((c) => c.isDefault)!.label, "4 h");
  assert.equal(hold.status, "Not on.");
  assert.equal(hold.cancel, null);
  const skip = kind(p, "skip_tonight");
  assert.deepEqual(skip.choices, [], "Skip tonight is started from the Gentle card, never here");
  assert.equal(skip.status, "Skip tonight is off. You can start it on the Gentle card.");
  const cut = kind(p, "prepare_power_cut");
  assert.ok(cut.choices.length > 3);
  assert.equal(cut.reserveLine, "Your reserve 5 %. Power cut target 80 %.");
  assert.equal(cut.choices.some((c) => c.id === "until"), false, "Prepare for power cut has no until-a-time choice");
});

test("the three one-liners: Hold battery and Skip tonight do not stop the battery; Prepare for power cut is not a guaranteed backup", () => {
  const p = panel(calm());
  assert.equal(kind(p, "hold_battery").oneLiner, "ECCO will not start an export or a Gentle charge. The battery still charges and discharges as normal.");
  assert.equal(kind(p, "skip_tonight").oneLiner, "ECCO will not start an export or a Gentle charge tonight. The inverter's own cheap-rate charging is not changed.");
  assert.equal(kind(p, "prepare_power_cut").oneLiner, "Raises the reserve ECCO plans with and holds back exports and Gentle charging. It does not charge the battery and is not a guaranteed backup.");
});

test("a running override shows its end and time left in the owner's zone, and a Cancel with the stored revision", () => {
  const hold = panel(running(calm(), "hold_battery", 30, 120));
  const k = kind(hold, "hold_battery");
  assert.equal(k.running, true);
  assert.equal(k.status, "Override on until 22:00 (2 h left).");
  assert.deepEqual(k.cancel, { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_plan_override_cancel", variables: { kind: "hold_battery", expected_revision: 12 } } });
  assert.equal(hold.summary, "Hold battery on.");
  assert.equal(hold.running, 1);
  assert.equal(hold.autoOpen, true);
  assert.equal(kind(hold, "skip_tonight").running, false);
  // another day: the day and the time
  const tomorrow = panel(running(calm(), "skip_tonight", 30, 600));
  assert.equal(kind(tomorrow, "skip_tonight").status, "Override on until Tue 17 Nov 06:00 (10 h left).");
  assert.equal(tomorrow.summary, "Skip tonight on.");
  assert.ok(kind(tomorrow, "skip_tonight").cancel, "Skip tonight has a Cancel while it is on");
  assert.deepEqual(kind(tomorrow, "skip_tonight").choices, [], "and still no Start here");
  const two = panel(running(running(calm(), "hold_battery", 5, 60), "prepare_power_cut", 5, 90, 80));
  assert.equal(two.summary, "Hold battery, Prepare for power cut on.");
});

test("Prepare for power cut while the battery is below the reserve it raised says so, in words", () => {
  const p = panel(running(calm([["sensor.ecco_battery_soc", "60"]]), "prepare_power_cut", 5, 90, 80));
  assert.equal(kind(p, "prepare_power_cut").belowReserve, "The battery is at 60 %, below the 80 % reserve this override raised. Nothing is charging.");
  assert.equal(panel(running(calm([["sensor.ecco_battery_soc", "90"]]), "prepare_power_cut", 5, 90, 80)).kinds[2]!.belowReserve, null);
});

test("an override whose record cannot be read is shown as on, with its Cancel (unknown is never off)", () => {
  const s = running(calm(), "hold_battery", 30, 120);
  const broken = withStates(s, [["input_datetime.ecco_plan_override_hold_battery_expires", "unavailable"], ["input_number.ecco_plan_override_hold_battery_expires_epoch", "unavailable"]]);
  const p = panel(broken);
  const k = kind(p, "hold_battery");
  assert.equal(k.running, true);
  assert.equal(k.status, "An override is on but its end time cannot be read.");
  assert.ok(k.cancel);
  assert.equal(p.unreadable, true);
  assert.equal(p.notice, "Overrides cannot be read, so ECCO will not start a charge or an export.");
});

test("readiness: why nothing can be started, in plain words, and no chips then", () => {
  const off = panel(withStates(calm(), [["input_boolean.ecco_plan_overrides_enabled", "off"]]));
  assert.equal(off.notice, "The override limits have not been confirmed, so no override can be started. Confirm them on the Geek dashboard.");
  assert.equal(off.kinds.every((k) => k.choices.length === 0), true);
  const unreadable = panel(withStates(calm(), [["input_boolean.ecco_plan_overrides_enabled", "unavailable"]]));
  assert.equal(unreadable.notice, "Overrides cannot be read, so ECCO will not start a charge or an export.");
  const noScripts = (() => {
    const s = calm();
    delete s["script.ecco_plan_override_start"];
    delete s["script.ecco_plan_override_cancel"];
    return panel(s);
  })();
  assert.equal(noScripts.notice, "Overrides are not installed here.");
  const oneScript = (() => {
    const s = calm();
    delete s["script.ecco_plan_override_cancel"];
    return panel(s);
  })();
  assert.equal(oneScript.notice, "Overrides are only partly installed, so they cannot be started or cancelled here.");
  const gaps = (() => {
    const s = calm();
    delete s["sensor.ecco_plan_effective_reserve"];
    return panel(s);
  })();
  assert.equal(gaps.notice, "Some override status cannot be read right now.");
  assert.equal(gaps.kinds[0]!.choices.length > 0, true, "chips stay when only a status sensor is missing");
  const noHold = (() => {
    const s = calm();
    delete s["sensor.ecco_plan_export_hold"];
    return panel(s);
  })();
  assert.equal(noHold.notice, "Overrides cannot be read, so ECCO will not start a charge or an export.", "the export hold is what the start gates read: without it ECCO starts nothing");
  assert.equal(noHold.unreadable, true);
  const none = (() => {
    const s: StatesLike = {};
    return panel(s);
  })();
  assert.equal(none.installed, false);
  assert.equal(none.summary, "Overrides are not installed here.");
  assert.equal(none.kinds.length, 0);
  for (const p of [off, unreadable, noScripts, oneScript, gaps, none]) if (p.notice) assert.deepEqual(productionViolations(p.notice), [], p.notice);
});

test("Prepare for power cut is not offered when its reserve does not raise yours, or when your reserve cannot be read", () => {
  const equal = panel(withStates(calm(), [["input_number.ecco_minimum_reserve_soc", "80", { min: 0, max: 80 }], ["sensor.ecco_plan_effective_reserve", "80"]]));
  const cut = kind(equal, "prepare_power_cut");
  assert.deepEqual(cut.choices, []);
  assert.equal(cut.notOffered, "Prepare for power cut is not offered: its reserve is not above your reserve.");
  const blind = panel(withStates(calm(), [["input_number.ecco_minimum_reserve_soc", "unavailable"]]));
  assert.equal(kind(blind, "prepare_power_cut").notOffered, "Prepare for power cut is not offered: your reserve cannot be read.");
  assert.ok(kind(blind, "hold_battery").choices.length > 0, "the other overrides are unaffected");
});

test("the offset of the owner's zone, not the browser's", () => {
  assert.equal(offsetWestMin(Date.UTC(2026, 11, 13, 12, 0, 0), "Europe/London"), 0);
  assert.equal(offsetWestMin(Date.UTC(2026, 6, 13, 12, 0, 0), "Europe/London"), -60);
  assert.equal(offsetWestMin(Date.UTC(2026, 11, 13, 12, 0, 0), "America/New_York"), 300);
});

// ---- the five rows of UI_SPEC 5.1.6 ----------------------------------------------------------------------------------------------------------------

const FACTS: StartFacts = { contract: "ecco-r1/1.0", syncState: "IN_SYNC", syncAgeS: 30, dongleTokens: ["HOLD_BATTERY"] };

test("5.1.6 row 1: the contract is the expected one, in sync, the dongle's own list names it and the push is recent", () => {
  assert.equal(startSentence("hold_battery", true, FACTS), "The dongle also refuses a start while this is on.");
  assert.equal(startSentence("prepare_power_cut", true, { ...FACTS, dongleTokens: ["PREPARE_POWER_CUT", "HOLD_BATTERY"] }), "The dongle also refuses a start while this is on.");
  assert.equal(startSentence("skip_tonight", true, { ...FACTS, dongleTokens: ["skip_tonight"] }), "The dongle also refuses a start while this is on.", "token case does not matter");
  assert.equal(startSentence("hold_battery", false, FACTS), "The dongle also refuses a start while this is on.", "an idle override says what it will do");
});

test("5.1.6 row 2: pending, unreadable, not listed, or an old push: the dongle has not confirmed this yet", () => {
  const row2 = "The dongle has not confirmed this yet; ECCO's own starts are held back.";
  for (const s of ["PENDING", "DONGLE_UNREADABLE", "RECORD_UNREADABLE", "DONGLE_EXTRA", null, "SOMETHING_NEW"]) assert.equal(startSentence("hold_battery", true, { ...FACTS, syncState: s }), row2, String(s));
  assert.equal(startSentence("hold_battery", true, { ...FACTS, dongleTokens: ["SKIP_TONIGHT"] }), row2, "the dongle lists another override, not this one");
  assert.equal(startSentence("hold_battery", true, { ...FACTS, dongleTokens: [] }), row2);
  assert.equal(startSentence("hold_battery", true, { ...FACTS, dongleTokens: null }), row2, "unreadable list");
  assert.equal(startSentence("hold_battery", true, { ...FACTS, dongleTokens: undefined }), row2, "no list configured");
  assert.equal(startSentence("hold_battery", true, { ...FACTS, syncAgeS: SYNC_AGE_MAX_S + 1 }), row2, "the age is growing");
  assert.equal(startSentence("hold_battery", true, { ...FACTS, syncAgeS: SYNC_AGE_MAX_S }), "The dongle also refuses a start while this is on.");
  assert.equal(startSentence("hold_battery", true, { ...FACTS, syncAgeS: null }), row2, "no age is not a recent push");
  assert.equal(startSentence("hold_battery", true, { ...FACTS, syncAgeS: -5 }), row2);
});

test("5.1.6 row 3: no contract, an unreadable one or another version: the older, more cautious statement (never the retired paragraph)", () => {
  const row3 = "ECCO's own starts are held back. Until the R1 firmware is running, this does not stop a press of the dongle's own Start button.";
  for (const c of [null, "unknown", "", "ecco-r1/2.0", "ecco-r1/0.9", "ecco-r1/1", "R1", "ecco-contract/1 1.0.0"]) {
    for (const running of [true, false]) assert.equal(startSentence("hold_battery", running, { ...FACTS, contract: c }), row3, `${String(c)} ${running}`);
  }
  assert.equal(r1Ok("ecco-r1/1.0"), true);
  assert.equal(r1Ok("ecco-r1/1.7"), true);
  assert.equal(r1Ok(" ecco-r1/1.0 "), true);
  assert.equal(r1Ok("ecco-r1/2.0"), false);
  assert.equal(r1Ok(null), false);
  assert.equal(r1Ok(undefined), false);
  assert.equal(START_SENTENCE.oldFirmware, row3);
});

test("5.1.6 rows 4 and 5: an administrator can change them; unreadable records mean ECCO starts nothing", () => {
  assert.equal(panel(calm()).administrator, "Overrides and your reserve are ECCO settings that an administrator can still change.");
  const p = panel(withStates(calm(), [[HOLD, "unavailable"]]));
  assert.equal(p.unreadable, true);
  assert.equal(p.notice, "Overrides cannot be read, so ECCO will not start a charge or an export.");
  assert.equal(panel(withStates(calm(), [[HOLD, "unknown"]])).unreadable, true);
  assert.equal(panel(calm()).unreadable, false);
});

test("the sentence under each override comes from the data: from 'confirmed' to 'not confirmed' as the sync moves", () => {
  const live = running(calm([[INHIBIT, "HOLD_BATTERY"]]), "hold_battery", 5, 60);
  assert.equal(kind(panel(live), "hold_battery").sentence, "The dongle also refuses a start while this is on.");
  assert.equal(kind(panel(withStates(live, [[SYNC, "PENDING"]])), "hold_battery").sentence, "The dongle has not confirmed this yet; ECCO's own starts are held back.");
  assert.equal(kind(panel(withStates(live, [[AGE, "unavailable"]])), "hold_battery").sentence, "The dongle has not confirmed this yet; ECCO's own starts are held back.");
  assert.match(kind(panel(withStates(live, [[CONTRACT, "unavailable"]])), "hold_battery").sentence, /^ECCO's own starts are held back\. Until the R1 firmware is running/);
  // no outdated paragraph anywhere
  for (const k of panel(live).kinds) assert.doesNotMatch(k.sentence, /Partial protection|can still be pressed|firmware gate/);
  assert.equal(KIND_TOKEN.prepare_power_cut, "PREPARE_POWER_CUT");
  assert.deepEqual(readStartFacts(live, CFG), { contract: "ecco-r1/1.0", syncState: "IN_SYNC", syncAgeS: 30, dongleTokens: ["HOLD_BATTERY"] });
  assert.deepEqual(readStartFacts(live, { ...CFG, sources: {} }), { contract: null, syncState: "IN_SYNC", syncAgeS: 30, dongleTokens: undefined });
});

test("every answer of the two scripts is a plain sentence, and an unknown one is the honest fallback", () => {
  const label = (k: string) => ({ hold_battery: "Hold battery", skip_tonight: "Skip tonight", prepare_power_cut: "Prepare for power cut" })[k] ?? k;
  for (const code of Object.keys(copy.SCRIPT_ANSWERS)) {
    const text = plainAnswer(`REFUSED ${code} - whatever the script wrote`, label);
    assert.equal(text, copy.SCRIPT_ANSWERS[code]);
    assert.deepEqual(productionViolations(text as string), [], code);
  }
  assert.equal(plainAnswer("REFUSED SOMETHING_NEW - x", label), "Home Assistant refused this. Nothing was changed.");
  assert.equal(plainAnswer("STARTED hold_battery until 2026-11-16 22:00.", label), "Hold battery started.");
  assert.equal(plainAnswer("CANCELLED prepare_power_cut.", label), "Prepare for power cut cancelled.");
  assert.equal(plainAnswer("something else", label), null);
  assert.equal(plainAnswer(null, label), null);
  assert.equal(Object.keys(copy.SCRIPT_ANSWERS).length, 14, "the 13 codes of the start script and the cancel's NOT_ACTIVE");
});

test("the script's last answer is shown only as the answer to a click of THIS page", () => {
  const stale = withStates(calm(), [[LAST_RESULT, "REFUSED REVISION_CONFLICT - old"]]);
  assert.equal(panel(stale).lastAnswer, null, "nothing sent from this page yet");
  assert.equal(panel(stale, { answerBefore: "REFUSED REVISION_CONFLICT - old" }).lastAnswer, null, "unchanged since the click");
  assert.equal(panel(withStates(calm(), [[LAST_RESULT, "STARTED hold_battery until 2026-11-16 22:00."]]), { answerBefore: "" }).lastAnswer, "Hold battery started.");
  assert.equal(panel(withStates(calm(), [[LAST_RESULT, "unavailable"]]), { answerBefore: "x" }).lastAnswer, null);
  assert.equal(MIN, 60_000);
});

test("every line the panel can print passes the Production lint", () => {
  for (const s of [calm(), running(calm(), "hold_battery", 30, 120), running(calm(), "prepare_power_cut", 30, 120, 80), withStates(calm(), [[LAST_RESULT, "REFUSED RESERVE_UNKNOWN - x"]])]) {
    const p = panel(s, { answerBefore: "" });
    const lines = [p.summary, p.notice ?? "", p.administrator, p.lastAnswer ?? "", ...p.kinds.flatMap((k) => [k.label, k.status, k.oneLiner, k.sentence, k.reserveLine ?? "", k.belowReserve ?? "", k.notOffered ?? "", k.readback?.text ?? "", ...k.choices.map((c) => c.label)])];
    for (const l of lines) assert.deepEqual(productionViolations(l), [], l);
  }
});
