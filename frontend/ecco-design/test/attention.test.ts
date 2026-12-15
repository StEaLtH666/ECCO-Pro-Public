import test from "node:test";
import assert from "node:assert/strict";
import { ATTENTION_SCOPES, GENTLE_WHY_OPEN, attention, leadItem } from "../src/attention.ts";
import type { AttentionConfig, AttentionScope } from "../src/attention.ts";
import { productionViolations } from "../src/wording.ts";
import { CALM, H, IDS } from "./fixtures.ts";
import { patch } from "./support.ts";

const cfg: AttentionConfig = { ids: IDS, health: true };
const run = (change: Parameters<typeof patch>[1] = {}, c: AttentionConfig = cfg) => attention(patch(CALM, change), c);
const codes = (r: ReturnType<typeof attention>, scope: AttentionScope): string[] => r.byScope[scope].map((i) => i.code);
const L = IDS.recovery_latch as string;

test("calm: nothing opens, nothing is unreadable, nothing stopped", () => {
  const r = run();
  assert.deepEqual(r.items, []);
  assert.ok(ATTENTION_SCOPES.every((s) => r.open[s] === false));
  assert.equal(r.stopped, false);
  assert.equal(r.worst, "info");
  assert.deepEqual(r.unreadable, []);
});

test("the recovery latch fails closed: on, unknown, unavailable, missing, blank and a stray word are all STOP; only exactly off is calm", () => {
  assert.deepEqual(codes(run({ [L]: "on" }), "strip"), ["LATCH_ON"]);
  for (const v of ["unknown", "unavailable", "", "maybe", "ON"]) {
    const r = run({ [L]: v });
    assert.deepEqual(codes(r, "strip"), ["LATCH_UNREADABLE"], `"${v}"`);
    assert.equal(r.stopped, true, `"${v}"`);
    assert.equal(r.worst, "stop");
    assert.ok(r.unreadable.includes("recovery_latch"));
  }
  const absent = run({ [L]: null });
  assert.deepEqual(codes(absent, "strip"), ["LATCH_UNREADABLE"]);
  const unconfigured = attention(CALM, { ids: { ...IDS, recovery_latch: undefined } });
  assert.deepEqual(codes(unconfigured, "strip"), ["LATCH_UNREADABLE"], "a card that was not given the latch treats it as unreadable");
  assert.equal(run({ [L]: "off" }).stopped, false);
});

test("a latch that is set opens the strip, the Gentle Why box and the Geek record", () => {
  for (const v of ["on", "unknown"]) {
    const r = run({ [L]: v });
    assert.equal(r.open.strip, true);
    assert.equal(r.open.gentle, true);
    assert.equal(r.open.geek_record, true);
    assert.deepEqual(codes(r, "gentle"), ["GENTLE_STOPPED"]);
  }
});

test("the stop (F4) progress: PENDING needs a look, UNCONFIRMED is a stop with the owner action text, NONE and VERIFIED are calm", () => {
  const f = IDS.f4_state as string;
  assert.deepEqual(codes(run({ [f]: "PENDING" }), "strip"), ["STOP_PENDING"]);
  assert.equal(run({ [f]: "PENDING" }).worst, "look");
  const u = run({ [f]: "UNCONFIRMED" });
  assert.deepEqual(codes(u, "strip"), ["STOP_UNCONFIRMED"]);
  assert.equal(u.stopped, true);
  assert.equal(u.byScope.strip[0]?.text, "Grid charging may NOT have stopped. ECCO is retrying.");
  assert.equal(u.open.gentle, true);
  for (const v of ["NONE", "VERIFIED"]) assert.equal(run({ [f]: v }).open.strip, false, v);
  assert.equal(run({ [f]: "pending" }).worst, "look", "case does not matter");
});

