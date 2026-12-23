// The strategy model: the seven states of the deck on both days, the lowest-of confidence, "Not rated" for Today, the reasoning, the honest fallbacks
// and the rule that advice is never described as something ECCO has done.
import assert from "node:assert/strict";
import { test } from "node:test";
import { COPY } from "../src/copy.ts";
import { DAY_STATES } from "../src/model/state.ts";
import type { DayModel, StrategyModel } from "../src/model/strategy.ts";
import { attention } from "../../ecco-design/src/attention.ts";
import { strategyOpens } from "../src/model/why.ts";
import { buildStrategy, safeStrategy } from "../src/model/strategy.ts";
import { ENTITIES, NOW, TZ, baseStates, config, model, richAdvice, retime, s, statesWith, withAttr } from "./support.ts";
import type { States } from "../../ecco-design/src/types.ts";

const STATUS = "sensor.ecco_intel_status";
const day = (m: StrategyModel, which: "today" | "tomorrow"): DayModel => (m[which] as DayModel);

// ---- the seven states of the deck, built from the golden contract fixtures ----------------------------------------------------------------

interface Scenario {
  name: string;
  states: States;
  state: "idle" | "planned" | "running" | "paused" | "stale" | "blocked" | "nodata";
  /** The headline of each day (a string or a pattern). */
  today: string | RegExp;
  tomorrow: string | RegExp;
}

const rich = (st: States): States => richAdvice(st, { grid_charge_kwh: 3.8 });
const noAdvice = withAttr(baseStates(NOW), STATUS, { status: "NO_ADVICE" }, "NO_ADVICE");

const SCENARIOS: Scenario[] = [
  { name: "idle (no advice needed)", states: noAdvice, state: "idle", today: "No change planned for today.", tomorrow: "No change planned for tomorrow." },
  { name: "planned", states: rich(baseStates(NOW)), state: "planned", today: "Today: nothing is running.", tomorrow: "Tomorrow: charge to 80 % in 00:30 to 05:30." },
  { name: "running (Today)", states: rich(baseStates(NOW, { [ENTITIES.gentle_active]: s("on") })), state: "running", today: "Today: Gentle charging is running.", tomorrow: "Tomorrow: charge to 80 % in 00:30 to 05:30." },
  { name: "paused", states: statesWith("paused", NOW), state: "paused", today: "Advice is paused (you paused ECCO Intelligence).", tomorrow: "Advice is paused (you paused ECCO Intelligence)." },
  { name: "stale", states: statesWith("stale", NOW), state: "stale", today: /^Advice is out of date \(last result \d\d:\d\d\)\.$/, tomorrow: /^Advice is out of date \(last result \d\d:\d\d\)\.$/ },
  { name: "blocked", states: statesWith("all_open_blocked", NOW), state: "blocked", today: /^Advice is blocked: .+\.$/, tomorrow: /^Advice is blocked: .+\.$/ },
  { name: "not enough data", states: statesWith("starting", NOW), state: "nodata", today: "Not enough data yet to advise.", tomorrow: "Not enough data yet to advise." },
];

test("the deck's seven states appear, each on both days, with the deck's headline", () => {
  const seen = new Set<string>();
  for (const sc of SCENARIOS) {
    const m = model(sc.states);
    assert.equal(m.ready, true, sc.name);
    const t = day(m, "today");
    const tm = day(m, "tomorrow");
    const expectToday = sc.name === "planned" ? "running" : sc.name === "idle (no advice needed)" ? "idle" : sc.state;
    assert.equal(t.state, expectToday, `${sc.name}: today state`);
    assert.equal(tm.state, sc.state === "running" ? "planned" : sc.state, `${sc.name}: tomorrow state (a day that is not today is never 'running')`);
    for (const [d, want] of [[t, sc.today], [tm, sc.tomorrow]] as const) {
      if (typeof want === "string") assert.equal(d.headline, want, `${sc.name}: ${d.which} headline`);
      else assert.match(d.headline, want, `${sc.name}: ${d.which} headline`);
      assert.ok(d.pills.some((p) => p.text === "Advice only"), `${sc.name}: ${d.which} carries the Advice only pill`);
      assert.ok(d.detail.length >= 1, `${sc.name}: ${d.which} has detail`);
    }
    seen.add(t.state);
    seen.add(tm.state);
  }
  for (const k of DAY_STATES) assert.ok(seen.has(k), `state ${k} was exercised`);
});

test("the deck's detail lines for the states that carry no figure", () => {
  const by = (name: string) => model((SCENARIOS.find((x) => x.name === name) as Scenario).states);
  assert.deepEqual(day(by("paused"), "tomorrow").detail, ["No new advice until you switch it back on."]);
  assert.deepEqual(day(by("blocked"), "tomorrow").detail, ["Nothing is applied either way."]);
  assert.deepEqual(day(by("idle (no advice needed)"), "tomorrow").detail, ["ECCO Intelligence has nothing to advise for this period."]);
  const stale = day(by("stale"), "tomorrow").detail;
  assert.equal(stale[0], "No advice figures are shown until a fresh result arrives.");
  const nodata = day(by("not enough data"), "tomorrow").detail;
  assert.ok(nodata.includes("ECCO Intelligence is starting."));
  const run = day(by("running (Today)"), "today");
  assert.deepEqual(run.detail, ["This is what ECCO is doing now. Intelligence advice does not control it."]);
});

test("a state that is not planned shows no advice figure: no confidence level, no morning level, no grid energy, no price", () => {
  for (const sc of SCENARIOS.filter((x) => ["paused", "stale", "blocked", "not enough data", "idle (no advice needed)"].includes(x.name))) {
    const tm = day(model(sc.states), "tomorrow");
    assert.equal(tm.confidence.n, 0, sc.name);
    assert.equal(tm.confidence.word, "Not rated", sc.name);
    assert.equal(tm.cost.between, null, sc.name);
    for (const k of ["morning", "grid"]) {
      const t = tm.tiles.find((x) => x.key === k);
      assert.equal(t?.figure.hasValue, false, `${sc.name}: ${k}`);
      assert.equal(t?.figure.n, "Not available", `${sc.name}: ${k}`);
    }
  }
});

// ---- confidence -----------------------------------------------------------------------------------------------------------------------

