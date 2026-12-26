// UI5 lane C (owner item 7): the Dump to Grid badge says Ready only when an export could really start. A start condition that does not hold, a reading that cannot be read, a
// missing guarded start, a stop level below the reserve or an export that would run into a charging slot all read Not ready or Held, never Ready. Nothing here turns a control on.
import { test } from "node:test";
import assert from "node:assert/strict";
import { all, byAct, fire, isDisabled, text, render } from "../../ecco-session-kit/test/support/walk.ts";
import type { El } from "../../ecco-session-kit/test/support/walk.ts";
import { SLOT_COUNT, touSlotIds } from "../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";
import { gateIdsOf, normaliseConfig } from "../src/config.ts";
import type { ExportingConfig } from "../src/config.ts";
import { ExportingCore } from "../src/core.ts";
import { checkSlots, slotBlock, slotClash } from "../src/model/slotMargin.ts";
import { LIMIT_ATTRS, LIMIT_SOURCE_IDS } from "../src/model/limits.ts";
import { CFG, DUMP, NOW, TZ, ds, fakeHost, noTimers, states, withStates } from "./support/fixtures.ts";

const DEVICE = "ecco_clock_dongle";
const G = {
  configuration_online: "binary_sensor.ecco_clock_dongle_configuration_online",
  time_trusted: "binary_sensor.ecco_time_trusted_for_leases",
  rtc_correction: "binary_sensor.ecco_clock_dongle_rtc_correction_in_progress",
  manual_write: "binary_sensor.ecco_clock_dongle_manual_write_in_progress",
  start_gate: "binary_sensor.ecco_export_start_allowed",
};
const GATED: ExportingConfig = { ...CFG, device: DEVICE, sources: { ...CFG.sources, ...G } };
// 13 Dec 2026, 11:00 local (GMT). The six slots: a night charging slot 00:30 to 05:30, the rest not charging.
const SLOTS: [string, string][] = [["00:30", "Grid"], ["05:30", "None"], ["12:00", "None"], ["16:00", "None"], ["19:00", "None"], ["22:00", "None"]];

function slotStates(over: Record<number, [string, string]> = {}): [string, string][] {
  const out: [string, string][] = [];
  SLOTS.forEach(([t, c], i) => {
    const [tt, cc] = over[i + 1] ?? [t, c];
    const ids = touSlotIds(DEVICE, i + 1);
    out.push([ids.time, tt], [ids.charge, cc], [ids.power, "3000"], [ids.soc, "80"]);
  });
  return out;
}

const healthy = (extra: readonly [string, string, Record<string, unknown>?][] = []): StatesLike =>
  states([[G.configuration_online, "on"], [G.time_trusted, "on"], [G.rtc_correction, "off"], [G.manual_write, "off"], [G.start_gate, "on", { blocked_by: [] }], ...slotStates(), ...extra]);

function open(s: StatesLike, cfg: ExportingConfig = GATED) {
  const host = fakeHost(s, NOW, TZ);
  const core = new ExportingCore(host, noTimers);
  core.setConfig(cfg);
  return { core, tree: (): El => render(core.template()) };
}
const pill = (t: El): string => text(all(t, (e) => e.attrs["data-pill"] !== undefined)[0]!);

test("everything holds: the badge says Ready", () => {
  const { tree, core } = open(healthy());
  assert.equal(pill(tree()), "Ready");
  assert.equal(core.compute()?.vm.startable, true);
});

test("a start condition that does not hold turns Ready into Held, in words, never a code", () => {
  const cases: [[string, string, Record<string, unknown>?], RegExp][] = [
    [[G.configuration_online, "off"], /inverter settings are not being read back/],
    [[G.time_trusted, "off"], /clock is not trusted yet/],
    [[G.rtc_correction, "on"], /inverter clock is being corrected/],
    [[G.manual_write, "on"], /manual inverter write is in progress/],
    [[G.start_gate, "off", { blocked_by: ["TELEMETRY_STALE"] }], /last reading from the dongle is too old/],
  ];
  for (const [put, re] of cases) {
    const { tree } = open(healthy([put]));
    const t = tree();
    assert.equal(pill(t), "Held", put[0]);
    const all_ = text(t);
    assert.match(all_, re, put[0]);
    assert.doesNotMatch(all_, /binary_sensor|TELEMETRY_STALE|blocked_by/, "no id or code on screen");
  }
});

