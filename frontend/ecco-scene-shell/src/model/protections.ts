// The protections row: the single home of the four protections (UI_SPEC 5.4), each sentence written ONCE per view.
//   Overview and Charge and export: dongle, ceiling, timer      Gentle: dongle, timer, reserve (the import meter carries the ceiling)
//   Intelligence and Power flow: none.
// Wording rules (owner decision J and the review): the dongle "stops grid charging by itself" and "keeps its own limits running";
// nothing here says a protection still works if the dongle itself fails, or that export termination is guaranteed, and the reserve is
// a planning limit, never an emergency reserve. A condition that cannot be checked says so, it is never silence.

import { stateNumber, stateText, type StatesLike } from "../../../ecco-energy-actions-card/src/plan/adapter.ts";
import type { ProtectionsConfig, ShellMode } from "../config.ts";
import { COPY, fill } from "../copy.ts";
import { powerText } from "./format.ts";
import type { NodeReadings } from "./nodes.ts";

export type ProtectionKey = "dongle" | "ceiling" | "timer" | "reserve";
export type ProtectionTone = "ok" | "import" | "warn" | "info";

export interface ProtectionItem {
  key: ProtectionKey;
  tone: ProtectionTone;
  icon: "shieldcheck" | "bolt" | "clock" | "gauge";
  /** Bold lead-in and the rest of the sentence(s); drawn as <b>title</b> text. */
  title: string;
  text: string;
}

export const PROTECTIONS_BY_MODE: Record<ShellMode, readonly ProtectionKey[]> = {
  home: ["dongle", "ceiling", "timer"],
  gentle: ["dongle", "timer", "reserve"],
  masters: ["dongle", "ceiling", "timer"],
  strategy: [],
  history: [],
};

export interface ProtectionInputs {
  states: StatesLike;
  config: ProtectionsConfig;
  readings: NodeReadings;
  deadmanId: string | undefined;
}

function ceilingItem(i: ProtectionInputs): ProtectionItem {
  const P = COPY.protections.ceiling;
  const trustId = i.config.import_trusted;
  const trusted = trustId ? stateText(i.states, trustId) === "on" : null;
  // No trust flag configured: the always-true statement stands alone and no live figure is shown.
  // Flag off, or on with no readable import: "not trusted". Exporting reads as "imports 0 W" (the meter is negative).
  let text = "";
  if (trusted === false) text = P.untrusted;
  else if (trusted === true) {
    const imp = i.readings.gridW === null ? null : powerText(Math.max(0, i.readings.gridW));
    text = imp ? fill(P.live, { amount: `${imp.value} ${imp.unit}` }) : P.untrusted;
  }
  return { key: "ceiling", tone: "import", icon: "bolt", title: P.title, text };
}

function timerItem(i: ProtectionInputs): ProtectionItem {
  const P = COPY.protections.timer;
  const armed = i.deadmanId ? stateText(i.states, i.deadmanId) : null;
  const tail = armed === "on" ? P.armed : armed === "off" ? P.notArmed : P.cannotCheck;
  return { key: "timer", tone: "warn", icon: "clock", title: P.title, text: `${P.text} ${tail}` };
}

function reserveItem(i: ProtectionInputs): ProtectionItem {
  const P = COPY.protections.reserve;
  const pct = stateNumber(i.states, i.config.reserve);
  const ok = pct !== null && pct >= 0 && pct <= 100;
  return { key: "reserve", tone: "info", icon: "gauge", title: ok ? fill(P.titleWithValue, { pct: Math.round(pct) }) : P.titleNoValue, text: P.text };
}

export function buildProtections(mode: ShellMode, i: ProtectionInputs): ProtectionItem[] {
  return PROTECTIONS_BY_MODE[mode].map((k): ProtectionItem => {
    switch (k) {
      case "dongle":
        return { key: "dongle", tone: "ok", icon: "shieldcheck", title: COPY.protections.dongle.title, text: COPY.protections.dongle.text };
      case "ceiling":
        return ceilingItem(i);
      case "timer":
        return timerItem(i);
      case "reserve":
        return reserveItem(i);
    }
  });
}
