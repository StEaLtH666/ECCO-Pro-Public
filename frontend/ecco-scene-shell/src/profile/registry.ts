// The profile registry: how a private profile reaches the shell, and how the shell trusts it.
//
// Contract (the private module needs no import from the shell, so load order does not matter):
//
//   const reg = (window.eccoSceneProfiles = window.eccoSceneProfiles || {});   // a plain object: name -> profile
//   reg["<name>"] = { version: 1, name: "<name>", isDefault: true, routing: {...}, media: {...}, select, night, focus, hide };
//   window.dispatchEvent(new CustomEvent("ecco-scene-profile"));               // optional: a shell that is already drawn re-renders at once
//
// The shell reads `window.eccoSceneProfiles` lazily at every render, validates each profile it uses ONCE (cached by object identity),
// and falls back to the generic profile when a profile is missing or invalid. No fetch, no storage and no URL is involved here: the
// profile is data plus two small pure functions. Validation is strict (unknown keys are errors), data is copied (a later change of the
// registered object has no effect), and the numbers are range-checked. A private profile is never written into this repository.

import type { PowerRouteKey } from "../../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import { MEDIA_RE } from "../config.ts";
import type { PlateRegion } from "../model/geometry.ts";
import { GENERIC_PROFILE } from "./generic.ts";
import { PROFILE_NAME_RE, PROFILE_VERSION, SCENE_KEY_RE, type ProfileNote, type ProfileResolution, type SceneProfile } from "./types.ts";

export const REGISTRY_KEY = "eccoSceneProfiles";
export const PROFILE_EVENT = "ecco-scene-profile";
export const RESERVED_NAMES: readonly string[] = ["auto", "generic"];

const CANVAS_W = 1448;
const CANVAS_H = 1086;
const MAX_ROUTING_JSON = 64 * 1024;
const MAX_MEDIA = 40;
const ROUTING_KEYS = ["perspective", "anchors", "underside", "power", "buried", "cards", "cardsCompact", "compactFrom", "info", "bend", "traces", "obstacles", "equipment", "nodes"];
const FOCUS_KEYS = ["battery", "grid", "solar", "panorama"];
const HIDE_KEYS: readonly PowerRouteKey[] = ["solarMain", "solarGarage"];
const TOP_KEYS = ["version", "name", "isDefault", "routing", "media", "select", "night", "focus", "hide"];

const isObject = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);
const finite = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

export interface ValidationResult {
  ok: boolean;
  errors: string[];
  profile: SceneProfile | null;
}

function plainCopy<T>(v: T): T | undefined {
  try {
    return JSON.parse(JSON.stringify(v)) as T;
  } catch {
    return undefined;
  }
}

function region(v: unknown, name: string, errors: string[]): PlateRegion | null {
  if (!isObject(v)) {
    errors.push(`focus.${name} must be a region {x0, y0, x1, y1}.`);
    return null;
  }
  const { x0, y0, x1, y1 } = v;
  if (![x0, y0, x1, y1].every(finite)) {
    errors.push(`focus.${name} needs four numbers.`);
    return null;
  }
  const r = { x0: x0 as number, y0: y0 as number, x1: x1 as number, y1: y1 as number };
  if (r.x0 < 0 || r.y0 < 0 || r.x1 > CANVAS_W || r.y1 > CANVAS_H || r.x1 - r.x0 < 40 || r.y1 - r.y0 < 40) {
    errors.push(`focus.${name} must lie inside the ${CANVAS_W} x ${CANVAS_H} plate and be at least 40 plate px each way.`);
    return null;
  }
  return r;
}

