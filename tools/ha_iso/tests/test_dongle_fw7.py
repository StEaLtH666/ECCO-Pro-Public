"""Offline tests of the simulated dongle's port of firmware lane round 7 (FW7: the part I review fixes of dev/v1-rc e58d858, REVIEW_I_FIRMWARE.md): no Home Assistant.

The simulator is a PORT of firmware/include/ecco_r1_runtime.h, so every golden vector here is one the firmware lane MEASURED on the real C++ (registry/tests/r1_runtime_harness.cpp scenarios s_fw7_*). Each check is labelled with
the item it proves; every one FAILS against the simulator of the earlier round (a check that raises counts as a failure, so the suite also runs against an older simulator folder: set ECCO_SIM_DIR, and ECCO_SIM_REGISTRY for
the older registry/).

  FW7-03  the idle shortcut of the re-tick (the planned charge is not judged against the house load of this moment) needs the slot start times of the step's own fresh read to be the ones the poll cache showed
          (the baseline) and the cache to show the saved profile's times (the recovery manager): a cache that is behind the inverter's registers (the display moved a slot less than 90 s ago) gives the whole test
  FW7-04  a read of the inverter clock is a view only under the UTC offset of the dongle's clock it was taken under (a DST step drops it for the rest of the 90 s)

Not ported (PORT_BASIS.json not_ported): FW7-01 and FW7-02 (branches of the Dump restore script, which the simulator does not run: one unconditional step).

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_fw7.py   (ECCO_SIM_REGISTRY: another source's registry/; ECCO_SIM_DIR: another simulator folder, for the failing-before evidence)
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
    print("== FW7-03: the idle shortcut needs the slot times of the step's own fresh read")
    # the baseline re-tick of an owed planned stop at 08:00 UTC; slot 1 (00:30 to 05:30) ended 2.5 h ago and is tickable
    d, c = mk(T_0800)
    owe(d)
    d._apply_flag("house_w", 2500)
    d.cache_times = [1400, 1500, 1600, 1700, 1800, 1900]       # the poll cache is behind: it shows slot 1 at 14:00 (6 h away: tickable) but the registers say 00:30 (the display moved it)
    d.live.times = [30, 530, 800, 1600, 1900, 2330]
    run(d, c, 6)
    check("FW7-03-a1", "the setting: the cache shows slots that do not match the registers, slot 1 is tickable by the cache, the inverter's own clock was read", lambda: d.inverter_clock_fresh() and d.slot_times_cache() != list(d.live.times) and (d.tickable_mask & 1) == 1)
    run(d, c, 80)
    check("FW7-03-a2", "the baseline re-tick at 2500 W with a cache that differs from the registers is HELD (2500 + 8985 + 500 > 11000: the whole old test), nothing written, the stop stays owed (on e58d858 it was written at once)", lambda: d.live.source[0] & 1 == 0 and d.planned.state == S.PSS_OWED)
    d.cache_times = None
    run(d, c, 120)
    check("FW7-03-a3", "... and it is written within the next minutes once the cache shows the registers (the next poll)", lambda: d.live.source[0] & 1 == 1 and d.planned.state != S.PSS_OWED)
    dq, cq = mk(T_0800)
    owe(dq)
    dq._apply_flag("house_w", 1200)
    dq.cache_times = [1400, 1500, 1600, 1700, 1800, 1900]
    dq.live.times = [30, 530, 800, 1600, 1900, 2330]
    run(dq, cq, 90)
    check("FW7-03-a4", "with the cache behind the registers and a house import of 1200 W the old test passes (1200 + 8985 + 500 <= 11000): the tick is made (as before FW6: the shortcut is off, the test is the old one)", lambda: dq.live.source[0] & 1 == 1)
    de, ce = mk(T_0800)
    owe(de)
    de._apply_flag("house_w", 2500)
    run(de, ce, 80)
    check("FW7-03-a5", "control: a cache that shows the registers: the baseline re-tick at 2500 W completes (VF-01 stays fixed)", lambda: de.live.source[0] & 1 == 1 and de.planned.state != S.PSS_OWED)
    # the recovery manager: the environment states the view only for a cache that shows the saved profile's times
    dr, cr = mk(T_0800)
    check("FW7-03-b1", "the environment states the clock view with the clock read and a cache that shows the saved profile's times", lambda: dr.r1_env().clock_view_ok is True)
    dr.cache_times = [30, 530, 800, 1600, 1900, 2331]
    check("FW7-03-b2", "... and not for a cache that differs from the profile's times in one slot", lambda: dr.r1_env().clock_view_ok is False)
    dr.cache_times = None
    dr._apply_flag("inverter_clock_frozen", True)
    run(dr, cr, 100)
    check("FW7-03-b3", "... nor when the inverter clock was not read (the FW6 condition stays)", lambda: not dr.inverter_clock_fresh() and dr.r1_env().clock_view_ok is False)


SECTIONS.append((section_a, 'FW7-03: the idle re-tick needs fresh slot times'))


def section_b():
    print("== FW7-04: a read of the inverter clock is a view only under the offset it was taken under")
    d, c = mk(T_0800)
    check("FW7-04-a1", "the setting: the inverter clock was read (fresh) under the dongle's UTC offset of 0", lambda: d.inverter_clock_fresh() and d.inv_clock["off_s"] == 0)
    d.utc_offset_s = 3600          # the spring DST step: the dongle's local time jumped an hour, the inverter did not follow
    check("FW7-04-a2", "after a step of the dongle's UTC offset the read, although only seconds old, is NOT fresh (on e58d858 it stayed fresh for the rest of the 90 s)", lambda: not d.inverter_clock_fresh())
    run(d, c, 70)
    check("FW7-04-a3", "... the next read (every 60 s) is taken under the new offset and is fresh again", lambda: d.inverter_clock_fresh() and d.inv_clock["off_s"] == 3600)
    dg, cg = world(90)
    dg.utc_offset_s = 3600
    dg.set_switch("manual_configuration_write_enable", True)
    check("FW7-04-b1", "the manual Sync guard after the step: the clock cannot be shown to agree, so a sync that leaves a Grid slot live is refused (SH_CLOCK_UNKNOWN)", lambda: dg.sync_plan(dg.inverter_clock_fresh(), dg.inv_clock["diff_s"])[0] == r1m.SH_CLOCK_UNKNOWN)


SECTIONS.append((section_b, 'FW7-04: the DST step'))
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
