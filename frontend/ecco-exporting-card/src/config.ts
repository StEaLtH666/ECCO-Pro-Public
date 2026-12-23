// Configuration of the ECCO Exporting card (UI_SPEC 3.4.1). The entity blocks are the Energy Actions card's own (`dump_to_grid:` with its
// `schedule:` and `guarded_start:`, and the optional `free_power:` block that only feeds the interlock), so the dashboard generator emits them
// once. No entity id is hard-coded in a component: the two ids of the plan backend that the legacy card also names (the effective reserve and
// the export hold) come from that card's own constants, and everything else below is configuration.
import type { DumpToGridEntities, FreePowerEntities, GateIds } from "../../ecco-session-kit/src/types.ts";

export const CARD_TYPE = "ecco-exporting-card";
export type SurfaceName = "flat" | "dock" | "scene";

/** Optional entities the card reads beyond the Energy Actions blocks. Each is optional; an absent one is simply not evaluated. */
export interface ExportingSources {
  /** sensor: the dongle's own list of the inhibits that make a start refuse (names the held reason before a start is tried). */
  start_inhibit?: string;
  /** sensor: the dongle's acknowledgement line of the last request (the refusal after a Start). */
  request_ack?: string;
  /** sensor: the export read model (IDLE, PLANNED, ARMED, RUNNING, ENDING, FAULT, UNKNOWN): only opens the card by the shared attention rule. */
  export_control_state?: string;
  /** sensor: the Dump to Grid recovery state (NONE or ACCEPTED...): opens the card while a recovery is not settled. */
  dump_recovery_state?: string;
  /** binary_sensor: the recovery latch (read by the shared attention rule: unreadable counts as stopped). */
  recovery_latch?: string;
  /** sensor: the grid power in watts, positive import (the CT meter): the actual export is max(0, -grid). */
  grid_power?: string;
  /** binary_sensor: the telemetry is fresh. A configured one that is not on blanks the actual export. */
  telemetry_online?: string;
  /** input_number: the battery capacity in kWh (for the energy to the stop level). */
  battery_capacity?: string;
  /** input_number: the round trip efficiency in percent (the one-way share is its square root). */
  round_trip?: string;
  /** sensor: the export rate in p/kWh (for what the export is worth). */
  export_rate?: string;
  /** binary_sensor: the inverter configuration readback is arriving (UI5 start conditions: must read on, or the Ready badge is not shown). */
  configuration_online?: string;
  /** binary_sensor: the clock is trusted for timed sessions (must read on). */
  time_trusted?: string;
  /** binary_sensor: a clock correction is running (must read off). */
  rtc_correction?: string;
  /** binary_sensor: a manual inverter write is in progress (must read off). */
  manual_write?: string;
  /** binary_sensor: the Home Assistant export start gate, when that package is installed (must read on; its blocked_by list says why not). */
  start_gate?: string;
  /**
   * The export limits (session cards lane): the four existing sensors of `ecco_dump_limits.yaml` and `ecco_schedule_gate.yaml` (see `LIMIT_SOURCE_IDS` in model/limits.ts for their names).
   * Each is optional and a source that is not given is not judged, so an old configuration reads exactly as before; a source that IS given and cannot be read, is not set, or says the
   * limits are not in order keeps the Ready badge, Start and Arm schedule off. The card only shows and checks: the dongle and the Home Assistant schedule gate stay the real limits.
   */
  /** sensor: the dongle's limits state (VALID, NOT CONFIGURED, INVALID ...); its attributes carry the permitted export and the power ceiling. */
  limits_state?: string;
  /** sensor: the ceiling against the owner's proven level; its attributes carry the proven level. */
  ceiling_assessment?: string;
  /** sensor: the most a scheduled export may ask for, in watts (the card applies it to Start now as well: the export power cap). */
  schedule_power_cap?: string;
  /** sensor: what the Home Assistant schedule gate would say about an armed Dump schedule (CLEAR or the first blocking reason). */
  schedule_gate?: string;
}

export interface ExportingConfig {
  type: string;
  title?: string;
  /** flat (default, own surface), dock (heavy glass, hosted by the scene shell) or scene. */
  surface?: SurfaceName;
  theme?: "auto" | "light" | "dark";
  perf?: "auto" | "low" | "full";
  motion?: "auto" | "off";
  wall?: boolean | "auto";
  /** auto (default): opens by itself when something is armed, scheduled, running, held or failed. true or false pins it. */
  open?: "auto" | boolean;
  /** HA7: on a phone (the card's own width under 600 px) the export controls fold behind one heading while nothing is happening. Off by default: an existing dashboard is drawn as before. */
  phone_fold?: boolean;
  /** UI5: the dongle's device name (the same slug as the Charging card's `device`). With it the card reads the six inverter slots and says "Not ready" for an export that would run into a charging slot. Optional. */
  device?: string;
  dump_to_grid: DumpToGridEntities;
  /** Only for the interlock: Free Power's own state. */
  free_power?: FreePowerEntities;
  /** The three Gentle flags: Gentle holding the inverter holds Dump to Grid too. */
  gentle?: { active?: string; snapshot_valid?: string; operation_in_progress?: string };
  sources?: ExportingSources;
}

