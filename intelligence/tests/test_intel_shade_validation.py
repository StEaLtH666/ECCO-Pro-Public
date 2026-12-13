#!/usr/bin/env python3
"""Fixes found by the first real-data validation of the shade tooling (synthetic data only, illustrative 52 N / 0 E; no site values).

  [1] useful start, absolute-level definition (a heavily shaded site never reaches 50 % of an unshaded sky)
  [2] paired-cell season comparison (the block detector missed a slow clearing of the canopy)
  [3] curtailment-aware scoring in the backtest
  [4] forecast-bias block and its warning in the evidence
  [5] hourly statistics on a short window: the measured minimum number of days (derives shade.HOURLY_MIN_DAYS)
  [6] orientation sensitivity and the conservative clear-day orientation fit
Offline, seeded. Run: python -I -B -X utf8 intelligence/tests/test_intel_shade_validation.py"""

from __future__ import annotations

import dataclasses
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from _shade_synth import LAT, LON, PV1, PV2, TZ, UTC, generate, sun, to_hourly, truth_ratio, utc_ts  # noqa: E402
from intelligence import shade as S  # noqa: E402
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


CFG5 = S.ShadeConfig()
CFGH = S.ShadeConfig.for_interval(3600)

# ------------------------------------------------------------------------------------------------ [1] absolute useful start
section("[1] useful start: absolute-level definition on a heavily shaded site")
HEAVY = ((60.0, 175.0, 40.0),)                       # a wall of trees over the whole morning sky
D0 = date(2026, 10, 1)
h1, _u, _s = generate(PV1, D0, 46, lambda d: 1.0, 5, trees=HEAVY, clear_share=0.35)
h2, _u, _s = generate(PV2, D0, 46, lambda d: 1.0, 5, trees=HEAVY, clear_share=0.35)
for label, cfg, s1, s2 in (("5-minute", CFG5, h1, h2), ("hourly", CFGH, to_hourly(h1), to_hourly(h2))):
    rel = S.useful_starts(s1, PV1, LAT, LON, TZ, cfg)
    ab = S.useful_starts_absolute({"pv1": s1, "pv2": s2}, TZ, cfg)
    site = ab["site"]
    share_rel = sum(1 for v in rel.values() if v.actual_min is not None) / len(rel)
    share_abs = {lv: sum(1 for v in site.values() if v.start_min[lv] is not None) / len(site) for lv in S.DEFAULT_ABS_LEVELS_W}
    check(f"{label}: the share-of-clear-sky definition finds a start on only part of the days of the shaded site ({share_rel:.2f})", share_rel < 0.7)
    check(f"{label}: the absolute definition gives a start for (nearly) every day at 300 and 500 W site total ({share_abs[300]:.2f}, {share_abs[500]:.2f})",
          share_abs[300] >= 0.95 and share_abs[500] >= 0.95 and share_abs[1000] <= share_abs[500])
    dist = S.useful_start_distribution(rel, date(2026, 11, 15), 60, abs_starts=ab)
    a = dist["absolute"]["site"]
    check(f"{label}: useful_start_distribution reports both definitions and the resolution",
          "p10" in dist and dist["start_share"] < 0.7 and a["levels_w"]["300"]["start_share"] >= 0.95
          and a["resolution_min"] == (60.0 if cfg.coarse else 5.0) and a["levels_w"]["300"]["p10"] <= a["levels_w"]["300"]["p50"] <= a["levels_w"]["300"]["p90"], str(a)[:200])
    check(f"{label}: higher levels start later or never", all((site[d].start_min[300] or 0) <= (site[d].start_min[500] or 1e9) <= (site[d].start_min[1000] or 1e9) for d in site))
