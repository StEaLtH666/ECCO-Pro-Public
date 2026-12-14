// Confidence (pure). ECCO Intelligence publishes confidence PER ITEM (HIGH, MEDIUM, LOW, INSUFFICIENT); there is no single overall
// figure (data map G8). Tomorrow's headline rests on three items, so the card shows the LOWEST of them and says so. Today carries no
// advice, so it is "Not rated". A level is never made up: if any of the three is not rated the whole is "Not rated".
import type { Level } from "./intel.ts";

export const LEVEL_ORDER: readonly Level[] = ["INSUFFICIENT", "LOW", "MEDIUM", "HIGH"];
/** Bars lit of five (0 = not rated). */
export const LEVEL_BARS: Readonly<Record<Level, number>> = { INSUFFICIENT: 1, LOW: 2, MEDIUM: 3, HIGH: 5 };
export const LEVEL_WORD: Readonly<Record<Level, string>> = { INSUFFICIENT: "Insufficient evidence", LOW: "Low", MEDIUM: "Medium", HIGH: "High" };

export interface ConfidencePart {
  /** Plain label of the item ("charge target", "solar", "overnight use"). */
  label: string;
  level: Level | null;
}

export interface ConfidenceView {
  level: Level | null;
  /** 0 to 5, for data-n of .ecco-conf. */
  n: number;
  /** "High", "Medium", "Low", "Insufficient evidence" or "Not rated". */
  word: string;
  /** The parts, for the caption: "charge target High, solar Medium, overnight use Medium". */
  parts: { label: string; word: string }[];
  rated: boolean;
}

export const NOT_RATED_WORD = "Not rated";

export function notRated(parts: readonly ConfidencePart[] = []): ConfidenceView {
  return { level: null, n: 0, word: NOT_RATED_WORD, parts: parts.map((p) => ({ label: p.label, word: p.level ? LEVEL_WORD[p.level] : "not rated" })), rated: false };
}

/** The lowest of the parts. Any part without a level makes the whole "Not rated" (a missing input is never read as high). */
export function lowestOf(parts: readonly ConfidencePart[]): ConfidenceView {
  if (parts.length === 0 || parts.some((p) => p.level === null)) return notRated(parts);
  let low: Level = "HIGH";
  for (const p of parts) if (LEVEL_ORDER.indexOf(p.level as Level) < LEVEL_ORDER.indexOf(low)) low = p.level as Level;
  return {
    level: low,
    n: LEVEL_BARS[low],
    word: LEVEL_WORD[low],
    parts: parts.map((p) => ({ label: p.label, word: LEVEL_WORD[p.level as Level] })),
    rated: true,
  };
}
