// The view: the seven states on both days rendered to text (no browser), linted as Production copy, and checked for the identity and safety rules
// that are visible in markup: one "Advice only:" sentence per view, the pill on every dock, no button, no entity id, honest "Not available".
import assert from "node:assert/strict";
import { test } from "node:test";
import { lintCopy, productionViolations } from "../../ecco-design/src/wording.ts";
import { COPY, GEEK } from "../src/copy.ts";
import { renderCard } from "../src/view/dock.ts";
import type { StrategyConfig } from "../src/config.ts";
import type { StrategyModel } from "../src/model/strategy.ts";
import { ENTITIES, NOW, baseStates, config, model, richAdvice, s, statesWith, templateToString, textNodes, textOf, withAttr } from "./support.ts";
import type { States } from "../../ecco-design/src/types.ts";

const nav = (): void => undefined;
const rich = (st: States): States => richAdvice(st, { grid_charge_kwh: 3.8 });

function render(m: StrategyModel, cfg: StrategyConfig): { markup: string; text: string; nodes: string[] } {
  const markup = templateToString(renderCard(m, cfg, nav));
  return { markup, text: textOf(markup), nodes: textNodes(markup) };
}

const SCENARIOS: [string, States][] = [
  ["idle", withAttr(baseStates(NOW), "sensor.ecco_intel_status", { status: "NO_ADVICE" }, "NO_ADVICE")],
  ["planned", rich(baseStates(NOW))],
  ["running", rich(baseStates(NOW, { [ENTITIES.gentle_active]: s("on") }))],
  ["paused", statesWith("paused", NOW)],
  ["stale", statesWith("stale", NOW)],
  ["blocked", statesWith("all_open_blocked", NOW)],
  ["not enough data", statesWith("starting", NOW)],
  ["self-test failed", statesWith("self_test_failed", NOW)],
  ["unreadable inputs", rich(baseStates(NOW, { [ENTITIES.gentle_auto_inputs]: s("BAD;SOC_UNKNOWN;x"), [ENTITIES.energy_pv_today]: s("unavailable"), [ENTITIES.free_power_armed]: s("unavailable") }))],
];

const VARIANTS: [string, Record<string, unknown>][] = [
  ["both, flat", { view: "both" }],
  ["both, dock", { view: "both", surface: "dock" }],
  ["today", { view: "today" }],
  ["tomorrow", { view: "tomorrow", surface: "dock" }],
  ["tomorrow-dock", { view: "tomorrow-dock", link: "/dashboard-production/intelligence" }],
  ["both, bar and status line", { view: "today", advice_bar: true, status_line: true }],
];

