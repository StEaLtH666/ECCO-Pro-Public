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

  [9] round 11    (27 Dec 2026, decisions E-1 to E-6, review findings RSF6-1 to RSF6-6) a run is ECCO's only on POSITIVE identification of the press: the start script writes the context id of its own run into a helper right
                  before each press and the guard compares it, at the press, with the context id of the button's state change (the simulator gives every state change and every script run a context id, and the button
                  model gives a press the id of the run that made it); any other press writes the FOREIGN note. Section [7h] reproduces the three chains of the re-check with the real packages (they fail against the guard of
                  0babacc5), the press mark cases, the BOOKED mark that needs the stored context id, the two words of E-3, the Off answer for a disproved run, the told-once rule over several minute ticks, the restart case,
                  a result that changes while the guard's run is under way, and the stated residual (a press that Home Assistant's start button did not see), each with mutants in section [8]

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


def owner_start(w, d, at, bound=6, user=None, ctx=None, unseen=False):
    """The owner's own Free Power start (stage, arm, press the dongle's own start button) at `at`; retried a bounded number of times if the dongle's gate refuses it. `user`: the press is a call of that
    Home Assistant user (the dashboard, the phone: its state change carries his user id, lab fact UID_HUMAN_WS); `ctx`: the whole context of the press (a test of a context that cannot be read); `unseen` (round 11):
    the press reaches the dongle by a route other than Home Assistant's button (no state change of the start button in Home Assistant: the guard never compares it)."""
    state = {"n": 0}

    def press():
        saved = getattr(w, "state_ctx", None)
        if ctx is not None:
            w.state_ctx = dict(ctx)
        elif user is not None:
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
    check(f"[control, tx {tx:g} s] the script's own press followed by an Off 3 s later: marked STARTED, End pressed once after the lease came on, the run is over, and the Off answered CHECKING (the run was not proven yet when he tapped Off, round 9, D-11 d)",
          "STARTED" in status_path(w) and len([t for t in d.end_presses if t0 is not None and t >= t0]) == 1 and w.state(ACTIVE) == "off" and ans.startswith("CHECKING") and "ENDING" not in ans, f"{status_path(w)} {d.end_presses} {w.state(ACTIVE)} {ans}")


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
      not r["ans"].startswith("ENDING") and r["ans"].startswith("CHECKING") and "within a minute" in r["ans"] and "will not end it" in r["ans"] and "END FREE POWER - RESTORE NOW" in r["ans"] and "ENDING" not in r["ans"] and len(r["ans"]) <= 255, r["ans"])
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


HELPER = "input_text.ecco_free_power_start_press_context"


def own_ctx(w):
    """E-2 (round 11): the start script's OWN press. The script writes the context id of its run into the helper right before it presses, and its press carries that id (lab facts CID1, CID4). Returns the context
    of that press. A press of anybody else carries another id."""
    cid = T.new_ctx_id("run")
    w.set(HELPER, cid)
    return {"user_id": None, "id": cid}


def press_with(w, ctx, value=None):
    """A press of the start button (a state change) made with the given context (id and user id)."""
    saved = getattr(w, "state_ctx", None)
    w.state_ctx = dict(ctx)
    try:
        w.set(STARTBTN, value if value is not None else S.local_str(w.t))
    finally:
        w.state_ctx = saved


def pressed(w):
    """The start script's own press (matched context id), then one second."""
    press_with(w, own_ctx(w))
    run(w, 1)


def owner_pressed(w):
    """A press of the dongle's start button that is NOT the start script's (the owner's own press, or another automation's): a fresh context id, the helper is not touched; then one second."""
    press_with(w, {"user_id": None, "id": T.new_ctx_id("owner")})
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
off_answer("STARTING, the lease flag reads off (the start may be under way, nothing proves yet that it is ECCO's)", "CHECKING", step=s_script_off)
off_answer("STARTING, the lease flag cannot be read (a link drop in the start)", "CHECKING", step=s_link_down)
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
check("an Off tapped 3 s into a start and a restart at 6 s: the Off is kept: the run is marked and ended once after the lease came on (the Off answered CHECKING: the run was not proven yet)", "STARTED" in status_path(w_off) and r["ans"].startswith("CHECKING")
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
      and "ECCO will not end that run by itself for those five reasons" in SAFETY and "the dongle's own timer still ends it at its end time" in SAFETY and "its other protective stops above act on their own causes" in SAFETY
      and "TWO DIFFERENT THINGS, KEPT APART" in GUARD_HDR and "THE DONGLE'S OWN PROTECTIVE STOPS: its lease timer, its dead-man switch" in GUARD_HDR and "its import ceiling guard, its independent F4 stop and the owner's own End" in GUARD_HDR
      and "AUTOMATIC ENDING BY THIS GUARD, for its five reasons below" in GUARD_HDR and "ONLY to a run this guard can PROVE ECCO started" in GUARD_HDR
      and "THE PLAIN COST: if the start-button time of ECCO's own run can never be read" in GUARD_HDR and "this guard will not end that run by itself for those five reasons" in GUARD_HDR
      and "Two different things are kept apart" in CONTRACT and "it happens ONLY to a run the guard can PROVE ECCO started" in CONTRACT and "ECCO will not end that run by itself for those five reasons" in CONTRACT, "")
check("[RSF3-1, RSF3-2, D-10(a)] the guard header and the contract say that an unreadable start-button time NEVER marks a run as ECCO's, also after a restart, and that a BOOKED booking needs the readable press time too",
      "NEVER marks a run as ECCO's, also not after a restart whose note names this booking" in GUARD_HDR and "An unreadable start-button time is NEVER proof" in GUARD_HDR and "a BOOKED booking (a press the press mark never saw) needs the same readable time" in GUARD_HDR
      and "never counts as the script's press (round 8, decision D-10" in CONTRACT and "a BOOKED booking" in CONTRACT and "is marked at the lease edge only when the readable press time proves the script's own press" in CONTRACT, "")
check("[RSF3-6, D-11 c] the raw start button while the start script retries is no longer 'the one named exception': SAFETY.md, the guard header and the contract say that a press that carries a user id is never ECCO's (proven on the isolated Home Assistant only; the live proof is owed) and say plainly what stays open (another automation, a press Home Assistant did not see being made)",
      "a press that carries a user id is never taken for ECCO's" in SAFETY and "isolated test Home Assistant only" in SAFETY and "a press by another automation of your house" in SAFETY and "which is the safe direction" in SAFETY
      and "the one named exception" not in SAFETY and "(one named exception below)" not in SAFETY
      and "A PRESS THAT CARRIES A USER ID IS NEVER ECCO'S" in GUARD_HDR and "WHAT STAYS OPEN, said plainly" in GUARD_HDR and "ANOTHER AUTOMATION of the house" in GUARD_HDR and "the live proof needs one real press on a supervised day" in GUARD_HDR
      and "THE ONE NAMED EXCEPTION" not in GUARD_HDR and "accepted exception" not in GUARD_HDR
      and "A press that carries a user id is never ECCO's" in CONTRACT and "The live proof of the user id needs one real press on a supervised day" in CONTRACT and "ANOTHER automation of the house" in CONTRACT and "the one named exception" not in CONTRACT, "")
check("[RSF3-3, RSF3-4] decision D-3 and its words are gone: no OPEN ON PURPOSE paragraph about an owner run that may be ended, no 'ending a run is the safe direction', no unreadable button accepted in one case",
      all("decision D-3" not in x and "(D-3)" not in x for x in (SAFETY, CONTRACT, GUARD_TEXT, PERM_TEXT)) and "OPEN ON PURPOSE (SF2-R2" not in GUARD_HDR
      and all("ending a run is the safe direction" not in x.lower() for x in (SAFETY, CONTRACT, GUARD_HDR))
      and "Home Assistant was restarting at the moment you pressed the start button yourself" not in SAFETY and "may be ended; his settings are put back" not in CONTRACT
      and "is accepted only in the one case above" not in GUARD_HDR and "the press is taken to be the start script's own" not in GUARD_HDR
      and "press_unread_ours" not in GUARD_TEXT.replace("press_unread_ours is gone", ""), "")
check("SAFETY.md, the guard header and the contract say the dead-man in plain words (a safety stop that works by itself when contact is lost) and no text of the owner's says 'dead-man and restore' any more",
      "dead-man switch (a safety stop that works by itself when contact is lost)" in SAFETY and "dead-man switch (a safety stop that works by itself when contact is lost)" in GUARD_HDR and "dead-man and restore" not in SAFETY and "dead-man and restore" not in GUARD_TEXT, "")
check("the guard header and the contract name the round-7 rules: the note at the press, the press time as the evidence, the two wordings, and the round-8 decision D-10",
      "A press that was NOT the script's is written down THE MOMENT IT IS MADE" in GUARD_HDR and "ecco_lease_guard_auto_press_foreign" in GUARD_HDR and "the press time ITSELF must show" in GUARD_HDR
      and "Round 7 (26 Dec 2026" in CONTRACT and "ecco_lease_guard_auto_press_foreign" in CONTRACT and "cannot prove yet that it started the run, looks again every minute" in CONTRACT
      and "Round 8 (26 Dec 2026" in CONTRACT and "decision D-10" in GUARD_HDR and "decision D-10" in CONTRACT, "")
PERM_HDR = " ".join(line.strip().lstrip("#").strip() for line in PERM_TEXT.splitlines() if line.lstrip().startswith("#"))
check("[D-11 a to f, D-12] SAFETY.md, the guard header, the contract and the Off script's comments state the round 9 rules as built: the proof (the booked start bound, the script's own result, the lease after the press), the user id, the Off answer that promises only what is provable, the SETTING reason as a routine soft reason, and what each dongle stop does",
      "the dongle's run began after the press of the start button" in SAFETY and "never blocked, refused, cancelled or empty" in SAFETY and "says CHECKING, never ENDING and never the plain OK" in SAFETY
      and "routine soft reason of ECCO in Home Assistant, not an emergency stop" in SAFETY and "does not read the ceiling value in Home Assistant" in SAFETY and "leave your settings as they are until you restore them" in SAFETY and "C3-GAP" in SAFETY and "C3-GAP" in GUARD_HDR and "C3-GAP" in CONTRACT
      and "its End press asks the dongle to put your settings back" in SAFETY and "the End press asks the dongle to put the settings saved before the run back" in GUARD_HDR and "the End press asks the dongle to put the settings back" in CONTRACT
      and "so this is safe, only unwelcome" not in GUARD_HDR and "while ECCO's booking for it is still open" in SAFETY and "while ECCO's booking for it is still open" in GUARD_HDR and "while the booking is still open (BOOKED or STARTING)" in CONTRACT
      and "WHAT THE PROOF IS (round 9" in GUARD_HDR and "at or after the booked start minus one second" in GUARD_HDR and "turned on at or after the press and not before it" in GUARD_HDR and "never BLOCKED, refused, cancelled, empty" in GUARD_HDR
      and "THIS IS A ROUTINE SOFT REASON OF THE HOME ASSISTANT GUARD, NOT AN EMERGENCY STOP" in GUARD_HDR and "never reads the Home Assistant ceiling value" in GUARD_HDR and "leave the settings as they are until the owner restores them" in GUARD_HDR
      and "Round 9 (26 Dec 2026" in CONTRACT and "routine soft reason of the Home Assistant guard, not an emergency stop" in CONTRACT and "never reads the Home Assistant ceiling value" in CONTRACT and "leave the settings as they are until the owner restores them" in CONTRACT
      and "ENDING ONLY for a run the guard has PROVEN to be ECCO's" in " ".join(line.strip().lstrip("#").strip() for line in PERM_TEXT.splitlines() if line.lstrip().startswith("#")), "")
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


