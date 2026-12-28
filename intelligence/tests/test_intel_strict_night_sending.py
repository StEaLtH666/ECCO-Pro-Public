#!/usr/bin/env python3
"""The strict night advice SENDS 'unreadable' when it has no figure (pull request 96 coverage gap CI-G4). SYNTHETIC data only (the fixed fixtures of the planning suites).

intelligence/shadow_cycle._strict_night_kwargs hands the charge target its two strict figures: the morning gap and the house use until the charge window ends. When a figure cannot be worked out it
must send NOT-A-NUMBER, which charge_target reads as "asked for but unreadable" (no sun is credited and the advice is the battery's top: never lower than a readable figure would have given). The
receiving rule is proven in the charge target suite, but nothing proved that the CYCLE sends not-a-number. If it sent nothing (None), the figure would be silently left out and the target could be
LOWER than it should be. It matters only with the strict night advice switched on (off by default). The plain cycle fixture sends readable figures (gap 1.59 kWh, use 3.25 kWh), so no older cycle
test makes it send 'unreadable'.

  [1] direct      _strict_night_kwargs with nothing to work from: the HIGH-only credit is on and both figures are not-a-number
  [2] no steps    a whole cycle with the strict switch on, a HIGH provider and the sunny fixture, with the hourly steps made empty: the charge target receives a not-a-number morning gap, the published
                  target is the battery's top (100), the record says that the morning gap was unreadable, and it is not below the 65 of the readable run
  [3] no use      real steps and no window use figure: the use figure is not-a-number, the readable morning gap is kept, and the target that follows is the battery's top
  [4] mutation    a copy of shadow_cycle.py that sends None instead of not-a-number (once for each figure) is caught by [1] to [3]

Test-only. Pure functions of fixtures: no clock, no file, no network.
"""

from __future__ import annotations

import math
import sys
import types
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from intelligence import shadow_cycle as REAL  # noqa: E402
from intelligence import solar_trust as ST  # noqa: E402
from _solar_coord_fixtures import sunny_inputs  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def high(_i):
    return ST.TrustVerdict(ST.HIGH, 2, {}, (), (), None, None, (), 70)


def isnan(x) -> bool:
    return isinstance(x, float) and math.isnan(x)


def run_with(M, inp, empty_steps=False):
    """(envelope, [(config, ChargeTargetInputs, Advice) per charge-target call], [args of the _strict_night_kwargs calls]) with the strict switch and a HIGH provider set, restored after."""
    calls: list = []
    kwcalls: list = []
    real_adv, real_kw, real_ps = M.advise_charge_target, M._strict_night_kwargs, M._period_steps

    def spy(cfg_, ci):
        adv = real_adv(cfg_, ci)
        calls.append((cfg_, ci, adv))
        return adv

    def kwspy(*a, **k):
        kwcalls.append((a, k))
        return real_kw(*a, **k)
    M.advise_charge_target, M._strict_night_kwargs = spy, kwspy
    if empty_steps:
        M._period_steps = lambda *a, **k: ()
    M.STRICT_NIGHT_ADVICE_DEFAULT = True
    M.STRICT_TRUST_PROVIDER = high
    try:
        env, _plan = M.run_cycle_with_plan(inp)
    finally:
        M.advise_charge_target, M._strict_night_kwargs, M._period_steps = real_adv, real_kw, real_ps
        M.STRICT_NIGHT_ADVICE_DEFAULT = False
        M.STRICT_TRUST_PROVIDER = None
    return env, calls, kwcalls


