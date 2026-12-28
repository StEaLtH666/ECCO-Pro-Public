#!/usr/bin/env python3
"""pull request 96 coverage gap FW-G3: what the lease engine does once the planned stop has REALLY cleared the Grid tick (the shared inverter state of the joined proof).

THE GAP. In the joined nights of test_fw25_target_stop.py the planned stop (F4) clears the Grid tick in the C++ world only. The lease simulator has its own register bank and a battery that keeps charging
at 8 kW, so the real lease tick never saw the charge stop, the source word change or a poll cache without a running Grid slot. What the lease does next (the end at the target or the end for charging over,
its own stop machine, its restore reads, a possible foreign-change lockout) is the nightly path after the D7 fix, and no suite simulated it.

THE MIRROR. A rig built on the rig of test_fw25_target_stop.py (real lease tick of the firmware YAML joined to the real C++ runtime) that, after each run of the C++ process, copies what the runtime shows
into the lease simulator: when the Grid tick of the running slot is cleared (STATE field reg274) the source word of that slot is cleared in the lease simulator's own register bank, the battery charge power
reads 50 W from that tick, and one poll later the C++ process is told that the fresh table has no running Grid slot (SLOTTARGET -1). The lease engine then meets what a real night would show it.

  [1] fast stop   the lease ends once, register 230 goes 150 A to 185 A exactly once and only AFTER the stop is verified, the lease engine writes NO source word (the Grid tick stays cleared for the later baseline
                  re-tick), no operator lockout, status RESTORED OK, no event
  [2] slow stop   the same with a slow stop (14 failed reads): held while the stop runs, the lease ends within the 60 s bound, at most the one documented NOT_VERIFIED event, the restore after the stop is verified
  [3] mutation    a copy of the firmware without the hold block (the text before the fix) ends the lease at the first reading at the target: the Grid source word is still set in the lease simulator's bank and
                  the battery is still charging when the lease is over, so the checks fail ([1] and [2])

Nothing is flashed or installed. Writes only below the temporary directory.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import test_fw25_target_stop as TS  # noqa: E402

CHK = H.Checker()
check = CHK.check
ds = TS.ds
gm = TS.gm

TOU_TIMES = (0, 100, 200, 600, 1200, 2000)      # slot 1 (00:00 to 01:00) is the running slot at 00:30 and carries the Grid tick, as in the C++ harness


class MirroredRig(TS.Rig):
    """The joined rig plus the mirror of the runtime's inverter state into the lease simulator (see the module docstring)."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for i, t in enumerate(TOU_TIMES):
            self.sim.bank[250 + i] = t
        for i, s_ in enumerate((1, 0, 0, 0, 0, 0)):
            self.sim.bank[274 + i] = s_
        self.sim.hour, self.sim.minute = 0, 30
        self.mirrored = False
        self.polls_since = 0

    def step(self, seconds=15, soc=None, late_soc=None, table_unknown_s=0, skip_s=0):
        if soc is not None:
            self.soc = soc
        self.cosim.ask(f"SOC {int(round(self.soc))}")
        self.cosim.ask(f"ACTIVE {1 if self.lease_active() else 0}")
        self.cosim.ask(f"RUN {seconds - table_unknown_s - skip_s}")
        if self.state()["reg274"] == 0 and not self.mirrored:
            self.sim.bank[274] = 0             # the Grid tick of the running slot, as the lease simulator's own register bank holds it
            self.batt = -50.0                  # the charge has stopped
            self.mirrored = True
            self.polls_since = 0
        elif self.mirrored:
            self.polls_since += 1
            if self.polls_since == 1:
                self.cosim.ask("SLOTTARGET -1")   # one poll later the fresh table has no running Grid slot
        self.sim.now_ms += int(seconds * 1000)
        self.sim.epoch += int(seconds)
        self.tele()
        self.sim.execute("gentle_charge_tick")


def mirrored_night(fw, exe, fail_reads=0, max_ticks=14):
    r = MirroredRig(fw, exe, 60, 100, fail_reads)
    r.tele(soc=55.0)
    r.start()
    assert r.g["gentle_active_persisted"], r.status()
    r.plan(150)
    r.step(15, soc=55.0)
    r.step(15, soc=55.0)
    log = []
    for i in range(max_ticks):
        r.step(15, soc=60.0)
        log.append((i + 1, r.lease_active(), dict(r.state()), list(r.writes230())))
        if not r.g["gentle_snapshot_valid"]:
            break
    r.cosim.ask("ACTIVE 0")
    r.cosim.ask("RUN 60")
    return r, log


def source_writes(r):
    return [(a, v) for k, a, v, o in r.sim.modbus_log if k == "write" and 274 <= a <= 279]


