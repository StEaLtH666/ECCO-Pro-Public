"""The link between a cycle and the ONE energy plan record (intelligence/night_plan.py): capture it, and map it to the source entity's payload.

NOT WIRED. Nothing in the integration imports this module and nothing here runs unless an owner-approved wiring change passes `PlanCapture()` as the
`run_cycle` of engine_link.compute and publishes `source_payload(...)` as the entity `sensor.ecco_energy_plan_record`. Until then no plan is built
and the package home-assistant/packages/ecco_night_plan.yaml reads NO_PLAN. This module is pure: no Home Assistant import, no clock, no file, no
network, and nothing written. The plan is advice and display only (applies_nothing is part of the record and re-checked here and by the package).

PLAN_ENABLED_DEFAULT is the single switch such a wiring must read; it is False here and is changed only by an explicit, reviewed edit.
"""

from __future__ import annotations

from intelligence import night_plan as np_
from intelligence import shadow_cycle

PLAN_ENABLED_DEFAULT = False
SOURCE_ENTITY = "sensor.ecco_energy_plan_record"      # NOT an Intelligence contract entity: it is a plain read-only source for the package
MAX_PLAN_JSON_BYTES = 8 * 1024


class PlanCapture:
    """A drop-in for the cycle function: returns exactly the envelope shadow_cycle.run_cycle returns and keeps the plan record of the last
    cycle in `last_plan` (None when none could be built). It never raises: whatever run_cycle_with_plan does, an envelope comes back."""

    def __init__(self) -> None:
        self.last_plan: dict | None = None
        self.calls = 0

    def __call__(self, inputs):
        self.calls += 1
        env, plan = shadow_cycle.run_cycle_with_plan(inputs)
        self.last_plan = plan
        return env


def source_payload(plan: object) -> tuple[str, dict]:
    """(state, attributes) for the source entity. A record that is not valid (or too large) is never published as a plan: the state says INVALID and
    there is no `plan` attribute, so the package reads nothing from it. None (no plan built) is NO_PLAN."""
    import json
    if plan is None:
        return "NO_PLAN", {"advice_only": True}
    try:
        ok = np_.valid_plan(plan) and len(json.dumps(plan, allow_nan=False).encode("utf-8")) <= MAX_PLAN_JSON_BYTES
    except (TypeError, ValueError):
        ok = False
    if not ok:
        return "INVALID", {"advice_only": True}
    return str(plan["status"]), {"plan": plan, "advice_only": True}
