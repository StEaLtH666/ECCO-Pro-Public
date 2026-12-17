#!/usr/bin/env python3
"""READ-ONLY shade / forecast evidence report: walk-forward backtest and the HIGH-confidence evidence (SHADOW advice only).

For each past day D: learn the atlas as of the start of D (nothing newer), predict D's hourly PV from the forecast that was
recorded for D, with and without the shade factors, and score it against the actual generation. The forecast knows nothing
about the trees; the hour factors move energy out of the shaded hours (day total unchanged). Then `confidence_evidence()` turns
the backtest plus the day's own conditions into PASS / FAIL / INSUFFICIENT_DATA per criterion. The classification is HIGH only
when EVERY criterion passes; anything else is NOT_PROVEN. The evidence also separates a measured FAIL (`failed`: the data showed it)
from evidence that is missing (`not_proven`: INSUFFICIENT_DATA, nothing was measured against the data); `blocking` is both together.
Nothing here enables, schedules or recommends exporting: pre-solar
export stays prohibited until the reserve, economic and forecasting safeguards are proven (see docs/intelligence/SHADE_LEARNING.md).

Pure functions on plain data (no clock, no network, no writes); the CLI only reads local files and prints JSON.

    python -I -B -X utf8 intelligence/tools/shade_report.py --export shade.json --arrays arrays.json --lat <lat> --lon <lon> \\
        --tz <zone> (--forecasts forecasts.json | --scorecard scorecard.db) [--required-kwh X --required-morning-kwh Y] \\
        [--decision-day YYYY-MM-DD --forecast-age-h H --rain-flag yes|no --sources a=12.3,b=11.0]

Forecast file: {"format": "ecco-shade-forecasts-v1", "days": {"YYYY-MM-DD": {"sources": {"forecast_solar": 12.3, "solcast": 10.1},
"p50": 11.0, "p10": 8.5, "p90": 13.0, "issued_utc": 1700000000}}}; only "sources" or "p50" is needed (see `backtest`)."""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import shade as S  # noqa: E402
from intelligence import stats  # noqa: E402
from intelligence.timeutil import day_bounds, utc_from_ts, zone  # noqa: E402

FORECAST_FORMAT = "ecco-shade-forecasts-v1"

# ===================================================================================================================
# PROPOSED, for the owner. Every threshold of the HIGH-confidence classification lives in this one block; nothing else
# in this file decides what "enough" means. They are proposals to be confirmed or changed by the owner, not agreed values.
# ===================================================================================================================
PROPOSED = {
    "min_validated_days": 60,             # walk-forward days with actuals and a forecast (about two months, not one lucky week)
    "p10_min_coverage": 0.90,             # the P10 lower bound must hold on at least this share of days ...
    "p10_wilson_lower_min": 0.80,         # ... and the one-sided 95 % Wilson lower bound of that share must still be at least this
    "max_median_daily_error_pct": 15.0,   # upper 95 % (order-statistic) bound of the median absolute whole-day error, percent of actual
    "max_forecast_age_h": 18.0,           # the forecast used for the decision day was issued no longer ago than this
    "max_source_disagreement_pct": 25.0,  # |a - b| / mean of the two forecast sources for the decision day
    "min_path_coverage": 0.90,            # share (by clear-sky energy) of the decision day's sun path the atlas has learned
    "season_lookback_days": 21,           # no leaf-season shift flagged on any array over this many recent days
    "min_go_decisions": 10,               # the zero-false-go claim needs at least this many 'go' decisions to mean anything
    "max_false_go": 0,                    # a wrong 'go' is never acceptable; a missed opportunity is
    "derived_bound_quantile": 0.03,       # a P10 bound derived from earlier errors uses this quantile (more cautious than 0.10, so the 90 % coverage test has margin)
    "go_margin_frac": 0.15,               # a 'go' needs the P10 bound to exceed the requirement by this share (a margin on top of the bound)
    "morning_before_hour": 11,            # local hours before this are the 'morning' (where shade matters)
    "uncurtailed_share_max": 0.20,        # a scored day with at most this share of daylight hours curtailed counts as an 'un-curtailed' validated day
    "bias_ratio_low": 0.80,               # the median actual / forecast ratio must lie in [low, high] ...
    "bias_ratio_high": 1.25,              # ... otherwise the forecast is biased and the per-day correction does not remove it
    "bias_min_days": 10,                  # fewer scored days than this (overall, or in one calendar month): the bias cannot be judged there; every month with at least this many days is judged too
    "bias_class_clear": 0.70,             # day class by actual energy / the local (+-14 d) 90th percentile: >= clear, >= mixed, else overcast
    "bias_class_mixed": 0.35,
    "min_hourly_atlas_days": 14,          # an atlas learned from hourly means on fewer distinct days is not trusted (measured floor: shade.HOURLY_MIN_DAYS;
                                          # the margin is a proposal: a real 10-day window found none of the shade the 5-minute mode found)
    "paired_window_days": 21,             # paired-cell season comparison: early and late atlas windows ...
    "paired_lookback_days": 42,           # ... at the two ends of this lookback (adjacent windows: the sun path then still overlaps)
}
Z95_ONE_SIDED = 1.645
BLOCK_BAD = ("transmission_up", "transmission_down_suspected")       # detect_season_shift verdicts that are a detection (the others: no_change, insufficient_data)
BLOCK_NO_CHANGE = "no_change"                                          # the only conclusive "nothing changed" block-detector verdict
PAIRED_BAD = ("LEAF_DROP_OR_CLEARING", "NEW_SHADING")                  # detect_season_change_paired verdicts that are a detection (the others: NO_CHANGE, INSUFFICIENT_DATA)
PAIRED_NO_CHANGE = "NO_CHANGE"                                         # the only conclusive "nothing changed" paired-cell verdict (shade.PAIRED_VERDICTS)


@dataclass(frozen=True)
class DayForecast:
    day: date
    sources: Mapping[str, float] = field(default_factory=dict)   # raw day-ahead kWh per forecast source (Forecast.Solar, Solcast ...)
    p50: float | None = None                                     # the plan's own (already corrected) day forecast, if one was recorded
    p10: float | None = None
    p90: float | None = None
    issued_utc: int | None = None


# ---------------------------------------------------------------------------------------------------- forecast inputs
def _finite_kwh(x) -> float | None:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0 else None


def _finite_number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def forecasts_from_json(obj: Mapping) -> dict[date, DayForecast]:
    """Plain JSON of daily forecasts per source (see the module docstring). Bad values are dropped, not guessed."""
    if obj.get("format") != FORECAST_FORMAT:
        raise ValueError(f"unsupported forecast format {obj.get('format')!r}")
    out: dict[date, DayForecast] = {}
    for k, v in obj["days"].items():
        src = {str(n): x for n, x in ((n, _finite_kwh(x)) for n, x in (v.get("sources") or {}).items()) if x is not None}
        iss = v.get("issued_utc")
        out[date.fromisoformat(k)] = DayForecast(date.fromisoformat(k), src, _finite_kwh(v.get("p50")), _finite_kwh(v.get("p10")),
                                                 _finite_kwh(v.get("p90")), int(iss) if isinstance(iss, (int, float)) and not isinstance(iss, bool) else None)
    return out


