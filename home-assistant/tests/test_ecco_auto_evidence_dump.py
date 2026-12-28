"""Offline suite: the evidence record of Dump to Grid (pull request 96 coverage gap G5).

home-assistant/packages/ecco_auto_evidence.yaml keeps, for each function, what has been PROVEN on this dongle software (and, for Dump, at this export limit) and whether automation is PAUSED. The older
suite drives only the Free Power side of the pause and the raises. Dump is parked today, so nothing can act on its record yet, but it is the record a later Dump permission will rest on. This suite drives
the Dump side with the real scripts:

  [1] the figure       a supervised Dump proof at an export limit of 3000 W and clean runs on three different days; the dongle's limit changes to 2500 W: the state reads FIGURE_CHANGED and the raise to LEFT_ALONE is
                       refused as PROOF_NOT_AT_THIS_FIGURE, the level stays SUPERVISED; with the limit back at 3000 W the same raise is accepted
  [2] the pause        a not clean automatic Dump run pauses Dump only: the state reads PAUSED, the proven power reads 0, the note says only the owner can clear it, the Free Power record is untouched;
                       an automation and another user cannot clear it, the owner needs confirm, the owner clears it and the clean days stay 0
  [3] raise and pause  with the level SUPERVISED, three clean days written by hand and the paused flag on, the raise is refused as PAUSED
  [4] clean while paused a clean Dump run recorded while the pause is on counts no clean day
  [5] mutation         in-memory mutants of the evidence package (three) are each caught

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _pr96cov_support as K  # noqa: E402
from _pr96cov_support import OTHER, OWNER, S, T, call, pkg, run, text  # noqa: E402

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


EV_TEXT = text("ecco_auto_evidence.yaml")
EVID = pkg("ecco_auto_evidence.yaml")
MAXEXP = "number.ecco_clock_dongle_dump_to_grid_max_grid_export"
SD = "sensor.ecco_auto_evidence_dump"
SD_POWER = "sensor.ecco_auto_evidence_power_dump"
SD_NOTE = "sensor.ecco_auto_evidence_note_dump"
SF = "sensor.ecco_auto_evidence_free_power"
LVL = "input_text.ecco_auto_ev_dump_level"
DAYS = "input_number.ecco_auto_ev_dump_clean_days"
PAUSED = "input_boolean.ecco_auto_ev_dump_paused"
FIG_H = "input_number.ecco_auto_ev_dump_export_w"
EVRES = "input_text.ecco_auto_ev_result"
FP_PAUSED = "input_boolean.ecco_auto_ev_free_power_paused"
FP_LVL = "input_text.ecco_auto_ev_free_power_level"


def eworld(evid):
    w, ha = T.new_world([evid], start="2026-12-28 10:00:00")
    T.seed_dongle(w)
    w.set("input_text.ecco_auto_owner_user_id", OWNER)
    w.set(FP_LVL, "LEFT_ALONE")
    w.set("input_text.ecco_auto_ev_free_power_firmware", K.BUILD_A)
    w.set("input_number.ecco_auto_ev_free_power_power_w", "3000.0")
    ha.start()
    run(w, 60)
    return w, ha


def proof(ha, w, level="SUPERVISED", user=OWNER, power=3000, confirm=True):
    call(ha, w, "ecco_auto_ev_record_proof", user=user, function="dump", level=level, power_w=power, confirm=confirm, settle=5)


def record(ha, w, origin="OWNER", verdict="CLEAN", power=3000):
    call(ha, w, "ecco_auto_ev_record_run", user=None, function="dump", origin=origin, verdict=verdict, power_w=power, settle=5)


def clean_day(ha, w, day):
    w.run_until(S.parse_local(f"{day} 10:00:00"))
    record(ha, w)


def supervised_with_three_days(evid):
    w, ha = eworld(evid)
    proof(ha, w)
    clean_day(ha, w, "2026-12-28")
    clean_day(ha, w, "2026-12-29")
    clean_day(ha, w, "2026-12-30")
    return w, ha


def battery(evid, emit, which=None):
    def on(n):
        return which is None or n in which
    if on("1"):
        w, ha = supervised_with_three_days(evid)
        emit("1: setup: the supervised Dump proof reads SUPERVISED at 3000 W and three clean days are counted", w.state(SD) == "SUPERVISED" and w.state(DAYS) == "3.0" and float(w.state(FIG_H)) == 3000.0, f"{w.state(SD)} {w.state(DAYS)} {w.state(FIG_H)}")
        w.set(MAXEXP, "2500.0")
        run(w, 5)
        emit("1: the dongle's export limit changes to 2500 W: the state reads FIGURE_CHANGED and the proven power reads 0", w.state(SD) == "FIGURE_CHANGED" and w.state(SD_POWER) == "0", f"{w.state(SD)} {w.state(SD_POWER)}")
        proof(ha, w, level="LEFT_ALONE", power=0)
        emit("1: the raise to LEFT_ALONE is refused as PROOF_NOT_AT_THIS_FIGURE and the level is still SUPERVISED", w.state(EVRES).startswith("REFUSED PROOF_NOT_AT_THIS_FIGURE") and w.state(LVL) == "SUPERVISED", f"{w.state(EVRES)} {w.state(LVL)}")
        w.set(MAXEXP, "3000.0")
        run(w, 5)
        proof(ha, w, level="LEFT_ALONE", power=0)
        emit("1: with the limit back at 3000 W the same raise is accepted and the state reads LEFT_ALONE", w.state(EVRES).startswith("OK - the dump proof was raised to LEFT_ALONE") and w.state(LVL) == "LEFT_ALONE" and w.state(SD) == "LEFT_ALONE", f"{w.state(EVRES)} {w.state(LVL)} {w.state(SD)}")
    if on("2"):
        w, ha = supervised_with_three_days(evid)
        proof(ha, w, level="LEFT_ALONE", power=0)
        record(ha, w, origin="AUTO", verdict="NOT_CLEAN")
        emit("2: a not clean automatic Dump run: the paused flag is on, the clean days are 0, the state reads PAUSED and the proven power reads 0", w.state(PAUSED) == "on" and w.state(DAYS) == "0.0" and w.state(SD) == "PAUSED" and w.state(SD_POWER) == "0", f"{w.state(PAUSED)} {w.state(DAYS)} {w.state(SD)} {w.state(SD_POWER)}")
        emit("2: the note says that only the owner can clear it", "paused" in w.state(SD_NOTE) and "Only the owner can clear it" in w.state(SD_NOTE), w.state(SD_NOTE))
        emit("2: the Free Power record is untouched (still LEFT_ALONE, not paused)", w.state(SF) == "LEFT_ALONE" and w.state(FP_PAUSED) == "off", f"{w.state(SF)} {w.state(FP_PAUSED)}")
        call(ha, w, "ecco_auto_ev_clear_pause", user=None, function="dump", confirm=True, settle=5)
        emit("2: an automation cannot clear the pause (NOT_OWNER)", w.state(EVRES).startswith("REFUSED NOT_OWNER") and w.state(PAUSED) == "on", w.state(EVRES))
        call(ha, w, "ecco_auto_ev_clear_pause", user=OTHER, function="dump", confirm=True, settle=5)
        emit("2: another user cannot clear the pause (NOT_OWNER)", w.state(EVRES).startswith("REFUSED NOT_OWNER") and w.state(PAUSED) == "on", w.state(EVRES))
        call(ha, w, "ecco_auto_ev_clear_pause", user=OWNER, function="dump", confirm=False, settle=5)
        emit("2: the owner without confirm is refused (CONFIRM_NEEDED)", w.state(EVRES).startswith("REFUSED CONFIRM_NEEDED") and w.state(PAUSED) == "on", w.state(EVRES))
        call(ha, w, "ecco_auto_ev_clear_pause", user=OWNER, function="dump", confirm=True, settle=5)
        emit("2: the owner with confirm clears it: the flag is off, the clean days stay 0 and the level is back in force", w.state(PAUSED) == "off" and w.state(DAYS) == "0.0" and w.state(SD) == "LEFT_ALONE" and w.state(EVRES).startswith("OK - the dump pause was cleared by the owner"), f"{w.state(PAUSED)} {w.state(DAYS)} {w.state(SD)} {w.state(EVRES)}")
    if on("3"):
        w, ha = eworld(evid)
        proof(ha, w)
        w.set(DAYS, "3.0")
        w.set(PAUSED, "on")
        run(w, 5)
        proof(ha, w, level="LEFT_ALONE", power=0)
        emit("3: with the level SUPERVISED, three clean days and the pause on, the raise is refused as PAUSED and the level stays", w.state(EVRES).startswith("REFUSED PAUSED") and w.state(LVL) == "SUPERVISED", f"{w.state(EVRES)} {w.state(LVL)}")
        emit("3: the state reads PAUSED while the flag is on", w.state(SD) == "PAUSED", w.state(SD))
    if on("4"):
        w, ha = eworld(evid)
        proof(ha, w)
        w.set(PAUSED, "on")
        run(w, 5)
        record(ha, w, origin="OWNER", verdict="CLEAN")
        emit("4: a clean Dump run recorded while paused counts no clean day (and is still recorded)", w.state(DAYS) == "0.0" and w.state(EVRES).startswith("OK - dump run recorded: CLEAN (OWNER)") and "counted as a clean day" not in w.state(EVRES), f"{w.state(DAYS)} {w.state(EVRES)}")
        w.set(PAUSED, "off")
        run(w, 5)
        w.run_until(S.parse_local("2026-12-29 10:00:00"))
        record(ha, w, origin="OWNER", verdict="CLEAN")
        emit("4: control: with the pause off the same run counts a clean day", w.state(DAYS) == "1.0" and "counted as a clean day" in w.state(EVRES), f"{w.state(DAYS)} {w.state(EVRES)}")


print("[1] to [4]")
battery(EVID, check)

print("[5] mutation")
CTRL: list[str] = []
battery(EVID, lambda n, ok, dtl="": ok or CTRL.append(n))
check("control: the unmutated package passes every case", CTRL == [], str(CTRL[:5]))
MUTS = [
    ("m1 the raise at a changed export figure is not refused", "            {%- elif lvl == 'LEFT_ALONE' and fn == 'dump' and stored_fig != cur_fig -%}PROOF_NOT_AT_THIS_FIGURE\n", "", ("1",)),
    ("m2 the Dump state never reads PAUSED", "{%- elif not is_state('input_boolean.ecco_auto_ev_dump_paused', 'off') -%}PAUSED", "{%- elif false -%}PAUSED", ("2", "3")),
    ("m3 a raise while paused is not refused", "            {%- elif lvl == 'LEFT_ALONE' and not is_state('input_boolean.ecco_auto_ev_' ~ fn ~ '_paused', 'off') -%}PAUSED\n", "", ("3",)),
]
for label, old, new, which in MUTS:
    got: list[str] = []
    for lab2, mp in T.mutants(EV_TEXT, [(label, old, new)]):
        battery(mp, lambda n, ok, dtl="": ok or got.append(n), which=set(which))
    hit = {n[:1] for n in got}
    check(f"mutant caught: {label}", bool(got), "every case passed")
    check(f"mutant caught by the intended cases {which}: {label}", bool(hit) and hit <= set(which), str(sorted(hit)))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the Dump evidence suite:")
    for failure in FAILURES:
        print("  -", failure)
    sys.exit(1)
print("all the Dump evidence checks passed")
