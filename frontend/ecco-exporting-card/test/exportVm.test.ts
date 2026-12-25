// The model of the Exporting card: the seven states word for word (UI_SPEC 3.4.1), the figures with their kinds, the honest fallbacks, the energy sum,
// the reserve and the opening rule. Every number printed comes from a function tested here or in the kit.
import { test } from "node:test";
import assert from "node:assert/strict";
import { ExportingCore } from "../src/core.ts";
import { energyToStopKwh, energyView, worthGbp } from "../src/model/energy.ts";
import { actualExportW, buildExportView } from "../src/model/exportVm.ts";
import { reserveView, startPrecheck } from "../src/model/reserve.ts";
import { readFileSync } from "node:fs";
import { ASSESSMENT_WORDS, EXPORT_MARGIN_FRACTION, EXPORT_MARGIN_MIN_W, GATE_WORDS, LIMITS_STATE_WORDS, LIMIT_ATTRS, LIMIT_SOURCE_IDS, askedPowerW, attrNumber, exportRoomW, limitKwText, limitsGiven, limitsHold, limitsView, readLimits } from "../src/model/limits.ts";
import type { ExportingSources } from "../src/config.ts";
import { CFG, CONTROL, DUMP, EXTRA, GRID, LATCH, NOW, ONLINE, RATE, RECOVERY, RUNNING, TZ, ds, fakeHost, noTimers, states, withStates } from "./support/fixtures.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";

const FP_ACTIVE = "binary_sensor.ecco_clock_dongle_free_power_active";
const CAPACITYID = "input_number.ecco_battery_model_capacity";

function viewOf(s: StatesLike) {
  const host = fakeHost(s, NOW, TZ);
  const core = new ExportingCore(host, noTimers);
  core.setConfig(CFG);
  const c = core.compute()!;
  return { ...c, core, host };
}

test("the seven states, word for word", () => {
  const idle = viewOf(states());
  assert.equal(idle.view.state, "idle");
  assert.equal(idle.view.headline, "Nothing is exporting.");
  assert.deepEqual(idle.view.detail, ["Dump to Grid exports stored battery energy to the grid, down to the level you choose."]);
  assert.equal(idle.view.reserveShort, "Your reserve is a planning limit, not a guaranteed emergency reserve.");
  assert.equal(idle.view.pill, "Ready");

  const planned = viewOf(states([[ds.armed, "on"]]));
  assert.equal(planned.view.state, "planned");
  assert.equal(planned.view.headline, "Export starts Sun 13 Dec 16:30: 2.0 kW down to 30 %, up to 40 min.");
  assert.deepEqual(planned.view.detail, ["Starts in 5h 30m."]);
  assert.equal(planned.view.pill, "Scheduled");

  const running = viewOf(states(RUNNING));
  assert.equal(running.view.state, "running");
  assert.equal(running.view.headline, "Exporting 2.0 kW. Battery 52 %, stops at 30 %. 25m 00s left, ends 11:25.");
  assert.deepEqual(running.view.detail, ["Your original settings are saved and will be put back at the end.", "Actual export 1.9 kW (meter reading)."]);
  assert.equal(running.view.pill, "Running");

  const held = viewOf(states([[EXTRA.plan_export_hold!, "held", { held_by: ["hold_battery"] }]]));
  assert.equal(held.view.state, "held");
  assert.equal(held.view.headline, "Held: Hold battery is on.");
  assert.deepEqual(held.view.detail, ["Nothing will export."]);
  assert.equal(held.view.pill, "Held");

  const stopped = viewOf(states([[DUMP.last_end_reason as string, "TELEMETRY LOST - failing closed"]]));
  assert.equal(stopped.view.state, "stopped");
  assert.equal(stopped.view.headline, "Export ended: stopped for safety.");
  assert.deepEqual(stopped.view.detail, ["Your settings are back as they were."]);

  const needs = viewOf(states([[DUMP.status, "OPERATOR DECISION REQUIRED - x"], [DUMP.snapshot_valid, "on"]]));
  assert.equal(needs.view.state, "needs_you");
  assert.equal(needs.view.headline, "Export needs you. Your settings may not be back to normal and ECCO will not retry by itself.");
  assert.equal(needs.view.detail[0], "New exports are blocked. If anything is still exporting, use the inverter display. Recovery: Geek dashboard, Recovery.");
  assert.equal(needs.view.pill, "Needs you");

  const unknown = viewOf(states([[DUMP.active, "unavailable"]]));
  assert.equal(unknown.view.state, "unknown");
  assert.equal(unknown.view.headline, "Dump to Grid cannot be read right now. Nothing will start.");
  assert.equal(unknown.view.pill, "Unavailable");
  assert.deepEqual(unknown.view.figures, [], "nothing numeric when the feature cannot be read");
});