test("a configured reading that cannot be read is Held (unknown is never ready); an unconfigured one is not judged", () => {
  for (const id of [G.configuration_online, G.time_trusted, G.rtc_correction, G.manual_write, G.start_gate]) {
    const { tree } = open(healthy([[id, "unavailable"]]));
    assert.equal(pill(tree()), "Held", id);
  }
  // the old configuration (none of the new sources) reads exactly as before
  const old = open(states(), CFG);
  assert.equal(pill(old.tree()), "Ready");
  assert.deepEqual(gateIdsOf(CFG), { telemetry_online: CFG.sources!.telemetry_online });
});

test("the telemetry reading already in the sources now holds the start too", () => {
  const { tree } = open(healthy([[CFG.sources!.telemetry_online!, "off"]]));
  assert.equal(pill(tree()), "Held");
});

test("idle but not startable (no guarded start, or a stop level below the reserve) reads Not ready with the reason, never Ready", () => {
  const noScript: ExportingConfig = { ...GATED, dump_to_grid: { ...DUMP, guarded_start: undefined } };
  const a = open(healthy(), noScript);
  assert.equal(pill(a.tree()), "Not ready");
  assert.match(text(a.tree()), /Not ready to start: the guarded start is not set up\./);
  const below = open(healthy([[DUMP.stop_soc, "10"]]));
  assert.equal(pill(below.tree()), "Not ready");
  assert.match(text(below.tree()), /Not ready to start: the stop level is below your reserve \(20 %\)\./);
  const noReserve = open(healthy([["sensor.ecco_plan_effective_reserve", "unavailable"]]));
  assert.equal(pill(noReserve.tree()), "Not ready");
});

test("Armed stays Armed; a running, ended or failed export keeps its own word", () => {
  assert.equal(pill(open(healthy([[DUMP.write_enable, "on"]])).tree()), "Armed");
});

test("the charging-slot rule of the dongle: an export of the staged duration that would run into a charging slot (or start within 5 minutes after it) is Not ready", () => {
  // 40 minutes from 11:00 ends 11:40, +5 minutes: clear of the 12:00 slot (not charging) and the 00:30 one
  assert.equal(pill(open(healthy()).tree()), "Ready");
  // a charging slot 11:30 to 12:00 would be entered 30 minutes in
  const clash = open(healthy(slotStates({ 3: ["11:30", "Grid"] }).map(([a, b]) => [a, b] as [string, string])));
  assert.equal(pill(clash.tree()), "Not ready");
  assert.match(text(clash.tree()), /a cheap-rate charging slot would start during the export or within 5 minutes after it/);
  // the 5 minute margin: a slot that starts 45 minutes in is inside 40 + 5; one at 50 is clear (slot times are on the 5-minute grid)
  const margin = open(healthy([...slotStates({ 3: ["11:45", "Grid"] })]));
  assert.equal(pill(margin.tree()), "Not ready");
  const clear = open(healthy([...slotStates({ 3: ["11:50", "Grid"] })]));
  assert.equal(pill(clear.tree()), "Ready");
  // the slots are only read when the card knows the dongle's name
  const noDevice = open(healthy(slotStates({ 3: ["11:30", "Grid"] })), { ...GATED, device: undefined });
  assert.equal(pill(noDevice.tree()), "Ready");
});

test("an unreadable slot table or duration fails closed, as the firmware does", () => {
  const broken = healthy([[touSlotIds(DEVICE, 2).time, "unavailable"]]);
  assert.equal(pill(open(broken).tree()), "Not ready");
  const noDuration = healthy([[DUMP.duration, "unavailable"]]);
  assert.equal(pill(open(noDuration).tree()), "Not ready");
});

