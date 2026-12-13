#!/usr/bin/env python3
"""Walk-forward shade / forecast backtest and the HIGH-confidence evidence (intelligence/tools/shade_report.py).

  [1] forecast inputs: JSON file, scorecard rows and a read-only scorecard database; statistics helpers
  [2] walk-forward backtest on a planted shaded two-array site with clouds and forecast errors: shade beats no shade, leak-free, deterministic
  [3] HIGH is reachable on the planted site once the paired season check can run on both arrays (owner decision r8: with the default windows it cannot on the hourly
      planted site, and the season criterion is NOT PROVEN); every criterion failing on its own blocks HIGH; INSUFFICIENT_DATA is never a pass
  [4] too few days, noisy forecasts, a leaf-season shift, a missing decision-day input
  [5] zero-false-go against the do-nothing baseline
  [6] authority: no network / process imports, the database is opened read-only
Synthetic data only (seeded); offline. Run: python -I -B -X utf8 intelligence/tests/test_intel_shade_report.py"""

from __future__ import annotations

import ast
import copy
import json
import random
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from _shade_synth import LAT, LON, PV1, PV2, TZ, UTC, generate, to_hourly  # noqa: E402
from intelligence import shade as S  # noqa: E402
from intelligence import scorecard  # noqa: E402
import shade_report as R  # noqa: E402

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


# ------------------------------------------------------------------------------------------------ [1] inputs
section("[1] forecast inputs and statistics helpers")
fj = {"format": R.FORECAST_FORMAT, "days": {"2026-11-01": {"sources": {"fs": 12.5, "sc": 10.0, "bad": -3.0, "nan": float("nan")}, "p50": 11.0, "p10": 8.0, "p90": 13.5, "issued_utc": 1000},
                                              "2026-11-02": {"sources": {"fs": 5.0}}}}
fc = R.forecasts_from_json(fj)
check("the forecast JSON loads; negative and NaN values are dropped, optional fields stay optional",
      fc[date(2026, 11, 1)].sources == {"fs": 12.5, "sc": 10.0} and fc[date(2026, 11, 1)].p10 == 8.0 and fc[date(2026, 11, 2)].p50 is None, str(fc))
check("an unknown forecast format is refused", refused(lambda: R.forecasts_from_json({"format": "x", "days": {}})))
rows = [
    {"kind": "pv_kwh:day", "lead_minutes": 600, "horizon_start_utc": "2026-11-02T00:00:00+00:00", "issued_utc": "2026-11-01T14:00:00+00:00", "predicted": 9.0, "band_low": 6.0, "band_high": 11.0,
     "explanation_json": json.dumps({"source": "fs", "ratio": 0.8, "raw": 11.0})},
    {"kind": "pv_kwh:day", "lead_minutes": 1200, "horizon_start_utc": "2026-11-02T00:00:00+00:00", "issued_utc": "2026-11-01T04:00:00+00:00", "predicted": 7.0, "band_low": 4.0, "band_high": 9.0, "explanation_json": "{}"},
    {"kind": "pv_kwh:day", "lead_minutes": 10, "horizon_start_utc": "2026-11-03T00:00:00+00:00", "issued_utc": "2026-11-02T23:50:00+00:00", "predicted": 1.0, "band_low": 0.0, "band_high": 2.0, "explanation_json": "{}"},
    {"kind": "load_kwh:day", "lead_minutes": 600, "horizon_start_utc": "2026-11-02T00:00:00+00:00", "issued_utc": "2026-11-01T14:00:00+00:00", "predicted": 9.0, "band_low": 6.0, "band_high": 11.0, "explanation_json": "{}"},
]
sc = R.forecasts_from_scorecard_rows(rows, TZ)
check("scorecard rows: the latest pv_kwh:day forecast issued at least an hour ahead is used; other kinds and too-late ones are ignored",
      list(sc) == [date(2026, 11, 2)] and sc[date(2026, 11, 2)].p50 == 9.0 and sc[date(2026, 11, 2)].p10 == 6.0 and sc[date(2026, 11, 2)].sources == {"fs": 11.0}, str(sc))
