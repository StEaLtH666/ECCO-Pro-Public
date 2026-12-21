// Card configuration and its strict validation (UI_SPEC 3.0 item 4 and 3.3.1/3.3.2). Pure.
//
//   type: custom:ecco-charging-card
//   view: gentle              # tonight | gentle | master | settings | full
//   surface: flat             # scene | dock | flat (the shell sets dock on its children)
//   theme: auto               # auto | light | dark (flat only)
//   perf: auto                # auto | low | full
//   motion: auto              # auto | off
//   wall: false               # true | false (default: from the card's own width)
//   gauge: dock               # dock | scene (scene: the shell draws the gauge on the plate and this card publishes the model)
//   device: ecco_clock_dongle # the dongle slug (the same value as plan.entity_prefix); never defaulted
//   plan: {...}               # the SAME block as the Energy Actions card (entity_prefix, reserve, battery_soc, control_lock)
//   gentle: {...}             # optional one-by-one overrides of the entity ids (src/model/ids.ts lists the keys)
//   gentle_path: /ecco-gentle           # where "Open Gentle Charging" goes (a path inside this Home Assistant, never a URL)
//   settings_path: /ecco-settings       # where "Change target in Settings" goes
//   phone_fold: false         # true: on a phone (the card's own width under 600 px) the WHY panel folds behind one heading (HA7); off by default, so an existing dashboard is drawn as before
//   settings_part: all        # all | now | controls (view settings only; K1 fix round). A dashboard may draw the Settings view as TWO cards so that a wide page can place them in two sections:
//                             #   now      = the title, "In use now" and the button to the slot editor; controls = the mode and current, your manual settings, the status and the rule.
//                             #   Every control is in exactly one of the two. Absent = all (the whole view in one card, as before).
//
// An invalid configuration is reported as an error card, never guessed: a wrong slug would only read "unknown", silently.
import type { PlanConfig } from "../../ecco-energy-actions-card/src/config.ts";
import { GENTLE_ID_KEYS, isDeviceSlug, isEntityId } from "./model/ids.ts";
import type { CardView } from "./model/controls.ts";

export const VIEWS: readonly CardView[] = ["tonight", "gentle", "master", "settings", "full"];
export const SURFACES = ["scene", "dock", "flat"] as const;
export const SETTINGS_PARTS = ["all", "now", "controls"] as const;

export interface CardConfig {
  type: string;
  view: CardView;
  surface: (typeof SURFACES)[number];
  theme: "auto" | "light" | "dark";
  perf: "auto" | "low" | "full";
  motion: "auto" | "off";
  wall: boolean | "auto";
  gauge: "dock" | "scene";
  device: string;
  plan: PlanConfig;
  gentle: Record<string, string>;
  gentle_path: string | null;
  settings_path: string | null;
  /** HA7: fold the WHY panel on a phone. Present (true) only when the dashboard asked for it. */
  phone_fold?: true;
  /** K1 fix round: draw only one half of the Settings view (see the header). Present only for "now" or "controls"; absent means the whole view. */
  settings_part?: "now" | "controls";
  /** The Free Power slot's blocks (the Energy Actions card's own `free_power:` and `schedule:`, emitted once by the generator); absent: no Free Power panel. */
  free_power?: Record<string, unknown>;
  schedule?: Record<string, unknown>;
  /** Optional readings of the slot: the dongle's start-inhibit list and acknowledgement, and the three Gentle flags. */
  sources?: Record<string, unknown>;
  /** Home Assistant's own time zone is read from hass.config.time_zone; this overrides it (tests only). */
  time_zone: string | null;
  grid_options: { columns: "full"; rows: "auto" };
}

export interface ConfigResult {
  ok: boolean;
  errors: string[];
  config: CardConfig | null;
}

const PATH_RE = /^\/[A-Za-z0-9/_-]*$/;
const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);

/** Every leaf of a slot block must be an entity id (one level of nesting is allowed: `sources.gentle`). Returns the problems. */
function idErrors(name: string, block: Record<string, unknown>, depth = 0): string[] {
  const out: string[] = [];
  for (const [k, v] of Object.entries(block)) {
    if (isObj(v)) {
      if (depth >= 1) out.push(`${name}.${k} is nested too deeply.`);
      else out.push(...idErrors(`${name}.${k}`, v, depth + 1));
    } else if (!isEntityId(v)) out.push(`${name}.${k} must be an entity id.`);
  }
  return out;
}

