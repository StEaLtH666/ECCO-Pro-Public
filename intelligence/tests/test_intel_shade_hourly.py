#!/usr/bin/env python3
"""Hourly-statistics learning mode of intelligence/shade.py, measured against the 5-minute mode on synthetic shaded sites.

  [1] a Home Assistant style hourly export (3600 s means) loads; the config follows the resolution; hourly_energy handles both
  [2] hourly mean atlas: the silhouette is recovered; transmission, hour-factor and useful-start errors are MEASURED against the
      5-minute mode on three planted sites and printed (the numbers quoted in docs/intelligence/SHADE_LEARNING.md)
  [3] the season-shift detector and curtailment flags work on hourly means
Synthetic data only (seeded); offline. Run: python -I -B -X utf8 intelligence/tests/test_intel_shade_hourly.py"""

from __future__ import annotations

import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from _shade_synth import LAT, LON, PV1, PV2, TREES, TZ, UTC, generate, sun, to_hourly, tree_t, truth_hour_factors, truth_ratio, utc_ts  # noqa: E402
from intelligence import shade as S  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


ASOF = utc_ts(2026, 11, 15)
D0 = date(2025, 11, 15)
CACHE: dict = {}
CFG5 = S.ShadeConfig()
CFGH = S.ShadeConfig.for_interval(3600)

# ------------------------------------------------------------------------------------------------ [1] loader
section("[1] loader and config accept either resolution")
exp_h = {"format": S.EXPORT_FORMAT, "interval_s": 3600, "arrays": {"pv1": [[7200, 100.0], [10800, 250.5, True], [10801, 1.0], [14400, -3.0]]}}
arrays, cfg_h = S.parse_export_with_config(exp_h)
check("an hourly export loads (off-grid and negative rows dropped, curtailed flag kept)", arrays == {"pv1": [(7200, 100.0), (10800, 250.5, True)]}, str(arrays))
check("the config follows the resolution: hourly = coarse with wider cells; 5-minute = fine defaults",
      cfg_h.coarse and cfg_h.interval_s == 3600 and cfg_h.az_bin_deg > CFG5.az_bin_deg and not S.parse_export_with_config({**exp_h, "interval_s": 300})[1].coarse)
try:
    S.ShadeConfig(interval_s=3000, hourly_substep_s=420)
    ok = False
except ValueError:
    ok = True
check("a coarse interval that is not a multiple of the sub-step is refused", ok)
he = S.hourly_energy([(utc_ts(2026, 11, 1, 10), 800.0), (utc_ts(2026, 11, 1, 11), 600.0, True)], TZ, interval_s=3600)
check("hourly_energy: an hourly mean of P watts is P Wh for that hour, curtailed rows included", sorted(he.values()) == [600.0, 800.0], str(he))

# ------------------------------------------------------------------------------------------------ synthetic sites
print("\n  (generating three synthetic sites: one year of 5-minute data each, then their hourly means ...)")
SITES = {
    "A south array, trees E+S": (PV1, TREES, 11, 0.40),
    "B east array, trees E+S, cloudier": (PV2, TREES, 12, 0.25),
    "C south array, one low tree row": (PV1, ((120.0, 175.0, 9.0),), 13, 0.40),
    "D south array, narrow trunks and gaps": (PV1, ((100.0, 104.0, 22.0), (109.0, 113.0, 22.0), (130.0, 134.0, 25.0), (140.0, 143.0, 20.0), (170.0, 174.0, 20.0)), 14, 0.40),
}
DATA = {}
for nm, (arr, trees, seed, clear_share) in SITES.items():
    a5, _u, _sk = generate(arr, D0, 365, lambda d: 0.0, seed, trees=trees, clear_share=clear_share)
    DATA[nm] = (arr, trees, a5, to_hourly(a5))

EVAL_DAYS = [date(2026, 11, 20), date(2026, 12, 21), date(2026, 2, 10), date(2026, 4, 10), date(2026, 6, 21), date(2026, 9, 25)]


def cell_error(atlas: S.Atlas, arr: S.ArrayConfig, trees) -> float:
    """Mean |learned - planted| over a fixed set of sun-path points (both learned), independent of the cell size."""
    errs = []
    for d in EVAL_DAYS:
        base = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())
        for s in range(0, 86400, 900):
            az, e = sun(base + s)
            if e < 3.0:
                continue
            r = atlas.ratio_at(az, e)
            if r is not None:
                errs.append(abs(r - truth_ratio(az, e, arr, 0.0, trees)))
    return sum(errs) / len(errs) if errs else float("nan")


