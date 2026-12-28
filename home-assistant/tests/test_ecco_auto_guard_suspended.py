"""Offline suite: the lease guard ends an automatic Free Power run when the standing permission turns SUSPENDED or INVALID in the middle of the run (pull request 96 coverage gap G1).

The guard (home-assistant/packages/ecco_lease_guard_auto.yaml) is the only thing that ends an automatic run by itself. Its first stop reason is "the permission reads OFF, SUSPENDED or INVALID". Every
other suite only switches the permission OFF. In the house the permission also reads SUSPENDED when the proof is lowered, an automatic run was not clean (the paused flag), or the dongle software changed
(a flash), and INVALID when a limit is set to 0 or a field cannot be read. This suite makes each of those happen in the middle of a verified running lease and requires exactly one End press.

  [1] each cause alone     (a) the proof lowered to NONE with the real script, (b) the paused flag set by a not-clean run record, (c) the build identity changes, (d) the power limit set to 0:
                           the permission reads SUSPENDED or INVALID, the guard presses End & Restore Now exactly once, the result says ended by the lease guard (switched off or suspended),
                           the pending flag is clear, and nothing is pressed again in the next 10 minutes
  [2] the operation flag   with a start or restore still in progress nothing is pressed, the stop stays pending with the declined notice; the permission reads VALID again and the stop is still
                           carried out (a decided stop is never cancelled), once, at the first minute after the flag clears
  [3] controls             EXPIRED and USED_UP press nothing; an untouched run presses nothing
  [4] mutation             in-memory mutants of the guard (the SUSPENDED and INVALID reason removed, or one of them removed): the battery of [1] and [2] catches every one

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _pr96cov_support as K  # noqa: E402
from _pr96cov_support import (BUILD, BUILD_B, ENDBTN, ENDS_AT, OPFLAG, PEND, PERMS, RESULT, S, T, call, guard_world, lease_on, pkg, run, text)  # noqa: E402

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


GUARD_TEXT = text("ecco_lease_guard_auto.yaml")
GUARD = pkg("ecco_lease_guard_auto.yaml")


def lower_proof(w, ha):
    """An automation (no user) lowers the proof to NONE with the real script."""
    call(ha, w, "ecco_auto_ev_record_proof", user=None, function="free_power", level="NONE", power_w=0, confirm=False)


def pause_flag(w, ha):
    """A not clean automatic run is recorded with the real script: it sets the paused flag of the evidence record."""
    call(ha, w, "ecco_auto_ev_record_run", user=None, function="free_power", origin="AUTO", verdict="NOT_CLEAN", power_w=3000)


def new_build(w, ha):
    w.set(BUILD, BUILD_B)


def zero_limit(w, ha):
    w.set("input_number.ecco_auto_perm_free_power_power_w", "0.0")


CAUSES = [
    ("(a) the proof is lowered to NONE", lower_proof, {"SUSPENDED"}),
    ("(b) the paused flag turns on (a not clean automatic run)", pause_flag, {"SUSPENDED"}),
    ("(c) the dongle build identity changes (a flash)", new_build, {"SUSPENDED"}),
    ("(d) the permission power limit is set to 0", zero_limit, {"INVALID"}),
]


def battery(guard: dict, emit) -> None:
    """Every case against one guard package. emit(name, ok, detail): check for the real guard, a collector for a mutant."""
    for label, act, reads in CAUSES:
        w, ha, d = guard_world(guard)
        lease_on(w)
        emit(f"{label}: before the change the run is verified, the permission is VALID and nothing is pressed", d.presses == 0 and w.state(PERMS) == "VALID", f"{d.presses} {w.state(PERMS)}")
        act(w, ha)
        run(w, 45)
        emit(f"{label}: the permission reads {sorted(reads)[0]}", w.state(PERMS) in reads, w.state(PERMS))
        emit(f"{label}: End & Restore Now is pressed exactly once", d.presses == 1, f"{d.presses} {w.state(RESULT)}")
        res = w.state(RESULT)
        emit(f"{label}: the result says ended by the lease guard and names the permission (switched off or suspended)", res.startswith("ENDED by the lease guard") and ("switched off" in res or "suspended" in res), res)
        emit(f"{label}: the stop is no longer pending and the owner has the ended notice", w.state(PEND) == "off" and "ecco_lease_guard_auto_ended" in w.notifications, f"{w.state(PEND)} {list(w.notifications)}")
        run(w, 600)
        emit(f"{label}: no second press in the next 10 minutes", d.presses == 1, str(d.presses))

    # (e) the same with the operation flag still on: nothing is pressed, the stop waits, and a permission that reads VALID again does not cancel it
    w, ha, d = guard_world(guard)
    lease_on(w)
    w.set(OPFLAG, "on")
    run(w, 5)
    lower_proof(w, ha)
    run(w, 45)
    emit("(e) operation flag on: nothing is pressed, the stop is pending, the result says ENDING and the declined notice is up",
         d.presses == 0 and w.state(PEND) == "on" and w.state(RESULT).startswith("ENDING") and "ecco_lease_guard_auto_declined" in w.notifications, f"{d.presses} {w.state(PEND)} {w.state(RESULT)} {list(w.notifications)}")
    w.set("input_text.ecco_auto_ev_free_power_level", "LEFT_ALONE")
    run(w, 5)
    emit("(e) the permission reads VALID again (the proof was written back by hand)", w.state(PERMS) == "VALID", w.state(PERMS))
    run(w, 90)
    emit("(e) still nothing pressed while the operation flag is on, the stop stays pending", d.presses == 0 and w.state(PEND) == "on", f"{d.presses} {w.state(PEND)}")
    w.set(OPFLAG, "off")
    run(w, 61)
    emit("(e) the operation flag clears: one press at the next minute even though the permission is VALID again", d.presses == 1 and w.state(PEND) == "off" and w.state(RESULT).startswith("ENDED by the lease guard"), f"{d.presses} {w.state(PEND)} {w.state(RESULT)}")
    run(w, 600)
    emit("(e) and never a second time", d.presses == 1, str(d.presses))


print("[1] and [2] each cause alone, and the operation flag")
battery(GUARD, check)

print("[3] controls")
w, ha, d = guard_world()
lease_on(w)
run(w, 900)
check("control: an untouched verified run is left alone for 15 minutes", d.presses == 0 and w.state(PERMS) == "VALID", f"{d.presses} {w.state(PERMS)}")
w, ha, d = guard_world()
lease_on(w)
w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(w.t - 60))
run(w, 120)
check("control: the permission reads EXPIRED and the guard presses nothing (the run is judged by its start time)", w.state(PERMS) == "EXPIRED" and d.presses == 0, f"{w.state(PERMS)} {d.presses}")
w, ha, d = guard_world()
lease_on(w)
today = S.local_str(w.t)[:10]
w.set("input_text.ecco_auto_perm_free_power_last_day", today)
w.set("input_number.ecco_auto_perm_free_power_runs_today", "1.0")
run(w, 120)
check("control: the permission reads USED_UP and the guard presses nothing", w.state(PERMS) == "USED_UP" and d.presses == 0, f"{w.state(PERMS)} {d.presses}")
w, ha, d = guard_world()
lease_on(w)
call(ha, w, "ecco_auto_perm_off", user=None, function="free_power")
run(w, 45)
check("control: the owner's Off is still answered by one press (the reason that was tested before)", d.presses == 1 and w.state(PERMS) == "OFF", f"{d.presses} {w.state(PERMS)}")

print("[4] mutation")
CTRL_FAIL: list[str] = []
battery(GUARD, lambda n, ok, dtl="": ok or CTRL_FAIL.append(n))
check("control: the unmutated guard passes the whole battery", CTRL_FAIL == [], str(CTRL_FAIL))
OLD = "(not skip_judge and perm in ['SUSPENDED', 'INVALID'])"
MUTS = [
    ("the SUSPENDED and INVALID reason is never true", OLD, "(false)"),
    ("only SUSPENDED is a reason (INVALID dropped)", OLD, "(not skip_judge and perm in ['SUSPENDED'])"),
    ("only INVALID is a reason (SUSPENDED dropped)", OLD, "(not skip_judge and perm in ['INVALID'])"),
]
WANT = {
    MUTS[0][0]: ("(a)", "(b)", "(c)", "(d)", "(e)"),
    MUTS[1][0]: ("(d)",),
    MUTS[2][0]: ("(a)", "(b)", "(c)", "(e)"),
}
for label, mg in T.mutants(GUARD_TEXT, MUTS):
    got: list[str] = []
    battery(mg, lambda n, ok, dtl="": ok or got.append(n))
    check(f"guard mutant caught: {label}", bool(got), "the whole battery passed")
    hit = {n[:3] for n in got}
    check(f"guard mutant caught by the intended cases: {label}", hit == set(WANT[label]), f"{sorted(hit)}")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the guard suspended and invalid suite:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the guard suspended and invalid checks passed")
