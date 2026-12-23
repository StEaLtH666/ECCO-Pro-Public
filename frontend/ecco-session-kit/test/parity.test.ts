// PARITY (blocking, UI_SPEC 3.4.2): the kit replays the Energy Actions card's fixtures and must agree with the card's own lines on every visual
// state, display state, interlock, enabled control, countdown and schedule rule. The legacy card stays frozen; it is the oracle.
import { test } from "node:test";
import assert from "node:assert/strict";
import { formatLocalTimestamp } from "../../ecco-energy-actions-card/src/utils/time.ts";
import { SessionController } from "../src/controller.ts";
import type { Scheduler } from "../src/confirm.ts";
import { readDumpInputs, readFreePowerInputs } from "../src/read.ts";
import { sessionVM } from "../src/vm.ts";
import { CONFIG, DUMP, FP, FP_SCHEDULE, GUARDED, NOW, fakeHost, idleStates, withStates } from "./support/fixtures.ts";
import { legacyCalls } from "./support/legacyOracle.ts";
import { harvestLiterals, runParity } from "./support/parityRun.ts";

const realKit = { readFreePowerInputs, readDumpInputs, sessionVM };

test("the harvest really reads the six legacy test files (a parity run over nothing would pass by accident)", () => {
  const lits = harvestLiterals();
  assert.ok(lits.length > 120, `only ${lits.length} literals`);
  for (const must of ["ACTIVE", "END DEFERRED - Modbus bus busy", "OPERATOR DECISION REQUIRED", "RESTORING", "ARMED"]) {
    assert.ok(lits.some((l) => l.includes(must)), `no literal containing ${must}`);
  }
});

test("replaying the legacy fixtures: the kit and the card agree everywhere", () => {
  const bad = runParity(realKit);
  assert.deepEqual(bad.slice(0, 12), [], `${bad.length} disagreements`);
});

// ---- the calls: every handler of the card, against the card's own handler lines ----------------------------------------------------------

function fakeScheduler(): Scheduler & { advance(ms: number): void } {
  let t = 0;
  let nextId = 1;
  const timers = new Map<number, { at: number; fn: () => void }>();
  return {
    now: () => t,
    setTimeout(fn, ms) {
      const id = nextId++;
      timers.set(id, { at: t + ms, fn });
      return id;
    },
    clearTimeout(id) {
      timers.delete(id as number);
    },
    advance(ms) {
      t += ms;
      for (const [id, x] of [...timers]) if (x.at <= t) (timers.delete(id), x.fn());
    },
  };
}

function controller(kind: "free_power" | "dump", states = idleStates(), config = CONFIG) {
  const host = fakeHost(states, NOW);
  const sched = fakeScheduler();
  const c = new SessionController({ kind, config: () => config, host, scheduler: sched });
  return { c, host, sched };
}

const asTriple = (x: { domain: string; service: string; data: Record<string, unknown> }) => [x.domain, x.service, x.data];

test("Free Power: Arm, Disarm, Start now send exactly the card's calls, and a Start that is not armed sends nothing", () => {
  const idle = controller("free_power");
  idle.c.io().arm();
  assert.deepEqual(idle.host.calls.map(asTriple), [[...legacyCalls.toggleArm(FP.write_enable, false)]]);
  idle.c.io().start();
  assert.equal(idle.host.calls.length, 1, "Start is off until armed (the card's button is disabled)");

  const armed = controller("free_power", withStates(idleStates(), [[FP.write_enable, "on"]]));
  armed.c.io().start();
  armed.c.io().arm();
  assert.deepEqual(armed.host.calls.map(asTriple), [[...legacyCalls.freePowerStart(FP)], [...legacyCalls.toggleArm(FP.write_enable, true)]]);
});

test("Dump to Grid: Start sends only the guarded script; with no script it sends nothing (the card would press the raw button)", () => {
  const armedStates = withStates(idleStates(), [[DUMP.write_enable, "on"]]);
  const guarded = controller("dump", armedStates);
  guarded.c.io().start();
  assert.deepEqual(guarded.host.calls.map(asTriple), [[...legacyCalls.dumpStartGuarded(GUARDED)]]);

  const noScriptCfg = { ...CONFIG, dump_to_grid: { ...DUMP, guarded_start: undefined } };
  const noScript = controller("dump", armedStates, noScriptCfg);
  noScript.c.io().start();
  assert.deepEqual(noScript.host.calls, [], "STRICTER than the legacy card on purpose: it would have sent button.press on the raw start");
  const noScriptIdle = controller("dump", idleStates(), noScriptCfg);
  noScriptIdle.c.io().arm();
  assert.deepEqual(noScriptIdle.host.calls, [], "and a new Arm is off, since there could never be a Start");
  noScript.c.io().arm();
  assert.deepEqual(noScript.host.calls.map(asTriple), [[...legacyCalls.toggleArm(DUMP.write_enable, true)]], "a Disarm is always allowed");
  assert.deepEqual(legacyCalls.dumpStartRaw(DUMP), ["button", "press", { entity_id: DUMP.start }], "(what the legacy card sends, for the record)");
});

