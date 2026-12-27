// Card configuration (pure). No Home Assistant object, no DOM.
//
// Entity ids come from the configuration, never from a component. The one exception is ECCO Intelligence: its ids are the contract's
// own (ecco-intel-entities/1), held as defaults inside the Intelligence card source that this card imports, so the dashboard YAML
// never names them (data map F-5). Every key below is optional: an entity that is not configured reads as "not set up", and the
// figure that needs it says so (never a number). The four gentle_* keys that say who starts tonight's Gentle charge (automation switch, unattended
// setting, readiness verdict, nightly start automation) are optional too (as is gentle_readiness_held, the display twin of the readiness whose held attribute names the flicker tokens to ignore): without any of them the card says it cannot tell, never that ECCO will start Gentle.
//
//   view      both | today | tomorrow | tomorrow-dock | tonight | solar | morning | road
//             the two docks in one card, one dock, the small Home dock, ONE list of tonight (18:00 to 08:00), the Solar trust panel, the Morning report, or the Road to everyday use
//   mode      production (default) | geek                  geek adds the technical words, the reason codes and the entity ids
//   surface   flat (default) | dock | scene                the look: flat follows the theme; dock and scene are Night only
import type { Surface } from "../../ecco-design/src/types.ts";

export const TAG = "ecco-strategy-card";

export const VIEWS = ["both", "today", "tomorrow", "tomorrow-dock", "tonight", "solar", "morning", "road"] as const;
export type StrategyView = (typeof VIEWS)[number];

export const MODES = ["production", "geek"] as const;
export type CardMode = (typeof MODES)[number];

export const ENTITY_KEYS = [
  // what is running now (the strip's own keys)
  "gentle_active",
  "free_power_active",
  "dump_active",
  // Gentle
  "gentle_status",
  "gentle_auto_inputs",
  "gentle_target",
  "gentle_target_basis",
  // who starts tonight's Gentle charge (read-only, all four optional): the owner's Gentle automation switch, the unattended setting, the
  // readiness verdict and the nightly start automation. Without all of them the card says it cannot tell, never that ECCO will start Gentle.
  "gentle_automation",
  "gentle_unattended",
  "gentle_readiness",
  "gentle_readiness_held",
  "gentle_scheduler",
  // the Morning report (all optional): the nightly start automation's last result and the window it last attempted
  "nightly_last_result",
  "nightly_last_attempt",
  // the Tonight list (optional): the instant the nightly start is due (the window start plus the owner's start offset), so the list says when ECCO asks, not only when the window opens
  "nightly_next_start",
  // the Solar trust panel (optional): how close the solar forecasts have been, as a percent, once ECCO publishes such a record
  "solar_accuracy",
  // the Solar trust panel (optional): the forecast correction factor in use, 0.00 to 1.00 (the same sensor the Intelligence view shows as a raw row today)
  "solar_dampening",
  // overrides that hold ECCO back
  "plan_export_hold",
  // armed schedules (the owner started them)
  "free_power_armed",
  "free_power_start",
  "free_power_duration",
  "free_power_power",
  "dump_armed",
  "dump_start",
  "dump_duration",
  "dump_power",
  "dump_stop_soc",
  // solar and weather
  "solar_today",
  "solar_tomorrow",
  "solcast_today",
  "solcast_tomorrow",
  "weather",
  // today's energy so far
  "energy_battery_charge_today",
  "energy_grid_import_today",
  "energy_pv_today",
  // outlook and tariff
  "battery_time_to_reserve",
  "tariff_band",
  "import_rate",
  "tariff_ready",
  "next_day_min_rate",
  "next_day_max_rate",
  "today_cheap_rate",
  "today_peak_rate",
] as const;
export type EntityKey = (typeof ENTITY_KEYS)[number];

