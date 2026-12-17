"""Shared synthetic shaded site for the shade-learning suites (illustrative 52 N, 0 E; no real site values). Seeded and offline."""

from __future__ import annotations

import random
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import shade as S  # noqa: E402

LAT, LON, TZ = 52.0, 0.0, "Europe/London"
UTC = timezone.utc
PV1 = S.ArrayConfig("pv1", 5.0, 35.0, 180.0)
PV2 = S.ArrayConfig("pv2", 3.0, 30.0, 90.0)
PR_TRUE = 0.78
TREES = ((95.0, 145.0, 18.0), (160.0, 215.0, 12.0))     # (az from, az to, crown top elevation); a gap at 145-160

SUN: dict[int, tuple[float, float]] = {}


def utc_ts(y: int, m: int, d: int, h: int = 0, mi: int = 0) -> int:
    return int(datetime(y, m, d, h, mi, tzinfo=UTC).timestamp())


def sun(t: int) -> tuple[float, float]:
    v = SUN.get(t)
    if v is None:
        v = SUN[t] = S.sun_position(t, LAT, LON)
    return v


def tree_t(az: float, el: float, leaf: float, trees=TREES) -> float:
    """Beam transmission: trunks always block, the canopy blocks in full leaf and lets 55 % through when bare."""
    for lo, hi, top in trees:
        if lo <= az < hi and el < top:
            if el < 0.35 * top:
                return 0.06
            return 0.06 + (0.55 - 0.06) * (1.0 - leaf)
    return 1.0


def truth_ratio(az: float, el: float, arr: S.ArrayConfig, leaf: float, trees=TREES) -> float:
    beam, dif = S.plane_components(az, el, arr)
    t = tree_t(az, el, leaf, trees)
    return (beam * t + dif * (0.6 + 0.4 * t)) / (beam + dif) if beam + dif > 0 else 1.0


def generate(arr: S.ArrayConfig, d0: date, ndays: int, leaf_fn, seed: int, trees=TREES, step: int = 300, clear_share: float = 0.40):
    """Seeded 'measurements': (samples, unshaded samples, sky factor per UTC date). `clear_share` of days are clear, the others
    0.15-0.8 with flicker; sensor noise +-3 %; real PR 0.78 against the configured 0.85."""
    rng = random.Random(seed)
    out, unshaded, skies = [], [], {}
    for k in range(ndays):
        d = d0 + timedelta(days=k)
        base = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())
        sky = 1.0 if rng.random() < clear_share else 0.15 + 0.65 * rng.random()
        skies[d] = sky
        leaf = leaf_fn(d)
        for s in range(0, 86400, step):
            t0 = base + s
            az, e = sun(t0 + step // 2)
            if e <= 0:
                out.append((t0, 0.0))
                unshaded.append((t0, 0.0))
                continue
            beam, dif = S.plane_components(az, e, arr)
            t = tree_t(az, e, leaf, trees)
            sky_t = sky * (1.0 - 0.2 * rng.random()) if sky < 1.0 else 1.0 - 0.02 * rng.random()
            noise = 1.0 + (rng.random() - 0.5) * 0.06
            full = arr.kwp * PR_TRUE * (beam + dif)
            out.append((t0, max(0.0, arr.kwp * PR_TRUE * (beam * t + dif * (0.6 + 0.4 * t)) * sky_t * noise)))
            unshaded.append((t0, full * sky_t))
    return out, unshaded, skies


def to_hourly(samples, step: int = 300) -> list[tuple[int, float]]:
    """5-minute samples -> hourly means as Home Assistant's long-term statistics keep them (UTC hour buckets; complete hours only)."""
    acc: dict[int, list[float]] = {}
    for s in samples:
        acc.setdefault(s[0] - s[0] % 3600, []).append(s[1])
    need = 3600 // step
    return [(h, sum(v) / len(v)) for h, v in sorted(acc.items()) if len(v) == need]


def truth_hour_factors(day: date, arr: S.ArrayConfig, leaf: float = 0.0, trees=TREES, step_s: int = 120) -> list[S.HourFactor]:
    """The planted truth as hour factors (same integration as shade.hour_factors, with the true transmission)."""
    from intelligence.timeutil import day_bounds, zone
    tz = zone(TZ)
    t0, t1 = day_bounds(day, tz)
    e, d = [0.0] * 24, [0.0] * 24
    for t in range(int(t0.timestamp()), int(t1.timestamp()), step_s):
        az, el = sun(t + step_s // 2)
        if el <= 0:
            continue
        p = S.clear_sky_w(az, el, arr)
        if p <= 0:
            continue
        h = datetime.fromtimestamp(t + step_s // 2, tz=UTC).astimezone(tz).hour
        e[h] += p
        d[h] += p * truth_ratio(az, el, arr, leaf, trees)
    return [S.HourFactor(h, d[h] / e[h] if e[h] > 0 else 1.0, 1.0, e[h] * step_s / 3600.0, "ok" if e[h] > 0 else "no_sun") for h in range(24)]
