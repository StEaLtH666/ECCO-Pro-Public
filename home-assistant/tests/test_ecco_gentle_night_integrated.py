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

    def __init__(self, delay: float = 0.0, session: bool = True, unattended: bool = False, dt: str = "today", house_w: float = 500.0, native: bool = False, t0: float | None = None):
        # t0: the instant Home Assistant starts (the default is the model's START, 13:00 local); H2-NS-01 starts it INSIDE the night window
        sim = W.Sim(**({"t0": t0} if t0 is not None else {}), datetime_default=dt, minute_refresh_delay=delay)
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
                         (f"binary_sensor.{D}_ecco_planned_stop_owed", "off"),          # VD-07: the missed-night notice reads it (the firmware publishes it; off in a normal night)
                         (f"sensor.{D}_reg244_original_snapshot", "X"), (f"sensor.{D}_gentle_charge_status", "IDLE"), (f"sensor.{D}_ecco_supervision_heartbeat_age", "5"),
                         (f"sensor.{D}_gentle_charge_plan_age", "unknown"), (f"sensor.{D}_ecco_request_ack", "seq=0;feat=NONE;res=ACCEPTED;rc=NONE;up=1"),
                         (f"sensor.{D}_ecco_grid_charge_current", "185"), (f"sensor.{D}_ecco_battery_max_charge", "300"), (f"sensor.{D}_gentle_charge_original_current", "185"),
                         (f"sensor.{D}_ecco_recovery_mode", "FULL"),          # ramp25 R3: the unattended readiness needs the restore mode FULL (RESTORE_MODE_NOT_FULL); the shared state pack does not carry it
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
T.section("5 hafix round 3: H2-GS-01, the Skip tonight sentence of the guarded start was unreachable")
# H2-GS-01 (isolated real Home Assistant run, 15 Dec 2026): with the REAL readiness an override is its own blocker (token OVERRIDE_ACTIVE), so the guarded start refused a Skip tonight
# (and a Hold battery and a Prepare for power cut) with "NOT_READY ... blocked by OVERRIDE_ACTIVE" and the sentences written for them (SKIP_TONIGHT, OVERRIDE_ACTIVE) never reached the
# owner: each package passed its own suite against a stub of the other. These checks FAIL on 419a49e (the first word of the result is NOT_READY) and pass with the override_explains rule.
GUARD = "ecco_gentle_charge_start_guarded"
LASTR = "input_text.ecco_gentle_last_result"


def guarded(hold: str, held_by: str = "", source: str = "MANUAL", extra=None, **kw):
    """A world inside the window (the readiness has its plan), the nightly attempt already recorded, then ONE direct call of the guarded start under the override."""
    n = Night(delay=0.0, **kw)
    ready_for_night(n)
    # the nightly scheduler is kept out of this world (its attempt for the night is recorded, so it asks for nothing): these checks are about the guarded start itself
    n.s.set("input_text.ecco_nightly_last_attempt", str(int(at_local("00:30"))))
    n.s.set("sensor.ecco_plan_export_hold", hold, {"held_by": held_by} if held_by else {})
    if extra:
        extra(n)
    n.run_to("00:35")
    before = (len(n.plan_calls), len(n.press))
    n.s.run_script(GUARD, {"source": source}, wait=2.0)
    return n, before


n, before = guarded("held", "skip_tonight")
rd = n.s.state("sensor.ecco_readiness_gentle")
check("H2-GS-01 setup: inside the window the readiness is NOT_READY with OVERRIDE_ACTIVE as its ONLY blocker (the real readiness, as on the real instance)",
      rd == "NOT_READY" and n.s.state("sensor.ecco_readiness_gentle").startswith("NOT_READY") and n.s.states["sensor.ecco_readiness_gentle"][1].get("attended_blockers") == "OVERRIDE_ACTIVE",
      f"{rd} {n.s.states['sensor.ecco_readiness_gentle'][1]}")
check("H2-GS-01: a Skip tonight is refused with SKIP_TONIGHT and its own sentence (tonight's charge was not started, the inverter's own charging is not affected)",
      n.s.state(LASTR).startswith("REFUSED SKIP_TONIGHT - ") and "tonight's Gentle charge was not started" in n.s.state(LASTR) and "inverter's own time-of-use charging is not affected" in n.s.state(LASTR),
      n.s.state(LASTR))
