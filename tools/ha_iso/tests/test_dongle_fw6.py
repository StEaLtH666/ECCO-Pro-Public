"""Offline tests of the simulated dongle's port of firmware lane round 6 (FW6: the part H review fixes of dev/v1-rc 4515eb5, REVIEW_H_FIRMWARE.md): no Home Assistant.

The simulator is a PORT of firmware/include/ecco_r1_runtime.h (and the YAML lambdas), so every golden vector here is one the firmware lane MEASURED on the real C++ (registry/tests/r1_runtime_harness.cpp, scenarios s_fw6_*;
registry/tests/test_urm_core.py S1e, S4c, S4d; registry/tests/fixtures/ecco_gate_vectors.json rows I01 .. I19). Each check is labelled with the item it proves; every one FAILS against the simulator of 4515eb5 (a check
that raises counts as a failure, so the suite also runs against an older simulator folder: set ECCO_SIM_DIR, and ECCO_SIM_REGISTRY for the older registry/).

  FW6-01  the re-tick of a slot that cannot start charging now (tickable on the NTP clock AND the inverter's own clock) is judged against the house import alone: the evening restore and the baseline re-tick with 2.5 kW on
          the grid complete; with the inverter clock NOT read the whole test stays (held until it is read); a house that leaves less than 500 W under the ceiling still holds it
  FW6-04  the editor refuses an apply that INTRODUCES the Generator source bit (outside the saved profile)
  FW6-05  the sentence of the recovery states is true in the latch state and in the owed-stop state (where RESTORE_PROFILE is refused)
  FW6-07  the armed Restart override does not repeat the clause when the reason already names the record

Not ported (PORT_BASIS.json not_ported): FW6-02 (the simulator has no small-record commit state: only the recovery record's), FW6-03 (the simulator's Dump restore is one unconditional step).

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_fw6.py   (ECCO_SIM_REGISTRY: another source's registry/; ECCO_SIM_DIR: another simulator folder, for the failing-before evidence)
"""
from __future__ import annotations

import importlib
import os
import sys
import types
from pathlib import Path

import json

HERE = Path(__file__).resolve().parent
SIM = Path(os.environ["ECCO_SIM_DIR"]) if os.environ.get("ECCO_SIM_DIR") else HERE.parent / "ecco_dongle_sim"
REPO = HERE.parents[2]
REG = Path(os.environ["ECCO_SIM_REGISTRY"]) if os.environ.get("ECCO_SIM_REGISTRY") else REPO / "registry"
sys.path.insert(0, str(REG))
pkg = types.ModuleType("ecco_dongle_sim")
pkg.__path__ = [str(SIM)]
sys.modules["ecco_dongle_sim"] = pkg
model = importlib.import_module("ecco_dongle_sim.model")
r1m = importlib.import_module("ecco_dongle_sim.r1")
from ecco_dongle_sim._models import G, K, P, S, U  # noqa: E402

FAILURES: list[str] = []
EDITOR_SOURCE_OUTSIDE = getattr(r1m, "EDITOR_SOURCE_OUTSIDE", 125)      # [CODE kEditorSourceOutside, FW6-04] (an older simulator lacks the name)
ROWS = json.loads((SIM / "entities.json").read_text(encoding="utf-8"))["entities"]
MID = 1_799_971_200.0           # 2027-01-15 00:00:00 UTC
T_0300 = MID + 3 * 3600
T_0800 = MID + 8 * 3600
NEW_LATCH = "REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait"


def check(label, what, fn):
    """one check: fn returns a truthy value (or raises: an exception is a failure, so an older simulator that lacks the behaviour fails instead of crashing the suite)."""
    try:
        ok = bool(fn())
        err = ""
    except Exception as e:  # noqa: BLE001
        ok, err = False, f" [raised {type(e).__name__}: {str(e)[:80]}]"
    if not ok:
        FAILURES.append(f"{label} {what}")
    print(("PASS" if ok else "FAIL"), label, what + err)


class Clk:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


def run(d, c, seconds, heartbeats=True):
    for i in range(int(seconds)):
        c.t += 1
        d.tick()
        if heartbeats and i % 20 == 0:
            d.heartbeat(d.challenge)