def cases(fw, exe, emit, which=None):
    def on(n):
        return which is None or n in which
    if on("1"):
        r, log = mirrored_night(fw, exe, 0)
        raises = r.sim.D.r1.raise_log
        n_end = sum(1 for k, a, s, w in log if not a)
        emit("1: the lease ends once (at the second tick: the first holds it while the stop is asked and runs)", n_end == 1 and log[0][1] is True and log[-1][1] is False and not r.g["gentle_snapshot_valid"], str([(k, a) for k, a, s, w in log]))
        emit("1: register 230 goes 150 A to 185 A exactly once, and the raise was granted only when the stop was no longer pending", r.writes230() == [150, 185] and [pend for ok, pend in raises if ok] == [False] and len([1 for ok, pend in raises if ok]) == 1, f"{r.writes230()} {raises}")
        emit("1: the stop was VERIFIED before the lease ended (Grid tick cleared in the runtime, in the lease simulator's bank and the battery charging nothing)", r.state()["f4"] == TS.F4_VERIFIED_STATE and r.state()["reg274"] == 0 and r.sim.bank[274] == 0 and r.batt == -50.0, f"{r.state()} {r.sim.bank[274]} {r.batt}")
        emit("1: the lease engine itself writes NO source word (the cleared Grid tick stays for the later baseline re-tick)", source_writes(r) == [], str(source_writes(r)))
        emit("1: no operator lockout, no unreadable record, status restored, no event", not r.g["gentle_operator_needed"] and not r.g["gentle_recovery_metadata_corrupt"] and r.status() == gm.kStatusRestoredOk and r.state()["events"] == 0, f"{r.status()} {r.state()['events']}")
        r.close()
    if on("2"):
        r, log = mirrored_night(fw, exe, 14)
        raises = r.sim.D.r1.raise_log
        first_end = next((k for k, a, s, w in log if not a), None)
        emit("2: slow stop: the lease is held while the stop runs and ends within the 60 s bound (fifth or sixth tick)", first_end is not None and 5 <= first_end <= 6 and all(a for k, a, s, w in log[:4]), str([(k, a) for k, a, s, w in log]))
        emit("2: slow stop: at most the one documented NOT_VERIFIED event, and register 230 goes 150 A to 185 A exactly once, after the stop is verified", r.state()["events"] <= 1 and r.writes230() == [150, 185] and [pend for ok, pend in raises if ok] == [False], f"{r.state()['events']} {r.writes230()} {raises}")
        emit("2: slow stop: the stop ends verified, the mirror shows the Grid tick cleared and the charge stopped, the lease engine wrote no source word and no lockout arose", r.state()["f4"] == TS.F4_VERIFIED_STATE and r.state()["reg274"] == 0 and r.sim.bank[274] == 0 and source_writes(r) == [] and not r.g["gentle_operator_needed"] and r.status() == gm.kStatusRestoredOk,
             f"{r.state()} {r.sim.bank[274]} {source_writes(r)} {r.status()}")
        r.close()


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("pr96cov_fw25_mir_")
    try:
        exe = tmp / "fw25_target_stop_harness.exe"
        r0 = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [H.INCLUDE], exe)
        check("the harness builds with -Wall -Wextra -Wpedantic -Werror", r0.returncode == 0, r0.stderr.decode("utf-8", "replace")[:500])
        if r0.returncode != 0:
            CHK.finish("pr96cov fw25 mirrored night")
        fix_fw = ds.load_firmware_text(TS.LIVE_TEXT)
        hold = TS.WAIT_BLOCK[TS.WAIT_BLOCK.index("          if (t.target_reached) {"):]
        check("the hold block occurs exactly once in the firmware text (for the mutant)", TS.LIVE_TEXT.count(hold) == 1, str(TS.LIVE_TEXT.count(hold)))
        print("[1] and [2] the mirrored nights")
        cases(fix_fw, exe, check)
        print("[3] mutation: the hold block removed (the text before the fix)")
        mut_fw = ds.load_firmware_text(TS.LIVE_TEXT.replace(hold, ""))
        got: list[str] = []
        cases(mut_fw, exe, lambda n, ok, d="": ok or got.append(n))
        check("mutant caught: without the hold block the mirrored night fails (the lease ends before the stop, the Grid tick is still set and the battery still charging)", bool(got), "every check passed")
        check("the mutant is caught by the verified-stop check of the fast stop night", any(n.startswith("1: the stop was VERIFIED before the lease ended") for n in got), str(got[:3]))
        CHK.finish("pr96cov fw25: the lease engine after the planned stop cleared the Grid tick (mirrored state, fast and slow stop)")
    finally:
        H.cleanup(tmp)


if __name__ == "__main__":
    main()
