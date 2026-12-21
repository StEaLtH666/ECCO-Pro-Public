// Types of the session kit. Type-only: nothing here exists at run time.
//
// The kit re-hosts the orchestration that lives inline in the Energy Actions card (its willUpdate, the two *VisualStateForInterlock
// readers, _handleEndRestoreClick, the staged-number logic) around the proven pure models of that card. The entity blocks are the Energy
// Actions card's own (config.ts), so the dashboard generator emits them once.
import type { DumpToGridEntities, FreePowerEntities, ScheduleEntities, DumpScheduleEntities } from "../../ecco-energy-actions-card/src/config.ts";
import type { DumpDisplayState, DumpVisualState } from "../../ecco-energy-actions-card/src/dumpState.ts";
import type { FreePowerVisualState } from "../../ecco-energy-actions-card/src/freePowerState.ts";
import type { FreePowerDisplayState } from "../../ecco-energy-actions-card/src/schedule.ts";

export type { DumpToGridEntities, FreePowerEntities, ScheduleEntities, DumpScheduleEntities, DumpDisplayState, DumpVisualState, FreePowerVisualState, FreePowerDisplayState };

/** `hass.states`: the shape of `StatesLike` in the Energy Actions card's plan adapter. */
export type StatesLike = Record<string, { state: string; attributes?: Record<string, unknown> } | undefined>;

export type SessionKind = "free_power" | "dump";

/** The two visual vocabularies are the same seven words. */
export type VisualState = FreePowerVisualState | DumpVisualState;
export type DisplayState = FreePowerDisplayState | DumpDisplayState;

/** The seven states of the master card deck (UI_SPEC 3.3.6 and 3.4.1). */
export type SessionState = "idle" | "planned" | "running" | "held" | "stopped" | "needs_you" | "unknown";
export const SESSION_STATES: readonly SessionState[] = ["idle", "planned", "running", "held", "stopped", "needs_you", "unknown"];

/** One service call, as data. */
export interface SessionCall {
  readonly domain: string;
  readonly service: string;
  readonly data: Readonly<Record<string, unknown>>;
}

/** What `isSessionCall` is judged against: the same blocks the Energy Actions card is configured with. */
export interface SessionConfig {
  free_power?: FreePowerEntities;
  /** The Free Power schedule helpers (the Energy Actions card's top-level `schedule:`). */
  schedule?: ScheduleEntities;
  dump_to_grid?: DumpToGridEntities;
}

/** Optional entities the master cards read beyond the Energy Actions blocks. Every id is optional; an absent one is not evaluated. */
export interface SessionExtraIds {
  /** sensor: the dongle's own list of every inhibit that makes a start refuse (comma or semicolon separated tokens, or NONE). */
  start_inhibit?: string;
  /** sensor: the dongle's one-line acknowledgement of the last request: seq=n;feat=DUMP;res=REFUSED;rc=R_...;up=s. */
  request_ack?: string;
  /** sensor: the plan's export hold (clear or held, attribute held_by). */
  plan_export_hold?: string;
  /** The three Gentle flags: the master cards combine them themselves (data map F-3). */
  gentle?: { active?: string; snapshot_valid?: string; operation_in_progress?: string };
  /** The start-condition readings (UI5 lane C): a Ready badge says Ready only when none of them holds the start. Each key is optional; an absent one is not evaluated, a configured one that cannot be read holds the start. */
  gates?: GateIds;
}

/** The entities the start-condition reading takes. All optional. */
export interface GateIds {
  /** binary_sensor: the dongle's telemetry is arriving (must read on). */
  telemetry_online?: string;
  /** binary_sensor: the inverter configuration readback is arriving (must read on). */
  configuration_online?: string;
  /** binary_sensor: the clock is trusted for timed sessions (must read on). */
  time_trusted?: string;
  /** binary_sensor: a clock correction is running (must read off). */
  rtc_correction?: string;
  /** binary_sensor: a manual inverter write is in progress (must read off). */
  manual_write?: string;
  /** binary_sensor: the Home Assistant start gate of this operation, when that package is installed (must read on; its blocked_by list says why not). */
  start_gate?: string;
}

/** What the start-condition readings say: the plain-words reasons the start is held (empty: nothing holds it). */
export interface GateRead {
  reasons: string[];
}

/** The three Gentle lease flags read as booleans; null is unreadable. */
export interface GentleFlags {
  active: boolean | null;
  snapshotValid: boolean | null;
  operationInProgress: boolean | null;
}
