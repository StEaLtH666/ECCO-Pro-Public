// Which scene to show and which plate file or media id belongs to it. Pure.
// The scene follows the date, sun.sun and the weather condition through the profile's plate rule: the generic profile uses the Real
// House card's own selectScene (core/scenes.ts) with the Christmas season by date (1 December to 3 January, storm weather first).
// Plates (private build only) come from a local resource pack or from media-source ids. The owner's private build has five plates,
// so scene keys group into five FAMILIES; `scene.plates` and `scene.media` may be keyed by a scene key (wins) or by a family. No
// plate file name is written in this repository: without configuration the pack uses the public V4 pack names (SCENE_FILES).

import { SCENE_FILES, SCENE_KEYS, type SceneKey } from "../../../ecco-flow-3d-card/src/core/scenes.ts";
import { stateText, type StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { SceneConfig } from "../config.ts";
import { GENERIC_PROFILE, genericSelect, isV4Key, nightOf, seasonOf } from "../profile/generic.ts";
import { SCENE_KEY_RE, type ProfileSelectInput, type SceneProfile } from "../profile/types.ts";
import { localParts } from "./format.ts";

export type PlateFamily = "day" | "overcast" | "night" | "winter" | "christmas";

export const FAMILY_OF: Record<SceneKey, PlateFamily> = {
  bright_summer_day: "day",
  soft_clear_day: "day",
  golden_hour: "day",
  misty_morning: "overcast",
  rainy_day: "overcast",
  clear_night: "night",
  storm_night: "night",
  winter_clear_day: "winter",
  christmas_day: "christmas",
  christmas_night: "christmas",
};
export const FAMILIES: readonly PlateFamily[] = ["day", "overcast", "night", "winter", "christmas"];

export interface SceneChoice {
  /** A V4 scene key, or (private profile) the key the profile's rule returned. */
  key: string;
  night: boolean;
  /** 0 = new moon, 0.5 = full; null when no sun entity is configured (the drawn scene then shows a fixed disc). */
  moonPhase: number | null;
  /** The season the drawn scene dresses for (christmas_day and christmas_night: warm lights, a tree, frost). */
  season: "christmas" | null;
}

/** The YAML scene with the profile's media underneath: a `scene.pack` or `scene.media` in the YAML always wins over the profile. */
export function effectiveScene(scene: SceneConfig, profile: SceneProfile): SceneConfig {
  if (profile.media && !scene.pack && !scene.media) return { ...scene, media: profile.media };
  return scene;
}

/** The profile's plate rule inside a guard: an error or a malformed key uses the generic rule (the picture is decoration only). */
function pickKey(profile: SceneProfile, input: ProfileSelectInput): string {
  if (profile.select) {
    try {
      const k = profile.select(input);
      if (typeof k === "string" && SCENE_KEY_RE.test(k)) return k;
    } catch {
      /* fall through to the generic rule */
    }
  }
  return genericSelect(input);
}

export function chooseScene(states: StatesLike, scene: SceneConfig, nowMs: number, timeZone: string | undefined, profile: SceneProfile = GENERIC_PROFILE): SceneChoice {
  const p = localParts(nowMs, timeZone);
  const sun = scene.sun ? states[scene.sun] : undefined;
  const sunState = scene.sun ? stateText(states, scene.sun) : null;
  const elevation = typeof sun?.attributes?.elevation === "number" ? (sun.attributes.elevation as number) : null;
  const rising = typeof sun?.attributes?.rising === "boolean" ? (sun.attributes.rising as boolean) : null;
  const weather = scene.weather ? stateText(states, scene.weather) ?? undefined : undefined;
  const input: ProfileSelectInput = {
    month: p.mo,
    day: p.d,
    sunUp: sunState === "above_horizon" ? true : sunState === "below_horizon" ? false : null,
    elevation,
    rising,
    weather,
    hour: p.h,
  };
  const media = effectiveScene(scene, profile).media;
  const forced = scene.force && ((SCENE_KEYS as string[]).includes(scene.force) || (media && scene.force in media)) ? scene.force : null;
  const key = forced ?? pickKey(profile, input);
  let night = nightOf(key, input);
  if (profile.night && !isV4Key(key)) {
    try {
      night = !!profile.night(key);
    } catch {
      /* the sun decides */
    }
  }
  return { key, night, moonPhase: scene.sun ? moonPhase(nowMs) : null, season: seasonOf(key) };
}

const NEW_MOON_REF_MS = Date.UTC(2000, 0, 6, 18, 14);
const SYNODIC_DAYS = 29.530588853;
/** Moon phase from the date alone (a mean synodic month: good to about a day): 0 = new, 0.5 = full. */
export function moonPhase(ms: number): number {
  const days = (ms - NEW_MOON_REF_MS) / 86400000;
  const f = (days / SYNODIC_DAYS) % 1;
  return f < 0 ? f + 1 : f;
}

export type PlateRef = { kind: "pack"; url: string; key: string } | { kind: "media"; id: string; key: string };

const isRooted = (s: string): boolean => s.startsWith("/") || /^[a-z]+:/i.test(s);

/** The plate for a scene key, or null when no plate is configured (the drawn scene is used). */
export function plateRef(key: string, scene: SceneConfig): PlateRef | null {
  const family: PlateFamily | undefined = isV4Key(key) ? FAMILY_OF[key] : undefined;
  if (scene.media) {
    const id = scene.media[key] ?? (family ? scene.media[family] : undefined);
    if (id) return { kind: "media", id, key };
    // media configured but nothing for this scene: fall through to the pack if there is one
  }
  if (scene.pack) {
    const file = scene.plates?.[key] ?? (family ? scene.plates?.[family] : undefined) ?? (isV4Key(key) ? SCENE_FILES[key] : undefined);
    if (!file) return null;
    const base = scene.pack.endsWith("/") ? scene.pack : `${scene.pack}/`;
    return { kind: "pack", url: isRooted(file) ? file : base + file, key };
  }
  return null;
}
