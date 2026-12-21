import { test } from "node:test";
import assert from "node:assert/strict";
import { GENTLE_IDS, gentleCurrentCall, gentleFinishCall, gentleModeCall, gentleTargetCall } from "../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import { PLAN_CONTROL_IDS, cancelOverrideCall, startOverrideCall } from "../../ecco-energy-actions-card/src/plan/planActions.ts";
import { buildCardModel } from "../src/model/card.ts";
import type { CardModel } from "../src/model/card.ts";
import { changeTargetModel, isAllowedCall, isSkipCall, manualSaveCalls } from "../src/model/controls.ts";
import { IDS, NOW, TZ, asStates, autoInputs, base, config, helpers, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";

const PLAN = { reserve: "input_number.ecco_minimum_reserve_soc", battery_soc: IDS.battery_soc };
const run = (s: States, plan: Record<string, unknown> = PLAN): CardModel => buildCardModel(config({ plan }), asStates(s), NOW, TZ);

// ---- Change target ---------------------------------------------------------------------------------------------------------------------

test("Change target, src tou: the target is the Grid slot of the inverter table, so it NAVIGATES to Settings and writes nothing", () => {
  const m = run(base());
  assert.equal(m.hero.src, "tou");
  assert.equal(m.change.kind, "navigate");
  assert.equal(m.change.label, "See the inverter schedule");
});

test("Change target, src manual: an inline sheet that names what it edits", () => {
  const s = patch(base(), { [IDS.auto_inputs]: autoInputs({ src: "manual" }) });
  for (let n = 1; n <= 6; n += 1) s[`sensor.ecco_clock_dongle_ecco_timezone${n}_charge`] = { state: "None" };
  const m = run(s);
  assert.equal(m.hero.src, "manual");
  assert.equal(m.change.kind, "edit");
  assert.equal(m.change.label, "Change target");
  assert.equal(m.change.words, "This edits your manual target and manual finish time, not the inverter table.");
  assert.equal(m.change.initialTarget, 80);
  assert.equal(m.change.initialFinish, "05:30");
});

test("Change target, src unknown or the inputs BAD: 'Set the target in Settings and Scheduling.' (navigation)", () => {
  const s = patch(base(), { [IDS.auto_inputs]: "BAD;WINDOW_UNDERIVABLE;x" });
  for (let n = 1; n <= 6; n += 1) s[`sensor.ecco_clock_dongle_ecco_timezone${n}_charge`] = { state: "None" };
  const m = run(s);
  assert.equal(m.hero.src, null);
  assert.equal(m.change.kind, "navigate");
  assert.equal(m.change.label, "Set the target in Settings and Scheduling.");
  assert.equal(changeTargetModel(null, null).initialTarget, null);
});

test("the manual sheet's Save calls ONLY the two helper writes, through the Gentle block's own builders", () => {
  const r = manualSaveCalls("85", "06:15");
  assert.equal(r.ok, true);
  if (!r.ok) return;
  assert.deepEqual(r.calls, [gentleTargetCall(85), gentleFinishCall("06:15")]);
  assert.deepEqual(r.calls[0], { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.target_soc, value: 85 } });
  assert.deepEqual(r.calls[1], { domain: "input_datetime", service: "set_datetime", data: { entity_id: GENTLE_IDS.finish_time, time: "06:15:00" } });
  for (const [t, f] of [["101", "05:30"], ["-1", "05:30"], ["8.5", "05:30"], ["abc", "05:30"], ["", "05:30"], ["80", "25:00"], ["80", "5:30"], ["80", ""]]) {
    const bad = manualSaveCalls(t as string, f as string);
    assert.equal(bad.ok, false, `${t} ${f}`);
  }
  const e1 = manualSaveCalls("200", "05:30");
  assert.equal(e1.ok === false && e1.error, "The target must be a whole number from 0 to 100.");
  const e2 = manualSaveCalls("80", "99:99");
  assert.equal(e2.ok === false && e2.error, "The finish time must be a time such as 05:30.");
});

// ---- Skip tonight ----------------------------------------------------------------------------------------------------------------------

