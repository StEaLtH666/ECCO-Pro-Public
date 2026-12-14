// Local-time helpers (pure). Dates and clock times follow the Home Assistant time zone (hass.config.time_zone), never the browser's.
// The zoned-time functions are the ones of the Weather and Solar card's model (one implementation of "what day is it for the
// installation"); this module adds the few things the lanes need: a day number, minutes of the wall-clock day, and a clip of an
// event onto one day's 24 hour axis.
import { dateKey, fmtDayLabel, isValidTimeZone, nextDateKey, zonedParts } from "../../../ecco-weather-solar-card/src/model.ts";

export { fmtDayLabel, isValidTimeZone };

export const DAY_MIN = 1440;
const DATE_RE = /^(\d{4})-(\d{2})-(\d{2})$/;
const STAMP_RE = /^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?$/;

/** Calendar days since 1970-01-01 of a local date key "YYYY-MM-DD" (a pure calendar count: no time zone, no daylight saving). */
export function dayNumber(key: string): number | null {
  const m = DATE_RE.exec(key);
  if (!m) return null;
  return Math.floor(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])) / 86400000);
}

/** The local date key of an instant. */
export function localDateKey(ms: number, tz: string): string {
  return dateKey(ms, tz);
}

/** The local date key of the day after the one holding `ms`. */
export function tomorrowKey(ms: number, tz: string): string {
  return nextDateKey(dateKey(ms, tz), tz);
}

/** Minutes after local midnight (0 to 1439) of an instant, on the wall clock of the time zone. */
export function localMinute(ms: number, tz: string): number {
  const p = zonedParts(ms, tz);
  return p.hour * 60 + p.minute;
}

const two = (n: number): string => (n < 10 ? "0" : "") + n;

/** "HH:MM" of a minute of the day (0 to 1440; 1440 reads "24:00", used only for the end of an axis). */
export function hhmm(min: number): string {
  const m = Math.round(min);
  return `${two(Math.floor(m / 60))}:${two(m % 60)}`;
}

/** "HH:MM" of an instant on the local wall clock. */
export function fmtClock(ms: number, tz: string): string {
  return hhmm(localMinute(ms, tz));
}

/** A Home Assistant local text "YYYY-MM-DD HH:MM[:SS]" (also with a T) as its date key and minute of the day, or null. Never a Date. */
export function parseLocalStamp(text: string | null | undefined): { key: string; minute: number } | null {
  if (typeof text !== "string") return null;
  const m = STAMP_RE.exec(text.trim());
  if (!m) return null;
  const h = Number(m[2]);
  const mi = Number(m[3]);
  if (h > 23 || mi > 59 || dayNumber(m[1] as string) === null) return null;
  return { key: m[1] as string, minute: h * 60 + mi };
}

/** An absolute wall-clock minute: the day number times 1440 plus the minute of the day (for ordering and clipping, not for elapsed time). */
export function absMinute(key: string, minute: number): number | null {
  const d = dayNumber(key);
  return d === null ? null : d * DAY_MIN + minute;
}

export interface Clip {
  /** Minutes after the start of the day, 0 to 1440. */
  from: number;
  to: number;
  /** The event began before this day (it carries over from the previous day). */
  fromBefore: boolean;
  /** The event ends after this day. */
  toAfter: boolean;
}

/** The part of the event [startAbs, startAbs + lengthMin) that falls on the day with this number, or null when none does. */
export function clipToDay(startAbs: number, lengthMin: number, dn: number): Clip | null {
  if (!(lengthMin > 0)) return null;
  const d0 = dn * DAY_MIN;
  const d1 = d0 + DAY_MIN;
  const a = Math.max(startAbs, d0);
  const b = Math.min(startAbs + lengthMin, d1);
  if (!(b > a)) return null;
  return { from: a - d0, to: b - d0, fromBefore: startAbs < d0, toAfter: startAbs + lengthMin > d1 };
}

/** A position on the 24 hour axis in percent (0 to 100). */
export const pct = (min: number): number => Math.max(0, Math.min(100, (min / DAY_MIN) * 100));

/** A weekday and date label such as "Sun 13 Dec". */
export function dayLabel(key: string): string {
  return fmtDayLabel(key);
}

/** The local date key and minute of the day of an instant. */
export function localStamp(ms: number, tz: string): { key: string; minute: number } {
  return { key: dateKey(ms, tz), minute: localMinute(ms, tz) };
}