test("armed shows as the Armed pill, a normal end shows under the idle headline, and a held card says what held it", () => {
  assert.equal(viewOf(states([[DUMP.write_enable, "on"]])).view.pill, "Armed");
  const ended = viewOf(states([[DUMP.last_end_reason as string, "STOP SOC REACHED"]]));
  assert.equal(ended.view.state, "idle");
  assert.deepEqual(ended.view.detail, ["Dump to Grid exports stored battery energy to the grid, down to the level you choose.", "Last export ended: stop level reached."]);
  assert.equal(viewOf(states([[FP_ACTIVE, "on"]])).view.headline, "Held: another operation holds the inverter.");
  const two = viewOf(states([[EXTRA.start_inhibit!, "SKIP_TONIGHT,CT_UNTRUSTED"]]));
  assert.equal(two.view.headline, "Held: Skip tonight is on (and 1 more).");
  assert.equal(viewOf(states([[EXTRA.gentle!.active!, "on"]])).view.headline, "Held: another operation holds the inverter.");
});

test("running: the figures are the LATCHED ones with their kinds, the actual export is the meter, and a missing target says so", () => {
  const r = viewOf(states(RUNNING));
  const rows = Object.fromEntries(r.view.figures.map((f) => [f.key, f]));
  assert.deepEqual([rows["battery"]!.text, rows["battery"]!.kind], ["52 %", "Measured"]);
  assert.deepEqual([rows["stop"]!.text, rows["stop"]!.kind], ["30 %", "Reported"]);
  assert.deepEqual([rows["power"]!.text, rows["power"]!.kind], ["2.0 kW", "Reported"]);
  assert.deepEqual([rows["timeLeft"]!.text, rows["timeLeft"]!.kind], ["25m 00s", "Reported"]);
  assert.deepEqual([rows["actual"]!.text, rows["actual"]!.kind, rows["actual"]!.note], ["1.9 kW", "Measured", "meter reading"]);
  // the staged numbers never show as the running ones
  const staged = viewOf(states([...RUNNING, [DUMP.export_power, "9000"], [DUMP.stop_soc, "11"]]));
  assert.equal(staged.view.headline, "Exporting 2.0 kW. Battery 52 %, stops at 30 %. 25m 00s left, ends 11:25.");
  // no latched target anywhere
  const noTarget = viewOf(states([...RUNNING, [DUMP.status, "ACTIVE - VERIFIED OK"], [DUMP.active_export_power as string, "unknown"]]));
  assert.equal(noTarget.view.headline, "Exporting. Battery 52 %, stops at 30 %. 25m 00s left, ends 11:25.");
  assert.ok(noTarget.view.detail.includes("The export target is not reported."));
  assert.equal(noTarget.view.figures.find((f) => f.key === "power")!.text, "--");
  // no countdown (K1, F5): the time-left clause is left out; the headline never prints "-- left." The end time has passed, so it says when it was due (as the Free Power headline does)
  const late = viewOf(states([...RUNNING, [DUMP.ends_at, "2026-12-13 10:00:00"]]));
  assert.equal(late.view.headline, "Exporting 2.0 kW. Battery 52 %, stops at 30 %. It was due to end at 10:00.");
  assert.doesNotMatch(late.view.headline, /--|left/);
  // the same with no latched target either
  const lateNoTarget = viewOf(states([...RUNNING, [DUMP.status, "ACTIVE - VERIFIED OK"], [DUMP.active_export_power as string, "unknown"], [DUMP.ends_at, "2026-12-13 10:00:00"]]));
  assert.equal(lateNoTarget.view.headline, "Exporting. Battery 52 %, stops at 30 %. It was due to end at 10:00.");
  // an end time that is not a time says nothing about one: no left, no end, never a dash
  const noEnd = viewOf(states([...RUNNING, [DUMP.ends_at, "Inactive"]]));
  assert.equal(noEnd.view.headline, "Exporting 2.0 kW. Battery 52 %, stops at 30 %.");
  // the Time left FIGURE still says it is unknown, with two dashes (a figure may show a dash; a sentence may not)
  assert.equal(late.view.figures.find((f) => f.key === "timeLeft")!.text, "--");
});

test("running draws the level bar from the numbers above, and nothing else draws one", () => {
  const r = viewOf(states(RUNNING)).view;
  assert.deepEqual(r.bar && [r.bar.level, r.bar.stop, r.bar.reserve], [52, 30, 20]);
  assert.equal(r.bar!.aria, "Battery level 52 %, the export stops at 30 %, your reserve is 20 %");
  const noReserve = viewOf(states([...RUNNING, ["sensor.ecco_plan_effective_reserve", "unavailable"]])).view;
  assert.equal(noReserve.bar!.reserve, null);
  assert.equal(noReserve.bar!.aria, "Battery level 52 %, the export stops at 30 %");
  assert.equal(viewOf(states([...RUNNING, [DUMP.battery_soc as string, "unavailable"]])).view.bar, null, "no level, no bar");
  assert.equal(viewOf(states([...RUNNING, [DUMP.status, "ACTIVE - VERIFIED OK"], [DUMP.active_stop_soc as string, "unknown"]])).view.bar, null, "no stop level, no bar");
  assert.equal(viewOf(states()).view.bar, null);
  assert.equal(viewOf(states([[DUMP.active, "unavailable"]])).view.bar, null);
});

