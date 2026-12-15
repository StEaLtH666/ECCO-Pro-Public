// Theme and look attributes (UI_SPEC 2.4, design system section 6). A card paints its OWN surface and its OWN text together, chosen
// by one attribute, never by Home Assistant's text variables (that mix is how the light render of the Energy Actions card became
// unreadable). This module only decides the attribute values and sets them on the card host; the stylesheets do the rest.
//
//   data-ecco-theme   "dark" | "light"     scene and dock surfaces are ALWAYS dark (the Real House card ignores the HA theme too);
//                                          flat surfaces follow cfg.theme (auto | light | dark), then hass.themes.darkMode
//   data-surface      "scene" | "dock" | "flat"
//   data-ecco-motion  "off" when cfg.motion is "off"; otherwise the attribute is removed (the OS preference still applies in CSS)
//
// `cfg.ecco_theme` is accepted as the older spelling of `cfg.theme`; `theme` wins when both are given.
import type { PerfLevel } from "./perf.ts";
import type { Surface, ThemeName } from "./types.ts";

export type { Surface, ThemeName } from "./types.ts";
export type ThemeChoice = "auto" | "light" | "dark";

export const SURFACES: readonly Surface[] = ["scene", "dock", "flat"];

/** The part of a Home Assistant `hass` object this module reads. */
export interface HassThemeLike {
  themes?: { darkMode?: boolean } | null;
}

/** The common card config keys (spec 3.0 item 4) this module reads. Unknown values are treated as the default, never as an error. */
export interface LookConfig {
  theme?: unknown;
  ecco_theme?: unknown;
  surface?: unknown;
  motion?: unknown;
}

/** The three attribute methods of a DOM element, so a test passes a plain object and nothing here needs a DOM. */
export interface AttrHost {
  getAttribute(name: string): string | null;
  setAttribute(name: string, value: string): void;
  removeAttribute(name: string): void;
}

/** scene | dock | flat; anything else (including undefined) is flat, the standalone default. */
export function normaliseSurface(v: unknown): Surface {
  return v === "scene" || v === "dock" ? v : "flat";
}

export function normaliseThemeChoice(v: unknown): ThemeChoice {
  return v === "light" || v === "dark" ? v : "auto";
}

/** The theme a card with this surface must wear. Scene and dock: always dark. Flat: config, then Home Assistant, then dark. */
export function resolveTheme(hass: HassThemeLike | null | undefined, cfg: LookConfig | null | undefined, surface?: unknown): ThemeName {
  const s = normaliseSurface(surface !== undefined ? surface : cfg?.surface);
  if (s !== "flat") return "dark";
  const choice = normaliseThemeChoice(cfg?.theme !== undefined ? cfg.theme : cfg?.ecco_theme);
  if (choice === "light" || choice === "dark") return choice;
  return hass?.themes?.darkMode === false ? "light" : "dark";
}

/** Set an attribute only when it differs (no mutation, no style recalculation on an unchanged push); null removes it. */
export function setAttr(host: AttrHost, name: string, value: string | null): void {
  if (value === null) {
    if (host.getAttribute(name) !== null) host.removeAttribute(name);
  } else if (host.getAttribute(name) !== value) host.setAttribute(name, value);
}

/**
 * Apply the look attributes to a card host and return the resolved theme. Cheap enough to call on every `hass` update: it writes only
 * what changed. `surface` is the card's own surface (the shell forces "dock" on its children); when omitted it is read from cfg.
 */
export function applyTheme(host: AttrHost, hass: HassThemeLike | null | undefined, cfg: LookConfig | null | undefined, surface?: unknown): ThemeName {
  const s = normaliseSurface(surface !== undefined ? surface : cfg?.surface);
  const theme = resolveTheme(hass, cfg, s);
  setAttr(host, "data-ecco-theme", theme);
  setAttr(host, "data-surface", s);
  setAttr(host, "data-ecco-motion", cfg?.motion === "off" ? "off" : null);
  return theme;
}

/** A shell or card at least this wide (CSS px) is drawn at wall density when `wall` is left on auto (UI_SPEC 3.1.5). */
export const WALL_MIN_WIDTH = 1600;

/** wall: true or false from the config wins; anything else is auto from the card's own width. */
export function resolveDensity(wall: unknown, widthPx: number | null | undefined): "wall" | "normal" {
  if (wall === true) return "wall";
  if (wall === false) return "normal";
  return typeof widthPx === "number" && Number.isFinite(widthPx) && widthPx >= WALL_MIN_WIDTH ? "wall" : "normal";
}

/** data-ecco-density="wall" or no attribute. Returns the resolved density. */
export function applyDensity(host: AttrHost, wall: unknown, widthPx: number | null | undefined): "wall" | "normal" {
  // A DOCK is owned by the scene shell: the shell sets (and removes) data-ecco-density on it from the SHELL's width. A dock is only about 520 px wide on a wall screen, so deciding from its
  // own width would clear the attribute the shell just set on every update (measured in the isolated Home Assistant, lane D2: at 1920 px the Tonight, Strategy, Exporting and Controls
  // docks all lost the wall density after their first update). An explicit `wall: true|false` in the dock's own config still wins.
  if (wall !== true && wall !== false && host.getAttribute("data-surface") === "dock") return host.getAttribute("data-ecco-density") === "wall" ? "wall" : "normal";
  const d = resolveDensity(wall, widthPx);
  setAttr(host, "data-ecco-density", d === "wall" ? "wall" : null);
  return d;
}

/** data-ecco-perf="low" or "full" (the resolved level of resolvePerf; the stylesheets react to "low" only). */
export function applyPerf(host: AttrHost, level: PerfLevel): void {
  setAttr(host, "data-ecco-perf", level === "low" ? "low" : "full");
}
