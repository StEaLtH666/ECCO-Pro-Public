#!/usr/bin/env python3
"""The coordination wiring in intelligence/shadow_cycle.py: the strict night advice (D8) and the one energy plan record, both OFF by default.
SYNTHETIC data only (the fixed fixtures of the planning suites).

  [1] OFF: the envelope is byte for byte what it was, with or without a plan sink, and the entity payloads are identical
  [2] the plan record of a cycle: valid, never above the slot's target, REFILL_FULL while no strict solar test is connected, advice only
  [3] ON: the charge target is never LOWER than with the strict advice off, for no provider, a failing one, a NOT_HIGH one, a HIGH one and junk
  [4] a plan that cannot be built never touches the envelope
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _cycle_fixtures as cf  # noqa: E402

from intelligence import advisory_contract as ac  # noqa: E402
from intelligence import night_plan as NP  # noqa: E402
from intelligence import shadow_cycle as sc  # noqa: E402
from intelligence import solar_trust as ST  # noqa: E402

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

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
