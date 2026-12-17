// Render gate (pure). Home Assistant hands every card a NEW `hass` object on any state change anywhere, so a card that re-renders on
// every `set hass()` rebuilds its DOM many times a second: the focused STOP GRID CHARGING button is destroyed, hover flickers, a tap
// whose pointerdown and pointerup straddle a rebuild loses its click (design system finding F4). The cure is the pattern of
// ecco-intelligence-card.js: keep the state OBJECTS of the configured entities and re-render only when one of them is a different
// object. Home Assistant replaces a state object whenever the state or any attribute changes, so identity is the change test and no
// attribute is serialised on a push.
import type { States } from "./types.ts";

/** One slot per configured id: the state object, or undefined when the entity is missing or the id is not configured. */
export function fingerprint(states: States | null | undefined, ids: readonly (string | null | undefined)[]): readonly unknown[] {
  return ids.map((id) => (id && states ? states[id] : undefined));
}

/** Equal when both exist, have the same length and every slot is the identical object (Object.is: two missing slots are equal). */
export function sameFingerprint(a: readonly unknown[] | null | undefined, b: readonly unknown[] | null | undefined): boolean {
  if (!a || !b || a.length !== b.length) return false;
  for (let i = 0; i < a.length; i += 1) if (!Object.is(a[i], b[i])) return false;
  return true;
}

/**
 * The gate a card owns. `update(states, extras)` returns true when the card must render: the first call, a changed state object of a
 * configured entity, or a changed `extras` value (anything else the view depends on: the resolved theme, the perf level, a config
 * revision). Everything else, including 100 pushes about unrelated entities, returns false.
 */
export class RenderGate {
  ids: readonly (string | null | undefined)[];
  last: readonly unknown[] | null = null;

  constructor(ids: readonly (string | null | undefined)[] = []) {
    this.ids = ids;
  }

  /** A new configuration: forget the last fingerprint so the next update renders. */
  setIds(ids: readonly (string | null | undefined)[]): void {
    this.ids = ids;
    this.last = null;
  }

  update(states: States | null | undefined, extras: readonly unknown[] = []): boolean {
    const now = [...fingerprint(states, this.ids), ...extras];
    if (sameFingerprint(this.last, now)) return false;
    this.last = now;
    return true;
  }

  reset(): void {
    this.last = null;
  }
}
