"""Offline suite for ONE BOOKING, ONE RUN (round 12 of the guard of automatic Free Power runs, 27 Dec 2026; decisions F-1 and F-2 of OPEN_F_96, review findings RSF7-1, RSF7-2 and RSF7-3 of the independent
re-check of 9d801420): home-assistant/packages/ecco_lease_guard_auto.yaml (the guard, its press note and its clearing automation), ecco_auto_permission.yaml (the Off answer) and, end to end, the real
start script, gate, sessions, evidence and messages packages in the simulator of the residual suite (test_ecco_auto_support.py).

WHAT THE RE-CHECK FOUND (each chain below was reproduced with the real packages FIRST; the cases fail against the guard of 9d801420):
  RSF7-1  ECCO's own run is marked STARTED. It ends while Home Assistant restarts (the dongle is back before the automations run, so no off change is ever seen) and the booking keeps saying STARTED.
          The owner presses start himself 4 or 15 minutes later, WITH his user id: the guard took the new lease for ECCO's own run and ended it (the permission reads SUSPENDED after the restart).
          No note was written because the note covered only BOOKED and STARTING.
  RSF7-2  the same class without a restart: the lease goes off with a status that is not RESTORED OK (the dead-man switch, the independent F4 stop or STOP GRID CHARGING stop a run without putting the
          settings back), the verdict waits up to 60 seconds and the booking keeps saying STARTED; a new press at +3, +20 or +50 seconds, by another automation or by a person, was ended about 6 seconds later.
  RSF7-3  the Off answer said the plain OK while a run was going on that ECCO had not proved to be its own (a BOOKED booking with the FOREIGN note, a failed helper write, a CANCELLED booking with a
          run going): the owner's permission is off, an automatic booking was disarmed, and ECCO's own run went on and was not ended.

THE RULES NOW:
  [1] one booking, one run   when the lease reads OFF after the booking said STARTED (a normal end, a stop that does not restore, the dead-man or the F4 stop, a link drop, a Home Assistant restart: at the
                             Home Assistant start when the lease reads off then) the guard writes the note ENDED;<booked start> (clear_pending automation). A STARTED booking with that note (or with the FOREIGN
                             note) is NOT ECCO's any more: the guard never presses End for it, with or without a user id.
  [2] a later press          while the booking says STARTED and the lease reads OFF, a press of the start button that is not positively the start script's own writes the FOREIGN note (and the notice follows as for any
                             foreign press). A press while the lease reads on (a refused second press during ECCO's own run) writes nothing and does not disturb ECCO's own run.
  [3] the Off answer         never says the plain OK while a run is going on that ECCO has not proved to be its own: lease on and the booking is not STARTED (or STARTED but over), or a foreign start under way:
                             CHECKING, ECCO will not end it, END FREE POWER - RESTORE NOW.
  [4] mutation               each new rule is needed (section [M]; every mutant is caught by a case of this suite).

ROUND 13 (27 Dec 2026 evening; review findings RSF8-1 and RSF8-2 of the re-check of round 12; sections [7] and [8], the cases fail against the files of round 12):
  RSF8-1  a press that Home Assistant sees while it is starting (before its automations are attached), after ECCO's own run has ended, leaves no ENDED and no FOREIGN note and the booking says STARTED: a press LATER than the
          booking record's own last change (plus 1 s) with a lease flag that turned on at or after it is a later run (guard: later_run, the note FOREIGN written at a Home Assistant start and at the guard's next trigger; the
          answer to Off reads the note). A refused second press during ECCO's own run is not hit. Stated cost: a refused press followed by a link blip.
  RSF8-2  the answer to Off with a lease flag that reads neither on nor off (unavailable, unknown) and a booking that is not STARTED (or STARTED but over) is CHECKING, not the plain OK, in words that say ECCO cannot read the flag.

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_ecco_auto_support as T  # noqa: E402
from test_ecco_auto_support import OWNER, S, call, new_world, run  # noqa: E402


FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))

GUARD_TEXT, GUARD = T.load_pkg("ecco_lease_guard_auto.yaml")
PERM_TEXT, PERM = T.load_pkg("ecco_auto_permission.yaml")
_E, EVID = T.load_pkg("ecco_auto_evidence.yaml")
_S, SESS = T.load_pkg("ecco_auto_sessions.yaml")
_A, GATE = T.load_pkg("ecco_schedule_gate.yaml")
FPS_TEXT, FPS = T.load_pkg("ecco_free_power_schedule.yaml")
_M, MSG = T.load_pkg("ecco_auto_messages.yaml")

P = "ecco_clock_dongle_"
BUILD = f"sensor.{P}ecco_build_identity"
BUILD_A = "ecco-r1 build A; profile deye-8k; ESPHome 2026.8.2; config 0x1111aaaa"
ACTIVE = f"binary_sensor.{P}free_power_active"
STATUS = f"sensor.{P}free_power_status"
ENDS_AT = f"sensor.{P}free_power_ends_at"
OPFLAG = f"binary_sensor.{P}free_power_operation_in_progress"
ENDBTN = f"button.{P}end_free_power_restore_now"
STARTBTN = f"button.{P}start_free_power_charge_now"
SCRIPT = "script.ecco_free_power_start_scheduled"
FP_ARMED = "input_boolean.ecco_free_power_schedule_armed"
FP_START = "input_datetime.ecco_free_power_schedule_start"
FP_LAST = "input_text.ecco_free_power_schedule_last_result"
BOOKING = "input_text.ecco_auto_booking_free_power"
ORIGIN_T = "input_text.ecco_auto_origin_free_power"
PERM_RESULT = "input_text.ecco_auto_perm_result"
HOLD = "sensor.ecco_plan_export_hold"
REASON = "input_text.ecco_auto_guard_stop_reason_free_power"
PENDING = "input_boolean.ecco_auto_guard_stop_pending_free_power"
HELPER = "input_text.ecco_free_power_start_press_context"
UNPROVEN = "ecco_lease_guard_auto_unproven"
D0 = S.parse_local("2026-12-28 13:00:00")
B = S.parse_local("2026-12-28 10:30:00")          # the booked start of the unit worlds
ALL_PKGS = [FPS, GATE, PERM, EVID, SESS, GUARD, MSG]
STOP_STATUS = "PROTECTIVE STOP - no heartbeat from Home Assistant for 300 s; charging stopped, your settings were NOT put back"
RUN_MUT = "--no-mutants" not in sys.argv


def status_path(w):
    """The booking record's status words from the first STARTING on (consecutive repeats dropped)."""
    words = [h[2].split(";")[0] for h in w.history if h[1] == BOOKING]
    if "STARTING" not in words:
        return []
    out = []
    for x in words[words.index("STARTING"):]:
        if not out or out[-1] != x:
            out.append(x)
    return out


def eworld(tx=6.0, pkgs=None):
    w, ha, d = T.e2e_world(pkgs or ALL_PKGS)
    d.transaction_s = tx
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    return w, ha, d


def to_press(w, d, bound=4000):
    """Run until the Free Power start script has pressed the start button (hard bound: throws)."""
    w.run_until(S.parse_local("2026-12-28 12:59:30"))
    n = 0
    while not d.press_log:
        w.run_until(w.t + 0.05)
        n += 1
        if n > bound:
            raise AssertionError("the start script never pressed the start button")
    return d.press_log[0]


def off(ha, w):
    call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
    return w.state(PERM_RESULT)


def owner_start(w, d, at, bound=6, user=None, unseen=False):
    """The owner's own Free Power start (stage, arm, press the dongle's own start button) at `at`; retried a bounded number of times if the dongle's gate refuses it. `user`: the press is a call of that
    Home Assistant user (the dashboard, the phone: its state change carries his user id); with user None the press is another automation's (no user id, its own context id). `unseen`: the press reaches the
    dongle by a route other than Home Assistant's button (no state change of the start button in Home Assistant: the guard never compares it)."""
    state = {"n": 0}

    def press():
        saved = getattr(w, "state_ctx", None)
        if user is not None:
            w.state_ctx = {"user_id": user}
        try:
            if unseen:
                d._press(S.E_PRESS, {})
            else:
                w.service_handlers["button.press"](S.E_PRESS, {})
        finally:
            w.state_ctx = saved

    def go():
        state["n"] += 1
        w.service_handlers["switch.turn_on"](S.E_ARM, {})
        w.after(1.0, press)
        w.after(4.0, again)

    def again():
        if not d.active and not d.op and state["n"] < bound:
            go()

    w.at(at, go)


def restart(w, ha, pkgs, down_for=10.0):
    """Home Assistant goes down and comes back: the boot marker is new, every start trigger fires."""
    ha.stop()
    w.run_until(w.t + down_for)
    T.kill(w, "sensor.ecco_auto_boot_probe", "unavailable")
    w.set("sensor.ecco_auto_boot_probe", "up")
    pk = [T.sim_copy(p) for p in pkgs] + [copy.deepcopy(T.STUB_ALERT)]
    ha2 = S.HA(w, pk)
    ha2.start()
    return ha2


def stop_without_restore(d):
    """The dongle stops the run WITHOUT putting the settings back (the dead-man switch, the independent F4 stop, STOP GRID CHARGING): the lease flag reads off, the status is not RESTORED OK."""
    d.active = False
    d._pub(ACTIVE, "off")
    d._pub(STATUS, STOP_STATUS)


def notice_text(w):
    return (w.notifications.get(UNPROVEN) or {}).get("message", "")


# ---------------------------------------------------------------------------------------------------------------------------
# the unit world of the residual suite (a booked run at 10:30, the start script running, one second after the booked start)
# ---------------------------------------------------------------------------------------------------------------------------
class EndCounter:
    def __init__(self, w):
        self.w = w
        self.presses = 0
        w.service_handlers["button.press"] = self._press

    def _press(self, entity, data):
        if entity != ENDBTN:
            raise S.Unsupported(f"button {entity}")
        self.presses += 1
        self.w.set(ENDBTN, S.local_str(self.w.t))


def sess_quiet() -> dict:
    out = copy.deepcopy(SESS)
    out["automation"] = [a for a in out["automation"] if a["id"] != "ecco_auto_arranger_free_power"]
    return out


SESS_QUIET = sess_quiet()


