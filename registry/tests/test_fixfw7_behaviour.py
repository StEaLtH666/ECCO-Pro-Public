#!/usr/bin/env python3
"""fixfw7 (round 7 of the firmware lane): the firmware glue of the part I review fixes, pinned against the REAL firmware text and run in the repository's simulator
(registry/tests/_dump_sim.py, with its transparent `ecco_r1::` stubs). The arithmetic and the state machines themselves are proven by registry/tests/r1_runtime_harness.cpp (test_r1_runtime.py,
scenarios s_fw7_*); this suite proves that the Dump restore script publishes true words and decides what it may decide, and that the glue gives the runtime the right inputs.

  [1] FW7-01 / F2-01 the partial Dump restore (the raise held only for the unknown battery reading) says "RESTORE DEFERRED - register 244 is restored" ONLY when it is true: the pre-read succeeded, register 244 is
      proven out of Allow Export and no block write failed; the 244 write error, the pre-read without a reply and the power block write error keep the WRITE FAILED family text and its containment suffix;
  [2] FW7-02 / F2-02 a partial restore never decides a FOREIGN value (no lockout, no "restored and verified", the retries go on, the powers stay contained); the full attempt that follows decides it;
  [3] the glue facts the runtime relies on (FW7-03 slot times, FW7-04 the dongle's UTC offset).

No I/O, no hardware. Writes nothing.
"""

from __future__ import annotations

import re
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
ORIGINAL = {244: 2, 256: 8000, 257: 8000, 258: 7000, 259: 8000, 260: 8000, 261: 5000}
SAVED = [8000, 8000, 7000, 8000, 8000, 5000]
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


def lease_at(c, target=1000, fw=None):
    """A lease whose controller has walked every slot to c W (the shape of test_fixfw6_behaviour.py lease_at)."""
    s = ds.Sim(fw if fw is not None else FW)
    s.configure_dump_limits(max(c, 3000), CAP)
    s.bank.update(ORIGINAL)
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
DEFERRED_EXT_HEAD = "RESTORE DEFERRED - an external change was found and is NOT overwritten; ECCO's own slot powers stay at the 500 W floor until the battery reading is known"
FAILED_HEAD = "RESTORE WRITE FAILED - inverter did not respond or refused; snapshot retained; will retry automatically with backoff"

print("[1] the partial Dump restore says 'register 244 is restored' only when it is true (FW7-01)")
# the control: no fault, the DEFERRED text is unchanged (the FW6 golden)
s = lease_at(6000, target=5500)
held_battery_only(s)
end_dump(s)
check("control (battery only, no fault): the DEFERRED text is the FW6 text, 244 restored, powers contained at the floor, the obligation stays", status(s) == DEFERRED and s.bank[244] == 2 and block(s) == [500] * 6 and s.g["dump_snapshot_valid"] and s.g["dump_export_unverified"] is False, status(s))

# probe P2: the 244 write fails: 244 is still on Allow Export
s = lease_at(6000, target=5500)
held_battery_only(s)
s.outcome_fn = lambda kind, addr, count: "error" if (kind == "write" and addr == 244) else "ok"
end_dump(s)
check("P2 the 244 write fails: 244 stays on Allow Export (0), export is NOT proven off, the powers are contained at the floor", s.bank[244] == 0 and s.g["dump_export_unverified"] is True and block(s) == [500] * 6, f"244={s.bank[244]} {block(s)}")
check("P2 ... the status is the WRITE FAILED text with the contained suffix and says nothing of 'restored' (on e58d858: 'RESTORE DEFERRED - register 244 is restored (no export)')",
      status(s).startswith(FAILED_HEAD) and "register 244 NOT proven out of Allow Export" in status(s) and "500 W floor" in status(s) and "244 is restored" not in status(s) and len(status(s)) <= 240, status(s))
check("P2 ... the obligation stays, retries go on with backoff, no lockout", s.g["dump_snapshot_valid"] and s.g["dump_comms_restore_attempts"] >= 1 and not s.g["dump_operator_needed"] and s.g["dump_marker_state"] == 1)