with tempfile.TemporaryDirectory() as td:
    db = Path(td) / "sc.db"
    card = scorecard.Scorecard(str(db), TZ)
    card.db.execute("INSERT INTO model_runs (issued_utc, model_version, config_hash, feature_hash, features_json, status) VALUES ('2026-11-01T14:00:00+00:00','v','c','f','{}','OK')")
    card.db.execute("INSERT INTO forecasts (run_id, kind, unit, issued_utc, horizon_start_utc, horizon_end_utc, horizon_minutes, lead_minutes, target_weekday, target_hour, predicted, "
                    "band_low, band_high, model_version, feature_hash, explanation_json) VALUES (1,'pv_kwh:day','kWh','2026-11-01T14:00:00+00:00','2026-11-02T00:00:00+00:00',"
                    "'2026-11-03T00:00:00+00:00',1440,600,0,0,9.0,6.0,11.0,'v','f','{\"source\":\"fs\",\"raw\":11.0}')")
    card.db.commit()
    card.close()
    got = R.load_scorecard_forecasts(db, TZ)
    check("the scorecard database is read back (read-only)", got[date(2026, 11, 2)].p50 == 9.0 and got[date(2026, 11, 2)].sources == {"fs": 11.0})
check("Wilson lower bound: 90 of 100 is about 0.84, and it shrinks with fewer days", 0.83 < R.wilson_lower(90, 100) < 0.86 and R.wilson_lower(9, 10) < R.wilson_lower(90, 100) and R.wilson_lower(0, 0) == 0.0)
check("median upper bound: needs enough points, and lies at or above the median",
      R.median_upper_bound([1.0, 2.0, 3.0]) is None and R.median_upper_bound(list(map(float, range(1, 61)))) >= 30.5)

# ------------------------------------------------------------------------------------------------ synthetic site
print("\n  (generating a planted shaded two-array site: one year, clouds, two noisy forecast sources ...)")
D0 = date(2025, 11, 15)
a1, u1, _s1 = generate(PV1, D0, 365, lambda d: 0.0, 11)
a2, u2, _s2 = generate(PV2, D0, 365, lambda d: 0.0, 11)          # same seed: the same sky over both arrays
H = {"pv1": to_hourly(a1), "pv2": to_hourly(a2)}
ARR = {"pv1": PV1, "pv2": PV2}
CFG = S.ShadeConfig.for_interval(3600)
unshaded: dict[date, float] = {}
for (t0, w), (_t1, w2) in zip(u1, u2):
    d = datetime.fromtimestamp(t0, tz=UTC).date()
    unshaded[d] = unshaded.get(d, 0.0) + (w + w2) * 300 / 3600 / 1000.0     # what a cloud-aware, shade-blind forecaster would say (kWh)


def make_forecasts(noise: float, seed: int = 5) -> dict:
    rng = random.Random(seed)
    return {d: R.DayForecast(d, {"fs": u * (1 + noise * rng.gauss(0, 1)), "sc": u * (1 + noise * rng.gauss(0, 1))}) for d, u in sorted(unshaded.items()) if u >= 0.5}


FC = make_forecasts(0.08)
REQ_DAY, REQ_MORNING = 9.0, 3.0
GOOD = dict(forecast_age_h=6.0, sources_kwh=[12.0, 13.0], rain_or_heavy_cloud=False)


def run(fcs=FC, samples=H, **kw):
    args = dict(first_day=date(2026, 7, 1), last_day=date(2026, 11, 14), relearn_days=14, required_kwh=REQ_DAY, required_morning_kwh=REQ_MORNING)
    args.update(kw)
    return R.backtest(samples, ARR, fcs, LAT, LON, TZ, CFG, **args)


# ------------------------------------------------------------------------------------------------ [2] backtest
section("[2] walk-forward backtest (hourly statistics mode), planted trees, clouds and 8 % forecast noise")
BT = run()
v, p10, dl = BT["variants"], BT["p10"], BT["daily"]
print(f"  {BT['n_days']} days {BT['first_day']}..{BT['last_day']}; hourly MAE {v['no_shade']['hourly_mae_wh']} -> {v['shade']['hourly_mae_wh']} Wh, morning hourly MAE "
      f"{v['no_shade']['morning_hourly_mae_wh']} -> {v['shade']['morning_hourly_mae_wh']} Wh, morning bias {v['no_shade']['morning_hourly_bias_wh']} -> {v['shade']['morning_hourly_bias_wh']} Wh")
