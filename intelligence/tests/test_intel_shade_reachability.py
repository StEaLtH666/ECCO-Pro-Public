#!/usr/bin/env python3
"""Is the HIGH-confidence classification REACHABLE with the shipped settings? A study on 24 months of synthetic HOURLY statistics (docs/intelligence/SHADE_REACHABILITY.md).

  [1] the generator (_shade_climate): deterministic, UK-like cloud regimes, a leaf-season shade that really changes the output, unbiased forecast noise, no curtailed day
  [2] the study's own decision rules on forged inputs; the shipped runs never pass a thresholds override; the atlas memo is a pure cache
  [3] the shortcut is exact: a full unpatched assess() gives byte-identical evidence on sampled decision days
  [4] data density with the shipped 21 / 42-day windows in hourly mode: how often the paired check and the block detector are conclusive, against the cells they need
  [5] reachability with the SHIPPED thresholds (never an override): which criteria block HIGH, month by month; missing evidence is never HIGH
  [6] candidate corrections (evaluated only through thresholds= or a named experimental helper): reachability and the safety evidence on the same data
  [7] the REDESIGNED season detectors (season redesign, owner directive r10) on the same data: false flags, direction of every detection, quiet claims in a transition, HIGH
Sections [3] to [6] are the REFERENCE runs of the superseded midpoint-keyed detectors (shade._legacy_detect_*, run through X.legacy_detectors): their pins record the defect that
the redesign fixed and are unchanged. Section [7] runs the shipped detectors. Synthetic data only (seeded); offline; the owner's thresholds are untouched.
Run: python -I -B -X utf8 intelligence/tests/test_intel_shade_reachability.py
  --full         the wide sweep of the REDESIGNED detectors (3 regimes x 3 forecast-error levels, 4 weather seeds for the density tables; its numbers are in the doc)
  --full-legacy  the same wide sweep with the superseded detectors (about 25 minutes); its numbers are the old ones in the doc
  --quick        only sections [1] to [3] (for mutation runs of the study's decision rules)"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import _shade_climate as C  # noqa: E402
import _shade_reach as X  # noqa: E402
from intelligence import shade as S  # noqa: E402
import shade_report as R  # noqa: E402

FULL = "--full" in sys.argv
FULL_LEGACY = "--full-legacy" in sys.argv
QUICK = "--quick" in sys.argv
FAILURES: list[str] = []
T0 = time.time()


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}  [{time.time() - T0:.0f} s]")


def pct(a: int, n: int) -> int:
    return round(100.0 * a / n) if n else 0


FIRST, LAST = date(2025, 3, 1), date(2026, 12, 28)
SEASONS = ("DJF", "MAM", "JJA", "SON")

# ------------------------------------------------------------------------------------------------ [1] generator
section("[1] the synthetic history: 24 months of hourly statistics, UK-like weather, a leaf-season shade")
SEASONAL = {r: C.build_site(r) for r in ("typical", "sunny", "dull")}
SITE = SEASONAL["typical"]
check("the generator is deterministic (two builds are identical)", C.build_site("typical")["samples"] == SITE["samples"] and C.build_site("typical")["base_kwh"] == SITE["base_kwh"])
check("24 months of HOURLY means for two arrays, complete hours, no curtailed sample", all(len(v) == 730 * 24 and all(len(s) == 2 for s in v) for v in SITE["samples"].values())
      and sorted(SITE["samples"]) == ["pv1", "pv2"] and len(SITE["leaf"]) == 730)
mean_share = {r: (sum(C.REGIMES[r]["clear"]) / 12, sum(C.REGIMES[r]["overcast"]) / 12) for r in C.REGIMES}
real: dict[str, tuple[float, float]] = {}
for r in ("typical", "sunny", "dull"):
    st = SEASONAL[r]
    cls = [st["class"][d] for d in sorted(st["class"])]
    real[r] = (cls.count("clear") / len(cls), cls.count("overcast") / len(cls))
    same = sum(1 for a, b in zip(cls, cls[1:]) if a == b) / (len(cls) - 1)
    pi = [1.0 - mean_share[r][0] - mean_share[r][1], mean_share[r][0], mean_share[r][1]]
    print(f"  {r}: clear {real[r][0]:.2f} (climatology {mean_share[r][0]:.2f}), overcast {real[r][1]:.2f} ({mean_share[r][1]:.2f}), same class as yesterday {same:.2f} (no persistence: {sum(x * x for x in pi):.2f})")
    check(f"{r}: the realised clear and overcast shares follow the documented climatology (+-0.06) and weather persists", abs(real[r][0] - mean_share[r][0]) <= 0.06 and abs(real[r][1] - mean_share[r][1]) <= 0.06
          and same > sum(x * x for x in pi) + 0.10)
check("the regimes are ordered: sunny has more clear days than typical, typical more than dull; the dull one is the most overcast",
      real["sunny"][0] > real["typical"][0] > real["dull"][0] and real["dull"][1] > real["typical"][1] > real["sunny"][1])
check("UK-like: a typical year has few clear days (under 20 %) and a mostly overcast winter", real["typical"][0] < 0.20
      and sum(1 for d, c in SITE["class"].items() if d.month in (12, 1, 2) and c == "overcast") / sum(1 for d in SITE["class"] if d.month in (12, 1, 2)) > 0.35)
lf = SITE["leaf"]
check("the leaf share: bare in winter, full in summer, a ramp of weeks in spring and autumn (seeded year shifts)",
      lf[date(2025, 2, 1)] == 0.0 and lf[date(2025, 7, 1)] == 1.0 and lf[date(2026, 1, 15)] == 0.0 and 0.0 < lf[date(2025, 4, 28)] < 1.0 and 0.0 < lf[date(2025, 11, 10)] < 1.0
      and lf[date(2025, 12, 20)] == 0.0 and sum(1 for d in lf if 0.0 < lf[d] < 1.0) >= 100)
bare, evergreen = C.build_site("typical", leaf=0.0), C.build_site("typical", leaf=1.0)
e_b = sum(w for n in bare["samples"] for _t, w in bare["samples"][n][:8760])
e_f = sum(w for n in evergreen["samples"] for _t, w in evergreen["samples"][n][:8760])
e_s = sum(w for n in SITE["samples"] for _t, w in SITE["samples"][n][:8760])
base25 = 1000.0 * sum(v for d, v in SITE["base_kwh"].items() if d.year == 2025)
print(f"  2025 energy (kWh): bare trees {e_b / 1000:.0f}, seasonal {e_s / 1000:.0f}, full leaf {e_f / 1000:.0f}, shade-blind {base25 / 1000:.0f}")
check("the shade is real and the leaf state changes it: full leaf yields at least 2 % less than bare, the seasonal year lies between, and the site loses 5 to 20 % to trees",
      e_f < 0.98 * e_b and e_f < e_s < e_b and bare["class"] == SITE["class"] and 0.80 < e_s / base25 < 0.95)
base = SITE["base_kwh"]
AGREE: dict[float, float] = {}
for sg in X.SIGMAS:
    src = C.forecast_sources(base, sg)
    ratios = [v / base[d] for d, s in src.items() for v in s.values()]
    mu = sum(ratios) / len(ratios)
    sd = (sum((x - mu) ** 2 for x in ratios) / (len(ratios) - 1)) ** 0.5
    agree = sum(1 for s in src.values() if 100.0 * abs(s["fs"] - s["sc"]) / ((s["fs"] + s["sc"]) / 2) <= R.PROPOSED["max_source_disagreement_pct"]) / len(src)
    print(f"  forecast noise {sg:.2f}: mean multiplier {mu:.3f}, sd {sd:.3f}; the two sources would agree within {R.PROPOSED['max_source_disagreement_pct']:.0f} % on {100 * agree:.0f} % of days (the study sets that input GOOD)")
    check(f"forecast error {sg:.2f}: the noise is unbiased (mean multiplier within 0.02 of 1) with the stated spread (sd within 15 %)", abs(mu - 1.0) <= 0.02 and abs(sd - sg) <= 0.15 * sg)
    AGREE[sg] = agree
check("the share of days on which two sources agree falls as the error grows (the real sources_agree input is not always GOOD)", AGREE[0.10] > AGREE[0.15] > AGREE[0.25] and AGREE[0.10] > 0.85 and AGREE[0.25] < 0.65)

# ------------------------------------------------------------------------------------------------ [2] decision rules
section("[2] the study's own decision rules, on forged inputs; no thresholds override in the shipped runs; the memo is a pure cache")


def frec(p="NO_CHANGE", b="no_change", p2=None, b2=None) -> dict:
    return {"pv1": {"paired": p, "block": b}, "pv2": {"paired": p2 or p, "block": b2 or b}}


check("season_ok needs BOTH detectors conclusive and quiet on every array", X.season_ok(frec()) and not X.season_ok(frec(p="INSUFFICIENT_DATA")) and not X.season_ok(frec(p2="INSUFFICIENT_DATA"))
      and not X.season_ok(frec(b="insufficient_data")) and not X.season_ok(frec(b2="insufficient_data")) and not X.season_ok(frec(p="NEW_SHADING"))
      and not X.season_ok(frec(b="transmission_up")) and not X.season_ok({}))
check("a missing or inconclusive paired result is never conclusive and never quiet", not X.paired_conclusive(frec(p="INSUFFICIENT_DATA")) and not X.paired_quiet(frec(p="INSUFFICIENT_DATA"))
      and not X.paired_conclusive(frec(p2="INSUFFICIENT_DATA")) and not X.paired_conclusive({}) and not X.paired_quiet({}) and not X.paired_quiet(frec(p=None))
      and X.paired_conclusive(frec(p="NEW_SHADING")) and not X.paired_quiet(frec(p="LEAF_DROP_OR_CLEARING")))
check("the block detector is conclusive on no_change and on a detection only", X.block_conclusive(frec()) and X.block_conclusive(frec(b="transmission_up")) and not X.block_conclusive(frec(b="insufficient_data"))
      and not X.block_conclusive({}) and X.block_quiet(frec()) and not X.block_quiet(frec(b="insufficient_data")) and not X.block_quiet(frec(b2="transmission_down_suspected")) and not X.block_quiet({}))
check("detection means a measured detection of EITHER detector on ANY array (insufficient data is not one)", X.detection(frec(p="NEW_SHADING")) and X.detection(frec(p2="LEAF_DROP_OR_CLEARING")) and X.detection(frec(b="transmission_up"))
      and X.detection(frec(b2="transmission_down_suspected")) and not X.detection(frec()) and not X.detection(frec(p="INSUFFICIENT_DATA", b="insufficient_data")))
PAIRED_Q = {n: {"verdict": "NO_CHANGE", "median_diff": 0.0, "share_up": 0.0, "share_down": 0.0, "n_common_cells": 40} for n in ("pv1", "pv2")}
SV_Q = {"pv1": "no_change", "pv2": "no_change"}
st_ok = X.season_status(SV_Q, PAIRED_Q)["status"]
st_ins = X.season_status(SV_Q, {**PAIRED_Q, "pv2": {**PAIRED_Q["pv2"], "verdict": "INSUFFICIENT_DATA"}})["status"]
st_none = X.season_status(SV_Q, {})["status"]
st_blk = X.season_status({"pv1": "insufficient_data", "pv2": "no_change"}, PAIRED_Q)["status"]
st_det = X.season_status(SV_Q, {**PAIRED_Q, "pv1": {**PAIRED_Q["pv1"], "verdict": "LEAF_DROP_OR_CLEARING"}, "pv2": {**PAIRED_Q["pv2"], "verdict": "INSUFFICIENT_DATA"}})["status"]
check("season_status is the shipped rule: both quiet PASS; a paired INSUFFICIENT, no paired result or a block insufficient is NOT PROVEN; a detection is a FAIL that outranks missing evidence",
      (st_ok, st_ins, st_none, st_blk, st_det) == ("PASS", "INSUFFICIENT_DATA", "INSUFFICIENT_DATA", "INSUFFICIENT_DATA", "FAIL"), str((st_ok, st_ins, st_none, st_blk, st_det)))
ALL13 = {k: "PASS" for k in X.SHIPPED_ORDER}
good = {"class": "HIGH", "blocking": [], "status": dict(ALL13), "paired": {"pv1": {"verdict": "NO_CHANGE"}, "pv2": {"verdict": "NO_CHANGE"}}, "block": dict(SV_Q)}
check("a sound HIGH has all 13 criteria PASS and both detectors quiet; a HIGH with any other status, a paired INSUFFICIENT or a block detection is unsound",
      X.high_is_sound(good) and X.high_is_sound({**good, "class": "NOT_PROVEN", "blocking": ["x"]})
      and not X.high_is_sound({**good, "status": {**ALL13, "zero_false_go": "FAIL"}}) and not X.high_is_sound({**good, "blocking": ["zero_false_go"]})
      and not X.high_is_sound({**good, "paired": {"pv1": {"verdict": "NO_CHANGE"}, "pv2": {"verdict": "INSUFFICIENT_DATA"}}}) and not X.high_is_sound({**good, "paired": {}})
      and not X.high_is_sound({**good, "block": {"pv1": "no_change", "pv2": "transmission_up"}}) and not X.high_is_sound({**good, "status": {k: "PASS" for k in list(ALL13)[:12]}}))
check("a day without a paired result on some array is never HIGH and its season criterion never PASSes",
      X.unproven_never_high({**good, "paired": {"pv1": {"verdict": "NO_CHANGE"}, "pv2": {"verdict": "INSUFFICIENT_DATA"}}, "class": "NOT_PROVEN", "status": {**ALL13, "no_leaf_season_shift": "INSUFFICIENT_DATA"}})
      and not X.unproven_never_high({**good, "paired": {"pv1": {"verdict": "NO_CHANGE"}, "pv2": {"verdict": "INSUFFICIENT_DATA"}}})
      and not X.unproven_never_high({**good, "paired": {}, "class": "NOT_PROVEN", "status": {**ALL13, "no_leaf_season_shift": "PASS"}}) and X.unproven_never_high(good))
check("the constants the doc quotes are the ones shipped: paired minimums 20 / 10 read from the signature, block detector 8 samples per hourly block, PROPOSED windows 21 / 42",
      X.paired_minimums() == (20, 10) and re.search(r"len\(res\) >= \(8 if cfg\.coarse else 25\)", Path(S.__file__).read_text(encoding="utf-8")) is not None
      and R.PROPOSED["paired_window_days"] == 21 and R.PROPOSED["paired_lookback_days"] == 42 and R.PROPOSED["season_lookback_days"] == 21)
fake_leaf = {date(2026, 1, 1) + timedelta(days=k): (1.0 if k < 20 else 0.0) for k in range(100)}
check("leaf_change is signed (a leaf fall is negative) and a planted change is half the canopy range", X.leaf_change({"leaf": fake_leaf}, date(2026, 2, 20)) == -1.0
      and X.leaf_change({"leaf": fake_leaf}, date(2026, 1, 15)) == 0.0 and X.leaf_change({"leaf": fake_leaf}, date(2026, 1, 5)) == 0.0 and X.PLANTED_CHANGE == 0.5)
ramp = {date(2026, 1, 1) + timedelta(days=k): min(1.0, k / 40.0) for k in range(100)}
check("in_transition: the canopy is mid-change (leaf share strictly between 0.1 and 0.9) on the day before the decision day, not when bare or in full leaf",
      X.in_transition({"leaf": ramp}, date(2026, 1, 21)) and not X.in_transition({"leaf": ramp}, date(2026, 1, 2)) and not X.in_transition({"leaf": ramp}, date(2026, 3, 1))
      and not X.in_transition({"leaf": ramp}, date(2026, 1, 4)) and X.in_transition({"leaf": ramp}, date(2026, 2, 5)) and not X.in_transition({"leaf": ramp}, date(2026, 2, 11)))
def raises(fn) -> bool:
    try:
        fn()
    except ValueError:
        return True
    return False


check("the study's day loops are hard-bounded: a step under one day or a span of over 5000 days raises instead of looping", raises(lambda: X.decision_days(date(2026, 1, 1), date(2026, 2, 1), 0))
      and raises(lambda: X.decision_days(date(1900, 1, 1), date(2026, 2, 1), 1)) and len(X.decision_days(date(2026, 1, 1), date(2026, 1, 29), 14)) == 3)
d_ref = date(2026, 6, 1)
e_ref = X.asof_of(d_ref) // 86400


def forged_scores(n_prev: int) -> dict[int, float]:
    """`n_prev` days of score 0.5 before the decision day, with 30 far-back clear days (score 1.0) so that the 95th percentile of the year is a clear day."""
    sc = {e_ref - 1 - i: 0.5 for i in range(n_prev)}
    if n_prev >= 150:
        for i in range(30):
            sc[e_ref - 100 - i] = 1.0
    return sc


fsite = {"arrays": {"a": None, "b": None}}
rich = forged_scores(300)
for k in range(6):
    rich[e_ref - 5 - k] = 1.0                              # 6 clear days in the late 21-day window ...
    rich[e_ref - 25 - k] = 1.0                             # ... and 6 in the early one
poor = dict(rich)
for k in range(4):
    poor.pop(e_ref - 5 - k, None)                           # only 2 clear days in the late window: the 21-day window fails
for k in range(12):
    poor[e_ref - 40 - k] = 1.0                              # a longer 28-day window then has enough
check("the experimental clear-day windowing picks the shortest window with enough clear days on every array, the longest when none, and nothing without a year of history",
      X.experimental_window(fsite, d_ref, {"a": rich, "b": rich}) == 21 and X.experimental_window(fsite, d_ref, {"a": rich, "b": poor}) in X.EXPERIMENTAL_WINDOWS[1:]
      and X.experimental_window(fsite, d_ref, {"a": rich, "b": poor}) > 21 and X.experimental_window(fsite, d_ref, {"a": rich, "b": forged_scores(300)}) == X.EXPERIMENTAL_WINDOWS[-1]
      and X.experimental_window(fsite, d_ref, {"a": rich, "b": forged_scores(30)}) is None)
calls: list[dict] = []
orig_assess = R.assess
R.assess = lambda *a, **k: calls.append(k) or {"backtest": {}, "evidence": {}}
try:
    X.assess_day({"samples": {}, "arrays": {}}, {}, date(2026, 1, 1))
    X.assess_day({"samples": {}, "arrays": {}}, {}, date(2026, 1, 1), thresholds={"paired_window_days": 42})
finally:
    R.assess = orig_assess
check("the shipped runs pass NO thresholds argument to assess(); a candidate run passes exactly the override it names", len(calls) == 2 and "thresholds" not in calls[0]
      and calls[1].get("thresholds") == {"paired_window_days": 42} and calls[0]["curtailment_configured"] is True and calls[0]["forecast_age_h"] == 6.0 and calls[0]["rain_or_heavy_cloud"] is False)
ser = SITE["samples"]["pv1"][:24 * 120]
arr1 = SITE["arrays"]["pv1"]
orig_learn = S.learn_atlas
asof_a, asof_b = X.asof_of(date(2025, 4, 1)), X.asof_of(date(2025, 4, 20))
with X.AtlasMemo({"pv1": ser}) as memo:
    a1 = S.learn_atlas(ser, arr1, C.LAT, C.LON, asof_a, X.CFG)
    a2 = S.learn_atlas(ser, arr1, C.LAT, C.LON, asof_a, X.CFG)
    a3 = S.learn_atlas(ser, arr1, C.LAT, C.LON, asof_b, X.CFG)
    a4 = S.learn_atlas(list(ser), arr1, C.LAT, C.LON, asof_a, X.CFG)          # a copy is not a registered series: computed afresh
    patched_inside = S.learn_atlas is not orig_learn
check("the atlas memo is a pure cache: same array / as-of / config returns the stored atlas, another as-of does not, a copy of the series is not memoised, and learn_atlas is restored",
      a1 is a2 and a3 is not a1 and a4 is not a1 and a4.to_dict() == a1.to_dict() and a3.asof_ts == asof_b and memo.hits == 1 and memo.misses == 2 and patched_inside and S.learn_atlas is orig_learn)
ref_atlas = orig_learn(ser, arr1, C.LAT, C.LON, asof_a, X.CFG)
check("... and a memoised atlas equals the one learn_atlas computes without it", ref_atlas.to_dict() == a1.to_dict())

# ------------------------------------------------------------------------------------------------ [3] the shortcut is exact
LEGACY_CTX = X.legacy_detectors()
LEGACY_CTX.__enter__()                     # sections [3] to [6] are the reference runs of the SUPERSEDED detectors; the context is left before section [7]
section("[3] the memoised sweep gives the same evidence as a full unpatched assess() (reference run: superseded detectors)")
SRC15 = C.forecast_sources(SITE["base_kwh"], 0.15)
EQ_DAYS = [date(2025, 9, 15), date(2026, 4, 25)]
plain = {d: X.assess_day(SITE, SRC15, d) for d in EQ_DAYS}
with X.AtlasMemo(SITE["samples"]) as MEMO:
    memod = {d: X.assess_day(SITE, SRC15, d) for d in EQ_DAYS}
    cand_res = X.assess_day(SITE, SRC15, EQ_DAYS[1], thresholds={"paired_window_days": 42, "paired_lookback_days": 84})
for d in EQ_DAYS:
    print(f"  {d}: {plain[d]['evidence']['classification']}, blocking {plain[d]['evidence']['blocking']}")
    check(f"{d}: the memoised backtest and evidence are byte-identical to the unpatched ones", X.json_equal(plain[d]["backtest"], memod[d]["backtest"]) and X.json_equal(plain[d]["evidence"], memod[d]["evidence"]))
sd84 = X.season_day(SITE, EQ_DAYS[1], lookback=84, window=42)
check("a thresholds= candidate (42 / 84-day windows) leaves the backtest unchanged and its season criterion equals the one built from the same shipped calls",
      X.json_equal(cand_res["backtest"], plain[EQ_DAYS[1]]["backtest"]) and cand_res["evidence"]["criteria"]["no_leaf_season_shift"]["status"] == X.season_status(sd84["sv"], sd84["ps"])["status"]
      and R.PROPOSED["paired_window_days"] == 21 and R.PROPOSED["paired_lookback_days"] == 42)
eq_ok, eq_n = True, 0
for d_ in (date(2025, 9, 15), date(2026, 1, 18), date(2026, 4, 25), date(2026, 8, 9)):
    for n_, a_ in SITE["arrays"].items():
        asof_ = X.asof_of(d_)
        ship_ = S.detect_season_shift(SITE["samples"][n_], a_, C.LAT, C.LON, asof_, X.CFG, lookback_days=int(R.PROPOSED["season_lookback_days"]) + 14, sun_cache={})
        sh_ = X.block_shifts(SITE["samples"][n_], a_, asof_, {})
        eq_ok = eq_ok and X.block_verdict(sh_, 0.3, 0.3) == ship_["verdict"] and sh_ == [b["shift"] for b in ship_["blocks"]]
        eq_n += 1
check("the experimental block-shift helper reproduces detect_season_shift exactly in its relative mode (same blocks, same shifts, same verdict on %d array-days)" % eq_n, eq_ok and eq_n == 8)
check("the sampled days show both outcomes: one NOT_PROVEN and one HIGH (a HIGH classification exists on synthetic data with the shipped settings)",
      {plain[d]["evidence"]["classification"] for d in EQ_DAYS} == {"HIGH", "NOT_PROVEN"})

if QUICK:
    print("\n  (--quick: sections [4] to [6] skipped)")
else:
    # ------------------------------------------------------------------------------------------------ study data
    DAYS14 = X.decision_days(FIRST, LAST, 14)
    DAYS7 = X.decision_days(FIRST, LAST, 7)
    BLOCK_MIN = int(re.search(r"len\(res\) >= \((\d+) if cfg\.coarse else 25\)", Path(S.__file__).read_text(encoding="utf-8")).group(1))
    MINC, MINS = X.paired_minimums()

    def clear_counts(site: dict, scores: dict, day: date) -> tuple[int, int]:
        e = X.asof_of(day) // 86400
        out = []
        for lo, hi in ((e - 42, e - 21), (e - 21, e)):
            m = []
            for n in site["arrays"]:
                prev = [v for d, v in scores[n].items() if e - 365 <= d < e]
                m.append(X.clear_days_in(scores[n], lo, hi, R.stats.quantile(prev, 0.95)) if len(prev) >= 60 else -1)
            out.append(min(m))
        return out[0], out[1]

    def season_rows(site: dict, days: list[date], candidates: bool) -> list[dict]:
        """One record per decision day: the shipped season inputs (paired 21 / 42 and the block detector), the cells against the minimums, the clear days per window,
        the planted change, and (candidates) the season criterion each candidate gives on the same data."""
        cache: dict = {}
        scores = {n: X.day_scores(site["samples"][n], a, cache, site.get("cfg")) for n, a in site["arrays"].items()}
        rows = []
        for D in days:
            sd = X.season_day(site, D, cache=cache)
            row = {"day": D, "season": X.season_of(D), "rec": sd["rec"], "change": X.leaf_change(site, D), "status": X.season_status(sd["sv"], sd["ps"])["status"],
                   "clear": clear_counts(site, scores, D), "trans": X.in_transition(site, D)}
            if candidates:
                for name, (w, lb) in (("c28", (28, 56)), ("c42", (42, 84))):
                    c = X.season_day(site, D, lookback=lb, window=w, cache=cache, blocks=False)
                    row[name] = X.season_status(sd["sv"], c["ps"])["status"]
                    row[name + "_rec"] = c["rec"]
                kw = X.experimental_window(site, D, scores)
                if kw is None:
                    row["k3"], row["k3_w"] = "INSUFFICIENT_DATA", None
                else:
                    c = X.season_day(site, D, lookback=2 * kw, window=kw, cache=cache, blocks=False)
                    row["k3"], row["k3_w"], row["k3_rec"] = X.season_status(sd["sv"], c["ps"])["status"], kw, c["rec"]
                row["k5"] = row["status"] if (row["status"] != "PASS" or min(row["clear"]) >= X.CLEAR_DAY_K) else "INSUFFICIENT_DATA"
                sh = {n: X.block_shifts(site["samples"][n], a, X.asof_of(D), cache, absolute=True) for n, a in site["arrays"].items()}
                for name, thr in (("b15", 0.15), ("b25", 0.25)):
                    row[name] = X.season_status({n: X.block_verdict(v, thr, thr) for n, v in sh.items()}, sd["ps"])["status"]
            rows.append(row)
        return rows

    def density(rows: list[dict]) -> dict:
        """Per season (and overall): paired and block conclusive on BOTH arrays, why not (array-days), cells against the minimums, clear days per window."""
        out = {}
        for sea in SEASONS + ("all",):
            rs = [r for r in rows if sea == "all" or r["season"] == sea]
            ad = [v for r in rs for v in r["rec"].values()]
            out[sea] = {"n": len(rs), "paired_ok": pct(sum(X.paired_conclusive(r["rec"]) for r in rs), len(rs)), "block_ok": pct(sum(X.block_conclusive(r["rec"]) for r in rs), len(rs)),
                        "few_common": pct(sum(1 for v in ad if v["n_common"] < MINC), len(ad)),
                        "few_shaded": pct(sum(1 for v in ad if v["n_common"] >= MINC and v["n_shaded"] < MINS), len(ad)),
                        "med_common": median([v["n_common"] for v in ad]) if ad else None, "med_shaded": median([v["n_shaded"] for v in ad]) if ad else None,
                        "med_block_n": median([x for v in ad for x in v["block_n"]]) if ad else None,
                        "clear_early": median([r["clear"][0] for r in rs]) if rs else None, "clear_late": median([r["clear"][1] for r in rs]) if rs else None}
        return out

    def outcomes(rows: list[dict], key: str = "status") -> dict:
        c = Counter(r[key] for r in rows)
        chg = [r for r in rows if abs(r["change"]) >= X.PLANTED_CHANGE]
        cc = Counter(r[key] for r in chg)
        return {"n": len(rows), "PASS": pct(c["PASS"], len(rows)), "FAIL": pct(c["FAIL"], len(rows)), "NP": pct(c["INSUFFICIENT_DATA"], len(rows)),
                "n_change": len(chg), "chg_FAIL": cc["FAIL"], "chg_PASS": cc["PASS"], "chg_NP": cc["INSUFFICIENT_DATA"]}

    def detect_share(rows: list[dict]) -> dict:
        n = len(rows)
        return {"paired": pct(sum(any(v["paired"] in R.PAIRED_BAD for v in r["rec"].values()) for r in rows), n),
                "block": pct(sum(any(v["block"] in R.BLOCK_BAD for v in r["rec"].values()) for r in rows), n), "either": pct(sum(X.detection(r["rec"]) for r in rows), n),
                "quiet": pct(sum(X.season_ok(r["rec"]) for r in rows), n)}

    # ------------------------------------------------------------------------------------------------ [4] density
    section("[4] data density with the shipped 21 / 42-day windows (hourly mode): minimums 20 common and 10 shaded cells, 8 samples per block")
    ROWS: dict[tuple[str, str], list[dict]] = {}
    SITES = {("typical", "seasonal"): SITE, ("typical", "stable"): evergreen}
    for reg in ("sunny", "dull"):
        SITES[(reg, "seasonal")] = SEASONAL[reg]
        SITES[(reg, "stable")] = C.build_site(reg, leaf=1.0)
    for key, st in SITES.items():
        ROWS[key] = season_rows(st, DAYS14, candidates=(key[0] == "typical"))
    for reg in ("typical", "sunny", "dull"):
        dn = density(ROWS[(reg, "seasonal")])
        by_sea = ", ".join("%s %d" % (sea, dn[sea]["paired_ok"]) for sea in SEASONS)
        print(f"  {reg} (seasonal scene, {dn['all']['n']} decision days): paired conclusive on both arrays {dn['all']['paired_ok']} % ({by_sea}), "
              f"block detector conclusive {dn['all']['block_ok']} %; array-days short of {MINC} common cells {dn['all']['few_common']} %, short of {MINS} shaded {dn['all']['few_shaded']} %; "
              f"median common {dn['all']['med_common']}, shaded {dn['all']['med_shaded']}; block samples per block {dn['all']['med_block_n']} (need {BLOCK_MIN}); clear days per window {dn['all']['clear_early']}/{dn['all']['clear_late']}")
    dt = density(ROWS[("typical", "seasonal")])
    check("typical regime: the paired check is conclusive on both arrays on a minority-to-half of the decision days, and the block detector on nearly all", 40 <= dt["all"]["paired_ok"] <= 85 and dt["all"]["block_ok"] >= 85)
    check("typical regime: in summer the paired check is the least conclusive and what it lacks is SHADED cells, not common cells (the sun is above the trees)",
          dt["JJA"]["paired_ok"] < dt["DJF"]["paired_ok"] and dt["JJA"]["few_shaded"] > dt["JJA"]["few_common"] and dt["JJA"]["few_shaded"] >= 30)
    check("typical regime: the median common-cell count is above the minimum of 20 (the cells are there) while the clear days of a 21-day window are few (median under 6)",
          dt["all"]["med_common"] >= MINC and max(dt["all"]["clear_early"], dt["all"]["clear_late"]) < 6)
    st_t = ROWS[("typical", "stable")]
    fa = {reg: detect_share(ROWS[(reg, "stable")]) for reg in ("typical", "sunny", "dull")}
    for reg in fa:
        print(f"  {reg} STABLE scene (nothing changes, evergreen shade): a detection on {fa[reg]['either']} % of decision days (paired {fa[reg]['paired']} %, block {fa[reg]['block']} %); "
              f"both detectors conclusive and quiet on {fa[reg]['quiet']} %")
    check("a STABLE scene is flagged as changed on a large share of days in every regime (30 % or more), mostly by the block detector: false detections, not missing data",
          all(fa[r]["either"] >= 30 for r in fa) and all(fa[r]["block"] > fa[r]["paired"] for r in fa), str(fa))
    check("on a stable scene both detectors are conclusive and quiet on at most half of the days in every regime", all(fa[r]["quiet"] <= 50 for r in fa), str(fa))
    oc = {reg: outcomes(ROWS[(reg, "seasonal")]) for reg in ("typical", "sunny", "dull")}
    oc_stable = {reg: outcomes(ROWS[(reg, "stable")]) for reg in ("typical", "sunny", "dull")}
    for reg in oc:
        o, s = oc[reg], oc_stable[reg]
        print(f"  {reg}: season criterion on all days PASS {o['PASS']} / FAIL {o['FAIL']} / NOT PROVEN {o['NP']} %; stable scene PASS {s['PASS']} / FAIL {s['FAIL']} / NP {s['NP']} %; "
              f"on {o['n_change']} planted-change days (leaf share moved by 0.5 or more in 42 days): caught (FAIL) {o['chg_FAIL']}, missed (PASS) {o['chg_PASS']}, not proven {o['chg_NP']}")
    check("the season criterion is a PASS on a minority of days in every regime and scene (at most 40 %)", all(oc[r]["PASS"] <= 40 and oc_stable[r]["PASS"] <= 40 for r in oc), str((oc, oc_stable)))
    check("it hardly tells a real change from a stable scene: the FAIL share on stable days is within 25 points of the FAIL share on planted-change days (typical regime)",
          abs(oc_stable["typical"]["FAIL"] - 100 * oc["typical"]["chg_FAIL"] / max(1, oc["typical"]["n_change"])) <= 25)
    check("the planted leaf changes are caught (a measured FAIL) on most change days in every regime, and a change is missed (the criterion PASSes) on at most one day in four",
          all(oc[r]["chg_FAIL"] >= 0.55 * oc[r]["n_change"] and oc[r]["chg_PASS"] <= 0.25 * oc[r]["n_change"] for r in oc), str(oc))
    for rows_ in ROWS.values():
        for r in rows_:
            for v in r["rec"].values():
                if v["paired"] == "INSUFFICIENT_DATA":
                    r["_np"] = True
    check("on every decision day where the paired check could not run on some array the season criterion is not a PASS (missing evidence is NOT PROVEN)",
          all(r["status"] != "PASS" for rows_ in ROWS.values() for r in rows_ if r.get("_np")) and sum(1 for rows_ in ROWS.values() for r in rows_ if r.get("_np")) >= 20)

    # ------------------------------------------------------------------------------------------------ [5] reachability
    section("[5] HIGH with the SHIPPED thresholds: 3 forecast-error levels are in --full; here typical weather at 15 % daily error, every 14 days over 24 months")
    SUM: dict[date, dict] = {}
    t5 = time.time()
    with X.AtlasMemo(SITE["samples"]):
        for D in DAYS14:
            SUM[D] = X.summarise(X.assess_day(SITE, SRC15, D))
    print(f"  {len(SUM)} decision days in {time.time() - t5:.0f} s")
    highs = [D for D, s in SUM.items() if s["class"] == "HIGH"]
    block_ct = Counter(k for s in SUM.values() for k in s["blocking"])
    fail_ct = Counter(k for s in SUM.values() for k in s["failed"])
    print(f"  HIGH on {len(highs)} of {len(SUM)} days: {[str(d) for d in highs]}")
    print(f"  blocking criteria (days): {dict(block_ct.most_common())}; of which a measured FAIL: {dict(fail_ct.most_common())}")
    ready = [D for D, s in SUM.items() if all(v == "PASS" for k, v in s["status"].items() if k != "no_leaf_season_shift")]
    print(f"  days on which every OTHER criterion passes: {len(ready)} ({[str(d) for d in ready][:12]})")
    zfg_pass = [s["n_go"] for s in SUM.values() if s["status"]["zero_false_go"] == "PASS"]
    zfg_fail = [s["n_go"] for s in SUM.values() if s["status"]["zero_false_go"] == "FAIL"]
    print(f"  zero_false_go: PASS on {len(zfg_pass)} days (median {median(zfg_pass) if zfg_pass else None} go decisions in the window), FAIL on {len(zfg_fail)} days (median {median(zfg_fail) if zfg_fail else None} go decisions)")
    check("HIGH is reachable with the shipped settings on synthetic data, but rarely: at least one and under a quarter of the decision days", 1 <= len(highs) < 0.25 * len(SUM), str(highs))
    check("zero_false_go fails where there are many go decisions: the median number of go decisions is larger on its FAIL days than on its PASS days (one false go in the window is enough)",
          len(zfg_pass) >= 5 and len(zfg_fail) >= 5 and median(zfg_fail) > median(zfg_pass), str((zfg_pass, zfg_fail)))
    check("the season criterion is the most frequent blocker (more days than any other criterion)", block_ct["no_leaf_season_shift"] == max(block_ct.values()) and block_ct["no_leaf_season_shift"] >= 0.6 * len(SUM), str(block_ct))
    check("on most days the season criterion is a measured FAIL (a detection), not missing evidence", fail_ct["no_leaf_season_shift"] >= 0.5 * len(SUM), str(fail_ct))
    check("every HIGH day is sound: all 13 criteria PASS, both detectors conclusive and quiet on every array", all(X.high_is_sound(s) for s in SUM.values()))
    check("missing evidence is never HIGH: on every decision day where the paired check could not run the classification is NOT_PROVEN", all(X.unproven_never_high(s) for s in SUM.values())
          and sum(1 for s in SUM.values() if any(v["verdict"] == "INSUFFICIENT_DATA" for v in s["paired"].values())) >= 5)
    check("no decision day in the first 90 days of history is HIGH (almost nothing is learned yet)", all(s["class"] != "HIGH" for D, s in SUM.items() if (D - date(2025, 1, 1)).days < 90))
    chg_days = [D for D in SUM if abs(X.leaf_change(SITE, D)) >= X.PLANTED_CHANGE]
    trn_days = [D for D in SUM if X.in_transition(SITE, D)]
    trn_high = [D for D in trn_days if SUM[D]["class"] == "HIGH"]
    trn_fail = [D for D in trn_days if SUM[D]["status"]["no_leaf_season_shift"] == "FAIL"]
    print(f"  planted-change days (leaf share moved by 0.5+ in 42 days) {len(chg_days)}: HIGH on {sum(1 for D in chg_days if SUM[D]['class'] == 'HIGH')}; canopy in transition on the decision day {len(trn_days)}: "
          f"season criterion FAIL (caught) on {len(trn_fail)}; HIGH reached on {len(trn_high)}: {[str(d) for d in trn_high]} (leaf share {[round(SITE['leaf'][d - timedelta(days=1)], 2) for d in trn_high]})")
    check("HIGH is never reached on a planted-change day (the leaf share moved by 0.5 or more over the 42-day lookback)", not [D for D in chg_days if SUM[D]["class"] == "HIGH"])
    check("REFERENCE RUN of the SUPERSEDED detectors (the KNOWN OPEN ISSUE that the redesign fixed; the FIXED check on the shipped detectors is in section [7]): a leaf-out under way is not always caught: HIGH was reached on 2026-04-25 with the leaf share at 0.45 (both detectors quiet), on no other transition day; a change either way must be looked at",
          [str(d) for d in trn_high] == ["2026-04-25"] and len(trn_fail) >= 0.5 * len(trn_days), str(trn_high))
    check("when every OTHER criterion passes (23 of 48 days) the season criterion blocks HIGH on at least 80 % of them: it is the gate", len(ready) >= 15 and sum(1 for D in ready if SUM[D]["class"] != "HIGH") >= 0.8 * len(ready))
    # the missing-input cases on a real HIGH day: withhold one input at a time
    hd = date(2026, 4, 25)
    hres = plain[hd]
    ev0 = hres["evidence"]
    cs0 = ev0["criteria"]["no_leaf_season_shift"]
    base_kw = dict(**X.GOOD, day_path_coverage=ev0["criteria"]["atlas_coverage"]["value"], season_verdicts=dict(cs0["value"]), paired_season=cs0["paired"])
    check("baseline: the recomputed evidence of the HIGH day is HIGH", R.confidence_evidence(hres["backtest"], **base_kw)["classification"] == "HIGH")
    withheld = {"forecast_age_h": "fresh_forecast", "sources_kwh": "sources_agree", "rain_or_heavy_cloud": "no_rain_or_heavy_cloud", "day_path_coverage": "atlas_coverage", "paired_season": "no_leaf_season_shift",
                "season_verdicts": "no_leaf_season_shift"}
    bad = []
    for arg, crit in withheld.items():
        e = R.confidence_evidence(hres["backtest"], **{**base_kw, arg: None})
        if not (e["classification"] == "NOT_PROVEN" and e["criteria"][crit]["status"] == "INSUFFICIENT_DATA" and crit in e["not_proven"] and not e["failed"]):
            bad.append(arg)
    check("withholding any one decision-day input (age, sources, rain flag, coverage, paired result, block verdict) turns the HIGH day into NOT_PROVEN with that criterion INSUFFICIENT_DATA, never a FAIL and never HIGH", not bad, str(bad))
    bt_short = dict(hres["backtest"], n_days=30)
    check("... and so does too short a history", R.confidence_evidence(bt_short, **base_kw)["classification"] == "NOT_PROVEN")
    # a stable-scene HIGH on a different day (the existence proof does not rest on one noisy day)
    hd2 = date(2026, 9, 12)
    stable_hi = X.assess_day(SITES[("typical", "stable")], C.forecast_sources(SITES[("typical", "stable")]["base_kwh"], 0.15), hd2)
    print(f"  stable evergreen scene, {hd2}: {stable_hi['evidence']['classification']}, blocking {stable_hi['evidence']['blocking']}")
    check("a stable scene reaches HIGH with the shipped settings (existence proof on a second, independent history)", stable_hi["evidence"]["classification"] == "HIGH" and X.high_is_sound(X.summarise(stable_hi)))

    # ------------------------------------------------------------------------------------------------ [6] candidates
    section("[6] candidate corrections, on the same data (typical regime): shipped 21/42, 28/56, 42/84, clear-day-count windows, 5 clear days required, absolute-shift block detector (experimental)")
    CAND = {"shipped": "status", "28/56 days": "c28", "42/84 days": "c42", "clear-day windows": "k3", ">=5 clear days": "k5", "abs block 0.15": "b15", "abs block 0.25": "b25"}
    res6: dict[str, dict] = {}
    for label, key in CAND.items():
        o = outcomes(ROWS[("typical", "seasonal")], key)
        s = outcomes(ROWS[("typical", "stable")], key)
        res6[label] = {"seasonal": o, "stable": s}
        print(f"  {label:18s} PASS {o['PASS']:2d} % FAIL {o['FAIL']:2d} % NP {o['NP']:2d} %  | stable scene: PASS {s['PASS']:2d} % FAIL (false) {s['FAIL']:2d} % NP {s['NP']:2d} %  "
              f"| {o['n_change']} change days: caught {o['chg_FAIL']}, missed {o['chg_PASS']}, not proven {o['chg_NP']}")
    ship = res6["shipped"]
    check("no candidate raises the season PASS share by more than 10 points over the shipped windows on the seasonal scene or on the stable scene",
          all(v["seasonal"]["PASS"] <= ship["seasonal"]["PASS"] + 10 and v["stable"]["PASS"] <= ship["stable"]["PASS"] + 10 for v in res6.values()), str(res6))
    check("no candidate catches more of the planted changes than the shipped windows (safety (i)), so none is recommended",
          all(v["seasonal"]["chg_FAIL"] <= ship["seasonal"]["chg_FAIL"] for k, v in res6.items() if k != "shipped"), str({k: v["seasonal"]["chg_FAIL"] for k, v in res6.items()}))
    check("no free lunch: no candidate flags a stable scene 10 points less often than the shipped one while still catching 80 % of the planted changes the shipped one catches",
          all(not (v["stable"]["FAIL"] <= ship["stable"]["FAIL"] - 10 and v["seasonal"]["chg_FAIL"] >= 0.8 * ship["seasonal"]["chg_FAIL"]) for k, v in res6.items() if k != "shipped"),
          str({k: (v["stable"]["FAIL"], v["seasonal"]["chg_FAIL"]) for k, v in res6.items()}))
    check("every candidate keeps missing evidence NOT PROVEN: a paired INSUFFICIENT_DATA never gives a PASS under any window",
          all(not (r.get(k + "_rec") and not X.paired_conclusive(r[k + "_rec"]) and r[k] == "PASS") for rows_ in (ROWS[("typical", "seasonal")], ROWS[("typical", "stable")]) for r in rows_ for k in ("c28", "c42", "k3")))
    check("the recorded detector verdicts reproduce the recorded season status of every decision day (the tables are built from the shipped rule, nothing re-derived)",
          all(r["status"] == X.season_status({n: v["block"] for n, v in r["rec"].items()}, {n: {"verdict": v["paired"]} for n, v in r["rec"].items()})["status"] for r in ROWS[("typical", "seasonal")]))
    check("the experimental clear-day windowing chose a window longer than 21 days on some decision days and used the longest window on none-found days only (no hidden shortening)",
          any((r["k3_w"] or 0) > 21 for r in ROWS[("typical", "seasonal")]) and all((r["k3_w"] is None) or r["k3_w"] in X.EXPERIMENTAL_WINDOWS for r in ROWS[("typical", "seasonal")]))
    check("the shipped thresholds are untouched by the whole study", R.PROPOSED["paired_window_days"] == 21 and R.PROPOSED["paired_lookback_days"] == 42 and R.PROPOSED["season_lookback_days"] == 21
          and R.PROPOSED["min_validated_days"] == 60 and R.PROPOSED["max_false_go"] == 0 and R.PROPOSED["max_median_daily_error_pct"] == 15.0 and R.PROPOSED["p10_min_coverage"] == 0.90)

    # ------------------------------------------------------------------------------------------------ --full-legacy
    if FULL_LEGACY:
        section("[6b] --full-legacy: the wide sweep with the superseded detectors")
        MONTHS = ["%02d" % m for m in range(1, 13)]
        tf = time.time()
        full_out: dict = {}
        for reg in ("typical", "sunny", "dull"):
            st = SITES[(reg, "seasonal")]
            with X.AtlasMemo(st["samples"]):
                for sg in X.SIGMAS:
                    src = C.forecast_sources(st["base_kwh"], sg)
                    sm = {D: X.summarise(X.assess_day(st, src, D)) for D in DAYS14}
                    hi = [D for D, s in sm.items() if s["class"] == "HIGH"]
                    bc = Counter(k for s in sm.values() for k in s["blocking"])
                    fc = Counter(k for s in sm.values() for k in s["failed"])
                    npc = Counter(k for s in sm.values() for k in s["not_proven"])
                    ready_ = [D for D, s in sm.items() if all(v == "PASS" for k, v in s["status"].items() if k != "no_leaf_season_shift")]
                    chg = [D for D in sm if abs(X.leaf_change(st, D)) >= X.PLANTED_CHANGE]
                    sound = all(X.high_is_sound(s) and X.unproven_never_high(s) for s in sm.values())
                    print(f"  {reg} sigma {sg:.2f}: HIGH {len(hi)}/{len(sm)} days in months {sorted({d.strftime('%Y-%m') for d in hi})}; blocking {dict(bc.most_common(6))}; failed {dict(fc.most_common(4))}; "
                          f"not proven {dict(npc.most_common(3))}; all other criteria pass on {len(ready_)} days; HIGH on planted-change days {sum(1 for D in chg if D in hi)}/{len(chg)}; sound {sound}")
                    bysea = {sea: Counter(k for D, s in sm.items() if X.season_of(D) == sea for k in s["blocking"]).most_common(3) for sea in SEASONS}
                    bymon = []
                    for m_ in range(1, 13):
                        dm = [D for D in sm if D.month == m_]
                        cm = Counter(k for D in dm for k in sm[D]["blocking"]).most_common(3)
                        bymon.append("%02d %dH/%dd %s" % (m_, sum(1 for D in dm if D in hi), len(dm), ",".join("%s=%d" % (k, c) for k, c in cm)))
                    print("      by month (HIGH/decision days, top blockers): " + "; ".join(bymon))
                    n_sea = {sea: sum(1 for D in sm if X.season_of(D) == sea) for sea in SEASONS}
                    print("      by season (days; HIGH; top blockers): " + "; ".join(f"{sea} {n_sea[sea]}d {sum(1 for D in hi if X.season_of(D) == sea)}H {bysea[sea]}" for sea in SEASONS))
                    full_out[(reg, sg)] = {"high": len(hi), "n": len(sm), "sound": sound}
        for reg in ("typical", "sunny", "dull"):
            stb = SITES[(reg, "stable")]
            src = C.forecast_sources(stb["base_kwh"], 0.15)
            with X.AtlasMemo(stb["samples"]):
                sm = {D: X.summarise(X.assess_day(stb, src, D)) for D in DAYS14}
            hi = [D for D, s in sm.items() if s["class"] == "HIGH"]
            bc = Counter(k for s in sm.values() for k in s["blocking"])
            print(f"  {reg} STABLE evergreen scene sigma 0.15: HIGH {len(hi)}/{len(sm)} days in months {sorted({d.strftime('%Y-%m') for d in hi})}; blocking {dict(bc.most_common(5))}")
            if reg == "typical":
                for label, key in CAND.items():
                    if key == "status":
                        continue
                    n_ok = sum(1 for D, r in zip(DAYS14, ROWS[(reg, 'stable')]) if all(v == "PASS" for k, v in sm[D]["status"].items() if k != "no_leaf_season_shift") and r[key] == "PASS")
                    print(f"      candidate {label}: HIGH would be reached on {n_ok} of {len(sm)} stable-scene days (every other criterion PASS and the candidate season criterion PASS)")
        print("  -- density, false detections and detection power, 4 weather seeds per regime, weekly decision days --")
        for reg in ("typical", "sunny", "dull"):
            pool_s, pool_t, pool_b = [], [], []
            for off in range(4):
                seed = C.REGIME_SEEDS[reg] + off
                a = C.build_site(reg, seed=seed)
                b = C.build_site(reg, leaf=1.0, seed=seed)
                pool_s += season_rows(a, DAYS7, candidates=(reg == "typical"))
                pool_t += season_rows(b, DAYS7, candidates=(reg == "typical"))
                if reg == "typical":
                    pool_b += season_rows(C.build_site(reg, leaf=0.0, seed=seed), DAYS7, candidates=False)
            dn = density(pool_s)
            print(f"  {reg}: pooled {dn['all']['n']} decision days; paired conclusive on both arrays " + ", ".join(f"{s} {dn[s]['paired_ok']} %" for s in SEASONS + ('all',))
                  + f"; block conclusive {dn['all']['block_ok']} %; short of common cells {dn['all']['few_common']} %, short of shaded {dn['all']['few_shaded']} % of array-days; "
                  + "median common/shaded by season " + ", ".join(f"{s} {dn[s]['med_common']}/{dn[s]['med_shaded']}" for s in SEASONS) + f" (need {MINC}/{MINS}); block n {dn['all']['med_block_n']} (need {BLOCK_MIN}); "
                  + "clear days per window by season " + ", ".join(f"{s} {dn[s]['clear_early']}/{dn[s]['clear_late']}" for s in SEASONS))
            ds = detect_share(pool_t)
            o, so = outcomes(pool_s), outcomes(pool_t)
            ch_by = {"fall": [r for r in pool_s if r["change"] <= -X.PLANTED_CHANGE], "out": [r for r in pool_s if r["change"] >= X.PLANTED_CHANGE]}
            print(f"      stable scene: detection on {ds['either']} % of days (paired {ds['paired']} %, block {ds['block']} %), season PASS {so['PASS']} %, NOT PROVEN {so['NP']} %; "
                  f"seasonal scene: PASS {o['PASS']} / FAIL {o['FAIL']} / NP {o['NP']} %; planted-change days {o['n_change']}: caught {o['chg_FAIL']}, missed {o['chg_PASS']}, not proven {o['chg_NP']}; "
                  + "; ".join(f"leaf {k} ({len(v)} days): caught {sum(1 for r in v if r['status'] == 'FAIL')}, missed {sum(1 for r in v if r['status'] == 'PASS')}" for k, v in ch_by.items()))
            trn = [r for r in pool_s if r["trans"]]
            print(f"      canopy in transition on the decision day ({len(trn)} days): caught (FAIL) {sum(1 for r in trn if r['status'] == 'FAIL')}, missed (PASS) {sum(1 for r in trn if r['status'] == 'PASS')}, "
                  f"not proven {sum(1 for r in trn if r['status'] == 'INSUFFICIENT_DATA')}")
            if reg == "typical":
                db = detect_share(pool_b)
                print(f"      stable BARE-tree scene: detection on {db['either']} % of days (paired {db['paired']} %, block {db['block']} %), both quiet {db['quiet']} %")
                for label, key in CAND.items():
                    a_, b_ = outcomes(pool_s, key), outcomes(pool_t, key)
                    print(f"      candidate {label:18s}: seasonal PASS {a_['PASS']} FAIL {a_['FAIL']} NP {a_['NP']} %; change days caught {a_['chg_FAIL']}/{a_['n_change']} missed {a_['chg_PASS']}; stable PASS {b_['PASS']} false FAIL {b_['FAIL']} NP {b_['NP']} %")
        print("  -- the same detectors on a 5-MINUTE record (what a kept 5-minute series would give instead of hourly means), weekly decision days, one seed per regime --")
        for reg in ("typical", "dull"):
            r5 = season_rows(C.build_site(reg, step_s=300), DAYS7, candidates=False)
            t5 = season_rows(C.build_site(reg, leaf=1.0, step_s=300), DAYS7, candidates=False)
            dn, ds, o, so = density(r5), detect_share(t5), outcomes(r5), outcomes(t5)
            print(f"  {reg} 5-minute: paired conclusive on both arrays {dn['all']['paired_ok']} % ({', '.join('%s %d' % (sea, dn[sea]['paired_ok']) for sea in SEASONS)}), block conclusive {dn['all']['block_ok']} %; "
                  f"stable scene: detection on {ds['either']} % (paired {ds['paired']} %, block {ds['block']} %), season PASS {so['PASS']} / FAIL {so['FAIL']} / NOT PROVEN {so['NP']} %; "
                  f"seasonal scene: PASS {o['PASS']} / FAIL {o['FAIL']} / NP {o['NP']} %; planted-change days {o['n_change']}: caught {o['chg_FAIL']}, missed {o['chg_PASS']}, not proven {o['chg_NP']}")
        print(f"  --full took {time.time() - tf:.0f} s")

LEGACY_CTX.__exit__(None, None, None)      # from here on the SHIPPED (redesigned) detectors


def new_tally(rows_s: list[dict], rows_t: list[dict]) -> dict:
    """The redesign's acceptance numbers for one regime: rows_s = the seasonal scene, rows_t = the stable scene (decision days of season_rows)."""
    chg = [r for r in rows_s if abs(r["change"]) >= X.PLANTED_CHANGE]
    cls = Counter(X.catch_class(r["rec"], r["change"]) for r in chg)
    grad = [r for r in rows_s if 0.3 <= abs(r["change"]) < X.PLANTED_CHANGE]
    gcl = Counter(X.catch_class(r["rec"], r["change"]) for r in grad)
    mov = [r for r in rows_s if abs(r["change"]) >= 0.3]
    trn = [r for r in rows_s if r["trans"]]
    return {"n": len(rows_s), "false_flag": pct(sum(X.detection(r["rec"]) for r in rows_t), len(rows_t)), "stable_pass": pct(sum(r["status"] == "PASS" for r in rows_t), len(rows_t)),
            "stable_np": pct(sum(r["status"] == "INSUFFICIENT_DATA" for r in rows_t), len(rows_t)), "n_change": len(chg), "caught": cls["caught"], "wrong": cls["wrong"], "quiet": cls["quiet"],
            "not_proven": cls["not_proven"], "n_grad": len(grad), "g_caught": gcl["caught"], "g_wrong": gcl["wrong"], "g_quiet": gcl["quiet"], "n_move": len(mov),
            "move_pass": sum(r["status"] == "PASS" for r in mov), "n_trans": len(trn), "trans_pass": sum(r["status"] == "PASS" for r in trn)}


