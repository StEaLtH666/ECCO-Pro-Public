#!/usr/bin/env python3
"""pull request 96 coverage gap FW-G1: the re-raise count of the Gentle current while the Gentle STOP has the charger switched off, and the sample the count judges.

THE GAP AS THE REVIEWER WROTE IT. gentle_rr_ok_ticks (the count of 15 s ticks with margin that earns the right to raise register 230 after a forced decrease) restarts on a stale CT, a failed margin test or
a write of register 230. A Gentle stop and its resume are none of these; a suspension lasts at least 300 s (the 20 ticks the count needs) and the import is then measured with the charger off. By reading,
the first plan after a RESUME could be raised on that proof if the newest CT sample had not yet shown the charger. No suite runs the real re-raise functions with the stop machine.

WHAT THE CODE SAYS WHEN IT IS RUN (this file). The premise is partly wrong in the present firmware: since review round 4 of the Gentle executor (R1) the lease NEVER resumes a stopped charger: a stop that is
verified stays in force to the end of the lease, there is no automatic resume and no source write by the lease engine (test_gentle_charge_executor.py proves it with the transparent re-raise). So a raise at a
resume cannot happen. What is true, and is pinned here with the REAL re-raise functions joined (a second C++ process answers them):

  [1] the stop night   an import breach to the floor and a stop requested, verified; then 22 minutes of an 8.5 kW house with the charger off and a plan asking 185 A every 300 s: the re-raise count DOES keep
                       counting while the charger is off (it passes 20 and reaches 90), yet register 230 is never raised and the source word is never written again (no resume); the owner's END then restores
                       register 230 exactly (185 A) with no source write by the lease. If a later change makes the lease resume, or lets a raise through while the stop holds, this fails and must be looked at together
                       with the count (it has to be earned again after a resume, on the newest CT sample)
  [2] the newest sample  one single 15 s tick of 10 kW (under the 11 kW ceiling, so no protective write) shortly before the dwell would let the first raise through resets the count: the first raise of that
                       night comes at least 300 s after the spike. The count judges the LARGER of the 30 s mean and the newest sample
  [3] mutation         a copy of the firmware YAML whose tracker call passes the mean twice ('rr_ok, ct_ok, mean_w, mean_w,': only the mean is judged at the lease tick) raises at the dwell, at 645 s, whatever the spike:
                       [2] fails. (test_fw25_reraise.py S2 still resets the count one tick later through the mean, so none of its nights changes: that is the gap.)

Nothing is flashed or installed. The C++ is the real runtime header and the lease tick is the real firmware text. Writes only below the temporary directory.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import test_fw25_reraise as RR  # noqa: E402

CHK = H.Checker()
check = CHK.check
ds = RR.ds
gm = RR.gm

TOU_TIMES = (0, 100, 200, 600, 1200, 2000)     # HHMM decimal: slot 3 = 02:00..06:00 is the running slot at 03:00 (the executor suite's own table)
SPIKE_AT = (540, 570)                          # seconds after the forced decrease: just before the 600 s dwell, one tick of 10 kW
TRACKER_OLD = "rr_ok, ct_ok, mean_w, latest_w,"
TRACKER_NEW = "rr_ok, ct_ok, mean_w, mean_w,"


def set_tou(r, sources=(0, 0, 1, 0, 0, 0), hour=3, minute=0):
    for i, t in enumerate(TOU_TIMES):
        r.sim.bank[250 + i] = t
    for i, s_ in enumerate(sources):
        r.sim.bank[274 + i] = s_
    r.sim.hour, r.sim.minute = hour, minute


def stop_night(fw, exe):
    """The breach to the floor, the stop requested and verified, 90 ticks (22.5 minutes) of an 8.5 kW house with the charger off and a plan of 185 A every 300 s; returns (rig, max count, writes at the end of the suspension)."""
    r = RR.Rig(fw, exe)
    set_tou(r)
    r.plan(0)
    r.sim.turn_on_switch("gentle_charge_write_enable")
    r.sim.execute("gentle_charge_start")
    for _ in range(4):
        r.tick(15, grid=14000.0)
    for _ in range(4):
        r.tick(15, grid=2000.0, batt=-50.0)
    mx = 0
    for k in range(90):
        if k % 20 == 0:
            r.plan(185)
        r.tick(15, grid=8500.0, batt=-50.0)
        mx = max(mx, r.g["gentle_rr_ok_ticks"])
    return r, mx, list(r.writes230())


def spike_night(fw, exe, spike_at):
    r = RR.Rig(fw, exe)
    RR.forced_first(r, 11200.0)
    grid = (lambda t: 3000.0) if spike_at is None else (lambda t: 10000.0 if spike_at <= t < spike_at + 15 else 3000.0)
    out = RR.history(r, 1800, grid, 185)
    forced = r.g["gentle_forced_writes"]
    r.close()
    return out, forced


def spike_cases(fw, exe, emit):
    base, f0 = spike_night(fw, exe, None)
    emit("2: control, a calm night after one forced decrease: the first raise comes at the dwell (600 s plus the next plan), 645 s, one forced decrease", bool(base) and base[0][0] == 645 and f0 == 1, f"{base} {f0}")
    for at in SPIKE_AT:
        out, f = spike_night(fw, exe, at)
        emit(f"2: ONE 15 s tick of 10 kW at {at} s (under the ceiling: no protective write, forced decreases still 1): the count restarts and the first raise comes at least 300 s after the spike",
             bool(out) and out[0][0] >= at + 300 and out[0][0] > base[0][0] and f == 1, f"{out} {f} (calm night {base[:1]})")


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("pr96cov_fw25_rrs_")
    try:
        exe = tmp / "fw25_reraise_harness.exe"
        r0 = H.build(cxx, HERE / "fw25_reraise_harness.cpp", [H.INCLUDE], exe)
        check("the re-raise harness builds with -Wall -Wextra -Wpedantic -Werror", r0.returncode == 0, r0.stderr.decode("utf-8", "replace")[:500])
        if r0.returncode != 0:
            CHK.finish("pr96cov fw25 reraise stop")
        fix_fw = ds.load_firmware_text(RR.LIVE_TEXT)
        print("[1] the stop night with the real re-raise functions")
        r, mx, w = stop_night(fix_fw, exe)
        check("1 setup: a breach to the floor (forced decrease to 120 A), the stop requested and VERIFIED: the source word of the running slot is cleared and the stop is in force", w == [120] and r.g["gentle_stop_state"] == 2 and r.sim.bank[276] == 0 and r.g["gentle_forced_writes"] == 1,
              f"{w} state {r.g['gentle_stop_state']} src {r.sim.bank[276]} forced {r.g['gentle_forced_writes']}")
        check("1 the re-raise count keeps counting while the charger is OFF (8.5 kW house: the margin test passes): it passes 20 and reaches 90 or more", mx >= 90, str(mx))
        check("1 yet register 230 is never raised: after 22.5 minutes with a plan of 185 A every 5 minutes the only write is still the forced decrease", r.writes230() == [120] and r.g["gentle_v_a"] == 120, str(r.writes230()))
        check("1 and no automatic RESUME: the source word of the slot is never written again and the stop stays in force", r.sim.bank[276] == 0 and r.g["gentle_stop_state"] == 2 and not any(k == "write" and a == 276 and v[0] == 1 for k, a, v, o in r.sim.modbus_log), f"src {r.sim.bank[276]} state {r.g['gentle_stop_state']}")
        r.tick(15, grid=2000.0, batt=-50.0)
        r.press_end()
        for _ in range(12):
            r.tick(15, grid=2000.0, batt=-50.0)
            if not r.g["gentle_snapshot_valid"]:
                break
        check("1 the owner's END restores register 230 exactly (120 A then 185 A) and closes the lease cleanly; the lease engine writes no source word (the stopped Grid tick is left for the later baseline re-tick)",
              r.writes230() == [120, 185] and r.status() == gm.kStatusRestoredOk and r.g["gentle_snapshot_valid"] is False and r.sim.bank[276] == 0, f"{r.writes230()} {r.status()} src {r.sim.bank[276]}")
        r.close()

        print("[2] the newest CT sample is judged, not only the mean")
        spike_cases(fix_fw, exe, check)

        print("[3] mutation: only the mean is judged at the lease tick")
        check("the tracker call text occurs exactly once in the firmware", RR.LIVE_TEXT.count(TRACKER_OLD) == 1, str(RR.LIVE_TEXT.count(TRACKER_OLD)))
        mut_fw = ds.load_firmware_text(RR.LIVE_TEXT.replace(TRACKER_OLD, TRACKER_NEW))
        got: list[str] = []
        spike_cases(mut_fw, exe, lambda n, ok, d="": ok or got.append(n))
        check("mutant caught: with the mean judged twice a single 10 kW tick no longer restarts the count (the raise comes at the dwell, 645 s)", len(got) == 2 and all(n.startswith("2: ONE 15 s tick") for n in got), str(got))
        CHK.finish("pr96cov fw25: the re-raise count with the Gentle stop (no resume, no raise while stopped) and the newest sample")
    finally:
        H.cleanup(tmp)


if __name__ == "__main__":
    main()
