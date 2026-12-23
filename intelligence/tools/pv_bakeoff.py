#!/usr/bin/env python3
"""Offline PV forecast bake-off: which correction method predicts a day's solar energy best?  (read-only, standard library only)

    python intelligence/tools/pv_bakeoff.py days.json [--holdout-after 2026-11-13] [--lag-days 0|1] [--source NAME ...] [--json-out report.json]
    python intelligence/tools/pv_bakeoff.py -            (read the day table from standard input)

It compares, day by day and for each weather-forecast source, these ways of predicting one day's total solar energy (kWh):

  raw              the source's own forecast, as issued
  ratio7           the forecast times the median "actual / forecast" of the last 7 usable days (what the engine does today;
                   ratios clipped to 0.10 .. 3.0; fewer than 5 usable pairs: no prediction)
  ratio7_nofloor   the same without the lower clip (tests the 0.10 floor: a day that gave 3.6 of 37.5 kWh is a ratio of 0.096)
  ratio7_floor25   the same with a lower clip of 0.25
  ratio_split      like ratio7, but a bright forecast day uses only the ratios of earlier bright forecast days and a dull one only
                   those of dull days (shade removes direct sun, not diffuse light, so one ratio can fit badly); with fewer than 3
                   days of the same kind it falls back to the single ratio
  recent_avg       a plain mean of the last 7 days with a measured total (fewer than 5: no prediction). It is NOT the estimate the
                   skill gate publishes (a robust weighted average over up to 30 days, intelligence/pv.py), so a win for recent_avg
                   is no evidence for that value
  shrunk25/50/75   ratio7 pulled toward recent_avg:  w x ratio7 + (1 - w) x recent_avg  for w = 0.25, 0.5, 0.75

THE RULES THAT KEEP THE COMPARISON HONEST
  * Every prediction for a day D is made from the forecast of day D and from data of days BEFORE D only. A method is handed
    nothing else (no later day, not even D's own measured total), and the test suite tampers with D and later days to prove it.
  * Days after --holdout-after (default 13 Nov 2026) are UNSEEN: nothing is chosen on them. The method is chosen on the earlier
    days alone (lowest mean absolute error among the scored days up to the cut-off, a tie goes to the earlier name in the list
    above); the report then shows how that choice did on the unseen days. The method with the lowest error on the unseen days is
    printed for information only and is never the selection. (A prediction for an unseen day may use the measured totals of earlier
    unseen days: that is what the live engine would know at the time. It never uses its own day.)
  * WHEN the forecast is made. With the default --lag-days 0 a prediction for day D may use the complete total of day D-1: that is
    a forecast for tomorrow made after midnight. A forecast for tomorrow made by day or in the evening does not have that total yet
    (the engine counts the current day only once 90 percent of its hours exist), so --lag-days 1 drops the day before the target as
    well. The two settings treat every method alike, but only the default 0 flatters the methods that lean on the latest days
    (recent_avg most) when the forecast is really made by day or in the evening: lag 1 is the setting that matches such a forecast.
    Run the real export both ways before anyone chooses a method.
  * Methods are scored on the same days: a day counts only when EVERY method could make a prediction, the source has a forecast for
    it, its measured total exists and it is not flagged as curtailed.
  * A day flagged "curtailed": true (the inverter was held back, so the measured total understates the sun) is dropped completely:
    it is neither scored nor used to train another day.

INPUT (JSON)  {"schema": "pv_bakeoff_days_v1", "days": [{"date": "2026-11-12", "actual_kwh": 3.6,
              "forecasts": {"source_a": 37.5, "source_b": null}, "curtailed": false}, ...]}
`actual_kwh` and a forecast may be null (missing); `curtailed` is optional. Unknown keys, duplicate dates, a negative or non-numeric
value and more than MAX_DAYS days or MAX_SOURCES sources are refused (exit 2). Only synthetic tables are kept in the repository; the
real run uses an export kept offline (`table_from_history` builds the table from an exported History).

It never touches Home Assistant or any network, and it never writes anything unless --json-out is given. Exit 0 on success, 2 on a
bad input or arguments. It only reports: it changes no setting and switches nothing on.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Mapping

SCHEMA = "pv_bakeoff_days_v1"
MAX_DAYS = 1100                 # about three years of days (the run time grows with its square): a larger table is refused, never cut
MAX_SOURCES = 8
HOLDOUT_AFTER_DEFAULT = date(2026, 11, 13)

WINDOW_DAYS = 7                 # the most recent usable days a method looks at
LOOKBACK_DAYS = 14              # ... searched for within this many calendar days before the target day
MIN_DAYS = 5                    # fewer usable days than this: the method makes no prediction
MIN_FORECAST_KWH = 1.0          # a pair whose forecast is below this is noise and is not used for a ratio
RATIO_CLIP = (0.10, 3.0)        # the engine's clip (intelligence/pv.py RATIO_CLIP)
FLOOR_ALT = 0.25
SPLIT_MIN_CLASS_PAIRS = 3
SHRINK_WEIGHTS = (0.25, 0.5, 0.75)
CURRENT_METHOD = "ratio7"       # what the engine does today; the others are compared with it
MIN_TRAIN_SCORED = 8            # fewer scored days up to the cut-off: nothing is chosen
MIN_HOLDOUT_SCORED = 5          # fewer scored unseen days: the choice is reported but not confirmed
CONFIRM_DAYS = 20               # fewer unseen days than this: the verdict says the sample is small
CLEAR_MARGIN = 0.9              # "clearly better" = an error at most this fraction of the current method's
LAG_CHOICES = (0, 1)            # whole days before the target day that a prediction may NOT use (see WHEN the forecast is made)


@dataclass(frozen=True)
class Day:
    date: date
    actual: float | None                      # measured total kWh, None when missing
    forecasts: Mapping[str, float | None]     # source name -> forecast kWh issued for this day, None when missing
    curtailed: bool = False


@dataclass(frozen=True)
class Ctx:
    """Everything a method may see for one prediction: the target date, the source, that source's forecast for the target day and
    the usable days STRICTLY BEFORE the target day (oldest first, curtailed days already removed)."""
    target: date
    source: str
    raw: float
    past: tuple[Day, ...]


# ----------------------------------------------------------------------------------------------------------------------
# input
def _num(x: object, what: str, allow_none: bool = True) -> float | None:
    if x is None:
        if allow_none:
            return None
        raise ValueError(f"{what} is missing")
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0:
        raise ValueError(f"{what} must be a finite number of kWh, zero or more (got {x!r})")
    return float(x)


def parse_days(obj: object) -> list[Day]:
    """Validate a decoded table and return its days sorted by date. Strict: anything unexpected raises ValueError."""
    if not isinstance(obj, dict) or set(obj) != {"schema", "days"} or obj["schema"] != SCHEMA:
        raise ValueError(f"the table must be an object with exactly the keys schema ({SCHEMA}) and days")
    rows = obj["days"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("days must be a non-empty list")
    if len(rows) > MAX_DAYS:
        raise ValueError(f"more than {MAX_DAYS} days")
    out: list[Day] = []
    seen: set[date] = set()
    sources: set[str] = set()
    for i, r in enumerate(rows):
        if not isinstance(r, dict) or not {"date", "actual_kwh", "forecasts"} <= set(r) or set(r) - {"date", "actual_kwh", "forecasts", "curtailed"}:
            raise ValueError(f"day {i}: needs date, actual_kwh and forecasts (and optionally curtailed), nothing else")
        try:
            d = date.fromisoformat(r["date"]) if isinstance(r["date"], str) else None
        except ValueError:
            d = None
        if d is None:
            raise ValueError(f"day {i}: date must be an ISO date such as 2026-11-12")
        if d in seen:
            raise ValueError(f"day {i}: the date {d.isoformat()} appears twice")
        seen.add(d)
        fc = r["forecasts"]
        if not isinstance(fc, dict):
            raise ValueError(f"day {i}: forecasts must be an object of source name -> kWh")
        for name in fc:
            if not isinstance(name, str) or not name:
                raise ValueError(f"day {i}: a forecast source name must be a non-empty text")
            sources.add(name)
        if len(sources) > MAX_SOURCES:
            raise ValueError(f"more than {MAX_SOURCES} forecast sources")
        cur = r.get("curtailed", False)
        if not isinstance(cur, bool):
            raise ValueError(f"day {i}: curtailed must be true or false")
        out.append(Day(d, _num(r["actual_kwh"], f"day {i} actual_kwh"),
                       {k: _num(v, f"day {i} forecast {k}") for k, v in fc.items()}, cur))
    out.sort(key=lambda d: d.date)
    return out


def load_days(path: str) -> list[Day]:
    """Read the table from a file, or from standard input when `path` is '-'."""
    text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    try:
        obj = json.loads(text)
    except ValueError as exc:
        raise ValueError(f"the table is not valid JSON ({exc})") from exc
    return parse_days(obj)


def table_from_history(history: object, cfg: object, forecasts: Mapping[str, Mapping[date, float]],
                       first: date, last: date, curtailed: set[date] | None = None) -> dict:
    """Build the input table from an exported History (intelligence.history.History), a SiteConfig and the issue-time forecast series
    {source: {date: kWh}}: one row per day first..last with the measured day total of intelligence.pv.actual_pv_kwh. A day with
    no complete measured day gets actual_kwh null. For the offline run on real exports; the repository only exercises it on
    synthetic histories."""
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from intelligence.pv import actual_pv_kwh                  # noqa: E402

    if (last - first).days + 1 > MAX_DAYS or last < first:
        raise ValueError("the day range is empty or longer than MAX_DAYS")
    rows = []
    d = first
    while d <= last:
        a = actual_pv_kwh(history, d, cfg.tz)                 # type: ignore[attr-defined]
        rows.append({"date": d.isoformat(), "actual_kwh": a,
                     "forecasts": {s: tab.get(d) for s, tab in forecasts.items()},
                     "curtailed": bool(curtailed and d in curtailed)})
        d += timedelta(days=1)
    return {"schema": SCHEMA, "days": rows}


# ----------------------------------------------------------------------------------------------------------------------
# methods: each takes a Ctx and returns a prediction in kWh, or None when it cannot make one
def _pairs(ctx: Ctx) -> list[tuple[date, float, float]]:
    """The last WINDOW_DAYS usable (forecast, measured) pairs within LOOKBACK_DAYS before the target day, oldest first."""
    lo = ctx.target - timedelta(days=LOOKBACK_DAYS)
    out = []
    for d in ctx.past:
        f = d.forecasts.get(ctx.source)
        if lo <= d.date < ctx.target and d.actual is not None and f is not None and f >= MIN_FORECAST_KWH:
            out.append((d.date, f, d.actual))
    return out[-WINDOW_DAYS:]


def _clipped(f: float, a: float, lo: float) -> float:
    return max(lo, min(RATIO_CLIP[1], a / f))


def _ratio(ctx: Ctx, lo: float) -> float | None:
    pairs = _pairs(ctx)
    if len(pairs) < MIN_DAYS:
        return None
    return statistics.median(_clipped(f, a, lo) for _d, f, a in pairs)


def m_raw(ctx: Ctx) -> float | None:
    return ctx.raw


def m_ratio7(ctx: Ctx) -> float | None:
    r = _ratio(ctx, RATIO_CLIP[0])
    return None if r is None else ctx.raw * r


def m_ratio7_nofloor(ctx: Ctx) -> float | None:
    r = _ratio(ctx, 0.0)
    return None if r is None else ctx.raw * r


def m_ratio7_floor25(ctx: Ctx) -> float | None:
    r = _ratio(ctx, FLOOR_ALT)
    return None if r is None else ctx.raw * r


def m_ratio_split(ctx: Ctx) -> float | None:
    pairs = _pairs(ctx)
    if len(pairs) < MIN_DAYS:
        return None
    cut = statistics.median(f for _d, f, _a in pairs)          # bright = at or above the window's median forecast
    bright = ctx.raw >= cut
    same = [_clipped(f, a, RATIO_CLIP[0]) for _d, f, a in pairs if (f >= cut) == bright]
    if len(same) < SPLIT_MIN_CLASS_PAIRS:
        same = [_clipped(f, a, RATIO_CLIP[0]) for _d, f, a in pairs]
    return ctx.raw * statistics.median(same)


def m_recent_avg(ctx: Ctx) -> float | None:
    lo = ctx.target - timedelta(days=LOOKBACK_DAYS)
    acts = [d.actual for d in ctx.past if lo <= d.date < ctx.target and d.actual is not None]
    if len(acts) < MIN_DAYS:
        return None
    return statistics.fmean(acts[-WINDOW_DAYS:])


def _shrunk(w: float) -> Callable[[Ctx], float | None]:
    def method(ctx: Ctx) -> float | None:
        a, b = m_ratio7(ctx), m_recent_avg(ctx)
        return None if a is None or b is None else w * a + (1.0 - w) * b
    return method


METHODS: dict[str, Callable[[Ctx], float | None]] = {
    "raw": m_raw,
    "ratio7": m_ratio7,
    "ratio7_nofloor": m_ratio7_nofloor,
    "ratio7_floor25": m_ratio7_floor25,
    "ratio_split": m_ratio_split,
    "recent_avg": m_recent_avg,
    **{f"shrunk{round(w * 100)}": _shrunk(w) for w in SHRINK_WEIGHTS},
}


# ----------------------------------------------------------------------------------------------------------------------
# the walk-forward comparison
def _segment_stats(errs: list[float], signed: list[float]) -> dict:
    n = len(errs)
    if n == 0:
        return {"n": 0, "mae": None, "bias": None, "rmse": None, "max_abs": None}
    return {"n": n, "mae": sum(errs) / n, "bias": sum(signed) / n, "rmse": math.sqrt(sum(e * e for e in errs) / n), "max_abs": max(errs)}


def run_bakeoff(days: list[Day], holdout_after: date = HOLDOUT_AFTER_DEFAULT, sources: list[str] | None = None,
                methods: Mapping[str, Callable[[Ctx], float | None]] | None = None, lag_days: int = 0) -> dict:
    """The whole comparison as one JSON-able dict (see the module docstring). `days` must come from parse_days (sorted, unique).
    `lag_days` 0 lets a prediction use every earlier day, 1 also drops the day before the target (a forecast made before that day is complete)."""
    if not isinstance(lag_days, int) or isinstance(lag_days, bool) or lag_days not in LAG_CHOICES:
        raise ValueError(f"lag_days must be one of {LAG_CHOICES}, got {lag_days!r}")
    methods = dict(METHODS if methods is None else methods)
    if not methods:
        raise ValueError("no methods to compare")
    if len(days) > MAX_DAYS:
        raise ValueError(f"more than {MAX_DAYS} days")
    if any(a.date >= b.date for a, b in zip(days, days[1:])):      # the "strictly before" slice below relies on this order
        raise ValueError("days must be sorted by date with no duplicate date (use parse_days)")
    names = sorted({s for d in days for s in d.forecasts})
    if sources:
        unknown = [s for s in sources if s not in names]
        if unknown:
            raise ValueError(f"unknown forecast source(s): {', '.join(unknown)}")
        names = [s for s in names if s in set(sources)]
    usable = [d for d in days if not d.curtailed]
    report: dict = {"schema": "pv_bakeoff_report_v1", "holdout_after": holdout_after.isoformat(), "methods": list(methods),
                    "current_method": CURRENT_METHOD, "lag_days": lag_days, "days_in_table": len(days), "curtailed_dropped": len(days) - len(usable),
                    "first_day": days[0].date.isoformat() if days else None, "last_day": days[-1].date.isoformat() if days else None,
                    "sources": {}}
    for src in names:
        rows = []
        for i, d in enumerate(usable):
            raw = d.forecasts.get(src)
            if d.actual is None or raw is None:
                continue
            # strictly before the target day, and with lag_days 1 not the day before it either; nothing else
            ctx = Ctx(d.date, src, raw, tuple(x for x in usable[:i] if (d.date - x.date).days > lag_days))
            preds = {}
            for name, fn in methods.items():
                p = fn(ctx)
                if p is not None and (isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or p < 0):
                    raise ValueError(f"method {name} returned {p!r} for {d.date.isoformat()}")
                preds[name] = None if p is None else float(p)
            if any(p is None for p in preds.values()):
                continue                                         # scored only where every method could answer
            rows.append({"date": d.date.isoformat(), "segment": "holdout" if d.date > holdout_after else "train",
                         "actual": d.actual, "raw": raw, "pred": preds,
                         "abs_err": {n: abs(p - d.actual) for n, p in preds.items()}})
        seg: dict = {}
        for segment in ("train", "holdout"):
            sel = [r for r in rows if r["segment"] == segment]
            seg[segment] = {n: _segment_stats([r["abs_err"][n] for r in sel], [r["pred"][n] - r["actual"] for r in sel]) for n in methods}
            seg[segment]["_days"] = len(sel)
        entry = {"scored_days": len(rows), "segments": seg, "rows": rows}
        entry["wins_vs_current"] = {
            segment: {n: sum(1 for r in rows if r["segment"] == segment and r["abs_err"][n] < r["abs_err"][CURRENT_METHOD])
                      for n in methods if n != CURRENT_METHOD} if CURRENT_METHOD in methods else {}
            for segment in ("train", "holdout")}
        entry.update(_verdict(seg, list(methods)))
        report["sources"][src] = entry
    return report


def _verdict(seg: dict, methods: list[str]) -> dict:
    """Choose on the days up to the cut-off only; then report how the choice did on the unseen days."""
    n_tr, n_ho = seg["train"]["_days"], seg["holdout"]["_days"]
    out: dict = {"chosen_on_training": None, "chosen_holdout_mae": None, "best_on_holdout_info_only": None, "confirmed": False,
                 "clearly_better_than_current": False}
    if n_tr >= MIN_TRAIN_SCORED:
        chosen = min(methods, key=lambda n: (seg["train"][n]["mae"], methods.index(n)))
        out["chosen_on_training"] = chosen
        if n_ho >= 1:
            out["chosen_holdout_mae"] = seg["holdout"][chosen]["mae"]
    if n_ho >= 1:
        out["best_on_holdout_info_only"] = min(methods, key=lambda n: (seg["holdout"][n]["mae"], methods.index(n)))
    ch = out["chosen_on_training"]
    if ch is not None and n_ho >= MIN_HOLDOUT_SCORED and CURRENT_METHOD in methods:
        mine, cur = seg["holdout"][ch]["mae"], seg["holdout"][CURRENT_METHOD]["mae"]
        out["confirmed"] = ch == CURRENT_METHOD or mine <= cur
        out["clearly_better_than_current"] = ch != CURRENT_METHOD and mine <= CLEAR_MARGIN * cur
    if ch is None:
        text = f"Only {n_tr} scored day(s) up to the cut-off (at least {MIN_TRAIN_SCORED} needed): no method is chosen."
    elif n_ho < MIN_HOLDOUT_SCORED:
        text = (f"Chosen on the earlier days: {ch}. Only {n_ho} unseen day(s) are scored (at least {MIN_HOLDOUT_SCORED} needed), "
                f"so the choice is not confirmed.")
    else:
        mine = seg["holdout"][ch]["mae"]
        cur = seg["holdout"].get(CURRENT_METHOD, {}).get("mae")
        raw = seg["holdout"].get("raw", {}).get("mae")
        text = f"Chosen on the earlier days: {ch}. On the {n_ho} unseen days its average miss was {mine:.2f} kWh"
        others = []
        if cur is not None and ch != CURRENT_METHOD:
            others.append(f"the present method {CURRENT_METHOD}: {cur:.2f} kWh")
        if raw is not None and ch != "raw":
            others.append(f"the raw forecast: {raw:.2f} kWh")
        text += (" (for comparison, " + "; ".join(others) + ")") if others else ""
        text += ". "
        if ch == CURRENT_METHOD:
            text += "The present method was itself the best choice."
        elif out["clearly_better_than_current"]:
            text += "That is clearly better than the present method."
        elif out["confirmed"]:
            text += "That is no worse than the present method, but not clearly better."
        else:
            text += "That is WORSE than the present method on the unseen days: do not switch."
        if n_ho < CONFIRM_DAYS:
            text += f" Only {n_ho} unseen days: treat this as a hint, not proof."
    out["verdict"] = text
    return out


# ----------------------------------------------------------------------------------------------------------------------
def render_text(report: dict) -> str:
    """The report in plain words and fixed-width tables."""
    lines = [f"PV forecast bake-off: {report['first_day']} to {report['last_day']}, {report['days_in_table']} days "
             f"({report['curtailed_dropped']} flagged curtailed and dropped); days after {report['holdout_after']} are unseen.",
             ("Each prediction may use the complete total of the day before (a forecast made after midnight)." if report["lag_days"] == 0 else
              "Each prediction leaves out the day before the target (a forecast made before that day is complete).")]
    for src, e in report["sources"].items():
        lines += ["", f"Source {src}: {e['scored_days']} scored day(s)", e["verdict"],
                  "  (mean miss, rmse and worst are in kWh per day; bias above zero means the method predicted too much)"]
        for segment, label in (("train", "up to the cut-off (used to choose)"), ("holdout", "unseen days (never used to choose)")):
            s = e["segments"][segment]
            lines.append(f"  {label}: {s['_days']} day(s)")
            if s["_days"]:
                lines.append(f"    {'method':<16}{'mean miss':>10}{'bias':>9}{'rmse':>9}{'worst':>9}")
                for n in report["methods"]:
                    m = s[n]
                    lines.append(f"    {n:<16}{m['mae']:>10.2f}{m['bias']:>+9.2f}{m['rmse']:>9.2f}{m['max_abs']:>9.2f}")
        if e["best_on_holdout_info_only"]:
            lines.append(f"  (lowest miss on the unseen days, for information only: {e['best_on_holdout_info_only']})")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Offline PV forecast bake-off on a table of days (no network, read-only).")
    ap.add_argument("days", help="the day table (JSON file), or - for standard input")
    ap.add_argument("--holdout-after", default=HOLDOUT_AFTER_DEFAULT.isoformat(), help="last day that may be used to choose (default 2026-11-13)")
    ap.add_argument("--lag-days", type=int, choices=LAG_CHOICES, default=0,
                    help="0 (default): a prediction may use the complete total of the day before; 1: it may not (default 0)")
    ap.add_argument("--source", action="append", help="limit to this forecast source (repeatable)")
    ap.add_argument("--json-out", help="also write the full report (JSON) to this path")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:                      # --help exits 0, a bad option 2
        return 0 if exc.code == 0 else 2
    try:
        cut = date.fromisoformat(args.holdout_after)
        report = run_bakeoff(load_days(args.days), cut, args.source, lag_days=args.lag_days)
    except (ValueError, OSError) as exc:
        print(f"pv_bakeoff: {exc}", file=sys.stderr)
        return 2
    print(render_text(report))
    if args.json_out:
        try:
            with open(args.json_out, "w", encoding="utf-8", newline="\n") as h:
                json.dump(report, h, indent=1, sort_keys=True)
                h.write("\n")
        except OSError as exc:
            print(f"pv_bakeoff: cannot write the report: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
