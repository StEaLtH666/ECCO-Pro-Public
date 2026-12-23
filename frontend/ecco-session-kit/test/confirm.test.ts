import { test } from "node:test";
import assert from "node:assert/strict";
import { CONFIRM_WINDOW_MS, createConfirm } from "../src/confirm.ts";
import type { Scheduler } from "../src/confirm.ts";
import { SessionController } from "../src/controller.ts";
import type { ControllerInit } from "../src/controller.ts";
import { PANEL } from "../src/copy.ts";
import { STAGED_TTL_MS } from "../src/staged.ts";
import type { SessionKind, StatesLike } from "../src/types.ts";
import { CONFIG, DUMP, FP, FP_SCHEDULE, NOW, fakeHost, idleStates, withStates } from "./support/fixtures.ts";

function fakeScheduler() {
  let t = 1_000;
  let nextId = 1;
  const timers = new Map<number, { at: number; fn: () => void }>();
  const s: Scheduler & { advance(ms: number, fireTimers?: boolean): void; pending(): number } = {
    now: () => t,
    setTimeout(fn, ms) {
      const id = nextId++;
      timers.set(id, { at: t + ms, fn });
      return id;
    },
    clearTimeout(id) {
      timers.delete(id as number);
    },
    advance(ms, fireTimers = true) {
      t += ms;
      if (!fireTimers) return;
      for (const [id, x] of [...timers]) {
        if (x.at <= t) {
          timers.delete(id);
          x.fn();
        }
      }
    },
    pending: () => timers.size,
  };
  return s;
}

test("the window is the legacy 4 seconds", () => {
  assert.equal(CONFIRM_WINDOW_MS, 4000);
  assert.equal(createConfirm().timeoutMs, 4000);
});

test("the first tap arms, a second tap inside the window confirms and closes it", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  assert.equal(c.confirming, false);
  assert.equal(c.press(), "armed");
  assert.equal(c.confirming, true);
  s.advance(3999);
  assert.equal(c.confirming, true);
  assert.equal(c.press(), "confirmed");
  assert.equal(c.confirming, false);
  assert.equal(s.pending(), 0, "the timer is cleared");
});

test("the window times out by itself and tells the card to redraw", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  let redraws = 0;
  c.onChange = () => void (redraws += 1);
  c.press();
  s.advance(4001);
  assert.equal(c.confirming, false);
  assert.equal(redraws, 1);
  assert.equal(c.press(), "armed", "a tap after the window starts a new one, it never confirms the old one");
});

test("a delayed timer (a background tab) cannot turn a stale first tap into a confirmed one: the clock is checked too", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  c.press();
  s.advance(60_000, false); // the timer never fired
  assert.equal(c.confirming, false);
  assert.equal(c.press(), "armed");
});

test("a change of the visual state drops a pending confirmation, the same state does not", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  let redraws = 0;
  c.onChange = () => void (redraws += 1);
  c.observe("active");
  c.press();
  c.observe("active");
  assert.equal(c.confirming, true);
  c.observe("busy");
  assert.equal(c.confirming, false);
  assert.equal(redraws, 1);
  assert.equal(c.press(), "armed");
});

test("the first observation never drops anything, and reset and dispose clear the timer", () => {
  const s = fakeScheduler();
  const c = createConfirm(4000, s);
  c.press();
  c.observe("active");
  assert.equal(c.confirming, true);
  c.reset();
  assert.equal(c.confirming, false);
  assert.equal(s.pending(), 0);
  c.press();
  c.dispose();
  assert.equal(c.confirming, false);
  assert.equal(s.pending(), 0);
});

// ---- Arm schedule needs a second tap (session cards lane, 23 Dec 2026) ------------------------------------------------------------------------------
//
// The first tap sends nothing and opens the same 4 second window as End and restore; a second tap inside it, with start, power, length and stop level exactly as they were, sends the
// arm. Cancel (and Disarm, and End and restore) are not slowed. Every loop below is bounded by its table.

const DS = DUMP.schedule!;
const FAR = "2099-01-01 12:00:00";
const armCalls = (host: { calls: { domain: string; service: string }[] }) => host.calls.filter((c) => c.domain === "input_boolean" && c.service === "turn_on");

