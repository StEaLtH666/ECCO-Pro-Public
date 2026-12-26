import { test, before } from "node:test";
import assert from "node:assert/strict";
import { violations } from "./support/lint.ts";
import { GENTLE_IDS, gentleTargetCall } from "../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import { PLAN_CONTROL_IDS } from "../../ecco-energy-actions-card/src/plan/planActions.ts";
import { HERO_STATES, freePowerPowerNote, masterHead } from "../src/model/gentleHero.ts";
import type { HeroModel } from "../src/model/gentleHero.ts";
import type { SlotState, SlotStatus } from "../src/slot.ts";
import { COPY } from "../src/copy.ts";
import { FP, FP_SCHEDULE, idleStates } from "../../ecco-session-kit/test/support/fixtures.ts";
import { DEV, IDS, MIN, NOW, TZ, autoInputs, base, charging, helpers, local, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";
import { STATE_FIXTURES } from "./support/states.ts";
import { flatten, handlerFor, handlersOf, loadCardClass, textOf } from "./support/loadCard.ts";
import type { CardClass, CardInstance } from "./support/loadCard.ts";

let Card: CardClass;
let KitCard: CardClass;
before(async () => {
  Card = await loadCardClass();
  KitCard = await loadCardClass("src/entry.ts"); // the card as the dashboard loads it: the session kit's slot plugged in
});

interface Mounted {
  card: CardInstance;
  calls: Array<{ domain: string; service: string; data: unknown }>;
  markup: () => string;
  tpl: () => unknown;
}

function mount(states: States, cfg: Record<string, unknown> = {}, hassExtra: Record<string, unknown> = {}): Mounted {
  const card = new Card();
  const calls: Mounted["calls"] = [];
  card.now = () => NOW;
  card.setConfig({ type: "custom:ecco-charging-card", view: "gentle", device: DEV, plan: { reserve: "input_number.ecco_minimum_reserve_soc", battery_soc: IDS.battery_soc }, ...cfg });
  card.hass = { states, config: { time_zone: TZ }, themes: { darkMode: true }, callService: (domain: string, service: string, data: unknown) => { calls.push({ domain, service, data }); return Promise.resolve(); }, ...hassExtra };
  return { card, calls, markup: () => flatten(card.render()), tpl: () => card.render() };
}

/** The text nodes of the markup, one by one (the 200 character rule is per string). */
function textNodes(markup: string): string[] {
  return markup
    .replace(/<style[\s\S]*?<\/style>/g, "<")
    .replace(/<symbol[\s\S]*?<\/symbol>/g, "<")
    .split(/<[^>]*>/)
    .map((t) => t.replace(/\s+/g, " ").trim())
    .filter((t) => t !== "" && t !== "[fn]");
}

const VIEWS = ["tonight", "gentle", "master", "settings", "full"] as const;

test("every state renders in every view, with its headline, and nothing Production forbids", () => {
  assert.equal(STATE_FIXTURES.length, HERO_STATES.length);
  for (const [state, make] of STATE_FIXTURES) {
    for (const view of VIEWS) {
      const m = mount(helpers(make()), { view, settings_path: "/ecco-settings", gentle_path: "/ecco-gentle" });
      const markup = m.markup();
      assert.ok(markup.length > 200, `${state} ${view}: empty`);
      const model = m.card.cardModel as unknown as { hero: { state: string; headline: string } };
      assert.equal(model.hero.state, state, `${state} ${view}`);
      if (view !== "settings" && view !== "master") assert.ok(textOf(markup).includes(model.hero.headline) || view === "tonight", `${state} ${view}: headline`);
      for (const t of textNodes(markup)) {
        if (/^[~0-9.:%\sA-Za-z-]{0,3}$/.test(t)) continue;
        assert.deepEqual(violations(t), [], `${state} ${view}: "${t}"`);
      }
      assert.doesNotMatch(markup, /\b(sensor|binary_sensor|input_[a-z]+|button|switch|script|number)\.[a-z0-9_]{3,}/, `${state} ${view}: an entity id on screen`);
      assert.doesNotMatch(markup, /ecco_clock|NaN|undefined|\[object/, `${state} ${view}`);
    }
  }
});

test("the gentle view of the charging night: the three large figures, the chips, the rail, the why box, the meter, the pointer", () => {
  const m = mount(charging());
  const html = m.markup();
  const text = textOf(html);
  assert.match(text, /Gentle Charging/);
  assert.match(text, /Charging: 57 % of 80 %\./);
  for (const label of ["Actual power", "Expected finish", "Target"]) assert.ok(text.includes(label), label);
  for (const kind of ["Measured", "Estimate", "Setting"]) assert.ok(text.includes(kind), kind);
  assert.match(text, /3\.0 kW/);
  assert.match(text, /03:22/);
  assert.match(html, /data-state="estimate"/);
  assert.match(text, /60 A, chosen by ECCO/);
  assert.match(text, /23 points to go, about 3\.5 kWh/);
  assert.match(text, /Window 00:30 to 05:30/);
  assert.match(text, /now 02:10/);
  assert.match(text, /03:22 est\./);
  assert.match(text, /aim 05:15/);
  assert.match(html, /ecco-win__ticks/);
  assert.match(text, /Charging at 60 A \(Auto\), on track to reach 80 % by 03:22\./);
  assert.match(text, /4\.4 kW of the 11 kW limit/);
  assert.match(text, /The limit is never raised\. If the house needs the power, ECCO lowers its own charging first\./);
  assert.match(text, /Stop it with STOP GRID CHARGING at the top of the page\./);
  assert.match(html, /class="ecco-gauge /);
  assert.match(html, /role="img" aria-label="Battery level 57 %, target 80 %"/);
  assert.match(text, /Cost of tonight Estimate Not available No verified tariff/);
  assert.equal((text.match(/STOP GRID CHARGING/g) ?? []).length, 1, "the card points at STOP GRID CHARGING once; it has no such button");
  assert.equal((html.match(/<button/g) ?? []).length, 0, "nothing to press while charging: Skip tonight is for the planned states");
});

test("there is no recovery, END, RESTORE, ACCEPT or STOP control in any state or view", () => {
  for (const [state, make] of STATE_FIXTURES) {
    for (const view of VIEWS) {
      const m = mount(helpers(make()), { view });
      const html = m.markup();
      const buttons = [...html.matchAll(/<button[^>]*>([\s\S]*?)<\/button>/g)].map((x) => textOf(x[1] ?? ""));
      for (const b of buttons) {
        assert.doesNotMatch(b, /\b(STOP GRID CHARGING|RESTORE|ACCEPT|RECOVERY|FORCE|ARM)\b/i, `${state} ${view}: button "${b}"`);
        assert.doesNotMatch(b, /\bEND\b/, `${state} ${view}: button "${b}"`);
      }
      const labels = [...html.matchAll(/aria-label="([^"]*)"/g)].map((x) => x[1] ?? "");
      for (const l of labels) assert.doesNotMatch(l, /STOP GRID|RESTORE|ACCEPT/, `${state} ${view}: ${l}`);
    }
  }
});

test("the safety states keep their words visible: stopped, fault and unknown say what to do and where", () => {
  const stopped = textOf(mount(STATE_FIXTURES.find((x) => x[0] === "stopped")?.[1]() as States).markup());
  assert.match(stopped, /ECCO stopped grid charging \(Recovery open: the Gentle restore did not finish\)\./);
  assert.match(stopped, /Check the inverter display: Grid ticks should be off\. Do not change settings\./);
  assert.match(stopped, /Geek dashboard, Recovery/);
  assert.match(stopped, /Not started: a recovery is open\. Clear it on the Geek dashboard first\./);
  const fault = textOf(mount(STATE_FIXTURES.find((x) => x[0] === "fault")?.[1]() as States).markup());
  assert.match(fault, /Grid charging may NOT have stopped\. At the inverter display untick Grid on every slot now\./);
  const unknown = textOf(mount(STATE_FIXTURES.find((x) => x[0] === "unknown")?.[1]() as States).markup());
  assert.match(unknown, /Gentle Charging cannot be read\. Nothing new will start; charging already running is watched by the dongle\./);
  assert.match(unknown, /Progress, power and finish time: not available \(never shown as 0\)\./);
});

test("the tonight view: ring, one headline figure, the compact rail, at most two sentences of why, the link", () => {
  const m = mount(charging(), { view: "tonight", gentle_path: "/ecco-gentle" });
  const html = m.markup();
  const text = textOf(html);
  assert.match(text, /Tonight's charge/);
  assert.match(text, /Charging to 80 %/);
  assert.match(html, /ecco-ring ecco-ring--target/);
  assert.match(text, /03:22/);
  assert.match(text, /Expected to reach 80 %\. Finish by 05:30\./);
  assert.doesNotMatch(html, /ecco-win__ticks/, "the compact rail has no ticks");
  assert.match(html, /ecco-win/);
  assert.match(text, /Open Gentle Charging/);
  assert.match(html, /href="\/ecco-gentle"/);
  const why = /data-why-short[^>]*>([^<]*)</.exec(html)?.[1] ?? "";
  assert.ok((why.match(/\.(\s|$)/g) ?? []).length <= 2, why);
  const planned = textOf(mount(base(), { view: "tonight" }).markup());
  assert.match(planned, /Charge to 80 % by 05:30/);
  assert.match(planned, /00:30 to 05:30/);
  assert.doesNotMatch(planned, /Open Gentle Charging/, "no path configured: no link, just no dead button");
});

test("the master view: a 76 px head with the one-line Gentle summary, and an empty Free Power slot until the session kit is plugged in", () => {
  const m = mount(base(), { view: "master" });
  const html = m.markup();
  assert.match(html, /ecco-master__head/);
  assert.match(textOf(html), /Charging No charging session is running\. Tonight 00:30 to 05:30, to 80 %, about 60 A, Auto\. Ready\./);
  assert.doesNotMatch(html, /data-master-body/, "closed while nothing runs");
  const open = mount(charging(), { view: "master" });
  assert.match(open.markup(), /data-master-body/, "opens by itself while Gentle runs");
  assert.match(open.markup(), /data-slot="free-power" data-slot-state="empty"/);
  const toggle = handlerFor(open.tpl(), "data-master-toggle");
  assert.ok(toggle);
  toggle?.fn();
  assert.doesNotMatch(open.markup(), /data-master-body/, "the owner's tap closes it");
});

test("the settings view: mode, current, target, finish time, the accepted ranges, the package's sentence", () => {
  const m = mount(base(), { view: "settings" });
  const text = textOf(m.markup());
  assert.match(text, /Gentle Charging settings/);
  assert.match(text, /Auto: ECCO chooses the current\. Manual: you choose it\./);
  assert.match(text, /chosen by ECCO \(read only\)/);
  assert.match(text, /5 A to 185 A, in steps of 5 A\./);
  assert.match(text, /0 % to 100 % \(0 means not set\)\./);
  assert.match(text, /These settings never start a charge\./);
  assert.match(text, /Status: Ready: will charge to 80 % by 05:30, about 60 A \(Auto\)\./);
  const manual = mount(patch(base(), { [IDS.mode]: "Manual" }), { view: "settings" });
  assert.match(manual.markup(), /data-input="current"/);
  assert.doesNotMatch(manual.markup(), /data-auto-current/);
  const unreadable = mount(patch(base(), { [IDS.mode]: "unavailable" }), { view: "settings" });
  assert.match(textOf(unreadable.markup()), /The mode cannot be read, so ECCO treats it as Manual\./);
  const missing = base();
  delete missing[GENTLE_IDS.mode];
  assert.match(textOf(mount(missing, { view: "settings" }).markup()), /Gentle charging status cannot be read\. Nothing new will start\./);
});

test("the settings view sends the four helper writes, and only those", () => {
  const m = mount(base(), { view: "settings" });
  const tpl = m.tpl();
  const click = handlersOf(tpl).filter((h) => h.attr === "@click" && h.tag.includes("data-mode"));
  assert.equal(click.length, 2);
  click[0]?.fn(); // Manual
  assert.deepEqual(m.calls[0], { domain: "input_select", service: "select_option", data: { entity_id: GENTLE_IDS.mode, option: "Manual" } });
  const change = handlersOf(tpl).filter((h) => h.attr === "@change");
  assert.ok(change.length >= 2);
  const target = change.find((h) => h.tag.includes('data-input="target"'));
  target?.fn({ target: { value: "90" } });
  assert.deepEqual(m.calls[1], { domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.target_soc, value: 90 } });
  target?.fn({ target: { value: "190" } });
  assert.equal(m.calls.length, 2, "an out-of-range target is dropped before it is sent");
  const finish = change.find((h) => h.tag.includes('data-input="finish"'));
  finish?.fn({ target: { value: "06:45" } });
  assert.deepEqual(m.calls[2], { domain: "input_datetime", service: "set_datetime", data: { entity_id: GENTLE_IDS.finish_time, time: "06:45:00" } });
  assert.equal(m.card.dropped.length, 0);
});

test("a call that is not allowed is dropped and counted; an allowed one is sent as it is", () => {
  const m = mount(base());
  const bad = { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_stop_grid_charging" } };
  assert.equal(m.card.send(bad), false);
  assert.equal(m.calls.length, 0);
  assert.deepEqual(m.card.dropped, [bad]);
  // the mode and the current are the settings view's alone
  assert.equal(m.card.send({ domain: "input_select", service: "select_option", data: { entity_id: GENTLE_IDS.mode, option: "Manual" } }), false);
  assert.equal(m.card.send(gentleTargetCall(85)), true);
  assert.deepEqual(m.calls, [{ domain: "input_number", service: "set_value", data: { entity_id: GENTLE_IDS.target_soc, value: 85 } }]);
  // without Home Assistant's callService nothing is sent and nothing throws
  const none = mount(base(), {}, { callService: undefined });
  assert.equal(none.card.send(gentleTargetCall(85)), false);
});

test("Skip tonight: the button sends the guarded override once, and the reason shows when it cannot", () => {
  const m = mount(helpers(base()));
  assert.match(textOf(m.markup()), /Skip tonight/);
  const h = handlerFor(m.tpl(), "data-skip");
  assert.ok(h);
  h?.fn();
  assert.equal(m.calls.length, 1);
  const c = m.calls[0] as { domain: string; service: string; data: { entity_id: string; variables: Record<string, unknown> } };
  assert.equal(c.domain, "script");
  assert.equal(c.data.entity_id, PLAN_CONTROL_IDS.start_script);
  assert.equal(c.data.variables["kind"], "skip_tonight");
  const blocked = mount(base());
  const html = blocked.markup();
  assert.match(html, /data-skip="blocked"[^>]*disabled/);
  assert.match(textOf(html), /Skip tonight is not available: the plan helpers are not installed\./);
  handlerFor(blocked.tpl(), "data-skip")?.fn();
  assert.equal(blocked.calls.length, 0, "a blocked button sends nothing, even if it is clicked");
});

test("Change target with the inverter table as the source navigates; with the manual pair it opens a sheet that saves two writes", () => {
  const nav: string[] = [];
  const g = globalThis as Record<string, unknown>;
  const events: unknown[] = [];
  g.history = { pushState: (_a: unknown, _b: unknown, url: string) => nav.push(url) };
  (g.window as Record<string, unknown>).dispatchEvent = (e: unknown) => events.push(e);
  const tou = mount(base(), { settings_path: "/ecco-settings" });
  assert.match(textOf(tou.markup()), /See the inverter schedule/);
  handlerFor(tou.tpl(), 'data-change-target="navigate"')?.fn();
  assert.deepEqual(nav, ["/ecco-settings"]);
  assert.equal((events[0] as { type?: string }).type, "location-changed");
  // no path configured: the words only, no dead button
  assert.doesNotMatch(mount(base()).markup(), /data-change-target="navigate"/);
  assert.match(textOf(mount(base()).markup()), /See the inverter schedule/);
  // the manual pair
  const s = patch(base(), { [IDS.auto_inputs]: autoInputs({ src: "manual" }) });
  for (let n = 1; n <= 6; n += 1) s[`sensor.${DEV}_ecco_timezone${n}_charge`] = { state: "None" };
  const man = mount(s);
  assert.match(textOf(man.markup()), /Change target/);
  assert.doesNotMatch(man.markup(), /data-sheet/);
  handlerFor(man.tpl(), 'data-change-target="edit"')?.fn();
  const sheet = man.markup();
  assert.match(sheet, /data-sheet/);
  assert.match(textOf(sheet), /These are your manual settings\. They are used only when the inverter has no charging slot that applies\./);
  assert.match(textOf(sheet), /This edits your manual target and manual finish time, not the inverter table\./);
  assert.match(sheet, /\.value=|data-sheet-target/);
  // an invalid value shows the reason and sends nothing
  const t1 = man.tpl();
  handlerFor(t1, "data-sheet-target", "@input")?.fn({ target: { value: "250" } });
  handlerFor(t1, "data-sheet-save")?.fn();
  assert.equal(man.calls.length, 0);
  assert.match(textOf(man.markup()), /The target must be a whole number from 0 to 100\./);
  // a valid pair sends the two writes and closes the sheet
  const t2 = man.tpl();
  handlerFor(t2, "data-sheet-target", "@input")?.fn({ target: { value: "85" } });
  handlerFor(t2, "data-sheet-finish", "@input")?.fn({ target: { value: "06:15" } });
  handlerFor(man.tpl(), "data-sheet-save")?.fn();
  assert.deepEqual(man.calls.map((c) => c.data), [{ entity_id: GENTLE_IDS.target_soc, value: 85 }, { entity_id: GENTLE_IDS.finish_time, time: "06:15:00" }]);
  assert.doesNotMatch(man.markup(), /data-sheet/);
  delete g.history;
});

test("the card hands the shell its gauge model, and the shell may take the gauge off the dock", () => {
  const m = mount(charging());
  const gm = m.card.gaugeModel as { levelPct: number | null; targetPct: number | null } | null;
  assert.equal(gm, null, "no model before the first render");
  m.markup();
  const g = m.card.gaugeModel as { levelPct: number; targetPct: number; predictedPct: number; live: boolean };
  assert.equal(g.levelPct, 57.4);
  assert.equal(g.targetPct, 80);
  assert.equal(g.predictedPct, 80);
  assert.equal(g.live, true);
  const events: Array<{ type: string; detail: unknown }> = [];
  (m.card as unknown as { dispatchEvent: (e: unknown) => boolean }).dispatchEvent = (e) => {
    events.push(e as { type: string; detail: unknown });
    return true;
  };
  (m.card as unknown as { updated: (c: unknown) => void }).updated(new Map());
  (m.card as unknown as { updated: (c: unknown) => void }).updated(new Map());
  assert.equal(events.length, 1, "published once, again only when it changes");
  assert.equal(events[0]?.type, "ecco-gauge-model");
  const scene = mount(charging(), { gauge: "scene" });
  assert.doesNotMatch(scene.markup(), /class="ecco-gauge /, "the shell draws it on the plate");
  assert.match(textOf(scene.markup()), /Charging: 57 % of 80 %\./, "the number stays in the title");
});

test("the card never renders blank: a bad configuration, no Home Assistant yet, or an unknown zone say so", () => {
  const bad = new Card();
  bad.setConfig({ view: "gentle" });
  assert.match(flatten(bad.render()), /not set up correctly/);
  assert.match(textOf(flatten(bad.render())), /device name/);
  const waiting = new Card();
  waiting.setConfig({ device: DEV });
  assert.match(textOf(flatten(waiting.render())), /Waiting for Home Assistant\./);
  const zone = mount(base(), {}, { config: { time_zone: "Nowhere/Land" } });
  assert.match(textOf(zone.markup()), /time zone is not known/);
  const unset = new Card();
  assert.match(flatten(unset.render()), /Not configured\./);
});

test("the card re-renders only when a configured entity's state object changed (100 unrelated pushes: 0 renders)", () => {
  const m = mount(charging());
  let renders = 0;
  m.card.requestUpdate = () => {
    renders += 1;
  };
  const states = charging();
  m.card.hass = { states, config: { time_zone: TZ }, callService: () => Promise.resolve() };
  assert.equal(renders, 1, "the first push renders");
  for (let i = 0; i < 100; i += 1) {
    const next: States = { ...states, [`sensor.unrelated_${i}`]: { state: String(i) } };
    m.card.hass = { states: next, config: { time_zone: TZ }, callService: () => Promise.resolve() };
  }
  assert.equal(renders, 1, "unrelated pushes do not rebuild the card");
  m.card.hass = { states: { ...states, [IDS.battery_power]: { state: "-3100" } }, config: { time_zone: TZ }, callService: () => Promise.resolve() };
  assert.equal(renders, 2, "a configured entity that changed does");
});

test("the card's size and grid options", () => {
  const m = mount(base());
  const c = m.card as unknown as { getCardSize(): number; getGridOptions(): unknown };
  assert.equal(c.getCardSize(), 8);
  assert.deepEqual(c.getGridOptions(), { columns: "full", rows: "auto" });
  assert.equal((Card as unknown as { getStubConfig(): { device: string } }).getStubConfig().device, "ecco_clock_dongle");
});

// ---- the Free Power slot (phase 2: lane B's session kit plugs in here) -------------------------------------------------------------------

test("the slot: its panel is rendered inside the master, its calls pass only through the slot's own predicate, a fault in it does not break the card", () => {
  const m = mount(base(), { view: "master" });
  const seen: Array<{ nowMs: number; tz: string }> = [];
  m.card.freePowerSlot = {
    render: (ctx: { nowMs: number; tz: string; send: (c: unknown) => boolean }) => {
      seen.push({ nowMs: ctx.nowMs, tz: ctx.tz });
      return { strings: ['<div class="slot-panel" data-panel>', "</div>"], values: ["Free Power panel from the kit"] };
    },
    isCall: (c: { domain?: string }) => c.domain === "slot_test",
    wantsOpen: () => true,
  };
  const html = m.markup();
  assert.match(html, /data-slot="free-power" data-slot-state="provided"/);
  assert.match(html, /data-master-body/, "the slot asked for it to open");
  assert.match(textOf(html), /Free Power panel from the kit/);
  assert.deepEqual(seen[0], { nowMs: NOW, tz: TZ });
  // a call of the slot goes out only in master and full, and only because the slot says yes
  assert.equal(m.card.send({ domain: "slot_test", service: "go", data: { x: 1 } }), true);
  assert.equal(m.card.send({ domain: "button", service: "press", data: { entity_id: "button.x" } }), false);
  assert.equal(m.calls.length, 1);
  // the same call is dropped by the gentle view
  const g = mount(base(), { view: "gentle" });
  g.card.freePowerSlot = m.card.freePowerSlot;
  assert.equal(g.card.send({ domain: "slot_test", service: "go", data: {} }), false);
  // a slot that throws is treated as absent
  const bad = mount(base(), { view: "master" });
  bad.card.freePowerSlot = { render: () => { throw new Error("boom"); }, isCall: () => { throw new Error("boom"); }, wantsOpen: () => { throw new Error("boom"); } };
  const out = bad.markup();
  assert.match(out, /ecco-master__head/);
  assert.equal(bad.card.send({ domain: "slot_test", service: "go", data: {} }), false);
  // without a slot, the container is there and empty
  assert.match(mount(charging(), { view: "master" }).markup(), /data-slot-state="empty"><\/div>/);
});

test("the full view is the Gentle hero and then the master body in one flat card", () => {
  const html = mount(charging(), { view: "full" }).markup();
  assert.match(html, /<ha-card class="ecco-card ecco-scope/);
  assert.match(html, /data-view="full"/);
  assert.ok(html.indexOf("data-figures") < html.indexOf("data-master-body"), "the hero first");
  assert.match(textOf(html), /Free Power is running\.|No charging session is running\.|Charging: 57 % of 80 %\./);
  assert.match(html, /data-slot="free-power"/);
});

test("on a dock or scene surface the card draws a dock, not a card; flat draws ha-card", () => {
  assert.match(mount(base(), { surface: "dock" }).markup(), /<section class="ecco-dock ecco-scope/);
  assert.match(mount(base(), { surface: "scene" }).markup(), /<section class="ecco-dock ecco-scope/);
  assert.match(mount(base()).markup(), /<ha-card class="ecco-card ecco-scope/);
  assert.match(mount(charging(), { surface: "dock" }).markup(), /ecco-dock--live/);
  assert.doesNotMatch(mount(base(), { surface: "dock" }).markup(), /ecco-dock--live/, "idle things are the same shape, dim and still");
});

test("the tonight view offers Skip tonight and a Change target link in the planned states, and nothing to press while charging", () => {
  const nav: string[] = [];
  const g = globalThis as Record<string, unknown>;
  g.history = { pushState: (_a: unknown, _b: unknown, url: string) => nav.push(url) };
  const planned = mount(helpers(base()), { view: "tonight", settings_path: "/ecco-settings", gentle_path: "/ecco-gentle" });
  const html = planned.markup();
  assert.match(html, /data-skip="start"/);
  assert.match(html, /data-change-target="navigate"/);
  handlerFor(planned.tpl(), "data-skip")?.fn();
  assert.equal(planned.calls.length, 1);
  handlerFor(planned.tpl(), "data-change-target")?.fn();
  assert.deepEqual(nav, ["/ecco-settings"], "the inverter table is the source: Settings");
  const running = mount(charging(), { view: "tonight", settings_path: "/ecco-settings", gentle_path: "/ecco-gentle" });
  assert.doesNotMatch(running.markup(), /data-skip|data-change-target/);
  // the manual pair: the link goes to the Gentle screen, where the sheet is
  const s = patch(helpers(base()), { [IDS.auto_inputs]: autoInputs({ src: "manual" }) });
  for (let n = 1; n <= 6; n += 1) s[`sensor.${DEV}_ecco_timezone${n}_charge`] = { state: "None" };
  nav.length = 0;
  handlerFor(mount(s, { view: "tonight", settings_path: "/ecco-settings", gentle_path: "/ecco-gentle" }).tpl(), "data-change-target")?.fn();
  assert.deepEqual(nav, ["/ecco-gentle"]);
  delete g.history;
});

// ---- the master head and body say a running, scheduled or failed Free Power session (charging-card lane) --------------------------------------

type Put = Record<string, string | { state: string; attributes?: Record<string, unknown> } | null>;
const FP_CONFIG = { free_power: FP as unknown as Record<string, string>, schedule: FP_SCHEDULE as unknown as Record<string, string>, sources: { start_inhibit: IDS.start_inhibit } };
const ENDS = local(NOW + 60 * MIN); // the session ends in an hour: "2026-12-14 03:10:00"

/** The card's states with the kit's idle Free Power on top, then `over`. */
function fpWorld(over: Put = {}, gentle: States = base()): States {
  return patch({ ...gentle, ...(idleStates() as States) } as States, over);
}
const FP_RUNNING: Put = { [FP.active]: "on", [FP.write_enable]: "on", [FP.status]: "ACTIVE - VERIFIED OK", [FP.ends_at]: ENDS };
const FP_FAILED: Put = { [FP.write_enable]: "on", [FP.status]: "RECOVERY REQUIRED - saved snapshot found" };
// the arm switch cannot be read: the Free Power panel cannot say anything, but Gentle's own status strip does not read this switch (it reads the active flag, see the next test)
const FP_UNREADABLE: Put = { [FP.write_enable]: "unavailable" };
const FP_SCHEDULED: Put = { [FP_SCHEDULE.armed]: "on", [FP_SCHEDULE.start]: local(NOW + 150 * MIN) };
const GENTLE_OFF: Put = { [IDS.automation_enabled]: "off", [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "AUTOMATION_DISABLED" };

interface KitMount {
  card: CardInstance;
  calls: Array<{ domain: string; service: string; data: unknown }>;
  markup: () => string;
  text: () => string;
  tpl: () => unknown;
}
function mountKit(s: States, cfg: Record<string, unknown> = {}): KitMount {
  const card = new KitCard();
  const calls: KitMount["calls"] = [];
  card.now = () => NOW;
  card.setConfig({ type: "custom:ecco-charging-card", view: "master", device: DEV, plan: { reserve: "input_number.ecco_minimum_reserve_soc", battery_soc: IDS.battery_soc }, ...FP_CONFIG, ...cfg });
  card.hass = { states: s, config: { time_zone: TZ }, themes: { darkMode: true }, callService: (domain: string, service: string, data: unknown) => { calls.push({ domain, service, data }); return Promise.resolve(); } };
  const markup = () => flatten(card.render());
  return { card, calls, markup, text: () => textOf(markup()), tpl: () => card.render() };
}
const pillOf = (markup: string): string => (/data-pill="[^"]*">(?:<span class="ecco-pill__dot"><\/span>)?([^<]*)<\/span>/.exec(markup)?.[1] ?? "").trim();
const headlineOf = (markup: string): string => (/data-headline>([^<]*)<\/p>/.exec(markup)?.[1] ?? "").trim();
const headOwner = (markup: string): string => /data-head="([a-z_]+)"/.exec(markup)?.[1] ?? "";

test("running: the head shows the MEASURED power, the time left and the end time, the body keeps End and restore, and no number that was requested is shown", () => {
  const s = fpWorld({ ...FP_RUNNING, [FP.max_charge_power]: { state: "8000", attributes: { min: 500, max: 8000, step: 100 } }, [IDS.battery_power]: "-2900" });
  const m = mountKit(s);
  const html = m.markup();
  assert.equal(headOwner(html), "free_power");
  assert.equal(pillOf(html), "Running");
  assert.match(html, /data-pill="free_power_running"/, "the pill says whose state it is");
  assert.match(headlineOf(html), /^Free Power charging: 2\.9 kW, .+ left, ends 03:10\.$/);
  assert.match(html, /ecco-pill--live/, "a running session is live");
  assert.doesNotMatch(textOf(html), /8\.0 kW|\b8 kW|8000/, "the requested power is never shown as the power");
  assert.match(html, /data-master-body/, "it opens by itself while it runs");
  assert.match(m.text(), /Your original settings are saved and will be put back at the end\./);
  assert.match(html, /data-act="end"/, "End and restore is still in the body");
  assert.equal(m.calls.length, 0, "drawing sends nothing");
});

test("running with stale telemetry: the power is a dash, in the head and in words; a charge that is not measured says so", () => {
  const stale = mountKit(fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "-2900", [IDS.telemetry_updated]: local(NOW - 5 * MIN) }));
  const h = stale.markup();
  assert.match(headlineOf(h), /^Free Power charging: --, .+ left, ends 03:10\.$/);
  assert.match(textOf(h), new RegExp(COPY.master.freePowerPowerNotReporting.replace(/[.]/g, "\\.")));
  assert.equal(pillOf(h), "Running", "stale numbers do not hide that it runs");
  const none = mountKit(fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "0" }));
  assert.match(textOf(none.markup()), new RegExp(COPY.master.freePowerNoCharge.replace(/[.]/g, "\\.")));
  const good = mountKit(fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "-2900" }));
  assert.doesNotMatch(textOf(good.markup()), /not being reported|No charge is being measured/);
});

test("failed: a failed Free Power beats Standby, Ready and Not ready in the head; the words are in the body and no empty box is drawn", () => {
  for (const [name, gentle] of [["Standby", patch(base(), GENTLE_OFF)], ["Ready", base()], ["Not ready", patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PROFILE_NOT_VALID" })]] as const) {
    const m = mountKit(fpWorld(FP_FAILED, gentle));
    const html = m.markup();
    assert.equal(headOwner(html), "free_power", name);
    assert.equal(pillOf(html), "Needs you", name);
    assert.match(headlineOf(html), /^Free Power needs you\./, name);
    assert.match(html, /data-master-body/, `${name}: it opens by itself`);
    assert.match(m.text(), /New sessions are blocked\. If grid charging is still running, use STOP GRID CHARGING at the top\./, name);
    assert.doesNotMatch(html, /data-panel="free-power"/, `${name}: the kit's empty panel is not drawn`);
    assert.match(html, /data-slot-state="provided"><\/div>/, `${name}: the slot box is empty and hidden`);
    assert.equal(m.calls.length, 0);
    assert.equal(handlersOf(m.tpl()).length, 1, `${name}: nothing to press but the Open and Close tap`);
  }
});

test("failed while Gentle has a recovery of its own: Gentle keeps the head and the Free Power words follow in the body", () => {
  const m = mountKit(fpWorld(FP_FAILED, patch(base(), { [IDS.latch]: "on" })));
  const html = m.markup();
  assert.equal(headOwner(html), "gentle");
  assert.equal(pillOf(html), "Needs you");
  assert.match(html, /data-fp-status data-fp-state="needs_you"/);
  assert.match(m.text(), /Free Power needs you\. Your settings may not be back to normal/, "the Free Power headline is the first body line");
  assert.match(m.text(), /New sessions are blocked/);
});

test("unreadable: Free Power that cannot be read beats Standby and Not ready, never reads as idle, and never turns a true Ready into something else", () => {
  const off = mountKit(fpWorld(FP_UNREADABLE, patch(base(), GENTLE_OFF)));
  assert.equal(headOwner(off.markup()), "free_power");
  assert.equal(pillOf(off.markup()), "Unavailable");
  assert.equal(headlineOf(off.markup()), "Free Power cannot be read right now. Nothing will start.");
  assert.doesNotMatch(off.markup(), /data-panel="free-power"/, "no empty box");
  assert.match(off.text(), /Values show --, never 0\./);
  assert.equal(pillOf(mountKit(fpWorld(FP_UNREADABLE, patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PROFILE_NOT_VALID" }))).markup()), "Unavailable");
  // Gentle really would start tonight: its Ready is true and stays, and the body (which opens by itself) says Free Power cannot be read
  const ready = mountKit(fpWorld(FP_UNREADABLE));
  assert.equal(headOwner(ready.markup()), "gentle");
  assert.equal(pillOf(ready.markup()), "Ready");
  assert.match(ready.markup(), /data-master-body/);
  assert.match(ready.text(), /Free Power cannot be read right now\. Nothing will start\./);
});

test("unreadable active flag: the status strip's floor already makes Gentle's head say it, and the Free Power words follow in the body", () => {
  const m = mountKit(fpWorld({ [FP.active]: "unavailable" }, patch(base(), GENTLE_OFF)));
  const html = m.markup();
  assert.equal(pillOf(html), "Needs you", "never Standby while the flag cannot be read");
  assert.match(m.text(), /ECCO cannot read the Free Power flag, so it cannot say that all is clear\./);
  // CC-06: the flag itself is unreadable, so it is not known whether a session is running: the card says that, never Nothing will start, and points at the stop control
  assert.match(m.text(), /Free Power cannot be read right now, so it is not known whether it is on\./);
  assert.match(m.text(), /If it is on, its settings may still be changed\./);
  assert.match(m.text(), /If grid charging is still running, use STOP GRID CHARGING at the top\./);
  assert.doesNotMatch(m.text(), /Nothing will start|Nothing is charging|Standby|Values show/);
  assert.match(m.markup(), /data-fp-status data-fp-state="unknown"/);
  assert.doesNotMatch(m.markup(), /data-panel="free-power"/, "no empty box");
  assert.equal(m.calls.length, 0);
});

test("unreadable active flag with a Gentle that would otherwise be Ready: the pill never says Ready or Standby, and the body (which opens by itself) says it is not known whether Free Power is on", () => {
  const m = mountKit(fpWorld({ [FP.active]: "unavailable" }));
  const html = m.markup();
  assert.notEqual(pillOf(html), "Ready");
  assert.notEqual(pillOf(html), "Standby");
  assert.match(html, /data-master-body/);
  assert.match(m.text(), /Free Power cannot be read right now, so it is not known whether it is on\./);
  assert.match(m.text(), /use STOP GRID CHARGING at the top\./);
  assert.doesNotMatch(m.text(), /Nothing will start|Nothing is charging/);
  assert.equal(m.calls.length, 0);
});

test("scheduled: an armed Free Power schedule takes the head from Standby (pill Scheduled), not from a Gentle that is Ready; the schedule line stays in the body", () => {
  const off = mountKit(fpWorld(FP_SCHEDULED, patch(base(), GENTLE_OFF)));
  assert.equal(headOwner(off.markup()), "free_power");
  assert.equal(pillOf(off.markup()), "Scheduled");
  assert.match(headlineOf(off.markup()), /^Free Power starts .+: 5\.0 kW for 1 h/);
  const ready = mountKit(fpWorld(FP_SCHEDULED));
  assert.equal(headOwner(ready.markup()), "gentle");
  assert.equal(pillOf(ready.markup()), "Ready");
  assert.match(ready.text(), /Free Power starts .+: 5\.0 kW for 1 h/, "the schedule banner of the panel is in the body");
});

test("idle Free Power, and one whose start is merely held, never take the head: Gentle's head is exactly as before", () => {
  const calm = mountKit(fpWorld());
  assert.equal(headOwner(calm.markup()), "gentle");
  assert.equal(pillOf(calm.markup()), "Ready");
  assert.doesNotMatch(calm.markup(), /data-fp-status/);
  const held = mountKit(fpWorld({ [IDS.start_inhibit]: "SKIP_TONIGHT" }, patch(base(), GENTLE_OFF)));
  assert.equal(headOwner(held.markup()), "gentle");
  assert.doesNotMatch(held.markup(), /data-fp-status/, "a held start is said by the panel (Start is off: ...), not as a session");
});

test("starting or waiting for the inverter (flag off): the head names Free Power and says Held, and the panel's own notice says the rest once", () => {
  const m = mountKit(fpWorld({ [FP.operation_in_progress]: "on", [FP.status]: "STARTING - taking fresh inverter snapshot" }, patch(base(), GENTLE_OFF)));
  const html = m.markup();
  assert.equal(headOwner(html), "free_power");
  assert.equal(pillOf(html), "Held");
  assert.equal(headlineOf(html), "Free Power is starting or ending.");
  assert.match(html, /data-notice="held"/, "the panel's notice is in the body");
  assert.doesNotMatch(html, /data-fp-status/, "and the card adds nothing to it");
  assert.equal((m.text().match(/Waiting for the inverter \(busy\)\. ECCO retries by itself\./g) ?? []).length, 1, "said once");
});

test("the full view says the same in its master part: the Free Power headline and its words, with Gentle's hero above", () => {
  const m = mountKit(fpWorld(FP_FAILED, patch(base(), GENTLE_OFF)), { view: "full" });
  const html = m.markup();
  assert.match(html, /data-master-headline>Free Power needs you\./);
  assert.match(html, /data-fp-status data-fp-state="needs_you"/);
  assert.ok(html.indexOf("data-figures") < html.indexOf("data-master-body"), "the hero first");
  const run = mountKit(fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "-2900" }), { view: "full" });
  assert.match(run.markup(), /data-master-headline>Free Power charging: 2\.9 kW,/);
  assert.match(run.markup(), /data-act="end"/);
});

test("Gentle off: the head and the page say plainly that the inverter still charges, as far as that is true", () => {
  const off = patch(base(), GENTLE_OFF);
  const master = textOf(mount(off, { view: "master" }).markup());
  assert.match(master, /Gentle Charging is off\. The inverter still charges in any time slot that has grid charging ticked\./);
  const gentle = textOf(mount(off, { view: "gentle" }).markup());
  assert.match(gentle, /ECCO will not start a charge by itself\. \(Switch it on: Geek dashboard, Readiness\.\) The inverter still charges on its own schedule in any time slot that has grid charging ticked\./);
  assert.doesNotMatch(textOf(mount(base(), { view: "master" }).markup()), /still charges in any time slot/, "only while Gentle is off");
  const m = mount(off, { view: "master" });
  m.markup();
  assert.equal((m.card.cardModel as unknown as { hero: { summary: string } }).hero.summary, "Gentle Charging is off.", "the bare sentence of the hero is unchanged");
});

test("Gentle off: the head's line about the inverter is conditional (a slot with grid charging ticked), and a left-off cheap-rate tick makes the head a needs-a-look one instead", () => {
  const off = mount(patch(base(), GENTLE_OFF), { view: "master" });
  const master = textOf(off.markup());
  assert.equal((off.card.cardModel as unknown as { hero: { state: string } }).hero.state, "off");
  assert.match(master, /Gentle Charging is off\. The inverter still charges in any time slot that has grid charging ticked\./, "said only as far as it is true: no slot ticked, no charge");
  assert.doesNotMatch(master, /on its own schedule/, "no unconditional claim about tonight");
  // CC-07: the reason and the settings texts are conditional too: the inverter charges on its own schedule only in a time slot that has grid charging ticked
  const gentlePage = textOf(mount(patch(base(), GENTLE_OFF), { view: "gentle" }).markup());
  assert.match(gentlePage, /ECCO is not choosing a rate\. Gentle Charging is off, so the inverter charges on its own schedule in any time slot that has grid charging ticked[,.]/);
  assert.doesNotMatch(gentlePage, /on its own schedule(?! in any time slot that has grid charging ticked)/, "no unconditional claim anywhere on the Gentle page");
  // the strip's floor never lets the head be calmer than the strip: with the tick left off the state is needs-a-look and the off line is not shown at all
  const od = mount(patch(base(), { ...GENTLE_OFF, [IDS.baseline_tick_overdue]: "on" }), { view: "master" });
  const t = textOf(od.markup());
  assert.equal((od.card.cardModel as unknown as { hero: { state: string } }).hero.state, "needs_look");
  assert.doesNotMatch(t, /still charges in any time slot|on its own schedule/);
});

// ---- Free Power still on while it cannot be shown as running (review CC-01), an armed schedule whose start is held (CC-03) ----

const FP_DEFERRED_ON: Put = { [FP.active]: "on", [FP.write_enable]: "on", [FP.status]: "END DEFERRED - Modbus bus busy with another transaction; watchdog will retry" };
const FP_BUSY_ON: Put = { [FP.active]: "on", [FP.write_enable]: "on", [FP.operation_in_progress]: "on", [FP.status]: "RESTORING - writing the saved settings back" };
const FP_ARM_UNREADABLE_ON: Put = { [FP.active]: "on", [FP.write_enable]: "unavailable" };
const FP_ARMED_HELD: Put = { ...FP_SCHEDULED, [IDS.start_inhibit]: "PROFILE_NOT_VALID" };
const LATCH_ON: Put = { [IDS.latch]: "on" };
const NEVER_SAID_WHILE_ON = /Nothing is charging|Nothing will start|Standby|Not ready/;

test("restore waiting while Free Power's flag is on: the head says Free Power is still on, with the measured power or a dash, and never that nothing is charging", () => {
  for (const [name, gentle] of [["Standby", patch(base(), GENTLE_OFF)], ["Ready", base()]] as const) {
    const m = mountKit(fpWorld({ ...FP_DEFERRED_ON, [IDS.battery_power]: "-2900" }, gentle));
    const html = m.markup();
    assert.equal(headOwner(html), "free_power", name);
    assert.equal(pillOf(html), "Still on", name);
    assert.match(html, /data-pill="free_power_still_on"/, name);
    assert.equal(headlineOf(html), "Free Power is still on (charging power 2.9 kW). Its settings are waiting to be put back.", name);
    assert.match(html, /data-master-body/, `${name}: it opens by itself`);
    assert.match(m.text(), /Charging may carry on until your settings are back\./, `${name}: the body says what may still happen`);
    assert.match(html, /data-notice="held"/, `${name}: the panel's own notice stays`);
    assert.doesNotMatch(m.text(), NEVER_SAID_WHILE_ON, name);
    assert.equal(m.calls.length, 0);
  }
  const stale = mountKit(fpWorld({ ...FP_DEFERRED_ON, [IDS.battery_power]: "-2900", [IDS.telemetry_updated]: local(NOW - 5 * MIN) }, patch(base(), GENTLE_OFF)));
  assert.equal(headlineOf(stale.markup()), "Free Power is still on (charging power --). Its settings are waiting to be put back.", "old telemetry: a dash, never a number");
  // Gentle has a recovery of its own: Gentle keeps the head, and the Free Power words are in the body (never only in a closed head)
  const latch = mountKit(fpWorld(FP_DEFERRED_ON, patch(base(), LATCH_ON)));
  assert.equal(headOwner(latch.markup()), "gentle");
  assert.match(latch.markup(), /data-fp-status data-fp-state="held"/);
  assert.match(latch.text(), /Free Power is still on \(charging power .+\)\. Its settings are waiting to be put back\./);
});

test("busy while Free Power's flag is on, or its arm switch cannot be read while it is on: still on, never Nothing will start", () => {
  for (const [name, gentle] of [["Standby", patch(base(), GENTLE_OFF)], ["Ready", base()]] as const) {
    const busy = mountKit(fpWorld({ ...FP_BUSY_ON, [IDS.battery_power]: "-2900" }, gentle));
    assert.equal(pillOf(busy.markup()), "Still on", name);
    assert.equal(headlineOf(busy.markup()), "Free Power is on (charging power 2.9 kW). It is starting or ending.", name);
    assert.match(busy.text(), /Your original settings are put back at the end\./, name);
    const arm = mountKit(fpWorld({ ...FP_ARM_UNREADABLE_ON, [IDS.battery_power]: "-2900" }, gentle));
    const html = arm.markup();
    assert.equal(headOwner(html), "free_power", `${name}: even a Ready Gentle does not hide a Free Power that is on`);
    assert.equal(pillOf(html), "Still on", name);
    assert.equal(headlineOf(html), "Free Power is on (charging power 2.9 kW), but part of it cannot be read right now.", name);
    assert.doesNotMatch(html, /data-panel="free-power"/, `${name}: the kit's panel draws nothing here, so no empty box`);
    assert.match(arm.text(), /Its settings may still be changed\./, name);
    assert.match(arm.text(), /If grid charging is still running, use STOP GRID CHARGING at the top\./, name);
    assert.doesNotMatch(arm.text(), NEVER_SAID_WHILE_ON, name);
    assert.equal(arm.calls.length, 0);
  }
  // the flag off is a different story: the kit's own sentences stand, and a true Ready stays
  const off = mountKit(fpWorld(FP_UNREADABLE));
  assert.equal(headOwner(off.markup()), "gentle");
  assert.match(off.text(), /Free Power cannot be read right now\. Nothing will start\./);
});

test("an armed schedule whose start is held: the head names Free Power and says Held when Gentle is quiet; Gentle keeps a true Ready and its own skipped night", () => {
  const quiet = mountKit(fpWorld(FP_ARMED_HELD, patch(base(), GENTLE_OFF)));
  const html = quiet.markup();
  assert.equal((quiet.card.cardModel as unknown as { hero: { state: string } }).hero.state, "off", "Gentle is quiet");
  assert.equal(headOwner(html), "free_power");
  assert.equal(pillOf(html), "Held");
  assert.match(headlineOf(html), /^Free Power is armed for .+, but held: .+\.$/);
  assert.doesNotMatch(headlineOf(html), /Nothing/, "it names Free Power and the reason");
  assert.match(html, /data-master-body/, "it opens by itself");
  assert.match(html, /data-notice="held"/, "the panel's notice is in the body");
  assert.equal(quiet.calls.length, 0);
  const ready = mountKit(fpWorld(FP_SCHEDULED));
  assert.equal(headOwner(ready.markup()), "gentle", "a start that is not held leaves Gentle's Ready alone");
  // Skip tonight is Gentle's own held night (it weighs more): Gentle keeps the head and the panel's notice is in the body
  const skip = mountKit(fpWorld({ ...FP_SCHEDULED, [IDS.start_inhibit]: "SKIP_TONIGHT" }, patch(base(), GENTLE_OFF)));
  assert.equal(headOwner(skip.markup()), "gentle");
  assert.match(skip.markup(), /data-notice="held"/);
  // the same hold with no schedule armed is just a held start: it never takes the head (see the idle test above)
  const unarmed = mountKit(fpWorld({ [IDS.start_inhibit]: "PROFILE_NOT_VALID" }, patch(base(), GENTLE_OFF)));
  assert.equal(headOwner(unarmed.markup()), "gentle");
});

test("a running session beside a Gentle recovery with old telemetry: the headline and the no-charge note are in the body", () => {
  const m = mountKit(fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "-2900", [IDS.telemetry_updated]: local(NOW - 5 * MIN) }, patch(base(), LATCH_ON)));
  const html = m.markup();
  assert.equal(headOwner(html), "gentle", "Gentle's own recovery keeps the head");
  assert.match(html, /data-fp-status data-fp-state="running"/);
  assert.match(m.text(), /Free Power charging: --, .+ left, ends 03:10\./, "the Free Power headline is the first body line, with a dash for the power");
  assert.match(m.text(), new RegExp(COPY.master.freePowerPowerNotReporting.replace(/[.]/g, "\\.")), "and the note says the power is not reported");
  assert.match(html, /data-act="end"/, "End and restore is still in the body");
});

test("the full view carries the line under a running head too: no charge measured is said in data-master-sub", () => {
  const none = mountKit(fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "0" }), { view: "full" });
  const html = none.markup();
  assert.match(html, /data-master-headline>Free Power charging: /);
  assert.match(html, new RegExp(`data-master-sub>${COPY.master.freePowerNoCharge.replace(/[.]/g, "\\.")}<`));
  const good = mountKit(fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "-2900" }), { view: "full" });
  assert.doesNotMatch(good.markup(), /data-master-sub/, "a measured charge adds no line");
});

test("every Free Power state's words are Production text of at most 200 characters, and no entity id or code is on screen", () => {
  const worlds: Array<[string, States]> = [
    ["running", fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "-2900" })], ["running, stale", fpWorld({ ...FP_RUNNING, [IDS.telemetry_updated]: local(NOW - 5 * MIN) })],
    ["running, no charge", fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "0" })], ["failed", fpWorld(FP_FAILED)], ["unreadable", fpWorld(FP_UNREADABLE)], ["on flag unreadable", fpWorld({ [FP.active]: "unavailable" })],
    ["on flag unreadable, Gentle off", fpWorld({ [FP.active]: "unavailable" }, patch(base(), GENTLE_OFF))],
    ["scheduled", fpWorld(FP_SCHEDULED, patch(base(), GENTLE_OFF))], ["starting", fpWorld({ [FP.operation_in_progress]: "on", [FP.status]: "STARTING - taking fresh inverter snapshot" })],
    ["failed beside a Gentle recovery", fpWorld(FP_FAILED, patch(base(), { [IDS.latch]: "on" }))],
    ["restore waiting, flag on", fpWorld({ ...FP_DEFERRED_ON, [IDS.battery_power]: "-2900" }, patch(base(), GENTLE_OFF))], ["restore waiting, flag on, stale", fpWorld({ ...FP_DEFERRED_ON, [IDS.telemetry_updated]: local(NOW - 5 * MIN) })],
    ["busy, flag on", fpWorld(FP_BUSY_ON)], ["arm switch unreadable, flag on", fpWorld(FP_ARM_UNREADABLE_ON, patch(base(), GENTLE_OFF))], ["armed, start held", fpWorld(FP_ARMED_HELD, patch(base(), GENTLE_OFF))],
    ["restore waiting beside a Gentle recovery", fpWorld(FP_DEFERRED_ON, patch(base(), LATCH_ON))], ["running beside a Gentle recovery, stale", fpWorld({ ...FP_RUNNING, [IDS.telemetry_updated]: local(NOW - 5 * MIN) }, patch(base(), LATCH_ON))],
  ];
  for (const [name, s] of worlds) {
    for (const view of ["master", "full"] as const) {
      const markup = mountKit(s, { view }).markup();
      assert.ok(markup.length > 200, `${name} ${view}`);
      for (const text of textNodes(markup)) {
        if (/^[~0-9.:%\sA-Za-z-]{0,3}$/.test(text)) continue;
        assert.ok(text.length <= 200, `${name} ${view}: ${text.length} characters: "${text}"`);
        assert.deepEqual(violations(text), [], `${name} ${view}: "${text}"`);
      }
      assert.doesNotMatch(markup, /\b(sensor|binary_sensor|input_[a-z]+|button|switch|script|number)\.[a-z0-9_]{3,}/, `${name} ${view}: an entity id on screen`);
      assert.doesNotMatch(markup, /\bR_[A-Z_]{4,}|RECOVERY REQUIRED|VERIFIED OK/, `${name} ${view}: a firmware word on screen`);
    }
  }
});

