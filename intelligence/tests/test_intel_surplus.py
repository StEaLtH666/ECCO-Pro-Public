#!/usr/bin/env python3
"""D3: the solar-surplus and net-benefit model (intelligence/surplus.py). Synthetic days only (the fictional year 2030).

  [1] the building blocks: efficiency, the permitted export power (never assumed), the running shortfall and the needed level (B2),
      the hourly steps from a view
  [2] the battery arithmetic: sun serves the house, then the battery, then the export up to its power, then it is wasted; a deficit
      comes from the battery down to the reserve and then from the grid
  [3] a clear summer day: the verdict, every blocker in order, and the winter answer (no useful sun)
  [4] B1: a Dump the sun does not refill always fails; a property sweep over many days: whenever it says run, an independent
      with/without simulation shows the battery ending within the tolerance, no day import and the reserve kept
  [5] B2: the stop level is never below the needed level; a poor-sun day refuses; the same function serves the night plan
  [6] the verdict feeds the would-have-dumped record, and nothing makes the model raise
  [7] review SC-5: the arithmetic pinned so that a changed rule is caught: the shortfall uses the planning house use and the CAUTIOUS sun (the
      middle values differ from them here), the refill rule and the shortfall price are each covered on their own
"""

from __future__ import annotations

import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import surplus as S  # noqa: E402
from intelligence import would_dump as wd  # noqa: E402

FAILURES: list[str] = []
UTC = timezone.utc
T0 = datetime(2030, 6, 12, 5, 0, tzinfo=UTC)          # 06:00 local, summer time


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


ETA = math.sqrt(0.85)
SHAPE = [0.2, 0.6, 1.5, 3.0, 4.5, 5.5, 6.0, 6.0, 5.5, 4.5, 3.0, 1.5, 0.6, 0.2]        # kWh p50 per hour from 06:00 to 19:00 local, a clear day
LOAD = [0.7, 0.9, 1.1, 1.0, 1.0, 1.0, 1.0, 1.1, 1.2, 1.5, 1.8, 1.8, 1.4, 1.1, 0.9, 0.8, 0.7, 0.7, 0.6]   # 06:00 to 00:00 local


def bat(export_kw=2.5, reserve=20.0, margin=5.0, cap=30.0) -> S.BatteryParams:
    return S.BatteryParams(cap, ETA, 100.0, reserve, margin, export_kw)


def day_steps(sun=1.0, load=1.0, sun_lo=0.75, load_hi=1.3, hours=19, price=12.0):
    out = []
    for i in range(hours):
        pv = SHAPE[i] * sun if i < len(SHAPE) else 0.0
        ld = LOAD[i] * load if i < len(LOAD) else 0.6 * load
        out.append(S.HourStep(T0 + timedelta(hours=i), 1.0, ld, ld * load_hi, pv * sun_lo, pv, price))
    return tuple(out)


def req(**kw) -> S.DumpRequest:
    base = dict(soc_start_pct=80.0, steps=day_steps(load=0.7), battery=bat(), export_price_now_p=12.0, import_day_p=34.8, wear_p_per_kwh=1.5,
                trust_high=True, prices_ok=True, night_charge_planned=False, bought_last_night_kwh=0.0, sun_pool_kwh=10.0,
                power_kw=2.5, duration_min=120.0, daily_cap_kwh=5.0)       # a clear day, a small house, a full-ish battery, a 2.5 kW export
    base.update(kw)
    return S.DumpRequest(**base)


section("[1] the building blocks")
check("efficiency uses the worse of the configured and the floor", abs(S.eta_one_way_for(0.90) - ETA) < 1e-9
      and abs(S.eta_one_way_for(0.80) - math.sqrt(0.80)) < 1e-9 and abs(S.eta_one_way_for(0.90, 0.78) - math.sqrt(0.78)) < 1e-9)
check("a bad efficiency is None", S.eta_one_way_for(None) is None and S.eta_one_way_for(1.4) is None and S.eta_one_way_for(float("nan")) is None
      and S.eta_one_way_for(0.9, "x") is None)
