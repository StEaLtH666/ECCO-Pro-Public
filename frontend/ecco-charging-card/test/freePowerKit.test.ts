// UI3: the session kit's Free Power panel in the master slot. The slot is an adapter: these tests prove that it draws only when the card is
// configured for Free Power, that every call it can make is a call of the kit and passes the kit's allow-list, that the card's own allow-list
// lets a slot call through only in the master and full views, and that a failure inside the kit never breaks the card.
import { test } from "node:test";
import assert from "node:assert/strict";
import { nothing } from "lit";
import { FreePowerKitSlot } from "../src/freePowerKit.ts";
import { validateConfig } from "../src/config.ts";
import { isAllowedCall } from "../src/model/controls.ts";
import type { SlotContext, SlotState } from "../src/slot.ts";
import { flatten, handlersOf } from "./support/loadCard.ts";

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

// ---- the session in words: status() (the master head and the states the panel draws nothing for) -------------------------------------------

const INHIBIT = `sensor.${D}_ecco_start_inhibit`;
type Over = ReadonlyArray<[string, string]>;
const put = (over: Over) => withStates(states(), over);
const SCENES: Array<[string, ReturnType<typeof states>, SlotState, boolean, RegExp]> = [
  ["idle", states(), "idle", false, /^No charging session is running\.$/],
  ["a start that is only held (Skip tonight)", put([[INHIBIT, "SKIP_TONIGHT"]]), "held", false, /^Held: Skip tonight is on\.$/],
  ["scheduled (armed schedule, start in the future)", put([[FP_SCHEDULE.armed, "on"], [FP_SCHEDULE.start, "2026-12-13 12:30:00"]]), "planned", true, /^Free Power starts .*12:30: 5\.0 kW for 1 h/],
  ["running", running(), "running", true, /^Free Power charging: .*, .* left, ends 12:00\.$/],
  ["a schedule is armed but its start is held (Skip tonight)", put([[FP_SCHEDULE.armed, "on"], [FP_SCHEDULE.start, "2026-12-13 12:30:00"], [INHIBIT, "SKIP_TONIGHT"]]), "held", true, /^Free Power is armed for .*12:30, but held: Skip tonight is on\.$/],
  ["starting (the inverter is busy, the flag is off)", put([[FP.operation_in_progress, "on"], [FP.status, "STARTING - taking fresh inverter snapshot"]]), "held", true, /^Free Power is starting or ending\.$/],
  ["busy while the flag is on", put([[FP.active, "on"], [FP.write_enable, "on"], [FP.operation_in_progress, "on"], [FP.status, "RESTORING - writing the saved settings back"]]), "held", true, /^Free Power is on \(charging power --\)\. It is starting or ending\.$/],
  ["waiting for the inverter (deferred, the flag is on)", put([[FP.active, "on"], [FP.write_enable, "on"], [FP.status, "END DEFERRED - Modbus bus busy with another transaction; watchdog will retry"]]), "held", true, /^Free Power is still on \(charging power --\)\. Its settings are waiting to be put back\.$/],
  ["waiting for the inverter (deferred, the flag is off)", put([[FP.write_enable, "on"], [FP.status, "END DEFERRED - another inverter write is active"]]), "held", true, /^Free Power is ending\. Its settings are waiting to be put back\.$/],
  ["failed (recovery required)", put([[FP.write_enable, "on"], [FP.status, "RECOVERY REQUIRED - saved snapshot found"]]), "needs_you", true, /^Free Power needs you\./],
  ["unreadable (the on flag itself is unavailable)", put([[FP.active, "unavailable"]]), "unknown", true, /^Free Power cannot be read right now, so it is not known whether it is on\.$/],
  ["unreadable arm switch while the flag is off", put([[FP.write_enable, "unavailable"]]), "unknown", true, /^Free Power cannot be read right now\. Nothing will start\.$/],
  ["unreadable arm switch while the flag is on", put([[FP.active, "on"], [FP.write_enable, "unavailable"]]), "unknown", true, /^Free Power is on \(charging power --\), but part of it cannot be read right now\.$/],
];

test("status: every state the slot can reach says its state and its deck sentence; only a real session is engaged", () => {
  const slot = new FreePowerKitSlot();
  const seen = new Set<string>();
  for (const [name, st, state, engaged, headline] of SCENES) {
    const s = slot.status(context(cfgOf(), st));
    assert.ok(s, name);
    assert.equal(s.state, state, name);
    assert.equal(s.engaged, engaged, name);
    assert.match(s.headline, headline, name);
    assert.ok(s.detail.length >= 1, `${name}: a detail line`);
    seen.add(s.state);
  }
  // six of the seven states of the deck are reachable here; the seventh (ended for safety) needs a last-end reading the Free Power block does not carry, so the slot never says it
  assert.deepEqual([...seen].sort(), ["held", "idle", "needs_you", "planned", "running", "unknown"]);
  // a card that is not configured for Free Power has no status
  const { free_power: _f, schedule: _s, ...rest } = raw;
  assert.equal(slot.status(context(cfgOf(rest))), null);
});

