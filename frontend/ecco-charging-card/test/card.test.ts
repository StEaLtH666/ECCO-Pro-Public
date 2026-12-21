import { test, before } from "node:test";
import assert from "node:assert/strict";
import { violations } from "./support/lint.ts";
import { GENTLE_IDS, gentleTargetCall } from "../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import { PLAN_CONTROL_IDS } from "../../ecco-energy-actions-card/src/plan/planActions.ts";
import { HERO_STATES } from "../src/model/gentleHero.ts";
import { DEV, IDS, NOW, TZ, autoInputs, base, charging, helpers, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";
import { STATE_FIXTURES } from "./support/states.ts";
import { flatten, handlerFor, handlersOf, loadCardClass, textOf } from "./support/loadCard.ts";
import type { CardClass, CardInstance } from "./support/loadCard.ts";

let Card: CardClass;
before(async () => {
  Card = await loadCardClass();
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