note = n.s.notifications.get("ecco_gentle_start_refused")
check("H2-GS-01: the persistent notice says the same and names the reason", note is not None and "reason SKIP_TONIGHT" in str(note), str(note))
check("H2-GS-01: and nothing was asked of the dongle (no plan, no arm, no press)", (len(n.plan_calls), len(n.press)) == before and not n.started() and n.s.state(f"switch.{D}_gentle_charge_write_enable") == "off")
check("H2-GS-01: the same, as a scheduled request (NIGHTLY_SCHEDULE with the session on)", guarded("held", "skip_tonight", source="NIGHTLY_SCHEDULE")[0].s.state(LASTR).startswith("REFUSED SKIP_TONIGHT - "))
for held_by, want in (("hold_battery", "OVERRIDE_ACTIVE"), ("prepare_power_cut", "OVERRIDE_ACTIVE"), ("skip_tonight,hold_battery", "OVERRIDE_ACTIVE"), ("", "OVERRIDE_UNREADABLE")):
    n, before = guarded("held", held_by)
    check(f"H2-GS-01: an override held by {held_by or 'nobody the record can name'!r} reads {want}, not NOT_READY", n.s.state(LASTR).startswith(f"REFUSED {want} - ") and (len(n.plan_calls), len(n.press)) == before
          and not n.started(), n.s.state(LASTR))
n, before = guarded("unknown")
check("H2-GS-01: an override record that cannot be read (the hold sensor reads unknown) is refused with its own sentence OVERRIDE_UNREADABLE (it fails closed)",
      n.s.state(LASTR).startswith("REFUSED OVERRIDE_UNREADABLE - ") and (len(n.plan_calls), len(n.press)) == before and not n.started(), n.s.state(LASTR))
# any OTHER blocker, alone or together with the override, still ends in NOT_READY and names both
n, before = guarded("held", "skip_tonight", extra=lambda w: w.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "300"))
check("H2-GS-01: an override TOGETHER with another blocker (supervision not stable) is still NOT_READY and names both blockers",
      n.s.state(LASTR).startswith("REFUSED NOT_READY - ") and "OVERRIDE_ACTIVE" in n.s.state(LASTR) and "SUPERVISION_UNSTABLE" in n.s.state(LASTR), n.s.state(LASTR))
n, before = guarded("clear", extra=lambda w: w.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "300"))
check("H2-GS-01: no override and another blocker: NOT_READY exactly as before", n.s.state(LASTR).startswith("REFUSED NOT_READY - ") and "SUPERVISION_UNSTABLE" in n.s.state(LASTR)
      and "OVERRIDE_ACTIVE" not in n.s.state(LASTR), n.s.state(LASTR))
n, before = guarded("clear")
check("H2-GS-01: no override and nothing else blocking: the guarded start still STARTS (the new branch refuses nothing that started before)", n.started() and len(n.plan_calls) == before[0] + 1
      and len(n.press) == before[1] + 1, f"{n.s.state(LASTR)!r} {n.plan_calls}")
n, before = guarded("held", "skip_tonight", extra=lambda w: w.s.set("input_boolean.ecco_gentle_automation_enabled", "off"))
check("H2-GS-01: with the Gentle automation switch off the readiness blocks on it as well, so the override sentence is not offered (NOT_READY names both)",
      n.s.state(LASTR).startswith("REFUSED NOT_READY - ") and "AUTOMATION_DISABLED" in n.s.state(LASTR), n.s.state(LASTR))

# ======================================================================================================================================================
T.section("5b ha5 round 5: VD-01, the override sentences of the guarded start in the normal UNATTENDED state (session off, unattended allowed)")
# VD-01 (independent review of dev/v1-rc 1ac5070, 15 Dec 2026): the H2-GS-01 rule above reads the blocker list the start NEEDS. A MANUAL start used the ATTENDED list, which always carries
# OWNER_NOT_PRESENT while the commissioning session is off, so in the normal unattended state (session off, unattended allowed, the readiness UNATTENDED_READY when nothing is held) a Skip tonight
# read "blocked by OVERRIDE_ACTIVE,OWNER_NOT_PRESENT" although the SAME start with no override is accepted (the override_explains rule needs the override to be the ONLY blocker). The start now
# reads the UNATTENDED list when the session is off and the start can go through unattended (a scheduled start always; any other source when the owner allows unattended running); with the
# session on, or off and unattended running not allowed, it reads the attended list exactly as before. Every check marked FAILS-BEFORE fails on 9a8ef71 (REFUSED NOT_READY ...).


def unattended_world(w):
    """Stage 2 of the legacy retirement (SmartDeye silent and disconnected), the owner's unattended switch on and the alert drill recorded: UNATTENDED_READY when nothing is held."""
    w.s.set("binary_sensor.ecco_legacy_smartdeye_silent_24h", "on")
    w.s.set("input_boolean.ecco_legacy_smartdeye_disconnected", "on")


def guarded_off(hold: str, held_by: str = "", source: str = "MANUAL", extra=None, unattended: bool = True):
    def both(w):
        if unattended:
            unattended_world(w)
        if extra:
            extra(w)
    return guarded(hold, held_by, source=source, extra=both, session=False, unattended=unattended)


