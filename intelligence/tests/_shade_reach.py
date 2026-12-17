"""The reachability study engine (helpers for test_intel_shade_reachability.py): runs the SHIPPED shade_report / shade functions on the long synthetic
history of _shade_climate, decision day by decision day, and tabulates which criteria block HIGH and why. Seeded, offline, no library code changed.

Speed without changing a result: `AtlasMemo` memoises learn_atlas for the full-length series only (a pure function of array, as-of time and config) and shares one
sun-position cache; the suite asserts that a full unpatched assess() gives byte-identical evidence on sampled decision days."""

from __future__ import annotations

import inspect
import json
import sys
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import _shade_climate as C  # noqa: E402
from intelligence import shade as S  # noqa: E402
from intelligence import stats  # noqa: E402
from intelligence.timeutil import day_bounds, zone  # noqa: E402
import shade_report as R  # noqa: E402

CFG = S.ShadeConfig.for_interval(3600)
TZ_OBJ = zone(C.TZ)
GOOD = dict(forecast_age_h=6.0, sources_kwh=[12.0, 13.0], rain_or_heavy_cloud=False)      # the decision-day inputs a HIGH needs, set GOOD as the other suites do
REQ_DAY, REQ_MORNING = 9.0, 3.0                                                            # the go-policy requirement of the other suites (documented parameter)
BT_WINDOW_DAYS = 182                                                                       # the CLI is given the last 26 weeks of recorded forecasts
SIGMAS = (0.10, 0.15, 0.25)
SHIPPED_ORDER = ["validated_days", "enough_uncurtailed_days", "forecast_bias", "p10_bound_day", "p10_bound_morning", "median_daily_error", "shade_adds_value",
                 "zero_false_go", "fresh_forecast", "sources_agree", "no_rain_or_heavy_cloud", "atlas_coverage", "no_leaf_season_shift"]


class AtlasMemo:
    """Context manager: learn_atlas on a registered full-length series is computed once per (array, as-of, config)."""

    def __init__(self, series: dict[str, list]):
        self.ids = {id(v): n for n, v in series.items()}
        self.sun: dict = {}
        self.store: dict = {}
        self.hits = self.misses = 0
        self._orig = None

    def __enter__(self):
        self._orig = S.learn_atlas
        memo, orig = self, self._orig

        def learn(samples, arr, lat, lon, asof_ts, cfg=S.ShadeConfig(), sun_cache=None):
            n = memo.ids.get(id(samples))
            if n is None:
                return orig(samples, arr, lat, lon, asof_ts, cfg, sun_cache)
            key = (n, arr, asof_ts, cfg)
            if key in memo.store:
                memo.hits += 1
                return memo.store[key]
            memo.misses += 1
            memo.store[key] = orig(samples, arr, lat, lon, asof_ts, cfg, memo.sun)
            return memo.store[key]
        S.learn_atlas = learn
        return self

    def __exit__(self, *exc):
        S.learn_atlas = self._orig
        return False


@contextmanager
def no_memo():
    yield


@contextmanager
def legacy_detectors():
    """Run the shipped assess() / season code with the SUPERSEDED season detectors (shade._legacy_detect_*, the midpoint-keyed cell detectors that the redesign replaced): the
    reference runs of the study use it so that the documented old numbers stay reproducible. The shipped functions are restored on exit."""
    orig = S.detect_season_shift, S.detect_season_change_paired
    S.detect_season_shift, S.detect_season_change_paired = S._legacy_detect_season_shift, S._legacy_detect_season_change_paired
    try:
        yield
    finally:
        S.detect_season_shift, S.detect_season_change_paired = orig


def asof_of(day: date) -> int:
    return int(day_bounds(day, TZ_OBJ)[0].timestamp())


def forecast_objs(sources: dict[date, dict[str, float]], lo: date | None = None, hi: date | None = None) -> dict[date, R.DayForecast]:
    return {d: R.DayForecast(d, dict(s)) for d, s in sources.items() if (lo is None or d >= lo) and (hi is None or d <= hi)}


def decision_days(first: date, last: date, every: int) -> list[date]:
    """Every `every` days from `first` to `last`; hard-bounded: a step under 1 day or more than 5000 days raises (no unbounded loop)."""
    if every < 1:
        raise ValueError("decision_days: step must be at least 1 day")
    out, d = [], first
    while d <= last:
        if len(out) >= 5000:
            raise ValueError("decision_days: more than 5000 days")
        out.append(d)
        d += timedelta(days=every)
    return out


