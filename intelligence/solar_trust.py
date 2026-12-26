"""The strict HIGH solar-confidence test (work item D4; ADVICE ONLY, never applied).

Why it exists. The "HIGH" label the PV forecast publishes today (pv.py) measures how much data there is, not how right the forecast
was: seven forecast pairs and eight residual days already give it. Nothing that moves energy for money may rest on that label. This
module is the real test. It answers one question, "has this forecast EARNED the right to be trusted for a decision that sells
battery energy?", with HIGH only when every one of nine tests (H1 to H9 of the 23 Dec surplus-first specification) passes. A test
that cannot be run for lack of evidence is INSUFFICIENT_DATA, which is NOT HIGH. One missing item is never made up for by a good
price or a lower permission.

Pure: no clock, no file, no network; every day is an argument. The scored days come from the forecast-as-issued record
(solar_record.py) and the would-have-dumped grades (would_dump.py), never from a forecast issued after the day.

The nine tests (thresholds are PROPOSED, not owner values; the ones shared with the offline report tools/shade_report.py are pinned
equal to its PROPOSED block by a test, so the two cannot drift apart):

  H1  scored days of the SAME leaf season                      at least 60
  H2  the cautious (p10) bound held on                          at least 90 % of days, and the one-sided 95 % Wilson lower bound at least 80 %
  H3  the middle forecast: median whole-day error (upper 95 % bound) at most 15 %, and the median actual / forecast between 0.80 and 1.25
  H4  better than "same as lately" (persistence): error at most 0.9 x persistence over the newest 14 comparable days, at least 8 of them,
      and those days must be recent: all inside the last 21 calendar days (a notebook that stopped months ago proves nothing now)
  H5  today's decision day: forecast at most 18 h old, two sources that agree within 25 %, no rain or heavy cloud expected
  H6  tree shade unchanged on every roof section (verdicts supplied by the shade tools) and at least 90 % of the sun path known
  H7  at least 60 same-season days on which solar was NOT held back (at most 20 % of daylight hours), with a REAL held-back signal
  H8  no wrong "go" on the surplus question itself: 0 wrong in at least 10 graded go decisions (stage 2), at least 29 (stage 3), and at
      most 10 percent of the go decisions older than 2 days may still be ungraded (missing grades are not invisible)
  H9  the house-use forecast is honest: its planning (p90) value held on at least 90 % of the newest 30 days, at least 20 of them, all
      inside the last 45 calendar days

Review points built in (adversarial review of 23 Dec, M1 to M3, M14):
  M1  the chance that a perfectly honest forecast passes a coverage or zero-wrong test is computed and published (pass_chance), so the
      owner can see that a good forecast may still fail. A wrong go blocks HIGH for the WHOLE rolling window of go_window_days (365 days): the
      zero-wrong rule counts every wrong go in that window, so the shorter 30-day cooldown first proposed adds nothing and is only a lower bound
      that is kept in the thresholds. If the owner prefers a shorter block after a wrong go, that is a decision for the owner, not a quiet change.
  M2  H4 also passes when persistence is itself excellent and the forecast is no worse than it by more than a tenth (a clear spell makes
      "same as lately" nearly perfect, which would otherwise make H4 impossible exactly when a Dump is useful).
  M3  a wrong go is a go whose result, worked out next day with the real sun and house use, lost money or crossed the reserve line
      (would_dump.grade_record); a go whose surplus was real but whose result lost money is wrong.
  M14 days of the same leaf season in an EARLIER year count (the season label ignores the year); a season change (leaf-out, leaf-fall)
      restarts nothing by itself but makes the decision day's own season the one that is counted.

Decisions left to the owner (recorded, not made here): whether earlier years count (they do, here); the thresholds above.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Mapping, Sequence

TRUST_VERSION = "intel-solar-trust-0.1.0"

HIGH = "HIGH"
NOT_HIGH = "NOT_HIGH"
PASS = "PASS"
FAIL = "FAIL"
INSUFFICIENT = "INSUFFICIENT_DATA"

LEAF_ON = "LEAF_ON"
LEAF_OFF = "LEAF_OFF"
TRANSITION = "TRANSITION"

CRITERIA = ("H1_scored_days", "H2_p10_held", "H3_middle_error_and_bias", "H4_beats_persistence", "H5_decision_day", "H6_shade_unchanged",
            "H7_unclipped_days", "H8_no_wrong_go", "H9_house_use_honest")

# PROPOSED, for the owner. The first block mirrors intelligence/tools/shade_report.PROPOSED for the keys they share (pinned by a test).
PROPOSED = {
    "min_validated_days": 60,
    "p10_min_coverage": 0.90,
    "p10_wilson_lower_min": 0.80,
    "max_median_daily_error_pct": 15.0,
    "max_forecast_age_h": 18.0,
    "max_source_disagreement_pct": 25.0,
    "min_path_coverage": 0.90,
    "uncurtailed_share_max": 0.20,
    "bias_ratio_low": 0.80,
    "bias_ratio_high": 1.25,
    # new in this module
    "persistence_days": 14,
    "persistence_min_days": 8,
    "persistence_margin": 0.9,
    "persistence_excellent_pct": 8.0,        # M2: persistence MAE at most this share of the mean actual counts as excellent
    "persistence_excellent_tolerance": 1.10,  # M2: then the forecast may be at most this much worse than persistence
    "go_min_stage2": 10,
    "go_min_stage3": 29,
    "go_window_days": 365,
    "miss_cooldown_days": 30,                # M1: a lower bound only: the 365-day window above already blocks HIGH for a year after a wrong go
    "persistence_span_days": 21,             # SC-3: the newest comparable days of H4 must all lie inside this many calendar days before today
    "house_span_days": 45,                   # SC-3: the days of H9 must all lie inside this many calendar days before today
    "ungraded_go_grace_days": 2,             # SC-3: a go is given this long to be graded (the grade is worked out the next day)
    "ungraded_go_share_max": 0.10,           # SC-3: at most this share of the go decisions in the window may be old and still ungraded
    "error_cap_pct": 1000.0,                 # SC-7: a day with zero actual sun against a forecast of some is counted as this very large error
    "house_days": 30,
    "house_min_days": 20,
    "house_p90_held_min": 0.90,
    "leaf_on_from": (5, 15),                 # PROPOSED from the repository's synthetic model; the site's real dates are not known
    "leaf_on_to": (10, 10),
    "leaf_off_from": (11, 10),
    "leaf_off_to": (4, 15),
}
Z95_ONE_SIDED = 1.645


def leaf_season_of(day: date, thresholds: Mapping | None = None) -> str:
    """LEAF_ON, LEAF_OFF or TRANSITION for a calendar day (the label ignores the year)."""
    t = {**PROPOSED, **(dict(thresholds) if thresholds else {})}
    md = (day.month, day.day)
    if tuple(t["leaf_on_from"]) <= md <= tuple(t["leaf_on_to"]):
        return LEAF_ON
    if md >= tuple(t["leaf_off_from"]) or md <= tuple(t["leaf_off_to"]):
        return LEAF_OFF
    return TRANSITION


def _num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _pos(v: object) -> bool:
    return _num(v) and v > 0


def _nonneg(v: object) -> bool:
    return _num(v) and v >= 0


def wilson_lower(successes: int, n: int, z: float = Z95_ONE_SIDED) -> float:
    """One-sided lower confidence bound of a proportion (Wilson score), the same formula as tools/shade_report.wilson_lower."""
    if n <= 0:
        return 0.0
    p = successes / n
    d = 1.0 + z * z / n
    centre = p + z * z / (2 * n)
    return max(0.0, (centre - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d)


def median(xs: Sequence[float]) -> float:
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def median_upper_bound(xs: Sequence[float], conf: float = 0.95) -> float | None:
    """Distribution-free upper confidence bound of the median (order statistic), the same as tools/shade_report.median_upper_bound."""
    s = sorted(xs)
    n = len(s)
    acc = 0.0
    for k in range(n):
        acc += math.comb(n, k) / 2 ** n
        if acc >= conf:
            return s[k + 1] if k + 1 < n else None
    return None


def pass_chance(n: int, p_true: float, min_coverage: float | None = None, wilson_min: float | None = None) -> float:
    """M1: the chance that a forecast whose cautious bound REALLY holds on a share `p_true` of days passes the H2 coverage test on n scored
    days. Published so the owner can see how often an honest forecast still fails (for example a true 95 % bound at 60 days)."""
    mc = PROPOSED["p10_min_coverage"] if min_coverage is None else min_coverage
    wm = PROPOSED["p10_wilson_lower_min"] if wilson_min is None else wilson_min
    if n <= 0 or not 0.0 <= p_true <= 1.0:
        return 0.0
    tot = 0.0
    for k in range(n + 1):
        if k / n >= mc - 1e-12 and wilson_lower(k, n) >= wm - 1e-12:
            tot += math.comb(n, k) * (p_true ** k) * ((1 - p_true) ** (n - k))
    return min(1.0, tot)


def pass_chance_zero_wrong(n: int, p_right: float) -> float:
    """M1: the chance that n go decisions that are each right with probability `p_right` are ALL right (the H8 test)."""
    return 0.0 if n <= 0 or not 0.0 <= p_right <= 1.0 else p_right ** n


# ---------------------------------------------------------------------------------------------------------------------
# inputs
# ---------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class ScoredDay:
    """One past day, scored from the forecast AS IT WAS ISSUED. None = not measured (never a guess)."""
    day: date
    leaf_season: str | None = None
    forecast_p50_kwh: float | None = None       # the plan's own middle forecast, as issued before the day
    forecast_p10_kwh: float | None = None       # its cautious bound, as issued
    actual_kwh: float | None = None
    persistence_kwh: float | None = None        # "same as lately", computed from data before the day
    curtailed_share: float | None = None        # share of daylight hours with solar held back; None = no signal that day
    go: bool | None = None                      # the surplus model said go that day
    go_wrong: bool | None = None                # the next-day grade: the go was wrong (None = no go, or not yet graded)
    load_p90_kwh: float | None = None
    load_actual_kwh: float | None = None


@dataclass(frozen=True)
class DecisionDay:
    """The decision day's own conditions (H5, H6). None = unread = INSUFFICIENT_DATA."""
    season: str | None = None
    forecast_age_h: float | None = None
    sources_kwh: tuple[float, ...] = ()
    rain_or_heavy_cloud: bool | None = None
    shade_no_change: bool | None = None         # every roof section: block detector no_change AND paired NO_CHANGE
    path_coverage: float | None = None          # share of the day's sun path the shade atlas has learned (lowest section)