test("the actual export is max(0, -grid) and only while the telemetry is on", () => {
  const read = (extra: [string, string][]) => actualExportW(states(extra), CFG);
  assert.equal(read([[GRID, "-1900"]]), 1900);
  assert.equal(read([[GRID, "300"]]), 0, "importing is not exporting");
  assert.equal(read([[GRID, "unavailable"]]), null);
  assert.equal(read([[GRID, "-1900"], [ONLINE, "off"]]), null, "stale telemetry blanks it");
  assert.equal(read([[GRID, "-1900"], [ONLINE, "unavailable"]]), null);
  assert.equal(actualExportW(states([[GRID, "-1900"]]), { ...CFG, sources: { ...CFG.sources, telemetry_online: undefined } }), 1900, "no telemetry flag configured: the meter reading stands");
  const blanked = viewOf(states([...RUNNING, [ONLINE, "off"]]));
  assert.equal(blanked.view.figures.find((f) => f.key === "actual")!.text, "--");
  assert.equal(blanked.view.detail.some((d) => d.startsWith("Actual export")), false);
});

test("energy to the stop level: (level - stop) x capacity x sqrt(round trip), rounded DOWN to 0.1 kWh; worth only when the rate reads", () => {
  assert.equal(energyToStopKwh(52, 30, 30, 90), 6.2);
  assert.equal(energyToStopKwh(52, 52, 30, 90), 0);
  assert.equal(energyToStopKwh(30, 52, 30, 90), 0, "already below the stop level");
  assert.equal(energyToStopKwh(100, 0, 31.7, 100), 31.7);
  for (const bad of [[null, 30, 30, 90], [52, null, 30, 90], [52, 30, null, 90], [52, 30, 30, null], [101, 30, 30, 90], [52, -1, 30, 90], [52, 30, 0, 90], [52, 30, 1001, 90], [52, 30, 30, 0], [52, 30, 30, 101], [Number.NaN, 30, 30, 90]] as const) {
    assert.equal(energyToStopKwh(...(bad as [number | null, number | null, number | null, number | null])), null, JSON.stringify(bad));
  }
  assert.equal(worthGbp(6.2, 15), 0.93);
  assert.equal(worthGbp(2.1, 20.5), 0.43);
  assert.equal(worthGbp(null, 15), null);
  assert.equal(worthGbp(6.2, null), null);
  assert.equal(worthGbp(6.2, -1), null);
  const v = energyView(52, 30, 30, 90, 15);
  assert.deepEqual([v.kwhText, v.gbpText], ["about 6.2 kWh", "about GBP 0.93"]);
  assert.deepEqual([energyView(52, 30, 30, 90, null).kwhText, energyView(52, 30, 30, 90, null).gbpText], ["about 6.2 kWh", null]);
  assert.equal(energyView(null, 30, 30, 90, 15).kwhText, "--");
});

test("the energy rows: an Estimate with its words, kWh alone when the rate does not read, an honest reason when an input is missing", () => {
  const rows = (extra: [string, string][]) => Object.fromEntries(viewOf(states(extra)).view.figures.map((f) => [f.key, f]));
  const ok = rows([]);
  assert.deepEqual([ok["energy"]!.text, ok["energy"]!.kind, ok["energy"]!.state], ["about 6.2 kWh", "Estimate", "estimate"]);
  assert.deepEqual([ok["worth"]!.text, ok["worth"]!.state, ok["worth"]!.note], ["about GBP 0.93", "estimate", "at today's rate"]);
  const noRate = rows([[RATE, "unavailable"]]);
  assert.equal(noRate["energy"]!.text, "about 6.2 kWh");
  assert.deepEqual([noRate["worth"]!.text, noRate["worth"]!.note], ["--", "No rate is available, so no money figure."]);
  const noCapacity = rows([[CAPACITYID, "unknown"]]);
  assert.deepEqual([noCapacity["energy"]!.text, noCapacity["energy"]!.state, noCapacity["energy"]!.note], ["--", "unknown", "No figure: a reading is missing."]);
  assert.equal(noCapacity["worth"], undefined, "no money figure without the energy");
  // the staged stop level is the one used before a start
  const stagedStop = rows([[DUMP.stop_soc, "40"]]);
  assert.equal(stagedStop["energy"]!.text, "about 3.4 kWh");
  // an unreadable battery level is --, never 0
  assert.equal(rows([[DUMP.battery_soc as string, "unavailable"]])["battery"]!.text, "--");
});

test("the reserve: the plan's effective reserve, and the card's own pre-check of what the guarded start would refuse", () => {
  assert.deepEqual(reserveView(states()), { pct: 20, markText: "The amber mark on the slider is your reserve (20 %).", plainText: "Your reserve is 20 %." });
  assert.equal(reserveView(states([["sensor.ecco_plan_effective_reserve", "unavailable"]])).pct, null);
  assert.equal(reserveView(states([["sensor.ecco_plan_effective_reserve", "101"]])).pct, null);
  assert.equal(reserveView(states([["sensor.ecco_plan_effective_reserve", "x"]])).markText, "Your reserve cannot be read right now.");
  assert.equal(startPrecheck(20, 30), null);
  assert.equal(startPrecheck(20, 20), null, "equal is allowed (the script refuses only below)");
  assert.equal(startPrecheck(20, 19), "the stop level is below your reserve (20 %)");
  assert.equal(startPrecheck(null, 30), "your reserve cannot be read");
  assert.equal(startPrecheck(20, null), "the stop level cannot be read");
});

