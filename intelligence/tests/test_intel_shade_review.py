#!/usr/bin/env python3
"""Fixes and pins from the independent review of the shade tooling fixes (findings SL-01 .. SL-09; synthetic data only, illustrative 52 N / 0 E).

  SL-01  the season criterion cannot PASS on an inconclusive or incomplete check (paired-only input, missing arrays, unknown verdicts)
  SL-02  the forecast bias is judged per calendar month as well as overall (opposite monthly biases no longer cancel)
  SL-03  pins for numbers and verdicts the owner reads (found by single-line mutation: 30 of 51 mutants survived the first suites)
  SL-04  the hourly minimum-days gate keeps a coverage FAIL and never skips on missing or non-finite inputs
  SL-05  "enough un-curtailed days" cannot pass vacuously (needs the exporter's curtailment declaration or an observed flag); excluded days do not count
  SL-06  the number of correction pairs dropped by the curtailment exclusion is reported, out-of-range days included
  SL-07  hourly start percentiles are never finer than the data; "two consecutive samples" means consecutive in TIME
  SL-08  an orientation fit whose best candidate (or candidate region) touches the edge of the search grid is NOT_IDENTIFIABLE
  SL-09  the CLI can set max_curtailed_share and reads the exporter's curtailment declaration
  RC-01..04  follow-ups of the independent re-check: the not-configured wording, array names of mixed types, flag_seen only a real True, the side of the band in the bias warning
  r8  owner decision (season criterion): a PASS needs a conclusive block-detector no_change AND a conclusive paired NO_CHANGE on every array; a paired INSUFFICIENT_DATA (or a missing
      paired check) is NOT PROVEN, a detection is a measured FAIL; the evidence lists `failed` and `not_proven` apart; thresholds unchanged
Each section runs on its own, so one failing section does not hide the others. Offline, seeded.
Run: python -I -B -X utf8 intelligence/tests/test_intel_shade_review.py"""

from __future__ import annotations

import contextlib
import inspect
import io
import json
import math
import sys
import tempfile
import traceback
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from _shade_synth import LAT, LON, PV1, PV2, TZ, UTC, generate, to_hourly, utc_ts  # noqa: E402
from intelligence import shade as S  # noqa: E402
from intelligence.timeutil import zone  # noqa: E402
import shade_report as R  # noqa: E402

FAILURES: list[str] = []
SECTIONS = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(fn):
    SECTIONS.append(fn)
    return fn


CFG5 = S.ShadeConfig()
CFGH = S.ShadeConfig.for_interval(3600)
ZONE = zone(TZ)


# ====================================================================================================== SL-01
@section
def sl01_season_criterion():
    print("\n== SL-01 season criterion: an inconclusive or incomplete check never passes")
    ce = lambda bt=None, **kw: R.confidence_evidence(bt or {}, **kw)["criteria"]["no_leaf_season_shift"]
    st = lambda **kw: ce(**kw)["status"]
    P = lambda v: {"verdict": v, "median_diff": 0.0, "share_up": 0.0, "share_down": 0.0, "n_common_cells": 30}
    ND = "no_change"
    check("only paired supplied, paired NO_CHANGE: INSUFFICIENT_DATA (the block detector never ran)", st(paired_season={"pv1": P("NO_CHANGE")}) == "INSUFFICIENT_DATA")
    check("only paired supplied, paired INSUFFICIENT_DATA: INSUFFICIENT_DATA", st(paired_season={"pv1": P("INSUFFICIENT_DATA")}) == "INSUFFICIENT_DATA")
    check("an EMPTY season_verdicts with a paired block: INSUFFICIENT_DATA", st(season_verdicts={}, paired_season={"pv1": P("NO_CHANGE")}) == "INSUFFICIENT_DATA")
    check("paired NO_CHANGE with no block verdict for that array: INSUFFICIENT_DATA", st(season_verdicts={"pv2": ND}, paired_season={"pv1": P("NO_CHANGE"), "pv2": P("NO_CHANGE")}) == "INSUFFICIENT_DATA")
    check("an array missing from the paired input: INSUFFICIENT_DATA", st(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P("NO_CHANGE")}) == "INSUFFICIENT_DATA")
    c = ce(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P("NO_CHANGE")})
    check("... and the criterion names the array and what is missing", any("pv2" in p and "paired" in p for p in c["problems"]), str(c.get("problems")))
    c = ce(season_verdicts={"pv1": ND}, paired_season={"pv1": P("NO_CHANGE"), "pv2": P("NO_CHANGE")})
    check("an array missing from the block detector input: named too", st(season_verdicts={"pv1": ND}, paired_season={"pv1": P("NO_CHANGE"), "pv2": P("NO_CHANGE")}) == "INSUFFICIENT_DATA"
          and any("pv2" in p and "block" in p for p in c["problems"]), str(c.get("problems")))
    check("a paired dict without a verdict: INSUFFICIENT_DATA", st(season_verdicts={"pv1": ND}, paired_season={"pv1": {}}) == "INSUFFICIENT_DATA")
    check("a paired entry that is not a mapping: INSUFFICIENT_DATA", st(season_verdicts={"pv1": ND}, paired_season={"pv1": None}) == "INSUFFICIENT_DATA"
          and st(season_verdicts={"pv1": ND}, paired_season={"pv1": "NO_CHANGE"}) == "INSUFFICIENT_DATA")
    check("an unknown paired verdict string: INSUFFICIENT_DATA", st(season_verdicts={"pv1": ND}, paired_season={"pv1": P("MAYBE")}) == "INSUFFICIENT_DATA"
          and st(season_verdicts={"pv1": ND}, paired_season={"pv1": P("no_change")}) == "INSUFFICIENT_DATA")
    check("an unknown block-detector verdict string (with or without a paired block): INSUFFICIENT_DATA",
          st(season_verdicts={"pv1": "garbage"}) == "INSUFFICIENT_DATA" and st(season_verdicts={"pv1": "garbage"}, paired_season={"pv1": P("NO_CHANGE")}) == "INSUFFICIENT_DATA"
          and st(season_verdicts={"pv1": None}) == "INSUFFICIENT_DATA")
    # owner decision r8, deliberate reversal: this used to be PASS (the documented exception: the paired check only adds detections). A paired check that could not run is NOT PROVEN.
    check("a conclusive block verdict and a paired INSUFFICIENT_DATA: INSUFFICIENT_DATA = NOT PROVEN (r8; the old documented exception, PASS, is removed)",
          st(season_verdicts={"pv1": ND}, paired_season={"pv1": P("INSUFFICIENT_DATA")}) == "INSUFFICIENT_DATA")
    check("an inconclusive block verdict and a paired NO_CHANGE: INSUFFICIENT_DATA", st(season_verdicts={"pv1": "insufficient_data"}, paired_season={"pv1": P("NO_CHANGE")}) == "INSUFFICIENT_DATA")
    check("both complete and both quiet: PASS, the value is still the block verdicts", ce(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P("NO_CHANGE"), "pv2": P("NO_CHANGE")})["status"] == "PASS"
          and ce(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P("NO_CHANGE"), "pv2": P("NO_CHANGE")})["value"] == {"pv1": ND, "pv2": ND})
    # detections
    for v in ("LEAF_DROP_OR_CLEARING", "NEW_SHADING"):
        check(f"a paired {v} is a FAIL (S1: NEW_SHADING blocks too), also when the block detector said no_change",
              st(season_verdicts={"pv1": ND}, paired_season={"pv1": P(v)}) == "FAIL")
        check(f"a paired {v} is a FAIL even when the other inputs are incomplete (the detection is the more important fact)",
              st(season_verdicts={}, paired_season={"pv1": P(v)}) == "FAIL" and st(paired_season={"pv1": P(v)}) == "FAIL")
    check("block detector detections are FAIL", st(season_verdicts={"pv1": "transmission_up"}) == "FAIL" and st(season_verdicts={"pv1": "transmission_down_suspected"}) == "FAIL"
          and st(season_verdicts={"pv1": "transmission_up"}, paired_season={"pv1": P("NO_CHANGE")}) == "FAIL")
    # the block-only API: owner decision r8, deliberate reversal. A block-detector no_change on its own used to PASS; the paired evidence is now required as well
    check("block-only call (season_verdicts only, no paired check): no_change is INSUFFICIENT_DATA = NOT PROVEN (r8; was PASS), the value is still reported; insufficient_data INSUFFICIENT_DATA; nothing supplied INSUFFICIENT_DATA",
          ce(season_verdicts={"pv1": ND})["status"] == "INSUFFICIENT_DATA" and ce(season_verdicts={"pv1": ND})["value"] == {"pv1": ND}
          and st(season_verdicts={"pv1": "insufficient_data"}) == "INSUFFICIENT_DATA" and st() == "INSUFFICIENT_DATA" and st(season_verdicts={}) == "INSUFFICIENT_DATA")
    check("the old block-only intent kept: no_change with the paired NO_CHANGE supplied PASSes and reports the block verdicts as the value",
          ce(season_verdicts={"pv1": ND}, paired_season={"pv1": P("NO_CHANGE")})["status"] == "PASS" and ce(season_verdicts={"pv1": ND}, paired_season={"pv1": P("NO_CHANGE")})["value"] == {"pv1": ND})
    check("an empty paired block counts as not supplied: a block no_change alone is NOT PROVEN (r8; was PASS); nothing at all stays INSUFFICIENT_DATA",
          st(season_verdicts={"pv1": ND}, paired_season={}) == "INSUFFICIENT_DATA" and st(season_verdicts={}, paired_season={}) == "INSUFFICIENT_DATA")
    check("the paired block is still reported under 'paired'", set(ce(season_verdicts={"pv1": ND}, paired_season={"pv1": P("NO_CHANGE")})["paired"]["pv1"]) >= {"verdict", "median_diff", "share_up", "share_down", "n_common_cells"})
    ev = R.confidence_evidence({}, paired_season={"pv1": P("NO_CHANGE")})
    check("a paired-only call can therefore never reach HIGH (the criterion blocks)", ev["classification"] == "NOT_PROVEN" and "no_leaf_season_shift" in ev["blocking"])


# ====================================================================================================== SL-02
def fbrows(spec):
    """spec: [(month 'YYYY-MM', n days, actual kWh, forecast kWh), ...] -> backtest-style rows."""
    return [{"day": f"{mo}-{i + 1:02d}", "forecast_kwh": fc, "actual_kwh": act} for mo, n, act, fc in spec for i in range(n)]