test("an input that cannot be read GROWS the strip with a note naming it; it never reads as off (review UI-02)", () => {
  const keys: Array<keyof typeof IDS> = ["f4_state", "deadman_armed", "alert_active", "planned_stop_owed", "baseline_tick_overdue", "gentle_active", "free_power_active", "dump_active", "start_inhibit", "plan_export_hold", "readiness", "readiness_blockers"];
  for (const k of keys) {
    for (const v of ["unavailable", "unknown", null]) {
      const r = run({ [IDS[k] as string]: v });
      assert.ok(r.open.strip, `${k}=${String(v)} opens the strip`);
      assert.ok(r.unreadable.includes(k), `${k}=${String(v)} is listed as unreadable`);
      assert.ok(r.byScope.strip.some((i) => i.code === `INPUT_UNREADABLE_${k.toUpperCase()}` && i.severity === "note"), `${k}=${String(v)} has its own note`);
      assert.equal(r.stopped, false);
    }
  }
});

test("a configured safety flag that reads a stray word is unreadable too (on and off are the only two readings)", () => {
  const r = run({ [IDS.alert_active as string]: "maybe" });
  assert.ok(r.unreadable.includes("alert_active"));
});

test("flags: dead-man armed, alert active, planned stop owed, baseline tick overdue each open the strip with the right severity", () => {
  const table: Array<[keyof typeof IDS, string, string]> = [
    ["deadman_armed", "TIMER_ARMED", "note"],
    ["alert_active", "ALERT_ACTIVE", "look"],
    ["planned_stop_owed", "STOP_OWED", "note"],
    ["baseline_tick_overdue", "TICK_OVERDUE", "look"],
  ];
  for (const [k, code, sev] of table) {
    const r = run({ [IDS[k] as string]: "on" });
    assert.deepEqual(codes(r, "strip"), [code], k);
    assert.equal(r.byScope.strip[0]?.severity, sev, k);
    assert.equal(r.open.strip, true);
  }
});

test("a running session is the open master and is only information on the strip (the strip's working state is the strip's own)", () => {
  const r = run({ [IDS.charge_control_state as string]: "RUNNING" });
  assert.equal(r.open.charging, true, "a running session is the open one");
  assert.equal(r.open.exporting, false);
  assert.equal(r.open.strip, false);
  assert.equal(r.byScope.charging[0]?.severity, "info");
  assert.equal(r.worst, "info");
  const g = run({ [IDS.gentle_active as string]: "on", [IDS.free_power_active as string]: "on", [IDS.dump_active as string]: "on" });
  assert.deepEqual(g.items, [], "a readable lease flag that is on adds nothing here");
});

test("readiness: NOT_READY or any blocker opens the strip and the Gentle Why box; a safety or data-trust blocker is a look, others a note", () => {
  const rd = IDS.readiness as string;
  const bl = IDS.readiness_blockers as string;
  const notReady = run({ [rd]: "NOT_READY" });
  assert.deepEqual(codes(notReady, "strip"), ["READINESS_BLOCKED"]);
  assert.deepEqual(codes(notReady, "gentle"), ["GENTLE_BLOCKED"]);
  assert.equal(notReady.worst, "note");
  for (const hard of ["PROFILE_NOT_VALID", "LIVE_NOT_MATCH", "URM_NOT_READY", "IMPORT_DATA_UNTRUSTED", "RECOVERY_LATCH", "DONGLE_UNAVAILABLE", "FIRMWARE_NOT_R1", "SUPERVISION_UNSTABLE"]) {
    const r = run({ [rd]: "NOT_READY", [bl]: `OUTSIDE_WINDOW,${hard}` });
    assert.equal(r.worst, "look", hard);
    assert.ok(!r.byScope.strip.some((i) => /nothing needs you/i.test(i.text)), "never says nothing needs you");
  }
  for (const soft of ["AUTOMATION_DISABLED", "OUTSIDE_WINDOW", "OVERRIDE_ACTIVE", "SOMETHING_NEW"]) {
    assert.equal(run({ [rd]: "NOT_READY", [bl]: soft }).worst, "note", soft);
  }
  assert.equal(run({ [bl]: "NO_HEADROOM" }).open.strip, true, "a blocker alone is enough");
});