test("Tomorrow's confidence is the lowest of the charge target, solar and overnight use, in the spec's words; Today is Not rated whatever Intelligence says", () => {
  const m = model(rich(baseStates(NOW)));
  const tm = day(m, "tomorrow");
  assert.equal(tm.confidence.word, "Low", "charge target Medium, solar Low, overnight use High");
  assert.equal(tm.confidenceCaption, "Lowest of 3: charge target Medium, solar Low, overnight use High.");
  assert.equal(tm.confidence.n, 2);
  assert.equal(tm.why.open, true, "a Low confidence opens the reasoning by itself");
  const t = day(m, "today");
  assert.equal(t.confidence.word, "Not rated");
  assert.equal(t.confidence.n, 0);
  assert.equal(t.confidenceCaption, COPY.confidence.todayCaption);

  const medium = model(rich(withAttr(baseStates(NOW), "sensor.ecco_intel_pv_tomorrow", { confidence: "MEDIUM" })));
  const mm = day(medium, "tomorrow");
  assert.equal(mm.confidence.word, "Medium");
  assert.equal(mm.confidenceCaption, "Lowest of 3: charge target Medium, solar Medium, overnight use High.");
  assert.equal(mm.why.open, false, "Medium confidence and current advice: the box stays closed");
  assert.equal(day(medium, "today").confidence.word, "Not rated", "Not rated is never replaced by a level");

  const high = model(rich(withAttr(withAttr(withAttr(baseStates(NOW), "sensor.ecco_intel_pv_tomorrow", { confidence: "HIGH" }), "sensor.ecco_intel_charge_target", { confidence: "HIGH" }), "sensor.ecco_intel_overnight_demand", { confidence: "HIGH" })));
  assert.equal(day(high, "tomorrow").confidence.word, "High");
  assert.equal(day(high, "tomorrow").confidence.n, 5);
  assert.equal(day(high, "today").confidence.word, "Not rated");
});

test("an item without a confidence makes the whole 'Not rated', and the caption names the item", () => {
  const states = rich(withAttr(baseStates(NOW), "sensor.ecco_intel_overnight_demand", { confidence: null }));
  const tm = day(model(states), "tomorrow");
  assert.equal(tm.confidence.word, "Not rated");
  assert.equal(tm.confidence.level, null);
  assert.equal(tm.confidenceCaption, "Not rated because no confidence is stated for: overnight use.");
  assert.equal(tm.why.open, true, "not rated opens the reasoning");
});

// ---- the reasoning ---------------------------------------------------------------------------------------------------------------------

test("the 'Why this advice?' box: binding constraint, the need, solar, the reserve, and an unknown code is shown, not hidden", () => {
  const states = rich(withAttr(baseStates(NOW), "sensor.ecco_intel_charge_target", { reason_codes: ["TARGET", "SHORTFALL", "NEW_CODE_FROM_A_LATER_RELEASE"] }));
  const w = day(model(states), "tomorrow").why;
  assert.equal(w.summary, "Why this advice?");
  assert.equal(w.clauses[0], "The advised level is set by tomorrow's use.");
  assert.equal(w.clauses[1], "Planned use overnight is 6.4 kWh, with no solar counted on, so the battery needs about 6.4 kWh.");
  assert.ok(w.clauses.includes("Even a full charge may not cover the period, so some import is likely."));
  assert.ok(w.clauses.includes("ECCO Intelligence gave a reason this card does not know (NEW_CODE_FROM_A_LATER_RELEASE)."), "the honest fallback");
  assert.ok(!w.clauses.some((c) => c.includes("covers the planned use plus a margin")), "TARGET is not repeated when the binding and need clauses say it");
  assert.ok(w.clauses.length >= 2 && w.clauses.length <= 4);
  assert.equal(w.statement, "Nothing in this list is applied by ECCO.");
  assert.equal(w.neverProposes, COPY.why.neverProposes);
  assert.ok(w.codes.some((c) => c.code === "NEW_CODE_FROM_A_LATER_RELEASE" && c.known === false));
  assert.ok(w.codes.some((c) => c.code === "SHORTFALL" && c.known && c.tier === 1));
});

test("tier 2 data limits share one clause; more than four clauses leave a note instead of growing the list", () => {
  const states = rich(withAttr(baseStates(NOW), "sensor.ecco_intel_charge_target", { reason_codes: ["TARIFF_GAP", "HISTORY_GAP", "OUTLIERS_CLIPPED", "SHORTFALL", "CHARGE_WINDOW_LIMIT", "RETAIN_BATTERY"] }));
  const w = day(model(states), "tomorrow").why;
  assert.equal(w.clauses.length, 4);
  assert.equal(w.moreNote, COPY.why.more);
  assert.ok(!w.clauses.some((c) => /TARIFF_GAP|HISTORY_GAP/.test(c)), "a tier 2 code is a topic, never its code, on Production");
  // with nothing else to say, the three data limits are one clause that names their topics
  let lone = withAttr(baseStates(NOW), "sensor.ecco_intel_charge_target", { advice: { target_soc_pct: 80 }, reason_codes: ["TARIFF_GAP", "HISTORY_GAP", "OUTLIERS_CLIPPED"] });
  for (const k of ["overnight_demand", "pv_tomorrow", "predicted_morning_soc"]) lone = withAttr(lone, `sensor.ecco_intel_${k}`, { reason_codes: [] });
  lone = withAttr(lone, STATUS, { reason_codes: [] });
  const bg = day(model(lone), "tomorrow").why;
  assert.deepEqual(bg.clauses, ["Some background data is limited: the tariff rates, your usage history, unusual nights."]);
});

test("Today's reasoning comes from what is running: the Gentle sentence, an override, the tariff band and the battery outlook", () => {
  const states = rich(baseStates(NOW, { [ENTITIES.gentle_active]: s("on") }));
  const w = day(model(states), "today").why;
  assert.equal(w.summary, "Why this current?");
  assert.equal(w.clauses[0], "The Gentle plan: Charging at 60 A towards 80 %.");
  assert.ok(w.clauses.includes("The tariff now is cheap, 7.50p per kWh."));
  assert.ok(w.clauses.includes("8 h 20 min to your reserve at today's use (estimate)."));
  assert.equal(w.open, false);
  assert.equal(w.neverProposes, null);
  const idle = day(model(baseStates(NOW)), "today").why;
  assert.equal(idle.summary, "What this is based on");
  const bare = day(model(baseStates(NOW, { [ENTITIES.tariff_band]: s("unavailable"), [ENTITIES.import_rate]: s("unknown"), [ENTITIES.battery_time_to_reserve]: s("unknown") })), "today").why;
  assert.deepEqual(bare.clauses, [COPY.why.todayNone], "nothing readable: said, not invented");
});

test("a Gentle sentence with a technical word is swapped to Production words, and one that still breaks the rules is dropped", () => {
  const swapped = day(model(rich(baseStates(NOW, { [ENTITIES.gentle_active]: s("on"), [ENTITIES.gentle_status]: s("Lease is active; charging to 80%.") }))), "today").why;
  assert.equal(swapped.clauses[0], "The Gentle plan: A charge session is open; charging to 80 %.");
  const bad = day(model(rich(baseStates(NOW, { [ENTITIES.gentle_active]: s("on"), [ENTITIES.gentle_status]: s("The SOC is 57 percent via register 230") }))), "today").why;
  assert.equal(bad.clauses[0], COPY.why.todayRunning);
});

// ---- Tomorrow's headline and the Gentle target -----------------------------------------------------------------------------------------------