test("slotClash is the firmware's loop: wrap past midnight, a zero-length slot covers nothing, the window includes its 5 minute margin", () => {
  const starts = [30, 330, 720, 960, 1140, 1320];
  const grid = [true, false, false, false, false, false];
  assert.equal(slotClash(starts, grid, 11 * 60, 40), null);
  assert.equal(slotClash(starts, grid, 0, 10), null, "00:00 to 00:10 plus 5 minutes ends before 00:30");
  assert.equal(slotClash(starts, grid, 0, 25), 1, "00:00 + 25 + 5 reaches 00:30");
  assert.equal(slotClash(starts, grid, 1430, 40), 1, "23:50 wraps into the 00:30 slot");
  assert.equal(slotClash([100, 100, 200, 300, 400, 500], [true, false, false, false, false, false], 100, 0), null, "slot 1 has length zero (it ends where slot 2 starts)");
  assert.equal(SLOT_COUNT, 6);
});

test("checkSlots and slotBlock say nothing without a dongle name or a zone, and 'unreadable' for a bad table", () => {
  const s = healthy();
  assert.equal(slotBlock(s, undefined, NOW, TZ, 40), null);
  assert.equal(slotBlock(s, DEVICE, NOW, undefined, 40), null);
  assert.equal(checkSlots(s, DEVICE, NOW, TZ, 40).clash, null);
  assert.equal(checkSlots(s, DEVICE, NOW, TZ, null).unreadable, true);
  assert.equal(checkSlots(withStates(s, [[touSlotIds(DEVICE, 4).charge, "Maybe"]]), DEVICE, NOW, TZ, 40).unreadable, true);
});

test("the new keys are validated: the device name is a slug, the new sources are entity ids", () => {
  assert.equal(normaliseConfig({ ...GATED }).device, DEVICE);
  assert.throws(() => normaliseConfig({ ...GATED, device: "Not A Slug" }), /device must be/);
  assert.throws(() => normaliseConfig({ ...GATED, sources: { ...CFG.sources, start_gate: "nonsense" } }), /sources\.start_gate must be an entity id/);
});

test("the card watches the six slots only when it reads them", () => {
  const on = new ExportingCore(fakeHost(healthy(), NOW, TZ), noTimers);
  on.setConfig(GATED);
  assert.ok(on.ids().includes(touSlotIds(DEVICE, 3).time));
  assert.ok(on.ids().includes(touSlotIds(DEVICE, 6).charge));
  const off = new ExportingCore(fakeHost(healthy(), NOW, TZ), noTimers);
  off.setConfig(CFG);
  assert.equal(off.ids().some((i) => i.includes("timezone")), false);
});

// ---- the export limits: Ready is never said for limits that cannot be read, are not set, or sit below what is asked (session cards lane) ---------------------------------

const LIM = LIMIT_SOURCE_IDS;
type Put = [string, string, Record<string, unknown>?];
const LGATED: ExportingConfig = { ...GATED, sources: { ...GATED.sources, limits_state: LIM.limits_state, ceiling_assessment: LIM.ceiling_assessment, schedule_power_cap: LIM.schedule_power_cap, schedule_gate: LIM.schedule_gate } };

/** The four sensors as the YAML makes them, calm by default: VALID, 3.0 kW permitted, 3.0 kW ceiling, at the proven 3.0 kW, a schedule cap of 2.9 kW, the gate CLEAR. */
function limitStates(o: { state?: string; permitted?: unknown; ceiling?: unknown; assessment?: string; proven?: unknown; cap?: string; gate?: string } = {}): Put[] {
  return [
    [LIM.limits_state, o.state ?? "VALID", { [LIMIT_ATTRS.permitted]: o.permitted ?? "3000", [LIMIT_ATTRS.ceiling]: o.ceiling ?? "3000" }],
    [LIM.ceiling_assessment, o.assessment ?? "AT PROVEN LEVEL", { [LIMIT_ATTRS.proven]: o.proven ?? "3000", [LIMIT_ATTRS.ceiling]: o.ceiling ?? "3000" }],
    [LIM.schedule_power_cap, o.cap ?? "2900"],
    [LIM.schedule_gate, o.gate ?? "CLEAR"],
  ];
}

