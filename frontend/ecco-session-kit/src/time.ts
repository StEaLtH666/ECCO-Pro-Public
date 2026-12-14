// Time helpers of the session kit (pure). The firmware and the Home Assistant helpers publish a plain local time "YYYY-MM-DD HH:MM:SS" with
// no zone. The Energy Actions card reads it in the BROWSER's zone (utils/time.ts parseLocalTimestamp); the dashboards must read it in the
// Home Assistant zone (data map 2.3), so every function here takes the zone as a parameter. With no zone given, `parseNaive` is exactly the
// legacy parse, so a card that passes none behaves as the Energy Actions card does.
import { parseLocalTimestamp } from "../../ecco-energy-actions-card/src/utils/time.ts";

const RE = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;
const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

interface Wall {
  y: number;
  mo: number;
  d: number;
  h: number;
  mi: number;
  s: number;
}

/** The wall clock of an instant in an IANA zone (numeric parts only, so no locale punctuation can leak in). null for a zone this runtime does not know. */
export function wallClock(ms: number, timeZone: string): Wall | null {
  if (typeof ms !== "number" || !Number.isFinite(ms)) return null;
  try {
    const f = new Intl.DateTimeFormat("en-GB", { timeZone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" });
    const p: Record<string, number> = {};
    for (const part of f.formatToParts(new Date(ms))) if (part.type !== "literal") p[part.type] = Number(part.value);
    const { year, month, day, hour, minute, second } = p;
    if ([year, month, day, hour, minute, second].some((v) => v === undefined || !Number.isFinite(v))) return null;
    return { y: year as number, mo: month as number, d: day as number, h: hour as number, mi: minute as number, s: second as number };
  } catch {
    return null;
  }
}

const asUtc = (w: Wall): number => Date.UTC(w.y, w.mo - 1, w.d, w.h, w.mi, w.s);

/**
 * "YYYY-MM-DD HH:MM:SS" as an instant. With a zone: the wall clock of that zone (the repeated autumn hour reads as its first pass, a known
 * limitation of the data). Without a zone: the legacy browser-local parse. null when the text is not that shape.
 */
export function parseNaive(text: string | undefined | null, timeZone?: string): number | null {
  if (typeof text !== "string") return null;
  if (!timeZone) {
    const d = parseLocalTimestamp(text);
    return d === null ? null : d.getTime();
  }
  const m = RE.exec(text.trim());
  if (!m) return null;
  const want: Wall = { y: Number(m[1]), mo: Number(m[2]), d: Number(m[3]), h: Number(m[4]), mi: Number(m[5]), s: Number(m[6]) };
  if (want.mo < 1 || want.mo > 12 || want.d < 1 || want.d > 31 || want.h > 23 || want.mi > 59 || want.s > 59) return null;
  const naive = asUtc(want);
  if (!Number.isFinite(naive)) return null;
  // The zone's offset a half day either side of the wall time brackets any clock change; the instants those offsets give that really read as this wall
  // time are the candidates. In the repeated autumn hour there are two (the FIRST pass is read, a known limitation of the data); in the skipped spring hour
  // there is none, and the offset from before the change is used (the time moves forward by the hour, never fails).
  const before = wallClock(naive - 12 * 3_600_000, timeZone);
  const after = wallClock(naive + 12 * 3_600_000, timeZone);
  if (before === null || after === null) return null;
  const o1 = asUtc(before) - (naive - 12 * 3_600_000);
  const o2 = asUtc(after) - (naive + 12 * 3_600_000);
  const reads = (t: number): boolean => {
    const w = wallClock(t, timeZone);
    return w !== null && asUtc(w) === naive;
  };
  const found = [naive - o1, naive - o2].filter(reads);
  return found.length ? Math.min(...found) : naive - o1;
}

const pad2 = (n: number): string => String(n).padStart(2, "0");

/** "13:00" on the 24 hour clock in the zone (or the browser's when none is given, as the legacy card). null when there is no instant. */
export function clockText(ms: number | null | undefined, timeZone?: string): string | null {
  if (typeof ms !== "number" || !Number.isFinite(ms)) return null;
  if (!timeZone) {
    const d = new Date(ms);
    return `${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
  }
  const w = wallClock(ms, timeZone);
  return w === null ? null : `${pad2(w.h)}:${pad2(w.mi)}`;
}

/** "Sun 13 Dec 12:00": plain ASCII, fixed English names, so the output never varies with the viewer's locale. */
export function dayClockText(ms: number | null | undefined, timeZone?: string): string | null {
  if (typeof ms !== "number" || !Number.isFinite(ms)) return null;
  let w: Wall | null;
  if (!timeZone) {
    const d = new Date(ms);
    w = { y: d.getFullYear(), mo: d.getMonth() + 1, d: d.getDate(), h: d.getHours(), mi: d.getMinutes(), s: 0 };
  } else w = wallClock(ms, timeZone);
  if (w === null) return null;
  const weekday = WEEKDAYS[new Date(Date.UTC(w.y, w.mo - 1, w.d)).getUTCDay()];
  return `${weekday} ${w.d} ${MONTHS[w.mo - 1]} ${pad2(w.h)}:${pad2(w.mi)}`;
}

/** Whole minutes between two instants, rounded to the minute, never negative; null when either is missing. */
export function minutesBetween(fromMs: number | null | undefined, toMs: number | null | undefined): number | null {
  if (typeof fromMs !== "number" || typeof toMs !== "number" || !Number.isFinite(fromMs) || !Number.isFinite(toMs)) return null;
  return Math.max(0, Math.round((toMs - fromMs) / 60000));
}