// The four Gentle start inputs: the owner's automation switch, the unattended setting, the readiness verdict and the nightly start automation.
const GENTLE_IDS = {
  gentle_automation: "input_boolean.ecco_gentle_automation_enabled",
  gentle_unattended: "input_boolean.ecco_gentle_unattended_allowed",
  gentle_readiness: "sensor.ecco_readiness_gentle",
  gentle_readiness_held: "sensor.ecco_readiness_gentle_display",
  gentle_scheduler: "automation.ecco_gentle_nightly_start",
} as const;
const gcfg = () => config({ entities: { ...ENTITIES, ...GENTLE_IDS } });
const gentleInputs = (automation: string, unattended: string, readiness: string, scheduler: string): States => ({
  [GENTLE_IDS.gentle_automation]: s(automation),
  [GENTLE_IDS.gentle_unattended]: s(unattended),
  [GENTLE_IDS.gentle_readiness]: s(readiness),
  [GENTLE_IDS.gentle_scheduler]: s(scheduler),
});
const READY = gentleInputs("on", "on", "UNATTENDED_READY", "on");
const gmodel = (states: States, nowMs = NOW) => model(states, gcfg(), nowMs);

// The evening before a window, as the real packages publish it: the readiness reads NOT_READY (the plan needs a Grid slot that contains now), both blocker
// lists are attributes of the readiness sensor, and the Gentle working figures read BAD;WINDOW_UNDERIVABLE.
const BEFORE_WINDOW = "BAD;WINDOW_UNDERIVABLE;no grid-charge slot of the live TOU table contains now and the manual pair is not set";
const evening = (attended: string | null, unattended: string | null, o: { unattendedSwitch?: string; scheduler?: string; auto?: string } = {}): States => {
  const attrs: Record<string, unknown> = {};
  if (attended !== null) attrs.attended_blockers = attended;
  if (unattended !== null) attrs.unattended_blockers = unattended;
  return { ...gentleInputs("on", o.unattendedSwitch ?? "on", "NOT_READY", o.scheduler ?? "on"), [GENTLE_IDS.gentle_readiness]: s("NOT_READY", attrs), [ENTITIES.gentle_auto_inputs]: s(o.auto ?? BEFORE_WINDOW) };
};
/** ECCO checks at the opening: an ordinary unattended night (session off, unattended running allowed). */
const EVE_UNATTENDED = evening("PLAN_INVALID,OWNER_NOT_PRESENT", "PLAN_INVALID");
/** ECCO checks at the opening, with the owner's commissioning session on (the planned first Gentle night). */
const EVE_ATTENDED = evening("PLAN_INVALID", "PLAN_INVALID,UNATTENDED_NOT_ALLOWED,ALERT_DRILL_STALE", { unattendedSwitch: "off" });
/** Only the owner's commissioning session is missing. */
const EVE_SESSION = evening("PLAN_INVALID,OWNER_NOT_PRESENT", "PLAN_INVALID,UNATTENDED_NOT_ALLOWED,ALERT_DRILL_STALE", { unattendedSwitch: "off" });
/** A real fault (an override, the recovery latch) as well as the missing window. */
const EVE_FAULT = evening("OVERRIDE_ACTIVE,PLAN_INVALID", "OVERRIDE_ACTIVE,PLAN_INVALID");
const EVE = Date.parse("2030-01-16T20:00:00Z");

test("planned: the headline, the target line, the expected energy and the pointer to the Gentle card", () => {
  const tm = day(gmodel(rich(baseStates(NOW, READY))), "tomorrow");
  assert.equal(tm.headline, "Tomorrow: charge to 80 % in 00:30 to 05:30.");
  assert.equal(tm.dock.headline, "Charge to 80 % in 00:30 to 05:30");
  assert.deepEqual(tm.detail, ["Intelligence suggests 80 %. Your Gentle target is 80 %, so they agree.", "This charge covers a cautious estimate of use until the next charge opens at 00:30, with no solar counted on.", "Expected: grid import 3.8 kWh, solar 9.8 kWh.", "The Gentle card shows what will actually run."]);
  assert.equal(tm.eyebrow, "Tomorrow, Thu 17 Jan");
  assert.equal(day(model(rich(baseStates(NOW))), "today").eyebrow, "Today, Wed 16 Jan");
});

// ---- Tonight and Tomorrow do not promise a Gentle charge the settings do not back ---------------------------------------------------------------

test("Tomorrow: the line under the advice says who starts the charge, unless ECCO is set to (then the steps say so)", () => {
  const detail = (over: States, cfg = gcfg()) => day(model(rich(baseStates(NOW, over)), cfg), "tomorrow").detail;
  const base = detail(READY);
  assert.equal(base.length, 4, "ECCO set to start Gentle: no extra line");
  const cases: [string, States, string][] = [
    ["automation off", gentleInputs("off", "on", "UNATTENDED_READY", "on"), COPY.plan.who.detail.automation_off],
    // the evening before a window: the real readiness reads NOT_READY with the plan the only blocker, and ECCO still checks at the opening
    ["the evening before an unattended night", EVE_UNATTENDED, COPY.plan.who.detail.pending],
    ["the evening before the attended night", EVE_ATTENDED, COPY.plan.who.detail.attended_pending],
    ["the evening with only the session missing", EVE_SESSION, COPY.plan.who.detail.session_off],
    ["the evening with a real fault", EVE_FAULT, COPY.plan.who.detail.not_ready],
    ["the readiness without its blocker lists", gentleInputs("on", "on", "NOT_READY", "on"), COPY.plan.who.detail.unreadable],
    ["the evening, nightly start off", evening("PLAN_INVALID,OWNER_NOT_PRESENT", "PLAN_INVALID", { scheduler: "off" }), COPY.plan.who.detail.scheduler_off],
    ["nightly start off", gentleInputs("on", "on", "UNATTENDED_READY", "off"), COPY.plan.who.detail.scheduler_off],
    ["a switch cannot be read", gentleInputs("unavailable", "on", "UNATTENDED_READY", "on"), COPY.plan.who.detail.unreadable],
    ["settings that disagree", gentleInputs("on", "off", "UNATTENDED_READY", "on"), COPY.plan.who.detail.conflict],
  ];
  for (const [name, over, line] of cases) {
    const d = detail(over);
    assert.equal(d.length, 5, name);
    assert.equal(d[3], line, name);
    assert.equal(d[4], COPY.state.planned.actual, name);
    assert.ok(!/will (start|charge) /.test(d.join(" ").replace("ECCO will not start", "").replace("so ECCO will not start", "")) || /will not/.test(line) || /Whether|cannot be told/.test(line), name);
  }
  // the installed dashboard before the keys are added: not known, never a promise
  const bare = detail({}, config());
  assert.equal(bare[3], COPY.plan.who.detail.not_set_up);
  // no readable window: the line about "this window" is not printed
  const st = rich(baseStates(NOW, gentleInputs("off", "on", "UNATTENDED_READY", "on")));
  delete st["sensor.ecco_clock_dongle_ecco_timezone2_time"];
  assert.ok(!day(gmodel(st), "tomorrow").detail.some((x) => x.startsWith("Gentle automation is off")));
});

