"""Long synthetic history for the shade reachability study: 24 months of HOURLY statistics for two arrays at the illustrative site of
_shade_synth (52 N, 0 E; no real site values). Seeded and offline; imports _shade_synth, changes nothing in it.

Everything that is a modelling choice is a named, documented parameter, fixed by the climatology and the tree geometry and never by the outcome:
  * REGIMES: a UK-like cloud climatology as monthly shares of CLEAR / PARTLY / OVERCAST days. 'typical' is lowland England (few clear days, mostly
    cloudy winters); 'sunny' has about 2.2 times and 'dull' about 0.45 times the clear-day share, the overcast share moving the other way.
    Weather persists: PERSISTENCE is the chance that the next day repeats the class before the monthly shares are drawn (mean spells of 2 to 4 days).
  * DAY_CLASSES: the day's clearness (share of the clear-sky output) and the hour-to-hour spread inside the day.
  * leaf_state: the canopy leaf share (0 bare, 1 full leaf): spring leaf-out about 15 April to 15 May, autumn leaf fall about 15 October to 26 November,
    each shifted by a few days per year (seeded). tree_t of _shade_synth turns it into a transmission (trunks always block, the canopy 0.06 in leaf, 0.55 bare).
  * TREES_TALL: a tree line east / south-east (crown top 32 degrees) and south / south-west (24 degrees): the sun passes behind it in every season.
    TREES_LOW is the (lower) planted site of the other shade suites, used as a sensitivity.
  * Both arrays see the same sky; the hourly mean is the mean of twelve 5-minute sun positions (as Home Assistant's long-term statistics keep it); per-hour
    measurement noise +-3 %; real PR 0.78 against the configured 0.85 (the atlas normalises that away).
  * Forecasts: two sources per day = the cloud-aware but shade-blind day energy of both arrays times (1 + sigma x N(0,1)), independent per source:
    UNBIASED noise (mean 1), sigma is the daily error level (parameter).
Limits (also in docs/intelligence/SHADE_REACHABILITY.md): beam and diffuse light are scaled by the same sky factor (cloud does not change the beam share), the
sun and the clear-sky model are the ones the learner itself uses, and trees are blocks in azimuth and elevation, not real crowns."""

from __future__ import annotations

import math
import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from _shade_synth import LAT, LON, PR_TRUE, PV1, PV2, TREES, TZ, UTC, sun, tree_t  # noqa: E402
from intelligence import shade as S  # noqa: E402

D0 = date(2025, 1, 1)
NDAYS = 730                                          # 24 months
TREES_TALL = ((90.0, 150.0, 32.0), (165.0, 220.0, 24.0))
TREES_LOW = TREES
PERSISTENCE = 0.45

_TYPICAL_CLEAR = [0.06, 0.09, 0.14, 0.19, 0.22, 0.22, 0.25, 0.23, 0.17, 0.11, 0.07, 0.05]          # January .. December
_TYPICAL_OVERCAST = [0.52, 0.45, 0.38, 0.30, 0.26, 0.26, 0.24, 0.26, 0.31, 0.40, 0.50, 0.55]
REGIMES: dict[str, dict[str, list[float]]] = {
    "typical": {"clear": _TYPICAL_CLEAR, "overcast": _TYPICAL_OVERCAST},
    "sunny": {"clear": [0.13, 0.20, 0.31, 0.42, 0.48, 0.48, 0.55, 0.50, 0.37, 0.24, 0.15, 0.11],
              "overcast": [0.30, 0.26, 0.20, 0.15, 0.12, 0.12, 0.10, 0.11, 0.16, 0.22, 0.30, 0.32]},
    "dull": {"clear": [0.03, 0.04, 0.06, 0.09, 0.10, 0.10, 0.11, 0.10, 0.08, 0.05, 0.03, 0.02],
             "overcast": [0.64, 0.58, 0.52, 0.45, 0.40, 0.40, 0.38, 0.40, 0.45, 0.52, 0.62, 0.66]},
}
DAY_CLASSES = {"clear": (0.94, 1.00, 0.015), "partly": (0.45, 0.85, 0.12), "overcast": (0.10, 0.40, 0.06)}      # (clearness low, high, hourly spread)
REGIME_SEEDS = {"typical": 101, "sunny": 202, "dull": 303}


