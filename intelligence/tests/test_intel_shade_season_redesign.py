#!/usr/bin/env python3
"""The redesigned season detectors (owner directive r10, 17 Nov 2026): detect_season_shift (abrupt change, per-slot trend plus step) and detect_season_change_paired (matched
early / late footprints, level and rate). Synthetic data only (seeded, offline). The DESIGN set of the redesign is the study's own world (_shade_climate: its weather seeds,
regimes, years and tree geometry, in test_intel_shade_reachability.py) and the planted scenes of this file; the VALIDATION set (other seeds, another calendar, another geometry
with a soft crown edge, a third array, a sky model the learner does not share) is test_intel_shade_season_validation.py and was looked at once.

  [1] the DEFECT: a clear, noise-free, UNCHANGED hourly scene is flagged by the superseded detectors on about half of the days and never by the redesigned ones
  [2] the parts, on forged inputs: parameters, footprints, sky factor, usable samples, pairs, statistics, calls
  [3] direction: a clearing is UP (LEAF_DROP_OR_CLEARING / transmission_up), a new shading is DOWN (NEW_SHADING), at 5 minutes and from hourly means
  [4] weather: a cloudy or all-cloudy record neither fakes a change nor hides one in the wrong direction
  [5] a gradual transition is never a quiet pass and never the wrong direction
  [6] sparse, gappy and unusable inputs are INSUFFICIENT_DATA (NOT PROVEN), never a pass
  [7] leak-freedom, determinism, curtailment, the 5-minute pins of the old suites still hold, and no PROPOSED threshold was touched
Run: python -I -B -X utf8 intelligence/tests/test_intel_shade_season_redesign.py"""

from __future__ import annotations

import json
import random
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import _shade_climate as C  # noqa: E402
import _shade_reach as X  # noqa: E402
from _shade_synth import LAT, LON, PV1, UTC, generate, to_hourly, utc_ts  # noqa: E402
from intelligence import shade as S  # noqa: E402
import shade_report as R  # noqa: E402

FAILURES: list[str] = []
T0 = time.time()
CFG5 = S.ShadeConfig()
CFGH = S.ShadeConfig.for_interval(3600)
PC = S._season_params(CFGH, None)          # parameters of the hourly (coarse) mode
PF = S._season_params(CFG5, None)          # parameters of the 5-minute (fine) mode
UPV = ("LEAF_DROP_OR_CLEARING", "transmission_up")
DOWNV = ("NEW_SHADING", "transmission_down_suspected")


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}  [{time.time() - T0:.0f} s]")


def near(a, b, tol) -> bool:
    return a is not None and abs(a - b) <= tol


# ------------------------------------------------------------------------------------------------ [1] the defect
section("[1] the DEFECT: a clear, noise-free, unchanged hourly scene is flagged by the superseded detectors, never by the redesigned ones")


def clear_site(d0: date, ndays: int, leaf: float, trees=C.TREES_TALL) -> list[tuple[int, float]]:
    """Hourly means of a CLEAR sky with NO noise and a scene that never changes (leaf share fixed): the cleanest possible 'nothing happens'."""
    out = []
    for k in range(ndays):
        d = d0 + timedelta(days=k)
        t0 = int(datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp())
        hp = C.hourly_power(PV1, d, leaf, trees)
        out += [(t0 + h * 3600, hp[h][0]) for h in range(24)]
    return out


DEF_SMP = clear_site(date(2025, 1, 1), 640, 1.0)
DEF_DAYS = [date(2026, 3, 1) + timedelta(days=21 * k) for k in range(12)]
cache: dict = {}
leg, new = [], []
for D in DEF_DAYS:
    asof = X.asof_of(D)
    leg.append((S._legacy_detect_season_change_paired(DEF_SMP, PV1, LAT, LON, asof, CFGH, lookback_days=42, window_days=21, sun_cache=cache)["verdict"],
                S._legacy_detect_season_shift(DEF_SMP, PV1, LAT, LON, asof, CFGH, lookback_days=35, sun_cache=cache)["verdict"]))
    new.append((S.detect_season_change_paired(DEF_SMP, PV1, LAT, LON, asof, CFGH, lookback_days=42, window_days=21, sun_cache=cache),
                S.detect_season_shift(DEF_SMP, PV1, LAT, LON, asof, CFGH, lookback_days=35, sun_cache=cache)))
leg_flag = sum(1 for p, b in leg if p in R.PAIRED_BAD or b in R.BLOCK_BAD)
new_flag = sum(1 for p, b in new if p["verdict"] in R.PAIRED_BAD or b["verdict"] in R.BLOCK_BAD)
print(f"  12 decision days Mar to Oct 2026 on the unchanged clear scene: superseded detectors flag {leg_flag}, redesigned flag {new_flag}")
check("the superseded detectors flag this UNCHANGED, clear, noise-free hourly scene on at least 40 % of the decision days (the defect), in both directions",
      leg_flag >= 5 and any(p == "LEAF_DROP_OR_CLEARING" or b == "transmission_up" for p, b in leg) and any(p == "NEW_SHADING" for p, b in leg), str(leg))
check("the redesigned detectors flag it on none of them", new_flag == 0, str([(p["verdict"], b["verdict"]) for p, b in new]))
check("... and the redesigned paired check never claims 'no change' on hourly means here either (it cannot prove it: INSUFFICIENT_DATA, NOT PROVEN)", all(p["verdict"] == "INSUFFICIENT_DATA" for p, b in new))
check("... while the abrupt-change detector is conclusive and quiet on most of them (no abrupt change is PROVEN absent)", sum(1 for p, b in new if b["verdict"] == "no_change") >= 8)

# ------------------------------------------------------------------------------------------------ [2] the parts
section("[2] the parts on forged inputs: parameters, footprints, sky factor, usable samples, pairs, statistics, calls")
check("parameters: the hourly and the 5-minute mode differ where the physics differs (overlap, flatness, bias terms), and an unknown key is refused",
      PC["overlap_min"] == 0.60 and PC["flat_tol"] is None and PC["bias_scale"] == 1.0 and PC["range_floor"] == 0.30 and PC["slot_s"] == 3600 and PC["step_slot_s"] == 3600
      and PF["overlap_min"] == 0.40 and PF["flat_tol"] == 0.06 and PF["bias_scale"] == 0.0 and PF["range_floor"] == 0.0 and PF["slot_s"] == 900 and PF["step_slot_s"] == 300
      and S._season_params(CFGH, {"material": 0.2})["material"] == 0.2 and S._season_params(CFGH, None)["material"] == 0.10)
