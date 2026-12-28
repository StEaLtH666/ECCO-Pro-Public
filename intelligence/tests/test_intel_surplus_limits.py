#!/usr/bin/env python3
"""The solar-surplus model's amount limits, benefit rule, poor-sun rule and graded question, each proved to bite (pull request 96 coverage gaps CI-G1, CI-G2, CI-G5 and CI-G6).
Synthetic days only (the fictional year 2030). It does not change test_intel_surplus.py; it adds the checks that suite never makes decisive.

intelligence/surplus.py decides how much battery energy an automatic Dump to Grid may sell. Nothing can act on it today (no caller, hooks empty), but before it is ever connected every ceiling must be
proven to bind, because each of them can be deleted and the older suite still passes (the probe of 28 Dec: 0 of 53 replicated assertions fail for any of the changes below).

  [1] CI-G1  amount limits    the sun pool, the level above the stop floor, the daily cap and power times duration each cap the largest candidate on their own; a property sweep: no candidate is above any limit
  [2] CI-G2  benefit rule     a sale must pay after battery wear: the minimum gain, the central gain, the wear term and the stage 3 per-run minimum each decide a verdict on their own
  [3] CI-G5  other rules      the poor-sun share (30 percent, typed here independently), the stop level above the feature range, the 0.9 share of the genuine surplus
  [4] CI-G6  the question     the surplus question that the grading log records: it keeps the origin gates out, keeps its 15 percent margin, and is joined with the full answer
  [5] mutation  fifteen in-memory copies of surplus.py (each limit, rule and margin changed alone) are each caught by the intended group

Test-only. Pure arithmetic: no clock, no file, no network.
"""

from __future__ import annotations

import itertools
import math
import sys
import types
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from intelligence import surplus as REAL  # noqa: E402
from intelligence import would_dump as wd  # noqa: E402

FAILURES: list[str] = []
UTC = timezone.utc
T0 = datetime(2030, 6, 12, 5, 0, tzinfo=UTC)
ETA = math.sqrt(0.85)
SHAPE = [0.2, 0.6, 1.5, 3.0, 4.5, 5.5, 6.0, 6.0, 5.5, 4.5, 3.0, 1.5, 0.6, 0.2]
LOAD = [0.7, 0.9, 1.1, 1.0, 1.0, 1.0, 1.0, 1.1, 1.2, 1.5, 1.8, 1.8, 1.4, 1.1, 0.9, 0.8, 0.7, 0.7, 0.6]


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


# ---------------------------------------------------------------------------------------------------------------------
# helpers (the same days as test_intel_surplus.py: copied, not imported, so that a suite is never run by importing it)
# ---------------------------------------------------------------------------------------------------------------------
def bat(M, export_kw=2.5, reserve=20.0, margin=5.0, cap=30.0):
    return M.BatteryParams(cap, ETA, 100.0, reserve, margin, export_kw)


def day_steps(M, sun=1.0, load=1.0, sun_lo=0.75, load_hi=1.3, hours=19, price=12.0):
    out = []
    for i in range(hours):
        pv = SHAPE[i] * sun if i < len(SHAPE) else 0.0
        ld = LOAD[i] * load if i < len(LOAD) else 0.6 * load
        out.append(M.HourStep(T0 + timedelta(hours=i), 1.0, ld, ld * load_hi, pv * sun_lo, pv, price))
    return tuple(out)


def req(M, **kw):
    base = dict(soc_start_pct=80.0, steps=day_steps(M, load=0.7), battery=bat(M), export_price_now_p=12.0, import_day_p=34.8, wear_p_per_kwh=1.5,
                trust_high=True, prices_ok=True, night_charge_planned=False, bought_last_night_kwh=0.0, sun_pool_kwh=10.0,
                power_kw=2.5, duration_min=120.0, daily_cap_kwh=5.0)
    base.update(kw)
    return M.DumpRequest(**base)


def largest(v):
    return v.candidates[-1].amount_kwh if v.candidates else None


