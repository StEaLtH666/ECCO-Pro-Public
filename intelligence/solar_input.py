"""Solar input (WP6, architecture 7.3): the PV forecast the plan rests on, scored against what the roof actually made, every day.

Intelligence NEVER writes a register and this module adds no control authority, no entity and no contract: it is pure arithmetic on
numbers it is handed (no clock read, no file or network access, no Home Assistant import) and it only DESCRIBES.

WHAT IS THE PRIMARY PV INPUT
  Solcast with the owner-enabled auto-dampening (13 Nov 2026) is the primary PV input: the forecast figures reach the advisor
  already dampened by the source. On top of that the advisor keeps its own small, reported correction (intelligence/pv.py,
  PvModel.ratio: a winsorised trailing median of actual / forecast per source). This module shows BOTH, side by side, and scores
  the forecast every day, so the owner (and the intent layer's HA-124) can see how far the forecast is being pulled down and
  whether it is still being pulled the right way:

    score_days(...)        one row per local day: forecast, actual, error, ratio, held or not, curtailed or not
    summarise(rows, ...)   the trailing window: bias, mean absolute error, median ratio, held share, a recent trend
    dampening_state(...)   the factor IN USE (the model ratio capped at 1.00: the plan only ever dampens, never boosts) and
                           how it relates to the scored ratio (NEAR_ONE, OVER_FORECASTING, UNDER_FORECASTING)
    season_check(...)      the winter tree-shade model (shade.py) as a DIAGNOSTIC: does the shade model's season call agree with
                           the way the scored ratio is moving? It never changes the factor
    build_block(...)       all of it as one bounded, JSON-safe block (`ecco-intel-solar-input/1`), never raising

THE PV SKILL GATE STAYS HELD (owner, 20 Nov; 0 of 49 real days improved). Nothing here lowers or raises an authorised charge
target: the block is shown, not applied. The constant PV_SKILL_GATE says so in the block itself.

A day is SCORED only when a finite forecast of at least MIN_FORECAST_KWH and a finite, non-negative actual exist (the same rule as
PvModel). A day on which the inverter held output back (battery full, export at its limit: `curtailed`) is shown but is NOT used
for the bias, the error or the ratio statistics: curtailment can only make the actual smaller than the roof could have made, so
such a day would read as an over-forecast that the forecast did not make.

Source names are opaque labels handed in by the caller. The runtime link passes position labels (never a site file name), and this
module never prints any other text it was given.

Evidence classes: CODE-DERIVED from intelligence/pv.py (the ratio and the pairing rule) and intelligence/shade.py (PAIRED_VERDICTS).
Every threshold below is a PROPOSED engineering value (not an owner value) and is named.
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any, Mapping, Sequence

from . import stats
from .pv import MIN_FORECAST_KWH, RATIO_MIN_PAIRS

SOLAR_INPUT_VERSION = "ecco-solar-input/1"
SCHEMA = "ecco-intel-solar-input/1"

PRIMARY_INPUT = "SOLCAST_AUTO_DAMPENED"
PV_SKILL_GATE = "HELD"                      # owner decision 20 Nov: the gate is not wired and nothing here enables it
FACTOR_CAP = 1.0                            # the intent layer only ever dampens (HA-124)

# PROPOSED engineering constants (not owner values)
WINDOW_DAYS = 14                            # the scoring window
TREND_DAYS = 7                              # the recent half and the half before it
TREND_MIN_DAYS = 3                          # each half needs this many used days for a trend
BAND_PCT = 20.0                             # a day HELD when |actual - forecast| <= this percent of the forecast
NEAR_ONE = (0.85, 1.15)                     # the median scored ratio of a well-dampened source
AGREE_TOL = 0.10                            # the model ratio and the scored median agree within this
SEASON_TREND_TOL = 0.05                     # a ratio trend smaller than this is "flat"
SEASON_NO_CHANGE_TOL = 0.10                 # NO_CHANGE from the shade model needs a trend inside this
MAX_ROWS_PER_SOURCE = 14                    # rows kept in the block, newest last
MAX_SOURCES = 4
MAX_BYTES = 8192

# row reasons (a day that is listed but not scored)
R_NO_FORECAST, R_NO_ACTUAL, R_TOO_SMALL, R_BAD_VALUE = "NO_FORECAST", "NO_ACTUAL", "FORECAST_TOO_SMALL", "BAD_VALUE"
# dampening states
S_NO_MODEL, S_NEAR_ONE, S_OVER, S_UNDER, S_INSUFFICIENT = "NO_MODEL", "NEAR_ONE", "OVER_FORECASTING", "UNDER_FORECASTING", "INSUFFICIENT_DATA"
# season check states
C_CONSISTENT, C_INCONSISTENT, C_NOT_ASSESSED = "CONSISTENT", "INCONSISTENT", "NOT_ASSESSED"
SHADE_CALLS = ("LEAF_DROP_OR_CLEARING", "NEW_SHADING", "NO_CHANGE", "INSUFFICIENT_DATA")   # shade.PAIRED_VERDICTS (a test pins it)


def _finite(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _r(x: float | None, nd: int = 2) -> float | None:
    return None if x is None else round(float(x), nd)


def score_days(forecasts: Mapping[date, Any], actuals: Mapping[date, Any], *, days: Sequence[date],
               curtailed: Any = frozenset(), band_pct: float = BAND_PCT) -> list[dict]:
    """One row per day of `days` (in the order given, de-duplicated). `forecasts` is the day-ahead forecast kWh as issued before
    dawn, `actuals` the day's measured PV kWh, `curtailed` the days the inverter held output back. Never raises."""
    rows: list[dict] = []
    seen: set[date] = set()
    cut = frozenset(curtailed) if isinstance(curtailed, (set, frozenset, list, tuple)) else frozenset()
    for d in days:
        if not isinstance(d, date) or d in seen:
            continue
        seen.add(d)
        f, a = forecasts.get(d), actuals.get(d)
        row: dict = {"day": d.isoformat(), "forecast_kwh": None, "actual_kwh": None, "error_kwh": None, "ratio": None,
                     "held": None, "curtailed": d in cut, "scored": False, "reason": None}
        if f is None:
            row["reason"] = R_NO_FORECAST
        elif not _finite(f) or f < 0:
            row["reason"] = R_BAD_VALUE
        elif a is None:
            row["forecast_kwh"] = _r(f)
            row["reason"] = R_NO_ACTUAL
        elif not _finite(a) or a < 0:
            row["forecast_kwh"] = _r(f)
            row["reason"] = R_BAD_VALUE
        elif f < MIN_FORECAST_KWH:
            row["forecast_kwh"], row["actual_kwh"] = _r(f), _r(a)
            row["reason"] = R_TOO_SMALL
        else:
            row.update(forecast_kwh=_r(f), actual_kwh=_r(a), error_kwh=_r(a - f), ratio=_r(a / f, 3),
                       held=abs(a - f) <= band_pct / 100.0 * f, scored=True)
        rows.append(row)
    return rows


