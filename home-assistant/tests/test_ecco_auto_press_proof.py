"""Offline suite for the PROOF-BASED IDENTITY OF AN AUTOMATIC RUN (review findings FPD-11 to FPD-15 of the automatic path, round 4): home-assistant/packages/ecco_lease_guard_auto.yaml (the End count, the
press mark, its proof-based revert, the lease mark), ecco_auto_permission.yaml (the Off answer) and ecco_auto_messages.yaml (the plain sentence of a run that never started).

WHAT THE RE-CHECK FOUND (all reproduced with the real packages before the fix):
  FPD-11  an End tapped in the seconds of the start (before the lease existed, so the dongle ignored it) or for an earlier run counted as "End already pressed for this run": a later Off then ended nothing.
  FPD-12  the press mark was given up after 10 seconds from stale readings (an API stall: the publishes are held, the entities still read their old values): the lease then came on unmarked and an Off ended nothing.
  FPD-13  the mark was kept after a refused press: an owner's own run a few seconds later was taken for the arranger's and ended (the FPD-2 harm in a new window).
  FPD-14  a Home Assistant start in the middle of a start discarded the mark: the run came on unmarked, the permission read SUSPENDED, an Off later answered a false OK and ended nothing.
  FPD-15  a start refused at the gate and then stopped (a hold) was judged "settings not confirmed put back": a misleading verdict for a run that never started.

THE RULES NOW (this suite proves each end to end with the real packages and the shared model of the dongle):
  [1] End count    only an End pressed AFTER the run became STARTED counts as pressed: an End in the seconds of the start, or before the start, is ignored by the guard
  [2] stall        the API stops delivering for 30 to 110 seconds from the press: the mark is kept, the lease is marked when it comes on, an Off or a hold ends it once (round 11, E-3: from a stall of about 65 seconds the start script has written that its press got no answer, outcome unconfirmed, before the lease comes on: the mark is kept but the run is left alone, with a notice)
  [3] owner's run  a refused or cancelled start closes the mark at once (the start script's own text is the proof); an owner's own start a few seconds later is never touched; an owner press after the script
                   finished is never taken for the script's
  [4] restart      a restart in the middle of a start keeps the mark: the run is marked when the lease comes on; nothing ends it by itself; an Off (before or after the lease) or a hold ends it; Off answers ENDING
  [5] proof table  which final result texts of the start script prove that nothing began (and which do not)
  [6] plain words  a run that never started gets its own sentence in the verdict; a refused start that a hold stopped is closed as CANCELLED with no verdict
  [7] mutation     in-memory mutants of the three packages, each caught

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

_G, GUARD = T.load_pkg("ecco_lease_guard_auto.yaml")
GUARD_TEXT = _G
PERM_TEXT, PERM = T.load_pkg("ecco_auto_permission.yaml")
_E, EVID = T.load_pkg("ecco_auto_evidence.yaml")
_S, SESS = T.load_pkg("ecco_auto_sessions.yaml")
_A, GATE = T.load_pkg("ecco_schedule_gate.yaml")
_F, FPS = T.load_pkg("ecco_free_power_schedule.yaml")
MSG_TEXT, MSG = T.load_pkg("ecco_auto_messages.yaml")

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
RESULT = "input_text.ecco_auto_sessions_result"
PERM_RESULT = "input_text.ecco_auto_perm_result"
HOLD = "sensor.ecco_plan_export_hold"
V = "input_text.ecco_auto_ev_free_power_last_verdict"
PAUSED = "input_boolean.ecco_auto_ev_free_power_paused"
LAST = "input_text.ecco_auto_message_last"
NOTIFY = "notify.mobile_app_OWNER_PHONE"
REC = "ecco_auto_ev_record_run"
D0 = S.parse_local("2026-12-28 13:00:00")
B = S.parse_local("2026-12-28 10:30:00")          # the booked start of the unit worlds
ALL_PKGS = [FPS, GATE, PERM, EVID, SESS, GUARD, MSG]


def sent(w):
    return [c for c in w.service_log if c[1] == NOTIFY]


def verdicts(ha):
    return [r for r in ha.runs if r[1] == REC]


def status_path(w):
    """The booking record's status words from the first STARTING on (consecutive repeats dropped): the life of the run's identity."""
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


def ends_after_lease(w, d):
    t0 = lease_on_t(w)
    return [t for t in d.end_presses if t0 is not None and t >= t0]


# ===========================================================================================================================
# the end-to-end world: ECCO books 13:00 with the real packages and the shared model of the dongle
# ===========================================================================================================================
def eworld(tx=6.0, pkgs=None, setup=None):
    w, ha, d = T.e2e_world(pkgs or ALL_PKGS)
    d.transaction_s = tx
    if setup:
        setup(w, ha, d)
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


def press_end_at(w, t):
    w.at(t, lambda: w.service_handlers["button.press"](ENDBTN, {}))


def owner_start(w, d, at, bound=6):
    """The owner's own Free Power start (stage, arm, press) at `at`; retried a bounded number of times if the dongle's gate refuses it (bus busy)."""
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


def restart(w, ha, pkgs, down_for=10.0, refresh_probe=True):
    """Home Assistant goes down (every script step and trigger stops, the dongle goes on) and comes back: the boot marker is new (unless refresh_probe is False: a harness that only fires the start triggers), every start trigger fires."""
    ha.stop()
    w.run_until(w.t + down_for)
    if refresh_probe:
        T.kill(w, "sensor.ecco_auto_boot_probe", "unavailable")
        w.set("sensor.ecco_auto_boot_probe", "up")
    pk = [T.sim_copy(p) for p in pkgs] + [copy.deepcopy(T.STUB_ALERT)]
    ha2 = S.HA(w, pk)
    ha2.start()
    return ha2


# ===========================================================================================================================
print("[1] only an End pressed AFTER the run became STARTED counts (review finding FPD-11)")
for tx in (6.0, 40.0):
    for what in ("off", "hold"):
        w, ha, d = eworld(tx)
        P0 = to_press(w, d)
        press_end_at(w, P0 + 1.0)                    # the owner taps End one second after the start press: no lease yet, the dongle ignores it
        w.run_until(P0 + 3.0)
        tag = f"[tx {tx:g} s, End at +1 s then {what} at +3 s]"
        if what == "off":
            ans = off(ha, w)
        else:
            w.set(HOLD, "held")
            ans = ""
        w.run_until(T.local("13:30"))
        e_after = ends_after_lease(w, d)
        check(f"{tag} (setup) the early End really was pressed and ignored, the run really started", len(d.end_presses) >= 2 and lease_on_t(w) is not None and d.end_presses[0] < lease_on_t(w), f"{d.end_presses} {lease_on_t(w)}")
        check(f"{tag} the guard presses End exactly once AFTER the lease came on, and the run is over", len(e_after) == 1 and len(d.end_presses) == 2 and w.state(ACTIVE) == "off" and w.state(STATUS).startswith("RESTORED OK"), f"{d.end_presses} {w.state(ACTIVE)} {w.state(STATUS)}")
        check(f"{tag} the owner is told it was ended by the guard" + (" and the Off answered CHECKING (the run was not proven yet at +3 s)" if what == "off" else ""), w.state(RESULT).startswith("ENDED by the lease guard") and (what != "off" or ans.startswith("CHECKING")), f"{w.state(RESULT)} {ans}")
        if what == "off":
            check(f"{tag} the Off is the owner's own act: no failure recorded, nothing paused, the booking closed", len(verdicts(ha)) == 0 and w.state(PAUSED) == "off" and w.state(BOOKING).startswith("JUDGED;"), f"{len(verdicts(ha))} {w.state(PAUSED)} {w.state(BOOKING)}")
        else:
            check(f"{tag} exactly one verdict (not clean), the function paused, the booking closed", len(verdicts(ha)) == 1 and w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and w.state(BOOKING).startswith("JUDGED;"), f"{len(verdicts(ha))} {w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)}")

w, ha, d = eworld(6.0)
press_end_at(w, S.parse_local("2026-12-28 12:59:00"))     # an End for an earlier run, a minute before this one
P0 = to_press(w, d)
w.run_until(T.local("13:10"))
ans = off(ha, w)
w.run_until(T.local("13:30"))
check("[an End pressed at 12:59 for an earlier run, Off at 13:10] the guard still presses End once after the lease came on, and the run is over", len(ends_after_lease(w, d)) == 1 and len(d.end_presses) == 2 and w.state(ACTIVE) == "off" and ans.startswith("ENDING"), f"{d.end_presses} {w.state(ACTIVE)} {ans}")
w, ha, d = eworld(6.0)
P0 = to_press(w, d)
press_end_at(w, P0 + 1.0)
w.run_until(T.local("14:10"))
run(w, 150)
check("[control] an early End tap and nothing else wrong: the guard presses nothing more, the run ends at its own time and is judged CLEAN", len(d.end_presses) == 1 and w.state(V) == "CLEAN" and w.state(BOOKING).startswith("JUDGED;") and w.state(PAUSED) == "off", f"{d.end_presses} {w.state(V)} {w.state(BOOKING)}")
w, ha, d = eworld(6.0)
P0 = to_press(w, d)
w.run_until(P0 + 120.0)
t_end = w.t + 1.0
press_end_at(w, t_end)                                       # the owner ends the run himself (End after the lease): the guard stands down
w.run_until(t_end + 0.5)
w.set(HOLD, "held")
w.run_until(T.local("13:30"))
check("[control] an End pressed by the owner AFTER the run became STARTED is respected: the guard presses nothing", len(d.end_presses) == 1, f"{d.end_presses}")


# ===========================================================================================================================
print("[2] the API stops delivering for a while after the press: the mark is kept (review finding FPD-12)")


def stall_case(stall, cause, tx=6.0, pkgs=None):
    w, ha, d = eworld(tx, pkgs=pkgs)
    P0 = to_press(w, d)
    d.stalls.append((P0 + 0.2, P0 + stall))
    w.run_until(P0 + 10.0)
    ans = ""
    if cause == "off":
        ans = off(ha, w)
    elif cause == "hold":
        w.set(HOLD, "held")
    w.run_until(T.local("14:10") if cause is None else T.local("13:30"))
    run(w, 200)
    return dict(w=w, ha=ha, d=d, ans=ans, ends=len(d.end_presses), active=w.state(ACTIVE), booking=w.state(BOOKING), hist=status_path(w), result=w.state(RESULT), verdicts=len(verdicts(ha)), paused=w.state(PAUSED), v=w.state(V))


for stall in (30.0, 60.0, 75.0, 85.0, 110.0):
    for cause in ("off", "hold"):
        r = stall_case(stall, cause)
        tag = f"[stall {stall:g} s, {cause} at +10 s]"
        if stall <= 60.0:
            # the lease comes on before the start script has written that its press got no answer: the mark is kept and the run is marked STARTED
            check(f"{tag} the booking never went back to BOOKED after the press: STARTING, then STARTED, then JUDGED", r["hist"] == ["STARTING", "STARTED", "JUDGED"], str(r["hist"]))
            check(f"{tag} End & Restore Now is pressed exactly once and the run is over", r["ends"] == 1 and r["active"] == "off", f"{r['ends']} {r['active']}")
            check(f"{tag} the owner is told it was ended by the guard", r["result"].startswith("ENDED by the lease guard") and (cause != "off" or r["ans"].startswith("CHECKING")), f"{r['result']} {r['ans']}")
            if cause == "off":
                check(f"{tag} the Off is the owner's own act: nothing recorded, nothing paused", r["verdicts"] == 0 and r["paused"] == "off", f"{r['verdicts']} {r['paused']}")
            else:
                check(f"{tag} exactly one verdict (not clean) and the function paused", r["verdicts"] == 1 and r["v"] == "NOT_CLEAN" and r["paused"] == "on", f"{r['verdicts']} {r['v']} {r['paused']}")
        else:
            # round 11 (E-3): the start script has written FAILED TO START - no answer from the dongle ... outcome unconfirmed (about a minute after the press) BEFORE the lease comes on: the words prove nothing about WHO pressed, so
            # the mark is kept (STARTING, never given up) but the run is NOT marked STARTED and the guard presses no End (the plain cost: ECCO's own late start that the script could not confirm is left alone with a notice;
            # the dongle's own protections and the owner's End still stop it)
            check(f"{tag} (E-3) the start script's own result says that its press got no answer (outcome unconfirmed) before the lease comes on: the run is NOT marked STARTED, the booking stays STARTING (kept, never given up)", r["hist"] == ["STARTING"] and "no answer from the dongle" in r["w"].state("input_text.ecco_free_power_schedule_last_result"), f"{r['hist']} {r['w'].state('input_text.ecco_free_power_schedule_last_result')[:50]}")
            check(f"{tag} (E-3) no End is pressed although the Off or the hold stands: the run is left alone and is still going on", r["ends"] == 0 and r["active"] == "on" and r["verdicts"] == 0 and r["paused"] == "off", f"{r['ends']} {r['active']} {r['verdicts']} {r['paused']}")
            check(f"{tag} (E-3) the owner is told that ECCO cannot prove yet that it started the run, and that he can end it with End Free Power - Restore Now", "ecco_lease_guard_auto_unproven" in r["w"].notifications and "cannot prove yet" in r["w"].notifications["ecco_lease_guard_auto_unproven"]["message"] and "END FREE POWER - RESTORE NOW" in r["w"].notifications["ecco_lease_guard_auto_unproven"]["message"], str(list(r["w"].notifications)))
r = stall_case(60.0, None)
check("[stall 60 s, nothing wrong] the run is left alone (no End press) and judged CLEAN when it ends", r["ends"] == 0 and r["v"] == "CLEAN" and r["booking"].startswith("JUDGED;") and r["paused"] == "off", f"{r['ends']} {r['v']} {r['booking']} {r['paused']}")
r = stall_case(110.0, None)
r["w"].run_until(T.local("14:20"))
check("[stall 110 s, nothing wrong] (E-3) the run was never marked STARTED, no End is pressed, the booking is judged at its deadline (15 minutes after its booked end) and the run was a clean one", r["ends"] == 0 and "STARTED" not in status_path(r["w"]) and r["w"].state(BOOKING).startswith("JUDGED;") and r["w"].state(V) == "CLEAN" and r["w"].state(PAUSED) == "off", f"{r['ends']} {status_path(r['w'])} {r['w'].state(BOOKING)[:12]} {r['w'].state(V)} {r['w'].state(PAUSED)}")


# ===========================================================================================================================
print("[3] a start that was refused or cancelled closes the mark: an owner's own run is never taken for the arranger's (review finding FPD-13)")


def refused_case(kind, owner_at, tx=6.0, pkgs=None):
    """kind 'retry': a transient refusal (the dongle's clock is not valid) is retried, the owner taps Off 3 s after the press and starts his own run at `owner_at` seconds after the press; the dongle is fine again
    from 10 s. kind 'final': a refusal that needs the owner (an unreadable recovery marker) is final at once; the owner clears it at 4 s and starts his own run at `owner_at`."""
    w, ha, d = T.e2e_world(pkgs or ALL_PKGS)
    d.transaction_s = tx
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    w.run_until(D0 - 5.0)
    d.flags["ntp_bad" if kind == "retry" else "corrupt"] = True
    P0 = to_press(w, d)
    if kind == "retry":
        w.run_until(P0 + 3.0)
        off(ha, w)
        w.run_until(P0 + 9.0)
        d.flags["ntp_bad"] = False
    else:
        w.run_until(P0 + 4.0)
        d.flags["corrupt"] = False
    owner_start(w, d, P0 + owner_at)
    w.run_until(P0 + owner_at + 60.0)
    w.set(HOLD, "held")                              # a reason that WOULD end an arranger's run
    w.run_until(T.local("13:30"))
    return dict(w=w, ha=ha, d=d, ends=len(d.end_presses), booking=w.state(BOOKING), hist=status_path(w), lease=lease_on_t(w), starts=d.successes, result=w.state(RESULT), text=w.state(FP_LAST))


for owner_at in (10.0, 15.0, 25.0):
    r = refused_case("retry", owner_at)
    tag = f"[a refused press, Off at +3 s, the owner's own start at +{owner_at:g} s]"
    check(f"{tag} (setup) the owner's run really started, after the arranger's press had been refused", r["lease"] is not None and r["starts"] == 1 and r["hist"] == ["STARTING", "CANCELLED"] and r["lease"] > D0 + owner_at, f"{r['lease']} {r['starts']} {r['hist']} {r['text'][:60]}")
    check(f"{tag} the mark was closed as CANCELLED by the start script's own text, and the owner's run is NOT marked STARTED", "STARTED" not in r["hist"] and r["booking"].startswith("CANCELLED;"), f"{r['hist']} {r['booking']}")
    check(f"{tag} the guard presses nothing on the owner's run (the permission is off and a hold is set: both would end an arranger's run)", r["ends"] == 0, str(r["ends"]))
for owner_at in (5.0, 10.0):
    r = refused_case("final", owner_at)
    tag = f"[a final refusal at the gate, the owner's own start at +{owner_at:g} s]"
    check(f"{tag} (setup) the owner's run really started after the refusal", r["lease"] is not None and r["starts"] == 1 and r["lease"] > D0 + owner_at, f"{r['lease']} {r['starts']} {r['text'][:60]}")
    check(f"{tag} the mark went back to BOOKED on the script's own text (nothing written) and the owner's run is NOT marked STARTED", r["hist"] == ["STARTING", "BOOKED"] and r["booking"].startswith("BOOKED;"), f"{r['hist']} {r['booking']}")
    check(f"{tag} the guard presses nothing on the owner's run", r["ends"] == 0, str(r["ends"]))


# ===========================================================================================================================
print("[4] a Home Assistant restart in the middle of a start keeps the mark (review finding FPD-14)")


def restart_case(tx, cause, cause_at, offline=(6.0, 16.5), pkgs=None, restart_at=6.0, down_for=10.0, refresh_probe=True):
    w, ha, d = eworld(tx, pkgs=pkgs)
    P0 = to_press(w, d)
    d.set_offline(P0 + offline[0], P0 + offline[1])
    w.run_until(P0 + restart_at)
    ha2 = restart(w, ha, pkgs or [FPS, GATE, PERM, EVID, SESS, GUARD, MSG], down_for, refresh_probe)
    w.run_until(P0 + cause_at)
    ans = ""
    if cause == "off":
        ans = off(ha2, w)
    elif cause == "hold":
        w.set(HOLD, "held")
    w.run_until(T.local("14:10") if cause is None else T.local("13:30"))
    run(w, 200)
    return dict(w=w, ha=ha2, d=d, ans=ans, ends=len(d.end_presses), after=len(ends_after_lease(w, d)), active=w.state(ACTIVE), booking=w.state(BOOKING), hist=status_path(w), result=w.state(RESULT), verdicts=len(verdicts(ha2)), paused=w.state(PAUSED), v=w.state(V), perm=w.state("sensor.ecco_auto_permission_free_power"),
                P0=P0, first_end=(d.end_presses[0] if d.end_presses else None))


for tx, cause_at in ((40.0, 20.0), (40.0, 60.0), (6.0, 30.0)):
    r = restart_case(tx, "off", cause_at)
    tag = f"[restart 6 s after the press, tx {tx:g} s, Off at +{cause_at:g} s]"
    check(f"{tag} (setup) the restart really suspended the permission and the Off then read OFF", "STARTING" in r["hist"] and "STARTED" in r["hist"], str(r["hist"]))
    check(f"{tag} the mark survived the restart: STARTING, then STARTED (never BOOKED after the press), and the Off answered {'CHECKING (the run was not proven yet)' if (tx, cause_at) == (40.0, 20.0) else 'ENDING (the guard had marked it)'}", "BOOKED" not in r["hist"][1:] and r["ans"].startswith("CHECKING" if (tx, cause_at) == (40.0, 20.0) else "ENDING"), f"{r['hist']} {r['ans']}")
    check(f"{tag} End & Restore Now is pressed exactly once and the run is over", r["ends"] == 1 and r["active"] == "off", f"{r['ends']} {r['active']}")
    check(f"{tag} the Off is the owner's own act: nothing recorded, nothing paused, the booking closed", r["verdicts"] == 0 and r["paused"] == "off" and r["booking"].startswith("JUDGED;"), f"{r['verdicts']} {r['paused']} {r['booking']}")
r = restart_case(40.0, "hold", 70.0)
check("[restart 6 s after the press, tx 40 s, hold at +70 s] a hold set after the run was marked ends it once, with one verdict (not clean) and a pause", r["ends"] == 1 and r["active"] == "off" and r["verdicts"] == 1 and r["v"] == "NOT_CLEAN" and r["paused"] == "on", f"{r['ends']} {r['verdicts']} {r['v']} {r['paused']}")
r = restart_case(40.0, None, 0.0)
check("[restart 6 s after the press, nothing else] a restart ends nothing by itself: no End press although the permission reads SUSPENDED, the run ends at its own time, the booking is JUDGED", r["ends"] == 0 and r["perm"] == "SUSPENDED" and r["booking"].startswith("JUDGED;") and "STARTED" in r["hist"], f"{r['ends']} {r['perm']} {r['booking']} {r['hist']}")
# a harness that only fires the start triggers (the boot marker does not change): the restart note the guard leaves at the start does the same work
r = restart_case(40.0, None, 0.0, refresh_probe=False)
check("[start triggers fired 6 s after the press, boot marker unchanged, nothing else] a restart ends nothing by itself (the permission reads SUSPENDED, no End press), the run is marked and judged", r["ends"] == 0 and r["perm"] == "SUSPENDED" and r["booking"].startswith("JUDGED;") and "STARTED" in r["hist"], f"{r['ends']} {r['perm']} {r['booking']} {r['hist']}")
r = restart_case(40.0, "off", 20.0, refresh_probe=False)
check("[start triggers fired 6 s after the press, boot marker unchanged, Off at +20 s before the lease] the Off is acted on once the lease is verified", r["after"] == 1 and r["ans"].startswith("CHECKING") and r["active"] == "off", f"{r['after']} {r['ans']} {r['active']}")
r = restart_case(6.0, None, 0.0)
check("[restart 6 s after the press, tx 6 s: the lease comes on while Home Assistant is down and first reads on from unavailable] marked STARTED, left alone, judged", r["ends"] == 0 and r["booking"].startswith("JUDGED;") and "STARTED" in r["hist"], f"{r['ends']} {r['booking']} {r['hist']}")


# ===========================================================================================================================
print("[5] unit worlds: the proof table, who pressed, the Off answer")


def uworld(status="STARTING", origin="auto", fp_start=B, source="PRICE", t_after=1.0, guard=None, perm_pkg=None, msg=None):
    """A booked run at 10:30 (booking record, origin record, the schedule's own start), the start script running, the clock 1 s after the booked start."""
    pk = [perm_pkg or PERM, EVID, SESS_QUIET, guard or GUARD] + ([msg] if msg else [])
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
    """E-2 (round 11): the start script's own press: it writes the context id of its run into the helper right before the press, and the press carries that id."""
    cid = T.new_ctx_id("run")
    w.set(HELPER, cid)
    return {"user_id": None, "id": cid}


def pressed(w):
    """The start script's own press (matched context id), then one second."""
    saved = getattr(w, "state_ctx", None)
    w.state_ctx = dict(own_ctx(w))
    try:
        w.set(STARTBTN, S.local_str(w.t))
    finally:
        w.state_ctx = saved
    run(w, 1)


def owner_pressed(w):
    """A press of the start button that is NOT the start script's (the owner's own press, or another automation's): a fresh context id, the helper is not touched; then one second."""
    saved = getattr(w, "state_ctx", None)
    w.state_ctx = {"user_id": None, "id": T.new_ctx_id("owner")}
    try:
        w.set(STARTBTN, S.local_str(w.t))
    finally:
        w.state_ctx = saved
    run(w, 1)


# the proof table: the final result text of the start script, read when the script has finished
TABLE = [
    ("CANCELLED - scheduled Free Power cancelled before it started", "CANCELLED"),
    ("BLOCKED - requested 3000W above the effective grid charge limit 2000W", "CANCELLED"),
    ("FAILED TO START - REJECTED - RECOVERY BLOCKED: durable recovery marker exists (attempt 1; nothing written)", "BOOKED"),
    ("FAILED TO START - authorised window ends 11:30; not started (REJECTED - Modbus bus busy)", "BOOKED"),
    ("FAILED TO START - retries ended at 10:41: REJECTED - valid NTP time required for automatic end", "BOOKED"),
    ("FAILED TO START - retries ended at 10:41: ACTIVE; Free Power is active now, but this run did not confirm that it started it", "STARTING"),
    ("FAILED TO START - no answer from the dongle to attempt 1; outcome unconfirmed, not retried (last status: IDLE)", "STARTING"),
    ("FAILED TO START - STARTING - taking fresh inverter snapshot (start transaction began on attempt 1; not retried)", "STARTING"),
    ("STARTING - attempt 1 refused at the start gate (REJECTED - Modbus bus busy); nothing written; retrying until 10:41", "STARTING"),
    ("STARTED OK - 3000W for 60 min (attempt 1; ends by 11:30)", "STARTING"),
    ("", "STARTING"),
    ("unavailable", "STARTING"),
]
for text, want in TABLE:
    w, ha, d = uworld()
    pressed(w)
    w.set(FP_LAST, text)
    w.set(SCRIPT, "off")
    run(w, 5)
    check(f"proof table: the final text {text[:46]!r} leaves the mark {want}", w.state(BOOKING).split(";")[0] == want, w.state(BOOKING))
for label, edit in (("the operation flag reads on", lambda w: w.set(OPFLAG, "on")), ("the lease flag reads on", lambda w: w.set(ACTIVE, "on")), ("the lease flag cannot be read", lambda w: w.set(ACTIVE, "unavailable")),
                    ("the operation flag cannot be read", lambda w: w.set(OPFLAG, "unavailable"))):
    w, ha, d = uworld()
    pressed(w)
    w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
    edit(w)
    w.set(SCRIPT, "off")
    run(w, 5)
    check(f"proof table: even a refusal text proves nothing while {label}", w.state(BOOKING).startswith("STARTING;") or w.state(BOOKING).startswith("STARTED;"), w.state(BOOKING))
w, ha, d = uworld()
pressed(w)
w.set(FP_LAST, "")
w.set(SCRIPT, "off")
run(w, 600)
check("an unproven start stays STARTING however long it takes (no timer gives it up)", w.state(BOOKING).startswith("STARTING;"), w.state(BOOKING))
w, ha, d = uworld()
pressed(w)
ha_clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
ha_clear[0].fire({"id": "start", "platform": "homeassistant"})
run(w, 20)
check("a Home Assistant start leaves STARTING alone", w.state(BOOKING).startswith("STARTING;"), w.state(BOOKING))

# who pressed: the start script's own press, or an owner's
w, ha, d = uworld()
pressed(w)
w.set(SCRIPT, "off")
run(w, 20)
owner_pressed(w)                                   # an owner presses the start button after the script has finished
lease_on(w)
w.set(HOLD, "held")
run(w, 120)
check("a press made AFTER the start script finished is an owner's: the lease is not marked STARTED, nothing is pressed even with a hold", w.state(BOOKING).startswith("STARTING;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = uworld()
pressed(w)
w.set(SCRIPT, "off")
run(w, 20)
lease_on(w)
w.set(HOLD, "held")
run(w, 120)
check("the script's own press, the script finished long before the lease (a slow start): the lease IS marked STARTED and the hold ends the run once", w.state(BOOKING).startswith("STARTED;") and d.presses == 1, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = uworld(origin="owner")
pressed(w)
w.set(SCRIPT, "off")
run(w, 20)
lease_on(w)
w.set(HOLD, "held")
run(w, 120)
check("an owner's own booking (origin OWNER) is never taken for the arranger's, even while the mark says STARTING", w.state(BOOKING).startswith("STARTING;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")

w, ha, d = uworld()
w.set(STARTBTN, S.local_str(B - 3 * 3600))         # the start button's last press is from three hours earlier (and a restart has rewritten the script's last change)
run(w, 1)
w.set(SCRIPT, "off")
run(w, 20)
lease_on(w)
w.set(HOLD, "held")
run(w, 120)
check("a lease whose start button press was made three hours before the booked start is not the script's: not marked, nothing pressed", w.state(BOOKING).startswith("STARTING;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = uworld()
pressed(w)
w.set(SCRIPT, "off")
w.run_until(B + 3600 + 400)                        # the lease first reads on 400 s after the booked END: outside the booking's window
lease_on(w)
w.set(HOLD, "held")
run(w, 120)
check("a lease that turns on after the window of a STARTING booking is never marked (review finding FPD-17): nothing pressed", w.state(BOOKING).startswith("STARTING;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")
w, ha, d = uworld(origin="owner")                  # origin OWNER: the guard will not mark it, so the revert's own lease condition is what is tested
pressed(w)
w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
w.set(ACTIVE, "on")
w.set(SCRIPT, "off")
run(w, 20)
check("a refusal text with the lease flag on proves nothing: the mark stays STARTING", w.state(BOOKING).startswith("STARTING;"), w.state(BOOKING))

w, ha, d = uworld(status="BOOKED")                  # nothing was ever pressed for this booking: a lease that comes on from unavailable (a restart, a reconnect) is never taken for the arranger's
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
check("a BOOKED booking (no press seen) whose lease first reads on from unavailable is NOT marked: nothing pressed, even with a hold", w.state(BOOKING).startswith("BOOKED;") and d.presses == 0, f"{w.state(BOOKING)} {d.presses}")

# the Off answer
for label, edit, want in (
        ("the start script is still running", lambda w: None, "CHECKING"),
        ("the start script has finished, nothing is proven (flags read off)", lambda w: w.set(SCRIPT, "off"), "CHECKING"),
        ("the start was proven not to have begun (a refusal text)", lambda w: (w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)"), w.set(SCRIPT, "off")), "OK"),
        ("the start was stopped before anything began (CANCELLED)", lambda w: (w.set(FP_LAST, "CANCELLED - scheduled Free Power cancelled before it started"), w.set(SCRIPT, "off")), "OK")):
    w, ha, d = uworld()
    pressed(w)
    edit(w)
    run(w, 5)
    call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
    ans = w.state(PERM_RESULT)
    check(f"Off answer while the mark is STARTING ({label}): {want}", ans.startswith("CHECKING") if want == "CHECKING" else ans.startswith("OK - the Free Power permission is OFF"), ans)


# ===========================================================================================================================
print("[6] plain words: a run that never started (review finding FPD-15), and the owner's Off only excuses what it can have caused (review finding FPD-19)")
for name, setup_kind in (("refused at the gate and then a hold stops the retries", "hold"), ("refused for good at the gate", "final")):
    w, ha, d = T.e2e_world(ALL_PKGS)
    T.give_permission(ha, w)
    w.run_until(T.local("10:15"))
    run(w, 60)
    w.run_until(D0 - 5.0)
    d.flags["ntp_bad" if setup_kind == "hold" else "corrupt"] = True
    P0 = to_press(w, d)
    if setup_kind == "hold":
        w.run_until(P0 + 3.0)
        w.set(HOLD, "held")
    w.run_until(T.local("14:20"))
    told = [c[3]["message"] for c in sent(w)]
    if setup_kind == "hold":
        check(f"[{name}] nothing ever started; the booking is closed as CANCELLED: no verdict, nothing paused, no 'not clean' message", w.state(BOOKING).startswith("CANCELLED;") and d.successes == 0 and not verdicts(ha) and w.state(PAUSED) == "off" and not [m for m in told if "NOT clean" in m], f"{w.state(BOOKING)} {d.successes} {len(verdicts(ha))} {w.state(PAUSED)} {told[-2:]}")
    else:
        check(f"[{name}] nothing ever started; judged at its deadline: one verdict (not clean), paused, and the owner is told in plain words that it did not start and nothing was changed", d.successes == 0 and len(verdicts(ha)) == 1 and w.state(PAUSED) == "on" and any("did not start and nothing was changed" in m for m in told) and not [m for m in told if "settings not confirmed" in m], f"{d.successes} {len(verdicts(ha))} {w.state(PAUSED)} {[m[:90] for m in told[-2:]]}")


def verdict_world(status, off_at, lease_state="off"):
    """A booked run at 13:00 whose start failed; the owner's Off at `off_at` (seconds after 13:00:00) or never; the verdict at its deadline (13:00 + 60 min + 15 min). Unit world over the guard-free messages package."""
    w, ha = new_world([PERM, EVID, SESS_QUIET, MSG], start="2026-12-28 12:30:00")
    w.service_handlers[NOTIFY] = lambda e, data: None
    w.set("sensor.ecco_auto_boot_probe", "up")
    w.set(BUILD, BUILD_A)
    w.set("number.ecco_clock_dongle_dump_to_grid_max_grid_export", "3000.0")
    w.set("input_text.ecco_auto_owner_user_id", OWNER)
    w.set("input_text.ecco_auto_ev_free_power_level", "LEFT_ALONE")
    w.set("input_text.ecco_auto_ev_free_power_firmware", BUILD_A)
    w.set("input_number.ecco_auto_ev_free_power_power_w", "3000.0")
    for e in ("active", "snapshot_valid", "operation_in_progress"):
        w.set(f"binary_sensor.{P}free_power_{e}", "off")
    w.set("binary_sensor.ecco_recovery_latch", "off")
    w.set(STATUS, "IDLE")
    w.set(ACTIVE, lease_state)
    ha.start()
    run(w, 60)
    call(ha, w, "ecco_auto_perm_propose", user=OWNER, **T.PROPOSAL)
    call(ha, w, "ecco_auto_perm_give", user=OWNER, function="free_power")
    run(w, 90)
    w.set(BOOKING, f"{status};1;{int(D0)};{int(D0) + 3600};3000;60;PRICE")
    if off_at is not None:
        w.run_until(D0 + off_at)
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
    w.run_until(D0 + 3600 + 900 + 150)
    return w, ha


for status in ("BOOKED", "STARTING"):
    w, ha = verdict_world(status, 50 * 60)
    check(f"[a {status} booking that never started, the owner taps Off at 13:50, after the start attempt was over] NOT excused: one verdict (not clean) and a pause", len(verdicts(ha)) == 1 and w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on" and w.state(BOOKING).startswith("JUDGED;"), f"{len(verdicts(ha))} {w.state(V)} {w.state(PAUSED)} {w.state(BOOKING)}")
    w, ha = verdict_world(status, 5 * 60)
    check(f"[a {status} booking that never started, the owner taps Off at 13:05, while the start was being attempted] the Off cancelled the attempt: excused, nothing recorded, the booking closed", len(verdicts(ha)) == 0 and w.state(PAUSED) == "off" and w.state(BOOKING).startswith("JUDGED;"), f"{len(verdicts(ha))} {w.state(PAUSED)} {w.state(BOOKING)}")
    w, ha = verdict_world(status, None)
    check(f"[a {status} booking that never started, no Off at all] one verdict (not clean) and a pause", len(verdicts(ha)) == 1 and w.state(V) == "NOT_CLEAN" and w.state(PAUSED) == "on", f"{len(verdicts(ha))} {w.state(V)} {w.state(PAUSED)}")
w, ha = verdict_world("STARTED", 30 * 60, lease_state="on")
check("[a STARTED run whose end was never seen, the owner's Off at 13:30 while it was going on] excused (the guard ended it): nothing recorded", len(verdicts(ha)) == 0 and w.state(BOOKING).startswith("JUDGED;"), f"{len(verdicts(ha))} {w.state(BOOKING)}")
w, ha = verdict_world("STARTED", 70 * 60, lease_state="on")
check("[a STARTED run whose end was never seen, the owner's Off at 14:10, long after its booked end] NOT excused: one verdict (not clean)", len(verdicts(ha)) == 1 and w.state(V) == "NOT_CLEAN", f"{len(verdicts(ha))} {w.state(V)}")


# ===========================================================================================================================
print("[7] mutation")


def battery(guard=None, perm=None, msg=None) -> list[str]:
    """A compact set of cases: each family of this round, once, against a mutated package."""
    bad: list[str] = []
    gd, pm, ms = guard or GUARD, perm or PERM, msg or MSG
    pk = [FPS, GATE, pm, EVID, SESS, gd, ms]
    try:
        # FPD-11: an End tapped in the seconds of the start, then an Off
        w, ha, d = eworld(40.0, pkgs=pk)
        P0 = to_press(w, d)
        press_end_at(w, P0 + 1.0)
        w.run_until(P0 + 3.0)
        off(ha, w)
        w.run_until(T.local("13:30"))
        if len(ends_after_lease(w, d)) != 1:
            bad.append("FPD-11 an early End does not count")
        # FPD-11: an End for an earlier run
        w, ha, d = eworld(6.0, pkgs=pk)
        press_end_at(w, S.parse_local("2026-12-28 12:59:00"))
        P0 = to_press(w, d)
        w.run_until(T.local("13:10"))
        off(ha, w)
        w.run_until(T.local("13:30"))
        if len(ends_after_lease(w, d)) != 1:
            bad.append("FPD-11 an End before the start does not count")
        # FPD-12: a stall of 60 s, Off at +10 s (round 11, E-3: a longer stall makes the start script write that its press got no answer before the lease comes on, and the run is then left alone)
        w, ha, d = eworld(6.0, pkgs=pk)
        P0 = to_press(w, d)
        d.stalls.append((P0 + 0.2, P0 + 60.0))
        w.run_until(P0 + 10.0)
        off(ha, w)
        w.run_until(T.local("13:30"))
        if len(d.end_presses) != 1 or w.state(ACTIVE) != "off":
            bad.append("FPD-12 a stall does not lose the mark")
        # FPD-13: a refused press, Off, the owner's own run
        w, ha, d = T.e2e_world([FPS, GATE, pm, EVID, SESS, gd, ms])
        d.transaction_s = 6.0
        T.give_permission(ha, w)
        w.run_until(T.local("10:15"))
        run(w, 60)
        w.run_until(D0 - 5.0)
        d.flags["ntp_bad"] = True
        P0 = to_press(w, d)
        w.run_until(P0 + 3.0)
        off(ha, w)
        w.run_until(P0 + 9.0)
        d.flags["ntp_bad"] = False
        owner_start(w, d, P0 + 12.0)
        w.run_until(P0 + 72.0)
        w.set(HOLD, "held")
        w.run_until(T.local("13:30"))
        if d.end_presses or d.successes != 1:
            bad.append("FPD-13 an owner's own run after a refused press is ended")
        # FPD-13: a final refusal, the owner's own run 5 s later
        w, ha, d = T.e2e_world([FPS, GATE, pm, EVID, SESS, gd, ms])
        d.transaction_s = 6.0
        T.give_permission(ha, w)
        w.run_until(T.local("10:15"))
        run(w, 60)
        w.run_until(D0 - 5.0)
        d.flags["corrupt"] = True
        P0 = to_press(w, d)
        w.run_until(P0 + 4.0)
        d.flags["corrupt"] = False
        owner_start(w, d, P0 + 5.0)
        w.run_until(P0 + 65.0)
        w.set(HOLD, "held")
        w.run_until(T.local("13:30"))
        if d.end_presses or d.successes != 1 or w.state(BOOKING).split(";")[0] != "BOOKED":
            bad.append("FPD-13 an owner's own run after a final refusal is ended or the mark is not closed")
        # FPD-14: a restart in the middle of a start, an Off before the lease, an Off after it
        r = restart_case(40.0, "off", 20.0, pkgs=pk)
        if r["after"] != 1 or not r["ans"].startswith("CHECKING"):
            bad.append("FPD-14 an Off after a restart before the lease is lost")
        r = restart_case(40.0, "off", 60.0, pkgs=pk)
        if r["after"] != 1:
            bad.append("FPD-14 an Off after a restart after the lease is lost")
        r = restart_case(40.0, None, 0.0, pkgs=pk)
        if r["ends"] != 0 or "STARTED" not in r["hist"]:
            bad.append("FPD-14 a restart alone must end nothing and the run must be marked")
        r = restart_case(6.0, "hold", 30.0, pkgs=pk)
        if r["after"] != 1 or r["first_end"] is None or r["first_end"] > r["P0"] + 35.0:      # at the hold itself, not a minute later: the tick's retry (round 5, FPD-22) must not hide a missing edge mark
            bad.append("FPD-14 a lease from unavailable after a restart is not marked")
        r = restart_case(40.0, None, 0.0, pkgs=pk, refresh_probe=False)
        if r["ends"] != 0 or "STARTED" not in r["hist"]:
            bad.append("FPD-14 a restart (start triggers only) must end nothing by itself")
        # FPD-15: a refused start that a hold stops
        w, ha, d = T.e2e_world([FPS, GATE, pm, EVID, SESS, gd, ms])
        T.give_permission(ha, w)
        w.run_until(T.local("10:15"))
        run(w, 60)
        w.run_until(D0 - 5.0)
        d.flags["ntp_bad"] = True
        P0 = to_press(w, d)
        w.run_until(P0 + 3.0)
        w.set(HOLD, "held")
        w.run_until(T.local("13:30"))
        if not w.state(BOOKING).startswith("CANCELLED;") or verdicts(ha):
            bad.append("FPD-15 a refused start stopped by a hold is closed as CANCELLED")
        # unit: who pressed, the proof table, the Off answer
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        pressed(w)
        w.set(SCRIPT, "off")
        run(w, 20)
        owner_pressed(w)
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 120)
        if d.presses != 0:
            bad.append("an owner's press after the script finished is not the script's")
        # round 7 (SF2-R1): the guard now also notes such a press at the press itself, which hides this mutant in the case above; the lease edge is the second line of defence for a press
        # whose state change Home Assistant never saw (the last look of every automation is moved along: the simulator finds a state trigger by comparing it with the states)
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        pressed(w)
        w.set(SCRIPT, "off")
        run(w, 20)
        w.states[STARTBTN] = (S.local_str(w.t - 2.0), {})
        for a in ha.automations:
            a._last_states[STARTBTN] = w.states[STARTBTN]
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 120)
        if d.presses != 0 or not w.state(BOOKING).startswith("STARTING;"):
            bad.append("a press after the script finished, not seen by Home Assistant, is taken for the script's at the lease edge")
        w, ha, d = uworld(guard=gd, perm_pkg=pm, origin="owner")
        pressed(w)
        w.set(SCRIPT, "off")
        run(w, 20)
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 120)
        if d.presses != 0:
            bad.append("an owner's booking is not the arranger's while STARTING")
        w, ha, d = uworld(guard=gd, perm_pkg=pm, origin="owner")
        pressed(w)
        w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
        w.set(ACTIVE, "on")
        w.set(SCRIPT, "off")
        run(w, 20)
        if not w.state(BOOKING).startswith("STARTING;"):
            bad.append("a refusal text with the lease flag on proves nothing")
        w, ha, d = uworld(guard=gd, perm_pkg=pm, status="BOOKED")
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
            bad.append("a BOOKED booking's lease from unavailable is not marked")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        w.set(STARTBTN, S.local_str(B - 3 * 3600))
        run(w, 1)
        w.set(SCRIPT, "off")
        run(w, 20)
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 120)
        if d.presses != 0:
            bad.append("a press from another hour is not the script's")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        pressed(w)
        w.set(SCRIPT, "off")
        w.run_until(B + 3600 + 400)
        lease_on(w)
        w.set(HOLD, "held")
        run(w, 120)
        if d.presses != 0 or not w.state(BOOKING).startswith("STARTING;"):
            bad.append("a lease outside the window of a STARTING booking is not marked")
        for text, want in TABLE[:6] + TABLE[6:9]:
            w, ha, d = uworld(guard=gd, perm_pkg=pm)
            pressed(w)
            w.set(FP_LAST, text)
            w.set(SCRIPT, "off")
            run(w, 5)
            if w.state(BOOKING).split(";")[0] != want:
                bad.append(f"proof table {text[:30]}")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        pressed(w)
        w.set(FP_LAST, "FAILED TO START - REJECTED - x (attempt 1; nothing written)")
        w.set(OPFLAG, "on")
        w.set(SCRIPT, "off")
        run(w, 5)
        if not w.state(BOOKING).startswith("STARTING;"):
            bad.append("a refusal text with the operation flag on proves nothing")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        pressed(w)
        w.set(SCRIPT, "off")
        run(w, 5)
        call(ha, w, "ecco_auto_perm_off", user=None, function="free_power", settle=0.0)
        if not w.state(PERM_RESULT).startswith("CHECKING"):
            bad.append("Off while the mark is unproven answers CHECKING (never ENDING)")
        w, ha, d = uworld(guard=gd, perm_pkg=pm)
        pressed(w)
        ha_clear = [a for a in ha.automations if a.id == "ecco_lease_guard_auto_clear_pending"]
        ha_clear[0].fire({"id": "start", "platform": "homeassistant"})
        run(w, 20)
        if not w.state(BOOKING).startswith("STARTING;"):
            bad.append("a Home Assistant start keeps STARTING")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


def msg_battery(msg) -> list[str]:
    bad: list[str] = []
    try:
        w, ha = verdict_world_with("BOOKED", 50 * 60, msg)
        if len(verdicts(ha)) != 1:
            bad.append("FPD-19 a late Off excuses a failed start")
        w, ha = verdict_world_with("BOOKED", 5 * 60, msg)
        if len(verdicts(ha)) != 0:
            bad.append("FPD-19 an Off during the attempt still excuses")
        w, ha = verdict_world_with("STARTED", 70 * 60, msg, lease_state="on")
        if len(verdicts(ha)) != 1:
            bad.append("FPD-19 a late Off excuses a STARTED run")
        w, ha = verdict_world_with("BOOKED", None, msg)
        told = [c[3]["message"] for c in sent(w)]
        if not any("did not start and nothing was changed" in m for m in told):
            bad.append("FPD-15 plain sentence for a run that never started")
        w, ha = verdict_world_with("STARTING", None, msg)
        told = [c[3]["message"] for c in sent(w)]
        if not any("could not be confirmed" in m for m in told):
            bad.append("FPD-15 plain sentence for an unconfirmed start")
    except Exception as exc:
        bad.append(f"raised {type(exc).__name__}: {exc}"[:90])
    return bad


def verdict_world_with(status, off_at, msg, lease_state="off"):
    global MSG
    keep = MSG
    MSG = msg
    try:
        return verdict_world(status, off_at, lease_state)
    finally:
        MSG = keep


ctl = battery()
check("control: the unmutated packages pass the whole battery", ctl == [], str(ctl))
ctl = msg_battery(MSG)
check("control: the unmutated messages package passes its battery", ctl == [], str(ctl))

GM = [
    ("an End pressed before the run became STARTED counts (the old rule)", "            {{ pr is not none and st is not none and (pr | int(0)) >= (st | int(0)) }}", "            {{ pr is not none and st is not none and (pr | int(0)) >= b_start - 120 }}"),
    ("the End count compares nothing (any End press counts)", "            {{ pr is not none and st is not none and (pr | int(0)) >= (st | int(0)) }}", "            {{ pr is not none and st is not none }}"),
    ("the mark is given up on any final text (a guess)", "{{ b | length == 7 and b[0] == 'STARTING' and (stopped or refused)", "{{ b | length == 7 and b[0] == 'STARTING'"),
    ("a refusal text with nothing written is not a proof", "('nothing written' in r or r.startswith('FAILED TO START - authorised window')", "('banana' in r or r.startswith('FAILED TO START - authorised window')"),
    ("the unconfirmed 'no answer' text counts as a proof", "and ('nothing written' in r or r.startswith('FAILED TO START - authorised window')", "and ('nothing written' in r or 'unconfirmed' in r or r.startswith('FAILED TO START - authorised window')"),
    ("a stopped start is judged like a failed one (BOOKED instead of CANCELLED)", "{{ ('CANCELLED;' if stopped else 'BOOKED;') ~ (b[1:] | join(';')) }}", "{{ 'BOOKED;' ~ (b[1:] | join(';')) }}"),
    ("the revert ignores the dongle's flags", "             and is_state('binary_sensor.ecco_clock_dongle_free_power_operation_in_progress', 'off')\n             and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') }}\n      - action: input_text.set_value", "             }}\n      - action: input_text.set_value"),
    ("the revert never runs (the script finishing is not seen)", "        entity_id: script.ecco_free_power_start_scheduled\n        to: \"off\"\n        id: script_off", "        entity_id: script.ecco_free_power_start_scheduled\n        to: \"banana\"\n        id: script_off"),
    ("the revert ignores the lease flag", "             and is_state('binary_sensor.ecco_clock_dongle_free_power_operation_in_progress', 'off')\n             and is_state('binary_sensor.ecco_clock_dongle_free_power_active', 'off') }}\n      - action: input_text.set_value", "             and is_state('binary_sensor.ecco_clock_dongle_free_power_operation_in_progress', 'off') }}\n      - action: input_text.set_value"),
    ("the booking window is not tested for a STARTING booking", "          mark_now: \"{{ trigger.id == 'lease' and in_window and not foreign_seen and (proof_booked or proof_starting) }}\"", "          mark_now: \"{{ trigger.id == 'lease' and not foreign_seen and ((in_window and proof_booked) or proof_starting) }}\""),
    ("the lease is marked whoever pressed the start button", "          " + "press_ours: \"{{ b_start > 0 and press_ts >= b_start - 60 and press_ts <= b_start + 1000 and (script_on or press_ts <= script_off_ts + 1) and not o_owner and not press_after_off }}\"", "          press_ours: \"{{ true }}\""),
    ("an owner's booking (origin OWNER) is marked while STARTING", " and not o_owner and not press_after_off }}\"", " and not press_after_off }}\""),
    ("a press after the script finished counts as the script's (no time comparison)", "(script_on or press_ts <= script_off_ts + 1)", "(true)"),
    ("a press from another hour counts as the script's (the window of the press is not tested)", "press_ts >= b_start - 60 and press_ts <= b_start + 1000 and ", ""),
    ("a restart in the middle of a start judges every standing reason (skip_judge removed)", "          skip_judge: \"{{ mark_any and b_status == 'STARTING' and (press_ts <= boot_ts or restart_seen) }}\"", "          skip_judge: \"{{ false }}\""),
    ("a restart is only seen through the boot marker (the note is ignored)", "(press_ts <= boot_ts or restart_seen)", "(press_ts <= boot_ts)"),
    ("a restart in the middle of a start also skips the owner's explicit Off", "(perm == 'OFF' or (not skip_judge and perm in ['SUSPENDED', 'INVALID']))", "(not skip_judge and perm in ['OFF', 'SUSPENDED', 'INVALID'])"),
    ("a lease from unavailable is never marked", "             or (trigger.id == 'lease' and states('input_text.ecco_auto_booking_free_power').startswith('STARTING;')) }}", "             or (false and states('input_text.ecco_auto_booking_free_power').startswith('STARTING;')) }}"),
    ("a lease from unavailable is marked whatever the booking says", "             or (trigger.id == 'lease' and states('input_text.ecco_auto_booking_free_power').startswith('STARTING;')) }}", "             or (trigger.id == 'lease') }}"),
    ("a Home Assistant start gives up the mark (the old rule)", "  # THE PRESS MARK (review findings", "      - condition: template\n        value_template: \"{{ states('input_text.ecco_auto_booking_free_power').startswith('STARTING;') and trigger.id == 'start' }}\"\n      - action: input_text.set_value\n        target:\n          entity_id: input_text.ecco_auto_booking_free_power\n        data:\n          value: \"{{ 'BOOKED;' ~ (states('input_text.ecco_auto_booking_free_power').split(';')[1:] | join(';')) }}\"\n\n  # THE PRESS MARK (review findings"),
    ("the restart note is not written at a Home Assistant start", "                  value: \"{{ 'RESTART;' ~ ((states('input_text.ecco_auto_booking_free_power').split(';') + ['', '', ''])[2] | int(0)) }}\"", "                  value: \"\""),
    ("the restart note is wiped when the lease flag reads off after a restart (the old clearing)", "            {%- else -%}{{ rs if ((starting and trigger.id == 'lease_off' and rs.startswith('RESTART;')) or (held and rs == 'FOREIGN;' ~ (bk[2] | int(0)))) else '' }}{%- endif -%}", "            {%- else -%}{{ '' }}{%- endif -%}"),
]
for label, gk in T.mutants(GUARD_TEXT, GM):
    got = battery(guard=gk)
    check(f"guard mutant caught: {label}", bool(got), "the whole battery passed")
PM = [
    ("Off while the mark is STARTING answers a plain OK when the flags read off (the old answer)", "value_template: \"{{ states('input_text.ecco_auto_booking_free_power').startswith('STARTING;') }}\"", "value_template: \"{{ states('input_text.ecco_auto_booking_free_power').startswith('STARTING;') and not is_state('binary_sensor.ecco_clock_dongle_free_power_operation_in_progress', 'off') }}\""),
]
for label, pk in T.mutants(PERM_TEXT, PM):
    got = battery(perm=pk)
    check(f"permission mutant caught: {label}", bool(got), "the whole battery passed")
MM = [
    ("a run that never started keeps the old words (settings not confirmed put back)", "            {%- elif b_status == 'BOOKED' -%}it did not start and nothing was changed\n", ""),
    ("an unconfirmed start keeps the old words", "            {%- elif b_status == 'STARTING' -%}its start could not be confirmed, check the Charge Battery status on the card\n", ""),
    ("the owner's Off excuses at any time (the old rule)", "               and (trigger.id != 'deadline' or (off_ts > 0 and ((b_status == 'STARTED' and off_ts <= b_end + 120) or (b_status != 'STARTED' and off_ts <= b_start + 660)))) }}", "               }}"),
    ("the owner's Off excuses a never-started run for ever", "(b_status != 'STARTED' and off_ts <= b_start + 660)", "(b_status != 'STARTED')"),
    ("the owner's Off excuses a started run for ever", "(b_status == 'STARTED' and off_ts <= b_end + 120)", "(b_status == 'STARTED')"),
]
for label, mk in T.mutants(MSG_TEXT, MM):
    got = msg_battery(mk)
    check(f"messages mutant caught: {label}", bool(got), "the whole battery passed")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the proof-based identity of an automatic run:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the proof-based identity of an automatic run checks passed")