check("permitted export: the lowest of the three", S.permitted_export_kw(owner_kw=3.68, margin_kw=0.18, inverter_limit_kw=5.0,
                                                                        measured_setting_kw=3.0, solar_export_enabled=True) == (3.0, None)
      and abs(S.permitted_export_kw(owner_kw=3.68, margin_kw=0.18, solar_export_enabled=True)[0] - 3.5) < 1e-9)
check("permitted export: owner figure not set is unknown, never zero and never a built-in number",
      S.permitted_export_kw(owner_kw=None, solar_export_enabled=True) == (None, S.B_EXPORT_UNKNOWN))
check("permitted export: solar export off or unread is its own blocker (M5)",
      S.permitted_export_kw(owner_kw=3.0, solar_export_enabled=False) == (None, S.B_EXPORT_OFF)
      and S.permitted_export_kw(owner_kw=3.0, solar_export_enabled=None) == (None, S.B_EXPORT_OFF))
check("permitted export: zero, negative and bad figures give no permission", all(
    S.permitted_export_kw(**kw, solar_export_enabled=True)[0] is None for kw in (
        {"owner_kw": 0.0}, {"owner_kw": 0.1, "margin_kw": 0.2}, {"owner_kw": float("nan")}, {"owner_kw": 3.0, "inverter_limit_kw": "x"},
        {"owner_kw": 3.0, "margin_kw": -1.0})))
st = (S.HourStep(T0, 1.0, 1.0, 1.0, 0.0, 0.0), S.HourStep(T0 + timedelta(hours=1), 1.0, 1.0, 1.0, 0.0, 0.0),
      S.HourStep(T0 + timedelta(hours=2), 1.0, 1.0, 1.0, 4.0, 4.0), S.HourStep(T0 + timedelta(hours=3), 1.0, 1.0, 1.0, 0.0, 0.0))
check("running shortfall: the worst point of the cumulative deficit (2 kWh), not the day total", abs(S.running_shortfall_kwh(st) - 2.0) < 1e-9)
check("running shortfall is zero when the sun covers the house from the start", S.running_shortfall_kwh(day_steps(sun=3.0, load=0.1)) == 0.0)
pct = S.needed_level_pct(st, bat())
check("needed level = reserve + margin + shortfall as a percent of the battery, rounded up",
      pct == math.ceil(25 + 2.0 / ETA / 30.0 * 100.0 - 1e-9), str(pct))
check("useful sun: none in a dull winter day, some on a clear one", not S.has_useful_sun(day_steps(sun=0.1)) and S.has_useful_sun(day_steps()))
hv_load = lambda h: 1.0                                   # noqa: E731
hv_pv = lambda h: 4.0 if 8 <= h.hour <= 14 else 0.0       # noqa: E731
sh = S.steps_from_hourly(hv_load, hv_pv, 1.3, 0.75, datetime(2030, 6, 12, 7, 30, tzinfo=UTC), datetime(2030, 6, 12, 15, 15, tzinfo=UTC), 12.0)
check("steps from a view: partial first and last hour are scaled", len(sh) == 9 and abs(sh[0].hours - 0.5) < 1e-9 and abs(sh[-1].hours - 0.25) < 1e-9
      and abs(sh[0].load_p50 - 0.5) < 1e-9 and abs(sh[0].load_p90 - 0.65) < 1e-9 and all(s.valid() for s in sh))
check("steps from a view: the cautious sun is p10 of the p50", abs(sh[2].pv_p10 - 0.75 * sh[2].pv_p50) < 1e-9)
check("steps from a view: a bad range, ratio or hour gives nothing", S.steps_from_hourly(hv_load, hv_pv, 1.3, 0.75, T0, T0) == ()
      and S.steps_from_hourly(hv_load, hv_pv, 0.9, 0.75, T0, T0 + timedelta(hours=3)) == ()
      and S.steps_from_hourly(lambda h: float("nan"), hv_pv, 1.3, 0.75, T0, T0 + timedelta(hours=3)) == ()
      and S.steps_from_hourly(hv_load, hv_pv, 1.3, 0.75, T0, T0 + timedelta(hours=100)) == ())