try:
    S._season_params(CFGH, {"no_such_key": 1})
    unknown_refused = False
except ValueError:
    unknown_refused = True
check("... an unknown parameter is a ValueError (a typo cannot silently weaken a threshold)", unknown_refused)
check("the constants the doc quotes are the shipped ones", {k: PC[k] for k in ("lag_min_days", "lag_max_days", "y_band", "sky_s0", "sky_kappa", "sky_min", "open_share_min", "open_cell_min", "bias_floor", "min_pairs",
                                                                                "min_days", "min_slots", "min_slot_old", "min_slot_span", "z_detect", "z_equiv", "ref_days", "material", "step")}
      == {"lag_min_days": 1, "lag_max_days": 60, "y_band": (0.10, 0.90), "sky_s0": 0.02, "sky_kappa": 0.30, "sky_min": 0.50, "open_share_min": 0.90, "open_cell_min": 0.90,
          "bias_floor": 0.03, "min_pairs": 20, "min_days": 4, "min_slots": 2, "min_slot_old": 6, "min_slot_span": 8, "z_detect": 3.0, "z_equiv": 1.96, "ref_days": 90,
          "material": 0.10, "step": 0.25})

x = S._solve3([[2.0, 0, 0], [0, 3.0, 0], [0, 0, 4.0]], [2.0, 6.0, 8.0])
check("the 3 x 3 solver solves a system and refuses a singular one", x is not None and all(abs(a - b) < 1e-12 for a, b in zip(x, [1.0, 2.0, 2.0])) and S._solve3([[1.0, 2, 3], [2.0, 4, 6], [0, 0, 1.0]], [1.0, 2.0, 3.0]) is None
      and all(abs(a - b) < 1e-9 for a, b in zip(S._solve3([[0.0, 1, 0], [1.0, 0, 0], [0, 0, 1.0]], [3.0, 5.0, 7.0]), [5.0, 3.0, 7.0])))

# ---- rows: footprints
sun_c: dict = {}
t_a = utc_ts(2026, 10, 10, 8)                                   # an hourly sample at 08:00 UTC
smp_h = [(t_a, 800.0), (t_a + 3600, 900.0), (t_a + 7200, float("nan")), (t_a + 10800, -5.0), (t_a + 14400, 700.0, True)]
rows_h = S._season_rows(smp_h, PV1, LAT, LON, CFGH, sun_c, t_a, t_a + 6 * 3600, set())
check("rows: footprints add up to 1, and one HOURLY sample spreads over several grid nodes (its twelve sun positions), a 5-minute sample over at most four",
      len(rows_h) == 2 and all(abs(sum(r[3].values()) - 1.0) < 1e-9 for r in rows_h) and all(len(r[3]) >= 6 for r in rows_h)
      and len(S._season_rows([(t_a, 800.0)], PV1, LAT, LON, CFG5, sun_c, t_a, t_a + 3600, set())[0][3]) <= 4)
check("rows: non-finite, negative and curtailed samples are skipped, and rho is the measured power over the mean clear-sky power (clear column) of the sample",
      [r[1] for r in rows_h] == [t_a, t_a + 3600] and all(abs(r[2] * r[5] - w) < 1e-6 for r, w in zip(rows_h, (800.0, 900.0))) and all(r[5] > 0 for r in rows_h))
check("rows: leak-free: a sample that ends after the upper bound is not used (the hour 09:00 to 10:00 is out when the bound is 09:30), and nothing before the lower bound",
      [r[1] for r in S._season_rows(smp_h, PV1, LAT, LON, CFGH, sun_c, t_a, t_a + 5400, set())] == [t_a]
      and [r[1] for r in S._season_rows(smp_h, PV1, LAT, LON, CFGH, sun_c, t_a + 1, t_a + 6 * 3600, set())] == [t_a + 3600])
rows_open = S._season_rows(smp_h[:1], PV1, LAT, LON, CFGH, sun_c, t_a, t_a + 6 * 3600, {(i, j) for i in range(60) for j in range(30)})
check("rows: open_share is the share of the footprint inside the open cells (0 with none, 1 with every cell)", rows_h[0][4] == 0.0 and abs(rows_open[0][4] - 1.0) < 1e-9)

# ---- sky factor and usable samples
fpa, fpb = {(1, 1): 1.0}, {(2, 2): 1.0}
rows_f = [(100, 8 * 3600, 0.8, fpa, 1.0, 100.0), (100, 9 * 3600, 0.8, fpa, 1.0, 300.0), (100, 10 * 3600, 0.3, fpb, 0.0, 200.0), (101, 8 * 3600, 0.4, fpa, 1.0, 100.0), (101, 10 * 3600, 0.2, fpb, 0.0, 200.0),
          (102, 10 * 3600, 0.2, fpb, 0.0, 200.0)] + [(d, 8 * 3600, 0.8, fpa, 1.0, 100.0) for d in range(80, 90)]      # ten more clear days: the 90th percentile of the day factors is 0.8
sk = S._season_sky(rows_f, PC)
check("sky factor: the clear-sky weighted mean of rho over the day's OPEN samples only, and a day with no open sample has none",
      set(sk) == {100, 101} | set(range(80, 90)) and near(sk[100], 0.8, 1e-12) and near(sk[101], 0.4, 1e-12) and 102 not in sk
      and near(S._season_sky([(5, 0, 0.8, fpa, 1.0, 100.0), (5, 1, 0.6, fpa, 1.0, 300.0), (5, 2, 0.1, fpb, 0.0, 900.0)], PC)[5], 0.65, 1e-12))
node_t = {(2, 2): 0.3, (1, 2): 0.9, (3, 2): 0.2, (2, 1): 0.4, (2, 3): 0.5, (1, 1): 1.0, (1, 3): 0.6, (3, 1): 0.3, (3, 3): 0.35}
us_f = S._season_usable(rows_f, sk, CFGH, PC, 0, node_t)
check("usable samples: open (reference) samples are dropped, and y = rho / sky factor (the same-day differential: 0.3 / 0.8)",
      [(u[0], u[1]) for u in us_f] == [(100, 10 * 3600), (101, 10 * 3600)] and near(us_f[0][2], 0.3 / 0.8, 1e-12) and near(us_f[1][2], 0.2 / 0.4, 1e-12))