def forecasts_from_scorecard_rows(rows: Sequence[Mapping], tz_name: str, min_lead_minutes: int = 60) -> dict[date, DayForecast]:
    """Scorecard `forecasts` rows (kind 'pv_kwh:day') -> one DayForecast per local day: the latest one issued at least
    `min_lead_minutes` before the day started. predicted = p50, band_low / band_high = p10 / p90, the chosen source and its raw
    value come from explanation_json (the scorecard keeps only the source the plan chose, so two-source agreement needs the JSON file)."""
    tz = zone(tz_name)
    best: dict[date, tuple[str, Mapping]] = {}
    for r in rows:
        if r["kind"] != "pv_kwh:day" or r["lead_minutes"] < min_lead_minutes:
            continue
        d = datetime.fromisoformat(r["horizon_start_utc"]).astimezone(tz).date()
        if d not in best or r["issued_utc"] > best[d][0]:
            best[d] = (r["issued_utc"], r)
    out = {}
    for d, (iss, r) in best.items():
        try:
            ex = json.loads(r["explanation_json"] or "{}") or {}
        except (TypeError, ValueError):
            ex = {}
        src = {str(ex["source"]): _finite_kwh(ex.get("raw"))} if ex.get("source") and _finite_kwh(ex.get("raw")) is not None else {}
        out[d] = DayForecast(d, src, _finite_kwh(r["predicted"]), _finite_kwh(r["band_low"]), _finite_kwh(r["band_high"]),
                             int(datetime.fromisoformat(iss).timestamp()))
    return out


def load_scorecard_forecasts(path: str | Path, tz_name: str) -> dict[date, DayForecast]:
    """Read the scorecard database read-only (mode=ro, query_only)."""
    con = sqlite3.connect(f"file:{Path(path).as_posix()}?mode=ro", uri=True, timeout=30)
    try:
        con.execute("PRAGMA query_only=1")
        con.row_factory = sqlite3.Row
        return forecasts_from_scorecard_rows(con.execute("SELECT kind, lead_minutes, horizon_start_utc, issued_utc, predicted, band_low, band_high, "
                                                         "explanation_json FROM forecasts WHERE kind='pv_kwh:day'").fetchall(), tz_name)
    finally:
        con.close()


