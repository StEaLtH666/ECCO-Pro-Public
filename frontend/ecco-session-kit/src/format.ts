// Text of numbers for the kit's panels and decks (pure). Every number goes through the design package's honest formatters, so an unreadable
// value prints "--" and never a digit (UI_SPEC 1.4 I8).
import { fmtDuration, fmtKw, fmtPct } from "../../ecco-design/src/honest.ts";
import type { Figure } from "../../ecco-design/src/honest.ts";

/** "6.4 kW", "80 %", "1 h 30 min", or "--" when the figure has no value. */
export const fig = (f: Figure): string => (f.hasValue ? (f.unit ? `${f.n} ${f.unit}` : f.n) : "--");

export const kwText = (watts: number | null | undefined): string => fig(fmtKw(watts, { dashes: true }));
export const pctText = (p: number | null | undefined): string => fig(fmtPct(p, { dashes: true }));
export const durText = (minutes: number | null | undefined): string => fig(fmtDuration(minutes, { dashes: true }));

/** Fill `{name}` markers. A marker with no value stays visible as "--" rather than printing "undefined". */
export function fill(template: string, values: Record<string, string | null | undefined>): string {
  return template.replace(/\{([a-z]+)\}/g, (_m, k: string) => {
    const v = values[k];
    return v === null || v === undefined || v === "" ? "--" : v;
  });
}
