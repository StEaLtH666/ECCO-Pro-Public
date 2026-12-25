#!/usr/bin/env python3
"""fw25, item D7: the planned stop at the plan target gets its chance (the lease waits for it, at most 60 s), joined end to end.

THE DEFECT (spec AUTO_DUMP_SURPLUS_FIRST.md 1.2 and 4.4, read in the code first): at a night target BELOW the slot's own target the runtime asks F4 (a planned stop of the Grid charge) only after the
battery has been at the target for 20 s while the lease is active (r1_target_stop_tick). The lease's own tick, every 15 s, ends the lease on the first reading at the target; the lease is then no longer
active and the 20 s start over. So the stop was never asked and the slot (Grid tick, target 100) charged on.

THE FIX: the lease holds that one end (r1_target_stop_wait, firmware/include/ecco_r1_runtime.h, called by the lease tick in the firmware YAML) until F4 is VERIFIED or 60 s have passed since the target
was first seen. Not verified: the lease ends as before and one event is written ("NOT_VERIFIED"); F4 carries on. Where the stop does not apply, nothing waits.

REVIEW FIXES (26 Dec, independent review of the first build): FW-R1 the slot table of the poll cache is unknown for about 6 s of every minute (the settings poll), and a lease tick in that window saw "the stop does
not apply" and ended the lease; the runtime now remembers (90 s at most, same plan target) that the stop applied on the last fresh table, and still asks F4 only on a fresh table. FW-R2 the target was noted as seen only by
the 1 s pass; the lease tick now notes it itself (r1_target_stop_mark), so a battery frame between the last pass and the tick is not missed. FW-R5 the 60 s bound counts from the first second of the lease at which the
target was seen, not from the last fresh sighting, so a reading that flaps around the target cannot hold the lease longer. FW-R6 the "before the fix" check asserted nothing; it now does.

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
ds._R1_NAMES = ds._R1_NAMES | frozenset({"r1_target_stop_wait", "r1_target_stop_mark", "r1_reraise_track", "r1_reraise_request", "r1_reraise_target", "kReraiseStepA", "kReraiseStableTicks"})

WAIT_BLOCK = '''          // fw25 (D7): at a plan target below the running slot's own target the planned stop (F4) is asked 20 s after the target is met. The lease used to end on the first reading at the
          // target and so beat that stop. Now this ONE end waits until the stop is VERIFIED, at most 60 s (ecco_r1::r1_target_stop_wait); every other end is untouched, and where the stop does
          // not apply nothing waits. A stop not verified in time is written to the event line by the runtime and the lease ends as before. Review fixes: this tick first notes the target as seen
          // itself (ecco_r1::r1_target_stop_mark: a battery frame can land between the last 1 s pass and this tick), and the runtime remembers that the stop applied on the last fresh slot table
          // (the table is unknown for about 6 s of every minute while the settings poll runs).
          if (t.target_reached) {
            ecco_r1::R1Facts &r1w = ecco_r1::r1_facts();
            r1w.now_ms = ms;
            ecco_r1::r1_target_stop_mark(ecco_r1::r1_rt(), r1w);
            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) t.target_reached = false;
          }
'''
WAIT_CALL = "            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) t.target_reached = false;\n"
MARK_CALL = "            ecco_r1::r1_target_stop_mark(ecco_r1::r1_rt(), r1w);\n"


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
            return dict(f4=int(v[0]), pending=int(v[1]), done=int(v[2]), seen=int(v[3]), noted=int(v[4]), verified=int(v[5]), reg274=int(v[6]), events=int(v[7]), latch=int(v[8]), wait_have=int(v[9]), applies_have=int(v[10]))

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
        # H (review FW-R1): the slot table is unknown for a few seconds (the 60 s settings poll): the wait goes on the memory of the last fresh table, F4 is asked only on a fresh table
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 5")
        expect("H: the stop applied on a fresh table: remembered", state()["applies_have"] == 1)
        ask("SLOTOK 0"), ask("RUN 3")
        expect("H: the table unknown for 3 s: the wait holds on the memory", ask("WAIT") == "1", str(state()))
        ask("RUN 20")
        s = state()
        expect("H: the stop is NOT asked on the memory (28 s seen, table unknown for 23 s): F4 needs a fresh table", s["done"] == 0 and s["reg274"] == 1 and s["pending"] == 0, str(s))
        expect("H: ... and the wait still holds (60 s bound not reached)", ask("WAIT") == "1")
        ask("SLOTOK 1"), ask("RUN 2")
        expect("H: the table is back: the stop is asked now", state()["done"] == 1, str(state()))
        # H2: the memory ages out after 90 s
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 59")
        ask("RUN 5"), ask("SLOTOK 0"), ask("RUN 100"), ask("SOC 60"), ask("RUN 2")
        expect("H2: a memory older than 90 s is not believed: nothing waits", ask("WAIT") == "0", str(state()))
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 59")
        ask("RUN 5"), ask("SLOTOK 0"), ask("RUN 80"), ask("SOC 60"), ask("RUN 2")
        expect("H2: a memory 82 s old is still believed", ask("WAIT") == "1", str(state()))
        # H3: a fresh table that says "does not apply" is believed at once and erases the memory
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 5")
        ask("SLOTTARGET 60")
        expect("H3: a fresh table that says the stop does not apply is believed at once, even before the next one-second pass has erased the memory", ask("WAIT") == "0" and state()["applies_have"] == 1, str(state()))
        ask("RUN 2")
        expect("H3: ... and the next pass erases the memory", ask("WAIT") == "0" and state()["applies_have"] == 0, str(state()))
        ask("SLOTTARGET 100"), ask("SLOTOK 0"), ask("RUN 2")
        expect("H3: ... and when the table is unknown again the old memory is gone: nothing waits", ask("WAIT") == "0", str(state()))
        # H4: the lease closes: the memory goes with it
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 5")
        ask("ACTIVE 0"), ask("RUN 2")
        expect("H4: a closed lease keeps no memory and no wait clock", state()["applies_have"] == 0 and state()["wait_have"] == 0 and state()["seen"] == 0 and ask("WAIT") == "0", str(state()))
        ask("SOC 55"), ask("ACTIVE 1"), ask("SLOTOK 0"), ask("RUN 2"), ask("SOC 60"), ask("RUN 2")
        expect("H4: ... and the next lease starts with a clean slate (the old memory does not carry over: nothing waits on an unknown table)", state()["applies_have"] == 0 and ask("WAIT") == "0", str(state()))
        # I (review FW-R2): the lease tick notes the target as seen itself
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 55"), ask("RUN 3")
        expect("I: below the target the runtime has not seen it", state()["seen"] == 0)
        ask("MARK")
        expect("I: the lease tick's mark notes the target as seen at once and the wait holds", state()["seen"] == 1 and state()["wait_have"] == 1 and ask("WAIT") == "1", str(state()))
        ask("INIT 60 100 0"), ask("ACTIVE 0"), ask("SOC 60"), ask("RUN 2"), ask("MARK")
        expect("I: no active lease: the mark notes nothing", state()["seen"] == 0 and state()["wait_have"] == 0, str(state()))
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("LOCKED 1"), ask("SOC 55"), ask("RUN 2"), ask("MARK")
        expect("I: a locked lease: the mark notes nothing", state()["seen"] == 0 and state()["wait_have"] == 0, str(state()))
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 55"), ask("RUN 3"), ask("MARK"), ask("SOC 60")
        ask("RUN 56")
        w_a = ask("WAIT")
        ask("RUN 6")
        w_b = ask("WAIT")
        expect("I2: the 60 s bound counts from the mark (held at 59 s, released at 65 s)", w_a == "1" and w_b == "0", f"{w_a} {w_b} {state()}")
        # J (review FW-R5): a reading that flaps around the target cannot hold the lease longer than 60 s from the FIRST sighting
        ask("INIT 60 100 30"), ask("ACTIVE 1")
        waits = []
        for _c in range(6):
            ask("SOC 60"), ask("RUN 10")
            waits.append(ask("WAIT"))
            ask("SOC 59"), ask("RUN 5")
        s = state()
        expect("J: flapping 10 s at the target, 5 s below: held until 60 s after the FIRST sighting, then released for good, one event", waits == ["1", "1", "1", "1", "0", "0"] and s["events"] == 1, f"{waits} {s}")
        # K: a change of the plan's target restarts the wait
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 80")
        ask("RUN 10")
        ask("PLAN 70"), ask("RUN 52")
        w_b = ask("WAIT")
        ask("RUN 15")
        w_c = ask("WAIT")
        expect("K: a new plan target (before the stop is asked) restarts the 60 s wait: still held 62 s after the first sighting, released 77 s after it", w_b == "1" and w_c == "0", f"{w_b} {w_c} {state()}")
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

    def r1_reraise_target(self, plan, v, floor):
        return 0

    def r1_reraise_request(self, plan, v, forced, ok, floor):
        return int(plan)  # transparent: the plan's request goes to check_request exactly as before RR1

    def r1_target_stop_mark(self, rt, f):
        self._note("r1_target_stop_mark")
        self.cosim.ask("MARK")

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

    def step(self, seconds=15, soc=None, late_soc=None, table_unknown_s=0):
        """One lease tick: the runtime runs `seconds` one-second ticks first (facts from the lease), then the real lease tick runs against the same clock.
        late_soc: a battery frame that lands AFTER the runtime's last one-second pass and before the lease tick (review FW-R2); the runtime does not see it, the lease tick does.
        table_unknown_s: the slot table of the poll cache is unknown for the last that many seconds before the lease tick and at the tick itself (the 60 s settings poll, review FW-R1)."""
        if soc is not None:
            self.soc = soc
        self.cosim.ask(f"SOC {int(round(self.soc))}")
        self.cosim.ask(f"ACTIVE {1 if self.lease_active() else 0}")
        self.cosim.ask(f"RUN {seconds - table_unknown_s}")
        if table_unknown_s:
            self.cosim.ask("SLOTOK 0")
            self.cosim.ask(f"RUN {table_unknown_s}")
        self.sim.now_ms += int(seconds * 1000)
        self.sim.epoch += int(seconds)
        if late_soc is not None:
            self.soc = late_soc
        self.tele()
        self.sim.execute("gentle_charge_tick")
        if table_unknown_s:
            self.cosim.ask("SLOTOK 1")

    def state(self) -> dict:
        v = self.cosim.ask("STATE").split()
        return dict(f4=int(v[0]), pending=int(v[1]), done=int(v[2]), seen=int(v[3]), noted=int(v[4]), verified=int(v[5]), reg274=int(v[6]), events=int(v[7]), latch=int(v[8]), wait_have=int(v[9]), applies_have=int(v[10]))

    def writes230(self):
        return [v[0] for k, a, v, o in self.sim.modbus_log if k == "write" and a == 230]

    def status(self) -> str:
        return str(self.sim.ent("gentle_charge_status").state)

    @property
    def g(self):
        return self.sim.g


def night(fw, exe, plan_target=60, slot_target=100, fail_reads=0, max_ticks=14, unknown_ticks=(), late_first=False):
    """A started lease; 30 % for a minute, then the battery reaches the plan target. Returns the rig and a log of (tick index, lease active, status, runtime state) per tick.
    unknown_ticks: the lease ticks (1 = the first at the target) at which the slot table is unknown for the last 6 s (review FW-R1); late_first: the first reading at the target lands after the
    runtime's last pass and before the first lease tick (review FW-R2)."""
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
        if late_first and i == 0:
            r.step(15, soc=pre, late_soc=float(plan_target))
        else:
            r.step(15, soc=float(plan_target), table_unknown_s=6 if (i + 1) in unknown_ticks else 0)
        st = r.state()
        log.append((i + 1, r.lease_active(), r.status(), st, bool(r.g["gentle_restore_requested"]), bool(r.g["r1_gate_held"])))
        if not r.g["gentle_snapshot_valid"]:
            break
    # the lease is closed: the runtime's one-second tick goes on without an active lease (nothing may be asked for a lease that no longer exists)
    r.cosim.ask("ACTIVE 0")
    r.cosim.ask("RUN 60")
    return r, log


