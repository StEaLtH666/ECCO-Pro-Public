// The model of the Exporting card: the seven states word for word (UI_SPEC 3.4.1), the figures with their kinds, the honest fallbacks, the energy sum,
// the reserve and the opening rule. Every number printed comes from a function tested here or in the kit.
import { test } from "node:test";
import assert from "node:assert/strict";
import { ExportingCore } from "../src/core.ts";
import { energyToStopKwh, energyView, worthGbp } from "../src/model/energy.ts";
import { actualExportW, buildExportView } from "../src/model/exportVm.ts";
import { reserveView, startPrecheck } from "../src/model/reserve.ts";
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
  assert.equal(running.view.headline, "Exporting 2.0 kW. Battery 52 %, stops at 30 %. 25m 00s left.");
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
  assert.equal(staged.view.headline, "Exporting 2.0 kW. Battery 52 %, stops at 30 %. 25m 00s left.");
  // no latched target anywhere
  const noTarget = viewOf(states([...RUNNING, [DUMP.status, "ACTIVE - VERIFIED OK"], [DUMP.active_export_power as string, "unknown"]]));
  assert.equal(noTarget.view.headline, "Exporting. Battery 52 %, stops at 30 %. 25m 00s left.");
  assert.ok(noTarget.view.detail.includes("The export target is not reported."));
  assert.equal(noTarget.view.figures.find((f) => f.key === "power")!.text, "--");
  // no countdown (K1, F5): the time-left clause is left out; the headline never prints "-- left."
  const late = viewOf(states([...RUNNING, [DUMP.ends_at, "2026-12-13 10:00:00"]]));
  assert.equal(late.view.headline, "Exporting 2.0 kW. Battery 52 %, stops at 30 %.");
  assert.doesNotMatch(late.view.headline, /--|left/);
  // the same with no latched target either
  const lateNoTarget = viewOf(states([...RUNNING, [DUMP.status, "ACTIVE - VERIFIED OK"], [DUMP.active_export_power as string, "unknown"], [DUMP.ends_at, "2026-12-13 10:00:00"]]));
  assert.equal(lateNoTarget.view.headline, "Exporting. Battery 52 %, stops at 30 %.");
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
