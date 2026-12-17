"""The VALIDATION world of the season redesign: a synthetic site that differs from the design world (_shade_climate / _shade_synth) in every way the owner asked to see
(directive r10, 17 Nov 2026): new weather seeds, another calendar period, another tree geometry with a soft crown edge and a third array, and a SKY MODEL THAT THE LEARNER DOES
NOT SHARE. The design world builds its sky with shade.plane_components (the learner's own clear-sky model) and scales beam and diffuse light by the same sky factor; here:

  * its own clear-sky irradiance: beam normal 1353 x 0.68 ** (air mass ** 0.65) (the learner: 0.7 ** (air mass ** 0.678)), diffuse 15 % of the beam normal (the learner: 10 %);
  * a CLOUD-DEPENDENT beam / diffuse split: under a sky factor s the beam is scaled by s ** 1.4 and the diffuse light by s ** 0.7 (a cloud takes more of the beam than of the
    diffuse light, so tree shade is less visible under cloud); at s = 1 nothing changes;
  * a performance ratio of 0.74 (the learner is configured with 0.85; the design world used 0.78);
  * tree blocks with a SOFT CROWN EDGE (the transmission is averaged over +-3 degrees of elevation and +-2 degrees of azimuth) and other crown heights and azimuth ranges;
  * a third array (south-west, 25 degrees tilt) next to the design world's two;
  * other weather seeds (REGIME_SEEDS + 1000 + offset) and another calendar (2026 to 2027: the leaf-out of 2027 is a year the design world never contained).
Everything is seeded and offline; no real site values (the site is the illustrative 52 N, 0 E of _shade_synth). Nothing in the learner may be tuned on this world: it is looked at ONCE."""

from __future__ import annotations

import math
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import _shade_climate as C  # noqa: E402
from _shade_synth import LAT, LON, UTC, sun, tree_t  # noqa: E402
from intelligence import shade as S  # noqa: E402

DEG = math.pi / 180.0
D0 = date(2026, 1, 1)
NDAYS = 730
PR_VAL = 0.74
TREES_VAL = ((75.0, 140.0, 26.0), (150.0, 205.0, 40.0), (212.0, 255.0, 18.0))        # other azimuth ranges and crown heights than TREES_TALL / TREES_LOW
SOFT_EL = (-3.0, -1.5, 0.0, 1.5, 3.0)
SOFT_AZ = (-2.0, 0.0, 2.0)
ARR_VAL = {"pv1": S.ArrayConfig("pv1", 5.0, 35.0, 180.0), "pv2": S.ArrayConfig("pv2", 3.0, 30.0, 90.0), "pv3": S.ArrayConfig("pv3", 4.0, 25.0, 225.0)}
SEED_OFFSET = 1000


def irradiance(el: float) -> tuple[float, float]:
    """(beam normal, diffuse horizontal) of THIS world's clear sky: not the learner's model."""
    if el <= 0:
        return 0.0, 0.0
    am = 1.0 / (math.sin(el * DEG) + 0.50572 * (el + 6.07995) ** -1.6364)
    dni = 1353.0 * 0.68 ** (am ** 0.65)
    return dni, 0.15 * dni


def soft_tree_t(az: float, el: float, leaf: float, trees) -> float:
    """Beam transmission with a soft crown edge: the sharp tree_t averaged over a small patch of sky."""
    tot = 0.0
    for de in SOFT_EL:
        for da in SOFT_AZ:
            tot += tree_t((az + da) % 360.0, el + de, leaf, trees)
    return tot / (len(SOFT_EL) * len(SOFT_AZ))


def plane(az: float, el: float, arr: S.ArrayConfig) -> tuple[float, float]:
    """(beam, diffuse) on the array plane of this world's sky."""
    dni, dhi = irradiance(el)
    if dni <= 0:
        return 0.0, 0.0
    tilt = arr.tilt_deg * DEG
    cos_inc = math.sin(el * DEG) * math.cos(tilt) + math.cos(el * DEG) * math.sin(tilt) * math.cos((az - arr.azimuth_deg) * DEG)
    return dni * max(0.0, cos_inc), dhi * (1.0 + math.cos(tilt)) / 2.0