test("Production copy lint: every text node of every state in every layout is plain ASCII, at most 200 characters and free of forbidden words, ids and advice to press", () => {
  for (const [name, states] of SCENARIOS) {
    for (const [vname, over] of VARIANTS) {
      const r = render(model(states, config(over)), config(over));
      assert.ok(r.nodes.length > 0, `${name} / ${vname}`);
      for (const node of r.nodes) {
        const v = productionViolations(node);
        assert.deepEqual(v, [], `${name} / ${vname}: "${node}"`);
        assert.ok(node.length <= 200, `${name} / ${vname}: too long: ${node}`);
        assert.ok(!/undefined|NaN|\[object|\{[a-zA-Z]+\}/.test(node), `${name} / ${vname}: unfilled value in "${node}"`);
      }
      assert.ok(!/\b(?:sensor|binary_sensor|input_[a-z]+|switch|button|script)\.[a-z0-9_]{3,}/.test(r.markup), `${name} / ${vname}: an entity id reached the markup`);
    }
  }
});

test("'Advice only:' is written once per view (in the bar), and every dock carries the Advice only pill", () => {
  for (const [name, states] of SCENARIOS) {
    const both = render(model(states), config({ view: "both" }));
    assert.equal((both.text.match(/Advice only:/g) ?? []).length, 1, `${name}: both days, one sentence`);
    assert.equal(both.text.includes(COPY.adviceBar), true);
    const pills = both.markup.match(/<span class="ecco-pill[^"]*">(?:<span class="ecco-pill__dot"><\/span>)?Advice only<\/span>/g) ?? [];
    assert.equal(pills.length, 2, `${name}: a pill on each of the two docks`);
    for (const view of ["today", "tomorrow"] as const) {
      const one = render(model(states, config({ view })), config({ view }));
      assert.equal((one.text.match(/Advice only:/g) ?? []).length, 0, `${name}/${view}: the shell's bar prints it, not the dock`);
      assert.equal((one.markup.match(/>Advice only</g) ?? []).length, 1, `${name}/${view}: the pill`);
    }
    const dock = render(model(states, config({ view: "tomorrow-dock" })), config({ view: "tomorrow-dock" }));
    assert.equal((dock.markup.match(/>Advice only</g) ?? []).length, 1, `${name}: the small dock carries the pill`);
  }
  const withBar = render(model(SCENARIOS[1]?.[1] as States, config({ view: "tomorrow", advice_bar: true })), config({ view: "tomorrow", advice_bar: true }));
  assert.equal((withBar.text.match(/Advice only:/g) ?? []).length, 1, "the bar can be switched on for a single dock");
});

test("none of the safety sentences that belong to other cards is written here, and the card has no control", () => {
  for (const [name, states] of SCENARIOS) {
    for (const [vname, over] of VARIANTS) {
      const r = render(model(states, config(over)), config(over));
      assert.ok(!/<button|<input|<select|role="button"/.test(r.markup), `${name} / ${vname}: no control`);
      assert.ok(!/STOP GRID CHARGING|guaranteed emergency reserve|never raised|5 minutes|5-minute/.test(r.text), `${name} / ${vname}: a safety sentence of another card`);
      assert.ok(!/(?:Start now|Force|Accept|END)\b/.test(r.text), `${name} / ${vname}`);
    }
  }
});

test("flat uses a card and quiet panels; dock and scene use glass docks and no ha-card", () => {
  const states = rich(baseStates(NOW));
  const flat = render(model(states), config({ view: "both" }));
  assert.match(flat.markup, /<ha-card class="ecco-card ecco-scope">/);
  assert.equal((flat.markup.match(/class="ecco-day ecco-panel/g) ?? []).length, 2);
  assert.ok(!/ecco-dock\b/.test(flat.markup.replace(/ecco-dock__/g, "")), "no glass dock on a flat page");
  const dock = render(model(states), config({ view: "both", surface: "dock" }));
  assert.ok(!/<ha-card/.test(dock.markup));
  assert.match(dock.markup, /class="ecco-bare ecco-scope"/);
  assert.equal((dock.markup.match(/class="ecco-day ecco-dock/g) ?? []).length, 2);
});

test("the two docks: eyebrow with the date, the headline, the confidence meter, the reasoning box, the lanes, the steps, the tiles and the cost", () => {
  const m = model(rich(baseStates(NOW)));
  const r = render(m, config({ view: "both" }));
  for (const t of ["Today, Wed 16 Jan", "Tomorrow, Thu 17 Jan", "Tomorrow: charge to 80 % in 00:30 to 05:30.", "Today: nothing is running.", "Confidence", "Why this advice?", "What this is based on", "Planned actions", "Cheap-rate slot", "Gentle Charging", "Free Power", "Dump to Grid", "Energy so far and cost", "Estimated energy and cost", "Cost of tonight's charge", "Cost of tomorrow's charge"]) {
    assert.ok(r.text.includes(t), t);
  }
  assert.equal((r.markup.match(/role="meter"/g) ?? []).length, 2);
  assert.equal((r.markup.match(/<details class="ecco-details ecco-reasons"/g) ?? []).length, 2);
  assert.equal((r.markup.match(/data-lane="cheap"/g) ?? []).length, 2);
  assert.equal((r.markup.match(/ecco-timeline--now/g) ?? []).length, 1, "only Today has a now tick");
  assert.match(r.markup, /style="--ecco-now:9\.03"/);
  assert.match(r.markup, /data-n="0"/, "Today is not rated: no bar lit");
  assert.match(r.markup, /data-n="2"/, "Tomorrow is Low: two bars");
  assert.match(r.markup, /aria-valuetext="Confidence: Low"/);
  assert.match(r.markup, /role="group" aria-label="Planned actions over 24 hours/);
  assert.equal((r.markup.match(/<section class="ecco-day [^"]*" data-day="/g) ?? []).length, 2);
});

test("the reasoning box opens by itself for Low confidence and not for Medium; an unknown reason is printed", () => {
  const low = render(model(rich(baseStates(NOW))), config({ view: "tomorrow" }));
  assert.match(low.markup, /<details class="ecco-details ecco-reasons" \?open=true>/);
  const medium = render(model(rich(withAttr(baseStates(NOW), "sensor.ecco_intel_pv_tomorrow", { confidence: "MEDIUM" }))), config({ view: "tomorrow" }));
  assert.match(medium.markup, /<details class="ecco-details ecco-reasons" \?open=false>/);
  assert.ok(low.text.includes("ECCO Intelligence gave a reason this card does not know (SYNTHETIC_FIXTURE)."));
});

test("a figure with no source is 'Not available' at figure size with its reason, and prints no digit", () => {
  const r = render(model(SCENARIOS[SCENARIOS.length - 1]?.[1] as States), config({ view: "both" }));
  const na = r.markup.match(/<span class="ecco-value" data-state="unavailable"><span class="ecco-value__n">[^<]*<\/span><\/span>/g) ?? [];
  assert.ok(na.length >= 3, `found ${na.length}`);
  for (const x of na) assert.ok(!/\d/.test(x.replace(/data-state="[a-z]+"/, "")), x);
  assert.ok(r.text.includes("Not available"));
  const stale = render(model(statesWith("stale", NOW)), config({ view: "tomorrow" }));
  assert.match(stale.text, /Advice is out of date \(last result \d\d:\d\d\)\./);
  assert.match(stale.markup, /data-n="0"/);
});

test("lanes: the planned part is hatched, a running window is solid up to now; the day with nothing says so only when it was read", () => {
  const run = render(model(rich(baseStates(NOW, { [ENTITIES.gentle_active]: s("on") }))), config({ view: "today" }));
  assert.match(run.markup, /ecco-timeline__seg ecco-a-gentle "/, "a solid Gentle segment (no planned class)");
  assert.match(run.markup, /ecco-timeline__seg ecco-a-gentle ecco-timeline__seg--planned/);
  assert.ok(run.text.includes("running now, window 00:30 to 05:30"));
  assert.ok(run.text.includes("Nothing armed"));
  const broken = baseStates(NOW);
  delete broken["sensor.ecco_clock_dongle_ecco_timezone5_soc"];
  const b = render(model(rich(broken)), config({ view: "today" }));
  assert.ok(b.text.includes("Cannot be read"));
  assert.ok(!b.text.includes("Nothing planned"), "an unreadable table is never 'Nothing planned'");
  assert.ok(b.text.includes("Some sources cannot be read, so this list may be missing an action."));
});

test("the sun curve appears with a caption only when the hourly forecast is there", () => {
  const rows = [8, 9, 10, 11, 12, 13, 14].map((h) => ({ period_start: `2030-01-17T${String(h).padStart(2, "0")}:00:00+00:00`, pv_estimate: 1 + (h === 12 ? 0.5 : 0) }));
  const states = rich(baseStates(NOW, { [ENTITIES.solcast_tomorrow]: s("4.4", { detailedHourly: rows }) }));
  const withSun = render(model(states), config({ view: "tomorrow" }));
  assert.match(withSun.markup, /<svg class="ecco-sun" viewBox="0 0 240 40"/);
  assert.ok(withSun.text.includes("Sun forecast"));
  assert.ok(withSun.text.includes(COPY.plan.sunCaption));
  const without = render(model(rich(baseStates(NOW))), config({ view: "tomorrow" }));
  assert.ok(!/ecco-sun"/.test(without.markup));
  assert.ok(!without.text.includes(COPY.plan.sunCaption));
});

test("the sun caption points at a tile that is on the day it is printed on: the solar forecast tile (Tomorrow) or the solar tile (Today)", () => {
  const rows = [8, 9, 10, 11, 12, 13, 14].map((h) => ({ period_start: `2030-01-16T${String(h).padStart(2, "0")}:00:00+00:00`, pv_estimate: 1 }));
  const states = rich(baseStates(NOW, { [ENTITIES.solcast_today]: s("3.8", { detailedHourly: rows }) }));
  const today = render(model(states), config({ view: "today" }));
  assert.ok(today.text.includes("Solar so far"), "the Today solar tile is named Solar so far");
  assert.ok(today.text.includes(COPY.plan.sunCaption));
  assert.ok(!today.text.includes("solar forecast tile"), "Today has no tile of that name");
  assert.ok(today.text.includes("The solar tile shows the day's forecast total."));
  assert.ok(today.text.includes("of 3.8 kWh forecast today"), "the day's forecast total is on the Today tile");
});

test("the small Home dock: date, headline, weather, solar chip, confidence with 'lowest of 3', the pill and the link", () => {
  const weather = { daily: [{ datetime: "2030-01-17T12:00:00+00:00", condition: "cloudy", temperature: 9, templow: 6, precipitation: 3.4 }], tz: "Europe/London", tempUnit: "\u00b0C", precipUnit: "mm" };
  const cfg = config({ view: "tomorrow-dock", link: "/dashboard-production/intelligence" });
  const r = render(model(rich(baseStates(NOW)), cfg, NOW, weather), cfg);
  for (const t of ["Tomorrow, Thu 17 Jan", "Charge to 80 % in 00:30 to 05:30", "Cloudy, 9 / 6 C, rain 3.4 mm", "Solar forecast 9.8 kWh", "Forecast", "Low", "lowest of 3", "Advice only", "Open strategy"]) assert.ok(r.text.includes(t), t);
  assert.ok(!r.text.includes("4.4"), "the chip prints ECCO's corrected figure, not the weather services' one");
  assert.match(r.markup, /<a class="ecco-chip ecco-chip--btn ecco-compact__link" href="\/dashboard-production\/intelligence"/);
  assert.ok(!r.text.includes("Planned actions"), "the small dock has no lanes");
  assert.ok(!/ecco-timeline/.test(r.markup));
  const noLink = render(model(rich(baseStates(NOW)), config({ view: "tomorrow-dock" })), config({ view: "tomorrow-dock" }));
  assert.ok(!noLink.text.includes("Open strategy"));
  assert.ok(!/<a /.test(noLink.markup));
  const stale = render(model(statesWith("stale", NOW), config({ view: "tomorrow-dock" })), config({ view: "tomorrow-dock" }));
  assert.match(stale.text, /Advice is out of date/);
  assert.match(stale.markup, /data-n="0"/);
});

test("the status line is the data-stale indicator: Intelligence word, data quality and the updated time", () => {
  const ok = render(model(rich(baseStates(NOW))), config({ view: "both" }));
  assert.match(ok.markup, /<p class="ecco-statusline" data-tone="ok" role="status">/);
  assert.ok(ok.text.includes("Intelligence OK"));
  assert.ok(ok.text.includes("Data quality OK"));
  assert.ok(ok.text.includes("Updated 02:08"));
  const stale = render(model(statesWith("stale", NOW)), config({ view: "both" }));
  assert.match(stale.markup, /data-tone="warn"/);
  assert.match(stale.markup, /data-stale="true"/);
  assert.match(stale.text, /Last result \d\d:\d\d, out of date/);
  const single = render(model(rich(baseStates(NOW))), config({ view: "tomorrow" }));
  assert.ok(!/ecco-statusline/.test(single.markup), "one status line per view: the card that holds both days prints it");
});

test("the card cannot place today and tomorrow without a time zone: it says so and shows no day", () => {
  const m = { ...model(rich(baseStates(NOW))), ready: false, notice: COPY.notes.noTimeZone, today: null, tomorrow: null } as unknown as StrategyModel;
  const r = render(m, config());
  assert.equal(r.text, COPY.notes.noTimeZone);
});

// ---- who starts tonight's Gentle charge, and tomorrow's one solar figure, as printed -------------------------------------------------------------------

const GENTLE_IDS = {
  gentle_automation: "input_boolean.ecco_gentle_automation_enabled",
  gentle_unattended: "input_boolean.ecco_gentle_unattended_allowed",
  gentle_readiness: "sensor.ecco_readiness_gentle",
  gentle_scheduler: "automation.ecco_gentle_nightly_start",
} as const;
const gcfg = (over: Record<string, unknown> = {}) => config({ entities: { ...ENTITIES, ...GENTLE_IDS }, ...over });
const inputs = (automation: string, unattended: string, readiness: string, scheduler: string): States => ({
  [GENTLE_IDS.gentle_automation]: s(automation),
  [GENTLE_IDS.gentle_unattended]: s(unattended),
  [GENTLE_IDS.gentle_readiness]: s(readiness),
  [GENTLE_IDS.gentle_scheduler]: s(scheduler),
});
const EARLY = Date.parse("2030-01-16T00:10:00Z");
const PV = "sensor.ecco_intel_pv_tomorrow";

// The evening before a window, as the real packages publish it: the readiness reads NOT_READY with both blocker lists as attributes (the plan needs a Grid slot that
// contains now), and the Gentle working figures read BAD;WINDOW_UNDERIVABLE. Unlike the settings above, this is the shape every normal night starts from.
const BEFORE_WINDOW = "BAD;WINDOW_UNDERIVABLE;no grid-charge slot of the live TOU table contains now and the manual pair is not set";
const evening = (attended: string | null, unattended: string | null, unattendedSwitch = "on", scheduler = "on"): States => {
  const attrs: Record<string, unknown> = {};
  if (attended !== null) attrs.attended_blockers = attended;
  if (unattended !== null) attrs.unattended_blockers = unattended;
  return { ...inputs("on", unattendedSwitch, "NOT_READY", scheduler), [GENTLE_IDS.gentle_readiness]: s("NOT_READY", attrs), [ENTITIES.gentle_auto_inputs]: s(BEFORE_WINDOW) };
};
const EVE_UNATTENDED = evening("PLAN_INVALID,OWNER_NOT_PRESENT", "PLAN_INVALID");
const EVE_ATTENDED = evening("PLAN_INVALID", "PLAN_INVALID,UNATTENDED_NOT_ALLOWED,ALERT_DRILL_STALE", "off");
const EVE_SESSION = evening("PLAN_INVALID,OWNER_NOT_PRESENT", "PLAN_INVALID,UNATTENDED_NOT_ALLOWED,ALERT_DRILL_STALE", "off");
const EVE_FAULT = evening("RECOVERY_LATCH,PLAN_INVALID", "RECOVERY_LATCH,PLAN_INVALID");

const WHO_CASES: [string, States, boolean][] = [
  ["ECCO set to start (unattended ready)", inputs("on", "on", "UNATTENDED_READY", "on"), true],
  ["ECCO set to start (attended night)", inputs("on", "off", "ATTENDED_READY", "on"), true],
  ["ECCO set to start (the evening before an unattended night)", EVE_UNATTENDED, true],
  ["ECCO set to start (the evening before the attended night)", EVE_ATTENDED, true],
  ["needs you (only the session is missing)", EVE_SESSION, true],
  ["needs you (nightly start off)", inputs("on", "on", "UNATTENDED_READY", "off"), true],
  ["automation off", inputs("off", "on", "UNATTENDED_READY", "on"), true],
  ["not ready (a real fault)", EVE_FAULT, true],
  ["readiness without its blocker lists", inputs("on", "on", "NOT_READY", "on"), true],
  ["a switch cannot be read", inputs("unavailable", "on", "UNATTENDED_READY", "on"), true],
  ["settings disagree", inputs("on", "off", "UNATTENDED_READY", "on"), true],
  ["keys not set up", {}, false],
];

test("Tonight and Tomorrow, every Gentle settings case: Production copy lint over both days and every layout; no entity id; the cheap-rate window is Gentle only when ECCO is set to start it", () => {
  for (const [name, over, withKeys] of WHO_CASES) {
    for (const at of [NOW, EARLY]) {
      const states = rich(baseStates(at, over));
      for (const [vname, v] of VARIANTS) {
        const cfg = withKeys ? gcfg(v) : config(v);
        const r = render(model(states, cfg, at), cfg);
        for (const node of r.nodes) {
          assert.deepEqual(productionViolations(node), [], `${name} / ${vname}: "${node}"`);
          assert.ok(node.length <= 200, `${name} / ${vname}: too long: ${node}`);
          assert.ok(!/undefined|NaN|\[object|\{[a-zA-Z]+\}/.test(node), `${name} / ${vname}: unfilled value in "${node}"`);
        }
        assert.ok(!/\b(?:sensor|binary_sensor|input_[a-z]+|switch|button|script|automation)\.[a-z0-9_]{3,}/.test(r.markup), `${name} / ${vname}: an entity id reached the markup`);
        assert.ok(!/<button|<input|<select|role="button"/.test(r.markup), `${name} / ${vname}: no control`);
        if (vname === "both, flat") {
          const gentleWord = /Gentle window opens|Gentle window opened|ECCO starts it, window|ECCO starts it with you there/.test(r.text);
          const promised = name.startsWith("ECCO set to start");
          assert.equal(gentleWord, promised, `${name}: a Gentle window is named exactly when ECCO is set to start it`);
          if (!promised) assert.ok(r.text.includes("Cheap-rate window"), name);
        }
      }
    }
  }
});

const strings = (v: unknown): string[] => {
  const all: string[] = [];
  const walk = (x: unknown): void => {
    if (typeof x === "string") all.push(x);
    else if (x && typeof x === "object") Object.values(x as Record<string, unknown>).forEach(walk);
  };
  walk(v);
  return all;
};

test("every new Gentle string, including the ones no scenario above prints, passes the Production lint, is plain ASCII and fits in 200 characters", () => {
  assert.deepEqual(lintCopy(COPY.plan.who, "COPY.plan.who"), []);
  assert.deepEqual(lintCopy([COPY.plan.cheapWindowOpens, COPY.plan.cheapWindowCloses, COPY.plan.cheapWindowClosesDetail, COPY.plan.tagNeedsYou]), []);
  const all = strings([COPY.plan.who, COPY.plan.cheapWindowOpens, COPY.plan.cheapWindowCloses, COPY.plan.cheapWindowClosesDetail, COPY.plan.tagNeedsYou]);
  assert.ok(all.length >= 24, `walked ${all.length} strings`);
  for (const text of all) {
    assert.ok(text.length <= 200, text);
    assert.ok(/^[\x20-\x7e]*$/.test(text), `not plain ASCII: ${text}`);
  }
});

test("every new solar string, including the ones no scenario above prints, passes the Production lint, is plain ASCII and fits in 200 characters", () => {
  const list = [COPY.tiles.solarForecast, COPY.plan.sunCaption, COPY.dock.solarUncorrected, COPY.state.planned.partSolarUncorrected, COPY.tiles.why.withheld, COPY.tiles.why.otherDay];
  assert.deepEqual(lintCopy(list, "solar copy"), []);
  const all = strings(list);
  assert.ok(all.length >= 14, `walked ${all.length} strings`);
  for (const text of all) {
    assert.ok(text.length <= 200, text);
    assert.ok(/^[\x20-\x7e]*$/.test(text), `not plain ASCII: ${text}`);
  }
});

test("Tonight and Tomorrow, rendered: the three answers in plain words, with the dotted bar and the tag only for 'needs you'", () => {
  const show = (over: States, at = NOW, view = "tomorrow") => {
    const cfg = gcfg({ view });
    return render(model(rich(baseStates(at, over)), cfg, at), cfg);
  };
  const ecco = show(inputs("on", "on", "UNATTENDED_READY", "on"));
  assert.ok(ecco.text.includes("Gentle window opens"));
  assert.ok(ecco.text.includes("ECCO is set to start Gentle and charge to 80 %, if it is still ready then. ECCO chooses the current."));
  assert.ok(ecco.text.includes("ECCO starts it, window 00:30 to 05:30"));
  assert.ok(!ecco.text.includes("Needs you"));
  const off = show(inputs("off", "on", "UNATTENDED_READY", "on"));
  assert.ok(off.text.includes("Cheap-rate window opens"));
  assert.ok(off.text.includes("Gentle automation is off, so ECCO will not start Gentle. The inverter charges by itself on its own schedule."));
  assert.ok(off.text.includes("Not planned: Gentle automation is off"));
  assert.ok(!/ecco-seg--suggested/.test(off.markup));
  assert.ok(!off.text.includes("Gentle window opens"));
  const you = show(EVE_SESSION);
  assert.ok(you.text.includes("Needs you"));
  assert.ok(you.text.includes("ECCO starts Gentle only if your commissioning session is switched on when the window opens."));
  assert.ok(you.text.includes("needs your commissioning session on, window 00:30 to 05:30"));
  assert.match(you.markup, /ecco-timeline__seg ecco-a-gentle ecco-timeline__seg--planned ecco-seg--suggested/);
  // the evening before every ordinary night: ECCO checks at the opening, worded as a check and never as a certainty
  const pending = show(EVE_UNATTENDED);
  assert.ok(pending.text.includes("Gentle window opens"));
  assert.ok(pending.text.includes("ECCO checks when the window opens, and starts Gentle to 80 % only if it is ready then. ECCO chooses the current."));
  assert.ok(pending.text.includes("ECCO checks when it opens, window 00:30 to 05:30"));
  assert.ok(!pending.text.includes("ECCO starts it, window"), "no certainty before the window");
  assert.ok(!pending.text.includes("Gentle will use"));
  assert.ok(!pending.text.includes("Not planned"), "not a not-ready statement: only the window is missing");
  const attended = show(EVE_ATTENDED);
  assert.ok(attended.text.includes("ECCO checks when the window opens, and starts Gentle to 80 % only if it is ready and your commissioning session is on. ECCO chooses the current."));
  // a real fault is said as not ready now, with the check at the opening, and not as a charge that will happen
  const fault = show(EVE_FAULT);
  assert.ok(fault.text.includes("Gentle is not ready now. ECCO checks again when the window opens, and starts it only if it is ready then."));
  assert.ok(fault.text.includes("Not planned: Gentle is not ready now"));
  assert.ok(!fault.text.includes("Gentle window opens"));
  // Today, before the window opens, on the same evening shape
  const todayPending = show(EVE_UNATTENDED, EARLY, "today");
  assert.ok(todayPending.text.includes("Today: Gentle window opens at 00:30."));
  assert.ok(todayPending.text.includes("ECCO checks when the window opens and starts Gentle only if it is ready then."));
  const unknown = show(inputs("unavailable", "on", "UNATTENDED_READY", "on"));
  assert.ok(unknown.text.includes("Whether ECCO will start Gentle cannot be told right now."));
  assert.ok(unknown.text.includes("Not known: Gentle's settings cannot be read"));
  // Today, before the window opens, in the same words
  const today = show(inputs("off", "on", "UNATTENDED_READY", "on"), EARLY, "today");
  assert.ok(today.text.includes("Today: Cheap-rate window opens at 00:30."));
});

test("Tomorrow's solar, rendered: one figure on the sentence, the tile and the chip; not corrected is said in words wherever the weather services' figure is printed", () => {
  const cfg = gcfg({ view: "both" });
  const corrected = render(model(rich(baseStates(NOW, inputs("on", "on", "UNATTENDED_READY", "on"))), cfg), cfg);
  assert.ok(corrected.text.includes("Expected: grid import 3.8 kWh, solar 9.8 kWh."));
  assert.ok(corrected.text.includes("ECCO's corrected figure. Likely 6.1 to 12.4 kWh. Weather services say 4.4 kWh. Confidence: Low."));
  const blocked = render(model(rich(withAttr(baseStates(NOW, inputs("on", "on", "UNATTENDED_READY", "on")), PV, { status: "BLOCKED" })), cfg), cfg);
  assert.ok(blocked.text.includes("solar 4.4 kWh (weather services, not corrected)"));
  assert.ok(blocked.text.includes("Weather services' figure, not corrected by ECCO. ECCO Intelligence has this figure blocked."));
  assert.ok(!blocked.text.includes("9.8"), "no corrected figure is printed anywhere when the item is blocked");
  const dockCfg = gcfg({ view: "tomorrow-dock", link: "/dashboard-production/intelligence" });
  const dock = render(model(rich(withAttr(baseStates(NOW, inputs("on", "on", "UNATTENDED_READY", "on")), PV, { status: "BLOCKED" })), dockCfg), dockCfg);
  assert.ok(dock.text.includes("Solar forecast 4.4 kWh, not corrected"));
  for (const r of [corrected, blocked, dock]) for (const node of r.nodes) assert.deepEqual(productionViolations(node), [], node);
});

// ---- Geek ------------------------------------------------------------------------------------------------------------------------------------

test("Geek mode adds the technical words, the reason codes and the entity ids; Production prints none of them", () => {
  const states = rich(withAttr(baseStates(NOW), "sensor.ecco_intel_charge_target", { reason_codes: ["TARGET", "SHORTFALL", "NEW_CODE_X"] }));
  const geek = render(model(states, config({ mode: "geek", view: "both" })), config({ mode: "geek", view: "both" }));
  assert.ok(geek.text.includes(GEEK.banner));
  assert.ok(geek.text.includes(GEEK.codes));
  assert.ok(geek.text.includes("SHORTFALL"));
  assert.ok(geek.text.includes(`NEW_CODE_X (charge target, ${GEEK.unknownCode})`));
  assert.ok(geek.text.includes("sensor.ecco_intel_status"));
  assert.ok(geek.text.includes(ENTITIES.solar_tomorrow));
  assert.match(geek.markup, /<section class="ecco-geek"/);
  const prod = render(model(states, config({ view: "both" })), config({ view: "both" }));
  for (const word of ["SHADOW", "SHORTFALL", "sensor.", "Reason codes"]) assert.ok(!prod.text.includes(word), `Production prints ${word}`);
  assert.ok(prod.text.includes("(NEW_CODE_X)"), "an unknown code is printed on Production, once, in the honest fallback sentence");
  assert.ok(prod.text.includes("Advice only"), "Production says Advice only where Geek says SHADOW");
  assert.ok(!prod.text.includes("SHADOW"));
});

test("UI3 (render-rig finding): every confidence meter has an accessible name besides its value text", () => {
  const m = model(rich(baseStates(NOW)));
  const r = render(m, config({ view: "both" }));
  assert.equal((r.markup.match(/role="meter" aria-label="Confidence"/g) ?? []).length, 2);
});
