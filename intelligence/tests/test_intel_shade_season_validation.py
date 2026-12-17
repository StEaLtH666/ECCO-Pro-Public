#!/usr/bin/env python3
"""The VALIDATION set of the season redesign (owner directive r10, 17 Nov 2026): worlds the detectors were never tuned on. Nothing was changed in shade.py after this suite was first
run (the design set, test_intel_shade_season_redesign.py and the study test_intel_shade_reachability.py, fixed every constant; the constants and their reasons are in shade.py and
docs/intelligence/SHADE_REACHABILITY.md). What differs from the design world (_shade_climate; see _shade_season_world.py for the full list):

  (a) new weather seeds (REGIME_SEEDS + 1000)            (b) another calendar: 2026 and 2027 (the design world is 2025 and 2026), so the leaf-out of 2027 is a year never seen
  (c) another tree geometry: three blocks with other azimuth ranges and crown heights, a SOFT crown edge, and a third array (south-west)
  (d) a sky model the learner does not share: other clear-sky irradiance, 15 % diffuse, a cloud-dependent beam / diffuse split (beam x s^1.4, diffuse x s^0.7), PR 0.74
  (e) both hourly means and 5-minute samples

What it pins are the SAFETY properties of the redesign, not a detection rate: a stable scene is flagged on at most 10 % of the decision days (bar A), a detection is never in the wrong
direction, a canopy movement of 0.3 or more within the lookback is never passed quietly (bar C), missing evidence is NOT PROVEN (bar D), HIGH needs both detectors conclusive and quiet.
It PRINTS the numbers of every bar (the detection share on planted-change days, the share of stable days on which the season criterion passes), because they are findings, not pins.
Run: python -I -B -X utf8 intelligence/tests/test_intel_shade_season_validation.py   (about 10 minutes)"""

from __future__ import annotations

import sys
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import _shade_climate as C  # noqa: E402
import _shade_reach as X  # noqa: E402
import _shade_season_world as W  # noqa: E402
from _shade_synth import utc_ts  # noqa: E402
from intelligence import shade as S  # noqa: E402
import shade_report as R  # noqa: E402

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


def rows_of(site: dict, days: list[date]) -> list[dict]:
    """One record per decision day (the shipped detectors, the shipped 21 / 42 windows): per-array verdicts, the season criterion status, the planted change."""
    cache: dict = {}
    out = []
    for D in days:
        sd = X.season_day(site, D, cache=cache)
        out.append({"day": D, "rec": sd["rec"], "change": X.leaf_change(site, D), "status": X.season_status(sd["sv"], sd["ps"])["status"], "trans": X.in_transition(site, D)})
    return out


def tally(rs: list[dict], rt: list[dict]) -> dict:
    chg = [r for r in rs if abs(r["change"]) >= X.PLANTED_CHANGE]
    cls = Counter(X.catch_class(r["rec"], r["change"]) for r in chg)
    grad = [r for r in rs if 0.3 <= abs(r["change"]) < X.PLANTED_CHANGE]
    gcl = Counter(X.catch_class(r["rec"], r["change"]) for r in grad)
    mov = [r for r in rs if abs(r["change"]) >= 0.3]
    return {"n": len(rs), "false_flag": pct(sum(X.detection(r["rec"]) for r in rt), len(rt)), "stable_pass": pct(sum(r["status"] == "PASS" for r in rt), len(rt)),
            "stable_np": pct(sum(r["status"] == "INSUFFICIENT_DATA" for r in rt), len(rt)), "n_change": len(chg), "caught": cls["caught"], "wrong": cls["wrong"], "quiet": cls["quiet"],
            "not_proven": cls["not_proven"], "n_grad": len(grad), "g_caught": gcl["caught"], "g_wrong": gcl["wrong"], "g_quiet": gcl["quiet"], "n_move": len(mov),
            "move_pass": sum(r["status"] == "PASS" for r in mov), "arrays": len(next(iter(rs))["rec"]) if rs else 0}


def show(label: str, v: dict) -> None:
    print(f"  {label}: {v['n']} decision days x {v['arrays']} arrays: stable scene flagged on {v['false_flag']} % (season PASS {v['stable_pass']} %, NOT PROVEN {v['stable_np']} %); planted change days "
          f"{v['n_change']}: correct direction {v['caught']}, wrong {v['wrong']}, quiet {v['quiet']}, not proven {v['not_proven']}; gradual (0.3 to 0.5) {v['n_grad']}: correct {v['g_caught']}, "
          f"wrong {v['g_wrong']}, quiet {v['g_quiet']}; canopy movement >= 0.3 on {v['n_move']} days: season PASS on {v['move_pass']}")


# ------------------------------------------------------------------------------------------------ [1] the world
section("[1] the validation world: deterministic, three arrays, another geometry and calendar, a sky the learner does not share")
t = time.time()
HW = {r: {"seasonal": W.build_world(r), "stable": W.build_world(r, leaf=1.0)} for r in ("typical", "dull")}
print(f"  4 hourly worlds in {time.time() - t:.0f} s")
w = HW["typical"]["seasonal"]
check("the world is deterministic (two builds of a short stretch are identical) and has three arrays of complete hourly means for 2026 and 2027",
      W.build_world("typical", ndays=20)["samples"] == W.build_world("typical", ndays=20)["samples"] and sorted(w["samples"]) == ["pv1", "pv2", "pv3"]
      and all(len(v) == 730 * 24 for v in w["samples"].values()) and min(w["leaf"]) == date(2026, 1, 1) and max(w["leaf"]) == date(2027, 12, 31))