test("drawing never makes or changes a call: no send, no service call, in any Free Power state and view, and the allow-list is the one it was", () => {
  const worlds: Array<[string, States]> = [
    ["idle", fpWorld()], ["running", fpWorld({ ...FP_RUNNING, [IDS.battery_power]: "-2900" })], ["failed", fpWorld(FP_FAILED)], ["unreadable", fpWorld(FP_UNREADABLE)], ["on flag unreadable", fpWorld({ [FP.active]: "unavailable" })],
    ["scheduled", fpWorld(FP_SCHEDULED)], ["starting", fpWorld({ [FP.operation_in_progress]: "on", [FP.status]: "STARTING - taking fresh inverter snapshot" })],
    ["restore waiting, flag on", fpWorld(FP_DEFERRED_ON)], ["busy, flag on", fpWorld(FP_BUSY_ON)], ["arm switch unreadable, flag on", fpWorld(FP_ARM_UNREADABLE_ON)], ["armed, start held", fpWorld(FP_ARMED_HELD, patch(base(), GENTLE_OFF))],
  ];
  for (const [name, s] of worlds) {
    for (const view of ["master", "full"] as const) {
      const m = mountKit(s, { view });
      let sends = 0;
      const send = m.card.send.bind(m.card);
      m.card.send = (c: unknown) => { sends += 1; return send(c); };
      m.markup();
      assert.equal(sends, 0, `${name} ${view}: render sends nothing`);
      assert.equal(m.calls.length, 0, `${name} ${view}: no service call`);
      assert.equal(m.card.dropped.length, 0, `${name} ${view}`);
    }
  }
  // the card still lets through only the kit's own calls, and drops anything else
  const m = mountKit(fpWorld());
  m.markup();
  assert.equal(m.card.send({ domain: "button", service: "press", data: { entity_id: `button.${DEV}_stop_grid_charging` } }), false);
  assert.equal(m.card.send({ domain: "button", service: "press", data: { entity_id: FP.end_restore } }), true, "End and restore is still the kit's own call");
  assert.equal(m.calls.length, 1);
});