test("Today: when the next thing is the window, the line says who starts the charge; a promise ('what ECCO has been told') only when ECCO is set to", () => {
  const early = Date.parse("2030-01-16T00:10:00Z");
  const today = (over: States) => day(gmodel(rich(baseStates(early, over)), early), "today");
  const ecco = today(READY);
  assert.equal(ecco.headline, "Today: Gentle window opens at 00:30.");
  assert.deepEqual(ecco.detail, [COPY.state.planned.todayDetail]);
  const off = today(gentleInputs("off", "on", "UNATTENDED_READY", "on"));
  assert.equal(off.headline, "Today: Cheap-rate window opens at 00:30.");
  assert.deepEqual(off.detail, [COPY.plan.who.detail.automation_off]);
  assert.equal(off.gentle.who, "inverter");
  const unk = today(gentleInputs("unknown", "on", "UNATTENDED_READY", "on"));
  assert.equal(unk.headline, "Today: Cheap-rate window opens at 00:30.");
  assert.deepEqual(unk.detail, [COPY.plan.who.detail.unreadable]);
  // an armed Free Power later outranks nothing here: the first thing that starts is still named
  const armed = today({ ...gentleInputs("off", "on", "UNATTENDED_READY", "on"), [ENTITIES.free_power_armed]: s("on"), [ENTITIES.free_power_start]: s("2030-01-16 12:00:00") });
  assert.equal(armed.headline, "Today: Cheap-rate window opens at 00:30.");
  const armedDetail = day(gmodel(rich(baseStates(Date.parse("2030-01-16T10:00:00Z"), { ...gentleInputs("off", "on", "UNATTENDED_READY", "on"), [ENTITIES.free_power_armed]: s("on") })), Date.parse("2030-01-16T10:00:00Z")), "today");
  assert.equal(armedDetail.headline, "Today: Free Power starts at 12:00.");
  assert.deepEqual(armedDetail.detail, [COPY.state.planned.todayDetail], "an armed run is what ECCO has been told: the Gentle settings do not change that line");
});

test("Today before the window opens, on the real evening shapes: the line says ECCO checks at the opening, who needs to do what, or that Gentle is not ready now", () => {
  const early = Date.parse("2030-01-16T00:10:00Z");
  const today = (over: States) => day(gmodel(rich(baseStates(early, over)), early), "today");
  const cases: [string, States, string, string][] = [
    ["unattended night", EVE_UNATTENDED, "Today: Gentle window opens at 00:30.", COPY.plan.who.detail.pending],
    ["attended night", EVE_ATTENDED, "Today: Gentle window opens at 00:30.", COPY.plan.who.detail.attended_pending],
    ["session missing", EVE_SESSION, "Today: Cheap-rate window opens at 00:30.", COPY.plan.who.detail.session_off],
    ["a real fault", EVE_FAULT, "Today: Cheap-rate window opens at 00:30.", COPY.plan.who.detail.not_ready],
    ["no blocker lists", gentleInputs("on", "on", "NOT_READY", "on"), "Today: Cheap-rate window opens at 00:30.", COPY.plan.who.detail.unreadable],
  ];
  for (const [name, over, head, line] of cases) {
    const d = today(over);
    assert.equal(d.headline, head, name);
    assert.deepEqual(d.detail, [line], name);
    assert.ok(!d.detail.join(" ").includes("what ECCO has been told"), `${name}: no promise`);
  }
  // the Tomorrow detail of the same evening shapes is the same line, and the lane and step agree with it
  for (const [name, over, , line] of cases) {
    const tm = day(gmodel(rich(baseStates(EVE, over)), EVE), "tomorrow");
    assert.ok(tm.detail.includes(line), name);
    assert.equal(tm.steps[0]?.detail === line || tm.steps[0]?.detail.startsWith("ECCO checks when the window opens"), true, name);
  }
});

// The re-read flicker: for about 5 s of every minute the live comparison fails, so URM_NOT_READY and LIVE_NOT_MATCH join both blocker lists. The display twin of the
// readiness names them in its held attribute while they have failed for under 20 s. Held, nothing on the card changes; not held (or no twin), Gentle is not ready now.
const flickerOf = (attended: string, unattended: string, twin: string | null, o: { unattendedSwitch?: string; scheduler?: string } = {}): States => ({
  ...evening(`URM_NOT_READY,LIVE_NOT_MATCH,${attended}`, `URM_NOT_READY,LIVE_NOT_MATCH,${unattended}`, o),
  ...(twin === null ? {} : { [GENTLE_IDS.gentle_readiness_held]: s("NOT_READY", { held: twin }) }),
});
const HELD_BOTH = "LIVE_NOT_MATCH,URM_NOT_READY";
const pick = (d: DayModel) => ({ headline: d.headline, detail: d.detail, gentle: d.gentle, dock: d.dock.headline, lanes: d.lanes.lanes.map((l) => [l.key, l.note, l.state, l.segs.map((x) => x.kind)]), steps: d.steps.map((x) => [x.time, x.title, x.detail, x.tag]), allReadable: d.lanes.allReadable });

test("the re-read flicker does not change Today or Tomorrow while the display twin holds it (SC-7); not held, Gentle is not ready now", () => {
  const early = Date.parse("2030-01-16T00:10:00Z");
  const shapes: [string, States, (twin: string | null) => States][] = [
    ["unattended night", EVE_UNATTENDED, (tw) => flickerOf("PLAN_INVALID,OWNER_NOT_PRESENT", "PLAN_INVALID", tw)],
    ["attended night", EVE_ATTENDED, (tw) => flickerOf("PLAN_INVALID", "PLAN_INVALID,UNATTENDED_NOT_ALLOWED,ALERT_DRILL_STALE", tw, { unattendedSwitch: "off" })],
    ["session missing", EVE_SESSION, (tw) => flickerOf("PLAN_INVALID,OWNER_NOT_PRESENT", "PLAN_INVALID,UNATTENDED_NOT_ALLOWED,ALERT_DRILL_STALE", tw, { unattendedSwitch: "off" })],
  ];
  for (const [name, base, flick] of shapes) {
    for (const [which, at] of [["today", early], ["tomorrow", EVE]] as const) {
      const want = pick(day(gmodel(rich(baseStates(at, base)), at), which));
      assert.deepEqual(pick(day(gmodel(rich(baseStates(at, flick(HELD_BOTH))), at), which)), want, `${name} ${which}: held flicker changes nothing`);
      for (const tw of ["", null]) {
        const got = day(gmodel(rich(baseStates(at, flick(tw))), at), which);
        assert.deepEqual(got.gentle, { who: "inverter", why: "not_ready" }, `${name} ${which} twin ${tw}`);
        assert.ok(got.detail.includes(COPY.plan.who.detail.not_ready) || got.steps.some((x) => x.detail === COPY.plan.who.detail.not_ready), `${name} ${which} twin ${tw}: not ready now`);
      }
    }
  }
});

