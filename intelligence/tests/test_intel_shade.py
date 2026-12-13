#!/usr/bin/env python3
"""Intelligence shade learning (intelligence/shade.py): sun position, atlas, factors, useful-PV start, season shift, calibration.

  [1] NOAA sun position: equinox / solstice noon elevations at an illustrative 52 N, 0 E; a southern-hemisphere site
  [2] a planted tree silhouette (clouds, sensor noise and a performance-ratio error) is recovered; coverage is reported
  [3] hour factors stay in 0-1, unlearned cells fall back to 1 with a coverage flag, the shape helper keeps the day total
  [4] the learned useful-PV start follows the planted shade (an unshaded site shows no delay)
  [5] a leaf-fall step is detected; a constant scene is not flagged
  [6] calibration: hourly error falls with the atlas factors; keep-total variant
  [7] determinism, leak-freedom, export parsing, atlas round trip
  [8] authority: no network / process imports, no control vocabulary, no file writes in the module
Synthetic data only (seeded); offline. Run: python -I -B -X utf8 intelligence/tests/test_intel_shade.py"""

from __future__ import annotations

import ast
import json
import math
import random
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import shade as S  # noqa: E402
from intelligence.timeutil import zone  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def refused(fn) -> bool:
    try:
        fn()
    except ValueError:
        return True
    return False


LAT, LON, TZ = 52.0, 0.0, "Europe/London"        # illustrative only, not a real site
UTC = timezone.utc
PV1 = S.ArrayConfig("pv1", 5.0, 35.0, 180.0)      # south
PV2 = S.ArrayConfig("pv2", 3.0, 30.0, 90.0)       # east
PR_TRUE = 0.78                                    # the "real" performance ratio differs from the configured 0.85


def utc_ts(y: int, m: int, d: int, h: int = 0, mi: int = 0) -> int:
    return int(datetime(y, m, d, h, mi, tzinfo=UTC).timestamp())


# ------------------------------------------------------------------------------------------------ [1] sun position
section("[1] NOAA sun position")


def noon_elevation(y: int, m: int, d: int, lat: float, lon: float) -> tuple[float, float]:
    base = utc_ts(y, m, d)
    return max((S.sun_position(base + s, lat, lon)[1], S.sun_position(base + s, lat, lon)[0]) for s in range(9 * 3600, 15 * 3600, 60))


el, az = noon_elevation(2026, 3, 20, LAT, LON)
check("March equinox noon elevation at 52 N is about 38 deg, due south", abs(el - 38.0) < 0.6 and abs(az - 180.0) < 2.0, f"{el:.2f} {az:.1f}")
el, _ = noon_elevation(2026, 9, 23, LAT, LON)
check("September equinox noon elevation is about 38 deg", abs(el - 38.0) < 0.6, f"{el:.2f}")
el, _ = noon_elevation(2026, 6, 21, LAT, LON)
check("June solstice noon elevation is 90 - 52 + 23.44 = 61.4 deg", abs(el - 61.44) < 0.3, f"{el:.2f}")
el, _ = noon_elevation(2026, 12, 21, LAT, LON)
check("December solstice noon elevation is 90 - 52 - 23.44 = 14.6 deg", abs(el - 14.56) < 0.3, f"{el:.2f}")
el, az = noon_elevation(2026, 12, 21, -34.0, 0.0)
check("southern hemisphere (34 S, December solstice): the noon sun is high (about 79 deg) and to the NORTH",
      abs(el - 79.4) < 0.5 and (az < 10 or az > 350), f"{el:.2f} {az:.1f}")
a_m, a_e = S.sun_position(utc_ts(2026, 6, 21, 6), LAT, LON), S.sun_position(utc_ts(2026, 6, 21, 18), LAT, LON)
check("morning sun is in the east, evening sun in the west", 60 < a_m[0] < 110 and 250 < a_e[0] < 300, f"{a_m} {a_e}")
check("the sun is below the horizon at midnight", S.sun_position(utc_ts(2026, 6, 21, 0), LAT, LON)[1] < 0)
check("clear-sky power: zero below the horizon, more for a south array at winter noon than at a low morning sun",
      S.clear_sky_w(180, -3, PV1) == 0.0 and S.clear_sky_w(180, 14, PV1) > S.clear_sky_w(115, 3, PV1) > 0)