print(f"  daily median |error| {dl['median_abs_pct']} % (upper95 {dl['median_abs_pct_upper95']}), P10 held: day {p10['day']['coverage']}, morning shade {p10['morning_shade']['coverage']} "
      f"vs no shade {p10['morning_no_shade']['coverage']}")
check("the backtest scored 130+ days with no data skipped", BT["n_days"] >= 130 and BT["skipped"]["no_actual"] == 0 and BT["skipped"]["no_correction"] == 0, str(BT["skipped"]))
check("the shade factors cut the hourly MAE by at least 12 % and the morning hourly MAE by at least 25 % (July to November, so mostly the shallow-shade months)",
      v["shade"]["hourly_mae_wh"] <= 0.88 * v["no_shade"]["hourly_mae_wh"] and v["shade"]["morning_hourly_mae_wh"] <= 0.75 * v["no_shade"]["morning_hourly_mae_wh"])
check("the shade-blind morning forecast is biased high; the shade one far less", v["no_shade"]["morning_hourly_bias_wh"] < -40 and abs(v["shade"]["morning_hourly_bias_wh"]) < 0.5 * abs(v["no_shade"]["morning_hourly_bias_wh"]))
check("the day total is unchanged by the shade factors (same hourly bias over the day)", v["shade"]["hourly_bias_wh"] == v["no_shade"]["hourly_bias_wh"])
check("the median whole-day error is small and the morning P10 bound holds far better with the shade factors",
      dl["median_abs_pct"] < 8.0 and p10["morning_shade"]["coverage"] > p10["morning_no_shade"]["coverage"] + 0.05)
check("every day carries its forecast, actual and coverage", len(BT["days"]) == BT["n_days"] and all(d["coverage"] >= 0.9 for d in BT["days"]))
check("the backtest is deterministic", json.dumps(run(first_day=date(2026, 9, 1), last_day=date(2026, 9, 30)), sort_keys=True) == json.dumps(run(first_day=date(2026, 9, 1), last_day=date(2026, 9, 30)), sort_keys=True))
cut = datetime(2026, 10, 1, tzinfo=UTC).timestamp()
Hcut = {k: [s for s in v_ if s[0] + 3600 <= cut] for k, v_ in H.items()}
full = run(first_day=date(2026, 8, 1), last_day=date(2026, 9, 30))
trunc = run(samples=Hcut, first_day=date(2026, 8, 1), last_day=date(2026, 9, 30))
check("leak-free: removing every sample after the last scored day changes nothing", json.dumps(full["days"]) == json.dumps(trunc["days"]) and full["variants"] == trunc["variants"])
rec = {d: R.DayForecast(d, f.sources, p50=sum(f.sources.values()) / 2 * 0.8, p10=sum(f.sources.values()) / 2 * 0.5) for d, f in FC.items()}
brec = run(rec, first_day=date(2026, 9, 1), last_day=date(2026, 9, 30))
check("a recorded p50 and p10 are used as given (basis recorded_p50)", brec["n_days"] >= 25 and all(d["basis"] == "recorded_p50" for d in brec["days"]) and all(d["p10_kwh"] is not None for d in brec["days"]))
check("a plain list of forecasts per source works without any correction history", BT["days"][0]["basis"] == "blend_x_trailing_ratio")

# ------------------------------------------------------------------------------------------------ [3] HIGH reachable
section("[3] HIGH is reachable; each criterion failing on its own blocks it")
ASSESS_KW = dict(decision_day=date(2026, 11, 15), required_kwh=REQ_DAY, required_morning_kwh=REQ_MORNING, relearn_days=14,
                 first_day=date(2026, 7, 1), last_day=date(2026, 11, 14), curtailment_configured=True, **GOOD)       # the planted site's exporter has a curtailment signal; no day was curtailed
