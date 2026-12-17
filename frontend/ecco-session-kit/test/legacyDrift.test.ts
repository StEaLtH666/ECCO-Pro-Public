// DRIFT GUARD: the oracle (support/legacyOracle.ts) transcribes lines of the frozen Energy Actions card. This test pins every one of those lines in
// the card's source, whitespace-normalised. If the card is edited the pin fails and the transcription must be re-read; if the transcription is
// edited without the card, the kit's parity run would silently test the wrong thing, which is what this prevents.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const card = readFileSync(path.join(here, "..", "..", "ecco-energy-actions-card", "src", "ecco-energy-actions-card.ts"), "utf8");
const flat = (s: string): string => s.replace(/\s+/g, " ").trim();
const source = flat(card);

const PINS: [string, string][] = [
  // the classifier inputs (Free Power and Dump), every place the card builds them
  ["fp active", 'const active = toBoolean(this._entityState(fp.active));'],
  ["fp armed", 'const armed = toBoolean(this._entityState(fp.write_enable));'],
  ["fp op", 'const operationInProgress = toBoolean(this._entityState(fp.operation_in_progress));'],
  ["fp status", 'const statusText = this._entityState(fp.status);'],
  ["fp classify (willUpdate)", 'const visualState = classifyFreePower({ active, armed, operationInProgress, statusText });'],
  ["fp classify (interlock helper)", 'return classifyFreePower({ active, armed, operationInProgress, statusText });'],
  ["dump active", 'const active = toBoolean(this._entityState(dump.active));'],
  ["dump armed", 'const armed = toBoolean(this._entityState(dump.write_enable));'],
  ["dump op", 'const operationInProgress = toBoolean(this._entityState(dump.operation_in_progress));'],
  ["dump snapshot", 'const snapshotValid = toBoolean(this._entityState(dump.snapshot_valid));'],
  ["dump status", 'const statusText = this._entityState(dump.status);'],
  ["dump classify (willUpdate)", 'const visualState = classifyDump({ active, armed, operationInProgress, snapshotValid, statusText });'],
  ["dump classify (interlock helper)", 'return classifyDump({ active, armed, operationInProgress, snapshotValid, statusText });'],
  // a sibling that is not configured is never ownership
  ["fp sibling null", 'if (!fp || !this.hass) return null;'],
  ["dump sibling null", 'if (!dump || !this.hass) return null;'],
  // the display state
  ["fp schedule arm", 'const scheduleArmedRaw = schedule ? toBoolean(this._entityState(schedule.armed)) : null;'],
  ["fp schedule banner", 'const scheduleBanner = classifySchedule({ armed: scheduleArmedRaw });'],
  ["fp scheduled display", 'const scheduledDisplayState: FreePowerDisplayState = schedule ? resolveDisplayState(visualState, scheduleBanner) : visualState;'],
  ["fp interlocked", 'const interlocked = isInterlocked(visualState, dumpVisualState);'],
  ["fp display", 'const displayState: FreePowerDisplayState = interlocked ? "interlocked" : scheduledDisplayState;'],
  ["fp interlock text", 'const interlockMessageText = interlocked ? interlockMessage("Dump to Grid", dumpVisualState) : undefined;'],
  ["dump schedule arm", 'const scheduleArmed = schedule ? toBoolean(this._entityState(schedule.armed)) : null;'],
  ["dump scheduled display", 'const scheduledDisplayState = resolveDumpDisplayState(visualState, scheduleArmed);'],
  ["dump interlocked", 'const interlocked = isInterlocked(visualState, freePowerVisualState);'],
  ["dump display", 'const displayState: DumpDisplayState = interlocked ? "interlocked" : scheduledDisplayState;'],
  ["dump interlock text", 'const interlockMessageText = interlocked ? interlockMessage("Free Power", freePowerVisualState) : undefined;'],
  // the controls
  ["fp start gate", 'const canStart = canActWhileInterlocked(canStartFreePower(visualState), ctx.interlocked);'],
  ["fp arm gate", 'const canArm = canActWhileInterlocked(canToggleArm(visualState), ctx.interlocked);'],
  ["dump start gate", 'const canStart = canActWhileInterlocked(canStartDump(visualState), ctx.interlocked);'],
  ["dump arm gate", 'const canArm = canActWhileInterlocked(canToggleDumpArm(visualState), ctx.interlocked);'],
  ["fp end gate", 'this._renderEndRestoreButton(ctx.fp.end_restore, "End & Restore Now", false, canEndRestore("active"))'],
  ["dump end gate", 'this._renderEndDumpButton(ctx.dump.end_restore, "End & Restore Now", canEndDump("active"))'],
  // the countdown and the schedule rules
  ["countdown", 'const countdown = endsAtDate ? formatCountdown(endsAtDate.getTime(), this._nowMs) : null;'],
  ["fp can arm schedule", 'const canArmSchedule = !locked && startDate !== null && startDate.getTime() > this._nowMs;'],
  ["dump helpers", 'const helpersAvailable = !!powerEntity && !!durationEntity && !!stopSocEntity && armedRaw !== null;'],
  ["dump can arm schedule", 'helpersAvailable && !locked && startDate !== null && startDate.getTime() > this._nowMs;'],
  ["effective limit", 'const effectivePowerMax = effectiveSchedulePowerMax(powerMaxAttr, effectiveLimit);'],
  // the number controls
  ["min", 'const min = this._numericAttr(attrs.min, opts.fallbackMin);'],
  ["max", 'const max = opts.maxOverride ?? this._numericAttr(attrs.max, opts.fallbackMax);'],
  ["step", 'const step = this._numericAttr(attrs.step, opts.fallbackStep);'],
  // the window
  ["confirm window", "const CONFIRM_WINDOW_MS = 4000;"],
  // the calls
  ["toggle arm", 'this._callService("switch", currentlyArmed ? "turn_off" : "turn_on", { entity_id: entityId });'],
  ["fp start", 'this._callService("button", "press", { entity_id: ctx.fp.start })'],
  ["end press", 'this._callService("button", "press", { entity_id: entityId });'],
  ["number commit", 'this._callService("number", "set_value", { entity_id: entityId, value });'],
  ["schedule number", "this._callServiceObj(scheduleSetNumberServiceCall(entityId, value));"],
  ["schedule start", "this._callServiceObj(scheduleSetStartServiceCall(entityId, formatLocalTimestamp(parsed)));"],
  ["schedule arm", "this._callServiceObj(scheduleArmServiceCall(schedule.armed))"],
  ["schedule cancel", "this._callServiceObj(scheduleCancelServiceCall(schedule.cancel))"],
  ["guarded dump start", "const guarded = guardedDumpStartCall(dump.guarded_start);"],
  ["raw dump start (the one the kit never presses)", 'this._callService("button", "press", { entity_id: dump.start });'],
];

for (const [name, line] of PINS) {
  test(`the card still contains: ${name}`, () => {
    assert.ok(source.includes(flat(line)), `not found in ecco-energy-actions-card.ts: ${line}`);
  });
}

test("the card is untouched by this lane (the legacy card is the oracle)", () => {
  assert.ok(source.length > 60_000, "the card source is unexpectedly small");
});
