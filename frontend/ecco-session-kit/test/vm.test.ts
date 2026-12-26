import { test } from "node:test";
import assert from "node:assert/strict";
import { formatCountdown } from "../../ecco-energy-actions-card/src/utils/time.ts";
import { productionViolations } from "../../ecco-design/src/wording.ts";
import { freePowerDeck, heldPieces } from "../src/deck.ts";
import { gentleHolds, gentleUnreadable, readGentleFlags, siblingVisualState } from "../src/read.ts";
import { stagedValues } from "../src/staged.ts";
import { SESSION_STATES } from "../src/types.ts";
import type { SessionKind, StatesLike } from "../src/types.ts";
import { classifyEnd, deckState, holdReasonsFromInhibit, holdReasonsFromPlan, readPlanHold, readStartInhibit, sessionVM } from "../src/vm.ts";
import type { SessionOptions } from "../src/vm.ts";
import { CONFIG, DUMP, EXTRA, FP, FP_SCHEDULE, NOW, idleStates, withStates } from "./support/fixtures.ts";

const TZ = "Europe/London";
const ds = DUMP.schedule!;

function vmOf(kind: SessionKind, states: StatesLike, opts: SessionOptions = {}, sibling = siblingVisualState(kind, CONFIG, states)) {
  const cfg = kind === "dump" ? DUMP : FP;
  return sessionVM(kind, cfg, kind === "free_power" ? FP_SCHEDULE : undefined, states, sibling, NOW, { timeZone: TZ, ...opts });
}

const base = idleStates();

test("both kinds reach all seven deck states from entity states", () => {
  const fp: Record<string, StatesLike> = {
    idle: base,
    planned: withStates(base, [[FP_SCHEDULE.armed, "on"]]),
    running: withStates(base, [[FP.active, "on"], [FP.write_enable, "on"], [FP.status, "ACTIVE - VERIFIED OK"], [FP.ends_at, "2026-12-13 12:00:00"]]),
    held: withStates(base, [[DUMP.active, "on"]]),
    needs_you: withStates(base, [[FP.status, "OPERATOR DECISION REQUIRED - repeated verify mismatch restoring Free Power; press End Free Power to retry"], [FP.snapshot_valid, "on"]]),
    unknown: withStates(base, [[FP.active, "unavailable"]]),
  };
  for (const [want, states] of Object.entries(fp)) assert.equal(vmOf("free_power", states).state, want, `free_power ${want}`);
  assert.equal(vmOf("free_power", base, { lastEnd: "TELEMETRY LOST - failing closed" }).state, "stopped", "free_power stopped (the caller supplies the reason)");

  const dump: Record<string, StatesLike> = {
    idle: base,
    planned: withStates(base, [[ds.armed, "on"]]),
    running: withStates(base, [[DUMP.active, "on"], [DUMP.write_enable, "on"], [DUMP.status, "ACTIVE - VERIFIED OK; target 2000 W export - TRACKING - battery ceiling 3000 W; Stop SOC 30%"], [DUMP.ends_at, "2026-12-13 12:00:00"]]),
    held: withStates(base, [[FP.active, "on"]]),
    stopped: withStates(base, [[DUMP.last_end_reason as string, "TELEMETRY LOST - failing closed"]]),
    needs_you: withStates(base, [[DUMP.status, "OPERATOR DECISION REQUIRED - automatic recovery is blocked"], [DUMP.snapshot_valid, "on"]]),
    unknown: withStates(base, [[DUMP.snapshot_valid, "unknown"]]),
  };
  for (const [want, states] of Object.entries(dump)) assert.equal(vmOf("dump", states).state, want, `dump ${want}`);
  assert.deepEqual([...SESSION_STATES].sort(), ["held", "idle", "needs_you", "planned", "running", "stopped", "unknown"]);
});

