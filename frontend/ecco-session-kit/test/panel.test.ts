// The two panels, rendered to a tree (no DOM): what they print, which controls they offer in each of the seven states, and that every handler
// reaches the controller and nothing else. Structure and text only: layout, styling and real event dispatch are UNPROVEN offline.
import { test } from "node:test";
import assert from "node:assert/strict";
import { ICON_NAMES } from "../../ecco-design/src/icons.ts";
import { lintCopy, productionViolations } from "../../ecco-design/src/wording.ts";
import { SessionController } from "../src/controller.ts";
import type { PanelIO } from "../src/controller.ts";
import { isSessionCall } from "../src/calls.ts";
import type { Scheduler } from "../src/confirm.ts";
import type { SessionKind, StatesLike } from "../src/types.ts";
import { PANEL_ICONS, plainResult } from "../src/view/parts.ts";
import { dumpPanel } from "../src/view/dumpPanel.ts";
import type { DumpPanelSlots } from "../src/view/dumpPanel.ts";
import { freePowerPanel } from "../src/view/freePowerPanel.ts";
import { byAct, all, controlNames, fire, isDisabled, render, text, texts } from "./support/walk.ts";
import type { El } from "./support/walk.ts";
import { CONFIG, DUMP, EXTRA, FP, FP_SCHEDULE, NOW, fakeHost, idleStates, withStates } from "./support/fixtures.ts";

const ds = DUMP.schedule!;
const noTimers: Scheduler = { now: () => 0, setTimeout: () => 0, clearTimeout: () => undefined };
const slots: DumpPanelSlots = { reserve: { pct: 20, text: "Your reserve is 20 %." }, bannerLine: (vm) => `Export starts ${vm.schedule.startText}.` };

function open(kind: SessionKind, states: StatesLike, mode: "now" | "later" = "now") {
  const host = fakeHost(states, NOW, "Europe/London");
  const c = new SessionController({ kind, config: () => CONFIG, extra: () => EXTRA, host, scheduler: noTimers });
  c.mode = mode;
  const vm = c.vm()!;
  const io: PanelIO = c.io();
  const tree = render(kind === "dump" ? dumpPanel(vm, io, slots) : freePowerPanel(vm, io));
  return { c, host, vm, io, tree };
}

const STATES: Record<string, { fp: StatesLike; dump: StatesLike }> = {
  idle: { fp: idleStates(), dump: idleStates() },
  armed: { fp: withStates(idleStates(), [[FP.write_enable, "on"]]), dump: withStates(idleStates(), [[DUMP.write_enable, "on"]]) },
  planned: { fp: withStates(idleStates(), [[FP_SCHEDULE.armed, "on"], [FP_SCHEDULE.start, "2099-01-01 12:00:00"]]), dump: withStates(idleStates(), [[ds.armed, "on"], [ds.start, "2099-01-01 12:00:00"]]) },
  running: {
    fp: withStates(idleStates(), [[FP.active, "on"], [FP.write_enable, "on"], [FP.status, "ACTIVE - VERIFIED OK"], [FP.ends_at, "2026-12-13 12:00:00"]]),
    dump: withStates(idleStates(), [[DUMP.active, "on"], [DUMP.write_enable, "on"], [DUMP.status, "ACTIVE - VERIFIED OK"], [DUMP.ends_at, "2026-12-13 12:00:00"]]),
  },
  held: { fp: withStates(idleStates(), [[DUMP.active, "on"]]), dump: withStates(idleStates(), [[FP.active, "on"]]) },
  heldArmed: { fp: withStates(idleStates(), [[DUMP.active, "on"], [FP.write_enable, "on"]]), dump: withStates(idleStates(), [[EXTRA.start_inhibit!, "RECOVERY_LATCH"], [DUMP.write_enable, "on"]]) },
  stopped: { fp: idleStates(), dump: withStates(idleStates(), [[DUMP.last_end_reason as string, "TELEMETRY LOST - failing closed"]]) },
  needs_you: {
    fp: withStates(idleStates(), [[FP.status, "OPERATOR DECISION REQUIRED - x"], [FP.snapshot_valid, "on"]]),
    dump: withStates(idleStates(), [[DUMP.status, "OPERATOR DECISION REQUIRED - x"], [DUMP.snapshot_valid, "on"]]),
  },
  unknown: { fp: withStates(idleStates(), [[FP.active, "unavailable"]]), dump: withStates(idleStates(), [[DUMP.active, "unavailable"]]) },
};

