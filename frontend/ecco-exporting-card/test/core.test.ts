// The Exporting card as a whole, without a DOM: the template of every state, what it offers, what each control sends, and what it never draws.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { lintCopy, productionViolations } from "../../ecco-design/src/wording.ts";
import { isSessionCall } from "../../ecco-session-kit/src/calls.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";
import { all, byAct, controlNames, fire, isDisabled, render, text, texts } from "../../ecco-session-kit/test/support/walk.ts";
import type { El } from "../../ecco-session-kit/test/support/walk.ts";
import { STUB_CONFIG, configIds, normaliseConfig } from "../src/config.ts";
import { ExportingCore } from "../src/core.ts";
import * as copy from "../src/copy.ts";
import { EFFECTIVE_RESERVE_ID, EXPORT_HOLD_ID } from "../src/model/reserve.ts";
import { LIMIT_ATTRS, LIMIT_SOURCE_IDS } from "../src/model/limits.ts";
import type { ExportingConfig } from "../src/config.ts";
import { CFG, CONFIG, DUMP, EXTRA, GUARDED_ID, NOW, RUNNING, TZ, ds, fakeHost, noTimers, states, withStates } from "./support/fixtures.ts";

const RESERVE_LINE = "Your reserve is a planning limit inside ECCO. It is not a guaranteed emergency reserve: the house can still use the battery below it, and it does nothing if Home Assistant fails.";

function open(s: StatesLike, cfg = CFG) {
  const host = fakeHost(s, NOW, TZ);
  const core = new ExportingCore(host, noTimers);
  core.setConfig(cfg);
  const tree = (): El => render(core.template());
  return { core, host, tree };
}

const SCENES: Record<string, StatesLike> = {
  idle: states(),
  armed: states([[DUMP.write_enable, "on"]]),
  planned: states([[ds.armed, "on"], [ds.start, "2099-01-01 12:00:00"]]),
  running: states(RUNNING),
  held: states([[EXTRA.plan_export_hold!, "held", { held_by: ["prepare_power_cut"] }]]),
  heldArmed: states([[EXTRA.plan_export_hold!, "held", { held_by: ["prepare_power_cut"] }], [DUMP.write_enable, "on"]]),
  stopped: states([[DUMP.last_end_reason as string, "TELEMETRY LOST - failing closed"]]),
  needs_you: states([[DUMP.status, "OPERATOR DECISION REQUIRED - x"], [DUMP.snapshot_valid, "on"]]),
  unknown: states([[DUMP.active, "unavailable"]]),
};

test("closed by default when idle: a 76 px head with the headline, the detail and the reserve sentence, and an expander", () => {
  const { tree } = open(SCENES.idle!);
  const t = tree();
  assert.equal(all(t, (e) => e.attrs["data-section"] === "body").length, 0);
  const head = text(all(t, (e) => e.attrs["class"] === "ecco-master__main")[0]!);
  assert.match(head, /^Nothing is exporting\. Dump to Grid exports stored battery energy to the grid, down to the level you choose\. Your reserve is a planning limit, not a guaranteed emergency reserve\.$/);
  const x = byAct(t, "toggle")!;
  assert.equal(x.attrs["aria-expanded"], "false");
  assert.equal(x.attrs["aria-label"], "Show the controls");
  assert.equal(isDisabled(x), false);
  assert.equal(text(all(t, (e) => e.attrs["data-pill"] !== undefined)[0]!), "Ready");
});

test("the expander opens and closes the body; a running or failed card is forced open and the expander is off", () => {
  const { core, tree } = open(SCENES.idle!);
  fire(byAct(tree(), "toggle")!, "click");
  assert.equal(all(tree(), (e) => e.attrs["data-section"] === "body").length, 1);
  assert.equal(byAct(tree(), "toggle")!.attrs["aria-expanded"], "true");
  fire(byAct(tree(), "toggle")!, "click");
  assert.equal(all(tree(), (e) => e.attrs["data-section"] === "body").length, 0);
  assert.equal(core.userOpen, false);
  for (const name of ["running", "needs_you"]) {
    const o = open(SCENES[name]!);
    const t = o.tree();
    assert.equal(all(t, (e) => e.attrs["data-section"] === "body").length, 1, name);
    assert.equal(isDisabled(byAct(t, "toggle")!), true, name);
    fire(byAct(t, "toggle")!, "click");
    assert.equal(all(o.tree(), (e) => e.attrs["data-section"] === "body").length, 1, `${name} cannot be closed`);
  }
  // pinned by configuration
  assert.equal(all(open(SCENES.idle!, { ...CFG, open: true }).tree(), (e) => e.attrs["data-section"] === "body").length, 1);
  assert.equal(all(open(SCENES.armed!, { ...CFG, open: false }).tree(), (e) => e.attrs["data-section"] === "body").length, 0);
  // ...but a running session or one that needs you is never hidden, not even by a configuration that pins the card shut
  for (const name of ["running", "needs_you"]) {
    const o = open(SCENES[name]!, { ...CFG, open: false });
    assert.equal(all(o.tree(), (e) => e.attrs["data-section"] === "body").length, 1, `${name} is shown although the configuration says closed`);
  }
});