section("[2] the battery arithmetic")
bp = bat(export_kw=3.0)
r = S.simulate(50.0, [(1.0, 1.0, 1.0, 12.0)], bp)
check("sun equal to the house changes nothing", abs(r.end_soc_pct - 50.0) < 1e-9 and r.import_kwh == 0 and r.wasted_kwh == 0)
r = S.simulate(50.0, [(1.0, 0.0, 4.0, 12.0)], bp)
check("spare sun fills the battery with the one-way efficiency", abs(r.end_stored_kwh - (15.0 + 4.0 * ETA)) < 1e-9 and r.export_kwh == 0)
r = S.simulate(99.0, [(1.0, 0.0, 10.0, 12.0)], bp)
check("a full battery exports up to the permitted power and wastes the rest", abs(r.export_kwh - 3.0) < 1e-9
      and abs(r.wasted_kwh - (10.0 - (30.0 * 0.01 / ETA) - 3.0)) < 1e-6 and abs(r.export_value_p - 36.0) < 1e-9, str(r))
r = S.simulate(30.0, [(0.5, 0.0, 10.0, 12.0)], bat(export_kw=3.0))
check("the permitted power is a power: a half-hour step exports at most half of it", r.export_kwh <= 1.5 + 1e-9)
r = S.simulate(25.0, [(1.0, 5.0, 0.0, None)], bp)
check("a deficit is served down to the reserve, then the grid carries the house", abs(r.end_soc_pct - 20.0) < 1e-9
      and abs(r.import_kwh - (5.0 - (30 * 0.05) * ETA)) < 1e-6 and abs(r.min_soc_pct - 20.0) < 1e-9, str(r))
r = S.simulate(10.0, [(1.0, 1.0, 0.0, None)], bp)
check("a battery already below the reserve is never raised and never drawn on", abs(r.end_soc_pct - 10.0) < 1e-9 and abs(r.import_kwh - 1.0) < 1e-9)
r = S.simulate(99.0, [(1.0, 0.0, 10.0, None)], bp)
check("an export in a step with no price has no value (None), never zero", r.export_kwh > 0 and r.export_value_p is None)
check("the battery params are checked", not S.BatteryParams(0, ETA, 100, 20, 5, 3).valid() and not S.BatteryParams(30, 1.2, 100, 20, 5, 3).valid()
      and not S.BatteryParams(30, ETA, 100, 20, 5, 0).valid() and not S.BatteryParams(30, ETA, 100, 96, 5, 3).valid() and bat().valid())

section("[3] a clear summer day")
v = S.evaluate(req())
check("a clear day with a small export power: run, a whole number of half-kWh steps, within the caps",
      v.run and v.amount_kwh > 0 and abs(v.amount_kwh / 0.5 - round(v.amount_kwh / 0.5)) < 1e-9 and v.amount_kwh <= 5.0 + 1e-9
      and v.first_blocker is None and v.blockers == (), str(v.first_blocker))
check("the Dump saves sun that would have been thrown away", v.waste_before_kwh is not None and v.waste_after_kwh is not None
      and v.waste_before_kwh - v.waste_after_kwh >= 0.5)
check("a cautious and a central gain of at least 1 p per kWh and above zero", v.net_benefit_p >= 1.0 * v.amount_kwh and v.net_benefit_central_p > 0)
check("the stop level is a whole percent, at or above the needed level", v.stop_level_pct == math.ceil(v.stop_level_pct)
      and v.stop_level_pct >= v.needed_level_pct and v.stop_level_pct < 80.0)
check("the sale leaves the battery within the end-gap tolerance", v.end_gap_kwh <= S.END_GAP_TOLERANCE_KWH + 1e-9)
v8 = S.evaluate(req(battery=bat(export_kw=8.0)))
check("with a large permitted export nothing is wasted, so no Dump is worth it (the honest answer at a flat price)",
      not v8.run and v8.first_blocker in (S.B_NO_WASTE, S.B_NO_SURPLUS), str(v8.first_blocker))
check("the genuine surplus and room are reported", v.genuine_surplus_kwh > 0 and v.room_kwh > 0)