/** Strict validation of one registered profile. Never throws; the data parts of a valid result are copies. */
export function validateProfile(raw: unknown): ValidationResult {
  const errors: string[] = [];
  if (!isObject(raw)) return { ok: false, errors: ["A profile must be an object."], profile: null };
  for (const k of Object.keys(raw)) if (!TOP_KEYS.includes(k)) errors.push(`${k} is not a known profile key.`);
  if (raw.version !== PROFILE_VERSION) errors.push(`version must be ${PROFILE_VERSION}.`);
  const name = raw.name;
  if (typeof name !== "string" || !PROFILE_NAME_RE.test(name) || RESERVED_NAMES.includes(name)) errors.push("name must be lower case letters, digits, - and _ (not auto or generic).");
  if (raw.isDefault !== undefined && typeof raw.isDefault !== "boolean") errors.push("isDefault must be true or false.");
  if (raw.select !== undefined && typeof raw.select !== "function") errors.push("select must be a function.");
  if (raw.night !== undefined && typeof raw.night !== "function") errors.push("night must be a function.");

  let routing: SceneProfile["routing"];
  if (raw.routing !== undefined) {
    if (!isObject(raw.routing)) errors.push("routing must be an object.");
    else {
      for (const k of Object.keys(raw.routing)) if (!ROUTING_KEYS.includes(k)) errors.push(`routing.${k} is not a known routing key.`);
      if (raw.routing.compactFrom !== undefined && !finite(raw.routing.compactFrom)) errors.push("routing.compactFrom must be a number.");
      const copy = plainCopy(raw.routing);
      if (!copy) errors.push("routing must be plain data.");
      else if (JSON.stringify(copy).length > MAX_ROUTING_JSON) errors.push("routing is too large.");
      else routing = copy as SceneProfile["routing"];
    }
  }

  let media: Record<string, string> | undefined;
  if (raw.media !== undefined) {
    if (!isObject(raw.media)) errors.push("media must be an object.");
    else {
      const entries = Object.entries(raw.media);
      if (entries.length > MAX_MEDIA) errors.push(`media may hold at most ${MAX_MEDIA} entries.`);
      media = {};
      for (const [k, v] of entries) {
        if (!SCENE_KEY_RE.test(k)) errors.push(`media key ${k.slice(0, 40)} is not a scene key or plate family.`);
        else if (typeof v !== "string" || !MEDIA_RE.test(v)) errors.push(`media.${k} must be a media-source id.`);
        else media[k] = v;
      }
    }
  }

  let focus: SceneProfile["focus"];
  if (raw.focus !== undefined) {
    if (!isObject(raw.focus)) errors.push("focus must be an object.");
    else {
      focus = {};
      for (const [k, v] of Object.entries(raw.focus)) {
        if (!FOCUS_KEYS.includes(k)) {
          errors.push(`focus.${k} is not a known focus (${FOCUS_KEYS.join(", ")}).`);
          continue;
        }
        const r = region(v, k, errors);
        if (r) (focus as Record<string, PlateRegion>)[k] = r;
      }
    }
  }

  let hide: PowerRouteKey[] | undefined;
  if (raw.hide !== undefined) {
    if (Array.isArray(raw.hide) && raw.hide.every((h) => typeof h === "string" && (HIDE_KEYS as readonly string[]).includes(h))) hide = [...new Set(raw.hide as PowerRouteKey[])];
    else errors.push(`hide must be a list of: ${HIDE_KEYS.join(", ")} (the routes of an array the house does not have).`);
  }

  if (errors.length) return { ok: false, errors, profile: null };
  const profile: SceneProfile = {
    version: PROFILE_VERSION,
    name: name as string,
    ...(raw.isDefault === true ? { isDefault: true } : {}),
    ...(routing ? { routing } : {}),
    ...(media ? { media } : {}),
    ...(typeof raw.select === "function" ? { select: raw.select as SceneProfile["select"] } : {}),
    ...(typeof raw.night === "function" ? { night: raw.night as SceneProfile["night"] } : {}),
    ...(focus && Object.keys(focus).length ? { focus } : {}),
    ...(hide && hide.length ? { hide } : {}),
  };
  return { ok: true, errors: [], profile };
}

const cache = new WeakMap<object, ValidationResult>();

function validated(entry: unknown, key: string): ValidationResult {
  if (!isObject(entry)) return { ok: false, errors: ["not an object"], profile: null };
  const hit = cache.get(entry);
  if (hit) return hit.ok && hit.profile && hit.profile.name !== key ? { ok: false, errors: ["the registry key must equal the profile name"], profile: null } : hit;
  const res = validateProfile(entry);
  cache.set(entry, res);
  return res.ok && res.profile && res.profile.name !== key ? { ok: false, errors: ["the registry key must equal the profile name"], profile: null } : res;
}

/** The registry object on a host (the window), or null when none is a plain object. */
export function registryOf(host: unknown): Record<string, unknown> | null {
  if (!isObject(host)) return null;
  const r = host[REGISTRY_KEY];
  return isObject(r) ? r : null;
}

const generic = (note: ProfileNote | null): ProfileResolution => ({ profile: GENERIC_PROFILE, source: "generic", note });

/**
 * Chooses the profile of one view. `setting` is the YAML `scene.profile`: `auto` (the default), `generic` or a name.
 *  generic  the built-in profile, whatever is registered;
 *  auto     the valid registered profile that names itself the default (first by name), else the generic profile;
 *  <name>   that registered profile when it validates, else the generic profile (the note says why, for the diagnostics line).
 */
export function resolveProfile(setting: string | undefined, registry: Record<string, unknown> | null): ProfileResolution {
  const want = setting ?? "auto";
  if (want === "generic") return generic("forced-generic");
  const reg = registry ?? {};
  if (want === "auto") {
    for (const key of Object.keys(reg).sort()) {
      const v = validated(reg[key], key);
      if (v.ok && v.profile?.isDefault) return { profile: v.profile, source: "private", note: null };
    }
    return generic("no-private-profile");
  }
  if (!Object.prototype.hasOwnProperty.call(reg, want)) return generic("named-missing");
  const v = validated(reg[want], want);
  return v.ok && v.profile ? { profile: v.profile, source: "private", note: null } : generic("named-invalid");
}
