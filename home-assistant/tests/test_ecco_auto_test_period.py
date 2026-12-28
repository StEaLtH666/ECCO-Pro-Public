"""Offline suite: the owner's one-use TEST PERIOD of the automatic Free Power path (pull request 96 coverage gap G3).

The test period is the route the owner will use first on a supervised day: no free price is needed, it charges at day rate, and ECCO does everything else itself. The older suites cover the price branch
and only a few edges of the test branch. This suite proves the rest, on the real permission, evidence, session and (for the last part) schedule, gate, guard and message packages:

  [A] booking     the owner declares 14:30 for 10 minutes at a PAID price: readiness is READY, the arranger arms ONE booking with the fields 14:30, 10 minutes, 3000 W, origin AUTO, a booking record
                  that ends with TEST, a result that says it was the owner test period, and the one-use flag is switched off
  [B] one use     the declaration is used up by that booking: after a cancel the arranger books nothing more (also with 2 runs a day allowed); a new declaration is needed
  [C] limits      no plan when the period lies outside the allowed hours or ends after them, inside the lead time, on a day already used, with the battery nearly full, with the minutes helper at 4 or 20,
                  or when it does not start before the permission ends; the run is SHORTENED, never lengthened, by the battery room, the energy left today and the end of the permission; the edges are exact
  [D] declare     the script refuses 4 minutes, a permission that is OFF, SUSPENDED or USED_UP, and a permission longer than 24 hours (not a same-day one); each refusal changes nothing
  [E] end to end  the real schedule, gate, guard and message packages: one press at the declared time, no End press at a paid price, RESTORED OK, verdict CLEAN, one arm in total
  [F] mutation    in-memory mutants of the session package (seven, each alone) are each caught by the cases above

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _pr96cov_support as K  # noqa: E402
from _pr96cov_support import (BOOKING, FP_ARMED, FP_DUR, FP_POW, FP_START, L, ORIGIN_T, OWNER, PERMS, PLAN, READY, RESULT, S, T, call, pkg, run, set_rates, text, world)  # noqa: E402

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


SESS_TEXT = text("ecco_auto_sessions.yaml")
SESS = pkg("ecco_auto_sessions.yaml")
TEST_SET = "input_boolean.ecco_auto_test_set"
TODAY = "2026-12-28"
TOMORROW = "2026-12-29"


def base(sess: dict, **kw):
    """The world of the real permission, evidence and session packages (the arranger's own timer left out: a test calls the script), prices all paid (the only free half-hours are long past)."""
    w, ha = world([pkg("ecco_auto_permission.yaml"), pkg("ecco_auto_evidence.yaml"), K.sessions_quiet(sess)], **kw)
    set_rates(w, "05:00", "06:00")
    run(w, 5)
    return w, ha


def declare(ha, w, hhmm="14:30", minutes=10, day=TODAY, user=OWNER, confirm=True, settle=30):
    call(ha, w, "ecco_auto_declare_test", user=user, start=f"{day} {hhmm}:00", minutes=minutes, confirm=confirm, settle=settle)


def plan_of(w):
    p = w.state(PLAN).split(";")
    if len(p) == 5 and p[0] == "PLAN":
        return {"start": int(p[1]), "minutes": int(p[2]), "source": p[3], "power": int(p[4])}
    return None


def arrange(ha, w, settle=60):
    return call(ha, w, "ecco_auto_arrange_free_power", user=None, settle=settle)


def armed_on_count(w):
    return len([h for h in w.history if h[1] == FP_ARMED and h[2] == "on"])


# ---------------------------------------------------------------------------------------------------------------------------------------------
# the cases: each takes a session package and reports (name, ok, detail) through emit
# ---------------------------------------------------------------------------------------------------------------------------------------------
def case_A(sess, emit):
    w, ha = base(sess)
    emit("A: with no free price and nothing declared the plan is NO_WINDOW", w.state(PLAN) == "NO_WINDOW", w.state(PLAN))
    declare(ha, w)
    ts = int(L("14:30"))
    emit("A: declared: the plan is the test period (14:30, 10 minutes, 3000 W) and readiness is READY at a paid price", plan_of(w) == {"start": ts, "minutes": 10, "source": "TEST", "power": 3000} and w.state(READY) == "READY", f"{w.state(PLAN)} {w.state(READY)}")
    emit("A: the one-use flag is on before the booking", w.state(TEST_SET) == "on", w.state(TEST_SET))
    arrange(ha, w)
    emit("A: ONE arm, the Free Power schedule fields are 14:30, 10 minutes, 3000 W", armed_on_count(w) == 1 and w.state(FP_ARMED) == "on" and S.parse_local(w.state(FP_START)) == L("14:30") and float(w.state(FP_DUR)) == 10 and float(w.state(FP_POW)) == 3000, f"{armed_on_count(w)} {w.state(FP_START)} {w.state(FP_DUR)} {w.state(FP_POW)}")
    emit("A: the origin record says AUTO with the same start, power and minutes", w.state(ORIGIN_T) == f"AUTO;1;{ts};3000;10;0", w.state(ORIGIN_T))
    emit("A: the booking record ends with TEST", w.state(BOOKING) == f"BOOKED;1;{ts};{ts + 600};3000;10;TEST", w.state(BOOKING))
    emit("A: the result says it is the owner test period and that ECCO armed it", w.state(RESULT).startswith("BOOKED - Free Power 3000 W for 10 min at 2026-12-28 14:30") and "the owner test period" in w.state(RESULT) and "armed by ECCO" in w.state(RESULT), w.state(RESULT))
    emit("A: the one-use flag is switched off by the booking", w.state(TEST_SET) == "off", w.state(TEST_SET))
    emit("A: the day was counted before the booking (one run, 500 Wh) and the permission now reads USED_UP", w.state("input_number.ecco_auto_perm_free_power_runs_today") == "1.0" and w.state(PERMS) == "USED_UP", f"{w.state('input_number.ecco_auto_perm_free_power_runs_today')} {w.state(PERMS)}")


def case_B(sess, emit):
    w, ha = base(sess, perm_kw={"runs_per_day": 2})
    declare(ha, w)
    arrange(ha, w)
    emit("B: (2 runs a day) the first run is booked from the test period", armed_on_count(w) == 1 and w.state(BOOKING).endswith(";TEST"), f"{armed_on_count(w)} {w.state(BOOKING)}")
    w.set(FP_ARMED, "off")
    run(w, 60)
    emit("B: the owner cancels it: the booking reads CANCELLED and the permission still has a run left", w.state(BOOKING).startswith("CANCELLED;") and w.state(PERMS) == "VALID", f"{w.state(BOOKING)} {w.state(PERMS)}")
    emit("B: no plan is left (the declaration was used up)", plan_of(w) is None and w.state(PLAN) == "NO_WINDOW", w.state(PLAN))
    arrange(ha, w)
    emit("B: the arranger books nothing more: no second arm and the refusal names the missing plan", armed_on_count(w) == 1 and w.state(RESULT).startswith("NO BOOKING - NO_PLAN_NO_WINDOW"), f"{armed_on_count(w)} {w.state(RESULT)}")
    declare(ha, w, "15:30", 10)
    emit("B: a NEW declaration is a plan again (the second of the two runs)", plan_of(w) is not None and plan_of(w)["source"] == "TEST" and plan_of(w)["start"] == int(L("15:30")), w.state(PLAN))
    arrange(ha, w)
    emit("B: and is booked once", armed_on_count(w) == 2 and w.state(BOOKING).endswith(";TEST") and f";{int(L('15:30'))};" in w.state(BOOKING), f"{armed_on_count(w)} {w.state(BOOKING)}")
    emit("B: two runs used the day: the permission reads USED_UP", w.state(PERMS) == "USED_UP", w.state(PERMS))


def plan_case(sess, emit, label, setup, expect, hhmm="14:30", minutes=10, day=TODAY):
    """One planning case in a fresh world: declare, apply `setup`, read the plan. expect = None (no test plan) or the expected run minutes."""
    w, ha = base(sess)
    declare(ha, w, hhmm, minutes, day)
    setup(w, ha)
    run(w, 5)
    p = plan_of(w)
    if expect is None:
        emit(f"C: {label}: no test plan", p is None or p["source"] != "TEST", w.state(PLAN))
        emit(f"C: {label}: the reading is a plain refusal word", w.state(PLAN) in ("NO_WINDOW", "NO_ENERGY_LEFT"), w.state(PLAN))
    else:
        emit(f"C: {label}: the test plan runs {expect} minutes", p is not None and p["source"] == "TEST" and p["minutes"] == expect, w.state(PLAN))
    return w, ha


def nothing(w, ha):
    pass


def case_C(sess, emit):
    plan_case(sess, emit, "control (14:30 for 10 minutes, nothing changed)", nothing, 10)
    plan_case(sess, emit, "the period starts after the allowed hours (18:00)", nothing, None, hhmm="18:00")
    plan_case(sess, emit, "the period ends after the allowed hours (16:55 for 10 minutes, ends 17:05)", nothing, None, hhmm="16:55")
    plan_case(sess, emit, "edge: it ends exactly at the end of the allowed hours (16:50 for 10 minutes)", nothing, 10, hhmm="16:50")
    plan_case(sess, emit, "the period starts before the allowed hours (tomorrow 08:55)", nothing, None, hhmm="08:55", day=TOMORROW)
    plan_case(sess, emit, "edge: it starts exactly at the start of the allowed hours (tomorrow 09:00)", nothing, 10, hhmm="09:00", day=TOMORROW)
    plan_case(sess, emit, "the period lies inside the 60 minute lead time (11:00, now about 10:05)", nothing, None, hhmm="11:00")
    plan_case(sess, emit, "edge: just after the lead time (11:10)", nothing, 10, hhmm="11:10")

    def used(w, ha):
        w.set("input_text.ecco_auto_perm_free_power_last_day", TODAY)
        w.set("input_number.ecco_auto_perm_free_power_runs_today", "1.0")
    plan_case(sess, emit, "the day is already used (one run counted, one allowed)", used, None)

    def full(w, ha):
        w.set("sensor.ecco_battery_soc", "96.0")
    plan_case(sess, emit, "the battery is at 96 percent (no room for the run and 5 points)", full, None)

    def nearly(w, ha):
        w.set("sensor.ecco_battery_soc", "94.0")
    plan_case(sess, emit, "SHORTENED: the battery is at 94 percent, room for 6 minutes of 3000 W", nearly, 6)

    def m4(w, ha):
        w.set("input_number.ecco_auto_test_minutes", "4.0")
    plan_case(sess, emit, "the minutes helper reads 4", m4, None)

    def m20(w, ha):
        w.set("input_number.ecco_auto_test_minutes", "20.0")
    plan_case(sess, emit, "the minutes helper reads 20", m20, None)

    def ends(w, ha):
        w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(L("14:00")))
    plan_case(sess, emit, "the permission ends at 14:00, before the period starts", ends, None)

    def short_energy(w, ha):
        w.set("input_text.ecco_auto_perm_free_power_last_day", TODAY)
        w.set("input_number.ecco_auto_perm_free_power_energy_today_wh", "2600.0")
    plan_case(sess, emit, "SHORTENED: 400 Wh left today (8 minutes at 3000 W)", short_energy, 8)

    def short_perm(w, ha):
        w.set("input_datetime.ecco_auto_perm_free_power_until", S.local_str(L("14:36")))
    plan_case(sess, emit, "SHORTENED: the permission ends 6 minutes into the period", short_perm, 6)

    def lengthen(w, ha):
        w.set("input_number.ecco_auto_test_minutes", "15.0")
    plan_case(sess, emit, "never longer: a 15 minute period under a 60 minute permission stays 15", lengthen, 15)