test("the card opens by itself when something is armed, scheduled, running, held or failed, and by the shared attention rule", () => {
  const open = (extra: [string, string, Record<string, unknown>?][]) => viewOf(states(extra)).view;
  assert.equal(open([]).autoOpen, false);
  assert.equal(open([[DUMP.write_enable, "on"]]).autoOpen, true, "armed");
  assert.equal(open([[ds.armed, "on"]]).autoOpen, true, "scheduled");
  assert.equal(open(RUNNING).autoOpen, true);
  assert.equal(open([[EXTRA.plan_export_hold!, "held", { held_by: ["skip_tonight"] }]]).autoOpen, true, "held");
  assert.equal(open([[DUMP.status, "RECOVERY REQUIRED - saved snapshot found"], [DUMP.snapshot_valid, "on"]]).autoOpen, true, "failed");
  assert.equal(open([[CONTROL, "FAULT"]]).autoOpen, true, "the control state read model");
  assert.equal(open([[CONTROL, "RUNNING"]]).autoOpen, true);
  assert.equal(open([[CONTROL, "ENDING"]]).autoOpen, true);
  assert.equal(open([[RECOVERY, "PENDING"]]).autoOpen, true, "a recovery that is not settled");
  assert.equal(open([[RECOVERY, "ACCEPTED_BY_OWNER"]]).autoOpen, false);
  assert.equal(open([[DUMP.active, "unavailable"]]).autoOpen, false, "unreadable: the head says so, nothing to open");
  assert.equal(open(RUNNING).forcedOpen, true);
  assert.equal(open([[DUMP.status, "OPERATOR DECISION REQUIRED - x"], [DUMP.snapshot_valid, "on"]]).forcedOpen, true);
  assert.equal(open([[DUMP.write_enable, "on"]]).forcedOpen, false);
  void LATCH; void withStates;
});

test("the figures of an idle card use the staged stop level, not a running one", () => {
  const s = states([[DUMP.stop_soc, "35"], [DUMP.active_stop_soc as string, "10"]]);
  const v = viewOf(s).view;
  assert.equal(v.figures.find((f) => f.key === "stop"), undefined, "no Stop level row when nothing runs (the slider shows it)");
  assert.equal(buildExportView(CFG, s, viewOf(s).vm).figures.find((f) => f.key === "energy")!.text, "about 4.8 kWh");
});

// ---- the export limits (session cards lane) -----------------------------------------------------------------------------------------------------------
//
// The card reads four EXISTING sensors and only ever holds Start (or Arm schedule) back: the dongle and the Home Assistant gate stay the real limits.

const LIM = LIMIT_SOURCE_IDS;
const ALL_SOURCES: ExportingSources = { limits_state: LIM.limits_state, ceiling_assessment: LIM.ceiling_assessment, schedule_power_cap: LIM.schedule_power_cap, schedule_gate: LIM.schedule_gate };
type Put = [string, string, Record<string, unknown>?];

/** The four sensors as the YAML makes them, calm by default: VALID, 3.0 kW permitted, 3.0 kW ceiling, at the proven 3.0 kW, a schedule cap of 2.9 kW, the gate CLEAR. */
function limitStates(o: { state?: string; permitted?: unknown; ceiling?: unknown; assessment?: string; proven?: unknown; cap?: string; gate?: string } = {}): Put[] {
  return [
    [LIM.limits_state, o.state ?? "VALID", { [LIMIT_ATTRS.permitted]: o.permitted ?? "3000", [LIMIT_ATTRS.ceiling]: o.ceiling ?? "3000" }],
    [LIM.ceiling_assessment, o.assessment ?? "AT PROVEN LEVEL", { [LIMIT_ATTRS.proven]: o.proven ?? "3000", [LIMIT_ATTRS.ceiling]: o.ceiling ?? "3000" }],
    [LIM.schedule_power_cap, o.cap ?? "2900"],
    [LIM.schedule_gate, o.gate ?? "CLEAR"],
  ];
}
const holdOf = (put: Put[], askedW: number | null, kind: "start" | "schedule" = "start", sources: ExportingSources = ALL_SOURCES): string | null =>
  limitsHold(readLimits(withStates(states(), put), sources), askedW, kind);

