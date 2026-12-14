// Formatting only: nothing here estimates or invents a value. A value that is not a finite number prints nothing (the caller
// decides what to say: "--" with a reason, never 0). British English, 24 hour clock, kW to one decimal, watts below 1,000 W.

export interface PowerText {
  value: string;
  unit: "kW" | "W";
}

/** 1,400 W is "1.4 kW", 640 W is "640 W". The sign is dropped: the caller decides what the direction means. */
export function powerText(watts: number | null): PowerText | null {
  if (watts === null || !Number.isFinite(watts)) return null;
  const a = Math.abs(watts);
  if (Math.round(a) >= 1000) return { value: (a / 1000).toFixed(1), unit: "kW" };
  return { value: String(Math.round(a)), unit: "W" };
}

export function kwhText(kwh: number | null): string | null {
  if (kwh === null || !Number.isFinite(kwh)) return null;
  return kwh.toFixed(1);
}

/** Pence per kWh as "7.5p" (one decimal). */
export function penceText(p: number | null): string | null {
  if (p === null || !Number.isFinite(p)) return null;
  return `${p.toFixed(1)}p`;
}

export function pctText(p: number | null): string | null {
  if (p === null || !Number.isFinite(p)) return null;
  return String(Math.round(p));
}

export interface LocalParts {
  y: number;
  mo: number;
  d: number;
  h: number;
  mi: number;
  weekday: string;
  month: string;
}

export function localParts(ms: number, timeZone?: string): LocalParts {
  const f = new Intl.DateTimeFormat("en-GB", {
    timeZone,
    hour12: false,
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    weekday: "short",
  });
  const o: Record<string, string> = {};
  for (const p of f.formatToParts(new Date(ms))) o[p.type] = p.value;
  const mf = new Intl.DateTimeFormat("en-GB", { timeZone, month: "numeric" });
  const mo = Number(mf.format(new Date(ms)));
  return { y: Number(o.year), mo, d: Number(o.day), h: Number(o.hour) % 24, mi: Number(o.minute), weekday: o.weekday ?? "", month: o.month ?? "" };
}

export const hhmm = (p: LocalParts): string => `${String(p.h).padStart(2, "0")}:${String(p.mi).padStart(2, "0")}`;
/** "Sun 13 Dec": built from the parts so ICU punctuation differences never matter. */
export const dateLabel = (p: LocalParts): string => `${p.weekday} ${p.d} ${p.month}`;

/** Parses a plain naive local text "YYYY-MM-DD HH:MM:SS" or an ISO timestamp with an offset; null when it is neither. */
export function parseStamp(text: string | null, timeZone?: string): number | null {
  if (text === null) return null;
  const t = text.trim();
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})$/.test(t)) {
    const ms = Date.parse(t);
    return Number.isFinite(ms) ? ms : null;
  }
  const m = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$/.exec(t);
  if (!m) return null;
  // Naive text is in the Home Assistant time zone: find the instant whose local parts equal it (two passes cover the offset).
  const [y, mo, d, h, mi, s] = [Number(m[1]), Number(m[2]), Number(m[3]), Number(m[4]), Number(m[5]), Number(m[6] ?? 0)];
  let guess = Date.UTC(y, mo - 1, d, h, mi, s);
  for (let i = 0; i < 2; i++) {
    const p = localParts(guess, timeZone);
    const asUtc = Date.UTC(p.y, p.mo - 1, p.d, p.h, p.mi, 0);
    const want = Date.UTC(y, mo - 1, d, h, mi, 0);
    guess += want - asUtc;
  }
  return guess;
}
