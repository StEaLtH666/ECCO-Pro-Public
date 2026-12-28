// The Tonight list: one plain list of the night, 18:00 to 08:00, over midnight, with who acts on every row. Display only: no control, no call.
// Every loop here has a fixed bound; nothing waits on a clock or a network.
import assert from "node:assert/strict";
import { test } from "node:test";
import { lintCopy, productionViolations } from "../../ecco-design/src/wording.ts";
import { COPY } from "../src/copy.ts";
import { normaliseConfig, VIEWS } from "../src/config.ts";
import { buildStrategy } from "../src/model/strategy.ts";
import type { StepModel } from "../src/model/actions.ts";
import { buildTonight, whoOf, NIGHT_END_MIN, NIGHT_START_MIN } from "../src/model/tonight.ts";
import { renderCard } from "../src/view/dock.ts";
import { ENTITIES, SLUG, TZ, baseStates, config, overrideStates, s, slotStates, templateToString, textNodes, textOf } from "./support.ts";
import type { States } from "../../ecco-design/src/types.ts";

const GENTLE_IDS = {
  gentle_automation: "input_boolean.ecco_gentle_automation_enabled",
  gentle_unattended: "input_boolean.ecco_gentle_unattended_allowed",
  gentle_readiness: "sensor.ecco_readiness_gentle",
  gentle_readiness_held: "sensor.ecco_readiness_gentle_display",
  gentle_scheduler: "automation.ecco_gentle_nightly_start",
} as const;
const ASK = "sensor.ecco_nightly_next_start";
const cfg = (over: Record<string, unknown> = {}) => config({ view: "tonight", entities: { ...ENTITIES, ...GENTLE_IDS, nightly_next_start: ASK }, ...over });
const READY: States = {
  [GENTLE_IDS.gentle_automation]: s("on"),
  [GENTLE_IDS.gentle_unattended]: s("on"),
  [GENTLE_IDS.gentle_readiness]: s("UNATTENDED_READY", { attended_blockers: "NONE", unattended_blockers: "NONE" }),
  [GENTLE_IDS.gentle_scheduler]: s("on"),
};
const OFF: States = { ...READY, [GENTLE_IDS.gentle_automation]: s("off") };

/** Tue 15 Jan 2030 20:00 (Europe/London is GMT in January): the evening before the 00:30 to 05:30 window. */
const EVENING = Date.parse("2030-01-15T20:00:00Z");
/** The same night at 02:10: the window is open. */
const UNDERWAY = Date.parse("2030-01-16T02:10:00Z");
/** The next morning at 09:00: the coming night again. */
const MORNING = Date.parse("2030-01-16T09:00:00Z");

const tonightOf = (states: States, nowMs: number, c = cfg()) => buildTonight(buildStrategy({ states, cfg: c, nowMs, tz: TZ, weather: null }));
const render = (states: States, nowMs: number, c = cfg()) => {
  const m = buildStrategy({ states, cfg: c, nowMs, tz: TZ, weather: null });
  const markup = templateToString(renderCard(m, c, () => undefined));
  return { markup, text: textOf(markup), nodes: textNodes(markup) };
};

test("tonight is a view of the card, the night is 18:00 to 08:00 and the old views are unchanged", () => {
  assert.ok((VIEWS as readonly string[]).includes("tonight"));
  assert.equal(NIGHT_START_MIN, 1080);
  assert.equal(NIGHT_END_MIN, 480);
  assert.equal(normaliseConfig({ type: "custom:ecco-strategy-card", view: "tonight" }).view, "tonight");
  assert.throws(() => normaliseConfig({ type: "custom:ecco-strategy-card", view: "tonite" }), /view must be one of/);
  assert.equal(normaliseConfig({ type: "custom:ecco-strategy-card", view: "tonight" }).advice_bar, false);
});