@section
def sl02_bias_per_month():
    print("\n== SL-02 forecast bias: judged overall AND per calendar month")
    fb = R.forecast_bias(fbrows([("2026-10", 10, 7.9, 10.0), ("2026-11", 10, 13.0, 10.0)]))
    check("opposite monthly biases (0.79 and 1.3) are no longer hidden by the pooled median (1.045)",
          fb["median_ratio"] == 1.045 and fb["overall_biased"] is False and fb["biased"] is True and fb["months_biased"] == {"2026-10": 0.79, "2026-11": 1.3}, str(fb))
    check("the warning lists the offending months with their ratios and keeps the standard sentence",
          "2026-10" in fb["warning"] and "0.79" in fb["warning"] and "2026-11" in fb["warning"] and "1.3" in fb["warning"] and "HIGH is not reachable until corrected" in fb["warning"], str(fb["warning"]))
    check("by_month stays reported with its counts and now says whether it was judged", fb["by_month"]["2026-10"] == {"n": 10, "median_ratio": 0.79, "judged": True, "biased": True}
          and fb["by_month"]["2026-11"]["biased"] is True and fb["months_not_judged"] == [], str(fb["by_month"]))
    ev = R.confidence_evidence({"n_days": 100, "forecast_bias": fb})
    c = ev["criteria"]["forecast_bias"]
    check("the evidence fails the criterion, shows the overall median, names the months and surfaces the warning",
          c["status"] == "FAIL" and c["value"] == 1.045 and c["months_outside_band"] == {"2026-10": 0.79, "2026-11": 1.3} and ev["warnings"] == [fb["warning"]]
          and "forecast_bias" in ev["blocking"] and ev["classification"] == "NOT_PROVEN", str(c))
    # on the band edge (inclusive): not biased
    edge = R.forecast_bias(fbrows([("2026-10", 10, 8.0, 10.0), ("2026-11", 10, 12.5, 10.0)]))
    check("a month exactly on the band edge (0.8, 1.25) is inside it (inclusive)", edge["biased"] is False and edge["months_biased"] == {} and edge["warning"] is None
          and edge["by_month"]["2026-10"]["median_ratio"] == 0.8 and edge["by_month"]["2026-11"]["median_ratio"] == 1.25, str(edge))
    just = R.forecast_bias(fbrows([("2026-10", 10, 7.99, 10.0), ("2026-11", 10, 12.51, 10.0)]))
    check("just outside the edge on both sides is biased in both months", just["biased"] is True and sorted(just["months_biased"]) == ["2026-10", "2026-11"], str(just))
    # short month
    sh = R.forecast_bias(fbrows([("2026-10", 12, 10.0, 10.0), ("2026-11", 9, 14.0, 10.0)]))
    check("a month with fewer than bias_min_days days is reported but not judged, and is named as such",
          sh["biased"] is False and sh["months_not_judged"] == ["2026-11"] and sh["by_month"]["2026-11"] == {"n": 9, "median_ratio": 1.4, "judged": False, "biased": None}
          and sh["months_biased"] == {} and sh["n"] == 21, str(sh))
    c = R.confidence_evidence({"n_days": 100, "forecast_bias": sh})["criteria"]["forecast_bias"]
    check("... and the criterion detail names the month that was not judged", c["status"] == "PASS" and "2026-11" in c["detail"] and c["months_not_judged"] == ["2026-11"], str(c))
    # one biased month, unbiased overall
    one = R.forecast_bias(fbrows([("2026-10", 20, 10.0, 10.0), ("2026-11", 10, 13.0, 10.0)]))
    check("one biased month (exactly bias_min_days days) with an unbiased overall median is biased", one["median_ratio"] == 1.0 and one["overall_biased"] is False and one["biased"] is True
          and one["months_biased"] == {"2026-11": 1.3} and "2026-11" in one["warning"] and "2026-10" not in one["warning"], str(one))
    check("the overall warning keeps its old wording", "median actual/forecast 0.54, outside 0.8-1.25" in R.forecast_bias(fbrows([("2026-10", 12, 5.4, 10.0)]))["warning"])
    both = R.forecast_bias(fbrows([("2026-10", 12, 5.4, 10.0)]))
    check("a plain overall bias is flagged as before (overall_biased True, the month is listed too)", both["biased"] is True and both["overall_biased"] is True and both["months_biased"] == {"2026-10": 0.54})
    # unrounded judgement
    sl = R.forecast_bias(fbrows([("2026-10", 12, 7.996, 10.0)]))
    check("the band is judged on the unrounded median, overall and per month: 0.7996 (shown as 0.8) is outside 0.8", sl["median_ratio"] == 0.8 and sl["biased"] is True
          and sl["overall_biased"] is True and sl["months_biased"] == {"2026-10": 0.8}, str(sl))
    # too few days overall
    few = R.forecast_bias(fbrows([("2026-10", 9, 20.0, 10.0)]))
    check("fewer than bias_min_days days overall: not judged at all (None), no warning", few["biased"] is None and few["warning"] is None and few["overall_biased"] is None and few["months_not_judged"] == ["2026-10"])
    rd = R.forecast_bias(fbrows([("2026-10", 12, 7.936, 10.0)]))
    check("medians are shown to three decimals (0.7936 -> 0.794): overall, by month and in months_biased", rd["median_ratio"] == 0.794 and rd["by_month"]["2026-10"]["median_ratio"] == 0.794
          and rd["months_biased"] == {"2026-10": 0.794}, str(rd))
    # the pooled median still judges what no single month can
    pooled = R.forecast_bias(fbrows([(f"2026-0{m}", 5, 14.0, 10.0) for m in (5, 6, 7, 8)]))
    check("four short months (5 days each) all at 1.4: none can be judged on its own, the pooled median of 20 days is (biased, from the overall judgement alone)",
          pooled["biased"] is True and pooled["overall_biased"] is True and pooled["months_biased"] == {} and pooled["months_not_judged"] == ["2026-05", "2026-06", "2026-07", "2026-08"]
          and "months outside" not in pooled["warning"], str(pooled))
    # thresholds
    th = R.forecast_bias(fbrows([("2026-10", 6, 7.5, 10.0), ("2026-11", 6, 13.0, 10.0)]), {"bias_min_days": 6, "bias_ratio_low": 0.75, "bias_ratio_high": 1.2})
    check("the thresholds are the PROPOSED ones unless overridden; the minimum is inclusive", th["biased"] is True and th["months_biased"] == {"2026-11": 1.3} and th["by_month"]["2026-10"]["biased"] is False, str(th))
    check("a plain unbiased forecast stays unbiased", R.forecast_bias(fbrows([("2026-10", 15, 10.0, 10.0), ("2026-11", 15, 10.5, 10.0)]))["biased"] is False)
    empty = R.forecast_bias([])
    check("no rows: nothing judged", empty["biased"] is None and empty["months_biased"] == {} and empty["by_month"] == {})
    check("the overall median exactly on either edge of the band (0.8, 1.25; ten days in one month) is inside it", R.forecast_bias(fbrows([("2026-10", 10, 8.0, 10.0)]))["biased"] is False
          and R.forecast_bias(fbrows([("2026-10", 10, 12.5, 10.0)]))["biased"] is False and R.forecast_bias(fbrows([("2026-10", 10, 7.99, 10.0)]))["overall_biased"] is True)
    # a hand-built block of the old shape (no month keys) still works in the evidence
    check("an old-shape forecast_bias dict is still accepted by the evidence", R.confidence_evidence({"n_days": 100, "forecast_bias": {"biased": False, "median_ratio": 1.0}})["criteria"]["forecast_bias"]["status"] == "PASS"
          and R.confidence_evidence({"n_days": 100, "forecast_bias": {"biased": True, "median_ratio": 0.5, "warning": "w"}})["criteria"]["forecast_bias"]["status"] == "FAIL")


# ====================================================================================================== SL-03 pins (pure functions)
@section
def sl03_bias_pins():
    print("\n== SL-03 pins: forecast bias classes and the median")
    # three classes by the day's actual energy relative to the local 90th percentile (clear >= 0.70, mixed >= 0.35, else overcast)
    spec = [(f"2026-10", 5, 10.0, 10.0), ("2026-10", 5, 5.0, 4.0), ("2026-10", 5, 2.0, 1.0)]
    rows = []
    for k, (mo, n, act, fc) in enumerate(spec):
        for i in range(n):
            rows.append({"day": f"2026-10-{5 * k + i + 1:02d}", "forecast_kwh": fc, "actual_kwh": act})
    fb = R.forecast_bias(rows)
    check("the day classes split by relative actual energy, with their own counts and median ratios",
          {c: v["n"] for c, v in fb["by_class"].items()} == {"clear": 5, "mixed": 5, "overcast": 5}
          and fb["by_class"]["clear"]["median_ratio"] == 1.0 and fb["by_class"]["mixed"]["median_ratio"] == 1.25 and fb["by_class"]["overcast"]["median_ratio"] == 2.0, str(fb["by_class"]))
    # the median, not the mean
    skew = R.forecast_bias(fbrows([("2026-10", 9, 10.0, 10.0), ("2026-10", 1, 100.0, 10.0)]))
    check("the bias is the MEDIAN ratio: one wild day (ratio 10) does not move it (the mean would be 1.9, outside the band)", skew["median_ratio"] == 1.0 and skew["biased"] is False, str(skew))
    check("a ratio of exactly 1.25 over exactly bias_min_days days is inside the band, 10 days is enough to judge",
          R.forecast_bias(fbrows([("2026-10", 10, 12.5, 10.0)]))["biased"] is False and R.forecast_bias(fbrows([("2026-10", 9, 12.5, 10.0)]))["biased"] is None)


@section
def sl03_evidence_pins():
    print("\n== SL-03 pins: evidence criteria on hand-built backtests")
    need = R.PROPOSED["min_validated_days"]
    cu = lambda nu, **kw: R.confidence_evidence({"n_days": 100, "curtailment": {"n_uncurtailed_days": nu, "configured": True, **kw}})["criteria"]["enough_uncurtailed_days"]
    check("enough un-curtailed days: one under the minimum is INSUFFICIENT_DATA, exactly the minimum PASSES", cu(need - 1)["status"] == "INSUFFICIENT_DATA" and cu(need)["status"] == "PASS"
          and cu(1)["status"] == "INSUFFICIENT_DATA" and cu(0)["status"] == "INSUFFICIENT_DATA", str(cu(need)))
    check("the minimum comes from the thresholds", R.confidence_evidence({"n_days": 100, "curtailment": {"n_uncurtailed_days": 12, "configured": True}},
                                                                      thresholds={"min_validated_days": 12})["criteria"]["enough_uncurtailed_days"]["status"] == "PASS")
    ce = lambda cov, bt=None: R.confidence_evidence(bt or {"interval_s": 300}, day_path_coverage=cov)["criteria"]["atlas_coverage"]["status"]
    check("atlas coverage: exactly the minimum (0.90) passes, just under fails", ce(0.9) == "PASS" and ce(0.8999) == "FAIL" and ce(0.97) == "PASS")


@section
def sl03_spread_pins():
    print("\n== SL-03 pins: the spread statistic of the orientation sensitivity")
    sp = R._spread([10.0, 12.0, 15.0, None])
    check("range is max minus min (not max), and the percentage is of the median", sp == {"n": 3, "min": 10.0, "max": 15.0, "range": 5.0, "range_pct_of_median": 41.7}, str(sp))
    check("an empty spread is reported as empty", R._spread([None, None]) == {"n": 0, "min": None, "max": None, "range": None, "range_pct_of_median": None})


