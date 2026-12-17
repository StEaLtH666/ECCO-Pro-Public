// Planned actions: the six slots, the armed schedules, the owner's overrides, the running flags, the 24 hour lanes and the step list.
import assert from "node:assert/strict";
import { test } from "node:test";
import { buildLanes, buildSteps, nextPlannedToday, readSources, stepsFootnote } from "../src/model/actions.ts";
import type { DayCtx, Sources } from "../src/model/actions.ts";
import { readIntel } from "../src/model/intel.ts";
import { readOverrides, readRunning, readSchedule, readWindows } from "../src/model/schedule.ts";
import { clipToDay, dayNumber, hhmm, localDateKey, localMinute, tomorrowKey } from "../src/model/time.ts";
import { COPY } from "../src/copy.ts";
import { ENTITIES, NOW, SLUG, TZ, baseStates, config, localText, overrideStates, s, slotStates } from "./support.ts";
import type { States } from "../../ecco-design/src/types.ts";

function ctx(which: "today" | "tomorrow", nowMs = NOW): DayCtx {
  const todayKey = localDateKey(nowMs, TZ);
  const dn = dayNumber(todayKey) as number;
  const nowMinute = localMinute(nowMs, TZ);
  return { which, key: which === "today" ? todayKey : tomorrowKey(nowMs, TZ), dn: which === "today" ? dn : dn + 1, nowMs, nowAbs: dn * 1440 + nowMinute, nowMinute, tz: TZ };
}

function sourcesFor(states: States, nowMs = NOW): Sources {
  return readSources(states, config(), readIntel(states, nowMs), nowMs, TZ);
}

// ---- the six slots -------------------------------------------------------------------------------------------------------------------------

test("the Grid slot of the six slots is the cheap-rate window: start, length, end and its target", () => {
  const r = readWindows(slotStates(), SLUG);
  assert.ok(r.readable);
  if (!r.readable) return;
  assert.deepEqual(r.windows, [{ startMin: 30, lengthMin: 300, endMin: 330, targetPct: 80, whole: false }]);
});

