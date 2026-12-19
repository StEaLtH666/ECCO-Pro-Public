// The session view model (pure): the states in, everything a Free Power or Dump to Grid panel prints and enables out.
//
// This is the orchestration of the Energy Actions card (its willUpdate, tile renderers and interlock helpers, about 150 lines) re-hosted
// around the SAME classifiers, so the visual state, the display state, the interlock and the enabled controls come from the card's own
// proven functions (freePowerState.ts, dumpState.ts, schedule.ts, interlock.ts) and cannot drift. What the kit adds is only ever MORE
// restrictive than the legacy card (a start the legacy card would have enabled can be off here, never the other way round):
//   - Dump to Grid starts only through its guarded script (no script id, no Start);
//   - a hold the dongle or the plan states (a recovery, an override, an unsteady link ...) turns Start and a new Arm off with the reason;
//   - Gentle holding the inverter interlocks both features (the legacy card never knew about Gentle);
//   - End and restore is offered for a RUNNING session only (the recovery variants are Geek).
// The parity suite (test/parity.test.ts) replays the legacy fixtures through both and states each of these differences.
import { canEndDump, canStartDump, canToggleDumpArm, classifyDump, resolveDumpDisplayState, resolveLatchedExportPower, resolveLatchedStopSoc } from "../../ecco-energy-actions-card/src/dumpState.ts";
import { canEndRestore, canStartFreePower, canToggleArm, classifyFreePower } from "../../ecco-energy-actions-card/src/freePowerState.ts";
import { canActWhileInterlocked, interlockMessage, isInterlocked } from "../../ecco-energy-actions-card/src/interlock.ts";
import { classifyRecoveryAction } from "../../ecco-energy-actions-card/src/recoveryPresentation.ts";
import type { RecoveryPresentation } from "../../ecco-energy-actions-card/src/recoveryPresentation.ts";
import { classifySchedule, effectiveSchedulePowerMax, isScheduleBlocked, isScheduleRejected, resolveDisplayState, scheduleFieldsLocked } from "../../ecco-energy-actions-card/src/schedule.ts";
import { toBoolean, toNumber } from "../../ecco-energy-actions-card/src/utils/format.ts";
import { formatCountdown } from "../../ecco-energy-actions-card/src/utils/time.ts";
import { productionViolations, productionWords } from "../../ecco-design/src/wording.ts";
import { readTokens } from "../../ecco-design/src/read.ts";
import { startCall } from "./calls.ts";
import { FEATURE_NAME, HOLD_IGNORED, HOLD_OVERRIDES_UNREADABLE, HOLD_OVERRIDE_UNNAMED, HOLD_REASON, HOLD_UNKNOWN_TOKEN, HOLD_UNREADABLE, INTERLOCK, END_WORDS, OVERRIDE_WORDS } from "./copy.ts";
import { entityState, gentleHolds, gentleUnreadable, numericAttr, readDumpInputs, readFreePowerInputs } from "./read.ts";
import type { StagedKey, StagedValues } from "./staged.ts";
import { clockText, dayClockText, minutesBetween, parseNaive, wallClock } from "./time.ts";
import type { DisplayState, DumpScheduleEntities, DumpToGridEntities, FreePowerEntities, GateRead, GentleFlags, ScheduleEntities, SessionKind, SessionState, StatesLike, VisualState } from "./types.ts";

// ---- small shapes ------------------------------------------------------------------------------------------------------------------------

export interface FieldVM {
  key: StagedKey;
  /** The entity this field writes (null when the helper is not configured). */
  entityId: string | null;
  /** What to show: the pending value if one is staged, else the entity's own number. null is unreadable: the view prints "--", never 0 and never the minimum. */
  value: number | null;
  /** What the entity reports. */
  entityValue: number | null;
  min: number;
  max: number;
  step: number;
  disabled: boolean;
}

export interface ScheduleVM {
  configured: boolean;
  /** The CONFIRMED state of the arm helper (never an optimistic guess): true, false or null when it cannot be read. */
  armedRaw: boolean | null;
  banner: boolean;
  locked: boolean;
  startMs: number | null;
  /** "Sun 13 Dec 12:00" */
  startText: string | null;
  /** "2h 30m", or null once the start has passed or when it cannot be read. */
  startsIn: string | null;
  powerW: number | null;
  durationMin: number | null;
  stopSoc: number | null;
  fields: FieldVM[];
  lastResult: string | undefined;
  rejected: boolean;
  blocked: boolean;
  helpersAvailable: boolean;
  canArm: boolean;
  /** The value of the datetime-local input ("2026-12-13T12:00"), the owner's wall clock, or "". */
  datetimeLocal: string;
  /** The earliest the input accepts ("now" on the same wall clock). */
  minDatetimeLocal: string;
}