test("armed, scheduled, held and ended open by themselves; unknown stays closed", () => {
  for (const [name, want] of [["armed", 1], ["planned", 1], ["held", 1], ["heldArmed", 1], ["stopped", 1], ["idle", 0], ["unknown", 0]] as const) {
    assert.equal(all(open(SCENES[name]!).tree(), (e) => e.attrs["data-section"] === "body").length, want, name);
  }
});

test("the reserve line stands ONCE per card, word for word, next to the stop-level slider when there is one", () => {
  for (const name of Object.keys(SCENES)) {
    for (const pinned of [true, undefined] as const) {
      const t = open(SCENES[name]!, { ...CFG, open: pinned }).tree();
      const lines = all(t, (e) => e.attrs["data-safety"] === "reserve-line");
      const bodyShown = all(t, (e) => e.attrs["data-section"] === "body").length === 1;
      assert.equal(lines.length, bodyShown ? 1 : 0, `${name} ${String(pinned)}`);
      if (lines[0]) assert.equal(text(lines[0]), RESERVE_LINE);
      // "not a guaranteed emergency reserve" is said once on the whole card, head and body together
      const said = (text(t).match(/not a guaranteed emergency reserve/g) ?? []).length;
      assert.ok(said <= 1, `${name}: said ${said} times`);
    }
  }
  // idle and open: the line sits right under the stop-level slider, before the duration
  const t = open(SCENES.idle!, { ...CFG, open: true }).tree();
  const order = all(t, (e) => e.attrs["data-field"] === "stop_soc" || e.attrs["data-safety"] === "reserve-line" || e.attrs["data-field-chips"] === "duration").map((e) => e.attrs["data-field"] ?? e.attrs["data-safety"] ?? e.attrs["data-field-chips"]);
  assert.deepEqual(order, ["stop_soc", "reserve-line", "duration"]);
});

test("the read-only reserve mark is on the stop-level track, in the amber of the reserve, and it is not a control", () => {
  const t = open(SCENES.armed!).tree();
  const marks = all(t, (e) => e.attrs["class"] === "ecco-slider__mark");
  assert.equal(marks.length, 1);
  assert.equal(marks[0]!.attrs["style"], "--ecco-mark:12.5");
  assert.match(text(t), /The amber mark on the slider is your reserve \(20 %\)\./);
  assert.equal(Object.keys(marks[0]!.bound).length, 0, "no handler on the mark");
  const noReserve = open(withStates(SCENES.armed!, [[EFFECTIVE_RESERVE_ID, "unavailable"]])).tree();
  assert.equal(all(noReserve, (e) => e.attrs["class"] === "ecco-slider__mark").length, 0);
  assert.match(text(noReserve), /Your reserve cannot be read right now\./);
});

test("Start is off, with the reason, when the stop level is below the reserve or the reserve cannot be read; the card writes no reserve", () => {
  const below = open(withStates(SCENES.armed!, [[DUMP.stop_soc, "15"]])).tree();
  assert.equal(isDisabled(byAct(below, "start")!), true);
  assert.match(text(below), /Start is off: the stop level is below your reserve \(20 %\)\./);
  const unreadable = open(withStates(SCENES.armed!, [[EFFECTIVE_RESERVE_ID, "unknown"]])).tree();
  assert.equal(isDisabled(byAct(unreadable, "start")!), true);
  assert.match(text(unreadable), /Start is off: your reserve cannot be read\./);
  const fine = open(SCENES.armed!).tree();
  assert.equal(isDisabled(byAct(fine, "start")!), false);
  // no input of the card is bound to the reserve, and no label offers to set it
  assert.doesNotMatch(controlNames(fine).join("|"), /reserve/i);
});

