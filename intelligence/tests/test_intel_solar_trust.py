#!/usr/bin/env python3
"""D4: the strict HIGH solar-confidence test (intelligence/solar_trust.py), tests H1 to H9, with H4, H8 and H9 in depth.
Synthetic days only (the fictional year 2030).

  [1] the shared thresholds and statistics equal the offline report tool's (they cannot drift)
  [2] each test on its own: PASS, FAIL and INSUFFICIENT_DATA, and the review points (M1 pass chance, M2 excellent persistence)
  [3] HIGH only when every test passes; the first blocker is named; a good day cannot buy back a missing test
  [4] no leakage (a day on or after the decision day is never read); leaf seasons; nothing raises
"""

from __future__ import annotations

import math
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import solar_trust as T  # noqa: E402
from intelligence.tools import shade_report as SR  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


TODAY = date(2030, 8, 20)                       # leaf-on season; the days before it from 12 Jun are leaf-on
GOOD_DECISION = T.DecisionDay(season=T.LEAF_ON, forecast_age_h=6.0, sources_kwh=(30.0, 32.0), rain_or_heavy_cloud=False,
                              shade_no_change=True, path_coverage=0.97)


def mk(i: int, *, ratio=1.0, p10=0.78, err=0.0, persistence_err=0.25, curtailed=0.05, go=None, go_wrong=None, load_ratio=0.9, p50=30.0) -> T.ScoredDay:
    """The day i days before TODAY (i = 1 is yesterday). actual = p50 x ratio x (1 + err)."""
    actual = p50 * ratio * (1.0 + err)
    return T.ScoredDay(day=TODAY - timedelta(days=i), leaf_season=T.LEAF_ON, forecast_p50_kwh=p50, forecast_p10_kwh=p50 * p10, actual_kwh=actual,
                       persistence_kwh=actual * (1.0 + persistence_err), curtailed_share=curtailed, go=go, go_wrong=go_wrong,
                       load_p90_kwh=20.0, load_actual_kwh=20.0 * load_ratio)


def honest(n=70, **kw):
    """n honest days: the actual swings a few percent around the forecast, the persistence guess is worse."""
    swing = (0.06, -0.05, 0.03, -0.07, 0.02, -0.03, 0.05, -0.02)
    return [mk(i, err=swing[i % len(swing)], **kw) for i in range(1, n + 1)]


def go_days(n_right=10, n_wrong=0, start=1):
    out = []
    for k in range(n_right):
        out.append(mk(start + k, err=0.03, go=True, go_wrong=False))
    for k in range(n_wrong):
        out.append(mk(start + n_right + k, err=0.03, go=True, go_wrong=True))
    return out


def merge(base, extra):
    by = {d.day: d for d in base}
    for d in extra:
        by[d.day] = d
    return sorted(by.values(), key=lambda d: d.day)


def status(v: T.TrustVerdict, name: str) -> str:
    return v.criteria[name]["status"]


section("[1] shared thresholds and statistics")
shared = ("min_validated_days", "p10_min_coverage", "p10_wilson_lower_min", "max_median_daily_error_pct", "max_forecast_age_h",
          "max_source_disagreement_pct", "min_path_coverage", "uncurtailed_share_max", "bias_ratio_low", "bias_ratio_high")
check("every shared threshold equals tools/shade_report.PROPOSED", all(T.PROPOSED[k] == SR.PROPOSED[k] for k in shared),
      str([k for k in shared if T.PROPOSED[k] != SR.PROPOSED[k]]))
check("wilson_lower equals the report tool's over a grid", all(abs(T.wilson_lower(k, n) - SR.wilson_lower(k, n)) < 1e-12
                                                               for n in (1, 5, 10, 29, 60, 100) for k in range(0, n + 1)))
