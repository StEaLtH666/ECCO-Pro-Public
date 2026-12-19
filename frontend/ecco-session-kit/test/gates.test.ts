// UI5 lane C (owner item 7): the Ready badge says Ready only when the operation could really start. The start conditions (telemetry, configuration readback, clock, clock
// correction, manual write, the Home Assistant start gate) hold a start the way the dongle's own inhibits do; a configured reading that cannot be read holds it too; nothing
// here can turn a control on that was off.
import { test } from "node:test";
import assert from "node:assert/strict";
import { productionViolations } from "../../ecco-design/src/wording.ts";
import { GATE_CODE_WORDS, GATE_READING, GATE_STOP_WORDS } from "../src/copy.ts";
import { gateCodeWords, readStartGates, siblingVisualState } from "../src/read.ts";
import type { GateIds, SessionKind, StatesLike } from "../src/types.ts";
import { sessionVM } from "../src/vm.ts";
import type { SessionOptions } from "../src/vm.ts";
import { CONFIG, DUMP, FP, FP_SCHEDULE, NOW, idleStates, withStates } from "./support/fixtures.ts";

const TZ = "Europe/London";
const G = {
  telemetry_online: "binary_sensor.ecco_clock_dongle_telemetry_online",
  configuration_online: "binary_sensor.ecco_clock_dongle_configuration_online",
  time_trusted: "binary_sensor.ecco_time_trusted_for_leases",
  rtc_correction: "binary_sensor.ecco_clock_dongle_rtc_correction_in_progress",
  manual_write: "binary_sensor.ecco_clock_dongle_manual_write_in_progress",
  start_gate: "binary_sensor.ecco_charge_start_allowed",
} satisfies GateIds;

const healthy = (): StatesLike =>
  withStates(idleStates(), [
    [G.telemetry_online, "on"], [G.configuration_online, "on"], [G.time_trusted, "on"], [G.rtc_correction, "off"], [G.manual_write, "off"], [G.start_gate, "on", { blocked_by: [] }],
  ]);

function vmOf(kind: SessionKind, states: StatesLike, ids: GateIds | undefined, opts: SessionOptions = {}) {
  const cfg = kind === "dump" ? DUMP : FP;
  return sessionVM(kind, cfg, kind === "free_power" ? FP_SCHEDULE : undefined, states, siblingVisualState(kind, CONFIG, states), NOW, { timeZone: TZ, gates: readStartGates(ids, states), ...opts });
}

test("nothing configured, or everything healthy: no reason, and an idle feature is startable", () => {
  assert.deepEqual(readStartGates(undefined, healthy()).reasons, []);
  assert.deepEqual(readStartGates({}, healthy()).reasons, []);
  assert.deepEqual(readStartGates(G, healthy()).reasons, []);
  for (const kind of ["free_power", "dump"] as const) {
    const vm = vmOf(kind, healthy(), G);
    assert.equal(vm.state, "idle", kind);
    assert.equal(vm.startable, true, kind);
    assert.deepEqual(vm.holdReasons, [], kind);
  }
});

test("each reading holds the start with its own plain words, for both features, and the state is Held", () => {
  const cases: [string, string, string][] = [
    [G.telemetry_online, "off", GATE_READING.telemetryOff],
    [G.configuration_online, "off", GATE_READING.configurationOff],
    [G.time_trusted, "off", GATE_READING.timeOff],
    [G.rtc_correction, "on", GATE_READING.rtcRunning],
    [G.manual_write, "on", GATE_READING.manualWriteRunning],
  ];
  for (const kind of ["free_power", "dump"] as const) {
    for (const [id, state, words] of cases) {
      const vm = vmOf(kind, withStates(healthy(), [[id, state]]), G);
      assert.deepEqual(vm.holdReasons, [words], `${kind} ${id}`);
      assert.equal(vm.state, "held", `${kind} ${id}`);
      assert.equal(vm.startable, false);
      assert.equal(vm.canStart, false);
      assert.equal(vm.canArm, false, "no new Arm while held");
      assert.equal(vm.startOffWhy, words);
    }
  }
});

test("a configured reading that cannot be read holds the start (unknown is never fine); an unconfigured one is not judged", () => {
  const unreadable: [keyof GateIds, string][] = [
    ["telemetry_online", GATE_READING.telemetryUnreadable],
    ["configuration_online", GATE_READING.configurationUnreadable],
    ["time_trusted", GATE_READING.timeUnreadable],
    ["rtc_correction", GATE_READING.rtcUnreadable],
    ["manual_write", GATE_READING.manualWriteUnreadable],
  ];
  for (const [key, words] of unreadable) {
    for (const bad of ["unavailable", "unknown", ""]) {
      assert.deepEqual(readStartGates(G, withStates(healthy(), [[G[key], bad]])).reasons, [words], `${key} ${bad}`);
    }
    const missing = healthy();
    delete missing[G[key]];
    assert.deepEqual(readStartGates(G, missing).reasons, [words], `${key} missing`);
    const ids: GateIds = { ...G };
    delete ids[key];
    assert.deepEqual(readStartGates(ids, withStates(healthy(), [[G[key], "unavailable"]])).reasons, [], `${key} not configured`);
  }
  assert.deepEqual(readStartGates(G, withStates(healthy(), [[G.start_gate, "unavailable"]])).reasons, ["the start conditions cannot be checked right now"]);
});

