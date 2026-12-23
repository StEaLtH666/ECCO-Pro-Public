// UI5 lane C (owner items 5 and 8): the Settings view says what is in use and folds the manual pair as "not in use" (decision D7); the Gentle page hides nothing in the off state; the Gentle
// settings sit in two columns on a wide card; the button to the slot editor reads the page and writes nothing.
import { test, before } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { GENTLE_IDS } from "../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import { findDeep, showSlotEditor } from "../src/findSlotEditor.ts";
import type { NodeLike } from "../src/findSlotEditor.ts";
import { DEV, IDS, NOW, TZ, autoInputs, base, charging, local, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";
import { flatten, handlerFor, handlersOf, loadCardClass, textOf } from "./support/loadCard.ts";
import type { CardClass } from "./support/loadCard.ts";
import { violations } from "./support/lint.ts";

let Card: CardClass;
before(async () => {
  Card = await loadCardClass();
});

const D19 = Date.parse("2026-12-19T07:55:00Z");
function mount(states: States, cfg: Record<string, unknown> = {}, now = D19) {
  const card = new Card();
  const calls: { domain: string; service: string; data: unknown }[] = [];
  card.now = () => now;
  card.setConfig({ type: "custom:ecco-charging-card", view: "gentle", device: DEV, plan: { reserve: "input_number.ecco_minimum_reserve_soc", battery_soc: IDS.battery_soc }, ...cfg });
  card.hass = { states, config: { time_zone: TZ }, themes: { darkMode: true }, callService: (domain: string, service: string, data: unknown) => { calls.push({ domain, service, data }); return Promise.resolve(); } };
  return { card, calls, markup: () => flatten(card.render()), tpl: () => card.render() };
}

/** The live picture of 19 Dec ~08:00 (see inUse.test.ts): Gentle off, slot 1 the plan, the manual pair the seed. */
function liveOff(): States {
  const s = patch(base(), {
    [IDS.automation_enabled]: "off",
    [IDS.readiness]: "NOT_READY",
    [IDS.readiness_blockers]: "AUTOMATION_DISABLED,PLAN_INVALID,LEGACY_NOT_RETIRED,OWNER_NOT_PRESENT",
    [IDS.window_start]: "unavailable",
    [IDS.window_end]: "unavailable",
    [IDS.target_effective]: "unavailable",
    [IDS.target_configured]: "unavailable",
    [IDS.auto_inputs]: "BAD;WINDOW_UNDERIVABLE;no grid-charge slot",
    [IDS.auto_status]: "Idle (Gentle automation is off).",
    [IDS.mode]: "Manual",
    [IDS.request_current]: "185",
    [IDS.battery_soc]: "94",
    [IDS.battery_power]: "0",
    [IDS.battery_current]: "0",
    [IDS.telemetry_updated]: local(D19 - 10_000),
    [IDS.grid_charge_current]: "185",
    [IDS.battery_capacity]: "20",
    [IDS.start_headroom]: "185",
    [GENTLE_IDS.target_soc]: "0",
    [GENTLE_IDS.finish_time]: "07:00:00",
    [GENTLE_IDS.manual_current]: "185",
  });
  const rows = [["00:30", 100, "Grid"], ["05:30", 20, "None"], ["12:00", 0, "None"], ["16:00", 20, "None"], ["19:00", 20, "None"], ["22:00", 20, "None"]] as const;
  rows.forEach(([t, soc, c], i) => {
    s[`sensor.${DEV}_ecco_timezone${i + 1}_time`] = { state: t };
    s[`sensor.${DEV}_ecco_timezone${i + 1}_soc`] = { state: String(soc) };
    s[`sensor.${DEV}_ecco_timezone${i + 1}_charge`] = { state: c };
  });
  return s;
}

test("the Gentle page in the off state hides nothing: the window, what it charges to, the level, the current limit, the room, the cost tile and why, with the words of what is in use", () => {
  const m = mount(liveOff());
  const html = m.markup();
  const text = textOf(html);
  assert.match(text, /Gentle Charging is off\./);
  for (const label of ["In use now", "Inverter schedule \\(slot 1\\)", "In control", "Charging window", "Charges to", "Battery level now", "Requested current", "Actual current", "Expected finish", "Room for charging", "Why this rate"]) {
    assert.match(text, new RegExp(label), label);
  }
  assert.match(text, /00:30 to 05:30 Setting From inverter slot 1\. Opens in 16 h 35 min\./);
  assert.match(text, /Charges to 100 % Setting/);
  assert.match(text, /Requested current None ECCO is not asking for a current\. The inverter charges on its own schedule in any time slot that has grid charging ticked, up to its limit of 185 A\./);
  assert.match(text, /Why this rate ECCO is not choosing a rate\./);
  assert.match(text, /Cost of tonight/);
  assert.match(html, /data-fig="cost"/);
  assert.match(text, /To switch on automatic charging you need: Gentle automation switched on a charging window that is open now or opens within 12 hours/);
  // the page says nothing of a plan ECCO has: the figures carry no invented number
  assert.doesNotMatch(text, /ECCO is asking for/);
  assert.doesNotMatch(html, /NaN|undefined|\[object/);
});

test("the Gentle page in the planned and charging states carries the same block, with actual beside requested", () => {
  const planned = textOf(mount(base(), {}, NOW).markup());
  assert.match(planned, /In use now Gentle Charging/);
  assert.match(planned, /Requested current 60 A Setting Chosen by ECCO \(Auto\)\./);
  const run = textOf(mount(charging({ [IDS.battery_current]: "-58" }), {}, NOW).markup());
  assert.match(run, /Requested current 60 A/);
  assert.match(run, /Actual current 58 A Measured/);
});

test("the Settings view: In use now first (control, window, charges to, requested), then the Gentle controls and your manual settings (not in use) in two columns", () => {
  const m = mount(liveOff(), { view: "settings" });
  const html = m.markup();
  const text = textOf(html);
  assert.match(text, /Gentle Charging settings In use now Inverter schedule \(slot 1\)/);
  assert.match(text, /In control The inverter's own schedule\. Gentle Charging is off\./);
  assert.match(text, /Charging window 00:30 to 05:30/);
  assert.match(text, /Charges to 100 %/);
  assert.match(text, /Requested current None/);
  // only the four rows of Settings, not the Gentle page's other rows
  assert.doesNotMatch(text, /Room for charging|Actual current|Battery level now/);
  assert.match(html, /data-settings-grid/);
  assert.match(html, /data-settings-col="gentle"/);
  assert.match(html, /data-settings-col="manual"/);
  assert.match(text, /Gentle Charging controls Mode/);
  // the manual pair is a closed fold named as not in use, with its one-line summary and the reason it differs
  assert.match(html, /<details class="ecco-details ecco-manual" data-manual-fold data-manual-in-use="0"\s*>/);
  assert.match(text, /Your manual settings \(not in use\)/);
  assert.match(text, /Target not set\. Finish by 07:00 \(not used until a target is set\)\./);
  assert.match(text, /Manual settings are a spare\. ECCO uses them only when the inverter has no charging slot that applies\. Today the inverter slot applies, so they are ignored\./);
  assert.match(text, /Other pages show 100 % because the inverter slot \(slot 1\) is in use\. The manual target below \(not set\) is a spare that is not in use\./);
  // the old words are gone
  assert.doesNotMatch(text, /fallback/i);
  assert.match(text, /These settings never start a charge\./);
});

test("the manual fold opens by itself only when the manual pair IS in use; a manual 0 is kept in the field as 0", () => {
  const closed = mount(liveOff(), { view: "settings" }).markup();
  assert.doesNotMatch(closed, /data-manual-fold[^>]*\sopen/);
  // the same card with the law reading the manual pair (no inverter slot applies): open, titled in use
  const noSlots = patch(base(), {
    [IDS.mode]: "Manual",
    [IDS.window_start]: "unavailable",
    [IDS.window_end]: "unavailable",
    [IDS.target_effective]: "unavailable",
    [IDS.target_configured]: "unavailable",
    [IDS.auto_inputs]: autoInputs({ src: "manual", tgt: 90 }),
    ...Object.fromEntries([1, 2, 3, 4, 5, 6].map((n) => [`sensor.${DEV}_ecco_timezone${n}_charge`, "None"])),
  });
  const inUse = mount(noSlots, { view: "settings" }, NOW).markup();
  assert.match(inUse, /data-manual-in-use="1"\s+open/);
  assert.match(textOf(inUse), /Your manual settings \(in use\)/);
  // 0 stays 0 in the field (the null check, not a falsy check)
  const zero = mount(liveOff(), { view: "settings" });
  assert.ok(handlersOf(zero.tpl()).find((h) => h.tag.includes('data-input="target"')), "the target field is still there, in the fold");
  assert.equal(zero.card.cardModel?.hero.inUse && (zero.card.cardModel as unknown as { settings: { targetSoc: number } }).settings.targetSoc, 0);
});

test("the four helper writes are unchanged by the fold: the same four, through the same allow-list", () => {
  const m = mount(liveOff(), { view: "settings" });
  const tpl = m.tpl();
  handlersOf(tpl).filter((h) => h.attr === "@click" && h.tag.includes("data-mode"))[1]?.fn(); // Auto
  assert.deepEqual(m.calls[0], { domain: "input_select", service: "select_option", data: { entity_id: GENTLE_IDS.mode, option: "Auto" } });
  const change = handlersOf(tpl).filter((h) => h.attr === "@change");
  change.find((h) => h.tag.includes('data-input="target"'))?.fn({ target: { value: "0" } });
  assert.deepEqual(m.calls[1], { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.target_soc, value: 0 } });
  change.find((h) => h.tag.includes('data-input="finish"'))?.fn({ target: { value: "05:30" } });
  assert.deepEqual(m.calls[2], { domain: "input_datetime", service: "set_datetime", data: { entity_id: GENTLE_IDS.finish_time, time: "05:30:00" } });
  change.find((h) => h.tag.includes('data-input="current"'))?.fn({ target: { value: "120" } });
  assert.deepEqual(m.calls[3], { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.manual_current, value: 120 } });
  assert.equal(m.calls.length, 4);
  assert.equal(m.card.dropped.length, 0);
});

test("'See the inverter schedule' scrolls the slot editor into view or opens the settings page: it reads the page and writes nothing", () => {
  const m = mount(liveOff(), { view: "settings", settings_path: "/ecco-settings" });
  const link = handlerFor(m.tpl(), "data-schedule-link");
  assert.ok(link, "the button is there");
  const nav: string[] = [];
  const g = globalThis as Record<string, unknown>;
  const oldHistory = g.history;
  const oldDoc = g.document;
  g.history = { pushState: (_a: unknown, _b: unknown, url: string) => nav.push(url) };
  (g.window as Record<string, unknown>).dispatchEvent = () => true;
  try {
    // not on this page: it opens the settings page
    g.document = { localName: "#document", children: [] };
    link?.fn();
    assert.deepEqual(nav, ["/ecco-settings"]);
    // on this page, inside a shadow tree: it scrolls and goes nowhere
    const scrolled: unknown[] = [];
    const card: NodeLike = { localName: "ecco-tou-settings-card", scrollIntoView: (o) => scrolled.push(o) };
    g.document = { localName: "#document", children: [{ localName: "home-assistant", shadowRoot: { children: [{ localName: "hui-card", shadowRoot: { children: [card] } }] } }] };
    link?.fn();
    assert.equal(scrolled.length, 1);
    assert.deepEqual(nav, ["/ecco-settings"]);
  } finally {
    g.history = oldHistory;
    g.document = oldDoc;
  }
  assert.equal(m.calls.length, 0, "no service call of any kind");
});

test("findDeep looks through open shadow roots, is bounded, and finds nothing in an empty page", () => {
  const leaf: NodeLike = { localName: "ecco-tou-settings-card", scrollIntoView: () => undefined };
  const root: NodeLike = { localName: "a", children: [{ localName: "b", shadowRoot: { children: [{ localName: "c", children: [leaf] }] } }] };
  assert.equal(findDeep(root, "ecco-tou-settings-card"), leaf);
  assert.equal(findDeep(root, "nope"), null);
  assert.equal(findDeep(null, "x"), null);
  assert.equal(findDeep(root, "ecco-tou-settings-card", 2), null, "gives up after maxNodes");
  assert.equal(showSlotEditor({ localName: "a", children: [{ localName: "ecco-tou-settings-card" }] }), false, "an element that cannot scroll is not 'shown'");
});

test("the settings layout is two columns only on a wide card, scoped to the settings view", () => {
  const css = readFileSync(resolve(import.meta.dirname, "..", "src", "ecco-charging-card.ts"), "utf8");
  assert.match(css, /@container \(min-width: 640px\) \{ \[data-view="settings"\] \.settings-grid \{ grid-template-columns: repeat\(2, minmax\(0, 1fr\)\); \} \}/);
  assert.match(css, /\[data-view="settings"\] \.settings-grid \{ display: grid; grid-template-columns: minmax\(0, 1fr\);/);
});

test("every text of the in-use block and the settings view is Production text (no forbidden word, plain, short)", () => {
  for (const view of ["gentle", "settings", "full"]) {
    const html = mount(liveOff(), { view }).markup();
    const nodes = html.replace(/<style[\s\S]*?<\/style>/g, "<").replace(/<symbol[\s\S]*?<\/symbol>/g, "<").split(/<[^>]*>/).map((t) => t.replace(/\s+/g, " ").trim()).filter((t) => t !== "" && t !== "[fn]");
    for (const t of nodes) {
      if (/^[~0-9.:%\sA-Za-z-]{0,3}$/.test(t)) continue;
      assert.deepEqual(violations(t), [], `${view}: "${t}"`);
    }
  }
});