def assess_day(site: dict, sources: dict, day: date, *, window_days: int = BT_WINDOW_DAYS, thresholds=None, req=(REQ_DAY, REQ_MORNING), relearn_days: int = 7) -> dict:
    """What the CLI does on `day`: the forecasts recorded in the last `window_days` days (ending the day before), the whole history as samples, assess()
    with the GOOD decision-day inputs. `thresholds` is only ever passed by the candidate evaluations; the shipped runs pass None."""
    fc = forecast_objs(sources, day - timedelta(days=window_days), day - timedelta(days=1))
    kw = dict(decision_day=day, required_kwh=req[0], required_morning_kwh=req[1], relearn_days=relearn_days, curtailment_configured=True, **GOOD)
    if thresholds is not None:
        kw["thresholds"] = thresholds
    return R.assess(site["samples"], site["arrays"], fc, C.LAT, C.LON, C.TZ, CFG, **kw)


def summarise(res: dict) -> dict:
    """The compact record of one decision day: classification, blocking criteria split into failed / not proven, paired and block verdicts and cell counts."""
    ev = res["evidence"]
    cs = ev["criteria"]["no_leaf_season_shift"]
    return {"class": ev["classification"], "blocking": list(ev["blocking"]), "failed": list(ev["failed"]), "not_proven": list(ev["not_proven"]),
            "status": {k: c["status"] for k, c in ev["criteria"].items()},
            "paired": {n: {"verdict": v.get("verdict"), "n_common": v.get("n_common_cells")} for n, v in cs["paired"].items()},
            "block": dict(cs["value"]), "n_days": res["backtest"]["n_days"],
            "median_err": ev["criteria"]["median_daily_error"]["value"], "p10_day": ev["criteria"]["p10_bound_day"]["value"],
            "n_go": (res["backtest"].get("policy") or {}).get("shade", {}).get("n_go"), "problems": list(cs.get("problems", []))}


def season_day(site: dict, day: date, *, lookback: int = 42, window: int = 21, cache: dict | None = None, blocks: bool = True) -> dict:
    """The season inputs alone (no backtest), per array, with the given paired windows (the shipped 21 / 42 unless a candidate says otherwise): the paired verdict, the
    common and shaded cell counts, the block detector verdict (lookback season_lookback_days + 14, as assess() does) and its sample count per block. Returns
    {'rec': {array: {...}}, 'sv': {array: block verdict}, 'ps': {array: paired result}} where sv / ps are exactly what confidence_evidence takes."""
    cache = cache if cache is not None else {}
    asof = asof_of(day)
    cfg = site.get("cfg", CFG)
    rec, sv, ps = {}, {}, {}
    for n, arr in site["arrays"].items():
        smp = site["samples"][n]
        p = S.detect_season_change_paired(smp, arr, C.LAT, C.LON, asof, cfg, lookback_days=lookback, window_days=window, sun_cache=cache)
        r = {"paired": p["verdict"], "n_common": p["n_common_cells"], "n_shaded": p["n_shaded_common_cells"], "median_diff": p.get("median_diff"),
             "share_up": p.get("share_up"), "share_down": p.get("share_down"), "block": None, "block_n": []}
        if blocks:
            b = S.detect_season_shift(smp, arr, C.LAT, C.LON, asof, cfg, lookback_days=int(R.PROPOSED["season_lookback_days"]) + 14, sun_cache=cache)
            r["block"], r["block_n"] = b["verdict"], [x["n"] for x in b["blocks"]]
            sv[n] = b["verdict"]
        ps[n] = p
        rec[n] = r
    return {"rec": rec, "sv": sv, "ps": ps}


def season_status(sv: dict, ps: dict) -> dict:
    """The season criterion's status for these inputs, from the shipped confidence_evidence (the other criteria of that call are ignored)."""
    c = R.confidence_evidence({}, season_verdicts=sv or None, paired_season=ps or None)["criteria"]["no_leaf_season_shift"]
    return {"status": c["status"], "problems": list(c["problems"])}


def leaf_change(site: dict, day: date, span: int = 42) -> float:
    """Planted truth: change of the canopy leaf share over the `span` days before `day` (negative = leaf fall, positive = leaf-out)."""
    lf = site["leaf"]
    d1, d0 = day - timedelta(days=1), day - timedelta(days=1 + span)
    return lf[d1] - lf[d0] if d1 in lf and d0 in lf else 0.0


def in_transition(site: dict, day: date) -> bool:
    """Planted truth: the canopy is mid-change on the day before `day` (leaf share strictly between 0.1 and 0.9): a leaf-out or a leaf fall is under way."""
    v = site["leaf"].get(day - timedelta(days=1))
    return v is not None and 0.1 < v < 0.9


PLANTED_CHANGE = 0.5            # a planted change day: the canopy leaf share moved by at least this much (half the range) over the 42-day lookback