def big_day(M, **kw):
    """CI-G1 (1): sun 0.7, house 0.4, 8 hours, export 1 kW, start 95, pool 40, cap 30, 8 kW for 480 minutes."""
    base = dict(soc_start_pct=95.0, steps=day_steps(M, sun=0.7, load=0.4, hours=8), battery=bat(M, export_kw=1.0), sun_pool_kwh=40.0, daily_cap_kwh=30.0, power_kw=8.0, duration_min=480.0)
    base.update(kw)
    return req(M, **base)


def floor_half(x):
    return math.floor(x / 0.5 + 1e-9) * 0.5


# ---------------------------------------------------------------------------------------------------------------------
# the cases: each takes the module under test and reports through emit(name, ok, detail)
# ---------------------------------------------------------------------------------------------------------------------
def group_1(M, emit):
    v = M.evaluate(big_day(M))
    emit("1: the big day: the largest candidate is 7.5 kWh and the run is 6.5 kWh (nothing but the 0.9 share and the benefit rule limit it)", v.run and largest(v) == 7.5 and v.amount_kwh == 6.5, f"{v.run} {largest(v)} {v.amount_kwh}")
    for label, kw, want_blocker in (("a sun pool of 1.0 kWh", dict(sun_pool_kwh=1.0), None), ("a daily cap of 1.0 kWh", dict(daily_cap_kwh=1.0), None), ("1 kW for 60 minutes", dict(power_kw=1.0, duration_min=60.0), None),
                                    ("8 kW into a 2 kW export for 30 minutes", dict(battery=bat(M, export_kw=2.0), power_kw=8.0, duration_min=30.0), None)):
        w = M.evaluate(big_day(M, **kw))
        emit(f"1: {label}: the largest candidate is exactly 1.0 kWh and the amount is at most 1.0", largest(w) == 1.0 and w.amount_kwh <= 1.0 + 1e-9, f"{largest(w)} {w.amount_kwh}")
    w = M.evaluate(big_day(M, sun_pool_kwh=0.4))
    emit("1: a sun pool of 0.4 kWh (less than one step) is SUN_POOL_EMPTY and no candidate exists", w.first_blocker == M.B_SUN_POOL and not w.run and largest(w) is None, f"{w.first_blocker} {largest(w)}")
    # (3) a day on which the stop floor binds: eight dark hours (1.0 / 1.2 kWh) then six sunny hours (5.0 / 6.0 against 0.5 / 0.6); needed level 60
    dark = [M.HourStep(T0 + timedelta(hours=i), 1.0, 1.0, 1.2, 0.0, 0.0, 12.0) for i in range(8)]
    sun = [M.HourStep(T0 + timedelta(hours=8 + i), 1.0, 0.5, 0.6, 5.0, 6.0, 12.0) for i in range(6)]
    for add in (5.0, 8.0):
        v = M.evaluate(req(M, soc_start_pct=60.0 + add, steps=tuple(dark + sun)))
        limit = add / 100.0 * 30.0 * ETA                       # the level above the stop floor, in kWh (needed level 60: typed from the day's own arithmetic)
        emit(f"1: the stop floor binds (start {60 + add:.0f} percent, needed level 60): the largest candidate is that limit {limit:.3f} rounded down to 0.5 kWh = {floor_half(limit)}",
             v.needed_level_pct == 60.0 and largest(v) == floor_half(limit), f"{v.needed_level_pct} {largest(v)} {floor_half(limit)}")
    # (2) the property sweep: no candidate above any limit, and every limit binds somewhere in the sweep
    binds = {"pool": 0, "cap": 0, "power": 0, "level": 0, "share": 0}
    bad: list[str] = []
    n = 0
    for sun_f, load_f, soc, exp, pool, cap, pw in itertools.product((0.7, 1.0), (0.4, 0.7), (75.0, 95.0), (1.0, 2.5), (1.0, 3.0, 40.0), (None, 1.0, 30.0), ((None, None), (1.0, 60.0), (8.0, 480.0))):
        r = req(M, soc_start_pct=soc, steps=day_steps(M, sun=sun_f, load=load_f), battery=bat(M, export_kw=exp), sun_pool_kwh=pool, daily_cap_kwh=cap, power_kw=pw[0], duration_min=pw[1])
        v = M.evaluate(r)
        if not v.candidates:
            continue
        n += 1
        floor_pct = max(v.needed_level_pct, 10.0)
        lim = {"share": 0.9 * v.genuine_surplus_kwh + 0.001, "pool": pool, "level": (soc - floor_pct) / 100.0 * 30.0 * ETA + 1e-9}
        if cap is not None:
            lim["cap"] = cap
        if pw[0] is not None:
            lim["power"] = min(pw[0], exp) * pw[1] / 60.0
        top = largest(v)
        for c in v.candidates:
            for k, x in lim.items():
                if c.amount_kwh > x + 1e-9:
                    bad.append(f"{k}: {c.amount_kwh} > {x:.3f} at sun {sun_f} load {load_f} soc {soc} exp {exp} pool {pool} cap {cap} pw {pw}")
            if soc - c.amount_kwh / ETA / 30.0 * 100.0 < floor_pct - 1e-6:
                bad.append(f"level after the sale below the floor at {c.amount_kwh}")
        for k, x in lim.items():
            if floor_half(x - (0.001 if k == "share" else 0.0)) == top:
                binds[k] += 1
    emit(f"1: the sweep ({n} requests with candidates): no candidate is above the 0.9 share of the genuine surplus, the pool, the daily cap, power times duration or the level above the stop floor", not bad, "; ".join(bad[:3]))
    emit("1: and the sweep is not empty of bites: every one of the five limits is the binding one in at least three requests", all(x >= 3 for x in binds.values()), str(binds))


