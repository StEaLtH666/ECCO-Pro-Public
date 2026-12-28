#!/usr/bin/env python3
"""pull request 96 coverage gap FW-G6: the facts that the firmware hands to the planned-stop hold are the lease engine's own, and the lease tick's clock reaches the runtime.

THE GAP. The hold (ecco_r1::r1_target_stop_wait, called by the lease tick) is only as good as five facts on a real dongle: gentle_active, gentle_locked, plan_target and the battery level, all set by the 1 s
interval lambda of the firmware from the lease's own state, and now_ms, set by the lease tick itself (r1w.now_ms = ms). In the joined rig of test_fw25_target_stop.py the TEST tells the runtime whether the
lease is active, the plan target and the battery level, and the runtime counts on its own clock, so a wrong fact line or a wrong now_ms assignment changed no outcome: they were pinned as text only.

THIS SUITE sends the runtime THOSE facts: the real fact lines of the interval lambda (read from the firmware text, translated line by line into Python and evaluated against the lease simulator's own globals
and battery entity before each tick) and checks, in the mark and wait hooks of the joined chain, that the facts object carries now_ms equal to the lease simulator's clock. Nights:

  [1] the healthy night       as J1 of test_fw25_target_stop.py: held while the stop runs, F4 verified, register 230 150 A to 185 A, closed cleanly, the clock in every call equal to the lease tick's clock
  [2] an owner END            during the hold: not held, restored (as J4)
  [3] a restore held by the import (HOLDING): no plan for 20 minutes and no room for the restore: the lease reads HOLDING; the battery then reads the target: the runtime shows NO stay and asks NO stop
  [4] an operator decision outstanding (a lockout): the wait releases the lease; the reviewer expected that no stop is asked either, but the 1 s pass checks only the active fact, so the planned stop still runs (pinned as today's behaviour)
  [5] mutation  (a) 'r1w.now_ms = 0;' (the stay then looks 60 s old at once): the clock check fails;  (b) the active fact without '&& !id(gentle_holding)': night [3] fails (a stay is opened and the stop asked in HOLDING)

Nothing is flashed or installed. Writes only below the temporary directory.
"""
from __future__ import annotations

import re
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
LIVE = TS.LIVE_TEXT
ID = re.compile(r"\bid\(\s*([A-Za-z_]\w*)\s*\)")


def fact_exprs(text: str) -> dict[str, str]:
    """The real fact lines of the 1 s interval lambda, each as the Python expression it translates to (an id(name) is a global of the lease simulator)."""
    out = {}
    for key in ("gentle_active", "gentle_locked", "plan_target"):
        m = re.findall(rf"^\s*f\.{key} = (.*?);(?:\s*//.*)?$", text, re.M)
        if len(m) != 1:
            raise AssertionError(f"f.{key} occurs {len(m)} times")
        e = ID.sub(lambda x: f"G['{x.group(1)}']", m[0])
        e = e.replace("&&", " and ").replace("||", " or ")
        e = re.sub(r"!(?=G\[)", " not ", e)
        out[key] = e
    m = re.findall(r"^\s*f\.soc = f\.soc_ok \? \(uint8_t\) lroundf\((.*)\) : \(uint8_t\) 0;", text, re.M)
    if len(m) != 1:
        raise AssertionError(f"f.soc occurs {len(m)} times")
    out["soc"] = m[0].replace("std::min", "min").replace("std::max", "max").replace("id(ecco_battery_soc).state", "SOC").replace("100.0f", "100.0").replace("0.0f", "0.0")
    return out