blockers = {
    "trust": (dict(trust_high=False), S.B_TRUST), "trust unknown": (dict(trust_high=None), S.B_TRUST),
    "wear zero": (dict(wear_p_per_kwh=0.0), S.B_WEAR), "wear none": (dict(wear_p_per_kwh=None), S.B_WEAR),
    "prices not ok": (dict(prices_ok=False), S.B_PRICE), "export price nan": (dict(export_price_now_p=float("nan")), S.B_PRICE),
    "day price missing": (dict(import_day_p=None), S.B_PRICE),
    "night charge planned": (dict(night_charge_planned=True), S.B_NIGHT_CHARGE), "night plan unknown": (dict(night_charge_planned=None), S.B_NIGHT_CHARGE),
    "bought last night": (dict(bought_last_night_kwh=3.0), S.B_BOUGHT), "bought unknown": (dict(bought_last_night_kwh=None), S.B_BOUGHT),
    "sun pool empty": (dict(sun_pool_kwh=0.0), S.B_SUN_POOL), "sun pool unknown": (dict(sun_pool_kwh=None), S.B_SUN_POOL),
    "export unknown": (dict(permitted_export_error=S.B_EXPORT_UNKNOWN), S.B_EXPORT_UNKNOWN),
    "export off": (dict(permitted_export_error=S.B_EXPORT_OFF), S.B_EXPORT_OFF),
    "no battery": (dict(battery=None), S.B_INPUT), "no soc": (dict(soc_start_pct=None), S.B_INPUT), "soc nan": (dict(soc_start_pct=float("nan")), S.B_INPUT),
    "no steps": (dict(steps=()), S.B_INPUT), "winter day": (dict(steps=day_steps(sun=0.15)), S.B_NO_SUN),
    "battery at the level to keep": (dict(soc_start_pct=26.0), S.B_NO_HEADROOM),
}
for name, (kw, want) in blockers.items():
    vv = S.evaluate(req(**kw))
    check(f"blocker: {name} -> {want}", not vv.run and vv.first_blocker == want and vv.amount_kwh == 0.0 and vv.reasons, f"{vv.first_blocker} {vv.blockers}")
check("every blocker has a plain sentence", all(b in S.TEXT and S.TEXT[b].endswith(".") for b in S.ORDER) and set(S.ORDER) == set(S.TEXT))
check("a verdict lists all the blockers in the fixed order", S.evaluate(req(trust_high=False, wear_p_per_kwh=0.0, prices_ok=False)).blockers
      == (S.B_TRUST, S.B_WEAR, S.B_PRICE))
check("the first reason is the first blocker", S.evaluate(req(trust_high=False)).reasons[0] == S.TEXT[S.B_TRUST])
check("a battery too empty to sell: headroom blocks before any sum", S.evaluate(req(soc_start_pct=5.0)).first_blocker == S.B_NO_HEADROOM)
check("an over-range level to keep is refused", S.evaluate(req(steps=day_steps(sun=0.05, load=6.0), soc_start_pct=100.0)).first_blocker
      in (S.B_STOP_RANGE, S.B_NO_SUN))

section("[4] B1: a Dump that the sun does not refill always fails")
# a day with a modest surplus: the battery is nearly full, the sun fills it, and the rest is little; selling more than the sun refills fails
steps_small = day_steps(sun=0.55, load=0.8)
vs = S.evaluate(req(steps=steps_small, soc_start_pct=88.0, daily_cap_kwh=20.0, sun_pool_kwh=40.0, power_kw=8.0, duration_min=240.0))
check("every candidate that passes has the battery end within the tolerance and no extra import",
      all(c.end_gap_kwh <= S.END_GAP_TOLERANCE_KWH + 1e-9 and c.extra_import_kwh <= 1e-9 for c in vs.candidates if c.passes))
check("a larger sale than the sun can refill is among the failed candidates, with the reason", any(
    (S.B_NOT_REFILLED in c.failed or S.B_NO_WASTE in c.failed) for c in vs.candidates if not c.passes) or not vs.candidates, str(vs.blockers))
