// Which scene to show and which plate file or media id belongs to it. Pure.
// The scene follows the date, sun.sun and the weather condition through the Real House card's own selectScene (core/scenes.ts).
// Plates (private build only) come from a local resource pack or from media-source ids. The owner's private build has five plates,
// so scene keys group into five FAMILIES; `scene.plates` and `scene.media` may be keyed by a scene key (wins) or by a family. No
// plate file name is written in this repository: without configuration the pack uses the public V4 pack names (SCENE_FILES).

import { SCENE_FILES, SCENE_KEYS, sceneIsNight, selectScene, type SceneKey } from "../../../ecco-flow-3d-card/src/core/scenes.ts";
import { stateText, type StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { SceneConfig } from "../config.ts";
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
  key: SceneKey;
  night: boolean;
  /** 0 = new moon, 0.5 = full; null when no sun entity is configured (the drawn scene then shows a fixed disc). */
  moonPhase: number | null;
}

export function chooseScene(states: StatesLike, scene: SceneConfig, nowMs: number, timeZone: string | undefined): SceneChoice {
  const p = localParts(nowMs, timeZone);
  const sun = scene.sun ? states[scene.sun] : undefined;
  const sunState = scene.sun ? stateText(states, scene.sun) : null;
  const elevation = typeof sun?.attributes?.elevation === "number" ? (sun.attributes.elevation as number) : null;
  const rising = typeof sun?.attributes?.rising === "boolean" ? (sun.attributes.rising as boolean) : null;
  const weather = scene.weather ? stateText(states, scene.weather) ?? undefined : undefined;
  const forced = scene.force && (SCENE_KEYS as string[]).includes(scene.force) ? (scene.force as SceneKey) : null;
  const key =
    forced ??
    selectScene({
      month: p.mo,
      day: p.d,
      sunUp: sunState === "above_horizon" ? true : sunState === "below_horizon" ? false : null,
      elevation,
      rising,
      weather,
      hour: p.h,
    });
  return { key, night: sceneIsNight(key), moonPhase: scene.sun ? moonPhase(nowMs) : null };
}

const NEW_MOON_REF_MS = Date.UTC(2000, 0, 6, 18, 14);
const SYNODIC_DAYS = 29.530588853;
/** Moon phase from the date alone (a mean synodic month: good to about a day): 0 = new, 0.5 = full. */
export function moonPhase(ms: number): number {
  const days = (ms - NEW_MOON_REF_MS) / 86400000;
  const f = (days / SYNODIC_DAYS) % 1;
  return f < 0 ? f + 1 : f;
}

export type PlateRef = { kind: "pack"; url: string; key: SceneKey } | { kind: "media"; id: string; key: SceneKey };

const isRooted = (s: string): boolean => s.startsWith("/") || /^[a-z]+:/i.test(s);

/** The plate for a scene key, or null when no plate is configured (the drawn scene is used). */
export function plateRef(key: SceneKey, scene: SceneConfig): PlateRef | null {
  const family = FAMILY_OF[key];
  if (scene.media) {
    const id = scene.media[key] ?? scene.media[family];
    if (id) return { kind: "media", id, key };
    // media configured but nothing for this scene: fall through to the pack if there is one
  }
  if (scene.pack) {
    const file = scene.plates?.[key] ?? scene.plates?.[family] ?? SCENE_FILES[key];
    const base = scene.pack.endsWith("/") ? scene.pack : `${scene.pack}/`;
    return { kind: "pack", url: isRooted(file) ? file : base + file, key };
  }
  return null;
}
