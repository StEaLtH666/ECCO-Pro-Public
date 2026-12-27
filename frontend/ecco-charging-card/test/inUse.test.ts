// UI5 lane C (owner items 5, 7 and 8): "In use now" against "Your manual settings". The scenario is the owner's own screenshot: Gentle Charging switched off on purpose (protection only), the
// inverter's slot 1 (00:30 to 05:30, 100 %, Grid) is what really charges the battery, and the manual pair still holds its first-run values (0 % and 07:00). The page must say which is
// which, say what is in use, hide nothing in the off state, never invent a number, and never turn anything on.
import { test } from "node:test";
import assert from "node:assert/strict";
import { GENTLE_IDS } from "../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import { violations } from "./support/lint.ts";
import { COPY, NEED_WORDS, BLOCKER_WORDS } from "../src/copy.ts";
import { buildCardModel } from "../src/model/card.ts";
import type { CardModel } from "../src/model/card.ts";
import { blockerWord, energyToAdd, gridWatts, plannedCurrent, whoIsInControl } from "../src/model/inUse.ts";
import type { InUseRow } from "../src/model/inUse.ts";
import { DEV, IDS, TZ, asStates, autoInputs, base, charging, config, local, patch } from "./support/fixtures.ts";
import type { States } from "./support/fixtures.ts";

/** 19 Dec 2026, 07:55 local (GMT). */
const D19 = Date.parse("2026-12-19T07:55:00Z");
const run = (s: States, now = D19, cfg = config()): CardModel => buildCardModel(cfg, asStates(s), now, TZ);
const row = (m: CardModel, key: InUseRow["key"]): InUseRow => {
  const r = m.hero.inUse.rows.find((x) => x.key === key);
  assert.ok(r, `row ${key}`);
  return r as InUseRow;
};

const SLOTS: ReadonlyArray<readonly [string, number, string]> = [
  ["00:30", 100, "Grid"], ["05:30", 20, "None"], ["12:00", 0, "None"], ["16:00", 20, "None"], ["19:00", 20, "None"], ["22:00", 20, "None"],
];

/** The live picture of 19 Dec ~08:00: Gentle automation off, the window sensors unavailable (05:30 to 12:30), slot 1 is the plan, the manual pair is the seed (0 % and 07:00). */
function liveOff(extra: Record<string, string | { state: string; attributes?: Record<string, unknown> } | null> = {}): States {
  const s = base();
  patch(s, {
    [IDS.automation_enabled]: "off",
    [IDS.readiness]: "NOT_READY",
    [IDS.readiness_blockers]: "AUTOMATION_DISABLED,PLAN_INVALID,LEGACY_NOT_RETIRED,OWNER_NOT_PRESENT",
    [IDS.window_start]: "unavailable",
    [IDS.window_end]: "unavailable",
    [IDS.target_effective]: "unavailable",
    [IDS.target_configured]: "unavailable",
    [IDS.auto_inputs]: "BAD;WINDOW_UNDERIVABLE;no grid-charge slot of the live TOU table contains now",
    [IDS.auto_status]: "Idle (Gentle automation is off).",
    [IDS.mode]: "Manual",
    [IDS.request_current]: "185",
    [IDS.battery_soc]: "94",
    [IDS.battery_power]: "0",
    [IDS.battery_current]: "0",
    [IDS.telemetry_updated]: local(D19 - 10_000),
    [IDS.grid_charge_current]: "185",
    [IDS.battery_capacity]: "20",
    [IDS.start_headroom]: "185",
    [IDS.intent_latest_finish]: "unavailable",
    [GENTLE_IDS.target_soc]: "0",
    [GENTLE_IDS.finish_time]: "07:00:00",
    [GENTLE_IDS.manual_current]: "185",
  });
  SLOTS.forEach(([t, soc, charge], i) => {
    const n = i + 1;
    s[`sensor.${DEV}_ecco_timezone${n}_time`] = { state: t };
    s[`sensor.${DEV}_ecco_timezone${n}_soc`] = { state: String(soc) };
    s[`sensor.${DEV}_ecco_timezone${n}_charge`] = { state: charge };
  });
  return patch(s, extra);
}

