// Shared types of the ECCO design package. Type-only: nothing here exists at run time.

/** One Home Assistant state object, as far as the design package reads it. */
export interface StateObject {
  state: string;
  attributes?: Record<string, unknown>;
}

/** `hass.states`: entity id to state object. The shape of `StatesLike` in ecco-energy-actions-card/src/plan/adapter.ts. */
export type States = Record<string, StateObject | undefined>;

/** Where a card is drawn: on the scene shell, in a dock on the scene, or on an ordinary flat surface (the default). */
export type Surface = "scene" | "dock" | "flat";

/** The two themes the tokens define. */
export type ThemeName = "dark" | "light";