def summarise(rows: Sequence[Mapping], *, window_days: int = WINDOW_DAYS) -> dict:
    """The statistics of the newest `window_days` DAYS listed in `rows` (a day is used when it is scored and not curtailed)."""
    window = list(rows)[-window_days:] if window_days > 0 else []
    used = [r for r in window if r.get("scored") and not r.get("curtailed")]
    out: dict = {"window_days": len(window), "n_scored": sum(1 for r in window if r.get("scored")),
                 "n_curtailed": sum(1 for r in window if r.get("scored") and r.get("curtailed")), "n_used": len(used),
                 "bias_kwh": None, "mae_kwh": None, "mape_pct": None, "median_ratio": None, "held_share": None,
                 "over_forecast_days": 0, "under_forecast_days": 0, "trend": None}
    if not used:
        return out
    errs = [float(r["error_kwh"]) for r in used]
    ratios = [float(r["ratio"]) for r in used]
    out.update(bias_kwh=_r(stats.mean(errs)), mae_kwh=_r(stats.mae(errs)),
               mape_pct=_r(100.0 * stats.mean([abs(float(r["error_kwh"])) / float(r["forecast_kwh"]) for r in used]), 1),
               median_ratio=_r(stats.median(ratios), 3), held_share=_r(sum(1 for r in used if r["held"]) / len(used), 3),
               over_forecast_days=sum(1 for r in used if not r["held"] and r["error_kwh"] < 0),
               under_forecast_days=sum(1 for r in used if not r["held"] and r["error_kwh"] > 0))
    newer, older = used[-TREND_DAYS:], used[-2 * TREND_DAYS:-TREND_DAYS]
    if len(newer) >= TREND_MIN_DAYS and len(older) >= TREND_MIN_DAYS:
        rn, ro = stats.median([float(r["ratio"]) for r in newer]), stats.median([float(r["ratio"]) for r in older])
        out["trend"] = {"recent_median_ratio": _r(rn, 3), "earlier_median_ratio": _r(ro, 3), "delta": _r(rn - ro, 3),
                        "recent_days": len(newer), "earlier_days": len(older)}
    return out