test("the legacy classifiers decide the hardware state; the kit only maps it onto the deck", () => {
  assert.equal(vmOf("free_power", withStates(base, [[FP.operation_in_progress, "on"], [FP.status, "STARTING - taking fresh inverter snapshot"]])).visual, "busy");
  assert.equal(vmOf("free_power", withStates(base, [[FP.active, "on"], [FP.status, "END DEFERRED - another inverter write is active"]])).visual, "deferred");
  assert.equal(vmOf("dump", withStates(base, [[DUMP.snapshot_valid, "on"]])).visual, "deferred", "an outstanding restore obligation with no other word is waiting");
  assert.equal(deckState("busy", "busy", false, "none"), "held");
  assert.equal(deckState("deferred", "deferred", false, "none"), "held");
  assert.equal(deckState("recovery_attention", "recovery_attention", false, "safety"), "needs_you", "attention outranks how the last one ended");
  assert.equal(deckState("unavailable", "unavailable", true, "none"), "unknown", "unreadable outranks a hold");
  assert.equal(deckState("ready", "ready", false, "normal"), "idle", "a normal end is not its own state");
  assert.equal(deckState("armed", "armed", false, "safety"), "idle", "once armed again it is a new intention");
  assert.equal(deckState("ready", "scheduled", true, "none"), "held", "a hold outranks a schedule");
});

test("controls: Start only from armed, End only for a running session, Arm only when idle or armed", () => {
  const armed = vmOf("free_power", withStates(base, [[FP.write_enable, "on"]]));
  assert.deepEqual([armed.canArm, armed.canStart, armed.canEnd, armed.armed], [true, true, false, true]);
  const idle = vmOf("free_power", base);
  assert.deepEqual([idle.canArm, idle.canStart, idle.canEnd], [true, false, false]);
  const running = vmOf("free_power", withStates(base, [[FP.active, "on"], [FP.write_enable, "on"], [FP.status, "ACTIVE - VERIFIED OK"]]));
  assert.deepEqual([running.canArm, running.canStart, running.canEnd], [false, false, true]);
  const busy = vmOf("free_power", withStates(base, [[FP.operation_in_progress, "on"], [FP.status, "RESTORING - confirming live inverter state before writing"]]));
  assert.deepEqual([busy.canArm, busy.canStart, busy.canEnd], [false, false, false]);
  const attention = vmOf("free_power", withStates(base, [[FP.status, "RESTORE BLOCKED - live inverter state matches neither"], [FP.snapshot_valid, "on"]]));
  assert.deepEqual([attention.state, attention.canArm, attention.canStart, attention.canEnd], ["needs_you", false, false, false], "no recovery control: End is not offered for a recovery");
  assert.equal(attention.recovery?.actionable, true, "the legacy presentation is kept for tests");
});

test("the sibling interlock replaces ready and armed, never an own hardware state, and says why in the legacy words", () => {
  const dumpActive = withStates(base, [[DUMP.active, "on"], [DUMP.status, "ACTIVE - VERIFIED OK"]]);
  const fp = vmOf("free_power", dumpActive);
  assert.equal(fp.display, "interlocked");
  assert.equal(fp.state, "held");
  assert.equal(fp.interlockText, "Dump to Grid currently owns inverter control.");
  assert.equal(fp.canStart, false);
  assert.equal(fp.canArm, false);
  const restoring = vmOf("free_power", withStates(base, [[DUMP.operation_in_progress, "on"], [DUMP.status, "RESTORING - confirming"]]));
  assert.equal(restoring.interlockText, "Dump to Grid is restoring inverter state.");
  const recovery = vmOf("dump", withStates(base, [[FP.status, "RECOVERY REQUIRED - saved snapshot found"], [FP.snapshot_valid, "on"]]));
  assert.equal(recovery.interlockText, "Free Power requires recovery before this can be used.");
  // an own state outranks the interlock
  const own = vmOf("free_power", withStates(dumpActive, [[FP.active, "on"], [FP.status, "ACTIVE - VERIFIED OK"]]));
  assert.equal(own.display, "active");
  assert.equal(own.interlocked, false);
  // fields are disabled while interlocked (the legacy sliders)
  assert.equal(fp.fields.every((f) => f.disabled), true);
});