# ====================================================================================================== SL-04
@section
def sl04_atlas_gate():
    print("\n== SL-04 hourly minimum-days gate: keeps a coverage FAIL, never skips on missing or non-finite input")
    ca = lambda bt, **kw: R.confidence_evidence(bt, **kw)["criteria"]["atlas_coverage"]
    nd = max(int(S.HOURLY_MIN_DAYS), int(R.PROPOSED["min_hourly_atlas_days"]))
    check("the gate minimum is the larger of the measured floor and the proposal (14)", nd == 14)
    hb = lambda days, interval=3600, **extra: {"interval_s": interval, "atlas_days_latest": days, **extra}
    c = ca(hb({"pv1": 3}), day_path_coverage=0.1)
    check("a coverage FAIL stays FAIL when the days are also short (the owner sees that coverage failed)", c["status"] == "FAIL" and c["value"] == 0.1, str(c))
    check("... and with absent days", ca(hb({}), day_path_coverage=0.1)["status"] == "FAIL")
    check("hourly with enough days and good coverage: PASS; exactly the minimum passes, one under does not",
          ca(hb({"pv1": nd, "pv2": nd + 40}), day_path_coverage=0.97)["status"] == "PASS" and ca(hb({"pv1": nd - 1, "pv2": 60}), day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA")
    check("hourly with the days absent (empty, missing, None): INSUFFICIENT_DATA, not the coverage result",
          ca(hb({}), day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA" and ca({"interval_s": 3600}, day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA"
          and ca({"interval_s": 3600, "atlas_days_latest": None}, day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA")
    nan, inf = float("nan"), float("inf")
    check("hourly with a day count that is NaN, infinite, None, a string or a bool: INSUFFICIENT_DATA", all(ca(hb({"pv1": bad}), day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA"
                                                                                                         for bad in (nan, inf, None, "30", True)))
    check("... also when only one of the arrays is bad", ca(hb({"pv1": 60, "pv2": nan}), day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA")
    check("the days passed explicitly override the backtest's", ca(hb({"pv1": 60}), day_path_coverage=0.97, atlas_days={"pv1": 3})["status"] == "INSUFFICIENT_DATA"
          and ca(hb({"pv1": 3}), day_path_coverage=0.97, atlas_days={"pv1": 60})["status"] == "PASS")
    check("the sample interval of the backtest unknown (missing, 0, NaN, a string): the hourly rule cannot be applied, INSUFFICIENT_DATA",
          all(ca(b, day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA" for b in ({"atlas_days_latest": {"pv1": 60}}, hb({"pv1": 60}, interval=0), hb({"pv1": 60}, interval=nan), hb({"pv1": 60}, interval="3600"))))
    check("5-minute backtests (interval under 1800 s) are not gated by the hourly rule, with or without days", ca(hb({"pv1": 2}, interval=300), day_path_coverage=0.97)["status"] == "PASS"
          and ca({"interval_s": 300}, day_path_coverage=0.97)["status"] == "PASS" and ca({"interval_s": 1799}, day_path_coverage=0.97)["status"] == "PASS" and ca({"interval_s": 1800}, day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA")
    check("a 5-minute backtest with a failing coverage is a FAIL", ca({"interval_s": 300}, day_path_coverage=0.5)["status"] == "FAIL")
    check("a coverage that is not a number between 0 and 1 is INSUFFICIENT_DATA (NaN, infinite, 97 as a percentage, negative), None stays INSUFFICIENT_DATA",
          all(ca({"interval_s": 300}, day_path_coverage=x)["status"] == "INSUFFICIENT_DATA" for x in (nan, inf, 97.0, -0.1, None, "0.97")) and ca({"interval_s": 300}, day_path_coverage=1.0)["status"] == "PASS"
          and ca({"interval_s": 300}, day_path_coverage=0.0)["status"] == "FAIL")
    check("the days gate applies from an interval of exactly 1800 s (and above); a 1 s interval is a valid number that is not hourly",
          ca(hb({"pv1": 3}, interval=1800), day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA" and ca(hb({"pv1": 3}, interval=1801), day_path_coverage=0.97)["status"] == "INSUFFICIENT_DATA"
          and ca(hb({"pv1": 3}, interval=1799), day_path_coverage=0.97)["status"] == "PASS" and ca({"interval_s": 1}, day_path_coverage=0.97)["status"] == "PASS")
    check("the coverage is shown to three decimals", ca({"interval_s": 300}, day_path_coverage=0.97149)["value"] == 0.971)
    check("the gate detail says what is wrong", "days" in ca(hb({}), day_path_coverage=0.97)["detail"] and "interval" in ca({"atlas_days_latest": {"pv1": 60}}, day_path_coverage=0.97)["detail"])


# ====================================================================================================== mini hourly site for SL-05 / SL-06 / SL-03 curtailment pins
BD0, BN = date(2026, 9, 1), 61
_SITE = {}


def hourly_site():
    if not _SITE:
        a1, u1, _s = generate(PV1, BD0, BN, lambda d: 0.5, 11)
        a2, u2, _s = generate(PV2, BD0, BN, lambda d: 0.5, 11)
        unshaded: dict[date, float] = {}
        for (t0, w), (_t, w2) in zip(u1, u2):
            d = datetime.fromtimestamp(t0, tz=UTC).date()
            unshaded[d] = unshaded.get(d, 0.0) + (w + w2) * 300 / 3600 / 1000.0
        import random
        rng = random.Random(5)
        fcs = {}
        for d, u in sorted(unshaded.items()):
            if u < 0.5:
                continue
            fcs[d] = R.DayForecast(d, {"fs": u * (1 + 0.08 * rng.gauss(0, 1)), "sc": u * (1 + 0.08 * rng.gauss(0, 1))})
        fcs[PRE_LOW] = R.DayForecast(PRE_LOW, {"fs": 0.4, "sc": 0.6})
        fcs[PRE_ONE] = R.DayForecast(PRE_ONE, {"fs": 1.0, "sc": 1.0})
        _SITE.update(arrays={"pv1": PV1, "pv2": PV2}, hour={"pv1": to_hourly(a1), "pv2": to_hourly(a2)}, fcs=fcs)
    return _SITE


def n_daylight(d: date) -> int:
    return sum(1 for x in R._clear_hourly_wh(hourly_site()["arrays"], d, LAT, LON, ZONE, {}) if x > 0)


def daylight_hours(d: date) -> list[int]:
    return [h for h, x in enumerate(R._clear_hourly_wh(hourly_site()["arrays"], d, LAT, LON, ZONE, {})) if x > 0]


def plan_series(series, plan, keep=0.4):
    """plan {local date: set of local hours}: those samples keep `keep` of their power and carry the curtailed flag."""
    out = []
    for t0, w in series:
        loc = datetime.fromtimestamp(t0, UTC).astimezone(ZONE)
        out.append((t0, w * keep, True) if loc.hour in plan.get(loc.date(), ()) else (t0, w))
    return out


FIRST, LAST = date(2026, 9, 22), date(2026, 10, 31)
PRE_ONE = date(2026, 9, 13)           # heavy curtailment before the range, day forecast of exactly 1 kWh: the smallest blend that is still a correction pair
PRE = [date(2026, 9, 8), date(2026, 9, 9), date(2026, 9, 15), PRE_ONE]        # heavy curtailment BEFORE the scored range
PRE_GAP = date(2026, 9, 11)           # heavy curtailment, but local hours 12 and 13 are missing: no complete actuals, so no correction pair to drop
PRE_LOW = date(2026, 9, 12)           # heavy curtailment, but a day forecast under 1 kWh: not a correction pair either
STREAK = [date(2026, 10, 12), date(2026, 10, 13), date(2026, 10, 14), date(2026, 10, 15)]
DIRTY_EXCL = date(2026, 10, 3)       # morning hours 7-9 flagged: 3 of the daylight hours
DIRTY_LIGHT = date(2026, 10, 6)      # one morning hour flagged: not excluded, but its morning is not clean
CLEAN_HEAVY = date(2026, 10, 8)      # hours 12-16 flagged: excluded, morning clean
LIGHT = date(2026, 10, 18)           # hours 12-13 flagged: a small share
OCT31 = date(2026, 10, 31)           # the last scored day: 10 daylight hours, 2 flagged: a share of exactly 0.2, on the edge of both the exclusion and the un-curtailed count


def plan_dates():
    heavy = set(range(8, 17))
    plan = {d: heavy for d in PRE + [PRE_GAP, PRE_LOW] + STREAK}
    plan[DIRTY_EXCL] = {7, 8, 9}
    plan[DIRTY_LIGHT] = {8}
    plan[CLEAN_HEAVY] = set(range(12, 17))
    plan[LIGHT] = {12, 13}
    plan[OCT31] = {12, 13}
    dh = date(2026, 10, 19)                                           # about half of the daylight hours flagged (k of N, N odd in late October)
    k = n_daylight(dh) // 2
    plan[dh] = set(daylight_hours(dh)[:k])
    return plan, dh


def bt_hourly(samples, fcs, **kw):
    s = hourly_site()
    args = dict(first_day=FIRST, last_day=LAST, relearn_days=14)
    args.update(kw)
    return R.backtest(samples, s["arrays"], fcs, LAT, LON, TZ, CFGH, **args)


_RUNS = {}


def curtailed_runs():
    if not _RUNS:
        s = hourly_site()
        plan, d50 = plan_dates()
        samples = {n: [x for x in plan_series(s["hour"][n], plan)
                       if not (datetime.fromtimestamp(x[0], UTC).astimezone(ZONE).date() == PRE_GAP and datetime.fromtimestamp(x[0], UTC).astimezone(ZONE).hour in (12, 13))] for n in s["hour"]}
        _RUNS.update(plan=plan, d50=d50, samples=samples, none=bt_hourly(samples, s["fcs"], curtailment_configured=True),
                     x02=bt_hourly(samples, s["fcs"], max_curtailed_share=0.2, curtailment_configured=True))
    return _RUNS


def half_share(plan_and_day) -> float:
    plan, dh = plan_and_day
    return len(set(daylight_hours(dh)) & set(plan[dh])) / n_daylight(dh)


def share_of(d: date, plan) -> float:
    return len(set(daylight_hours(d)) & set(plan[d])) / n_daylight(d)


@section
def sl05_06_curtailment_bookkeeping():
    print("\n== SL-05 / SL-06 curtailment bookkeeping on a planted hourly site (61 days, curtailed days before and inside the scored range)")
    r = curtailed_runs()
    plan, d50, bx, bn = r["plan"], r["d50"], r["x02"], r["none"]
    rows = {x["day"]: x for x in bx["days"]}
    planted_in = [d for d in plan if FIRST <= d <= LAST]
    check("every planted day reports the exact share of its daylight hours flagged (k of N, 3 decimals)",
          all(rows[d.isoformat()]["curtailed_share"] == round(share_of(d, plan), 3) for d in planted_in), str({d.isoformat(): (rows[d.isoformat()]["curtailed_share"], round(share_of(d, plan), 3)) for d in planted_in}))
    check("the half-flagged day reports k/N (about 0.45)", rows[d50.isoformat()]["curtailed_share"] == round(half_share((plan, d50)), 3) and 0.4 < half_share((plan, d50)) < 0.5, str(d50))
    excl_in = set(STREAK) | {DIRTY_EXCL, CLEAN_HEAVY, d50}
    check("with max_curtailed_share 0.2 exactly the planted heavy days are excluded", {x["day"] for x in bx["days"] if x["excluded_from_day_scoring"]} == {d.isoformat() for d in excl_in}
          and bx["curtailment"]["n_excluded_days"] == len(excl_in), str(bx["curtailment"]))
    check("the last scored day has exactly 0.2 of its 10 daylight hours curtailed: not excluded at max_curtailed_share 0.2, and counted as un-curtailed",
          n_daylight(OCT31) == 10 and rows[OCT31.isoformat()]["curtailed_share"] == 0.2 and not rows[OCT31.isoformat()]["excluded_from_day_scoring"]
          and bx["curtailment"]["n_uncurtailed_days"] == bx["n_days"] - len(excl_in), str(bx["curtailment"]))
    check("the light days (about 0.08 and 0.17) are not excluded", not rows[LIGHT.isoformat()]["excluded_from_day_scoring"] and not rows[DIRTY_LIGHT.isoformat()]["excluded_from_day_scoring"]
          and 0.1 < rows[LIGHT.isoformat()]["curtailed_share"] <= 0.2, str(rows[LIGHT.isoformat()]["curtailed_share"]))
    # SL-06
    cu = bx["curtailment"]
    check("SL-06: the correction pairs dropped by the exclusion are counted, the pre-range days included (n_excluded_days only counts the scored range); a day without complete actuals or with a forecast under 1 kWh was never a pair",
          cu["n_excluded_correction_pairs"] == len(PRE) + len(excl_in) and cu["n_excluded_days"] == len(excl_in) and cu["n_excluded_correction_pairs"] > cu["n_excluded_days"], str(cu))
    check("SL-06: nothing is dropped from the correction history when the exclusion is off", bn["curtailment"]["n_excluded_correction_pairs"] == 0 and bn["curtailment"]["n_excluded_days"] == 0)
    # SL-05
    check("SL-05: the backtest records whether any sample carried a curtailment flag and what the exporter declared", cu["flag_seen"] is True and cu["configured"] is True
          and bn["curtailment"]["configured"] is True)
    unflagged = bt_hourly(hourly_site()["hour"], hourly_site()["fcs"])
    check("SL-05: an unflagged history with no declaration records flag_seen False and configured None", unflagged["curtailment"]["flag_seen"] is False and unflagged["curtailment"]["configured"] is None
          and unflagged["curtailment"]["n_uncurtailed_days"] == unflagged["n_days"])
    s1 = hourly_site()
    one_flag = bt_hourly({"pv1": plan_series(s1["hour"]["pv1"], {date(2026, 10, 20): {12}}), "pv2": s1["hour"]["pv2"]}, s1["fcs"])
    check("SL-05: one single flagged sample in the whole history is enough to show that the signal exists", one_flag["curtailment"]["flag_seen"] is True and one_flag["curtailment"]["configured"] is None)
    check("SL-05: a declared 'not configured' is recorded as False", bt_hourly(hourly_site()["hour"], hourly_site()["fcs"], curtailment_configured=False)["curtailment"]["configured"] is False)
    check("SL-05: a declaration that is not a boolean ('yes', 1) is not trusted: None", bt_hourly(hourly_site()["hour"], hourly_site()["fcs"], curtailment_configured="yes")["curtailment"]["configured"] is None
          and bt_hourly(hourly_site()["hour"], hourly_site()["fcs"], curtailment_configured=1)["curtailment"]["configured"] is None)
    thr = {"min_validated_days": 10}
    ev = lambda bt: R.confidence_evidence(bt, thresholds=thr)["criteria"]["enough_uncurtailed_days"]
    check("SL-05: no flag anywhere and no declaration: INSUFFICIENT_DATA although every day counts as un-curtailed (the PASS would be vacuous)", ev(unflagged)["status"] == "INSUFFICIENT_DATA"
          and unflagged["curtailment"]["n_uncurtailed_days"] >= 10, str(ev(unflagged)))
    check("SL-05: ... the detail says why", "declar" in ev(unflagged)["detail"] or "configured" in ev(unflagged)["detail"], ev(unflagged)["detail"])
    need = R.PROPOSED["min_validated_days"]
    det = lambda nu, **kw: R.confidence_evidence({"n_days": 100, "curtailment": {"n_uncurtailed_days": nu, **kw}})["criteria"]["enough_uncurtailed_days"]["detail"]
    check("SL-05: the 'never checked' remark appears exactly when the count is enough and there is no signal (not at one under the minimum, not with a signal)",
          "declare" in det(need, configured=None, flag_seen=False) and "declare" not in det(need - 1, configured=None, flag_seen=False) and "declare" not in det(need, configured=True)
          and "declare" not in det(need + 5, configured=None, flag_seen=True) and "declare" in det(need + 5, configured=False, flag_seen=True))
    declared = bt_hourly(hourly_site()["hour"], hourly_site()["fcs"], curtailment_configured=True)
    check("SL-05: a declared curtailment signal that never fired (a winter) is a legitimate PASS", ev(declared)["status"] == "PASS", str(ev(declared)))
    check("SL-05: flags actually seen in the history prove the signal exists: PASS without a declaration", ev(bt_hourly(curtailed_runs()["samples"], hourly_site()["fcs"], max_curtailed_share=0.2))["status"] == "PASS")
    check("SL-05: an explicit 'not configured' blocks even when flags are present", ev({**bx, "curtailment": {**bx["curtailment"], "configured": False}})["status"] == "INSUFFICIENT_DATA")
    # excluded days do not count as validated un-curtailed days
    tight = bt_hourly(r["samples"], hourly_site()["fcs"], max_curtailed_share=0.1, curtailment_configured=True)
    expect = sum(1 for x in tight["days"] if x["curtailed_share"] <= 0.1)
    check("SL-05: with max_curtailed_share below uncurtailed_share_max, an excluded day does not count as a validated un-curtailed day (the 0.17 and 0.2 shares, excluded at 0.1)",
          tight["curtailment"]["n_uncurtailed_days"] == expect and tight["curtailment"]["n_uncurtailed_days"] == bx["curtailment"]["n_uncurtailed_days"] - 2
          and tight["days"][[x["day"] for x in tight["days"]].index(LIGHT.isoformat())]["excluded_from_day_scoring"] is True, str(tight["curtailment"]))
    check("SL-05: with max_curtailed_share None the count is as before (shares at most 0.2)", bn["curtailment"]["n_uncurtailed_days"] == sum(1 for x in bn["days"] if x["curtailed_share"] <= 0.2))


@section
def sl03_curtailment_pins():
    print("\n== SL-03 pins: curtailment-aware scoring (boundary, morning, the excluded days leave the correction and the P10 history)")
    r = curtailed_runs()
    plan, d50, bx, bn = r["plan"], r["d50"], r["x02"], r["none"]
    s = hourly_site()
    # C3: the boundary is exclusive (a share exactly at the maximum stays in)
    hs = half_share((plan, d50))
    at = bt_hourly(r["samples"], s["fcs"], max_curtailed_share=hs, curtailment_configured=True)
    under = bt_hourly(r["samples"], s["fcs"], max_curtailed_share=hs - 1e-9, curtailment_configured=True)
    ex = lambda b: {x["day"] for x in b["days"] if x["excluded_from_day_scoring"]}
    check("a day whose share equals max_curtailed_share exactly (k/N) is NOT excluded; a hair under, it is", d50.isoformat() not in ex(at) and d50.isoformat() in ex(under), f"{sorted(ex(at))} / {sorted(ex(under))}")
    # C4 / C11: the morning of an excluded or lightly curtailed day
    rows = {x["day"]: x for x in bx["days"]}
    check("an excluded day whose MORNING hours (before 11) were curtailed does not score its morning", rows[DIRTY_EXCL.isoformat()]["excluded_from_day_scoring"] and rows[DIRTY_EXCL.isoformat()]["morning_scored"] is False)
    check("an excluded day whose morning was clean still scores its morning", rows[CLEAN_HEAVY.isoformat()]["excluded_from_day_scoring"] and rows[CLEAN_HEAVY.isoformat()]["morning_scored"] is True)
    check("a day that is NOT excluded but has a curtailed morning hour does not score its morning either", not rows[DIRTY_LIGHT.isoformat()]["excluded_from_day_scoring"] and rows[DIRTY_LIGHT.isoformat()]["morning_scored"] is False)
    check("with no maximum set every morning is scored as before", all(x["morning_scored"] for x in bn["days"]))
    # C10: no P10 bound on an excluded day even though one could be derived
    idx = [i for i, x in enumerate(bx["days"]) if x["excluded_from_day_scoring"]]
    late_scored_before = [sum(1 for y in bx["days"][:i] if not y["excluded_from_day_scoring"]) for i in idx]
    check("an excluded day carries no P10 bound, although the earlier history could have derived one (20 or more earlier scored days)",
          all(bx["days"][i]["p10_kwh"] is None for i in idx) and any(n >= 20 for n in late_scored_before), str(late_scored_before))
    check("the scored days after the 20th carry a derived bound", any(x["p10_kwh"] is not None for x in bx["days"] if not x["excluded_from_day_scoring"]))
    # C5 / C6: counterfactual: the same samples, with the excluded days' forecasts removed altogether, give the SAME numbers for every other day
    excluded_all = set(PRE) | {PRE_GAP, PRE_LOW} | {date.fromisoformat(d) for d in ex(bx)}
    fcs_b = {d: f for d, f in s["fcs"].items() if d not in excluded_all}
    bb = bt_hourly(r["samples"], fcs_b, curtailment_configured=True)
    a_rows = {x["day"]: x for x in bx["days"] if not x["excluded_from_day_scoring"]}
    b_rows = {x["day"]: x for x in bb["days"]}
    keys = ("forecast_kwh", "actual_kwh", "basis", "p10_kwh", "curtailed_share")
    check("excluded days leave the correction history and the P10 error history: every other day gets the same forecast and bound as if they were never there (counterfactual run)",
          set(a_rows) == set(b_rows) and all(a_rows[d][k] == b_rows[d][k] for d in a_rows for k in keys), str([(d, k, a_rows[d][k], b_rows[d].get(k)) for d in a_rows if d in b_rows for k in keys if a_rows[d][k] != b_rows[d].get(k)][:4]))
    check("... and so do the day-total error and the bias block", bx["daily"] == bb["daily"] and bx["forecast_bias"] == bb["forecast_bias"] and bx["p10"]["day"] == bb["p10"]["day"])
    check("the streak of four excluded days would have flipped the trailing correction if it were kept (sensitivity of the counterfactual)",
          bn["days"][[x["day"] for x in bn["days"]].index("2026-10-16")]["forecast_kwh"] != a_rows["2026-10-16"]["forecast_kwh"])


@section
def sl03_curtailment_hour_threshold_5min():
    print("\n== SL-03 pin: a local hour counts as curtailed when at least half of its 5-minute samples are flagged")
    d0, n = date(2026, 10, 1), 30
    a1, _u, _s = generate(PV1, d0, n, lambda d: 0.5, 21)
    a2, _u, _s = generate(PV2, d0, n, lambda d: 0.5, 21)
    plan = {date(2026, 10, 21): (12, 6), date(2026, 10, 22): (12, 5), date(2026, 10, 23): (12, 12), date(2026, 10, 24): (12, 7)}

    def flag(series):
        out, seen = [], {}
        for t0, w in series:
            loc = datetime.fromtimestamp(t0, UTC).astimezone(ZONE)
            hr = plan.get(loc.date())
            if hr and loc.hour == hr[0]:
                k = seen[loc.date()] = seen.get(loc.date(), 0) + 1
                out.append((t0, w * 0.4, True) if k <= hr[1] else (t0, w))
            else:
                out.append((t0, w))
        return out
    smp = {"pv1": flag(a1), "pv2": flag(a2)}
    arrays = {"pv1": PV1, "pv2": PV2}
    fcs = {d0 + timedelta(days=k): R.DayForecast(d0 + timedelta(days=k), {}, p50=10.0) for k in range(n)}
    bt = R.backtest(smp, arrays, fcs, LAT, LON, TZ, CFG5, first_day=date(2026, 10, 20), last_day=date(2026, 10, 30), relearn_days=14)
    rows = {x["day"]: x for x in bt["days"]}
    nd = lambda d: sum(1 for x in R._clear_hourly_wh(arrays, d, LAT, LON, ZONE, {}) if x > 0)
    check("6 of 12 samples flagged (exactly half): the hour counts; 5 of 12: it does not; 12 of 12 and 7 of 12: it counts",
          rows["2026-10-21"]["curtailed_share"] == round(1 / nd(date(2026, 10, 21)), 3) and rows["2026-10-22"]["curtailed_share"] == 0.0
          and rows["2026-10-23"]["curtailed_share"] == round(1 / nd(date(2026, 10, 23)), 3) and rows["2026-10-24"]["curtailed_share"] == round(1 / nd(date(2026, 10, 24)), 3),
          str({k: rows[k]["curtailed_share"] for k in ("2026-10-21", "2026-10-22", "2026-10-23", "2026-10-24")}))


# ====================================================================================================== SL-07 / SL-03 absolute starts
def abs_day(day: date, step: int, fn, drop=()):
    t0 = utc_ts(day.year, day.month, day.day)
    return [(t0 + i * step, float(fn(i * step // 60))) for i in range(86400 // step) if (i * step // 60) not in drop]


D1 = date(2026, 10, 20)


@section
def sl03_sl07_absolute_starts():
    print("\n== SL-03 / SL-07 absolute useful start: persistence, level boundary, window, sum of arrays, consecutive in time")
    five, hour = CFG5, CFGH
    st = lambda series, cfg=five, **kw: S.useful_starts_absolute(series, "UTC", cfg, **kw)
    one = lambda series, cfg=five, lv=300, **kw: next(iter(st(series, cfg, **kw)["site" if kw.get("combine", True) else next(iter(series))].values())).start_min[lv]
    # persistence: a single spike is not a start
    spike = abs_day(D1, 300, lambda m: 1200.0 if (m == 480 or m >= 540) else 0.0)
    check("5-minute: a single-sample spike at 08:00 is not a start; the sustained rise at 09:00 is (all three levels)", all(one({"a": spike}, lv=lv) == 540.0 for lv in (300, 500, 1000)))
    check("5-minute: two adjacent samples at the level are a start at the first of them", one({"a": abs_day(D1, 300, lambda m: 1200.0 if 480 <= m <= 485 else 0.0)}) == 480.0)
    # level boundary inclusive
    plateau = abs_day(D1, 300, lambda m: 300.0 if m >= 600 else 0.0)
    check("5-minute: a power exactly at the level counts (300 W at 10:00 reaches 300 W, not 500 W)", one({"a": plateau}) == 600.0 and one({"a": plateau}, lv=500) is None)
    check("hourly: a mean exactly at the level counts, and the start is the START of that hour (resolution 60)",
          one({"a": abs_day(D1, 3600, lambda m: 300.0 if m >= 600 else 0.0)}, hour) == 600.0 and next(iter(st({"a": abs_day(D1, 3600, lambda m: 300.0 if m >= 600 else 0.0)}, hour)["site"].values())).resolution_min == 60.0)
    # window: before_hour is exclusive
    late = abs_day(D1, 300, lambda m: 1200.0 if m >= 840 else 0.0)
    check("5-minute: output that first reaches the level at 14:00 is not a morning start (before_hour is exclusive)", one({"a": late}) is None)
    check("hourly: the same", one({"a": abs_day(D1, 3600, lambda m: 1200.0 if m >= 840 else 0.0)}, hour) is None)
    check("the window can be moved: before_hour=15 finds the 14:00 start", one({"a": late}, before_hour=15) == 840.0)
    # SL-07 the last sample before 14:00 can count (its time neighbour is the 14:00 sample)
    check("SL-07: a rise that first reaches the level at the last sample before 14:00 (13:55) and holds is a start at 13:55", one({"a": abs_day(D1, 300, lambda m: 1200.0 if m >= 835 else 0.0)}) == 835.0)
    check("SL-07: ... but a lone sample at 13:55 followed by a drop is not", one({"a": abs_day(D1, 300, lambda m: 1200.0 if m == 835 else 0.0)}) is None)
    # SL-07 consecutive in time, not in the list
    gap = abs_day(D1, 300, lambda m: 1200.0 if (m in (480, 490) or m >= 660) else 0.0, drop=(485,))
    check("SL-07: two spikes either side of a missing sample (08:00 and 08:10) are not 'two consecutive samples'; the real start is 11:00", one({"a": gap}) == 660.0)
    gap2 = abs_day(D1, 300, lambda m: 1200.0 if m >= 480 else 0.0, drop=(485,))
    check("SL-07: with the 08:05 sample missing the level held from 08:00 on is first confirmed at 08:10, which has its own neighbour", one({"a": gap2}) == 490.0)
    # the sum of the arrays
    two = {"a": abs_day(D1, 300, lambda m: 200.0 if m >= 600 else 0.0), "b": abs_day(D1, 300, lambda m: 200.0 if m >= 600 else 0.0)}
    check("the site total is the SUM of the arrays (200 + 200 W reaches 300 W, not 500 W); per array neither does", one(two) == 600.0 and one(two, lv=500) is None
          and one(two, combine=False) is None and st(two, combine=False).keys() == {"a", "b"})
    # a day with too few samples is skipped
    check("a day with under 80 % of the samples before 14:00 is skipped", st({"a": abs_day(D1, 300, lambda m: 1200.0 if m >= 600 else 0.0, drop=tuple(range(0, 400, 5)))}) == {"site": {}})


@section
def sl07_hourly_start_percentiles():
    print("\n== SL-07 start percentiles: hourly data never reports a start finer than its resolution; 5-minute data keeps its interpolation")
    mk = lambda vals, res: {"g": {date(2026, 10, 1 + k): S.AbsStart(date(2026, 10, 1 + k), {300: v}, res) for k, v in enumerate(vals)}}
    day = date(2026, 10, 10)
    h = S.useful_start_distribution({}, day, 21, abs_starts=mk([480.0, 540.0, 480.0, 540.0], 60.0))["absolute"]["g"]
    e = h["levels_w"]["300"]
    check("hourly: starts at 480 and 540 give p10 480, p50 480, p90 540 (observed hours, nearest rank), never 510", (e["p10"], e["p50"], e["p90"]) == (480.0, 480.0, 540.0) and h["resolution_min"] == 60.0, str(e))
    for vals in ([480.0, 540.0, 600.0], [420.0, 480.0, 480.0, 540.0, 600.0, 660.0, 660.0], [540.0] * 5 + [600.0, 660.0], [450.0, 510.0, 570.0, 630.0]):
        e = S.useful_start_distribution({}, day, 21, abs_starts=mk(vals, 60.0))["absolute"]["g"]["levels_w"]["300"]
        check(f"hourly {vals}: every reported percentile is one of the observed starts, in order", all(e[k] in vals for k in ("p10", "p50", "p90")) and e["p10"] <= e["p50"] <= e["p90"], str(e))
    five = S.useful_start_distribution({}, day, 21, abs_starts=mk([480.0, 490.0, 500.0, 510.0, 520.0], 5.0))["absolute"]["g"]["levels_w"]["300"]
    check("5-minute: the interpolated quantiles are unchanged (p10 484.0, p50 500.0, p90 516.0)", (five["p10"], five["p50"], five["p90"]) == (484.0, 500.0, 516.0), str(five))
    pin = lambda vals: tuple(S.useful_start_distribution({}, day, 21, abs_starts=mk(vals, 60.0))["absolute"]["g"]["levels_w"]["300"][k] for k in ("p10", "p50", "p90"))
    check("hourly: nearest rank, exact (rank = ceil(q n)): 3 starts give the first, the middle and the last; 7 starts the 1st, 4th and 7th; 4 starts the 1st, 2nd and 4th",
          pin([480.0, 540.0, 600.0]) == (480.0, 540.0, 600.0) and pin([420.0, 480.0, 480.0, 540.0, 600.0, 660.0, 660.0]) == (420.0, 540.0, 660.0) and pin([450.0, 510.0, 570.0, 630.0]) == (450.0, 510.0, 630.0),
          str((pin([480.0, 540.0, 600.0]), pin([420.0, 480.0, 480.0, 540.0, 600.0, 660.0, 660.0]), pin([450.0, 510.0, 570.0, 630.0]))))
    frac = S.useful_start_distribution({}, day, 21, abs_starts=mk([480.0, 482.5, 487.25, 491.0], 5.0))["absolute"]["g"]["levels_w"]["300"]
    check("5-minute: the interpolated percentiles are rounded to one decimal (480.75 -> 480.8, 484.875 -> 484.9, 489.875 -> 489.9)", (frac["p10"], frac["p50"], frac["p90"]) == (480.8, 484.9, 489.9), str(frac))
    half = S.useful_start_distribution({}, day, 21, abs_starts=mk([480.0, 510.0, 540.0, 570.0], 30.0))["absolute"]["g"]["levels_w"]["300"]
    check("30-minute data (resolution 30) are coarse too: nearest rank, 480 / 510 / 570 (not 489 / 525 / 561)", (half["p10"], half["p50"], half["p90"]) == (480.0, 510.0, 570.0), str(half))
    from fractions import Fraction
    off = []
    for pct in range(1, 100):
        for n in range(1, 121):
            xs = list(range(n))
            if S._nearest_rank(xs, pct / 100) != xs[max(0, math.ceil(Fraction(pct, 100) * n) - 1)]:
                off.append((pct, n))
    check("_nearest_rank is exactly the value of rank ceil(q n) for every whole percent and every n up to 120 (no floating-point drift)", not off, str(off[:5]))
    few = S.useful_start_distribution({}, day, 21, abs_starts=mk([480.0, 540.0], 60.0))["absolute"]["g"]["levels_w"]["300"]
    check("fewer than three starts: no percentiles", few["p10"] is None and few["p50"] is None and few["n_started"] == 2 and few["start_share"] == 1.0)
    # the nearest rank is defined for the half-hour offset time zones too: a start of 510 (08:30) stays 510, not rounded to the hour
    odd = S.useful_start_distribution({}, day, 21, abs_starts=mk([510.0, 570.0, 510.0, 630.0], 60.0))["absolute"]["g"]["levels_w"]["300"]
    check("hourly data in a half-hour offset zone: the observed minutes (510, 570, 630) are reported as they are", odd["p50"] in (510.0, 570.0) and odd["p90"] in (570.0, 630.0), str(odd))
    many = [420.0 + 60.0 * k for k in range(30)]
    e30 = S.useful_start_distribution({}, date(2026, 12, 1), 90, abs_starts=mk(many, 60.0))["absolute"]["g"]["levels_w"]["300"]
    check("hourly: the nearest rank with 30 starts is the 3rd, 15th and 27th (q x n a whole number)",
          (e30["p10"], e30["p50"], e30["p90"]) == (many[2], many[14], many[26]), str(e30))


def sky_series(day: date, arr: S.ArrayConfig, step: int, factor_fn):
    """Samples of one UTC day at `step` with power = factor x the clear-sky power of the interval (hourly: the mean over the hour, as the atlas expects)."""
    t0 = utc_ts(day.year, day.month, day.day)
    out = []
    for i in range(86400 // step):
        t = t0 + i * step
        g = S._geometry(t, arr, LAT, LON, S.ShadeConfig.for_interval(step), {})
        clear = g[2] if g else 0.0
        out.append((t, clear * factor_fn(i * step // 60)))
    return out


@section
def sl07_relative_start_consecutive_in_time():
    print("\n== SL-07 (same class) the relative useful start also needs consecutive samples in time")
    mid = date(2026, 10, 20)
    fac5 = lambda m: 1.0 if (m in (480, 490) or m >= 600) else 0.0
    full5 = sky_series(mid, PV1, 300, fac5)
    gapped5 = [x for x in full5 if (x[0] - utc_ts(2026, 10, 20)) // 60 != 485]
    ds = S.useful_starts(gapped5, PV1, LAT, LON, "UTC", CFG5)[mid]
    check("5-minute: two 'useful' samples with a missing one between (08:00, 08:10) are not consecutive: the start is the 10:00 sample (reported at its midpoint, 10:02.5)", ds.actual_min == 602.5, str(ds))
    ds0 = S.useful_starts([x for x in sky_series(mid, PV1, 300, lambda m: 1.0 if (480 <= m <= 485 or m >= 600) else 0.0)], PV1, LAT, LON, "UTC", CFG5)[mid]
    check("5-minute: two adjacent useful samples (08:00, 08:05) are a start at the 08:00 sample (midpoint 08:02.5)", ds0.actual_min == 482.5, str(ds0))
    partial = S.useful_starts(sky_series(mid, PV1, 300, lambda m: 0.3 if 480 <= m < 600 else (1.0 if m >= 600 else 0.0)), PV1, LAT, LON, "UTC", CFG5)[mid]
    partial2 = S.useful_starts(sky_series(mid, PV1, 300, lambda m: 1.0 if m == 480 else (0.3 if 485 <= m < 600 else (1.0 if m >= 600 else 0.0))), PV1, LAT, LON, "UTC", CFG5)[mid]
    check("5-minute: output at 30 % of the clear sky (above the floor, under the useful fraction) is not useful, whether it follows a useful sample or comes before one",
          partial.actual_min == 602.5 and partial2.actual_min == 602.5, str((partial, partial2)))
    exact = S.useful_starts(sky_series(mid, PV1, 300, lambda m: 0.5 if m >= 600 else 0.0), PV1, LAT, LON, "UTC", CFG5)[mid]
    just_under = S.useful_starts(sky_series(mid, PV1, 300, lambda m: 1.0 if m == 480 else (0.499 if 485 <= m < 600 else (1.0 if m >= 600 else 0.0))), PV1, LAT, LON, "UTC", CFG5)[mid]
    check("5-minute: a sample exactly at the useful fraction of ITS OWN clear-sky power is useful (the start is the 10:00 sample); just under it after a useful one is not",
          exact.actual_min == 602.5 and just_under.actual_min == 602.5, str((exact, just_under)))
    facH = lambda m: 1.0 if (m in (420, 540) or m >= 720) else 0.0
    fullH = sky_series(mid, PV1, 3600, facH)
    gappedH = [x for x in fullH if (x[0] - utc_ts(2026, 10, 20)) // 60 != 480]
    dh = S.useful_starts(gappedH, PV1, LAT, LON, "UTC", CFGH)[mid]
    check("hourly: useful hours 07:00 and 09:00 with 08:00 missing are not consecutive: the start is found at the later run (about 12:00)", dh.actual_min is not None and dh.actual_min >= 660.0, str(dh))
    check("hourly: the interpolated start after a missing hour is at minute 720.399 (the 12:00 hour, found by the straight-line rule between the hour centres)", abs(dh.actual_min - 720.399) < 0.001, str(dh))
    half_h = S.useful_starts(sky_series(mid, PV1, 3600, lambda m: 0.5 if m >= 540 else 0.0), PV1, LAT, LON, "UTC", CFGH)[mid]
    check("hourly: a mean exactly at the useful fraction (50 % of the clear sky) is useful: the start is the centre of the 09:00 hour", half_h.actual_min == 570.0, str(half_h))
    dh0 = S.useful_starts([x for x in sky_series(mid, PV1, 3600, lambda m: 1.0 if m >= 420 else 0.0)], PV1, LAT, LON, "UTC", CFGH)[mid]
    check("hourly: with every hour present the first run of two useful hours is the start (07:00 or its interpolation, before 08:00)", dh0.actual_min is not None and dh0.actual_min < 480.0, str(dh0))


# ====================================================================================================== SL-08 / SL-03 orientation fit
FD0 = date(2026, 8, 15)


def clean_site(arr, seed=7, ndays=92):
    return generate(arr, FD0, ndays, lambda d: 1.0, seed, trees=(), clear_share=0.7)[0]


@section
def sl08_fit_grid_edge():
    print("\n== SL-08 orientation fit: a best candidate on the grid edge is NOT_IDENTIFIABLE, with the edge named")
    fit = lambda arr, **kw: R.fit_orientation_clear_days(clean_site(arr), arr, LAT, LON, TZ, CFG5, **kw)
    cases = [("azimuth 285 (grid ends at 270)", S.ArrayConfig("pvx", 5.0, 40.0, 285.0), "azimuth", "upper", 270.0),
             ("azimuth 75 (grid starts at 90)", S.ArrayConfig("pvx", 5.0, 40.0, 75.0), "azimuth", "lower", 90.0),
             ("tilt 75 (grid ends at 60)", S.ArrayConfig("pvx", 5.0, 75.0, 180.0), "tilt", "upper", 60.0),
             ("tilt 5 (grid starts at 10)", S.ArrayConfig("pvx", 5.0, 5.0, 180.0), "tilt", "lower", 10.0)]
    for label, arr, which, side, val in cases:
        f = fit(arr)
        check(f"{label}: NOT_IDENTIFIABLE, the best candidate is still reported, and the reason names the {side} {which} edge ({val:.0f})",
              f["verdict"] == "NOT_IDENTIFIABLE" and f["best"] is not None and any(r.startswith(f"the best {which}, {val:.0f} degrees, is on the {side} edge of the search grid") for r in f["reasons"])
              and f["basis"] == "inferred" and f"best {which} {side}" in f["on_grid_edge"] and len([r for r in f["reasons"] if which in r and "edge" in r]) == 1, str(f["reasons"]) + str(f["best"]))
    interior = fit(S.ArrayConfig("pvx", 5.0, 40.0, 160.0))
    check("an interior optimum is still IDENTIFIED, with no edge flagged", interior["verdict"] == "IDENTIFIED" and interior["reasons"] == [] and interior["on_grid_edge"] == []
          and interior["best"]["tilt_deg"] == 40.0 and interior["best"]["azimuth_deg"] == 160.0, str(interior))
    arr = S.ArrayConfig("pvx", 5.0, 40.0, 160.0)
    wide = R.fit_orientation_clear_days(clean_site(arr), arr, LAT, LON, TZ, CFG5, near_best=20.0, max_tilt_span=1e9, max_azimuth_span=1e9)
    check("a best candidate in the interior but a candidate region that reaches the grid edge is NOT_IDENTIFIABLE too (the optimum may lie beyond)",
          wide["verdict"] == "NOT_IDENTIFIABLE" and wide["best"]["tilt_deg"] == 40.0 and wide["best"]["azimuth_deg"] == 160.0 and any("region" in r and "edge" in r for r in wide["reasons"]), str(wide["reasons"]))
    narrow = R.fit_orientation_clear_days(clean_site(arr), arr, LAT, LON, TZ, CFG5, tilts=(30.0, 35.0, 40.0, 45.0), near_best=5.0, max_tilt_span=1e9, max_azimuth_span=1e9)
    check("a region that reaches both tilt edges of a narrower grid is named as such (lower and upper), and nothing is said about azimuth", narrow["verdict"] == "NOT_IDENTIFIABLE"
          and narrow["on_grid_edge"] == ["region tilt lower", "region tilt upper"] and len(narrow["reasons"]) == 2 and not any("azimuth" in r for r in narrow["reasons"]), str(narrow["reasons"]))
    one = R.fit_orientation_clear_days(clean_site(arr), arr, LAT, LON, TZ, CFG5, tilts=(40.0,), azimuths=(160.0,))
    check("a grid of a single point has no interior: NOT_IDENTIFIABLE", one["verdict"] == "NOT_IDENTIFIABLE" and one["on_grid_edge"])


@section
def sl03_fit_guards():
    print("\n== SL-03 pins: the orientation fit's guards (spans, curtailed hours, sun elevation, minimum hours, noise floor)")
    PX = S.ArrayConfig("pvx", 5.0, 40.0, 160.0)
    PO = S.ArrayConfig("pvx", 5.0, 37.0, 167.0)
    dx = clean_site(PX)
    fit = lambda **kw: R.fit_orientation_clear_days(dx, PX, LAT, LON, TZ, CFG5, **kw)
    base = fit()
    check("baseline: IDENTIFIED at the planted 40 / 160 from 107 usable hours of the 10 best days", base["verdict"] == "IDENTIFIED" and base["n_hours"] == 107 and base["n_days"] == 10 and base["relative_residual"] == 0.0045, str(base))
    # the two span guards, each on its own
    wide_t = fit(near_best=20.0, max_azimuth_span=1e9)
    wide_a = fit(near_best=20.0, max_tilt_span=1e9)
    spans = lambda f: [r for r in f["reasons"] if "span" in r]
    check("a wide candidate region fails the TILT span on its own (one span reason, and it names tilt)", wide_t["verdict"] == "NOT_IDENTIFIABLE" and len(spans(wide_t)) == 1 and "tilt" in spans(wide_t)[0]
          and wide_t["candidate_region"]["tilt_span"] == 50.0, str(wide_t["reasons"]))
    check("a wide candidate region fails the AZIMUTH span on its own (one span reason, and it names azimuth)", wide_a["verdict"] == "NOT_IDENTIFIABLE" and len(spans(wide_a)) == 1 and "azimuth" in spans(wide_a)[0]
          and wide_a["candidate_region"]["azimuth_span"] > 25, str(wide_a["reasons"]))
    check("the residual limit is applied on its own", fit(max_residual=0.001)["verdict"] == "NOT_IDENTIFIABLE" and "residual" in fit(max_residual=0.001)["reasons"][0])
    # the noise floor widens the region
    nf = fit(residual_floor=1.0, max_tilt_span=1e9, max_azimuth_span=1e9)
    check("the residual floor sets how far from the best a candidate may be: a large floor brings every candidate into the region", nf["candidate_region"]["n"] > 100 and nf["candidate_region"]["n"] > fit(residual_floor=0.0)["candidate_region"]["n"], str(nf["candidate_region"]))
    fo = R.fit_orientation_clear_days(clean_site(PO), PO, LAT, LON, TZ, CFG5)
    check("the default floor keeps two neighbouring tilts in the region of an off-grid optimum (without the floor only one)", fo["candidate_region"]["n"] == 2 and fo["candidate_region"]["tilt_range"] == [40.0, 45.0]
          and R.fit_orientation_clear_days(clean_site(PO), PO, LAT, LON, TZ, CFG5, residual_floor=0.0)["candidate_region"]["n"] == 1, str(fo["candidate_region"]))
    # sun elevation gate
    n40, n14, n1 = fit(min_sun_el=40.0)["n_hours"], base["n_hours"], fit(min_sun_el=1.0)["n_hours"]
    check("hours with the sun under min_sun_el are left out (46 at 40 degrees, 107 at 14, 132 at 1)", (n40, n14, n1) == (46, 107, 132), f"{n40} {n14} {n1}")
    # minimum hours
    few = fit(min_hours=10 ** 6)
    check("under min_hours usable hours: INSUFFICIENT_DATA with the count in the reason (not the later 'no candidate' reason)", few["verdict"] == "INSUFFICIENT_DATA" and few["best"] is None
          and few["reasons"] == ["107 usable hours, need 1000000"], str(few["reasons"]))
    # curtailed hours are left out
    co = clean_site(PO)
    curt = [(t0, w * 0.35, True) if (9 <= datetime.fromtimestamp(t0, tz=UTC).hour < 15 and datetime.fromtimestamp(t0, tz=UTC).day % 4) else (t0, w) for t0, w in co]
    fc, fp = R.fit_orientation_clear_days(curt, PO, LAT, LON, TZ, CFG5), R.fit_orientation_clear_days(co, PO, LAT, LON, TZ, CFG5)
    check("curtailed hours are left out of the fit: 97 usable hours against 107 on the same data unflagged, and the same answer", fc["n_hours"] == 97 and fp["n_hours"] == 107
          and fc["verdict"] == "IDENTIFIED" and fc["best"]["tilt_deg"] == fp["best"]["tilt_deg"] and fc["best"]["azimuth_deg"] == fp["best"]["azimuth_deg"] and fc["relative_residual"] < 0.03, str(fc["relative_residual"]))
    curt2 = [(t0, w * 0.35, True) if datetime.fromtimestamp(t0, tz=UTC).hour in (11, 12) else (t0, w) for t0, w in co]
    f2 = R.fit_orientation_clear_days(curt2, PO, LAT, LON, TZ, CFG5)
    check("curtailed hours on the best days themselves (UTC 11 and 12 flagged every day) are left out: 87 usable hours, the same answer and a small residual; kept, the throttled hours would spoil the fit",
          f2["n_hours"] == 87 and f2["verdict"] == "IDENTIFIED" and f2["best"]["tilt_deg"] == fp["best"]["tilt_deg"] and f2["best"]["azimuth_deg"] == fp["best"]["azimuth_deg"] and f2["relative_residual"] < 0.03,
          str((f2["n_hours"], f2["relative_residual"])))
    # n_top_days
    check("only the n_top_days highest-energy days are used", fit(n_top_days=3)["n_days"] == 3 and fit(n_top_days=3)["n_hours"] == 35)


# ====================================================================================================== SL-03 paired season change
PD0, PN, PASOF = date(2026, 8, 25), 82, utc_ts(2026, 11, 15)
_PAIR = {}


def pair_sites():
    if not _PAIR:
        site = lambda fn, n=PN: generate(PV1, PD0, n, fn, 1, clear_share=0.7)[0]
        _PAIR.update(stable=site(lambda d: 0.5), cleared=site(lambda d: 0.5 if (d - PD0).days < 61 else 0.0), shaded=site(lambda d: 0.0 if (d - PD0).days < 61 else 1.0),
                     cleared_long=site(lambda d: 0.5 if (d - PD0).days < 61 else 0.0, PN + 14), bare=site(lambda d: 0.0),
                     cloudy=generate(PV1, PD0, PN, lambda d: 0.5, 1, clear_share=0.0)[0],
                     future_clear=generate(PV1, PD0 + timedelta(days=PN), 14, lambda d: 0.5, 2, clear_share=1.0)[0])
    return _PAIR


def paired(samples, **kw):
    # EDIT (season redesign, r10): the SL-03 pins below are the exact numbers, keyword rules and clear-day selection of the CELL-based paired check that the redesign replaced.
    # They are kept unchanged as the record of that function, which stays in the tree as `_legacy_detect_season_change_paired` (nothing shipped calls it). The shipped paired
    # check has its own pins in test_intel_shade_season_redesign.py (numbers, verdict rules, leak-freedom, sparse evidence, direction, weather).
    return S._legacy_detect_season_change_paired(samples, PV1, LAT, LON, PASOF, CFG5, lookback_days=42, window_days=21, **kw)


@section
def sl03_paired_pins():
    print("\n== SL-03 pins: the paired-cell season comparison (numbers, verdict rules, look-ahead, clear-day selection)")
    p = pair_sites()
    rs, rc, rn = paired(p["stable"]), paired(p["cleared"]), paired(p["shaded"])
    pick = lambda r: (r["verdict"], r["median_diff"], r["share_up"], r["share_down"], r["n_common_cells"], r["n_shaded_common_cells"], r["median_diff_all_common"])
    check("stable site: the exact numbers", pick(rs) == ("NO_CHANGE", -0.002, 0.0, 0.083, 52, 12, -0.0), str(pick(rs)))
    check("planted clearing: the exact numbers (units of both atlases expressed in the early one; shaded = under 0.9 in either window)", pick(rc) == ("LEAF_DROP_OR_CLEARING", 0.217, 0.75, 0.083, 52, 12, 0.001), str(pick(rc)))
    check("planted new shading: NEW_SHADING with the exact numbers", pick(rn) == ("NEW_SHADING", -0.435, 0.0, 0.833, 52, 12, -0.002), str(pick(rn)))
    # verdict rules: both conditions are needed
    check("clearing: needs the median as well as the share (median_up 0.5 -> NO_CHANGE); needs the share as well as the median (share_up 0.99 -> NO_CHANGE)",
          paired(p["cleared"], median_up=0.5)["verdict"] == "NO_CHANGE" and paired(p["cleared"], share_up=0.99, median_up=0.01)["verdict"] == "NO_CHANGE"
          and paired(p["cleared"], share_up=0.5, median_up=0.2)["verdict"] == "LEAF_DROP_OR_CLEARING")
    check("new shading: needs the share as well as the median (share_down 0.999 -> NO_CHANGE), and the median as well as the share (median_down -0.9 -> NO_CHANGE)",
          paired(p["shaded"], share_down=0.999)["verdict"] == "NO_CHANGE" and paired(p["shaded"], median_down=-0.9)["verdict"] == "NO_CHANGE")
    check("the default 5-minute thresholds: a stable site with share_down 0 is still NO_CHANGE (median -0.002 is above the -0.15 default); a clearing with share_down 0 is not NEW_SHADING",
          paired(p["stable"], share_down=0.0)["verdict"] == "NO_CHANGE" and paired(p["cleared"], share_down=0.0)["verdict"] == "LEAF_DROP_OR_CLEARING")
    check("the default clearing thresholds: a stable site with share_up 0 is NO_CHANGE (median -0.002 under the 0.05 default)", paired(p["stable"], share_up=0.0)["verdict"] == "NO_CHANGE")
    # INSUFFICIENT_DATA needs either cell count to be short
    short_c, short_s = paired(p["stable"], min_common_cells=10 ** 5), paired(p["stable"], min_shaded_cells=10 ** 5)
    check("too few common cells alone, and too few shaded cells alone, give INSUFFICIENT_DATA with the counts", short_c["verdict"] == "INSUFFICIENT_DATA" and short_s["verdict"] == "INSUFFICIENT_DATA"
          and "common cells" in short_c["detail"] and short_c["median_diff"] is None, str(short_c["detail"]))
    check("the verdict carries the counts of both atlases and the windows", (rc["n_early_cells"], rc["n_late_cells"]) == (324, 243) and rc["early_window"] == ["2026-10-04", "2026-10-25"] and rc["late_window"] == ["2026-10-25", "2026-11-15"], str((rc["n_early_cells"], rc["n_late_cells"])))
    # shaded definition: under 0.9 in either window
    check("shaded cells are those under 0.9 in at least one window (12 of 52); every common cell is compared for median_diff_all_common", rc["n_shaded_common_cells"] == 12 and rc["n_common_cells"] == 52)
    # a bare-canopy site (cells between 0.5 and 0.9: shaded, but not dark): the shaded cut is 0.9 of the transmission
    rb = paired(p["bare"])
    check("a stable bare-canopy site: the cells with transmission between 0.5 and 0.9 count as shaded (12 shaded common cells; a cut at 0.5 would leave under 10 and give INSUFFICIENT_DATA)",
          pick(rb) == ("NO_CHANGE", 0.0, 0.0, 0.083, 52, 12, 0.0), str(rb)[:200])
    # samples after the as-of time do not change the result (leak-free)
    check("samples AFTER the as-of time change nothing (a result from 96 days of data equals the one from the first 82)", paired(p["cleared_long"]) == rc)
    check("... also when those later days are all clear while the window's days are all cloudy (they must not move the clear-day selection of the late window)",
          paired(p["cloudy"] + p["future_clear"]) == paired(p["cloudy"]) and paired(p["cloudy"])["verdict"] == "NO_CHANGE")
    # clearest days
    mid = date(2026, 10, 20)
    days = []
    for k in range(10):
        d = mid + timedelta(days=k)
        t0 = utc_ts(d.year, d.month, d.day)
        f = 1.0 if k < 6 else 0.3
        for i in range(12):
            t = t0 + 11 * 3600 + i * 300
            g = S._geometry(t, PV1, LAT, LON, CFG5, {})
            days.append((t, g[2] * f))
    kept = {int(x[0] // 86400) for x in S._clearest_days(days, PV1, LAT, LON, CFG5, {})}
    check("a window keeps only its clear days (the 6 clear of 10; the overcast ones are dropped, not all kept)", kept == {int(utc_ts(2026, 10, 20 + k) // 86400) for k in range(6)}, str(sorted(kept)))
    kept4 = {int(x[0] // 86400) for x in S._clearest_days(days, PV1, LAT, LON, CFG5, {}, keep_frac=0.99, min_days=8)}
    check("at least min_days days are kept (the best ones)", len(kept4) == 8 and kept4 >= {int(utc_ts(2026, 10, 20 + k) // 86400) for k in range(6)}, str(len(kept4)))
    check("the evidence: a paired NEW_SHADING blocks, a paired LEAF_DROP_OR_CLEARING blocks, a quiet one passes (planted data)",
          R.confidence_evidence({}, season_verdicts={"pv1": "no_change"}, paired_season={"pv1": rn})["criteria"]["no_leaf_season_shift"]["status"] == "FAIL"
          and R.confidence_evidence({}, season_verdicts={"pv1": "no_change"}, paired_season={"pv1": rc})["criteria"]["no_leaf_season_shift"]["status"] == "FAIL"
          and R.confidence_evidence({}, season_verdicts={"pv1": "no_change"}, paired_season={"pv1": rs})["criteria"]["no_leaf_season_shift"]["status"] == "PASS")


# ====================================================================================================== SL-09 CLI
@section
def sl09_cli():
    print("\n== SL-09 the CLI: --max-curtailed-share, and the exporter's curtailment declaration read from the export")
    r = curtailed_runs()
    s = hourly_site()
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "arrays.json").write_text(json.dumps({"pv1": {"kwp": 5.0, "tilt_deg": 35.0, "azimuth_deg": 180.0}, "pv2": {"kwp": 3.0, "tilt_deg": 30.0, "azimuth_deg": 90.0}}), encoding="utf-8")
        (td / "fc.json").write_text(json.dumps({"format": R.FORECAST_FORMAT, "days": {d.isoformat(): {"sources": dict(f.sources)} for d, f in s["fcs"].items()}}), encoding="utf-8")
        arrays = {k: [list(x) for x in v] for k, v in r["samples"].items()}

        def cli(extra_export, *flags):
            (td / "export.json").write_text(json.dumps({"format": S.EXPORT_FORMAT, "interval_s": 3600, "arrays": arrays, **extra_export}), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = R.main(["--export", str(td / "export.json"), "--arrays", str(td / "arrays.json"), "--lat", str(LAT), "--lon", str(LON), "--tz", TZ, "--forecasts", str(td / "fc.json"),
                             "--relearn-days", "14", *flags])
            return rc, json.loads(buf.getvalue())
        rc, out = cli({"_report": {"curtailment_configured": True}}, "--max-curtailed-share", "0.2")
        cu = out["backtest"]["curtailment"]
        check("--max-curtailed-share reaches the backtest, and the export's _report.curtailment_configured is read", rc == 0 and cu["max_curtailed_share"] == 0.2 and cu["configured"] is True and cu["n_excluded_days"] >= 5
              and cu["n_excluded_correction_pairs"] == len(PRE) + len(STREAK) + 3, str(cu))
        rc, out = cli({}, )
        cu = out["backtest"]["curtailment"]
        check("without the flag nothing is excluded; without a _report the declaration is unknown (None) and the criterion cannot pass on it",
              rc == 0 and cu["max_curtailed_share"] is None and cu["n_excluded_days"] == 0 and cu["configured"] is None and cu["flag_seen"] is True, str(cu))
        rc, out = cli({"_report": {"curtailment_configured": "yes"}})
        check("a declaration that is not a boolean is ignored (None)", out["backtest"]["curtailment"]["configured"] is None)
        ecc = R._export_curtailment_configured
        check("the declaration reader: True and False are read; anything else (missing, a string, a number, a _report that is not a mapping) is None",
              ecc({"_report": {"curtailment_configured": True}}) is True and ecc({"_report": {"curtailment_configured": False}}) is False and ecc({}) is None
              and ecc({"_report": {"curtailment_configured": "yes"}}) is None and ecc({"_report": {"curtailment_configured": 1}}) is None and ecc({"_report": "x"}) is None)
        rc, out = cli({"_report": {"curtailment_configured": False}})
        check("a declared 'not configured' is passed on as False", out["backtest"]["curtailment"]["configured"] is False
              and out["evidence"]["criteria"]["enough_uncurtailed_days"]["status"] == "INSUFFICIENT_DATA")


# ====================================================================================================== RC-01 .. RC-04 (re-check of the fixes)
@section
def rc_recheck_followups():
    print("\n== RC-01..04 follow-ups of the independent re-check: signal wording, key types, flag_seen type, the side of the band")
    need = R.PROPOSED["min_validated_days"]
    ev_cu = lambda **kw: R.confidence_evidence({"n_days": 100, "curtailment": {"n_uncurtailed_days": need + 5, **kw}})["criteria"]["enough_uncurtailed_days"]
    # RC-01: the detail names the case that applied
    off = ev_cu(configured=False, flag_seen=True)
    none = ev_cu(configured=None, flag_seen=False)
    check("RC-01: declared not configured, flags present: INSUFFICIENT_DATA and the detail says the declaration won (not that no flag exists)",
          off["status"] == "INSUFFICIENT_DATA" and "NOT configured" in off["detail"] and "wins" in off["detail"] and "no sample carries" not in off["detail"], off["detail"])
    check("RC-01: no declaration, no flag: INSUFFICIENT_DATA and the detail says no sample carries a flag (and never mentions a declared 'not configured')",
          none["status"] == "INSUFFICIENT_DATA" and "no sample carries a curtailment flag" in none["detail"] and "NOT configured" not in none["detail"], none["detail"])
    check("RC-01: a declared True and a flag seen with no declaration both PASS, with no remark",
          ev_cu(configured=True, flag_seen=False)["status"] == "PASS" and ev_cu(configured=None, flag_seen=True)["status"] == "PASS"
          and "never checked" not in ev_cu(configured=True, flag_seen=False)["detail"] and "never checked" not in ev_cu(configured=None, flag_seen=True)["detail"])
    # RC-04: flag_seen must be a real True
    check("RC-04: flag_seen as the string 'no' or the number 1 is not a seen flag (only True is): INSUFFICIENT_DATA",
          ev_cu(configured=None, flag_seen="no")["status"] == "INSUFFICIENT_DATA" and ev_cu(configured=None, flag_seen=1)["status"] == "INSUFFICIENT_DATA"
          and ev_cu(configured=None, flag_seen=True)["status"] == "PASS")
    # RC-02: array names that are not all strings do not crash the season criterion
    P = lambda v: {"verdict": v, "median_diff": 0.0, "share_up": 0.0, "share_down": 0.0, "n_common_cells": 30}
    ce = lambda sv, pn: R.confidence_evidence({"n_days": 100}, season_verdicts=sv, paired_season=pn)["criteria"]["no_leaf_season_shift"]
    mixed = ce({1: "no_change", "pv2": "no_change"}, {1: P("NO_CHANGE"), "pv2": P("NO_CHANGE")})
    check("RC-02: array names of mixed types (1 and 'pv2') do not crash the season criterion; complete and conclusive input still PASSes", mixed["status"] == "PASS", str(mixed))
    check("RC-02: ... a paired detection on the non-string name is still a FAIL, and a missing paired verdict for it is INSUFFICIENT_DATA",
          ce({1: "no_change", "pv2": "no_change"}, {1: P("NEW_SHADING"), "pv2": P("NO_CHANGE")})["status"] == "FAIL"
          and ce({1: "no_change", "pv2": "no_change"}, {"pv2": P("NO_CHANGE")})["status"] == "INSUFFICIENT_DATA")
    # RC-03: the warning names the side of the band; the rounded median can look like the edge itself
    low = R.forecast_bias(fbrows([("2026-10", 12, 7.996, 10.0)]))
    high = R.forecast_bias(fbrows([("2026-10", 12, 12.501, 10.0)]))
    check("RC-03: 0.7996 (shown as 0.8) is reported as below the band, 1.2501 (shown as 1.25) as above it, in the warning",
          low["biased"] is True and "(12 days) 0.8 below" in low["warning"] and high["biased"] is True and "(12 days) 1.25 above" in high["warning"], f"{low['warning']} | {high['warning']}")
    both = R.forecast_bias(fbrows([("2026-10", 12, 7.94, 10.0), ("2026-11", 12, 12.86, 10.0)]))
    check("RC-03: two opposite months: each month carries its own side in the warning, in month order",
          "months outside the band: 2026-10 (12 days) 0.794 below, 2026-11 (12 days) 1.286 above" in both["warning"] and both["months_biased"] == {"2026-10": 0.794, "2026-11": 1.286}, both["warning"])
    inside = R.forecast_bias(fbrows([("2026-10", 12, 8.0, 10.0)]))
    check("RC-03: a month exactly on the edge is inside the band and the warning stays empty", inside["biased"] is False and inside["warning"] is None)


# ====================================================================================================== owner decision r8: the season criterion is conservative
# "A paired-cell verdict of INSUFFICIENT_DATA must prevent the season criterion from contributing a PASS towards HIGH confidence. The block detector can remain
# informative and can identify suspected changes, but it must not substitute for missing evidence. Distinguish NOT_PROVEN from a measured FAIL. Thresholds unchanged."
R8_SEASON = "no_leaf_season_shift"
R8_ND, R8_PN = "no_change", "NO_CHANGE"                      # the conclusive block-detector verdict, the conclusive paired verdict
R8_P = lambda v: {"verdict": v, "median_diff": 0.0, "share_up": 0.0, "share_down": 0.0, "n_common_cells": 30}
R8_DAY = dict(forecast_age_h=6.0, sources_kwh=[12.0, 13.0], rain_or_heavy_cloud=False, day_path_coverage=0.97)
R8_BT = {                                                    # a hand-built backtest that passes every criterion except the season one (which comes from the call)
    "n_days": 100, "interval_s": 300,
    "curtailment": {"n_uncurtailed_days": 100, "configured": True, "flag_seen": True},
    "forecast_bias": {"biased": False, "median_ratio": 1.0},
    "p10": {"n": 100, "day": {"coverage": 0.95, "wilson_lower": 0.9, "held": 95}, "morning_shade": {"n": 100, "coverage": 0.95, "wilson_lower": 0.9, "held": 95}},
    "daily": {"median_abs_pct": 5.0, "median_abs_pct_upper95": 8.0},
    "variants": {"shade": {"hourly_mae_wh": 80.0, "morning_hourly_mae_wh": 80.0}, "no_shade": {"hourly_mae_wh": 100.0, "morning_hourly_mae_wh": 120.0}},
    "policy": {"n_days": 100, "opportunities": 30, "shade": {"n_go": 20, "false_go": 0, "missed": 2}, "no_shade": {"false_go": 0}},
}
R8_PROPOSED = {"min_validated_days": 60, "p10_min_coverage": 0.90, "p10_wilson_lower_min": 0.80, "max_median_daily_error_pct": 15.0, "max_forecast_age_h": 18.0,
               "max_source_disagreement_pct": 25.0, "min_path_coverage": 0.90, "season_lookback_days": 21, "min_go_decisions": 10, "max_false_go": 0,
               "derived_bound_quantile": 0.03, "go_margin_frac": 0.15, "morning_before_hour": 11, "uncurtailed_share_max": 0.20, "bias_ratio_low": 0.80,
               "bias_ratio_high": 1.25, "bias_min_days": 10, "bias_class_clear": 0.70, "bias_class_mixed": 0.35, "min_hourly_atlas_days": 14,
               "paired_window_days": 21, "paired_lookback_days": 42}                                     # the PROPOSED block as it stood before r8: it must not move


def r8_ev(bt=None, **kw):
    return R.confidence_evidence(R8_BT if bt is None else bt, **kw)


def r8_season(**kw):
    return R.confidence_evidence({}, **kw)["criteria"][R8_SEASON]


@section
def owner_r8_season_matrix():
    print("\n== owner r8 season criterion, one array: every block-detector verdict x every paired verdict (PASS only for no_change x NO_CHANGE)")
    NONE = "missing"
    blocks = ("no_change", "insufficient_data", "transmission_up", "garbage", NONE)
    paireds = ("NO_CHANGE", "INSUFFICIENT_DATA", "LEAF_DROP_OR_CLEARING", "NEW_SHADING", "MAYBE", NONE)
    PA, NP, FA = "PASS", "INSUFFICIENT_DATA", "FAIL"
    want = {                       # written out by hand (not computed): a detection is a FAIL whatever the other side says; one conclusive pair is the only PASS; the rest is NOT PROVEN
        "no_change":         (PA, NP, FA, FA, NP, NP),
        "insufficient_data": (NP, NP, FA, FA, NP, NP),
        "transmission_up":   (FA, FA, FA, FA, FA, FA),
        "garbage":           (NP, NP, FA, FA, NP, NP),
        NONE:                (NP, NP, FA, FA, NP, NP),
    }
    for b in blocks:
        for i, p in enumerate(paireds):
            w = want[b][i]
            ev = R.confidence_evidence({}, season_verdicts={} if b == NONE else {"pv1": b}, paired_season=None if p == NONE else {"pv1": R8_P(p)})
            c = ev["criteria"][R8_SEASON]
            probs = c.get("problems")
            ok = (c["status"] == w and (R8_SEASON in (ev.get("failed") or [])) == (w == FA) and (R8_SEASON in (ev.get("not_proven") or [])) == (w == NP)
                  and ev["classification"] == "NOT_PROVEN" and (R8_SEASON in ev["blocking"]) == (w != PA)
                  and (probs == [] and not c["detail"].startswith(("NOT PROVEN", "FAIL")) if w == PA else
                       bool(probs) and c["detail"].startswith("NOT PROVEN") and not any(x.startswith("measured") for x in probs) if w == NP else
                       bool(probs) and c["detail"].startswith("FAIL (measured") and any(x.startswith("measured") and "pv1" in x for x in probs)))
            check(f"block {b!r} x paired {p!r}: {w} (and listed under {'failed' if w == FA else 'not_proven' if w == NP else 'neither'}, the detail and problems say which)", ok, f"{c['status']} {c['detail'][:80]} {probs}")


@section
def owner_r8_season_arrays_and_inputs():
    print("\n== owner r8 season criterion: several arrays, a missing input, the exact words, the constants and the unchanged thresholds")
    ND, PN, P, ce = R8_ND, R8_PN, R8_P, r8_season
    # two arrays, one conclusive and one not
    c = ce(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P(PN), "pv2": P("INSUFFICIENT_DATA")})
    check("two arrays, pv1 conclusive and pv2's paired check could not run: NOT PROVEN; the one problem names pv2 and its INSUFFICIENT_DATA, pv1 is not mentioned",
          c["status"] == "INSUFFICIENT_DATA" and len(c["problems"]) == 1 and c["problems"][0].startswith("not proven: pv2:") and "INSUFFICIENT_DATA" in c["problems"][0]
          and "pv2" in c["detail"] and "pv1" not in c["detail"] and c["detail"].startswith("NOT PROVEN"), str(c["problems"]))
    c = ce(season_verdicts={"pv1": ND, "pv2": "insufficient_data"}, paired_season={"pv1": P(PN), "pv2": P(PN)})
    check("two arrays, pv2's block detector has too little data although its paired check is conclusive: NOT PROVEN, naming pv2 and the block detector",
          c["status"] == "INSUFFICIENT_DATA" and c["problems"] == ["not proven: pv2: block detector says insufficient_data"], str(c["problems"]))
    c = ce(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P(PN)})
    check("an array present only in the block-detector input (no paired verdict for pv2): NOT PROVEN, not ignored (a union of the arrays, not an intersection)",
          c["status"] == "INSUFFICIENT_DATA" and c["problems"] == ["not proven: pv2: no paired verdict"], str(c["problems"]))
    c = ce(season_verdicts={"pv1": ND}, paired_season={"pv1": P(PN), "pv2": P(PN)})
    check("an array present only in the paired input (no block-detector verdict for pv2): NOT PROVEN, naming pv2",
          c["status"] == "INSUFFICIENT_DATA" and c["problems"] == ["not proven: pv2: no block-detector verdict"], str(c["problems"]))
    c = ce(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P(PN), "pv2": P("NEW_SHADING")})
    check("two arrays, pv2 has a paired detection: a measured FAIL naming pv2 only", c["status"] == "FAIL" and c["problems"] == ["measured: pv2: paired check says NEW_SHADING"]
          and c["detail"].startswith("FAIL (measured") and "pv2" in c["detail"] and "pv1" not in c["detail"], str(c["problems"]))
    c = ce(season_verdicts={"pv1": "transmission_down_suspected", "pv2": ND}, paired_season={"pv1": P(PN), "pv2": P("INSUFFICIENT_DATA")})
    check("a detection on pv1 next to evidence missing on pv2: FAIL (the detection outranks), and BOTH are listed, the measured one first",
          c["status"] == "FAIL" and c["problems"] == ["measured: pv1: block detector says transmission_down_suspected",
                                                         "not proven: pv2: paired verdict INSUFFICIENT_DATA (the paired check could not run; 30 common cells)"]
          and "evidence also missing" in c["detail"], str(c["problems"]))
    both = ce(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P(PN), "pv2": P(PN)})
    check("two arrays, both conclusive on both checks: PASS with no problems, the block verdicts as the value, the paired block reported",
          both["status"] == "PASS" and both["problems"] == [] and both["value"] == {"pv1": ND, "pv2": ND} and set(both["paired"]) == {"pv1", "pv2"}
          and not both["detail"].startswith(("NOT PROVEN", "FAIL")), str(both))
    # a detection next to INSUFFICIENT_DATA on the SAME array stays a FAIL
    check("a paired INSUFFICIENT_DATA next to a block detection (transmission_up / transmission_down_suspected) is still a FAIL, not demoted to NOT PROVEN",
          all(ce(season_verdicts={"pv1": b}, paired_season={"pv1": P("INSUFFICIENT_DATA")})["status"] == "FAIL" for b in ("transmission_up", "transmission_down_suspected")))
    check("... and a block insufficient_data next to a paired detection is a FAIL too",
          all(ce(season_verdicts={"pv1": "insufficient_data"}, paired_season={"pv1": P(v)})["status"] == "FAIL" for v in ("LEAF_DROP_OR_CLEARING", "NEW_SHADING")))
    # the paired check not supplied: used to PASS on the block detector alone
    for label, kw in (("None", dict(paired_season=None)), ("an empty dict", dict(paired_season={})), ("left out", {})):
        c = ce(season_verdicts={"pv1": ND}, **kw)
        check(f"paired_season {label} with a block no_change: NOT PROVEN (was PASS), the problem says the paired check was not supplied",
              c["status"] == "INSUFFICIENT_DATA" and c["problems"] == ["not proven: pv1: no paired verdict (the paired check was not supplied)"] and c["value"] == {"pv1": ND}, str(c.get("problems")))
    c = ce(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={})
    check("... two arrays: both are named", c["status"] == "INSUFFICIENT_DATA" and len(c["problems"]) == 2 and all("paired check was not supplied" in x for x in c["problems"]), str(c["problems"]))
    # the paired check supplied but no block-detector verdicts
    for label, kw in (("empty", dict(season_verdicts={})), ("None", dict(season_verdicts=None)), ("left out", {})):
        c = ce(paired_season={"pv1": P(PN)}, **kw)
        check(f"paired NO_CHANGE with season_verdicts {label}: NOT PROVEN, naming the missing block-detector verdict", c["status"] == "INSUFFICIENT_DATA" and c["problems"] == ["not proven: pv1: no block-detector verdict"], str(c.get("problems")))
        check(f"paired NEW_SHADING with season_verdicts {label}: a measured FAIL", ce(paired_season={"pv1": P("NEW_SHADING")}, **kw)["status"] == "FAIL")
    # nothing supplied
    for label, kw in (("nothing", {}), ("None and None", dict(season_verdicts=None, paired_season=None)), ("{} and {}", dict(season_verdicts={}, paired_season={}))):
        c = ce(**kw)
        check(f"{label} supplied: NOT PROVEN with the detail 'not supplied'", c["status"] == "INSUFFICIENT_DATA" and "not supplied" in c["detail"] and c["detail"].startswith("NOT PROVEN")
              and c["problems"] and c["problems"][0].startswith("not proven"), str(c))
    # exact strings only
    check("the verdict strings are compared exactly: 'NO_CHANGE' from the block detector and 'no_change' from the paired check are not recognised (NOT PROVEN, never a pass)",
          ce(season_verdicts={"pv1": "NO_CHANGE"}, paired_season={"pv1": P(PN)})["status"] == "INSUFFICIENT_DATA"
          and ce(season_verdicts={"pv1": ND}, paired_season={"pv1": P("no_change")})["status"] == "INSUFFICIENT_DATA"
          and ce(season_verdicts={"pv1": ND}, paired_season={"pv1": P(None)})["status"] == "INSUFFICIENT_DATA" and ce(season_verdicts={"pv1": None}, paired_season={"pv1": P(PN)})["status"] == "INSUFFICIENT_DATA")
    junk_b = ("", "no", "change", "no_chang", "no_change ", " no_change", "no_change\n", "NO_CHANGE", "No_Change")
    junk_p = ("", "NO", "CHANGE", "NO_CHANG", "NO_CHANGE ", " NO_CHANGE", "NO_CHANGE\n", "no_change", "No_Change")
    check("no substring, prefix, padded or re-cased spelling of a verdict is a pass: only the exact words count (an 'x in verdict' style compare would let these through)",
          all(ce(season_verdicts={"pv1": b}, paired_season={"pv1": P(PN)})["status"] == "INSUFFICIENT_DATA" for b in junk_b)
          and all(ce(season_verdicts={"pv1": ND}, paired_season={"pv1": P(p)})["status"] == "INSUFFICIENT_DATA" for p in junk_p))
    check("an unrecognised verdict is named with its text, on the side it came from", "block-detector verdict 'garbage' not recognised" in ce(season_verdicts={"pv1": "garbage"}, paired_season={"pv1": P(PN)})["problems"][0]
          and "paired verdict 'MAYBE' missing or not recognised" in ce(season_verdicts={"pv1": ND}, paired_season={"pv1": P("MAYBE")})["problems"][0])
    check("a paired entry that is not a mapping is NOT PROVEN, not a crash", ce(season_verdicts={"pv1": ND}, paired_season={"pv1": "NO_CHANGE"})["status"] == "INSUFFICIENT_DATA")
    # the block detector stays informative: its detections are still reported and still FAIL
    c = ce(season_verdicts={"pv1": "transmission_up"}, paired_season={"pv1": P(PN)})
    check("the block detector stays informative: transmission_up still FAILs although the paired check says NO_CHANGE, and is reported under value and problems",
          c["status"] == "FAIL" and c["value"] == {"pv1": "transmission_up"} and c["problems"] == ["measured: pv1: block detector says transmission_up"], str(c["problems"]))
    # constants and thresholds
    paired_all = set(S.PAIRED_VERDICTS)
    check("the paired constants of the report match shade.PAIRED_VERDICTS: the conclusive no-change value, the two detections, and INSUFFICIENT_DATA make up the four",
          getattr(R, "PAIRED_NO_CHANGE", None) == "NO_CHANGE" and getattr(R, "PAIRED_NO_CHANGE", None) in paired_all and set(getattr(R, "PAIRED_BAD", ())) == {"LEAF_DROP_OR_CLEARING", "NEW_SHADING"}
          and set(getattr(R, "PAIRED_BAD", ())) | {getattr(R, "PAIRED_NO_CHANGE", None), "INSUFFICIENT_DATA"} == paired_all, str(S.PAIRED_VERDICTS))
    check("the block constants: no_change is the conclusive verdict, the two detections are unchanged", getattr(R, "BLOCK_NO_CHANGE", None) == "no_change" and R.BLOCK_BAD == ("transmission_up", "transmission_down_suspected"))
    check("the PROPOSED thresholds are unchanged by r8 (every key and value, and no key added or removed)", R.PROPOSED == R8_PROPOSED,
          str({k: (R.PROPOSED.get(k), R8_PROPOSED.get(k)) for k in set(R.PROPOSED) | set(R8_PROPOSED) if R.PROPOSED.get(k) != R8_PROPOSED.get(k)}))


@section
def owner_r8_failed_and_not_proven_lists():
    print("\n== owner r8 evidence: `failed` (measured) and `not_proven` (evidence missing) next to `blocking`; an all-PASS control that discriminates")
    ND, PN, P = R8_ND, R8_PN, R8_P
    both_ok = dict(season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P(PN), "pv2": P(PN)})
    ctl = r8_ev(**R8_DAY, **both_ok)
    check("control: with every criterion passing and the season check conclusive on both checks of both arrays: HIGH, nothing blocking, failed == [], not_proven == []",
          ctl["classification"] == "HIGH" and ctl["blocking"] == [] and ctl.get("failed") == [] and ctl.get("not_proven") == [] and all(c["status"] == "PASS" for c in ctl["criteria"].values()),
          str({k: c["status"] for k, c in ctl["criteria"].items() if c["status"] != "PASS"}))
    # the only blocker is the season criterion, because the paired check could not run on one array
    nop = r8_ev(**R8_DAY, season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P(PN), "pv2": P("INSUFFICIENT_DATA")})
    check("only the season criterion differs and the paired check could not run on pv2: NOT_PROVEN, blocking == [season], failed == [], not_proven == [season]",
          nop["classification"] == "NOT_PROVEN" and nop["blocking"] == [R8_SEASON] and nop.get("failed") == [] and nop.get("not_proven") == [R8_SEASON]
          and all(c["status"] == "PASS" for k, c in nop["criteria"].items() if k != R8_SEASON), str(nop["blocking"]))
    check("the same with no paired check at all (block detector no_change on both arrays): NOT_PROVEN, failed == [], not_proven == [season] (it used to be HIGH)",
          (lambda e: e["classification"] == "NOT_PROVEN" and e["blocking"] == [R8_SEASON] and e.get("failed") == [] and e.get("not_proven") == [R8_SEASON])(
              r8_ev(**R8_DAY, season_verdicts={"pv1": ND, "pv2": ND}, paired_season=None)))
    # a measured detection
    det = r8_ev(**R8_DAY, season_verdicts={"pv1": ND, "pv2": ND}, paired_season={"pv1": P(PN), "pv2": P("LEAF_DROP_OR_CLEARING")})
    check("a measured detection (paired LEAF_DROP_OR_CLEARING on pv2): NOT_PROVEN, blocking == [season], failed == [season], not_proven == []",
          det["classification"] == "NOT_PROVEN" and det["blocking"] == [R8_SEASON] and det.get("failed") == [R8_SEASON] and det.get("not_proven") == [], str({k: det.get(k) for k in ("blocking", "failed", "not_proven")}))
    det_block = r8_ev(**R8_DAY, season_verdicts={"pv1": "transmission_up", "pv2": ND}, paired_season={"pv1": P("INSUFFICIENT_DATA"), "pv2": P(PN)})
    check("a block detection next to a paired INSUFFICIENT_DATA on the same array: still failed == [season], not_proven == [] (a FAIL outranks missing evidence)",
          det_block.get("failed") == [R8_SEASON] and det_block.get("not_proven") == [] and det_block["blocking"] == [R8_SEASON], str({k: det_block.get(k) for k in ("blocking", "failed", "not_proven")}))
    # the lists in criteria order, with other criteria of both kinds
    mix1 = r8_ev(**{**R8_DAY, "forecast_age_h": 40.0}, season_verdicts={"pv1": ND}, paired_season={"pv1": P("INSUFFICIENT_DATA")})
    check("another criterion FAILs (stale forecast) and the season is NOT PROVEN: failed == [fresh_forecast], not_proven == [season], blocking == both in criteria order",
          mix1.get("failed") == ["fresh_forecast"] and mix1.get("not_proven") == [R8_SEASON] and mix1["blocking"] == ["fresh_forecast", R8_SEASON], str({k: mix1.get(k) for k in ("blocking", "failed", "not_proven")}))
    mix2 = r8_ev(**{**R8_DAY, "sources_kwh": [12.0]}, season_verdicts={"pv1": "transmission_up"}, paired_season={"pv1": P(PN)})
    check("another criterion is NOT PROVEN (one forecast source) and the season is a measured FAIL: not_proven == [sources_agree], failed == [season], blocking keeps the criteria order (not failed first)",
          mix2.get("failed") == [R8_SEASON] and mix2.get("not_proven") == ["sources_agree"] and mix2["blocking"] == ["sources_agree", R8_SEASON], str({k: mix2.get(k) for k in ("blocking", "failed", "not_proven")}))
    # the contract of the three lists on every evidence built above
    evs = (ctl, nop, det, det_block, mix1, mix2, R.confidence_evidence({}), R.confidence_evidence(R8_BT))
    check("on every evidence: failed + not_proven are disjoint, together exactly `blocking` in criteria order, and each lists the criteria with that status",
          all(isinstance(e.get("failed"), list) and isinstance(e.get("not_proven"), list) and not set(e["failed"]) & set(e["not_proven"])
              and e["blocking"] == [k for k in e["criteria"] if k in e["failed"] or k in e["not_proven"]]
              and e["failed"] == [k for k, c in e["criteria"].items() if c["status"] == "FAIL"] and e["not_proven"] == [k for k, c in e["criteria"].items() if c["status"] == "INSUFFICIENT_DATA"] for e in evs))
    check("HIGH needs every criterion to pass: a classification with anything not proven (or failed) is never HIGH, and the two classification strings are unchanged",
          all((e["classification"] == "HIGH") == (not e["blocking"] and not e.get("failed") and not e.get("not_proven")) and e["classification"] in ("HIGH", "NOT_PROVEN") for e in evs)
          and nop["classification"] == "NOT_PROVEN" and all(e.get("failed") is not None and e.get("not_proven") is not None for e in evs))
    check("the existing keys are unchanged (classification, blocking, criteria, warnings, thresholds, note), failed and not_proven are added",
          {"classification", "blocking", "criteria", "warnings", "thresholds", "note", "failed", "not_proven"} <= set(ctl) and set(ctl) == {"classification", "blocking", "failed", "not_proven", "criteria", "warnings", "thresholds", "note"})
    check("the other criteria are untouched by r8: the control's statuses and the set of criteria are the agreed thirteen",
          set(ctl["criteria"]) == {"validated_days", "p10_bound_day", "p10_bound_morning", "median_daily_error", "shade_adds_value", "zero_false_go", "fresh_forecast", "sources_agree",
                                   "no_rain_or_heavy_cloud", "atlas_coverage", "no_leaf_season_shift", "enough_uncurtailed_days", "forecast_bias"})


@section
def owner_r8_real_assess_path():
    print("\n== owner r8 on the real assess() path (synthetic 5-minute and hourly sites, the real detectors): a paired check that cannot run is NOT PROVEN")
    p = pair_sites()
    gap = [x for x in p["stable"] if not (PASOF - 42 * 86400 <= x[0] < PASOF - 21 * 86400)]        # the whole early window of the paired check is missing; the recent blocks are intact
    DAY = date(2026, 11, 15)

    def run(samples, cfg=CFG5, day=DAY):
        return R.assess({"pv1": samples}, {"pv1": PV1}, {}, LAT, LON, TZ, cfg, decision_day=day, first_day=date(2026, 11, 1), last_day=date(2026, 11, 14), relearn_days=14)["evidence"]

    ok = run(p["stable"])
    c = ok["criteria"][R8_SEASON]
    check("control (stable 5-minute site): the block detector says no_change and the paired check NO_CHANGE: the season criterion PASSes, listed under neither list",
          c["status"] == "PASS" and c["value"] == {"pv1": "no_change"} and c["paired"]["pv1"]["verdict"] == "NO_CHANGE" and R8_SEASON not in ok.get("failed", [R8_SEASON]) and R8_SEASON not in ok.get("not_proven", [R8_SEASON]), str(c))
    for label, samples, cfg in (("5-minute", gap, CFG5), ("hourly", to_hourly(gap), CFGH)):
        e = run(samples, cfg)
        c = e["criteria"][R8_SEASON]
        # EDIT (season redesign, r10): the hourly block detector is no longer conclusive on this gapped record (it needs matched sub-hour footprints), so for hourly the block verdict
        # may be insufficient_data as well; the criterion is NOT PROVEN either way, the paired check is INSUFFICIENT_DATA, and the problems list names the paired check.
        block_ok = c["value"] == {"pv1": "no_change"} if label == "5-minute" else c["value"].get("pv1") in ("no_change", "insufficient_data")
        check(f"the paired check cannot run ({label}, its early window is empty): the season criterion is NOT PROVEN (INSUFFICIENT_DATA), in not_proven and not in failed",
              c["status"] == "INSUFFICIENT_DATA" and block_ok and c["paired"]["pv1"]["verdict"] == "INSUFFICIENT_DATA" and c["detail"].startswith("NOT PROVEN")
              and R8_SEASON in e.get("not_proven", []) and R8_SEASON not in e.get("failed", [R8_SEASON]), str(c))
        check(f"... ({label}) the problems list says the paired check could not run on pv1", any("pv1" in q and "paired" in q and "could not run" in q for q in c["problems"]), str(c["problems"]))
    cl = run(p["cleared"])
    c = cl["criteria"][R8_SEASON]
    check("a planted clearing (5-minute): the paired check detects it although the block detector says no_change: a measured FAIL, in failed and not in not_proven",
          c["status"] == "FAIL" and c["value"] == {"pv1": "no_change"} and c["paired"]["pv1"]["verdict"] == "LEAF_DROP_OR_CLEARING" and R8_SEASON in cl.get("failed", []) and R8_SEASON not in cl.get("not_proven", [R8_SEASON]), str(c))
    nd = run(p["stable"], day=None)
    c = nd["criteria"][R8_SEASON]
    check("assess() without a decision day: the season criterion is NOT PROVEN with 'not supplied', listed under not_proven",
          c["status"] == "INSUFFICIENT_DATA" and "not supplied" in c["detail"] and c["detail"].startswith("NOT PROVEN") and R8_SEASON in nd.get("not_proven", []), str(c))
    # assess() hands both season inputs to the evidence when it has a decision day, and neither when it has none
    seen = []
    orig = R.confidence_evidence

    def spy(bt, **kw):
        seen.append(kw)
        return orig(bt, **kw)
    R.confidence_evidence = spy
    try:
        run(p["stable"])
        run(p["stable"], day=None)
    finally:
        R.confidence_evidence = orig
    check("assess() passes BOTH season_verdicts and paired_season (per array) to confidence_evidence when it has a decision day, and neither without one",
          len(seen) == 2 and set(seen[0].get("season_verdicts") or {}) == {"pv1"} and set(seen[0].get("paired_season") or {}) == {"pv1"}
          and seen[1].get("season_verdicts") is None and seen[1].get("paired_season") is None, str([{k: v for k, v in s_.items() if k in ("season_verdicts", "paired_season")} for s_ in seen])[:300])
    msrc = inspect.getsource(R.main)
    check("the CLI path prints what assess returns as JSON (main() builds no evidence of its own and never filters its keys), so `failed` and `not_proven` reach the printed blocking criteria",
          "assess(" in msrc and "confidence_evidence" not in msrc and "blocking" not in msrc and "json.dumps(res" in msrc and "failed" in ok and "not_proven" in ok)


def main() -> int:
    for fn in SECTIONS:
        try:
            fn()
        except Exception:      # a crashing section is a failing section, and the others still run
            FAILURES.append(f"{fn.__name__} did not run to the end")
            print(f"  FAIL  {fn.__name__} did not run to the end\n" + "".join(traceback.format_exc().splitlines(True)[-4:]))
    print("\n" + ("ALL PASSED" if not FAILURES else f"{len(FAILURES)} FAILED: {FAILURES}"))
    if FAILURES:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