test("each panel offers, in each state, exactly the controls the deck names", () => {
  const acts = (tree: El) => all(tree, (e) => "data-act" in e.attrs).map((e) => e.attrs["data-act"]).sort();
  for (const kind of ["free_power", "dump"] as const) {
    const pick = (s: string) => (kind === "dump" ? STATES[s]!.dump : STATES[s]!.fp);
    assert.deepEqual(acts(open(kind, pick("idle")).tree), ["arm", "mode-later", "mode-now", "start"], `${kind} idle`);
    assert.deepEqual(acts(open(kind, pick("armed")).tree), ["arm", "mode-later", "mode-now", "start"], `${kind} armed`);
    assert.deepEqual(acts(open(kind, pick("planned")).tree), ["arm", "cancel-schedule", "mode-later", "mode-now", "start"], `${kind} planned`);
    assert.deepEqual(acts(open(kind, pick("running")).tree), ["end"], `${kind} running: only End and restore`);
    assert.deepEqual(acts(open(kind, pick("held")).tree), [], `${kind} held: none needed`);
    assert.deepEqual(acts(open(kind, pick("heldArmed")).tree), ["arm", "start"], `${kind} held and armed: Disarm, with Start off`);
    assert.deepEqual(acts(open(kind, pick("needs_you")).tree), [], `${kind} needs you: no recovery control`);
    assert.deepEqual(acts(open(kind, pick("unknown")).tree), [], `${kind} unknown: no control`);
    assert.deepEqual(acts(open(kind, pick("stopped")).tree), ["arm", "mode-later", "mode-now", "start"], `${kind} stopped`);
  }
});

test("Start is a quiet outlined tile (disabled) unless armed and free, with the reason beside it", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const idle = open(kind, kind === "dump" ? STATES.idle!.dump : STATES.idle!.fp);
    assert.equal(isDisabled(byAct(idle.tree, "start")!), true);
    assert.equal(isDisabled(byAct(idle.tree, "arm")!), false);
    const armed = open(kind, kind === "dump" ? STATES.armed!.dump : STATES.armed!.fp);
    assert.equal(isDisabled(byAct(armed.tree, "start")!), false);
    assert.match(text(armed.tree), /Armed\. Ready to start\./);
    assert.equal(text(byAct(armed.tree, "arm")!), "Disarm");
    const held = open(kind, kind === "dump" ? STATES.heldArmed!.dump : STATES.heldArmed!.fp);
    assert.equal(isDisabled(byAct(held.tree, "start")!), true);
    assert.match(text(held.tree), /Start is off: /);
  }
  assert.equal(text(byAct(open("free_power", STATES.idle!.fp).tree, "arm")!), "Arm Free Power");
  assert.equal(text(byAct(open("dump", STATES.idle!.dump).tree, "arm")!), "Arm Dump to Grid");
});

test("an unreadable slider prints -- (never 0 and never its minimum) and is disabled", () => {
  const s = withStates(idleStates(), [[DUMP.export_power, "unavailable", { min: 500, max: 8000, step: 100 }]]);
  const { tree } = open("dump", s);
  const field = all(tree, (e) => e.attrs["data-field"] === "power")[0]!;
  assert.match(text(field), /--/);
  assert.doesNotMatch(text(field), /\b0\b|500/);
  const input = all(field, (e) => e.tag === "input")[0]!;
  assert.equal(isDisabled(input), true);
});

test("the stop-level slider carries the read-only reserve mark inside its range, and none when the reserve cannot be placed", () => {
  const { tree } = open("dump", STATES.idle!.dump);
  const marks = all(tree, (e) => e.tag === "i" && e.attrs["class"] === "ecco-slider__mark");
  assert.equal(marks.length, 1);
  assert.equal(marks[0]!.attrs["style"], "--ecco-mark:12.5", "20 % on a 10 to 90 track is 12.5 % along it");
  assert.match(text(tree), /Your reserve is 20 %\./);
  const none = render(dumpPanel(open("dump", STATES.idle!.dump).vm, open("dump", STATES.idle!.dump).io, { ...slots, reserve: { pct: null, text: null } }));
  assert.equal(all(none, (e) => e.attrs["class"] === "ecco-slider__mark").length, 0);
  const outside = render(dumpPanel(open("dump", STATES.idle!.dump).vm, open("dump", STATES.idle!.dump).io, { ...slots, reserve: { pct: 5, text: "x" } }));
  assert.equal(all(outside, (e) => e.attrs["class"] === "ecco-slider__mark").length, 0, "a reserve below the slider's range has no mark");
  // the mark is information: it is not a control
  assert.equal(all(tree, (e) => e.attrs["class"] === "ecco-slider__mark").every((e) => e.attrs["aria-hidden"] === "true"), true);
});

