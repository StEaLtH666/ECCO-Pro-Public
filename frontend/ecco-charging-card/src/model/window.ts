// Tonight's charging window (data map A10, figure B04, findings F-4). Pure.
//
// Where it comes from, in order:
//   1. sensor.ecco_gentle_window_start / _end (ISO with offset): the Grid slot that contains now, or starts within 12 hours. They are
//      UNAVAILABLE for about 7 hours every day (a 00:30 to 05:30 window: from 05:30 to 12:30), so the card must not need them (F-4);
//   2. the six inverter slots (read as the TOU settings card reads them): slot n runs from its start to the start of slot n+1, slot 6 wraps
//      into slot 1; a Grid slot is a charging window with its own target. The next window that has not ended is tonight's;
//   3. the manual pair (auto_inputs says src = manual): only a finish time is known, no start;
//   4. nothing: "No charging window is set".
// The six slots are shown only when ALL six read and form a valid six-slot day (the reader's own rule); a partial table is never drawn.
import type { AutoInputs } from "./autoInputs.ts";
import type { GentleInputs } from "./inputs.ts";
import { COPY } from "../copy.ts";
import { minuteOfDay, wallMinuteOnDay } from "./time.ts";

/** 5 h 38 min: a plan can be sent only when the window end is closer than this (the package's WINDOW_TOO_FAR). */
export const PLAN_SEND_HORIZON_MS = 20_280_000;

export type WindowPhase = "ahead" | "open";

export interface WindowInfo {
  known: boolean;
  source: "sensors" | "table" | "manual" | "none";
  startMs: number | null;
  endMs: number | null;
  phase: WindowPhase | null;
  /** When the window opens, or when the plan can first be sent if that is later (a long window). */
  opensMs: number | null;
  /** The target of the Grid slot the window comes from (table source only). */
  tableTargetPct: number | null;
  /** How many Grid slots the table has. More than one: the next window that has not ended is shown. */
  gridSlotCount: number;
  /** UI5: which inverter slot (1 to 6) the window is, when the six slots can be read and one starts where the window starts; else null. */
  slotNo: number | null;
  /** Why there is no window ("" when there is one). Plain words, no technical terms. */
  reason: string;
}

const NONE = (reason: string, gridSlotCount = 0): WindowInfo => ({
  known: false, source: "none", startMs: null, endMs: null, phase: null, opensMs: null, tableTargetPct: null, gridSlotCount, slotNo: null, reason,
});

const phaseOf = (start: number, end: number, now: number): WindowPhase | null => (now >= end ? null : now >= start ? "open" : "ahead");

const opens = (start: number, end: number): number => Math.max(start, end - PLAN_SEND_HORIZON_MS);

/** The inverter slot (1 to 6) that is a Grid slot starting at the wall-clock minute of `startMs`, or null (no table, or none starts there). */
function slotStartingAt(table: GentleInputs["tou"]["table"], startMs: number, tz: string): number | null {
  if (!table) return null;
  const minute = minuteOfDay(startMs, tz);
  const i = table.findIndex((x) => x.source === "Grid" && x.startMin === minute);
  return i < 0 ? null : i + 1;
}

export function readWindow(inp: GentleInputs, ai: AutoInputs): WindowInfo {
  const now = inp.nowMs;
  const tz = inp.tz;
  // 1. the window sensors
  const s = inp.windowStartMs;
  const e = inp.windowEndMs;
  if (s !== null && e !== null && e > s) {
    const ph = phaseOf(s, e, now);
    if (ph !== null) return { known: true, source: "sensors", startMs: s, endMs: e, phase: ph, opensMs: opens(s, e), tableTargetPct: null, gridSlotCount: 0, slotNo: slotStartingAt(inp.tou.table, s, tz), reason: "" };
  }
  // 2. the six inverter slots
  const table = inp.tou.table;
  let tableReason = "";
  let gridCount = 0;
  if (table) {
    let best: { start: number; end: number; target: number; slot: number } | null = null;
    for (let i = 0; i < table.length; i += 1) {
      const a = table[i];
      const b = table[(i + 1) % table.length];
      if (!a || !b || a.source !== "Grid" || a.startMin === b.startMin) continue;
      gridCount += 1;
      const length = (((b.startMin - a.startMin) % 1440) + 1440) % 1440 || 1440;
      for (const day of [-1, 0, 1]) {
        const start = wallMinuteOnDay(now, a.startMin, day, tz);
        const end = wallMinuteOnDay(now, a.startMin + length, day, tz);
        if (end > now && (best === null || start < best.start)) best = { start, end, target: a.targetSoc, slot: i + 1 };
      }
    }
    if (best) {
      const ph = phaseOf(best.start, best.end, now);
      if (ph !== null) return { known: true, source: "table", startMs: best.start, endMs: best.end, phase: ph, opensMs: opens(best.start, best.end), tableTargetPct: best.target, gridSlotCount: gridCount, slotNo: best.slot, reason: "" };
    }
    tableReason = COPY.window.none;
  } else {
    tableReason = COPY.window.slotsUnreadable;
  }
  // 3. the manual pair: a finish time and no start
  if (ai.ok && ai.src === "manual") {
    return { known: true, source: "manual", startMs: null, endMs: ai.endS * 1000, phase: "open", opensMs: null, tableTargetPct: null, gridSlotCount: gridCount, slotNo: null, reason: "" };
  }
  return NONE(tableReason, gridCount);
}
