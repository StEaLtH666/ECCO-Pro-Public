// Perf resolution (UI_SPEC 2.5). `auto` resolves to `low` when prefers-reduced-transparency matches, the device reports 2 GB of
// memory or less, it has 4 cores or fewer, or the first two frames after load each take longer than 50 ms. Once low, the session
// stays low. Low means: docks, pins, chips and the strip glass lose backdrop-filter and use the opaque dock colour; the 46 px blur
// layer is replaced by a pre-blurred 200 px copy of the plate; packets stop and become static dashes; breathing borders stop.
// Nothing safety-relevant changes.

import type { PerfSetting } from "../config.ts";

export type PerfLevel = "low" | "full";

export interface PerfSignals {
  reducedTransparency: boolean;
  /** navigator.deviceMemory in GB (undefined where the browser does not report it). */
  deviceMemory?: number;
  hardwareConcurrency?: number;
  /** Intervals between the first frames after load, ms (at least two once measured). */
  frameMs?: number[];
}

export const SLOW_FRAME_MS = 50;

export function framesAreSlow(frameMs: number[] | undefined): boolean {
  return !!frameMs && frameMs.length >= 2 && frameMs[0]! > SLOW_FRAME_MS && frameMs[1]! > SLOW_FRAME_MS;
}

/** Why `auto` chose low, or null when it did not. */
export function lowReason(sig: PerfSignals): string | null {
  if (sig.reducedTransparency) return "prefers-reduced-transparency";
  if (sig.deviceMemory !== undefined && sig.deviceMemory <= 2) return "device memory 2 GB or less";
  if (sig.hardwareConcurrency !== undefined && sig.hardwareConcurrency <= 4) return "4 cores or fewer";
  if (framesAreSlow(sig.frameMs)) return "slow first frames";
  return null;
}

export function resolvePerf(setting: PerfSetting, sig: PerfSignals, wasLow: boolean): PerfLevel {
  if (setting === "low") return "low";
  if (setting === "full") return "full";
  if (wasLow) return "low";
  return lowReason(sig) === null ? "full" : "low";
}
