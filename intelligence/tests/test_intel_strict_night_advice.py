#!/usr/bin/env python3
"""D8: the strict night advice of intelligence/charge_target.py (OFF by default). Synthetic values only (the fictional year 2030).

  [1] with no option the advice is byte-identical (no new key); HIGH-only credit; the morning gap and the use until the window ends can only
      raise the target, over a grid of combinations; an unreadable gap or use is never read as zero
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence.charge_target import ChargeTargetInputs, advise_charge_target  # noqa: E402
from intelligence.config import SiteConfig  # noqa: E402
from intelligence.explain import OK, Advice, Confidence  # noqa: E402

FAILURES: list[str] = []
UTC = timezone.utc
NOW = datetime(2030, 6, 11, 20, 0, tzinfo=UTC)


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


CFG = SiteConfig(battery_capacity_kwh=30.0, round_trip_efficiency=0.85, user_reserve_soc_pct=20.0, technical_min_soc_pct=10.0)
ETA = math.sqrt(0.85)


def demand(planning=18.0, expected=14.0) -> Advice:
    return Advice("overnight_demand", OK, {"planning_kwh": planning, "expected_kwh": expected, "conservative_fallback": False},
                  _conf(), (), (), (), ())


def _conf():
    from intelligence.explain import ConfidenceFactor
    return Confidence.combine([ConfidenceFactor("demand", 0.9, "test")])


WIN = (datetime(2030, 6, 12, 0, 30, tzinfo=UTC), datetime(2030, 6, 12, 5, 30, tzinfo=UTC))


def ct(**kw) -> Advice:
    base = dict(now=NOW, window=WIN, demand=demand(), soc_pct=50.0, soc_age_s=10.0, pv_credit_kwh=8.0, pv_credit_label="HIGH")
    base.update(kw)
    return advise_charge_target(CFG, ChargeTargetInputs(**base))


section("[1] the strict night advice")
plain = ct()
check("no strict option: the same advice as before, with no new key in the record", "strict_night_advice" not in plain.recommendation
      and plain.recommendation["pv_credit_used_kwh"] == 8.0)
legacy = ct(pv_credit_label="MEDIUM")
check("the closed form credits MEDIUM sun (unchanged)", legacy.recommendation["pv_credit_used_kwh"] == 8.0)
strict_med = ct(pv_credit_label="MEDIUM", pv_credit_high_only=True)
check("HIGH-only: a MEDIUM credit is ignored with a reason", strict_med.recommendation["pv_credit_used_kwh"] == 0.0
      and any(r.code == "PV_CREDIT_IGNORED" and "HIGH" in r.text for r in strict_med.reasons)
      and strict_med.recommendation["target_soc_pct"] >= plain.recommendation["target_soc_pct"])
strict_high = ct(pv_credit_high_only=True)
check("HIGH-only with a HIGH credit is the same target as the closed form, and the record says strict", strict_high.recommendation["target_soc_pct"]
      == plain.recommendation["target_soc_pct"] and strict_high.recommendation["strict_night_advice"]["pv_credit_high_only"] is True)
gap = ct(morning_gap_kwh=14.0)
check("a morning gap above the day's budget raises the target and says why", gap.recommendation["target_soc_pct"] > plain.recommendation["target_soc_pct"]
      and any(r.code == "MORNING_GAP_BINDS" for r in gap.reasons) and gap.recommendation["strict_night_advice"]["morning_gap_kwh"] == 14.0)
small = ct(morning_gap_kwh=1.0)
check("a small gap changes nothing (the larger need stands)", small.recommendation["target_soc_pct"] == plain.recommendation["target_soc_pct"]
      and not any(r.code == "MORNING_GAP_BINDS" for r in small.reasons))
use = ct(use_until_window_end_kwh=2.0)
check("house use until the window ends is added and raises the target", use.recommendation["target_soc_pct"] >= plain.recommendation["target_soc_pct"]
      and use.recommendation["net_need_kwh"] == round(plain.recommendation["net_need_kwh"] + 2.0, 3) and any(r.code == "USE_UNTIL_WINDOW_END" for r in use.reasons))
badgap = ct(morning_gap_kwh=float("nan"))
check("a gap that cannot be read is never zero: no sun is credited and the demand is used whole", any(r.code == "MORNING_GAP_UNKNOWN" for r in badgap.reasons)
      and badgap.recommendation["net_need_kwh"] >= 18.0 - 1e-9 and badgap.recommendation["target_soc_pct"] >= plain.recommendation["target_soc_pct"])
bad_use = ct(use_until_window_end_kwh=-1.0)
nan_use = ct(use_until_window_end_kwh=float("nan"))
read_use = ct(use_until_window_end_kwh=1.0)
check("a use figure that cannot be read is never left out: no sun is credited, the advice is the battery's top, and it says so",
      any(r.code == "USE_UNTIL_WINDOW_END_UNKNOWN" and "no sun is credited" in r.text and "battery's top" in r.text for r in bad_use.reasons)
      and any(r.code == "USE_UNTIL_WINDOW_END_UNKNOWN" for r in nan_use.reasons)
      and bad_use.recommendation["target_soc_pct"] == nan_use.recommendation["target_soc_pct"] == CFG.max_soc_pct
      and bad_use.recommendation["pv_credit_used_kwh"] == 8.0 and list(bad_use.recommendation["strict_night_advice"]["unreadable"]) == ["use_until_window_end"],
      str(bad_use.recommendation["target_soc_pct"]))
check("an unreadable use is never a lower target than a readable one (SC-6), nor lower than the plain advice",
      bad_use.recommendation["target_soc_pct"] >= read_use.recommendation["target_soc_pct"]
      and bad_use.recommendation["target_soc_pct"] >= plain.recommendation["target_soc_pct"]
      and bad_use.recommendation["target_soc_pct"] > plain.recommendation["target_soc_pct"], f"{bad_use.recommendation['target_soc_pct']} {read_use.recommendation['target_soc_pct']} {plain.recommendation['target_soc_pct']}")
# SC-6 residual (round 3): the probes of the finding, demand 18 kWh, use 3 kWh, gap 0. With the old answer (the demand used whole) the unreadable figure gave
# 95 while a readable 3 kWh gave 100, for a LOW sun and for a HIGH sun with a 1 kWh credit.
for label, kw in (("sun LOW", dict(pv_credit_kwh=8.0, pv_credit_label="LOW")), ("sun HIGH with a 1 kWh credit", dict(pv_credit_kwh=1.0, pv_credit_label="HIGH"))):
    readable = ct(pv_credit_high_only=True, morning_gap_kwh=0.0, use_until_window_end_kwh=3.0, **kw).recommendation
    unreadable = ct(pv_credit_high_only=True, morning_gap_kwh=0.0, use_until_window_end_kwh=float("nan"), **kw).recommendation
    check(f"probe, {label}: a readable use of 3 kWh gives the top ({readable['target_soc_pct']:g}), and an unreadable one is not lower",
          readable["target_soc_pct"] == CFG.max_soc_pct and unreadable["target_soc_pct"] >= readable["target_soc_pct"], f"{readable['target_soc_pct']} {unreadable['target_soc_pct']}")
# the guarantee over every readable value: an unreadable figure is never lower than ANY readable one (the sweep goes far beyond the demand)
SWEEP = (0.0, 0.5, 1.0, 3.0, 6.0, 12.0, 18.0, 30.0, 80.0)
low_cases = []
for cr, lab in ((0.0, "LOW"), (1.0, "HIGH"), (8.0, "HIGH"), (18.0, "HIGH"), (30.0, "MEDIUM")):
    for g in (None, 0.0, 6.0, 20.0):
        bad_u = ct(pv_credit_kwh=cr, pv_credit_label=lab, pv_credit_high_only=True, morning_gap_kwh=g, use_until_window_end_kwh=float("nan")).recommendation["target_soc_pct"]
        for u in SWEEP:
            if bad_u < ct(pv_credit_kwh=cr, pv_credit_label=lab, pv_credit_high_only=True, morning_gap_kwh=g, use_until_window_end_kwh=u).recommendation["target_soc_pct"] - 1e-9:
                low_cases.append((cr, lab, g, u, bad_u))
check(f"over {5 * 4 * len(SWEEP)} cases an unreadable use is never a lower target than a readable one (SC-6 residual)", not low_cases, str(low_cases[:2]))
low_gap = []
for cr, lab in ((0.0, "LOW"), (1.0, "HIGH"), (8.0, "HIGH"), (18.0, "HIGH")):
    for u in (None, 0.0, 3.0):
        bad_g = ct(pv_credit_kwh=cr, pv_credit_label=lab, pv_credit_high_only=True, morning_gap_kwh=float("nan"), use_until_window_end_kwh=u).recommendation["target_soc_pct"]
        for g in SWEEP + (200.0,):
            if bad_g < ct(pv_credit_kwh=cr, pv_credit_label=lab, pv_credit_high_only=True, morning_gap_kwh=g, use_until_window_end_kwh=u).recommendation["target_soc_pct"] - 1e-9:
                low_gap.append((cr, lab, u, g, bad_g))
check("the same holds for an unreadable morning gap: never lower than a readable one, even a gap far above the demand", not low_gap, str(low_gap[:2]))
both = ct(morning_gap_kwh=float("nan"), use_until_window_end_kwh=-3.0).recommendation
check("both figures unreadable: the top, both named in the record", both["target_soc_pct"] == CFG.max_soc_pct
      and list(both["strict_night_advice"]["unreadable"]) == ["morning_gap", "use_until_window_end"], str(both["strict_night_advice"]))
check("a readable figure never reports an unreadable one, and the plain strict record has an empty list", list(ct(morning_gap_kwh=2.0, use_until_window_end_kwh=1.0).recommendation["strict_night_advice"]["unreadable"]) == [])
grid = [(cr, lab, hi, g, u) for cr in (0.0, 5.0, 12.0) for lab in ("LOW", "MEDIUM", "HIGH") for hi in (False, True) for g in (None, 0.0, 6.0, 20.0)
        for u in (None, 0.0, 3.0)]
worse = [x for x in grid if ct(pv_credit_kwh=x[0], pv_credit_label=x[1], pv_credit_high_only=x[2], morning_gap_kwh=x[3], use_until_window_end_kwh=x[4]).recommendation["target_soc_pct"]
         < ct(pv_credit_kwh=x[0], pv_credit_label=x[1]).recommendation["target_soc_pct"] - 1e-9]
check(f"over {len(grid)} combinations the strict options never LOWER the target", not worse, str(worse[:2]))
check("the strict target is never above the battery's top", all(ct(morning_gap_kwh=500.0, use_until_window_end_kwh=50.0).recommendation["target_soc_pct"] <= CFG.max_soc_pct
                                                                    for _ in (0,)))


print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