check("median_upper_bound equals the report tool's", all(T.median_upper_bound(xs) == SR.median_upper_bound(xs) for xs in (
    [1.0, 2.0, 3.0], list(range(1, 12)), [3.0] * 8, [9.0, 1.0, 5.0, 7.0, 2.0, 8.0, 4.0, 6.0, 3.0, 10.0])))
check("the leaf seasons follow the proposed dates (the year is ignored)", T.leaf_season_of(date(2030, 7, 1)) == T.LEAF_ON
      and T.leaf_season_of(date(2031, 7, 1)) == T.LEAF_ON and T.leaf_season_of(date(2030, 12, 25)) == T.LEAF_OFF
      and T.leaf_season_of(date(2030, 2, 1)) == T.LEAF_OFF and T.leaf_season_of(date(2030, 5, 1)) == T.TRANSITION
      and T.leaf_season_of(date(2030, 10, 25)) == T.TRANSITION)

section("[2] each test")
v = T.assess(honest(70), TODAY, GOOD_DECISION)
check("H1: 70 same-season days pass", status(v, T.CRITERIA[0]) == T.PASS)
check("H1: 59 days are not enough, 60 are", status(T.assess(honest(59), TODAY, GOOD_DECISION), T.CRITERIA[0]) == T.INSUFFICIENT
      and status(T.assess(honest(60), TODAY, GOOD_DECISION), T.CRITERIA[0]) == T.PASS)
other = [T.ScoredDay(**{**d.__dict__, "leaf_season": T.LEAF_OFF}) for d in honest(70)]
check("H1: days of another leaf season do not count", status(T.assess(other, TODAY, GOOD_DECISION), T.CRITERIA[0]) == T.INSUFFICIENT)
check("H1: a decision day in transition restarts the count", status(T.assess(honest(70), TODAY, T.DecisionDay(**{**GOOD_DECISION.__dict__, "season": T.TRANSITION})),
                                                                   T.CRITERIA[0]) == T.INSUFFICIENT)
check("H1: a day with no actual or no forecast is not scored", status(T.assess(honest(59) + [T.ScoredDay(day=TODAY - timedelta(days=80), leaf_season=T.LEAF_ON)],
                                                                       TODAY, GOOD_DECISION), T.CRITERIA[0]) == T.INSUFFICIENT)
check("H1: the same day twice is counted once", status(T.assess(honest(59) + [honest(59)[0]], TODAY, GOOD_DECISION), T.CRITERIA[0]) == T.INSUFFICIENT)

# H2: the cautious bound
def with_misses(n_days, n_miss):
    ds = honest(n_days)
    out = []
    for i, d in enumerate(ds):
        out.append(mk(i + 1, err=-0.45) if i < n_miss else d)           # actual 45 % below forecast: far under the p10 bound (0.78)
    return out
check("H2: the bound holding on all days passes", status(v, T.CRITERIA[1]) == T.PASS)
held54 = T.assess(with_misses(60, 6), TODAY, GOOD_DECISION)
exp54 = T.wilson_lower(54, 60) >= 0.80 and 54 / 60 >= 0.90
check("H2: 54 of 60 is judged by both the share and the Wilson bound together", (status(held54, T.CRITERIA[1]) == T.PASS) == exp54,
      f"wilson={T.wilson_lower(54, 60):.3f}")
check("H2: 50 of 60 fails", status(T.assess(with_misses(60, 10), TODAY, GOOD_DECISION), T.CRITERIA[1]) == T.FAIL)
check("H2: a cautious bound that is missing leaves the test unproven", status(T.assess([T.ScoredDay(**{**d.__dict__, "forecast_p10_kwh": None}) for d in honest(70)],
                                                                                 TODAY, GOOD_DECISION), T.CRITERIA[1]) == T.INSUFFICIENT)
check("H2 (M1): the chance that an honest forecast passes is published and rises with the honesty",
      0 < T.pass_chance(60, 0.90) < T.pass_chance(60, 0.95) < T.pass_chance(60, 0.98) <= 1.0 and T.pass_chance(60, 1.0) == 1.0
      and any("M1" in n for n in v.notes))