n, before = guarded_off("clear")
check("VD-01 baseline: session off, unattended allowed, nothing held: the readiness is UNATTENDED_READY and a MANUAL start is accepted", n.s.state("sensor.ecco_readiness_gentle") == "UNATTENDED_READY" and n.started()
      and n.s.state(LASTR).startswith("STARTED"), f"{n.s.state('sensor.ecco_readiness_gentle')} {n.s.state(LASTR)!r}")
n, before = guarded_off("held", "skip_tonight")
attrs = n.s.states["sensor.ecco_readiness_gentle"][1]
check("VD-01 setup: with Skip tonight held the readiness is NOT_READY, the ATTENDED list says OVERRIDE_ACTIVE,OWNER_NOT_PRESENT and the UNATTENDED list says OVERRIDE_ACTIVE only (the real readiness)",
      n.s.state("sensor.ecco_readiness_gentle") == "NOT_READY" and attrs.get("attended_blockers") == "OVERRIDE_ACTIVE,OWNER_NOT_PRESENT" and attrs.get("unattended_blockers") == "OVERRIDE_ACTIVE", str(attrs))
check("VD-01 FAILS-BEFORE: a MANUAL start under Skip tonight with the session off reads the Skip tonight sentence, not NOT_READY and not OWNER_NOT_PRESENT",
      n.s.state(LASTR).startswith("REFUSED SKIP_TONIGHT - ") and "tonight's Gentle charge was not started" in n.s.state(LASTR) and "OWNER_NOT_PRESENT" not in n.s.state(LASTR), n.s.state(LASTR))
note = n.s.notifications.get("ecco_gentle_start_refused")
check("VD-01: the persistent notice names the reason SKIP_TONIGHT and not the session", note is not None and "reason SKIP_TONIGHT" in str(note) and "OWNER_NOT_PRESENT" not in str(note), str(note))
check("VD-01: nothing was asked of the dongle (no plan, no arm, no press)", (len(n.plan_calls), len(n.press)) == before and not n.started() and n.s.state(f"switch.{D}_gentle_charge_write_enable") == "off")
for held_by, want in (("hold_battery", "OVERRIDE_ACTIVE"), ("prepare_power_cut", "OVERRIDE_ACTIVE"), ("", "OVERRIDE_UNREADABLE")):
    n, before = guarded_off("held", held_by)
    check(f"VD-01 FAILS-BEFORE: session off, an override held by {held_by or 'nobody the record can name'!r} reads {want}, not NOT_READY", n.s.state(LASTR).startswith(f"REFUSED {want} - ")
          and (len(n.plan_calls), len(n.press)) == before and not n.started(), n.s.state(LASTR))
n, before = guarded_off("unknown")
check("VD-01 FAILS-BEFORE: session off, the hold record cannot be read: OVERRIDE_UNREADABLE (it fails closed)", n.s.state(LASTR).startswith("REFUSED OVERRIDE_UNREADABLE - ") and not n.started(), n.s.state(LASTR))
# any OTHER blocker still ends in NOT_READY, and the owner reads the blockers of the readiness the start needs: no OWNER_NOT_PRESENT on the unattended path
n, before = guarded_off("held", "skip_tonight", extra=lambda w: w.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "300"))
check("VD-01: session off, the override TOGETHER with another blocker: NOT_READY, both named, the session is not named (the unattended start does not need it)",
      n.s.state(LASTR).startswith("REFUSED NOT_READY - ") and "OVERRIDE_ACTIVE" in n.s.state(LASTR) and "SUPERVISION_UNSTABLE" in n.s.state(LASTR) and "OWNER_NOT_PRESENT" not in n.s.state(LASTR), n.s.state(LASTR))
n, before = guarded_off("clear", extra=lambda w: w.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "300"))
check("VD-01 FAILS-BEFORE: session off, no override and another blocker: NOT_READY names that blocker and not OWNER_NOT_PRESENT", n.s.state(LASTR).startswith("REFUSED NOT_READY - ")
      and "SUPERVISION_UNSTABLE" in n.s.state(LASTR) and "OWNER_NOT_PRESENT" not in n.s.state(LASTR), n.s.state(LASTR))
n, before = guarded_off("held", "skip_tonight", source="NIGHTLY_SCHEDULE")
check("VD-01: a scheduled start with the session off still reads the Skip tonight sentence (it always read the unattended list)", n.s.state(LASTR).startswith("REFUSED SKIP_TONIGHT - "), n.s.state(LASTR))
# unattended running NOT allowed: the only way through is the owner's session, so OWNER_NOT_PRESENT is the true blocker and stays named
n, before = guarded_off("held", "skip_tonight", unattended=False)
check("VD-01: session off AND unattended running not allowed: NOT_READY, OWNER_NOT_PRESENT named (unchanged: only the session can make the start possible)",
      n.s.state(LASTR).startswith("REFUSED NOT_READY - ") and "OWNER_NOT_PRESENT" in n.s.state(LASTR) and "UNATTENDED_NOT_ALLOWED" not in n.s.state(LASTR), n.s.state(LASTR))
