// Hosting the feature cards (UI_SPEC 3.1.3). The shell creates each child through Home Assistant's own helper,
// (await window.loadCardHelpers()).createCardElement({ ...entry, surface: "dock", theme: "dark" }), appends the element inside its
// own template and only ever sets `element.hass` afterwards (never rebuilding the child). It never touches a child's shadow root.
//
// Rules, all covered by test/childHost.test.ts against a faithful stand-in of loadCardHelpers (HA's real helper cannot run offline;
// the F1 gate of UI_SPEC 8.2 proves it in the real frontend):
//   - a custom tag that is not registered yet is waited for (3 s) before anything is created, so Home Assistant's own red error
//     card never appears in the scene; a tag that never registers gives the PLACEHOLDER dock ("This card is not installed: <tag>"),
//     never a blank, and it is picked up when the tag registers later;
//   - without loadCardHelpers (an older frontend) the fallback is customElements.whenDefined(tag) with a 3 s timeout, then
//     document.createElement + setConfig;
//   - if the helper hands back an error card, or throws, the placeholder says the card could not be built;
//   - one failing child never breaks the others or the shell (R12: scene work is decoration, controls and safety text stay).

import { tagOfDock, type DockEntry } from "../config.ts";

export const REGISTER_WAIT_MS = 3000;
/** Home Assistant's own error card tag: a child that comes back as this is treated as not built. */
export const ERROR_CARD_TAGS: readonly string[] = ["hui-error-card"];

export interface HostedElement {
  localName?: string;
  hass?: unknown;
  setConfig?(config: unknown): void;
  setAttribute?(name: string, value: string): void;
  removeAttribute?(name: string): void;
  getAttribute?(name: string): string | null;
  hasAttribute?(name: string): boolean;
}

export interface CardHelpers {
  createCardElement(config: Record<string, unknown>): HostedElement | Promise<HostedElement>;
}

export interface HostEnv {
  loadCardHelpers?: () => Promise<CardHelpers>;
  isDefined(tag: string): boolean;
  whenDefined(tag: string): Promise<unknown>;
  createElement(tag: string): HostedElement;
  /** Resolves "timeout" after `ms` (injected so tests do not wait). */
  delay(ms: number): Promise<"timeout">;
}

export type ChildResult =
  | { kind: "element"; element: HostedElement; via: "helpers" | "fallback"; tag: string }
  | { kind: "placeholder"; tag: string; reason: "not-installed" | "not-built" };

export interface SharedChildState {
  perf: "low" | "full" | "auto";
  motion: "auto" | "off";
}

/**
 * Home Assistant's own card options belong to its hui-card wrapper, which createCardElement does NOT create: a hosted child never gets them applied (a `visibility` rule is ignored, `card_mod`
 * and `grid_options` do nothing), and a child with a strict configuration (ecco-strategy-card: "card_mod is not a known option") refuses the whole entry, so its dock becomes a placeholder.
 * They are therefore not forwarded: put them on the shell card itself, which Home Assistant does wrap. (Found in the isolated Home Assistant run, lane D2, 14 Dec 2026.)
 */
export const HUI_CARD_OPTIONS: readonly string[] = ["visibility", "grid_options", "layout_options", "view_layout", "card_mod"];

/** What the child is created with: its own entry (without the options above), forced onto the dock surface in the dark theme (UI_SPEC 2.4). */
export function childConfig(entry: DockEntry, shared: SharedChildState): Record<string, unknown> {
  const own: Record<string, unknown> = { ...entry };
  for (const k of HUI_CARD_OPTIONS) delete own[k];
  return { ...own, surface: "dock", theme: "dark", perf: shared.perf, motion: shared.motion };
}

/** A stable key of an entry: a changed entry rebuilds that child, nothing else does. */
export function entryKey(entry: DockEntry): string {
  const sort = (v: unknown): unknown => (Array.isArray(v) ? v.map(sort) : v && typeof v === "object" ? Object.fromEntries(Object.entries(v as Record<string, unknown>).sort(([a], [b]) => (a < b ? -1 : 1)).map(([k, x]) => [k, sort(x)])) : v);
  return JSON.stringify(sort(entry));
}

