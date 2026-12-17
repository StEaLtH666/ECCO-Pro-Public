// The Controls card as a whole, without a DOM: the template, the one-line panels, every handler and every call that can leave the card.
import { test } from "node:test";
import assert from "node:assert/strict";
import { lintCopy, productionViolations } from "../../ecco-design/src/wording.ts";
import { all, byAct, controlNames, fire, isDisabled, render, text, texts } from "../../ecco-session-kit/test/support/walk.ts";
import type { El } from "../../ecco-session-kit/test/support/walk.ts";
import type { StatesLike } from "../../ecco-session-kit/src/types.ts";
import { isAllowedCall } from "../src/calls.ts";
import { STUB_CONFIG, normaliseConfig } from "../src/config.ts";
import { ControlsCore, FIXED_IDS } from "../src/core.ts";
import * as copy from "../src/copy.ts";
import { CFG, CONTRACT, HOLD, INHIBIT, LAST_RESULT, NOW_MS, OWNER_ID, RESULT_ID, TEXT, calm, fakeHost, running, withStates } from "./support/fixtures.ts";

const RESERVE_LINE = "Your reserve is a planning limit inside ECCO. It is not a guaranteed emergency reserve: the house can still use the battery below it, and it does nothing if Home Assistant fails.";

function open(s: StatesLike, cfg = CFG) {
  const host = fakeHost(s);
  const core = new ControlsCore(host);
  core.setConfig(cfg);
  const tree = (): El => render(core.template());
  return { core, host, tree };
}

const SCENES: Record<string, StatesLike> = {
  calm: calm(),
  holdOn: running(calm([[INHIBIT, "HOLD_BATTERY"]]), "hold_battery", 30, 120),
  skipOn: running(calm(), "skip_tonight", 30, 600),
  cutOn: running(calm(), "prepare_power_cut", 5, 90, 80),
  notConfirmed: withStates(calm(), [["input_boolean.ecco_plan_overrides_enabled", "off"]]),
  unreadable: withStates(calm(), [[HOLD, "unavailable"]]),
  floorBelow: withStates(calm(), [["sensor.ecco_reserve_floor_status", "BELOW", { floor_percent: 0, effective_reserve_percent: 5 }], ["binary_sensor.ecco_reserve_floor_registers_below_reserve", "on"]]),
  reserveOff: (() => { const s = calm(); delete s["script.ecco_reserve_set"]; return s; })(),
  oldFirmware: withStates(calm(), [[CONTRACT, "unavailable"]]),
  none: {},
};

test("calm: two panels, one line each, and nothing to start without opening them", () => {
  const t = open(SCENES.calm!).tree();
  const o = all(t, (e) => e.attrs["data-panel"] === "overrides")[0]!;
  const r = all(t, (e) => e.attrs["data-panel"] === "reserve")[0]!;
  assert.equal(text(all(o, (e) => "data-summary" in e.attrs)[0]!), "No override is on.");
  assert.equal(text(all(r, (e) => "data-summary" in e.attrs)[0]!), "5 % (planning limit).");
  assert.equal(all(t, (e) => e.tag === "details").length, 2);
  assert.equal(all(t, (e) => e.tag === "details" && e.bound["?open"] === true).length, 0, "both closed");
  assert.equal(all(t, (e) => e.attrs["data-running"] !== undefined).length, 0);
  assert.equal(text(all(t, (e) => e.attrs["data-line"] === "administrator")[0]!), "Overrides and your reserve are ECCO settings that an administrator can still change.");
});