test("a slot whose status throws is treated as absent: the head is Gentle's and the card does not break", () => {
  const m = mount(patch(base(), GENTLE_OFF), { view: "master" });
  m.card.freePowerSlot = { render: () => null, isCall: () => false, status: () => { throw new Error("boom"); } };
  const html = m.markup();
  assert.equal(pillOf(html), "Standby");
  assert.match(html, /ecco-master__head/);
});

// ---- the head table (pure) ----

const heroOf = (state: HeroModel["state"], pill = "x"): HeroModel =>
  ({ state, tone: "neutral", live: false, master: { headline: `gentle ${state}`, sub: "sub", pill, autoOpen: false } }) as unknown as HeroModel;
const slotOf = (state: SlotState, engaged = true, extra: Partial<SlotStatus> = {}): SlotStatus => ({ state, headline: `fp ${state}`, detail: ["d"], engaged, stillOn: false, armedHold: false, ...extra });
const winner = (hero: HeroModel["state"], slot: SlotStatus | null): string => masterHead(heroOf(hero), slot, 2900).source;

test("the head table: an idle or merely held Free Power never wins; a failure beats every calm Gentle and every needs-a-look, and loses only to a stop or a recovery of Gentle's own", () => {
  for (const s of HERO_STATES) {
    assert.equal(winner(s, null), "gentle", s);
    assert.equal(winner(s, slotOf("idle", false)), "gentle", `${s} idle`);
    assert.equal(winner(s, slotOf("held", false)), "gentle", `${s} held start`);
  }
  const loses = ["stopped", "fault", "stopping"];
  for (const s of HERO_STATES) assert.equal(winner(s, slotOf("needs_you")), loses.includes(s) ? "gentle" : "free_power", `needs_you vs ${s}`);
  for (const s of ["off", "no_plan", "target_reached", "window_over", "planned", "planned_not_ready", "skipped", "held_off"] as const) {
    const h = masterHead(heroOf(s, "Standby"), slotOf("needs_you"), null);
    assert.equal(h.pill, "Needs you", `a failure beats ${s}`);
    assert.equal(h.tone, "alert");
  }
});

