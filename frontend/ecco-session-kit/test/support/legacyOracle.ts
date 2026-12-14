// The Energy Actions card's orchestration, TRANSCRIBED line for line from `ecco-energy-actions-card.ts` (the legacy card is frozen, so it is
// the oracle). Each function names the card lines it copies; `legacyDrift.test.ts` pins every one of those lines in the card's source, so if
// the card ever changes, the transcription fails loudly instead of silently disagreeing with it.
//
// The card itself cannot run in node (decorators, extension-less value imports, a Lit element), so this file is the faithful stand-in; the
// live-card oracle (legacyLive.test.ts) bundles the real card and compares the same cases when an esbuild is on the PC.
import { canStartDump, canEndDump, canToggleDumpArm, classifyDump, resolveDumpDisplayState } from "../../../ecco-energy-actions-card/src/dumpState.ts";
import type { DumpVisualState } from "../../../ecco-energy-actions-card/src/dumpState.ts";
import { canEndRestore, canStartFreePower, canToggleArm, classifyFreePower } from "../../../ecco-energy-actions-card/src/freePowerState.ts";
import type { FreePowerVisualState } from "../../../ecco-energy-actions-card/src/freePowerState.ts";
import { canActWhileInterlocked, interlockMessage, isInterlocked } from "../../../ecco-energy-actions-card/src/interlock.ts";
import { classifySchedule, effectiveSchedulePowerMax, resolveDisplayState, scheduleFieldsLocked } from "../../../ecco-energy-actions-card/src/schedule.ts";
import { toBoolean, toNumber } from "../../../ecco-energy-actions-card/src/utils/format.ts";
import { formatCountdown, parseLocalTimestamp } from "../../../ecco-energy-actions-card/src/utils/time.ts";
import type { DumpToGridEntities, FreePowerEntities, ScheduleEntities, StatesLike } from "../../src/types.ts";

type Visual = FreePowerVisualState | DumpVisualState;

/** `_entityState` */
const entityState = (states: StatesLike, id: string | undefined): string | undefined => (id ? states[id]?.state : undefined);

/** `_numericAttr` */
function numericAttr(raw: unknown, fallback: number): number {
  if (typeof raw === "number" && Number.isFinite(raw)) return raw;
  if (typeof raw === "string") {
    const n = toNumber(raw);
    if (n !== null) return n;
  }
  return fallback;
}

/** `_renderFreePowerTile` / `willUpdate` / `_freePowerVisualStateForInterlock`: the classifier input. */
export function fpInputs(fp: FreePowerEntities, states: StatesLike) {
  const active = toBoolean(entityState(states, fp.active));
  const armed = toBoolean(entityState(states, fp.write_enable));
  const operationInProgress = toBoolean(entityState(states, fp.operation_in_progress));
  const statusText = entityState(states, fp.status);
  return { active, armed, operationInProgress, statusText };
}

/** `_renderDumpToGridTile` / `willUpdate` / `_dumpVisualStateForInterlock`: the classifier input. */
export function dumpInputs(dump: DumpToGridEntities, states: StatesLike) {
  const active = toBoolean(entityState(states, dump.active));
  const armed = toBoolean(entityState(states, dump.write_enable));
  const operationInProgress = toBoolean(entityState(states, dump.operation_in_progress));
  const snapshotValid = toBoolean(entityState(states, dump.snapshot_valid));
  const statusText = entityState(states, dump.status);
  return { active, armed, operationInProgress, snapshotValid, statusText };
}

export interface LegacyTile {
  visual: Visual;
  display: string;
  interlocked: boolean;
  interlockText: string | null;
  canStart: boolean;
  canArm: boolean;
  /** the End button as the card draws it for the ACTIVE body: `canEndRestore("active")` / `canEndDump("active")` */
  canEndActive: boolean;
  /** whether the card has any End button at all in this visual state */
  endButtonInBody: boolean;
}