test("the owner's screenshot: Gentle off, slot 1 in use (100 %, 00:30 to 05:30), the manual pair (0 %, 07:00) a spare that is not in use", () => {
  const m = run(liveOff());
  const u = m.hero.inUse;
  assert.equal(m.hero.state, "off");
  assert.equal(u.visible, true, "nothing is hidden in the off state");
  assert.equal(u.who, "inverter");
  assert.equal(u.source, "inverter_slot");
  assert.equal(u.slotNo, 1);
  assert.equal(u.chip, "Inverter schedule (slot 1)");
  assert.equal(row(m, "control").value, "The inverter's own schedule. Gentle Charging is off.");
  const win = row(m, "window");
  assert.equal(win.value, "00:30 to 05:30");
  assert.equal(win.note, "From inverter slot 1. Opens in 16 h 35 min.");
  const to = row(m, "chargesTo");
  assert.equal(to.value, "100 %");
  assert.equal(to.kind, "Setting");
  assert.match(to.note ?? "", /inverter slot 1/);
  assert.equal(row(m, "level").value, "94 %");
  // the manual pair is named for what it is
  assert.equal(u.manual.inUse, false);
  assert.equal(u.manual.title, "Your manual settings (not in use)");
  assert.equal(u.manual.targetText, "Not set");
  assert.equal(u.manual.finishText, "07:00");
  assert.equal(u.manual.finishNote, "Not used until a target is set.");
  assert.match(u.manual.note, /Manual settings are a spare\. ECCO uses them only when the inverter has no charging slot that applies\. Today the inverter slot applies, so they are ignored\./);
  assert.equal(u.manual.whyDifferent, "Other pages show 100 % because the inverter slot (slot 1) is in use. The manual target below (not set) is a spare that is not in use.");
  assert.equal(u.manual.summary, "Target not set. Finish by 07:00 (not used until a target is set).");
});

test("the off state: nothing requested, the inverter's own limit named, no 'ECCO is asking' sentence, no forecast of ECCO's, and the readiness blockers said as what you need", () => {
  const m = run(liveOff());
  const req = row(m, "requested");
  assert.equal(req.value, "None");
  assert.equal(req.note, "ECCO is not asking for a current. The inverter charges on its own schedule in any time slot that has grid charging ticked, up to its limit of 185 A.");
  assert.equal(row(m, "actual").value, "No charge measured");
  assert.equal(m.hero.why.rate, "ECCO is not choosing a rate. Gentle Charging is off, so the inverter charges on its own schedule in any time slot that has grid charging ticked, up to its limit of 185 A.");
  assert.equal(row(m, "rate").value, m.hero.why.rate);
  const need = m.hero.inUse.switchOn;
  assert.ok(need);
  assert.equal(need?.lead, "To switch on automatic charging you need:");
  assert.deepEqual(need?.items, [
    "Gentle automation switched on",
    "a charging window that is open now or opens within 12 hours",
    "the older charging writer confirmed retired",
    "a commissioning session opened by you",
  ]);
  // it names no control to press and advises no raise
  for (const x of need?.items ?? []) assert.deepEqual(violations(x), [], x);
  assert.deepEqual(violations(`${need?.lead} ${need?.items.join("; ")}.`.slice(0, 200)), []);
  // the headroom is shown when the grid measurement can be trusted
  assert.equal(row(m, "room").value, "Up to 185 A (about 9.0 kW)");
  // an estimate of the inverter's own charge: 6 points of a 20 kWh battery, at its limit, from the start of the window
  assert.equal(row(m, "toAdd").value.startsWith("6 points"), true);
  const fin = row(m, "finish");
  assert.equal(fin.kind, "Estimate");
  assert.match(fin.note ?? "", /^If it starts at 00:30, at 185 A: about 00:/);
  assert.match(fin.value, /^About 00:\d\d$/);
});

