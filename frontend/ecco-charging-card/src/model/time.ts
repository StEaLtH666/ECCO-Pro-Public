// Time helpers for the Charging card (pure; the time zone is ALWAYS passed in: hass.config.time_zone, never the browser's).
//
// Three kinds of time text exist in the data (data map 2.3):
//   * ISO timestamps with an offset (sensor.ecco_gentle_window_*, the intent finish): an absolute instant, parsed with Date.parse;
//   * naive local text "YYYY-MM-DD HH:MM:SS" (the dongle's ends_at, last_telemetry_update): wall time in the Home Assistant zone;
//   * epoch seconds (auto_inputs fields 4 and 5).
// The repeated autumn hour reads as its first pass (documented limitation).
//
// Formatting is `Intl` with hourCycle h23 in the given zone. Seconds are dropped by truncation (as strftime does), never rounded up.

const formatters = new Map<string, Intl.DateTimeFormat>();

function partsFormatter(tz: string): Intl.DateTimeFormat {
  let f = formatters.get(tz);
  if (!f) {
    f = new Intl.DateTimeFormat("en-GB", {
      timeZone: tz,
      hourCycle: "h23",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      weekday: "short",
    });
    formatters.set(tz, f);
  }
  return f;
}

export interface ZonedParts {
  y: number;
  mo: number;
  d: number;
  h: number;
  mi: number;
  s: number;
  wd: string;
}

/** The wall-clock parts of an instant in a zone. Throws a RangeError for an unknown zone (the card reports it as a configuration fault). */
export function zonedParts(ms: number, tz: string): ZonedParts {
  const o: Record<string, string> = {};
  for (const p of partsFormatter(tz).formatToParts(new Date(ms))) o[p.type] = p.value;
  return { y: +(o.year ?? 0), mo: +(o.month ?? 0), d: +(o.day ?? 0), h: +(o.hour ?? 0) % 24, mi: +(o.minute ?? 0), s: +(o.second ?? 0), wd: o.weekday ?? "" };
}

/** True when the zone name is one Intl knows. */
export function isKnownZone(tz: unknown): tz is string {
  if (typeof tz !== "string" || tz === "") return false;
  try {
    partsFormatter(tz).format(0);
    return true;
  } catch {
    return false;
  }
}

/** Offset of the zone from UTC at an instant, in ms (east positive): the wall time read as UTC minus the instant, whole seconds. */
export function tzOffsetMs(ms: number, tz: string): number {
  const p = zonedParts(ms, tz);
  const wallAsUtc = Date.UTC(p.y, p.mo - 1, p.d, p.h, p.mi, p.s);
  return wallAsUtc - Math.floor(ms / 1000) * 1000;
}

/** Offset minutes WEST of UTC (what Date.getTimezoneOffset returns), for the plan core's clock context. */
export const offsetWestMin = (ms: number, tz: string): number => 0 - tzOffsetMs(ms, tz) / 60000;

/** The instant at which a zone's wall clock reads y-mo-d h:mi:s. Two passes settle a clock change; an hour that does not exist reads as the hour after. */
export function zonedWallToEpoch(y: number, mo: number, d: number, h: number, mi: number, s: number, tz: string): number {
  const guess = Date.UTC(y, mo - 1, d, h, mi, s);
  let ms = guess - tzOffsetMs(guess, tz);
  const off2 = tzOffsetMs(ms, tz);
  if (guess - off2 !== ms) ms = guess - off2;
  return ms;
}

const LOCAL_RE = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})$/;

/** "YYYY-MM-DD HH:MM:SS" as local wall time in the zone, or null. */
export function parseHaLocal(text: string | null | undefined, tz: string): number | null {
  if (typeof text !== "string") return null;
  const m = LOCAL_RE.exec(text.trim());
  if (!m) return null;
  const [y, mo, d, h, mi, s] = m.slice(1).map(Number) as [number, number, number, number, number, number];
  if (mo < 1 || mo > 12 || d < 1 || d > 31 || h > 23 || mi > 59 || s > 59) return null;
  const ms = zonedWallToEpoch(y, mo, d, h, mi, s, tz);
  return Number.isFinite(ms) ? ms : null;
}

/** A stamp as either Home Assistant source may write it: the dongle's naive local text, or an ISO timestamp WITH an offset (a template or a recorder state). */
export function parseStamp(text: string | null | undefined, tz: string): number | null {
  return parseHaLocal(text, tz) ?? parseIso(text);
}

const ISO_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})$/;

/** An ISO timestamp WITH an offset (a naive one is refused: it would be read in the browser's zone), or null. */
export function parseIso(text: string | null | undefined): number | null {
  if (typeof text !== "string") return null;
  const t = text.trim();
  if (!ISO_RE.test(t)) return null;
  const ms = Date.parse(t);
  return Number.isFinite(ms) ? ms : null;
}

const two = (n: number): string => String(n).padStart(2, "0");

/** "HH:MM", 24 hour clock, in the zone. */
export function hm(ms: number, tz: string): string {
  const p = zonedParts(ms, tz);
  return `${two(p.h)}:${two(p.mi)}`;
}

/** Minute of the zone's day (0 to 1439). */
export function minuteOfDay(ms: number, tz: string): number {
  const p = zonedParts(ms, tz);
  return p.h * 60 + p.mi;
}

/** The instant of the next (or current) occurrence of a wall-clock minute of day on or after `fromMs`'s date: today when `dayOffset` is 0. */
export function wallMinuteOnDay(fromMs: number, minute: number, dayOffset: number, tz: string): number {
  const p = zonedParts(fromMs, tz);
  const base = Date.UTC(p.y, p.mo - 1, p.d + dayOffset + Math.floor(minute / 1440));
  const dt = new Date(base);
  const m = ((minute % 1440) + 1440) % 1440;
  return zonedWallToEpoch(dt.getUTCFullYear(), dt.getUTCMonth() + 1, dt.getUTCDate(), Math.floor(m / 60), m % 60, 0, tz);
}

/** Python's round(): halves go to the even neighbour (the package's `round(0)` filter), so a figure equals the package sentence exactly. */
export function pyRound(x: number): number {
  if (!Number.isFinite(x)) return x;
  const f = Math.floor(x);
  const diff = x - f;
  if (diff < 0.5) return f;
  if (diff > 0.5) return f + 1;
  return f % 2 === 0 ? f : f + 1;
}