only_dist = S.useful_start_distribution(S.useful_starts(h1, PV1, LAT, LON, TZ, CFG5), date(2026, 11, 15), 60)
check("without abs_starts the distribution keeps its old keys and adds no 'absolute' block", "absolute" not in only_dist and {"p10", "p50", "p90", "n_days", "clear_p50", "delay_p50"} <= set(only_dist))
per = S.useful_starts_absolute({"pv1": h1}, TZ, CFG5, levels_w=(100, 200), combine=False)
check("per-array mode keys the result by array name and honours the levels", list(per) == ["pv1"] and set(next(iter(per["pv1"].values())).start_min) == {100, 200})
gap = [x for x in h1 if not (utc_ts(2026, 10, 10, 0) <= x[0] < utc_ts(2026, 10, 10, 12))]
check("a day with most of its morning samples missing is skipped, not guessed", date(2026, 10, 10) not in S.useful_starts_absolute({"pv1": gap}, TZ, CFG5, combine=False)["pv1"])

# ------------------------------------------------------------------------------------------------ [2] paired-cell season comparison
section("[2] paired-cell season comparison: planted +0.2 clearing, stable site, too little data")
PD0, PN, PASOF = date(2026, 8, 25), 82, utc_ts(2026, 11, 15)


def season_site(change: bool, seed: int = 1):
    return generate(PV1, PD0, PN, (lambda d: 0.5 if (d - PD0).days < 61 else 0.0) if change else (lambda d: 0.5), seed, clear_share=0.7)[0]


stable, cleared = season_site(False), season_site(True)
r_stable = S.detect_season_change_paired(stable, PV1, LAT, LON, PASOF, CFG5, lookback_days=42, window_days=21)
r_clear = S.detect_season_change_paired(cleared, PV1, LAT, LON, PASOF, CFG5, lookback_days=42, window_days=21)
check("a planted clearing (canopy 0.31 -> 0.55 beam transmission) is detected with the numbers",
      r_clear["verdict"] == "LEAF_DROP_OR_CLEARING" and 0.1 <= r_clear["median_diff"] <= 0.35 and r_clear["share_up"] >= 0.4 and r_clear["n_common_cells"] >= 20, str(r_clear))
check("a stable site is NO_CHANGE", r_stable["verdict"] == "NO_CHANGE" and abs(r_stable["median_diff"]) < 0.05, str(r_stable))
check("the verdict carries cell counts and windows", all(k in r_clear for k in ("n_common_cells", "n_shaded_common_cells", "early_window", "late_window", "share_down", "detail")))
r_few = S.detect_season_change_paired([x for x in cleared if x[0] > PASOF - 6 * 86400], PV1, LAT, LON, PASOF, CFG5, lookback_days=42, window_days=21)
check("too few common cells gives INSUFFICIENT_DATA with the count, never a guess", r_few["verdict"] == "INSUFFICIENT_DATA" and r_few["median_diff"] is None and "common cells" in r_few["detail"], str(r_few))
r_h = S.detect_season_change_paired(to_hourly(stable), PV1, LAT, LON, PASOF, CFGH, lookback_days=42, window_days=21)
check("hourly means of the stable site are not flagged either way (the hourly thresholds are stricter)", r_h["verdict"] in ("NO_CHANGE", "INSUFFICIENT_DATA"), str(r_h)[:200])
check("every verdict is one of the four named ones", {r["verdict"] for r in (r_stable, r_clear, r_few, r_h)} <= set(S.PAIRED_VERDICTS))
ev_up = R.confidence_evidence({}, season_verdicts={"pv1": "no_change"}, paired_season={"pv1": r_clear})["criteria"]["no_leaf_season_shift"]
ev_ok = R.confidence_evidence({}, season_verdicts={"pv1": "no_change"}, paired_season={"pv1": r_stable})["criteria"]["no_leaf_season_shift"]
ev_few = R.confidence_evidence({}, season_verdicts={"pv1": "no_change"}, paired_season={"pv1": r_few})["criteria"]["no_leaf_season_shift"]
ev_old = R.confidence_evidence({}, season_verdicts={"pv1": "no_change"})["criteria"]["no_leaf_season_shift"]
check("the evidence: a paired clearing within the lookback makes the season criterion FAIL although the block detector said no_change",
      ev_up["status"] == "FAIL" and ev_ok["status"] == "PASS", str(ev_up))