n, before = guarded_off("held", "skip_tonight", unattended=False, extra=lambda w: w.s.set("input_boolean.ecco_gentle_unattended_allowed", "unknown"))
check("VD-01: session off and the unattended switch unreadable: the attended list (an unreadable switch is not permission)", n.s.state(LASTR).startswith("REFUSED NOT_READY - ") and "OWNER_NOT_PRESENT" in n.s.state(LASTR), n.s.state(LASTR))
# the session ON: the attended list, as before (the same sentence for the same override)
n, before = guarded("held", "skip_tonight")
check("VD-01: session on: the attended list, the Skip tonight sentence, unchanged", n.s.state(LASTR).startswith("REFUSED SKIP_TONIGHT - "), n.s.state(LASTR))
check("VD-01: no template error and no warning of the model in the session-off worlds", n.s.template_errors == [] and n.s.warnings == [], str((n.s.template_errors[:2], n.s.warnings[:2])))

# ======================================================================================================================================================
T.section("5c ramp23 (ha-fixes): a brief flicker between the readiness check and the start itself no longer loses the night")
# The nightly start reads the readiness (after its own bounded wait), then asks the real guarded start, which reads the readiness AGAIN. A readiness blocker that flickers for a few seconds
# in between (the live comparison, the import data, the plan inputs) made the guarded start refuse with NOT_READY, which was a BLOCK: no retry, the night was lost. NOT_READY is now a WAIT
# (the existing single retry after 5 minutes, every condition read again) when EVERY blocker in the refusal text is LIVE_NOT_MATCH, PLAN_INVALID or IMPORT_DATA_UNTRUSTED; anything else stays a BLOCK.
FLICK = "binary_sensor.ecco_readiness_live_match"
NIGHT_ID = "ecco_gentle_nightly_start"


def flicker_world(extra=(), back_after: float | None = 5.0, **kw):
    """A night in which the FIRST call of the real guarded start sees the given blockers (the readiness the nightly itself read a moment before was ready); they come back after back_after seconds."""
    n = Night(delay=0.0, **kw)
    ready_for_night(n)
    sc = n.s.scripts[GUARD]
    orig = sc.start
    seen = {"n": 0, "result": []}
    items = ((FLICK, "off", "on"),) + tuple(extra)

    def start(variables, on_done=None):
        seen["n"] += 1
        if seen["n"] == 1:
            for ent, bad, _good in items:
                n.s.set(ent, bad)
            if back_after is not None:
                def back():
                    for ent, _bad, good in items:
                        n.s.set(ent, good)
                n.s.after(back_after, back)
        return orig(variables, on_done)
    sc.start = start
    return n, seen


def first_refusal(n) -> str:
    """The text the real guarded start wrote for the first request (the history of the last-result helper)."""
    return next((s for _t, e, s in n.s.history if e == LASTR and s.startswith("REFUSED")), "")


n, seen = flicker_world()
n.run_to("00:50")
fr = first_refusal(n)
check("5c: the real guarded start refuses the first request with NOT_READY and names ONLY the flickering blocker (the text the nightly start classifies)",
      fr.startswith("REFUSED NOT_READY - ") and "(blocked by LIVE_NOT_MATCH), so nothing was started" in fr, fr)
check("5c: a 5 second LIVE_NOT_MATCH flicker costs one request, the single retry 5 minutes later starts the night (second request only, one plan, one press), no alarm",
      seen["n"] == 2 and n.started() and n.result().startswith("STARTED - on the second request") and len(n.plan_calls) == 1 and len(n.press) == 1
      and all(a["level"] == "INFO" for a in n.alerts()), f"{seen['n']} {n.result()!r} {n.alerts()}")
n, seen = flicker_world(extra=((f"binary_sensor.{D}_ecco_import_data_trusted", "off", "on"),))
n.run_to("00:50")
check("5c: LIVE_NOT_MATCH and IMPORT_DATA_UNTRUSTED together (both brief) are retried once and start the night", seen["n"] == 2 and n.started() and n.result().startswith("STARTED - on the second request"), f"{seen['n']} {n.result()!r} {first_refusal(n)!r}")
n, seen = flicker_world(extra=((f"binary_sensor.{D}_ecco_urm_ready", "off", "on"),))
n.run_to("00:50")
fr = first_refusal(n)
check("5c: a brief blocker TOGETHER with another one (the recovery manager is not ready) stays a BLOCK: one request, no retry, BLOCKED, the night does not start, the owner is told it is blocked",
      "URM_NOT_READY" in fr and seen["n"] == 1 and not n.started() and n.result().startswith("BLOCKED NOT_READY") and n.plan_calls == [] and n.press == []
      and any("is blocked" in a["text"] for a in n.alerts()), f"{seen['n']} {n.result()!r} {fr!r}")
