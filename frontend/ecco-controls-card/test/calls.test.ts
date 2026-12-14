// The allow-list of the Controls card: exactly the override start (Hold battery and Prepare for power cut only), the override cancel and the one
// guarded reserve script call. A hand-built bad call is dropped.
import { test } from "node:test";
import assert from "node:assert/strict";
import { cancelOverrideCall, startOverrideCall } from "../../ecco-energy-actions-card/src/plan/planActions.ts";
import { reserveSetCall } from "../../ecco-energy-actions-card/src/plan/reserveActions.ts";
import { isAllowedCall } from "../src/calls.ts";

const start = (variables: Record<string, unknown>, entity = "script.ecco_plan_override_start") => ({ domain: "script", service: "turn_on", data: { entity_id: entity, variables } });

test("every call the legacy builders make for these controls is allowed", () => {
  assert.equal(isAllowedCall(startOverrideCall("hold_battery", { expiryMin: 240 }, 12)), true);
  assert.equal(isAllowedCall(startOverrideCall("hold_battery", { untilLocal: true }, 12)), true);
  assert.equal(isAllowedCall(startOverrideCall("prepare_power_cut", { expiryMin: 1440 }, null)), true);
  for (const k of ["hold_battery", "skip_tonight", "prepare_power_cut"] as const) assert.equal(isAllowedCall(cancelOverrideCall(k, 12)), true, k);
  assert.equal(isAllowedCall(cancelOverrideCall("hold_battery", null)), true);
  assert.equal(isAllowedCall(reserveSetCall(3, false)), true);
  assert.equal(isAllowedCall(reserveSetCall(80, true)), true);
});

test("Skip tonight is never STARTED from this card, whoever builds the call", () => {
  assert.equal(isAllowedCall(startOverrideCall("skip_tonight", { expiryMin: 60 }, 12)), false);
  assert.equal(isAllowedCall(startOverrideCall("skip_tonight", { untilLocal: true }, 12)), false);
});

test("a start carries exactly one length, inside the kind's hard ceiling, and nothing else", () => {
  assert.equal(isAllowedCall(start({ kind: "hold_battery", expiry_min: 30 })), true);
  assert.equal(isAllowedCall(start({ kind: "hold_battery", expiry_min: 4320 })), true);
  assert.equal(isAllowedCall(start({ kind: "hold_battery", expiry_min: 4321 })), false);
  assert.equal(isAllowedCall(start({ kind: "prepare_power_cut", expiry_min: 10080 })), true);
  assert.equal(isAllowedCall(start({ kind: "prepare_power_cut", expiry_min: 10081 })), false);
  assert.equal(isAllowedCall(start({ kind: "prepare_power_cut", until_local: true })), false, "no until-a-time choice for a power cut");
  assert.equal(isAllowedCall(start({ kind: "hold_battery", until_local: true })), true);
  assert.equal(isAllowedCall(start({ kind: "hold_battery", until_local: false })), false);
  assert.equal(isAllowedCall(start({ kind: "hold_battery" })), false, "no length at all");
  assert.equal(isAllowedCall(start({ kind: "hold_battery", expiry_min: 30, until_local: true })), false, "two lengths");
  for (const m of [0, -1, 1.5, Number.NaN, Number.POSITIVE_INFINITY, "30", null, true]) assert.equal(isAllowedCall(start({ kind: "hold_battery", expiry_min: m })), false, String(m));
  assert.equal(isAllowedCall(start({ kind: "hold_battery", expiry_min: 30, extra: 1 })), false);
  assert.equal(isAllowedCall(start({ kind: "other", expiry_min: 30 })), false);
  assert.equal(isAllowedCall(start({ expiry_min: 30 })), false);
  for (const r of [-1, 1.5, "12", Number.NaN]) assert.equal(isAllowedCall(start({ kind: "hold_battery", expiry_min: 30, expected_revision: r })), false, String(r));
  assert.equal(isAllowedCall(start({ kind: "hold_battery", expiry_min: 30, expected_revision: 0 })), true);
});

test("a cancel carries a kind and, optionally, the revision", () => {
  const cancel = (variables: unknown) => ({ domain: "script", service: "turn_on", data: { entity_id: "script.ecco_plan_override_cancel", variables } });
  assert.equal(isAllowedCall(cancel({ kind: "skip_tonight" })), true);
  assert.equal(isAllowedCall(cancel({ kind: "skip_tonight", expiry_min: 30 })), false);
  assert.equal(isAllowedCall(cancel({ kind: "nope" })), false);
  assert.equal(isAllowedCall(cancel({})), false);
  assert.equal(isAllowedCall(cancel(null)), false);
  assert.equal(isAllowedCall(cancel([])), false);
});

test("the reserve script is called with a whole percent from 0 to 80 and a boolean, nothing else", () => {
  const reserve = (variables: unknown, entity = "script.ecco_reserve_set") => ({ domain: "script", service: "turn_on", data: { entity_id: entity, variables } });
  assert.equal(isAllowedCall(reserve({ value: 5, confirm: false })), true);
  for (const v of [-1, 81, 2.5, "5", null, Number.NaN]) assert.equal(isAllowedCall(reserve({ value: v, confirm: false })), false, String(v));
  assert.equal(isAllowedCall(reserve({ value: 5, confirm: "yes" })), false);
  assert.equal(isAllowedCall(reserve({ value: 5 })), false);
  assert.equal(isAllowedCall(reserve({ value: 5, confirm: false, extra: 1 })), false);
});

test("anything else is dropped: the Gentle writes, the guarded Dump start, buttons, switches, numbers, other scripts, extra keys", () => {
  const bad: unknown[] = [
    null, undefined, "script.turn_on", [], {},
    { domain: "input_number", service: "set_value", data: { entity_id: "input_number.ecco_gentle_target_soc", value: 80 } },
    { domain: "input_select", service: "select_option", data: { entity_id: "input_select.ecco_gentle_mode", option: "Auto" } },
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_dump_to_grid_start_guarded" } },
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_gentle_charge_start_guarded" } },
    { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_stop_grid_charging" } },
    { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_start_dump_to_grid_now" } },
    { domain: "switch", service: "turn_on", data: { entity_id: "switch.ecco_clock_dongle_free_power_write_enable" } },
    { domain: "number", service: "set_value", data: { entity_id: "number.ecco_clock_dongle_dump_to_grid_stop_soc", value: 30 } },
    { domain: "input_number", service: "set_value", data: { entity_id: "input_number.ecco_minimum_reserve_soc", value: 3 } },
    { domain: "script", service: "turn_off", data: { entity_id: "script.ecco_plan_override_start", variables: { kind: "hold_battery", expiry_min: 30 } } },
    { ...start({ kind: "hold_battery", expiry_min: 30 }), target: { entity_id: "x" } },
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_plan_override_start", variables: { kind: "hold_battery", expiry_min: 30 }, extra: 1 } },
  ];
  for (const c of bad) assert.equal(isAllowedCall(c), false, JSON.stringify(c));
});