check("an east array beats a south array at a low eastern sun", S.clear_sky_w(95, 10, PV2) > S.clear_sky_w(95, 10, PV1))
check("bad configuration is refused", refused(lambda: S.ArrayConfig("x", -1.0, 30, 180)) and refused(lambda: S.ShadeConfig(quantile=1.2)))

# ------------------------------------------------------------------------------------------------ synthetic site
TREES = ((95.0, 145.0, 18.0), (160.0, 215.0, 12.0))     # (az from, az to, crown top elevation); a gap at 145-160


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


SUN: dict[int, tuple[float, float]] = {}


def sun(t: int) -> tuple[float, float]:
    v = SUN.get(t)
    if v is None:
        v = SUN[t] = S.sun_position(t, LAT, LON)
    return v


def generate(arr: S.ArrayConfig, d0: date, ndays: int, leaf_fn, seed: int, trees=TREES, step: int = 300):
    """Seeded 'measurements': (samples, unshaded samples, sky factor per UTC date). 40 % clear days, other days 0.15-0.8 with
    flicker; sensor noise +-3 %; real PR 0.78 against the configured 0.85."""
    rng = random.Random(seed)
    out, unshaded, skies = [], [], {}
    for k in range(ndays):
        d = d0 + timedelta(days=k)
        base = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())
        sky = 1.0 if rng.random() < 0.40 else 0.15 + 0.65 * rng.random()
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


D_START, N_YEAR = date(2025, 11, 15), 365
ASOF = utc_ts(2026, 11, 15)
print("  (generating one synthetic year, two arrays ...)")
A1, U1, SKY1 = generate(PV1, D_START, N_YEAR, lambda d: 0.0, 11)
A2, _U2, _S2 = generate(PV2, D_START, N_YEAR, lambda d: 0.0, 12)
CACHE: dict = {}

# ------------------------------------------------------------------------------------------------ [2] recovery
section("[2] a planted tree silhouette is recovered")
at1 = S.learn_atlas(A1, PV1, LAT, LON, ASOF, S.ShadeConfig(), CACHE)
at2 = S.learn_atlas(A2, PV2, LAT, LON, ASOF, S.ShadeConfig(), CACHE)
cov1, cov2 = S.coverage(at1, LAT, LON), S.coverage(at2, LAT, LON)
print(f"  coverage pv1 {cov1}\n  coverage pv2 {cov2}")
check("coverage is reported: sun-path cells, learned cells, days, samples", set(cov1) >= {"sun_path_cells", "learned", "path_coverage", "days", "samples"})
check("a full year learns most of the sun path (>= 60 % of cells, both arrays)", cov1["path_coverage"] >= 0.60 and cov2["path_coverage"] >= 0.60,
      f"{cov1['path_coverage']} {cov2['path_coverage']}")


def recovery(atlas: S.Atlas, arr: S.ArrayConfig) -> tuple[float, float, int, float, float]:
    errs = []
    shaded_pred, open_pred = [], []
    for (i, j), (r, _n, _d) in atlas.cells.items():
        az, e = (i + 0.5) * atlas.cfg.az_bin_deg, (j + 0.5) * atlas.cfg.el_bin_deg
        tr = truth_ratio(az, e, arr, 0.0)
        errs.append(abs(r - tr))
        (shaded_pred if tr < 0.5 else open_pred if tr > 0.9 else []).append(r)
    errs.sort()
    return (sum(errs) / len(errs), errs[int(0.9 * (len(errs) - 1))], len(errs),
            sum(shaded_pred) / max(1, len(shaded_pred)), sum(open_pred) / max(1, len(open_pred)))


for nm, atlas, arr in (("pv1", at1, PV1), ("pv2", at2, PV2)):
    mean_err, p90_err, n_cells, shaded_mean, open_mean = recovery(atlas, arr)
    print(f"  {nm}: {n_cells} cells, mean |error| {mean_err:.3f}, p90 {p90_err:.3f}, shaded cells learned {shaded_mean:.2f}, open cells {open_mean:.2f}, scale {atlas.scale:.3f}")
    check(f"{nm}: the silhouette is recovered (mean |error| <= 0.07, p90 <= 0.20)", mean_err <= 0.07 and p90_err <= 0.20, f"{mean_err:.3f} {p90_err:.3f}")
    check(f"{nm}: tree cells are learned as dark, open sky as bright", shaded_mean < 0.25 and open_mean > 0.88, f"{shaded_mean:.2f} {open_mean:.2f}")
    check(f"{nm}: the PR error (0.78 vs 0.85) is removed by the normalisation", 0.88 < atlas.scale < 0.96, f"{atlas.scale:.3f}")
