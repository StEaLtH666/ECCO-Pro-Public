// Honest figures (UI_SPEC 1.4 I8, 2.6, data map 2.3): every number on screen says what kind of number it is, and where there is no
// source the card says so at figure size and shows the reason. No number is ever invented, carried over or defaulted to 0.
//
// A Figure is DATA for the view (no markup): the numeral text `n`, the unit, the data-state of `.ecco-value`, the reason when there
// is no number, and a plain one-line `text` for tests, tooltips and aria-labels. The view prints `n` and `unit` in the
// `.ecco-metric__value` / `.ecco-value` markup of components.css (section 12 and 23) and the kind label in `.ecco-kind`.
//
//   kind        what a number is: Measured, Reported, Setting, Estimate, Forecast (plain small italic text, not a boxed badge)
//   known       a plain fact; no marker
//   estimate    a tilde and a dotted underline come from data-state="estimate"; the text says "about"
//   stale       grey, with the time of the last reading, only where the card holds that time
//   unknown     "--" (the source reports unknown)
//   unavailable "Not available" and the reason (the source is missing or unavailable)
import { MAX_TEXT, clean } from "./text.ts";

export type Kind = "measured" | "reported" | "setting" | "estimate" | "forecast";
export const KINDS: readonly Kind[] = ["measured", "reported", "setting", "estimate", "forecast"];
export const KIND_LABEL: Readonly<Record<Kind, string>> = {
  measured: "Measured",
  reported: "Reported",
  setting: "Setting",
  estimate: "Estimate",
  forecast: "Forecast",
};

export interface KindInfo {
  key: Kind;
  /** The word printed in the label row. */
  label: string;
  /** The data-state a `.ecco-value` of this kind carries: only an estimate is marked on the number itself. */
  valueState: "known" | "estimate";
}

/** The label and marker of a kind. An unknown key is a coding error and throws a RangeError. */
export function kind(k: Kind): KindInfo {
  if (!KINDS.includes(k)) throw new RangeError(`unknown kind: ${String(k)}`);
  return { key: k, label: KIND_LABEL[k], valueState: k === "estimate" ? "estimate" : "known" };
}

export type FigureState = "known" | "estimate" | "stale" | "unknown" | "unavailable";

export interface Figure {
  /** The numeral text: "3.0", "80", "03:22", "GBP 0.43"; or "--" or "Not available" when there is no number. */
  n: string;
  /** The unit, never part of `n`: "kW", "W", "%", "min" or "". */
  unit: string;
  state: FigureState;
  /** Why there is no number (empty when there is one). Plain ASCII, at most 200 characters. */
  reason: string;
  /** One plain line: "3.0 kW", "about 3.0 kW", "3.0 kW (last reading 12:04)", "Not available: no battery reading". */
  text: string;
  hasValue: boolean;
}

const DEFAULT_REASON = "no reading available";

function build(n: string, unit: string, state: FigureState, reason: string, text: string): Figure {
  return { n, unit, state, reason, text, hasValue: state === "known" || state === "estimate" || state === "stale" };
}

const join = (n: string, unit: string): string => (unit ? `${n} ${unit}` : n);

/** A known number with its unit. `n` must already be formatted; use fmtKw, fmtPct, fmtTime and the other formatters for real data. */
export function known(n: string, unit = ""): Figure {
  return build(n, unit, "known", "", join(n, unit));
}

export interface NotAvailableOptions {
  /** Print "--" (a small tile or a pin) instead of "Not available" (figure size). */
  dashes?: boolean;
  /** "unknown" when the source reports unknown, "unavailable" (default) when it is missing or unavailable. */
  state?: "unknown" | "unavailable";
}

/** There is no number. Says so, with its reason, and never prints a digit. */
export function notAvailable(reason: string, opts: NotAvailableOptions = {}): Figure {
  const why = clean(reason, MAX_TEXT - 20) || DEFAULT_REASON;
  const n = opts.dashes ? "--" : "Not available";
  return build(n, "", opts.state === "unknown" ? "unknown" : "unavailable", why, `${n}: ${why}`);
}

/** Mark a number as an estimate (tilde and dotted underline come from the state; the text says "about"). Nothing stays nothing. */
export function estimate(f: Figure): Figure {
  if (!f.hasValue) return f;
  return build(f.n, f.unit, "estimate", "", `about ${join(f.n, f.unit)}`);
}

/**
 * A reading that is out of date. With the time of the last reading (an HH:MM string the card holds) it stays on screen in grey with
 * that time; without it there is nothing honest to show, so it becomes "--" with the reason (data map 2.3: a stale reading never
 * drives an ETA, a progress bar or a green state, and no number is carried over without saying so).
 */
