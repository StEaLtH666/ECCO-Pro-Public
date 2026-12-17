// Optimistic staged numbers (the legacy card's `_pendingPower`, `_pendingDuration`, `_pendingDump*` and the reconcile in its willUpdate).
//
// A slider that was released shows the value the owner chose at once, before Home Assistant has echoed it back. The pending value is
// DROPPED the moment the entity reports the same number (so a later external change shows again), exactly as the legacy card does.
// One addition: a pending value that the entity never echoes (the call failed) is dropped after `ttlMs`, so the card never keeps showing a
// number the system does not hold. The caller passes the clock; nothing here reads one.
import { toNumber } from "../../ecco-energy-actions-card/src/utils/format.ts";

/** The keys the master cards use: the manual staging values and the scheduled ones, kept apart as in the legacy card. */
export type StagedKey = "power" | "duration" | "stop_soc" | "schedule_power" | "schedule_duration" | "schedule_stop_soc";

/** How long an unechoed value is kept (the write did not arrive). */
export const STAGED_TTL_MS = 15_000;

interface Pending {
  value: number;
  atMs: number;
}

export class StagedValues {
  readonly ttlMs: number;
  private readonly map = new Map<StagedKey, Pending>();

  constructor(ttlMs: number = STAGED_TTL_MS) {
    this.ttlMs = ttlMs;
  }

  /** A slider is being dragged or was released: show this value now. */
  set(key: StagedKey, value: number, nowMs: number): void {
    if (typeof value === "number" && Number.isFinite(value)) this.map.set(key, { value, atMs: nowMs });
  }

  /** The pending value, or undefined (none, or expired). */
  get(key: StagedKey, nowMs: number): number | undefined {
    const p = this.map.get(key);
    if (p === undefined) return undefined;
    if (nowMs - p.atMs > this.ttlMs) {
      this.map.delete(key);
      return undefined;
    }
    return p.value;
  }

  /** What to show: the pending value if there is one, else what the entity reports (null when unreadable: never 0). */
  value(key: StagedKey, entityValue: number | null, nowMs: number): number | null {
    const p = this.get(key, nowMs);
    return p !== undefined ? p : entityValue;
  }

  /** The legacy rule: drop the pending value once the entity reports exactly that number. Returns true when it was dropped. */
  reconcile(key: StagedKey, entityState: string | undefined | null, nowMs: number): boolean {
    const p = this.get(key, nowMs);
    if (p !== undefined && toNumber(entityState) === p) {
      this.map.delete(key);
      return true;
    }
    return false;
  }

  /** Reconcile many at once: `states` maps each key to the raw state text of its entity. */
  reconcileAll(states: Partial<Record<StagedKey, string | undefined | null>>, nowMs: number): void {
    for (const key of Object.keys(states) as StagedKey[]) this.reconcile(key, states[key], nowMs);
  }

  get size(): number {
    return this.map.size;
  }

  clear(): void {
    this.map.clear();
  }
}

/** `stagedValues()`: the optimistic numbers of one card. */
export function stagedValues(ttlMs: number = STAGED_TTL_MS): StagedValues {
  return new StagedValues(ttlMs);
}