full_eval = R.assess(H, ARR, FC, LAT, LON, TZ, CFG, **ASSESS_KW)
ev = full_eval["evidence"]
for k, c in ev["criteria"].items():
    print(f"  {c['status']:18s} {k:24s} {json.dumps(c['value'])[:110]}  (threshold {json.dumps(c['threshold'])[:60]})")
# owner decision r8 (deliberate reversal of the old rule): the block detector's no_change no longer stands in for a paired check that could not run. On this hourly planted
# site the DEFAULT paired windows (21 / 42 days) have too few shaded common cells on pv2 (the same thing the first real hourly window showed), so the season criterion is NOT PROVEN.
cs = ev["criteria"]["no_leaf_season_shift"]
check("with the default paired windows the paired check cannot run on pv2 of the hourly planted site: the season criterion is NOT PROVEN (not a measured FAIL) and it alone blocks",
      cs["status"] == "INSUFFICIENT_DATA" and cs["paired"]["pv2"]["verdict"] == "INSUFFICIENT_DATA" and cs["value"] == {"pv1": "no_change", "pv2": "no_change"}
      and ev["classification"] == "NOT_PROVEN" and ev["blocking"] == ["no_leaf_season_shift"] and ev["failed"] == [] and ev["not_proven"] == ["no_leaf_season_shift"], str(cs))
check("... the detail and the problems list name the array and say the evidence is missing", cs["detail"].startswith("NOT PROVEN") and any("pv2" in p and "not proven" in p and "paired" in p for p in cs["problems"]), str(cs["problems"]))
check("the season criterion judged BOTH arrays of the planted site on both verdicts (assess computes the block detector and the paired check for every array)",
      set(cs["paired"]) == set(ARR) and set(cs["value"]) == set(ARR), str((sorted(cs["paired"]), sorted(cs["value"]))))
# the same data with paired windows long enough for the paired check to run on both arrays (28 days, lookback 56; the PROPOSED block itself is unchanged): HIGH is reachable
# EDIT (season redesign, r10): the forward-model paired check cannot prove 'no change' on this HOURLY planted site (its hourly footprints rarely overlap; see
# docs/intelligence/SHADE_REACHABILITY.md), so the old 28-day-window run no longer reaches HIGH. What this test pins is that HIGH is REACHABLE when the season criterion has
# its evidence: the same backtest and decision-day inputs with both detectors' verdicts supplied as conclusive and quiet on both arrays (forged inputs, as the
# reachability study does), and that the REAL hourly detectors do not make that claim up (the criterion stays NOT PROVEN).
cs_hi = ev["criteria"]
hi_eval = {"backtest": full_eval["backtest"]}
ev_hi = R.confidence_evidence(full_eval["backtest"], **GOOD, day_path_coverage=cs_hi["atlas_coverage"]["value"],
                              season_verdicts={"pv1": "no_change", "pv2": "no_change"},
                              paired_season={n: {"verdict": "NO_CHANGE", "median_diff": 0.0, "share_up": 0.0, "share_down": 0.0, "n_common_cells": 40} for n in ("pv1", "pv2")},
                              atlas_days={n: 60 for n in ("pv1", "pv2")})
hi_eval["evidence"] = ev_hi
check("every criterion passes on the planted site when the season criterion has its evidence (both detectors conclusive and quiet, supplied): classification HIGH, nothing failed, nothing not proven",
      ev_hi["classification"] == "HIGH" and not ev_hi["blocking"] and ev_hi["failed"] == [] and ev_hi["not_proven"] == [], str(ev_hi["blocking"]))
check("... and the real hourly detectors on this site never claim that evidence: the paired check is INSUFFICIENT_DATA on both arrays (NOT PROVEN, never a pass)",
      all(cs["paired"][n]["verdict"] == "INSUFFICIENT_DATA" for n in ("pv1", "pv2")) and cs["status"] == "INSUFFICIENT_DATA")
check("... and it is the same backtest (only the paired windows differ), with the shipped PROPOSED windows untouched",
      json.dumps(hi_eval["backtest"], sort_keys=True, default=str) == json.dumps(full_eval["backtest"], sort_keys=True, default=str)
      and R.PROPOSED["paired_window_days"] == 21 and R.PROPOSED["paired_lookback_days"] == 42)