test("without a readable inverter table the page says so instead of inventing a window; the manual pair is used only when no slot applies, and then it says it is in use", () => {
  const noWindow = run(liveOff({ ...Object.fromEntries([1, 2, 3, 4, 5, 6].map((n) => [`sensor.${DEV}_ecco_timezone${n}_charge`, "None"])) }));
  assert.equal(noWindow.hero.inUse.source, "none");
  assert.equal(row(noWindow, "window").value, "None");
  assert.equal(row(noWindow, "window").na, true);
  assert.equal(noWindow.hero.inUse.manual.inUse, false);
  assert.equal(noWindow.hero.inUse.manual.whyDifferent, null);
  // the law reads the manual pair (src manual): then the pair IS in use, and the page says "in use"
  const manual = run(
    patch(base(), {
      [IDS.auto_inputs]: autoInputs({ src: "manual", tgt: 90 }),
      [GENTLE_IDS.target_soc]: "90",
      [GENTLE_IDS.finish_time]: "06:30:00",
      [IDS.window_start]: "unavailable",
      [IDS.window_end]: "unavailable",
      ...Object.fromEntries([1, 2, 3, 4, 5, 6].map((n) => [`sensor.${DEV}_ecco_timezone${n}_charge`, "None"])),
    }),
    Date.parse("2026-12-14T02:10:00Z"),
  );
  assert.equal(manual.hero.inUse.source, "manual");
  assert.equal(manual.hero.inUse.manual.inUse, true);
  assert.equal(manual.hero.inUse.manual.title, "Your manual settings (in use)");
  assert.equal(manual.hero.inUse.manual.note, "No inverter slot applies, so ECCO is using these.");
  assert.equal(row(manual, "window").note?.startsWith("From your manual finish time. There is no start time."), true);
  const slots = run(patch(liveOff(), { [`sensor.${DEV}_ecco_timezone1_time`]: "unavailable" }));
  assert.equal(slots.hero.inUse.source === "inverter_slot", false, "an unreadable table is not a window");
});

test("why this current, by who chose it: Manual says 'You set N A'; Auto keeps ECCO's own reasons; neither blames ECCO for the owner's number", () => {
  const manual = run(patch(base(), { [IDS.mode]: "Manual", [IDS.request_current]: "60", [GENTLE_IDS.manual_current]: "60" }), Date.parse("2026-12-14T02:10:00Z"));
  assert.equal(manual.hero.why.rate, "You set 60 A. ECCO does not change it.");
  assert.equal(manual.hero.why.layer2[0], "You set 60 A. ECCO does not change it.");
  assert.doesNotMatch(JSON.stringify(manual.hero.why.layer2), /ECCO is asking/);
  const auto = run(base(), Date.parse("2026-12-14T02:10:00Z"));
  assert.match(auto.hero.why.rate ?? "", /^ECCO is asking for 60 A, the lowest current that still finishes by 05:15\.$/);
  assert.equal(auto.hero.why.layer2[0], auto.hero.why.rate);
  const unread = run(patch(base(), { [IDS.mode]: "unavailable" }), Date.parse("2026-12-14T02:10:00Z"));
  assert.equal(unread.hero.why.rate, null, "an unreadable mode is not guessed");
  assert.deepEqual(unread.hero.why.layer2.filter((l) => /ECCO is asking|You set/.test(l)), []);
});

test("requested and actual current side by side: the dongle's current while it runs, the battery's measured amps, never one for the other", () => {
  const s = charging({ [IDS.battery_current]: "-58" });
  const m = run(s, Date.parse("2026-12-14T02:10:00Z"));
  assert.equal(row(m, "requested").value, "60 A");
  assert.equal(row(m, "requested").note, "Chosen by ECCO (Auto).");
  assert.equal(row(m, "actual").value, "58 A");
  assert.equal(row(m, "actual").kind, "Measured");
  assert.equal(m.hero.inUse.who, "gentle_auto");
  // a discharging battery is no charge; stale readings are not a charge either
  assert.equal(row(run(charging({ [IDS.battery_current]: "20" }), Date.parse("2026-12-14T02:10:00Z")), "actual").value, "No charge measured");
  const stale = run(charging({ [IDS.battery_current]: "-58" }), Date.parse("2026-12-14T02:10:00Z") + 600_000);
  assert.equal(row(stale, "actual").value, "Not reporting");
  assert.equal(row(stale, "actual").na, true);
});

