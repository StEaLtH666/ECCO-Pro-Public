"""Offline tests of the simulated dongle's port of firmware lane rounds 3 and 4 (FW3 and FW4, merged in dev/v1-rc 1ac5070; ported by lane SIMPORT, 15 Dec 2026): no Home Assistant.

The simulator is a PORT of firmware/include/ecco_r1_runtime.h (and the YAML lambdas), so every golden vector here is one the firmware lanes MEASURED on the real C++ (registry/tests/r1_runtime_harness.cpp,
scenarios s_fw3_sync_guard, s_fw4_battery_discharge, s_fw4_editor_chain, s_fw4_slot_model, s_fw4_mode_bits, s_fw4_fp_allowance, s_fw4_watch_blind, s_fw4_durable_lost_save, s_fw4_unowned_floor,
s_fw4_census, s_fw4_hold_reclass; FIXES_fw3.md and FIXES_fw4.md). Each check is labelled with the item it proves (FW3-a ... FW4-13); every one FAILS against the simulator of 1ac5070 (see SIMPORT.md): a check
that raises counts as a failure, so the suite also runs against an older simulator folder (set ECCO_SIM_DIR) and reports how many of its checks fail there.

  FW3     the MANUAL clock sync is refused when the new time would make a Grid charge slot run that is not running now (and fails closed); the automatic corrector is not a route of the button
  FW4-01  readiness needs the live match; an F4 run in a held episode that cleared a Grid bit sends the machine to one fresh read, and the match is believed two polls later
  FW4-02  the fresh battery discharge is counted by every step that starts or resumes grid charging; a missing or stale reading holds it
  FW4-03  the TOU editor judges every state of the apply's write order
  FW4-04/05  Free Power numbers: the larger of slot power and AC draw; a reduced grant keeps 1,000 W more room
  FW4-06  an active post-raise watch is an obligation (silent CT stops the charge); a frozen CT is no measurement for any raise
  FW4-07  the safety census (Safe To Flash, Flash Readiness, the gated Restart)
  FW4-08  DURABLE_LOST alone does not refuse Review and Save
  FW4-10  ONE slot model: both sides of the 300 s margin, the inverter's own clock, register 230 of the cache two polls after a write
  FW4-11  a mode change on a slot that could be running is refused
  FW4-13  the unowned protective floor of register 230 refuses the Save

Run: python -I -B -X utf8 tools/ha_iso/tests/test_dongle_fw4.py   (ECCO_SIM_REGISTRY: another source's registry/; ECCO_SIM_DIR: another simulator folder, for the failing-before evidence)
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

# ======================================================================================================================================================
# FW3: the MANUAL Sync Inverter Clock guard [CODE r1_sync_plan, r1_sync_hold, r1_sync_hold_text, r1_note_inverter_clock; s_fw3_sync_guard]
# ======================================================================================================================================================
def section_0():
    print("== FW3: the manual clock sync guard")
    d, c = world(90)


    def sync_at(minute, second, diff, read=True):
        c.t = MID + minute * 60 + second
        T(lambda: d.inv_clock.update(have=bool(read), ms=d.up_ms(), diff_s=diff))
        return d.manual_clock_sync_hold()


    ev0 = d.ev_seq
    check("FW3-a1", "the NTP time is 01:30:00 and slot 1 (01:00-02:00, Grid) runs; an inverter that agrees (0 s) or is a few seconds out: the same Grid slot runs before and after: ALLOWED, no event line",
        lambda: not sync_at(90, 0, 0) and not sync_at(90, 0, 20) and not sync_at(90, 0, -20) and d.ev_seq == ev0 and not d.sync["held"])
    check("FW3-a2", "golden: the inverter is an hour BEHIND (00:30, slot 1 starts in 30 min): the sync would make slot 1 run: REFUSED, reason WOULD_RUN, slot 1 named",
        lambda: sync_at(90, 0, -3600) and d.sync == {"held": True, "reason": SH_WOULD_RUN, "slots": 1})
    check("FW3-a3", "... the refusal is ONE event line: kind SYNC, reason GRID_SLOT_WOULD_RUN, result REFUSED, the offset and 'nothing written'",
        lambda: d.ev_seq == ev0 + 1 and ";k=SYNC;r=GRID_SLOT_WOULD_RUN;x=REFUSED;d=a manual clock sync that would make Grid slot 1 run was refused (offset -3600 s); nothing written" in d.last_event_text)
    check("FW3-a4", "golden margin on the inverter's side: 01:00:00 (offset -1800), 00:59:59 (-1801) and exactly 300 s before the start 00:55:00 (-2100) are live before: ALLOWED",
        lambda: not sync_at(90, 0, -1800) and not sync_at(90, 0, -1801) and not sync_at(90, 0, -2100))
    check("FW3-a5", "golden: 00:54:59 (offset -2101, 301 s before the start) is not live before: REFUSED, slot 1",
        lambda: sync_at(90, 0, -2101) and d.sync["reason"] == SH_WOULD_RUN and d.sync["slots"] == 1)
    check("FW3-a6", "the end of the slot on the inverter's side: +1799 s (01:59:59) still runs slot 1: ALLOWED; +1800 s (02:00:00, slot 2 has no Grid source): REFUSED, slot 1",
        lambda: not sync_at(90, 0, 1799) and sync_at(90, 0, 1800) and d.sync["slots"] == 1)
    check("FW3-a7", "an inverter two hours ahead, 12 hours behind or exactly 12 hours out is refused too",
        lambda: sync_at(90, 0, 7200) and sync_at(90, 0, -43200) and sync_at(90, 0, 43200))
    check("FW3-b1", "the corrected time 12:00 has no Grid slot: ALLOWED whatever the inverter shows (also inside the Grid slot: the sync only STOPS it) and with an inverter clock never read",
        lambda: not sync_at(720, 0, -39000) and not sync_at(720, 0, -39600) and not sync_at(720, 0, 0, read=False))
    check("FW3-b2", "... the same for the corrected time 02:30 (slot 2 is not a Grid slot) with the inverter inside slot 1; no event line for an allowed sync",
        lambda: (lambda n: not sync_at(150, 0, -4200) and d.ev_seq == n)(d.ev_seq))
    check("FW3-b3", "golden margin on the NTP side: the corrected time 00:54:59 (301 s before the start) is not live after: ALLOWED even with an inverter clock never read",
        lambda: not sync_at(54, 59, 0, read=False) and not sync_at(54, 59, -3000, read=False))
    check("FW3-b4", "... 00:55:00 (exactly 300 s) is live after: an inverter clock NEVER read refuses (CLOCK_UNKNOWN, slot 1 named)",
        lambda: sync_at(55, 0, 0, read=False) and d.sync["reason"] == SH_CLOCK_UNKNOWN and d.sync["slots"] == 1)
    check("FW3-b5", "... with an inverter that agrees (0) the same time is ALLOWED (nothing changes), with one an hour behind it is REFUSED (WOULD_RUN)",
        lambda: not sync_at(55, 0, 0) and sync_at(55, 0, -3600) and d.sync["reason"] == SH_WOULD_RUN)
    c.t = MID + 5400
    T(lambda: d.inv_clock.update(have=True, ms=d.up_ms(), diff_s=0))
    check("FW3-c1", "the inverter clock reading is fresh for 90 s (inclusive), 90.001 s old it is not",
        lambda: (d.inv_clock.update(ms=d.up_ms() - 90000) or d.inverter_clock_fresh()) and (d.inv_clock.update(ms=d.up_ms() - 90001) or not d.inverter_clock_fresh()))
    check("FW3-c2", "a reading taken after the last tick is not old: up to 5 s ahead (inclusive), not 5.001 s",
        lambda: (d.inv_clock.update(ms=d.up_ms() + 5000) or d.inverter_clock_fresh()) and (d.inv_clock.update(ms=d.up_ms() + 5001) or not d.inverter_clock_fresh()))
    check("FW3-c3", "an offset beyond 12 hours is not a clock reading (43200 s is the largest); a reading never taken (uptime 0), reported invalid or withdrawn is not usable",
        lambda: (d.inv_clock.update(ms=d.up_ms(), diff_s=43200) or d.inverter_clock_fresh()) and (d.inv_clock.update(diff_s=43201) or not d.inverter_clock_fresh())
        and (d.inv_clock.update(diff_s=0, ms=0) or not d.inverter_clock_fresh()) and (d.note_inverter_clock(5) or d.inverter_clock_fresh()) and (d.note_inverter_clock_invalid() or not d.inverter_clock_fresh()))
    T(lambda: d.note_inverter_clock(0))
    d.clock_trusted = False
    check("FW3-d1", "fail closed: an untrusted clock (no slot table) refuses the sync (TABLE_UNKNOWN), with the table-unknown owner text",
        lambda: d.manual_clock_sync_hold() and d.sync["reason"] == SH_TABLE_UNKNOWN and "the inverter's charge schedule was not read in the last 90 s" in d.manual_clock_sync_hold_text(d.sync["reason"], 0))
    d.clock_trusted = True
    d.config_online = False
    check("FW3-d2", "... so does a stale configuration poll cache (configuration offline)", lambda: d.manual_clock_sync_hold() and d.sync["reason"] == SH_TABLE_UNKNOWN)
    d.config_online = True
    d.live.times[2] = 2500
    check("FW3-d3", "... and a slot time that is not an HHMM", lambda: d.manual_clock_sync_hold() and d.sync["reason"] == SH_TABLE_UNKNOWN)
    d.live.times[2] = 300
    d.live.r232 = 0
    c.t = MID + 5400
    T(lambda: d.inv_clock.update(have=True, ms=d.up_ms(), diff_s=-3600))
    check("FW3-d4", "register 232 bit 0 (the global grid charge enable) off: nothing can start, the sync is ALLOWED even with the inverter an hour behind", lambda: not d.manual_clock_sync_hold())
    d.live.r232 = 1
    def texts():
        return [d.manual_clock_sync_hold_text(r, 0b000101) for r in (SH_WOULD_RUN, SH_CLOCK_UNKNOWN, SH_TABLE_UNKNOWN)]

    check("FW3-d5", "the three owner texts are ASCII, at most 200 characters, start 'Manual sync REFUSED - ', say 'nothing written' and name the slots (1 and 3) in the WOULD_RUN one",
        lambda: all(t.isascii() and len(t) <= 200 and t.startswith("Manual sync REFUSED - ") and "nothing written" in t for t in texts()) and "grid charge slot 1,3, not running now" in texts()[0] and "Automatic clock correction can still change it" in texts()[0] and texts()[0].endswith("the guarded start"))   # FW5-11

    # the button itself: the owner's press
    d, c = world(90)
    d.clock_diff_s = -3600
    d.publish_clocks_now()
    v0, diff0 = d.verified_corrections, d.clock_diff_s
    d.press("sync_inverter_clock")
    t1 = d.get("last_correction_result")
    check("FW3-e1", "the press with the inverter an hour behind: Last Correction Result says why (REFUSED, slot 1, nothing written), nothing was corrected, no failure counted",
        lambda: t1.startswith("Manual sync REFUSED - it would start grid charge slot 1, not running now; nothing written") and "Automatic clock correction can still change it" in t1 and t1.isascii() and len(t1) <= 200
        and d.clock_diff_s == diff0 and d.verified_corrections == v0 and d.failed_corrections == 0)
    check("FW3-e2", "... the refusal mark was handed over once (a second look finds nothing held)", lambda: not d.sync["held"])
    d.clock_diff_s = 0
    d.publish_clocks_now()
    d.press("sync_inverter_clock")
    check("FW3-e3", "the press with an inverter that agrees corrects as before (verified, the counter rises)", lambda: d.get("last_correction_result") == "Verified - inverter clock matches NTP" and d.verified_corrections == v0 + 1)
    d.clock_diff_s = -3600
    T(lambda: d._apply_flag("inverter_clock_frozen", True))
    d.verified_corrections = v0
    run(d, c, 100)
    d.press("sync_inverter_clock")
    t2 = d.get("last_correction_result")
    check("FW3-e4", "no read of the inverter clock for over 90 s (the read stops arriving): the press is refused CLOCK_UNKNOWN ('the inverter clock was not read in the last 90 s'), nothing corrected",
        lambda: "the inverter clock was not read in the last 90 s" in t2 and t2.startswith("Manual sync REFUSED - ") and d.verified_corrections == v0)
    dl, cl = mk(scenario="gentle_lease_120")
    n0 = dl.ev_seq
    dl.press("sync_inverter_clock")
    check("FW3-e5", "N8: during a lease the press is refused with the lease text (not the guard's), no SYNC event; the clock difference is untouched",
        lambda: dl.get("last_correction_result").startswith("Manual sync REFUSED - a lease, an open obligation or the recovery latch is active") and dl.clock_diff_s == 3 and ";k=SYNC;" not in dl.last_event_text)
    dq, cq = mk()
    dq.press("stop_grid_charging")
    run(dq, cq, 30)
    dq.press("sync_inverter_clock")
    check("FW3-e6", "N8: under the recovery latch the press is refused with the same text", lambda: U.urm_latch(dq.urm) and dq.get("last_correction_result").startswith("Manual sync REFUSED - a lease, an open obligation or the recovery latch is active"))
    def sync_model(times, source, reg232, ntp_sod, diff):
        """an independent model of the guard (FIXES_fw3.md): a Grid slot is live at a time of day when it runs or starts within 300 s (a zero-length slot covers nothing and starts a day away); REFUSE when a Grid slot is
        live at the corrected time and was not live at the inverter's own time (the inverter clock was read)."""
        def live(t):
            m = 0
            for i in range(6):
                if not source[i] & 1:
                    continue
                s_, e_ = (times[i] // 100 * 60 + times[i] % 100) * 60, (times[(i + 1) % 6] // 100 * 60 + times[(i + 1) % 6] % 100) * 60
                inside = (e_ > s_ and s_ <= t < e_) or (e_ < s_ and (t >= s_ or t < e_))
                until = (s_ - t) % 86400 or 86400
                if inside or until <= 300:
                    m |= 1 << i
            return m
        if not reg232 & 1:
            return 0, 0
        after = live(ntp_sod)
        if not after:
            return 0, 0
        fresh = after & ~live((ntp_sod + diff) % 86400)
        return (3, fresh) if fresh else (0, 0)

    def sync_sweep():
        bad, n = [], 0
        dsw, csw = world(90)
        for times, source in (([100, 200, 300, 400, 500, 600], [1, 0, 0, 0, 0, 0]), ([2300, 30, 530, 1000, 1500, 1900], [1, 0, 0, 1, 0, 0]), ([100, 100, 300, 400, 500, 600], [1, 1, 2, 3, 0, 0])):
            dsw.live.times, dsw.live.source = list(times), list(source)
            for sod in range(0, 86400, 131):
                csw.t = MID + sod
                for diff in list(range(-43200, 43201, 887)) + [-2101, -2100, -1801, -1800, 0, 1799, 1800]:
                    dsw.inv_clock.update(have=True, ms=dsw.up_ms(), diff_s=diff)
                    got = dsw.sync_plan(True, diff)
                    want = sync_model(times, source, dsw.live.r232, sod, diff)
                    n += 1
                    if got != want:
                        bad.append((times, sod, diff, got, want))
        return n, bad[:3]

    n_sw, bad_sw = sync_sweep() if hasattr(r1m.R1Mixin, "sync_plan") else (0, ["no sync_plan"])
    check("FW3-g1", f"the property sweep of the guard ({n_sw} points: three tables incl. a Grid slot over midnight, two Grid slots, a zero-length slot and a Generator-only slot; NTP times every 131 s, offsets every 887 s and the margin edges) agrees with an independent model",
          lambda: n_sw > 50000 and not bad_sw)
    dread, cread = world(90)
    dread.clock_diff_s = -3600
    T(lambda: dread.press("read_inverter_clock"))
    check("FW3-f1", "the Read Inverter Clock button is a read NOW: the offset reaches the runtime at once (not at the next minute) and the sync guard then refuses",
          lambda: dread.inv_clock["diff_s"] == -3600 and dread.inverter_clock_fresh() and dread.manual_clock_sync_hold() and dread.sync["reason"] == SH_WOULD_RUN)
    check("FW3-e7", "the AUTOMATIC corrector is not changed: a clock difference set by the engine (what the automatic corrector would remove) is published without asking the guard",
        lambda: (lambda x: (x._apply_flag("clock_difference", 4000), x.publish_clocks_now(), x.get("clock_difference") == 4000 and not x.sync["held"])[-1])(world(90)[0]))


SECTIONS.append((section_0, 'FW3: the MANUAL Sync Inverter Clock guard [CODE r1_sync_plan, r1_sync_hold, r1_sync_hold_text, r1_note_inverter_clock; s_fw3_sync_guard]'))

# ======================================================================================================================================================
# FW4-02: the battery discharge counted by every step that starts or resumes grid charging [s_fw4_battery_discharge]
# ======================================================================================================================================================
def section_1():
    print("== FW4-02: the battery discharge")
    d, c = world(90, grid_slot=False)           # slot 1 runs with source None: ticking Grid is a START
    est(d, 0)
    discharge(d, 4000)
    check("FW4-02-a1", "ticking Grid on the running slot with the CT at 0 W and the battery covering 4 kW is HELD (the real import would be 4000 + 8985): reason no headroom, no watch owed",
        lambda: hold(d, 0, 100, 200, 3000, 80, True) == (True, G.R_RAISE_NO_HEADROOM, False))
    discharge(d, 1515)
    check("FW4-02-a2", "golden: at a discharge of 1515 W (0 + 1515 + 8985 + 500 = 11000) it is ALLOWED, the watch is owed", lambda: hold(d, 0, 100, 200, 3000, 80, True) == (False, 0, True))
    discharge(d, 1516)
    check("FW4-02-a3", "golden: at 1516 W it is HELD", lambda: held(d, 0, 100, 200, 3000, 80, True))
    discharge(d, 500)
    d.mean30_w, d.latest_w = 0, 1100
    check("FW4-02-a4", "the discharge is added to the latest sample as well as the mean: latest 1100 + 500 + 8985 + 500 is HELD (the mean alone would fit)", lambda: held(d, 0, 100, 200, 3000, 80, True))
    d.mean30_w, d.latest_w = 1100, 0
    check("FW4-02-a5", "... and to the mean: mean 1100 + 500 + 8985 + 500 is HELD", lambda: held(d, 0, 100, 200, 3000, 80, True))
    est(d, 1015)
    check("FW4-02-a6", "golden: 1015 W of import + 500 W of discharge + 8985 + 500 = 11000 fits; one more watt does not", lambda: not held(d, 0, 100, 200, 3000, 80, True) and (est(d, 1016) or held(d, 0, 100, 200, 3000, 80, True)))
    est(d, 0)
    discharge(d, 0)
    d.batt_mode = "stale"
    check("FW4-02-b1", "a stale battery reading HOLDS the start (fail closed, R_RAISE_CT_UNTRUSTED) even with plenty of room", lambda: hold(d, 0, 100, 200, 3000, 80, True) == (True, G.R_RAISE_CT_UNTRUSTED, False))
    check("FW4-02-b2", "... the owner text names the battery reading as well as the import reading", lambda: "import/battery not fresh" in d.editor_hold_text(G.R_RAISE_CT_UNTRUSTED))
    d.batt_mode = "unknown"
    check("FW4-02-b3", "no battery reading at all holds it too", lambda: hold(d, 0, 100, 200, 3000, 80, True)[1] == G.R_RAISE_CT_UNTRUSTED)
    check("FW4-02-b4", "a stop and a lowering are never held for it (Grid off, or the global enable off)", lambda: not held(d, 0, 100, 200, 3000, 80, False) and not held(d, 0, 100, 200, 3000, 80, True, False))
    d.batt_mode = "normal"
    dt, ct_ = world(90)                         # slot 1 runs with Grid, target 80
    est(dt, 0)
    discharge(dt, 4000)
    check("FW4-02-c1", "raising the target of the running Grid slot (charging may resume at the live current) counts the discharge too: HELD", lambda: hold(dt, 0, 100, 200, 3000, 100, True) == (True, G.R_RAISE_NO_HEADROOM, False))
    discharge(dt, 0)
    check("FW4-02-c2", "... and with the battery idle it is allowed at the same estimate", lambda: not held(dt, 0, 100, 200, 3000, 100, True))
    discharge(dt, 4000)
    est(dt, 5500)
    check("FW4-02-c3", "a POWER raise on a charge that already runs adds only its own difference (the battery is charging): 5500 + 5000 + 500 = 11000 is ALLOWED although the reading says 4000 W of discharge",
        lambda: not held(dt, 0, 100, 200, 8000, 80, True))
    dt.batt_mode = "stale"
    check("FW4-02-c4", "... and a stale battery reading does not hold a power raise", lambda: not held(dt, 0, 100, 200, 8000, 80, True))
    dt.batt_mode = "normal"
    dg, cg = world(90)
    est(dg, 1000)
    discharge(dg, 3000)


    def gate(dd, kind, live_a=185, grid_active=True, target_a=185):
        g = G.gate_decide(dd.gate_in(kind=kind, live_a=live_a, target_a=target_a, ct_fresh=True, bus_quiet=True, ownership_ok=True, import_latest_w=dd.latest_w, import_mean30_w=dd.mean30_w,
                                     ceiling_latched_w=0, f4_pending=False, latch_set=False, grid_active=grid_active))
        return g.decision, g.reason


    check("FW4-02-d1", "the gate holds a re-tick of a Grid source: 1000 + 3000 (battery) + 8985 + 500 > 11000; with no discharge it allows it",
        lambda: gate(dg, G.RK_RETICK_SOURCE) == (G.GD_HOLD, G.R_RAISE_NO_HEADROOM) and (discharge(dg, 0) or gate(dg, G.RK_RETICK_SOURCE)[0] == G.GD_ALLOW))
    est(dg, 9000)
    discharge(dg, 2000)
    check("FW4-02-d2", "raising a discharge FLOOR takes the battery's cover away too: 9000 + 2000 + 500 > 11000 is HELD, allowed with no discharge",
        lambda: gate(dg, G.RK_RAISE_TARGET_FLOOR)[0] == G.GD_HOLD and (discharge(dg, 0) or gate(dg, G.RK_RAISE_TARGET_FLOOR)[0] == G.GD_ALLOW))
    discharge(dg, 5000)
    check("FW4-02-d3", "a raise of register 230 with every source off is neutral and does not count the discharge", lambda: gate(dg, G.RK_RAISE_230, live_a=100, grid_active=False)[0] == G.GD_ALLOW)
    dg.batt_mode = "stale"
    est(dg, 100)
    check("FW4-02-d4", "with no battery reading a re-tick is HELD with R_RAISE_CT_UNTRUSTED", lambda: gate(dg, G.RK_RETICK_SOURCE) == (G.GD_HOLD, G.R_RAISE_CT_UNTRUSTED))

    # the Free Power START
    dv, cv = world(90, grid_slot=False)
    est(dv, 0)
    discharge(dv, 4000)
    check("FW4-02-e1", "a Free Power START at a CT estimate of 0 W with the battery covering 4 kW is REDUCED to 5200 W (102 A) (8000 W as asked was granted before: the real import would be 4000 + 8346 W)",
        lambda: (lambda p: p["reduced"] and p["watts"] == 5200 and p["amps"] == 102)(dv.fp_start_plan(8000.0, 51.2)))
    discharge(dv, 0)
    check("FW4-02-e2", "... and as asked when the battery idles", lambda: (lambda p: not p["reduced"] and p["watts"] == 8000)(dv.fp_start_plan(8000.0, 51.2)))
    dv.batt_mode = "stale"
    check("FW4-02-e3", "a stale battery reading grants NOTHING and the START is refused with R_START_CT_UNTRUSTED, nothing granted",
        lambda: dv.fp_start_plan(8000.0, 51.2)["watts"] == 0 and dv.fp_start_check(8000.0, 51.2, False)[0] == "R_START_CT_UNTRUSTED" and dv.fp_granted_w == 0)
    dv.batt_mode = "normal"

    # the URM restore re-tick of a slot that is NOT running does not count the battery (FW5-01); the CT estimate still holds it
    du, cu = mk(T_0800)
    du.press("stop_grid_charging")
    run(du, cu, 40)
    du._apply_flag("house_w", 4500)
    T(lambda: du._apply_flag("battery_cover_w", 4000))
    run(du, cu, 5)
    r = du.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {du.profile.generation}"})
    run(du, cu, 200)
    check("FW4-02-f1", "FW5-01 (was: held): the restore RE-TICKS slot 1 although the battery covers 4 kW of the house (the CT reads 500 W, the battery output power +4000 W): slot 1 is tickable (not running), ticking it cannot stop the battery now; no hold",
        lambda: r["ok"] and du.latest_w == 500 and du.get("ecco_battery_output_power") == 4000 and du.live.source[0] == 1 and du.urm.holds == 0 and du.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED"))
    dh, ch = mk(T_0800)
    dh.press("stop_grid_charging")
    run(dh, ch, 40)
    dh._apply_flag("house_w", 2600)
    # FW6-01 (round 6) changed this pin on purpose (part H review VF-01): with the inverter's own clock read the re-tick of a tickable slot is judged against the house import alone (test_dongle_fw6 pins that). The whole test (the
    # planned charge counted) stays for the path where the inverter clock was NOT read: no read arrives and the last one ages past 90 s
    T(lambda: dh._apply_flag("inverter_clock_frozen", True))
    run(dh, ch, 100)
    dh.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {dh.profile.generation}"})
    run(dh, ch, 200)
    held_by_ct = dh.live.source[0] == 0 and dh.urm.holds >= 1 and dh.urm.last_hold_reason == G.R_RAISE_NO_HEADROOM
    dh._apply_flag("house_w", 450)
    run(dh, ch, 700)
    check("FW4-02-f2", "... the CT estimate still holds the re-tick when the inverter clock was NOT read (FW6-01: the kept path; 2600 + 8985 + 500 > 11000: R_RAISE_NO_HEADROOM, nothing re-ticked), and (positive control) it re-ticks and verifies once the house load is gone",
        lambda: held_by_ct and dh.live.source[0] == 1 and dh.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED"))
    dn, cn = mk(T_0800)
    dn.press("stop_grid_charging")
    run(dn, cn, 40)
    T(lambda: dn._apply_flag("battery_state", "unknown"))
    dn.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {dn.profile.generation}"})
    run(dn, cn, 200)
    check("FW4-02-f3", "FW5-01 (was: held): with NO battery reading a re-tick of a slot that is not running is not held either (the discharge is not part of its arithmetic)",
        lambda: dn.live.source[0] == 1 and dn.urm.holds == 0 and dn.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED"))
    # the restore re-tick hold of the URM (the model's own schedule, executed by the simulator): a whole-house load above 1,515 W holds it, it asks again after 15, 30, 60, 120 s and then every 300 s
    def restore_at(house):
        dr, cr = mk(T_0800)
        dr.press("stop_grid_charging")
        run(dr, cr, 40)
        dr._apply_flag("house_w", house)
        T(lambda: dr._apply_flag("inverter_clock_frozen", True))   # FW6-01 (round 6): the golden is the whole test, so it is stated for the path where the inverter clock was NOT read (no read for more than 90 s)
        run(dr, cr, 100)
        dr.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {dr.profile.generation}"})
        seen, last = [], dr.urm.holds
        for t in range(700):
            cr.t += 1
            dr.tick()
            if t % 20 == 0:
                dr.heartbeat(dr.challenge)
            if dr.urm.holds != last:
                seen.append(t)
                last = dr.urm.holds
        return dr, seen

    dr15, seen15 = restore_at(1515)
    dr16, seen16 = restore_at(1516)
    check("FW4-02-i1", "golden (the inverter clock not read, FW6-01): the restore re-ticks slot 1 at a whole-house load of 1515 W (1515 + 8985 + 500 = 11000): verified, no hold", lambda: dr15.live.source[0] == 1 and not seen15 and dr15.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED"))
    check("FW4-02-i2", "... and at 1516 W it is held: it asks again after 15, 30, 60 and 120 s and then every 300 s (the holds count up at 0, 15, 45, 105, 225 and 525 s)",
          lambda: dr16.live.source[0] == 0 and seen16 == [0, 15, 45, 105, 225, 525])
    dp_, cp_ = mk()
    dp_._apply_flag("house_w", 5000)
    T(lambda: dp_._apply_flag("battery_cover_w", 4000))
    run(dp_, cp_, 3)
    check("FW4-02-g1", "the simulated physics: the battery covers 4 kW of a 5 kW house (the CT reads 1 kW, the battery output power reads +4000 W)", lambda: dp_.latest_w == 1000 and dp_.get("ecco_battery_output_power") == 4000)
    dp_.set_number("free_power_max_charge_power", 3000)
    dp_.set_switch("free_power_write_enable", True)
    dp_.press("start_free_power_charge_now")
    run(dp_, cp_, 8)
    dh, ch = mk()
    dh._apply_flag("house_w", 450)
    T(lambda: dh._apply_flag("battery_state", "stale"))
    run(dh, ch, 3)
    dh.set_number("free_power_max_charge_power", 3000)
    dh.set_switch("free_power_write_enable", True)
    dh.press("start_free_power_charge_now")
    check("FW4-02-h1", "through the START press: with a stale battery reading the Free Power START is REJECTED by the firmware inhibit R_START_CT_UNTRUSTED, nothing written, no lease",
        lambda: dh.get("free_power_status") == "REJECTED - START refused by a firmware inhibit (R_START_CT_UNTRUSTED); nothing written" and not dh.fp_active and dh.fp["snap"] is None)
    check("FW4-02-g2", "... and the cover STOPS when a grid charge starts: the charge falls on the grid with the house, the battery output power is negative",
        lambda: dp_.fp_active and dp_.charge_w > 0 and dp_.battery_cover_w() == 0 and dp_.get("ecco_battery_output_power") < 0 and dp_.latest_w >= 5000 + dp_.charge_w - 1)


SECTIONS.append((section_1, 'FW4-02: the battery discharge counted by every step that starts or resumes grid charging [s_fw4_battery_discharge]'))

# ======================================================================================================================================================
# FW4-04 / FW4-05: the Free Power numbers [s_fw2_fp_reduce (changed), s_fw4_fp_allowance]
# ======================================================================================================================================================
def section_2():
    print("== FW4-04 / FW4-05: the Free Power numbers")
    d, c = mk()
    est(d, 0)


    def plan_at(house, volts=51.2, req=8000.0):
        est(d, house)
        p = d.fp_start_plan(req, volts)
        return p["watts"], p["amps"], p["reduced"]


    check("FW4-05-a1", "golden (battery 51.2 V, 8000 W asked; FW5-05: every grant keeps the room of a reduced grant): house 1154 W is granted as asked, 156 A (1154 + 8346 + 500 + 1000 = 11000 exactly); 1155 W is reduced to 7900 W (154 A); "
                       "2154 W and 2155 W are both reduced to 7000 W (137 A: the same room; 2154 W was 8000 W with 500 W of room)",
        lambda: plan_at(1154) == (8000, 156, False) and plan_at(1155) == (7900, 154, True) and plan_at(2154) == (7000, 137, True) and plan_at(2155) == (7000, 137, True))
    check("FW4-05-a2", "golden: house 5000 W: 4300 W (84 A); 8000 W: 1400 W (27 A); 8430 W: 1000 W (20 A, the floor, inclusive); 8431 W: refused",
        lambda: plan_at(5000) == (4300, 84, True) and plan_at(8000) == (1400, 27, True) and plan_at(8430) == (1000, 20, True) and plan_at(8431) == (0, 0, False))
    check("FW4-05-a3", "as asked up to a house import of 565 W at 48 V, 779 W at 49 V, 940 W at 50 V and 1154 W at 51.2 V (one watt more is reduced; FW5-05: it was 1565, 1779, 1940 and 2154 W with 500 W of room)",
        lambda: all(plan_at(h, v)[2] is False and plan_at(h + 1, v)[2] is True for v, h in ((48, 565), (49, 779), (50, 940), (51.2, 1154))))
    check("FW4-05-a4", "at a house import of 2500 W the reduced grants are 6200 W, 6300 W, 6500 W and 6600 W at 48, 49, 50 and 51.2 V",
        lambda: [plan_at(2500, v)[0] for v in (48, 49, 50, 51.2)] == [6200, 6300, 6500, 6600])


    def fp_model(est_w, volts, req, batt=0):
        """an independent model of the sizing (FIXES_fw4.md): as asked when est + battery + max(P, AC(A(P))) + 500 fits, else the largest 100 W step below the request that fits with 1,000 W more room, floor 1,000 W."""
        def amps(w):
            a = int(w / volts + 0.5)
            return 1 if a < 1 else (185 if a > 185 else a)

        def fits(p, extra):
            return est_w + batt + max(p, K.charger_ac_w(amps(p))) + K.kGateMarginW + extra <= K.kImportCeilingDefaultW

        if fits(req, 1000):          # FW5-05: EVERY grant keeps the allowance above the margin
            return req
        p = (req - 1) // 100 * 100
        while p >= 1000:
            if fits(p, 1000):
                return p
            p -= 100
        return 0


    def sweep():
        bad = []
        for batt in (0, 2000):
            for volts in (48, 49, 50, 51.2, 53.5, 56):
                for req in (1000, 3000, 8000):
                    for e in range(0, 9600, 400):
                        est(d, e)
                        discharge(d, batt)
                        got = d.fp_start_plan(float(req), volts)["watts"]
                        if got != fp_model(e, volts, req, batt):
                            bad.append((batt, volts, req, e, got))
        discharge(d, 0)
        return not bad, bad[:3]


    check("FW4-05-b1", "the property sweep (battery discharge 0 and 2000 W, six voltages, three requests, house 0..9200 W) agrees with the independent model", lambda: sweep()[0])
    dd, cc = mk()
    dd._apply_flag("house_w", 5000)
    run(dd, cc, 40)
    dd.set_number("free_power_max_charge_power", 8000)
    dd.set_switch("free_power_write_enable", True)
    dd.press("start_free_power_charge_now")
    ev = dd.last_event_text
    run(dd, cc, 8)
    granted = dd.fp_granted_w
    check("FW4-04-a1", "a Free Power START at a 5 kW house with 8 kW asked is ACTIVE and REDUCED; the event line says how much room is kept (FW5-12: '1500 W kept for a load rise', the whole sentence; it was cut at 200 characters)",
        lambda: dd.fp_active and "REDUCED to" in dd.get("free_power_status") and ";r=FREE_POWER_REDUCED;x=REDUCED;d=Free Power START reduced to " in ev and ev.endswith("; 1500 W kept for a load rise") and len(ev) <= 200)   # FW5-12: the whole sentence fits
    dd._apply_flag("house_w", 5000 + 1500)
    run(dd, cc, 80)
    runs = dd.urm.f4.runs
    check("FW4-04-a2", "a house load rise of 1500 W (a kettle and more) after the START: no breach, no F4, no latch, the session goes on (a reduced session of 1ac5070's predecessor had 500 W: a rise of 600 W latched it)",
        lambda: dd.fp_active and not U.urm_latch(dd.urm) and runs == 0 and dd.latest_w <= K.kImportCeilingDefaultW)
    dd._apply_flag("house_w", 5000 + 2800)
    run(dd, cc, 60)
    check("FW4-04-a3", "... a rise that carries the import over the ceiling is still an emergency (BREACH_AT_FLOOR, latch): the 11 kW ceiling is untouched",
        lambda: U.urm_latch(dd.urm) and K.F4_REASON[dd.f4_last_reason] == "BREACH_AT_FLOOR" and dd.urm.f4.runs > runs)


SECTIONS.append((section_2, 'FW4-04 / FW4-05: the Free Power numbers [s_fw2_fp_reduce (changed), s_fw4_fp_allowance]'))

# ======================================================================================================================================================
# FW4-03: the editor judges every state of the apply's write order [s_fw4_editor_chain]
# ======================================================================================================================================================
def section_3():
    print("== FW4-03: the write order of the TOU editor apply")
    d, c = world(90)
    d.live.r232 = 0                      # register 232 OFF, slot 1 runs with Grid ticked
    est(d, 5000)
    check("FW4-03-a1", "slot 1 runs with Grid ticked and register 232 OFF; the owner stages source None with the grid charge enable ON: the FINAL state charges nothing, but the first write (232 on) starts a 185 A charge: HELD as a STEP",
        lambda: hold(d, 0, 100, 200, 3000, 80, False, True) == (True, G.R_RAISE_NO_HEADROOM | 0x80, False) and d.editor["prefix"])
    check("FW4-03-a2", "... the owner text names the STEP of the apply, says nothing was written and gives the reason (ASCII, at most 119 characters: a refused step carries no pointer)",
        lambda: (lambda t: t.isascii() and 60 < len(t) <= 119 and "a step of this apply" in t and "nothing written" in t and "no import headroom" in t and "guarded start" not in t)(d.editor_hold_text(d.editor["reason"])))
    est(d, 1515)
    check("FW4-03-a3", "golden: at 1515 W of house import the worst step (AC(185 A) = 8985 W) fits: ALLOWED and the 10 minute watch is owed before the first write", lambda: hold(d, 0, 100, 200, 3000, 80, False, True) == (False, 0, True))
    est(d, 1516)
    check("FW4-03-a4", "golden: at 1516 W it is HELD as a step", lambda: held(d, 0, 100, 200, 3000, 80, False, True) and d.editor["prefix"])
    est(d, 5000)
    check("FW4-03-a5", "the same stage with register 232 staying OFF is free (no step charges)", lambda: not held(d, 0, 100, 200, 3000, 80, False, False))
    ds, cs = world(270)                    # 04:30: slot 4 (04:00-05:00)
    ds.live.source[3], ds.live.target[3] = 1, 80
    est(ds, 5000)
    check("FW4-03-b1", "slot 4 runs with Grid; source None AND target 100 %: the final state charges nothing, the target write (268, before the source write 274) resumes the charge: HELD as a step",
        lambda: held(ds, 3, 400, 500, 3000, 100, False, True) and ds.editor["prefix"])
    check("FW4-03-b2", "... on its own the target raise (Grid kept) is held too and the final-state hold is NOT marked as a step", lambda: held(ds, 3, 400, 500, 3000, 100, True, True) and not ds.editor["prefix"])
    est(ds, 1515)
    check("FW4-03-b3", "golden: at 1515 W the worst step fits: ALLOWED, the watch is owed", lambda: hold(ds, 3, 400, 500, 3000, 100, False, True) == (False, 0, True))
    est(ds, 5000)
    check("FW4-03-b4", "a pure lowering stays free: source None with the target kept, or the target lowered", lambda: not held(ds, 3, 400, 500, 3000, 80, False, True) and not held(ds, 3, 400, 500, 3000, 60, False, True))
    dtm, ctm = world(90)
    dtm.live.source[1] = 1                # slot 2 (02:00-03:00) is ticked Grid but does not run
    est(dtm, 5000)
    check("FW4-03-c1", "the times step: moving the start of the ticked slot 2 to 01:30 (so it covers now) while switching its Grid source off: the TIMES write makes a Grid slot run: HELD as a step",
        lambda: hold(dtm, 1, 130, 300, 3000, 5, False, True) == (True, G.R_RAISE_NO_HEADROOM | 0x80, False))
    dpw, cpw = world(90)
    est(dpw, 5501)
    check("FW4-03-d1", "the power step: raising the running Grid slot's power 3000 -> 8000 W while switching its Grid source off: the POWER write is a raise that does not fit (5501 + 5000 + 500): HELD as a step",
        lambda: held(dpw, 0, 100, 200, 8000, 80, False, True) and dpw.editor["prefix"])
    est(dpw, 5500)
    check("FW4-03-d2", "... at 5500 W it is allowed (11000 exactly)", lambda: hold(dpw, 0, 100, 200, 8000, 80, False, True) == (False, 0, True))
    de2, ce2 = world(90)
    de2.live.r232 = 0
    est(de2, 5000)
    check("FW4-03-e1", "the register 232 step: 232 ON while the Grid slot 1 is moved to 02:50-03:00 (it no longer covers 01:30): the FIRST write starts a 185 A charge: HELD as a step", lambda: held(de2, 0, 250, 300, 3000, 80, True, True) and de2.editor["prefix"])
    d6, c6 = world(330)                    # 05:30: slot 5 (05:00-06:00) runs
    d6.live.source[0], d6.live.source[5] = 0, 1   # slot 1 is not a Grid slot here; slot 6 (06:00-01:00) is ticked Grid and does not run yet
    est(d6, 5000)
    check("FW4-03-f1", "slot 6 is moved to 05:15-05:20 (its end is register 250, the start of slot 1): after the start write (255) alone it is 05:15-01:00 and runs with Grid: HELD as a step",
        lambda: held(d6, 5, 515, 520, 3000, 5, True, True) and d6.editor["prefix"])
    check("FW4-03-f2", "... the same slot with the end write that keeps it running (05:15-05:45) is the final state's own hold, not a step's", lambda: held(d6, 5, 515, 545, 3000, 5, True, True) and not d6.editor["prefix"])
    dx, cx = world(90, grid_slot=False)
    est(dx, 2000)
    check("FW4-03-g1", "a START step (AC(185 A) = 8985 W) is the worst step of an apply that also raises the power: HELD at 2000 W with the reason of the start, not marked as a step",
        lambda: hold(dx, 0, 100, 200, 8000, 80, True, True) == (True, G.R_RAISE_NO_HEADROOM, False))
    dy, cy = world(90)
    check("FW4-03-h1", "the chain handles slot 6's split time write: the plan of a state that is already running is none", lambda: dy.editor_plan_chain(5, 600, 100, 3000, 5, False, True) == (dy.editor_plan(5, 600, 100, 3000, 5, False, True), False)
        and dy.editor_plan(5, 600, 100, 3000, 5, False, True)["kind"] == "NONE")
    ctexts = [d.editor_hold_text(code) for code in (G.R_RAISE_CT_UNTRUSTED, G.R_RAISE_NO_HEADROOM, G.R_F4_LATCHED, 99, EDITOR_MODE_CHANGE)] + \
             [d.editor_hold_text(code | 0x80) for code in (G.R_RAISE_CT_UNTRUSTED, G.R_RAISE_NO_HEADROOM, G.R_F4_LATCHED, 99)]
    check("FW4-03-i1", "ED-01: every refusal sentence (four reasons, whole apply and step, and the mode change) is plain ASCII and at most 119 characters", lambda: len(ctexts) == 9 and all(t.isascii() and len(t) <= 119 and t.startswith("REJECTED - ") for t in ctexts))
    check("FW4-03-i2", "... a refused STEP carries no pointer, every other sentence ends 'Use the guarded start'", lambda: all(t.endswith("nothing written") for t in ctexts[5:]) and all(t.endswith("Use the guarded start") for t in ctexts[:5]))
    # end to end through the real press: the refusal writes nothing, takes no write attempt, spends the arm
    de, ce = world(90)
    de.live.r232 = 0
    de.stage[0]["src"] = "None"
    de.stage_grid_charge = True
    est(de, 5000)
    before = (list(de.live.source), de.live.r232, de.manual_attempts)
    txt = apply(de, 1)
    check("FW4-03-j1", "through the Apply button: the step refusal is the owner's text, nothing written (source word and register 232 untouched), no write attempt counted, the arm is spent",
        lambda: txt.startswith("REJECTED - a step of this apply raises grid charging on a running slot (no import headroom); nothing written") and (list(de.live.source), de.live.r232, de.manual_attempts) == before
        and de.get("manual_configuration_write_enable") == "off")


SECTIONS.append((section_3, "FW4-03: the editor judges every state of the apply's write order [s_fw4_editor_chain]"))

# ======================================================================================================================================================
# FW4-10: ONE slot model [s_fw4_slot_model]
# ======================================================================================================================================================
def section_4():
    print("== FW4-10: the slot model")
    for sec, want, what in ((60, True, "60 s"), (300, True, "exactly 300 s (inclusive)"), (301, False, "301 s")):
        dm, cm = world(120, sec, grid_slot=False)             # 02:00:00 + sec: slot 1 (01:00-02:00) ended sec seconds ago by the dongle's clock
        est(dm, 5000)
        check("FW4-10-a", f"ticking Grid on slot 1 {what} after it ended by NTP is {'a START: HELD at 5000 W' if want else 'free'}", lambda: held(dm, 0, 100, 200, 3000, 80, True) == want)
    dm, cm = world(140, grid_slot=False)                      # 02:20 by NTP
    est(dm, 5000)
    T(lambda: dm.inv_clock.update(have=False))
    check("FW4-10-b1", "without a reading of the inverter clock slot 1 (ended 20 minutes ago by NTP) is free", lambda: not held(dm, 0, 100, 200, 3000, 80, True))
    T(lambda: dm.inv_clock.update(have=True, ms=dm.up_ms(), diff_s=-1500))
    check("FW4-10-b2", "with a fresh reading that the inverter runs 25 minutes behind (01:55 there) slot 1 still runs: HELD", lambda: held(dm, 0, 100, 200, 3000, 80, True))
    T(lambda: dm.inv_clock.update(diff_s=43201))
    check("FW4-10-b3", "an implausible offset (beyond 12 hours) is no reading: free again", lambda: not held(dm, 0, 100, 200, 3000, 80, True))
    T(lambda: dm.inv_clock.update(diff_s=-1500, ms=dm.up_ms() - 91000))
    check("FW4-10-b4", "a reading that is not fresh (91 s old) is not used whatever its offset", lambda: not held(dm, 0, 100, 200, 3000, 80, True))
    dm.live.source[0] = 1
    T(lambda: dm.inv_clock.update(ms=dm.up_ms()))
    check("FW4-10-b5", "the register 244 guard sees a Grid slot that the inverter still runs only with the fresh inverter-clock view",
        lambda: dm.grid_charge_live() and (dm.inv_clock.update(have=False) or not dm.grid_charge_live()))
    de6, ce6 = world(90)
    de6.live.times = [100] * 6
    de6.slot_facts()
    est(de6, 5600)
    check("FW4-10-c1", "six equal start times: no slot covers any time, the table is not believed: ticking Grid on ANY slot is a start (held at 5600 W)", lambda: hold(de6, 3, 100, 200, 3000, 80, True)[:2] == (True, G.R_RAISE_NO_HEADROOM))
    check("FW4-10-c2", "... the slot facts give nothing (no tickable slot, no end, no target)", lambda: de6.tickable_mask == 0 and de6.secs_to_slot_end == r1m.SECS_UNKNOWN and de6.grid_slot_target < 0)
    tm = [100, 200, 300, 400, 500, 600]
    check("FW4-10-c3", "the shared model: an untrusted table and a table that covers nothing are 0x3F", lambda: de6.slot_model_mask(False, 90, 0, tm) == 0x3F and de6.slot_model_mask(True, 90, 0, [100] * 6) == 0x3F)
    check("FW4-10-c4", "at 02:01 slot 1 ended 60 s ago and slot 2 runs: 0x03; at 02:06 only slot 2: 0x02; at 01:55 slots 1 and 2 (slot 2 starts in 300 s): 0x03; the last second of slot 1 (01:59:59): 0x03",
        lambda: [de6.slot_model_mask(True, m, s, tm) for m, s in ((121, 0), (126, 0), (115, 0), (119, 59))] == [0x03, 0x02, 0x03, 0x03])
    check("FW4-10-c5", "the inverter-clock view is a UNION (02:20 NTP, inverter 25 minutes behind): slots 1 and 2 as at 01:55; without it slot 2 only",
        lambda: de6.slot_model_mask(True, 140, 0, tm, True, -1500) == 0x03 and de6.slot_model_mask(True, 140, 0, tm, False, -1500) == 0x02)
    check("FW4-10-c6", "a zero-length slot (slot 2: 02:00 to 02:00) covers nothing, starts nothing and ended nothing", lambda: all(de6.slot_model_mask(True, m, 0, [100, 200, 200, 400, 500, 600]) == 0x05 for m in (119, 120, 121)))
    dtk, ctk = world(123)                                      # 02:03: slot 1 ended 180 s ago
    check("FW4-10-d1", "slot 1 ended at 02:00: it is not tickable at 02:03 (300 s margin) and it is at 02:06", lambda: (dtk.slot_facts() or dtk.tickable_mask & 1 == 0) and (setattr(ctk, "t", MID + 126 * 60) or dtk.slot_facts() or dtk.tickable_mask & 1 == 1))
    def model_sweep():
        """the slot model against an independent one built from sets of seconds: a slot with a length is live in [start - 300 s, end + 300 s] (runs, starts within 300 s, ended at most 300 s ago); a slot of no length covers
        nothing; a table that covers nothing is every slot; the inverter-clock view is a union."""
        def start_s(t):
            return (t // 100 * 60 + t % 100) * 60

        bad, n = [], 0
        for times in ([100, 200, 300, 400, 500, 600], [2300, 30, 530, 1000, 1500, 1900], [100, 100, 300, 400, 500, 600], [100, 100, 100, 100, 100, 100], [0, 1200, 1200, 1201, 2359, 2359]):
            win = []
            for i in range(6):
                s_, e_ = start_s(times[i]), start_s(times[(i + 1) % 6])
                win.append(None if s_ == e_ else {(s_ - 300 + k) % 86400 for k in range((e_ - s_) % 86400 + 601)})

            def want(t, diff):
                if not any(win):
                    return 0x3F
                m = 0
                for i, w in enumerate(win):
                    if w is not None and (t in w or (diff is not None and (t + diff) % 86400 in w)):
                        m |= 1 << i
                return m

            for sod in range(0, 86400, 97):
                for diff in (None, -43200, -25000, -3600, -1500, -301, -3, 0, 5, 301, 1500, 3600, 25000, 43200):
                    got = dsm.slot_model_mask(True, sod // 60, sod % 60, times, diff is not None, diff or 0)
                    n += 1
                    if got != want(sod, diff):
                        bad.append((times, sod, diff, got, want(sod, diff)))
        return n, bad[:3]

    dsm, csm_ = world(90)
    n_m, bad_m = model_sweep() if hasattr(r1m.R1Mixin, "slot_model_mask") else (0, ["no slot_model_mask"])
    check("FW4-10-h1", f"the property sweep of the slot model ({n_m} points: five tables incl. a Grid slot over midnight, a zero-length slot, six equal start times; every 97 s; with and without the inverter-clock view at 13 offsets) agrees with an independent model built from sets of seconds",
          lambda: n_m > 50000 and not bad_m)
    dc, cc2 = world(90, grid_slot=False)
    dc.live.r230 = 60
    est(dc, 7000)
    check("FW4-10-e1", "register 230 of the poll cache is believed after a poll: it says 60 A (AC 3210 W): a start at 7000 W of import is allowed (7000 + 3210 + 500)", lambda: not held(dc, 0, 100, 200, 3000, 80, True))
    T(lambda: dc.note_write())
    check("FW4-10-e2", "after an ECCO write the cached 230 is NOT believed: the guard sizes with 185 A and HOLDS the same start", lambda: held(dc, 0, 100, 200, 3000, 80, True))
    T(lambda: dc.poll_now())
    T(lambda: dc.config_poll_tick())
    check("FW4-10-e3", "... one poll later the cache is still not believed (the poll in flight may carry the old word)", lambda: held(dc, 0, 100, 200, 3000, 80, True))
    T(lambda: dc.poll_now())
    T(lambda: dc.config_poll_tick())
    est(dc, 7000)
    check("FW4-10-e4", "... two completed polls after the write it is believed again", lambda: not held(dc, 0, 100, 200, 3000, 80, True))
    dpo, cpo = world(90)
    p0 = getattr(dpo, "poll_seq", 0)
    run(dpo, cpo, 125)
    check("FW4-10-g1", "one configuration poll completes per minute while the configuration is online (the firmware's 60 s interval)", lambda: getattr(dpo, "poll_seq", 0) - p0 == 2)
    dpo.config_online = False
    p1 = getattr(dpo, "poll_seq", 0)
    run(dpo, cpo, 125)
    check("FW4-10-g2", "... and none while it is offline", lambda: p1 > p0 and getattr(dpo, "poll_seq", 0) == p1)
    dpo.config_online = True
    stage(dpo, 3, target_soc=20)
    apply(dpo, 3)
    run(dpo, cpo, 3)
    check("FW4-10-g3", "an applied TOU edit is an ECCO write: register 230 of the poll cache is not believed afterwards (the post-write refresh is one poll), and again two polls later",
        lambda: dpo.cache_dirty and not dpo.reg230_cache_ok() and (run(dpo, cpo, 125) or dpo.reg230_cache_ok()))


SECTIONS.append((section_4, 'FW4-10: ONE slot model [s_fw4_slot_model]'))

# ======================================================================================================================================================
# FW4-11: the mode bits [s_fw4_mode_bits]
# ======================================================================================================================================================
def section_5():
    print("== FW4-11: a mode change on a live slot")
    dm, cm = world(90)
    est(dm, 100)
    check("FW4-11-a1", "staging the mode General (0x04) on the running slot 1 (live mode 0) is REFUSED with its own reason, nothing written", lambda: hold(dm, 0, 100, 200, 3000, 80, True, True, 0x04) == (True, EDITOR_MODE_CHANGE, False))
    check("FW4-11-a2", "... the owner text says it is the MODE of a running slot, that nothing was written and names the guarded start (ASCII, at most 119)",
        lambda: (lambda t: t.isascii() and 60 < len(t) <= 119 and "mode" in t and "nothing written" in t and "guarded start" in t)(dm.editor_hold_text(EDITOR_MODE_CHANGE)))
    check("FW4-11-a3", "the same mode as the live one is free", lambda: not held(dm, 0, 100, 200, 3000, 80, True, True, 0x00))
    dm.slot_mode[0] = "General"
    check("FW4-11-a4", "a live slot with the mode General: changing it to Charge (0x10) is refused, keeping it (0x04) is free", lambda: held(dm, 0, 100, 200, 3000, 80, True, True, 0x10) and not held(dm, 0, 100, 200, 3000, 80, True, True, 0x04))
    dm.slot_mode[0] = "None"
    check("FW4-11-a5", "FW5-03: a mode change TO Backup on a slot that does not run (slot 4, 04:00, at 01:30) is refused with its own reason (a mode that is not None is outside the saved profile)",
        lambda: hold(dm, 3, 400, 500, 3000, 80, True, True, 0x08) == (True, EDITOR_MODE_OUTSIDE, False)
        and (lambda t: t.isascii() and 60 < len(t) <= 119 and "outside the saved profile" in t and "nothing written" in t)(dm.editor_hold_text(EDITOR_MODE_OUTSIDE)))
    dm.slot_mode[3] = "Backup"
    check("FW4-11-a5b", "FW5-03: ... a change BACK to None on a slot that does not run is free (towards the profile), and so is keeping the mode as it is", lambda: not held(dm, 3, 400, 500, 3000, 80, True, True, 0x00) and not held(dm, 3, 400, 500, 3000, 80, True, True, 0x08))
    dm.slot_mode[3] = "None"
    dmx, cmx = world(90)
    est(dmx, 100)
    dmx.live.times[1] = 120
    check("FW4-11-a5c", "FW5-03: the slot is judged AFTER the apply too: slot 1 (01:00 to 01:20, ended 10 minutes ago) given the end 02:00 by this apply runs after it: a mode change is refused with the live-slot reason",
        lambda: hold(dmx, 0, 100, 200, 3000, 80, False, True, 0x04) == (True, EDITOR_MODE_CHANGE, False))
    dm.clock_trusted = False
    check("FW4-11-a6", "with an untrusted table every slot may run: a mode change is refused (fail closed)", lambda: held(dm, 3, 400, 500, 3000, 80, True, True, 0x08))
    dm.clock_trusted = True
    check("FW4-11-a7", "a call that does not state the mode bits (-1) asks nothing about them", lambda: not held(dm, 0, 100, 200, 3000, 80, True, True))
    dmb, cmb = world(90)
    est(dmb, 100)
    stage(dmb, 1, mode="General")
    txt = apply(dmb, 1)
    check("FW4-11-b1", "through the Apply button: a mode change on the running slot 1 is refused with the owner text, the displayed mode is unchanged, nothing written",
        lambda: txt.startswith("REJECTED - would change the mode of a running slot") and len(txt) <= 119 and dmb.slot_mode[0] == "None" and dmb.get("ecco_timezone1_mode") == "None")
    stage(dmb, 4, mode="Backup")
    txt = apply(dmb, 4)
    check("FW4-11-b2", "FW5-03: ... a mode change on a slot that does not run is refused too (the mode is outside the saved profile), nothing written, the displayed mode unchanged",
        lambda: txt.startswith("REJECTED - this mode is outside the saved profile") and len(txt) <= 119 and dmb.slot_mode[3] == "None")


SECTIONS.append((section_5, 'FW4-11: the mode bits [s_fw4_mode_bits]'))

# ======================================================================================================================================================
# FW4-01 / FW4-12: readiness needs the live match; the held episode is classified again [s_fw4_hold_reclass]
# ======================================================================================================================================================
def section_6():
    print("== FW4-01: readiness and the held-episode re-read")
    d, c = mk(T_0800)
    d.press("stop_grid_charging")
    run(d, c, 40)
    r = d.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {d.profile.generation}"})
    run(d, c, 120)
    check("FW4-01-a1", "the owner's restore verified: APPLIED_VERIFIED, slot 1 ticked again, 230 back at 185 A, the episode held, readiness READY",
        lambda: r["ok"] and d.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED") and d.live.source[0] == 1 and d.live.r230 == 185 and d.urm.stage == U.UST_HOLD and d.r1_readiness_text() == "READY")
    d._apply_flag("house_w", 12500)
    run(d, c, 60)
    d._apply_flag("house_w", 1500)
    run(d, c, 40)
    check("FW4-01-a2", "a breach caught by the post-raise watch ran F4 in HOLD and cleared the restored Grid tick again", lambda: d.live.source[0] == 0 and d.urm.f4.runs >= 2 and d.urm.stage == U.UST_HOLD)
    check("FW4-01-a3", "the result is CLASSIFIED AGAIN from a fresh read (only a raise is owed: PROTECTED_ONLY_BLOCKED_RAISE), it no longer says APPLIED_VERIFIED",
        lambda: d.urm.rec.result == K.RECOVERY_RESULT.index("PROTECTED_ONLY_BLOCKED_RAISE") and d.urm.hold_reclass == 1)
    check("FW4-01-a3b", "the re-read arms the barrier: the live match is not believed until two polls have completed after it (match_wait, match_wait_seq)", lambda: d.match_wait and d.match_wait_seq > 0)
    check("FW4-01-a4", "readiness does NOT read READY: RESULT_NOT_VERIFIED", lambda: "RESULT_NOT_VERIFIED" in d.r1_readiness_text().split(",") and d.get("ecco_recovery_readiness") != "READY")
    rr = d.service("recovery_execute", {"action": "REACTIVATE", "target_id": "", "confirmation": f"REACTIVATE {d.urm.rec.event_seq}"})
    check("FW4-01-a5", "REACTIVATE is refused (NOT_READY) while the live registers do not match the saved profile (accepted before, with slot 1 off), the latch stays", lambda: not rr["ok"] and rr["refusal"] == "NOT_READY" and U.urm_latch(d.urm))
    r2 = d.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {d.profile.generation}"})
    run(d, c, 200)
    check("FW4-01-a6", "RESTORE_PROFILE is accepted again from the held episode, re-ticks slot 1 and verifies: APPLIED_VERIFIED again", lambda: r2["ok"] and d.live.source[0] == 1 and d.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED"))
    run(d, c, 400)
    check("FW4-01-a7", "... the match is believed and the readiness is READY; REACTIVATE clears the latch and the barrier of the episode ends with it",
        lambda: d.r1_readiness_text() == "READY" and d.service("recovery_execute", {"action": "REACTIVATE", "target_id": "", "confirmation": f"REACTIVATE {d.urm.rec.event_seq}"})["ok"] and not U.urm_latch(d.urm)
        and (run(d, c, 3) or not d.match_wait))
    # the match is believed only two polls after the F4 run in HOLD
    d, c = mk(T_0800)
    d.press("stop_grid_charging")
    run(d, c, 40)
    d.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {d.profile.generation}"})
    run(d, c, 120)
    d.match_wait, d.match_wait_seq = True, getattr(d, "poll_seq", 0) + 2
    check("FW4-01-b1", "while the match is not believed yet (fewer than two polls since the F4 run) the readiness reads RESULT_NOT_VERIFIED even though the registers match the profile",
        lambda: d.live_match_ok() and d.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED") and "RESULT_NOT_VERIFIED" in d.r1_readiness_text().split(","))
    T(lambda: d.poll_now())
    T(lambda: d.poll_now())
    check("FW4-01-b2", "... and READY from the second completed poll", lambda: d.r1_readiness_text() == "READY")
    # the verdict of the record is not enough on its own
    d, c = mk(T_0800)
    d.press("stop_grid_charging")
    run(d, c, 40)
    d.service("recovery_execute", {"action": "RESTORE_PROFILE", "target_id": "", "confirmation": f"RESTORE {d.profile.generation}"})
    run(d, c, 120)
    d.live.target[1] = 77
    run(d, c, 3)
    check("FW4-01-c1", "a record that says APPLIED_VERIFIED with a live state that does NOT match the profile is not ready (the readiness needs the live match, not the verdict of the record alone)",
        lambda: d.urm.rec.result == K.RECOVERY_RESULT.index("APPLIED_VERIFIED") and not d.live_match_ok() and "RESULT_NOT_VERIFIED" in d.r1_readiness_text().split(","))
    check("FW4-16-a1", "FIRMWARE_IDENTITY is no readiness token of the dongle (ten tokens in the contract, none of them emitted by the port)",
        lambda: "FIRMWARE_IDENTITY" not in getattr(K, "READINESS_FAIL_TOKENS", ()) and "FIRMWARE_IDENTITY" not in d.r1_readiness_text())


SECTIONS.append((section_6, 'FW4-01 / FW4-12: readiness needs the live match; the held episode is classified again [s_fw4_hold_reclass]'))

# ======================================================================================================================================================
# FW4-06: the post-raise watch is an obligation; a frozen CT is no measurement [s_fw4_watch_blind]
# ======================================================================================================================================================
def section_7():
    print("== FW4-06: the watch and the frozen CT")
    d, c = world(90, grid_slot=False)
    est(d, 1000)
    d._apply_flag("house_w", 1000)
    stage(d, 1, src="Grid")
    txt = apply(d, 1)
    run(d, c, 4)
    check("FW4-06-a1", "an editor START is allowed at 1000 W (the positive control): the apply is verified, the 10 minute watch runs, no lease or obligation is open",
        lambda: txt.startswith("VERIFIED OK") and d.live.source[0] & 1 and G.watch_active(d.watch, d.up_ms()) and not d.r1_obligation_for_urm())
    d.ct_mode = "stale"
    run(d, c, 110)
    check("FW4-06-a2", "the CT goes silent after the raise: the protection response runs although nothing but the watch is open: F4 clears the source word and the latch is set (before: no F4, the watch expired unobserved)",
        lambda: d.live.source[0] == 0 and U.urm_latch(d.urm) and d.urm.f4.runs >= 1 and K.F4_REASON[d.f4_last_reason] == "PROTECTION_DATA_UNTRUSTED")
    d, c = world(90, grid_slot=False)
    d._apply_flag("house_w", 1000)
    stage(d, 1, src="Grid")
    apply(d, 1)
    run(d, c, 550)
    d.ct_mode = "stale"
    run(d, c, 50)
    check("FW4-06-b1", "the CT stales at minute 9:50 of the watch: the watch is HELD OPEN (blind), it does not run out at minute 10", lambda: d.watch_blind and d.watch.active)
    run(d, c, 60)
    check("FW4-06-b2", "... and the response comes after the 30 s grace although the 10 minutes are over: F4 cleared the source word", lambda: d.live.source[0] == 0 and U.urm_latch(d.urm) and d.urm.f4.runs >= 1)
    d, c = world(90, grid_slot=False)
    d._apply_flag("house_w", 1000)
    stage(d, 1, src="Grid")
    apply(d, 1)
    d.ct_mode = "stale"
    run(d, c, 50)
    blind = getattr(d, "watch_blind", False)
    d.ct_mode = "normal"
    run(d, c, 3)
    check("FW4-06-c1", "untrusted data inside the watch marks it blind; the first trusted samples end the blindness and give the watch a fresh 10 minutes",
        lambda: blind and not d.watch_blind and d.watch.active and G.watch_active(d.watch, d.up_ms()) and (d.up_ms() - d.watch.start_ms) < 10000)
    d, c = world(90, grid_slot=False)
    d.ct_mode = "frozen"
    run(d, c, 120)
    est(d, 100)
    check("FW4-06-d1", "the CT held one value for 120 s and nothing is open: the FROZEN rule applies to the raise admission: the editor START is HELD with R_RAISE_CT_UNTRUSTED (the CT state itself is still FRESH)",
        lambda: hold(d, 0, 100, 200, 3000, 80, True)[:2] == (True, G.R_RAISE_CT_UNTRUSTED) and K.CT_STATE[d.ct_state] == "FRESH" and d.import_trusted)
    check("FW4-06-d2", "a Free Power START on a frozen CT is refused too (R_START_CT_UNTRUSTED), nothing granted", lambda: d.fp_start_check(3000.0, 51.2, False)[0] == "R_START_CT_UNTRUSTED" and d.fp_granted_w == 0)
    d.ct_mode = "normal"
    run(d, c, 5)
    est(d, 100)
    check("FW4-06-d3", "... and with a CT that moves it is allowed again", lambda: not held(d, 0, 100, 200, 3000, 80, True))


SECTIONS.append((section_7, 'FW4-06: the post-raise watch is an obligation; a frozen CT is no measurement [s_fw4_watch_blind]'))

# ======================================================================================================================================================
# FW4-08: DURABLE_LOST alone does not refuse Review and Save [s_fw4_durable_lost_save]
# ======================================================================================================================================================
def section_8():
    print("== FW4-08: DURABLE_LOST and the Save")
    d, c = mk()
    U.urm_boot(d.urm, P.LOAD_READ_ERROR, P.recovery_v2_clear_record(0, 0), False, d.r1_env())
    run(d, c, 5)
    check("FW4-08-a1", "the unreadable recovery record at boot is DURABLE_LOST (a latch, held)", lambda: d.urm.durable_lost and U.urm_latch(d.urm) and d.urm.stage == U.UST_HOLD)
    check("FW4-08-a2", "the profile Save is NOT refused for it alone (it was refused, so contract 4.5's way out was unreachable); the editor stays blocked",
        lambda: not d.r1_save_blocked() and d.r1_durable_lost_only() and d.r1_editor_blocked())
    d.press("ecco_fallback_profile_review_current_configuration")
    check("FW4-08-a3", "Review offers a candidate", lambda: d.get("ecco_fallback_profile_last_action_result").startswith("CANDIDATE READY"))
    d.set_switch("ecco_recovery_arm", True)
    rid = (d.review or {}).get("id", "0" * 16)
    o = d.profile_execute("SAVE", rid, f"SAVE {rid}")
    run(d, c, 3)
    check("FW4-08-a4", "the Save is accepted and the latch clears (the Save proved the store works)", lambda: o["ok"] and not d.urm.durable_lost and not U.urm_latch(d.urm))
    d, c = mk()
    U.urm_boot(d.urm, P.LOAD_READ_ERROR, P.recovery_v2_clear_record(0, 0), False, d.r1_env())
    d.planned = S.seal_planned(S.PlannedStopRecordV1(state=S.PSS_OWED, owed_mask=1, reason=1, not_before_epoch=0))
    check("FW4-08-b1", "an owed planned stop keeps the Save refused; with nothing owed it is possible again", lambda: d.r1_save_blocked() and (setattr(d, "planned", S.seal_planned(S.PlannedStopRecordV1())) or not d.r1_save_blocked()))
    d, c = mk(scenario="gentle_lease_120")
    U.urm_boot(d.urm, P.LOAD_READ_ERROR, P.recovery_v2_clear_record(0, 0), True, d.r1_env())
    check("FW4-08-b2", "a lost store WITH an open lease (F4 asked) keeps the Save refused", lambda: d.urm.durable_lost and d.r1_save_blocked() and not d.r1_durable_lost_only())
    d, c = mk()
    T(lambda: d._apply_flag("durable_lost", True))
    check("FW4-08-c1", "the scenario flag durable_lost boots the dongle with an unreadable store (the way a real-engine suite reaches this state)", lambda: d.urm.durable_lost and not d.r1_save_blocked())


SECTIONS.append((section_8, 'FW4-08: DURABLE_LOST alone does not refuse Review and Save [s_fw4_durable_lost_save]'))

# ======================================================================================================================================================
# FW4-13: the unowned protective floor of register 230 [s_fw4_unowned_floor]
# ======================================================================================================================================================
def section_9():
    print("== FW4-13: the unowned floor")
    d, c = mk()
    d._apply_flag("house_w", 450)
    stage(d, 1, target_soc=60)
    apply(d, 1)
    run(d, c, 3)
    stage(d, 1, target_soc=100)
    txt = apply(d, 1)
    run(d, c, 3)
    check("FW4-13-a1", "an editor raise of the running Grid slot's target is allowed at 450 W: the watch runs; before any step-down the Save is not refused for it", lambda: txt.startswith("VERIFIED OK") and G.watch_active(d.watch, d.up_ms()) and not d.unowned_floor and not d.r1_save_blocked())
    d._apply_flag("house_w", 12500)
    for _ in range(40):                 # the breach ends when the step-down has landed (the simulator's physics does not model the effect of the lower current on a house load that is the breach itself)
        c.t += 1
        d.tick()
        if d.live.r230 == 120:
            d._apply_flag("house_w", 450)
    run(d, c, 10)
    check("FW4-13-a2", "a breach inside the watch with no lease stepped register 230 down to the floor (120 A) and no F4 was needed", lambda: d.live.r230 == 120 and not U.urm_latch(d.urm) and d.urm.f4.runs == 0)
    check("FW4-13-a3", "... and nothing will put it back: the Save is REFUSED (the next Review and Save would store 120 A as the normal current), the event line says WATCH FLOOR_UNOWNED",
        lambda: d.unowned_floor and d.r1_save_blocked() and ";k=WATCH;r=FLOOR_UNOWNED;" in d.last_event_text)
    d.press("ecco_fallback_profile_review_current_configuration")
    check("FW4-13-a4", "Review is refused while it stands", lambda: d.get("ecco_fallback_profile_last_action_result").startswith("REFUSED"))
    check("FW4-10-f1", "the runtime's own write (the step-down) leaves the poll cache not believed until two polls completed after it", lambda: d.cache_dirty and not d.reg230_cache_ok())
    d.live.r230 = 185
    T(lambda: d.note_write())
    run(d, c, 3)
    check("FW4-13-a5", "a cache that shows the register above the floor right after a write does not release the refusal (it is not believed yet)", lambda: d.unowned_floor and d.r1_save_blocked())
    run(d, c, 140)
    check("FW4-13-a6", "when the believed poll cache shows the register above the floor again (two polls later) the refusal ends: WATCH FLOOR_RELEASED, the Save is possible", lambda: not d.unowned_floor and not d.r1_save_blocked())
    dgl, cgl = mk(scenario="gentle_lease_120")
    G.watch_on_raise(dgl.watch, dgl.up_ms())
    dgl.ct_mode = "stale"
    run(dgl, cgl, 60)
    check("FW4-13-b1", "under a Gentle lease the protection step-down (register 230 at the floor) is the lease's business: the flag stays off", lambda: dgl.live.r230 == 120 and not dgl.unowned_floor)


SECTIONS.append((section_9, 'FW4-13: the unowned protective floor of register 230 [s_fw4_unowned_floor]'))

# ======================================================================================================================================================
# FW4-07: the safety census [s_fw4_census]
# ======================================================================================================================================================
def section_10():
    print("== FW4-07: the safety census")
    d, c = mk(T_0800)
    check("FW4-07-a1", "at rest the census finds nothing: Safe To Flash on, Flash Readiness says SAFE", lambda: d.census() == ("", False) and d.get("ecco_safe_to_flash") == "on" and d.get("ecco_flash_readiness").startswith("SAFE - no lease, restore, recovery decision or transaction"))
    d.press("stop_grid_charging")
    check("FW4-07-a2", "with the stop just triggered F4 is pending: BUSY (never overridable); Safe To Flash off", lambda: d.census() == ("an F4 stop of grid charging is in progress", True) and d.get("ecco_safe_to_flash") == "off" and d.get("ecco_flash_readiness") == "NOT SAFE - an F4 stop of grid charging is in progress")
    d.set_switch("restart_override_arm", True)
    d.press("restart")
    check("FW4-07-a3", "an armed Restart does not override a BUSY term: REFUSED ... (never overridable); the arm is spent", lambda: d.get("restart_status") == "REFUSED - an F4 stop of grid charging is in progress (never overridable); try again when it has finished" and d.get("restart_override_arm") == "off")
    run(d, c, 40)
    check("FW4-07-b1", "the held episode is OWED, not busy: the recovery latch is set (read as nothing owed before: Safe To Flash on, Restart answered RESTARTING)",
        lambda: d.census() == ("a recovery episode is open (the recovery latch is set)", False) and d.get("ecco_safe_to_flash") == "off")
    d.press("restart")
    check("FW4-07-b2", "an unarmed Restart is REFUSED with the way on", lambda: d.get("restart_status") == "REFUSED - a recovery episode is open (the recovery latch is set); wait for it to finish, or turn on Restart Override Arm and press Restart within 60 s")
    d.set_switch("restart_override_arm", True)
    d.press("restart")
    check("FW4-07-b3", "an armed Restart overrides an OWED term (RESTARTING (override) ...), the arm is spent", lambda: d.get("restart_status") == "RESTARTING (override) - a recovery episode is open (the recovery latch is set); the boot path re-opens it from the durable markers" and d.get("restart_override_arm") == "off")
    d.set_switch("restart_override_arm", True)
    c.t += 61
    d.press("restart")
    check("FW4-07-b4", "an arm older than 60 s is not an override (REFUSED)", lambda: d.get("restart_status").startswith("REFUSED - a recovery episode is open"))
    d.set_switch("ecco_recovery_arm", True)
    d.service("recovery_execute", {"action": "ACCEPT", "target_id": "", "confirmation": f"ACCEPT {d.urm.rec.event_seq}"})
    run(d, c, 5)
    check("FW4-07-b5", "after the owner's ACCEPT the episode is closed and the census finds nothing again; an unarmed Restart then answers RESTARTING", lambda: d.census() == ("", False) and (d.press("restart") or d.get("restart_status") == "RESTARTING - nothing owed or in progress"))
    dpl, cpl = mk(T_0800)
    dpl.planned = S.seal_planned(S.PlannedStopRecordV1(state=S.PSS_OWED, owed_mask=1, reason=1, not_before_epoch=0))
    check("FW4-07-c1", "an owed planned stop is owed (its baseline re-tick would be reopened as a latched emergency by a restart)", lambda: dpl.census() == ("a planned stop still owes its baseline re-tick", False))
    dek, cek = mk(T_0800)
    dek.end_keep["pending"] = True
    check("FW4-07-c2", "an END AND KEEP request waiting for F4 is owed", lambda: dek.census() == ("an END AND KEEP GRID STOPPED request is waiting for its F4 run", False))
    dgl, cgl = mk(scenario="gentle_lease_120")
    check("FW4-07-d1", "an open Gentle lease keeps Safe To Flash off (the legacy term: a lease is active); a transaction in progress is BUSY",
        lambda: dgl.census() == ("a Gentle Charge lease is active", False) and (setattr(dgl, "manual_write_in_progress", True) or dgl.census() == ("an inverter write is in progress", True)))
    dfp, cfp = mk()
    dfp.set_number("free_power_max_charge_power", 3000)
    dfp.set_switch("free_power_write_enable", True)
    dfp.press("start_free_power_charge_now")
    check("FW4-07-d2", "a Free Power start in progress is BUSY, an active Free Power lease is owed", lambda: dfp.census() == ("a Free Power transaction is in progress", True) and (run(dfp, cfp, 8) or dfp.census() == ("a Free Power lease or restore is owed", False)))


SECTIONS.append((section_10, 'FW4-07: the safety census [s_fw4_census]'))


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