def dampening_state(summary: Mapping, model_ratio: Any = None, n_pairs: Any = None) -> dict:
    """The factor in use and how it relates to the scored ratio. `model_ratio` is PvModel.ratio (None when it has too few pairs)."""
    n_used = int(summary.get("n_used") or 0)
    med = summary.get("median_ratio")
    model = float(model_ratio) if _finite(model_ratio) and model_ratio >= 0 else None
    factor = None if model is None else _r(min(FACTOR_CAP, max(0.0, model)), 2)
    boost_withheld = model is not None and model > FACTOR_CAP
    if model is None:
        state = S_NO_MODEL
    elif n_used < RATIO_MIN_PAIRS or med is None:
        state = S_INSUFFICIENT
    elif med < NEAR_ONE[0]:
        state = S_OVER
    elif med > NEAR_ONE[1]:
        state = S_UNDER
    else:
        state = S_NEAR_ONE
    agree = None if (model is None or med is None) else abs(model - float(med)) <= AGREE_TOL
    return {"state": state, "primary_input": PRIMARY_INPUT, "factor_in_use": factor, "model_ratio": _r(model, 3),
            "model_pairs": int(n_pairs) if _finite(n_pairs) and n_pairs >= 0 else None, "scored_median_ratio": med,
            "model_matches_scored": agree, "boost_withheld": boost_withheld}


def season_check(shade_call: Any, summary: Mapping) -> dict:
    """The shade model's season call against the way the scored ratio is moving. A DIAGNOSTIC: it never changes any factor.

    LEAF_DROP_OR_CLEARING (more light than before) should show a rising ratio; NEW_SHADING a falling one; NO_CHANGE a flat one.
    No call, INSUFFICIENT_DATA or no trend is NOT_ASSESSED (never a pass)."""
    trend = summary.get("trend") if isinstance(summary, Mapping) else None
    delta = None if not isinstance(trend, Mapping) else trend.get("delta")
    call = shade_call if shade_call in SHADE_CALLS else None
    base = {"shade_call": call, "ratio_delta": delta, "changes_factor": False}
    if call is None or call == "INSUFFICIENT_DATA" or not _finite(delta):
        return {**base, "state": C_NOT_ASSESSED}
    if call == "LEAF_DROP_OR_CLEARING":
        ok = delta >= SEASON_TREND_TOL
    elif call == "NEW_SHADING":
        ok = delta <= -SEASON_TREND_TOL
    else:
        ok = abs(delta) <= SEASON_NO_CHANGE_TOL
    return {**base, "state": C_CONSISTENT if ok else C_INCONSISTENT}


def small_block(status: str, reason: str) -> dict:
    return {"schema": SCHEMA, "version": SOLAR_INPUT_VERSION, "read_only": True, "changes_nothing": True,
            "pv_skill_gate": PV_SKILL_GATE, "status": status, "reason": reason, "sources": []}


def build_block(forecasts_by_source: Mapping[str, Mapping[date, Any]], actuals: Mapping[date, Any], *, asof: date,
                model_ratios: Mapping[str, tuple] | None = None, curtailed: Any = frozenset(),
                shade_call: Any = None, window_days: int = WINDOW_DAYS, curtailment_known: bool = True) -> dict:
    """The diagnostics block for the days up to (not including) `asof` (today's actual is not final). `model_ratios` maps a source
    label to (PvModel.ratio, n_pairs). `curtailment_known` says whether `curtailed` is the caller's real knowledge (the default) or
    just empty because the caller's data cannot tell (the hourly recorder history carries no curtailment flag): the block repeats it
    as `curtailment_known`, so a reader knows a day on which the inverter held output back may be counted as an over-forecast.
    Never raises: any failure is a small ERROR block with a constant reason."""
    try:
        out = _build(forecasts_by_source, actuals, asof, model_ratios or {}, curtailed, shade_call, window_days)
        out["curtailment_known"] = curtailment_known is True
        return out
    except Exception:  # noqa: BLE001 - diagnostics must never fail; the class is not kept here (no sensor text can leak)
        return small_block("ERROR", "EXCEPTION")