test("room for charging: the start check's headroom, only while the grid measurement is trusted and fresh", () => {
  const s = liveOff();
  assert.match(row(run(s), "room").note ?? "", /^The house import limit is 11 kW\. This is what the start check would allow now\. It is a limit, not a promise\.$/);
  assert.equal(run(patch(liveOff(), { [IDS.import_trusted]: "off" })).hero.inUse.rows.some((r) => r.key === "room"), false);
  assert.equal(run(patch(liveOff(), { [IDS.start_headroom]: "unavailable" })).hero.inUse.rows.some((r) => r.key === "room"), false);
  assert.equal(run(patch(liveOff(), { [IDS.telemetry_updated]: local(D19 - 600_000) })).hero.inUse.rows.some((r) => r.key === "room"), false);
});

test("the loud states stay quiet on purpose: no in-use block beside a stop, a fault, a stopping charge or an unreadable state", () => {
  for (const patchOf of [{ [IDS.latch]: "on" }, { [IDS.f4_state]: "UNCONFIRMED" }, { [IDS.f4_state]: "PENDING" }, { [IDS.lease_active]: "unavailable" }, { [IDS.alert_active]: "on" }]) {
    const m = run(patch(base(), patchOf), Date.parse("2026-12-14T02:10:00Z"));
    assert.equal(m.hero.inUse.visible, false, m.hero.state);
    assert.equal(m.hero.cost, null, m.hero.state);
  }
});

test("the plan blocker says what the law's own text says: no window open is the normal state outside the window, not a fault", () => {
  const notReady = run(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PLAN_INVALID", [IDS.auto_inputs]: "BAD;WINDOW_UNDERIVABLE;x" }), Date.parse("2026-12-14T02:10:00Z"));
  assert.equal(notReady.hero.state, "planned_not_ready");
  assert.match(notReady.hero.detail, /^No charging window is open right now\./);
  const target = run(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PLAN_INVALID", [IDS.auto_inputs]: "BAD;TARGET_INVALID;x" }), Date.parse("2026-12-14T02:10:00Z"));
  assert.match(target.hero.detail, /^No target battery level is set\./);
  const other = run(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PLAN_INVALID", [IDS.auto_inputs]: "BAD;SOMETHING_ELSE;x" }), Date.parse("2026-12-14T02:10:00Z"));
  assert.match(other.hero.detail, /^There is no valid plan right now\./);
  assert.equal(BLOCKER_WORDS["PLAN_INVALID"], "there is no valid plan right now");
  assert.equal(blockerWord("PLAN_INVALID", { ok: false, code: "WINDOW_UNDERIVABLE", text: "" }, BLOCKER_WORDS, { WINDOW_UNDERIVABLE: "w" }, "u"), "w");
  assert.equal(blockerWord("NOPE", { ok: false, code: "X", text: "" }, BLOCKER_WORDS, {}, "u"), "u");
});

test("every readiness blocker has a 'you need' word (a test keeps NEED_WORDS in step with BLOCKER_WORDS)", () => {
  assert.deepEqual(Object.keys(NEED_WORDS).sort(), Object.keys(BLOCKER_WORDS).sort());
  for (const [k, w] of Object.entries(NEED_WORDS)) assert.deepEqual(violations(w), [], k);
});

test("RESTORE_MODE_NOT_FULL (unattended list only) has plain words in the not-ready line and in the switch-on list, and no raw token reaches the screen", () => {
  const D = Date.parse("2026-12-14T02:10:00Z");
  const words = "the dongle recovery mode is not FULL (set it to FULL in the Recovery panel)";
  assert.equal(BLOCKER_WORDS["RESTORE_MODE_NOT_FULL"], words);
  assert.equal(NEED_WORDS["RESTORE_MODE_NOT_FULL"], "the dongle recovery mode set to FULL");
  for (const w of [words, NEED_WORDS["RESTORE_MODE_NOT_FULL"] as string]) assert.deepEqual(violations(w), [], w);
  // the owner's word is recovery mode (the Recovery panel button reads "Set recovery mode FULL"): no owner-readable map says restore mode
  assert.match(words, /recovery mode/);
  for (const w of [...Object.values(BLOCKER_WORDS), ...Object.values(NEED_WORDS)]) assert.doesNotMatch(String(w), /restore mode/i, String(w));
  // automation on, readiness lists only this blocker: the not-ready line says it in plain words, never the token or the fallback sentence
  const notReady = run(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "RESTORE_MODE_NOT_FULL" }), D);
  assert.equal(notReady.hero.master.pill, "Not ready");
  assert.equal(notReady.hero.detail, "The dongle recovery mode is not FULL (set it to FULL in the Recovery panel). Tonight's charge will not start until this is fixed.");
  assert.doesNotMatch(notReady.hero.detail, /RESTORE_MODE|a start condition is not met/);
  assert.deepEqual(violations(notReady.hero.detail), []);
  // listed last, as the package lists it: it follows the earlier reasons in the same line
  const two = run(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "ALERT_DRILL_STALE,RESTORE_MODE_NOT_FULL" }), D);
  assert.match(two.hero.detail, /^The alert drill is more than 30 days old; the dongle recovery mode is not FULL \(set it to FULL in the Recovery panel\)\. /);
  // automation off: the switch-on list says what is needed, in the same plain way
  const off = run(liveOff({ [IDS.readiness_blockers]: "AUTOMATION_DISABLED,RESTORE_MODE_NOT_FULL" }));
  assert.deepEqual(off.hero.inUse.switchOn?.items, ["Gentle automation switched on", "the dongle recovery mode set to FULL"]);
});

