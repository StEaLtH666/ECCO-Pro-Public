"""Offline suite: WHO armed a Dump to Grid booking, from the real recorder to the real gate (pull request 96 coverage gap G4).

With this change the schedule gate disarms every armed Dump to Grid booking whose origin does not read OWNER. The origin reads OWNER only if the recording automation of the permission package
(ecco_auto_origin_record) sees a signed-in user arm the Dump schedule. Three older suites set the origin sensor to OWNER by hand, so the recorder's Dump half was never run: if it were wrong the owner's
own Dump booking would be disarmed after every arm (it fails closed: no hazard, but a working function would stop at the install). This suite runs the real permission, evidence, export permission and gate
packages WITHOUT any hand-set origin sensor:

  [1] owner arms        a user id on the state change: the record is OWNER with the booked start, the sensor reads OWNER, the gate reads CLEAR, the booking is still armed after 5 minutes
  [2] disarm and no user the disarm empties the record; an arm with no user is UNKNOWN: ORIGIN_UNKNOWN, disarmed within a minute, text BLOCKED, who booked, the reason; an owner's booking that
                        reads unavailable and then on again with no user keeps its OWNER record (same start), a different start does not
  [3] restart           a restart with the saved OWNER record: still OWNER and armed; a record for another start: disarmed; an AUTO booking is disarmed at the start itself
  [4] AUTO claimed      a record that claims AUTO: the sensor reads AUTO_PERMISSION, the booking is disarmed and the text says automatic Dump to Grid is parked
  [5] Off for Dump      the Dump switch on, an owner booking armed: the switch goes off, the booking is untouched, the ledger has its line; an AUTO booking is disarmed
  [6] end to end        the real Dump schedule package: an owner arm gives one accepted press at the start; an arm with no user gives no press
  [7] mutation          in-memory mutants of the permission package (three) and the gate (one) are each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _pr96cov_support as K  # noqa: E402
from _pr96cov_support import OWNER, S, T, call, pkg, run, text  # noqa: E402
import _ha_dump_sim as D  # noqa: E402

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


P = "ecco_clock_dongle_"
D_ARMED = "input_boolean.ecco_dump_to_grid_schedule_armed"
D_START = "input_datetime.ecco_dump_to_grid_schedule_start"
D_LAST = "input_text.ecco_dump_to_grid_schedule_last_result"
D_POWER = "input_number.ecco_dump_to_grid_schedule_power"
ORIGIN = "input_text.ecco_auto_origin_dump"
ORIGIN_S = "sensor.ecco_auto_origin_dump"
G_D = "sensor.ecco_schedule_gate_dump"
PERM_D_ON = "input_boolean.ecco_auto_perm_dump_on"
LEDGER = "input_text.ecco_auto_perm_dump_ledger"
PERM_RESULT = "input_text.ecco_auto_perm_result"
MAXEXP = f"number.{P}dump_to_grid_max_grid_export"
CEIL = f"number.{P}dump_to_grid_power_ceiling"
PROVEN = "input_number.ecco_dump_supervised_proven_w"
LATCH = "binary_sensor.ecco_recovery_latch"
GENTLE = [f"binary_sensor.{P}gentle_charge_{x}" for x in ("active", "snapshot_valid", "operation_in_progress", "operator_needed")]
FP_FL = [f"binary_sensor.{P}free_power_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
DUMP_FL = [f"binary_sensor.{P}dump_to_grid_{x}" for x in ("active", "snapshot_valid", "operation_in_progress")]
CONFIRM = dict(figure_w=3000, figure_again_w=3000, basis="G99 letter from the network operator", letter_date="2026-12-01", confirm=True)

PERM_TEXT = text("ecco_auto_permission.yaml")
GATE_TEXT = text("ecco_schedule_gate.yaml")
PERM = pkg("ecco_auto_permission.yaml")
GATE = pkg("ecco_schedule_gate.yaml")
EVID = pkg("ecco_auto_evidence.yaml")
EXPP = pkg("ecco_export_permission.yaml")
DUMP = pkg("ecco_dump_to_grid_schedule.yaml")
START_AT = "2026-12-28 18:00:00"


def dworld(perm=PERM, gate=GATE, start="2026-12-28 17:50:00"):
    """The real permission (recorder and origin sensors), evidence, export permission and gate packages; the dongle readings the Dump gate needs; the export permission CONFIRMED by the owner. No origin sensor is set by hand."""
    w, ha = T.new_world([perm, EVID, EXPP] + ([gate] if gate is not None else []), start=start)
    w.set("input_text.ecco_auto_owner_user_id", OWNER)
    w.set(K.BUILD, K.BUILD_A)
    w.set(MAXEXP, "2500.0")
    w.set(CEIL, "2500.0")
    w.set(PROVEN, "3000.0")
    w.set(D_POWER, "2000.0")
    w.set(LATCH, "off")
    for e in GENTLE + FP_FL + DUMP_FL:
        w.set(e, "off")
    w.set(D_ARMED, "off")
    w.set(K.FP_ARMED, "off")
    w.set(D_START, S.local_str(S.parse_local(START_AT)))
    w.set(K.FP_START, S.local_str(S.parse_local("2026-12-28 21:00:00")))
    w.set(D_LAST, "")
    w.set("input_text.ecco_free_power_schedule_last_result", "")
    ha.start()
    run(w, 60)
    call(ha, w, "ecco_export_permission_confirm", user=OWNER, settle=30, **CONFIRM)
    return w, ha


def arm(w, user=OWNER, entity=D_ARMED):
    w.state_ctx = {"user_id": user} if user else None
    try:
        w.set(entity, "on")
    finally:
        w.state_ctx = None


def owner_world(**kw):
    w, ha = dworld(**kw)
    arm(w, OWNER)
    run(w, 10)
    return w, ha


START_TS = int(S.parse_local(START_AT))


def cases(perm, gate, emit, which=None):
    def on(n):
        return which is None or n in which
    if on("1"):
        w, ha = dworld(perm, gate)
        emit("1: setup: the export permission is CONFIRMED and the gate reads CLEAR with nothing armed", w.state("sensor.ecco_export_permission_state") == "CONFIRMED" and w.state(G_D) == "CLEAR", f"{w.state('sensor.ecco_export_permission_state')} {w.state(G_D)}")
        arm(w, OWNER)
        run(w, 10)
        emit("1: the owner arms Dump: the record is OWNER with the booked start", w.state(ORIGIN) == f"OWNER;{START_TS}", w.state(ORIGIN))
        emit("1: the origin sensor reads OWNER and the gate reads CLEAR", w.state(ORIGIN_S) == "OWNER" and w.state(G_D) == "CLEAR", f"{w.state(ORIGIN_S)} {w.state(G_D)}")
        run(w, 300)
        emit("1: still armed after 5 minutes (the gate looked every minute and left it alone)", w.state(D_ARMED) == "on" and "BLOCKED" not in w.state(D_LAST), f"{w.state(D_ARMED)} {w.state(D_LAST)}")
    if on("2"):
        w, ha = owner_world(perm=perm, gate=gate)
        w.set(D_ARMED, "off")
        run(w, 5)
        emit("2: the disarm empties the record and the sensor reads NONE", w.state(ORIGIN) == "" and w.state(ORIGIN_S) == "NONE", f"{w.state(ORIGIN)} {w.state(ORIGIN_S)}")
        arm(w, None)
        run(w, 3)
        emit("2: an arm with no user is recorded as UNKNOWN with the start and the sensor reads ORIGIN_UNKNOWN", w.state(ORIGIN) == f"UNKNOWN;{START_TS}" and w.state(ORIGIN_S) == "ORIGIN_UNKNOWN", f"{w.state(ORIGIN)} {w.state(ORIGIN_S)}")
        run(w, 70)
        emit("2: the gate disarms it within a minute: text BLOCKED, who booked, the reason ORIGIN_UNKNOWN", w.state(D_ARMED) == "off" and "BLOCKED" in w.state(D_LAST) and "nothing records who booked" in w.state(D_LAST) and "ORIGIN_UNKNOWN" in w.state(D_LAST), f"{w.state(D_ARMED)} {w.state(D_LAST)}")
        # an owner booking whose helper reads unavailable and then on again (a helper reload) with no user keeps its OWNER record for the SAME start
        w, ha = owner_world(perm=perm, gate=gate)
        w.set(D_ARMED, "unavailable")
        run(w, 3)
        arm(w, None)
        run(w, 10)
        emit("2: an owner booking that reads unavailable and then on again (no user, same start) keeps its OWNER record and stays armed", w.state(ORIGIN) == f"OWNER;{START_TS}" and w.state(ORIGIN_S) == "OWNER" and w.state(D_ARMED) == "on", f"{w.state(ORIGIN)} {w.state(ORIGIN_S)} {w.state(D_ARMED)}")
        w, ha = owner_world(perm=perm, gate=gate)
        w.set(D_ARMED, "unavailable")
        run(w, 3)
        w.set(D_START, S.local_str(S.parse_local("2026-12-28 19:00:00")))
        arm(w, None)
        run(w, 3)
        emit("2: the same, but the start was changed meanwhile: not the owner's booking, UNKNOWN", w.state(ORIGIN) == f"UNKNOWN;{int(S.parse_local('2026-12-28 19:00:00'))}" and w.state(ORIGIN_S) == "ORIGIN_UNKNOWN", f"{w.state(ORIGIN)} {w.state(ORIGIN_S)}")
    if on("3"):
        w, ha = owner_world(perm=perm, gate=gate)
        saved = {e: v for e, v in w.states.items() if e.startswith(("input_", "number.")) or e in (LATCH,) or e.startswith(f"binary_sensor.{P}")}
        w2, ha2 = T.new_world([perm, EVID, EXPP, gate], start=S.local_str(w.t))
        for e, (v, a) in saved.items():
            w2.set(e, v, a)
        w2.set("sensor.ecco_auto_boot_probe", "up")
        ha2.start()
        run(w2, 150)
        emit("3: a restart with the saved OWNER record: still OWNER, still armed, the gate clear", w2.state(ORIGIN_S) == "OWNER" and w2.state(D_ARMED) == "on" and w2.state(G_D) == "CLEAR", f"{w2.state(ORIGIN_S)} {w2.state(D_ARMED)} {w2.state(G_D)} {w2.state(D_LAST)}")
        w3, ha3 = T.new_world([perm, EVID, EXPP, gate], start=S.local_str(w.t))
        for e, (v, a) in saved.items():
            w3.set(e, v, a)
        w3.set(ORIGIN, f"OWNER;{START_TS - 3600}")
        w3.set("sensor.ecco_auto_boot_probe", "up")
        ha3.start()
        run(w3, 150)
        emit("3: a restart with a record for ANOTHER start: ORIGIN_UNKNOWN and disarmed", w3.state(ORIGIN_S) in ("ORIGIN_UNKNOWN", "NONE") and w3.state(D_ARMED) == "off" and "ORIGIN_UNKNOWN" in w3.state(D_LAST), f"{w3.state(ORIGIN_S)} {w3.state(D_ARMED)} {w3.state(D_LAST)}")
        w4, ha4 = T.new_world([perm, EVID, EXPP, gate], start=S.local_str(w.t))
        for e, (v, a) in saved.items():
            w4.set(e, v, a)
        w4.set(ORIGIN, f"AUTO;1;{START_TS};2000;30;0")
        w4.set("sensor.ecco_auto_boot_probe", "up")
        ha4.start()
        run(w4, 5)
        emit("3: a restart with an AUTO Dump booking armed: disarmed at the start itself, within seconds, with its own words", w4.state(D_ARMED) == "off" and w4.state(PERM_RESULT).startswith("DISARMED - an automatic Dump booking was disarmed at the Home Assistant start"), f"{w4.state(D_ARMED)} {w4.state(PERM_RESULT)}")
    if on("4"):
        w, ha = owner_world(perm=perm, gate=gate)
        w.set(ORIGIN, f"AUTO;1;{START_TS};2000;30;0")
        run(w, 3)
        emit("4: a record that claims AUTO: the sensor reads AUTO_PERMISSION", w.state(ORIGIN_S) == "AUTO_PERMISSION" and w.state(G_D) == "AUTO_PERMISSION", f"{w.state(ORIGIN_S)} {w.state(G_D)}")
        run(w, 70)
        emit("4: the booking is disarmed and the text says automatic Dump to Grid is parked", w.state(D_ARMED) == "off" and "automatic Dump to Grid is parked" in w.state(D_LAST) and "AUTO_PERMISSION" in w.state(D_LAST), f"{w.state(D_ARMED)} {w.state(D_LAST)}")
    if on("5"):
        w, ha = owner_world(perm=perm, gate=gate)
        w.set(PERM_D_ON, "on")
        call(ha, w, "ecco_auto_perm_off", user=OWNER, function="dump")
        run(w, 5)
        emit("5: Off for dump: the Dump switch is off, the owner's booking is untouched, the ledger has its line and the answer says so", w.state(PERM_D_ON) == "off" and w.state(D_ARMED) == "on" and "OFF by" in w.state(LEDGER) and w.state(PERM_RESULT).startswith("OK - the Dump to Grid permission is OFF") and "left alone" in w.state(PERM_RESULT), f"{w.state(PERM_D_ON)} {w.state(D_ARMED)} {w.state(LEDGER)} {w.state(PERM_RESULT)}")
        w, ha = dworld(perm, None)       # no gate in this world: the gate would disarm an AUTO claim by itself, and this case is about the Off script
        w.set(PERM_D_ON, "on")
        w.set(D_ARMED, "on")
        run(w, 2)
        w.set(ORIGIN, f"AUTO;1;{START_TS};2000;30;0")
        call(ha, w, "ecco_auto_perm_off", user=None, function="dump", settle=3)
        emit("5: Off for dump with an AUTO booking armed: the booking is disarmed", w.state(D_ARMED) == "off" and w.state(PERM_D_ON) == "off", f"{w.state(D_ARMED)} {w.state(PERM_D_ON)}")


print("[1] to [5]")
cases(PERM, GATE, check)

print("[6] end to end with the real Dump schedule")


class RunD:
    """The real Dump schedule, permission, evidence, export permission and gate packages with the model of the dongle's Dump start gate; no origin sensor set by hand."""

    def __init__(self, user=OWNER):
        self.w = S.World(S.parse_local("2026-12-28 17:50:00"))
        T.install_filters(self.w)
        D.add_ha_filters(self.w)
        pk = [T.sim_copy(DUMP), T.sim_copy(PERM), T.sim_copy(EXPP), T.sim_copy(EVID), T.sim_copy(GATE), T.STUB_ALERT]
        self.ha = S.HA(self.w, pk)
        self.d = D.DumpDongle(self.w, phase=0.0, handle_delays=(0.117,), offline_raises=True)
        w = self.w
        w.set("input_text.ecco_auto_owner_user_id", OWNER)
        w.set(MAXEXP, "2500.0")
        w.set(CEIL, "2500.0")
        w.set(PROVEN, "3000.0")
        w.set(LATCH, "off")
        for e in GENTLE:
            w.set(e, "off")
        w.set(D_START, START_AT)
        w.set("input_number.ecco_dump_to_grid_schedule_duration", "60.0")
        w.set(D_POWER, "2000.0")
        w.set("input_number.ecco_dump_to_grid_schedule_stop_soc", "40.0")
        w.set(D_ARMED, "off")
        w.set(D_LAST, "")
        w.set(K.FP_ARMED, "off")
        w.set("sensor.ecco_plan_export_hold", "clear")
        w.set("sensor.ecco_plan_effective_reserve", "20")
        self.ha.start()
        self.ha.start_script("ecco_export_permission_confirm", dict(CONFIRM, context={"user_id": OWNER}))
        w.run_until(w.t + 30)
        w.run_until(S.parse_local("2026-12-28 17:51:00"))
        arm(w, user)

    def until(self, secs_after_start):
        self.w.run_until(S.parse_local(START_AT) + secs_after_start)
        return self

    def passed(self):
        return sum(1 for _, o in self.d.presses if o == "PASSED")


