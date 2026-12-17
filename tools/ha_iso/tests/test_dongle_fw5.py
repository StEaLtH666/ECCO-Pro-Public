"""Offline tests of the simulated dongle's port of firmware lane round 5 (FW5: the part G review fixes of dev/v1-rc 1ac5070, REVIEW_G_FIRMWARE.md): no Home Assistant.

The simulator is a PORT of firmware/include/ecco_r1_runtime.h (and the YAML lambdas), so every golden vector here is one the firmware lane MEASURED on the real C++ (registry/tests/r1_runtime_harness.cpp, scenarios s_fw5_*;
registry/tests/test_urm_core.py S1c, S1d). Each check is labelled with the item it proves; every one FAILS against the simulator of 9a8ef71 (a check that raises counts as a failure, so the suite also runs against an
older simulator folder: set ECCO_SIM_DIR).

  FW5-01  the battery discharge is not counted for the re-tick of a slot that is not running (the baseline re-tick with the battery covering the house)
  FW5-02  readiness needs two completed polls after EVERY ECCO write
  FW5-03  the mode guard judges the slot after the apply too; a mode other than None is refused on every slot
  FW5-04  the sentence of the recovery states is 117 characters
  FW5-05  every Free Power grant keeps the room of a reduced grant; FW5-12 the REDUCED event line is whole
  FW5-07  a frozen battery reading is not known; the discharge is the larger of the latest sample and the 30 s mean
  FW5-08  an unstored record is BUSY until its commit fails; the override says that a restart LOSES it
  FW5-11  the manual sync refusal says that the automatic clock correction can still change the clock
  FW5-13  the tickable mask takes the inverter's own clock into account

Not ported (the simulator's restores are one unconditional step: PORT_BASIS.json not_ported): the Dump end raise that counts the discharge (FW5-06) and the slot model of the Free Power and Dump restores (FW5-13).

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_fw5.py   (ECCO_SIM_REGISTRY: another source's registry/; ECCO_SIM_DIR: another simulator folder, for the failing-before evidence)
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
SH_WOULD_RUN, SH_CLOCK_UNKNOWN, SH_TABLE_UNKNOWN = (getattr(r1m, n, v) for n, v in (("SH_WOULD_RUN", 3), ("SH_CLOCK_UNKNOWN", 2), ("SH_TABLE_UNKNOWN", 1)))   # [CODE enum SyncHold] (an older simulator lacks the names)
EDITOR_MODE_OUTSIDE = getattr(r1m, "EDITOR_MODE_OUTSIDE", 126)                                                                                         # [CODE kEditorModeOutside, FW5-03]
EDITOR_MODE_CHANGE = getattr(r1m, "EDITOR_MODE_CHANGE", 127)                                                                                           # [CODE kEditorModeChange]
ROWS = json.loads((SIM / "entities.json").read_text(encoding="utf-8"))["entities"]
MID = 1_799_971_200.0           # 2027-01-15 00:00:00 UTC
T_0300 = MID + 3 * 3600
T_0800 = MID + 8 * 3600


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
    """the table of the host harness' editor_world at minute:second UTC: slots start 01:00, 02:00 .. 06:00, only slot 1 has a Grid source (when grid_slot), register 232 bit 0 set, 3000 W on every slot, targets
    80 and 5, register 230 at 185 A, every displayed mode 'None' (mode bits 0). The CT is fresh (130 s of ticks end at the wanted time)."""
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


def discharge(d, w):
    """the battery covers w watts of the house load (the evening case): the CT reads (house - w), the battery output power reads +w."""
    d.house_w = max(d.house_w, w + 1000)
    d.batt_cover_w = w


def hold(d, slot, start, end, power, soc, src_grid, grid_enable=True, mode=-1):
    return d.editor_hold(slot, start, end, power, soc, src_grid, grid_enable, mode)


def held(d, *a, **k):
    return hold(d, *a, **k)[0]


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


def T(fn):
    """a set-up step that touches state of the ported simulator only (an older simulator lacks it: the checks that follow then fail instead of the suite crashing)"""
    try:
        fn()
    except Exception:  # noqa: BLE001
        pass


SECTIONS = []


def section_a():
    print("== FW5-01: a re-tick of a slot that is not running does not count the battery")
    d, c = mk(T_0800)
    d.live.source[0] = 0                                          # the planned stop cleared slot 1 (the profile ticks it); slot 1 (00:30 to 05:30) ended 2.5 h ago: tickable
    d.planned = S.seal_planned(S.PlannedStopRecordV1(state=S.PSS_OWED, owed_mask=1, reason=1, not_before_epoch=d.epoch() - 400))     # due 400 s ago (slot end + 300 s)
    d.planned_since_ms = d.up_ms()
    d._apply_flag("house_w", 4500)
    T(lambda: d._apply_flag("battery_cover_w", 4000))
    run(d, c, 6)
    check("FW5-01-a1", "the battery covers 4 kW of a 4.5 kW house (the CT reads 500 W, the battery output power +4000 W): the setting is the evening case",
        lambda: d.latest_w == 500 and d.get("ecco_battery_output_power") == 4000 and (d.tickable_mask & 1) != 0)
    run(d, c, 60)
    check("FW5-01-a2", "the baseline re-tick of the owed planned stop is written and the planned stop is no longer owed (a held re-tick kept it owed and the next Gentle START was refused)",
        lambda: d.live.source[0] & 1 == 1 and d.planned.state != S.PSS_OWED)
    dg, cg = mk(T_0800)
    est(dg, 0)
    discharge(dg, 4000)
    gi = dg.gate_in(kind=G.RK_RETICK_SOURCE, live_a=185, target_a=185, ct_fresh=True, bus_quiet=True, ownership_ok=True, import_latest_w=0, import_mean30_w=0, grid_active=True)
    check("FW5-01-a3", "the gate input of a re-tick of a slot that RUNS now (the default rule) counts the discharge (0 + 4000 + 8985 + 500 > 11000: HOLD); stated idle (DR_NEVER) it does not (ALLOW)",
        lambda: G.gate_decide(gi).decision == G.GD_HOLD and G.gate_decide(dg.gate_in(kind=G.RK_RETICK_SOURCE, discharge_rule=G.DR_NEVER, live_a=185, target_a=185, ct_fresh=True, bus_quiet=True, ownership_ok=True,
                                                                                    import_latest_w=0, import_mean30_w=0, grid_active=True)).decision == G.GD_ALLOW)


SECTIONS.append((section_a, 'FW5-01: the re-tick of a slot that is not running'))


def section_b():
    print("== FW5-02: readiness waits for two polls after every write")
    d, c = mk(T_0800)
    d.press("stop_grid_charging")
    run(d, c, 700)                                   # supervised for more than 10 minutes, the episode is held
    d.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {d.profile.generation}"})
    run(d, c, 12)
    check("FW5-02-a1", "the restore re-ticked slot 1 and verified (the live registers equal the saved profile); the write is not in the poll cache yet", lambda: d.live.source[0] == 1 and d.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED") and d.cache_dirty)
    check("FW5-02-a2", "readiness does NOT read READY right after a write (RESULT_NOT_VERIFIED: the cache is not believed for two polls; on 9a8ef71 it read READY at once)", lambda: "RESULT_NOT_VERIFIED" in d.r1_readiness_text().split(","))
    r = d.service("recovery_execute", {"action": "REACTIVATE", "target_id": "", "confirmation": f"REACTIVATE {d.urm.rec.event_seq}"})
    check("FW5-02-a3", "REACTIVATE is refused while the poll cache is not believed (NOT_READY), the latch stays", lambda: not r["ok"] and U.urm_latch(d.urm))
    run(d, c, 130)
    check("FW5-02-a4", "two polls later the cache is believed again and the readiness reads READY", lambda: not d.cache_dirty and d.r1_readiness_text() == "READY")


SECTIONS.append((section_b, 'FW5-02: readiness and the polls'))


def section_c():
    print("== FW5-03 / FW5-04: the mode guard and the sentence of the recovery states")
    dx, cx = world(90)
    est(dx, 100)
    dx.live.times[1] = 120
    check("FW5-03-a1", "the slot is judged AFTER the apply: slot 1 (01:00 to 01:20, ended 10 minutes ago) given the end 02:00 runs after it: a mode change is refused with the live-slot reason", lambda: hold(dx, 0, 100, 200, 3000, 80, False, True, 0x04) == (True, EDITOR_MODE_CHANGE, False))
    dm, cm = world(90)
    est(dm, 100)
    check("FW5-03-a2", "the mode Charge on slot 5 (05:00, does not run before or after) is refused with its own reason: it leaves the saved profile's domain", lambda: hold(dm, 4, 500, 600, 3000, 80, False, True, 0x10) == (True, EDITOR_MODE_OUTSIDE, False))
    check("FW5-03-a3", "... the text says so within 119 characters and keeps 'nothing written'", lambda: (lambda t: t.isascii() and len(t) <= 119 and "outside the saved profile" in t and "nothing written" in t)(dm.editor_hold_text(EDITOR_MODE_OUTSIDE)))
    check("FW5-03-a4", "mode None stays None on that slot: free", lambda: not held(dm, 4, 500, 600, 3000, 80, False, True, 0x00))
    dl, cl = world(90)
    stage(dl, 1, target_soc=40)
    d2, c2 = mk(T_0800)
    d2.press("stop_grid_charging")
    run(d2, c2, 40)
    stage(d2, 1, target_soc=40)
    txt = apply(d2, 1)
    check("FW5-04-a1", "under the latch the editor says why in at most 119 characters (it was 165: Home Assistant keeps 120 and cut 'nothing written'); FW6-05 changed the sentence deliberately (see test_dongle_fw6)", lambda: txt == "REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait" and len(txt) <= 119)


SECTIONS.append((section_c, 'FW5-03 / FW5-04: modes and the recovery sentence'))


def section_d():
    print("== FW5-05 / FW5-12: every Free Power grant keeps the same room; the event line is whole")
    d, c = mk()
    est(d, 0)

    def plan_at(house, volts=51.2, req=8000.0):
        est(d, house)
        p = d.fp_start_plan(req, volts)
        return p["watts"], p["amps"], p["reduced"]

    check("FW5-05-a1", "house 1154 W: as asked (156 A); 1155 W: 7900 W (154 A); 2154 W and 2155 W: the SAME 7000 W (137 A)", lambda: plan_at(1154) == (8000, 156, False) and plan_at(1155) == (7900, 154, True) and plan_at(2154) == (7000, 137, True) == plan_at(2155))
    check("FW5-05-a2", "an unusable battery voltage (185 A = 8985 W AC): as asked up to 515 W of house import, nothing fits at 516 W", lambda: plan_at(515, 0.0) == (8000, 185, False) and plan_at(516, 0.0)[0] == 0)
    dd, cc = mk()
    dd._apply_flag("house_w", 5000)
    run(dd, cc, 40)
    dd.set_number("free_power_max_charge_power", 8000)
    dd.set_switch("free_power_write_enable", True)
    dd.press("start_free_power_charge_now")
    ev = dd.last_event_text
    check("FW5-12-a1", "the REDUCED event line ends with the whole sentence, within 200 characters (the last words were cut)", lambda: ev.endswith("1500 W kept for a load rise") and len(ev) <= 200 and ";r=FREE_POWER_REDUCED;" in ev)


SECTIONS.append((section_d, 'FW5-05 / FW5-12: Free Power'))


def section_e():
    print("== FW5-07: the battery reading is frozen / the 30 s mean")
    d, c = world(90, grid_slot=False)
    est(d, 0)
    discharge(d, 0)
    d.batt_mode = "frozen"
    check("FW5-07-a1", "a FROZEN battery reading is not known: the START of the running slot is held with R_RAISE_CT_UNTRUSTED", lambda: hold(d, 0, 100, 200, 3000, 80, True) == (True, G.R_RAISE_CT_UNTRUSTED, False))
    d.batt_mode = "normal"
    check("FW5-07-a2", "... and with a normal reading it is allowed (positive control)", lambda: not held(d, 0, 100, 200, 3000, 80, True))
    dm, cm = world(90, grid_slot=False)
    est(dm, 0)
    d_ = dm
    d_.house_w = 5000
    T(lambda: d_._apply_flag("battery_cover_w", 4000))
    run(dm, cm, 40)
    T(lambda: d_._apply_flag("battery_cover_w", 0))
    d_.house_w = 1000
    run(dm, cm, 1)
    est(dm, 0)
    check("FW5-07-b1", "right after the battery stopped covering 4 kW (the latest sample 0 W, the 30 s mean about 4 kW) a START is HELD by the mean", lambda: dm.batt_discharge_w() == 0 and dm.batt_discharge_est() > 3000 and held(dm, 0, 100, 200, 3000, 80, True))
    run(dm, cm, 35)
    est(dm, 0)
    check("FW5-07-b2", "... and 35 s later the mean has run down: allowed", lambda: dm.batt_discharge_est() == 0 and not held(dm, 0, 100, 200, 3000, 80, True))


SECTIONS.append((section_e, 'FW5-07: the battery reading'))


def section_f():
    print("== FW5-08 / FW5-11 / FW5-13: the census, the sync text, the tickable mask")
    d, c = mk(T_0800)
    d.urm.commit_owed = True
    check("FW5-08-a1", "an R1 record that is owed and has not failed is BUSY (it is being stored): Safe To Flash off, the armed Restart is refused as never overridable", lambda: d.census() == ("an R1 record is being stored", True))
    d.urm.commit_failed = True
    check("FW5-08-a2", "once its commit FAILED it is OWED, and a restart LOSES it", lambda: d.census() == ("an R1 record is not stored yet", False) and d.census_loses())
    d.set_switch("restart_override_arm", True)
    d.press("restart")
    check("FW5-08-a3", "the armed Restart overrides it and says that the restart LOSES the record (not that the boot path re-opens it)", lambda: d.get("restart_status") == "RESTARTING (override) - an R1 record is not stored yet; a restart LOSES it")   # FW6-07 changed this deliberately: the suffix repeated the clause the reason already said (see test_dongle_fw6)
    dl, cl = mk(T_0800)
    dl.press("stop_grid_charging")
    run(dl, cl, 40)
    dl.set_switch("restart_override_arm", True)
    dl.press("restart")
    check("FW5-08-a4", "a latch whose record IS stored keeps the old words (the boot path re-opens it from the durable markers)", lambda: dl.get("restart_status").endswith("the boot path re-opens it from the durable markers") and not dl.census_loses())
    check("FW5-11-a1", "the would-run sync text says that the automatic clock correction can still change the clock (all six slots named: 200 characters at most, the pointer last)",
        lambda: (lambda t: len(t) <= 200 and "Automatic clock correction can still change it" in t and t.endswith("the guarded start") and "slot 1,2,3,4,5,6," in t)(dl.manual_clock_sync_hold_text(SH_WOULD_RUN, 0x3F)))
    dv, cv = world(30)                               # 00:30 by the NTP time: slot 1 (01:00) starts in 30 minutes: tickable
    T(lambda: dv.slot_facts())
    base = dv.tickable_mask
    T(lambda: dv.inv_clock.update(have=True, ms=dv.up_ms(), diff_s=2700))          # the inverter reads 01:15: slot 1 RUNS there
    T(lambda: dv.slot_facts())
    check("FW5-13-a1", "the tickable mask takes the inverter's own clock into account: it reads 01:15, slot 1 runs there: NOT tickable although the NTP time says it starts in 30 minutes", lambda: (base & 1) == 1 and (dv.tickable_mask & 1) == 0)
    T(lambda: dv.inv_clock.update(have=True, ms=dv.up_ms(), diff_s=0))
    T(lambda: dv.slot_facts())
    check("FW5-13-a2", "... and with the inverter clock in step it is (positive control)", lambda: (dv.tickable_mask & 1) == 1)


SECTIONS.append((section_f, 'FW5-08 / FW5-11 / FW5-13'))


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