def factor_errors(atlas: S.Atlas, arr: S.ArrayConfig, trees) -> tuple[float, float, float]:
    """(clear-sky-weighted mean |factor error| over the day, the same for hours before 11 local, learned share)."""
    tot = wt = mm = mw = lr = 0.0
    for d in EVAL_DAYS:
        got = S.hour_factors(atlas, d, LAT, LON, TZ)
        tru = truth_hour_factors(d, arr, 0.0, trees)
        for a, b in zip(got, tru):
            if b.clear_wh <= 0:
                continue
            w = b.clear_wh
            tot += w * abs(a.factor - b.factor)
            wt += w
            lr += w * a.learned
            if a.hour < 11:
                mm += w * abs(a.factor - b.factor)
                mw += w
    return tot / wt, (mm / mw if mw else float("nan")), lr / wt


def planted_start(day: date, arr: S.ArrayConfig, trees) -> float | None:
    base = int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp())
    ok = []
    for s in range(0, 14 * 3600, 300):
        az, e = sun(base + s + 150)
        if e <= 0:
            ok.append(False)
            continue
        b, df = S.plane_components(az, e, arr)
        t = tree_t(az, e, 0.0, trees)
        w = arr.kwp * 0.78 * (b * t + df * (0.6 + 0.4 * t))
        c = S.clear_sky_w(az, e, arr)
        ok.append(w >= max(CFG5.useful_min_w_per_kwp * arr.kwp, CFG5.useful_fraction * c))
    for k in range(len(ok) - 1):
        if ok[k] and ok[k + 1]:
            return k * 5.0
    return None


# ------------------------------------------------------------------------------------------------ [2] accuracy
section("[2] hourly mean mode against the 5-minute mode (synthetic, planted truth)")
print("  site                                   mode     cells  transmission-err  factor-err(day / morning)  learned  useful-start err p10 (min)")
rows = {}
for nm, (arr, trees, a5, ah) in DATA.items():
    q_day = date(2026, 11, 14)
    truth_start = planted_start(date(2026, 11, 7), arr, trees)
    for mode, samples, cfg in (("5-min", a5, CFG5), ("hourly", ah, CFGH)):
        at = S.learn_atlas(samples, arr, LAT, LON, ASOF, cfg, CACHE)
        te = cell_error(at, arr, trees)
        fe = factor_errors(at, arr, trees)
        st = S.useful_starts(samples, arr, LAT, LON, TZ, cfg, CACHE)
        dist = S.useful_start_distribution(st, q_day, 14)
        se = abs(dist["p10"] - truth_start) if dist["p10"] is not None and truth_start is not None else float("nan")
        rows[(nm, mode)] = {"cells": len(at.cells), "te": te, "fe": fe, "se": se, "atlas": at, "dist": dist}
        print(f"  {nm:38s} {mode:7s} {len(at.cells):5d}  {te:16.3f}  {fe[0]:11.3f} / {fe[1]:.3f}  {fe[2]:11.2f}  {se:14.1f}")
for nm in DATA:
    f5, fh = rows[(nm, "5-min")], rows[(nm, "hourly")]
    print(f"  {nm}: hourly loses {fh['te'] - f5['te']:+.3f} transmission, {fh['fe'][0] - f5['fe'][0]:+.3f} day factor, {fh['fe'][1] - f5['fe'][1]:+.3f} morning factor, "
          f"{fh['se'] - f5['se']:+.1f} min on the useful start")
    check(f"{nm}: the hourly atlas recovers the planted transmission (mean |error| <= 0.12 on shared sun-path points)", fh["te"] <= 0.12, f"{fh['te']:.3f}")
    check(f"{nm}: hourly day-level hour-factor error is small (<= 0.04) and the sun path is covered (>= 0.9)", fh["fe"][0] <= 0.04 and fh["fe"][2] >= 0.9, str(fh["fe"]))
    check(f"{nm}: the morning factors, where shade matters, stay within 0.07 of the planted truth", fh["fe"][1] <= 0.07, f"{fh['fe'][1]:.3f}")
    check(f"{nm}: the hourly useful start (p10) is within 45 min of the planted one", fh["se"] <= 45.0, f"{fh['se']:.1f}")
    def dark(m):
        atl = rows[(nm, m)]["atlas"]
        v = [c[0] for (i, j), c in atl.cells.items()
             if truth_ratio((i + .5) * atl.cfg.az_bin_deg, (j + .5) * atl.cfg.el_bin_deg, DATA[nm][0], 0.0, DATA[nm][1]) < 0.4]
        return sum(v) / len(v) if v else float("nan")
    d5, dh = dark("5-min"), dark("hourly")
    print(f"  {nm}: mean learned transmission of the cells that are truly dark: 5-min {d5:.2f}, hourly {dh:.2f}")
    if nm.startswith("D"):
        check(f"{nm}: trunks narrower than an hour of sun movement (about 4 degrees against 15) ARE blurred by the hourly mode, the known limit", dh > d5 + 0.05, f"{d5:.2f} {dh:.2f}")
    else:
        check(f"{nm}: tree-shaded cells are learned dark by the hourly mode (mean < 0.6)", dh < 0.6, f"{dh:.2f}")