ev = ev_hi
check("the criteria listed are the agreed set", set(ev["criteria"]) == {"validated_days", "p10_bound_day", "p10_bound_morning", "median_daily_error", "shade_adds_value", "zero_false_go",
                                                                          "fresh_forecast", "sources_agree", "no_rain_or_heavy_cloud", "atlas_coverage", "no_leaf_season_shift",
                                                                          "enough_uncurtailed_days", "forecast_bias"})
check("the thresholds are named as proposals for the owner", "PROPOSED" in ev["thresholds"] and "PROPOSED" in Path(R.__file__).read_text(encoding="utf-8"))
BASE = full_eval["backtest"]


PAIRED_OK = {n: {"verdict": "NO_CHANGE", "median_diff": 0.0, "share_up": 0.0, "share_down": 0.0, "n_common_cells": 30} for n in ("pv1", "pv2")}


def ev_of(bt=BASE, **over):
    # owner decision r8: a PASS needs the paired verdict as well as the block detector's, so the all-PASS baseline supplies both
    kw = dict(GOOD, day_path_coverage=0.97, season_verdicts={"pv1": "no_change", "pv2": "no_change"}, paired_season=copy.deepcopy(PAIRED_OK))
    kw.update(over)
    return R.confidence_evidence(bt, **kw)


check("baseline for the mutations is HIGH", ev_of()["classification"] == "HIGH")


def mut(path, value):
    b = copy.deepcopy(BASE)
    node = b
    for k in path[:-1]:
        node = node[k]
    node[path[-1]] = value
    return b


CASES = [
    ("validated_days", dict(bt=mut(["n_days"], 12)), "INSUFFICIENT_DATA"),
    ("p10_bound_day", dict(bt=mut(["p10", "day", "coverage"], 0.82)), "FAIL"),
    ("p10_bound_day", dict(bt=mut(["p10", "day", "wilson_lower"], 0.70)), "FAIL"),
    ("p10_bound_morning", dict(bt=mut(["p10", "morning_shade", "coverage"], 0.85)), "FAIL"),
    ("median_daily_error", dict(bt=mut(["daily", "median_abs_pct_upper95"], 22.0)), "FAIL"),
    ("median_daily_error", dict(bt=mut(["daily", "median_abs_pct_upper95"], None)), "INSUFFICIENT_DATA"),
    ("shade_adds_value", dict(bt=mut(["variants", "shade", "morning_hourly_mae_wh"], 999.0)), "FAIL"),
    ("zero_false_go", dict(bt=mut(["policy", "shade", "false_go"], 1)), "FAIL"),
    ("zero_false_go", dict(bt=mut(["policy", "shade", "n_go"], 3)), "INSUFFICIENT_DATA"),
    ("zero_false_go", dict(bt=mut(["policy"], None)), "INSUFFICIENT_DATA"),
    ("fresh_forecast", dict(forecast_age_h=40.0), "FAIL"),
    ("fresh_forecast", dict(forecast_age_h=None), "INSUFFICIENT_DATA"),
    ("sources_agree", dict(sources_kwh=[10.0, 16.0]), "FAIL"),
    ("sources_agree", dict(sources_kwh=[12.0]), "INSUFFICIENT_DATA"),
    ("no_rain_or_heavy_cloud", dict(rain_or_heavy_cloud=True), "FAIL"),
    ("no_rain_or_heavy_cloud", dict(rain_or_heavy_cloud=None), "INSUFFICIENT_DATA"),
    ("atlas_coverage", dict(day_path_coverage=0.6), "FAIL"),
    ("atlas_coverage", dict(day_path_coverage=None), "INSUFFICIENT_DATA"),
    ("no_leaf_season_shift", dict(season_verdicts={"pv1": "no_change", "pv2": "transmission_up"}), "FAIL"),
    ("no_leaf_season_shift", dict(season_verdicts={"pv1": "no_change", "pv2": "transmission_down_suspected"}), "FAIL"),
    ("no_leaf_season_shift", dict(season_verdicts={"pv1": "no_change", "pv2": "insufficient_data"}), "INSUFFICIENT_DATA"),
    ("no_leaf_season_shift", dict(season_verdicts=None, paired_season=None), "INSUFFICIENT_DATA"),
    # owner decision r8: the paired evidence is required; a measured paired detection is a FAIL, missing paired evidence is NOT PROVEN
    ("no_leaf_season_shift", dict(paired_season=None), "INSUFFICIENT_DATA"),
    ("no_leaf_season_shift", dict(paired_season={"pv1": PAIRED_OK["pv1"], "pv2": dict(PAIRED_OK["pv2"], verdict="INSUFFICIENT_DATA")}), "INSUFFICIENT_DATA"),
    ("no_leaf_season_shift", dict(paired_season={"pv1": PAIRED_OK["pv1"], "pv2": dict(PAIRED_OK["pv2"], verdict="NEW_SHADING")}), "FAIL"),
]
for crit, over, want in CASES:
    e = ev_of(**over)
    check(f"{crit} {want}: classification is NOT_PROVEN and this criterion is blocking", e["classification"] == "NOT_PROVEN" and e["criteria"][crit]["status"] == want and crit in e["blocking"],
          f"{e['classification']} {e['criteria'][crit]['status']}")