n, seen = flicker_world(back_after=None)
n.run_to("00:50")
check("5c: a LIVE_NOT_MATCH that does NOT go away: the retry is not made (the readiness is read again and is not ready), GAVE UP, nothing asked of the dongle, and the phone text says there was no second try",
      seen["n"] == 1 and not n.started() and n.result().startswith("GAVE UP") and "was not possible" in n.result() and n.plan_calls == [] and n.press == []
      and any("no second try" in a["text"] and "did not start" in a["text"] for a in n.alerts()), f"{seen['n']} {n.result()!r} {n.alerts()}")
n, seen = flicker_world(back_after=400.0)
n.run_to("00:50")
check("5c: a blocker that is still there when the retry is due (back after 400 s) is not retried either: one request, GAVE UP, no start", seen["n"] == 1 and not n.started() and n.result().startswith("GAVE UP"), f"{seen['n']} {n.result()!r}")
check("5c: no template error and no warning of the model in the flicker worlds", n.s.template_errors == [] and n.s.warnings == [], str((n.s.template_errors[:2], n.s.warnings[:2])))
# the REAL text of every NOT_READY refusal through the REAL classification template of the package
NIGHT_DOC = package("ecco_gentle_nightly")


def _find(node, key):
    if isinstance(node, dict):
        if key in node:
            return node
        for v in node.values():
            r = _find(v, key)
            if r is not None:
                return r
    elif isinstance(node, list):
        for v in node:
            r = _find(v, key)
            if r is not None:
                return r
    return None


VARS = _find([a for a in NIGHT_DOC["automation"] if a["id"] == NIGHT_ID], "reason_class")
for label, setup, want in (("LIVE_NOT_MATCH only", lambda w: w.s.set(FLICK, "off"), "WAIT"),
                           ("LIVE_NOT_MATCH and the recovery manager not ready", lambda w: (w.s.set(FLICK, "off"), w.s.set(f"binary_sensor.{D}_ecco_urm_ready", "off")), "BLOCK"),
                           ("supervision not stable only", lambda w: w.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "300"), "BLOCK")):
    n, before = guarded("clear", extra=setup)
    text = n.s.state(LASTR)
    rv = {"result": text, "started": False}
    reason = str(n.s.render_native(VARS["reason"], rv)).strip()
    cls = str(n.s.render_native(VARS["reason_class"], dict(rv, reason=reason))).strip()
    check(f"5c: the real refusal text for {label} ({text[:70]!r}) is classified {want} by the package's own template", text.startswith("REFUSED NOT_READY - ") and cls == want, f"{reason} {cls} {text!r}")

# ======================================================================================================================================================
T.section("5d ramp25 R3: RESTORE_MODE_NOT_FULL through the real chain (the unattended night needs the restore mode FULL; the attended night does not)")
MODE = f"sensor.{D}_ecco_recovery_mode"


def night_with_mode(mode: str, session: bool, unattended: bool):
    n = Night(delay=1.0, session=session, unattended=unattended)
    n.s.set("binary_sensor.ecco_legacy_smartdeye_silent_24h", "on")
    n.s.set("input_boolean.ecco_legacy_smartdeye_disconnected", "on")
    n.s.set(MODE, mode)
    ready_for_night(n)
    n.run_to("00:40")
    return n


n = night_with_mode("FULL", False, True)
check("5d control: the unattended night with the restore mode FULL starts and tells nothing", n.started() and n.alerts() == [], f"{n.result()!r}")
n = night_with_mode("PROTECT_ONLY", False, True)
a = n.alerts()
check("5d unattended night with the restore mode PROTECT_ONLY: the readiness lists RESTORE_MODE_NOT_FULL alone, the scheduler asks for nothing (no plan, no press) and the result is SKIPPED NOT_READY naming it, with one quiet INFO message",
      n.s.states["sensor.ecco_readiness_gentle"][1].get("unattended_blockers") == "RESTORE_MODE_NOT_FULL" and n.press == [] and n.plan_calls == [] and not n.started()
      and n.result().startswith("SKIPPED NOT_READY - ") and "RESTORE_MODE_NOT_FULL" in n.result() and len(a) == 1 and a[0]["level"] == "INFO" and "NOT_READY" in a[0]["text"] and W.text_problems(a[0]["text"]) == [],
      f"{n.result()!r} {a} {n.s.states['sensor.ecco_readiness_gentle'][1]}")