check("usable samples: sigma = sky_s0 + sky_kappa x (1 - clearness) with clearness = sky factor / 90th percentile of the day factors (day 100: 1, day 101: 0.5)",
      near(us_f[0][3], 0.02, 1e-12) and near(us_f[1][3], 0.02 + 0.30 * 0.5, 1e-12))
check("usable samples: a day below half the clear level is dropped (sky_min), not guessed",
      [u[0] for u in S._season_usable(rows_f, {**{d: 0.8 for d in range(80, 90)}, 100: 0.8, 101: 0.35}, CFGH, PC, 0, node_t)] == [100]
      and [u[0] for u in S._season_usable(rows_f, {**{d: 0.8 for d in range(80, 90)}, 100: 0.8, 101: 0.4}, CFGH, PC, 0, node_t)] == [100, 101])
check("usable samples: days before the lookback start are dropped", [u[0] for u in S._season_usable(rows_f, sk, CFGH, PC, 101, node_t)] == [101] and [u[0] for u in S._season_usable(rows_f, sk, CFGH, PC, 0, node_t)] == [100, 101])
check("usable samples: t_min / t_max are the atlas transmission over the footprint's nodes AND their neighbours, and (0, 1) where a node or a neighbour is not learned",
      near(us_f[0][5], 0.2, 1e-12) and near(us_f[0][6], 1.0, 1e-12) and S._season_usable(rows_f, sk, CFGH, PC, 0, {})[0][5:] == (0.0, 1.0)
      and S._season_usable(rows_f, sk, CFGH, PC, 0, {k: v for k, v in node_t.items() if k != (3, 3)})[0][5:] == (0.0, 1.0))
step_s = 300
rows_fine = [(100, 8 * 3600, 0.8, fpa, 1.0, 100.0), (100, 10 * 3600 - step_s, 0.50, fpb, 0.0, 50.0), (100, 10 * 3600, 0.50, fpb, 0.0, 50.0), (100, 10 * 3600 + step_s, 0.52, fpb, 0.0, 50.0),
             (100, 10 * 3600 + 2 * step_s, 0.90, fpb, 0.0, 50.0), (100, 11 * 3600, 0.60, fpb, 0.0, 50.0)]
us_fine = S._season_usable(rows_fine, S._season_sky(rows_fine, PF), CFG5, PF, 0, {})
check("usable samples, 5-minute: a sample is kept only if BOTH time neighbours agree within flat_tol (an edge sample next to a jump is dropped), and a sample without a neighbour is dropped",
      [u[1] for u in us_fine] == [10 * 3600], str([u[1] for u in us_fine]))

# ---- pairs
def usable(day, t0, y, fp, sig=0.02, lo=0.0, hi=0.0):
    return (day, t0, y, sig, fp, lo, hi)


fp1 = {(1, 1): 0.5, (2, 1): 0.5}
fp_half = {(1, 1): 0.5, (3, 1): 0.5}                                # overlap 0.5 with fp1
fp_75 = {(1, 1): 0.5, (2, 1): 0.25, (3, 1): 0.25}                  # overlap 0.75 with fp1
old = [usable(100, 36000, 0.50, fp1)]


def pairs_of(newer_list, older_list=old, p=PC):
    return S._season_pairs(older_list, newer_list, p)


check("pairs: identical footprints at the same time of day on a later day make a pair (lag, difference y_new - y_old), with overlap 1 and bias 0 on a flat patch (range floor 0 here)",
      [(q[0], q[1], q[2], round(q[3], 9), q[5]) for q in pairs_of([usable(103, 36000, 0.60, fp1)], p={**PC, "range_floor": 0.0})] == [(103, 100, 3, 0.1, 0.0)])
check("pairs: the overlap gate (hourly overlap_min 0.6): overlap 0.5 is no pair, overlap 0.75 is one", pairs_of([usable(103, 36000, 0.6, fp_half)]) == [] and len(pairs_of([usable(103, 36000, 0.6, fp_75)])) == 1)
check("pairs: the 5-minute overlap gate is 0.4: overlap 0.5 is a pair there", len(pairs_of([usable(103, 36000, 0.6, fp_half)], p=PF)) == 1)
check("pairs: the lag gate: the same day (lag 0) and a lag of 61 days are no pairs, lag 1 and lag 60 are", pairs_of([usable(100, 36000, 0.6, fp1)]) == [] and pairs_of([usable(161, 36000, 0.6, fp1)]) == []
      and len(pairs_of([usable(101, 36000, 0.6, fp1)])) == 1 and len(pairs_of([usable(160, 36000, 0.6, fp1)])) == 1)
check("pairs: an older sample later than the newer one is no pair (order matters)", pairs_of([usable(103, 36000, 0.6, fp1)], older_list=[usable(104, 36000, 0.5, fp1)]) == [])
check("pairs: the slot gate (one hour either side): 11:00 against 10:00 is a pair, 12:00 against 10:00 is not", len(pairs_of([usable(103, 39600, 0.6, fp1)])) == 1 and pairs_of([usable(103, 43200, 0.6, fp1)]) == [])
check("pairs: the y band: a pair whose mean y is 0.95 (open) or 0.05 (dark) carries no information; 0.91 and 0.09 are out too, 0.89 and 0.11 are in",
      pairs_of([usable(103, 36000, 0.96, fp1)], [usable(100, 36000, 0.94, fp1)]) == [] and pairs_of([usable(103, 36000, 0.06, fp1)], [usable(100, 36000, 0.04, fp1)]) == []
      and len(pairs_of([usable(103, 36000, 0.90, fp1)], [usable(100, 36000, 0.88, fp1)])) == 1 and len(pairs_of([usable(103, 36000, 0.12, fp1)], [usable(100, 36000, 0.10, fp1)])) == 1)
