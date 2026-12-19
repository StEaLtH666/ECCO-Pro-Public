// K1 fix round: the Settings view can be drawn as TWO cards (settings_part: now | controls) so that a wide Settings page can put them in two sections without leaving half a row empty.
// Together the two parts carry exactly what the whole view carries: every control in exactly one of them, nothing removed, nothing written differently.
import { test, before } from "node:test";
import assert from "node:assert/strict";
import { validateConfig } from "../src/config.ts";
import { DEV, IDS, NOW, TZ, base, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";
import { flatten, handlersOf, loadCardClass, textOf } from "./support/loadCard.ts";
import type { CardClass } from "./support/loadCard.ts";

let Card: CardClass;
before(async () => {
  Card = await loadCardClass();
});

function mount(states: States, cfg: Record<string, unknown> = {}) {
  const card = new Card();
  card.now = () => NOW;
  card.setConfig({ type: "custom:ecco-charging-card", view: "settings", device: DEV, plan: { reserve: "input_number.ecco_minimum_reserve_soc", battery_soc: IDS.battery_soc }, ...cfg });
  card.hass = { states, config: { time_zone: TZ }, themes: { darkMode: true }, callService: () => Promise.resolve() };
  return { card, markup: () => flatten(card.render()), tpl: () => card.render() };
}

/** Manual mode, so that the current picker is drawn (in Auto the current is a read-only line). */
const manual = (): States => patch(base(), { [IDS.mode]: "Manual" });
const CTRL = ['data-input="current"', 'data-input="target"', 'data-input="finish"', "data-mode="];
const LINKS = ["data-schedule-link"];

test("settings_part is validated: all, now or controls, and only with the settings view", () => {
  const ok = (extra: Record<string, unknown>) => validateConfig({ type: "custom:ecco-charging-card", device: DEV, ...extra });
  assert.equal(ok({ view: "settings" }).config?.settings_part, undefined, "absent means the whole view, and the key is not in the config");
  assert.equal(ok({ view: "settings", settings_part: "all" }).config?.settings_part, undefined);
  assert.equal(ok({ view: "settings", settings_part: "now" }).config?.settings_part, "now");
  assert.equal(ok({ view: "settings", settings_part: "controls" }).config?.settings_part, "controls");
  assert.equal(ok({ view: "settings", settings_part: "left" }).ok, false);
  assert.match(ok({ view: "settings", settings_part: "left" }).errors.join(" "), /settings_part must be all, now or controls/);
  assert.equal(ok({ view: "gentle", settings_part: "now" }).ok, false);
  assert.match(ok({ view: "gentle", settings_part: "controls" }).errors.join(" "), /only be used with view: settings/);
  assert.equal(ok({ view: "gentle", settings_part: "all" }).ok, true);
});

test("the two parts together carry every control and every line of the whole Settings view, each in exactly one of them", () => {
  const whole = mount(manual()).markup();
  const now = mount(manual(), { settings_part: "now" }).markup();
  const controls = mount(manual(), { settings_part: "controls" }).markup();
  for (const needle of [...CTRL, ...LINKS, "data-manual-fold", "data-settings-status", "data-settings-rule", "data-settings-grid"]) {
    assert.ok(whole.includes(needle), `whole view has ${needle}`);
    assert.equal(Number(now.includes(needle)) + Number(controls.includes(needle)), 1, `${needle} is in exactly one part`);
  }
  // the first part: title, In use now and the slot editor button; the second: the controls, the manual pair, the status and the rule
  assert.match(textOf(now), /Gentle Charging settings In use now/);
  assert.ok(now.includes("data-schedule-link") && !now.includes("data-settings-grid"));
  assert.match(textOf(controls), /^.*Gentle Charging controls Mode/);
  assert.doesNotMatch(textOf(controls), /In use now/);
  assert.match(textOf(controls), /These settings never start a charge\./);
  assert.doesNotMatch(textOf(now), /These settings never start a charge\./);
});

test("the second part carries its eyebrow once (as the card title), the whole view as before", () => {
  const count = (s: string) => (s.match(/Gentle Charging controls/g) ?? []).length;
  assert.equal(count(textOf(mount(manual(), { settings_part: "controls" }).markup())), 1);
  assert.equal(count(textOf(mount(manual()).markup())), 1);
  assert.equal(count(textOf(mount(manual(), { settings_part: "now" }).markup())), 0);
});

test("the controls of the second part write the same four helper values as the whole view", () => {
  const writes = (m: ReturnType<typeof mount>) => handlersOf(m.tpl()).map((h) => h.tag).filter((t) => /data-input=|data-mode=/.test(t)).map((t) => t.replace(/\s+/g, " "));
  const whole = writes(mount(manual()));
  const parts = [...writes(mount(manual(), { settings_part: "now" })), ...writes(mount(manual(), { settings_part: "controls" }))];
  assert.ok(whole.length >= 3);
  assert.deepEqual(parts, whole);
});

test("a settings value that cannot be read says so in both parts (never a blank card)", () => {
  const states = patch(manual(), {});
  delete (states as Record<string, unknown>)[IDS.mode];
  for (const part of ["now", "controls"]) {
    const m = mount(states, { settings_part: part });
    const html = m.markup();
    assert.doesNotMatch(html, /NaN|undefined|\[object/);
    assert.match(textOf(html), /Gentle Charging (settings|controls)/);
  }
});
