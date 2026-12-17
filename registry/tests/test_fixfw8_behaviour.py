#!/usr/bin/env python3
"""fixfw8 (round 8 of the firmware lane): the firmware glue of the part J review fixes, pinned against the REAL firmware text and run in the repository's simulator
(registry/tests/_dump_sim.py, with its transparent `ecco_r1::` stubs). The arithmetic and the state machines themselves are proven by registry/tests/r1_runtime_harness.cpp (test_r1_runtime.py,
scenario s_fw8_stale_discharge) and by the lockstep of test_urm_core.py; this suite proves that the Dump restore script publishes true words.

  [1] FW8-02 / V3-02 the partial Dump restore (the raise held only for the unknown battery reading) says "register 244 is restored (no export)" ONLY when the owner's ORIGINAL register 244 is not 0 (Allow Export);
      with an original of 0 (Allow Export, accepted at START, the D5 exemption) the status says that register 244 is back at the original Allow Export setting, and every FW7 text and golden stays;
  [2] the glue facts the runtime relies on (FW8-01: the baseline and the recovery manager state the discharge rule from the slot times of the fresh read).

No I/O, no hardware. Writes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import _dump_sim as ds  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


FIRMWARE_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
TEXT = FIRMWARE_PATH.read_text(encoding="utf-8")
FW = ds.load_firmware_text(TEXT)
HEADER = (ROOT / "firmware" / "include" / "ecco_r1_runtime.h").read_text(encoding="utf-8")
URM_H = (ROOT / "firmware" / "include" / "ecco_urm.h").read_text(encoding="utf-8")
SUBS = FW["_substitutions"]
CAP = int(SUBS["ecco_dump_capability_w"])
SAVED = [8000, 8000, 7000, 8000, 8000, 5000]
_WD: dict = {}


def original(r244: int) -> dict:
    return {244: r244, 256: 8000, 257: 8000, 258: 7000, 259: 8000, 260: 8000, 261: 5000}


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


def lease_at(c, target=1000, fw=None, orig244=2):
    """A lease whose controller has walked every slot to c W (the shape of test_fixfw7_behaviour.py lease_at), for an owner whose ORIGINAL register 244 is orig244 (0 = Allow Export)."""
    s = ds.Sim(fw if fw is not None else FW)
    s.configure_dump_limits(max(c, 3000), CAP)
    s.bank.update(original(orig244))
    for k, v in (("dump_export_power", float(target)), ("dump_stop_soc", 25.0), ("dump_duration_minutes", 90.0), ("ecco_battery_voltage", 52.0)):
        s.ent(k).set(v)
    for k, v in (("dump_write_enable", True), ("dump_recovery_arm", False), ("dump_limits_arm", False), ("configuration_online", True), ("configuration_polling", True), ("ecco_restart_arm", False)):
        s.ent(k).state = v
    s.g["ntp_synced"] = True
    for i, t in enumerate([0, 530, 800, 1600, 1900, 2330]):
        s.g[f"manual_cfg_reg{250 + i}_raw"] = t
    for i, f in enumerate([1, 0, 0, 0, 0, 0]):
        s.g[f"manual_cfg_reg{274 + i}_raw"] = f
    config_poll(s)
    s.ent("ecco_battery_soc").publish_state(70.0)
    s.grid_w = -float(target)
    s.ent("ecco_grid_ct_power").publish_state(s.grid_w)
    s.execute("start_dump_to_grid_override")
    assert s.g["dump_active_persisted"], str(s.ent("dump_status").state)
    for r in range(256, 262):
        s.bank[r] = c
    s.g["dump_target_power"] = c
    s.g["dump_evidence_pending_ceiling"] = c
    s.g["dump_runaway_ceiling_ref"] = float(c)
    s.advance(40000)
    return s


def status(s):
    return str(s.ent("dump_status").state)


def end_dump(s):
    s.execute("request_dump_end", {"reason": ds.CStr("TEST END")})


def retry(s, n=1):
    for _ in range(n):
        s.advance(15000)
        s.ent("ecco_battery_soc").publish_state(70.0)
        config_poll(s)
        s.g["dump_restore_next_attempt_ms"] = 0
        s.run_actions(watchdog(s.fw))


def held_battery_only(s):
    """The gate says that ONLY the battery reading holds the raise (register 190 frozen or missing)."""
    s.D.r1.restore_allowed = False
    s.D.r1.restore_reason = 100
    s.D.r1.restore_battery_only = True


def reading_back(s):
    s.D.r1.restore_allowed = True
    s.D.r1.restore_battery_only = False


def block(s):
    return [s.bank[r] for r in range(256, 262)]


DEFERRED = "RESTORE DEFERRED - register 244 is restored (no export); the slot powers stay at the 500 W floor until the battery reading is known; will retry automatically"
DEFERRED_ORIG = "RESTORE DEFERRED - register 244 is back at the original Allow Export setting; the slot powers stay at the 500 W floor until the battery reading is known; will retry automatically"
DEFERRED_EXT_HEAD = "RESTORE DEFERRED - an external change was found and is NOT overwritten; ECCO's own slot powers stay at the 500 W floor until the battery reading is known"
FAILED_HEAD = "RESTORE WRITE FAILED - inverter did not respond or refused; snapshot retained; will retry automatically with backoff"

print("[1] the partial Dump restore says 'no export' only when the owner's original register 244 is not Allow Export (FW8-02)")
# V3-02 (probe Q1 of the review): the original register 244 is 0 (Allow Export), the battery reading is unknown
s = lease_at(6000, target=5500, orig244=0)
held_battery_only(s)
end_dump(s)
check("Q1 the original 244 is 0 (Allow Export), the reading unknown: nothing is written to 244 (it reads 0 = the original), the powers are contained at the floor, the obligation stays, export_unverified is false (the premise of the finding)",
      s.bank[244] == 0 and block(s) == [500] * 6 and s.g["dump_snapshot_valid"] and s.g["dump_export_unverified"] is False and s.g["dump_snapshot_reg244"] == 0, f"244={s.bank[244]} {block(s)} snap={s.g['dump_snapshot_reg244']}")
check("Q1 ... the status is TRUE: register 244 is back at the original Allow Export setting (on bb0a4f34: 'register 244 is restored (no export)' while export is allowed)",
      status(s) == DEFERRED_ORIG and "no export" not in status(s) and len(status(s)) <= 240, status(s))
check("Q1 ... the family prefix of the control state read model (RESTORE DEFERRED) and the 240 characters of HB1 are kept", status(s).startswith("RESTORE DEFERRED - ") and len(DEFERRED_ORIG) <= 240, str(len(DEFERRED_ORIG)))
n0 = s.g["dump_comms_restore_attempts"]
retry(s, 2)
check("Q1 ... the retries go on with the reading unknown, the same true text, no lockout", s.g["dump_comms_restore_attempts"] > n0 and status(s) == DEFERRED_ORIG and s.g["dump_operator_needed"] is False and block(s) == [500] * 6 and s.bank[244] == 0, f"{n0} -> {s.g['dump_comms_restore_attempts']} {status(s)}")
reading_back(s)
retry(s, 2)
check("Q1 ... the reading is back: the saved powers return, register 244 stays at the original 0, the obligation is cleared (RESTORED OK)", block(s) == SAVED and s.bank[244] == 0 and not s.g["dump_snapshot_valid"] and status(s).startswith("RESTORED OK"), f"{block(s)} {status(s)}")

# the controls: an original that is not Allow Export keeps the FW6 / FW7 text exactly
for orig in (1, 2):
    s = lease_at(6000, target=5500, orig244=orig)
    held_battery_only(s)
    end_dump(s)
    check(f"control: the original 244 is {orig} (not Allow Export): the no-export text of FW6 / FW7 is unchanged, 244 is back at {orig}, powers contained, the obligation stays",
          status(s) == DEFERRED and s.bank[244] == orig and block(s) == [500] * 6 and s.g["dump_snapshot_valid"] and s.g["dump_export_unverified"] is False, f"{status(s)} 244={s.bank[244]}")

# the original is Allow Export and something else fails: the FW7 texts are untouched
s = lease_at(6000, target=5500, orig244=0)
held_battery_only(s)
s.outcome_fn = lambda kind, addr, count: "error" if (kind == "write" and addr == 256) else "ok"
end_dump(s)
check("original 244 = 0 and the power block write fails: the WRITE FAILED text (not DEFERRED), the obligation stays (the FW7 family text is unchanged)", status(s).startswith(FAILED_HEAD) and "500 W floor" not in status(s) and s.g["dump_snapshot_valid"], status(s))
s = lease_at(6000, target=5500, orig244=0)
held_battery_only(s)
s.outcome_fn = lambda kind, addr, count: "no_response" if (kind == "read" and addr == 244 and count == 18) else "ok"
end_dump(s)
check("original 244 = 0 and the ownership pre-read gets no reply: the WRITE FAILED family text (not DEFERRED: the pre-read has to have succeeded in THIS attempt)", status(s).startswith(FAILED_HEAD) and "register 244 is back" not in status(s) and "no export" not in status(s), status(s))
s = lease_at(6000, target=5500, orig244=0)
held_battery_only(s)
s.bank[259] = 3000
end_dump(s)
check("original 244 = 0 and a foreign slot power: the external-change text of FW7 (it claims nothing about register 244), no lockout, powers contained", status(s).startswith(DEFERRED_EXT_HEAD) and s.g["dump_operator_needed"] is False and block(s) == [500, 500, 500, 3000, 500, 500], status(s))
s = lease_at(6000, target=5500, orig244=0)
end_dump(s)
check("original 244 = 0 and the raise ALLOWED (the full path, the battery known): RESTORED OK as ever", status(s).startswith("RESTORED OK") and block(s) == SAVED and s.bank[244] == 0 and not s.g["dump_snapshot_valid"], status(s))

print("[2] the glue the runtime relies on (FW8-01, FW8-02)")
check("FW8-02: the DEFERRED text for an original register 244 that is not Allow Export is chosen by the snapshot value of register 244, and the original-Allow-Export text exists exactly once",
      "id(dump_snapshot_reg244) != 0 ?" in TEXT and TEXT.count(DEFERRED_ORIG.replace("RESTORE DEFERRED - ", "RESTORE DEFERRED - ")) == 1 and TEXT.count(DEFERRED) == 1)
check("FW8-02: every FW7 condition of the DEFERRED family is untouched (the pre-read, 244 proven off, no failed block write, the external change named)",
      "const bool deferred_ok = id(r1_dump_raise_held) && id(dump_restore_pre_ok) && !id(dump_export_unverified) && !id(dump_restore_block_failed);" in TEXT
      and "const bool external = id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2;" in TEXT and "deferred_ok ?" in TEXT)
check("FW8-01: the baseline states the discharge rule of a tickable slot from the times of its own fresh read (read B), the environment states the slot-times fact on its own",
      "if (!r1_times_equal(b.times, f.slot_time)) g.discharge_rule = DR_BY_KIND;" in HEADER and "e.times_view_ok = f.profile_class == PC_VALID && r1_times_equal(f.profile.reg250_255, f.slot_time);" in HEADER
      and "if (!e.times_view_ok) {" in URM_H and "bool times_view_ok = true;" in URM_H)
check("FW8-01: every FW5, FW6 and FW7 statement of the rule stays (the discharge rule is set for a tickable slot, the idle flag keeps its two conditions)",
      "g.idle_slot = f.inv_view_ok && r1_times_equal(b.times, f.slot_time);" in HEADER and "e.clock_view_ok = f.inv_view_ok && f.profile_class == PC_VALID && r1_times_equal(f.profile.reg250_255, f.slot_time);" in HEADER
      and "if (((f.tickable_mask >> b.slot) & 1u) != 0) {\n        g.discharge_rule = DR_NEVER;" in HEADER and "g.idle_slot = e.clock_view_ok;" in URM_H)
check("FW8-01: no new Modbus read shape: the pump still has exactly the four shapes, and the baseline still asks read B (241, 53 registers)",
      all(f"id(r1_io_reg) == {a} && id(r1_io_count) == {b}" in TEXT for a, b in ((274, 6), (230, 3), (241, 53), (230, 1))) and "return r1_begin(rt, f, IP_BT_READ_SRC, IO_READ, kRegFullBFirst, 0, kRegFullBCount);" in HEADER)

print("[3] mutation: single-line mutants of the status choice are each killed by the cases above (FW8-02)")


def key_cases(fw):
    """What the key cases publish for the firmware text fw (a mutant is killed when it differs from the real one)."""
    out = {}
    for tag, orig, setup, fault in (
        ("orig0", 0, lambda s: None, None),
        ("orig1", 1, lambda s: None, None),
        ("orig2", 2, lambda s: None, None),
        ("orig0-foreign", 0, lambda s: s.bank.__setitem__(259, 3000), None),
        ("orig0-block", 0, lambda s: None, lambda kind, addr, count: "error" if (kind == "write" and addr == 256) else "ok"),
        ("orig2-244", 2, lambda s: None, lambda kind, addr, count: "error" if (kind == "write" and addr == 244) else "ok"),
    ):
        s = lease_at(6000, target=5500, fw=fw, orig244=orig)
        held_battery_only(s)
        setup(s)
        if fault is not None:
            s.outcome_fn = fault
        end_dump(s)
        out[tag] = (status(s), bool(s.g["dump_operator_needed"]), tuple(block(s)), s.bank[244])
    return out


REFERENCE = key_cases(FW)
MUTANTS = [
    ("FW8-02: the no-export text is always chosen", "(id(dump_snapshot_reg244) != 0 ?\n", "(true ?\n"),
    ("FW8-02: the original-Allow-Export text is always chosen", "(id(dump_snapshot_reg244) != 0 ?\n", "(false ?\n"),
    ("FW8-02: the choice is inverted", "(id(dump_snapshot_reg244) != 0 ?\n", "(id(dump_snapshot_reg244) == 0 ?\n"),
    ("FW8-02: the choice looks at register 244 as the lease left it", "(id(dump_snapshot_reg244) != 0 ?\n", "(id(dump_snapshot_reg244) > 1 ?\n"),
    ("FW8-02: the original-Allow-Export text claims no export", "register 244 is back at the original Allow Export setting; the slot powers", "register 244 is restored (no export); the slot powers"),
    ("FW8-02: the original-Allow-Export text names no setting", "register 244 is back at the original Allow Export setting; the slot powers", "register 244 is back at the original setting; the slot powers"),
    ("FW8-02: the original-Allow-Export text leaves the floor out", "register 244 is back at the original Allow Export setting; the slot powers stay at the 500 W floor", "register 244 is back at the original Allow Export setting; the slot powers stay as they were"),
]
survivors = []
for desc, old, new in MUTANTS:
    if TEXT.count(old) != 1:
        survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
        continue
    mutated = TEXT.replace(old, new)
    try:
        killed = key_cases(ds.load_firmware_text(mutated)) != REFERENCE
    except Exception:  # noqa: BLE001 - a mutant that cannot even run is killed
        killed = True
    if not killed:
        survivors.append(desc)
check(f"every one of {len(MUTANTS)} single-line mutants of the status choice is killed by the key cases (original 244 = 0, 1, 2, with a foreign slot, with a failed block write, with a failed 244 write)", not survivors, "; ".join(survivors))

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  " + f)
    sys.exit(1)
print("PASS: the firmware glue of the part J review fixes (FW8)")