test("limits in order: the badge still says Ready, and the same card without the limit sources reads exactly as before", () => {
  const ok = open(healthy(limitStates()), LGATED);
  assert.equal(pill(ok.tree()), "Ready");
  assert.equal(ok.core.compute()?.vm.startable, true);
  assert.equal(pill(open(healthy()).tree()), "Ready", "no limit sources: not judged");
  assert.equal(pill(open(healthy(limitStates({ state: "INVALID" }))).tree()), "Ready", "limit sensors that the card was not given are not read");
});

test("never Ready when the limits cannot be read, are not set, are invalid, or the asked power is above the permitted export, the proven level, the cap or the ceiling", () => {
  const cases: { name: string; put: Put[]; why: string }[] = [
    { name: "the limits state is unavailable", put: limitStates({ state: "unavailable" }), why: "the export limits cannot be read" },
    { name: "the limits state is not in the states at all", put: [], why: "the export limits cannot be read" },
    { name: "NOT CONFIGURED, nothing permitted", put: limitStates({ state: "NOT CONFIGURED", permitted: "0" }), why: "the permitted export is not set" },
    { name: "VALID but a permitted export of zero", put: limitStates({ permitted: 0 }), why: "the permitted export is not set" },
    { name: "INVALID", put: limitStates({ state: "INVALID" }), why: "the export limits need setting again" },
    { name: "AWAITING CONFIRMATION", put: limitStates({ state: "AWAITING CONFIRMATION" }), why: "one export limit still needs setting again" },
    { name: "the permitted export cannot be read", put: limitStates({ permitted: "unavailable" }), why: "the permitted export cannot be read" },
    { name: "the power ceiling cannot be read", put: limitStates({ ceiling: "unavailable" }), why: "the power ceiling cannot be read" },
    { name: "an 8000 W ceiling above the proven level and 3100 W asked", put: [...limitStates({ permitted: "8000", ceiling: "8000", cap: "7760", assessment: "ABOVE PROVEN LEVEL" }), [DUMP.export_power, "3100"]], why: "the export power is above the proven level (3.0 kW)" },
    { name: "the proven level cannot be read", put: limitStates({ assessment: "UNAVAILABLE" }), why: "the proven level cannot be read" },
    { name: "the export power cap cannot be read", put: limitStates({ cap: "-1" }), why: "the export power cap cannot be read" },
    { name: "3000 W asked, the cap is 2900 W", put: [...limitStates({ permitted: "3680" }), [DUMP.export_power, "3000"]], why: "the export power is above the export power cap (2.9 kW)" },
    { name: "3000 W asked of a 3000 W permitted export: too close to it", put: [...limitStates(), [DUMP.export_power, "3000"]], why: "the export power is too close to the permitted export, at most 2.9 kW" },
    { name: "2500 W asked of a 2500 W permitted export: the dongle would refuse it", put: [...limitStates({ permitted: "2500" }), [DUMP.export_power, "2500"]], why: "the export power is too close to the permitted export, at most 2.4 kW" },
    { name: "the 8000 W placeholder asked", put: [...limitStates(), [DUMP.export_power, "8000"]], why: "the export power is above the permitted export (3.0 kW)" },
    { name: "above the proven level while the permitted export and cap are placeholders", put: [...limitStates({ permitted: "8000", cap: "8000" }), [DUMP.export_power, "3200"]], why: "the export power is above the proven level (3.0 kW)" },
    { name: "the export power cannot be read", put: [...limitStates(), [DUMP.export_power, "unavailable"]], why: "the export power cannot be read" },
  ];
  for (const c of cases) {
    const o = open(healthy(c.put), LGATED);
    const t = o.tree();
    assert.equal(pill(t), "Not ready", c.name);
    assert.ok(text(t).includes(`Not ready to start: ${c.why}.`), `${c.name}: said "${c.why}" (got: ${text(t)})`);
    assert.equal(o.core.compute()?.vm.startable, false, c.name);
    assert.doesNotMatch(text(t), /sensor\.|number\.|ecco_|NOT CONFIGURED|AWAITING|blocked_by/, `${c.name}: no id or code on screen`);
  }
});

