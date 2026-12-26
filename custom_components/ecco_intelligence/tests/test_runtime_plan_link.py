#!/usr/bin/env python3
"""runtime/plan_link.py (the one energy plan record): the capture and the source payload. SYNTHETIC values only.

  * only runtime/solar_coord.py imports the plan link (the coordination, behind its switch), and the switch is OFF
  * the capture returns exactly the envelope run_cycle returns and keeps the plan record of the last cycle
  * an invalid, damaged or oversized plan is never published as a plan
"""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(1, str(TESTS))
sys.path.insert(2, str(REPO / "intelligence" / "tests"))

import _harness as H  # noqa: E402,F401

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


from custom_components.ecco_intelligence.runtime import plan_link as PL  # noqa: E402
from intelligence import night_plan as NP  # noqa: E402

UTC = timezone.utc
NOW = datetime(2030, 6, 11, 20, 0, tzinfo=UTC)

print("== only the coordination module imports the plan link")
import ast  # noqa: E402
integration = [p for p in (REPO / "custom_components" / "ecco_intelligence").rglob("*.py") if "tests" not in p.parts and p.name != "plan_link.py"]


def imports_plan_link(path: Path) -> bool:
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[-1] == "plan_link" or isinstance(n, ast.ImportFrom) and any(a.name == "plan_link" for a in n.names):
            return True
        if isinstance(n, ast.Import) and any(a.name.split(".")[-1] == "plan_link" for a in n.names):
            return True
    return False


callers = sorted(p.name for p in integration if imports_plan_link(p))
check("only solar_coord.py imports the plan link", callers == ["solar_coord.py"], str(callers))
check("the plan switch is OFF", PL.PLAN_ENABLED_DEFAULT is False)

print("== plan_link")
state, attrs = PL.source_payload(None)
check("no plan is NO_PLAN with no plan attribute", state == "NO_PLAN" and "plan" not in attrs and attrs["advice_only"] is True)
good = NP.build_plan(NP.NightPlanInputs(now=NOW, data_asof=NOW - timedelta(seconds=60), advice_target_pct=45.0, advice_status="OK", slot_target_pct=100.0,
                                        effective_reserve_pct=20.0, margin_pct=5.0, capacity_kwh=30.0, eta_one_way=math.sqrt(0.85), morning_level_pct=40.0,
                                        use_until_window_end_kwh=1.5, trust_label="HIGH", genuine_surplus_kwh=8.0))
state, attrs = PL.source_payload(good)
check("a valid plan is published with its status and the record", state == good["status"] and attrs["plan"] == good and json.loads(json.dumps(attrs)) == attrs)
check("an invalid plan is never published as a plan", all(PL.source_payload(x)[0] == "INVALID" and "plan" not in PL.source_payload(x)[1] for x in (
    {**good, "applies_nothing": False}, {**good, "night_charge": {**good["night_charge"], "plan_target_pct": 101.0}}, "plan", 5, {})))
check("a plan with a NaN is not published", PL.source_payload({**good, "data_age_s": float("nan")})[0] == "INVALID")
check("a plan that is too large is not published", PL.source_payload({**good, "reasons": ["x" * 100] * 200})[0] == "INVALID")
cap = PL.PlanCapture()
import _cycle_fixtures as cf  # noqa: E402
from intelligence import shadow_cycle as sc  # noqa: E402
inp = cf.cycle_inputs(synthetic_recorded=True)
env = cap(inp)
check("the capture returns exactly the envelope run_cycle returns and keeps the plan", env == sc.run_cycle(inp) and isinstance(cap.last_plan, dict) and cap.calls == 1
      and NP.valid_plan(cap.last_plan))

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