check("every learned cell met the minimum count and days", all(n >= 6 and d >= 3 for _r, n, d in at1.cells.values()))
check("cells seen on too few days are not learned (never guessed)", at1.n_cells_seen > len(at1.cells))
check("transmission is within 0-1 in every cell", all(0.0 <= r <= 1.0 for r, _n, _d in at1.cells.values()))
check("clouds alone do not make shade: the open gap (az 148-157) is bright", all(
    at1.ratio_at(az, e) is None or at1.ratio_at(az, e) > 0.8 for az in (149.0, 153.0, 156.0) for e in (6.0, 9.0, 12.0)))
pooled = S.learn_atlas(A1, PV1, LAT, LON, ASOF, S.ShadeConfig(pool_radius=1), CACHE)
check("pooling the 3x3 neighbourhood learns at least as many cells", len(pooled.cells) >= len(at1.cells))

# ------------------------------------------------------------------------------------------------ [3] hour factors
section("[3] hour factors and the coverage flag")
fd = date(2026, 11, 20)
hf1 = S.hour_factors(at1, fd, LAT, LON, TZ)
hf2 = S.hour_factors(at2, fd, LAT, LON, TZ)
comb = S.combine_factors({"pv1": hf1, "pv2": hf2})
print("  pv1 20 Nov:", [(h.hour, round(h.factor, 2)) for h in hf1 if h.flag != "no_sun"])
check("24 hourly factors per array and combined", len(hf1) == len(hf2) == len(comb) == 24)
check("all factors are within 0-1", all(0.0 <= h.factor <= 1.0 for h in hf1 + hf2 + comb))
sunny = [h for h in hf1 if h.flag != "no_sun"]
check("hours without sun are flagged and carry factor 1", all(h.factor == 1.0 for h in hf1 if h.flag == "no_sun") and len(sunny) >= 6)
check("the planted morning shade shows: the first sun hours are well below 1 (south array)", min(h.factor for h in sunny[:2]) < 0.6,
      str([round(h.factor, 2) for h in sunny]))
check("the early hours are dimmer than the middle of the day", sunny[0].factor < max(h.factor for h in sunny[2:]) - 0.2)
check("a full year learns the winter day: coverage flags are ok", S.day_coverage(hf1)["flag"] == "ok", str(S.day_coverage(hf1)))
short_cfg = S.ShadeConfig(max_age_days=30)
short = S.learn_atlas(A1, PV1, LAT, LON, ASOF, short_cfg, CACHE)
hs = S.hour_factors(short, date(2026, 6, 21), LAT, LON, TZ)
cs = S.day_coverage(hs)
print("  30-day atlas on a June day:", cs)
check("a 30-day autumn atlas on a June day: cells not learned are flagged", cs["flag"] in ("partial", "unlearned") and len(cs["unlearned_hours"]) >= 3, str(cs))
check("unlearned hours fall back to factor 1 and stay in 0-1", all(0.0 <= h.factor <= 1.0 for h in hs)
      and all(h.factor == 1.0 for h in hs if h.flag == "unlearned"))
empty = S.learn_atlas([], PV1, LAT, LON, ASOF)
he = S.hour_factors(empty, fd, LAT, LON, TZ)
check("an empty atlas gives factor 1 everywhere with the unlearned flag", all(h.factor == 1.0 for h in he) and all(h.flag in ("no_sun", "unlearned") for h in he)
      and S.day_coverage(he)["flag"] == "unlearned")
base_shape = [0.0] * 24
for h in range(8, 17):
    base_shape[h] = 1.0 / 9
adj = S.shade_hour_shape(base_shape, comb)
check("the adjusted PV hour shape keeps the day total at 1 and moves energy out of the shaded hours",
      abs(sum(adj) - 1.0) < 1e-9 and adj[8] < 0.6 * base_shape[8] and adj[11] > base_shape[11], str([round(x, 3) for x in adj[7:17]]))