test("Gentle holding the inverter interlocks both features, and an unreadable Gentle flag is 'cannot tell', not 'free'", () => {
  const flags = (a: string, s: string, o: string) => withStates(base, [[EXTRA.gentle!.active!, a], [EXTRA.gentle!.snapshot_valid!, s], [EXTRA.gentle!.operation_in_progress!, o]]);
  for (const kind of ["free_power", "dump"] as const) {
    for (const states of [flags("on", "off", "off"), flags("off", "on", "off"), flags("off", "off", "on")]) {
      const f = readGentleFlags(EXTRA.gentle, states);
      assert.equal(gentleHolds(f), true);
      const vm = vmOf(kind, states, { gentle: f });
      assert.equal(vm.state, "held");
      assert.equal(vm.interlockText, "Gentle Charging holds the inverter.");
      assert.equal(vm.canStart, false);
      assert.equal(vm.canArm, false);
    }
    const unreadable = flags("off", "unavailable", "off");
    const f = readGentleFlags(EXTRA.gentle, unreadable);
    assert.equal(gentleUnreadable(f), true);
    const vm = vmOf(kind, unreadable, { gentle: f });
    assert.equal(vm.state, "held");
    assert.equal(vm.interlockText, "ECCO cannot tell who holds the inverter. Nothing new will start.");
    const clear = vmOf(kind, flags("off", "off", "off"), { gentle: readGentleFlags(EXTRA.gentle, flags("off", "off", "off")) });
    assert.equal(clear.state, "idle");
  }
  assert.equal(readGentleFlags(undefined, base), null);
  assert.equal(readGentleFlags({}, base), null);
  assert.equal(gentleHolds(null), false);
});

test("what holds a start comes from the dongle's own inhibit list: most important first, Gentle-only tokens ignored, unknown tokens never printed", () => {
  assert.deepEqual(holdReasonsFromInhibit(undefined), []);
  assert.deepEqual(holdReasonsFromInhibit([]), []);
  assert.deepEqual(holdReasonsFromInhibit(["HOLD_BATTERY", "RECOVERY_LATCH"]), ["a recovery is open", "Hold battery is on"]);
  assert.deepEqual(holdReasonsFromInhibit(["PROFILE_MISMATCH"]), [], "the live match is a Gentle rule only");
  assert.deepEqual(holdReasonsFromInhibit(["R_SOMETHING"]), ["a start condition is not met"]);
  assert.deepEqual(holdReasonsFromInhibit(null), ["the start conditions cannot be checked right now"], "unreadable is a hold, never 'free'");
  for (const t of ["RECOVERY_LATCH", "SKIP_TONIGHT", "HOLD_BATTERY", "PREPARE_POWER_CUT", "PROFILE_NOT_VALID", "SUPERVISION_NOT_STABLE", "DEADMAN_SUSPECT", "CT_UNTRUSTED", "OTHER_LEASE"]) {
    const [reason] = holdReasonsFromInhibit([t]);
    assert.ok(reason && productionViolations(reason).length === 0, `${t}: ${reason}`);
  }
  const s = withStates(base, [[EXTRA.start_inhibit!, "SKIP_TONIGHT,PREPARE_POWER_CUT"]]);
  const vm = vmOf("dump", s, { startInhibit: readStartInhibit(s, EXTRA.start_inhibit) });
  assert.equal(vm.state, "held");
  assert.deepEqual(vm.holdReasons, ["Skip tonight is on", "Prepare for power cut is on"]);
  assert.equal(vm.canStart, false);
  assert.equal(vm.canArm, false, "no new Arm while held");
  assert.equal(vm.startOffWhy, "Skip tonight is on");
  assert.equal(readStartInhibit(s, undefined), undefined);
  assert.equal(readStartInhibit(withStates(s, [[EXTRA.start_inhibit!, "unavailable"]]), EXTRA.start_inhibit), null);
  assert.deepEqual(readStartInhibit(withStates(s, [[EXTRA.start_inhibit!, "NONE"]]), EXTRA.start_inhibit), []);
});

test("an armed feature can still be disarmed while held; the hold does not apply while a session runs", () => {
  const s = withStates(base, [[DUMP.write_enable, "on"], [EXTRA.start_inhibit!, "RECOVERY_LATCH"]]);
  const vm = vmOf("dump", s, { startInhibit: readStartInhibit(s, EXTRA.start_inhibit) });
  assert.equal(vm.state, "held");
  assert.equal(vm.armed, true);
  assert.equal(vm.canArm, true, "Disarm stays");
  assert.equal(vm.canStart, false);
  const running = withStates(s, [[DUMP.active, "on"], [DUMP.status, "ACTIVE - VERIFIED OK"]]);
  const r = vmOf("dump", running, { startInhibit: ["HOLD_BATTERY"] });
  assert.equal(r.state, "running");
  assert.deepEqual(r.holdReasons, [], "a hold never stops a running session");
});