def group_2(M, emit):
    g2 = dict(soc_start_pct=92.0, steps=day_steps(M, sun=0.8, load=0.6, hours=11), battery=bat(M, export_kw=2.0), sun_pool_kwh=12.0, daily_cap_kwh=10.0, power_kw=4.0, duration_min=180.0)
    v = M.evaluate(req(M, **g2))
    by = {c.amount_kwh: c for c in v.candidates}
    emit("2: the sweep point (sun 0.8, house 0.6, start 92, export 2 kW, 11 hours): no run", not v.run and v.amount_kwh == 0.0, f"{v.run} {v.amount_kwh}")
    emit("2: its 2.5 kWh candidate fails for NET_BENEFIT_TOO_LOW only (cautious gain 0.8 p, it needs 2.5 p)", by[2.5].failed == (M.B_BENEFIT,) and abs(by[2.5].net_cautious_p - 0.8) < 0.011 and not by[2.5].passes, f"{by[2.5]}")
    emit("2: its 3.0 kWh candidate has a negative cautious gain and fails the benefit rule too", by[3.0].net_cautious_p < 0 and M.B_BENEFIT in by[3.0].failed, f"{by[3.0]}")
    emit("2: no candidate of that day passes", not any(c.passes for c in v.candidates) and M.B_BENEFIT in v.blockers, str(v.blockers))
    # (2) the wear term: each candidate's cautious gain falls by exactly the wear difference times the amount
    lo, hi = M.evaluate(req(M, wear_p_per_kwh=1.5)), M.evaluate(req(M, wear_p_per_kwh=3.5))
    diffs = [abs((a.net_cautious_p - b.net_cautious_p) - 2.0 * a.amount_kwh) for a, b in zip(lo.candidates, hi.candidates)]
    emit("2: wear 1.5 against 3.5 p per kWh: every candidate's cautious gain differs by exactly 2.0 p x the amount (within 0.02 p)", len(diffs) >= 8 and max(diffs) <= 0.02, f"{len(diffs)} {max(diffs) if diffs else None}")
    # (3) wear so high that every candidate loses
    vh = M.evaluate(req(M, wear_p_per_kwh=50.0))
    emit("2: a wear price of 50 p per kWh: no run and NET_BENEFIT_TOO_LOW in the blockers (first of them)", not vh.run and M.B_BENEFIT in vh.blockers and vh.first_blocker == M.B_BENEFIT, f"{vh.first_blocker} {vh.blockers}")
    # (4) the central gain: cautious passes, central does not
    g4 = dict(soc_start_pct=92.0, steps=day_steps(M, sun=1.0, load=1.0, hours=19), battery=bat(M, export_kw=2.0))
    v4 = M.evaluate(req(M, **g4))
    by4 = {c.amount_kwh: c for c in v4.candidates}
    only = [a for a in (1.5, 2.0) if by4[a].failed == (M.B_BENEFIT,) and by4[a].net_cautious_p >= M.MIN_GAIN_P_PER_KWH * a and by4[a].net_central_p <= 0]
    emit("2: on the sun 1.0 / house 1.0 point the 1.5 and 2.0 kWh candidates pass the cautious minimum but have a central gain of zero or less: they fail for the benefit rule only", only == [1.5, 2.0], str({a: (by4[a].failed, by4[a].net_cautious_p, by4[a].net_central_p) for a in (1.5, 2.0)}))
    emit("2: so the run there is the 2.5 kWh candidate, not the 2.0 one that has the best cautious gain", v4.run and v4.amount_kwh == 2.5, f"{v4.run} {v4.amount_kwh}")
    # (5) the stage 3 minimum per run
    base = M.evaluate(req(M))
    best = max(c.net_cautious_p for c in base.candidates if c.passes)
    emit("2: base request: a run of 3.5 kWh with a best cautious gain of 6.75 p", base.run and base.amount_kwh == 3.5 and abs(best - 6.75) < 0.011, f"{base.amount_kwh} {best}")
    v1000 = M.evaluate(req(M, min_run_gain_p=1000.0))
    emit("2: a per-run minimum of 1000 p: no run, NET_BENEFIT_TOO_LOW", not v1000.run and v1000.first_blocker == M.B_BENEFIT, f"{v1000.run} {v1000.first_blocker}")
    v0 = M.evaluate(req(M, min_run_gain_p=0.0))
    emit("2: a per-run minimum of 0 leaves the 3.5 kWh run unchanged", v0.run and v0.amount_kwh == 3.5, f"{v0.amount_kwh}")
    emit("2: a minimum 0.05 p below the best cautious gain still runs", M.evaluate(req(M, min_run_gain_p=best - 0.05)).run, "")
    emit("2: a minimum 0.05 p above the best cautious gain does not", not M.evaluate(req(M, min_run_gain_p=best + 0.05)).run, "")