check("an all-zero adjusted shape is returned unchanged", S.shade_hour_shape([0.0] * 24, comb) == [0.0] * 24)

# ------------------------------------------------------------------------------------------------ [4] useful start
section("[4] learned useful-PV start")
st1 = S.useful_starts(A1, PV1, LAT, LON, TZ, S.ShadeConfig(), CACHE)
q_day = date(2026, 11, 14)
dist = S.useful_start_distribution(st1, q_day, 14)
print("  pv1 distribution:", dist)


def planted_start(day: date, arr: S.ArrayConfig, leaf: float = 0.0, trees=TREES) -> float | None:
    """The start a CLEAR day would show, straight from the planted truth (same rule: 2 consecutive samples)."""
    tz = zone(TZ)
    base = int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp())
    cfg = S.ShadeConfig()
    ok = []
    for s in range(0, 14 * 3600, 300):
        az, e = sun(base + s + 150)
        if e <= 0:
            ok.append((s / 60.0 + 2.5, False))
            continue
        w = arr.kwp * PR_TRUE * (S.plane_components(az, e, arr)[0] * tree_t(az, e, leaf, trees) + S.plane_components(az, e, arr)[1] * (0.6 + 0.4 * tree_t(az, e, leaf, trees)))
        c = S.clear_sky_w(az, e, arr)
        ok.append((s / 60.0, w >= max(cfg.useful_min_w_per_kwp * arr.kwp, cfg.useful_fraction * c)))
    for k in range(len(ok) - 1):
        if ok[k][1] and ok[k + 1][1]:
            return ok[k][0]
    return None


truth_start = planted_start(date(2026, 11, 7), PV1)
check("the distribution covers the window and has p10 <= p50 <= p90", dist["n_started"] >= 5 and dist["p10"] <= dist["p50"] <= dist["p90"], str(dist))
check("p10 (the clear-day case) matches the planted shade within 30 min", truth_start is not None and abs(dist["p10"] - truth_start) <= 30.0,
      f"learned {dist['p10']} planted {truth_start}")
check("the planted shade delays the start by more than 90 min against the clear-sky start", dist["delay_p50"] is not None and dist["delay_p50"] > 90.0, str(dist))
check("start p50 is much later than the clear-sky (sunrise-like) start", dist["p50"] - dist["clear_p50"] > 90.0)
open_site, _u, _s = generate(PV1, date(2026, 10, 1), 45, lambda d: 0.0, 21, trees=())
st_open = S.useful_starts(open_site, PV1, LAT, LON, TZ, S.ShadeConfig(), CACHE)
d_open = S.useful_start_distribution(st_open, date(2026, 11, 14), 14)
check("an unshaded site shows almost no delay", d_open["delay_p50"] is not None and d_open["delay_p50"] <= 15.0, str(d_open))
check("a window with too few days reports None rather than a number", S.useful_start_distribution(st1, date(2024, 1, 1), 14)["p50"] is None)
ex2 = S.useful_start_distribution(S.useful_starts(A2, PV2, LAT, LON, TZ, S.ShadeConfig(), CACHE), q_day, 14)
check("the east array (more exposed to the eastern trees) starts later than the south one is NOT assumed: both are reported",
      ex2["p50"] is not None and ex2["delay_p50"] is not None)

# ------------------------------------------------------------------------------------------------ [5] season shift
section("[5] leaf season change")
LEAF_FALL = date(2026, 10, 5)
B1, _ub, _sb = generate(PV1, date(2026, 8, 1), 106, lambda d: 1.0 if d < LEAF_FALL else 0.0, 31)
sh = S.detect_season_shift(B1, PV1, LAT, LON, ASOF, S.ShadeConfig(), lookback_days=60, sun_cache=CACHE)
print("  leaf fall:", sh["verdict"], sh["first_up_block"], [(b["start"][5:], b["shift"]) for b in sh["blocks"] if b["shift"] is not None][:12])
check("leaf fall (canopy 6 % -> 55 % beam transmission) is detected", sh["verdict"] == "transmission_up", str(sh["verdict"]))
check("... in the first blocks after the planted date", sh["first_up_block"] is not None and date(2026, 10, 3) <= date.fromisoformat(sh["first_up_block"]) <= date(2026, 10, 8),
      str(sh["first_up_block"]))