n = night_with_mode("unavailable", False, True)
check("5d the same when the restore mode cannot be read (fail closed)", n.press == [] and not n.started() and "RESTORE_MODE_NOT_FULL" in n.result(), f"{n.result()!r}")
n = night_with_mode("PROTECT_ONLY", True, False)
check("5d an ATTENDED night (session on) with the restore mode PROTECT_ONLY starts as before", n.started() and len(n.press) == 1 and n.result().startswith("STARTED"), f"{n.result()!r} {n.s.state('sensor.ecco_readiness_gentle')}")
n = night_with_mode("PROTECT_ONLY", True, True)
check("5d session on AND unattended allowed with PROTECT_ONLY: the night is ATTENDED_READY and starts (the session is the permission, as before)", n.started() and n.s.state("sensor.ecco_readiness_gentle") == "ATTENDED_READY", f"{n.result()!r} {n.s.state('sensor.ecco_readiness_gentle')}")
# a MANUAL start through the guarded start reads the readiness the same way: with the session off and the unattended switch on it needs the unattended list, so it is refused for PROTECT_ONLY too;
# with the session on it starts as before
n, before = guarded_off("clear", extra=lambda w: w.s.set(MODE, "PROTECT_ONLY"))
check("5d a MANUAL start with the session off and the unattended switch on reads the unattended list: refused NOT_READY naming RESTORE_MODE_NOT_FULL, nothing asked of the dongle",
      n.s.state(LASTR).startswith("REFUSED NOT_READY - ") and "RESTORE_MODE_NOT_FULL" in n.s.state(LASTR) and (len(n.plan_calls), len(n.press)) == before and not n.started(), n.s.state(LASTR))
n, before = guarded("clear", extra=lambda w: w.s.set(MODE, "PROTECT_ONLY"))
check("5d a MANUAL start with the session ON and PROTECT_ONLY starts as before (the attended list does not carry the token)", n.started() and n.s.state(LASTR).startswith("STARTED"), n.s.state(LASTR))
check("5d no template error and no warning of the model in these worlds", n.s.template_errors == [] and n.s.warnings == [], str((n.s.template_errors[:2], n.s.warnings[:2])))

# ======================================================================================================================================================
T.section("6 hafix round 3: H2-NS-01, a Home Assistant that starts AFTER the window opened tells the missed night")
# H2-NS-01 (isolated real Home Assistant run, 15 Dec 2026, MEASURED on clocks 00:30:09 / 00:30:44): when Home Assistant was not running at the due minute the nightly start did not run (no
# trace), nothing started (R9, correct) and NOTHING told the owner. The new automation ecco_nightly_missed_told tells it once, after the nightly start's own run can no longer be in flight.
# Every check of "told" FAILS on 419a49e (no such automation, no result text, no alert) and passes now; every check of "not told" holds on both.
TOLD_ID = "ecco_nightly_missed_told"


def night_started_at(hhmm: str, sec: int = 0, **kw):
    """Home Assistant STARTS at the local time `hhmm:sec` of the night (the window 00:30 to 05:30 is already open or about to open); the guarded chain is the real one."""
    n = Night(delay=0.0, t0=at_local(hhmm) + sec, **kw)
    n.s.set(f"sensor.{D}_ecco_supervision_supervised_s", "3600")
    n.s.settle()
    return n


def told(n) -> bool:
    return n.result().startswith("SKIPPED MISSED - ")


def missed_told_runs(n) -> int:
    return len([a for a in n.s.automations if a.id == TOLD_ID for _ in a.fired])


WIN = str(int(at_local("00:30")))
n = night_started_at("00:30", 25)
check("H2-NS-01: the model starts Home Assistant 25 s AFTER the due minute (the real run's edge_c clock): the nightly start did not run, nothing started, nothing is told yet",
      n.press == [] and n.plan_calls == [] and not n.started() and n.result() == "" and n.s.state("input_text.ecco_nightly_last_attempt") == "" and n.alerts() == [], f"{n.result()!r}")
n.run_to("00:40")
check("H2-NS-01: still silent at 00:40 (the nightly start's own run could still be in flight until 660 s after the due time)", n.result() == "" and n.alerts() == [])
n.run_to("00:42")
a = n.alerts()
check("H2-NS-01: at 00:41 the owner is told ONCE: the MISSED result text, the persistent notice and ONE quiet INFO alert (the same three writes as the nightly start's missed run)",
      told(n) and "was NOT started late" in n.result() and len(a) == 1 and a[0]["level"] == "INFO" and a[0]["event"] in ("RAISE", "REPEAT") and "reason MISSED" in a[0]["text"] and W.text_problems(a[0]["text"]) == []
      and "reason MISSED" in str(n.s.notifications.get("ecco_gentle_nightly")) and a[0]["source"] == f"automation.{TOLD_ID}", f"{n.result()!r} {a}")
