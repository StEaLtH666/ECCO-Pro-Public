// The Start-button statement, chosen by DATA (UI_SPEC 5.1.6, data map B07 and F-1). The retired paragraph about the dongle's own Start button (COPY_AUDIT
// section 3) is not here: under the R1 firmware the dongle refuses an unsafe start itself, and an override is pushed to it as a restrictive start inhibit. What the card may say depends on what it can SEE, and it fails to the older, more cautious statement:
//
//   the dongle reports the expected contract version, the sync reads IN_SYNC, the dongle's own list names this override, and the last push is recent
//       -> "The dongle also refuses a start while this is on."
//   the sync is pending or unreadable, the dongle's list does not show it, or the last push is old
//       -> "The dongle has not confirmed this yet; ECCO's own starts are held back."
//   the contract version is missing, unreadable or not the expected one
//       -> "ECCO's own starts are held back. Until the R1 firmware is running, this does not stop a press of the dongle's own Start button."
//   the override records cannot be read
//       -> "Overrides cannot be read, so ECCO will not start a charge or an export."
import { readNumber, readText, readTokens } from "../../../ecco-design/src/read.ts";
import type { States } from "../../../ecco-design/src/types.ts";
import type { OverrideKind } from "../../../ecco-plan-core/src/overrides.ts";
import { DEFAULT_SYNC_AGE, DEFAULT_SYNC_STATE } from "../config.ts";
import type { ControlsConfig } from "../config.ts";
import { START_SENTENCE } from "../copy.ts";

/** The contract the firmware states ("ecco-r1/1.0"): the same rule as the readiness package (major 1, minor 0 or more). */
export function r1Ok(value: string | null | undefined): boolean {
  if (typeof value !== "string") return false;
  const m = /^ecco-r1\/(\d+)\.(\d+)$/.exec(value.trim());
  return m !== null && Number(m[1]) === 1 && Number(m[2]) >= 0;
}

/** The push runs at every change and every 5 minutes: three missed pushes is "the age is growing". */
export const SYNC_AGE_MAX_S = 900;

/** The firmware's own word for each override in its start inhibit list. */
export const KIND_TOKEN: Readonly<Record<OverrideKind, string>> = Object.freeze({
  hold_battery: "HOLD_BATTERY",
  skip_tonight: "SKIP_TONIGHT",
  prepare_power_cut: "PREPARE_POWER_CUT",
});

export interface StartFacts {
  contract: string | null;
  /** IN_SYNC, PENDING, DONGLE_EXTRA, RECORD_UNREADABLE, DONGLE_UNREADABLE; null when it cannot be read. */
  syncState: string | null;
  syncAgeS: number | null;
  /** The dongle's own list: undefined when the sensor is not configured, null when it cannot be read. */
  dongleTokens: string[] | null | undefined;
}

export function readStartFacts(states: States, cfg: ControlsConfig): StartFacts {
  const s = cfg.sources ?? {};
  return {
    contract: s.r1_contract ? readText(states, s.r1_contract) : null,
    syncState: readText(states, s.start_inhibit_sync_state ?? DEFAULT_SYNC_STATE),
    syncAgeS: readNumber(states, s.start_inhibit_sync_age ?? DEFAULT_SYNC_AGE),
    dongleTokens: s.start_inhibit ? readTokens(states, s.start_inhibit) : undefined,
  };
}

/**
 * The sentence under one override. `running` is whether this override is on now. An idle override states what it WOULD do once the firmware is
 * the expected one; a running one states only what the data confirms.
 */
export function startSentence(kind: OverrideKind, running: boolean, f: StartFacts): string {
  if (!r1Ok(f.contract)) return START_SENTENCE.oldFirmware;
  if (!running) return START_SENTENCE.dongleRefuses;
  const listed = Array.isArray(f.dongleTokens) && f.dongleTokens.map((t) => t.toUpperCase()).includes(KIND_TOKEN[kind]);
  const fresh = f.syncAgeS !== null && f.syncAgeS >= 0 && f.syncAgeS <= SYNC_AGE_MAX_S;
  return f.syncState === "IN_SYNC" && listed && fresh ? START_SENTENCE.dongleRefuses : START_SENTENCE.notConfirmed;
}
