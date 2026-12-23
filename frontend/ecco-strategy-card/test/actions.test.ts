// Planned actions: the six slots, the armed schedules, the owner's overrides, the running flags, the 24 hour lanes and the step list.
import assert from "node:assert/strict";
import { test } from "node:test";
import { buildLanes, buildSteps, nextPlannedToday, readGentleStart, readSources, stepsFootnote } from "../src/model/actions.ts";
import type { DayCtx, GentleStartRead, GentleWhy, GentleWho, Sources } from "../src/model/actions.ts";
import { readIntel } from "../src/model/intel.ts";
import { readOverrides, readRunning, readSchedule, readWindows } from "../src/model/schedule.ts";
import { clipToDay, dayNumber, hhmm, localDateKey, localMinute, tomorrowKey } from "../src/model/time.ts";
import { COPY } from "../src/copy.ts";
import { ENTITIES, NOW, SLUG, TZ, autoInputs, baseStates, config, localText, overrideStates, s, slotStates } from "./support.ts";
import type { States } from "../../ecco-design/src/types.ts";

function ctx(which: "today" | "tomorrow", nowMs = NOW): DayCtx {
  const todayKey = localDateKey(nowMs, TZ);
  const dn = dayNumber(todayKey) as number;
  const nowMinute = localMinute(nowMs, TZ);
  return { which, key: which === "today" ? todayKey : tomorrowKey(nowMs, TZ), dn: which === "today" ? dn : dn + 1, nowMs, nowAbs: dn * 1440 + nowMinute, nowMinute, tz: TZ };
}

function sourcesFor(states: States, nowMs = NOW, cfg = config()): Sources {
  return readSources(states, cfg, readIntel(states, nowMs), nowMs, TZ);
}

// The four Gentle start inputs (this lane): the owner's automation switch, the unattended setting, the readiness verdict and the nightly start automation.
const GENTLE_IDS = {
  gentle_automation: "input_boolean.ecco_gentle_automation_enabled",
  gentle_unattended: "input_boolean.ecco_gentle_unattended_allowed",
  gentle_readiness: "sensor.ecco_readiness_gentle",
  gentle_readiness_held: "sensor.ecco_readiness_gentle_display",
  gentle_scheduler: "automation.ecco_gentle_nightly_start",
} as const;
const gcfg = () => config({ entities: { ...ENTITIES, ...GENTLE_IDS } });
/** The four inputs as states; null leaves the entity missing from Home Assistant altogether. The readiness may carry the blocker lists the real sensor publishes as attributes. */
function gentleInputs(automation: string | null, unattended: string | null, readiness: string | null, scheduler: string | null, readinessAttrs: Record<string, unknown> = {}): States {
  const out: States = {};
  if (automation !== null) out[GENTLE_IDS.gentle_automation] = s(automation);
  if (unattended !== null) out[GENTLE_IDS.gentle_unattended] = s(unattended);
  if (readiness !== null) out[GENTLE_IDS.gentle_readiness] = s(readiness, readinessAttrs);
  if (scheduler !== null) out[GENTLE_IDS.gentle_scheduler] = s(scheduler);
  return out;
}
const READY = gentleInputs("on", "on", "UNATTENDED_READY", "on");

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
    ...READY,
    [ENTITIES.free_power_armed]: s("on"),
    [ENTITIES.dump_armed]: s("on"),
    [ENTITIES.free_power_start]: s("2030-01-17 12:00:00"),
    [ENTITIES.dump_start]: s("2030-01-17 16:30:00"),
  });
  const m = buildLanes(sourcesFor(states, NOW, gcfg()), ctx("tomorrow"), null);
  assert.equal(m.nowPct, null);
  assert.deepEqual(lane(m, "gentle").segs.map((x) => x.kind), ["planned"]);
  assert.equal(lane(m, "gentle").note, "ECCO starts it, window 00:30 to 05:30");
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

