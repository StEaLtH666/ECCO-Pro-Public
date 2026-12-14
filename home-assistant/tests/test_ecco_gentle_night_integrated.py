"""Integrated suite: the nightly Gentle start through the REAL plan inputs, the REAL readiness and the REAL guarded start at the slot boundary (review RC d61ffb4: HA-05, HA-06, HA-07, HA-X1).

Every other suite of the nightly chain runs one package against a STUB of its neighbour (the nightly suite stubs the guarded start, the Gentle suite stubs the readiness): the two
could not both be true in the integrated tree (the scheduler accepted ATTENDED_READY, the guarded start refused it for the scheduler) and nobody could see it. This suite loads
the real packages together on the WP2 model (_wp2_sim.py) and drives the 00:30 slot boundary with a fake dongle that answers the plan, the arm and the START like the firmware:

    ecco_recovery_gate + ecco_alert_helpers + ecco_alert_scripts + ecco_alerts + ecco_readiness + ecco_gentle_charge (its helpers, template sensors and the guarded start
    script; its automations use triggers the model does not have and are not part of this chain) + ecco_gentle_nightly

  [1] attended    the first attended night T6: session on, ATTENDED_READY, the scheduler starts it; the plan carries the window and target of the live TOU table
  [2] boundary    the native slot charge begins at the same minute (the CT estimate contains it): the start still passes (HA-05); the worst order of the minute tick (template
                  entities re-render AFTER the automations look at the new minute) still starts it (HA-07)
  [3] late        readiness that comes 2 minutes after the due minute still starts that night; one that never comes is a SKIPPED NOT_READY after the wait, with an INFO alert
  [4] unattended  UNATTENDED_READY starts and tells nothing; ATTENDED_READY with the session off does not start
  [5] model       what only a real Home Assistant can prove (T-013) is listed by name at the end of this suite and in FIXES_ha.md

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import copy
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import yaml  # noqa: E402

import _wp2_sim as W  # noqa: E402

PK = pathlib.Path(__file__).resolve().parents[1] / "packages"
D = W.D
T = W.Suite("nightly Gentle start through the real plan, readiness and guarded start (HA-05, HA-06, HA-07, HA-X1)")
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    T.check(name, ok, detail)
    if not ok:
        FAILURES.append(name)


def package(name: str, keep=None, only_templates=None) -> dict:
    doc = yaml.load((PK / f"{name}.yaml").read_text(encoding="utf-8"), Loader=W._Loader)
    if keep is not None:
        doc = {k: v for k, v in doc.items() if k in keep}
    if only_templates is not None:
        # the model renders every template entity after every state change: the heavy ones this chain does not read (the automatic law, the sentinels) are left out
        doc["template"] = [{kind: [e for e in items if e.get("unique_id") in only_templates] for kind, items in blk.items()} for blk in doc["template"]]
    return doc


GENTLE_KEEP = ("input_boolean", "input_number", "input_datetime", "input_text", "input_select", "timer", "template", "script")
GENTLE_TEMPLATES = ("ecco_gentle_request_current", "ecco_gentle_plan_inputs")
LOCAL = W.S.local_str
# the zone of the model is UTC+1 with no clock change: START (12:00 UTC) is 13:00 local; the TOU table is the standard one (slot 1 Grid 00:30, 100 percent)
TOU = [("00:30", "Grid", "100"), ("05:30", "None", "5"), ("08:00", "None", "5"), ("12:00", "None", "5"), ("16:00", "None", "5"), ("20:00", "None", "5")]


def at_local(hhmm: str, day_offset: int = 1) -> float:
    """The epoch of a local time on the day after START's local day."""
    base = W.START
    day = LOCAL(base)[:10]
    import datetime as _dt
    d0 = _dt.datetime.strptime(day, "%Y-%m-%d") + _dt.timedelta(days=day_offset)
    return W.S.parse_local(d0.strftime("%Y-%m-%d") + " " + hhmm + ":00")


