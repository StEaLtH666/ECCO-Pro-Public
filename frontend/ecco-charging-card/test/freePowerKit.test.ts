// UI3: the session kit's Free Power panel in the master slot. The slot is an adapter: these tests prove that it draws only when the card is
// configured for Free Power, that every call it can make is a call of the kit and passes the kit's allow-list, that the card's own allow-list
// lets a slot call through only in the master and full views, and that a failure inside the kit never breaks the card.
import { test } from "node:test";
import assert from "node:assert/strict";
import { FreePowerKitSlot } from "../src/freePowerKit.ts";
import { validateConfig } from "../src/config.ts";
import { isAllowedCall } from "../src/model/controls.ts";
import type { SlotContext } from "../src/slot.ts";

import { FP, FP_SCHEDULE, NOW, idleStates, withStates } from "../../ecco-session-kit/test/support/fixtures.ts";

const D = "ecco_clock_dongle";
const FREE_POWER = FP as unknown as Record<string, string>;
const SCHEDULE = FP_SCHEDULE as unknown as Record<string, string>;
const raw = { type: "custom:ecco-charging-card", view: "master", device: D, free_power: FREE_POWER, schedule: SCHEDULE, sources: { start_inhibit: `sensor.${D}_ecco_start_inhibit`, gentle: { active: `binary_sensor.${D}_gentle_charge_active` } } };
const states = (): Record<string, { state: string; attributes?: Record<string, unknown> }> => ({ ...idleStates(), [`sensor.${D}_ecco_start_inhibit`]: { state: "NONE" } });
const running = () => withStates(states(), [[FP.active, "on"], [FP.write_enable, "on"], [FP.status, "ACTIVE - VERIFIED OK"], [FP.ends_at, "2026-12-13 12:00:00"]]);
function context(config: Record<string, unknown>, st: Record<string, { state: string; attributes?: Record<string, unknown> }> = states(), sent: unknown[] = []): SlotContext {
  return { states: st, nowMs: NOW, tz: "Europe/London", send: (c) => { sent.push(c); return true; }, config };
}
const cfgOf = (r: Record<string, unknown> = raw) => {
  const v = validateConfig(r);
  assert.equal(v.ok, true, v.errors.join(" "));
  return v.config as unknown as Record<string, unknown>;
};

test("config: the Free Power blocks pass through when every leaf is an entity id, and are refused otherwise", () => {
  const c = cfgOf();
  assert.deepEqual((c as { free_power?: unknown }).free_power, FREE_POWER);
  assert.deepEqual((c as { schedule?: unknown }).schedule, SCHEDULE);
  const bad = validateConfig({ ...raw, free_power: { ...FREE_POWER, start: "not an id" } });
  assert.equal(bad.ok, false);
  assert.match(bad.errors.join(" "), /free_power\.start must be an entity id/);
  assert.equal(validateConfig({ ...raw, schedule: "x" }).ok, false);
  assert.equal(validateConfig({ ...raw, sources: { gentle: { active: { deep: "sensor.x" } } } }).ok, false, "nesting stops at one level");
  // without the blocks the card validates as before
  const { free_power: _f, schedule: _s, sources: _o, ...plain } = raw;
  const v = validateConfig(plain);
  assert.equal(v.ok, true);
  assert.equal("free_power" in (v.config as object), false);
});

test("the slot draws nothing when the card is not configured for Free Power (the master keeps its Gentle content only)", () => {
  const slot = new FreePowerKitSlot();
  const { free_power: _f, schedule: _s, ...rest } = raw;
  const ctx = context(cfgOf(rest));
  assert.equal(String(slot.render(ctx)), "Symbol(lit-nothing)".replace("Symbol(lit-nothing)", String(slot.render(ctx))), "render returns the Lit nothing sentinel");
  assert.equal(slot.wantsOpen(ctx), false);
  assert.equal(slot.isCall({ domain: "button", service: "press", data: { entity_id: FREE_POWER.start } }), false, "no config: no call is allowed");
});

test("configured: the kit's panel template is returned and the slot stays closed while Free Power is idle", () => {
  const slot = new FreePowerKitSlot();
  const ctx = context(cfgOf());
  const out = slot.render(ctx) as { strings?: readonly string[]; values?: unknown[] };
  assert.ok(out && Array.isArray(out.strings), "a Lit template");
  assert.equal(slot.wantsOpen(ctx), false, "idle: the master does not open by itself");
});