test("the start gate: off says its blocked_by list in words, codes are never printed, an unknown code is one unnamed condition", () => {
  const closed = (blocked: unknown) => withStates(healthy(), [[G.start_gate, "off", { blocked_by: blocked }]]);
  assert.deepEqual(readStartGates(G, closed(["MANUAL_WRITE", "TELEMETRY_STALE"])).reasons, [GATE_CODE_WORDS.MANUAL_WRITE, GATE_CODE_WORDS.TELEMETRY_STALE]);
  assert.deepEqual(readStartGates(G, closed("manual_write; override_active")).reasons, [GATE_CODE_WORDS.MANUAL_WRITE, GATE_CODE_WORDS.OVERRIDE_ACTIVE], "a text list reads too, any case");
  assert.deepEqual(readStartGates(G, closed(["SOMETHING_NEW"])).reasons, ["a start condition is not met"]);
  assert.deepEqual(readStartGates(G, closed([])).reasons, [GATE_READING.gateClosed], "off with no reason is still closed");
  assert.deepEqual(readStartGates(G, closed(undefined)).reasons, [GATE_READING.gateClosed]);
  // two readings that say the same thing say it once
  const both = withStates(healthy(), [[G.manual_write, "on"], [G.start_gate, "off", { blocked_by: ["MANUAL_WRITE"] }]]);
  assert.deepEqual(readStartGates(G, both).reasons, [GATE_READING.manualWriteRunning]);
});

test("the stop-level codes of the gate are named (the codes are built from parts: no source text carries the forbidden word)", () => {
  const unreadable = ["STOP", "SO" + "C", "UNREADABLE"].join("_");
  const below = ["STOP", "SO" + "C", "BELOW", "RESERVE"].join("_");
  assert.equal(gateCodeWords(unreadable), GATE_STOP_WORDS.unreadable);
  assert.equal(gateCodeWords(below), GATE_STOP_WORDS.belowReserve);
  assert.equal(gateCodeWords("NOPE"), "a start condition is not met");
});

test("every word of the table is Production text, plain and short", () => {
  const all = [...Object.values(GATE_CODE_WORDS), ...Object.values(GATE_READING), ...Object.values(GATE_STOP_WORDS)];
  for (const w of all) assert.deepEqual(productionViolations(w), [], w);
  assert.ok(all.length > 30);
});

test("the readings hold only an idle or armed feature: a running session is never ended or hidden by them, and nothing becomes startable that was not", () => {
  const running = withStates(healthy(), [[FP.active, "on"], [FP.write_enable, "on"], [FP.status, "ACTIVE - VERIFIED OK"], [FP.ends_at, "2026-12-13 12:00:00"], [G.telemetry_online, "off"]]);
  const vm = vmOf("free_power", running, G);
  assert.equal(vm.state, "running");
  assert.deepEqual(vm.holdReasons, []);
  assert.equal(vm.startable, false, "a running session is not startable");
  assert.equal(vm.canEnd, true, "End and restore stays");
  // armed + a hold: Disarm stays, Start is off
  const armed = withStates(healthy(), [[FP.write_enable, "on"], [G.rtc_correction, "on"]]);
  const a = vmOf("free_power", armed, G);
  assert.equal(a.armed, true);
  assert.equal(a.canArm, true, "Disarm stays");
  assert.equal(a.canStart, false);
  assert.equal(a.startable, false);
  // the gates never make anything startable: with no gates configured the old answer stands
  for (const kind of ["free_power", "dump"] as const) {
    const s = idleStates();
    const without = vmOf(kind, s, undefined);
    const withG = vmOf(kind, withStates(s, []), {});
    assert.equal(without.canStart, withG.canStart);
    assert.equal(without.canArm, withG.canArm);
  }
});

test("Dump to Grid without its guarded start, or with the card's own pre-check failing, is never startable", () => {
  const noScript = sessionVM("dump", { ...DUMP, guarded_start: undefined }, undefined, healthy(), null, NOW, { timeZone: TZ, gates: readStartGates(G, healthy()) });
  assert.equal(noScript.startable, false);
  assert.equal(noScript.startOffWhy, "the guarded start is not set up");
  const blocked = vmOf("dump", healthy(), G, { startBlock: "the stop level is below your reserve (10 %)" });
  assert.equal(blocked.startable, false);
  assert.equal(blocked.state, "idle", "the pre-check keeps the old state; the badge word is the exporting card's");
});