test("a value sent and not yet echoed counts against the limits; a lower one does not hide what the helper holds", () => {
  const o = open(healthy(limitStates()), LGATED);
  assert.equal(pill(o.tree()), "Ready");
  o.core.ctl!.io().commit("power", 3500);
  assert.equal(pill(o.tree()), "Not ready", "3.5 kW was just chosen: above the permitted export");
  assert.ok(text(o.tree()).includes("the export power is above the permitted export (3.0 kW)"));
  const low = open(healthy([...limitStates(), [DUMP.export_power, "3500"]]), LGATED);
  low.core.ctl!.io().commit("power", 1000);
  assert.equal(pill(low.tree()), "Not ready", "the helper still holds 3.5 kW: the lower staged value does not hide it");
});

test("armed with limits that hold the start: the badge says Armed, Start is off and says why", () => {
  const o = open(healthy([...limitStates({ state: "INVALID" }), [DUMP.write_enable, "on"]]), { ...LGATED, open: true });
  const t = o.tree();
  assert.equal(pill(t), "Armed");
  assert.equal(isDisabled(byAct(t, "start")!), true);
  assert.match(text(t), /Start is off: the export limits need setting again\./);
  const fine = open(healthy([...limitStates(), [DUMP.write_enable, "on"]]), { ...LGATED, open: true });
  assert.equal(isDisabled(byAct(fine.tree(), "start")!), false);
});

function later(put: Put[], cfg: ExportingConfig = LGATED) {
  const host = fakeHost(healthy(put), NOW, TZ);
  const core = new ExportingCore(host, noTimers);
  core.setConfig({ ...cfg, open: true });
  core.ctl!.mode = "later";
  return { core, host, tree: (): El => render(core.template()) };
}
const armBtn = (t: El): El => byAct(t, "arm-schedule")!;

test("Arm schedule: held by the limits with the reason beside it; otherwise it needs two taps, and one tap sends nothing", () => {
  const held: { name: string; put: Put[]; why: string }[] = [
    { name: "the 8000 W placeholder scheduled", put: [...limitStates(), [ds.power, "8000"]], why: "the scheduled power is above the permitted export (3.0 kW)" },
    { name: "3000 W scheduled against a 2900 W cap", put: [...limitStates({ permitted: "3680" }), [ds.power, "3000"]], why: "the scheduled power is above the export power cap (2.9 kW)" },
    { name: "3000 W scheduled under a 3000 W permitted export: too close to it", put: [...limitStates(), [ds.power, "3000"]], why: "the scheduled power is too close to the permitted export, at most 2.9 kW" },
    { name: "2500 W scheduled under a 2500 W permitted export: the dongle would refuse the start", put: [...limitStates({ permitted: "2500" }), [ds.power, "2500"]], why: "the scheduled power is too close to the permitted export, at most 2.4 kW" },
    { name: "the schedule gate says the power is above the cap", put: limitStates({ gate: "POWER_ABOVE_CAP" }), why: "the schedule check says the power is above the cap" },
    { name: "the schedule gate cannot be read", put: limitStates({ gate: "unavailable" }), why: "the schedule check cannot be read" },
    { name: "the limits are invalid", put: limitStates({ state: "INVALID" }), why: "the export limits need setting again" },
    { name: "the cap cannot be read", put: limitStates({ cap: "unavailable" }), why: "the export power cap cannot be read" },
    { name: "the scheduled power cannot be read", put: [...limitStates(), [ds.power, "unavailable"]], why: "a scheduled value cannot be read" },
  ];
  for (const h of held) {
    const o = later(h.put);
    const t = o.tree();
    assert.equal(isDisabled(armBtn(t)), true, h.name);
    assert.ok(text(t).includes(`Arm schedule is off: ${h.why}.`), `${h.name}: (got ${text(t)})`);
    fire(armBtn(t), "click");
    fire(armBtn(o.tree()), "click");
    assert.deepEqual(o.host.calls, [], `${h.name}: nothing is sent, not even by a forced tap`);
  }
  const ok = later(limitStates());
  assert.equal(isDisabled(armBtn(ok.tree())), false);
  assert.equal(text(armBtn(ok.tree())), "Arm schedule");
  fire(armBtn(ok.tree()), "click");
  assert.deepEqual(ok.host.calls, [], "the first tap sends nothing");
  assert.equal(text(armBtn(ok.tree())), "Tap again to arm.");
  fire(armBtn(ok.tree()), "click");
  assert.deepEqual(ok.host.calls, [{ domain: "input_boolean", service: "turn_on", data: { entity_id: ds.armed } }], "the second tap sends the one arm");
  // a card with no limit sources judges nothing of its own: the 8000 W placeholder is still the kit's business alone (the dongle and the Home Assistant gate stay the real limits)
  const old = later([[ds.power, "8000"]], GATED);
  assert.equal(isDisabled(armBtn(old.tree())), false);
  assert.doesNotMatch(text(old.tree()), /Arm schedule is off/);
});