def _build(fbs, actuals, asof, model_ratios, curtailed, shade_call, window_days) -> dict:
    if not isinstance(asof, date) or not isinstance(fbs, Mapping) or not isinstance(actuals, Mapping):
        return small_block("ERROR", "BAD_INPUT")
    if not fbs:
        return small_block("NO_DATA", "NO_FORECAST_SOURCE")
    days = [asof - timedelta(days=k) for k in range(window_days, 0, -1)]
    out_sources: list[dict] = []
    labels = sorted(str(k) for k in fbs)[:MAX_SOURCES]
    for label in labels:
        fc = fbs.get(label)
        if not isinstance(fc, Mapping):
            continue
        rows = score_days(fc, actuals, days=days, curtailed=curtailed)
        summ = summarise(rows, window_days=window_days)
        mr = model_ratios.get(label) if isinstance(model_ratios, Mapping) else None
        ratio, n_pairs = (mr[0], mr[1]) if isinstance(mr, (tuple, list)) and len(mr) == 2 else (None, None)
        damp = dampening_state(summ, ratio, n_pairs)
        out_sources.append({"source": label, "summary": summ, "dampening": damp, "season_check": season_check(shade_call, summ),
                            "days": rows[-MAX_ROWS_PER_SOURCE:]})
    if not out_sources:
        return small_block("NO_DATA", "NO_FORECAST_SOURCE")
    block = {"schema": SCHEMA, "version": SOLAR_INPUT_VERSION, "read_only": True, "changes_nothing": True,
             "pv_skill_gate": PV_SKILL_GATE, "status": "OK", "reason": None, "asof": asof.isoformat(),
             "primary_input": PRIMARY_INPUT, "sources": out_sources, "truncated": False}
    return _fit(block)


def _size(d: Mapping) -> int:
    import json
    return len(json.dumps(d, separators=(",", ":"), sort_keys=True).encode("utf-8"))


def _fit(block: dict) -> dict:
    """Bounded: the oldest day rows are dropped (the summaries keep their numbers) until the block fits MAX_BYTES."""
    while _size(block) > MAX_BYTES:
        longest = max(block["sources"], key=lambda s: len(s["days"]))
        if not longest["days"]:
            return small_block("ERROR", "SIZE_BOUND")
        longest["days"] = longest["days"][1:]
        block["truncated"] = True
    return block


def render_text(block: Mapping) -> str:
    """A compact terminal report of a block (also of one read back from a diagnostics download)."""
    if not isinstance(block, Mapping) or block.get("schema") != SCHEMA:
        return "not a solar input block"
    lines = [f"Solar input ({block.get('status')}); PV skill gate {block.get('pv_skill_gate')}; nothing is changed by this block"]
    if block.get("curtailment_known") is False:
        lines.append("  curtailment is NOT known here: a day the inverter held output back may read as an over-forecast")
    if block.get("status") != "OK":
        lines.append(f"  reason: {block.get('reason')}")
        return "\n".join(lines)
    lines.append(f"  primary input: {block.get('primary_input')}; days up to {block.get('asof')}")
    for s in block.get("sources", []):
        sm, dp, sc = s["summary"], s["dampening"], s["season_check"]
        lines.append(f"  {s['source']}: used {sm['n_used']}/{sm['window_days']} days (curtailed {sm['n_curtailed']}), median ratio "
                     f"{sm['median_ratio']}, bias {sm['bias_kwh']} kWh, MAE {sm['mae_kwh']} kWh, held {sm['held_share']}")
        lines.append(f"    factor in use {dp['factor_in_use']} ({dp['state']}); model ratio {dp['model_ratio']}; "
                     f"season check {sc['state']} (shade call {sc['shade_call']}, ratio delta {sc['ratio_delta']})")
    return "\n".join(lines)
