// Fixtures of the Controls card tests. The plan helpers, the reserve states and the override records come from the Energy Actions card's own test
// support (read only: its fixtures are the proof that the entity ids are the packages'), and the card's configuration is the placeholder slug only.
import { MIN, NOW_MS, helperStates, running } from "../../../ecco-energy-actions-card/test/support/overrideFixtures.ts";
import { EFFECTIVE_ID, FIRST_RUN_ID, FLAG_ID, OWNER_ID, RESULT_ID, SCRIPT_ID, STATUS_ID, TEXT, reserveStates } from "../../../ecco-energy-actions-card/test/support/reserveFixtures.ts";
import type { StatesLike } from "../../../ecco-session-kit/src/types.ts";
import type { ControlsConfig } from "../../src/config.ts";

export { MIN, NOW_MS, running, TEXT, EFFECTIVE_ID, FIRST_RUN_ID, FLAG_ID, OWNER_ID, RESULT_ID, SCRIPT_ID, STATUS_ID };

export const TZ = "Europe/London";
export const START_SCRIPT = "script.ecco_plan_override_start";
export const CANCEL_SCRIPT = "script.ecco_plan_override_cancel";
export const LAST_RESULT = "input_text.ecco_plan_last_result";
export const HOLD = "sensor.ecco_plan_export_hold";
export const CONTRACT = "sensor.ecco_clock_dongle_ecco_r1_contract";
export const INHIBIT = "sensor.ecco_clock_dongle_ecco_start_inhibit";
export const SYNC = "sensor.ecco_start_inhibit_sync_state";
export const AGE = "sensor.ecco_start_inhibit_sync_age";

export const CFG: ControlsConfig = {
  type: "custom:ecco-controls-card",
  surface: "flat",
  plan: { reserve: OWNER_ID, battery_soc: "sensor.ecco_battery_soc" },
  sources: { start_inhibit: INHIBIT, r1_contract: CONTRACT },
};

type Put = [id: string, state: string, attrs?: Record<string, unknown>];

/** A calm house: your reserve 5 %, the plan uses 5 %, the inverter's floor matches, the helpers confirmed with the proposed limits, no override on,
 *  the firmware at the expected contract and in sync. */
export function calm(extra: readonly Put[] = []): StatesLike {
  const s = reserveStates({ status: "MATCH", floor: 5 }) as unknown as Record<string, { state: string; attributes?: Record<string, unknown> } | undefined>;
  helperStates(s as never);
  s[START_SCRIPT] = { state: "off" };
  s[CANCEL_SCRIPT] = { state: "off" };
  s[HOLD] = { state: "clear", attributes: { held_by: [] } };
  s[LAST_RESULT] = { state: "" };
  s["sensor.ecco_battery_soc"] = { state: "52" };
  s[CONTRACT] = { state: "ecco-r1/1.0" };
  s[INHIBIT] = { state: "NONE" };
  s[SYNC] = { state: "IN_SYNC" };
  s[AGE] = { state: "30" };
  for (const [id, state, attrs] of extra) s[id] = attrs ? { state, attributes: attrs } : { state };
  return s as StatesLike;
}

/** A recording host over a mutable states map and clock. */
export function fakeHost(states: StatesLike, nowMs: number = NOW_MS, timeZone: string | undefined = TZ) {
  const calls: { domain: string; service: string; data: Record<string, unknown> }[] = [];
  const host = {
    state: { states, nowMs, redraws: 0 },
    calls,
    states: () => host.state.states,
    call: (domain: string, service: string, data: Record<string, unknown>) => void calls.push({ domain, service, data }),
    now: () => host.state.nowMs,
    requestUpdate: () => void (host.state.redraws += 1),
    timeZone: () => timeZone,
  };
  return host;
}

export function withStates(base: StatesLike, extra: readonly Put[]): StatesLike {
  const s: StatesLike = { ...base };
  for (const [id, state, attrs] of extra) s[id] = attrs ? { state, attributes: attrs } : { state };
  return s;
}
