// Configuration of ecco-scene-shell: types, defaults and strict validation. Pure (no DOM, no Lit).
//
// The shell is read-only. Every entity id comes from this configuration (nothing is hard-coded); the generator emits them from
// the YAML anchors `strip_entities`, `nodes` and `scene` (UI_SPEC 8.4). A bad value is a configuration error and is reported
// when the card is configured (the dashboard generator test catches it long before an owner sees it); a missing optional
// block only removes the part of the scene that needs it, never a safety statement.

import type { RoutingOverride } from "../../ecco-flow-3d-card/src/scene/routing-v4.ts";

export type ShellMode = "home" | "gentle" | "masters" | "strategy" | "history";
export type ShellLayout = "side" | "band";
export type ShellCrop = "garden" | "corridor" | "sky";
/** Named views of the scene (L2-C2): the plate is cropped to the part of the garden a page is about. `full` is the whole garden. */
export type ShellFocus = "full" | "battery" | "grid" | "solar" | "panorama";
export type PinKeyName = "home" | "solar" | "battery" | "grid" | "forecast";
export type PerfSetting = "auto" | "low" | "full";
export type MotionSetting = "auto" | "off";

export const MODES: readonly ShellMode[] = ["home", "gentle", "masters", "strategy", "history"];
export const LAYOUTS: readonly ShellLayout[] = ["side", "band"];
export const CROPS: readonly ShellCrop[] = ["garden", "corridor", "sky"];
export const FOCUSES: readonly ShellFocus[] = ["full", "battery", "grid", "solar", "panorama"];
export const PIN_KEYS: readonly PinKeyName[] = ["home", "solar", "battery", "grid", "forecast"];
/** The legacy crop a focus belongs to (the `crop` key stays as an alias, the UI rig reads it from the DOM). */
export const CROP_OF_FOCUS: Record<ShellFocus, ShellCrop> = { full: "garden", battery: "garden", grid: "corridor", solar: "sky", panorama: "sky" };

/** The mode decides the layout, the crop and the title unless the YAML names them (UI_SPEC 4.2). */
export const MODE_DEFAULTS: Record<ShellMode, { layout: ShellLayout; crop: ShellCrop }> = {
  home: { layout: "side", crop: "garden" },
  gentle: { layout: "side", crop: "garden" },
  masters: { layout: "band", crop: "corridor" },
  strategy: { layout: "band", crop: "sky" },
  history: { layout: "band", crop: "sky" },
};

export interface NodesConfig {
  solar?: string;
  house?: string;
  battery_power?: string;
  battery_soc?: string;
  grid_power?: string;
  /** The legacy Grid Status card's grid-connected flag: ON = mains present, OFF = outage, anything else = unknown. */
  grid_outage?: string;
  solar_forecast_today?: string;
  solar_forecast_tomorrow?: string;
}
export const NODE_KEYS = ["solar", "house", "battery_power", "battery_soc", "grid_power", "grid_outage", "solar_forecast_today", "solar_forecast_tomorrow"] as const;

export interface TodayConfig {
  pv?: string;
  load?: string;
  grid_import?: string;
  grid_export?: string;
  battery_charge?: string;
  battery_discharge?: string;
  solar_forecast?: string;
  tariff_band?: string;
  import_rate?: string;
}
export const TODAY_KEYS = ["pv", "load", "grid_import", "grid_export", "battery_charge", "battery_discharge", "solar_forecast", "tariff_band", "import_rate"] as const;

export interface ProtectionsConfig {
  /** `binary_sensor` that says the house import measurement is trusted. Without it the live import figure is never shown. */
  import_trusted?: string;
  /** The reserve the plan uses (percent). Without it the reserve sentence carries no number. */
  reserve?: string;
}
export const PROTECTION_KEYS = ["import_trusted", "reserve"] as const;

export interface NavConfig {
  /** Dashboard view paths of the four navigation tiles (relative paths resolve inside the current dashboard). */
  paths?: { masters?: string; strategy?: string; history?: string; health?: string };
  free_power_ends_at?: string;
  dump_armed?: string;
  dump_start?: string;
  /** Text sensor whose state is the plain-words health word: "healthy", "attention" or "partial" (the healthWord ladder), with attribute `first` and `count`. */
  health?: string;
}
export const NAV_KEYS = ["free_power_ends_at", "dump_armed", "dump_start", "health"] as const;
export const DEFAULT_NAV_PATHS = { masters: "ecco-charge-export", strategy: "intelligence", history: "ecco-power-flow", health: "ecco-system-health" } as const;