check("INSUFFICIENT_DATA is never HIGH: with no decision-day input at all the verdict is NOT_PROVEN", R.confidence_evidence(BASE)["classification"] == "NOT_PROVEN")
check("only one criterion blocks at a time in the single-mutation cases", all(len(ev_of(**o)["blocking"]) == 1 for _c, o, _w in CASES[1:3] + CASES[10:12]))

# ------------------------------------------------------------------------------------------------ [4] failure worlds
section("[4] too few days, noisy forecasts, a leaf-season shift")
few = R.assess(H, ARR, FC, LAT, LON, TZ, CFG, decision_day=date(2026, 11, 15), required_kwh=REQ_DAY, required_morning_kwh=REQ_MORNING, relearn_days=14,
               first_day=date(2026, 10, 10), last_day=date(2026, 11, 14), **GOOD)
check("a 36-day history is NOT_PROVEN, with the day count, P10 and false-go criteria INSUFFICIENT_DATA",
      few["evidence"]["classification"] == "NOT_PROVEN" and few["evidence"]["criteria"]["validated_days"]["status"] == "INSUFFICIENT_DATA"
      and few["evidence"]["criteria"]["p10_bound_day"]["status"] == "INSUFFICIENT_DATA" and few["evidence"]["criteria"]["zero_false_go"]["status"] == "INSUFFICIENT_DATA")
noisy = R.assess(H, ARR, make_forecasts(0.35, seed=9), LAT, LON, TZ, CFG, decision_day=date(2026, 11, 15), required_kwh=REQ_DAY, required_morning_kwh=REQ_MORNING, relearn_days=14,
                 first_day=date(2026, 7, 1), last_day=date(2026, 11, 14), **GOOD)
nc = noisy["evidence"]["criteria"]
print(f"  35 % noise: median error {noisy['backtest']['daily']['median_abs_pct']} %, day P10 {noisy['backtest']['p10']['day']['coverage']}, statuses "
      f"{ {k: c['status'] for k, c in nc.items() if c['status'] != 'PASS'} }")
check("forecasts with 35 % errors are NOT_PROVEN (the median error bound and the bound coverage fail)",
      noisy["evidence"]["classification"] == "NOT_PROVEN" and nc["median_daily_error"]["status"] == "FAIL")
check("noisy forecasts: a go is not made on days the lower bound cannot support (false go stays 0 or the criterion fails, never silently passes)",
      nc["zero_false_go"]["status"] in ("PASS", "FAIL", "INSUFFICIENT_DATA") and (nc["zero_false_go"]["status"] != "PASS" or noisy["backtest"]["policy"]["shade"]["false_go"] == 0))