def cases(M, emit, which=None):
    def on(n):
        return which is None or n in which
    inp = sunny_inputs()
    env0, calls0, kw0 = run_with(M, inp)
    cfg0, ci0, adv0 = calls0[0]
    top = cfg0.max_soc_pct
    if on("1"):
        r = M._strict_night_kwargs(inp, cfg0, None, None, None, None)
        emit("1: with nothing to work from: the HIGH-only credit is on, the label is not HIGH and BOTH figures are not-a-number", r["pv_credit_high_only"] is True and r["pv_credit_label_high"] is False and isnan(r["morning_gap_kwh"]) and isnan(r["use_until_window_end_kwh"]), str(r))
        emit("1: control: the readable sunny cycle sends readable figures (gap 1.59 kWh, use 3.25 kWh) and a target of 65", abs(ci0.morning_gap_kwh - 1.5923) < 0.005 and abs(ci0.use_until_window_end_kwh - 3.2513) < 0.005 and adv0.recommendation["target_soc_pct"] == 65.0, f"{ci0.morning_gap_kwh} {ci0.use_until_window_end_kwh} {adv0.recommendation['target_soc_pct']}")
    if on("2"):
        env2, calls2, _kw = run_with(M, inp, empty_steps=True)
        cfg2, ci2, adv2 = calls2[0]
        rec = adv2.recommendation
        sa = dict(rec.get("strict_night_advice") or {})
        emit("2: with no hourly steps the charge target receives a not-a-number morning gap (and still the readable use figure)", isnan(ci2.morning_gap_kwh) and abs(ci2.use_until_window_end_kwh - 3.2513) < 0.005, f"{ci2.morning_gap_kwh} {ci2.use_until_window_end_kwh}")
        emit("2: the published target is the battery's top and is not below the 65 of the readable run", rec["target_soc_pct"] == cfg2.max_soc_pct == top and rec["target_soc_pct"] >= 65.0, f"{rec['target_soc_pct']} {top}")
        emit("2: the record says the morning gap was unreadable and carries no figure for it", "morning_gap" in tuple(sa.get("unreadable") or ()) and sa.get("morning_gap_kwh") is None, str(sa))
    if on("3"):
        a, k = kw0[0]
        args = list(a)
        args[5] = None                         # no window use figure
        M.STRICT_TRUST_PROVIDER = high
        try:
            r3 = M._strict_night_kwargs(*args, **k)
        finally:
            M.STRICT_TRUST_PROVIDER = None
        emit("3: with real steps and no window use figure the use figure is not-a-number and the morning gap is the readable 1.59 kWh", isnan(r3["use_until_window_end_kwh"]) and abs(r3["morning_gap_kwh"] - 1.5923) < 0.005 and r3["pv_credit_label_high"] is True, str(r3))
        adv3 = M.advise_charge_target(cfg0, replace(ci0, use_until_window_end_kwh=r3["use_until_window_end_kwh"], morning_gap_kwh=r3["morning_gap_kwh"]))
        sa3 = dict(adv3.recommendation.get("strict_night_advice") or {})
        emit("3: the charge target that follows is the battery's top and names the use figure as unreadable", adv3.recommendation["target_soc_pct"] == top and "use_until_window_end" in tuple(sa3.get("unreadable") or ()), f"{adv3.recommendation['target_soc_pct']} {sa3}")


section("[1] to [3] the real module")
for key, title in (("1", "[1] direct"), ("2", "[2] no hourly steps in a whole cycle"), ("3", "[3] no window use figure")):
    section(title)
    cases(REAL, check, which={key})

section("[4] mutation: a copy of shadow_cycle.py that sends None instead of not-a-number")
SRC = (ROOT / "intelligence" / "shadow_cycle.py").read_text(encoding="utf-8")
_N = [0]


def variant(old: str, new: str):
    assert SRC.count(old) == 1, f"the old text occurs {SRC.count(old)} times"
    _N[0] += 1
    name = f"intelligence._pr96cov_shadow_cycle_variant_{_N[0]}"
    mod = types.ModuleType(name)
    mod.__file__ = name
    mod.__package__ = "intelligence"
    sys.modules[name] = mod
    exec(compile(SRC.replace(old, new), name, "exec"), mod.__dict__)
    return mod


ctl: list[str] = []
cases(variant("STRICT_NIGHT_ADVICE_DEFAULT = False\n", "STRICT_NIGHT_ADVICE_DEFAULT = False\n"), lambda n, ok, d="": ok or ctl.append(n))
check("control: an unchanged copy of the module passes every case", ctl == [], str(ctl[:3]))
MUTS = [
    ("the morning gap is sent as None when there are no steps", "sp.running_shortfall_kwh(steps) if steps else nan", "sp.running_shortfall_kwh(steps) if steps else None", {"1", "2"}),
    ("the window use is sent as None when there is no window load", "wl.p90 if wl is not None else nan", "wl.p90 if wl is not None else None", {"1", "3"}),
]
for label, old, new, which in MUTS:
    got: list[str] = []
    cases(variant(old, new), lambda n, ok, d="": ok or got.append(n))
    hit = {n[:1] for n in got}
    check(f"mutant caught: {label}", bool(got), "every case passed")
    check(f"mutant caught by the intended cases {sorted(which)}: {label}", bool(hit) and hit <= which, str(sorted(hit)))

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