# probe P3: the ownership pre-read gets no reply: nothing is written at all
s = lease_at(6000, target=5500)
held_battery_only(s)
s.outcome_fn = lambda kind, addr, count: "no_response" if (kind == "read" and addr == 244 and count == 18) else "ok"
end_dump(s)
check("P3 the pre-read gets no reply: nothing is written (244 on Allow Export, the powers as the lease left them)", s.bank[244] == 0 and block(s) == [6000] * 6 and s.g["dump_export_unverified"] is True, f"244={s.bank[244]} {block(s)}")
check("P3 ... the status is the WRITE FAILED text and keeps the SG-04 suffix 'NOT proven out of Allow Export - export may continue' (on e58d858: the DEFERRED text without it, claiming the 500 W floor)",
      status(s).startswith(FAILED_HEAD) and status(s).endswith("; register 244 is NOT proven out of Allow Export - export may continue") and "500 W" not in status(s) and "244 is restored" not in status(s), status(s))

# probe P7: 244 is restored but the power block write fails: the powers stay at the lease's value
s = lease_at(6000, target=5500)
held_battery_only(s)
s.outcome_fn = lambda kind, addr, count: "error" if (kind == "write" and addr == 256) else "ok"
end_dump(s)
check("P7 the power block write fails: 244 IS restored, the powers stay at the lease's 6000 W (not the floor)", s.bank[244] == 2 and block(s) == [6000] * 6 and s.g["dump_export_unverified"] is False, f"244={s.bank[244]} {block(s)}")
check("P7 ... the status is the WRITE FAILED text (not DEFERRED: it must not say the powers are at the 500 W floor), the obligation stays",
      status(s).startswith(FAILED_HEAD) and "500 W floor" not in status(s) and "244 is restored" not in status(s) and s.g["dump_snapshot_valid"], status(s))

# the same faults when the raise is ALLOWED (the full path): the text is the one it always was (control of the family)
s = lease_at(6000, target=5500)
s.outcome_fn = lambda kind, addr, count: "error" if (kind == "write" and addr == 244) else "ok"
end_dump(s)
check("P4 control (battery known, the full path) with the 244 write error: the same WRITE FAILED family text and suffix as P2", status(s).startswith(FAILED_HEAD) and "register 244 NOT proven out of Allow Export" in status(s), status(s))

# a fault clears: the next attempt (the reading still unknown) is a no-fault partial one and says DEFERRED again
s = lease_at(6000, target=5500)
held_battery_only(s)
fault = {"on": True}
s.outcome_fn = lambda kind, addr, count: "error" if (fault["on"] and kind == "write" and addr == 244) else "ok"
end_dump(s)
failed_text = status(s)
fault["on"] = False
retry(s, 1)
check("the 244 write error clears: the next attempt restores 244 and the status turns to the true DEFERRED text", failed_text.startswith(FAILED_HEAD) and status(s) == DEFERRED and s.bank[244] == 2, f"{failed_text} | {status(s)}")

# P8: the first attempt restored 244 (a no-fault partial one); the next attempt's pre-read gets no reply: nothing is known now, the DEFERRED text needs a pre-read that succeeded
s = lease_at(6000, target=5500)
held_battery_only(s)
end_dump(s)
first_text = status(s)
s.outcome_fn = lambda kind, addr, count: "no_response" if (kind == "read" and addr == 244 and count == 18) else "ok"
retry(s, 1)
check("P8 a retry whose pre-read gets no reply (after a first attempt that did restore 244): the status is the WRITE FAILED text, not the DEFERRED text (the pre-read has to have succeeded in THIS attempt)", first_text == DEFERRED and status(s).startswith(FAILED_HEAD), status(s))

print("[2] a partial restore decides no FOREIGN value; the full attempt that follows does (FW7-02)")
# probe P5: one slot power was changed by someone else, the battery reading is unknown
s = lease_at(6000, target=5500)
held_battery_only(s)
s.bank[259] = 3000
end_dump(s)
check("P5 the partial attempt contains ECCO's own slots at the floor, restores 244 and leaves the external 3000 W of slot 4 alone", s.bank[244] == 2 and block(s) == [500, 500, 500, 3000, 500, 500], f"{s.bank[244]} {block(s)}")
check("P5 ... NO lockout: the operator is not asked, the obligation, the snapshot and the marker stay (on e58d858: OPERATOR DECISION REQUIRED, retries stopped, 'restored and verified')",
      s.g["dump_operator_needed"] is False and s.g["dump_snapshot_valid"] and s.g["dump_marker_state"] == 1 and s.g["dump_restore_foreign_this_attempt"] is False, f"needed={s.g['dump_operator_needed']} marker={s.g['dump_marker_state']}")
