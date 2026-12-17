// The deterministic synthetic winter day of the ECCO render rig. SYNTHETIC DATA, NOT A LIVE SYSTEM.
//
// A port of the simDay() of the 14 Dec offline demo (same mulberry32 generator, same day seeds, same per-day overrides), so every
// figure the rig shows for 12 and 13 Dec 2026 equals the figures of the earlier renders. One file, two homes: Node loads it with
// require (createRequire) and the page loads the very same text, so the history the stand-in serves and the states the scenario
// table holds can never disagree. No network, no files, no clock: the instant is always an argument.
(function (root, factory) {
  'use strict';
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  else root.SynthDay = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const DAY = 86400000, STEP = 300000, HOUR = 3600000, CAP_KWH = 15;
  const D12 = 1797033600000;              // 12 Dec 2026 00:00 UTC (London time equals UTC in December)
  const D13 = D12 + DAY;                  // Sunday 13 Dec 2026
  const LAT = 51.5072, LON = -0.1276;

  // per-day overrides exactly as the demo scenarios define them: an anchor pins PV and house load around an hour of the day
  const DEFAULT_DAYS = {
    [D13]: { soc0: 22, cloud: 0.5, pts: [{ h: 2.17, hw: 0.7, ramp: 0.8, pv: 0, house: 1400 }] },      // Sun 13 Dec 02:10 (Gentle running)
    [D12]: { soc0: 22, cloud: 0.88, pts: [{ h: 12.0, hw: 0.3, ramp: 0.7, pv: 850, house: 1400 }] },   // Sat 12 Dec 12:00
  };

  const midnightUtc = (ms) => Math.floor(ms / DAY) * DAY;

  function rng(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  /** One day of 288 five-minute rows: {t, h, pv, house, bat, grid, soc}. W, battery positive = charging, grid positive = import. */
  function simDay(startMs, days) {
    const table = days || DEFAULT_DAYS;
    const P = table[startMs] || {};
    const r = rng(Math.floor(startMs / DAY) * 7919 + 13);
    const cloud = P.cloud !== undefined ? P.cloud : 0.35 + 0.6 * r();
    const peak = 1.0, len = 7.4;
    let soc = P.soc0 !== undefined ? P.soc0 : 22 + 8 * r();
    const target = P.target !== undefined ? P.target : 80;
    const rows = [];
    for (let i = 0; i < 288; i++) {
      const h = i / 12, t = startMs + i * STEP;
      const x = (h - 12.1) / (len / 2);
      let pv = Math.abs(x) < 1 ? peak * cloud * Math.pow(Math.cos(Math.PI / 2 * x), 1.4) * (0.9 + 0.2 * r()) : 0;
      let house = (0.4 + 0.1 * r() + (h > 6.5 && h < 9 ? 0.6 : 0) + (h > 11 && h < 13.5 ? 0.4 : 0)
        + (h > 17 && h < 22.5 ? 1.0 + 0.5 * r() : 0) + (r() < 0.05 ? 1.6 + 1.2 * r() : 0)) * (P.houseK !== undefined ? P.houseK : 1);
      for (const a of (P.pts || [])) {
        const d = Math.abs(h - a.h), w = d <= a.hw ? 1 : Math.max(0, 1 - (d - a.hw) / a.ramp);
        if (w > 0) {
          if (a.pv !== undefined) pv = pv * (1 - w) + (a.pv / 1000) * w;
          if (a.house !== undefined) house = house * (1 - w) + (a.house / 1000) * w;
        }
      }
      let bat = 0;
      const night = h >= 0.5 && h < 4.5;
      if (night && soc < target) bat = P.gentleKw !== undefined ? P.gentleKw : 3.0;
      else if (pv > house) bat = soc < 100 ? Math.min(pv - house, 5) : 0;
      else if (h >= 6 && soc > 10) bat = -Math.min(house - pv, 5);
      soc = Math.max(0, Math.min(100, soc + (bat * (STEP / 3600000)) / CAP_KWH * 100));
      rows.push({ t, h, pv: pv * 1000, house: house * 1000, bat: bat * 1000, grid: (house + bat - pv) * 1000, soc });
    }
    return rows;
  }

  const FIELD = {
    solar: (x) => x.pv, house: (x) => x.house, import: (x) => Math.max(x.grid, 0), export: (x) => Math.max(-x.grid, 0),
    charge: (x) => Math.max(x.bat, 0), discharge: (x) => Math.max(-x.bat, 0),
  };
  /** kWh of one flow from the start of the rows up to and including the row starting at upTo. */
  function kwhOf(rows, key, upTo) {
    const f = FIELD[key];
    if (!f) throw new Error('unknown flow ' + key);
    let s = 0;
    for (const x of rows) { if (x.t > upTo) break; s += f(x) * (STEP / 3600000) / 1000; }
    return s;
  }
  /** The last row at or before `ms`. */
  function rowAt(rows, ms) {
    let last = rows[0];
    for (const x of rows) { if (x.t <= ms) last = x; else break; }
    return last;
  }

  /** The sun over London by the standard NOAA-style formulas (sun.sun and the sunrise and sunset times). */
  function sunAt(ms) {
    const d = new Date(ms);
    const y0 = Date.UTC(d.getUTCFullYear(), 0, 0);
    const doy = Math.floor((ms - y0) / DAY);
    const frac = (d.getUTCHours() + d.getUTCMinutes() / 60) / 24;
    const g = (2 * Math.PI / 365) * (doy - 1 + (frac * 24 - 12) / 24);
    const eot = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
    const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g)
      - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
    const tst = (d.getUTCHours() * 60 + d.getUTCMinutes() + eot + 4 * LON);
    const ha = (tst / 4 - 180) * Math.PI / 180, lat = LAT * Math.PI / 180;
    const el = Math.asin(Math.sin(lat) * Math.sin(decl) + Math.cos(lat) * Math.cos(decl) * Math.cos(ha)) * 180 / Math.PI;
    return { el, rising: ha < 0 };
  }
  function nextCrossing(fromMs, up) {
    let prev = sunAt(fromMs).el;
    for (let t = fromMs + 60000; t < fromMs + 2 * DAY; t += 60000) {
      const e = sunAt(t).el;
      if (up ? (prev < -0.833 && e >= -0.833) : (prev >= -0.833 && e < -0.833)) return t;
      prev = e;
    }
    return fromMs + DAY;
  }

  /** A cache of simulated days keyed by midnight, so history, statistics and states of one page agree. */
  function makeWorld(days) {
    const table = days || DEFAULT_DAYS;
    const cache = new Map();
    return { day(ms) { const k = midnightUtc(ms); if (!cache.has(k)) cache.set(k, simDay(k, table)); return cache.get(k); }, days: table };
  }

  return { DAY, STEP, HOUR, CAP_KWH, D12, D13, LAT, LON, DEFAULT_DAYS, midnightUtc, rng, simDay, kwhOf, rowAt, sunAt, nextCrossing, makeWorld };
});