test("arm, Start now, End and restore send exactly the guarded calls (Start only through the guarded script)", () => {
  const idle = open(SCENES.idle!, { ...CFG, open: true });
  fire(byAct(idle.tree(), "arm")!, "click");
  assert.deepEqual(idle.host.calls, [{ domain: "switch", service: "turn_on", data: { entity_id: DUMP.write_enable } }]);
  const armed = open(SCENES.armed!);
  fire(byAct(armed.tree(), "start")!, "click");
  assert.deepEqual(armed.host.calls, [{ domain: "script", service: "turn_on", data: { entity_id: GUARDED_ID } }]);
  const running = open(SCENES.running!);
  fire(byAct(running.tree(), "end")!, "click");
  assert.equal(running.host.calls.length, 0, "one tap sends nothing");
  assert.equal(text(byAct(running.tree(), "end")!), "Tap again to confirm.");
  fire(byAct(running.tree(), "end")!, "click");
  assert.deepEqual(running.host.calls, [{ domain: "button", service: "press", data: { entity_id: DUMP.end_restore } }]);
  // without its guarded script the card never starts an export
  const noScript = open(withStates(SCENES.armed!, []), { ...CFG, dump_to_grid: { ...DUMP, guarded_start: undefined } });
  const t = noScript.tree();
  assert.equal(isDisabled(byAct(t, "start")!), true);
  assert.match(text(t), /Start is off: the guarded start is not set up\./);
});

test("the dongle's refusal is shown as the answer to THIS page's Start, in plain words, and the guarded script's refusal too", () => {
  const o = open(SCENES.armed!);
  fire(byAct(o.tree(), "start")!, "click");
  o.host.state.states = withStates(SCENES.armed!, [[EXTRA.request_ack!, "seq=9;feat=DUMP;res=REFUSED;rc=R_DUMP_START_CLOCK_MARGIN;up=5"], [DUMP.write_enable, "off"]]);
  assert.match(text(o.tree()), /Not started: a cheap-rate charging slot starts within 5 minutes\./);
  const s = open(SCENES.armed!);
  fire(byAct(s.tree(), "start")!, "click");
  s.host.state.states = withStates(SCENES.armed!, [["input_text.ecco_plan_last_result", "REFUSED STOP_SOC_BELOW_RESERVE - low"], [DUMP.write_enable, "off"]]);
  assert.match(text(s.tree()), /Not started: the stop level is below your reserve\./);
  // an old refusal that was there before the press is never shown
  const old = open(withStates(SCENES.armed!, [[EXTRA.request_ack!, "seq=1;feat=DUMP;res=REFUSED;rc=R_START_SKIP_TONIGHT;up=5"]]));
  assert.doesNotMatch(text(old.tree()), /Not started/);
});

test("VD-05: the guarded script's START_BUTTON_UNAVAILABLE refusal has its own sentence (it fell back to the unknown-refusal text on 9a8ef71)", () => {
  const u = open(SCENES.armed!);
  fire(byAct(u.tree(), "start")!, "click");
  u.host.state.states = withStates(SCENES.armed!, [["input_text.ecco_plan_last_result", "REFUSED START_BUTTON_UNAVAILABLE - The dongle's Dump to Grid start button is unavailable (the dongle is not answering), so nothing was pressed and Dump to Grid was not started."], [DUMP.write_enable, "off"]]);
  assert.match(text(u.tree()), /Not started: the dongle is not answering, so nothing was pressed\./);
  assert.doesNotMatch(text(u.tree()), /Not started: refused, retry later/, "not the generic unknown-refusal text");
  // every refusal code the guarded script can write has a sentence in the card (the list of codes is read from the package, so a new code cannot be forgotten again)
  const pkg = readFileSync(new URL("../../../home-assistant/packages/ecco_dump_to_grid_guarded_start.yaml", import.meta.url), "utf8");
  const codes = [...pkg.matchAll(/-%\}([A-Z][A-Z0-9_]+)\|/g)].map((m) => m[1]!);
  assert.ok(codes.length >= 7, `the package names its refusal codes (${codes.join(", ")})`);
  for (const c of codes) assert.ok(copy.SCRIPT_REFUSALS[c], `${c} has a sentence`);
  assert.ok(Object.keys(copy.SCRIPT_REFUSALS).every((c) => codes.includes(c)), "and the card names no code the script does not write");
});