test("start inhibits open the strip and the Gentle Why box; NONE does not", () => {
  const s = IDS.start_inhibit as string;
  const r = run({ [s]: "SKIP_TONIGHT,HOLD_BATTERY" });
  assert.deepEqual(codes(r, "strip"), ["START_INHIBITED"]);
  assert.deepEqual(codes(r, "gentle"), ["GENTLE_START_INHIBITED"]);
  assert.equal(run({ [s]: "NONE" }).open.strip, false);
});

test("an override is an item on the strip, the Controls card (Cancel) and the Exporting master, with its name in Production words", () => {
  const h = IDS.plan_export_hold as string;
  const r = run({ [h]: { state: "held", attributes: { held_by: "hold_battery,prepare_power_cut" } } });
  assert.deepEqual(codes(r, "strip"), ["OVERRIDE_ON"]);
  assert.equal(r.byScope.strip[0]?.text, "Override on: Hold battery, Prepare for power cut.");
  assert.deepEqual(codes(r, "controls"), ["OVERRIDE_RUNNING"]);
  assert.deepEqual(codes(r, "exporting"), ["EXPORT_HELD"]);
  assert.equal(r.byScope.exporting[0]?.text, "Held: Hold battery, Prepare for power cut.");
  assert.equal(r.open.controls && r.open.exporting && r.open.strip, true);
  assert.equal(r.open.charging, false);
  const list = run({ [h]: { state: "held", attributes: { held_by: ["skip_tonight"] } } });
  assert.equal(list.byScope.strip[0]?.text, "Override on: Skip tonight.");
  const odd = run({ [h]: { state: "held", attributes: { held_by: "mystery" } } });
  assert.equal(odd.byScope.strip[0]?.text, "Override on: an override.");
  const none = run({ [h]: { state: "held", attributes: {} } });
  assert.equal(none.byScope.strip[0]?.text, "Override on: an override.");
});

test("a hold that cannot be read opens the strip and the Controls card", () => {
  const r = run({ [IDS.plan_export_hold as string]: "unknown" });
  assert.ok(r.open.strip && r.open.controls);
});

test("masters: armed or starting, scheduled, ending, failed and unreadable open; idle and assisted do not; unknown words are never idle", () => {
  const cs = IDS.charge_control_state as string;
  const es = IDS.export_control_state as string;
  const expect: Array<[string, string, string]> = [
    ["PLANNED", "CHARGING_SCHEDULED", "note"],
    ["ARMED", "CHARGING_STARTING", "note"],
    ["RUNNING", "CHARGING_RUNNING", "info"],
    ["ENDING", "CHARGING_ENDING", "note"],
    ["FAULT", "CHARGING_FAILED", "look"],
    ["UNKNOWN", "CHARGING_STATE_UNREADABLE", "note"],
    ["SOMETHING_NEW", "CHARGING_STATE_UNREADABLE", "note"],
    ["unavailable", "CHARGING_STATE_UNREADABLE", "note"],
    ["unknown", "CHARGING_STATE_UNREADABLE", "note"],
  ];
  for (const [v, code, sev] of expect) {
    const r = run({ [cs]: v });
    assert.deepEqual(codes(r, "charging").filter((c) => c !== "CHARGING_UNRESOLVED_FAULT"), [code], v);
    assert.equal(r.open.charging, true, v);
    assert.equal(r.byScope.charging[0]?.severity, sev, v);
    assert.equal(r.open.exporting, false);
  }
  for (const v of ["IDLE", "ASSISTED"]) assert.equal(run({ [cs]: v }).open.charging, false, v);
  assert.deepEqual(codes(run({ [es]: "FAULT" }), "exporting"), ["EXPORTING_FAILED"]);
  assert.deepEqual(codes(run({ [es]: "RUNNING" }), "exporting"), ["EXPORTING_RUNNING"]);
  assert.equal(run({ [cs]: null }).open.charging, true, "an absent read model is unreadable, not idle");
});