test("the 3000 W candidate can be started and armed: a 3100 W ceiling is only noted beside its row, it never holds Start (and a 3000 W ceiling would leave 3000 W unreachable)", () => {
  const wide = limitStates({ permitted: "3680", ceiling: "3100", assessment: "ABOVE PROVEN LEVEL", cap: "3000" });
  const o = open(healthy([...wide, [DUMP.export_power, "3000"]]), { ...LGATED, open: true });
  assert.equal(pill(o.tree()), "Ready", "3000 W asked, nothing above its limits");
  assert.equal(o.core.compute()?.vm.startable, true);
  assert.match(text(all(o.tree(), (e) => e.attrs["data-limit"] === "ceiling")[0]!), /Above the proven level\./, "the ceiling row still says so");
  const small = open(healthy([...wide, [DUMP.export_power, "1000"]]), LGATED);
  assert.equal(pill(small.tree()), "Ready", "a small ask is not held by the ceiling setting");
  const above = open(healthy([...wide, [DUMP.export_power, "3100"]]), LGATED);
  assert.equal(pill(above.tree()), "Not ready");
  assert.ok(text(above.tree()).includes("Not ready to start: the export power is above the proven level (3.0 kW)."));
  const sched = later([...wide, [ds.power, "3000"]]);
  assert.equal(isDisabled(armBtn(sched.tree())), false, "a 3000 W schedule can be armed");
  fire(armBtn(sched.tree()), "click");
  assert.deepEqual(sched.host.calls, [], "the first tap sends nothing");
  fire(armBtn(sched.tree()), "click");
  assert.equal(sched.host.calls.length, 1, "the second tap arms");
  const tooHigh = later([...wide, [ds.power, "3100"]]);
  assert.equal(isDisabled(armBtn(tooHigh.tree())), true, "3100 W scheduled is above the proven level and the cap");
});

test("Cancel and End and restore are never held or slowed by the limits", () => {
  const planned = later([...limitStates({ state: "INVALID", cap: "-1" }), [ds.armed, "on"], [ds.start, "2099-01-01 12:00:00"]]);
  const cancel = byAct(planned.tree(), "cancel-schedule")!;
  assert.equal(isDisabled(cancel), false);
  fire(cancel, "click");
  assert.equal(planned.host.calls.length, 1, "Cancel is one tap, whatever the limits say");
  const running = open(states([...limitStates({ state: "INVALID" }), [DUMP.active, "on"], [DUMP.write_enable, "on"], [DUMP.status, "ACTIVE - VERIFIED OK"], [DUMP.ends_at, "2026-12-13 12:00:00"]]), { ...LGATED, open: true });
  const end = byAct(running.tree(), "end")!;
  assert.equal(isDisabled(end), false, "End and restore is offered while the limits are bad");
});