test("a window that wraps midnight, two windows, a whole-day table and adjacent slots with different targets", () => {
  const wrap = readWindows(slotStates([["23:00", 8000, 90, "Grid"], ["05:00", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["21:00", 8000, 5, "None"]]), SLUG);
  assert.ok(wrap.readable && wrap.windows.length === 1);
  if (wrap.readable) assert.deepEqual(wrap.windows[0], { startMin: 1380, lengthMin: 360, endMin: 300, targetPct: 90, whole: false });

  const two = readWindows(slotStates([["00:30", 8000, 80, "Grid"], ["05:30", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 60, "Grid"], ["16:00", 8000, 5, "None"], ["20:00", 8000, 5, "None"]]), SLUG);
  assert.ok(two.readable && two.windows.length === 2);
  if (two.readable) assert.deepEqual(two.windows.map((w) => [w.startMin, w.lengthMin]), [[30, 300], [840, 120]]);

  const whole = readWindows(slotStates([["00:00", 8000, 80, "Grid"], ["04:00", 8000, 80, "Grid"], ["08:00", 8000, 80, "Grid"], ["12:00", 8000, 80, "Grid"], ["16:00", 8000, 80, "Grid"], ["20:00", 8000, 80, "Grid"]]), SLUG);
  assert.ok(whole.readable && whole.windows[0]?.whole === true && whole.windows[0].lengthMin === 1440);

  const mixed = readWindows(slotStates([["00:30", 8000, 80, "Grid"], ["02:00", 8000, 90, "Grid"], ["05:30", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"]]), SLUG);
  assert.ok(mixed.readable);
  if (mixed.readable) assert.equal(mixed.windows[0]?.targetPct, null, "two targets in one window: no single target is stated");
});

test("an unreadable table is unreadable with a reason, never 'no window'", () => {
  const states = slotStates();
  delete states[`sensor.${SLUG}_ecco_timezone3_charge`];
  const r = readWindows(states, SLUG);
  assert.equal(r.readable, false);
  if (!r.readable) assert.match(r.reason, /six TOU slots cannot all be read|six slots/i);
  assert.equal(readWindows(slotStates(), null).readable, false);
  const bad = slotStates();
  bad[`sensor.${SLUG}_ecco_timezone2_time`] = s("unavailable");
  assert.equal(readWindows(bad, SLUG).readable, false);
});

test("no Grid slot in a readable table is a readable empty list", () => {
  const r = readWindows(slotStates([["00:30", 8000, 5, "None"], ["05:30", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["22:00", 8000, 5, "None"]]), SLUG);
  assert.deepEqual(r, { readable: true, windows: [] });
});

// ---- schedules, overrides, running flags ---------------------------------------------------------------------------------------------

const FREE = { armed: ENTITIES.free_power_armed, start: ENTITIES.free_power_start, duration: ENTITIES.free_power_duration, power: ENTITIES.free_power_power };

test("an armed schedule reads as an event; not armed reads as nothing; an unreadable flag or start is unreadable", () => {
  const base: States = { [FREE.armed]: s("on"), [FREE.start]: s("2030-01-16 12:00:00"), [FREE.duration]: s("60"), [FREE.power]: s("5000") };
  const r = readSchedule(base, "free_power", FREE);
  assert.ok(r.readable && r.event);
  if (r.readable && r.event) {
    assert.equal(r.event.startMinute, 720);
    assert.equal(r.event.lengthMin, 60);
    assert.equal(r.event.powerW, 5000);
    assert.equal(r.event.dayKey, "2030-01-16");
  }
  assert.deepEqual(readSchedule({ ...base, [FREE.armed]: s("off") }, "free_power", FREE), { readable: true, event: null });
  assert.equal(readSchedule({ ...base, [FREE.armed]: s("unavailable") }, "free_power", FREE).readable, false);
  assert.equal(readSchedule({ ...base, [FREE.start]: s("unknown") }, "free_power", FREE).readable, false, "armed with an unreadable start is not 'nothing'");
  assert.equal(readSchedule({ ...base, [FREE.duration]: s("0") }, "free_power", FREE).readable, false);
  assert.equal(readSchedule(base, "free_power", { armed: FREE.armed }).readable, false, "not set up");
  const noPower = readSchedule({ ...base, [FREE.power]: s("unavailable") }, "free_power", FREE);
  assert.ok(noPower.readable && noPower.event && noPower.event.powerW === null, "a missing power is null, never 0");
});

test("the owner's overrides: running ones are listed with their expiry; an unreadable record makes the list incomplete", () => {
  const now = NOW;
  const running = overrideStates({ hold_battery: { startMs: now - 10 * 60000, endMs: now + 60 * 60000 } }, now);
  const r = readOverrides(running, now, TZ);
  assert.equal(r.readable, true);
  assert.equal(r.incomplete, false);
  assert.equal(r.rows.length, 1);
  assert.equal(r.rows[0]?.label, "Hold battery");
  assert.equal(r.rows[0]?.kind, "hold_battery");
  assert.equal(r.rows[0]?.dayKey, "2030-01-16");
  assert.equal(r.rows[0]?.minute, 190, "03:10");
  assert.equal(r.rows[0]?.remainingMin, 60);

  const none = readOverrides(overrideStates({}, now), now, TZ);
  assert.deepEqual([none.readable, none.rows.length, none.incomplete], [true, 0, false]);

  const broken = { ...running, "input_datetime.ecco_plan_override_skip_tonight_expires": s("unavailable") };
  const b = readOverrides(broken, now, TZ);
  assert.equal(b.incomplete, true, "an override record that cannot be read is never shown as ended");

  assert.deepEqual(readOverrides({}, now, TZ), { readable: false, rows: [], incomplete: false }, "no helper at all: the card cannot tell");
});

test("what is running: on, unreadable, and not set up are three different answers", () => {
  const ids = { gentle: ENTITIES.gentle_active, free_power: ENTITIES.free_power_active, dump: ENTITIES.dump_active };
  const allOff: States = { [ids.gentle]: s("off"), [ids.free_power]: s("off"), [ids.dump]: s("off") };
  assert.deepEqual(readRunning(allOff, ids), { on: [], unreadable: [], notSetUp: false });
  assert.deepEqual(readRunning({ ...allOff, [ids.gentle]: s("on") }, ids).on, ["gentle"]);
  assert.deepEqual(readRunning({ ...allOff, [ids.dump]: s("unknown") }, ids).unreadable, ["dump"], "unknown is never off");
  assert.deepEqual(readRunning({ ...allOff, [ids.free_power]: s("unavailable") }, ids).unreadable, ["free_power"]);
  assert.equal(readRunning({}, {}).notSetUp, true);
  assert.deepEqual(readRunning({}, ids).unreadable.length, 3, "a configured flag with no state is unreadable");
});

// ---- time helpers ---------------------------------------------------------------------------------------------------------------------

test("clipToDay clips an event onto one day's axis and says where it came from", () => {
  const dn = 100;
  assert.deepEqual(clipToDay(dn * 1440 + 30, 300, dn), { from: 30, to: 330, fromBefore: false, toAfter: false });
  assert.deepEqual(clipToDay((dn - 1) * 1440 + 1380, 360, dn), { from: 0, to: 300, fromBefore: true, toAfter: false });
  assert.deepEqual(clipToDay(dn * 1440 + 1380, 360, dn), { from: 1380, to: 1440, fromBefore: false, toAfter: true });
  assert.equal(clipToDay((dn - 1) * 1440 + 30, 300, dn), null);
  assert.equal(clipToDay(dn * 1440, 0, dn), null);
  assert.equal(hhmm(330), "05:30");
  assert.equal(hhmm(1440), "24:00");
});

// ---- lanes -----------------------------------------------------------------------------------------------------------------------------

const lane = (m: ReturnType<typeof buildLanes>, key: string) => m.lanes.find((l) => l.key === key) as NonNullable<ReturnType<typeof buildLanes>["lanes"][number]>;
const round = (n: number) => Math.round(n * 100) / 100;

test("Today with Gentle running inside the window: solid up to now, hatched for the rest, a now tick; the other lanes honestly empty", () => {
  const states = baseStates(NOW, { [ENTITIES.gentle_active]: s("on") });
  const src = sourcesFor(states);
  const m = buildLanes(src, ctx("today"), null);
  assert.equal(m.isToday, true);
  assert.equal(round(m.nowPct as number), round((130 / 1440) * 100));
  const cheap = lane(m, "cheap");
  assert.equal(cheap.note, "00:30 to 05:30, every night");
  assert.deepEqual(cheap.segs.map((x) => x.kind), ["real"]);
  const g = lane(m, "gentle");
  assert.deepEqual(g.segs.map((x) => x.kind), ["real", "planned"]);
  assert.equal(round(g.segs[0]?.fromPct as number), round((30 / 1440) * 100));
  assert.equal(round(g.segs[0]?.toPct as number), round((130 / 1440) * 100), "the solid part ends at now");
  assert.equal(round(g.segs[1]?.toPct as number), round((330 / 1440) * 100));
  assert.equal(g.note, "running now, window 00:30 to 05:30");
  assert.equal(lane(m, "free").note, COPY.plan.nothingArmed);
  assert.equal(lane(m, "dump").note, COPY.plan.nothingArmed);
  assert.equal(lane(m, "free").state, "empty");
  assert.equal(m.allReadable, true);
  assert.deepEqual(m.axis, ["00:00", "06:00", "12:00", "18:00", "24:00"]);
});

test("Tomorrow: the window is hatched, there is no now tick, and an armed Free Power and Dump schedule appear on their own lanes", () => {
  const states = baseStates(NOW, {
    [ENTITIES.free_power_armed]: s("on"),
    [ENTITIES.dump_armed]: s("on"),
    [ENTITIES.free_power_start]: s("2030-01-17 12:00:00"),
    [ENTITIES.dump_start]: s("2030-01-17 16:30:00"),
  });
  const m = buildLanes(sourcesFor(states), ctx("tomorrow"), null);
  assert.equal(m.nowPct, null);
  assert.deepEqual(lane(m, "gentle").segs.map((x) => x.kind), ["planned"]);
  assert.equal(lane(m, "gentle").note, "window 00:30 to 05:30");
  const f = lane(m, "free");
  assert.equal(f.note, "12:00, up to 5.0 kW for 1 h");
  assert.deepEqual(f.segs.map((x) => [x.kind, round(x.fromPct), round(x.toPct)]), [["planned", 50, round((780 / 1440) * 100)]]);
  const d = lane(m, "dump");
  assert.equal(d.note, "16:30, 2.0 kW down to 30 % for 40 min");
  assert.equal(d.segs.length, 1);
});

test("a window that wraps midnight is drawn at both ends of the day", () => {
  const states = baseStates(NOW, slotStates([["23:00", 8000, 90, "Grid"], ["05:00", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["21:00", 8000, 5, "None"]]));
  const m = buildLanes(sourcesFor(states), ctx("tomorrow"), null);
  const c = lane(m, "cheap");
  assert.equal(c.segs.length, 2);
  assert.deepEqual(c.segs.map((x) => [round(x.fromPct), round(x.toPct)]), [[0, round((300 / 1440) * 100)], [round((1380 / 1440) * 100), 100]]);
  assert.equal(c.note, "23:00 to 05:00, every night");
});

test("a source that cannot be read says 'Cannot be read', never 'Nothing planned'", () => {
  const states = baseStates(NOW);
  delete states[`sensor.${SLUG}_ecco_timezone4_power`];
  states[ENTITIES.free_power_armed] = s("unavailable");
  states[ENTITIES.dump_active] = s("unknown");
  const m = buildLanes(sourcesFor(states), ctx("today"), null);
  assert.equal(lane(m, "cheap").note, COPY.plan.cannotRead);
  assert.equal(lane(m, "gentle").note, COPY.plan.cannotRead);
  assert.equal(lane(m, "free").note, COPY.plan.cannotRead);
  assert.equal(lane(m, "dump").note, COPY.plan.cannotRead, "the Dump flag cannot be read, so the lane cannot say nothing is armed");
  assert.equal(m.allReadable, false);
  for (const l of m.lanes) assert.equal(l.state, "unreadable");
});

test("a past window that did not run is drawn as past, and a running session outside any window says so", () => {
  const late = Date.parse("2030-01-16T10:00:00Z");
  const m = buildLanes(sourcesFor(baseStates(late), late), ctx("today", late), null);
  assert.deepEqual(lane(m, "gentle").segs.map((x) => x.kind), ["past"]);
  const running = baseStates(late, { [ENTITIES.gentle_active]: s("on") });
  const m2 = buildLanes(sourcesFor(running, late), ctx("today", late), null);
  assert.equal(lane(m2, "gentle").note, COPY.plan.runningOutside);
});

test("a Saving Session export that Intelligence suggests is hatched dotted on the Dump lane and marked suggested", () => {
  const states = baseStates(NOW);
  const ex = states["sensor.ecco_intel_export_event"];
  assert.ok(ex);
  const valid = (states["sensor.ecco_intel_charge_target"]?.attributes as Record<string, unknown>).valid_until;
  states["sensor.ecco_intel_export_event"] = {
    state: "3.2",
    attributes: { ...(ex?.attributes as object), status: "OK", valid_until: valid, advice: { export_advised: true, export_kwh: 3.2, event: { label: "SYNTHETIC EVENT", start: "2030-01-16T22:00:00+00:00", end: "2030-01-16T23:00:00+00:00" } } },
  };
  const m = buildLanes(sourcesFor(states), ctx("today"), null);
  const d = lane(m, "dump");
  assert.deepEqual(d.segs.map((x) => x.kind), ["suggested"]);
  assert.equal(d.note, "Saving Session 22:00 to 23:00 (suggested, not scheduled)");
});

// ---- steps -----------------------------------------------------------------------------------------------------------------------------

test("Today with Gentle running: the window opened, the charge is running now, the window closes, in time order", () => {
  const states = baseStates(NOW, { [ENTITIES.gentle_active]: s("on") });
  const steps = buildSteps(sourcesFor(states), ctx("today"), { gentleSentence: "Charging at 60 A towards 80 %.", gentleTargetPct: 80, gridKwh: null });
  assert.deepEqual(steps.map((x) => [x.time, x.title, x.state]), [["00:30", COPY.plan.windowOpened, "done"], ["Now", COPY.plan.gentleRunning, "now"], ["05:30", COPY.plan.windowCloses, "planned"]]);
  assert.equal(steps[1]?.detail, "Charging at 60 A towards 80 %.");
  for (const x of steps) assert.equal(x.estimate, null);
});

test("Tomorrow: the window opens with the target and the planned grid energy (a Forecast), then closes", () => {
  const steps = buildSteps(sourcesFor(baseStates(NOW)), ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: 80, gridKwh: 3.8 });
  assert.deepEqual(steps.map((x) => [x.time, x.title]), [["00:30", COPY.plan.windowOpens], ["05:30", COPY.plan.windowCloses]]);
  assert.equal(steps[0]?.detail, "Charge to 80 % if nothing changes. ECCO chooses the current.");
  assert.deepEqual(steps[0]?.estimate, { text: "3.8 kWh from the grid", kind: "Forecast" });
  const noTarget = buildSteps(sourcesFor(baseStates(NOW)), ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  assert.equal(noTarget[0]?.detail, "Charge to 80 % if nothing changes. ECCO chooses the current.", "the slot's own target is used when the plan states none");
  assert.equal(noTarget[0]?.estimate, null, "no grid energy stated: no estimate is printed");
});

test("armed schedules become steps with an upper-bound energy labelled Estimate; the numbers are arithmetic, not invented", () => {
  const states = baseStates(NOW, { [ENTITIES.free_power_armed]: s("on"), [ENTITIES.dump_armed]: s("on"), [ENTITIES.free_power_start]: s("2030-01-17 12:00:00"), [ENTITIES.dump_start]: s("2030-01-17 16:30:00") });
  const steps = buildSteps(sourcesFor(states), ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  const free = steps.find((x) => x.id === "free");
  const dump = steps.find((x) => x.id === "dump");
  assert.equal(free?.time, "12:00");
  assert.equal(free?.detail, "5.0 kW for 1 h, armed by you.");
  assert.deepEqual(free?.estimate, { text: "up to 5.0 kWh", kind: "Estimate" });
  assert.equal(free?.tag, COPY.plan.tagArmed);
  assert.equal(dump?.time, "16:30");
  assert.equal(dump?.detail, "2.0 kW down to 30 %, up to 40 min, armed by you.");
  assert.deepEqual(dump?.estimate, { text: "up to 1.3 kWh", kind: "Estimate" });
  assert.deepEqual(steps.map((x) => x.id).filter((i) => i === "free" || i === "dump"), ["free", "dump"], "time order");
});

test("overrides appear only while the owner has one running, and never as advice", () => {
  const states = baseStates(NOW, overrideStates({ hold_battery: { startMs: NOW - 600000, endMs: NOW + 3600000 }, prepare_power_cut: { startMs: NOW - 600000, endMs: NOW + 2 * 86400000 } }, NOW));
  const today = buildSteps(sourcesFor(states), ctx("today"), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  const hold = today.find((x) => x.id === "ov-hold_battery");
  const cut = today.find((x) => x.id === "ov-prepare_power_cut");
  assert.equal(hold?.title, "Hold battery is on");
  assert.match(hold?.detail ?? "", /^Until 03:10\. ECCO will not start an export or a Gentle charge\./);
  assert.match(cut?.detail ?? "", /Until Fri 18 Jan 02:10\./);
  assert.match(cut?.detail ?? "", /This is not a guaranteed backup\./);
  const tomorrow = buildSteps(sourcesFor(states), ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  assert.equal(tomorrow.some((x) => x.id.startsWith("ov-")), false, "neither ends tomorrow, so neither is listed on tomorrow's list");
  const idle = buildSteps(sourcesFor(baseStates(NOW, overrideStates({}, NOW))), ctx("today"), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  assert.equal(idle.some((x) => x.id.startsWith("ov-")), false, "an ended override is not listed");
  // an override that ends tomorrow is listed on tomorrow's list at its end time
  const endsTomorrow = baseStates(NOW, overrideStates({ skip_tonight: { startMs: NOW - 600000, endMs: Date.parse("2030-01-17T08:00:00Z") } }, NOW));
  const t2 = buildSteps(sourcesFor(endsTomorrow), ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  assert.equal(t2.find((x) => x.id === "ov-skip_tonight")?.time, "08:00");
});

test("an export hold with no override record is still said (never silence), and an unreadable record is noted", () => {
  const held = baseStates(NOW, { ...overrideStates({}, NOW), [ENTITIES.plan_export_hold]: s("held", { held_by: "prepare_power_cut" }) });
  const steps = buildSteps(sourcesFor(held), ctx("today"), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  assert.equal(steps.some((x) => x.id === "export-hold"), true);
  const broken = baseStates(NOW, { ...overrideStates({}, NOW), "input_datetime.ecco_plan_override_hold_battery_expires": s("unavailable") });
  assert.equal(stepsFootnote(sourcesFor(broken)), COPY.plan.overrideHeld);
  assert.equal(stepsFootnote(sourcesFor(baseStates(NOW, overrideStates({}, NOW)))), null);
  const noTable = baseStates(NOW);
  delete noTable[`sensor.${SLUG}_ecco_timezone1_soc`];
  assert.equal(stepsFootnote(sourcesFor(noTable)), COPY.plan.cannotListAll);
  // no plan helper at all: whether an override is running cannot be told, and the list says so
  const noHelpers: States = {};
  for (const [k, v] of Object.entries(baseStates(NOW))) if (!k.includes("ecco_plan_override")) noHelpers[k] = v;
  assert.equal(stepsFootnote(sourcesFor(noHelpers)), COPY.plan.cannotListAll);
});

test("nextPlannedToday: the first action that starts something, never a window closing or a suggestion", () => {
  const late = Date.parse("2030-01-16T10:00:00Z");
  const states = baseStates(late, { [ENTITIES.free_power_armed]: s("on") });
  const steps = buildSteps(sourcesFor(states, late), ctx("today", late), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  assert.equal(nextPlannedToday(steps)?.id, "free");
  const none = buildSteps(sourcesFor(baseStates(late), late), ctx("today", late), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  assert.equal(nextPlannedToday(none), null);
  assert.equal(localText(NOW), "2030-01-16 02:10:00");
});