class Night:
    """One world: the real packages, a fake dongle, helpers to move entities."""

    def __init__(self, delay: float = 0.0, session: bool = True, unattended: bool = False, dt: str = "today", house_w: float = 500.0, native: bool = False):
        sim = W.Sim(datetime_default=dt, minute_refresh_delay=delay)
        # the alert package's own conditions and receiver are NOT loaded (the alert suite covers them and every state change would be re-rendered across them): the alert helpers and
        # scripts are, because the scheduler asks script.ecco_alert_raise for its INFO notices; the one input of the readiness that comes from them is set by hand
        sim.load(*[str(PK / f"{n}.yaml") for n in ("ecco_recovery_gate", "ecco_alert_helpers", "ecco_alert_scripts", "ecco_readiness")])
        sim.load(package("ecco_gentle_charge", GENTLE_KEEP, GENTLE_TEMPLATES), str(PK / "ecco_gentle_nightly.yaml"))
        self.s = sim
        self.plan_calls: list[dict] = []
        self.press: list[float] = []
        self.house_w = house_w
        for eid, val in W.NORMAL.items():
            sim.states.setdefault(eid, (val, {}))
        sim.services["notify.mobile_app_OWNER_PHONE"] = True
        sim.services["esphome.ecco_clock_dongle_gentle_charge_set_plan"] = self._set_plan
        sim.services["switch.turn_on"] = self._switch_on
        sim.services["switch.turn_off"] = self._switch_off
        sim.services["button.press"] = self._button
        # the owner's helpers (first-run seeds of the Gentle package, set by hand because its automations are not part of this chain)
        for eid, val in (("input_number.ecco_gentle_floor", "120.0"), ("input_number.ecco_gentle_normal_current", "185.0"), ("input_number.ecco_gentle_import_ceiling", "11000.0"),
                         ("input_number.ecco_gentle_aim_buffer", "0.0"), ("input_number.ecco_gentle_request_manual", "120.0"), ("input_select.ecco_gentle_mode", "Manual"),
                         ("input_boolean.ecco_gentle_automation_enabled", "on"), ("input_boolean.ecco_commissioning_session", "on" if session else "off"),
                         ("input_boolean.ecco_gentle_unattended_allowed", "on" if unattended else "off"),
                         ("binary_sensor.ecco_time_trusted_for_ha_schedules", "on"), ("input_select.ecco_gentle_target_source", "CONFIGURED")):
            sim.states[eid] = (val, sim.states.get(eid, ("", {}))[1])
        sim.selects.setdefault("input_select.ecco_gentle_target_source", ["CONFIGURED", "ASSISTED_ACCEPT"])
        for i, (t, c, soc) in enumerate(TOU, 1):
            sim.states[f"sensor.{D}_ecco_timezone{i}_time"] = (t, {})
            sim.states[f"sensor.{D}_ecco_timezone{i}_charge"] = (c, {})
            sim.states[f"sensor.{D}_ecco_timezone{i}_soc"] = (soc, {})
        for eid, val in ((f"binary_sensor.{D}_gentle_charge_active", "off"), (f"binary_sensor.{D}_gentle_charge_snapshot_valid", "off"),
                         (f"binary_sensor.{D}_gentle_charge_operation_in_progress", "off"), (f"binary_sensor.{D}_gentle_charge_operator_needed", "off"),
                         (f"binary_sensor.{D}_free_power_snapshot_valid", "off"), (f"binary_sensor.{D}_free_power_operation_in_progress", "off"),
                         (f"binary_sensor.{D}_dump_to_grid_snapshot_valid", "off"), (f"binary_sensor.{D}_dump_to_grid_operation_in_progress", "off"),
                         (f"binary_sensor.{D}_manual_write_in_progress", "off"), (f"binary_sensor.{D}_rtc_correction_in_progress", "off"),
                         (f"sensor.{D}_reg244_original_snapshot", "X"), (f"sensor.{D}_gentle_charge_status", "IDLE"), (f"sensor.{D}_ecco_supervision_heartbeat_age", "5"),
                         (f"sensor.{D}_gentle_charge_plan_age", "unknown"), (f"sensor.{D}_ecco_request_ack", "seq=0;feat=NONE;res=ACCEPTED;rc=NONE;up=1"),
                         (f"sensor.{D}_ecco_grid_charge_current", "185"), (f"sensor.{D}_ecco_battery_max_charge", "300"), (f"sensor.{D}_gentle_charge_original_current", "185"),
                         (f"number.{D}_gentle_charge_maximum_current", "185"), (f"number.{D}_gentle_charge_minimum_current", "120"),
                         (f"sensor.{D}_gentle_charge_latched_minimum", "unknown"), (f"sensor.{D}_gentle_charge_ends_at", "unknown"),
                         (f"switch.{D}_gentle_charge_write_enable", "off"), (f"button.{D}_start_gentle_charge", "unknown"),
                         (f"binary_sensor.{D}_telemetry_online", "on"), (f"binary_sensor.{D}_configuration_online", "on"),
                         ("sensor.ecco_pv_power", "0"), (f"sensor.{D}_ecco_battery_output_power", "0")):
            sim.states[eid] = (val, {})
        # readiness inputs that are other packages' (set by hand): the legacy inventory facts, the plan override records
        sim.states["binary_sensor.ecco_legacy_writers_disabled"] = ("on", {})
        sim.states["sensor.ecco_plan_export_hold"] = ("clear", {})
        sim.states["sensor.ecco_plan_effective_reserve"] = ("10", {})
        sim.states[f"sensor.{D}_ecco_gate_import_estimate_w"] = (str(int(house_w + (8985 if native else 0))), {})
        if native:
            sim.states[f"sensor.{D}_ecco_battery_output_power"] = ("-8200", {})
        self._pump_config()
        sim.states["binary_sensor.ecco_alert_path_ready"] = ("on" if unattended else "off", {})
        sim.start()
        sim.settle()

    # the dongle's Last Configuration Update (a naive local time) must stay fresh (the plan inputs refuse a configuration older than 150 s)
    def _pump_config(self):
        def tick():
            self.s.set(f"sensor.{D}_last_configuration_update", LOCAL(self.s.t - 20))
            self.s.after(30, tick)
        tick()

    # ---- the fake dongle --------------------------------------------------------------------------------------------------
    def _set_plan(self, ents, data):
        self.plan_calls.append(dict(data))
        self.s.set(f"sensor.{D}_ecco_request_ack", f"seq={int(data['plan_seq'])};feat=GENTLE;res=ACCEPTED;rc=NONE;up=100")
        self.s.set(f"sensor.{D}_gentle_charge_plan_age", "1")

    def _switch_on(self, ents, data):
        for e in ents:
            self.s.set(e, "on")

    def _switch_off(self, ents, data):
        for e in ents:
            self.s.set(e, "off")

    def _button(self, ents, data):
        self.press.append(self.s.t)
        if self.s.state(f"switch.{D}_gentle_charge_write_enable") == "on":
            self.s.set(f"binary_sensor.{D}_gentle_charge_snapshot_valid", "on")
            self.s.set(f"binary_sensor.{D}_gentle_charge_active", "on")

    # ---- helpers ------------------------------------------------------------------------------------------------------------
    def run_to(self, hhmm: str, day_offset: int = 1):
        self.s.run_until(at_local(hhmm, day_offset))
        self.s.settle()

    def result(self) -> str:
        return self.s.state("input_text.ecco_nightly_last_result")

    def started(self) -> bool:
        return self.s.state(f"binary_sensor.{D}_gentle_charge_active") == "on"

    def alerts(self) -> list[dict]:
        return [e for e in self.s.events_of("ecco_alert") if e["key"] == "ALR_GENTLE_NIGHT"]