# owner decision r8, deliberate reversal of the earlier rule (a paired INSUFFICIENT_DATA, or no paired check at all, used to pass on the block detector alone):
# the block detector needs one block to jump by 0.3 and cannot see a slow thinning of the canopy, so its no_change does not stand in for the paired check.
check("the evidence (r8): too few common cells (paired INSUFFICIENT_DATA) next to a block no_change is NOT PROVEN, not a pass; a block-only call is NOT PROVEN too, its block verdicts still reported",
      ev_few["status"] == "INSUFFICIENT_DATA" and ev_few["detail"].startswith("NOT PROVEN") and ev_old["status"] == "INSUFFICIENT_DATA" and ev_old["value"] == {"pv1": "no_change"}
      and any("pv1" in p and "paired" in p for p in ev_few["problems"]) and any("pv1" in p and "paired" in p for p in ev_old["problems"]), str(ev_few))

# ------------------------------------------------------------------------------------------------ backtest site (hourly statistics)
print("\n  (generating a planted shaded two-array site: 137 days, clouds, noisy forecast sources, planted curtailment ...)")
BD0, BN = date(2026, 7, 1), 137
ARR = {"pv1": PV1, "pv2": PV2}
a1, u1, _s1 = generate(PV1, BD0, BN, lambda d: 0.0, 11)
a2, u2, _s2 = generate(PV2, BD0, BN, lambda d: 0.0, 11)
HOUR = {"pv1": to_hourly(a1), "pv2": to_hourly(a2)}
UNSHADED: dict[date, float] = {}
for (t0, w), (_t1, w2) in zip(u1, u2):
    d = datetime.fromtimestamp(t0, tz=UTC).date()
    UNSHADED[d] = UNSHADED.get(d, 0.0) + (w + w2) * 300 / 3600 / 1000.0


def curtail(series, every: int, hours=range(10, 16), keep: float = 0.4):
    """Plant curtailment: on every `every`-th day the output of the UTC `hours` is throttled to `keep` and flagged (battery full)."""
    out = []
    for t0, w in series:
        d = datetime.fromtimestamp(t0, tz=UTC)
        if (d.date() - BD0).days % every == 0 and d.hour in hours:
            out.append((t0, w * keep, True))
        else:
            out.append((t0, w))
    return out


def forecasts(scale: float = 1.0, noise: float = 0.08, seed: int = 5, p50: bool = False) -> dict:
    import random
    rng = random.Random(seed)
    out = {}
    for d, u in sorted(UNSHADED.items()):
        if u < 0.5:
            continue
        f = {"fs": u * scale * (1 + noise * rng.gauss(0, 1)), "sc": u * scale * (1 + noise * rng.gauss(0, 1))}
        out[d] = R.DayForecast(d, f, p50=u * scale if p50 else None)
    return out


def bt_run(samples, fcs, **kw):
    args = dict(first_day=date(2026, 7, 15), last_day=date(2026, 11, 14), relearn_days=14)
    args.update(kw)
    return R.backtest(samples, ARR, fcs, LAT, LON, TZ, CFGH, **args)


FC = forecasts()
CLEAN = bt_run(HOUR, FC, curtailment_configured=True)      # the clean site's exporter has a curtailment signal; no day was curtailed
CURT = {n: curtail(HOUR[n], 3) for n in HOUR}

