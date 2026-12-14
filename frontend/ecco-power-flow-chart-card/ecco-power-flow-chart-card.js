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
export const CACHE_MAX = 16;
export const SERIES = Object.freeze([
  { key: 'solar', name: 'Solar', color: '#ffbd3d', kind: 'area', axis: 'power', width: 2, opacity: 0.22 },
  { key: 'house', name: 'House', color: '#42aaff', kind: 'line', axis: 'power', width: 3, opacity: 0 },
  { key: 'battery', name: 'Battery', color: '#39d27a', kind: 'area', axis: 'power', width: 2, opacity: 0.14 },
  { key: 'grid', name: 'Grid', color: '#b36cff', kind: 'line', axis: 'power', width: 2, opacity: 0 },
  { key: 'soc', name: 'SOC', color: '#ff6376', kind: 'line', axis: 'soc', width: 2, opacity: 0 },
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
  if (cfg.refresh_s !== undefined && !(Number.isFinite(cfg.refresh_s) && cfg.refresh_s >= 30 && cfg.refresh_s <= 3600)) {
    errors.push('refresh_s must be between 30 and 3600.');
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
  return a >= 1000 ? `${(w / 1000).toFixed(2)} kW` : `${Math.round(w)} W`;
}
export function fmtEnergy(v, unit = 'kWh') {
  if (v === null || v === undefined || !Number.isFinite(v)) return 'no data';
  const a = Math.abs(v);
  return `${a >= 100 ? v.toFixed(0) : a >= 10 ? v.toFixed(1) : v.toFixed(2)} ${unit}`;
}

/** Axis tick instants and labels for a period. */
export function xTicks(period, tz) {
  const ticks = [];
  if (period.kind === 'day') {
    for (let h = 0; h <= 24; h += 3) {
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
    else if (period.kind === 'month') label = (p.d === 1 || p.d % 5 === 0) ? String(p.d) : '';
    else label = dtf(tz, { month: 'short' }).format(new Date(mid));
    ticks.push({ t: mid, label });
  }
  return ticks;
}

/**
 * buildChart: model -> geometry (pure; tested). model = {mode, period, series: {key: [{t,v}]}, hidden:Set, tz}
 * Returns {x(t), yP(v), yS(v), paths:[{key,color,width,fill,line}], domainP, ticksP, ticksS, ticksX, plot:{l,t,r,b}}.
 */
export function buildChart(model, width, height) {
  const pl = { l: 46, r: 40, t: 24, b: 26 };
  const plot = { l: pl.l, t: pl.t, r: width - pl.r, b: height - pl.b };
  const { period } = model;
  const vis = SERIES.filter((s) => model.series[s.key] && model.series[s.key].length && !model.hidden.has(s.key));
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
    if (line) paths.push({ key: s.key, color: s.color, width: s.width, opacity: s.opacity, line, fill, dots });
  }
  const socVisible = vis.some((s) => s.axis === 'soc');
  const ticksS = socVisible ? [0, 25, 50, 75, 100].map((v) => ({ v, y: yS(v) })) : [];
  const ticksP = dom.ticks.map((v) => ({ v, y: yP(v) }));
  const ticksX = xTicks(period, model.tz).map((k) => ({ ...k, x: xs(k.t) }));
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

export const STYLE = `
:host{display:block}
.card{position:relative;overflow:hidden;border-radius:var(--ha-card-border-radius,16px);color:var(--primary-text-color,#e7ecf3);
  background:var(--ha-card-background,var(--card-background-color,#161b24));font-family:var(--paper-font-body1_-_font-family,system-ui,sans-serif);padding:12px 14px 14px}
.head{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.title{font-size:12px;letter-spacing:.14em;text-transform:uppercase;font-weight:800;opacity:.7}
.plabel{flex:1 1 auto;font-size:17px;font-weight:700;text-align:center;min-width:140px}
.nav{display:flex;gap:6px}
button{appearance:none;font:inherit;color:inherit;cursor:pointer}
button.nb{width:38px;height:38px;border-radius:12px;border:1px solid rgba(255,255,255,.16);background:rgba(255,255,255,.06);font-size:18px;font-weight:800}
button.nb[disabled]{opacity:.3;cursor:not-allowed}
button:focus-visible{outline:3px solid #7ab8ff;outline-offset:2px}
.presets{display:flex;gap:6px;margin:10px 0 8px;overflow-x:auto;padding-bottom:2px;scrollbar-width:none}
.presets::-webkit-scrollbar{display:none}
button.pc{white-space:nowrap;padding:7px 13px;border-radius:999px;border:1px solid rgba(255,255,255,.16);background:rgba(255,255,255,.05);font-size:13px;font-weight:600}
button.pc[aria-pressed="true"]{background:linear-gradient(135deg,#42aaff,#7a6bff);border-color:transparent;color:#07101d;font-weight:800;box-shadow:0 0 14px rgba(66,170,255,.4)}
.chartwrap{position:relative}
svg{display:block;width:100%;height:auto;touch-action:pan-y}
.axis text{font-size:10.5px;fill:currentColor;opacity:.6}
.grid line{stroke:currentColor;opacity:.1}
.zero{stroke:currentColor;opacity:.3}
.now{stroke:#6d7b91;stroke-dasharray:3 3}
.nowt{font-size:10px;fill:#8fa0b8}
.cross{stroke:currentColor;opacity:.45}
.tip{position:absolute;pointer-events:none;z-index:2;min-width:140px;max-width:220px;padding:8px 10px;border-radius:10px;font-size:12px;line-height:1.5;
  background:rgba(12,16,24,.94);border:1px solid rgba(255,255,255,.16);box-shadow:0 6px 24px rgba(0,0,0,.45);color:#e7ecf3}
.tip b{display:block;margin-bottom:2px}
.tip i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}
.legend{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}
.signs{font-size:11px;line-height:1.4;opacity:.7;margin:0 0 4px}
button.lg{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:999px;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.04);font-size:12px}
button.lg i{width:10px;height:10px;border-radius:50%}
button.lg[aria-pressed="false"]{opacity:.4;text-decoration:line-through}
.totals{display:grid;grid-template-columns:repeat(auto-fit,minmax(104px,1fr));gap:8px;margin-top:8px}
.tot{padding:8px 10px;border-radius:12px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.08)}
.tot span{display:block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;opacity:.65}
.tot b{display:block;font-size:16px;margin-top:2px}
.status{margin-top:8px;font-size:12px;line-height:1.45;opacity:.78}
.status.warn{color:color-mix(in srgb,#ffbd3d 50%,var(--primary-text-color,#e7ecf3));opacity:1}
.empty{display:grid;place-items:center;min-height:160px;opacity:.7;font-size:14px;text-align:center;padding:0 16px}
`;

function sparse(label, i, n) { return n > 20 ? (i % Math.ceil(n / 12) === 0 ? label : '') : label; }

export function renderSvg(model, width = 640, height = 300) {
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
  for (const t of g.ticksS) parts.push(`<text x="${p.r + 6}" y="${(t.y + 3.5).toFixed(1)}" text-anchor="start" style="fill:color-mix(in srgb,#ff6376 80%,var(--primary-text-color,#e7ecf3))">${t.v}%</text>`);
  g.ticksX.forEach((t, i) => { if (t.label) parts.push(`<text x="${t.x.toFixed(1)}" y="${p.b + 16}" text-anchor="middle">${esc(sparse(t.label, i, g.ticksX.length))}</text>`); });
  parts.push(`<text x="${p.l - 6}" y="${p.t - 14}" text-anchor="end" style="font-size:9px">${model.mode === 'energy' ? esc(model.unit || 'kWh') : 'W'}</text>`);
  parts.push('</g>');
  if (g.zeroY > p.t && g.zeroY < p.b) parts.push(`<line class="zero" x1="${p.l}" x2="${p.r}" y1="${g.zeroY.toFixed(1)}" y2="${g.zeroY.toFixed(1)}"/>`);
  for (const s of g.paths) {
    if (s.fill) parts.push(`<path d="${s.fill}" fill="${s.color}" fill-opacity="${s.opacity}" stroke="none" data-series="${s.key}-fill"/>`);
    parts.push(`<path d="${s.line}" fill="none" stroke="${s.color}" stroke-width="${s.width}" stroke-linejoin="round" stroke-linecap="round" data-series="${s.key}"/>`);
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

export function renderLegend(model) {
  return `<div class="legend" data-part="legend">${SERIES.filter((s) => model.series[s.key] && model.series[s.key].length).map((s) =>
    `<button class="lg" type="button" data-act="legend" data-key="${s.key}" aria-pressed="${model.hidden.has(s.key) ? 'false' : 'true'}"><i style="background:${s.color}"></i>${esc(s.name)}</button>`).join('')}</div>`;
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
  return parts.length ? `<div class="signs" data-part="signs">${parts.join(' ')}</div>` : '';
}

export function renderTotals(model) {
  const t = model.totals;
  if (!t) return '';
  const cells = ENERGY_KEYS.filter((k) => t[k] !== undefined && t[k] !== null)
    .map((k) => `<div class="tot"><span>${esc(ENERGY_NAME[k])}</span><b>${esc(fmtEnergy(t[k], model.unit))}</b></div>`);
  const ss = selfSufficiency(t);
  if (ss !== null) cells.push(`<div class="tot"><span>Self-powered</span><b>${ss}%</b></div>`);
  return cells.length ? `<div class="totals" data-part="totals">${cells.join('')}</div>` : '';
}

export function renderPresets(period) {
  const active = presetFor(period);
  return `<div class="presets" data-part="presets" role="group" aria-label="Period">${PRESETS.map((p) =>
    `<button class="pc" type="button" data-act="preset" data-id="${p.id}" aria-pressed="${p.id === active ? 'true' : 'false'}">${esc(p.label)}</button>`).join('')}</div>`;
}

export function renderHead(model, ui = {}) {
  const prev = '<button class="nb" type="button" data-act="prev" aria-label="Previous period">&#8249;</button>';
  const next = `<button class="nb" type="button" data-act="next" aria-label="Next period"${canGoNext(model.period) ? '' : ' disabled aria-disabled="true"'}>&#8250;</button>`;
  return `<div class="head"><div class="title">${esc(ui.title || DEFAULT_TITLE)}</div><div class="plabel" data-part="plabel" aria-live="polite">${esc(model.period.label)}</div><div class="nav">${prev}${next}</div></div>`;
}

export function renderCard(model, ui = {}) {
  const width = ui.width || 640;
  const height = ui.height || (width < 420 ? 260 : 300);
  let body;
  if (model.loading && !model.hasData) body = '<div class="empty" data-part="loading" role="status">Loading the chart...</div>';
  else if (!model.hasData) body = `<div class="empty" data-part="empty" role="status">${esc(model.emptyText || 'No data for this period.')}</div>`;
  else body = `<div class="chartwrap" data-part="chartwrap">${renderSvg(model, width, height)}<div class="tip" data-part="tip" style="display:none" role="presentation"></div></div>${renderLegend(model)}${renderSigns(model)}${renderTotals(model)}`;
  const notes = (model.notes || []).map((n) => `<div class="status warn" data-part="note">${esc(clean(n))}</div>`).join('');
  const stamp = model.updatedMs ? `<div class="status" data-part="stamp">${model.loading ? 'Updating... ' : ''}Updated ${esc(hhmm(model.updatedMs, model.tz))}. ${esc(model.sourceText || '')}</div>` : '';
  return `<div class="card">${renderHead(model, ui)}${renderPresets(model.period)}${body}${notes}${stamp}</div>`;
}

export function renderConfigError(errors) {
  return `<div class="card"><div class="status warn" role="alert">ECCO Power Flow chart: ${errors.map(esc).join(' ')}</div></div>`;
}

/** The tooltip body for the instant t (day views) or the bucket under t (long views). */
export function tooltipFor(model, t) {
  const rows = [];
  const limit = model.mode === 'power' ? 45 * 60 * 1000 : 20 * 86400000;
  for (const s of SERIES) {
    const pts = model.series[s.key];
    if (!pts || !pts.length || model.hidden.has(s.key)) continue;
    const p = nearestAt(pts, t, limit);
    const val = !p || p.v === null ? 'no data' : s.axis === 'soc' ? `${Math.round(p.v)} %` : model.mode === 'energy' ? fmtEnergy(p.v, model.unit) : fmtPower(p.v);
    rows.push({ color: s.color, name: s.name, value: val });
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
export function renderTip(tip) {
  return `<b>${esc(tip.title)}</b>${tip.rows.map((r) => `<div><i style="background:${r.color}"></i>${esc(r.name)}: ${esc(r.value)}</div>`).join('')}`;
}

/** Tooltip position inside a box (the card), kept wholly inside it, and away from the pointer when it would cover it. */
export function placeTip(box, tipSize, pointer, gap = 14) {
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
  const q = { mode: period.kind === 'day' ? 'power' : 'energy', messages: [] };
  if (q.mode === 'power') {
    if (power.length) {
      q.messages.push({ name: 'history', msg: { type: 'history/history_during_period', start_time: iso(period.startMs), end_time: iso(period.endMs),
        entity_ids: power.map((x) => x.id), include_start_time_state: true, significant_changes_only: false, minimal_response: true, no_attributes: true } });
      q.messages.push({ name: 'hourly', msg: { type: 'recorder/statistics_during_period', start_time: iso(period.startMs), end_time: iso(period.endMs),
        statistic_ids: power.map((x) => x.id), period: 'hour', types: ['mean'] } });
    }
    if (energy.length) {
      q.messages.push({ name: 'dayChange', msg: { type: 'recorder/statistics_during_period', start_time: iso(period.startMs), end_time: iso(period.endMs),
        statistic_ids: energy.map((x) => x.id), period: 'day', types: ['change'] } });
    }
  } else {
    const bucket = period.kind === 'year' ? 'month' : 'day';
    if (energy.length) {
      q.messages.push({ name: 'change', msg: { type: 'recorder/statistics_during_period', start_time: iso(period.startMs), end_time: iso(period.endMs),
        statistic_ids: energy.map((x) => x.id), period: bucket, types: ['change'] } });
    }
    if (cfg.entities.soc) {
      q.messages.push({ name: 'socMean', msg: { type: 'recorder/statistics_during_period', start_time: iso(period.startMs), end_time: iso(period.endMs),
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
  const unit = cfg.energy_unit || 'kWh';
  if (plan.mode === 'power') {
    const hist = results.history || {};
    const hourly = results.hourly || {};
    const tEnd = Math.min(period.endMs, nowMs);
    let fromStats = 0;
    for (const k of POWER_KEYS) {
      const id = cfg.entities[k];
      if (!id) continue;
      let pts = parseHistory(hist[id]);
      if (!pts.length || pts.every((p) => p.v === null)) {
        const hs = parseStatistics(hourly[id], 'mean').map((p) => ({ t: p.t + 30 * 60000, v: p.v }));
        if (hs.some((p) => p.v !== null)) { pts = hs; fromStats += 1; }
      }
      pts = pts.filter((p) => p.t >= period.startMs && p.t <= tEnd + 60000);
      pts = bucketize(pts.map((p) => ({ t: p.t, v: k === 'soc' || p.v === null ? p.v : signed(k, p.v, cfg) })), period.startMs, period.endMs, MAX_POINTS);
      if (pts.length) series[k] = pts;
    }
    if (fromStats) { notes.push('The recorder no longer holds this day in full, so hourly averages are shown.'); sourceText = 'Hourly averages.'; }
    else sourceText = 'Recorder history.';
    totals = dayTotals(cfg, period, results, states, nowMs);
  } else {
    const change = results.change || {};
    const soc = cfg.entities.soc ? parseStatistics((results.socMean || {})[cfg.entities.soc], 'mean') : [];
    const byKey = {};
    for (const k of ENERGY_KEYS) if (cfg.energy && cfg.energy[k]) byKey[k] = parseStatistics(change[cfg.energy[k]], 'change');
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
    totals = {};
    for (const k of ENERGY_KEYS) if (byKey[k]) totals[k] = sumChange(byKey[k]);
    sourceText = 'Long-term statistics (the latest hour may still be filling in).';
    if (!Object.keys(byKey).length) notes.push('No energy counters are configured, so the long periods cannot be drawn.');
  }
  const hasData = Object.keys(series).length > 0;
  return {
    mode: plan.mode, period, series, hidden, tz, nowMs, notes, totals, unit, hasData, loading, sourceText,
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
      const rows = parseStatistics((results.dayChange || {})[cfg.energy[k]], 'change');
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
      this._root.addEventListener('pointerleave', () => this._hideTip());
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
  _measure() {
    const w = typeof this.getBoundingClientRect === 'function' ? Math.round(this.getBoundingClientRect().width) : 0;
    if (w && w !== this._width) { this._width = w; return w; }
    return 0;
  }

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

  _render() {
    if (!this._root) { if (this.attachShadow) this.connectedCallback(); if (!this._root) return; }
    let body;
    if (!this._cfg) body = renderConfigError(this._cfgErrors || ['Not configured.']);
    else if (!this._model) body = renderCard(this._emptyModel(this._period2(), true), { title: this._cfg.title, width: this._width || 640 });
    else body = renderCard(this._model, { title: this._cfg.title, width: this._width || 640 });
    this._root.innerHTML = `<style>${STYLE}</style><ha-card>${body}</ha-card>`;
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
    const r = svg.getBoundingClientRect();
    const px = ev.clientX - r.left;
    const scale = r.width / (this._width || 640);
    const g = buildChart(this._model, this._width || 640, this._width < 420 ? 260 : 300);
    const t = this._model.period.startMs + ((px / scale - g.plot.l) / (g.plot.r - g.plot.l)) * (this._model.period.endMs - this._model.period.startMs);
    if (!(t >= this._model.period.startMs && t <= this._model.period.endMs)) { this._hideTip(); return; }
    tip.innerHTML = renderTip(tooltipFor(this._model, t));
    tip.style.display = 'block';
    const w = wrap.getBoundingClientRect();
    const pos = placeTip({ w: w.width, h: w.height }, { w: tip.offsetWidth || 160, h: tip.offsetHeight || 100 }, { x: ev.clientX - w.left, y: ev.clientY - w.top });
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