function arming(kind: SessionKind, over: readonly [string, string, Record<string, unknown>?][] = [], init: Partial<ControllerInit> = {}) {
  const sched = kind === "dump" ? DS : FP_SCHEDULE;
  const states: StatesLike = withStates(idleStates(), [[sched.start, FAR], ...over]);
  const host = fakeHost(states, NOW);
  const clock = fakeScheduler();
  const c = new SessionController({ kind, config: () => CONFIG, host, scheduler: clock, ...init });
  return { c, host, clock, sched, states };
}

test("Arm schedule: the first tap sends nothing and opens the window, the second inside it sends the arm once", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const { c, host, sched } = arming(kind);
    c.io().armSchedule();
    assert.deepEqual(host.calls, [], `${kind}: the first tap sends nothing`);
    assert.equal(c.armConfirm.confirming, true);
    assert.equal(c.io().armScheduleConfirming, true, "the panel is told to ask for the second tap");
    assert.equal(c.armConfirm.timeoutMs, 4000, "the same 4 second window as End and restore");
    c.io().armSchedule();
    assert.deepEqual(host.calls, [{ domain: "input_boolean", service: "turn_on", data: { entity_id: sched.armed } }], kind);
    assert.equal(c.armConfirm.confirming, false, "the window is closed by the second tap");
    assert.equal(c.io().armScheduleConfirming, false);
    assert.equal(c.dropped, 0);
    c.io().armSchedule();
    assert.equal(armCalls(host).length, 1, `${kind}: a third tap is a new first tap and sends nothing`);
    c.dispose();
  }
});

test("Arm schedule: the window times out by itself and tells the card to redraw; a tap after it is a new first tap", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const { c, host, clock } = arming(kind);
    c.io().armSchedule();
    const before = host.state.redraws;
    clock.advance(4001);
    assert.equal(c.armConfirm.confirming, false);
    assert.ok(host.state.redraws > before, "the card is told to redraw when the window closes");
    c.io().armSchedule();
    assert.equal(armCalls(host).length, 0, `${kind}: a tap after the window never confirms the old first tap`);
    assert.equal(c.armConfirm.confirming, true, "it is a new first tap");
    c.dispose();
  }
});

test("Arm schedule: a delayed timer (a background tab) cannot turn a stale first tap into an arm: the clock is checked too", () => {
  const { c, host, clock } = arming("dump");
  c.io().armSchedule();
  clock.advance(60_000, false);
  c.io().armSchedule();
  assert.equal(armCalls(host).length, 0);
  assert.equal(c.armConfirm.confirming, true, "a fresh first tap");
  c.dispose();
});

test("Arm schedule: a value changed between the two taps drops the first tap, so the second tap arms nothing it did not show", () => {
  type Change = { name: string; kinds: readonly SessionKind[]; apply: (a: ReturnType<typeof arming>) => void };
  const changes: Change[] = [
    { name: "scheduled power released on its slider", kinds: ["free_power", "dump"], apply: (a) => a.c.io().commit("schedule_power", 3100) },
    { name: "scheduled length released on its slider", kinds: ["free_power", "dump"], apply: (a) => a.c.io().commit("schedule_duration", 90) },
    { name: "scheduled stop level released on its slider", kinds: ["dump"], apply: (a) => a.c.io().commit("schedule_stop_soc", 45) },
    { name: "the power helper changed from outside", kinds: ["free_power", "dump"], apply: (a) => void (a.host.state.states = withStates(a.host.state.states, [[a.sched.power, "2500"]])) },
    { name: "the length helper changed from outside", kinds: ["free_power", "dump"], apply: (a) => void (a.host.state.states = withStates(a.host.state.states, [[a.sched.duration, "75"]])) },
    { name: "the stop level helper changed from outside", kinds: ["dump"], apply: (a) => void (a.host.state.states = withStates(a.host.state.states, [[DS.stop_soc, "55"]])) },
    { name: "the start moved", kinds: ["free_power", "dump"], apply: (a) => void (a.host.state.states = withStates(a.host.state.states, [[a.sched.start, "2099-01-02 13:30:00"]])) },
    { name: "the other feature began to run (the state changes)", kinds: ["free_power", "dump"], apply: (a) => void (a.host.state.states = withStates(a.host.state.states, [[a.c.kind === "dump" ? FP.active : DUMP.active, "on"]])) },
  ];
  assert.ok(changes.length === 8);
  for (const ch of changes) {
    for (const kind of ch.kinds) {
      const a = arming(kind);
      a.c.io().armSchedule();
      assert.equal(a.c.armConfirm.confirming, true, `${ch.name} (${kind}): first tap made`);
      ch.apply(a);
      a.c.io().armSchedule();
      assert.equal(armCalls(a.host).length, 0, `${ch.name} (${kind}): the second tap must not arm`);
      // the changed values now stand as a new first tap (or, when the change made arming impossible, nothing is waiting); a further tap then arms only if it is allowed
      if (a.c.armConfirm.confirming) {
        a.c.io().armSchedule();
        assert.equal(armCalls(a.host).length, 1, `${ch.name} (${kind}): the new first tap can be confirmed`);
      } else assert.equal(armCalls(a.host).length, 0);
      assert.equal(a.c.dropped, 0);
      a.c.dispose();
    }
  }
});

