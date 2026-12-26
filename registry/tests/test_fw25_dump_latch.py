#!/usr/bin/env python3
"""fw25, item DUMP-7: the Dump control loop is silent while the recovery latch is set (a lease still open in the gap before the recovery manager closes it).

THE QUESTION (sheet finding DUMP-7, spec AUTO_PATH_SPEC.md lane A10): the loop entry of `dump_controller_tick` tested the lease flags (active, restore requested,
operation in progress, metadata corrupt) but NOT the recovery latch. The recovery manager closes a Dump lease only at its R2 terminate step, after F4 has verified and
the lowering writes have run. Between the moment the latch is set and that terminate step the lease flags are still true. Could the loop write in that gap?

HOW IT IS ANSWERED, in three joined parts (nothing is installed, flashed or run live):
  [1] the REAL runtime (firmware/include/ecco_r1_runtime.h, host harness registry/tests/fw25_latch_window_harness.cpp) is driven from an owner stop and from a hazard
      with a Dump lease open: how many seconds pass between the latch and the offer of the terminate step, and is the lease open (flags set) the whole time?
  [2] the REAL firmware source of the Dump controller (the parsed ESPHome action trees and every lambda, run by registry/tests/_dump_sim.py) with the latch set and the
      lease still open, in each second of that window: the firmware BEFORE the fix writes the battery ceiling (DUMP-7 reproduced); the firmware WITH the fix writes nothing,
      commits nothing, reads nothing and releases the write lock. The latch arriving DURING the controller's own ownership read cancels the write. A raise, a mid-lease
      ceiling reduction and the plain write branch are all covered. Without the latch the loop regulates exactly as before.
  [3] MUTATION: removing the latch from each of the three sites of the fix is caught.

It proves the firmware SOURCE's control flow against the real runtime numbers, not ESPHome timing, the compiled binary or the inverter. Stricter only: the fix adds a refusal.
Writes only below the temporary directory. No hardware, no network.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _r1_host as H  # noqa: E402
import _dump_sim as ds  # noqa: E402

CHK = H.Checker()
check = CHK.check

FW_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
LIVE_TEXT = FW_PATH.read_text(encoding="utf-8")
LATCH = "ecco_r1::urm_latch(ecco_r1::r1_rt().urm)"

# The three sites of the fix, each as (text with the fix, the same site as it was before the fix). The "before" firmware is the live text with exactly these three edits undone
# (an exact-match reverter: every pair must occur exactly once).
SITES = [
    ("the loop entry",
     "              id(dump_operation_in_progress) || id(dump_recovery_metadata_corrupt) ||\n              " + LATCH + ") {\n            return;\n          }",
     "              id(dump_operation_in_progress) || id(dump_recovery_metadata_corrupt)) {\n            return;\n          }"),
    ("the re-check after the write lock is taken",
     "                          id(dump_marker_state) != ecco_durable::MARKER_RESTORE_REQUIRED ||\n                          " + LATCH + ") {\n                        id(dump_controller_write_cancelled) = true;\n                        return;",
     "                          id(dump_marker_state) != ecco_durable::MARKER_RESTORE_REQUIRED) {\n                        id(dump_controller_write_cancelled) = true;\n                        return;"),
    ("the last check before the write",
     "                               id(dump_marker_state) != ecco_durable::MARKER_RESTORE_REQUIRED ||\n                               " + LATCH + ")) {",
     "                               id(dump_marker_state) != ecco_durable::MARKER_RESTORE_REQUIRED)) {"),
]


def revert(text: str, which: list[int]) -> str:
    for i in which:
        label, new, old = SITES[i]
        assert text.count(new) == 1, f"the fixed text of '{label}' does not occur exactly once"
        text = text.replace(new, old)
    return text


def tick_script_text(text: str) -> str:
    start = text.index("\n  - id: dump_controller_tick\n")
    end = text.index("\n  - id: ", start + 10)
    return text[start:end]


def load(text: str):
    return ds.load_firmware_text(text)


# ---------------------------------------------------------------------------------------------------------------------------------------
# the simulator harness (the shape of test_dump_safety_fcp2.py, which runs on import and so cannot be imported; kept local)
# ---------------------------------------------------------------------------------------------------------------------------------------
ORIGINAL = {244: 2, 256: 8000, 257: 8000, 258: 7000, 259: 8000, 260: 8000, 261: 5000}
_WD: dict = {}


def watchdog(fw) -> list:
    if fw["_text"] not in _WD:
        _WD[fw["_text"]] = ds.find_interval(fw, "dump_overpower_samples")
    return _WD[fw["_text"]]


def config_poll(sim):
    sim.g["cfg_block_b_dispatch_seq"] += 1
    sim.g["manual_cfg_reg244_raw"] = sim.bank.get(244, 0)
    for r in range(256, 262):
        sim.g[f"manual_cfg_reg{r}_raw"] = sim.bank.get(r, 0)
    sim.g["cfg_block_b_seq"] += 1
    sim.g["cfg_block_b_ok_ms"] = sim.millis()
    sim.g["cfg_block_b_response_dispatch_seq"] = sim.g["cfg_block_b_dispatch_seq"]


def fresh(fw, target=1000, soc=70.0, grid_w=None, ceiling=None, duration=90.0):
    subs = fw["_substitutions"]
    cap = int(subs["ecco_dump_capability_w"])
    sim = ds.Sim(fw)
    sim.configure_dump_limits(ceiling if ceiling is not None else int(subs["ecco_dump_controller_max_ceiling_w"]), cap)
    sim.bank.update(ORIGINAL)
    sim.ent("dump_export_power").set(float(target))
    sim.ent("dump_stop_soc").set(25.0)
    sim.ent("dump_duration_minutes").set(float(duration))
    sim.ent("dump_write_enable").state = True
    sim.ent("dump_recovery_arm").state = False
    sim.ent("dump_limits_arm").state = False
    sim.ent("configuration_online").state = True
    sim.ent("configuration_polling").state = True
    sim.ent("ecco_battery_voltage").set(52.0)
    sim.g["ntp_synced"] = True
    sim.hour, sim.minute = 14, 0
    for i, t in enumerate([0, 530, 800, 1600, 1900, 2330]):
        sim.g[f"manual_cfg_reg{250 + i}_raw"] = t
    for i, f in enumerate([1, 0, 0, 0, 0, 0]):
        sim.g[f"manual_cfg_reg{274 + i}_raw"] = f
    config_poll(sim)
    sim.ent("ecco_battery_soc").publish_state(soc)
    sim.grid_w = -float(target) if grid_w is None else float(grid_w)
    sim.ent("ecco_grid_ct_power").publish_state(sim.grid_w)
    return sim


def meter(sim):
    sim._meter_n = getattr(sim, "_meter_n", 0) + 1
    return sim.grid_w - (sim._meter_n % 2)


def tick(sim, ms=15000, soc=70.0):
    sim.advance(ms)
    sim.ent("ecco_battery_soc").publish_state(soc)
    sim.ent("ecco_grid_ct_power").publish_state(meter(sim))
    config_poll(sim)
    sim.run_actions(watchdog(sim.fw))


def started(fw, **kw):
    sim = fresh(fw, **kw)
    sim.execute("start_dump_to_grid_override")
    assert sim.g["dump_active_persisted"], sim.status()
    return sim


def force_ceiling(sim, c):
    for r in range(256, 262):
        sim.bank[r] = c
    sim.g["dump_target_power"] = c
    sim.g["dump_runaway_ceiling_ref"] = float(c)
    return sim


def controller_writes(sim, since=0):
    """256-261 writes made by the controller (the restore writes the snapshot's original values)."""
    return [(a, v) for a, v in sim.writes()[since:] if a == 256 and v != [ORIGINAL[r] for r in range(256, 262)]]


def mark(sim):
    return (len(sim.writes()), len([m for m in sim.modbus_log if m[0] == "read"]), len(sim.nvs_commits))


def since(sim, m):
    return (len(sim.writes()) - m[0], len([x for x in sim.modbus_log if x[0] == "read"]) - m[1], len(sim.nvs_commits) - m[2])


def raise_in_window(fw, latch: bool):
    """A lease at 500 W whose controller wants to RAISE the ceiling (the grid imports 2000 W against a 500 W export target). The latch is set (or not) and the lease is still open:
    the watchdog tick that follows falls inside the gap measured in part [1] (the latch is a flag the loop reads at its tick, so every second of the gap is the same state)."""
    sim = started(fw, target=500, grid_w=2000.0, ceiling=3000)
    tick(sim)
    tick(sim)
    sim.D.r1.latch = latch
    m = mark(sim)
    tick(sim)
    return sim, since(sim, m)


def reduce_in_window(fw, latch: bool):
    """A mid-lease CEILING REDUCTION (the power ceiling was lowered): the controller steps the ceiling down at once, without waiting for the settle window."""
    sim = started(fw, target=500, grid_w=-500.0, ceiling=3000)
    force_ceiling(sim, 2500)
    sim.g["dump_op_ceiling_w"] = 2000
    sim.g["dump_lease_ceiling_w"] = 2000
    sim.D.r1.latch = latch
    m = mark(sim)
    tick(sim)
    return sim, since(sim, m)


def latch_during_read(fw):
    """The latch is set while the controller's own pre-write ownership read of 256-261 is in flight (the controller script is suspended in wait_until at that moment)."""
    sim = started(fw, target=500, grid_w=2000.0, ceiling=3000)
    tick(sim)
    tick(sim)
    real = sim.outcome_fn
    fired = {"n": 0, "writes_before": None}

    def outcome(k, addr, count):
        if k == "read" and addr == 256 and count == 6 and sim.g["dump_active_persisted"] and not fired["n"] and not sim.g["dump_operation_in_progress"]:
            fired["n"] = 1
            fired["writes_before"] = len(sim.writes())
            sim.D.r1.latch = True
        return real(k, addr, count)

    sim.outcome_fn = outcome
    tick(sim)
    after = sim.writes()[fired["writes_before"]:] if fired["writes_before"] is not None else None
    return sim, fired, after


def write_branch_with_latch(fw):
    """The write branch run directly (as the fcp2 suite does), with a decision to write already taken and the latch set: the re-check after the lock must cancel it."""
    script = next(s for s in fw["script"] if s["id"] == "dump_controller_tick")["then"]
    branch = next(a for a in script if "if" in a and "dump_controller_needs_write" in a["if"]["condition"]["lambda"] and "!id(dump_controller_fail_closed)" in a["if"]["condition"]["lambda"])
    s = started(fw, target=500)
    force_ceiling(s, 500)
    tick(s)
    m = mark(s)
    s.D.r1.latch = True
    s.g["dump_controller_needs_write"] = True
    s.g["dump_controller_fail_closed"] = False
    s.g["dump_controller_pending_ceiling"] = 1500
    s.run_actions([branch])
    return s, since(s, m)


def parse_windows(out: str) -> dict:
    rows = {}
    for line in out.replace("\r\n", "\n").split("\n"):
        if line.startswith("WINDOW "):
            parts = line.split()
            rows[parts[1]] = {k: int(v) for k, v in (p.split("=") for p in parts[2:])}
    return rows


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("fw25_latch_")
    try:
        print("[1] the real runtime: how long is a Dump lease open after the latch is set?")
        exe = tmp / "fw25_latch_window_harness.exe"
        r = H.build(cxx, HERE / "fw25_latch_window_harness.cpp", [H.INCLUDE], exe)
        check("the window harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:800])
        if r.returncode != 0:
            CHK.finish("fw25 dump latch")
        run = H.run_cmd([str(exe)])
        rows = parse_windows(run.stdout.decode("ascii", "replace"))
        want = ["owner_stop_no_profile", "owner_stop_valid_profile", "hazard_valid_profile", "hazard_valid_profile_4_failed_reads", "owner_stop_no_profile_6_failed_reads"]
        check("the harness ran every scenario", run.returncode == 0 and sorted(rows) == sorted(want), str(sorted(rows)))
        for name in want:
            w = rows.get(name, {})
            check(f"{name}: the latch is set at the trigger, the lease flags stay set until the terminate step is offered, and the latch is still set at that step",
                  w.get("latch_set") == 1 and w.get("open_until_terminate") == 1 and w.get("latch_at_terminate") == 1 and w.get("terminate_s", -1) >= 1, str(w))
        base = rows["hazard_valid_profile"]["terminate_s"]
        check("the gap is real and not zero: at least 2 s with the bus healthy (F4 verifies with two reads at least 2 s apart)", base >= 2, str(rows))
        check("failed bus reads make the gap longer, never shorter", rows["hazard_valid_profile_4_failed_reads"]["terminate_s"] > base and rows["owner_stop_no_profile_6_failed_reads"]["terminate_s"] > rows["owner_stop_no_profile"]["terminate_s"], str(rows))
        window_s = max(w["terminate_s"] for w in rows.values())
        check("the longest gap is bounded and shorter than the 15 s watchdog period only when the bus is healthy (a faulty bus can hold the lease open across a tick)", 2 <= window_s <= 60, str(window_s))
        print(f"  info  gap between the latch and the terminate step: {', '.join(f'{k}={v['terminate_s']} s' for k, v in rows.items())}")

        print("[2] the real Dump controller source, latch set, lease still open")
        fix_fw = load(LIVE_TEXT)
        old_text = revert(LIVE_TEXT, [0, 1, 2])
        old_fw = load(old_text)
        check("the fix adds exactly three latch terms to the controller script (and to nothing else of it)", tick_script_text(LIVE_TEXT).count(LATCH) == 3 and tick_script_text(old_text).count(LATCH) == 0)

        # the control: with no latch the controller regulates as before (the fix removes no regulation)
        sim_nl, d = raise_in_window(fix_fw, latch=False)
        check("control, no latch: the controller still RAISES the ceiling (a verified controller write of 1500 W after the pre-write read and the evidence commit)", d[0] > 0 and d[1] > 0 and d[2] > 0 and sim_nl.writes()[-1][1] == [1500] * 6 and sim_nl.g["dump_target_power"] == 1500, str((d, sim_nl.writes()[-1:])))
        # the defect, reproduced on the firmware before the fix, in every second of the gap
        so, do = raise_in_window(old_fw, latch=True)
        sf, df = raise_in_window(fix_fw, latch=True)
        check(f"BEFORE the fix, a watchdog tick inside the gap (the lease open, the latch set, up to {window_s} s in the runs above) RAISES the battery ceiling (DUMP-7 reproduced)",
              do[0] > 0 and so.writes()[-1][1] == [1500] * 6 and so.g["dump_target_power"] == 1500, str(do))
        check("WITH the fix the same tick writes nothing, reads nothing, commits nothing and holds no write lock; the ceiling stays 500 W; the controller does not even decide (no write cancelled, no pending write)",
              df == (0, 0, 0) and not sf.g["manual_write_in_progress"] and sf.g["dump_target_power"] == 500 and sf.bank[256] == 500
              and "WRITE CANCELLED" not in str(sf.g["dump_controller_state"]) and not sf.g["dump_controller_needs_write"], str((df, sf.g["dump_controller_state"])))
        so, do = reduce_in_window(old_fw, latch=True)
        sf, df = reduce_in_window(fix_fw, latch=True)
        sn, dn = reduce_in_window(fix_fw, latch=False)
        check("BEFORE the fix, a mid-lease ceiling REDUCTION is also written under the latch (the recovery manager owns the registers then)", do[0] > 0 and so.g["dump_target_power"] == 2000, str(do))
        check("WITH the fix the reduction is not written under the latch", df == (0, 0, 0) and sf.g["dump_target_power"] == 2500, str(df))
        check("control, no latch: the reduction is still written", dn[0] > 0 and sn.g["dump_target_power"] == 2000, str(dn))
        # the latch arriving during the controller's own ownership read
        so, fo, ao = latch_during_read(old_fw)
        sf, ff, af = latch_during_read(fix_fw)
        check("BEFORE the fix, a latch that arrives during the controller's own ownership read does not stop its write", fo["n"] == 1 and any(a == 256 and v[0] > 500 for a, v in ao), str((fo, ao)))
        check("WITH the fix that write is CANCELLED (nothing written after the latch), the lock is released and the controller says the lease is ending",
              ff["n"] == 1 and af == [] and sf.g["dump_target_power"] == 500 and not sf.g["manual_write_in_progress"] and sf.g["dump_controller_state"] == "WRITE CANCELLED - LEASE ENDING", str((ff, af, sf.g["dump_controller_state"])))
        # the write branch itself
        sw, dw = write_branch_with_latch(fix_fw)
        check("the write branch run with the latch set: no evidence commit, no read, no write; the lock is released and the write is marked cancelled", dw == (0, 0, 0) and not sw.g["manual_write_in_progress"] and sw.g["dump_controller_write_cancelled"], str(dw))
        ow, dow = write_branch_with_latch(old_fw)
        check("the same branch on the firmware before the fix writes under the latch", dow[0] > 0, str(dow))
        # the lease is closed by the recovery manager: nothing changes for a closed lease
        sc = started(fix_fw, target=500, grid_w=2000.0, ceiling=3000)
        tick(sc)
        tick(sc)
        sc.D.r1.latch = True
        # the recovery manager's terminate step closes the lease: the durable marker is cleared and the flags follow (ecco_clock_dongle yaml, IO_TERMINATE)
        sc.g["dump_marker_state"] = 0
        sc.g["dump_snapshot_valid"] = False
        sc.g["dump_active_persisted"] = False
        sc.g["dump_restore_requested"] = False
        m = mark(sc)
        tick(sc)
        check("a lease the recovery manager has closed (flag off, latch still set): still nothing is written", since(sc, m) == (0, 0, 0), str(since(sc, m)))

        print("[3] mutation: each of the three latch terms is needed")
        for i, (label, new, old) in enumerate(SITES):
            mtext = LIVE_TEXT.replace(new, old)
            assert mtext != LIVE_TEXT and LIVE_TEXT.count(new) == 1
            mfw = load(mtext)
            if i == 0:
                # the entry term is the first line of defence: without it the controller still decides (and the later checks cancel the write), so the state of the controller shows it
                sm, dm = raise_in_window(mfw, latch=True)
                killed = dm != (0, 0, 0) or "WRITE CANCELLED" in str(sm.g["dump_controller_state"]) or bool(sm.g["dump_controller_needs_write"])
            elif i == 1:
                sm, dm = write_branch_with_latch(mfw)
                killed = dm != (0, 0, 0)  # the evidence commit and the ownership read must not happen either
            else:
                sm, fm, am = latch_during_read(mfw)
                killed = any(a == 256 and v[0] > 500 for a, v in am)
            check(f"mutant: the latch term removed from {label}: caught by the scenario written for it", killed, label)
    finally:
        H.cleanup(tmp)
    CHK.finish("fw25 DUMP-7: the Dump control loop is silent under the recovery latch (real runtime window + real controller source + mutants)")


if __name__ == "__main__":
    main()