def mk(t=T_0300, scenario="normal_night"):
    c = Clk(t)
    d = model.Dongle(ROWS, clock=c, scenario=scenario)
    run(d, c, 130)
    return d, c


def world(minute=90, second=0, grid_slot=True):
    """the table of the host harness' editor_world at minute:second UTC (the one of test_dongle_fw5.py): slots start 01:00, 02:00 .. 06:00, only slot 1 has a Grid source, register 232 bit 0 set, 3000 W on every slot."""
    c = Clk(MID + minute * 60 + second - 130)
    d = model.Dongle(ROWS, clock=c, scenario="normal_night")
    L = d.live
    L.times, L.power, L.target = [100, 200, 300, 400, 500, 600], [3000] * 6, [80, 5, 5, 5, 5, 5]
    L.source, L.r232, L.r230 = [1 if grid_slot else 0, 0, 0, 0, 0, 0], 1, 185
    d.slot_mode = ["None"] * 6
    d.stage = [d._stage_from_live(i) for i in range(6)]
    for i in range(6):
        d.stage[i]["mode"] = d.slot_mode[i]
    d.set_profile(d.capture_profile(2))
    run(d, c, 130)
    return d, c


def est(d, w):
    d.latest_w = w
    d.mean30_w = w


def stage(dd, n, **kv):
    dd.press("load_all_current_tou_slots_to_manual_staging")
    for k, v in kv.items():
        if k == "src":
            dd.select_option(f"manual_slot_{n}_charge_source", v)
        elif k == "mode":
            dd.select_option(f"manual_slot_{n}_mode", v)
        else:
            dd.set_number(f"manual_slot_{n}_{k}", v)


def apply(dd, n):
    dd.set_switch("manual_configuration_write_enable", True)
    dd.press(f"apply_manual_slot_{n}_settings")
    return dd.get("manual_configuration_last_result")


def owe(d, due_in_s=-400):
    """the planned stop cleared slot 1 (the profile ticks it) and owes it back, due `due_in_s` seconds from now (negative: already due)"""
    d.live.source[0] = 0
    d.planned = S.seal_planned(S.PlannedStopRecordV1(state=S.PSS_OWED, owed_mask=1, reason=1, not_before_epoch=d.epoch() + due_in_s))
    d.planned_since_ms = d.up_ms()


SECTIONS = []


