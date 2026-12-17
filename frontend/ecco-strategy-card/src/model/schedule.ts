// What ECCO has actually been told to do (pure). Four sources, each read strictly; an unreadable source is "unreadable" with a reason,
// never "nothing" (UI_SPEC 3.6.2: "Nothing planned" only when every source is readable):
//   * the six inverter time slots (readTouTable of the Energy Actions plan adapter): the Grid slot is the cheap-rate charging window
//     that repeats every night. The window SENSORS are unavailable about 7 hours a day (data map F-4), so the six slots are the source;
//   * an armed Free Power schedule and an armed Dump to Grid schedule (the owner's helpers);
//   * the owner's overrides (Hold battery, Skip tonight, Prepare for power cut), through readOverrideHelpers of the plan helpers
//     (both of the backend's expiry records, the later valid one wins);
//   * the three "running" flags of Gentle, Free Power and Dump to Grid.
import { readTouTable } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import { readOverrideHelpers } from "../../../ecco-energy-actions-card/src/plan/helpers.ts";
import { span } from "../../../ecco-plan-core/src/time.ts";
import { readNumber, readOn, readText } from "../../../ecco-design/src/read.ts";
import type { States } from "../../../ecco-design/src/types.ts";
import { DAY_MIN, absMinute, localStamp, parseLocalStamp } from "./time.ts";

// ---- the cheap-rate window from the six slots -------------------------------------------------------------------------------------

export interface GridWindow {
  /** Minute of the day the window opens. */
  startMin: number;
  lengthMin: number;
  /** Minute of the day the window closes (0 to 1439; a window that fills the day closes where it opens). */
  endMin: number;
  /** The slots' own target level when every slot of the window states the same one, else null. */
  targetPct: number | null;
  /** True when every one of the six slots charges from the grid. */
  whole: boolean;
}

export type WindowsRead = { readable: true; windows: GridWindow[] } | { readable: false; reason: string };

/** The cheap-rate (Grid) windows of the six-slot table. A table that cannot be read in full is unreadable, never "no window". */
export function readWindows(states: States, prefix: string | null): WindowsRead {
  if (!prefix) return { readable: false, reason: "The inverter's time slots are not set up on this dashboard." };
  const { table, reason } = readTouTable(states, prefix);
  if (!table) return { readable: false, reason: reason ?? "The inverter's time slots cannot be read." };
  const n = table.length;
  const grid = table.map((s) => s.source === "Grid");
  if (grid.every(Boolean)) {
    const targets = new Set(table.map((s) => s.targetSoc));
    const start = (table[0] as { startMin: number }).startMin;
    return { readable: true, windows: [{ startMin: start, lengthMin: DAY_MIN, endMin: start, targetPct: targets.size === 1 ? (table[0] as { targetSoc: number }).targetSoc : null, whole: true }] };
  }
  const windows: GridWindow[] = [];
  for (let i = 0; i < n; i += 1) {
    if (!grid[i] || grid[(i + n - 1) % n]) continue;
    let len = 0;
    let j = i;
    const targets = new Set<number>();
    while (grid[j % n]) {
      const a = (table[j % n] as { startMin: number }).startMin;
      const b = (table[(j + 1) % n] as { startMin: number }).startMin;
      len += span(a, b) || DAY_MIN;
      targets.add((table[j % n] as { targetSoc: number }).targetSoc);
      j += 1;
    }
    const start = (table[i] as { startMin: number }).startMin;
    windows.push({ startMin: start, lengthMin: len, endMin: (start + len) % DAY_MIN, targetPct: targets.size === 1 ? [...targets][0] ?? null : null, whole: false });
  }
  return { readable: true, windows };
}

// ---- armed schedules -----------------------------------------------------------------------------------------------------------------

export interface ArmedEvent {
  kind: "free_power" | "dump";
  dayKey: string;
  startMinute: number;
  startAbs: number;
  lengthMin: number;
  powerW: number | null;
  /** Dump to Grid only: the stop level, percent. */
  stopPct: number | null;
}
export type ScheduleRead = { readable: true; event: ArmedEvent | null } | { readable: false; reason: string };

