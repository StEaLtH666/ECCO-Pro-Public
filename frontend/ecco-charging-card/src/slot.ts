// The Free Power slot of the master view (UI_SPEC 3.3.3 and 3.3.6). Phase 2: lane B's session kit (`ecco-session-kit`) provides the Free
// Power panel, and this card hosts it. Round 1 builds the slot and its tests only; it does NOT contain or copy any Free Power logic.
//
// The contract (so the kit can be plugged in without a change here):
//   * `render(ctx)` returns a Lit template (or nothing). It receives the same hass-derived states as the card, the clock, and `send`, the
//     card's one checked way to make a call: a call that is not allowed is dropped, whoever built it;
//   * `isCall(call)` is the kit's own judgement of a call (its `isSessionCall`): the card allows a slot call ONLY while the slot says yes;
//   * `wantsOpen(ctx)` lets the master open by itself while a session is armed, scheduled, running, starting, ending or failed (UI_SPEC 4.4);
//   * `status(ctx)` (reads only) gives the session's state and the kit's deck sentences, so that the master head can show a running or failed session and the card can say in
//     words what the panel draws nothing for (a failed or unreadable session). No call comes from it.
// A slot that throws is treated as absent: the card never loses its Gentle content to a failing panel.
import type { StatesLike } from "./model/inputs.ts";
import type { SlotCall } from "./model/controls.ts";

/** The seven states of a Free Power session as the slot reports them (the kit's own words for them: nothing here is computed by the card). */
export type SlotState = "idle" | "planned" | "running" | "held" | "stopped" | "needs_you" | "unknown";

/**
 * What the slot says about its session, as plain data: the card draws the head and the empty states from this and never reads the kit. `headline` and `detail` are the kit's own
 * deck sentences (Production words). `engaged` is true when Free Power is doing something or has failed: scheduled, running, starting, ending, waiting for the inverter, ended for
 * safety, failed or unreadable, or armed with a dated start that is held. An idle Free Power whose start is merely held (a start condition is not met) and that has no armed schedule is NOT
 * engaged: it says why in its panel and never takes the head.
 */
export interface SlotStatus {
  state: SlotState;
  headline: string;
  detail: string[];
  engaged: boolean;
  /**
   * Free Power's own active flag is ON while the session cannot be shown as running: its restore waits for the inverter, the inverter is busy with it, or another reading cannot be read.
   * Its settings may then still be in force and grid charging may carry on, so the head says that Free Power is still on (and never "Nothing will start"). `headline` and `detail` already say it.
   */
  stillOn: boolean;
  /** A dated Free Power schedule is armed but its start is held (skip tonight, a failed start condition, an interlock): nothing runs, yet it is not idle. A low-weight head. */
  armedHold: boolean;
}

export interface SlotContext {
  states: StatesLike;
  nowMs: number;
  tz: string;
  /** The measured charging power in watts (the battery power as measured, never a requested number); null when it cannot be read or the telemetry is old. */
  measuredW?: number | null;
  /** The card's checked sender: returns false when the call was dropped. */
  send: (call: SlotCall) => boolean;
  /** The card's configuration blocks the kit reads (free_power, schedule, plan): passed through untouched. */
  config: Readonly<Record<string, unknown>>;
}

export interface FreePowerSlot {
  render(ctx: SlotContext): unknown;
  isCall(call: unknown): boolean;
  wantsOpen?(ctx: SlotContext): boolean;
  /** The session's state and its deck sentences, for the master head and the states the panel draws nothing for. null: the slot cannot say (not configured). Optional; reads only. */
  status?(ctx: SlotContext): SlotStatus | null;
  /** UI5: can the operation really start now (the master head says Ready only then)? null: the slot cannot say. Optional. */
  startability?(ctx: SlotContext): { ready: boolean; why: string | null } | null;
  /** The card gives the slot a way to ask for a repaint (a timer inside the slot changed what it draws). Optional. */
  bind?(host: { requestUpdate(): void }): void;
  /** The card is being removed: stop any timer the slot holds. Optional. */
  dispose?(): void;
}

/** Call a slot method without letting a fault reach the card. */
export function safely<T>(fn: () => T, fallback: T): T {
  try {
    return fn();
  } catch {
    return fallback;
  }
}
