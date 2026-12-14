// The gauge model a hosted Gentle card hands to the shell (README, "Handshake with child cards"): the child dispatches
//   new CustomEvent("ecco-scene-gauge", { bubbles: true, composed: true, detail: GaugeModel | null })
// whenever its gauge changes. The shell trusts nothing in it: numbers are range-checked, text is cleaned to plain ASCII and bounded,
// and anything malformed counts as "no model" (the child then keeps drawing its own gauge, so a figure is never lost).

import type { GaugeModel } from "../view/gauge.ts";

export const GAUGE_EVENT = "ecco-scene-gauge";
/** The Charging card's own event name for the same model (UI3: the card publishes `ecco-gauge-model` with `levelPct`, `targetPct`, `predictedPct`, `caption`, `aria`). */
export const CARD_GAUGE_EVENT = "ecco-gauge-model";
/** Sent by the shell to a child right after it has attached it: "send your gauge model now" (a child may have sent it before it was in the tree). */
export const GAUGE_REQUEST_EVENT = "ecco-scene-gauge-request";
const MAX_TEXT = 200;

const text = (v: unknown): string | null => {
  if (typeof v !== "string") return null;
  const t = v.replace(/[^\x20-\x7e]/g, " ").replace(/\s+/g, " ").trim();
  return t.length > MAX_TEXT ? `${t.slice(0, MAX_TEXT - 3)}...` : t;
};
const pct = (v: unknown): number | null | undefined => {
  if (v === null) return null;
  if (typeof v === "number" && Number.isFinite(v) && v >= 0 && v <= 100) return v;
  return undefined; // invalid
};

/** Two models that would draw the same gauge: the shell re-renders only when the model really changed (a child may re-send it at any time). */
export function sameGauge(a: GaugeModel | null, b: GaugeModel | null): boolean {
  if (a === null || b === null) return a === b;
  return a.level === b.level && a.target === b.target && a.predicted === b.predicted && a.caption === b.caption && a.ariaLabel === b.ariaLabel;
}

export function parseGaugeModel(detail: unknown): GaugeModel | null {
  if (!detail || typeof detail !== "object") return null;
  const d = detail as Record<string, unknown>;
  const level = pct(d.level !== undefined ? d.level : d.levelPct);
  const target = pct(d.target !== undefined ? d.target : d.targetPct);
  const predicted = pct(d.predicted !== undefined ? d.predicted : d.predictedPct);
  const caption = text(d.caption);
  const aria = text(d.ariaLabel !== undefined ? d.ariaLabel : d.aria);
  if (level === undefined || target === undefined || predicted === undefined || caption === null || aria === null) return null;
  return { level, target, predicted, caption, ariaLabel: aria };
}