test("a real fault with the nightly start automation off, unreadable or missing is said without any promise of a check at the opening (SC-8)", () => {
  const early = Date.parse("2030-01-16T00:10:00Z");
  for (const sc of ["off", "unavailable"]) {
    const over = { ...EVE_FAULT, [GENTLE_IDS.gentle_scheduler]: s(sc) };
    for (const [which, at] of [["today", early], ["tomorrow", EVE]] as const) {
      const d = day(gmodel(rich(baseStates(at, over)), at), which);
      assert.deepEqual(d.gentle, { who: "inverter", why: "not_ready_no_check" }, `${sc} ${which}`);
      const text = [d.headline, ...d.detail, ...d.steps.map((x) => x.detail)].join(" | ");
      assert.ok(text.includes(COPY.plan.who.detail.not_ready_no_check), `${sc} ${which}: ${text}`);
      assert.ok(!/checks? (again )?when/.test(text), `${sc} ${which}: no check is promised: ${text}`);
    }
  }
  const missing = { ...EVE_FAULT };
  delete missing[GENTLE_IDS.gentle_scheduler];
  assert.deepEqual(day(gmodel(rich(baseStates(EVE, missing)), EVE), "tomorrow").gentle, { who: "inverter", why: "not_ready_no_check" });
  // with the automation on the check at the opening is real and is said
  assert.deepEqual(day(gmodel(rich(baseStates(EVE, EVE_FAULT)), EVE), "tomorrow").gentle, { who: "inverter", why: "not_ready" });
});

test("Tomorrow never prints 'Gentle will use' unless ECCO is simply set to start Gentle: the target line then says it is used only if Gentle runs", () => {
  const advice85 = (st: States): States => withAttr(rich(st), "sensor.ecco_intel_charge_target", {}, "85.0");
  const bases: States[] = [
    { [ENTITIES.gentle_target]: s("80"), [ENTITIES.gentle_target_basis]: s("CONFIGURED") },
    { [ENTITIES.gentle_target]: s("85"), [ENTITIES.gentle_target_basis]: s("INTENT_ACCEPTED") },
    { [ENTITIES.gentle_target]: s("82"), [ENTITIES.gentle_target_basis]: s("INTENT_CLAMPED") },
    { [ENTITIES.gentle_target]: s("80"), [ENTITIES.gentle_target_basis]: s("INTENT_INVALID_FALLBACK") },
  ];
  const notSet: [string, States][] = [
    ["automation off", gentleInputs("off", "on", "UNATTENDED_READY", "on")],
    ["automation cannot be read", gentleInputs("unavailable", "on", "UNATTENDED_READY", "on")],
    ["ECCO only checks at the opening", EVE_UNATTENDED],
    ["ECCO only checks at the opening, session on", EVE_ATTENDED],
    ["a real fault", EVE_FAULT],
    ["the session is missing", EVE_SESSION],
    ["nightly start off", gentleInputs("on", "on", "UNATTENDED_READY", "off")],
    ["no blocker lists", gentleInputs("on", "on", "NOT_READY", "on")],
    ["settings disagree", gentleInputs("on", "off", "UNATTENDED_READY", "on")],
  ];
  for (const [name, who] of notSet) {
    for (const b of bases) {
      const tm = day(gmodel(advice85(baseStates(NOW, { ...who, ...b }))), "tomorrow");
      assert.ok(!tm.detail.some((x) => x.includes("Gentle will use")), `${name}: ${tm.detail.join(" | ")}`);
      assert.ok(tm.detail.some((x) => x.startsWith("Intelligence suggests 85 %. Your Gentle target is") && x.endsWith("used only if Gentle runs.")), `${name}: ${tm.detail.join(" | ")}`);
    }
  }
  // ECCO simply set to start Gentle (ready now): the old lines stay
  for (const who of [READY, gentleInputs("on", "off", "ATTENDED_READY", "on")]) {
    const tm = day(gmodel(advice85(baseStates(NOW, { ...who, ...bases[0] as States }))), "tomorrow");
    assert.equal(tm.detail[0], "Intelligence suggests 85 %. Gentle will use your 80 %.");
  }
});

test("Tomorrow's window step charges to the target Gentle will use (its effective target), and falls back to the slot's own only when that cannot be read", () => {
  const steps = (over: States) => day(gmodel(rich(baseStates(NOW, { ...READY, ...over }))), "tomorrow").steps;
  assert.equal(steps({ [ENTITIES.gentle_target]: s("85") })[0]?.detail, "ECCO is set to start Gentle and charge to 85 %, if it is still ready then. ECCO chooses the current.");
  assert.equal(steps({ [ENTITIES.gentle_target]: s("unavailable") })[0]?.detail, "ECCO is set to start Gentle and charge to 80 %, if it is still ready then. ECCO chooses the current.");
  assert.equal(steps({ [ENTITIES.gentle_target]: s("0") })[0]?.detail, "ECCO is set to start Gentle and charge to 80 %, if it is still ready then. ECCO chooses the current.", "a target outside 1 to 100 is not a target Gentle can start with");
});

test("the Geek model names the four Gentle inputs among its entities", () => {
  const ids = gmodel(rich(baseStates(NOW, READY))).geek.ids;
  for (const id of Object.values(GENTLE_IDS)) assert.ok(ids.includes(id), id);
});

// ---- tomorrow's solar: one figure for one day, on the headline sentence, the tile, the chip and the reasoning ------------------------------------

const PV = "sensor.ecco_intel_pv_tomorrow";
const richPv = (st: States): States => richAdvice(st, { grid_charge_kwh: 3.8, pv_credit_used_kwh: 1.2 });
const solarClause = (d: DayModel): string | undefined => d.why.clauses.find((c) => c.startsWith("Tomorrow's solar is forecast at about"));
const solarTile = (d: DayModel) => d.tiles.find((x) => x.key === "solar") as DayModel["tiles"][number];

test("Tomorrow's solar, corrected: the sentence, the tile, the chip and the reasoning all print ECCO's corrected figure; the weather services' figure is secondary text", () => {
  const tm = day(gmodel(richPv(baseStates(NOW, READY))), "tomorrow");
  assert.equal(tm.solar?.kind, "corrected");
  assert.equal(tm.solar?.kwh, 9.8);
  assert.ok(tm.detail.includes("Expected: grid import 3.8 kWh, solar 9.8 kWh."));
  assert.equal(solarTile(tm).figure.n, "9.8");
  assert.ok(solarTile(tm).sub.includes("Weather services say 4.4 kWh."));
  assert.equal(tm.dock.solarChip, "Solar forecast 9.8 kWh");
  assert.equal(solarClause(tm), "Tomorrow's solar is forecast at about 9.8 kWh, so it is partly counted on.");
  // Today carries no solar figure of its own for tomorrow
  assert.equal(day(gmodel(richPv(baseStates(NOW, READY))), "today").solar, null);
  assert.equal(day(gmodel(richPv(baseStates(NOW, READY))), "today").dock.solarChip, null);
});