test("Arm schedule: a change with no redraw in between still drops the first tap (the tap judges the page itself)", () => {
  const a = arming("free_power");
  a.c.vm();
  a.c.io().armSchedule();
  a.host.state.states = withStates(a.host.state.states, [[FP_SCHEDULE.power, "1500"]]);
  a.c.io().armSchedule();
  assert.equal(armCalls(a.host).length, 0);
  a.c.dispose();
});

test("Cancel stays one tap: it sends at once, with or without a first tap on Arm schedule waiting, and drops that first tap", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const cancel = kind === "dump" ? DS.cancel : FP_SCHEDULE.cancel;
    const a = arming(kind);
    a.c.io().cancelSchedule();
    assert.deepEqual(a.host.calls, [{ domain: "script", service: "turn_on", data: { entity_id: cancel } }], `${kind}: one tap, no window`);
    a.host.calls.length = 0;
    a.c.io().armSchedule();
    assert.equal(a.c.armConfirm.confirming, true);
    a.c.io().cancelSchedule();
    assert.equal(a.host.calls.length, 1, `${kind}: Cancel is one tap even while the first tap on Arm schedule waits`);
    assert.equal(a.host.calls[0]!.domain, "script");
    assert.equal(a.c.armConfirm.confirming, false, "and that first tap is dropped");
    a.c.io().armSchedule();
    assert.equal(armCalls(a.host).length, 0, "the next tap on Arm schedule is a new first tap");
    a.c.dispose();
  }
});

test("Arm schedule: the other controls are not slowed or hidden by it (Disarm is one tap, End and restore keeps its own two)", () => {
  const armedHost = fakeHost(withStates(idleStates(), [[FP.write_enable, "on"]]), NOW);
  const armed = new SessionController({ kind: "free_power", config: () => CONFIG, host: armedHost, scheduler: fakeScheduler() });
  armed.io().arm();
  assert.deepEqual(armedHost.calls, [{ domain: "switch", service: "turn_off", data: { entity_id: FP.write_enable } }], "Disarm sends on the first tap");
  const running = withStates(idleStates(), [[DUMP.active, "on"], [DUMP.write_enable, "on"], [DUMP.status, "ACTIVE - VERIFIED OK"], [DUMP.ends_at, "2026-12-13 12:00:00"]]);
  const host = fakeHost(running, NOW);
  const c = new SessionController({ kind: "dump", config: () => CONFIG, host, scheduler: fakeScheduler() });
  c.io().tapEnd();
  assert.equal(host.calls.length, 0);
  c.io().tapEnd();
  assert.equal(host.calls.length, 1, "End and restore: still exactly two taps");
  assert.equal(c.armConfirm.confirming, false, "and it never touches the Arm schedule window");
});

test("Arm schedule: a past start, a locked schedule or a missing helper opens no window and sends nothing", () => {
  const past = arming("dump", [[DS.start, "2000-01-01 12:00:00"]]);
  past.c.io().armSchedule();
  past.c.io().armSchedule();
  assert.deepEqual(past.host.calls, []);
  assert.equal(past.c.armConfirm.confirming, false);
  const locked = arming("free_power", [[FP_SCHEDULE.armed, "on"]]);
  locked.c.io().armSchedule();
  locked.c.io().armSchedule();
  assert.deepEqual(locked.host.calls, []);
  assert.equal(locked.c.armConfirm.confirming, false);
  const noHelpers = arming("dump", [[DS.armed, "unavailable"]]);
  noHelpers.c.io().armSchedule();
  noHelpers.c.io().armSchedule();
  assert.deepEqual(noHelpers.host.calls, [], "an arm helper that cannot be read is never armed");
  for (const x of [past, locked, noHelpers]) x.c.dispose();
});

