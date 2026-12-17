#!/usr/bin/env python3
"""fixfw4 (round 4 of the firmware lane): the firmware glue of the independent verification fixes, pinned against the REAL firmware text and run in the repository's simulator
(registry/tests/_dump_sim.py, with its transparent `ecco_r1::` pass-through). The arithmetic and the state machines themselves are proven by registry/tests/r1_runtime_harness.cpp (test_r1_runtime.py,
scenarios s_fw4_*) and by the lockstep suites; this suite proves that the firmware gives them the right inputs, in the right order, and obeys their answers.

  [1] FW4-09 the boot of the runtime: the profile facts are filled from the V2 cache BEFORE ecco_r1::r1_boot (an episode opened at boot records the generation of the saved profile);
  [2] FW4-02 / FW4-01 / FW4-10 the 1 s tick hands the runtime the battery discharge, the poll counter and the inverter-clock view, before it ticks;
  [3] FW4-03 the six apply scripts write in the order the guard models (232, the times, the power, the target, the source word; slot 6 writes its start and then its end), start the watch BEFORE the first write
      and stop at the first failed write: a partial apply leaves exactly the states the guard judged;
  [4] FW4-07 the safety census behind Safe To Flash and the gated Restart reads the R1 runtime (busy terms are never overridable, owed terms are overridable and keep Safe To Flash off);
  [5] FW4-17 the register 244 retire comment says what the recovery manager does with register 244;
  [6] FW4-08 the Save refusal of the sidecar is the runtime's r1_save_blocked and a lost store is cleared by r1_durable_restored.

No I/O, no hardware. Writes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _dump_sim as ds  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


FIRMWARE_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
FW = ds.load_firmware(FIRMWARE_PATH)
TEXT = FIRMWARE_PATH.read_text(encoding="utf-8")
HEADER = (ROOT / "firmware" / "include" / "ecco_r1_runtime.h").read_text(encoding="utf-8")
SCRIPTS = {s["id"]: s for s in FW["script"]}
if not hasattr(ds.Entity, "current_option"):
    ds.Entity.current_option = lambda self: self.state  # a select keeps its option in .state (the Manual TOU suites do the same)


def lambdas(node):
    """every lambda body of a script, in document order"""
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "lambda" and isinstance(v, str):
                out.append(v)
            else:
                out.extend(lambdas(v))
    elif isinstance(node, list):
        for v in node:
            out.extend(lambdas(v))
    return out


def write_order(node):
    """the start_address of every write_multiple_registers action of a script, in document order"""
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "modbus_client.write_multiple_registers":
                out.append(int(v["start_address"]))
            else:
                out.extend(write_order(v))
    elif isinstance(node, list):
        for v in node:
            out.extend(write_order(v))
    return out


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [1] FW4-09: the boot of the runtime
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[1] the boot fills the profile facts before the runtime boots (FW4-09)")
boot = lambdas(SCRIPTS["r1_boot"])[0]
i_load = boot.index("r1_profile_set_loaded(ecco_r1::r1_profile_cache()")
i_cls = boot.index("f.profile_class = ecco_r1::r1_profile_class(ecco_r1::r1_profile_cache());")
i_prof = boot.index("f.profile = ecco_r1::r1_profile_cache().p;")
i_boot = boot.index("ecco_r1::r1_boot(rt, f, b);")
check("the V2 profile is loaded, then the facts take its class and copy, then the runtime boots (419a49e booted first: an episode opened at boot recorded generation 0 and the readiness read PROFILE_GENERATION_CHANGED for ever)",
      i_load < i_cls < i_prof < i_boot)
check("the facts of the boot carry the profile BEFORE the lease flags too (the lease and the profile are both facts of the episode the boot opens)", i_prof < boot.index("f.obligation_open ="))
check("no other place boots the runtime", TEXT.count("ecco_r1::r1_boot(") == 1)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [2] FW4-02, FW4-01, FW4-10: the facts of the 1 s tick
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[2] the 1 s tick states the battery, the poll counter and the inverter-clock view")
tick = next(lam for iv in FW["interval"] for lam in lambdas(iv) if "ecco_r1::r1_tick(rt, f);" in lam)
check("the battery facts come from the telemetry frame of the CT (register 190 output power, positive = discharge) and its own freshness stamp (20 s), and a missing or NaN reading is NOT known",
      " ".join(tick[tick.index("f.batt_ok = "):tick.index("f.batt_discharge_w =")].split()) == "f.batt_ok = ecco_r1::r1_battery_fresh(ms, id(dump_bp_last_ms)) && id(ecco_battery_power).has_state() && !std::isnan(id(ecco_battery_power).state) && !ecco_r1::r1_battery_frozen(id(dump_bp_same_count), ${ecco_dump_frozen_samples});"   # fixfw5 (FW5-07): ... and the reading is not FROZEN (the frozen rule of the Dump guard); the FW4 line is a prefix of it
      and "f.batt_discharge_w = (f.batt_ok && id(ecco_battery_power).state > 0.0f) ? (int32_t) lroundf(std::min(id(ecco_battery_power).state, 30000.0f)) : 0;" in tick)
check("the poll counter is the configuration cache's (it rises once per completed poll) and the inverter-clock view is the FW3 reading (fresh within 90 s), both before the tick", all(
    s in tick and tick.index(s) < tick.index("ecco_r1::r1_tick(rt, f);") for s in (
        "f.poll_seq = (uint32_t) id(cfg_block_b_seq);", "f.inv_view_ok = ecco_r1::r1_inverter_clock_fresh(rt, ms, f.utc_offset_s);", "f.inv_view_diff_s = rt.inv_clock_diff_s;", "f.batt_ok = ")))
check("the facts are filled before the runtime ticks and the slot facts are derived after the live table", tick.index("f.poll_seq =") < tick.index("ecco_r1::r1_slot_facts_apply(f);") < tick.index("ecco_r1::r1_tick(rt, f);"))
check("the battery output power is stamped by its own sensor callback (dump_bp_last_ms), the reading the freshness rule judges", TEXT.count("id(dump_bp_last_ms) = bp_now;") == 1)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [3] FW4-03: the write order of the editor and the watch before the first write
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[3] the apply scripts write in the order the guard models, and the watch starts before the first write (FW4-03)")
EXPECT = {n: [232, 249 + n, 255 + n, 267 + n, 273 + n] for n in range(1, 6)}
EXPECT[6] = [232, 255, 250, 261, 273, 279]
for n in range(1, 7):
    order = write_order(SCRIPTS[f"apply_manual_slot{n}"])
    verify_reads = order[len(EXPECT[n]):]
    check(f"slot {n}: the writes are, in order, register 232, the start (and end), the power, the target and the source word: {EXPECT[n]}", order[:len(EXPECT[n])] == EXPECT[n] and not verify_reads, str(order))
    lam = lambdas(SCRIPTS[f"apply_manual_slot{n}"])
    first_action = SCRIPTS[f"apply_manual_slot{n}"]["then"][0]["if"]["then"][0]
    check(f"slot {n}: the first action after the admission is the lambda that starts the watch (r1_editor_commit): before ANY register is written", "lambda" in first_action and "r1_editor_commit" in first_action["lambda"])
check("the header's chain evaluates the states in that order: 232, the times, the power, the target, the source", all(
    HEADER.index(a) < HEADER.index(b) for a, b in (("cur.grid_enable = c.grid_enable;  // 1: register 232", "cur.start_hhmm = c.start_hhmm;    // 2: the times"),
                                                    ("cur.start_hhmm = c.start_hhmm;    // 2: the times", "cur.power_w = c.power_w;          // 3: the power"),
                                                    ("cur.power_w = c.power_w;          // 3: the power", "cur.soc = c.soc;                  // 4: the target"))))
check("... and slot 6 is the one slot whose time write is split (start register 255, then end register 250) in both: the state after its start write is judged on its own", "if (c.slot != kSlotCount - 1) {" in HEADER and "slot 6 writes its own start (register 255) first and its end (register 250) after it" in HEADER and EXPECT[6][1:3] == [255, 250])


def apply_sim(n, fail_at=None):
    sim = ds.Sim(FW)
    sim.scripts["poll_inverter_configuration"] = {"id": "poll_inverter_configuration", "then": []}
    bank = {230: 185, 232: 1, 244: 2, 250: 100, 251: 200, 252: 300, 253: 400, 254: 500, 255: 600,
            **{256 + i: 3000 for i in range(6)}, **{268 + i: (80 if i == 0 else 5) for i in range(6)}, **{274 + i: (1 if i == 0 else 0) for i in range(6)}}
    sim.bank = dict(bank)
    sim.g["manual_config_raw_cache_valid"] = True
    for r in [232, *range(250, 262), *range(268, 280)]:
        sim.g[f"manual_cfg_reg{r}_raw"] = bank[r]
    sim.ent("configuration_online").set(True)
    sim.g[f"manual_slot{n}_staging_loaded"] = True
    staged = {1: (100, 200, 3000, 80), 2: (200, 300, 3000, 5), 3: (300, 400, 3000, 5), 4: (400, 500, 3000, 5), 5: (500, 600, 3000, 5), 6: (600, 100, 3000, 5)}[n]
    for name, v in zip(("start_hhmm", "end_hhmm", "power", "soc"), staged):
        sim.ent(f"manual_slot{n}_{name}").set(v)
    sim.ent(f"manual_slot{n}_charge_source").set(ds.CStr("Grid"))
    sim.ent(f"manual_slot{n}_mode").set(ds.CStr("General"))
    sim.ent("manual_stage_grid_charge_enabled").set(True)
    sim.ent("manual_config_write_enable").set(True)
    if fail_at is not None:
        sim.outcome_fn = lambda kind, addr, count: "error" if kind == "write" and addr == fail_at else "ok"
    sim.D.r1.calls.clear()
    sim.execute(f"apply_manual_slot{n}")
    return sim


def real_writes(sim):
    return [e[1] for e in sim.modbus_log if e[0] == "write"]


for n, fail in ((1, 268), (4, 271)):
    ok = apply_sim(n)
    check(f"slot {n}: an apply with no failure writes the five registers in the guarded order", real_writes(ok) == EXPECT[n], str(real_writes(ok)))
    s = apply_sim(n, fail_at=fail)
    done = real_writes(s)
    check(f"slot {n}: a failed write ({fail}, the target) stops the apply there: exactly the states the guard judged were written (232, the times, the power, the target), the source word was never written",
          done == EXPECT[n][:4] and str(s.ent("manual_config_last_result").state).startswith("FAILED"), f"{done} {s.ent('manual_config_last_result').state}")
    check(f"slot {n}: ... the watch was started once, before the first write (the commit does not depend on the writes)", [c for c in s.D.r1.calls if c[0] == "r1_editor_commit"] == [("r1_editor_commit",)])
    f0 = apply_sim(n, fail_at=232)
    check(f"slot {n}: ... even when the very first write fails the watch was started and nothing else was written", real_writes(f0) == [232] and [c for c in f0.D.r1.calls if c[0] == "r1_editor_commit"] == [("r1_editor_commit",)])

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [4] FW4-07: the safety census
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[4] the safety census reads the R1 runtime (FW4-07)")
census_lam = lambdas(SCRIPTS["ecco_safety_census"])[0]
check("the census asks the runtime: a BUSY term in the transaction chain, an OWED term at the end of the owed chain",
      "else if (ecco_r1::r1_census_is_busy(ecco_r1::r1_rt())) {" in census_lam and "r = ecco_r1::r1_census_busy(ecco_r1::r1_rt());" in census_lam
      and "else if (ecco_r1::r1_census_is_owed(ecco_r1::r1_rt())) {" in census_lam and "r = ecco_r1::r1_census_owed(ecco_r1::r1_rt());" in census_lam
      and census_lam.index("r1_census_is_busy") < census_lam.index("busy = false;", census_lam.index("r1_census_is_busy")) < census_lam.index("r1_census_is_owed"))


def census(busy_text="", owed_text="", **flags):
    s = ds.Sim(FW)
    s.D.r1.census_busy = busy_text
    s.D.r1.census_owed = owed_text
    for k, v in flags.items():
        s.g[k] = v
    s.execute("ecco_safety_census")
    return s


s0 = census()
check("nothing owed anywhere: the census is empty, Safe To Flash reads on (positive control)", s0.g["ecco_unsafe_reason"] == "" and s0.g["ecco_unsafe_busy"] is False)
s1 = census(owed_text="a recovery episode is open (the recovery latch is set)")
check("the recovery latch (an R1 owed term) with no legacy lease open: the census names it, it is NOT busy (an armed Restart may override it), Safe To Flash is OFF (on 419a49e it read on)",
      s1.g["ecco_unsafe_reason"] == "a recovery episode is open (the recovery latch is set)" and s1.g["ecco_unsafe_busy"] is False)
s2 = census(busy_text="an F4 stop of grid charging is in progress", owed_text="a recovery episode is open (the recovery latch is set)")
check("an F4 run in progress is BUSY: never overridable, and it is named before any owed term", s2.g["ecco_unsafe_reason"] == "an F4 stop of grid charging is in progress" and s2.g["ecco_unsafe_busy"] is True)
s3 = census(owed_text="a planned stop still owes its baseline re-tick", dump_marker_state=1)
check("the legacy owed terms keep their precedence (a Dump restore owed is named before the R1 term)", s3.g["ecco_unsafe_reason"] == "a Dump to Grid restore is owed")


def restart(s, armed):
    s.ent("ecco_restart_arm").state = armed
    s.g["ecco_restart_arm_ms"] = s.millis()
    n = len(s.pressed)
    s.execute("ecco_restart_request")
    return len(s.pressed) > n, str(s.ent("ecco_restart_status").state)


r = ds.Sim(FW)
r.D.r1.census_owed = "a recovery episode is open (the recovery latch is set)"
did, st = restart(r, False)
check("the gated Restart is REFUSED with the recovery latch set and says why (419a49e answered RESTARTING: nothing owed)", not did and st.startswith("REFUSED - a recovery episode is open"), st)
r = ds.Sim(FW)
r.D.r1.census_owed = "a recovery episode is open (the recovery latch is set)"
did, st = restart(r, True)
check("... the owner's armed override still works for an owed term (the boot path re-opens it from the durable markers)", did and st.startswith("RESTARTING (override)"), st)
r = ds.Sim(FW)
r.D.r1.census_busy = "an F4 stop of grid charging is in progress"
did, st = restart(r, True)
check("... but never while an F4 run or an R1 operation is on the bus", not did and "never overridable" in st, st)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [5] FW4-17 and [6] FW4-08
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[5] the register 244 retire comment (FW4-17) and [6] the Save refusal of the sidecar (FW4-08)")
check("the F-16 comment no longer says register 244 WAS set to zero export: it says when the recovery manager lowers it, and that ECCO keeps no path back to the owner's value", all(
    s in TEXT for s in ("the recovery manager lowers register 244 to zero export ONLY when the saved profile", "says zero export and the live value is 0 (allow export); in every other case it leaves register 244 as it is",
                        "ECCO keeps NO path back to the owner's earlier value"))
      and "(the recovery manager has set register 244 to zero export;" not in TEXT)
sidecar = lambdas(SCRIPTS["r1_profile_v2_sync"])[0]
check("the sidecar's candidate refusal is the runtime's r1_save_blocked (which exempts a lost store alone: FW4-08) and a stored V2 Save after a lost store calls r1_durable_restored",
      "ecco_r1::r1_save_blocked(ecco_r1::r1_rt(), vf)" in sidecar and "if (want_valid && rt.urm.durable_lost) ecco_r1::r1_durable_restored(rt, ecco_r1::r1_facts());" in sidecar)
check("the runtime's r1_save_blocked exempts exactly the lost-store-alone state and keeps the unowned floor (FW4-13) as a refusal", "if (rt.unowned_floor) return true;" in HEADER and "if (r1_durable_lost_only(rt, f)) return false;" in HEADER)

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    sys.exit(1)
print("PASS: the firmware glue of the fixfw4 verification fixes is wired as described")