def silent_button(w, ha, t, own=False):
    """The start button's time changes WITHOUT a state-change event (Home Assistant was not looking: it was restarting, or the link was down): only a later read sees the new time. The simulator finds a
    state trigger by comparing each automation's last look with the states, so the last look of every automation is moved along too. Round 11 (E-2): the stored context of the button is a fresh one (nothing
    matches), or, with `own`, the start script's own press context (the id is in the helper: the stored context was not lost)."""
    if not hasattr(w, "ctx_of"):
        w.ctx_of = {}
    ctx = own_ctx(w) if own else {"user_id": None, "id": T.new_ctx_id("silent")}          # (the helper is written FIRST: its write polls the automations, which must not see the button change yet)
    w.states[STARTBTN] = (S.local_str(t), {})
    w.ctx_of[STARTBTN] = ctx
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
    owner_pressed(w)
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
    window), status (the booking says STARTED: since round 13 a later run, see RSF8-1), judged (the booking says JUDGED), early (the press time is from before the booking's window), armed (the start script is still running and the armed helper turned off a few seconds
    before the press: the press time alone shows it)."""
    if kind == "armed":
        w, ha, d = uworld(guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
        w.set(FP_ARMED, "off")
        run(w, 5)
        silent_button(w, ha, w.t - 1.0)
        lease_on(w)
        return w, d
    w, ha, d = owner_press_world(status=("STARTED" if kind == "status" else "JUDGED" if kind == "judged" else "STARTING"), pk=pk)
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
    if kind in ("status", "status_booked", "status_over"):
        w, ha, d = owner_press_world(status=("STARTED" if kind in ("status", "status_over") else "BOOKED"), pk=pk)
        if kind == "status":
            lease_on(w)             # round 12 (F-1): ECCO's own run is going on, so a second press is refused by the dongle and is no foreign start; with the lease off (status_over) the run is over and a press starts another run
        owner_pressed(w)
        return w, d
    w, ha, d = (uworld(guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None)) if kind == "late" else owner_press_world(pk=pk))
    if kind == "late":
        w.run_until(B + 1100.0)
        owner_pressed(w)
    elif kind == "stale":
        run(w, 100)
        w.set(STARTBTN, S.local_str(w.t - 60.0))          # a press made after the script finished, but a minute old when it is first seen
        run(w, 5)
    elif kind == "window":
        w.run_until(B + 3930.0)
        owner_pressed(w)
    else:
        owner_pressed(w)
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
for kind, why in (("window", "the lease reads on after the booking's window"), ("judged", "the booking says JUDGED (its verdict is in)"), ("early", "the press time is from before the booking's window")):
    w, d = edge_note(kind)
    check(f"[the lease edge] no note when {why}", not foreign_times(w), f"{foreign_times(w)} {w.state(BOOKING)}")
# round 13 (RSF8-1, one booking one run): a booking that says STARTED, with a press that is LATER than its STARTED mark and a lease that turned on after that press, is a later run: the note FOREIGN is written (it used to be
# the rule that a STARTED booking is never touched by the lease-edge note; that rule is superseded by round 12 F-1 and RSF8-1), the booking still says STARTED and no End is pressed
w, d = edge_note("status")
check("[the lease edge, RSF8-1] the booking says STARTED and the press is later than its mark with a lease that turned on after it: a later run, the note FOREIGN is written, the booking stays STARTED, nothing is pressed",
      w.state(REASON) == f"FOREIGN;{int(B)}" and w.state(BOOKING).startswith("STARTED;") and d.presses == 0, f"{w.state(REASON)} {w.state(BOOKING)} {d.presses}")
# the press itself
w, d = press_note("ok")
check("[the press] a press made after the script finished is written down at once (before any lease), the booking stays STARTING", w.state(REASON) == f"FOREIGN;{int(B)}" and w.state(BOOKING).startswith("STARTING;"), f"{w.state(REASON)} {w.state(BOOKING)}")
for kind, why in (("late", "the press is later than the script presses (the script is still marked running)"), ):
    w, d = press_note(kind)
    check(f"[the press] a note when {why}", w.state(REASON) == f"FOREIGN;{int(B)}", f"{w.state(REASON)}")
for kind, why in (("stale", "the press time is 2 minutes old"), ("status", "the booking says STARTED and the lease reads on (ECCO's own run is going: a second press is refused by the dongle, round 12)"), ("window", "the press comes after the booking's window")):
    w, d = press_note(kind)
    check(f"[the press] no note when {why}", not foreign_times(w), f"{foreign_times(w)} {w.state(BOOKING)}")
w, d = press_note("status_booked")
check("[the press, E-2] a note when the booking says BOOKED: any press that is not positively ECCO's is written down while the booking says BOOKED or STARTING (the old rule wrote it only for a person)", w.state(REASON) == f"FOREIGN;{int(B)}", f"{w.state(REASON)} {w.state(BOOKING)}")
w, d = press_note("status_over")
check("[the press, round 12, F-1] a note when the booking says STARTED and the lease reads OFF (ECCO's own run is over, a press now starts another run: one booking, one run)", w.state(REASON) == f"FOREIGN;{int(B)}", f"{w.state(REASON)} {w.state(BOOKING)}")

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


def booked_proof(pk=None, late=False, origin="auto", own=True):
    """CONTROL (the script's own press the press mark never saw, the start script still running): the press time is readable and proves it, silently (no state change reaches the press mark). `late`: the button is
    unavailable at the lease edge and readable again at the next minute tick."""
    w, ha, d = uworld(status="BOOKED", origin=origin, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(FP_LAST, "STARTING - 3000W until 11:30")        # round 9 (D-11 a): the script's own result for this booking says that it pressed (written since a minute before the booked start)
    if late:
        w.set(STARTBTN, "unavailable")
        lease_on(w)
        silent_button(w, ha, B + 1.0, own=own)
        run(w, 75)
        mid = w.state(BOOKING).split(";")[0]
        w.set(HOLD, "held")
        run(w, 20)
        return w, d, mid
    silent_button(w, ha, w.t, own=own)
    lease_on(w)
    mid = w.state(BOOKING).split(";")[0]
    w.set(HOLD, "held")
    run(w, 20)
    return w, d, mid


for button, at in (("readable", -100.0), ("unknown", -100.0), ("unavailable", -100.0), ("readable", -30.0), ("unknown", -30.0), ("readable", 1.0), ("unavailable", 1.0)):
    w, d = booked_world(button, at)
    tag = f"[an owner's own start {-at:g} s {'before' if at < 0 else 'after'} the booked start, the start script never ran, the booking says BOOKED, his start button reads {button}, a hold is set]"
    check(f"{tag} the run is NOT marked STARTED and no End is pressed", w.state(BOOKING).startswith("BOOKED;") and d.presses == 0 and w.state(ACTIVE) == "on", f"{w.state(BOOKING)} {d.presses} {w.state(ACTIVE)}")
    want_words = "leaves this run alone" if (button == "readable" and at >= -60.0) else "cannot prove yet"          # E-2: a press inside the booking's window (from a minute before the start) is written down as foreign at once
    check(f"{tag} the owner is told that ECCO {'leaves the run alone (the press is written down at the press, E-2)' if want_words == 'leaves this run alone' else 'cannot prove yet that it started the run'}", UNPROVEN in w.notifications and want_words in notice_text(w) and "END FREE POWER - RESTORE NOW" in notice_text(w), notice_text(w)[:90])
w, d, mid = booked_proof()
check("[CONTROL: the script's own press that the press mark never saw, readable and made while the start script runs] the BOOKED booking is marked STARTED at the lease edge, and a hold set afterwards ends it once", mid == "STARTED" and d.presses == 1, f"{mid} {d.presses}")
w, d, mid = booked_proof(late=True)
check("[CONTROL: the same press, the start button unavailable at the lease edge] not marked at the edge, marked at the next minute tick, and a hold set afterwards ends it once", mid == "STARTED" and d.presses == 1 and UNPROVEN not in w.notifications, f"{mid} {d.presses} {list(w.notifications)}")
for origin, why in (("owner", "the origin record says OWNER (a booking the owner armed)"), ("none", "the origin record is empty (cleared)")):
    w, d, mid = booked_proof(origin=origin)
    check(f"[CONTROL: the same proving press, but {why}] a BOOKED booking that is not the arranger's is never marked: nothing pressed", mid == "BOOKED" and d.presses == 0, f"{mid} {d.presses}")


# ===========================================================================================================================
print("[7d] round 9 (decision D-11 a, RSF4-1, and b): an owner's press BEFORE the booked start never marks the run; a BOOKED mark also needs the script's own result; a lease that began before the press is not the press's")


def early_owner_press(before, cause, match_end=True, tx=6.0, pkgs=None, user=None):
    """RSF4-1 (the chain of the review, reproduced at 91c12c75: the run was marked STARTED and End was pressed): the owner presses the raw start button `before` s BEFORE the booked 13:00 start; the start
    script then finds Free Power active (or a start in progress) and never presses. `match_end`: the owner's run ends when the booking says (so the end-time reason is not what ends it). cause: hold, off, none."""
    w, ha, d = eworld(tx, pkgs=pkgs)
    w.run_until(D0 - 130.0)
    if match_end:
        d.duration = int(w.state(BOOKING).split(";")[5])
    owner_start(w, d, D0 - before, user=user)
    w.run_until(D0 + 30.0)
    ans = ""
    if cause == "hold":
        w.set(HOLD, "held")
    elif cause == "off":
        ans = off(ha, w)
    w.run_until(D0 + 400.0)
    return dict(w=w, d=d, ends=len(d.end_presses), hist=status_path(w), active=w.state(ACTIVE), booking=w.state(BOOKING), ans=ans, presses=len(d.press_log), starts=d.successes, notes=foreign_times(w), rec=w.state(FP_LAST))


for before, tx in ((5.0, 6.0), (30.0, 6.0), (50.0, 6.0), (30.0, 40.0)):
    for cause, me in (("hold", True), ("off", True), ("none", False)):
        r = early_owner_press(before, cause, me, tx)
        tag = f"[the owner presses the start button {before:g} s before the booked start (tx {tx:g} s), then {cause if cause != 'none' else 'nothing, and the end time of his run differs from the booking'}]"
        check(f"{tag} (setup) only the owner's press was made (the start script found Free Power active or a start in progress and never pressed) and his run is going on", r["presses"] == 1 and r["starts"] == 1 and r["active"] == "on", f"{r['presses']} {r['starts']} {r['active']}")
        check(f"{tag} the run is NOT marked STARTED, and no End is pressed", "STARTED" not in r["hist"] and not r["booking"].startswith("STARTED;") and r["ends"] == 0, f"{r['hist']} {r['booking']} {r['ends']}")
r = early_owner_press(30.0, "hold", True, 6.0, user=OWNER)
check("[the owner presses the start button from the dashboard 30 s before the booked start, then a hold] his user id is in the press, the note FOREIGN is written at the press (before the booked start), the run is left alone",
      r["notes"] and r["w"].state(REASON) == f"FOREIGN;{int(D0)}" and r["ends"] == 0 and "STARTED" not in r["hist"] and r["notes"][0] < D0, f"{r['notes']} {r['w'].state(REASON)} {r['ends']}")


def booked_rec_world(rec, press_at=1.0, lease_after=0.5, rec_changed=None, pk=None, hold=True, origin="auto"):
    """RSF4-1: the booking says BOOKED (the press mark never saw the press: the start script is running, the armed helper is on); the script's own result text is `rec` (`rec_changed`: the time it was last written,
    default: now, after the booked start); the start button's readable press time is `press_at` s from the booked start (a silent change: no press event reaches the press mark), and the lease turns on `lease_after` s
    after it (never before the clock reaches the press time). A hold is set once the lease reads on."""
    w, ha, d = uworld(status="BOOKED", origin=origin, t_after=0.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(FP_LAST, rec)
    if rec_changed is not None:
        w.changed_at[FP_LAST] = rec_changed
    silent_button(w, ha, B + press_at, own=True)
    w.run_until(B + max(press_at, 0.0) + lease_after)
    lease_on(w)
    if hold:
        w.set(HOLD, "held")
    run(w, 100)
    return w, d


REC_YES = ["STARTING - 3000W until 11:30", "STARTED OK - 3000W for 60 min (attempt 1; ends by 11:30)",
           "FAILED TO START - STARTING - taking fresh inverter snapshot (start transaction began on attempt 1; not retried)"]
# round 11 (E-3): the script's text for a press that got no answer. It proves nothing about WHO pressed (the run may be another press's or a late start of the script's own that the script could not confirm): never proof
REC_UNCONF = "FAILED TO START - no answer from the dongle to attempt 1; outcome unconfirmed, not retried (last status: x)"
REC_NO = ["", "BLOCKED - Free Power already active", "BLOCKED - requested 9000W outside safe range 500-8000W", "CANCELLED - scheduled Free Power cancelled before it started",
          "STARTING - attempt 1 refused at the start gate (REJECTED - x); nothing written; retrying until 11:30", "FAILED TO START - REJECTED - x (attempt 1; nothing written)",
          "STARTING - attempt 2 waiting: dongle offline, limit unavailable or another write in progress; retrying until 11:30", "STARTING - attempt 1 never reached the dongle (no start counted); retrying until 11:30",
          "STARTING - attempt 1: arm or staged values not confirmed; nothing pressed; retrying until 11:30",
          "FAILED TO START - retries ended at 11:00: x; Free Power is active now, but this run did not confirm that it started it",
          "FAILED TO START - authorised window ends 11:30; not started (x)", "ARMED - 2026-12-28 10:30:00 - 60 min - 3000W", REC_UNCONF]
for rec in REC_YES:
    w, d = booked_rec_world(rec)
    check(f"[BOOKED, the script's own result says it pressed: {rec[:48]!r}] the readable press at the booked start proves it: marked STARTED at the lease edge, and a hold set afterwards ends it once, no notice", w.state(BOOKING).startswith("STARTED;") and d.presses == 1 and UNPROVEN not in w.notifications, f"{w.state(BOOKING)} {d.presses} {list(w.notifications)}")
for rec in REC_NO:
    w, d = booked_rec_world(rec)
    check(f"[BOOKED, the script's own result does not say it pressed: {rec[:48]!r}] not marked, nothing pressed, and the owner is told that ECCO cannot prove yet that it started the run", w.state(BOOKING).startswith("BOOKED;") and d.presses == 0 and "cannot prove yet" in notice_text(w), f"{w.state(BOOKING)} {d.presses} {notice_text(w)[:50]}")
w, d = booked_rec_world(REC_YES[1], rec_changed=B - 3600.0)
check("[BOOKED, STARTED OK from an hour before the booked start] a result written before the booking's window is not this booking's: not marked, nothing pressed", w.state(BOOKING).startswith("BOOKED;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")
for press_at, want in ((-0.5, True), (0.0, True), (-2.0, False), (-30.0, False), (-60.0, False)):
    w, d = booked_rec_world(REC_YES[0], press_at=press_at)
    check(f"[BOOKED, the press is {press_at:g} s from the booked start, the script's result is good] {'marked: the script cannot press more than a second before its start' if want else 'NOT marked: the press is more than a second before the booked start (the script cannot press earlier: it was the owner)'}",
          w.state(BOOKING).startswith("STARTED;") == want and d.presses == (1 if want else 0), f"{w.state(BOOKING)} {d.presses}")
# the retry of a refused first attempt: marked later, never lost
w, ha, d = uworld(status="BOOKED", origin="auto", t_after=0.0)
w.set(FP_LAST, REC_NO[4])
silent_button(w, ha, B + 1.0, own=True)
w.run_until(B + 1.5)
lease_on(w)
w.set(HOLD, "held")
mid = (w.state(BOOKING).split(";")[0], d.presses)
w.set(FP_LAST, REC_YES[1])
run(w, 70)
check("[BOOKED, the first attempt was refused and the retry started the run] at the lease edge the result still says refused: not marked yet, nothing pressed; the script's STARTED OK then marks it at the next minute tick and the hold ends it once", mid == ("BOOKED", 0) and w.state(BOOKING).startswith("STARTED;") and d.presses == 1, f"{mid} {w.state(BOOKING)} {d.presses}")


def early_lease_world(status, rec, link_drop=False, pk=None, press_ok_record_at=0.5):
    """RSF4-2 (decision D-11 b; the builder's open gap of round 8): the owner's own run began 1000 s before the booked start (the lease flag turned on then); the start script's own press, inside the booking's
    window, was refused by the dongle (a press the dongle refused started nothing); its result is `rec`. `link_drop`: the lease flag then drops and comes back, so that its last change is AFTER the press. A hold follows."""
    w, ha, d = uworld(status=status, origin="auto", t_after=-1000.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(STATUS, "ACTIVE - VERIFIED OK; 155A grid charge")
    w.set(ENDS_AT, S.local_str(B + 3600))
    w.set(ACTIVE, "on")
    w.run_until(B + press_ok_record_at)
    w.set(FP_LAST, rec)
    w.run_until(B + 1.0)
    pressed(w)
    if link_drop:
        w.run_until(B + 20.0)
        w.set(ACTIVE, "unavailable")
        w.run_until(B + 30.0)
        w.set(ACTIVE, "on")
    w.run_until(B + 90.0)
    mid = w.state(BOOKING).split(";")[0]
    w.set(HOLD, "held")
    w.run_until(B + 250.0)
    return w, d, mid


EARLY_REFUSED = "FAILED TO START - REJECTED - Free Power already active (attempt 1; nothing written)"
for status in ("BOOKED", "STARTING"):
    for rec, what in ((EARLY_REFUSED, "its result says the dongle refused it"), (REC_YES[0], "its result still says a start is under way")):
        w, d, mid = early_lease_world(status, rec)
        check(f"[the owner's lease began 1000 s before the booked start, the script's own press was made at the booked start, booking {status}, {what}] the lease turned on before the press, so the press did not start it: not marked, nothing pressed even with a hold",
              "STARTED" not in (mid, w.state(BOOKING).split(";")[0]) and d.presses == 0 and w.state(ACTIVE) == "on", f"{mid} {w.state(BOOKING)} {d.presses}")
    w, d, mid = early_lease_world(status, EARLY_REFUSED, link_drop=True)
    check(f"[the same, then a short link drop after the press so that the lease flag's last change is later than the press, booking {status}] the script's own result still says that the dongle refused the press (nothing written): not marked, nothing pressed",
          "STARTED" not in (mid, w.state(BOOKING).split(";")[0]) and d.presses == 0, f"{mid} {w.state(BOOKING)} {d.presses}")
w, d, mid = early_lease_world("BOOKED", EARLY_REFUSED)
check("[the owner's lease began 1000 s early, the script's own press, booking BOOKED then STARTING by the press mark] the owner is told that ECCO cannot prove yet (the notice counts from the press mark, not from a lease that began long before)", "cannot prove yet" in notice_text(w), f"{list(w.notifications)} {notice_text(w)[:50]}")
# control: the lease flag turns on AFTER the press (the normal order), a good result: marked, and a hold ends it once
w, ha, d = uworld(status="STARTING", origin="auto", t_after=1.0)
w.set(FP_LAST, REC_YES[0])
pressed(w)
w.set(SCRIPT, "off")
lease_on(w)
w.set(HOLD, "held")
run(w, 60)
check("[control: the lease flag turns on after the press, the script's result is good] marked STARTED at the lease edge and a hold ends it once", w.state(BOOKING).startswith("STARTED;") and d.presses == 1, f"{w.state(BOOKING)} {d.presses}")


# ===========================================================================================================================
print("[7e] round 9 (decision D-11 c): a press that carries a user id is never ECCO's; the Off answer promises only what is provable (D-11 d)")


def person_during_retry(mode, restart=False, pkgs=None, hold=True, ntp_retry=True):
    """RSF3-6 (the chain of the review, reproduced at 91c12c75: the run was marked STARTED and ended): the start script's first attempt is refused (the dongle's clock is not valid yet) and it retries; the schedule is
    still armed (the owner did NOT tap Off); at +3.5 s the dongle is fine again and `mode` presses the dongle's start button at +5 s: person (a dashboard call by the owner: his user id is in the state change),
    other_automation (a press made by another automation of the house: no user id), unreadable (a context that cannot be read), script_by_person (the owner started the start script himself: every press of
    that run, also the nested one, carries his user id)."""
    w, ha, d = T.e2e_world(pkgs or ALL_PKGS)
    d.transaction_s = 6.0
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    w.run_until(D0 - 5.0)
    if mode == "script_by_person":
        d.press_user = OWNER
    d.flags["ntp_bad"] = True
    to_press(w, d)
    P0 = d.press_log[0]
    w.run_until(P0 + 3.0)
    d.flags["ntp_bad"] = False
    if mode in ("person", "other_automation", "unreadable"):
        owner_start(w, d, P0 + 4.0, user=(OWNER if mode == "person" else None), ctx=({"unreadable": True} if mode == "unreadable" else None))
    w.run_until(P0 + 20.0)
    if restart:
        ha = restart_real(w, ha, pkgs or PKG_LIST, 10.0)
        getattr(w, "ctx_of", {}).clear()                      # a restart gives every state a fresh context (lab fact CONTEXT_RESTART): the user id is gone, only the note can keep it
    w.run_until(P0 + 90.0)
    if hold:
        w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    return dict(w=w, d=d, P0=P0, hist=status_path(w), ends=len(d.end_presses), active=w.state(ACTIVE), reason=w.state(REASON), notes=foreign_times(w), starts=d.successes, booking=w.state(BOOKING))


for mode, restarted in (("person", False), ("person", True), ("script_by_person", False)):
    r = person_during_retry(mode, restart=restarted)
    tag = {"person": "[the owner presses the start button from the dashboard while the start script retries a refused start and the schedule is still armed" + (", then Home Assistant restarts (the user id is gone)" if restarted else "") + ", then a hold]",
           "script_by_person": "[the owner starts the ECCO start script himself (the nested press inherits his user id; the run is left alone, the safe direction), then a hold]"}[mode]
    check(f"{tag} (setup) the run is going on and it was not started by a second press of the script", r["starts"] == 1 and r["active"] == "on", f"{r['starts']} {r['active']}")
    check(f"{tag} the press carries a user id: it is never ECCO's: not marked STARTED, no End pressed although a hold is set", "STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on", f"{r['hist']} {r['ends']} {r['active']}")
    check(f"{tag} the user id is read AT the press and kept in the note FOREIGN (also through the restart)" + (", written at the press (a few seconds in), before any lease" if mode == "person" else ""),
          r["reason"] == f"FOREIGN;{int(D0)}" and bool(r["notes"]) and (mode != "person" or r["notes"][0] <= r["P0"] + 8.0), f"{r['reason']} {r['notes']} {r['P0']}")
    check(f"{tag} the owner is told that ECCO leaves this run alone, and that the dongle's own protections still hold", UNPROVEN in r["w"].notifications and "leaves this run alone" in notice_text(r["w"]) and "import ceiling guard still protect this run" in notice_text(r["w"]), notice_text(r["w"])[:90])
r = person_during_retry("unreadable")
check("[the press's context cannot be read while the start script retries] not positively ECCO's (E-2: only a matching context id is): the note is written, the run is not marked, no End is pressed, and the owner is told that ECCO leaves the run alone",
      r["starts"] == 1 and bool(r["notes"]) and "STARTED" not in r["hist"] and r["ends"] == 0 and "leaves this run alone" in notice_text(r["w"]), f"{r['starts']} {r['notes']} {r['hist']} {r['ends']} {notice_text(r['w'])[:60]}")
r = person_during_retry("other_automation")
check("[RSF5-1, round 10: a press by ANOTHER automation of the house (no user id) while the start script retries a refused start and the schedule is still armed] it is not positively ECCO's (E-2: its context id is not the one the script wrote) and the script's own result (it was waiting, it did not confirm that it started the run) can: the run is NOT marked, no End is pressed although a hold is set, and the owner is told that ECCO cannot prove yet that it started the run",
      r["starts"] == 1 and "STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on" and bool(r["notes"]) and "leaves this run alone" in notice_text(r["w"]), f"{r['starts']} {r['hist']} {r['ends']} {r['active']} {r['notes']} {notice_text(r['w'])[:50]}")
# the automation press itself (the start script started by the schedule gate: no user id) stays proven
for tx in (6.0, 40.0):
    w, ha, d = eworld(tx)
    w.run_until(D0 + 90.0)
    w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    check(f"[control, tx {tx:g} s] the automation press (the start script started by the schedule gate carries no user id): marked STARTED, no note, and a hold ends the run once", "STARTED" in status_path(w) and not foreign_times(w) and len(d.end_presses) == 1 and w.state(ACTIVE) == "off", f"{status_path(w)} {foreign_times(w)} {d.end_presses}")


def person_before_script_press(pkgs=None):
    """D-11 c: the owner presses from the dashboard at the booked start, a moment BEFORE the start script's own press (the script is running, the schedule is armed, the booking still says BOOKED): the press mark must NOT
    take it for the script's. Looked at 0.4 s after his press, before the script's own press."""
    w, ha, d = eworld(6.0, pkgs=pkgs)
    w.run_until(D0 - 3.0)
    owner_start(w, d, D0 - 0.5, user=OWNER)
    w.run_until(D0 + 0.9)
    mid = (w.state(BOOKING).split(";")[0], w.state(REASON), w.state(SCRIPT), len(d.press_log))
    w.run_until(D0 + 90.0)
    w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    return dict(w=w, d=d, mid=mid, ends=len(d.end_presses), hist=status_path(w), active=w.state(ACTIVE))


r = person_before_script_press()
check("[the owner presses from the dashboard a moment before the script's own press, the booking says BOOKED] the press mark does not take his press for the script's (the booking stays BOOKED) and the note FOREIGN is written at once", r["mid"][0] == "BOOKED" and r["mid"][1] == f"FOREIGN;{int(D0)}" and r["mid"][2] == "on" and r["mid"][3] == 1, str(r["mid"]))
check("[... then a hold] the run is left alone: not marked STARTED, no End pressed, still going on", "STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on", f"{r['hist']} {r['ends']} {r['active']}")


def silent_person_press(status, pk=None):
    """D-11 c: a person's press whose state change never reached the automations (Home Assistant was busy or restarting) but whose user id is still in the button's stored state, read at the lease edge."""
    w, ha, d = uworld(status=status, origin="auto", guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(FP_LAST, REC_YES[0])
    silent_button(w, ha, w.t - 1.0)
    w.ctx_of[STARTBTN] = {"user_id": OWNER}
    lease_on(w)
    w.set(HOLD, "held")
    run(w, 100)
    return w, d


for status in ("STARTING", "BOOKED"):
    w, d = silent_person_press(status)
    check(f"[a person's press that no automation saw, booking {status}, read at the lease edge from the button's stored state] never ECCO's: not marked, nothing pressed, the note FOREIGN is written, the owner is told that ECCO leaves the run alone",
          w.state(BOOKING).startswith(status + ";") and d.presses == 0 and w.state(REASON) == f"FOREIGN;{int(B)}" and "leaves this run alone" in notice_text(w), f"{w.state(BOOKING)} {d.presses} {w.state(REASON)} {notice_text(w)[:50]}")
for status, note, kept in (("BOOKED", f"FOREIGN;{int(B)}", True), ("STARTING", f"FOREIGN;{int(B)}", True), ("JUDGED", f"FOREIGN;{int(B)}", False), ("BOOKED", f"FOREIGN;{int(B) + 7200}", False)):
    for trig in ("start", "lease_off"):
        w, ha, d = uworld(status=status, origin="auto")
        w.set(REASON, note)
        clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
        clear[0].fire({"id": trig, "platform": "homeassistant" if trig == "start" else "state"})
        run(w, 2)
        check(f"[the note {note[:8]}... of {'this' if int(note.split(';')[1]) == int(B) else 'another'} booking, booking {status}, trigger {trig}] the guard's clearing {'keeps' if kept else 'wipes'} it", (w.state(REASON) == note) == kept, w.state(REASON))
# the Off answer (D-11 d): ENDING only for a run the guard has proven; CHECKING, never ENDING, while the booking says STARTING
w, ha, d = uworld(origin="owner")
s_unmarked_lease(w)
ans_a = off(ha, w)
w, ha, d = uworld()
s_script_off(w)
ans_b = off(ha, w)
w, ha, d = uworld()                               # round 13 (RSF8-1): the real order: the press comes first, the guard marks STARTED at the lease edge (a press AFTER the STARTED mark with a new lease is a later run)
pressed(w)
w.set(SCRIPT, "off")
lease_on(w)
ans_c = off(ha, w)
for label, ans, extra in (("STARTING, the lease flag reads on and the guard cannot prove it", ans_a, "run is going on"), ("STARTING, the lease flag does not read on yet (a start may be under way)", ans_b, "may be under way")):
    check(f"[the Off answer, {label}] it promises only what is provable: it says CHECKING (not ENDING), that ECCO ends the run only if it can prove it started it and will not end it otherwise, and names the End button; it fits the helper",
          ans.startswith("CHECKING") and "ENDING" not in ans and extra in ans and "can prove" in ans and "will not end it" in ans and "END FREE POWER - RESTORE NOW" in ans and len(ans) <= 255, ans)
check("[the Off answer, STARTED: the guard has proven the run] it says ENDING, and that the end is not finished until the settings are restored", w.state(BOOKING).startswith("STARTED;") and ans_c.startswith("ENDING") and "restored" in ans_c and len(ans_c) <= 255, f"{w.state(BOOKING)[:9]} {ans_c}")


# ===========================================================================================================================
print("[7f] round 9 (RSF3-7): the guard of the owner's press at the press itself, case by case, and the notice title")


def stale_note_replaced(pk=None):
    w, ha, d = owner_press_world(pk=pk)
    w.set(REASON, f"FOREIGN;{int(B) + 7200}")
    owner_pressed(w)
    return w


def press_before_window(kind, pk=None):
    """The booking says STARTING inside its (early) window: the press is `kind`: early (more than a minute before the booked start), ok (inside the minute before it)."""
    w, ha, d = uworld(status="STARTING", origin="auto", t_after=-100.0 if kind == "early" else -70.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(SCRIPT, "off")
    run(w, 20)
    owner_pressed(w)
    return w


def future_press(delta, pk=None):
    w, ha, d = owner_press_world(pk=pk)
    w.set(STARTBTN, S.local_str(w.t + delta))
    run(w, 3)
    return w


def attribute_only_press(from_state_differs, pk=None):
    """The start button's time was set without an event (silent) and the guard's press automation is then fired with a change of the button's ATTRIBUTES only (the state is the same text): not a fresh press."""
    w, ha, d = owner_press_world(pk=pk)
    silent_button(w, ha, w.t - 2.0)
    auto = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_press_foreign"][0]
    cur = w.state(STARTBTN)
    auto.fire({"id": "button_time", "platform": "state", "entity_id": STARTBTN, "to_state": {"state": cur, "attributes": {"x": 1}}, "from_state": {"state": ("unknown" if from_state_differs else cur), "attributes": {}}})
    run(w, 2)
    return w


def late_press_edge(press_at, pk=None):
    """A press made `press_at` s after the booked start, seen only at the lease edge (no event): the start script is still marked running (nothing else shows that it is not the script's)."""
    w, ha, d = uworld(status="STARTING", origin="auto", guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.run_until(B + press_at + 1.0)
    silent_button(w, ha, B + press_at)
    lease_on(w)
    return w, d


def title_case(pk=None):
    """The lease reads on while the start button is unavailable; a readable press time that was not the script's turns up silently before the notice: the note and the notice are made in the same run."""
    w, ha, d = owner_press_world(pk=pk)
    w.set(STARTBTN, "unavailable")
    lease_on(w)
    w.run_until(B + 90.0)                                  # past the first minute tick: nothing is known yet
    silent_button(w, ha, B + 12.0)
    n = 0
    while UNPROVEN not in w.notifications:
        run(w, 20)
        n += 1
        if n > 12:
            raise AssertionError("the notice never appeared")
    return w


w = stale_note_replaced()
check("[RSF3-7] a stale FOREIGN note of ANOTHER booking is replaced at the owner's press (the note of this booking is written)", w.state(REASON) == f"FOREIGN;{int(B)}", w.state(REASON))
w = press_before_window("early")
check("[RSF3-7] a press made more than a minute before the booked start is not written down (the booking's window for the note starts a minute before the start)", not foreign_times(w), f"{foreign_times(w)} {w.state(BOOKING)}")
w = press_before_window("ok")
check("[RSF3-7 control] the same press 50 s before the booked start (inside the minute before it, the script finished) IS written down", w.state(REASON) == f"FOREIGN;{int(B)}", w.state(REASON))
w = future_press(60.0)
check("[RSF3-7] a press time in the future (a clock that is wrong) is not a fresh press: no note", not foreign_times(w), f"{foreign_times(w)}")
w = future_press(3.0)
check("[RSF3-7 control] a press time 3 s ahead of the clock (rounding) is still a fresh press: the note is written", w.state(REASON) == f"FOREIGN;{int(B)}", w.state(REASON))
w = attribute_only_press(False)
check("[RSF3-7] a change of the button's attributes only (the same time text) is not a press: no note", not foreign_times(w), f"{foreign_times(w)}")
w = attribute_only_press(True)
check("[RSF3-7 control] the same change from a different state IS a fresh press: the note is written", w.state(REASON) == f"FOREIGN;{int(B)}", w.state(REASON))
w, d = late_press_edge(1100.0)
check("[RSF3-7] a press made 1100 s after the booked start (later than the script presses), seen only at the lease edge: the note is written and the run is not marked", w.state(REASON) == f"FOREIGN;{int(B)}" and w.state(BOOKING).startswith("STARTING;"), f"{w.state(REASON)} {w.state(BOOKING)}")
w, d = late_press_edge(900.0)
check("[RSF3-7 control] a press made 900 s after the booked start, while the script is still marked running, is the script's: marked, no note", not foreign_times(w) and w.state(BOOKING).startswith("STARTED;"), f"{foreign_times(w)} {w.state(BOOKING)}")
w = title_case()
check("[RSF3-7] the note and the notice are made in the same run: the notice's TITLE says that ECCO leaves the run alone, as its message does", "leaves alone" in w.notifications[UNPROVEN]["title"] and "cannot prove" not in w.notifications[UNPROVEN]["title"] and "leaves this run alone" in notice_text(w), f"{w.notifications[UNPROVEN]['title']} {notice_text(w)[:50]}")


# ===========================================================================================================================
print("[7g] round 10 (RSF5-1): the start script's OWN result separates ECCO's press from another automation's press; a STARTING mark needs it not to say that the script did not press")

# what the start script (ecco_free_power_schedule.yaml) writes when ITS OWN press did not start the run: the real texts
NO_START_RECS = [
    ("waiting", "STARTING - attempt 2 waiting: dongle offline, limit unavailable or another write in progress; retrying until 11:30"),
    ("nothing pressed", "STARTING - attempt 1: arm or staged values not confirmed; nothing pressed; retrying until 11:30"),
    ("never reached", "STARTING - attempt 1 never reached the dongle (no start counted); retrying until 11:30"),
    ("did not confirm", "FAILED TO START - retries ended at 11:00: ACTIVE - VERIFIED OK; Free Power is active now, but this run did not confirm that it started it"),
    ("nothing written", "STARTING - attempt 1 refused at the start gate (REJECTED - x); nothing written; retrying until 11:30"),
    ("no answer, outcome unconfirmed", REC_UNCONF),
    ("'no answer from the dongle' alone", "FAILED TO START - no answer from the dongle to attempt 1; not retried (last status: x)"),
    ("'outcome unconfirmed' alone", "FAILED TO START - x; outcome unconfirmed, not retried"),
]
# the restart recovery of the start script writes this over a result that was still STARTING when Home Assistant restarted with Free Power active; the script was killed by the restart, so it says nothing about the script's press
UNCONFIRMED_RESTART = ("UNCONFIRMED - Free Power is active after a Home Assistant restart, but this schedule did not confirm that it started it (it may have been started some other way). "
                       "Check it in Energy Actions before assuming this schedule started it.")


def starting_rec_world(rec, rec_changed=None, pk=None, hold=True):
    """RSF5-1: the booking says STARTING, the press and the lease are in the normal order (the lease flag turns on after the press, the press is the script's by its time, no user id) and the start script's own
    result is `rec` (`rec_changed`: the time it was last written, default: now, inside the booking's window). A hold follows once the lease reads on."""
    w, ha, d = uworld(status="STARTING", origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(FP_LAST, rec)
    if rec_changed is not None:
        w.changed_at[FP_LAST] = rec_changed
    pressed(w)
    w.set(SCRIPT, "off")
    lease_on(w)
    if hold:
        w.set(HOLD, "held")
    run(w, 100)
    return w, d


def other_automation_run(kind, at=4.0, tx=6.0, pkgs=None):
    """End to end with the real packages, a press by ANOTHER automation of the house (the owner_start model with no user id) and then a hold at +150 s. kind 'retry' (RSF5-1): the start script's first attempt is
    refused, the other press follows `at` s after it. kind 'first' (RSF5-2): the other press is made at +0.4 s, while the script is still staging its FIRST attempt."""
    w, ha, d = eworld(tx, pkgs=pkgs)
    if kind == "retry":
        w.run_until(D0 - 5.0)
        d.flags["ntp_bad"] = True
        P0 = to_press(w, d)
        w.run_until(P0 + 3.0)
        d.flags["ntp_bad"] = False
        owner_start(w, d, P0 + at, bound=1)
        t_hold = P0 + 150.0
    else:
        owner_start(w, d, D0 + at, bound=1)                       # at = -0.6: his press is made at +0.4 s
        t_hold = D0 + 150.0
    w.run_until(t_hold)
    w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    return dict(w=w, d=d, ends=len(d.end_presses), hist=status_path(w), active=w.state(ACTIVE), booking=w.state(BOOKING), starts=d.successes, presses=len(d.press_log), rec=w.state(FP_LAST))


for rn, rec in NO_START_RECS:
    w, d = starting_rec_world(rec)
    check(f"[RSF5-1, STARTING, the lease reads on after the press, the script's own result says {rn}] not marked STARTED, nothing pressed although a hold is set, and the owner is told that ECCO cannot prove yet that it started the run",
          w.state(BOOKING).startswith("STARTING;") and d.presses == 0 and "cannot prove yet" in notice_text(w), f"{w.state(BOOKING)} {d.presses} {notice_text(w)[:50]}")
for rn, rec, kw in (("the script's first text (a start under way)", REC_YES[0], {}), ("STARTED OK", REC_YES[1], {}), ("a start transaction that began", REC_YES[2], {}),
                    ("the restart recovery's UNCONFIRMED text (the script was killed by the restart: it says nothing about its press)", UNCONFIRMED_RESTART, {}), ("a text of the words above written an hour before the booking's window (not this booking's)", NO_START_RECS[0][1], dict(rec_changed=B - 3600.0))):
    w, d = starting_rec_world(rec, **kw)
    check(f"[RSF5-1 control, STARTING, the script's own result is {rn}] marked STARTED at the lease edge, a hold ends it once, no notice", w.state(BOOKING).startswith("STARTED;") and d.presses == 1 and UNPROVEN not in w.notifications, f"{w.state(BOOKING)} {d.presses} {list(w.notifications)}")


def unreadable_context_world(pk=None):
    """D-11 c, isolated from the script's own result (since RSF5-1 the end-to-end case of an unreadable context is also stopped by the script's own result): the booking says STARTING, the press and the lease are in
    the normal order and the script's own result is clean, but the context of the press cannot be read."""
    w, ha, d = uworld(status="STARTING", origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(FP_LAST, REC_YES[0])
    pressed(w)
    w.ctx_of[STARTBTN] = {"unreadable": True}
    w.set(SCRIPT, "off")
    lease_on(w)
    w.set(HOLD, "held")
    run(w, 100)
    return w, d


w, d = unreadable_context_world()
check("[D-11 c with a clean script result] a press whose context cannot be read is unproven, not a person: not marked, nothing pressed although a hold is set, no note, and the owner is told that ECCO cannot prove yet that it started the run",
      w.state(BOOKING).startswith("STARTING;") and d.presses == 0 and not foreign_times(w) and "cannot prove yet" in notice_text(w), f"{w.state(BOOKING)} {d.presses} {foreign_times(w)} {notice_text(w)[:50]}")
for at, tx in ((4.0, 6.0), (6.0, 6.0), (4.0, 40.0)):
    r = other_automation_run("retry", at=at, tx=tx)
    tag = f"[RSF5-1, the start script's first attempt is refused, a press by another automation (no user id) {at + 1:g} s later, start transaction {tx:g} s, then a hold at +150 s]"
    check(f"{tag} (setup) one run was started (by the other press) and the script's own result ends with the words that it did not confirm that it started it", r["starts"] == 1 and "did not confirm that it started it" in r["rec"], f"{r['starts']} {r['presses']} {r['rec'][:60]}")
    check(f"{tag} the run is NOT marked STARTED and no End is pressed, the run is still going on; the owner is told that ECCO leaves this run alone (E-2: the press is written down as not ECCO's at the press)",
          "STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on" and "leaves this run alone" in notice_text(r["w"]), f"{r['hist']} {r['ends']} {r['active']} {notice_text(r['w'])[:50]}")
for tx in (6.0, 40.0):
    r = other_automation_run("first", at=-0.6, tx=tx)
    tag = f"[RSF5-2, the first attempt of the start script, a press by another automation (no user id) at +0.4 s while the script is still staging, start transaction {tx:g} s, then a hold at +150 s]"
    check(f"{tag} (setup) the other press started the run, the script pressed nothing itself, and its own result ends with the words that it did not confirm that it started it", r["starts"] == 1 and r["presses"] == 1 and "did not confirm that it started it" in r["rec"], f"{r['starts']} {r['presses']} {r['rec'][:60]}")
    check(f"{tag} the run is NOT marked STARTED and no End is pressed, the run is still going on; the owner is told that ECCO leaves this run alone (E-2: the press is written down as not ECCO's at the press)",
          "STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on" and "leaves this run alone" in notice_text(r["w"]), f"{r['hist']} {r['ends']} {r['active']} {notice_text(r['w'])[:50]}")



# ---------------------------------------------------------------------------------------------------------------------------
# RSF5-1, second part: the script's own result is read AGAIN when a stop is decided and before every End press
PENDING = "input_boolean.ecco_auto_guard_stop_pending_free_power"
SESSRES = "input_text.ecco_auto_sessions_result"


def reread_world(rec_after, rec_changed=None, op_first="off", pk=None):
    """RSF5-1 (the very fast start): the run is marked STARTED at the lease edge while the script's own result still holds its first text (clean); the script's result `rec_after` is written afterwards
    (`rec_changed`: when), and a hold is then set. op_first 'on': the dongle still reports a start in progress when the hold is set, so the stop stays pending first and is judged again at the next minute tick
    with the new result."""
    w, ha, d = uworld(status="STARTING", origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(FP_LAST, REC_YES[0])
    pressed(w)
    w.set(SCRIPT, "off")
    lease_on(w, op=op_first)
    mid = w.state(BOOKING).split(";")[0]
    pend1 = ""
    if op_first == "on":
        w.set(HOLD, "held")
        run(w, 20)
        pend1 = w.state(PENDING)
        w.set(FP_LAST, rec_after)
        if rec_changed is not None:
            w.changed_at[FP_LAST] = rec_changed
        w.set(OPFLAG, "off")
    else:
        w.set(FP_LAST, rec_after)
        if rec_changed is not None:
            w.changed_at[FP_LAST] = rec_changed
        w.set(HOLD, "held")
    run(w, 130)
    return dict(w=w, d=d, mid=mid, pend1=pend1)


for rn, rec in NO_START_RECS:
    for op_first in ("off", "on"):
        r = reread_world(rec, op_first=op_first)
        w = r["w"]
        tag = f"[RSF5-1, marked at the lease edge, then the script's own result says {rn}, then a hold{'; the dongle still reports a start in progress, so the stop is pending first' if op_first == 'on' else ''}]"
        check(f"{tag} (setup) the run was marked STARTED at the edge, and it is going on" + ("; the stop was pending before the new result" if op_first == "on" else ""), r["mid"] == "STARTED" and w.state(ACTIVE) == "on" and (op_first == "off" or r["pend1"] == "on"), f"{r['mid']} {w.state(ACTIVE)} {r['pend1']}")
        check(f"{tag} no End is pressed, the stop is not pending, and the guard's result text says that ECCO leaves the run alone", r["d"].presses == 0 and w.state(PENDING) == "off" and w.state(SESSRES).startswith("LEFT ALONE") and len(w.state(SESSRES)) <= 255, f"{r['d'].presses} {w.state(PENDING)} {w.state(SESSRES)[:60]}")
        check(f"{tag} the notices of a stop that cannot be pressed yet are gone", "ecco_lease_guard_auto_declined" not in w.notifications and "ecco_lease_guard_auto_stuck" not in w.notifications, f"{list(w.notifications)}")
        check(f"{tag} the owner is told once that ECCO leaves the run alone, and that the dongle's own protections still hold",
              UNPROVEN in w.notifications and "leaves alone" in w.notifications[UNPROVEN]["title"] and "leaves this run alone" in notice_text(w) and "import ceiling guard still protect this run" in notice_text(w), f"{list(w.notifications)} {notice_text(w)[:60]}")
for rn, rec, kw in (("STARTED OK", REC_YES[1], {}), ("the restart recovery's UNCONFIRMED text", UNCONFIRMED_RESTART, {}), ("a text of the words above written an hour before the booking's window", NO_START_RECS[0][1], dict(rec_changed=B - 3600.0))):
    r = reread_world(rec, **kw)
    check(f"[RSF5-1 control, marked at the lease edge, then the script's own result is {rn}, then a hold] the hold ends the run once, and the owner is not told that ECCO leaves it alone", r["d"].presses == 1 and UNPROVEN not in r["w"].notifications and not r["w"].state(SESSRES).startswith("LEFT ALONE"), f"{r['d'].presses} {list(r['w'].notifications)}")


# ---------------------------------------------------------------------------------------------------------------------------
# RSF5-2: the first attempt of the start script, pinned (what is left alone, and what stays open), and the words of the three texts
def fast_first_attempt(tx, hold_at=0.5, pkgs=None):
    """RSF5-2: the press of another automation (no user id) at +0.4 s while the script stages its FIRST attempt, a start transaction of `tx` seconds, a hold at `hold_at` s: the guard's reading of the script's own
    result at the lease edge and at the End press. Returns the times (from the booked start) of the End presses, of the lease flag and of the script's first 'nothing pressed' result."""
    w, ha, d = eworld(tx, pkgs=pkgs)
    w.run_until(D0 - 2.0)
    owner_start(w, d, D0 - 0.6, bound=1)
    w.run_until(D0 + hold_at)
    w.set(HOLD, "held")
    w.run_until(D0 + 200.0)
    lease = lease_on_t(w)
    written = [h[0] - D0 for h in w.history if h[1] == FP_LAST and "nothing pressed" in h[2]]
    return dict(w=w, d=d, ends=[t - D0 for t in d.end_presses], hist=status_path(w), lease=(lease - D0) if lease else None, written=(min(written) if written else None), starts=d.successes)


for tx in (1.0, 3.0):
    r = fast_first_attempt(tx)
    check(f"[RSF5-2, first attempt, a press by another automation at +0.4 s, start transaction {tx:g} s, a hold at +0.5 s] the dongle reports the run after the script has written that it pressed nothing (+1.1 s): the run is left alone, no End is pressed",
          r["starts"] == 1 and r["written"] is not None and r["lease"] is not None and r["lease"] > r["written"] and "STARTED" not in r["hist"] and r["ends"] == [], f"{r['starts']} {r['written']} {r['lease']} {r['hist']} {r['ends']}")
r = fast_first_attempt(0.3)
check("[RSF5-2 with the positive identification, first attempt, a press by another automation at +0.4 s, start transaction 0.3 s, a hold at +0.5 s] the press is seen by the guard and is not ECCO's: the run is left alone and no End is pressed (the old sub-second window of round 10 is closed)",
      r["starts"] == 1 and "STARTED" not in r["hist"] and r["ends"] == [], f"{r['starts']} {r['hist']} {r['ends']}")


def unseen_press_run(tx=6.0, gap=2.0):
    """STATED RESIDUAL (E-4, RSF6-3): the start script's own first press (+1.15 s) is refused (the dongle's clock is not valid) and the press of somebody else reaches the dongle by a route that Home Assistant's start button
    does not see (no state change of the button: the guard never compares it) `gap` s after it. The script's own wait then takes the run for its own and writes STARTED OK for it (its test accepts any rise of the operation flag),
    the guard has a matching press (the script's own, so the booking says STARTING) and marks the run at the lease edge, and a hold set right after the lease flag turned on ends it. Two runs of the same deterministic world:
    the first finds the moment the lease flag turns on, the second sets the hold 0.05 s after it."""
    def build():
        w, ha, d = eworld(tx)
        w.run_until(D0 - 5.0)
        d.flags["ntp_bad"] = True
        P0 = to_press(w, d)
        w.run_until(P0 + 0.3)
        d.flags["ntp_bad"] = False
        owner_start(w, d, P0 + gap - 1.0, bound=1, unseen=True)
        return w, ha, d
    w, ha, d = build()
    w.run_until(D0 + 200.0)
    lease = lease_on_t(w)
    w, ha, d = build()
    w.run_until(lease + 0.05)
    w.set(HOLD, "held")
    w.run_until(D0 + 300.0)
    return dict(w=w, d=d, lease=lease - D0, ends=[e - D0 for e in d.end_presses], hist=status_path(w), rec=w.state(FP_LAST), notes=foreign_times(w), starts=d.successes)


r = unseen_press_run()
check("[STATED RESIDUAL, E-4: the script's own press is refused, a press that Home Assistant did not see reaches the dongle 2 s later, a hold right after the lease flag turns on] (setup) one run was started, by the unseen press, and the start script's own result says STARTED OK for it (its result can itself be wrong)",
      r["starts"] == 1 and r["rec"].startswith("STARTED OK") and not r["notes"], f"{r['starts']} {r['rec'][:40]} {r['notes']}")
check("[STATED RESIDUAL, E-4, same case] the guard has no way to tell: the booking says STARTING from the script's own press, the run is marked STARTED at the lease edge and ended once (the End press asks for a restore; the dongle's own protections are not affected). Pinned as open, named in SAFETY.md, the header and the contract",
      "STARTED" in r["hist"] and len(r["ends"]) == 1 and abs(r["ends"][0] - (r["lease"] + 0.05)) < 1.0, f"{r['hist']} {r['ends']} {r['lease']}")

check("[RSF6-3, E-4] SAFETY.md says what stays open as built: any other press is recognised by its context id; what stays open is a press Home Assistant did not see, for the WHOLE time from the start of the start script until it ends (its wait for the answer included), and the script's own result can itself be wrong; the untrue words are gone",
      "any other press of the dongle's raw start button, whether it comes before, during or after ECCO's own press, is recognised because it does not carry the context id of ECCO's own start script run" in SAFETY
      and "can be taken for ECCO's own press during the whole time from the start of ECCO's start script until the script ends, which includes its wait for the dongle's answer" in SAFETY
      and "that result can itself be wrong" in SAFETY and "it writes STARTED OK for somebody else's run" in SAFETY and "its End press asks the dongle to put your settings back" in SAFETY
      and "what stays open is only the moment before that result is written" not in SAFETY and "with a start transaction of 0.3 seconds" not in SAFETY and "the script writes that result within seconds of such a press" not in SAFETY
      and "while ECCO's start script is still retrying a refused start and the schedule is still armed, and the press carries no user id" not in SAFETY and "ECCO cannot tell that press from its own and may end the run" not in SAFETY
      and "The same cost applies when the start script's own result says that ECCO's own press never reached the dongle" in SAFETY and "or that the dongle gave no answer to it" in SAFETY and "when the start script could not write its press identity" in SAFETY, "")
check("[RSF6-3, E-4] the guard header states it as built: the positive identification (the helper, the context id, the note for any other press, the user id), the whole window, the script's own result as a second check that can itself be wrong, the re-read before every End press; no sub-second window, no 0.3 second",
      "THE RAW START BUTTON WHILE THE START SCRIPT IS RUNNING" in GUARD_HDR and "THE RAW START BUTTON WHILE THE START SCRIPT RETRIES" not in GUARD_HDR and "THE ABSENCE OF A USER ID IS NOT PROOF THAT ECCO PRESSED" in GUARD_HDR
      and "a run is ECCO's only on POSITIVE identification of its press" in GUARD_HDR and "input_text.ecco_free_power_start_press_context" in GUARD_HDR and "ANY OTHER press, with or without a user id, before, during or after the script's own press" in GUARD_HDR
      and "A press that carries a user id is never ECCO's, also when it carries the script's own id" in GUARD_HDR and "WHAT STAYS OPEN, said plainly (measured in the isolated simulator and on the isolated Home Assistant only" in GUARD_HDR
      and "For the WHOLE TIME from the start of the start script until it ends, which includes its wait for the dongle's answer" in GUARD_HDR and "THE SCRIPT'S OWN RESULT CAN ITSELF BE WRONG" in GUARD_HDR
      and "the result is read again whenever a stop is decided and before every End press" in GUARD_HDR and "first second of the script's first attempt with a start transaction of 0.3 second" not in GUARD_HDR and "within seconds of such a press" not in GUARD_HDR
      and "in that same window cannot be told from the script's own and is taken for it" not in GUARD_HDR and "fp_rec_no_start" in GUARD_HDR and "WHAT THE PROOF IS (round 9" in GUARD_HDR and "this schedule did not confirm, is not among these words" in GUARD_HDR
      and "DEPLOY. Two files together" in GUARD_HDR and "the dead-man switch (300 seconds without a heartbeat from Home Assistant)" in GUARD_HDR, "")
check("[RSF6-3, E-4] the contract (7.1) has a round 11 paragraph that says the same, names RSF6-1 to RSF6-6, and the older sentences point to it; the round 10 residual is withdrawn",
      "Round 11 (27 Dec 2026 morning" in CONTRACT and "RSF6-1 to RSF6-6" in CONTRACT and "POSITIVE identification of the press" in CONTRACT and "input_text.ecco_free_power_start_press_context" in CONTRACT
      and "during the WHOLE time from the start of the start script until it ends, including its wait for the dongle's answer" in CONTRACT and "it can itself be wrong" in CONTRACT and "What stays open is stated in round 11 below" in CONTRACT
      and "were not true as built and are withdrawn (RSF6-3)" in CONTRACT and "The simulator showed it only with a start transaction of 0.3 second" not in CONTRACT
      and "The simulator shows this only in the first second of the first attempt" not in CONTRACT and "replaced by the positive identification of the press in round 11 below" in CONTRACT and "replaced in round 11" in CONTRACT, "")
check("[RSF6-4, RSF6-5] SAFETY.md and the contract say that the Off answer reads the script's own result (CHECKING for a run that was taken for ECCO's and is then disproved) and that the LEFT ALONE text is cleared at a Home Assistant start",
      "also when ECCO had taken the run for its own and the start script's own result then does not confirm that its press started it" in SAFETY and "the answer to Off reads the script's own result too" in CONTRACT
      and "the guard's LEFT ALONE text is cleared at a Home Assistant start" in CONTRACT and "E-5 (RSF6-5, round 11)" in GUARD_TEXT, "")
check("[E-6] SAFETY.md, the guard header and the contract state the firmware facts: the dead-man switch and the import ceiling stop do NOT put the slot settings back (the Grid ticks stay off until the owner acts), End and STOP GRID CHARGING only through Home Assistant (the inverter's own screen when it is down), a refused second press overwrites the status, the dongle's own 11 kW ceiling, and the C3-GAP preflight sentence",
      "those boxes stay unticked until you act" in SAFETY and "reaches the dongle only through Home Assistant" in SAFETY and "the inverter's own screen" in SAFETY and "REJECTED for the rest of the run" in SAFETY and "11,000 W" in SAFETY
      and "Before you start a Free Power run, check that no import breach has stopped charging in the last 10 minutes" in SAFETY
      and "they do NOT put the owner's slot settings back, and his Grid ticks stay off until he acts" in GUARD_HDR and "only through Home Assistant: while Home Assistant is down he cannot" in GUARD_HDR and "REJECTED - Free Power already active for the rest of the run" in GUARD_HDR
      and "Before a run, check that no import breach has stopped charging in the last 10 minutes" in GUARD_HDR
      and "they do not put the settings back, and the owner's Grid ticks stay off until he acts" in CONTRACT and "only through Home Assistant: while it is down, only the inverter's own screen helps" in CONTRACT and "overwrites the dongle's status for the rest of the run" in CONTRACT
      and "preflight: check that no import breach has stopped charging in the last 10 minutes" in CONTRACT
      and "its timer and its restore still end it by themselves" not in GUARD_TEXT and "unchanged and will end the run by themselves" not in GUARD_TEXT, "")


# ===========================================================================================================================
print("[7h] round 11 (E-1 to E-3, RSF6-1, RSF6-2): the guard marks a run as ECCO's only on POSITIVE identification of the press (its context id is the one the start script wrote into its helper); every other press writes the FOREIGN note")


def foreign_chain(kind, at, tx=6.0, user=None, hold_at=150.0, pkgs=None, cause="hold"):
    """RSF6-1 and RSF6-2 with the real packages (reproduced by the independent re-check of 0babacc5): a press by ANOTHER automation of the house (no user id; with `user`, a person) while the start script is
    running, then a hold (or the owner's Off) at +`hold_at` s. kind 'A' (RSF6-1 case A): the script's own first press (+1.15 s) is refused (the dongle's clock is not valid) and the other press follows at P0 + `at` - 1 s and
    passes: the script then writes STARTED OK for somebody else's run. kind 'B' (RSF6-1 case B): the other press is made `at` s from the booked start, before or just after the script's own press, which the busy dongle then
    drops. kind 'C' (RSF6-2): the script's own press is made but lost (no answer from the dongle) and the other press follows `at` s after it: the script then writes STARTED OK (`at` 10 s) or FAILED TO START - no answer,
    outcome unconfirmed (25 s, 40 s). (The model writes the button's time in whole seconds, so a press in the same second as the one before it changes nothing.)"""
    w, ha, d = eworld(tx, pkgs=pkgs)
    if kind == "A":
        w.run_until(D0 - 5.0)
        d.flags["ntp_bad"] = True
        P0 = to_press(w, d)
        w.run_until(P0 + 0.3)
        d.flags["ntp_bad"] = False
        owner_start(w, d, P0 + at - 1.0, bound=1, user=user)
    elif kind == "B":
        w.run_until(D0 - 30.0)
        owner_start(w, d, D0 + at - 1.0, bound=1, user=user)
    else:
        d.handle_delays = [1e6, 0.15]
        P0 = to_press(w, d)
        owner_start(w, d, P0 + at - 1.0, bound=1, user=user)
    w.run_until(D0 + hold_at)
    ans = ""
    if cause == "hold":
        w.set(HOLD, "held")
    else:
        ans = off(ha, w)
    w.run_until(T.local("13:30"))
    return dict(w=w, d=d, ends=len(d.end_presses), hist=status_path(w), active=w.state(ACTIVE), rec=w.state(FP_LAST), reason=w.state(REASON), ans=ans, starts=d.successes, booking=w.state(BOOKING))


def left_alone(r):
    """The run is left alone: never marked STARTED, no End pressed, still going on, the note FOREIGN stands and the owner is told that ECCO leaves the run alone."""
    w = r["w"]
    return ("STARTED" not in r["hist"] and r["ends"] == 0 and r["active"] == "on" and r["reason"] == f"FOREIGN;{int(D0)}" and UNPROVEN in w.notifications and "leaves this run alone" in notice_text(w))


H_CASES = [("A", 1.7, 6.0, "STARTED OK"), ("A", 1.9, 6.0, "STARTED OK"), ("A", 2.2, 6.0, "STARTED OK"), ("A", 1.9, 20.0, "STARTED OK"),
           ("B", -0.2, 6.0, "STARTED OK"), ("B", 0.9, 6.0, "STARTED OK"), ("B", 1.05, 6.0, "STARTED OK"), ("B", 0.9, 20.0, "STARTED OK"),
           ("C", 10.0, 6.0, "STARTED OK"), ("C", 25.0, 6.0, "FAILED TO START - no answer from the dongle"), ("C", 40.0, 6.0, "FAILED TO START - no answer from the dongle")]
for kind, at, tx, rec_start in H_CASES:
    r = foreign_chain(kind, at, tx)
    what = {"A": f"the script's own first press is refused, a press by another automation (no user id) at +{at + 1.15 - 0.25:.2f} s passes",
            "B": f"a press by another automation (no user id) at {at:+g} s from the booked start, the script's own press follows and is dropped by the busy dongle",
            "C": f"the script's own press is lost (no answer from the dongle), a press by another automation (no user id) {at:g} s after it passes"}[kind]
    tag = f"[RSF6-{'2' if kind == 'C' else '1'}, {what}, start transaction {tx:g} s, then a hold at +150 s]"
    check(f"{tag} (setup) the other press started the one run, and the start script's own result reads {rec_start!r}", r["starts"] == 1 and r["rec"].startswith(rec_start), f"{r['starts']} {r['rec'][:60]}")
    check(f"{tag} the run is NOT marked STARTED and no End is pressed, the run is still going on, the note FOREIGN stands and the owner is told that ECCO leaves this run alone", left_alone(r), f"{r['hist']} {r['ends']} {r['active']} {r['reason']} {notice_text(r['w'])[:50]}")
for kind, at, tx in (("A", 1.9, 20.0), ("B", 0.9, 20.0)):
    r = foreign_chain(kind, at, tx, cause="off")
    check(f"[RSF6-1, case {kind}, start transaction {tx:g} s, the owner taps Off at +150 s] no End is pressed and the answer says CHECKING, never ENDING", r["ends"] == 0 and r["ans"].startswith("CHECKING") and "STARTED" not in r["hist"], f"{r['ends']} {r['ans'][:50]} {r['hist']}")
for kind, at in (("A", 1.9), ("B", 0.9)):
    r = foreign_chain(kind, at, 6.0, user=OWNER)
    check(f"[CONTROL, case {kind}, the same press made by a PERSON (user id)] left alone as before: the note FOREIGN, no End", left_alone(r), f"{r['hist']} {r['ends']} {r['active']} {r['reason']}")


def own_run_control(pkgs=None, tx=6.0):
    """CONTROL (E-2): the start script's own run. Its press carries the context id the script wrote into its helper; the helper is cleared when the script ends; the run is marked STARTING at the press and STARTED at the lease edge
    and a hold ends it once."""
    w, ha, d = eworld(tx, pkgs=pkgs)
    P0 = to_press(w, d)
    w.run_until(P0 + 0.5)
    during = (w.state(HELPER), w.ctx_of[STARTBTN]["id"], w.state(BOOKING).split(";")[0], w.state(REASON))
    w.run_until(D0 + 150.0)
    mid = w.state(BOOKING).split(";")[0]
    after_script = w.state(HELPER)          # RSF7-6: the start script ended long ago and the lease still reads on, so no lease end has cleared the helper: only the script's own last step can have
    w.set(HOLD, "held")
    w.run_until(T.local("13:30"))
    return dict(w=w, d=d, during=during, mid=mid, after_script=after_script, ends=len(d.end_presses), helper_end=w.state(HELPER), hist=status_path(w))


r = own_run_control()
check("[CONTROL, the start script's own run] the helper holds the context id of the press while the script runs, the booking says STARTING at the press and no note is written", r["during"][0] != "" and r["during"][0] == r["during"][1] and r["during"][2] == "STARTING" and r["during"][3] == "", str(r["during"]))
check("[CONTROL, the start script's own run] marked STARTED at the lease edge, a hold at +150 s ends it once, and the helper is empty again as soon as the script has ended (read at +150 s with the lease still on, RSF7-6) and at the end", r["mid"] == "STARTED" and r["ends"] == 1 and r["after_script"] == "" and r["helper_end"] == "", f"{r['mid']} {r['ends']} {r['after_script']!r} {r['helper_end']!r}")
r = own_run_control(tx=40.0)
check("[CONTROL, the start script's own run, start transaction 40 s] the same: STARTED, ended once by a hold, the helper empty as soon as the script has ended", r["mid"] == "STARTED" and r["ends"] == 1 and r["after_script"] == "" and r["helper_end"] == "", f"{r['mid']} {r['ends']} {r['after_script']!r} {r['helper_end']!r}")


def press_mark_world(kind, pk=None):
    """E-2, one unit world: the booking says BOOKED, the start script is running, the schedule is armed, one second after the booked start the start button is pressed with a context of the given kind. 'own': the context id
    the script wrote into its helper. 'other': another automation's press (its own id, the helper holds the script's id). 'person_same_id': a person who started the start script himself (the same id and his user id).
    'stale': the helper holds an older run's id. 'empty': the helper is empty."""
    w, ha, d = uworld(status="BOOKED", origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    ctx = own_ctx(w)
    if kind == "other":
        ctx = {"user_id": None, "id": T.new_ctx_id("other")}
    elif kind == "person_same_id":
        ctx = dict(ctx, user_id=OWNER)
    elif kind == "stale":
        w.set(HELPER, "01SIMRUNOLDSTALE0001")
        ctx = {"user_id": None, "id": T.new_ctx_id("other")}
    elif kind == "empty":
        w.set(HELPER, "")
        ctx = {"user_id": None, "id": T.new_ctx_id("other")}
    press_with(w, ctx)
    run(w, 5)
    return w


for kind, why in (("own", "the press carries the context id that the start script wrote into its helper"),):
    w = press_mark_world(kind)
    check(f"[E-2, BOOKED, the start script is running, {why}] the press mark moves BOOKED to STARTING and writes no note", w.state(BOOKING).startswith("STARTING;") and w.state(REASON) == "", f"{w.state(BOOKING)} {w.state(REASON)}")
for kind, why in (("other", "another automation's press (no user id, its own context id)"), ("person_same_id", "a person who started the start script himself (the script's context id AND his user id)"),
                  ("stale", "the helper holds the id of an older run and the press has another id"), ("empty", "the helper is empty")):
    w = press_mark_world(kind)
    check(f"[E-2, BOOKED, the start script is running, {why}] the press is not positively ECCO's: the booking stays BOOKED and the note FOREIGN is written at once", w.state(BOOKING).startswith("BOOKED;") and w.state(REASON) == f"FOREIGN;{int(B)}", f"{w.state(BOOKING)} {w.state(REASON)}")


def not_a_press_world(pk=None):
    """E-2: the start button goes unavailable and comes back with a press time that is only seconds old (a link drop, a restore): that is no press (lab fact PRESS_DEFINITION): no note, nothing marked."""
    w, ha, d = uworld(status="BOOKED", origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    own_ctx(w)
    w.set(STARTBTN, "unavailable")
    run(w, 2)
    w.set(STARTBTN, S.local_str(w.t - 2.0))
    run(w, 5)
    return w


w = not_a_press_world()
check("[E-2, the start button goes unavailable and comes back with a press time of 2 s ago] that is no press: no note is written and nothing is marked (the booking stays BOOKED)", w.state(BOOKING).startswith("BOOKED;") and w.state(REASON) == "", f"{w.state(BOOKING)} {w.state(REASON)}")


def not_a_press_own_id_world(pk=None):
    """RSF7-6: the same, but the start button comes back carrying the script's OWN context id (the helper holds it): still no press, so the press mark must read that the press is a NEW press and not only compare the id."""
    w, ha, d = uworld(status="BOOKED", origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    ctx = own_ctx(w)
    w.set(STARTBTN, "unavailable")
    run(w, 2)
    press_with(w, ctx, value=S.local_str(w.t - 2.0))
    run(w, 5)
    return w


w = not_a_press_own_id_world()
check("[RSF7-6, the start button goes unavailable and comes back with a press time of 2 s ago AND the start script's own context id] that is no press either: nothing is marked (the booking stays BOOKED) and no note is written", w.state(BOOKING).startswith("BOOKED;") and w.state(REASON) == "", f"{w.state(BOOKING)} {w.state(REASON)}")

w, d, mid = booked_proof()
check("[E-3 CONTROL: a BOOKED booking, the script's own press the press mark never saw, the stored context of the button still carries the context id the script wrote] marked STARTED at the lease edge, a hold ends it once", mid == "STARTED" and d.presses == 1, f"{mid} {d.presses}")
w, d, mid = booked_proof(own=False)
run(w, 120)
check("[E-3: the same BOOKED booking, but the stored context of the button does NOT match the helper (a restart or a rewrite of the button lost it)] not marked, nothing pressed although a hold is set, and the owner is told that ECCO cannot prove yet that it started the run",
      mid == "BOOKED" and d.presses == 0 and w.state(BOOKING).startswith("BOOKED;") and "cannot prove yet" in notice_text(w), f"{mid} {d.presses} {w.state(BOOKING)} {notice_text(w)[:50]}")
w, d, mid = booked_proof(late=True, own=False)
check("[E-3: the same, the start button unavailable at the lease edge and readable again at the next tick, with a context that does not match] not marked even then", mid == "BOOKED" and d.presses == 0, f"{mid} {d.presses}")

# E-5 (RSF6-4): the Off answer reads the same words
def off_after_disproof(rec, pk=None):
    """The run was marked STARTED at the lease edge while the script's own result still held its first text; the result is then written (`rec`) and the owner taps Off at once, before the guard has read it."""
    w, ha, d = uworld(status="STARTING", origin="auto", t_after=1.0, guard=(pk[5] if pk else None), perm_pkg=(pk[2] if pk else None))
    w.set(FP_LAST, REC_YES[0])
    pressed(w)
    w.set(SCRIPT, "off")
    lease_on(w)
    mid = w.state(BOOKING).split(";")[0]
    w.set(FP_LAST, rec)
    ans = off(ha, w)
    run(w, 130)
    return dict(w=w, d=d, mid=mid, ans=ans)


for rn, rec in NO_START_RECS:
    r = off_after_disproof(rec)
    check(f"[RSF6-4, marked STARTED at the lease edge, then the script's own result says {rn}, then the owner taps Off] the answer says CHECKING and that ECCO leaves the run alone, never ENDING; no End is pressed", r["mid"] == "STARTED" and r["ans"].startswith("CHECKING") and "leaves this run alone" in r["ans"] and r["d"].presses == 0 and len(r["ans"]) <= 255, f"{r['mid']} {r['ans'][:70]} {r['d'].presses}")
r = off_after_disproof(REC_YES[1])
check("[RSF6-4 CONTROL, marked STARTED, the script's own result is STARTED OK, then the owner taps Off] the answer says ENDING and the guard presses End once", r["mid"] == "STARTED" and r["ans"].startswith("ENDING") and r["d"].presses == 1, f"{r['mid']} {r['ans'][:40]} {r['d'].presses}")


# E-5 (RSF6-5, RSF6-6): the told-once rule does not outlive the notice; a result that changes while the guard's run is under way is read NOW
def left_alone_restart(pk=None, ticks=0):
    """The run is marked STARTED and the script's result then says it did not start it: LEFT ALONE and one notice. Then Home Assistant restarts (the notice is dismissed; the text is restored) and a hold is set again."""
    guard = pk[5] if pk else GUARD
    perm = pk[2] if pk else PERM
    w, ha, d = uworld(status="STARTING", origin="auto", t_after=1.0, guard=guard, perm_pkg=perm)
    w.set(FP_LAST, REC_YES[0])
    pressed(w)
    w.set(SCRIPT, "off")
    lease_on(w)
    w.set(FP_LAST, NO_START_RECS[3][1])
    w.set(HOLD, "held")
    run(w, 30)
    first = (w.state(SESSRES)[:10], UNPROVEN in w.notifications)
    ha2 = restart(w, ha, [perm, EVID, SESS_QUIET, guard], down_for=10.0)
    run(w, 20)
    after_restart = (w.state(SESSRES)[:10], UNPROVEN in w.notifications)
    helper_after_restart = w.state(HELPER)
    w.set(HOLD, "clear")
    run(w, 5)
    n_before = len([x for x in w.notification_log if x[1] == "create" and x[2] == UNPROVEN])
    w.set(HOLD, "held")
    run(w, 30)
    n_after = len([x for x in w.notification_log if x[1] == "create" and x[2] == UNPROVEN])
    return dict(w=w, d=d, first=first, after_restart=after_restart, helper_after_restart=helper_after_restart, again=(w.state(SESSRES)[:10], UNPROVEN in w.notifications, n_after - n_before))


r = left_alone_restart()
check("[RSF6-5, a run left alone and its notice shown, then Home Assistant restarts] the notice is dismissed at the start and the LEFT ALONE text is cleared with it (the text must not outlive the notice)", r["first"] == ("LEFT ALONE", True) and r["after_restart"][0] != "LEFT ALONE" and r["after_restart"][1] is False, str(r))
check("[E-2, the same restart] the start script's press identity helper is cleared at the Home Assistant start (an old id is never kept)", r["helper_after_restart"] == "", repr(r["helper_after_restart"]))
check("[RSF6-5, ... then a hold is set again in the same booking] the guard presses nothing, writes LEFT ALONE again and tells the owner again (once)", r["d"].presses == 0 and r["again"] == ("LEFT ALONE", True, 1), str(r["again"]))


def told_once_over_ticks(pk=None, minutes=6):
    """The run is left alone after the script's result disproved it; a reason (the lease's end time does not match the booking) then stands at EVERY minute tick: the owner is told once, not at every tick."""
    guard = pk[5] if pk else GUARD
    perm = pk[2] if pk else PERM
    w, ha, d = uworld(status="STARTING", origin="auto", t_after=1.0, guard=guard, perm_pkg=perm)
    w.set(FP_LAST, REC_YES[0])
    pressed(w)
    w.set(SCRIPT, "off")
    lease_on(w)
    w.set(FP_LAST, NO_START_RECS[3][1])
    w.set(ENDS_AT, S.local_str(B + 3600 + 900))
    run(w, minutes * 60)
    return dict(w=w, d=d, n=len([x for x in w.notification_log if x[1] == "create" and x[2] == UNPROVEN]))


r = told_once_over_ticks()
check("[RSF6-6, a run left alone, a reason stands at every minute tick for 6 minutes] no End is pressed, the guard's text stays LEFT ALONE and the owner is told ONCE (not at every tick)", r["d"].presses == 0 and r["w"].state(SESSRES).startswith("LEFT ALONE") and r["n"] == 1, f"{r['d'].presses} {r['w'].state(SESSRES)[:20]} {r['n']}")

def result_changes_during_run(pk=None):
    """RSF6-6: the script's own result is clean when the guard's run for the lease edge begins and changes while that run is under way (right after the run's own STARTED mark): the stop decided in the same run reads the result NOW.
    The interpreter runs an action list without a pause, so the write of the script's result is made by the service handler itself, at the moment the guard writes the STARTED mark."""
    guard = pk[5] if pk else None
    w, ha, d = uworld(status="STARTING", origin="auto", t_after=1.0, guard=guard, perm_pkg=(pk[2] if pk else None))

    def set_value(entity, data):
        w.set(entity, str(data["value"]))
        if entity == BOOKING and str(data["value"]).startswith("STARTED;"):
            w.set(FP_LAST, NO_START_RECS[3][1])          # the start script writes its own result in the middle of the guard's run
    w.service_handlers["input_text.set_value"] = set_value
    w.set(FP_LAST, REC_YES[0])
    pressed(w)
    w.set(SCRIPT, "off")
    w.set(HOLD, "held")
    lease_on(w)
    run(w, 100)
    return w, d


w, d = result_changes_during_run()
check("[RSF6-6, the script's own result changes to 'did not confirm that it started it' while the guard's run for the lease edge is under way, a hold stands] the run was marked, the stop reads the result NOW: no End is pressed and the guard leaves the run alone",
      w.state(BOOKING).startswith("STARTED;") and d.presses == 0 and w.state(SESSRES).startswith("LEFT ALONE") and w.state(FP_LAST) == NO_START_RECS[3][1], f"{w.state(BOOKING)} {d.presses} {w.state(SESSRES)[:30]}")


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
    for kind in ("ok", "armed", "window", "status", "judged", "early"):
        w, d = edge_note(kind, pk=pk)
        if (w.state(REASON) == f"FOREIGN;{int(B)}") != (kind in ("ok", "armed", "status")) or (kind == "armed" and not w.state(BOOKING).startswith("STARTING;")) or (kind == "status" and not w.state(BOOKING).startswith("STARTED;")):
            bad.append(f"D-7 the lease-edge note is wrong ({kind})")


def case_press(pk, bad):
    for kind, want in (("ok", True), ("late", True), ("stale", False), ("status", False), ("status_over", True), ("status_booked", True), ("window", False)):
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


def case_a(pk, bad):
    for before, cause in ((30.0, "hold"), (5.0, "off")):
        r = early_owner_press(before, cause, True, 6.0, pkgs=pk)
        if r["ends"] != 0 or "STARTED" in r["hist"] or r["booking"].startswith("STARTED;"):
            bad.append(f"RSF4-1 an owner's press {before:g} s before the booked start marks the run as ECCO's")


def case_rec(pk, bad):
    for rec, kw in ((REC_NO[1], {}), (REC_NO[0], {}), (REC_NO[4], {}), (REC_UNCONF, {}), (REC_YES[1], dict(rec_changed=B - 3600.0)), (REC_YES[0], dict(press_at=-2.0))):
        w, d = booked_rec_world(rec, pk=pk, **kw)
        if d.presses != 0 or not w.state(BOOKING).startswith("BOOKED;"):
            bad.append(f"RSF4-1 a BOOKED booking is marked although the script's result does not prove its press ({rec[:30]!r} {kw})")
    w, d = booked_rec_world(REC_YES[0], pk=pk)
    if d.presses != 1 or not w.state(BOOKING).startswith("STARTED;"):
        bad.append("RSF4-1 control: a BOOKED booking with a good result and a press at the booked start is not marked")


def case_b(pk, bad):
    w, d, mid = early_lease_world("BOOKED", EARLY_REFUSED, pk=pk)
    if "STARTED" in (mid, w.state(BOOKING).split(";")[0]) or d.presses != 0:
        bad.append("RSF4-2 a lease that began before the press is marked as the press's")
    elif "cannot prove yet" not in notice_text(w):
        bad.append("RSF4-2 the owner is not told about the run of an early lease")


def case_b2(pk, bad):
    w, d, mid = early_lease_world("STARTING", EARLY_REFUSED, link_drop=True, pk=pk)
    if "STARTED" in (mid, w.state(BOOKING).split(";")[0]) or d.presses != 0:
        bad.append("RSF4-2 a press the dongle refused is marked as the start of a lease after a link drop")


def case_b3(pk, bad):
    w, d, mid = early_lease_world("STARTING", REC_YES[0], pk=pk)
    if "STARTED" in (mid, w.state(BOOKING).split(";")[0]) or d.presses != 0:
        bad.append("RSF4-2 a lease that began before the press is marked (the script's result looks good)")


def case_c1(pk, bad):
    r = person_during_retry("person", pkgs=pk)
    if r["ends"] != 0 or "STARTED" in r["hist"] or r["active"] != "on":
        bad.append("D-11 c a person's press during the retry window is taken for the script's")
    elif not r["notes"] or r["notes"][0] > r["P0"] + 8.0:
        bad.append("D-11 c a person's press is not written down at the press")


def case_c2(pk, bad):
    r = person_during_retry("script_by_person", pkgs=pk)
    if r["ends"] != 0 or "STARTED" in r["hist"] or r["reason"] != f"FOREIGN;{int(D0)}":
        bad.append("D-11 c a run of the start script that a person started is taken for ECCO's")


def case_c3(pk, bad):
    r = person_during_retry("unreadable", pkgs=pk)
    if r["ends"] != 0 or "STARTED" in r["hist"]:
        bad.append("D-11 c a press whose context cannot be read is taken for the script's")
    elif not r["notes"]:
        bad.append("E-2 a press whose context cannot be read is not positively ECCO's: it must be written down as foreign")


def case_c3b(pk, bad):
    w, d = unreadable_context_world(pk=pk)
    if not w.state(BOOKING).startswith("STARTING;") or d.presses != 0:
        bad.append("D-11 c a press whose context cannot be read is taken for the script's although the script's own result is clean")


def case_c4(pk, bad):
    r = person_during_retry("person", restart=True, pkgs=pk)
    if r["ends"] != 0 or "STARTED" in r["hist"] or r["reason"] != f"FOREIGN;{int(D0)}":
        bad.append("D-11 c a person's press is forgotten at a restart")


def case_c5(pk, bad):
    for status in ("STARTING", "BOOKED"):
        w, d = silent_person_press(status, pk=pk)
        if d.presses != 0 or not w.state(BOOKING).startswith(status + ";") or w.state(REASON) != f"FOREIGN;{int(B)}":
            bad.append(f"D-11 c a person's press read at the lease edge is taken for the script's, or not noted ({status})")


def case_c6(pk, bad):
    r = person_before_script_press(pkgs=pk)
    if r["mid"][0] != "BOOKED" or r["mid"][1] != f"FOREIGN;{int(D0)}":
        bad.append("D-11 c the press mark takes a person's press for the script's, or the press is not written down")
    elif r["ends"] != 0 or "STARTED" in r["hist"]:
        bad.append("D-11 c a person's press before the script's own press ends in a marked run")


def case_c7(pk, bad):
    for status, note, kept in (("BOOKED", f"FOREIGN;{int(B)}", True), ("JUDGED", f"FOREIGN;{int(B)}", False)):
        w, ha, d = uworld(status=status, origin="auto", guard=pk[5], perm_pkg=pk[2])
        w.set(REASON, note)
        clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
        clear[0].fire({"id": "start", "platform": "homeassistant"})
        run(w, 2)
        if (w.state(REASON) == note) != kept:
            bad.append(f"D-11 c the person's note is {'wiped' if kept else 'kept'} wrongly (booking {status})")


def case_d(pk, bad):
    w, ha, d = uworld(origin="owner", guard=pk[5], perm_pkg=pk[2])
    s_unmarked_lease(w)
    a1 = off(ha, w)
    w, ha, d = uworld(guard=pk[5], perm_pkg=pk[2])
    s_script_off(w)
    a2 = off(ha, w)
    for ans in (a1, a2):
        if not ans.startswith("CHECKING") or "ENDING" in ans or "will not end it" not in ans:
            bad.append("D-11 d the Off answer promises ENDING (or no longer says what it does) while the run is not proven")


def case_e1(pk, bad):
    if stale_note_replaced(pk=pk).state(REASON) != f"FOREIGN;{int(B)}":
        bad.append("RSF3-7 a stale note of another booking blocks the note at the press")


def case_e2(pk, bad):
    if foreign_times(press_before_window("early", pk=pk)) or press_before_window("ok", pk=pk).state(REASON) != f"FOREIGN;{int(B)}":
        bad.append("RSF3-7 the lower press bound at the press is wrong")


def case_e3(pk, bad):
    if foreign_times(future_press(60.0, pk=pk)) or future_press(3.0, pk=pk).state(REASON) != f"FOREIGN;{int(B)}":
        bad.append("RSF3-7 a press time in the future counts, or one a few seconds ahead does not")


def case_e4(pk, bad):
    if foreign_times(attribute_only_press(False, pk=pk)) or attribute_only_press(True, pk=pk).state(REASON) != f"FOREIGN;{int(B)}":
        bad.append("RSF3-7 an attribute-only change counts as a press, or a fresh press does not")


def case_e5(pk, bad):
    w, d = late_press_edge(1100.0, pk=pk)
    if w.state(REASON) != f"FOREIGN;{int(B)}" or not w.state(BOOKING).startswith("STARTING;"):
        bad.append("RSF3-7 a late press seen only at the lease edge is not written down")


def case_e6(pk, bad):
    w = title_case(pk=pk)
    if "leaves alone" not in w.notifications[UNPROVEN]["title"]:
        bad.append("RSF3-7 the notice title does not say that ECCO leaves the run alone")


def case_g1(pk, bad):
    for at, tx in ((4.0, 6.0), (6.0, 6.0)):
        r = other_automation_run("retry", at=at, tx=tx, pkgs=pk)
        if "STARTED" in r["hist"] or r["ends"] != 0 or r["active"] != "on":
            bad.append("RSF5-1 a press by another automation in the retry window of a refused start is taken for the script's")


def case_g2(pk, bad):
    for tx in (6.0, 40.0):
        r = other_automation_run("first", at=-0.6, tx=tx, pkgs=pk)
        if "STARTED" in r["hist"] or r["ends"] != 0 or r["active"] != "on":
            bad.append("RSF5-2 a press by another automation while the script stages its first attempt is taken for the script's")


def case_g3(pk, bad):
    for rn, rec in NO_START_RECS:
        w, d = starting_rec_world(rec, pk=pk)
        if not w.state(BOOKING).startswith("STARTING;") or d.presses != 0:
            bad.append(f"RSF5-1 a STARTING mark although the script's own result says {rn}")
        elif "cannot prove yet" not in notice_text(w):
            bad.append(f"RSF5-1 the owner is not told about the run the script's result does not confirm ({rn})")


def case_g4(pk, bad):
    for rec in (REC_YES[0], REC_YES[1], REC_YES[2], UNCONFIRMED_RESTART):
        w, d = starting_rec_world(rec, pk=pk)
        if not w.state(BOOKING).startswith("STARTED;") or d.presses != 1:
            bad.append(f"RSF5-1 control: a good result of the script no longer marks and ends the run ({rec[:30]!r})")
    w, d = starting_rec_world(NO_START_RECS[0][1], rec_changed=B - 3600.0, pk=pk)
    if not w.state(BOOKING).startswith("STARTED;") or d.presses != 1:
        bad.append("RSF5-1 control: a result of the script written before the booking's window is read as this booking's")


def case_g5(pk, bad):
    for rn, rec in NO_START_RECS:
        for op_first in ("off", "on"):
            r = reread_world(rec, op_first=op_first, pk=pk)
            w = r["w"]
            if r["d"].presses != 0 or w.state(PENDING) != "off" or not w.state(SESSRES).startswith("LEFT ALONE"):
                bad.append(f"RSF5-1 an End is pressed, or the stop stays pending, after the script's own result says {rn} (dongle busy first: {op_first == 'on'})")
            elif UNPROVEN not in w.notifications or "ecco_lease_guard_auto_declined" in w.notifications or "ecco_lease_guard_auto_stuck" in w.notifications:
                bad.append(f"RSF5-1 the owner is not told, or the notice of a stop that cannot be pressed stays ({rn})")
            elif "leaves alone" not in w.notifications[UNPROVEN]["title"] or "leaves this run alone" not in notice_text(w) or "import ceiling guard still protect this run" not in notice_text(w):
                bad.append(f"RSF5-1 the notice of the re-read does not say that ECCO leaves the run alone and that the dongle's protections still hold ({rn})")


def case_g6(pk, bad):
    for rn, rec, kw in (("STARTED OK", REC_YES[1], {}), ("the restart text", UNCONFIRMED_RESTART, {}), ("a stale result", NO_START_RECS[0][1], dict(rec_changed=B - 3600.0))):
        r = reread_world(rec, pk=pk, **kw)
        if r["d"].presses != 1 or UNPROVEN in r["w"].notifications or r["w"].state(SESSRES).startswith("LEFT ALONE"):
            bad.append(f"RSF5-1 control: the End press is refused although the script's own result is {rn}")


def case_h1(pk, bad):
    for kind, at in (("A", 1.9), ("B", 0.9), ("C", 25.0)):
        r = foreign_chain(kind, at, 6.0, pkgs=pk)
        if not left_alone(r):
            bad.append(f"RSF6 a press by another automation (chain {kind}) is taken for ECCO's: marked STARTED, or ended, or no note, or no notice")


def case_h2(pk, bad):
    w = press_mark_world("own", pk=pk)
    if not w.state(BOOKING).startswith("STARTING;") or w.state(REASON) != "":
        bad.append("E-2 the press that carries the script's own context id is no longer marked STARTING")
    for kind in ("other", "person_same_id", "stale", "empty"):
        w = press_mark_world(kind, pk=pk)
        if not w.state(BOOKING).startswith("BOOKED;") or w.state(REASON) != f"FOREIGN;{int(B)}":
            bad.append(f"E-2 a press that is not positively ECCO's ({kind}) is marked, or its note is not written")


def case_h3(pk, bad):
    w = not_a_press_world(pk=pk)
    if not w.state(BOOKING).startswith("BOOKED;") or w.state(REASON) != "":
        bad.append("E-2 the start button coming back from unavailable is taken for a press")
    w = not_a_press_own_id_world(pk=pk)
    if not w.state(BOOKING).startswith("BOOKED;") or w.state(REASON) != "":
        bad.append("RSF7-6 the start button coming back from unavailable with the script's own context id is taken for a press")


def case_h4(pk, bad):
    w, d, mid = booked_proof(pk=pk)
    if mid != "STARTED" or d.presses != 1:
        bad.append("E-3 control: a BOOKED mark with a matching context id is refused")
    w, d, mid = booked_proof(pk=pk, own=False)
    if mid != "BOOKED" or d.presses != 0:
        bad.append("E-3 a BOOKED mark is made although the context id of the press does not match the helper")


def case_h5(pk, bad):
    r = off_after_disproof(NO_START_RECS[3][1], pk=pk)
    if not r["ans"].startswith("CHECKING") or r["d"].presses != 0:
        bad.append("RSF6-4 the Off answer says ENDING for a run that the script's own result disproves")
    r = off_after_disproof(REC_YES[1], pk=pk)
    if not r["ans"].startswith("ENDING") or r["d"].presses != 1:
        bad.append("RSF6-4 control: the Off answer for a run that is ECCO's is no longer ENDING")


def case_h6(pk, bad):
    r = left_alone_restart(pk=pk)
    if r["after_restart"][0] == "LEFT ALONE" or r["again"] != ("LEFT ALONE", True, 1) or r["d"].presses != 0 or r["helper_after_restart"] != "":
        bad.append("RSF6-5 the LEFT ALONE text outlives its notice: after a restart the run is left alone silently")


def case_h7(pk, bad):
    r = told_once_over_ticks(pk=pk)
    if r["n"] != 1 or r["d"].presses != 0:
        bad.append(f"RSF6-6 the owner is told {r['n']} times over six minute ticks (once expected)")


def case_h8(pk, bad):
    w, d = result_changes_during_run(pk=pk)
    if d.presses != 0 or not w.state(SESSRES).startswith("LEFT ALONE"):
        bad.append("RSF6-6 the stop reads the script's result as it was at the start of the guard's run, not now")


def case_h9(pk, bad):
    r = own_run_control(pkgs=pk)
    if r["mid"] != "STARTED" or r["ends"] != 1 or r["during"][2] != "STARTING":
        bad.append("E-2 control: the start script's own run is no longer marked and ended")
    elif r["after_script"] != "" or r["helper_end"] != "":
        bad.append("RSF7-6 the start script does not clear its press identity helper when it ends (read while the lease is still on)")


CASES = {"h1": case_h1, "h2": case_h2, "h3": case_h3, "h4": case_h4, "h5": case_h5, "h6": case_h6, "h7": case_h7, "h8": case_h8, "h9": case_h9, "g5": case_g5, "g6": case_g6, "c3b": case_c3b, "g1": case_g1, "g2": case_g2, "g3": case_g3, "g4": case_g4, "a": case_a, "rec": case_rec, "b": case_b, "b2": case_b2, "b3": case_b3, "c1": case_c1, "c2": case_c2, "c3": case_c3, "c4": case_c4, "c5": case_c5, "c6": case_c6, "c7": case_c7, "d": case_d,
         "e1": case_e1, "e2": case_e2, "e3": case_e3, "e4": case_e4, "e5": case_e5, "e6": case_e6, "bk": case_bk, "bkctl": case_bkctl, "bko": case_bko, "20": case_20, "21": case_21, "22t": case_22_tick, "22u": case_22_unread, "sf1": case_sf1, "sf1r": case_sf1_readable, "sf2": case_sf2, "sf4": case_sf4,
         "22n": case_22_other_note, "22o": case_22_owner, "22w": case_22_window,
         "rsf1": case_rsf1, "proofback": case_proof_back,
         "r1": case_r1, "ctl": case_ctl, "blip": case_blip, "r4": case_r4, "nd": case_nd, "nk": case_nk, "other": case_other, "edge": case_edge, "press": case_press, "armed": case_armed, "nwin": case_nwin}


def battery(guard=None, perm=None, cases=None, fps=None) -> list[str]:
    """One compact case per new rule, against mutated packages. Returns the names of the rules that failed."""
    bad: list[str] = []
    pk = [fps or FPS, GATE, perm or PERM, EVID, SESS, guard or GUARD, MSG]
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
    ("the mark is never retried at the minute tick (FPD-22)", " and trigger.id == 'tick' and (proof_booked or proof_starting) }}\"", " and false and (proof_booked or proof_starting) }}\"", ("22t", "proofback")),
    ("a mark at the tick judges nothing (FPD-22)", "          late_mark: \"{{ mark_late and trigger.id == 'tick' }}\"", "          late_mark: \"{{ false }}\"", ("22t",)),
    ("press_unread_ours is back: an unreadable start button after a restart is the script's again (RSF3-1, D-10)", " and trigger.id == 'tick' and (proof_booked or proof_starting) }}\"", " and ((trigger.id == 'tick' and (proof_booked or proof_starting)) or (trigger.id in ['lease', 'tick'] and press_unread and restart_seen and not o_owner)) }}\"", ("22u", "rsf1")),
    ("press_unread_ours is back at the minute tick only (RSF3-1, D-10)", " and trigger.id == 'tick' and (proof_booked or proof_starting) }}\"", " and (trigger.id == 'tick' and ((proof_booked or proof_starting) or (press_unread and restart_seen and not o_owner))) }}\"", ("22u", "rsf1")),
    ("press_unread_ours is back without the owner's origin test (RSF3-1, D-10)", " and trigger.id == 'tick' and (proof_booked or proof_starting) }}\"", " and ((trigger.id == 'tick' and (proof_booked or proof_starting)) or (trigger.id in ['lease', 'tick'] and press_unread and restart_seen)) }}\"", ("22o",)),
    ("press_unread_ours is back without the restart note (RSF3-1, D-10)", " and trigger.id == 'tick' and (proof_booked or proof_starting) }}\"", " and ((trigger.id == 'tick' and (proof_booked or proof_starting)) or (trigger.id in ['lease', 'tick'] and press_unread and not o_owner)) }}\"", ("22u",)),
    ("a rejected lease is never remembered (P96SF-1)", "                value_template: \"{{ foreign_now }}\"", "                value_template: \"{{ false }}\"", ("sf1", "sf2", "edge")),
    ("a rejected lease can still be marked at the lease edge (P96SF-1)", "in_window and not foreign_seen and (proof_booked or proof_starting) }}\"", "in_window and (proof_booked or proof_starting) }}\"", ("sf1r",)),
    ("a rejected lease can still be marked at a minute tick (P96SF-1)", "in_window and not foreign_seen and trigger.id == 'tick'", "in_window and trigger.id == 'tick'", ("sf1r",)),
    ("the Home Assistant start wipes the rejected-lease note (P96SF-1)", " or (held and rs == 'FOREIGN;' ~ (bk[2] | int(0)))", "", ("sf1",)),
    ("the Home Assistant start overwrites the rejected-lease note with the restart note (P96SF-1)", " != 'FOREIGN;' ~ ((states('input_text.ecco_auto_booking_free_power').split(';') + ['', '', ''])[2] | int(0))", " != 'NONE;'", ("sf1",)),
    ("the owner is never told about a run ECCO leaves alone (P96SF-1)", "and age >= 60 and age < 120 }}", "and false }}", ("sf1",)),
    ("a mark at the minute tick does not judge the price (P96SF-4)", " or trigger.id == 'lease' or late_mark }}", " or trigger.id == 'lease' }}", ("sf4",)),
    ("a late mark outside the booking window (P96SF-5)", "mark_late: \"{{ lease_on_now and in_window and not foreign_seen", "mark_late: \"{{ lease_on_now and not foreign_seen", ("22w",)),
    ("a restart note of any booking is accepted (P96SF-5)", "restart_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power') == 'RESTART;' ~ b_start }}\"", "restart_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power').startswith('RESTART;') }}\"", ("22n",)),
    # round 7 (SF2-R6, decision D-7): the seven mutants of the new rules that survived the first battery of round 6
    ("no notice dismissal at the mark (D-7)", "                  notification_id: ecco_lease_guard_auto_unproven\n      # A RUN THE GUARD CANNOT PROVE", "                  notification_id: ecco_lease_guard_auto_unproven_x\n      # A RUN THE GUARD CANNOT PROVE", ("nd",)),
    ("the rejected-lease note is wiped at the end of a lease (D-7)", "(held and rs == 'FOREIGN;' ~ (bk[2] | int(0)))", "(held and trigger.id == 'start' and rs == 'FOREIGN;' ~ (bk[2] | int(0)))", ("nk",)),
    ("the lease-edge note without the booking window (D-7)", "foreign_now: \"{{ b_start > 0 and lease_on_now and in_window and not press_unread", "foreign_now: \"{{ b_start > 0 and lease_on_now and not press_unread", ("edge",)),
    ("the lease-edge note without its lower press bound (D-7)", "and not press_unread and press_ts >= b_start - 60 and not foreign_seen and ((b_status", "and not press_unread and not foreign_seen and ((b_status", ("edge",)),
    ("the lease-edge note for any booking status (D-7)", "((b_status == 'STARTING' and (press_not_script or press_by_person)) or (booked_cand and press_by_person)) }}\"", "(press_not_script or press_by_person) }}\"", ("edge",)),
    ("a rejected-lease note of ANY booking is accepted (D-7)", "foreign_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power') == 'FOREIGN;' ~ b_start }}\"", "foreign_seen: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power').startswith('FOREIGN;') }}\"", ("other",)),
    ("the notice without the booking window (D-7)", "{{ trigger.id == 'tick' and lease_on_now and in_window and (b_status", "{{ trigger.id == 'tick' and lease_on_now and (b_status", ("nwin",)),
    # round 7: the new rules themselves (SF2-R1, SF2-R4, SF2-R5)
    ("the press of the owner is never written down at the press (SF2-R1)", "          value: \"{{ 'FOREIGN;' ~ fb_start }}\"", "          value: \"{{ states('input_text.ecco_auto_guard_stop_reason_free_power') }}\"", ("r1", "armed")),
    ("a press time that is not fresh counts at the press (SF2-R1)", "fb_fresh: \"{{ fb_ts > 0 and (fb_now - fb_ts) <= 30 and (fb_ts - fb_now) <= 5 }}\"", "fb_fresh: \"{{ fb_ts > 0 }}\"", ("press",)),
    ("the note at the press for any booking status (SF2-R1)", "and (fb[0] in ['STARTING', 'BOOKED'] or (fb[0] == 'STARTED' and fb_lease_off)) and not fb_ecco", "and not fb_ecco", ("press",)),
    ("the note at the press without the booking window (SF2-R1)", "fb_end > fb_start and fb_now >= fb_start - 120 and fb_now <= fb_end + 300", "fb_end > fb_start", ("press",)),
    ("every press is written down at the press, also the start script's own (SF2-R1, E-2)", "          fb_ecco: >-\n            {{ fb_ctx_ok and not fb_person and trigger.to_state.context.id is defined and fb_hid not in ['', 'unknown', 'unavailable'] and (trigger.to_state.context.id | string) == fb_hid }}", "          fb_ecco: >-\n            {{ false }}", ("ctl", "h9")),
    ("the lease edge takes the origin record as evidence again (the old rule, SF2-R5)", "(b_status == 'STARTING' and (press_not_script or press_by_person))", "(b_status == 'STARTING' and (not press_ours or press_by_person))", ("blip",)),
    ("the lease-edge evidence is always true (SF2-R5)", "          press_not_script: \"{{ (not script_on and press_ts > script_off_ts + 1) or press_after_off or press_ts > b_start + 1000 }}\"", "          press_not_script: \"{{ true }}\"", ("ctl",)),
    ("the BOOKED branch needs no proof of the press any more (the old rule, RSF3-2)", "proof_booked: \"{{ booked_cand and own_press and press_id_match and press_ts >= b_start - 1 and fp_rec_pressed }}\"", "proof_booked: \"{{ booked_cand }}\"", ("bk",)),
    ("the BOOKED branch is not tried again at the minute tick (RSF3-2)", " and trigger.id == 'tick' and (proof_booked or proof_starting) }}\"", " and trigger.id == 'tick' and proof_starting }}\"", ("bkctl",)),
    ("the notice does not cover a BOOKED booking (RSF3-2)", "and in_window and (b_status == 'STARTING' or booked_cand or (b_status == 'BOOKED' and foreign_seen) or run_over) and not mark_any and age >= 60", "and in_window and (b_status == 'STARTING' or (b_status == 'BOOKED' and foreign_seen) or run_over) and not mark_any and age >= 60", ("bk",)),
    ("a BOOKED booking whose origin record is not the arranger's is a candidate (RSF3-2)", "booked_cand: \"{{ b_status == 'BOOKED' and nowt <= b_start + 900 and o_auto }}\"", "booked_cand: \"{{ b_status == 'BOOKED' and nowt <= b_start + 900 }}\"", ("bko",)),
    ("the notice of a run ECCO leaves alone has no sentence about the dongle's protections (RSF3-5)", "and its import ceiling guard still protect this run, whoever started it; its timer", "and its restore still end it; its timer", ("r1",)),
    ("the notice of a run ECCO cannot prove yet has no sentence about the dongle's protections (RSF3-5)", "and its import ceiling guard still protect this run, whoever started it, and its timer", "and its restore still end it, and its timer", ("r4",)),
    ("the notice always says that ECCO leaves the run alone (SF2-R4)", "{%- if foreign_seen or foreign_now -%}", "{%- if true -%}", ("r4",)),
    ("the notice never says that ECCO leaves the run alone (SF2-R4)", "{%- if foreign_seen or foreign_now -%}", "{%- if false -%}", ("r1",)),
    # round 9 (decisions D-11 a to c, RSF3-7): a mutant for every new rule
    ("the BOOKED proof drops the booked-start bound (RSF4-1)", " and own_press and press_id_match and press_ts >= b_start - 1 and fp_rec_pressed }}\"", " and own_press and press_id_match and fp_rec_pressed }}\"", ("a", "rec")),
    ("the BOOKED proof drops the script's own result (RSF4-1)", " and press_ts >= b_start - 1 and fp_rec_pressed }}\"", " and press_ts >= b_start - 1 }}\"", ("rec",)),
    ("a result of the script written before the booking's window counts (RSF4-1)", "fp_rec_fresh: \"{{ b_start > 0 and fp_rec_ts >= b_start - 60 }}\"", "fp_rec_fresh: \"{{ true }}\"", ("rec", "g4")),
    ("a result that says the press was refused still counts as a press (RSF4-1)", "'refused' in fp_rec or ", "", ("rec",)),
    ("a lease that began before the press counts (RSF4-2)", " and not press_by_person and lease_after_press }}\"", " and not press_by_person }}\"", ("b", "b3")),
    ("the script's own result does not stop a STARTING mark at all (RSF4-2, RSF5-1)", "and own_press and not fp_rec_no_start }}\"", "and own_press }}\"", ("b2", "g1", "g2", "g3")),
    # round 10 (RSF5-1, RSF5-2): a mutant for each word of the script's own result, and for the freshness and the restart recovery's text
    ("the script's refusal (nothing written) is no longer read (RSF5-1)", "fp_rec_fresh and ('nothing written' in fp_rec or 'waiting:' in fp_rec", "fp_rec_fresh and ('waiting:' in fp_rec", ("b2", "g3")),
    ("the script's waiting is no longer read (RSF5-1)", "'nothing written' in fp_rec or 'waiting:' in fp_rec or 'nothing pressed' in fp_rec or 'never reached' in fp_rec or 'this run did not confirm", "'nothing written' in fp_rec or 'nothing pressed' in fp_rec or 'never reached' in fp_rec or 'this run did not confirm", ("g3", "g1")),
    ("the script's nothing pressed is no longer read (RSF5-1)", "'waiting:' in fp_rec or 'nothing pressed' in fp_rec or 'never reached' in fp_rec or 'this run did not confirm", "'waiting:' in fp_rec or 'never reached' in fp_rec or 'this run did not confirm", ("g3", "g2")),
    ("the script's never reached the dongle is no longer read (RSF5-1)", "'nothing pressed' in fp_rec or 'never reached' in fp_rec or 'this run did not confirm", "'nothing pressed' in fp_rec or 'this run did not confirm", ("g3",)),
    ("the script's did not confirm that it started it is no longer read (RSF5-1)", "or 'this run did not confirm that it started it' in fp_rec or 'no answer from the dongle' in fp_rec", "or 'no answer from the dongle' in fp_rec", ("g3",)),
    ("the script's did not confirm is read in the restart recovery's words too (RSF5-1)", "or 'this run did not confirm that it started it' in fp_rec or 'no answer", "or 'did not confirm that it started it' in fp_rec or 'no answer", ("g4",)),
    # round 10, second part (RSF5-1): the script's own result is read again before every End press
    ("the re-read before the End press is removed (RSF5-1)", "                value_template: \"{{ rec_now_no_start }}\"", "                value_template: \"{{ false }}\"", ("g5",)),
    ("the re-read ignores the script's refusal (nothing written) (RSF5-1)", "'nothing written' in rec_now or 'waiting:' in rec_now", "'waiting:' in rec_now", ("g5",)),
    ("the re-read ignores the script's waiting (RSF5-1)", "'waiting:' in rec_now or 'nothing pressed' in rec_now", "'nothing pressed' in rec_now", ("g5",)),
    ("the re-read ignores the script's nothing pressed (RSF5-1)", "'nothing pressed' in rec_now or 'never reached' in rec_now", "'never reached' in rec_now", ("g5",)),
    ("the re-read ignores the script's never reached the dongle (RSF5-1)", "'never reached' in rec_now or 'this run did not confirm that it started it' in rec_now", "'this run did not confirm that it started it' in rec_now", ("g5",)),
    ("the re-read ignores the script's did not confirm that it started it (RSF5-1)", "or 'this run did not confirm that it started it' in rec_now or 'no answer", "or 'no answer", ("g5",)),
    ("the re-read reads the restart recovery's words too (RSF5-1)", "or 'this run did not confirm that it started it' in rec_now or 'no answer", "or 'did not confirm that it started it' in rec_now or 'no answer", ("g6",)),
    ("the re-read reads a result written before the booking's window (RSF5-1)", "rec_now_ts >= b_start - 60 and (", "(", ("g6",)),
    ("the re-read leaves the stop pending (RSF5-1)", "              - action: input_boolean.turn_off\n                target:\n                  entity_id: input_boolean.ecco_auto_guard_stop_pending_free_power\n              - action: persistent_notification.dismiss\n                data:\n                  notification_id: ecco_lease_guard_auto_declined", "              - action: persistent_notification.dismiss\n                data:\n                  notification_id: ecco_lease_guard_auto_declined", ("g5",)),
    ("the re-read leaves the notice of a stop that cannot be pressed (RSF5-1)", "                  notification_id: ecco_lease_guard_auto_declined\n              - action: persistent_notification.dismiss\n                data:\n                  notification_id: ecco_lease_guard_auto_stuck\n              - choose:", "                  notification_id: ecco_lease_guard_auto_declined_x\n              - action: persistent_notification.dismiss\n                data:\n                  notification_id: ecco_lease_guard_auto_stuck\n              - choose:", ("g5",)),
    ("the re-read does not write the guard's result text (RSF5-1)", "value: \"{{ ('LEFT ALONE - the result of the start script", "value: \"{{ ('ENDING - the result of the start script", ("g5",)),
    ("the re-read does not tell the owner (RSF5-1)", "notification_id: ecco_lease_guard_auto_unproven\n                          title: \"ECCO: a Free Power run is going on that ECCO leaves alone\"", "notification_id: ecco_lease_guard_auto_unproven_x\n                          title: \"ECCO: a Free Power run is going on that ECCO leaves alone\"", ("g5",)),
    ("the notice of the re-read has no sentence about the dongle's protections (RSF5-1)", "and its import ceiling guard still protect this run, whoever started it. Its timer ends it at its end time", "and its restore still end it by themselves. Its timer ends it at its end time", ("g5",)),
    ("the notice of the re-read says that ECCO cannot prove yet instead of leaving the run alone (RSF5-1)", "title: \"ECCO: a Free Power run is going on that ECCO leaves alone\"\n                          message: >-", "title: \"ECCO: a Free Power run is going on that ECCO cannot prove yet that it started\"\n                          message: >-", ("g5",)),
    ("the re-read does not stop the automation, the End is pressed anyway (RSF5-1)", "              - stop: \"the start script's own result does not confirm that its press started this run: nothing is pressed\"", "              - action: persistent_notification.dismiss\n                data:\n                  notification_id: ecco_lease_guard_auto_x", ("g5",)),
    ("the notice counts from the lease flag only (RSF4-2)", "[(as_timestamp(ls.last_changed, nowt) if ls is not none else nowt), (as_timestamp(bk.last_changed, 0) if bk is not none else 0)] | max", "(as_timestamp(ls.last_changed, nowt) if ls is not none else nowt)", ("b",)),
    ("a press with a user id is taken for the script's at the marks (D-11 c)", "press_ctx_ok and not press_by_person and lease_after_press", "press_ctx_ok and lease_after_press", ("c5",)),
    ("a press whose context cannot be read counts (D-11 c)", "own_press: \"{{ press_ours and press_ctx_ok and", "own_press: \"{{ press_ours and", ("c3", "c3b")),
    ("a person's press is not written down at the lease edge (D-11 c)", "((b_status == 'STARTING' and (press_not_script or press_by_person)) or (booked_cand and press_by_person))", "(b_status == 'STARTING' and press_not_script)", ("c5",)),
    ("a person who started the start script himself (the script's own context id AND his user id) is taken for ECCO's at the press (D-11 c, E-2)", "{{ fb_ctx_ok and not fb_person and trigger.to_state.context.id is defined", "{{ fb_ctx_ok and trigger.to_state.context.id is defined", ("h2",)),
    ("the press mark takes a person's press for the script's (D-11 c)", "tc is not none and tc.user_id is defined and tc.user_id is none and tc.id is defined", "tc is not none and tc.id is defined", ("c6", "h2")),
    ("the note of a person's press is wiped for a BOOKED booking (D-11 c)", "{%- set held = bk | length == 7 and bk[0] in ['STARTING', 'BOOKED'] -%}", "{%- set held = bk | length == 7 and bk[0] in ['STARTING'] -%}", ("c7",)),
    ("the note of a person's press is not kept through a restart (D-11 c)", "(held and rs == 'FOREIGN;' ~ (bk[2] | int(0)))", "false", ("c4",)),
    # RSF3-7: the seven survivors of the review of round 8
    ("a note of ANOTHER booking blocks the note at the press (RSF3-7)", "and states('input_text.ecco_auto_guard_stop_reason_free_power') != 'FOREIGN;' ~ fb_start }}", "and not states('input_text.ecco_auto_guard_stop_reason_free_power').startswith('FOREIGN;') }}", ("e1",)),
    ("the lower press bound at the press is removed (RSF3-7)", "and fb_ts >= fb_start - 60 and fb_fresh", "and fb_fresh", ("e2",)),
    ("a press time in the future counts at the press (RSF3-7)", " and (fb_ts - fb_now) <= 5 }}\"", " }}\"", ("e3",)),
    ("an attribute-only change counts as a press (RSF3-7)", " and trigger.from_state.state != trigger.to_state.state }}", " }}", ("e4", "h3")),
    ("a press later than the script presses is no evidence at the lease edge (RSF3-7)", "or press_after_off or press_ts > b_start + 1000 }}\"", "or press_after_off }}\"", ("e5",)),
    ("foreign_now is dropped from the notice title (RSF3-7)", "if (foreign_seen or foreign_now or run_over) else", "if (foreign_seen or run_over) else", ("e6",)),
    # round 11 (E-1 to E-5): a mutant for every new rule
    ("the press at the press is written down only for a person (the old rule: absence of a user id is proof, E-1)", "and (fb[0] in ['STARTING', 'BOOKED'] or (fb[0] == 'STARTED' and fb_lease_off)) and not fb_ecco", "and (fb[0] in ['STARTING', 'BOOKED'] or (fb[0] == 'STARTED' and fb_lease_off)) and fb_person", ("h1", "h2")),
    ("every press is taken for ECCO's at the press (E-2)", "          fb_ecco: >-\n            {{ fb_ctx_ok and not fb_person and trigger.to_state.context.id is defined and fb_hid not in ['', 'unknown', 'unavailable'] and (trigger.to_state.context.id | string) == fb_hid }}", "          fb_ecco: >-\n            {{ true }}", ("h1", "h2")),
    ("the context id of the press is not compared at the press (E-2)", "and fb_hid not in ['', 'unknown', 'unavailable'] and (trigger.to_state.context.id | string) == fb_hid }}", "}}", ("h1", "h2")),
    ("a restore of the start button (unavailable and back) counts as a press (lab fact PRESS_DEFINITION)", "{{ trigger.from_state is not none and trigger.to_state is not none and trigger.from_state.state not in ['unavailable']", "{{ trigger.from_state is not none and trigger.to_state is not none", ("h3",)),
    ("the press mark takes any press without a user id for the script's (E-1)", " and tc.id is defined and hid not in ['', 'unknown', 'unavailable'] and (tc.id | string) == hid }}", " }}", ("h2",)),
    ("a BOOKED mark does not need the context id of the press (E-3)", "{{ booked_cand and own_press and press_id_match and press_ts", "{{ booked_cand and own_press and press_ts", ("h4",)),
    ("the context id of the stored press is not compared at a BOOKED mark (E-3)", "and hid not in ['', 'unknown', 'unavailable'] and (bs0.context.id | string) == hid }}", "}}", ("h4",)),
    ("the press mark does not read that the press is a NEW press (RSF7-6)", "          {%- set newp = trigger.id != 'press' or (trigger.from_state is not none and trigger.to_state is not none and trigger.from_state.state not in ['unavailable']\n                         and trigger.to_state.state not in ['unavailable', 'unknown'] and trigger.from_state.state != trigger.to_state.state) -%}", "          {%- set newp = true -%}", ("h3",)),
    ("the script's text 'no answer from the dongle' alone no longer keeps the STARTING mark away (E-3)", "or 'this run did not confirm that it started it' in fp_rec or 'no answer from the dongle' in fp_rec or 'outcome unconfirmed' in fp_rec)", "or 'this run did not confirm that it started it' in fp_rec or 'outcome unconfirmed' in fp_rec)", ("g3",)),
    ("the script's text 'outcome unconfirmed' alone no longer keeps the STARTING mark away (E-3)", "or 'no answer from the dongle' in fp_rec or 'outcome unconfirmed' in fp_rec)", "or 'no answer from the dongle' in fp_rec)", ("g3",)),
    ("the re-read ignores 'no answer from the dongle' (E-3)", "or 'no answer from the dongle' in rec_now or 'outcome unconfirmed' in rec_now)", "or 'outcome unconfirmed' in rec_now)", ("g5",)),
    ("the re-read ignores 'outcome unconfirmed' (E-3)", "or 'no answer from the dongle' in rec_now or 'outcome unconfirmed' in rec_now)", "or 'no answer from the dongle' in rec_now)", ("g5",)),
    ("a BOOKED mark takes 'outcome unconfirmed' for a press again (E-3)", "and 'start transaction began' in fp_rec)) }}", "and ('start transaction began' in fp_rec or 'outcome unconfirmed' in fp_rec))) }}", ("rec",)),
    ("the stop reads the script's result as it was when the guard's run began (RSF6-6)", "          rec_now: \"{{ states('input_text.ecco_free_power_schedule_last_result') }}\"", "          rec_now: \"{{ fp_rec }}\"", ("h8",)),
    ("the owner is told again at every tick (the told-once condition is always true, RSF6-6)", "value_template: \"{{ not states('input_text.ecco_auto_sessions_result').startswith('LEFT ALONE') }}\"", "value_template: \"{{ true }}\"", ("h7",)),
    ("the LEFT ALONE text survives a Home Assistant start (RSF6-5)", "value_template: \"{{ states('input_text.ecco_auto_sessions_result').startswith('LEFT ALONE') }}\"", "value_template: \"{{ false }}\"", ("h6",)),
]
for label, old, new, cases in GM:
    for _l, gk in T.mutants(GUARD_TEXT, [(label, old, new)]):
        got = battery(guard=gk, cases=cases)
        check(f"guard mutant caught: {label}", bool(got), "the battery passed")
PM = [
    ("the Off answers ENDING for a STARTING mark whose lease reads on (the old answer, FPD-21)", "value: \"CHECKING - the Free Power permission is OFF and a run is going on. ECCO checks", "value: \"ENDING - the Free Power permission is OFF and a run is going on. ECCO checks"),
]
for label, pk_ in T.mutants(PERM_TEXT, PM):
    got = battery(perm=pk_, cases=("21",))
    check(f"permission mutant caught: {label}", bool(got), "the battery passed")
PM2 = [
    ("the Off answers ENDING for a start that may be under way (D-11 d)", "value: \"CHECKING - the Free Power permission is OFF and an automatic start may be under way.", "value: \"ENDING - the Free Power permission is OFF and an automatic start may be under way."),
    ("the Off answers ENDING while the lease reads on and the run is not proven (D-11 d)", "value: \"CHECKING - the Free Power permission is OFF and a run is going on.", "value: \"ENDING - the Free Power permission is OFF and a run is going on."),
    ("the Off answer of a start that may be under way is the plain OK (D-11 d)", "value_template: \"{{ states('input_text.ecco_auto_booking_free_power').startswith('STARTING;') }}\"", "value_template: \"{{ false }}\""),
]
for label, pk_ in T.mutants(PERM_TEXT, PM2):
    got = battery(perm=pk_, cases=("d",))
    check(f"permission mutant caught: {label}", bool(got), "the battery passed")
PM3 = [
    ("the Off answer does not read the script's own result (RSF6-4)", "CHECKING - the Free Power permission is OFF and a run is going on, but the start script's own result does not confirm that ECCO's press started it.", "ENDING - the Free Power permission is OFF and a run is going on, but the start script's own result does not confirm that ECCO's press started it."),
]
for label, pk_ in T.mutants(PERM_TEXT, PM3):
    got = battery(perm=pk_, cases=("h5",))
    check(f"permission mutant caught: {label}", bool(got), "the battery passed")
FM = [
    ("the start script never clears its press identity helper at its end (RSF7-6)", '          entity_id: input_text.ecco_free_power_start_press_context\n        data:\n          value: ""\n', "          entity_id: input_text.ecco_free_power_start_press_context\n        data:\n          value: \"{{ states('input_text.ecco_free_power_start_press_context') }}\"\n", ("h9",)),
    ("the start script does not write its context id into the helper (E-2)", "            value: \"{{ context.id if context is defined and context is not none else '' }}\"", "            value: \"\"", ("h9", "h1")),
]
for label, old, new, cases in FM:
    for _l, fk in T.mutants(FPS_TEXT, [(label, old, new)]):
        got = battery(fps=fk, cases=cases)
        check(f"start script mutant caught: {label}", bool(got), "the battery passed")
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

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the residual findings of the proof-based identity (FPD-20 to FPD-24):")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the residual findings of the proof-based identity (FPD-20 to FPD-24) checks passed")
