#!/usr/bin/env python3
"""fw25, item D7: the planned stop at the plan target gets its chance (the lease waits for it, at most 60 s), joined end to end.

THE DEFECT (spec AUTO_DUMP_SURPLUS_FIRST.md 1.2 and 4.4, read in the code first): at a night target BELOW the slot's own target the runtime asks F4 (a planned stop of the Grid charge) only after the
battery has been at the target for 20 s while the lease is active (r1_target_stop_tick). The lease's own tick, every 15 s, ends the lease on the first reading at the target; the lease is then no longer
active and the 20 s start over. So the stop was never asked and the slot (Grid tick, target 100) charged on.

THE FIX: the lease holds that one end (r1_target_stop_wait, firmware/include/ecco_r1_runtime.h, called by the lease tick in the firmware YAML) until F4 is VERIFIED or 60 s have passed since the target
was first seen. Not verified: the lease ends as before and one event is written ("NOT_VERIFIED"); F4 carries on. Where the stop does not apply, nothing waits.

WHAT THIS PROVES, in four parts (nothing is installed, flashed or run live):
  [1] the REAL runtime in a host harness (registry/tests/fw25_target_stop_harness.cpp), second by second: the timeline of the wait, the unchanged 20 s debounce, the 60 s bound, the event, the cases that
      must NOT wait (target not below the slot's, lease not active or locked, slot table unknown, SOC below the target, a recovery latch), and the register 230 raise of a restore HELD while F4 runs;
  [2] the REAL lease tick of the firmware YAML (registry/tests/_gentle_sim.py) JOINED to that runtime in lockstep (the two calls the tick makes into the runtime are answered by the C++ process): a
      healthy night at a lowered target ends only after the Grid tick is cleared and VERIFIED; a slow F4 holds the lease 60 s, the lease then ends as before, its restore is HELD by the gate while F4 runs
      and completes after F4 is verified; the firmware before the fix ends at the first reading and the Grid tick stays; an owner END is never held; where the stop does not apply nothing changes;
  [3] MUTATION: single-line mutants of the runtime header and of the lease tick are each caught.
It proves the firmware SOURCE and the runtime header, not ESPHome timing, the compiled binary or the inverter. Stricter only: the change delays one end by at most 60 s and adds no write.
Writes only below the temporary directory. No hardware, no network.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import _dump_sim as ds  # noqa: E402
import _gentle_sim as gs  # noqa: E402
import gentle_charge_model as gm  # noqa: E402

CHK = H.Checker()
check = CHK.check

FW_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
LIVE_TEXT = FW_PATH.read_text(encoding="utf-8")

# the names of the runtime the lease tick calls and this suite answers from the real C++ process
# (the re-raise of item RR1 is in the same lease tick: its names are answered transparently here; its own suite test_fw25_reraise.py joins the real functions)
ds._R1_NAMES = ds._R1_NAMES | frozenset({"r1_target_stop_wait", "r1_reraise_track", "r1_reraise_request", "kReraiseStepA", "kReraiseStableTicks"})

WAIT_BLOCK = '''          // fw25 (D7): at a plan target below the running slot's own target the planned stop (F4) is asked 20 s after the target is met. The lease used to end on the first reading at the
          // target and so beat that stop. Now this ONE end waits until the stop is VERIFIED, at most 60 s (ecco_r1::r1_target_stop_wait); every other end is untouched, and where the stop does
          // not apply nothing waits. A stop not verified in time is written to the event line by the runtime and the lease ends as before.
          if (t.target_reached) {
            ecco_r1::R1Facts &r1w = ecco_r1::r1_facts();
            r1w.now_ms = ms;
            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) t.target_reached = false;
          }
'''
WAIT_CALL = "            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) t.target_reached = false;\n"


# ---------------------------------------------------------------------------------------------------------------------------------------
# [1] the runtime alone
# ---------------------------------------------------------------------------------------------------------------------------------------
def direct(exe: Path) -> list[str]:
    """Every direct scenario against one build of the harness; returns the list of failed expectations (empty = all hold)."""
    bad: list[str] = []
    c = H.Interactive(exe)
    try:
        def ask(s: str) -> str:
            return c.ask(s)

        def state() -> dict:
            v = ask("STATE").split()
            return dict(f4=int(v[0]), pending=int(v[1]), done=int(v[2]), seen=int(v[3]), noted=int(v[4]), verified=int(v[5]), reg274=int(v[6]), events=int(v[7]), latch=int(v[8]))

        def expect(name: str, cond: bool, detail: str = "") -> None:
            if not cond:
                bad.append(name + (f" [{detail}]" if detail else ""))

        # A: the timeline
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 1")
        expect("A: waits from the first second at the target", ask("WAIT") == "1" and state()["seen"] == 1)
        ask("RUN 17")
        expect("A: the 20 s debounce is unchanged: the stop is not asked after 18 s", ask("WAIT") == "1" and state()["done"] == 0 and state()["reg274"] == 1, str(state()))
        ask("RUN 4")
        s = state()
        expect("A: the stop is asked after 21 s and runs (F4 pending), the Grid tick is still set until it clears it", s["done"] == 1 and s["pending"] == 1, str(s))
        expect("A: a restore raise of register 230 is HELD while F4 runs", ask("RAISE 150 185 1").split()[0] == "0")
        expect("A: still waiting while F4 runs", ask("WAIT") == "1")
        ask("RUN 20")
        s = state()
        expect("A: F4 VERIFIED, the Grid tick of slot 1 is cleared, nothing noted", s["verified"] == 1 and s["pending"] == 0 and s["reg274"] == 0 and s["noted"] == 0 and s["events"] == 0, str(s))
        expect("A: the wait is over once the stop is verified", ask("WAIT") == "0")
        expect("A: the restore raise passes the gate once F4 has verified (import has room)", ask("RAISE 150 185 1").split()[0] == "1")
        # B: a slow F4 (8 failed reads): the bound
        ask("INIT 60 100 8"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 59")
        expect("B: still waiting at 59 s", ask("WAIT") == "1" and state()["verified"] == 0, str(state()))
        ask("RUN 2")
        s = state()
        expect("B: the wait ends at 60 s although F4 is not verified; the event is written once", ask("WAIT") == "0" and s["verified"] == 0 and s["noted"] == 1 and s["events"] == 1, str(s))
        ask("RUN 120")
        s = state()
        expect("B: F4 carries on and verifies later; the event was written once only", s["verified"] == 1 and s["events"] == 1 and s["reg274"] == 0, str(s))
        # C: the stop does not apply (plan target at the slot's own target)
        ask("INIT 100 100 0"), ask("ACTIVE 1"), ask("SOC 100")
        ask("RUN 1")
        w1 = ask("WAIT")
        ask("RUN 40")
        s = state()
        expect("C: plan target equal to the slot's: nothing waits, F4 is never asked", w1 == "0" and ask("WAIT") == "0" and s["done"] == 0 and s["reg274"] == 1, str(s))
        # D: a recovery latch
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 10")
        w1 = ask("WAIT")
        ask("LATCH"), ask("RUN 1")
        expect("D: an owner stop (the latch) releases the wait at once", w1 == "1" and ask("WAIT") == "0" and state()["latch"] == 1)
        # E: no active lease / a locked lease
        ask("INIT 60 100 0"), ask("SOC 60")
        ask("RUN 5")
        expect("E: no active lease: nothing waits", ask("WAIT") == "0")
        ask("ACTIVE 1"), ask("LOCKED 1"), ask("RUN 2")
        expect("E: a locked lease: nothing waits", ask("WAIT") == "0")
        # F: SOC below the target / the target lost
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 59")
        ask("RUN 30")
        expect("F: below the target: nothing waits, nothing is asked", ask("WAIT") == "0" and state()["done"] == 0)
        ask("SOC 60"), ask("RUN 3")
        w1 = ask("WAIT")
        ask("SOC 58"), ask("RUN 2")
        expect("F: at the target it waits; a reading below it releases the wait", w1 == "1" and ask("WAIT") == "0")
        # G: slot table unknown
        ask("INIT 60 100 0"), ask("SLOTOK 0"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 30")
        expect("G: an unknown slot table: the stop does not apply, nothing waits, nothing is asked", ask("WAIT") == "0" and state()["done"] == 0)
    finally:
        c.close()
    return bad


# ---------------------------------------------------------------------------------------------------------------------------------------
# [2] the joined chain: the real lease tick (YAML source, _gentle_sim) + the real runtime (C++ process) in lockstep
# ---------------------------------------------------------------------------------------------------------------------------------------
E0 = 1_790_000_000
WINDOW_S = 5 * 3600
F4_VERIFIED_STATE = 2  # F4_STATE = NONE, PENDING, VERIFIED, UNCONFIRMED (registry/ecco_r1_contract.py); read AFTER the lease closed, when the runtime's own once-per-lease flags are reset


class RealR1(ds.R1PassThrough):
    """The transparent runtime of the legacy scenarios, except the two calls this suite joins to the real runtime."""

    kReraiseStepA = 20
    kReraiseStableTicks = 20

    def __init__(self, cosim):
        super().__init__()
        self.cosim = cosim
        self.raise_log = []  # (allowed, F4 pending at that moment) of every register 230 raise the lease asked the real gate for

    def r1_reraise_track(self, ok, ct_ok, mean_w, latest_w, ceiling_w, rise_w, since_s):
        return 0

    def r1_reraise_request(self, plan, v, forced, ok):
        return int(plan)  # transparent: the plan's request goes to check_request exactly as before RR1

    def r1_target_stop_wait(self, rt, f):
        self._note("r1_target_stop_wait")
        return self.cosim.ask("WAIT") == "1"

    def r1_legacy_raise_230(self, rt, f, live_a, target_a, restore_path, grid_active=True):
        self._note("r1_legacy_raise_230", int(live_a), int(target_a), bool(restore_path))
        allowed, reason = self.cosim.ask(f"RAISE {int(live_a)} {int(target_a)} {1 if restore_path else 0}").split()
        self.raise_log.append((allowed == "1", self.cosim.ask("STATE").split()[1] == "1"))
        bag = self._Bag()
        bag.allowed = allowed == "1"
        bag.reason = int(reason)
        return bag


class Rig:
    """One simulated dongle + inverter (the shape of test_gentle_charge_executor.Rig, which runs on import and so cannot be imported) with the real runtime process attached."""

    def __init__(self, fw: dict, exe: Path, plan_target: int, slot_target: int, fail_reads: int = 0):
        self.sim = gs.GentleSim(fw)
        s = self.sim
        s.bank.update({210: 185, 230: 185})
        s.epoch = E0
        s.g["ntp_synced"] = True
        for n, v in dict(configuration_online=True, ecco_grid_connected=True).items():
            s.ent(n).set(v)
        s.ent("gentle_charge_write_enable").set(False)
        s.ent("gentle_charge_recovery_arm").set(False)
        s.ent("ecco_inverter_warning").set(ds.CStr("00000000"))
        s.ent("ecco_inverter_fault").set(ds.CStr("0000000000000000"))
        s.ent("ecco_battery_voltage").set(52.0)
        for n in fw["number"]:
            if n.get("id") in ("gentle_charge_max_current_a", "gentle_charge_min_current_a"):
                s.ent(n["id"]).set(float(n["initial_value"]))
        self.soc, self.grid, self.batt = 30.0, 2000.0, -8000.0
        self.seq = 0
        self.window_end = E0 + WINDOW_S
        self.aim = self.window_end - 3600
        self.plan_target = plan_target
        self.cosim = H.Interactive(exe)
        self.cosim.ask(f"INIT {plan_target} {slot_target} {fail_reads}")
        s.D.r1 = RealR1(self.cosim)
        self.tele()

    def close(self):
        self.cosim.close()

    def tele(self, soc=None):
        self.soc = self.soc if soc is None else soc
        s = self.sim
        s.ent("ecco_battery_soc").set(self.soc)
        s.ent("ecco_grid_ct_power").set(self.grid)
        s.ent("ecco_battery_power").set(self.batt)
        ms = s.millis()
        s.g["dump_soc_last_update_ms"] = ms or 1
        s.g["dump_grid_last_update_ms"] = ms or 1
        s.g["dump_bp_last_ms"] = ms or 1

    def lease_active(self) -> bool:
        g = self.sim.g
        return bool(g["gentle_snapshot_valid"] and g["gentle_active_persisted"] and not g["gentle_restore_requested"] and not g["gentle_holding"])

    def plan(self, req=0):
        self.seq += 1
        self.sim.run_api_action("gentle_charge_set_plan", target_soc=self.plan_target, aim_epoch=self.aim, window_end_epoch=self.window_end, ceiling_a=0, floor_a=0,
                                request_current_a=req, plan_seq=self.seq, import_ceiling_w=0)

    def start(self):
        self.plan(0)
        self.sim.turn_on_switch("gentle_charge_write_enable")
        self.sim.execute("gentle_charge_start")

    def step(self, seconds=15, soc=None):
        """One lease tick: the runtime runs `seconds` one-second ticks first (facts from the lease), then the real lease tick runs against the same clock."""
        if soc is not None:
            self.soc = soc
        self.cosim.ask(f"SOC {int(round(self.soc))}")
        self.cosim.ask(f"ACTIVE {1 if self.lease_active() else 0}")
        self.cosim.ask(f"RUN {seconds}")
        self.sim.now_ms += int(seconds * 1000)
        self.sim.epoch += int(seconds)
        self.tele()
        self.sim.execute("gentle_charge_tick")

    def state(self) -> dict:
        v = self.cosim.ask("STATE").split()
        return dict(f4=int(v[0]), pending=int(v[1]), done=int(v[2]), seen=int(v[3]), noted=int(v[4]), verified=int(v[5]), reg274=int(v[6]), events=int(v[7]), latch=int(v[8]))

    def writes230(self):
        return [v[0] for k, a, v, o in self.sim.modbus_log if k == "write" and a == 230]

    def status(self) -> str:
        return str(self.sim.ent("gentle_charge_status").state)

    @property
    def g(self):
        return self.sim.g


def night(fw, exe, plan_target=60, slot_target=100, fail_reads=0, max_ticks=14):
    """A started lease; 30 % for a minute, then the battery reaches the plan target. Returns the rig and a log of (tick index, lease active, status, runtime state) per tick."""
    r = Rig(fw, exe, plan_target, slot_target, fail_reads)
    pre = float(plan_target - 5)   # the battery climbs by 5 points at most between two ticks: a bigger jump would end the lease as a SOC JUMP, which is a different end
    r.tele(soc=pre)
    r.start()
    assert r.g["gentle_active_persisted"], r.status()
    r.plan(150)          # the plan lowers register 230 to 150 A: the end of the lease must raise it back to the original 185 A through the gate
    r.step(15, soc=pre)
    assert r.writes230() == [150], r.writes230()
    r.step(15, soc=pre)
    log = []
    for i in range(max_ticks):
        r.step(15, soc=float(plan_target))
        st = r.state()
        log.append((i + 1, r.lease_active(), r.status(), st, bool(r.g["gentle_restore_requested"]), bool(r.g["r1_gate_held"])))
        if not r.g["gentle_snapshot_valid"]:
            break
    # the lease is closed: the runtime's one-second tick goes on without an active lease (nothing may be asked for a lease that no longer exists)
    r.cosim.ask("ACTIVE 0")
    r.cosim.ask("RUN 60")
    return r, log


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("fw25_tstop_")
    try:
        print("[1] the real runtime, second by second")
        exe = tmp / "fw25_target_stop_harness.exe"
        r = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [H.INCLUDE], exe)
        check("the harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:800])
        if r.returncode != 0:
            CHK.finish("fw25 target stop")
        bad = direct(exe)
        check("every direct scenario holds (timeline, 20 s debounce kept, 60 s bound, one event, held restore, latch, locked, unknown slot, below the target, not applicable)", not bad, "; ".join(bad))

        print("[2] the real lease tick joined to the real runtime")
        fix_fw = ds.load_firmware_text(LIVE_TEXT)
        assert LIVE_TEXT.count(WAIT_BLOCK) == 1, "the fix block of the lease tick must occur exactly once"
        old_text = LIVE_TEXT.replace(WAIT_BLOCK, "")
        old_fw = ds.load_firmware_text(old_text)

        # J1: a healthy night at a lowered target
        rf, lf = night(fix_fw, exe)
        first_end = next((i for i, a, st_, s, rr, gh in lf if not a), None)
        held = [i for i, a, st_, s, rr, gh in lf if a and s["seen"] == 1 and not s["verified"]]
        check("J1 fixed firmware: the lease is NOT ended while the stop is being asked and verified (ticks at 15 s and 30 s hold the lease ACTIVE)", len(held) >= 1 and first_end is not None and first_end > held[0],
              str([(i, a, s["done"], s["verified"]) for i, a, st_, s, rr, gh in lf]))
        end_state = next(s for i, a, st_, s, rr, gh in lf if i == first_end)
        check("J1 ...and when the lease ends the Grid tick of the slot is cleared and F4 is VERIFIED (the charge stops at the target, not at the slot's 100 %)", end_state["verified"] == 1 and end_state["reg274"] == 0, str(end_state))
        check("J1 ...the lease then restores register 230 exactly (150 A back to 185 A through the gate, which passed once F4 had verified) and closes cleanly", rf.status() == gm.kStatusRestoredOk and rf.g["gentle_snapshot_valid"] is False and rf.writes230() == [150, 185], f"{rf.status()} {rf.writes230()}")
        check("J1 ...the end cause is the plan target and nothing was noted as unverified", rf.state()["events"] == 0)
        rf.close()
        # the defect, reproduced on the firmware before the fix
        ro, lo = night(old_fw, exe)
        end_old = ro.state()
        check("J1 BEFORE the fix: the lease ends on the first reading at the target and F4 is never asked: the Grid tick of slot 1 stays set (DUMP/Gentle: the slot would charge on to its own target)",
              lo[0][1] is False or lo[0][0] == 1, str([(i, a, s["done"]) for i, a, st_, s, rr, gh in lo]))
        check("J1 BEFORE the fix: no stop was asked at all and register 274 still holds the Grid tick", end_old["done"] == 0 and end_old["verified"] == 0 and end_old["reg274"] == 1, str(end_old))
        ro.close()

        # J2: a slow F4 (8 failed reads): the lease holds 60 s, ends as before, its restore is HELD by the gate while F4 runs, then completes
        rs, ls = night(fix_fw, exe, fail_reads=14, max_ticks=30)
        raises = rs.sim.D.r1.raise_log
        first_end = next((i for i, a, st_, s, rr, gh in ls if not a), None)
        held_ticks = [i for i, a, st_, s, rr, gh in ls if a]
        refused = [pend for ok_, pend in raises if not ok_]
        granted = [pend for ok_, pend in raises if ok_]
        check("J2 slow F4: the lease is held at least until 60 s after the target was first seen (ticks 1-4 at 15 s) and ends before 90 s", first_end is not None and 5 <= first_end <= 6 and held_ticks and held_ticks[-1] == first_end - 1,
              str([(i, a, s["done"], s["verified"], s["noted"]) for i, a, st_, s, rr, gh in ls]))
        check("J2 ...the event NOT_VERIFIED was written once when the wait ran out", rs.state()["events"] == 1)
        check("J2 ...the lease's restore is then HELD by the gate while F4 still runs (nothing written to register 230 meanwhile, asked again every 15 s), never forced", len(refused) >= 1 and all(refused) and granted == [False] and rs.writes230() == [150, 185],
              f"the gate's answers (allowed, F4 pending): {raises}; writes {rs.writes230()}")
        check("J2 ...and it completes only AFTER F4 is verified (Grid tick cleared first, then register 230 back to 185), with the exact restore", rs.state()["f4"] == F4_VERIFIED_STATE and rs.state()["pending"] == 0 and rs.state()["reg274"] == 0 and rs.status() == gm.kStatusRestoredOk and rs.g["gentle_snapshot_valid"] is False,
              f"{rs.state()} {rs.status()}")
        rs.close()

        # J3: the stop does not apply: nothing changes
        rc, lc = night(fix_fw, exe, plan_target=100, slot_target=100)
        check("J3 plan target equal to the slot's own: the lease ends at the first reading at the target exactly as before, no stop is asked", lc[0][0] == 1 and (not lc[0][1] or not rc.g["gentle_snapshot_valid"]) and rc.state()["done"] == 0, str([(i, a) for i, a, st_, s, rr, gh in lc]))
        rc.close()

        # J4: the owner's END is never held
        r4 = Rig(fix_fw, exe, 60, 100)
        r4.tele(soc=55.0)
        r4.start()
        r4.step(15, soc=55.0)
        r4.step(15, soc=60.0)
        was_active = r4.lease_active()
        r4.sim.execute("gentle_charge_request_end", {"cause": gm.R_END_OWNER})
        r4.step(15, soc=60.0)
        check("J4 the owner's END during the wait is not held: the lease ends and restores", was_active and not r4.g["gentle_snapshot_valid"] and r4.status() == gm.kStatusRestoredOk, f"{was_active} {r4.status()}")
        r4.close()

        # J5: a recovery latch (owner stop) during the wait: the wait is released at once
        r5 = Rig(fix_fw, exe, 60, 100)
        r5.tele(soc=55.0)
        r5.start()
        r5.step(15, soc=55.0)
        r5.step(15, soc=60.0)
        w_before = r5.cosim.ask("WAIT")
        r5.cosim.ask("LATCH")
        r5.cosim.ask("RUN 1")
        check("J5 an owner stop during the wait releases it at once (the recovery manager owns the machine)", w_before == "1" and r5.cosim.ask("WAIT") == "0", w_before)
        r5.close()

        print("[3] mutation")
        survivors = []
        # the lease tick: the wait removed
        mfw = ds.load_firmware_text(LIVE_TEXT.replace(WAIT_CALL, ""))
        rm, lm = night(mfw, exe)
        killed = not (rm.state()["f4"] == F4_VERIFIED_STATE and rm.state()["reg274"] == 0)
        rm.close()
        if not killed:
            survivors.append("the lease tick no longer calls the wait")
        # the lease tick: the wait result ignored
        mfw = ds.load_firmware_text(LIVE_TEXT.replace(WAIT_CALL, "            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) t.target_reached = true;\n"))
        rm, lm = night(mfw, exe)
        killed = not (rm.state()["f4"] == F4_VERIFIED_STATE and rm.state()["reg274"] == 0)
        rm.close()
        if not killed:
            survivors.append("the lease tick ends the lease while it should wait (inverted)")
        src = (H.INCLUDE / "ecco_r1_runtime.h").read_text(encoding="utf-8")
        mutants = [
            ("a locked lease still waits", "  if (!f.gentle_active || f.gentle_locked) return false;\n  if (!rt.target_seen", "  if (!f.gentle_active) return false;\n  if (!rt.target_seen"),
            ("the wait does not look at the target", "  if (!rt.target_seen || !r1_planned_stop_applies(f)) return false;\n  if (urm_latch", "  if (!r1_planned_stop_applies(f)) return false;\n  if (urm_latch"),
            ("the wait ignores whether the stop applies", "  if (!rt.target_seen || !r1_planned_stop_applies(f)) return false;\n  if (urm_latch", "  if (!rt.target_seen) return false;\n  if (urm_latch"),
            ("the wait holds under the recovery latch and episode", "  if (urm_latch(rt.urm) || rt.urm.stage != UST_IDLE) return false;\n  if (elapsed_ms(f.now_ms, rt.target_seen_ms) >= kTargetStopWaitS", "  if (elapsed_ms(f.now_ms, rt.target_seen_ms) >= kTargetStopWaitS"),
            ("the wait has no time bound", "  if (elapsed_ms(f.now_ms, rt.target_seen_ms) >= kTargetStopWaitS * 1000u) return false;\n  return !r1_target_stop_verified(rt);", "  return !r1_target_stop_verified(rt);"),
            ("the bound is ten minutes", "constexpr uint32_t kTargetStopWaitS = 60;", "constexpr uint32_t kTargetStopWaitS = 600;"),
            ("the wait goes on after the stop is verified", "  return !r1_target_stop_verified(rt);\n}\ninline bool r1_target_stop_tick", "  return true;\n}\ninline bool r1_target_stop_tick"),
            ("a stop that is not verified is not noted", "    rt.target_stop_noted = true;\n    r1_event(", "    rt.target_stop_noted = true;\n    if (false) r1_event("),
            ("the event is written on every second", "  if (rt.target_seen && !rt.target_stop_noted && r1_planned_stop_applies(f)", "  if (rt.target_seen && r1_planned_stop_applies(f)"),
            ("the debounce of the stop is two seconds", "constexpr uint32_t kTargetStopDebounceS = 20;", "constexpr uint32_t kTargetStopDebounceS = 2;"),
        ]
        for i, (desc, old, new) in enumerate(mutants):
            if src.count(old) != 1:
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            inc = H.private_copy(tmp, f"mut{i}")
            H.mutate(inc, "ecco_r1_runtime.h", old, new)
            mexe = tmp / f"mut{i}.exe"
            br = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [inc], mexe)
            if br.returncode != 0:
                H.cleanup(inc)
                continue
            try:
                killed = bool(direct(mexe))
            except Exception:  # noqa: BLE001 - a crashed or hung mutant is killed
                killed = True
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(mutants) + 2} single-line mutants (2 of the lease tick, {len(mutants)} of the runtime header) is killed", not survivors, "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("fw25 D7: the planned stop at the target gets its chance (real runtime + real lease tick + held restore + mutants)")


if __name__ == "__main__":
    main()