def uworld(status="STARTING", origin="auto", fp_start=B, source="PRICE", t_after=1.0, guard=None, perm_pkg=None):
    """A booked run at 10:30 (booking record, origin record, the schedule's own start), the start script running, the clock 1 s after the booked start (the unit world of the residual suite)."""
    pk = [perm_pkg or PERM, EVID, SESS_QUIET, guard or GUARD]
    w, ha = new_world(pk, start="2026-12-28 10:00:00")
    w.set("sensor.ecco_auto_boot_probe", "up")
    w.set(BUILD, BUILD_A)
    w.set("number.ecco_clock_dongle_dump_to_grid_max_grid_export", "3000.0")
    w.set("input_text.ecco_auto_owner_user_id", OWNER)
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
    w.set("binary_sensor.ecco_recovery_latch", "off")
    for e in ("active", "snapshot_valid", "operation_in_progress"):
        w.set(f"binary_sensor.{P}free_power_{e}", "off")
        w.set(f"binary_sensor.{P}dump_to_grid_{e}", "off")
    for e in ("active", "snapshot_valid", "operation_in_progress", "operator_needed"):
        w.set(f"binary_sensor.{P}gentle_charge_{e}", "off")
    w.set("input_boolean.ecco_dump_to_grid_schedule_armed", "off")
    w.set(FP_ARMED, "off")
    w.set(FP_START, S.local_str(fp_start))
    w.set("input_number.ecco_free_power_schedule_duration", "60.0")
    w.set("input_number.ecco_free_power_schedule_power", "3000.0")
    w.set(FP_LAST, "")
    w.set(STATUS, "IDLE")
    w.set(ENDS_AT, "unknown")
    w.set(ENDBTN, "unknown")
    w.set(STARTBTN, "unknown")
    T.set_rates(w, "10:00", "12:00")
    ha.start()
    run(w, 120)
    call(ha, w, "ecco_auto_perm_propose", user=OWNER, **T.PROPOSAL)
    call(ha, w, "ecco_auto_perm_give", user=OWNER, function="free_power")
    run(w, 90)
    d = EndCounter(w)
    w.set(SCRIPT, "on")
    w.set(FP_ARMED, "on")
    run(w, 2)
    w.set(BOOKING, f"{status};1;{int(B)};{int(B) + 3600};3000;60;{source}")
    w.set(ORIGIN_T, {"auto": f"AUTO;1;{int(B)};3000;60;0", "owner": f"OWNER;{int(B) + 300}", "none": ""}[origin])
    w.run_until(B + t_after)
    return w, ha, d


def lease_on(w, op="off"):
    w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
    w.set(OPFLAG, op)
    w.set(ENDS_AT, S.local_str(B + 3600))
    w.set(ACTIVE, "on")
    run(w, 30)


def press_with(w, ctx, value=None):
    """A press of the start button (a state change) made with the given context (id and user id)."""
    saved = getattr(w, "state_ctx", None)
    w.state_ctx = dict(ctx)
    try:
        w.set(STARTBTN, value if value is not None else S.local_str(w.t))
    finally:
        w.state_ctx = saved


def other_press(w, user=None):
    """A press of the dongle's start button that is NOT the start script's (another automation's, or a person's): a fresh context id, the helper is not touched; then one second."""
    press_with(w, {"user_id": user, "id": T.new_ctx_id("other")})
    run(w, 1)


def own_press(w):
    """The start script's own press: it carries the context id the script wrote into its helper."""
    cid = T.new_ctx_id("run")
    w.set(HELPER, cid)
    press_with(w, {"user_id": None, "id": cid})
    run(w, 1)


def fire_clear(ha, w, trigger_id):
    """Fire the clearing automation the way Home Assistant does: 'start' (homeassistant start) or 'lease_off' (the lease flag turned off)."""
    clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
    trig = {"id": "start", "platform": "homeassistant"} if trigger_id == "start" else {"id": "lease_off", "platform": "state", "entity_id": ACTIVE, "from_state": {"state": "on"}, "to_state": {"state": "off"}}
    clear[0].fire(trig)
    run(w, 2)


# ===========================================================================================================================
print("[1] the note ENDED: the guard writes it when the lease reads OFF after the booking said STARTED (at the lease edge and at a Home Assistant start), keeps it while the booking says STARTED, and keeps the FOREIGN note too")


