"""Offline suite: a dongle link drop in which EVERY dongle entity goes unavailable together, build identity included (pull request 96 coverage gap G2).

Every older link-drop suite keeps sensor.<dongle>_ecco_build_identity readable during a drop. In the house all dongle entities go unavailable together. Read from the packages and then RUN here on the real
Free Power schedule, gate, permission, evidence, session, lease guard and message packages and the shared dongle model (the extra unavailable entity is scheduled in THIS file; no shared model is edited):
while the build identity cannot be read the evidence reads UNREADABLE and the standing permission reads SUSPENDED. What follows from that is NOT what the older link-drop suites report (they leave the run alone):

  [1] a 20 second drop at 13:20 in a good run          the guard ends the run (one End press when the link is back), the run is judged NOT CLEAN and automatic Free Power is PAUSED
  [2] a drop from 3 to 60 seconds after the start press  it depends on the ORDER in which the entities come back: the build identity back 0.5 s BEFORE the lease flag leaves the run alone (CLEAN);
                                                         0.5 s AFTER the lease flag the guard ends it at once (NOT CLEAN, paused). In the house the order is not under ECCO's control.
  [3] a drop one hour before a booked start              20 seconds: nothing lost. 90 seconds: the gate disarms the booking (CANCELLED), no run that day, no verdict, nothing paused

WHAT IS PINNED. The INVARIANTS hold in every case and are required: at most one End press, one arm, at most one start press, the permission never reads VALID while the build identity cannot be read, no
Resume is ever needed (only the owner's clearing of the pause, when the run was judged not clean). The OUTCOMES (an End and a pause after a short drop; a lost booking after a 90 second drop) are pinned as
TODAY'S BEHAVIOUR, named "TODAY" in each check, because the owner has not yet decided whether they are wanted. If the owner decides otherwise, change the pin together with the packages: a failing
"TODAY" check means the behaviour was changed on purpose or by accident, and must be looked at.

  [4] mutation  the guard without its SUSPENDED and INVALID reason (the G1 mutant): the outcomes of [1] and [2b] flip to no End press, CLEAN, not paused; the suite catches it

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _pr96cov_support as K  # noqa: E402
from _pr96cov_support import BUILD, BUILD_A, FP_ARMED, L, PERMS, S, T, pkg, run, set_rates, text  # noqa: E402

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


V = "input_text.ecco_auto_ev_free_power_last_verdict"
PAUSED = "input_boolean.ecco_auto_ev_free_power_paused"
NOTIFY = "notify.mobile_app_OWNER_PHONE"
GUARD_TEXT = text("ecco_lease_guard_auto.yaml")
GUARD = pkg("ecco_lease_guard_auto.yaml")
PERM_ON = "input_boolean.ecco_auto_perm_free_power_on"
RESUMED = "input_datetime.ecco_auto_perm_free_power_resumed_at"


def packages(guard):
    return [pkg("ecco_free_power_schedule.yaml"), pkg("ecco_schedule_gate.yaml"), pkg("ecco_auto_permission.yaml"), pkg("ecco_auto_evidence.yaml"), pkg("ecco_auto_sessions.yaml"), guard, pkg("ecco_auto_messages.yaml")]


def ew(guard):
    w, ha, d = T.e2e_world(packages(guard))
    T.give_permission(ha, w)
    w.run_until(L("10:15"))
    run(w, 60)
    return w, ha, d


def build_down(w, a, back_at):
    """The build identity goes unavailable with the rest of the dongle at `a` and is readable again at `back_at` (the shared model brings its own entities back at the end of the drop)."""
    w.at(a, lambda: T.kill(w, BUILD))
    w.at(back_at, lambda: w.set(BUILD, BUILD_A))


def armed_on_count(w):
    return len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"])


def facts(w, d, resumed0, samples):
    msgs = [c[3]["message"] for c in w.service_log if c[1] == NOTIFY]
    return dict(ends=len(d.end_presses), start_presses=len(d.press_log), starts=d.successes, armed=armed_on_count(w), verdict=w.state(V), paused=w.state(PAUSED), booking=w.state(K.BOOKING), perm=w.state(PERMS),
                active=w.state(K.ACTIVE), status=w.state(K.STATUS), perm_on=w.state(PERM_ON), resumed=w.state(RESUMED), resumed0=resumed0, samples=samples, msgs=msgs, result=w.state(K.RESULT))


def sampler(w, base, offsets, samples):
    for dt in offsets:
        w.at(base + dt, lambda dt=dt: samples.append((dt, w.state(PERMS), w.state(K.ACTIVE), w.state(K.FP_ARMED))))


def s1(guard):
    """A 20 second drop of every dongle entity at 13:20 in a good run."""
    w, ha, d = ew(guard)
    resumed0 = w.state(RESUMED)
    w.run_until(L("13:20"))
    a = w.t + 1.0
    b = a + 20.0
    d.set_offline(a, b)
    build_down(w, a, b + 0.5)
    samples: list = []
    sampler(w, a, (2.0, 10.0, 19.0), samples)
    w.run_until(L("14:20"))
    return facts(w, d, resumed0, samples), w


def to_press(w, d):
    w.run_until(S.parse_local("2026-12-28 12:59:30"))
    n = 0
    while not d.press_log:
        w.run_until(w.t + 0.05)
        n += 1
        if n > 4000:
            raise AssertionError("the start script never pressed the start button")
    return d.press_log[0]


def s2(guard, build_back_offset):
    """A drop from 3 s to 60 s after the start press; the build identity is back `build_back_offset` seconds after the end of the drop (the lease flag comes back at the end of the drop)."""
    w, ha, d = ew(guard)
    resumed0 = w.state(RESUMED)
    P0 = to_press(w, d)
    a, b = P0 + 3.0, P0 + 60.0
    d.set_offline(a, b)
    build_down(w, a, b + build_back_offset)
    samples: list = []
    sampler(w, P0, (10.0, 59.0), samples)
    w.run_until(L("14:20"))
    return facts(w, d, resumed0, samples), w


def s3(guard, drop_s):
    """A drop of `drop_s` seconds at 12:00, one hour before the booked 13:00 start."""
    w, ha, d = ew(guard)
    resumed0 = w.state(RESUMED)
    w.run_until(L("12:00"))
    a = w.t + 1.0
    b = a + drop_s
    d.set_offline(a, b)
    build_down(w, a, b + 0.5)
    samples: list = []
    sampler(w, a, (10.0, 19.0), samples)
    w.run_until(L("14:20"))
    return facts(w, d, resumed0, samples), w


def invariants(tag, f, emit, readable_during):
    emit(f"{tag}: INVARIANT at most one End press", f["ends"] <= 1, str(f["ends"]))
    emit(f"{tag}: INVARIANT exactly one arm in total, never a second one", f["armed"] == 1, str(f["armed"]))
    emit(f"{tag}: INVARIANT at most one start press and one start", f["start_presses"] <= 1 and f["starts"] <= 1, f"{f['start_presses']} {f['starts']}")
    emit(f"{tag}: INVARIANT the permission never reads VALID while the build identity cannot be read", all(p not in ("VALID", "USED_UP") for (_dt, p, _a, _arm) in f["samples"] if _dt in readable_during), str(f["samples"]))
    emit(f"{tag}: INVARIANT no Resume was needed (the permission is still on and its resumed time is unchanged)", f["perm_on"] == "on" and f["resumed"] == f["resumed0"], f"{f['perm_on']} {f['resumed']} {f['resumed0']}")
    emit(f"{tag}: INVARIANT the permission reads VALID or USED_UP afterwards, unless the pause explains it", f["perm"] in ("VALID", "USED_UP") or (f["paused"] == "on" and f["perm"] == "SUSPENDED"), f"{f['perm']} {f['paused']}")


def all_cases(guard, emit, which=None):
    def on(n):
        return which is None or n in which
    if on("1"):
        f, w = s1(guard)
        invariants("1 (20 s drop at 13:20)", f, emit, readable_during=(2.0, 10.0, 19.0))
        emit("1: the permission read SUSPENDED during the drop (the evidence could not be read)", [p for (dt, p, _a, _b) in f["samples"]] == ["SUSPENDED"] * 3, str(f["samples"]))
        emit("1: TODAY the run is ended by the guard after a 20 second drop: ONE End press and the dongle restored", f["ends"] == 1 and f["active"] == "off" and f["status"].startswith("RESTORED OK") and f["result"].startswith("ENDED by the lease guard"), f"{f['ends']} {f['active']} {f['status']} {f['result']}")
        emit("1: TODAY that early end is judged NOT_CLEAN, automatic Free Power is PAUSED and the owner is told it was not clean", f["verdict"] == "NOT_CLEAN" and f["paused"] == "on" and any("NOT clean" in m for m in f["msgs"]), f"{f['verdict']} {f['paused']} {[m[:40] for m in f['msgs']]}")
    if on("2"):
        f, w = s2(guard, -0.5)
        invariants("2a (build identity back 0.5 s BEFORE the lease flag)", f, emit, readable_during=(10.0,))
        emit("2a: TODAY the run is left alone (no End press), runs to its end and is judged CLEAN, nothing paused", f["ends"] == 0 and f["verdict"] == "CLEAN" and f["paused"] == "off" and f["booking"].startswith("JUDGED;") and f["status"].startswith("RESTORED OK"), f"{f['ends']} {f['verdict']} {f['paused']} {f['booking']} {f['status']}")
        f, w = s2(guard, 0.5)
        invariants("2b (build identity back 0.5 s AFTER the lease flag)", f, emit, readable_during=(10.0,))
        emit("2b: TODAY the guard ends the run at once: ONE End press, NOT_CLEAN, automatic Free Power PAUSED (the same drop as 2a with another order of coming back)", f["ends"] == 1 and f["verdict"] == "NOT_CLEAN" and f["paused"] == "on" and f["booking"].startswith("JUDGED;"), f"{f['ends']} {f['verdict']} {f['paused']} {f['booking']}")
    if on("3"):
        f, w = s3(guard, 20.0)
        invariants("3a (20 s drop one hour before the start)", f, emit, readable_during=(10.0, 19.0))
        emit("3a: TODAY nothing is lost: the booking stays armed, the run starts at 13:00 and is judged CLEAN", f["start_presses"] == 1 and f["starts"] == 1 and f["verdict"] == "CLEAN" and f["ends"] == 0 and f["paused"] == "off", f"{f['start_presses']} {f['verdict']} {f['ends']} {f['paused']}")
        f, w = s3(guard, 90.0)
        invariants("3b (90 s drop one hour before the start)", f, emit, readable_during=(10.0, 19.0))
        emit("3b: TODAY the gate disarms the booking (CANCELLED), no run that day, no verdict, nothing paused, no End press", f["booking"].startswith("CANCELLED;") and f["start_presses"] == 0 and f["verdict"] in ("unknown", "") and f["paused"] == "off" and f["ends"] == 0 and w.state(FP_ARMED) == "off", f"{f['booking']} {f['start_presses']} {f['verdict']} {f['paused']} {f['ends']}")
        emit("3b: the permission is usable again afterwards (no pause, no Resume), but nothing re-books that day (the day was counted)", f["perm"] in ("VALID", "USED_UP") and f["armed"] == 1, f"{f['perm']} {f['armed']}")


print("[1] to [3] the real packages, every dongle entity unavailable together")
all_cases(GUARD, check)

print("[4] mutation: the guard without its SUSPENDED and INVALID reason")
CTRL: list[str] = []
all_cases(GUARD, lambda n, ok, dtl="": ok or CTRL.append(n), which={"1", "2"})
check("control: the unmutated guard passes the cases", CTRL == [], str(CTRL[:4]))
OLD = "(not skip_judge and perm in ['SUSPENDED', 'INVALID'])"
for label, mg in T.mutants(GUARD_TEXT, [("the SUSPENDED and INVALID reason is never true", OLD, "(false)")]):
    got: list[str] = []
    all_cases(mg, lambda n, ok, dtl="": ok or got.append(n), which={"1", "2"})
    flipped = {n.split(":")[0] for n in got if "TODAY" in n}
    check(f"guard mutant caught: {label}", bool(got), "every case passed")
    check("the mutant flips exactly the outcomes of 1 and 2b (not 2a, which already ends with no End press)", flipped == {"1", "2b"}, str(sorted(flipped)))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the all-entities link drop suite:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the all-entities link drop checks passed")
