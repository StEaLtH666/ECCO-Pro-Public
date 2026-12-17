// The reserve as the Exporting card uses it (pure): the planning reserve for the read-only mark on the stop-level slider, and the card's own
// pre-check of what the guarded start script would refuse. The card NEVER writes the reserve (the Controls card does, through its one guarded
// script); it only reads the plan's effective reserve, the figure the guarded start compares the stop level with.
import { BACKEND_SENSOR_IDS, readPlanReserve } from "../../../ecco-energy-actions-card/src/plan/controlsModel.ts";
import type { StatesLike } from "../../../ecco-session-kit/src/types.ts";
import { fill } from "../../../ecco-session-kit/src/format.ts";
import { RESERVE, START_OFF } from "../copy.ts";

/** The two ids of the plan backend that the legacy card names too (its own constants, never typed again here). */
export const EFFECTIVE_RESERVE_ID: string = BACKEND_SENSOR_IDS.effective_reserve;
export const EXPORT_HOLD_ID: string = BACKEND_SENSOR_IDS.export_hold;

export interface ReserveView {
  /** The reserve the plan uses, a whole percent from 0 to 100, or null when it cannot be read. */
  pct: number | null;
  /** The sentence under the slider's mark (the mark's colour, the figure). */
  markText: string;
  /** What is said when there is no mark to point at: the plain statement that it cannot be read, or the figure when it lies outside the slider. */
  plainText: string;
}

export function reserveView(states: StatesLike): ReserveView {
  const r = readPlanReserve(states);
  if (!r.known || r.value === null) return { pct: null, markText: RESERVE.unreadable, plainText: RESERVE.unreadable };
  const n = String(Math.round(r.value));
  return { pct: r.value, markText: fill(RESERVE.mark, { n }), plainText: fill(RESERVE.plain, { n }) };
}

/**
 * Why the card switches Start off BEFORE the guarded script is asked (the script refuses the same cases and fails closed): the reserve
 * cannot be read, the stop level cannot be read, or the stop level is below the reserve. null when none applies. Only more restrictive than
 * the legacy card, never less.
 */
export function startPrecheck(reservePct: number | null, stopPct: number | null): string | null {
  if (reservePct === null) return START_OFF.reserveUnreadable;
  if (stopPct === null) return START_OFF.stopUnreadable;
  if (stopPct < reservePct) return fill(START_OFF.stopBelowReserve, { n: String(Math.round(reservePct)) });
  return null;
}