test("the plan hold (Dump to Grid only): held names, unreadable fails closed, clear is nothing", () => {
  const held = withStates(base, [[EXTRA.plan_export_hold!, "held", { held_by: ["hold_battery", "prepare_power_cut"] }]]);
  assert.deepEqual(readPlanHold(held, EXTRA.plan_export_hold), { status: "held", by: ["Hold battery is on", "Prepare for power cut is on"] });
  assert.deepEqual(readPlanHold(withStates(base, [[EXTRA.plan_export_hold!, "held", { held_by: "skip_tonight, nonsense" }]]), EXTRA.plan_export_hold).by, ["Skip tonight is on", "an override is on"]);
  assert.deepEqual(readPlanHold(withStates(base, [[EXTRA.plan_export_hold!, "held"]]), EXTRA.plan_export_hold).by, ["an override is on"]);
  assert.equal(readPlanHold(withStates(base, [[EXTRA.plan_export_hold!, "weird"]]), EXTRA.plan_export_hold).status, "held", "any word but clear is a hold");
  assert.equal(readPlanHold(withStates(base, [[EXTRA.plan_export_hold!, "unknown"]]), EXTRA.plan_export_hold).status, "unreadable");
  assert.equal(readPlanHold({}, EXTRA.plan_export_hold).status, "unreadable");
  assert.equal(readPlanHold(base, undefined).status, "unconfigured");
  assert.deepEqual(holdReasonsFromPlan({ status: "unreadable", by: [] }), ["the overrides cannot be read, so ECCO will not start an export"]);
  assert.deepEqual(holdReasonsFromPlan({ status: "clear", by: [] }), []);
  const hold = readPlanHold(held, EXTRA.plan_export_hold);
  const dump = vmOf("dump", held, { planHold: hold });
  assert.equal(dump.state, "held");
  assert.deepEqual(dump.holdReasons, ["Hold battery is on", "Prepare for power cut is on"]);
  const fp = vmOf("free_power", held, { planHold: hold });
  assert.equal(fp.state, "idle", "the plan hold does not bind a Free Power start");
});

test("Dump to Grid has no Start without its guarded script, and the card's own pre-check can switch Start off with a reason", () => {
  const noScript = sessionVM("dump", { ...DUMP, guarded_start: undefined }, undefined, withStates(base, [[DUMP.write_enable, "on"]]), null, NOW, { timeZone: TZ });
  assert.equal(noScript.canStart, false);
  assert.equal(noScript.canArm, true, "an arm that is already on can always be turned off");
  assert.equal(noScript.startOffWhy, "the guarded start is not set up");
  const idleNoScript = sessionVM("dump", { ...DUMP, guarded_start: undefined }, undefined, base, null, NOW, { timeZone: TZ });
  assert.equal(idleNoScript.canArm, false, "a new arm is no use without a start");
  const block = vmOf("dump", withStates(base, [[DUMP.write_enable, "on"]]), { startBlock: "the stop level is below your reserve" });
  assert.equal(block.state, "idle");
  assert.equal(block.canStart, false);
  assert.equal(block.canArm, true);
  assert.equal(block.startOffWhy, "the stop level is below your reserve");
  assert.equal(vmOf("free_power", withStates(base, [[FP.write_enable, "on"]])).canStart, true, "Free Power needs no guarded script");
});