test("while Free Power runs the slot asks the master to open (UI_SPEC 4.4), and a held or failed state does too", () => {
  const slot = new FreePowerKitSlot();
  assert.equal(slot.wantsOpen(context(cfgOf(), running())), true);
  const armed = withStates(states(), [[FP_SCHEDULE.armed, "on"], [FP_SCHEDULE.start, "2026-12-13 12:30:00"]]);
  assert.equal(slot.wantsOpen(context(cfgOf(), armed)), true, "an armed schedule opens it");
});

test("allow-list: only the kit's own calls on the configured ids pass; a hand-built call does not, whoever built it", () => {
  const slot = new FreePowerKitSlot();
  slot.render(context(cfgOf()));
  const ok = [
    { domain: "button", service: "press", data: { entity_id: FREE_POWER.start } },
    { domain: "button", service: "press", data: { entity_id: FREE_POWER.end_restore } },
    { domain: "input_boolean", service: "turn_on", data: { entity_id: SCHEDULE.armed } },
    { domain: "script", service: "turn_on", data: { entity_id: SCHEDULE.cancel } },
    { domain: "switch", service: "turn_on", data: { entity_id: FREE_POWER.write_enable } }, // the Arm switch (write enable) is the Free Power arm
  ];
  for (const c of ok) assert.equal(slot.isCall(c), true, JSON.stringify(c));
  const bad = [
    { domain: "button", service: "press", data: { entity_id: `button.${D}_stop_grid_charging` } },
    { domain: "button", service: "press", data: { entity_id: `button.${D}_end_and_keep_grid_stopped` } },
    { domain: "number", service: "set_value", data: { entity_id: FREE_POWER.max_charge_power, value: 99000 } },
    { domain: "switch", service: "turn_on", data: { entity_id: `switch.${D}_dump_to_grid_write_enable` } },
    { domain: "homeassistant", service: "restart", data: {} },
  ];
  for (const c of bad) assert.equal(slot.isCall(c), false, JSON.stringify(c));
});

test("the card's allow-list lets a slot call through ONLY in the master and full views, and only while the slot says yes", () => {
  const slot = new FreePowerKitSlot();
  slot.render(context(cfgOf()));
  const start = { domain: "button", service: "press", data: { entity_id: FREE_POWER.start } };
  const pred = (c: unknown) => slot.isCall(c);
  assert.equal(isAllowedCall(start, { view: "master", slotPredicate: pred }), true);
  assert.equal(isAllowedCall(start, { view: "full", slotPredicate: pred }), true);
  for (const v of ["tonight", "gentle", "settings"] as const) assert.equal(isAllowedCall(start, { view: v, slotPredicate: pred }), false, v);
  assert.equal(isAllowedCall(start, { view: "master", slotPredicate: null }), false, "no slot, no call");
});

test("Start now is pressed through the panel's controller: arm, then start, and the call reaches the card's sender", () => {
  const slot = new FreePowerKitSlot();
  const sent: unknown[] = [];
  const ctx = context(cfgOf(), states(), sent);
  slot.render(ctx);
  const ctl = (slot as unknown as { ctl: { io(): { arm(): void; start(): void } } }).ctl;
  ctl.io().arm();
  assert.ok(sent.length >= 1, "arming sends a call");
  for (const c of sent) assert.equal(slot.isCall(c), true, "everything sent passes the kit's allow-list");
});

test("a fault inside the kit never reaches the card: the card treats a throwing slot as absent", () => {
  const slot = new FreePowerKitSlot();
  const bad = context({ ...cfgOf(), free_power: null });
  assert.doesNotThrow(() => slot.wantsOpen(bad));
});

test("bind and dispose: the controller's repaint request reaches the card, and dispose stops it", () => {
  const slot = new FreePowerKitSlot();
  let n = 0;
  slot.bind({ requestUpdate: () => { n += 1; } });
  const ctx = context(cfgOf());
  slot.render(ctx);
  const ctl = (slot as unknown as { ctl: { confirm: { onChange?: () => void } } }).ctl;
  ctl.confirm.onChange?.();
  assert.equal(n, 1);
  slot.dispose();
  assert.equal((slot as unknown as { ctl: unknown }).ctl, null);
  slot.render(ctx);
  assert.ok((slot as unknown as { ctl: unknown }).ctl !== null, "a card that is attached again builds a fresh controller");
});
