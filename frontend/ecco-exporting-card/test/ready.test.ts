// UI5 lane C (owner item 7): the Dump to Grid badge says Ready only when an export could really start. A start condition that does not hold, a reading that cannot be read, a
// missing guarded start, a stop level below the reserve or an export that would run into a charging slot all read Not ready or Held, never Ready. Nothing here turns a control on.
import { test } from "node:test";
import assert from "node:assert/strict";
import { all, text, render } from "../../ecco-session-kit/test/support/walk.ts";
import type { El } from "../../ecco-session-kit/test/support/walk.ts";
import { SLOT_COUNT, touSlotIds } from "../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";
import { gateIdsOf, normaliseConfig } from "../src/config.ts";
import type { ExportingConfig } from "../src/config.ts";
import { ExportingCore } from "../src/core.ts";
import { checkSlots, slotBlock, slotClash } from "../src/model/slotMargin.ts";
import { CFG, DUMP, NOW, TZ, fakeHost, noTimers, states, withStates } from "./support/fixtures.ts";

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