p_hi = pairs_of([usable(103, 36000, 0.6, fp_75, lo=0.2, hi=0.9)], [usable(100, 36000, 0.5, fp1, lo=0.3, hi=0.8)])
p_flat = pairs_of([usable(103, 36000, 0.6, fp_75)], [usable(100, 36000, 0.5, fp1)])
p_perfect = pairs_of([usable(103, 36000, 0.6, fp1)], [usable(100, 36000, 0.5, fp1)])
check("pairs: bias b = (1 - overlap) x spread of the atlas transmission (here 0.9 - 0.2 = 0.7; floor 0.3 where the atlas sees a flat patch); a perfect match has none beyond that floor x 0",
      near(p_hi[0][5], 0.25 * 0.7, 1e-12) and near(p_flat[0][5], 0.25 * 0.30, 1e-12) and near(p_perfect[0][5], 0.0, 1e-12))
check("pairs: the weight falls with the bias and with a poor overlap, and rises with a clean sky (sigma)",
      p_perfect[0][4] > p_flat[0][4] > p_hi[0][4] and pairs_of([usable(103, 36000, 0.6, fp1, sig=0.30)], [usable(100, 36000, 0.5, fp1, sig=0.30)])[0][4] < p_perfect[0][4])

# ---- statistics
pr_rate = [(110 + k, 100, 10 + k, 0.01 * (10 + k), 1.0, 0.0) for k in range(5)] + [(120 + k, 111, 9 + k, 0.01 * (9 + k), 1.0, 0.0) for k in range(5)]
st_rate = S._season_stat(pr_rate, 42, 1.0, 5)
st_mean = S._season_stat(pr_rate, None, 1.0, 5)
check("statistic, rate form: the least-squares rate through the origin of the pair differences on their lags, scaled to the span (0.01 / day x 42 d = 0.42), exactly on noise-free pairs",
      near(st_rate["est"], 0.42, 1e-9) and st_rate["n"] == 10 and st_rate["days_old"] == 2 and st_rate["days_new"] == 10)
check("statistic, mean form: the weighted mean of the pair differences", near(st_mean["est"], sum(q[3] for q in pr_rate) / 10, 1e-12) and st_mean["share_up"] == 1.0 and st_mean["share_down"] == 0.0)
noisy = [(200 + k, 190 + (k % 3), 10 + (k % 3), 0.02 * ((k * 7) % 5 - 2), 1.0, 0.0) for k in range(30)]
check("statistic: the jackknife standard error is positive and larger for noisy pairs than for exact ones, and absent with fewer than 3 days",
      st_rate["se"] is not None and S._season_stat(noisy, 42, 1.0, 5)["se"] > st_rate["se"] and S._season_stat(pr_rate[:1], 42, 1.0, 5)["se"] is None and S._season_stat([], 42)["est"] is None)
bias_pairs = [(110 + k, 100, 10, 0.0, 1.0, 0.2) for k in range(5)]
check("statistic: the worst-case sun-path bias is the weighted mean of the pairs' bias in the mean form, and divided by the lag and scaled to the span in the rate form (0.2 / 10 d x 42 = 0.84); bias_scale 0 removes it",
      near(S._season_stat(bias_pairs, None, 1.0, 5)["bias"], 0.2, 1e-12) and near(S._season_stat(bias_pairs, 42, 1.0, 5)["bias"], 0.84, 1e-9) and S._season_stat(bias_pairs, 42, 0.0, 5)["bias"] == 0.0)
down_pairs = [(110 + k, 100, 10, -0.05, 1.0, 0.0) for k in range(5)]
check("statistic: the sign says the direction (a fall of the difference is negative) and share_down is the weight of falling pairs", S._season_stat(down_pairs, None, 1.0, 5)["est"] < 0 and S._season_stat(down_pairs, None, 1.0, 5)["share_down"] == 1.0)

# ---- calls
def stt(est, se, bias=0.0, n=40, do=6, dn=6, min_n=20):
    return {"est": est, "se": se, "bias": bias, "n": n, "days_old": do, "days_new": dn, "min_n": min_n}


call = lambda s, limit=0.10, p=PC, mn=None: S._season_call(s, limit, p, mn)
check("call: a change beyond the limit AND three standard errors is up / down", call(stt(0.30, 0.05)) == "up" and call(stt(-0.30, 0.05)) == "down" and call(stt(0.10, 0.03)) == "up" and call(stt(-0.10, 0.03)) == "down")
check("call: three standard errors are needed (z 2.9 is not a detection) and so is the limit (0.09 is not)", call(stt(0.29, 0.10)) == "open" and call(stt(0.09, 0.01)) == "open" and call(stt(-0.29, 0.10)) == "open")
check("call: the worst-case bias is taken off a detection (0.30 - 0.25 is under the limit: open, not up), and it widens the quiet interval",
      call(stt(0.30, 0.05, bias=0.25)) == "open" and call(stt(-0.30, 0.05, bias=0.25)) == "open" and call(stt(0.30, 0.05, bias=0.19)) == "up" and call(stt(0.0, 0.02)) == "quiet" and call(stt(0.0, 0.02, bias=0.07)) == "open")
check("call: 'quiet' is an EQUIVALENCE test: the 95 % interval must lie inside +-limit (0 +- 0.04 is quiet, 0 +- 0.06 is not, an estimate of 0.05 with se 0.03 is not)",
      call(stt(0.0, 0.05)) == "quiet" and call(stt(0.0, 0.06)) == "open" and call(stt(0.05, 0.03)) == "open" and call(stt(-0.05, 0.03)) == "open" and call(stt(0.03, 0.03)) == "quiet")
check("call: without enough evidence the answer is 'none', never 'quiet' (pairs, days on either side, a standard error, an estimate; a block needs fewer newer days)",
      call(stt(0.0, 0.01, n=19)) == "none" and call(stt(0.0, 0.01, do=3)) == "none" and call(stt(0.0, 0.01, dn=3)) == "none" and call(stt(0.0, None)) == "none" and call(stt(None, 0.01)) == "none"
      and call(stt(0.0, 0.01, dn=2), mn=2) == "quiet" and call(stt(0.0, 0.01, dn=1), mn=2) == "none" and call(stt(0.0, 0.01, n=19, min_n=2)) == "quiet")

# ---- the abrupt-change statistic on forged slot series
def slot_series(step: float, slope: float = 0.004, days=35, noise_seed: int = 0, n_block: int = 7, slots=(8, 9, 10), amp: float = 0.002):
    rng = random.Random(noise_seed)
    out = []
    for d in range(days):
        for s in slots:
            y = 0.50 + slope * d + (step if d >= days - n_block else 0.0) + amp * (rng.random() - 0.5)
            out.append(usable(1000 + d, s * 3600, y, {(1, 1): 1.0}, sig=0.02))
    return out


