// UI5 lane C (decision D3, owner items 5 and 7): the status strip is calm ("Protection on") while only Gentle automation is off, and no longer lists the readiness blockers, so this page says
// them in plain words ("To switch on automatic charging you need: ..."). The Charging hero is never calmer than the strip: with automation ON and Gentle not ready the strip is a Note, and
// the hero must say at least that. These tests read the strip's own derivation through the card's floor (the same entities, the same bundle).
import { test } from "node:test";
import assert from "node:assert/strict";
import { buildCardModel } from "../src/model/card.ts";
import type { CardModel } from "../src/model/card.ts";
import { IDS, TZ, asStates, autoInputs, base, config, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";
import { violations } from "./support/lint.ts";

const D14 = Date.parse("2026-12-14T02:10:00Z");
const run = (s: States, now = D14): CardModel => buildCardModel(config(), asStates(s), now, TZ);

const OFF = (): States =>
  patch(base(), {
    [IDS.automation_enabled]: "off",
    [IDS.readiness]: "NOT_READY",
    [IDS.readiness_blockers]: "AUTOMATION_DISABLED,PLAN_INVALID,LEGACY_NOT_RETIRED,OWNER_NOT_PRESENT",
  });

test("automation off and nothing else wrong: the strip is the calm Protection on posture, the hero is Off and quiet, and the page says what switching on needs", () => {
  const m = run(OFF());
  assert.equal(m.strip.level, "ok");
  assert.equal(m.strip.levelLabel, "Protection on");
  assert.equal(m.hero.state, "off");
  assert.equal(m.hero.severity, 0);
  assert.equal(m.hero.floor, false, "the hero is not calmer than the strip: they are both calm");
  assert.equal(m.hero.note, null);
  assert.equal(m.hero.tone, "neutral");
  const need = m.hero.inUse.switchOn;
  assert.ok(need && need.items.length >= 3);
  assert.equal(need?.items[0], "Gentle automation switched on");
  assert.match(need?.items.join(" ") ?? "", /commissioning session opened by you/);
});

test("automation ON and Gentle not ready: the strip is a Note and the hero is never calmer (a finished or over charge says the strip's sentence too)", () => {
  const notReady = (extra: Record<string, string>): States => patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PROFILE_NOT_VALID", ...extra });
  const calm = run(notReady({}));
  assert.equal(calm.strip.level, "notice");
  assert.equal(calm.hero.state, "planned_not_ready");
  assert.ok(calm.hero.severity >= 2);
  for (const extra of [{ [IDS.auto_inputs]: autoInputs({ done: 1, soc: 80.2, whneed: 0 }) }, { [IDS.auto_inputs]: autoInputs({ over: 1 }), [IDS.battery_soc]: "64.2" }]) {
    const m = run(notReady(extra));
    assert.equal(m.strip.level, "notice");
    assert.ok(["target_reached", "window_over"].includes(m.hero.state), m.hero.state);
    assert.ok(m.hero.severity >= 2, `${m.hero.state}: the hero reads at least the strip's Note`);
    assert.equal(m.hero.floor, true);
    assert.ok(m.hero.note && m.hero.note.length > 0, "the strip's own sentence is on the card");
    assert.deepEqual(violations(m.hero.note ?? ""), [], m.hero.note ?? "");
    assert.notEqual(m.hero.tone, "ok");
    assert.doesNotMatch(m.hero.note ?? "", /all clear|everything is fine/i);
  }
});

test("a real alarm beside the calm posture still wins: the strip and the hero both say it", () => {
  for (const extra of [{ [IDS.alert_active]: "on" }, { [IDS.f4_state]: "UNCONFIRMED" }, { [IDS.latch]: "on" }, { [IDS.start_inhibit]: "PROFILE_NOT_VALID" }]) {
    const m = run(patch(OFF(), extra));
    assert.notEqual(m.strip.levelLabel, "Protection on", JSON.stringify(extra));
    assert.ok(m.hero.severity >= 2, `${JSON.stringify(extra)}: ${m.hero.state}`);
  }
});

test("the strip's posture never hides a safety blocker: with a safety blocker beside AUTOMATION_DISABLED the strip is not Protection on", () => {
  const m = run(patch(OFF(), { [IDS.readiness_blockers]: "AUTOMATION_DISABLED,PROFILE_NOT_VALID" }));
  assert.notEqual(m.strip.levelLabel, "Protection on");
  // and this page still lists both things you need
  assert.deepEqual(m.hero.inUse.switchOn?.items, ["Gentle automation switched on", "a valid saved profile"]);
});

test("readiness that cannot be read: the page does not pretend; it says a readable readiness status is needed", () => {
  const m = run(patch(OFF(), { [IDS.readiness_blockers]: "unavailable" }));
  assert.deepEqual(m.hero.inUse.switchOn?.items, ["a readable readiness status"]);
});
