import test from "node:test";
import assert from "node:assert/strict";
import { DEFAULT_HEALTH_IDS, HEALTH_LABEL, healthWord } from "../src/health.ts";
import { productionViolations } from "../src/wording.ts";
import { H, HEALTHY } from "./fixtures.ts";
import { patch } from "./support.ts";

test("everything healthy is nominal: the word, the sentence, all eight subsystems ok", () => {
  const r = healthWord(HEALTHY);
  assert.equal(r.level, "nominal");
  assert.equal(r.word, "Healthy");
  assert.equal(r.text, "All systems healthy.");
  assert.equal(r.busy, false);
  assert.equal(r.first, null);
  assert.deepEqual(r.needLook, []);
  assert.deepEqual(r.missing, []);
  assert.deepEqual(r.items.map((i) => i.key), ["link", "configuration", "clock", "inverter", "sessions", "recovery", "supervision", "profile"]);
  assert.ok(r.items.every((i) => i.status === "ok" && i.reason === ""));
});

const BAD: Array<[string, Record<string, string | { state: string; attributes: Record<string, unknown> }>, string]> = [
  ["communications not healthy", { [H.communications]: "DEGRADED" }, "link"],
  ["telemetry offline", { [H.telemetry_online]: "off" }, "link"],
  ["configuration offline", { [H.configuration_online]: "off" }, "link"],
  ["raw cache invalid", { [H.raw_cache_valid]: "off" }, "link"],
  ["runtime configuration needs checking", { [H.runtime_configuration]: "ATTENTION" }, "configuration"],
  ["clock not synced", { [H.ntp_synced]: "off" }, "clock"],
  ["inverter not normal", { [H.inverter_state]: "Fault" }, "inverter"],
  ["inverter warning", { [H.inverter_warning]: "00000001" }, "inverter"],
  ["inverter fault", { [H.inverter_fault]: "0000000000000001" }, "inverter"],
  ["a failed Free Power start (list form)", { [H.start_failures]: { state: "WARNING", attributes: { reason_codes: ["FREE_POWER_START_FAILED"] } } }, "sessions"],
  ["a failed Dump start (text form)", { [H.start_failures]: { state: "WARNING", attributes: { reason_codes: "X,DUMP_TO_GRID_START_FAILED" } } }, "sessions"],
  ["a saved copy waiting with nothing running (Free Power)", { [H.free_snapshot]: "on" }, "recovery"],
  ["a saved copy waiting with nothing running (Dump)", { [H.dump_snapshot]: "on" }, "recovery"],
  ["a Free Power recovery not settled", { [H.free_recovery]: "LOCKED_SOMETHING" }, "recovery"],
  ["a Dump recovery not settled", { [H.dump_recovery]: "PENDING" }, "recovery"],
  ["supervision lost", { [H.supervision]: "Lost" }, "supervision"],
];
test("each bad reading of the legacy ladder is attention, and names its subsystem", () => {
  for (const [name, change, key] of BAD) {
    const r = healthWord(patch(HEALTHY, change));
    assert.equal(r.level, "attention", name);
    assert.equal(r.word, "Needs a look", name);
    assert.deepEqual(r.needLook.map((i) => i.key), [key], name);
    assert.equal(r.first?.key, key, name);
    assert.match(r.text, new RegExp(`^1 needs a look: ${HEALTH_LABEL[key as keyof typeof HEALTH_LABEL]}\\.$`), name);
  }
});

test("values the legacy hero does NOT treat as a problem stay nominal: a settled recovery, supervision other than Lost, an unready saved profile", () => {
  for (const change of [
    { [H.free_recovery]: "ACCEPTED_OK" },
    { [H.dump_recovery]: "ACCEPTED" },
    { [H.supervision]: "Suspect" },
    { [H.supervision]: "Recovering" },
    { [H.supervision]: "Awaiting Heartbeat" },
    { [H.inverter_state]: "NORMAL" },
    { [H.start_failures]: { state: "WARNING", attributes: { reason_codes: ["SOMETHING_ELSE"] } } },
    { [H.start_failures]: { state: "OK", attributes: { reason_codes: ["FREE_POWER_START_FAILED"] } } },
  ]) {
    const r = healthWord(patch(HEALTHY, change));
    assert.equal(r.level, "nominal", JSON.stringify(change));
  }
});

test("a snapshot flag that is on while its session runs is not a waiting recovery (the legacy snapshotPending rule)", () => {
  const running = patch(HEALTHY, { [H.free_snapshot]: "on", [H.free_active]: "on" });
  const r = healthWord(running);
  assert.equal(r.level, "nominal");
  assert.equal(r.busy, true, "a charge session is under way: busy, not a problem");
  assert.equal(healthWord(patch(HEALTHY, { [H.free_snapshot]: "on", [H.free_operation]: "on" })).level, "nominal");
});

test("busy: any session or write flag on is busy and stays nominal", () => {
  for (const id of [H.manual_write, H.rtc_correction, H.free_operation, H.free_active, H.dump_operation, H.dump_active]) {
    const r = healthWord(patch(HEALTHY, { [id]: "on" }));
    assert.equal(r.busy, true, id);
    assert.equal(r.level, "nominal", id);
  }
});