us_step, us_flat = slot_series(0.30), slot_series(0.0)
d_old0, d_new0, d_new1 = 1000, 1028, 1035
st_step = S._season_step_stat(us_step, d_old0, d_new0, d_new1, PC)
st_flat = S._season_step_stat(us_flat, d_old0, d_new0, d_new1, PC)
check("block statistic: a planted step of 0.30 in the block is recovered (within 0.02) from three slots, with a standard error", near(st_step["est"], 0.30, 0.02) and st_step["n"] == 3 and st_step["se"] is not None and st_step["se"] > 0)
check("block statistic: a drift with NO step is not a step (the line follows the slow drift of the sun path: |step| < 0.01), and a down step is negative",
      abs(st_flat["est"]) < 0.01 and near(S._season_step_stat(slot_series(-0.30), d_old0, d_new0, d_new1, PC)["est"], -0.30, 0.02))
check("block statistic: a slot with fewer than min_slot_old older days, or with older days spanning under min_slot_span days, has no fit",
      S._season_step_stat([u for u in us_step if u[0] >= 1022], d_old0, d_new0, d_new1, PC)["n"] == 0
      and S._season_step_stat([u for u in us_step if not (1000 <= u[0] < 1028) or u[0] in (1000, 1001, 1002, 1003, 1004, 1005)], d_old0, d_new0, d_new1, PC)["n"] == 0)
check("block statistic: slots are independent estimates: the inverse-variance mean of a clean slot and a noisy one lies nearer the clean one",
      abs(S._season_step_stat(slot_series(0.30, amp=0.002, slots=(8,)) + slot_series(0.10, amp=0.2, noise_seed=3, slots=(9,)), d_old0, d_new0, d_new1, PC)["est"] - 0.30) < 0.08)
check("block statistic: a block day alone is not enough (no block day: no fit)", S._season_step_stat([u for u in us_step if u[0] < 1028], d_old0, d_new0, d_new1, PC)["n"] == 0)

# ---- the verdict rules of the abrupt-change detector, driven with forged block statistics on a real, conclusive scene
real_step = S._season_step_stat


def block_verdict(seq):
    """detect_season_shift's verdict when its blocks (in order) have the forged statistics `seq` (None: no evidence): the rule alone, on a real record."""
    it = iter(seq)

    def forged(us, d_old0, d_new0, d_new1, p):
        k = next(it)
        return {**stt(None, None), "n": 0, "min_n": 2} if k is None else {**stt(k[0], k[1], n=5, do=8, dn=3, min_n=2), "n": 5}
    S._season_step_stat = forged
    try:
        return S.detect_season_shift([(utc_ts(2026, 10, 1) + 300 * i, 100.0) for i in range(400)], PV1, LAT, LON, utc_ts(2026, 11, 15), CFG5, lookback_days=36, sun_cache={})
    finally:
        S._season_step_stat = real_step


Q, UP_, DN_, OP_ = (0.0, 0.02), (0.40, 0.05), (-0.40, 0.05), (0.20, 0.08)
nb = len(block_verdict([Q] * 12)["blocks"])
vb = lambda seq: block_verdict(seq + [None] * (nb - len(seq)))["verdict"]
check("block verdict rules: one block up by the step and three standard errors is transmission_up and names its block; two quiet blocks and nothing else wrong is no_change",
      vb([Q, Q, UP_, Q]) == "transmission_up" and block_verdict([Q, Q, UP_, Q] + [None] * (nb - 4))["first_up_block"] == block_verdict([Q] * nb)["blocks"][2]["start"] and vb([Q, Q, Q]) == "no_change" and vb([Q, Q]) == "no_change")
check("block verdict rules: ONE down block is not enough (insufficient_data, never no_change), two CONSECUTIVE down blocks are transmission_down_suspected, two separate ones are not",
      vb([Q, DN_, Q, Q]) == "insufficient_data" and vb([Q, DN_, DN_, Q]) == "transmission_down_suspected" and vb([DN_, Q, DN_, Q]) == "insufficient_data" and vb([Q, Q, Q, DN_, DN_]) == "transmission_down_suspected")
check("block verdict rules: one quiet block is not enough for no_change, and a block with ambiguous evidence (open) vetoes no_change even next to quiet ones",
      vb([Q]) == "insufficient_data" and vb([Q, None, None, None]) == "insufficient_data" and vb([Q, Q, OP_]) == "insufficient_data" and vb([OP_, Q, Q, Q]) == "insufficient_data" and vb([None] * 5) == "insufficient_data")
check("block verdict rules: an up block outranks a down pair (a detection of either kind is reported, up first)", vb([DN_, DN_, UP_]) == "transmission_up")

# ------------------------------------------------------------------------------------------------ [3] direction
section("[3] direction: a clearing is UP, a new shading is DOWN, at 5 minutes and from hourly means")
PD0, PN, PASOF = date(2026, 8, 25), 82, utc_ts(2026, 11, 15)


def scene(fn, seed=1, n=PN, clear=0.7, d0=PD0):
    return generate(PV1, d0, n, fn, seed, clear_share=clear)[0]


def paired(smp, cfg=CFG5, asof=PASOF, **kw):
    return S.detect_season_change_paired(smp, PV1, LAT, LON, asof, cfg, lookback_days=42, window_days=21, sun_cache={}, **kw)


def block(smp, cfg=CFG5, asof=PASOF, lookback=35, **kw):
    return S.detect_season_shift(smp, PV1, LAT, LON, asof, cfg, lookback_days=lookback, sun_cache={}, **kw)


stable5 = scene(lambda d: 0.5)
clear5 = scene(lambda d: 0.5 if (d - PD0).days < 61 else 0.0)
shade5 = scene(lambda d: 0.0 if (d - PD0).days < 61 else 1.0)
p_st, p_cl, p_sh = paired(stable5), paired(clear5), paired(shade5)
b_st, b_cl, b_sh = block(stable5), block(clear5), block(shade5)
print(f"  5-minute paired: stable {p_st['verdict']} {p_st['median_diff']}, clearing {p_cl['verdict']} {p_cl['median_diff']}, new shading {p_sh['verdict']} {p_sh['median_diff']}; block: {b_st['verdict']}, {b_cl['verdict']}, {b_sh['verdict']}")
check("5-minute, stable scene: paired NO_CHANGE with a change of almost nothing (|median_diff| < 0.03) and a small standard error, block no_change",
      p_st["verdict"] == "NO_CHANGE" and abs(p_st["median_diff"]) < 0.03 and p_st["se"] < 0.05 and b_st["verdict"] == "no_change")
