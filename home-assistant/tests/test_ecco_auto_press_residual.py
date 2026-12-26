"""Offline suite for the RESIDUAL MINOR FINDINGS of the proof-based identity of an automatic Free Power run (review findings FPD-20 to FPD-24, round 5, 26 Dec 2026):
home-assistant/packages/ecco_lease_guard_auto.yaml (the press mark, the lease mark), ecco_auto_permission.yaml (the Off answer), the model of the dongle in test_ecco_auto_support.py (the start and
end buttons) and the plain words of SAFETY.md and the contract. The big suite test_ecco_auto_press_proof.py (about 15 minutes) keeps proving the rules of round 4; this one is short and holds only what
round 5 added, so it can be run on its own.

WHAT THE RE-CHECK FOUND (all reproduced before the fix; each case below fails against the packages of round 4):
  FPD-20  a raw press of the dongle's own start button while the start script is still in its retry delay was taken for the script's own: the owner's run was marked STARTED and ended at once
  FPD-21  the Off answered ENDING for a run that nothing would end (an owner's own run after an automatic start that failed inside its transaction): the words were wrong, no notice followed
  FPD-22  the lease mark was tried once, at the lease edge, and needed a readable start-button time: a button that read unknown after a restart (or unavailable when the lease flag came back) left a run
          that could not be ended
  FPD-23  SAFETY.md said a hold or a lost setting is kept across a restart in the middle of a start; only an Off is
  FPD-24  the model of the link drop never made the start and end buttons unavailable, so the order in which the buttons and the lease flag come back was never tested

THE RULES NOW:
  [1] the model   the buttons go unavailable with the dongle and come back with the time of their last press (before the lease flag by default, after it in the other case); a press made while
                  the link is down changes nothing
  [2] FPD-20      a press made after the armed helper turned off is never the script's: the owner's run is left alone; the script's own press followed by an Off is still ended once
  [3] FPD-21      while the booking says STARTING and the lease already reads on, the Off answer says CHECKING (not ENDING): it is ended within a minute if it is proved to be ECCO's, otherwise left alone
  [4] FPD-22/24   the mark is retried on the minute tick; an unreadable button in a start that a restart interrupted is the script's; both orders of the link coming back are ended once on an Off
  [5] FPD-23      an Off before a restart is kept (ended once); a hold before the restart is not (the run is marked, not ended), a hold set again afterwards ends it; the words say so
  [6] P96SF-1/2/4 (round 6, 26 Dec 2026, independent review of the round-5 rules; both chains were reproduced in this simulator and fail against the round-5 guard): an owner's own run after an
                  automatic start that failed inside its transaction is never taken for ECCO's, whether the start button's time is lost by a restart (unknown or unavailable), comes back readable
                  after a restart (the script and the armed helper then count from the restart) or the lease flag comes back before the buttons after a short link drop; the guard remembers the
                  rejected lease (FOREIGN note) and tells the owner once; a mark made at the minute tick judges the price at once
  [7] round 7     (26 Dec 2026, review findings SF2-R1 to SF2-R6; every chain was reproduced in this simulator against the packages of round 6 and the new cases fail against them) the owner's own press
                  is written down AT THE PRESS (automation ecco_lease_guard_auto_press_foreign), so a link drop before the lease flag was ever read cannot make his run look like the script's; the press
                  TIME decides (after the script finished, after the armed helper turned off, or later than the script presses), the origin record alone never does; the notice has two wordings
  [8] mutation    in-memory mutants of the two packages and of the model, each caught (round 6 adds the three survivors of the review, P96SF-5: a late mark outside the booking window, a restart note of
                  any booking, an owner's booking with an unreadable start button; round 7 adds the seven survivors of the second review, D-7, and a mutant for each new rule)

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_ecco_auto_support as T  # noqa: E402
from test_ecco_auto_support import OWNER, S, check, call, new_world, run  # noqa: E402

GUARD_TEXT, GUARD = T.load_pkg("ecco_lease_guard_auto.yaml")
PERM_TEXT, PERM = T.load_pkg("ecco_auto_permission.yaml")
_E, EVID = T.load_pkg("ecco_auto_evidence.yaml")
_S, SESS = T.load_pkg("ecco_auto_sessions.yaml")
_A, GATE = T.load_pkg("ecco_schedule_gate.yaml")
_F, FPS = T.load_pkg("ecco_free_power_schedule.yaml")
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
UNPROVEN = "ecco_lease_guard_auto_unproven"
D0 = S.parse_local("2026-12-28 13:00:00")
B = S.parse_local("2026-12-28 10:30:00")          # the booked start of the unit worlds
ALL_PKGS = [FPS, GATE, PERM, EVID, SESS, GUARD, MSG]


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


def lease_on_t(w):
    on = [h[0] for h in w.history if h[1] == ACTIVE and h[2] == "on"]
    return on[0] if on else None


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


def owner_start(w, d, at, bound=6):
    """The owner's own Free Power start (stage, arm, press the dongle's own start button) at `at`; retried a bounded number of times if the dongle's gate refuses it."""
    state = {"n": 0}

    def go():
        state["n"] += 1
        w.service_handlers["switch.turn_on"](S.E_ARM, {})
        w.after(1.0, lambda: w.service_handlers["button.press"](S.E_PRESS, {}))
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


PKG_LIST = [FPS, GATE, PERM, EVID, SESS, GUARD, MSG]


# ===========================================================================================================================
print("[1] the model of the link drop (FPD-24): the start and end buttons go unavailable with the dongle and come back with their last press time")
w, ha, d = eworld(6.0)
P0 = to_press(w, d)
t_a, t_b = P0 + 3.0, P0 + 9.0
d.set_offline(t_a, t_b)
w.run_until(t_a - 0.5)
check("(setup) before the drop both buttons read normally: the start button holds its press time, the End button was never pressed", w.state(STARTBTN) == S.local_str(P0) and w.state(ENDBTN) == "unknown", f"{w.state(STARTBTN)} {w.state(ENDBTN)}")
w.run_until(t_a + 1.0)
check("during the drop both buttons read unavailable, like every entity of the device", w.state(STARTBTN) == "unavailable" and w.state(ENDBTN) == "unavailable" and w.state(ACTIVE) == "unavailable", f"{w.state(STARTBTN)} {w.state(ENDBTN)} {w.state(ACTIVE)}")
w.service_handlers["button.press"](S.E_PRESS, {})
w.service_handlers["button.press"](ENDBTN, {})
check("a press made while the link is down changes nothing (Home Assistant skips a service call to an unavailable entity): the start button stays unavailable, no End press is counted",
      w.state(STARTBTN) == "unavailable" and w.state(ENDBTN) == "unavailable" and d.end_presses == [] and len(d.end_ignored) == 1 and d.button_last[S.E_PRESS] == P0, f"{w.state(STARTBTN)} {d.end_presses} {d.end_ignored}")
w.run_until(t_b + 0.5)
check("the buttons come back with the time of their last press (the start button's is the first press; the End button reads unknown, never pressed)", w.state(STARTBTN) == S.local_str(P0) and w.state(ENDBTN) == "unknown", f"{w.state(STARTBTN)} {w.state(ENDBTN)}")
w, ha, d = eworld(6.0)
P0 = to_press(w, d)
d.set_offline(P0 + 3.0, P0 + 9.0, buttons_late=3.0)
order = []
w.run_until(P0 + 9.5)
order.append((w.state(ACTIVE), w.state(STARTBTN)))
w.run_until(P0 + 13.0)
order.append((w.state(ACTIVE), w.state(STARTBTN)))
check("buttons_late: the lease flag reads on while the start button still reads unavailable, and the button comes back three seconds later with its press time",
      order == [("on", "unavailable"), ("on", S.local_str(P0))], str(order))


# ===========================================================================================================================
print("[2] a press made after the armed helper turned off is never the script's (FPD-20)")


def late_attempt(owner_at, tx=6.0, pkgs=None, attempts=1):
    """A transient refusal (the dongle's clock is not valid) is retried by the start script; after the `attempts`-th refused attempt (P0) the owner taps Off 3 s later, the dongle is fine again from
    3.5 s, and the owner presses the dongle's own start button (stage, arm, press) at P0 + owner_at + 1 s, while the start script is still in its retry delay."""
    w, ha, d = T.e2e_world(pkgs or ALL_PKGS)
    d.transaction_s = tx
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    w.run_until(D0 - 5.0)
    d.flags["ntp_bad"] = True
    to_press(w, d)
    n = 0
    while len(d.press_log) < attempts:
        w.run_until(w.t + 0.25)
        n += 1
        if n > 4000:
            raise AssertionError("the start script did not make the attempts")
    P0 = d.press_log[attempts - 1]
    w.run_until(P0 + 3.0)
    off(ha, w)
    w.run_until(P0 + 3.5)
    d.flags["ntp_bad"] = False
    seen = {}
    owner_start(w, d, P0 + owner_at)
    w.at(P0 + owner_at + 1.2, lambda: seen.setdefault("script", w.state(SCRIPT)))
    w.run_until(P0 + owner_at + 70.0)
    w.set(HOLD, "held")                              # a reason that WOULD end an arranger's run (the permission is off already)
    w.run_until(T.local("13:30"))
    return dict(w=w, ha=ha, d=d, ends=len(d.end_presses), hist=status_path(w), booking=w.state(BOOKING), lease=lease_on_t(w), starts=d.successes, script_at_press=seen.get("script"))


for owner_at, attempts in ((4.0, 1), (4.3, 1), (4.0, 10)):
    r = late_attempt(owner_at, attempts=attempts)
    tag = f"[refused attempt number {attempts}, Off at +3 s, the owner presses the dongle's own start button {owner_at + 1:g} s after the attempt]"
    check(f"{tag} (setup) the owner's run really started, the Off had been tapped before his press, and the start script was still running when he pressed", r["lease"] is not None and r["starts"] == 1 and r["script_at_press"] == "on", f"{r['lease']} {r['starts']} {r['script_at_press']} {r['hist']}")
    check(f"{tag} the owner's run is NOT marked STARTED (the press came after the armed helper turned off)", "STARTED" not in r["hist"], f"{r['hist']} {r['booking']}")
    check(f"{tag} the guard presses nothing on the owner's run, although the permission is off and a hold is set", r["ends"] == 0 and r["w"].state(ACTIVE) == "on", f"{r['ends']} {r['w'].state(ACTIVE)}")
# control: the script's OWN press, then an Off 3 s later, is still ended once (the armed-off rule never takes the script's own press away)
for tx in (6.0, 40.0):
    w, ha, d = eworld(tx)
    P0 = to_press(w, d)
    w.run_until(P0 + 3.0)
    ans = off(ha, w)
    w.run_until(T.local("13:30"))
    t0 = lease_on_t(w)
    check(f"[control, tx {tx:g} s] the script's own press followed by an Off 3 s later: marked STARTED, End pressed once after the lease came on, the run is over, the Off answered ENDING",
          "STARTED" in status_path(w) and len([t for t in d.end_presses if t0 is not None and t >= t0]) == 1 and w.state(ACTIVE) == "off" and ans.startswith("ENDING"), f"{status_path(w)} {d.end_presses} {w.state(ACTIVE)} {ans}")


# ===========================================================================================================================
print("[3] the Off answer for a run that nothing will end (FPD-21)")


