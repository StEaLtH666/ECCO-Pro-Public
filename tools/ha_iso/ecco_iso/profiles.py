"""Owner-side profiles for the isolated instance: the Home Assistant helpers an owner sets (and the facts the readiness package waits for) so that the gates
OPEN. Without them every gate reads restrictive (the safe default), and a behaviour test could never reach a permissive state.

A profile is a list of service calls (helpers only: input_boolean, input_text, input_datetime, input_number). It never touches the simulated dongle, never edits a
package, and never shortens a delay of the packages (the 10-minute delay_on of the legacy-writers stage is real: the profile waits for it).

  permissive_attended     Gentle automation on, the owner present (commissioning session), the legacy inventory record fresh and clean
                          -> sensor.ecco_readiness_gentle reads ATTENDED_READY (needs a night clock for the plan: see NIGHT_CLOCK)
  permissive_unattended   the same plus the owner's unattended allowance, SmartDeye disconnected, the alert drill recorded just now
                          -> UNATTENDED_READY (stage 2: the SmartDeye entry is absent from the instance, so its silence holds at once)

Evidence class of everything observed with a profile: SIMULATED (a real Home Assistant engine, synthetic helpers and a simulated dongle).
"""
from __future__ import annotations

import time

from .client import Ha

NIGHT_CLOCK = "2026-12-15T02:10:00+00:00"      # inside the baseline Grid slot 1 (00:30 to 05:30): the plan needs a Grid slot that contains now


def _record_line(today: str) -> str:
    return f"inv1|d={today}|e=0|w=0|u=0/0|a=0/0|h=0|c=1"      # [DOC ecco_legacy_inventory.yaml] a complete, clean, fresh record


def steps(name: str, now_local: str, today_yyyymmdd: str) -> list[tuple[str, str, dict]]:
    base = [
        ("input_boolean", "turn_on", {"entity_id": ["input_boolean.ecco_gentle_automation_enabled", "input_boolean.ecco_commissioning_session"]}),
        ("input_text", "set_value", {"entity_id": "input_text.ecco_legacy_inventory_record", "value": _record_line(today_yyyymmdd)}),
        # the owner's grid-import SAFETY ceiling (ecco_start_gate.yaml): with a readable 0 the headroom check is OFF by design; a configured ceiling switches it on
        ("input_number", "set_value", {"entity_id": "input_number.ecco_grid_import_ceiling_w", "value": 11000}),
        # the staged Dump to Grid Stop SOC must not be below the effective reserve (the export gate refuses STOP_SOC_BELOW_RESERVE): the owner stages a value above it
    ] + DONGLE_STAGING
    if name == "permissive_attended":
        return base
    if name == "permissive_unattended":
        return base + [
            ("input_boolean", "turn_on", {"entity_id": ["input_boolean.ecco_gentle_unattended_allowed", "input_boolean.ecco_legacy_smartdeye_disconnected",
                                                        "input_boolean.ecco_alert_drill_recorded"]}),
            ("input_datetime", "set_datetime", {"entity_id": "input_datetime.ecco_alert_drill_passed_at", "datetime": now_local}),
        ]
    raise SystemExit(f"unknown profile {name}; known: permissive_attended, permissive_unattended")


DONGLE_STAGING = [("number", "set_value", {"entity_id": "number.ecco_clock_dongle_dump_to_grid_stop_soc", "value": 60})]


def restage(ha: Ha) -> None:
    """The owner's staging that lives ON THE SIMULATED DONGLE (a number entity): `ecco_dongle_sim.load_scenario` resets the simulated dongle, so a test that loads a scenario after the profile
    was applied calls this to put the staging back (without it the Dump to Grid export gate reads STOP_SOC_BELOW_RESERVE and the guarded Dump start can never be tested)."""
    for dom, svc, data in DONGLE_STAGING:
        try:
            ha.call(dom, svc, data)
        except Exception:  # noqa: BLE001  (a scenario that makes the dongle unavailable: nothing to stage)
            pass


def apply(ha: Ha, name: str, wait_s: float = 900.0, progress=print) -> dict:
    """Apply the helpers, then wait (up to wait_s) for sensor.ecco_readiness_gentle to read the profile's target word. Returns the facts, never raises on a timeout."""
    now_local = ha.template("{{ now().strftime('%Y-%m-%d %H:%M:%S') }}")
    today = ha.template("{{ now().strftime('%Y%m%d') }}")
    for dom, svc, data in steps(name, now_local, today):
        ha.call(dom, svc, data)
    want = "UNATTENDED_READY" if name == "permissive_unattended" else "ATTENDED_READY"
    t0 = time.time()
    last = ""
    while True:
        got = ha.template("{{ states('sensor.ecco_readiness_gentle') }}|{{ states('sensor.ecco_readiness_gentle_blockers') }}|{{ states('sensor.ecco_gentle_plan_inputs')[:60] }}")
        state, blockers, plan = (got.split("|") + ["", "", ""])[:3]
        if got != last:
            progress(f"profile {name}: readiness {state}; blockers {blockers}; plan {plan}")
            last = got
        if state == want:
            return {"profile": name, "reached": want, "waited_s": round(time.time() - t0)}
        if time.time() - t0 > wait_s:
            hint = ""
            if "PLAN_INVALID" in blockers and plan.startswith("BAD"):
                hint = f"the plan needs a Grid slot that contains now: start the instance with --clock {NIGHT_CLOCK}"
            return {"profile": name, "reached": state, "blockers": blockers, "plan": plan, "waited_s": round(time.time() - t0), "hint": hint}
        time.sleep(15)