test("the head table: running beats Gentle's plan, unreadable beats Standby and Not ready but not a Ready, scheduled beats only a quiet Gentle, and a tie keeps Gentle", () => {
  for (const s of ["planned", "planned_not_ready", "skipped", "held_off", "off", "no_plan", "target_reached", "window_over"] as const) assert.equal(winner(s, slotOf("running")), "free_power", `running vs ${s}`);
  for (const s of ["charging", "stopped", "fault", "stopping", "needs_look", "unknown"] as const) assert.equal(winner(s, slotOf("unknown")), "gentle", `unreadable vs ${s}`);
  assert.equal(winner("planned", slotOf("unknown")), "gentle", "a Ready that is true stays");
  for (const s of ["off", "no_plan", "target_reached", "window_over", "planned_not_ready", "skipped", "held_off"] as const) assert.equal(winner(s, slotOf("unknown")), "free_power", `unreadable vs ${s}`);
  for (const s of ["off", "no_plan", "target_reached", "window_over"] as const) assert.equal(winner(s, slotOf("planned")), "free_power", `scheduled vs ${s}`);
  for (const s of ["planned", "planned_not_ready", "skipped", "held_off", "charging", "stopped"] as const) assert.equal(winner(s, slotOf("planned")), "gentle", `scheduled vs ${s}`);
  const w = masterHead(heroOf("off"), slotOf("unknown"), null);
  assert.deepEqual([w.pill, w.tone, w.live, w.headline], ["Unavailable", "warn", false, "fp unknown"]);
  const r = masterHead(heroOf("off"), slotOf("running"), 2900);
  assert.deepEqual([r.pill, r.tone, r.live, r.sub], ["Running", "gentle", true, ""]);
});