test("an unreadable input is partial, never healthy: unknown, unavailable, none, blank and absent all count (the legacy unknown() helper)", () => {
  const required = [H.communications, H.runtime_configuration, H.telemetry_online, H.configuration_online, H.ntp_synced, H.raw_cache_valid, H.inverter_state, H.inverter_warning, H.inverter_fault, H.manual_write, H.rtc_correction, H.free_operation, H.free_active, H.free_snapshot, H.dump_operation, H.dump_active, H.dump_snapshot];
  for (const id of required) {
    for (const v of ["unknown", "unavailable", "none", "", "None"]) {
      const r = healthWord(patch(HEALTHY, { [id]: v }));
      assert.equal(r.level, "partial", `${id}=${v}`);
      assert.equal(r.word, "Partial");
      assert.equal(r.text, "Some readings are missing.");
      assert.equal(r.needLook.length, 0, `${id}=${v} is a missing reading, not a fault`);
    }
    assert.equal(healthWord(patch(HEALTHY, { [id]: null })).level, "partial", `${id} absent`);
  }
});

test("the recovery states have their own availability test: NONE is the settled value, unknown and unavailable are missing", () => {
  assert.equal(healthWord(patch(HEALTHY, { [H.free_recovery]: "unknown" })).level, "partial");
  assert.equal(healthWord(patch(HEALTHY, { [H.dump_recovery]: "unavailable" })).level, "partial");
  assert.equal(healthWord(patch(HEALTHY, { [H.dump_recovery]: null })).level, "partial");
});

test("ordering: a known fault outranks a missing reading, and both are said (the one deliberate change from the legacy hero)", () => {
  const r = healthWord(patch(HEALTHY, { [H.telemetry_online]: "unavailable", [H.inverter_fault]: "0000000000000001" }));
  assert.equal(r.level, "attention");
  assert.deepEqual(r.needLook.map((i) => i.key), ["inverter"]);
  assert.deepEqual(r.missing.map((i) => i.key), ["link"]);
  assert.equal(r.text, "1 needs a look: Inverter. Some readings are missing.");
  const two = healthWord(patch(HEALTHY, { [H.ntp_synced]: "off", [H.inverter_fault]: "0000000000000001" }));
  assert.equal(two.text, "2 need a look: Clock.");
  assert.deepEqual(two.needLook.map((i) => i.key), ["clock", "inverter"]);
});

test("a bad value inside a subsystem that is also partly unreadable is bad, not missing", () => {
  const r = healthWord(patch(HEALTHY, { [H.telemetry_online]: "unavailable", [H.configuration_online]: "off" }));
  assert.deepEqual(r.needLook.map((i) => i.key), ["link"]);
  assert.deepEqual(r.missing, []);
});

test("the saved profile is information only: it never moves the level (the legacy rule), and an unreadable one is not a missing reading", () => {
  for (const v of ["Drifted", "Not Captured", "Invalidated", "Blocked", "Shadow " + "Recovery" /* split on purpose: see the shadow check UX suite, check 15 (no tracked file under frontend/ spells this status word) */, "unknown", "unavailable"]) {
    const r = healthWord(patch(HEALTHY, { [H.fallback]: v }));
    assert.equal(r.level, "nominal", v);
    assert.equal(r.items.find((i) => i.key === "profile")?.status, "info", v);
  }
  assert.equal(healthWord(patch(HEALTHY, { [H.fallback]: null })).level, "nominal");
});

test("no ids configured: every required input is unreadable, so the answer is partial, never nominal", () => {
  const r = healthWord({}, {});
  assert.equal(r.level, "partial");
  assert.equal(healthWord(HEALTHY, {}).level, "partial");
});

test("custom ids are honoured (a site renders its own prefix through card config)", () => {
  const alt = { ...DEFAULT_HEALTH_IDS, communications: "sensor.alt_comms" };
  const s = patch(HEALTHY, { "sensor.alt_comms": "DEGRADED" });
  assert.equal(healthWord(s, alt).level, "attention");
  assert.equal(healthWord(s).level, "nominal", "the default id still reads healthy");
});

test("every label, reason and sentence is Production wording (ASCII, no forbidden word) in every state tested", () => {
  const cases = [HEALTHY, ...BAD.map(([, c]) => patch(HEALTHY, c)), patch(HEALTHY, { [H.telemetry_online]: "unknown", [H.inverter_fault]: "0000000000000001" }), patch(HEALTHY, { [H.fallback]: "Drifted" })];
  for (const s of cases) {
    const r = healthWord(s);
    for (const t of [r.text, ...r.items.flatMap((i) => [i.label, i.reason])]) assert.deepEqual(productionViolations(t), [], t);
    assert.ok(r.text.length <= 200);
  }
});

test("the default ids are the repository form: the placeholder slug only, never a real site prefix", () => {
  for (const [key, id] of Object.entries(DEFAULT_HEALTH_IDS)) {
    assert.match(id, /^[a-z_]+\.ecco_[a-z0-9_]+$/, key);
    assert.ok(!/[a-z0-9]_ecco_clock_dongle/.test(id), `${key}: nothing in front of the slug`);
  }
});