check("H2-NS-01: the window is recorded as attempted (so nothing is told twice) and NOTHING was asked of the dongle (no plan, no arm, no press), no lease", n.s.state("input_text.ecco_nightly_last_attempt") == WIN
      and n.press == [] and n.plan_calls == [] and not n.started() and n.s.state(f"switch.{D}_gentle_charge_write_enable") == "off", n.s.state("input_text.ecco_nightly_last_attempt"))
n.run_to("05:00")
check("H2-NS-01: and it stays told once for the rest of the window", len(n.alerts()) == 1 and n.press == [])
check("H2-NS-01: no template error and no warning of the model", n.s.template_errors == [] and n.s.warnings == [], str((n.s.template_errors[:2], n.s.warnings[:2])))
n = night_started_at("00:36", 0)
n.run_to("00:40")
check("H2-NS-01: Home Assistant starts at 00:36 (six minutes after the due time): not told before the nightly start's run can be over", n.result() == "" and n.alerts() == [])
n.run_to("00:42")
check("H2-NS-01: ... and told at 00:41", told(n) and len(n.alerts()) == 1 and n.press == [], n.result())
n = night_started_at("02:00", 0)
n.run_to("02:01")
check("H2-NS-01: Home Assistant starts at 02:00, inside the window and long after the due time: told at once, once", told(n) and len(n.alerts()) == 1 and n.press == [] and n.plan_calls == [], n.result())
n = night_started_at("00:30", 25, unattended=False)
n.s.set("input_number.ecco_gentle_start_offset_min", "30")
n.s.settle()
n.run_to("01:00")
check("H2-NS-01: with the owner's 30 minute offset the due time is 01:00: Home Assistant started at 00:30:25, the due time is still AHEAD, so nothing is told yet and the nightly start asks at 01:00",
      n.result().startswith("STARTED") or n.started(), f"{n.result()!r}")
# a Home Assistant that starts BEFORE the due minute leaves the night to the nightly start, which starts it normally and tells nothing more
n = night_started_at("00:29", 50)
n.run_to("00:50")
check("H2-NS-01: Home Assistant started at 00:29:50 (before the due minute): the nightly start starts the night normally and the new automation tells nothing (one attended-night INFO only)",
      n.started() and n.result().startswith("STARTED") and len(n.alerts()) == 1 and "ATTENDED night" in n.alerts()[0]["text"] and not told(n), f"{n.result()!r} {n.alerts()}")
# the nightly start fires on a LATE edge itself (the TOU table of the dongle arrives 45 s after the start): it tells the missed run, and the new automation adds nothing
n = night_started_at("00:30", 25)
for i in range(1, 7):
    n.s.set(f"sensor.{D}_ecco_timezone{i}_time", "unavailable")
n.s.settle()
n.s.advance(40)
for i, (tm, c, soc) in enumerate(TOU, 1):
    n.s.set(f"sensor.{D}_ecco_timezone{i}_time", tm)
