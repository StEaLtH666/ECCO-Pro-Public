#!/usr/bin/env python3
"""The coordination wiring in intelligence/shadow_cycle.py: the strict night advice (D8) and the one energy plan record, both OFF by default.
SYNTHETIC data only (the fixed fixtures of the planning suites).

  [1] OFF: the envelope is byte for byte what it was, with or without a plan sink, and the entity payloads are identical
  [2] the plan record of a cycle: valid, never above the slot's target, REFILL_FULL while no strict solar test is connected, advice only
  [3] ON: the charge target is never LOWER than with the strict advice off, for no provider, a failing one, a NOT_HIGH one, a HIGH one and junk
  [4] a plan that cannot be built never touches the envelope
  [5] a SUNNY summer evening (review SC-1, SC-2, SC-5): a HIGH sun reaches PROPOSED with a target at or above every floor, the exact strict
      inputs are pinned, the slot target is the one of the slot that covers the charge window (never the 'current' reading), and in-window
  [6] mutants: the strict inputs and the slot source are each needed (a changed one gives another answer)
  [7] round 3 review SC-1: a day-judging provider is asked about the day the charge window ends (the sun the plan spends), at every hour of the day,
      never a day guessed from the clock; a cycle that cannot name the day does not ask and says NOT_HIGH
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _cycle_fixtures as cf  # noqa: E402

from intelligence import advisory_contract as ac  # noqa: E402
from intelligence import night_plan as NP  # noqa: E402
from intelligence import shadow_cycle as sc  # noqa: E402
from intelligence import solar_trust as ST  # noqa: E402
from intelligence.config import SiteConfig  # noqa: E402
from intelligence.synthetic import make_history, solcast_like  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def payload_json(env) -> str:
    return json.dumps({k: [v[0], v[1], v[2]] for k, v in ac.to_entity_payloads(env).items()}, sort_keys=True, default=str)


def target_of(env):
    v = next(i for i in env.items if i.key == "charge_target")
    return v.value if v.status == ac.ItemStatus.OK else None


section("[1] OFF: nothing changes")
inp = cf.cycle_inputs(synthetic_recorded=True)
check("both switches are OFF in the module", sc.STRICT_NIGHT_ADVICE_DEFAULT is False and sc.STRICT_TRUST_PROVIDER is None)
base = sc.run_cycle(inp)
check("the fixture cycle gives a charge target (the cases below mean something)", target_of(base) is not None, str(base.status))
again = sc.run_cycle(inp)
check("the cycle is deterministic", base == again and payload_json(base) == payload_json(again))
env_p, plan = sc.run_cycle_with_plan(inp)
check("with a plan sink the envelope is exactly the same object value and the same entity payloads", env_p == base and payload_json(env_p) == payload_json(base))
sc.STRICT_NIGHT_ADVICE_DEFAULT = False
check("setting the flag to False explicitly changes nothing", sc.run_cycle(inp) == base)
check("no new key reaches the charge-target recommendation while OFF", all("strict_night_advice" not in json.dumps(payload_json(base)) for _ in (0,)))

section("[2] the plan record of a cycle")
check("a plan is built and is a valid record that applies nothing", isinstance(plan, dict) and NP.valid_plan(plan) and plan["applies_nothing"] is True, str(plan)[:200])
nc = plan["night_charge"]
check("no strict solar test is connected: REFILL_FULL or NO_PLAN, never a lowered target", plan["status"] in (NP.ST_REFILL_FULL, NP.ST_NO_PLAN)
      and (nc["plan_target_pct"] is None or nc["plan_target_pct"] == nc["slot_target_pct"]), str(nc))
check("the sun is not HIGH and says why", plan["solar"]["confidence"] == "NOT_HIGH" and isinstance(plan["solar"]["first_blocker"], str))
check("the Dump is no run, advice only", plan["dump"]["would_run"] is False and plan["headroom"]["wanted_kwh"] == 0.0)
check("the record is plain data and small", json.loads(json.dumps(plan)) == plan and len(json.dumps(plan)) < 4096)
blocked_inp = cf.cycle_inputs(synthetic_recorded=False)
env_b, plan_b = sc.run_cycle_with_plan(blocked_inp)
check("a cycle whose items are blocked still never raises, and its plan (if any) is valid", env_b == sc.run_cycle(blocked_inp) and (plan_b is None or NP.valid_plan(plan_b)))
env_x, plan_x = sc.run_cycle_with_plan(cf.cycle_inputs(synthetic_recorded=True, paused=True))
check("a paused cycle has no plan", plan_x is None and env_x == sc.run_cycle(cf.cycle_inputs(synthetic_recorded=True, paused=True)))

section("[3] ON: never lower")
off_target = target_of(base)


class Boom(Exception):
    pass


def high(_i):
    return ST.TrustVerdict(ST.HIGH, 2, {}, (), (), None, None, (), 70)


def not_high(_i):
    return ST.TrustVerdict(ST.NOT_HIGH, 2, {}, (), ("H1_scored_days",), "H1_scored_days", "H1_scored_days: 12 scored days", (), 12)


def raising(_i):
    raise Boom("x")


results = {}
try:
    sc.STRICT_NIGHT_ADVICE_DEFAULT = True
    for name, prov in (("no provider", None), ("a provider that raises", raising), ("a NOT_HIGH verdict", not_high), ("a HIGH verdict", high),
                       ("junk", lambda _i: "HIGH"), ("None", lambda _i: None)):
        sc.STRICT_TRUST_PROVIDER = prov
        env_on, plan_on = sc.run_cycle_with_plan(inp)
        t = target_of(env_on)
        results[name] = (t, plan_on)
        check(f"ON with {name}: the target is not lower than with the strict advice OFF ({off_target} -> {t})", t is not None and t >= off_target - 1e-9, str(t))
        check(f"ON with {name}: the plan record is valid", plan_on is not None and NP.valid_plan(plan_on))
        check(f"ON with {name}: the rest of the envelope is the same shape (same status, same item keys)", env_on.status == base.status
              and [i.key for i in env_on.items] == [i.key for i in base.items] and [f.key for f in env_on.forecasts] == [f.key for f in base.forecasts])
finally:
    sc.STRICT_NIGHT_ADVICE_DEFAULT = False
    sc.STRICT_TRUST_PROVIDER = None
check("a verdict that is not exactly HIGH gives the NOT_HIGH target: no provider, a raising one, NOT_HIGH, junk and None all agree",
      len({results[k][0] for k in ("no provider", "a provider that raises", "a NOT_HIGH verdict", "junk", "None")}) == 1)
check("a HIGH verdict gives a target no higher than the NOT_HIGH one (the sun is credited)", results["a HIGH verdict"][0] <= results["a NOT_HIGH verdict"][0] + 1e-9,
      f"{results['a HIGH verdict'][0]} vs {results['a NOT_HIGH verdict'][0]}")
check("a NOT_HIGH day gives a plan of REFILL_FULL", results["a NOT_HIGH verdict"][1]["status"] in (NP.ST_REFILL_FULL, NP.ST_NO_PLAN))
check("switching the flag back OFF restores the original envelope exactly", sc.run_cycle(inp) == base)

section("[4] a plan that cannot be built never touches the envelope")
saved = NP.build_plan


def broken(_i):
    raise RuntimeError("boom")


try:
    NP.build_plan = broken
    env_f, plan_f = sc.run_cycle_with_plan(inp)
finally:
    NP.build_plan = saved
check("a failing plan builder gives no plan and the same envelope", plan_f is None and env_f == base)
check("the flags are back to OFF", sc.STRICT_NIGHT_ADVICE_DEFAULT is False and sc.STRICT_TRUST_PROVIDER is None)

# ---------------------------------------------------------------------------------------------------------------------
section("[5] a sunny summer evening: the plan can be PROPOSED, with the exact strict inputs")
UTC = timezone.utc
NOWS = datetime(2030, 7, 15, 20, 0, tzinfo=UTC)          # 21:00 local: the evening cycle (the window is 01:00 to 04:30 local, tomorrow)
CFG6 = SiteConfig(pv_array_kwp=cf.FACTS.pv_array_kwp)


def sunny_inputs(now=NOWS, slot_target=100.0, current=20.0, tomorrow_kwh=45.0, rows=None, config_stale=False):
    """The fixed fixture moved to a sunny July: a synthetic sunny history, forecasts that agree with it, the TOU table with the given target on its
    one grid-charge slot, and a 'current target' reading that DIFFERS from it (it follows the active slot, which in the evening is a day slot)."""
    hist = make_history((now - timedelta(days=60)).date(), 61, CFG6, seed=7, clearness=0.9).truncated(now)
    pvh = {"synthetic_forecast": solcast_like(hist, CFG6, over_factor=1.0, noise=0.05)}
    base_i = cf.cycle_inputs(synthetic_recorded=True, now=now)
    table = rows if rows is not None else [dict(r) for r in cf.TOU_TABLE_V2]
    if rows is None:
        table[1] = {**table[1], "target_soc_pct": slot_target}
    day = (now + timedelta(days=1)).date() if now.hour >= 12 else now.date()
    vals = {"pv.forecast_tomorrow_kwh": tomorrow_kwh, "pv.forecast_today_kwh": tomorrow_kwh, "tou.slot_table": table,
            "tou.current_target_soc_pct": current,
            "tariff.import_rates": [{"start": f"{day}T00:00:00+00:00", "end": f"{day}T03:30:00+00:00", "p_per_kwh": 7.5}],
            "tariff.export_rates": [{"start": f"{day}T00:00:00+00:00", "end": f"{day + timedelta(days=1)}T00:00:00+00:00", "p_per_kwh": 15.0}]}
    out = []
    for r in base_i.site_readings:
        if r.key in vals:
            r = replace(r, value=vals[r.key])
        if config_stale and r.key == "liveness.config_poll_changed_at":      # the configuration poll text last changed 2 h ago: every table read through it is old
            r = replace(r, value=now - timedelta(hours=2), observed_at=now - timedelta(hours=2))
        out.append(r)
    return replace(base_i, site_readings=tuple(out), history=hist, pv_forecast_history=pvh)


def run_with(inp_, verdict, strict=True):
    """(envelope, plan, [(ChargeTargetInputs, Advice) of every charge-target call]) with the strict switch and a trust provider set, restored after."""
    calls: list = []
    real_adv = sc.advise_charge_target

    def spy(cfg_, ci):
        adv = real_adv(cfg_, ci)
        calls.append((ci, adv))
        return adv
    sc.advise_charge_target = spy
    sc.STRICT_NIGHT_ADVICE_DEFAULT = strict
    sc.STRICT_TRUST_PROVIDER = verdict
    try:
        e, pl = sc.run_cycle_with_plan(inp_)
    finally:
        sc.advise_charge_target = real_adv
        sc.STRICT_NIGHT_ADVICE_DEFAULT = False
        sc.STRICT_TRUST_PROVIDER = None
    return e, pl, calls


sun = sunny_inputs()
e_on, p_on, c_on = run_with(sun, high)
nc = p_on["night_charge"]
rec_on = c_on[0][1].recommendation
ci_on = c_on[0][0]
check("the sunny evening cycle with a HIGH sun is a valid PROPOSED plan of HIGH confidence (it was never proposed before the review fix)",
      p_on["status"] == NP.ST_PROPOSED and p_on["confidence"] == NP.HIGH and NP.valid_plan(p_on) and p_on["applies_nothing"] is True, str(nc))
check("the slot target is the one of the grid-charge slot (100), not the 'current target' reading (20) and not the battery level (55)", nc["slot_target_pct"] == 100.0, str(nc["slot_target_pct"]))
floors = [nc["advice_target_pct"], nc["morning_level_pct"], nc["morning_level_pct"] + nc["use_until_window_end_kwh"] / math.sqrt(0.85) / 20.0 * 100.0]
check("the plan target is below the slot target and at or above EVERY floor (the advice target, the morning level, the morning level plus the use until the window ends)",
      nc["plan_target_pct"] < nc["slot_target_pct"] and all(nc["plan_target_pct"] >= f - 1e-6 for f in floors) and nc["plan_target_pct"] == 65.0, f"{nc} {floors}")
check("the genuine surplus is judged from the slot's OWN target (100): 17.4 kWh of sun and 1.9 kWh of room, not zero (review SC-1)",
      abs(p_on["surplus"]["genuine_kwh"] - 17.391) < 0.05 and abs(p_on["surplus"]["room_kwh"] - 1.873) < 0.05, str(p_on["surplus"]))
check("the exact strict inputs of the charge target: HIGH-only credit, the morning gap 1.59 kWh, the use until the window ends 3.25 kWh",
      ci_on.pv_credit_high_only is True and ci_on.pv_credit_label == "HIGH" and abs(ci_on.morning_gap_kwh - 1.5923) < 0.005 and abs(ci_on.use_until_window_end_kwh - 3.2513) < 0.005,
      f"{ci_on.pv_credit_high_only} {ci_on.pv_credit_label} {ci_on.morning_gap_kwh} {ci_on.use_until_window_end_kwh}")
check("the strict advice record: the need is the gap plus the use (4.84 kWh), the target 65 percent, the sun credited up to the demand",
      rec_on["target_soc_pct"] == 65.0 and abs(rec_on["net_need_kwh"] - 4.844) < 0.01 and abs(rec_on["pv_credit_used_kwh"] - 31.085) < 0.01
      and rec_on["strict_night_advice"]["closed_form_need_kwh"] == 0.0 and abs(rec_on["strict_night_advice"]["morning_gap_kwh"] - 1.5923) < 0.005, str(rec_on["strict_night_advice"]))
e_off, p_off, c_off = run_with(sun, high, strict=False)
check("ON is strictly HIGHER than OFF on a sunny day (65 against 35): the strict advice bites, so 'never lower' is a real test here", target_of(e_on) == 65.0 and target_of(e_off) == 35.0
      and target_of(e_on) > target_of(e_off), f"{target_of(e_on)} {target_of(e_off)}")
e_nh, p_nh, c_nh = run_with(sun, not_high)
check("a NOT_HIGH sun: no sun is credited (a LOW label), the gap is the whole demand, the target is the full 100 and the plan is REFILL_FULL with the reason",
      c_nh[0][0].pv_credit_label == "LOW" and c_nh[0][1].recommendation["pv_credit_used_kwh"] == 0.0 and c_nh[0][0].morning_gap_kwh > 20.0 and target_of(e_nh) == 100.0
      and p_nh["status"] == NP.ST_REFILL_FULL and "SUN_NOT_HIGH" in p_nh["reason_codes"], str(p_nh["reason_codes"]))
check("the sun credited with HIGH is higher than with NOT_HIGH, and the target the other way round (the trust gate matters)",
      c_on[0][1].recommendation["pv_credit_used_kwh"] > c_nh[0][1].recommendation["pv_credit_used_kwh"] and target_of(e_on) < target_of(e_nh))

# SC-2: the slot target comes from the slot that covers the window
for cur in (5.0, 0.0, 100.0, 80.0):
    _e, pl_c, _c = run_with(sunny_inputs(slot_target=80.0, current=cur), high)
    check(f"slot 80 with a 'current target' reading of {cur:g}: the plan's slot target is 80, and the plan is built from it", pl_c is not None and pl_c["night_charge"]["slot_target_pct"] == 80.0
          and pl_c["status"] == NP.ST_PROPOSED and pl_c["night_charge"]["plan_target_pct"] < 80.0 and NP.valid_plan(pl_c), str(pl_c and pl_c["night_charge"]))
_e, pl_60, _c = run_with(sunny_inputs(slot_target=60.0), high)
check("a slot target below the floors gives REFILL_FULL at the slot target, with the floor named (not a false 'no surplus')", pl_60["status"] == NP.ST_REFILL_FULL
      and pl_60["night_charge"]["plan_target_pct"] == 60.0 and "FLOOR_AT_SLOT" in pl_60["reason_codes"] and "NO_SURPLUS_EXPECTED" not in pl_60["reason_codes"], str(pl_60["reason_codes"]))
rows2 = [dict(r) for r in cf.TOU_TABLE_V2]
rows2[2] = {**rows2[2], "charge_source": "Grid", "flags_raw": ac.TOU_CHARGE_SOURCE_BITS["Grid"] | ac.TOU_MODE_BITS["General"], "target_soc_pct": 70.0}
_e, pl_two, _c = run_with(sunny_inputs(rows=rows2), high)
check("two grid-charge slots with different targets: no one agreed value, so NO_PLAN with no number (never a guess)", pl_two is not None and pl_two["status"] == NP.ST_NO_PLAN
      and pl_two["night_charge"]["plan_target_pct"] is None and "SLOT_TARGET_UNKNOWN" in pl_two["reason_codes"], str(pl_two and pl_two["reason_codes"]))
rows3 = [dict(r) for r in cf.TOU_TABLE_V2]
rows3[2] = {**rows3[2], "charge_source": "Grid", "flags_raw": ac.TOU_CHARGE_SOURCE_BITS["Grid"] | ac.TOU_MODE_BITS["General"], "target_soc_pct": rows3[1]["target_soc_pct"]}
_e, pl_same, _c = run_with(sunny_inputs(rows=rows3), high)
check("two grid-charge slots that AGREE give their one value", pl_same is not None and pl_same["night_charge"]["slot_target_pct"] == 80.0, str(pl_same and pl_same["night_charge"]))
_e, pl_old, _c = run_with(sunny_inputs(config_stale=True), high)
check("the configuration poll gone old (so the slot table is old): no plan number, never a lowered target", pl_old is None or (pl_old["night_charge"]["plan_target_pct"] is None
      and pl_old["status"] == NP.ST_NO_PLAN), str(pl_old and (pl_old["status"], pl_old["night_charge"])))
# inside the window: 02:30 local on the 16th (01:30 UTC), the current slot is the grid slot itself
inw = datetime(2030, 7, 16, 0, 30, tzinfo=UTC)
_e, pl_in, _c = run_with(sunny_inputs(now=inw, slot_target=100.0, current=20.0), high)
check("inside the charge window, with a 'current target' reading that differs from the slot's, the slot target is still the slot's own (100) and the record is valid",
      pl_in is not None and pl_in["night_charge"]["slot_target_pct"] == 100.0 and NP.valid_plan(pl_in), str(pl_in and pl_in["night_charge"]))

section("[6] mutants: a changed strict input or slot source gives another answer")
real_kw = sc._strict_night_kwargs
real_trust = sc._strict_trust_high
real_slot = sc._night_slot_target


def mutant_run(**patches):
    saved = {k: getattr(sc, k) for k in patches}
    for k, v in patches.items():
        setattr(sc, k, v)
    try:
        return run_with(sun, high)
    finally:
        for k, v in saved.items():
            setattr(sc, k, v)


e_m, p_m, _c = mutant_run(_strict_night_kwargs=lambda *a, **k: {**real_kw(*a, **k), "morning_gap_kwh": None})
check("mutant: the morning gap dropped gives a LOWER target than the real 65 (so the exact value above catches it)", target_of(e_m) < 65.0, str(target_of(e_m)))
e_m, p_m, _c = mutant_run(_strict_night_kwargs=lambda *a, **k: {**real_kw(*a, **k), "use_until_window_end_kwh": None})
check("mutant: the use until the window ends dropped gives a LOWER target", target_of(e_m) < 65.0, str(target_of(e_m)))
e_m, p_m, _c = mutant_run(_strict_night_kwargs=lambda *a, **k: {**real_kw(*a, **k), "pv_credit_high_only": False})
check("mutant: the sun credited without the HIGH-only rule does not change a HIGH day (the rule matters only for a day that is not HIGH)", target_of(e_m) == 65.0)
saved_prov = sc.STRICT_TRUST_PROVIDER
sc.STRICT_NIGHT_ADVICE_DEFAULT, sc.STRICT_TRUST_PROVIDER = True, not_high
sc._strict_trust_high = lambda i, day=None: (True, None)
try:
    e_m, p_m = sc.run_cycle_with_plan(sun)
finally:
    sc._strict_trust_high = real_trust
    sc.STRICT_NIGHT_ADVICE_DEFAULT, sc.STRICT_TRUST_PROVIDER = False, None
check("mutant: the sun credited without trust (a NOT_HIGH day read as HIGH) gives a LOWER target than the honest 100", target_of(e_m) < 100.0, str(target_of(e_m)))
e_m, p_m, _c = mutant_run(_night_slot_target=lambda cw, t: 55.0)
check("mutant: the slot target read from the battery level gives a different plan, so the exact slot target above catches it", p_m["night_charge"]["slot_target_pct"] != 100.0)
check("the module switches are back to OFF and the originals restored", sc.STRICT_NIGHT_ADVICE_DEFAULT is False and sc.STRICT_TRUST_PROVIDER is None
      and sc._strict_night_kwargs is real_kw and sc._strict_trust_high is real_trust and sc._night_slot_target is real_slot)

section("[7] the day the strict test is asked about (review SC-1)")


class DayProvider:
    """A provider that judges one named day: HIGH for the days in `clear`, NOT_HIGH (rain) for any other. It records every day it is asked about."""
    judges_a_day = True

    def __init__(self, clear):
        self.clear, self.asked = set(clear), []

    def __call__(self, _inputs, day):
        self.asked.append(day)
        if day in self.clear:
            return ST.TrustVerdict(ST.HIGH, 2, {}, (), (), None, None, (), 70)
        return ST.TrustVerdict(ST.NOT_HIGH, 2, {}, (), ("H5_decision_day",), "H5_decision_day", "H5_decision_day: rain or heavy cloud expected", (), 70)


D15, D16 = date(2030, 7, 15), date(2030, 7, 16)
# 15 July 2030 is British Summer Time (UTC+1); the grid-charge slot is 01:00 to 04:30 local. clear today, rain tomorrow.
for label, utc_now, want in (("02:00 local, inside the window that ends at 04:30 today", datetime(2030, 7, 15, 1, 0, tzinfo=UTC), D15),
                             ("07:00 local, the window of tonight ends tomorrow", datetime(2030, 7, 15, 6, 0, tzinfo=UTC), D16),
                             ("15:00 local", datetime(2030, 7, 15, 14, 0, tzinfo=UTC), D16),
                             ("19:59 local (a clock rule of four hours still says today)", datetime(2030, 7, 15, 18, 59, tzinfo=UTC), D16),
                             ("20:01 local", datetime(2030, 7, 15, 19, 1, tzinfo=UTC), D16)):
    prov = DayProvider({D15})
    _e, pl_c, _c = run_with(sunny_inputs(now=utc_now), prov)
    check(f"{label}: the provider is asked about {want} only (never a day guessed from the clock)", prov.asked and set(prov.asked) == {want}, str(prov.asked))
    # clear today and rain tomorrow: the plan can be HIGH only at 02:00, when the sun it spends is today's
    got_high = pl_c is not None and pl_c["solar"]["confidence"] == "HIGH"
    check(f"{label}: with clear weather today and rain tomorrow the plan's sun is {'HIGH (today)' if want == D15 else 'NOT HIGH (tomorrow is the day spent)'}",
          got_high is (want == D15) and (want == D15 or (pl_c is not None and pl_c["status"] != NP.ST_PROPOSED)), str(pl_c and (pl_c["solar"], pl_c["status"])))
    # the same weather the other way round: rain today, clear tomorrow
    prov2 = DayProvider({D16})
    _e, pl_c2, _c = run_with(sunny_inputs(now=utc_now), prov2)
    check(f"{label}: with rain today and clear weather tomorrow the plan's sun is {'NOT HIGH' if want == D15 else 'HIGH'}", (pl_c2["solar"]["confidence"] == "HIGH") is (want == D16), str(pl_c2["solar"]))

real_judged = sc._judged_day
sc._judged_day = lambda cw, tz: (datetime(2030, 7, 15, 6, 0, tzinfo=UTC) + timedelta(hours=4)).astimezone(timezone(timedelta(hours=1))).date()   # mutant: now + 4 hours, local
try:
    prov_m = DayProvider({D15})
    _e, pl_m, _c = run_with(sunny_inputs(now=datetime(2030, 7, 15, 6, 0, tzinfo=UTC)), prov_m)
finally:
    sc._judged_day = real_judged
check("mutant: a day taken from the clock (now plus four hours) at 07:00 asks about today and credits the sun (HIGH), so the checks above need the window's own day",
      set(prov_m.asked) == {D15} and pl_m["solar"]["confidence"] == "HIGH")
sc._judged_day = lambda cw, tz: None
try:
    prov_n = DayProvider({D15, D16})
    _e, pl_n, _c = run_with(sunny_inputs(), prov_n)
finally:
    sc._judged_day = real_judged
check("a cycle that cannot name the day does not ask a day-judging provider at all, the sun is NOT HIGH and the text says why", prov_n.asked == [] and pl_n["solar"]["confidence"] == "NOT_HIGH"
      and "cannot be named" in (pl_n["solar"]["first_blocker"] or ""), str(pl_n["solar"]))
asked_one = []


def legacy(inputs):
    asked_one.append(inputs)
    return ST.TrustVerdict(ST.HIGH, 2, {}, (), (), None, None, (), 70)


_e, pl_l, _c = run_with(sunny_inputs(), legacy)
check("a provider that does not say it judges a day is still called with the inputs alone (the earlier contract)", len(asked_one) >= 1 and pl_l["solar"]["confidence"] == "HIGH")
check("the day is the local date of the window's end: a window that ends 04:30 tomorrow is tomorrow, and with no window or no zone it is None",
      sc._judged_day(None, None) is None and sc._judged_day(SimpleNamespace(end=datetime(2030, 7, 16, 3, 30, tzinfo=UTC)), None) is None
      and sc._judged_day(SimpleNamespace(end=datetime(2030, 7, 16, 3, 30, tzinfo=UTC)), sc.zone("Europe/London")) == D16
      and sc._judged_day(SimpleNamespace(end=datetime(2030, 7, 15, 23, 30, tzinfo=UTC)), sc.zone("Europe/London")) == D16)
check("the originals are restored and the flags are OFF", sc._judged_day is real_judged and sc.STRICT_NIGHT_ADVICE_DEFAULT is False and sc.STRICT_TRUST_PROVIDER is None)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