check("P5 ... the status is true: DEFERRED, names the external change as NOT overwritten, says nothing of 'restored and verified', fits 240 characters and keeps the family prefix",
      status(s).startswith(DEFERRED_EXT_HEAD) and "restored and verified" not in status(s) and "OPERATOR DECISION" not in status(s) and len(status(s)) <= 240, status(s))
n0 = s.g["dump_comms_restore_attempts"]
retry(s, 2)
check("P5 ... the retries go on with the existing backoff while the reading stays unknown: more attempts, still no lockout, the powers still contained", s.g["dump_comms_restore_attempts"] > n0 and s.g["dump_operator_needed"] is False and block(s) == [500, 500, 500, 3000, 500, 500] and status(s).startswith(DEFERRED_EXT_HEAD), f"{n0} -> {s.g['dump_comms_restore_attempts']} {block(s)} {status(s)}")
reading_back(s)
retry(s, 1)
check("P5b the reading is back: the full attempt restores ECCO's own slots to the SAVED powers (8000, 8000, 7000, -, 8000, 5000), leaves the genuinely external 3000 W of slot 4, and only now locks out for the operator",
      block(s) == [8000, 8000, 7000, 3000, 8000, 5000] and s.bank[244] == 2 and s.g["dump_operator_needed"] is True and s.g["dump_snapshot_valid"], f"{block(s)} needed={s.g['dump_operator_needed']}")
check("P5b ... the status of the lockout is the existing one (ECCO's own settings restored and verified; external change NOT overwritten), which is true now", status(s).startswith("OPERATOR DECISION REQUIRED - ECCO's own settings restored and verified; external change NOT overwritten (register 259 reads 3000W"), status(s))

# register 244 itself changed by someone else (neither the original nor Allow Export)
s = lease_at(6000, target=5500)
held_battery_only(s)
s.bank[244] = 1
end_dump(s)
check("a FOREIGN register 244 under the battery hold: not written, powers contained, NO lockout, the status names an external change (not 'register 244 is restored')",
      s.bank[244] == 1 and block(s) == [500] * 6 and s.g["dump_operator_needed"] is False and status(s).startswith(DEFERRED_EXT_HEAD) and "244 is restored" not in status(s), f"{s.bank[244]} {block(s)} {status(s)}")
reading_back(s)
retry(s, 1)
check("... and the full attempt decides it: the lockout for the operator, register 244 is still never written over", s.bank[244] == 1 and s.g["dump_operator_needed"] is True, f"{s.bank[244]} {s.g['dump_operator_needed']}")

# the full attempt from the start (the gate allows it): a FOREIGN value locks out at once, as before
s = lease_at(6000, target=5500)
s.bank[259] = 3000
end_dump(s)
check("control: with the raise ALLOWED a FOREIGN slot locks out at once, ECCO's own slots restored to the saved powers (the behaviour of every release before FW6)", s.g["dump_operator_needed"] is True and block(s) == [8000, 8000, 7000, 3000, 8000, 5000], f"{block(s)} {s.g['dump_operator_needed']}")

# the control of the whole partial path: no fault, no external value, the reading comes back
s = lease_at(6000, target=5500)
held_battery_only(s)
end_dump(s)
reading_back(s)
retry(s, 2)
check("control: no fault and no external value: the next attempt after the reading is back restores the saved powers and clears the obligation (RESTORED OK)", block(s) == SAVED and s.bank[244] == 2 and not s.g["dump_snapshot_valid"] and status(s).startswith("RESTORED OK"), status(s))

print("[3] the glue facts the runtime relies on (FW7-01 .. FW7-04)")
check("FW7-02: the FOREIGN decision of the outcome lambda needs a restore that is not raise-held", "if (id(dump_restore_pre_ok) && !id(dump_write_failed) && !id(r1_dump_raise_held) &&\n                    (id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2)) {" in TEXT)
check("FW7-01: the DEFERRED text is chosen only when the raise is held AND the pre-read succeeded AND 244 is proven out of Allow Export AND no block write failed",
      "const bool deferred_ok = id(r1_dump_raise_held) && id(dump_restore_pre_ok) && !id(dump_export_unverified) && !id(dump_restore_block_failed);" in TEXT and "deferred_ok ?" in TEXT)
