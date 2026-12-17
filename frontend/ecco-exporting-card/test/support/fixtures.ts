// Fixtures of the Exporting card tests: the kit's Energy Actions blocks (placeholder slug only), the card's configuration and a states map that
// holds the plan reserve, the meter and the energy inputs. No real prefix, address or token.
import { CONFIG, DUMP, EXTRA, FP, GUARDED, NOW, fakeHost, idleStates, withStates } from "../../../ecco-session-kit/test/support/fixtures.ts";
import type { StatesLike } from "../../../ecco-session-kit/src/types.ts";
import type { Scheduler } from "../../../ecco-session-kit/src/confirm.ts";
import type { ExportingConfig } from "../../src/config.ts";
import { EFFECTIVE_RESERVE_ID, EXPORT_HOLD_ID } from "../../src/model/reserve.ts";

export { CONFIG, DUMP, EXTRA, FP, NOW, fakeHost, withStates };
export const GUARDED_ID = GUARDED;

export const TZ = "Europe/London";
export const GRID = "sensor.ecco_grid_power";
export const ONLINE = "binary_sensor.ecco_clock_dongle_telemetry_online";
export const CAPACITY = "input_number.ecco_battery_model_capacity";
export const ROUND_TRIP = "input_number.ecco_round_trip_efficiency";
export const RATE = "sensor.ecco_export_rate";
export const CONTROL = "sensor.ecco_export_control_state";
export const RECOVERY = "sensor.ecco_clock_dongle_dump_recovery_state";
export const LATCH = "binary_sensor.ecco_recovery_latch";

export const CFG: ExportingConfig = {
  type: "custom:ecco-exporting-card",
  surface: "flat",
  dump_to_grid: DUMP,
  free_power: FP,
  gentle: EXTRA.gentle,
  sources: {
    start_inhibit: EXTRA.start_inhibit,
    request_ack: EXTRA.request_ack,
    export_control_state: CONTROL,
    dump_recovery_state: RECOVERY,
    recovery_latch: LATCH,
    grid_power: GRID,
    telemetry_online: ONLINE,
    battery_capacity: CAPACITY,
    round_trip: ROUND_TRIP,
    export_rate: RATE,
  },
};

/** A calm Exporting card: the kit's idle pair, the plan reserve at 20 %, the meter exporting nothing, the energy inputs readable. */
export function states(extra: readonly [string, string, Record<string, unknown>?][] = []): StatesLike {
  return withStates(idleStates(), [
    [EFFECTIVE_RESERVE_ID, "20"],
    [EXPORT_HOLD_ID, "clear", { held_by: [] }],
    [GRID, "300"],
    [ONLINE, "on"],
    [CAPACITY, "30"],
    [ROUND_TRIP, "90"],
    [RATE, "15"],
    [CONTROL, "IDLE"],
    [RECOVERY, "NONE"],
    [LATCH, "off"],
    ...extra,
  ]);
}

export const noTimers: Scheduler = { now: () => 0, setTimeout: () => 0, clearTimeout: () => undefined };

/** The running session of the specification's example: 2.0 kW latched, stop 30 %, 25 minutes left, the meter at 1.9 kW export. */
export const RUNNING: [string, string, Record<string, unknown>?][] = [
  [DUMP.active, "on"],
  [DUMP.write_enable, "on"],
  [DUMP.status, "ACTIVE - VERIFIED OK; target 2000 W export - TRACKING - battery ceiling 3000 W; Stop SOC 30%"],
  [DUMP.ends_at, "2026-12-13 11:25:00"],
  [DUMP.active_export_power as string, "2000"],
  [DUMP.active_stop_soc as string, "30"],
  [GRID, "-1900"],
];

export const ds = DUMP.schedule!;
export { idleStates };