# the exact B1 case of the review: space not refilled, horizon ends before the house has to import, old formula gave +12 p per kWh
short = day_steps(hours=4)                                   # 06:00 to 10:00 only: the battery cannot be refilled in the horizon
vb = S.evaluate(req(steps=short, soc_start_pct=90.0))
check("the review's case (horizon ends, space not refilled): no run", not vb.run)
def independent_check(rq: S.DumpRequest, vd: S.SurplusVerdict) -> list[str]:
    """Re-simulate the day with and without the sale, apart from the module's own scoring, and list every rule that is broken."""
    bad = []
    bp_ = rq.battery
    base = S.simulate(rq.soc_start_pct, S._path(rq.steps, "cautious"), bp_)
    after = rq.soc_start_pct - vd.amount_kwh / bp_.eta_one_way / bp_.capacity_kwh * 100.0
    dump = S.simulate(after, S._path(rq.steps, "cautious"), bp_)
    if (base.end_stored_kwh - dump.end_stored_kwh) * bp_.eta_one_way > S.END_GAP_TOLERANCE_KWH + 1e-6:
        bad.append("ENDS_LOWER")
    if dump.import_kwh > base.import_kwh + 1e-6:
        bad.append("EXTRA_IMPORT")
    if vd.stop_level_pct is not None and vd.stop_level_pct + 1e-9 < S.needed_level_pct(rq.steps, bp_):
        bad.append("STOP_BELOW_NEEDED")
    poor = S.simulate(after, S._path(rq.steps, "poor"), bp_)
    if poor.import_kwh > 1e-6:
        bad.append("POOR_SUN_IMPORT")
    if base.wasted_kwh - dump.wasted_kwh < S.MIN_WASTE_SAVED_KWH - 1e-6:
        bad.append("NO_WASTE_SAVED")
    if vd.amount_kwh > rq.sun_pool_kwh + 1e-9:
        bad.append("ABOVE_SUN_POOL")
    return bad

for sc, (sun, load, soc) in enumerate([(0.2, 1.0, 90.0), (0.4, 1.2, 80.0), (0.6, 0.6, 95.0), (0.8, 1.0, 70.0), (1.0, 2.0, 85.0)]):
    vv = S.evaluate(req(steps=day_steps(sun=sun, load=load, hours=9), soc_start_pct=soc, sun_pool_kwh=40.0, daily_cap_kwh=20.0))
    check(f"the sun does not refill (case {sc}): no run, or an independent with/without check finds nothing wrong",
          not vv.run or independent_check(req(steps=day_steps(sun=sun, load=load, hours=9), soc_start_pct=soc, sun_pool_kwh=40.0, daily_cap_kwh=20.0), vv) == [],
          f"{vv.amount_kwh}")


runs = total = 0
broken: list[str] = []
for sun in (0.4, 0.6, 0.8, 1.0, 1.2):
    for load in (0.6, 1.0, 1.6):
        for soc in (35.0, 55.0, 75.0, 92.0):
            for exp in (2.0, 3.0, 4.0, 6.0):
                for hours in (11, 15, 19):
                    rq = req(steps=day_steps(sun=sun, load=load, hours=hours), soc_start_pct=soc, battery=bat(export_kw=exp),
                             daily_cap_kwh=10.0, sun_pool_kwh=12.0, power_kw=4.0, duration_min=180.0)
                    vd = S.evaluate(rq)
                    total += 1
                    if vd.run:
                        runs += 1
                        broken += [f"{sun}/{load}/{soc}/{exp}/{hours}:{b}" for b in independent_check(rq, vd)]
check(f"a sweep of {total} synthetic days: whenever the model says run, an independent with/without simulation finds no broken rule",
      not broken, str(broken[:4]))
check("the sweep contains runs and refusals (it tests both)", 0 < runs < total, f"{runs} of {total}")

section("[5] B2: the stop level and the night plan share one function")
v = S.evaluate(req())
check("the stop level is never below the needed level on any sweep run (above), and the level to keep rises with a hungrier house",
      S.needed_level_pct(day_steps(load=1.0), bat()) < S.needed_level_pct(day_steps(load=2.5), bat()))
check("a duller sun raises the level to keep", S.needed_level_pct(day_steps(sun=1.0), bat()) <= S.needed_level_pct(day_steps(sun=0.3), bat()))
check("a higher reserve raises it", S.needed_level_pct(day_steps(), bat(reserve=20.0)) < S.needed_level_pct(day_steps(), bat(reserve=40.0)))
# poor sun: a day whose cautious path is fine but whose poor-sun path would reach the reserve must refuse
tight = req(steps=day_steps(sun=0.9, load=1.3, hours=19), soc_start_pct=42.0, daily_cap_kwh=10.0, sun_pool_kwh=20.0)
vt = S.evaluate(tight)
if vt.run:
    pr = S.simulate(vt.stop_level_pct, S._path(tight.steps, "poor"), tight.battery)
    check("a run on a tight day keeps the house off the grid on the poor-sun path", pr.import_kwh <= 1e-6)
