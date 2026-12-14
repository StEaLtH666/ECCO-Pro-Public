// The live figures behind the pins and the routes: reads the configured `nodes` through the Energy Actions plan adapter's strict
// readers (a plain decimal only; unknown, unavailable, blank or missing is null, never 0), applies the house sign conventions and
// classifies the grid. Pure: states in, readings out.

import { stateNumber, stateText, type StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import { batteryState, type BatteryState } from "../../../ecco-flow-3d-card/src/core/power.ts";
import type { NodesConfig } from "../config.ts";

/** House convention: battery power positive = discharging; grid power positive = importing (the CT meter). */
export interface NodeReadings {
  solarW: number | null;
  houseW: number | null;
  batteryW: number | null;
  socPct: number | null;
  gridW: number | null;
  /** The grid-connected flag: true = mains present, false = outage, null = cannot be read. */
  gridConnected: boolean | null;
  forecastTodayKwh: number | null;
  forecastTomorrowKwh: number | null;
}

export const GRID_FLAT_W = 40;

export function readNodes(states: StatesLike, n: NodesConfig): NodeReadings {
  const w = (id: string | undefined): number | null => stateNumber(states, id);
  const solar = w(n.solar);
  const house = w(n.house);
  const soc = w(n.battery_soc);
  const conn = stateText(states, n.grid_outage);
  return {
    solarW: solar === null ? null : Math.max(0, solar),
    houseW: house === null ? null : Math.max(0, house),
    batteryW: w(n.battery_power),
    socPct: soc === null || soc < 0 || soc > 100 ? null : soc,
    gridW: w(n.grid_power),
    gridConnected: conn === "on" ? true : conn === "off" ? false : null,
    forecastTodayKwh: w(n.solar_forecast_today),
    forecastTomorrowKwh: w(n.solar_forecast_tomorrow),
  };
}

export type GridClass = "outage" | "unknown" | "importing" | "exporting" | "flat";

/**
 * The grid word, ported from the legacy Grid Status card: an explicit OFF on the grid-connected flag is an outage; otherwise
 * +-40 W around zero is "no flow", above is importing and below is exporting. DELIBERATE DIFFERENCE: the legacy card shows GRID
 * OUTAGE for any state that is not ON, including unavailable. Here an unreadable flag is "cannot check", never an outage claim
 * and never "grid fine" (UI_SPEC 5.4: a condition that cannot be checked is "Cannot check this right now"); with no readable
 * power either, the pin says "Grid power unknown" in a warning tone.
 */
export function classifyGrid(r: Pick<NodeReadings, "gridW" | "gridConnected">): GridClass {
  if (r.gridConnected === false) return "outage";
  if (r.gridW === null) return "unknown";
  if (Math.abs(r.gridW) <= GRID_FLAT_W) return "flat";
  return r.gridW > 0 ? "importing" : "exporting";
}

export function classifyBattery(r: Pick<NodeReadings, "batteryW">): BatteryState {
  return batteryState(r.batteryW);
}

/** What is running now, read from the strip entities (flags that unreadable-mean-not-running here; the strip itself is stricter). */
export interface Activity {
  gentle: boolean;
  free: boolean;
  dump: boolean;
}

export function readActivity(states: StatesLike, strip: Record<string, string> | null): Activity {
  const on = (key: string): boolean => !!strip && stateText(states, strip[key]) === "on";
  return { gentle: on("gentle_active"), free: on("free_power_active"), dump: on("dump_active") };
}