def section_a():
    print("== FW6-01: the re-tick of a slot that cannot start charging now is judged against the house import alone")
    d, c = mk(T_0800)
    owe(d)
    d._apply_flag("house_w", 2500)
    run(d, c, 6)
    check("FW6-01-a1", "the setting: the house imports 2500 W from the grid (the battery at reserve), slot 1 (00:30 to 05:30) ended 2.5 h ago and is tickable, the inverter's own clock was read", lambda: d.latest_w == 2500 and (d.tickable_mask & 1) == 1 and d.inverter_clock_fresh())
    run(d, c, 60)
    check("FW6-01-a2", "the baseline re-tick of the owed planned stop is written and the planned stop is no longer owed (2500 + 8985 + 500 > 11000 held it at every retry on 4515eb5 and kept the next Gentle START refused)",
        lambda: d.live.source[0] & 1 == 1 and d.planned.state != S.PSS_OWED)
    dh, ch = mk(T_0800)
    owe(dh)
    dh._apply_flag("house_w", 10600)
    run(dh, ch, 90)
    check("FW6-01-a3", "a house that already imports 10600 W (10600 + 500 > 11000) holds the re-tick even with the clock read: nothing is ticked into a breach the watch would answer with F4", lambda: dh.live.source[0] & 1 == 0 and dh.planned.state == S.PSS_OWED)
    dk, ck = mk(T_0800)
    dk._apply_flag("inverter_clock_frozen", True)
    run(dk, ck, 100)                                          # no read of the inverter clock arrives: the last read ages past 90 s
    owe(dk)
    dk._apply_flag("house_w", 2500)
    run(dk, ck, 60)
    check("FW6-01-a4", "with the inverter's own clock NOT read (no read for more than 90 s) the whole test stays: held at 2500 W (the mask is the NTP view alone: the inverter may be hours away from it), still owed",
        lambda: not dk.inverter_clock_fresh() and dk.live.source[0] & 1 == 0 and dk.planned.state == S.PSS_OWED)
    dk._apply_flag("inverter_clock_frozen", False)
    run(dk, ck, 120)
    check("FW6-01-a5", "... and it is written within the next minutes once the clock has been read again (nothing is lost for hours)", lambda: dk.inverter_clock_fresh() and dk.live.source[0] & 1 == 1 and dk.planned.state != S.PSS_OWED)
    # the gate input of the baseline re-tick states the idle flag only with the clock read: the model composition
    gi = d.gate_in(kind=G.RK_RETICK_SOURCE, discharge_rule=G.DR_NEVER, idle_slot=True, live_a=185, target_a=185, ct_fresh=True, bus_quiet=True, ownership_ok=True, import_latest_w=2500, import_mean30_w=2500, grid_active=True)
    gn = d.gate_in(kind=G.RK_RETICK_SOURCE, discharge_rule=G.DR_NEVER, live_a=185, target_a=185, ct_fresh=True, bus_quiet=True, ownership_ok=True, import_latest_w=2500, import_mean30_w=2500, grid_active=True)
    check("FW6-01-a6", "the gate model: stated idle the re-tick is ALLOWED at 2500 W, not stated it is HELD (the golden rows I01 and I03 of the gate vectors)", lambda: G.gate_decide(gi).decision == G.GD_ALLOW and G.gate_decide(gn).decision == G.GD_HOLD)
    # the evening RESTORE_PROFILE with the house on the grid
    dr, cr = mk(T_0800)
    dr._apply_flag("house_w", 2500)
    dr.press("stop_grid_charging")
    run(dr, cr, 700)
    dr.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {dr.profile.generation}"})
    run(dr, cr, 30)
    check("FW6-01-b1", "the owner's RESTORE_PROFILE with the house importing 2500 W re-ticks slot 1 and verifies at once (the evening restore lost the night charge on 4515eb5: held until the 21,600 s bound)",
        lambda: dr.live.source[0] == 1 and dr.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED") and dr.urm.holds == 0)


SECTIONS.append((section_a, 'FW6-01: the idle re-tick'))


def section_b():
    print("== FW6-04: the editor refuses an apply that introduces the Generator source bit")
    d, c = world(90)
    est(d, 100)
    check("FW6-04-a1", "slot 4 (04:00, does not run) staged as Grid + Generator with mode None is REFUSED with the editor's own reason (4515eb5 allowed it and every later restore ended BLOCKED_LIVE_OUT_OF_DOMAIN)",
        lambda: d.editor_hold(3, 400, 500, 3000, 80, True, True, 0x00, 1) == (True, EDITOR_SOURCE_OUTSIDE, False))
    check("FW6-04-a2", "... the Generator source alone too", lambda: d.editor_hold(3, 400, 500, 3000, 80, False, True, 0x00, 1) == (True, EDITOR_SOURCE_OUTSIDE, False))
    check("FW6-04-a3", "... the text says so within 119 characters and keeps 'nothing written'", lambda: (lambda t: t.isascii() and len(t) <= 119 and "Generator" in t and "outside the saved profile" in t and t.endswith("nothing written"))(d.editor_hold_text(EDITOR_SOURCE_OUTSIDE)))
    check("FW6-04-a4", "the same slot staged as Grid only is free (positive control)", lambda: d.editor_hold(3, 400, 500, 3000, 80, True, True, 0x00, 0)[0] is False)
    d.live.source[3] = 0x0003
    check("FW6-04-a5", "a slot that already carries the Generator bit keeps it freely, and clears it freely", lambda: d.editor_hold(3, 400, 500, 3000, 80, True, True, 0x00, 1)[0] is False and d.editor_hold(3, 400, 500, 3000, 80, True, True, 0x00, 0)[0] is False)
    dd, cc = world(90)
    est(dd, 100)
    stage(dd, 4, src="Grid + Generator")
    before = list(dd.live.source)
    txt = apply(dd, 4)
    check("FW6-04-b1", "through the apply button: slot 4 staged as Grid + Generator is refused with the sentence and nothing is written", lambda: txt.startswith("REJECTED - a Generator source is outside the saved profile") and txt.endswith("nothing written") and dd.live.source == before)
    stage(dd, 4, src="Generator")
    txt = apply(dd, 4)
    check("FW6-04-b2", "... the Generator source alone too", lambda: txt.startswith("REJECTED - a Generator source is outside the saved profile") and dd.live.source == before)


SECTIONS.append((section_b, 'FW6-04: the Generator source bit'))


def section_c():
    print("== FW6-05: the sentence of the recovery states is true in the latch state and in the owed-stop state")
    dl, cl = mk(T_0800)
    dl.press("stop_grid_charging")
    run(dl, cl, 40)
    stage(dl, 1, target_soc=40)
    t_latch = apply(dl, 1)
    check("FW6-05-a1", "under the latch the editor says (at most 119 characters): Latched: Restore the saved profile; else wait (and names the causes: latch, pending, owed stop)", lambda: t_latch == NEW_LATCH and len(t_latch) <= 119)
    run(dl, cl, 700)
    dr = dl.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {dl.profile.generation}"})
    check("FW6-05-a2", "... and in the latch state RESTORE_PROFILE is the way: it is accepted once the episode holds", lambda: dr["ok"] and U.urm_latch(dl.urm))
    do, co = mk(T_0800)
    owe(do, due_in_s=7200)                                    # a planned stop is owed, no latch, the baseline re-tick is not due for two hours
    run(do, co, 5)
    r = do.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {do.profile.generation}"})
    check("FW6-05-b1", "in the owed-stop state (no latch, the manager idle) RESTORE_PROFILE is refused NOT_TERMINAL: the FW5 advice 'Restore the saved profile first' was wrong there; waiting for the owed stop is the way, and the sentence says so",
        lambda: not U.urm_latch(do.urm) and do.r1_editor_blocked() and not r["ok"] and r["refusal"] == "NOT_TERMINAL" and NEW_LATCH.endswith("else wait"))


SECTIONS.append((section_c, 'FW6-05: the recovery sentence'))


def section_d():
    print("== FW6-07: the armed Restart override says what a restart loses once")
    d, c = mk(T_0800)
    d.urm.commit_owed = True
    d.urm.commit_failed = True
    d.set_switch("restart_override_arm", True)
    d.press("restart")
    check("FW6-07-a1", "the armed Restart overrides an unstored record and says it ONCE (it repeated 'an R1 record is not stored yet or a request is waiting' after the reason that already said it)",
        lambda: d.get("restart_status") == "RESTARTING (override) - an R1 record is not stored yet; a restart LOSES it")
    dl, cl = mk(T_0800)
    dl.press("stop_grid_charging")
    run(dl, cl, 40)
    dl.urm.commit_owed = True
    dl.urm.commit_failed = True
    dl.set_switch("restart_override_arm", True)
    dl.press("restart")
    check("FW6-07-a2", "an open episode with a record that is ALSO not stored: the reason does not name the record, so the long suffix stays", lambda: dl.get("restart_status").endswith("; an R1 record is not stored yet or a request is waiting: a restart LOSES it"))
    dk, ck = mk(T_0800)
    dk.press("stop_grid_charging")
    run(dk, ck, 40)
    dk.set_switch("restart_override_arm", True)
    dk.press("restart")
    check("FW6-07-a3", "a latch whose record IS stored keeps the old words", lambda: dk.get("restart_status").endswith("the boot path re-opens it from the durable markers"))


SECTIONS.append((section_d, 'FW6-07: the override text'))


for fn_, name_ in SECTIONS:
    try:
        fn_()
    except Exception as e:  # noqa: BLE001 - a section that cannot run on an older simulator is one failure, not a crash of the suite
        FAILURES.append(f"{name_} [section aborted: {type(e).__name__}: {str(e)[:80]}]")
        print("FAIL", name_, "[section aborted: %s: %s]" % (type(e).__name__, str(e)[:80]))

print()
print("FAILED %d" % len(FAILURES) if FAILURES else "ALL PASS")
for f_ in FAILURES[:60]:
    print("  -", f_[:160])
if FAILURES:   # the shape registry/tests/test_offline_suite_exit_codes.py proves
    sys.exit(1)