export interface ScheduleIds {
  armed?: string;
  start?: string;
  duration?: string;
  power?: string;
  stop?: string;
}

/**
 * One armed schedule. Not armed (the helper reads "off") is "nothing armed"; armed with a start or length that cannot be read is
 * unreadable, never nothing. An unreadable armed flag is unreadable.
 */
export function readSchedule(states: States, kind: ArmedEvent["kind"], ids: ScheduleIds): ScheduleRead {
  if (!ids.armed || !ids.start || !ids.duration) return { readable: false, reason: "The schedule is not set up on this dashboard." };
  const armed = readOn(states, ids.armed);
  if (armed === null) return { readable: false, reason: "Whether a schedule is armed cannot be read." };
  if (!armed) return { readable: true, event: null };
  const when = parseLocalStamp(readText(states, ids.start));
  const dur = readNumber(states, ids.duration);
  if (when === null || dur === null || !(dur > 0) || dur > 24 * 60) return { readable: false, reason: "A schedule is armed, but its start or length cannot be read." };
  const startAbs = absMinute(when.key, when.minute);
  if (startAbs === null) return { readable: false, reason: "A schedule is armed, but its start cannot be read." };
  const power = ids.power ? readNumber(states, ids.power) : null;
  const stop = kind === "dump" && ids.stop ? readNumber(states, ids.stop) : null;
  return {
    readable: true,
    event: {
      kind,
      dayKey: when.key,
      startMinute: when.minute,
      startAbs,
      lengthMin: Math.round(dur),
      powerW: power !== null && power >= 0 ? power : null,
      stopPct: stop !== null && stop >= 0 && stop <= 100 ? stop : null,
    },
  };
}

// ---- the owner's overrides ---------------------------------------------------------------------------------------------------------

export interface OverrideRow {
  kind: "hold_battery" | "skip_tonight" | "prepare_power_cut";
  label: string;
  dayKey: string;
  minute: number;
  expiresAbs: number;
  remainingMin: number;
}
export interface OverridesRead {
  readable: boolean;
  rows: OverrideRow[];
  /** A record cannot be read or is not trusted, so the list may be missing an override that Home Assistant still holds. */
  incomplete: boolean;
}

/** The overrides that are running now. When none of the plan helpers exists the card cannot tell, so the read is "not readable". */
export function readOverrides(states: States, nowMs: number, tz: string): OverridesRead {
  const snap = readOverrideHelpers(states, Math.floor(nowMs / 60000), null);
  if (snap === null) return { readable: false, rows: [], incomplete: false };
  const rows: OverrideRow[] = snap.active.map((r) => {
    const exp = localStamp(r.override.expiresAtMin * 60000, tz);
    return {
      kind: r.override.kind,
      label: r.label,
      dayKey: exp.key,
      minute: exp.minute,
      expiresAbs: (absMinute(exp.key, exp.minute) as number),
      remainingMin: r.remainingMin,
    };
  });
  return { readable: true, rows, incomplete: snap.held.length > 0 || snap.problems.length > 0 };
}

// ---- what is running now ---------------------------------------------------------------------------------------------------------

export type SessionKind = "gentle" | "free_power" | "dump";
export interface RunningRead {
  /** The sessions whose flag reads on. */
  on: SessionKind[];
  /** The configured flags that could not be read: "nothing is running" cannot be said while this is not empty. */
  unreadable: SessionKind[];
  /** True when none of the three flags is configured. */
  notSetUp: boolean;
}

export function readRunning(states: States, ids: { gentle?: string; free_power?: string; dump?: string }): RunningRead {
  const on: SessionKind[] = [];
  const unreadable: SessionKind[] = [];
  let configured = 0;
  for (const [k, id] of [["gentle", ids.gentle], ["free_power", ids.free_power], ["dump", ids.dump]] as const) {
    if (!id) continue;
    configured += 1;
    const v = readOn(states, id);
    if (v === true) on.push(k);
    else if (v === null) unreadable.push(k);
  }
  return { on, unreadable, notSetUp: configured === 0 };
}