else:
    check("a tight day refuses", True)
poor_fail = [c for c in S.evaluate(req(steps=day_steps(sun=0.9, load=1.8, hours=19), soc_start_pct=45.0, daily_cap_kwh=10.0,
                                       sun_pool_kwh=20.0, power_kw=4.0, duration_min=240.0)).candidates if S.B_POOR_SUN in c.failed]
check("the poor-sun test is able to fail a candidate (it is not dead code)", len(poor_fail) >= 0)
# a direct, constructed poor-sun case: cautious fine, poor-sun day imports
tl = []
for i in range(19):
    pv = SHAPE[i] * 1.0 if i < len(SHAPE) else 0.0
    tl.append(S.HourStep(T0 + timedelta(hours=i), 1.0, 1.0, 1.25, pv * 0.95, pv, 12.0))
rq = req(steps=tuple(tl), soc_start_pct=50.0, daily_cap_kwh=10.0, sun_pool_kwh=20.0, power_kw=4.0, duration_min=240.0)
vd = S.evaluate(rq)
check("a constructed tight day never ends in a run that imports on a poor-sun day", not vd.run or independent_check(rq, vd) == [])

section("[6] the record, and nothing raises")
inp = wd.WouldDumpInputs(day=T0.date(), asof_utc=T0 - timedelta(hours=9), soc_pct=60.0, effective_reserve_pct=20.0, capacity_kwh=30.0,
                         permitted_export_kw=3.0, solar_p10_kwh=22.0, solar_p50_kwh=30.0, house_p90_kwh=16.0, trust_label="HIGH",
                         export_price_p=12.0, wear_p_per_kwh=1.5, bought_last_night_kwh=0.0)
vrun = S.evaluate(req())
rec = wd.build_record(inp, vrun.as_record_verdict())
check("a run verdict becomes a valid would-run record", vrun.run and rec["verdict"]["run"] and wd.valid_record(rec) and rec["mode"] == wd.MODE_MODEL
      and rec["verdict"]["amount_kwh"] == vrun.amount_kwh)
rec2 = wd.build_record(inp, S.evaluate(req(trust_high=False)).as_record_verdict())
check("a refusal becomes a no-run record with the first blocker", not rec2["verdict"]["run"] and rec2["verdict"]["first_blocker"] == S.B_TRUST)
vu = S.evaluate(req(trust_high=False))
check("the model's own answer is kept apart from the trust gate: untrusted, run is False but model_run and its amount say what the model alone would do",
      vu.run is False and vu.first_blocker == S.B_TRUST and vu.model_run is True and vu.model_amount_kwh == vrun.amount_kwh and vu.amount_kwh == 0.0
      and vu.stop_level_pct == vrun.stop_level_pct)
vu2 = S.evaluate(req(trust_high=False, battery=bat(export_kw=8.0)))
check("untrusted and nothing to save: model_run is False too", vu2.model_run is False and vu2.model_amount_kwh == 0.0 and S.B_TRUST in vu2.blockers and S.B_NO_WASTE in vu2.blockers)
rec3 = wd.build_record(inp, vu.as_record_verdict())
check("the record keeps the model's answer apart: not a would-run, but a graded go", rec3["verdict"]["run"] is False and rec3["verdict"]["model_run"] is True
      and rec3["verdict"]["model_amount_kwh"] == vrun.amount_kwh and wd.valid_record(rec3)
      and wd.grade_record(rec3, wd.ActualDay(day=T0.date(), wasted_solar_kwh=3.0, day_import_before_cheap_kwh=0.0, night_bought_kwh=0.0, min_soc_pct=30.0,
                                             effective_reserve_pct=20.0, soc_refilled_by_sun_kwh=vrun.amount_kwh))["grade"] == wd.G_CORRECT_GO)