test("Tomorrow's solar, not corrected (blocked, another day's figure, advice not current): the weather services' figure everywhere, marked, and the reasoning names no solar figure", () => {
  const blocked = withAttr(baseStates(NOW, READY), PV, { status: "BLOCKED" });
  const otherDay = withAttr(baseStates(NOW, READY), PV, { advice: { day: "2030-01-16" } });
  for (const [name, st] of [["blocked", blocked], ["another day", otherDay]] as const) {
    const tm = day(gmodel(richPv(st)), "tomorrow");
    assert.equal(tm.solar?.kind, "uncorrected", name);
    assert.ok(tm.detail.includes("Expected: grid import 3.8 kWh, solar 4.4 kWh (weather services, not corrected)."), name);
    assert.equal(solarTile(tm).figure.n, "4.4", name);
    assert.ok(solarTile(tm).sub.startsWith("Weather services' figure, not corrected by ECCO."), name);
    assert.equal(tm.dock.solarChip, "Solar forecast 4.4 kWh, not corrected", name);
    assert.equal(solarClause(tm), undefined, `${name}: no clause may print a solar figure that the tile does not`);
    assert.ok(!tm.why.clauses.some((c) => c.includes("9.8")), name);
  }
  // advice that is paused, out of date or blocked as a whole: no corrected figure anywhere, the weather services' figure is marked
  for (const st of [statesWith("paused", NOW, { [ENTITIES.solar_tomorrow]: s("4.4") }), statesWith("stale", NOW, { [ENTITIES.solar_tomorrow]: s("4.4") }), statesWith("all_open_blocked", NOW, { [ENTITIES.solar_tomorrow]: s("4.4") })]) {
    const tm = day(gmodel(st), "tomorrow");
    assert.equal(tm.solar?.kind, "uncorrected");
    assert.equal(tm.dock.solarChip, "Solar forecast 4.4 kWh, not corrected");
    assert.ok(!tm.detail.some((d) => d.startsWith("Expected")), "no advice figure on a day that is not planned");
    assert.ok(!/9\.8/.test(JSON.stringify([tm.tiles, tm.detail, tm.dock, tm.headline])));
  }
});

test("Tomorrow's solar, nothing readable: no figure and no chip", () => {
  const st = baseStates(NOW, { ...READY, [ENTITIES.solar_tomorrow]: s("unavailable") });
  delete st[PV];
  const tm = day(gmodel(richPv(st)), "tomorrow");
  assert.equal(tm.solar?.kind, "none");
  assert.equal(tm.dock.solarChip, null);
  assert.equal(solarTile(tm).figure.hasValue, false);
  const expected = tm.detail.find((d) => d.startsWith("Expected"));
  assert.equal(expected, "Expected: grid import 3.8 kWh.", "the expected line names no solar figure it does not have");
});

test("planned: the line says which target runs when the advice and the Gentle target differ, from the basis sensor only", () => {
  const advice85 = (st: States): States => withAttr(rich(st), "sensor.ecco_intel_charge_target", {}, "85.0");
  // ECCO is set to start Gentle in these cases (the "Gentle will use" lines are printed only then)
  const detail = (over: States): string => day(gmodel(advice85(baseStates(NOW, { ...READY, ...over }))), "tomorrow").detail[0] as string;
  assert.equal(detail({ [ENTITIES.gentle_target]: s("80"), [ENTITIES.gentle_target_basis]: s("CONFIGURED") }), "Intelligence suggests 85 %. Gentle will use your 80 %.");
  assert.equal(detail({ [ENTITIES.gentle_target]: s("85"), [ENTITIES.gentle_target_basis]: s("INTENT_ACCEPTED") }), "Intelligence suggests 85 %. Gentle will use the advice, 85 %.");
  assert.equal(detail({ [ENTITIES.gentle_target]: s("82"), [ENTITIES.gentle_target_basis]: s("INTENT_CLAMPED") }), "Intelligence suggests 85 %. Gentle will use 82 %, the advice kept inside your limits.");
  assert.equal(detail({ [ENTITIES.gentle_target]: s("80"), [ENTITIES.gentle_target_basis]: s("INTENT_INVALID_FALLBACK") }), "Intelligence suggests 85 %. The advice cannot be used now, so Gentle will use your 80 %.");
  // the window sensors are unavailable for part of every day: the basis cannot be read, so the line states both and points at the Gentle card
  // UI5 L6-E: with no Gentle target to read, the 80 is the inverter schedule's own and is never called "your Gentle target"
  assert.equal(detail({ [ENTITIES.gentle_target]: s("unavailable"), [ENTITIES.gentle_target_basis]: s("unavailable") }), "Intelligence suggests 85 %. The inverter schedule charges to 80 %, and Gentle is not setting a target now. The Gentle card shows which one will run.");
  // a Gentle target that can be read but with no basis keeps the old line
  assert.equal(detail({ [ENTITIES.gentle_target]: s("80"), [ENTITIES.gentle_target_basis]: s("unavailable") }), "Intelligence suggests 85 %. Your Gentle target is 80 %. The Gentle card shows which one will run.");
  const nothing = baseStates(NOW);
  delete nothing[ENTITIES.gentle_target];
  delete nothing[ENTITIES.gentle_target_basis];
  for (let i = 1; i <= 6; i += 1) delete nothing[`sensor.ecco_clock_dongle_ecco_timezone${i}_charge`];
  assert.equal(day(model(advice85(nothing)), "tomorrow").detail.find((d) => d.startsWith("Intelligence suggests")), "Intelligence suggests 85 %. The Gentle card shows which target will run.");
  const differs = day(model(advice85(baseStates(NOW, { [ENTITIES.gentle_target]: s("80"), [ENTITIES.gentle_target_basis]: s("CONFIGURED") }))), "tomorrow");
  assert.equal(differs.why.open, true, "advice that differs from what is applied opens the reasoning");
});

test("planned without a readable window: the headline drops the times and the detail says so (never a made-up window)", () => {
  const st = rich(baseStates(NOW));
  delete st["sensor.ecco_clock_dongle_ecco_timezone2_time"];
  const tm = day(model(st), "tomorrow");
  assert.equal(tm.headline, "Tomorrow: charge to 80 %.");
  assert.equal(tm.dock.headline, "Charge to 80 %");
  assert.ok(tm.detail.includes(COPY.state.planned.detailNoWindow));
  assert.equal(tm.lanes.lanes.find((l) => l.key === "cheap")?.note, COPY.plan.cannotRead);
});

// ---- Today ----------------------------------------------------------------------------------------------------------------------------------

test("Today: what is running comes from the three flags; unreadable is not 'nothing is running'", () => {
  const run = (over: States) => day(model(rich(baseStates(NOW, over))), "today");
  assert.equal(run({ [ENTITIES.free_power_active]: s("on") }).headline, "Today: Free Power is running.");
  assert.equal(run({ [ENTITIES.dump_active]: s("on") }).headline, "Today: Dump to Grid is running.");
  assert.equal(run({ [ENTITIES.dump_active]: s("on") }).accent, "dump");
  assert.equal(run({ [ENTITIES.free_power_active]: s("on") }).accent, "free");
  assert.equal(run({ [ENTITIES.gentle_active]: s("on"), [ENTITIES.dump_active]: s("on") }).headline, COPY.state.running.several);
  const unk = run({ [ENTITIES.free_power_active]: s("unknown") });
  assert.equal(unk.headline, COPY.state.running.unknown);
  assert.equal(unk.state, "running");
  assert.equal(unk.pills.some((p) => p.text === COPY.pill.running), false, "nothing is claimed to be running when it cannot be read");
  const live = run({ [ENTITIES.gentle_active]: s("on") });
  assert.deepEqual(live.pills.map((p) => [p.text, p.live]), [[COPY.pill.running, true], [COPY.pill.advice, false]]);
});