const REQUIRED: (keyof DumpToGridEntities)[] = [
  "active", "operation_in_progress", "snapshot_valid", "status", "ends_at", "battery_soc", "write_enable", "export_power", "stop_soc", "duration", "start", "end_restore",
];

const isId = (v: unknown): v is string => typeof v === "string" && /^[a-z_]+\.[a-z0-9_]+$/.test(v);

/** Validate a raw configuration; throws a plain Error naming the first problem (Home Assistant shows it in the card picker). */
export function normaliseConfig(raw: unknown): ExportingConfig {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) throw new Error(`${CARD_TYPE}: invalid configuration`);
  const c = raw as Record<string, unknown>;
  const dump = c["dump_to_grid"];
  if (typeof dump !== "object" || dump === null || Array.isArray(dump)) throw new Error(`${CARD_TYPE}: \`dump_to_grid:\` entity mapping is required`);
  const d = dump as Record<string, unknown>;
  for (const k of REQUIRED) if (!isId(d[k])) throw new Error(`${CARD_TYPE}: dump_to_grid.${String(k)} must be an entity id`);
  if (d["guarded_start"] !== undefined && d["guarded_start"] !== "" && !(typeof d["guarded_start"] === "string" && /^script\.[a-z0-9_]+$/.test(d["guarded_start"]))) throw new Error(`${CARD_TYPE}: dump_to_grid.guarded_start must be a script id`);
  const sources = c["sources"];
  if (sources !== undefined && (typeof sources !== "object" || sources === null || Array.isArray(sources))) throw new Error(`${CARD_TYPE}: sources must be a mapping`);
  for (const [k, v] of Object.entries((sources ?? {}) as Record<string, unknown>)) if (v !== undefined && !isId(v)) throw new Error(`${CARD_TYPE}: sources.${k} must be an entity id`);
  const surface = c["surface"];
  if (surface !== undefined && surface !== "flat" && surface !== "dock" && surface !== "scene") throw new Error(`${CARD_TYPE}: surface must be flat, dock or scene`);
  const open = c["open"];
  if (open !== undefined && open !== "auto" && typeof open !== "boolean") throw new Error(`${CARD_TYPE}: open must be auto, true or false`);
  const phoneFold = c["phone_fold"];
  if (phoneFold !== undefined && typeof phoneFold !== "boolean") throw new Error(`${CARD_TYPE}: phone_fold must be true or false`);
  const device = c["device"];
  if (device !== undefined && !(typeof device === "string" && /^[a-z][a-z0-9_]*$/.test(device))) throw new Error(`${CARD_TYPE}: device must be lower case words joined by underscores`);
  return { ...(c as object), type: String(c["type"] ?? `custom:${CARD_TYPE}`) } as ExportingConfig;
}

/** The start-condition ids the session kit reads (UI5): the optional sources of this card, under the kit's names. */
export function gateIdsOf(cfg: ExportingConfig): GateIds {
  const s = cfg.sources ?? {};
  return {
    ...(s.telemetry_online ? { telemetry_online: s.telemetry_online } : {}),
    ...(s.configuration_online ? { configuration_online: s.configuration_online } : {}),
    ...(s.time_trusted ? { time_trusted: s.time_trusted } : {}),
    ...(s.rtc_correction ? { rtc_correction: s.rtc_correction } : {}),
    ...(s.manual_write ? { manual_write: s.manual_write } : {}),
    ...(s.start_gate ? { start_gate: s.start_gate } : {}),
  };
}

/** Every entity id the card reads, for the render gate (a state object of any of them changing is the only reason to redraw). */
export function configIds(cfg: ExportingConfig, fixed: readonly string[]): string[] {
  const out = new Set<string>(fixed);
  const add = (o: unknown): void => {
    if (typeof o === "string") out.add(o);
    else if (typeof o === "object" && o !== null) for (const v of Object.values(o)) add(v);
  };
  add(cfg.dump_to_grid);
  add(cfg.free_power);
  add(cfg.gentle);
  add(cfg.sources);
  return [...out].filter((id) => /^[a-z_]+\.[a-z0-9_]+$/.test(id));
}

export const STUB_CONFIG = {
  type: `custom:${CARD_TYPE}`,
  surface: "flat",
  dump_to_grid: {
    active: "binary_sensor.dump_to_grid_active",
    operation_in_progress: "binary_sensor.dump_to_grid_operation_in_progress",
    snapshot_valid: "binary_sensor.dump_to_grid_snapshot_valid",
    status: "sensor.dump_to_grid_status",
    ends_at: "sensor.dump_to_grid_ends_at",
    battery_soc: "sensor.ecco_battery_soc",
    write_enable: "switch.dump_to_grid_write_enable",
    export_power: "number.dump_to_grid_export_power",
    stop_soc: "number.dump_to_grid_stop_soc",
    duration: "number.dump_to_grid_duration",
    start: "button.start_dump_to_grid_now",
    end_restore: "button.end_dump_to_grid_restore_now",
    guarded_start: "script.ecco_dump_to_grid_start_guarded",
  },
} as const;