export interface StrategyConfig {
  type: string;
  view: StrategyView;
  mode: CardMode;
  surface: Surface;
  theme: "auto" | "light" | "dark";
  perf: "auto" | "low" | "full";
  motion: "auto" | "off";
  wall: boolean | null;
  /** Print the "Advice only" sentence in an advice bar at the head of the card. Default: true for view both, otherwise false. */
  advice_bar: boolean;
  /** Print the one-line "Intelligence OK, Data quality OK, updated 02:00" status line. Default: true for view both and in Geek mode, otherwise false. */
  status_line: boolean;
  /** Navigation path of the full strategy view ("Open strategy" link of the tomorrow-dock). null: no link. */
  link: string | null;
  /** The Road to everyday use panel: the recorded proof and the next step of each feature, written by the owner's team in the dashboard (never read by any gate). */
  road: RoadConfig;
  /** The dongle device slug the six time-slot entities are named after (plan.entity_prefix of the Energy Actions card). */
  entity_prefix: string | null;
  entities: Readonly<Partial<Record<EntityKey, string>>>;
}

const ID_RE = /^[a-z0-9_]+\.[a-z0-9_]+$/;
const PREFIX_RE = /^[a-z0-9_]+$/;
const PATH_RE = /^\/(?!\/)[A-Za-z0-9_\-./]*$/; // one slash, then the path: "//host/x" is a web address, not a page of this Home Assistant
const TOP_KEYS = new Set(["type", "view", "mode", "surface", "theme", "ecco_theme", "perf", "motion", "wall", "advice_bar", "status_line", "link", "plan", "entities", "grid_options", "road"]);

export const ROAD_FEATURES = ["gentle", "free_power", "dump", "solar"] as const;
export type RoadFeature = (typeof ROAD_FEATURES)[number];
export interface RoadLine {
  proof: string | null;
  next: string | null;
}
export type RoadConfig = Readonly<Record<RoadFeature, RoadLine>>;
const ROAD_TEXT_MAX = 200;

/** The road block: each feature may carry a `proof` and a `next` sentence, plain ASCII, at most 200 characters. Anything else is refused by name. */
function normaliseRoad(raw: unknown): RoadConfig {
  const out: Record<string, RoadLine> = {};
  for (const f of ROAD_FEATURES) out[f] = { proof: null, next: null };
  if (raw === undefined || raw === null) return Object.freeze(out) as RoadConfig;
  if (typeof raw !== "object" || Array.isArray(raw)) throw new Error(`${TAG}: road must be a mapping`);
  for (const [k, v] of Object.entries(raw as Record<string, unknown>)) {
    if (!(ROAD_FEATURES as readonly string[]).includes(k)) throw new Error(`${TAG}: road.${k} is not a known feature (${ROAD_FEATURES.join(", ")})`);
    if (v === null || typeof v !== "object" || Array.isArray(v)) throw new Error(`${TAG}: road.${k} must be a mapping with proof and next`);
    const line: RoadLine = { proof: null, next: null };
    for (const [kk, vv] of Object.entries(v as Record<string, unknown>)) {
      if (kk !== "proof" && kk !== "next") throw new Error(`${TAG}: road.${k}.${kk} is not a known option (proof, next)`);
      if (vv === undefined || vv === null || vv === "") continue;
      if (typeof vv !== "string" || vv.length > ROAD_TEXT_MAX || !/^[\x20-\x7e]*$/.test(vv)) throw new Error(`${TAG}: road.${k}.${kk} must be plain ASCII text of at most ${ROAD_TEXT_MAX} characters`);
      (line as unknown as Record<string, string | null>)[kk] = vv.trim();
    }
    out[k] = line;
  }
  return Object.freeze(out) as RoadConfig;
}