test("Today: something armed later today is the headline when nothing runs; an advice problem outranks it, a running session outranks both", () => {
  const late = Date.parse("2030-01-16T10:00:00Z");
  const armed = { [ENTITIES.free_power_armed]: s("on") };
  const planned = day(model(rich(baseStates(late, armed)), config(), late), "today");
  assert.equal(planned.state, "planned");
  assert.equal(planned.headline, "Today: Free Power starts at 12:00.");
  assert.equal(planned.detail[0], COPY.state.planned.todayDetail);
  const paused = day(model(statesWith("paused", late, armed), config(), late), "today");
  assert.equal(paused.state, "paused");
  assert.ok(paused.steps.some((x) => x.id === "free"), "the armed run is still in the list");
  const running = day(model(rich(baseStates(late, { ...armed, [ENTITIES.dump_active]: s("on") })), config(), late), "today");
  assert.equal(running.state, "running");
});

test("Today's energy so far and a cost of tonight's charge from the day's own rates, or the honest reason", () => {
  const night = day(model(rich(baseStates(NOW))), "today");
  assert.deepEqual(night.tiles.map((t) => t.key), ["charged", "to-add", "import", "solar"]);
  assert.equal(night.cost.label, COPY.cost.labelToday);
  // 02:10 and the window runs to 05:30 today: tonight's charge falls on today's date, so today's own lowest and highest rate price it
  // 7.3 kWh in the battery / 0.9 efficiency = 8.11 kWh from the grid; x 7.5p and x 29.8p
  assert.equal(night.cost.between, "between GBP 0.61 and GBP 2.42");
  const evening = Date.parse("2030-01-16T20:00:00Z");
  const e = day(model(rich(baseStates(evening, {})), config(), evening), "today");
  assert.equal(e.cost.between, "between GBP 0.61 and GBP 2.42", "in the evening the next window is on tomorrow's date: the next-day pair applies (same figures in this fixture)");
  const partial = day(model(rich(baseStates(evening, { [ENTITIES.tariff_ready]: s("off") })), config(), evening), "today");
  assert.equal(partial.cost.between, "between GBP 0.61 and GBP 2.42", "UI5 D5: tomorrow's rates are not all published: an estimate from today's rates, and it says so");
  assert.equal(partial.cost.kindWord, "Estimate, today's rates");
  const noTariff = day(model(rich(baseStates(evening, { [ENTITIES.tariff_ready]: s("off"), [ENTITIES.today_cheap_rate]: s("unavailable") })), config(), evening), "today");
  assert.equal(noTariff.cost.between, null, "no rates to estimate from: no price");
  assert.equal(noTariff.cost.reason, COPY.cost.noTariffToday);
});

// ---- the honest inputs --------------------------------------------------------------------------------------------------------------------

test("BAD auto_inputs, no Grid slot, a telemetry gap and Intelligence out of date print no invented figure anywhere", () => {
  const states = rich(baseStates(NOW, { [ENTITIES.gentle_auto_inputs]: s("BAD;TELEMETRY_OFFLINE;telemetry is offline") }));
  for (let i = 1; i <= 6; i += 1) states[`sensor.ecco_clock_dongle_ecco_timezone${i}_charge`] = s("None");
  states[ENTITIES.energy_grid_import_today] = s("unavailable");
  const m = model(states);
  const t = day(m, "today");
  const add = t.tiles.find((x) => x.key === "to-add");
  assert.equal(add?.figure.n, "Not available");
  assert.equal(t.tiles.find((x) => x.key === "import")?.figure.hasValue, false);
  assert.equal(t.cost.between, null);
  const gentle = t.lanes.lanes.find((l) => l.key === "gentle");
  assert.equal(gentle?.note, COPY.plan.nothingPlanned, "a readable table with no Grid slot says so");
  assert.equal(day(m, "tomorrow").headline, "Tomorrow: charge to 80 %.", "no window to name: the times are dropped, the advice stays advice");
});

test("without a time zone or a clock the card says so and places nothing", () => {
  const states = baseStates(NOW);
  for (const tz of [null, undefined, "", "Not/A_Zone"]) {
    const m = buildStrategy({ states, cfg: config(), nowMs: NOW, tz, weather: null });
    assert.equal(m.ready, false, String(tz));
    assert.equal(m.notice, COPY.notes.noTimeZone);
    assert.equal(m.today, null);
    assert.equal(m.tomorrow, null);
    assert.equal(m.todayKey, null);
  }
  const noClock = buildStrategy({ states, cfg: config(), nowMs: Number.NaN, tz: TZ, weather: null });
  assert.equal(noClock.ready, false);
  assert.equal(noClock.notice, COPY.notes.noClock);
});

// ---- the status line, and the rule that advice is never an action -------------------------------------------------------------------------------

test("the status line: Intelligence word, data quality and the updated time; out of date says so", () => {
  const ok = model(rich(baseStates(NOW))).status;
  assert.deepEqual([ok.intelligence, ok.quality, ok.updated, ok.tone, ok.stale], ["OK", "OK", "Updated 02:08", "ok", false]);
  const stale = model(statesWith("stale", NOW)).status;
  assert.equal(stale.intelligence, "Out of date");
  assert.equal(stale.stale, true);
  assert.match(stale.updated, /^Last result \d\d:\d\d, out of date$/);
  assert.equal(stale.tone, "warn");
  assert.equal(model(statesWith("paused", NOW)).status.intelligence, "Paused");
  assert.equal(model(statesWith("self_test_failed", NOW)).status.tone, "alert");
  assert.equal(model(statesWith("starting", NOW)).status.intelligence, "Starting");
  assert.equal(model(noAdvice).status.intelligence, "OK, nothing to advise");
  const gone = baseStates(NOW);
  delete gone[STATUS];
  const g = model(gone);
  assert.deepEqual([g.status.intelligence, g.status.quality, g.status.tone], ["Not publishing", "Unknown", "alert"]);
  assert.equal(g.status.updated, COPY.status.noResult);
  assert.equal(g.intelOk, false);
  assert.equal(day(g, "tomorrow").headline, "Advice is unavailable: ECCO Intelligence is not publishing.");
});