# ------------------------------------------------------------------------------------------------ [3] curtailment
section("[3] curtailment: days where the battery was full are excluded from the day-total scoring")
bt_c = bt_run(CURT, FC)
bt_x = bt_run(CURT, FC, max_curtailed_share=0.2)
check("a clean site reports no curtailment and excludes nothing", CLEAN["curtailment"]["n_days_with_any_curtailment"] == 0 and CLEAN["curtailment"]["n_excluded_days"] == 0
      and CLEAN["curtailment"]["n_uncurtailed_days"] == CLEAN["n_days"], str(CLEAN["curtailment"]))
planted = [r for r in bt_c["days"] if (date.fromisoformat(r["day"]) - BD0).days % 3 == 0]
check("each day reports the share of daylight hours flagged curtailed (about a third of the days, 0.25-0.85 of their hours)",
      0.25 <= len(planted) / len(bt_c["days"]) <= 0.4 and all(0.25 <= r["curtailed_share"] <= 0.85 for r in planted)
      and all(r["curtailed_share"] == 0 for r in bt_c["days"] if r not in planted), f"{len(planted)} of {len(bt_c['days'])}")
check("default max_curtailed_share=None keeps today's behaviour: nothing excluded, the curtailed days are scored", bt_c["curtailment"]["n_excluded_days"] == 0
      and bt_c["daily"]["n"] == CLEAN["daily"]["n"])
check("with the option, the days above the share are excluded and counted", bt_x["curtailment"]["n_excluded_days"] == len(planted)
      and bt_x["curtailment"]["n_days_scored_day_total"] == bt_x["n_days"] - len(planted), str(bt_x["curtailment"]))
check("the day-total scoring loses those days", bt_x["daily"]["n"] <= bt_c["daily"]["n"] - len(planted) + 3 and bt_x["p10"]["n"] < bt_c["p10"]["n"] - len(planted) + 25)
check("the median whole-day error improves once the throttled days are excluded", bt_x["daily"]["median_abs_pct"] < bt_c["daily"]["median_abs_pct"],
      f"{bt_x['daily']['median_abs_pct']} vs {bt_c['daily']['median_abs_pct']}")
ex = [r for r in bt_x["days"] if r["excluded_from_day_scoring"]]
check("excluded days still contribute their morning when the morning hours were not curtailed", any(r["morning_scored"] for r in ex) and all(r["curtailed_share"] > 0.2 for r in ex))
check("the excluded days are flagged in the output rows", not any(r["excluded_from_day_scoring"] for r in bt_x["days"] if r["curtailed_share"] <= 0.2))
ev_clean = R.confidence_evidence(CLEAN)["criteria"]["enough_uncurtailed_days"]
heavy = {n: curtail(HOUR[n], 1, hours=range(9, 16)) for n in HOUR}
bt_h = bt_run(heavy, FC)
ev_heavy = R.confidence_evidence(bt_h)["criteria"]["enough_uncurtailed_days"]
check("evidence: enough un-curtailed validated days PASSES on the clean site", ev_clean["status"] == "PASS", str(ev_clean))
check("evidence: INSUFFICIENT_DATA when nearly every day was curtailed", ev_heavy["status"] == "INSUFFICIENT_DATA" and ev_heavy["value"] < 60, str(ev_heavy))
check("evidence: INSUFFICIENT_DATA when the backtest has no curtailment information", R.confidence_evidence({"n_days": 100})["criteria"]["enough_uncurtailed_days"]["status"] == "INSUFFICIENT_DATA")

# ------------------------------------------------------------------------------------------------ [4] forecast bias
section("[4] forecast bias: overall, by month, by day class, with a warning outside 0.8 - 1.25")
fb = CLEAN["forecast_bias"]
check("a corrected forecast on the clean site is unbiased: median ratio in 0.8-1.25, no warning", fb["biased"] is False and fb["warning"] is None and 0.8 <= fb["median_ratio"] <= 1.25, str(fb)[:200])
check("by month and by day class are reported with counts", len(fb["by_month"]) >= 4 and set(fb["by_class"]) == {"clear", "mixed", "overcast"} and sum(v["n"] for v in fb["by_class"].values()) == fb["n"]
      and all(v["n"] > 0 for v in fb["by_month"].values()), str(fb["by_class"]))