test("every handler the card draws, in every state and mode, reaches the controller and every call passes the allow-list", () => {
  for (const name of Object.keys(SCENES)) {
    for (const mode of ["now", "later"] as const) {
      const o = open(SCENES[name]!, { ...CFG, open: true });
      o.core.ctl!.mode = mode;
      const t = o.tree();
      for (const el of all(t, (e) => Object.keys(e.bound).some((k) => k.startsWith("@")))) {
        if (isDisabled(el)) continue;
        if (el.bound["@click"]) fire(el, "click");
        if (el.tag === "input" && el.attrs["type"] === "range") {
          fire(el, "input", el.attrs["max"]);
          fire(el, "change", el.attrs["max"]);
        } else if (el.tag === "input" && el.attrs["type"] === "datetime-local") fire(el, "change", "2099-02-03T04:05");
      }
      assert.equal(o.core.ctl!.dropped, 0, `${name} ${mode}`);
      for (const c of o.host.calls) assert.equal(isSessionCall(c, CONFIG), true, `${name} ${mode}: ${JSON.stringify(c)}`);
      // and only the kinds of call a master card may make, never a number to the reserve, never the Gentle or recovery controls
      for (const c of o.host.calls) assert.ok(["switch.turn_on", "switch.turn_off", "button.press", "script.turn_on", "number.set_value", "input_boolean.turn_on", "input_datetime.set_datetime", "input_number.set_value"].includes(`${c.domain}.${c.service}`), JSON.stringify(c));
    }
  }
});

test("the stop-level slider can only be moved inside the dongle's range, and never writes the reserve", () => {
  const o = open(SCENES.armed!, { ...CFG, open: true });
  const stop = all(o.tree(), (e) => e.tag === "input" && e.attrs["aria-label"]?.startsWith("Stop at battery level"))[0]!;
  assert.deepEqual([stop.attrs["min"], stop.attrs["max"], stop.attrs["step"]], ["10", "90", "1"]);
  fire(stop, "change", "35");
  assert.deepEqual(o.host.calls.map((c) => [c.domain, c.service, c.data]), [["number", "set_value", { entity_id: DUMP.stop_soc, value: 35 }]]);
  // the staged value shows at once
  assert.match(text(all(o.tree(), (e) => e.attrs["data-field"] === "stop_soc")[0]!), /35 %/);
  // the entity echo clears it, a later change shows
  o.host.state.states = withStates(SCENES.armed!, [[DUMP.stop_soc, "35"]]);
  o.core.compute();
  o.host.state.states = withStates(SCENES.armed!, [[DUMP.stop_soc, "40"]]);
  assert.match(text(all(o.tree(), (e) => e.attrs["data-field"] === "stop_soc")[0]!), /40 %/);
});

test("the text of every state passes the Production lint; there is no STOP button, no recovery control and no second stop", () => {
  for (const name of Object.keys(SCENES)) {
    for (const pinned of [true, undefined] as const) {
      const t = open(SCENES[name]!, { ...CFG, open: pinned }).tree();
      for (const s of [...texts(t), ...controlNames(t)]) assert.deepEqual(productionViolations(s), [], `${name}: "${s}"`);
      assert.equal(all(t, (e) => e.tag === "button" && /STOP GRID CHARGING/i.test(text(e))).length, 0, `${name}: the one STOP is the strip's`);
      assert.doesNotMatch(text(t), /Force|Accept|Arm Recovery|Restore Original|Retry End/i);
    }
  }
  assert.deepEqual(lintCopy({ ...copy }).filter((l) => !l.includes("R_RAISE")), []);
});

test("unknown shows no number and no control; needs you offers no recovery control", () => {
  const unknown = open(SCENES.unknown!, { ...CFG, open: true }).tree();
  assert.equal(all(unknown, (e) => e.tag === "button" && e.attrs["data-act"] !== "toggle").length, 0);
  assert.equal(all(unknown, (e) => e.tag === "input").length, 0);
  assert.equal(all(unknown, (e) => e.attrs["data-figure"] !== undefined).length, 0);
  const needs = open(SCENES.needs_you!).tree();
  assert.equal(all(needs, (e) => e.tag === "button" && e.attrs["data-act"] !== "toggle").length, 0);
  assert.equal(needs.children.length > 0, true);
  assert.equal(all(needs, (e) => e.attrs["role"] === "alert").length, 1, "the loud state is announced as an alert");
});

