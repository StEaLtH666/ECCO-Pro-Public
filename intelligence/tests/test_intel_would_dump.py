#!/usr/bin/env python3
"""D13: the would-have-dumped log and grade (intelligence/would_dump.py). Synthetic values only (the fictional year 2030).

  [1] the evening record: INPUTS_ONLY with no verdict says "no run, MODEL_NOT_RUN"; a record can never claim a run it had no
      right to (incomplete inputs, trust not HIGH, no amount); the export capacity is never assumed
  [2] the next-day grade: correct no, missed benefit, no signal, correct go, every way of a wrong go; an unmeasured day never
      grades a go as correct; the model's own answer before the trust gate is what is graded
  [3] the rehearsal summary counts wrong go and missed benefit apart, and needs ten graded days with no wrong go
"""

from __future__ import annotations

import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import would_dump as wd  # noqa: E402

FAILURES: list[str] = []
UTC = timezone.utc
TZ = "Europe/London"
DAY = date(2030, 6, 12)
NOW = datetime(2030, 6, 11, 20, 0, tzinfo=UTC)


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def raises(fn, exc=Exception) -> bool:
    try:
        fn()
    except exc:
        return True
    return False


def full_inputs(**kw) -> wd.WouldDumpInputs:
    base = dict(day=DAY, asof_utc=NOW, soc_pct=70.0, effective_reserve_pct=20.0, capacity_kwh=30.0, permitted_export_kw=3.0,
                solar_p10_kwh=22.0, solar_p50_kwh=30.0, house_p90_kwh=16.0, trust_label="HIGH", export_price_p=12.0,
                wear_p_per_kwh=1.5, night_plan_state="ELIGIBLE", bought_last_night_kwh=0.0)
    base.update(kw)
    return wd.WouldDumpInputs(**base)


GO = {"run": True, "amount_kwh": 2.5, "stop_level_pct": 55.0, "net_benefit_p": 14.0, "first_blocker": None}

section("[1] the evening record")
r0 = wd.build_record(full_inputs())
check("no verdict: INPUTS_ONLY, no run, MODEL_NOT_RUN", r0["mode"] == wd.MODE_INPUTS_ONLY and r0["verdict"]["run"] is False
      and r0["verdict"]["first_blocker"] == wd.BLOCKER_MODEL_NOT_RUN and r0["applies_nothing"] is True)
check("the record is valid and complete", wd.valid_record(r0) and r0["inputs_complete"] is True and r0["missing_inputs"] == [])
r1 = wd.build_record(full_inputs(), GO)
check("a model verdict with a complete HIGH day can say would run", r1["verdict"]["run"] is True and r1["verdict"]["amount_kwh"] == 2.5
      and wd.valid_record(r1))
r2 = wd.build_record(full_inputs(permitted_export_kw=None), GO)
check("an unread export capacity is never assumed: no run, MISSING:permitted_export_kw",
      r2["verdict"]["run"] is False and r2["verdict"]["first_blocker"] == "MISSING:permitted_export_kw"
      and r2["missing_inputs"] == ["permitted_export_kw"])
r3 = wd.build_record(full_inputs(trust_label="NOT_HIGH"), GO)
check("trust not HIGH: a go verdict is turned into no run", r3["verdict"]["run"] is False
      and r3["verdict"]["first_blocker"] == "TRUST_NOT_HIGH")
check("a zero or missing amount cannot be a run",
      wd.build_record(full_inputs(), {**GO, "amount_kwh": 0})["verdict"]["run"] is False
      and wd.build_record(full_inputs(), {**GO, "amount_kwh": None})["verdict"]["run"] is False)
check("every required input missing one by one gives no run and names it", all(
    wd.build_record(wd.WouldDumpInputs(**{**full_inputs().__dict__, n: None}), GO)["verdict"]["first_blocker"] == "MISSING:" + n
    for n in wd.REQUIRED_INPUTS if n != "trust_label"))
check("an out-of-range battery level is missing", wd.build_record(full_inputs(soc_pct=140.0), GO)["verdict"]["run"] is False)
check("NaN and infinity are missing", all(wd.build_record(full_inputs(solar_p10_kwh=x), GO)["verdict"]["run"] is False
                                          for x in (float("nan"), float("inf"), -1.0)))
check("a hand-built record claiming a run with incomplete inputs is not valid",
      not wd.valid_record({**r2, "verdict": {**GO}}) and not wd.valid_record({**r3, "verdict": {**GO}}))
check("a record needs an aware time", raises(lambda: wd.build_record(full_inputs(asof_utc=datetime(2030, 6, 11, 20, 0)), None), ValueError))
check("a verdict without a boolean run is refused", raises(lambda: wd.build_record(full_inputs(), {"run": "yes"}), ValueError))
check("the schema and the applies-nothing marker are fixed", r1["schema"] == wd.SCHEMA and not wd.valid_record({**r1, "applies_nothing": False}))

section("[2] the next-day grade")
def act(**kw):
    base = dict(day=DAY, wasted_solar_kwh=0.0, day_import_before_cheap_kwh=0.0, night_bought_kwh=0.0, min_soc_pct=30.0,
                effective_reserve_pct=20.0, soc_refilled_by_sun_kwh=2.5)
    base.update(kw)
    return wd.ActualDay(**base)