test("fields: an unreadable entity is null (never 0 and never the minimum), staged values win, attributes may be numeric strings", () => {
  const s = withStates(base, [[DUMP.export_power, "unavailable", { min: "500", max: "9000", step: "50" }], [DUMP.stop_soc, "30", { min: 10, max: 90, step: 1 }]]);
  const vm = vmOf("dump", s);
  const power = vm.fields.find((f) => f.key === "power")!;
  assert.deepEqual([power.value, power.entityValue, power.min, power.max, power.step], [null, null, 500, 9000, 50]);
  const staged = stagedValues();
  staged.set("stop_soc", 25, NOW);
  const withPending = vmOf("dump", s, { staged });
  assert.equal(withPending.fields.find((f) => f.key === "stop_soc")!.value, 25);
  assert.equal(withPending.fields.find((f) => f.key === "stop_soc")!.entityValue, 30);
  const missing = vmOf("dump", { ...s, [DUMP.duration]: undefined });
  const dur = missing.fields.find((f) => f.key === "duration")!;
  assert.equal(dur.value, null);
  assert.equal(dur.disabled, true);
  assert.deepEqual([dur.min, dur.max, dur.step], [1, 240, 1], "legacy fallbacks");
});

test("the schedule: banner only on the CONFIRMED arm, the start in the owner's zone, Arm only for a future start", () => {
  const off = vmOf("free_power", base);
  assert.equal(off.schedule.banner, false);
  assert.equal(off.schedule.startText, "Sun 13 Dec 12:00");
  assert.equal(off.schedule.startsIn, "1h 0m");
  assert.equal(off.schedule.canArm, true);
  assert.equal(off.schedule.datetimeLocal, "2026-12-13T12:00");
  assert.equal(off.schedule.minDatetimeLocal, "2026-12-13T11:00");
  const unreadable = vmOf("free_power", withStates(base, [[FP_SCHEDULE.armed, "unavailable"]]));
  assert.equal(unreadable.schedule.banner, false, "unknown is not armed here, and not a confirmed schedule");
  assert.equal(unreadable.schedule.armedRaw, null);
  const armed = vmOf("free_power", withStates(base, [[FP_SCHEDULE.armed, "on"]]));
  assert.equal(armed.schedule.banner, true);
  assert.equal(armed.schedule.locked, true);
  assert.equal(armed.schedule.canArm, false);
  assert.equal(armed.schedule.fields.every((f) => f.disabled), true, "fields lock while armed");
  const past = vmOf("free_power", withStates(base, [[FP_SCHEDULE.start, "2026-12-13 10:00:00"]]));
  assert.equal(past.schedule.canArm, false);
  assert.equal(past.schedule.startsIn, null);
  // the schedule only ever upgrades plain ready: a manual arm shows as armed
  assert.equal(vmOf("free_power", withStates(base, [[FP_SCHEDULE.armed, "on"], [FP.write_enable, "on"]])).display, "armed");
  // the schedule power ceiling is lowered to the status sensor's effective limit, never raised
  const p = off.schedule.fields.find((f) => f.key === "schedule_power")!;
  assert.equal(p.max, 6000);
  const raised = vmOf("free_power", withStates(base, [[FP_SCHEDULE.status, "IDLE", { effective_power_limit_w: 20000 }]]));
  assert.equal(raised.schedule.fields.find((f) => f.key === "schedule_power")!.max, 8000);
});

test("Dump to Grid scheduling needs all its helpers; a failed start counts as a warning", () => {
  const ok = vmOf("dump", base);
  assert.equal(ok.schedule.helpersAvailable, true);
  assert.equal(ok.schedule.canArm, true);
  assert.equal(ok.schedule.stopSoc, 30);
  const missingStop = vmOf("dump", { ...base, [ds.stop_soc]: undefined });
  assert.equal(missingStop.schedule.helpersAvailable, false);
  assert.equal(missingStop.schedule.canArm, false);
  const failed = vmOf("dump", withStates(base, [[ds.last_result, "FAILED TO START - a charging slot overlaps"]]));
  assert.equal(failed.schedule.rejected, true);
  assert.equal(vmOf("dump", withStates(base, [[ds.last_result, "BLOCKED - x"]])).schedule.blocked, true);
});

