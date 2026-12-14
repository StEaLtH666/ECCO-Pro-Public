// data-stopped is derived by the status strip's OWN deriveStatus: the shell and the strip can never disagree about "stopped".
import { test } from "node:test";
import assert from "node:assert/strict";
import * as strip from "../../ecco-status-strip-card/ecco-status-strip-card.js";
import { computeStopped } from "../src/model/stopped.ts";
import { buildShellModel } from "../src/model/shellModel.ts";
import { NIGHT_MS, STRIP, baseConfig, calmStates } from "./helpers.ts";

const S = (over: Parameters<typeof calmStates>[0] = {}) => calmStates(over);
const stopped = (over: Parameters<typeof calmStates>[0] = {}, f4Always = false) => computeStopped(STRIP, S(over), NIGHT_MS, "Europe/London", f4Always);

test("the strip module still exports what the shell relies on", () => {
  assert.equal(typeof (strip as { deriveStatus: unknown }).deriveStatus, "function");
  assert.equal(typeof (strip as { validateConfig: unknown }).validateConfig, "function");
});

test("stopped exactly when deriveStatus says critical: latch on, latch unreadable, stop not confirmed", () => {
  assert.equal(stopped().stopped, false);
  assert.equal(stopped({ [STRIP.recovery_latch]: "on" }).stopped, true);
  assert.equal(stopped({ [STRIP.recovery_latch]: "unavailable" }).stopped, true, "an unreadable latch is stopped, never calm");
  assert.equal(stopped({ [STRIP.recovery_latch]: "unknown" }).stopped, true);
  assert.equal(stopped({ [STRIP.recovery_latch]: undefined }).stopped, true);
  assert.equal(stopped({ [STRIP.f4_state]: "UNCONFIRMED" }).stopped, true);
});

test("levels below critical are not stopped (working, note, needs a look)", () => {
  assert.equal(stopped({ [STRIP.f4_state]: "PENDING" }).level, "attention");
  assert.equal(stopped({ [STRIP.f4_state]: "PENDING" }).stopped, false);
  assert.equal(stopped({ [STRIP.alert_active]: "on" }).stopped, false);
  assert.equal(stopped({ [STRIP.gentle_active]: "off", [STRIP.plan_export_hold]: "held" }).level, "notice");
  assert.equal(stopped({ [STRIP.plan_export_hold]: "held" }).level, "active", "a running session outranks a note in the strip's ladder");
  assert.equal(stopped().level, "active", "Gentle is running in the calm fixture");
  assert.equal(stopped({ [STRIP.gentle_active]: "off" }).level, "ok");
});

test("the shell's verdict equals the strip's for a table of fixtures (parity with deriveStatus itself)", () => {
  const table: Array<Parameters<typeof calmStates>[0]> = [{}, { [STRIP.recovery_latch]: "on" }, { [STRIP.recovery_latch]: "unavailable" }, { [STRIP.f4_state]: "UNCONFIRMED" }, { [STRIP.f4_state]: "PENDING" }, { [STRIP.alert_active]: "on" }, { [STRIP.gentle_active]: "off" }, { [STRIP.baseline_tick_overdue]: "on" }];
  for (const over of table) {
    const states = S(over);
    const direct = (strip as unknown as { deriveStatus(c: unknown, g: (id: string) => unknown, n: number, o: unknown): { level: string } }).deriveStatus({ entities: STRIP }, (id) => states[id], NIGHT_MS, { timeZone: "Europe/London" });
    assert.equal(computeStopped(STRIP, states, NIGHT_MS, "Europe/London").stopped, direct.level === "critical", JSON.stringify(over));
  }
});

test("without strip entities (or with an invalid set) nothing is computed and nothing is claimed", () => {
  assert.deepEqual(computeStopped(null, S(), NIGHT_MS, "UTC"), { computed: false, stopped: false, level: null });
  assert.equal(computeStopped({ recovery_latch: "binary_sensor.x" }, S(), NIGHT_MS, "UTC").computed, false, "f4_button is required by the strip");
});

test("the model sets stopped, kills the routes and greys the gauge together", () => {
  const gauge = { level: 57, target: 80, predicted: 76, caption: "x", ariaLabel: "y" };
  const calm = buildShellModel({ config: baseConfig({ mode: "gentle" }), states: S(), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1184, measured: { stage: { w: 700, h: 600 } }, gauge });
  assert.equal(calm.stopped.stopped, false);
  assert.equal(calm.gauge!.grey, false);
  assert.ok(calm.routes.some((r) => r.state === "moving"));
  assert.equal(calm.aura!.idle, false, "Gentle running: the aura is live");
  const hard = buildShellModel({ config: baseConfig({ mode: "gentle" }), states: S({ [STRIP.recovery_latch]: "on" }), nowMs: NIGHT_MS, timeZone: "Europe/London", shellW: 1184, measured: { stage: { w: 700, h: 600 } }, gauge });
  assert.equal(hard.stopped.stopped, true);
  assert.equal(hard.gauge!.grey, true);
  assert.ok(hard.routes.every((r) => r.state === "dead"));
  assert.equal(hard.aura!.idle, true);
});
