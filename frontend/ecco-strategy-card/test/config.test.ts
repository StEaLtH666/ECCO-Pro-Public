import assert from "node:assert/strict";
import { test } from "node:test";
import { ENTITY_KEYS, VIEWS, configuredIds, normaliseConfig } from "../src/config.ts";
import { READ_ONLY_MESSAGES, isAllowedCall } from "../src/guard.ts";

test("defaults: view both, production, flat; the advice bar and the status line only where they are not repeated", () => {
  const c = normaliseConfig({ type: "custom:ecco-strategy-card" });
  assert.equal(c.view, "both");
  assert.equal(c.mode, "production");
  assert.equal(c.surface, "flat");
  assert.equal(c.advice_bar, true);
  assert.equal(c.status_line, true);
  for (const v of ["today", "tomorrow", "tomorrow-dock"]) {
    const d = normaliseConfig({ view: v });
    assert.equal(d.advice_bar, false, `${v}: the sentence is printed once per view, by the card that holds both days or by the shell`);
    assert.equal(d.status_line, false);
  }
  assert.equal(normaliseConfig({ view: "today", mode: "geek" }).status_line, true, "Geek always shows the status line");
  assert.equal(normaliseConfig({ view: "today", advice_bar: true }).advice_bar, true);
});

test("every view and entity key is accepted; the result is frozen", () => {
  for (const v of VIEWS) assert.equal(normaliseConfig({ view: v }).view, v);
  const ent = Object.fromEntries(ENTITY_KEYS.map((k, i) => [k, `sensor.example_${i}`]));
  const c = normaliseConfig({ entities: ent });
  assert.equal(configuredIds(c).length, ENTITY_KEYS.length);
  assert.ok(Object.isFrozen(c));
  assert.ok(Object.isFrozen(c.entities));
});

test("bad configuration throws an error that names the key", () => {
  const bad: [unknown, RegExp][] = [
    [null, /invalid configuration/],
    [[], /invalid configuration/],
    [{ nope: 1 }, /nope is not a known option/],
    [{ view: "week" }, /view must be/],
    [{ mode: "admin" }, /mode must be/],
    [{ surface: "wall" }, /surface must be/],
    [{ theme: "blue" }, /theme must be/],
    [{ perf: "fast" }, /perf must be/],
    [{ motion: "none" }, /motion must be/],
    [{ wall: "yes" }, /wall must be/],
    [{ advice_bar: "yes" }, /advice_bar must be/],
    [{ status_line: 1 }, /status_line must be/],
    [{ link: "intelligence" }, /link must be/],
    [{ link: "/a/../b" }, /link must be/],
    [{ plan: { entity_prefix: "Bad Slug" } }, /entity_prefix/],
    [{ plan: { reserve: "input_number.x" } }, /plan.reserve is not a known option/],
    [{ entities: { made_up: "sensor.x" } }, /entities.made_up is not a known entity key/],
    [{ entities: { solar_today: "not an id" } }, /entities.solar_today must be an entity id/],
    [{ entities: [] }, /entities must be a mapping/],
  ];
  for (const [raw, re] of bad) assert.throws(() => normaliseConfig(raw), re);
});

test("the Intelligence entities are not configurable: no key for them exists (their ids are the contract's own, held in the Intelligence card)", () => {
  for (const k of ENTITY_KEYS) assert.ok(!/intel/.test(k), k);
  assert.throws(() => normaliseConfig({ entities: { intel_status: "sensor.x" } }), /not a known entity key/);
});

test("an empty or null entity is simply not set up", () => {
  const c = normaliseConfig({ entities: { solar_today: "", solar_tomorrow: null } });
  assert.equal(c.entities.solar_today, undefined);
  assert.equal(c.entities.solar_tomorrow, undefined);
});

test("the guard: the card allows no call of any kind, and the only websocket message is the read-only forecast subscription", () => {
  const bad = [
    { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_stop_grid_charging" } },
    { domain: "input_number", service: "set_value", data: { entity_id: "input_number.x", value: 5 } },
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_plan_override_start" } },
    { type: "call_service" },
    null,
    undefined,
    "button.press",
    42,
  ];
  for (const c of bad) assert.equal(isAllowedCall(c), false);
  assert.deepEqual([...READ_ONLY_MESSAGES], ["weather/subscribe_forecast"]);
});