/** The Free Power tile of `_renderFreePowerTile` and `_renderNowPanel`. */
export function legacyFreePowerTile(fp: FreePowerEntities, schedule: ScheduleEntities | undefined, states: StatesLike, dumpVisual: Visual | null): LegacyTile {
  const visualState = classifyFreePower(fpInputs(fp, states));
  const scheduleArmedRaw = schedule ? toBoolean(entityState(states, schedule.armed)) : null;
  const scheduleBanner = classifySchedule({ armed: scheduleArmedRaw });
  const scheduledDisplayState = schedule ? resolveDisplayState(visualState, scheduleBanner) : visualState;
  const interlocked = isInterlocked(visualState, dumpVisual);
  const displayState = interlocked ? "interlocked" : scheduledDisplayState;
  const canStart = canActWhileInterlocked(canStartFreePower(visualState), interlocked);
  const canArm = canActWhileInterlocked(canToggleArm(visualState), interlocked);
  return {
    visual: visualState,
    display: displayState,
    interlocked,
    interlockText: interlocked ? interlockMessage("Dump to Grid", dumpVisual) : null,
    canStart,
    canArm,
    canEndActive: canEndRestore("active"),
    endButtonInBody: visualState === "active" || visualState === "recovery_attention",
  };
}

/** The Dump to Grid tile of `_renderDumpToGridTile` and `_renderDumpNowPanel`. */
export function legacyDumpTile(dump: DumpToGridEntities, states: StatesLike, freePowerVisual: Visual | null): LegacyTile {
  const visualState = classifyDump(dumpInputs(dump, states));
  const schedule = dump.schedule;
  const scheduleArmed = schedule ? toBoolean(entityState(states, schedule.armed)) : null;
  const scheduledDisplayState = resolveDumpDisplayState(visualState, scheduleArmed);
  const interlocked = isInterlocked(visualState, freePowerVisual);
  const displayState = interlocked ? "interlocked" : scheduledDisplayState;
  const canStart = canActWhileInterlocked(canStartDump(visualState), interlocked);
  const canArm = canActWhileInterlocked(canToggleDumpArm(visualState), interlocked);
  return {
    visual: visualState,
    display: displayState,
    interlocked,
    interlockText: interlocked ? interlockMessage("Free Power", freePowerVisual) : null,
    canStart,
    canArm,
    canEndActive: canEndDump("active"),
    endButtonInBody: visualState === "active" || visualState === "recovery_attention" || visualState === "deferred",
  };
}

/** `_freePowerVisualStateForInterlock` / `_dumpVisualStateForInterlock`: null when the block is not configured. */
export const legacyFpVisual = (fp: FreePowerEntities | undefined, states: StatesLike): FreePowerVisualState | null => (fp ? classifyFreePower(fpInputs(fp, states)) : null);
export const legacyDumpVisual = (dump: DumpToGridEntities | undefined, states: StatesLike): DumpVisualState | null => (dump ? classifyDump(dumpInputs(dump, states)) : null);

/** `_renderActiveBody`: the countdown. */
export function legacyCountdown(endsAtText: string | undefined, nowMs: number): string | null {
  const endsAtDate = parseLocalTimestamp(endsAtText);
  return endsAtDate ? formatCountdown(endsAtDate.getTime(), nowMs) : null;
}

export interface LegacyField {
  min: number;
  max: number;
  step: number;
  /** the slider's disabled flag as the card sets it */
  disabled: boolean;
}

/** `_renderNumberControl`: min, max and step from the entity's attributes with the card's fallbacks. */
export function legacyNumberControl(states: StatesLike, id: string | undefined, fb: { min: number; max: number; step: number }, maxOverride?: number): { min: number; max: number; step: number } {
  const attrs = (id ? states[id]?.attributes : undefined) ?? {};
  const min = numericAttr(attrs["min"], fb.min);
  const max = maxOverride ?? numericAttr(attrs["max"], fb.max);
  const step = numericAttr(attrs["step"], fb.step);
  return { min, max, step };
}