test("a surface of dock is its own heavy glass root; flat paints its own card", () => {
  const dock = open(SCENES.idle!, { ...CFG, surface: "dock" }).tree();
  assert.equal(dock.children.some((c) => typeof c !== "string" && c.tag === "section" && /ecco-dock/.test(c.attrs["class"] ?? "")), true);
  const flat = open(SCENES.idle!).tree();
  assert.equal(flat.children.some((c) => typeof c !== "string" && c.tag === "ha-card" && /ecco-card/.test(c.attrs["class"] ?? "")), true);
});

test("the card reads exactly the entities it is configured with plus the plan backend's two, all of them entity ids", () => {
  const ids = configIds(CFG, [EFFECTIVE_RESERVE_ID, EXPORT_HOLD_ID]);
  assert.ok(ids.includes(DUMP.stop_soc) && ids.includes(EFFECTIVE_RESERVE_ID) && ids.includes(EXTRA.request_ack!));
  assert.equal(new Set(ids).size, ids.length);
  for (const id of ids) assert.match(id, /^[a-z_]+\.[a-z0-9_]+$/);
  assert.equal(new ExportingCore(fakeHost({}, NOW)).ids().length, 0, "nothing before a configuration");
});

test("configuration: a plain Error names the first problem", () => {
  assert.throws(() => normaliseConfig(null), /invalid configuration/);
  assert.throws(() => normaliseConfig({}), /`dump_to_grid:` entity mapping is required/);
  assert.throws(() => normaliseConfig({ dump_to_grid: { ...DUMP, stop_soc: "nope" } }), /dump_to_grid\.stop_soc must be an entity id/);
  assert.throws(() => normaliseConfig({ dump_to_grid: { ...DUMP, guarded_start: "button.x" } }), /guarded_start must be a script id/);
  assert.throws(() => normaliseConfig({ dump_to_grid: DUMP, sources: { grid_power: "x" } }), /sources\.grid_power/);
  assert.throws(() => normaliseConfig({ dump_to_grid: DUMP, surface: "wall" }), /surface must be/);
  assert.throws(() => normaliseConfig({ dump_to_grid: DUMP, open: "yes" }), /open must be/);
  assert.equal(normaliseConfig({ dump_to_grid: DUMP }).dump_to_grid, DUMP);
  assert.doesNotThrow(() => normaliseConfig(STUB_CONFIG));
});

test("the render discipline: a time tick is asked for only while a countdown or a schedule is on screen", () => {
  assert.equal(open(SCENES.idle!).core.needsTick(), false);
  assert.equal(open(SCENES.running!).core.needsTick(), true);
  assert.equal(open(SCENES.planned!).core.needsTick(), true);
  assert.equal(open(SCENES.unknown!).core.needsTick(), false);
});

test("running: the level bar shows the battery against the stop level and the reserve, as read-only marks with a text equivalent", () => {
  const t = open(SCENES.running!).tree();
  const bar = all(t, (e) => e.attrs["data-figure"] === "level-bar")[0]!;
  const track = all(bar, (e) => e.attrs["class"] === "ecco-bar")[0]!;
  assert.equal(track.attrs["role"], "img");
  assert.equal(track.attrs["aria-label"], "Battery level 52 %, the export stops at 30 %, your reserve is 20 %");
  assert.deepEqual(all(bar, (e) => /ecco-slider__mark/.test(e.attrs["class"] ?? "")).map((e) => e.attrs["style"]), ["--ecco-mark:30.0", "--ecco-mark:20.0"]);
  assert.equal(all(bar, (e) => Object.keys(e.bound).length > 0).length, 0, "no handler on a read-only bar");
  assert.equal(all(open(SCENES.idle!, { ...CFG, open: true }).tree(), (e) => e.attrs["data-figure"] === "level-bar").length, 0);
});

// ---- the export limits on the card (session cards lane) ---------------------------------------------------------------------------------------------------