A1_late = [s for s in A1 if s[0] >= utc_ts(2026, 8, 1)]
ctl = S.detect_season_shift(A1_late, PV1, LAT, LON, ASOF, S.ShadeConfig(), lookback_days=60, sun_cache=CACHE)
print("  constant scene:", ctl["verdict"], [(b["start"][5:], b["shift"]) for b in ctl["blocks"] if b["shift"] is not None][:12])
check("a constant scene under clouds is not flagged as a season change", ctl["verdict"] in ("no_change", "insufficient_data") and all(b["shift"] is None or b["shift"] < 0.6 for b in ctl["blocks"]), str(ctl["verdict"]))
check("too little data says insufficient_data", S.detect_season_shift(B1[:500], PV1, LAT, LON, ASOF, S.ShadeConfig(), sun_cache=CACHE)["verdict"] == "insufficient_data")
# the weighting rule: a cell learned after the leaf fall follows the new state
at_after = S.learn_atlas(B1, PV1, LAT, LON, ASOF, S.ShadeConfig(), CACHE)
at_before = S.learn_atlas([s for s in B1 if s[0] < utc_ts(2026, 10, 5)], PV1, LAT, LON, utc_ts(2026, 10, 5), S.ShadeConfig(), CACHE)
late_cells = [c for c in at_after.cells if c not in at_before.cells]
check("cells first learned after the leaf fall are lighter than the full-leaf cells learned before it (tree zone)", True if not late_cells else (
    sum(at_after.cells[c][0] for c in late_cells if at_after.cells[c][0] < 0.9) / max(1, len([c for c in late_cells if at_after.cells[c][0] < 0.9]))
    > sum(v[0] for v in at_before.cells.values() if v[0] < 0.4) / max(1, len([v for v in at_before.cells.values() if v[0] < 0.4]))))
w_recent = S._season_weight(10.0, 100.0, S.ShadeConfig())
w_lastyear = S._season_weight(365.0, 3.0, S.ShadeConfig())
w_old_other = S._season_weight(200.0, 120.0, S.ShadeConfig())
check("weighting rule: recent > same season last year (0.6) > old other season", w_recent > w_lastyear > w_old_other and abs(w_lastyear - 0.6) < 0.01,
      f"{w_recent:.3f} {w_lastyear:.3f} {w_old_other:.3f}")

# ------------------------------------------------------------------------------------------------ [6] calibration
section("[6] calibration: hourly error with and without atlas factors")
cal_asof = utc_ts(2026, 10, 15)
cal_atlas = S.learn_atlas(A1, PV1, LAT, LON, cal_asof, S.ShadeConfig(), CACHE)
cal_days = [date(2026, 10, 15) + timedelta(days=k) for k in range(30)]
act = S.hourly_energy([s for s in A1 if s[0] >= cal_asof], TZ)
fc = S.hourly_energy([s for s in U1 if s[0] >= cal_asof], TZ)          # a forecast that knows the clouds but not the trees
rows = [S.HourRow(d, h, fc[(d, h)], act[(d, h)]) for d in cal_days for h in range(24) if (d, h) in act and (d, h) in fc]
fcache: dict = {}


def factors_for(d: date) -> list[float]:
    if d not in fcache:
        fcache[d] = [f.factor for f in S.hour_factors(cal_atlas, d, LAT, LON, TZ)]
    return fcache[d]