export type EndKind = "none" | "normal" | "safety" | "unknown";

export interface PlanHoldRead {
  /** "unconfigured": the card was not given the hold sensor. */
  status: "unconfigured" | "clear" | "held" | "unreadable";
  /** Words for what holds ("Hold battery is on"), possibly empty. */
  by: string[];
}

export interface SessionOptions {
  /** The Home Assistant time zone (hass.config.time_zone). Absent: the browser's, as the legacy card. */
  timeZone?: string;
  /** The card's optimistic numbers. */
  staged?: StagedValues | null;
  /** The three Gentle flags (null: not configured). */
  gentle?: GentleFlags | null;
  /** The dongle's start inhibit tokens: undefined when the sensor is not configured, null when it cannot be read. */
  startInhibit?: string[] | null | undefined;
  /** Dump to Grid only: the plan's export hold. */
  planHold?: PlanHoldRead | null;
  /** The card's own reason a start is off (for example a stop level below the reserve); null for none. */
  startBlock?: string | null;
  /** The last end reason text, for a kind whose block has no entity for it. */
  lastEnd?: string | null;
  /** UI5: what the start-condition readings say (telemetry, configuration, clock, clock correction, manual write, the Home Assistant start gate). Absent: nothing configured. */
  gates?: GateRead | null;
}

export interface SessionVM {
  kind: SessionKind;
  /** The legacy classifier's answer (hardware state). */
  visual: VisualState;
  /** After the schedule and the interlock overlays, exactly as the legacy pill shows it. */
  display: DisplayState;
  /** The seven-state deck key. */
  state: SessionState;
  /** The key of the copy row: kind and state. */
  copyKey: string;
  armed: boolean;
  interlocked: boolean;
  interlockText: string | null;
  /** Reasons a start is held (plain words, no trailing full stop); empty for none. */
  holdReasons: string[];
  /** Why Start (or a new Arm) is off, in plain words, or null. */
  startOffWhy: string | null;
  canStart: boolean;
  /**
   * UI5 (owner item 7): the operation could really start now, which is the only time a "Ready" badge may say Ready. The hardware is idle or armed, nothing is interlocked or held
   * (the dongle's inhibits, the plan hold, the start-condition readings), the guarded start exists where one is needed and the card's own pre-check passes. It is NOT a promise: the
   * dongle checks again at the press. A held, running, scheduled or failed session is never startable.
   */
  startable: boolean;
  canArm: boolean;
  canEnd: boolean;
  statusText: string | undefined;
  snapshotValid: boolean | null;
  endsAtText: string | undefined;
  endsAtMs: number | null;
  /** "40m 00s" while a session runs and has time left, else null. */
  countdown: string | null;
  endsClock: string | null;
  /** The manual staging fields (power, stop level when Dump, duration). */
  fields: FieldVM[];
  schedule: ScheduleVM;
  /** Dump to Grid: the values LATCHED at start (never the staged numbers), null when unreadable. */
  latchedPowerW: number | null;
  latchedStopSoc: number | null;
  batterySoc: number | null;
  lastEnd: { text: string | undefined; kind: EndKind; words: string | null };
  /** The one-line reading of a recovery state, in Production words, or null. Its action label is never offered. */
  failureLine: string | null;
  /** The legacy presentation of a recovery (explanation and the action it would have offered): kept for tests; no control is drawn from it. */
  recovery: RecoveryPresentation | null;
}

// ---- readers -----------------------------------------------------------------------------------------------------------------------------

/** The dongle's start inhibit tokens: undefined when not configured, null when the sensor cannot be read. */
export function readStartInhibit(states: StatesLike, id: string | undefined): string[] | null | undefined {
  if (!id) return undefined;
  return readTokens(states, id);
}