test("Tomorrow, ECCO set to start Gentle: the window opens with the target and the planned grid energy (a Forecast), then closes", () => {
  const src = sourcesFor(baseStates(NOW, READY), NOW, gcfg());
  const steps = buildSteps(src, ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: 80, gridKwh: 3.8 });
  assert.deepEqual(steps.map((x) => [x.time, x.title]), [["00:30", COPY.plan.windowOpens], ["05:30", COPY.plan.windowCloses]]);
  assert.equal(steps[0]?.detail, "ECCO is set to start Gentle and charge to 80 %, if it is still ready then. ECCO chooses the current.");
  assert.equal(steps[0]?.tag, null);
  assert.deepEqual(steps[0]?.estimate, { text: "3.8 kWh from the grid", kind: "Forecast" });
  const noTarget = buildSteps(src, ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  assert.equal(noTarget[0]?.detail, "ECCO is set to start Gentle and charge to 80 %, if it is still ready then. ECCO chooses the current.", "the slot's own target is used when the plan states none");
  assert.equal(noTarget[0]?.estimate, null, "no grid energy stated: no estimate is printed");
  // two different targets in one window and no plan target: no number is invented
  const mixed = baseStates(NOW, { ...READY, ...slotStates([["00:30", 8000, 80, "Grid"], ["02:00", 8000, 90, "Grid"], ["05:30", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"]]) });
  const none = buildSteps(sourcesFor(mixed, NOW, gcfg()), ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: null, gridKwh: null });
  assert.equal(none[0]?.detail, "ECCO is set to start Gentle, to the target in your settings, if it is still ready then. ECCO chooses the current.");
  // a night with the owner there (attended ready) says so
  const att = sourcesFor(baseStates(NOW, gentleInputs("on", "off", "ATTENDED_READY", "on")), NOW, gcfg());
  const a = buildSteps(att, ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: 80, gridKwh: null });
  assert.equal(a[0]?.title, COPY.plan.windowOpens);
  assert.equal(a[0]?.detail, "ECCO is set to start Gentle and charge to 80 %, while your commissioning session is on. ECCO chooses the current.");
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

// ---- who starts tonight's Gentle charge (the automation switch, the unattended setting, the readiness verdict, the nightly start automation) --------------

const IDS4 = { automation: GENTLE_IDS.gentle_automation, unattended: GENTLE_IDS.gentle_unattended, readiness: GENTLE_IDS.gentle_readiness, scheduler: GENTLE_IDS.gentle_scheduler };
const IDS5 = { ...IDS4, autoInputs: ENTITIES.gentle_auto_inputs, readinessHeld: GENTLE_IDS.gentle_readiness_held };
const read4 = (a: string | null, u: string | null, r: string | null, sc: string | null, attrs: Record<string, unknown> = {}): GentleStartRead => readGentleStart(gentleInputs(a, u, r, sc, attrs), IDS4);

// What the real packages publish. The readiness verdict reads NOT_READY before every cheap-rate window, because the plan needs a Grid slot that contains now
// (no slot does: the Gentle working figures read BAD;WINDOW_UNDERIVABLE and the plan is the blocker PLAN_INVALID). The blocker lists are the attributes
// attended_blockers and unattended_blockers (the same token order as the package: the twelve shared tokens, then LEGACY_NOT_RETIRED, then the list's own).
const BEFORE_WINDOW = "BAD;WINDOW_UNDERIVABLE;no grid-charge slot of the live TOU table contains now and the manual pair is not set";
const SHARED_ORDER = ["AUTOMATION_DISABLED", "RECOVERY_LATCH", "DONGLE_UNAVAILABLE", "FIRMWARE_NOT_R1", "SUPERVISION_UNSTABLE", "URM_NOT_READY", "PROFILE_NOT_VALID", "LIVE_NOT_MATCH", "IMPORT_DATA_UNTRUSTED", "OVERRIDE_ACTIVE", "PLAN_INVALID", "NO_HEADROOM"];
interface Shape {
  /** The commissioning session is on. */
  session: boolean;
  /** The owner allows unattended running. */
  allowed: boolean;
  /** The alert path drill is current. */
  alertOk: boolean;
  /** The shared blockers that fail. */
  common: string[];
}
const sharedOf = (common: readonly string[]): string[] => SHARED_ORDER.filter((x) => common.includes(x));
const joinList = (l: readonly string[]): string => (l.length > 0 ? l.join(",") : "NONE");
function listsOf(sh: Shape): { attended: string; unattended: string; verdict: string } {
  const attended = [...sharedOf(sh.common), ...(sh.session ? [] : ["OWNER_NOT_PRESENT"])];
  const unattended = [...sharedOf(sh.common), ...(sh.allowed ? [] : ["UNATTENDED_NOT_ALLOWED"]), ...(sh.alertOk ? [] : ["ALERT_DRILL_STALE"])];
  const verdict = unattended.length === 0 ? "UNATTENDED_READY" : attended.length === 0 ? "ATTENDED_READY" : "NOT_READY";
  return { attended: joinList(attended), unattended: joinList(unattended), verdict };
}
/** The display twin of the readiness (sensor.ecco_readiness_gentle_display): its held attribute names the flicker tokens that have been failing for under 20 s. Left out: the twin is not on the dashboard. */
interface Twin {
  state: string;
  attrs: Record<string, unknown>;
}
const HELD_BOTH = "LIVE_NOT_MATCH,URM_NOT_READY";
const twinOf = (held: string): Twin => ({ state: "NOT_READY", attrs: { held, source: "sensor.ecco_readiness_gentle" } });
/** The two tokens that flip for about 5 s of every minute while the dongle re-reads the inverter settings (the live comparison fails): both land in both blocker lists. */
const FLICK = ["URM_NOT_READY", "LIVE_NOT_MATCH"];
const withFlick = (sh: Shape): Shape => ({ ...sh, common: [...sh.common, ...FLICK] });
/** The Gentle sensors of one real-package situation: the three switches, the readiness verdict with both lists, and the Gentle working figures. */
function houseStates(sh: Shape, o: { automation?: string | null; scheduler?: string | null; auto?: string | null; lists?: { attended?: string | null; unattended?: string | null }; verdict?: string; twin?: Twin } = {}): States {
  const l = listsOf(sh);
  const attrs: Record<string, unknown> = {};
  const aList = o.lists && "attended" in o.lists ? o.lists.attended : l.attended;
  const uList = o.lists && "unattended" in o.lists ? o.lists.unattended : l.unattended;
  if (aList !== null && aList !== undefined) attrs.attended_blockers = aList;
  if (uList !== null && uList !== undefined) attrs.unattended_blockers = uList;
  const st = gentleInputs(o.automation === undefined ? "on" : o.automation, sh.allowed ? "on" : "off", o.verdict ?? l.verdict, o.scheduler === undefined ? "on" : o.scheduler, attrs);
  st[ENTITIES.gentle_auto_inputs] = s(o.auto === undefined ? BEFORE_WINDOW : (o.auto as string));
  if (o.auto === null) delete st[ENTITIES.gentle_auto_inputs];
  st["input_boolean.ecco_commissioning_session"] = s(sh.session ? "on" : "off");
  if (o.twin) st[GENTLE_IDS.gentle_readiness_held] = s(o.twin.state, o.twin.attrs);
  return st;
}
const readHouse = (sh: Shape, o: Parameters<typeof houseStates>[1] = {}): GentleStartRead => readGentleStart(houseStates(sh, o), IDS5);
/** The evening before an ordinary night: session off, unattended running allowed and its drill current, only the window is missing. */
const UNATTENDED_NIGHT: Shape = { session: false, allowed: true, alertOk: true, common: ["PLAN_INVALID"] };
/** The planned first Gentle night: session on, unattended running not allowed. */
const ATTENDED_NIGHT: Shape = { session: true, allowed: false, alertOk: false, common: ["PLAN_INVALID"] };
/** Session off and unattended running not allowed. */
const SESSION_MISSING: Shape = { session: false, allowed: false, alertOk: false, common: ["PLAN_INVALID"] };

test("who starts the charge: the named cases, in the words of the owner's three answers (the inverter alone, ECCO, you) and 'not known'", () => {
  const cases: [string, GentleStartRead, GentleStartRead][] = [
    ["ready, everything on", read4("on", "on", "UNATTENDED_READY", "on"), { who: "ecco", why: "ready" }],
    ["attended night: ready only with the owner's session on", read4("on", "off", "ATTENDED_READY", "on"), { who: "ecco", why: "attended" }],
    ["attended ready with unattended running allowed too", read4("on", "on", "ATTENDED_READY", "on"), { who: "ecco", why: "attended" }],
    ["the owner's switch is off", read4("off", "on", "UNATTENDED_READY", "on"), { who: "inverter", why: "automation_off" }],
    ["the owner's switch is off and the rest is unreadable", read4("off", null, null, null), { who: "inverter", why: "automation_off" }],
    // BLOCKER SC-1: before every window the real readiness is NOT_READY with the plan the only blocker, and ECCO still starts the night when the window opens
    ["the evening before an unattended night: only the window is missing", readHouse(UNATTENDED_NIGHT), { who: "ecco", why: "pending" }],
    ["the evening before the attended night: the session is on, only the window is missing", readHouse(ATTENDED_NIGHT), { who: "ecco", why: "attended_pending" }],
    ["the evening with the session off and unattended running not allowed: the session is what is missing", readHouse(SESSION_MISSING), { who: "you", why: "session_off" }],
    ["the evening with the unattended drill stale and the session off", readHouse({ ...UNATTENDED_NIGHT, alertOk: false }), { who: "you", why: "session_off" }],
    ["the evening with the session on and a Skip tonight or Hold battery running", readHouse({ ...ATTENDED_NIGHT, common: ["OVERRIDE_ACTIVE", "PLAN_INVALID"] }), { who: "inverter", why: "not_ready" }],
    ["the evening with the recovery latch on", readHouse({ ...UNATTENDED_NIGHT, common: ["RECOVERY_LATCH", "PLAN_INVALID"] }), { who: "inverter", why: "not_ready" }],
    ["the evening with the dongle offline", readHouse({ ...ATTENDED_NIGHT, common: ["DONGLE_UNAVAILABLE", "SUPERVISION_UNSTABLE", "PLAN_INVALID"] }), { who: "inverter", why: "not_ready" }],
    ["the evening with the session off and a real fault: not ready, not 'needs your session'", readHouse({ ...SESSION_MISSING, common: ["RECOVERY_LATCH", "PLAN_INVALID"] }), { who: "inverter", why: "not_ready" }],
    ["the plan is blocked but the working figures name another cause than the missing window", readHouse(UNATTENDED_NIGHT, { auto: "BAD;TARGET_INVALID;the target SOC is not a number from 1 to 100" }), { who: "inverter", why: "not_ready" }],
    ["the plan is blocked while the working figures are fine", readHouse(UNATTENDED_NIGHT, { auto: autoInputs() }), { who: "inverter", why: "not_ready" }],
    ["the plan is blocked and the working figures cannot be read: the window cannot be told apart from a fault", readHouse(UNATTENDED_NIGHT, { auto: "unavailable" }), { who: "inverter", why: "not_ready" }],
    ["the working figures are not on the dashboard", readHouse(UNATTENDED_NIGHT, { auto: null }), { who: "inverter", why: "not_ready" }],
    // SC-8: a real fault is "checked again at the opening" only while the nightly start automation is there and on; without it nothing checks, so no check is promised
    ["a real fault and the nightly start automation off", readHouse({ ...UNATTENDED_NIGHT, common: ["RECOVERY_LATCH", "PLAN_INVALID"] }, { scheduler: "off" }), { who: "inverter", why: "not_ready_no_check" }],
    ["a real fault and the nightly start automation cannot be read", readHouse({ ...UNATTENDED_NIGHT, common: ["RECOVERY_LATCH", "PLAN_INVALID"] }, { scheduler: "unavailable" }), { who: "inverter", why: "not_ready_no_check" }],
    ["a real fault and the nightly start automation is missing", readHouse({ ...UNATTENDED_NIGHT, common: ["RECOVERY_LATCH", "PLAN_INVALID"] }, { scheduler: null }), { who: "inverter", why: "not_ready_no_check" }],
    ["a real fault and the nightly start automation is not configured", readGentleStart(houseStates({ ...UNATTENDED_NIGHT, common: ["RECOVERY_LATCH", "PLAN_INVALID"] }), { automation: IDS5.automation, unattended: IDS5.unattended, readiness: IDS5.readiness, autoInputs: IDS5.autoInputs }), { who: "inverter", why: "not_ready_no_check" }],
    ["the evening but the nightly start automation is off", readHouse(UNATTENDED_NIGHT, { scheduler: "off" }), { who: "you", why: "scheduler_off" }],
    // SC-7: the re-read flicker (LIVE_NOT_MATCH and URM_NOT_READY in both lists for about 5 s of every minute) is ignored while the display twin holds it (under 20 s)
    ["the evening, flicker held: the answer is the unchanged one (unattended night)", readHouse(withFlick(UNATTENDED_NIGHT), { twin: twinOf(HELD_BOTH) }), { who: "ecco", why: "pending" }],
    ["the evening, flicker held: attended night", readHouse(withFlick(ATTENDED_NIGHT), { twin: twinOf(HELD_BOTH) }), { who: "ecco", why: "attended_pending" }],
    ["the evening, flicker held: session missing", readHouse(withFlick(SESSION_MISSING), { twin: twinOf(HELD_BOTH) }), { who: "you", why: "session_off" }],
    ["the evening, flicker held, nightly start off", readHouse(withFlick(UNATTENDED_NIGHT), { twin: twinOf(HELD_BOTH), scheduler: "off" }), { who: "you", why: "scheduler_off" }],
    ["the evening, flicker not held (failing longer): a real fault", readHouse(withFlick(UNATTENDED_NIGHT), { twin: twinOf("") }), { who: "inverter", why: "not_ready" }],
    ["the evening, flicker and the twin is not on the dashboard: nothing is dropped", readHouse(withFlick(UNATTENDED_NIGHT)), { who: "inverter", why: "not_ready" }],
    ["the evening, flicker and the twin is unavailable: nothing is dropped", readHouse(withFlick(UNATTENDED_NIGHT), { twin: { state: "unavailable", attrs: { held: HELD_BOTH } } }), { who: "inverter", why: "not_ready" }],
    ["the evening, flicker and the twin has no held attribute: nothing is dropped", readHouse(withFlick(UNATTENDED_NIGHT), { twin: { state: "NOT_READY", attrs: {} } }), { who: "inverter", why: "not_ready" }],
    ["the evening, flicker and the held attribute is not text: nothing is dropped", readHouse(withFlick(UNATTENDED_NIGHT), { twin: { state: "NOT_READY", attrs: { held: 5 } } }), { who: "inverter", why: "not_ready" }],
    ["the evening, only one flicker token held while the other fails longer", readHouse(withFlick(UNATTENDED_NIGHT), { twin: twinOf("LIVE_NOT_MATCH") }), { who: "inverter", why: "not_ready" }],
    ["the evening, flicker held but a real fault stays", readHouse({ ...withFlick(UNATTENDED_NIGHT), common: ["RECOVERY_LATCH", "PLAN_INVALID", ...FLICK] }, { twin: twinOf(HELD_BOTH) }), { who: "inverter", why: "not_ready" }],
    ["a held list that names a real fault drops nothing but the two flicker tokens", readHouse({ ...UNATTENDED_NIGHT, common: ["RECOVERY_LATCH", "PLAN_INVALID", ...FLICK] }, { twin: twinOf("RECOVERY_LATCH," + HELD_BOTH) }), { who: "inverter", why: "not_ready" }],
    ["the window is open, flicker held: the ready answer, as without the flicker", readHouse({ ...UNATTENDED_NIGHT, common: [...FLICK] }, { auto: autoInputs(), twin: twinOf(HELD_BOTH) }), { who: "ecco", why: "ready" }],
    ["the window is open, flicker held, attended night", readHouse({ ...ATTENDED_NIGHT, common: [...FLICK] }, { auto: autoInputs(), twin: twinOf(HELD_BOTH) }), { who: "ecco", why: "attended" }],
    ["the window is open, flicker held, nightly start off", readHouse({ ...UNATTENDED_NIGHT, common: [...FLICK] }, { auto: autoInputs(), twin: twinOf(HELD_BOTH), scheduler: "off" }), { who: "you", why: "scheduler_off" }],
    ["the window is open, flicker not held: not ready now", readHouse({ ...UNATTENDED_NIGHT, common: [...FLICK] }, { auto: autoInputs(), twin: twinOf("") }), { who: "inverter", why: "not_ready" }],
    ["the window is open, flicker held, session missing and unattended not allowed: needs the session", readHouse({ ...SESSION_MISSING, common: [...FLICK] }, { auto: autoInputs(), twin: twinOf(HELD_BOTH) }), { who: "you", why: "session_off" }],
    ["the evening but the nightly start automation cannot be read", readHouse(UNATTENDED_NIGHT, { scheduler: "unavailable" }), { who: "unknown", why: "unreadable" }],
    ["the evening but the nightly start automation is missing", readHouse(UNATTENDED_NIGHT, { scheduler: null }), { who: "unknown", why: "unreadable" }],
    ["the evening with the session missing and the nightly start automation off", readHouse(SESSION_MISSING, { scheduler: "off" }), { who: "you", why: "scheduler_off" }],
    ["the evening with the owner's switch off", readHouse(UNATTENDED_NIGHT, { automation: "off" }), { who: "inverter", why: "automation_off" }],
    ["the readiness has no blocker lists at all", readHouse(UNATTENDED_NIGHT, { lists: { attended: null, unattended: null } }), { who: "unknown", why: "unreadable" }],
    ["the readiness has only one blocker list", readHouse(UNATTENDED_NIGHT, { lists: { attended: null } }), { who: "unknown", why: "unreadable" }],
    ["the readiness says its own lists cannot be read", readHouse(UNATTENDED_NIGHT, { lists: { attended: "READINESS_UNREADABLE", unattended: "READINESS_UNREADABLE" } }), { who: "unknown", why: "unreadable" }],
    ["the blocker lists are not tokens", readHouse(UNATTENDED_NIGHT, { lists: { attended: "plan is not valid yet", unattended: "plan is not valid yet" } }), { who: "unknown", why: "unreadable" }],
    ["the blocker lists are empty text", readHouse(UNATTENDED_NIGHT, { lists: { attended: "", unattended: "" } }), { who: "unknown", why: "unreadable" }],
    ["a window held open by the manual pair: ready before the window", readHouse({ ...UNATTENDED_NIGHT, common: [] }, { auto: autoInputs() }), { who: "ecco", why: "ready" }],
    ["not ready with no list at all (the old table shape)", read4("on", "on", "NOT_READY", "on"), { who: "unknown", why: "unreadable" }],
    ["ready but the nightly start automation is off", read4("on", "on", "UNATTENDED_READY", "off"), { who: "you", why: "scheduler_off" }],
    ["attended ready but the nightly start automation is off", read4("on", "off", "ATTENDED_READY", "off"), { who: "you", why: "scheduler_off" }],
    ["the switch cannot be read", read4("unavailable", "on", "UNATTENDED_READY", "on"), { who: "unknown", why: "unreadable" }],
    ["the verdict cannot be read", read4("on", "on", "unknown", "on"), { who: "unknown", why: "unreadable" }],
    ["a verdict this card does not know", read4("on", "on", "SOMETHING_NEW", "on"), { who: "unknown", why: "unreadable" }],
    ["the nightly start automation is missing (not installed)", read4("on", "on", "UNATTENDED_READY", null), { who: "unknown", why: "unreadable" }],
    ["unattended ready while the unattended setting is off: the two disagree", read4("on", "off", "UNATTENDED_READY", "on"), { who: "unknown", why: "conflict" }],
    ["unattended ready while the unattended setting cannot be read", read4("on", "unavailable", "UNATTENDED_READY", "on"), { who: "unknown", why: "unreadable" }],
  ];
  for (const [name, got, want] of cases) assert.deepEqual(got, want, name);
  // a key that is not set up on the dashboard: said, never a plan (the installed dashboard before the keys are added)
  const none = readGentleStart(baseStates(NOW), {});
  assert.deepEqual(none, { who: "unknown", why: "not_set_up" });
  assert.deepEqual(readGentleStart(gentleInputs("on", "on", "UNATTENDED_READY", "on"), { automation: IDS4.automation }), { who: "unknown", why: "not_set_up" }, "no readiness key");
  assert.deepEqual(readGentleStart(gentleInputs("on", "on", "UNATTENDED_READY", "on"), { automation: IDS4.automation, readiness: IDS4.readiness, unattended: IDS4.unattended }), { who: "unknown", why: "not_set_up" }, "no nightly start key: ECCO is never promised without it");
  assert.deepEqual(readGentleStart(gentleInputs("on", "on", "UNATTENDED_READY", "on"), { automation: IDS4.automation, readiness: IDS4.readiness, scheduler: IDS4.scheduler }), { who: "unknown", why: "not_set_up" }, "no unattended key");
  assert.deepEqual(readGentleStart(gentleInputs("off", "on", "UNATTENDED_READY", "on"), { automation: IDS4.automation }), { who: "inverter", why: "automation_off" }, "a switch that is off needs nothing else");
  // the card with no Gentle key in its configuration reads as not known
  assert.deepEqual(sourcesFor(baseStates(NOW, READY)).gentleStart, { who: "unknown", why: "not_set_up" });
  assert.deepEqual(sourcesFor(baseStates(NOW, READY), NOW, gcfg()).gentleStart, { who: "ecco", why: "ready" });
});

test("who starts the charge: every switch, allowed and readiness combination, unreadable included (1200 cases) obeys the same rules", () => {
  const AUTOMATION = ["on", "off", "unavailable", "unknown", "garbage", null];
  const UNATTENDED = ["on", "off", "unavailable", "unknown", null];
  const READINESS = ["UNATTENDED_READY", "ATTENDED_READY", "NOT_READY", "unavailable", "unknown", "garbage", "", null];
  const SCHEDULER = ["on", "off", "unavailable", "unknown", null];
  let n = 0;
  for (const a of AUTOMATION) for (const u of UNATTENDED) for (const r of READINESS) for (const sc of SCHEDULER) {
    n += 1;
    // a verdict that is not ready carries a real fault in both lists (the window is not the only blocker): the answer must not depend on the other switches
    const got = read4(a, u, r, sc, r === "NOT_READY" ? { attended_blockers: "RECOVERY_LATCH,OWNER_NOT_PRESENT", unattended_blockers: "RECOVERY_LATCH,UNATTENDED_NOT_ALLOWED" } : {});
    const name = JSON.stringify({ a, u, r, sc, got });
    const promised = a === "on" && sc === "on" && ((r === "UNATTENDED_READY" && u === "on") || r === "ATTENDED_READY");
    // ECCO is promised only when every input is readable, agrees and says ready (and the promise is never made on anything else)
    assert.equal(got.who === "ecco", promised, name);
    if (a === "off") assert.deepEqual(got, { who: "inverter", why: "automation_off" }, name);
    if (a !== "on" && a !== "off") assert.deepEqual(got, { who: "unknown", why: "unreadable" }, name);
    if (a === "on" && !["UNATTENDED_READY", "ATTENDED_READY", "NOT_READY"].includes(r ?? "")) assert.deepEqual(got, { who: "unknown", why: "unreadable" }, name);
    // a real fault: the check at the opening is promised only while the nightly start automation is on (SC-8)
    if (a === "on" && r === "NOT_READY") assert.deepEqual(got, { who: "inverter", why: sc === "on" ? "not_ready" : "not_ready_no_check" }, name);
    if (a === "on" && (r === "UNATTENDED_READY" || r === "ATTENDED_READY") && sc === "off") assert.deepEqual(got, { who: "you", why: "scheduler_off" }, name);
    // "you" is never said while a switch cannot be read; "unknown" is never an inverter or an ECCO statement
    if (got.who === "you") assert.ok(a === "on", name);
    if (a === "on" && (r === "UNATTENDED_READY" || r === "ATTENDED_READY") && (sc === "unavailable" || sc === "unknown" || sc === null)) assert.equal(got.who, "unknown", name);
    if (a === "on" && r === "UNATTENDED_READY" && sc === "on" && u !== "on") assert.equal(got.who, "unknown", name);
  }
  assert.equal(n, 6 * 5 * 8 * 5);
});

test("who starts the charge, on every shape the real packages publish (session, unattended, drill, faults, working figures, nightly start): the same rules in the owner's three answers", () => {
  const COMMONS: string[][] = [[], ["PLAN_INVALID"], ["OVERRIDE_ACTIVE", "PLAN_INVALID"], ["RECOVERY_LATCH"], ["RECOVERY_LATCH", "PLAN_INVALID"], ["SUPERVISION_UNSTABLE", "PLAN_INVALID"], ["NO_HEADROOM"]];
  const AUTOS: [string, string | null][] = [["before the window", BEFORE_WINDOW], ["working figures fine", autoInputs()], ["another cause", "BAD;TARGET_INVALID;x"], ["no state", null], ["unavailable", "unavailable"]];
  let n = 0;
  const promised = new Set<string>();
  // the flicker tokens in both lists: absent, held by the display twin (then the answer is the one without them), not held, or no twin at all (then they count as real faults)
  const FLICKERS = ["none", "held", "not_held", "no_twin"] as const;
  for (const common of COMMONS) for (const session of [true, false]) for (const allowed of [true, false]) for (const alertOk of [true, false]) for (const [aname, auto] of AUTOS) for (const sc of ["on", "off", "unavailable", null]) for (const flick of FLICKERS) {
    n += 1;
    const sh: Shape = { session, allowed, alertOk, common: flick === "none" ? common : [...common, ...FLICK] };
    // the shape the answer must be the one of: without the flicker tokens when they are held, otherwise the shape as listed
    const eff: Shape = flick === "held" ? { session, allowed, alertOk, common } : sh;
    const l = listsOf(eff);
    const twin = flick === "held" ? twinOf(HELD_BOTH) : flick === "not_held" ? twinOf("") : undefined;
    const got = readHouse(sh, { auto, scheduler: sc, twin });
    const name = JSON.stringify({ sh, aname, sc, flick, verdict: l.verdict, got });
    const early = auto === BEFORE_WINDOW;
    const realCommon = eff.common.filter((x) => !(early && x === "PLAN_INVALID"));
    // the scheduler gate first (unknown when it cannot be read, needs you when it is off), then the answer of the verdict
    let want: GentleStartRead;
    const gate: GentleStartRead | null = sc === "off" ? { who: "you", why: "scheduler_off" } : sc === "on" ? null : { who: "unknown", why: "unreadable" };
    if (l.verdict === "UNATTENDED_READY") want = gate ?? { who: "ecco", why: "ready" };
    else if (l.verdict === "ATTENDED_READY") want = gate ?? { who: "ecco", why: "attended" };
    else if (realCommon.length > 0) want = { who: "inverter", why: sc === "on" ? "not_ready" : "not_ready_no_check" };
    else if (allowed && alertOk) want = gate ?? { who: "ecco", why: "pending" };
    else if (session) want = gate ?? { who: "ecco", why: "attended_pending" };
    else want = gate ?? { who: "you", why: "session_off" };
    assert.deepEqual(got, want, name);
    // the promise is never made while a real fault is listed, and never while a switch cannot be read
    if (got.who === "ecco") {
      promised.add(got.why);
      assert.equal(sc, "on", name);
      assert.deepEqual(realCommon, [], name);
    }
  }
  assert.equal(n, COMMONS.length * 2 * 2 * 2 * AUTOS.length * 4 * FLICKERS.length);
  assert.deepEqual([...promised].sort(), ["attended", "attended_pending", "pending", "ready"], "ECCO is named in exactly these four ways");
});

const wordsOf = (who: GentleWho, why: GentleWhy): GentleStartRead => ({ who, why });
const withStart = (src: Sources, g: GentleStartRead): Sources => ({ ...src, gentleStart: g });

test("the Gentle lane is a plan only as far as ECCO is set to start Gentle: hatched, dotted, empty or not known", () => {
  const src = sourcesFor(baseStates(NOW, READY), NOW, gcfg());
  const tomorrow = (g: GentleStartRead) => lane(buildLanes(withStart(src, g), ctx("tomorrow"), null), "gentle");
  const eccoLane = tomorrow(wordsOf("ecco", "ready"));
  assert.deepEqual([eccoLane.segs.map((x) => x.kind), eccoLane.note, eccoLane.state], [["planned"], "ECCO starts it, window 00:30 to 05:30", "ok"]);
  const attended = tomorrow(wordsOf("ecco", "attended"));
  assert.equal(attended.note, "ECCO starts it with you there, window 00:30 to 05:30");
  for (const [why, note] of [["session_off", "needs your commissioning session on, window 00:30 to 05:30"], ["scheduler_off", "needs you to start it, window 00:30 to 05:30"]] as const) {
    const l = tomorrow(wordsOf("you", why));
    assert.deepEqual([l.segs.map((x) => x.kind), l.note, l.state], [["suggested"], note, "ok"], why);
  }
  // before a window ECCO only checks at the opening: drawn as a plan (hatched) but worded as a check
  for (const [why, note] of [["pending", "ECCO checks when it opens, window 00:30 to 05:30"], ["attended_pending", "ECCO checks when it opens, with you there, window 00:30 to 05:30"]] as const) {
    const l = tomorrow(wordsOf("ecco", why));
    assert.deepEqual([l.segs.map((x) => x.kind), l.note, l.state], [["planned"], note, "ok"], why);
  }
  for (const [why, note] of [["automation_off", "Not planned: Gentle automation is off"], ["not_ready", "Not planned: Gentle is not ready now"], ["not_ready_no_check", "Not planned: Gentle is not ready now"]] as const) {
    const l = tomorrow(wordsOf("inverter", why));
    assert.deepEqual([l.segs.length, l.note, l.state], [0, note, "empty"], why);
  }
  for (const [why, note] of [["unreadable", "Not known: Gentle's settings cannot be read"], ["not_set_up", "Not known: not set up on this dashboard"], ["conflict", "Not known: Gentle's settings disagree"]] as const) {
    const l = tomorrow(wordsOf("unknown", why));
    assert.deepEqual([l.segs.length, l.note, l.state], [0, note, "unreadable"], why);
  }
  // a lane that is not known makes the whole list possibly incomplete
  assert.equal(buildLanes(withStart(src, wordsOf("unknown", "unreadable")), ctx("tomorrow"), null).allReadable, false);
  assert.equal(buildLanes(withStart(src, wordsOf("inverter", "automation_off")), ctx("tomorrow"), null).allReadable, true, "a switch that is off is a readable answer");
  // the cheap-rate lane (the inverter's own schedule) is drawn the same whoever starts Gentle
  const cheap = (g: GentleStartRead) => lane(buildLanes(withStart(src, g), ctx("tomorrow"), null), "cheap");
  assert.deepEqual(cheap(wordsOf("inverter", "automation_off")), cheap(wordsOf("ecco", "ready")));
  // no window at all stays "Nothing planned" whatever the settings say
  const noWindow = sourcesFor(baseStates(NOW, { ...READY, ...slotStates([["00:30", 8000, 5, "None"], ["05:30", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["22:00", 8000, 5, "None"]]) }), NOW, gcfg());
  assert.equal(lane(buildLanes(noWindow, ctx("tomorrow"), null), "gentle").note, COPY.plan.nothingPlanned);
});

test("Gentle running now is a fact and stays solid whatever the settings say; a window already over stays a dim bar with its neutral note", () => {
  const running = sourcesFor(baseStates(NOW, { ...gentleInputs("off", "off", "NOT_READY", "off"), [ENTITIES.gentle_active]: s("on") }), NOW, gcfg());
  assert.deepEqual(running.gentleStart, { who: "inverter", why: "automation_off" });
  const g = lane(buildLanes(running, ctx("today"), null), "gentle");
  assert.deepEqual(g.segs.map((x) => x.kind), ["real", "planned"]);
  assert.equal(g.note, "running now, window 00:30 to 05:30");
  const steps = buildSteps(running, ctx("today"), { gentleSentence: "Charging at 60 A towards 80 %.", gentleTargetPct: 80, gridKwh: null });
  assert.deepEqual(steps.map((x) => [x.time, x.title]), [["00:30", COPY.plan.windowOpened], ["Now", COPY.plan.gentleRunning], ["05:30", COPY.plan.windowCloses]], "a Gentle charge that runs closes as a Gentle charge");
  const late = Date.parse("2030-01-16T10:00:00Z");
  for (const g2 of [wordsOf("inverter", "automation_off"), wordsOf("unknown", "unreadable"), wordsOf("ecco", "ready")]) {
    const l = lane(buildLanes(withStart(sourcesFor(baseStates(late, READY), late, gcfg()), g2), ctx("today", late), null), "gentle");
    assert.deepEqual([l.segs.map((x) => x.kind), l.note, l.state], [["past"], "window 00:30 to 05:30", "ok"], g2.why);
  }
});

test("the window step by who: Gentle only when ECCO is set to start it; otherwise the inverter's own cheap-rate window, with who starts what", () => {
  const src = sourcesFor(baseStates(NOW, READY), NOW, gcfg());
  const steps = (g: GentleStartRead) => buildSteps(withStart(src, g), ctx("tomorrow"), { gentleSentence: null, gentleTargetPct: 80, gridKwh: 3.8 });
  const table: [GentleStartRead, string, string, string | null, string, string][] = [
    [wordsOf("ecco", "ready"), "Gentle window opens", "ECCO is set to start Gentle and charge to 80 %, if it is still ready then. ECCO chooses the current.", null, "Window closes", COPY.plan.windowClosesDetail],
    [wordsOf("ecco", "attended"), "Gentle window opens", "ECCO is set to start Gentle and charge to 80 %, while your commissioning session is on. ECCO chooses the current.", null, "Window closes", COPY.plan.windowClosesDetail],
    [wordsOf("ecco", "pending"), "Gentle window opens", "ECCO checks when the window opens, and starts Gentle to 80 % only if it is ready then. ECCO chooses the current.", null, "Window closes", COPY.plan.windowClosesDetail],
    [wordsOf("ecco", "attended_pending"), "Gentle window opens", "ECCO checks when the window opens, and starts Gentle to 80 % only if it is ready and your commissioning session is on. ECCO chooses the current.", null, "Window closes", COPY.plan.windowClosesDetail],
    [wordsOf("you", "session_off"), "Cheap-rate window opens", "ECCO starts Gentle only if your commissioning session is switched on when the window opens. Otherwise the inverter charges on its own schedule.", "Needs you", "Cheap-rate window closes", "The inverter's own charging schedule ends."],
    [wordsOf("you", "scheduler_off"), "Cheap-rate window opens", "ECCO's nightly Gentle start is switched off, so ECCO will not start it by itself. The inverter charges on its own schedule unless you start Gentle.", "Needs you", "Cheap-rate window closes", "The inverter's own charging schedule ends."],
    [wordsOf("inverter", "automation_off"), "Cheap-rate window opens", "Gentle automation is off, so ECCO will not start Gentle. The inverter charges by itself on its own schedule.", null, "Cheap-rate window closes", "The inverter's own charging schedule ends."],
    [wordsOf("inverter", "not_ready"), "Cheap-rate window opens", "Gentle is not ready now. ECCO checks again when the window opens, and starts it only if it is ready then. Otherwise the inverter charges by itself on its own schedule.", null, "Cheap-rate window closes", "The inverter's own charging schedule ends."],
    [wordsOf("inverter", "not_ready_no_check"), "Cheap-rate window opens", "Gentle is not ready now. The inverter charges by itself on its own schedule.", null, "Cheap-rate window closes", "The inverter's own charging schedule ends."],
    [wordsOf("unknown", "unreadable"), "Cheap-rate window opens", "Whether ECCO will start Gentle cannot be told right now. The inverter's own schedule charges in this window.", null, "Cheap-rate window closes", "The inverter's own charging schedule ends."],
    [wordsOf("unknown", "not_set_up"), "Cheap-rate window opens", "Whether ECCO will start Gentle is not set up on this dashboard. The inverter's own schedule charges in this window.", null, "Cheap-rate window closes", "The inverter's own charging schedule ends."],
    [wordsOf("unknown", "conflict"), "Cheap-rate window opens", "Gentle's settings disagree, so whether ECCO will start it cannot be told. The inverter's own schedule charges in this window.", null, "Cheap-rate window closes", "The inverter's own charging schedule ends."],
  ];
  for (const [g, title, detail, tag, closeTitle, closeDetail] of table) {
    const st = steps(g);
    assert.equal(st.length, 2, g.why);
    assert.deepEqual([st[0]?.time, st[0]?.title, st[0]?.detail, st[0]?.tag, st[0]?.state], ["00:30", title, detail, tag, "planned"], g.why);
    assert.deepEqual([st[1]?.time, st[1]?.title, st[1]?.detail], ["05:30", closeTitle, closeDetail], g.why);
    // the planned grid energy stays a labelled Forecast of the advice, whoever starts the charge
    assert.deepEqual(st[0]?.estimate, { text: "3.8 kWh from the grid", kind: "Forecast" }, g.why);
    for (const x of st) for (const text of [x.title, x.detail, x.tag ?? ""]) assert.ok(text.length <= 200 && /^[\x20-\x7e]*$/.test(text), `${g.why}: ${text}`);
  }
});

test("Today before the window opens: the next thing is the window whoever starts it, and its id never changes (the headline and the Home dock rely on it)", () => {
  const early = Date.parse("2030-01-16T00:10:00Z");
  const src = sourcesFor(baseStates(early, READY), early, gcfg());
  for (const g of [wordsOf("ecco", "ready"), wordsOf("ecco", "pending"), wordsOf("you", "session_off"), wordsOf("inverter", "not_ready"), wordsOf("unknown", "unreadable")]) {
    const st = buildSteps(withStart(src, g), ctx("today", early), { gentleSentence: null, gentleTargetPct: 80, gridKwh: null });
    const next = nextPlannedToday(st);
    assert.equal(next?.id, "win-open-30", g.why);
    assert.equal(next?.time, "00:30");
  }
});

test("a window that is open now with no Gentle charge running is not promised again; a window still to come keeps its who-note", () => {
  // NOW is 02:10, inside the 00:30 to 05:30 window, and nothing runs
  const src = sourcesFor(baseStates(NOW, READY), NOW, gcfg());
  assert.deepEqual(src.gentleStart, { who: "ecco", why: "ready" });
  const now = lane(buildLanes(src, ctx("today"), null), "gentle");
  assert.equal(now.note, "window 00:30 to 05:30", "ECCO was due to start it already: no promise is repeated");
  assert.deepEqual(now.segs.map((x) => x.kind), ["planned"]);
  const you = lane(buildLanes(withStart(src, wordsOf("you", "scheduler_off")), ctx("today"), null), "gentle");
  assert.equal(you.note, "window 00:30 to 05:30");
  // before the window opens the promise is made (and worded as "if it is still ready then" in the step)
  const early = Date.parse("2030-01-16T00:10:00Z");
  const before = lane(buildLanes(sourcesFor(baseStates(early, READY), early, gcfg()), ctx("today", early), null), "gentle");
  assert.equal(before.note, "ECCO starts it, window 00:30 to 05:30");
  // an inverter-only answer is a present fact and stays
  const off = lane(buildLanes(withStart(src, wordsOf("inverter", "automation_off")), ctx("today"), null), "gentle");
  assert.equal(off.note, "Not planned: Gentle automation is off");
});

test("before the window the card says ECCO checks at the opening; once the window is open and the readiness is ready the wording switches, and a fault is named as not ready", () => {
  const early = Date.parse("2030-01-16T00:10:00Z");
  const opened = Date.parse("2030-01-16T00:35:00Z");
  const noteAt = (st: States, at: number): [string, string, string] => {
    const src = sourcesFor(baseStates(at, st), at, gcfg());
    const l = lane(buildLanes(src, ctx("today", at), null), "gentle");
    return [`${src.gentleStart.who}/${src.gentleStart.why}`, l.note, l.segs.map((x) => x.kind).join(",")];
  };
  // 00:10: no slot contains now, the readiness reads NOT_READY with the plan the only blocker
  assert.deepEqual(noteAt(houseStates(UNATTENDED_NIGHT), early), ["ecco/pending", "ECCO checks when it opens, window 00:30 to 05:30", "planned"]);
  assert.deepEqual(noteAt(houseStates(ATTENDED_NIGHT), early), ["ecco/attended_pending", "ECCO checks when it opens, with you there, window 00:30 to 05:30", "planned"]);
  assert.deepEqual(noteAt(houseStates(SESSION_MISSING), early), ["you/session_off", "needs your commissioning session on, window 00:30 to 05:30", "suggested"]);
  assert.deepEqual(noteAt(houseStates({ ...UNATTENDED_NIGHT, common: ["RECOVERY_LATCH", "PLAN_INVALID"] }), early), ["inverter/not_ready", "Not planned: Gentle is not ready now", ""]);
  // 00:35: the window is open, the plan is derivable, the readiness is ready, Gentle has not started yet: the ready answer, and no promise repeated
  const open = houseStates({ ...UNATTENDED_NIGHT, common: [] }, { auto: autoInputs() });
  assert.deepEqual(noteAt(open, opened), ["ecco/ready", "window 00:30 to 05:30", "planned"]);
  // 00:35 with a fault that the opening did not clear: said as not ready
  const stuck = houseStates({ ...UNATTENDED_NIGHT, common: ["URM_NOT_READY"] }, { auto: autoInputs() });
  assert.deepEqual(noteAt(stuck, opened), ["inverter/not_ready", "Not planned: Gentle is not ready now", ""]);
  // SC-7: for about 5 s of every minute the live comparison fails and both tokens join both lists. Held by the display twin: the lane keeps its bar and its words
  // (evening and open window alike); not held (failing for 20 s or more) or no twin: not ready now.
  for (const [name, sh, at, auto, want] of [
    ["evening, unattended night", UNATTENDED_NIGHT, early, undefined, ["ecco/pending", "ECCO checks when it opens, window 00:30 to 05:30", "planned"]],
    ["evening, attended night", ATTENDED_NIGHT, early, undefined, ["ecco/attended_pending", "ECCO checks when it opens, with you there, window 00:30 to 05:30", "planned"]],
    ["open window, unattended night", { ...UNATTENDED_NIGHT, common: [] }, opened, autoInputs(), ["ecco/ready", "window 00:30 to 05:30", "planned"]],
  ] as [string, Shape, number, string | undefined, [string, string, string]][]) {
    const base = noteAt(houseStates(sh, { auto }), at);
    assert.deepEqual(base, want, name);
    assert.deepEqual(noteAt(houseStates(withFlick(sh), { auto, twin: twinOf(HELD_BOTH) }), at), base, `${name}: held flicker changes nothing`);
    for (const twin of [twinOf(""), undefined]) assert.deepEqual(noteAt(houseStates(withFlick(sh), { auto, twin }), at), ["inverter/not_ready", "Not planned: Gentle is not ready now", ""], `${name}: not held`);
  }
});