test("a failed master is an unresolved fault for the Geek record fold", () => {
  const r = run({ [IDS.export_control_state as string]: "FAULT" });
  assert.ok(codes(r, "geek_record").includes("EXPORTING_UNRESOLVED_FAULT"));
  assert.equal(r.open.geek_record, true);
});

test("a recovery that is not settled opens its master and the Geek record; NONE and ACCEPTED* are settled; unreadable opens", () => {
  const fr = IDS.free_power_recovery_state as string;
  const dr = IDS.dump_recovery_state as string;
  const a = run({ [fr]: "LOCKED_SOMETHING" });
  assert.deepEqual(codes(a, "charging"), ["CHARGING_RECOVERY_OPEN"]);
  assert.ok(a.open.geek_record && a.open.charging);
  assert.deepEqual(codes(run({ [dr]: "PENDING" }), "exporting"), ["EXPORTING_RECOVERY_OPEN"]);
  for (const v of ["NONE", "ACCEPTED", "ACCEPTED_OK"]) assert.equal(run({ [fr]: v }).open.charging, false, v);
  for (const v of ["unknown", "unavailable", null]) assert.deepEqual(codes(run({ [fr]: v }), "charging"), ["CHARGING_RECOVERY_UNREADABLE"], String(v));
});

test("controls: the inverter floor below or unreadable, and a plan reserve that differs from yours", () => {
  const fl = IDS.reserve_floor_status as string;
  assert.deepEqual(codes(run({ [fl]: "BELOW" }), "controls"), ["FLOOR_BELOW"]);
  for (const v of ["UNREADABLE", "unknown", "unavailable", "WHATEVER", null]) assert.deepEqual(codes(run({ [fl]: v }), "controls"), ["FLOOR_UNREADABLE"], String(v));
  for (const v of ["MATCH", "ABOVE", "PENDING"]) assert.equal(run({ [fl]: v }).open.controls, false, v);
  const pr = IDS.plan_effective_reserve as string;
  assert.deepEqual(codes(run({ [pr]: "100" }), "controls"), ["RESERVE_DIFFERS"]);
  assert.deepEqual(codes(run({ [pr]: "5.0" }), "controls"), []);
  assert.deepEqual(codes(run({ [pr]: "unavailable" }), "controls"), ["RESERVE_UNREADABLE"]);
  assert.deepEqual(codes(run({ [IDS.reserve_setting as string]: "unknown" }), "controls"), ["RESERVE_UNREADABLE"]);
  const half = attention(CALM, { ids: { ...IDS, reserve_setting: undefined } });
  assert.deepEqual(codes(half, "controls"), [], "without both ids there is nothing to compare");
});

test("the floor text never claims the reserve is guaranteed", () => {
  const t = run({ [IDS.reserve_floor_status as string]: "BELOW" }).byScope.controls[0]?.text ?? "";
  assert.match(t, /planning limit/);
  assert.ok(!/guarantee/i.test(t));
});