r = RunD(OWNER)
r.w.run_until(S.parse_local("2026-12-28 17:59:00"))
check("e2e: the owner armed the real Dump schedule (no origin sensor set by hand): the record is OWNER and the gate leaves it armed until the start", r.w.state(ORIGIN) == f"OWNER;{START_TS}" and r.w.state(D_ARMED) == "on" and not r.d.presses, f"{r.w.state(ORIGIN)} {r.w.state(D_ARMED)} {r.w.state(D_LAST)}")
r.until(30)
check("e2e: at the start there is ONE press and the dongle's gate accepts it", r.passed() == 1 and len(r.d.presses) == 1, f"{r.d.presses} {r.w.state(D_LAST)}")
r = RunD(None).until(30)
check("e2e: armed with no user the same booking is disarmed (ORIGIN_UNKNOWN) and nothing is pressed", r.w.state(D_ARMED) == "off" and "ORIGIN_UNKNOWN" in r.w.state(D_LAST) and not r.d.presses, f"{r.w.state(D_ARMED)} {r.w.state(D_LAST)} {r.d.presses}")

print("[7] mutation")
CTRL: list[str] = []
cases(PERM, GATE, lambda n, ok, dtl="": ok or CTRL.append(n))
check("control: the unmutated packages pass every case", CTRL == [], str(CTRL[:5]))
MUTS = [
    ("m1 the Dump record is always UNKNOWN", PERM_TEXT, "value: \"{{ ('OWNER;' ~ dump_start) if (uid != '' or dump_owner_same) else ('UNKNOWN;' ~ dump_start) }}\"", "value: \"{{ 'UNKNOWN;' ~ dump_start }}\"", "perm", ("1", "2", "3", "5")),
    ("m2 the same-start rule for an owner booking is dropped", PERM_TEXT, "(uid != '' or dump_owner_same)", "(uid != '')", "perm", ("2",)),
    ("m3 a disarm of the Dump booking does not empty the record", PERM_TEXT, "                id: dump_off\n", "                id: banana\n", "perm", ("2",)),
    ("m4 the gate has no parked text for an AUTO Dump booking", GATE_TEXT, "{%- elif dump_block == 'AUTO_PERMISSION' or dump_block == 'AUTO_NOT_READY' -%}", "{%- elif false -%}", "gate", ("4",)),
]
for label, src_text, old, new, kind, which in MUTS:
    got: list[str] = []
    for lab2, mp in T.mutants(src_text, [(label, old, new)]):
        if kind == "perm":
            cases(mp, GATE, lambda n, ok, dtl="": ok or got.append(n), which=set(which))
        else:
            cases(PERM, mp, lambda n, ok, dtl="": ok or got.append(n), which=set(which))
    hit = {n[:1] for n in got}
    check(f"mutant caught: {label}", bool(got), "every case passed")
    check(f"mutant caught by the intended cases {which}: {label}", bool(hit) and hit <= set(which), str(sorted(hit)))
START_DISARM_OLD = "value_template: \"{{ states('input_text.ecco_auto_origin_dump').startswith('AUTO;') }}\""
idx = PERM_TEXT.index("entity_id: input_boolean.ecco_dump_to_grid_schedule_armed\n                state: \"on\"\n              - condition: template\n                value_template: \"{{ states('input_text.ecco_auto_origin_dump').startswith('AUTO;') }}\"")
seg_start = PERM_TEXT.index(START_DISARM_OLD, idx)
mutated = PERM_TEXT[:seg_start] + "value_template: \"{{ false }}\"" + PERM_TEXT[seg_start + len(START_DISARM_OLD):]
got = []
cases(T.load_text(mutated), GATE, lambda n, ok, dtl="": ok or got.append(n), which={"3"})
check("mutant caught: m5 an AUTO Dump booking is not disarmed at a Home Assistant start (the second occurrence in ecco_auto_perm_start_disarm)", bool(got) and {n[:1] for n in got} == {"3"}, str(got))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the Dump to Grid origin suite:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the Dump to Grid origin checks passed")
