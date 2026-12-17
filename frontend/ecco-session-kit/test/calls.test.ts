import { test } from "node:test";
import assert from "node:assert/strict";
import { armCall, endCall, isSessionCall, pressCall, scheduleArm, scheduleCancel, scheduleSetNumber, scheduleSetStart, setNumberCall, startCall } from "../src/calls.ts";
import { CONFIG, DUMP, FP, FP_SCHEDULE, GUARDED } from "./support/fixtures.ts";
import type { SessionCall } from "../src/types.ts";

const ds = DUMP.schedule!;

/** every call the kit can build, against the full configuration */
function everyBuiltCall(): SessionCall[] {
  return [
    armCall(FP.write_enable, false),
    armCall(FP.write_enable, true),
    armCall(DUMP.write_enable, false),
    armCall(DUMP.write_enable, true),
    startCall("free_power", CONFIG)!,
    startCall("dump", CONFIG)!,
    endCall("free_power", CONFIG)!,
    endCall("dump", CONFIG)!,
    setNumberCall(FP.max_charge_power, 5000),
    setNumberCall(FP.duration, 60),
    setNumberCall(DUMP.export_power, 2000),
    setNumberCall(DUMP.stop_soc, 30),
    setNumberCall(DUMP.duration, 40),
    scheduleArm(FP_SCHEDULE.armed),
    scheduleArm(ds.armed),
    scheduleCancel(FP_SCHEDULE.cancel),
    scheduleCancel(ds.cancel),
    scheduleSetStart(FP_SCHEDULE.start, "2026-12-13 12:00:00"),
    scheduleSetStart(ds.start, "2026-12-13 16:30:00"),
    scheduleSetNumber(FP_SCHEDULE.power, 5000),
    scheduleSetNumber(FP_SCHEDULE.duration, 60),
    scheduleSetNumber(ds.power, 2000),
    scheduleSetNumber(ds.stop_soc, 30),
    scheduleSetNumber(ds.duration, 40),
  ];
}

test("every call the kit builds passes its own allow-list", () => {
  for (const c of everyBuiltCall()) assert.equal(isSessionCall(c, CONFIG), true, JSON.stringify(c));
});

test("the call builders give the legacy card's domain, service and data", () => {
  assert.deepEqual(armCall("switch.x", false), { domain: "switch", service: "turn_on", data: { entity_id: "switch.x" } });
  assert.deepEqual(armCall("switch.x", true), { domain: "switch", service: "turn_off", data: { entity_id: "switch.x" } });
  assert.deepEqual(pressCall("button.x"), { domain: "button", service: "press", data: { entity_id: "button.x" } });
  assert.deepEqual(startCall("free_power", CONFIG), { domain: "button", service: "press", data: { entity_id: FP.start } });
  assert.deepEqual(startCall("dump", CONFIG), { domain: "script", service: "turn_on", data: { entity_id: GUARDED } });
  assert.deepEqual(setNumberCall("number.x", 3), { domain: "number", service: "set_value", data: { entity_id: "number.x", value: 3 } });
});

test("Dump to Grid starts only through its guarded script: no script id, or a bad one, is no start at all", () => {
  assert.equal(startCall("dump", { dump_to_grid: { ...DUMP, guarded_start: undefined } }), null);
  assert.equal(startCall("dump", { dump_to_grid: { ...DUMP, guarded_start: "" } }), null);
  assert.equal(startCall("dump", { dump_to_grid: { ...DUMP, guarded_start: "button.not_a_script" } }), null);
  assert.equal(startCall("dump", {}), null);
  // and the raw Dump start button is refused by the list even though it is configured
  assert.equal(isSessionCall(pressCall(DUMP.start), CONFIG), false);
  assert.equal(isSessionCall(pressCall(DUMP.start), { dump_to_grid: { ...DUMP, guarded_start: undefined } }), false);
  // a guarded id that is not a script id is not accepted either
  assert.equal(isSessionCall({ domain: "script", service: "turn_on", data: { entity_id: "button.not_a_script" } }, { dump_to_grid: { ...DUMP, guarded_start: "button.not_a_script" } }), false);
});