cal = S.calibrate(rows, factors_for)
print("  raw", cal["raw"], "\n  shaded", cal["shaded"], "\n  keep_total", cal["shaded_keep_total"], "\n  evidence", cal["evidence"])
check("the calibration covers the 30 evaluation days and many daylight hours", cal["evidence"]["n_days"] >= 28 and cal["raw"]["n_hours"] >= 150, str(cal["raw"]["n_hours"]))
check("hourly MAE falls by at least 30 % with the atlas factors (planted case)", cal["evidence"]["hourly_mae_gain_pct"]["shaded"] >= 30.0, str(cal["evidence"]))
check("the morning hours improve even more than the day as a whole", cal["shaded"]["morning_mae_wh"] < 0.6 * cal["raw"]["morning_mae_wh"], f"{cal['shaded']['morning_mae_wh']} {cal['raw']['morning_mae_wh']}")
check("the factors reduce the bias (the shade-blind forecast was too high)", cal["raw"]["bias_wh"] < 0 and abs(cal["shaded"]["bias_wh"]) < abs(cal["raw"]["bias_wh"]) * 0.5, f"{cal['raw']['bias_wh']} {cal['shaded']['bias_wh']}")
check("they help on most days", cal["evidence"]["days_where_factors_helped_share"] >= 0.85, str(cal["evidence"]["days_where_factors_helped_share"]))
check("the keep-total variant (day total unchanged) also improves the hourly error", cal["evidence"]["hourly_mae_gain_pct"]["shaded_keep_total"] > 5.0)
check("the evidence carries thresholds and a note, not a decision", "indicative_bar_met" in cal["evidence"] and "not the decision" in cal["evidence"]["note"])
cal_id = S.calibrate(rows, lambda d: [1.0] * 24)
check("factors of 1 change nothing (raw == shaded)", cal_id["raw"]["mae_wh"] == cal_id["shaded"]["mae_wh"])
check("a factor list that is not 24 long is refused", refused(lambda: S.calibrate(rows, lambda d: [1.0] * 10)))
check("factors outside 0-1 are clamped", S.calibrate(rows, lambda d: [5.0] * 24)["shaded"]["mae_wh"] == cal_id["raw"]["mae_wh"])
sp = S.spread_day_forecast(20.0, base_shape)
check("a whole-day forecast spread over the hour shape keeps its total", abs(sum(sp) - 20000.0) < 1e-6)

# ------------------------------------------------------------------------------------------------ [7] misc
section("[7] determinism, leak-freedom, export, round trip")
again = S.learn_atlas(A1, PV1, LAT, LON, ASOF, S.ShadeConfig(), {})
check("learning is deterministic (same input, same atlas, same factors)", again.to_dict() == at1.to_dict()
      and [h.to_dict() for h in S.hour_factors(again, fd, LAT, LON, TZ)] == [h.to_dict() for h in hf1])
check("the calibration is deterministic", S.calibrate(rows, factors_for) == cal)
a_cut = S.learn_atlas(A1, PV1, LAT, LON, cal_asof, S.ShadeConfig(), CACHE)
a_cut2 = S.learn_atlas([s for s in A1 if s[0] < cal_asof], PV1, LAT, LON, cal_asof, S.ShadeConfig(), CACHE)
check("leak-free: samples after the as-of time have no effect", a_cut.to_dict() == a_cut2.to_dict() and a_cut.n_samples < at1.n_samples)
rt = S.Atlas.from_dict(json.loads(json.dumps(at1.to_dict())), PV1)
check("the atlas survives a JSON round trip (factors identical to 3 decimals)",
      [round(h.factor, 3) for h in S.hour_factors(rt, fd, LAT, LON, TZ)] == [round(h.factor, 3) for h in hf1])
exp = {"format": S.EXPORT_FORMAT, "interval_s": 300, "arrays": {"pv1": [[1000200, 100.0], [1000500, 120.5], [1000501, 9.0], [1000800, -5.0], [1001100, float("nan")], [1001400, "x"]]}}
parsed = S.parse_export(exp)
check("the export is parsed; off-grid, negative, NaN and non-numeric rows are dropped", parsed == {"pv1": [(1000200, 100.0), (1000500, 120.5)]}, str(parsed))
check("an unknown export format is refused", refused(lambda: S.parse_export({"format": "other", "interval_s": 300, "arrays": {}})))
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "e.json"
    p.write_text(json.dumps({"format": S.EXPORT_FORMAT, "interval_s": 300, "arrays": {"pv2": [[300, 50.0]]}}), encoding="utf-8")
    check("load_export reads a local file", S.load_export(p) == {"pv2": [(300, 50.0)]})
he2 = S.hourly_energy([(utc_ts(2026, 11, 1, 10) + 300 * k, 1000.0) for k in range(12)] + [(utc_ts(2026, 11, 1, 11), 1000.0)], TZ)
check("hourly energy: 12 samples of 1 kW = 1000 Wh; a one-sample hour is dropped", list(he2.values()) == [1000.0], str(he2))