lf = w["leaf"]
check("the canopy cycle is the design world's cycle moved to another calendar (bare in winter, full in summer, a ramp in spring and autumn, seeded year shifts incl. 2027)",
      lf[date(2026, 2, 1)] == 0.0 and lf[date(2026, 7, 1)] == 1.0 and lf[date(2027, 7, 1)] == 1.0 and lf[date(2027, 2, 1)] == 0.0 and 0.0 < lf[date(2027, 4, 28)] < 1.0)
check("the weather seeds are new (REGIME_SEEDS + 1000), the geometry is not the design geometry and the sky is not the learner's",
      W.SEED_OFFSET == 1000 and W.TREES_VAL != C.TREES_TALL and W.TREES_VAL != C.TREES_LOW and len(W.ARR_VAL) == 3 and W.PR_VAL not in (0.78, 0.85)
      and W.irradiance(40.0) != S._clear_sky_irradiance(40.0) and abs(W.irradiance(40.0)[1] / W.irradiance(40.0)[0] - 0.15) < 1e-12 and abs(S._clear_sky_irradiance(40.0)[1] / S._clear_sky_irradiance(40.0)[0] - 0.10) < 1e-12)
check("the crown edge is soft: the transmission changes over a few degrees of elevation (not in one step), and a cloud-dependent split lowers the beam more than the diffuse light",
      len({round(W.soft_tree_t(100.0, e, 1.0, W.TREES_VAL), 3) for e in (22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0)}) >= 4
      and 0.28 < W.sub_power(W.ARR_VAL["pv1"], utc_ts(2026, 6, 21, 12), 0.0, (), 0.4) / W.sub_power(W.ARR_VAL["pv1"], utc_ts(2026, 6, 21, 12), 0.0, (), 1.0) < 0.53)

# ------------------------------------------------------------------------------------------------ [2] hourly means
section("[2] hourly means, two weather regimes, three arrays, decision days every 14 days from April 2026 to December 2027")
DAYS = X.decision_days(date(2026, 4, 1), date(2027, 12, 28), 14)
HR: dict[tuple[str, str], list[dict]] = {}
t = time.time()
for reg in HW:
    for kind in ("seasonal", "stable"):
        site = HW[reg][kind]
        with X.AtlasMemo(site["samples"]):
            HR[(reg, kind)] = rows_of(site, DAYS)
print(f"  {len(HR)} worlds x {len(DAYS)} decision days in {time.time() - t:.0f} s")
HT = {reg: tally(HR[(reg, "seasonal")], HR[(reg, "stable")]) for reg in HW}
for reg, v in HT.items():
    show(f"hourly {reg}", v)
check("(A) a STABLE scene is flagged (any detection, either detector, any array) on at most 10 % of the decision days, in both regimes, on a world the detectors never saw", all(v["false_flag"] <= 10 for v in HT.values()), str(HT))
check("(B) a detection on a planted-change day is never in the WRONG direction (leaf fall UP, leaf-out DOWN), hourly", all(v["wrong"] == 0 and v["g_wrong"] == 0 for v in HT.values()), str(HT))
check("(C) the season criterion never PASSes on a day with a canopy movement of 0.3 or more within the lookback (no quiet claim in a transition), hourly", all(v["move_pass"] == 0 for v in HT.values()), str(HT))
check("(C) and no planted change is passed quietly: both detectors conclusive and quiet on a planted-change day does not happen", all(v["quiet"] == 0 and v["g_quiet"] == 0 for v in HT.values()), str(HT))
check("(D) every PASS day has both detectors conclusive and quiet on every array (missing or ambiguous evidence is NOT PROVEN)",
      all(r["status"] != "PASS" or X.season_ok(r["rec"]) for rows_ in HR.values() for r in rows_)
      and all(r["status"] == "PASS" or not X.season_ok(r["rec"]) for rows_ in HR.values() for r in rows_))
check("(D) a day on which the paired check could not run on some array is never a PASS", all(r["status"] != "PASS" for rows_ in HR.values() for r in rows_ if any(v["paired"] == "INSUFFICIENT_DATA" for v in r["rec"].values())))

# ------------------------------------------------------------------------------------------------ [3] 5-minute samples
section("[3] 5-minute samples (typical weather, 14 months, three arrays), decision days every 14 days")
t = time.time()
F_START, F_NDAYS = date(2026, 1, 1), 424
FW = {kind: W.build_world("typical", leaf=("seasonal" if kind == "seasonal" else 1.0), d0=F_START, ndays=F_NDAYS, step_s=300) for kind in ("seasonal", "stable")}
print(f"  2 five-minute worlds in {time.time() - t:.0f} s")
FDAYS = X.decision_days(date(2026, 4, 1), date(2027, 2, 20), 14)
t = time.time()
FR = {kind: rows_of(FW[kind], FDAYS) for kind in FW}
print(f"  {len(FDAYS)} decision days x 3 arrays x 2 scenes in {time.time() - t:.0f} s")
FT = tally(FR["seasonal"], FR["stable"])
show("5-minute typical", FT)
check("(F) 5-minute, a STABLE scene (weather, soft edge, a sky the learner does not share) is flagged on at most 10 % of the decision days", FT["false_flag"] <= 10, str(FT))
check("(F) 5-minute: no detection in the wrong direction, no quiet claim on a planted change, no PASS on a day with a canopy movement of 0.3 or more", FT["wrong"] == 0 and FT["g_wrong"] == 0 and FT["quiet"] == 0 and FT["move_pass"] == 0, str(FT))
check("(F) 5-minute: every PASS day has both detectors conclusive and quiet", all(r["status"] != "PASS" or X.season_ok(r["rec"]) for r in FR["seasonal"] + FR["stable"]))

print("")
print(f"total {time.time() - T0:.0f} s")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASSED")