BIAS = bt_run(HOUR, forecasts(1.8, p50=True))              # recorded p50s 80 % too high: the per-day correction is not applied to a recorded p50
fb2 = BIAS["forecast_bias"]
check("a forecast 1.8 x too high is flagged: median ratio below 0.8, the warning says HIGH is not reachable", fb2["biased"] is True and fb2["median_ratio"] < 0.8
      and "HIGH is not reachable until corrected" in fb2["warning"], str(fb2)[:240])
ev_b = R.confidence_evidence(BIAS)
check("the evidence surfaces the warning and fails the criterion", ev_b["warnings"] == [fb2["warning"]] and ev_b["criteria"]["forecast_bias"]["status"] == "FAIL"
      and "forecast_bias" in ev_b["blocking"] and ev_b["classification"] == "NOT_PROVEN")
low = R.forecast_bias([{"day": f"2026-10-{d:02d}", "forecast_kwh": 10.0, "actual_kwh": 14.0} for d in range(1, 15)])
check("a forecast that is too LOW is biased too (ratio 1.4 > 1.25)", low["biased"] is True and low["median_ratio"] == 1.4)
few = R.forecast_bias([{"day": "2026-10-01", "forecast_kwh": 10.0, "actual_kwh": 2.0}] * 5)
check("too few days: the bias is not judged (None), no warning, the criterion is INSUFFICIENT_DATA", few["biased"] is None and few["warning"] is None
      and R.confidence_evidence({"n_days": 100, "forecast_bias": few})["criteria"]["forecast_bias"]["status"] == "INSUFFICIENT_DATA")
check("curtailment lowers the apparent ratio; excluding the throttled days brings it back up", bt_c["forecast_bias"]["median_ratio"] <= bt_x["forecast_bias"]["median_ratio"]
      and bt_x["forecast_bias"]["n"] < bt_c["forecast_bias"]["n"], f"{bt_c['forecast_bias']['median_ratio']} vs {bt_x['forecast_bias']['median_ratio']}")

# ------------------------------------------------------------------------------------------------ [5] hourly mode on a short window
section("[5] hourly statistics on a short window: the minimum number of distinct days (derives shade.HOURLY_MIN_DAYS)")
LEAF_HALF = 0.5                                   # half-leaf canopy: beam transmission about 0.3, trunks 0.06
MD0 = date(2026, 10, 1)
_gen_cache: dict = {}


def hourly_window(arr, n: int, seed: int):
    key = (arr.name, seed)
    if key not in _gen_cache:
        _gen_cache[key] = generate(arr, MD0, 63, lambda d: LEAF_HALF, seed, clear_share=0.25)[0]
    cut = utc_ts(MD0.year, MD0.month, MD0.day) + n * 86400
    return to_hourly([x for x in _gen_cache[key] if x[0] < cut]), cut


def measure(arr, model, n: int, seed: int, dark_t: float = 0.5) -> tuple[float, float, int]:
    """(share of the planted INTERIOR dark cells the hourly atlas found, share of learned open cells it wrongly called dark, n interior dark cells).
    Interior = every neighbouring visited cell is dark too: an hour of sun spans ~15 degrees of azimuth, so the edge of a tree block is blurred
    by construction and is not what the day count can fix. Found = learned with transmission under 0.6; wrongly dark = truth >= 0.8 but learned < 0.5."""
    hs, asof = hourly_window(arr, n, seed)
    at = S.learn_atlas(hs, model, LAT, LON, asof, CFGH, {})
    path = {}
    for k in range(n):
        base = asof - (n - k) * 86400
        for m in range(0, 1440, 10):
            az, el = sun(base + m * 60 + 300)
            if el >= 2 and S.clear_sky_w(az, el, arr) >= 15 * arr.kwp:
                c = at.cell_of(az, el)
                path[c] = truth_ratio((c[0] + 0.5) * CFGH.az_bin_deg, (c[1] + 0.5) * CFGH.el_bin_deg, arr, LEAF_HALF)
    interior = [c for c, t in path.items() if t < dark_t and all(path.get((c[0] + a, c[1] + b), 0.0) < dark_t for a in (-1, 0, 1) for b in (-1, 0, 1))]
    found = sum(1 for c in interior if c in at.cells and at.cells[c][0] < 0.6) / max(1, len(interior))
    opened = [c for c, t in path.items() if t >= 0.8 and c in at.cells]
    false_dark = sum(1 for c in opened if at.cells[c][0] < 0.5) / max(1, len(opened))
    return found, false_dark, len(interior)