test("Intelligence out of date by the clock (expired, ahead of this device, watchdog off) withholds every advice figure", () => {
  const later = NOW + 3600000;
  const expired = model(baseStates(NOW), config(), later);
  assert.equal(day(expired, "tomorrow").state, "stale");
  assert.equal(expired.intelOk, false);
  const ahead = model(retimeAhead(baseStates(NOW)));
  assert.equal(day(ahead, "tomorrow").state, "stale");
  assert.ok(day(ahead, "tomorrow").detail.includes(COPY.state.stale.clockAhead));
  const dog = model(statesWith("synthetic_ok", NOW, {}, { watchdog: "off" }));
  assert.equal(day(dog, "tomorrow").state, "stale");
  assert.ok(day(dog, "tomorrow").detail.includes(COPY.state.stale.watchdog));
  for (const m of [expired, ahead, dog]) assert.equal(day(m, "tomorrow").tiles.find((t) => t.key === "morning")?.figure.hasValue, false);
});

function retimeAhead(st: States): States {
  // the result is stamped 10 minutes after this device's clock: the device's clock lags
  return retime(st, 600000 + 120000);
}

test("an unrecognised Intelligence output shows nothing from it, and a blocked output names the first blocker in words", () => {
  const wrong = withAttr(baseStates(NOW), STATUS, { contract_version: "ecco-intel-entities/9" });
  const m = model(wrong);
  assert.equal(day(m, "tomorrow").headline, COPY.state.blocked.notRecognised);
  assert.equal(m.status.intelligence, "Not recognised");
  const blocked = model(withAttr(statesWith("all_open_blocked", NOW), STATUS, { blockers: [{ code: "DECISION_D1_OPEN", text: "x" }] }));
  assert.equal(day(blocked, "tomorrow").headline, "Advice is blocked: a site decision has not been recorded yet, so battery advice is withheld.");
  const fixtureCode = model(statesWith("all_open_blocked", NOW));
  assert.equal(day(fixtureCode, "tomorrow").headline, "Advice is blocked: ECCO Intelligence gave a condition this card does not know (DECISIONS_OPEN).");
  const failed = model(statesWith("self_test_failed", NOW));
  assert.equal(day(failed, "tomorrow").headline, COPY.state.blocked.failed);
});

test("advice is never described as an action ECCO has taken: no Tomorrow text claims a start, a charge or an applied change", () => {
  const strings = (d: DayModel): string[] => [d.headline, ...d.detail, d.why.statement, ...d.why.clauses, ...d.steps.map((x) => `${x.title} ${x.detail}`), d.confidenceCaption];
  for (const sc of SCENARIOS) {
    const tm = day(model(sc.states), "tomorrow");
    for (const text of strings(tm)) {
      assert.ok(!/\b(has (started|charged|applied|changed|begun)|is charging|was charged|ECCO (has|is) (charging|exporting|holding))\b/i.test(text), `${sc.name}: ${text}`);
    }
    assert.ok(!tm.pills.some((p) => p.live), `${sc.name}: tomorrow never carries a live pill`);
  }
});

test("a pause helper that is on reads as paused even while the last result is still current", () => {
  const m = model(statesWith("synthetic_ok", NOW, {}, { paused: "on" }));
  assert.equal(day(m, "tomorrow").state, "paused");
  assert.equal(m.status.intelligence, "Paused");
  assert.equal(day(m, "tomorrow").tiles.find((t) => t.key === "morning")?.figure.hasValue, false);
});

test("the Geek model carries the codes, the status and the entity ids; Production views never print them (see view.test.ts)", () => {
  const m = model(rich(baseStates(NOW)));
  assert.equal(m.geek.status, "OK");
  assert.ok(m.geek.ids.includes("sensor.ecco_intel_status"));
  assert.ok(m.geek.ids.includes(ENTITIES.solar_tomorrow));
  assert.equal(m.geek.pause, "off");
  assert.equal(m.geek.items.find((i) => i.key === "charge_target")?.confidence, "Medium");
});

test("the open rule is the strategy rule of the design package's attention(), over the whole input matrix", () => {
  const confidences = [null, "high", "medium", "low", "LOW", " Low ", "insufficient", "garbage"];
  const flags = [true, false, null];
  let n = 0;
  for (const confidence of confidences) {
    for (const intelligenceOk of flags) {
      for (const adviceDiffers of flags) {
        const ctx = { strategy: { confidence, intelligenceOk, adviceDiffers } };
        const want = attention({}, { ids: {}, ctx }).open.strategy;
        assert.equal(strategyOpens({ confidence, intelligenceOk, adviceDiffers }), want, JSON.stringify(ctx));
        n += 1;
      }
    }
  }
  assert.equal(n, 72);
});

test("safeStrategy never throws: an input that breaks the model gives the not-ready model with one plain line", () => {
  const hostile = new Proxy({}, { get: () => { throw new Error("boom"); }, has: () => { throw new Error("boom"); } }) as States;
  const m = safeStrategy({ states: hostile, cfg: config(), nowMs: NOW, tz: TZ, weather: null });
  assert.equal(m.ready, false);
  assert.equal(m.notice, COPY.notes.failed);
  assert.equal(m.today, null);
  assert.equal(m.tomorrow, null);
  const fine = safeStrategy({ states: baseStates(NOW), cfg: config(), nowMs: NOW, tz: TZ, weather: null });
  assert.equal(fine.ready, true);
  assert.throws(() => buildStrategy({ states: hostile, cfg: config(), nowMs: NOW, tz: TZ, weather: null }), /boom/);
});

test("Tomorrow's solar on an idle day: the corrected figure is still current and is shown; a blocked item, or a paused, stale or blocked day, still shows none", () => {
  const idle = (over: States = {}): States => withAttr(baseStates(NOW, { ...READY, ...over }), STATUS, { status: "NO_ADVICE" }, "NO_ADVICE");
  const tm = day(gmodel(idle()), "tomorrow");
  assert.equal(tm.state, "idle");
  assert.equal(tm.solar?.kind, "corrected");
  assert.equal(tm.solar?.kwh, 9.8);
  assert.equal(solarTile(tm).figure.n, "9.8");
  assert.ok(solarTile(tm).sub.includes("Weather services say 4.4 kWh."));
  assert.equal(tm.dock.solarChip, "Solar forecast 9.8 kWh");
  assert.ok(!tm.tiles.some((x) => x.key === "solar" && x.sub.includes(COPY.tiles.why.noFigures)), "no 'has no current figures' reason beside a figure that is current");
  // the item itself blocked on an idle day: the weather services' figure, marked, with the item's own reason
  const blocked = day(gmodel(withAttr(idle(), PV, { status: "BLOCKED" })), "tomorrow");
  assert.equal(blocked.solar?.kind, "uncorrected");
  assert.equal(blocked.dock.solarChip, "Solar forecast 4.4 kWh, not corrected");
  // the item's figure is another day's: not used on an idle day either
  const other = day(gmodel(withAttr(idle(), PV, { advice: { day: "2030-01-16" } })), "tomorrow");
  assert.equal(other.solar?.kind, "uncorrected");
  // a paused advice never shows the corrected figure, idle or not
  const paused = day(gmodel(withAttr(idle(), "input_boolean.ecco_intel_paused", {}, "on")), "tomorrow");
  assert.ok(paused.solar?.kind !== "corrected");
});