def failed_transaction_then_owner(owner_at=40.0, off_at=200.0, tx=6.0, pkgs=None):
    """The automatic start fails inside its transaction (the inverter snapshot could not be captured: the mark stays STARTING, the firmware can start late), the owner starts his own run `owner_at`
    seconds after the press and taps Off at `off_at`."""
    w, ha, d = T.e2e_world(pkgs or ALL_PKGS)
    d.transaction_s = tx
    d.outcome = "capture_failed"
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    P0 = to_press(w, d)
    w.at(P0 + owner_at - 10.0, lambda: setattr(d, "outcome", "ok"))
    owner_start(w, d, P0 + owner_at)
    w.run_until(P0 + off_at)
    state_at_off = (w.state(BOOKING).split(";")[0], w.state(ACTIVE))
    ans = off(ha, w)
    w.run_until(T.local("13:30"))
    return dict(w=w, ha=ha, d=d, ans=ans, at_off=state_at_off, ends=len(d.end_presses), hist=status_path(w), starts=d.successes)


r = failed_transaction_then_owner()
check("(setup) the automatic start failed inside its transaction, the owner's own run is going on, and the booking still says STARTING when he taps Off", r["starts"] == 1 and r["at_off"] == ("STARTING", "on") and "STARTED" not in r["hist"], f"{r['starts']} {r['at_off']} {r['hist']}")
check("the Off answer does NOT say ENDING (nothing will end this run): it says CHECKING, that the run is ended within a minute only if it is proved to be ECCO's, and names the End button",
      not r["ans"].startswith("ENDING") and r["ans"].startswith("CHECKING") and "within a minute" in r["ans"] and "END FREE POWER - RESTORE NOW" in r["ans"] and len(r["ans"]) <= 255, r["ans"])
check("the owner's run is left alone: no End press, still active at 13:30, never marked STARTED", r["ends"] == 0 and r["w"].state(ACTIVE) == "on" and "STARTED" not in r["hist"], f"{r['ends']} {r['w'].state(ACTIVE)} {r['hist']}")


def uworld(status="STARTING", origin="auto", fp_start=B, source="PRICE", t_after=1.0, guard=None, perm_pkg=None):
    """A booked run at 10:30 (booking record, origin record, the schedule's own start), the start script running, the clock 1 s after the booked start (the unit world of the proof suite)."""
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


def lease_on(w, op="off"):
    w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
    w.set(OPFLAG, op)
    w.set(ENDS_AT, S.local_str(B + 3600))
    w.set(ACTIVE, "on")
    run(w, 30)


def pressed(w):
    w.set(STARTBTN, S.local_str(w.t))
    run(w, 1)


def off_answer(label, want, status="STARTING", origin="auto", step=None):
    w, ha, d = uworld(status=status, origin=origin)
    if step is not None:
        step(w)
    ans = off(ha, w)
    check(f"Off answer, {label}: {want}", ans.startswith(want), ans)


def s_unmarked_lease(w):
    pressed(w)
    w.set(SCRIPT, "off")
    run(w, 20)
    lease_on(w)


def s_script_off(w):
    pressed(w)
    w.set(SCRIPT, "off")
    run(w, 5)


def s_link_down(w):
    pressed(w)
    w.set(SCRIPT, "off")
    w.set(ACTIVE, "unavailable")
    run(w, 5)


off_answer("STARTING, the lease flag reads on and the guard did not mark it (an owner's booking)", "CHECKING", origin="owner", step=s_unmarked_lease)
off_answer("STARTING, the lease flag reads off (the start may be under way)", "ENDING", step=s_script_off)
off_answer("STARTING, the lease flag cannot be read (a link drop in the start)", "ENDING", step=s_link_down)
off_answer("STARTED, the lease flag reads on (marked by the guard at once)", "ENDING", step=s_unmarked_lease)
off_answer("BOOKED, nothing pressed", "OK - the Free Power permission is OFF", status="BOOKED")
w, ha, d = uworld(origin="owner")
pressed(w)
w.set(SCRIPT, "off")
run(w, 20)
lease_on(w)
off(ha, w)
w.set(HOLD, "held")
run(w, 180)
check("an unmarked run that the Off answered CHECKING is left alone for good: nothing is pressed, not even with a hold set and the permission off", d.presses == 0 and w.state(BOOKING).startswith("STARTING;"), f"{d.presses} {w.state(BOOKING)}")


# ===========================================================================================================================
print("[4] the mark is retried, and an unreadable start button after a restart (FPD-22), in both orders of the link coming back (FPD-24)")


def link_drop_case(late, cause="off", tx=6.0, drop=(3.0, 9.0), cause_at=30.0, pkgs=None):
    """The dongle's link drops 3 s after the press and comes back at 9 s; the lease flag comes back at 9 s, the buttons just before it (late=None) or `late` seconds after it. The owner taps Off at +30 s."""
    w, ha, d = eworld(tx, pkgs=pkgs)
    P0 = to_press(w, d)
    d.set_offline(P0 + drop[0], P0 + drop[1], buttons_late=late)
    w.run_until(P0 + cause_at)
    ans = ""
    if cause == "off":
        ans = off(ha, w)
    elif cause == "hold":
        w.set(HOLD, "held")
    w.run_until(T.local("14:10") if cause is None else T.local("13:30"))
    run(w, 200)
    t0 = lease_on_t(w)
    return dict(w=w, ha=ha, d=d, ans=ans, ends=len(d.end_presses), after=len([t for t in d.end_presses if t0 is not None and t >= t0]), active=w.state(ACTIVE), hist=status_path(w), booking=w.state(BOOKING))


for late in (None, 4.0, 25.0):
    for cause in ("off", "hold"):
        r = link_drop_case(late, cause)
        tag = f"[link drop 3 to 9 s after the press, buttons back {'before the lease flag' if late is None else str(late) + ' s after it'}, {cause} at +30 s]"
        check(f"{tag} the run is marked STARTED (at the lease edge, or at the next minute tick when the start button could not be read at the edge)", "STARTED" in r["hist"], str(r["hist"]))
        check(f"{tag} End & Restore Now is pressed exactly once, after the lease came on, and the run is over", r["after"] == 1 and r["ends"] == 1 and r["active"] == "off", f"{r['ends']} {r['after']} {r['active']}")
r = link_drop_case(4.0, "off")
check("[buttons back after the lease flag, Off at +30 s] the Off answer is honest about the run being checked: CHECKING (it is ended at the next minute tick), never a promise that was not kept", r["ans"].startswith("CHECKING") or r["ans"].startswith("ENDING"), r["ans"])
r = link_drop_case(4.0, None)
check("[buttons back after the lease flag, nothing else wrong] the late mark ends nothing by itself: no End press, the run is judged when it ends", r["ends"] == 0 and "STARTED" in r["hist"] and r["booking"].startswith("JUDGED;"), f"{r['ends']} {r['hist']} {r['booking']}")


def restart_unknown_case(cause, cause_at, tx=40.0, button="unknown", pkgs=None):
    """A restart 6 s into a start; Home Assistant has lost the start button's time (it reads unknown or unavailable from the restart on)."""
    w, ha, d = eworld(tx, pkgs=pkgs)
    P0 = to_press(w, d)
    d.set_offline(P0 + 6.0, P0 + 16.5)
    w.run_until(P0 + 6.0)
    ha2 = restart(w, ha, pkgs or PKG_LIST, 10.0)
    w.at(P0 + 17.0, lambda: w.set(STARTBTN, button))
    w.run_until(P0 + cause_at)
    ans = ""
    if cause == "off":
        ans = off(ha2, w)
    elif cause == "hold":
        w.set(HOLD, "held")
    w.run_until(T.local("14:10") if cause is None else T.local("13:30"))
    run(w, 200)
    t0 = lease_on_t(w)
    return dict(w=w, ha=ha2, d=d, ans=ans, ends=len(d.end_presses), after=len([t for t in d.end_presses if t0 is not None and t >= t0]), active=w.state(ACTIVE), hist=status_path(w), booking=w.state(BOOKING))


for button in ("unknown", "unavailable"):
    for cause, cause_at in (("off", 60.0), ("off", 20.0), ("hold", 80.0)):
        r = restart_unknown_case(cause, cause_at, button=button)
        tag = f"[restart 6 s into the start, the start button reads {button} afterwards, {cause} at +{cause_at:g} s]"
        check(f"{tag} the run is NOT marked STARTED: a start button whose time cannot be read never proves who pressed it, whatever the restart note says (decision D-10, RSF3-1)", "STARTED" not in r["hist"] and r["booking"].startswith("STARTING;"), f"{r['hist']} {r['booking']}")
        check(f"{tag} nothing is pressed (no End press) and the run goes on", r["ends"] == 0 and r["active"] == "on", f"{r['ends']} {r['active']}")
        check(f"{tag} the owner is told that ECCO cannot prove yet that it started the run (it looks again every minute)",
              UNPROVEN in r["w"].notifications and "cannot prove yet" in r["w"].notifications[UNPROVEN]["message"] and "looks again every minute" in r["w"].notifications[UNPROVEN]["message"], str(list(r["w"].notifications)))