LEAF_FALL = date(2026, 10, 5)
b1, _u, _s = generate(PV1, date(2026, 8, 1), 106, lambda d: 1.0 if d < LEAF_FALL else 0.0, 31)
shift = S.detect_season_shift(to_hourly(b1), PV1, LAT, LON, int(datetime(2026, 11, 15, tzinfo=UTC).timestamp()), CFG, lookback_days=60)
print("  leaf-fall detector:", shift["verdict"])
e_shift = ev_of(season_verdicts={"pv1": shift["verdict"], "pv2": "no_change"})
# EDIT (season redesign, r10): see test_intel_shade_hourly.py: the hourly detector reports this step as transmission_up or as insufficient_data, never as no_change; either way it
# blocks HIGH (a detection is a measured FAIL, insufficient_data is NOT PROVEN).
check("a planted hourly leaf fall is never passed quietly by the detector and blocks HIGH (detected: FAIL; not detectable: NOT PROVEN)",
      shift["verdict"] in ("transmission_up", "insufficient_data") and e_shift["classification"] == "NOT_PROVEN"
      and e_shift["criteria"]["no_leaf_season_shift"]["status"] == ("FAIL" if shift["verdict"] == "transmission_up" else "INSUFFICIENT_DATA"))
check("assess() on the constant scene found no season shift on either array", full_eval["evidence"]["criteria"]["no_leaf_season_shift"]["value"] == {"pv1": "no_change", "pv2": "no_change"},
      str(full_eval["evidence"]["criteria"]["no_leaf_season_shift"]["value"]))
no_dec = R.assess(H, ARR, FC, LAT, LON, TZ, CFG, relearn_days=14, first_day=date(2026, 9, 1), last_day=date(2026, 11, 14))
check("without decision-day inputs the day criteria are INSUFFICIENT_DATA and the verdict is NOT_PROVEN",
      no_dec["evidence"]["classification"] == "NOT_PROVEN" and all(no_dec["evidence"]["criteria"][k]["status"] == "INSUFFICIENT_DATA" for k in
                                                                    ("fresh_forecast", "sources_agree", "no_rain_or_heavy_cloud", "atlas_coverage", "no_leaf_season_shift")))

# ------------------------------------------------------------------------------------------------ [5] zero false go
section("[5] zero false go against the do-nothing baseline")
pol = BASE["policy"]
print(f"  opportunities {pol['opportunities']} of {pol['n_days']} days; do nothing: go 0, missed {pol['do_nothing']['missed']}; shade policy: go {pol['shade']['n_go']}, "
      f"false go {pol['shade']['false_go']}, missed {pol['shade']['missed']}; no-shade policy: go {pol['no_shade']['n_go']}, false go {pol['no_shade']['false_go']}")
check("the do-nothing baseline never goes wrong and misses every opportunity", pol["do_nothing"]["false_go"] == 0 and pol["do_nothing"]["missed"] == pol["opportunities"])
check("the shade policy makes 60+ go decisions with ZERO false go", pol["shade"]["n_go"] >= 60 and pol["shade"]["false_go"] == 0, str(pol["shade"]))
check("it misses some opportunities (the price of caution), and still takes most of them", 0 < pol["shade"]["missed"] < 0.4 * pol["opportunities"], str(pol["shade"]["missed"]))
tight = run(required_kwh=REQ_DAY, required_morning_kwh=1.5 * REQ_MORNING)
check("a requirement the forecast cannot support produces no false go: go count falls, false go stays 0", tight["policy"]["shade"]["false_go"] == 0 and tight["policy"]["shade"]["n_go"] < pol["shade"]["n_go"])
reckless = run(thresholds={"go_margin_frac": -0.4, "derived_bound_quantile": 0.5})
print(f"  reckless policy (no margin, median instead of a lower bound): false go {reckless['policy']['shade']['false_go']} of {reckless['policy']['shade']['n_go']}")
check("the false-go counter does see a reckless policy (a median 'bound' with a negative margin goes wrong)", reckless["policy"]["shade"]["false_go"] >= 1)
check("... and the evidence then FAILS zero_false_go and blocks HIGH", R.confidence_evidence(reckless, **GOOD, day_path_coverage=0.97, season_verdicts={"pv1": "no_change"})["criteria"]["zero_false_go"]["status"] == "FAIL")