# ---------------------------------------------------------------------------------------------------- small statistics
def wilson_lower(successes: int, n: int, z: float = Z95_ONE_SIDED) -> float:
    """One-sided lower confidence bound of a proportion (Wilson score)."""
    if n <= 0:
        return 0.0
    p = successes / n
    d = 1.0 + z * z / n
    centre = p + z * z / (2 * n)
    return max(0.0, (centre - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d)


def median_upper_bound(xs: Sequence[float], conf: float = 0.95) -> float | None:
    """Distribution-free upper confidence bound of the median (order statistic); None when n is too small to give one."""
    s = sorted(xs)
    n = len(s)
    acc = 0.0
    for k in range(n):
        acc += math.comb(n, k) / 2 ** n          # P(Binomial(n, 1/2) <= k)
        if acc >= conf:
            return s[k + 1] if k + 1 < n else None
    return None


# ---------------------------------------------------------------------------------------------------- forecast bias
def forecast_bias(rows: Sequence[Mapping], thr: Mapping | None = None) -> dict:
    """Median actual / forecast ratio over the scored backtest rows (the forecast as USED: after the per-day correction), overall, by calendar
    month and by day class (clear / mixed / overcast by the day's actual energy relative to the 90th percentile of the rows within +-14 days).
    The band [bias_ratio_low, bias_ratio_high] (inclusive) is applied to the overall median AND to the median of every calendar month with at least
    `bias_min_days` scored days: opposite monthly biases cancel in a pooled median (0.79 in one month and 1.3 in the next pool to 1.045) and must not
    hide each other. `biased` is True when the overall median or any judged month is outside the band, None when fewer than `bias_min_days` days
    in all; `overall_biased` is the pooled judgement alone, `months_biased` maps each offending month to its median, `months_not_judged` names the
    months with too few days (reported under `by_month`, not judged). The band is applied to the unrounded medians (the rounded ones are for display)."""
    t = {**PROPOSED, **(dict(thr) if thr else {})}
    lo, hi, min_days = t["bias_ratio_low"], t["bias_ratio_high"], int(t["bias_min_days"])
    pts = [(date.fromisoformat(r["day"]), r["actual_kwh"] / r["forecast_kwh"], r["actual_kwh"]) for r in rows if r["forecast_kwh"] > 0]
    out: dict = {"n": len(pts), "range": [lo, hi], "median_ratio": None, "by_month": {}, "by_class": {}, "biased": None, "overall_biased": None,
                 "months_biased": {}, "months_not_judged": [], "warning": None}
    if not pts:
        return out
    med_all = stats.median([x[1] for x in pts])
    out["median_ratio"] = round(med_all, 3)
    months: dict[str, list[float]] = {}
    classes: dict[str, list[float]] = {"clear": [], "mixed": [], "overcast": []}
    for d, ratio, act in pts:
        months.setdefault(d.strftime("%Y-%m"), []).append(ratio)
        near = [a for dd, _r, a in pts if abs((dd - d).days) <= 14]
        ref = stats.quantile(near, 0.90) if near else 0.0
        rel = act / ref if ref > 0 else 0.0
        classes["clear" if rel >= t["bias_class_clear"] else "mixed" if rel >= t["bias_class_mixed"] else "overcast"].append(ratio)
    sides: dict[str, str] = {}              # which side of the band an offending month is on (the rounded median can look like the edge itself: 0.7996 shows as 0.8)
    for m, v in sorted(months.items()):
        med = stats.median(v)
        judged = len(v) >= min_days
        out["by_month"][m] = {"n": len(v), "median_ratio": round(med, 3), "judged": judged, "biased": (not (lo <= med <= hi)) if judged else None}
        if not judged:
            out["months_not_judged"].append(m)
        elif out["by_month"][m]["biased"]:
            out["months_biased"][m] = round(med, 3)
            sides[m] = "below" if med < lo else "above" if med > hi else "outside"
    out["by_class"] = {c: {"n": len(v), "median_ratio": round(stats.median(v), 3) if v else None} for c, v in classes.items()}
    if len(pts) >= min_days:
        overall = not (lo <= med_all <= hi)
        out["overall_biased"] = overall
        out["biased"] = overall or bool(out["months_biased"])
        if out["biased"]:
            m = out["median_ratio"]
            head = f"median actual/forecast {m}, outside {lo}-{hi}" if overall else f"median actual/forecast {m} overall, inside {lo}-{hi}"
            tail = ("; months outside the band: " + ", ".join(f"{mo} ({out['by_month'][mo]['n']} days) {r} {sides[mo]}" for mo, r in out["months_biased"].items())) if out["months_biased"] else ""
            out["warning"] = (f"the forecast is biased ({head}{tail}); the per-day correction does not remove it; HIGH is not reachable until corrected")
    return out


# ---------------------------------------------------------------------------------------------------- backtest
def _clear_hourly_wh(arrays: Mapping[str, S.ArrayConfig], day: date, lat: float, lon: float, tz, cache: dict, step_s: int = 300) -> list[float]:
    t0, t1 = day_bounds(day, tz)
    out = [0.0] * 24
    for t in range(int(t0.timestamp()), int(t1.timestamp()), step_s):
        az, el = S._sun_at(t + step_s // 2, lat, lon, cache)
        if el <= 0:
            continue
        w = sum(S.clear_sky_w(az, el, a) for a in arrays.values())
        if w > 0:
            out[utc_from_ts(t + step_s // 2).astimezone(tz).hour] += w * step_s / 3600.0
    return out


def _stat(vals: Sequence[float], nd: int = 3) -> float | None:
    return round(sum(vals) / len(vals), nd) if vals else None


def backtest(samples: Mapping[str, Sequence[S.Sample]], arrays: Mapping[str, S.ArrayConfig], forecasts: Mapping[date, DayForecast],
             lat: float, lon: float, tz_name: str, cfg: S.ShadeConfig | None = None, *, first_day: date | None = None, last_day: date | None = None,
             relearn_days: int = 7, required_kwh: float | None = None, required_morning_kwh: float | None = None,
             thresholds: Mapping | None = None, max_curtailed_share: float | None = None, curtailment_configured: bool | None = None) -> dict:
    """Walk-forward backtest. Day D is predicted with the atlas learned as of the latest re-learn point at or before D's local
    midnight (every `relearn_days` from `first_day`), so nothing from D or later reaches it. The day forecast is the recorded p50 when
    there is one, else the mean of the sources times the trailing 7-day median actual/forecast ratio (the pv.py rule, at least 5 pairs).
    It is spread over the clear-sky hour shape ('no_shade') or the shade-adjusted shape with the same day total ('shade').
    The P10 bound is the recorded one, else p50 x (1 + the 10th percentile of earlier relative errors; at least 20 earlier days).
    `required_kwh` / `required_morning_kwh` define a 'go': the P10 bound of the day (and of its morning, shape-dependent) meets the
    requirement; a 'go' needs the bound to exceed the requirement by `go_margin_frac`, and is wrong when the ACTUAL does not meet the requirement itself.
    Curtailment: a day on which the battery was full throttled the output, so counting it as 'actual' makes every forecast look biased. Each
    row carries `curtailed_share` (share of daylight hours flagged curtailed in any array). With `max_curtailed_share` set, days above it are
    EXCLUDED from the day-total scoring (daily error, P10 day bound, bias, the trailing correction, the go policy) while the morning hours that
    were not curtailed are still scored; the default None scores every day as before. `forecast_bias` reports the median actual / forecast
    ratio overall, by month and by day class. Returns a plain dict.
    `curtailment_configured` is the exporter's declaration that a curtailment signal existed (history_convert's `_report.curtailment_configured`): without a
    signal every day looks un-curtailed, so the evidence does not count them as validated un-curtailed days unless the declaration is True, or there is NO
    declaration (None) and flagged samples were actually seen (`curtailment.flag_seen`). A declaration of False always wins: it blocks the count even when
    flagged samples are present (contradictory input is not trusted). `curtailment.n_excluded_correction_pairs` counts the days dropped from the trailing-correction history
    by the exclusion, whatever their date (the correction looks back past `first_day`, so excluded days before the scored range change the forecasts too)."""
    thr = {**PROPOSED, **(dict(thresholds) if thresholds else {})}
    cfg = cfg or S.ShadeConfig()
    tz = zone(tz_name)
    morning = int(thr["morning_before_hour"])
    names = sorted(arrays)
    cache: dict = {}
    # actual hourly Wh, summed over the arrays (only hours present for every array)
    per = [S.hourly_energy(samples[n], tz_name, interval_s=cfg.interval_s) for n in names]
    curt = [S.curtailed_hour_shares(samples[n], tz_name) for n in names]

    def curt_hours(d: date) -> set[int]:
        return {h for h in range(24) if any(c.get((d, h), 0.0) >= 0.5 for c in curt)}
    actual_h = {k: sum(p[k] for p in per) for k in set.intersection(*(set(p) for p in per))} if per else {}
    days_all = sorted(forecasts)
    first_day = first_day or (days_all[0] if days_all else date(2000, 1, 1))
    last_day = last_day or (days_all[-1] if days_all else date(2000, 1, 1))
    clear_cache: dict[date, list[float]] = {}

    def clear_of(d: date) -> list[float]:
        if d not in clear_cache:
            clear_cache[d] = _clear_hourly_wh(arrays, d, lat, lon, tz, cache)
        return clear_cache[d]

    def actual_day(d: date) -> tuple[list[float], bool]:
        clr = clear_of(d)
        tot = sum(clr)
        hrs = [actual_h.get((d, h)) for h in range(24)]
        ok = tot > 0 and all(hrs[h] is not None for h in range(24) if clr[h] >= 0.02 * tot)
        return [x if x is not None else 0.0 for x in hrs], ok

    # trailing ratio history (all days with a raw blend and a complete actual)
    blend_pairs: dict[date, tuple[float, float]] = {}
    atlas_at: dict[int, dict[str, S.Atlas]] = {}
    rows: list[dict] = []
    skipped = {"no_forecast": 0, "no_actual": 0, "no_correction": 0, "out_of_range": 0}
    rel_hist: list[float] = []
    morn_hist: dict[str, list[float]] = {"no_shade": [], "shade": []}
    n_excluded_pairs = 0
    for d in days_all:
        fc = forecasts[d]
        act_h, complete = actual_day(d)
        raw = [v for v in fc.sources.values()]
        blend = sum(raw) / len(raw) if raw else None
        clr_d = clear_of(d)
        day_hours = [h for h in range(24) if clr_d[h] > 0]
        ch = curt_hours(d)
        cshare = (sum(1 for h in day_hours if h in ch) / len(day_hours)) if day_hours else 0.0
        excluded = max_curtailed_share is not None and cshare > max_curtailed_share
        if complete and blend is not None and blend >= 1.0:
            if excluded:
                n_excluded_pairs += 1          # a pair the correction would have used: dropped, in or out of the scored range
            else:
                blend_pairs[d] = (blend, sum(act_h) / 1000.0)
        if d < first_day or d > last_day:
            skipped["out_of_range"] += 1
            continue
        if not complete:
            skipped["no_actual"] += 1
            continue
        if fc.p50 is not None:
            F, basis = fc.p50, "recorded_p50"
        elif blend is not None:
            prior = [(b, a) for dd, (b, a) in sorted(blend_pairs.items()) if dd < d and (d - dd).days <= 14][-7:]
            if len(prior) < 5:
                skipped["no_correction"] += 1
                continue
            F, basis = blend * stats.median([max(0.1, min(3.0, a / b)) for b, a in prior]), "blend_x_trailing_ratio"
        else:
            skipped["no_forecast"] += 1
            continue
        if F <= 0:
            skipped["no_forecast"] += 1
            continue
        # atlas as of the latest grid point at or before local midnight of d
        start = int(day_bounds(d, tz)[0].timestamp())
        k = max(0, (d - first_day).days // relearn_days)
        gd = first_day + timedelta(days=k * relearn_days)
        gts = int(day_bounds(gd, tz)[0].timestamp())
        if gts > start:
            gts = start
        if gts not in atlas_at:
            atlas_at[gts] = {n: S.learn_atlas(samples[n], arrays[n], lat, lon, gts, cfg, cache) for n in names}
        facs = S.combine_factors({n: S.hour_factors(atlas_at[gts][n], d, lat, lon, tz_name) for n in names})
        clr = clear_of(d)
        ctot = sum(clr)
        share_clear = [c / ctot for c in clr]
        share_shade = S.shade_hour_shape(share_clear, facs)
        act_day, act_morn = sum(act_h) / 1000.0, sum(act_h[:morning]) / 1000.0
        morning_clean = not any(h in ch for h in day_hours if h < morning)
        use_morn = morning_clean or max_curtailed_share is None          # default behaviour: every morning is scored as before
        valid_h = set(day_hours) if not excluded else {h for h in day_hours if h < morning and h not in ch}
        row = {"day": d.isoformat(), "forecast_kwh": F, "basis": basis, "actual_kwh": act_day, "actual_morning_kwh": act_morn,
               "curtailed_share": cshare, "excluded_from_day_scoring": excluded, "morning_scored": use_morn,
               "share_morning_clear": sum(share_clear[:morning]), "share_morning_shade": sum(share_shade[:morning]),
               "hours": {}, "coverage": S.day_coverage(facs)["learned"], "sources": dict(fc.sources)}
        for var, shp in (("no_shade", share_clear), ("shade", share_shade)):
            row["hours"][var] = [(act_h[h] - F * 1000.0 * shp[h]) for h in range(24) if clr[h] > 0 and h in valid_h]
            row["hours"][var + "_h"] = [h for h in range(24) if clr[h] > 0 and h in valid_h]
        q = float(thr["derived_bound_quantile"])
        p10 = fc.p10
        if excluded:
            p10 = None
        elif p10 is None and len(rel_hist) >= 20:
            p10 = max(0.0, F * (1.0 + stats.quantile(rel_hist, q)))
        row["p10_kwh"] = p10
        # the morning bound is always derived from the earlier relative morning errors of the same variant: the day's P10 says nothing
        # about its morning share (clouds shade-proof the morning), so day-p10 x share would not be a valid morning bound
        for var, key in (("no_shade", "share_morning_clear"), ("shade", "share_morning_shade")):
            fm = F * row[key]
            row["p10_morning_" + var] = max(0.0, fm * (1.0 + stats.quantile(morn_hist[var], q))) if len(morn_hist[var]) >= 20 and fm > 0 and use_morn else None
            if fm > 0.05 and use_morn:
                morn_hist[var].append((act_morn - fm) / fm)
        if not excluded:
            rel_hist.append((act_day - F) / F)
        rows.append(row)
    out: dict = {"n_days": len(rows), "skipped": skipped, "relearn_days": relearn_days, "morning_before_hour": morning,
                 "interval_s": cfg.interval_s, "first_day": rows[0]["day"] if rows else None, "last_day": rows[-1]["day"] if rows else None}
    variants = {}
    for var in ("no_shade", "shade"):
        errs = [e for r in rows for e in r["hours"][var]]
        morn = [e for r in rows for e, h in zip(r["hours"][var], r["hours"][var + "_h"]) if h < morning]
        m_share = "share_morning_shade" if var == "shade" else "share_morning_clear"
        m_err = [r["actual_morning_kwh"] - r["forecast_kwh"] * r[m_share] for r in rows if r["morning_scored"]]
        variants[var] = {"hourly_mae_wh": _stat([abs(e) for e in errs], 2), "hourly_bias_wh": _stat(errs, 2),
                         "morning_hourly_mae_wh": _stat([abs(e) for e in morn], 2), "morning_hourly_bias_wh": _stat(morn, 2),
                         "morning_kwh_mae": _stat([abs(e) for e in m_err]), "morning_kwh_bias": _stat(m_err),
                         "morning_kwh_median_abs": round(stats.median([abs(e) for e in m_err]), 3) if m_err else None}
    out["variants"] = variants
    scored = [r for r in rows if not r["excluded_from_day_scoring"]]
    pct = [100.0 * abs(r["actual_kwh"] - r["forecast_kwh"]) / r["actual_kwh"] for r in scored if r["actual_kwh"] > 0.5]
    out["daily"] = {"n": len(pct), "median_abs_pct": round(stats.median(pct), 2) if pct else None,
                    "median_abs_pct_upper95": (None if median_upper_bound(pct) is None else round(median_upper_bound(pct), 2)),
                    "mean_abs_pct": _stat(pct, 2), "bias_kwh": _stat([r["actual_kwh"] - r["forecast_kwh"] for r in scored])}
    ush = [r["curtailed_share"] for r in rows]
    out["curtailment"] = {"max_curtailed_share": max_curtailed_share, "n_days": len(rows), "n_excluded_days": len(rows) - len(scored),
                          "n_excluded_correction_pairs": n_excluded_pairs,
                          "n_days_scored_day_total": len(scored), "n_days_with_any_curtailment": sum(1 for x in ush if x > 0),
                          "uncurtailed_share_max": thr["uncurtailed_share_max"],
                          "n_uncurtailed_days": sum(1 for r in rows if r["curtailed_share"] <= thr["uncurtailed_share_max"] and not r["excluded_from_day_scoring"]),
                          "configured": curtailment_configured if isinstance(curtailment_configured, bool) else None,
                          "flag_seen": any(v > 0 for c in curt for v in c.values()),
                          "median_curtailed_share": round(stats.median(ush), 3) if ush else None,
                          "note": "curtailed hours are generated energy held back by the inverter; scored as actual they make a forecast look too high"}
    out["forecast_bias"] = forecast_bias(scored, thr)
    wp = [r for r in scored if r["p10_kwh"] is not None]
    p10d = sum(1 for r in wp if r["actual_kwh"] >= r["p10_kwh"])
    p10 = {"n": len(wp), "day": {"held": p10d, "coverage": round(p10d / len(wp), 3) if wp else None, "wilson_lower": round(wilson_lower(p10d, len(wp)), 3)}}
    for var in ("no_shade", "shade"):
        wm = [r for r in rows if r["p10_morning_" + var] is not None]
        held = sum(1 for r in wm if r["actual_morning_kwh"] >= r["p10_morning_" + var])
        p10["morning_" + var] = {"n": len(wm), "held": held, "coverage": round(held / len(wm), 3) if wm else None, "wilson_lower": round(wilson_lower(held, len(wm)), 3),
                                 "mean_bound_kwh": _stat([r["p10_morning_" + var] for r in wm])}
    out["p10"] = p10
    pol = None
    both = [r for r in wp if r["p10_morning_shade"] is not None and r["p10_morning_no_shade"] is not None]
    if (required_kwh is not None or required_morning_kwh is not None) and both:
        def success(r) -> bool:
            return (required_kwh is None or r["actual_kwh"] >= required_kwh) and (required_morning_kwh is None or r["actual_morning_kwh"] >= required_morning_kwh)

        def go(r, var) -> bool:
            m = 1.0 + float(thr["go_margin_frac"])
            return ((required_kwh is None or r["p10_kwh"] >= m * required_kwh)
                    and (required_morning_kwh is None or r["p10_morning_" + var] >= m * required_morning_kwh))
        pol = {"required_kwh": required_kwh, "required_morning_kwh": required_morning_kwh, "n_days": len(both),
               "opportunities": sum(1 for r in both if success(r)),
               "do_nothing": {"n_go": 0, "false_go": 0, "missed": sum(1 for r in both if success(r))}}
        for var in ("no_shade", "shade"):
            g = [r for r in both if go(r, var)]
            bad = [r["day"] for r in g if not success(r)]
            pol[var] = {"n_go": len(g), "false_go": len(bad), "false_go_days": bad,
                        "missed": sum(1 for r in both if success(r) and not go(r, var))}
    out["policy"] = pol
    out["atlas"] = {n: S.coverage(next(iter(atlas_at.values()))[n], lat, lon) for n in names} if atlas_at else {}
    out["atlas_days_latest"] = {n: atlas_at[max(atlas_at)][n].n_days for n in names} if atlas_at else {}
    out["days"] = [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k not in ("hours", "sources")} for r in rows]
    return out


# ---------------------------------------------------------------------------------------------------- the evidence
def _c(status: str, value, threshold, detail: str) -> dict:
    return {"status": status, "value": value, "threshold": threshold, "detail": detail}


def _season_findings(sv: Mapping, pv: Mapping) -> tuple[list[str], list[str]]:
    """Per-array reasons behind the season criterion: (measured detections, evidence missing or not recognised).
    `sv`: array -> block-detector verdict; `pv`: array -> {"verdict": ..., "n_common_cells": ...} (paired). Every array of EITHER input is judged on BOTH verdicts.
    A pass needs both lists empty, i.e. every array has the block verdict BLOCK_NO_CHANGE and the paired verdict PAIRED_NO_CHANGE: nothing else stands in for either."""
    found: list[str] = []
    missing: list[str] = []
    for k in sorted(set(sv) | set(pv), key=str):          # key=str: array names that are not all strings must not crash the criterion
        if k not in sv:
            missing.append(f"{k}: no block-detector verdict")
        elif sv[k] in BLOCK_BAD:
            found.append(f"{k}: block detector says {sv[k]}")
        elif sv[k] == BLOCK_NO_CHANGE:
            pass
        elif sv[k] == "insufficient_data":
            missing.append(f"{k}: block detector says insufficient_data")
        else:
            missing.append(f"{k}: block-detector verdict {sv[k]!r} not recognised")
        if k not in pv:
            missing.append(f"{k}: no paired verdict" + ("" if pv else " (the paired check was not supplied)"))
        elif pv[k]["verdict"] in PAIRED_BAD:
            found.append(f"{k}: paired check says {pv[k]['verdict']}")
        elif pv[k]["verdict"] == PAIRED_NO_CHANGE:
            pass
        elif pv[k]["verdict"] == "INSUFFICIENT_DATA":
            n = pv[k].get("n_common_cells")
            missing.append(f"{k}: paired verdict INSUFFICIENT_DATA (the paired check could not run" + ("" if n is None else f"; {n} common cells") + ")")
        else:
            missing.append(f"{k}: paired verdict {pv[k]['verdict']!r} missing or not recognised")
    return found, missing


def confidence_evidence(bt: Mapping, *, forecast_age_h: float | None = None, sources_kwh: Sequence[float] | None = None,
                        rain_or_heavy_cloud: bool | None = None, day_path_coverage: float | None = None,
                        season_verdicts: Mapping[str, str] | None = None, thresholds: Mapping | None = None,
                        paired_season: Mapping[str, Mapping] | None = None, atlas_days: Mapping[str, int] | None = None) -> dict:
    """PASS / FAIL / INSUFFICIENT_DATA per criterion with the numbers behind each. The classification is 'HIGH' only if EVERY criterion
    is PASS; any FAIL or INSUFFICIENT_DATA gives 'NOT_PROVEN' (never HIGH). The backtest supplies the history criteria; the decision-day
    arguments supply the day's own conditions, and a missing one is INSUFFICIENT_DATA, not a pass.
    Season criterion (`season_verdicts` per array from shade.detect_season_shift, `paired_season` per array from shade.detect_season_change_paired):
    FAIL = a measured detection on any array (block detector transmission_up / transmission_down_suspected, or paired LEAF_DROP_OR_CLEARING / NEW_SHADING);
    a detection outranks missing evidence. PASS needs EVERY array (the union of both inputs) to have BOTH a block-detector `no_change` AND a paired
    `NO_CHANGE`. Anything else is INSUFFICIENT_DATA = NOT PROVEN, never a pass: a paired INSUFFICIENT_DATA (the paired check could not run), a missing or
    unrecognised paired verdict, `paired_season` not supplied (None or empty), a block verdict of insufficient_data / missing / unrecognised, an array
    present in only one input, or nothing supplied. The block detector stays informative (its detections still FAIL) but its `no_change` cannot stand
    in for the paired evidence (owner decision, r8). The criterion's `detail` and `problems` name the case (measured / not proven) and the array.
    The result carries `failed` (criteria with status FAIL: measured against the data) and `not_proven` (status INSUFFICIENT_DATA: evidence
    missing), both in criteria order; `blocking` is their union in criteria order.
    `atlas_days` (per array; default the backtest's latest atlas) gates the atlas criterion for hourly-statistics atlases learned from too few
    distinct days: a coverage FAIL stays a FAIL, and absent or non-finite days, or an unknown sample interval, are INSUFFICIENT_DATA, never a skip.
    The forecast-bias warning (overall and per calendar month) is surfaced under 'warnings'."""
    t = {**PROPOSED, **(dict(thresholds) if thresholds else {})}
    cr: dict[str, dict] = {}
    n = int(bt.get("n_days") or 0)
    need = t["min_validated_days"]
    cr["validated_days"] = _c("PASS" if n >= need else "INSUFFICIENT_DATA", n, need, f"{n} walk-forward days with a forecast and complete actuals")
    enough = n >= need
    cu = bt.get("curtailment")
    nu = None if not cu else int(cu.get("n_uncurtailed_days") or 0)
    # a count of un-curtailed days only means something when a curtailment signal existed: declared by the exporter, or flagged samples seen
    # a declaration of "not configured" always wins over flagged samples (contradictory input is not trusted); only a bool counts as a declaration
    signal = bool(cu) and (cu.get("configured") is True or (cu.get("configured") is None and cu.get("flag_seen") is True))
    declared_off = bool(cu) and cu.get("configured") is False
    cr["enough_uncurtailed_days"] = _c("INSUFFICIENT_DATA" if nu is None or nu < need or not signal else "PASS", nu, need,
                                       ("validated days with at most %.0f %% of the daylight hours curtailed (battery full, output throttled)" % (100 * t["uncurtailed_share_max"])
                                        + ("" if nu is None or nu < need or signal else
                                           ("; but the exporter declared curtailment NOT configured (a declaration that wins over any flagged sample), "
                                            "so a day that was never checked is not an un-curtailed day") if declared_off else
                                           ("; but no sample carries a curtailment flag and the exporter did not declare curtailment configured, "
                                            "so a day that was never checked is not an un-curtailed day")))
                                       if cu else "no curtailment information in the backtest")
    fb = bt.get("forecast_bias") or {}
    warnings: list[str] = []
    if fb.get("biased") is None:
        cr["forecast_bias"] = _c("INSUFFICIENT_DATA", fb.get("median_ratio"), [t["bias_ratio_low"], t["bias_ratio_high"]], "too few scored days to judge the forecast bias")
    else:
        not_judged = list(fb.get("months_not_judged") or [])
        cr["forecast_bias"] = _c("FAIL" if fb["biased"] else "PASS", fb["median_ratio"], [t["bias_ratio_low"], t["bias_ratio_high"]],
                                 "median actual / forecast over the scored days (the forecast as used, after the per-day correction), judged overall and for every calendar month with at least "
                                 f"{int(t['bias_min_days'])} scored days" + (f"; not judged (too few days): {', '.join(not_judged)}" if not_judged else ""))
        cr["forecast_bias"]["months_outside_band"] = dict(fb.get("months_biased") or {})
        cr["forecast_bias"]["months_not_judged"] = not_judged
        if fb.get("warning"):
            warnings.append(fb["warning"])
    p10 = bt.get("p10") or {}
    for key, label in (("day", "whole-day"), ("morning_shade", "morning (shade-adjusted)")):
        nm = "p10_bound_" + ("day" if key == "day" else "morning")
        s = p10.get(key) or {}
        nn = p10.get("n", 0) if key == "day" else s.get("n", 0)
        if not enough or nn < need:
            cr[nm] = _c("INSUFFICIENT_DATA", s.get("coverage"), t["p10_min_coverage"], f"{nn} days with a {label} P10 bound, need {need}")
        else:
            ok = s["coverage"] >= t["p10_min_coverage"] and s["wilson_lower"] >= t["p10_wilson_lower_min"]
            cr[nm] = _c("PASS" if ok else "FAIL", {"coverage": s["coverage"], "wilson_lower": s["wilson_lower"], "n": nn},
                        {"coverage": t["p10_min_coverage"], "wilson_lower": t["p10_wilson_lower_min"]}, f"{label} P10 lower bound held on {s['held']} of {nn} days")
    dl = bt.get("daily") or {}
    ub = dl.get("median_abs_pct_upper95")
    if not enough or ub is None:
        cr["median_daily_error"] = _c("INSUFFICIENT_DATA", dl.get("median_abs_pct"), t["max_median_daily_error_pct"], "too few days for a confidence bound on the median")
    else:
        cr["median_daily_error"] = _c("PASS" if ub <= t["max_median_daily_error_pct"] else "FAIL", {"median_abs_pct": dl["median_abs_pct"], "upper95": ub},
                                      t["max_median_daily_error_pct"], "whole-day absolute error, percent of actual; the upper 95 % bound of the median is tested")
    v = bt.get("variants") or {}
    if not enough or not v.get("shade") or v["shade"]["morning_hourly_mae_wh"] is None:
        cr["shade_adds_value"] = _c("INSUFFICIENT_DATA", None, "shade <= no shade (hourly and morning MAE)", "no backtest")
    else:
        a, b = v["shade"], v["no_shade"]
        ok = a["hourly_mae_wh"] <= b["hourly_mae_wh"] and a["morning_hourly_mae_wh"] <= b["morning_hourly_mae_wh"]
        cr["shade_adds_value"] = _c("PASS" if ok else "FAIL", {"hourly_mae_wh": [a["hourly_mae_wh"], b["hourly_mae_wh"]], "morning_mae_wh": [a["morning_hourly_mae_wh"], b["morning_hourly_mae_wh"]]},
                                    "with <= without", "[with shade, without shade]")
    pol = bt.get("policy")
    if not enough or not pol or pol["shade"]["n_go"] < t["min_go_decisions"]:
        cr["zero_false_go"] = _c("INSUFFICIENT_DATA", None if not pol else pol["shade"], f"false go <= {t['max_false_go']} over >= {t['min_go_decisions']} go decisions",
                                 "no go policy run" if not pol else f"{pol['shade']['n_go']} go decisions")
    else:
        fg = pol["shade"]["false_go"]
        cr["zero_false_go"] = _c("PASS" if fg <= t["max_false_go"] else "FAIL", {"false_go": fg, "n_go": pol["shade"]["n_go"], "missed": pol["shade"]["missed"],
                                 "opportunities": pol["opportunities"], "no_shade_false_go": pol["no_shade"]["false_go"]}, t["max_false_go"],
                                 "a missed opportunity is acceptable, a wrong go is not; the do-nothing baseline has 0 false go by construction")
    if forecast_age_h is None:
        cr["fresh_forecast"] = _c("INSUFFICIENT_DATA", None, t["max_forecast_age_h"], "forecast age not supplied")
    else:
        cr["fresh_forecast"] = _c("PASS" if 0 <= forecast_age_h <= t["max_forecast_age_h"] else "FAIL", forecast_age_h, t["max_forecast_age_h"], "hours since the forecast was issued")
    good = [x for x in (sources_kwh or ()) if _finite_kwh(x) is not None]
    if len(good) < 2:
        cr["sources_agree"] = _c("INSUFFICIENT_DATA", None, t["max_source_disagreement_pct"], "two forecast sources are needed")
    else:
        mean = sum(good) / len(good)
        spread = 100.0 * (max(good) - min(good)) / mean if mean > 0 else float("inf")
        cr["sources_agree"] = _c("PASS" if spread <= t["max_source_disagreement_pct"] else "FAIL", round(spread, 1), t["max_source_disagreement_pct"], "percent spread of the sources for the decision day")
    cr["no_rain_or_heavy_cloud"] = (_c("INSUFFICIENT_DATA", None, False, "rain / cloud flag not supplied") if rain_or_heavy_cloud is None
                                    else _c("FAIL" if rain_or_heavy_cloud else "PASS", bool(rain_or_heavy_cloud), False, "weather flag for the decision day"))
    cov = day_path_coverage
    if cov is None:
        cr["atlas_coverage"] = _c("INSUFFICIENT_DATA", None, t["min_path_coverage"], "no coverage for the decision day")
    elif not _finite_number(cov) or not 0.0 <= cov <= 1.0:
        cr["atlas_coverage"] = _c("INSUFFICIENT_DATA", None, t["min_path_coverage"], f"the coverage supplied ({cov!r}) is not a share between 0 and 1")
    else:
        cr["atlas_coverage"] = _c("PASS" if cov >= t["min_path_coverage"] else "FAIL", round(cov, 3), t["min_path_coverage"],
                                  "share of the decision day's sun path the atlas has learned (lowest array)")
    if cr["atlas_coverage"]["status"] == "PASS":              # a coverage FAIL (or its own INSUFFICIENT_DATA) is never relabelled by the days gate
        days = dict(atlas_days) if atlas_days else dict(bt.get("atlas_days_latest") or {})
        need_days = max(int(S.HOURLY_MIN_DAYS), int(t["min_hourly_atlas_days"]))
        interval = bt.get("interval_s")
        shown = {k: (v if _finite_number(v) else None) for k, v in days.items()}
        if not _finite_number(interval) or interval <= 0:
            cr["atlas_coverage"] = _c("INSUFFICIENT_DATA", {"days": shown, "coverage": cov}, {"min_hourly_atlas_days": need_days, "coverage": t["min_path_coverage"]},
                                      "the sample interval of the backtest is unknown, so the hourly minimum-days rule cannot be applied")
        elif interval >= 1800 and (not days or not all(_finite_number(v) for v in days.values())):
            cr["atlas_coverage"] = _c("INSUFFICIENT_DATA", {"days": shown, "coverage": cov}, {"min_hourly_atlas_days": need_days, "coverage": t["min_path_coverage"]},
                                      "an atlas learned from hourly means needs the number of distinct days it was learned from, for every array; that is missing or not a finite number")
        elif interval >= 1800 and min(days.values()) < need_days:
            cr["atlas_coverage"] = _c("INSUFFICIENT_DATA", {"days": days, "coverage": cov}, {"min_hourly_atlas_days": need_days, "coverage": t["min_path_coverage"]},
                                      "an atlas learned from hourly means on fewer distinct days cannot be trusted to have found the shade")
    if not season_verdicts and not paired_season:
        cr["no_leaf_season_shift"] = _c("INSUFFICIENT_DATA", None, "no_change",
                                        "NOT PROVEN (evidence missing): season check not supplied (no block-detector verdict and no paired verdict)")
        cr["no_leaf_season_shift"]["paired"] = {}
        cr["no_leaf_season_shift"]["problems"] = ["not proven: season check not supplied (no block-detector verdict and no paired verdict)"]
    else:
        sv = dict(season_verdicts or {})
        pin = dict(paired_season or {})
        pv = {k: {"verdict": v.get("verdict"), "median_diff": v.get("median_diff"), "share_up": v.get("share_up"), "share_down": v.get("share_down"),
                  "n_common_cells": v.get("n_common_cells")} if isinstance(v, Mapping) else {"verdict": None} for k, v in pin.items()}
        # FAIL = a measured detection (outranks missing evidence). PASS = every array has a block no_change AND a paired NO_CHANGE. Anything else is NOT PROVEN
        # (INSUFFICIENT_DATA): the block detector's no_change does not stand in for a paired check that could not run (owner decision, r8)
        found, missing = _season_findings(sv, pv)
        base = f"over the last {t['season_lookback_days']} days (block detector) and the paired-cell comparison over its own lookback"
        if found:
            status = "FAIL"
            detail = f"FAIL (measured, a detection in the data): {base}; " + "; ".join(found) + ("; evidence also missing: " + "; ".join(missing) if missing else "")
        elif missing:
            status = "INSUFFICIENT_DATA"
            detail = f"NOT PROVEN (evidence missing, nothing was measured against the data): {base}; " + "; ".join(missing)
        else:
            status = "PASS"
            detail = f"{base}; every array: block detector no_change and paired NO_CHANGE"
        cr["no_leaf_season_shift"] = _c(status, sv, "no_change", detail)
        cr["no_leaf_season_shift"]["paired"] = pv
        cr["no_leaf_season_shift"]["problems"] = [f"measured: {x}" for x in found] + [f"not proven: {x}" for x in missing]
    blocking = [k for k, x in cr.items() if x["status"] != "PASS"]
    failed = [k for k, x in cr.items() if x["status"] == "FAIL"]                    # measured against the data
    not_proven = [k for k, x in cr.items() if x["status"] == "INSUFFICIENT_DATA"]   # evidence missing: nothing was measured
    return {"classification": "HIGH" if not blocking else "NOT_PROVEN", "blocking": blocking, "failed": failed, "not_proven": not_proven, "criteria": cr, "warnings": warnings,
            "thresholds": "PROPOSED, for the owner (constants block PROPOSED in intelligence/tools/shade_report.py)",
            "note": "evidence only: nothing here enables pre-solar export, which stays prohibited until the reserve, economic and forecasting safeguards are proven"}


def assess(samples: Mapping[str, Sequence[S.Sample]], arrays: Mapping[str, S.ArrayConfig], forecasts: Mapping[date, DayForecast], lat: float, lon: float,
           tz_name: str, cfg: S.ShadeConfig | None = None, *, decision_day: date | None = None, forecast_age_h: float | None = None,
           sources_kwh: Sequence[float] | None = None, rain_or_heavy_cloud: bool | None = None, required_kwh: float | None = None,
           required_morning_kwh: float | None = None, relearn_days: int = 7, thresholds: Mapping | None = None, **bt_kw) -> dict:
    """Backtest + the decision day's coverage and the leaf-season check + the evidence, in one call (what the CLI prints). With a decision day both
    season inputs (block detector and paired-cell comparison, per array) are computed and passed on; without one neither exists and the season
    criterion is NOT PROVEN ('not supplied'). The evidence's `failed` / `not_proven` lists tell a measured FAIL from missing evidence."""
    t = {**PROPOSED, **(dict(thresholds) if thresholds else {})}
    cfg = cfg or S.ShadeConfig()
    bt = backtest(samples, arrays, forecasts, lat, lon, tz_name, cfg, relearn_days=relearn_days, required_kwh=required_kwh,
                  required_morning_kwh=required_morning_kwh, thresholds=thresholds, **bt_kw)
    cov = season = None
    if decision_day is not None:
        asof = int(day_bounds(decision_day, zone(tz_name))[0].timestamp())
        cache: dict = {}
        facs = {n: S.hour_factors(S.learn_atlas(samples[n], arrays[n], lat, lon, asof, cfg, cache), decision_day, lat, lon, tz_name) for n in arrays}
        cov = min(S.day_coverage(f)["learned"] for f in facs.values())
        season = {n: S.detect_season_shift(samples[n], arrays[n], lat, lon, asof, cfg, lookback_days=int(t["season_lookback_days"]) + 14, sun_cache=cache)["verdict"] for n in arrays}
        paired = {n: S.detect_season_change_paired(samples[n], arrays[n], lat, lon, asof, cfg, lookback_days=int(t["paired_lookback_days"]),
                                                   window_days=int(t["paired_window_days"]), sun_cache=cache) for n in arrays}
        days = {n: S.learn_atlas(samples[n], arrays[n], lat, lon, asof, cfg, cache).n_days for n in arrays}
    else:
        paired = days = None
    ev = confidence_evidence(bt, forecast_age_h=forecast_age_h, sources_kwh=sources_kwh, rain_or_heavy_cloud=rain_or_heavy_cloud,
                             day_path_coverage=cov, season_verdicts=season, thresholds=thresholds, paired_season=paired, atlas_days=days)
    return {"backtest": bt, "evidence": ev}


# ---------------------------------------------------------------------------------------------------- orientation: sensitivity and a conservative fit
def _spread(vals: Sequence[float | None]) -> dict:
    v = [x for x in vals if x is not None]
    if not v:
        return {"n": 0, "min": None, "max": None, "range": None, "range_pct_of_median": None}
    med = stats.median(v)
    return {"n": len(v), "min": round(min(v), 2), "max": round(max(v), 2), "range": round(max(v) - min(v), 2),
            "range_pct_of_median": round(100.0 * (max(v) - min(v)) / med, 1) if med > 0 else None}


def orientation_sensitivity(samples: Mapping[str, Sequence[S.Sample]], arrays: Mapping[str, S.ArrayConfig], forecasts: Mapping[date, DayForecast],
                            lat: float, lon: float, tz_name: str, cfg: S.ShadeConfig | None = None, *,
                            tilts: Sequence[float] = (20.0, 35.0, 50.0), azimuths: Sequence[float] = (150.0, 180.0, 210.0, 225.0),
                            relearn_days: int = 14, **bt_kw) -> dict:
    """How much do the backtest errors depend on an orientation nobody measured? Reruns the walk-forward backtest with the tilt set to each of
    `tilts` (azimuth as configured) and the azimuth set to each of `azimuths` (tilt as configured), applied to ALL arrays at once and to EACH array
    separately (one-at-a-time perturbations: 7 x (1 + arrays) reruns by default; use a larger `relearn_days` to go faster). Returns every case and the
    spread (min, max, range, range as a percentage of the median) of the hourly and the morning hourly MAE WITH the shade factors and WITHOUT.
    The real-data finding this reproduces: the learned factors absorb an unknown orientation (their error barely moves) while the unshaded model swings
    widely. Nothing here fits or recommends an orientation; the configured one is the baseline. `bt_kw` goes to `backtest` (first_day, last_day, ...)."""
    cfg = cfg or S.ShadeConfig()
    names = sorted(arrays)
    scopes = [("all", tuple(names))] + [(n, (n,)) for n in names]

    def one(arr_map: Mapping[str, S.ArrayConfig]) -> dict:
        bt = backtest(samples, arr_map, forecasts, lat, lon, tz_name, cfg, relearn_days=relearn_days, **bt_kw)
        return {"n_days": bt["n_days"], **{var: {"hourly_mae_wh": bt["variants"][var]["hourly_mae_wh"], "morning_hourly_mae_wh": bt["variants"][var]["morning_hourly_mae_wh"]}
                                           for var in ("shade", "no_shade")}}

    cases = []
    for scope, who in scopes:
        for param, values in (("tilt_deg", tilts), ("azimuth_deg", azimuths)):
            for v in values:
                arr_map = {n: (dataclasses.replace(a, **{param: float(v)}) if n in who else a) for n, a in arrays.items()}
                cases.append({"scope": scope, "param": param, "value": float(v), **one(arr_map)})
    base = one(dict(arrays))
    spread = {var: {m: _spread([c[var][m] for c in cases] + [base[var][m]]) for m in ("hourly_mae_wh", "morning_hourly_mae_wh")} for var in ("shade", "no_shade")}
    return {"basis": "configured orientation perturbed; no orientation is fitted here", "baseline": base, "cases": cases, "spread": spread,
            "perturbations": {"tilt_deg": list(tilts), "azimuth_deg": list(azimuths), "scopes": [s for s, _w in scopes]},
            "shade_absorbs_orientation": (None if spread["shade"]["hourly_mae_wh"]["range"] is None or spread["no_shade"]["hourly_mae_wh"]["range"] is None
                                          else spread["shade"]["hourly_mae_wh"]["range"] < spread["no_shade"]["hourly_mae_wh"]["range"])}


def fit_orientation_clear_days(samples: Sequence[S.Sample], arr: S.ArrayConfig, lat: float, lon: float, tz_name: str, cfg: S.ShadeConfig | None = None, *,
                               n_top_days: int = 10, min_sun_el: float = 14.0, tilts: Sequence[float] = tuple(range(10, 65, 5)),
                               azimuths: Sequence[float] = tuple(range(90, 271, 10)), min_hours: int = 30, max_residual: float = 0.2,
                               near_best: float = 0.10, residual_floor: float = 0.005, max_azimuth_span: float = 25.0, max_tilt_span: float = 30.0) -> dict:
    """A deliberately conservative orientation fit for ONE array, and an honest refusal when the record cannot support it.
    Uses only the `n_top_days` days of highest energy, only hours that carry no curtailed sample, with the sun at least `min_sun_el` degrees up (hour
    centre). For each (tilt, azimuth) on a coarse grid: r = measured hourly mean power per kWp / hourly-averaged clear-sky power per kWp; scale =
    median r (soiling, losses and units cancel); residual = mean |r / scale - 1| (a relative L1 residual). NOT_IDENTIFIABLE when the best residual
    exceeds `max_residual`, or when the candidates within `near_best` (10 %) of the best residual (plus a noise floor `residual_floor`, so that a
    near-perfect best does not make the region razor thin) span more than `max_azimuth_span` degrees of azimuth
    or `max_tilt_span` degrees of tilt (tilt and azimuth trade off on a short autumn record), or when the best candidate (or the candidate region)
    sits on the EDGE of the search grid, where the true optimum may lie outside it and the spans cannot bound it (the edge is named in `reasons`
    and listed under `on_grid_edge`); INSUFFICIENT_DATA under `min_hours` usable hours.
    The result is INFERRED from the output and is labelled so (`basis`): it never replaces a measured or configured orientation. Shading that the
    clear-sky model does not know raises the residual, which is the point: heavy shading or curtailment gives NOT_IDENTIFIABLE, not a wrong answer."""
    cfg = cfg or S.ShadeConfig()
    tz = zone(tz_name)
    per_hour = 3600 // cfg.interval_s if cfg.interval_s < 3600 else 1
    buckets: dict[int, list] = {}
    for smp in samples:
        t0, w = smp[0], smp[1]
        if w is None or not math.isfinite(w) or w < 0:
            continue
        buckets.setdefault(int(t0 // 3600), []).append(smp)
    hours: list[tuple[int, float]] = []                    # (hour start ts, mean W) for hours with every sample present and none curtailed
    energy: dict[date, float] = {}
    for hb, rows in buckets.items():
        if len(rows) < per_hour:
            continue
        mean_w = sum(r[1] for r in rows) / len(rows)
        energy[utc_from_ts(hb * 3600).astimezone(tz).date()] = energy.get(utc_from_ts(hb * 3600).astimezone(tz).date(), 0.0) + mean_w
        if not any(S.is_curtailed(r) for r in rows):
            hours.append((hb * 3600, mean_w))
    top = set(sorted(energy, key=energy.get, reverse=True)[:n_top_days])
    cache: dict = {}
    use = []
    for t, w in hours:
        if utc_from_ts(t).astimezone(tz).date() not in top:
            continue
        subs = [S._sun_at(t + k * 300 + 150, lat, lon, cache) for k in range(12)]
        if S._sun_at(t + 1800, lat, lon, cache)[1] < min_sun_el or any(e <= 0 for _a, e in subs):
            continue
        use.append((w / arr.kwp, subs))
    base = {"basis": "inferred", "n_days": len(top), "n_hours": len(use), "on_grid_edge": [], "grid": {"tilt_deg": [min(tilts), max(tilts)], "azimuth_deg": [min(azimuths), max(azimuths)]},
            "note": "inferred from the output of the highest-energy days; not a measurement: the configured orientation always wins"}
    if len(use) < min_hours:
        return {"verdict": "INSUFFICIENT_DATA", "best": None, "relative_residual": None, **base, "reasons": [f"{len(use)} usable hours, need {min_hours}"]}
    scored = []
    for tl in tilts:
        for az in azimuths:
            unit = S.ArrayConfig("fit", 1.0, float(tl), float(az), 1.0)
            ratios = []
            for p_kwp, subs in use:
                m = sum(S.clear_sky_w(a, e, unit) for a, e in subs) / len(subs)
                if m > 0:
                    ratios.append(p_kwp / m)
            if len(ratios) < min_hours:
                continue
            sc = stats.median(ratios)
            if sc <= 0:
                continue
            scored.append((sum(abs(r / sc - 1.0) for r in ratios) / len(ratios), float(tl), float(az), sc))
    if not scored:
        return {"verdict": "INSUFFICIENT_DATA", "best": None, "relative_residual": None, **base, "reasons": ["no candidate had enough usable hours"]}
    scored.sort()
    best = scored[0]
    near = [c for c in scored if c[0] <= best[0] * (1.0 + near_best) + residual_floor]
    az_span = max(c[2] for c in near) - min(c[2] for c in near)
    tl_span = max(c[1] for c in near) - min(c[1] for c in near)
    reasons = []
    if best[0] > max_residual:
        reasons.append(f"best relative residual {best[0]:.3f} exceeds {max_residual}")
    if az_span > max_azimuth_span:
        reasons.append(f"candidates within {near_best:.0%} of the best span {az_span:.0f} degrees of azimuth (limit {max_azimuth_span:.0f})")
    if tl_span > max_tilt_span:
        reasons.append(f"candidates within {near_best:.0%} of the best span {tl_span:.0f} degrees of tilt (limit {max_tilt_span:.0f})")
    # the grid edge: an optimum on (or a region reaching) the edge of the search grid may lie beyond it, and no span check can see that
    edges: list[str] = []
    for what, grid, best_v, reg in (("tilt", tilts, best[1], [c[1] for c in near]), ("azimuth", azimuths, best[2], [c[2] for c in near])):
        lo, hi = min(grid), max(grid)
        sides_best = ({"lower"} if best_v <= lo else set()) | ({"upper"} if best_v >= hi else set())
        for side in sorted(sides_best):
            edges.append(f"best {what} {side}")
            reasons.append(f"the best {what}, {best_v:.0f} degrees, is on the {side} edge of the search grid ({lo:.0f}-{hi:.0f} degrees): the optimum may lie outside it")
        sides_reg = ({"lower"} if min(reg) <= lo else set()) | ({"upper"} if max(reg) >= hi else set())
        for side in sorted(sides_reg - sides_best):
            edges.append(f"region {what} {side}")
            reasons.append(f"the candidate region reaches the {side} edge of the {what} grid ({lo:.0f}-{hi:.0f} degrees): the optimum may lie outside it")
    return {"verdict": "NOT_IDENTIFIABLE" if reasons else "IDENTIFIED", "best": {"tilt_deg": best[1], "azimuth_deg": best[2], "scale": round(best[3], 4)},
            "relative_residual": round(best[0], 4),
            "candidate_region": {"n": len(near), "tilt_range": [min(c[1] for c in near), max(c[1] for c in near)], "azimuth_range": [min(c[2] for c in near), max(c[2] for c in near)],
                                 "tilt_span": tl_span, "azimuth_span": az_span, "within": near_best},
            **base, "on_grid_edge": edges, "reasons": reasons}


# ---------------------------------------------------------------------------------------------------- CLI (read-only)
def _arrays_from_json(obj: Mapping) -> dict[str, S.ArrayConfig]:
    return {n: S.ArrayConfig(n, float(v["kwp"]), float(v["tilt_deg"]), float(v["azimuth_deg"]), float(v.get("performance_ratio", 0.85))) for n, v in obj.items() if not n.startswith("_")}


def _export_curtailment_configured(obj: Mapping) -> bool | None:
    """The exporter's declaration (history_convert writes `_report.curtailment_configured`); None when the export carries none or not a boolean."""
    rep = obj.get("_report")
    v = rep.get("curtailment_configured") if isinstance(rep, Mapping) else None
    return v if isinstance(v, bool) else None


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--export", required=True, help="ecco-shade-export-v1 JSON (5-minute or hourly)")
    ap.add_argument("--arrays", required=True, help='JSON {"pv1": {"kwp":..,"tilt_deg":..,"azimuth_deg":..}, ...} (site-local, git-ignored)')
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--tz", required=True)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--forecasts", help="ecco-shade-forecasts-v1 JSON")
    src.add_argument("--scorecard", help="scorecard SQLite file (opened read-only)")
    ap.add_argument("--required-kwh", type=float)
    ap.add_argument("--required-morning-kwh", type=float)
    ap.add_argument("--decision-day")
    ap.add_argument("--forecast-age-h", type=float)
    ap.add_argument("--rain-flag", choices=("yes", "no"))
    ap.add_argument("--sources", help="name=kWh,name=kWh for the decision day")
    ap.add_argument("--relearn-days", type=int, default=7)
    ap.add_argument("--max-curtailed-share", type=float, help="exclude days with more than this share of their daylight hours curtailed from the day-total scoring (default: none excluded)")
    a = ap.parse_args(argv)
    obj = json.loads(Path(a.export).read_text(encoding="utf-8"))
    samples, cfg = S.parse_export_with_config(obj)
    arrays = _arrays_from_json(json.loads(Path(a.arrays).read_text(encoding="utf-8")))
    fcs = forecasts_from_json(json.loads(Path(a.forecasts).read_text(encoding="utf-8"))) if a.forecasts else load_scorecard_forecasts(a.scorecard, a.tz)
    srcs = [float(x.split("=", 1)[1]) for x in a.sources.split(",")] if a.sources else None
    res = assess(samples, arrays, fcs, a.lat, a.lon, a.tz, cfg, decision_day=date.fromisoformat(a.decision_day) if a.decision_day else None,
                 forecast_age_h=a.forecast_age_h, sources_kwh=srcs, rain_or_heavy_cloud=None if a.rain_flag is None else a.rain_flag == "yes",
                 required_kwh=a.required_kwh, required_morning_kwh=a.required_morning_kwh, relearn_days=a.relearn_days,
                 max_curtailed_share=a.max_curtailed_share, curtailment_configured=_export_curtailment_configured(obj))
    print(json.dumps(res, indent=1, sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