/** The plan's export hold. `held` for any readable state other than `clear` (fail closed); a missing or unreadable sensor is `unreadable`. */
export function readPlanHold(states: StatesLike, id: string | undefined): PlanHoldRead {
  if (!id) return { status: "unconfigured", by: [] };
  const s = states[id]?.state;
  if (typeof s !== "string" || s === "" || s === "unknown" || s === "unavailable") return { status: "unreadable", by: [] };
  if (s === "clear") return { status: "clear", by: [] };
  const raw = states[id]?.attributes?.["held_by"];
  const parts = (Array.isArray(raw) ? raw.map(String) : String(raw ?? "").split(/[,;]/)).map((x) => x.trim().toLowerCase()).filter(Boolean);
  const words = [...new Set(parts.map((p) => OVERRIDE_WORDS[p] ?? HOLD_OVERRIDE_UNNAMED))];
  return { status: "held", by: words.length ? words : [HOLD_OVERRIDE_UNNAMED] };
}

/** What a last-end reason means to the owner. A safety stop is the one the card shows as its own state. */
export function classifyEnd(text: string | undefined | null): { kind: EndKind; words: string | null } {
  if (typeof text !== "string") return { kind: "none", words: null };
  const t = text.trim();
  if (t === "" || t === "unknown" || t === "unavailable") return { kind: "none", words: null };
  if (/STOP SOC REACHED/i.test(t)) return { kind: "normal", words: END_WORDS.stopLevel };
  if (/DURATION EXPIRED/i.test(t)) return { kind: "normal", words: END_WORDS.time };
  if (/manual End/i.test(t)) return { kind: "normal", words: END_WORDS.you };
  if (/TELEMETRY LOST|CONFIG READBACK STALE|CONFIG DRIFT|POWER RUNAWAY|NET GRID EXPORT|ESP RESTARTED|WRITE LOCK STUCK|failing closed/i.test(t)) return { kind: "safety", words: END_WORDS.safety };
  return { kind: "unknown", words: null };
}

// ---- holds -------------------------------------------------------------------------------------------------------------------------------

const HOLD_ORDER = ["RECOVERY_LATCH", "SKIP_TONIGHT", "HOLD_BATTERY", "PREPARE_POWER_CUT", "PROFILE_NOT_VALID", "SUPERVISION_NOT_STABLE", "DEADMAN_SUSPECT", "CT_UNTRUSTED", "OTHER_LEASE"];

/** Words for the dongle's start inhibit tokens, most important first. null (unreadable) is one reason; an unnamed token never prints its code. */
export function holdReasonsFromInhibit(tokens: string[] | null | undefined): string[] {
  if (tokens === undefined) return [];
  if (tokens === null) return [HOLD_UNREADABLE];
  const up = tokens.map((t) => t.toUpperCase()).filter((t) => !HOLD_IGNORED.includes(t));
  const known = HOLD_ORDER.filter((t) => up.includes(t)).map((t) => HOLD_REASON[t] as string);
  const other = up.some((t) => !HOLD_ORDER.includes(t)) ? [HOLD_UNKNOWN_TOKEN] : [];
  return [...known, ...other];
}

/** The plan hold as reasons (Dump to Grid only): the guarded start refuses while an override is on or its records cannot be read. */
export function holdReasonsFromPlan(hold: PlanHoldRead | null | undefined): string[] {
  if (!hold || hold.status === "unconfigured" || hold.status === "clear") return [];
  if (hold.status === "unreadable") return [HOLD_OVERRIDES_UNREADABLE];
  return hold.by;
}

// ---- the seven states ------------------------------------------------------------------------------------------------------------------------

/** The deck state. Hardware states first (as the legacy classifier ranks them), then what holds a start, then the schedule, then how the last session ended. */
export function deckState(visual: VisualState, display: DisplayState, held: boolean, endKind: EndKind): SessionState {
  if (visual === "unavailable") return "unknown";
  if (visual === "recovery_attention") return "needs_you";
  if (visual === "active") return "running";
  if (visual === "busy" || visual === "deferred") return "held";
  if (display === "interlocked" || held) return "held";
  if (display === "scheduled") return "planned";
  if (visual === "ready" && endKind === "safety") return "stopped";
  return "idle";
}

// ---- fields ------------------------------------------------------------------------------------------------------------------------------------

interface FieldSpec {
  key: StagedKey;
  entityId: string | undefined;
  fallbackMin: number;
  fallbackMax: number;
  fallbackStep: number;
  maxOverride?: number;
  disabled: boolean;
}

