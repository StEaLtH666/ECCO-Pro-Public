// MUTATION CHECKS of the parity suite (UI_SPEC 3.4.2): the suite must FAIL when the kit is wrong. Each mutant wraps the real kit and flips one
// thing; `runParity` must then report at least one disagreement. The first case is the control: the unmutated kit is clean.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readDumpInputs, readFreePowerInputs } from "../src/read.ts";
import { sessionVM } from "../src/vm.ts";
import type { SessionVM } from "../src/vm.ts";
import { runParity } from "./support/parityRun.ts";
import type { KitApi, ParityOptions } from "./support/parityRun.ts";

const real: KitApi = { readFreePowerInputs, readDumpInputs, sessionVM };

function mutateVm(f: (vm: SessionVM) => SessionVM): KitApi {
  return { ...real, sessionVM: (...a) => f(real.sessionVM(...a)) };
}

const mutants: { name: string; kit: KitApi; parts?: ParityOptions["parts"] }[] = [
  { name: "canStart flipped", kit: mutateVm((v) => ({ ...v, canStart: !v.canStart })) },
  { name: "canStart always true", kit: mutateVm((v) => ({ ...v, canStart: true })) },
  { name: "canEnd flipped", kit: mutateVm((v) => ({ ...v, canEnd: !v.canEnd })) },
  { name: "canEnd offered for a busy session", kit: mutateVm((v) => ({ ...v, canEnd: v.visual === "active" || v.visual === "busy" })) },
  { name: "canArm flipped", kit: mutateVm((v) => ({ ...v, canArm: !v.canArm })) },
  { name: "active read as armed", kit: mutateVm((v) => ({ ...v, visual: v.visual === "active" ? "armed" : v.visual })) },
  { name: "the schedule overlay dropped", kit: mutateVm((v) => ({ ...v, display: v.display === "scheduled" ? "ready" : v.display })) },
  { name: "the interlock ignored", kit: mutateVm((v) => ({ ...v, interlocked: false, display: v.display === "interlocked" ? v.visual : v.display })) },
  { name: "the interlock sentence changed", kit: mutateVm((v) => ({ ...v, interlockText: v.interlockText === null ? null : v.interlockText + " " })) },
  { name: "the countdown is a second out", kit: mutateVm((v) => ({ ...v, countdown: v.countdown === null ? null : v.countdown + "." })), parts: ["time"] },
  { name: "schedule Arm flipped", kit: mutateVm((v) => ({ ...v, schedule: { ...v.schedule, canArm: !v.schedule.canArm } })), parts: ["schedule"] },
  { name: "the schedule never locks", kit: mutateVm((v) => ({ ...v, schedule: { ...v.schedule, locked: false } })), parts: ["schedule"] },
  { name: "the scheduled power ceiling is the raw entity max", kit: mutateVm((v) => ({ ...v, schedule: { ...v.schedule, fields: v.schedule.fields.map((f) => (f.key === "schedule_power" ? { ...f, max: f.max + 1000 } : f)) } })), parts: ["schedule"] },
  { name: "a slider minimum is off by one", kit: mutateVm((v) => ({ ...v, fields: v.fields.map((f) => ({ ...f, min: f.min + 1 })) })), parts: ["fields"] },
  { name: "an unreadable slider reads as zero", kit: mutateVm((v) => ({ ...v, fields: v.fields.map((f) => ({ ...f, value: f.value ?? 0 })) })), parts: ["fields"] },
  { name: "operation_in_progress never read", kit: { ...real, readFreePowerInputs: (c, s) => ({ ...(real.readFreePowerInputs(c, s) as object), operationInProgress: false }) }, parts: ["inputs"] },
  { name: "an unreadable snapshot flag reads as off", kit: { ...real, readDumpInputs: (c, s) => ({ ...(real.readDumpInputs(c, s) as { snapshotValid: boolean | null }), snapshotValid: (real.readDumpInputs(c, s) as { snapshotValid: boolean | null }).snapshotValid ?? false }) }, parts: ["inputs"] },
];

test("control: the unmutated kit is clean on every part (so a failure below means something)", () => {
  assert.deepEqual(runParity(real, { limit: 3 }), []);
});

for (const m of mutants) {
  test(`mutant killed: ${m.name}`, () => {
    const found = runParity(m.kit, { limit: 1, parts: m.parts });
    assert.ok(found.length >= 1, `the parity suite did not notice: ${m.name}`);
  });
}