arr1, trees1, a51, ah1 = DATA["A south array, trees E+S"]
again = S.learn_atlas(ah1, arr1, LAT, LON, ASOF, CFGH, {})
check("hourly learning is deterministic", again.to_dict() == rows[("A south array, trees E+S", "hourly")]["atlas"].to_dict())
cut = S.learn_atlas(ah1, arr1, LAT, LON, utc_ts(2026, 6, 1), CFGH, CACHE)
cut2 = S.learn_atlas([s for s in ah1 if s[0] + 3600 <= utc_ts(2026, 6, 1)], arr1, LAT, LON, utc_ts(2026, 6, 1), CFGH, CACHE)
check("hourly learning is leak-free (hours that end after the as-of time are ignored)", cut.to_dict() == cut2.to_dict())
no_shade, _u, _s = generate(PV1, date(2026, 8, 1), 106, lambda d: 0.0, 21, trees=())
st_o = S.useful_starts(to_hourly(no_shade), PV1, LAT, LON, TZ, CFGH, CACHE)
d_o = S.useful_start_distribution(st_o, date(2026, 11, 14), 14)
check("an unshaded site shows almost no delay in hourly mode too (<= 30 min)", d_o["delay_p50"] is not None and d_o["delay_p50"] <= 30.0, str(d_o))

# ------------------------------------------------------------------------------------------------ [3] season and curtailment
section("[3] season shift and curtailment on hourly means")
LEAF_FALL = date(2026, 10, 5)
b5, _ub, _sb = generate(PV1, date(2026, 8, 1), 106, lambda d: 1.0 if d < LEAF_FALL else 0.0, 31)
sh = S.detect_season_shift(to_hourly(b5), PV1, LAT, LON, ASOF, CFGH, lookback_days=60, sun_cache=CACHE)
print("  hourly leaf fall:", sh["verdict"], sh["first_up_block"])
# EDIT (season redesign, r10): the old midpoint-keyed detector "detected" this step, but it flagged an UNCHANGED hourly scene on half of the days as well. The forward-model
# detector needs matched sub-hour footprints, which a step on a hourly record in autumn rarely offers (2 to 3 usable shaded hours a day): the step is never passed quietly
# (not no_change) and is reported as detected or as insufficient_data. The 5-minute step test in test_intel_shade.py is unchanged and still detects it.
check("a leaf-fall step is never passed quietly from hourly means (transmission_up or insufficient_data, never no_change)", sh["verdict"] in ("transmission_up", "insufficient_data"), str(sh["verdict"]))
late = [s for s in ah1 if s[0] >= utc_ts(2026, 8, 1)]
ctl = S.detect_season_shift(late, arr1, LAT, LON, ASOF, CFGH, lookback_days=60, sun_cache=CACHE)
check("a constant scene is not flagged in hourly mode", ctl["verdict"] in ("no_change", "insufficient_data"), str(ctl["verdict"]))
flagged = [(t, w, True) if (t // 86400) % 3 == 0 and w > 1400 else (t, w) for t, w in ah1]
fl = S.learn_atlas(flagged, arr1, LAT, LON, ASOF, CFGH, CACHE)
check("curtailed hourly samples are skipped (fewer samples than the unflagged learn)", fl.n_samples < rows[("A south array, trees E+S", "hourly")]["atlas"].n_samples)

print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASSED")