def sweep(model_err: tuple[float, float], n: int):
    rows = []
    for arr in (PV1, PV2):
        model = dataclasses.replace(arr, azimuth_deg=arr.azimuth_deg + model_err[0], tilt_deg=max(5.0, arr.tilt_deg + model_err[1]))
        rows += [measure(arr, model, n, seed) for seed in (1, 2, 3, 4)]
    return min(r[0] for r in rows), max(r[1] for r in rows)


GRID = (3, 4, 5, 6, 7, 10, 14, 21)
ERRS = ((0.0, 0.0), (10.0, 5.0), (-10.0, -5.0))
table = {n: [sweep(e, n) for e in ERRS] for n in GRID}
for n in GRID:
    print(f"    {n:>2} days: found min {min(x[0] for x in table[n]):.2f}, false-dark max {max(x[1] for x in table[n]):.3f}")
ok_n = [n for n in GRID if all(f >= 0.8 and fd <= 0.05 for f, fd in table[n])]
derived = next(n for n in ok_n if all(m in ok_n for m in GRID if m >= n))
check("the measured minimum number of distinct days (>= 80 % of interior dark cells found, <= 5 % false dark, all model errors up to 10 degrees) equals HOURLY_MIN_DAYS",
      derived == S.HOURLY_MIN_DAYS, f"derived {derived}, constant {S.HOURLY_MIN_DAYS}")
check("below the minimum the hourly atlas finds none of them (not enough cells with enough samples and days)", all(table[n][0][0] < 0.8 for n in GRID if n < S.HOURLY_MIN_DAYS))
f25, fd25 = sweep((25.0, 0.0), 21)
f25b, _fdb = sweep((25.0, 0.0), 63)
check("a clear-sky model whose orientation is 25 degrees off defeats the hourly mode however many days it gets (the real-data finding)",
      f25 < 0.8 and f25b < 0.8 or fd25 > 0.05, f"21 d: found {f25:.2f}, false-dark {fd25:.3f}; 63 d: found {f25b:.2f}")
# the evidence gate
short_bt = {"n_days": 100, "interval_s": 3600, "atlas_days_latest": {"pv1": 9, "pv2": 30}}
long_bt = {"n_days": 100, "interval_s": 3600, "atlas_days_latest": {"pv1": 60, "pv2": 60}}
fine_bt = {"n_days": 100, "interval_s": 300, "atlas_days_latest": {"pv1": 9, "pv2": 9}}
g = lambda bt, **kw: R.confidence_evidence(bt, day_path_coverage=0.97, **kw)["criteria"]["atlas_coverage"]["status"]
check("evidence: an hourly atlas learned from fewer days than the minimum is INSUFFICIENT_DATA although its coverage is high", g(short_bt) == "INSUFFICIENT_DATA")
check("evidence: enough days passes; a 5-minute atlas is not gated by the hourly rule; the days can also be passed explicitly",
      g(long_bt) == "PASS" and g(fine_bt) == "PASS" and g(long_bt, atlas_days={"pv1": 3, "pv2": 60}) == "INSUFFICIENT_DATA")