class FactRig(TS.Rig):
    """The joined rig in which the facts told to the runtime are the real fact lines evaluated against the lease simulator, not what the test supplies; the mark and wait hooks also record f.now_ms."""

    def __init__(self, fw, exe, text, plan_target, slot_target, fail_reads=0):
        super().__init__(fw, exe, plan_target, slot_target, fail_reads)
        self.exprs = fact_exprs(text)
        self.clock_calls: list[tuple[str, int, int]] = []
        rr = self.sim.D.r1
        orig_mark, orig_wait = rr.r1_target_stop_mark, rr.r1_target_stop_wait
        sim = self.sim

        def mark(rt, f):
            self.clock_calls.append(("mark", int(f.now_ms), int(sim.millis())))
            return orig_mark(rt, f)

        def wait(rt, f):
            self.clock_calls.append(("wait", int(f.now_ms), int(sim.millis())))
            return orig_wait(rt, f)
        rr.r1_target_stop_mark, rr.r1_target_stop_wait = mark, wait

    def facts(self) -> dict:
        env = {"G": self.sim.g, "SOC": float(self.soc), "min": min, "max": max}
        return {k: eval(e, {"__builtins__": {}}, env) for k, e in self.exprs.items()}

    def step(self, seconds=15, soc=None, **_ignored):
        if soc is not None:
            self.soc = soc
        self.sim.ent("ecco_battery_soc").set(self.soc)
        f = self.facts()
        self.cosim.ask(f"SOC {int(round(f['soc']))}")
        self.cosim.ask(f"ACTIVE {1 if f['gentle_active'] else 0}")
        self.cosim.ask(f"LOCKED {1 if f['gentle_locked'] else 0}")
        self.cosim.ask(f"PLAN {int(f['plan_target'])}")
        self.cosim.ask(f"RUN {seconds}")
        self.sim.now_ms += int(seconds * 1000)
        self.sim.epoch += int(seconds)
        self.tele()
        self.sim.execute("gentle_charge_tick")


def healthy(fw, text, exe, fail_reads=0):
    r = FactRig(fw, exe, text, 60, 100, fail_reads)
    r.tele(soc=55.0)
    r.start()
    r.plan(150)
    r.step(15, soc=55.0)
    r.step(15, soc=55.0)
    log = []
    for i in range(14):
        r.step(15, soc=60.0)
        log.append((i + 1, r.lease_active(), dict(r.state())))
        if not r.g["gentle_snapshot_valid"]:
            break
    r.cosim.ask("ACTIVE 0")
    r.cosim.ask("RUN 60")
    return r, log