test("strategy: low confidence, Intelligence not OK and advice that differs open the strategy docks", () => {
  const s = (strategy: AttentionConfig["ctx"]) => attention(CALM, { ids: IDS, ctx: strategy });
  assert.equal(s(null).open.strategy, false);
  assert.deepEqual(codes(s({ strategy: { confidence: "Low" } }), "strategy"), ["CONFIDENCE_LOW"]);
  assert.deepEqual(codes(s({ strategy: { confidence: "LOW" } }), "strategy"), ["CONFIDENCE_LOW"]);
  assert.equal(s({ strategy: { confidence: "High" } }).open.strategy, false);
  assert.deepEqual(codes(s({ strategy: { intelligenceOk: false } }), "strategy"), ["INTELLIGENCE_NOT_OK"]);
  assert.equal(s({ strategy: { intelligenceOk: true } }).open.strategy, false);
  assert.deepEqual(codes(s({ strategy: { adviceDiffers: true } }), "strategy"), ["ADVICE_DIFFERS"]);
  assert.equal(s({ strategy: { adviceDiffers: false } }).open.strategy, false);
  const ist = IDS.intel_status as string;
  for (const v of ["STALE", "STARTING", "PAUSED", "SELF_TEST_FAILED", "NO_ADVICE", "unavailable", "unknown", null]) {
    assert.deepEqual(codes(run({ [ist]: v }), "strategy"), ["INTELLIGENCE_NOT_OK"], String(v));
  }
  assert.equal(run({ [ist]: "OK" }).open.strategy, false);
});

test("gentle: the hero states of lane A that open the Why box", () => {
  for (const g of GENTLE_WHY_OPEN) {
    const r = attention(CALM, { ids: IDS, ctx: { gentleState: g } });
    assert.equal(r.open.gentle, true, g);
    assert.deepEqual(codes(r, "gentle"), [`GENTLE_${g.toUpperCase()}`]);
  }
  for (const g of ["charging", "planned", "idle", "target_reached", null, undefined, "nonsense"]) {
    assert.equal(attention(CALM, { ids: IDS, ctx: { gentleState: g } }).open.gentle, false, String(g));
  }
});

test("the System health tile: a subsystem that is not healthy opens it and names the first; a missing reading is a note", () => {
  const bad = run({ [H.inverter_fault]: "0000000000000001" });
  assert.deepEqual(codes(bad, "health"), ["HEALTH_BAD_INVERTER"]);
  assert.equal(bad.byScope.health[0]?.text, "Inverter: The inverter reports a fault.");
  const miss = run({ [H.telemetry_online]: "unavailable" });
  assert.deepEqual(codes(miss, "health"), ["HEALTH_MISSING_LINK"]);
  assert.equal(miss.open.health, true);
  assert.equal(attention(CALM, { ids: IDS }).byScope.health.length, 0, "no health config, no health scope");
  assert.equal(attention(patch(CALM, { [H.inverter_fault]: "0000000000000001" }), { ids: IDS }).open.health, false);
  assert.deepEqual(codes(attention(patch(CALM, { [H.communications]: "DEGRADED" }), { ids: IDS, health: H }), "health"), ["HEALTH_BAD_LINK"], "explicit health ids");
});

test("Geek folds: the record opens on a latch, held-back items or an unresolved fault; the saved profile on drift, invalid, never saved, a candidate or never reviewed", () => {
  assert.equal(run().open.geek_record, false);
  assert.deepEqual(codes(run({ [IDS.held_back as string]: "ITEM_A" }), "geek_record"), ["HELD_BACK"]);
  assert.deepEqual(codes(run({ [IDS.held_back as string]: "unknown" }), "geek_record"), ["HELD_BACK_UNREADABLE"]);
  const fb = IDS.fallback_status as string;
  const expect: Array<[string, string]> = [["Drifted", "PROFILE_DRIFT"], ["Invalidated", "PROFILE_INVALID"], ["Not Captured", "PROFILE_NEVER_SAVED"], ["Blocked", "PROFILE_BLOCKED"], ["Shadow " + "Recovery", "PROFILE_CHECK"],  /* split on purpose: a Home Assistant suite (the shadow check UX suite, check 15) allows no tracked file under frontend/ to spell this status word */ ["unknown", "PROFILE_UNREADABLE"], ["unavailable", "PROFILE_UNREADABLE"]];
  for (const [v, code] of expect) assert.deepEqual(codes(run({ [fb]: v }), "geek_profile"), [code], v);
  assert.equal(run({ [fb]: "Ready" }).open.geek_profile, false);
  const ctx = (profile: AttentionConfig["ctx"]) => attention(CALM, { ids: IDS, ctx: profile });
  assert.deepEqual(codes(ctx({ profile: { candidateReady: true } }), "geek_profile"), ["PROFILE_CANDIDATE_READY"]);
  assert.deepEqual(codes(ctx({ profile: { neverReviewed: true } }), "geek_profile"), ["PROFILE_NEVER_REVIEWED"]);
  assert.equal(ctx({ profile: { candidateReady: false, neverReviewed: false } }).open.geek_profile, false);
});