test("End and restore: two taps inside 4 seconds send the card's call, one tap sends nothing, a state change drops the first tap", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const cfg = kind === "dump" ? DUMP : FP;
    const running = withStates(idleStates(), [[cfg.active, "on"], [cfg.write_enable, "on"], [cfg.status, "ACTIVE - VERIFIED OK"], [cfg.ends_at, "2026-12-13 12:00:00"]]);
    const { c, host, sched } = controller(kind, running);
    c.io().tapEnd();
    assert.equal(host.calls.length, 0);
    assert.equal(c.confirm.confirming, true);
    c.io().tapEnd();
    assert.deepEqual(host.calls.map(asTriple), [[...legacyCalls.endRestore(cfg.end_restore)]], kind);
    assert.equal(c.confirm.confirming, false);
    // the window closes by itself
    c.io().tapEnd();
    sched.advance(4001);
    assert.equal(c.confirm.confirming, false);
    c.io().tapEnd();
    assert.equal(host.calls.length, 1, "the second tap after the window is a new first tap");
    // a change of the visual state drops it (the legacy willUpdate reset)
    host.state.states = withStates(running, [[cfg.operation_in_progress, "on"], [cfg.status, "RESTORING - confirming live inverter state before writing"]]);
    c.vm();
    assert.equal(c.confirm.confirming, false);
  }
});

test("End and restore is not offered unless the session is running", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const cfg = kind === "dump" ? DUMP : FP;
    for (const status of ["Inactive", "RESTORE BLOCKED - live state matches neither", "RECOVERY REQUIRED - saved snapshot found", "END DEFERRED - another inverter write is active"]) {
      const { c, host } = controller(kind, withStates(idleStates(), [[cfg.status, status], [cfg.snapshot_valid, "on"]]));
      c.io().tapEnd();
      c.io().tapEnd();
      assert.deepEqual(host.calls, [], `${kind} ${status}`);
    }
  }
});

test("the staged numbers: a drag sends nothing, a release writes the card's call, the entity echo clears it", () => {
  const { c, host } = controller("free_power");
  c.io().preview("power", 3000);
  assert.equal(host.calls.length, 0);
  assert.equal(c.vm()!.fields.find((f) => f.key === "power")!.value, 3000, "shown at once");
  c.io().commit("power", 3000);
  c.io().commit("duration", 90);
  assert.deepEqual(host.calls.map(asTriple), [[...legacyCalls.commitNumber(FP.max_charge_power, 3000)], [...legacyCalls.commitNumber(FP.duration, 90)]]);
  host.state.states = withStates(host.state.states, [[FP.max_charge_power, "3000"]]);
  assert.equal(c.vm()!.fields.find((f) => f.key === "power")!.value, 3000);
  host.state.states = withStates(host.state.states, [[FP.max_charge_power, "4200"]]);
  assert.equal(c.vm()!.fields.find((f) => f.key === "power")!.value, 4200, "after the echo an external change shows again");
  assert.equal(c.vm()!.fields.find((f) => f.key === "duration")!.value, 90, "no echo yet: still staged");

  const d = controller("dump");
  d.c.io().commit("stop_soc", 35);
  d.c.io().commit("power", 1500);
  d.c.io().commit("duration", 20);
  assert.deepEqual(d.host.calls.map(asTriple), [[...legacyCalls.commitNumber(DUMP.stop_soc, 35)], [...legacyCalls.commitNumber(DUMP.export_power, 1500)], [...legacyCalls.commitNumber(DUMP.duration, 20)]]);
});

test("the schedule: start time, scheduled numbers, Arm schedule (second tap) and Cancel send the card's calls; a past start cannot be armed", () => {
  const raw = "2026-12-14T13:30";
  const stamp = formatLocalTimestamp(new Date(raw));
  assert.equal(stamp, "2026-12-14 13:30:00", "the legacy conversion of the input value");
  const fp = controller("free_power", withStates(idleStates(), [[FP_SCHEDULE.start, "2099-01-01 12:00:00"]]));
  fp.c.io().setScheduleStart(raw);
  fp.c.io().commit("schedule_power", 4000);
  fp.c.io().commit("schedule_duration", 30);
  // DECLARED DIFFERENCE (2): the arm waits until Home Assistant has echoed the three writes (a change is still being saved), so what it arms is what the line under the button said
  fp.host.state.states = withStates(fp.host.state.states, [[FP_SCHEDULE.start, "2026-12-14 13:30:00"], [FP_SCHEDULE.power, "4000"], [FP_SCHEDULE.duration, "30"]]);
  fp.c.io().armSchedule();
  assert.equal(fp.host.calls.length, 3, "DECLARED DIFFERENCE: the first tap on Arm schedule sends nothing (see the test below)");
  fp.c.io().armSchedule();
  fp.c.io().cancelSchedule();
  assert.deepEqual(fp.host.calls.map(asTriple), [
    [...legacyCalls.scheduleStart(FP_SCHEDULE.start, stamp)],
    [...legacyCalls.commitScheduleNumber(FP_SCHEDULE.power, 4000)],
    [...legacyCalls.commitScheduleNumber(FP_SCHEDULE.duration, 30)],
    [...legacyCalls.scheduleArm(FP_SCHEDULE.armed)],
    [...legacyCalls.scheduleCancel(FP_SCHEDULE.cancel)],
  ]);
  const past = controller("free_power", withStates(idleStates(), [[FP_SCHEDULE.start, "2000-01-01 12:00:00"]]));
  past.c.io().armSchedule();
  past.c.io().armSchedule();
  assert.deepEqual(past.host.calls, []);

  const ds = DUMP.schedule!;
  const dump = controller("dump", withStates(idleStates(), [[ds.start, "2099-01-01 12:00:00"]]));
  dump.c.io().commit("schedule_stop_soc", 40);
  dump.host.state.states = withStates(dump.host.state.states, [[ds.stop_soc, "40"]]); // the echo (the arm waits for it, as above)
  dump.c.io().armSchedule();
  assert.equal(dump.host.calls.length, 1, "DECLARED DIFFERENCE: only the stop level write so far, the first tap on Arm schedule sent nothing");
  dump.c.io().armSchedule();
  dump.c.io().cancelSchedule();
  assert.deepEqual(dump.host.calls.map(asTriple), [[...legacyCalls.commitScheduleNumber(ds.stop_soc, 40)], [...legacyCalls.scheduleArm(ds.armed)], [...legacyCalls.scheduleCancel(ds.cancel)]]);
  // a bad start text sends nothing
  dump.host.calls.length = 0;
  dump.c.io().setScheduleStart("tomorrow");
  dump.c.io().setScheduleStart("");
  assert.deepEqual(dump.host.calls, []);
});

