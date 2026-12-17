// One fixture per hero state, for the render and lint tests (the ladder test builds its own, row by row).
import type { HeroState } from "../../src/model/gentleHero.ts";
import { IDS, autoInputs, base, charging, patch } from "./fixtures.ts";
import type { States } from "./fixtures.ts";

export const STATE_FIXTURES: ReadonlyArray<readonly [HeroState, () => States]> = [
  ["planned", () => base()],
  ["planned_not_ready", () => patch(base(), { [IDS.readiness]: "NOT_READY", [IDS.readiness_blockers]: "PROFILE_NOT_VALID,SUPERVISION_UNSTABLE,NO_HEADROOM" })],
  ["charging", () => charging()],
  ["charging_no_charge", () => patch(charging(), { [IDS.battery_power]: "-50" })],
  ["reduced", () => patch(charging(), { [IDS.stop_state]: "SUSPENDED", [IDS.commanded_current]: "40" })],
  ["held", () => patch(charging(), { [IDS.lease_holding]: "on" })],
  ["ending", () => patch(charging(), { [IDS.lease_status]: "RESTORING" })],
  ["stopping", () => patch(base(), { [IDS.f4_state]: "PENDING" })],
  ["target_reached", () => patch(base(), { [IDS.auto_inputs]: autoInputs({ done: 1, soc: 80.2, whneed: 0 }) })],
  ["window_over", () => patch(base(), { [IDS.auto_inputs]: autoInputs({ over: 1 }), [IDS.battery_soc]: "64.2" })],
  ["skipped", () => patch(base(), { [IDS.start_inhibit]: "SKIP_TONIGHT" })],
  ["held_off", () => patch(base(), { [IDS.start_inhibit]: "HOLD_BATTERY" })],
  ["stopped", () => patch(base(), { [IDS.latch]: "on", [IDS.recovery_banner]: "Recovery open: the Gentle restore did not finish.", [IDS.last_reason]: "R_START_RECOVERY_REQUIRED: x" })],
  ["fault", () => patch(base(), { [IDS.f4_state]: "UNCONFIRMED" })],
  ["off", () => patch(base(), { [IDS.automation_enabled]: "off" })],
  ["no_plan", () => patch(base(), { [IDS.target_effective]: "0", [IDS.target_configured]: "0" })],
  ["unknown", () => patch(base(), { [IDS.lease_active]: "unavailable" })],
  ["needs_look", () => patch(base(), { [IDS.alert_active]: "on" })],
];