def case_D(sess, emit):
    def refused(label, want, setup=None, **kw):
        w, ha = base(sess, **kw.pop("world_kw", {}))
        if setup:
            setup(w, ha)
        declare(ha, w, **kw)
        emit(f"D: {label}: REFUSED {want}, nothing set", w.state(RESULT).startswith(f"REFUSED {want} - no test period was set") and w.state(TEST_SET) == "off" and w.state("input_number.ecco_auto_test_minutes") in ("0.0", "unknown", "0"), f"{w.state(RESULT)} {w.state(TEST_SET)}")
    refused("4 minutes", "MINUTES_INVALID", minutes=4)
    refused("0 minutes", "MINUTES_INVALID", minutes=0)
    refused("16 minutes", "MINUTES_INVALID", minutes=16)
    refused("the permission is OFF", "PERMISSION_NOT_VALID", setup=lambda w, ha: call(ha, w, "ecco_auto_perm_off", user=None, function="free_power"))
    refused("the permission is SUSPENDED (the proof was lowered)", "PERMISSION_NOT_VALID", setup=lambda w, ha: call(ha, w, "ecco_auto_ev_record_proof", user=None, function="free_power", level="NONE", power_w=0, confirm=False))

    def used_up(w, ha):
        w.set("input_text.ecco_auto_perm_free_power_last_day", TODAY)
        w.set("input_number.ecco_auto_perm_free_power_runs_today", "1.0")
    refused("the permission is USED_UP", "PERMISSION_NOT_VALID", setup=used_up)
    refused("a 48 hour permission is not a same-day one", "PERMISSION_NOT_SAME_DAY", world_kw={"perm_kw": {"valid_hours": 48}})
    w, ha = base(sess)
    declare(ha, w, minutes=5)
    emit("D: edge: 5 minutes is accepted and set", w.state(RESULT).startswith("OK - one test period is set") and w.state(TEST_SET) == "on" and float(w.state("input_number.ecco_auto_test_minutes")) == 5, f"{w.state(RESULT)} {w.state(TEST_SET)}")
    w, ha = base(sess)
    declare(ha, w, minutes=15)
    emit("D: edge: 15 minutes is accepted and set", w.state(RESULT).startswith("OK - one test period is set") and w.state(TEST_SET) == "on", f"{w.state(RESULT)} {w.state(TEST_SET)}")