const isCustom = (entry: DockEntry): boolean => entry.type.startsWith("custom:");

export async function createChild(entry: DockEntry, env: HostEnv, shared: SharedChildState): Promise<ChildResult> {
  const tag = tagOfDock(entry);
  const config = childConfig(entry, shared);
  try {
    if (isCustom(entry) && !env.isDefined(tag)) {
      await Promise.race([env.whenDefined(tag).then(() => "defined" as const), env.delay(REGISTER_WAIT_MS)]);
      if (!env.isDefined(tag)) return { kind: "placeholder", tag, reason: "not-installed" };
    }
    if (env.loadCardHelpers) {
      const helpers = await env.loadCardHelpers();
      const el = await helpers.createCardElement(config);
      if (!el || (el.localName && ERROR_CARD_TAGS.includes(el.localName))) return { kind: "placeholder", tag, reason: "not-built" };
      return { kind: "element", element: el, via: "helpers", tag };
    }
    const el = env.createElement(tag);
    el.setConfig?.(config);
    return { kind: "element", element: el, via: "fallback", tag };
  } catch {
    return { kind: "placeholder", tag, reason: "not-built" };
  }
}

/** Waits for a missing custom tag to register later (a bundle that loaded after the shell); resolves true when it does. */
export async function waitForRegistration(entry: DockEntry, env: HostEnv): Promise<boolean> {
  if (!isCustom(entry)) return false;
  const tag = tagOfDock(entry);
  if (env.isDefined(tag)) return true;
  await env.whenDefined(tag);
  return true;
}

/** Pushes the shell's hass into a child. One failing child never stops the others. */
export function pushHass(el: HostedElement, hass: unknown): boolean {
  try {
    el.hass = hass;
    return true;
  } catch {
    return false;
  }
}

export interface ChildAttrs {
  perf: "low" | "full";
  motion: "auto" | "off";
  density: "wall" | "normal";
  /** "on" while the shell draws the 270 degree gauge on the scene (the child then hides its own); absent otherwise. */
  sceneGauge: boolean;
}

/** The attribute handshake with every child (README): theme, perf, motion, density and the scene-gauge switch. */
export function applyChildAttrs(el: HostedElement, a: ChildAttrs): void {
  // Idempotent: an attribute that already has the value is not touched (a custom element's attributeChangedCallback fires on every
  // setAttribute, even with an unchanged value, and a child that re-emits its model from it would otherwise loop with the shell).
  const set = (n: string, v: string | null): void => {
    try {
      if (v === null) {
        if (el.hasAttribute ? el.hasAttribute(n) : true) el.removeAttribute?.(n);
      } else if (el.getAttribute?.(n) !== v) el.setAttribute?.(n, v);
    } catch {
      /* a child that rejects an attribute is not the shell's problem */
    }
  };
  set("data-ecco-theme", "dark");
  set("data-ecco-perf", a.perf);
  set("data-ecco-motion", a.motion === "off" ? "off" : null);
  set("data-ecco-density", a.density === "wall" ? "wall" : null);
  set("data-scene-gauge", a.sceneGauge ? "on" : null);
}

/** The browser environment of the shell. */
export function browserEnv(): HostEnv {
  const w = window as unknown as { loadCardHelpers?: () => Promise<CardHelpers> };
  return {
    loadCardHelpers: typeof w.loadCardHelpers === "function" ? () => w.loadCardHelpers!() : undefined,
    isDefined: (tag) => customElements.get(tag) !== undefined,
    whenDefined: (tag) => customElements.whenDefined(tag),
    createElement: (tag) => document.createElement(tag) as unknown as HostedElement,
    delay: (ms) => new Promise((r) => setTimeout(() => r("timeout"), ms)),
  };
}
