import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCardModel } from "../src/model/card.ts";
import type { CardModel } from "../src/model/card.ts";
import { safeSentence } from "../src/model/gentleHero.ts";
import { DEFAULT_ADVICE_IDS } from "../../ecco-energy-actions-card/src/plan/adapter.ts";
import { IDS, NOW, TZ, asStates, autoInputs, base, charging, config, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";

const run = (s: States): CardModel => buildCardModel(config(), asStates(s), NOW, TZ);

test("layer 1 is the package sentence, verbatim after the wording swaps", () => {
  assert.equal(run(charging()).hero.why.layer1, "Charging at 60 A (Auto), on track to reach 80 % by 03:22.");
  assert.equal(run(base()).hero.why.layer1, "Ready: will charge to 80 % by 05:30, about 60 A (Auto).");
  assert.equal(safeSentence("Target reached (80%)."), "Target reached (80 %).");
  assert.equal(safeSentence("The lease is active at 60 A (Auto), but no battery charge is measured (-120 W)."), "The charge session is open at 60 A (Auto), but no battery charge is measured (-120 W).");
});

test("layer 1 never carries a word Production forbids: a sentence that still breaks the lint is replaced, not shown", () => {
  assert.equal(safeSentence("Check the Grid ticks of the TOU slots on the inverter display; do not press END."), null);
  assert.equal(safeSentence("The stop of the grid charge source could not be written. do not press END"), null);
  assert.equal(safeSentence("register 230 is 5 A"), "Charge current is 5 A");
  const m = run(patch(charging(), { [IDS.auto_status]: "Check the Grid ticks of the TOU slots on the inverter display; do not press END." }));
  assert.equal(m.hero.why.layer1, "The full status sentence is on the Geek dashboard.");
  assert.equal(m.hero.sentence, null);
  // and when the sentence cannot be read at all
  const gone = run(patch(charging(), { [IDS.auto_status]: "unavailable" }));
  assert.equal(gone.hero.why.layer1, "The Gentle charge status is not available.");
  assert.equal(gone.hero.detail, "Charging at 60 A (Auto).");
});

test("layer 2: why this current, the window and the aim, the house figure", () => {
  const m = run(charging());
  assert.deepEqual(m.hero.why.layer2, [
    "ECCO is asking for 60 A, the lowest current that still finishes by 05:15.",
    "The window is 00:30 to 05:30; ECCO aims to finish by 05:15.",
    "It allows for the house using about 1.4 kW (the larger of now and the last 15 minutes).",
  ]);
  // the cap below the need
  const limited = run(charging({ [IDS.auto_inputs]: autoInputs({ needa: 120, capa: 60 }) }));
  assert.equal(limited.hero.why.layer2[0], "ECCO is asking for 60 A, limited by the house import limit.");
  // the need at or below the lowest allowed current
  const gentlest = run(charging({ [IDS.auto_inputs]: autoInputs({ needa: 5, capa: 110, lo: 5 }) }));
  assert.equal(gentlest.hero.why.layer2[0], "ECCO is asking for 60 A, the gentlest allowed current.");
  assert.equal(run(charging({ [IDS.auto_inputs]: autoInputs({ house: 900 }) })).hero.why.layer2[2], "It allows for the house using about 0.9 kW (the larger of now and the last 15 minutes).");
});

test("layer 2 is omitted when the law's inputs are bad or the telemetry is stale, and in states that need no explaining", () => {
  assert.equal(run(charging({ [IDS.auto_inputs]: "BAD;SOC_UNKNOWN;x" })).hero.why.layer2.length, 0);
  assert.equal(run(charging({ [IDS.telemetry_online]: "off" })).hero.why.layer2.length, 0);
  assert.equal(run(patch(base(), { [IDS.latch]: "on" })).hero.why.layer2.length, 0);
  assert.equal(run(patch(base(), { [IDS.automation_enabled]: "off" })).hero.why.layer2.length, 0);
});

test("the assumptions line states the constants as assumed, and a 100 % target adds the taper note", () => {
  const m = run(charging());
  assert.equal(m.hero.why.assumptions, "53.5 W per amp and 0.90 efficiency are assumed constants, not measured at every current.");
  const full = run(charging({ [IDS.target_effective]: "100", [IDS.target_configured]: "100", [IDS.auto_inputs]: autoInputs({ tgt: 100 }) }));
  assert.match(full.hero.why.assumptions ?? "", /The battery may take longer near full\.$/);
  // a 100 % target with no inputs still says the taper note, and nothing about constants
  const bare = run(patch(base(), { [IDS.target_effective]: "100", [IDS.target_configured]: "100", [IDS.auto_inputs]: "BAD;X;y" }));
  assert.equal(bare.hero.why.assumptions, "The battery may take longer near full.");
});

test("layer 3 appears only while the target follows Intelligence and its advice is usable; codes are never printed", () => {
  const live = (over: Record<string, string | { state: string; attributes?: Record<string, unknown> } | null> = {}): States =>
    patch(charging(), { [IDS.target_basis]: "INTENT_ACCEPTED", [DEFAULT_ADVICE_IDS.charge_target]: { state: "85", attributes: { advice: { binding_constraint: "DEMAND" }, reason_codes: ["TARGET", "SOC_NOT_FRESH", "CHANGED"] } }, ...over });
  const m = run(live());
  assert.deepEqual(m.hero.why.layer3, [
    "Intelligence's advice is limited by what the house is expected to use overnight.",
    "The target covers what the house is expected to use.",
    "The battery level reading is old.",
    "The target moved since the last advice.",
  ]);
  for (const l of m.hero.why.layer3) assert.doesNotMatch(l, /[A-Z]{2,}_[A-Z_]+/);
  // not while the configured target is in force
  assert.equal(run(patch(charging(), { [IDS.target_basis]: "CONFIGURED" })).hero.why.layer3.length, 0);
  // not when Intelligence is not usable (stale, paused, not fresh)
  for (const p of [{ [DEFAULT_ADVICE_IDS.status]: "STALE" }, { [DEFAULT_ADVICE_IDS.fresh]: "off" }, { [DEFAULT_ADVICE_IDS.paused]: "on" }]) {
    assert.equal(run(live(p)).hero.why.layer3.length, 0, JSON.stringify(p));
  }
  // an unknown code reads the honest line, once, with no code in it
  const unk = run(live({ [DEFAULT_ADVICE_IDS.charge_target]: { state: "85", attributes: { advice: { binding_constraint: "NEW_THING" }, reason_codes: ["BRAND_NEW", "ANOTHER_NEW"] } } }));
  assert.deepEqual(unk.hero.why.layer3, ["ECCO Intelligence gave a reason this card does not know."]);
});

test("the drill-down opens by itself in the states that need a look, and stays closed in a calm one", () => {
  assert.equal(run(patch(charging(), { [IDS.lease_holding]: "on" })).hero.why.open, true);
  assert.equal(run(patch(charging(), { [IDS.battery_power]: "-50" })).hero.why.open, true);
  assert.equal(run(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PLAN_INVALID" })).hero.why.open, false, "nothing to put in it for a state that is not explained");
  assert.equal(run(charging()).hero.why.open, false);
  assert.equal(run(charging()).hero.why.hasMore, true);
  assert.equal(run(charging()).hero.attentionWord, null);
  assert.equal(run(patch(charging(), { [IDS.lease_holding]: "on" })).hero.attentionWord, "held");
});

test("the Why box is drawn only where the package sentence is a true statement of the state; never beside a stop, a fault, a skip or a 'not ready'", async () => {
  const { STATE_FIXTURES } = await import("./support/states.ts");
  const shown = ["planned", "charging", "charging_no_charge", "reduced", "held", "ending", "target_reached", "window_over"];
  for (const [state, make] of STATE_FIXTURES) {
    const m = run(make());
    assert.equal(m.hero.state, state);
    assert.equal(m.hero.why.visible, shown.includes(state), state);
    if (!m.hero.why.visible) assert.equal(m.hero.why.open, false, state);
  }
  // and the stopped state keeps no calm sentence on screen: the latch fixture says "Ready: will charge ..." in the package's own text
  const stopped = run(patch(base(), { [IDS.latch]: "on" }));
  assert.equal(stopped.hero.sentence, "Ready: will charge to 80 % by 05:30, about 60 A (Auto).");
  assert.equal(stopped.hero.why.visible, false);
});

test("the cost tile is drawn in every state but the ones that stay quiet on purpose (a stop, a fault, unreadable)", async () => {
  const { STATE_FIXTURES } = await import("./support/states.ts");
  const quiet = ["stopped", "fault", "unknown", "needs_look", "stopping"]; // UI5: Off and No plan show the cost too (nothing is hidden in the off state)
  for (const [state, make] of STATE_FIXTURES) assert.equal(run(make()).hero.cost === null, quiet.includes(state), state);
});
