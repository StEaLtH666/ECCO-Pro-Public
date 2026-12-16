#!/usr/bin/env python3
"""fixfw2 (round 2 of the firmware lane): the REAL firmware lambdas of the three behaviour changes, run in the repository's simulator (registry/tests/_dump_sim.py, with its transparent `ecco_r1::` pass-through).

  [1] Free Power START, owner direction 5: the START check is the one that REDUCES the power to the import headroom (ecco_r1::r1_fp_start_check); the commit uses the power the check granted (the six slot powers,
      register 230 and the intended values of the durable snapshot all follow it), the status says REDUCED, and the text of an ordinary START is byte-for-byte the old one;
  [2] Gentle START, HA-05 firmware half: the START check is sized by ecco_r1::r1_gentle_start_safe_a with the live register 230, the battery output power, the PV power and the lease's staged minimum;
  [3] TOU editor, WS-02 / owner direction 6: every one of the six apply scripts asks the guard LAST (once per press), starts the post-raise watch first thing when it was allowed, and says why when it refused;
      the register 244 apply is refused while a Grid charge slot runs; the R1 refusal of WS-01 has its owner text; the 1 s tick hands the guard the live table.

The decision arithmetic itself (what fits, what is a raise) is proven by registry/tests/r1_runtime_harness.cpp (test_r1_runtime.py); this suite proves the firmware calls it with the right inputs and obeys its answer.
No I/O, no hardware. Writes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _dump_sim as ds  # noqa: E402
import _gentle_sim as gs  # noqa: E402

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
D = ds.Durable
if not hasattr(ds.Entity, "current_option"):
    ds.Entity.current_option = lambda self: self.state  # a select keeps its option in .state (the Manual TOU suites do the same)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [1] Free Power START: the reduced power is the power of the whole lease
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[1] Free Power START reduces the power to the headroom")
ORIGINAL = {
    230: 120, 231: 0, 232: 0x0010,
    **dict(zip(range(256, 262), (1000, 1200, 800, 1000, 100, 3000))),
    **{a: 0 for a in range(262, 268)},
    **dict(zip(range(268, 274), (20, 20, 30, 10, 20, 50))),
    **dict(zip(range(274, 280), (0x0000, 0x0004, 0x0008, 0x0010, 0x0021, 0x0106))),
    244: 1, **{a: 0 for a in range(245, 256)},
}
BATTERY_V = 52.0
DATA_KEY = D.FREE_POWER_DATA_TAG


def fp_start(requested=3000, grant=None, reason=0):
    sim = ds.Sim(FW)
    sim.scripts = dict(sim.scripts)
    sim.scripts["restore_free_power_snapshot"] = {"then": []}
    sim.scripts["poll_inverter_configuration"] = {"then": []}
    sim.ent("free_power_write_enable").state = True
    sim.ent("configuration_online").state = True
    sim.g["ntp_synced"] = True
    sim.ent("ecco_battery_voltage").set(BATTERY_V)
    sim.ent("free_power_duration_minutes").set(60)
    sim.ent("free_power_max_power").set(requested)
    sim.bank = dict(ORIGINAL)
    sim.D.r1.fp_grant = grant
    sim.D.r1.fp_start_reason = reason
    sim.execute("start_free_power_override")
    return sim


def writes_to(sim, addr):
    return [e[2] for e in sim.modbus_log if e[0] == "write" and e[1] == addr]


def statuses(sim):
    return [str(s) for s in sim.ent("free_power_status").published]


plain = fp_start()
check("the check is asked once with the REQUESTED power and the live battery voltage (the real admission lambda)", [c for c in plain.D.r1.calls if c[0] == "r1_fp_start_check"] == [("r1_fp_start_check", 3000, 52.0)], str(plain.D.r1.calls))
check("no grant (a START that fits as asked, or a simulator without the check): the START is the old one: six powers 3000 W, register 230 = 58 A (3000 W / 52 V)",
      writes_to(plain, 256) == [[3000] * 6] and writes_to(plain, 230) == [[58]])
check("... and its status texts are byte for byte the old ones (an unreduced START says nothing about reduction)",
      "SNAPSHOT DURABLY COMMITTED - 3000W at 52.0V -> 58A grid charge target" in statuses(plain) and "ACTIVE - VERIFIED OK; 58A grid charge; automatic restore armed" in statuses(plain)
      and not any("REDUCED" in s for s in statuses(plain)))
rec = plain.nvs[DATA_KEY]
check("... the durable snapshot's intended values are the full request (58 A, 3000 W)", rec.reg230_intended == 58 and rec.reg_tou_power_intended == 3000)

red = fp_start(grant=1500)
check("a REDUCED START (the check granted 1500 W of the 3000 W asked): the six slot powers are 1500 W, register 230 is 29 A (1500 W / 52 V)", writes_to(red, 256) == [[1500] * 6] and writes_to(red, 230) == [[29]], str(red.modbus_log[:12]))
rec = red.nvs[DATA_KEY]
check("... the durable snapshot's INTENDED values are the reduced lease (29 A, 1500 W): the restore, the classifier and the evidence see the reduced lease as the lease", rec.reg230_intended == 29 and rec.reg_tou_power_intended == 1500)
check("... the globals the restore and the gates read are the reduced values", red.g["free_power_target_reg230"] == 29 and red.g["free_power_target_tou_power"] == 1500)
check("... the status says so, twice (after the commit and when the lease is verified), with both powers",
      "SNAPSHOT DURABLY COMMITTED - REDUCED to 1500W (requested 3000W) for import headroom, at 52.0V -> 29A grid charge target" in statuses(red)
      and "ACTIVE - VERIFIED OK; REDUCED to 1500W (requested 3000W) for import headroom; 29A grid charge; automatic restore armed" in statuses(red))
check("... the START still ends ACTIVE and verified (nothing else changed: the Grid bits are ticked, the targets are 100)", red.g["free_power_active_persisted"] is True and writes_to(red, 268) == [[100] * 6 + [(ORIGINAL[274 + i] & 0xFFFC) | 1 for i in range(6)]])
same = fp_start(grant=3000)
check("a grant equal to the request is not a reduction (old texts, full power)", writes_to(same, 256) == [[3000] * 6] and not any("REDUCED" in s for s in statuses(same)))
more = fp_start(grant=8000)
check("a grant above the request (the owner lowered the number after the check) never raises the power: the lower of the two is used", writes_to(more, 256) == [[3000] * 6] and writes_to(more, 230) == [[58]])
refused = fp_start(reason=98)
check("a START the check refuses (R_START_NO_HEADROOM below the floor) writes nothing and says why", not [e for e in refused.modbus_log if e[0] == "write"] and refused.g["r1_start_refusal"] == 98
      and any("REJECTED - START refused by a firmware inhibit" in s for s in statuses(refused)), str(statuses(refused)))
check("... and the request acknowledgement carries the refusal (FW-080)", [c for c in refused.D.r1.calls if c[0] == "r1_set_request_ack"] == [("r1_set_request_ack", 0, "FREE_POWER", False, 98)])
unarmed = ds.Sim(FW)
unarmed.ent("free_power_write_enable").state = False
unarmed.execute("start_free_power_override")
check("an unarmed press asks nothing (no sizing, no count)", not [c for c in unarmed.D.r1.calls if c[0] in ("r1_fp_start_check", "r1_start_check")])
check("no other START path sizes the Free Power overlay: the old sizing call is gone from the firmware", "r1_fp_start_safe_a(" not in TEXT and TEXT.count("r1_fp_start_check(") == 1)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [2] Gentle START: the native charge that already runs
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[2] Gentle START counts the native charge that already runs (HA-05, firmware half)")
E0 = 1_790_000_000


def gentle_start(batt=-8000.0, pv=None, minimum=None, reg230=185):
    s = gs.GentleSim(FW)
    s.bank.update({210: 185, 230: reg230})
    s.epoch = E0
    s.g["ntp_synced"] = True
    for n, v in dict(configuration_online=True, ecco_grid_connected=True).items():
        s.ent(n).set(v)
    s.ent("gentle_charge_write_enable").set(False)
    s.ent("ecco_inverter_warning").set(ds.CStr("00000000"))
    s.ent("ecco_inverter_fault").set(ds.CStr("0000000000000000"))
    s.ent("ecco_battery_voltage").set(52.0)
    for n in FW["number"]:
        if n.get("id") in ("gentle_charge_max_current_a", "gentle_charge_min_current_a"):
            s.ent(n["id"]).set(float(n["initial_value"]))
    if minimum is not None:
        s.ent("gentle_charge_min_current_a").set(float(minimum))
    s.ent("ecco_battery_soc").set(30.0)
    s.ent("ecco_grid_ct_power").set(2000.0)
    s.ent("ecco_battery_power").set(batt)
    if pv is not None:
        s.ent("ecco_pv_power").set(pv)
    ms = s.millis()
    s.g["dump_soc_last_update_ms"] = ms or 1
    s.g["dump_grid_last_update_ms"] = ms or 1
    s.g["dump_bp_last_ms"] = ms or 1
    window_end = E0 + 5 * 3600
    s.run_api_action("gentle_charge_set_plan", target_soc=100, aim_epoch=window_end - 3600, window_end_epoch=window_end, ceiling_a=0, floor_a=0, request_current_a=0, plan_seq=1, import_ceiling_w=0)
    s.turn_on_switch("gentle_charge_write_enable")
    s.D.r1.calls.clear()
    s.execute("gentle_charge_start")
    return s


g1 = gentle_start(pv=20.0)
c = [x for x in g1.D.r1.calls if x[0] == "r1_gentle_start_safe_a"]
check("the Gentle START is sized by r1_gentle_start_safe_a with the register 230 it just READ (185), the battery output power (-8000 W), the PV power (20 W) and the staged minimum (120 A)", c == [("r1_gentle_start_safe_a", 185, -8000.0, 20.0, 120.0)], str(g1.D.r1.calls))
g2 = gentle_start()
c = [x for x in g2.D.r1.calls if x[0] == "r1_gentle_start_safe_a"]
check("a PV reading that has no state yet is passed as NaN (the header then counts no native charge)", len(c) == 1 and c[0][3] is None, str(c))
g3 = gentle_start(minimum=60, pv=0.0)
c = [x for x in g3.D.r1.calls if x[0] == "r1_gentle_start_safe_a"]
check("the staged minimum current of the number entity is what the START passes (60 A when the owner lowered it)", len(c) == 1 and c[0][4] == 60.0, str(c))
check("the old sizing (r1_start_safe_a from zero) is gone from the Gentle START; the Dump START keeps the generic check", "r1_start_check(ecco_r1::r1_rt(), r1f, s.other_lease_or_owed, ecco_r1::r1_start_safe_a" not in TEXT
      and TEXT.count("ecco_r1::r1_start_safe_a(ecco_r1::r1_rt(), r1f)") == 1)
check("the START still ends ACTIVE and writes nothing to the inverter (a Gentle START never writes)", str(g1.ent("gentle_charge_status").state).startswith("ACTIVE") and not [e for e in g1.modbus_log if e[0] == "write"], str(g1.ent("gentle_charge_status").state))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [3] The TOU editor guard
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[3] the TOU editor guard (WS-02) in the six apply scripts and the register 244 apply")
BANK_A = {
    230: 185, 232: 1, 244: 2,
    250: 100, 251: 200, 252: 300, 253: 400, 254: 500, 255: 600,
    **{256 + i: 3000 for i in range(6)}, **{268 + i: (80 if i == 0 else 5) for i in range(6)}, **{274 + i: (1 if i == 0 else 0) for i in range(6)},
}
STAGED = {1: (100, 200, 3000, 80), 2: (200, 300, 3000, 5), 3: (300, 400, 3000, 5), 4: (400, 500, 3000, 5), 5: (500, 600, 3000, 5), 6: (600, 100, 3000, 5)}
SLOT_REGS = {n: {"start": 249 + n, "end": 250 + n if n < 6 else 250, "power": 255 + n, "soc": 267 + n, "flag": 273 + n} for n in range(1, 7)}
R1_BLOCKED_TEXT = "REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait"   # fixfw6 (FW6-05 / VF-05): changed deliberately: the FW5 sentence advised "Restore the saved profile first", which is refused (NOT_TERMINAL) in the owed-stop state (no latch); 119 characters, the editor keeps 120


def apply_sim(n, source="Grid", grid_enable=True, armed=True, mode="General", **knobs):
    sim = ds.Sim(FW)
    sim.scripts["poll_inverter_configuration"] = {"id": "poll_inverter_configuration", "then": []}
    sim.bank = dict(BANK_A)
    sim.g["manual_config_raw_cache_valid"] = True
    for r in [232, *range(250, 262), *range(268, 280)]:
        sim.g[f"manual_cfg_reg{r}_raw"] = BANK_A[r]
    sim.ent("configuration_online").set(True)
    sim.g[f"manual_slot{n}_staging_loaded"] = True
    start, end, power, soc = STAGED[n]
    sim.ent(f"manual_slot{n}_start_hhmm").set(start)
    sim.ent(f"manual_slot{n}_end_hhmm").set(end)
    sim.ent(f"manual_slot{n}_power").set(power)
    sim.ent(f"manual_slot{n}_soc").set(soc)
    sim.ent(f"manual_slot{n}_charge_source").set(ds.CStr(source))
    sim.ent(f"manual_slot{n}_mode").set(ds.CStr(mode))
    sim.ent("manual_stage_grid_charge_enabled").set(grid_enable)
    sim.ent("manual_config_write_enable").set(armed)
    for k, v in knobs.items():
        setattr(sim.D.r1, k, v)
    sim.D.r1.calls.clear()
    sim.execute(f"apply_manual_slot{n}")
    return sim


def real_writes(sim):
    return [e for e in sim.modbus_log if e[0] == "write"]


def result(sim):
    return str(sim.ent("manual_config_last_result").state)


for n in range(1, 7):
    start, end, power, soc = STAGED[n]
    s = apply_sim(n)
    calls = [c for c in s.D.r1.calls if c[0] in ("r1_editor_hold", "r1_editor_commit", "r1_editor_take_hold")]
    check(f"slot {n}: the guard is asked ONCE, with slot index {n - 1}, the staged start, end, power and target, the staged source (Grid: True), the global enable (True) and (round 4, FW4-11) the staged mode bits (General = 0x04), and the allowed press commits ONCE",
          calls == [("r1_editor_hold", n - 1, start, end, power, soc, True, True, 4), ("r1_editor_commit",)], str(calls))
    check(f"slot {n}: the allowed apply writes the slot (232, the times, the power, the target, the source word) and ends VERIFIED OK", result(s).startswith("VERIFIED OK") and len(real_writes(s)) == (6 if n == 6 else 5), result(s))
    held = apply_sim(n, editor_hold=True, editor_take=True)
    check(f"slot {n}: a refusal of the guard writes NOTHING, spends the arm and tells the owner why (the guard's own text is built from the runtime's reason)",
          not real_writes(held) and held.ent("manual_config_write_enable").state is False and not held.g["manual_write_in_progress"]
          and [c for c in held.D.r1.calls if c[0] in ("r1_editor_take_hold", "r1_editor_hold_text", "r1_editor_commit")] == [("r1_editor_take_hold",), ("r1_editor_hold_text", 0)], str(held.D.r1.calls))
    blocked = apply_sim(n, editor_blocked=True)
    check(f"slot {n}: the WS-01 refusal (latch, F4, owed stop, open record) has its OWN owner text now, the guard is never asked, nothing is written",
          result(blocked) == R1_BLOCKED_TEXT and not real_writes(blocked) and not [c for c in blocked.D.r1.calls if c[0] == "r1_editor_hold"], result(blocked))
    unarmed = apply_sim(n, armed=False)
    check(f"slot {n}: an unarmed press never reaches the guard (it is the last conjunct): nothing counted, nothing logged", not [c for c in unarmed.D.r1.calls if c[0] in ("r1_editor_hold", "r1_editor_commit")] and result(unarmed).startswith("REJECTED - arm"), result(unarmed))

check("the guard reads the staged source: 'Grid + Generator' is a Grid source, 'Generator' and 'None' are not", all(
    [c for c in apply_sim(4, source=src).D.r1.calls if c[0] == "r1_editor_hold"][0][6] is want for src, want in (("Grid", True), ("Grid + Generator", True), ("Generator", False), ("None", False))))
check("the guard reads the staged global grid charge enable", [c for c in apply_sim(4, grid_enable=False).D.r1.calls if c[0] == "r1_editor_hold"][0][7] is False)


def mode_sim(n, option):
    return [c for c in apply_sim(n, mode=option).D.r1.calls if c[0] == "r1_editor_hold"][0][8]


check("round 4 (FW4-11): the guard reads the staged MODE of every slot: General 0x04, Backup 0x08, Charge 0x10, anything else 0", all(
    mode_sim(n, opt) == bits for n in range(1, 7) for opt, bits in (("General", 4), ("Backup", 8), ("Charge", 16), ("None", 0), ("", 0))))

# the register 244 apply: not while a Grid charge slot runs or starts within 5 minutes
a244 = ds.Sim(FW)
a244.bank = dict(BANK_A)
a244.ent("configuration_online").set(True)
a244.g["reg244_staging_loaded"] = True
a244.ent("manual_reg244_staged_target").set(ds.CStr("Zero Export"))
a244.ent("manual_config_write_enable").set(True)
a244.D.r1.grid_live = True
a244.execute("apply_reg244_settings")
check("the register 244 apply is refused while a Grid charge slot is live, writes nothing and says why", not real_writes(a244) and str(a244.ent("reg244_last_result").state) == "REJECTED - a Grid charge slot runs now or starts within 5 minutes: register 244 is not changed while it can charge; try again when it has ended; nothing written", str(a244.ent("reg244_last_result").state))
a244b = ds.Sim(FW)
a244b.bank = dict(BANK_A)
a244b.ent("configuration_online").set(True)
a244b.g["reg244_staging_loaded"] = True
a244b.ent("manual_reg244_staged_target").set(ds.CStr("Zero Export"))
a244b.ent("manual_config_write_enable").set(True)
a244b.D.r1.editor_blocked = True
a244b.execute("apply_reg244_settings")
check("the register 244 apply under the R1 latch (WS-01) has its own owner text too", str(a244b.ent("reg244_last_result").state) == R1_BLOCKED_TEXT and not real_writes(a244b), str(a244b.ent("reg244_last_result").state))
a244c = ds.Sim(FW)
a244c.bank = dict(BANK_A)
a244c.ent("configuration_online").set(True)
a244c.g["reg244_staging_loaded"] = True
a244c.ent("manual_reg244_staged_target").set(ds.CStr("Zero Export"))
a244c.ent("manual_config_write_enable").set(True)
a244c.execute("apply_reg244_settings")
check("... and with no Grid slot live and no latch the 244 apply goes on (the guard is the only new term)", len([e for e in a244c.modbus_log if e[0] == "read"]) >= 1 and not a244c.g["reg244_write_failed"] or a244c.g["reg244_snapshot_valid"], str(a244c.modbus_log[:4]))

# the restore of the original value stays allowed (a return to the owner's own state)
rst = TEXT[TEXT.index("  - id: restore_reg244_snapshot\n"):TEXT.index("  - id: start_dump_to_grid_override\n")]
check("restore_reg244_snapshot does NOT name the Grid-charge guard (a restore returns to the owner's original value and stays allowed)", "r1_grid_charge_live" not in rst)

# the 1 s tick hands the guard the live table of the same poll cache
tick_iv = [i for i in FW["interval"] if "r1_pump" in str(i)][0]
tick_lam = [a for a in tick_iv["then"] if "lambda" in a][0]["lambda"]
check("the 1 s tick fills the six slot powers, register 232 and register 230 from the poll cache (the table the guard compares the staged values with), before the slot facts are derived",
      "f.slot_power[i] = lv.power[i];" in tick_lam and "f.reg232 = lv.r232;" in tick_lam and "f.reg230 = lv.r230;" in tick_lam
      and tick_lam.index("f.slot_power[i] = lv.power[i];") < tick_lam.index("f.reg232 = lv.r232;") < tick_lam.index("ecco_r1::r1_slot_facts_apply(f);"))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [4] F-16: R2 terminate-in-place retires an open register 244 proof transaction; WS-10: the plan hand-over under the latch
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[4] F-16 (register 244 obligation retired by R2) and WS-10 (plan hand-over refused under the latch)")
pump = next(s for s in FW["script"] if s["id"] == "r1_pump")
term = next(a["if"]["then"][0]["lambda"] for a in pump["then"] if "if" in a and "IO_TERMINATE" in str(a["if"]["condition"]))
M_REQ, M_CLR = D.MARKER_RESTORE_REQUIRED, D.MARKER_CLEAR
R244_VALID = D.REG244_VALID_TAG


def terminate(**g):
    sim = gs.GentleSim(FW)
    for k, v in g.items():
        sim.set_global(k, v)
    sim.ent("manual_config_write_enable").state = True
    sim.D.r1.calls.clear()
    sim.run_lambda(term)
    return sim, [c for c in sim.D.r1.calls if c[0] == "r1_terminated"]


s244, calls = terminate(reg244_snapshot_valid=True, reg244_marker_state=M_REQ, reg244_last_applied_valid=True)
check("R2 terminate-in-place with an open register 244 obligation: the marker is committed CLEAR first, then the flags follow, the arm is off and the runtime is told 'changed'",
      calls == [("r1_terminated", True)] and any(k == R244_VALID and getattr(r, "state", None) == M_CLR for k, r in s244.nvs_commits) and s244.g["reg244_marker_state"] == M_CLR
      and s244.g["reg244_snapshot_valid"] is False and s244.g["reg244_last_applied_valid"] is False and s244.ent("manual_config_write_enable").state is False, str(calls))
check("... nothing is written to the inverter by it and the status says the obligation was closed in place", not [e for e in s244.modbus_log if e[0] == "write"] and "ENDED IN PLACE by the recovery manager - the register 244 proof transaction is closed" in str(s244.ent("reg244_last_result").state))
sfail, calls = terminate(reg244_snapshot_valid=True, reg244_marker_state=M_REQ, reg244_last_applied_valid=True)
sfail2 = gs.GentleSim(FW)
for k, v in dict(reg244_snapshot_valid=True, reg244_marker_state=M_REQ, reg244_last_applied_valid=True).items():
    sfail2.set_global(k, v)
sfail2.nvs_fail_tags = {R244_VALID}
sfail2.D.r1.calls.clear()
sfail2.run_lambda(term)
check("a durable clear that FAILS is never reported as retired: the obligation stands, the runtime is not told, the lambda declines (it is asked again)",
      not [c for c in sfail2.D.r1.calls if c[0] == "r1_terminated"] and sfail2.g["reg244_snapshot_valid"] is True and sfail2.g["reg244_marker_state"] == M_REQ)
sbusy, calls = terminate(reg244_snapshot_valid=True, reg244_marker_state=M_REQ, reg244_apply_in_progress=True)
check("a register 244 transaction that is on the bus is not interrupted: the branch declines before it commits anything", not calls and sbusy.g["reg244_snapshot_valid"] is True and not sbusy.nvs_commits)
scor, calls = terminate(reg244_snapshot_valid=True, reg244_marker_state=M_REQ, reg244_recovery_metadata_corrupt=True)
check("an obligation whose record could not be trusted at boot (metadata corrupt) is left to the owner's recovery, never retired here", calls == [("r1_terminated", False)] and scor.g["reg244_snapshot_valid"] is True)
sno, calls = terminate()
check("with no obligation open nothing is committed and the runtime is told 'nothing changed'", calls == [("r1_terminated", False)] and not sno.nvs_commits)
sfp, calls = terminate(reg244_snapshot_valid=True, reg244_marker_state=M_REQ, free_power_snapshot_valid=True, free_power_marker_state=M_REQ)
check("a Free Power lease and a register 244 obligation open together are BOTH retired in one terminate", calls == [("r1_terminated", True)] and sfp.g["reg244_snapshot_valid"] is False and sfp.g["free_power_snapshot_valid"] is False)


def plan_sim(latch):
    s = gs.GentleSim(FW)
    s.epoch = E0
    s.g["ntp_synced"] = True
    s.D.r1.latch = latch
    s.D.r1.calls.clear()
    window_end = E0 + 5 * 3600
    s.run_api_action("gentle_charge_set_plan", target_soc=100, aim_epoch=window_end - 3600, window_end_epoch=window_end, ceiling_a=0, floor_a=0, request_current_a=0, plan_seq=1, import_ceiling_w=0)
    return s


p0 = plan_sim(False)
check("WS-10: with no latch the plan hand-over is accepted as before (the ack is ACCEPTED, the plan is stored)", p0.g["gentle_plan_have"] is True and [c for c in p0.D.r1.calls if c[0] == "r1_set_request_ack"] == [("r1_set_request_ack", 1, "GENTLE_PLAN", True, 0)], str(p0.D.r1.calls))
p1 = plan_sim(True)
check("WS-10 (FW-021): under the recovery latch the plan hand-over is REFUSED with R_F4_LATCHED (91): the ack says so and the plan is NOT stored",
      p1.g["gentle_plan_have"] is False and [c for c in p1.D.r1.calls if c[0] == "r1_set_request_ack"] == [("r1_set_request_ack", 1, "GENTLE_PLAN", False, 91)], str(p1.D.r1.calls))
check("... and the note names the latch in words (the reason text of the Gentle core knows no R1 code)", "plan refused (R_F4_LATCHED): the recovery latch is set" in str(p1.ent("gentle_charge_last_reason_text").state), str(p1.ent("gentle_charge_last_reason_text").state))

# WS-11 / WS-09: wording only; pinned so a later edit cannot bring the old claims back
check("WS-11: the start inhibit action is described as restrictive OR CLEARING (any caller may clear one, it can never start or raise anything)", "RESTRICTIVE OR CLEARING (WS-11)" in TEXT and "RESTRICTIVE ONLY. kind SKIP_TONIGHT" not in TEXT)
check("WS-09: no comment says the owner's END is 'never gated' any more (the raise of register 230 passes the safe-release gate T_cur)", all(old not in TEXT for old in ("END stays ungated", "immediate and never gated", "the owner's END is\n          // never gated", "into the owner's: never gated")) and TEXT.count("WS-09") == 4)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [5] the closed list of routes that can start or raise grid charging (owner direction 6): a NEW writer of a Grid-charge register must be reviewed before this suite passes again
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[5] the route inventory")
sys.path.insert(0, str(ROOT / "tools"))
from analyze_write_surface import DEFAULT_FIRMWARE, analyze  # noqa: E402

res = analyze(DEFAULT_FIRMWARE)
spaths = {pp.name: pp for pp in res["paths"] if pp.kind == "script"}
GRID_REGS = {230, 232} | set(range(274, 280))
writers = sorted(name for name, pp in spaths.items() if set(pp.written_addresses) & GRID_REGS)
KNOWN = sorted([f"apply_manual_slot{n}" for n in range(1, 7)] + ["start_free_power_override", "restore_free_power_snapshot_dispatch", "free_power_recovery_force_restore_dispatch",
                                                             "gentle_charge_apply", "gentle_charge_restore", "gentle_charge_stop_source", "r1_pump"])
check("the writers of register 230, 232 and 274..279 are exactly the thirteen reviewed scripts (a new one fails here until its guard is reviewed; round 4 fixed the count in this text: it said fourteen and listed thirteen)", writers == KNOWN and len(KNOWN) == 13, str(sorted(set(writers) ^ set(KNOWN))))
# round 4 (FW4-14, review VB-10 / VA-spec F9): the editor guard itself treats start times, powers and targets as raises, so the inventory covers registers 244 and 250..279 too (the Dump scripts write 256..261);
# every extra writer is on a REVIEWED allow-list with the reason it is not a route to grid charging
WIDE_REGS = {230, 232, 244} | set(range(250, 280))
wide_writers = sorted(name for name, pp in spaths.items() if set(pp.written_addresses) & WIDE_REGS)
EXTRA_REVIEWED = {
    "apply_reg244_settings": "register 244 (export mode) only: refused while a Grid charge slot runs or starts within 5 minutes and under the R1 latch (WS-01, WS-02)",
    "restore_reg244_snapshot": "returns register 244 to the owner's original value; never a Grid charge register",
    "dump_lockout_containment": "register 244 only (the containment of a failed Dump restore: a restrictive write toward zero export)",
    "start_dump_to_grid_override": "writes the slot POWERS as export ceilings and register 244; it refuses a window that overlaps any charge slot (+5 minutes), writes no Grid bit and no register 230 or 232",
    "dump_controller_tick": "adjusts the slot powers (export ceilings) inside an open Dump lease whose window overlaps no charge slot; a Grid slot that becomes live during the lease is an OPEN residual (NEEDS COORDINATOR in FIXES_fw4)",
    "restore_dump_to_grid_snapshot": "restores the saved slot powers and register 244 through the safe-release gate (r1_legacy_restore_gate) before the first write",
}
check("round 4 (FW4-14): the writers of registers 230, 232, 244 and 250..279 are exactly the thirteen reviewed Grid-charge writers plus the six reviewed Dump and register 244 writers (a new one fails here until it is reviewed)",
      wide_writers == sorted(KNOWN + list(EXTRA_REVIEWED)) and len(wide_writers) == 19, str(sorted(set(wide_writers) ^ set(KNOWN + list(EXTRA_REVIEWED)))))
check("round 4 (FW4-14): every extra writer is a Dump or a register 244 script and writes no Grid bit (274..279) and no register 230 or 232", all(
    not (set(spaths[n].written_addresses) & ({230, 232} | set(range(274, 280)))) for n in EXTRA_REVIEWED))
blocks = {s["id"]: json_text for s in FW["script"] for json_text in [__import__("json").dumps(s)]}
GUARD = {
    **{f"apply_manual_slot{n}": "r1_editor_hold" for n in range(1, 7)},
    "start_free_power_override": "r1_fp_start_check",
    "restore_free_power_snapshot": "r1_legacy_restore_gate",            # the wrapper of restore_free_power_snapshot_dispatch
    "free_power_recovery_force_restore": "r1_legacy_restore_gate",      # the wrapper of free_power_recovery_force_restore_dispatch
    "gentle_charge_apply": "r1_legacy_raise_230",
    "gentle_charge_restore": "r1_legacy_raise_230",
}
check("every raising route names its guard: the editor (r1_editor_hold), the Free Power START (r1_fp_start_check), the legacy restores (r1_legacy_restore_gate, in the wrapper that is the only caller of the dispatch script), the Gentle raises (r1_legacy_raise_230)",
      all(g in blocks[n] for n, g in GUARD.items()), str([n for n, g in GUARD.items() if g not in blocks[n]]))
check("each restore dispatch script is executed from exactly one place, its guarded wrapper", all(sum(1 for n, b in blocks.items() if f'"id": "{d}"' in b and n != d) == 1 and f'"id": "{d}"' in blocks[w]
      for d, w in (("restore_free_power_snapshot_dispatch", "restore_free_power_snapshot"), ("free_power_recovery_force_restore_dispatch", "free_power_recovery_force_restore"))))
check("the Gentle stop writer's re-tick branch is dead by construction (the stop is handed to the recovery manager, nothing re-ticks), and the pump's raises are decided inside the runtime (the gate T_cur)",
      "if (false && route == ecco_gentle::SB_RETICK" in blocks["gentle_charge_stop_source"] and "r1_next_io" in blocks["r1_pump"])
api_names = sorted(a["action"] for a in FW["api"]["actions"])
check("the API actions are exactly the seven reviewed ones (none of them writes a register except through the recovery manager, a restore gate or the sizing above)",
      api_names == sorted(["free_power_recovery_execute", "ha_supervision_heartbeat", "fallback_profile_execute", "gentle_charge_set_plan", "stop_grid_charging", "recovery_execute", "set_start_inhibit"]), str(api_names))
check("the Dump START writes no Grid bit and no register 230 or 232 (it exports; it refuses a window that overlaps any charge slot)", not (set(spaths["start_dump_to_grid_override"].written_addresses) & GRID_REGS))

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    sys.exit(1)
print("PASS: the three behaviour changes of fixfw2 are wired as described")