n.s.settle()
n.run_to("00:35")
first = n.result()
check("H2-NS-01: the dongle's TOU table arrives 45 s after the start: the nightly start sees the edge and tells the missed run ITSELF (R9)", first.startswith("SKIPPED MISSED - ") and len(n.alerts()) == 1 and n.press == [], f"{first!r} {n.alerts()}")
n.run_to("00:50")
check("H2-NS-01: and the new automation tells NOTHING more (one result, one alert: never twice)", n.result() == first and len(n.alerts()) == 1 and n.press == [], f"{n.result()!r} {len(n.alerts())}")
# what is NOT told
for label, setup in (("the Gentle automation switch is off (the owner's own choice)", lambda w: w.s.set("input_boolean.ecco_gentle_automation_enabled", "off")),
                     ("a Skip tonight is held (the owner's own choice)", lambda w: w.s.set("sensor.ecco_plan_export_hold", "held", {"held_by": "skip_tonight"})),
                     ("a Gentle lease is already open", lambda w: w.s.set(f"binary_sensor.{D}_gentle_charge_active", "on")),
                     ("a Free Power lease is open", lambda w: w.s.set(f"binary_sensor.{D}_free_power_active", "on")),
                     ("this window was already attempted (the nightly start ran before the restart)", lambda w: w.s.set("input_text.ecco_nightly_last_attempt", WIN)),
                     ("the clock is not trusted for Home Assistant schedules", lambda w: w.s.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "off")),
                     # VD-07 (independent review of 15 Dec 2026): the night DID run and then ended; Home Assistant lost power at 00:40 and restored its helpers to the 00:25 save (H2-RS-01),
                     # so no attempt is recorded and every lease flag reads off, but the dongle left a flag: the latch is set (a dead-man end) or a planned stop is owed (an end by the target or the window; H-06,
                     # review of 16 Dec 2026: a dead-man end sets the latch and no planned stop, so the two flags are separate worlds below and the last one sets both). "Was NOT started late" would be false: each of these told it on 9a8ef71.
                     ("the recovery latch is set (the dongle's recovery state is required)", lambda w: w.s.set(f"binary_sensor.{D}_ecco_recovery_required", "on")),
                     ("the recovery latch cannot be read (unavailable counts as set)", lambda w: w.s.set(f"binary_sensor.{D}_ecco_recovery_required", "unavailable")),
                     ("a planned stop is owed", lambda w: w.s.set(f"binary_sensor.{D}_ecco_planned_stop_owed", "on")),
                     ("the planned-stop flag cannot be read (unavailable counts as owed)", lambda w: w.s.set(f"binary_sensor.{D}_ecco_planned_stop_owed", "unavailable")),
                     ("the planned-stop flag is unknown", lambda w: w.s.set(f"binary_sensor.{D}_ecco_planned_stop_owed", "unknown")),
                     ("the night that ran left both flags (a dead-man end sets the latch, an end by the target or the window leaves a stop owed): latch set AND a planned stop owed AND no attempt recorded", lambda w: (w.s.set(f"binary_sensor.{D}_ecco_recovery_required", "on"),
                                                                                                                                              w.s.set(f"binary_sensor.{D}_ecco_planned_stop_owed", "on")))):
    n = night_started_at("00:30", 25)
    setup(n)
    n.s.settle()
    n.run_to("01:00")
    check(f"H2-NS-01: nothing is told when {label}", n.result() == "" and n.alerts() == [] and n.press == [] and n.plan_calls == [] and n.s.notifications.get("ecco_gentle_nightly") is None
          and (n.s.state("input_text.ecco_nightly_last_attempt") in ("", WIN)), f"{n.result()!r} {n.alerts()}")
n = night_started_at("00:30", 25)
n.s.set(f"binary_sensor.{D}_ecco_recovery_required", "off")
n.s.set(f"binary_sensor.{D}_ecco_planned_stop_owed", "off")
n.s.settle()
n.run_to("01:00")
check("VD-07: with the latch off and no planned stop owed (both read and off) the missed night is still told, once (the two new conditions refuse nothing that was told before)", told(n) and len(n.alerts()) == 1, f"{n.result()!r}")
for label, hhmm, sec in (("after the window ended (05:40)", "05:40", 0), ("long before the window (22:00)", "22:00", 0), ("a due time still ahead (00:10)", "00:10", 0)):
    n = night_started_at(hhmm, sec)
    n.run_to("23:59" if hhmm == "22:00" else ("00:29" if hhmm == "00:10" else "06:30"), 1 if hhmm == "22:00" else 1)
    check(f"H2-NS-01: Home Assistant starting {label} tells nothing", n.result() == "" and n.alerts() == [] and n.press == [], f"{n.result()!r} {n.alerts()}")
# the clock never becomes trusted: the bounded wait ends and nothing is told or written
n = night_started_at("00:30", 25)
n.s.set("binary_sensor.ecco_time_trusted_for_ha_schedules", "off")
n.s.settle()
n.run_to("01:30")
check("H2-NS-01: a clock that is never trusted ends the bounded 10 minute wait quietly: nothing told, nothing written, no warning", n.result() == "" and n.alerts() == [] and n.s.warnings == [], f"{n.s.warnings[:2]}")
# the automation only ever writes the three things and asks nothing of the dongle
n = night_started_at("00:30", 25)
n.run_to("00:45")
svc = sorted({c[1] for c in n.s.service_log if c[0] >= at_local("00:30")})
check("H2-NS-01: in a told night the only services called are the helper writes, the persistent notice and the alert script (no dongle service, no button, no switch)",
      all(s_.startswith(("input_text.", "persistent_notification.", "script.ecco_alert_raise", "input_datetime.", "notify.", "script.turn_on", "timer.", "input_boolean.", "input_number.")) for s_ in svc)
      and not [s_ for s_ in svc if s_.startswith(("esphome", "button", "switch", "number", "select"))], str(svc))

# ======================================================================================================================================================
T.section("5 what this suite cannot prove")
print("  NOTE  everything above is the offline model of Home Assistant (_wp2_sim.py); T-013 (a real instance) must show: template entity re-render order at the minute tick, "
      "the template trigger's false-to-true edge, the default of a never-written input_datetime, wait_template timing, the companion app's critical payload")

T.finish()
if FAILURES:
    sys.exit(1)