def group_3(M, emit):
    g5 = dict(soc_start_pct=92.0, steps=day_steps(M, sun=1.0, load=1.0, hours=19), battery=bat(M, export_kw=2.0), sun_pool_kwh=20.0, daily_cap_kwh=30.0, power_kw=None, duration_min=None)
    v = M.evaluate(req(M, **g5))
    by = {c.amount_kwh: c for c in v.candidates}
    emit("3: sun 1.0 / house 1.0 / start 92 / export 2 kW / 19 hours: a run of 2.5 kWh", v.run and v.amount_kwh == 2.5, f"{v.run} {v.amount_kwh}")
    emit("3: its candidates 4.0, 4.5, 5.0 and 5.5 kWh fail for RESERVE_AT_RISK_ON_POOR_SUN only", all(by[a].failed == (M.B_POOR_SUN,) for a in (4.0, 4.5, 5.0, 5.5)), str({a: by[a].failed for a in (4.0, 4.5, 5.0, 5.5)}))
    # the independent check: the cautious sun at 30 percent (the figure typed here, not taken from the module), the house at its planning value
    steps = g5["steps"]
    poor30 = [(s.hours, s.load_p90, s.pv_p10 * 0.30, s.export_p) for s in steps]
    full = [(s.hours, s.load_p90, s.pv_p10 * 1.00, s.export_p) for s in steps]

    def imports(path, a):
        return REAL.simulate(92.0 - a / ETA / 30.0 * 100.0, path, bat(REAL, export_kw=2.0)).import_kwh
    emit("3: independent simulation with the sun at 0.30 x the cautious value: the house needs the grid for a 4.0 kWh sale and not for 2.5", imports(poor30, 4.0) > 1e-9 and imports(poor30, 2.5) <= 1e-9, f"{imports(poor30, 4.0)} {imports(poor30, 2.5)}")
    emit("3: with the sun at 1.00 x the cautious value neither sale needs the grid (so the rule is the 30 percent, not the cautious path)", imports(full, 4.0) <= 1e-9 and imports(full, 2.5) <= 1e-9, f"{imports(full, 4.0)} {imports(full, 2.5)}")
    # the stop level above the feature range
    dark = [M.HourStep(T0 + timedelta(hours=i), 1.0, 2.0, 2.5, 0.0, 0.0, 12.0) for i in range(8)]
    sun = [M.HourStep(T0 + timedelta(hours=8 + i), 1.0, 0.5, 0.6, 5.0, 6.0, 12.0) for i in range(6)]
    vs = M.evaluate(req(M, soc_start_pct=100.0, steps=tuple(dark + sun)))
    emit("3: eight dark hours (2.0 / 2.5 kWh) then six sunny ones: the level to keep is 98 and the FIRST blocker is STOP_LEVEL_ABOVE_FEATURE_RANGE", vs.needed_level_pct == 98.0 and vs.first_blocker == M.B_STOP_RANGE and not vs.run, f"{vs.needed_level_pct} {vs.first_blocker} {vs.blockers}")
    emit("3: NO_USEFUL_SUN and NO_HEADROOM are not among its blockers (they would hide the rule if they were)", M.B_NO_SUN not in vs.blockers and M.B_NO_HEADROOM not in vs.blockers, str(vs.blockers))
    light = [M.HourStep(T0 + timedelta(hours=i), 1.0, 1.0, 1.2, 0.0, 0.0, 12.0) for i in range(8)]
    vl = M.evaluate(req(M, soc_start_pct=100.0, steps=tuple(light + sun)))
    emit("3: with lighter dark hours (level to keep 60) the rule is not listed and the day runs", vl.needed_level_pct <= 90.0 and M.B_STOP_RANGE not in vl.blockers and vl.run, f"{vl.needed_level_pct} {vl.blockers} {vl.run}")
    # the 0.9 share of the genuine surplus
    gs = v.genuine_surplus_kwh
    emit("3: with the other limits loose the largest candidate is 0.9 x the genuine surplus rounded down to 0.5 kWh and is below 1.0 x of it", largest(v) == floor_half(0.9 * gs) and largest(v) < floor_half(1.0 * gs), f"{largest(v)} {floor_half(0.9 * gs)} {floor_half(gs)} gs={gs}")