/** Validate and normalise a card configuration. Throws an Error that names the offending key (Home Assistant shows it in the editor). */
export function normaliseConfig(raw: unknown): StrategyConfig {
  if (raw === null || typeof raw !== "object" || Array.isArray(raw)) throw new Error(`${TAG}: invalid configuration`);
  const c = raw as Record<string, unknown>;
  for (const k of Object.keys(c)) if (!TOP_KEYS.has(k)) throw new Error(`${TAG}: ${k} is not a known option`);

  const view = c.view === undefined ? "both" : c.view;
  if (!VIEWS.includes(view as StrategyView)) throw new Error(`${TAG}: view must be one of ${VIEWS.join(", ")}`);
  const mode = c.mode === undefined ? "production" : c.mode;
  if (!MODES.includes(mode as CardMode)) throw new Error(`${TAG}: mode must be production or geek`);

  const surface = c.surface === undefined ? "flat" : c.surface;
  if (surface !== "flat" && surface !== "dock" && surface !== "scene") throw new Error(`${TAG}: surface must be flat, dock or scene`);
  const theme = c.theme !== undefined ? c.theme : c.ecco_theme !== undefined ? c.ecco_theme : "auto";
  if (theme !== "auto" && theme !== "light" && theme !== "dark") throw new Error(`${TAG}: theme must be auto, light or dark`);
  const perf = c.perf === undefined ? "auto" : c.perf;
  if (perf !== "auto" && perf !== "low" && perf !== "full") throw new Error(`${TAG}: perf must be auto, low or full`);
  const motion = c.motion === undefined ? "auto" : c.motion;
  if (motion !== "auto" && motion !== "off") throw new Error(`${TAG}: motion must be auto or off`);
  const wall = c.wall === undefined ? null : c.wall;
  if (wall !== null && typeof wall !== "boolean") throw new Error(`${TAG}: wall must be true or false`);

  const adviceBar = c.advice_bar === undefined ? view === "both" : c.advice_bar;
  if (typeof adviceBar !== "boolean") throw new Error(`${TAG}: advice_bar must be true or false`);
  const statusLine = c.status_line === undefined ? view === "both" || mode === "geek" : c.status_line;
  if (typeof statusLine !== "boolean") throw new Error(`${TAG}: status_line must be true or false`);
  const link = c.link === undefined || c.link === null ? null : c.link;
  if (link !== null && (typeof link !== "string" || !PATH_RE.test(link) || link.includes(".."))) throw new Error(`${TAG}: link must be a dashboard path such as /dashboard-production/intelligence`);

  let prefix: string | null = null;
  if (c.plan !== undefined && c.plan !== null) {
    if (typeof c.plan !== "object" || Array.isArray(c.plan)) throw new Error(`${TAG}: plan must be a mapping`);
    for (const k of Object.keys(c.plan)) if (k !== "entity_prefix") throw new Error(`${TAG}: plan.${k} is not a known option`);
    const p = (c.plan as Record<string, unknown>).entity_prefix;
    if (p !== undefined && p !== null) {
      if (typeof p !== "string" || !PREFIX_RE.test(p)) throw new Error(`${TAG}: plan.entity_prefix must be the dongle's device name (the text before the sensor name in its entity ids)`);
      prefix = p;
    }
  }

  const ent: Partial<Record<EntityKey, string>> = {};
  if (c.entities !== undefined && c.entities !== null) {
    if (typeof c.entities !== "object" || Array.isArray(c.entities)) throw new Error(`${TAG}: entities must be a mapping`);
    for (const [k, v] of Object.entries(c.entities as Record<string, unknown>)) {
      if (!(ENTITY_KEYS as readonly string[]).includes(k)) throw new Error(`${TAG}: entities.${k} is not a known entity key`);
      if (v === undefined || v === null || v === "") continue;
      if (typeof v !== "string" || !ID_RE.test(v)) throw new Error(`${TAG}: entities.${k} must be an entity id`);
      ent[k as EntityKey] = v;
    }
  }
  return Object.freeze({
    type: typeof c.type === "string" ? c.type : `custom:${TAG}`,
    view: view as StrategyView,
    mode: mode as CardMode,
    surface: surface as Surface,
    theme: theme as StrategyConfig["theme"],
    perf: perf as StrategyConfig["perf"],
    motion: motion as StrategyConfig["motion"],
    wall: wall as boolean | null,
    advice_bar: adviceBar,
    status_line: statusLine,
    link,
    road: normaliseRoad(c.road),
    entity_prefix: prefix,
    entities: Object.freeze(ent),
  });
}

/** Every entity id the card reads that comes from configuration (for the render gate). The Intelligence ids and the six slots are added by the model. */
export function configuredIds(cfg: StrategyConfig): string[] {
  return Object.values(cfg.entities).filter((v): v is string => typeof v === "string");
}

