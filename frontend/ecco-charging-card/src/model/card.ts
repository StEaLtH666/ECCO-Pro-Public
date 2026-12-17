// The whole model of the card in one call (pure): the entity ids, the inputs, the strip's floor, the hero, the controls.
// `buildCardModel` is what the card renders from and what the tests drive; it takes the clock and the time zone as arguments.
import type { GentleVM } from "../../../ecco-energy-actions-card/src/plan/gentleAuto.ts";
import type { CardConfig } from "../config.ts";
import { changeTargetModel, gentleSettingsVM, skipModel } from "./controls.ts";
import type { ChangeTargetModel, SkipModel } from "./controls.ts";
import { buildHero } from "./gentleHero.ts";
import type { HeroModel } from "./gentleHero.ts";
import { resolveGentleIds } from "./ids.ts";
import type { GentleIds } from "./ids.ts";
import { readGentleInputs } from "./inputs.ts";
import type { GentleInputs, StatesLike } from "./inputs.ts";
import { stripStatus } from "./stripFloor.ts";
import type { StripStatus } from "./stripFloor.ts";

export interface CardModel {
  ids: GentleIds;
  inputs: GentleInputs;
  strip: StripStatus;
  hero: HeroModel;
  skip: SkipModel;
  change: ChangeTargetModel;
  /** The Gentle settings block (mode, manual current, target, finish time, the package sentence), or null when the package is not installed. */
  settings: GentleVM | null;
}

export function buildCardModel(cfg: CardConfig, states: StatesLike, nowMs: number, tz: string): CardModel {
  const ids = resolveGentleIds(cfg.device, cfg.gentle);
  const inputs = readGentleInputs(ids, cfg.device, states, nowMs, tz);
  const strip = stripStatus(ids, states, nowMs, tz);
  const hero = buildHero(inputs, strip);
  const settings = gentleSettingsVM(states);
  return {
    ids,
    inputs,
    strip,
    hero,
    skip: skipModel(hero.state, states, cfg.plan, nowMs, tz),
    change: changeTargetModel(hero.src, settings),
    settings,
  };
}
