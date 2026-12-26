#!/usr/bin/env python3
"""The one energy plan record (intelligence/night_plan.py). Synthetic values only (the fictional year 2030).

  [2] the plan record: REFILL_FULL unless everything is HIGH and fresh; never above the slot's target; floors; headroom
  [3] the invariants over a sweep, and what the reader checks (valid_plan)
  [4] P96SF-6: the names of forecast sources that count on the weak proof of freshness reach the record, in one field of the solar part, only when there are any
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import night_plan as NP  # noqa: E402
from intelligence import surplus as S  # noqa: E402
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


section("[2] the plan record")
def inp(**kw) -> NP.NightPlanInputs:
    base = dict(now=NOW, data_asof=NOW - timedelta(seconds=120), advice_target_pct=45.0, advice_status="OK", slot_target_pct=100.0,
                effective_reserve_pct=20.0, margin_pct=5.0, capacity_kwh=30.0, eta_one_way=ETA, morning_level_pct=40.0, use_until_window_end_kwh=1.5,
                pv_tomorrow_p10_kwh=22.0, pv_tomorrow_p50_kwh=30.0, trust_label="HIGH", genuine_surplus_kwh=8.0, room_kwh=10.0, waste_kwh=4.0,
                dump_would_run=True, dump_amount_kwh=2.5, dump_stop_level_pct=55.0, export_value="ONLY_WITH_WASTED_SUN", free_status="NONE_AHEAD")
    base.update(kw)
    return NP.NightPlanInputs(**base)


p = NP.build_plan(inp())
head_pct = 0.9 * 8.0 * ETA / 30.0 * 100.0          # the sun is absorbed by charging: x kWh fills x * eta of the battery (review fix)
check("HIGH sun, fresh data, a surplus: PROPOSED, confidence HIGH, a target below the slot's own", p["status"] == NP.ST_PROPOSED and p["confidence"] == NP.HIGH
      and p["night_charge"]["plan_target_pct"] < 100.0 and NP.valid_plan(p), str(p["night_charge"]))
check("the target is the slot's target less the room for the surplus (or the floor), rounded up", p["night_charge"]["plan_target_pct"] == math.ceil(max(100.0 - head_pct, 45.0, 40.0) - 1e-9),
      f"{p['night_charge']['plan_target_pct']} vs {100.0 - head_pct}")
check("the headroom wanted is the room made, in kWh and battery points", abs(p["headroom"]["wanted_pct"] - (100.0 - p["night_charge"]["plan_target_pct"])) < 0.01
      and p["headroom"]["wanted_kwh"] > 0)
check("the room made is what the surplus needs, in both directions: the points converted back to house-side kWh give the surplus share, never more (the first version made about 18 percent too much)",
      abs(p["headroom"]["wanted_kwh"] - 0.9 * 8.0) < 0.05 and abs(p["headroom"]["wanted_pct"] / 100.0 * 30.0 / ETA - 0.9 * 8.0) < 0.05, str(p["headroom"]))
span = [(datetime.fromisoformat(r["valid_until"]) - datetime.fromisoformat(r["generated_at"])).total_seconds()
        for r in [NP.build_plan(inp(data_asof=NOW - timedelta(seconds=a))) for a in (0, 120, 1799, 1801, 3000, 90000)] + [NP.build_plan(inp(data_asof=NOW + timedelta(hours=2)))]]
check("valid_until is never before generated_at and never more than 1800 s after it, for fresh, old and future-dated data (review SC-8)",
      all(0.0 <= x <= NP.PROPOSED_VALIDITY_S + 1e-9 for x in span), str(span))
check("a fresh record is valid for what is left of one slot cycle after its data, an old one for no time at all", span[0] == 1800.0 and span[1] == 1680.0 and span[4] == 0.0, str(span))
check("a plain-English reason and the data age are given", p["reasons"] and all(isinstance(t, str) and t.endswith(".") for t in p["reasons"]) and p["data_age_s"] == 120.0
      and p["valid_until"] is not None)
check("the Dump is advice only: it carries the model's amount only under a PROPOSED plan", p["dump"]["would_run"] is True and p["dump"]["amount_kwh"] == 2.5 and p["applies_nothing"] is True)
big_floor = NP.build_plan(inp(advice_target_pct=92.0))
check("a floor above the room-making level is used, and it is named", big_floor["night_charge"]["plan_target_pct"] >= 92.0 and "FLOOR_BINDS" in big_floor["reason_codes"])
owner_floor = NP.build_plan(inp(owner_min_morning_pct=80.0))
check("the owner's lowest accepted morning level is a floor", owner_floor["night_charge"]["plan_target_pct"] >= 80.0)
use_floor = NP.build_plan(inp(advice_target_pct=10.0, morning_level_pct=60.0, use_until_window_end_kwh=6.0, genuine_surplus_kwh=30.0))
check("the morning level plus the use until the window ends is a floor", use_floor["night_charge"]["plan_target_pct"] >= math.ceil(60.0 + 6.0 / ETA / 30.0 * 100.0 - 1e-9))
check("never below any floor even with a huge surplus", NP.build_plan(inp(genuine_surplus_kwh=500.0))["night_charge"]["plan_target_pct"] >= 45.0)

at_slot = NP.build_plan(inp(advice_target_pct=100.0))
check("a floor as high as the slot's target gives REFILL_FULL with the floor named, not a false 'no surplus' (review SC-1)",
      at_slot["status"] == NP.ST_REFILL_FULL and "FLOOR_AT_SLOT" in at_slot["reason_codes"] and "NO_SURPLUS_EXPECTED" not in at_slot["reason_codes"]
      and any("as high as the slot" in t for t in at_slot["reasons"]), str(at_slot["reason_codes"]))
check("the no-surplus reason says it is judged from the slot's own target", any("slot's own target" in t and "no genuine solar surplus" in t.lower()
      for t in NP.build_plan(inp(genuine_surplus_kwh=0.0))["reasons"]))
huge = NP.build_plan(inp(morning_level_pct=250.0))
check("a morning level above 100 is reported as 100 with a flag (a battery cannot hold more), and still counts as a floor in full",
      huge["night_charge"]["morning_level_pct"] == 100.0 and huge["night_charge"]["morning_level_exceeds_battery"] is True
      and huge["night_charge"]["plan_target_pct"] == 100.0 and huge["status"] == NP.ST_REFILL_FULL)
check("a morning level of 40 has no flag", p["night_charge"]["morning_level_exceeds_battery"] is False and p["night_charge"]["morning_level_pct"] == 40.0)
for name, kw, code in (("the sun is not HIGH", dict(trust_label="NOT_HIGH"), "SUN_NOT_HIGH"), ("the sun label is missing", dict(trust_label=None), "SUN_NOT_HIGH"),
                       ("the advice is not OK", dict(advice_status="BLOCKED"), "ADVICE_NOT_OK"), ("the advice has no number", dict(advice_target_pct=None), "ADVICE_NOT_OK"),
                       ("the data is old (31 minutes)", dict(data_asof=NOW - timedelta(minutes=31)), "DATA_OLD"), ("no data time", dict(data_asof=None), "DATA_OLD"),
                       ("the morning level is unknown", dict(morning_level_pct=None), "FLOORS_UNKNOWN"), ("the use until the window end is unknown", dict(use_until_window_end_kwh=None), "FLOORS_UNKNOWN"),
                       ("the battery size is unknown", dict(capacity_kwh=None), "FLOORS_UNKNOWN"), ("no surplus is expected", dict(genuine_surplus_kwh=0.0), "NO_SURPLUS_EXPECTED"),
                       ("the surplus is unknown", dict(genuine_surplus_kwh=None), "NO_SURPLUS_EXPECTED")):
    q = NP.build_plan(inp(**kw))
    check(f"REFILL_FULL when {name}", q["status"] == NP.ST_REFILL_FULL and q["night_charge"]["plan_target_pct"] == 100.0 and q["night_charge"]["refill_full"] is True
          and code in q["reason_codes"] and q["headroom"]["wanted_kwh"] == 0.0 and q["dump"]["would_run"] is False and NP.valid_plan(q), f"{q['status']} {q['reason_codes']}")
q = NP.build_plan(inp(slot_target_pct=None))
check("an unknown slot target is NO_PLAN with no number", q["status"] == NP.ST_NO_PLAN and q["night_charge"]["plan_target_pct"] is None and NP.valid_plan(q))
q = NP.build_plan(inp(slot_target_pct=None, advice_status=None, advice_target_pct=None, morning_level_pct=None))
check("nothing readable says so", q["status"] == NP.ST_NO_PLAN and "NO_DATA" in q["reason_codes"] and q["confidence"] == NP.LOW)
check("a REFILL_FULL day with a fresh OK advice is MEDIUM, a NO_PLAN day is LOW", NP.build_plan(inp(trust_label="NOT_HIGH"))["confidence"] == NP.MEDIUM)
check("a slot target below 100 is the cap: the plan never goes above it", all(NP.build_plan(inp(slot_target_pct=s))["night_charge"]["plan_target_pct"] <= s for s in (60.0, 80.0, 95.0)))
check("a lower slot target than the floors gives the slot's own target", NP.build_plan(inp(slot_target_pct=40.0))["night_charge"]["plan_target_pct"] <= 40.0)
check("the sun's confidence and first blocker are published", NP.build_plan(inp(trust_label="NOT_HIGH", trust_first_blocker="H1_scored_days: 12 scored days"))["solar"]
      == {"tomorrow_p10_kwh": 22.0, "tomorrow_p50_kwh": 30.0, "confidence": "NOT_HIGH", "first_blocker": "H1_scored_days: 12 scored days"})
check("a free session and the tariff word pass through", NP.build_plan(inp(free_status="PLANNED", free_start=NOW + timedelta(hours=3), free_end=NOW + timedelta(hours=4),
                                                                        free_power_w=3000.0, free_energy_kwh=2.5, export_value="NOT_WORTH"))["free_session"]["status"] == "PLANNED"
      and NP.build_plan(inp(export_value="NOT_WORTH"))["export_value"] == "NOT_WORTH")

def _raises(fn) -> bool:
    try:
        fn()
    except Exception:  # noqa: BLE001
        return True
    return False


check("a naive time is refused", _raises(lambda: NP.build_plan(inp(now=datetime(2030, 6, 11, 20, 0)))))
check("no field of a plan input raises with garbage", not any(_raises(lambda k=k, g=g: NP.build_plan(inp(**{k: g}))) for k in (
    "advice_target_pct", "slot_target_pct", "morning_level_pct", "capacity_kwh", "eta_one_way", "genuine_surplus_kwh", "use_until_window_end_kwh",
    "owner_min_morning_pct", "pv_tomorrow_p10_kwh", "dump_amount_kwh") for g in (float("nan"), float("inf"), -5.0, "x", None, True)))

section("[3] invariants and the reader's check")
import itertools  # noqa: E402
bad = []
n = 0
for slot, adv, mor, use_k, gs, trust, age_s, owner in itertools.product((100.0, 80.0, 50.0), (10.0, 45.0, 90.0), (20.0, 60.0), (0.0, 3.0), (0.0, 4.0, 15.0, 80.0),
                                                                        ("HIGH", "NOT_HIGH"), (60, 3600), (None, 70.0)):
    r = NP.build_plan(inp(slot_target_pct=slot, advice_target_pct=adv, morning_level_pct=mor, use_until_window_end_kwh=use_k, genuine_surplus_kwh=gs,
                          trust_label=trust, data_asof=NOW - timedelta(seconds=age_s), owner_min_morning_pct=owner))
    n += 1
    t = r["night_charge"]["plan_target_pct"]
    floors = [adv, mor, mor + use_k / ETA / 30.0 * 100.0] + ([owner] if owner else [])
    if not NP.valid_plan(r):
        bad.append(("invalid", slot, adv, trust))
    if t > slot + 1e-9:
        bad.append(("above slot", slot, t))
    if r["status"] == NP.ST_PROPOSED and (trust != "HIGH" or age_s > 1800 or t < min(max(floors), slot) - 1e-9):
        bad.append(("proposed wrongly", slot, adv, mor, gs, trust, t))
    if (trust != "HIGH" or age_s > 1800) and not (r["status"] == NP.ST_REFILL_FULL and t == slot):
        bad.append(("not refill full", slot, trust, age_s))
    if r["dump"]["would_run"] and r["status"] != NP.ST_PROPOSED:
        bad.append(("dump without a plan", slot))
check(f"over {n} combinations: valid, never above the slot, never below a floor, REFILL_FULL unless HIGH and fresh, no Dump without a plan", not bad, str(bad[:3]))
good = NP.build_plan(inp())
forged = [({**good, "night_charge": {**good["night_charge"], "plan_target_pct": 101.0}}, "above the slot"), ({**good, "applies_nothing": False}, "applies"),
          ({**good, "status": "REFILL_FULL"}, "refill with a lower target"), ({**good, "confidence": "MEDIUM"}, "proposed at medium"),
          ({**good, "status": "BOGUS"}, "status"), ({**good, "schema": "x"}, "schema"), ({**good, "dump": {**good["dump"], "would_run": True}, "status": "REFILL_FULL",
                                                                                      "night_charge": {**good["night_charge"], "plan_target_pct": 100.0}}, "dump without plan"),
          (None, "none"), ("x", "str")]
check("a forged or damaged record is not valid", all(not NP.valid_plan(r) for r, _w in forged), str([w for r, w in forged if NP.valid_plan(r)]))
check("the record is plain data (it survives a JSON round trip unchanged)", json.loads(json.dumps(good)) == good)
check("the record stays small (well under the 16 KiB entity limit)", len(json.dumps(good)) < 4096)
section("[4] the weak-freshness sources (P96SF-6)")
p_none = NP.build_plan(inp())
KEYS_OLD = {"tomorrow_p10_kwh", "tomorrow_p50_kwh", "confidence", "first_blocker"}
check("no weak source named: the solar part has exactly the keys it always had", set(p_none["solar"]) == KEYS_OLD, str(p_none["solar"]))
p_weak = NP.build_plan(inp(trust_weak_sources=("solcast", "forecast_solar")))
check("two weak sources named: ONE new field of the solar part lists them (names only), and nothing else in the record changes",
      p_weak["solar"].get("weak_freshness_sources") == ["solcast", "forecast_solar"] and {k: v for k, v in p_weak["solar"].items() if k != "weak_freshness_sources"} == p_none["solar"]
      and {k: v for k, v in p_weak.items() if k != "solar"} == {k: v for k, v in p_none.items() if k != "solar"}, str(p_weak["solar"]))
check("the weak record is still valid, still PROPOSED and still HIGH: the field is shown, never a gate", NP.valid_plan(p_weak) and p_weak["status"] == p_none["status"] and p_weak["confidence"] == p_none["confidence"])
for label, junk in (("a string", "solcast"), ("None", None), ("numbers", (1, 2)), ("empty names", ("", None)), ("a number", 5)):
    p_j = NP.build_plan(inp(trust_weak_sources=junk))
    check(f"junk ({label}) as the weak sources adds no field", set(p_j["solar"]) == KEYS_OLD or (isinstance(junk, str) and p_j["solar"].get("weak_freshness_sources") is None), str(p_j["solar"]))
p_many = NP.build_plan(inp(trust_weak_sources=tuple(f"s{i}" for i in range(20))))
check("at most eight names are carried", len(p_many["solar"]["weak_freshness_sources"]) == 8)
p_nh = NP.build_plan(inp(trust_label="NOT_HIGH", trust_first_blocker="H5: rain", trust_weak_sources=("solcast",)))
check("a NOT_HIGH plan carries the names too, beside its blocker", p_nh["solar"]["weak_freshness_sources"] == ["solcast"] and p_nh["solar"]["first_blocker"] == "H5: rain")
check("the weak record is plain data and small", json.loads(json.dumps(p_weak)) == p_weak and len(json.dumps(p_weak)) < 4096)

src = Path(NP.__file__).read_text(encoding="utf-8")
check("no clock, file or network in the plan", all(w not in src for w in ("datetime.now", "time.time", "open(", "import os", "requests", "socket")))
check("the plan reads no import price", "import_rate" not in src and "import_price" not in src and "import_day" not in src)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