test("the limit ids and the attributes the card reads are the ones ecco_dump_limits.yaml and ecco_schedule_gate.yaml create (a rename there fails here)", () => {
  const read = (f: string): string => readFileSync(new URL(`../../../home-assistant/packages/${f}`, import.meta.url), "utf8");
  const dump = read("ecco_dump_limits.yaml");
  const gate = read("ecco_schedule_gate.yaml");
  const slug = (name: string): string => name.trim().toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
  /** name and unique_id of every template entity of a package: the entity id Home Assistant makes is the slug of the name */
  const entities = (yaml: string): Map<string, string> => {
    const m = new Map<string, string>();
    for (const x of yaml.matchAll(/-\s*name:\s*"?([^"\n]+?)"?\s*\n\s*unique_id:\s*(\w+)/g)) m.set(slug(x[1]!), x[2]!);
    return m;
  };
  const d = entities(dump);
  const g = entities(gate);
  for (const [id, pkg] of [[LIM.limits_state, d], [LIM.ceiling_assessment, d], [LIM.schedule_power_cap, g], [LIM.schedule_gate, g]] as const) {
    const bare = id.slice(id.indexOf(".") + 1);
    assert.equal(pkg.get(bare), bare, `${id}: its name and unique_id in the package`);
  }
  assert.ok(LIM.limits_state.startsWith("sensor.") && LIM.ceiling_assessment.startsWith("sensor.") && LIM.schedule_power_cap.startsWith("sensor.") && LIM.schedule_gate.startsWith("sensor."));
  for (const attr of Object.values(LIMIT_ATTRS)) assert.match(dump, new RegExp(`\\b${attr}:`), `attribute ${attr}`);
  // the state words the card understands are the ones the sensors can say
  for (const w of LIMITS_STATE_WORDS) assert.ok(dump.includes(w), `limits state word ${w}`);
  for (const w of ASSESSMENT_WORDS) assert.ok(dump.includes(w), `assessment word ${w}`);
  for (const w of GATE_WORDS) assert.ok(gate.includes(w), `gate word ${w}`);
  // the proven level is the owner's record named in both packages
  assert.ok(dump.includes("input_number.ecco_dump_supervised_proven_w") && gate.includes("input_number.ecco_dump_supervised_proven_w"));
});