export interface DockEntry {
  type: string;
  [key: string]: unknown;
}

/** A scene profile setting: `auto` (the private profile that names itself the default, else the generic scene), `generic`, or a registered name. */
export const PROFILE_SETTING_RE = /^(auto|generic|[a-z][a-z0-9_-]{0,31})$/;

export interface SceneConfig {
  /** Which scene profile draws this page: `auto` (default) | `generic` | the name of a profile registered beside the shell. */
  profile?: string;
  /** Private build, option 1: a local resource path of a plate pack (files named as the V4 pack, or per `plates`). */
  pack?: string;
  /** Private build, option 2: media-source ids, keyed by scene key or plate family; re-resolved every 12 h and on an image error. */
  media?: Record<string, string>;
  /** Optional map scene key or plate family -> file name (pack) or media id (media). */
  plates?: Record<string, string>;
  routing?: RoutingOverride;
  sun?: string;
  weather?: string;
  /** Pin one scene key (tests, screenshots). */
  force?: string;
  crossfade_ms?: number;
}

/** What the scene may leave out or tone down. Never the protections row, the strip, the title chip or a grid fault (see model/shellModel.ts). */
export interface ChromeConfig {
  /** The glow ring on the battery cabinet: true or false; unset follows the mode. */
  aura?: boolean;
  /** Pins to show (a subset of the mode's pins). A grid pin that reports an outage or an unreadable reading is always kept. */
  pins?: PinKeyName[];
  /** Tone down the routes outside the focus (dimmed, never removed); unset follows the focus. */
  dim_routes?: boolean;
}

export interface ShellConfig {
  type: string;
  mode: ShellMode;
  layout: ShellLayout;
  crop: ShellCrop;
  /** The named view of the scene, or null when the page names none (the mode's crop and heights apply, exactly as before focus existed). */
  focus: ShellFocus | null;
  chrome: ChromeConfig;
  title: string | null;
  scene: SceneConfig;
  perf: PerfSetting;
  motion: MotionSetting;
  /** `auto` follows the width (wall density from 1600 px); true or false forces it. */
  wall: "auto" | boolean;
  strip_entities: Record<string, string> | null;
  strip_f4_always: boolean;
  nodes: NodesConfig;
  today: TodayConfig;
  protections: ProtectionsConfig;
  nav: NavConfig;
  docks: DockEntry[];
  /** Hidden diagnostics line ("Scene: drawn view"): never set on Production. */
  diagnostics: boolean;
}

const ID_RE = /^[a-z_]+\.[a-z0-9_]+$/;
export const MEDIA_RE = /^media-source:\/\/[A-Za-z0-9_./~+%-]+$/;
const isObject = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);

function oneOf<T extends string>(v: unknown, list: readonly T[], name: string, errors: string[], fallback: T): T {
  if (v === undefined || v === null) return fallback;
  if (typeof v === "string" && (list as readonly string[]).includes(v)) return v as T;
  errors.push(`${name} must be one of: ${list.join(", ")}.`);
  return fallback;
}

function idBlock<K extends string>(v: unknown, keys: readonly K[], name: string, errors: string[]): Partial<Record<K, string>> {
  const out: Partial<Record<K, string>> = {};
  if (v === undefined || v === null) return out;
  if (!isObject(v)) {
    errors.push(`${name} must be a mapping.`);
    return out;
  }
  for (const [k, val] of Object.entries(v)) {
    if (!(keys as readonly string[]).includes(k)) errors.push(`${name}.${k} is not a known key.`);
    else if (typeof val !== "string" || !ID_RE.test(val)) errors.push(`${name}.${k} must be an entity id.`);
    else out[k as K] = val;
  }
  return out;
}

/** Tag name of a card entry: `custom:ecco-x` is `ecco-x`; a built-in type `entities` is `hui-entities-card`. */
export function tagOfDock(entry: { type: string }): string {
  const t = entry.type;
  return t.startsWith("custom:") ? t.slice("custom:".length) : `hui-${t}-card`;
}

export interface ParseResult {
  ok: boolean;
  errors: string[];
  config: ShellConfig | null;
}