/** `_renderLaterPanel` (Free Power) */
export function legacyFpLater(schedule: ScheduleEntities, states: StatesLike, nowMs: number) {
  const armedRaw = toBoolean(entityState(states, schedule.armed));
  const locked = scheduleFieldsLocked(armedRaw);
  const startDate = parseLocalTimestamp(entityState(states, schedule.start));
  const powerEntity = states[schedule.power];
  const statusEntity = states[schedule.status];
  const effectiveLimitAttr = statusEntity?.attributes?.["effective_power_limit_w"];
  const effectiveLimit = typeof effectiveLimitAttr === "number" ? effectiveLimitAttr : toNumber(typeof effectiveLimitAttr === "string" ? effectiveLimitAttr : undefined);
  const powerMaxAttr = numericAttr(powerEntity?.attributes?.["max"], 8000);
  const effectivePowerMax = effectiveSchedulePowerMax(powerMaxAttr, effectiveLimit);
  const canArmSchedule = !locked && startDate !== null && startDate.getTime() > nowMs;
  return { armedRaw, locked, canArmSchedule, effectivePowerMax };
}

/** `_renderDumpLaterPanel` */
export function legacyDumpLater(dump: DumpToGridEntities, states: StatesLike, nowMs: number) {
  const schedule = dump.schedule!;
  const armedRaw = toBoolean(entityState(states, schedule.armed));
  const locked = scheduleFieldsLocked(armedRaw);
  const startDate = parseLocalTimestamp(entityState(states, schedule.start));
  const powerEntity = states[schedule.power];
  const durationEntity = states[schedule.duration];
  const stopSocEntity = states[schedule.stop_soc];
  const helpersAvailable = !!powerEntity && !!durationEntity && !!stopSocEntity && armedRaw !== null;
  const canArmSchedule = helpersAvailable && !locked && startDate !== null && startDate.getTime() > nowMs;
  return { armedRaw, locked, helpersAvailable, canArmSchedule };
}

/** The calls the card's handlers send, as `[domain, service, data]`. */
export const legacyCalls = {
  /** `_toggleArm` */
  toggleArm: (entityId: string, currentlyArmed: boolean) => ["switch", currentlyArmed ? "turn_off" : "turn_on", { entity_id: entityId }] as const,
  /** the Free Power Start Now button */
  freePowerStart: (fp: FreePowerEntities) => ["button", "press", { entity_id: fp.start }] as const,
  /** `_handleEndRestoreClick` / `_handleEndDumpClick`, on the second tap */
  endRestore: (entityId: string) => ["button", "press", { entity_id: entityId }] as const,
  /** `_commitNumber` / `_commitDumpNumber` */
  commitNumber: (entityId: string, value: number) => ["number", "set_value", { entity_id: entityId, value }] as const,
  /** `_commitScheduleNumber` / `_commitDumpScheduleNumber` (scheduleSetNumberServiceCall) */
  commitScheduleNumber: (entityId: string, value: number) => ["input_number", "set_value", { entity_id: entityId, value }] as const,
  /** `_handleScheduleStartChange` (scheduleSetStartServiceCall) */
  scheduleStart: (entityId: string, stamp: string) => ["input_datetime", "set_datetime", { entity_id: entityId, datetime: stamp }] as const,
  /** `scheduleArmServiceCall` */
  scheduleArm: (entityId: string) => ["input_boolean", "turn_on", { entity_id: entityId }] as const,
  /** `scheduleCancelServiceCall` */
  scheduleCancel: (entityId: string) => ["script", "turn_on", { entity_id: entityId }] as const,
  /** `_pressDumpStart` with guarded_start set */
  dumpStartGuarded: (guarded: string) => ["script", "turn_on", { entity_id: guarded }] as const,
  /** `_pressDumpStart` with no guarded_start (the legacy card presses the raw button; the kit never does) */
  dumpStartRaw: (dump: DumpToGridEntities) => ["button", "press", { entity_id: dump.start }] as const,
};