test("limits table: 3000/3000 in order, the 8000 placeholders, zero, unknown and unavailable", () => {
  const rows: { name: string; put: Put[]; asked: number | null; want: string | null }[] = [
    { name: "3000 permitted and 3000 ceiling, 2 kW asked: nothing holds it", put: limitStates(), asked: 2000, want: null },
    { name: "2900 W is the largest run at a 3000 W limit (the cap)", put: limitStates(), asked: 2900, want: null },
    { name: "3000 W asked of a 3000 W permitted export is too close to it (the dongle keeps 100 W below)", put: limitStates(), asked: 3000, want: "the export power is too close to the permitted export, at most 2.9 kW" },
    { name: "3000 W asked, a wider permitted export but the 2900 W cap: held by the cap", put: limitStates({ permitted: "3680" }), asked: 3000, want: "the export power is above the export power cap (2.9 kW)" },
    { name: "the 3000 W candidate: ceiling 3100, proven 3000, cap 3000, permitted 3680: nothing holds it", put: limitStates({ permitted: "3680", ceiling: "3100", assessment: "ABOVE PROVEN LEVEL", cap: "3000" }), asked: 3000, want: null },
    { name: "the same limits, a small ask: nothing holds it either (the ceiling setting itself is not a hold)", put: limitStates({ permitted: "3680", ceiling: "3100", assessment: "ABOVE PROVEN LEVEL", cap: "3000" }), asked: 1000, want: null },
    { name: "the same limits, 3100 W asked: above the proven level", put: limitStates({ permitted: "3680", ceiling: "3100", assessment: "ABOVE PROVEN LEVEL", cap: "3000" }), asked: 3100, want: "the export power is above the proven level (3.0 kW)" },
    { name: "a test of a higher ceiling (3400) at the proven power is not held", put: limitStates({ permitted: "3680", ceiling: "3400", assessment: "ABOVE PROVEN LEVEL", cap: "3000" }), asked: 3000, want: null },
    { name: "permitted 2500: 2500 W asked is too close (the dongle keeps max(100 W, 3 percent) below)", put: limitStates({ permitted: "2500" }), asked: 2500, want: "the export power is too close to the permitted export, at most 2.4 kW" },
    { name: "permitted 2500: 2400 W is the edge and is allowed", put: limitStates({ permitted: "2500" }), asked: 2400, want: null },
    { name: "permitted 2500: 2401 W is held", put: limitStates({ permitted: "2500" }), asked: 2401, want: "the export power is too close to the permitted export, at most 2.4 kW" },
    { name: "permitted 4000 (3 percent is 120 W): 3880 W is allowed", put: limitStates({ permitted: "4000", ceiling: "4100", proven: "4000", assessment: "ABOVE PROVEN LEVEL", cap: "4000" }), asked: 3880, want: null },
    { name: "permitted 4000: 3900 W is held, with the figure rounded down", put: limitStates({ permitted: "4000", ceiling: "4100", proven: "4000", assessment: "ABOVE PROVEN LEVEL", cap: "4000" }), asked: 3900, want: "the export power is too close to the permitted export, at most 3.88 kW" },
    { name: "permitted 3680 is said as 3.68 kW, never rounded up to 3.7", put: limitStates({ permitted: "3680" }), asked: 3700, want: "the export power is above the permitted export (3.68 kW)" },
    { name: "permitted 3680: the room under it is 3.56 kW (rounded down)", put: limitStates({ permitted: "3680", proven: "4000", ceiling: "4100", cap: "4000", assessment: "ABOVE PROVEN LEVEL" }), asked: 3600, want: "the export power is too close to the permitted export, at most 3.56 kW" },
    { name: "the 8000 W placeholder asked of a 3000 W permitted export", put: limitStates(), asked: 8000, want: "the export power is above the permitted export (3.0 kW)" },
    { name: "an 8000 W ceiling the owner has not proven is only noted beside its row: a small ask is not held, one above the proven level is", put: limitStates({ ceiling: "8000", assessment: "ABOVE PROVEN LEVEL" }), asked: 1000, want: null },
    { name: "an 8000 W ceiling, 3100 W asked of a wide permitted export and cap: held by the proven level", put: limitStates({ permitted: "8000", ceiling: "8000", cap: "7760", assessment: "ABOVE PROVEN LEVEL" }), asked: 3100, want: "the export power is above the proven level (3.0 kW)" },
    { name: "an 8000 W permitted-export placeholder does not lift the proven level", put: limitStates({ permitted: "8000", cap: "8000" }), asked: 3200, want: "the export power is above the proven level (3.0 kW)" },
    { name: "8000 W placeholders in the permitted export and the ceiling: 3000 W asked is at the proven level (3000 W) and is not held", put: limitStates({ permitted: "8000", ceiling: "8000", proven: "3000", assessment: "ABOVE PROVEN LEVEL", cap: "7760" }), asked: 3000, want: null },
    { name: "zero permitted export (not set) in the attribute while the state says VALID", put: limitStates({ permitted: 0 }), asked: 1000, want: "the permitted export is not set" },
    { name: "NOT CONFIGURED", put: limitStates({ state: "NOT CONFIGURED", permitted: "0" }), asked: 1000, want: "the permitted export is not set" },
    { name: "INVALID", put: limitStates({ state: "INVALID" }), asked: 1000, want: "the export limits need setting again" },
    { name: "AWAITING CONFIRMATION", put: limitStates({ state: "AWAITING CONFIRMATION" }), asked: 1000, want: "one export limit still needs setting again" },
    { name: "the text UNKNOWN", put: limitStates({ state: "UNKNOWN" }), asked: 1000, want: "the export limits cannot be checked" },
    { name: "UNAVAILABLE", put: limitStates({ state: "UNAVAILABLE" }), asked: 1000, want: "the export limits cannot be read" },
    { name: "Home Assistant's own unavailable", put: limitStates({ state: "unavailable" }), asked: 1000, want: "the export limits cannot be read" },
    { name: "Home Assistant's own unknown", put: limitStates({ state: "unknown" }), asked: 1000, want: "the export limits cannot be read" },
    { name: "a word the card does not know is never taken as fine", put: limitStates({ state: "MOSTLY VALID" }), asked: 1000, want: "the export limits cannot be read" },
    { name: "VALID but the permitted export attribute is unavailable", put: limitStates({ permitted: "unavailable" }), asked: 1000, want: "the permitted export cannot be read" },
    { name: "a negative permitted export is never a limit: it reads as not set", put: limitStates({ permitted: "-5" }), asked: 1000, want: "the permitted export is not set" },
    { name: "the ceiling attribute is unavailable", put: limitStates({ ceiling: "unavailable", assessment: "AT PROVEN LEVEL" }), asked: 1000, want: "the power ceiling cannot be read" },
    { name: "the assessment is UNAVAILABLE", put: limitStates({ assessment: "UNAVAILABLE" }), asked: 1000, want: "the proven level cannot be read" },
    { name: "the proven level attribute is unavailable", put: limitStates({ proven: "unavailable" }), asked: 1000, want: "the proven level cannot be read" },
    { name: "the export power cap reads -1 (the sensor's own cannot-read)", put: limitStates({ cap: "-1" }), asked: 1000, want: "the export power cap cannot be read" },
    { name: "the export power cap is unavailable", put: limitStates({ cap: "unavailable" }), asked: 1000, want: "the export power cap cannot be read" },
    { name: "the asked power cannot be read", put: limitStates(), asked: null, want: "the export power cannot be read" },
  ];
  for (const r of rows) assert.equal(holdOf(r.put, r.asked), r.want, r.name);
  // a source the card was configured with but the states do not hold at all reads as unreadable, never as fine
  assert.equal(limitsHold(readLimits(states(), ALL_SOURCES), 1000, "start"), "the export limits cannot be read");
});