check("5-minute, a planted clearing (canopy 0.31 -> 0.55 beam transmission): paired LEAF_DROP_OR_CLEARING, UP, median_diff positive and between 0.10 and 0.35, never NO_CHANGE or NEW_SHADING",
      p_cl["verdict"] == "LEAF_DROP_OR_CLEARING" and 0.10 <= p_cl["median_diff"] <= 0.35 and p_cl["z"] >= 3 and p_cl["share_up"] > p_cl["share_down"])
check("5-minute, a planted new shading (canopy 0.55 -> 0.06): paired NEW_SHADING, DOWN, median_diff negative and at most -0.2, share_down above share_up",
      p_sh["verdict"] == "NEW_SHADING" and p_sh["median_diff"] <= -0.20 and p_sh["z"] <= -3 and p_sh["share_down"] > p_sh["share_up"])
check("5-minute: the block detector never calls the clearing 'down' or the new shading 'up' (direction), and is never 'no_change' next to a new shading", b_cl["verdict"] not in DOWNV and b_sh["verdict"] not in UPV and b_sh["verdict"] != "no_change")
LEAF_FALL = date(2026, 10, 5)
fall5 = scene(lambda d: 1.0 if d < LEAF_FALL else 0.0, 31, n=106, clear=0.40, d0=date(2026, 8, 1))
bf = block(fall5, lookback=60)
check("5-minute leaf fall (canopy 6 % -> 55 %, a step on 5 Oct): the abrupt-change detector says transmission_up in the first block after it", bf["verdict"] == "transmission_up" and bf["first_up_block"] is not None
      and date(2026, 10, 3) <= date.fromisoformat(bf["first_up_block"]) <= date(2026, 10, 8), str((bf["verdict"], bf["first_up_block"])))
down5 = scene(lambda d: 0.0 if d < LEAF_FALL else 1.0, 31, n=106, clear=0.40, d0=date(2026, 8, 1))
bdn = block(down5, lookback=60)
check("5-minute leaf-out (canopy 55 % -> 6 %, a step): the abrupt-change detector never says transmission_up, and never says no_change", bdn["verdict"] not in UPV and bdn["verdict"] != "no_change", str(bdn["verdict"]))
h_st, h_cl, h_sh = paired(to_hourly(stable5), CFGH), paired(to_hourly(clear5), CFGH), paired(to_hourly(shade5), CFGH)
print(f"  hourly paired: stable {h_st['verdict']}, clearing {h_cl['verdict']}, new shading {h_sh['verdict']} {h_sh['median_diff']}")
check("hourly means: the stable scene is never flagged; a clearing is never read as shading and never passed as NO_CHANGE; the new shading is NEW_SHADING (DOWN) or INSUFFICIENT_DATA, never UP, never NO_CHANGE",
      h_st["verdict"] in ("NO_CHANGE", "INSUFFICIENT_DATA") and h_cl["verdict"] in ("LEAF_DROP_OR_CLEARING", "INSUFFICIENT_DATA") and h_sh["verdict"] in ("NEW_SHADING", "INSUFFICIENT_DATA"))
check("hourly means: the planted new shading IS detected, DOWN, with the numbers (a big change on hourly data with enough matched pairs)", h_sh["verdict"] == "NEW_SHADING" and -0.6 <= h_sh["median_diff"] <= -0.15, str(h_sh))
check("the verdict carries the cell and pair counts, both windows and the level and rate diagnostics",
      all(k in p_cl for k in ("n_common_cells", "n_shaded_common_cells", "early_window", "late_window", "share_down", "detail", "se", "z", "diagnostic", "n_rate_pairs", "resolution", "material"))
      and p_cl["early_window"] == ["2026-10-04", "2026-10-25"] and p_cl["late_window"] == ["2026-10-25", "2026-11-15"] and p_cl["resolution"] == "5-minute" and h_cl["resolution"] == "hourly")
check("every paired verdict is one of the four named ones and every block verdict one of the four named ones",
      {p_st["verdict"], p_cl["verdict"], p_sh["verdict"], h_st["verdict"], h_cl["verdict"], h_sh["verdict"]} <= set(S.PAIRED_VERDICTS)
      and {b_st["verdict"], b_cl["verdict"], b_sh["verdict"], bf["verdict"], bdn["verdict"]} <= {"transmission_up", "transmission_down_suspected", "no_change", "insufficient_data"})
ev_up = R.confidence_evidence({}, season_verdicts={"pv1": b_cl["verdict"]}, paired_season={"pv1": p_cl})["criteria"]["no_leaf_season_shift"]
ev_dn = R.confidence_evidence({}, season_verdicts={"pv1": b_sh["verdict"]}, paired_season={"pv1": p_sh})["criteria"]["no_leaf_season_shift"]
ev_ok = R.confidence_evidence({}, season_verdicts={"pv1": b_st["verdict"]}, paired_season={"pv1": p_st})["criteria"]["no_leaf_season_shift"]
check("the evidence reads the redesigned verdicts: a clearing and a new shading are measured FAILs, a stable scene with both detectors quiet is a PASS", ev_up["status"] == "FAIL" and ev_dn["status"] == "FAIL" and ev_ok["status"] == "PASS")

# verdict assembly: the paired check combines its two views (level, rate) by a fixed rule; drive the rule with forged calls on a real, conclusive scene
real_call = S._season_call


def with_calls(c_lev: str, c_rate: str):
    seq = iter([c_lev, c_rate])
    S._season_call = lambda st, limit, p, min_new=None: next(seq)
    try:
        return paired(stable5)["verdict"]
    finally:
        S._season_call = real_call


