// The Free Power slot of the master view (UI_SPEC 3.3.3 and 3.3.6). Phase 2: lane B's session kit (`ecco-session-kit`) provides the Free
// Power panel, and this card hosts it. Round 1 builds the slot and its tests only; it does NOT contain or copy any Free Power logic.
//
// The contract (so the kit can be plugged in without a change here):
//   * `render(ctx)` returns a Lit template (or nothing). It receives the same hass-derived states as the card, the clock, and `send`, the
//     card's one checked way to make a call: a call that is not allowed is dropped, whoever built it;
//   * `isCall(call)` is the kit's own judgement of a call (its `isSessionCall`): the card allows a slot call ONLY while the slot says yes;
//   * `wantsOpen(ctx)` lets the master open by itself while a session is armed, scheduled, running, starting, ending or failed (UI_SPEC 4.4).
// A slot that throws is treated as absent: the card never loses its Gentle content to a failing panel.
import type { StatesLike } from "./model/inputs.ts";
import type { SlotCall } from "./model/controls.ts";

export interface SlotContext {
  states: StatesLike;
  nowMs: number;
  tz: string;
  /** The card's checked sender: returns false when the call was dropped. */
  send: (call: SlotCall) => boolean;
  /** The card's configuration blocks the kit reads (free_power, schedule, plan): passed through untouched. */
  config: Readonly<Record<string, unknown>>;
}

export interface FreePowerSlot {
  render(ctx: SlotContext): unknown;
  isCall(call: unknown): boolean;
  wantsOpen?(ctx: SlotContext): boolean;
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