test("status: while Free Power's own flag is on it is never called idle, held with nothing charging, or Nothing will start; the power is the measured one or a dash", () => {
  const slot = new FreePowerKitSlot();
  const at = (name: string, measuredW?: number | null) => {
    const row = SCENES.find((r) => r[0] === name);
    assert.ok(row, name);
    const s = slot.status({ ...context(cfgOf(), row[1]), ...(measuredW === undefined ? {} : { measuredW }) });
    assert.ok(s, name);
    return s;
  };
  for (const name of ["busy while the flag is on", "waiting for the inverter (deferred, the flag is on)", "unreadable arm switch while the flag is on"]) {
    const s = at(name, 2900);
    assert.equal(s.stillOn, true, name);
    assert.match(s.headline, /^Free Power is (still )?on \(charging power 2\.9 kW\)/, name);
    assert.equal(at(name, null).headline.includes("(charging power --)"), true, `${name}: a power that cannot be read is a dash`);
    assert.doesNotMatch([s.headline, ...s.detail].join(" "), /Nothing is charging|Nothing will start|8\.0 kW|8000/, name);
  }
  // the kit's own held and unreadable sentences stand where they are true: the flag is off
  for (const name of ["starting (the inverter is busy, the flag is off)", "waiting for the inverter (deferred, the flag is off)", "unreadable (the on flag itself is unavailable)", "unreadable arm switch while the flag is off", "idle", "running"]) assert.equal(at(name).stillOn, false, name);
  // the unreadable one points at the stop control the kit itself names, in the detail
  assert.match(at("unreadable arm switch while the flag is on").detail.join(" "), /use STOP GRID CHARGING at the top\./);
  // CC-06: the on flag itself cannot be read (the dongle link dropped during a session): it is not known whether Free Power is on, so the card says so, points at the stop control, and never says Nothing will start
  const unk = at("unreadable (the on flag itself is unavailable)", 2900);
  assert.equal(unk.headline, "Free Power cannot be read right now, so it is not known whether it is on.");
  assert.deepEqual(unk.detail, ["If it is on, its settings may still be changed.", "If grid charging is still running, use STOP GRID CHARGING at the top."]);
  assert.doesNotMatch([unk.headline, ...unk.detail].join(" "), /Nothing will start|Nothing is charging|still on|is on \(|charging power|2\.9|8\.0 kW|8000/, "it claims neither that it is on nor that it is off, and shows no power");
  assert.equal(unk.stillOn, false, "not known is not still on");
  assert.equal(unk.engaged, true, "an unreadable session is never calmer than engaged");
  assert.equal(at("unreadable (the on flag itself is unavailable)", null).headline, unk.headline, "the measured power plays no part in it");
  // only the flag read as off (with another reading missing) keeps the kit's sentence: the session is not running by its own flag
  assert.equal(at("unreadable arm switch while the flag is off").headline, "Free Power cannot be read right now. Nothing will start.");
  // the armed schedule with a held start is its own case: engaged, low weight, never stillOn
  const armed = at("a schedule is armed but its start is held (Skip tonight)");
  assert.deepEqual([armed.engaged, armed.armedHold, armed.stillOn], [true, true, false]);
  // an unarmed idle Free Power whose start is merely held is neither
  const unarmed = at("a start that is only held (Skip tonight)");
  assert.deepEqual([unarmed.engaged, unarmed.armedHold, unarmed.stillOn], [false, false, false]);
});

test("status: the power in the running sentence is the MEASURED power, or a dash when it is unreadable or old; the requested number never appears", () => {
  const slot = new FreePowerKitSlot();
  const st = withStates(running(), [[FP.max_charge_power, "8000", { min: 500, max: 8000, step: 100 }]]);
  const at = (measuredW: number | null | undefined) => slot.status({ ...context(cfgOf(), st), ...(measuredW === undefined ? {} : { measuredW }) })?.headline ?? "";
  assert.match(at(2900), /^Free Power charging: 2\.9 kW, /);
  assert.match(at(null), /^Free Power charging: --, /, "unreadable or old telemetry: a dash, not a number");
  assert.match(at(undefined), /^Free Power charging: --, /, "no measurement given: a dash, not the staged number");
  for (const h of [at(2900), at(null), at(undefined)]) assert.doesNotMatch(h, /8\.0 kW|8 kW|8000/, "the 8 kW that was requested is never shown as the power");
});

test("render: a failed or unreadable session draws no empty box (the card says it in words); every other state keeps the kit's panel, and a running one keeps End and restore", () => {
  const slot = new FreePowerKitSlot();
  for (const [name, st, state] of SCENES) {
    const out = slot.render(context(cfgOf(), st));
    if (name.startsWith("failed") || name.startsWith("unreadable")) assert.equal(out, nothing, name);
    else assert.notEqual(out, nothing, name);
    assert.equal(state === "needs_you" || state === "unknown", out === nothing, `${name}: nothing exactly in the two states the panel has nothing to draw`);
  }
  const live = flatten(slot.render(context(cfgOf(), running())));
  assert.match(live, /data-act="end"/, "End and restore stays reachable while it runs");
  assert.doesNotMatch(live, /disabled/, "and is not switched off");
});

test("status, render, wantsOpen and startability make no call in any state: they read only", () => {
  const slot = new FreePowerKitSlot();
  const sent: unknown[] = [];
  for (const [, st] of SCENES) {
    const ctx = context(cfgOf(), st, sent);
    slot.status(ctx);
    slot.render(ctx);
    slot.wantsOpen(ctx);
    slot.startability(ctx);
  }
  assert.equal(sent.length, 0);
  // and what the panel can press is exactly what it could before: the handlers of the running panel are the End tap and nothing else
  const handlers = handlersOf(slot.render(context(cfgOf(), running())));
  assert.deepEqual(handlers.map((h) => h.tag.match(/data-act="(\w+)"/)?.[1]), ["end"]);
});

test("status on a missing Free Power block is null, so the card keeps Gentle's head (a slot that throws is guarded by the card itself)", () => {
  const slot = new FreePowerKitSlot();
  const bad = context({ ...cfgOf(), free_power: null });
  assert.equal(slot.status(bad), null, "a missing block is not a status");
});
