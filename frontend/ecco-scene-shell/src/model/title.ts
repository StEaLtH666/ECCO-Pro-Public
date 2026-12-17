// The title chip: the ECCO wordmark, the view's headline and a built subtitle "Sun 13 Dec, 02:10, clear night, 3 C".
// The subtitle is built from the clock (in the Home Assistant time zone) and the weather entity; a part that is not readable is
// left out, never invented.

import { stateText, type StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { SceneConfig, ShellMode } from "../config.ts";
import { COPY } from "../copy.ts";
import { dateLabel, hhmm, localParts } from "./format.ts";

export interface TitleVM {
  brand: { first: string; rest: string };
  headline: string;
  subtitle: string;
}

export function weatherWord(condition: string | null): string | null {
  if (condition === null) return null;
  return COPY.weather[condition.toLowerCase()] ?? null;
}

export function temperatureText(states: StatesLike, weatherId: string | undefined): string | null {
  if (!weatherId) return null;
  const attrs = states[weatherId]?.attributes;
  const t = attrs?.temperature;
  const unit = typeof attrs?.temperature_unit === "string" ? attrs.temperature_unit : "";
  if (typeof t !== "number" || !Number.isFinite(t) || /f/i.test(unit)) return null;
  return `${Math.round(t)} ${COPY.temperatureUnit}`;
}

export function buildTitle(mode: ShellMode, title: string | null, states: StatesLike, scene: SceneConfig, nowMs: number, timeZone: string | undefined): TitleVM {
  const p = localParts(nowMs, timeZone);
  const word = weatherWord(scene.weather ? stateText(states, scene.weather) : null);
  const temp = temperatureText(states, scene.weather);
  const subtitle = [dateLabel(p), hhmm(p), word, temp].filter((x): x is string => !!x).join(", ");
  return { brand: COPY.brand, headline: title ?? COPY.titles[mode], subtitle };
}