export function validateConfig(raw: unknown): ConfigResult {
  const errors: string[] = [];
  if (!isObj(raw)) return { ok: false, errors: ["The card needs a configuration."], config: null };
  const view = raw["view"] === undefined ? "gentle" : raw["view"];
  if (!VIEWS.includes(view as CardView)) errors.push(`view must be one of ${VIEWS.join(", ")}.`);
  const surface = raw["surface"] === undefined ? "flat" : raw["surface"];
  if (!(SURFACES as readonly unknown[]).includes(surface)) errors.push("surface must be scene, dock or flat.");
  const theme = raw["theme"] === undefined ? (raw["ecco_theme"] === undefined ? "auto" : raw["ecco_theme"]) : raw["theme"];
  if (theme !== "auto" && theme !== "light" && theme !== "dark") errors.push("theme must be auto, light or dark.");
  const perf = raw["perf"] === undefined ? "auto" : raw["perf"];
  if (perf !== "auto" && perf !== "low" && perf !== "full") errors.push("perf must be auto, low or full.");
  const motion = raw["motion"] === undefined ? "auto" : raw["motion"];
  if (motion !== "auto" && motion !== "off") errors.push("motion must be auto or off.");
  const wall = raw["wall"] === undefined || raw["wall"] === "auto" ? "auto" : raw["wall"];
  if (wall !== "auto" && typeof wall !== "boolean") errors.push("wall must be true, false or auto.");
  const gauge = raw["gauge"] === undefined ? "dock" : raw["gauge"];
  if (gauge !== "dock" && gauge !== "scene") errors.push("gauge must be dock or scene.");

  const plan = raw["plan"] === undefined ? {} : raw["plan"];
  if (!isObj(plan)) errors.push("plan must be a mapping.");
  const planPrefix = isObj(plan) ? plan["entity_prefix"] : undefined;
  const device = raw["device"] !== undefined ? raw["device"] : planPrefix;
  if (!isDeviceSlug(device)) errors.push("The card needs the dongle's device name: device, or plan: entity_prefix.");
  else if (raw["device"] !== undefined && planPrefix !== undefined && planPrefix !== device) errors.push("device and plan: entity_prefix must be the same name.");

  const gentle: Record<string, string> = {};
  const g = raw["gentle"];
  if (g !== undefined) {
    if (!isObj(g)) errors.push("gentle must be a mapping.");
    else {
      for (const [k, v] of Object.entries(g)) {
        if (!(GENTLE_ID_KEYS as readonly string[]).includes(k)) errors.push(`gentle.${k} is not a known key.`);
        else if (!isEntityId(v)) errors.push(`gentle.${k} must be an entity id.`);
        else gentle[k] = v;
      }
    }
  }
  const path = (key: "gentle_path" | "settings_path"): string | null => {
    const v = raw[key];
    if (v === undefined || v === null) return null;
    if (typeof v !== "string" || !PATH_RE.test(v)) {
      errors.push(`${key} must be a path inside Home Assistant such as /ecco-settings.`);
      return null;
    }
    return v;
  };
  const blocks: Record<string, Record<string, unknown>> = {};
  for (const key of ["free_power", "schedule", "sources"]) {
    const b = raw[key];
    if (b === undefined) continue;
    if (!isObj(b)) { errors.push(`${key} must be a mapping of entity ids.`); continue; }
    const bad = idErrors(key, b);
    if (bad.length) errors.push(...bad);
    else blocks[key] = b;
  }
  const phoneFold = raw["phone_fold"];
  if (phoneFold !== undefined && typeof phoneFold !== "boolean") errors.push("phone_fold must be true or false.");
  const part = raw["settings_part"] === undefined ? "all" : raw["settings_part"];
  if (!(SETTINGS_PARTS as readonly unknown[]).includes(part)) errors.push("settings_part must be all, now or controls.");
  else if (part !== "all" && view !== "settings") errors.push("settings_part can only be used with view: settings.");
  const gentlePath = path("gentle_path");
  const settingsPath = path("settings_path");
  const tz = raw["time_zone"];
  if (tz !== undefined && typeof tz !== "string") errors.push("time_zone must be a name such as Europe/London.");
  if (errors.length) return { ok: false, errors, config: null };
  return {
    ok: true,
    errors: [],
    config: {
      type: typeof raw["type"] === "string" ? raw["type"] : "custom:ecco-charging-card",
      view: view as CardView,
      surface: surface as CardConfig["surface"],
      theme: theme as CardConfig["theme"],
      perf: perf as CardConfig["perf"],
      motion: motion as CardConfig["motion"],
      wall: wall as CardConfig["wall"],
      gauge: gauge as CardConfig["gauge"],
      device: device as string,
      plan: isObj(plan) ? ({ ...plan, entity_prefix: device as string } as PlanConfig) : { entity_prefix: device as string },
      gentle,
      gentle_path: gentlePath,
      settings_path: settingsPath,
      ...(phoneFold === true ? { phone_fold: true as const } : {}),
      ...(part === "now" || part === "controls" ? { settings_part: part } : {}),
      ...(blocks["free_power"] ? { free_power: blocks["free_power"] } : {}),
      ...(blocks["schedule"] ? { schedule: blocks["schedule"] } : {}),
      ...(blocks["sources"] ? { sources: blocks["sources"] } : {}),
      time_zone: typeof tz === "string" ? tz : null,
      grid_options: { columns: "full", rows: "auto" },
    },
  };
}