test("held explains itself; refusals are shown only as the answer to a Start this page sent", () => {
  const h = open("free_power", STATES.held!.fp);
  assert.match(text(h.tree), /Held: another operation holds the inverter\./);
  assert.match(text(h.tree), /Dump to Grid currently owns inverter control\./);
  // a refusal
  const armed = withStates(idleStates(), [[DUMP.write_enable, "on"]]);
  const host = fakeHost(armed, NOW, "Europe/London");
  const c = new SessionController({ kind: "dump", config: () => CONFIG, extra: () => EXTRA, host, scheduler: noTimers });
  c.io().start();
  assert.equal(host.calls.length, 1);
  assert.doesNotMatch(text(render(dumpPanel(c.vm()!, c.io(), slots))), /Not started/);
  assert.match(text(render(dumpPanel(c.vm()!, c.io(), slots))), /Waiting for the dongle to answer/);
  host.state.states = withStates(armed, [[EXTRA.request_ack!, "seq=7;feat=DUMP;res=REFUSED;rc=R_START_SUPERVISION_NOT_STABLE;up=99"], [DUMP.write_enable, "off"]]);
  const after = text(render(dumpPanel(c.vm()!, c.io(), slots)));
  assert.match(after, /Not started: the Home Assistant link is not steady yet\./);
});

test("LATER: the start time, the scheduled values, Arm schedule; fields lock while armed", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const s = kind === "dump" ? STATES.idle!.dump : STATES.idle!.fp;
    const later = open(kind, s, "later");
    const start = all(later.tree, (e) => e.attrs["data-field"] === "schedule_start")[0]!;
    assert.equal(start.attrs["type"], "datetime-local");
    assert.equal(start.bound[".value"], kind === "dump" ? "2026-12-13T16:30" : "2026-12-13T12:00");
    assert.equal(isDisabled(byAct(later.tree, "arm-schedule")!), false);
    const locked = open(kind, kind === "dump" ? withStates(s, [[ds.armed, "on"]]) : withStates(s, [[FP_SCHEDULE.armed, "on"]]), "later");
    assert.equal(isDisabled(byAct(locked.tree, "arm-schedule")!), true);
    assert.match(text(locked.tree), /Fields are locked while this schedule is armed/);
    assert.equal(isDisabled(all(locked.tree, (e) => e.attrs["data-field"] === "schedule_start")[0]!), true);
  }
  const dumpLater = open("dump", STATES.idle!.dump, "later");
  assert.ok(all(dumpLater.tree, (e) => e.attrs["data-field"] === "schedule_stop_soc").length === 1, "the scheduled stop level has its own slider");
  assert.equal(all(dumpLater.tree, (e) => e.attrs["class"] === "ecco-slider__mark").length, 1, "and the reserve mark");
});

test("duration chips follow the entity's own range and step; the current one is pressed", () => {
  const s = withStates(idleStates(), [[DUMP.duration, "60", { min: 10, max: 120, step: 10 }]]);
  const chips = all(open("dump", s).tree, (e) => e.attrs["data-minutes"] !== undefined);
  assert.deepEqual(chips.map((e) => e.attrs["data-minutes"]), ["30", "60", "120"]);
  assert.deepEqual(chips.map((e) => e.attrs["aria-pressed"]), ["false", "true", "false"]);
  assert.deepEqual(chips.map((e) => text(e)), ["30 min", "1 h", "2 h"]);
});