function fieldVM(spec: FieldSpec, states: StatesLike, staged: StagedValues | null | undefined, nowMs: number): FieldVM {
  const attrs = (spec.entityId ? states[spec.entityId]?.attributes : undefined) ?? {};
  const entityValue = toNumber(entityState(states, spec.entityId));
  const min = numericAttr(attrs["min"], spec.fallbackMin);
  const max = spec.maxOverride ?? numericAttr(attrs["max"], spec.fallbackMax);
  const step = numericAttr(attrs["step"], spec.fallbackStep);
  return {
    key: spec.key,
    entityId: spec.entityId ?? null,
    value: staged ? staged.value(spec.key, entityValue, nowMs) : entityValue,
    entityValue,
    min,
    max,
    step,
    disabled: spec.disabled || !spec.entityId || states[spec.entityId] === undefined,
  };
}

const pad2 = (n: number): string => String(n).padStart(2, "0");

/** "2026-12-13 12:00:00" to "2026-12-13T12:00" for a datetime-local input; "" when the text is not that shape. */
export function toDatetimeLocal(text: string | undefined): string {
  const m = /^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::\d{2})?$/.exec((text ?? "").trim());
  return m ? `${m[1]}T${m[2]}:${m[3]}` : "";
}

/** A datetime-local value ("2026-12-13T12:00" or with seconds) as the "YYYY-MM-DD HH:MM:SS" text the helper takes; null when it is not a date and time. */
export function fromDatetimeLocal(raw: string | undefined | null): string | null {
  const m = /^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?$/.exec((raw ?? "").trim());
  if (!m) return null;
  const hh = Number(m[2]);
  const mi = Number(m[3]);
  const ss = m[4] === undefined ? 0 : Number(m[4]);
  if (hh > 23 || mi > 59 || ss > 59) return null;
  return `${m[1]} ${pad2(hh)}:${pad2(mi)}:${pad2(ss)}`;
}

/** The wall clock of `nowMs` as a datetime-local value, in the zone (or the browser's). */
export function nowDatetimeLocal(nowMs: number, timeZone?: string): string {
  if (!timeZone) {
    const d = new Date(nowMs);
    return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}T${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
  }
  const w = wallClock(nowMs, timeZone);
  return w === null ? "" : `${w.y}-${pad2(w.mo)}-${pad2(w.d)}T${pad2(w.h)}:${pad2(w.mi)}`;
}

function scheduleVM(kind: SessionKind, schedule: ScheduleEntities | DumpScheduleEntities | undefined, states: StatesLike, staged: StagedValues | null | undefined, nowMs: number, tz: string | undefined): ScheduleVM {
  if (!schedule) {
    return {
      configured: false, armedRaw: null, banner: false, locked: false, startMs: null, startText: null, startsIn: null, powerW: null, durationMin: null,
      stopSoc: null, fields: [], lastResult: undefined, rejected: false, blocked: false, helpersAvailable: false, canArm: false, datetimeLocal: "", minDatetimeLocal: "",
    };
  }
  const armedRaw = toBoolean(entityState(states, schedule.armed));
  const banner = classifySchedule({ armed: armedRaw }) === "armed";
  const locked = scheduleFieldsLocked(armedRaw);
  const startText = entityState(states, schedule.start);
  const startMs = parseNaive(startText, tz);
  const lastResult = entityState(states, schedule.last_result);
  const powerEntity = states[schedule.power];
  const dumpSchedule = kind === "dump" ? (schedule as DumpScheduleEntities) : undefined;

  // The scheduled power ceiling: the helper's own max, lowered by the schedule status sensor's effective limit when that is lower (never raised).
  let powerMax: number | undefined;
  if (kind === "free_power") {
    const limitAttr = states[schedule.status]?.attributes?.["effective_power_limit_w"];
    const limit = typeof limitAttr === "number" ? limitAttr : toNumber(typeof limitAttr === "string" ? limitAttr : undefined);
    powerMax = effectiveSchedulePowerMax(numericAttr(powerEntity?.attributes?.["max"], 8000), limit);
  }
  const fields: FieldVM[] = [
    fieldVM({ key: "schedule_power", entityId: schedule.power, fallbackMin: 500, fallbackMax: 8000, fallbackStep: 100, maxOverride: powerMax, disabled: locked }, states, staged, nowMs),
  ];
  if (dumpSchedule) {
    fields.push(fieldVM({ key: "schedule_stop_soc", entityId: dumpSchedule.stop_soc, fallbackMin: 10, fallbackMax: 90, fallbackStep: 1, disabled: locked }, states, staged, nowMs));
  }
  fields.push(fieldVM({ key: "schedule_duration", entityId: schedule.duration, fallbackMin: 1, fallbackMax: 240, fallbackStep: 1, disabled: locked }, states, staged, nowMs));

  const helpersAvailable =
    kind === "dump"
      ? !!powerEntity && !!states[schedule.duration] && !!(dumpSchedule && states[dumpSchedule.stop_soc]) && armedRaw !== null
      : true;
  const future = startMs !== null && startMs > nowMs;
  return {
    configured: true,
    armedRaw,
    banner,
    locked,
    startMs,
    startText: dayClockText(startMs, tz),
    startsIn: startMs !== null ? formatCountdown(startMs, nowMs) : null,
    powerW: toNumber(entityState(states, schedule.power)),
    durationMin: toNumber(entityState(states, schedule.duration)),
    stopSoc: dumpSchedule ? toNumber(entityState(states, dumpSchedule.stop_soc)) : null,
    fields,
    lastResult,
    rejected: isScheduleRejected(lastResult) || (kind === "dump" && !!lastResult && /^FAILED/i.test(lastResult.trim())),
    blocked: isScheduleBlocked(lastResult),
    helpersAvailable,
    canArm: helpersAvailable && !locked && future,
    datetimeLocal: toDatetimeLocal(startText),
    minDatetimeLocal: nowDatetimeLocal(nowMs, tz),
  };
}