test("the link path of the card never points at another site", () => {
  for (const bad of ["//example.test/x", "https://example.test/x", "/a/../b", "a/b"]) assert.throws(() => normaliseConfig({ type: "custom:ecco-strategy-card", link: bad }), /link must be a dashboard path/, bad);
  assert.equal(normaliseConfig({ type: "custom:ecco-strategy-card", link: "/ecco-production/ecco-intelligence" }).link, "/ecco-production/ecco-intelligence");
});

test("evening: ECCO starts Gentle after midnight; the list runs in order, names who acts and divides at midnight", () => {
  const t = tonightOf({ ...baseStates(EVENING), ...READY }, EVENING);
  assert.equal(t.ready, true);
  assert.equal(t.underway, false);
  assert.equal(t.eyebrow, "Tonight, Tue 15 Jan");
  assert.equal(t.range, COPY.tonight.range);
  assert.deepEqual(t.rows.map((r) => [r.id, r.time, r.who, r.afterMidnight]), [["win-open-30", "00:30", "ecco", true], ["win-close-330", "05:30", "ecco", true]]);
  assert.equal(t.rows[0]?.title, COPY.plan.windowOpens);
  assert.equal(t.rows[0]?.whoWord, "ECCO");
  assert.equal(t.dividerLabel, "After midnight, Wed 16 Jan");
  assert.equal(t.actor, COPY.plan.who.detail.ready);
  assert.deepEqual(t.advice, []);
  assert.equal(t.empty, null);
});

test("the time ECCO's nightly start is due is a row while ECCO is the one set to start Gentle and the moment is still ahead", () => {
  const ask = (iso: string): States => ({ ...baseStates(EVENING), ...READY, [ASK]: s(iso) });
  const t = tonightOf(ask("2030-01-16T00:35:00+00:00"), EVENING);
  assert.deepEqual(t.rows.map((r) => [r.id, r.time, r.who, r.afterMidnight]), [["win-open-30", "00:30", "ecco", true], ["nightly-ask", "00:35", "ecco", true], ["win-close-330", "05:30", "ecco", true]]);
  assert.equal(t.rows[1]?.title, COPY.tonight.ask);
  assert.equal(t.rows[1]?.detail, COPY.tonight.askDetail);
  // not while the inverter charges by itself, not when the sensor cannot be read, not when it is not a time, not outside the night
  const off = tonightOf({ ...ask("2030-01-16T00:35:00+00:00"), ...OFF }, EVENING);
  assert.equal(off.rows.some((r) => r.id === "nightly-ask"), false);
  for (const bad of ["unavailable", "unknown", "soon", ""]) assert.equal(tonightOf(ask(bad), EVENING).rows.some((r) => r.id === "nightly-ask"), false, JSON.stringify(bad));
  assert.equal(tonightOf(ask("2030-01-16T09:00:00+00:00"), EVENING).rows.some((r) => r.id === "nightly-ask"), false, "after 08:00 is not this night");
  // a moment already behind says nothing about whether the ask happened
  const behind = tonightOf({ ...baseStates(UNDERWAY), ...READY, [ASK]: s("2030-01-16T00:35:00+00:00") }, UNDERWAY);
  assert.equal(behind.rows.some((r) => r.id === "nightly-ask"), false);
  // the owner's offset moves it: the window opens at 00:30 and ECCO asks at 00:50
  const offset = tonightOf(ask("2030-01-16T00:50:00+00:00"), EVENING);
  assert.equal(offset.rows.find((r) => r.id === "nightly-ask")?.time, "00:50");
});

test("Gentle automation off: the window is the inverter's own, said as such, never as a Gentle charge", () => {
  const t = tonightOf({ ...baseStates(EVENING), ...OFF }, EVENING);
  assert.deepEqual(t.rows.map((r) => [r.id, r.who, r.whoWord]), [["win-open-30", "inverter", "Inverter"], ["win-close-330", "inverter", "Inverter"]]);
  assert.equal(t.rows[0]?.title, COPY.plan.cheapWindowOpens);
  assert.equal(t.actor, COPY.plan.who.detail.automation_off);
});