test("the same limits judge a scheduled power in a scheduled sentence, and the schedule gate's own answer holds Arm schedule too", () => {
  assert.equal(holdOf(limitStates(), 2000, "schedule"), null);
  assert.equal(holdOf(limitStates(), 8000, "schedule"), "the scheduled power is above the permitted export (3.0 kW)");
  assert.equal(holdOf(limitStates(), 3000, "schedule"), "the scheduled power is too close to the permitted export, at most 2.9 kW");
  assert.equal(holdOf(limitStates({ permitted: "3680" }), 3000, "schedule"), "the scheduled power is above the export power cap (2.9 kW)");
  assert.equal(holdOf(limitStates({ permitted: "3680", ceiling: "3100", assessment: "ABOVE PROVEN LEVEL", cap: "3000" }), 3000, "schedule"), null, "the 3000 W candidate can be scheduled at a 3100 W ceiling");
  assert.equal(holdOf(limitStates({ permitted: "2500" }), 2500, "schedule"), "the scheduled power is too close to the permitted export, at most 2.4 kW");
  assert.equal(holdOf(limitStates({ permitted: "2500" }), 2400, "schedule"), null);
  assert.equal(holdOf(limitStates(), null, "schedule"), "the scheduled power cannot be read");
  assert.equal(holdOf(limitStates({ gate: "POWER_ABOVE_CAP" }), 2000, "schedule"), "the schedule check says the power is above the cap");
  assert.equal(holdOf(limitStates({ gate: "RECOVERY_LATCH" }), 2000, "schedule"), "a recovery is open");
  assert.equal(holdOf(limitStates({ gate: "POWER_CAP_UNREADABLE" }), 2000, "schedule"), "the export power cap cannot be read");
  assert.equal(holdOf(limitStates({ gate: "POWER_UNREADABLE" }), 2000, "schedule"), "the scheduled power cannot be read");
  assert.equal(holdOf(limitStates({ gate: "unavailable" }), 2000, "schedule"), "the schedule check cannot be read");
  assert.equal(holdOf(limitStates({ gate: "OTHER_LEASE" }), 2000, "schedule"), null, "a lease only matters near the start (the gate's own enforcement counts it then)");
  assert.equal(holdOf(limitStates({ gate: "POWER_ABOVE_CAP" }), 2000, "start"), null, "the schedule gate has no say over a manual start");
});

test("a source the card was not given is not judged: no source at all reads exactly as before, a partial set judges only what it has", () => {
  assert.equal(limitsGiven(undefined), false);
  assert.equal(limitsGiven({}), false);
  assert.equal(limitsGiven({ grid_power: "sensor.x" }), false);
  assert.equal(limitsGiven({ schedule_gate: LIM.schedule_gate }), true);
  const bad = limitStates({ state: "INVALID", cap: "-1", assessment: "ABOVE PROVEN LEVEL" });
  assert.equal(holdOf(bad, 9000, "start", {}), null, "no sources: nothing is judged");
  assert.equal(holdOf(bad, 9000, "start", { limits_state: LIM.limits_state }), "the export limits need setting again");
  assert.equal(holdOf(limitStates(), 9000, "start", { schedule_power_cap: LIM.schedule_power_cap }), "the export power is above the export power cap (2.9 kW)");
  assert.equal(holdOf(limitStates({ assessment: "ABOVE PROVEN LEVEL", ceiling: "8000" }), 1000, "start", { ceiling_assessment: LIM.ceiling_assessment }), null, "a ceiling above the proven level does not hold a small ask");
  assert.equal(holdOf(limitStates({ assessment: "ABOVE PROVEN LEVEL", ceiling: "2500" }), 2800, "start", { ceiling_assessment: LIM.ceiling_assessment }), "the export power is above the power ceiling (2.5 kW)", "the ceiling comes from the assessment when only it is given");
  assert.equal(limitsView(readLimits(states(), {})), null, "nothing is drawn without a source");
  assert.equal(holdOf(limitStates(), null, "start", { schedule_gate: LIM.schedule_gate }), null, "the schedule gate alone has no say over a manual start, even while the asked power cannot be read");
  assert.equal(holdOf(limitStates({ gate: "POWER_ABOVE_CAP" }), null, "schedule", { schedule_gate: LIM.schedule_gate }), "the schedule check says the power is above the cap", "but it does hold a schedule");
});

test("the asked power is the HIGHER of what the slider shows and what the helper holds; an unreadable helper reads as unreadable", () => {
  assert.equal(askedPowerW(undefined, 2000), 2000);
  assert.equal(askedPowerW(3500, 2000), 3500, "a value sent and not yet echoed counts");
  assert.equal(askedPowerW(1000, 2000), 2000, "a lower staged value does not hide what the helper holds");
  assert.equal(askedPowerW(3500, null), null, "the helper cannot be read: nothing can be judged");
  assert.equal(askedPowerW(undefined, Number.NaN), null);
  assert.equal(attrNumber("3000"), 3000);
  assert.equal(attrNumber(3000.5), 3000.5);
  assert.equal(attrNumber(" 12 "), 12);
  for (const bad of ["unavailable", "unknown", "", "12 W", "0x10", null, undefined, {}, Number.NaN]) assert.equal(attrNumber(bad), null, String(bad));
});