// ---- the view model ---------------------------------------------------------------------------------------------------------------------------

/**
 * `sessionVM(kind, cfg, schedule, states, siblingState, nowMs, opts)`.
 *
 * `cfg` is the Energy Actions block of the feature (`free_power:` or `dump_to_grid:`). `schedule` is its schedule block: Free Power's is the
 * card's top-level `schedule:`; Dump to Grid's is inside its own block, so for Dump an absent `schedule` is read from `cfg.schedule`.
 * `siblingState` is the OTHER feature's visual state (read with `siblingVisualState`), null when it is not configured.
 */
export function sessionVM(
  kind: SessionKind,
  cfg: FreePowerEntities | DumpToGridEntities,
  schedule: ScheduleEntities | DumpScheduleEntities | undefined,
  states: StatesLike,
  siblingState: VisualState | null,
  nowMs: number,
  opts: SessionOptions = {},
): SessionVM {
  const tz = opts.timeZone;
  const dump = kind === "dump" ? (cfg as DumpToGridEntities) : undefined;
  const fp = kind === "free_power" ? (cfg as FreePowerEntities) : undefined;
  const sched = schedule ?? dump?.schedule;

  // the legacy classifiers, on the legacy inputs
  const visual: VisualState = dump ? classifyDump(readDumpInputs(dump, states)) : classifyFreePower(readFreePowerInputs(fp as FreePowerEntities, states));
  const schedVm = scheduleVM(kind, sched, states, opts.staged, nowMs, tz);

  // display state: a CONFIRMED armed schedule may only upgrade the plain "ready"; then the interlock may replace ready, armed and scheduled
  let scheduled: DisplayState = visual;
  if (sched) {
    scheduled = dump ? resolveDumpDisplayState(visual, schedVm.armedRaw) : resolveDisplayState(visual, classifySchedule({ armed: schedVm.armedRaw }));
  }
  const siblingLabel = kind === "free_power" ? FEATURE_NAME.dump : FEATURE_NAME.free_power;
  const legacyInterlocked = isInterlocked(visual, siblingState);
  const idleOrArmed = visual === "ready" || visual === "armed";
  const gentleFlags = opts.gentle ?? null;
  const gentleHeld = idleOrArmed && (gentleHolds(gentleFlags) || gentleUnreadable(gentleFlags));
  const interlocked = legacyInterlocked || gentleHeld;
  const interlockText = legacyInterlocked
    ? interlockMessage(siblingLabel, siblingState)
    : gentleHeld
      ? gentleHolds(gentleFlags)
        ? INTERLOCK.gentle
        : INTERLOCK.gentleUnreadable
      : null;
  const display: DisplayState = interlocked ? "interlocked" : scheduled;

  // what holds a start (only meaningful while the feature itself is idle or armed)
  const holdReasons: string[] = [];
  if (idleOrArmed && !interlocked) {
    // the dongle's inhibits first, then the plan hold, then the start conditions; one reason is said once
    for (const r of [...holdReasonsFromInhibit(opts.startInhibit), ...(dump ? holdReasonsFromPlan(opts.planHold) : []), ...(opts.gates?.reasons ?? [])]) if (!holdReasons.includes(r)) holdReasons.push(r);
  }
  const held = holdReasons.length > 0;

  // the controls: the legacy gates, then the extra reasons (only ever more restrictive)
  const startAvailable = dump ? startCall("dump", { dump_to_grid: dump }) !== null : true;
  const baseStart = dump ? canStartDump(visual) : canStartFreePower(visual);
  const baseArm = dump ? canToggleDumpArm(visual) : canToggleArm(visual);
  const baseEnd = dump ? canEndDump(visual) : canEndRestore(visual);
  const startBlock = opts.startBlock ?? null;
  const canStart = canActWhileInterlocked(baseStart, interlocked) && !held && startAvailable && startBlock === null;
  const canArm = canActWhileInterlocked(baseArm, interlocked) && (visual === "armed" || (!held && startAvailable));
  const canEnd = visual === "active" && baseEnd;
  const startOffWhy = interlocked ? interlockText : held ? (holdReasons[0] as string) : !startAvailable ? "the guarded start is not set up" : startBlock;
  const startable = idleOrArmed && !interlocked && !held && startAvailable && startBlock === null;

  // time
  const endsAtText = entityState(states, cfg.ends_at);
  const endsAtMs = parseNaive(endsAtText, tz);
  const countdown = endsAtMs !== null ? formatCountdown(endsAtMs, nowMs) : null;

  // fields (manual staging): disabled while interlocked, as the legacy sliders
  const fields: FieldVM[] = [];
  if (fp) {
    fields.push(fieldVM({ key: "power", entityId: fp.max_charge_power, fallbackMin: 500, fallbackMax: 8000, fallbackStep: 100, disabled: interlocked }, states, opts.staged, nowMs));
    fields.push(fieldVM({ key: "duration", entityId: fp.duration, fallbackMin: 1, fallbackMax: 240, fallbackStep: 1, disabled: interlocked }, states, opts.staged, nowMs));
  } else if (dump) {
    fields.push(fieldVM({ key: "power", entityId: dump.export_power, fallbackMin: 500, fallbackMax: 8000, fallbackStep: 100, disabled: interlocked }, states, opts.staged, nowMs));
    fields.push(fieldVM({ key: "stop_soc", entityId: dump.stop_soc, fallbackMin: 10, fallbackMax: 90, fallbackStep: 1, disabled: interlocked }, states, opts.staged, nowMs));
    fields.push(fieldVM({ key: "duration", entityId: dump.duration, fallbackMin: 1, fallbackMax: 240, fallbackStep: 1, disabled: interlocked }, states, opts.staged, nowMs));
  }

  // how the last session ended
  const endText = dump ? entityState(states, dump.last_end_reason) : undefined;
  const lastEndText = opts.lastEnd ?? endText;
  const end = classifyEnd(lastEndText);

  const statusText = entityState(states, cfg.status);
  const snapshotValid = toBoolean(entityState(states, cfg.snapshot_valid));
  const state = deckState(visual, display, held, end.kind);

  // the failure line of a recovery: the legacy explanation in Production words, only if it then passes the Production lint
  let recovery: RecoveryPresentation | null = null;
  let failureLine: string | null = null;
  if (visual === "recovery_attention") {
    recovery = classifyRecoveryAction({ statusText, snapshotValid });
    const line = recovery.explanation ? productionWords(recovery.explanation) : null;
    failureLine = line !== null && productionViolations(line).length === 0 ? line : null;
  }

  return {
    kind,
    visual,
    display,
    state,
    copyKey: `${kind}:${state}`,
    armed: visual === "armed",
    interlocked,
    interlockText,
    holdReasons,
    startOffWhy,
    canStart,
    startable,
    canArm,
    canEnd,
    statusText,
    snapshotValid,
    endsAtText,
    endsAtMs,
    countdown,
    endsClock: clockText(endsAtMs, tz),
    fields,
    schedule: schedVm,
    latchedPowerW: dump ? resolveLatchedExportPower(toNumber(entityState(states, dump.active_export_power)), statusText) : null,
    latchedStopSoc: dump ? resolveLatchedStopSoc(toNumber(entityState(states, dump.active_stop_soc)), statusText) : null,
    batterySoc: dump ? toNumber(entityState(states, dump.battery_soc)) : null,
    lastEnd: { text: lastEndText ?? undefined, kind: end.kind, words: end.words },
    failureLine,
    recovery,
  };
}

/** Minutes left in a running session, rounded to the minute, or null. */
export function minutesLeft(vm: SessionVM, nowMs: number): number | null {
  return minutesBetween(nowMs, vm.endsAtMs);
}