def ended_write(status="STARTED", how="lease_off", lease="on", pk=None):
    """A booking with `status`, the lease flag `lease` before the event; `how`: 'lease_off' (the flag turns off), 'start' (a Home Assistant start fires the clearing automation) or 'unavail_off' (the flag was
    unavailable at the start and turns off later)."""
    w, ha, d = uworld(status=status, origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    if lease == "on":
        lease_on(w)
        w.set(HOLD, "clear")
    elif lease == "unavailable":
        w.set(ACTIVE, "unavailable")
        run(w, 2)
    if how == "lease_off":
        w.set(STATUS, STOP_STATUS)
        w.set(ACTIVE, "off")
        run(w, 3)
    elif how == "start":
        fire_clear(ha, w, "start")
    elif how == "unavail_off":
        fire_clear(ha, w, "start")
        before = w.state(REASON)
        w.set(ACTIVE, "off")
        run(w, 3)
        return w, before
    return w, None


NOTE = f"ENDED;{int(B)}"
for how, lease, status, want, why in (
        ("lease_off", "on", "STARTED", NOTE, "the lease flag turns off while the booking says STARTED (a normal end, a stop that does not restore, the dead-man or F4 stop, a link drop)"),
        ("start", "off", "STARTED", NOTE, "Home Assistant starts and the lease flag reads off while the booking says STARTED (the run ended while Home Assistant was down: the dongle was back before the automations ran)"),
        ("start", "on", "STARTED", "", "Home Assistant starts and the lease flag reads on (ECCO's own run is still going): nothing is written"),
        ("start", "unavailable", "STARTED", "", "Home Assistant starts and the lease flag cannot be read yet: nothing is written yet"),
        ("lease_off", "on", "JUDGED", "", "the lease flag turns off while the booking says JUDGED (the verdict is in)"),
        ("lease_off", "on", "BOOKED", "", "the lease flag turns off while the booking says BOOKED (a foreign run before the start)"),
        ("start", "off", "JUDGED", "", "Home Assistant starts with the lease off and the booking JUDGED"),
        ("start", "off", "CANCELLED", "", "Home Assistant starts with the lease off and the booking CANCELLED")):
    w, _ = ended_write(status, how, lease)
    check(f"[{why}] the guard's note reads {want!r}", w.state(REASON) == want, w.state(REASON))
w, before = ended_write("STARTED", "unavail_off", "unavailable")
check("[Home Assistant starts with the lease flag unavailable, and the flag then turns OFF] nothing at the start, the note ENDED once the flag reads off (a link that came back after the run ended)", before == "" and w.state(REASON) == NOTE, f"{before!r} {w.state(REASON)}")


def preserved(status, note, lease="on", pk=None):
    w, ha, d = uworld(status=status, origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    if lease == "on":
        lease_on(w)
    w.set(REASON, note)
    fire_clear(ha, w, "start")
    return w.state(REASON)


for status, note, want, why in (("STARTED", NOTE, NOTE, "the ENDED note of this booking stays through a Home Assistant start"),
                                ("STARTED", f"FOREIGN;{int(B)}", f"FOREIGN;{int(B)}", "the FOREIGN note of this booking stays through a Home Assistant start while the booking says STARTED"),
                                ("STARTED", f"ENDED;{int(B) + 86400}", "", "an ENDED note of ANOTHER booking is wiped"),
                                ("STARTED", f"FOREIGN;{int(B) + 86400}", "", "a FOREIGN note of ANOTHER booking is wiped"),
                                ("JUDGED", NOTE, "", "an ENDED note is wiped once the booking says JUDGED"),
                                ("CANCELLED", NOTE, "", "an ENDED note is wiped once the booking says CANCELLED"),
                                ("STARTED", "the price is no longer free", "", "a stop reason of the old run is wiped at a Home Assistant start")):
    got = preserved(status, note)
    check(f"[booking {status}, note {note[:30]!r}, a Home Assistant start while the lease reads on] {why}", got == want, got)


# ===========================================================================================================================
print("[2] the press note for a STARTED booking: written only while the lease reads OFF (the run is over); a refused second press during ECCO's own run writes nothing")


def started_press(lease, user=None, own=False, note="", pk=None):
    """A booking that says STARTED (ECCO's own run has been marked) and a press of the start button while the lease reads `lease` ('on': the run is going; 'off': it is over; 'unavailable')."""
    w, ha, d = uworld(status="STARTED", origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    if lease == "on":
        lease_on(w)
    elif lease == "unavailable":
        w.set(ACTIVE, "unavailable")
        run(w, 2)
    if note:
        w.set(REASON, note)
    if own:
        own_press(w)
    else:
        other_press(w, user=user)
    run(w, 3)
    return w


FOREIGN = f"FOREIGN;{int(B)}"
for lease, user, own, want, why in (
        ("off", None, False, FOREIGN, "the lease reads off (ECCO's run is over), another automation presses start"),
        ("off", OWNER, False, FOREIGN, "the lease reads off, the owner presses start with his user id"),
        ("on", None, False, "", "the lease reads on (ECCO's own run is going), another automation's second press is refused by the dongle: it is no foreign start"),
        ("on", OWNER, False, "", "the lease reads on, the owner's second press is refused: it is no foreign start"),
        ("unavailable", None, False, "", "the lease cannot be read (a link blip), a press: nothing is written"),
        ("off", None, True, "", "the lease reads off and the press carries the start script's own context id: ECCO's own press, no note")):
    w = started_press(lease, user, own)
    check(f"[booking STARTED, {why}] the note reads {want!r}", w.state(REASON) == want, w.state(REASON))
w = started_press("off", None, False, note=NOTE)
check("[booking STARTED with the ENDED note, the lease reads off, another press] the FOREIGN note replaces the ENDED note (both stop the guard)", w.state(REASON) == FOREIGN, w.state(REASON))


# ===========================================================================================================================
print("[3] the guard never ends a STARTED booking that has the ENDED or the FOREIGN note; a note of another booking, or no note, changes nothing")


def hold_world(note, status="STARTED", pk=None):
    """The lease reads on, the booking says `status`, the guard's text helper holds `note`; a hold is then set."""
    w, ha, d = uworld(status=status, origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    if note:
        w.set(REASON, note)
    lease_on(w)
    w.set(HOLD, "held")
    run(w, 130)
    return w, d


for note, want_ends, why in (("", 1, "no note: ECCO's own run (control)"),
                             (NOTE, 0, "the ENDED note of this booking"),
                             (FOREIGN, 0, "the FOREIGN note of this booking"),
                             (f"ENDED;{int(B) + 86400}", 1, "an ENDED note of ANOTHER booking (it says nothing about this one)"),
                             (f"FOREIGN;{int(B) + 86400}", 1, "a FOREIGN note of ANOTHER booking")):
    w, d = hold_world(note)
    check(f"[booking STARTED, the lease reads on, {why}, then a hold] End is pressed {want_ends} time(s)", d.presses == want_ends, f"{d.presses}")
w, d = hold_world(NOTE)
check("[booking STARTED with the ENDED note, the lease reads on (a run ECCO has not started), a hold stands for 130 s] the owner is told ONCE that ECCO leaves it alone, in words that say the earlier run of this booking had ended",
      UNPROVEN in w.notifications and "leaves alone" in w.notifications[UNPROVEN]["title"] and "had already ended" in notice_text(w) and "END FREE POWER - RESTORE NOW" in notice_text(w)
      and len([x for x in w.notification_log if x[1] == "create" and x[2] == UNPROVEN]) == 1, f"{list(w.notifications)} {notice_text(w)[:60]}")
w, d = hold_world(FOREIGN)
check("[booking STARTED with the FOREIGN note, the lease reads on, a hold stands] the owner is told that ECCO leaves the run alone (a press that was not ECCO's own start script's)", UNPROVEN in w.notifications and "leaves alone" in w.notifications[UNPROVEN]["title"] and "not ECCO's own" in notice_text(w), f"{notice_text(w)[:80]}")
w, d = hold_world("")
check("[CONTROL, booking STARTED, no note] no notice of a run left alone", UNPROVEN not in w.notifications, str(list(w.notifications)))


# ===========================================================================================================================
print("[4] end to end with the real packages: ECCO's own run ends, a new start follows; one booking is one run (RSF7-1, RSF7-2)")


def after_new_run(w, d, press_at, user, unseen, hold=True, window=230.0):
    """The owner (or another automation) starts a run at `press_at`; a hold is set 25 s after it; the world runs on. The dongle's bus is quiet (its busy windows would refuse the press at some of the
    timings of the review; the chain is the one of the review: the press passes the gate)."""
    d.bus_busy = lambda t: False
    owner_start(w, d, press_at - 1.0, bound=1, user=user, unseen=unseen)
    w.run_until(press_at + 25.0)
    new_lease = w.state(ACTIVE)
    if hold:
        w.set(HOLD, "held")
    w.run_until(press_at + window)
    return new_lease


def stop_case(at, user=None, unseen=False, restore=False, pkgs=None):
    """RSF7-2: ECCO's own run is STARTED and going on; at T0 the dongle stops it (`restore` False: without putting the settings back; True: a normal end); a new press `at` s after T0."""
    w, ha, d = eworld(6.0, pkgs=pkgs)
    to_press(w, d)
    w.run_until(D0 + 100.0)
    mid = w.state(BOOKING).split(";")[0]
    T0 = w.t
    if restore:
        d._end()
    else:
        stop_without_restore(d)
    new_lease = after_new_run(w, d, T0 + at, user, unseen)
    return dict(w=w, d=d, mid=mid, ends=len(d.end_presses), new_lease=new_lease, reason=w.state(REASON), booking=w.state(BOOKING).split(";")[0], active=w.state(ACTIVE), starts=d.successes)


def restart_case(at, user=None, unseen=False, link_down=False, pkgs=None):
    """RSF7-1: ECCO's own run is STARTED and going on; Home Assistant goes down, the run ends meanwhile (the dongle is back before the automations run, or, with `link_down`, its link returns after Home Assistant
    is up), Home Assistant starts; a new press `at` s after the restart."""
    pk = pkgs or ALL_PKGS
    w, ha, d = eworld(6.0, pkgs=pk)
    to_press(w, d)
    w.run_until(D0 + 100.0)
    mid = w.state(BOOKING).split(";")[0]
    if link_down:
        d.set_offline(w.t + 1.0, w.t + 25.0)
    w.at(w.t + 3.0, d._end)
    ha = restart(w, ha, pk, down_for=10.0)
    T0 = w.t
    run(w, 40.0)
    run_booking = w.state(BOOKING).split(";")[0]
    w.run_until(T0 + at - 0.0)
    new_lease = after_new_run(w, d, w.t + 1.5, user, unseen)
    return dict(w=w, d=d, mid=mid, after_restart=run_booking, ends=len(d.end_presses), new_lease=new_lease, reason=w.state(REASON), booking=w.state(BOOKING).split(";")[0], active=w.state(ACTIVE), starts=d.successes)


NOTE_E2E = f"ENDED;{int(D0)}"
FOREIGN_E2E = f"FOREIGN;{int(D0)}"


def left_alone_after_end(r, unseen=False, notice=True):
    """The second run is going on, no End was pressed for it, the guard's note blocks the booking and, while the booking is still open, the owner was told (about a minute after the run began). A press that Home Assistant
    did not see leaves only the note ENDED (written when the first run ended); a press it saw replaces it with the note FOREIGN. `notice` False: the verdict of the first run has closed the booking (JUDGED, up to 60 s after the
    run ended, or at once when the link returns), a closed booking is no candidate and is not touched, so there is nothing to tell (the owner has the verdict message)."""
    w = r["w"]
    note_ok = r["reason"] == (NOTE_E2E if unseen else FOREIGN_E2E)
    told = (UNPROVEN in w.notifications and "leaves alone" in w.notifications[UNPROVEN]["title"]) if notice else True
    return r["ends"] == 0 and r["new_lease"] == "on" and r["active"] == "on" and note_ok and told


for at, user, unseen in ((3.0, None, False), (20.0, None, False), (50.0, None, False), (3.0, OWNER, False), (20.0, OWNER, False), (50.0, OWNER, False), (20.0, None, True)):
    r = stop_case(at, user, unseen)
    who = "a press by another automation (no user id)" if user is None and not unseen else ("a press by the owner (his user id)" if not unseen else "a press that Home Assistant did not see (no state change of the start button)")
    tag = f"[RSF7-2, ECCO's run STARTED, the dongle stops it WITHOUT restoring, {who} at +{at:g} s]"
    check(f"{tag} (setup) ECCO's own run was STARTED and the dongle started a second run", r["mid"] == "STARTED" and r["starts"] == 2, f"{r['mid']} {r['starts']}")
    check(f"{tag} the guard presses NO End for the second run although a hold is set, and the note blocks it (the verdict of the first run closes the booking within 60 s: JUDGED)", left_alone_after_end(r, unseen, notice=False) and r["booking"] == "JUDGED", f"{r['ends']} {r['reason']} {r['booking']}")
for user in (None, OWNER):
    r = stop_case(71.0, user, False)
    check(f"[RSF7-2 CONTROL, the same stop, a press by {'another automation (no user id)' if user is None else 'the owner (his user id)'} at +71 s] the verdict has closed the booking (JUDGED) by then and the second run is left alone, as before", r["booking"] == "JUDGED" and r["ends"] == 0 and r["new_lease"] == "on", f"{r['booking']} {r['ends']} {r['new_lease']}")
for at, user in ((3.0, None), (3.0, OWNER)):
    r = stop_case(at, user, False, restore=True)
    check(f"[RSF7-2, a NORMAL end (RESTORED OK) and a new press at +{at:g} s {'by another automation' if user is None else 'by the owner'}] left alone: no End for the new run", r["ends"] == 0 and r["new_lease"] == "on", f"{r['ends']} {r['new_lease']} {r['reason']}")

for at, user, unseen, link in ((240.0, None, False, False), (240.0, OWNER, False, False), (900.0, OWNER, False, False), (240.0, OWNER, True, False), (240.0, OWNER, False, True)):
    r = restart_case(at, user, unseen, link)
    who = "his user id" if user else "no user id (another automation)"
    tag = f"[RSF7-1, ECCO's run STARTED, it ends while Home Assistant restarts{' (the dongle link returns after Home Assistant is up)' if link else ''}, a press by {'a person with ' if user else ''}{who}{', not seen by Home Assistant' if unseen else ''} {at / 60:g} min after the restart]"
    check(f"{tag} (setup) the booking still says STARTED after the restart (no off change was seen{'; with the link returning later the verdict may close it' if link else ''}) and the dongle started a second run", r["mid"] == "STARTED" and r["starts"] == 2 and r["after_restart"] in (("STARTED", "JUDGED") if link else ("STARTED",)), f"{r['mid']} {r['starts']} {r['after_restart']}")
    check(f"{tag} the guard presses NO End for the second run (the permission reads SUSPENDED after a restart, a hold is set), {'the link came back after Home Assistant was up, the verdict closed the booking (JUDGED) at once and the note ENDED stays: nothing for the guard to touch (control)' if link else 'the note blocks it and the owner is told that ECCO leaves it alone'}", left_alone_after_end(r, unseen or link, notice=not link), f"{r['ends']} {r['reason']} {list(r['w'].notifications)} {r['booking']}")


# --- a refused second press while ECCO's own run is going on must not count as foreign and must not disturb the run ---
def refused_second_press(user=None, pkgs=None):
    """ECCO's own run is STARTED and going on; at +100 s another automation (or the owner) presses start again: the dongle refuses it (its status then reads REJECTED for the rest of the run). A hold is set at +130 s."""
    w, ha, d = eworld(6.0, pkgs=pkgs)
    to_press(w, d)
    w.run_until(D0 + 100.0)
    n0 = len(d.presses)
    owner_start(w, d, w.t + 1.0, bound=1, user=user)
    w.run_until(D0 + 130.0)
    w.set(HOLD, "held")
    w.run_until(D0 + 330.0)
    return dict(w=w, d=d, reason=w.state(REASON), booking=w.state(BOOKING).split(";")[0], pending=w.state(PENDING), ends=len(d.end_presses), status=w.state(STATUS)[:8], refused=[p for p in d.presses[n0:] if p[1] != "PASSED"])


for user in (None, OWNER):
    r = refused_second_press(user)
    check(f"[RSF7-1, a SECOND press of the start button {'by another automation' if user is None else 'by the owner (his user id)'} while ECCO's own run is going on] the dongle refuses it ({len(r['refused'])} refused) and it is NOT written as foreign: the booking stays STARTED, no note, no notice",
          len(r["refused"]) == 1 and r["booking"] == "STARTED" and r["reason"] not in (FOREIGN_E2E, NOTE_E2E) and UNPROVEN not in r["w"].notifications, f"{r['refused']} {r['booking']} {r['reason']} {list(r['w'].notifications)}")
    check(f"[the same] ECCO's own run is not disturbed: the hold at +130 s still decides a stop (pending), and no End is pressed only because the dongle's status reads REJECTED, not because of a note", r["pending"] == "on" and r["ends"] == 0 and r["status"] == "REJECTED", f"{r['pending']} {r['ends']} {r['status']}")


# ===========================================================================================================================
print("[5] the Off answer never says the plain OK while a run is going on that ECCO has not proved to be its own (RSF7-3)")
ANSWER_WORDS = ("END FREE POWER - RESTORE NOW", "will not end it")


def off_unit(status, lease, note="", op="off", pk=None, booking_text=None):
    w, ha, d = uworld(status=status, origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    if note:
        w.set(REASON, note)
    if booking_text is not None:
        w.set(BOOKING, booking_text)
    if lease == "on":
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        w.set(ENDS_AT, S.local_str(B + 3600))
        w.set(ACTIVE, "on")
    elif lease in ("unavailable", "unknown"):
        w.set(ACTIVE, lease)
    w.set(OPFLAG, op)
    run(w, 5)
    return off(ha, w), w, d


def is_checking(ans):
    return ans.startswith("CHECKING") and "ENDING" not in ans and all(x in ans for x in ANSWER_WORDS) and len(ans) <= 255


for status, lease, note, op, why in (
        ("BOOKED", "on", FOREIGN, "off", "BOOKED with the FOREIGN note (a press that was not ECCO's own, or whose identity write failed), the lease reads on"),
        ("BOOKED", "on", "", "off", "BOOKED, no note, the lease reads on (a run that began outside ECCO's start)"),
        ("CANCELLED", "on", "", "off", "CANCELLED, the lease reads on (a run is going on although the booking was cancelled)"),
        ("JUDGED", "on", "", "off", "JUDGED, the lease reads on (an owner's own run after the verdict)"),
        ("STARTED", "on", NOTE, "off", "STARTED with the ENDED note, the lease reads on (a second run after ECCO's own run ended)"),
        ("STARTED", "on", FOREIGN, "off", "STARTED with the FOREIGN note, the lease reads on"),
        ("STARTED", "unavailable", NOTE, "off", "STARTED with the ENDED note, the lease cannot be read"),
        ("BOOKED", "off", FOREIGN, "on", "BOOKED with the FOREIGN note, the lease flag not on yet but the dongle's operation flag is on (a start of that press is under way)")):
    ans, w, d = off_unit(status, lease, note, op)
    check(f"[Off, {why}] the answer is CHECKING, says that ECCO will not end it and names END FREE POWER - RESTORE NOW (at most 255 characters)", is_checking(ans), ans)
for status, lease, note, op, want, why in (
        ("BOOKED", "off", "", "off", "OK - the Free Power permission is OFF", "BOOKED, the lease reads off (nothing is going on): the plain OK (control)"),
        ("BOOKED", "off", FOREIGN, "off", "OK - the Free Power permission is OFF", "BOOKED with the FOREIGN note, the lease reads off and the dongle is idle (the foreign press was refused): the plain OK"),
        ("CANCELLED", "off", "", "off", "OK - the Free Power permission is OFF", "CANCELLED, the lease reads off: the plain OK"),
        ("JUDGED", "off", "", "off", "OK - the Free Power permission is OFF", "JUDGED, the lease reads off: the plain OK"),
        ("STARTED", "off", NOTE, "off", "OK - the Free Power permission is OFF", "STARTED with the ENDED note, the lease reads off (ECCO's run is over): the plain OK"),
        ("STARTED", "on", "", "off", "ENDING", "STARTED, no note, the lease reads on (ECCO's own run, proven): ENDING (control)"),
        ("STARTED", "on", f"ENDED;{int(B) + 86400}", "off", "ENDING", "STARTED with an ENDED note of ANOTHER booking, the lease reads on: ENDING (control)"),
        ("STARTING", "on", "", "off", "CHECKING", "STARTING, the lease reads on (control: the older rule)")):
    ans, w, d = off_unit(status, lease, note, op)
    check(f"[Off, {why}] the answer starts with {want!r}", ans.startswith(want), ans)
ans, w, d = off_unit("JUDGED", "on", booking_text="")
check("[Off, no booking record at all, the lease reads on] the answer is CHECKING too (a run that ECCO has not proved to be its own)", is_checking(ans), ans)


def helper_failed_world(pk=None):
    """RSF7-3 chain, real packages: the write of the start script's press identity fails, so its own press cannot be told from a foreign press (FOREIGN note, BOOKED); its own run starts all the same."""
    w, ha, d = eworld(6.0, pkgs=pk)

    def set_value(entity, data):
        if entity == HELPER and str(data.get("value", "")) != "":
            raise S.ServiceError("the helper cannot be written")
        w.set(entity, str(data["value"]))
    w.service_handlers["input_text.set_value"] = set_value
    P0 = to_press(w, d)
    return w, ha, d, P0


def helper_failed_off(dt, pk=None):
    """The owner taps Off `dt` s after the start script's press (one world per tap time: an Off disarms an automatic booking, so each tap sees the booking as the press left it)."""
    w, ha, d, P0 = helper_failed_world(pk)
    w.run_until(P0 + dt)
    before = (w.state(BOOKING).split(";")[0], w.state(REASON), w.state(ACTIVE), w.state(OPFLAG))
    return w, d, before, off(ha, w)


for dt in (1.5, 30.0, 150.0):
    w, d, before, ans = helper_failed_off(dt)
    check(f"(setup, +{dt:g} s) the helper write failed: the booking says BOOKED with the FOREIGN note and ECCO's own run is {'being started (the operation flag of the dongle is on)' if dt < 5 else 'going on'}",
          before[0] == "BOOKED" and before[1] == FOREIGN_E2E and ((before[3] == "on") if dt < 5 else (before[2] == "on")), str(before))
    check(f"[RSF7-3, the helper write failed, the owner taps Off at +{dt:g} s while ECCO's own run is not proved to be its own] the answer is CHECKING, ECCO will not end it, END FREE POWER - RESTORE NOW is named (at most 255 characters)", is_checking(ans), ans)
w.run_until(D0 + 600.0)
check("[RSF7-3, the same, tapped at +150 s] ECCO ended nothing: no End press, the run is still going on (the answer told the truth)", len(d.end_presses) == 0 and w.state(ACTIVE) == "on", f"{len(d.end_presses)} {w.state(ACTIVE)}")


# ===========================================================================================================================
print("[6] the words (F-1, F-2, F-3, F-4): SAFETY.md, the guard header, the permission comment and contract 7.1 say what is built; the shared context id of one run is a stated and pinned residual")
SAFETY = " ".join((T.ROOT / "SAFETY.md").read_text(encoding="utf-8").split())
CONTRACT = " ".join((T.ROOT / "docs" / "intelligence" / "INTELLIGENCE_FOUNDATION_CONTRACT.md").read_text(encoding="utf-8").split())
GUARD_HDR = " ".join(line.lstrip("#").strip() for line in GUARD_TEXT.splitlines() if line.startswith("#"))
check("[F-1] SAFETY.md, the guard header and the contract say: one booking is one run; once the lease flag has read off after ECCO's own run no later run belongs to it; no End for a later start with or without a user id; a refused second press during ECCO's own run is not foreign",
      "One booking is one run: once the dongle's lease flag has read off after ECCO's own run" in SAFETY and "no later run belongs to that booking, so ECCO presses no End for a later start" in SAFETY
      and "a second press while ECCO's own run is still going on is refused by the dongle and is not counted as a foreign start" in SAFETY
      and "ONE BOOKING, ONE RUN (round 12, decision F-1" in GUARD_HDR and "NO later lease belongs to that booking" in GUARD_HDR and "ENDED;<booked start>" in GUARD_HDR and "the guard presses End for nothing in it, with or without a user id" in GUARD_HDR
      and "A press made while the flag reads ON (a second press during ECCO's own run, which the dongle refuses) is NOT written as foreign" in GUARD_HDR
      and "Round 12 (27 Dec 2026 afternoon" in CONTRACT and "RSF7-1 to RSF7-6" in CONTRACT and "one booking, one run" in CONTRACT and "no later lease belongs to that booking" in CONTRACT, "")
check("[F-2] SAFETY.md says that the answer to Off is CHECKING, never ENDING and never the plain OK, names End Free Power - Restore Now and, for a run ECCO has not proved to be its own and will not end, says that ECCO will not end it; the permission comment and the contract say the same",
      "the answer says CHECKING, never ENDING and never the plain OK, and names End Free Power - Restore Now; for a run that began with a press that was not ECCO's own start script's" in SAFETY and "it also says that ECCO will not end it" in SAFETY and "when the write of ECCO's press identity failed so that ECCO's own press looks foreign" in SAFETY
      and "RSF7-3 (round 12, decision F-2): the plain OK never stands while a run is going on that ECCO has not proved to be its own" in PERM_TEXT and "the answer to Off never says the plain OK while a run is going on that ECCO has not proved to be its own" in CONTRACT, "")
check("[F-3] the guard header, SAFETY.md and the contract say that an automation or script run and the script it calls share ONE context id and that a start button press made in the same run looks like ECCO's own (a stated residual); the untrue sentences are gone",
      "THE SAME CONTEXT ID IS SHARED INSIDE ONE RUN" in GUARD_HDR and "share ONE context id" in GUARD_HDR and "STATED RESIDUAL" in GUARD_HDR and "this can only happen if the script itself is changed" not in GUARD_HDR
      and "shares one context id with the script" in SAFETY and "so that press looks like ECCO's own while the script runs" in SAFETY and "with the one stated exception below" in SAFETY
      and "share ONE context id (lab fact CID1)" in CONTRACT and "looks like ECCO's own" in CONTRACT and "every other press carries another one" not in CONTRACT, "")
check("[F-4] the CHECKING answer and the LEFT ALONE text say that the start script's own result does NOT CONFIRM that its press started the run (the words of the notice), and no longer claim that the script says the press did not start it",
      "the start script's own result does not confirm that ECCO's press started it. ECCO leaves this run alone and will not end it" in PERM_TEXT and "the start script's own result says its press did not start it" not in PERM_TEXT
      and "LEFT ALONE - the result of the start script does not confirm that its press started this run, so ECCO presses nothing for it" in GUARD_TEXT and "LEFT ALONE - the result of the start script says that its press did not start this run" not in GUARD_TEXT
      and "then does not confirm that its press started it" in SAFETY and "then says that its press did not start it" not in SAFETY, "")
check("[RSF8-1] the guard header, SAFETY.md and the contract say that a press of the start button later than ECCO's own STARTED mark, with a dongle run that began with it, is a later run (a press that Home Assistant saw while it was starting), and name the stated cost of a refused press followed by a link drop",
      "Round 13 (RSF8-1" in GUARD_HDR and "LATER than the booking record's own last change" in GUARD_HDR and "STATED COST: a refused second press followed by a short link drop" in GUARD_HDR
      and "A press that Home Assistant sees while it is still starting" in SAFETY and "later than the moment it marked ECCO's own run" in SAFETY and "ECCO can take it for a later run and leave its own run alone" in SAFETY
      and "Round 13 (27 Dec 2026 evening" in CONTRACT and "RSF8-1" in CONTRACT and "later than the booking record's own last change" in CONTRACT and "Stated cost: a refused second press followed by a short link drop" in CONTRACT, "")
_unreadable_len = len(off_unit("BOOKED", "unavailable", "", "off")[0])
check("[RSF8-2] SAFETY.md, the permission comment and the contract say that the Off answer is CHECKING, never the plain OK, while ECCO cannot read the lease flag and has not proved a run of its own; the length in the contract is the real one",
      "If you tap Off while ECCO cannot read just now whether a run is going on" in SAFETY and "the answer also says CHECKING and never the plain OK" in SAFETY and "the plain OK stays only while the dongle's flag reads off and no start of a press that was not ECCO's own is under way" in SAFETY
      and "RSF8-2 (round 13): a lease flag that reads neither on nor off" in PERM_TEXT and "promises nothing and gets the plain OK" not in PERM_TEXT
      and "(b) RSF8-2, and round 12 (b) stated in full" in CONTRACT and "ECCO cannot read just now whether a run is going on" in CONTRACT and f"({_unreadable_len} characters, limit 255)" in CONTRACT, f"{_unreadable_len}")


def shared_id_world(pk=None):
    """F-3, the stated residual: a press of the start button that carries the id the start script wrote into its helper (a house automation that calls the script presses the button in that same run: the id is shared)
    is taken for ECCO's own press: the booking moves from BOOKED to STARTING and no note is written. The simulator cannot tell who made it: that is the residual."""
    w, ha, d = uworld(status="BOOKED", origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    own_press(w)
    run(w, 5)
    return w


w = shared_id_world()
check("[RSF7-4, F-3, STATED RESIDUAL, pinned] a press that carries the context id the start script wrote into its helper (made by anything inside that one run) is taken for ECCO's own: BOOKED moves to STARTING and no note is written",
      w.state(BOOKING).startswith("STARTING;") and w.state(REASON) == "", f"{w.state(BOOKING)} {w.state(REASON)}")


# ===========================================================================================================================
print("[7] RSF8-1 (round 13): ECCO's run ends and a new press is seen by Home Assistant while it is starting, before the automations are attached: no note could be written, the booking still says STARTED, the new run is not ECCO's")


def boot_case(first_end_at, user=None, hold=False, off_at=None, pkgs=None, window=200.0):
    """RSF8-1 chain, real packages: ECCO's own run is STARTED and going on until D0 + `first_end_at`; Home Assistant goes down, ECCO's run ends 3 s later (restored), the owner (`user` set) or another automation (`user`
    None) presses the dongle's start button 15 s after that (the state change of the button is seen by Home Assistant, its automations are not running yet: no FOREIGN note, no ENDED note), the dongle starts a second run, and
    Home Assistant's automations start 40 s later with the lease flag reading on. A hold is set 20 s after their start (`hold`); `off_at`: the owner taps Off that many seconds after their start (its answer is returned)."""
    pk = pkgs or ALL_PKGS
    w, ha, d = eworld(6.0, pkgs=pk)
    to_press(w, d)
    w.run_until(D0 + first_end_at)
    mid = w.state(BOOKING).split(";")[0]
    d.bus_busy = lambda t: False
    w.at(w.t + 3.0, d._end)
    ha.stop()
    owner_start(w, d, w.t + 15.0, bound=1, user=user)
    w.run_until(w.t + 40.0)
    before = dict(lease=w.state(ACTIVE), note=w.state(REASON), booking=w.state(BOOKING).split(";")[0], starts=d.successes)
    T.kill(w, "sensor.ecco_auto_boot_probe", "unavailable")
    w.set("sensor.ecco_auto_boot_probe", "up")
    ha2 = S.HA(w, [T.sim_copy(p) for p in pk] + [copy.deepcopy(T.STUB_ALERT)])
    ha2.start()
    T0 = w.t
    answer = ""
    if off_at is not None:
        w.run_until(T0 + off_at)
        answer = off(ha2, w)
    else:
        w.run_until(T0 + 20.0)
        if hold:
            w.set(HOLD, "held")
    w.run_until(T0 + window)
    return dict(w=w, d=d, mid=mid, before=before, ends=len(d.end_presses), lease=w.state(ACTIVE), reason=w.state(REASON), booking=w.state(BOOKING).split(";")[0], answer=answer)


for end_at, user, hold in ((480.0, None, False), (480.0, OWNER, False), (100.0, None, True), (100.0, OWNER, True)):
    r = boot_case(end_at, user, hold)
    who = "his user id" if user else "no user id (another automation)"
    tag = f"[RSF8-1, ECCO's run STARTED, it ends {end_at:g} s after the booked start while Home Assistant restarts, a press by {'a person with ' if user else ''}{who} that Home Assistant sees before its automations are attached{', a hold is set 20 s after their start' if hold else ', nobody touches anything'}]"
    check(f"{tag} (setup) the booking still says STARTED, no note exists, the dongle started a second run (the lease flag reads on when the automations start)", r["mid"] == "STARTED" and r["before"]["booking"] == "STARTED" and r["before"]["note"] == "" and r["before"]["lease"] == "on" and r["before"]["starts"] == 2, str(r["before"]))
    check(f"{tag} the guard presses NO End for the second run (the end time of the lease does not match the booking{', a hold is set' if hold else ''}): the press came after ECCO's run was marked and the lease began with it, and the guard writes the note FOREIGN for it at the Home Assistant start", r["ends"] == 0 and r["lease"] == "on" and r["reason"] == FOREIGN_E2E, f"{r['ends']} {r['lease']} {r['reason']} {r['booking']}")
for end_at, user in ((100.0, None), (480.0, OWNER)):
    r = boot_case(end_at, user, off_at=30.0)
    check(f"[RSF8-1, the same chain (ECCO's run ended {end_at:g} s after the booked start, {'a press by the owner' if user else 'a press by another automation'}), the owner taps Off 30 s after the automations start] the answer is CHECKING, not ENDING (ECCO ends nothing of that run), and no End is pressed", is_checking(r["answer"]) and r["ends"] == 0, f"{r['answer'][:90]} {r['ends']}")


def later_world(order, user=None, pk=None, start=False):
    """RSF8-1 unit world: the booking says STARTED (written at about 10:03, long before 10:30), the lease flag reads off. `order`: 'new' = Home Assistant's automations are not attached (it is starting) while the start button is
    pressed (a state change that Home Assistant sees) and the lease flag turns on with it, then they start (the clearing automation fires at their start); 'link' = the automations are attached but the lease flag cannot be read
    when the press is made (a link blip), so no note is written at the press, and then the flag reads on; 'refused' = ECCO's own run is going (the lease flag on) and five seconds later a second press (the dongle refuses it);
    'own' = the start button's time is from BEFORE the booking was marked STARTED (ECCO's own press) and the lease turns on after; 'unread' = the start button cannot be read; 'blip' = like 'refused', then a short link drop (the
    lease flag reads unavailable and then on again, after the press): the stated cost. `start`: a Home Assistant start fires the clearing automation at the end (for the orders that did not restart already)."""
    guard, perm = (pk[5] if pk else None), (pk[2] if pk else None)
    w, ha, d = uworld(status="STARTED", origin="auto", t_after=1.0, guard=guard, perm_pkg=perm)
    bts = [h[0] for h in w.history if h[1] == BOOKING][-1]
    ctx = {"user_id": user, "id": T.new_ctx_id("other")}
    if order == "new":
        ha.stop()
        press_with(w, ctx)
        run(w, 2)
        lease_on(w)
        ha = S.HA(w, [T.sim_copy(p) for p in (perm or PERM, EVID, SESS_QUIET, guard or GUARD)])
        ha.start()
        run(w, 5)
    elif order == "link":
        w.set(ACTIVE, "unavailable")
        run(w, 2)
        press_with(w, ctx)
        run(w, 2)
        lease_on(w)
    elif order in ("refused", "blip"):
        lease_on(w)
        run(w, 5)
        press_with(w, ctx)
        run(w, 2)
        if order == "blip":
            w.set(ACTIVE, "unavailable")
            run(w, 3)
            w.set(ACTIVE, "on")
            run(w, 5)
    elif order == "own":
        press_with(w, ctx, value=S.local_str(bts - 20.0))
        run(w, 2)
        lease_on(w)
    elif order == "unread":
        w.set(STARTBTN, "unavailable")
        run(w, 2)
        lease_on(w)
    if start and order != "new":
        fire_clear(ha, w, "start")
    return w, ha, d


def later_hold(order, user=None, pk=None):
    w, ha, d = later_world(order, user, pk)
    w.set(HOLD, "held")
    run(w, 130)
    return w, d


LATER = (("new", None, 0, "a new press (no user id) after ECCO's run was marked and the lease flag turned on with it: a later run"),
         ("new", OWNER, 0, "a new press by the owner (his user id) with the same order"),
         ("link", None, 0, "a press while the lease flag could not be read (a link blip, so no note could be written at the press) and the flag then reads on: a later run"),
         ("refused", None, 1, "a second press 5 s AFTER the lease flag turned on (the dongle refuses it): ECCO's own run, the guard ends it for the hold (control)"),
         ("refused", OWNER, 1, "the same by the owner (control)"),
         ("own", None, 1, "the start button's time is from before the STARTED mark (ECCO's own press) and the lease turned on after it: ECCO's own run (control)"),
         ("unread", None, 1, "the start button cannot be read: nothing proves a later run, the guard acts as before (control)"),
         ("blip", None, 0, "STATED COST: a second press, then a short link drop (the lease flag reads unavailable and then on again after the press): looks like a later run, ECCO leaves its own run alone (the dongle's status would read REJECTED and the guard would press nothing anyway)"))
for order, user, want_ends, why in LATER:
    w, d = later_hold(order, user)
    check(f"[RSF8-1 unit, booking STARTED, {why}, then a hold] End is pressed {want_ends} time(s)", d.presses == want_ends, f"{d.presses}")
for order in ("new", "link"):
    w, d = later_hold(order, None)
    check(f"[RSF8-1 unit, a later run (order {order!r}), a hold stands for 130 s] the owner is told ONCE that ECCO leaves it alone, in the words of a press that was not ECCO's own start script's (the guard's note FOREIGN stands by then), and the notice names the End button",
          UNPROVEN in w.notifications and "leaves alone" in w.notifications[UNPROVEN]["title"] and "not ECCO's own" in notice_text(w) and "END FREE POWER - RESTORE NOW" in notice_text(w)
          and len([x for x in w.notification_log if x[1] == "create" and x[2] == UNPROVEN]) == 1, f"{list(w.notifications)} {notice_text(w)[:60]}")
w, d = later_hold("refused", None)
check("[RSF8-1 unit CONTROL, ECCO's own run with a refused second press] no notice of a run left alone", UNPROVEN not in w.notifications, str(list(w.notifications)))
for order, user, want in (("new", None, FOREIGN), ("new", OWNER, FOREIGN), ("blip", None, FOREIGN), ("refused", None, ""), ("refused", OWNER, ""), ("own", None, ""), ("unread", None, "")):
    w, ha, d = later_world(order, user, start=True)
    check(f"[RSF8-1 unit, order {order!r}{', by the owner' if user else ''}, a Home Assistant start (the clearing automation fires)] the guard's note reads {want!r} (a press that came after ECCO's run was marked, with a lease that began with it, is noted at the start; ECCO's own run is not)", w.state(REASON) == want, w.state(REASON))
for order, want in (("link", FOREIGN), ("blip", FOREIGN), ("refused", ""), ("own", ""), ("unread", "")):
    w, ha, d = later_world(order, None)
    run(w, 70)
    check(f"[RSF8-1 unit, order {order!r}, the guard's minute tick (no hold, no Off)] the guard writes the note {want!r}" + (" for a later run (the backstop: no automation could note the press when it was made)" if want else " (ECCO's own run: nothing is written)"), w.state(REASON) == want, w.state(REASON))
for order, user, want in (("new", None, "CHECKING"), ("new", OWNER, "CHECKING"), ("link", None, "CHECKING"), ("refused", None, "ENDING"), ("own", None, "ENDING"), ("unread", None, "ENDING"), ("blip", None, "CHECKING")):
    w, ha, d = later_world(order, user)
    if order in ("link", "blip"):
        run(w, 70)                                            # the guard's next minute tick writes the note
    ans = off(ha, w)
    check(f"[RSF8-1 unit, the owner taps Off, booking STARTED, order {order!r}{', by the owner' if user else ''}] the answer is {want}" + (" and says that ECCO will not end it and names END FREE POWER - RESTORE NOW" if want == "CHECKING" else " (ECCO's own run: nothing shows a later run)"),
          is_checking(ans) if want == "CHECKING" else ans.startswith("ENDING"), ans)


# ===========================================================================================================================
print("[8] RSF8-2 (round 13): the Off answer never says the plain OK while the dongle's lease flag cannot be read and ECCO has not proved that a run of its own is going on")
ANSWER_UNREADABLE = ("cannot read just now whether a run is going on", "will not end it", "END FREE POWER - RESTORE NOW")


def is_unreadable_checking(ans):
    return ans.startswith("CHECKING") and "ENDING" not in ans and all(x in ans for x in ANSWER_UNREADABLE) and len(ans) <= 255 and "OK - the Free Power" not in ans


for status, lease, note, op, why in (
        ("BOOKED", "unavailable", FOREIGN, "off", "BOOKED with the FOREIGN note (the write of the press identity failed), the lease flag reads unavailable (a link blip)"),
        ("BOOKED", "unknown", FOREIGN, "off", "BOOKED with the FOREIGN note, the lease flag reads unknown"),
        ("BOOKED", "unavailable", "", "off", "BOOKED without a note, the lease flag reads unavailable"),
        ("BOOKED", "unknown", "", "off", "BOOKED without a note, the lease flag reads unknown"),
        ("CANCELLED", "unavailable", "", "off", "CANCELLED, the lease flag reads unavailable"),
        ("CANCELLED", "unknown", "", "off", "CANCELLED, the lease flag reads unknown"),
        ("JUDGED", "unavailable", "", "off", "JUDGED, the lease flag reads unavailable"),
        ("STARTED", "unavailable", NOTE, "off", "STARTED with the ENDED note (over), the lease flag reads unavailable"),
        ("STARTED", "unknown", FOREIGN, "off", "STARTED with the FOREIGN note (over), the lease flag reads unknown"),
        ("BOOKED", "unavailable", FOREIGN, "on", "BOOKED with the FOREIGN note, the lease flag reads unavailable and the dongle's operation flag is on")):
    ans, w, d = off_unit(status, lease, note, op)
    check(f"[Off, {why}] the answer is CHECKING, says that ECCO cannot read just now whether a run is going on and will not end it, names END FREE POWER - RESTORE NOW, never the plain OK, at most 255 characters", is_unreadable_checking(ans), ans)
ans, w, d = off_unit("JUDGED", "unavailable", booking_text="")
check("[Off, no booking record at all, the lease flag reads unavailable] the answer is CHECKING, not the plain OK", is_unreadable_checking(ans), ans)
for status, lease, note, want, why in (
        ("STARTED", "unavailable", "", "ENDING", "STARTED, no note, the lease flag reads unavailable (ECCO's own run, proved; the guard presses End as soon as the flag reads again): ENDING (control)"),
        ("STARTED", "unknown", "", "ENDING", "STARTED, no note, the lease flag reads unknown: ENDING (control)"),
        ("BOOKED", "off", "", "OK - the Free Power permission is OFF", "BOOKED, the lease flag reads off: the plain OK (control)"),
        ("STARTED", "off", NOTE, "OK - the Free Power permission is OFF", "STARTED with the ENDED note, the lease flag reads off: the plain OK (control)")):
    ans, w, d = off_unit(status, lease, note, "off")
    check(f"[Off, {why}] the answer starts with {want!r}", ans.startswith(want), ans)
for lease in ("on", "off"):
    ans, w, d = off_unit("BOOKED", lease, FOREIGN, "on")
    check(f"[Off, BOOKED with the FOREIGN note, the lease flag reads {lease} and a start is under way] the readable words stay (a run is going on, or a start is under way), no word of an unreadable flag", is_checking(ans) and "cannot read" not in ans and "going on, or a start is under way" in ans, ans)


def helper_failed_blip_off(dt=100.0, pk=None):
    """RSF8-2 chain, real packages: the write of the press identity fails (BOOKED with the FOREIGN note), ECCO's own run is going on at P0 + `dt`, a short link drop makes the lease flag unavailable, the owner taps Off."""
    w, ha, d, P0 = helper_failed_world(pk)
    w.run_until(P0 + dt)
    d.set_offline(w.t + 1.0, w.t + 25.0)
    w.run_until(w.t + 8.0)
    before = (w.state(BOOKING).split(";")[0], w.state(REASON), w.state(ACTIVE), d.active)
    return w, d, before, off(ha, w), P0


w, d, before, ans, P0 = helper_failed_blip_off()
check("(setup, RSF8-2) the helper write failed (BOOKED with the FOREIGN note), ECCO's own run is active on the dongle and the lease flag reads unavailable (a link blip)", before[0] == "BOOKED" and before[1] == FOREIGN_E2E and before[2] == "unavailable" and before[3] is True, str(before))
check("[RSF8-2, the helper write failed, a short link blip, the owner taps Off while ECCO's own run is going on and not proved] the answer is CHECKING, says that ECCO cannot read just now whether a run is going on and will not end it, names END FREE POWER - RESTORE NOW (never the plain OK)", is_unreadable_checking(ans), ans)
w.run_until(P0 + 700.0)
check("[RSF8-2, the same] ECCO ended nothing: no End press, the run is still going on after the link returned (the answer told the truth)", len(d.end_presses) == 0 and w.state(ACTIVE) == "on", f"{len(d.end_presses)} {w.state(ACTIVE)}")


# ===========================================================================================================================
print("[M] mutation: each new rule is needed")


def case_end_note(pk, bad):
    w, _ = ended_write("STARTED", "lease_off", "on", pk=pk)
    if w.state(REASON) != NOTE:
        bad.append("the note ENDED is not written when the lease reads off after STARTED")
    w, _ = ended_write("STARTED", "start", "off", pk=pk)
    if w.state(REASON) != NOTE:
        bad.append("the note ENDED is not written at a Home Assistant start with the lease off")
    w, before = ended_write("STARTED", "unavail_off", "unavailable", pk=pk)
    if w.state(REASON) != NOTE:
        bad.append("the note ENDED is not written when the flag turns off after an unreadable start")


def case_end_note_only(pk, bad):
    for status, how, lease in (("STARTED", "start", "on"), ("STARTED", "start", "unavailable"), ("JUDGED", "lease_off", "on"), ("BOOKED", "lease_off", "on"), ("JUDGED", "start", "off"), ("CANCELLED", "start", "off")):
        w, _ = ended_write(status, how, lease, pk=pk)
        if w.state(REASON) != "":
            bad.append(f"the note ENDED is written wrongly ({status}, {how}, lease {lease})")


def case_keep(pk, bad):
    for status, note, want in (("STARTED", NOTE, NOTE), ("STARTED", FOREIGN, FOREIGN), ("STARTED", f"ENDED;{int(B) + 86400}", ""), ("JUDGED", NOTE, ""), ("CANCELLED", NOTE, ""), ("STARTED", "the price is no longer free", "")):
        got = preserved(status, note, pk=pk)
        if got != want:
            bad.append(f"the note {note[:20]!r} of a {status} booking is {'wiped' if want else 'kept'} wrongly at a Home Assistant start")


def case_press_note(pk, bad):
    for lease, user, own, want in (("off", None, False, FOREIGN), ("off", OWNER, False, FOREIGN), ("on", None, False, ""), ("on", OWNER, False, ""), ("unavailable", None, False, ""), ("off", None, True, "")):
        w = started_press(lease, user, own, pk=pk)
        if w.state(REASON) != want:
            bad.append(f"the press note for a STARTED booking is wrong (lease {lease}, user {user}, own {own})")


def case_mine(pk, bad):
    for note, want_ends in (("", 1), (NOTE, 0), (FOREIGN, 0), (f"ENDED;{int(B) + 86400}", 1)):
        w, d = hold_world(note, pk=pk)
        if d.presses != want_ends:
            bad.append(f"the guard presses End {d.presses} time(s) for a STARTED booking with the note {note[:12]!r}")


def case_notice(pk, bad):
    w, d = hold_world(NOTE, pk=pk)
    if UNPROVEN not in w.notifications or "leaves alone" not in w.notifications[UNPROVEN]["title"] or "had already ended" not in notice_text(w):
        bad.append("the notice of a second run after ECCO's run ended is missing or has the wrong words")
    w, d = hold_world(FOREIGN, pk=pk)
    if UNPROVEN not in w.notifications or "not ECCO's own" not in notice_text(w):
        bad.append("the notice of a foreign second run is missing or has the wrong words")
    w, d = hold_world("", pk=pk)
    if UNPROVEN in w.notifications:
        bad.append("a notice is shown for ECCO's own run")


def case_stop(pk, bad):
    r = stop_case(20.0, None, False, pkgs=pk)
    if r["ends"] != 0 or r["reason"] != f"FOREIGN;{int(D0)}":
        bad.append("RSF7-2 the second run after a stop that did not restore is ended, or the press is not written down")


def case_stop_person(pk, bad):
    r = stop_case(3.0, OWNER, False, pkgs=pk)
    if r["ends"] != 0 or r["reason"] != f"FOREIGN;{int(D0)}":
        bad.append("RSF7-2 the second run of a person after a stop that did not restore is ended")


def case_stop_unseen(pk, bad):
    r = stop_case(20.0, None, True, pkgs=pk)
    if r["ends"] != 0 or r["reason"] != f"ENDED;{int(D0)}":
        bad.append("RSF7-2 the second run that Home Assistant did not see is ended, or the note ENDED is missing")


def case_restart(pk, bad):
    r = restart_case(240.0, OWNER, False, False, pkgs=pk)
    if r["ends"] != 0 or r["reason"] != f"FOREIGN;{int(D0)}":
        bad.append("RSF7-1 the owner's run after a restart is ended, or the press is not written down")


def case_restart_unseen(pk, bad):
    r = restart_case(240.0, OWNER, True, False, pkgs=pk)
    if r["ends"] != 0 or r["reason"] != f"ENDED;{int(D0)}":
        bad.append("RSF7-1 a run that Home Assistant did not see, after a restart, is ended, or the note ENDED is missing at the start")


def case_restart_link(pk, bad):
    r = restart_case(240.0, OWNER, True, True, pkgs=pk)
    if r["ends"] != 0 or r["reason"] != f"ENDED;{int(D0)}":
        bad.append("RSF7-1 after a restart with the dongle link returning later, the run ending is not noted")


def case_refused(pk, bad):
    r = refused_second_press(OWNER, pkgs=pk)
    if r["booking"] != "STARTED" or r["pending"] != "on" or UNPROVEN in r["w"].notifications or r["reason"].startswith("FOREIGN"):
        bad.append("RSF7-1 a refused second press during ECCO's own run counts as foreign and disturbs it")


def case_off_answers(pk, bad):
    for status, lease, note, op in (("BOOKED", "on", FOREIGN, "off"), ("BOOKED", "on", "", "off"), ("CANCELLED", "on", "", "off"), ("JUDGED", "on", "", "off"), ("STARTED", "on", NOTE, "off"), ("STARTED", "on", FOREIGN, "off"),
                                    ("STARTED", "unavailable", NOTE, "off"), ("BOOKED", "off", FOREIGN, "on")):
        ans, w, d = off_unit(status, lease, note, op, pk=pk)
        if not is_checking(ans):
            bad.append(f"RSF7-3 the Off answer is not CHECKING ({status}, lease {lease}, note {note[:8]!r}, op {op}): {ans[:40]}")
    for status, lease, note, want in (("BOOKED", "off", "", "OK"), ("BOOKED", "off", FOREIGN, "OK"), ("JUDGED", "off", "", "OK"), ("STARTED", "off", NOTE, "OK"), ("STARTED", "on", "", "ENDING"), ("STARTED", "on", f"ENDED;{int(B) + 86400}", "ENDING")):
        ans, w, d = off_unit(status, lease, note, "off", pk=pk)
        if not ans.startswith(want):
            bad.append(f"RSF7-3 the Off answer of a run that is ECCO's or over changed ({status}, lease {lease}, note {note[:8]!r}): {ans[:40]}")


def run_over_text(guard):
    """The template of the variable run_over in the first variables step of the guard automation."""
    a = [x for x in guard["automation"] if x["id"] == "ecco_lease_guard_auto_free_power"][0]
    return next(act["variables"]["run_over"] for act in a["actions"] if isinstance(act, dict) and "variables" in act and "run_over" in act["variables"])


def case_later(pk, bad):
    # STRUCTURAL PIN (the simulator gives the same result with or without it once the note is written in the same run; in Home Assistant the variables of the first step are rendered once, so the run that first sees a later
    # run would still decide with the old run_over): the variable run_over reads later_run itself, not only the notes. Found by the mutant 'run_over without later_run', which survived the behaviour cases in the simulator.
    if "later_run" not in run_over_text(pk[5]):
        bad.append("RSF8-1 the variable run_over does not read later_run (the first run that sees a later run would still end it)")
    for order, user, want in (("new", None, 0), ("new", OWNER, 0), ("link", None, 0), ("refused", None, 1), ("own", None, 1), ("unread", None, 1)):
        w, d = later_hold(order, user, pk=pk)
        if d.presses != want:
            bad.append(f"RSF8-1 the guard presses End {d.presses} time(s) with the order {order!r} (user {user is not None}), wanted {want}")


def case_later_notice(pk, bad):
    for order in ("new", "link"):
        w, d = later_hold(order, None, pk=pk)
        if UNPROVEN not in w.notifications or "not ECCO's own" not in notice_text(w):
            bad.append(f"RSF8-1 the notice of a later run (order {order!r}) is missing or has the wrong words")
    w, d = later_hold("refused", None, pk=pk)
    if UNPROVEN in w.notifications:
        bad.append("RSF8-1 a notice is shown for ECCO's own run with a refused second press")


def case_boot(pk, bad):
    r = boot_case(480.0, OWNER, False, pkgs=pk)
    if r["ends"] != 0 or r["reason"] != FOREIGN_E2E:
        bad.append("RSF8-1 the second run after a restart, with no note, is ended, or the note FOREIGN is not written at the start")


def case_later_off(pk, bad):
    for order, user, want in (("new", None, "CHECKING"), ("new", OWNER, "CHECKING"), ("link", None, "CHECKING"), ("refused", None, "ENDING"), ("own", None, "ENDING")):
        w, ha, d = later_world(order, user, pk)
        if order == "link":
            run(w, 70)
        ans = off(ha, w)
        if not (is_checking(ans) if want == "CHECKING" else ans.startswith("ENDING")):
            bad.append(f"RSF8-1 the Off answer is wrong for the order {order!r}: {ans[:40]}")


def case_later_note(pk, bad):
    for order, want in (("link", FOREIGN), ("blip", FOREIGN), ("refused", ""), ("own", ""), ("unread", "")):
        w, ha, d = later_world(order, None, pk)
        run(w, 70)
        if w.state(REASON) != want:
            bad.append(f"RSF8-1 the guard's minute tick writes the wrong note for the order {order!r}: {w.state(REASON)!r}, wanted {want!r}")


def case_later_start(pk, bad):
    for order, want in (("new", FOREIGN), ("blip", FOREIGN), ("refused", ""), ("own", ""), ("unread", "")):
        w, ha, d = later_world(order, None, pk, start=True)
        if w.state(REASON) != want:
            bad.append(f"RSF8-1 the clearing automation writes the wrong note at a Home Assistant start for the order {order!r}: {w.state(REASON)!r}, wanted {want!r}")


def case_off_unreadable(pk, bad):
    for status, lease, note, op in (("BOOKED", "unavailable", FOREIGN, "off"), ("BOOKED", "unknown", FOREIGN, "off"), ("BOOKED", "unavailable", "", "off"), ("BOOKED", "unknown", "", "off"), ("CANCELLED", "unknown", "", "off"),
                                    ("JUDGED", "unavailable", "", "off"), ("STARTED", "unavailable", NOTE, "off"), ("STARTED", "unknown", FOREIGN, "off"), ("BOOKED", "unavailable", FOREIGN, "on")):
        ans, w, d = off_unit(status, lease, note, op, pk=pk)
        if not is_unreadable_checking(ans):
            bad.append(f"RSF8-2 the Off answer is not the CHECKING of an unreadable lease flag ({status}, lease {lease}, note {note[:8]!r}, op {op}): {ans[:40]}")
    for lease in ("on", "off"):
        ans, w, d = off_unit("BOOKED", lease, FOREIGN, "on", pk=pk)
        if not (is_checking(ans) and "cannot read" not in ans and "going on, or a start is under way" in ans):
            bad.append(f"RSF8-2 a readable lease flag ({lease}) gets other words than a run going on or a start under way: {ans[:40]}")
    for status, lease, want in (("STARTED", "unavailable", "ENDING"), ("STARTED", "unknown", "ENDING"), ("BOOKED", "off", "OK")):
        ans, w, d = off_unit(status, lease, "", "off", pk=pk)
        if not ans.startswith(want):
            bad.append(f"RSF8-2 the control answer changed ({status}, lease {lease}): {ans[:40]}")


def case_helper_blip(pk, bad):
    w, d, before, ans, P0 = helper_failed_blip_off(pk=pk)
    if not is_unreadable_checking(ans):
        bad.append(f"RSF8-2 the Off answer after a helper write failure and a link blip is not the CHECKING of an unreadable flag: {ans[:40]}")


CASES = {"end_note": case_end_note, "end_note_only": case_end_note_only, "keep": case_keep, "press_note": case_press_note, "mine": case_mine, "notice": case_notice, "stop": case_stop, "stop_person": case_stop_person,
         "stop_unseen": case_stop_unseen, "restart": case_restart, "restart_unseen": case_restart_unseen, "restart_link": case_restart_link, "refused": case_refused, "off_answers": case_off_answers,
         "later": case_later, "later_notice": case_later_notice, "boot": case_boot, "later_off": case_later_off, "later_note": case_later_note, "later_start": case_later_start, "off_unreadable": case_off_unreadable, "helper_blip": case_helper_blip}


def battery(guard=None, perm=None, cases=None) -> list[str]:
    """One compact case per new rule, against mutated packages. Returns the names of the rules that failed."""
    bad: list[str] = []
    pk = [FPS, GATE, perm or PERM, EVID, SESS, guard or GUARD, MSG]
    try:
        for c in (cases or tuple(CASES)):
            CASES[c](pk, bad)
    except Exception as exc:  # noqa: BLE001
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


GM = [
    ("the guard ends a STARTED booking that is over (mine ignores the notes, RSF7-1, RSF7-2)", "startswith('STARTED;') and in_window and not run_over }}", "startswith('STARTED;') and in_window }}", ("mine", "stop", "restart")),
    ("the note ENDED is never read (RSF7-1)", "ended_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power') == 'ENDED;' ~ b_start }}\"", "ended_seen: \"{{ false }}\"", ("mine", "stop_unseen", "restart_unseen", "notice")),
    ("an ENDED note of ANOTHER booking blocks this one (RSF7-1)", "ended_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power') == 'ENDED;' ~ b_start }}\"", "ended_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power').startswith('ENDED;') }}\"", ("mine",)),
    ("the FOREIGN note does not make a STARTED booking over (RSF7-2)", "run_over: \"{{ b_status == 'STARTED' and (ended_seen or foreign_seen or later_run) }}\"", "run_over: \"{{ b_status == 'STARTED' and (ended_seen or later_run) }}\"", ("mine",)),
    ("the notice does not cover a STARTED booking that is over (RSF7-1)", "(b_status == 'BOOKED' and foreign_seen) or run_over) and not mark_any and age >= 60", "(b_status == 'BOOKED' and foreign_seen)) and not mark_any and age >= 60", ("notice",)),
    ("the notice title of a run that is over says cannot prove yet (RSF7-1)", "if (foreign_seen or foreign_now or run_over) else", "if (foreign_seen or foreign_now) else", ("notice",)),
    ("the notice of a run that is over has the words of an unproven run (RSF7-1)", "{%- elif run_over -%}", "{%- elif false -%}", ("notice",)),
    ("a STARTED booking never takes the press note (RSF7-1, RSF7-2)", "and (fb[0] in ['STARTING', 'BOOKED'] or (fb[0] == 'STARTED' and fb_lease_off)) and not fb_ecco", "and fb[0] in ['STARTING', 'BOOKED'] and not fb_ecco", ("press_note", "stop")),
    ("a STARTED booking takes the press note while the lease reads on (a refused second press, RSF7-1)", "or (fb[0] == 'STARTED' and fb_lease_off)) and not fb_ecco", "or fb[0] == 'STARTED') and not fb_ecco", ("press_note", "refused")),
    ("a STARTED booking takes the press note while the lease flag cannot be read (RSF7-1)", "fb_lease_off: \"{{ is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') }}\"", "fb_lease_off: \"{{ not is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') }}\"", ("press_note",)),
    ("the note ENDED is not written when the lease flag turns off (RSF7-2)", "{%- if started and run_end -%}ENDED;", "{%- if started and run_end and trigger.id == 'start' -%}ENDED;", ("end_note", "stop_unseen")),
    ("the note ENDED is not written at a Home Assistant start with the lease off (RSF7-1)", "{%- set run_end = trigger.id == 'lease_off' or (trigger.id == 'start' and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off')) -%}", "{%- set run_end = trigger.id == 'lease_off' -%}", ("end_note", "restart_unseen")),
    ("the note ENDED is written at every Home Assistant start, also with the run going on (RSF7-1)", "{%- set run_end = trigger.id == 'lease_off' or (trigger.id == 'start' and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off')) -%}", "{%- set run_end = trigger.id in ['lease_off', 'start'] -%}", ("end_note_only",)),
    ("the note ENDED is written for any booking status (RSF7-1)", "{%- if started and run_end -%}ENDED;", "{%- if bk | length == 7 and run_end -%}ENDED;", ("end_note_only",)),
    ("the note of a STARTED booking is wiped at a Home Assistant start (RSF7-1)", "{%- elif started and rs in ['ENDED;' ~ (bk[2] | int(0)), 'FOREIGN;' ~ (bk[2] | int(0))] -%}{{ rs }}", "{%- elif false -%}{{ rs }}", ("keep",)),
    ("a note of ANOTHER booking is kept at a Home Assistant start (RSF7-1)", "{%- elif started and rs in ['ENDED;' ~ (bk[2] | int(0)), 'FOREIGN;' ~ (bk[2] | int(0))] -%}{{ rs }}", "{%- elif started and rs.startswith(('ENDED;', 'FOREIGN;')) -%}{{ rs }}", ("keep",)),
    ("the FOREIGN note of a STARTED booking is wiped at a Home Assistant start (RSF7-1)", "{%- elif started and rs in ['ENDED;' ~ (bk[2] | int(0)), 'FOREIGN;' ~ (bk[2] | int(0))] -%}{{ rs }}", "{%- elif started and rs in ['ENDED;' ~ (bk[2] | int(0))] -%}{{ rs }}", ("keep",)),
    ("a press after the STARTED mark with a lease that began with it is not a later run (RSF8-1)", "run_over: \"{{ b_status == 'STARTED' and (ended_seen or foreign_seen or later_run) }}\"", "run_over: \"{{ b_status == 'STARTED' and (ended_seen or foreign_seen) }}\"", ("later", "later_notice", "boot")),
    ("a press from BEFORE the STARTED mark counts as a later run (RSF8-1)", "press_ts > booking_ts + 1 and lease_ts > 0", "press_ts > 0 and lease_ts > 0", ("later",)),
    ("a lease flag that turned on BEFORE the press counts as a later run (RSF8-1)", "and lease_ts > 0 and lease_ts >= press_ts - 1 }}\"", "and lease_ts > 0 }}\"", ("later",)),
    ("the guard writes no note for a later run it finds at a trigger (RSF8-1)", "value_template: \"{{ later_run and not ended_seen and not foreign_seen }}\"", "value_template: \"{{ false }}\"", ("later_note", "later_off")),
    ("the clearing automation writes no note for a later run at a Home Assistant start (RSF8-1)", "{%- elif later -%}FOREIGN;{{ bk[2] | int(0) }}", "{%- elif false -%}FOREIGN;{{ bk[2] | int(0) }}", ("later_start", "later_off", "boot")),
    ("the clearing automation notes a press from BEFORE the STARTED mark at a start (RSF8-1)", "bts > 0 and pts > bts + 1 and lts > 0 and lts >= pts - 1 -%}", "bts > 0 and pts > 0 and lts > 0 and lts >= pts - 1 -%}", ("later_start",)),
    ("the clearing automation notes a lease that began BEFORE the press at a start (RSF8-1)", "bts > 0 and pts > bts + 1 and lts > 0 and lts >= pts - 1 -%}", "bts > 0 and pts > bts + 1 and lts > 0 -%}", ("later_start",)),
]
PMUT = [
    ("the Off answer for a run that is not proved to be ECCO's is not built (RSF7-3)", "{{ (lease != 'off' and st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", "{{ false }}", ("off_answers",)),
    ("the Off answer ignores the lease flag (RSF7-3)", "{{ (lease != 'off' and st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", "{{ (st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", ("off_answers",)),
    ("the Off answer says ENDING for a STARTED booking that is over (RSF7-3)", "{{ (lease != 'off' and st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", "{{ (lease != 'off' and st != 'STARTED') or starting_foreign }}", ("off_answers",)),
    ("the Off answer for a booking that is over needs the lease flag on (RSF7-3)", "{{ (lease != 'off' and st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", "{{ (lease != 'off' and st != 'STARTED') or (over and lease == 'on') or starting_foreign }}", ("off_answers",)),
    ("the Off answer ignores a start of a foreign press that is under way (RSF7-3)", "{{ (lease != 'off' and st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", "{{ (lease != 'off' and st != 'STARTED') or (over and lease != 'off') }}", ("off_answers",)),
    ("the Off answer takes a note of ANOTHER booking for this one (RSF7-3)", "{%- set over = st == 'STARTED' and rs in ['ENDED;' ~ bs, 'FOREIGN;' ~ bs] -%}", "{%- set over = st == 'STARTED' and rs.startswith(('ENDED;', 'FOREIGN;')) -%}", ("off_answers",)),
    ("the new Off answer says ENDING (RSF7-3)", "-%}CHECKING - the Free Power permission is OFF and a run is going on, or a start is under way,", "-%}ENDING - the Free Power permission is OFF and a run is going on, or a start is under way,", ("off_answers",)),
    ("the Off answer says the plain OK while the lease flag cannot be read (RSF8-2)", "{{ (lease != 'off' and st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", "{{ (lease == 'on' and st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", ("off_unreadable", "helper_blip")),
    ("only an unavailable lease flag counts as unreadable, an unknown one gets the plain OK (RSF8-2)", "{{ (lease != 'off' and st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", "{{ ((lease == 'on' or lease == 'unavailable') and st != 'STARTED') or (over and lease != 'off') or starting_foreign }}", ("off_unreadable",)),
    ("an unreadable lease flag gets the words of a run that is going on (RSF8-2)", "{%- if states('binary_sensor.ecco_clock_dongle_free_power_active') in ['on', 'off'] -%}", "{%- if true -%}", ("off_unreadable", "helper_blip")),
    ("a readable lease flag gets the words of an unreadable one (RSF8-2)", "{%- if states('binary_sensor.ecco_clock_dongle_free_power_active') in ['on', 'off'] -%}", "{%- if false -%}", ("off_unreadable",)),
    ("the unreadable-flag answer says ENDING (RSF8-2)", "-%}CHECKING - the Free Power permission is OFF, but ECCO cannot read just now", "-%}ENDING - the Free Power permission is OFF, but ECCO cannot read just now", ("off_unreadable",)),
    ("the unreadable-flag answer does not say that ECCO will not end it (RSF8-2)", "ECCO has not proved it is its own, ECCO will not end it. To end it yourself", "ECCO has not proved it is its own. To end it yourself", ("off_unreadable",)),
    ("the unreadable-flag answer does not name the End button (RSF8-2)", "ECCO has not proved it is its own, ECCO will not end it. To end it yourself press END FREE POWER - RESTORE NOW", "ECCO has not proved it is its own, ECCO will not end it.", ("off_unreadable",)),
    ("the unreadable-flag answer does not say that ECCO cannot read the flag (RSF8-2)", "but ECCO cannot read just now whether a run is going on. If one is,", "but a run may be going on. If one is,", ("off_unreadable",)),
    ("the new Off answer does not name the End button (RSF7-3)", "that ECCO has not proved is its own. ECCO will not end it. To end it yourself press END FREE POWER - RESTORE NOW", "that ECCO has not proved is its own. ECCO will not end it.", ("off_answers",)),
    ("the new Off answer does not say that ECCO will not end it (RSF7-3)", "that ECCO has not proved is its own. ECCO will not end it. To end it yourself", "that ECCO has not proved is its own. To end it yourself", ("off_answers",)),
]
if RUN_MUT:
    ctl = battery()
    check("control: the unmutated packages pass the whole battery", ctl == [], str(ctl))
    for label, old, new, cases in GM:
        for _l, gk in T.mutants(GUARD_TEXT, [(label, old, new)]):
            got = battery(guard=gk, cases=cases)
            check(f"guard mutant caught: {label}", bool(got), "the battery passed")
    for label, old, new, cases in PMUT:
        for _l, pk_ in T.mutants(PERM_TEXT, [(label, old, new)]):
            got = battery(perm=pk_, cases=cases)
            check(f"permission mutant caught: {label}", bool(got), "the battery passed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in one booking, one run (RSF7-1, RSF7-2, RSF7-3, RSF8-1, RSF8-2):")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all one booking, one run (RSF7-1, RSF7-2, RSF7-3, RSF8-1, RSF8-2) checks passed")