test("every handler the panels draw reaches the controller, and every call it sends passes the allow-list", () => {
  for (const kind of ["free_power", "dump"] as const) {
    for (const name of Object.keys(STATES)) {
      for (const mode of ["now", "later"] as const) {
        const states = kind === "dump" ? STATES[name]!.dump : STATES[name]!.fp;
        const { c, host, tree } = open(kind, states, mode);
        for (const el of all(tree, (e) => Object.keys(e.bound).some((k) => k.startsWith("@")))) {
          if (isDisabled(el)) continue;
          if (el.bound["@click"]) fire(el, "click");
          if (el.tag === "input" && el.attrs["type"] === "range") {
            fire(el, "input", el.attrs["max"]);
            fire(el, "change", el.attrs["max"]);
          } else if (el.tag === "input" && el.attrs["type"] === "datetime-local") fire(el, "change", "2099-02-03T04:05");
        }
        assert.equal(c.dropped, 0, `${kind} ${name} ${mode}: a handler built a call the allow-list refuses`);
        for (const call of host.calls) assert.equal(isSessionCall(call, CONFIG), true, `${kind} ${name} ${mode}: ${JSON.stringify(call)}`);
      }
    }
  }
});

test("the text of every panel, in every state, passes the Production lint; no recovery word and no second STOP anywhere", () => {
  for (const kind of ["free_power", "dump"] as const) {
    for (const name of Object.keys(STATES)) {
      for (const mode of ["now", "later"] as const) {
        const { tree } = open(kind, kind === "dump" ? STATES[name]!.dump : STATES[name]!.fp, mode);
        for (const t of [...texts(tree), ...controlNames(tree)]) assert.deepEqual(productionViolations(t), [], `${kind} ${name}: "${t}"`);
        const all_ = text(tree);
        assert.doesNotMatch(all_, /Force|Accept|Arm Recovery|Restore Original|Retry|STOP GRID CHARGING/i, `${kind} ${name}`);
      }
    }
  }
});

test("the schedule helper's own answers become plain sentences, never shouted codes or jargon", () => {
  assert.equal(plainResult("ARMED"), "Schedule armed.");
  assert.equal(plainResult("CANCELLED"), "Schedule cancelled.");
  assert.equal(plainResult("STARTED OK"), "Started.");
  assert.equal(plainResult("FAILED TO START - a charging TOU slot overlaps"), "Failed to start. Nothing was changed.");
  assert.equal(plainResult("REJECTED - the start is in the past"), "Not armed: the start is in the past");
  assert.equal(plainResult("REJECTED - write-enable switch is on"), "Home Assistant did not carry this out. Nothing was changed.", "a reason with a forbidden word is not printed");
  assert.equal(plainResult("BLOCKED - Dump to Grid owns the inverter"), "Not armed: Dump to Grid owns the inverter");
  assert.equal(plainResult(""), null);
  assert.equal(plainResult("unknown"), null);
  assert.equal(plainResult(undefined), null);
  assert.equal(plainResult("SOMETHING NEW"), null, "an unrecognised shouted word is not printed");
  assert.equal(plainResult("Waiting for the next slot"), "Waiting for the next slot");
});

test("the icons the panels draw all exist in the design sprite", () => {
  for (const n of PANEL_ICONS) assert.ok((ICON_NAMES as readonly string[]).includes(n), n);
  assert.deepEqual(lintCopy({ x: "ok" }), []);
});

// ---- Arm schedule: the second tap, and what the panel says back after the first -------------------------------------------------------------------------

/** Draw the panel again from the same controller (a redraw after a tap). */
function again(c: SessionController, kind: SessionKind, mode: "now" | "later" = "later") {
  c.mode = mode;
  const vm = c.vm()!;
  const io = c.io();
  return render(kind === "dump" ? dumpPanel(vm, io, slots) : freePowerPanel(vm, io));
}
const summaryOf = (t: El): El[] => all(t, (e) => e.attrs["data-notice"] === "arm-summary");
const SUMMARY = {
  free_power: "Check before arming: starts Sun 13 Dec 12:00, 5.0 kW for 1 h. It runs until the timer ends. Nothing is sent until you tap again.",
  dump: "Check before arming: starts Sun 13 Dec 16:30, exports 2.0 kW down to 30 %, for up to 40 min. Nothing is sent until you tap again.",
} as const;