/** For every hero state: the Free Power session wins exactly the states named, and Gentle keeps all the others. Every name must be a real hero state. */
function assertWinners(slot: SlotStatus, freePowerWins: readonly string[], label: string): void {
  for (const s of freePowerWins) assert.ok((HERO_STATES as readonly string[]).includes(s), `${label}: ${s} is not a hero state`);
  for (const s of HERO_STATES) assert.equal(winner(s, slot), freePowerWins.includes(s) ? "free_power" : "gentle", `${label} vs ${s}`);
}

test("the head table pins every weight: an inverter hold (52), an ended session (40), a session still on (55) and an armed hold (20) each win exactly the Gentle states below them", () => {
  const quiet = ["off", "no_plan", "target_reached", "window_over"];
  const notReady = ["planned_not_ready", "skipped", "held_off"];
  const busy = ["charging", "charging_no_charge", "reduced", "held", "ending"];
  const above = ["stopped", "fault", "stopping", "needs_look", "unknown"];
  assertWinners(slotOf("held"), [...quiet, ...notReady, "planned", ...busy], "held (52)");
  assertWinners(slotOf("stopped"), [...quiet, ...notReady, "planned"], "stopped (40)");
  assertWinners(slotOf("held", true, { stillOn: true }), [...quiet, ...notReady, "planned", ...busy], "still on (55)");
  assertWinners(slotOf("unknown", true, { stillOn: true }), [...quiet, ...notReady, "planned", ...busy], "still on and unreadable (55)");
  assertWinners(slotOf("held", true, { armedHold: true }), quiet, "armed hold (20)");
  // a session that is on is never weighed as a plain unreadable one (28): it beats a Ready and a charging Gentle
  assert.equal(winner("planned", slotOf("unknown", true, { stillOn: true })), "free_power");
  assert.equal(winner("planned", slotOf("unknown")), "gentle");
  for (const s of above) assert.equal(winner(s as HeroModel["state"], slotOf("held", true, { stillOn: true })), "gentle", `a stop or a recovery of Gentle's own outranks still on: ${s}`);
});

