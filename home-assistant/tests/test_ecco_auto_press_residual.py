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
  [7] mutation    in-memory mutants of the two packages and of the model, each caught (round 6 adds the three survivors of the review, P96SF-5: a late mark outside the booking window, a restart note of
                  any booking, an owner's booking with an unreadable start button)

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
        check(f"{tag} the run is marked STARTED although the press time cannot be read (the restart note names this booking)", "STARTED" in r["hist"], str(r["hist"]))
        check(f"{tag} End & Restore Now is pressed exactly once after the lease came on, and the run is over", r["after"] == 1 and r["ends"] == 1 and r["active"] == "off", f"{r['ends']} {r['after']} {r['active']}")
r = restart_unknown_case(None, 0.0)
check("[restart 6 s into the start, the start button reads unknown, nothing else wrong] a restart ends nothing by itself: no End press, the run is marked and judged", r["ends"] == 0 and "STARTED" in r["hist"] and r["booking"].startswith("JUDGED;"), f"{r['ends']} {r['hist']} {r['booking']}")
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
check("SAFETY.md says that ECCO ends a run only when it can prove it started it, names the owner's own run after a failed automatic start (also after a restart or a lost link, where an unreadable time is no proof) and the one case that stays open (P96SF-3)",
      "ECCO ends a run only when it can prove that it started it" in SAFETY and "never takes that run for its own again" in SAFETY and "an unreadable time is no proof" in SAFETY and "before ECCO has seen your run begin" in SAFETY, "")
PERM_HDR = " ".join(line.strip().lstrip("#").strip() for line in PERM_TEXT.splitlines() if line.lstrip().startswith("#"))
check("the comments of the Off script no longer say that nothing will end a run the guard could not prove: they say the guard looks again at its next minute tick, ends the run only on proof and otherwise tells the owner in a notice (P96SF-3)",
      "Nothing is pending and nothing will end it" not in PERM_HDR and "looks again at its next minute tick" in PERM_HDR and "looks again at every minute tick" in PERM_HDR and "tells the owner in a notice" in PERM_HDR, "")


# ===========================================================================================================================
print("[6] an owner's own run is never taken for ECCO's, and never left alone silently (P96SF-1, P96SF-2); a tick mark judges the price (P96SF-4)")
REASON = "input_text.ecco_auto_guard_stop_reason_free_power"
UNPROVEN = "ecco_lease_guard_auto_unproven"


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
check("... and the notice names what ECCO does and what the owner can do, in plain words", all(x in w.notifications[UNPROVEN]["message"] for x in ("leaves it alone", "END FREE POWER - RESTORE NOW", "timer, dead-man and restore")), str(w.notifications.get(UNPROVEN)))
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
print("[7] mutation: each new rule is needed")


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
    r = restart_unknown_case("off", 60.0, pkgs=pk)
    if r["after"] != 1:
        bad.append("FPD-22 an unreadable start button after a restart leaves the run unmarked")
    r = restart_unknown_case("hold", 80.0, pkgs=pk)
    if r["after"] != 1:
        bad.append("FPD-22 a hold after a restart with an unreadable button does not end the run")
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
    w.set(STARTBTN, "unknown")
    w.set(SCRIPT, "off")
    run(w, 20)
    w.set(REASON, f"RESTART;{int(B) + 7200}")             # the restart note of ANOTHER booking
    lease_on(w)
    w.set(HOLD, "held")
    run(w, 150)
    if d.presses != 0 or not w.state(BOOKING).startswith("STARTING;"):
        bad.append("P96SF-5 the restart note of another booking makes an unreadable start button the script's")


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


CASES = {"20": case_20, "21": case_21, "22t": case_22_tick, "22u": case_22_unread, "sf1": case_sf1, "sf1r": case_sf1_readable, "sf2": case_sf2, "sf4": case_sf4,
         "22n": case_22_other_note, "22o": case_22_owner, "22w": case_22_window}


def battery(guard=None, perm=None, cases=("20", "21", "22t", "22u", "sf1", "sf1r", "sf2", "sf4", "22n", "22o", "22w")) -> list[str]:
    """One compact case per new rule, against mutated packages. Returns the names of the rules that failed."""
    bad: list[str] = []
    pk = [FPS, GATE, perm or PERM, EVID, SESS, guard or GUARD, MSG]
    try:
        for c in cases:
            CASES[c](pk, bad)
    except Exception as exc:  # noqa: BLE001
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


ctl = battery()
check("control: the unmutated packages pass the whole battery", ctl == [], str(ctl))
GM = [
    ("a press after the armed helper turned off still counts (FPD-20)", "          press_after_off: \"{{ armed_off_ts > 0 and press_ts > armed_off_ts + 1 }}\"", "          press_after_off: \"{{ false }}\"", ("20",)),
    ("the armed helper's off time is never read (FPD-20)", "{{ as_timestamp(ar.last_changed, 0) if (ar is not none and ar.state == 'off') else 0 }}", "{{ 0 }}", ("20",)),
    ("the mark is never retried at the minute tick (FPD-22)", "((trigger.id == 'tick' and press_ours) or", "((false and press_ours) or", ("22t",)),
    ("a mark at the tick judges nothing (FPD-22)", "          late_mark: \"{{ mark_late and trigger.id == 'tick' }}\"", "          late_mark: \"{{ false }}\"", ("22t",)),
    ("an unreadable start button is never the script's (FPD-22)", "          press_unread_ours: \"{{ b_start > 0 and press_unread and restart_seen and not o_owner }}\"", "          press_unread_ours: \"{{ false }}\"", ("22u",)),
    ("an unreadable start button counts without a restart note (FPD-22)", "press_unread and restart_seen and not o_owner", "press_unread and not o_owner", ("22u",)),
    ("a rejected lease is never remembered (P96SF-1)", "                value_template: \"{{ foreign_now }}\"", "                value_template: \"{{ false }}\"", ("sf1", "sf2")),
    ("a rejected lease can still be marked at the lease edge (P96SF-1)", "and press_ours and not foreign_seen)) }}\"", "and press_ours)) }}\"", ("sf1r",)),
    ("a rejected lease can still be marked at a minute tick (P96SF-1)", "b_status == 'STARTING' and not foreign_seen and ((trigger.id", "b_status == 'STARTING' and ((trigger.id", ("sf1r",)),
    ("the Home Assistant start wipes the rejected-lease note (P96SF-1)", " or rs == 'FOREIGN;' ~ (bk[2] | int(0))", "", ("sf1",)),
    ("the Home Assistant start overwrites the rejected-lease note with the restart note (P96SF-1)", " != 'FOREIGN;' ~ ((states('input_text.ecco_auto_booking_free_power').split(';') + ['', '', ''])[2] | int(0))", " != 'NONE;'", ("sf1",)),
    ("the owner is never told about a run ECCO leaves alone (P96SF-1)", "and age >= 60 and age < 120 }}", "and false }}", ("sf1",)),
    ("a mark at the minute tick does not judge the price (P96SF-4)", " or trigger.id == 'lease' or late_mark }}", " or trigger.id == 'lease' }}", ("sf4",)),
    ("a late mark outside the booking window (P96SF-5)", "mark_late: \"{{ lease_on_now and in_window and b_status", "mark_late: \"{{ lease_on_now and b_status", ("22w",)),
    ("a restart note of any booking is accepted (P96SF-5)", "restart_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power') == 'RESTART;' ~ b_start }}\"", "restart_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power').startswith('RESTART;') }}\"", ("22n",)),
    ("an unreadable start button counts for an owner's booking (P96SF-5)", "press_unread and restart_seen and not o_owner }}", "press_unread and restart_seen }}", ("22o",)),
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