# ----------------------------------------------------------------- EXPERIMENTAL: windowing by clear-day count (a candidate, never shipped)
CLEAR_DAY_FACTOR = 0.9           # EXPERIMENTAL: a clear day scores at least this share of the 95th percentile of the day scores of the previous 365 days
CLEAR_DAY_K = 5                  # EXPERIMENTAL: each paired window must hold at least this many clear days (on every array)
EXPERIMENTAL_WINDOWS = (21, 28, 35, 42, 56, 63, 84)


def day_scores(samples, arr, cache: dict, cfg: S.ShadeConfig | None = None) -> dict[int, float]:
    """UTC epoch day -> 90th percentile of measured / clear-sky over the day's usable samples (the score _clearest_days ranks days by)."""
    cfg = cfg or CFG
    min_clear = cfg.min_clear_w_per_kwp * arr.kwp
    by_day: dict[int, list[float]] = {}
    for smp in samples:
        if S.is_curtailed(smp) or smp[1] is None:
            continue
        g = S._geometry(smp[0], arr, C.LAT, C.LON, cfg, cache)
        if g is None or g[2] < min_clear:
            continue
        by_day.setdefault(int(smp[0] // 86400), []).append(min(cfg.ratio_cap, smp[1] / g[2]))
    return {d: stats.quantile(v, 0.90) for d, v in by_day.items() if len(v) >= 3}


def clear_days_in(scores: dict[int, float], lo_day: int, hi_day: int, ref: float) -> int:
    return sum(1 for d, v in scores.items() if lo_day <= d < hi_day and v >= CLEAR_DAY_FACTOR * ref)


def experimental_window(site: dict, day: date, scores: dict[str, dict[int, float]], k: int = CLEAR_DAY_K) -> int | None:
    """EXPERIMENTAL candidate: the shortest paired window (days, from EXPERIMENTAL_WINDOWS) whose early and late halves each hold at least `k` clear days on EVERY array;
    the longest window when none does; None when there is too little history to define 'clear' (fewer than 60 scored days in the previous 365)."""
    d_end = asof_of(day) // 86400
    chosen = None
    for w in EXPERIMENTAL_WINDOWS:
        ok = True
        for n in site["arrays"]:
            prev = [v for d, v in scores[n].items() if d_end - 365 <= d < d_end]
            if len(prev) < 60:
                return None
            ref = stats.quantile(prev, 0.95)
            if clear_days_in(scores[n], d_end - w, d_end, ref) < k or clear_days_in(scores[n], d_end - 2 * w, d_end - w, ref) < k:
                ok = False
                break
        if ok:
            chosen = w
            break
    return chosen if chosen is not None else EXPERIMENTAL_WINDOWS[-1]


# ----------------------------------------------------------------- EXPERIMENTAL: an absolute-shift block detector (a candidate, never shipped)
BLOCK_DAYS, PRIOR_DAYS, BLOCK_MIN_N = 7, 28, 8     # the shipped hourly values inside detect_season_shift (the suite checks the helper reproduces it exactly)


def block_shifts(samples, arr, asof: int, cache: dict, *, lookback: int = 35, absolute: bool = False) -> list:
    """Per-block shift of detect_season_shift, recomputed with the SAME blocks, prior atlases and shaded-cell rule. Relative mode (the shipped one):
    p90(measured / scale / predicted) - 1. EXPERIMENTAL absolute mode: p90(measured / scale - predicted). None where a block has fewer than BLOCK_MIN_N samples."""
    cfg = CFG
    flat = S.ShadeConfig(**{**cfg.__dict__, "half_life_days": 1e9, "season_weight": 0.0, "pool_radius": max(cfg.pool_radius, 1)})
    min_clear = cfg.min_clear_w_per_kwp * arr.kwp
    out = []
    b0 = asof - lookback * 86400
    while b0 + BLOCK_DAYS * 86400 <= asof:
        if len(out) >= 200:
            raise ValueError("block_shifts: more than 200 blocks")
        b1 = b0 + BLOCK_DAYS * 86400
        prior = [s for s in samples if b0 - PRIOR_DAYS * 86400 <= s[0] < b0]
        atlas = S.learn_atlas(prior, arr, C.LAT, C.LON, b0, S.ShadeConfig(**{**flat.__dict__, "max_age_days": PRIOR_DAYS + 1}), cache)
        res = []
        for smp in samples:
            t0, w = smp[0], smp[1]
            if not (b0 <= t0 < b1) or S.is_curtailed(smp):
                continue
            g = S._geometry(t0, arr, C.LAT, C.LON, cfg, cache)
            if g is None or g[2] < min_clear:
                continue
            pred = atlas.ratio_at(g[0], g[1])
            if pred is None or pred >= 0.9 or pred < 0.05:
                continue
            v = min(cfg.ratio_cap, w / g[2]) / atlas.scale
            res.append(v - pred if absolute else v / pred)
        q = stats.quantile(res, 0.90) if len(res) >= BLOCK_MIN_N else None
        out.append(None if q is None else (q if absolute else round(q - 1.0, 3)))
        b0 = b1
    return out


def block_verdict(shifts: list, up: float, down: float) -> str:
    """The verdict rule of detect_season_shift: any block at or above +up; three consecutive blocks at or below -down; else no_change / insufficient_data."""
    ups = [x for x in shifts if x is not None and x >= up]
    down3 = any(all(x is not None and x <= -down for x in shifts[k:k + 3]) for k in range(len(shifts) - 2))
    return "transmission_up" if ups else ("transmission_down_suspected" if down3 else ("no_change" if any(x is not None for x in shifts) else "insufficient_data"))


def paired_minimums() -> tuple[int, int]:
    """(min_common_cells, min_shaded_cells) of the SUPERSEDED cell-based paired check (the reference runs): read from its signature, never restated."""
    ps = inspect.signature(S._legacy_detect_season_change_paired).parameters
    return int(ps["min_common_cells"].default), int(ps["min_shaded_cells"].default)


def paired_conclusive(rec: dict) -> bool:
    return bool(rec) and all(v["paired"] in ("NO_CHANGE", "LEAF_DROP_OR_CLEARING", "NEW_SHADING") for v in rec.values())


def paired_quiet(rec: dict) -> bool:
    return bool(rec) and all(v["paired"] == "NO_CHANGE" for v in rec.values())


def block_conclusive(rec: dict) -> bool:
    return bool(rec) and all(v["block"] in ("no_change",) + R.BLOCK_BAD for v in rec.values())


def block_quiet(rec: dict) -> bool:
    return bool(rec) and all(v["block"] == "no_change" for v in rec.values())


def detection(rec: dict) -> bool:
    """A measured detection on any array: a paired LEAF_DROP_OR_CLEARING / NEW_SHADING or a block transmission_up / transmission_down_suspected."""
    return any(v["paired"] in R.PAIRED_BAD or v["block"] in R.BLOCK_BAD for v in rec.values())


def season_ok(rec: dict) -> bool:
    """The season criterion would PASS: both detectors conclusive and quiet on every array (the rule of confidence_evidence, restated for the tables)."""
    return paired_quiet(rec) and block_quiet(rec)


def high_is_sound(s: dict) -> bool:
    """Missing evidence is never HIGH: a HIGH day has every one of the 13 criteria PASS and both detectors conclusive and quiet on every array."""
    if s["class"] != "HIGH":
        return True
    return (not s["blocking"] and len(s["status"]) == len(SHIPPED_ORDER) and all(v == "PASS" for v in s["status"].values())
            and bool(s["paired"]) and all(v["verdict"] == "NO_CHANGE" for v in s["paired"].values())
            and bool(s["block"]) and all(v == "no_change" for v in s["block"].values()))


def unproven_never_high(s: dict) -> bool:
    """A day on which the paired check could not run on some array (or gave nothing) is not HIGH and its season criterion is not a PASS."""
    missing = (not s["paired"]) or any(v["verdict"] in (None, "INSUFFICIENT_DATA") for v in s["paired"].values())
    return (not missing) or (s["class"] != "HIGH" and s["status"]["no_leaf_season_shift"] != "PASS")


UP_VERDICTS = ("LEAF_DROP_OR_CLEARING", "transmission_up")                         # a detection that says the transmission rose (leaf fall, clearing)
DOWN_VERDICTS = ("NEW_SHADING", "transmission_down_suspected")                  # a detection that says the transmission fell (leaf-out, new shading)


def directions(rec: dict) -> tuple[bool, bool]:
    """(any detection says UP, any detection says DOWN) over both detectors and every array of one decision day."""
    up = any(v["paired"] in UP_VERDICTS or v["block"] in UP_VERDICTS for v in rec.values())
    down = any(v["paired"] in DOWN_VERDICTS or v["block"] in DOWN_VERDICTS for v in rec.values())
    return up, down


def catch_class(rec: dict, change: float) -> str:
    """What the detectors did on a day whose planted canopy change is `change` (negative = leaf fall, the truth is UP; positive = leaf-out, the truth is DOWN):
    'wrong' (any detection in the WRONG direction, even next to a right one), 'caught' (a detection in the right direction and none in the wrong one), 'quiet' (no detection and
    both detectors conclusive and quiet on every array: the dangerous outcome), 'not_proven' (no detection, and the evidence is missing or ambiguous)."""
    up, down = directions(rec)
    right, wrong = (up, down) if change < 0 else (down, up)
    if wrong:
        return "wrong"
    if right:
        return "caught"
    return "quiet" if season_ok(rec) else "not_proven"


def season_of(day: date) -> str:
    return {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}[day.month]


def json_equal(a, b) -> bool:
    return json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