test("the switch that says who starts Gentle cannot be read or is not on the dashboard: Not known, never a plan", () => {
  const unread = tonightOf({ ...baseStates(EVENING), ...READY, [GENTLE_IDS.gentle_automation]: s("unavailable") }, EVENING);
  assert.deepEqual(unread.rows.map((r) => r.who), ["unknown", "unknown"]);
  assert.equal(unread.rows[0]?.whoWord, "Not known");
  assert.equal(unread.actor, COPY.plan.who.detail.unreadable);
  const notSetUp = tonightOf(baseStates(EVENING), EVENING, config({ view: "tonight" }));
  assert.deepEqual(notSetUp.rows.map((r) => r.who), ["unknown", "unknown"]);
  assert.equal(notSetUp.actor, COPY.plan.who.detail.not_set_up);
});

test("a window that needs the owner is his row", () => {
  const t = tonightOf({ ...baseStates(EVENING), ...READY, [GENTLE_IDS.gentle_scheduler]: s("off") }, EVENING);
  assert.deepEqual(t.rows.map((r) => r.who), ["you", "you"]);
  assert.equal(t.rows[0]?.tag, COPY.plan.tagNeedsYou);
});

test("while the night is under way the list is the night that began yesterday evening, and a Gentle charge that runs is ECCO's", () => {
  const running = tonightOf({ ...baseStates(UNDERWAY, { [ENTITIES.gentle_active]: s("on") }), ...READY }, UNDERWAY);
  assert.equal(running.underway, true);
  assert.equal(running.eyebrow, "Tonight, Wed 16 Jan (under way)");
  assert.equal(running.range, COPY.tonight.rangeUnderway);
  assert.equal(running.dividerLabel, null);
  assert.equal(running.actor, null, "the window has opened: no sentence about when it will");
  assert.deepEqual(running.rows.map((r) => [r.id, r.who, r.state]), [["win-open-30", "ecco", "done"], ["gentle-now", "ecco", "now"], ["win-close-330", "ecco", "planned"]]);
  const idle = tonightOf({ ...baseStates(UNDERWAY), ...OFF }, UNDERWAY);
  // the window is open and the inverter is charging in it: the night is not called quiet
  assert.deepEqual(idle.rows.map((r) => [r.id, r.who, r.state]), [["win-now", "inverter", "now"], ["win-close-330", "inverter", "planned"]]);
  assert.equal(idle.empty, null);
  assert.equal(idle.rows[0]?.detail, COPY.tonight.windowOpenNowDetail);
  assert.equal(idle.rows[1]?.time, "05:30");
  // the running flag cannot be read: the same window, said as Not known
  const blind = tonightOf({ ...baseStates(UNDERWAY, { [ENTITIES.gentle_active]: s("unavailable") }), ...OFF }, UNDERWAY);
  assert.deepEqual(blind.rows.map((r) => [r.id, r.who]), [["win-now", "unknown"], ["win-close-330", "unknown"]]);
  assert.equal(blind.rows[0]?.detail, COPY.tonight.windowOpenNowUnknown);
  // a window that closes after 08:00 is not part of this night
  const late = slotStates([["00:30", 8000, 80, "Grid"], ["09:30", 8000, 5, "None"], ["12:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["21:00", 8000, 5, "None"]]);
  const l = tonightOf({ ...baseStates(UNDERWAY), ...OFF, ...late }, UNDERWAY);
  assert.deepEqual(l.rows.map((r) => r.id), ["win-now"]);
});

test("a window that closes at exactly 08:00 is told the same way in the evening and in the night: its close is the end of the night and is not a row", () => {
  const eight = slotStates([["00:30", 8000, 80, "Grid"], ["08:00", 8000, 5, "None"], ["12:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["21:00", 8000, 5, "None"]]);
  assert.deepEqual(tonightOf({ ...baseStates(EVENING), ...OFF, ...eight }, EVENING).rows.map((r) => r.id), ["win-open-30"]);
  assert.deepEqual(tonightOf({ ...baseStates(UNDERWAY), ...OFF, ...eight }, UNDERWAY).rows.map((r) => r.id), ["win-now"]);
  // five minutes earlier it is a row, in both
  const seven = slotStates([["00:30", 8000, 80, "Grid"], ["07:55", 8000, 5, "None"], ["12:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["21:00", 8000, 5, "None"]]);
  assert.deepEqual(tonightOf({ ...baseStates(EVENING), ...OFF, ...seven }, EVENING).rows.map((r) => r.id), ["win-open-30", "win-close-475"]);
  assert.deepEqual(tonightOf({ ...baseStates(UNDERWAY), ...OFF, ...seven }, UNDERWAY).rows.map((r) => r.id), ["win-now", "win-close-475"]);
});

test("from 08:00 the list is the coming night again", () => {
  const t = tonightOf({ ...baseStates(MORNING), ...READY }, MORNING);
  assert.equal(t.underway, false);
  assert.equal(t.eyebrow, "Tonight, Wed 16 Jan");
  assert.deepEqual(t.rows.map((r) => r.id), ["win-open-30", "win-close-330"]);
  assert.equal(t.dividerLabel, "After midnight, Thu 17 Jan");
});

test("an armed Free Power run in the evening is a row of the evening and says it was armed by you; one outside the night is not listed", () => {
  const armed = (start: string): States => ({
    ...baseStates(EVENING), ...READY,
    [ENTITIES.free_power_armed]: s("on"), [ENTITIES.free_power_start]: s(start), [ENTITIES.free_power_duration]: s("60"), [ENTITIES.free_power_power]: s("3000"),
  });
  const inNight = tonightOf(armed("2030-01-15 21:30:00"), EVENING);
  assert.deepEqual(inNight.rows.map((r) => [r.id, r.time, r.who, r.afterMidnight]), [["free", "21:30", "ecco", false], ["win-open-30", "00:30", "ecco", true], ["win-close-330", "05:30", "ecco", true]]);
  assert.equal(inNight.rows[0]?.tag, COPY.plan.tagArmed);
  const nextAfternoon = tonightOf(armed("2030-01-16 16:00:00"), EVENING);
  assert.deepEqual(nextAfternoon.rows.map((r) => r.id), ["win-open-30", "win-close-330"]);
});

test("an override the owner switched on is his row and is listed while it runs", () => {
  const states = { ...baseStates(EVENING), ...READY, ...overrideStates({ hold_battery: { startMs: EVENING - 3600000, endMs: EVENING + 6 * 3600000 } }, EVENING) };
  const t = tonightOf(states, EVENING);
  const ov = t.rows.filter((r) => r.id.startsWith("ov-"));
  assert.ok(ov.length >= 1);
  for (const r of ov) assert.equal(r.who, "you");
});

test("advice is its own kind: whoOf says advice for a suggestion, you for an override, ECCO for an armed run", () => {
  const step = (id: string, tag: string | null): StepModel => ({ id, time: "--:--", title: "t", detail: "d", estimate: null, state: "planned", tag, sortAbs: 1 });
  const gentle = { who: "inverter", why: "automation_off" } as const;
  assert.equal(whoOf(step("export-event", COPY.plan.tagSuggested), gentle, false), "advice");
  assert.equal(whoOf(step("dump-advice", COPY.plan.tagSuggested), gentle, false), "advice");
  assert.equal(whoOf(step("anything", COPY.plan.tagSuggested), gentle, false), "advice");
  assert.equal(whoOf(step("ov-hold_battery", null), gentle, false), "you");
  assert.equal(whoOf(step("export-hold", null), gentle, false), "you");
  assert.equal(whoOf(step("free", COPY.plan.tagArmed), gentle, false), "ecco");
  assert.equal(whoOf(step("dump", COPY.plan.tagArmed), gentle, false), "ecco");
  assert.equal(whoOf(step("win-open-30", null), gentle, false), "inverter");
  assert.equal(whoOf(step("win-open-30", null), gentle, true), "ecco", "while Gentle runs the window is ECCO's");
  assert.equal(whoOf(step("win-open-30", null), { who: "unknown", why: "unreadable" }, false), "unknown");
});

test("an empty night says so only when every source was read; an unreadable source never reads as a quiet night", () => {
  const none = slotStates([["00:30", 8000, 5, "None"], ["05:30", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["21:00", 8000, 5, "None"]]);
  const quiet = tonightOf({ ...baseStates(EVENING), ...READY, ...none }, EVENING);
  assert.deepEqual(quiet.rows, []);
  assert.equal(quiet.footnote, null);
  assert.equal(quiet.empty, COPY.tonight.empty);
  assert.equal(quiet.actor, null);
  const blind: States = { ...baseStates(EVENING), ...READY };
  for (let n = 1; n <= 6; n += 1) for (const k of ["time", "power", "soc", "charge"]) delete blind[`sensor.${SLUG}_ecco_timezone${n}_${k}`];
  const unreadable = tonightOf(blind, EVENING);
  assert.deepEqual(unreadable.rows, []);
  assert.ok(unreadable.footnote !== null);
  assert.equal(unreadable.empty, COPY.tonight.emptyUnreadable);
  assert.notEqual(unreadable.empty, COPY.tonight.empty);
});

test("without a time zone the list says why and draws no night", () => {
  const m = buildStrategy({ states: baseStates(EVENING), cfg: cfg(), nowMs: EVENING, tz: null, weather: null });
  const t = buildTonight(m);
  assert.equal(t.ready, false);
  assert.equal(t.notice, COPY.notes.noTimeZone);
  assert.deepEqual(t.rows, []);
});

test("rendering: the card prints the one list, no button or link, no entity id, and the copy is clean Production wording", () => {
  const cases: [string, States, number][] = [
    ["evening ready", { ...baseStates(EVENING), ...READY }, EVENING],
    ["evening off", { ...baseStates(EVENING), ...OFF }, EVENING],
    ["under way", { ...baseStates(UNDERWAY, { [ENTITIES.gentle_active]: s("on") }), ...READY }, UNDERWAY],
    ["morning", { ...baseStates(MORNING), ...READY }, MORNING],
  ];
  for (const [name, states, now] of cases) {
    for (const surface of ["flat", "dock"]) {
      const r = render(states, now, cfg({ surface }));
      assert.match(r.markup, /data-day="tonight"/, name);
      assert.doesNotMatch(r.markup, /data-day="today"|data-day="tomorrow"/, name);
      assert.match(r.text, new RegExp(COPY.tonight.title), name);
      assert.doesNotMatch(r.markup, /<button|<a |href=|callService|@click/, name);
      assert.ok(!/\b(?:sensor|binary_sensor|input_[a-z]+|switch|button|script)\.[a-z0-9_]{3,}/.test(r.markup), `${name}: an entity id reached the markup`);
      for (const node of r.nodes) {
        assert.deepEqual(productionViolations(node), [], `${name}: "${node}"`);
        assert.ok(node.length <= 200, `${name}: too long: ${node}`);
        assert.ok(/^[\x20-\x7e]*$/.test(node), `${name}: not ASCII: ${node}`);
        assert.ok(!/undefined|NaN|\[object|\{[a-zA-Z]+\}/.test(node), `${name}: unfilled value in "${node}"`);
      }
    }
  }
  const r = render({ ...baseStates(EVENING), ...READY }, EVENING);
  assert.match(r.text, /00:30 Gentle window opens ECCO/);
  assert.match(r.text, /After midnight, Wed 16 Jan/);
  assert.match(r.markup, /data-who="ecco"/);
  assert.match(r.markup, /data-part="divider"/);
});

test("rendering: an empty or unreadable night is said in words, with the footnote", () => {
  const blind: States = { ...baseStates(EVENING), ...READY };
  for (let n = 1; n <= 6; n += 1) for (const k of ["time", "power", "soc", "charge"]) delete blind[`sensor.${SLUG}_ecco_timezone${n}_${k}`];
  const r = render(blind, EVENING);
  assert.match(r.text, new RegExp(COPY.tonight.emptyUnreadable.slice(0, 30)));
  assert.match(r.markup, /data-part="footnote"/);
  assert.doesNotMatch(r.text, new RegExp(`${COPY.tonight.empty.replace(".", "\\.")}`), "the quiet-night sentence is not said when a source could not be read");
});

/** Tue 15 Jan 2030 23:45 and Wed 16 Jan 00:15: with a window from 23:30 the window is open at both, across midnight. */
const LATE = Date.parse("2030-01-15T23:45:00Z");
const AFTER_MIDNIGHT = Date.parse("2030-01-16T00:15:00Z");
const LATE_WINDOW = slotStates([["23:30", 8000, 80, "Grid"], ["05:30", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["16:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"]]);
const NO_WINDOW = slotStates([["00:30", 8000, 5, "None"], ["05:30", 8000, 5, "None"], ["09:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"], ["21:00", 8000, 5, "None"]]);
const BAD_FLAG = ["gentle_active", "free_power_active", "dump_active"] as const;

test("a Free Power or Dump to Grid run started by hand is a Now row of ECCO's: the night is not called quiet and the inverter is not said to charge on its own schedule", () => {
  // Dump to Grid on at 02:10 inside the open window, nothing armed: the list names it and no longer says the inverter charges by itself
  for (const [flag, id, title] of [["dump_active", "dump-now", COPY.tonight.dumpNow], ["free_power_active", "free-now", COPY.tonight.freeNow]] as const) {
    const t = tonightOf({ ...baseStates(UNDERWAY, { [ENTITIES[flag]]: s("on") }), ...READY }, UNDERWAY);
    assert.deepEqual(t.rows.map((r) => [r.id, r.who, r.state]), [[id, "ecco", "now"]], flag);
    assert.equal(t.rows[0]?.title, title);
    assert.equal(t.rows[0]?.whoWord, "ECCO");
    assert.equal(t.empty, null);
    assert.equal(t.footnote, null);
    assert.equal(t.rows.some((r) => r.title === COPY.tonight.windowOpenNow || r.detail === COPY.tonight.windowOpenNowDetail), false, "no sentence that the inverter charges on its own schedule");
  }
  // with no window at all the list is still not empty
  const bare = tonightOf({ ...baseStates(EVENING, { [ENTITIES.dump_active]: s("on") }), ...READY, ...NO_WINDOW }, EVENING);
  assert.deepEqual(bare.rows.map((r) => r.id), ["dump-now"]);
  assert.equal(bare.empty, null);
  // in the evening, before the window opens: the run comes first and the window follows as ECCO's own
  const evening = tonightOf({ ...baseStates(EVENING, { [ENTITIES.free_power_active]: s("on") }), ...READY }, EVENING);
  assert.deepEqual(evening.rows.map((r) => [r.id, r.who]), [["free-now", "ecco"], ["win-open-30", "ecco"], ["win-close-330", "ecco"]]);
  // both on: two rows, one each
  const both = tonightOf({ ...baseStates(UNDERWAY, { [ENTITIES.free_power_active]: s("on"), [ENTITIES.dump_active]: s("on") }), ...READY }, UNDERWAY);
  assert.deepEqual(both.rows.map((r) => r.id).sort(), ["dump-now", "free-now"]);
  // an armed run that is also running keeps its own armed row and gets its Now row
  const armed = tonightOf({ ...baseStates(UNDERWAY, { [ENTITIES.dump_active]: s("on"), [ENTITIES.dump_armed]: s("on"), [ENTITIES.dump_start]: s("2030-01-16 01:30:00"), [ENTITIES.dump_duration]: s("90") }), ...READY }, UNDERWAY);
  assert.ok(armed.rows.some((r) => r.id === "dump" && r.who === "ecco"));
  assert.ok(armed.rows.some((r) => r.id === "dump-now" && r.who === "ecco"));
  // rendering: clean Production wording, no control
  const r = render({ ...baseStates(UNDERWAY, { [ENTITIES.dump_active]: s("on") }), ...READY }, UNDERWAY);
  assert.match(r.text, /Dump to Grid is running/);
  assert.doesNotMatch(r.markup, /<button|<a |href=|callService|@click/);
  for (const node of r.nodes) assert.deepEqual(productionViolations(node), [], node);
});

test("a running flag that cannot be read is said: never Nothing is planned, with or without a window in the list", () => {
  for (const flag of BAD_FLAG) {
    for (const bad of ["unavailable", "unknown"]) {
      const quiet = tonightOf({ ...baseStates(EVENING, { [ENTITIES[flag]]: s(bad) }), ...READY, ...NO_WINDOW }, EVENING);
      assert.deepEqual(quiet.rows, [], `${flag} ${bad}`);
      assert.equal(quiet.footnote, COPY.plan.cannotListAll, `${flag} ${bad}`);
      assert.equal(quiet.empty, COPY.tonight.emptyUnreadable, `${flag} ${bad}`);
      assert.notEqual(quiet.empty, COPY.tonight.empty);
      const withWindow = tonightOf({ ...baseStates(EVENING, { [ENTITIES[flag]]: s(bad) }), ...READY }, EVENING);
      assert.ok(withWindow.rows.length > 0 && withWindow.footnote === COPY.plan.cannotListAll, `${flag} ${bad}: the list may be missing a run and says so`);
    }
  }
  const r = render({ ...baseStates(EVENING, { [ENTITIES.dump_active]: s("unavailable") }), ...READY, ...NO_WINDOW }, EVENING);
  assert.match(r.markup, /data-part="footnote"/);
  assert.doesNotMatch(r.text, new RegExp(COPY.tonight.empty.replace(".", "\\.")));
  // every flag readable and nothing planned is still a quiet night
  assert.equal(tonightOf({ ...baseStates(EVENING), ...READY, ...NO_WINDOW }, EVENING).empty, COPY.tonight.empty);
  // an open window with an unreadable flag is Not known, as before
  const blind = tonightOf({ ...baseStates(UNDERWAY, { [ENTITIES.dump_active]: s("unavailable") }), ...OFF }, UNDERWAY);
  assert.deepEqual(blind.rows.map((r2) => [r2.id, r2.who]), [["win-now", "unknown"], ["win-close-330", "unknown"]]);
});

test("a window that opened before midnight is listed as open, with its close across midnight, and no restore is promised for a charge that is not running", () => {
  for (const [name, now, underway] of [["23:45", LATE, false], ["00:15", AFTER_MIDNIGHT, true]] as const) {
    const t = tonightOf({ ...baseStates(now), ...READY, ...LATE_WINDOW }, now);
    assert.equal(t.underway, underway, name);
    assert.deepEqual(t.rows.map((r) => [r.id, r.time, r.who, r.state]), [["win-now", COPY.plan.stepNowTime, "inverter", "now"], ["win-close-330", "05:30", "inverter", "planned"]], name);
    assert.equal(t.rows[1]?.title, COPY.plan.cheapWindowCloses, name);
    assert.equal(t.rows[1]?.detail, COPY.plan.cheapWindowClosesDetail, name);
    assert.equal(t.rows.some((r) => r.title === COPY.plan.windowCloses || r.detail === COPY.plan.windowClosesDetail), false, `${name}: no original settings are put back when no Gentle charge runs`);
    assert.equal(t.actor, null, `${name}: the window has opened, no sentence about when it will`);
    assert.equal(t.empty, null, name);
  }
  // before midnight the close is after midnight and the list divides there; after midnight there is no divider
  const late = tonightOf({ ...baseStates(LATE), ...READY, ...LATE_WINDOW }, LATE);
  assert.deepEqual(late.rows.map((r) => r.afterMidnight), [false, true]);
  assert.equal(late.dividerLabel, "After midnight, Wed 16 Jan");
  assert.equal(tonightOf({ ...baseStates(AFTER_MIDNIGHT), ...READY, ...LATE_WINDOW }, AFTER_MIDNIGHT).dividerLabel, null);
  // the same window with a Gentle charge running is ECCO's, and its close does promise the restore
  const running = tonightOf({ ...baseStates(LATE, { [ENTITIES.gentle_active]: s("on") }), ...READY, ...LATE_WINDOW }, LATE);
  assert.deepEqual(running.rows.map((r) => [r.id, r.who]), [["win-open-1410", "ecco"], ["gentle-now", "ecco"], ["win-close-330", "ecco"]]);
  assert.equal(running.rows[2]?.title, COPY.plan.windowCloses);
  // a daytime window that is open now is not part of the night
  const day = slotStates([["12:00", 8000, 80, "Grid"], ["14:00", 8000, 5, "None"], ["15:00", 8000, 5, "None"], ["16:00", 8000, 5, "None"], ["17:00", 8000, 5, "None"], ["17:30", 8000, 5, "None"]]);
  const noon = Date.parse("2030-01-15T13:00:00Z");
  assert.deepEqual(tonightOf({ ...baseStates(noon), ...OFF, ...day }, noon).rows.map((r) => r.id), []);
  // an open window that another, later window follows: both are told, the open one as the inverter's, the later one by who starts it
  const two = slotStates([["23:30", 8000, 80, "Grid"], ["05:30", 8000, 5, "None"], ["06:30", 8000, 80, "Grid"], ["07:00", 8000, 5, "None"], ["14:00", 8000, 5, "None"], ["18:00", 8000, 5, "None"]]);
  const t2 = tonightOf({ ...baseStates(LATE), ...READY, ...two }, LATE);
  assert.deepEqual(t2.rows.map((r) => [r.id, r.who]), [["win-now", "inverter"], ["win-close-330", "inverter"], ["win-open-390", "ecco"], ["win-close-420", "ecco"]]);
});

test("while a Gentle charge runs the window that contains now is ECCO's and a later window still says who will start it", () => {
  const eve = Date.parse("2030-01-15T19:00:00Z");
  const t = tonightOf({ ...baseStates(eve, { [ENTITIES.gentle_active]: s("on") }), ...OFF }, eve);
  assert.deepEqual(t.rows.map((r) => [r.id, r.who]), [["gentle-now", "ecco"], ["win-open-30", "inverter"], ["win-close-330", "inverter"]]);
  assert.equal(t.actor, COPY.plan.who.detail.automation_off, "the line about the 00:30 window agrees with the rows");
  // the unit rule: only the ids of the open window are ECCO's while Gentle runs; no ids given keeps the old rule
  const step = (id: string): StepModel => ({ id, time: "00:30", title: "t", detail: "d", estimate: null, state: "planned", tag: null, sortAbs: 1 });
  const gentle = { who: "inverter", why: "automation_off" } as const;
  const open = new Set(["win-open-30", "win-close-330"]);
  assert.equal(whoOf(step("win-open-30"), gentle, true, open), "ecco");
  assert.equal(whoOf(step("win-close-330"), gentle, true, open), "ecco");
  assert.equal(whoOf(step("win-open-1260"), gentle, true, open), "inverter");
  assert.equal(whoOf(step("win-open-1260"), gentle, true, new Set()), "inverter");
  assert.equal(whoOf(step("win-open-1260"), gentle, true), "ecco");
  assert.equal(whoOf(step("free-now"), gentle, false), "ecco");
  assert.equal(whoOf(step("dump-now"), gentle, false), "ecco");
});

test("the Tonight copy lints as Production copy", () => {
  assert.deepEqual(lintCopy(COPY.tonight as unknown as Record<string, unknown>), []);
});
