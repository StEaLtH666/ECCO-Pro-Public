"""Shared support for the pr96cov suites (test_ecco_auto_guard_suspended.py, test_ecco_auto_link_drop_all_entities.py, test_ecco_auto_test_period.py, test_ecco_auto_dump_origin.py,
test_ecco_auto_evidence_dump.py and test_ecco_manifest_closure.py). NOT a suite: it holds no checks and its name does not start with test_, so nothing runs it.

It repeats, for the new suites only, the small world builders of test_ecco_auto_sessions.py (importing a suite would run it): the world of the real permission, evidence and session
packages, a hand-driven End button, and the guard's running lease. Nothing in an existing file is changed. Test-only; no Home Assistant, no network, no hardware.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _ecco_auto_support as T  # noqa: E402
from _ecco_auto_support import ROOT, OWNER, OTHER, S, call, new_world, run, walk  # noqa: E402,F401

P = "ecco_clock_dongle_"
BUILD = f"sensor.{P}ecco_build_identity"
BUILD_A = T.BUILD_A
BUILD_B = "ecco-r1 build B; profile deye-8k; ESPHome 2026.8.2; config 0x2222bbbb"
FP_ARMED = "input_boolean.ecco_free_power_schedule_armed"
D_ARMED = "input_boolean.ecco_dump_to_grid_schedule_armed"
FP_START = "input_datetime.ecco_free_power_schedule_start"
FP_DUR = "input_number.ecco_free_power_schedule_duration"
FP_POW = "input_number.ecco_free_power_schedule_power"
FP_LAST = "input_text.ecco_free_power_schedule_last_result"
D_START = "input_datetime.ecco_dump_to_grid_schedule_start"
D_DUR = "input_number.ecco_dump_to_grid_schedule_duration"
READY = "sensor.ecco_auto_ready_free_power"
PLAN = "sensor.ecco_auto_plan_free_power"
PERMS = "sensor.ecco_auto_permission_free_power"
PERMS_D = "sensor.ecco_auto_permission_dump"
ORIGIN_T = "input_text.ecco_auto_origin_free_power"
BOOKING = "input_text.ecco_auto_booking_free_power"
RESULT = "input_text.ecco_auto_sessions_result"
PRATES = "sensor.ecco_import_rates_ahead"
OWNER_ID = "input_text.ecco_auto_owner_user_id"
LATCH = "binary_sensor.ecco_recovery_latch"
ACTIVE = f"binary_sensor.{P}free_power_active"
ENDBTN = f"button.{P}end_free_power_restore_now"
STATUS = f"sensor.{P}free_power_status"
ENDS_AT = f"sensor.{P}free_power_ends_at"
OPFLAG = f"binary_sensor.{P}free_power_operation_in_progress"
HOLD = "sensor.ecco_plan_export_hold"
PEND = "input_boolean.ecco_auto_guard_stop_pending_free_power"
GENTLE = [f"binary_sensor.{P}gentle_charge_{x}" for x in ("active", "snapshot_valid", "operation_in_progress", "operator_needed")]
DUMP_FL = [f"binary_sensor.{P}dump_to_grid_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
FP_FL = [f"binary_sensor.{P}free_power_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]

T0 = "2026-12-28 10:00:00"
PROPOSAL = dict(T.PROPOSAL)
L = T.local
set_rates = T.set_rates

_TEXT: dict = {}


def pkg(name: str) -> dict:
    """The parsed real package (cached) and, through text(), its text."""
    if name not in _TEXT:
        _TEXT[name] = T.load_pkg(name)
    return _TEXT[name][1]


def text(name: str) -> str:
    pkg(name)
    return _TEXT[name][0]


def without_automation(package: dict, auto_id: str) -> dict:
    out = copy.deepcopy(package)
    out["automation"] = [a for a in out["automation"] if a["id"] != auto_id]
    return out


def sessions_quiet(sess: dict | None = None) -> dict:
    """The session package without the arranger's own 5 minute automation, so that a test calls the script itself."""
    return without_automation(sess if sess is not None else pkg("ecco_auto_sessions.yaml"), "ecco_auto_arranger_free_power")


class FakeDongle:
    """The dongle entities the guard and the verdict read, driven by hand: the End button counts its presses."""

    def __init__(self, w):
        self.w = w
        self.presses = 0
        self.press_times: list = []
        w.service_handlers["button.press"] = self._press

    def _press(self, entity, data):
        if entity != ENDBTN:
            raise S.Unsupported(f"button {entity}")
        self.presses += 1
        self.press_times.append(self.w.t)
        self.w.set(ENDBTN, S.local_str(self.w.t))


