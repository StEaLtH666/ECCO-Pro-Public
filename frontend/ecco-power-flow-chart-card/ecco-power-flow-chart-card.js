/*
 * ECCO Power Flow chart card: the ONE Power Flow chart definition of the ECCO dashboards.
 *
 * Six periods (Today, Yesterday, This week, This month, This year, Last year) with previous / next navigation. Day views
 * draw the power series (Solar, House, Battery, Grid) and the battery SOC from the recorder history; when the recorder
 * no longer holds a day in full, the hourly long-term statistics (mean) are drawn instead and the card says so. The long
 * periods draw the ENERGY of each day or month, read from the long-term statistics of the energy counters
 * (state_class total_increasing, statistic "change"), with the totals of the whole period beneath the chart.
 *
 * One dependency-free ES module: no build step, no npm packages, no CDN, no web fonts, no images, no third-party chart
 * library. Home Assistant loads it as a JavaScript module resource; the node tests in ./test import the same file, so the
 * pure core is EXPORTED. Its one import-time side effect registers the custom element (guarded) and the picker entry.
 *
 * READ-ONLY. This card has NO control of the house: no service call, no button press, no write of any kind. Its only
 * calls are two read-only websocket queries through hass.callWS: history/history_during_period and
 * recorder/statistics_during_period. Switching period, paging and toggling a series in the legend are local view state:
 * nothing is stored (no browser storage, no cookie, no URL state).
 *
 * Every entity id comes from the card configuration. No id is spelled in this file.
 *
 * Layout: 1 constants and configuration; 2 time and periods; 3 parsing and series; 4 scales and geometry; 5 renderers
 * (pure strings); 6 loading; 7 the custom element.
 */

// ===========================================================================
// 1. constants and configuration
// ===========================================================================
export const TAG = 'ecco-power-flow-chart-card';
export const VERSION = '0.1.0';
export const DEFAULT_TITLE = 'Power Flow';
export const REFRESH_S = 300;
export const MAX_POINTS = 480; // per series after bucketing
export const GAP_MS = 20 * 60 * 1000; // a break longer than this is a gap in the line, never an interpolation
export const SILENCE_MS = 15 * 60 * 1000; // a stretch longer than this in which NONE of the drawn series recorded anything is a silence of the recorder: no value is held across it (VD-04)
export const CACHE_MAX = 16;
export const SERIES = Object.freeze([
  { key: 'solar', name: 'Solar', color: 'var(--ecco-solar)', tone: 'ecco-a-solar', kind: 'area', axis: 'power', width: 2, opacity: 0.22 },
  { key: 'house', name: 'House', color: 'var(--ecco-house)', tone: 'ecco-a-house', kind: 'line', axis: 'power', width: 3, opacity: 0 },
  { key: 'battery', name: 'Battery', color: 'var(--ecco-battery)', tone: 'ecco-a-battery', kind: 'area', axis: 'power', width: 2, opacity: 0.14 },
  { key: 'grid', name: 'Grid', color: 'var(--ecco-import)', tone: 'ecco-a-import', kind: 'line', axis: 'power', width: 2, opacity: 0 },
  { key: 'soc', name: 'Level', color: 'var(--ecco-text)', tone: '', kind: 'line', axis: 'soc', width: 2, opacity: 0, dash: '7 5' },
]);
export const ENERGY_KEYS = Object.freeze(['solar', 'house', 'import', 'export', 'charge', 'discharge']);
export const ENERGY_NAME = Object.freeze({
  solar: 'Solar', house: 'House use', import: 'Grid import', export: 'Grid export', charge: 'Battery in', discharge: 'Battery out',
});
export const PRESETS = Object.freeze([
  { id: 'today', label: 'Today', kind: 'day', offset: 0 },
  { id: 'yesterday', label: 'Yesterday', kind: 'day', offset: -1 },
  { id: 'week', label: 'This week', kind: 'week', offset: 0 },
  { id: 'month', label: 'This month', kind: 'month', offset: 0 },
  { id: 'year', label: 'This year', kind: 'year', offset: 0 },
  { id: 'lastyear', label: 'Last year', kind: 'year', offset: -1 },
]);
const ID_RE = /^[a-z_]+\.[a-z0-9_]+$/;
const POWER_KEYS = ['solar', 'house', 'battery', 'grid', 'soc'];
const SPLIT_KEYS = ['solar', 'house', 'import', 'charge'];   // the counters the Self-powered split needs

export function validateConfig(cfg) {
  const errors = [];
  if (!cfg || typeof cfg !== 'object') return { ok: false, errors: ['The card needs a configuration.'] };
  const e = cfg.entities;
  if (!e || typeof e !== 'object' || Array.isArray(e)) return { ok: false, errors: ['The card needs an entities mapping.'] };
  for (const k of Object.keys(e)) {
    if (!POWER_KEYS.includes(k)) errors.push(`entities.${k} is not a known key.`);
    else if (typeof e[k] !== 'string' || !ID_RE.test(e[k])) errors.push(`entities.${k} must be an entity id.`);
  }
  if (!POWER_KEYS.some((k) => e[k])) errors.push('Give at least one of entities.solar, house, battery, grid or soc.');
  for (const grp of ['energy', 'today']) {
    const g = cfg[grp];
    if (g === undefined) continue;
    if (!g || typeof g !== 'object' || Array.isArray(g)) { errors.push(`${grp} must be a mapping.`); continue; }
    for (const [k, v] of Object.entries(g)) {
      if (!ENERGY_KEYS.includes(k)) errors.push(`${grp}.${k} is not a known key.`);
      else if (typeof v !== 'string' || !ID_RE.test(v)) errors.push(`${grp}.${k} must be an entity id.`);
    }
  }
  if (cfg.default_period !== undefined && !PRESETS.some((p) => p.id === cfg.default_period)) {
    errors.push(`default_period must be one of ${PRESETS.map((p) => p.id).join(', ')}.`);
  }
  for (const b of ['battery_charge_positive', 'grid_import_positive']) {
    if (cfg[b] !== undefined && typeof cfg[b] !== 'boolean') errors.push(`${b} must be true or false.`);
  }
  if (cfg.surface !== undefined && !['flat', 'dock', 'scene'].includes(cfg.surface)) errors.push('surface must be flat, dock or scene.');
  if (cfg.theme !== undefined && !['auto', 'light', 'dark'].includes(cfg.theme)) errors.push('theme must be auto, light or dark.');
  if (cfg.perf !== undefined && !['auto', 'low', 'full'].includes(cfg.perf)) errors.push('perf must be auto, low or full.');
  if (cfg.motion !== undefined && !['auto', 'off'].includes(cfg.motion)) errors.push('motion must be auto or off.');
  if (cfg.refresh_s !== undefined && !(Number.isFinite(cfg.refresh_s) && cfg.refresh_s >= 30 && cfg.refresh_s <= 3600)) {
    errors.push('refresh_s must be between 30 and 3600.');
  }
  if (cfg.chart_height !== undefined && !(Number.isFinite(cfg.chart_height) && cfg.chart_height >= 200 && cfg.chart_height <= 800)) {
    errors.push('chart_height must be between 200 and 800 (pixels).');
  }
  return { ok: errors.length === 0, errors };
}

// ===========================================================================
// 2. time and periods (all in the Home Assistant time zone)
// ===========================================================================
const DTF = new Map();
function dtf(tz, opts) {
  const key = `${tz}|${JSON.stringify(opts)}`;
  let f = DTF.get(key);
  if (!f) { f = new Intl.DateTimeFormat('en-GB', { timeZone: tz, ...opts }); DTF.set(key, f); }
  return f;
}