def sub_power(arr: S.ArrayConfig, t_mid: int, leaf: float, trees, sky: float) -> float:
    """Power of the array at one instant under sky factor `sky` (beam x sky^1.4, diffuse x sky^0.7, tree shade on the beam and partly on the diffuse light)."""
    az, el = sun(t_mid)
    if el <= 0:
        return 0.0
    beam, dif = plane(az, el, arr)
    t = soft_tree_t(az, el, leaf, trees)
    return arr.kwp * PR_VAL * (beam * t * sky ** 1.4 + dif * (0.6 + 0.4 * t) * sky ** 0.7)


def build_world(regime: str, *, leaf="seasonal", offset: int = 0, d0: date = D0, ndays: int = NDAYS, trees=TREES_VAL, arrays=None, step_s: int = 3600) -> dict:
    """The validation history: {'samples': {array: [(start_utc, mean_w)]}, 'class', 'clearness', 'leaf': {day: share}, 'arrays', 'cfg', 'regime'} like C.build_site (no forecasts).
    `leaf` is 'seasonal' (C.leaf_state with the seeded year shifts, 2027 included) or a constant share (a STABLE scene). Hourly: the mean of twelve 5-minute sun positions;
    5-minute (step_s=300): one instant per sample plus a 10 % flicker on cloudy samples. Per-sample noise +-3 %."""
    seed = C.REGIME_SEEDS[regime] + SEED_OFFSET + offset
    arrays = arrays or ARR_VAL
    shifts = C.year_shifts(seed)
    wx = C.weather(regime, d0, ndays, seed)
    rngs = {n: random.Random(seed * 1000 + i) for i, n in enumerate(sorted(arrays))}
    sky_rng = random.Random(seed + 11)
    samples: dict[str, list[tuple[int, float]]] = {n: [] for n in arrays}
    leaf_by_day: dict[date, float] = {}
    for d, cls, kday in wx:
        lf = C.leaf_state(d, shifts) if leaf == "seasonal" else float(leaf)
        leaf_by_day[d] = lf
        _lo, _hi, sd = C.DAY_CLASSES[cls]
        sky, e = [], 0.0
        for h in range(24):
            e = 0.5 * e + math.sqrt(1.0 - 0.25) * sky_rng.gauss(0.0, 1.0)
            sky.append(min(1.0, max(0.03, kday + sd * e)) if cls != "clear" else min(1.0, max(0.5, kday + sd * e)))
        t0 = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())
        for n in sorted(arrays):
            arr, rng = arrays[n], rngs[n]
            if step_s == 3600:
                for h in range(24):
                    p = sum(sub_power(arr, t0 + h * 3600 + k * 300 + 150, lf, trees, sky[h]) for k in range(12)) / 12.0
                    samples[n].append((t0 + h * 3600, max(0.0, p * (1.0 + (rng.random() - 0.5) * 0.06))))
            else:
                for k in range(86400 // step_s):
                    flick = 1.0 if cls == "clear" else 1.0 - 0.1 * rng.random()
                    p = sub_power(arr, t0 + k * step_s + step_s // 2, lf, trees, sky[k * step_s // 3600])
                    samples[n].append((t0 + k * step_s, max(0.0, p * flick * (1.0 + (rng.random() - 0.5) * 0.06))))
    return {"cfg": S.ShadeConfig() if step_s == 300 else S.ShadeConfig.for_interval(3600), "step_s": step_s, "samples": samples, "class": {d: c for d, c, _k in wx},
            "clearness": {d: k for d, _c, k in wx}, "leaf": leaf_by_day, "regime": regime, "arrays": arrays}