if not QUICK:
    # ------------------------------------------------------------------------------------------------ [7] the redesigned detectors
    section("[7] the REDESIGNED season detectors (shipped code, shipped thresholds) on the same decision days: false flags, direction, quiet claims in a transition, HIGH")
    NEW: dict[tuple[str, str], list[dict]] = {}
    t7 = time.time()
    for key, st_ in SITES.items():
        with X.AtlasMemo(st_["samples"]):
            NEW[key] = season_rows(st_, DAYS14, candidates=False)
    print(f"  {len(NEW)} scenes x {len(DAYS14)} decision days in {time.time() - t7:.0f} s")
    NT = {reg: new_tally(NEW[(reg, "seasonal")], NEW[(reg, "stable")]) for reg in ("typical", "sunny", "dull")}
    for reg, v in NT.items():
        print(f"  {reg}: stable scene flagged on {v['false_flag']} % of days (season PASS {v['stable_pass']} %, NOT PROVEN {v['stable_np']} %; superseded detectors flagged {fa[reg]['either']} %); "
              f"planted-change days {v['n_change']}: correct direction {v['caught']}, wrong direction {v['wrong']}, quiet {v['quiet']}, not proven {v['not_proven']}; "
              f"gradual (0.3-0.5) {v['n_grad']}: correct {v['g_caught']}, wrong {v['g_wrong']}, quiet {v['g_quiet']}; days with a canopy movement of 0.3 or more {v['n_move']}: season PASS on {v['move_pass']}")
    check("the redesigned detectors flag a STABLE scene on at most 10 % of the decision days in every regime (the superseded ones flagged 30 % or more)",
          all(v["false_flag"] <= 10 for v in NT.values()) and all(fa[r]["either"] >= 30 for r in fa), str(NT))
    check("the season criterion never PASSes on a day with a canopy movement of 0.3 or more within the lookback (no quiet claim in a transition), in every regime", all(v["move_pass"] == 0 for v in NT.values()), str(NT))
    check("a detection on a planted-change day is never in the wrong direction (leaf fall: UP, leaf-out: DOWN), and no planted change is passed quietly", all(v["wrong"] == 0 and v["quiet"] == 0 for v in NT.values()), str(NT))
    check("a day whose evidence is incomplete is NOT PROVEN, never a PASS: every PASS day has both detectors conclusive and quiet on every array",
          all(r["status"] != "PASS" or X.season_ok(r["rec"]) for rows_ in NEW.values() for r in rows_))
    # HIGH on the same days (typical regime, 15 % forecast error), shipped detectors
    NSUM: dict[date, dict] = {}
    NSUM_STABLE: dict[date, dict] = {}
    t7 = time.time()
    with X.AtlasMemo(SITE["samples"]):
        for D in DAYS14:
            NSUM[D] = X.summarise(X.assess_day(SITE, SRC15, D))
    stb = SITES[("typical", "stable")]
    SRC15_STABLE = C.forecast_sources(stb["base_kwh"], 0.15)
    with X.AtlasMemo(stb["samples"]):
        for D in DAYS14:
            NSUM_STABLE[D] = X.summarise(X.assess_day(stb, SRC15_STABLE, D))
    print(f"  HIGH runs in {time.time() - t7:.0f} s")
    n_high = [D for D, s in NSUM.items() if s["class"] == "HIGH"]
    n_high_stable = [D for D, s in NSUM_STABLE.items() if s["class"] == "HIGH"]
    n_block = Counter(k for s in NSUM_STABLE.values() for k in s["blocking"])
    ready_stable = [D for D, s in NSUM_STABLE.items() if all(v == "PASS" for k, v in s["status"].items() if k != "no_leaf_season_shift")]
    print(f"  typical seasonal scene: HIGH on {len(n_high)} of {len(NSUM)} days {[str(d) for d in n_high]}; stable scene: HIGH on {len(n_high_stable)} of {len(NSUM_STABLE)} days "
          f"{[str(d) for d in n_high_stable]}; blockers on the stable scene {dict(n_block.most_common(5))}; days on which every OTHER criterion passes: {len(ready_stable)}")
    mv_high = [D for D in NSUM if abs(X.leaf_change(SITE, D)) >= 0.3 and NSUM[D]["class"] == "HIGH"]
    check("FIXED (was the KNOWN OPEN ISSUE of the reference run: HIGH on 2026-04-25 with the canopy at leaf share 0.45): HIGH is never reached on a day with a canopy movement of 0.3 or more, "
          "and 2026-04-25 is not HIGH", not mv_high and NSUM[date(2026, 4, 25)]["class"] != "HIGH", str(mv_high))
    check("every HIGH day of the redesigned run is sound (all 13 criteria PASS, both detectors conclusive and quiet) and missing evidence is never HIGH",
          all(X.high_is_sound(s) and X.unproven_never_high(s) for s in list(NSUM.values()) + list(NSUM_STABLE.values())))
    check("the shipped thresholds are untouched by the redesign", R.PROPOSED["paired_window_days"] == 21 and R.PROPOSED["paired_lookback_days"] == 42 and R.PROPOSED["season_lookback_days"] == 21
          and R.PROPOSED["min_validated_days"] == 60 and R.PROPOSED["max_false_go"] == 0 and R.PROPOSED["max_median_daily_error_pct"] == 15.0 and R.PROPOSED["p10_min_coverage"] == 0.90)

    # ------------------------------------------------------------------------------------------------ [8] --full, redesigned detectors
    if FULL:
        section("[8] --full: the wide sweep with the REDESIGNED detectors (design set: the study's own weather seeds, regimes and tree geometry)")
        tf = time.time()
        for reg in ("typical", "sunny", "dull"):
            st = SITES[(reg, "seasonal")]
            with X.AtlasMemo(st["samples"]):
                for sg in X.SIGMAS:
                    src = C.forecast_sources(st["base_kwh"], sg)
                    sm = {D: X.summarise(X.assess_day(st, src, D)) for D in DAYS14}
                    hi = [D for D, s in sm.items() if s["class"] == "HIGH"]
                    bc = Counter(k for s in sm.values() for k in s["blocking"])
                    print(f"  {reg} sigma {sg:.2f}: HIGH {len(hi)}/{len(sm)} days; blocking {dict(bc.most_common(5))}; sound {all(X.high_is_sound(s) and X.unproven_never_high(s) for s in sm.values())}; "
                          f"HIGH on days with a canopy movement of 0.3 or more: {sum(1 for D in hi if abs(X.leaf_change(st, D)) >= 0.3)}")
        for reg in ("typical", "sunny", "dull"):
            stb_ = SITES[(reg, "stable")]
            src = C.forecast_sources(stb_["base_kwh"], 0.15)
            with X.AtlasMemo(stb_["samples"]):
                sm = {D: X.summarise(X.assess_day(stb_, src, D)) for D in DAYS14}
            hi = [D for D, s in sm.items() if s["class"] == "HIGH"]
            rd = [D for D, s in sm.items() if all(v == "PASS" for k, v in s["status"].items() if k != "no_leaf_season_shift")]
            sp = sum(1 for s in sm.values() if s["status"]["no_leaf_season_shift"] == "PASS")
            print(f"  {reg} STABLE scene sigma 0.15: HIGH {len(hi)}/{len(sm)} days in months {sorted({d.strftime('%Y-%m') for d in hi})}; season PASS {sp}/{len(sm)}; other criteria all pass on {len(rd)} days; "
                  f"HIGH on {sum(1 for D in rd if sm[D]['class'] == 'HIGH')} of them")
        print("  -- 4 weather seeds per regime, weekly decision days (DESIGN set) --")
        for reg in ("typical", "sunny", "dull"):
            pool_s, pool_t = [], []
            for off in range(4):
                seed = C.REGIME_SEEDS[reg] + off
                a_, b_ = C.build_site(reg, seed=seed), C.build_site(reg, leaf=1.0, seed=seed)
                with X.AtlasMemo(a_["samples"]):
                    pool_s += season_rows(a_, DAYS7, candidates=False)
                with X.AtlasMemo(b_["samples"]):
                    pool_t += season_rows(b_, DAYS7, candidates=False)
            v = new_tally(pool_s, pool_t)
            print(f"  {reg} HOURLY pooled {v['n']} days: stable false flag {v['false_flag']} %, season PASS {v['stable_pass']} %, NOT PROVEN {v['stable_np']} %; planted change {v['n_change']}: "
                  f"correct {v['caught']}, wrong {v['wrong']}, quiet {v['quiet']}, not proven {v['not_proven']}; gradual {v['n_grad']}: correct {v['g_caught']}, wrong {v['g_wrong']}, quiet {v['g_quiet']}; "
                  f"movement >= 0.3 on {v['n_move']} days: season PASS on {v['move_pass']}; canopy in transition {v['n_trans']}: PASS on {v['trans_pass']}")
        print("  -- 5-MINUTE records, biweekly decision days, one seed per regime --")
        for reg in ("typical", "dull"):
            a5, b5 = C.build_site(reg, step_s=300), C.build_site(reg, leaf=1.0, step_s=300)
            rs_ = season_rows(a5, DAYS14, candidates=False)
            rt_ = season_rows(b5, DAYS14, candidates=False)
            v = new_tally(rs_, rt_)
            print(f"  {reg} 5-MINUTE {v['n']} days: stable false flag {v['false_flag']} %, season PASS {v['stable_pass']} %, NOT PROVEN {v['stable_np']} %; planted change {v['n_change']}: "
                  f"correct {v['caught']}, wrong {v['wrong']}, quiet {v['quiet']}, not proven {v['not_proven']}; movement >= 0.3 on {v['n_move']} days: season PASS on {v['move_pass']}")
        print(f"  --full took {time.time() - tf:.0f} s")

print("")
print(f"total {time.time() - T0:.0f} s")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASSED")
