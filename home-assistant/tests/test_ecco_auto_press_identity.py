"""Offline suite for the IDENTITY OF AN AUTOMATIC RUN FROM THE PRESS (review findings FPD-1-R and FPD-5-R of the automatic path, round 3): home-assistant/packages/ecco_lease_guard_auto.yaml
(the press mark and its revert), ecco_auto_permission.yaml (the Off answer) and ecco_auto_sessions.yaml / ecco_auto_messages.yaml (the status word STARTING).

THE DEFECT. The origin record (AUTO;...) is cleared whenever the armed helper turns off, and the armed helper turns off for several reasons in the seconds between the press of the start button
and the moment the dongle's lease reads active: the owner's Off, the schedule gate (a hold, a lost profile or ceiling, a lost permission), a restart. The guard used to need that record at the moment the lease
turned on, so an Off tapped (or a hold set) while a start was under way made the run unknown to the guard: nothing ended it but its own timer, and the owner was told OK. The booking record now carries
the identity from the PRESS (BOOKED -> STARTING -> STARTED).

This suite runs the REAL package YAMLs on the FPS1 interpreter (_ha_script_sim.py, unchanged) and, for the end-to-end cases, the real Free Power schedule, schedule gate, permission, evidence, arranger,
guard and messages together with the shared model of the dongle's Free Power start gate (the transaction takes 6 s or 40 s):

  [0] static     what the new automations may write, their triggers, the header text
  [1] press mark every condition of the mark alone (and what must NOT be marked), the revert of a start that the start script's own text proves never began (round 4: proof, never a guess), the Home Assistant start
                 (it keeps the mark), the Off answer. The proof table, the stall, the owner's own run, the restart and the End count are in test_ecco_auto_press_proof.py
  [2] end to end Off at 0.5, 1.5, 5, 15 and 40 s after the press, with a 6 s and a 40 s transaction: ONE End press, the run ends, the owner is told the truth
  [3] gate side  a hold, a lost saved profile, a lost grid import ceiling and a lost permission set 25 s and 5 s BEFORE the start and 2 s AFTER the press (review finding FPD-5-R: the schedule gate
                 disarms about 30 s later, in the middle of the start, and the disarm clears the origin record): exactly one End press, one verdict where the owner's own act is not the cause
  [3b] link drop the dongle's link drops in the middle of the start and the lease first reads on from UNAVAILABLE (review finding FPD-9): the run is still marked STARTED and an Off or a hold seen
                 meanwhile ends it; after a Home Assistant restart (the press is older than the boot marker) it is marked too, but a standing hold is not judged at that moment (round 4)
  [4] mutation   in-memory mutants of the guard and the permission package, each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_ecco_auto_support as T  # noqa: E402
from test_ecco_auto_support import OWNER, S, call, new_world, run, walk  # noqa: E402


FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))

import ecco_site_render as render  # noqa: E402

GUARD_REL = "home-assistant/packages/ecco_lease_guard_auto.yaml"
GUARD_TEXT, GUARD = T.load_pkg("ecco_lease_guard_auto.yaml")
PERM_TEXT, PERM = T.load_pkg("ecco_auto_permission.yaml")
_E, EVID = T.load_pkg("ecco_auto_evidence.yaml")
_S, SESS = T.load_pkg("ecco_auto_sessions.yaml")
_A, GATE = T.load_pkg("ecco_schedule_gate.yaml")
_F, FPS = T.load_pkg("ecco_free_power_schedule.yaml")
_M, MSG = T.load_pkg("ecco_auto_messages.yaml")
# The start script AS INSTALLED TODAY: the Free Power schedule without the press-time check of review blocker B5 (test_ecco_auto_press_check.py). The identity written at the press must work with BOTH: with the
# check a reason that appears BEFORE the start stops the start before the press, and this suite's before-the-start cases then have nothing to end; without it (today's installed script) the run starts and is ended.
_PRESS_CHECK = """
                               and (is_state('sensor.ecco_auto_origin_free_power', 'AUTO')
                                    or not (states('input_text.ecco_auto_origin_free_power').startswith('AUTO;')
                                            or (states('input_text.ecco_auto_origin_free_power') in ['unknown', 'unavailable']
                                                and states('input_text.ecco_auto_booking_free_power').startswith(('BOOKED;', 'STARTING;'))
                                                and ((states('input_text.ecco_auto_booking_free_power').split(';') + ['', '', ''])[2] | int(0))
                                                    == (as_timestamp(states('input_datetime.ecco_free_power_schedule_start'), 0) | int(0)))))"""
FPS_PRE_B5 = T.load_text(_F.replace(_PRESS_CHECK, ""))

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
GUARD_REASON = "input_text.ecco_auto_guard_stop_reason_free_power"
BOOKING = "input_text.ecco_auto_booking_free_power"
ORIGIN_T = "input_text.ecco_auto_origin_free_power"
RESULT = "input_text.ecco_auto_sessions_result"
PERM_RESULT = "input_text.ecco_auto_perm_result"
PERMS = "sensor.ecco_auto_permission_free_power"
HOLD = "sensor.ecco_plan_export_hold"
V = "input_text.ecco_auto_ev_free_power_last_verdict"
PAUSED = "input_boolean.ecco_auto_ev_free_power_paused"
LAST = "input_text.ecco_auto_message_last"
NOTIFY = "notify.mobile_app_OWNER_PHONE"
REC = "ecco_auto_ev_record_run"
D0 = S.parse_local("2026-12-28 13:00:00")
B = S.parse_local("2026-12-28 10:30:00")          # the booked start of the unit worlds


def sess_quiet() -> dict:
    import copy
    out = copy.deepcopy(SESS)
    out["automation"] = [a for a in out["automation"] if a["id"] != "ecco_auto_arranger_free_power"]
    return out


SESS_QUIET = sess_quiet()


def sent(w):
    return [c for c in w.service_log if c[1] == NOTIFY]


class EndCounter:
    """The End button as the guard sees it, for the unit worlds (the end-to-end worlds use the shared dongle model)."""

    def __init__(self, w):
        self.w = w
        self.presses = 0
        w.service_handlers["button.press"] = self._press

    def _press(self, entity, data):
        if entity != ENDBTN:
            raise S.Unsupported(f"button {entity}")
        self.presses += 1
        self.w.set(ENDBTN, S.local_str(self.w.t))


# ===========================================================================================================================
print("[0] static")
AUTOS = {a["id"]: a for a in GUARD["automation"]}
check("the guard package has the guard, the clear-pending automation, the press mark, its revert and (round 7, SF2-R1) the automation that notes a press that was not the script's",
      set(AUTOS) == {"ecco_lease_guard_auto_free_power", "ecco_lease_guard_auto_clear_pending", "ecco_lease_guard_auto_press_mark", "ecco_lease_guard_auto_press_revert", "ecco_lease_guard_auto_press_foreign"}, str(sorted(AUTOS)))
_fb_acts = [n for n in walk(AUTOS["ecco_lease_guard_auto_press_foreign"]["actions"]) if isinstance(n, dict) and "action" in n]
check("ecco_lease_guard_auto_press_foreign: its only service is input_text.set_value on the guard's own note helper (it presses, arms, starts and marks nothing), triggered by the start button only",
      len(_fb_acts) == 1 and _fb_acts[0]["action"] == "input_text.set_value" and _fb_acts[0]["target"]["entity_id"] == "input_text.ecco_auto_guard_stop_reason_free_power"
      and [tr["entity_id"] for tr in AUTOS["ecco_lease_guard_auto_press_foreign"]["triggers"]] == ["button.ecco_clock_dongle_start_free_power_charge_now"], str(_fb_acts))
for aid in ("ecco_lease_guard_auto_press_mark", "ecco_lease_guard_auto_press_revert"):
    acts = [n for n in walk(AUTOS[aid]["actions"]) if isinstance(n, dict) and "action" in n]
    check(f"{aid}: its only service is input_text.set_value on the booking record (it presses, arms and starts nothing)", acts and all(n["action"] == "input_text.set_value" and n["target"]["entity_id"] == BOOKING for n in acts), str([(n["action"], n.get("target")) for n in acts]))
mk = AUTOS["ecco_lease_guard_auto_press_mark"]
check("the press mark fires on the start button and on the dongle's operation flag rising", [(t["entity_id"], t.get("to")) for t in mk["triggers"]] == [(STARTBTN, None), (OPFLAG, "on")], str(mk["triggers"]))
check("the press mark needs the start script running, the schedule armed, a template over the booking, the origin, the start and the freshness of the press, and (round 9, D-11 c) a template that refuses a press carrying a user id or a context that cannot be read", [c.get("entity_id") for c in mk["conditions"][:2]] == [SCRIPT, FP_ARMED] and len(mk["conditions"]) == 4 and "user_id" in str(mk["conditions"][3]), str(mk["conditions"])[:200])
rv = AUTOS["ecco_lease_guard_auto_press_revert"]
check("the revert fires when the start script has finished (its own result text is the proof, read then)", [(t["entity_id"], t.get("to")) for t in rv["triggers"]] == [(SCRIPT, "off")], str(rv["triggers"]))
for need in ("THE RUN KEEPS ITS IDENTITY FROM THE PRESS", "STARTING", "ecco_lease_guard_auto_press_mark", "ecco_lease_guard_auto_press_revert", "FPD-1-R", "FPD-5-R", "goes back to BOOKED"):
    check(f"guard header states: {need!r}", need.lower() in GUARD_TEXT.lower())
for need in ("STARTING IS KEPT UNTIL IT IS PROVEN", "LEFT OPEN ON PURPOSE", "FPD-11", "FPD-12", "FPD-13", "FPD-14", "the start script's own final result text"):
    check(f"guard header states (round 4): {need!r}", need.lower() in GUARD_TEXT.lower())
_SAFETY = (T.ROOT / "SAFETY.md").read_text(encoding="utf-8")
_CONTRACT = (T.ROOT / "docs" / "intelligence" / "INTELLIGENCE_FOUNDATION_CONTRACT.md").read_text(encoding="utf-8")
check("SAFETY.md says in plain words that the run is kept as ECCO's own until proof that nothing started, and names the two cases left open on purpose (FPD-18)", "until it has proof that nothing started" in _SAFETY and "stay open on purpose" in _SAFETY and "press the start button yourself" in _SAFETY and "restart in the middle of a start" in _SAFETY)
check("the contract has the round 4 paragraph, with the proof rule and what is left open (FPD-18)", "Round 4 (26 Dec 2026" in _CONTRACT and "Left open on purpose" in _CONTRACT and "the start script's own final result text" in _CONTRACT)
raw = GUARD_TEXT.encode("utf-8")
check("guard: ASCII only, LF only, no tab, no IP address", all(b < 128 for b in raw) and b"\r" not in raw and b"\t" not in raw and not re.search(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", raw))
try:
    render.render_text(GUARD_REL, GUARD_TEXT, render.parse_site({"schema": "ecco-site/1", "device_slug": "site_dongle"}), render.firmware_actions(T.ROOT))
    check("guard: the site renderer accepts the package (T-024)", True)
except render.RenderError as exc:
    check("guard: the site renderer accepts the package (T-024)", False, str(exc))
check("no helper of the guard carries `initial`", not any(isinstance(n, dict) and "initial" in n for n in walk(GUARD)))


# ===========================================================================================================================
print("[1] the press mark")


def uworld(pkgs=None, status="BOOKED", origin="auto", armed="on", script="on", fp_start=B, source="PRICE", t_after=1.0, guard=None, perm=True, perm_pkg=None):
    """A booked run at 10:30 (booking record, origin record, the schedule's own start), the start script running, the clock 1 s after the booked start."""
    pk = pkgs if pkgs is not None else [perm_pkg or PERM, EVID, SESS_QUIET, guard or GUARD]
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
    w.set("input_text.ecco_free_power_schedule_last_result", "")
    w.set(STATUS, "IDLE")
    w.set(ENDS_AT, "unknown")
    w.set(ENDBTN, "unknown")
    w.set(STARTBTN, "unknown")
    T.set_rates(w, "10:00", "12:00")
    ha.start()
    run(w, 120)
    if perm:
        call(ha, w, "ecco_auto_perm_propose", user=OWNER, **T.PROPOSAL)
        call(ha, w, "ecco_auto_perm_give", user=OWNER, function="free_power")
        run(w, 90)
    d = EndCounter(w)
    w.set(SCRIPT, script)
    w.set(FP_ARMED, armed)
    run(w, 2)                                   # the permission package's own origin automation answers the arming first (it writes UNKNOWN for a start that is not the record's); the records below come after it
    w.set(BOOKING, f"{status};1;{int(B)};{int(B) + 3600};3000;60;{source}")
    w.set(ORIGIN_T, {"auto": f"AUTO;1;{int(B)};3000;60;0", "owner": f"OWNER;{int(B)}", "other": f"AUTO;1;{int(B) + 900};3000;60;0", "none": ""}[origin])
    w.run_until(B + t_after)
    return w, ha, d


HELPER = "input_text.ecco_free_power_start_press_context"


def own_ctx(w):
    """E-2 (round 11): the start script's own press: it writes the context id of its run into the helper right before the press, and the press carries that id."""
    cid = T.new_ctx_id("run")
    w.set(HELPER, cid)
    return {"user_id": None, "id": cid}


def press(w, ts=None):
    """The start script's own press (a state change of the start button with the context id the script wrote into its helper), then one second."""
    ctx = own_ctx(w)
    saved = getattr(w, "state_ctx", None)
    w.state_ctx = dict(ctx)
    try:
        w.set(STARTBTN, S.local_str(w.t if ts is None else ts))
    finally:
        w.state_ctx = saved
    run(w, 1)


def lease_on(w, op="off"):
    w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
    w.set(OPFLAG, op)
    w.set(ENDS_AT, S.local_str(B + 3600))
    w.set(ACTIVE, "on")
    run(w, 30)


w, ha, d = uworld()
press(w)
check("the start button pressed by the start script for a BOOKED automatic booking: the record says STARTING, every other field unchanged", w.state(BOOKING) == f"STARTING;1;{int(B)};{int(B) + 3600};3000;60;PRICE", w.state(BOOKING))
w, ha, d = uworld()
w.ctx_of[STARTBTN] = own_ctx(w)            # the press of the script was not seen by the automations, but the button's stored state still carries its context id (round 11, E-2)
w.set(OPFLAG, "on")
run(w, 1)
check("the operation flag rising alone (the button state not seen) marks it STARTING too", w.state(BOOKING).startswith("STARTING;1;"), w.state(BOOKING))
w, ha, d = uworld(t_after=-20.0)
press(w)
check("a press 20 seconds before the booked start (clock tolerance 30 s) is marked", w.state(BOOKING).startswith("STARTING;1;"), w.state(BOOKING))
w, ha, d = uworld(t_after=14 * 60)
press(w)
check("a press 14 minutes after the booked start (a start that retried) is marked", w.state(BOOKING).startswith("STARTING;1;"), w.state(BOOKING))

NEG = [
    ("the start script is not running (the owner's own Charge Battery path presses the same button)", dict(script="off")),
    ("the schedule is not armed", dict(armed="off")),
    ("the booking is CANCELLED (an owner's own run at the same time)", dict(status="CANCELLED")),
    ("the booking is already JUDGED", dict(status="JUDGED")),
    ("the booking is already STARTED (nothing is marked twice)", dict(status="STARTED")),
    ("the origin record says OWNER", dict(origin="owner")),
    ("the origin record says AUTO for another start", dict(origin="other")),
    ("there is no origin record", dict(origin="none")),
    ("the schedule's own start is not the booked start", dict(fp_start=B + 900)),
    ("the press is 40 seconds before the booked start", dict(t_after=-40.0)),
    ("the press is 16 minutes after the booked start", dict(t_after=16 * 60)),
]
for label, kw in NEG:
    w, ha, d = uworld(**kw)
    press(w)
    ok = w.state(BOOKING).split(";")[0] == kw.get("status", "BOOKED")
    check(f"NOT marked: {label}", ok, w.state(BOOKING))
w, ha, d = uworld()
press(w, ts=w.t - 600)
check("NOT marked: a button state that is 10 minutes old (a reconnect brings back an old press time)", w.state(BOOKING).startswith("BOOKED;"), w.state(BOOKING))
w, ha, d = uworld()
w.set(STARTBTN, "unavailable")
run(w, 2)
check("NOT marked: the button reading unavailable", w.state(BOOKING).startswith("BOOKED;"), w.state(BOOKING))
w, ha, d = uworld(script="off")
w.set(OPFLAG, "on")
run(w, 2)
check("NOT marked: the operation flag rising while the start script is not running (a restore, a Gentle or Dump operation)", w.state(BOOKING).startswith("BOOKED;"), w.state(BOOKING))

# the lease turns on: STARTING becomes STARTED whatever the origin record says now (the whole point)
w, ha, d = uworld()
press(w)
w.set(FP_ARMED, "off")            # the owner's Off, or the gate, in the seconds of the start
w.set(ORIGIN_T, "")               # ... which clears the origin record
lease_on(w)
w.set(SCRIPT, "off")              # the start script ends right after it sees the lease
check("the lease turns on after the origin record was cleared: the booking becomes STARTED (identity from the press)", w.state(BOOKING).startswith("STARTED;1;"), w.state(BOOKING))
check("... and a good run with a valid permission is left alone", d.presses == 0, str(d.presses))
w, ha, d = uworld()
press(w)
w.set(FP_ARMED, "off")
w.set(ORIGIN_T, "")
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
lease_on(w)
w.set(SCRIPT, "off")
check("Off in the seconds of the start (the booking was disarmed, the origin cleared): when the lease is verified the guard presses End ONCE and says so", d.presses == 1 and w.state(RESULT).startswith("ENDED by the lease guard") and "switched off" in w.state(RESULT), f"{d.presses} {w.state(RESULT)}")
w, ha, d = uworld()
w.set(FP_ARMED, "off")
w.set(ORIGIN_T, "")
w.set(SCRIPT, "off")
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
lease_on(w)
check("CONTROL (the old behaviour): with no press seen, a BOOKED booking whose origin record was cleared is NOT taken for the arranger's: nothing is pressed", d.presses == 0 and w.state(BOOKING).startswith("BOOKED;"), f"{d.presses} {w.state(BOOKING)}")

# the revert: a start that ended with no lease is not a run
w, ha, d = uworld()
press(w)
w.set(FP_ARMED, "off")
w.set(ORIGIN_T, "")
w.set(SCRIPT, "off")
run(w, 120)
check("a start script that has finished with no lease and no proof in its own result text stays STARTING (review finding FPD-12: no guess, no timer)", w.state(BOOKING).startswith("STARTING;"), w.state(BOOKING))
w, ha, d = uworld()
press(w)
w.set(FP_ARMED, "off")
w.set(ORIGIN_T, "")
w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
w.set(SCRIPT, "off")
run(w, 3)
check("... and when the script's own text proves that nothing began (a refusal at the gate), with the operation flag and the lease off, it goes back to BOOKED at once (a refused start is not a run)", w.state(BOOKING) == f"BOOKED;1;{int(B)};{int(B) + 3600};3000;60;PRICE", w.state(BOOKING))
w.set(ORIGIN_T, f"OWNER;{int(B) + 300}")          # the owner arms his own run a few minutes later
w.set(ACTIVE, "on")
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(B + 3600))
w.set(HOLD, "held")
run(w, 120)
check("an owner's run that begins after that refused start is never taken for the arranger's: nothing pressed, not marked, although a hold is set", d.presses == 0 and w.state(BOOKING).startswith("BOOKED;"), f"{d.presses} {w.state(BOOKING)}")
for label, edit in (("the lease reads on", lambda w: w.set(ACTIVE, "on")), ("the operation flag reads on", lambda w: w.set(OPFLAG, "on"))):
    w, ha, d = uworld()
    press(w)
    w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
    edit(w)
    w.set(SCRIPT, "off")
    run(w, 30)
    check(f"NOT reverted while {label}", w.state(BOOKING).startswith("STARTING;") or w.state(BOOKING).startswith("STARTED;"), w.state(BOOKING))