def world(pkgs, start=T0, owner=OWNER, free=("13:00", "15:00"), perm=True, perm_kw=None, **kw):
    """The world of the real packages in `pkgs`, every reading the automatic path needs good, and (perm=True) a standing Free Power permission given by the owner."""
    w, ha = new_world(pkgs, start=start)
    w.set("sensor.ecco_auto_boot_probe", "up")
    w.set(BUILD, BUILD_A)
    w.set("number.ecco_clock_dongle_dump_to_grid_max_grid_export", "3000.0")
    if owner:
        w.set(OWNER_ID, owner)
    w.set("input_text.ecco_auto_ev_free_power_level", "LEFT_ALONE")
    w.set("input_text.ecco_auto_ev_free_power_firmware", BUILD_A)
    w.set("input_number.ecco_auto_ev_free_power_power_w", "3000.0")
    w.set(f"binary_sensor.{P}telemetry_online", "on")
    w.set(f"binary_sensor.{P}configuration_online", "on")
    w.set(HOLD, "clear")
    w.set("input_number.ecco_grid_import_ceiling_w", "11000.0")
    w.set("binary_sensor.ecco_readiness_profile_valid", "on")
    w.set("binary_sensor.ecco_readiness_live_match", "on")
    w.set("binary_sensor.ecco_alert_path_ready", "on")
    w.set("sensor.ecco_battery_soc", "40.0")
    w.set("sensor.ecco_config_battery_capacity", "30.0")
    w.set("sensor.ecco_config_maximum_grid_charge_power", "8000")
    w.set(LATCH, "off")
    for e in GENTLE + DUMP_FL + FP_FL:
        w.set(e, "off")
    w.set(FP_ARMED, "off")
    w.set(D_ARMED, "off")
    w.set(FP_START, S.local_str(w.t + 20 * 3600))
    w.set(FP_DUR, "45.0")
    w.set(FP_POW, "2500.0")
    w.set(FP_LAST, "")
    w.set(D_START, S.local_str(w.t + 30 * 3600))
    w.set(D_DUR, "30.0")
    if free:
        set_rates(w, *free)
    ha.start()
    run(w, 120)
    if perm:
        fields = dict(PROPOSAL)
        fields.update(perm_kw or {})
        call(ha, w, "ecco_auto_perm_propose", user=OWNER, **fields)
        call(ha, w, "ecco_auto_perm_give", user=OWNER, function="free_power")
        run(w, 90)
    return w, ha


BOOK_START = L("10:30")


def guard_world(guard: dict | None = None, source="PRICE", rates_until="12:00", start=T0, extra=None):
    """A Free Power lease that the guard is about to supervise: the real permission, evidence, session (quiet) and guard packages, a hand-driven End button, a booking the arranger made and a start
    button press that proves the start script's own press. The lease is NOT on yet (see lease_on)."""
    g = guard if guard is not None else pkg("ecco_lease_guard_auto.yaml")
    w, ha = world([pkg("ecco_auto_permission.yaml"), pkg("ecco_auto_evidence.yaml"), sessions_quiet(), g] + list(extra or []), start=start, free=("10:00", rates_until))
    d = FakeDongle(w)
    w.set(ACTIVE, "off")
    w.set(STATUS, "IDLE")
    w.set(ENDS_AT, "unknown")
    w.set(OPFLAG, "off")
    w.set(ENDBTN, "unknown")
    w.set("script.ecco_free_power_start_scheduled", "on")
    w.set(FP_ARMED, "on")
    run(w, 2)
    w.set(BOOKING, f"BOOKED;1;{int(BOOK_START)};{int(BOOK_START) + 3600};3000;60;{source}")
    w.set(ORIGIN_T, f"AUTO;1;{int(BOOK_START)};3000;60;0")
    w.set("button.ecco_clock_dongle_start_free_power_charge_now", S.local_str(BOOK_START + 1.0))
    w.set("input_text.ecco_free_power_start_press_context", "01SIMRUNPR96COV0000001")
    w.ctx_of["button.ecco_clock_dongle_start_free_power_charge_now"] = {"user_id": None, "id": "01SIMRUNPR96COV0000001"}
    w.at(BOOK_START + 0.5, lambda: w.set(FP_LAST, "STARTING - 3000W until 11:30"))
    return w, ha, d


def lease_on(w, end_off=0, status="ACTIVE - VERIFIED OK; 155A grid charge", op="off"):
    """The lease turns on at the booked start (the guard marks the booking STARTED) and runs verified: status, operation flag, end time."""
    w.run_until(BOOK_START + 5)
    w.set(STATUS, status)
    w.set(OPFLAG, op)
    w.set(ENDS_AT, S.local_str(BOOK_START + 3600 + end_off))
    w.set(ACTIVE, "on")
    run(w, 30)