const LIM = LIMIT_SOURCE_IDS;
type Put = [string, string, Record<string, unknown>?];
const LCFG: ExportingConfig = { ...CFG, sources: { ...CFG.sources, limits_state: LIM.limits_state, ceiling_assessment: LIM.ceiling_assessment, schedule_power_cap: LIM.schedule_power_cap, schedule_gate: LIM.schedule_gate } };

/** The four sensors as the YAML makes them, calm by default: VALID, 3.0 kW permitted, 3.0 kW ceiling, at the proven 3.0 kW, a schedule cap of 2.9 kW, the gate CLEAR. */
function limitPuts(o: { state?: string; permitted?: unknown; ceiling?: unknown; assessment?: string; proven?: unknown; cap?: string; gate?: string } = {}): Put[] {
  return [
    [LIM.limits_state, o.state ?? "VALID", { [LIMIT_ATTRS.permitted]: o.permitted ?? "3000", [LIMIT_ATTRS.ceiling]: o.ceiling ?? "3000" }],
    [LIM.ceiling_assessment, o.assessment ?? "AT PROVEN LEVEL", { [LIMIT_ATTRS.proven]: o.proven ?? "3000", [LIMIT_ATTRS.ceiling]: o.ceiling ?? "3000" }],
    [LIM.schedule_power_cap, o.cap ?? "2900"],
    [LIM.schedule_gate, o.gate ?? "CLEAR"],
  ];
}
const limited = (name: string, put: Put[] = limitPuts()): StatesLike => withStates(SCENES[name]!, put);
const sectionCount = (t: El, section: string): number => all(t, (e) => e.attrs["data-section"] === section).length;
const sectionNode = (t: El): El => all(t, (e) => e.attrs["data-section"] === "limits")[0]!;

