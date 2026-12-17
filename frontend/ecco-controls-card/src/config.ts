// Configuration of the ECCO Controls card (UI_SPEC 3.5): the Overrides panel and the Your reserve panel of the Overview. The entities of the plan
// backend (the override helpers, the two guarded scripts, the reserve helper, its result text, the floor read-back) are the Energy Actions card's own
// fixed ids, held in that card's constants and read from there; the few entities that carry the device slug are configuration.
import type { EccoEnergyActionsCardConfig } from "../../ecco-energy-actions-card/src/config.ts";
import { RESERVE_PANEL_IDS } from "../../ecco-energy-actions-card/src/plan/reserveModel.ts";

export const CARD_TYPE = "ecco-controls-card";

/** The repository's start-inhibit sync package ids (not device-slug ids, so they have defaults; a dashboard may override them). */
export const DEFAULT_SYNC_STATE = "sensor.ecco_start_inhibit_sync_state";
export const DEFAULT_SYNC_AGE = "sensor.ecco_start_inhibit_sync_age";

export interface ControlsSources {
  /** sensor: the dongle's own list of the inhibits that make a start refuse (the same names as the override kinds). */
  start_inhibit?: string;
  /** sensor: IN_SYNC, PENDING, DONGLE_EXTRA, RECORD_UNREADABLE or DONGLE_UNREADABLE (default: the sync package's own). */
  start_inhibit_sync_state?: string;
  /** sensor: seconds since the last push of the overrides to the dongle (default: the sync package's own). */
  start_inhibit_sync_age?: string;
  /** sensor: the contract version the firmware implements ("ecco-r1/1.0"). Absent or not the expected one: the more cautious Start-button sentence. */
  r1_contract?: string;
}

export interface ControlsConfig {
  type: string;
  title?: string;
  surface?: "flat" | "dock" | "scene";
  theme?: "auto" | "light" | "dark";
  perf?: "auto" | "low" | "full";
  motion?: "auto" | "off";
  wall?: boolean | "auto";
  plan?: {
    /** The owner's reserve helper. It must be the helper the guarded reserve script writes, or the reserve panel stays off and says it is not set up. */
    reserve?: string;
    /** The battery level, for the "below the reserve" sentence of Prepare for power cut. */
    battery_soc?: string;
  };
  /** Default true. false hides the reserve panel (the Overrides panel stays). */
  reserve_panel?: boolean;
  sources?: ControlsSources;
}

const isId = (v: unknown): v is string => typeof v === "string" && /^[a-z_]+\.[a-z0-9_]+$/.test(v);

export function normaliseConfig(raw: unknown): ControlsConfig {
  if (typeof raw !== "object" || raw === null || Array.isArray(raw)) throw new Error(`${CARD_TYPE}: invalid configuration`);
  const c = raw as Record<string, unknown>;
  const plan = c["plan"];
  if (plan !== undefined) {
    if (typeof plan !== "object" || plan === null || Array.isArray(plan)) throw new Error(`${CARD_TYPE}: plan must be a mapping`);
    for (const [k, v] of Object.entries(plan as Record<string, unknown>)) if (v !== undefined && !isId(v)) throw new Error(`${CARD_TYPE}: plan.${k} must be an entity id`);
  }
  const sources = c["sources"];
  if (sources !== undefined) {
    if (typeof sources !== "object" || sources === null || Array.isArray(sources)) throw new Error(`${CARD_TYPE}: sources must be a mapping`);
    for (const [k, v] of Object.entries(sources as Record<string, unknown>)) if (v !== undefined && !isId(v)) throw new Error(`${CARD_TYPE}: sources.${k} must be an entity id`);
  }
  if (c["reserve_panel"] !== undefined && typeof c["reserve_panel"] !== "boolean") throw new Error(`${CARD_TYPE}: reserve_panel must be true or false`);
  const surface = c["surface"];
  if (surface !== undefined && surface !== "flat" && surface !== "dock" && surface !== "scene") throw new Error(`${CARD_TYPE}: surface must be flat, dock or scene`);
  return { ...(c as object), type: String(c["type"] ?? `custom:${CARD_TYPE}`) } as ControlsConfig;
}

/** The Energy Actions card's own configuration, as far as its plan models read it: the plan helpers and the reserve. Nothing else. */
export function legacyConfig(cfg: ControlsConfig): EccoEnergyActionsCardConfig {
  const plan: NonNullable<EccoEnergyActionsCardConfig["plan"]> = { reserve: reserveEntity(cfg) };
  if (cfg.plan?.battery_soc) plan.battery_soc = cfg.plan.battery_soc;
  return { type: "custom:ecco-energy-actions-card", show_plan: true, plan };
}

/** The owner's reserve helper the panel will use: the configured one, or the one the guarded script writes. */
export const reserveEntity = (cfg: ControlsConfig): string => cfg.plan?.reserve ?? RESERVE_PANEL_IDS.owner_reserve;

export const STUB_CONFIG = {
  type: `custom:${CARD_TYPE}`,
  surface: "flat",
  plan: { reserve: RESERVE_PANEL_IDS.owner_reserve, battery_soc: "sensor.ecco_battery_soc" },
  sources: {},
} as const;