@dataclass(frozen=True)
class TrustVerdict:
    label: str                                  # HIGH only when every criterion passes
    stage: int
    criteria: Mapping[str, Mapping]
    failed: tuple[str, ...]                     # measured against the data
    not_proven: tuple[str, ...]                 # evidence missing
    first_blocker: str | None
    first_blocker_text: str | None
    notes: tuple[str, ...]
    n_days: int
    version: str = TRUST_VERSION

    @property
    def high(self) -> bool:
        return self.label == HIGH


def _c(status: str, value, threshold, detail: str) -> dict:
    return {"status": status, "value": value, "threshold": threshold, "detail": detail}


def _valid_day(d: object) -> bool:
    return isinstance(d, ScoredDay) and isinstance(d.day, date)


# ---------------------------------------------------------------------------------------------------------------------
# the test
# ---------------------------------------------------------------------------------------------------------------------

def assess(days: Sequence[ScoredDay], today: date, decision: DecisionDay | None = None, *, stage: int = 2,
           thresholds: Mapping | None = None) -> TrustVerdict:
    """HIGH or NOT_HIGH for the decision made on `today`. `days` are past days only: a day on or after `today` is ignored, so the
    decision never reads its own outcome. Never raises for a bad value: that day (or test) is simply not counted / not proven."""
    t = {**PROPOSED, **(dict(thresholds) if thresholds else {})}
    if stage not in (2, 3):
        raise ValueError("stage is 2 or 3")
    dd = decision if isinstance(decision, DecisionDay) else DecisionDay()
    past = sorted((d for d in days if _valid_day(d) and d.day < today), key=lambda d: d.day)
    seen: set[date] = set()
    uniq: list[ScoredDay] = []
    for d in past:                                   # one row per day: a repeated day is not counted twice (the first stands)
        if d.day not in seen:
            seen.add(d.day)
            uniq.append(d)
    past = uniq
    season = dd.season if dd.season in (LEAF_ON, LEAF_OFF) else None
    same = [d for d in past if season is not None and (d.leaf_season or leaf_season_of(d.day, t)) == season]
    cr: dict[str, dict] = {}
    notes: list[str] = []
    need = int(t["min_validated_days"])

    # ---- H1 ---------------------------------------------------------------------------------------------------------
    scored = [d for d in same if _nonneg(d.actual_kwh) and _pos(d.forecast_p50_kwh)]
    if season is None:
        cr[CRITERIA[0]] = _c(INSUFFICIENT, 0, need, "the decision day's leaf season is unknown or in transition: the count of same-season days restarts")
    else:
        cr[CRITERIA[0]] = _c(PASS if len(scored) >= need else INSUFFICIENT, len(scored), need,
                             f"{len(scored)} scored days of the same leaf season ({season}) from forecasts as issued")
    enough = cr[CRITERIA[0]]["status"] == PASS

    # ---- H2 ---------------------------------------------------------------------------------------------------------
    p10_days = [d for d in scored if _nonneg(d.forecast_p10_kwh)]
    if not enough or len(p10_days) < need:
        cr[CRITERIA[1]] = _c(INSUFFICIENT, None, t["p10_min_coverage"], f"{len(p10_days)} days with a cautious bound, need {need}")
    else:
        held = sum(1 for d in p10_days if d.actual_kwh >= d.forecast_p10_kwh)
        cov, wl = held / len(p10_days), wilson_lower(held, len(p10_days))
        ok = cov >= t["p10_min_coverage"] and wl >= t["p10_wilson_lower_min"]
        cr[CRITERIA[1]] = _c(PASS if ok else FAIL, {"coverage": round(cov, 3), "wilson_lower": round(wl, 3), "n": len(p10_days)},
                             {"coverage": t["p10_min_coverage"], "wilson_lower": t["p10_wilson_lower_min"]},
                             f"the cautious bound held on {held} of {len(p10_days)} days")
        notes.append("M1: a bound that really holds on 95 percent of days passes H2 at %d days about %.0f percent of the time; one that holds on 98 percent, about %.0f percent"
                     % (len(p10_days), 100 * pass_chance(len(p10_days), 0.95), 100 * pass_chance(len(p10_days), 0.98)))

    # ---- H3 ---------------------------------------------------------------------------------------------------------
    if not enough:
        cr[CRITERIA[2]] = _c(INSUFFICIENT, None, [t["max_median_daily_error_pct"], t["bias_ratio_low"], t["bias_ratio_high"]], "too few scored days")
    else:
        # SC-7: a day that made nothing against a forecast of some sun is a very large error (capped, so the number stays printable), never left out
        cap_e = float(t["error_cap_pct"])
        errs = [min(cap_e, 100.0 * abs(d.forecast_p50_kwh - d.actual_kwh) / d.actual_kwh) if d.actual_kwh > 0 else cap_e for d in scored]
        ratios = [d.actual_kwh / d.forecast_p50_kwh for d in scored]
        ub = median_upper_bound(errs) if len(errs) >= 2 else None
        med_ratio = median(ratios)
        if ub is None:
            cr[CRITERIA[2]] = _c(INSUFFICIENT, None, t["max_median_daily_error_pct"], "too few days for a confidence bound on the median error")
        else:
            ok = ub <= t["max_median_daily_error_pct"] and t["bias_ratio_low"] <= med_ratio <= t["bias_ratio_high"]
            cr[CRITERIA[2]] = _c(PASS if ok else FAIL, {"median_abs_pct_upper95": round(ub, 2), "median_actual_over_forecast": round(med_ratio, 3)},
                                 {"error_pct": t["max_median_daily_error_pct"], "ratio": [t["bias_ratio_low"], t["bias_ratio_high"]]},
                                 "whole-day error, percent of actual (upper 95 % bound of the median), and the bias of actual over forecast")

    # ---- H4 ---------------------------------------------------------------------------------------------------------
    # SC-3: the newest comparable days must also be RECENT by the calendar: a record that stopped months ago is not evidence for today
    span4 = int(t["persistence_span_days"])
    comp = [d for d in same if _nonneg(d.actual_kwh) and _pos(d.forecast_p50_kwh) and _nonneg(d.persistence_kwh)
            and (today - d.day).days <= span4][-int(t["persistence_days"]):]
    if len(comp) < int(t["persistence_min_days"]):
        cr[CRITERIA[3]] = _c(INSUFFICIENT, len(comp), int(t["persistence_min_days"]),
                             f"{len(comp)} comparable days against persistence in the last {span4} days, need {int(t['persistence_min_days'])}")
    else:
        mae_c = sum(abs(d.forecast_p50_kwh - d.actual_kwh) for d in comp) / len(comp)
        mae_p = sum(abs(d.persistence_kwh - d.actual_kwh) for d in comp) / len(comp)
        mean_act = sum(d.actual_kwh for d in comp) / len(comp)
        beat = mae_c <= t["persistence_margin"] * mae_p
        excellent = mean_act > 0 and mae_p <= t["persistence_excellent_pct"] / 100.0 * mean_act and mae_c <= t["persistence_excellent_tolerance"] * mae_p
        cr[CRITERIA[3]] = _c(PASS if (beat or excellent) else FAIL, {"mae_forecast_kwh": round(mae_c, 3), "mae_persistence_kwh": round(mae_p, 3), "n": len(comp)},
                             f"forecast error at most {t['persistence_margin']} x persistence",
                             "the forecast beat persistence" if beat else ("persistence is itself excellent and the forecast is no worse (review M2)"
                                                                         if excellent else "the forecast did not beat 'same as lately'"))

    # ---- H5 ---------------------------------------------------------------------------------------------------------
    miss5: list[str] = []
    bad5: list[str] = []
    if not _nonneg(dd.forecast_age_h):
        miss5.append("forecast age not supplied")
    elif dd.forecast_age_h > t["max_forecast_age_h"]:
        bad5.append(f"forecast {dd.forecast_age_h:.0f} h old")
    good = [x for x in dd.sources_kwh if _nonneg(x)]
    if len(good) < 2:
        miss5.append("two forecast sources are needed")
    else:
        mean = sum(good) / len(good)
        spread = 100.0 * (max(good) - min(good)) / mean if mean > 0 else float("inf")
        if spread > t["max_source_disagreement_pct"]:
            bad5.append(f"the two sources differ by {spread:.0f} percent")
    if dd.rain_or_heavy_cloud is None:
        miss5.append("rain or heavy-cloud flag not supplied")
    elif dd.rain_or_heavy_cloud:
        bad5.append("rain or heavy cloud expected")
    cr[CRITERIA[4]] = _c(FAIL if bad5 else (INSUFFICIENT if miss5 else PASS), None, "age, sources, weather",
                         "; ".join(bad5 + miss5) or "forecast recent, two sources agree, no rain or heavy cloud expected")

    # ---- H6 ---------------------------------------------------------------------------------------------------------
    if dd.shade_no_change is None or not _num(dd.path_coverage) or not 0.0 <= dd.path_coverage <= 1.0:
        cr[CRITERIA[5]] = _c(INSUFFICIENT, None, "no change on every roof section", "shade verdicts or path coverage not supplied")
    elif dd.shade_no_change is not True or dd.path_coverage < t["min_path_coverage"]:
        cr[CRITERIA[5]] = _c(FAIL, {"no_change": dd.shade_no_change, "coverage": dd.path_coverage}, "no change; coverage %.2f" % t["min_path_coverage"],
                             "a shade change was flagged or too little of the sun path is known")
    else:
        cr[CRITERIA[5]] = _c(PASS, {"no_change": True, "coverage": dd.path_coverage}, "no change; coverage %.2f" % t["min_path_coverage"],
                             "no shade change on any section and the sun path is known")

    # ---- H7 ---------------------------------------------------------------------------------------------------------
    signal_days = [d for d in same if _num(d.curtailed_share) and 0.0 <= d.curtailed_share <= 1.0]
    unclipped = [d for d in signal_days if d.curtailed_share <= t["uncurtailed_share_max"]]
    if not signal_days:
        cr[CRITERIA[6]] = _c(INSUFFICIENT, 0, need, "there is no real held-back signal yet (the 5-minute solar record has not run), so no day can count")
    else:
        cr[CRITERIA[6]] = _c(PASS if len(unclipped) >= need else INSUFFICIENT, len(unclipped), need,
                             f"{len(unclipped)} same-season days with at most {int(100 * t['uncurtailed_share_max'])} percent of daylight held back; "
                             "days with much wasted sun do not count here (review M2), so a very sunny season can delay this")

    # ---- H8 ---------------------------------------------------------------------------------------------------------
    need_go = int(t["go_min_stage3"] if stage == 3 else t["go_min_stage2"])
    lo = today - timedelta(days=int(t["go_window_days"]))
    graded = [d for d in past if d.go is True and d.go_wrong is not None and d.day >= lo]
    ungraded = [d for d in past if d.go is True and d.go_wrong is None and d.day >= lo]
    wrong = [d for d in graded if d.go_wrong]
    recent_wrong = [d for d in past if d.go is True and d.go_wrong is True and (today - d.day).days <= int(t["miss_cooldown_days"])]
    # SC-3: a go that is still ungraded long after its grade was due is invisible to the zero-wrong rule, so it is counted: too many of them
    # and the test is not proven (10 graded and 60 never graded must not read as 10 good decisions)
    old_ungraded = [d for d in ungraded if (today - d.day).days > int(t["ungraded_go_grace_days"])]
    ungraded_share = len(old_ungraded) / (len(graded) + len(old_ungraded)) if (graded or old_ungraded) else 0.0
    if wrong or recent_wrong:
        cr[CRITERIA[7]] = _c(FAIL, {"wrong": len(wrong), "graded": len(graded)}, 0,
                             f"{len(wrong)} wrong go decision(s) in the last {int(t['go_window_days'])} days; a wrong go blocks HIGH for the whole of those {int(t['go_window_days'])} days")
    elif ungraded_share > t["ungraded_go_share_max"] + 1e-12:
        cr[CRITERIA[7]] = _c(INSUFFICIENT, {"wrong": 0, "graded": len(graded), "ungraded_old": len(old_ungraded)}, need_go,
                             f"{len(old_ungraded)} go decisions older than {int(t['ungraded_go_grace_days'])} days were never graded (only {int(100 * t['ungraded_go_share_max'])} percent may be missing), "
                             f"so the {len(graded)} graded ones are not the whole story")
    elif len(graded) < need_go:
        cr[CRITERIA[7]] = _c(INSUFFICIENT, {"wrong": 0, "graded": len(graded)}, need_go,
                             f"{len(graded)} graded go decisions, stage {stage} needs {need_go}" + (f" ({len(ungraded)} more not yet graded)" if ungraded else ""))
        notes.append("M1: %d go decisions that are each right 95 percent of the time are all right %.0f percent of the time; 98 percent, %.0f percent"
                     % (need_go, 100 * pass_chance_zero_wrong(need_go, 0.95), 100 * pass_chance_zero_wrong(need_go, 0.98)))
    else:
        cr[CRITERIA[7]] = _c(PASS, {"wrong": 0, "graded": len(graded)}, need_go, f"{len(graded)} graded go decisions, none wrong")

    # ---- H9 ---------------------------------------------------------------------------------------------------------
    # SC-3: the newest days, and all of them inside a stated calendar span (the last 30 rows of a record that stopped last year are not "the last 30 days")
    span9 = int(t["house_span_days"])
    hd = [d for d in past if _pos(d.load_p90_kwh) and _nonneg(d.load_actual_kwh) and (today - d.day).days <= span9][-int(t["house_days"]):]
    if len(hd) < int(t["house_min_days"]):
        cr[CRITERIA[8]] = _c(INSUFFICIENT, len(hd), int(t["house_min_days"]), f"{len(hd)} days with a house-use planning value and its actual in the last {span9} days, need {int(t['house_min_days'])}")
    else:
        held = sum(1 for d in hd if d.load_actual_kwh <= d.load_p90_kwh)
        share = held / len(hd)
        cr[CRITERIA[8]] = _c(PASS if share >= t["house_p90_held_min"] else FAIL, {"held_share": round(share, 3), "n": len(hd)}, t["house_p90_held_min"],
                             f"the house-use planning value held on {held} of the last {len(hd)} days")

    failed = tuple(k for k in CRITERIA if cr[k]["status"] == FAIL)
    not_proven = tuple(k for k in CRITERIA if cr[k]["status"] == INSUFFICIENT)
    first = next((k for k in CRITERIA if cr[k]["status"] != PASS), None)
    label = HIGH if first is None else NOT_HIGH
    return TrustVerdict(label, stage, cr, failed, not_proven, first, None if first is None else f"{first}: {cr[first]['detail']}", tuple(notes), len(past))


def label_for_planning(verdict: TrustVerdict | None) -> str:
    """The one word a consumer may use: HIGH only from a verdict that is HIGH. Anything else (None, a wrong type) is NOT_HIGH."""
    return HIGH if isinstance(verdict, TrustVerdict) and verdict.label == HIGH else NOT_HIGH