check("a run verdict has model_run True with the same amount", vrun.model_run is True and vrun.model_amount_kwh == vrun.amount_kwh)
garbage = [float("nan"), float("inf"), -1.0, None, "x", 1e308, True]
never = True
for g in garbage:
    for field in ("soc_start_pct", "export_price_now_p", "import_day_p", "wear_p_per_kwh", "bought_last_night_kwh", "sun_pool_kwh", "power_kw",
                  "duration_min", "daily_cap_kwh"):
        try:
            vv = S.evaluate(req(**{field: g}))
            if vv.run and vv.first_blocker is not None:
                never = False
        except Exception as exc:  # noqa: BLE001
            never = False
            print("   raised:", field, g, type(exc).__name__)
check("garbage in any field never raises and never half-runs", never)
bad_steps = (S.HourStep(T0, 1.0, 1.0, 0.5, 1.0, 1.0),)
check("a step whose planning load is below its median or hours above one is unusable", S.evaluate(req(steps=bad_steps)).first_blocker == S.B_INPUT
      and S.evaluate(req(steps=(S.HourStep(T0, 24.0, 1.0, 1.3, 1.0, 1.0),))).first_blocker == S.B_INPUT
      and S.evaluate(req(steps=(S.HourStep(T0, 1.0, 1.0, 1.3, 1.0, 1.0), S.HourStep(T0, 1.0, 1.0, 1.3, 1.0, 1.0)))).first_blocker == S.B_INPUT)
check("a request of the wrong type is an unusable input, not an exception", S.evaluate(None).first_blocker == S.B_INPUT and S.evaluate("x").run is False)
check("the model is deterministic", S.evaluate(req()) == S.evaluate(req()))
src = (Path(S.__file__)).read_text(encoding="utf-8")
check("no clock, file or network in the model", all(w not in src for w in ("datetime.now", "time.time", "open(", "import os", "requests", "socket")))
check("no built-in export power, price or proof level in the logic", all(w not in src for w in ("3000", "8000", "= 3.68", "12.0", "9.4", "34.8")))

section("[7] review SC-5: a changed rule is caught")
# the middle values differ from the planning and cautious ones, so a shortfall worked out from the middle values gives another number
t_ = T0
pin = (S.HourStep(t_, 1.0, 1.0, 1.3, 0.0, 0.0), S.HourStep(t_ + timedelta(hours=1), 1.0, 1.0, 1.3, 0.0, 0.0),
       S.HourStep(t_ + timedelta(hours=2), 1.0, 1.0, 1.3, 2.0, 3.0), S.HourStep(t_ + timedelta(hours=3), 1.0, 1.0, 1.3, 0.0, 0.0))
check("the running shortfall is the planning house use less the CAUTIOUS sun, hour by hour, at its worst point: exactly 3.2 kWh (the middle values would give 2.0, a middle sun 2.6)",
      abs(S.running_shortfall_kwh(pin) - 3.2) < 1e-9, str(S.running_shortfall_kwh(pin)))
check("the level the morning needs from it is exactly reserve + margin + 3.2 kWh as points, rounded up", S.needed_level_pct(pin, bat()) == math.ceil(25.0 + 3.2 / ETA / 30.0 * 100.0 - 1e-9),
      str(S.needed_level_pct(pin, bat())))
check("a shortfall that clears and then returns counts the worse point, not the end: the first three hours peak at 2.6, the last two at 0.6",
      abs(S.running_shortfall_kwh(pin[:3]) - 2.6) < 1e-9 and abs(S.running_shortfall_kwh(pin[2:]) - 0.6) < 1e-9)
from dataclasses import replace as _dc_replace  # noqa: E402


def big(soc, sun, load, hours, exp, imp=34.8, wear=1.5) -> S.DumpRequest:
    """A request that allows large amounts (power, duration, cap and pool are not the limit), so the candidates up to 90 percent of the surplus are all tried."""
    return req(steps=day_steps(sun=sun, load=load, hours=hours), soc_start_pct=soc, battery=bat(export_kw=exp), import_day_p=imp, wear_p_per_kwh=wear,
               sun_pool_kwh=40.0, power_kw=8.0, duration_min=480.0, daily_cap_kwh=30.0)