check("H2 (M1): zero wrong in n is p to the n", abs(T.pass_chance_zero_wrong(29, 0.95) - 0.95 ** 29) < 1e-12 and T.pass_chance_zero_wrong(0, 0.9) == 0.0)

# H3
check("H3: honest forecasts pass", status(v, T.CRITERIA[2]) == T.PASS)
check("H3: a 30 percent median error fails", status(T.assess([mk(i, err=(0.3 if i % 2 else -0.3), p10=0.4) for i in range(1, 71)],
                                                       TODAY, GOOD_DECISION), T.CRITERIA[2]) == T.FAIL)
check("H3: a forecast that is 30 percent too high every day fails on bias", status(T.assess(honest(70, ratio=0.7, p10=0.5), TODAY, GOOD_DECISION), T.CRITERIA[2]) == T.FAIL)
check("H3: one that is 40 percent too low fails on bias", status(T.assess(honest(70, ratio=1.4, p10=0.5), TODAY, GOOD_DECISION), T.CRITERIA[2]) == T.FAIL)

# H3 (review SC-7): a day that made nothing against a forecast of some sun is a very large error, never dropped from the list
def zero_days(n_zero, n=70):
    out = honest(n)
    for i in range(n_zero):
        d = out[i]
        out[i] = T.ScoredDay(**{**d.__dict__, "actual_kwh": 0.0, "persistence_kwh": 0.0})
    return out
check("H3 (SC-7): 30 of 70 days with zero sun against a forecast of 30 kWh fail H3, which the old list (zero days dropped) would have passed",
      status(T.assess(zero_days(30), TODAY, GOOD_DECISION), T.CRITERIA[2]) == T.FAIL
      and T.assess(zero_days(30), TODAY, GOOD_DECISION).criteria[T.CRITERIA[2]]["value"]["median_abs_pct_upper95"] == T.PROPOSED["error_cap_pct"],
      str(T.assess(zero_days(30), TODAY, GOOD_DECISION).criteria[T.CRITERIA[2]]["value"]))
dropped = [100.0 * abs(d.forecast_p50_kwh - d.actual_kwh) / d.actual_kwh for d in zero_days(30) if d.actual_kwh > 0]
check("H3 (SC-7): the same days with the zero days left out of the list (the first version) would have passed, so the test is meaningful",
      T.median_upper_bound(dropped) is not None and T.median_upper_bound(dropped) <= T.PROPOSED["max_median_daily_error_pct"], str(T.median_upper_bound(dropped)))
check("H3 (SC-7): the error stays printable as JSON (capped, never infinite)", all(math.isfinite(T.assess(zero_days(k), TODAY, GOOD_DECISION).criteria[T.CRITERIA[2]]["value"]["median_abs_pct_upper95"])
                                                                            for k in (5, 30, 60)))
check("H3 (SC-7): a few zero days among many honest ones do not fail it", status(T.assess(zero_days(3), TODAY, GOOD_DECISION), T.CRITERIA[2]) == T.PASS)

# H4
def h4_days(mae_forecast, mae_persistence, n=14, mean=30.0):
    ds = honest(70)
    out = list(ds)
    for i in range(1, n + 1):
        a = mean
        out[i - 1] = T.ScoredDay(day=TODAY - timedelta(days=i), leaf_season=T.LEAF_ON, forecast_p50_kwh=a + (mae_forecast if i % 2 else -mae_forecast),
                                 forecast_p10_kwh=a * 0.4, actual_kwh=a, persistence_kwh=a + (mae_persistence if i % 2 else -mae_persistence),
                                 curtailed_share=0.05, load_p90_kwh=20.0, load_actual_kwh=18.0)
    return out