test("an override that is on stays in plain sight with its time left and a Cancel, even with the controls folded", () => {
  const { tree, host } = open(SCENES.holdOn!);
  const t = tree();
  const row = all(t, (e) => e.attrs["data-running"] === "hold_battery")[0]!;
  assert.match(text(row), /^Hold battery\. Override on until 22:00 \(2 h left\)\. The dongle also refuses a start while this is on\.\s*Cancel$/);
  assert.equal(text(all(t, (e) => "data-summary" in e.attrs)[0]!), "Hold battery on.");
  fire(byAct(t, "cancel")!, "click");
  assert.deepEqual(host.calls, [{ domain: "script", service: "turn_on", data: { entity_id: "script.ecco_plan_override_cancel", variables: { kind: "hold_battery", expected_revision: 12 } } }]);
  // the Start-button statement comes from the data, once: with an override on it is the running one's, and the general one is not repeated
  assert.equal(all(t, (e) => e.attrs["data-line"] === "sentence").length, 1);
  assert.equal(all(open(SCENES.calm!).tree(), (e) => e.attrs["data-line"] === "sentence").length, 1, "idle: one statement for all three");
});

test("Skip tonight shows as a status and, while on, a Cancel; there is no way to start it here", () => {
  const t = open(SCENES.skipOn!).tree();
  assert.equal(byAct(t, "cancel")!.attrs["data-kind"], "skip_tonight");
  assert.equal(all(t, (e) => e.attrs["data-act"] === "start" && e.attrs["data-kind"] === "skip_tonight").length, 0);
  const idle = open(SCENES.calm!).tree();
  assert.equal(all(idle, (e) => e.attrs["data-act"] === "start" && e.attrs["data-kind"] === "skip_tonight").length, 0);
  assert.match(text(all(idle, (e) => e.attrs["data-kind"] === "skip_tonight")[0]!), /Skip tonight is off\. You can start it on the Gentle card\./);
});

test("Start sends the guarded script's call for the length tapped, Cancel the cancel call, and nothing else leaves the card", () => {
  const s = calm();
  const { tree, host, core } = open(s);
  const chip = (kind: string, id: string) => all(tree(), (e) => e.attrs["data-act"] === "start" && e.attrs["data-kind"] === kind && e.attrs["data-choice"] === id)[0]!;
  fire(chip("hold_battery", "d120"), "click");
  fire(chip("hold_battery", "until"), "click");
  fire(chip("prepare_power_cut", "d1440"), "click");
  assert.deepEqual(host.calls.map((c) => c.data), [
    { entity_id: "script.ecco_plan_override_start", variables: { kind: "hold_battery", expiry_min: 120, expected_revision: 12 } },
    { entity_id: "script.ecco_plan_override_start", variables: { kind: "hold_battery", until_local: true, expected_revision: 12 } },
    { entity_id: "script.ecco_plan_override_start", variables: { kind: "prepare_power_cut", expiry_min: 1440, expected_revision: 12 } },
  ]);
  assert.equal(core.dropped, 0);
  // a stale chip (a length that is no longer offered) does nothing
  host.calls.length = 0;
  core.startOverride("hold_battery", "d99999");
  core.startOverride("skip_tonight", "d60");
  core.startOverride("nope", "d60");
  core.cancelOverride("hold_battery");
  assert.deepEqual(host.calls, [], "nothing to cancel when it is not on");
});

test("the script's answer to a click of this page is shown in words; a cancel is read back (pending, confirmed, NOT confirmed)", () => {
  const { tree, host, core } = open(running(calm(), "hold_battery", 30, 120));
  fire(byAct(tree(), "cancel")!, "click");
  assert.match(text(all(tree(), (e) => e.attrs["data-readback"] !== undefined)[0]!), /^Cancel sent for Hold battery\. Waiting for Home Assistant to confirm it\.$/);
  // Home Assistant answers and both records end: confirmed
  const ended = withStates(host.state.states, [["input_datetime.ecco_plan_override_hold_battery_expires", "2026-11-16 20:00:00", { timestamp: NOW_MS / 1000 - 60 }], ["input_number.ecco_plan_override_hold_battery_expires_epoch", String(NOW_MS / 1000 - 60)], ["input_number.ecco_plan_revision", "13"], [LAST_RESULT, "CANCELLED hold_battery."]]);
  host.state.states = ended;
  const t = tree();
  assert.equal(text(all(t, (e) => e.attrs["data-readback"] !== undefined)[0]!), "Hold battery cancelled.");
  assert.equal(text(all(t, (e) => e.attrs["data-line"] === "answer")[0]!), "Hold battery cancelled.");
  void core;
  // refused: the stored revision moved while the owner looked
  const r = open(running(calm(), "hold_battery", 30, 120));
  fire(byAct(r.tree(), "cancel")!, "click");
  r.host.state.states = withStates(r.host.state.states, [[LAST_RESULT, "REFUSED REVISION_CONFLICT - the plan changed since you looked at it (revision 13); look again and retry."]]);
  const rt = r.tree();
  assert.match(text(all(rt, (e) => e.attrs["data-readback"] !== undefined)[0]!), /^Cancel NOT confirmed for Hold battery: it may still be on\. Check the line above\.$/);
  assert.equal(text(all(rt, (e) => e.attrs["data-line"] === "answer")[0]!), "Not changed: the plan changed since you looked. Look again and try once more.");
});