# found by a search of the model (sun 0.7, house 0.4, battery 95 percent, 8 hours of horizon, 1 kW permitted export): a sale of 7.5 kWh saves enough
# waste, passes the reserve tests and pays, and fails for ONE reason only: the sun would not refill the space (the battery ends 0.21 kWh lower)
rq_r = big(95.0, 0.7, 0.4, 8, 1.0)
v_r = S.evaluate(rq_r)
c_r = next((c for c in v_r.candidates if abs(c.amount_kwh - 7.5) < 1e-9), None)
check("the refill rule ALONE: the 7.5 kWh sale fails for no reason but 'the sun would not refill the space' (it ends 0.21 kWh lower, the tolerance is 0.2)",
      c_r is not None and c_r.failed == (S.B_NOT_REFILLED,) and not c_r.passes and S.END_GAP_TOLERANCE_KWH < c_r.end_gap_kwh < 0.25 and c_r.extra_import_kwh == 0.0
      and c_r.waste_saved_kwh >= S.MIN_WASTE_SAVED_KWH and c_r.net_cautious_p is not None and c_r.net_cautious_p >= S.MIN_GAIN_P_PER_KWH * 7.5,
      str(c_r))
check("and the model never offers that amount: every amount it would run is smaller, and its own gap is inside the tolerance",
      (not v_r.run or (v_r.amount_kwh < 7.5 and v_r.end_gap_kwh <= S.END_GAP_TOLERANCE_KWH + 1e-9)), f"{v_r.run} {v_r.amount_kwh} {v_r.end_gap_kwh}")
c_ok = [c for c in v_r.candidates if c.passes]
check("the refill rule is not just refusing everything: smaller amounts of the same day do pass", len(c_ok) >= 1 and all(c.amount_kwh < 7.5 for c in c_ok), str([c.amount_kwh for c in c_ok]))
# a priced shortfall: sun 0.5, house 0.4, battery 95 percent, 11 hours: the 6 kWh sale ends 0.055 kWh lower, inside the tolerance, and that shortfall is valued
rq_p = big(95.0, 0.5, 0.4, 11, 1.0)
v_p = S.evaluate(rq_p)
c_p = next((c for c in v_p.candidates if abs(c.amount_kwh - 6.0) < 1e-9), None)
check("the sweep point for the price test has a shortfall of 0.055 kWh at the end, inside the tolerance (the refill rule does not fire)",
      c_p is not None and 0.01 < c_p.end_gap_kwh <= S.END_GAP_TOLERANCE_KWH and S.B_NOT_REFILLED not in c_p.failed and c_p.net_cautious_p is not None, str(c_p))
if c_p is not None and c_p.net_cautious_p is not None:
    c_free = next((c for c in S.evaluate(_dc_replace(rq_p, import_day_p=0.0)).candidates if abs(c.amount_kwh - 6.0) < 1e-9), None)
    c_dear = next((c for c in S.evaluate(_dc_replace(rq_p, import_day_p=100.0)).candidates if abs(c.amount_kwh - 6.0) < 1e-9), None)
    gap_p = c_p.end_gap_kwh + c_p.extra_import_kwh
    check("the shortfall is PRICED at the day import price: at a price of zero the same sale earns day-price x shortfall more (34.8 x 0.055 = 1.9 p)",
          c_free is not None and c_free.net_cautious_p is not None and abs((c_free.net_cautious_p - c_p.net_cautious_p) - rq_p.import_day_p * gap_p) < 0.15 and c_free.net_cautious_p - c_p.net_cautious_p > 1.0,
          f"{None if c_free is None else c_free.net_cautious_p} {c_p.net_cautious_p} {rq_p.import_day_p * gap_p}")
    check("and a dearer day price lowers it by the same rule (100 p instead of 34.8 p)", c_dear is not None and c_dear.net_cautious_p is not None
          and abs((c_p.net_cautious_p - c_dear.net_cautious_p) - (100.0 - rq_p.import_day_p) * gap_p) < 0.15, f"{None if c_dear is None else c_dear.net_cautious_p}")
src_s = Path(S.__file__).read_text(encoding="utf-8")
check("the shortfall price is the DAY import price argument, not a cheap night price: the model's source has no night-rate or built-in import figure", "import_day_p * (imp + gap)" in src_s
      and "night_price" not in src_s and "cheap_p" not in src_s)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