test("a running session shows the LATCHED values and the dongle's own timer, never the staged numbers", () => {
  const s = withStates(base, [
    [DUMP.active, "on"], [DUMP.status, "ACTIVE - VERIFIED OK; target 1800 W export - TRACKING - battery ceiling 3000 W; Stop SOC 35%"],
    [DUMP.ends_at, "2026-12-13 11:25:00"], [DUMP.export_power, "9999"], [DUMP.stop_soc, "11"], [DUMP.active_export_power as string, "unknown"], [DUMP.active_stop_soc as string, "unavailable"],
  ]);
  const vm = vmOf("dump", s);
  assert.equal(vm.state, "running");
  assert.equal(vm.latchedPowerW, 1800, "from the status text when the sensor is unknown");
  assert.equal(vm.latchedStopSoc, 35);
  assert.equal(vm.countdown, formatCountdown(Date.UTC(2026, 11, 13, 11, 25, 0), NOW));
  assert.equal(vm.countdown, "25m 00s");
  assert.equal(vm.endsClock, "11:25");
  assert.equal(vm.batterySoc, 52);
  const sensor = vmOf("dump", withStates(s, [[DUMP.active_export_power as string, "2000"], [DUMP.active_stop_soc as string, "30"]]));
  assert.deepEqual([sensor.latchedPowerW, sensor.latchedStopSoc], [2000, 30]);
  const none = vmOf("dump", withStates(s, [[DUMP.status, "ACTIVE - VERIFIED OK"]]));
  assert.deepEqual([none.latchedPowerW, none.latchedStopSoc], [null, null], "no latched value anywhere: null, never the staged number");
  const past = vmOf("dump", withStates(s, [[DUMP.ends_at, "2026-12-13 10:00:00"]]));
  assert.equal(past.countdown, null, "a passed end time is not a negative countdown");
});

test("how the last session ended, in the owner's words", () => {
  const cases: [string | undefined, string, string | null][] = [
    ["STOP SOC REACHED", "normal", "stop level reached"],
    ["DURATION EXPIRED", "normal", "time reached"],
    ["manual End button", "normal", "you ended it"],
    ["TELEMETRY LOST - failing closed", "safety", "stopped for safety"],
    ["CONFIG READBACK STALE - failing closed", "safety", "stopped for safety"],
    ["POWER RUNAWAY", "safety", "stopped for safety"],
    ["ESP RESTARTED DURING LEASE - ended, not resumed", "safety", "stopped for safety"],
    ["something new", "unknown", null],
    ["unknown", "none", null],
    ["", "none", null],
    [undefined, "none", null],
  ];
  for (const [text, kind, words] of cases) {
    const e = classifyEnd(text);
    assert.deepEqual([e.kind, e.words], [kind, words], String(text));
    if (words) assert.equal(productionViolations(words).length, 0);
  }
  // a normal end is shown as the idle state with the reason, not as its own state
  const vm = vmOf("dump", withStates(base, [[DUMP.last_end_reason as string, "STOP SOC REACHED"]]));
  assert.equal(vm.state, "idle");
  assert.equal(vm.lastEnd.words, "stop level reached");
});

test("the failure line of a recovery is Production words or nothing, and its action is never offered", () => {
  const blocked = vmOf("free_power", withStates(base, [[FP.status, "RECOVERY BLOCKED - durable recovery state UNKNOWN"], [FP.snapshot_valid, "off"]]));
  assert.equal(blocked.state, "needs_you");
  assert.equal(blocked.recovery?.actionable, false);
  if (blocked.failureLine !== null) assert.deepEqual(productionViolations(blocked.failureLine), []);
  const noSnap = vmOf("free_power", withStates(base, [[FP.status, "START FAILED - could not capture complete inverter snapshot"], [FP.snapshot_valid, "off"]]));
  if (noSnap.failureLine !== null) assert.deepEqual(productionViolations(noSnap.failureLine), []);
  for (const vm of [blocked, noSnap]) {
    assert.equal(vm.canEnd, false);
    assert.equal(vm.canStart, false);
  }
});