def smoothstep(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


def leaf_state(d: date, shifts: dict[int, tuple[int, int]] | None = None) -> float:
    """Canopy leaf share 0..1. Leaf-out day 105 to 135 of the year, leaf fall day 288 to 330, each moved by a per-year shift (days)."""
    sp, au = (shifts or {}).get(d.year, (0, 0))
    doy = d.timetuple().tm_yday
    return smoothstep((doy - (105 + sp)) / 30.0) * (1.0 - smoothstep((doy - (288 + au)) / 42.0))


def year_shifts(seed: int, years=(2025, 2026, 2027)) -> dict[int, tuple[int, int]]:
    rng = random.Random(seed + 7)
    return {y: (rng.randint(-6, 6), rng.randint(-6, 6)) for y in years}


def weather(regime: str, d0: date, ndays: int, seed: int) -> list[tuple[date, str, float]]:
    """(day, class, clearness) per day: a Markov chain with monthly stationary shares and PERSISTENCE; seeded."""
    rng = random.Random(seed)
    clim = REGIMES[regime]
    out, cur = [], "partly"
    for k in range(ndays):
        d = d0 + timedelta(days=k)
        m = d.month - 1
        pc, po = clim["clear"][m], clim["overcast"][m]
        if k == 0 or rng.random() >= PERSISTENCE:
            u = rng.random()
            cur = "clear" if u < pc else ("overcast" if u < pc + po else "partly")
        lo, hi, _sd = DAY_CLASSES[cur]
        out.append((d, cur, lo + (hi - lo) * rng.random()))
    return out


def hourly_power(arr: S.ArrayConfig, d: date, leaf: float, trees) -> list[tuple[float, float]]:
    """Per UTC hour of day: (shaded mean W, unshaded mean W) under a clear sky, the mean of twelve 5-minute sun positions."""
    base = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())
    out = []
    for h in range(24):
        sh = fu = 0.0
        for k in range(12):
            az, el = sun(base + h * 3600 + k * 300 + 150)
            if el <= 0:
                continue
            beam, dif = S.plane_components(az, el, arr)
            t = tree_t(az, el, leaf, trees)
            sh += arr.kwp * PR_TRUE * (beam * t + dif * (0.6 + 0.4 * t))
            fu += arr.kwp * PR_TRUE * (beam + dif)
        out.append((sh / 12.0, fu / 12.0))
    return out


def substep_power(arr: S.ArrayConfig, d: date, leaf: float, trees) -> list[tuple[float, float]]:
    """The 288 five-minute (shaded W, unshaded W) values of a clear-sky day (the 5-minute mode of build_site; hourly_power averages the same numbers by hour)."""
    base = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())
    out = []
    for k in range(288):
        az, el = sun(base + k * 300 + 150)
        if el <= 0:
            out.append((0.0, 0.0))
            continue
        beam, dif = S.plane_components(az, el, arr)
        t = tree_t(az, el, leaf, trees)
        out.append((arr.kwp * PR_TRUE * (beam * t + dif * (0.6 + 0.4 * t)), arr.kwp * PR_TRUE * (beam + dif)))
    return out