test("a locked schedule cannot be armed again, and a hand-built bad call is dropped and counted, never sent", () => {
  const ds = DUMP.schedule!;
  const locked = controller("dump", withStates(idleStates(), [[ds.armed, "on"], [ds.start, "2099-01-01 12:00:00"]]));
  locked.c.io().armSchedule();
  locked.c.io().armSchedule();
  assert.deepEqual(locked.host.calls, []);
  const c = controller("dump");
  for (const bad of [
    { domain: "button", service: "press", data: { entity_id: DUMP.start } },
    { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_dump_to_grid_force_restore_original" } },
    { domain: "number", service: "set_value", data: { entity_id: DUMP.stop_soc, value: 5 } },
    { domain: "switch", service: "turn_on", data: { entity_id: "switch.ecco_clock_dongle_gentle_charge_write_enable" } },
  ]) assert.equal(c.c.send(bad), false);
  assert.equal(c.c.dropped, 4);
  assert.deepEqual(c.host.calls, []);
  assert.equal(c.c.send(null), false);
});

// ---- the one declared difference of the schedule arm ---------------------------------------------------------------------------------------------

/**
 * DECLARED DIFFERENCE (session cards lane, 23 Dec 2026): the legacy card arms a schedule on the FIRST tap of Arm schedule (`scheduleArmServiceCall`, one call). The kit needs a second
 * tap inside the 4 second window, with start, power, length and stop level unchanged, and sends the same single call then. It is only ever stricter: the call itself, its entity and its
 * data are the legacy card's, and Cancel, Disarm and End and restore are not touched (Cancel and Disarm stay one tap; End and restore keeps its own two taps).
 */
test("DECLARED DIFFERENCE: the legacy card arms a schedule on the first tap, the kit on the second, with the very same call", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const sched = kind === "dump" ? DUMP.schedule! : FP_SCHEDULE;
    const k = controller(kind, withStates(idleStates(), [[sched.start, "2099-01-01 12:00:00"]]));
    k.c.io().armSchedule();
    assert.deepEqual(k.host.calls, [], `${kind}: the kit sends nothing on the first tap (the legacy card would already have sent ${JSON.stringify(legacyCalls.scheduleArm(sched.armed))})`);
    assert.equal(k.c.armConfirm.confirming, true);
    k.c.io().armSchedule();
    assert.deepEqual(k.host.calls.map(asTriple), [[...legacyCalls.scheduleArm(sched.armed)]], `${kind}: the second tap sends the legacy card's call, nothing more`);
    assert.equal(k.c.armConfirm.confirming, false, "and the window is closed: a third tap is a new first tap");
    k.c.io().armSchedule();
    assert.equal(k.host.calls.length, 1, `${kind}: a third tap sends nothing`);
  }
});

test("the second tap changes nothing else: Disarm and Cancel stay one tap, End and restore keeps its two", () => {
  const armedFp = controller("free_power", withStates(idleStates(), [[FP.write_enable, "on"]]));
  armedFp.c.io().arm();
  assert.deepEqual(armedFp.host.calls.map(asTriple), [[...legacyCalls.toggleArm(FP.write_enable, true)]], "Disarm: one tap");
  const planned = controller("dump", withStates(idleStates(), [[DUMP.schedule!.armed, "on"], [DUMP.schedule!.start, "2099-01-01 12:00:00"]]));
  planned.c.io().cancelSchedule();
  assert.deepEqual(planned.host.calls.map(asTriple), [[...legacyCalls.scheduleCancel(DUMP.schedule!.cancel)]], "Cancel: one tap");
});
