// The scene profile contract (L2-C1). A profile is the part of the scene that belongs to ONE house: its plate routing numbers, the
// media ids of its plates, the rule that picks a plate, and (optionally) the regions its focus views are about. The shell ships the
// GENERIC profile (the V4 routing, the V4 rules, the drawn garden). A private profile is a small ES module kept OUTSIDE this
// repository that registers itself beside the shell (see registry.ts); it is validated here and, when it is missing or invalid,
// the generic profile is used. Nothing in this folder knows a private plate name, media id or number.

import type { PowerRouteKey, RoutingOverride } from "../../../ecco-flow-3d-card/src/scene/routing-v4.ts";
import type { PlateRegion } from "../model/geometry.ts";
import type { ShellFocus } from "../config.ts";

export const PROFILE_VERSION = 1;

/** What a plate rule sees: the local date and hour (Home Assistant time zone), the sun and the weather condition. */
export interface ProfileSelectInput {
  /** Local date: month 1 to 12, day 1 to 31. */
  month: number;
  day: number;
  /** Sun above the horizon; null when no sun entity is configured. */
  sunUp: boolean | null;
  elevation: number | null;
  rising: boolean | null;
  /** The weather condition text (for example "sunny", "snowy"); undefined when no weather entity is configured. */
  weather: string | undefined;
  /** Local hour 0 to 23 (used only without a sun entity). */
  hour: number;
}

/** A scene key a profile may return: lower case, digits, underscore. The shell never shows it; it keys the media map. */
export const SCENE_KEY_RE = /^[a-z][a-z0-9_]{0,40}$/;
export const PROFILE_NAME_RE = /^[a-z][a-z0-9_-]{0,31}$/;

export interface SceneProfile {
  /** Contract version: must be PROFILE_VERSION. */
  version: number;
  /** Registered name (also the registry key). `generic` is reserved for the built-in profile. */
  name: string;
  /** `scene.profile: auto` picks the registered profile that names itself the default. */
  isDefault?: boolean;
  /** Replaces the V4 routing numbers (anchors, power routes, buried stretches, card placements). YAML `scene.routing` still wins over it. */
  routing?: RoutingOverride;
  /** Media-source ids by scene key or plate family. Used only when the YAML names no `scene.pack` and no `scene.media`. */
  media?: Record<string, string>;
  /** The plate rule: inputs in, a scene key out. Called inside a guard: an error, or a key that does not fit SCENE_KEY_RE, uses the generic rule instead. */
  select?: (input: ProfileSelectInput) => string;
  /** True when the scene for this key is a night scene (the drawn scene then draws stars and a moon). Absent: the sun decides. */
  night?: (key: string) => boolean;
  /** The region of the plate each focus view is about (plate px). A missing focus uses the generic region computed from the anchors. */
  focus?: Partial<Record<Exclude<ShellFocus, "full">, PlateRegion>>;
  /** Power routes the house does not have (for example `solarGarage` for a one-array house): not drawn. */
  hide?: PowerRouteKey[];
}

export type ProfileSource = "generic" | "private";

/** The result of choosing the profile of one view. `note` is for the optional diagnostics line only; it is never an error on screen. */
export interface ProfileResolution {
  profile: SceneProfile;
  source: ProfileSource;
  note: ProfileNote | null;
}

export type ProfileNote = "forced-generic" | "no-private-profile" | "named-missing" | "named-invalid";
