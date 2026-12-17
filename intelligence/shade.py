"""Shade learning: what the roof actually produces at each sun position (offline, read-only, SHADOW advice only).

A forecast source and the sunrise time know nothing about trees and buildings. This module learns, per PV array, a
transmission atlas T(sun azimuth, sun elevation) = measured power / clear-sky power, from the array's own history.

  * Sun position: NOAA solar-calculator equations. Latitude and longitude are RUNTIME inputs (Home Assistant's location),
    never stored in this repository.
  * Clear-sky power per array: Kasten-Young air mass, Meinel beam fit, flat 10 % diffuse, on the array's tilted plane.
    Absolute accuracy does not matter: a constant error is removed by the normalisation step, only the shape does.
  * The atlas: per (azimuth, elevation) cell, a high quantile (default p90) of measured / clear-sky over many days. Clouds
    only REDUCE output, so the upper envelope is the shade; no clear-day classifier is needed. A cell is reported only
    with at least `min_count` samples on at least `min_days` different days; the rest are "not learned" (never guessed).
  * Seasons (leaf-on / leaf-off). Foliage is an annual cycle, and a given sky cell is visited on only a few days around two
    dates a year. Rule: every sample is weighted by the larger of (a) recency, 0.5 ** (age / half_life_days), and
    (b) season_weight x a kernel on the day-of-year distance to the as-of date (so last year's same-season visit still
    counts, at most 0.6). Samples older than max_age_days or after the as-of time are ignored. The weighted quantile
    therefore follows the current leaf state. `detect_season_shift` reports when recent days no longer match the atlas.
  * Hour factors: for any date, the sun path through the atlas gives a 0-1 factor per local hour; unlearned cells count as
    1.0 (no dampening) and lower that hour's `learned` fraction, which also sets a coverage flag.
  * Learned useful-PV start: per date, when output first reaches a useful fraction of the clear-sky output, with the
    p10/p50/p90 over recent days. This replaces assumptions based on sunrise.
  * Calibration: forecast versus actual hourly energy with and without the factors. Evidence for a confidence decision,
    never the decision.

Pure functions on plain data: no clock reads, no network, no file writes, deterministic. Nothing here commands anything."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable, Iterable, Mapping, Sequence

from . import stats
from .timeutil import day_bounds, ts as to_ts, utc_from_ts, zone

DEG = math.pi / 180.0
EXPORT_FORMAT = "ecco-shade-export-v1"
# (UTC epoch seconds at the START of the interval, mean watts over it[, curtailed]). A third element True marks a sample the
# inverter held back (battery full, export at its limit): output then says nothing about shade, so learning skips it.
Sample = tuple


def is_curtailed(s: Sample) -> bool:
    return len(s) > 2 and bool(s[2])


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


# ---------------------------------------------------------------------------------------------------- sun position
def sun_position(t_utc: float, lat: float, lon: float) -> tuple[float, float]:
    """(azimuth deg clockwise from north, geometric elevation deg) at UTC epoch seconds `t_utc`. NOAA / Meeus."""
    jd = t_utc / 86400.0 + 2440587.5
    T = (jd - 2451545.0) / 36525.0
    l0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360.0
    m = 357.52911 + T * (35999.05029 - 0.0001537 * T)
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    c = (math.sin(m * DEG) * (1.914602 - T * (0.004817 + 0.000014 * T))
         + math.sin(2 * m * DEG) * (0.019993 - 0.000101 * T) + math.sin(3 * m * DEG) * 0.000289)
    omega = 125.04 - 1934.136 * T
    lam = l0 + c - 0.00569 - 0.00478 * math.sin(omega * DEG)
    eps0 = 23.0 + (26.0 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60.0) / 60.0
    eps = eps0 + 0.00256 * math.cos(omega * DEG)
    decl = math.asin(math.sin(eps * DEG) * math.sin(lam * DEG)) / DEG
    y = math.tan(eps * DEG / 2.0) ** 2
    eot = 4.0 / DEG * (y * math.sin(2 * l0 * DEG) - 2 * e * math.sin(m * DEG)
                       + 4 * e * y * math.sin(m * DEG) * math.cos(2 * l0 * DEG)
                       - 0.5 * y * y * math.sin(4 * l0 * DEG) - 1.25 * e * e * math.sin(2 * m * DEG))
    minutes = (t_utc % 86400.0) / 60.0
    tst = (minutes + eot + 4.0 * lon) % 1440.0
    ha = tst / 4.0 - 180.0
    cos_zen = _clamp(math.sin(lat * DEG) * math.sin(decl * DEG)
                     + math.cos(lat * DEG) * math.cos(decl * DEG) * math.cos(ha * DEG), -1.0, 1.0)
    zen = math.acos(cos_zen) / DEG
    den = math.cos(lat * DEG) * math.sin(zen * DEG)
    if abs(den) < 1e-9:
        az = 180.0
    else:
        a = math.acos(_clamp((math.sin(lat * DEG) * cos_zen - math.sin(decl * DEG)) / den, -1.0, 1.0)) / DEG
        az = (a + 180.0) % 360.0 if ha > 0 else (540.0 - a) % 360.0
    return az, 90.0 - zen


# Fewest distinct days from which an hourly-mean atlas found at least 80 % of the planted interior dark cells with a false-dark rate of at most 5 %,
# on synthetic autumn data (25 % clear days, half-leaf canopy, clear-sky model orientation off by up to 10 degrees). It is DERIVED by
# test_intel_shade_validation.py (which fails if this constant and the measurement disagree). A floor, not a promise: a model orientation
# wrong by 25 degrees defeats the hourly mode at any number of days, which is what the real-data check found. The floor is where the cell sample
# minimum bites: HOURLY_DEFAULTS needs min_count 4 samples on at least min_days 3 distinct days per cell, and a cell gets about ONE hourly
# sample per day, so three days give three samples (below min_count) and four days are the least; the owner-facing margin is
# PROPOSED["min_hourly_atlas_days"] in shade_report.py. (Day windows in this module that are built from UTC epoch days, such as _clearest_days
# and the paired-cell windows, use UTC days, not local days: harmless for a sun-position comparison, and documented in SHADE_LEARNING.md.)
HOURLY_MIN_DAYS = 4

HOURLY_DEFAULTS = {"az_bin_deg": 6.0, "el_bin_deg": 3.0, "min_count": 4, "min_days": 3, "pool_radius": 1, "fill_gaps": True}


# ---------------------------------------------------------------------------------------------------- arrays, config
@dataclass(frozen=True)
class ArrayConfig:
    """One PV array (PV1 / PV2). Tilt, azimuth and size come from the site profile, never from this file."""
    name: str
    kwp: float
    tilt_deg: float
    azimuth_deg: float            # compass: 180 = south, 90 = east
    performance_ratio: float = 0.85

    def __post_init__(self) -> None:
        ok = (self.name and self.kwp > 0 and 0 <= self.tilt_deg <= 90 and 0 <= self.azimuth_deg <= 360
              and 0.3 <= self.performance_ratio <= 1.0)
        if not ok:
            raise ValueError(f"ArrayConfig {self!r} is not acceptable")


@dataclass(frozen=True)
class ShadeConfig:
    az_bin_deg: float = 3.0
    el_bin_deg: float = 1.5
    quantile: float = 0.90              # upper envelope; clouds only reduce output
    min_count: int = 6                  # samples per cell
    min_days: int = 3                   # distinct days per cell
    pool_radius: int = 0                # 1 = pool the 3x3 neighbourhood (more data per cell, blurrier edges)
    fill_gaps: bool = False             # also learn EMPTY cells next to sampled ones (pooled from the neighbourhood); for hourly means, whose
                                        # samples sit at hour-spaced sun positions and leave gaps between them
    el_min_deg: float = 2.0
    min_clear_w_per_kwp: float = 15.0   # below this the ratio is noise (inverter start-up, sensor offset)
    ratio_cap: float = 1.5
    normalise: bool = True              # divide by the p90 over cells so a constant PR / unit error cancels
    norm_quantile: float = 0.90
    half_life_days: float = 45.0
    season_weight: float = 0.6
    season_sigma_days: float = 21.0
    max_age_days: int = 800
    interval_s: int = 300               # sample interval of the export: 300 (raw / 5-minute) or 3600 (HA hourly long-term statistics)
    hourly_substep_s: int = 300         # coarse samples (>= 30 min): the clear-sky expectation is averaged over the interval in steps of this size
    useful_fraction: float = 0.5        # "useful" = output at least this share of clear-sky ...
    useful_min_w_per_kwp: float = 20.0  # ... and at least this absolute level
    learned_ok: float = 0.9             # hour learned fraction >= this: flag "ok"
    learned_min: float = 0.5            # below this: "unlearned"

    @property
    def coarse(self) -> bool:
        """True for hourly-mean samples (the mean of a whole hour of power, as Home Assistant's long-term statistics keep it)."""
        return self.interval_s >= 1800

    @staticmethod
    def for_interval(interval_s: int, **over) -> "ShadeConfig":
        """Defaults suited to the sample interval. Hourly means move ~15 degrees of azimuth per hour, so the cells are wider and
        the minimum count lower than for 5-minute data (the measured trade-off is in docs/intelligence/SHADE_LEARNING.md)."""
        if interval_s >= 1800:
            base = dict(interval_s=interval_s, **HOURLY_DEFAULTS)
        else:
            base = dict(interval_s=interval_s)
        return ShadeConfig(**{**base, **over})

    def __post_init__(self) -> None:
        ok = (0 < self.az_bin_deg <= 15 and 0 < self.el_bin_deg <= 10 and 0.5 <= self.quantile < 1.0
              and self.min_count >= 1 and self.min_days >= 1 and 0 <= self.pool_radius <= 2
              and self.half_life_days > 0 and 0 <= self.season_weight <= 1 and self.interval_s > 0
              and self.hourly_substep_s > 0 and (not self.coarse or self.interval_s % self.hourly_substep_s == 0))
        if not ok:
            raise ValueError("ShadeConfig value not acceptable")


# ---------------------------------------------------------------------------------------------------- clear sky
def _clear_sky_irradiance(el: float) -> tuple[float, float]:
    """(beam normal, diffuse horizontal) W/m2 for a clear sky; zero at or below the horizon."""
    if el <= 0:
        return 0.0, 0.0
    am = 1.0 / (math.sin(el * DEG) + 0.50572 * (el + 6.07995) ** -1.6364)
    dni = 1353.0 * 0.7 ** (am ** 0.678)
    return dni, 0.1 * dni


def plane_components(az: float, el: float, arr: ArrayConfig) -> tuple[float, float]:
    """(beam, diffuse) W/m2 on the array plane."""
    dni, dhi = _clear_sky_irradiance(el)
    if dni <= 0:
        return 0.0, 0.0
    tilt = arr.tilt_deg * DEG
    cos_inc = (math.sin(el * DEG) * math.cos(tilt)
               + math.cos(el * DEG) * math.sin(tilt) * math.cos((az - arr.azimuth_deg) * DEG))
    return dni * max(0.0, cos_inc), dhi * (1.0 + math.cos(tilt)) / 2.0


def clear_sky_w(az: float, el: float, arr: ArrayConfig) -> float:
    """Clear-sky expected power of the array in watts."""
    beam, diffuse = plane_components(az, el, arr)
    return arr.kwp * arr.performance_ratio * (beam + diffuse)


# ---------------------------------------------------------------------------------------------------- sample geometry
def _sun_at(t: int, lat: float, lon: float, cache: dict) -> tuple[float, float]:
    sp = cache.get(t)
    if sp is None:
        sp = cache[t] = sun_position(t, lat, lon)
    return sp


def _geometry(t0: int, arr: ArrayConfig, lat: float, lon: float, cfg: ShadeConfig, cache: dict) -> tuple[float, float, float, float] | None:
    """(azimuth, elevation, clear-sky watts, sunlit share) that a sample starting at `t0` is compared with, or None when the sun is
    too low. 5-minute samples: the sun at the interval midpoint. Hourly-mean samples: the clear-sky power is the MEAN over the
    same hour on the same sun path (zero while the sun is down, as the measured mean also includes that), and the cell is the
    clear-sky-weighted mean sun position of the hour; sunrise hours with under half the hour sunlit are skipped."""
    if not cfg.coarse:
        az, el = _sun_at(t0 + cfg.interval_s // 2, lat, lon, cache)
        if el < cfg.el_min_deg:
            return None
        return az, el, clear_sky_w(az, el, arr), 1.0
    n = cfg.interval_s // cfg.hourly_substep_s
    tot = sx = sy = se = 0.0
    lit = 0
    for k in range(n):
        az, el = _sun_at(t0 + k * cfg.hourly_substep_s + cfg.hourly_substep_s // 2, lat, lon, cache)
        if el <= 0:
            continue
        p = clear_sky_w(az, el, arr)
        if p <= 0:
            continue
        lit += 1
        tot += p
        sx += p * math.sin(az * DEG)
        sy += p * math.cos(az * DEG)
        se += p * el
    if tot <= 0 or lit < n / 2:
        return None
    el_w = se / tot
    if el_w < cfg.el_min_deg:
        return None
    return (math.atan2(sx, sy) / DEG) % 360.0, el_w, tot / n, lit / n


# ---------------------------------------------------------------------------------------------------- atlas
def _weighted_quantile(pairs: list[tuple[float, float]], q: float) -> float:
    """Quantile of (value, weight) pairs, linear between weighted mid-ranks (equal weights match numpy's default closely)."""
    pairs = sorted(pairs)
    total = sum(w for _v, w in pairs)
    if len(pairs) == 1 or total <= 0:
        return pairs[0][0]
    pos, acc = [], 0.0
    for _v, w in pairs:
        pos.append((acc + 0.5 * w) / total)
        acc += w
    if q <= pos[0]:
        return pairs[0][0]
    if q >= pos[-1]:
        return pairs[-1][0]
    for k in range(1, len(pairs)):
        if q <= pos[k]:
            span = pos[k] - pos[k - 1]
            f = 0.0 if span <= 0 else (q - pos[k - 1]) / span
            return pairs[k - 1][0] * (1 - f) + pairs[k][0] * f
    return pairs[-1][0]


def _season_weight(age_days: float, doy_gap: float, cfg: ShadeConfig) -> float:
    recency = 0.5 ** (age_days / cfg.half_life_days)
    seasonal = cfg.season_weight * math.exp(-0.5 * (doy_gap / cfg.season_sigma_days) ** 2)
    return max(recency, seasonal)


def _doy_gap(t_a: float, t_b: float) -> float:
    da = datetime.fromtimestamp(t_a, tz=utc_from_ts(0).tzinfo).timetuple().tm_yday
    db = datetime.fromtimestamp(t_b, tz=utc_from_ts(0).tzinfo).timetuple().tm_yday
    d = abs(da - db)
    return min(d, 365 - d)


@dataclass
class Atlas:
    array: ArrayConfig
    cfg: ShadeConfig
    asof_ts: int
    cells: dict[tuple[int, int], tuple[float, int, int]]    # (az idx, el idx) -> (transmission 0..1, samples, days)
    scale: float                                           # normalisation divisor that was applied (1.0 if none)
    n_samples: int
    n_days: int
    n_cells_seen: int                                      # cells with any sample (learned or not)

    @property
    def n_az(self) -> int:
        return int(round(360.0 / self.cfg.az_bin_deg))

    @property
    def n_el(self) -> int:
        return int(round(90.0 / self.cfg.el_bin_deg))

    def cell_of(self, az: float, el: float) -> tuple[int, int]:
        return (min(self.n_az - 1, int(az // self.cfg.az_bin_deg)), min(self.n_el - 1, int(el // self.cfg.el_bin_deg)))

    def ratio_at(self, az: float, el: float) -> float | None:
        """Bilinear transmission between cell centres over the learned cells; None where nothing is learned nearby."""
        c = self.cfg
        u, v = az / c.az_bin_deg - 0.5, el / c.el_bin_deg - 0.5
        i0, j0 = math.floor(u), math.floor(v)
        fu, fv = u - i0, v - j0
        ws = rs = 0.0
        for dj in (0, 1):
            j = j0 + dj
            if j < 0 or j >= self.n_el:
                continue
            for di in (0, 1):
                cell = self.cells.get(((i0 + di) % self.n_az, j))
                if cell is None:
                    continue
                w = (fu if di else 1 - fu) * (fv if dj else 1 - fv)
                ws += w
                rs += w * cell[0]
        return None if ws < 0.3 else _clamp(rs / ws, 0.0, 1.0)

    def to_dict(self) -> dict:
        return {"array": self.array.name, "asof_ts": self.asof_ts, "scale": round(self.scale, 6), "n_samples": self.n_samples,
                "n_days": self.n_days, "n_cells_seen": self.n_cells_seen, "n_cells_learned": len(self.cells),
                "az_bin_deg": self.cfg.az_bin_deg, "el_bin_deg": self.cfg.el_bin_deg, "quantile": self.cfg.quantile,
                "cells": [[i, j, round(r, 4), n, d] for (i, j), (r, n, d) in sorted(self.cells.items())]}

    @staticmethod
    def from_dict(d: Mapping, arr: ArrayConfig, cfg: ShadeConfig | None = None) -> "Atlas":
        cfg = cfg or ShadeConfig(az_bin_deg=d["az_bin_deg"], el_bin_deg=d["el_bin_deg"], quantile=d["quantile"])
        cells = {(int(i), int(j)): (float(r), int(n), int(k)) for i, j, r, n, k in d["cells"]}
        return Atlas(arr, cfg, int(d["asof_ts"]), cells, float(d["scale"]), int(d["n_samples"]), int(d["n_days"]), int(d["n_cells_seen"]))


def learn_atlas(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, asof_ts: int,
                cfg: ShadeConfig = ShadeConfig(), sun_cache: dict[int, tuple[float, float]] | None = None) -> Atlas:
    """Learn the atlas from samples that ended before `asof_ts` (leak-free). `sun_cache` may be shared between arrays."""
    cache = sun_cache if sun_cache is not None else {}
    n_az, n_el = int(round(360.0 / cfg.az_bin_deg)), int(round(90.0 / cfg.el_bin_deg))
    min_clear = cfg.min_clear_w_per_kwp * arr.kwp
    bins: dict[tuple[int, int], list[tuple[float, float, int]]] = {}
    seen_days: set[int] = set()
    n_samples = 0
    for smp in samples:
        t0, w = smp[0], smp[1]
        if is_curtailed(smp):
            continue
        if t0 + cfg.interval_s > asof_ts or w is None or not math.isfinite(w) or w < 0:
            continue
        age = (asof_ts - t0) / 86400.0
        if age > cfg.max_age_days:
            continue
        g = _geometry(t0, arr, lat, lon, cfg, cache)
        if g is None:
            continue
        az, el, clear, _lit = g
        if clear < min_clear:
            continue
        wt = _season_weight(age, _doy_gap(t0, asof_ts), cfg)
        key = (min(n_az - 1, int(az // cfg.az_bin_deg)), min(n_el - 1, int(el // cfg.el_bin_deg)))
        bins.setdefault(key, []).append((min(cfg.ratio_cap, w / clear), wt, int(t0 // 86400)))
        seen_days.add(int(t0 // 86400))
        n_samples += 1
    raw: dict[tuple[int, int], tuple[float, int, int]] = {}
    r = cfg.pool_radius
    keys = set(bins)
    if cfg.fill_gaps and r > 0:
        keys |= {((i + di) % n_az, j + dj) for (i, j) in bins for di in range(-r, r + 1) for dj in range(-r, r + 1) if 0 <= j + dj < n_el}
    for (i, j) in keys:
        pool = []
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                pool.extend(bins.get(((i + di) % n_az, j + dj), ()))
        days = {d for _v, _w, d in pool}
        if len(pool) < cfg.min_count or len(days) < cfg.min_days:
            continue
        raw[(i, j)] = (_weighted_quantile([(v, w) for v, w, _d in pool], cfg.quantile), len(pool), len(days))
    scale = 1.0
    if cfg.normalise and len(raw) >= 20:
        scale = max(1e-6, stats.quantile([v for v, _n, _d in raw.values()], cfg.norm_quantile))
    cells = {k: (_clamp(v / scale, 0.0, 1.0), n, d) for k, (v, n, d) in raw.items()}
    return Atlas(arr, cfg, asof_ts, cells, scale, n_samples, len(seen_days), len(bins))


def sun_path_cells(lat: float, lon: float, cfg: ShadeConfig, year: int = 2026, every_days: int = 10, step_min: int = 10) -> set[tuple[int, int]]:
    """Cells the sun visits over a year at this latitude (for the coverage report). Illustrative year; depends only on lat/lon."""
    n_az, n_el = int(round(360.0 / cfg.az_bin_deg)), int(round(90.0 / cfg.el_bin_deg))
    out = set()
    d0 = datetime(year, 1, 1, tzinfo=utc_from_ts(0).tzinfo)
    for k in range(0, 366, every_days):
        base = to_ts(d0 + timedelta(days=k))
        for m in range(0, 1440, step_min):
            az, el = sun_position(base + m * 60 + 30, lat, lon)
            if el >= cfg.el_min_deg:
                out.add((min(n_az - 1, int(az // cfg.az_bin_deg)), min(n_el - 1, int(el // cfg.el_bin_deg))))
    return out


def coverage(atlas: Atlas, lat: float, lon: float) -> dict:
    """Share of the year's sun-path cells that are learned, plus the raw counts. 1.0 = the whole sky track is known."""
    path = sun_path_cells(lat, lon, atlas.cfg)
    learned = sum(1 for c in path if c in atlas.cells)
    return {"array": atlas.array.name, "sun_path_cells": len(path), "learned": learned,
            "path_coverage": round(learned / len(path), 3) if path else 0.0, "cells_seen_not_learned": max(0, atlas.n_cells_seen - len(atlas.cells)),
            "days": atlas.n_days, "samples": atlas.n_samples}


# ---------------------------------------------------------------------------------------------------- hour factors
@dataclass(frozen=True)
class HourFactor:
    hour: int               # local hour
    factor: float           # 0-1; 1.0 where nothing is learned or the sun is down
    learned: float          # share (by clear-sky energy) of that hour's sun path covered by learned cells
    clear_wh: float         # clear-sky energy of the array in that hour
    flag: str               # "no_sun" | "ok" | "partial" | "unlearned"

    def to_dict(self) -> dict:
        return {"hour": self.hour, "factor": round(self.factor, 4), "learned": round(self.learned, 3),
                "clear_wh": round(self.clear_wh, 1), "flag": self.flag}


def hour_factors(atlas: Atlas, day: date, lat: float, lon: float, tz_name: str, step_s: int = 120) -> list[HourFactor]:
    """24 local-hour factors for `day`: sum(clear x atlas) / sum(clear) along that day's sun path. Unlearned cells count as 1."""
    tz = zone(tz_name)
    t0, t1 = day_bounds(day, tz)
    e = [0.0] * 24
    d = [0.0] * 24
    known = [0.0] * 24
    for t in range(to_ts(t0), to_ts(t1), step_s):
        mid = t + step_s // 2
        az, el = sun_position(mid, lat, lon)
        if el <= 0:
            continue
        p = clear_sky_w(az, el, atlas.array)
        if p <= 0:
            continue
        h = utc_from_ts(mid).astimezone(tz).hour
        r = atlas.ratio_at(az, el)
        e[h] += p
        d[h] += p * (1.0 if r is None else r)
        known[h] += 0.0 if r is None else p
    out = []
    for h in range(24):
        if e[h] <= 0:
            out.append(HourFactor(h, 1.0, 1.0, 0.0, "no_sun"))
            continue
        learned = known[h] / e[h]
        flag = "ok" if learned >= atlas.cfg.learned_ok else ("unlearned" if learned < atlas.cfg.learned_min else "partial")
        out.append(HourFactor(h, _clamp(d[h] / e[h], 0.0, 1.0), learned, e[h] * step_s / 3600.0, flag))
    return out


def combine_factors(per_array: Mapping[str, Sequence[HourFactor]]) -> list[HourFactor]:
    """Site-level factor per hour: the clear-sky-energy weighted mean over the arrays."""
    out = []
    for h in range(24):
        rows = [f[h] for f in per_array.values()]
        wh = sum(r.clear_wh for r in rows)
        if wh <= 0:
            out.append(HourFactor(h, 1.0, 1.0, 0.0, "no_sun"))
            continue
        learned = sum(r.learned * r.clear_wh for r in rows) / wh
        cfg_ok, cfg_min = 0.9, 0.5
        flag = "ok" if learned >= cfg_ok else ("unlearned" if learned < cfg_min else "partial")
        out.append(HourFactor(h, _clamp(sum(r.factor * r.clear_wh for r in rows) / wh, 0.0, 1.0), learned, wh, flag))
    return out


def day_coverage(factors: Sequence[HourFactor]) -> dict:
    """Day-level coverage flag from hour factors (by clear-sky energy)."""
    wh = sum(f.clear_wh for f in factors)
    learned = sum(f.learned * f.clear_wh for f in factors) / wh if wh > 0 else 0.0
    return {"learned": round(learned, 3), "flag": "ok" if learned >= 0.9 else ("unlearned" if learned < 0.5 else "partial"),
            "unlearned_hours": [f.hour for f in factors if f.flag in ("partial", "unlearned")]}


def shade_hour_shape(base_shape: Sequence[float], factors: Sequence[HourFactor]) -> list[float]:
    """Integration point for pv.pv_hour_shape (SHADOW advice only): the 24-slot share-of-day shape multiplied by the factors
    and renormalised, so the DAY total is unchanged and only its distribution moves (the whole-day ratio of pv.py already
    carries the average shade). A shape that would become all zero is returned unchanged."""
    adj = [max(0.0, b) * _clamp(f.factor, 0.0, 1.0) for b, f in zip(base_shape, factors)]
    s = sum(adj)
    return [a / s for a in adj] if s > 0 else list(base_shape)


# ---------------------------------------------------------------------------------------------------- useful-PV start
@dataclass(frozen=True)
class DayStart:
    day: date
    actual_min: float | None      # local minutes after midnight when output first reached the useful level (None: never)
    clear_min: float | None       # the same for the clear-sky curve (what an unshaded site would show)

    @property
    def delay_min(self) -> float | None:
        return None if self.actual_min is None or self.clear_min is None else self.actual_min - self.clear_min


def useful_starts(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, tz_name: str,
                  cfg: ShadeConfig = ShadeConfig(), sun_cache: dict[int, tuple[float, float]] | None = None) -> dict[date, DayStart]:
    """Per local date: first time (two consecutive samples) the array reaches max(useful_fraction x clear-sky,
    useful_min_w_per_kwp x kWp), before local 14:00. Days with too few samples are skipped."""
    tz = zone(tz_name)
    cache = sun_cache if sun_cache is not None else {}
    floor_w = cfg.useful_min_w_per_kwp * arr.kwp
    if cfg.coarse:
        return _useful_starts_hourly(samples, arr, lat, lon, tz, cfg, cache, floor_w)
    by_day: dict[date, list[tuple[float, float, float, int]]] = {}
    for smp in sorted(samples):
        t0, w = smp[0], smp[1]
        if is_curtailed(smp):
            continue
        mid = t0 + cfg.interval_s // 2
        sp = cache.get(mid)
        if sp is None:
            sp = cache[mid] = sun_position(mid, lat, lon)
        if sp[1] < 0 or w is None or not math.isfinite(w):
            continue
        loc = utc_from_ts(mid).astimezone(tz)
        if loc.hour >= 14:
            continue
        by_day.setdefault(loc.date(), []).append((loc.hour * 60 + loc.minute + loc.second / 60.0, w, clear_sky_w(sp[0], sp[1], arr), t0))
    out: dict[date, DayStart] = {}
    for d, rows in by_day.items():
        if len(rows) < 6:
            continue
        def first(ok: Callable[[float, float], bool], idx_w: int) -> float | None:
            # "two consecutive samples" means consecutive in TIME: a missing sample between two useful ones must not join them
            for k in range(len(rows) - 1):
                if rows[k + 1][3] - rows[k][3] == cfg.interval_s and ok(rows[k][idx_w], rows[k][2]) and ok(rows[k + 1][idx_w], rows[k + 1][2]):
                    return rows[k][0]
            return None
        act = first(lambda w, c: w >= max(floor_w, cfg.useful_fraction * c), 1)
        clr = first(lambda w, c: w >= max(floor_w, cfg.useful_fraction * c), 2)
        out[d] = DayStart(d, act, clr)
    return out


def _useful_starts_hourly(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, tz, cfg: ShadeConfig, cache: dict,
                          floor_w: float) -> dict[date, DayStart]:
    """The same question from hourly means. An hour is 'useful' when its mean power reaches max(floor, fraction x the hour's mean
    clear-sky power); the start is the first of two consecutive useful hours. Inside the hour it is placed by linear
    interpolation of (power - threshold) between the centres of the previous and that hour, so the answer is finer than the hour
    but is only as good as that straight-line assumption (the measured error is in SHADE_LEARNING.md)."""
    half = cfg.interval_s / 2.0 / 60.0
    by_day: dict[date, list[tuple[float, float, float, int]]] = {}
    for smp in sorted(samples):
        t0, w = smp[0], smp[1]
        if is_curtailed(smp) or w is None or not math.isfinite(w):
            continue
        g = _geometry(t0, arr, lat, lon, cfg, cache)
        if g is None:
            continue
        loc = utc_from_ts(t0 + cfg.interval_s // 2).astimezone(tz)
        if loc.hour >= 14:
            continue
        by_day.setdefault(loc.date(), []).append((loc.hour * 60 + loc.minute + loc.second / 60.0, w, g[2], t0))
    out: dict[date, DayStart] = {}

    def first(rows: list, idx_w: int) -> float | None:
        thr = [max(floor_w, cfg.useful_fraction * r[2]) for r in rows]
        g = [r[idx_w] - t for r, t in zip(rows, thr)]
        for k in range(len(rows) - 1):
            if g[k] >= 0 and g[k + 1] >= 0 and rows[k + 1][3] - rows[k][3] == cfg.interval_s:      # consecutive hours, not just neighbours in the list
                if k > 0 and g[k - 1] < 0 and abs(rows[k][0] - rows[k - 1][0] - cfg.interval_s / 60.0) < 1e-6:
                    f = -g[k - 1] / (g[k] - g[k - 1])
                    return rows[k - 1][0] + f * (rows[k][0] - rows[k - 1][0])
                return rows[k][0] - half
        return None

    for d, rows in by_day.items():
        if len(rows) < 3:
            continue
        out[d] = DayStart(d, first(rows, 1), first(rows, 2))
    return out


def useful_start_distribution(starts: Mapping[date, DayStart], day: date, window_days: int = 21,
                              abs_starts: Mapping[str, Mapping[date, "AbsStart"]] | None = None) -> dict:
    """p10 / p50 / p90 of the local minute the array first reached the useful level, over the `window_days` before `day`
    (the clear-sky equivalent and the median delay are alongside). Cloudy days start later, so p10 is the clear-day case.
    This is the RELATIVE definition (at least half of an UNSHADED clear sky), which a heavily shaded site rarely meets: `start_share` says how
    often it found a start. With `abs_starts` (from `useful_starts_absolute`) the ABSOLUTE definition is reported alongside under "absolute"."""
    rows = [s for d, s in starts.items() if 0 < (day - d).days <= window_days]
    acts = [s.actual_min for s in rows if s.actual_min is not None]
    clears = [s.clear_min for s in rows if s.clear_min is not None]
    delays = [s.delay_min for s in rows if s.delay_min is not None]
    res: dict = {"day": day.isoformat(), "window_days": window_days, "n_days": len(rows), "n_started": len(acts)}
    if len(acts) >= 3:
        res.update(p10=round(stats.quantile(acts, 0.10), 1), p50=round(stats.quantile(acts, 0.50), 1), p90=round(stats.quantile(acts, 0.90), 1))
    else:
        res.update(p10=None, p50=None, p90=None)
    res["start_share"] = round(len(acts) / len(rows), 3) if rows else None
    res["definition"] = "relative: output >= max(floor, useful_fraction x unshaded clear sky)"
    res["clear_p50"] = round(stats.median(clears), 1) if clears else None
    res["delay_p10"] = round(stats.quantile(delays, 0.10), 1) if len(delays) >= 3 else None
    res["delay_p50"] = round(stats.median(delays), 1) if len(delays) >= 3 else None
    if abs_starts is not None:
        res["absolute"] = _abs_distribution(abs_starts, day, window_days)
        res["absolute_definition"] = "absolute: first time the output reaches a fixed power (hourly data: known to the hour only)"
    return res


# ---------------------------------------------------------------------------------------------------- season change (forward model)
# Redesign of the season detectors (owner directive r10, 17 Nov 2026). The old detectors keyed every measurement to the sun position at the MIDPOINT of its sample, so an
# hourly mean (which mixes the sun positions of a whole hour) read the drift of the sun path through the year as a change of the scene: an unchanged hourly scene was
# flagged on 54 to 74 % of days. The redesign works FORWARD instead:
#   * every sample carries its FOOTPRINT: the clear-sky-weighted share of the sample's sun positions that fall on each node of the sky grid (bilinear over the grid, so a
#     sub-hour sun path is integrated, not collapsed to its midpoint). A 5-minute sample has one position; an hourly mean has twelve;
#   * the weather is cancelled by a same-day differential: the day's sky factor is measured on the day's OPEN-sky samples (sun above the shade, from the long-term atlas)
#     and every other sample of that day is divided by it (y = measured / (clear-sky x sky factor)). Days with no open-sky sample, or too overcast, are dropped, not guessed;
#   * two samples are COMPARED only when their footprints overlap (overlap = sum of the node-wise minima, at least `overlap_min`): then the sun-path drift cancels because both
#     integrate the same part of the sky, and any difference y_new - y_old is a change of the scene (plus noise). A fine (5-minute) sample must also sit on a flat part of
#     the shade (its two time neighbours agree), because a sample next to an edge of the shade moves with the sun path alone;
#   * a change is reported only when the pairs say so with a margin over their own noise: a day-clustered jackknife standard error, a minimum number of pairs and days, and
#     for 'no change' a confidence interval that lies inside +-material (an equivalence test). Too little overlap gives INSUFFICIENT_DATA, never a pass. Around the equinoxes the
#     declination moves 0.3 to 0.4 degrees a day, the sun path then never revisits a position within weeks, and hourly means rarely overlap: the honest answer there is NOT PROVEN.
# Nothing here reads a clock, the network or a file, and nothing here enables, schedules or recommends exporting.
SEASON_PARAMS = {
    # hourly (coarse) samples. `overlap_min`: footprints must share at least this much of their weight (a mismatch of m moves a pair by up to m x the edge height).
    # `bias_scale` / `range_floor`: how much of the worst-case sun-path bias (see _season_stat) a statistic must allow for. An hourly footprint is a first-moment match only (an
    # edge INSIDE a node, or between the twelve sub-positions, is invisible to it, and the hourly atlas is blurred), so a mismatch is assumed to cross at least 0.3 of
    # transmission even where the atlas sees a flat patch (scale 1, floor 0.3). A fine sample is gated on FLATNESS instead (its time neighbours agree), which removes the edge
    # samples where the sun path alone moves the value: no bias term (scale 0).
    "coarse": {"overlap_min": 0.60, "slot_s": 3600, "flat_tol": None, "range_floor": 0.30, "bias_scale": 1.0, "step_slot_s": 3600},
    # 5-minute (fine) samples: one position each, so the match is tighter in position and the sample must be flat against its neighbours in time.
    "fine": {"overlap_min": 0.40, "slot_s": 900, "flat_tol": 0.06, "range_floor": 0.0, "bias_scale": 0.0, "step_slot_s": 300},
}
SEASON_COMMON = {
    "lag_min_days": 1,          # a pair needs an older and a newer day
    "lag_max_days": 60,
    "y_band": (0.10, 0.90),     # a pair informs only where the shade is neither dark (trunk, always dark) nor open (nothing to learn): mean y inside this band
    "sky_s0": 0.02,             # per-sample noise floor of y on a clear day (the measurement noise of the sensors)
    "sky_kappa": 0.30,          # extra scatter of y per unit of missing clearness: hour-to-hour cloud variability grows as the sky gets cloudier
    "sky_min": 0.50,            # days below half the clear level (share of the 90th percentile of the day sky factors) are too overcast: the shade is invisible in a diffuse sky
    "open_share_min": 0.90,     # a sample is an OPEN-sky reference when at least this share of its footprint lies in atlas cells at or above `open_cell_min`
    "open_cell_min": 0.90,
    "bias_floor": 0.03,         # model error of a matched pair that no overlap removes (discretisation of the sky grid)
    "min_pairs": 20, "min_days": 4,
    "min_slots": 2,             # block detector: at least this many time-of-day slots must have a fit (each slot is an independent estimate of the same change)
    "min_slot_old": 6,          # block detector: a time-of-day slot needs this many older days (spread over at least min_slot_span days) to have a trend
    "min_slot_span": 8,
    "z_detect": 3.0,            # a detection needs this many standard errors
    "z_equiv": 1.96,            # 'no change' needs the 95 % interval inside +-material
    "ref_days": 90,             # history before the lookback that fixes the clear level of the sky factor
    "material": 0.10,           # paired check: change of the shade over the lookback that counts as a change (units of transmission)
    "step": 0.25,               # block detector: change between a block and the days before it that counts as an abrupt change
}


def _season_params(cfg: "ShadeConfig", over: Mapping | None) -> dict:
    p = {**SEASON_COMMON, **SEASON_PARAMS["coarse" if cfg.coarse else "fine"]}
    for k, v in (over or {}).items():
        if k not in p:
            raise ValueError(f"unknown season parameter {k!r}")
        p[k] = v
    return p


def _season_rows(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, cfg: ShadeConfig, cache: dict, t_lo: int, t_hi: int,
                 open_cells: set) -> list[tuple]:
    """(day, t0, rho, footprint, open_share, clear) per usable sample that lies inside [t_lo, t_hi) (a sample that ends after t_hi is not used: leak-free): rho = measured / mean clear-sky power `clear` of the sample's interval; footprint = {node: weight}
    (weights add up to 1, bilinear over the grid nodes, clear-sky weighted over the sub-positions); open_share = share of the footprint in atlas cells at or above
    open_cell_min. Curtailed, negative, non-finite samples and samples with too little sun are skipped (as in _geometry)."""
    az_bin, el_bin = cfg.az_bin_deg, cfg.el_bin_deg
    n_az, n_el = int(round(360.0 / az_bin)), int(round(90.0 / el_bin))
    min_clear = cfg.min_clear_w_per_kwp * arr.kwp
    n = cfg.interval_s // cfg.hourly_substep_s if cfg.coarse else 1
    out: list[tuple] = []
    for smp in samples:
        t0, w = smp[0], smp[1]
        if not (t_lo <= t0 and t0 + cfg.interval_s <= t_hi) or is_curtailed(smp) or w is None or not math.isfinite(w) or w < 0:
            continue
        subs: list[tuple[float, float, float]] = []
        tot = 0.0
        for k in range(n):
            tm = t0 + ((k * cfg.hourly_substep_s + cfg.hourly_substep_s // 2) if cfg.coarse else cfg.interval_s // 2)
            az, el = _sun_at(tm, lat, lon, cache)
            if el <= 0:
                continue
            pw = clear_sky_w(az, el, arr)
            if pw <= 0:
                continue
            subs.append((az, el, pw))
            tot += pw
        if not subs or tot <= 0 or (cfg.coarse and len(subs) < n / 2):
            continue
        if sum(pw * e for _a, e, pw in subs) / tot < cfg.el_min_deg:
            continue
        clear_mean = tot / n
        if clear_mean < min_clear:
            continue
        fp: dict[tuple[int, int], float] = {}
        osh = 0.0
        for az, el, pw in subs:
            q = pw / tot
            u, v = az / az_bin - 0.5, el / el_bin - 0.5
            i0, j0 = math.floor(u), math.floor(v)
            fu, fv = u - i0, v - j0
            for dj in (0, 1):
                j = min(max(j0 + dj, 0), n_el - 1)
                for di in (0, 1):
                    wg = (fu if di else 1.0 - fu) * (fv if dj else 1.0 - fv)
                    if wg > 0.0:
                        key = ((i0 + di) % n_az, j)
                        fp[key] = fp.get(key, 0.0) + q * wg
            if (min(n_az - 1, int(az // az_bin)), min(n_el - 1, int(el // el_bin))) in open_cells:
                osh += q
        out.append((int(t0 // 86400), t0, w / clear_mean, fp, osh, clear_mean))
    return out


def _season_sky(rows: Sequence[tuple], p: Mapping) -> dict[int, float]:
    """Sky factor per day: the clear-sky-weighted mean of rho over the day's OPEN-sky samples (nothing shades them, so rho there is the weather alone). A day with no
    open-sky sample has no sky factor."""
    num: dict[int, float] = {}
    den: dict[int, float] = {}
    for day, _t0, rho, _fp, osh, c in rows:
        if osh >= p["open_share_min"]:
            num[day] = num.get(day, 0.0) + c * rho
            den[day] = den.get(day, 0.0) + c
    return {d: num[d] / den[d] for d in den if den[d] > 0}


def _season_usable(rows: Sequence[tuple], sky: Mapping[int, float], cfg: ShadeConfig, p: Mapping, lo_day: int, node_t: Mapping) -> list[tuple]:
    """(day, t0, y, sigma, footprint, t_min, t_max) for the non-reference samples of days that are clear enough and have a sky factor: y = rho / sky factor (the same-day differential).
    sigma = sky_s0 + sky_kappa x (1 - clearness) is the scatter expected of y on that day; t_min / t_max span the atlas transmission of the footprint's nodes (0 and 1 where a
    node is not learned): how far a footprint mismatch could move y. A fine sample must agree with BOTH of its time neighbours (within flat_tol)
    on the same day: only then does it sit on a flat part of the shade rather than at an edge that moves with the sun path alone."""
    if not sky:
        return []
    vals = sorted(sky.values())
    s_ref = vals[int(0.9 * (len(vals) - 1))]
    if s_ref <= 0:
        return []
    by_t = {r[1]: r[2] / sky[r[0]] for r in rows if r[0] in sky}
    flat_tol = p["flat_tol"]
    n_az, n_el = int(round(360.0 / cfg.az_bin_deg)), int(round(90.0 / cfg.el_bin_deg))
    out = []
    for day, t0, rho, fp, osh, _c in rows:
        if osh >= p["open_share_min"] or day < lo_day:
            continue
        s = sky.get(day)
        if s is None:
            continue
        clearness = min(1.0, s / s_ref)
        if clearness < p["sky_min"]:
            continue
        y = rho / s
        if flat_tol is not None:
            nb = (by_t.get(t0 - cfg.interval_s), by_t.get(t0 + cfg.interval_s))
            if nb[0] is None or nb[1] is None or abs(nb[0] - y) > flat_tol or abs(nb[1] - y) > flat_tol:
                continue
        tv = [node_t.get(k, None) for k, w in fp.items() if w >= 0.05]
        near = [node_t.get(((i + di) % n_az, j + dj), None) for (i, j), w in fp.items() if w >= 0.05 for di in (-1, 0, 1) for dj in (-1, 0, 1) if 0 <= j + dj < n_el]
        known = bool(tv) and not any(v is None for v in tv) and not any(v is None for v in near)
        lo_t = min(tv + near) if known else 0.0
        hi_t = max(tv + near) if known else 1.0
        out.append((day, t0, y, p["sky_s0"] + p["sky_kappa"] * (1.0 - clearness), fp, lo_t, hi_t))
    return out


def _season_pairs(older: Sequence[tuple], newer: Sequence[tuple], p: Mapping) -> list[tuple]:
    """Matched pairs (newer day, older day, lag in days, y_newer - y_older, weight). Two samples are matched when their time of day is within one slot and their footprints
    overlap by at least overlap_min; the pair must lie where the shade is neither dark nor open (mean y inside y_band). The sixth element is the pair's worst-case sun-path bias
    b = (1 - overlap) x (spread of the atlas transmission over its nodes, at least range_floor); weight = overlap^4 / (sigma_a^2 + sigma_b^2 + bias_floor^2 + b^2), so a pair that a
    footprint mismatch could move counts for less."""
    slot_s, ov_min = p["slot_s"], p["overlap_min"]
    lag_lo, lag_hi = p["lag_min_days"], p["lag_max_days"]
    y_lo, y_hi = p["y_band"]
    n_slot = 86400 // slot_s
    by_slot: dict[int, list[tuple]] = {}
    for o in older:
        by_slot.setdefault((o[1] % 86400) // slot_s, []).append(o)
    bias2 = p["bias_floor"] ** 2
    range_floor = p["range_floor"]
    out: list[tuple] = []
    for nw in newer:
        s0 = (nw[1] % 86400) // slot_s
        f_new = nw[4]
        for s in (s0 - 1, s0, s0 + 1):
            for o in by_slot.get(s % n_slot, ()):
                lag = nw[0] - o[0]
                if lag < lag_lo or lag > lag_hi:
                    continue
                ym = 0.5 * (o[2] + nw[2])
                if not (y_lo <= ym <= y_hi):
                    continue
                ov = 0.0
                for node, wt in o[4].items():
                    v = f_new.get(node)
                    if v is not None:
                        ov += wt if wt < v else v
                if ov < ov_min:
                    continue
                rng = max(range_floor, max(o[6], nw[6]) - min(o[5], nw[5]))
                b = (1.0 - ov) * rng
                out.append((nw[0], o[0], lag, nw[2] - o[2], ov ** 4 / (o[3] ** 2 + nw[3] ** 2 + bias2 + b * b), b))
    return out


def _season_stat(pairs: Sequence[tuple], span_days: float | None, bias_scale: float = 1.0, p_min_pairs: int = 20) -> dict:
    """Weighted estimate with a day-clustered jackknife standard error. span_days given: the RATE of change (least squares through the origin of the pair differences on their
    lags, so a pair that spans a long lag counts for more) scaled to span_days; None: the weighted MEAN pair difference. Either way the estimate is in units of transmission
    and its sign says the direction (positive: more light, the shade thinned). The jackknife drops one DAY at a time (every pair that touches it). `bias` is the WORST-CASE
    sun-path bias that the footprint mismatch of the pairs can leave: a pair with overlap ov moves by at most (1 - ov) x (the spread of the atlas transmission over its nodes)
    from a perfect match, always in the direction the sun path moves, so no standard error averages it away; in the rate form the bias of a pair is the same whatever its lag,
    so it is divided by the lag (a short-lag pair has the same bias as a long-lag one but much less signal)."""
    n = len(pairs)
    res = {"n": n, "est": None, "se": None, "z": None, "days_old": len({q[1] for q in pairs}), "days_new": len({q[0] for q in pairs}), "lag": None,
           "share_up": None, "share_down": None, "bias": None, "min_n": p_min_pairs}
    if n == 0:
        return res
    if span_days is None:
        num_t, den_t = sum(q[4] * q[3] for q in pairs), sum(q[4] for q in pairs)
        part = lambda q: (q[4] * q[3], q[4])
        scale = 1.0
    else:
        num_t, den_t = sum(q[4] * q[3] * q[2] for q in pairs), sum(q[4] * q[2] ** 2 for q in pairs)
        part = lambda q: (q[4] * q[3] * q[2], q[4] * q[2] ** 2)
        scale = float(span_days)
    if den_t <= 0:
        return res
    est = num_t / den_t * scale
    if span_days is None:
        bias = sum(q[4] * q[5] for q in pairs) / den_t
    else:
        bias = sum(q[4] * q[5] * q[2] for q in pairs) / den_t * scale
    res["bias"] = bias * bias_scale
    per_num: dict[int, float] = {}
    per_den: dict[int, float] = {}
    for q in pairs:
        a, b = part(q)
        for d in (q[0], q[1]):
            per_num[d] = per_num.get(d, 0.0) + a
            per_den[d] = per_den.get(d, 0.0) + b
    reps = [(num_t - per_num[d]) / (den_t - per_den[d]) * scale for d in per_num if den_t - per_den[d] > 1e-12]
    wsum = sum(q[4] for q in pairs)
    res["lag"] = sum(q[4] * q[2] for q in pairs) / wsum
    res["share_up"] = sum(q[4] for q in pairs if q[3] > 0) / wsum
    res["share_down"] = sum(q[4] for q in pairs if q[3] < 0) / wsum
    if len(reps) >= 3:
        mu = sum(reps) / len(reps)
        se = math.sqrt((len(reps) - 1) / len(reps) * sum((x - mu) ** 2 for x in reps))
        res["se"] = se
        res["z"] = est / se if se > 0 else None
    res["est"] = est
    return res


def _solve3(a: list[list[float]], b: list[float]) -> list[float] | None:
    """Solve the 3x3 system a x = b (Gauss-Jordan with partial pivoting); None when singular."""
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(3):
        piv = max(range(c, 3), key=lambda r: abs(m[r][c]))
        if abs(m[piv][c]) < 1e-12:
            return None
        m[c], m[piv] = m[piv], m[c]
        for r in range(3):
            if r != c:
                f = m[r][c] / m[c][c]
                for k in range(c, 4):
                    m[r][k] -= f * m[c][k]
    return [m[i][3] / m[i][i] for i in range(3)]


def _season_slot_fits(us: Sequence[tuple], d_old0: int, d_new0: int, d_new1: int, p: Mapping, skip_day: int | None = None) -> list[tuple[float, float]]:
    """Per time-of-day slot: y = a + b x day + step x [day in the block], fitted by weighted least squares on the older days and the block together (the line follows the slow
    drift of the sun path through the shade; the step is what the line does not explain). Returns (step, variance) per slot that has enough older days and at least one block
    day; slots are independent estimates of the same change."""
    slot_s = p["step_slot_s"]
    by_slot: dict[int, list[tuple[int, float, float, int]]] = {}
    for day, t0, y, sig, _fp, _lo, _hi in us:
        if day < d_old0 or day >= d_new1 or day == skip_day:
            continue
        by_slot.setdefault((t0 % 86400) // slot_s, []).append((day, y, 1.0 / (sig * sig + p["bias_floor"] ** 2), 1 if day >= d_new0 else 0))
    out = []
    for pts in by_slot.values():
        old = [q for q in pts if not q[3]]
        if len(old) < p["min_slot_old"] or len({q[0] for q in old}) < p["min_slot_old"] or max(q[0] for q in old) - min(q[0] for q in old) < p["min_slot_span"]:
            continue
        if not any(q[3] for q in pts):
            continue
        x0 = d_new0
        a = [[0.0] * 3 for _ in range(3)]
        b = [0.0] * 3
        for day, y, w, ind in pts:
            v = (1.0, float(day - x0), float(ind))
            for i in range(3):
                b[i] += w * v[i] * y
                for j in range(3):
                    a[i][j] += w * v[i] * v[j]
        sol = _solve3(a, b)
        inv_last = _solve3(a, [0.0, 0.0, 1.0])
        if sol is None or inv_last is None or inv_last[2] <= 0:
            continue
        # the weights assume the scatter of a clean sky; a slot that scatters more than that (an edge that is not a straight line in time, a cloud the sky factor missed)
        # gets its variance scaled up by the observed weighted mean square residual, so it counts for less (never for more)
        rss = sum(w * (y - (sol[0] + sol[1] * (day - x0) + sol[2] * ind)) ** 2 for day, y, w, ind in pts)
        scale = max(1.0, rss / max(1, len(pts) - 3))
        out.append((sol[2], inv_last[2] * scale))
    return out


def _season_step_stat(us: Sequence[tuple], d_old0: int, d_new0: int, d_new1: int, p: Mapping) -> dict:
    """The block detector's statistic: the inverse-variance mean of the per-slot steps (units of transmission, positive = more light), with a day-clustered jackknife standard
    error (drop one DAY at a time, refit every slot). `n` counts the slot fits, `days_old` / `days_new` the distinct days on each side."""
    res = {"n": 0, "est": None, "se": None, "z": None, "days_old": len({u[0] for u in us if d_old0 <= u[0] < d_new0}),
           "days_new": len({u[0] for u in us if d_new0 <= u[0] < d_new1}), "lag": None, "share_up": None, "share_down": None, "bias": 0.0, "min_n": p["min_slots"]}

    def combine(fits: list[tuple[float, float]]) -> float | None:
        if not fits:
            return None
        sw = sum(1.0 / v for _s, v in fits)
        return sum(s / v for s, v in fits) / sw
    fits = _season_slot_fits(us, d_old0, d_new0, d_new1, p)
    est = combine(fits)
    res["n"] = len(fits)
    if est is None:
        return res
    days = sorted({u[0] for u in us if d_old0 <= u[0] < d_new1})
    reps = [r for r in (combine(_season_slot_fits(us, d_old0, d_new0, d_new1, p, skip_day=d)) for d in days) if r is not None]
    res["est"] = est
    res["share_up"] = sum(1 for s, _v in fits if s > 0) / len(fits)
    res["share_down"] = sum(1 for s, _v in fits if s < 0) / len(fits)
    if len(reps) >= 3:
        mu = sum(reps) / len(reps)
        se = math.sqrt((len(reps) - 1) / len(reps) * sum((x - mu) ** 2 for x in reps))
        res["se"] = se
        res["z"] = est / se if se > 0 else None
    return res


def _season_conclusive(st: Mapping, p: Mapping, min_new: int | None = None) -> bool:
    """Enough evidence to say anything: pairs, days on both sides and a standard error. A block of the block detector holds only a few days, so it asks for fewer NEWER days
    (`min_new`); the OLDER side always needs min_days."""
    return (st["est"] is not None and st["se"] is not None and st["n"] >= st["min_n"]
            and st["days_old"] >= p["min_days"] and st["days_new"] >= (p["min_days"] if min_new is None else min_new))


def _season_call(st: Mapping, limit: float, p: Mapping, min_new: int | None = None) -> str:
    """'up' / 'down' / 'quiet' / 'open' / 'none' for one statistic against a limit (material or step). up / down: the estimate is beyond the limit by more than the worst-case
    sun-path bias AND z_detect standard errors from zero. quiet: the z_equiv confidence interval, widened by that bias, lies inside +-limit (an equivalence test: 'no change'
    must be PROVEN). open: there is evidence but it neither proves a change nor proves its absence (an interval that straddles the limit, or a footprint mismatch that could by
    itself fake a change). none: not enough evidence to say anything."""
    if not _season_conclusive(st, p, min_new):
        return "none"
    est, se, bias = st["est"], max(st["se"], 1e-9), st["bias"] or 0.0
    if est - bias >= limit and est / se >= p["z_detect"]:
        return "up"
    if est + bias <= -limit and est / se <= -p["z_detect"]:
        return "down"
    if abs(est) + p["z_equiv"] * se + bias <= limit:
        return "quiet"
    return "open"


def _season_context(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, asof_ts: int, cfg: ShadeConfig, cache: dict, p: Mapping,
                    t_lo: int) -> tuple[list[tuple], dict[int, float], dict[tuple[int, int], float]]:
    """Rows from t_lo to the as-of time, the sky factor per day, and the transmission of each grid node that the atlas of ALL history before the as-of time has learned. The
    open-sky cells come from that atlas (a clear sky is the same in every season; shade that merely thins is still shade, so cells at or above open_cell_min are open whatever
    the leaf state). The node transmissions only size the bias bound of a pair (how much a footprint mismatch can move it); they are never used as a prediction."""
    atlas = learn_atlas(samples, arr, lat, lon, asof_ts, cfg, cache)
    node_t = {k: v[0] for k, v in atlas.cells.items()}
    open_cells = {k for k, v in node_t.items() if v >= p["open_cell_min"]}
    rows = _season_rows(samples, arr, lat, lon, cfg, cache, t_lo, asof_ts, open_cells)
    return rows, _season_sky(rows, p), node_t


def detect_season_shift(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, asof_ts: int,
                        cfg: ShadeConfig = ShadeConfig(), lookback_days: int = 45, block_days: int | None = None,
                        prior_days: int | None = None, threshold: float | None = None,
                        sun_cache: dict[int, tuple[float, float]] | None = None, params: Mapping | None = None) -> dict:
    """ABRUPT-change detector (forward model; see the header above). For each `block_days` block of the lookback (hourly means: 7 days, 5-minute data: 3 days) every time-of-day
    slot's series y(day) over the `prior_days` before it (28 / 21 days) and the block is fitted by a line plus a step at the block (the line follows the slow drift of the
    sun path through the shade, which a straight line over weeks tracks; the step is what it does not explain): `shift` is the inverse-variance mean of the slots' steps,
    in units of transmission (positive: more light), with a day-clustered jackknife standard error. Verdict: `transmission_up` when any block shifts by at least `threshold` (default 0.25,
    SEASON_COMMON['step']) and z_detect standard errors; `transmission_down_suspected` when two consecutive blocks shift down by that; `no_change` when at least two blocks are PROVEN
    inside +-threshold and no other block has ambiguous evidence; otherwise `insufficient_data` (nothing is guessed). A slow ramp
    shifts by a small step per block and is the paired check's business (detect_season_change_paired), not this one's."""
    cache = sun_cache if sun_cache is not None else {}
    p = _season_params(cfg, params)
    block_days = block_days or (7 if cfg.coarse else 3)
    prior_days = prior_days or (28 if cfg.coarse else 21)
    step = threshold if threshold is not None else p["step"]
    min_new_days = min(2, block_days)
    b_start = asof_ts - lookback_days * 86400
    rows, sky, node_t = _season_context(samples, arr, lat, lon, asof_ts, cfg, cache, p, b_start - (prior_days + p["ref_days"]) * 86400)
    us = _season_usable(rows, sky, cfg, p, (b_start - prior_days * 86400) // 86400, node_t)
    blocks = []
    b0 = b_start
    calls = []
    while b0 + block_days * 86400 <= asof_ts:
        b1 = b0 + block_days * 86400
        d0, d1, dp = b0 // 86400, b1 // 86400, (b0 - prior_days * 86400) // 86400
        st = _season_step_stat(us, dp, d0, d1, p)
        c = _season_call(st, step, p, min_new_days)
        calls.append(c)
        blocks.append({"start": utc_from_ts(b0).date().isoformat(), "n": st["n"], "shift": None if not _season_conclusive(st, p, min_new_days) else round(st["est"], 3),
                       "se": None if st["se"] is None else round(st["se"], 3)})
        b0 = b1
    up = [b for b, c in zip(blocks, calls) if c == "up"]
    down2 = any(calls[k] == "down" and calls[k + 1] == "down" for k in range(len(calls) - 1))
    if up:
        verdict = "transmission_up"
    elif down2:
        verdict = "transmission_down_suspected"
    elif sum(1 for c in calls if c == "quiet") >= 2 and not any(c in ("open", "up", "down") for c in calls):
        # at least two blocks PROVEN quiet and no block with ambiguous evidence: a block that has evidence but cannot rule a change out vetoes 'no change'
        verdict = "no_change"
    else:
        verdict = "insufficient_data"
    return {"verdict": verdict, "threshold": step, "blocks": blocks, "first_up_block": up[0]["start"] if up else None, "resolution": "hourly" if cfg.coarse else "5-minute"}


# kept for the review suite's pins and for callers that want the old day selection; the paired check no longer uses it (the same-day sky differential replaced it)
def _clearest_days(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, cfg: ShadeConfig, cache: dict,
                   keep_frac: float = 0.85, min_days: int = 4) -> list[Sample]:
    """Samples of the clearest days of a window. Weather is the largest noise in a window-to-window comparison (a window with few clear days has
    a low p90 everywhere), so each window keeps only days whose own p90 of measured / clear-sky is at least `keep_frac` of the 90th percentile of
    the window's day scores; both windows are thus learned from their clear days. At least `min_days` days are kept (the best ones)."""
    min_clear = cfg.min_clear_w_per_kwp * arr.kwp
    by_day: dict[int, list[float]] = {}
    for smp in samples:
        if is_curtailed(smp) or smp[1] is None or not math.isfinite(smp[1]):
            continue
        g = _geometry(smp[0], arr, lat, lon, cfg, cache)
        if g is None or g[2] < min_clear:
            continue
        by_day.setdefault(int(smp[0] // 86400), []).append(min(cfg.ratio_cap, smp[1] / g[2]))
    score = {d: stats.quantile(v, 0.90) for d, v in by_day.items() if len(v) >= 3}
    if not score:
        return []
    ref = stats.quantile(list(score.values()), 0.90)
    keep = {d for d, v in score.items() if v >= keep_frac * ref}
    if len(keep) < min_days:
        keep = set(sorted(score, key=score.get, reverse=True)[:min_days])
    return [x for x in samples if int(x[0] // 86400) in keep]


PAIRED_VERDICTS = ("LEAF_DROP_OR_CLEARING", "NEW_SHADING", "NO_CHANGE", "INSUFFICIENT_DATA")


def detect_season_change_paired(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, asof_ts: int,
                                cfg: ShadeConfig = ShadeConfig(), lookback_days: int = 63, window_days: int = 21,
                                material: float | None = None, sun_cache: dict[int, tuple[float, float]] | None = None, params: Mapping | None = None) -> dict:
    """Window-to-window detector (forward model; see the header above). The lookback holds an EARLY window (its first `window_days`) and a LATE window (its last `window_days`).
    Every matched pair of an early and a late sample (footprints overlapping) says how much the shade changed between them; the weighted mean over the pairs is `median_diff`
    (units of transmission, positive = more light), with a day-clustered jackknife standard error. Verdict: LEAF_DROP_OR_CLEARING when it is at least `material` (default 0.10)
    beyond the worst-case sun-path bias and z_detect standard errors above zero; NEW_SHADING the mirror image; NO_CHANGE only when enough pairs and days exist AND the 95 %
    interval, widened by that bias, lies inside +-material (a PROVEN absence of change); otherwise INSUFFICIENT_DATA (too few matched pairs, which is the rule around the
    equinoxes where the sun path does not revisit a position within weeks, a footprint mismatch that could by itself fake a change, or an inconclusive interval, for example
    in the middle of a leaf transition)."""
    cache = sun_cache if sun_cache is not None else {}
    p = _season_params(cfg, params)
    material = material if material is not None else p["material"]
    rows, sky, node_t = _season_context(samples, arr, lat, lon, asof_ts, cfg, cache, p, asof_ts - (lookback_days + p["ref_days"]) * 86400)
    lo_day = (asof_ts - lookback_days * 86400) // 86400
    us = _season_usable(rows, sky, cfg, p, lo_day, node_t)
    t_early_end = asof_ts - (lookback_days - window_days) * 86400
    t_late_start = asof_ts - window_days * 86400
    early = [u for u in us if u[0] < t_early_end // 86400]
    late = [u for u in us if u[0] >= t_late_start // 86400]
    # two views of the same pairs: the LEVEL (mean difference between matched early and late samples: sharp for an abrupt change) and the RATE over the whole lookback (least
    # squares of all matched pairs on their lag, scaled to the lookback: the only one that can speak for the whole lookback, because a ramp changes little over the lag of a
    # matched pair). A detection needs one of them and no contradiction by the other; 'no change' needs BOTH proven quiet.
    lev = _season_stat(_season_pairs(early, late, p), None, p["bias_scale"], p["min_pairs"])
    rate = _season_stat(_season_pairs(us, us, p), lookback_days, p["bias_scale"], p["min_pairs"])
    c_lev, c_rate = _season_call(lev, material, p), _season_call(rate, material, p)
    base = {"early_window": [utc_from_ts(t_early_end - window_days * 86400).date().isoformat(), utc_from_ts(t_early_end).date().isoformat()],
            "late_window": [utc_from_ts(t_late_start).date().isoformat(), utc_from_ts(asof_ts).date().isoformat()],
            "n_common_cells": lev["n"], "n_shaded_common_cells": min(lev["days_old"], lev["days_new"]), "n_early_cells": lev["days_old"], "n_late_cells": lev["days_new"],
            "n_rate_pairs": rate["n"], "resolution": "hourly" if cfg.coarse else "5-minute", "material": material}
    ups, downs = [c for c in (c_lev, c_rate) if c == "up"], [c for c in (c_lev, c_rate) if c == "down"]
    if ups and not downs:
        verdict = "LEAF_DROP_OR_CLEARING"
    elif downs and not ups:
        verdict = "NEW_SHADING"
    elif c_lev == "quiet" and c_rate == "quiet":
        verdict = "NO_CHANGE"
    else:
        verdict = "INSUFFICIENT_DATA"
    diag = {"rate_change": None if rate["est"] is None else round(rate["est"], 3), "rate_se": None if rate["se"] is None else round(rate["se"], 3),
            "level_change": None if lev["est"] is None else round(lev["est"], 3), "level_se": None if lev["se"] is None else round(lev["se"], 3), "calls": [c_lev, c_rate]}
    if verdict == "INSUFFICIENT_DATA":
        # nothing is guessed: an inconclusive check reports no estimate (the numbers it had are in `diagnostic`, for the owner, never for a decision)
        why = ("not enough matched pairs" if not (_season_conclusive(lev, p) or _season_conclusive(rate, p))
               else "there is evidence but it neither proves a change nor rules one out")
        return {"verdict": verdict, "median_diff": None, "share_up": None, "share_down": None, "se": None, "diagnostic": diag, **base,
                "detail": (f"{lev['n']} common cells (matched early-late pairs) on {lev['days_old']} early / {lev['days_new']} late days, {rate['n']} matched pairs over the lookback "
                           f"(need {p['min_pairs']} pairs and {p['min_days']} days on each side): {why}")}
    main = lev if (verdict != "NO_CHANGE" and c_lev in ("up", "down")) else rate
    return {"verdict": verdict, "median_diff": round(main["est"], 3), "share_up": round(main["share_up"], 3), "share_down": round(main["share_down"], 3), "se": round(main["se"], 3),
            "bias_bound": round(main["bias"], 3), "z": None if main["z"] is None else round(main["z"], 2), "mean_lag_days": round(main["lag"], 1), "diagnostic": diag, **base,
            "detail": f"{main['n']} matched pairs: change {main['est']:+.3f} +- {main['se']:.3f} (mean lag {main['lag']:.1f} d, sun-path bias bound {main['bias']:.3f}), material {material}"}


# ---------------------------------------------------------------------------------------------------- the SUPERSEDED season detectors (reference of the defect)
# The two functions below are the season detectors as they were before the redesign above (16 Nov 2026), unchanged apart from their names. They key every measurement to
# the sun position at the midpoint of its sample and compare p90 envelopes, so on hourly means they read the drift of the sun path as a change of the scene (an unchanged,
# clear, noise-free hourly scene is flagged on about half of the days). NOTHING SHIPPED CALLS THEM: shade_report.assess uses detect_season_shift and
# detect_season_change_paired. They stay only so that the suites can show the defect (test_intel_shade_season_redesign.py, the reachability study's reference runs) and
# can pin the old numbers. Do not use them for a decision.
def _legacy_detect_season_shift(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, asof_ts: int,
                        cfg: ShadeConfig = ShadeConfig(), lookback_days: int = 45, block_days: int | None = None,
                        prior_days: int | None = None, threshold: float | None = None,
                        sun_cache: dict[int, tuple[float, float]] | None = None) -> dict:
    """Do recent days still match the atlas learned just before them? For each `block_days` block in the lookback, an
    atlas is learned from the `prior_days` before the block (equal weights, no season kernel) and the block's samples in
    SHADED cells (predicted transmission < 0.9) are compared with it: shift = p90(measured ratio / predicted) - 1.
    The sun moves ~0.4 degrees a day, so a block's cells lie next to the cells learned in the days before it. Clouds can
    only lower the ratio, so a clearly POSITIVE shift (more light in shaded cells: leaf fall, a tree removed) is firm
    evidence. The threshold is deliberately high (a prior atlas that met only cloudy days under-predicts by up to ~40 %):
    this finds large changes such as a dense canopy dropping its leaves, while smaller drifts are followed by the recency
    weighting in learn_atlas. A negative shift (leaf burst, a new obstruction) is only SUSPECTED after three consecutive
    blocks (nine days) at or below -0.3, because cloud alone lowers the ratio."""
    cache = sun_cache if sun_cache is not None else {}
    # hourly means give about a sixth of the samples per day, so the blocks are longer (7 days, learned from the 28 before)
    block_days = block_days or (7 if cfg.coarse else 3)
    prior_days = prior_days or (28 if cfg.coarse else 21)
    threshold = threshold if threshold is not None else (0.3 if cfg.coarse else 0.6)     # hourly: the block that holds the step shows about +0.5; a constant scene stays below 0
    flat = ShadeConfig(**{**cfg.__dict__, "half_life_days": 1e9, "season_weight": 0.0, "pool_radius": max(cfg.pool_radius, 1)})
    min_clear = cfg.min_clear_w_per_kwp * arr.kwp
    blocks = []
    start = asof_ts - lookback_days * 86400
    b0 = start
    while b0 + block_days * 86400 <= asof_ts:
        b1 = b0 + block_days * 86400
        prior = [s for s in samples if b0 - prior_days * 86400 <= s[0] < b0]
        atlas = learn_atlas(prior, arr, lat, lon, b0, ShadeConfig(**{**flat.__dict__, "max_age_days": prior_days + 1}), cache)
        res = []
        for smp in samples:
            t0, w = smp[0], smp[1]
            if not (b0 <= t0 < b1) or is_curtailed(smp):
                continue
            g = _geometry(t0, arr, lat, lon, cfg, cache)
            if g is None:
                continue
            sp, clear = (g[0], g[1]), g[2]
            if clear < min_clear:
                continue
            pred = atlas.ratio_at(sp[0], sp[1])
            if pred is None or pred >= 0.9 or pred < 0.05:
                continue
            res.append(min(cfg.ratio_cap, w / clear) / atlas.scale / pred)
        shift = stats.quantile(res, 0.90) - 1.0 if len(res) >= (8 if cfg.coarse else 25) else None
        blocks.append({"start": utc_from_ts(b0).date().isoformat(), "n": len(res), "shift": None if shift is None else round(shift, 3)})
        b0 = b1
    up = [b for b in blocks if b["shift"] is not None and b["shift"] >= threshold]
    down3 = any(all(x["shift"] is not None and x["shift"] <= -0.3 for x in blocks[k:k + 3]) for k in range(len(blocks) - 2))
    verdict = "transmission_up" if up else ("transmission_down_suspected" if down3 else ("no_change" if any(b["shift"] is not None for b in blocks) else "insufficient_data"))
    return {"verdict": verdict, "threshold": threshold, "blocks": blocks,
            "first_up_block": up[0]["start"] if up else None}


def _legacy_detect_season_change_paired(samples: Sequence[Sample], arr: ArrayConfig, lat: float, lon: float, asof_ts: int,
                                cfg: ShadeConfig = ShadeConfig(), lookback_days: int = 63, window_days: int = 21,
                                min_common_cells: int = 20, min_shaded_cells: int = 10, material: float = 0.1,
                                share_up: float | None = None, median_up: float | None = None,
                                share_down: float | None = None, median_down: float | None = None, clear_days_only: bool = True,
                                sun_cache: dict[int, tuple[float, float]] | None = None) -> dict:
    """Paired-cell season comparison. The block detector above needs one block to jump by 0.3; a canopy that thins slowly never does.
    Here an EARLY atlas (the first `window_days` of the lookback) and a LATE atlas (the last `window_days`) are learned with the same method
    (equal weights, no recency or season weighting), and the cells both learned (each with at least cfg.min_count samples) are compared one
    to one: sun-position cells do not move, so a difference is a change of the scene, not of the sun. Only cells shaded in at least one window
    (transmission < 0.9) count towards the shares. Verdict: LEAF_DROP_OR_CLEARING when at least `share_up` of them are higher by more than
    `material` and the median difference is at least `median_up`; NEW_SHADING the mirror image with stricter numbers (clouds only ever lower the
    ratio, so a fall is weaker evidence than a rise and stays a suspicion); INSUFFICIENT_DATA when fewer than `min_common_cells` common cells (or
    `min_shaded_cells` shaded ones) exist. Weather is the main noise: with `clear_days_only` each window is learned from its own clearest days.
    Defaults (proposals, judged on whole-year data; measured on synthetic autumn data): 5-minute data up 0.40 / +0.05 and down 0.60 / -0.15;
    hourly means up 0.50 / +0.10 and down 0.70 / -0.20, because an hourly cell mixes sun positions along the hour and a stable synthetic scene
    still shows a spurious median difference of about -0.1 there. The hourly mode therefore detects only a large change."""
    share_up = share_up if share_up is not None else (0.5 if cfg.coarse else 0.4)
    median_up = median_up if median_up is not None else (0.10 if cfg.coarse else 0.05)
    share_down = share_down if share_down is not None else (0.7 if cfg.coarse else 0.6)
    median_down = median_down if median_down is not None else (-0.20 if cfg.coarse else -0.15)
    cache = sun_cache if sun_cache is not None else {}
    flat = ShadeConfig(**{**cfg.__dict__, "half_life_days": 1e9, "season_weight": 0.0, "max_age_days": window_days + 1,
                          "pool_radius": max(cfg.pool_radius, 1), "min_count": min(cfg.min_count, 3) if clear_days_only else cfg.min_count,
                          "min_days": min(cfg.min_days, 2) if clear_days_only else cfg.min_days})
    t_early_end = asof_ts - (lookback_days - window_days) * 86400
    t_late_start = asof_ts - window_days * 86400
    e_s = [x for x in samples if t_early_end - window_days * 86400 <= x[0] < t_early_end]
    l_s = [x for x in samples if t_late_start <= x[0] < asof_ts]
    if clear_days_only:
        e_s, l_s = _clearest_days(e_s, arr, lat, lon, cfg, cache), _clearest_days(l_s, arr, lat, lon, cfg, cache)
    early = learn_atlas(e_s, arr, lat, lon, t_early_end, flat, cache)
    late = learn_atlas(l_s, arr, lat, lon, asof_ts, flat, cache)
    common = sorted(set(early.cells) & set(late.cells))
    shaded = [k for k in common if min(early.cells[k][0], late.cells[k][0]) < 0.9]
    base = {"early_window": [utc_from_ts(t_early_end - window_days * 86400).date().isoformat(), utc_from_ts(t_early_end).date().isoformat()],
            "late_window": [utc_from_ts(t_late_start).date().isoformat(), utc_from_ts(asof_ts).date().isoformat()],
            "n_early_cells": len(early.cells), "n_late_cells": len(late.cells), "n_common_cells": len(common), "n_shaded_common_cells": len(shaded),
            "resolution": "hourly" if cfg.coarse else "5-minute"}
    if len(common) < min_common_cells or len(shaded) < min_shaded_cells:
        return {"verdict": "INSUFFICIENT_DATA", "median_diff": None, "share_up": None, "share_down": None, **base,
                "detail": f"{len(common)} common cells (need {min_common_cells}), {len(shaded)} shaded in either window (need {min_shaded_cells})"}
    # both atlases are expressed in the EARLY atlas's units: each was normalised by its own p90 over cells, and the two windows visit different
    # parts of the sky, so those divisors differ for reasons that are not a change of the scene
    ratio_units = late.scale / early.scale
    diffs = [late.cells[k][0] * ratio_units - early.cells[k][0] for k in shaded]
    med = stats.median(diffs)
    up = sum(1 for x in diffs if x > material) / len(diffs)
    down = sum(1 for x in diffs if x < -material) / len(diffs)
    verdict = ("LEAF_DROP_OR_CLEARING" if up >= share_up and med >= median_up
               else "NEW_SHADING" if down >= share_down and med <= median_down else "NO_CHANGE")
    return {"verdict": verdict, "median_diff": round(med, 3), "share_up": round(up, 3), "share_down": round(down, 3), "material": material,
            "median_diff_all_common": round(stats.median([late.cells[k][0] * ratio_units - early.cells[k][0] for k in common]), 3), **base,
            "detail": f"{len(shaded)} shaded common cells: median late-early {med:+.3f}, {up:.0%} up and {down:.0%} down by more than {material}"}


# ---------------------------------------------------------------------------------------------------- export reading
def parse_export(obj: Mapping) -> dict[str, list[Sample]]:
    """{"format": "ecco-shade-export-v1", "interval_s": 300, "arrays": {"pv1": [[ts, watts], [ts, watts, true], ...], ...}} -> samples per array.
    An optional third element true marks a curtailed sample (missing = false); it is kept as (ts, watts, True).
    Rows with a non-finite or negative power, or a timestamp not on the interval grid, are dropped; the rest is kept as given."""
    if obj.get("format") != EXPORT_FORMAT:
        raise ValueError(f"unsupported export format {obj.get('format')!r}")
    step = int(obj["interval_s"])
    out: dict[str, list[Sample]] = {}
    for name, rows in obj["arrays"].items():
        clean = []
        for row in rows:
            t, w = row[0], row[1]
            if isinstance(t, int) and not isinstance(t, bool) and isinstance(w, (int, float)) and math.isfinite(w) and w >= 0 and t % step == 0:
                clean.append((t, float(w), True) if len(row) > 2 and row[2] is True else (t, float(w)))
        out[name] = sorted(clean)
    return out


def export_interval(obj: Mapping) -> int:
    """Sample interval in seconds of an export (300 for 5-minute means, 3600 for hourly statistics)."""
    return int(obj["interval_s"])


def parse_export_with_config(obj: Mapping, **over) -> tuple[dict[str, list[Sample]], ShadeConfig]:
    """Samples plus the ShadeConfig that matches the export's resolution (5-minute or hourly), so a loader caller cannot learn an
    hourly export with 5-minute settings."""
    return parse_export(obj), ShadeConfig.for_interval(export_interval(obj), **over)


def load_export(path: str | Path) -> dict[str, list[Sample]]:
    """Read one export file (local, read-only)."""
    return parse_export(json.loads(Path(path).read_text(encoding="utf-8")))


# ---------------------------------------------------------------------------------------------------- calibration
@dataclass(frozen=True)
class HourRow:
    day: date
    hour: int               # local hour
    forecast_wh: float      # hourly forecast energy as issued before the day (whole-day forecasts: see spread_day_forecast)
    actual_wh: float


def hourly_energy(samples: Sequence[Sample], tz_name: str, interval_s: int = 300, min_share: float = 0.8) -> dict[tuple[date, int], float]:
    """Actual Wh per (local date, local hour) from power samples (curtailed ones count: that energy was generated); hours with
    under `min_share` of their samples are dropped. With hourly-mean samples (interval_s=3600) each sample is one hour's Wh."""
    tz = zone(tz_name)
    acc: dict[tuple[date, int], list[float]] = {}
    for smp in samples:
        t0, w = smp[0], smp[1]
        loc = utc_from_ts(t0).astimezone(tz)
        acc.setdefault((loc.date(), loc.hour), []).append(w)
    need = max(1, int(3600 * min_share // interval_s))
    return {k: sum(v) * interval_s / 3600.0 for k, v in acc.items() if len(v) >= need}


def curtailed_hour_shares(samples: Sequence[Sample], tz_name: str) -> dict[tuple[date, int], float]:
    """Share of the samples in each (local date, local hour) that carry the curtailed flag (0.0 when none do)."""
    tz = zone(tz_name)
    acc: dict[tuple[date, int], list[int]] = {}
    for smp in samples:
        loc = utc_from_ts(smp[0]).astimezone(tz)
        a = acc.setdefault((loc.date(), loc.hour), [0, 0])
        a[0] += 1 if is_curtailed(smp) else 0
        a[1] += 1
    return {k: v[0] / v[1] for k, v in acc.items()}


def spread_day_forecast(day_kwh: float, shape24: Sequence[float]) -> list[float]:
    """A whole-day forecast as hourly Wh using a share-of-day shape (e.g. pv.pv_hour_shape)."""
    s = sum(shape24)
    return [day_kwh * 1000.0 * x / s if s > 0 else 0.0 for x in shape24]


def _metrics(errs: list[float], mornings: list[float], actual: list[float], daily: list[tuple[float, float]]) -> dict:
    n = len(errs)
    if n == 0:
        return {"n_hours": 0}
    mean_act = sum(actual) / n
    return {"n_hours": n, "mae_wh": round(sum(abs(e) for e in errs) / n, 2), "bias_wh": round(sum(errs) / n, 2),
            "rmse_wh": round(math.sqrt(sum(e * e for e in errs) / n), 2),
            "mae_pct_of_mean_actual": round(100.0 * sum(abs(e) for e in errs) / n / mean_act, 2) if mean_act > 0 else None,
            "morning_mae_wh": round(sum(abs(e) for e in mornings) / len(mornings), 2) if mornings else None,
            "p90_abs_wh": round(stats.quantile([abs(e) for e in errs], 0.9), 2),
            "daily_mape_pct": round(100.0 * sum(abs(f - a) / a for f, a in daily if a > 0) / max(1, sum(1 for _f, a in daily if a > 0)), 2)}


def calibrate(rows: Iterable[HourRow], factors_for: Callable[[date], Sequence[float]], morning_before_hour: int = 12,
              bar: Mapping[str, float] | None = None) -> dict:
    """Hourly forecast error WITH and WITHOUT atlas factors. `factors_for(day)` must return 24 factors for that day computed
    from an atlas learned BEFORE it (the caller owns the leak-freedom). Variants:
      raw                 the forecast as issued;
      shaded              forecast x factor per hour (use when the forecast knows nothing about shade);
      shaded_keep_total   the same, rescaled so the day total is unchanged (use when the day forecast already carries the
                          average shade, as the pv.py whole-day ratio does: only the distribution moves).
    Errors are actual - forecast. Evidence only: `indicative_bar_met` compares with illustrative thresholds, the HIGH
    confidence decision stays with the owner."""
    by_day: dict[date, list[HourRow]] = {}
    for r in rows:
        by_day.setdefault(r.day, []).append(r)
    acc = {v: {"err": [], "morn": [], "act": [], "daily": []} for v in ("raw", "shaded", "shaded_keep_total")}
    helped = total_days = 0
    for day in sorted(by_day):
        f = [_clamp(float(x), 0.0, 1.0) for x in factors_for(day)]
        if len(f) != 24:
            raise ValueError("factors_for must return 24 values")
        rs = [r for r in by_day[day] if r.forecast_wh > 0 or r.actual_wh > 0]
        if not rs:
            continue
        raw_tot = sum(r.forecast_wh for r in rs)
        sh_tot = sum(r.forecast_wh * f[r.hour] for r in rs)
        keep = raw_tot / sh_tot if sh_tot > 0 else 1.0
        act_tot = sum(r.actual_wh for r in rs)
        day_err: dict[str, float] = {}
        for name, mult in (("raw", lambda r: 1.0), ("shaded", lambda r: f[r.hour]), ("shaded_keep_total", lambda r: f[r.hour] * keep)):
            fc_tot = 0.0
            for r in rs:
                fc = r.forecast_wh * mult(r)
                e = r.actual_wh - fc
                acc[name]["err"].append(e)
                acc[name]["act"].append(r.actual_wh)
                if r.hour < morning_before_hour:
                    acc[name]["morn"].append(e)
                fc_tot += fc
            acc[name]["daily"].append((fc_tot, act_tot))
            day_err[name] = sum(abs(r.actual_wh - r.forecast_wh * mult(r)) for r in rs)
        total_days += 1
        helped += day_err["shaded"] < day_err["raw"]
    out = {v: _metrics(a["err"], a["morn"], a["act"], a["daily"]) for v, a in acc.items()}
    raw_mae, sh_mae, keep_mae = (out[v].get("mae_wh") for v in ("raw", "shaded", "shaded_keep_total"))
    gain = lambda b: None if not raw_mae or b is None else round(100.0 * (raw_mae - b) / raw_mae, 1)
    thr = {"min_days": 30, "max_daily_mape_pct": 15.0, "min_hourly_gain_pct": 10.0, **(dict(bar) if bar else {})}
    best_daily = min((out[v].get("daily_mape_pct", 1e9) for v in out if out[v].get("n_hours")), default=1e9)
    out["evidence"] = {
        "n_days": total_days, "days_where_factors_helped_share": round(helped / total_days, 3) if total_days else None,
        "hourly_mae_gain_pct": {"shaded": gain(sh_mae), "shaded_keep_total": gain(keep_mae)},
        "bar": thr,
        "indicative_bar_met": bool(total_days >= thr["min_days"] and best_daily <= thr["max_daily_mape_pct"]
                                   and (gain(sh_mae) or -1e9) >= thr["min_hourly_gain_pct"]),
        "note": "evidence for the confidence decision, not the decision; thresholds are illustrative",
    }
    return out


# ---------------------------------------------------------------------------------------------------- useful start, absolute level
DEFAULT_ABS_LEVELS_W = (300, 500, 1000)      # site-total levels; proposals, judged on whole-year data


@dataclass(frozen=True)
class AbsStart:
    """First time the output reached each absolute level on one local date. `start_min` maps level (W) -> local minutes after midnight, or None
    when the level was not reached before 14:00. Hourly means only know the hour: the value is the START of the first hour whose mean reached the
    level and `resolution_min` is 60 (the true crossing lies inside that hour); 5-minute data: the start of the first of two consecutive samples."""
    day: date
    start_min: Mapping[int, float | None]
    resolution_min: float


def useful_starts_absolute(series: Mapping[str, Sequence[Sample]], tz_name: str, cfg: ShadeConfig = ShadeConfig(),
                           levels_w: Sequence[int] = DEFAULT_ABS_LEVELS_W, combine: bool = True, before_hour: int = 14) -> dict[str, dict[date, AbsStart]]:
    """The second 'useful start' definition: the first time the output reaches a fixed absolute power, whatever an unshaded sky would give.
    The share-of-clear-sky definition needs the output to be 50 % of an UNSHADED sky, which a heavily shaded site never reaches in the morning.
    `combine=True`: one group "site" = the sum over the arrays (timestamps present for every array); `combine=False`: one group per array, the
    levels then apply to that array. Curtailed samples are kept (output that was held back still reached the level). Days with under 80 % of the
    samples of the local hours before `before_hour` are skipped. 5-minute data need two CONSECUTIVE samples at the level, consecutive in time (the
    next sample exactly one interval later, which may be the first one at or after `before_hour`); a missing sample between two spikes does not join
    them. Pure; no site values."""
    tz = zone(tz_name)
    clean = {n: {s[0]: float(s[1]) for s in rows if s[1] is not None and math.isfinite(s[1]) and s[1] >= 0} for n, rows in series.items()}
    groups: dict[str, dict[int, float]] = {}
    if combine:
        names = list(clean)
        common = set.intersection(*(set(c) for c in clean.values())) if names else set()
        groups["site"] = {t: sum(clean[n][t] for n in names) for t in common}
    else:
        groups = dict(clean)
    step = cfg.interval_s
    need = int(0.8 * before_hour * 3600 / step)
    levels = tuple(sorted(int(x) for x in levels_w))
    out: dict[str, dict[date, AbsStart]] = {}
    for g, pts in groups.items():
        by_day: dict[date, list[tuple[float, float, int]]] = {}
        for t0 in sorted(pts):
            loc = utc_from_ts(t0).astimezone(tz)
            if loc.hour < before_hour:
                by_day.setdefault(loc.date(), []).append((loc.hour * 60 + loc.minute + loc.second / 60.0, pts[t0], t0))
        res: dict[date, AbsStart] = {}
        for d, rows in by_day.items():
            if len(rows) < need:
                continue
            found: dict[int, float | None] = {}
            for lv in levels:
                hit = None
                for m, w, t0 in rows:
                    if w < lv:
                        continue
                    if cfg.coarse or pts.get(t0 + step, -1.0) >= lv:       # the time neighbour, not the next row of the list
                        hit = m
                        break
                found[lv] = hit
            res[d] = AbsStart(d, found, step / 60.0)
        out[g] = res
    return out


def _nearest_rank(xs: Sequence[float], q: float) -> float:
    """Nearest-rank quantile (q in (0, 1], whole percent): the value of rank ceil(q x n), always one of the observed values and never an
    interpolation between two of them. The rank is computed in integer arithmetic so that floating-point rounding cannot move it."""
    s = sorted(xs)
    pct = round(q * 100)
    return s[max(0, (pct * len(s) + 99) // 100 - 1)]


def _abs_distribution(abs_starts: Mapping[str, Mapping[date, AbsStart]], day: date, window_days: int) -> dict:
    """p10 / p50 / p90 of the absolute starts per group and level. Hourly data (resolution 30 min or coarser) know a start only to the hour, so their
    percentiles are nearest-rank (an observed start): an interpolation between 08:00 and 09:00 would report a 08:30 that the data cannot know.
    5-minute data keep the linear interpolation (finer than the data only by a fraction of a step)."""
    out: dict = {}
    for g, days in abs_starts.items():
        rows = [s for d, s in days.items() if 0 < (day - d).days <= window_days]
        lv_out: dict = {}
        levels = sorted({lv for s in rows for lv in s.start_min})
        coarse = bool(rows) and max(s.resolution_min for s in rows) >= 30.0
        quant = _nearest_rank if coarse else stats.quantile
        for lv in levels:
            acts = [s.start_min[lv] for s in rows if s.start_min.get(lv) is not None]
            e = {"n_days": len(rows), "n_started": len(acts), "start_share": round(len(acts) / len(rows), 3) if rows else None}
            if len(acts) >= 3:
                e.update(p10=round(quant(acts, 0.10), 1), p50=round(quant(acts, 0.50), 1), p90=round(quant(acts, 0.90), 1))
            else:
                e.update(p10=None, p50=None, p90=None)
            lv_out[str(lv)] = e
        out[g] = {"resolution_min": rows[0].resolution_min if rows else None, "levels_w": lv_out}
    return out