CASES = {"A": case_A, "B": case_B, "C": case_C, "D": case_D}


def run_cases(sess, emit, which=None):
    for key, fn in CASES.items():
        if which is None or key in which:
            fn(sess, emit)


print("[A] booking, [B] one use, [C] limits, [D] declare")
for key in ("A", "B", "C", "D"):
    CASES[key](SESS, check)

# ---------------------------------------------------------------------------------------------------------------------------------------------
print("[E] end to end: real schedule, gate, guard and messages, one press at the declared time at a paid price")
FPS = pkg("ecco_free_power_schedule.yaml")
GATE = pkg("ecco_schedule_gate.yaml")
MSG = pkg("ecco_auto_messages.yaml")
V = "input_text.ecco_auto_ev_free_power_last_verdict"
w, ha, d = T.e2e_world([FPS, GATE, pkg("ecco_auto_permission.yaml"), pkg("ecco_auto_evidence.yaml"), SESS, pkg("ecco_lease_guard_auto.yaml"), MSG], free=None)
set_rates(w, "05:00", "06:00")
T.give_permission(ha, w)
declare(ha, w, "14:30", 10)
check("e2e (setup): the test period is the plan", plan_of(w) is not None and plan_of(w)["source"] == "TEST", w.state(PLAN))
w.run_until(L("10:20"))
run(w, 60)
check("e2e: the arranger booked it by itself (armed, AUTO origin, the real validator wrote ARMED, the booking ends with TEST)", w.state(FP_ARMED) == "on" and w.state(ORIGIN_T).startswith("AUTO;") and w.state(K.FP_LAST).startswith("ARMED") and w.state(BOOKING).endswith(";TEST"), f"{w.state(FP_ARMED)} {w.state(ORIGIN_T)} {w.state(K.FP_LAST)} {w.state(BOOKING)}")
check("e2e: the real gate reads CLEAR at a paid price and the flag is used up", w.state("sensor.ecco_schedule_gate_free_power") == "CLEAR" and w.state(TEST_SET) == "off", f"{w.state('sensor.ecco_schedule_gate_free_power')} {w.state(TEST_SET)}")
w.run_until(L("14:00"))
check("e2e: nothing starts before the declared time and the booking stays armed", not d.presses and w.state(K.ACTIVE) == "off" and w.state(FP_ARMED) == "on", f"{d.presses} {w.state(K.ACTIVE)} {w.state(FP_ARMED)}")
w.run_until(L("14:32"))
run(w, 30)
check("e2e: at 14:30 the real start script pressed once and the dongle's gate accepted ONE start", len(d.presses) == 1 and d.presses[-1][1] == "PASSED" and w.state(K.ACTIVE) == "on", f"{d.presses} {w.state(K.ACTIVE)} {w.state(K.FP_LAST)}")
w.run_until(L("14:38"))
check("e2e: mid-run at the paid price the guard presses nothing (a test period is not judged by the price)", not d.end_presses and w.state(K.ACTIVE) == "on", f"{d.end_presses} {w.state(K.ACTIVE)}")
w.run_until(L("14:50"))
run(w, 120)
check("e2e: the run ended on its own timer, RESTORED OK, and the End button was never pressed", w.state(K.ACTIVE) == "off" and w.state(K.STATUS).startswith("RESTORED OK") and not d.end_presses, f"{w.state(K.ACTIVE)} {w.state(K.STATUS)} {d.end_presses}")
check("e2e: the verdict is CLEAN, the clean day is counted and the booking is JUDGED", w.state(V) == "CLEAN" and w.state("input_number.ecco_auto_ev_free_power_clean_days") == "1.0" and w.state(BOOKING).startswith("JUDGED;"), f"{w.state(V)} {w.state('input_number.ecco_auto_ev_free_power_clean_days')} {w.state(BOOKING)}")
check("e2e: one arm in total, the day is used and nothing else was booked", armed_on_count(w) == 1 and w.state(PERMS) == "USED_UP", f"{armed_on_count(w)} {w.state(PERMS)}")
check("e2e: the owner's draft values are back on the card", w.state(FP_DUR) == "45.0" and w.state(FP_POW) == "2500.0", f"{w.state(FP_DUR)} {w.state(FP_POW)}")

