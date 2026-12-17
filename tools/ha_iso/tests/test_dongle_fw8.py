"""Offline tests of the simulated dongle's port of firmware lane round 8 (FW8: the part J review fix V3-01 of dev/v1-rc bb0a4f34, REVIEW_J_FIRMWARE.md): no Home Assistant.

The simulator is a PORT of firmware/include/ecco_r1_runtime.h, so every golden vector here is one the firmware lane MEASURED on the real C++ (registry/tests/r1_runtime_harness.cpp scenario s_fw8_stale_discharge). Each check is
labelled with the item it proves; every one FAILS against the simulator of the earlier round (a check that raises counts as a failure, so the suite also runs against an older simulator folder: set ECCO_SIM_DIR, and
ECCO_SIM_REGISTRY for the older registry/).

  FW8-01  the battery's discharge is not counted for the re-tick of a tickable slot only on the slot times of the step's own fresh read (the baseline) and a cache that shows the saved profile's times (the recovery manager);
          a cache that is behind the inverter's registers (the display moved a slot less than 90 s ago) leaves the rule of any other slot: the battery covering the house counts, the whole old test applies

Not ported (PORT_BASIS.json not_ported): FW8-02 (a branch of the Dump restore script, which the simulator does not run: one unconditional step).

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_fw8.py   (ECCO_SIM_REGISTRY: another source's registry/; ECCO_SIM_DIR: another simulator folder, for the failing-before evidence)
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import types
from pathlib import Path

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
ROWS = json.loads((SIM / "entities.json").read_text(encoding="utf-8"))["entities"]
MID = 1_799_971_200.0           # 2027-01-15 00:00:00 UTC
T_0800 = MID + 8 * 3600
BEHIND = [1400, 1500, 1600, 1700, 1800, 1900]    # the poll cache is behind: slot 1 at 14:00 (6 h away: tickable) while the registers say 00:30 (the display moved it)
REGS = [30, 530, 800, 1600, 1900, 2330]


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


def mk(t=T_0800, scenario="normal_night"):
    c = Clk(t)
    d = model.Dongle(ROWS, clock=c, scenario=scenario)
    run(d, c, 130)
    return d, c


def owe(d, due_in_s=-400):
    """the planned stop cleared slot 1 (the profile ticks it) and owes it back, due `due_in_s` seconds from now (negative: already due)"""
    d.live.source[0] = 0
    d.planned = S.seal_planned(S.PlannedStopRecordV1(state=S.PSS_OWED, owed_mask=1, reason=1, not_before_epoch=d.epoch() + due_in_s))
    d.planned_since_ms = d.up_ms()


def cover(d, house_w, cover_w):
    """the evening case: the battery covers cover_w watts of the house load: the CT reads (house - cover), the battery output power reads +cover"""
    d._apply_flag("house_w", house_w)
    d._apply_flag("battery_cover_w", cover_w)


SECTIONS = []


def section_a():
    print("== FW8-01: the discharge of a tickable slot is not counted on a cache that is behind the registers")
    # the baseline re-tick of an owed planned stop at 08:00 UTC; slot 1 (00:30 to 05:30 by the registers) ended 2.5 h ago and is tickable; the battery covers 4 kW of a 4.5 kW house (the CT reads 500 W)
    d, c = mk()
    owe(d)
    cover(d, 4500, 4000)
    d.cache_times = list(BEHIND)
    d.live.times = list(REGS)
    run(d, c, 6)
    check("FW8-01-a1", "the setting: the cache shows other slot times than the registers, slot 1 is tickable by the cache, the inverter clock was read, the battery covers 4 kW (CT 500 W, battery output +4000 W)",
          lambda: d.inverter_clock_fresh() and d.slot_times_cache() != list(d.live.times) and (d.tickable_mask & 1) == 1 and d.latest_w == 500 and d.batt_discharge_w() == 4000)
    run(d, c, 80)
    check("FW8-01-a2", "the baseline re-tick with a cache that differs from the registers is HELD (500 + 4000 + 8985 + 500 > 11000: the discharge counts, the whole old test), nothing written, the stop stays owed (on bb0a4f34: written at once)",
          lambda: d.live.source[0] & 1 == 0 and d.planned.state == S.PSS_OWED)
    d.cache_times = None
    run(d, c, 130)
    check("FW8-01-a3", "... and it is written within the next minutes once the cache shows the registers (the next poll): the discharge is not counted again and the idle shortcut applies", lambda: d.live.source[0] & 1 == 1 and d.planned.state != S.PSS_OWED)
    dc, cc = mk()
    owe(dc)
    cover(dc, 4500, 4000)
    run(dc, cc, 66)
    check("FW8-01-a4", "control: a cache that shows the registers: the baseline re-tick with the battery covering 4 kW completes (FW5-01 and VF-01 stay fixed)", lambda: dc.live.source[0] & 1 == 1 and dc.planned.state != S.PSS_OWED)
    dn, cn = mk()
    owe(dn)
    cover(dn, 1500, 1000)
    dn.cache_times = list(BEHIND)
    dn.live.times = list(REGS)
    run(dn, cn, 90)
    check("FW8-01-a5", "with the cache behind and a small discharge (500 W import + 1000 W battery + 8985 W + 500 W = 10985 W) the old test passes: the tick is made (the shortcut is off, the test is the whole old one)", lambda: dn.live.source[0] & 1 == 1)
    # the recovery manager: the environment states the slot-times fact for a cache that shows the saved profile's times, whatever the inverter clock did
    dr, cr = mk()
    check("FW8-01-b1", "the environment states the slot-times fact and the clock view with the clock read and a cache that shows the saved profile's times", lambda: dr.r1_env().times_view_ok is True and dr.r1_env().clock_view_ok is True)
    dr.cache_times = [30, 530, 800, 1600, 1900, 2331]
    check("FW8-01-b2", "... and neither for a cache that differs from the profile's times in one slot", lambda: dr.r1_env().times_view_ok is False and dr.r1_env().clock_view_ok is False)
    dr.cache_times = None
    dr._apply_flag("inverter_clock_frozen", True)
    run(dr, cr, 100)
    check("FW8-01-b3", "... and with the inverter clock not read the slot-times fact stays true while the clock view is false (the discharge term does not depend on the clock)",
          lambda: not dr.inverter_clock_fresh() and dr.r1_env().times_view_ok is True and dr.r1_env().clock_view_ok is False)
    # the gate of the recovery manager's own evaluation (the model of the firmware's urm_gate_eval)
    um = U.UrmMachine()
    um.live.r230 = 185
    us = U.UrmStep(kind=U.US_WRITE, gated=True, raise_kind=G.RK_RETICK_SOURCE, slot=1, live_a=185)
    ue = U.UrmEnv(bus_free=True, ct_fresh=True, ownership_ok=True, import_latest_w=0, import_mean30_w=0, batt_ok=True, batt_discharge_w=4000, tickable_mask=0x01)
    ok_fresh = U.urm_gate_eval(um, us, ue).decision == G.GD_ALLOW
    ue.times_view_ok = False
    stale = U.urm_gate_eval(um, us, ue)
    check("FW8-01-c1", "the model's gate evaluation: a re-tick of slot 1 with the battery covering 4000 W is ALLOWED when the cache shows the profile's times and HELD (R_RAISE_NO_HEADROOM) when it does not",
          lambda: ok_fresh and stale.decision == G.GD_HOLD and stale.reason == K.REASON_R1_BY_NAME["R_RAISE_NO_HEADROOM"])


SECTIONS.append((section_a, 'FW8-01: the discharge of a tickable slot'))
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