test("the limits view: the four figures with their kinds, Not set and -- where a figure is not there, and one line that says whose limits they are", () => {
  const ok = limitsView(readLimits(withStates(states(), limitStates()), ALL_SOURCES))!;
  assert.deepEqual(ok.rows.map((r) => [r.key, r.text, r.kind, r.state]), [["permitted", "3.0 kW", "Reported", "known"], ["ceiling", "3.0 kW", "Reported", "known"], ["proven", "3.0 kW", "Setting", "known"], ["cap", "2.9 kW", "Reported", "known"]]);
  assert.match(ok.note, /dongle's own limits/);
  assert.match(ok.note, /only shows them and holds Start back/);
  const notSet = limitsView(readLimits(withStates(states(), limitStates({ state: "NOT CONFIGURED", permitted: "0" })), ALL_SOURCES))!;
  assert.deepEqual([notSet.rows[0]!.text, notSet.rows[0]!.state, notSet.rows[0]!.note], ["Not set", "unknown", "The dongle refuses every start until it is set."]);
  const gone = limitsView(readLimits(withStates(states(), limitStates({ state: "unavailable", assessment: "unavailable", cap: "unavailable" })), ALL_SOURCES))!;
  assert.deepEqual(gone.rows.map((r) => [r.key, r.text, r.state]), [["permitted", "--", "unknown"], ["ceiling", "--", "unknown"], ["proven", "--", "unknown"], ["cap", "--", "unknown"]]);
  const above = limitsView(readLimits(withStates(states(), limitStates({ ceiling: "8000", assessment: "ABOVE PROVEN LEVEL" })), ALL_SOURCES))!;
  assert.equal(above.rows[1]!.note, "Above the proven level.");
  const onlyCap = limitsView(readLimits(withStates(states(), limitStates()), { schedule_power_cap: LIM.schedule_power_cap }))!;
  assert.deepEqual(onlyCap.rows.map((r) => r.key), ["cap"]);
});

test("limit figures are never rounded up: 3680 W reads 3.68 kW, an at-most figure is rounded down, whole hundreds keep one decimal", () => {
  const rows: [number | null, boolean, string][] = [
    [3000, false, "3.0 kW"], [2900, false, "2.9 kW"], [3680, false, "3.68 kW"], [3685, false, "3.685 kW"], [950, false, "950 W"], [8000, false, "8.0 kW"],
    [3569.6, true, "3.56 kW"], [3880, true, "3.88 kW"], [2400, true, "2.4 kW"], [3999.9, true, "3.99 kW"], [null, false, "--"], [Number.NaN, false, "--"],
  ];
  for (const [w, down, want] of rows) assert.equal(limitKwText(w, down), want, `${w} ${down}`);
  const wide = limitsView(readLimits(withStates(states(), limitStates({ permitted: "3680", ceiling: "3100", assessment: "ABOVE PROVEN LEVEL", cap: "3000" })), ALL_SOURCES))!;
  assert.deepEqual(wide.rows.map((r) => [r.key, r.text]), [["permitted", "3.68 kW"], ["ceiling", "3.1 kW"], ["proven", "3.0 kW"], ["cap", "3.0 kW"]]);
  assert.equal(wide.rows[3]!.label, "Export power cap", "the cap holds Start now as well, so the row does not say schedule");
  assert.match(wide.rows[3]!.note!, /Start now included/);
});

test("the room the dongle keeps below the permitted export is the firmware's: the card reads the same 100 W and 3 percent (a change there fails here)", () => {
  const fw = readFileSync(new URL("../../../firmware/ecco_clock_dongle_stage3_4_free_power.yaml", import.meta.url), "utf8");
  const min = /^\s*ecco_dump_export_margin_min_w:\s*"(\d+)"/m.exec(fw);
  assert.ok(min, "the substitution is in the firmware");
  assert.equal(Number(min![1]), EXPORT_MARGIN_MIN_W);
  // the start script and the request check both refuse an export power above the permitted export minus max(minimum, 3 percent of it)
  const refusals = fw.match(/std::max\(\$\{ecco_dump_export_margin_min_w\}\.0f, (0\.\d+)f \* \(float\) id\(dump_max_export_w\)\)/g) ?? [];
  assert.ok(refusals.length >= 2, `both refusals in the firmware (found ${refusals.length})`);
  for (const r of refusals) assert.equal(Number(/(0\.\d+)f/.exec(r)![1]), EXPORT_MARGIN_FRACTION, r);
  for (const [permitted, room] of [[2500, 2400], [3000, 2900], [4000, 3880]] as const) assert.equal(exportRoomW(permitted), room, String(permitted));
  assert.ok(Math.abs(exportRoomW(3680) - 3569.6) < 1e-9);
  assert.equal(exportRoomW(1000), 900, "the 100 W minimum wins below 3333 W");
});

test("the view model carries the limits only for a card that was given them, and never while the feature cannot be read or needs you", () => {
  const withSources = (extra: Put[]) => {
    const host = fakeHost(states([...limitStates(), ...extra]), NOW, TZ);
    const core = new ExportingCore(host, noTimers);
    core.setConfig({ ...CFG, sources: { ...CFG.sources, ...ALL_SOURCES } });
    return core.compute()!;
  };
  assert.equal(viewOf(states()).view.limits, null, "an old configuration has no limits block");
  assert.equal(withSources([]).view.limits!.rows.length, 4);
  assert.equal(withSources([[DUMP.active, "unavailable"]]).view.limits, null, "unknown shows no number");
  assert.equal(withSources([[DUMP.status, "OPERATOR DECISION REQUIRED - x"], [DUMP.snapshot_valid, "on"]]).view.limits, null, "needs you shows no number");
  for (const s of [RUNNING, [[ds.armed, "on"]], [[DUMP.write_enable, "on"]]] as Put[][]) assert.equal(withSources(s).view.limits!.rows.length, 4);
});