/** Local calendar parts of an instant in a zone. */
export function localParts(ms, tz = 'UTC') {
  const o = {};
  for (const p of dtf(tz, { hour12: false, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' }).formatToParts(new Date(ms))) o[p.type] = p.value;
  return { y: +o.year, mo: +o.month, d: +o.day, h: +o.hour % 24, mi: +o.minute, s: +o.second };
}
function offsetMs(ms, tz) {
  const p = localParts(ms, tz);
  return Date.UTC(p.y, p.mo - 1, p.d, p.h, p.mi, p.s) - Math.floor(ms / 1000) * 1000;
}
/** The instant of local midnight at the start of y-mo-d (month 1..12; day may overflow, Date.UTC normalises it). */
export function zonedMidnight(y, mo, d, tz = 'UTC') {
  const guess = Date.UTC(y, mo - 1, d);
  let t = guess - offsetMs(guess, tz);
  const o2 = offsetMs(t, tz);
  t = guess - o2;
  return t;
}
const pad = (n) => String(n).padStart(2, '0');

/**
 * periodBounds: {kind, offset} -> {kind, offset, startMs, endMs, label, bucketMs[]}.
 * kind day|week|month|year; offset 0 is the current one, -1 the one before. Weeks start on Monday.
 * `bucketMs` are the starts of the day (week, month) or month (year) buckets, plus the end as the last element.
 */
export function periodBounds(kind, offset, nowMs, tz = 'UTC') {
  const n = localParts(nowMs, tz);
  let start; let end; let label; const edges = [];
  if (kind === 'day') {
    const d0 = n.d + offset;
    start = zonedMidnight(n.y, n.mo, d0, tz);
    end = zonedMidnight(n.y, n.mo, d0 + 1, tz);
    label = fmtDay(start, tz);
  } else if (kind === 'week') {
    const dow = (new Date(Date.UTC(n.y, n.mo - 1, n.d)).getUTCDay() + 6) % 7; // Monday = 0
    const d0 = n.d - dow + 7 * offset;
    start = zonedMidnight(n.y, n.mo, d0, tz);
    end = zonedMidnight(n.y, n.mo, d0 + 7, tz);
    for (let i = 0; i <= 7; i += 1) edges.push(zonedMidnight(n.y, n.mo, d0 + i, tz));
    label = `${fmtShort(start, tz)} to ${fmtShort(end - 1, tz)}`;
  } else if (kind === 'month') {
    const m0 = n.mo + offset;
    start = zonedMidnight(n.y, m0, 1, tz);
    end = zonedMidnight(n.y, m0 + 1, 1, tz);
    const first = localParts(start, tz);
    const days = Math.round((end - start) / 86400000);
    for (let i = 0; i <= days; i += 1) edges.push(zonedMidnight(first.y, first.mo, 1 + i, tz));
    label = dtf(tz, { month: 'long', year: 'numeric' }).format(new Date(start));
  } else if (kind === 'year') {
    const y0 = n.y + offset;
    start = zonedMidnight(y0, 1, 1, tz);
    end = zonedMidnight(y0 + 1, 1, 1, tz);
    for (let i = 0; i <= 12; i += 1) edges.push(zonedMidnight(y0, 1 + i, 1, tz));
    label = String(y0);
  } else throw new Error(`unknown period kind ${kind}`);
  return { kind, offset, startMs: start, endMs: end, label, edges };
}
const fmtDay = (ms, tz) => dtf(tz, { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(ms));
const fmtShort = (ms, tz) => dtf(tz, { day: 'numeric', month: 'short' }).format(new Date(ms));
export const hhmm = (ms, tz) => { const p = localParts(ms, tz); return `${pad(p.h)}:${pad(p.mi)}`; };

export function presetFor(period) {
  const p = PRESETS.find((x) => x.kind === period.kind && x.offset === period.offset);
  return p ? p.id : null;
}
export function stepPeriod(period, dir) {
  const offset = period.offset + dir;
  if (offset > 0) return { ...period }; // never beyond the current period
  return { kind: period.kind, offset };
}
export const canGoNext = (period) => period.offset < 0;
export function periodFromPreset(id) {
  const p = PRESETS.find((x) => x.id === id);
  return p ? { kind: p.kind, offset: p.offset } : { kind: 'day', offset: 0 };
}

// ===========================================================================
// 3. parsing and series
// ===========================================================================
/** An instant from seconds, milliseconds or an ISO string; null when it is none of them. */
export function toMs(v) {
  if (typeof v === 'number' && Number.isFinite(v)) return v > 1e11 ? Math.round(v) : Math.round(v * 1000);
  if (typeof v === 'string' && v) { const t = Date.parse(v); return Number.isFinite(t) ? t : null; }
  return null;
}
const num = (s) => {
  if (typeof s === 'number') return Number.isFinite(s) ? s : null;
  if (typeof s !== 'string' || s === '' || s === 'unknown' || s === 'unavailable') return null;
  const v = Number(s);
  return Number.isFinite(v) ? v : null;
};

/** history/history_during_period rows (compressed {s,lu,lc} or full states) -> [{t, v}] with v null for unknown or unavailable. */
export function parseHistory(rows) {
  const out = [];
  if (!Array.isArray(rows)) return out;
  for (const r of rows) {
    if (!r || typeof r !== 'object') continue;
    const t = toMs(r.lu !== undefined ? r.lu : r.last_updated !== undefined ? r.last_updated : r.lc !== undefined ? r.lc : r.last_changed);
    if (t === null) continue;
    const s = r.s !== undefined ? r.s : r.state;
    out.push({ t, v: num(s) });
  }
  out.sort((a, b) => a.t - b.t);
  return out;
}

/**
 * The stretches in which the recorder wrote NOTHING for ANY of the drawn series (VD-04, review of 15 Dec 2026). `seriesRows` is one parsed history ([{t, v}], null rows
 * included) per drawn series. A single series can stay at one value for hours (the recorder stores a state only when it CHANGES), but the house power, the grid clamp and the
 * level of the battery do not all stay still at once: when not one of them recorded a change for more than `silenceMs`, nothing was recorded at all, which is what a Home
 * Assistant that was not running looks like (and it cannot be told from a perfectly still house; the card says so). Returns [{from, to}]: `from` is the last time something was
 * recorded, `to` the next time (or `endMs` after the last row). A stretch before the first row is not a silence (nothing was drawn there).
 */
export function recorderSilences(seriesRows, endMs, silenceMs = SILENCE_MS) {
  const times = [];
  for (const rows of seriesRows) for (const p of rows) if (Number.isFinite(p.t)) times.push(p.t);
  times.sort((x, y) => x - y);
  const out = [];
  for (let i = 0; i + 1 < times.length; i += 1) if (times[i + 1] - times[i] > silenceMs) out.push({ from: times[i], to: times[i + 1] });
  if (times.length && Number.isFinite(endMs) && endMs - times[times.length - 1] > silenceMs) out.push({ from: times[times.length - 1], to: endMs });
  return out;
}

/**
 * Home Assistant's recorder stores a state only when it CHANGES, so a reading that holds for hours (the battery at exactly 3,000 W for a whole Gentle charge, a solar sensor at 0 W all
 * night) has ONE row, and runs() would treat the silence as a break of more than GAP_MS and draw a hole with a "no data" tooltip in the middle of an unbroken charge. History graphs
 * of Home Assistant itself hold a value until the next change; so does this step: across a silence longer than gapMs the last VALUE is repeated every half gap (so that a tooltip
 * finds a point under the pointer) and once more just before the next row, or just before `endMs` after the last row. A null row (unknown or unavailable) still breaks the line:
 * only a held VALUE is carried forward, never an unreadable one.
 *
 * VD-04: a value is NOT held through a stretch in which the recorder wrote nothing at all (`silences`, from recorderSilences): a Home Assistant that was not running during a charge
 * recorded no change of any series, and holding the last value across it drew an unbroken charge over the hours in which the dongle's own dead-man had already ended it. Without
 * `silences` (the default) nothing is cut: this is the earlier behaviour, for a caller that has no other series to compare with.
 *
 * H-03 (independent review of 16 Dec 2026): the hold ENDS at the first silence that starts between a row and the next row of the same series, and does not start again until that series has
 * a row of its own. Before, the held points that fell inside the silence were left out but the hold resumed after it, so a series with no row after a pause had its old value drawn again
 * after it; and a pause shorter than the gap bound (15 to 20 minutes) was not looked at at all, because a row less than a gap from the next one holds nothing. The line now runs to the last
 * moment anything was recorded (the silence start) and stops, whatever the distance to the next row. The break itself (a null point, so that runs() always breaks) is made by
 * breakAtSilences after bucketing, where a column cannot swallow it.
 */
export function holdSteps(points, endMs, gapMs = GAP_MS, silences = []) {
  const out = [];
  const step = Math.max(60000, Math.floor(gapMs / 2));
  for (let i = 0; i < points.length; i += 1) {
    const p = points[i];
    out.push(p);
    if (p.v === null) continue;
    const nextT = i + 1 < points.length ? points[i + 1].t : endMs;
    if (!Number.isFinite(nextT)) continue;
    // the first silence that starts at this row or after it and before the next row: the value is not known after that moment
    const cut = silences.find((s) => s.from >= p.t && s.from < nextT);
    if (cut) {
      // held every half gap while the stretch to the silence is longer than the gap, and always at the last recorded moment, so the line runs to it and stops
      if (cut.from - p.t > gapMs) for (let t = p.t + step; t < cut.from; t += step) out.push({ t, v: p.v });
      if (cut.from > p.t) out.push({ t: cut.from, v: p.v });
      continue;
    }
    if (nextT - p.t <= gapMs) continue;
    // the held points: every half gap and just before the next row
    for (let t = p.t + step; t < nextT - 1; t += step) out.push({ t, v: p.v });
    out.push({ t: nextT - 1, v: p.v });
  }
  return out;
}

/**
 * H-03: a null point right after the last point before each silence, so that runs() always breaks there, however short the silence is and whatever bucketing did to the points around it
 * (a column that holds values and a null keeps the average and drops the null; a silence of 15 to 20 minutes is inside the gap bound, so without the null the line was drawn straight across
 * it). The null carries the time of that point (it is not drawn, and a tooltip reads it as "no data" from there to the next point). A series with nothing drawn before the silence, or
 * whose last point before it is already a null, gets none. Pure: the input is not changed.
 */
export function breakAtSilences(points, silences) {
  if (!Array.isArray(silences) || !silences.length || !points.length) return points;
  const out = points.slice();
  for (let k = silences.length - 1; k >= 0; k -= 1) {
    const mid = (silences[k].from + silences[k].to) / 2;
    let j = 0;
    while (j < out.length && out[j].t <= mid) j += 1;
    if (j === 0 || out[j - 1].v === null) continue;
    out.splice(j, 0, { t: out[j - 1].t, v: null });
  }
  return out;
}

/** recorder/statistics_during_period rows -> [{t, v}] for one field ('change' or 'mean'); null where the field is absent. */
export function parseStatistics(rows, field) {
  const out = [];
  if (!Array.isArray(rows)) return out;
  for (const r of rows) {
    if (!r || typeof r !== 'object') continue;
    const t = toMs(r.start);
    if (t === null) continue;
    out.push({ t, e: toMs(r.end), v: num(r[field]) });
  }
  out.sort((a, b) => a.t - b.t);
  return out;
}

/** Average points into at most n columns over [t0, t1]; null points break a column; keeps first/last timing. */
export function bucketize(points, t0, t1, n = MAX_POINTS) {
  if (points.length <= n) return points.slice();
  const w = (t1 - t0) / n;
  const out = [];
  let i = 0;
  for (let c = 0; c < n; c += 1) {
    const lo = t0 + c * w; const hi = lo + w;
    let sum = 0; let cnt = 0; let nulls = 0;
    while (i < points.length && points[i].t < hi) {
      if (points[i].t >= lo) { if (points[i].v === null) nulls += 1; else { sum += points[i].v; cnt += 1; } }
      i += 1;
    }
    if (cnt) out.push({ t: Math.round(lo + w / 2), v: sum / cnt });
    else if (nulls) out.push({ t: Math.round(lo + w / 2), v: null });
  }
  return out;
}

/** Split into runs wherever a gap longer than gapMs or a null breaks the line. */
export function runs(points, gapMs = GAP_MS) {
  const out = [];
  let cur = [];
  let last = null;
  for (const p of points) {
    if (p.v === null) { if (cur.length) out.push(cur); cur = []; last = null; continue; }
    if (last !== null && p.t - last > gapMs) { if (cur.length) out.push(cur); cur = []; }
    cur.push(p); last = p.t;
  }
  if (cur.length) out.push(cur);
  return out;
}

/** Nearest point at or around t (within limitMs), else null. */
export function nearestAt(points, t, limitMs = Infinity) {
  if (!points.length) return null;
  let lo = 0; let hi = points.length - 1;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (points[mid].t < t) lo = mid + 1; else hi = mid; }
  let best = points[lo];
  if (lo > 0 && Math.abs(points[lo - 1].t - t) <= Math.abs(best.t - t)) best = points[lo - 1];
  return Math.abs(best.t - t) <= limitMs ? best : null;
}

/** Sum of the 'change' of each statistic over a period; null when no row had a value. */
export function sumChange(rows) {
  let sum = 0; let any = false;
  for (const p of rows) if (p.v !== null) { sum += p.v; any = true; }
  return any ? sum : null;
}

export function selfSufficiency(totals) {
  const load = totals.house; const imp = totals.import;
  if (!Number.isFinite(load) || load <= 0 || !Number.isFinite(imp)) return null;
  return Math.max(0, Math.min(100, Math.round((1 - imp / load) * 100)));
}

/**
 * Self-powered, battery aware (UI5 lane D, decision D2): the share of the house's use that did NOT come from the grid, solar and battery both counting.
 * Grid energy that only charges the battery is not house use, so it is taken out of the import before the share is worked out. selfSufficiency (above) is the
 * old naive ratio and is kept for its pins; it reads 0 after a night's grid charge because that charge is counted as house use.
 *
 * buckets: [{solar, house, import, charge}] in kWh per time bucket (an hour in the day views, a day in the week, month and year views). The split is made PER BUCKET
 * and the results are SUMMED (never an average of percentages):
 *   solar to the house   = min(solar, house)
 *   solar to the battery = min(charge, solar - solar to the house)
 *   grid to the battery  = min(import, charge - solar to the battery)
 *   grid to the house    = clamp(import - grid to the battery, 0, house)
 *   self-powered         = 1 - sum(grid to the house) / sum(house)
 * A bucket with a missing or negative counter value is left out. The split is used only when its buckets cover at least 90 percent of the house use of the
 * period (totals.house, when known); otherwise, or when the battery-in counter is not configured, the old ratio is shown as a LOWER BOUND (basis 'ratio').
 * Returns {pct, basis: 'split' | 'ratio'} or null. The result is an estimate: the counters have a resolution of 0.1 kWh and the battery's charging losses are not known.
 */
export const SELF_POWERED_COVERAGE = 0.9;
export function selfPowered(buckets, totals = null) {
  const ok = (v) => Number.isFinite(v) && v >= 0;
  let house = 0; let toHouse = 0; let used = 0;
  for (const b of Array.isArray(buckets) ? buckets : []) {
    if (!b || !ok(b.house) || !ok(b.import) || !ok(b.solar) || !ok(b.charge)) continue;
    const solarToHouse = Math.min(b.solar, b.house);
    const solarToBattery = Math.min(b.charge, Math.max(0, b.solar - solarToHouse));
    const gridToBattery = Math.min(b.import, Math.max(0, b.charge - solarToBattery));
    toHouse += Math.min(b.house, Math.max(0, b.import - gridToBattery));
    house += b.house; used += 1;
  }
  const wanted = totals && Number.isFinite(totals.house) && totals.house > 0 ? totals.house : null;
  if (used > 0 && house > 0 && (wanted === null || house >= SELF_POWERED_COVERAGE * wanted)) {
    return { pct: Math.max(0, Math.min(100, Math.round((1 - toHouse / house) * 100))), basis: 'split' };
  }
  const ratio = totals ? selfSufficiency(totals) : null;
  return ratio === null ? null : { pct: ratio, basis: 'ratio' };
}

/**
 * The per-bucket energy rows the split needs, from the statistics of the period: the hourly change of a day view, the daily change of a week or month, the daily change
 * (the extra 'splitDay' message) of a year. One row per bucket start, with the four counters (null where a counter has no value).
 */
export function energyBuckets(cfg, period, results) {
  if (!cfg || !cfg.energy || !results) return [];
  const src = period.kind === 'day' ? results.dayChange : period.kind === 'year' && results.splitDay ? results.splitDay : results.change;
  if (!src) return [];
  const rows = new Map();
  for (const k of ['solar', 'house', 'import', 'charge']) {
    if (!cfg.energy[k]) continue;
    for (const p of parseStatistics(src[cfg.energy[k]], 'change')) {
      if (p.t < period.startMs || p.t >= period.endMs) continue;
      const row = rows.get(p.t) || { t: p.t, solar: null, house: null, import: null, charge: null };
      row[k] = p.v;
      rows.set(p.t, row);
    }
  }
  return [...rows.values()].sort((a, b) => a.t - b.t);
}

// ===========================================================================
// 4. scales and geometry
// ===========================================================================
export function niceStep(range, count) {
  const raw = range / Math.max(1, count);
  const mag = 10 ** Math.floor(Math.log10(raw || 1));
  const f = raw / mag;
  return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * mag;
}
export function niceDomain(min, max, count = 5, floor = null) {
  let lo = Math.min(min, floor === null ? min : floor.lo);
  let hi = Math.max(max, floor === null ? max : floor.hi);
  if (hi - lo < 1e-9) { hi = lo + 1; }
  const step = niceStep(hi - lo, count);
  lo = Math.floor(lo / step) * step; hi = Math.ceil(hi / step) * step;
  const ticks = [];
  for (let v = lo; v <= hi + step * 1e-6; v += step) ticks.push(Math.round(v * 1e6) / 1e6);
  return { lo, hi, step, ticks };
}
export function fmtPower(w) {
  if (w === null || w === undefined || !Number.isFinite(w)) return 'no data';
  const a = Math.abs(w);
  return a >= 1000 ? `${(w / 1000).toFixed(1)} kW` : `${Math.round(w)} W`;   // the same rounding as the chips and every other card: kW to one decimal, watts below 1,000 (UI_SPEC I10)
}
export function fmtEnergy(v, unit = 'kWh') {
  if (v === null || v === undefined || !Number.isFinite(v)) return 'no data';
  const a = Math.abs(v);
  const t = v.toFixed(1);   // energy to 0.1 everywhere (the Strategy and Weather cards print the same figure the same way)
  return `${t === '-0.0' ? '0.0' : t} ${unit}`;
}

// Plot widths (px) under which the x axis labels are thinned (see xTicks); a 3 hourly "HH:00" label needs about 50 px of room.
export const NARROW_DAY_PLOT = 400;
export const NARROW_MONTH_PLOT = 340;
export const NARROW_YEAR_PLOT = 400;
export const PHONE_W = 420;

/**
 * The chart height for a card width: ONE rule for the drawing and for the pointer (L4-C3). A phone gets 300 px (it was 260: only about 210 px of plot), a card of 420 to
 * 699 px 0.62 of its width (300 to 380 px), 700 to 1199 px 0.40 of it (380 to 440 px), a wider one 0.30 of it (440 to 520 px), so the chart is never a thin strip and a wider
 * card is never shorter than a narrower one. On a landscape phone it is capped at 70 percent of the
 * viewport height (never under 220 px) so it still fits on the screen. `override` is the validated config key chart_height (200 to 800 px) and wins over the rule.
 */
export function chartHeight(width, viewportH = 0, override = 0) {
  if (Number.isFinite(override) && override >= 200 && override <= 800) return Math.round(override);
  const w = Number.isFinite(width) && width > 0 ? width : 640;
  let h;
  if (w < PHONE_W) h = 300;
  else if (w < 700) h = Math.max(300, Math.min(380, 0.62 * w));
  else if (w < 1200) h = Math.max(380, Math.min(440, 0.40 * w));
  else h = Math.max(440, Math.min(520, 0.30 * w));
  if (Number.isFinite(viewportH) && viewportH > 0) h = Math.min(h, Math.max(220, 0.7 * viewportH));
  return Math.round(h);
}

/** The plot margins: the right one is only kept for the Level axis when that axis is drawn; both are a little narrower on a phone (L4-C3). */
export function chartMargins(width, levelAxis) {
  const phone = width < PHONE_W;
  return { l: phone ? 40 : 46, r: levelAxis ? (phone ? 34 : 40) : 12, t: 24, b: 26 };
}

/**
 * Axis tick instants and labels for a period. plotW (the plot width in px, optional) thins the labels on a narrow plot: a day is labelled every 6 hours instead of every 3,
 * the month view shows 1, 10, 20 and 30 instead of every fifth day, and the year view shows the initial of each month.
 */
export function xTicks(period, tz, plotW = Infinity) {
  const ticks = [];
  if (period.kind === 'day') {
    const step = plotW < NARROW_DAY_PLOT ? 6 : 3;
    for (let h = 0; h <= 24; h += step) {
      const t = period.startMs + h * 3600000; // a 23 or 25 hour day keeps its ticks 3 hours apart; the label is the local hour
      if (t < period.endMs) ticks.push({ t, label: `${pad(localParts(t, tz).h)}:00` });
    }
    return ticks;
  }
  const e = period.edges;
  for (let i = 0; i < e.length - 1; i += 1) {
    const p = localParts(e[i], tz);
    const mid = (e[i] + e[i + 1]) / 2;
    let label = '';
    if (period.kind === 'week') label = dtf(tz, { weekday: 'short' }).format(new Date(mid));
    else if (period.kind === 'month') label = (p.d === 1 || p.d % (plotW < NARROW_MONTH_PLOT ? 10 : 5) === 0) ? String(p.d) : '';
    else { label = dtf(tz, { month: 'short' }).format(new Date(mid)); if (plotW < NARROW_YEAR_PLOT) label = label.slice(0, 1); }
    ticks.push({ t: mid, label });
  }
  return ticks;
}

/**
 * buildChart: model -> geometry (pure; tested). model = {mode, period, series: {key: [{t,v}]}, hidden:Set, tz}
 * Returns {x(t), yP(v), yS(v), paths:[{key,color,width,fill,line}], domainP, ticksP, ticksS, ticksX, plot:{l,t,r,b}}.
 */
export function buildChart(model, width, height) {
  const { period } = model;
  const vis = SERIES.filter((s) => model.series[s.key] && model.series[s.key].length && !model.hidden.has(s.key));
  const pl = chartMargins(width, vis.some((s) => s.axis === 'soc'));
  const plot = { l: pl.l, t: pl.t, r: width - pl.r, b: height - pl.b };
  const mode = model.mode;
  const t0 = period.startMs; const t1 = period.endMs;
  const xs = (t) => plot.l + ((t - t0) / (t1 - t0)) * (plot.r - plot.l);
  let min = 0; let max = 0;
  for (const s of vis) if (s.axis === 'power') for (const p of model.series[s.key]) if (p.v !== null) { if (p.v < min) min = p.v; if (p.v > max) max = p.v; }
  const floor = mode === 'power' ? { lo: -500, hi: 500 } : { lo: 0, hi: 1 };
  const dom = niceDomain(min, max, 5, floor);
  const yP = (v) => plot.b - ((v - dom.lo) / (dom.hi - dom.lo)) * (plot.b - plot.t);
  const yS = (v) => plot.b - (Math.max(0, Math.min(100, v)) / 100) * (plot.b - plot.t);
  const paths = [];
  for (const s of vis) {
    const pts = model.series[s.key];
    const y = s.axis === 'soc' ? yS : yP;
    const base = yP(0);
    const rs = mode === 'power' ? runs(pts) : [pts.filter((p) => p.v !== null)];
    let line = ''; let fill = ''; const dots = [];
    for (const r of rs) {
      if (!r.length) continue;
      const d = r.map((p, i) => `${i ? 'L' : 'M'}${xs(p.t).toFixed(1)},${y(p.v).toFixed(1)}`).join('');
      line += d;
      if (s.kind === 'area') {
        const x0 = xs(r[0].t).toFixed(1); const x1 = xs(r[r.length - 1].t).toFixed(1);
        fill += `${d}L${x1},${base.toFixed(1)}L${x0},${base.toFixed(1)}Z`;
      }
      if (mode === 'energy') for (const p of r) dots.push({ x: xs(p.t), y: y(p.v), live: p.e !== undefined && p.e > model.nowMs && 2 * p.t - p.e <= model.nowMs });   // the bucket (start = 2t - e) that holds now
    }
    if (line) paths.push({ key: s.key, color: s.color, width: s.width, opacity: s.opacity, dash: s.dash || null, line, fill, dots });
  }
  const socVisible = vis.some((s) => s.axis === 'soc');
  const ticksS = socVisible ? [0, 25, 50, 75, 100].map((v) => ({ v, y: yS(v) })) : [];
  const ticksP = dom.ticks.map((v) => ({ v, y: yP(v) }));
  const ticksX = xTicks(period, model.tz, plot.r - plot.l).map((k) => ({ ...k, x: xs(k.t) }));
  return { x: xs, yP, yS, paths, ticksP, ticksS, ticksX, plot, zeroY: yP(0), domain: dom, width, height };
}

// ===========================================================================
// 5. renderers (pure strings)
// ===========================================================================
export const esc = (s) =>
  String(s === null || s === undefined ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');

export function clean(s, max = 200) {
  const t = String(s === null || s === undefined ? '' : s).replace(/[^\x20-\x7e]/g, ' ').replace(/\s+/g, ' ').trim();
  return t.length > max ? `${t.slice(0, max - 3)}...` : t;
}

// <ecco-design:begin>
// Generated by frontend/ecco-design/tools/sync_design.mjs (tokens=5679b3d1c92d components=40074b40e9f2). Do not edit by hand.
const DESIGN_CSS = String.raw`:host,
:root {
  --ecco-s-1: 4px;
  --ecco-s-2: 8px;
  --ecco-s-3: 12px;
  --ecco-s-4: 16px;
  --ecco-s-5: 20px;
  --ecco-s-6: 24px;
  --ecco-s-8: 32px;
  --ecco-s-10: 40px;
  --ecco-s-12: 48px;
  --ecco-r-card: var(--ecco-theme-radius-card, 24px);
  --ecco-r-panel: 20px;
  --ecco-r-sub: 16px;
  --ecco-r-tile: 14px;
  --ecco-r-field: 12px;
  --ecco-r-bar: 6px;
  --ecco-r-chip: 999px;
  --ecco-tap: 44px;
  --ecco-tap-lg: 56px;
  --ecco-icon: 22px;
  --ecco-icon-sm: 16px;
  --ecco-icon-lg: 28px;
  --ecco-badge: 36px;
  --ecco-stroke: 1.9;
  --ecco-font: var(--ecco-theme-font, var(--ha-font-family-body, var(--paper-font-body1_-_font-family, "Inter", "Segoe UI", Roboto, system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif)));
  --ecco-font-mono: ui-monospace, SFMono-Regular, "Cascadia Mono", Consolas, "Liberation Mono", monospace;
  --ecco-fs-eyebrow: 11px;
  --ecco-fs-caption: 12px;
  --ecco-fs-sm: 13px;
  --ecco-fs-base: 14px;
  --ecco-fs-md: 16px;
  --ecco-fs-lg: 19px;
  --ecco-fs-xl: 24px;
  --ecco-fs-2xl: 32px;
  --ecco-fs-display: clamp(40px, 7cqi + 16px, 68px);
  --ecco-fw-body: 500;
  --ecco-fw-label: 600;
  --ecco-fw-strong: 700;
  --ecco-fw-num: 800;
  --ecco-fw-brand: 900;
  --ecco-ls-tight: -0.02em;
  --ecco-ls-num: -0.01em;
  --ecco-ls-eyebrow: 0.08em;
  --ecco-ls-wordmark: 0.34em;
  --ecco-lh-tight: 1.1;
  --ecco-lh-snug: 1.25;
  --ecco-lh-body: 1.4;
  --ecco-lh-loose: 1.55;
  --ecco-dur-fast: 160ms;
  --ecco-dur: 280ms;
  --ecco-dur-slow: 600ms;
  --ecco-dur-fade: 900ms;
  --ecco-breathe: 4.5s;
  --ecco-ease: cubic-bezier(0.2, 0.7, 0.2, 1);
  --ecco-ease-inout: cubic-bezier(0.45, 0, 0.25, 1);
  --ecco-glass-blur: 6px;
}
:host,
:root,
[data-ecco-theme="dark"] {
  color-scheme: dark;
  --ecco-bg-top: #14213a;
  --ecco-bg-mid: #0a1220;
  --ecco-bg-low: #0d1626;
  --ecco-panel: rgba(255, 255, 255, 0.045);
  --ecco-panel-2: rgba(255, 255, 255, 0.07);
  --ecco-tile: rgba(255, 255, 255, 0.035);
  --ecco-border: rgba(255, 255, 255, 0.09);
  --ecco-border-strong: rgba(255, 255, 255, 0.16);
  --ecco-hairline: rgba(255, 255, 255, 0.05);
  --ecco-track: rgba(255, 255, 255, 0.1);
  --ecco-glass: rgba(9, 14, 26, 0.84);
  --ecco-scrim: rgba(3, 7, 16, 0.62);
  --ecco-sheen: rgba(255, 255, 255, 0.07);
  --ecco-text: #e9eefb;
  --ecco-text-2: #9aa7c2;
  --ecco-text-3: #6b7894;
  --ecco-on-solid: #07101d;
  --ecco-focus: #7fe3ff;
  --ecco-shadow-card: 0 18px 50px rgba(0, 0, 0, 0.45);
  --ecco-shadow-raised: 0 8px 24px rgba(0, 0, 0, 0.35);
  --ecco-shadow-pop: 0 14px 36px rgba(0, 0, 0, 0.55);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.06);
  --ecco-tint: 22%;
  --ecco-tint-soft: 14%;
  --ecco-line-mix: 45%;
  --ecco-glow-mix: 42%;
  --ecco-solar: #f7c948;
  --ecco-solar-ink: #ffd96b;
  --ecco-battery: #35e08a;
  --ecco-battery-ink: #62eaa6;
  --ecco-house: #22d3ee;
  --ecco-house-ink: #5de2f5;
  --ecco-import: #3ea6ff;
  --ecco-import-ink: #7cc0ff;
  --ecco-export: #f472b6;
  --ecco-export-ink: #f79bc9;
  --ecco-gentle: #b8a4ff;
  --ecco-gentle-ink: #cdbfff;
  --ecco-free: #5eead4;
  --ecco-free-ink: #8ff2e1;
  --ecco-dump: #ff8a3d;
  --ecco-dump-ink: #ffa66b;
  --ecco-accent: var(--ecco-theme-accent, #5aa9ff);
  --ecco-accent-ink: #8cc2ff;
  --ecco-accent-2: #7a6bff;
  --ecco-ok: #35e08a;
  --ecco-ok-ink: #62eaa6;
  --ecco-info: var(--ecco-theme-accent, #5aa9ff);
  --ecco-info-ink: #8cc2ff;
  --ecco-warn: #f5b942;
  --ecco-warn-ink: #ffcf70;
  --ecco-alert: #ff6b6b;
  --ecco-alert-ink: #ff9a9a;
  --ecco-alert-solid: #ff5c6c;
  --ecco-neutral: #8e9bb7;
  --ecco-neutral-ink: #aab6cf;
  --ecco-state-live: #6fdca0;
  --ecco-state-stale: #f2bd5c;
  --ecco-state-unavailable: #ff9d94;
  --ecco-state-unknown: #b4bfce;
  --ecco-state-simulated: #c9b0ff;
  --ecco-state-unverified: #f2bd5c;
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  color-scheme: light;
  --ecco-bg-top: #ffffff;
  --ecco-bg-mid: #edf2fa;
  --ecco-bg-low: #e2eaf5;
  --ecco-panel: rgba(255, 255, 255, 0.78);
  --ecco-panel-2: rgba(255, 255, 255, 0.96);
  --ecco-tile: rgba(255, 255, 255, 0.62);
  --ecco-border: rgba(16, 38, 78, 0.13);
  --ecco-border-strong: rgba(16, 38, 78, 0.26);
  --ecco-hairline: rgba(16, 38, 78, 0.08);
  --ecco-track: rgba(16, 38, 78, 0.1);
  --ecco-glass: rgba(255, 255, 255, 0.9);
  --ecco-scrim: rgba(13, 26, 51, 0.38);
  --ecco-sheen: rgba(255, 255, 255, 0.85);
  --ecco-text: #0d1a33;
  --ecco-text-2: #475877;
  --ecco-text-3: #7a88a6;
  --ecco-on-solid: #ffffff;
  --ecco-focus: #0b57d0;
  --ecco-shadow-card: 0 14px 40px rgba(25, 50, 100, 0.14);
  --ecco-shadow-raised: 0 6px 18px rgba(25, 50, 100, 0.12);
  --ecco-shadow-pop: 0 12px 32px rgba(25, 50, 100, 0.2);
  --ecco-edge: inset 0 1px 0 rgba(255, 255, 255, 0.9);
  --ecco-tint: 14%;
  --ecco-tint-soft: 11%;
  --ecco-line-mix: 55%;
  --ecco-glow-mix: 30%;
  --ecco-solar: #b58000;
  --ecco-solar-ink: #7a5200;
  --ecco-battery: #0f9a53;
  --ecco-battery-ink: #0a7340;
  --ecco-house: #0891b2;
  --ecco-house-ink: #0e6f8a;
  --ecco-import: #2477e0;
  --ecco-import-ink: #1a5fb8;
  --ecco-export: #db2777;
  --ecco-export-ink: #b0195f;
  --ecco-gentle: #7c5cf0;
  --ecco-gentle-ink: #5b3fd0;
  --ecco-free: #0d9488;
  --ecco-free-ink: #0d6b64;
  --ecco-dump: #c2410c;
  --ecco-dump-ink: #9a3412;
  --ecco-accent: var(--ecco-theme-accent, #1a66e6);
  --ecco-accent-ink: #1a5fb8;
  --ecco-accent-2: #5b3fd0;
  --ecco-ok: #0f9a53;
  --ecco-ok-ink: #0a7340;
  --ecco-info: var(--ecco-theme-accent, #1a66e6);
  --ecco-info-ink: #1a5fb8;
  --ecco-warn: #b58000;
  --ecco-warn-ink: #8a4b00;
  --ecco-alert: #d92d3a;
  --ecco-alert-ink: #b3261e;
  --ecco-alert-solid: #d92d3a;
  --ecco-neutral: #5b6c8a;
  --ecco-neutral-ink: #475877;
  --ecco-state-live: #13693b;
  --ecco-state-stale: #8a4b00;
  --ecco-state-unavailable: #a8201a;
  --ecco-state-unknown: #515c6b;
  --ecco-state-simulated: #5b32a8;
  --ecco-state-unverified: #7a4d00;
}
:host,
:root,
[data-ecco-theme] {
  --ecco-solar-soft: color-mix(in srgb, var(--ecco-solar) var(--ecco-tint-soft), transparent);
  --ecco-solar-line: color-mix(in srgb, var(--ecco-solar) var(--ecco-line-mix), transparent);
  --ecco-solar-glow: color-mix(in srgb, var(--ecco-solar) var(--ecco-glow-mix), transparent);
  --ecco-battery-soft: color-mix(in srgb, var(--ecco-battery) var(--ecco-tint-soft), transparent);
  --ecco-battery-line: color-mix(in srgb, var(--ecco-battery) var(--ecco-line-mix), transparent);
  --ecco-battery-glow: color-mix(in srgb, var(--ecco-battery) var(--ecco-glow-mix), transparent);
  --ecco-house-soft: color-mix(in srgb, var(--ecco-house) var(--ecco-tint-soft), transparent);
  --ecco-house-line: color-mix(in srgb, var(--ecco-house) var(--ecco-line-mix), transparent);
  --ecco-house-glow: color-mix(in srgb, var(--ecco-house) var(--ecco-glow-mix), transparent);
  --ecco-import-soft: color-mix(in srgb, var(--ecco-import) var(--ecco-tint-soft), transparent);
  --ecco-import-line: color-mix(in srgb, var(--ecco-import) var(--ecco-line-mix), transparent);
  --ecco-import-glow: color-mix(in srgb, var(--ecco-import) var(--ecco-glow-mix), transparent);
  --ecco-export-soft: color-mix(in srgb, var(--ecco-export) var(--ecco-tint-soft), transparent);
  --ecco-export-line: color-mix(in srgb, var(--ecco-export) var(--ecco-line-mix), transparent);
  --ecco-export-glow: color-mix(in srgb, var(--ecco-export) var(--ecco-glow-mix), transparent);
  --ecco-gentle-soft: color-mix(in srgb, var(--ecco-gentle) var(--ecco-tint-soft), transparent);
  --ecco-gentle-line: color-mix(in srgb, var(--ecco-gentle) var(--ecco-line-mix), transparent);
  --ecco-gentle-glow: color-mix(in srgb, var(--ecco-gentle) var(--ecco-glow-mix), transparent);
  --ecco-free-soft: color-mix(in srgb, var(--ecco-free) var(--ecco-tint-soft), transparent);
  --ecco-free-line: color-mix(in srgb, var(--ecco-free) var(--ecco-line-mix), transparent);
  --ecco-free-glow: color-mix(in srgb, var(--ecco-free) var(--ecco-glow-mix), transparent);
  --ecco-dump-soft: color-mix(in srgb, var(--ecco-dump) var(--ecco-tint-soft), transparent);
  --ecco-dump-line: color-mix(in srgb, var(--ecco-dump) var(--ecco-line-mix), transparent);
  --ecco-dump-glow: color-mix(in srgb, var(--ecco-dump) var(--ecco-glow-mix), transparent);
  --ecco-accent-soft: color-mix(in srgb, var(--ecco-accent) var(--ecco-tint-soft), transparent);
  --ecco-accent-line: color-mix(in srgb, var(--ecco-accent) var(--ecco-line-mix), transparent);
  --ecco-accent-glow: color-mix(in srgb, var(--ecco-accent) var(--ecco-glow-mix), transparent);
  --ecco-ok-soft: color-mix(in srgb, var(--ecco-ok) var(--ecco-tint-soft), transparent);
  --ecco-ok-line: color-mix(in srgb, var(--ecco-ok) var(--ecco-line-mix), transparent);
  --ecco-ok-glow: color-mix(in srgb, var(--ecco-ok) var(--ecco-glow-mix), transparent);
  --ecco-info-soft: color-mix(in srgb, var(--ecco-info) var(--ecco-tint-soft), transparent);
  --ecco-info-line: color-mix(in srgb, var(--ecco-info) var(--ecco-line-mix), transparent);
  --ecco-info-glow: color-mix(in srgb, var(--ecco-info) var(--ecco-glow-mix), transparent);
  --ecco-warn-soft: color-mix(in srgb, var(--ecco-warn) var(--ecco-tint-soft), transparent);
  --ecco-warn-line: color-mix(in srgb, var(--ecco-warn) var(--ecco-line-mix), transparent);
  --ecco-warn-glow: color-mix(in srgb, var(--ecco-warn) var(--ecco-glow-mix), transparent);
  --ecco-alert-soft: color-mix(in srgb, var(--ecco-alert) var(--ecco-tint-soft), transparent);
  --ecco-alert-line: color-mix(in srgb, var(--ecco-alert) var(--ecco-line-mix), transparent);
  --ecco-alert-glow: color-mix(in srgb, var(--ecco-alert) var(--ecco-glow-mix), transparent);
  --ecco-neutral-soft: color-mix(in srgb, var(--ecco-neutral) var(--ecco-tint-soft), transparent);
  --ecco-neutral-line: color-mix(in srgb, var(--ecco-neutral) var(--ecco-line-mix), transparent);
  --ecco-neutral-glow: color-mix(in srgb, var(--ecco-neutral) var(--ecco-glow-mix), transparent);
  --ecco-gradient-accent: linear-gradient(135deg, var(--ecco-accent), var(--ecco-accent-2));
  --ecco-page: radial-gradient(120% 90% at 20% 0%, var(--ecco-bg-top) 0%, var(--ecco-bg-mid) 48%, var(--ecco-bg-low) 100%);
  --ecco-a: var(--ecco-accent);
  --ecco-a-ink: var(--ecco-accent-ink);
  --ecco-a-soft: var(--ecco-accent-soft);
  --ecco-a-line: var(--ecco-accent-line);
  --ecco-a-glow: var(--ecco-accent-glow);
}
:host,
:root,
[data-ecco-theme] {
  --ecco-scene-lamp: 255, 178, 86;
  --ecco-scene-shadow: 5, 10, 22;
  --ecco-scene-bg: #050a14;
  --ecco-lip: 52px;
  --ecco-lip-narrow: 44px;
  --ecco-blur-dock: 16px;
  --ecco-blur-chrome: 46px;
  --ecco-wall-k: 1;
  --ecco-feature-fill: linear-gradient(135deg, var(--ecco-a), color-mix(in srgb, var(--ecco-a) 70%, var(--ecco-bg-top)));
}
:host,
:root,
[data-ecco-theme="dark"] {
  --ecco-dock-fill-1: rgba(20, 30, 58, 0.92);
  --ecco-dock-fill-2: rgba(9, 14, 27, 0.90);
  --ecco-dock-solid: #0f1830;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 8%;
  --ecco-dock-border: rgba(255, 255, 255, 0.14);
  --ecco-dock-text-2: #b4c0d8;
  --ecco-pin-fill: rgba(9, 14, 26, 0.84);
  --ecco-chip-glass: rgba(9, 14, 26, 0.74);
  --ecco-strip-fill-1: rgba(26, 38, 70, 0.80);
  --ecco-strip-fill-2: rgba(9, 14, 27, 0.78);
}
:host([data-ecco-theme="light"]),
[data-ecco-theme="light"] {
  --ecco-dock-fill-1: rgba(255, 255, 255, 0.94);
  --ecco-dock-fill-2: rgba(244, 248, 255, 0.92);
  --ecco-dock-solid: #ffffff;
  --ecco-dock-tint: 8%;
  --ecco-dock-leak: 0%;
  --ecco-dock-border: rgba(16, 38, 78, 0.16);
  --ecco-dock-text-2: #475877;
  --ecco-pin-fill: rgba(255, 255, 255, 0.9);
  --ecco-chip-glass: rgba(255, 255, 255, 0.82);
  --ecco-strip-fill-1: rgba(255, 255, 255, 0.92);
  --ecco-strip-fill-2: rgba(244, 248, 255, 0.9);
}
.ecco-scope {
  box-sizing: border-box;
  color: var(--ecco-text);
  font-family: var(--ecco-font);
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-body);
  line-height: var(--ecco-lh-body);
  -webkit-text-size-adjust: 100%;
  text-size-adjust: 100%;
}
.ecco-scope *,
.ecco-scope *::before,
.ecco-scope *::after {
  box-sizing: inherit;
}
.ecco-scope button,
.ecco-scope input,
.ecco-scope select {
  font: inherit;
  color: inherit;
}
.ecco-scope :focus-visible {
  outline: 3px solid var(--ecco-focus);
  outline-offset: 2px;
}
.ecco-scope :focus:not(:focus-visible) {
  outline: none;
}
.ecco-card {
  position: relative;
  display: block;
  container-type: inline-size;
  padding: var(--ecco-s-4);
  overflow: hidden;
  color: var(--ecco-text);
  background: var(--ecco-page);
  border: 1px solid var(--ecco-border);
  border-radius: var(--ecco-r-card);
  box-shadow: var(--ecco-shadow-card);
}
.ecco-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-1) var(--ecco-s-1) var(--ecco-s-3);
}
.ecco-wordmark {
  margin-bottom: 2px;
  font-size: 15px;
  font-weight: var(--ecco-fw-brand);
  letter-spacing: var(--ecco-ls-wordmark);
  color: var(--ecco-text);
}
.ecco-wordmark__e {
  color: var(--ecco-ok);
}
.ecco-sr {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
  border: 0;
}
.ecco-mono {
  font-family: var(--ecco-font-mono);
  font-size: 0.92em;
  letter-spacing: 0;
  overflow-wrap: anywhere;
}
.ecco-a-solar { --ecco-a: var(--ecco-solar); --ecco-a-ink: var(--ecco-solar-ink); --ecco-a-soft: var(--ecco-solar-soft); --ecco-a-line: var(--ecco-solar-line); --ecco-a-glow: var(--ecco-solar-glow); }
.ecco-a-battery { --ecco-a: var(--ecco-battery); --ecco-a-ink: var(--ecco-battery-ink); --ecco-a-soft: var(--ecco-battery-soft); --ecco-a-line: var(--ecco-battery-line); --ecco-a-glow: var(--ecco-battery-glow); }
.ecco-a-house { --ecco-a: var(--ecco-house); --ecco-a-ink: var(--ecco-house-ink); --ecco-a-soft: var(--ecco-house-soft); --ecco-a-line: var(--ecco-house-line); --ecco-a-glow: var(--ecco-house-glow); }
.ecco-a-import { --ecco-a: var(--ecco-import); --ecco-a-ink: var(--ecco-import-ink); --ecco-a-soft: var(--ecco-import-soft); --ecco-a-line: var(--ecco-import-line); --ecco-a-glow: var(--ecco-import-glow); }
.ecco-a-export { --ecco-a: var(--ecco-export); --ecco-a-ink: var(--ecco-export-ink); --ecco-a-soft: var(--ecco-export-soft); --ecco-a-line: var(--ecco-export-line); --ecco-a-glow: var(--ecco-export-glow); }
.ecco-a-gentle { --ecco-a: var(--ecco-gentle); --ecco-a-ink: var(--ecco-gentle-ink); --ecco-a-soft: var(--ecco-gentle-soft); --ecco-a-line: var(--ecco-gentle-line); --ecco-a-glow: var(--ecco-gentle-glow); }
.ecco-a-free { --ecco-a: var(--ecco-free); --ecco-a-ink: var(--ecco-free-ink); --ecco-a-soft: var(--ecco-free-soft); --ecco-a-line: var(--ecco-free-line); --ecco-a-glow: var(--ecco-free-glow); }
.ecco-a-dump { --ecco-a: var(--ecco-dump); --ecco-a-ink: var(--ecco-dump-ink); --ecco-a-soft: var(--ecco-dump-soft); --ecco-a-line: var(--ecco-dump-line); --ecco-a-glow: var(--ecco-dump-glow); }
.ecco-a-accent { --ecco-a: var(--ecco-accent); --ecco-a-ink: var(--ecco-accent-ink); --ecco-a-soft: var(--ecco-accent-soft); --ecco-a-line: var(--ecco-accent-line); --ecco-a-glow: var(--ecco-accent-glow); }
.ecco-t-ok { --ecco-a: var(--ecco-ok); --ecco-a-ink: var(--ecco-ok-ink); --ecco-a-soft: var(--ecco-ok-soft); --ecco-a-line: var(--ecco-ok-line); --ecco-a-glow: var(--ecco-ok-glow); }
.ecco-t-info { --ecco-a: var(--ecco-info); --ecco-a-ink: var(--ecco-info-ink); --ecco-a-soft: var(--ecco-info-soft); --ecco-a-line: var(--ecco-info-line); --ecco-a-glow: var(--ecco-info-glow); }
.ecco-t-warn { --ecco-a: var(--ecco-warn); --ecco-a-ink: var(--ecco-warn-ink); --ecco-a-soft: var(--ecco-warn-soft); --ecco-a-line: var(--ecco-warn-line); --ecco-a-glow: var(--ecco-warn-glow); }
.ecco-t-alert { --ecco-a: var(--ecco-alert); --ecco-a-ink: var(--ecco-alert-ink); --ecco-a-soft: var(--ecco-alert-soft); --ecco-a-line: var(--ecco-alert-line); --ecco-a-glow: var(--ecco-alert-glow); }
.ecco-t-neutral { --ecco-a: var(--ecco-neutral); --ecco-a-ink: var(--ecco-neutral-ink); --ecco-a-soft: var(--ecco-neutral-soft); --ecco-a-line: var(--ecco-neutral-line); --ecco-a-glow: var(--ecco-neutral-glow); }
.ecco-eyebrow {
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  line-height: var(--ecco-lh-snug);
  text-transform: uppercase;
  color: var(--ecco-text-2);
}
.ecco-title {
  margin: 0;
  font-size: var(--ecco-fs-xl);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-tight);
  line-height: var(--ecco-lh-tight);
  color: var(--ecco-text);
}
.ecco-title--sm {
  font-size: var(--ecco-fs-lg);
}
.ecco-subtitle {
  margin: 3px 0 0;
  font-size: var(--ecco-fs-sm);
  color: var(--ecco-text-2);
}
.ecco-text {
  margin: 0;
  font-size: var(--ecco-fs-base);
  line-height: var(--ecco-lh-loose);
  color: var(--ecco-text);
}
.ecco-caption {
  margin: 0;
  font-size: var(--ecco-fs-caption);
  line-height: 1.35;
  color: var(--ecco-text-2);
}
.ecco-muted {
  color: var(--ecco-text-2);
}
.ecco-ink {
  color: var(--ecco-a-ink);
}
.ecco-num {
  font-variant-numeric: tabular-nums;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1;
}
.ecco-num--md {
  font-size: var(--ecco-fs-md);
}
.ecco-num--lg {
  font-size: var(--ecco-fs-2xl);
  letter-spacing: var(--ecco-ls-tight);
}
.ecco-num--display {
  font-size: var(--ecco-fs-display);
  letter-spacing: -0.03em;
}
.ecco-unit {
  margin-left: 0.2em;
  font-size: 0.48em;
  font-weight: var(--ecco-fw-strong);
  letter-spacing: 0;
  color: var(--ecco-text-2);
}
.ecco-stack {
  display: flex;
  flex-direction: column;
  gap: var(--ecco-gap, var(--ecco-s-3));
  min-width: 0;
}
.ecco-row {
  display: flex;
  align-items: center;
  gap: var(--ecco-gap, var(--ecco-s-3));
  min-width: 0;
}
.ecco-row--wrap {
  flex-wrap: wrap;
}
.ecco-row--between {
  justify-content: space-between;
}
.ecco-grow {
  flex: 1 1 0;
  min-width: 0;
}
.ecco-grid {
  display: grid;
  gap: var(--ecco-gap, var(--ecco-s-3));
  grid-template-columns: repeat(auto-fit, minmax(var(--ecco-min, 220px), 1fr));
}
.ecco-icon {
  flex: none;
  width: var(--ecco-icon);
  height: var(--ecco-icon);
  fill: none;
  stroke: currentColor;
  stroke-width: var(--ecco-stroke);
  stroke-linecap: round;
  stroke-linejoin: round;
}
.ecco-icon--sm {
  width: var(--ecco-icon-sm);
  height: var(--ecco-icon-sm);
}
.ecco-icon--lg {
  width: var(--ecco-icon-lg);
  height: var(--ecco-icon-lg);
}
.ecco-icon-badge {
  flex: none;
  display: grid;
  place-items: center;
  width: var(--ecco-badge);
  height: var(--ecco-badge);
  border-radius: 50%;
  color: var(--ecco-a-ink);
  background: var(--ecco-panel-2);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
}
.ecco-icon-badge--lg {
  width: 48px;
  height: 48px;
}
.ecco-icon-badge--tint {
  background: var(--ecco-a-soft);
  box-shadow: inset 0 0 0 1px var(--ecco-a-line);
}
.ecco-icon-badge--glow {
  background: var(--ecco-a-soft);
  box-shadow: inset 0 0 0 1px var(--ecco-a-line), 0 0 16px -2px var(--ecco-a-glow);
}
.ecco-panel {
  position: relative;
  padding: var(--ecco-s-3);
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-panel);
  box-shadow: var(--ecco-edge);
}
.ecco-panel--sub {
  border-radius: var(--ecco-r-sub);
}
.ecco-panel--raised {
  background: var(--ecco-panel-2);
  box-shadow: var(--ecco-edge), var(--ecco-shadow-raised);
}
.ecco-panel__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  min-height: 28px;
  padding: 0 var(--ecco-s-1) var(--ecco-s-2);
}
.ecco-glass {
  background: var(--ecco-glass);
  border: 1px solid var(--ecco-border);
  border-radius: var(--ecco-r-tile);
  -webkit-backdrop-filter: blur(var(--ecco-glass-blur));
  backdrop-filter: blur(var(--ecco-glass-blur));
}
.ecco-tiles {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
@container (min-width: 620px) {
  .ecco-tiles {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@container (min-width: 1000px) {
  .ecco-tiles {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
.ecco-tile {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  min-height: 72px;
  padding: 10px 12px;
  text-align: left;
  color: inherit;
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
  border-radius: var(--ecco-r-tile);
}
.ecco-tile__body {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.ecco-tile__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.25;
  color: var(--ecco-text-2);
}
.ecco-tile__value {
  font-size: 17px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
  color: var(--ecco-text);
  overflow-wrap: anywhere;
}
.ecco-tile__value .ecco-unit {
  font-size: 0.72em;
}
.ecco-tile__sub {
  font-size: var(--ecco-fs-caption);
  line-height: 1.3;
  color: var(--ecco-text-2);
}
.ecco-tile__chev {
  flex: none;
  width: 14px;
  height: 14px;
  fill: none;
  stroke: var(--ecco-text-3);
  stroke-width: 2.2;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.ecco-tile--bar {
  padding-left: 16px;
}
.ecco-tile--bar::before {
  content: "";
  position: absolute;
  left: 6px;
  top: 10px;
  bottom: 10px;
  width: 2px;
  border-radius: 2px;
  background: var(--ecco-a);
  box-shadow: 0 0 8px var(--ecco-a-glow);
}
.ecco-tile--compact {
  min-height: 56px;
  padding: 8px 10px;
}
.ecco-tile--action {
  cursor: pointer;
  min-height: max(72px, var(--ecco-tap));
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease, transform var(--ecco-dur-fast) ease;
}
.ecco-tile--action:hover {
  background: var(--ecco-panel-2);
  border-color: var(--ecco-border-strong);
}
.ecco-tile--action:active {
  transform: translateY(1px);
}
.ecco-tile--tone {
  background: var(--ecco-a-soft);
  border-color: var(--ecco-a-line);
}
.ecco-hero {
  position: relative;
  isolation: isolate;
  display: grid;
  gap: var(--ecco-s-4);
  padding: clamp(14px, 4cqi, 24px);
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-a-line);
  background:
    radial-gradient(120% 100% at 12% 0%, color-mix(in srgb, var(--ecco-a) var(--ecco-tint), transparent) 0%, transparent 62%),
    linear-gradient(160deg, var(--ecco-panel-2), var(--ecco-panel));
  box-shadow: var(--ecco-edge), 0 0 36px -14px var(--ecco-a-glow);
}
.ecco-hero[data-active]::after {
  content: "";
  position: absolute;
  inset: -1px;
  z-index: -1;
  border-radius: inherit;
  border: 1.5px solid var(--ecco-a);
  opacity: 0.42;
  filter: drop-shadow(0 0 6px var(--ecco-a-glow));
  pointer-events: none;
  animation: ecco-breathe var(--ecco-breathe) ease-in-out infinite;
  animation-delay: var(--ecco-phase, 0s);
}
.ecco-hero__head {
  display: flex;
  align-items: center;
  gap: var(--ecco-s-3);
  flex-wrap: wrap;
}
.ecco-hero__titles {
  flex: 1 1 180px;
  min-width: 0;
}
.ecco-hero__body {
  display: grid;
  gap: var(--ecco-s-4);
  align-items: center;
}
@container (min-width: 520px) {
  .ecco-hero__body {
    grid-template-columns: minmax(0, auto) minmax(0, 1fr);
    gap: var(--ecco-s-6);
  }
}
.ecco-hero__figure {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}
.ecco-hero__figure .ecco-num--display {
  text-shadow: 0 0 28px var(--ecco-a-glow);
}
.ecco-why {
  display: flex;
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-3) var(--ecco-s-4);
  border-radius: var(--ecco-r-tile);
  border-left: 3px solid var(--ecco-a);
  background: var(--ecco-a-soft);
}
.ecco-why__icon {
  flex: none;
  margin-top: 1px;
  color: var(--ecco-a-ink);
}
.ecco-why__text {
  margin: 0;
  font-size: var(--ecco-fs-base);
  line-height: var(--ecco-lh-loose);
}
.ecco-ring {
  position: relative;
  flex: none;
  width: var(--ecco-ring-size, 72px);
  height: var(--ecco-ring-size, 72px);
}
.ecco-ring--sm { --ecco-ring-size: 44px; }
.ecco-ring--lg { --ecco-ring-size: 120px; }
.ecco-ring--xl { --ecco-ring-size: 168px; }
.ecco-ring > svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
  transform: rotate(-90deg);
}
.ecco-ring__track {
  fill: none;
  stroke: var(--ecco-track);
  stroke-width: var(--ecco-ring-w, 5);
}
.ecco-ring__fill {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: var(--ecco-ring-w, 5);
  stroke-linecap: round;
  stroke-dasharray: var(--ecco-p, 0) 100;
  filter: drop-shadow(0 0 4px var(--ecco-a-glow));
  transition: stroke-dasharray var(--ecco-dur-slow) var(--ecco-ease);
}
.ecco-ring__pred {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: var(--ecco-ring-w, 5);
  stroke-linecap: butt;
  stroke-dasharray: 0 var(--ecco-p, 0) max(0, calc(var(--ecco-pred, 0) - var(--ecco-p, 0))) 100;
  opacity: 0.38;
}
.ecco-ring__label {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  gap: 1px;
  text-align: center;
}
.ecco-ring__value {
  font-size: calc(var(--ecco-ring-size, 72px) * 0.25);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1;
  font-variant-numeric: tabular-nums;
  color: var(--ecco-text);
}
.ecco-ring__cap {
  font-size: max(11px, calc(var(--ecco-ring-size, 72px) * 0.09));
  font-weight: var(--ecco-fw-strong);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ecco-text-2);
}
.ecco-ring--sm .ecco-ring__cap {
  display: none;
}
.ecco-ring--sm .ecco-ring__value {
  font-size: 12px;
}
.ecco-progress {
  position: relative;
  padding: 24px 0 28px;
}
.ecco-progress--bare {
  padding: 0;
}
.ecco-progress__bar {
  position: relative;
  height: var(--ecco-bar-h, 12px);
  overflow: hidden;
  border-radius: var(--ecco-r-bar);
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
}
.ecco-progress--sm {
  --ecco-bar-h: 8px;
}
.ecco-progress--lg {
  --ecco-bar-h: 16px;
}
.ecco-progress__fill {
  position: absolute;
  inset: 0 auto 0 0;
  width: calc(var(--ecco-v, 0) * 1%);
  border-radius: inherit;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 70%, transparent), var(--ecco-a));
  box-shadow: 0 0 12px var(--ecco-a-glow);
  transition: width var(--ecco-dur-slow) var(--ecco-ease);
}
.ecco-progress__fill::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: linear-gradient(100deg, transparent 30%, rgba(255, 255, 255, 0.35) 50%, transparent 70%);
  background-size: 220% 100%;
  opacity: 0;
}
.ecco-progress[data-active] .ecco-progress__fill::after {
  opacity: 1;
  animation: ecco-sheen 3.2s linear infinite;
}
.ecco-progress__pred {
  position: absolute;
  top: 0;
  bottom: 0;
  left: calc(var(--ecco-v, 0) * 1%);
  width: calc((var(--ecco-pred, 0) - var(--ecco-v, 0)) * 1%);
  background: repeating-linear-gradient(135deg, var(--ecco-a-line) 0 4px, transparent 4px 8px);
}
.ecco-marker {
  position: absolute;
  left: calc(var(--ecco-at, 0) * 1%);
  width: 0;
}
.ecco-marker__label {
  position: absolute;
  left: 0;
  transform: translateX(-50%);
  white-space: nowrap;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-marker--start .ecco-marker__label { transform: translateX(-8px); }
.ecco-marker--end .ecco-marker__label { transform: translateX(calc(-100% + 8px)); }
.ecco-marker--target {
  top: 20px;
  height: calc(var(--ecco-bar-h, 12px) + 8px);
}
.ecco-marker--target::before {
  content: "";
  position: absolute;
  left: -1px;
  top: 0;
  bottom: 0;
  width: 3px;
  border-radius: 2px;
  background: var(--ecco-text);
  box-shadow: 0 0 0 1px var(--ecco-bg-mid), 0 0 8px var(--ecco-a-glow);
}
.ecco-marker--target .ecco-marker__label {
  bottom: calc(100% + 4px);
  color: var(--ecco-text);
}
.ecco-marker--pred {
  top: calc(24px + var(--ecco-bar-h, 12px) / 2);
}
.ecco-marker--pred::before {
  content: "";
  position: absolute;
  left: -7px;
  top: -7px;
  width: 14px;
  height: 14px;
  transform: rotate(45deg);
  border-radius: 3px;
  background: var(--ecco-bg-top);
  border: 2px solid var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a-glow);
}
.ecco-marker--pred .ecco-marker__label {
  top: calc(var(--ecco-bar-h, 12px) / 2 + 12px);
  color: var(--ecco-a-ink);
}
.ecco-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 30px;
  padding: 4px 14px;
  border-radius: var(--ecco-r-chip);
  border: 1px solid var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  line-height: 1.2;
  white-space: nowrap;
}
.ecco-pill__dot {
  position: relative;
  flex: none;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a);
}
.ecco-pill--live .ecco-pill__dot::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 2.6s ease-out infinite;
}
.ecco-pill--sm {
  min-height: 24px;
  padding: 2px 10px;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.ecco-pill--solid {
  background: var(--ecco-a);
  border-color: transparent;
  color: var(--ecco-on-solid);
}
.ecco-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.ecco-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 28px;
  padding: 3px 12px;
  border-radius: var(--ecco-r-chip);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-tile);
  color: var(--ecco-text);
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.25;
}
.ecco-chip--tone {
  border-color: var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
}
.ecco-chip--btn {
  min-height: var(--ecco-tap);
  min-width: var(--ecco-tap);
  padding: 0 16px;
  cursor: pointer;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease;
}
.ecco-chip--btn[aria-pressed="true"],
.ecco-chip--btn[aria-checked="true"] {
  border-color: var(--ecco-a);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
  box-shadow: 0 0 14px -4px var(--ecco-a-glow);
}
.ecco-tag {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--ecco-a-soft);
  border: 1px solid var(--ecco-a-line);
  color: var(--ecco-a-ink);
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.06em;
  line-height: 1.4;
  text-transform: uppercase;
  vertical-align: middle;
}
.ecco-value {
  display: inline-flex;
  align-items: baseline;
  gap: 0.15em;
  font-variant-numeric: tabular-nums;
}
.ecco-value[data-state="estimate"] .ecco-value__n {
  border-bottom: 2px dotted var(--ecco-text-2);
}
.ecco-value[data-state="estimate"] .ecco-value__n::before {
  content: "~";
  margin-right: 0.05em;
  color: var(--ecco-text-2);
}
.ecco-value[data-state="stale"] {
  opacity: 0.72;
  color: var(--ecco-state-stale);
}
.ecco-value[data-state="unknown"],
.ecco-value[data-state="unavailable"] {
  font-weight: var(--ecco-fw-strong);
  letter-spacing: 0;
}
.ecco-value[data-state="unknown"] {
  color: var(--ecco-state-unknown);
}
.ecco-value[data-state="unavailable"] {
  color: var(--ecco-state-unavailable);
}
.ecco-value[data-state="simulated"] {
  color: var(--ecco-state-simulated);
}
.ecco-value[data-state="simulated"] .ecco-value__n {
  border-bottom: 2px dashed var(--ecco-state-simulated);
}
.ecco-tag[data-state="estimate"] { --ecco-a-ink: var(--ecco-text-2); --ecco-a-soft: var(--ecco-neutral-soft); --ecco-a-line: var(--ecco-neutral-line); }
.ecco-tag[data-state="stale"] { --ecco-a-ink: var(--ecco-state-stale); --ecco-a-soft: var(--ecco-warn-soft); --ecco-a-line: var(--ecco-warn-line); }
.ecco-tag[data-state="unknown"] { --ecco-a-ink: var(--ecco-state-unknown); --ecco-a-soft: var(--ecco-neutral-soft); --ecco-a-line: var(--ecco-neutral-line); }
.ecco-tag[data-state="unavailable"] { --ecco-a-ink: var(--ecco-state-unavailable); --ecco-a-soft: var(--ecco-alert-soft); --ecco-a-line: var(--ecco-alert-line); }
.ecco-tag[data-state="simulated"] { --ecco-a-ink: var(--ecco-state-simulated); --ecco-a-soft: var(--ecco-gentle-soft); --ecco-a-line: var(--ecco-gentle-line); border-style: dashed; }
.ecco-timeline {
  display: grid;
  gap: 6px;
}
.ecco-timeline__axis {
  position: relative;
  height: 16px;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-strong);
  color: var(--ecco-text-2);
  font-variant-numeric: tabular-nums;
}
.ecco-timeline__tick {
  position: absolute;
  left: calc(var(--ecco-at, 0) * 1%);
  transform: translateX(-50%);
}
.ecco-timeline__tick--first { transform: none; }
.ecco-timeline__tick--last { transform: translateX(-100%); }
.ecco-timeline__lanes {
  position: relative;
  display: grid;
  gap: 10px;
}
.ecco-timeline__lane {
  display: grid;
  gap: 4px;
}
.ecco-timeline__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  color: var(--ecco-text-2);
}
.ecco-timeline__track {
  position: relative;
  height: 28px;
  border-radius: 9px;
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-hairline);
  background-image: linear-gradient(90deg, var(--ecco-hairline) 1px, transparent 1px);
  background-size: 25% 100%;
}
.ecco-timeline__seg {
  position: absolute;
  top: 3px;
  bottom: 3px;
  left: calc(var(--ecco-from, 0) * 1%);
  width: calc((var(--ecco-to, 0) - var(--ecco-from, 0)) * 1%);
  min-width: 6px;
  border-radius: 7px;
  border: 1px solid var(--ecco-a);
  background: linear-gradient(180deg, color-mix(in srgb, var(--ecco-a) 55%, transparent), color-mix(in srgb, var(--ecco-a) 30%, transparent));
  box-shadow: 0 0 12px -2px var(--ecco-a-glow);
}
.ecco-timeline__seg--planned {
  border-style: dashed;
  background: repeating-linear-gradient(135deg, var(--ecco-a-soft) 0 5px, transparent 5px 10px);
  box-shadow: none;
}
.ecco-timeline--now .ecco-timeline__track::after {
  content: "";
  position: absolute;
  top: -3px;
  bottom: -3px;
  left: calc(var(--ecco-now, 0) * 1%);
  width: 2px;
  margin-left: -1px;
  border-radius: 2px;
  background: var(--ecco-text);
  box-shadow: 0 0 0 1px var(--ecco-bg-mid), 0 0 10px var(--ecco-accent-glow);
  pointer-events: none;
}
.ecco-timeline--now .ecco-timeline__axis::after {
  content: "now";
  position: absolute;
  top: -1px;
  left: calc(var(--ecco-now, 0) * 1%);
  transform: translateX(-50%);
  padding: 1px 7px;
  border-radius: var(--ecco-r-chip);
  background: var(--ecco-text);
  color: var(--ecco-bg-mid);
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.06em;
  line-height: 1.3;
  text-transform: uppercase;
}
.ecco-steps {
  display: grid;
  margin: 0;
  padding: 0;
  list-style: none;
}
.ecco-step {
  position: relative;
  display: grid;
  grid-template-columns: 48px 14px minmax(0, 1fr) auto;
  column-gap: 10px;
  align-items: start;
  padding: 9px 0;
}
.ecco-step:not(:last-child)::before {
  content: "";
  position: absolute;
  left: calc(48px + 10px + 7px);
  top: 26px;
  bottom: -9px;
  width: 2px;
  margin-left: -1px;
  background: var(--ecco-border-strong);
}
.ecco-step__time {
  padding-top: 1px;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  font-variant-numeric: tabular-nums;
  color: var(--ecco-text-2);
}
.ecco-step__dot {
  position: relative;
  width: 14px;
  height: 14px;
  margin-top: 3px;
  border-radius: 50%;
  background: var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a-glow);
}
.ecco-step--planned .ecco-step__dot {
  background: var(--ecco-bg-top);
  border: 2px dashed var(--ecco-a);
  box-shadow: none;
}
.ecco-step--now .ecco-step__dot::after {
  content: "";
  position: absolute;
  inset: -5px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 2.6s ease-out infinite;
}
.ecco-step__title {
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-strong);
  line-height: 1.3;
}
.ecco-step__detail {
  margin-top: 2px;
  font-size: var(--ecco-fs-caption);
  line-height: 1.35;
  color: var(--ecco-text-2);
}
.ecco-step__est .ecco-unit,
.ecco-kv__v .ecco-unit,
.ecco-chip .ecco-unit {
  font-size: 0.85em;
}
.ecco-step__est {
  white-space: nowrap;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
  color: var(--ecco-a-ink);
}
.ecco-conf {
  display: inline-flex;
  align-items: flex-end;
  gap: 8px;
  min-height: 24px;
}
.ecco-conf__bars {
  display: inline-flex;
  align-items: flex-end;
  gap: 3px;
  height: 20px;
}
.ecco-conf__bars i {
  display: block;
  width: 5px;
  border-radius: 2px;
  background: var(--ecco-track);
}
.ecco-conf__bars i:nth-child(1) { height: 7px; }
.ecco-conf__bars i:nth-child(2) { height: 10px; }
.ecco-conf__bars i:nth-child(3) { height: 13px; }
.ecco-conf__bars i:nth-child(4) { height: 16px; }
.ecco-conf__bars i:nth-child(5) { height: 20px; }
.ecco-conf[data-n="1"] i:nth-child(-n + 1),
.ecco-conf[data-n="2"] i:nth-child(-n + 2),
.ecco-conf[data-n="3"] i:nth-child(-n + 3),
.ecco-conf[data-n="4"] i:nth-child(-n + 4),
.ecco-conf[data-n="5"] i:nth-child(-n + 5) {
  background: var(--ecco-a);
  box-shadow: 0 0 8px var(--ecco-a-glow);
}
.ecco-conf[data-n="0"] i {
  background: transparent;
  border: 1px dashed var(--ecco-text-3);
}
.ecco-conf__label {
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  line-height: 1;
  color: var(--ecco-text);
}
.ecco-conf[data-n="0"] .ecco-conf__label {
  color: var(--ecco-state-unknown);
}
.ecco-banner {
  position: relative;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  min-height: var(--ecco-tap);
  padding: 10px 14px;
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-text);
}
.ecco-banner__icon {
  position: relative;
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  color: var(--ecco-a-ink);
}
.ecco-banner__body {
  min-width: 0;
}
.ecco-banner__eyebrow {
  margin-bottom: 2px;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-a-ink);
}
.ecco-banner__title {
  font-size: var(--ecco-fs-md);
  font-weight: var(--ecco-fw-num);
  line-height: 1.25;
  overflow-wrap: anywhere;
}
.ecco-banner__text {
  margin-top: 2px;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-banner__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--ecco-s-2);
  justify-content: flex-end;
}
@container (max-width: 520px) {
  .ecco-banner {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .ecco-banner__actions {
    grid-column: 1 / -1;
    justify-content: stretch;
  }
  .ecco-banner__actions > * {
    flex: 1 1 auto;
  }
}
.ecco-banner--calm {
  min-height: 40px;
  padding: 6px 12px;
  background: var(--ecco-tile);
  border-color: var(--ecco-border);
}
.ecco-banner--calm .ecco-banner__icon {
  width: 22px;
  height: 22px;
}
.ecco-banner--calm .ecco-banner__title {
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-strong);
}
.ecco-banner--note {
  border-left-width: 4px;
  border-left-color: var(--ecco-a);
}
.ecco-banner--loud {
  padding: 14px 16px;
  border-width: 2px;
  border-color: var(--ecco-a);
  border-left-width: 8px;
  background:
    linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 24%, transparent), var(--ecco-a-soft) 70%),
    var(--ecco-panel);
  box-shadow: 0 0 0 1px var(--ecco-a-soft), 0 0 30px -6px var(--ecco-a-glow);
}
.ecco-banner--loud .ecco-banner__icon {
  width: 36px;
  height: 36px;
  background: var(--ecco-a);
  color: var(--ecco-on-solid);
  box-shadow: 0 0 18px var(--ecco-a-glow);
}
.ecco-banner--loud .ecco-banner__icon::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 1.4s ease-out infinite;
  pointer-events: none;
}
.ecco-banner--loud .ecco-banner__title {
  font-size: var(--ecco-fs-lg);
}
.ecco-banner--loud .ecco-banner__text {
  font-size: var(--ecco-fs-base);
  color: var(--ecco-text);
}
.ecco-banner--sticky {
  position: sticky;
  top: 0;
  z-index: 5;
}
.ecco-emergency {
  display: grid;
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-3) var(--ecco-s-4);
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-alert-line);
  background: var(--ecco-alert-soft);
}
@container (min-width: 520px) {
  .ecco-emergency {
    grid-template-columns: minmax(0, 1fr) minmax(220px, 280px);
    align-items: center;
  }
}
.ecco-emergency__why {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-btn {
  appearance: none;
  -webkit-appearance: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-width: var(--ecco-tap);
  min-height: var(--ecco-tap);
  padding: 0 var(--ecco-s-5);
  border-radius: var(--ecco-r-tile);
  border: 1px solid var(--ecco-border-strong);
  background: var(--ecco-panel-2);
  color: var(--ecco-text);
  font-size: 15px;
  font-weight: var(--ecco-fw-strong);
  line-height: 1.2;
  text-align: center;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
  user-select: none;
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease, box-shadow var(--ecco-dur) ease, transform var(--ecco-dur-fast) ease;
}
.ecco-btn:hover {
  border-color: var(--ecco-a-line);
  background: color-mix(in srgb, var(--ecco-a) 10%, var(--ecco-panel-2));
}
.ecco-btn:active {
  transform: translateY(1px);
}
.ecco-btn[disabled],
.ecco-btn[aria-disabled="true"] {
  opacity: 0.5;
  cursor: not-allowed;
  box-shadow: none;
  transform: none;
}
.ecco-btn--primary {
  border-color: transparent;
  background: var(--ecco-gradient-accent);
  color: var(--ecco-on-solid);
  box-shadow: 0 0 20px -4px var(--ecco-accent-glow);
}
.ecco-btn--primary:hover {
  border-color: transparent;
  background: var(--ecco-gradient-accent);
  filter: brightness(1.08);
}
.ecco-btn--primary[disabled],
.ecco-btn--primary[aria-disabled="true"],
.ecco-btn--feature[disabled],
.ecco-btn--feature[aria-disabled="true"] {
  border: 1px dashed var(--ecco-border-strong);
  background: var(--ecco-tile);
  color: var(--ecco-text-2);
  opacity: 1;
  filter: none;
  box-shadow: none;
}
.ecco-btn--tonal {
  border-color: var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-a-ink);
}
.ecco-btn--ghost {
  border-color: transparent;
  background: transparent;
  color: var(--ecco-a-ink);
}
.ecco-btn--danger {
  border-color: var(--ecco-alert-line);
  background: var(--ecco-alert-soft);
  color: var(--ecco-alert-ink);
}
.ecco-btn--lg {
  min-height: var(--ecco-tap-lg);
}
.ecco-btn--block {
  display: flex;
  width: 100%;
}
.ecco-btn--emergency {
  min-height: var(--ecco-tap-lg);
  width: 100%;
  border-color: var(--ecco-alert-solid);
  background: var(--ecco-alert-solid);
  color: var(--ecco-on-solid);
  font-size: 16px;
  font-weight: var(--ecco-fw-brand);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  box-shadow: 0 0 22px var(--ecco-alert-glow);
}
.ecco-btn--emergency:hover {
  border-color: var(--ecco-alert-solid);
  background: var(--ecco-alert-solid);
  filter: brightness(1.08);
}
.ecco-btn[aria-busy="true"] {
  cursor: progress;
  opacity: 0.8;
}
.ecco-seg {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: 1fr;
  gap: 4px;
  padding: 4px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-seg__opt {
  appearance: none;
  -webkit-appearance: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: var(--ecco-tap);
  padding: 0 12px;
  border-radius: 10px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--ecco-text-2);
  font-size: 14px;
  font-weight: var(--ecco-fw-strong);
  cursor: pointer;
  transition: background var(--ecco-dur) ease, color var(--ecco-dur) ease, border-color var(--ecco-dur) ease;
}
.ecco-seg__opt:hover {
  color: var(--ecco-text);
}
.ecco-seg__opt[aria-checked="true"],
.ecco-seg__opt[aria-pressed="true"] {
  border-color: var(--ecco-a-line);
  background: var(--ecco-panel-2);
  color: var(--ecco-text);
  box-shadow: var(--ecco-edge), 0 0 14px -4px var(--ecco-a-glow);
}
.ecco-switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  min-height: var(--ecco-tap);
}
.ecco-switch {
  appearance: none;
  -webkit-appearance: none;
  position: relative;
  flex: none;
  width: 52px;
  height: 32px;
  padding: 0;
  border-radius: 16px;
  border: 1px solid var(--ecco-border-strong);
  background: var(--ecco-track);
  cursor: pointer;
  transition: background var(--ecco-dur) ease, border-color var(--ecco-dur) ease;
}
.ecco-switch::before {
  content: "";
  position: absolute;
  inset: -6px -4px;
}
.ecco-switch::after {
  content: "";
  position: absolute;
  top: 3px;
  left: 3px;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #ffffff;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
  transition: transform var(--ecco-dur) var(--ecco-ease), background var(--ecco-dur) ease;
}
.ecco-switch[aria-checked="true"] {
  border-color: var(--ecco-a);
  background: color-mix(in srgb, var(--ecco-a) 55%, var(--ecco-track));
  box-shadow: 0 0 14px -3px var(--ecco-a-glow);
}
.ecco-switch[aria-checked="true"]::after {
  transform: translateX(20px);
}
.ecco-slider {
  --ecco-fill: 50%;
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: var(--ecco-tap);
  margin: 0;
  padding: 0;
  background: transparent;
  cursor: pointer;
}
.ecco-slider::-webkit-slider-runnable-track {
  height: 8px;
  border-radius: 4px;
  background: linear-gradient(90deg, var(--ecco-a) var(--ecco-fill), var(--ecco-track) var(--ecco-fill));
}
.ecco-slider::-moz-range-track {
  height: 8px;
  border-radius: 4px;
  background: var(--ecco-track);
}
.ecco-slider::-moz-range-progress {
  height: 8px;
  border-radius: 4px;
  background: var(--ecco-a);
}
.ecco-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 28px;
  height: 28px;
  margin-top: -10px;
  border-radius: 50%;
  border: 3px solid var(--ecco-a);
  background: var(--ecco-bg-top);
  box-shadow: 0 0 14px var(--ecco-a-glow);
}
.ecco-slider::-moz-range-thumb {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 3px solid var(--ecco-a);
  background: var(--ecco-bg-top);
  box-shadow: 0 0 14px var(--ecco-a-glow);
}
.ecco-details {
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-panel);
}
.ecco-details > summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  min-height: var(--ecco-tap);
  padding: 10px 14px;
  list-style: none;
  cursor: pointer;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-strong);
  color: var(--ecco-text);
}
.ecco-details > summary::-webkit-details-marker {
  display: none;
}
.ecco-details > summary .ecco-icon {
  transform: rotate(90deg);
  transition: transform var(--ecco-dur) ease;
}
.ecco-details[open] > summary .ecco-icon {
  transform: rotate(-90deg);
}
.ecco-details__body {
  padding: 0 14px 14px;
}
.ecco-kv {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--ecco-s-3);
  padding: 7px 0;
  border-bottom: 1px solid var(--ecco-hairline);
  font-size: var(--ecco-fs-sm);
}
.ecco-kv:last-child {
  border-bottom: 0;
}
.ecco-kv__k {
  min-width: 0;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-kv__v {
  flex: none;
  max-width: 60%;
  font-weight: var(--ecco-fw-strong);
  font-variant-numeric: tabular-nums;
  text-align: right;
  overflow-wrap: anywhere;
}
.ecco-flowline {
  position: relative;
  height: var(--ecco-flow-h, 26px);
}
.ecco-flow {
  position: absolute;
  inset: 0;
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
}
.ecco-flow__base {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 3;
  stroke-linecap: round;
  opacity: 0.29;
}
.ecco-flow__packets {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 3;
  stroke-linecap: round;
  stroke-dasharray: var(--ecco-dash-on, 7) calc(15 - var(--ecco-dash-on, 7));
  opacity: 0.92;
  filter: drop-shadow(0 0 3px var(--ecco-a-glow));
  animation: ecco-dash var(--ecco-flow-dur, 1.4s) linear infinite;
}
.ecco-flowline[data-dir="rev"] .ecco-flow__packets {
  animation-direction: reverse;
}
.ecco-flowline--idle .ecco-flow__base {
  opacity: 0.12;
}
.ecco-flowline--idle .ecco-flow__packets {
  animation-play-state: paused;
  opacity: 0;
}
.ecco-flowline__arrow {
  position: absolute;
  top: 50%;
  right: -2px;
  width: 14px;
  height: 14px;
  margin-top: -7px;
  fill: var(--ecco-a);
  opacity: 0;
}
.ecco-flowline[data-dir="rev"] .ecco-flowline__arrow {
  right: auto;
  left: -2px;
  transform: scaleX(-1);
}
.ecco-node {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px 8px 8px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-glass);
  border: 1.4px solid var(--ecco-a);
  box-shadow: 0 0 12px -2px var(--ecco-a-glow);
  color: var(--ecco-text);
}
.ecco-node--idle {
  border-color: var(--ecco-a-line);
  box-shadow: none;
}
.ecco-split {
  display: flex;
  gap: 3px;
  height: 14px;
}
.ecco-split > span {
  flex: var(--ecco-share, 1) 1 0;
  min-width: 4px;
  border-radius: 4px;
  background: var(--ecco-a);
  box-shadow: 0 0 10px -2px var(--ecco-a-glow);
}
.ecco-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 16px;
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
  font-size: var(--ecco-fs-caption);
  color: var(--ecco-text-2);
}
.ecco-legend li {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.ecco-legend i {
  width: 10px;
  height: 10px;
  border-radius: 3px;
  background: var(--ecco-a);
}
.ecco-skeleton {
  display: block;
  min-height: 1em;
  border-radius: 8px;
  background: linear-gradient(100deg, var(--ecco-tile) 30%, var(--ecco-panel-2) 50%, var(--ecco-tile) 70%);
  background-size: 220% 100%;
  animation: ecco-sheen 1.8s linear infinite;
}
:host([data-ecco-mode="geek"]) .ecco-tile,
[data-ecco-mode="geek"] .ecco-tile {
  min-height: 56px;
  padding: 8px 10px;
}
:host([data-ecco-mode="geek"]) .ecco-tile__value,
[data-ecco-mode="geek"] .ecco-tile__value {
  font-size: 15px;
}
:host([data-ecco-mode="geek"]) .ecco-kv,
[data-ecco-mode="geek"] .ecco-kv {
  padding: 4px 0;
  font-size: var(--ecco-fs-caption);
}
:host([data-ecco-mode="geek"]) .ecco-kv__k,
[data-ecco-mode="geek"] .ecco-kv__k {
  font-family: var(--ecco-font-mono);
}
:host([data-ecco-mode="geek"]) .ecco-hero,
[data-ecco-mode="geek"] .ecco-hero {
  gap: var(--ecco-s-3);
  padding: var(--ecco-s-4);
}
@keyframes ecco-breathe {
  0%, 100% { opacity: 0.42; }
  50% { opacity: 1; }
}
@keyframes ecco-orb {
  0% { transform: scale(0.85); opacity: 0.7; }
  100% { transform: scale(1.8); opacity: 0; }
}
@keyframes ecco-dash {
  to { stroke-dashoffset: -30; }
}
@keyframes ecco-sheen {
  from { background-position: 120% 0; }
  to { background-position: -120% 0; }
}
@property --ecco-n {
  syntax: "<integer>";
  inherits: false;
  initial-value: 0;
}
.ecco-count {
  --ecco-n: 0;
  transition: --ecco-n var(--ecco-dur-slow) var(--ecco-ease);
  counter-reset: ecco-n var(--ecco-n);
}
.ecco-count::after {
  content: counter(ecco-n);
}
@media (prefers-reduced-motion: reduce) {
  .ecco-hero[data-active]::after,
  .ecco-pill--live .ecco-pill__dot::after,
  .ecco-step--now .ecco-step__dot::after,
  .ecco-banner--loud .ecco-banner__icon::after,
  .ecco-progress[data-active] .ecco-progress__fill::after,
  .ecco-skeleton,
  .ecco-flow__packets {
    animation: none;
  }
  .ecco-hero[data-active]::after { opacity: 0.8; }
  .ecco-pill--live .ecco-pill__dot::after,
  .ecco-step--now .ecco-step__dot::after,
  .ecco-banner--loud .ecco-banner__icon::after,
  .ecco-progress[data-active] .ecco-progress__fill::after { opacity: 0; }
  .ecco-flow__packets { stroke-dasharray: none; opacity: 0.55; }
  .ecco-flowline__arrow { opacity: 0.95; }
  .ecco-flowline--idle .ecco-flowline__arrow { opacity: 0.12; }
  .ecco-ring__fill,
  .ecco-progress__fill,
  .ecco-switch::after,
  .ecco-count {
    transition: none;
  }
}
:host([data-ecco-motion="off"]) .ecco-hero[data-active]::after,
:host([data-ecco-motion="off"]) .ecco-pill--live .ecco-pill__dot::after,
:host([data-ecco-motion="off"]) .ecco-step--now .ecco-step__dot::after,
:host([data-ecco-motion="off"]) .ecco-banner--loud .ecco-banner__icon::after,
:host([data-ecco-motion="off"]) .ecco-progress[data-active] .ecco-progress__fill::after,
:host([data-ecco-motion="off"]) .ecco-skeleton,
:host([data-ecco-motion="off"]) .ecco-flow__packets,
[data-ecco-motion="off"] .ecco-hero[data-active]::after,
[data-ecco-motion="off"] .ecco-pill--live .ecco-pill__dot::after,
[data-ecco-motion="off"] .ecco-step--now .ecco-step__dot::after,
[data-ecco-motion="off"] .ecco-banner--loud .ecco-banner__icon::after,
[data-ecco-motion="off"] .ecco-progress[data-active] .ecco-progress__fill::after,
[data-ecco-motion="off"] .ecco-skeleton,
[data-ecco-motion="off"] .ecco-flow__packets {
  animation: none;
}
:host([data-ecco-motion="off"]) .ecco-hero[data-active]::after,
[data-ecco-motion="off"] .ecco-hero[data-active]::after { opacity: 0.8; }
:host([data-ecco-motion="off"]) .ecco-pill--live .ecco-pill__dot::after,
:host([data-ecco-motion="off"]) .ecco-step--now .ecco-step__dot::after,
:host([data-ecco-motion="off"]) .ecco-banner--loud .ecco-banner__icon::after,
:host([data-ecco-motion="off"]) .ecco-progress[data-active] .ecco-progress__fill::after,
[data-ecco-motion="off"] .ecco-pill--live .ecco-pill__dot::after,
[data-ecco-motion="off"] .ecco-step--now .ecco-step__dot::after,
[data-ecco-motion="off"] .ecco-banner--loud .ecco-banner__icon::after,
[data-ecco-motion="off"] .ecco-progress[data-active] .ecco-progress__fill::after { opacity: 0; }
:host([data-ecco-motion="off"]) .ecco-flow__packets,
[data-ecco-motion="off"] .ecco-flow__packets { stroke-dasharray: none; opacity: 0.55; }
:host([data-ecco-motion="off"]) .ecco-flowline__arrow,
[data-ecco-motion="off"] .ecco-flowline__arrow { opacity: 0.95; }
:host([data-ecco-motion="off"]) .ecco-flowline--idle .ecco-flowline__arrow,
[data-ecco-motion="off"] .ecco-flowline--idle .ecco-flowline__arrow { opacity: 0.12; }
:host([data-ecco-motion="off"]) .ecco-ring__fill,
:host([data-ecco-motion="off"]) .ecco-progress__fill,
:host([data-ecco-motion="off"]) .ecco-switch::after,
:host([data-ecco-motion="off"]) .ecco-count,
[data-ecco-motion="off"] .ecco-ring__fill,
[data-ecco-motion="off"] .ecco-progress__fill,
[data-ecco-motion="off"] .ecco-switch::after,
[data-ecco-motion="off"] .ecco-count {
  transition: none;
}
.ecco-dock,
.ecco-scene-chrome {
  --ecco-text-2: var(--ecco-dock-text-2);
}
.ecco-dock {
  position: relative;
  container-type: inline-size;
  box-sizing: border-box;
  min-width: 0;
  padding: var(--ecco-s-4);
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-dock-border);
  background: linear-gradient(165deg, var(--ecco-dock-fill-1), var(--ecco-dock-fill-2));
  -webkit-backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
  backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
  box-shadow: var(--ecco-edge), 0 20px 44px -18px rgba(0, 0, 0, 0.65);
  color: var(--ecco-text);
}
.ecco-dock::before {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  z-index: 0;
  background: radial-gradient(110% 80% at 0% 0%, color-mix(in srgb, var(--ecco-a) var(--ecco-dock-tint), transparent) 0%, transparent 62%);
}
.ecco-dock::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  pointer-events: none;
  z-index: 0;
  background: linear-gradient(0deg, color-mix(in srgb, rgb(var(--ecco-scene-lamp)) var(--ecco-dock-leak), transparent) 0%, transparent 34%);
}
.ecco-dock > * {
  position: relative;
  z-index: 1;
}
.ecco-dock--live {
  border-color: var(--ecco-a-line);
  box-shadow: var(--ecco-edge), 0 20px 44px -18px rgba(0, 0, 0, 0.65), 0 0 40px -16px var(--ecco-a-glow);
}
.ecco-dock__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--ecco-s-3);
  margin-bottom: var(--ecco-s-3);
  min-width: 0;
}
.ecco-dock__titles {
  flex: 1 1 auto;
  min-width: 0;
}
.ecco-dock__title {
  margin: 0;
  font-size: 17px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.01em;
  line-height: 1.2;
}
.ecco-lip {
  position: relative;
  z-index: 3;
  margin-top: calc(var(--ecco-lip) * -1);
}
@container (max-width: 639px) {
  .ecco-lip {
    margin-top: calc(var(--ecco-lip-narrow) * -1);
  }
}
.ecco-strip {
  position: relative;
  container-type: inline-size;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) minmax(0, 330px);
  align-items: center;
  gap: 8px 18px;
  padding: 12px 14px;
  border-radius: var(--ecco-r-panel);
  border: 1px solid var(--ecco-a-line);
  background: linear-gradient(165deg, var(--ecco-panel-2), var(--ecco-panel)), var(--ecco-page);
  box-shadow: var(--ecco-edge), 0 0 40px -18px var(--ecco-a-glow);
  color: var(--ecco-text);
  font-family: var(--ecco-font);
}
.ecco-strip[data-surface="scene"] {
  background: linear-gradient(165deg, var(--ecco-strip-fill-1), var(--ecco-strip-fill-2));
  -webkit-backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
  backdrop-filter: blur(var(--ecco-blur-dock)) saturate(1.25);
}
.ecco-strip--calm {
  grid-template-columns: auto minmax(0, 1fr);
  min-height: 64px;
  padding: 10px 14px;
}
.ecco-strip--loud {
  border-width: 2px;
  border-color: var(--ecco-a);
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 22%, var(--ecco-bg-mid)), var(--ecco-bg-mid) 70%);
  box-shadow: 0 0 0 1px var(--ecco-a-soft), 0 0 46px -10px var(--ecco-a-glow);
}
.ecco-strip--loud::before {
  content: "";
  position: absolute;
  left: -2px;
  top: -2px;
  bottom: -2px;
  width: 9px;
  border-radius: 20px 0 0 20px;
  background: var(--ecco-a);
  box-shadow: 0 0 22px var(--ecco-a-glow);
}
.ecco-strip__body {
  display: grid;
  gap: 3px;
  min-width: 0;
}
.ecco-strip__level {
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ecco-a-ink);
  line-height: 1.2;
}
.ecco-strip__title {
  margin: 0;
  font-size: var(--ecco-fs-lg);
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.015em;
  line-height: 1.2;
  overflow-wrap: anywhere;
}
.ecco-strip__text {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-strip--loud .ecco-strip__title {
  font-size: 21px;
}
.ecco-strip--loud .ecco-strip__text {
  font-size: var(--ecco-fs-base);
  color: var(--ecco-text);
}
.ecco-strip__chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
}
.ecco-orb {
  position: relative;
  flex: none;
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border-radius: 50%;
  color: var(--ecco-on-solid);
  background: radial-gradient(circle at 34% 28%, color-mix(in srgb, var(--ecco-a) 55%, #ffffff) 0%, var(--ecco-a) 52%, color-mix(in srgb, var(--ecco-a) 62%, #000000) 100%);
  box-shadow: 0 0 0 4px var(--ecco-a-soft), 0 0 24px var(--ecco-a-glow);
}
.ecco-orb::after {
  content: "";
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--ecco-a);
  opacity: 0.5;
  animation: ecco-orb 2.6s ease-out infinite;
}
.ecco-strip--calm .ecco-orb::after {
  animation-duration: 4.2s;
}
.ecco-strip--loud .ecco-orb::after {
  animation-duration: 1.2s;
}
.ecco-strip .ecco-emergency {
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
  padding: 10px;
  border-radius: var(--ecco-r-sub);
  min-width: 0;
}
.ecco-emergency__label {
  margin: 0;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--ecco-alert-ink);
}
@container (max-width: 639px) {
  .ecco-strip,
  .ecco-strip--calm {
    grid-template-columns: auto minmax(0, 1fr);
  }
  .ecco-strip .ecco-emergency,
  .ecco-strip__chips {
    grid-column: 1 / -1;
  }
}
.ecco-metric {
  position: relative;
  display: grid;
  gap: 3px;
  align-content: start;
  min-width: 0;
  padding: 10px 12px 10px 14px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-metric::before {
  content: "";
  position: absolute;
  left: 5px;
  top: 11px;
  bottom: 11px;
  width: 2px;
  border-radius: 2px;
  background: var(--ecco-a);
  box-shadow: 0 0 8px var(--ecco-a-glow);
}
.ecco-metric__top {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 2px 8px;
  min-width: 0;
}
.ecco-metric__label {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.2;
  color: var(--ecco-text-2);
}
.ecco-kind {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  line-height: 1.2;
  color: var(--ecco-text-2);
  font-style: italic;
}
.ecco-metric__value {
  font-size: 24px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-num);
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}
.ecco-metric__value .ecco-unit {
  font-size: 0.6em;
}
.ecco-metric__sub {
  font-size: var(--ecco-fs-caption);
  line-height: 1.3;
  color: var(--ecco-text-2);
}
.ecco-metric--lg .ecco-metric__value {
  font-size: clamp(30px, 7cqi, 44px);
  letter-spacing: -0.03em;
}
.ecco-metric--na .ecco-metric__value {
  font-size: clamp(20px, 6.2cqi, 30px);
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
  color: var(--ecco-state-unknown);
}
.ecco-metrics {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
@container (min-width: 440px) {
  .ecco-metrics--3 {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
.ecco-gauge {
  position: relative;
  flex: none;
  width: var(--ecco-gauge-size, 220px);
  height: var(--ecco-gauge-size, 220px);
}
.ecco-gauge > svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
}
.ecco-gauge__track {
  fill: none;
  stroke: var(--ecco-track);
  stroke-width: 9;
  stroke-linecap: round;
}
.ecco-gauge__fill {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 9;
  stroke-linecap: round;
  stroke-dasharray: var(--ecco-p, 0) 100;
  filter: drop-shadow(0 0 5px var(--ecco-a-glow));
  transition: stroke-dasharray var(--ecco-dur-slow) var(--ecco-ease);
}
.ecco-gauge__pred {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: 9;
  stroke-linecap: butt;
  stroke-dasharray: 1.3 1.5;
  opacity: 0.85;
}
.ecco-gauge__tick {
  stroke: var(--ecco-text-3);
  stroke-width: 1.4;
  stroke-linecap: round;
  opacity: 0.7;
}
.ecco-gauge__tick[data-major] {
  stroke-width: 2.2;
  opacity: 1;
}
.ecco-gauge__tick[data-lit] {
  stroke: var(--ecco-a);
  opacity: 1;
}
.ecco-gauge__flag-line {
  stroke: var(--ecco-text);
  stroke-width: 2.6;
  stroke-linecap: round;
}
.ecco-gauge__flag-box {
  fill: var(--ecco-text);
}
.ecco-gauge__flag-text {
  fill: var(--ecco-on-solid);
  font-size: 12px;
  font-weight: var(--ecco-fw-num);
  text-anchor: middle;
  dominant-baseline: central;
}
.ecco-gauge__label {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  gap: 2px;
  text-align: center;
}
.ecco-gauge__value {
  font-size: calc(var(--ecco-gauge-size, 220px) * 0.26);
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.03em;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-gauge__cap {
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  color: var(--ecco-text-2);
}
.ecco-ring--target svg .tick {
  stroke: var(--ecco-text);
  stroke-width: 2.6;
  stroke-linecap: round;
}
.ecco-ring--target svg .pred {
  fill: none;
  stroke: var(--ecco-a);
  stroke-width: var(--ecco-ring-w, 5.5);
  stroke-dasharray: 1.3 1.5;
  opacity: 0.9;
}
.ecco-win {
  position: relative;
  padding: 26px 0 36px;
  --a: 8;
  --b: 92;
  --n: 36;
  --p: 56;
  --d: 92;
}
.ecco-win__track {
  position: relative;
  height: 14px;
  border-radius: 8px;
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
}
.ecco-win__open {
  position: absolute;
  top: -4px;
  bottom: -4px;
  left: calc(var(--a) * 1%);
  width: calc((var(--b) - var(--a)) * 1%);
  border-radius: 11px;
  border: 1.5px dashed var(--ecco-gentle-line);
  pointer-events: none;
}
.ecco-win__done {
  position: absolute;
  top: 0;
  bottom: 0;
  left: calc(var(--a) * 1%);
  width: calc((var(--n) - var(--a)) * 1%);
  border-radius: 8px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-gentle) 55%, transparent), var(--ecco-gentle));
  box-shadow: 0 0 14px var(--ecco-gentle-glow);
}
.ecco-win__pred {
  position: absolute;
  top: 0;
  bottom: 0;
  left: calc(var(--n) * 1%);
  width: calc((var(--p) - var(--n)) * 1%);
  border-radius: 0 8px 8px 0;
  background: repeating-linear-gradient(135deg, var(--ecco-gentle-line) 0 4px, transparent 4px 8px);
}
.ecco-win__mk {
  position: absolute;
  top: 0;
  height: 14px;
  width: 0;
  left: calc(var(--at) * 1%);
}
.ecco-win__now::before {
  content: "";
  position: absolute;
  left: -1.5px;
  top: -8px;
  width: 3px;
  height: 30px;
  border-radius: 2px;
  background: var(--ecco-text);
  box-shadow: 0 0 0 1px var(--ecco-bg-mid), 0 0 10px var(--ecco-gentle-glow);
}
.ecco-win__est::before {
  content: "";
  position: absolute;
  left: -7px;
  top: 0;
  width: 14px;
  height: 14px;
  transform: rotate(45deg);
  border-radius: 3px;
  background: var(--ecco-bg-top);
  border: 2px solid var(--ecco-gentle);
  box-shadow: 0 0 10px var(--ecco-gentle-glow);
}
.ecco-win__dead::before {
  content: "";
  position: absolute;
  left: -1px;
  top: -10px;
  width: 2px;
  height: 34px;
  background: var(--ecco-text-2);
}
.ecco-win__dead::after {
  content: "";
  position: absolute;
  left: 1px;
  top: -10px;
  width: 12px;
  height: 9px;
  background: var(--ecco-text-2);
  clip-path: polygon(0 0, 100% 50%, 0 100%);
}
.ecco-win__lab {
  position: absolute;
  transform: translateX(-50%);
  white-space: nowrap;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-strong);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-win__lab--above { bottom: calc(100% + 10px); }
.ecco-win__lab--below { top: calc(100% + 11px); }
.ecco-win__lab--r { transform: translateX(-100%); }
.ecco-win__lab--l { transform: none; }
.ecco-win__now .ecco-win__lab {
  bottom: calc(100% + 12px);
  padding: 3px 7px;
  border-radius: var(--ecco-r-chip);
  background: var(--ecco-border-strong);
  color: var(--ecco-text);
}
.ecco-win__est .ecco-win__lab { color: var(--ecco-gentle-ink); }
.ecco-win__dead .ecco-win__lab { color: var(--ecco-text-2); }
.ecco-win__edge {
  position: absolute;
  top: calc(100% + 11px);
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-label);
  color: var(--ecco-text-2);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.ecco-win__ticks {
  position: absolute;
  left: 0;
  right: 0;
  top: 20px;
  height: 8px;
  pointer-events: none;
}
.ecco-win__ticks i {
  position: absolute;
  top: 0;
  width: 1px;
  height: 7px;
  background: var(--ecco-text-3);
  opacity: 0.8;
  left: calc(var(--at) * 1%);
}
.ecco-meter {
  display: grid;
  gap: 6px;
}
.ecco-meter__row {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 2px 12px;
  font-size: var(--ecco-fs-sm);
  color: var(--ecco-text-2);
}
.ecco-meter__row b {
  color: var(--ecco-text);
  font-size: var(--ecco-fs-lg);
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
}
.ecco-meter__bar {
  position: relative;
  height: 10px;
  border-radius: 6px;
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
  overflow: visible;
}
.ecco-meter__fill {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: calc(var(--ecco-v, 0) * 1%);
  max-width: 100%;
  border-radius: 6px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-import) 55%, transparent), var(--ecco-import));
}
.ecco-meter__limit {
  position: absolute;
  right: -1px;
  top: -5px;
  bottom: -5px;
  width: 3px;
  border-radius: 2px;
  background: var(--ecco-alert);
  box-shadow: 0 0 8px var(--ecco-alert-glow);
}
.ecco-protect {
  display: grid;
  gap: 0 28px;
  grid-template-columns: minmax(0, 1fr);
}
.ecco-protect__item {
  display: grid;
  grid-template-columns: 30px minmax(0, 1fr);
  gap: 10px;
  align-items: start;
  padding: 8px 0;
  border-bottom: 1px solid var(--ecco-hairline);
}
.ecco-protect__item:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}
.ecco-protect__item:first-child {
  padding-top: 0;
}
.ecco-protect__item .ecco-icon-badge {
  --ecco-badge: 30px;
}
.ecco-protect__text {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-protect__text b {
  color: var(--ecco-text);
  font-weight: var(--ecco-fw-strong);
}
@container (min-width: 640px) {
  .ecco-protect {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .ecco-protect__item {
    border-bottom: 0;
    padding: 0 0 8px;
  }
}
@container (min-width: 1000px) {
  .ecco-protect {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
  .ecco-protect__item {
    padding: 0;
  }
}
.ecco-nav-tiles {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: minmax(0, 1fr);
}
@container (min-width: 480px) {
  .ecco-nav-tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@container (min-width: 880px) {
  .ecco-nav-tiles {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
.ecco-nav-tile {
  appearance: none;
  -webkit-appearance: none;
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr) 14px;
  gap: 10px;
  align-items: center;
  min-height: 64px;
  padding: 10px 12px;
  border-radius: var(--ecco-r-sub);
  border: 1px solid var(--ecco-border);
  background: var(--ecco-tile);
  color: var(--ecco-text);
  text-align: left;
  font: inherit;
  cursor: pointer;
  text-decoration: none;
  -webkit-tap-highlight-color: transparent;
}
.ecco-nav-tile:hover {
  border-color: var(--ecco-a-line);
  background: var(--ecco-a-soft);
}
.ecco-nav-tile__title {
  font-size: var(--ecco-fs-base);
  font-weight: var(--ecco-fw-num);
  line-height: 1.2;
}
.ecco-nav-tile__line {
  display: block;
  margin-top: 2px;
  font-size: var(--ecco-fs-caption);
  line-height: 1.3;
  color: var(--ecco-text-2);
  overflow-wrap: anywhere;
}
.ecco-nav-tile > .ecco-icon:last-child {
  color: var(--ecco-text-2);
}
.ecco-master {
  padding: 0;
  overflow: hidden;
}
.ecco-master__head {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  grid-template-areas: "b t c" "b m c";
  column-gap: 12px;
  align-items: center;
  padding: 14px 14px 14px 16px;
  min-height: 76px;
}
.ecco-master__b { grid-area: b; }
.ecco-master__title {
  grid-area: t;
  align-self: end;
  margin: 0;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-a-ink);
  line-height: 1.2;
}
.ecco-master__main { grid-area: m; align-self: start; min-width: 0; }
.ecco-master__ctl { grid-area: c; display: flex; align-items: center; gap: var(--ecco-s-2); }
.ecco-master__headline {
  margin: 2px 0 0;
  font-size: var(--ecco-fs-md);
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.01em;
  line-height: 1.25;
}
.ecco-master__sub {
  margin: 2px 0 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-master__x {
  appearance: none;
  -webkit-appearance: none;
  display: grid;
  place-items: center;
  width: var(--ecco-tap);
  height: var(--ecco-tap);
  padding: 0;
  border-radius: var(--ecco-r-field);
  border: 1px solid var(--ecco-border-strong);
  background: var(--ecco-tile);
  color: var(--ecco-text);
  cursor: pointer;
}
.ecco-master__x .ecco-icon {
  transition: transform var(--ecco-dur) ease;
  transform: rotate(90deg);
}
.ecco-master[data-open] .ecco-master__x .ecco-icon {
  transform: rotate(-90deg);
}
.ecco-master__body {
  display: grid;
  gap: var(--ecco-s-4);
  padding: 4px 16px 16px;
  border-top: 1px solid var(--ecco-hairline);
}
.ecco-master__body > :first-child {
  margin-top: var(--ecco-s-3);
}
@container (max-width: 639px) {
  .ecco-master__head {
    grid-template-areas: "b t c" "m m m";
    row-gap: var(--ecco-s-2);
  }
  .ecco-master__title { align-self: center; }
}
.ecco-field {
  display: grid;
  gap: 4px;
}
.ecco-field__row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
}
.ecco-field__k {
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-label);
  color: var(--ecco-text-2);
}
.ecco-field__v {
  font-size: var(--ecco-fs-md);
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
}
.ecco-field__v .ecco-unit {
  font-size: 0.8em;
}
.ecco-slider-wrap {
  position: relative;
}
.ecco-slider__mark {
  position: absolute;
  left: calc(var(--ecco-mark, 0) * 1%);
  top: 50%;
  width: 3px;
  height: 22px;
  margin-top: -11px;
  border-radius: 2px;
  background: var(--ecco-warn);
  box-shadow: 0 0 8px var(--ecco-warn-glow);
  pointer-events: none;
}
.ecco-bar {
  position: relative;
  height: 12px;
  border-radius: 6px;
  background: var(--ecco-track);
  box-shadow: inset 0 0 0 1px var(--ecco-hairline);
  overflow: hidden;
}
.ecco-bar > i {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: calc(var(--v, 0) * 1%);
  border-radius: 6px;
  background: linear-gradient(90deg, color-mix(in srgb, var(--ecco-a) 55%, transparent), var(--ecco-a));
  box-shadow: 0 0 12px var(--ecco-a-glow);
}
.ecco-timebox {
  display: grid;
  gap: var(--ecco-s-2);
  padding: var(--ecco-s-3);
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-held {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 10px 12px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-warn-soft);
  border: 1px solid var(--ecco-warn-line);
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
}
.ecco-held > .ecco-icon {
  flex: none;
  margin-top: 1px;
  color: var(--ecco-warn-ink);
}
.ecco-refuse {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 10px 12px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-alert-soft);
  border: 1px solid var(--ecco-alert-line);
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
}
.ecco-refuse > .ecco-icon {
  flex: none;
  margin-top: 1px;
  color: var(--ecco-alert-ink);
}
.ecco-ctl {
  display: grid;
  gap: var(--ecco-s-2);
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.ecco-ctl > .ecco-btn {
  width: 100%;
  padding: 0 10px;
}
.ecco-ctl__note {
  grid-column: 1 / -1;
  margin: 0;
  font-size: var(--ecco-fs-caption);
  line-height: 1.4;
  color: var(--ecco-text-2);
}
.ecco-strat {
  display: grid;
  gap: var(--ecco-s-4);
  align-content: start;
}
.ecco-strat__date {
  margin: 0;
  font-size: var(--ecco-fs-caption);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-a-ink);
}
.ecco-strat__h {
  margin: 2px 0 0;
  font-size: 21px;
  font-weight: var(--ecco-fw-num);
  letter-spacing: -0.02em;
  line-height: 1.2;
}
.ecco-strat__row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
}
.ecco-advice-bar {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: var(--ecco-s-3);
  align-items: center;
  padding: 10px 14px;
  border-radius: var(--ecco-r-sub);
  background: color-mix(in srgb, var(--ecco-gentle) 12%, var(--ecco-dock-solid));
  border: 1px solid var(--ecco-gentle-line);
}
.ecco-advice-bar p {
  margin: 0;
  font-size: var(--ecco-fs-sm);
  line-height: 1.4;
}
.ecco-lanes .ecco-timeline__track {
  height: 26px;
}
.ecco-lane-empty {
  position: absolute;
  inset: 0;
  z-index: 0;
  display: flex;
  align-items: center;
  padding-left: 10px;
  font-size: var(--ecco-fs-caption);
  color: var(--ecco-text-2);
}
.ecco-sec {
  display: grid;
  gap: var(--ecco-s-2);
}
.ecco-sec__h {
  margin: 0;
  font-size: var(--ecco-fs-eyebrow);
  font-weight: var(--ecco-fw-num);
  letter-spacing: var(--ecco-ls-eyebrow);
  text-transform: uppercase;
  color: var(--ecco-text-2);
}
.ecco-whylist {
  margin: 0;
  padding: 0 0 0 18px;
  display: grid;
  gap: 6px;
  font-size: var(--ecco-fs-sm);
  line-height: 1.45;
  color: var(--ecco-text-2);
}
.ecco-whylist b {
  color: var(--ecco-text);
  font-weight: var(--ecco-fw-strong);
}
.ecco-chart {
  display: grid;
  gap: var(--ecco-s-3);
}
.ecco-chart__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--ecco-s-3);
}
.ecco-chart__titles {
  flex: 1 1 200px;
  min-width: 0;
}
.ecco-nav {
  display: inline-flex;
  gap: var(--ecco-s-2);
}
.ecco-nav > .ecco-btn {
  min-width: var(--ecco-tap);
  padding: 0;
}
.ecco-periods {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 4px;
  padding: 4px;
  border-radius: var(--ecco-r-sub);
  background: var(--ecco-tile);
  border: 1px solid var(--ecco-border);
}
.ecco-periods .ecco-seg__opt {
  padding: 0 6px;
  font-size: var(--ecco-fs-sm);
  white-space: nowrap;
}
@container (min-width: 640px) {
  .ecco-periods {
    grid-auto-flow: column;
    grid-auto-columns: 1fr;
    grid-template-columns: none;
  }
}
.ecco-svgbox {
  position: relative;
  border-radius: var(--ecco-r-sub);
  background: linear-gradient(180deg, var(--ecco-tile), transparent);
  border: 1px solid var(--ecco-border);
  overflow: hidden;
}
.ecco-svgbox > svg {
  display: block;
  width: 100%;
  height: auto;
}
.ecco-live {
  display: flex;
  flex-wrap: wrap;
  gap: var(--ecco-s-2);
}
.ecco-livechip {
  appearance: none;
  -webkit-appearance: none;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: var(--ecco-tap);
  padding: 4px 14px 4px 10px;
  border-radius: var(--ecco-r-chip);
  border: 1px solid var(--ecco-a-line);
  background: var(--ecco-a-soft);
  color: var(--ecco-text);
  font: inherit;
  font-size: var(--ecco-fs-sm);
  font-weight: var(--ecco-fw-label);
  cursor: pointer;
}
.ecco-livechip i {
  flex: none;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--ecco-a);
  box-shadow: 0 0 10px var(--ecco-a);
}
.ecco-livechip i[data-dash] {
  width: 14px;
  height: 0;
  border-radius: 2px;
  border-top: 2.5px dashed var(--ecco-a);
  background: none;
  box-shadow: none;
}
.ecco-livechip b {
  font-weight: var(--ecco-fw-num);
  font-variant-numeric: tabular-nums;
}
.ecco-livechip[aria-pressed="false"] {
  opacity: 0.55;
  background: transparent;
  border-style: dashed;
}
.ecco-ptip {
  position: absolute;
  z-index: 2;
  padding: 10px 12px;
  border-radius: var(--ecco-r-tile);
  background: var(--ecco-dock-fill-2);
  border: 1px solid var(--ecco-border-strong);
  box-shadow: var(--ecco-shadow-pop);
  font-size: var(--ecco-fs-caption);
  line-height: 1.5;
  color: var(--ecco-text);
  pointer-events: none;
}
.ecco-ptip div {
  display: flex;
  justify-content: space-between;
  gap: 14px;
}
.ecco-ptip b {
  font-variant-numeric: tabular-nums;
}
.ecco-ptip i {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
}
.ecco-ov-window {
  fill: var(--ecco-gentle-soft);
  stroke: var(--ecco-gentle-line);
  stroke-dasharray: 5 4;
}
.ecco-ov-rest {
  fill: var(--ecco-gentle-line);
  opacity: 0.55;
}
.ecco-ov-solar {
  fill: none;
  stroke: var(--ecco-solar);
  stroke-width: 2;
  stroke-dasharray: 4 5;
  opacity: 0.8;
}
.ecco-ov-soc {
  fill: none;
  stroke: var(--ecco-text);
  stroke-width: 2;
  stroke-dasharray: 7 5;
}
.ecco-ov-target {
  fill: var(--ecco-bg-top);
  stroke: var(--ecco-gentle);
  stroke-width: 2.5;
}
.ecco-btn--feature {
  border-color: transparent;
  background: var(--ecco-feature-fill);
  color: var(--ecco-on-solid);
  box-shadow: 0 0 18px -6px var(--ecco-a-glow);
}
.ecco-btn--feature:hover {
  border-color: transparent;
  background: var(--ecco-feature-fill);
  filter: brightness(1.08);
}
.ecco-dock .ecco-btn[disabled],
.ecco-dock .ecco-btn[aria-disabled="true"] {
  color: var(--ecco-dock-text-2);
}
:host([data-ecco-density="wall"]) .ecco-metric__value,
[data-ecco-density="wall"] .ecco-metric__value {
  font-size: calc(32px * var(--ecco-wall-k));
}
:host([data-ecco-density="wall"]) .ecco-metric__label,
:host([data-ecco-density="wall"]) .ecco-metric__sub,
:host([data-ecco-density="wall"]) .ecco-kind,
[data-ecco-density="wall"] .ecco-metric__label,
[data-ecco-density="wall"] .ecco-metric__sub,
[data-ecco-density="wall"] .ecco-kind {
  font-size: 14px;
}
:host([data-ecco-perf="low"]) .ecco-dock,
:host([data-ecco-perf="low"]) .ecco-strip[data-surface="scene"],
:host([data-ecco-perf="low"]) .ecco-ptip,
[data-ecco-perf="low"] .ecco-dock,
[data-ecco-perf="low"] .ecco-strip[data-surface="scene"],
[data-ecco-perf="low"] .ecco-ptip {
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
  background: var(--ecco-dock-solid);
}
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .ecco-dock,
  .ecco-strip[data-surface="scene"],
  .ecco-ptip {
    background: var(--ecco-dock-solid);
  }
}
@media (prefers-reduced-transparency: reduce) {
  .ecco-dock,
  .ecco-strip[data-surface="scene"],
  .ecco-ptip {
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
    background: var(--ecco-dock-solid);
  }
}
@media (prefers-reduced-motion: reduce) {
  .ecco-orb::after { animation: none; opacity: 0; }
  .ecco-gauge__fill,
  .ecco-master__x .ecco-icon { transition: none; }
}
:host([data-ecco-motion="off"]) .ecco-orb::after,
[data-ecco-motion="off"] .ecco-orb::after { animation: none; opacity: 0; }
:host([data-ecco-motion="off"]) .ecco-gauge__fill,
:host([data-ecco-motion="off"]) .ecco-master__x .ecco-icon,
[data-ecco-motion="off"] .ecco-gauge__fill,
[data-ecco-motion="off"] .ecco-master__x .ecco-icon { transition: none; }
`;
// <ecco-design:end>

/** Card-specific rules, tokens only (UI_SPEC I14: no raw colour, no Home Assistant text or surface variable). */
const CARD_CSS = `
:host{display:block}
.ecco-scope{display:block;container-type:inline-size}
.ecco-chart{padding:var(--ecco-s-1)}
.ecco-chart__titles .ecco-eyebrow{margin:0}
.plabel{margin:0;font-size:var(--ecco-fs-lg);font-weight:var(--ecco-fw-num);letter-spacing:-.015em}
.presets{margin:0}
/* six periods: two rows of three on a phone-wide card (six 26 px words overlapped at 390 px in the render rig), one row from 600 px */
.ecco-periods{grid-auto-flow:row;grid-template-columns:repeat(3,minmax(0,1fr))}
.ecco-periods .ecco-seg__opt{min-width:44px;white-space:nowrap}
@container (min-width:600px){.ecco-periods{grid-template-columns:repeat(6,minmax(0,1fr))}}
.chartwrap{position:relative}
.ecco-svgbox svg{touch-action:pan-y}
.axis text{font-size:12px;fill:var(--ecco-text-2)}
.axis text.unit{font-size:12px}
.grid line{stroke:var(--ecco-hairline)}
.zero{stroke:var(--ecco-border-strong)}
.now{stroke:var(--ecco-text-2);stroke-dasharray:3 3}
.nowt{font-size:12px;fill:var(--ecco-text-2)}
.cross{stroke:var(--ecco-text-2)}
.soc-axis{fill:var(--ecco-text-2)}
.tip{position:absolute;pointer-events:none;z-index:2;min-width:140px;max-width:min(220px,calc(100% - 8px));padding:var(--ecco-s-2) var(--ecco-s-3);border-radius:var(--ecco-r-tile);font-size:var(--ecco-fs-caption);line-height:1.5;
  background:var(--ecco-dock-fill-2);border:1px solid var(--ecco-border-strong);box-shadow:var(--ecco-shadow-pop);color:var(--ecco-text)}
.tip b{display:block;margin-bottom:2px}
.tip i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}
.signs{font-size:var(--ecco-fs-caption);line-height:1.4;color:var(--ecco-text-2);margin:0}
.sg-short{display:none}
.defn{font-size:var(--ecco-fs-caption);line-height:1.4;color:var(--ecco-text-2);margin:0}
.totals{display:grid;grid-template-columns:repeat(auto-fit,minmax(104px,1fr));gap:var(--ecco-s-2)}
.tot small{display:block;font-size:var(--ecco-fs-caption);color:var(--ecco-text-2);margin-top:2px}
/* a phone-wide card (L4-C6): the legend as three columns, the signs as one short line, the totals as two columns; every tap target stays 44 px */
@container (max-width:419px){
  .ecco-live{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}
  /* K1 (F4): the chip's contents WRAP (mark and name on one line, the value under them) instead of centring a row wider than the chip, which pushed the mark 2.5 px out of its own button at 390 px */
  .ecco-live .ecco-livechip{min-width:0;white-space:normal;justify-content:center;text-align:center;flex-wrap:wrap;gap:2px 6px;padding:4px 6px}
  .sg-full{display:none}
  .sg-short{display:inline}
  .totals{grid-template-columns:repeat(2,minmax(0,1fr))}
}
.tot{padding:var(--ecco-s-2) var(--ecco-s-3);border-radius:var(--ecco-r-tile);background:var(--ecco-tile);border:1px solid var(--ecco-border)}
.tot span{display:block;font-size:var(--ecco-fs-eyebrow);letter-spacing:.08em;text-transform:uppercase;color:var(--ecco-text-2)}
.tot b{display:block;font-size:var(--ecco-fs-md);margin-top:2px;font-variant-numeric:tabular-nums}
.status{font-size:var(--ecco-fs-caption);line-height:1.45;color:var(--ecco-text-2)}
.status.warn{color:var(--ecco-warn-ink)}
.empty{display:grid;place-items:center;min-height:160px;color:var(--ecco-text-2);font-size:var(--ecco-fs-base);text-align:center;padding:0 var(--ecco-s-4)}
.ecco-cfgerr{margin:0;padding:var(--ecco-s-3) var(--ecco-s-4);border-radius:var(--ecco-r-sub);border:1px solid var(--ecco-warn-line);background:var(--ecco-warn-soft);color:var(--ecco-warn-ink);font-size:var(--ecco-fs-sm)}
`;
export const STYLE = `${DESIGN_CSS}\n${CARD_CSS}`;

/** The name of a series in the legend and the tooltip: the Level of the long views is an average of each day (or month), and says so (L4-C4). */
export function seriesName(s, model) {
  if (s.key === 'soc' && model && model.mode === 'energy') return model.period && model.period.kind === 'year' ? 'Level (month average)' : 'Level (day average)';
  return s.name;
}

export function renderSvg(model, width = 640, height = chartHeight(width)) {
  const g = buildChart(model, width, height);
  const p = g.plot;
  const parts = [];
  parts.push(`<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(model.ariaLabel || 'Power flow chart')}" data-part="svg">`);
  parts.push('<g class="grid">');
  for (const t of g.ticksP) parts.push(`<line x1="${p.l}" x2="${p.r}" y1="${t.y.toFixed(1)}" y2="${t.y.toFixed(1)}"/>`);
  parts.push('</g><g class="axis">');
  for (const t of g.ticksP) {
    const lab = model.mode === 'energy' ? `${t.v}` : Math.abs(t.v) >= 1000 ? `${t.v / 1000}k` : `${t.v}`;
    parts.push(`<text x="${p.l - 6}" y="${(t.y + 3.5).toFixed(1)}" text-anchor="end">${esc(lab)}</text>`);
  }
  // on a phone the Level axis keeps a narrow margin: the unit sign is written once at its top, not after every number (the numbers are 0 to 100 either way)
  const lean = g.ticksS.length > 0 && width < PHONE_W;
  for (const t of g.ticksS) parts.push(`<text x="${p.r + 6}" y="${(t.y + 3.5).toFixed(1)}" text-anchor="start" class="soc-axis">${t.v}${lean ? '' : ' %'}</text>`);
  if (lean) parts.push(`<text x="${p.r + 6}" y="${p.t - 14}" text-anchor="start" class="soc-axis unit">%</text>`);
  g.ticksX.forEach((t) => { if (t.label) parts.push(`<text x="${t.x.toFixed(1)}" y="${p.b + 16}" text-anchor="middle">${esc(t.label)}</text>`); });
  parts.push(`<text class="unit" x="${p.l - 6}" y="${p.t - 14}" text-anchor="end">${model.mode === 'energy' ? esc(model.unit || 'kWh') : 'W'}</text>`);
  parts.push('</g>');
  if (g.zeroY > p.t && g.zeroY < p.b) parts.push(`<line class="zero" x1="${p.l}" x2="${p.r}" y1="${g.zeroY.toFixed(1)}" y2="${g.zeroY.toFixed(1)}"/>`);
  for (const s of g.paths) {
    if (s.fill) parts.push(`<path d="${s.fill}" fill="${s.color}" fill-opacity="${s.opacity}" stroke="none" data-series="${s.key}-fill"/>`);
    parts.push(`<path d="${s.line}" fill="none" stroke="${s.color}" stroke-width="${s.width}"${s.dash ? ` stroke-dasharray="${s.dash}"` : ''} stroke-linejoin="round" stroke-linecap="round" data-series="${s.key}"/>`);
    for (const d of s.dots) parts.push(d.live ? `<circle class="live" cx="${d.x.toFixed(1)}" cy="${d.y.toFixed(1)}" r="3.6" fill="none" stroke="${s.color}" stroke-width="1.8"/>`
      : `<circle cx="${d.x.toFixed(1)}" cy="${d.y.toFixed(1)}" r="2.6" fill="${s.color}"/>`);
  }
  if (model.nowMs !== undefined && model.nowMs >= model.period.startMs && model.nowMs <= model.period.endMs && model.mode === 'power') {
    const x = g.x(model.nowMs);
    parts.push(`<line class="now" x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${p.t}" y2="${p.b}"/><text class="nowt" x="${x.toFixed(1)}" y="${p.t + 9}" text-anchor="middle">Now</text>`);
  }
  parts.push(`<line class="cross" data-part="cross" x1="0" x2="0" y1="${p.t}" y2="${p.b}" style="display:none"/>`);
  parts.push(`<rect data-part="hit" x="${p.l}" y="${p.t}" width="${p.r - p.l}" height="${p.b - p.t}" fill="transparent"/>`);
  parts.push('</svg>');
  return parts.join('');
}

/** The newest reading of a series, as the chip's value ("1.4 kW", "57 %"); null when there is none (the chip then shows no number). */
export function nowText(model, s) {
  const pts = model.series[s.key] || [];
  for (let i = pts.length - 1; i >= 0; i -= 1) {
    const v = pts[i].v;
    if (v === null || v === undefined || !Number.isFinite(v)) continue;
    if (model.mode === 'energy') return null;   // a long period has no "now": the chip only toggles
    if (model.nowMs !== undefined && pts[i].t < model.nowMs - 45 * 60000) return null;   // older than 45 minutes is not "now"
    if (s.axis === 'soc') return `${Math.round(v)} %`;
    return Math.abs(v) >= 1000 ? `${(v / 1000).toFixed(1)} kW` : `${Math.round(v)} W`;   // kW to one decimal, watts below 1,000 (UI_SPEC I10)
  }
  return null;
}

export function renderLegend(model) {
  return `<div class="ecco-live" data-part="legend">${SERIES.filter((s) => model.series[s.key] && model.series[s.key].length).map((s) => {
    const val = nowText(model, s);
    const mark = s.axis === 'soc' ? '<i data-dash></i>' : '<i></i>';
    return `<button class="ecco-livechip ${s.tone}" type="button" data-act="legend" data-key="${s.key}" aria-pressed="${model.hidden.has(s.key) ? 'false' : 'true'}">${mark}${esc(seriesName(s, model))}${val ? ` <b>${esc(val)}</b>` : ''}</button>`;
  }).join('')}</div>`;
}

/**
 * One line that says which way the battery and the grid are drawn, in EVERY period (review UI-03). The two modes are normalised to one convention
 * before drawing: the day views flip a sensor that reports the other way (battery_charge_positive: false for a discharge-positive sensor), and the long
 * views are charge minus discharge and import minus export. So "above zero" means the same thing in Today and in This week.
 */
export function renderSigns(model) {
  const parts = [];
  if (model.series.battery && model.series.battery.length) parts.push('Battery: above zero is charging, below zero is discharging.');
  if (model.series.grid && model.series.grid.length) parts.push('Grid: above zero is import, below zero is export.');
  if (!parts.length) return '';
  // a phone reads one short line instead (L4-C6): the card styles pick one of the two by the width of the card
  const hasB = !!(model.series.battery && model.series.battery.length); const hasG = !!(model.series.grid && model.series.grid.length);
  const short = hasB && hasG ? 'Up: battery charging, grid import. Down: discharging, export.' : hasB ? 'Up: battery charging. Down: discharging.' : 'Up: grid import. Down: export.';
  return `<div class="signs" data-part="signs"><span class="sg-full">${parts.join(' ')}</span><span class="sg-short" aria-hidden="true">${short}</span></div>`;
}

/** The one-line definition under the totals (decision D2): what Self-powered counts, and that it is an estimate. */
export const SELF_POWERED_NOTE = "Self-powered is an estimate of the share of the house's use that did not come from the grid (solar and battery both count). Grid energy that only charges the battery is not counted as house use.";
export const SELF_POWERED_NOTE_RATIO = 'Self-powered is shown as a lower bound: the battery counters are not available for this period, so grid energy that charges the battery counts as house use.';

export function renderTotals(model) {
  const t = model.totals;
  if (!t) return '';
  const cells = ENERGY_KEYS.filter((k) => t[k] !== undefined && t[k] !== null)
    .map((k) => `<div class="tot"><span>${esc(ENERGY_NAME[k])}</span><b>${esc(fmtEnergy(t[k], model.unit))}</b></div>`);
  const sp = model.selfPowered !== undefined ? model.selfPowered : selfPowered([], t);
  let note = '';
  if (sp) {
    const split = sp.basis === 'split';
    const text = split ? SELF_POWERED_NOTE : SELF_POWERED_NOTE_RATIO;
    cells.push(`<div class="tot" data-part="selfpowered" data-basis="${split ? 'split' : 'ratio'}" title="${esc(text)}"><span>Self-powered</span><b>${sp.pct}%</b><small>${split ? 'Estimate' : 'Lower bound'}</small></div>`);
    note = `<p class="defn" data-part="selfnote">${esc(text)}</p>`;
  }
  return cells.length ? `<div class="totals" data-part="totals">${cells.join('')}</div>${note}` : '';
}

export function renderPresets(period) {
  const active = presetFor(period);
  return `<div class="ecco-periods ecco-seg presets" data-part="presets" role="group" aria-label="Period">${PRESETS.map((p) =>
    `<button class="ecco-seg__opt pc" type="button" data-act="preset" data-id="${p.id}" aria-pressed="${p.id === active ? 'true' : 'false'}">${esc(p.label)}</button>`).join('')}</div>`;
}

export function renderHead(model, ui = {}) {
  const prev = '<button class="ecco-btn nb" type="button" data-act="prev" aria-label="Previous period">&#8249;</button>';
  const next = `<button class="ecco-btn nb" type="button" data-act="next" aria-label="Next period"${canGoNext(model.period) ? '' : ' disabled aria-disabled="true"'}>&#8250;</button>`;
  return `<div class="ecco-chart__head head"><div class="ecco-chart__titles"><p class="ecco-eyebrow title">${esc(ui.title || DEFAULT_TITLE)}</p><p class="plabel" data-part="plabel" aria-live="polite">${esc(model.period.label)}</p></div><div class="ecco-nav nav">${prev}${next}</div></div>`;
}

export function renderCard(model, ui = {}) {
  const width = ui.width || 640;
  const height = ui.height || chartHeight(width, ui.viewportH, ui.chartHeight);
  let body;
  if (model.loading && !model.hasData) body = '<div class="empty" data-part="loading" role="status">Loading the chart...</div>';
  else if (!model.hasData) body = `<div class="empty" data-part="empty" role="status">${esc(model.emptyText || 'No data for this period.')}</div>`;
  else body = `<div class="chartwrap ecco-svgbox" data-part="chartwrap">${renderSvg(model, width, height)}<div class="tip" data-part="tip" style="display:none" role="presentation"></div></div>${renderLegend(model)}${renderSigns(model)}${renderTotals(model)}`;
  const notes = (model.notes || []).map((n) => `<div class="status warn" data-part="note">${esc(clean(n))}</div>`).join('');
  const stamp = model.updatedMs ? `<div class="status" data-part="stamp">${model.loading ? 'Updating... ' : ''}Updated ${esc(hhmm(model.updatedMs, model.tz))}. ${esc(model.sourceText || '')}</div>` : '';
  // the surface: a dock (heavy glass, hosted by the scene shell, always Night) or the flat card that follows the theme (UI_SPEC 3.7)
  const root = ui.surface === 'dock' ? 'ecco-dock' : 'ecco-card';
  return `<div class="ecco-scope"><div class="${root} ecco-chart card" data-surface="${ui.surface === 'dock' ? 'dock' : 'flat'}">${renderHead(model, ui)}${renderPresets(model.period)}${body}${notes}${stamp}</div></div>`;
}

export function renderConfigError(errors) {
  return `<div class="ecco-scope"><div class="ecco-t-warn"><p class="ecco-cfgerr" role="alert">ECCO Power Flow chart: ${errors.map(esc).join(' ')}</p></div></div>`;
}

/**
 * True when t lies where the line is not drawn: strictly after a point that broke the line (a null: an unreadable reading, or the break that breakAtSilences makes at a silence), or strictly
 * between two neighbouring points more than gapMs apart. Hourly statistics are not tested (their points are an hour apart by design); the caller decides that for each series (H-04).
 */
export function insideBreak(points, t, gapMs = GAP_MS) {
  let lo = 0; let hi = points.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (points[mid].t <= t) lo = mid + 1; else hi = mid; }
  const a = lo > 0 ? points[lo - 1] : null;      // the last point at or before t
  const b = lo < points.length ? points[lo] : null; // the first point after t
  if (!a || a.t === t) return false;
  if (a.v === null) return true;
  if (!b) return false;
  return b.t - a.t > gapMs;
}

/** The tooltip body for the instant t (day views) or the bucket under t (long views). */
export function tooltipFor(model, t) {
  const rows = [];
  const limit = model.mode === 'power' ? 45 * 60 * 1000 : 20 * 86400000;
  const silent = model.mode === 'power' && Array.isArray(model.silences) && model.silences.some((x) => t > x.from && t < x.to);
  for (const s of SERIES) {
    const pts = model.series[s.key];
    if (!pts || !pts.length || model.hidden.has(s.key)) continue;
    const p = nearestAt(pts, t, limit);
    // VD-04: inside a stretch where the line is not drawn (two points more than GAP_MS apart, or after a break) the tooltip reads no data, however near the nearest point is. H-04: decided for each
    // series: only a series drawn from hourly statistics keeps its nearest-hour reading (a model that does not say which series, an older caller, keeps the all-or-nothing rule). H-03: inside a
    // stretch in which nothing at all was recorded (model.silences) a series drawn from the recorder reads no data, whatever its points say.
    const fromStats = Array.isArray(model.statsKeys) ? model.statsKeys.includes(s.key) : !!model.fromStats;
    const noLine = model.mode === 'power' && !fromStats && (silent || insideBreak(pts, t));
    const val = !p || p.v === null || noLine ? 'no data' : s.axis === 'soc' ? `${Math.round(p.v)} %` : model.mode === 'energy' ? fmtEnergy(p.v, model.unit) : fmtPower(p.v);
    rows.push({ color: s.color, name: seriesName(s, model), value: val });
  }
  let title;
  if (model.mode === 'power') title = hhmm(t, model.tz);
  else {
    const e = model.period.edges;
    let i = 0;
    while (i < e.length - 2 && t >= e[i + 1]) i += 1;
    title = model.period.kind === 'year' ? dtf(model.tz, { month: 'long' }).format(new Date(e[i] + 1)) : fmtDay(e[i] + 1, model.tz);
    if (model.nowMs !== undefined && e[i] <= model.nowMs && model.nowMs < e[i + 1]) title += ' (so far)';
  }
  return { title, rows };
}
/**
 * The instant under a point of the drawing (x and y in the units of the viewBox), or null when the point is not over the plot (outside the plot box, above or below it).
 * Pure: the pointer handler and the tests use the same rule (L4-C5).
 */
export function pointerTime(g, period, x, y) {
  const p = g.plot;
  if (!(Number.isFinite(x) && Number.isFinite(y))) return null;
  if (x < p.l || x > p.r || y < p.t || y > p.b) return null;
  return period.startMs + ((x - p.l) / (p.r - p.l)) * (period.endMs - period.startMs);
}
export function renderTip(tip) {
  return `<b>${esc(tip.title)}</b>${tip.rows.map((r) => `<div><i style="background:${r.color}"></i>${esc(r.name)}: ${esc(r.value)}</div>`).join('')}`;
}

/**
 * Tooltip position inside a box (the card), kept wholly inside it, and away from the pointer when it would cover it. With opts.above (a finger on a touch screen) the tip
 * sits centred ABOVE the finger, out of its way, when there is room; with none it falls back to the side placement.
 */
export function placeTip(box, tipSize, pointer, gap = 14, opts = {}) {
  if (opts && opts.above) {
    const ay = pointer.y - tipSize.h - gap * 2;
    if (ay >= 4) return { x: Math.max(4, Math.min(pointer.x - tipSize.w / 2, box.w - tipSize.w - 4)), y: ay };
  }
  let x = pointer.x + gap;
  if (x + tipSize.w > box.w) x = pointer.x - gap - tipSize.w;
  x = Math.max(4, Math.min(x, box.w - tipSize.w - 4));
  let y = pointer.y - tipSize.h / 2;
  y = Math.max(4, Math.min(y, box.h - tipSize.h - 4));
  return { x, y };
}

// ===========================================================================
// 6. loading
// ===========================================================================
/** The websocket messages one period needs (pure: tested without a connection). */
export function queryPlan(cfg, period) {
  const power = POWER_KEYS.filter((k) => cfg.entities[k]).map((k) => ({ key: k, id: cfg.entities[k] }));
  const energy = ENERGY_KEYS.filter((k) => cfg.energy && cfg.energy[k]).map((k) => ({ key: k, id: cfg.energy[k] }));
  const iso = (ms) => new Date(ms).toISOString();
  // Home Assistant aligns the END of a day, month or year bucket query UP to the end of the bucket that contains it, so an end at the next local
  // midnight also returns the NEXT bucket (measured on 2026.12.2). Bucketed queries therefore end one millisecond inside the period.
  const isoIn = (ms) => new Date(ms - 1).toISOString();
  const q = { mode: period.kind === 'day' ? 'power' : 'energy', messages: [] };
  if (q.mode === 'power') {
    if (power.length) {
      q.messages.push({ name: 'history', msg: { type: 'history/history_during_period', start_time: iso(period.startMs), end_time: iso(period.endMs),
        entity_ids: power.map((x) => x.id), include_start_time_state: true, significant_changes_only: false, minimal_response: true, no_attributes: true } });
      q.messages.push({ name: 'hourly', msg: { type: 'recorder/statistics_during_period', start_time: iso(period.startMs), end_time: iso(period.endMs),
        statistic_ids: power.map((x) => x.id), period: 'hour', types: ['mean'] } });
    }
    if (energy.length) {
      // HOURLY change (was one daily row): the day totals are the sum of the hours, and the battery-aware Self-powered share is worked out per hour (L4-C2)
      q.messages.push({ name: 'dayChange', msg: { type: 'recorder/statistics_during_period', start_time: iso(period.startMs), end_time: isoIn(period.endMs),
        statistic_ids: energy.map((x) => x.id), period: 'hour', types: ['change'] } });
    }
  } else {
    const bucket = period.kind === 'year' ? 'month' : 'day';
    if (energy.length) {
      q.messages.push({ name: 'change', msg: { type: 'recorder/statistics_during_period', start_time: iso(period.startMs), end_time: isoIn(period.endMs),
        statistic_ids: energy.map((x) => x.id), period: bucket, types: ['change'] } });
      // a year is drawn in month buckets, which are too coarse for the Self-powered split: one more message reads the DAILY change of the four counters it needs
      if (period.kind === 'year') {
        const split = SPLIT_KEYS.filter((k) => cfg.energy[k]).map((k) => cfg.energy[k]);
        if (split.length) q.messages.push({ name: 'splitDay', msg: { type: 'recorder/statistics_during_period', start_time: iso(period.startMs), end_time: isoIn(period.endMs),
          statistic_ids: split, period: 'day', types: ['change'] } });
      }
    }
    if (cfg.entities.soc) {
      q.messages.push({ name: 'socMean', msg: { type: 'recorder/statistics_during_period', start_time: iso(period.startMs), end_time: isoIn(period.endMs),
        statistic_ids: [cfg.entities.soc], period: bucket, types: ['mean'] } });
    }
  }
  return q;
}

/** Apply sign conventions: battery positive = charging, grid positive = import (the contract's convention). */
export function signed(key, v, cfg) {
  if (v === null) return null;
  if (key === 'battery' && cfg.battery_charge_positive === false) return -v;
  if (key === 'grid' && cfg.grid_import_positive === false) return -v;
  return v;
}

/**
 * Build the chart model from query results. `results` is {history, hourly, dayChange, change, socMean} (raw WS results).
 * Today's totals come from the running daily counters in `states` when configured.
 */
export function buildModel(cfg, period, results, { nowMs, tz, states = {}, hidden = new Set(), loading = false } = {}) {
  const plan = queryPlan(cfg, period);
  const notes = [];
  const series = {};
  let sourceText = '';
  let totals = null;
  let selfPoweredVal = null;
  let fromStats = 0;
  const statsKeys = [];   // H-04: the series drawn from hourly statistics
  let silences = [];      // H-03: the stretches in which the recorder wrote nothing for any drawn series (day views only)
  const unit = cfg.energy_unit || 'kWh';
  if (plan.mode === 'power') {
    const hist = results.history || {};
    const hourly = results.hourly || {};
    const tEnd = Math.min(period.endMs, nowMs);
    // VD-04: what the recorder wrote for ALL the drawn series decides where no value may be held (a Home Assistant that was not running wrote nothing for any of them)
    const parsed = {};
    for (const k of POWER_KEYS) if (cfg.entities[k]) parsed[k] = parseHistory(hist[cfg.entities[k]]);
    silences = recorderSilences(Object.values(parsed).filter((rows) => rows.length), tEnd).filter((s) => s.to > period.startMs);
    for (const k of POWER_KEYS) {
      const id = cfg.entities[k];
      if (!id) continue;
      let pts = holdSteps(parsed[k], tEnd, GAP_MS, silences);
      let stats = false;
      if (!pts.length || pts.every((p) => p.v === null)) {
        const hs = parseStatistics(hourly[id], 'mean').map((p) => ({ t: p.t + 30 * 60000, v: p.v }));
        if (hs.some((p) => p.v !== null)) { pts = hs; fromStats += 1; stats = true; statsKeys.push(k); }
      }
      pts = pts.filter((p) => p.t >= period.startMs && p.t <= tEnd + 60000);
      pts = bucketize(pts.map((p) => ({ t: p.t, v: k === 'soc' || p.v === null ? p.v : signed(k, p.v, cfg) })), period.startMs, period.endMs, MAX_POINTS);
      // H-03: the break at each silence is made after bucketing (a column of values and a null keeps the average and drops the null); hourly statistics have no silences of their own
      if (!stats) pts = breakAtSilences(pts, silences);
      if (pts.length) series[k] = pts;
    }
    if (fromStats) { notes.push('The recorder no longer holds this day in full, so hourly averages are shown.'); sourceText = 'Hourly averages.'; }
    else sourceText = 'Recorder history.';
    // VD-04: say where the lines stop, so a stretch with nothing recorded is not read as a steady value. H-04: also when another series is drawn from hourly statistics: the lines of the
    // series drawn from the recorder do stop there; the note needs at least one of them.
    const shown = Object.keys(series).some((k) => !statsKeys.includes(k)) ? silences.slice(0, 3) : [];
    for (const s of shown) notes.push(`Nothing was recorded from ${hhmm(Math.max(s.from, period.startMs), tz)} to ${hhmm(Math.min(s.to, tEnd), tz)} (Home Assistant was probably not running, or the house was perfectly still), so the lines stop there and are not drawn through it.`);
    if (shown.length && silences.length > shown.length) notes.push(`Nothing was recorded for ${silences.length - shown.length} more stretches of this day.`);
    totals = dayTotals(cfg, period, results, states, nowMs);
    selfPoweredVal = selfPowered(energyBuckets(cfg, period, results), totals);
  } else {
    const change = results.change || {};
    const inside = (rows) => rows.filter((p) => p.t >= period.startMs && p.t < period.endMs);
    const soc = cfg.entities.soc ? inside(parseStatistics((results.socMean || {})[cfg.entities.soc], 'mean')) : [];
    const byKey = {};
    for (const k of ENERGY_KEYS) if (cfg.energy && cfg.energy[k]) byKey[k] = inside(parseStatistics(change[cfg.energy[k]], 'change'));
    const bucketPts = (rows) => rows.map((p) => ({ t: p.t + ((p.e || p.t + 86400000) - p.t) / 2, e: p.e || p.t + 86400000, v: p.v }));
    const net = (a, b) => {
      const A = byKey[a] || []; const B = byKey[b] || [];
      const m = new Map(B.map((p) => [p.t, p.v]));
      return A.map((p) => ({ t: p.t, e: p.e, v: p.v === null && !m.has(p.t) ? null : (p.v || 0) - (m.get(p.t) || 0) }));
    };
    if (byKey.solar) series.solar = bucketPts(byKey.solar);
    if (byKey.house) series.house = bucketPts(byKey.house);
    if (byKey.charge && byKey.discharge) series.battery = bucketPts(net('charge', 'discharge'));
    if (byKey.import && byKey.export) series.grid = bucketPts(net('import', 'export'));
    if (soc.length) series.soc = bucketPts(soc);
    for (const k of Object.keys(series)) if (!series[k].some((p) => p.v !== null)) delete series[k];
    // Honest coverage: the long periods only ever hold what the statistics hold. When the first bucket with a value is later than the second bucket of the
    // period (a new counter, a young installation), say so: the totals below then cover only the later part, not the whole period.
    const firsts = ENERGY_KEYS.map((k) => (byKey[k] || []).filter((p) => p.v !== null).map((p) => p.t)).filter((a) => a.length).map((a) => Math.min(...a));
    if (firsts.length && period.edges && period.edges.length > 2 && Math.min(...firsts) > period.edges[1]) {
      notes.push(`Statistics for these counters start on ${fmtDay(Math.min(...firsts), tz)}. Nothing is drawn or counted before that, so the totals cover only the later part of ${period.label}.`);
    }
    totals = {};
    for (const k of ENERGY_KEYS) if (byKey[k]) totals[k] = sumChange(byKey[k]);
    selfPoweredVal = selfPowered(energyBuckets(cfg, period, results), totals);
    sourceText = 'Long-term statistics (the latest hour may still be filling in).';
    if (!Object.keys(byKey).length) notes.push('No energy counters are configured, so the long periods cannot be drawn.');
  }
  const hasData = Object.keys(series).length > 0;
  return {
    mode: plan.mode, period, series, hidden, tz, nowMs, notes, totals, selfPowered: selfPoweredVal, unit, hasData, loading, sourceText, fromStats: plan.mode === 'power' ? fromStats : 0, statsKeys, silences,
    updatedMs: nowMs, emptyText: hasData ? '' : emptyTextFor(plan.mode, period),
    ariaLabel: `Power flow, ${period.label}`,
  };
}
function emptyTextFor(mode, period) {
  return mode === 'power'
    ? `No history for ${period.label}. The recorder may not hold it and no hourly statistics exist for these sensors.`
    : `No long-term statistics for ${period.label}. The energy counters need state_class total_increasing.`;
}

/** Totals of one day: today from the running daily counters in `states`; other days from the one-day statistics change. */
export function dayTotals(cfg, period, results, states, nowMs) {
  const t = {};
  const today = nowMs >= period.startMs && nowMs < period.endMs;
  let any = false;
  for (const k of ENERGY_KEYS) {
    let v = null;
    if (today && cfg.today && cfg.today[k]) {
      const o = states[cfg.today[k]];
      v = o ? num(o.state) : null;
    }
    if (v === null && cfg.energy && cfg.energy[k]) {
      const rows = parseStatistics((results.dayChange || {})[cfg.energy[k]], 'change').filter((p) => p.t >= period.startMs && p.t < period.endMs);
      v = sumChange(rows);
    }
    if (v !== null) { t[k] = v; any = true; }
  }
  return any ? t : null;
}

export class PeriodCache {
  constructor(max = CACHE_MAX) { this.max = max; this.map = new Map(); }
  key(p) { return `${p.kind}:${p.offset}`; }
  get(p) { return this.map.get(this.key(p)); }
  set(p, v) {
    const k = this.key(p);
    this.map.delete(k);
    this.map.set(k, v);
    while (this.map.size > this.max) this.map.delete(this.map.keys().next().value);
  }
  /** A cached period is reused for ever when it is in the past, and for refreshS when it is the current one. */
  fresh(p, nowMs, refreshS) {
    const v = this.get(p);
    if (!v) return false;
    return p.offset < 0 ? true : nowMs - v.fetchedMs < refreshS * 1000;
  }
}

export async function loadPeriod(callWS, cfg, period, nowMs) {
  const plan = queryPlan(cfg, period);
  const results = {};
  const errors = [];
  for (const m of plan.messages) {
    try { results[m.name] = await callWS(m.msg); } catch (e) { errors.push(clean(e && e.message ? e.message : String(e), 120)); }
  }
  return { results, errors, fetchedMs: nowMs };
}

// ===========================================================================
// 7. the custom element
// ===========================================================================
const Base = typeof HTMLElement !== 'undefined' ? HTMLElement : class {};

export class EccoPowerFlowChartCard extends Base {
  constructor() {
    super();
    this._cfg = null; this._cfgErrors = null; this._hass = null; this._root = null;
    this._period = { kind: 'day', offset: 0 };
    this._hidden = new Set();
    this._cache = new PeriodCache();
    this._model = null;
    this._seq = 0;
    this._inflight = null;
    this._width = 0;
    this._timer = null;
  }

  static getStubConfig() { return { entities: { solar: 'sensor.example_solar_power', house: 'sensor.example_house_power' } }; }

  setConfig(cfg) {
    const v = validateConfig(cfg);
    this._cfgErrors = v.ok ? null : v.errors;
    this._cfg = v.ok ? cfg : null;
    if (v.ok) this._period = periodFromPreset(cfg.default_period || 'today');
    this._cache = new PeriodCache();
    this._model = null;
    this._render();
    this._load();
  }

  set hass(h) {
    const first = !this._hass;
    this._hass = h;
    if (first) this._load();
    else if (this._model) this._refreshTotalsFromStates();
  }

  get hass() { return this._hass; }
  getCardSize() { return 6; }
  getGridOptions() { return { columns: 'full', min_columns: 6, rows: 7 }; }

  connectedCallback() {
    if (!this._root && this.attachShadow) {
      this._root = this.attachShadow({ mode: 'open' });
      this._root.addEventListener('click', (ev) => this._onClick(ev));
      this._root.addEventListener('pointermove', (ev) => this._onPointer(ev));
      this._root.addEventListener('pointerleave', (ev) => { if (!(ev && ev.pointerType === 'touch')) this._hideTip(); });   // a finger lifted: the tip stays until the next tap
      this._root.addEventListener('pointerdown', (ev) => this._onPointer(ev));
    }
    this._measure();
    if (typeof ResizeObserver !== 'undefined' && !this._ro) {
      this._ro = new ResizeObserver(() => { const w = this._measure(); if (w) this._render(); });
      this._ro.observe(this);
    }
    this._startTimer();
    this._render();
    this._load();
  }

  disconnectedCallback() {
    if (this._ro) { this._ro.disconnect(); this._ro = null; }
    if (this._timer) { clearInterval(this._timer); this._timer = null; }
  }

  _now() { return Date.now(); }
  _tz() { return (this._hass && this._hass.config && this._hass.config.time_zone) || 'UTC'; }
  /**
   * The width the chart is drawn in: the inner width of the chart box once there is one (the host is wider by the padding of the card, which drew everything a few percent
   * too small), the host width before that. Returns the new width, or 0 when it did not change (L4-C3).
   */
  _measure() {
    const box = this._root && typeof this._root.querySelector === 'function' ? this._root.querySelector('[data-part="chartwrap"]') : null;
    const el = box && typeof box.getBoundingClientRect === 'function' ? box : this;
    const w = typeof el.getBoundingClientRect === 'function' ? Math.round(el.getBoundingClientRect().width) : 0;
    if (w >= 100 && w !== this._width) { this._width = w; return w; }
    return 0;
  }

  _viewportH() { return typeof window !== 'undefined' && Number.isFinite(window.innerHeight) ? window.innerHeight : 0; }
  _height() { return chartHeight(this._width || 640, this._viewportH(), this._cfg && this._cfg.chart_height); }

  _startTimer() {
    if (this._timer) return;
    const s = (this._cfg && this._cfg.refresh_s) || REFRESH_S;
    this._timer = setInterval(() => this._load(true), s * 1000);
    if (this._timer && typeof this._timer.unref === 'function') this._timer.unref();
  }

  _period2() {
    return periodBounds(this._period.kind, this._period.offset, this._now(), this._tz());
  }

  async _load(force = false) {
    if (!this._cfg || !this._hass || typeof this._hass.callWS !== 'function') return;
    const period = this._period2();
    const nowMs = this._now();
    const refreshS = this._cfg.refresh_s || REFRESH_S;
    const cached = this._cache.get(this._period);
    if (cached && !force && this._cache.fresh(this._period, nowMs, refreshS)) { this._buildFrom(cached, period); return; }
    if (period.offset === 0 && !force && cached) { this._buildFrom(cached, period); }
    const seq = ++this._seq;
    this._loading = true;
    if (!cached) { this._model = this._emptyModel(period, true); this._render(); }
    const got = await loadPeriod((m) => this._hass.callWS(m), this._cfg, period, nowMs);
    if (seq !== this._seq) return; // the user moved on
    this._loading = false;
    this._cache.set(this._period, got);
    this._buildFrom(got, period);
  }

  _emptyModel(period, loading) {
    return buildModel(this._cfg, period, {}, { nowMs: this._now(), tz: this._tz(), states: (this._hass && this._hass.states) || {}, hidden: this._hidden, loading });
  }

  _buildFrom(got, period) {
    const model = buildModel(this._cfg, period, got.results, { nowMs: this._now(), tz: this._tz(), states: (this._hass && this._hass.states) || {}, hidden: this._hidden, loading: false });
    if (got.errors.length) model.notes.push(`Could not load part of the history: ${got.errors[0]}`);
    this._model = model;
    this._render();
  }

  _refreshTotalsFromStates() { /* totals follow the next load; a state change alone never re-queries */ }

  /** The look: theme, surface, motion and perf as attributes on the host (written only when they changed); scene and dock are always Night. */
  _look() {
    const c = this._cfg || {};
    const h = this._hass;
    const surface = c.surface === 'scene' || c.surface === 'dock' ? c.surface : 'flat';
    const theme = surface !== 'flat' ? 'dark' : (c.theme === 'light' || c.theme === 'dark' ? c.theme : (h && h.themes && h.themes.darkMode === false ? 'light' : 'dark'));
    if (typeof this.setAttribute === 'function') {
      const set = (k, v) => {
        const cur = this.getAttribute(k);
        if (v === null) { if (cur !== null && cur !== undefined) this.removeAttribute(k); } else if (cur !== v) this.setAttribute(k, v);
      };
      set('data-ecco-theme', theme);
      set('data-surface', surface);
      set('data-ecco-motion', c.motion === 'off' ? 'off' : null);
      set('data-ecco-perf', c.perf === 'low' ? 'low' : null);
    }
    return surface;
  }

  _render() {
    if (!this._root) { if (this.attachShadow) this.connectedCallback(); if (!this._root) return; }
    let body;
    const surface = this._look();
    const ui = { title: this._cfg && this._cfg.title, width: this._width || 640, surface, viewportH: this._viewportH(), chartHeight: this._cfg && this._cfg.chart_height };
    if (!this._cfg) body = renderConfigError(this._cfgErrors || ['Not configured.']);
    else if (!this._model) body = renderCard(this._emptyModel(this._period2(), true), ui);
    else body = renderCard(this._model, ui);
    this._root.innerHTML = `<style>${STYLE}</style>${body}`;
    // the first drawing of the chart box tells its real inner width: draw once more when it differs from the host width it was first drawn at
    if (!this._settling) {
      this._settling = true;
      try { if (this._measure()) this._render(); } finally { this._settling = false; }
    }
  }

  _onClick(ev) {
    if (!ev) return;
    const t = ev.target && ev.target.closest ? ev.target.closest('[data-act]') : null;
    if (!t || !t.dataset) return;
    const act = t.dataset.act;
    if (act === 'prev') this._go(stepPeriod(this._period, -1));
    else if (act === 'next') { if (canGoNext(this._period)) this._go(stepPeriod(this._period, +1)); }
    else if (act === 'preset') this._go(periodFromPreset(t.dataset.id));
    else if (act === 'legend') this._toggle(t.dataset.key);
  }

  _go(p) {
    this._period = p;
    this._model = null;
    this._render();
    this._load();
  }

  _toggle(key) {
    if (!SERIES.some((s) => s.key === key)) return;
    if (this._hidden.has(key)) this._hidden.delete(key); else this._hidden.add(key);
    if (this._model) { this._model.hidden = this._hidden; this._render(); }
  }

  _onPointer(ev) {
    if (!this._model || !this._model.hasData || !ev || !this._root || !this._root.querySelector) return;
    const svg = this._root.querySelector('[data-part="svg"]');
    const tip = this._root.querySelector('[data-part="tip"]');
    const cross = this._root.querySelector('[data-part="cross"]');
    const wrap = this._root.querySelector('[data-part="chartwrap"]');
    if (!svg || !tip || !wrap) return;
    // only over the plot: the period buttons, the legend and the totals never open the tooltip (L4-C5)
    if (ev.target && typeof ev.target.closest === 'function' && !ev.target.closest('[data-part="chartwrap"]')) { this._hideTip(); return; }
    const r = svg.getBoundingClientRect();
    const scale = r.width / (this._width || 640);
    const g = buildChart(this._model, this._width || 640, this._height());
    const t = pointerTime(g, this._model.period, (ev.clientX - r.left) / scale, (ev.clientY - r.top) / scale);
    if (t === null) { this._hideTip(); return; }
    tip.innerHTML = renderTip(tooltipFor(this._model, t));
    tip.style.display = 'block';
    const w = wrap.getBoundingClientRect();
    const pos = placeTip({ w: w.width, h: w.height }, { w: tip.offsetWidth || 160, h: tip.offsetHeight || 100 }, { x: ev.clientX - w.left, y: ev.clientY - w.top }, 14, { above: ev.pointerType === 'touch' });
    tip.style.left = `${pos.x}px`; tip.style.top = `${pos.y}px`;
    if (cross) { const x = g.x(t); cross.setAttribute('x1', x); cross.setAttribute('x2', x); cross.style.display = ''; }
  }

  _hideTip() {
    if (!this._root || !this._root.querySelector) return;
    const tip = this._root.querySelector('[data-part="tip"]');
    const cross = this._root.querySelector('[data-part="cross"]');
    if (tip) tip.style.display = 'none';
    if (cross) cross.style.display = 'none';
  }
}

if (typeof customElements !== 'undefined' && typeof HTMLElement !== 'undefined') {
  if (!customElements.get(TAG)) customElements.define(TAG, EccoPowerFlowChartCard);
  if (typeof window !== 'undefined') {
    window.customCards = window.customCards || [];
    if (!window.customCards.some((c) => c && c.type === TAG)) {
      window.customCards.push({
        type: TAG, name: 'ECCO Power Flow chart',
        description: 'Solar, house, battery and grid power: Today, Yesterday, week, month and year, with previous and next.',
      });
    }
  }
}