# ---------------------------------------------------------------------------------------------------------------------------------------------
print("[F] mutation: seven mutants of the session package, each alone")
CTRL: list[str] = []
run_cases(SESS, lambda n, ok, dtl="": ok or CTRL.append(n))
check("control: the unmutated package passes every case", CTRL == [], str(CTRL[:5]))
MUTS = [
    ("m1 the allowed hours are not applied to a test period", "{%- elif inside and run_min >= 5 -%}", "{%- elif run_min >= 5 -%}", ("C",)),
    ("m2 the one-use flag is never cleared (the condition is never true)", "value_template: \"{{ source == 'TEST' }}\"", "value_template: \"{{ false }}\"", ("A", "B")),
    ("m3 the run is not shortened by room, energy or the end of the permission", "{%- set run_min = [tm, mmax, room_min, en_min_t, until_min_t] | min -%}", "{%- set run_min = [tm, mmax] | min -%}", ("C",)),
    ("m4 the lead time is not applied", "{%- if test_ok and ts >= earliest and ts <= nowt + 172800 and tm >= 5 and tm <= 15 and ts < until -%}", "{%- if test_ok and ts <= nowt + 172800 and tm >= 5 and tm <= 15 and ts < until -%}", ("C",)),
    ("m5 the runs of the day are not counted", "{%- if not (dt in [today, tomorrow] and rt < rpd and en_min_t > 0) -%}", "{%- if not (dt in [today, tomorrow] and en_min_t > 0) -%}", ("C",)),
    ("m6 the declare script accepts less than 5 minutes", "{%- elif not (mins >= 5 and mins <= 15) -%}MINUTES_INVALID", "{%- elif not (mins <= 15) -%}MINUTES_INVALID", ("D",)),
    ("m7 the declare script accepts a permission longer than 24 hours", "{%- elif not (given > 0 and (until - given) <= 86400) -%}PERMISSION_NOT_SAME_DAY\n", "", ("D",)),
]
for label, old, new, which in MUTS:
    got: list[str] = []
    for lab2, mp in T.mutants(SESS_TEXT, [(label, old, new)]):
        run_cases(mp, lambda n, ok, dtl="": ok or got.append(n), which=set(which))
    hit = {n[:1] for n in got}
    check(f"session mutant caught: {label}", bool(got), "every case passed")
    check(f"session mutant caught by the intended cases {which}: {label}", hit <= set(which) and bool(hit), str(sorted(hit)))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the owner test period suite:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the owner test period checks passed")