def build_site(regime: str, *, leaf="seasonal", trees=TREES_TALL, d0: date = D0, ndays: int = NDAYS, seed: int | None = None,
               arrays: dict[str, S.ArrayConfig] | None = None, step_s: int = 3600) -> dict:
    """The synthetic history. `leaf` is 'seasonal' (leaf_state with seeded per-year shifts) or a constant 0..1 (a STABLE scene: no season change at all).
    `step_s` 3600 (default) is Home Assistant's hourly long-term statistics; 300 is the 5-minute mode (the same weather and hourly sky, a 10 % flicker inside the hour on
    cloudy hours, +-3 % noise per sample; its own random stream, so the hourly history is unchanged). The site carries `cfg`, the ShadeConfig the detectors are run with.
    Returns {'samples': {array: [(hour_start_utc, mean_w), ...]}, 'base_kwh': {day: shade-blind cloud-aware energy of all arrays}, 'class': {day: str},
    'leaf': {day: float}, 'clearness': {day: float}, 'regime': ..., 'curtailed_hours': 0}. No day is curtailed."""
    seed = REGIME_SEEDS[regime] if seed is None else seed
    arrays = arrays or {"pv1": PV1, "pv2": PV2}
    shifts = year_shifts(seed)
    wx = weather(regime, d0, ndays, seed)
    rngs = {n: random.Random(seed * 1000 + i) for i, n in enumerate(sorted(arrays))}
    rngs5 = {n: random.Random(seed * 1000 + 500 + i) for i, n in enumerate(sorted(arrays))}
    sky_rng = random.Random(seed + 11)
    samples: dict[str, list[tuple[int, float]]] = {n: [] for n in arrays}
    base_kwh: dict[date, float] = {}
    leaf_by_day: dict[date, float] = {}
    for d, cls, kday in wx:
        lf = leaf_state(d, shifts) if leaf == "seasonal" else float(leaf)
        leaf_by_day[d] = lf
        _lo, _hi, sd = DAY_CLASSES[cls]
        sky, e = [], 0.0
        for h in range(24):                                              # one sky for both arrays: hourly clearness with persistence inside the day
            e = 0.5 * e + math.sqrt(1.0 - 0.25) * sky_rng.gauss(0.0, 1.0)
            sky.append(min(1.0, max(0.03, kday + sd * e)) if cls != "clear" else min(1.0, max(0.5, kday + sd * e)))
        t0 = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())
        day_wh = 0.0
        for n in sorted(arrays):
            hp = hourly_power(arrays[n], d, lf, trees)
            rng = rngs[n]
            for h in range(24):
                noise = 1.0 + (rng.random() - 0.5) * 0.06
                if step_s == 3600:
                    samples[n].append((t0 + h * 3600, max(0.0, hp[h][0] * sky[h] * noise)))
                day_wh += hp[h][1] * sky[h]
            if step_s == 300:
                sp, r5 = substep_power(arrays[n], d, lf, trees), rngs5[n]
                for k in range(288):
                    flick = 1.0 if cls == "clear" else 1.0 - 0.1 * r5.random()
                    samples[n].append((t0 + k * 300, max(0.0, sp[k][0] * sky[k // 12] * flick * (1.0 + (r5.random() - 0.5) * 0.06))))
        base_kwh[d] = day_wh / 1000.0
    return {"cfg": S.ShadeConfig() if step_s == 300 else S.ShadeConfig.for_interval(3600), "step_s": step_s, "samples": samples, "base_kwh": base_kwh, "class": {d: c for d, c, _k in wx}, "clearness": {d: k for d, _c, k in wx}, "leaf": leaf_by_day,
            "regime": regime, "arrays": arrays}


def forecast_sources(base_kwh: dict[date, float], sigma: float, seed: int = 5) -> dict[date, dict[str, float]]:
    """Two sources per day, each the base times (1 + sigma x N(0,1)), independent and unbiased (floored at 0.2 of the base so a source stays positive)."""
    rng = random.Random(seed)
    out = {}
    for d in sorted(base_kwh):
        u = base_kwh[d]
        if u < 0.5:
            continue
        out[d] = {"fs": u * max(0.2, 1.0 + sigma * rng.gauss(0.0, 1.0)), "sc": u * max(0.2, 1.0 + sigma * rng.gauss(0.0, 1.0))}
    return out