test("the head of a session still on says so: pill Still on (warn, not live), its own state key, and no extra line; an armed hold says Held", () => {
  const on = masterHead(heroOf("off"), slotOf("held", true, { stillOn: true }), 2900);
  assert.deepEqual([on.source, on.state, on.pill, on.tone, on.live, on.sub], ["free_power", "free_power_still_on", "Still on", "warn", false, ""]);
  const hold = masterHead(heroOf("off"), slotOf("held", true, { armedHold: true }), 2900);
  assert.deepEqual([hold.source, hold.state, hold.pill, hold.tone, hold.live], ["free_power", "free_power_held", "Held", "warn", false]);
});

test("a running Free Power's measured power is checked in words: no reading and a reading at or under 300 W are said, a charge is not", () => {
  const run = slotOf("running");
  assert.equal(freePowerPowerNote(run, null), COPY.master.freePowerPowerNotReporting);
  assert.equal(freePowerPowerNote(run, 0), COPY.master.freePowerNoCharge);
  assert.equal(freePowerPowerNote(run, 300), COPY.master.freePowerNoCharge);
  assert.equal(freePowerPowerNote(run, 301), null);
  assert.equal(freePowerPowerNote(slotOf("needs_you"), null), null, "only a running session has a power to check");
  assert.equal(freePowerPowerNote(null, null), null);
  assert.equal(masterHead(heroOf("off"), run, null).sub, COPY.master.freePowerPowerNotReporting, "and the head carries it, so a closed card still says it");
});