check("the proposed margin is above the measured floor and in the proposal block", R.PROPOSED["min_hourly_atlas_days"] >= S.HOURLY_MIN_DAYS)

# ------------------------------------------------------------------------------------------------ [6] orientation
section("[6] orientation: sensitivity of the backtest errors, and a conservative clear-day fit that refuses when it cannot know")
SENS = R.orientation_sensitivity(HOUR, ARR, FC, LAT, LON, TZ, CFGH, tilts=(20.0, 50.0), azimuths=(150.0, 225.0), relearn_days=28,
                                 first_day=date(2026, 9, 1), last_day=date(2026, 11, 14))
check("sensitivity: one backtest per perturbation, applied to all arrays and to each array on its own (2 tilts + 2 azimuths) x (all, pv1, pv2)",
      len(SENS["cases"]) == 12 and {c["scope"] for c in SENS["cases"]} == {"all", "pv1", "pv2"} and {c["param"] for c in SENS["cases"]} == {"tilt_deg", "azimuth_deg"})
sp = SENS["spread"]
check("sensitivity: the spread of the hourly and morning errors is reported with and without the shade factors", all(sp[v][m]["n"] == 13 and sp[v][m]["range"] > 0
      for v in ("shade", "no_shade") for m in ("hourly_mae_wh", "morning_hourly_mae_wh")))
check("sensitivity: the learned factors absorb part of an unknown orientation (their error spread is smaller than the unshaded model's)",
      SENS["shade_absorbs_orientation"] is True and sp["shade"]["hourly_mae_wh"]["range"] < sp["no_shade"]["hourly_mae_wh"]["range"]
      and sp["shade"]["morning_hourly_mae_wh"]["range"] < sp["no_shade"]["morning_hourly_mae_wh"]["range"], str(sp)[:300])
check("sensitivity: it fits nothing; the baseline is the configured orientation", "no orientation is fitted" in SENS["basis"] and SENS["baseline"]["n_days"] > 0)

PX = S.ArrayConfig("pvx", 5.0, 40.0, 160.0)                 # the planted truth the fit must find (on the grid) ...
PO = S.ArrayConfig("pvx", 5.0, 37.0, 167.0)                 # ... and one that is not on the grid
FD0 = date(2026, 8, 15)
clean_x = generate(PX, FD0, 92, lambda d: 1.0, 7, trees=(), clear_share=0.7)[0]
fit = R.fit_orientation_clear_days(clean_x, PX, LAT, LON, TZ, CFG5)
check("a clean synthetic site is IDENTIFIED at the planted orientation, labelled as inferred", fit["verdict"] == "IDENTIFIED" and fit["basis"] == "inferred"
      and fit["best"]["tilt_deg"] == 40.0 and fit["best"]["azimuth_deg"] == 160.0 and fit["relative_residual"] < 0.05, str(fit)[:300])
check("the result carries the candidate region, the residual and a note that it is not a measurement", fit["candidate_region"]["azimuth_span"] <= 25 and fit["candidate_region"]["tilt_span"] <= 30
      and "not a measurement" in fit["note"])