test("Arm schedule: a value that cannot be read holds the arm (no window, no call, a plain reason); the card's own hold does the same, and a hold that appears between the taps drops the first tap", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const sched = kind === "dump" ? DS : FP_SCHEDULE;
    const bad = arming(kind, [[sched.power, "unavailable"]]);
    bad.c.vm();
    assert.equal(bad.c.io().scheduleHold, PANEL.scheduleValueUnreadable, kind);
    bad.c.io().armSchedule();
    bad.c.io().armSchedule();
    assert.deepEqual(bad.host.calls, [], `${kind}: unreadable power`);
    assert.equal(bad.c.armConfirm.confirming, false);
    bad.c.dispose();
  }
  const noStop = arming("dump", [[DS.stop_soc, "unknown"]]);
  noStop.c.io().armSchedule();
  noStop.c.io().armSchedule();
  assert.deepEqual(noStop.host.calls, [], "an unreadable stop level holds a Dump schedule");
  noStop.c.dispose();

  let reason: string | null = "the export power is above the permitted export";
  const held = arming("dump", [], { scheduleBlock: () => reason });
  held.c.vm();
  assert.equal(held.c.io().scheduleHold, reason);
  held.c.io().armSchedule();
  held.c.io().armSchedule();
  assert.deepEqual(held.host.calls, [], "the card's own hold keeps the arm back");
  reason = null;
  held.c.io().armSchedule();
  assert.equal(held.c.armConfirm.confirming, true);
  reason = "the schedule power cap cannot be read";
  held.c.io().armSchedule();
  assert.equal(armCalls(held.host).length, 0, "a hold that appears between the taps stops the second tap");
  assert.equal(held.c.armConfirm.confirming, false);
  held.c.dispose();

  // a card with no hold of its own behaves exactly as the kit alone
  const free = arming("free_power", [], { scheduleBlock: () => null });
  free.c.io().armSchedule();
  free.c.io().armSchedule();
  assert.equal(armCalls(free.host).length, 1);
  free.c.dispose();
});

test("Arm schedule: switching between Now and Later drops a first tap, and dispose clears the timer", () => {
  const a = arming("dump");
  a.c.io().armSchedule();
  a.c.io().setMode("now");
  assert.equal(a.c.armConfirm.confirming, false);
  a.c.io().setMode("later");
  a.c.io().armSchedule();
  assert.equal(armCalls(a.host).length, 0, "the tap after the switch is a new first tap");
  a.c.io().armSchedule();
  assert.equal(armCalls(a.host).length, 1);
  a.c.io().armSchedule();
  a.c.dispose();
  assert.equal(a.c.armConfirm.confirming, false);
});

// ---- a value written but not yet echoed (review SC-3) -------------------------------------------------------------------------------------------------
//
// The line under the button repeats what the HELPERS hold. A value the owner has just chosen is on its way to Home Assistant, so a first tap then would say the old value while the arm that
// follows the write arms the new one. Arm schedule therefore waits ("a change is still being saved") until the helper echoes it, or the 15 second staged limit passes.