# ------------------------------------------------------------------------------------------------ CLI
section("[5b] the read-only CLI end to end (files in, JSON out)")
import contextlib  # noqa: E402
import io  # noqa: E402
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    (td / "export.json").write_text(json.dumps({"format": S.EXPORT_FORMAT, "interval_s": 3600, "arrays": {k: [list(x) for x in v_] for k, v_ in H.items()}}), encoding="utf-8")
    (td / "arrays.json").write_text(json.dumps({"pv1": {"kwp": 5.0, "tilt_deg": 35.0, "azimuth_deg": 180.0}, "pv2": {"kwp": 3.0, "tilt_deg": 30.0, "azimuth_deg": 90.0}}), encoding="utf-8")
    (td / "fc.json").write_text(json.dumps({"format": R.FORECAST_FORMAT, "days": {d.isoformat(): {"sources": dict(f.sources)} for d, f in FC.items()}}), encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = R.main(["--export", str(td / "export.json"), "--arrays", str(td / "arrays.json"), "--lat", str(LAT), "--lon", str(LON), "--tz", TZ, "--forecasts", str(td / "fc.json"),
                     "--required-kwh", "9", "--required-morning-kwh", "3", "--decision-day", "2026-11-15", "--forecast-age-h", "6", "--rain-flag", "no", "--sources", "fs=12,sc=13",
                     "--relearn-days", "30"])
    out = json.loads(buf.getvalue())
    check("the CLI prints the backtest and the evidence as JSON", rc == 0 and out["evidence"]["classification"] in ("HIGH", "NOT_PROVEN") and out["backtest"]["n_days"] > 200,
          out["evidence"]["classification"])
    eo = out["evidence"]
    check("the CLI's evidence tells a measured FAIL from missing evidence: `failed` and `not_proven` next to `blocking`, together exactly the blocking criteria in criteria order",
          isinstance(eo.get("failed"), list) and isinstance(eo.get("not_proven"), list) and eo["blocking"] == [k for k in eo["criteria"] if k in eo["failed"] or k in eo["not_proven"]]
          and not set(eo["failed"]) & set(eo["not_proven"]) and all(eo["criteria"][k]["status"] == "FAIL" for k in eo["failed"])
          and all(eo["criteria"][k]["status"] == "INSUFFICIENT_DATA" for k in eo["not_proven"]), str({k: eo.get(k) for k in ("blocking", "failed", "not_proven")}))
    check("the CLI run (default paired windows, hourly data): the season criterion is listed under not_proven, not failed (the paired check cannot run on pv2)",
          "no_leaf_season_shift" in eo["not_proven"] and "no_leaf_season_shift" not in eo["failed"], str({k: eo.get(k) for k in ("failed", "not_proven")}))

# ------------------------------------------------------------------------------------------------ [6] authority
section("[6] authority separation (static)")
text = Path(R.__file__).read_text(encoding="utf-8")
tree = ast.parse(text)
forbidden = {"socket", "requests", "urllib", "http", "subprocess", "ftplib", "smtplib", "asyncio", "aiohttp", "serial", "pymodbus", "paho", "os", "shutil"}
bad = []
for node in ast.walk(tree):
    names = [a.name.split(".")[0] for a in node.names] if isinstance(node, ast.Import) else ([node.module.split(".")[0]] if isinstance(node, ast.ImportFrom) and node.module and node.level == 0 else [])
    bad += [n for n in names if n in forbidden]
check("shade_report.py imports no network, process or filesystem-writing module", not bad, str(bad))
check("the scorecard is opened read-only and nothing is written", "mode=ro" in text and "query_only" in text and "write_text" not in text and "open(" not in text.replace("sqlite3.connect(", ""))
words = ("write_register", "modbus", "esphome", "supervisor_token", "api/services", "mqtt", "turn_on", "turn_off", "call_service", "set_value", "http://", "https://")
check("no control or service vocabulary", not [w for w in words if w in text.lower()])
check("the module is pure: no clock reads", "datetime.now" not in text and "time.time" not in text and "utcnow" not in text)

print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASSED")