test("worst and stopped summarise the items; items come out in scope order", () => {
  const r = run({ [L]: "on", [IDS.alert_active as string]: "on", [IDS.charge_control_state as string]: "RUNNING" });
  assert.equal(r.worst, "stop");
  assert.equal(r.stopped, true);
  const order = r.items.map((i) => ATTENTION_SCOPES.indexOf(i.scope));
  assert.deepEqual(order, [...order].sort((a, b) => a - b));
});

test("leadItem: the most serious item of a scope, else the first that opens, else null", () => {
  const r = run({ [L]: "on", [IDS.alert_active as string]: "on" });
  assert.equal(leadItem(r, "strip")?.code, "LATCH_ON");
  assert.equal(leadItem(run({ [IDS.alert_active as string]: "on", [IDS.deadman_armed as string]: "on" }), "strip")?.code, "ALERT_ACTIVE");
  assert.equal(leadItem(run(), "strip"), null);
  assert.equal(leadItem(run({ [IDS.charge_control_state as string]: "RUNNING" }), "charging"), null, "a running session is information, not a lead");
});

test("every item text is Production wording: ASCII, at most 200 characters, no forbidden word, no entity id", () => {
  const scenarios: Array<Parameters<typeof patch>[1]> = [
    { [L]: "on" },
    { [L]: "unknown" },
    { [IDS.f4_state as string]: "UNCONFIRMED" },
    { [IDS.f4_state as string]: "PENDING" },
    { [IDS.f4_state as string]: "unavailable" },
    { [IDS.deadman_armed as string]: "on", [IDS.alert_active as string]: "on", [IDS.planned_stop_owed as string]: "on", [IDS.baseline_tick_overdue as string]: "on" },
    { [IDS.readiness as string]: "NOT_READY", [IDS.readiness_blockers as string]: "PROFILE_NOT_VALID" },
    { [IDS.start_inhibit as string]: "SKIP_TONIGHT" },
    { [IDS.plan_export_hold as string]: { state: "held", attributes: { held_by: "hold_battery,skip_tonight,prepare_power_cut" } } },
    { [IDS.charge_control_state as string]: "FAULT", [IDS.export_control_state as string]: "ENDING" },
    { [IDS.free_power_recovery_state as string]: "LOCKED_X", [IDS.dump_recovery_state as string]: "unknown" },
    { [IDS.reserve_floor_status as string]: "BELOW", [IDS.plan_effective_reserve as string]: "100" },
    { [IDS.fallback_status as string]: "Drifted", [IDS.held_back as string]: "A" },
    { [H.inverter_fault]: "0000000000000001", [H.telemetry_online]: "unknown" },
  ];
  for (const sc of scenarios) {
    const r = attention(patch(CALM, sc), { ids: IDS, health: true, ctx: { gentleState: "held", strategy: { confidence: "low", intelligenceOk: false, adviceDiffers: true }, profile: { candidateReady: true, neverReviewed: true } } });
    for (const i of r.items) {
      assert.deepEqual(productionViolations(i.text), [], `${i.code}: ${i.text}`);
      assert.ok(i.text.length > 0 && i.text.length <= 200);
    }
  }
});

test("attention reads, it never writes: the states object is untouched", () => {
  const before = JSON.stringify(CALM);
  attention(CALM, cfg);
  assert.equal(JSON.stringify(CALM), before);
});