test("the master pill says Ready only when something really would start; Standby, Not ready and Held otherwise, never beside 'Not ready.' and never while Gentle is off", () => {
  const D = Date.parse("2026-12-14T02:10:00Z");
  assert.equal(run(base(), D).hero.master.pill, "Ready");
  assert.equal(run(patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PROFILE_NOT_VALID" }), D).hero.master.pill, "Not ready");
  assert.equal(run(liveOff()).hero.master.pill, "Standby");
  assert.equal(run(patch(base(), { [IDS.start_inhibit]: "SKIP_TONIGHT" }), D).hero.master.pill, "Held");
  assert.equal(run(patch(base(), { [IDS.start_inhibit]: "HOLD_BATTERY" }), D).hero.master.pill, "Held");
  assert.equal(run(charging(), D).hero.master.pill, "Running");
  assert.equal(run(patch(base(), { [IDS.latch]: "on" }), D).hero.master.pill, "Needs you");
  // a summary that says Not ready never sits beside a Ready pill
  for (const make of [() => base(), () => liveOff(), () => patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "NO_HEADROOM" })]) {
    const m = run(make(), D);
    if (/Not ready\./.test(m.hero.master.sub)) assert.notEqual(m.hero.master.pill, "Ready");
  }
});

test("the helpers: who is in control, the current the charge would run at, grid watts and the energy still to add", () => {
  const live = run(liveOff()).inputs;
  assert.equal(whoIsInControl(live), "inverter");
  assert.deepEqual(plannedCurrent(live), { a: 185, limitA: 185 });
  assert.equal(gridWatts(185), 8985, "capped at the plateau");
  assert.equal(gridWatts(60), 3210);
  assert.equal(gridWatts(null), null);
  const e = energyToAdd(live, null, 100);
  assert.equal(e?.points, 6);
  assert.equal(Math.round((e?.batteryKwh ?? 0) * 100) / 100, 1.2);
  assert.equal(Math.round((e?.gridKwh ?? 0) * 100) / 100, 1.33);
  assert.equal(energyToAdd(live, null, 90), null, "the battery is already above 90 %");
  assert.equal(energyToAdd(live, null, 0), null);
  assert.equal(energyToAdd(run(patch(liveOff(), { [IDS.battery_capacity]: "unavailable" })).inputs, null, 100)?.batteryKwh, null, "no capacity, no kWh (the points are still known)");
  const lease = run(charging(), Date.parse("2026-12-14T02:10:00Z")).inputs;
  assert.equal(plannedCurrent(lease).a, 60);
  assert.equal(whoIsInControl(run(patch(base(), { [IDS.automation_enabled]: "unavailable" }), Date.parse("2026-12-14T02:10:00Z")).inputs), "unknown");
});

test("the in-use block draws nothing that writes: it is data only, and a manual 0 % stays 0 (read 'Not set')", () => {
  const m = run(liveOff());
  assert.equal(m.settings?.targetSoc, 0, "the helper value is kept as 0");
  assert.equal(m.inputs.manualTargetPct, 0);
  assert.equal(COPY.inUse.title, "In use now");
  assert.equal(COPY.settings.manualTitleSpare, "Your manual settings (not in use)");
});