fit_o = R.fit_orientation_clear_days(generate(PO, FD0, 92, lambda d: 1.0, 7, trees=(), clear_share=0.7)[0], PO, LAT, LON, TZ, CFG5)
check("an orientation between grid points is found to within a grid step or two", fit_o["verdict"] == "IDENTIFIED" and abs(fit_o["best"]["azimuth_deg"] - 167) <= 10 and abs(fit_o["best"]["tilt_deg"] - 37) <= 10, str(fit_o["best"]))
fit_h = R.fit_orientation_clear_days(to_hourly(clean_x), PX, LAT, LON, TZ, CFGH)
check("hourly means give the same answer", fit_h["verdict"] == "IDENTIFIED" and fit_h["best"]["azimuth_deg"] == 160.0 and fit_h["best"]["tilt_deg"] == 40.0)
WALL = ((60.0, 200.0, 45.0),)                                # a wall of trees over the whole morning and midday sky
shaded_x = generate(PO, FD0, 92, lambda d: 1.0, 7, trees=WALL, clear_share=0.6)[0]
throttled = [(t0, w * 0.35, True) if (9 <= datetime.fromtimestamp(t0, tz=UTC).hour < 15 and datetime.fromtimestamp(t0, tz=UTC).day % 4) else (t0, w) for t0, w in shaded_x]
for label, data in (("heavy shading", shaded_x), ("heavy shading and curtailment", throttled)):
    f = R.fit_orientation_clear_days(data, PO, LAT, LON, TZ, CFG5)
    check(f"{label}: NOT_IDENTIFIABLE, with the residual, the candidate region and the reasons", f["verdict"] == "NOT_IDENTIFIABLE" and f["basis"] == "inferred" and f["relative_residual"] > 0.2
          and f["candidate_region"]["azimuth_span"] > 25 and len(f["reasons"]) >= 2 and f["best"] is not None, str(f)[:300])
curt_only = [(t0, w * 0.35, True) if (9 <= datetime.fromtimestamp(t0, tz=UTC).hour < 15 and datetime.fromtimestamp(t0, tz=UTC).day % 4) else (t0, w)
             for t0, w in generate(PO, FD0, 92, lambda d: 1.0, 7, trees=(), clear_share=0.7)[0]]
check("curtailed hours are simply left out: curtailment alone does not spoil the fit", R.fit_orientation_clear_days(curt_only, PO, LAT, LON, TZ, CFG5)["verdict"] == "IDENTIFIED")
few_h = R.fit_orientation_clear_days([x for x in clean_x if x[0] < utc_ts(2026, 8, 17)], PX, LAT, LON, TZ, CFG5)
check("too little data is INSUFFICIENT_DATA, not a guess", few_h["verdict"] == "INSUFFICIENT_DATA" and few_h["best"] is None and few_h["basis"] == "inferred")
check("the fit returns no ready-to-apply array configuration, only an inferred best candidate", "arrays" not in fit and "array_config" not in fit and fit["basis"] == "inferred")

# ------------------------------------------------------------------------------------------------ review pins (SL-03): the sensitivity scopes and the spread
section("[6b] review pins: each perturbation scope changes the error, and the spread is max minus min")
for param, value in sorted({(c["param"], c["value"]) for c in SENS["cases"]}):
    three = [c for c in SENS["cases"] if c["param"] == param and c["value"] == value]
    check(f"sensitivity: {param} = {value:g}: the 'all', 'pv1' and 'pv2' scopes give three different unshaded errors (the scope decides which arrays are perturbed)",
          {c["scope"] for c in three} == {"all", "pv1", "pv2"} and len({c["no_shade"]["hourly_mae_wh"] for c in three}) == 3, str([(c["scope"], c["no_shade"]["hourly_mae_wh"]) for c in three]))
check("sensitivity: every reported range is max minus min of that series (not the maximum)",
      all(abs(sp[v][m]["range"] - (sp[v][m]["max"] - sp[v][m]["min"])) < 0.011 and sp[v][m]["range"] < sp[v][m]["max"] for v in ("shade", "no_shade") for m in ("hourly_mae_wh", "morning_hourly_mae_wh")), str(sp)[:300])
check("sensitivity: the spread includes the baseline run (13 values for 12 cases) and its range covers it",
      all(sp[v][m]["min"] <= SENS["baseline"][v][m] <= sp[v][m]["max"] for v in ("shade", "no_shade") for m in ("hourly_mae_wh", "morning_hourly_mae_wh")))

print("\n" + ("ALL PASSED" if not FAILURES else f"{len(FAILURES)} FAILED: {FAILURES}"))
if FAILURES:
    sys.exit(1)