test("Skip tonight starts the existing guarded override: script.turn_on of the start script with kind skip_tonight and the stored revision", () => {
  const m = run(helpers(base()));
  assert.equal(m.skip.offered, true);
  assert.equal(m.skip.mode, "start");
  assert.equal(m.skip.label, "Skip tonight");
  const call = m.skip.call;
  assert.ok(call);
  assert.equal(call?.domain, "script");
  assert.equal(call?.service, "turn_on");
  assert.equal(call?.data.entity_id, PLAN_CONTROL_IDS.start_script);
  const v = call?.data.variables as Record<string, unknown>;
  assert.equal(v["kind"], "skip_tonight");
  assert.equal(v["expected_revision"], 12);
  assert.ok(v["until_local"] === true || typeof v["expiry_min"] === "number", "one of the two lengths the validator offers");
  assert.equal(isSkipCall(call), true);
});

test("Skip tonight is offered in the planned states only; while it is on the control reads 'Skip tonight is on. Cancel'", () => {
  assert.equal(run(helpers(base())).skip.mode, "start");
  assert.equal(run(helpers(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PLAN_INVALID" }))).skip.mode, "start");
  for (const s of [patch(helpers(base()), { [IDS.latch]: "on" }), helpers(patch(base(), { [IDS.automation_enabled]: "off" })), helpers(patch(base(), { [IDS.f4_state]: "PENDING" })), helpers(patch(base(), { [IDS.lease_active]: "on", [IDS.battery_power]: "-3000" }))]) {
    assert.equal(run(s).skip.offered, false, run(s).hero.state);
  }
  // running: a record that has not expired, and the dongle's inhibit says SKIP_TONIGHT
  const on = helpers(patch(base(), { [IDS.start_inhibit]: "SKIP_TONIGHT" }), {
    "input_datetime.ecco_plan_override_skip_tonight_start": { state: "2026-12-14 01:00:00", attributes: { timestamp: (NOW - 70 * 60_000) / 1000 } },
    "input_datetime.ecco_plan_override_skip_tonight_expires": { state: "2026-12-14 07:00:00", attributes: { timestamp: Date.parse("2026-12-14T07:00:00Z") / 1000 } },
    "input_number.ecco_plan_override_skip_tonight_expires_epoch": { state: String(Date.parse("2026-12-14T07:00:00Z") / 1000) },
  });
  const m = run(on);
  assert.equal(m.hero.state, "skipped");
  assert.equal(m.skip.mode, "cancel");
  assert.equal(m.skip.label, "Skip tonight is on. Cancel");
  assert.deepEqual(m.skip.call, cancelOverrideCall("skip_tonight", 12));
  assert.equal(isSkipCall(m.skip.call), true);
});

test("Skip tonight says why it cannot be offered: no silent failure", () => {
  const none = run(base());
  assert.equal(none.skip.offered, true);
  assert.equal(none.skip.mode, "blocked");
  assert.equal(none.skip.call, null);
  assert.equal(none.skip.reason, "Skip tonight is not available: the plan helpers are not installed.");
  const unconfirmed = run(helpers(base(), { "input_boolean.ecco_plan_overrides_enabled": { state: "off" } }));
  assert.equal(unconfirmed.skip.mode, "blocked");
  assert.equal(unconfirmed.skip.reason, "Skip tonight is not available: the override limits have not been confirmed yet.");
  const noRev = run(helpers(base(), { "input_number.ecco_plan_revision": { state: "unavailable" } }));
  assert.equal(noRev.skip.mode, "blocked");
  assert.match(noRev.skip.reason ?? "", /the plan revision cannot be read\.$/);
  const noScripts = run(helpers(base(), { [PLAN_CONTROL_IDS.start_script]: undefined, [PLAN_CONTROL_IDS.cancel_script]: undefined }));
  assert.equal(noScripts.skip.mode, "blocked");
  assert.match(noScripts.skip.reason ?? "", /the override scripts are not installed\.$/);
  for (const m of [none, unconfirmed, noRev, noScripts]) assert.doesNotMatch(m.skip.reason ?? "", /script\.|input_|ecco_/, "no entity id on Production");
});

// ---- the allow-list --------------------------------------------------------------------------------------------------------------------

const slotYes = (c: unknown): boolean => typeof c === "object" && c !== null && (c as { domain?: string }).domain === "slot_test";

test("every call a view can emit passes isAllowedCall, in the view that emits it", () => {
  const manual = [gentleTargetCall(85), gentleFinishCall("06:15")];
  const settings = [gentleModeCall("Auto"), gentleModeCall("Manual"), gentleCurrentCall(60), gentleCurrentCall("185"), gentleTargetCall("0"), gentleFinishCall("07:00")];
  const skip = [startOverrideCall("skip_tonight", { untilLocal: true }, 12), startOverrideCall("skip_tonight", { expiryMin: 600 }, null), cancelOverrideCall("skip_tonight", 12)];
  for (const view of ["tonight", "gentle", "full", "master", "settings"] as const) {
    for (const c of [...manual, ...skip]) assert.equal(isAllowedCall(c, { view }), true, `${view} ${JSON.stringify(c)}`);
  }
  for (const c of settings) {
    assert.equal(isAllowedCall(c, { view: "settings" }), true);
    const isManualPair = manual.some((m) => JSON.stringify(m) === JSON.stringify(c)) || c?.data["entity_id"] === GENTLE_IDS.target_soc || c?.data["entity_id"] === GENTLE_IDS.finish_time;
    for (const view of ["tonight", "gentle", "full", "master"] as const) assert.equal(isAllowedCall(c, { view }), isManualPair, `${view} ${JSON.stringify(c)}`);
  }
});

test("a hand-built bad call is dropped, in every view", () => {
  const bad: unknown[] = [
    { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_stop_grid_charging" } },
    { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_end_free_power_restore_now" } },
    { domain: "switch", service: "turn_on", data: { entity_id: "switch.ecco_clock_dongle_free_power_write_enable" } },
    { domain: "script", service: "turn_on", data: { entity_id: "script.something_else" } },
    { domain: "script", service: "turn_on", data: { entity_id: PLAN_CONTROL_IDS.start_script, variables: { kind: "hold_battery", expiry_min: 600 } } },
    { domain: "script", service: "turn_on", data: { entity_id: PLAN_CONTROL_IDS.start_script, variables: { kind: "prepare_power_cut" } } },
    { domain: "script", service: "turn_on", data: { entity_id: PLAN_CONTROL_IDS.cancel_script, variables: { kind: "hold_battery" } } },
    { domain: "script", service: "turn_on", data: { entity_id: PLAN_CONTROL_IDS.start_script } },
    { domain: "script", service: "turn_on", data: { entity_id: PLAN_CONTROL_IDS.start_script, variables: { kind: "skip_tonight", extra: 1 } } },
    { domain: "input_number", service: "set_value", data: { entity_id: "input_number.ecco_gentle_import_ceiling", value: 15000 } },
    { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.target_soc, value: 101 } },
    { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.manual_current, value: 187 } },
    { domain: "input_number", service: "set_value", data: { entity_id: "input_number.ecco_minimum_reserve_soc", value: 0 } },
    { domain: "number", service: "set_value", data: { entity_id: "number.ecco_clock_dongle_gentle_charge_maximum_current", value: 185 } },
    { domain: "input_datetime", service: "set_datetime", data: { entity_id: GENTLE_IDS.finish_time, time: "25:00:00" } },
    { domain: "select", service: "select_option", data: { entity_id: "select.x", option: "Auto" } },
    { domain: "homeassistant", service: "restart", data: {} },
    { service: "turn_on" },
    "script.turn_on",
    null,
    undefined,
    42,
    [],
  ];
  for (const view of ["tonight", "gentle", "master", "settings", "full"] as const) {
    for (const c of bad) assert.equal(isAllowedCall(c, { view }), false, `${view} ${JSON.stringify(c)}`);
    // even a slot that says yes cannot let a button press of the strip's through: the slot's judgement is the kit's, and only in master and full
    assert.equal(isAllowedCall({ domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_stop_grid_charging" } }, { view, slotPredicate: () => false }), false);
  }
});

test("a call of the Free Power slot is allowed only in master and full, and only while the slot's own predicate says yes", () => {
  const call = { domain: "slot_test", service: "go", data: {} };
  assert.equal(isAllowedCall(call, { view: "master", slotPredicate: slotYes }), true);
  assert.equal(isAllowedCall(call, { view: "full", slotPredicate: slotYes }), true);
  assert.equal(isAllowedCall(call, { view: "gentle", slotPredicate: slotYes }), false);
  assert.equal(isAllowedCall(call, { view: "tonight", slotPredicate: slotYes }), false);
  assert.equal(isAllowedCall(call, { view: "settings", slotPredicate: slotYes }), false);
  assert.equal(isAllowedCall(call, { view: "master", slotPredicate: null }), false);
  assert.equal(isAllowedCall(call, { view: "master" }), false);
  assert.equal(isAllowedCall({ ...call, domain: "other" }, { view: "master", slotPredicate: slotYes }), false);
});
