// The Dump to Grid start refuses an export that would run into a charging slot of the inverter (or start within 5 minutes after the export would end: the inverter's clock may
// run ahead). The card says so BEFORE the Start is tried, so the Ready badge is not shown for a start the dongle would refuse (UI5, owner item 7). Pure.
//
// The rule is the firmware's own (start_dump_to_grid_override): slot i runs from its start time to the next slot's start, slot 6 wraps into slot 1; a slot whose charge source is
// Grid is a charging slot; the export window is [now, now + duration + 5 minutes]; any minute of it inside a charging slot is a clash. A table or a duration that cannot be read
// is a hold (fail closed, as the firmware does). It only ever adds a reason; it never turns a start on.
import { SLOT_COUNT, readTouTable } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import { wallClock } from "../../../ecco-session-kit/src/time.ts";
import type { StatesLike } from "../../../ecco-session-kit/src/types.ts";
import { START_OFF } from "../copy.ts";

/** The minutes added after the export's end (the firmware's clock margin). */
export const CLOCK_MARGIN_MIN = 5;

export interface SlotCheck {
  /** null: no clash. A number from 1: the slot (the first clash found). */
  clash: number | null;
  /** True when the table, the clock or the duration could not be read. */
  unreadable: boolean;
}

/** The clash of an export of `durationMin` minutes starting now with the charging slots. `startMins`/`grid` are the six slots. */
export function slotClash(startMins: readonly number[], grid: readonly boolean[], nowMinuteOfDay: number, durationMin: number): number | null {
  const n = startMins.length;
  for (let k = 0; k <= durationMin + CLOCK_MARGIN_MIN; k += 1) {
    const t = (nowMinuteOfDay + k) % 1440;
    for (let i = 0; i < n; i += 1) {
      const s = startMins[i] as number;
      const e = startMins[(i + 1) % n] as number;
      let inSlot = false;
      if (e > s) inSlot = t >= s && t < e;
      else if (e < s) inSlot = t >= s || t < e;
      if (inSlot && grid[i] === true) return i + 1;
    }
  }
  return null;
}

export function checkSlots(states: StatesLike, device: string, nowMs: number, tz: string, durationMin: number | null): SlotCheck {
  const t = readTouTable(states, device);
  const w = wallClock(nowMs, tz);
  if (!t.table || t.table.length !== SLOT_COUNT || w === null || durationMin === null || !Number.isFinite(durationMin) || durationMin < 0) return { clash: null, unreadable: true };
  const starts = t.table.map((s) => s.startMin);
  const grid = t.table.map((s) => s.source === "Grid");
  return { clash: slotClash(starts, grid, w.h * 60 + w.mi, Math.round(durationMin)), unreadable: false };
}

/** The reason the Ready badge cannot be shown for a start now, or null. */
export function slotBlock(states: StatesLike, device: string | undefined, nowMs: number, tz: string | undefined, durationMin: number | null): string | null {
  if (!device || !tz) return null;
  const c = checkSlots(states, device, nowMs, tz, durationMin);
  if (c.unreadable) return START_OFF.slotsUnreadable;
  if (c.clash !== null) return START_OFF.slotClash;
  return null;
}