def ready_for_night(n: Night, minutes_before: int = 4):
    """Move the clock to shortly before the window opens and let the supervision become stable (600 s)."""
    n.s.run_until(at_local("00:30") - minutes_before * 60)
    n.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "3600")
    n.s.settle()


# ======================================================================================================================================================
T.section("1 the first attended night T6 through the scheduler")
for delay in (0.0, 1.0):
    n = Night(delay=delay)
    ready_for_night(n)
    check(f"[order {delay}] before the window: the readiness is NOT ready (no Grid slot contains now: PLAN_INVALID)", n.s.state("sensor.ecco_readiness_gentle") == "NOT_READY"
          and "PLAN_INVALID" in n.s.state("sensor.ecco_readiness_gentle_blockers").split(","), f"{n.s.state('sensor.ecco_readiness_gentle')} {n.s.state('sensor.ecco_readiness_gentle_blockers')}")
    n.run_to("00:29")
    check(f"[order {delay}] nothing was asked before the window opened", n.press == [] and n.plan_calls == [])
    n.run_to("00:40")
    check(f"[order {delay}] 00:30: the scheduler started the ATTENDED night through the real guarded start (plan sent, arm, START pressed, lease active)",
          n.started() and len(n.plan_calls) == 1 and len(n.press) == 1 and n.result().startswith("STARTED"), f"{n.result()!r} {n.s.state('input_text.ecco_gentle_last_result')!r} warnings {n.s.warnings[:3]}")
    req = [e for e in n.s.events_of("ecco_lease_request")]
    check(f"[order {delay}] the lease request event says source NIGHTLY_SCHEDULE and ACCEPTED", len(req) == 1 and req[0]["source"] == "NIGHTLY_SCHEDULE" and req[0]["result"] == "ACCEPTED", str(req[:1]))
    plan = n.plan_calls[0] if n.plan_calls else {}
    check(f"[order {delay}] the plan carries the live TOU window (end 05:30) and target (100), the owner's 11000 W ceiling and a request of 120 A",
          int(plan.get("window_end_epoch", 0)) == int(at_local("05:30")) and int(plan.get("target_soc", 0)) == 100 and int(plan.get("import_ceiling_w", 0)) == 11000
          and int(plan.get("request_current_a", 0)) == 120, str(plan))
    a = n.alerts()
    check(f"[order {delay}] the owner is told on the phone that it was an ATTENDED night (one quiet INFO alert)", len(a) == 1 and a[0]["level"] == "INFO" and "ATTENDED night" in a[0]["text"] and W.text_problems(a[0]["text"]) == [], str(a))
    check(f"[order {delay}] no template error and no warning of the model", n.s.template_errors == [] and n.s.warnings == [], str((n.s.template_errors[:2], n.s.warnings[:2])))