check("every status of the Dump restore that FW7 can publish keeps a family prefix the control state read model knows (RESTORE DEFERRED, RESTORE WRITE FAILED) and fits the 240 characters of HB1", all(
    len(x) <= 240 for x in (DEFERRED, FAILED_HEAD + "; register 244 NOT proven out of Allow Export - ECCO's TOU power registers held at the 500 W floor", DEFERRED_EXT_HEAD + "; will retry automatically")) and "'RESTORE DEFERRED'" in (ROOT / "home-assistant" / "packages" / "ecco_control_state.yaml").read_text(encoding="utf-8"))
check("FW7-03: the baseline re-tick states the idle flag only for the slot times of its own fresh read (b.times, the registers 250..255 of read B) and the environment only for a cache that shows the saved profile's times",
      "g.idle_slot = f.inv_view_ok && r1_times_equal(b.times, f.slot_time);" in HEADER and "e.clock_view_ok = f.inv_view_ok && f.profile_class == PC_VALID && r1_times_equal(f.profile.reg250_255, f.slot_time);" in HEADER
      and "return r1_begin(rt, f, IP_BT_READ_SRC, IO_READ, kRegFullBFirst, 0, kRegFullBCount);" in HEADER and "b.times[i] = v[kRegTimeFirst - kRegFullBFirst + i];" in HEADER and "g.idle_slot = e.clock_view_ok;" in URM_H)
check("FW7-03: the baseline asks the existing read B shape (241, 53 registers) of the glue pump: no new read shape was added (the pump still has exactly the four shapes)",
      all(f"id(r1_io_reg) == {a} && id(r1_io_count) == {b}" in TEXT for a, b in ((274, 6), (230, 3), (241, 53), (230, 1))))
check("FW7-04: the read of the inverter clock states the UTC offset of the dongle's clock under which it was taken, the 1 s tick states the offset now and asks the view with it",
      "ecco_r1::r1_note_inverter_clock(ecco_r1::r1_rt(), millis(), difference, ecco_r1::r1_utc_offset_s(ntp_seconds, (uint32_t) now.timestamp));" in TEXT
      and "f.utc_offset_s = wall.is_valid() ? ecco_r1::r1_utc_offset_s((int32_t) (wall.hour * 3600 + wall.minute * 60 + wall.second), (uint32_t) wall.timestamp) : 0;" in TEXT
      and "f.inv_view_ok = ecco_r1::r1_inverter_clock_fresh(rt, ms, f.utc_offset_s);" in TEXT and TEXT.count("r1_inverter_clock_fresh(") == 1)
check("FW7-04: the header's freshness test compares the offset the read was taken under, and the manual sync guard takes it from the facts",
      "if (rt.inv_clock_off_s != off_s) return false;" in HEADER and "r1_inverter_clock_fresh(rt, f.now_ms, f.utc_offset_s)" in HEADER and "rt.inv_clock_off_s = off_s;" in HEADER)
OFF = re.search(r"constexpr int32_t r1_utc_offset_s\(int32_t local_sod, uint32_t epoch_s\) \{\n(.*?)\n\}", HEADER, re.S)
check("FW7-04: the offset function is the pure one the harness proves against the DST steps of 2026 (the arithmetic here is the stub's: local time of day minus UTC time of day, wrapped to +-12 hours)", OFF is not None and "epoch_s % 86400u" in OFF.group(1))
sim = ds.Sim(FW)
off = sim.D.r1.r1_utc_offset_s
check("... the repository simulator's stub agrees on the DST vectors (25 Oct 2026 00:30 UTC = 01:30 BST: 3600; 01:30 UTC = 01:30 GMT: 0; 29 Mar 2026 01:30 UTC = 02:30 BST: 3600; across midnight: 3600)",
      off(5400, 1792888200) == 3600 and off(5400, 1792891800) == 0 and off(9000, 1774747800) == 3600 and off(1800, 1792884600) == 3600 and off(43200, 1797422400) == 0)

print("[4] mutation: single-line mutants of the Dump restore script are each killed by the cases above (FW7-01, FW7-02)")