test("a hand-built bad call is dropped: other domain, service, entity, key or value", () => {
  const bad: unknown[] = [
    null,
    undefined,
    "button.press",
    [],
    {},
    { domain: "button", service: "press" },
    { domain: "button", service: "press", data: null },
    { domain: "button", service: "press", data: [] },
    { domain: "button", service: "press", data: { entity_id: "button.something_else" } },
    { domain: "button", service: "press", data: { entity_id: FP.start, extra: 1 } },
    { domain: "button", service: "press", data: {} },
    { domain: "button", service: "press", data: { entity_id: [FP.start] } },
    { domain: "button", service: "press", data: { entity_id: FP.start }, extra: true },
    { domain: "button", service: "turn_on", data: { entity_id: FP.start } },
    { domain: "light", service: "turn_on", data: { entity_id: FP.start } },
    { domain: "switch", service: "toggle", data: { entity_id: FP.write_enable } },
    { domain: "switch", service: "turn_on", data: { entity_id: "switch.ecco_clock_dongle_gentle_recovery_arm" } },
    { domain: "switch", service: "turn_on", data: { entity_id: FP.write_enable, extra: 1 } },
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_plan_override_start" } },
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_reserve_set" } },
    { domain: "script", service: "turn_on", data: { entity_id: GUARDED, variables: { value: 1 } } },
    { domain: "script", service: "turn_on", data: { entity_id: FP_SCHEDULE.cancel, variables: {} } },
    { domain: "input_boolean", service: "turn_off", data: { entity_id: FP_SCHEDULE.armed } },
    { domain: "input_boolean", service: "toggle", data: { entity_id: FP_SCHEDULE.armed } },
    { domain: "input_boolean", service: "turn_on", data: { entity_id: "input_boolean.ecco_gentle_automation_enabled" } },
    { domain: "input_datetime", service: "set_datetime", data: { entity_id: FP_SCHEDULE.start, datetime: "tomorrow" } },
    { domain: "input_datetime", service: "set_datetime", data: { entity_id: FP_SCHEDULE.start, timestamp: 1 } },
    { domain: "input_datetime", service: "set_datetime", data: { entity_id: "input_datetime.other", datetime: "2026-12-13 12:00:00" } },
  ];
  for (const c of bad) assert.equal(isSessionCall(c, CONFIG), false, JSON.stringify(c));
});

test("the recovery controls of the legacy card cannot be called: no builder exists and the list refuses their ids", () => {
  const recovery = [
    { domain: "switch", service: "turn_on", data: { entity_id: "switch.ecco_clock_dongle_dump_to_grid_recovery_arm" } },
    { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_dump_to_grid_force_restore_original" } },
    { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_dump_to_grid_accept_current_state" } },
  ];
  const cfgWithRecovery = {
    ...CONFIG,
    dump_to_grid: { ...DUMP, recovery_arm: recovery[0]!.data.entity_id, recovery_force_restore: recovery[1]!.data.entity_id, recovery_accept: recovery[2]!.data.entity_id },
  };
  for (const c of recovery) assert.equal(isSessionCall(c, cfgWithRecovery), false, JSON.stringify(c));
});

test("numbers are range-checked: refused, never clamped, never non-whole or not finite", () => {
  const n = (id: string, value: unknown) => ({ domain: "number", service: "set_value", data: { entity_id: id, value } });
  for (const v of [-1, 30001, 1.5, Number.NaN, Number.POSITIVE_INFINITY, "2000", null, undefined, true]) assert.equal(isSessionCall(n(DUMP.export_power, v), CONFIG), false, String(v));
  for (const v of [9, 91, 30.5, 0]) assert.equal(isSessionCall(n(DUMP.stop_soc, v), CONFIG), false, `stop ${v}`);
  for (const v of [10, 90]) assert.equal(isSessionCall(n(DUMP.stop_soc, v), CONFIG), true, `stop ${v}`);
  for (const v of [0, 1441, 0.5]) assert.equal(isSessionCall(n(DUMP.duration, v), CONFIG), false, `duration ${v}`);
  assert.equal(isSessionCall(n(DUMP.duration, 1440), CONFIG), true);
  // a role is bound to its own entity: a stop level is not a power
  assert.equal(isSessionCall(n(DUMP.stop_soc, 2000), CONFIG), false);
  assert.equal(isSessionCall(n(FP.max_charge_power, 5000), { dump_to_grid: DUMP }), false, "an entity of a block that was not configured");
});

test("an entity id must carry the domain its service needs, even when the config says otherwise", () => {
  const cfg = { free_power: { ...FP, write_enable: "button.not_a_switch", start: "switch.not_a_button" } };
  assert.equal(isSessionCall({ domain: "switch", service: "turn_on", data: { entity_id: "button.not_a_switch" } }, cfg), false);
  assert.equal(isSessionCall({ domain: "button", service: "press", data: { entity_id: "switch.not_a_button" } }, cfg), false);
});
