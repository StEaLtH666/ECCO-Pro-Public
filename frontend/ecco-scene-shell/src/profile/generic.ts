// The built-in generic profile: the V4 routing, the V4 scene rules (the Real House card's own selectScene) with the Christmas season
// by DATE, and the drawn garden. It needs no plate and carries no private data. Season rules live in ONE place: a profile's `select`.
//
// Christmas by date (owner decision D1, 19 Dec 2026): from 1 December to 3 January, whatever the weather, the scene is the
// Christmas day or night scene. Storm weather still wins: in the window a lightning or exceptional condition is handled by the
// ordinary rules (the pack's own storm rule), so the decoration is never drawn over a storm.

import { SCENE_KEYS, inChristmasWindow, selectScene, sceneIsNight, type SceneKey } from "../../../ecco-flow-3d-card/src/core/scenes.ts";
import { PROFILE_VERSION, type ProfileSelectInput, type SceneProfile } from "./types.ts";

/** Conditions that suppress the Christmas scene inside the window. */
export const STORM_CONDITIONS: readonly string[] = ["lightning", "lightning-rainy", "exceptional"];

export const isStorm = (weather: string | undefined): boolean => STORM_CONDITIONS.includes((weather ?? "").toLowerCase());

/** The generic plate rule. Returns one of the V4 scene keys. */
export function genericSelect(i: ProfileSelectInput): SceneKey {
  if (inChristmasWindow(i.month, i.day) && isStorm(i.weather)) return selectScene({ ...i, month: 6, day: 15 });
  return selectScene(i);
}

export const isV4Key = (key: string): key is SceneKey => (SCENE_KEYS as string[]).includes(key);

/** Night for a V4 key, or from the sun for any other key (a private profile that names no `night` function). */
export function nightOf(key: string, i: ProfileSelectInput): boolean {
  if (isV4Key(key)) return sceneIsNight(key);
  if (i.sunUp !== null) return !i.sunUp;
  return i.hour < 7 || i.hour >= 19;
}

/** The season a scene key stands for: the drawn scene dresses for Christmas when the key names it. */
export function seasonOf(key: string): "christmas" | null {
  return key.startsWith("christmas") ? "christmas" : null;
}

export const GENERIC_PROFILE: SceneProfile = Object.freeze({
  version: PROFILE_VERSION,
  name: "generic",
  select: genericSelect,
}) as SceneProfile;