r = restart_unknown_case(None, 0.0)
check("[restart 6 s into the start, the start button reads unknown, nothing else wrong] a restart ends nothing by itself and an unreadable time marks nothing: no End press, never marked STARTED", r["ends"] == 0 and "STARTED" not in r["hist"] and r["booking"].startswith("STARTING;"), f"{r['ends']} {r['hist']} {r['booking']}")
# an unreadable button WITHOUT a restart note and an owner's booking are never taken for the script's
w, ha, d = uworld(origin="owner")
w.set(STARTBTN, "unknown")
w.set(SCRIPT, "off")
run(w, 20)
w.set("input_text.ecco_auto_guard_stop_reason_free_power", f"RESTART;{int(B)}")
lease_on(w)
w.set(HOLD, "held")
run(w, 150)
check("an unreadable start button and a restart note, but the origin record says OWNER: never taken for the script's, nothing pressed", w.state(BOOKING).startswith("STARTING;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = uworld()
w.set(STARTBTN, "unknown")
w.set(SCRIPT, "off")
run(w, 20)
lease_on(w)
w.set(HOLD, "held")
run(w, 150)
check("an unreadable start button with NO restart note (no restart in this start) is not taken for the script's: not marked at the edge or at a tick, nothing pressed", w.state(BOOKING).startswith("STARTING;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = uworld()
pressed(w)
w.set(SCRIPT, "off")
run(w, 20)
w.set(ACTIVE, "unavailable")                       # the lease flag first reads on later, from unavailable; the button is readable: marked at the edge as before
w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
w.set(ENDS_AT, S.local_str(B + 3600))
w.set(ACTIVE, "on")
run(w, 5)
check("a readable press: the lease is marked at the edge, with no need of the tick", w.state(BOOKING).startswith("STARTED;"), w.state(BOOKING))
w, ha, d = uworld()
pressed(w)
w.set(SCRIPT, "off")
run(w, 20)
w.set(STARTBTN, "unavailable")                      # the button cannot be read at the lease edge ...
lease_on(w)
check("(setup) the button was unavailable at the lease edge: not marked at the edge", w.state(BOOKING).startswith("STARTING;"), w.state(BOOKING))
w.set(HOLD, "held")                                  # ... a hold is set meanwhile (it came before the mark: judged at the late mark) ...
w.set(STARTBTN, S.local_str(B + 1.0))               # ... and the button comes back with its time
w.run_until(w.t + 75.0)
check("a mark at the minute tick judges the standing reasons as the lease edge does: the hold set while the run was unmarked ends it once", w.state(BOOKING).startswith("STARTED;") and d.presses == 1, f"{w.state(BOOKING)} {d.presses}")


# ===========================================================================================================================
print("[5] what a restart in the middle of a start keeps (FPD-23): an Off, not a hold")


def restart_kept_case(cause, restart_at=6.0, cause_at=3.0, tx=40.0, pkgs=None):
    """Home Assistant restarts `restart_at` s into the start; the Off (or the hold) comes `cause_at` s into the start, BEFORE the restart."""
    w, ha, d = eworld(tx, pkgs=pkgs)
    P0 = to_press(w, d)
    d.set_offline(P0 + restart_at, P0 + 16.5)
    w.run_until(P0 + cause_at)
    ans = ""
    if cause == "off":
        ans = off(ha, w)
    elif cause == "hold":
        w.set(HOLD, "held")
    w.run_until(P0 + restart_at)
    ha2 = restart(w, ha, pkgs or PKG_LIST, 10.0)
    w.run_until(P0 + 120.0)
    mid = (w.state(BOOKING).split(";")[0], len(d.end_presses))
    return dict(w=w, ha=ha2, d=d, ans=ans, P0=P0, mid=mid, ends=len(d.end_presses), hist=status_path(w), active=w.state(ACTIVE))


r = restart_kept_case("off")
w_off = r["w"]
w_off.run_until(T.local("13:30"))
t0 = lease_on_t(w_off)
check("an Off tapped 3 s into a start and a restart at 6 s: the Off is kept: the run is marked and ended once after the lease came on", "STARTED" in status_path(w_off) and r["ans"].startswith("ENDING")
      and len([t for t in r["d"].end_presses if t0 is not None and t >= t0]) == 1 and w_off.state(ACTIVE) == "off", f"{status_path(w_off)} {r['ans']} {r['d'].end_presses} {w_off.state(ACTIVE)}")
r = restart_kept_case("hold")
w_h = r["w"]
check("a hold set 3 s into a start and a restart at 6 s: the hold is NOT kept: the run is marked STARTED but nothing ends it (no End press), and it is still active well after the lease came on",
      "STARTED" in r["hist"] and r["ends"] == 0 and r["active"] == "on" and w_h.state(HOLD) == "held", f"{r['hist']} {r['ends']} {r['active']}")
w_h.set(HOLD, "clear")
run(w_h, 5)
w_h.set(HOLD, "held")                                # set again after the mark: a change to held is acted on
w_h.run_until(T.local("13:30"))
check("the same hold set again after the run was marked ends it once (what the words tell the owner to do)", len(r["d"].end_presses) == 1 and w_h.state(ACTIVE) == "off", f"{r['d'].end_presses} {w_h.state(ACTIVE)}")
SAFETY = " ".join((T.ROOT / "SAFETY.md").read_text(encoding="utf-8").split())
CONTRACT = " ".join((T.ROOT / "docs" / "intelligence" / "INTELLIGENCE_FOUNDATION_CONTRACT.md").read_text(encoding="utf-8").split())
GUARD_HDR = " ".join(line.lstrip("#").strip() for line in GUARD_TEXT.splitlines() if line.startswith("#"))
check("SAFETY.md says plainly that a restart keeps an Off but not a hold or a lost setting that came before it, and what to do",
      "an Off is kept across a restart" in SAFETY and "a hold or a lost setting that came before the restart is not" in SAFETY and "set it again or tap Off" in SAFETY, "")
check("SAFETY.md no longer promises that a hold or lost setting survives a restart in the middle of a start", "even if the dongle's readings are late or Home Assistant restarts in the middle of the start: ECCO keeps the run as its own" not in SAFETY, "")
check("the contract and the guard header say the same (an Off is kept, a hold or lost setting before the restart is not)", "an Off is kept across a restart" in CONTRACT and "a hold or a lost setting that came before the restart is not" in CONTRACT
      and "a Home Assistant restart in the middle of a start keeps an OFF" in GUARD_HDR and "does NOT keep a hold or a lost setting that came BEFORE the restart" in GUARD_HDR, "")
check("SAFETY.md names the raw start button case of FPD-20 and the Off answer of FPD-21", "raw start button" in SAFETY and "CHECKING" in SAFETY, "")
check("SAFETY.md names the owner's own run after a failed automatic start (written down at his press; also after a restart or a lost link, where an unreadable time is no proof), the two wordings of the notice and the dongle's protections in the notice (P96SF-3, SF2-R3, SF2-R4, RSF3-5)",
      "ECCO writes down the moment you press the start button yourself" in SAFETY and "an unreadable time is no proof" in SAFETY
      and "ECCO leaves the run alone" in SAFETY and "ECCO cannot prove yet that it started the run, looks again every minute" in SAFETY and "ECCO was restarting at the moment" not in SAFETY
      and "the dongle's own timer, dead-man switch and import ceiling guard still protect that run, whoever started it" in SAFETY
      and "never takes that run for its own again" not in SAFETY and "before ECCO has seen your run begin" not in SAFETY, "")
check("[RSF3-3, D-10(b)] SAFETY.md, the guard header and the contract keep two things apart: the dongle's own protective stops (named), and the automatic ending by the guard for its five reasons only on proof; they state the plain cost",
      "Two different things are kept apart here" in SAFETY and "its import ceiling guard, its independent safety stop and your own End Free Power - Restore Now button" in SAFETY and "five reasons only" in SAFETY
      and "only when it can prove that it started that run" in SAFETY and "for any run it cannot prove it presses nothing, keeps looking and tells you" in SAFETY
      and "ECCO will not end that run by itself for those five reasons" in SAFETY and "the dongle's own protective stops above still end it" in SAFETY
      and "TWO DIFFERENT THINGS, KEPT APART" in GUARD_HDR and "THE DONGLE'S OWN PROTECTIVE STOPS: its lease timer, its dead-man switch" in GUARD_HDR and "its import ceiling guard, its independent F4 stop and the owner's own End" in GUARD_HDR
      and "AUTOMATIC ENDING BY THIS GUARD, for its five reasons below" in GUARD_HDR and "ONLY to a run this guard can PROVE ECCO started" in GUARD_HDR
      and "THE PLAIN COST: if the start-button time of ECCO's own run can never be read" in GUARD_HDR and "this guard will not end that run by itself for those five reasons" in GUARD_HDR
      and "Two different things are kept apart" in CONTRACT and "it happens ONLY to a run the guard can PROVE ECCO started" in CONTRACT and "ECCO will not end that run by itself for those five reasons" in CONTRACT, "")
check("[RSF3-1, RSF3-2, D-10(a)] the guard header and the contract say that an unreadable start-button time NEVER marks a run as ECCO's, also after a restart, and that a BOOKED booking needs the readable press time too",
      "NEVER marks a run as ECCO's, also not after a restart whose note names this booking" in GUARD_HDR and "An unreadable start-button time is NEVER proof" in GUARD_HDR and "a BOOKED booking (a press the press mark never saw) needs the same readable time" in GUARD_HDR
      and "never counts as the script's press (round 8, decision D-10" in CONTRACT and "a BOOKED booking" in CONTRACT and "is marked at the lease edge only when the readable press time proves the script's own press" in CONTRACT, "")
check("[RSF3-6] the raw start button while the start script retries is named as the ONE exception to the proof rule in SAFETY.md, the guard header and the contract, and the absolute sentence says so",
      "the one named exception to the proof rule" in SAFETY and "(one named exception below)" in SAFETY
      and "THE ONE NAMED EXCEPTION TO \"ONLY ON PROOF\"" in GUARD_HDR and "the proof can be wrong" in GUARD_HDR and "recorded as an accepted exception" in GUARD_HDR
      and "the one named exception to the proof rule" in CONTRACT and "named exception to the proof rule" in CONTRACT, "")
check("[RSF3-3, RSF3-4] decision D-3 and its words are gone: no OPEN ON PURPOSE paragraph about an owner run that may be ended, no 'ending a run is the safe direction', no unreadable button accepted in one case",
      all("decision D-3" not in x and "(D-3)" not in x for x in (SAFETY, CONTRACT, GUARD_TEXT, PERM_TEXT)) and "OPEN ON PURPOSE (SF2-R2" not in GUARD_HDR
      and all("safe direction" not in x.lower() for x in (SAFETY, CONTRACT, GUARD_HDR))
      and "Home Assistant was restarting at the moment you pressed the start button yourself" not in SAFETY and "may be ended; his settings are put back" not in CONTRACT
      and "is accepted only in the one case above" not in GUARD_HDR and "the press is taken to be the start script's own" not in GUARD_HDR
      and "press_unread_ours" not in GUARD_TEXT.replace("press_unread_ours is gone", ""), "")
check("SAFETY.md, the guard header and the contract say the dead-man in plain words (a safety stop that works by itself when contact is lost) and no text of the owner's says 'dead-man and restore' any more",
      "dead-man switch (a safety stop that works by itself when contact is lost)" in SAFETY and "dead-man switch (a safety stop that works by itself when contact is lost)" in GUARD_HDR and "dead-man and restore" not in SAFETY and "dead-man and restore" not in GUARD_TEXT, "")
check("the guard header and the contract name the round-7 rules: the note at the press, the press time as the evidence, the two wordings, and the round-8 decision D-10",
      "A press that was NOT the script's is written down THE MOMENT IT IS MADE" in GUARD_HDR and "ecco_lease_guard_auto_press_foreign" in GUARD_HDR and "The press time ITSELF must show" in GUARD_HDR
      and "Round 7 (26 Dec 2026" in CONTRACT and "ecco_lease_guard_auto_press_foreign" in CONTRACT and "cannot prove yet that it started the run, looks again every minute" in CONTRACT
      and "Round 8 (26 Dec 2026" in CONTRACT and "decision D-10" in GUARD_HDR and "decision D-10" in CONTRACT, "")
PERM_HDR = " ".join(line.strip().lstrip("#").strip() for line in PERM_TEXT.splitlines() if line.lstrip().startswith("#"))
check("the comments of the Off script no longer say that nothing will end a run the guard could not prove: they say the guard looks again at its next minute tick, ends the run only on proof and otherwise tells the owner in a notice (P96SF-3)",
      "Nothing is pending and nothing will end it" not in PERM_HDR and "looks again at its next minute tick" in PERM_HDR and "looks again at every minute tick" in PERM_HDR and "tells the owner in a notice" in PERM_HDR, "")


# ===========================================================================================================================
print("[6] an owner's own run is never taken for ECCO's, and never left alone silently (P96SF-1, P96SF-2); a tick mark judges the price (P96SF-4)")
def restart_real(w, ha, pkgs, down_for=10.0):
    """restart(), and the entities Home Assistant creates again at a start get that start as their last change (the start script, the armed helper): the older tests keep the old time, which
    flatters the guard (a press from before the restart is then never later than the script's last change). Used where the difference matters."""
    ha2 = restart(w, ha, pkgs, down_for)
    w.changed_at[SCRIPT] = w.t
    w.changed_at[FP_ARMED] = w.t
    return ha2


def creates(w, after=0.0):
    return [x for x in w.notification_log if x[1] == "create" and x[2] == UNPROVEN and x[0] > after]


def owner_run_after_restart(pkgs=None, button="unknown", real=False, tx=6.0, owner_at=60.0, off_at=300.0, hold=True):
    """P96SF-1 (the chain of the review, reproduced): the automatic start fails inside its transaction (the booking stays STARTING), the owner starts his own run `owner_at` s after the press, taps Off
    at `off_at` (the answer says CHECKING), then Home Assistant restarts while the link is down and the start button's time is lost (`button` unknown or unavailable; `readable`: it comes back with the
    owner's press time). A hold is set later (a reason that would end an arranger's run)."""
    w, ha, d = eworld(tx, pkgs=pkgs)
    d.outcome = "capture_failed"
    P0 = to_press(w, d)
    w.at(P0 + owner_at - 10.0, lambda: setattr(d, "outcome", "ok"))
    owner_start(w, d, P0 + owner_at)
    w.run_until(P0 + off_at)
    at_off = (w.state(BOOKING).split(";")[0], w.state(ACTIVE))
    ans = off(ha, w)
    R = w.t + 30.0
    d.set_offline(R, R + 16.5)
    w.run_until(R)
    if button != "readable":
        d.button_last[S.E_PRESS] = None
    ha2 = (restart_real if real else restart)(w, ha, pkgs or PKG_LIST, 10.0)
    if button == "unavailable":
        w.at(R + 17.0, lambda: w.set(STARTBTN, "unavailable"))
    w.run_until(R + 140.0)
    if hold:
        w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    return dict(w=w, ha=ha2, d=d, R=R, at_off=at_off, ans=ans, ends=len(d.end_presses), hist=status_path(w), active=w.state(ACTIVE), booking=w.state(BOOKING), reason=w.state(REASON), starts=d.successes)


def owner_run_after_drop(pkgs=None, late=4.0, tx=6.0, owner_at=60.0, drop=(150.0, 160.0), hold_at=200.0):
    """P96SF-2 (the chain of the review, reproduced): Home Assistant restarts 3 s into an automatic start that then fails inside its transaction, the owner starts his own run, and a short link drop
    follows in which the lease flag comes back `late` s BEFORE the buttons (None: the buttons first). A hold is set after it."""
    w, ha, d = eworld(tx, pkgs=pkgs)
    d.outcome = "capture_failed"
    P0 = to_press(w, d)
    w.run_until(P0 + 3.0)
    ha2 = restart(w, ha, pkgs or PKG_LIST, 10.0)
    w.at(P0 + owner_at - 10.0, lambda: setattr(d, "outcome", "ok"))
    owner_start(w, d, P0 + owner_at)
    d.set_offline(P0 + drop[0], P0 + drop[1], buttons_late=late)
    w.run_until(P0 + hold_at)
    w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    return dict(w=w, ha=ha2, d=d, P0=P0, drop=drop, ends=len(d.end_presses), hist=status_path(w), active=w.state(ACTIVE), booking=w.state(BOOKING), reason=w.state(REASON), starts=d.successes)


for button, real in (("unknown", False), ("unavailable", False), ("readable", True)):
    r = owner_run_after_restart(button=button, real=real)
    tag = f"[owner's own run after a failed automatic start, Off, then a restart with the link down; the start button reads {button}{' (the start script and the armed helper count from the restart)' if real else ''}]"
    check(f"{tag} (setup) the automatic start failed in its transaction, the owner's own run is going on, the booking still said STARTING when he tapped Off, and the Off answered CHECKING",
          r["starts"] == 1 and r["at_off"] == ("STARTING", "on") and r["ans"].startswith("CHECKING"), f"{r['starts']} {r['at_off']} {r['ans'][:30]}")
    check(f"{tag} the owner's run is NOT marked STARTED and no End is pressed, although the permission is off and a hold is set", "STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on", f"{r['hist']} {r['ends']} {r['active']}")
    check(f"{tag} the guard remembers that this booking's lease was not the script's (the note FOREIGN with the booked start), through the restart", r["reason"] == f"FOREIGN;{int(D0)}" and r["booking"].startswith("STARTING;"), f"{r['reason']} {r['booking']}")
    check(f"{tag} the owner is told once (a notice that ECCO cannot prove it started the run and leaves it alone), not every minute", UNPROVEN in r["w"].notifications and len(creates(r["w"], r["R"] + 140.0)) == 0 and len(creates(r["w"])) == 2,
          f"{list(r['w'].notifications)} {len(creates(r['w']))} {len(creates(r['w'], r['R'] + 140.0))}")
r = owner_run_after_restart(hold=False)
r["w"].run_until(T.local("14:10"))
check("[owner's own run, lost button time] the notice is dismissed when the run is over (the lease ended on its own)", UNPROVEN not in r["w"].notifications and r["w"].state(ACTIVE) == "off" and r["ends"] == 0, f"{list(r['w'].notifications)} {r['w'].state(ACTIVE)} {r['ends']}")
for late in (4.0, None):
    r = owner_run_after_drop(late=late)
    tag = f"[restart 3 s into an automatic start that fails, the owner's own run at 60 s, a short link drop, {'the lease flag back 4 s before the buttons' if late else 'the buttons back first'}, a hold at +200 s]"
    check(f"{tag} (setup) the owner's run is going on and the booking still says STARTING", r["starts"] == 1 and r["active"] == "on" and r["booking"].startswith("STARTING;"), f"{r['starts']} {r['active']} {r['booking']}")
    check(f"{tag} the owner's run is NOT marked STARTED and no End is pressed", "STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on", f"{r['hist']} {r['ends']} {r['active']}")
    check(f"{tag} the guard remembers the rejected lease and the owner gets the notice", r["reason"] == f"FOREIGN;{int(D0)}" and UNPROVEN in r["w"].notifications, f"{r['reason']} {list(r['w'].notifications)}")
# controls: a start the script itself made and a restart interrupted is still ended (section [4]); a run that cannot be proved and has no restart note is left alone, and the owner is told
w, ha, d = uworld()
w.set(STARTBTN, "unknown")
w.set(SCRIPT, "off")
run(w, 20)
lease_on(w)
w.set(HOLD, "held")
w.run_until(w.t + 240.0)
check("an unreadable start button with NO restart note: left alone as before, and now the owner is told (the notice), not left alone silently", d.presses == 0 and w.state(BOOKING).startswith("STARTING;") and UNPROVEN in w.notifications, f"{d.presses} {w.state(BOOKING)} {list(w.notifications)}")
check("... and the notice names what ECCO does and what the owner can do, in plain words (round 7: it cannot prove yet, looks again every minute, the dead-man switch said in plain words)",
      all(x in w.notifications[UNPROVEN]["message"] for x in ("cannot prove yet", "looks again every minute", "END FREE POWER - RESTORE NOW", "dead-man switch (a safety stop that works by itself when contact is lost)")), str(w.notifications.get(UNPROVEN)))
w, ha, d = uworld()
pressed(w)
w.set(SCRIPT, "off")
run(w, 20)
w.set(STARTBTN, "unavailable")
lease_on(w)
w.set(STARTBTN, S.local_str(B + 1.0))
w.run_until(w.t + 75.0)
check("a start button that is readable again within the minute is marked at the tick and the owner never sees the notice", w.state(BOOKING).startswith("STARTED;") and UNPROVEN not in w.notifications and not creates(w), f"{w.state(BOOKING)} {list(w.notifications)}")


def price_at_late_mark(pkgs=None, restart_note=False):
    """P96SF-4: the lease reads on while the start button is unavailable (not marked at the edge); the published price then turns bad for the rest of the run, and the button comes back: the mark is made
    at the next minute tick (not a half-hour). `restart_note`: the start was one a restart interrupted (the note names this booking): at that mark only the owner's Off is judged."""
    w, ha, d = uworld(guard=(pkgs[5] if pkgs else None), perm_pkg=(pkgs[2] if pkgs else None))
    pressed(w)
    w.set(SCRIPT, "off")
    run(w, 20)
    w.set(STARTBTN, "unavailable")
    if restart_note:
        w.set(REASON, f"RESTART;{int(B)}")
    lease_on(w)
    T.set_rates(w, "10:00", "10:50")
    w.set(STARTBTN, S.local_str(B + 1.0))
    w.run_until(w.t + 75.0)
    return w, d


w, d = price_at_late_mark()
check("a mark made at the minute tick judges the price at once (not at the next half-hour): the price turned bad before the late mark, the run is marked and ended once", w.state(BOOKING).startswith("STARTED;") and d.presses == 1 and int(S.local_str(w.t)[14:16]) not in (0, 30), f"{w.state(BOOKING)} {d.presses}")
w, d = price_at_late_mark(restart_note=True)
check("a mark of a start that a restart interrupted judges only the owner's Off: the bad price is NOT acted on at that mark (the restart rule stays in front)", w.state(BOOKING).startswith("STARTED;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")
w.run_until(S.parse_local("2026-12-28 11:01:30"))
check("... and the same bad price is judged at the next half-hour as for any run", d.presses == 1, f"{d.presses}")


# ===========================================================================================================================
print("[7] round 7 (SF2-R1, SF2-R4, SF2-R5): the owner's own press is written down AT THE PRESS; the press TIME decides, not the origin record; the notice follows the case")


def foreign_times(w):
    """The times at which the guard's text helper changed to a FOREIGN note."""
    return [h[0] for h in w.history if h[1] == REASON and h[2].startswith("FOREIGN;")]


def silent_button(w, ha, t):
    """The start button's time changes WITHOUT a state-change event (Home Assistant was not looking: it was restarting, or the link was down): only a later read sees the new time. The simulator finds a
    state trigger by comparing each automation's last look with the states, so the last look of every automation is moved along too."""
    w.states[STARTBTN] = (S.local_str(t), {})
    for a in ha.automations:
        a._last_states[STARTBTN] = w.states[STARTBTN]


def notice_text(w):
    return (w.notifications.get(UNPROVEN) or {}).get("message", "")


def owner_press_world(status="STARTING", origin="auto", pk=None):
    """uworld, then the start script finishes (and 20 s pass): a press of the start button from now on is not the script's."""
    w, ha, d = uworld(status=status, origin=origin, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(SCRIPT, "off")
    run(w, 20)
    return w, ha, d


def own_run_after_script_retries(pk=None, attempts=3):
    """CONTROL: the start script's OWN presses, also its retries after a refused attempt, are never written down as somebody else's."""
    w, ha, d = eworld(6.0, pkgs=pk)
    w.run_until(D0 - 5.0)
    d.flags["ntp_bad"] = True
    to_press(w, d)
    n = 0
    while len(d.press_log) < attempts:
        w.run_until(w.t + 0.25)
        n += 1
        if n > 4000:
            raise AssertionError("the start script did not make the attempts")
    d.flags["ntp_bad"] = False
    w.run_until(T.local("13:30"))
    return dict(w=w, d=d, notes=foreign_times(w), hist=status_path(w), presses=len(d.press_log))


def own_press_origin_blip(pk=None):
    """SF2-R5 (the probe of the review): ECCO's own press; the origin record reads OWNER for 30 s across the lease edge and is then cleared (it reads as the arranger's again); a hold is set later."""
    w, ha, d = eworld(6.0, pkgs=pk)
    P0 = to_press(w, d)
    saved = w.state(ORIGIN_T)
    w.run_until(P0 + 2.0)
    w.set(ORIGIN_T, f"OWNER;{int(P0)}")
    w.run_until(P0 + 32.0)
    w.set(ORIGIN_T, saved)
    w.run_until(P0 + 150.0)
    mid = w.state(BOOKING).split(";")[0]
    w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    return dict(w=w, d=d, mid=mid, notes=foreign_times(w), ends=len(d.end_presses), hist=status_path(w), active=w.state(ACTIVE))


def late_buttons_notice(pk=None):
    """SF2-R4 (reproduced): ECCO's own run, a link drop, the buttons back 150 s after the lease flag, an Off: the notice appears at about 120 s, the run is ended at the next tick after the buttons are back."""
    w, ha, d = eworld(6.0, pkgs=pk)
    P0 = to_press(w, d)
    d.set_offline(P0 + 3.0, P0 + 9.0, buttons_late=150.0)
    w.run_until(P0 + 30.0)
    off(ha, w)
    n = 0
    while UNPROVEN not in w.notifications:
        w.run_until(w.t + 10.0)
        n += 1
        if n > 40:
            raise AssertionError("the notice never appeared")
    text, t_notice = notice_text(w), w.t
    w.run_until(T.local("13:30"))
    return dict(w=w, text=text, after=[t for t in d.end_presses if t > t_notice], notes=foreign_times(w), hist=status_path(w), active=w.state(ACTIVE))


def late_mark_after_notice(pk=None):
    """D-7: the lease reads on while the start button is unavailable; the notice is shown; the button then comes back with the script's own press time and the guard marks the run at the next tick: the notice must go."""
    w, ha, d = uworld(guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    pressed(w)
    w.set(SCRIPT, "off")
    run(w, 20)
    w.set(STARTBTN, "unavailable")
    lease_on(w)
    n = 0
    while UNPROVEN not in w.notifications:
        run(w, 20)
        n += 1
        if n > 12:
            raise AssertionError("the notice never appeared")
    shown = UNPROVEN in w.notifications
    w.set(STARTBTN, S.local_str(B + 1.0))
    run(w, 90)
    return w, d, shown


def note_across_lease_end(pk=None):
    """D-7: the owner's press is written down at the press; his run ends (the lease flag goes off) while the booking still says STARTING; Home Assistant restarts; a second run of his, whose start button cannot
    be read, comes on: it is still not ECCO's (the note was not wiped at the end of the lease)."""
    pks = [(pk[2] if pk else PERM), EVID, SESS_QUIET, (pk[5] if pk else GUARD)]
    w, ha, d = owner_press_world(pk=pk)
    pressed(w)
    lease_on(w)
    w.set(ACTIVE, "off")
    run(w, 10)
    kept = (w.state(REASON), w.state(BOOKING).split(";")[0])
    ha2 = restart(w, ha, pks, 10.0)
    w.set(STARTBTN, "unknown")
    lease_on(w)
    run(w, 70)
    w.set(HOLD, "held")
    run(w, 120)
    return w, d, kept


def other_booking_note(pk=None):
    """D-7: a FOREIGN note of ANOTHER booking stands in the guard's text helper; ECCO's own run (the script's own press) is still marked and ended on a hold."""
    w, ha, d = uworld(guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(REASON, f"FOREIGN;{int(B) + 7200}")
    pressed(w)
    w.set(SCRIPT, "off")
    run(w, 20)
    lease_on(w)
    w.set(HOLD, "held")
    run(w, 100)
    return w, d


def edge_note(kind, pk=None):
    """The lease edge writes the note too, for a press whose state change Home Assistant never saw (a silent change of the button's time). kind: ok (control), window (the lease reads on after the booking's
    window), status (the booking says STARTED), early (the press time is from before the booking's window), armed (the start script is still running and the armed helper turned off a few seconds
    before the press: the press time alone shows it)."""
    if kind == "armed":
        w, ha, d = uworld(guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
        w.set(FP_ARMED, "off")
        run(w, 5)
        silent_button(w, ha, w.t - 1.0)
        lease_on(w)
        return w, d
    w, ha, d = owner_press_world(status=("STARTED" if kind == "status" else "STARTING"), pk=pk)
    if kind == "early":
        w.changed_at[SCRIPT] = B - 10000.0
        silent_button(w, ha, B - 7200.0)
    else:
        silent_button(w, ha, w.t - 2.0)
    if kind == "window":
        w.run_until(B + 3930.0)
    lease_on(w)
    return w, d


def press_note(kind, pk=None):
    """The note at the press itself. kind: late (the press is later than the script presses, the script still 'running'), stale (the press time is 2 minutes old), status (the booking says STARTED or BOOKED),
    window (the press comes after the booking's window), ok (control: after the script finished)."""
    if kind in ("status", "status_booked"):
        w, ha, d = owner_press_world(status=("STARTED" if kind == "status" else "BOOKED"), pk=pk)
        pressed(w)
        return w, d
    w, ha, d = (uworld(guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None)) if kind == "late" else owner_press_world(pk=pk))
    if kind == "late":
        w.run_until(B + 1100.0)
        pressed(w)
    elif kind == "stale":
        run(w, 100)
        w.set(STARTBTN, S.local_str(w.t - 60.0))          # a press made after the script finished, but a minute old when it is first seen
        run(w, 5)
    elif kind == "window":
        w.run_until(B + 3930.0)
        pressed(w)
    else:
        pressed(w)
    return w, d


def armed_off_press(pk=None):
    """The owner presses the dongle's own start button after he tapped Off (the armed helper is off) while the start script is still retrying: the press is written down at the press (two seconds), not at the lease edge."""
    w, ha, d = T.e2e_world(pk or ALL_PKGS)
    d.transaction_s = 6.0
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    w.run_until(D0 - 5.0)
    d.flags["ntp_bad"] = True
    to_press(w, d)
    P0 = d.press_log[0]
    w.run_until(P0 + 3.0)
    off(ha, w)
    w.run_until(P0 + 3.5)
    d.flags["ntp_bad"] = False
    owner_start(w, d, P0 + 4.0)
    w.run_until(P0 + 12.0)
    return w, d, P0


# --- SF2-R1: the link-drop chain of the review ---
for late, drop in ((4.0, (62.5, 75.0)), (None, (62.5, 75.0)), (4.0, (64.0, 72.0))):
    r = owner_run_after_drop(late=late, drop=drop)
    w = r["w"]
    ft = foreign_times(w)
    tag = f"[restart 3 s into an automatic start that fails, the owner's own run at 60 s, the link drops at {drop[0]:g} to {drop[1]:g} s before the lease flag was ever read on, {'the lease flag back 4 s before the buttons' if late else 'the buttons back first'}, a hold at +200 s]"
    check(f"{tag} (setup) the owner's run is going on and the booking still says STARTING", r["starts"] == 1 and r["active"] == "on" and r["booking"].startswith("STARTING;"), f"{r['starts']} {r['active']} {r['booking']}")
    check(f"{tag} the owner's press is written down AT THE PRESS, before the link drops (not at a lease edge)", bool(ft) and ft[0] < r["P0"] + drop[0], f"{ft} {r['P0']}")
    check(f"{tag} the owner's run is NOT marked STARTED and no End is pressed, although a hold is set", "STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on", f"{r['hist']} {r['ends']} {r['active']}")
    FOREIGN_NOTICE = notice_text(w)
    check(f"{tag} the note stands and the owner is told in the words of a run ECCO leaves alone (not that it cannot prove yet)", r["reason"] == f"FOREIGN;{int(D0)}" and "leaves this run alone" in notice_text(w) and "will not press END FREE POWER" in notice_text(w) and "cannot prove yet" not in notice_text(w),
          f"{r['reason']} {notice_text(w)[:80]}")
# CONTROL: the script's own press and its own retries are never written down as somebody else's
for tx in (6.0, 40.0):
    w, ha, d = eworld(tx)
    w.run_until(T.local("13:30"))
    check(f"[control, tx {tx:g} s] the start script's own press makes no note at all, and the run is marked STARTED", not foreign_times(w) and "STARTED" in status_path(w), f"{foreign_times(w)} {status_path(w)}")
r = own_run_after_script_retries()
check("[control] the start script's own retry presses after refused attempts make no note, and the run is marked STARTED", r["presses"] >= 3 and not r["notes"] and "STARTED" in r["hist"], f"{r['presses']} {r['notes']} {r['hist']}")
# a press after the armed helper turned off is written down at the press (the evidence of the press time: the script was still running)
w, d, P0 = armed_off_press()
ft = foreign_times(w)
check("[armed helper off] the owner's press after his Off, while the start script is still retrying, is written down at the press (two seconds), before any lease is read", bool(ft) and ft[0] <= P0 + 7.0, f"{ft} {P0} {w.state(BOOKING)}")

# --- SF2-R5: the press time decides, not the origin record ---
r = own_press_origin_blip()
check("[SF2-R5] ECCO's own press, the origin record reads OWNER for 30 s across the lease edge and is then cleared: no FOREIGN note, the run is marked at the next tick, and a hold set later ends it once",
      not r["notes"] and r["mid"] == "STARTED" and "STARTED" in r["hist"] and r["ends"] == 1 and r["active"] == "off", f"{r['notes']} {r['mid']} {r['hist']} {r['ends']} {r['active']}")
w, ha, d = uworld(origin="owner")
s_unmarked_lease(w)
run(w, 120)
check("[SF2-R5] while only the owner's origin record blocks the mark, nothing is written down: the run stays unmarked, and the owner is told that ECCO cannot prove yet (not that it will never press End)",
      not foreign_times(w) and w.state(BOOKING).startswith("STARTING;") and "cannot prove yet" in notice_text(w) and "will not press" not in notice_text(w), f"{foreign_times(w)} {w.state(BOOKING)} {notice_text(w)[:60]}")
# the evidence that the press was not the script's, one by one (the lease edge, when the press event was never seen)
w, d = edge_note("ok")
check("[the lease edge] a press made after the script finished, whose state change nobody saw, is written down when the lease reads on", w.state(REASON) == f"FOREIGN;{int(B)}" and w.state(BOOKING).startswith("STARTING;"), f"{w.state(REASON)} {w.state(BOOKING)}")
w, d = edge_note("armed")
check("[the lease edge] a press made after the armed helper turned off, while the start script is still running, is written down when the lease reads on (the press time alone shows it), and the run is not marked",
      w.state(REASON) == f"FOREIGN;{int(B)}" and w.state(BOOKING).startswith("STARTING;"), f"{w.state(REASON)} {w.state(BOOKING)}")
for kind, why in (("window", "the lease reads on after the booking's window"), ("status", "the booking says STARTED"), ("early", "the press time is from before the booking's window")):
    w, d = edge_note(kind)
    check(f"[the lease edge] no note when {why}", not foreign_times(w), f"{foreign_times(w)} {w.state(BOOKING)}")
# the press itself
w, d = press_note("ok")
check("[the press] a press made after the script finished is written down at once (before any lease), the booking stays STARTING", w.state(REASON) == f"FOREIGN;{int(B)}" and w.state(BOOKING).startswith("STARTING;"), f"{w.state(REASON)} {w.state(BOOKING)}")
for kind, why in (("late", "the press is later than the script presses (the script is still marked running)"), ):
    w, d = press_note(kind)
    check(f"[the press] a note when {why}", w.state(REASON) == f"FOREIGN;{int(B)}", f"{w.state(REASON)}")
for kind, why in (("stale", "the press time is 2 minutes old"), ("status", "the booking says STARTED"), ("status_booked", "the booking says BOOKED"), ("window", "the press comes after the booking's window")):
    w, d = press_note(kind)
    check(f"[the press] no note when {why}", not foreign_times(w), f"{foreign_times(w)} {w.state(BOOKING)}")

# --- SF2-R4: the words follow the case ---
r = late_buttons_notice()
check("[SF2-R4] ECCO's own run, the buttons back 150 s after the link, an Off: the notice says ECCO cannot prove yet and looks again every minute (it does NOT say it will not press End), and End IS pressed once afterwards, the run is over",
      "cannot prove yet" in r["text"] and "looks again every minute" in r["text"] and "will not press" not in r["text"] and "leaves this run alone" not in r["text"] and len(r["after"]) == 1 and r["active"] == "off" and "STARTED" in r["hist"] and not r["notes"],
      f"{r['text'][:90]} {r['after']} {r['active']} {r['hist']}")
check("[RSF3-5, D-10(c)] both notices say that the dongle's own timer, dead-man switch and import ceiling guard still protect this run whoever started it",
      all("its dead-man switch (a safety stop that works by itself when contact is lost) and its import ceiling guard still protect this run, whoever started it" in x for x in (r["text"], FOREIGN_NOTICE)), r["text"][:160])
check("[SF2-R4] both notices say the dead-man switch in plain words, name the End button, and the second one lists no unreadable start button as a reason ECCO will never press End",
      all("dead-man switch (a safety stop that works by itself when contact is lost)" in x and "END FREE POWER - RESTORE NOW" in x for x in (r["text"], FOREIGN_NOTICE)) and "never" not in r["text"], r["text"][:120])

# --- SF2-R6 (D-7): the seven survivors ---
w, d, shown = late_mark_after_notice()
check("[D-7] a late mark after the notice was shown: the run is marked STARTED and the notice goes", shown and w.state(BOOKING).startswith("STARTED;") and UNPROVEN not in w.notifications, f"{shown} {w.state(BOOKING)} {list(w.notifications)}")
w, d, kept = note_across_lease_end()
check("[D-7] the FOREIGN note is kept when the owner's lease ends while the booking says STARTING, and a second run of his with an unreadable start button after a restart is still not taken for ECCO's (nothing pressed)",
      kept == (f"FOREIGN;{int(B)}", "STARTING") and w.state(BOOKING).startswith("STARTING;") and d.presses == 0, f"{kept} {w.state(BOOKING)} {d.presses}")
w, d = other_booking_note()
check("[D-7] a FOREIGN note of ANOTHER booking does not block ECCO's own run: marked STARTED, ended once on a hold", w.state(BOOKING).startswith("STARTED;") and d.presses == 1, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = owner_press_world()
w.set(STARTBTN, "unavailable")
w.run_until(B + 3930.0)
lease_on(w)
run(w, 120)
check("[D-7] no notice outside the booking's window (the lease reads on after it)", UNPROVEN not in w.notifications and not creates(w), f"{list(w.notifications)} {creates(w)}")


# ===========================================================================================================================
print("[7b] round 8 (decision D-10, RSF3-1): a start button whose time cannot be read NEVER marks a run as ECCO's; the owner is told; a readable time later still proves the script's own press")


def owner_press_in_restart(button="unavailable", pkgs=None, hold=True):
    """RSF3-1 (the chain of the review, reproduced): the automatic start fails inside its transaction, Home Assistant restarts, the owner presses the dongle's start button at 33 s WHILE Home Assistant is
    down, and the start button then reads `button` (unavailable or unknown) and keeps reading it. The booking says STARTING and a restart note names it. A hold is set later."""
    w, ha, d = eworld(6.0, pkgs=pkgs)
    d.outcome = "capture_failed"
    P0 = to_press(w, d)
    w.at(P0 + 20.0, lambda: setattr(d, "outcome", "ok"))
    owner_start(w, d, P0 + 33.0)
    w.run_until(P0 + 28.0)
    ha2 = restart(w, ha, pkgs or PKG_LIST, 10.0)
    d.button_last[S.E_PRESS] = None
    w.set(STARTBTN, button)
    w.run_until(P0 + 150.0)
    if hold:
        w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    return dict(w=w, ha=ha2, d=d, P0=P0, ends=len(d.end_presses), hist=status_path(w), active=w.state(ACTIVE), booking=w.state(BOOKING), starts=d.successes,
                pending=w.state("input_boolean.ecco_auto_guard_stop_pending_free_power"))


def own_run_button_back(pkgs=None):
    """ECCO's own start, interrupted by a restart; the start button reads unknown for a while and then comes back READABLE with the script's own press time (made before this Home Assistant run began): a
    readable time proves the press, so the run is marked at the next minute tick (only the owner's Off is judged at that mark, as for any start a restart interrupted) and a hold set afterwards ends it once."""
    w, ha, d = eworld(40.0, pkgs=pkgs)
    P0 = to_press(w, d)
    d.set_offline(P0 + 6.0, P0 + 16.5)
    w.run_until(P0 + 6.0)
    ha2 = restart(w, ha, pkgs or PKG_LIST, 10.0)
    w.at(P0 + 17.0, lambda: w.set(STARTBTN, "unknown"))
    w.run_until(P0 + 100.0)
    before = (status_path(w), len(d.end_presses))
    w.set(STARTBTN, S.local_str(P0))
    w.run_until(P0 + 170.0)
    marked = "STARTED" in status_path(w)
    w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    return dict(w=w, d=d, before=before, marked=marked, ends=len(d.end_presses), active=w.state(ACTIVE), notices=list(w.notifications))


for button in ("unavailable", "unknown"):
    r = owner_press_in_restart(button)
    tag = f"[the automatic start fails, Home Assistant restarts, the owner presses the dongle's start button at 33 s while it is down, the start button reads {button} from then on, a hold at +150 s]"
    check(f"{tag} (setup) the owner's run is going on and the booking still says STARTING", r["starts"] == 1 and r["active"] == "on" and r["booking"].startswith("STARTING;"), f"{r['starts']} {r['active']} {r['booking']}")
    check(f"{tag} the owner's run is NOT marked STARTED, no End is pressed and no stop stays pending", "STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on" and r["pending"] == "off", f"{r['hist']} {r['ends']} {r['active']} {r['pending']}")
    check(f"{tag} the owner is told that ECCO cannot prove yet that it started the run, and that he can end it himself", UNPROVEN in r["w"].notifications and "cannot prove yet" in notice_text(r["w"]) and "END FREE POWER - RESTORE NOW" in notice_text(r["w"]), notice_text(r["w"])[:90])
r = own_run_button_back()
check("[ECCO's own start interrupted by a restart, the start button unreadable at first] while the time is unreadable the run is not marked and nothing is pressed", r["before"] == (["STARTING"], 0), str(r["before"]))
check("[... the start button comes back readable with the script's own press time] the run is then marked STARTED at the next minute tick, and a hold set afterwards ends it once", r["marked"] and r["ends"] == 1 and r["active"] == "off", f"{r['marked']} {r['ends']} {r['active']}")


# ===========================================================================================================================
print("[7c] round 8 (decision D-10, RSF3-2): a BOOKED booking is marked at the lease edge only on PROOF of the script's own press; an owner's press that is not proven is left alone and the owner is told")


def booked_world(button="readable", at=-100.0, pk=None, origin="auto", hold=True):
    """RSF3-2: the booking still says BOOKED (the press mark never saw a press), the start script is NOT running and the owner starts his own run `at` seconds from the booked start: his start button reads
    `button` (readable: the time of his own press, 5 s after the script's last change; unavailable or unknown: no time). The lease comes on and a hold is set."""
    w, ha, d = uworld(status="BOOKED", origin=origin, t_after=at, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(SCRIPT, "off")
    run(w, 5)
    w.set(STARTBTN, S.local_str(w.t) if button == "readable" else button)
    run(w, 5)
    lease_on(w)
    if hold:
        w.set(HOLD, "held")
    run(w, 150)
    return w, d


def booked_proof(pk=None, late=False, origin="auto"):
    """CONTROL (the script's own press the press mark never saw, the start script still running): the press time is readable and proves it, silently (no state change reaches the press mark). `late`: the button is
    unavailable at the lease edge and readable again at the next minute tick."""
    w, ha, d = uworld(status="BOOKED", origin=origin, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    if late:
        w.set(STARTBTN, "unavailable")
        lease_on(w)
        silent_button(w, ha, B + 1.0)
        run(w, 75)
        mid = w.state(BOOKING).split(";")[0]
        w.set(HOLD, "held")
        run(w, 20)
        return w, d, mid
    silent_button(w, ha, w.t)
    lease_on(w)
    mid = w.state(BOOKING).split(";")[0]
    w.set(HOLD, "held")
    run(w, 20)
    return w, d, mid


for button, at in (("readable", -100.0), ("unknown", -100.0), ("unavailable", -100.0), ("readable", -30.0), ("unknown", -30.0), ("readable", 1.0), ("unavailable", 1.0)):
    w, d = booked_world(button, at)
    tag = f"[an owner's own start {-at:g} s {'before' if at < 0 else 'after'} the booked start, the start script never ran, the booking says BOOKED, his start button reads {button}, a hold is set]"
    check(f"{tag} the run is NOT marked STARTED and no End is pressed", w.state(BOOKING).startswith("BOOKED;") and d.presses == 0 and w.state(ACTIVE) == "on", f"{w.state(BOOKING)} {d.presses} {w.state(ACTIVE)}")
    check(f"{tag} the owner is told that ECCO cannot prove yet that it started the run", UNPROVEN in w.notifications and "cannot prove yet" in notice_text(w) and "END FREE POWER - RESTORE NOW" in notice_text(w), notice_text(w)[:90])
w, d, mid = booked_proof()
check("[CONTROL: the script's own press that the press mark never saw, readable and made while the start script runs] the BOOKED booking is marked STARTED at the lease edge, and a hold set afterwards ends it once", mid == "STARTED" and d.presses == 1, f"{mid} {d.presses}")
w, d, mid = booked_proof(late=True)
check("[CONTROL: the same press, the start button unavailable at the lease edge] not marked at the edge, marked at the next minute tick, and a hold set afterwards ends it once", mid == "STARTED" and d.presses == 1 and UNPROVEN not in w.notifications, f"{mid} {d.presses} {list(w.notifications)}")
for origin, why in (("owner", "the origin record says OWNER (a booking the owner armed)"), ("none", "the origin record is empty (cleared)")):
    w, d, mid = booked_proof(origin=origin)
    check(f"[CONTROL: the same proving press, but {why}] a BOOKED booking that is not the arranger's is never marked: nothing pressed", mid == "BOOKED" and d.presses == 0, f"{mid} {d.presses}")


# ===========================================================================================================================
print("[8] mutation: each new rule is needed")


def case_20(pk, bad):
    r = late_attempt(4.0, pkgs=pk)
    if "STARTED" in r["hist"] or r["ends"] != 0:
        bad.append("FPD-20 a press after the armed helper turned off is taken for the script's")
    w, ha, d = eworld(6.0, pkgs=pk)
    P0 = to_press(w, d)
    w.run_until(P0 + 3.0)
    off(ha, w)
    w.run_until(T.local("13:30"))
    if w.state(ACTIVE) != "off":
        bad.append("FPD-20 control: the script's own press followed by an Off is no longer ended")


def case_21(pk, bad):
    r = failed_transaction_then_owner(pkgs=pk)
    if r["ans"].startswith("ENDING") or r["ends"] != 0:
        bad.append("FPD-21 the Off answers ENDING for a run nothing will end")


def case_22_tick(pk, bad):
    r = link_drop_case(25.0, "off", pkgs=pk)
    if r["after"] != 1 or r["active"] != "off":
        bad.append("FPD-22 a start button unreadable at the lease edge is never retried")


def case_22_unread(pk, bad):
    for cause, cause_at in (("off", 60.0), ("hold", 80.0)):
        r = restart_unknown_case(cause, cause_at, pkgs=pk)
        if r["ends"] != 0 or "STARTED" in r["hist"] or r["active"] != "on":
            bad.append("RSF3-1 an unreadable start button after a restart marks the run as ECCO's (decision D-10)")
        elif UNPROVEN not in r["w"].notifications:
            bad.append("RSF3-1 the owner is not told about a run whose start button cannot be read")
    w, ha, d = uworld(guard=pk[5], perm_pkg=pk[2])            # no restart note: an unreadable start button is NOT the script's
    w.set(STARTBTN, "unknown")
    w.set(SCRIPT, "off")
    run(w, 20)
    lease_on(w)
    w.set(HOLD, "held")
    run(w, 150)
    if d.presses != 0 or not w.state(BOOKING).startswith("STARTING;"):
        bad.append("FPD-22 an unreadable start button with no restart note is taken for the script's")


def case_sf1(pk, bad):
    r = owner_run_after_restart(pkgs=pk, button="unknown")
    if r["ends"] != 0 or "STARTED" in r["hist"] or r["reason"] != f"FOREIGN;{int(D0)}":
        bad.append("P96SF-1 an owner's own run is taken for ECCO's after a restart that made the start button's time unreadable")
    elif UNPROVEN not in r["w"].notifications:
        bad.append("P96SF-1 the owner is not told that ECCO left the run alone")


def case_sf1_readable(pk, bad):
    r = owner_run_after_restart(pkgs=pk, button="readable", real=True)
    if r["ends"] != 0 or "STARTED" in r["hist"]:
        bad.append("P96SF-1 an owner's own run is taken for ECCO's after a restart when his press time is readable again")


def case_sf2(pk, bad):
    r = owner_run_after_drop(pkgs=pk, late=4.0)
    if r["ends"] != 0 or "STARTED" in r["hist"]:
        bad.append("P96SF-2 an owner's own run is taken for ECCO's at a lease edge whose start button is still unavailable")


def case_sf4(pk, bad):
    w, d = price_at_late_mark(pkgs=pk)
    if d.presses != 1:
        bad.append("P96SF-4 a mark made at a minute tick does not judge the price")


def case_22_other_note(pk, bad):
    w, ha, d = uworld(guard=pk[5], perm_pkg=pk[2])
    pressed(w)
    w.set(SCRIPT, "off")
    run(w, 20)
    w.set(REASON, f"RESTART;{int(B) + 7200}")             # the restart note of ANOTHER booking
    w.set(HOLD, "held")
    lease_on(w)
    run(w, 30)
    if d.presses != 1 or not w.state(BOOKING).startswith("STARTED;"):
        bad.append("P96SF-5 the restart note of another booking makes the mark skip the judging of a hold")


def case_22_owner(pk, bad):
    w, ha, d = uworld(origin="owner", guard=pk[5], perm_pkg=pk[2])
    w.set(STARTBTN, "unknown")
    w.set(SCRIPT, "off")
    run(w, 20)
    w.set(REASON, f"RESTART;{int(B)}")
    lease_on(w)
    w.set(HOLD, "held")
    run(w, 150)
    if d.presses != 0 or not w.state(BOOKING).startswith("STARTING;"):
        bad.append("P96SF-5 an owner's booking (origin OWNER) with an unreadable start button is taken for the script's")


def case_22_window(pk, bad):
    w, ha, d = uworld(guard=pk[5], perm_pkg=pk[2])
    pressed(w)
    w.set(SCRIPT, "off")
    run(w, 20)
    w.set(STARTBTN, "unavailable")
    lease_on(w)
    w.run_until(B + 3930.0)                                 # past the booked end and the five minutes after it
    w.set(HOLD, "held")
    w.set(STARTBTN, S.local_str(B + 1.0))
    w.run_until(w.t + 130.0)
    if not w.state(BOOKING).startswith("STARTING;") or d.presses != 0:
        bad.append("P96SF-5 a minute tick after the booking window marks the run")


def case_r1(pk, bad):
    r = owner_run_after_drop(pkgs=pk, late=4.0, drop=(62.5, 75.0))
    ft = foreign_times(r["w"])
    if r["ends"] != 0 or "STARTED" in r["hist"] or r["reason"] != f"FOREIGN;{int(D0)}":
        bad.append("SF2-R1 an owner's own run is taken for ECCO's after a link drop before the lease flag was ever read")
    elif not ft or ft[0] >= r["P0"] + 62.5:
        bad.append("SF2-R1 the owner's press is not written down at the press")
    elif "leaves this run alone" not in notice_text(r["w"]):
        bad.append("SF2-R4 the notice of a run with a standing note does not say that ECCO leaves it alone")
    elif "import ceiling guard still protect this run, whoever started it" not in notice_text(r["w"]):
        bad.append("RSF3-5 the notice of a run ECCO leaves alone does not say that the dongle's protections still hold")


def case_ctl(pk, bad):
    r = own_run_after_script_retries(pk=pk)
    if r["notes"] or "STARTED" not in r["hist"]:
        bad.append("the start script's own press is written down as somebody else's")


def case_blip(pk, bad):
    r = own_press_origin_blip(pk=pk)
    if r["notes"] or r["ends"] != 1 or r["active"] != "off":
        bad.append("SF2-R5 the origin record alone makes the script's own press somebody else's")


def case_r4(pk, bad):
    r = late_buttons_notice(pk=pk)
    if "cannot prove yet" not in r["text"] or "will not press" in r["text"] or len(r["after"]) != 1:
        bad.append("SF2-R4 the notice of a run ECCO may still end says that it will not press End")
    elif "import ceiling guard still protect this run, whoever started it" not in r["text"]:
        bad.append("RSF3-5 the notice of a run ECCO cannot prove yet does not say that the dongle's protections still hold")


def case_nd(pk, bad):
    w, d, shown = late_mark_after_notice(pk=pk)
    if not shown or not w.state(BOOKING).startswith("STARTED;") or UNPROVEN in w.notifications:
        bad.append("D-7 the notice stays after the late mark")


def case_nk(pk, bad):
    w, d, kept = note_across_lease_end(pk=pk)
    if kept != (f"FOREIGN;{int(B)}", "STARTING") or d.presses != 0:
        bad.append("D-7 the note is wiped when the lease ends")


def case_other(pk, bad):
    w, d = other_booking_note(pk=pk)
    if not w.state(BOOKING).startswith("STARTED;") or d.presses != 1:
        bad.append("D-7 a note of another booking blocks ECCO's own run")


def case_edge(pk, bad):
    for kind in ("ok", "armed", "window", "status", "early"):
        w, d = edge_note(kind, pk=pk)
        if (w.state(REASON) == f"FOREIGN;{int(B)}") != (kind in ("ok", "armed")) or (kind == "armed" and not w.state(BOOKING).startswith("STARTING;")):
            bad.append(f"D-7 the lease-edge note is wrong ({kind})")


def case_press(pk, bad):
    for kind, want in (("ok", True), ("late", True), ("stale", False), ("status", False), ("status_booked", False), ("window", False)):
        w, d = press_note(kind, pk=pk)
        if bool(foreign_times(w)) != want:
            bad.append(f"SF2-R1 the note at the press is wrong ({kind})")


def case_armed(pk, bad):
    w, d, P0 = armed_off_press(pk=pk)
    ft = foreign_times(w)
    if not ft or ft[0] > P0 + 7.0:
        bad.append("SF2-R1 a press after the armed helper turned off is not written down at the press")


def case_nwin(pk, bad):
    w, ha, d = owner_press_world(pk=pk)
    w.set(STARTBTN, "unavailable")
    w.run_until(B + 3930.0)
    lease_on(w)
    run(w, 120)
    if UNPROVEN in w.notifications or creates(w):
        bad.append("D-7 a notice outside the booking's window")


def case_bk(pk, bad):
    for button, at in (("readable", -100.0), ("unknown", -100.0), ("readable", -30.0), ("unavailable", 1.0)):
        w, d = booked_world(button, at, pk=pk)
        if d.presses != 0 or not w.state(BOOKING).startswith("BOOKED;"):
            bad.append(f"RSF3-2 an owner's own start is taken for ECCO's while the booking says BOOKED ({button}, {at:g})")
        elif UNPROVEN not in w.notifications:
            bad.append(f"RSF3-2 the owner is not told about a BOOKED run ECCO cannot prove ({button}, {at:g})")


def case_bkctl(pk, bad):
    w, d, mid = booked_proof(pk=pk)
    if mid != "STARTED" or d.presses != 1:
        bad.append("RSF3-2 control: the script's own proven press is not marked at the lease edge")
    w, d, mid = booked_proof(pk=pk, late=True)
    if mid != "STARTED" or d.presses != 1:
        bad.append("RSF3-2 control: a BOOKED booking is not marked at the minute tick when the proof comes late")


def case_bko(pk, bad):
    for origin in ("owner", "none"):
        w, d, mid = booked_proof(pk=pk, origin=origin)
        if mid != "BOOKED" or d.presses != 0:
            bad.append(f"RSF3-2 a BOOKED booking that is not the arranger's is marked (origin {origin})")


def case_rsf1(pk, bad):
    for button in ("unavailable", "unknown"):
        r = owner_press_in_restart(button, pkgs=pk)
        if r["ends"] != 0 or "STARTED" in r["hist"] or r["pending"] != "off":
            bad.append(f"RSF3-1 an owner's own press during a restart is taken for ECCO's ({button})")
        elif UNPROVEN not in r["w"].notifications:
            bad.append(f"RSF3-1 the owner is not told about his run that ECCO cannot prove is its own ({button})")


def case_proof_back(pk, bad):
    r = own_run_button_back(pkgs=pk)
    if r["before"][1] != 0 or not r["marked"] or r["ends"] != 1:
        bad.append("RSF3-1 control: a readable time that proves the script's own press no longer marks the run")


CASES = {"bk": case_bk, "bkctl": case_bkctl, "bko": case_bko, "20": case_20, "21": case_21, "22t": case_22_tick, "22u": case_22_unread, "sf1": case_sf1, "sf1r": case_sf1_readable, "sf2": case_sf2, "sf4": case_sf4,
         "22n": case_22_other_note, "22o": case_22_owner, "22w": case_22_window,
         "rsf1": case_rsf1, "proofback": case_proof_back,
         "r1": case_r1, "ctl": case_ctl, "blip": case_blip, "r4": case_r4, "nd": case_nd, "nk": case_nk, "other": case_other, "edge": case_edge, "press": case_press, "armed": case_armed, "nwin": case_nwin}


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


ctl = battery()
check("control: the unmutated packages pass the whole battery", ctl == [], str(ctl))
GM = [
    ("a press after the armed helper turned off still counts (FPD-20)", "          press_after_off: \"{{ armed_off_ts > 0 and press_ts > armed_off_ts + 1 }}\"", "          press_after_off: \"{{ false }}\"", ("20", "edge")),
    ("the armed helper's off time is never read (FPD-20)", "{{ as_timestamp(ar.last_changed, 0) if (ar is not none and ar.state == 'off') else 0 }}", "{{ 0 }}", ("20", "edge")),
    ("the mark is never retried at the minute tick (FPD-22)", " and trigger.id == 'tick' and press_ours }}\"", " and false and press_ours }}\"", ("22t", "proofback")),
    ("a mark at the tick judges nothing (FPD-22)", "          late_mark: \"{{ mark_late and trigger.id == 'tick' }}\"", "          late_mark: \"{{ false }}\"", ("22t",)),
    ("press_unread_ours is back: an unreadable start button after a restart is the script's again (RSF3-1, D-10)", " and trigger.id == 'tick' and press_ours }}\"", " and ((trigger.id == 'tick' and press_ours) or (trigger.id in ['lease', 'tick'] and press_unread and restart_seen and not o_owner)) }}\"", ("22u", "rsf1")),
    ("press_unread_ours is back at the minute tick only (RSF3-1, D-10)", " and trigger.id == 'tick' and press_ours }}\"", " and (trigger.id == 'tick' and (press_ours or (press_unread and restart_seen and not o_owner))) }}\"", ("22u", "rsf1")),
    ("press_unread_ours is back without the owner's origin test (RSF3-1, D-10)", " and trigger.id == 'tick' and press_ours }}\"", " and ((trigger.id == 'tick' and press_ours) or (trigger.id in ['lease', 'tick'] and press_unread and restart_seen)) }}\"", ("22o",)),
    ("press_unread_ours is back without the restart note (RSF3-1, D-10)", " and trigger.id == 'tick' and press_ours }}\"", " and ((trigger.id == 'tick' and press_ours) or (trigger.id in ['lease', 'tick'] and press_unread and not o_owner)) }}\"", ("22u",)),
    ("a rejected lease is never remembered (P96SF-1)", "                value_template: \"{{ foreign_now }}\"", "                value_template: \"{{ false }}\"", ("sf1", "sf2", "edge")),
    ("a rejected lease can still be marked at the lease edge (P96SF-1)", "and press_ours and not foreign_seen)) }}\"", "and press_ours)) }}\"", ("sf1r",)),
    ("a rejected lease can still be marked at a minute tick (P96SF-1)", "booked_cand) and not foreign_seen and trigger.id", "booked_cand) and trigger.id", ("sf1r",)),
    ("the Home Assistant start wipes the rejected-lease note (P96SF-1)", " or rs == 'FOREIGN;' ~ (bk[2] | int(0))", "", ("sf1",)),
    ("the Home Assistant start overwrites the rejected-lease note with the restart note (P96SF-1)", " != 'FOREIGN;' ~ ((states('input_text.ecco_auto_booking_free_power').split(';') + ['', '', ''])[2] | int(0))", " != 'NONE;'", ("sf1",)),
    ("the owner is never told about a run ECCO leaves alone (P96SF-1)", "and age >= 60 and age < 120 }}", "and false }}", ("sf1",)),
    ("a mark at the minute tick does not judge the price (P96SF-4)", " or trigger.id == 'lease' or late_mark }}", " or trigger.id == 'lease' }}", ("sf4",)),
    ("a late mark outside the booking window (P96SF-5)", "mark_late: \"{{ lease_on_now and in_window and (b_status", "mark_late: \"{{ lease_on_now and (b_status", ("22w",)),
    ("a restart note of any booking is accepted (P96SF-5)", "restart_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power') == 'RESTART;' ~ b_start }}\"", "restart_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power').startswith('RESTART;') }}\"", ("22n",)),
    # round 7 (SF2-R6, decision D-7): the seven mutants of the new rules that survived the first battery of round 6
    ("no notice dismissal at the mark (D-7)", "                  notification_id: ecco_lease_guard_auto_unproven\n      # A RUN THE GUARD CANNOT PROVE", "                  notification_id: ecco_lease_guard_auto_unproven_x\n      # A RUN THE GUARD CANNOT PROVE", ("nd",)),
    ("the rejected-lease note is wiped at the end of a lease (D-7)", "(trigger.id == 'lease_off' and rs.startswith('RESTART;')) or rs == 'FOREIGN;' ~ (bk[2] | int(0))", "(trigger.id == 'lease_off' and rs.startswith('RESTART;')) or (trigger.id == 'start' and rs == 'FOREIGN;' ~ (bk[2] | int(0)))", ("nk",)),
    ("the lease-edge note without the booking window (D-7)", "foreign_now: \"{{ b_start > 0 and lease_on_now and in_window and b_status == 'STARTING'", "foreign_now: \"{{ b_start > 0 and lease_on_now and b_status == 'STARTING'", ("edge",)),
    ("the lease-edge note without its lower press bound (D-7)", " and not press_unread and press_ts >= b_start - 60 and press_not_script and not foreign_seen }}\"", " and not press_unread and press_not_script and not foreign_seen }}\"", ("edge",)),
    ("the lease-edge note for any booking status (D-7)", "foreign_now: \"{{ b_start > 0 and lease_on_now and in_window and b_status == 'STARTING' and not press_unread", "foreign_now: \"{{ b_start > 0 and lease_on_now and in_window and not press_unread", ("edge",)),
    ("a rejected-lease note of ANY booking is accepted (D-7)", "foreign_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power') == 'FOREIGN;' ~ b_start }}\"", "foreign_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power').startswith('FOREIGN;') }}\"", ("other",)),
    ("the notice without the booking window (D-7)", "{{ trigger.id == 'tick' and lease_on_now and in_window and (b_status == 'STARTING' or booked_cand) and not mark_any and age >= 60", "{{ trigger.id == 'tick' and lease_on_now and (b_status == 'STARTING' or booked_cand) and not mark_any and age >= 60", ("nwin",)),
    # round 7: the new rules themselves (SF2-R1, SF2-R4, SF2-R5)
    ("the press of the owner is never written down at the press (SF2-R1)", "          value: \"{{ 'FOREIGN;' ~ fb_start }}\"", "          value: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power') }}\"", ("r1", "armed")),
    ("a press time that is not fresh counts at the press (SF2-R1)", "fb_fresh: \"{{ fb_ts > 0 and (fb_now - fb_ts) <= 30 and (fb_ts - fb_now) <= 5 and (trigger.from_state is none or trigger.from_state.state != trigger.to_state.state) }}\"", "fb_fresh: \"{{ fb_ts > 0 }}\"", ("press",)),
    ("the note at the press for any booking status (SF2-R1)", "{{ fb | length == 7 and fb[0] == 'STARTING' and fb_start > 0", "{{ fb | length == 7 and fb_start > 0", ("press",)),
    ("the note at the press without the booking window (SF2-R1)", "fb_end > fb_start and fb_now >= fb_start - 120 and fb_now <= fb_end + 300", "fb_end > fb_start", ("press",)),
    ("a press later than the script presses is no evidence at the press (SF2-R1)", " or fb_ts > fb_start + 1000 }}\"", " }}\"", ("press",)),
    ("a press after the armed helper turned off is no evidence at the press (SF2-R1)", " or (fb_armed_off_ts > 0 and fb_ts > fb_armed_off_ts + 1)", "", ("armed",)),
    ("every press is written down at the press, also the script's own (SF2-R1)", "          fb_not_script: \"{{ (not fb_script_on and fb_ts > fb_script_off_ts + 1) or (fb_armed_off_ts > 0 and fb_ts > fb_armed_off_ts + 1) or fb_ts > fb_start + 1000 }}\"", "          fb_not_script: \"{{ true }}\"", ("ctl",)),
    ("the lease edge takes the origin record as evidence again (the old rule, SF2-R5)", " and press_ts >= b_start - 60 and press_not_script and not foreign_seen }}\"", " and press_ts >= b_start - 60 and not press_ours and not foreign_seen }}\"", ("blip",)),
    ("the lease-edge evidence is always true (SF2-R5)", "          press_not_script: \"{{ (not script_on and press_ts > script_off_ts + 1) or press_after_off or press_ts > b_start + 1000 }}\"", "          press_not_script: \"{{ true }}\"", ("ctl",)),
    ("the BOOKED branch needs no proof of the press any more (the old rule, RSF3-2)", "((booked_cand and press_ours) or", "(booked_cand or", ("bk",)),
    ("the BOOKED branch is not tried again at the minute tick (RSF3-2)", "(b_status == 'STARTING' or booked_cand) and not foreign_seen and trigger.id", "b_status == 'STARTING' and not foreign_seen and trigger.id", ("bkctl",)),
    ("the notice does not cover a BOOKED booking (RSF3-2)", "and in_window and (b_status == 'STARTING' or booked_cand) and not mark_any and age >= 60", "and in_window and b_status == 'STARTING' and not mark_any and age >= 60", ("bk",)),
    ("a BOOKED booking whose origin record is not the arranger's is a candidate (RSF3-2)", "booked_cand: \"{{ b_status == 'BOOKED' and nowt <= b_start + 900 and o_auto }}\"", "booked_cand: \"{{ b_status == 'BOOKED' and nowt <= b_start + 900 }}\"", ("bko",)),
    ("the notice of a run ECCO leaves alone has no sentence about the dongle's protections (RSF3-5)", "and its import ceiling guard still protect this run, whoever started it; its timer", "and its restore still end it; its timer", ("r1",)),
    ("the notice of a run ECCO cannot prove yet has no sentence about the dongle's protections (RSF3-5)", "and its import ceiling guard still protect this run, whoever started it, and its timer", "and its restore still end it, and its timer", ("r4",)),
    ("the notice always says that ECCO leaves the run alone (SF2-R4)", "{%- if foreign_seen or foreign_now -%}", "{%- if true -%}", ("r4",)),
    ("the notice never says that ECCO leaves the run alone (SF2-R4)", "{%- if foreign_seen or foreign_now -%}", "{%- if false -%}", ("r1",)),
]
for label, old, new, cases in GM:
    for _l, gk in T.mutants(GUARD_TEXT, [(label, old, new)]):
        got = battery(guard=gk, cases=cases)
        check(f"guard mutant caught: {label}", bool(got), "the battery passed")
PM = [
    ("the Off answers ENDING whenever the mark says STARTING (the old answer, FPD-21)", "                          {{ states('input_text.ecco_auto_booking_free_power').startswith('STARTING;')\n                             and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'on') }}",
     "                          {{ false }}"),
]
for label, pk_ in T.mutants(PERM_TEXT, PM):
    got = battery(perm=pk_, cases=("21",))
    check(f"permission mutant caught: {label}", bool(got), "the battery passed")
# a mutant of the MODEL: the buttons stay available during the drop (the old model): the late-return case then no longer fails against the round-4 packages, so the case needs the new model


def old_model_battery() -> list[str]:
    """With the buttons forced available during the drop (the old model), the late-return rule cannot be seen: link_drop_case(25.0) passes even without the tick retry."""
    saved = T.AutoDongle.set_offline

    def old_set_offline(self, a, b, buttons_late=None):
        return saved(self, a, b, buttons_late=None)
    bad = []
    T.AutoDongle.set_offline = old_set_offline
    try:
        mutant = T.mutants(GUARD_TEXT, [GM[2][:3]])[0][1]
        r = link_drop_case(25.0, "off", pkgs=[FPS, GATE, PERM, EVID, SESS, mutant, MSG])
        bad.append("passes") if (r["after"] == 1 and r["active"] == "off") else None
    finally:
        T.AutoDongle.set_offline = saved
    return bad


check("the model matters: with the buttons returning before the lease flag (buttons_late ignored), a guard without the tick retry still ends the run, so the late-return case is what catches it", old_model_battery() == ["passes"], "")

T.finish("the residual findings of the proof-based identity (FPD-20 to FPD-24)")