def clean_night(r, lg) -> bool:
    """A night that ends as designed: the lease ended, the Grid tick of slot 1 was cleared and F4 is VERIFIED (the charge stopped at the target), register 230 came back exactly, nothing noted."""
    first_end = next((i for i, a, st_, s, rr, gh in lg if not a), None)
    if first_end is None:
        return False
    s = next(s for i, a, st_, s, rr, gh in lg if i == first_end)
    return s["verified"] == 1 and s["reg274"] == 0 and r.status() == gm.kStatusRestoredOk and r.g["gentle_snapshot_valid"] is False and r.writes230() == [150, 185] and r.state()["events"] == 0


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
        check("J1 BEFORE the fix: the lease ends on the FIRST reading at the target (it is not active after the first tick, the lease is closed) and F4 is never asked: the Grid tick of slot 1 stays set (DUMP/Gentle: the slot would charge on to its own target)",
              len(lo) == 1 and lo[0][1] is False and ro.g["gentle_snapshot_valid"] is False, str([(i, a, s["done"]) for i, a, st_, s, rr, gh in lo]))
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

        # J6 (review FW-R1): the slot table is unknown (the 60 s settings poll) at the FIRST lease tick at the target, at the SECOND, and at both: the stop still happens
        # (an F4 that needs 6 failed reads before it works keeps the stop pending over the first three lease ticks, so that the second and third tick have something to hold)
        rb, lb = night(fix_fw, exe, fail_reads=6)
        base_active = [a for i, a, st_, s, rr, gh in lb]
        check("J6 baseline (table always known, slow F4): held over the first three lease ticks and ended cleanly at the fourth", base_active == [True, True, True, False] and clean_night(rb, lb), str([(i, a, s["done"], s["verified"], s["reg274"]) for i, a, st_, s, rr, gh in lb]))
        rb.close()
        for label, unk in (("first", (1,)), ("second", (2,)), ("third", (3,)), ("first and second", (1, 2)), ("first, second and third", (1, 2, 3))):
            r6, l6 = night(fix_fw, exe, fail_reads=6, unknown_ticks=unk)
            check(f"J6 the slot table is unknown at the {label} lease tick at the target: exactly the same night as with a known table (held while the stop runs, the Grid tick cleared and F4 verified, then the exact restore)",
                  [a for i, a, st_, s, rr, gh in l6] == base_active and clean_night(r6, l6), str([(i, a, s["done"], s["verified"], s["reg274"]) for i, a, st_, s, rr, gh in l6]))
            r6.close()
        r6, l6 = night(fix_fw, exe, unknown_ticks=(1,))
        check("J6 ...and with a quick F4 and an unknown table at the very first tick at the target the stop is still asked and verified (the first tick ended the lease before this fix)", clean_night(r6, l6) and l6[0][1] is True, str([(i, a, s["done"], s["verified"], s["reg274"]) for i, a, st_, s, rr, gh in l6]))
        r6.close()
        # the same night without the memory: the lease ends at the unknown table (the defect the review found)
        # J7 (review FW-R2): the first battery frame at the target lands between the runtime's last pass and the lease tick
        r7, l7 = night(fix_fw, exe, late_first=True)
        check("J7 the first frame at the target lands after the runtime's last pass and before the lease tick: the lease is held at that tick and the stop happens (the old text ended the lease there)",
              clean_night(r7, l7) and l7[0][1] is True, str([(i, a, s["done"], s["verified"], s["reg274"]) for i, a, st_, s, rr, gh in l7]))
        r7.close()
        # J8 (review FW-R5, joined): the first reading at the target, then below, then back: the lease is never held beyond 60 s from the first sighting
        r8 = Rig(fix_fw, exe, 60, 100, 40)
        r8.tele(soc=55.0)
        r8.start()
        r8.plan(150)
        r8.step(15, soc=55.0)
        ends = []
        for k in range(8):
            r8.step(15, soc=60.0 if k % 2 == 0 else 58.0)
            ends.append(r8.lease_active())
            if not r8.g["gentle_snapshot_valid"]:
                break
        check("J8 a reading that flaps around the target (60, 58, 60, 58 ...) never holds the lease beyond 60 s of the first sighting: the lease has ended by the 6th tick at the latest",
              len(ends) <= 6 and ends[-1] is False, str(ends))
        r8.close()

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
        # the lease tick: the mark removed (review FW-R2): the late frame is missed again
        mfw = ds.load_firmware_text(LIVE_TEXT.replace(MARK_CALL, ""))
        rm, lm = night(mfw, exe, late_first=True)
        killed = not clean_night(rm, lm)
        rm.close()
        if not killed:
            survivors.append("the lease tick no longer notes the target itself")
        src = (H.INCLUDE / "ecco_r1_runtime.h").read_text(encoding="utf-8")
        # the runtime without the memory of the slot table (review FW-R1): the joined night with an unknown table at the first tick must fail
        mem_old = "  return rt.target_applies_have && f.plan_target != 0 && rt.target_applies_plan == f.plan_target && elapsed_ms(f.now_ms, rt.target_applies_ms) <= kTargetAppliesMemoryMs;"
        if src.count(mem_old) != 1:
            survivors.append("the memory text does not occur exactly once (stale test)")
        else:
            inc = H.private_copy(tmp, "memj")
            H.mutate(inc, "ecco_r1_runtime.h", mem_old, "  return false;")
            mexe = tmp / "memj.exe"
            br = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [inc], mexe)
            if br.returncode == 0:
                rm, lm = night(fix_fw, mexe, unknown_ticks=(1,))
                killed = not clean_night(rm, lm)
                rm.close()
                if not killed:
                    survivors.append("the joined night with an unknown slot table at the first tick survives the removal of the memory")
                rm, lm = night(fix_fw, mexe, fail_reads=6, unknown_ticks=(2,))
                killed = [a for i, a, st_, s, rr, gh in lm] != base_active
                rm.close()
                if not killed:
                    survivors.append("the joined night with a slow stop and an unknown slot table at the second tick survives the removal of the memory")
            H.cleanup(inc)
        mutants = [
            ("a locked lease still waits", "  if (!f.gentle_active || f.gentle_locked) return false;\n  if (!rt.target_seen", "  if (!f.gentle_active) return false;\n  if (!rt.target_seen"),
            ("the wait does not look at the target", "  if (!rt.target_seen || !r1_planned_stop_applies_or_remembered(rt, f)) return false;\n  if (urm_latch", "  if (!r1_planned_stop_applies_or_remembered(rt, f)) return false;\n  if (urm_latch"),
            ("the wait ignores whether the stop applies", "  if (!rt.target_seen || !r1_planned_stop_applies_or_remembered(rt, f)) return false;\n  if (urm_latch", "  if (!rt.target_seen) return false;\n  if (urm_latch"),
            ("the wait holds under the recovery latch and episode", "  if (urm_latch(rt.urm) || rt.urm.stage != UST_IDLE) return false;\n  if (!rt.target_wait_have", "  if (!rt.target_wait_have"),
            ("the wait has no time bound", "  if (!rt.target_wait_have || rt.target_wait_plan != f.plan_target || elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u) return false;\n  return !r1_target_stop_verified(rt);", "  return !r1_target_stop_verified(rt);"),
            ("the bound counts from the last sighting, not the first (review FW-R5)", "elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u) return false;\n  return !r1_target_stop_verified(rt);", "elapsed_ms(f.now_ms, rt.target_seen_ms) >= kTargetStopWaitS * 1000u) return false;\n  return !r1_target_stop_verified(rt);"),
            ("the wait clock restarts at every sighting (review FW-R5)", "  if (!rt.target_wait_have || rt.target_wait_plan != f.plan_target) {\n    rt.target_wait_have = true;", "  if (true) {\n    rt.target_wait_have = true;"),
            ("a new plan target does not restart the wait clock", "  if (!rt.target_wait_have || rt.target_wait_plan != f.plan_target) {\n    rt.target_wait_have = true;", "  if (!rt.target_wait_have) {\n    rt.target_wait_have = true;"),
            ("the memory of the slot table is never believed (review FW-R1)", mem_old, "  return false;"),
            ("the memory never ages out", "rt.target_applies_plan == f.plan_target && elapsed_ms(f.now_ms, rt.target_applies_ms) <= kTargetAppliesMemoryMs;", "rt.target_applies_plan == f.plan_target;"),
            ("the memory lasts 15 minutes", "constexpr uint32_t kTargetAppliesMemoryMs = 90000;", "constexpr uint32_t kTargetAppliesMemoryMs = 900000;"),
            ("the memory lasts 60 s", "constexpr uint32_t kTargetAppliesMemoryMs = 90000;", "constexpr uint32_t kTargetAppliesMemoryMs = 60000;"),
            ("the memory beats a fresh table that says no", '  if (f.slot_table_ok) return false;  // a fresh table that says "no" is believed at once', "  if (false) return false;"),
            ("a fresh no does not erase the memory", "  } else if (f.slot_table_ok) {\n    rt.target_applies_have = false;\n  }", "  }"),
            ("a closed lease keeps its memory", "  if (!f.gentle_active) {\n    rt.target_applies_have = false;\n    return;\n  }", "  if (!f.gentle_active) {\n    return;\n  }"),
            ("a closed lease keeps its wait clock", "  if (!f.gentle_active) {\n    rt.target_wait_have = false;\n    rt.target_stop_done = false;", "  if (!f.gentle_active) {\n    rt.target_stop_done = false;"),
            ("F4 is asked on the memory of the table", "  if (!r1_planned_stop_applies(f)) return false;\n  rt.target_stop_done = true;", "  if (!r1_planned_stop_applies_or_remembered(rt, f)) return false;\n  rt.target_stop_done = true;"),
            ("the mark notes nothing", "  if (!f.gentle_active || f.gentle_locked || rt.target_stop_done || f.plan_target == 0) return;\n  r1_target_note_seen(rt, f);", "  if (!f.gentle_active || f.gentle_locked || rt.target_stop_done || f.plan_target == 0) return;\n  (void) rt;"),
            ("the mark works on a locked lease", "  if (!f.gentle_active || f.gentle_locked || rt.target_stop_done || f.plan_target == 0) return;", "  if (!f.gentle_active || rt.target_stop_done || f.plan_target == 0) return;"),
            ("the mark works without a lease", "  if (!f.gentle_active || f.gentle_locked || rt.target_stop_done || f.plan_target == 0) return;", "  if (f.gentle_locked || rt.target_stop_done || f.plan_target == 0) return;"),
            ("the bound is ten minutes", "constexpr uint32_t kTargetStopWaitS = 60;", "constexpr uint32_t kTargetStopWaitS = 600;"),
            ("the wait goes on after the stop is verified", "  return !r1_target_stop_verified(rt);\n}\ninline bool r1_target_stop_tick", "  return true;\n}\ninline bool r1_target_stop_tick"),
            ("a stop that is not verified is not noted", "    rt.target_stop_noted = true;\n    r1_event(", "    rt.target_stop_noted = true;\n    if (false) r1_event("),
            ("the event is written on every second", "  if (rt.target_seen && !rt.target_stop_noted && r1_planned_stop_applies_or_remembered(rt, f)", "  if (rt.target_seen && r1_planned_stop_applies_or_remembered(rt, f)"),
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
        check(f"every one of {len(mutants) + 4} single-line mutants (3 of the lease tick and the joined night, {len(mutants) + 1} of the runtime header) is killed", not survivors, "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("fw25 D7: the planned stop at the target gets its chance (real runtime + real lease tick + held restore + mutants)")


if __name__ == "__main__":
    main()