test("the limits block: the four figures, read-only, with one line that says they are the dongle's own limits; the card never claims to be the limit", () => {
  const t = open(limited("idle"), { ...LCFG, open: true }).tree();
  assert.equal(sectionCount(t, "limits"), 1);
  const rows = all(t, (e) => e.attrs["data-limit"] !== undefined);
  assert.deepEqual(rows.map((r) => r.attrs["data-limit"]), ["permitted", "ceiling", "proven", "cap"]);
  assert.deepEqual(rows.map((r) => text(all(r, (e) => e.attrs["data-state"] !== undefined)[0]!)), ["3.0 kW", "3.0 kW", "3.0 kW", "2.9 kW"]);
  assert.match(text(rows[0]!), /Permitted export Reported/);
  assert.match(text(rows[2]!), /Proven level Setting, your record of the highest supervised test/);
  const note = all(t, (e) => e.attrs["data-limits-note"] !== undefined);
  assert.equal(note.length, 1);
  assert.match(text(note[0]!), /dongle's own limits.*only shows them and holds Start back.*the dongle and Home Assistant do the checking/);
  assert.equal(all(sectionNode(t), (e) => Object.keys(e.bound).length > 0).length, 0, "no handler anywhere in the limits block");
  for (const s of texts(sectionNode(t))) assert.deepEqual(productionViolations(s), [], `"${s}"`);
  assert.doesNotMatch(text(sectionNode(t)), /Ready|guarantee|sensor\.|ecco_/);
  // not set: the figure says so, and why it matters
  const notSet = open(limited("idle", limitPuts({ state: "NOT CONFIGURED", permitted: "0" })), { ...LCFG, open: true }).tree();
  assert.match(text(all(notSet, (e) => e.attrs["data-limit"] === "permitted")[0]!), /The dongle refuses every start until it is set\..*Not set/);
});

test("the limits block is drawn once in every state that shows figures, and nowhere for unknown or needs you; a card without the sources draws none", () => {
  for (const name of Object.keys(SCENES)) {
    const want = name === "unknown" || name === "needs_you" ? 0 : 1;
    assert.equal(sectionCount(open(limited(name), { ...LCFG, open: true }).tree(), "limits"), want, name);
    assert.equal(sectionCount(open(SCENES[name]!, { ...CFG, open: true }).tree(), "limits"), 0, `${name}: an old configuration has no limits block`);
  }
});

test("the card is only ever stricter: with the limits in order every state offers the same pill and the same controls as before; with them bad, never a control more", () => {
  const acts = (t: El): string[] => all(t, (e) => "data-act" in e.attrs).map((e) => e.attrs["data-act"] as string).sort();
  const enabled = (t: El): string[] => all(t, (e) => "data-act" in e.attrs && !isDisabled(e)).map((e) => e.attrs["data-act"] as string).sort();
  const pillOf = (t: El): string => text(all(t, (e) => e.attrs["data-pill"] !== undefined)[0]!);
  // the schedule gate speaks only for a schedule (a manual start has its own checks), so its answer may leave a manual start Ready
  const bad: { put: Put[]; manualStartHeld: boolean }[] = [
    { put: limitPuts({ state: "INVALID" }), manualStartHeld: true },
    { put: limitPuts({ state: "unavailable" }), manualStartHeld: true },
    { put: limitPuts({ cap: "-1" }), manualStartHeld: true },
    { put: limitPuts({ ceiling: "8000", assessment: "ABOVE PROVEN LEVEL" }), manualStartHeld: true },
    { put: limitPuts({ gate: "POWER_ABOVE_CAP" }), manualStartHeld: false },
  ];
  for (const name of Object.keys(SCENES)) {
    for (const mode of ["now", "later"] as const) {
      const old = open(SCENES[name]!, { ...CFG, open: true });
      old.core.ctl!.mode = mode;
      const oldTree = old.tree();
      const ok = open(limited(name), { ...LCFG, open: true });
      ok.core.ctl!.mode = mode;
      const okTree = ok.tree();
      assert.equal(pillOf(okTree), pillOf(oldTree), `${name} ${mode}: the same pill`);
      assert.deepEqual(acts(okTree), acts(oldTree), `${name} ${mode}: the same controls`);
      assert.deepEqual(enabled(okTree), enabled(oldTree), `${name} ${mode}: the same controls enabled`);
      for (const { put, manualStartHeld } of bad) {
        const b = open(limited(name, put), { ...LCFG, open: true });
        b.core.ctl!.mode = mode;
        const bt = b.tree();
        const was = enabled(oldTree);
        for (const a of enabled(bt)) assert.ok(was.includes(a), `${name} ${mode}: ${a} is enabled with bad limits but was not without`);
        if (manualStartHeld) assert.notEqual(pillOf(bt), "Ready", `${name} ${mode}: never Ready on bad limits`);
      }
    }
  }
});

test("with the limits configured, every handler of the card still reaches the controller and every call passes the allow-list", () => {
  for (const name of Object.keys(SCENES)) {
    for (const mode of ["now", "later"] as const) {
      const o = open(limited(name), { ...LCFG, open: true });
      o.core.ctl!.mode = mode;
      const t = o.tree();
      for (const el of all(t, (e) => Object.keys(e.bound).some((k) => k.startsWith("@")))) {
        if (isDisabled(el)) continue;
        if (el.bound["@click"]) fire(el, "click");
        if (el.tag === "input" && el.attrs["type"] === "range") {
          fire(el, "input", el.attrs["max"]);
          fire(el, "change", el.attrs["max"]);
        } else if (el.tag === "input" && el.attrs["type"] === "datetime-local") fire(el, "change", "2099-02-03T04:05");
      }
      assert.equal(o.core.ctl!.dropped, 0, `${name} ${mode}`);
      for (const c of o.host.calls) assert.equal(isSessionCall(c, CONFIG), true, `${name} ${mode}: ${JSON.stringify(c)}`);
    }
  }
});

test("the card watches the four limit sensors when it reads them, and the configuration checks that each is an entity id", () => {
  const ids = new ExportingCore(fakeHost(limited("idle"), NOW, TZ), noTimers);
  ids.setConfig(LCFG);
  for (const id of Object.values(LIM)) assert.ok(ids.ids().includes(id), id);
  const none = new ExportingCore(fakeHost(SCENES.idle!, NOW, TZ), noTimers);
  none.setConfig(CFG);
  for (const id of Object.values(LIM)) assert.equal(none.ids().includes(id), false, `${id}: not watched when not configured`);
  assert.throws(() => normaliseConfig({ dump_to_grid: DUMP, sources: { limits_state: "nope" } }), /sources\.limits_state must be an entity id/);
  assert.throws(() => normaliseConfig({ dump_to_grid: DUMP, sources: { schedule_gate: "x" } }), /sources\.schedule_gate must be an entity id/);
  assert.doesNotThrow(() => normaliseConfig({ dump_to_grid: DUMP, sources: { ...LIM } }));
});