test("Arm schedule: a power, length or stop level written and not yet echoed holds the arm; two taps send no arm; after the echo two taps arm and the values are the ones held", () => {
  const writes = [
    { key: "schedule_power", value: 3100, kinds: ["free_power", "dump"], read: (a: ReturnType<typeof arming>) => a.c.vm()!.schedule.powerW },
    { key: "schedule_duration", value: 90, kinds: ["free_power", "dump"], read: (a: ReturnType<typeof arming>) => a.c.vm()!.schedule.durationMin },
    { key: "schedule_stop_soc", value: 45, kinds: ["dump"], read: (a: ReturnType<typeof arming>) => a.c.vm()!.schedule.stopSoc },
  ] as const;
  assert.equal(writes.length, 3);
  for (const w of writes) {
    for (const kind of w.kinds) {
      const a = arming(kind);
      const entity = w.key === "schedule_power" ? a.sched.power : w.key === "schedule_duration" ? a.sched.duration : DS.stop_soc;
      a.c.vm();
      assert.equal(a.c.io().scheduleHold, null, `${w.key} (${kind}): nothing is held before the write`);
      a.c.io().commit(w.key, w.value);
      assert.equal(a.host.calls.length, 1, "the write itself is sent");
      a.c.vm();
      assert.equal(a.c.io().scheduleHold, PANEL.scheduleChangeSaving, `${w.key} (${kind}): held while the helper still holds the old value`);
      a.c.io().armSchedule();
      a.c.io().armSchedule();
      assert.equal(armCalls(a.host).length, 0, `${w.key} (${kind}): two taps with no echo send no arm`);
      assert.equal(a.c.armConfirm.confirming, false, "and no first tap is waiting");
      // Home Assistant echoes the write
      a.host.state.states = withStates(a.host.state.states, [[entity, String(w.value)]]);
      a.c.vm();
      assert.equal(a.c.io().scheduleHold, null, `${w.key} (${kind}): the echo clears the hold`);
      a.c.io().armSchedule();
      assert.equal(armCalls(a.host).length, 0, "the first tap after the echo sends nothing");
      assert.equal(a.c.armConfirm.confirming, true);
      assert.equal(w.read(a), w.value, `${w.key} (${kind}): the value the line would repeat is the one that was written`);
      a.c.io().armSchedule();
      assert.equal(armCalls(a.host).length, 1, `${w.key} (${kind}): the second tap arms`);
      a.c.dispose();
    }
  }
});

test("Arm schedule: a start time written and not yet echoed holds the arm too; the echo, or the 15 second limit, clears the hold", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const a = arming(kind);
    a.c.vm();
    a.c.io().setScheduleStart("2099-01-02T13:30");
    assert.equal(a.host.calls.length, 1, "the start is sent");
    a.c.vm();
    assert.equal(a.c.io().scheduleHold, PANEL.scheduleChangeSaving, `${kind}: held until the helper reports the new start`);
    a.c.io().armSchedule();
    a.c.io().armSchedule();
    assert.equal(armCalls(a.host).length, 0, `${kind}: two taps with no echo send no arm`);
    assert.equal(a.c.armConfirm.confirming, false);
    a.host.state.states = withStates(a.host.state.states, [[a.sched.start, "2099-01-02 13:30:00"]]);
    a.c.vm();
    assert.equal(a.c.io().scheduleHold, null, `${kind}: the echo clears the hold`);
    a.c.io().armSchedule();
    assert.equal(armCalls(a.host).length, 0);
    assert.equal(a.c.armConfirm.confirming, true);
    assert.equal(a.c.vm()!.schedule.startMs, Date.UTC(2099, 0, 2, 13, 30, 0), "the start the line would repeat is the one that was written");
    a.c.io().armSchedule();
    assert.equal(armCalls(a.host).length, 1, `${kind}: the second tap arms`);
    a.c.dispose();

    // never echoed (the write was lost): the card does not wait for ever, and what it then shows is what the helper holds
    const lost = arming(kind);
    lost.c.vm();
    lost.c.io().setScheduleStart("2099-01-02T13:30");
    lost.c.vm();
    assert.equal(lost.c.io().scheduleHold, PANEL.scheduleChangeSaving);
    lost.host.state.nowMs = NOW;
    lost.host.state.nowMs += STAGED_TTL_MS + 1;
    lost.c.vm();
    assert.equal(lost.c.io().scheduleHold, null, `${kind}: released after the staged limit`);
    assert.equal(lost.c.vm()!.schedule.startMs, Date.UTC(2099, 0, 1, 12, 0, 0), "and the start it shows is the helper's, not the one that was lost");
    lost.c.dispose();

    // a start the kit refuses, and a start equal to what the helper holds, hold nothing
    const same = arming(kind);
    same.c.vm();
    same.c.io().setScheduleStart("not a time");
    same.c.io().setScheduleStart("2099-01-01T12:00");
    same.c.vm();
    assert.equal(same.c.io().scheduleHold, null, `${kind}: an unusable or unchanged start is never waited for`);
    same.c.dispose();
  }
});