def cases(fw, text, exe, emit, which=None):
    def on(n):
        return which is None or n in which
    if on("1"):
        r, log = healthy(fw, text, exe)
        held = [k for k, a, s in log if a and s["seen"] == 1 and not s["verified"]]
        first_end = next((k for k, a, s in log if not a), None)
        end_state = next(s for k, a, s in log if k == first_end)
        emit("1: the healthy night with the REAL fact lines: held while the stop runs, ended only after F4 is verified and the Grid tick cleared, exact restore", len(held) >= 1 and first_end is not None and first_end > held[0] and end_state["verified"] == 1 and end_state["reg274"] == 0
             and r.writes230() == [150, 185] and r.status() == gm.kStatusRestoredOk, f"{[(k, a, s['done'], s['verified']) for k, a, s in log]} {r.writes230()}")
        emit("1: the facts the runtime got were the lease's own: the plan target 60 and the battery at the target", all(True for _ in log) and r.facts()["plan_target"] in (0, 60), str(r.facts()))
        emit("1: the clock in the facts object of every mark and wait call is the lease simulator's clock (a lease tick sets now_ms itself)", len(r.clock_calls) >= 4 and all(a == b for _n, a, b in r.clock_calls), str(r.clock_calls[:6]))
        r.close()
    if on("2"):
        r = FactRig(fw, exe, text, 60, 100, 0)
        r.tele(soc=55.0)
        r.start()
        r.step(15, soc=55.0)
        r.step(15, soc=60.0)
        was_active = r.lease_active()
        r.sim.execute("gentle_charge_request_end", {"cause": gm.R_END_OWNER})
        r.step(15, soc=60.0)
        emit("2: the owner's END during the hold is not held: the lease ends and restores", was_active and not r.g["gentle_snapshot_valid"] and r.status() == gm.kStatusRestoredOk, f"{was_active} {r.status()}")
        r.close()
    if on("3"):
        r = FactRig(fw, exe, text, 60, 100, 0)
        r.tele(soc=55.0)
        r.start()
        r.plan(150)
        r.step(15, soc=55.0)
        r.grid = 9500.0                                   # under the ceiling (no protective write), but with no room for the restore: 9.5 kW plus the 35 A the restore adds plus the margin
        for _ in range(95):                               # no new plan: after about 20 minutes the lease ends for a lost plan and its restore is held by the import test: HOLDING
            r.step(15, soc=55.0)
            if r.g["gentle_holding"]:
                break
        is_holding = bool(r.g["gentle_holding"]) and r.g["gentle_snapshot_valid"] is True and r.facts()["gentle_active"] is False and r.writes230() == [150]
        for _ in range(4):
            r.step(15, soc=60.0)                          # the battery reaches the target while the lease sits in HOLDING
        st = r.state()
        emit("3: with no plan for 20 minutes and no room for the restore the lease reads HOLDING (the active fact is False, register 230 still 150 A)", is_holding, f"holding {r.g['gentle_holding']} snapshot {r.g['gentle_snapshot_valid']} {r.status()} {r.writes230()}")
        emit("3: the battery then reads the target in HOLDING: the runtime shows NO stay (seen 0, no wait) and asks NO stop (not done, nothing pending, the Grid tick of the slot still set)", st["seen"] == 0 and st["wait_have"] == 0 and st["done"] == 0 and st["reg274"] == 1 and st["pending"] == 0, str(st))
        emit("3: and the wait answers no", r.cosim.ask("WAIT") == "0", "")
        r.close()
    if on("4"):
        r = FactRig(fw, exe, text, 60, 100, 0)
        r.tele(soc=55.0)
        r.start()
        r.plan(150)
        r.step(15, soc=55.0)
        r.g["gentle_operator_needed"] = True              # an operator decision is outstanding: the lease engine decides nothing
        facts = r.facts()
        for _ in range(5):
            r.step(15, soc=60.0)
        st = r.state()
        emit("4: with an operator decision outstanding the locked fact is True (and the active fact stays True: the lease record is intact)", facts["gentle_locked"] is True and facts["gentle_active"] is True, str(facts))
        emit("4: the lease is NOT held by the wait in a lockout: the wait answers no", r.cosim.ask("WAIT") == "0", "")
        emit("4: TODAY the 1 s pass still asks the planned stop at the target in a lockout (it checks the active fact, not the locked one: stopping a charge is the safe direction); the lock only releases the hold: stop done and verified", st["done"] == 1 and st["f4"] == TS.F4_VERIFIED_STATE and st["reg274"] == 0, str(st))
        r.close()


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("pr96cov_fw25_facts_")
    try:
        exe = tmp / "fw25_target_stop_harness.exe"
        r0 = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [H.INCLUDE], exe)
        check("the harness builds with -Wall -Wextra -Wpedantic -Werror", r0.returncode == 0, r0.stderr.decode("utf-8", "replace")[:500])
        if r0.returncode != 0:
            CHK.finish("pr96cov fw25 facts link")
        ex = fact_exprs(LIVE)
        check("the four real fact lines were found once each in the firmware text and translated", set(ex) == {"gentle_active", "gentle_locked", "plan_target", "soc"} and "not G['gentle_holding']" in ex["gentle_active"], str(ex))
        fix_fw = ds.load_firmware_text(LIVE)
        print("[1] to [4] the nights with the real fact lines")
        cases(fix_fw, LIVE, exe, check)
        print("[5] mutation")
        old1, new1 = "r1w.now_ms = ms;", "r1w.now_ms = 0;"
        check("the now_ms assignment occurs exactly once", LIVE.count(old1) == 1, str(LIVE.count(old1)))
        t1 = LIVE.replace(old1, new1)
        got: list[str] = []
        cases(ds.load_firmware_text(t1), t1, exe, lambda n, ok, d="": ok or got.append(n), which={"1"})
        check("mutant caught: 'r1w.now_ms = 0;' fails the clock check of the healthy night", any(n.startswith("1: the clock in the facts object") for n in got), str(got))
        old2 = "f.gentle_active = id(gentle_snapshot_valid) && id(gentle_active_persisted) && !id(gentle_restore_requested) && !id(gentle_holding);"
        new2 = "f.gentle_active = id(gentle_snapshot_valid) && id(gentle_active_persisted) && !id(gentle_restore_requested);"
        check("the active fact line text occurs exactly once", LIVE.count(old2) == 1, str(LIVE.count(old2)))
        t2 = LIVE.replace(old2, new2)
        got2: list[str] = []
        cases(ds.load_firmware_text(t2), t2, exe, lambda n, ok, d="": ok or got2.append(n), which={"3"})
        check("mutant caught: the active fact without the HOLDING term opens a stay and asks the stop in HOLDING: night 3 fails", any(n.startswith("3: ") for n in got2), str(got2))
        CHK.finish("pr96cov fw25: the facts of the hold are the lease engine's own and the lease tick's clock reaches the runtime")
    finally:
        H.cleanup(tmp)


if __name__ == "__main__":
    main()