test("why nothing can be started is always in view, and the chips are gone then", () => {
  const nc = open(SCENES.notConfirmed!).tree();
  assert.equal(text(all(nc, (e) => e.attrs["data-notice"] === "overrides")[0]!), "The override limits have not been confirmed, so no override can be started. Confirm them on the Geek dashboard.");
  assert.equal(all(nc, (e) => e.attrs["data-act"] === "start").length, 0);
  const un = open(SCENES.unreadable!).tree();
  assert.equal(text(all(un, (e) => e.attrs["data-notice"] === "overrides")[0]!), "Overrides cannot be read, so ECCO will not start a charge or an export.");
  const none = open(SCENES.none!).tree();
  assert.equal(text(all(none, (e) => e.attrs["data-notice"] === "overrides")[0]!), "Overrides are not installed here.");
  assert.equal(all(none, (e) => e.attrs["data-panel"] === "overrides").length, 1, "the panel still says so; nothing is silent");
});

test("the Start-button statement is the data-driven one: the old paragraph is nowhere, the cautious statement shows when the firmware is not R1", () => {
  const old = open(SCENES.oldFirmware!).tree();
  assert.match(text(old), /ECCO's own starts are held back\. Until the R1 firmware is running, this does not stop a press of the dongle's own Start button\./);
  assert.doesNotMatch(text(old), /Partial protection|can still be pressed|firmware gate \(a flash|Binding the Start button/);
  const calmText = text(open(SCENES.calm!).tree());
  assert.doesNotMatch(calmText, /Partial protection|can still be pressed|firmware gate|R1 firmware is running/);
  assert.match(calmText, /The dongle also refuses a start while this is on\./);
});

test("the reserve: the field and Set, a lowering waits for its own Confirm, Keep drops it, and the one standing line is next to the field", () => {
  const { tree, host, core } = open(SCENES.calm!);
  const field = () => all(tree(), (e) => e.attrs["data-field"] === "reserve")[0]!;
  assert.equal(isDisabled(field()), false);
  assert.equal(field().attrs["aria-label"], "Your reserve in percent, 0 to 80");
  assert.equal(isDisabled(byAct(tree(), "reserve-set")!), true, "nothing to set yet");
  fire(field(), "input", "2");
  assert.equal(text(byAct(tree(), "reserve-set")!), "Lower to 2 %");
  fire(byAct(tree(), "reserve-set")!, "click");
  assert.deepEqual(host.calls, [], "the first press of a lowering sends nothing");
  const confirm = all(tree(), (e) => e.attrs["data-notice"] === "reserve-confirm")[0]!;
  assert.match(text(confirm), /Lowering your reserve from 5 % to 2 %/);
  assert.equal(text(byAct(tree(), "reserve-confirm")!), "Confirm: set 2 %");
  assert.equal(text(byAct(tree(), "reserve-keep")!), "Keep 5 %");
  fire(byAct(tree(), "reserve-confirm")!, "click");
  assert.deepEqual(host.calls.map((c) => c.data), [{ entity_id: "script.ecco_reserve_set", variables: { value: 2, confirm: true } }]);
  // Keep
  const k = open(SCENES.calm!);
  fire(all(k.tree(), (e) => e.attrs["data-field"] === "reserve")[0]!, "input", "1");
  fire(byAct(k.tree(), "reserve-set")!, "click");
  fire(byAct(k.tree(), "reserve-keep")!, "click");
  assert.equal(all(k.tree(), (e) => e.attrs["data-notice"] === "reserve-confirm").length, 0);
  assert.deepEqual(k.host.calls, []);
  // a raise goes at once
  const up = open(SCENES.calm!);
  fire(all(up.tree(), (e) => e.attrs["data-field"] === "reserve")[0]!, "input", "20");
  fire(byAct(up.tree(), "reserve-set")!, "click");
  assert.deepEqual(up.host.calls.map((c) => c.data), [{ entity_id: "script.ecco_reserve_set", variables: { value: 20, confirm: false } }]);
  // the standing line, once, word for word, in the panel body next to the field
  const lines = all(tree(), (e) => e.attrs["data-safety"] === "reserve-line");
  assert.equal(lines.length, 1);
  assert.equal(text(lines[0]!), RESERVE_LINE);
  assert.equal((text(tree()).match(/not a guaranteed emergency reserve/g) ?? []).length, 1, "said once on the card");
  assert.equal(core.dropped, 0);
});

test("a reserve that cannot be changed says why and offers no way; the register chips and the amber warning are not on Production", () => {
  const off = open(SCENES.reserveOff!).tree();
  assert.equal(isDisabled(all(off, (e) => e.attrs["data-field"] === "reserve")[0]!), true);
  assert.equal(isDisabled(byAct(off, "reserve-set")!), true);
  assert.equal(text(all(off, (e) => e.attrs["data-line"] === "reserve-off")[0]!), "Changing your reserve is not set up here.");
  const below = open(SCENES.floorBelow!).tree();
  assert.equal(all(below, (e) => e.tag === "details" && e.attrs["data-fold"] === "reserve")[0]!.bound["?open"], true, "the floor note opens the reserve panel");
  assert.equal(text(all(below, (e) => e.attrs["data-line"] === "reserve-note")[0]!), "The inverter's own floor is below your reserve, so your reserve is a planning limit only.");
  assert.doesNotMatch(text(below), /register|Registers|Warning on|Warning off/i);
  // switched off by configuration
  const hidden = open(SCENES.calm!, { ...CFG, reserve_panel: false }).tree();
  assert.equal(all(hidden, (e) => e.attrs["data-panel"] === "reserve").length, 0);
  assert.equal(all(hidden, (e) => e.attrs["data-safety"] === "reserve-line").length, 0);
});

test("the answer to a reserve change, read back against the helper", () => {
  const { tree, host } = open(SCENES.calm!);
  fire(all(tree(), (e) => e.attrs["data-field"] === "reserve")[0]!, "input", "20");
  fire(byAct(tree(), "reserve-set")!, "click");
  assert.match(text(all(tree(), (e) => e.attrs["data-line"] === "reserve-request")[0]!), /^Sent: set your reserve to 20 %\. Waiting for Home Assistant's answer\.$/);
  host.state.states = withStates(host.state.states, [[RESULT_ID, TEXT.ok(20, 5)], [OWNER_ID, "20", { min: 0, max: 80 }], ["sensor.ecco_plan_effective_reserve", "20"]]);
  assert.equal(text(all(tree(), (e) => e.attrs["data-line"] === "reserve-request")[0]!), "Sent: set your reserve to 20 %. Confirmed: your reserve reads 20 %.");
});

test("every handler, in every scene, reaches the core and every call it sends passes the allow-list", () => {
  for (const [name, s] of Object.entries(SCENES)) {
    const { tree, host, core } = open(s);
    for (const el of all(tree(), (e) => Object.keys(e.bound).some((k) => k.startsWith("@")))) {
      if (isDisabled(el)) continue;
      if (el.bound["@click"]) fire(el, "click");
      if (el.tag === "input") fire(el, "input", "20");
      if (el.tag === "details") fire(el, "toggle", undefined, { open: true });
    }
    assert.equal(core.dropped, 0, name);
    for (const c of host.calls) assert.equal(isAllowedCall(c), true, `${name}: ${JSON.stringify(c)}`);
  }
});

test("a hand-built bad call is dropped and counted, never sent", () => {
  const { core, host } = open(SCENES.calm!);
  for (const bad of [
    { domain: "script", service: "turn_on", data: { entity_id: "script.ecco_plan_override_start", variables: { kind: "skip_tonight", expiry_min: 60 } } },
    { domain: "input_number", service: "set_value", data: { entity_id: "input_number.ecco_minimum_reserve_soc", value: 3 } },
    { domain: "button", service: "press", data: { entity_id: "button.ecco_clock_dongle_stop_grid_charging" } },
  ]) assert.equal(core.send(bad), false);
  assert.equal(core.dropped, 3);
  assert.deepEqual(host.calls, []);
});

test("the text of every scene passes the Production lint; no END, no Force, no Accept, no STOP and no register word", () => {
  for (const [name, s] of Object.entries(SCENES)) {
    const t = open(s).tree();
    for (const x of [...texts(t), ...controlNames(t)]) assert.deepEqual(productionViolations(x), [], `${name}: "${x}"`);
    assert.doesNotMatch(text(t), /Force|Accept|STOP GRID|Arm Recovery|Restore Original|register/i, name);
  }
  assert.deepEqual(lintCopy({ ...copy }), []);
});

test("the card reads only the configured entities and the plan backend's fixed ones; all are entity ids", () => {
  const core = new ControlsCore(fakeHost({}));
  assert.deepEqual(core.ids(), [], "nothing before a configuration");
  core.setConfig(CFG);
  const ids = core.ids();
  for (const must of [OWNER_ID, "script.ecco_plan_override_start", "script.ecco_reserve_set", "sensor.ecco_plan_effective_reserve", INHIBIT, CONTRACT, "input_text.ecco_plan_last_result", "sensor.ecco_start_inhibit_sync_state"]) assert.ok(ids.includes(must), must);
  assert.equal(new Set(ids).size, ids.length);
  for (const id of ids) assert.match(id, /^[a-z_]+\.[a-z0-9_]+$/);
  assert.ok(FIXED_IDS.length > 30);
});

test("configuration: a plain Error names the first problem; the stub is valid", () => {
  assert.throws(() => normaliseConfig(null), /invalid configuration/);
  assert.throws(() => normaliseConfig({ plan: "x" }), /plan must be a mapping/);
  assert.throws(() => normaliseConfig({ plan: { reserve: "nope" } }), /plan\.reserve must be an entity id/);
  assert.throws(() => normaliseConfig({ sources: { r1_contract: 5 } }), /sources\.r1_contract/);
  assert.throws(() => normaliseConfig({ reserve_panel: "yes" }), /reserve_panel must be true or false/);
  assert.throws(() => normaliseConfig({ surface: "wall" }), /surface must be/);
  assert.doesNotThrow(() => normaliseConfig(STUB_CONFIG));
  assert.doesNotThrow(() => normaliseConfig({}));
});

test("the owner opens and closes each panel's controls; the choice is kept", () => {
  const { tree, core } = open(SCENES.calm!);
  const fold = (n: string) => all(tree(), (e) => e.tag === "details" && e.attrs["data-fold"] === n)[0]!;
  assert.equal(fold("overrides").bound["?open"], false);
  fire(fold("overrides"), "toggle", undefined, { open: true });
  assert.equal(core.openOverrides, true);
  assert.equal(fold("overrides").bound["?open"], true);
  fire(fold("overrides"), "toggle", undefined, { open: false });
  assert.equal(fold("overrides").bound["?open"], false);
  fire(fold("reserve"), "toggle", undefined, { open: true });
  assert.equal(fold("reserve").bound["?open"], true);
});

test("a time tick is asked for only while an override is on", () => {
  assert.equal(open(SCENES.calm!).core.needsTick(), false);
  assert.equal(open(SCENES.holdOn!).core.needsTick(), true);
  assert.equal(open(SCENES.none!).core.needsTick(), false);
});