w, ha, d = uworld()
press(w)
w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
w.set(ACTIVE, "unavailable")
w.set(SCRIPT, "off")
run(w, 60)
check("NOT reverted while the lease flag cannot be read (a link drop in the middle of a start)", w.state(BOOKING).startswith("STARTING;"), w.state(BOOKING))
w, ha, d = uworld()
press(w)
clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
clear[0].fire({"id": "start", "platform": "homeassistant"})
run(w, 2)
check("a Home Assistant start leaves a STARTING mark alone (review finding FPD-14: the run may be about to exist)", w.state(BOOKING).startswith("STARTING;"), w.state(BOOKING))
w, ha, d = uworld(status="STARTED")
clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
clear[0].fire({"id": "start", "platform": "homeassistant"})
run(w, 2)
check("... and leaves STARTED alone", w.state(BOOKING).startswith("STARTED;"), w.state(BOOKING))

# the answer of the Off script
for label, kw, edit, want in (
        ("the start script is still running", {}, lambda w: None, True),
        ("the start script has finished but the operation flag is on", {}, lambda w: (w.set(SCRIPT, "off"), w.set(OPFLAG, "on")), True),
        ("the start script has finished and the lease cannot be read", {}, lambda w: (w.set(SCRIPT, "off"), w.set(ACTIVE, "unavailable")), True),
        ("the start ended with no lease and nothing proves that nothing began (script off, flag off, lease off)", {}, lambda w: w.set(SCRIPT, "off"), True),
        ("the start was proven not to have begun (a refusal text in the script's result)", {}, lambda w: (w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)"), w.set(SCRIPT, "off")), False)):
    w, ha, d = uworld(**kw)
    press(w)
    edit(w)
    run(w, 3)
    call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
    ans = w.state(PERM_RESULT)
    check(f"Off while a start is under way ({label}): the answer is {'CHECKING (nothing proves yet that the run is ECCO\'s, so it promises no ENDING: round 9, D-11 d)' if want else 'the plain OK (nothing is going to run)'}",
          (ans.startswith("CHECKING") and "ENDING" not in ans and "may be under way" in ans and "will not end it" in ans and len(ans) <= 255) if want else ans.startswith("OK - the Free Power permission is OFF"), ans)
w, ha, d = uworld()
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
check("Off with a BOOKED booking that has not started is the plain OK (it is cancelled, nothing is going on)", w.state(PERM_RESULT).startswith("OK - the Free Power permission is OFF"), w.state(PERM_RESULT))


# ===========================================================================================================================
print("[2] end to end: Off at 0.5, 1.5, 5, 15 and 40 s after the press, with a 6 s and a 40 s transaction")


def eworld(tx=6.0, start="2026-12-28 10:00:00"):
    w, ha, d = T.e2e_world([FPS, GATE, PERM, EVID, SESS, GUARD, MSG], start=start)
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


def verdicts(ha):
    return [r for r in ha.runs if r[1] == REC]


for tx in (6.0, 40.0):
    for delta in (0.5, 1.5, 5, 15, 40):
        w, ha, d = eworld(tx)
        check(f"[tx {tx:g} s, Off +{delta:g} s] (setup) ECCO booked 13:00 and the record says BOOKED", w.state(FP_ARMED) == "on" and w.state(BOOKING).startswith("BOOKED;1;"), f"{w.state(FP_ARMED)} {w.state(BOOKING)}")
        P0 = to_press(w, d)
        w.run_until(P0 + delta)
        in_start = w.state(ACTIVE) != "on"
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
        ans = w.state(PERM_RESULT)
        w.run_until(T.local("13:30"))
        check(f"[tx {tx:g} s, Off +{delta:g} s] the owner is told {'CHECKING (the run is not proven yet)' if in_start else 'ENDING (the guard has marked the run)'}, not a plain OK ({'the start is under way' if in_start else 'the run is going on'})", ans.startswith("CHECKING" if in_start else "ENDING"), ans)
        check(f"[tx {tx:g} s, Off +{delta:g} s] End & Restore Now is pressed exactly once and the run is over", len(d.end_presses) == 1 and w.state(ACTIVE) == "off" and w.state(STATUS).startswith("RESTORED OK"), f"{d.end_presses} {w.state(ACTIVE)} {w.state(STATUS)}")
        check(f"[tx {tx:g} s, Off +{delta:g} s] the owner is told it was ended by the guard, on the ecco_auto channel", w.state(RESULT).startswith("ENDED by the lease guard") and any(c[3]["message"].startswith("ENDED by the lease guard") for c in sent(w)), f"{w.state(RESULT)} {[c[3]['message'][:40] for c in sent(w)]}")
        check(f"[tx {tx:g} s, Off +{delta:g} s] the Off is the owner's own act: no failure recorded, nothing paused, the booking closed as JUDGED", len(verdicts(ha)) == 0 and w.state(PAUSED) == "off" and w.state(BOOKING).startswith("JUDGED;1;"), f"{len(verdicts(ha))} {w.state(PAUSED)} {w.state(BOOKING)}")
        check(f"[tx {tx:g} s, Off +{delta:g} s] the press was seen once, the lease came on once and the dongle's own restore ended it (no second End later)", len([h for h in w.history if h[1] == ACTIVE and h[2] == "on"]) == 1 and len(d.end_presses) == 1, f"{d.end_presses}")
        w.run_until(T.local("15:00"))
        check(f"[tx {tx:g} s, Off +{delta:g} s] and nothing started again: one arm in total, no second press", len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"]) == 1 and len(d.press_log) == 1, f"{len(d.press_log)}")

# ===========================================================================================================================
print("[3] a hold, a lost profile, a lost ceiling or a lost permission set just before or during a start (review finding FPD-5-R)")
CEIL = "input_number.ecco_grid_import_ceiling_w"
PROFILE = "binary_sensor.ecco_readiness_profile_valid"
PERM_ON = "input_boolean.ecco_auto_perm_free_power_on"
CAUSES = {
    "hold": (lambda w: w.set(HOLD, "held"), "Hold battery"),
    "profile": (lambda w: w.set(PROFILE, "off"), "setting"),
    "ceiling": (lambda w: w.set(CEIL, "0.0"), "setting"),
    "permission": (lambda w: w.set(PERM_ON, "off"), "switched off"),
}
WHENS = (("25 s before the start", -25.0), ("5 s before the start", -5.0), ("2 s after the press (in the transaction)", None))


def gate_case(cause: str, when, tx: float, guard=None, perm=None) -> dict:
    """ECCO books 13:00; `cause` happens at `when` (seconds from 13:00:00, or None = 2 s after the press); returns the facts at 13:30. A cause BEFORE the start is run against the start script as installed
    today (no press-time check): the real package of this tree refuses such a start before the press and there is nothing to end (test_ecco_auto_press_check.py proves that)."""
    w, ha, d = T.e2e_world([FPS_PRE_B5 if when is not None else FPS, GATE, perm or PERM, EVID, SESS, guard or GUARD, MSG])
    d.transaction_s = tx
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    edit = CAUSES[cause][0]
    if when is None:
        P0 = to_press(w, d)
        w.run_until(P0 + 2.0)
        edit(w)
    else:
        w.run_until(D0 + when)
        edit(w)
        to_press(w, d)
    w.run_until(T.local("13:30"))
    return dict(w=w, ha=ha, d=d, presses=len(d.press_log), starts=d.successes, ends=len(d.end_presses), active=w.state(ACTIVE), booking=w.state(BOOKING), verdicts=len(verdicts(ha)),
                result=w.state(RESULT), paused=w.state(PAUSED), told=[c[3]["message"][:40] for c in sent(w)], notes=list(w.notifications))


for cause in CAUSES:
    for label, when in WHENS:
        for tx in (6.0, 40.0):
            r = gate_case(cause, when, tx)
            tag = f"[{cause} {label}, tx {tx:g} s]"
            check(f"{tag} the run did start (one press, one start): the gate disarms it too late to stop it", r["presses"] == 1 and r["starts"] == 1, f"{r['presses']} {r['starts']} {r['booking']}")
            check(f"{tag} End & Restore Now is pressed exactly once and the dongle restores", r["ends"] == 1 and r["active"] == "off", f"{r['ends']} {r['active']}")
            check(f"{tag} the owner is told it was ended, and why", r["result"].startswith("ENDED by the lease guard") and CAUSES[cause][1] in r["result"] and any(m.startswith("ENDED by the lease guard") for m in r["told"]), f"{r['result']} {r['told']}")
            if cause == "permission":
                check(f"{tag} the permission being off is the owner's own act: no failure recorded, nothing paused, the booking closed", r["verdicts"] == 0 and r["paused"] == "off" and r["booking"].startswith("JUDGED;"), f"{r['verdicts']} {r['paused']} {r['booking']}")
            else:
                check(f"{tag} exactly ONE verdict (not clean: the run ended early), the function is paused and the booking closed", r["verdicts"] == 1 and r["w"].state(V) == "NOT_CLEAN" and r["paused"] == "on" and r["booking"].startswith("JUDGED;"), f"{r['verdicts']} {r['w'].state(V)} {r['paused']} {r['booking']}")

# ===========================================================================================================================
print("[3b] a link drop in the middle of a start: the lease first reads on from unavailable (review finding FPD-9)")


def drop_case(cause: str | None, tx: float = 40.0, guard=None, perm=None, drop=(3.0, 60.0), cause_at=10.0) -> dict:
    w, ha, d = T.e2e_world([FPS, GATE, perm or PERM, EVID, SESS, guard or GUARD, MSG])
    d.transaction_s = tx
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    P0 = to_press(w, d)
    d.set_offline(P0 + drop[0], P0 + drop[1])
    w.run_until(P0 + cause_at)
    ans = ""
    if cause == "off":
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
        ans = w.state(PERM_RESULT)
    elif cause == "hold":
        w.set(HOLD, "held")
    during = w.state(ACTIVE)
    w.run_until(T.local("14:10") if cause is None else T.local("13:30"))
    run(w, 120)
    lease_ev = [(h[2]) for h in w.history if h[1] == ACTIVE]
    return dict(w=w, ha=ha, d=d, ans=ans, during=during, ends=len(d.end_presses), active=w.state(ACTIVE), booking=w.state(BOOKING), verdicts=len(verdicts(ha)), result=w.state(RESULT),
                paused=w.state(PAUSED), told=[c[3]["message"][:40] for c in sent(w)], lease_ev=lease_ev)


for cause in ("off", "hold"):
    r = drop_case(cause)
    tag = f"[link drop 3 s to 60 s after the press, {cause} at 10 s]"
    check(f"{tag} the lease really read unavailable and then on (the case is the one the review named)", r["during"] == "unavailable" and "unavailable" in r["lease_ev"] and r["lease_ev"][-3:] == ["unavailable", "on", "off"], f"{r['during']} {r['lease_ev']}")
    check(f"{tag} End & Restore Now is pressed exactly once and the run is restored", r["ends"] == 1 and r["active"] == "off", f"{r['ends']} {r['active']}")
    check(f"{tag} the owner is told it was ended by the guard" + (" and the Off answered CHECKING (the run was not proven yet at +10 s)" if cause == "off" else ""), r["result"].startswith("ENDED by the lease guard") and any(m.startswith("ENDED by the lease guard") for m in r["told"]) and (cause != "off" or r["ans"].startswith("CHECKING")), f"{r['result']} {r['ans']}")
    if cause == "off":
        check(f"{tag} the Off is the owner's own act: nothing recorded, nothing paused, the booking closed", r["verdicts"] == 0 and r["paused"] == "off" and r["booking"].startswith("JUDGED;"), f"{r['verdicts']} {r['paused']} {r['booking']}")
    else:
        check(f"{tag} exactly one verdict (not clean), the function paused, the booking closed", r["verdicts"] == 1 and r["w"].state(V) == "NOT_CLEAN" and r["paused"] == "on" and r["booking"].startswith("JUDGED;"), f"{r['verdicts']} {r['w'].state(V)} {r['paused']} {r['booking']}")
r = drop_case(None)
check("[link drop, nothing wrong] the run is marked STARTED from unavailable, left alone (no End press) and judged CLEAN when it ends", r["ends"] == 0 and r["w"].state(V) == "CLEAN" and r["booking"].startswith("JUDGED;") and r["paused"] == "off", f"{r['ends']} {r['w'].state(V)} {r['booking']} {r['paused']}")

# the unit cases of the same rule, and the restart exception
w, ha, d = uworld()
press(w)
w.set(ACTIVE, "unavailable")
run(w, 5)
w.set(HOLD, "held")
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(B + 3600))
w.set(ACTIVE, "on")
run(w, 90)
check("a lease that reads on from UNAVAILABLE after a press was seen is marked STARTED and the standing hold ends the run once", w.state(BOOKING).startswith("STARTED;") and d.presses == 1, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = uworld()
press(w)
w.set(ACTIVE, "unavailable")
run(w, 5)
T.kill(w, "sensor.ecco_auto_boot_probe", "unavailable")
w.set("sensor.ecco_auto_boot_probe", "up")                # Home Assistant restarted after the press: the boot marker is newer than the press
w.set(HOLD, "held")
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(B + 3600))
w.set(ACTIVE, "on")
run(w, 90)
check("... and when Home Assistant restarted after the press (the press is older than the boot marker) the run is marked STARTED all the same (review finding FPD-14) but a standing hold is NOT judged at that moment: nothing pressed (the run keeps its own timer and restore)", w.state(BOOKING).startswith("STARTED;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")
# the restart note the start automation leaves while the mark says STARTING (round 4): only a note for THIS booking skips the standing reasons at the mark
w, ha, d = uworld()
press(w)
w.set(GUARD_REASON, f"RESTART;{int(B) - 86400}")          # a stale note of another booking (yesterday's)
w.set(HOLD, "held")
lease_on(w)
check("a restart note for ANOTHER booking is ignored: the standing hold is judged when the lease is marked STARTED and ends the run once", w.state(BOOKING).startswith("STARTED;") and d.presses == 1, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = uworld()
press(w)
w.set(GUARD_REASON, f"RESTART;{int(B)}")                  # the note for THIS booking: a restart interrupted its start
w.set(HOLD, "held")
lease_on(w)
check("the restart note of THIS booking: marked STARTED, the standing hold is NOT judged at that moment (a restart ends nothing by itself), nothing pressed", w.state(BOOKING).startswith("STARTED;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = uworld()
w.set(FP_LAST, "STARTING - 3000W until 11:30")      # round 9 (D-11 a): the script's own result for this booking says that it pressed
w.states[STARTBTN] = (S.local_str(B + 1.0), {})     # RSF3-2: a readable press time of the script's own press at the booked start (a silent change: no press event reaches the press mark) proves the press; only the rule under test keeps this BOOKED booking unmarked
for _a in ha.automations:
    _a._last_states[STARTBTN] = w.states[STARTBTN]
w.ctx_of[STARTBTN] = own_ctx(w)                 # round 11 (E-2): the stored context of the button still carries the script's own context id (the press was made by the script)
w.set(ACTIVE, "unavailable")
run(w, 5)
w.set(HOLD, "held")
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(B + 3600))
w.set(ACTIVE, "on")
run(w, 40)                                          # the minute tick tries a BOOKED mark again (RSF3-2), so only the lease edge is looked at here: stop before the next tick
check("CONTROL: with NO press seen, a lease that comes on from unavailable is still never taken for the arranger's (a restart, a reconnect)", w.state(BOOKING).startswith("BOOKED;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")

# ===========================================================================================================================
print("[4] mutation")


def battery(guard=None, perm=None) -> list[str]:
    """The unit cases and ONE end-to-end case (Off 1.5 s after the press, a 40 s transaction) against a mutated guard or permission package."""
    bad: list[str] = []
    try:
        gd = guard or GUARD
        pm = perm or PERM
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        if not w.state(BOOKING).startswith("STARTING;"):
            bad.append("the press marks STARTING")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        w.ctx_of[STARTBTN] = own_ctx(w)            # round 11 (E-2): the stored context of the button carries the script's own id
        w.set(OPFLAG, "on")
        run(w, 1)
        if not w.state(BOOKING).startswith("STARTING;"):
            bad.append("the operation flag marks STARTING")
        for label, kw in NEG:
            w, ha, d = uworld(guard=gd, perm_pkg=pm, **kw)
            press(w)
            if w.state(BOOKING).split(";")[0] != kw.get("status", "BOOKED"):
                bad.append(f"not marked: {label[:50]}")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w, ts=w.t - 600)
        if not w.state(BOOKING).startswith("BOOKED;"):
            bad.append("a stale press time is ignored")
        w, ha, d = uworld(guard=gd, perm_pkg=pm, script="off")
        w.set(OPFLAG, "on")
        run(w, 2)
        if not w.state(BOOKING).startswith("BOOKED;"):
            bad.append("the operation flag without the start script is ignored")
        # Off in the seconds of the start, the lease verified later
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(FP_ARMED, "off")
        w.set(ORIGIN_T, "")
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
        if not w.state(PERM_RESULT).startswith("CHECKING"):
            bad.append("Off during a start answers CHECKING (never ENDING: nothing proves the run is ECCO's yet)")
        lease_on(w)
        if d.presses != 1:
            bad.append("Off during a start ends the run")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(GUARD_REASON, f"RESTART;{int(B) - 86400}")
        w.set(HOLD, "held")
        lease_on(w)
        if d.presses != 1:
            bad.append("a restart note for another booking is ignored")
        # a good run is left alone
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(FP_ARMED, "off")
        w.set(ORIGIN_T, "")
        lease_on(w)
        if d.presses != 0 or not w.state(BOOKING).startswith("STARTED;"):
            bad.append("a good run is marked STARTED and left alone")
        # BOOKED with no press seen and a cleared origin: not ours
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        w.set(FP_ARMED, "off")
        w.set(ORIGIN_T, "")
        w.set(SCRIPT, "off")
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
        lease_on(w)
        if d.presses != 0:
            bad.append("no press seen: not the arranger's")
        # the revert
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
        w.set(SCRIPT, "off")
        run(w, 15)
        if not w.state(BOOKING).startswith("BOOKED;"):
            bad.append("a start proven not to have begun is reverted")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(SCRIPT, "off")
        run(w, 15)
        if not w.state(BOOKING).startswith("STARTING;"):
            bad.append("a start that is not proven stays STARTING")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
        w.set(SCRIPT, "off")
        run(w, 15)
        w.set(ORIGIN_T, f"OWNER;{int(B) + 300}")
        w.set(ACTIVE, "on")
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        w.set(ENDS_AT, S.local_str(B + 3600))
        w.set(HOLD, "held")
        run(w, 120)
        if d.presses != 0:
            bad.append("an owner's run after a refused start is not ended")
        for label, edit in (("lease on", lambda w: w.set(ACTIVE, "on")), ("operation flag on", lambda w: w.set(OPFLAG, "on")), ("lease unreadable", lambda w: w.set(ACTIVE, "unavailable"))):
            w, ha, d = uworld(guard=gd, perm_pkg=pm)
            press(w)
            w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
            edit(w)
            w.set(SCRIPT, "off")
            run(w, 30)
            if w.state(BOOKING).split(";")[0] not in ("STARTING", "STARTED"):
                bad.append(f"not reverted while {label}")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
        clear[0].fire({"id": "start", "platform": "homeassistant"})
        run(w, 2)
        if not w.state(BOOKING).startswith("STARTING;"):
            bad.append("a Home Assistant start keeps STARTING")
        w, ha, d = uworld(guard=gd, perm_pkg=pm, status="STARTED")
        clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
        clear[0].fire({"id": "start", "platform": "homeassistant"})
        run(w, 2)
        if not w.state(BOOKING).startswith("STARTED;"):
            bad.append("a Home Assistant start leaves STARTED alone")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(OPFLAG, "on")
        w.set(SCRIPT, "off")
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
        if not w.state(PERM_RESULT).startswith("CHECKING"):
            bad.append("Off with the flag on answers CHECKING (never ENDING)")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
        w.set(SCRIPT, "off")
        run(w, 3)
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
        if not w.state(PERM_RESULT).startswith("OK -"):
            bad.append("Off after a start proven not to have begun answers OK")
        # end to end: Off 1.5 s after the press, a 40 s transaction
        gpk, ppk = gd, pm
        w, ha, d = T.e2e_world([FPS, GATE, ppk, EVID, SESS, gpk, MSG])
        d.transaction_s = 40.0
        T.give_permission(ha, w)
        w.run_until(T.local("10:15"))
        run(w, 60)
        P0 = to_press(w, d)
        w.run_until(P0 + 1.5)
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
        w.run_until(T.local("13:30"))
        if len(d.end_presses) != 1 or w.state(ACTIVE) != "off":
            bad.append("end to end: Off 1.5 s after the press ends the run")
        r = gate_case("hold", -5.0, 40.0, guard=gd, perm=pm)
        if r["ends"] != 1 or r["verdicts"] != 1:
            bad.append("end to end: a hold set 5 s before the start ends the run once with one verdict")
        r = drop_case("off", guard=gd, perm=pm)
        if r["ends"] != 1:
            bad.append("end to end: an Off during a link drop in the start ends the run")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(ACTIVE, "unavailable")
        run(w, 5)
        w.set(HOLD, "held")
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        w.set(ENDS_AT, S.local_str(B + 3600))
        w.set(ACTIVE, "on")
        run(w, 5)                                  # the lease edge itself marks and judges: the minute tick's retry (round 5, FPD-22) would otherwise hide a missing edge mark
        if d.presses != 1:
            bad.append("a lease from unavailable after a press is marked")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        press(w)
        w.set(ACTIVE, "unavailable")
        run(w, 5)
        T.kill(w, "sensor.ecco_auto_boot_probe", "unavailable")
        w.set("sensor.ecco_auto_boot_probe", "up")
        w.set(HOLD, "held")
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        w.set(ENDS_AT, S.local_str(B + 3600))
        w.set(ACTIVE, "on")
        run(w, 90)
        if d.presses != 0 or not w.state(BOOKING).startswith("STARTED;"):
            bad.append("a restart after the press: the run is marked but a standing hold is not judged")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        w.set(FP_LAST, "STARTING - 3000W until 11:30")      # round 9 (D-11 a): the script's own result for this booking says that it pressed
        w.states[STARTBTN] = (S.local_str(B + 1.0), {})     # RSF3-2: a readable press time of the script's own press at the booked start (a silent change: no press event reaches the press mark) proves the press; only the rule under test keeps this BOOKED booking unmarked
        for _a in ha.automations:
            _a._last_states[STARTBTN] = w.states[STARTBTN]
        w.ctx_of[STARTBTN] = own_ctx(w)                 # round 11 (E-2): the stored context of the button still carries the script's own context id (the press was made by the script)
        w.set(ACTIVE, "unavailable")
        run(w, 5)
        w.set(HOLD, "held")
        w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
        w.set(ENDS_AT, S.local_str(B + 3600))
        w.set(ACTIVE, "on")
        run(w, 40)                                  # the minute tick tries a BOOKED mark again (RSF3-2), so only the lease edge is looked at here: stop before the next tick
        if d.presses != 0:
            bad.append("no press seen: a lease from unavailable is not the arranger's")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


ctl = battery()
check("control: the unmutated packages pass the whole battery", ctl == [], str(ctl))
GM = [
    ("the press is not marked by the button", "        entity_id: button.ecco_clock_dongle_start_free_power_charge_now\n        id: press", "        entity_id: button.ecco_clock_dongle_banana\n        id: press"),
    ("the press is not marked by the operation flag", "        entity_id: binary_sensor.ecco_clock_dongle_free_power_operation_in_progress\n        to: \"on\"\n        id: operation", "        entity_id: binary_sensor.ecco_clock_dongle_banana\n        to: \"on\"\n        id: operation"),
    ("any press counts, not only the start script's", "      - condition: state\n        entity_id: script.ecco_free_power_start_scheduled\n        state: \"on\"\n      - condition: state\n        entity_id: input_boolean.ecco_free_power_schedule_armed", "      - condition: state\n        entity_id: input_boolean.ecco_free_power_schedule_armed"),
    ("a press with the schedule disarmed is marked too", "      - condition: state\n        entity_id: input_boolean.ecco_free_power_schedule_armed\n        state: \"on\"\n      - condition: template\n        value_template: >-\n          {%- set b = states('input_text.ecco_auto_booking_free_power').split(';') -%}\n          {%- set o = ", "      - condition: template\n        value_template: >-\n          {%- set b = states('input_text.ecco_auto_booking_free_power').split(';') -%}\n          {%- set o = "),
    ("an owner's booking is marked too (the origin is not read)", "             and o | length == 6 and o[0] == 'AUTO' and (o[2] | int(0)) == bs\n", "\n"),
    ("a booking that is not BOOKED is marked too", "{{ b | length == 7 and b[0] == 'BOOKED' and bs > 0", "{{ b | length == 7 and bs > 0"),
    ("the schedule's own start need not be the booked start", "             and (as_timestamp(states('input_datetime.ecco_free_power_schedule_start'), 0) | int(0)) == bs\n", "\n"),
    ("a press long before the booked start is marked", "nowt >= bs - 30 and nowt <= bs + 900", "nowt <= bs + 900"),
    ("a press long after the booked start is marked", "nowt >= bs - 30 and nowt <= bs + 900", "nowt >= bs - 30"),
    ("a stale press time is marked", "             and (nowt - pr) <= 30 and (pr - nowt) <= 5 }}", "             and true }}"),
    ("a STARTING booking does not become STARTED at the lease start", "in_window and not foreign_seen and (proof_booked or proof_starting) }}\"", "in_window and not foreign_seen and proof_booked }}\""),
    ("the mark is lost with the origin record (the old rule)", "proof_starting: \"{{ b_status == 'STARTING' and own_press and not fp_rec_no_start }}\"", "proof_starting: \"{{ b_status == 'STARTING' and own_press and not fp_rec_no_start and o_auto }}\""),
    ("a start that ended with no lease stays STARTING", "        entity_id: script.ecco_free_power_start_scheduled\n        to: \"off\"\n        id: script_off", "        entity_id: script.ecco_free_power_start_scheduled\n        to: \"banana\"\n        id: script_off"),
    ("the revert also reverts while the lease cannot be read", "             and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') }}\n      - action: input_text.set_value", "             and not is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') }}\n      - action: input_text.set_value"),
    ("the revert also reverts while the operation flag is on", "             and is_state('binary_sensor.ecco_clock_dongle_free_power_operation_in_progress', 'off')\n             and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') }}\n      - action", "             and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') }}\n      - action"),
    ("a restart is only seen through the note the start automation leaves (the boot marker is ignored)", "(press_ts <= boot_ts or restart_seen)", "(restart_seen)"),
    ("the restart note is read for any booking (not compared with the booked start)", "== 'RESTART;' ~ b_start }}", "== 'RESTART;' ~ b_start or states('input_text.ecco_auto_guard_stop_reason_free_power').startswith('RESTART;') }}"),
    ("a lease from unavailable is never marked", "             or (trigger.id == 'lease' and states('input_text.ecco_auto_booking_free_power').startswith('STARTING;')) }}", "             or (false and states('input_text.ecco_auto_booking_free_power').startswith('STARTING;')) }}"),
    ("a lease from unavailable is marked with no press seen (any booking)", "             or (trigger.id == 'lease' and states('input_text.ecco_auto_booking_free_power').startswith('STARTING;')) }}", "             or (trigger.id == 'lease' and states('input_text.ecco_auto_booking_free_power').startswith(('STARTING;', 'BOOKED;'))) }}"),
]
for label, gk in T.mutants(GUARD_TEXT, GM):
    got = battery(guard=gk)
    check(f"guard mutant caught: {label}", bool(got), "the whole battery passed")
PM = [
    ("Off during a start answers a plain OK", "value_template: \"{{ states('input_text.ecco_auto_booking_free_power').startswith('STARTING;') }}\"", "value_template: \"{{ false and states('input_text.ecco_auto_booking_free_power').startswith('STARTING;') }}\""),
]
for label, pk in T.mutants(PERM_TEXT, PM):
    got = battery(perm=pk)
    check(f"permission mutant caught: {label}", bool(got), "the whole battery passed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the press identity of an automatic run:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the press identity of an automatic run checks passed")