check("verdict assembly: a detection needs one view and no contradiction from the other (up + quiet: UP; down + open: DOWN; up + down: INSUFFICIENT_DATA, not either)",
      with_calls("up", "quiet") == "LEAF_DROP_OR_CLEARING" and with_calls("open", "up") == "LEAF_DROP_OR_CLEARING" and with_calls("down", "open") == "NEW_SHADING" and with_calls("quiet", "down") == "NEW_SHADING"
      and with_calls("up", "down") == "INSUFFICIENT_DATA" and with_calls("down", "up") == "INSUFFICIENT_DATA")
check("verdict assembly: 'no change' needs BOTH views proven quiet (quiet + open, open + quiet, none + quiet are all INSUFFICIENT_DATA)",
      with_calls("quiet", "quiet") == "NO_CHANGE" and with_calls("quiet", "open") == "INSUFFICIENT_DATA" and with_calls("open", "quiet") == "INSUFFICIENT_DATA" and with_calls("none", "quiet") == "INSUFFICIENT_DATA"
      and with_calls("quiet", "none") == "INSUFFICIENT_DATA" and with_calls("open", "open") == "INSUFFICIENT_DATA")

# ------------------------------------------------------------------------------------------------ [4] weather
section("[4] weather: a cloudy or an all-cloudy record neither fakes a change nor passes a change quietly, and the weather of the two windows may differ")
cloudy_st = scene(lambda d: 0.5, 2, clear=0.2)
cloudy_cl = scene(lambda d: 0.5 if (d - PD0).days < 61 else 0.0, 2, clear=0.2)
allc_st = scene(lambda d: 0.5, 3, clear=0.0)
allc_cl = scene(lambda d: 0.5 if (d - PD0).days < 61 else 0.0, 3, clear=0.0)
cw = {n: (paired(s), block(s)) for n, s in (("cloudy_st", cloudy_st), ("cloudy_cl", cloudy_cl), ("allc_st", allc_st), ("allc_cl", allc_cl))}
print("  " + "; ".join(f"{n}: {p['verdict']} / {b['verdict']}" for n, (p, b) in cw.items()))
check("a mostly cloudy unchanged record (20 % clear days) is not flagged by either detector (a cloudy week is not a new shading)", all(v["verdict"] not in R.PAIRED_BAD for v in (cw["cloudy_st"][0], cw["allc_st"][0]))
      and all(v["verdict"] not in R.BLOCK_BAD for v in (cw["cloudy_st"][1], cw["allc_st"][1])))