check("H4: a forecast clearly better than persistence passes", status(T.assess(h4_days(1.0, 4.0), TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.PASS)
check("H4: a forecast at 0.875 x persistence passes, one at 0.925 x fails (the margin is 0.9)", status(T.assess(h4_days(3.5, 4.0), TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.PASS
      and status(T.assess(h4_days(3.7, 4.0), TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.FAIL)
check("H4: worse than persistence fails", status(T.assess(h4_days(4.0, 2.0), TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.FAIL)
check("H4 (M2): when persistence is itself excellent a forecast no worse than 1.1 x it passes; a worse one does not",
      status(T.assess(h4_days(1.0, 1.0), TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.PASS
      and status(T.assess(h4_days(1.5, 1.0), TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.FAIL)
few = honest(70)
for i in range(7, 70):                           # only 7 days carry a persistence estimate
    few[i] = T.ScoredDay(**{**few[i].__dict__, "persistence_kwh": None})
check("H4: fewer than 8 comparable days is unproven, never a pass", status(T.assess(few, TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.INSUFFICIENT)
check("H4: only the newest 14 comparable days are judged (older bad days do not count)", status(T.assess(
    [d for d in h4_days(1.0, 4.0)][:14] + [T.ScoredDay(**{**d.__dict__, "forecast_p50_kwh": d.actual_kwh * 1.9}) for d in h4_days(1.0, 4.0)[14:]], TODAY, GOOD_DECISION),
    T.CRITERIA[3]) == T.PASS)

# H4 (review SC-3): the comparable days must be RECENT by the calendar, not just the newest rows
def h4_only(first, last, n=70):
    """honest days, but only the days first..last before TODAY carry a persistence estimate."""
    out = []
    for d in honest(n):
        k = (TODAY - d.day).days
        out.append(d if first <= k <= last else T.ScoredDay(**{**d.__dict__, "persistence_kwh": None}))
    return out
check("H4 (SC-3): 14 comparable days from 14 to 27 days ago have 8 inside the 21-day span: judged, and pass", status(T.assess(h4_only(14, 27), TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.PASS)
check("H4 (SC-3): the same 14 days from 15 to 28 days ago have only 7 inside the span: unproven", status(T.assess(h4_only(15, 28), TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.INSUFFICIENT
      and "last 21 days" in T.assess(h4_only(15, 28), TODAY, GOOD_DECISION).criteria[T.CRITERIA[3]]["detail"])
check("H4 (SC-3): comparable days from 60 to 73 days ago are not recent, however good: unproven", status(T.assess(h4_only(55, 69), TODAY, GOOD_DECISION), T.CRITERIA[3]) == T.INSUFFICIENT)


def shifted(offset, n=70):
    """honest days whose newest is `offset` + 1 days old (a notebook that stopped), a good decision day today."""
    swing = (0.06, -0.05, 0.03, -0.07, 0.02, -0.03, 0.05, -0.02)
    return [mk(i + offset, err=swing[i % len(swing)]) for i in range(1, n + 1)]
stale = merge(shifted(340), go_days(12, start=345))
vs = T.assess(stale, TODAY, GOOD_DECISION)
check("SC-3: 70 good days whose newest is 341 days old are NOT HIGH (the first version said HIGH)", vs.label == T.NOT_HIGH, f"{vs.label} {vs.first_blocker_text}")
check("SC-3: H1 to H3 still count the earlier days (as documented) and H4 and H9 are unproven for lack of recent days",
      status(vs, T.CRITERIA[0]) == T.PASS and status(vs, T.CRITERIA[2]) == T.PASS and status(vs, T.CRITERIA[3]) == T.INSUFFICIENT and status(vs, T.CRITERIA[8]) == T.INSUFFICIENT)
check("SC-3: the same record with its days moved up to yesterday is HIGH, so the age is the only difference",
      T.assess(merge(honest(70), go_days(12)), TODAY, GOOD_DECISION).label == T.HIGH)
check("SC-3: a week-old record is still judged (the span has room)", T.assess(merge(shifted(7), go_days(12, start=10)), TODAY, GOOD_DECISION).label == T.HIGH)

# H5
def dec(**kw):
    return T.DecisionDay(**{**GOOD_DECISION.__dict__, **kw})
check("H5: a fresh forecast, two agreeing sources and no rain pass", status(v, T.CRITERIA[4]) == T.PASS)
for name, kw, want in (("old forecast", dict(forecast_age_h=19.0), T.FAIL), ("age missing", dict(forecast_age_h=None), T.INSUFFICIENT),
                       ("one source", dict(sources_kwh=(30.0,)), T.INSUFFICIENT), ("sources disagree", dict(sources_kwh=(20.0, 40.0)), T.FAIL),
                       ("rain expected", dict(rain_or_heavy_cloud=True), T.FAIL), ("rain flag missing", dict(rain_or_heavy_cloud=None), T.INSUFFICIENT),
                       ("source NaN", dict(sources_kwh=(30.0, float("nan"))), T.INSUFFICIENT)):
    check(f"H5: {name} -> {want}", status(T.assess(honest(70), TODAY, dec(**kw)), T.CRITERIA[4]) == want)
check("H5: a measured fault outranks a missing item", status(T.assess(honest(70), TODAY, dec(forecast_age_h=30.0, rain_or_heavy_cloud=None)), T.CRITERIA[4]) == T.FAIL)

# H6
for name, kw, want in (("no change, known path", {}, T.PASS), ("shade change flagged", dict(shade_no_change=False), T.FAIL),
                       ("shade unknown", dict(shade_no_change=None), T.INSUFFICIENT), ("path 80 percent", dict(path_coverage=0.8), T.FAIL),
                       ("path missing", dict(path_coverage=None), T.INSUFFICIENT), ("path 1.4 (not a share)", dict(path_coverage=1.4), T.INSUFFICIENT)):
    check(f"H6: {name} -> {want}", status(T.assess(honest(70), TODAY, dec(**kw)), T.CRITERIA[5]) == want)

# H7
check("H7: 70 unclipped days with a real signal pass", status(v, T.CRITERIA[6]) == T.PASS)
check("H7: no held-back signal at all is unproven (the 5-minute record has not run)", status(T.assess([T.ScoredDay(**{**d.__dict__, "curtailed_share": None}) for d in honest(70)],
                                                                                              TODAY, GOOD_DECISION), T.CRITERIA[6]) == T.INSUFFICIENT)
check("H7: days with much held back do not count", status(T.assess(honest(70, curtailed=0.5), TODAY, GOOD_DECISION), T.CRITERIA[6]) == T.INSUFFICIENT)
check("H7: exactly 20 percent still counts", status(T.assess(honest(70, curtailed=0.20), TODAY, GOOD_DECISION), T.CRITERIA[6]) == T.PASS)

# H8
base70 = honest(70)
check("H8: ten graded go decisions, none wrong, pass at stage 2", status(T.assess(merge(base70, go_days(10)), TODAY, GOOD_DECISION), T.CRITERIA[7]) == T.PASS)
check("H8: nine are not enough", status(T.assess(merge(base70, go_days(9)), TODAY, GOOD_DECISION), T.CRITERIA[7]) == T.INSUFFICIENT)
check("H8: stage 3 needs 29: ten or 28 are not enough, 29 are", status(T.assess(merge(base70, go_days(10)), TODAY, GOOD_DECISION, stage=3), T.CRITERIA[7]) == T.INSUFFICIENT
      and status(T.assess(merge(base70, go_days(28)), TODAY, GOOD_DECISION, stage=3), T.CRITERIA[7]) == T.INSUFFICIENT
      and status(T.assess(merge(base70, go_days(29)), TODAY, GOOD_DECISION, stage=3), T.CRITERIA[7]) == T.PASS)
check("H8: one wrong go among many fails, at either stage", status(T.assess(merge(base70, go_days(12, 1, start=2)), TODAY, GOOD_DECISION), T.CRITERIA[7]) == T.FAIL
      and status(T.assess(merge(base70, go_days(40, 1, start=2)), TODAY, GOOD_DECISION, stage=3), T.CRITERIA[7]) == T.FAIL)
old_wrong = [mk(400, go=True, go_wrong=True)]
check("H8: a wrong go older than the window and the cooldown no longer counts", status(T.assess(merge(base70 + old_wrong, go_days(10)), TODAY, GOOD_DECISION), T.CRITERIA[7]) == T.PASS)
mid_wrong = [mk(100, go=True, go_wrong=True)]
check("H8: a wrong go inside the window still fails even after the cooldown", status(T.assess(merge(base70 + mid_wrong, go_days(10)), TODAY, GOOD_DECISION), T.CRITERIA[7]) == T.FAIL)
ungraded = go_days(10) + [mk(30, go=True, go_wrong=None)]
r8 = T.assess(merge(base70, ungraded), TODAY, GOOD_DECISION)
check("H8: one old go that was never graded among eleven is not counted as right (and stays under the share limit)", status(r8, T.CRITERIA[7]) == T.PASS and r8.criteria[T.CRITERIA[7]]["value"]["graded"] == 10)
# review SC-3: missing grades are not invisible
many = T.assess(merge(base70, go_days(10) + [mk(30 + k, go=True, go_wrong=None) for k in range(60)]), TODAY, GOOD_DECISION)
check("H8 (SC-3): 10 graded and 60 old ungraded go decisions is unproven, never HIGH (the first version passed it)", status(many, T.CRITERIA[7]) == T.INSUFFICIENT
      and many.label == T.NOT_HIGH and many.criteria[T.CRITERIA[7]]["value"]["ungraded_old"] == 60 and "never graded" in many.criteria[T.CRITERIA[7]]["detail"], str(many.criteria[T.CRITERIA[7]]))
check("H8 (SC-3): 18 graded and 2 old ungraded is exactly 10 percent and passes; 18 and 3 is over it and does not",
      status(T.assess(merge(base70, go_days(18) + [mk(30 + k, go=True, go_wrong=None) for k in range(2)]), TODAY, GOOD_DECISION), T.CRITERIA[7]) == T.PASS
      and status(T.assess(merge(base70, go_days(18) + [mk(30 + k, go=True, go_wrong=None) for k in range(3)]), TODAY, GOOD_DECISION), T.CRITERIA[7]) == T.INSUFFICIENT)
fresh_ung = go_days(10, start=3) + [mk(1, go=True, go_wrong=None), mk(2, go=True, go_wrong=None)]
check("H8 (SC-3): yesterday's and the day before's go are given time to be graded (2 days), so they do not count against it",
      status(T.assess(merge(base70, fresh_ung), TODAY, GOOD_DECISION), T.CRITERIA[7]) == T.PASS)
low_need = {"go_min_stage2": 5}
three = T.assess(merge(base70, go_days(8, start=4) + [mk(3, go=True, go_wrong=None)]), TODAY, GOOD_DECISION, thresholds=low_need)
two = T.assess(merge(base70, go_days(8, start=4) + [mk(2, go=True, go_wrong=None)]), TODAY, GOOD_DECISION, thresholds=low_need)
check("H8 (SC-3): the grace is exactly 2 days: a go 3 days old and still ungraded counts (1 in 9 is over the 10 percent), one 2 days old does not",
      status(three, T.CRITERIA[7]) == T.INSUFFICIENT and "never graded" in three.criteria[T.CRITERIA[7]]["detail"] and status(two, T.CRITERIA[7]) == T.PASS,
      f"{three.criteria[T.CRITERIA[7]]} {two.criteria[T.CRITERIA[7]]}")
check("H8 (SC-3): a wrong go still outranks the ungraded count", status(T.assess(merge(base70, go_days(12, 1, start=2) + [mk(30 + k, go=True, go_wrong=None) for k in range(40)]), TODAY,
                                                                                 GOOD_DECISION), T.CRITERIA[7]) == T.FAIL)
check("H8: a wrong go blocks HIGH for the whole 365-day window, and the text says so (review SC-7)",
      "365 days" in T.assess(merge(base70 + mid_wrong, go_days(10)), TODAY, GOOD_DECISION).criteria[T.CRITERIA[7]]["detail"]
      and "30 days" not in T.assess(merge(base70 + mid_wrong, go_days(10)), TODAY, GOOD_DECISION).criteria[T.CRITERIA[7]]["detail"])
check("H8: days with no go are not decisions", status(T.assess(merge(base70, [mk(i, go=False, go_wrong=None) for i in range(1, 15)]), TODAY, GOOD_DECISION),
                                                  T.CRITERIA[7]) == T.INSUFFICIENT)
check("H8 (M1): the chance that a good forecast passes zero-wrong is in the notes", any("go decisions that are each right" in n for n in
                                                                                     T.assess(merge(base70, go_days(3)), TODAY, GOOD_DECISION).notes))

# H9
check("H9: house use under its planning value on every day passes", status(v, T.CRITERIA[8]) == T.PASS)
check("H9: 25 of the last 30 days is 83 percent: fails", status(T.assess(merge(base70, [mk(i, load_ratio=1.2) for i in range(1, 6)]), TODAY, GOOD_DECISION), T.CRITERIA[8]) == T.FAIL)
check("H9: 27 of 30 is exactly 90 percent: passes", status(T.assess(merge(base70, [mk(i, load_ratio=1.2) for i in range(1, 4)]), TODAY, GOOD_DECISION), T.CRITERIA[8]) == T.PASS)
def h9_only(first, last, n=70):
    """honest days, but only the days first..last before TODAY carry a house-use planning value."""
    out = []
    for d in honest(n):
        k = (TODAY - d.day).days
        out.append(d if first <= k <= last else T.ScoredDay(**{**d.__dict__, "load_p90_kwh": None, "load_actual_kwh": None}))
    return out
check("H9 (SC-3): 26 days from 20 to 45 days ago are inside the 45-day span and judged", status(T.assess(h9_only(20, 49), TODAY, GOOD_DECISION), T.CRITERIA[8]) == T.PASS)
check("H9 (SC-3): 30 days from 40 to 69 days ago have only 6 inside the span: unproven, however honest",
      status(T.assess(h9_only(40, 69), TODAY, GOOD_DECISION), T.CRITERIA[8]) == T.INSUFFICIENT and "last 45 days" in T.assess(h9_only(40, 69), TODAY, GOOD_DECISION).criteria[T.CRITERIA[8]]["detail"])
check("H9 (SC-3): old days that broke the planning value do not count either (only the span is judged)",
      status(T.assess(merge(h9_only(1, 30), [mk(i, load_ratio=1.5) for i in range(55, 70)]), TODAY, GOOD_DECISION), T.CRITERIA[8]) == T.PASS)
check("H9: fewer than 20 days is unproven", status(T.assess([d for d in honest(70)][:15], TODAY, GOOD_DECISION), T.CRITERIA[8]) == T.INSUFFICIENT)

section("[3] HIGH only when every test passes")
allgood = merge(honest(70), go_days(12))
vh = T.assess(allgood, TODAY, GOOD_DECISION)
check("every test passing is HIGH, with no blocker", vh.label == T.HIGH and vh.high and vh.first_blocker is None and vh.failed == () and vh.not_proven == (),
      str(vh.first_blocker_text))
check("the planning label is HIGH only for a HIGH verdict", T.label_for_planning(vh) == T.HIGH and T.label_for_planning(None) == T.NOT_HIGH
      and T.label_for_planning("HIGH") == T.NOT_HIGH and T.label_for_planning(T.assess([], TODAY)) == T.NOT_HIGH)
spoil = {
    T.CRITERIA[0]: (honest(40) + go_days(12), GOOD_DECISION), T.CRITERIA[1]: (merge(with_misses(70, 12), go_days(12, start=20)), GOOD_DECISION),
    T.CRITERIA[2]: (merge(honest(70, ratio=0.7, p10=0.5), go_days(12)), GOOD_DECISION), T.CRITERIA[3]: (merge(h4_days(4.0, 2.0), go_days(12, start=20)), GOOD_DECISION),
    T.CRITERIA[4]: (allgood, dec(rain_or_heavy_cloud=True)), T.CRITERIA[5]: (allgood, dec(shade_no_change=False)),
    T.CRITERIA[6]: (merge(honest(70, curtailed=0.6), go_days(12)), GOOD_DECISION), T.CRITERIA[7]: (merge(honest(70), go_days(12, 1, start=2)), GOOD_DECISION),
    T.CRITERIA[8]: (merge(honest(70, load_ratio=1.3), go_days(12)), GOOD_DECISION),
}
for crit, (ds, dc) in spoil.items():
    vv = T.assess(ds, TODAY, dc)
    check(f"one spoiled test ({crit}) makes it NOT_HIGH and is named", vv.label == T.NOT_HIGH and crit in (vv.failed + vv.not_proven) and vv.first_blocker is not None
          and vv.first_blocker_text, f"{vv.label} {vv.failed} {vv.not_proven}")
check("the first blocker is the first test in order that is not met", T.assess(merge(honest(70, ratio=0.7, p10=0.5), go_days(12)), TODAY,
                                                                               dec(rain_or_heavy_cloud=True)).first_blocker == T.CRITERIA[2])
check("nothing known at all is NOT_HIGH with everything unproven", T.assess([], TODAY).label == T.NOT_HIGH and len(T.assess([], TODAY).not_proven) >= 7)
def _stage_refused() -> bool:
    try:
        T.assess(honest(70), TODAY, GOOD_DECISION, stage=1)
    except ValueError:
        return True
    return False


check("a stage other than 2 or 3 is refused", _stage_refused())

section("[4] no leakage, and nothing raises")
leak = merge(honest(70) + go_days(12), [mk(0, go=True, go_wrong=True), T.ScoredDay(day=TODAY + timedelta(days=3), leaf_season=T.LEAF_ON, go=True, go_wrong=True)])
check("a day on or after the decision day is never read", T.assess(leak, TODAY, GOOD_DECISION).label == T.HIGH
      and T.assess(leak, TODAY, GOOD_DECISION).n_days == T.assess(allgood, TODAY, GOOD_DECISION).n_days)
junk = [None, 3, "x", {"day": 1}, T.ScoredDay(day=date(2030, 7, 1), forecast_p50_kwh=float("nan"), actual_kwh=float("inf"), forecast_p10_kwh=-1.0, persistence_kwh="a",
                                              curtailed_share=7.0, load_p90_kwh=0.0, load_actual_kwh=float("nan"), go="yes", go_wrong=3)]
try:
    vj = T.assess(junk + honest(70), TODAY, GOOD_DECISION)
    ok = vj.label in (T.HIGH, T.NOT_HIGH)
except Exception as exc:  # noqa: BLE001
    ok = False
    print("   raised", type(exc).__name__, exc)
check("junk rows are ignored, nothing raises", ok)
check("a decision of the wrong type is treated as nothing supplied", T.assess(honest(70), TODAY, "good").label == T.NOT_HIGH)
check("the verdict carries the version and the stage", vh.version == T.TRUST_VERSION and vh.stage == 2 and T.assess(allgood, TODAY, GOOD_DECISION, stage=3).stage == 3)
src = Path(T.__file__).read_text(encoding="utf-8")
check("no clock, file or network in the test", all(w not in src for w in ("datetime.now", "time.time", "open(", "import os", "requests", "socket", "date.today")))

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