export function stale(f: Figure, lastReading: string | null | undefined): Figure {
  if (!f.hasValue) return f;
  const t = lastReading ? clean(lastReading, 40) : "";
  if (!t) return notAvailable("the reading is out of date", { dashes: true, state: "unknown" });
  return build(f.n, f.unit, "stale", "", `${join(f.n, f.unit)} (last reading ${t})`);
}

export interface FormatOptions {
  /** Reason printed when the value is null or not finite. */
  reason?: string;
  dashes?: boolean;
  state?: "unknown" | "unavailable";
}

const finite = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/**
 * Power from watts: "850 W" below 1,000 W, otherwise kW to one decimal ("6.4 kW"). The sign is kept as given (the house convention
 * is stated by the view's words: battery positive = discharging); pass `abs: true` to print a magnitude.
 */
export function fmtKw(watts: number | null | undefined, opts: FormatOptions & { abs?: boolean } = {}): Figure {
  if (!finite(watts)) return notAvailable(opts.reason ?? "no power reading", opts);
  const w = opts.abs ? Math.abs(watts) : watts;
  if (Math.round(Math.abs(w)) >= 1000) {
    const kw = (w / 1000).toFixed(1);
    return known(kw === "-0.0" ? "0.0" : kw, "kW");
  }
  const whole = Math.round(w);
  return known(String(Object.is(whole, -0) ? 0 : whole), "W");
}

/** A percentage with a space before the sign ("80 %"). Outside 0 to 100 (override with min and max) is a bad reading, not a number. */
export function fmtPct(p: number | null | undefined, opts: FormatOptions & { digits?: number; min?: number; max?: number } = {}): Figure {
  const lo = opts.min ?? 0;
  const hi = opts.max ?? 100;
  if (!finite(p)) return notAvailable(opts.reason ?? "no percentage reading", opts);
  if (p < lo || p > hi) return notAvailable(opts.reason ?? "the reading is out of range", opts);
  const d = opts.digits ?? 0;
  const s = p.toFixed(d);
  return known(s === "-0" || /^-0\.0+$/.test(s) ? s.slice(1) : s, "%");
}

/** A clock time "HH:MM" on the 24 hour clock in the given IANA zone (pass hass.config.time_zone: never the browser's). */
export function fmtTime(ms: number | null | undefined, timeZone: string, opts: FormatOptions = {}): Figure {
  if (!finite(ms)) return notAvailable(opts.reason ?? "no time available", opts);
  try {
    const f = new Intl.DateTimeFormat("en-GB", { timeZone, hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
    return known(f.format(new Date(ms)));
  } catch {
    return notAvailable("the time zone is not known", opts);
  }
}

/** "00:30 to 05:30" (a window). Either end missing makes the whole range not available. */
export function fmtRange(startMs: number | null | undefined, endMs: number | null | undefined, timeZone: string, opts: FormatOptions = {}): Figure {
  const a = fmtTime(startMs, timeZone, opts);
  const b = fmtTime(endMs, timeZone, opts);
  if (!a.hasValue || !b.hasValue) return !a.hasValue ? a : b;
  return known(`${a.n} to ${b.n}`);
}

/** A duration in whole minutes: "45 min", "1 h 30 min", "2 h". Negative or unreadable is not a duration. */
export function fmtDuration(minutes: number | null | undefined, opts: FormatOptions = {}): Figure {
  if (!finite(minutes) || minutes < 0) return notAvailable(opts.reason ?? "no duration available", opts);
  const total = Math.round(minutes);
  if (total < 60) return known(String(total), "min");
  const h = Math.floor(total / 60);
  const m = total % 60;
  return known(m === 0 ? `${h} h` : `${h} h ${m} min`);
}

/** Pounds with two decimals, written "GBP 0.43" (the product text is plain ASCII, so no pound sign). */
export function fmtPounds(pounds: number | null | undefined, opts: FormatOptions = {}): Figure {
  if (!finite(pounds) || pounds < 0) return notAvailable(opts.reason ?? "no price available", opts);
  return known(`GBP ${pounds.toFixed(2)}`);
}

/** Pence per kWh with two decimals and a trailing p ("12.34p"). */
export function fmtPence(pence: number | null | undefined, opts: FormatOptions = {}): Figure {
  if (!finite(pence) || pence < 0) return notAvailable(opts.reason ?? "no rate available", opts);
  return known(`${pence.toFixed(2)}p`);
}