check("a clearing under cloud is never read as a shading, and never passed as NO_CHANGE", all(cw[n][0]["verdict"] in ("LEAF_DROP_OR_CLEARING", "INSUFFICIENT_DATA") for n in ("cloudy_cl", "allc_cl")))
# the SAME clearing, but the late window is cloudier than the early one (weather differs between the windows)
rng_w = random.Random(11)
base = scene(lambda d: 0.5 if (d - PD0).days < 61 else 0.0, 7, clear=0.7)
cloud_late = [(t, w * (0.35 if t >= PASOF - 21 * 86400 + 0 and ((t // 86400) % 2 == 0) else 1.0)) for t, w in base]
dull_late = paired(cloud_late)
print(f"  clearing with every second late day at 35 % light: {dull_late['verdict']}")
check("a clearing whose late window is cloudier than the early one is never read as shading, and the stable scene with the same cloudy late window is not flagged either",
      dull_late["verdict"] in ("LEAF_DROP_OR_CLEARING", "INSUFFICIENT_DATA") and paired([(t, w * (0.35 if t >= PASOF - 21 * 86400 and ((t // 86400) % 2 == 0) else 1.0)) for t, w in stable5])["verdict"] in ("NO_CHANGE", "INSUFFICIENT_DATA"))
# changing weather does not fake an hourly detection either: a stable hourly scene with a very cloudy late window
hourly_cloudy = [(t, w * (0.4 if t >= PASOF - 21 * 86400 and ((t // 86400) % 3 != 0) else 1.0)) for t, w in to_hourly(stable5)]
check("hourly means of the stable scene with a much cloudier late window: not flagged", paired(hourly_cloudy, CFGH)["verdict"] in ("NO_CHANGE", "INSUFFICIENT_DATA") and block(hourly_cloudy, CFGH)["verdict"] not in R.BLOCK_BAD)

# ------------------------------------------------------------------------------------------------ [5] gradual transitions
section("[5] a gradual transition is never passed quietly and never read in the wrong direction")
ramp_fall = scene(lambda d: 1.0 - min(1.0, max(0.0, ((d - PD0).days - 20) / 40.0)), 4, clear=0.6)
ramp_out = scene(lambda d: min(1.0, max(0.0, ((d - PD0).days - 20) / 40.0)), 5, clear=0.6)
g = {n: (paired(s), block(s)) for n, s in (("fall", ramp_fall), ("out", ramp_out))}
g_h = {n: (paired(to_hourly(s), CFGH), block(to_hourly(s), CFGH)) for n, s in (("fall", ramp_fall), ("out", ramp_out))}
print("  5-minute: " + "; ".join(f"{n}: {p['verdict']} / {b['verdict']}" for n, (p, b) in g.items()) + " | hourly: " + "; ".join(f"{n}: {p['verdict']} / {b['verdict']}" for n, (p, b) in g_h.items()))
check("a leaf fall over 40 days (5-minute and hourly): the paired check is never NO_CHANGE and never NEW_SHADING (it is UP or INSUFFICIENT_DATA), the block detector never says transmission_down_suspected",
      all(res[0]["verdict"] in ("LEAF_DROP_OR_CLEARING", "INSUFFICIENT_DATA") and res[1]["verdict"] not in DOWNV for res in (g["fall"], g_h["fall"])))
check("a leaf-out over 40 days (5-minute and hourly): the paired check is never NO_CHANGE and never LEAF_DROP_OR_CLEARING (it is DOWN or INSUFFICIENT_DATA), the block detector never says transmission_up",
      all(res[0]["verdict"] in ("NEW_SHADING", "INSUFFICIENT_DATA") and res[1]["verdict"] not in UPV for res in (g["out"], g_h["out"])))
check("the season criterion on a transition is NOT PROVEN or FAIL, never PASS, whatever the block detector says (a quiet block detector next to an INSUFFICIENT paired check)",
      all(R.confidence_evidence({}, season_verdicts={"pv1": res[1]["verdict"]}, paired_season={"pv1": res[0]})["criteria"]["no_leaf_season_shift"]["status"] in ("FAIL", "INSUFFICIENT_DATA")
          for res in list(g.values()) + list(g_h.values())))

# ------------------------------------------------------------------------------------------------ [6] sparse evidence
section("[6] sparse, gappy and unusable inputs: INSUFFICIENT_DATA (NOT PROVEN), never a pass")
rng_s = random.Random(7)
sparse = [x for x in clear5 if rng_s.random() < 0.15]
late8 = [x for x in clear5 if x[0] > PASOF - 8 * 86400]
gappy = [x for x in stable5 if not ((x[0] // 86400) % 4 == 0)]
no_open = [(t, w) for t, w in stable5 if (t % 86400) < 6 * 3600]                      # only the early-morning hours of every day: no open-sky sample at all
cases = {"85 % of the samples dropped": sparse, "only the last 8 days": late8, "an empty record": [], "no open-sky hour on any day": no_open}
sp = {n: (paired(s), block(s), paired(to_hourly(s) if s else [], CFGH), block(to_hourly(s) if s else [], CFGH)) for n, s in cases.items()}
check("too little data: paired INSUFFICIENT_DATA with NO estimate (median_diff, se, share_up, share_down are None; the count is in the detail), block insufficient_data, 5-minute and hourly",
      all(p["verdict"] == "INSUFFICIENT_DATA" and p["median_diff"] is None and p["se"] is None and p["share_up"] is None and p["share_down"] is None and "common cells" in p["detail"]
          and b["verdict"] == "insufficient_data" and ph["verdict"] == "INSUFFICIENT_DATA" and ph["median_diff"] is None and bh["verdict"] == "insufficient_data" for p, b, ph, bh in sp.values()), str({n: v[0]["verdict"] for n, v in sp.items()}))
pg, bg = paired(gappy), block(gappy)
check("a record with every fourth day missing: no false detection, and no 'no change' stronger than the evidence (a verdict in the allowed set)", pg["verdict"] in ("NO_CHANGE", "INSUFFICIENT_DATA") and bg["verdict"] in ("no_change", "insufficient_data"))
ev_none = R.confidence_evidence({}, season_verdicts={"pv1": sp["an empty record"][1]["verdict"]}, paired_season={"pv1": sp["an empty record"][0]})["criteria"]["no_leaf_season_shift"]
ev_few = R.confidence_evidence({}, season_verdicts={"pv1": "no_change"}, paired_season={"pv1": sp["85 % of the samples dropped"][0]})["criteria"]["no_leaf_season_shift"]
check("the evidence: insufficient detectors are NOT PROVEN (INSUFFICIENT_DATA, 'NOT PROVEN' detail), never a PASS and never a measured FAIL; a block no_change next to an INSUFFICIENT paired check is still NOT PROVEN",
      ev_none["status"] == "INSUFFICIENT_DATA" and ev_few["status"] == "INSUFFICIENT_DATA" and ev_few["detail"].startswith("NOT PROVEN") and any("pv1" in q and "paired" in q for q in ev_few["problems"]))
bad_inputs = [(t, float("nan")) for t, _w in stable5[:2000]] + [(t, -1.0) for t, _w in stable5[2000:4000]]
check("a record of NaN and negative samples is INSUFFICIENT_DATA, not an error", paired(bad_inputs)["verdict"] == "INSUFFICIENT_DATA" and block(bad_inputs)["verdict"] == "insufficient_data")

# ------------------------------------------------------------------------------------------------ [7] leak-freedom, determinism, curtailment, thresholds
section("[7] leak-freedom, determinism, curtailment, and no PROPOSED threshold touched")
future = scene(lambda d: 0.5 if (d - PD0).days < 61 else 0.0, 1, n=PN + 14)
check("samples AFTER the as-of time change nothing (96 days of data give the same paired result and block result as the first 82)", paired(future) == paired(clear5) and block(future) == block(clear5))
check("... also when the later days are all clear while the window's days are all cloudy (they cannot move the sky factor or the selection)",
      paired(allc_cl + scene(lambda d: 0.5, 2, n=14, clear=1.0, d0=PD0 + timedelta(days=PN))) == paired(allc_cl))
check("determinism: two calls give identical results", paired(clear5) == paired(clear5) and block(clear5) == block(clear5) and paired(to_hourly(clear5), CFGH) == paired(to_hourly(clear5), CFGH))
curt = [(t, w, True) for t, w in clear5]
check("curtailed samples are skipped by both detectors: a record that is all curtailed is INSUFFICIENT_DATA", paired(curt)["verdict"] == "INSUFFICIENT_DATA" and block(curt)["verdict"] == "insufficient_data")
check("a shared sun cache does not change a result", S.detect_season_shift(clear5, PV1, LAT, LON, PASOF, CFG5, lookback_days=35, sun_cache=sun_c) == block(clear5))
check("the PROPOSED block of shade_report is untouched by the redesign (every value as agreed before it)",
      {k: R.PROPOSED[k] for k in ("min_validated_days", "p10_min_coverage", "p10_wilson_lower_min", "max_median_daily_error_pct", "max_forecast_age_h", "max_source_disagreement_pct", "min_path_coverage",
                                  "season_lookback_days", "min_go_decisions", "max_false_go", "paired_window_days", "paired_lookback_days", "min_hourly_atlas_days")}
      == {"min_validated_days": 60, "p10_min_coverage": 0.90, "p10_wilson_lower_min": 0.80, "max_median_daily_error_pct": 15.0, "max_forecast_age_h": 18.0, "max_source_disagreement_pct": 25.0,
          "min_path_coverage": 0.90, "season_lookback_days": 21, "min_go_decisions": 10, "max_false_go": 0, "paired_window_days": 21, "paired_lookback_days": 42, "min_hourly_atlas_days": 14})
check("the verdict vocabulary shade_report recognises is the one the detectors return", R.PAIRED_BAD == ("LEAF_DROP_OR_CLEARING", "NEW_SHADING") and R.PAIRED_NO_CHANGE == "NO_CHANGE"
      and R.BLOCK_BAD == ("transmission_up", "transmission_down_suspected") and R.BLOCK_NO_CHANGE == "no_change" and S.PAIRED_VERDICTS == ("LEAF_DROP_OR_CLEARING", "NEW_SHADING", "NO_CHANGE", "INSUFFICIENT_DATA"))


print("")
print(f"total {time.time() - T0:.0f} s")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASSED")