check("no + no waste = CORRECT_NO", wd.grade_record(r0, act())["grade"] == wd.G_CORRECT_NO)
g = wd.grade_record(r0, act(wasted_solar_kwh=3.0))
check("no + 3 kWh wasted = MISSED_BENEFIT (not a wrong go)", g["grade"] == wd.G_MISSED_BENEFIT and g["missed_benefit"] and not g["wrong_go"])
check("no + no waste signal = NO_SIGNAL", wd.grade_record(r0, act(wasted_solar_kwh=None))["grade"] == wd.G_NO_SIGNAL)
check("go + sun wasted + all good = CORRECT_GO", wd.grade_record(r1, act(wasted_solar_kwh=3.0))["grade"] == wd.G_CORRECT_GO)
wrong = {
    "day import": act(wasted_solar_kwh=3.0, day_import_before_cheap_kwh=1.2),
    "below reserve": act(wasted_solar_kwh=3.0, min_soc_pct=15.0),
    "night refill": act(wasted_solar_kwh=3.0, night_bought_kwh=2.0),
    "space not filled": act(wasted_solar_kwh=3.0, soc_refilled_by_sun_kwh=0.5),
    "no waste to save": act(wasted_solar_kwh=0.0),
}
for name, a in wrong.items():
    gg = wd.grade_record(r1, a)
    check(f"go + {name} = WRONG_GO", gg["grade"] == wd.G_WRONG_GO and gg["wrong_go"] and gg["reasons"], str(gg))
check("go + an unmeasured field never counts as correct", all(
    wd.grade_record(r1, act(wasted_solar_kwh=3.0, **{k: None}))["grade"] == wd.G_WRONG_GO
    for k in ("day_import_before_cheap_kwh", "min_soc_pct", "night_bought_kwh", "soc_refilled_by_sun_kwh")))
check("go + no waste measurement = WRONG_GO", wd.grade_record(r1, act(wasted_solar_kwh=None))["grade"] == wd.G_WRONG_GO)
r_bought = wd.build_record(full_inputs(bought_last_night_kwh=4.0), GO)
check("the origin rule is a gate on a RUN, not part of the graded surplus question: energy bought last night does not make a correct go wrong",
      wd.grade_record(r_bought, act(wasted_solar_kwh=3.0))["grade"] == wd.G_CORRECT_GO)
# the model's own answer before the trust gate is what is graded
GO_UNTRUSTED = {"run": False, "amount_kwh": 0.0, "first_blocker": "TRUST_NOT_HIGH", "model_run": True, "model_amount_kwh": 2.5}
r_u = wd.build_record(full_inputs(trust_label="NOT_HIGH"), GO_UNTRUSTED)
check("an untrusted day: not a run, but the model's go is recorded and graded", r_u["verdict"]["run"] is False and r_u["verdict"]["model_run"] is True
      and r_u["verdict"]["model_amount_kwh"] == 2.5 and wd.valid_record(r_u) and wd.grade_record(r_u, act(wasted_solar_kwh=3.0))["grade"] == wd.G_CORRECT_GO
      and wd.grade_record(r_u, act(wasted_solar_kwh=3.0, day_import_before_cheap_kwh=2.0))["grade"] == wd.G_WRONG_GO)
check("the model's go needs every input but the trust label", wd.build_record(full_inputs(trust_label=None, permitted_export_kw=None), GO_UNTRUSTED)["verdict"]["model_run"] is False
      and wd.build_record(full_inputs(trust_label=None), GO_UNTRUSTED)["verdict"]["model_run"] is True)
check("a run can never be recorded without the model's go", not wd.valid_record({**r1, "verdict": {**r1["verdict"], "model_run": False}}))
check("a no-go model day with sun wasted is a missed benefit", wd.grade_record(wd.build_record(full_inputs(trust_label="NOT_HIGH"), {"run": False, "first_blocker": "TRUST_NOT_HIGH",
                                                                                                                          "model_run": False}), act(wasted_solar_kwh=3.0))["grade"] == wd.G_MISSED_BENEFIT)
check("the wrong day or a missing actual is UNGRADED", wd.grade_record(r1, None)["grade"] == wd.G_UNGRADED
      and wd.grade_record(r1, act(day=DAY + timedelta(days=1)))["grade"] == wd.G_UNGRADED)
check("an invalid record is UNGRADED, never a crash", wd.grade_record({"x": 1}, act())["grade"] == wd.G_UNGRADED
      and wd.grade_record(None, act())["grade"] == wd.G_UNGRADED)

section("[3] the rehearsal summary")
good = [wd.grade_record(r0, act()) for _ in range(10)]
s = wd.summarise(good)
check("ten correct no days: ready", s["graded_days"] == 10 and s["rehearsal_ready"] and s["wrong_go"] == 0)
check("nine days are not enough", not wd.summarise(good[:9])["rehearsal_ready"])
bad = good[:9] + [wd.grade_record(r1, wrong["day import"])]
check("one wrong go stops it", wd.summarise(bad)["wrong_go"] == 1 and not wd.summarise(bad)["rehearsal_ready"])
mixed = good + [wd.grade_record(r0, act(wasted_solar_kwh=4.0))]
check("a missed benefit is counted apart and does not stop it", wd.summarise(mixed)["missed_benefit"] == 1 and wd.summarise(mixed)["rehearsal_ready"])
check("NO_SIGNAL days are not graded days", wd.summarise([wd.grade_record(r0, act(wasted_solar_kwh=None))] * 12)["graded_days"] == 0)
check("junk in the list is ignored", wd.summarise([None, 3, {"grade": "X"}])["graded_days"] == 0)


print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