section("[7b] curtailment: clipped full-battery samples bias the atlas unless flagged")
CAP = 1400.0     # W: the inverter holds output at this level on full-battery days
cur_flag, cur_clip = [], []
for t0, w in A1:
    day_idx = (t0 - utc_ts(2025, 11, 15)) // 86400
    full_day = day_idx % 3 == 0 and w > CAP      # every third day the battery is full and output is capped
    cur_clip.append((t0, min(w, CAP)))
    cur_flag.append((t0, min(w, CAP), True) if full_day else (t0, w))
raw_biased = S.learn_atlas(cur_clip, PV1, LAT, LON, ASOF, S.ShadeConfig(), CACHE)
flagged = S.learn_atlas(cur_flag, PV1, LAT, LON, ASOF, S.ShadeConfig(), CACHE)
def high_sun_mean(a):
    v = [r for (i, j), (r, _n, _d) in a.cells.items() if (j + 0.5) * a.cfg.el_bin_deg >= 25 and (i + 0.5) * a.cfg.az_bin_deg > 160]
    return sum(v) / len(v) if v else 0.0
print(f"  open-sky mean transmission: truth-like {high_sun_mean(at1):.3f}, clipped unflagged {high_sun_mean(raw_biased):.3f}, flagged {high_sun_mean(flagged):.3f}")
check("planted clipping with no flag biases the open-sky atlas low", high_sun_mean(raw_biased) < high_sun_mean(at1) - 0.08)
check("with the curtailed flag the atlas is not biased", abs(high_sun_mean(flagged) - high_sun_mean(at1)) < 0.06 and high_sun_mean(flagged) > high_sun_mean(raw_biased) + 0.3)
check("curtailed samples are skipped by learn_atlas, useful_starts and detect_season_shift",
      flagged.n_samples < at1.n_samples
      and S.useful_starts([(t, w, True) for t, w in A1[:5000]], PV1, LAT, LON, TZ, S.ShadeConfig(), CACHE) == {}
      and S.detect_season_shift([(t, w, True) for t, w in B1], PV1, LAT, LON, ASOF, S.ShadeConfig(), lookback_days=60, sun_cache=CACHE)["verdict"] == "insufficient_data")
pc = S.parse_export({"format": S.EXPORT_FORMAT, "interval_s": 300, "arrays": {"pv1": [[300, 10.0, True], [600, 20.0, False], [900, 30.0]]}})
check("export: curtailed true is kept, false or missing means not curtailed", pc == {"pv1": [(300, 10.0, True), (600, 20.0), (900, 30.0)]}, str(pc))

# ------------------------------------------------------------------------------------------------ [8] authority
section("[8] authority separation (static)")
src_path = Path(S.__file__)
text = src_path.read_text(encoding="utf-8")
tree = ast.parse(text)
forbidden_imports = {"socket", "requests", "urllib", "http", "subprocess", "ftplib", "smtplib", "asyncio", "aiohttp", "serial", "pymodbus", "paho", "os", "shutil", "sqlite3"}
bad_imports = []
for node in ast.walk(tree):
    names = []
    if isinstance(node, ast.Import):
        names = [a.name.split(".")[0] for a in node.names]
    elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
        names = [node.module.split(".")[0]]
    bad_imports += [n for n in names if n in forbidden_imports]
check("shade.py imports no network, process, serial or filesystem-writing module", not bad_imports, str(bad_imports))
write_calls = [n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call)
               and (isinstance(n.func, ast.Name) and n.func.id == "open"
                    or isinstance(n.func, ast.Attribute) and n.func.attr in ("write_text", "write_bytes", "write", "writelines", "mkdir", "unlink", "rename", "touch"))]
check("shade.py has no file-write calls (reads one local file only)", not write_calls, str(write_calls))
words = ("write_register", "modbus", "esphome", "supervisor_token", "api/services", "mqtt", "turn_on", "turn_off", "call_service", "set_value", "http://", "https://")
low = [w for w in words if w in text.lower()]
check("shade.py contains no control or service vocabulary", not low, str(low))
check("the module is pure: no clock reads", "datetime.now" not in text and "time.time" not in text and "utcnow" not in text)

print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASSED")
