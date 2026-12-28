#!/usr/bin/env python3
"""pull request 96 coverage gap FW-G2: what the lease still does on a HELD tick (protective decrease, plan request, stop machine) while the planned stop runs.

THE GAP. The hold of item D7 (firmware lease tick, ecco_r1::r1_target_stop_wait) makes a planned stop that runs beside a live, deciding lease the normal nightly case: the lease no longer ends at the first
reading at the plan target but is held for up to 16 lease ticks (4 minutes; 60 s per stay) while the stop is verified. The protection must keep working during those ticks. Every joined night of
test_fw25_target_stop.py keeps the import at 2 kW and sends no plan during the hold, so nothing showed that a breach is still answered, that no raise of register 230 is written while the stop is pending, or
that the restore waits for a stop that is verified and for an import that has room. A copy of the firmware whose held tick simply returns ("a held tick decides nothing") passed every suite.

Joined rig of test_fw25_target_stop.py (the real lease tick of the firmware YAML in registry/tests/_gentle_sim.py, in lockstep with the real C++ runtime process), a SLOW stop (14 failed reads: the hold
lasts four lease ticks) and a plan write that lies more than the 90 s settle behind the target (a forced decrease waits 90 s after any write of register 230):

  [1] night 1   the import is 11.3 kW (the ceiling is 11 kW) on the second and third held tick: a forced decrease below 150 A is written at once (one forced decrease), the lease still ends no later than 60 s
                into the stay, register 230 returns to 185 A once, only after the stop is VERIFIED, and no raise was granted while the stop was pending
  [1b]          the same breach but the import stays high after the hold: the restore is NOT written (the gate holds it) until the import has room
  [2] night 2   a new plan asking 185 A arrives on a held tick: nothing raises register 230 while the stop is pending (the only raise is the exact restore, after the stop is verified)
  [3] night 3   night 1 with the REAL re-raise functions joined as well (a second C++ process answers them) and a plan raise during the hold: nothing is asked before 20 stable ticks are counted
  [4] mutation  a copy of the firmware in which a held tick returns ("a held tick decides nothing") fails night 1 (no forced decrease during the hold)

Nothing is flashed or installed; the C++ is the real runtime header and the lease tick is the real firmware text, not ESPHome timing or the inverter. Writes only below the temporary directory.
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
import test_fw25_target_stop as TS  # noqa: E402

CHK = H.Checker()
check = CHK.check
ds = TS.ds

PRE_TICKS = 8        # calm ticks at 55 percent after the plan's write of 150 A: 120 s, past the 90 s settle of a forced decrease
BREACH_W = 11300.0   # the import ceiling of the lease is 11,000 W


class RealBoth(TS.RealR1):
    """The planned-stop runtime of test_fw25_target_stop.py plus the three pure functions of the re-raise answered by a second real C++ process."""

    def __init__(self, cosim, rr_cosim):
        super().__init__(cosim)
        self._rr = RR.RealR1(rr_cosim)
        self.kReraiseStableTicks, self.kReraiseStepA = self._rr.kReraiseStableTicks, self._rr.kReraiseStepA

    def r1_reraise_track(self, *a):
        return self._rr.r1_reraise_track(*a)

    def r1_reraise_target(self, *a):
        return self._rr.r1_reraise_target(*a)

    def r1_reraise_request(self, *a):
        return self._rr.r1_reraise_request(*a)


def hold_night(fw, exe, spikes=(), high_after=False, plan_at=None, plan_req=185, rr_cosim=None, max_ticks=16, fail_reads=14, plan_target=60, slot_target=100):
    """A started lease at the plan target 60 (the slot's own target is 100): the plan lowers register 230 to 150 A, PRE_TICKS calm ticks at 55 percent, then the battery reads the target on every tick.
    The import is BREACH_W on the held ticks in `spikes` (1 = the first tick at the target), 2 kW otherwise; high_after keeps it high from the tick after the last spike. A plan of `plan_req` arrives at the
    tick `plan_at`. Returns (rig, one tuple per tick: tick index, lease active, runtime state, register 230 writes so far, forced writes, re-raise count)."""
    r = TS.Rig(fw, exe, plan_target, slot_target, fail_reads)
    if rr_cosim is not None:
        r.sim.D.r1 = RealBoth(r.cosim, rr_cosim)
    r.tele(soc=55.0)
    r.start()
    assert r.g["gentle_active_persisted"], r.status()
    r.plan(150)
    for _ in range(PRE_TICKS):
        r.step(15, soc=55.0)
    assert r.writes230() == [150], r.writes230()
    last = max(spikes) if spikes else 0
    log = []
    for i in range(max_ticks):
        k = i + 1
        if plan_at == k:
            r.plan(plan_req)
        r.grid = BREACH_W if (k in spikes or (high_after and k > last and last)) else 2000.0
        r.step(15, soc=float(plan_target))
        log.append((k, r.lease_active(), dict(r.state()), list(r.writes230()), r.g["gentle_forced_writes"], r.g["gentle_rr_ok_ticks"]))
        if not r.g["gentle_snapshot_valid"]:
            break
    r.cosim.ask("ACTIVE 0")
    r.cosim.ask("RUN 60")
    return r, log


def night1(fw, exe, emit):
    r, log = hold_night(fw, exe, spikes=(2, 3))
    w = r.writes230()
    first_end = next((k for k, a, s, ww, f, rr in log if not a), None)
    emit("1: setup: the lease is held while the stop runs (the first four ticks at the target are active and the stop is pending)", [a for k, a, s, ww, f, rr in log][:4] == [True, True, True, True] and log[1][2]["pending"] == 1, str([(k, a, s["pending"]) for k, a, s, ww, f, rr in log][:5]))
    emit("1: a breach on the second and third held tick is answered at the third (the first the settle allows): a forced decrease of register 230 below 150 A, ONE forced decrease, written while the lease is still held",
         len(w) >= 2 and w[1] < 150 and log[2][4] == 1 and log[2][3] == [150, w[1]] and log[2][1] is True, f"{w} {[(k, ww, f) for k, a, s, ww, f, rr in log][:4]}")
    emit("1: the lease still ends no later than 60 s into the stay (at the fifth or sixth tick), as without a breach", first_end is not None and 5 <= first_end <= 6, str(first_end))
    emit("1: no other write of register 230 during the hold: nothing raised it while the stop was pending", all(ww == [150, w[1]] for k, a, s, ww, f, rr in log[2:first_end or len(log)]), str([ww for k, a, s, ww, f, rr in log]))
    raises = r.sim.D.r1.raise_log
    emit("1: no raise was granted while the stop was pending (every raise the lease asked for while F4 ran was refused by the gate)", not any(ok and pend for ok, pend in raises) and any(not ok for ok, pend in raises), str(raises))
    emit("1: register 230 returns to 185 A exactly once, as the last write, only after F4 is VERIFIED and the Grid tick is cleared; one forced decrease in all", w == [150, w[1], 185] and r.state()["f4"] == TS.F4_VERIFIED_STATE and r.state()["reg274"] == 0 and r.g["gentle_forced_writes"] == 1 and sum(1 for ok, pend in raises if ok) == 1 and [pend for ok, pend in raises if ok] == [False], f"{w} {r.state()} {raises}")
    emit("1: the lease closes cleanly (RESTORED OK, snapshot cleared)", r.status() == TS.gm.kStatusRestoredOk and r.g["gentle_snapshot_valid"] is False, r.status())
    r.close()
    # 1b: the import stays high after the hold
    rh, lh = hold_night(fw, exe, spikes=(2, 3), high_after=True, max_ticks=16)
    wh = rh.writes230()
    emit("1b: the import stays at 11.3 kW after the hold: the exact restore (185 A) is NOT written while the import has no room, and the lease is still owed (not closed)", 185 not in wh and rh.g["gentle_snapshot_valid"] is True and rh.status() != TS.gm.kStatusRestoredOk, f"{wh} {rh.status()}")
    emit("1b: nothing in that time raised register 230 above the forced value (only decreases, at most three forced ones)", all(wh[i] >= wh[i + 1] for i in range(len(wh) - 1)) and rh.g["gentle_forced_writes"] <= 3, str(wh))
    rh.close()


def night2(fw, exe, emit):
    r, log = hold_night(fw, exe, plan_at=2, plan_req=185)
    w = r.writes230()
    raises = r.sim.D.r1.raise_log
    emit("2: a plan asking 185 A arrives on the second held tick (no breach): register 230 is not raised while the stop is pending; the only raise is the exact restore at the end", w == [150, 185] and not any(ok and pend for ok, pend in raises), f"{w} {raises}")
    emit("2: ...and that restore comes after F4 is VERIFIED, as in a night with no plan", r.state()["f4"] == TS.F4_VERIFIED_STATE and [pend for ok, pend in raises if ok] == [False] and r.status() == TS.gm.kStatusRestoredOk, f"{r.state()} {raises} {r.status()}")
    emit("2: the plan really arrived on the held tick (its sequence moved on), so the night above had a plan to act on", r.g["gentle_plan_seq"] >= 2, str(r.g["gentle_plan_seq"]))
    r.close()


def night3(fw, exe, rr_exe, emit):
    rr_cosim = H.Interactive(rr_exe)
    try:
        r, log = hold_night(fw, exe, spikes=(2, 3), plan_at=4, plan_req=185, rr_cosim=rr_cosim)
        w = r.writes230()
        first_end = next((k for k, a, s, ww, f, rr in log if not a), None)
        emit("3: with the REAL re-raise functions joined: the forced decrease of the breach still comes during the hold", len(w) >= 2 and w[1] < 150 and log[2][4] == 1 and log[2][1] is True, f"{w} {[(k, f) for k, a, s, ww, f, rr in log][:4]}")
        emit("3: a plan raise to 185 A on the fourth held tick asks nothing: the stable count stays below 20 on every tick of the hold and no write above the forced value happens before the restore",
             all(rr < 20 for k, a, s, ww, f, rr in log) and all(ww == [150, w[1]] for k, a, s, ww, f, rr in log[2:(first_end or len(log))]), str([(k, rr, ww) for k, a, s, ww, f, rr in log]))
        emit("3: the exact restore to 185 A is the last write, after F4 is verified, and the lease closes cleanly", w == [150, w[1], 185] and r.state()["f4"] == TS.F4_VERIFIED_STATE and r.status() == TS.gm.kStatusRestoredOk, f"{w} {r.state()} {r.status()}")
        r.close()
    finally:
        rr_cosim.close()


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("pr96cov_fw25_hold_")
    try:
        exe = tmp / "fw25_target_stop_harness.exe"
        rr_exe = tmp / "fw25_reraise_harness.exe"
        r1 = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [H.INCLUDE], exe)
        r2 = H.build(cxx, HERE / "fw25_reraise_harness.cpp", [H.INCLUDE], rr_exe)
        check("the two harnesses build with -Wall -Wextra -Wpedantic -Werror", r1.returncode == 0 and r2.returncode == 0, (r1.stderr + r2.stderr).decode("utf-8", "replace")[:600])
        if r1.returncode != 0 or r2.returncode != 0:
            CHK.finish("pr96cov fw25 hold protection")
        fix_fw = ds.load_firmware_text(TS.LIVE_TEXT)
        assert TS.LIVE_TEXT.count(TS.WAIT_CALL) == 1
        print("[1] night 1: a breach on held ticks")
        night1(fix_fw, exe, check)
        print("[2] night 2: a plan on a held tick")
        night2(fix_fw, exe, check)
        print("[3] night 3: the real re-raise functions joined")
        night3(fix_fw, exe, rr_exe, check)
        print("[4] mutation: a held tick decides nothing")
        mut_fw = ds.load_firmware_text(TS.LIVE_TEXT.replace(TS.WAIT_CALL, "            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) return;\n"))
        got: list[str] = []
        night1(mut_fw, exe, lambda n, ok, d="": ok or got.append(n))
        night2(mut_fw, exe, lambda n, ok, d="": ok or got.append(n))
        check("mutant caught: the firmware whose held tick returns (decides nothing) fails the nights", bool(got), "every check passed")
        check("the mutant fails night 1 at the forced decrease during the hold (the protection is gone while the stop runs)", any(n.startswith("1: a breach on the second and third held tick") for n in got), str(got[:3]))
        CHK.finish("pr96cov fw25: the lease keeps protecting while the planned stop holds it (breach answered, no raise while pending, restore after the stop and with room)")
    finally:
        H.cleanup(tmp)


if __name__ == "__main__":
    main()