test("Arm schedule: the first tap asks for a second and repeats start, power, length and stop level; the second tap arms; nothing is drawn before the first tap", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const o = open(kind, kind === "dump" ? STATES.idle!.dump : STATES.idle!.fp, "later");
    const before = byAct(o.tree, "arm-schedule")!;
    assert.equal(text(before), "Arm schedule", kind);
    assert.equal(isDisabled(before), false);
    assert.equal(summaryOf(o.tree).length, 0, "no summary before the first tap");
    fire(before, "click");
    assert.deepEqual(o.host.calls, [], `${kind}: the first tap sends no service call`);
    const waiting = again(o.c, kind);
    assert.equal(text(byAct(waiting, "arm-schedule")!), "Tap again to arm.", kind);
    assert.equal(isDisabled(byAct(waiting, "arm-schedule")!), false, "the button stays a button: nothing is hidden");
    assert.equal(summaryOf(waiting).length, 1);
    assert.equal(text(summaryOf(waiting)[0]!), SUMMARY[kind], kind);
    assert.equal(summaryOf(waiting)[0]!.attrs["role"], "status");
    for (const t of texts(waiting)) assert.deepEqual(productionViolations(t), [], `${kind}: "${t}"`);
    fire(byAct(waiting, "arm-schedule")!, "click");
    assert.equal(o.host.calls.length, 1, `${kind}: the second tap sends the one arm`);
    assert.deepEqual([o.host.calls[0]!.domain, o.host.calls[0]!.service], ["input_boolean", "turn_on"]);
    const done = again(o.c, kind);
    assert.equal(text(byAct(done, "arm-schedule")!), "Arm schedule", "the label goes back once the second tap is used");
    assert.equal(summaryOf(done).length, 0);
    assert.equal(o.c.dropped, 0);
  }
});

test("Arm schedule: a changed value drops the first tap and the summary, and the next summary shows the new value", () => {
  const o = open("free_power", STATES.idle!.fp, "later");
  fire(byAct(o.tree, "arm-schedule")!, "click");
  assert.equal(summaryOf(again(o.c, "free_power")).length, 1);
  o.io.commit("schedule_power", 3100);
  const dropped = again(o.c, "free_power");
  assert.equal(text(byAct(dropped, "arm-schedule")!), "Arm schedule", "the first tap does not survive a changed value");
  assert.equal(summaryOf(dropped).length, 0);
  // Home Assistant echoes the new value; the next first tap says it back
  o.host.state.states = withStates(o.host.state.states, [[FP_SCHEDULE.power, "3100", { min: 500, max: 8000, step: 100 }]]);
  fire(byAct(again(o.c, "free_power"), "arm-schedule")!, "click");
  assert.match(text(summaryOf(again(o.c, "free_power"))[0]!), /starts Sun 13 Dec 12:00, 3\.1 kW for 1 h\./);
  assert.equal(o.host.calls.filter((c) => c.domain === "input_boolean").length, 0, "still nothing armed");
});

test("Arm schedule: Cancel is drawn and sends in one tap whatever the Arm schedule button is waiting for", () => {
  for (const kind of ["free_power", "dump"] as const) {
    const o = open(kind, kind === "dump" ? STATES.planned!.dump : STATES.planned!.fp, "later");
    const cancel = byAct(o.tree, "cancel-schedule")!;
    assert.equal(text(cancel), "Cancel", kind);
    assert.equal(isDisabled(cancel), false);
    fire(cancel, "click");
    assert.equal(o.host.calls.length, 1, `${kind}: one tap`);
    assert.equal(o.host.calls[0]!.domain, "script");
    assert.equal(text(byAct(again(o.c, kind), "cancel-schedule")!), "Cancel", "its label never changes into a second-tap prompt");
  }
});

test("Arm schedule: a held arm is the quiet disabled tile with the reason beside it, and a tap on it still sends nothing", () => {
  const host = fakeHost(STATES.idle!.dump, NOW, "Europe/London");
  const c = new SessionController({ kind: "dump", config: () => CONFIG, extra: () => EXTRA, host, scheduler: noTimers, scheduleBlock: () => "the export power is above the permitted export" });
  const t = again(c, "dump");
  const btn = byAct(t, "arm-schedule")!;
  assert.equal(isDisabled(btn), true);
  assert.equal(text(btn), "Arm schedule");
  assert.match(text(t), /Arm schedule is off: the export power is above the permitted export\./);
  fire(btn, "click");
  fire(btn, "click");
  assert.deepEqual(host.calls, []);
  assert.deepEqual(texts(t).flatMap((x) => productionViolations(x)), []);
  // an unreadable scheduled value holds it too, in the kit's own words
  const bad = open("free_power", withStates(STATES.idle!.fp, [[FP_SCHEDULE.power, "unavailable"]]), "later");
  assert.equal(isDisabled(byAct(bad.tree, "arm-schedule")!), true);
  assert.match(text(bad.tree), /Arm schedule is off: a scheduled value cannot be read\./);
});