def key_cases(fw):
    """What the five key cases publish and leave behind, for the firmware text fw (a mutant is killed when it differs from the real one)."""
    out = {}
    for tag, setup, fault in (
        ("P1", lambda s: None, None),
        ("P2", lambda s: None, lambda kind, addr, count: "error" if (kind == "write" and addr == 244) else "ok"),
        ("P3", lambda s: None, lambda kind, addr, count: "no_response" if (kind == "read" and addr == 244 and count == 18) else "ok"),
        ("P7", lambda s: None, lambda kind, addr, count: "error" if (kind == "write" and addr == 256) else "ok"),
        ("P5", lambda s: s.bank.__setitem__(259, 3000), None),
        ("P5-244", lambda s: s.bank.__setitem__(244, 1), None),
    ):
        s = lease_at(6000, target=5500, fw=fw)
        held_battery_only(s)
        setup(s)
        if fault is not None:
            s.outcome_fn = fault
        end_dump(s)
        out[tag] = (status(s), bool(s.g["dump_operator_needed"]), tuple(block(s)), s.bank[244])
    s = lease_at(6000, target=5500, fw=fw)
    held_battery_only(s)
    end_dump(s)
    s.outcome_fn = lambda kind, addr, count: "no_response" if (kind == "read" and addr == 244 and count == 18) else "ok"
    retry(s, 1)
    out["P8"] = (status(s), bool(s.g["dump_operator_needed"]), tuple(block(s)), s.bank[244])
    s = lease_at(6000, target=5500, fw=fw)
    held_battery_only(s)
    s.bank[259] = 3000
    end_dump(s)
    reading_back(s)
    retry(s, 1)
    out["P5b"] = (status(s), bool(s.g["dump_operator_needed"]), tuple(block(s)), s.bank[244])
    return out


REFERENCE = key_cases(FW)
MUTANTS = [
    ("FW7-02: a raise-held restore decides a FOREIGN value", "if (id(dump_restore_pre_ok) && !id(dump_write_failed) && !id(r1_dump_raise_held) &&\n", "if (id(dump_restore_pre_ok) && !id(dump_write_failed) &&\n"),
    ("FW7-02: the FOREIGN decision is never made", "if (id(dump_restore_pre_ok) && !id(dump_write_failed) && !id(r1_dump_raise_held) &&\n", "if (false && id(dump_restore_pre_ok) && !id(dump_write_failed) && !id(r1_dump_raise_held) &&\n"),
    ("FW7-01: DEFERRED needs no successful pre-read", "const bool deferred_ok = id(r1_dump_raise_held) && id(dump_restore_pre_ok) &&", "const bool deferred_ok = id(r1_dump_raise_held) &&"),
    ("FW7-01: DEFERRED needs no proof that 244 is out of Allow Export", "&& !id(dump_export_unverified) && !id(dump_restore_block_failed);", "&& !id(dump_restore_block_failed);"),
    ("FW7-01: DEFERRED needs no successful block write", "&& !id(dump_export_unverified) && !id(dump_restore_block_failed);", "&& !id(dump_export_unverified);"),
    # (the term id(r1_dump_raise_held) of deferred_ok is redundant BY CONSTRUCTION in this else branch: with the raise not held, a failed attempt with a successful pre-read, 244 proven off and no block failure cannot reach it (the 244 and block
    # failures, the verify mismatch and the FOREIGN decision all take their own branch first); it states the meaning of the text and its mutant is equivalent, so it is not listed)
    ("FW7-01: DEFERRED is never published", "const bool deferred_ok = id(r1_dump_raise_held) && id(dump_restore_pre_ok)", "const bool deferred_ok = false && id(dump_restore_pre_ok)"),
    ("FW7-02: an external change is never named", "const bool external = id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2;", "const bool external = false;"),
    ("FW7-02: an external change is always named", "const bool external = id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2;", "const bool external = true;"),
    ("FW7-02: a foreign register 244 is not named", "const bool external = id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2;", "const bool external = id(dump_restore_foreign_mask) != 0;"),
    ("FW7-02: a foreign slot is not named", "const bool external = id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2;", "const bool external = id(dump_restore_244_action) == 2;"),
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
check(f"every one of {len(MUTANTS)} single-line mutants of the restore script is killed by the key cases (P1, P2, P3, P7, P5, P5 with a foreign 244, P5b)", not survivors, "; ".join(survivors))

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  " + f)
    sys.exit(1)
print("PASS: the firmware glue of the part I review fixes (FW7)")