test("Free Power's seven headlines are the deck's, word for word", () => {
  const run = (states: StatesLike, o: SessionOptions = {}, ctx = {}) => freePowerDeck(vmOf("free_power", states, o), { timeZone: TZ, ...ctx });
  assert.deepEqual(run(base), { headline: "No charging session is running.", detail: ["Free Power: ready."] });
  const planned = run(withStates(base, [[FP_SCHEDULE.armed, "on"], [FP_SCHEDULE.start, "2026-12-13 13:30:00"], [FP_SCHEDULE.power, "5000"], [FP_SCHEDULE.duration, "60"]]));
  assert.equal(planned.headline, "Free Power starts Sun 13 Dec 13:30: 5.0 kW for 1 h.");
  assert.equal(planned.detail[0], "Starts in 2h 30m. Your original settings are saved when it starts and put back when it ends.");
  const running = run(withStates(base, [[FP.active, "on"], [FP.status, "ACTIVE - VERIFIED OK"], [FP.ends_at, "2026-12-13 11:40:00"]]), {}, { measuredW: 3000 });
  assert.equal(running.headline, "Free Power charging: 3.0 kW, 40m 00s left, ends 11:40.");
  assert.equal(running.detail[0], "Your original settings are saved and will be put back at the end. It runs until the timer ends; there is no stop at a battery level.");
  const held = run(withStates(base, [[DUMP.active, "on"], [DUMP.status, "ACTIVE - VERIFIED OK"]]));
  assert.equal(held.headline, "Held: another operation holds the inverter.");
  assert.deepEqual(held.detail, ["Nothing is charging.", "Dump to Grid currently owns inverter control."]);
  assert.equal(run(base, { lastEnd: "TELEMETRY LOST - failing closed" }).headline, "Free Power ended: stopped for safety.");
  const needs = run(withStates(base, [[FP.status, "OPERATOR DECISION REQUIRED - x"], [FP.snapshot_valid, "on"]]));
  assert.equal(needs.headline, "Free Power needs you. Your settings may not be back to normal and ECCO will not retry by itself.");
  assert.equal(needs.detail[0], "New sessions are blocked. If grid charging is still running, use STOP GRID CHARGING at the top. Recovery: Geek dashboard, Recovery.");
  const unknown = run(withStates(base, [[FP.active, "unavailable"]]));
  assert.equal(unknown.headline, "Free Power cannot be read right now. Nothing will start.");
  assert.deepEqual(unknown.detail, ["Values show --, never 0."]);
  // a measured power the card cannot read is "--", never 0 and never the staged number
  assert.match(run(withStates(base, [[FP.active, "on"], [FP.status, "ACTIVE - VERIFIED OK"], [FP.ends_at, "2026-12-13 11:40:00"]]), {}, { measuredW: null }).headline, /charging: --,/);
});

test("held pieces: the phrase and the sentences, for each cause", () => {
  assert.equal(heldPieces(vmOf("free_power", withStates(base, [[FP.operation_in_progress, "on"], [FP.status, "STARTING - x"]]))).reason, "the inverter is busy");
  assert.equal(heldPieces(vmOf("free_power", withStates(base, [[FP.active, "on"], [FP.status, "END DEFERRED - another inverter write is active"]]))).reason, "waiting for the inverter");
  const two = heldPieces(vmOf("dump", base, { startInhibit: ["SKIP_TONIGHT", "HOLD_BATTERY", "CT_UNTRUSTED"] }));
  assert.equal(two.reason, "Skip tonight is on (and 2 more)");
  assert.deepEqual(two.extra, ["Hold battery is on. The grid measurement is not trusted."]);
});

test("Free Power's running headline says the end the way Dump to Grid does: time left and end, or when it was due, or nothing, never a dash", () => {
  const run = (ends: string, measuredW: number | null = 3000) => freePowerDeck(vmOf("free_power", withStates(base, [[FP.active, "on"], [FP.status, "ACTIVE - VERIFIED OK"], [FP.ends_at, ends]])), { timeZone: TZ, measuredW }).headline;
  assert.equal(run("2026-12-13 11:40:00"), "Free Power charging: 3.0 kW, 40m 00s left, ends 11:40.");
  // the end has passed: nothing is left to count, so the sentence says when it was due
  assert.equal(run("2026-12-13 10:00:00"), "Free Power charging: 3.0 kW. It was due to end at 10:00.");
  // an end time that is not a time (the sensor says Inactive, unknown or unavailable): neither is said
  for (const bad of ["Inactive", "unknown", "unavailable", ""]) assert.equal(run(bad), "Free Power charging: 3.0 kW.", JSON.stringify(bad));
  for (const ends of ["2026-12-13 11:40:00", "2026-12-13 10:00:00", "Inactive"]) {
    const h = run(ends);
    assert.doesNotMatch(h, /-- left|ends --|null|undefined/, h);
    assert.deepEqual(productionViolations(h), [], h);
  }
});