# ======================================================================================================================================================
T.section("2 the native slot charge is already in the CT estimate at the boundary (HA-05)")
for delay in (0.0, 1.0):
    n = Night(delay=delay, house_w=500.0, native=True)
    ready_for_night(n)
    n.run_to("00:40")
    hr = n.s.state("sensor.ecco_readiness_start_headroom")
    check(f"[order {delay}] native charge 8985 W plus a 500 W house: the headroom is {hr} A (the firmware's from-zero value would be 15 A) and the night starts", hr == "185" and n.started(), f"{hr} {n.result()!r}")
    n = Night(delay=delay, house_w=1500.0, native=True)
    ready_for_night(n)
    n.run_to("00:40")
    hr = n.s.state("sensor.ecco_readiness_start_headroom")
    check(f"[order {delay}] native charge plus a 1.5 kW house (from-zero value 0): headroom {hr} A, the night starts", int(hr) >= 120 and n.started(), f"{hr} {n.result()!r}")

# ======================================================================================================================================================
T.section("3 readiness that comes late, and readiness that never comes (HA-07)")
n = Night(delay=1.0)
ready_for_night(n)
n.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "300")        # supervision not yet stable for 600 s at the boundary: SUPERVISION_UNSTABLE
n.s.settle()
n.run_to("00:32")
check("not ready at 00:30 (supervised for 300 s only): nothing decided yet, nothing asked, the attempt is not recorded", n.press == [] and n.s.state("input_text.ecco_nightly_last_attempt") == "", n.s.state("input_text.ecco_nightly_last_attempt"))
n.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "601")
n.run_to("01:30")
check("readiness arrives at 00:32 (two minutes after the due minute): the night starts then, once", n.started() and len(n.press) == 1 and n.result().startswith("STARTED")
      and 120 <= n.press[0] - at_local("00:30") <= 140, f"{n.result()!r} press at {[round(p - at_local('00:30')) for p in n.press]}")
n = Night(delay=1.0)
ready_for_night(n)
n.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "300")
n.s.settle()
n.run_to("00:34")
check("a readiness that never comes: still no verdict at 00:34 (the wait is 5 minutes)", n.result() == "" or not n.result().startswith("SKIPPED"), n.result())
n.run_to("00:40")
a = n.alerts()
check("after the wait the night is SKIPPED NOT_READY with the blockers named, nothing was asked, one INFO alert", n.press == [] and n.result().startswith("SKIPPED NOT_READY - ") and "SUPERVISION_UNSTABLE" in n.result()
      and len(a) == 1 and a[0]["level"] == "INFO" and "NOT_READY" in a[0]["text"] and W.text_problems(a[0]["text"]) == [], f"{n.result()!r} {a}")

# ======================================================================================================================================================
T.section("4 unattended, and attended with the session off")
n = Night(delay=1.0, session=False, unattended=True)
n.s.set("binary_sensor.ecco_legacy_smartdeye_silent_24h", "on")
n.s.set("input_boolean.ecco_legacy_smartdeye_disconnected", "on")
ready_for_night(n)
n.run_to("00:40")
check("UNATTENDED_READY (stage 2, owner allowed, drill recorded): the scheduler starts the night and tells nothing", n.started() and n.alerts() == [] and n.s.state("sensor.ecco_readiness_gentle") == "UNATTENDED_READY", f"{n.result()!r} {n.s.state('sensor.ecco_readiness_gentle')} {n.s.state('sensor.ecco_readiness_gentle_blockers')}")
n = Night(delay=0.0, session=False, unattended=False)
ready_for_night(n)
n.run_to("00:40")
check("ATTENDED_READY needs the session: with the session off the night is not ready (OWNER_NOT_PRESENT) and is skipped", n.press == [] and n.result().startswith("SKIPPED NOT_READY") and "OWNER_NOT_PRESENT" in n.result(), n.result())
n = Night(delay=0.0, session=True)
n.s.set("sensor.ecco_plan_export_hold", "held", {"held_by": "skip_tonight"})
ready_for_night(n)
n.run_to("00:40")
check("Skip tonight: no attended night either (OVERRIDE_ACTIVE blocks readiness first), and the owner's own choice raises no alert", n.press == [] and n.alerts() == [], n.result())

# ======================================================================================================================================================
T.section("5 what this suite cannot prove")
print("  NOTE  everything above is the offline model of Home Assistant (_wp2_sim.py); T-013 (a real instance) must show: template entity re-render order at the minute tick, "
      "the template trigger's false-to-true edge, the default of a never-written input_datetime, wait_template timing, the companion app's critical payload")

T.finish()
if FAILURES:
    sys.exit(1)