export function parseConfig(raw: unknown): ParseResult {
  const errors: string[] = [];
  if (!isObject(raw)) return { ok: false, errors: ["The card needs a configuration."], config: null };
  if (raw.type !== undefined && typeof raw.type !== "string") errors.push("type must be text.");
  const mode = oneOf(raw.mode, MODES, "mode", errors, "home");
  const defaults = MODE_DEFAULTS[mode];
  const layout = oneOf(raw.layout, LAYOUTS, "layout", errors, defaults.layout);
  const focus = raw.focus === undefined || raw.focus === null ? null : oneOf(raw.focus, FOCUSES, "focus", errors, "full");
  // a focus names its crop unless the YAML names one too (the crop is the legacy alias of the focus)
  const crop = oneOf(raw.crop, CROPS, "crop", errors, focus && raw.crop === undefined ? CROP_OF_FOCUS[focus] : defaults.crop);
  const perf = oneOf(raw.perf, ["auto", "low", "full"] as const, "perf", errors, "auto");
  const motion = oneOf(raw.motion, ["auto", "off"] as const, "motion", errors, "auto");
  let wall: "auto" | boolean = "auto";
  if (raw.wall === true || raw.wall === false) wall = raw.wall;
  else if (raw.wall !== undefined && raw.wall !== "auto") errors.push("wall must be auto, true or false.");
  let title: string | null = null;
  if (raw.title !== undefined && raw.title !== null) {
    if (typeof raw.title === "string" && raw.title.length <= 60) title = raw.title;
    else errors.push("title must be text of at most 60 characters.");
  }

  // scene
  const scene: SceneConfig = {};
  if (raw.scene !== undefined && raw.scene !== null) {
    if (!isObject(raw.scene)) errors.push("scene must be a mapping.");
    else {
      const s = raw.scene;
      for (const k of Object.keys(s)) {
        if (!["pack", "media", "plates", "routing", "sun", "weather", "force", "crossfade_ms", "profile"].includes(k)) errors.push(`scene.${k} is not a known key.`);
      }
      if (s.profile !== undefined) {
        if (typeof s.profile === "string" && PROFILE_SETTING_RE.test(s.profile)) scene.profile = s.profile;
        else errors.push("scene.profile must be auto, generic or the name of a registered profile (lower case letters, digits, - and _).");
      }
      if (s.pack !== undefined) {
        if (typeof s.pack === "string" && s.pack.length > 0 && !/^[a-z]+:\/\//i.test(s.pack)) scene.pack = s.pack;
        else errors.push("scene.pack must be a local path (a CDN or any other address is not allowed).");
      }
      if (s.media !== undefined) {
        if (!isObject(s.media)) errors.push("scene.media must be a mapping.");
        else {
          scene.media = {};
          for (const [k, v] of Object.entries(s.media)) {
            if (typeof v === "string" && MEDIA_RE.test(v)) scene.media[k] = v;
            else errors.push(`scene.media.${k} must be a media-source id.`);
          }
        }
      }
      if (s.plates !== undefined) {
        if (!isObject(s.plates)) errors.push("scene.plates must be a mapping.");
        else {
          scene.plates = {};
          for (const [k, v] of Object.entries(s.plates)) {
            if (typeof v === "string" && v.length > 0) scene.plates[k] = v;
            else errors.push(`scene.plates.${k} must be text.`);
          }
        }
      }
      if (s.routing !== undefined) {
        if (isObject(s.routing)) scene.routing = s.routing as RoutingOverride;
        else errors.push("scene.routing must be a mapping.");
      }
      for (const k of ["sun", "weather"] as const) {
        const v = s[k];
        if (v === undefined) continue;
        if (typeof v === "string" && ID_RE.test(v)) scene[k] = v;
        else errors.push(`scene.${k} must be an entity id.`);
      }
      if (s.force !== undefined) {
        if (typeof s.force === "string") scene.force = s.force;
        else errors.push("scene.force must be text.");
      }
      if (s.crossfade_ms !== undefined) {
        if (typeof s.crossfade_ms === "number" && s.crossfade_ms >= 0 && s.crossfade_ms <= 5000) scene.crossfade_ms = s.crossfade_ms;
        else errors.push("scene.crossfade_ms must be a number from 0 to 5000.");
      }
    }
  }

  // chrome
  const chrome: ChromeConfig = {};
  if (raw.chrome !== undefined && raw.chrome !== null) {
    if (!isObject(raw.chrome)) errors.push("chrome must be a mapping.");
    else {
      for (const k of Object.keys(raw.chrome)) if (!["aura", "pins", "dim_routes"].includes(k)) errors.push(`chrome.${k} is not a known key.`);
      for (const k of ["aura", "dim_routes"] as const) {
        const v = raw.chrome[k];
        if (v === undefined) continue;
        if (typeof v === "boolean") chrome[k] = v;
        else errors.push(`chrome.${k} must be true or false.`);
      }
      if (raw.chrome.pins !== undefined) {
        const list = raw.chrome.pins;
        if (Array.isArray(list) && list.every((p) => typeof p === "string" && (PIN_KEYS as readonly string[]).includes(p))) chrome.pins = [...new Set(list as PinKeyName[])];
        else errors.push(`chrome.pins must be a list of: ${PIN_KEYS.join(", ")}.`);
      }
    }
  }

  // strip entities: only used to compute data-stopped through deriveStatus (the strip card owns the real display)
  let stripEntities: Record<string, string> | null = null;
  if (raw.strip_entities !== undefined && raw.strip_entities !== null) {
    if (!isObject(raw.strip_entities)) errors.push("strip_entities must be a mapping.");
    else {
      stripEntities = {};
      for (const [k, v] of Object.entries(raw.strip_entities)) {
        if (typeof v === "string" && ID_RE.test(v)) stripEntities[k] = v;
        else errors.push(`strip_entities.${k} must be an entity id.`);
      }
    }
  }

  const nodes = idBlock<(typeof NODE_KEYS)[number]>(raw.nodes, NODE_KEYS, "nodes", errors);
  const today = idBlock<(typeof TODAY_KEYS)[number]>(raw.today, TODAY_KEYS, "today", errors);
  const protections = idBlock<(typeof PROTECTION_KEYS)[number]>(raw.protections, PROTECTION_KEYS, "protections", errors);

  // navigation
  const nav: NavConfig = {};
  if (raw.nav !== undefined && raw.nav !== null) {
    if (!isObject(raw.nav)) errors.push("nav must be a mapping.");
    else {
      const { paths, ...rest } = raw.nav;
      Object.assign(nav, idBlock<(typeof NAV_KEYS)[number]>(rest, NAV_KEYS, "nav", errors));
      if (paths !== undefined) {
        if (!isObject(paths)) errors.push("nav.paths must be a mapping.");
        else {
          nav.paths = {};
          for (const [k, v] of Object.entries(paths)) {
            if (!["masters", "strategy", "history", "health"].includes(k)) errors.push(`nav.paths.${k} is not a known key.`);
            else if (typeof v === "string" && /^[A-Za-z0-9_./-]{1,120}$/.test(v) && !v.includes("..") && !/^[a-z]+:/i.test(v)) (nav.paths as Record<string, string>)[k] = v;
            else errors.push(`nav.paths.${k} must be a dashboard path.`);
          }
        }
      }
    }
  }

  // docks
  const docks: DockEntry[] = [];
  if (raw.docks !== undefined && raw.docks !== null) {
    if (!Array.isArray(raw.docks)) errors.push("docks must be a list.");
    else {
      raw.docks.forEach((d, i) => {
        if (isObject(d) && typeof d.type === "string" && d.type.length > 0 && /^(custom:)?[a-z0-9-]+$/.test(d.type)) docks.push(d as DockEntry);
        else errors.push(`docks[${i}] must be a card with a type.`);
      });
      if (docks.length > 4) errors.push("docks may hold at most 4 cards.");
    }
  }

  if (raw.strip_f4_always !== undefined && typeof raw.strip_f4_always !== "boolean") errors.push("strip_f4_always must be true or false.");
  if (raw.diagnostics !== undefined && typeof raw.diagnostics !== "boolean") errors.push("diagnostics must be true or false.");

  if (errors.length) return { ok: false, errors, config: null };
  const config: ShellConfig = {
    type: typeof raw.type === "string" ? raw.type : "custom:ecco-scene-shell",
    mode,
    layout,
    crop,
    focus,
    chrome,
    title,
    scene,
    perf,
    motion,
    wall,
    strip_entities: stripEntities,
    strip_f4_always: raw.strip_f4_always === true,
    nodes,
    today,
    protections,
    nav,
    docks,
    diagnostics: raw.diagnostics === true,
  };
  return { ok: true, errors: [], config };
}

/** Every entity id the shell reads: the fingerprint gate (a re-render only when one of their state objects changed) uses this list. */
export function readIds(c: ShellConfig): string[] {
  const ids = new Set<string>();
  const add = (v: string | undefined | null): void => {
    if (v) ids.add(v);
  };
  for (const v of Object.values(c.nodes)) add(v);
  for (const v of Object.values(c.today)) add(v);
  for (const v of Object.values(c.protections)) add(v);
  add(c.scene.sun);
  add(c.scene.weather);
  for (const k of NAV_KEYS) add(c.nav[k]);
  if (c.strip_entities) for (const v of Object.values(c.strip_entities)) add(v);
  return [...ids].sort();
}
