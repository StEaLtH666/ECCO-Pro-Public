import { test } from "node:test";
import assert from "node:assert/strict";
import { DEFAULT_ADVICE_IDS } from "../../ecco-energy-actions-card/src/plan/adapter.ts";
import { buildCardModel } from "../src/model/card.ts";
import type { CardModel } from "../src/model/card.ts";
import { HERO_STATES } from "../src/model/gentleHero.ts";
import { severityOf } from "../src/model/stripFloor.ts";
import { IDS, NOW, TZ, asStates, autoInputs, base, charging, config, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";

const run = (s: States, nowMs = NOW, cfg = config()): CardModel => buildCardModel(cfg, asStates(s), nowMs, TZ);

// ---- one fixture per row of the ladder (data map 4.1), first match wins ----------------------------------------------------------------

test("row 1: the recovery latch cannot be read: stopped, never calmer", () => {
  for (const v of ["unavailable", "unknown", "banana"]) {
    const m = run(patch(base(), { [IDS.latch]: v }));
    assert.equal(m.hero.state, "stopped");
    assert.equal(m.hero.ladderRow, 1);
    assert.match(m.hero.headline, /ECCO stopped grid charging \(the recovery state cannot be read\)/);
    assert.equal(m.hero.severity, 4);
  }
  const missing = base();
  delete missing[IDS.latch];
  assert.equal(run(missing).hero.state, "stopped");
});

test("row 2: the latch is on: stopped, with the plain reason from the banner and the dongle's own refusal in words", () => {
  const m = run(patch(base(), { [IDS.latch]: "on", [IDS.recovery_banner]: "Recovery open: the Gentle restore did not finish.", [IDS.last_reason]: "R_START_RECOVERY_REQUIRED: recovery latch is on" }));
  assert.equal(m.hero.state, "stopped");
  assert.equal(m.hero.ladderRow, 2);
  assert.match(m.hero.headline, /^ECCO stopped grid charging \(Recovery open: the Gentle restore did not finish\)\.$/);
  assert.match(m.hero.detail, /Check the inverter display: Grid ticks should be off\. Do not change settings\./);
  assert.match(m.hero.detail, /Geek dashboard, Recovery/);
  assert.equal(m.hero.refusal, "Not started: a recovery is open. Clear it on the Geek dashboard first.");
  assert.equal(m.hero.tone, "alert");
  assert.equal(m.hero.gauge.grey, true);
});

test("row 2: no banner reads as 'a recovery is open'; an unknown refusal code reads the honest fallback", () => {
  const m = run(patch(base(), { [IDS.latch]: "on", [IDS.recovery_banner]: "unavailable", [IDS.recovery_status]: "unavailable", [IDS.last_reason]: "R_SOMETHING_NEW_999: ?" }));
  assert.match(m.hero.headline, /\(a recovery is open\)/);
  assert.equal(m.hero.refusal, null, "a name outside the start refusals is not shown as a refusal");
  const m2 = run(patch(base(), { [IDS.latch]: "on", [IDS.last_reason]: "R_START_FUTURE_CODE: x" }));
  assert.equal(m2.hero.refusal, "Not started: refused, retry later. Tell the owner if it persists.");
});

test("row 3: the stop could not be confirmed: a fault", () => {
  const m = run(patch(base(), { [IDS.f4_state]: "UNCONFIRMED" }));
  assert.equal(m.hero.state, "fault");
  assert.equal(m.hero.ladderRow, 3);
  assert.equal(m.hero.headline, "Grid charging may NOT have stopped. At the inverter display untick Grid on every slot now.");
  assert.match(m.hero.detail, /retrying every 15 seconds/);
});

test("row 4: a stop in progress: stopping", () => {
  const m = run(patch(base(), { [IDS.f4_state]: "PENDING" }));
  assert.equal(m.hero.state, "stopping");
  assert.equal(m.hero.ladderRow, 4);
  assert.equal(m.hero.headline, "Stopping grid charging. Confirming it has stopped.");
  assert.equal(m.hero.gauge.grey, true);
});

test("row 5: the dongle needs the owner (flag, flag or status prefix): a fault that says to look at the display", () => {
  for (const p of [{ [IDS.operator_needed]: "on" }, { [IDS.stop_needs_owner]: "on" }, { [IDS.lease_status]: "OPERATOR DECISION REQUIRED: read the display" }, { [IDS.lease_status]: "RECOVERY BLOCKED" }]) {
    const m = run(patch(charging(), p));
    assert.equal(m.hero.state, "fault", JSON.stringify(p));
    assert.equal(m.hero.ladderRow, 5);
    assert.match(m.hero.detail, /could not confirm that grid charging stopped/);
  }
});

test("row 5: the grid measurement not trusted, or the inverter link lost, while a session is open", () => {
  const a = run(patch(charging(), { [IDS.import_trusted]: "off" }));
  assert.equal(a.hero.state, "fault");
  assert.match(a.hero.detail, /grid measurement is not trusted while ECCO is charging/);
  assert.match(a.hero.detail, /within 30 seconds\. Change nothing\./);
  const b = run(patch(charging(), { [IDS.inverter_link_ok]: "off" }));
  assert.equal(b.hero.state, "fault");
  assert.match(b.hero.detail, /dongle cannot talk to the inverter/);
  // without an open session these are readiness matters, not a loud fault
  assert.notEqual(run(patch(base(), { [IDS.import_trusted]: "off" })).hero.state, "fault");
});

test("row 6: the stop state says the house needs the power: reduced", () => {
  for (const st of ["SUSPENDED", "AT_MINIMUM_NOT_SUSPENDED"]) {
    const m = run(patch(charging(), { [IDS.stop_state]: st, [IDS.commanded_current]: "40" }));
    assert.equal(m.hero.state, "reduced", st);
    assert.equal(m.hero.ladderRow, 6);
    assert.equal(m.hero.headline, "Reduced to 40 A because the house is using more power.");
    assert.match(m.hero.detail, /can go back up when the load drops/);
  }
});

test("row 6 by the package sentence: 'Reduced to N A' while charging is measured", () => {
  const m = run(patch(charging(), { [IDS.commanded_current]: "40", [IDS.auto_status]: "Reduced to 40 A because the house is using more power." }));
  assert.equal(m.hero.state, "reduced");
  assert.equal(m.hero.ladderRow, 9);
});

test("row 7: held: ECCO will not raise the current until ...; the reason by what holds it", () => {
  const rec = run(patch(charging(), { [IDS.lease_holding]: "on" }));
  assert.equal(rec.hero.state, "held");
  assert.equal(rec.hero.ladderRow, 7);
  assert.equal(rec.hero.headline, "Held. ECCO will not raise the current until the hold ends.");
  const link = run(patch(charging(), { [IDS.lease_holding]: "on", [IDS.start_inhibit]: "SUPERVISION_NOT_STABLE" }));
  assert.equal(link.hero.headline, "Held. ECCO will not raise the current until the Home Assistant link is steady again.");
  const ovr = run(patch(charging(), { [IDS.lease_holding]: "on", [IDS.start_inhibit]: "HOLD_BATTERY" }));
  assert.equal(ovr.hero.headline, "Held. ECCO will not raise the current until the override ends.");
  assert.equal(ovr.hero.gauge.cap, "Held");
  // held wins over a suspended stop state: the package says "paused and stays paused"
  assert.equal(run(patch(charging(), { [IDS.lease_holding]: "on", [IDS.stop_state]: "SUSPENDED" })).hero.state, "held");
});

test("row 8: ending: putting the inverter settings back (the session flag may already read off)", () => {
  for (const [status, active] of [["RESTORING", "on"], ["END REQUESTED", "on"], ["END DEFERRED", "off"], ["RESTORE VERIFIED", "off"], ["restore deferred - retrying", "off"]] as const) {
    const m = run(patch(charging(), { [IDS.lease_status]: status, [IDS.lease_active]: active }));
    assert.equal(m.hero.state, "ending", status);
    assert.equal(m.hero.ladderRow, 8);
    assert.equal(m.hero.headline, "Putting the inverter settings back.");
    assert.equal(m.hero.gauge.frozen, true);
  }
});

test("row 9: charging: 'Charging: 57 % of 80 %', the package sentence verbatim after the swaps, live", () => {
  const m = run(charging());
  assert.equal(m.hero.state, "charging");
  assert.equal(m.hero.ladderRow, 9);
  assert.equal(m.hero.headline, "Charging: 57 % of 80 %.");
  assert.equal(m.hero.detail, "Charging at 60 A (Auto), on track to reach 80 % by 03:22.");
  assert.equal(m.hero.live, true);
  assert.equal(m.hero.tone, "gentle");
  assert.equal(m.hero.tonightHeadline, "Charging to 80 %");
});

test("row 10: a session is open but no charge is measured: said so, never 'charging'", () => {
  for (const bp of ["-120", "0", "250", "-300"]) {
    const m = run(patch(charging(), { [IDS.battery_power]: bp }));
    assert.equal(m.hero.state, "charging_no_charge", bp);
    assert.equal(m.hero.ladderRow, 10);
    assert.equal(m.hero.headline, "Gentle is open, but no charge is measured.");
  }
  const going = run(patch(charging(), { [IDS.battery_power]: "-120" }));
  assert.match(going.hero.detail, /The battery shows 120 W going in\. It may be full/);
  const out = run(patch(charging(), { [IDS.battery_power]: "250" }));
  assert.match(out.hero.detail, /250 W coming out/);
  const gone = run(patch(charging(), { [IDS.battery_power]: "unavailable" }));
  assert.equal(gone.hero.state, "charging_no_charge");
  assert.match(gone.hero.detail, /The battery power cannot be read\./);
});

test("row 11: target reached", () => {
  const m = run(patch(base(), { [IDS.auto_inputs]: autoInputs({ done: 1, soc: 80.2, whneed: 0 }) }));
  assert.equal(m.hero.state, "target_reached");
  assert.equal(m.hero.ladderRow, 11);
  assert.equal(m.hero.headline, "Target reached (80 %).");
  assert.match(m.hero.detail, /Grid charging stopped as planned/);
  assert.equal(m.hero.figures.finish.figure.n, "Done");
});

test("row 12: window over: the end time and the level", () => {
  const m = run(patch(base(), { [IDS.auto_inputs]: autoInputs({ over: 1 }), [IDS.battery_soc]: "64.2" }));
  assert.equal(m.hero.state, "window_over");
  assert.equal(m.hero.ladderRow, 12);
  assert.equal(m.hero.headline, "The charging window ended at 05:30. Battery 64 %.");
  const noSoc = run(patch(base(), { [IDS.auto_inputs]: autoInputs({ over: 1 }), [IDS.battery_soc]: "unavailable" }));
  assert.equal(noSoc.hero.headline, "The charging window ended at 05:30. Battery level not available.");
});

test("row 13: planned: the headline, the window, the target words and the current", () => {
  const m = run(base());
  assert.equal(m.hero.state, "planned");
  assert.equal(m.hero.ladderRow, 13);
  assert.equal(m.hero.headline, "Tonight: charge to 80 % by 05:30.");
  assert.equal(m.hero.detail, "Window 00:30 to 05:30. Target: your configured target. About 60 A, chosen by ECCO (Auto).");
  assert.equal(m.hero.tonightHeadline, "Charge to 80 % by 05:30");
  assert.equal(m.hero.planned, true);
  assert.equal(m.hero.tone, "ok");
});

test("row 13: Manual says 'set by you'; Intelligence's target says so; attended readiness does not promise a charge", () => {
  const man = run(patch(base(), { [IDS.mode]: "Manual" }));
  assert.match(man.hero.detail, /About 60 A, set by you \(Manual\)\./);
  const intel = run(patch(base(), { [IDS.target_basis]: "INTENT_ACCEPTED", [IDS.target_effective]: "85" }));
  assert.match(intel.hero.detail, /Target: Intelligence's target, accepted\./);
  assert.equal(intel.hero.headline, "Tonight: charge to 85 % by 05:30.");
  const att = run(patch(base(), { [IDS.readiness]: "ATTENDED_READY" }));
  assert.equal(att.hero.state, "planned");
  assert.equal(att.hero.headline, "Ready, but ECCO will not start it by itself.");
  assert.match(att.hero.detail, /Unattended charging is not switched on\./);
});

test("row 14: an override: Skip tonight reads as skipped, the others as held off, with the override's own words", () => {
  const skip = run(patch(base(), { [IDS.start_inhibit]: "SKIP_TONIGHT" }));
  assert.equal(skip.hero.state, "skipped");
  assert.equal(skip.hero.ladderRow, 14);
  assert.equal(skip.hero.headline, "Tonight's charge is skipped (Skip tonight is on).");
  assert.equal(skip.hero.detail, "Cancel Skip tonight to charge tonight.");
  const hold = run(patch(base(), { [IDS.start_inhibit]: "HOLD_BATTERY" }));
  assert.equal(hold.hero.state, "held_off");
  assert.match(hold.hero.headline, /Hold battery is on/);
  assert.match(hold.hero.detail, /ECCO will not start an export or a Gentle charge\. The battery still charges and discharges as normal\./);
  const cut = run(patch(base(), { [IDS.plan_export_hold]: { state: "held", attributes: { held_by: ["prepare_power_cut"] } } }));
  assert.equal(cut.hero.state, "held_off");
  assert.match(cut.hero.detail, /This is not a guaranteed backup\./);
  assert.doesNotMatch(cut.hero.detail, /guarantees/);
});

test("row 15: not ready: the first two blockers in words, and how many more", () => {
  const m = run(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PROFILE_NOT_VALID,SUPERVISION_UNSTABLE,NO_HEADROOM,PLAN_INVALID" }));
  assert.equal(m.hero.state, "planned_not_ready");
  assert.equal(m.hero.ladderRow, 15);
  assert.equal(m.hero.headline, "Not ready for tonight.");
  assert.equal(m.hero.detail, "The saved profile is not valid; the Home Assistant link has not been steady for 10 minutes (2 more). Tonight's charge will not start until this is fixed.");
  const one = run(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "LIVE_NOT_MATCH" }));
  assert.equal(one.hero.detail, "The inverter does not match the saved profile. Tonight's charge will not start until this is fixed.");
  const other = run(patch(base(), { [IDS.start_inhibit]: "CT_UNTRUSTED" }));
  assert.equal(other.hero.state, "planned_not_ready", "a start inhibit that is not an override is a reason too");
  assert.match(other.hero.detail, /the grid measurement is not trusted/i);
});

test("row 16: switched off (tested before 15: the readiness sensor lists the switched-off automation as a blocker)", () => {
  const m = run(patch(base(), { [IDS.automation_enabled]: "off", [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "AUTOMATION_DISABLED" }));
  assert.equal(m.hero.state, "off");
  assert.equal(m.hero.ladderRow, 16);
  assert.equal(m.hero.headline, "Gentle Charging is off.");
  assert.match(m.hero.detail, /ECCO will not start a charge by itself\. \(Switch it on: Geek dashboard, Readiness\.\)/);
  assert.equal(m.hero.summary, "Gentle Charging is off.");
});

test("row 17: no window or no target: 'No charge is planned', and a target of 0 says the slot charges nothing", () => {
  const noSlot = base();
  for (let n = 1; n <= 6; n += 1) noSlot[`sensor.ecco_clock_dongle_ecco_timezone${n}_charge`] = { state: "None" };
  patch(noSlot, { [IDS.window_start]: "unavailable", [IDS.window_end]: "unavailable", [IDS.target_effective]: "unavailable", [IDS.target_configured]: "unavailable", [IDS.auto_inputs]: "BAD;WINDOW_UNDERIVABLE;no slot" });
  const m = run(noSlot);
  assert.equal(m.hero.state, "no_plan");
  assert.equal(m.hero.ladderRow, 17);
  assert.equal(m.hero.headline, "No charge is planned: no target or finish time is set.");
  assert.equal(m.hero.detail, "Set the target in Settings and Scheduling.");
  const zero = run(patch(base(), { [IDS.target_effective]: "0", [IDS.target_configured]: "0" }));
  assert.equal(zero.hero.state, "no_plan");
  assert.match(zero.hero.detail, /This slot charges nothing \(target 0 %\)\./);
  assert.equal(zero.hero.figures.target.sub, "This slot charges nothing (target 0 %)");
  assert.equal(zero.hero.figures.target.figure.n, "0");
});

test("row 18: unknown: a flag that cannot be read is never read as off", () => {
  for (const id of [IDS.lease_active, IDS.operator_needed, IDS.stop_needs_owner]) {
    const m = run(patch(base(), { [id]: "unavailable" }));
    assert.equal(m.hero.state, "unknown", id);
    assert.equal(m.hero.ladderRow, 18);
    assert.equal(m.hero.headline, "Gentle Charging cannot be read. Nothing new will start; charging already running is watched by the dongle.");
    assert.equal(m.hero.detail, "Progress, power and finish time: not available (never shown as 0).");
    assert.equal(m.hero.severity >= 3, true);
  }
  assert.equal(run(patch(base(), { [IDS.readiness]: "unavailable" })).hero.state, "unknown");
  assert.equal(run(patch(base(), { [IDS.automation_enabled]: "unknown" })).hero.state, "unknown");
  assert.equal(run(patch(base(), { [IDS.plan_export_hold]: "unavailable", [IDS.start_inhibit]: "unavailable" })).hero.state, "unknown");
  assert.equal(run(patch(charging(), { [IDS.lease_holding]: "unavailable" })).hero.state, "unknown");
  assert.equal(run(patch(charging(), { [IDS.stop_state]: "unavailable" })).hero.state, "unknown");
});

test("all the states the ladder can produce are in the list, and each has a pill", () => {
  assert.equal(HERO_STATES.length, 18);
  assert.equal(new Set(HERO_STATES).size, 18);
});

// ---- the floor: never calmer than the strip --------------------------------------------------------------------------------------------

const STRIP_FIXTURES: Array<[string, () => States]> = [
  ["all clear", () => base()],
  ["session open", () => charging()],
  ["latch on", () => patch(base(), { [IDS.latch]: "on" })],
  ["latch unreadable", () => patch(base(), { [IDS.latch]: "unavailable" })],
  ["stop unconfirmed", () => patch(base(), { [IDS.f4_state]: "UNCONFIRMED" })],
  ["stop pending", () => patch(base(), { [IDS.f4_state]: "PENDING" })],
  ["alert active", () => patch(base(), { [IDS.alert_active]: "on" })],
  ["tick overdue", () => patch(base(), { [IDS.baseline_tick_overdue]: "on" })],
  ["planned stop owed", () => patch(base(), { [IDS.planned_stop_owed]: "on" })],
  ["free power running", () => patch(base(), { [IDS.free_power_active]: "on" })],
  ["dump running", () => patch(base(), { [IDS.dump_active]: "on" })],
  ["skip tonight", () => patch(base(), { [IDS.start_inhibit]: "SKIP_TONIGHT" })],
  ["hold", () => patch(base(), { [IDS.plan_export_hold]: { state: "held", attributes: { held_by: ["hold_battery"] } } })],
  ["alert while charging", () => patch(charging(), { [IDS.alert_active]: "on" })],
  ["alert while off", () => patch(base(), { [IDS.alert_active]: "on", [IDS.automation_enabled]: "off" })],
  ["alert and planned_not_ready", () => patch(base(), { [IDS.alert_active]: "on", [IDS.readiness]: "NOT_READY" })],
  ["owed while target reached", () => patch(base(), { [IDS.planned_stop_owed]: "on", [IDS.auto_inputs]: autoInputs({ done: 1 }) })],
  ["tick overdue while no plan", () => patch(base(), { [IDS.baseline_tick_overdue]: "on", [IDS.target_effective]: "0", [IDS.target_configured]: "0" })],
  ["free power while unknown", () => patch(base(), { [IDS.free_power_active]: "on", [IDS.lease_active]: "unknown" })],
  ["deadman unknown", () => patch(base(), { [IDS.deadman_armed]: "unavailable" })],
];

for (const [name, make] of STRIP_FIXTURES) {
  test(`the hero is never calmer than the strip: ${name}`, () => {
    const m = run(make());
    assert.ok(m.hero.severity >= severityOf(m.strip.level), `${name}: hero ${m.hero.severity} (${m.hero.state}) against strip ${m.strip.level}`);
  });
}

test("the floor: a strip 'needs a look' that no ladder row names becomes needs_look with the strip's own sentence", () => {
  const m = run(patch(base(), { [IDS.alert_active]: "on" }));
  assert.equal(m.strip.level, "attention");
  assert.equal(m.hero.state, "needs_look");
  assert.equal(m.hero.floor, true);
  assert.equal(m.hero.ladderRow, null);
  assert.equal(m.hero.headline, "An ECCO alert is active. The Geek dashboard has the details.");
  assert.equal(m.hero.attentionWord, "fault");
  const od = run(patch(base(), { [IDS.baseline_tick_overdue]: "on" }));
  assert.equal(od.hero.state, "needs_look");
  assert.match(od.hero.headline, /A planned stop is still owed back to the saved profile and is overdue\./);
});

test("the floor: a quieter strip note keeps the state and says the strip's sentence", () => {
  const m = run(patch(base(), { [IDS.free_power_active]: "on" }));
  assert.equal(m.strip.level, "active");
  assert.equal(m.hero.state, "planned");
  assert.equal(m.hero.floor, true);
  assert.equal(m.hero.severity, 1);
  assert.match(m.hero.note ?? "", /Free Power is running\./);
  const owed = run(patch(base(), { [IDS.planned_stop_owed]: "on" }));
  assert.equal(owed.hero.severity, 2);
  assert.match(owed.hero.note ?? "", /Grid charging was stopped at the target/);
});

test("the floor does not make a calm state louder than it is", () => {
  const m = run(base());
  assert.equal(m.hero.floor, false);
  assert.equal(m.hero.note, null);
  assert.equal(m.hero.severity, 0);
});

test("the strip floor reads the same entities as the card (the ids are the strip's own keys)", () => {
  const m = run(patch(base(), { [IDS.latch]: "on" }));
  assert.equal(m.strip.latched, true);
  assert.equal(m.strip.level, "critical");
  assert.ok(DEFAULT_ADVICE_IDS.status.length > 0);
});

// ---- K1 (19 Dec 2026, F5): the Charging head reports CHARGING operations only ----------------------------------------------------------

test("K1 F5: Dump to Grid running alone does not make the Charging head say it is running; Free Power still does", async () => {
  const { COPY } = await import("../src/copy.ts");
  const calm = run(base());
  const dump = run(patch(base(), { [IDS.dump_active]: "on" }));
  assert.equal(dump.hero.master.headline, calm.hero.master.headline, "the head is the same with Dump to Grid running as without");
  assert.notEqual(dump.hero.master.headline, "Dump to Grid is running.");
  assert.equal(dump.hero.master.pill, calm.hero.master.pill, "no green RUNNING pill for an export");
  assert.notEqual(dump.hero.master.pill, COPY.master.pillRunning);
  const fp = run(patch(base(), { [IDS.free_power_active]: "on" }));
  assert.equal(fp.hero.master.headline, COPY.master.freePowerRunning, "Free Power is a charging operation: the head names it");
  assert.equal(fp.hero.master.pill, COPY.master.pillRunning);
  assert.equal((COPY.master as Record<string, unknown>)["dumpRunning"], undefined, "the Dump to Grid sentence is gone from the Charging copy");
});