def group_4(M, emit):
    b = req(M)
    for label, kw, blocker in (("a night charge planned", dict(night_charge_planned=True), M.B_NIGHT_CHARGE), ("3 kWh bought last night", dict(bought_last_night_kwh=3.0), M.B_BOUGHT), ("a sun pool of 0", dict(sun_pool_kwh=0.0), M.B_SUN_POOL)):
        v = M.evaluate(replace(b, **kw))
        emit(f"4: {label}: run False with {blocker} first, but the question answers go: model_run True, 4.5 kWh", not v.run and v.first_blocker == blocker and v.model_run is True and v.model_amount_kwh == 4.5, f"{v.run} {v.first_blocker} {v.model_run} {v.model_amount_kwh}")
        rv = v.as_record_verdict()
        emit(f"4: {label}: the record verdict carries both answers", rv["run"] is False and rv["model_run"] is True and rv["model_amount_kwh"] == 4.5, str(rv))
    inp = wd.WouldDumpInputs(day=T0.date(), asof_utc=T0 - timedelta(hours=9), soc_pct=60.0, effective_reserve_pct=20.0, capacity_kwh=30.0, permitted_export_kw=3.0, solar_p10_kwh=22.0, solar_p50_kwh=30.0,
                             house_p90_kwh=16.0, trust_label="HIGH", export_price_p=12.0, wear_p_per_kwh=1.5, bought_last_night_kwh=0.0)
    rec = wd.build_record(inp, M.evaluate(replace(b, night_charge_planned=True)).as_record_verdict())
    emit("4: the would-dump record keeps model_run True and run False for a night charge planned", rec["verdict"]["model_run"] is True and rec["verdict"]["run"] is False and rec["verdict"]["first_blocker"] == M.B_NIGHT_CHARGE and wd.valid_record(rec), str(rec["verdict"]))
    # (2) the full answer refuses on the planning house use (1.3 x), the question (1.15 x) accepts
    r2 = req(M, steps=day_steps(M, sun=0.9, load=0.55), soc_start_pct=80.0)
    v2 = M.evaluate(r2)
    emit("4: a day the full answer refuses on the planning house use but the question accepts (1.15 x the middle use): run False, model_run True", not v2.run and v2.model_run is True and v2.first_blocker == M.B_NO_WASTE and v2.model_amount_kwh == 1.0, f"{v2.run} {v2.model_run} {v2.first_blocker} {v2.model_amount_kwh}")
    # (3) the question refuses at 1.15 x but would pass at 1.0 x
    r3 = req(M, steps=day_steps(M, sun=0.9, load=0.65), soc_start_pct=80.0)
    v3 = M.evaluate(r3)
    flat = tuple(replace(t, load_p90=t.load_p50) for t in r3.steps)
    q0 = M._evaluate(replace(r3, trust_high=True, night_charge_planned=False, bought_last_night_kwh=0.0, sun_pool_kwh=30.0, steps=flat))
    emit("4: a day the question refuses at 1.15 x the middle use but would pass at 1.0 x: model_run False (the margin is real)", q0.run and v3.model_run is False and not v3.run, f"{q0.run} {v3.model_run} {v3.run}")
    # (4) trust False together with an origin gate
    v4 = M.evaluate(replace(b, trust_high=False, night_charge_planned=True))
    emit("4: no trust together with a night charge planned: the blockers start with TRUST_NOT_HIGH and model_run is still True", v4.blockers[0] == M.B_TRUST and M.B_NIGHT_CHARGE in v4.blockers and v4.model_run is True and not v4.run, f"{v4.blockers} {v4.model_run}")


GROUPS = {"1": group_1, "2": group_2, "3": group_3, "4": group_4}


def run_groups(M, emit, which=None):
    for k, fn in GROUPS.items():
        if which is None or k in which:
            fn(M, emit)


for k in GROUPS:
    section({"1": "[1] CI-G1 the amount limits", "2": "[2] CI-G2 the benefit rule", "3": "[3] CI-G5 the poor-sun share, the stop range and the 0.9 share", "4": "[4] CI-G6 the graded question"}[k])
    GROUPS[k](REAL, check)

# ---------------------------------------------------------------------------------------------------------------------
section("[5] mutation: in-memory copies of surplus.py")
SRC = (ROOT / "intelligence" / "surplus.py").read_text(encoding="utf-8")
_N = [0]


def variant(old: str, new: str):
    assert SRC.count(old) == 1, f"the old text occurs {SRC.count(old)} times: {old[:60]!r}"
    _N[0] += 1
    name = f"_pr96cov_surplus_variant_{_N[0]}"
    mod = types.ModuleType(name)
    mod.__file__ = name
    sys.modules[name] = mod
    exec(compile(SRC.replace(old, new), name, "exec"), mod.__dict__)
    return mod


MUTS = [
    ("1a the sun pool is not a limit", "limits = [GS_SHARE * gs, float(req.sun_pool_kwh), (soc0 - stop_floor) / 100.0 * cap * eta]", "limits = [GS_SHARE * gs, (soc0 - stop_floor) / 100.0 * cap * eta]", {"1"}),
    ("1b the level above the stop floor is not a limit", "limits = [GS_SHARE * gs, float(req.sun_pool_kwh), (soc0 - stop_floor) / 100.0 * cap * eta]", "limits = [GS_SHARE * gs, float(req.sun_pool_kwh)]", {"1"}),
    ("1c the daily cap is not a limit", "    if _nonneg(req.daily_cap_kwh):\n        limits.append(float(req.daily_cap_kwh))\n", "", {"1"}),
    ("1d power times duration is not a limit", "        limits.append(min(req.power_kw, bp.export_cap_kw) * req.duration_min / 60.0)", "        pass", {"1"}),
    ("2a the whole benefit rule is deleted", "        if nc is None or nm is None or nc < max(MIN_GAIN_P_PER_KWH * a, req.min_run_gain_p) - 1e-9 or nm <= 0:\n            failed.append(B_BENEFIT)\n", "", {"2"}),
    ("2b the minimum gain and the per-run minimum are both 0", "max(MIN_GAIN_P_PER_KWH * a, req.min_run_gain_p)", "0", {"2"}),
    ("2c the central gain is not required to be above zero", " - 1e-9 or nm <= 0:", " - 1e-9:", {"2"}),
    ("2d the wear cost is not subtracted", "            return (req.export_price_now_p * a - lost - req.import_day_p * (imp + gap) - req.wear_p_per_kwh * a)", "            return (req.export_price_now_p * a - lost - req.import_day_p * (imp + gap))", {"2"}),
    ("5a the poor-sun share is 100 percent", "POOR_SUN_SHARE = 0.30", "POOR_SUN_SHARE = 1.00", {"3"}),
    ("5b the stop level above the feature range is not a blocker", "    if needed > FEATURE_STOP_MAX_PCT:\n        bl.append(B_STOP_RANGE)\n", "", {"3"}),
    ("5c the share of the genuine surplus is 100 percent", "GS_SHARE = 0.9 ", "GS_SHARE = 1.0 ", {"3"}),
    ("6a the question keeps the origin gates", "    question = _evaluate(replace(req, trust_high=True, night_charge_planned=False, bought_last_night_kwh=0.0, sun_pool_kwh=cap, steps=q_steps))", "    question = _evaluate(replace(req, trust_high=True, steps=q_steps))", {"4"}),
    ("6b the question is dropped (model_run is the full answer)", "    q_run = full.run or question.run", "    q_run = full.run", {"4"}),
    ("6c the question margin is 1.0", "QUESTION_LOAD_MARGIN = 1.15 ", "QUESTION_LOAD_MARGIN = 1.0 ", {"4"}),
    ("6d the question margin is 1.3 (the planning value)", "QUESTION_LOAD_MARGIN = 1.15 ", "QUESTION_LOAD_MARGIN = 1.3 ", {"4"}),
]
ctl: list[str] = []
run_groups(variant("AMOUNT_STEP_KWH = 0.5 ", "AMOUNT_STEP_KWH = 0.5 "), lambda n, ok, d="": ok or ctl.append(n))
check("control: an unchanged copy of the module passes every group", ctl == [], str(ctl[:3]))
for label, old, new, which in MUTS:
    got: list[str] = []
    mod = variant(old, new)
    run_groups(mod, lambda n, ok, d="": ok or got.append(n), which=which)
    check(f"mutant caught: {label}", bool(got), "every check passed")
    hit = {n[:1] for n in got}
    check(f"mutant caught by the intended group {sorted(which)}: {label}", bool(hit) and hit <= which, str(sorted(hit)))

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
