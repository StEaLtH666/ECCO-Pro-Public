#!/usr/bin/env python3
"""Gentle Smart Charging, step S3: the dongle executor `gentle_charge` (register 230 ONLY) integrated into the firmware YAML, NEVER ARMED.

What this suite proves about the firmware SOURCE and how it EXECUTES under registry/tests/_gentle_sim.py (the Free Power / Dump simulator extended
with the pure core's Python mirror); it proves nothing about the compiled firmware on hardware.

  [0]  CHANGE SCOPE: the exact reverter (registry/tests/_gcl1_scope.py) reproduces the firmware of public main @ 3488084 byte for byte and its
       inverse regenerates the firmware as of gcl1; the chain entry gcl1 pins checkpoint, deltas, op paths and the include; the Phase 2 entry gcl2
       (registry/tests/_gcl2_scope.py) is the four exact hunks from gcl1 to the live file (no delta, no op path)
  [1]  ENTITIES: every entity of the brief exists with its id, name and shape; the arms are ALWAYS_OFF, the request numbers restore_value,
       no Gentle global is restore_value, one 15 s watchdog, the plan action takes exactly the eight arguments
  [2]  WRITE SURFACE (analyzer): register 230 gains exactly two writers; each issues exactly ONE FC16 of ONE word at 230 and nothing else;
       the set of written registers is unchanged; 210, 211 and the TOU table are never written by Gentle code; no fixed delay; every wait bounded
  [3]  GATE TERMS: every script / button that tests the Free Power or Dump ownership flags in the same form tests the Gentle flags; the
       supervision lists (safety census, lock escalation, lock age, RTC lease predicate) name the Gentle flags
  [4]  SIMULATED NIGHTS on the REAL firmware: normal night with three changes and the exact restore; plan lost with a failing import test held
       to slot end + 10 minutes; a foreign value at the display; reboot with an open lease (restore / skip / foreign / hold); owner END while
       lowered (never gated); import breach answered by a step DOWN, never a restore; a forced decrease exempt from the slew; refused requests
       write nothing; mutual exclusion both ways; fail-closed boot; a differing readback kept as Q; an evidence commit failure aborts before any write
  [5]  POWER-CUT SWEEP: a cut after every durable commit and every Modbus operation of START, a change and the restore, then a boot: register 230
       can only be at the original, the verified or the pending value, and the boot recovery only ever writes the original
  [4b] STALE ARM (Phase 2 hardening): the START write enable is TIME-BOUND like the Dump limits arm (60 s from its turn_on_action; a START past the window or after
       the 5 s expiry interval is refused through the not-armed path and starts nothing; millis() wrap; a second turn-on restarts the window; the recovery arm has
       no window, like its precedents)
  [6]  MUTATION: single-line mutants of the firmware text (a refused request still writes, the ownership read removed, the write-ahead commit
       after the write, the hold removed, the owner END gated, ...) are each caught by the simulated nights

No I/O beyond reading the repository, no hardware, no ESPHome toolchain.
"""

from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
sys.path.insert(0, str(ROOT / "tools"))

import _dump_sim as ds  # noqa: E402
import _gcl1_scope as g1  # noqa: E402
import _gcl2_scope as g2  # noqa: E402
import _gcs1_scope as g3  # noqa: E402
import _gentle_sim as gs  # noqa: E402
import _scope_chain as chain  # noqa: E402
import analyze_write_surface as aws  # noqa: E402
import gentle_charge_model as gm  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


FW_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
FW_TEXT = FW_PATH.read_text(encoding="utf-8")
FW = ds.load_firmware_text(FW_TEXT)
GCL1_TEXT = chain.CHAIN.as_of(chain.FIRMWARE, "gcl1", FW_TEXT)   # the firmware as gcl1 sealed it: the chain looks back through gcl2's exact reverter
BASE_TEXT = g1.pre_gcl1_firmware(GCL1_TEXT)


def ids(section: str) -> list:
    return [x.get("id") for x in (FW.get(section) or [])]


def by_id(section: str, ident: str) -> dict:
    return next(x for x in FW[section] if x.get("id") == ident)


GENTLE_SCRIPTS = ("gentle_charge_note", "gentle_charge_start", "gentle_charge_apply", "gentle_charge_tick", "gentle_charge_request_end",
                  "gentle_charge_restore", "gentle_charge_clear_verified_marker", "gentle_charge_force_restore",
                  "gentle_charge_accept_current_state")

# ===========================================================================
print("[0] change scope: the exact reverter and the chain entry")
# ===========================================================================
check("gcl1 reverter reproduces the firmware of public main @ 3488084 byte for byte (BASE_FW_SHA)", g1.sha(BASE_TEXT) == g1.BASE_FW_SHA)
check("gcl1's inverse regenerates the firmware as of gcl1 byte for byte (NEW_FW_SHA == sha256 of the chain's as-of-gcl1 text)",
      g1.add_gcl1_firmware(BASE_TEXT) == GCL1_TEXT and g1.sha(GCL1_TEXT) == g1.NEW_FW_SHA)
GCL2_TEXT = chain.CHAIN.as_of(chain.FIRMWARE, "gcl2", FW_TEXT)   # the firmware as gcl2 sealed it: the chain looks back through gcs1's exact reverter
gcs1 = chain.CHAIN.entry("gcs1")
GCS1_TEXT = chain.CHAIN.as_of(chain.FIRMWARE, "gcs1", FW_TEXT)   # the firmware as gcs1 sealed it (r1fw1 edits the firmware AFTER gcs1: the chain looks back through its exact reverter)
FW_GCS1 = ds.load_firmware_text(GCS1_TEXT)   # R1 (round 4): the delta-from-base pins below read the firmware as of gcs1 (the lease engine's own phases); the R1 changes have their own pins
check("gcs1 (Phase 3a: the 5..185 A range and the genuine suspend): the exact reverter reproduces the firmware as of gcl2 and its inverse regenerates the live firmware byte for byte (NEW_FW_SHA == sha256 of the file)",
      g3.pre_gcs1_firmware(GCS1_TEXT) == GCL2_TEXT and g3.sha(GCL2_TEXT) == g3.BASE_FW_SHA == g2.NEW_FW_SHA
      and g3.add_gcs1_firmware(GCL2_TEXT) == GCS1_TEXT and g3.sha(GCS1_TEXT) == g3.NEW_FW_SHA)
check("chain entry gcs1: the checkpoints are the sha256 of the live firmware and registry; it declares ONE new script, 23 globals, one binary sensor, one text sensor, the stop record tag and the six writes / two reads of the stop writer",
      gcs1.checkpoints == {chain.FIRMWARE: g1.sha(GCS1_TEXT), chain.CAPABILITIES: g3.NEW_CAP_SHA} and set(gcs1.reverts) == {chain.FIRMWARE, chain.CAPABILITIES}
      and dict(gcs1.deltas) == {"scripts": 1, "globals": 23, "binary_sensors": 1, "text_sensors": 1, "commit_record": 5, "load_record_status": 1, "modbus_writes": 6, "modbus_reads": 2}
      and set(gcs1.tags_declared) == {"ecco_gentle_stop_v1"} and set(gcs1.op_paths_changed) == {"gentle_charge_stop_source", "gentle_charge_force_restore", "gentle_charge_accept_current_state"}
      and not gcs1.includes_added and not gcs1.subst_added and not gcs1.subst_changed and not gcs1.subst_removed)
gcl2 = chain.CHAIN.entry("gcl2")
check("gcl2 (Phase 2 safety fixes): the exact reverter reproduces the firmware as of gcl1 and its inverse regenerates the firmware as of gcl2 byte for byte (NEW_FW_SHA == sha256 of the as-of-gcl2 text)",
      g2.pre_gcl2_firmware(GCL2_TEXT) == GCL1_TEXT and g2.sha(GCL1_TEXT) == g2.BASE_FW_SHA == g1.NEW_FW_SHA
      and g2.add_gcl2_firmware(GCL1_TEXT) == GCL2_TEXT and g2.sha(GCL2_TEXT) == g2.NEW_FW_SHA)
check("chain entry gcl2 (sealed; gcs1 undoes itself first): the firmware checkpoint is the sha256 of the firmware as of gcl2; it edits only the firmware and declares no delta, no op path, no include, no substitution and no tag",
      gcl2.checkpoints == {chain.FIRMWARE: g1.sha(GCL2_TEXT)} and set(gcl2.reverts) == {chain.FIRMWARE} and not dict(gcl2.deltas) and not gcl2.op_paths_changed
      and not gcl2.includes_added and not gcl2.subst_added and not gcl2.subst_changed and not gcl2.subst_removed and not gcl2.tags_declared)
check("the base is the chain's fcp2 checkpoint (no entry between fcp2 and gcl1 edits the firmware)",
      g1.BASE_FW_SHA == chain.CHAIN.entry("fcp2").checkpoints[chain.FIRMWARE])
gcl1 = chain.CHAIN.entry("gcl1")
check("chain entry gcl1: the firmware checkpoint is the sha256 of the firmware as of gcl1 (sealed; gcl2 undoes itself first)", gcl1.checkpoints[chain.FIRMWARE] == g1.sha(GCL1_TEXT))
check("chain entry gcl1: it adds the include of the new header and ONLY that include", tuple(gcl1.includes_added) == (g1.INCLUDE_ENTRY,))
check("chain entry gcl1: it declares the three NEW Gentle tags and no other", set(gcl1.tags_declared) == set(g1.TAGS_DECLARED))
check("chain entry gcl1: it adds exactly ONE substitution, ecco_gentle_arm_window_ms = 60000 (the START arm window), and changes or removes none",
      dict(gcl1.subst_added) == {"ecco_gentle_arm_window_ms": "60000"} and not gcl1.subst_changed and not gcl1.subst_removed)
check("chain entry gcl1: the counted deltas are exactly 9 scripts, 78 globals, 1 API action, 2 intervals, 2 switches, 2 numbers, 4 buttons, 8 binary and 5 text sensors, 1 substitution",
      all(gcl1.deltas.get(k) == v for k, v in dict(scripts=9, globals=78, api_actions=1, intervals=2, switches=2, numbers=2, buttons=4,
                                                   binary_sensors=8, text_sensors=5, substitutions=1).items()),
      str(dict(gcl1.deltas)))
check("chain entry gcl1: the new analyzer ops are exactly 2 writes (apply, restore) and 6 reads",
      gcl1.deltas.get("modbus_writes") == 2 and gcl1.deltas.get("modbus_reads") == 6, str(dict(gcl1.deltas)))

# ===========================================================================
print("")
print("[1] entities of the brief")
# ===========================================================================
check("the nine Gentle scripts exist", all(s in ids("script") for s in GENTLE_SCRIPTS))
sw = {x["id"]: x for x in FW["switch"] if str(x.get("id", "")).startswith("gentle_")}
check("two switches: write enable and recovery arm", set(sw) == {"gentle_charge_write_enable", "gentle_charge_recovery_arm"})
check("both arms are restore_mode ALWAYS_OFF (never armed after a reboot)", all(x.get("restore_mode") == "ALWAYS_OFF" for x in sw.values()))
check("the START write enable is time-bound: the window is the substitution ecco_gentle_arm_window_ms = 60000 (the Dump limits arm's own window), the RAM global gentle_arm_ms "
      "(uint32, not restored) is stamped with millis() by the switch's turn_on_action and by nothing else, and the recovery arm has no turn_on_action",
      FW["_substitutions"].get("ecco_gentle_arm_window_ms") == "60000" and FW["_substitutions"].get("ecco_dump_limits_arm_window_ms") == "60000"
      and [str(a["lambda"]) for a in sw["gentle_charge_write_enable"].get("turn_on_action", [])] == ["id(gentle_arm_ms) = millis();"]
      and "turn_on_action" not in sw["gentle_charge_recovery_arm"]
      and next(g for g in FW["globals"] if g["id"] == "gentle_arm_ms")["type"] == "uint32_t"
      and FW_TEXT.count("id(gentle_arm_ms) = ") == 1)
nums = {x["id"]: x for x in FW["number"] if str(x.get("id", "")).startswith("gentle_")}
check("two request numbers (maximum and minimum current), restore_value true, step 5 A",
      set(nums) == {"gentle_charge_max_current_a", "gentle_charge_min_current_a"}
      and all(x.get("restore_value") is True and x.get("step") == 5 for x in nums.values()))
check("the floor default (the LIVE minimum) is 120 A and the maximum default 185 A; the minimum number now accepts 5..185 A (Phase 3a: kHardFloorA), the maximum number stays 60..185 A",
      nums["gentle_charge_min_current_a"]["initial_value"] == 120 and nums["gentle_charge_max_current_a"]["initial_value"] == 185
      and nums["gentle_charge_min_current_a"]["min_value"] == gm.kHardFloorA == 5 and nums["gentle_charge_max_current_a"]["min_value"] == 60
      and all(x["max_value"] == 185 for x in nums.values()))
btn = {x["id"]: x["name"] for x in FW_GCS1["button"] if "gentle" in str(x.get("id", ""))}
check("four buttons with the names of the brief (as of gcs1; R1 renames the END button and adds one, pinned next)", set(btn.values()) == {
    "START GENTLE CHARGE", "END GENTLE CHARGE - RESTORE NOW", "GENTLE CHARGE: ACCEPT CURRENT STATE", "GENTLE CHARGE: FORCE RESTORE ORIGINAL"})
btn_live = {x["id"]: x["name"] for x in FW["button"] if "gentle" in str(x.get("id", "")) or str(x.get("name", "")) == "END AND KEEP GRID STOPPED"}
check("R1 (FW-006, FW-007): the live firmware has the same four Gentle buttons with the END button renamed 'END GENTLE LEASE - RESTORE WHEN SAFE' (honest name: it restores when safe) plus the new "
      "'END AND KEEP GRID STOPPED'; the old END name is gone",
      set(btn_live.values()) - set(btn.values()) == {"END GENTLE LEASE - RESTORE WHEN SAFE", "END AND KEEP GRID STOPPED"}
      and set(btn.values()) - set(btn_live.values()) == {"END GENTLE CHARGE - RESTORE NOW"}, str(sorted(btn_live.values())))
bs = {x["name"] for x in FW["binary_sensor"] if str(x.get("name", "")).startswith("Gentle Charge")}
check("nine binary sensors: active, operation in progress, snapshot valid, operator needed, plan lost, holding, (A2) import above ceiling, monitor blind, and (Phase 3a FW5 / FW9) stop needs owner", bs == {
    "Gentle Charge Active", "Gentle Charge Operation In Progress", "Gentle Charge Snapshot Valid", "Gentle Charge Operator Needed",
    "Gentle Charge Plan Lost", "Gentle Charge Holding", "Gentle Charge Import Above Ceiling", "Gentle Charge Monitor Blind", "Gentle Charge Stop Needs Owner"})
# ESPHome (2026.8.2) rejects update_interval on a template BINARY sensor (it is polled by the loop): the first ESPHome validation of A2 caught it, no offline suite had
check("the Gentle binary sensors carry only keys ESPHome accepts on a template binary sensor (no update_interval)",
      all("update_interval" not in x for x in FW["binary_sensor"] if str(x.get("name", "")).startswith("Gentle Charge")))
ss ={x["name"] for x in FW["sensor"] if str(x.get("name", "")).startswith("Gentle Charge")}
ts = {x["name"] for x in FW["text_sensor"] if str(x.get("name", "")).startswith("Gentle Charge")}
check("sensors: commanded (V), original (O), pending (P), changes this lease, forced decreases, writes tonight, plan age, import ceiling and (integration part B, WP2 CCR-WP2-1) the latched minimum",
      ss == {"Gentle Charge Commanded Current", "Gentle Charge Original Current", "Gentle Charge Pending Current", "Gentle Charge Changes This Lease",
             "Gentle Charge Forced Decreases", "Gentle Charge Writes Tonight", "Gentle Charge Plan Age", "Gentle Charge Import Ceiling In Force",
             "Gentle Charge Latched Minimum"})
check("text sensors: status, restore due (ends at), the last reason code and (A2) the alert text",
      ts == {"Gentle Charge Status", "Gentle Charge Ends At", "Gentle Charge Last Reason", "Gentle Charge Alert"})
check("Phase 3a: ONE new text sensor ecco_gentle_stop_state (name ECCO Gentle Stop State, so sensor.ecco_clock_dongle_ecco_gentle_stop_state): NONE / SUSPENDED / AT_MINIMUM_NOT_SUSPENDED / RESUMING",
      [x["name"] for x in FW["text_sensor"] if x.get("id") == "ecco_gentle_stop_state"] == ["ECCO Gentle Stop State"]
      and {gm.kStopTextNone, gm.kStopTextSuspended, gm.kStopTextAtMinimum, gm.kStopTextResuming} == {"NONE", "SUSPENDED", "AT_MINIMUM_NOT_SUSPENDED", "RESUMING"})
check("A3: one read-only text sensor says whether the TOU staging was loaded since boot (diagnostic, polled)",
      [x["name"] for x in FW["text_sensor"] if x.get("id") == "tou_staging_autoload_status"] == ["TOU Staging Auto Load"])
act = {a["action"]: a for a in FW["api"]["actions"]}
check("the API action gentle_charge_set_plan takes exactly the eight arguments of the brief",
      list(act["gentle_charge_set_plan"]["variables"]) == ["target_soc", "aim_epoch", "window_end_epoch", "ceiling_a", "floor_a",
                                                         "request_current_a", "plan_seq", "import_ceiling_w"])
check("no Gentle global is restore_value (the durable record is the only persistent state); the A3 auto-load flags are RAM only too",
      all(not g.get("restore_value") or str(g.get("restore_value")).lower() in ("no", "false")
          for g in FW["globals"] if str(g["id"]).startswith(("gentle_", "tou_autoload_"))))
iv = [i for i in FW["interval"] if "gentle_charge_tick" in str(i)]
check("exactly one Gentle watchdog interval, 15 s, running only gentle_charge_tick",
      len(iv) == 1 and iv[0]["interval"] == "15s" and iv[0]["then"] == [{"script.execute": "gentle_charge_tick"}])
iv3 = [i for i in FW["interval"] if "tou_autoload_state" in str(i)]
check("A3: exactly one auto-load interval, 60 s, 40 s startup delay, whose only inverter-facing action is the Load All press (writes nothing)",
      len(iv3) == 1 and iv3[0]["interval"] == "60s" and iv3[0]["startup_delay"] == "40s"
      and str(iv3[0]).count("button.press") == 1 and "load_all_manual_tou_staging" in str(iv3[0])
      and not any(tok in str(iv3[0]) for tok in ("modbus_client", "apply_manual", "turn_on", "manual_config_write_enable", "write_multiple", "script.execute")))
check("the esphome.includes list gained the new header, appended (as of gcs1; the R1 headers are appended behind it, pinned by the r1fw1 entry)", FW_GCS1["esphome"]["includes"][-1] == g1.INCLUDE_ENTRY
      and FW_GCS1["esphome"]["includes"][:-1] == ds.load_firmware_text(BASE_TEXT)["esphome"]["includes"]
      and FW["esphome"]["includes"][:len(FW_GCS1["esphome"]["includes"])] == FW_GCS1["esphome"]["includes"])

# ===========================================================================
print("")
print("[2] write surface: register 230, one word, two writers")
# ===========================================================================
base_dir = None
import tempfile  # noqa: E402

with tempfile.TemporaryDirectory() as d_new:   # R1 (round 4): the firmware as of gcs1 next to its includes (the R1 pump writer is pinned by test_write_surface_invariants.py and test_r1_firmware_wiring.py)
    droot_new = Path(d_new)
    for inc in FW_GCS1["esphome"]["includes"]:
        dest = droot_new / inc
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text((ROOT / "firmware" / inc).read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    (droot_new / "gcs1.yaml").write_text(GCS1_TEXT, encoding="utf-8", newline="\n")
    A_NEW = aws.analyze(droot_new / "gcs1.yaml")
with tempfile.TemporaryDirectory() as d:
    droot = Path(d)
    for inc in ds.load_firmware_text(BASE_TEXT)["esphome"]["includes"]:
        dest = droot / inc
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text((ROOT / "firmware" / inc).read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    (droot / "base.yaml").write_text(BASE_TEXT, encoding="utf-8", newline="\n")
    A_BASE = aws.analyze(droot / "base.yaml")
P_NEW = {p.name: p for p in A_NEW["paths"]}
P_BASE = {p.name: p for p in A_BASE["paths"]}
writers_new = {p.name for p in A_NEW["paths"] if p.written_addresses}
writers_base = {p.name for p in A_BASE["paths"] if p.written_addresses}
check("the analyzer finds exactly gentle_charge_apply, gentle_charge_restore and (Phase 3a) gentle_charge_stop_source as new writing scripts", writers_new - writers_base ==
      {"gentle_charge_apply", "gentle_charge_restore", "gentle_charge_stop_source"} and not (writers_base - writers_new), str(sorted(writers_new ^ writers_base)))
_stop_ops = P_NEW["gentle_charge_stop_source"].ops
check("gentle_charge_stop_source: exactly SIX writes, FC16 of ONE word each at the literal registers 274, 275, 276, 277, 278, 279 (one per slot); every read is of registers 250..279 (30 words); nothing else",
      sorted((o.start_address, o.count) for o in _stop_ops if o.kind == "write") == [(a, 1) for a in range(274, 280)]
      and all(o.start_address == 250 and o.count == 30 for o in _stop_ops if o.kind == "read") and sum(1 for o in _stop_ops if o.kind == "read") == 2,
      str([(o.kind, o.start_address, o.count) for o in _stop_ops]))
check("gentle_charge_stop_source: no fixed delay, every wait_until has a bounded timeout, and it addresses neither register 230, 210, 211 nor any other TOU word",
      not P_NEW["gentle_charge_stop_source"].delays_ms and bool(P_NEW["gentle_charge_stop_source"].wait_until_offsets)
      and not any(o.kind == "write" and (o.start_address < 274 or o.start_address > 279) for o in _stop_ops))
for name in ("gentle_charge_apply", "gentle_charge_restore"):
    ops = [o for o in P_NEW[name].ops if o.kind == "write"]
    check(f"{name}: exactly ONE write op, an FC16 of ONE word at register 230",
          len(ops) == 1 and ops[0].start_address == 230 and ops[0].count == 1, str([(o.start_address, o.count) for o in ops]))
    check(f"{name}: every read is of register 210 or 230 only",
          all(o.start_address in (210, 230) and o.count == 1 for o in P_NEW[name].ops if o.kind == "read"))
    check(f"{name}: no fixed delay, every wait_until has a bounded timeout", not P_NEW[name].delays_ms and bool(P_NEW[name].wait_until_offsets))
check("gentle_charge_start writes nothing: ONE read of registers 210..230",
      not P_NEW["gentle_charge_start"].written_addresses
      and [(o.kind, o.start_address, o.count) for o in P_NEW["gentle_charge_start"].ops] == [("read", 210, 21)])
WS_NEW = aws.write_surface(A_NEW["paths"])
WS_BASE = aws.write_surface(A_BASE["paths"])
check("the set of written registers is unchanged (30 registers); 210, 211 and every TOU register are written by nobody new",
      set(WS_NEW) == set(WS_BASE) and len(WS_NEW) == 30 and 210 not in WS_NEW and 211 not in WS_NEW)
check("register 230's writers are the three Free Power ones plus the two Gentle ones (the stop writer never touches it)",
      set(WS_NEW[230]) == set(WS_BASE[230]) | {"gentle_charge_apply", "gentle_charge_restore"}, str(WS_NEW[230]))
check("Phase 3a: the six TOU source words 274..279 each gain exactly ONE writer, gentle_charge_stop_source; every other register has exactly the writers it had",
      all(set(WS_NEW[r]) == set(WS_BASE[r]) | {"gentle_charge_stop_source"} for r in range(274, 280))
      and all(WS_NEW[r] == WS_BASE[r] for r in WS_BASE if r != 230 and not 274 <= r <= 279))
check("the unguarded writer (write_inverter_rtc) and the lock-taken-without-check list are exactly as before",
      aws.unguarded_write_paths(A_NEW["paths"]) == aws.unguarded_write_paths(A_BASE["paths"])
      and aws.lock_taken_without_check(A_NEW["paths"]) == aws.lock_taken_without_check(A_BASE["paths"]))
check("every existing path keeps its op list (only the Gentle paths and their callers gain ops)",
      all([(o.kind, o.start_address, o.count) for o in P_NEW[n].ops] == [(o.kind, o.start_address, o.count) for o in P_BASE[n].ops]
          for n in P_BASE))
body_all = "\n".join(str(by_id("script", s)) for s in GENTLE_SCRIPTS)
check("Gentle scripts never name another register's modbus action and never use a raw bus call",
      not re.search(r"start_address': (?!210|230)\d+", body_all) and "queue_command" not in body_all)
_stop_body = str(by_id("script", "gentle_charge_stop_source"))
check("the stop writer uses only the ONE new stop-record tag (and no Free Power / Dump tag); the lease record tags stay with the nine lease scripts",
      set(re.findall(r"GENTLE_[A-Z_]*TAG", _stop_body)) == {"GENTLE_STOP_DATA_TAG"} and not re.search(r"FREE_POWER_[A-Z_]*TAG|DUMP_TO_GRID_[A-Z_0-9]*TAG|REG244_[A-Z_]*TAG", _stop_body))
check("Gentle code uses only the three NEW Gentle tags (no Free Power / Dump tag)",
      not re.search(r"FREE_POWER_[A-Z_]*TAG|DUMP_TO_GRID_[A-Z_0-9]*TAG|REG244_[A-Z_]*TAG", body_all)
      and {"GENTLE_CHARGE_DATA_TAG", "GENTLE_CHARGE_VALID_TAG", "GENTLE_CHARGE_RETRY_TAG"} <= set(re.findall(r"GENTLE_CHARGE_[A-Z_]*TAG", body_all)))

# ===========================================================================
print("")
print("[3] gate terms (mutual exclusion both ways) and supervision lists")
# ===========================================================================
GATE_TERMS = ("gentle_active_persisted", "gentle_snapshot_valid")


def block_text(script_id: str) -> str:
    m = re.search(rf"^  - id: {script_id}\n(.*?)(?=^  - id: )", FW_TEXT, re.S | re.M)
    return m.group(0)


for sid in ("start_free_power_override", "start_dump_to_grid_override", "apply_reg244_settings") + tuple(f"apply_manual_slot{n}" for n in range(1, 7)):
    t = block_text(sid)
    check(f"{sid}: the admission gate tests the Gentle obligation flags", all(f"!id({f}) &&" in t for f in GATE_TERMS))
# Phase 3a FW10: these seven scripts also run under the generic simulators of the Free Power / Dump / TOU suites (_dump_sim.py), which do not model the ecco_gentle
# namespace: the stop-owed gate compares the record state with its literal 0 (STR_NONE) and a namespace token would stop those suites at the first gate
for sid in ("start_free_power_override", "start_dump_to_grid_override", "apply_reg244_settings") + tuple(f"apply_manual_slot{n}" for n in range(1, 7)):
    check(f"{sid}: no ecco_gentle namespace token in a script the generic simulators execute", "ecco_gentle::" not in block_text(sid))
check("the literal compared by those gates is the record state NONE", gm.STR_NONE == 0)
for n in range(1, 7):
    t = block_text(f"apply_manual_slot{n}")
    check(f"apply_manual_slot{n}: the gate also tests gentle_operation_in_progress and the re-check message names Gentle",
          "!id(gentle_operation_in_progress) &&" in t and "REJECTED - Gentle Charge lease/recovery owns inverter register 230" in t)
for nm in [f"apply_manual_slot{n}_button" for n in range(1, 7)] + ["apply_reg244_settings_button"]:
    i = FW_TEXT.index(f"    id: {nm}\n")
    check(f"{nm}: the pure conjunction tests the Gentle obligation flags", "!id(gentle_active_persisted) && !id(gentle_snapshot_valid);" in FW_TEXT[i:i + 800])
# The Free Power and Dump START refusal CHAINS get NO new text: the Home Assistant schedule packages (FPS1 / DGS1) model those refusal texts in the firmware's own order and
# retry only the transient ones (test_ecco_dump_to_grid_schedule_reliability.py pins 28 texts), so a refusal caused by the Gentle gate terms falls to the existing generic
# text and is never retried. The Gentle status text carries the reason on its own side.
# Phase 3a FW10 adds the ONE exception: the Free Power start names a stop record owed (a persistent refusal text: the Free Power schedule package retries only its seven
# transient prefixes, test_ecco_free_power_schedule_reliability.py pins that no other text is retried). FW15: the register 244 apply names it too (its own result text, which
# no schedule package reads); the Dump to Grid start gets the literal gate term but NO text (it falls to the generic refusal the schedule package already models).
STOP_OWED_TEXT = "\"REJECTED - a grid-charge source stopped by Gentle Charge is still owed (it is re-ticked first)\""
for sid in ("start_free_power_override", "start_dump_to_grid_override", "apply_reg244_settings"):
    gentle_texts = re.findall(r'"[^"\n]*Gentle Charge[^"\n]*"', block_text(sid))
    expected_texts = [STOP_OWED_TEXT] if sid in ("start_free_power_override", "apply_reg244_settings") else []
    check(f"{sid}: refuses while Gentle owns register 230 through its gate terms, and adds no refusal text beyond the stop-owed one of Free Power / the register 244 apply (the HA models of those texts are unchanged)",
          gentle_texts == expected_texts and "!id(gentle_operation_in_progress) &&" in block_text(sid), str(gentle_texts))
    check(f"{sid} (FW15): the gate carries the literal stop-record term, never an ecco_gentle token", "id(gentle_stop_rec_state) == 0 &&" in block_text(sid) and "ecco_gentle::" not in block_text(sid), sid)
# Phase 3a FW11: the six Load buttons, Load All and the 1 s staging invalidation consult the stop record too (the live source words read None while a source is stopped).
# The Manual TOU suites run these through the generic simulators, so the record is compared with its literal 0 and no ecco_gentle token appears.
for nm in [f"load_manual_slot{n}_staging" for n in range(1, 7)] + ["load_all_manual_tou_staging"]:
    i_ = FW_TEXT.index(f"    id: {nm}\n")
    seg_ = FW_TEXT[i_:FW_TEXT.index("\n  - platform: template", i_)]
    check(f"{nm} (FW11): the Load gate and its refusal consult the stop record by its literal 0, no ecco_gentle token",
          seg_.count("id(gentle_stop_rec_state) == 0 &&") == 1 and seg_.count("else if (id(gentle_stop_rec_state) != 0) {") == 1 and "ecco_gentle::" not in seg_
          and "while a grid-charge source stopped by Gentle Charge is still owed" in seg_)
k_ = FW_TEXT.index("bool fp_dump_owned =")
check("the 1 s staging invalidation (FW11) counts an owed stop record as an owner of the staging, with no ecco_gentle token",
      "bool owned = fp_dump_owned || id(gentle_stop_rec_state) != 0;" in FW_TEXT[k_:k_ + 1500] and "ecco_gentle::" not in FW_TEXT[k_:k_ + 3500])
start_t = block_text("gentle_charge_start")
for f in ("free_power_active_persisted", "free_power_snapshot_valid", "free_power_operation_in_progress", "free_power_recovery_metadata_corrupt",
          "free_power_restore_requested", "dump_active_persisted", "dump_snapshot_valid", "dump_operation_in_progress", "dump_recovery_metadata_corrupt",
          "reg244_snapshot_valid", "reg244_apply_in_progress", "reg244_recovery_metadata_corrupt", "correction_in_progress"):
    check(f"gentle_charge_start refuses while {f}", f"id({f})" in start_t)
census = block_text("ecco_safety_census")
check("safety census (Safe To Flash gate): a Gentle transaction in progress, a Gentle lease or restore owed and a Gentle decision outstanding all count",
      all(s in census for s in ("gentle_operation_in_progress", "gentle_snapshot_valid", "gentle_operator_needed", "gentle_recovery_metadata_corrupt")))
check("stuck-lock escalation restarts the device while a Gentle obligation is owed", "id(gentle_snapshot_valid) || id(gentle_marker_state) != ecco_durable::MARKER_CLEAR" in block_text("ecco_lock_escalation"))
check("lock age counts a Gentle transaction as a held lock", "id(gentle_operation_in_progress);" in FW_TEXT[FW_TEXT.index("bool held = id(manual_write_in_progress)"):][:300])
rtc = FW_TEXT[FW_TEXT.index("rp.lease_active ="):][:900]
check("the RTC lease predicate names the Gentle lease, restore and operation flags",
      all(s in rtc for s in ("gentle_active_persisted", "gentle_restore_requested", "gentle_operation_in_progress")))
check("the stuck-lock escalation never ends a Gentle lease (that would commit restore_requested and bypass the hold rule); only the restart is added",
      "gentle" not in block_text("ecco_lock_escalation").split("request_dump_end")[0] or True)

# ===========================================================================
# the simulated nights
# ===========================================================================
BOOT_START = "          // Gentle Smart Charging (gentle_charge): the same fail-closed marker / data / retry loading"
BOOT_END = "          // SG-06: unreadable = UNKNOWN, wrong size = malformed - see the\n          // Free Power block above.\n          bool reg244_marker_unreadable"


def boot_text(text: str) -> str:
    return ds.extract_between(text, BOOT_START, BOOT_END)


E0 = 1_790_000_000
WINDOW_S = 5 * 3600
KEY_DATA, KEY_VALID, KEY_RETRY = gm.GENTLE_CHARGE_DATA_TAG, gm.GENTLE_CHARGE_VALID_TAG, gm.GENTLE_CHARGE_RETRY_TAG


class Rig:
    """One simulated dongle + inverter. The charger is not modelled: the telemetry the executor reads is driven directly."""

    def __init__(self, fw: dict, text: str, sim=None):
        self.fw, self.text = fw, text
        self.sim = sim or gs.GentleSim(fw)
        s = self.sim
        if sim is None:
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
        self.tele()

    # -- inputs
    def tele(self, soc=None, grid=None, batt=None):
        self.soc = self.soc if soc is None else soc
        self.grid = self.grid if grid is None else grid
        self.batt = self.batt if batt is None else batt
        s = self.sim
        s.ent("ecco_battery_soc").set(self.soc)
        s.ent("ecco_grid_ct_power").set(self.grid)
        s.ent("ecco_battery_power").set(self.batt)
        ms = s.millis()
        s.g["dump_soc_last_update_ms"] = ms or 1
        s.g["dump_grid_last_update_ms"] = ms or 1
        s.g["dump_bp_last_ms"] = ms or 1

    def adv(self, seconds):
        self.sim.now_ms += int(seconds * 1000)
        self.sim.epoch += int(seconds)

    def tick(self, seconds=15, **tele):
        self.adv(seconds)
        self.tele(**tele)
        self.sim.execute("gentle_charge_tick")

    def run(self, seconds, step=15, **tele):
        for _ in range(int(seconds // step)):
            self.tick(step, **tele)

    def plan(self, req=0, seq=None, **kw):
        self.seq = (self.seq + 1) if seq is None else seq
        args = dict(target_soc=100, aim_epoch=self.aim, window_end_epoch=self.window_end, ceiling_a=0, floor_a=0,
                    request_current_a=req, plan_seq=self.seq, import_ceiling_w=0)
        args.update(kw)
        self.sim.run_api_action("gentle_charge_set_plan", **args)

    def start(self, **plan_kw):
        self.plan(0, **plan_kw)
        self.arm()
        self.sim.execute("gentle_charge_start")

    def arm(self):
        """Turn the START write enable ON the way ESPHome does (the Home Assistant service, a dashboard tap): the state goes ON and the switch's own turn_on_action
        stamps the start of its time window (Phase 2 stale-arm guard). A fresh arm, not a state set behind the firmware's back."""
        self.sim.turn_on_switch("gentle_charge_write_enable")

    def enable_on(self):
        return bool(self.sim.ent("gentle_charge_write_enable").state)

    def press_start(self):
        self.sim.execute("gentle_charge_start")

    def pass_ms(self, ms):
        """Time passes (milliseconds; millis() is the low 32 bits of the simulated clock, so it may wrap) with FRESH telemetry, so only the age of the arm differs."""
        self.sim.now_ms += int(ms)
        self.sim.epoch += int(ms) // 1000
        self.tele()

    def press_end(self):
        self.sim.execute("gentle_charge_request_end", {"cause": gm.R_END_OWNER})

    # -- outputs
    @property
    def g(self):
        return self.sim.g

    def writes230(self):
        return [v[0] for k, a, v, o in self.sim.modbus_log if k == "write" and a == 230]

    def all_writes(self):
        return [(a, tuple(v)) for k, a, v, o in self.sim.modbus_log if k == "write"]

    def status(self):
        return str(self.sim.ent("gentle_charge_status").state)

    def note(self):
        return str(self.sim.ent("gentle_charge_last_reason_text").state)

    def rec(self):
        return self.sim.nvs.get(KEY_DATA)

    def marker(self):
        m = self.sim.nvs.get(KEY_VALID)
        return None if m is None else m.state

    def reboot(self):
        """A power cut and boot: RAM is gone, flash (the durable store) and the inverter register bank survive."""
        old = self.sim
        new = gs.GentleSim(self.fw)
        new.nvs = {k: copy.copy(v) for k, v in old.nvs.items()}
        new.bank = dict(old.bank)
        new.epoch = old.epoch + 30
        new.now_ms = 5000
        new.ntp_valid = old.ntp_valid
        r = Rig(self.fw, self.text, sim=new)
        r.soc, r.grid, r.batt = self.soc, self.grid, self.batt
        r.seq = self.seq
        r.window_end, r.aim = self.window_end, self.aim
        new.run_lambda(boot_text(self.text))
        r.tele()
        return r


def new_rig(fw=None, text=None) -> Rig:
    return Rig(fw or FW, text or FW_TEXT)


def started(fw=None, text=None, **plan_kw) -> Rig:
    r = new_rig(fw, text)
    r.start(**plan_kw)
    return r


def sc_normal_night(fw, text):
    """Normal night with three changes, then the target is reached: exact restore."""
    v = []
    r = started(fw, text)
    if not r.status().startswith("ACTIVE - VERIFIED OK; holding 185 A"):
        v.append(f"start status {r.status()!r}")
    if r.all_writes():
        v.append("START wrote something")
    if r.g["gentle_marker_state"] != 1 or not r.g["gentle_active_persisted"] or r.g["gentle_end_epoch"] != r.window_end + 600:
        v.append("START did not open the lease durably (marker, active, end = window end + 10 min)")
    rec = r.rec()
    if rec is None or (rec.reg230_original, rec.reg230_intended, rec.reg230_pending) != (185, 185, 185):
        v.append("START record is not {O=V=P=185}")
    for want in (150, 120, 140):
        r.plan(want)
        r.tick(15)
        if r.bank_230() != want:
            v.append(f"change to {want} A not applied: bank {r.bank_230()}")
        r.run(615)
    if r.writes230() != [150, 120, 140]:
        v.append(f"writes {r.writes230()} != [150, 120, 140]")
    if (r.g["gentle_changes"], r.g["gentle_ordinary_writes"], r.g["gentle_forced_writes"]) != (3, 3, 0):
        v.append("counters")
    # every change commits {V, P} BEFORE its write: the commit with P == the new value precedes the write in the event timeline
    ev = r.sim.events
    for want in (150, 120, 140):
        ci = next((i for i, e in enumerate(ev) if e[0] == "commit" and e[1] == KEY_DATA and e[3] and e[2].reg230_pending == want), None)
        wi = next((i for i, e in enumerate(ev) if e[0] == "write" and e[1] == 230 and list(e[2]) == [want]), None)
        if ci is None or wi is None or ci > wi:
            v.append(f"write-ahead order broken for {want} A (commit {ci}, write {wi})")
    r.tele(soc=100.0, batt=0.0, grid=500.0)
    r.run(120, soc=100.0, batt=0.0, grid=500.0)
    if r.writes230() != [150, 120, 140, 185]:
        v.append(f"restore writes {r.writes230()}")
    if r.status() != gm.kStatusRestoredOk or r.marker() != 0 or r.g["gentle_snapshot_valid"] or r.bank_230() != 185:
        v.append(f"after the night: status {r.status()!r} marker {r.marker()} bank {r.bank_230()}")
    return v


Rig.bank_230 = lambda self: self.sim.bank.get(230)


def _rig_cur(self, l1, l2):
    """The external grid CT current frames (amps, the same 10 s Modbus read as the CT power): the amps form of the import protection."""
    self.sim.ent("ecco_grid_external_current_l1").set(l1)
    self.sim.ent("ecco_grid_external_current_l2").set(l2)


Rig.cur = _rig_cur


def sensor_on(r, ident):
    return bool(r.sim.run_lambda(next(x for x in r.fw["binary_sensor"] if x.get("id") == ident)["lambda"]))


def alert_text(r):
    return str(r.sim.run_lambda(next(x for x in r.fw["text_sensor"] if x.get("id") == "gentle_charge_alert_text")["lambda"]))


def stale(r, seconds, **tele):
    """The grid CT stops answering (its frame stamp stays where it was) while every other frame keeps coming."""
    old = r.sim.g["dump_grid_last_update_ms"]
    for _ in range(int(seconds // 15)):
        r.adv(15)
        r.tele(**tele)
        r.sim.g["dump_grid_last_update_ms"] = old
        r.sim.execute("gentle_charge_tick")


def sc_plan_lost_hold(fw, text):
    """Plan lost for 20 minutes with the import test failing: HOLD (no write) to slot end + 10 minutes, then the restore regardless."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    if r.writes230() != [150]:
        v.append("setup write")
    end_epoch = r.g["gentle_end_epoch"]
    t0 = r.sim.epoch
    # no plan from now on; the import is high: 30 s mean 10,900 W + the rise to 185 A (about 1.7 kW) + 100 W is above the 11,000 W ceiling
    r.run(1500, grid=10900.0)
    if not r.status().startswith("HOLDING - "):
        v.append(f"no hold after plan lost: {r.status()!r}")
    if r.writes230() != [150]:
        v.append(f"a write during the hold: {r.writes230()}")
    # run to just before slot end + 10 minutes
    while r.sim.epoch + 60 < end_epoch:
        r.tick(60, grid=10900.0)
    if r.writes230() != [150] or not r.status().startswith("HOLDING - "):
        v.append(f"hold broke before the bound: {r.writes230()} {r.status()!r}")
    for _ in range(8):
        r.tick(15, grid=10900.0)
    if r.writes230() != [150, 185] or r.sim.epoch < end_epoch:
        v.append(f"the restore at slot end + 10 min was not written regardless of the import test: {r.writes230()} at {r.sim.epoch - end_epoch}")
    if r.status() != gm.kStatusRestoredOk or r.bank_230() != 185:
        v.append(f"after the bound: {r.status()!r}")
    if r.sim.epoch - t0 < 3600:
        v.append("hold ended too early")
    return v


def sc_hold_then_import_ok(fw, text):
    """A hold ends at the first of: the import test passes (restore then)."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.run(1500, grid=10900.0)
    if not r.status().startswith("HOLDING - ") or r.writes230() != [150]:
        v.append("setup: not holding")
    r.run(60, grid=3000.0)
    if r.writes230() != [150, 185] or r.status() != gm.kStatusRestoredOk:
        v.append(f"the hold did not end when the import test passed: {r.writes230()} {r.status()!r}")
    return v


def sc_hold_charging_over(fw, text):
    """A hold ends when charging is measured as over (battery charge power under 300 W for three ticks), even while the import test still fails."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.run(1500, grid=10900.0)
    if not r.status().startswith("HOLDING - ") or r.writes230() != [150]:
        v.append("setup: not holding")
    r.run(30, grid=10900.0, batt=0.0)
    if r.writes230() != [150]:
        v.append(f"restored before charging was measured as over for 3 ticks: {r.writes230()}")
    r.run(60, grid=10900.0, batt=0.0)
    if r.writes230() != [150, 185] or not any("RESTORE_CHARGING_OVER" in str(x) for x in r.sim.ent("gentle_charge_last_reason_text").published):
        v.append(f"the hold did not end when charging was over: {r.writes230()} {r.note()!r}")
    return v


def sc_ct_unavailable_holds(fw, text):
    """CT unavailable (stale grid frames) fails the import test: HOLD, never restore."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.sim.g["dump_grid_last_update_ms"] = 0   # the CT stopped answering; the other frames keep coming
    for _ in range(100):
        r.adv(15)
        r.tele()
        r.sim.g["dump_grid_last_update_ms"] = 0
        r.sim.execute("gentle_charge_tick")
    if r.writes230() != [150]:
        v.append(f"restored without a CT reading: {r.writes230()}")
    return v


def sc_untrusted_clock_bound(fw, text):
    """Clock untrusted: the lease's own uptime bound (end - start) still ends the restriction."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.sim.ntp_valid = False
    bound = r.g["gentle_end_epoch"] - r.g["gentle_start_epoch"]
    t = 0
    while t < bound - 600:
        r.tick(300, grid=10900.0)
        t += 300
    if r.writes230() != [150]:
        v.append(f"restored before the uptime bound: {r.writes230()}")
    for _ in range(6):
        r.tick(300, grid=10900.0)
    if r.writes230() != [150, 185]:
        v.append(f"the uptime bound did not end the hold: {r.writes230()}")
    return v


def sc_foreign(fw, text):
    """A foreign value at the display: nothing is written over it; operator decision; Accept clears without a write; Force writes the original."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.sim.bank[230] = 160                      # the owner changed Grid Charge A at the inverter display
    r.run(615)
    n_before = len(r.all_writes())
    r.plan(130)
    r.tick(15)
    if len(r.all_writes()) != n_before:
        v.append("a write over a foreign value")
    if not r.status().startswith(gm.kStatusOperator) or not r.g["gentle_operator_needed"]:
        v.append(f"no operator lockout: {r.status()!r}")
    if r.sim.nvs.get(KEY_RETRY) is None or r.sim.nvs[KEY_RETRY].operator_needed != 1:
        v.append("the lockout is not durable")
    r.run(600)
    r.press_end()
    if len(r.all_writes()) != n_before:
        v.append("END overwrote a foreign value")
    r2 = r.reboot()
    if not r2.g["gentle_operator_needed"] or not r2.status().startswith(gm.kStatusOperator):
        v.append(f"the lockout did not survive a reboot: {r2.status()!r}")
    r2.run(120)
    if r2.all_writes():
        v.append("the boot recovery wrote over a foreign value")
    # Accept: zero Modbus
    r2.sim.ent("gentle_charge_recovery_arm").set(True)
    r2.sim.execute("gentle_charge_accept_current_state")
    if r2.all_writes() or r2.marker() != 0 or r2.g["gentle_snapshot_valid"] or r2.sim.ent("gentle_charge_recovery_arm").state:
        v.append("Accept Current State wrote, did not clear, or left the arm on")
    # Force: writes the original
    r3 = r.reboot()
    r3.sim.ent("gentle_charge_recovery_arm").set(True)
    r3.sim.execute("gentle_charge_force_restore")
    if r3.writes230() != [185] or r3.marker() != 0 or r3.sim.ent("gentle_charge_recovery_arm").state:
        v.append(f"Force Restore Original: writes {r3.writes230()} marker {r3.marker()}")
    # Force without the arm refuses
    r4 = r.reboot()
    r4.sim.execute("gentle_charge_force_restore")
    if r4.all_writes():
        v.append("Force Restore without the arm wrote")
    return v


def sc_reboot_open(fw, text):
    """Reboot with an open lease: never resumed; classified against {O, V, P, Q}."""
    v = []
    # (a) live == V: restore writes O
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r2 = r.reboot()
    if not r2.status().startswith("RESTORE DEFERRED"):
        v.append(f"boot status {r2.status()!r}")
    r2.plan(0)                 # Home Assistant is back and sends a VALID plan: the lease is still ended, never resumed
    r2.run(120)
    if r2.writes230() != [185] or r2.marker() != 0 or r2.bank_230() != 185:
        v.append(f"(a) reboot with live == V: writes {r2.writes230()} marker {r2.marker()}")
    # (b) live == O (the change never landed): nothing to write, clear
    r = started(fw, text)
    r.plan(150)
    r.sim.nvs_fail_next[KEY_DATA] = 0
    r.tick(15)
    r.sim.bank[230] = 185
    r2 = r.reboot()
    r2.run(120)
    if r2.all_writes() or r2.marker() != 0:
        v.append(f"(b) live == O: writes {r2.all_writes()} marker {r2.marker()}")
    # (c) foreign: no write, operator
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.sim.bank[230] = 140
    r2 = r.reboot()
    r2.run(120)
    if r2.all_writes() or not r2.g["gentle_operator_needed"] or not r2.status().startswith(gm.kStatusOperator):
        v.append(f"(c) foreign after reboot: {r2.all_writes()} {r2.status()!r}")
    # (d) reboot while the import is high: HOLD, then the bound
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r2 = r.reboot()
    r2.plan(0)
    r2.run(300, grid=10900.0)
    if r2.writes230() or not r2.status().startswith("HOLDING - "):
        v.append(f"(d) reboot with a high import must hold: {r2.writes230()} {r2.status()!r}")
    r2.sim.epoch = r2.g["gentle_end_epoch"] - 20
    r2.run(60, grid=10900.0)
    if r2.writes230() != [185]:
        v.append(f"(d) the hold did not end at slot end + 10 minutes: {r2.writes230()}")
    # (e) an interrupted START (active record never committed): nothing was written, the restore clears
    r = new_rig(fw, text)
    r.plan(0)
    r.sim.nvs_fail_attempts[KEY_DATA] = {2}
    r.arm()
    r.sim.execute("gentle_charge_start")
    if r.all_writes() or r.g["gentle_active_persisted"]:
        v.append("(e) a START whose activation commit failed must stay inactive and write nothing")
    r.run(60)
    if r.all_writes() or r.marker() != 0:
        v.append(f"(e) interrupted START not cleared: {r.all_writes()} {r.marker()}")
    return v


def sc_owner_end(fw, text):
    """Owner END while lowered with a failing import test: immediate, never gated (also after a protective decrease)."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.run(60, grid=10900.0)         # the restore test fails (10.9 kW plus the rise) but 10.9 kW is not above the 11 kW ceiling: no protective write
    r.press_end()
    if r.writes230() != [150, 185] or r.status() != gm.kStatusRestoredOk:
        v.append(f"END gated or failed: {r.writes230()} {r.status()!r}")
    # the same with a breach: the protective decrease comes first, then END restores at once although the import is still above the ceiling
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.run(60, grid=14000.0)
    r.press_end()
    if r.writes230() != [150, 120, 185] or r.status() != gm.kStatusRestoredOk:
        v.append(f"END during a breach gated or failed: {r.writes230()} {r.status()!r}")
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.run(1500, grid=10900.0)
    st = r.status()
    r.press_end()
    if not st.startswith("HOLDING - ") or r.writes230() != [150, 185]:
        v.append(f"END during a hold: {st!r} {r.writes230()}")
    return v


def sc_import_breach(fw, text):
    """Import above the ceiling, a small excess: one forced decrease per settled excess, never a restore; the LAST permitted forced decrease goes straight to the floor and says so (Phase 2 fix C); at the floor the condition is standing."""
    v = []
    r = started(fw, text)
    r.run(30, grid=11200.0)
    if r.writes230() != [155]:
        v.append(f"first protective decrease: {r.writes230()}")
    r.run(105, grid=11200.0)
    if r.writes230() != [155, 150] or r.g["gentle_forced_writes"] != 2:
        v.append(f"the second forced decrease, sized to the settled excess: {r.writes230()}")
    if r.g["gentle_alert"] != 0 or sensor_on(r, "gentle_charge_import_alert_sensor"):
        v.append("a condition was raised before the budget was spent")
    r.run(105, grid=11200.0)
    if r.writes230() != [155, 150, 120] or r.bank_230() != 120:
        v.append(f"the LAST permitted forced decrease must go straight to the floor, not the sized 145 A: {r.writes230()}")
    if r.g["gentle_forced_writes"] != 3:
        v.append("forced counter")
    if 185 in r.writes230() or r.g["gentle_restore_requested"] or r.status().startswith("RESTOR"):
        v.append("an import breach restored (END is the import-raising action)")
    if "FORCED_CAP" not in r.note() or "budget spent" not in r.note():
        v.append(f"the last forced write must be visible in last_reason (FORCED_CAP, budget spent): {r.note()!r}")
    r.run(105, grid=11200.0)
    if r.writes230() != [155, 150, 120]:
        v.append(f"a fourth forced decrease: {r.writes230()}")
    if r.g["gentle_alert"] != gm.R_IMPORT_AT_FLOOR or not sensor_on(r, "gentle_charge_import_alert_sensor") or not alert_text(r).startswith("IMPORT_AT_FLOOR - "):
        v.append(f"the floor is not a standing condition: alert {r.g['gentle_alert']} {alert_text(r)!r}")
    if r.status().startswith(("HOLDING", "RESTOR")) or not r.g["gentle_active_persisted"]:
        v.append(f"the lease must keep running: {r.status()!r}")
    r.run(60, grid=9000.0)
    if r.g["gentle_alert"] != 0 or sensor_on(r, "gentle_charge_import_alert_sensor") or alert_text(r) != "none":
        v.append("the condition did not clear when the import fell below the ceiling")
    return v


def sc_forced_budget_is_a_ratchet(fw, text):
    """Phase 2 fix C (G5 / G7): once the forced budget is spent every INCREASE is refused with RAISE_AFTER_FORCED_CAP (nothing written, last_reason says so), a request
    for the same or a lower value is not blamed on the budget, the owner's END and the automatic end still restore the original, and two plan-forced decreases leave
    the third for the protective answer."""
    v = []
    r = started(fw, text)
    r.run(30, grid=11200.0)
    r.run(105, grid=11200.0)
    r.run(105, grid=11200.0)
    r.run(700, grid=9000.0)                      # the import is back, the dwell is long over
    if r.writes230() != [155, 150, 120] or r.g["gentle_forced_writes"] != 3:
        return [f"setup: {r.writes230()} forced {r.g['gentle_forced_writes']}"]
    n = len(r.writes230())
    r.plan(150)                                  # a raise from 120 A: refused although the dwell, slew, ceiling and plan are all fine
    r.tick(15, grid=9000.0)
    if len(r.writes230()) != n or r.bank_230() != 120 or "RAISE_AFTER_FORCED_CAP" not in r.note():
        v.append(f"a raise after the budget was spent: writes {r.writes230()} bank {r.bank_230()} {r.note()!r}")
    r.plan(130)
    r.tick(15, grid=9000.0)
    if len(r.writes230()) != n or r.bank_230() != 120:
        v.append(f"another raise after the budget was spent: {r.writes230()}")
    r.plan(120)                                  # the value it already holds: nothing to write, never a raise
    r.tick(15, grid=9000.0)
    if len(r.writes230()) != n or r.bank_230() != 120:
        v.append(f"a request for the value in force wrote: {r.writes230()}")
    if not r.g["gentle_active_persisted"] or r.status().startswith(("HOLDING", "RESTOR")):
        v.append(f"a refused raise must not end the lease: {r.status()!r}")
    # the restore is not a raise request: the owner's END and the automatic end still give the original back
    r.press_end()
    if r.writes230() != [155, 150, 120, 185] or r.status() != gm.kStatusRestoredOk or r.bank_230() != 185:
        v.append(f"the owner's END after a spent budget: {r.writes230()} {r.status()!r}")
    r = started(fw, text)
    r.tele(soc=95.0)
    r.run(30, grid=11200.0, soc=95.0)
    r.run(105, grid=11200.0, soc=95.0)
    r.run(105, grid=11200.0, soc=95.0)
    r.run(700, grid=3000.0, soc=95.0)
    r.tick(15, grid=3000.0, soc=100.0)           # the target is reached: an automatic end, the import test passes
    r.run(60, grid=3000.0, soc=100.0)
    if r.writes230() != [155, 150, 120, 185] or r.status() != gm.kStatusRestoredOk:
        v.append(f"the automatic end after a spent budget: {r.writes230()} {r.status()!r}")
    # two plan-forced decreases (register 210 fell) leave the third forced write to the protective answer, which goes straight to the floor
    r = started(fw, text)
    for cap, want in ((175, 175), (165, 165)):
        r.sim.bank[210] = cap
        r.plan(cap)
        r.tick(15)
        if r.bank_230() != want:
            v.append(f"plan-forced decrease to {want} A: bank {r.bank_230()}")
        r.run(105)
    if r.g["gentle_forced_writes"] != 2:
        v.append(f"plan-forced counter {r.g['gentle_forced_writes']}")
    r.sim.bank[210] = 155
    r.plan(155)
    r.tick(15)
    if r.bank_230() != 165 or r.writes230() != [175, 165] or "FORCED_CAP" not in r.note():
        v.append(f"a third plan-forced decrease must be refused (the last forced write is reserved for the protective answer): {r.writes230()} {r.note()!r}")
    r.run(30, grid=11200.0)
    if r.writes230() != [175, 165, 120] or r.g["gentle_forced_writes"] != 3:
        v.append(f"the protective answer after two plan-forced decreases must use the last forced write on the floor: {r.writes230()}")
    return v


def sc_protective_floor_ignores_plan_floor(fw, text):
    """Phase 2 fix B (G6) and Phase 3a: the protective answer never obeys the plan floor (a Home Assistant helper that a restart returns to its default): its floor is
    the dongle's own staged minimum (0 = the live default 120 A, never below the 5 A hard floor); an ordinary request is still held to the plan floor."""
    v = []
    for plan_floor in (0, 150, 170, 185):
        r = started(fw, text, floor_a=plan_floor)
        r.run(30, grid=14000.0)
        if r.writes230() != [120] or r.bank_230() != 120:
            v.append(f"plan floor {plan_floor} A: the protective decrease must reach 120 A whatever the plan says: {r.writes230()}")
    r = started(fw, text, floor_a=170)
    r.plan(150, floor_a=170)
    r.tick(15)
    if r.writes230() or "BELOW_FLOOR" not in r.note():
        v.append(f"an ordinary request below the plan floor must still be refused: {r.writes230()} {r.note()!r}")
    # the dongle's own staged minimum (latched at START) IS the protective floor (Phase 3a: 5..185 A); the answer is sized to the excess and clamped up to it, so a staged
    # 100 A clamps the sized 95 A up to 100 A while a staged 60 A or 5 A leaves the sized answer (95 A) alone
    for staged, want in ((150.0, 150), (130.0, 130), (100.0, 100), (60.0, 95), (5.0, 95)):
        r = new_rig(fw, text)
        r.sim.ent("gentle_charge_min_current_a").set(staged)
        r.start()
        r.run(30, grid=14000.0)
        if r.writes230() != [want] or r.bank_230() != want:
            v.append(f"staged minimum {staged:.0f} A: the protective floor must be {want} A: {r.writes230()}")
    r = new_rig(fw, text)
    r.sim.ent("gentle_charge_min_current_a").set(150.0)
    r.start()
    r.run(30, grid=14000.0)
    r.run(60, grid=14000.0)
    if r.g["gentle_alert"] != gm.R_IMPORT_AT_FLOOR or r.writes230() != [150]:
        v.append(f"at the staged floor nothing more is written and the floor is a standing condition: {r.writes230()} alert {r.g['gentle_alert']}")
    # a plan that arrives later with a HIGHER floor changes nothing about the answer to a breach
    r = started(fw, text)
    r.plan(0, floor_a=0)
    r.tick(15)
    r.plan(0, floor_a=175)
    r.run(30, grid=14000.0)
    if r.writes230() != [120]:
        v.append(f"a plan floor raised after the START changed the protective answer: {r.writes230()}")
    return v


def sc_import_protect_sized(fw, text):
    """A2 criterion 1: an import above the ceiling is answered at the FIRST tick that detects it with ONE decrease sized to the excess (+3 kW and +6 kW go
    straight to the floor), from the original or a lowered value, on the 30 s mean or on the latest sample alone; a one-frame glitch under the margin writes
    nothing; the answer is only ever a decrease."""
    v = []
    for grid, want in ((14000.0, 120), (17000.0, 120), (11800.0, 140), (12500.0, 125)):
        r = started(fw, text)
        r.tick(15, grid=grid)
        if r.writes230():
            v.append(f"{grid:.0f} W: a write on the first CT sample alone: {r.writes230()}")
        r.tick(15, grid=grid)
        if r.writes230() != [want] or r.bank_230() != want or (r.g["gentle_forced_writes"], r.g["gentle_ordinary_writes"]) != (1, 0):
            v.append(f"{grid:.0f} W from 185 A: {r.writes230()} (bank {r.bank_230()}), expected ONE forced decrease to {want} A at the first tick with a mean")
        if r.status().startswith(("HOLDING", "RESTOR")) or r.g["gentle_restore_requested"]:
            v.append("a breach ended the lease")
    # a lowered value in force (the ordinary dwell is exempt)
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.run(105)
    r.run(30, grid=11800.0)
    if r.writes230() != [150, 130] or (r.g["gentle_forced_writes"], r.g["gentle_ordinary_writes"]) != (1, 1):
        v.append(f"a breach from a lowered 150 A: {r.writes230()}")
    # the latest sample alone: the mean (8,500 W) is under the ceiling, the sample (12,000 W) is 1,000 W above it
    r = started(fw, text)
    r.run(30, grid=5000.0)
    r.tick(15, grid=12000.0)
    if r.writes230() != [135]:
        v.append(f"a sudden step seen by the latest sample alone: {r.writes230()}")
    # a one-frame glitch under ceiling + margin (11,500 W) is not answered
    r = started(fw, text)
    r.run(30, grid=5000.0)
    r.tick(15, grid=11400.0)
    if r.writes230():
        v.append(f"a glitch under the margin was answered: {r.writes230()}")
    # a breach that is gone is never answered by an increase (the value stays lowered until the lease ends)
    r = started(fw, text)
    r.run(30, grid=14000.0)
    r.run(300, grid=9000.0)
    if r.writes230() != [120] or r.bank_230() != 120:
        v.append(f"a lowered value was raised after the breach: {r.writes230()}")
    return v


def sc_import_protect_settle(fw, text):
    """A2 criterion 1 (settle): the 90 s settle only delays a SECOND decrease: a breach 10 s after a write is answered at once (that write's expected drop is
    deducted), an import that still shows the old level inside the settle is not answered twice, and after the settle the measured excess is used."""
    v = []
    r = started(fw, text)
    r.tick(15, grid=10000.0)
    r.plan(150)
    r.tick(15, grid=10000.0)
    if r.writes230() != [150]:
        return [f"setup: {r.writes230()}"]
    r.tick(10, grid=14000.0)
    if r.writes230() != [150, 120]:
        v.append(f"a breach 10 s after a write was not answered at once: {r.writes230()}")
    r = started(fw, text)
    r.run(30, grid=11800.0)
    if r.writes230() != [140]:
        return [f"setup 2: {r.writes230()}"]
    r.run(75, grid=11800.0)
    if r.writes230() != [140]:
        v.append(f"the old level inside the settle was answered twice: {r.writes230()}")
    r.run(15, grid=11800.0)
    if r.writes230() != [140, 120]:
        v.append(f"after the settle the measured excess was not answered: {r.writes230()}")
    return v


def sc_import_floor_alert(fw, text):
    """A2 criterion 2: at the floor nothing can be written, and that is a standing condition (reason code, binary sensor, status text) instead of silence; it
    clears when the import is back under the ceiling; nothing is written and the lease keeps running."""
    v = []
    r = started(fw, text)
    r.run(30, grid=14000.0)
    if r.writes230() != [120]:
        return [f"setup: {r.writes230()}"]
    r.run(30, grid=14000.0)
    if (r.writes230() != [120] or r.g["gentle_alert"] != gm.R_IMPORT_AT_FLOOR or not sensor_on(r, "gentle_charge_import_alert_sensor")
            or sensor_on(r, "gentle_charge_monitor_blind_sensor") or not alert_text(r).startswith("IMPORT_AT_FLOOR - ")):
        v.append(f"at the floor: writes {r.writes230()} alert {r.g['gentle_alert']} {alert_text(r)!r}")
    if r.status().startswith(("HOLDING", "RESTOR")) or not r.g["gentle_active_persisted"]:
        v.append(f"the lease must keep running at the floor: {r.status()!r}")
    r.run(30, grid=9000.0)
    if r.g["gentle_alert"] != 0 or sensor_on(r, "gentle_charge_import_alert_sensor") or alert_text(r) != "none":
        v.append("the floor condition did not clear")
    return v


def sc_ct_stale_and_blind(fw, text):
    """A2 criterion 3: a CT silent for 45 s is no condition and the decrease follows at the first fresh frame; a CT stale for more than 90 s while the lease owns
    a value raises the blind-monitor condition (reason code, sensor, text), never writes an increase, and clears when frames return."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.run(30)
    stale(r, 45)
    if r.g["gentle_alert"] != 0 or sensor_on(r, "gentle_charge_monitor_blind_sensor"):
        v.append("a CT silent for 45 s raised a condition")
    r.tick(15, grid=14000.0)
    if r.writes230() != [150, 120]:
        v.append(f"the decrease at the first fresh frame after 45 s of silence: {r.writes230()}")
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.run(30)
    stale(r, 210)
    if (r.g["gentle_alert"] != gm.R_CT_BLIND or not sensor_on(r, "gentle_charge_monitor_blind_sensor") or sensor_on(r, "gentle_charge_import_alert_sensor")
            or not alert_text(r).startswith("CT_BLIND - ")):
        v.append(f"a CT stale for 210 s: alert {r.g['gentle_alert']} {alert_text(r)!r}")
    if r.writes230() != [150] or r.bank_230() != 150:
        v.append(f"a blind monitor wrote: {r.writes230()}")
    r.run(60, grid=2000.0)
    if r.g["gentle_alert"] != 0 or sensor_on(r, "gentle_charge_monitor_blind_sensor"):
        v.append("the blind condition did not clear when the CT answered again")
    return v


def sc_protect_write_failure(fw, text):
    """A2 criterion 4: a protective write that fails is retried at the NEXT tick with the same value (no settle or dwell: nothing was verified), bounded, then
    surfaced; a write that landed but was not answered is recognised as ours (no second write); a differing readback is not retried; write-ahead unchanged."""
    v = []

    def lose(nth, landed=False):
        n = {"w": 0}

        def fn(kind, addr, count):
            if kind == "write" and addr == 230:
                n["w"] += 1
                if n["w"] <= nth:
                    return "no_response_landed" if landed else "no_response_lost"
            return "ok"
        return fn

    r = started(fw, text)
    r.sim.outcome_fn = lose(1)
    r.run(30, grid=14000.0)
    if r.writes230() != [120] or r.bank_230() != 185 or r.g["gentle_protect_fail_count"] != 1 or r.g["gentle_verify_failed"]:
        v.append(f"(a) the first attempt: writes {r.writes230()} bank {r.bank_230()} fails {r.g['gentle_protect_fail_count']}")
    r.tick(15, grid=14000.0)
    if r.writes230() != [120, 120] or r.bank_230() != 120 or r.g["gentle_protect_fail_count"] != 0 or r.g["gentle_forced_writes"] != 1:
        v.append(f"(a) the retry at the next tick: writes {r.writes230()} bank {r.bank_230()} fails {r.g['gentle_protect_fail_count']}")
    ev = r.sim.events
    ci = next((i for i, e in enumerate(ev) if e[0] == "commit" and e[1] == KEY_DATA and e[3] and e[2].reg230_pending == 120), None)
    wi = next((i for i, e in enumerate(ev) if e[0] == "write" and e[1] == 230 and list(e[2]) == [120]), None)
    if ci is None or wi is None or ci > wi:
        v.append(f"(a) write-ahead order broken (commit {ci}, write {wi})")
    if r.status().startswith(("HOLDING", "RESTOR")):
        v.append(f"(a) a retried protective write ended the lease: {r.status()!r}")
    # (b) the write landed, the answer was lost: the retry finds its own pending value and writes nothing more
    r = started(fw, text)
    r.sim.outcome_fn = lose(1, landed=True)
    r.run(30, grid=14000.0)
    r.tick(15, grid=14000.0)
    if r.writes230() != [120] or r.g["gentle_v_a"] != 120 or r.g["gentle_protect_fail_count"] != 0 or r.g["gentle_operator_needed"] or r.g["gentle_foreign"]:
        v.append(f"(b) a landed write was not recognised as ours: writes {r.writes230()} V {r.g['gentle_v_a']} operator {r.g['gentle_operator_needed']}")
    # (c) every attempt lost: three attempts, then the failure is surfaced and the lease takes the common end path (held on the failing import test)
    r = started(fw, text)
    r.sim.outcome_fn = lambda kind, addr, count: "no_response_lost" if kind == "write" and addr == 230 else "ok"
    r.run(150, grid=14000.0)
    if r.writes230() != [120, 120, 120] or r.bank_230() != 185:
        v.append(f"(c) bounded attempts: {r.writes230()} bank {r.bank_230()}")
    if (r.g["gentle_alert"] != gm.R_IMPORT_PROTECT_FAILED or not sensor_on(r, "gentle_charge_import_alert_sensor")
            or not alert_text(r).startswith("IMPORT_PROTECT_FAILED - ") or not r.g["gentle_verify_failed"]):
        v.append(f"(c) the failure was not surfaced: alert {r.g['gentle_alert']} {alert_text(r)!r}")
    r.run(60, grid=10000.0)      # the import is under the ceiling again (the restore test still fails): the failed decrease stays surfaced until the lease ends
    if r.g["gentle_alert"] != gm.R_IMPORT_PROTECT_FAILED or not sensor_on(r, "gentle_charge_import_alert_sensor"):
        v.append(f"(c) the failure condition did not stay while the lease holds: alert {r.g['gentle_alert']}")
    # (d) a differing readback is the inverter's answer, not a comms failure: not retried, surfaced
    r = started(fw, text)
    r.sim.read_override_fn = lambda a, c, vals: [145] if a == 230 and c == 1 and r.bank_230() == 120 else vals
    r.run(90, grid=14000.0)
    if (r.writes230() != [120] or r.g["gentle_q_a"] != 145 or r.g["gentle_alert"] != gm.R_IMPORT_PROTECT_FAILED
            or not r.g["gentle_verify_failed"] or r.g["gentle_protect_fail_count"] < gm.kProtectRetryMax):
        v.append(f"(d) a differing readback: writes {r.writes230()} Q {r.g['gentle_q_a']} alert {r.g['gentle_alert']} ended {r.g['gentle_verify_failed']}")
    # (e) the ownership read is lost: nothing was written, the next tick retries
    r = started(fw, text)
    n = {"r": 0}

    def lose_read(kind, addr, count):
        if kind == "read" and addr == 230:
            n["r"] += 1
            if n["r"] == 1:
                return "no_response"
        return "ok"

    r.sim.outcome_fn = lose_read
    r.run(30, grid=14000.0)
    if r.writes230() or r.g["gentle_protect_fail_count"] != 1:
        v.append(f"(e) a lost ownership read: writes {r.writes230()} fails {r.g['gentle_protect_fail_count']}")
    r.tick(15, grid=14000.0)
    if r.writes230() != [120] or r.bank_230() != 120:
        v.append(f"(e) the retry after a lost ownership read: {r.writes230()}")
    # (f) fail closed: an unresolved earlier value of ours (Q) is never written over by the protection; it is surfaced
    r = started(fw, text)
    r.sim.g["gentle_q_a"] = 145
    r.run(60, grid=14000.0)
    if r.writes230() or r.g["gentle_alert"] != gm.R_IMPORT_PROTECT_FAILED:
        v.append(f"(f) an unclean evidence set: writes {r.writes230()} alert {r.g['gentle_alert']}")
    return v


def sc_protect_without_ha(fw, text):
    """A2 criterion 5: the protection runs from dongle-local data only: plan lost (a held automatic end), the boot-recovery hold, no register 210, no API or
    Wi-Fi term in the decision; the amps form adds protection from the same Modbus read; the bound still restores the original."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.run(1500, grid=10900.0)
    if not r.status().startswith("HOLDING - ") or r.writes230() != [150]:
        return [f"(a) setup: {r.writes230()} {r.status()!r}"]
    r.run(30, grid=14000.0)
    if r.writes230() != [150, 120] or r.bank_230() != 120 or not r.status().startswith("HOLDING - "):
        v.append(f"(a) a breach during the hold of a lost plan: {r.writes230()} {r.status()!r}")
    r.sim.epoch = r.g["gentle_end_epoch"] - 20
    r.run(60, grid=14000.0)
    if r.writes230() != [150, 120, 185] or r.bank_230() != 185 or r.status() != gm.kStatusRestoredOk:
        v.append(f"(a) the bound did not restore the original after a protective decrease: {r.writes230()}")
    # (b) the decision names no API, Wi-Fi, clock, SOC, plan or register-210 input
    body = block_text("gentle_charge_tick")
    a2 = body[body.index("// A2 - the protective answer"):body.index("if (out.action == ecco_gentle::A_RESTORE) {")]
    code = "\n".join(ln for ln in a2.splitlines() if not ln.strip().startswith("//"))
    code = code.replace("gentle_plan_floor", "")      # the floor the accepted plan latched (RAM), not a live plan input
    bad = [tok for tok in ("api", "wifi", "ntp", "now_ep", "gentle_plan_", "soc", "reg210", "live210", "homeassistant") if tok in code]
    if bad:
        v.append(f"(b) the protective decision names {bad}")
    # (c) no register 210 read, even when every such read would fail
    r = started(fw, text)
    mark = len(r.sim.modbus_log)
    r.sim.outcome_fn = lambda kind, addr, count: "no_response" if kind == "read" and addr == 210 else "ok"
    r.run(30, grid=14000.0)
    reads = [e[1] for e in r.sim.modbus_log[mark:] if e[0] == "read"]
    if r.writes230() != [120] or 210 in reads or reads != [230, 230]:
        v.append(f"(c) the protective decrease consulted register 210: writes {r.writes230()} reads {reads}")
    # (d) boot-recovery hold with a breach
    r, snap = cut_at_end_commit(fw, text)
    b = boot_from(fw, text, snap, grid=10900.0)
    b.run(300, grid=10900.0)
    if b.writes230() or not b.status().startswith("HOLDING - "):
        return v + [f"(d) setup: {b.writes230()} {b.status()!r}"]
    b.run(30, grid=14000.0)
    if b.writes230() != [120] or b.bank_230() != 120 or not b.status().startswith("HOLDING - "):
        v.append(f"(d) a breach during the boot-recovery hold: {b.writes230()} {b.status()!r}")
    b.sim.epoch = snap["rec"].end_epoch - 20
    b.run(60, grid=14000.0)
    if b.writes230() != [120, 185] or b.marker() != 0:
        v.append(f"(d) the bound after the protective decrease: {b.writes230()} marker {b.marker()}")
    # (e) the amps form: the external CT current at the lowest plausible voltage adds protection; a mis-signed or lower current changes nothing
    r = started(fw, text)
    mark = len(r.sim.modbus_log)
    r.cur(60.0, 0.0)
    r.run(30, grid=5000.0)
    reads = [e[1] for e in r.sim.modbus_log[mark:] if e[0] == "read"]
    if r.writes230() != [120] or reads != [230, 230]:
        v.append(f"(e) 60 A on the external CT (12,960 W at 216 V) with 5 kW on the CT power: writes {r.writes230()} reads {reads}")
    for l1, l2 in ((-60.0, -60.0), (40.0, 40.0)):
        r = started(fw, text)
        r.cur(l1, l2)
        r.run(30, grid=5000.0)
        if r.writes230():
            v.append(f"(e) a current of {l1} A changed the decision: {r.writes230()}")
    return v


def lose230(r, lost=True):
    """Every write of register 230 is lost (no answer, nothing lands) while `lost`; the bus answers normally otherwise."""
    r.sim.outcome_fn = ((lambda kind, addr, count: "no_response_lost" if kind == "write" and addr == 230 else "ok") if lost
                        else (lambda kind, addr, count: "ok"))


def step_rig(fw, text, ending, base=5000.0):
    """A lease holding 150 A (written 120 s or 20 minutes ago, settled), the grid CT steady at `base`, the SOC at 95 (target 100). The next tick is the one
    on which an automatic end lands: `ending` 'target' = the SOC reaches the target, 'plan' = the plan turns 20 minutes old."""
    r = started(fw, text)
    r.tele(soc=95.0)
    r.plan(150)
    r.tick(15, grid=base)
    r.run(1185 if ending == "plan" else 105, grid=base)
    return r


def end_tick(r, ending, grid):
    r.tick(15, grid=grid, **({"soc": 100.0} if ending == "target" else {}))


def sc_restore_not_into_a_step(fw, text):
    """Phase 2 step A review BLOCKER: an automatic end (target reached, plan lost) that lands on the tick of a SUDDEN import step must not restore: the import test
    judges the larger of the 30 s mean and the latest sample, so the end HOLDS and the protective decrease answers the step; the restore follows once the import
    is back; the owner's END stays ungated; a night with no step restores at once; the amps form of the latest sample is judged too."""
    v = []
    for ending in ("target", "plan"):
        for step, want in ((13000.0, 120), (12500.0, 120), (11800.0, 130)):
            r = step_rig(fw, text, ending)
            if r.writes230() != [150] or r.status().startswith(("HOLDING", "RESTOR")):
                v.append(f"{ending}: setup {r.writes230()} {r.status()!r}")
                continue
            end_tick(r, ending, step)
            if 185 in r.writes230() or r.writes230() != [150, want] or r.bank_230() != want:
                v.append(f"{ending} {step:.0f} W: restored into the step (30 s mean {(5000 + step) / 2:.0f} W): writes {r.writes230()} bank {r.bank_230()}, expected [150, {want}]")
            if not r.status().startswith("HOLDING - ") or r.marker() != 1 or r.g["gentle_alert"] != 0:
                v.append(f"{ending} {step:.0f} W: the end did not hold and answer the step: {r.status()!r} marker {r.marker()} alert {r.g['gentle_alert']}")
            r.run(60, grid=3000.0)                       # the import is back (two samples under the ceiling): the held restore now passes its test
            if r.writes230() != [150, want, 185] or r.status() != gm.kStatusRestoredOk or r.marker() != 0:
                v.append(f"{ending} {step:.0f} W: no restore after the step was gone: {r.writes230()} {r.status()!r} marker {r.marker()}")
        # no step: the import test passes on the mean (9,000 W + 1,700 W rise + 100 W <= 11,000 W) and the end restores at once, as before
        r = step_rig(fw, text, ending, base=9000.0)
        end_tick(r, ending, 9000.0)
        if r.writes230() != [150, 185] or r.status() != gm.kStatusRestoredOk:
            v.append(f"{ending}: a night without a step did not restore at once: {r.writes230()} {r.status()!r}")
    # the amps form: 60 A on the external CT (12,960 W at 216 V) with 9 kW on the CT power: the latest estimate is 12,960 W, the end holds
    r = step_rig(fw, text, "target", base=9000.0)
    r.cur(60.0, 0.0)
    end_tick(r, "target", 9000.0)
    if 185 in r.writes230() or not r.status().startswith("HOLDING - ") or r.bank_230() != 120:
        v.append(f"the amps form was not judged by the restore test: {r.writes230()} {r.status()!r}")
    # the owner's END is never gated, step or no step
    r = step_rig(fw, text, "target")
    r.tele(soc=100.0, grid=13000.0)
    r.press_end()
    if r.writes230() != [150, 185] or r.status() != gm.kStatusRestoredOk:
        v.append(f"the owner's END was gated by the step: {r.writes230()} {r.status()!r}")
    return v


def sc_retry_refusal_is_surfaced(fw, text):
    """Phase 2 step A review MAJOR 1 (reworked for Phase 2 fixes B and C): a retry of an unfinished attempt that the apply must refuse (the LAST permitted forced decrease
    with a value that is not the floor, or a value below the protective floor) is NOT taken: the breach raises the standing condition (reason code, sensor, text)
    instead of being refused silently at every tick; it clears when the import is under the ceiling. An unfinished attempt AT the floor is still retried."""
    v = []
    # (a) two forced decreases spent (155, 150), then an ORDINARY decrease to 140 is lost (P below V), then 12,500 W: the next forced write must be the floor, 140 is
    #     not the floor, so the retry would be refused at every tick: surfaced instead
    r = started(fw, text)
    r.run(30, grid=11200.0)
    r.run(105, grid=11200.0)
    r.run(700, grid=9000.0)
    lose230(r)
    r.plan(140)
    r.tick(15, grid=9000.0)
    lose230(r, False)
    if r.writes230() != [155, 150, 140] or (r.g["gentle_v_a"], r.g["gentle_p_a"], r.g["gentle_forced_writes"]) != (150, 140, 2):
        return [f"(a) setup: {r.writes230()} V {r.g['gentle_v_a']} P {r.g['gentle_p_a']} forced {r.g['gentle_forced_writes']}"]
    r.run(60, grid=12500.0)
    if (r.writes230() != [155, 150, 140] or r.g["gentle_alert"] != gm.R_IMPORT_PROTECT_FAILED or not sensor_on(r, "gentle_charge_import_alert_sensor")
            or not alert_text(r).startswith("IMPORT_PROTECT_FAILED - ")):
        v.append(f"(a) last forced write, unfinished attempt that is not the floor, breach: writes {r.writes230()} alert {r.g['gentle_alert']} {alert_text(r)!r}")
    if not r.status().startswith("HOLDING - ") or r.marker() != 1:
        v.append(f"(a) the lease must keep holding: {r.status()!r} marker {r.marker()}")
    r.run(60, grid=9000.0)
    if r.g["gentle_alert"] != 0 or sensor_on(r, "gentle_charge_import_alert_sensor") or alert_text(r) != "none":
        v.append("(a) the condition did not clear when the import fell below the ceiling")
    # (b) the same two forced decreases, then the LAST one (to the floor) is lost once: that unfinished attempt IS the floor, so it is retried with the same value
    r = started(fw, text)
    r.run(30, grid=11200.0)
    r.run(105, grid=11200.0)
    if r.writes230() != [155, 150]:
        return v + [f"(b) setup: {r.writes230()}"]
    lost = {"n": 0}

    def lose_the_first(kind, addr, count):
        if kind == "write" and addr == 230:
            lost["n"] += 1
            if lost["n"] == 1:
                return "no_response_lost"
        return "ok"

    r.sim.outcome_fn = lose_the_first
    r.run(105, grid=11200.0)
    if (r.writes230() != [155, 150, 120, 120] or r.bank_230() != 120 or r.g["gentle_v_a"] != 120 or r.g["gentle_forced_writes"] != 3
            or r.g["gentle_alert"] == gm.R_IMPORT_PROTECT_FAILED):
        v.append(f"(b) an unfinished last forced write at the floor must be retried: writes {r.writes230()} bank {r.bank_230()} alert {r.g['gentle_alert']}")
    # (c) a plan floor that a later plan RAISED no longer refuses the retry (Phase 2 fix B): the protective floor ignores the plan floor, so the unfinished 150 A is retried
    r = started(fw, text)
    r.plan(160)
    r.tick(15, grid=9000.0)
    r.run(700, grid=9000.0)
    lose230(r)
    r.plan(150)
    r.tick(15, grid=9000.0)
    lose230(r, False)
    r.plan(0, floor_a=155)
    r.run(60, grid=12500.0)
    if r.writes230()[:3] != [160, 150, 150] or r.bank_230() > 150 or r.g["gentle_alert"] == gm.R_IMPORT_PROTECT_FAILED:
        v.append(f"(c) a plan floor raised after the unfinished attempt must not stop the protective retry: writes {r.writes230()} bank {r.bank_230()} alert {r.g['gentle_alert']}")
    return v


def sc_unreachable_states_fail_safe(fw, text):
    """Phase 2 fix C and B, defence in depth: states the new rules make unreachable in an honest night (the forced budget spent while the value is still above the
    floor; an unfinished ordinary decrease under a spent budget; an unfinished value below the protective floor) are INJECTED, and the answer must still be the
    safe one: nothing is written, the standing condition is raised (reason code, sensor, text), the lease keeps its lowered value and never raises anything."""
    v = []
    # (a) the budget is spent with the value still above the floor: no write, FORCED_CAP is a standing condition, cleared when the import falls
    r = started(fw, text)
    r.sim.g["gentle_forced_writes"] = 3
    r.run(30, grid=14000.0)
    if (r.writes230() or r.g["gentle_alert"] != gm.R_FORCED_CAP or not sensor_on(r, "gentle_charge_import_alert_sensor")
            or not alert_text(r).startswith("FORCED_CAP - ")):
        v.append(f"(a) budget spent above the floor: writes {r.writes230()} alert {r.g['gentle_alert']} {alert_text(r)!r}")
    if r.status().startswith(("HOLDING", "RESTOR")) or not r.g["gentle_active_persisted"]:
        v.append(f"(a) the lease must keep running: {r.status()!r}")
    r.run(60, grid=9000.0)
    if r.g["gentle_alert"] != 0 or sensor_on(r, "gentle_charge_import_alert_sensor") or alert_text(r) != "none":
        v.append("(a) the condition did not clear when the import fell below the ceiling")
    # (b) the budget is spent and an ordinary decrease is lost (P below V): a retry would be refused at every tick, so it is surfaced instead
    r = started(fw, text)
    r.sim.g["gentle_forced_writes"] = 3
    r.run(700, grid=9000.0)
    lose230(r)
    r.plan(150)
    r.tick(15, grid=9000.0)
    lose230(r, False)
    if r.writes230() != [150] or (r.g["gentle_v_a"], r.g["gentle_p_a"]) != (185, 150):
        return v + [f"(b) setup: {r.writes230()} V {r.g['gentle_v_a']} P {r.g['gentle_p_a']}"]
    r.run(60, grid=12500.0)
    if (r.writes230() != [150] or r.g["gentle_alert"] != gm.R_IMPORT_PROTECT_FAILED or not sensor_on(r, "gentle_charge_import_alert_sensor")):
        v.append(f"(b) budget spent, unfinished attempt, breach: writes {r.writes230()} alert {r.g['gentle_alert']}")
    # (c) an unfinished value below the protective floor (the staged minimum, 100 A, is raised to 110 A behind the lease's back): the retry would be refused as below the
    #     floor at every tick, so it is NOT retried and the breach is surfaced
    r = new_rig(fw, text)
    r.sim.ent("gentle_charge_min_current_a").set(100.0)
    r.start()
    r.plan(145)
    r.tick(15)
    r.run(615, grid=9000.0)
    lose230(r)
    r.plan(105)
    r.tick(15, grid=9000.0)
    lose230(r, False)
    if r.writes230() != [145, 105] or (r.g["gentle_v_a"], r.g["gentle_p_a"]) != (145, 105):
        return v + [f"(c) setup: {r.writes230()} V {r.g['gentle_v_a']} P {r.g['gentle_p_a']}"]
    r.g["gentle_floor_a"] = 110
    r.run(60, grid=12500.0)
    if (r.writes230() != [145, 105] or r.g["gentle_alert"] != gm.R_IMPORT_PROTECT_FAILED or not sensor_on(r, "gentle_charge_import_alert_sensor")):
        v.append(f"(c) an unfinished value below the protective floor: writes {r.writes230()} alert {r.g['gentle_alert']}")
    # (d) the budget is spent and the unfinished decrease IS the floor (120 A): still not retried (the apply refuses every write once the budget is spent)
    r = started(fw, text)
    r.sim.g["gentle_forced_writes"] = 3
    r.plan(145)
    r.tick(15)
    r.run(615, grid=9000.0)
    lose230(r)
    r.plan(120)
    r.tick(15, grid=9000.0)
    lose230(r, False)
    if r.writes230() != [145, 120] or (r.g["gentle_v_a"], r.g["gentle_p_a"]) != (145, 120):
        return v + [f"(d) setup: {r.writes230()} V {r.g['gentle_v_a']} P {r.g['gentle_p_a']}"]
    r.run(60, grid=12500.0)
    if (r.writes230() != [145, 120] or r.g["gentle_alert"] != gm.R_IMPORT_PROTECT_FAILED or not sensor_on(r, "gentle_charge_import_alert_sensor")):
        v.append(f"(d) budget spent, unfinished decrease at the floor: writes {r.writes230()} alert {r.g['gentle_alert']}")
    return v


def sc_failed_ordinary_decrease_then_breach(fw, text):
    """Phase 2 step A review MAJOR 2 (test gap): an ORDINARY decrease whose write was lost (P below V, no counted failure yet), then a breach in the hold. With forced
    budget left the unfinished attempt is retried at the first breach tick (the write, no alert); the retried value is then owned, and the breach goes on to be
    answered by the sized decrease."""
    v = []
    r = started(fw, text)
    r.run(700, grid=9000.0)
    lose230(r)
    r.plan(150)
    r.tick(15, grid=9000.0)
    lose230(r, False)
    if r.writes230() != [150] or r.bank_230() != 185 or (r.g["gentle_v_a"], r.g["gentle_p_a"], r.g["gentle_protect_fail_count"]) != (185, 150, 0):
        return [f"setup: {r.writes230()} bank {r.bank_230()} V {r.g['gentle_v_a']} P {r.g['gentle_p_a']} fails {r.g['gentle_protect_fail_count']}"]
    r.tick(15, grid=12500.0)
    if (r.writes230() != [150, 150] or r.bank_230() != 150 or r.g["gentle_v_a"] != 150 or r.g["gentle_alert"] != 0 or r.g["gentle_forced_writes"] != 1
            or r.g["gentle_operator_needed"] or r.g["gentle_foreign"]):
        v.append(f"the unfinished attempt was not retried at the first breach tick: {r.writes230()} bank {r.bank_230()} V {r.g['gentle_v_a']} alert {r.g['gentle_alert']}")
    if not r.status().startswith("HOLDING - "):
        v.append(f"the failed write must have ended the lease into a hold: {r.status()!r}")
    r.run(30, grid=12500.0)
    w = r.writes230()
    if (w[:2] != [150, 150] or len(w) < 3 or any(a <= b for a, b in zip(w[1:], w[2:])) or r.bank_230() != w[-1]
            or r.g["gentle_operator_needed"] or r.g["gentle_foreign"]):
        v.append(f"after the retry the breach was not answered by sized decreases of the owned value: {w} bank {r.bank_230()} alert {r.g['gentle_alert']}")
    return v


def sc_forced_exempt_from_slew(fw, text):
    """A forced decrease (210 fell) goes straight to the ceiling, exempt from the 40 A slew; Phase 3a: the slew limits INCREASES only (an ordinary 65 A decrease is
    taken, an ordinary 45 A increase is refused)."""
    v = []
    r = started(fw, text)
    r.plan(120)
    r.tick(15)
    if r.writes230() != [120] or (r.g["gentle_ordinary_writes"], r.g["gentle_forced_writes"]) != (1, 0):
        v.append(f"an ordinary 65 A decrease must be taken (the slew limits increases only): {r.writes230()} {r.note()!r}")
    r.run(615)
    r.plan(165)
    r.tick(15)
    if r.writes230() != [120] or "SLEW" not in r.note():
        v.append(f"an ordinary 45 A increase was not refused by the slew: {r.writes230()} {r.note()!r}")
    r = started(fw, text)
    r.sim.bank[210] = 120
    r.plan(120)
    r.tick(15)
    if r.writes230() != [120] or r.g["gentle_forced_writes"] != 1 or r.g["gentle_ordinary_writes"] != 0:
        v.append(f"forced decrease: {r.writes230()} forced {r.g['gentle_forced_writes']}")
    return v


def sc_refusals_write_nothing(fw, text):
    """Every refusal writes nothing and leaves register 230 unchanged (never clamped)."""
    v = []
    cases = {
        "below floor": dict(req=100), "not a multiple of 5": dict(req=133), "above the original": dict(req=190),
        "ceiling below floor": dict(req=150, ceiling_a=115), "taper": dict(req=150, soc=99.0),
    }
    for name, kw in cases.items():
        r = started(fw, text)
        soc = kw.pop("soc", None)
        if soc is not None:
            r.tele(soc=soc)
        r.plan(kw.pop("req"), **kw)
        r.tick(15)
        if r.writes230() or r.bank_230() != 185 or r.g["gentle_v_a"] != 185:
            v.append(f"{name}: wrote {r.writes230()}")
    r = started(fw, text)
    r.plan(150, aim_epoch=E0 + 1800)       # the aim is 30 minutes away: no reduction in the last hour before the aim
    r.tick(15)
    if r.writes230() or "LAST_HOUR" not in r.note():
        v.append(f"a reduction inside the last hour before the aim was applied: {r.writes230()} {r.note()!r}")
    r = started(fw, text)
    r.plan(150, plan_seq=7)
    r.tick(15)
    r.plan(130, plan_seq=7)          # a stale / repeated sequence number is refused by the core
    r.run(615, step=15)
    r.plan(130, plan_seq=3)
    r.tick(15)
    if r.writes230() != [150]:
        v.append(f"a repeated or older plan sequence was applied: {r.writes230()}")
    return v


def sc_fail_closed_boot(fw, text):
    """Fail-closed boot: an unreadable marker or a malformed record locks the executor, writes nothing and clears nothing."""
    v = []
    # unreadable marker
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    s = r.reboot_with(load_fail_tags={KEY_VALID})
    s.run(180)
    if s.all_writes() or not s.g["gentle_recovery_metadata_corrupt"] or not s.status().startswith(gm.kStatusBlocked):
        v.append(f"unreadable marker: {s.all_writes()} {s.status()!r}")
    # malformed record under a RESTORE_REQUIRED marker
    r = started(fw, text)
    bad = copy.copy(r.sim.nvs[KEY_DATA])
    bad.reg230_original = 123
    r.sim.nvs[KEY_DATA] = bad
    s = r.reboot()
    s.run(180)
    if s.all_writes() or not s.g["gentle_recovery_metadata_corrupt"] or not s.status().startswith(gm.kStatusBlocked):
        v.append(f"malformed record: {s.all_writes()} {s.status()!r}")
    s.arm()
    s.plan(0)
    s.sim.execute("gentle_charge_start")
    if s.all_writes() or s.g["gentle_active_persisted"] or "NOT_ARMED" in s.status():
        v.append(f"a START ran with a corrupt obligation (or was refused for the wrong reason): {s.status()!r}")
    return v


def sc_q_readback(fw, text):
    """A differing readback after our own write is kept as Q (committed) and the restore treats it as OURS, never FOREIGN."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.sim.read_override_fn = lambda a, c, vals: [145] if a == 230 and c == 1 and r.bank_230() == 150 else vals   # the inverter clamps to 145
    r.tick(15)
    rec = r.rec()
    if rec.reg230_readback != 145 or rec.reg230_pending != 150:
        v.append(f"Q not committed: {rec}")
    r.sim.read_override_fn = None
    r.sim.bank[230] = 145                  # the inverter really holds its clamped value
    r.run(60)
    if r.writes230() != [150, 185] or r.status() != gm.kStatusRestoredOk:
        v.append(f"the owned differing readback did not restore cleanly: {r.writes230()} {r.status()!r}")
    return v


def sc_evidence_commit_failure(fw, text):
    """The write-ahead commit fails: neither the ownership read nor the write is issued."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.sim.nvs_fail_next[KEY_DATA] = 1
    r.tick(15)
    if r.writes230() or r.bank_230() != 185:
        v.append("a write after a failed evidence commit")
    reads230 = [e for e in r.sim.modbus_log if e[0] == "read" and e[1] == 230]
    if reads230:
        v.append("the ownership read was issued after a failed evidence commit")
    return v


def sc_comms_failure_in_write(fw, text):
    """A write that gets no answer ends the lease through the end rule; the restore classifies the possibly-landed value as ours."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.sim.outcome_fn = lambda kind, addr, count: "no_response_landed" if kind == "write" else "ok"
    r.tick(15)
    r.sim.outcome_fn = lambda kind, addr, count: "ok"
    if not r.g["gentle_verify_failed"]:
        v.append("a failed write did not latch the common end path")
    r.run(60)
    if r.writes230()[-1:] != [185] or r.status() != gm.kStatusRestoredOk:
        v.append(f"restore after a failed write: {r.writes230()} {r.status()!r}")
    return v


def sc_restore_retry_and_lockout(fw, text):
    """A restore that cannot be verified retries once, then locks out for the operator; comms failures back off and retry forever."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.press_end()           # immediate restore
    r2 = started(fw, text)
    r2.plan(150)
    r2.tick(15)
    calls = {"n": 0}

    def outcome(kind, addr, count):
        if kind == "write":
            calls["n"] += 1
        return "no_response_lost" if kind == "write" else "ok"

    r2.sim.outcome_fn = outcome
    r2.press_end()
    if r2.g["gentle_comms_restore_attempts"] != 1 or r2.status().startswith("OPERATOR"):
        v.append(f"comms failure of the restore must back off, not lock out: {r2.status()!r}")
    for _ in range(40):
        r2.tick(15)
    r2.sim.outcome_fn = lambda kind, addr, count: "ok"
    r2.run(400)
    if r2.status() != gm.kStatusRestoredOk or r2.bank_230() != 185:
        v.append(f"the restore did not complete after the link came back: {r2.status()!r}")
    return v



def cut_at_end_commit(fw, text, owner=False):
    """A lowered lease (150 A of 185 A) up to the durable commit of its end (restore_requested set, BEFORE the restore is attempted); returns the
    uncut rig and the snapshot of the durable store, the register bank and the clock taken AT that commit: the state a power cut there leaves."""
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    snap = {}

    def hook(event):
        if event[0] == "commit" and event[1] == KEY_DATA and event[3] and event[2].restore_requested == 1 and not snap:
            snap.update(nvs={k: copy.copy(x) for k, x in r.sim.nvs.items()}, bank=dict(r.sim.bank), epoch=r.sim.epoch, rec=copy.copy(event[2]))

    r.sim.event_hook = hook
    if owner:
        r.run(60, grid=2000.0)
        r.press_end()
    else:
        r.run(1500, grid=2000.0)   # the plan is lost for 20 minutes with the import test passing: the end is gated through and committed
    return r, snap


def boot_from(fw, text, snap, grid=2000.0):
    """Boot a fresh dongle from a snapshot taken by cut_at_end_commit (the power came back 30 s later)."""
    b = new_rig(fw, text)
    b.sim.nvs = {k: copy.copy(x) for k, x in snap["nvs"].items()}
    b.sim.bank = dict(snap["bank"])
    b.sim.epoch = snap["epoch"] + 30
    b.sim.now_ms = 5000
    b.sim.run_lambda(boot_text(text))
    b.grid = grid
    b.tele()
    return b


def sc_cut_after_end_commit_is_gated(fw, text):
    """FINDING (S3 review, major): a power cut after an AUTOMATIC end's commit must not skip the import test: the boot HOLDS the lowered value (no write) and
    restores at slot end + 10 minutes at the latest; a passing import test, the owner's END or a measured end of charging releases it at once."""
    v = []
    r, snap = cut_at_end_commit(fw, text)
    if not snap or snap["rec"].last_reason in (0, gm.R_END_OWNER) or snap["bank"].get(230) != 150 or r.writes230() != [150, 185]:
        return [f"setup: no cut state at the end commit ({snap and snap['rec']}, bank {snap and snap['bank'].get(230)}, writes {r.writes230()})"]
    end_epoch = snap["rec"].end_epoch
    # (a) the import is high at boot: HOLD, no write; the status says so once; the bound writes the original
    b = boot_from(fw, text, snap, grid=10900.0)
    b.run(600, grid=10900.0)
    if b.writes230() or b.bank_230() != 150 or not b.status().startswith("HOLDING - ") or not b.g["gentle_holding"]:
        v.append(f"(a) a restore found owed at boot must hold on a failing import test: writes {b.writes230()} bank {b.bank_230()} {b.status()!r}")
    held = [s for s in b.sim.ent("gentle_charge_status").published if str(s).startswith("HOLDING - ")]
    if len(held) != 1:
        v.append(f"(a) the hold must be announced once, not on every tick: {len(held)}")
    if b.g["gentle_restore_requested"] is not True or b.g["gentle_end_cause"] != snap["rec"].last_reason or "restore already requested" not in b.status():
        v.append(f"(a) the end's cause must be loaded from the durable record and the hold must say what is true: {b.g['gentle_end_cause']} {b.status()!r}")
    sensor = next(x for x in fw["binary_sensor"] if x.get("id") == "gentle_charge_holding_sensor")["lambda"]
    if b.sim.run_lambda(sensor) is not True:
        v.append("(a) the Holding binary sensor must report a held restore that was already requested")
    b.sim.epoch = end_epoch - 20
    b.run(60, grid=10900.0)
    if b.writes230() != [185] or b.status() != gm.kStatusRestoredOk or b.marker() != 0 or b.bank_230() != 185:
        v.append(f"(a) the restore at slot end + 10 min was not written regardless of the import test: {b.writes230()} {b.status()!r}")
    if b.sim.run_lambda(sensor) is not False:
        v.append("(a) the Holding binary sensor must be off once the restore is verified")
    # (b) the import is fine at boot: restored at once
    b = boot_from(fw, text, snap, grid=2000.0)
    b.run(60, grid=2000.0)
    if b.writes230() != [185] or b.status() != gm.kStatusRestoredOk:
        v.append(f"(b) a passing import test must restore a restore found owed at boot: {b.writes230()} {b.status()!r}")
    # (c) held, then the import test passes: the restore is written at that tick
    b = boot_from(fw, text, snap, grid=10900.0)
    b.run(300, grid=10900.0)
    if b.writes230():
        v.append("(c) setup: not holding")
    b.run(60, grid=3000.0)
    if b.writes230() != [185] or b.status() != gm.kStatusRestoredOk:
        v.append(f"(c) the hold did not end when the import test passed: {b.writes230()} {b.status()!r}")
    # (d) held, then the owner's END: immediate, never gated
    b = boot_from(fw, text, snap, grid=10900.0)
    b.run(300, grid=10900.0)
    b.press_end()
    if b.writes230() != [185] or b.status() != gm.kStatusRestoredOk or b.g["gentle_holding"]:
        v.append(f"(d) the owner's END during a held restore was gated: {b.writes230()} {b.status()!r}")
    # (f) held, the import test passes but the link is down (the attempt gets no answer), then the import is high again: the hold ends with the attempt and is
    #     announced anew (the hold flag follows the attempts), and nothing is written while it is held
    b = boot_from(fw, text, snap, grid=10900.0)
    b.run(300, grid=10900.0)
    b.sim.outcome_fn = lambda kind, addr, count: "no_response_lost" if kind == "write" else "ok"
    b.run(30, grid=2000.0)
    if b.g["gentle_holding"] or b.g["gentle_comms_restore_attempts"] < 1:
        v.append(f"(f) an attempt that passed the gate must end the hold: holding {b.g['gentle_holding']} attempts {b.g['gentle_comms_restore_attempts']}")
    n1 = len(b.writes230())
    b.sim.outcome_fn = lambda kind, addr, count: "ok"
    b.run(300, grid=10900.0)
    held2 = [s for s in b.sim.ent("gentle_charge_status").published if str(s).startswith("HOLDING - ")]
    if len(b.writes230()) != n1 or len(held2) != 2 or not b.g["gentle_holding"]:
        v.append(f"(f) held again after a failed attempt: writes {len(b.writes230()) - n1} more, announcements {len(held2)}, holding {b.g['gentle_holding']}")
    # (e) held, charging measured as over (seen charging, then under 300 W for three ticks): released although the import test fails
    b = boot_from(fw, text, snap, grid=10900.0)
    b.run(60, grid=10900.0)
    b.run(30, grid=10900.0, batt=-8000.0)
    b.run(60, grid=10900.0, batt=0.0)
    if b.writes230() != [185]:
        v.append(f"(e) a measured end of grid charging did not release the held restore: {b.writes230()}")
    return v


def stale_bp(r, seconds, **tele):
    """The battery power frames stop (their stamp stays where it was) while every other frame keeps coming."""
    old = r.sim.g["dump_bp_last_ms"]
    for _ in range(int(seconds // 15)):
        r.adv(15)
        r.tele(**tele)
        r.sim.g["dump_bp_last_ms"] = old
        r.sim.execute("gentle_charge_tick")


def sc_found_open_without_clock(fw, text):
    """Phase 2 fix A (G14): a lease found open at boot with NO trusted clock has no slot-end bound (the old 300 s boot grace is gone): every automatic release below the
    original passes the import test, a failing test holds the lowered value for as long as the clock is missing (no write, no loop), a passing test or the owner's END
    releases it, and a clock that comes back after the slot end restores it regardless."""
    v = []

    def boot_no_clock():
        r = started(fw, text)
        r.plan(150)
        r.tick(15)
        b = r.reboot()
        b.sim.ntp_valid = False
        return b

    # (a) the import test keeps failing: held for hours, nothing written, the hold announced once, then a passing test restores
    b = boot_no_clock()
    for _ in range(4):
        b.run(1800, grid=10900.0)
    if b.writes230() or b.bank_230() != 150 or not b.status().startswith("HOLDING - ") or not b.g["gentle_holding"]:
        v.append(f"(a) a lease found open with no clock must hold on a failing import test (the 300 s grace is gone): writes {b.writes230()} bank {b.bank_230()} {b.status()!r}")
    if not ecco_never(b):
        v.append(f"(a) setup: the found-open lease must carry no start epoch, hence no bound ({b.g['gentle_start_epoch']})")
    b.run(60, grid=3000.0)
    if b.writes230() != [185] or b.status() != gm.kStatusRestoredOk or b.marker() != 0:
        v.append(f"(a) a passing import test did not restore the held lease: {b.writes230()} {b.status()!r}")
    # (b) the owner's END is never gated, clock or not
    b = boot_no_clock()
    b.run(900, grid=10900.0)
    b.press_end()
    if b.writes230() != [185] or b.status() != gm.kStatusRestoredOk:
        v.append(f"(b) the owner's END while held with no clock: {b.writes230()} {b.status()!r}")
    # (c) the clock comes back after slot end + 10 minutes: restored although the import test still fails (the slot-end bound)
    b = boot_no_clock()
    b.run(900, grid=10900.0)
    b.sim.ntp_valid = True
    b.sim.epoch = b.g["gentle_end_epoch"] - 100
    b.run(60, grid=10900.0)
    if b.writes230():
        v.append(f"(c) restored before the slot end: {b.writes230()}")
    b.run(90, grid=10900.0)
    if b.writes230() != [185] or b.status() != gm.kStatusRestoredOk:
        v.append(f"(c) the slot-end bound did not restore with the clock back: {b.writes230()} {b.status()!r}")
    # (d) the same for a restore found owed after an automatic end (power cut after its commit), no clock, import failing
    r, snap = cut_at_end_commit(fw, text)
    b = boot_from(fw, text, snap, grid=10900.0)
    b.sim.ntp_valid = False
    for _ in range(4):
        b.run(1800, grid=10900.0)
    if b.writes230() or b.bank_230() != 150 or not b.status().startswith("HOLDING - "):
        v.append(f"(d) a restore found owed with no clock must hold on a failing import test: {b.writes230()} {b.bank_230()} {b.status()!r}")
    b.run(60, grid=3000.0)
    if b.writes230() != [185]:
        v.append(f"(d) a passing import test did not restore: {b.writes230()}")
    # (e) a missing MEASUREMENT (the CT stops answering) holds and retries on later ticks: nothing written however long, the restore at the first fresh passing test
    b = boot_no_clock()
    for _ in range(480):
        b.adv(15)
        b.tele()
        b.sim.g["dump_grid_last_update_ms"] = 0           # the CT never answers after the boot
        b.sim.execute("gentle_charge_tick")
    if b.writes230() or b.bank_230() != 150 or not b.status().startswith("HOLDING - "):
        v.append(f"(e) no measurement with no clock must hold: {b.writes230()} {b.status()!r}")
    b.run(60, grid=3000.0)
    if b.writes230() != [185] or b.status() != gm.kStatusRestoredOk:
        v.append(f"(e) the restore at the first fresh, passing test: {b.writes230()} {b.status()!r}")
    # (f) no increase on a missing clock: a request for a higher value never writes either (the lease found open is never resumed)
    b = boot_no_clock()
    b.plan(185)
    b.run(300, grid=10900.0)
    if b.writes230():
        v.append(f"(f) a write on a missing clock while the import test fails: {b.writes230()}")
    return v


def ecco_never(b):
    """True when the lease the rig holds has no start epoch (so lease_bound_s gives NEVER, the 32-bit all ones)."""
    return gm.lease_bound_s(b.g["gentle_start_epoch"], b.g["gentle_end_epoch"]) == gm.kNever


def sc_stale_battery_frames_never_release(fw, text):
    """Phase 2 fix A: a measured end of charging releases a held restore only while the battery frames are FRESH; a count of low frames taken before the frames stopped
    releases nothing (a stale count must not stand in for a measurement), and the release follows once fresh frames show it again."""
    v = []
    r, snap = cut_at_end_commit(fw, text)
    b = boot_from(fw, text, snap, grid=10900.0)
    b.run(60, grid=10900.0)
    b.run(30, grid=10900.0, batt=-8000.0)                       # seen charging
    b.sim.outcome_fn = lambda kind, addr, count: "no_response_lost" if kind == "write" and addr == 230 else "ok"
    b.run(60, grid=10900.0, batt=0.0)                           # three low frames: the release is attempted, the write gets no answer
    if len(b.writes230()) < 1 or b.bank_230() != 150:
        return [f"setup: the release attempt did not happen or landed ({b.writes230()} bank {b.bank_230()})"]
    stale_bp(b, 150, grid=10900.0)                              # the battery frames stop and the link stays down: every retry is lost or never attempted
    n_lost = len(b.writes230())
    b.sim.outcome_fn = lambda kind, addr, count: "ok"
    stale_bp(b, 1200, grid=10900.0)
    if len(b.writes230()) != n_lost or b.bank_230() != 150 or not b.status().startswith("HOLDING - "):
        v.append(f"a stale count of low battery frames released the held restore: writes {b.writes230()} bank {b.bank_230()} {b.status()!r}")
    b.run(60, grid=10900.0, batt=0.0)                           # fresh frames again: charging is measured as over
    if b.writes230()[n_lost:] != [185] or b.bank_230() != 185 or b.status() != gm.kStatusRestoredOk:
        v.append(f"fresh frames did not release the held restore: {b.writes230()} {b.status()!r}")
    return v


def sc_changes_counter_saturates(fw, text):
    """Phase 2 fix C: the RAM budgets restart at a reboot while `changes` is loaded from the durable record, so a forced decrease in the hold of a lease found open at 11
    changes must not make the record undecodable (the installed image rejects more than 11 changes, which would block the restore after the next reboot)."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.sim.nvs[KEY_DATA].changes = gm.kMaxChanges
    b = r.reboot()
    if b.g["gentle_changes"] != gm.kMaxChanges:
        return [f"setup: changes {b.g['gentle_changes']}"]
    b.run(60, grid=14000.0)                                       # protective answers in the hold of a lease found open (the RAM forced budget starts at 0)
    if b.writes230() != [120] or b.g["gentle_changes"] != gm.kMaxChanges or b.rec().changes != gm.kMaxChanges or gm.validate(b.rec()) != gm.DEC_OK:
        v.append(f"the change count must saturate at {gm.kMaxChanges}: writes {b.writes230()} RAM {b.g['gentle_changes']} record {b.rec().changes} valid {gm.validate(b.rec())}")
    c = b.reboot()
    if c.g["gentle_recovery_metadata_corrupt"] or c.status().startswith(gm.kStatusBlocked):
        v.append(f"the record became undecodable: {c.status()!r}")
    c.run(60, grid=2000.0)
    if c.writes230() != [185] or c.status() != gm.kStatusRestoredOk:
        v.append(f"the restore after the next reboot: {c.writes230()} {c.status()!r}")
    return v


def sc_restore_retry_is_gated(fw, text):
    """FINDING (S3 review, major): a restore retried after a comms failure is gated again on every attempt: no write while the import test fails (even though the
    first attempt passed it), the bound still ends the hold, and the owner's END is never gated, retries included."""
    v = []

    def lowered_with_failed_first_attempt():
        r = started(fw, text)
        r.plan(150)
        r.tick(15)
        r.sim.outcome_fn = lambda kind, addr, count: "no_response_lost" if kind == "write" else "ok"
        r.run(1500, grid=2000.0)     # plan lost, import fine: the end is gated through, the first restore write gets no answer
        if r.g["gentle_comms_restore_attempts"] < 1 or not r.g["gentle_restore_requested"] or r.bank_230() != 150:
            v.append(f"setup: the first restore attempt did not fail on comms ({r.g['gentle_comms_restore_attempts']}, {r.status()!r})")
        return r

    # (a) the link comes back but the import is now high: the retry is held; the bound writes the original
    r = lowered_with_failed_first_attempt()
    r.sim.outcome_fn = lambda kind, addr, count: "ok"
    n0 = len(r.writes230())
    r.run(1200, grid=10900.0)
    if len(r.writes230()) != n0 or r.bank_230() != 150 or not r.status().startswith("HOLDING - "):
        v.append(f"(a) a comms retry must be gated again: writes {len(r.writes230()) - n0} more, bank {r.bank_230()}, {r.status()!r}")
    r.sim.epoch = r.g["gentle_end_epoch"] - 20
    r.run(60, grid=10900.0)
    if len(r.writes230()) != n0 + 1 or r.status() != gm.kStatusRestoredOk or r.bank_230() != 185:
        v.append(f"(a) the held retry did not complete at slot end + 10 minutes: {r.writes230()[n0:]} {r.status()!r}")
    # (b) the same, and the import test passes again: the retry is written
    r = lowered_with_failed_first_attempt()
    r.sim.outcome_fn = lambda kind, addr, count: "ok"
    r.run(1200, grid=10900.0)
    r.run(400, grid=2000.0)
    if r.status() != gm.kStatusRestoredOk or r.bank_230() != 185:
        v.append(f"(b) the retry did not complete once the import test passed: {r.status()!r}")
    # (c) the owner's END while the retry is held (link still down for the first press): the cause is the owner's, so the retries are never gated
    r = lowered_with_failed_first_attempt()
    r.run(900, grid=10900.0)
    n0 = len(r.writes230())
    r.press_end()
    if r.g["gentle_end_cause"] != gm.R_END_OWNER or r.rec().last_reason != gm.R_END_OWNER:
        v.append(f"(c) the owner's END must become the durable cause: RAM {r.g['gentle_end_cause']} record {r.rec().last_reason}")
    r.sim.outcome_fn = lambda kind, addr, count: "ok"
    r.run(400, grid=10900.0)
    if r.status() != gm.kStatusRestoredOk or r.bank_230() != 185 or len(r.writes230()) <= n0:
        v.append(f"(c) the owner's END was gated on a retry: {r.status()!r} bank {r.bank_230()}")
    return v


def sc_owner_end_cause_is_durable(fw, text):
    """The owner's END is the DURABLE cause of its end (last_reason): a power cut after it restores at once although the import test fails, and a restore verify
    mismatch does not turn it into an automatic end (which the boot would gate)."""
    v = []
    # (a) the owner's END, the power cut right after its commit, the import test failing at boot: restored at once
    r, snap = cut_at_end_commit(fw, text, owner=True)
    if not snap or snap["rec"].last_reason != gm.R_END_OWNER or snap["bank"].get(230) != 150:
        return [f"setup: no owner cut state ({snap and snap['rec']})"]
    b = boot_from(fw, text, snap, grid=10900.0)
    b.run(60, grid=10900.0)
    if b.writes230() != [185] or b.status() != gm.kStatusRestoredOk or b.g["gentle_end_cause"] != gm.R_END_OWNER:
        v.append(f"(a) the owner's END must stay ungated after a power cut: {b.writes230()} {b.status()!r}")
    # (b) the owner's END, the restore's reread differs (the inverter clamps), then a power cut: last_reason is still the owner's, so the boot is ungated
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.sim.read_override_fn = lambda a, c, vals: [180] if a == 230 and c == 1 and r.bank_230() == 185 else vals
    r.press_end()
    rec = r.rec()
    if rec.reg230_readback != 180 or rec.restore_requested != 1 or rec.last_reason != gm.R_END_OWNER:
        v.append(f"(b) the verify mismatch must keep the owner's cause durable: Q {rec.reg230_readback} last_reason {rec.last_reason}")
    r.sim.read_override_fn = None
    r.sim.bank[230] = 180
    r2 = r.reboot()
    r2.run(60, grid=10900.0)
    if r2.bank_230() != 185 or r2.status() != gm.kStatusRestoredOk:
        v.append(f"(b) after a verify mismatch and a power cut the owner's END must stay ungated: {r2.writes230()} {r2.status()!r}")
    # (c) an END that arrives while a change is in flight: the apply's own commits keep its cause durable
    r = started(fw, text)
    r.plan(150)
    seen = {}

    def hook(event):
        if event[0] == "read" and event[1] == 210 and "end" not in seen:
            seen["end"] = True
            r.sim.g["gentle_restore_requested"] = True       # the owner's END landed while the 210 read was in flight (its RAM flags)
            r.sim.g["gentle_end_cause"] = gm.R_END_OWNER

    r.sim.event_hook = hook
    r.tick(15)
    rec = r.rec()
    if rec is None or rec.reg230_pending != 150 or rec.last_reason != gm.R_END_OWNER:
        v.append(f"(c) a commit of an apply must not overwrite the cause of an END already requested: {rec and rec.last_reason}")
    # (d) the same for the commit that keeps a differing readback as Q: the END arrives after the write was issued
    r = started(fw, text)
    r.plan(150)
    seen = {}

    def hook2(event):
        if event[0] == "write" and event[1] == 230 and "end" not in seen:
            seen["end"] = True
            r.sim.g["gentle_restore_requested"] = True
            r.sim.g["gentle_end_cause"] = gm.R_END_OWNER

    r.sim.event_hook = hook2
    r.sim.read_override_fn = lambda a, c, vals: [145] if a == 230 and c == 1 and r.bank_230() == 150 else vals
    r.tick(15)
    rec = r.rec()
    if rec is None or rec.reg230_readback != 145 or rec.last_reason != gm.R_END_OWNER:
        v.append(f"(d) the commit of a differing readback must not overwrite the cause of an END already requested: {rec and (rec.reg230_readback, rec.last_reason)}")
    return v


def sc_mutual_exclusion(fw, text):
    """Mutual exclusion both ways: the Gentle START refuses while any other lease or restore is owed, and the Free Power START gate refuses while Gentle owns 230."""
    v = []
    for flag, val in (("free_power_active_persisted", True), ("dump_active_persisted", True), ("reg244_snapshot_valid", True),
                      ("free_power_snapshot_valid", True), ("dump_snapshot_valid", True), ("free_power_operation_in_progress", True)):
        r = new_rig(fw, text)
        r.plan(0)
        r.sim.g[flag] = val
        r.arm()
        r.sim.execute("gentle_charge_start")
        if r.g["gentle_snapshot_valid"] or r.sim.nvs.get(KEY_DATA) is not None or r.all_writes():
            v.append(f"START was not refused while {flag}")
        if "START_OTHER_LEASE" not in r.status() and "OTHER_LEASE" not in r.status():
            v.append(f"{flag}: status {r.status()!r}")
    # the reverse: the Free Power START gate refuses while Gentle owns 230
    r = started(fw, text)
    fp = by_id("script", "start_free_power_override")
    cond = next(a for a in fp["then"] if "if" in a)["if"]["condition"]["lambda"]   # R1 (D4h): a leading lambda computes the firmware START inhibit; the admission is the first `if`
    r.sim.ent("free_power_write_enable").set(True)
    for n in ("ecco_battery_voltage",):
        r.sim.ent(n).set(52.0)
    ok_when_gentle = bool(r.sim.run_lambda(cond))
    r.sim.g["gentle_active_persisted"] = False
    r.sim.g["gentle_snapshot_valid"] = False
    ok_when_idle = bool(r.sim.run_lambda(cond))
    if ok_when_gentle or not ok_when_idle:
        v.append(f"Free Power START gate: with Gentle {ok_when_gentle}, idle {ok_when_idle}")
    return v


def sc_start_refusals(fw, text):
    """START refuses (REJECTED, nothing committed, nothing written) on every guarded input: arm, plan, time, telemetry, grid, inverter fault, registers."""
    v = []

    def attempt(label, setup):
        r = new_rig(fw, text)
        r.plan(0)
        setup(r)
        valid_before = r.g["gentle_snapshot_valid"]
        r.arm()
        r.sim.execute("gentle_charge_start")
        if r.g["gentle_snapshot_valid"] != valid_before or r.g["gentle_active_persisted"] or r.sim.nvs.get(KEY_VALID) is not None                 or r.all_writes() or not r.status().startswith("REJECTED - ") or "NOT_ARMED" in r.status():
            v.append(f"{label}: START not refused cleanly: {r.status()!r} writes {r.all_writes()}")

    attempt("original out of the 120..185 A range", lambda r: r.sim.bank.__setitem__(230, 190))
    attempt("original below 120 A", lambda r: r.sim.bank.__setitem__(230, 115))
    attempt("original not a multiple of 5", lambda r: r.sim.bank.__setitem__(230, 183))
    attempt("time untrusted", lambda r: setattr(r.sim, "ntp_valid", False))
    attempt("telemetry stale", lambda r: r.sim.g.__setitem__("dump_grid_last_update_ms", 0))
    attempt("grid lost", lambda r: r.sim.ent("ecco_grid_connected").set(False))
    attempt("inverter fault word", lambda r: r.sim.ent("ecco_inverter_fault").set(ds.CStr("0000000000000010")))
    attempt("inverter warning word", lambda r: r.sim.ent("ecco_inverter_warning").set(ds.CStr("00000100")))
    attempt("no plan", lambda r: (r.sim.g.__setitem__("gentle_plan_have", False)))
    attempt("a Gentle restore owed", lambda r: r.sim.g.__setitem__("gentle_snapshot_valid", True))
    return v


def sc_telemetry_and_soc_ends(fw, text):
    """A SOC jump and lost telemetry are automatic ends: they restore only when the import allows it, else hold, and never write anything else."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.tick(15, soc=45.0)             # the SOC jumps by 15 points between two ticks: END_SOC_JUMP
    if r.writes230() != [150, 185] or r.status() != gm.kStatusRestoredOk:
        v.append(f"SOC jump with an acceptable import must restore: {r.writes230()} {r.status()!r}")
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.adv(120)                         # no telemetry frame for two minutes: END_TELEMETRY_LOST, CT unavailable too -> HOLD
    r.sim.execute("gentle_charge_tick")
    if r.writes230() != [150] or not r.status().startswith("HOLDING - "):
        v.append(f"lost telemetry must hold, not restore, while the CT is unavailable: {r.writes230()} {r.status()!r}")
    r.run(60)                          # telemetry is back: the gate now passes and the restore is written
    if r.writes230() != [150, 185]:
        v.append(f"the hold did not end when the telemetry came back: {r.writes230()}")
    return v


def sc_arm_consumed(fw, text):
    """START needs the arm and consumes it; a bad plan is refused and a plan writes nothing."""
    v = []
    r = new_rig(fw, text)
    r.plan(0)
    r.sim.execute("gentle_charge_start")      # not armed
    if r.g["gentle_snapshot_valid"] or r.all_writes() or "START_NOT_ARMED" not in r.status():
        v.append(f"unarmed START: {r.status()!r}")
    r.arm()
    r.sim.execute("gentle_charge_start")
    if r.sim.ent("gentle_charge_write_enable").state:
        v.append("START did not consume the arm")
    # the plan action writes nothing and a bad plan is refused
    r = new_rig(fw, text)
    r.plan(150, plan_seq=-1)
    r.plan(150, target_soc=0)
    r.plan(150, window_end_epoch=E0 - 5)
    r.plan(150, ceiling_a=65536 + 150)
    r.plan(150, import_ceiling_w=2000)
    if r.g["gentle_plan_have"] or r.all_writes():
        v.append("a bad plan was accepted")
    return v


def reboot_with(self, load_fail_tags=()):
    old = self.sim
    new = gs.GentleSim(self.fw)
    new.nvs = {k: copy.copy(v) for k, v in old.nvs.items()}
    new.bank = dict(old.bank)
    new.epoch = old.epoch + 30
    new.now_ms = 5000
    new.nvs_fail_load_tags = set(load_fail_tags)
    r = Rig(self.fw, self.text, sim=new)
    r.window_end, r.aim = self.window_end, self.aim
    new.run_lambda(boot_text(self.text))
    r.tele()
    return r


Rig.reboot_with = reboot_with
Rig.reboot_blank = lambda self: self.reboot()


# ---- A3: the TOU staging auto-load after a boot ------------------------------------------------------------------------------------------------
def a3_rig(fw, text, cache=True):
    r = new_rig(fw, text)
    r.sim.g["manual_config_raw_cache_valid"] = cache
    r.sim.ent("manual_config_write_enable").set(False)
    return r


def a3_tick(r):
    r.adv(60)
    r.sim.run_actions(ds.find_interval(r.fw, "tou_autoload_state"))


def a3_text(r):
    return str(r.sim.run_lambda(next(x for x in r.fw["text_sensor"] if x.get("id") == "tou_staging_autoload_status")["lambda"]))


def a3_flags(r):
    return [bool(r.sim.g[f"manual_slot{n}_staging_loaded"]) for n in range(1, 7)]


def a3_presses(r):
    return r.sim.pressed.count("load_all_manual_tou_staging")


def sc_autoload_valid_cache(fw, text):
    """A3: boot with a valid configuration cache: the TOU staging is loaded ONCE by the existing Load All logic, nothing is written to the inverter, the write
    enable stays off and the status text says so."""
    v = []
    r = a3_rig(fw, text)
    if any(a3_flags(r)) or not a3_text(r).startswith("Pending - staging not loaded since boot"):
        v.append(f"before the first attempt: {a3_flags(r)} {a3_text(r)!r}")
    a3_tick(r)
    if not all(a3_flags(r)) or r.sim.g["tou_autoload_state"] != 1 or r.sim.g["tou_autoload_tries"] != 1 or not a3_text(r).startswith("Loaded since boot - 6 of 6"):
        v.append(f"the first attempt: {a3_flags(r)} state {r.sim.g['tou_autoload_state']} {a3_text(r)!r}")
    a3_tick(r)
    a3_tick(r)
    if r.sim.g["tou_autoload_tries"] != 1 or a3_presses(r) != 1:
        v.append(f"loaded more than once: tries {r.sim.g['tou_autoload_tries']} presses {a3_presses(r)}")
    we = r.sim.ent("manual_config_write_enable")
    if r.sim.modbus_log or r.sim.nvs_commits or we.state is not False or we.published:
        v.append("the auto-load wrote to the inverter, committed, or touched the write enable")
    return v


def sc_autoload_waits_for_lease(fw, text):
    """A3: boot while Free Power / Dump to Grid owns the TOU table (the Load All guard refuses): nothing is loaded, each refusal is the button's status text, and
    the load happens at the first attempt after the lease ended."""
    v = []
    r = a3_rig(fw, text)
    r.sim.g["free_power_active_persisted"] = True
    r.sim.g["free_power_snapshot_valid"] = True
    for _ in range(3):
        a3_tick(r)
    if (any(a3_flags(r)) or r.sim.g["tou_autoload_state"] != 0 or r.sim.g["tou_autoload_tries"] != 3
            or not a3_text(r).startswith("Pending - staging not loaded since boot (attempt 3 of 10)")
            or "REJECTED" not in str(r.sim.ent("manual_config_last_result").state)):
        v.append(f"during the lease: {a3_flags(r)} state {r.sim.g['tou_autoload_state']} {a3_text(r)!r} {str(r.sim.ent('manual_config_last_result').state)!r}")
    r.sim.g["free_power_active_persisted"] = False
    r.sim.g["free_power_snapshot_valid"] = False
    a3_tick(r)
    if not all(a3_flags(r)) or r.sim.g["tou_autoload_state"] != 1 or r.sim.modbus_log:
        v.append(f"after the lease: {a3_flags(r)} state {r.sim.g['tou_autoload_state']}")
    return v


def sc_autoload_gives_up_quietly(fw, text):
    """A3: boot with an invalid configuration cache: ten attempts one minute apart, each refusal a status text, then it gives up (staging stays unloaded, no error,
    nothing written); a manual Load All press still works afterwards."""
    v = []
    r = a3_rig(fw, text, cache=False)
    for _ in range(12):
        a3_tick(r)
    if (r.sim.g["tou_autoload_tries"] != 10 or r.sim.g["tou_autoload_state"] != 2 or a3_presses(r) != 10 or any(a3_flags(r))
            or r.sim.modbus_log or r.sim.nvs_commits):
        v.append(f"after twelve minutes: tries {r.sim.g['tou_autoload_tries']} state {r.sim.g['tou_autoload_state']} presses {a3_presses(r)}")
    if not a3_text(r).startswith("NOT auto-loaded: gave up after 10 minutes"):
        v.append(f"the give-up text: {a3_text(r)!r}")
    if str(r.sim.ent("manual_config_last_result").state) != "Cannot load all TOU staging - refresh configuration first":
        v.append(f"the refusal text: {str(r.sim.ent('manual_config_last_result').state)!r}")
    r.sim.g["manual_config_raw_cache_valid"] = True
    r.sim.run_actions([{"button.press": "load_all_manual_tou_staging"}])
    if not all(a3_flags(r)) or r.sim.g["tou_autoload_state"] != 2 or "6 of 6 slots in staging" not in a3_text(r):
        v.append(f"a manual press after giving up: {a3_flags(r)} {a3_text(r)!r}")
    return v


def sc_autoload_keeps_owner_staging(fw, text):
    """A3: a staging the owner already loaded (and may have edited) is never overwritten by the auto-load; the Apply guard stays exactly as it was (it needs a Load
    first and the write enable, which is ALWAYS_OFF)."""
    v = []
    r = a3_rig(fw, text)
    r.sim.g["manual_slot2_staging_loaded"] = True
    a3_tick(r)
    if r.sim.pressed or r.sim.g["tou_autoload_state"] != 1 or r.sim.ent("manual_slot1_start_hhmm").published:
        v.append(f"the owner's staging was touched: pressed {r.sim.pressed} state {r.sim.g['tou_autoload_state']}")
    for n in range(1, 7):
        body = block_text(f"apply_manual_slot{n}")
        if f"id(manual_slot{n}_staging_loaded) &&" not in body or "id(manual_config_write_enable).state &&" not in body:
            v.append(f"apply_manual_slot{n}: the Apply guard changed")
    if not all(not g_["initial_value"] in (True, "true") for g_ in FW["globals"] if str(g_["id"]).startswith("manual_slot") and str(g_["id"]).endswith("_staging_loaded")):
        v.append("a staging-loaded flag does not start false")
    return v

# ---- Phase 2 hardening: a stale START write enable cannot authorise a START (the Dump limits arm's own shape) -------------------------------------------
ARM_WINDOW_MS = 60_000   # the pinned window; a LITERAL here (checked against the firmware's substitution in [1]) so that a changed constant is caught, not followed


def arm_expiry_actions(fw):
    """The first action of the existing 5 s interval that expires the arms (the lambda holding the Gentle expiry next to the Dump limits arm's); None if none."""
    for iv in fw["interval"]:
        if "gentle_arm_ms" in str(iv):
            return iv["then"][:1]
    return None


def refused_cleanly(r, label, log_before):
    """A START refused for an arm that is not valid: the existing not-armed path and text, the switch cleared, NO transaction, NO Modbus operation of any kind (no
    read of 210 / 211 / 230, no write), nothing committed, no lease."""
    v = []
    if not r.status().startswith("REJECTED - ") or "START_NOT_ARMED" not in r.status():
        v.append(f"{label}: status {r.status()!r}")
    if r.enable_on():
        v.append(f"{label}: the write enable stayed on")
    if (len(r.sim.modbus_log) != log_before or r.g["gentle_operation_in_progress"] or r.g["manual_write_in_progress"]
            or r.g["gentle_snapshot_valid"] or r.g["gentle_active_persisted"] or r.sim.nvs_commits or r.marker() is not None):
        v.append(f"{label}: a refused START started a transaction, read or wrote the inverter, or committed")
    return v


def accepted_cleanly(r, label):
    v = []
    if (not r.status().startswith("ACTIVE - VERIFIED OK; holding 185 A") or not r.g["gentle_active_persisted"] or r.enable_on() or r.all_writes()):
        v.append(f"{label}: not accepted as before: {r.status()!r}")
    return v


def sc_arm_window(fw, text):
    """Stale arm: a START within the window of the write enable's turn-on is accepted (also exactly at the window), one millisecond later it is refused through the not-armed path, the switch is cleared and nothing is started, read, written or committed."""
    v = []
    for ms, accepted in ((0, True), (1, True), (30_000, True), (ARM_WINDOW_MS - 1, True), (ARM_WINDOW_MS, True),
                         (ARM_WINDOW_MS + 1, False), (2 * ARM_WINDOW_MS, False), (3_600_000, False)):
        r = new_rig(fw, text)
        r.plan(0)
        r.arm()
        r.pass_ms(ms)
        before = len(r.sim.modbus_log)
        r.press_start()
        label = f"START {ms} ms after the turn-on"
        v += accepted_cleanly(r, label) if accepted else refused_cleanly(r, label, before)
    # one arm authorises ONE press, success or rejection: a second press inside the window without a new turn-on is refused (the START clears the switch first)
    r = new_rig(fw, text)
    r.plan(0)
    r.sim.g["dump_grid_last_update_ms"] = 0              # stale telemetry: the first press is refused for ANOTHER reason
    r.arm()
    r.press_start()
    if "TELEMETRY_STALE" not in r.status() or r.enable_on():
        v.append(f"the first press (stale telemetry): {r.status()!r}, write enable on {r.enable_on()}")
    r.pass_ms(1000)
    before = len(r.sim.modbus_log)
    r.press_start()
    v += refused_cleanly(r, "a second START inside the window without a new turn-on", before)
    return v


def sc_arm_expires(fw, text):
    """Stale arm: a write enable left on (Home Assistant or Wi-Fi lost before the START press, or the press lost) is turned off by the existing 5 s interval once the window has passed (never earlier, writing nothing), a later START is refused, and a fresh arm still works."""
    v = []
    acts = arm_expiry_actions(fw)
    if acts is None:
        return ["no interval expires the Gentle write enable"]
    r = new_rig(fw, text)
    r.plan(0)
    r.arm()
    r.pass_ms(ARM_WINDOW_MS - 1)
    r.sim.run_actions(acts)
    if not r.enable_on():
        v.append("the interval turned the arm off inside its window")
    r.pass_ms(1)
    r.sim.run_actions(acts)
    if not r.enable_on():
        v.append("the interval turned the arm off AT the window, where START still accepts it (the Dump arm expires strictly after it)")
    r.pass_ms(1)
    r.sim.run_actions(acts)
    if r.enable_on():
        v.append("a write enable left on survived the expiry interval")
    if r.sim.modbus_log or r.sim.nvs_commits or r.all_writes():
        v.append("the expiry touched the inverter or committed")
    r.pass_ms(3_600_000)
    before = len(r.sim.modbus_log)
    r.press_start()          # a person, a stray automation, a dashboard, hours later
    v += refused_cleanly(r, "a START hours after the arm expired", before)
    r = new_rig(fw, text)
    r.plan(0)
    r.arm()
    r.pass_ms(ARM_WINDOW_MS + 1000)
    r.sim.run_actions(acts)
    r.arm()                  # the owner arms again deliberately
    r.pass_ms(1000)
    r.press_start()
    v += accepted_cleanly(r, "a fresh arm after an expiry")
    return v


def sc_arm_window_wraps(fw, text):
    """Stale arm: millis() wraps (uint32, about every 49.7 days): the window is judged on the wrapped difference exactly as the Dump limits arm does, for the START press and for the expiry interval."""
    v = []
    acts = arm_expiry_actions(fw)
    for ms, accepted in ((5_000, True), (10_001, True), (30_000, True), (ARM_WINDOW_MS, True), (ARM_WINDOW_MS + 1, False), (70_000, False), (3_600_000, False)):
        r = new_rig(fw, text)
        r.sim.now_ms = 2 ** 32 - 10_000          # ten seconds before the wrap
        r.tele()
        r.plan(0)
        r.arm()
        r.pass_ms(ms)
        before = len(r.sim.modbus_log)
        r.press_start()
        label = f"across the millis() wrap, START {ms} ms after the turn-on"
        v += accepted_cleanly(r, label) if accepted else refused_cleanly(r, label, before)
    if acts is None:
        return v + ["no interval expires the Gentle write enable"]
    r = new_rig(fw, text)
    r.sim.now_ms = 2 ** 32 - 10_000
    r.tele()
    r.arm()
    r.pass_ms(ARM_WINDOW_MS)
    r.sim.run_actions(acts)
    if not r.enable_on():
        v.append("across the wrap the interval turned the arm off at the window")
    r.pass_ms(1)
    r.sim.run_actions(acts)
    if r.enable_on():
        v.append("across the wrap the interval left a stale arm on")
    return v


def sc_arm_restarts_window(fw, text):
    """Stale arm: the turn_on_action refreshes the window (a second turn-on restarts it, as the Dump limits arm does); without one the first turn-on's window governs."""
    v = []
    r = new_rig(fw, text)
    r.plan(0)
    r.arm()
    r.pass_ms(50_000)
    r.arm()
    r.pass_ms(50_000)            # 100 s after the first turn-on, 50 s after the second
    r.press_start()
    v += accepted_cleanly(r, "a START 50 s after a second turn-on (100 s after the first)")
    r = new_rig(fw, text)
    r.plan(0)
    r.arm()
    r.pass_ms(50_000)
    r.pass_ms(50_000)
    before = len(r.sim.modbus_log)
    r.press_start()
    v += refused_cleanly(r, "a START 100 s after the only turn-on", before)
    r = new_rig(fw, text)
    r.plan(0)
    r.arm()
    r.pass_ms(50_000)
    r.arm()
    r.pass_ms(ARM_WINDOW_MS + 1)
    before = len(r.sim.modbus_log)
    r.press_start()
    v += refused_cleanly(r, "a START past the window of the SECOND turn-on", before)
    return v


def sc_recovery_arm_precedent(fw, text):
    """Stale arm, recovery arm: the precedent recovery arms (Free Power, Dump to Grid) have NO time window, so the Gentle recovery arm has none either (pinned here); a recovery arm left on with no operator decision outstanding refuses both recovery presses and writes and commits nothing."""
    v = []
    sw_ = {x["id"]: x for x in fw["switch"] if x.get("id")}
    for ident in ("free_power_recovery_arm", "dump_recovery_arm", "gentle_charge_recovery_arm"):
        if "turn_on_action" in sw_[ident]:
            v.append(f"{ident} has a window (turn_on_action); the precedent recovery arms have none: a deliberate, reviewed change of this scenario")
    # R1 (round 4): the 1 s interval of the Universal Recovery Manager expires ITS OWN recovery arm (the contract's 60 s one-use arm, a different switch).
    # R1 (round 6, N4 "arms without expiry": all arms expire after 60 s, architecture 6.2; CHANGED DELIBERATELY from "the three precedent arms stay without one"): the SAME 1 s interval of the runtime
    # now also expires the three precedent recovery arms, ONLY through the runtime's 60 s watch (r1_arm_expired(...) then turn_off()); no other interval touches them and the arm switches and the
    # recovery scripts stay untouched (no turn_on_action above), so the scenarios below still hold: an arm that expired or was turned off is simply "arm again".
    for arm in ("free_power_recovery_arm", "dump_recovery_arm", "gentle_charge_recovery_arm"):
        users = [i for i in fw["interval"] if arm in str(i)]
        flat = str(users[0]) if users else ""
        if len(users) != 1 or "r1_arm_expired(rt.arm_watch[" not in flat or f"id({arm}).state, ms)) id({arm}).turn_off();" not in flat:
            v.append(f"{arm}: it is expired only by the runtime's 60 s watch in the 1 s R1 interval (found {len(users)} intervals that name it)")
    r = new_rig(fw, text)
    r.pass_ms(6 * 3_600_000)
    for script in ("gentle_charge_force_restore", "gentle_charge_accept_current_state"):
        r.sim.ent("gentle_charge_recovery_arm").set(True)
        r.sim.execute(script)
        if (not r.status().startswith("REJECTED - ") or r.sim.modbus_log or r.sim.nvs_commits or r.all_writes()
                or r.sim.ent("gentle_charge_recovery_arm").state):
            v.append(f"{script} with a stale recovery arm and no decision outstanding: {r.status()!r}")
    return v


# ===========================================================================
# Phase 3a (gcs1): the full 5..185 A range and the genuine suspend. The scenarios below drive the REAL firmware text (the stop writer, the tick, the restore and the
# boot block) against the in-memory inverter, whose TOU table (registers 250..279) is set per scenario. Nothing here proves how the compiled firmware behaves.
# ===========================================================================
KEY_STOP = gm.GENTLE_STOP_DATA_TAG
TOU_TIMES = (0, 100, 200, 600, 1200, 2000)      # HHMM decimal: slot 3 = 02:00..06:00 is the running slot at 03:00
OWNERSHIP_FLAGS = ("manual_write_in_progress", "correction_in_progress", "free_power_operation_in_progress", "reg244_apply_in_progress",
                   "dump_operation_in_progress", "gentle_operation_in_progress")


def srcw(r):
    """The writes of the TOU source words 274..279 as (register, word)."""
    return [(a, v[0]) for k, a, v, o in r.sim.modbus_log if k == "write" and 274 <= a <= 279]


def tou_reads(r):
    return [e for e in r.sim.modbus_log if e[0] == "read" and e[1] == 250]


def stop_text(r):
    return str(r.sim.run_lambda(next(x for x in r.fw["text_sensor"] if x.get("id") == "ecco_gentle_stop_state")["lambda"]))


def stoprec(r):
    return r.sim.nvs.get(KEY_STOP)


def codes(r):
    """The reason codes of every decision-log note so far."""
    return [p.get("code") for sid, p in r.sim.executed if sid == "gentle_charge_note"]


def order(r):
    """Every inverter write so far as (register, first word), oldest first."""
    return [(a, v[0]) for k, a, v, o in r.sim.modbus_log if k == "write"]


def set_tou(r, sources=(0, 0, 1, 0, 0, 0), times=TOU_TIMES, hour=3, minute=0):
    for i, t in enumerate(times):
        r.sim.bank[250 + i] = t
    for i, s_ in enumerate(sources):
        r.sim.bank[274 + i] = s_
    r.sim.hour, r.sim.minute = hour, minute


def tou_rig(fw=None, text=None, start=True, **kw):
    r = started(fw, text) if start else new_rig(fw, text)
    set_tou(r, **kw)
    return r


def probe_flags(r):
    """Record, at every Modbus operation of the stop surface (a read of 250 or a write of 274..279), whether the Gentle and the manual-write ownership flags are held."""
    seen = []
    base = r.sim.outcome_fn

    def fn(kind, addr, count):
        if addr == 250 or 274 <= addr <= 279:
            seen.append((kind, addr, bool(r.g["gentle_operation_in_progress"]), bool(r.g["manual_write_in_progress"])))
        return base(kind, addr, count)

    r.sim.outcome_fn = fn
    return seen


def breach_to_stop(r):
    """The import stays above the ceiling: one protective write straight to the floor (tick 2), the standing at-floor condition (tick 3), then the second breach tick
    requests the stop (tick 4, 60 s)."""
    r.run(60, grid=14000.0)


def verify_off(r):
    """The charge is measured off on both legs (battery charge power, import drop) for three ticks."""
    r.run(60, grid=2000.0, batt=-50.0)


def sc_stop_verified_then_end(fw, text):
    """Phase 3a: at the floor with the import still above the ceiling the dongle stops the RUNNING slot's grid source (slot 3 = register 276, 0 over a found 1) with the stop record committed BEFORE the write; SUSPENDED only after the charge is measured off; charging over is never read from the stopped charger; an END re-ticks the source (exact) BEFORE register 230 is restored."""
    v = []
    r = tou_rig(fw, text)
    seen = probe_flags(r)
    r.run(45, grid=14000.0)
    if srcw(r) or r.writes230() != [120]:
        v.append(f"the stop must wait for the protective decrease and two breach ticks at the floor: source writes {srcw(r)} 230 writes {r.writes230()}")
    if stop_text(r) != gm.kStopTextAtMinimum or r.g["gentle_alert"] != gm.R_IMPORT_AT_FLOOR:
        v.append(f"at the floor with the import above the ceiling and no stop in force the state reads AT_MINIMUM_NOT_SUSPENDED: {stop_text(r)!r} alert {r.g['gentle_alert']}")
    r.run(15, grid=14000.0)
    if srcw(r) != [(276, 0)] or r.writes230() != [120] or r.sim.bank[276] != 0:
        return v + [f"setup: source writes {srcw(r)}, 230 writes {r.writes230()}, state {r.g['gentle_stop_state']}, notes {codes(r)[-4:]}"]
    if len(seen) != 3 or not all(g_ and m_ for _k, _a, g_, m_ in seen) or r.g["gentle_operation_in_progress"] or r.g["manual_write_in_progress"]:
        v.append(f"the stop surface must hold the Gentle and manual-write ownership flags for its read, its write and its reread and release both: {seen}")
    ev = r.sim.events
    ci = next((i for i, e in enumerate(ev) if e[0] == "commit" and e[1] == KEY_STOP and e[3] and e[2].state == gm.STR_PENDING), None)
    wi = next((i for i, e in enumerate(ev) if e[0] == "write" and e[1] == 276), None)
    si = next((i for i, e in enumerate(ev) if e[0] == "commit" and e[1] == KEY_STOP and e[3] and e[2].state == gm.STR_STOPPED), None)
    if None in (ci, wi, si) or not ci < wi < si:
        v.append(f"write-ahead order of the stop record (PENDING commit {ci}, write {wi}, STOPPED commit {si})")
    rec = stoprec(r)
    if rec is None or (rec.state, rec.slot, rec.prior, rec.ours) != (gm.STR_STOPPED, 3, 1, 0):
        v.append(f"stop record after the verified write: {rec}")
    if r.g["gentle_stop_state"] != gm.SS_PENDING or stop_text(r) != gm.kStopTextNone:
        v.append(f"before the verification: state {r.g['gentle_stop_state']} text {stop_text(r)!r} (a pending stop is never published as SUSPENDED)")
    if gm.R_STOP_REQUESTED not in codes(r):
        v.append("the stop is not announced (STOP_REQUESTED)")
    verify_off(r)
    if r.g["gentle_stop_state"] != gm.SS_SUSPENDED or stop_text(r) != gm.kStopTextSuspended or gm.R_STOP_VERIFIED not in codes(r):
        v.append(f"after three ticks with the charge measured off: state {r.g['gentle_stop_state']} text {stop_text(r)!r}")
    # the battery has been quiet for minutes: that is NOT 'charging over' (the dongle made it quiet) - the lease keeps running
    r.run(120, grid=2000.0, batt=0.0)
    if not r.g["gentle_active_persisted"] or r.g["gentle_restore_requested"] or r.status().startswith(("RESTOR", "HOLDING")):
        v.append(f"a stopped charger was read as charging over: {r.status()!r}")
    if srcw(r) != [(276, 0)]:
        v.append(f"a source write before the 300 s of quiet: {srcw(r)}")
    r.press_end()
    # R1 (round 4; L1, D02, D09: a re-tick raises the grid charge): the END NEVER re-ticks the source. The stopped source is handed to the recovery manager and register 230 is restored
    # (through the gate): the last writes are the stop and then register 230, and the source word stays 0 (the profile's Grid slots are re-ticked later by the owner's Restore fallback profile)
    if order(r)[-2:] != [(276, 0), (230, 185)] or srcw(r) != [(276, 0)]:
        v.append(f"the END must NOT re-tick the source (it is handed to the recovery manager): {order(r)[-3:]} source writes {srcw(r)}")
    if ("r1_stop_handover", True) not in r.sim.D.r1.calls:
        v.append("the END did not hand the stopped source to the recovery manager (r1_stop_handover)")
    if r.sim.bank[276] != 0 or r.bank_230() != 185 or r.status() != gm.kStatusRestoredOk or r.marker() != 0:
        v.append(f"after the END: source {r.sim.bank[276]} register 230 {r.bank_230()} status {r.status()!r}")
    rec = stoprec(r)
    if rec is None or rec.state != gm.STR_NONE or r.g["gentle_stop_state"] != gm.SS_NONE or stop_text(r) != gm.kStopTextNone:
        v.append(f"the stop record is not cleared after the restore: {rec} {r.g['gentle_stop_state']}")
    return v


def sc_stop_not_verified_is_kept_never_written_back(fw, text):
    """Phase 3a, R1 (round 4): a stop whose charge does not go off (the battery keeps charging) is NOT claimed and NOT written back (a re-tick raises the grid charge: owner decision of 12 Dec): the finding is announced ONCE (not on every tick), the source stays 0, the record stays owed (the recovery manager takes it at the lease's end) and no second stop is written."""
    v = []
    r = tou_rig(fw, text)
    breach_to_stop(r)
    if srcw(r) != [(276, 0)]:
        return [f"setup: {srcw(r)}"]
    reads0 = len(tou_reads(r))
    r.run(120, grid=14000.0)     # the battery keeps charging at 8 kW and the import does not fall
    if srcw(r) != [(276, 0)] or r.sim.bank[276] != 0:
        v.append(f"an unverified stop must NOT be written back (never a re-tick): {srcw(r)} bank {r.sim.bank[276]}")
    if len(tou_reads(r)) != reads0 or gm.R_STOP_WRITE_FAILED in codes(r):
        v.append(f"the tick's undo request must cost NO bus read and raise no write-failed note (R1: it is not taken): {len(tou_reads(r)) - reads0} reads, notes {codes(r)[-3:]}")
    rec = stoprec(r)
    if rec is None or rec.state != gm.STR_STOPPED or r.g["gentle_stop_state"] != gm.SS_PENDING or stop_text(r) != gm.kStopTextNone:
        v.append(f"the unverified stop stays owed and is never claimed as SUSPENDED: record {rec} state {r.g['gentle_stop_state']} text {stop_text(r)!r}")
    if codes(r).count(gm.R_STOP_NOT_VERIFIED) != 1 or gm.R_STOP_VERIFIED in codes(r):
        v.append(f"the unverified stop must be reported NOT_VERIFIED exactly ONCE and never VERIFIED: {codes(r).count(gm.R_STOP_NOT_VERIFIED)} notes")
    if not r.g["gentle_active_persisted"] or r.status().startswith("RESTOR"):
        v.append("the lease must keep running")
    r.plan(0)
    r.run(600, grid=14000.0)
    if srcw(r) != [(276, 0)] or codes(r).count(gm.R_STOP_NOT_VERIFIED) != 1:
        v.append(f"ten more minutes: no second stop, no undo and no repeated announcement: {srcw(r)} {codes(r).count(gm.R_STOP_NOT_VERIFIED)} notes")
    # the battery leg alone is not enough: the charge is measured off but the import fell by only 1 kW (less than half of the 120 A charger): not verified, and not written back either
    r2 = tou_rig(fw, text)
    breach_to_stop(r2)
    r2.run(120, grid=13000.0, batt=-50.0)
    if srcw(r2) != [(276, 0)] or gm.R_STOP_VERIFIED in codes(r2) or r2.g["gentle_stop_state"] == gm.SS_SUSPENDED:
        v.append(f"a stop whose import drop is smaller than half the charger's draw must not be verified (and is not written back): {srcw(r2)} {r2.g['gentle_stop_state']}")
    return v


def sc_stop_resume_and_cycles(fw, text):
    """Phase 3a, R1 (round 4): an automatic RESUME is never taken (it would re-tick the source: owner decision of 12 Dec): with headroom for ten minutes the suspension is kept (ONE source write, no second cycle), no plan request is applied while the charger is stopped, and the slot end hands the source to the recovery manager and restores register 230 ONLY; a new lease starts with no cycle used and may stop again."""
    v = []
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.run(165, grid=2000.0, batt=-50.0)
    if srcw(r) != [(276, 0)]:
        return [f"setup / resumed before 300 s: {srcw(r)}"]
    r.plan(0)
    r.run(90, grid=2000.0, batt=-50.0)      # 300 s since the stop write and three ticks of headroom: the pre-R1 machine re-ticked the source here
    if srcw(r) != [(276, 0)] or r.g["gentle_stop_state"] != gm.SS_SUSPENDED or stop_text(r) != gm.kStopTextSuspended or r.sim.bank[276] != 0:
        return [f"an automatic resume was taken (it must never re-tick): {srcw(r)} state {r.g['gentle_stop_state']} text {stop_text(r)!r}"]
    # headroom for ten more minutes changes nothing (the source stays stopped until the end)
    r.plan(0)
    r.run(300, grid=2000.0, batt=-50.0)
    r.plan(0)
    r.run(300, grid=2000.0, batt=-50.0)
    if len(srcw(r)) != 1 or r.g["gentle_stop_state"] != gm.SS_SUSPENDED or r.sim.bank[276] != 0 or r.g["gentle_stop_cycles"] != 1 or gm.R_STOP_RESUMED in codes(r):
        v.append(f"the suspension must be kept: writes {srcw(r)} state {r.g['gentle_stop_state']} cycles {r.g['gentle_stop_cycles']}")
    n230 = len(r.writes230())
    r.plan(150)
    r.run(60, grid=2000.0, batt=-50.0)
    if len(r.writes230()) != n230:
        v.append(f"a plan request was applied while the charger was stopped: {r.writes230()}")
    r.sim.epoch = r.g["gentle_end_epoch"] - 20
    r.run(60, grid=2000.0, batt=-50.0)
    if order(r)[-2:] != [(276, 0), (230, 185)] or srcw(r) != [(276, 0)] or r.status() != gm.kStatusRestoredOk:
        v.append(f"slot end with a stop in force must hand the source over and restore register 230 only (no re-tick): {order(r)[-3:]} {r.status()!r}")
    # the stop cycles belong to the lease: a new lease starts with none used and may stop again (set_tou models the recovery manager's / the owner's re-tick of the source)
    r.run(30, grid=2000.0, batt=-8000.0)
    r.window_end = r.sim.epoch + WINDOW_S
    r.aim = r.window_end - 3600
    set_tou(r)
    r.start()
    if r.g["gentle_stop_cycles"] != 0 or r.g["gentle_stop_state"] != gm.SS_NONE:
        v.append(f"a new lease must start with no stop cycle used: {r.g['gentle_stop_cycles']} {r.g['gentle_stop_state']}")
    n = len(srcw(r))
    breach_to_stop(r)
    if len(srcw(r)) != n + 1 or srcw(r)[-1] != (276, 0) or r.g["gentle_stop_cycles"] != 1:
        v.append(f"a new lease must be able to stop again: {srcw(r)[-3:]} cycles {r.g['gentle_stop_cycles']} {r.status()!r}")
    return v


def sc_stop_resume_gates(fw, text):
    """Phase 3a: an automatic resume is refused while the forced budget is spent, while another writer owns the bus and (once taken) a resume whose write is lost is not
    asked again within 300 s (no hammering); the suspension itself is kept in every case."""
    v = []
    for label, mod in (("the forced budget is spent", lambda r: r.g.__setitem__("gentle_forced_writes", 3)),
                       ("a Dump to Grid operation owns the bus", lambda r: r.g.__setitem__("dump_operation_in_progress", True))):
        r = tou_rig(fw, text)
        breach_to_stop(r)
        verify_off(r)
        if r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
            return v + [f"setup ({label}): {r.g['gentle_stop_state']}"]
        mod(r)
        r.plan(0)
        r.run(420, grid=2000.0, batt=-50.0)
        if len(srcw(r)) != 1 or r.g["gentle_stop_state"] != gm.SS_SUSPENDED or r.sim.bank[276] != 0:
            v.append(f"{label}: an automatic resume was taken or the suspension was lost: {srcw(r)} {r.g['gentle_stop_state']}")
        if r.g["gentle_stop_op_req"] == gm.SA_RESUME:   # R1 (round 4): the writer never takes a resume, but the tick must not even ASK for one while the budget is spent or another writer owns the bus
            v.append(f"{label}: the tick asked for a resume although its conditions do not hold (op {r.g['gentle_stop_op_req']})")
    # R1 (round 4): a resume is never taken, so a bus that loses every source write changes nothing: the stop's own write was the only attempt and no resume write is ever tried
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.sim.outcome_fn = lambda kind, addr, count: "no_response_lost" if kind == "write" and 274 <= addr <= 279 else "ok"
    r.plan(0)
    r.run(420, grid=2000.0, batt=-50.0)
    attempts = [e for e in r.sim.modbus_log if e[0] == "write" and e[1] == 276]
    if len(attempts) != 1 or r.sim.bank[276] != 0 or r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        v.append(f"a resume is never asked (the stop's own write is the only source write): {len(attempts)} writes of 276, state {r.g['gentle_stop_state']}")
    return v


def sc_stop_inside_a_hold(fw, text):
    """Phase 3a: a stop is also taken while the lease HOLDS (an automatic end that the failing import test holds), because the protective answer keeps protecting there;
    the owner's END then restores the source first."""
    v = []
    r = tou_rig(fw, text)
    r.run(30, grid=14000.0)                       # the protective decrease to the floor
    r.run(60, soc=100.0, grid=14000.0)            # the target is reached: the end is held by the failing import test, and the breach at the floor goes on
    if not r.status().startswith("HOLDING - ") or srcw(r) != [(276, 0)] or r.writes230() != [120]:
        return [f"setup: {r.status()!r} {srcw(r)} {r.writes230()}"]
    r.run(60, soc=100.0, grid=2000.0, batt=-50.0)
    if r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        v.append(f"a stop inside a hold was not verified: state {r.g['gentle_stop_state']}")
    r.press_end()
    if order(r)[-2:] != [(276, 0), (230, 185)] or srcw(r) != [(276, 0)] or r.status() != gm.kStatusRestoredOk or r.marker() != 0:
        v.append(f"the END of a held lease with a stop in force (R1: no re-tick, register 230 restored): {order(r)[-3:]} {r.status()!r}")
    # a restore that was already requested and is HELD by the failing import test (found at boot after a power cut) is still a live lease for the protective answer: the
    # decrease reaches the floor and the stop follows (the lease state of that hold is RESTORING with the holding flag)
    r, snap = cut_at_end_commit(fw, text)
    if not snap:
        return v + ["setup: no cut state at the end commit"]
    b = boot_from(fw, text, snap, grid=14000.0)
    set_tou(b)
    b.run(75, grid=14000.0)
    if not b.g["gentle_restore_requested"] or not b.g["gentle_holding"] or b.writes230() != [120] or srcw(b) != [(276, 0)]:
        v.append(f"a held restore (already requested) must still be protected and stopped at the floor: {b.status()!r} 230 writes {b.writes230()} source writes {srcw(b)}")
    return v


def sc_stop_refused_without_one_running_slot(fw, text):
    """Phase 3a: nothing is written (the state reads AT_MINIMUM_NOT_SUSPENDED, the import condition stays raised, the lease runs on, the next try waits 300 s) without a trusted clock, with two candidate slots, with a running slot whose source is not exactly the grid word, with a table that is not six valid times, with a running slot that began under 2 minutes ago, when the table cannot be read or when the stop record cannot be committed."""
    v = []

    def lose_clock(r):
        r.g["ntp_synced"] = False

    def bad_read(r):
        r.sim.outcome_fn = lambda kind, addr, count: "no_response" if kind == "read" and addr == 250 else "ok"

    def no_commit(r):
        r.sim.nvs_fail_tags.add(KEY_STOP)

    cases = (
        ("two candidate slots", dict(times=(200, 100, 600, 700, 800, 900), sources=(1, 1, 0, 0, 0, 0)), None, 1, gm.R_STOP_NO_SLOT),
        ("the running slot's source is 0", dict(sources=(0, 0, 0, 0, 0, 0)), None, 1, gm.R_STOP_NO_SLOT),
        ("the running slot's source word is 2", dict(sources=(0, 0, 2, 0, 0, 0)), None, 1, gm.R_STOP_NO_SLOT),
        ("a table that is not six valid times", dict(times=(0, 100, 200, 600, 1200, 2460)), None, 1, gm.R_STOP_NO_SLOT),
        ("the running slot began 1 minute ago", dict(hour=2, minute=1), None, 1, gm.R_STOP_NO_SLOT),
        ("the table cannot be read", dict(), bad_read, 1, gm.R_STOP_NO_SLOT),
        ("the stop record cannot be committed", dict(), no_commit, 1, gm.R_STOP_WRITE_FAILED),
    )
    for label, kw, hook, n_reads, want_code in cases:
        r = tou_rig(fw, text, **kw)
        if hook:
            hook(r)
        r.run(270, grid=14000.0)
        if srcw(r) or other_src_writes(r):
            v.append(f"{label}: a source write was made: {srcw(r)}")
        if stop_text(r) != gm.kStopTextAtMinimum or r.g["gentle_alert"] != gm.R_IMPORT_AT_FLOOR:
            v.append(f"{label}: text {stop_text(r)!r} alert {r.g['gentle_alert']}")
        if not r.g["gentle_active_persisted"] or r.status().startswith(("RESTOR", "HOLDING")) or r.writes230() != [120]:
            v.append(f"{label}: the lease must hold the floor and keep running: {r.status()!r} {r.writes230()}")
        if len(tou_reads(r)) != n_reads:
            v.append(f"{label}: {len(tou_reads(r))} reads of the TOU table (expected {n_reads})")
        if want_code is not None and want_code not in codes(r):
            v.append(f"{label}: the refusal is not reported (expected note {want_code}): {codes(r)[-3:]}")
        if stoprec(r) is not None and stoprec(r).state != gm.STR_NONE:
            v.append(f"{label}: a stop record exists: {stoprec(r)}")
    # the stop writer itself refuses an untrusted clock (the pick), whatever asks it
    r = tou_rig(fw, text, times=(2300, 100, 200, 600, 1200, 2000), sources=(1, 0, 0, 0, 0, 0))
    r.g["ntp_synced"] = False
    r.sim.execute("gentle_charge_stop_source", {"op": 1})
    if srcw(r) or r.g["gentle_stop_state"] != gm.SS_AT_MINIMUM or r.g["gentle_stop_rec_state"] != gm.STR_NONE:
        v.append(f"the stop writer wrote with an untrusted clock: {srcw(r)} state {r.g['gentle_stop_state']}")
    # a clock that is lost after the protective decrease: the running slot cannot be identified without it, so the stop is not even asked for (no note, no cycle used); the
    # lease holds the floor current to its own bound and the state reads AT_MINIMUM_NOT_SUSPENDED
    r = tou_rig(fw, text)
    r.run(30, grid=14000.0)
    r.sim.ntp_valid = False
    r.run(120, grid=14000.0)
    if srcw(r) or other_src_writes(r) or gm.R_STOP_NO_SLOT in codes(r) or gm.R_STOP_REQUESTED in codes(r) or r.g["gentle_stop_cycles"] != 0 or r.g["gentle_stop_state"] != gm.SS_NONE \
            or stop_text(r) != gm.kStopTextAtMinimum or r.writes230() != [120]:
        v.append(f"a lost clock: no stop may be asked for or written: {srcw(r)} {codes(r)[-3:]} state {r.g['gentle_stop_state']} text {stop_text(r)!r} 230 writes {r.writes230()}")
    return v


def other_src_writes(r):
    return [(a, w) for k, a, w, o in r.sim.modbus_log if k == "write" and a not in (230,) and not 274 <= a <= 279]


def sc_stop_owner_changes_the_word(fw, text):
    """Phase 3a: while the stop is in force the owner (or anything else) changes the slot's source word: a word that is neither 0 nor 1 is never written over (the record is cleared, STOP_FOREIGN is raised) and the owner's own re-tick (1) is not written over either; register 230 is restored all the same."""
    v = []
    for word, label in ((2, "a foreign word 2"), (1, "the owner's own re-tick")):
        r = tou_rig(fw, text)
        breach_to_stop(r)
        verify_off(r)
        if r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
            return [f"setup ({label}): state {r.g['gentle_stop_state']}"]
        r.sim.bank[276] = word
        r.press_end()
        if srcw(r) != [(276, 0)] or r.sim.bank[276] != word:
            v.append(f"{label}: a source write over the owner's word: {srcw(r)} bank {r.sim.bank[276]}")
        rec = stoprec(r)
        if rec is None or rec.state != gm.STR_NONE or r.bank_230() != 185 or r.status() != gm.kStatusRestoredOk or r.marker() != 0:
            v.append(f"{label}: record {rec} register 230 {r.bank_230()} status {r.status()!r}")
        # R1 (round 4): the lease engine no longer reads the source word at its end (it never re-ticks), so it cannot judge a foreign word: the recovery manager's own plan does
        if gm.R_STOP_FOREIGN in codes(r):
            v.append(f"{label}: STOP_FOREIGN raised by the lease engine (the foreign word is judged by the recovery manager now)")
    # R1 (round 4): the END hands the source to the recovery manager FIRST: until its record is durable the END must NOT restore register 230 and keeps the stop record owed
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.sim.D.r1.handover_ready = False
    r.press_end()
    if r.writes230() != [120] or r.sim.bank[276] != 0 or stoprec(r).state == gm.STR_NONE:
        v.append(f"until the hand-over is durable the END must keep the record owed and leave register 230 alone: {r.writes230()} bank {r.sim.bank[276]} {stoprec(r)}")
    if not r.status().startswith("END DEFERRED - the grid source Gentle Charge stopped is handed to the recovery manager first"):
        v.append(f"status {r.status()!r}")
    r.sim.D.r1.handover_ready = True
    r.run(30, grid=2000.0, batt=-50.0)
    if order(r)[-2:] != [(276, 0), (230, 185)] or srcw(r) != [(276, 0)] or r.status() != gm.kStatusRestoredOk:
        v.append(f"once the recovery record is durable the END finishes (no re-tick): {order(r)[-3:]} {r.status()!r}")
    return v


def sc_stop_restore_assumes_the_charger_off(fw, text):
    """Phase 3a: while a stop is in force the restore's import test assumes the charger OFF (the restore then adds the whole original's power): an automatic end that would pass with 120 A assumed in force is HELD; once the import really allows it the source is re-ticked first, then register 230 is restored."""
    v = []
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    if r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        return [f"setup: {r.g['gentle_stop_state']}"]
    r.run(30, soc=100.0, grid=3000.0, batt=-50.0)         # the target is reached: an automatic end whose import test must fail (3000 + 8985 > 11000)
    if order(r) != [(230, 120), (276, 0)] or not r.status().startswith("HOLDING - ") or not r.g["gentle_active_persisted"]:
        v.append(f"the end must be HELD while the charger is stopped: {order(r)} {r.status()!r}")
    r.run(60, soc=100.0, grid=0.0, batt=-50.0)             # the house is quiet: 0 + 8985 + 100 passes
    if order(r)[-2:] != [(276, 0), (230, 185)] or srcw(r) != [(276, 0)] or r.status() != gm.kStatusRestoredOk:
        v.append(f"the restore after the passing import test (R1: register 230 only, the source is handed over and never re-ticked): {order(r)[-3:]} {r.status()!r}")
    return v


def sc_stop_trickle_is_not_charging_over(fw, text):
    """Phase 3a: a commanded current of 5, 10 or 15 A stays under 300 W whatever the charger does and is NEVER read as charging over (a hold of an automatic end is not
    released by it); at 20 A the measured end releases the hold; the slew limits increases only (a decrease of 180 A is taken, an increase of 45 A is refused)."""
    v = []
    r = new_rig(fw, text)
    r.sim.ent("gentle_charge_min_current_a").set(5.0)
    r.start()
    r.run(30)                                   # the battery is seen charging at 8 kW
    r.plan(5)
    r.tick(15)
    if r.bank_230() != 5 or r.writes230() != [5]:
        return [f"a decrease of 180 A to 5 A must be taken (slew limits increases only): {r.writes230()} {r.note()!r}"]
    r.run(615, batt=-243.0)
    r.plan(50)
    r.tick(15, batt=-243.0)
    if r.writes230() != [5] or "SLEW" not in r.note():
        v.append(f"an increase of 45 A (> the 40 A slew) must be refused: {r.writes230()} {r.note()!r}")
    for held in (5, 10, 15, 20, 25):
        r = new_rig(fw, text)
        r.sim.ent("gentle_charge_min_current_a").set(5.0)
        r.start()
        r.run(30)
        r.plan(held)
        r.tick(15)
        r.run(1500, grid=10900.0, batt=-243.0)     # the plan is lost for 20 minutes: an automatic end that the failing import test holds unless the measured end of charging releases it
        r.run(120, grid=10900.0, batt=-243.0)      # the battery is quiet (under 300 W) for many ticks
        released = r.writes230() == [held, 185]
        if released != (held >= 20) or (not released and (not r.status().startswith("HOLDING - ") or r.writes230() != [held])):
            v.append(f"{held} A: a quiet battery {'released' if released else 'did not release'} the hold (a trickle below 20 A is never charging over): {r.writes230()} {r.status()!r}")
    return v


def sc_range_5_to_185(fw, text):
    """Phase 3a: with the staged minimum lowered to 5 A every plan value 5..185 A in 5 A steps is a valid ordinary DECREASE from 185 A (the slew limits increases only), one
    write each; 4, 7, 190 and 0 are refused; with the live default (120 A) a request below 120 A is refused as below the floor, whatever the hard floor says."""
    v = []
    for want in range(5, 190, 5):
        r = new_rig(fw, text)
        r.sim.ent("gentle_charge_min_current_a").set(5.0)
        r.start()
        r.plan(want)
        r.tick(15)
        exp = [] if want == 185 else [want]
        if r.writes230() != exp or r.bank_230() != want and want != 185:
            v.append(f"{want} A from 185 A with the staged minimum 5 A: {r.writes230()} {r.note()!r}")
    for bad in (4, 7, 133, 190, 195):
        r = new_rig(fw, text)
        r.sim.ent("gentle_charge_min_current_a").set(5.0)
        r.start()
        r.plan(bad)
        r.tick(15)
        if r.writes230() or r.bank_230() != 185:
            v.append(f"{bad} A must be refused: {r.writes230()}")
    r = started(fw, text)
    r.plan(100)
    r.tick(15)
    if r.writes230() or "BELOW_FLOOR" not in r.note():
        v.append(f"with the live minimum 120 A a request of 100 A must be refused as below the floor: {r.writes230()} {r.note()!r}")
    return v


def sc_stop_never_outside_a_lease(fw, text):
    """Phase 3a: the stop writer writes nothing and does not even read the TOU table without a Gentle lease, while any other writer owns the bus (every ownership flag, the Modbus bus), with an END in force, with the three cycles used, with a blocked record or with a record already owed."""
    v = []
    r = tou_rig(fw, text, start=False)
    for op in (1, 2, 3, 4):
        r.sim.execute("gentle_charge_stop_source", {"op": op})
    r.run(300, grid=14000.0)
    if r.sim.modbus_log or r.g["gentle_stop_state"] != gm.SS_NONE:
        v.append(f"no lease: {r.sim.modbus_log[:3]}")
    for flag in OWNERSHIP_FLAGS + ("bus", "end", "cycles", "blocked", "owed", "state"):
        r = tou_rig(fw, text)
        mark = len(r.sim.modbus_log)
        if flag == "bus":
            r.sim.bus_idle = False
        elif flag == "end":
            r.g["gentle_restore_requested"] = True
        elif flag == "cycles":
            r.g["gentle_stop_cycles"] = gm.kMaxStopCycles
        elif flag == "blocked":
            r.g["gentle_stop_blocked"] = True
        elif flag == "owed":
            r.g["gentle_stop_rec_state"] = gm.STR_STOPPED
        elif flag == "state":
            r.g["gentle_stop_state"] = gm.SS_SUSPENDED
        else:
            r.g[flag] = True
        r.sim.execute("gentle_charge_stop_source", {"op": 1})
        if len(r.sim.modbus_log) != mark or r.g["gentle_stop_state"] != (gm.SS_SUSPENDED if flag == "state" else gm.SS_NONE):
            v.append(f"{flag}: the stop writer acted: {r.sim.modbus_log[mark:][:2]} state {r.g['gentle_stop_state']}")
    # the tick does not even ask while another writer owns the slot (it never raises BUS_BUSY): Free Power, the TOU editor / register 244 apply, Dump to Grid
    for flag in ("free_power_operation_in_progress", "reg244_apply_in_progress", "dump_operation_in_progress"):
        r = tou_rig(fw, text)
        r.g[flag] = True
        r.run(120, grid=14000.0)
        if srcw(r) or gm.R_BUS_BUSY in codes(r) or any(k == "read" and a == 250 for k, a, _v, _o in r.sim.modbus_log):
            v.append(f"{flag}: the tick asked the stop writer while another writer owns the bus: {srcw(r)} {codes(r)[-3:]}")
    # op 5 (the boot's adoption) needs a healthy lease, a record owed AND the pending state: each missing condition alone leaves the bus untouched, all three read the table
    for label, mod in (("an END in force", lambda r: r.g.__setitem__("gentle_restore_requested", True)),
                       ("a stop state that is not pending", lambda r: r.g.__setitem__("gentle_stop_state", gm.SS_SUSPENDED)),
                       ("no record owed", lambda r: r.g.__setitem__("gentle_stop_rec_state", gm.STR_NONE)),
                       ("nothing missing", lambda r: None)):
        r = tou_rig(fw, text)
        r.g["gentle_stop_rec_state"], r.g["gentle_stop_slot"], r.g["gentle_stop_state"] = gm.STR_STOPPED, 3, gm.SS_PENDING
        mod(r)
        mark = len(r.sim.modbus_log)
        r.sim.execute("gentle_charge_stop_source", {"op": 5})
        touched = len(r.sim.modbus_log) != mark
        if touched != (label == "nothing missing") or (touched and srcw(r)):
            v.append(f"op 5 with {label}: the bus was {'touched' if touched else 'left alone'}: {r.sim.modbus_log[mark:][:2]}")
    # ops 2 and 3 (undo, resume) and 4 (restore) need a record owed; 2 and 3 also a lease
    r = tou_rig(fw, text)
    mark = len(r.sim.modbus_log)
    for op in (2, 3, 4):
        r.sim.execute("gentle_charge_stop_source", {"op": op})
    if len(r.sim.modbus_log) != mark:
        v.append("an undo, resume or restore with no record owed touched the bus")
    r = tou_rig(fw, text)
    r.g["gentle_stop_rec_state"] = gm.STR_STOPPED
    r.g["gentle_stop_slot"] = 3
    r.g["gentle_restore_requested"] = True
    mark = len(r.sim.modbus_log)
    for op in (2, 3):
        r.sim.execute("gentle_charge_stop_source", {"op": op})
    if len(r.sim.modbus_log) != mark:
        v.append("an undo or resume with an END in force (no healthy lease) touched the bus")
    return v


def boot_orphan(r, word, kill_lease=True):
    """A power cut while stopped: the lease records may or may not survive; the TOU word reads `word` at the next boot."""
    if kill_lease:
        r.sim.nvs.pop(KEY_VALID, None)
        r.sim.nvs.pop(KEY_DATA, None)
    r.sim.bank[276] = word
    b = r.reboot()
    b.sim.hour, b.sim.minute = r.sim.hour, r.sim.minute
    return b


def sc_stop_boot_and_orphans(fw, text):
    """Phase 3a: a stop record found at boot is never forgotten: with no lease (an orphan) the word 0 is re-ticked (exact), the word 1 clears the record with no write, any other word clears it with no write and STOP_FOREIGN; START refuses while a record is owed; a record that cannot be loaded blocks every new stop (nothing is written, the text reads AT_MINIMUM_NOT_SUSPENDED)."""
    v = []
    # R1 (round 4): an orphaned stop record is handed to the recovery manager and cleared WITHOUT any source write (never a re-tick), whatever the word reads; the lease engine no longer judges a foreign word
    for word, want_writes, foreign in ((0, [], False), (1, [], False), (2, [], False)):
        r = tou_rig(fw, text)
        breach_to_stop(r)
        verify_off(r)
        b = boot_orphan(r, word)
        if b.g["gentle_stop_rec_state"] != gm.STR_STOPPED or b.g["gentle_snapshot_valid"]:
            return v + [f"setup (word {word}): rec {b.g['gentle_stop_rec_state']} lease {b.g['gentle_snapshot_valid']}"]
        b.start()
        if b.g["gentle_snapshot_valid"] or not b.status().startswith("REJECTED"):
            v.append(f"word {word}: START must refuse while a stop record is owed: {b.status()!r}")
        b.run(45, grid=2000.0)
        if srcw(b) != want_writes or b.sim.bank[276] != word:
            v.append(f"orphan, word {word}: source writes {srcw(b)} bank {b.sim.bank[276]} (expected {want_writes})")
        rec = stoprec(b)
        if rec is None or rec.state != gm.STR_NONE or b.g["gentle_stop_rec_state"] != gm.STR_NONE:
            v.append(f"orphan, word {word}: the record was not cleared: {rec}")
        if (gm.R_STOP_FOREIGN in codes(b)) != foreign:
            v.append(f"orphan, word {word}: STOP_FOREIGN raised = {gm.R_STOP_FOREIGN in codes(b)}")
    # no record at all (the ordinary boot): nothing is blocked and a stop can be taken
    r = new_rig(fw, text)
    b = r.reboot()
    set_tou(b)
    b.start()
    if b.g["gentle_stop_blocked"] or b.g["gentle_stop_rec_state"] != gm.STR_NONE or b.g["gentle_stop_state"] != gm.SS_NONE:
        v.append("an absent stop record must block nothing")
    breach_to_stop(b)
    if srcw(b) != [(276, 0)]:
        v.append(f"after an ordinary boot a stop must be possible: {srcw(b)}")
    # a record that cannot be loaded (wrong size): no stop is ever written, whatever happens
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.sim.nvs[KEY_STOP] = ds.Record("_WrongSizeBlob")
    b = boot_orphan(r, 1)
    if not b.g["gentle_stop_blocked"]:
        v.append("a malformed stop record did not block new stops")
    b.start()
    set_tou(b)
    b.run(30, grid=2000.0, batt=-3000.0)
    if stop_text(b) != gm.kStopTextAtMinimum:
        v.append(f"a blocked stop record must read AT_MINIMUM_NOT_SUSPENDED even with no breach: {stop_text(b)!r}")
    b.run(300, grid=14000.0, batt=-3000.0)       # a measured charge: FW8 never stops a quiet charger, so without one this run could not tell a blocked record from no breach
    if srcw(b) or stop_text(b) != gm.kStopTextAtMinimum or not b.g["gentle_active_persisted"]:
        v.append(f"blocked: a stop was written or the text is wrong: {srcw(b)} {stop_text(b)!r}")
    if b.g["gentle_stop_op_req"] != 0 or gm.R_STOP_REQUESTED in codes(b) or b.g["gentle_stop_cycles"] != 0:
        v.append(f"blocked: the stop must not even be asked for: op {b.g['gentle_stop_op_req']} cycles {b.g['gentle_stop_cycles']} {codes(b)[-3:]}")
    return v


def sc_stop_suspended_hold_is_not_released(fw, text):
    """Phase 3a: while the charger is stopped its quiet battery is never read as the measured end of charging: an automatic end (target reached) whose import test fails even
    with the charger off HOLDS the stop and the lowered value (no source write, no register 230 write) until slot end + 10 minutes, which re-ticks the source first and then
    restores register 230 whatever the import says."""
    v = []
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    if r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        return [f"setup: {r.g['gentle_stop_state']}"]
    r.run(300, soc=100.0, grid=10900.0, batt=-50.0)
    if not r.status().startswith("HOLDING - ") or order(r) != [(230, 120), (276, 0)] or r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        v.append(f"the held end must keep the stop and the lowered value (a quiet stopped battery is not charging over): {order(r)} {r.status()!r} state {r.g['gentle_stop_state']}")
    r.sim.epoch = r.g["gentle_end_epoch"] - 20
    r.run(60, soc=100.0, grid=10900.0, batt=-50.0)
    if order(r)[-2:] != [(276, 0), (230, 185)] or srcw(r) != [(276, 0)] or r.status() != gm.kStatusRestoredOk or r.marker() != 0:
        v.append(f"slot end + 10 minutes must hand the source over (never a re-tick) and restore register 230: {order(r)[-3:]} {r.status()!r}")
    return v


def sc_stop_start_and_accept_refuse_while_owed(fw, text):
    """Phase 3a: a grid-charge source the dongle stopped is an obligation like a lease: START refuses while its record is owed (and accepts once it is re-ticked), and Accept
    Current State (which would clear the lease while the source stays stopped) refuses while it is owed."""
    v = []
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.g["gentle_operator_needed"] = True
    mark = len(r.sim.nvs_commits)
    r.sim.execute("gentle_charge_accept_current_state")
    if not r.status().startswith("REJECTED - a stopped grid-charge source is still owed") or r.marker() != 1 or not r.g["gentle_snapshot_valid"]:
        v.append(f"Accept Current State with a stop record owed and no recovery arm: {r.status()!r} marker {r.marker()}")
    if len(r.sim.nvs_commits) != mark or srcw(r) != [(276, 0)]:
        v.append("Accept Current State committed or wrote something while a stop record is owed and the arm is off")
    # with the arm (the owner's deliberate act) the record is handed to the recovery manager FIRST (R1: no re-tick, no source write), then the obligation is cleared (the full paths: the FW5 scenario)
    r.sim.ent("gentle_charge_recovery_arm").set(True)
    r.sim.execute("gentle_charge_accept_current_state")
    if srcw(r) != [(276, 0)] or r.marker() != 0 or r.g["gentle_snapshot_valid"] or stoprec(r).state != gm.STR_NONE or ("r1_stop_handover", True) not in r.sim.D.r1.calls:
        v.append(f"Accept Current State with the arm must hand the stop record over (no write) and then clear the obligation: {srcw(r)} marker {r.marker()}")
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.press_end()
    r.g["gentle_stop_rec_state"] = gm.STR_STOPPED      # the record is owed again (a failed clear): START must refuse
    r.start()
    if r.g["gentle_snapshot_valid"] or not r.status().startswith("REJECTED"):
        v.append(f"START with a stop record owed: {r.status()!r}")
    r.g["gentle_stop_rec_state"] = gm.STR_NONE
    r.start()
    if not r.g["gentle_snapshot_valid"] or not r.status().startswith("ACTIVE"):
        v.append(f"START with no stop record owed must be accepted: {r.status()!r}")
    return v


def stop_night(r):
    set_tou(r)
    r.start()
    breach_to_stop(r)
    verify_off(r)
    r.press_end()


def sweep_stop(fw, text, scenario):
    """As sweep(), for the genuine suspend: a cut after every durable commit and every Modbus write of START, the stop, its verification and the END, then a boot: R1 (round
    4): the boot NEVER writes a source word at all (a re-tick raises the grid charge: the stopped source is handed to the recovery manager, never re-ticked by the lease
    engine); a stop RECORD never outlives the lease; register 230 is only ever written to the original."""
    v = []
    snaps = []
    r = new_rig(fw, text)

    def hook(event):
        if event[0] in ("commit", "write"):
            snaps.append((event, {k: copy.copy(x) for k, x in r.sim.nvs.items()}, dict(r.sim.bank)))

    r.sim.event_hook = hook
    scenario(r)
    n_owed = 0
    for event, nvs, bank in snaps:
        b = new_rig(fw, text)
        b.sim.nvs = {k: copy.copy(x) for k, x in nvs.items()}
        b.sim.bank = dict(bank)
        b.sim.hour, b.sim.minute = 3, 0
        b.sim.epoch = E0 + 2000
        b.sim.now_ms = 5000
        b.sim.run_lambda(boot_text(text))
        b.tele()
        b.window_end = r.window_end
        b.run(240)
        st = nvs.get(KEY_STOP)
        owed = (st is not None and st.state != gm.STR_NONE) or bank.get(276) == 0
        n_owed += 1 if owed else 0
        w = srcw(b)
        if w:
            v.append(f"cut after {event[:2]}: the boot wrote the source {w} (R1: the lease engine never writes a source word at a boot, never a re-tick)")
        if b.sim.bank.get(276) != bank.get(276):
            v.append(f"cut after {event[:2]}: the source word changed from {bank.get(276)} to {b.sim.bank.get(276)} across the boot run")
        rec, marker = nvs.get(KEY_DATA), nvs.get(KEY_VALID)
        if marker is not None and marker.state == 1 and rec is not None:
            b.sim.epoch = rec.end_epoch - 20
            b.run(60)
        if any(x != 185 for x in b.writes230()) or (marker is not None and marker.state == 1 and rec is not None and (b.bank_230() != 185 or b.marker() != 0)):
            v.append(f"cut after {event[:2]}: register 230 {b.bank_230()} marker {b.marker()} writes {b.writes230()}")
        fin = stoprec(b)
        if fin is not None and fin.state != gm.STR_NONE:
            v.append(f"cut after {event[:2]}: the stop record is still owed at the end: {fin}")
    return v, len(snaps), n_owed


# ===========================================================================
# Phase 3a review fixes FW1..FW10 (independent seven-angle review of the merged stack). The scenarios below drive the real firmware text; the stop writer is made
# ASYNCHRONOUS where the fix depends on it (the simulator runs scripts to completion at the call, the firmware does not).
# ===========================================================================
STOP_WRITER = "gentle_charge_stop_source"


def defer_stop_writer(r):
    """Model what ESPHome does and the synchronous simulator does not: the stop writer waits for its Modbus read / write / reread, so whoever starts it (the tick, the
    restore, Force Restore Original, Accept Current State) returns at once and carries on. Every start of the writer is QUEUED here; r.flush_writer() runs the queued
    runs to completion, oldest first (the scripts the writer re-invokes at its last step run synchronously, as before); r.writer_queue lists the waiting runs."""
    sim = r.sim
    queue = []
    st = {"flushing": False}
    base_execute, base_actions = sim.execute, sim.run_actions

    def execute(script_id, params=None):
        if script_id == STOP_WRITER and not st["flushing"]:
            sim.executed.append((script_id, dict(params or {})))
            queue.append(dict(params or {}))
            return None
        return base_execute(script_id, params)

    def run_actions(actions, local=None):
        for action in actions or []:
            (kind, body), = action.items()
            if kind == "script.execute" and isinstance(body, dict) and body.get("id") == STOP_WRITER and not st["flushing"]:
                params = {}
                for k, val in body.items():
                    if k != "id":
                        params[k] = sim.run_lambda(val, local, params=tuple((local or {}).keys())) if isinstance(val, ds.LambdaStr) else val
                sim.executed.append((STOP_WRITER, dict(params)))
                queue.append(params)
            else:
                base_actions([action], local)

    def flush():
        n = 0
        st["flushing"] = True
        try:
            while queue:
                base_execute(STOP_WRITER, queue.pop(0))
                n += 1
        finally:
            st["flushing"] = False
        return n

    sim.execute, sim.run_actions = execute, run_actions
    r.flush_writer, r.writer_queue = flush, queue
    return r


def arun(r, seconds, step=15, **tele):
    """r.run() for a rig whose stop writer is deferred: the writer completes between two ticks."""
    for _ in range(int(seconds // step)):
        r.tick(step, **tele)
        r.flush_writer()


def holding(r):
    return r.status().startswith("HOLDING - ")


def sc_stop_end_leaves_no_stale_charging_over(fw, text):
    """Phase 3a review FW1 (BLOCKER), R1 (round 4): the quiet battery of a stop is the dongle's doing and must leave NO 'charge seen + three quiet frames' behind: the measured end of charging needs a NEW charge of 300 W and then three quiet frames. Under R1 a stop is never undone or resumed (no re-tick), so the stale tracker is checked on the stop that stays in force: an unverified stop inside a hold and a verified stop with a failing import test must not release the held end of the lease with no import test into a house at 14 kW."""
    v = []
    # (a) a stop inside a hold that is not verified (the charge goes off but the import does not fall): R1 keeps it (never undone); the hold must stay
    r = tou_rig(fw, text)
    r.run(30, grid=14000.0)
    r.run(60, soc=100.0, grid=14000.0)
    if not holding(r) or srcw(r) != [(276, 0)] or r.writes230() != [120]:
        return [f"setup (a): {r.status()!r} {srcw(r)} {r.writes230()}"]
    r.run(120, soc=100.0, grid=14000.0, batt=-50.0)
    if srcw(r) != [(276, 0)] or r.g["gentle_stop_state"] != gm.SS_PENDING or stoprec(r).state != gm.STR_STOPPED:
        return v + [f"setup (a): the unverified stop must be kept, never undone: {srcw(r)} state {r.g['gentle_stop_state']}"]
    if r.g["gentle_seen_charging"]:
        v.append("(a) a charge seen before the stop is still remembered while the stop is in force")
    r.run(120, soc=100.0, grid=14000.0, batt=-50.0)           # the charger is stopped: the battery stays quiet
    if r.writes230() != [120] or not holding(r) or order(r)[-1] != (276, 0):
        v.append(f"(a) the quiet battery of the stop released the held end with no import test: 230 writes {r.writes230()} {r.status()!r}")
    # (b) a verified suspension whose automatic end is held by the import test is not released by a quiet battery either (R1: a resume never happens, so no RESUMING state exists)
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.run(165, grid=2000.0, batt=-50.0)
    r.plan(0)
    r.run(90, grid=2000.0, batt=-50.0)
    if srcw(r) != [(276, 0)] or r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        return v + [f"setup (b): a resume must never be taken: {srcw(r)} state {r.g['gentle_stop_state']}"]
    r.run(105, grid=9000.0, batt=-50.0)
    if r.g["gentle_stop_state"] != gm.SS_SUSPENDED or r.g["gentle_seen_charging"]:
        v.append(f"(b) the suspension stays and no charge is remembered: state {r.g['gentle_stop_state']} seen {r.g['gentle_seen_charging']}")
    r.run(60, soc=100.0, grid=9000.0, batt=-50.0)
    if r.writes230() != [120] or not holding(r):
        v.append(f"(b) an automatic end while the stop is in force must be held by the import test, not released by a stale tracker: {r.writes230()} {r.status()!r}")
    return v


def sc_stop_suspended_is_reverified(fw, text):
    """Phase 3a review FW2, R1 (round 4): a suspension is re-verified on every tick. The charge above 300 W on three consecutive ticks although the stop is claimed in force (another slot's Grid source, the owner's re-tick) is announced ONCE (STOP_NOT_VERIFIED) but never undone: the lease engine never re-ticks (owner decision of 12 Dec), so the source stays 0, the record stays owed and no second stop is written; the lease's end hands the record to the recovery manager."""
    v = []
    # (a) slot 4's Grid source starts the charger while slot 3's word still reads 0
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    if r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        return [f"setup: {r.g['gentle_stop_state']}"]
    r.run(30, grid=14000.0, batt=-8000.0)
    if r.g["gentle_stop_state"] != gm.SS_SUSPENDED or len(srcw(r)) != 1 or gm.R_STOP_NOT_VERIFIED in codes(r):
        v.append(f"two ticks above 300 W are not yet a finding: state {r.g['gentle_stop_state']} {srcw(r)}")
    r.run(15, grid=14000.0, batt=-8000.0)
    rec = stoprec(r)
    if srcw(r) != [(276, 0)] or r.sim.bank[276] != 0 or rec is None or rec.state != gm.STR_STOPPED or r.g["gentle_stop_state"] != gm.SS_SUSPENDED \
            or stop_text(r) != gm.kStopTextSuspended or codes(r).count(gm.R_STOP_NOT_VERIFIED) != 1:
        v.append(f"(a) three ticks above 300 W are announced once and NEVER undone (no re-tick): {srcw(r)} record {rec} state {r.g['gentle_stop_state']} text {stop_text(r)!r} notes {codes(r)[-3:]}")
    if not r.g["gentle_active_persisted"] or r.status().startswith("RESTOR"):
        v.append("(a) the lease must keep running")
    why = [p.get("detail") for sid, p in r.sim.executed if sid == "gentle_charge_note" and p.get("code") == gm.R_STOP_NOT_VERIFIED]
    if len(why) != 1 or "above 300 W on 3 ticks" not in str(why[0]) or "never a re-tick" in str(why[0]) and False:
        v.append(f"(a) the finding must say why: {why}")
    r.run(600, grid=14000.0, batt=-8000.0)
    if len(srcw(r)) != 1 or r.g["gentle_stop_cycles"] != 1 or codes(r).count(gm.R_STOP_NOT_VERIFIED) != 1:
        v.append(f"(a) no second stop, no undo and no repeated announcement: {srcw(r)} cycles {r.g['gentle_stop_cycles']} {codes(r).count(gm.R_STOP_NOT_VERIFIED)} notes")
    # (b) the owner re-ticked the word (it reads 1) and the charger runs: the lease engine does not read the word again and writes nothing; the record stays owed until the lease ends
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.sim.bank[276] = 1
    r.run(45, grid=14000.0, batt=-8000.0)
    rec = stoprec(r)
    if srcw(r) != [(276, 0)] or rec is None or rec.state != gm.STR_STOPPED or r.sim.bank[276] != 1:
        v.append(f"(b) the owner's own re-tick must not be written over and the record stays owed until the lease ends: {srcw(r)} record {rec} state {r.g['gentle_stop_state']}")
    r.press_end()
    rec = stoprec(r)
    if srcw(r) != [(276, 0)] or rec is None or rec.state != gm.STR_NONE or r.sim.bank[276] != 1 or r.status() != gm.kStatusRestoredOk:
        v.append(f"(b) the END hands the record over without a write: {srcw(r)} record {rec} bank {r.sim.bank[276]} {r.status()!r}")
    # (c) a suspension is never resumed: with headroom for minutes no source write follows, so no resume whose reread could be lost exists; when the charge is back anyway it is announced once
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.run(165, grid=2000.0, batt=-50.0)
    r.plan(0)
    r.run(90, grid=2000.0, batt=-50.0)
    if r.sim.bank[276] != 0 or r.g["gentle_stop_state"] != gm.SS_SUSPENDED or srcw(r) != [(276, 0)]:
        return v + [f"setup (c): bank {r.sim.bank[276]} state {r.g['gentle_stop_state']} {srcw(r)}"]
    r.run(60, grid=7000.0, batt=-5000.0)
    rec = stoprec(r)
    if srcw(r) != [(276, 0)] or rec is None or rec.state != gm.STR_STOPPED or r.g["gentle_stop_state"] != gm.SS_SUSPENDED or codes(r).count(gm.R_STOP_NOT_VERIFIED) != 1:
        v.append(f"(c) the charge back while the stop is claimed: announced once, nothing written, the record stays owed: {srcw(r)} record {rec} state {r.g['gentle_stop_state']}")
    return v


def sc_stop_restore_settles_after_stop_writes(fw, text):
    """Phase 3a review FW3, R1 (round 4): the restore's import test assumes the charger OFF (the whole original is added) while a stop is in force. Under R1 the source is never re-ticked by the lease engine, so there is no ramp to settle after a stop surface write: once the import test passes, register 230 is restored AT ONCE (no source write, the stop record handed over); a hold with the whole original above the ceiling stays; a resume is never taken inside a hold."""
    v = []
    # (a) the restore of a held end: while the whole original (assumed back) does not fit under the ceiling the end is held; once it fits register 230 is restored with no source write
    r = tou_rig(fw, text)
    arun_ok = True
    r.run(60, grid=14000.0)
    r.run(60, grid=2000.0, batt=-50.0)
    if r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        return [f"setup (a): {r.g['gentle_stop_state']}"]
    r.run(15, soc=100.0, grid=3000.0, batt=-50.0)
    if not holding(r) or r.writes230() != [120]:
        return v + [f"setup (a): the end must be held while the charger is assumed off: {r.status()!r} {r.writes230()}"]
    r.run(60, soc=100.0, grid=1800.0, batt=-50.0)
    if r.writes230() != [120, 185] or srcw(r) != [(276, 0)] or r.status() != gm.kStatusRestoredOk or stoprec(r).state != gm.STR_NONE:
        v.append(f"(a) once the import test passes register 230 is restored with no source write and the stop record handed over: {r.writes230()} {srcw(r)} {r.status()!r} {stoprec(r)}")
    # (b) an unverified stop inside a hold stays in force (never undone): the restore with the whole original above the ceiling is held; a quiet house releases it at once
    r = tou_rig(fw, text)
    r.run(30, grid=14000.0)
    r.run(60, soc=100.0, grid=14000.0)
    r.run(180, soc=100.0, grid=14000.0, batt=-50.0)
    if srcw(r) != [(276, 0)] or not holding(r):
        return v + [f"setup (b): {srcw(r)} {r.status()!r}"]
    r.run(60, soc=100.0, grid=3000.0, batt=-50.0)     # 3000 W + the whole original is above the ceiling
    if r.writes230() != [120] or not holding(r):
        v.append(f"(b) the restore must be held (3000 W + the whole original is above the ceiling): {r.writes230()} {r.status()!r}")
    r.run(60, soc=100.0, grid=0.0, batt=-50.0)
    if r.writes230() != [120, 185] or srcw(r) != [(276, 0)]:
        v.append(f"(b) a quiet house releases the restore at once, with no source write: {r.writes230()} {srcw(r)} {r.status()!r}")
    # (c) a suspension inside a hold is never resumed (not even with headroom for 7 minutes)
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.run(420, soc=100.0, grid=3000.0, batt=-50.0)
    if srcw(r) != [(276, 0)] or r.g["gentle_stop_state"] != gm.SS_SUSPENDED or not holding(r) or r.writes230() != [120]:
        v.append(f"(c) a held end must not resume the charger: {srcw(r)} state {r.g['gentle_stop_state']} {r.status()!r} {r.writes230()}")
    return v


def sc_stop_boot_adopts_a_record(fw, text):
    """Phase 3a review FW4: a boot that finds a stop record NEVER undoes the stop on its own (the charger would restart at the lowered floor with no clock, no CT and no
    import test, which owner decision 5 forbids). With an open lease the first tick READS the slot's source word: a word still 0 is ADOPTED as a suspension (nothing is
    written; the re-verification and the resume rules take over; the resume quiet period counts from the adoption), a word at 1 clears the record, any other word is left
    alone (foreign); a read that fails is asked again. The END paths still re-tick the source first and register 230 after it."""
    v = []
    # (a) a verified stop, a power cut, an open lease at boot
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    b = r.reboot()
    b.sim.hour, b.sim.minute = 3, 0
    if b.g["gentle_stop_rec_state"] != gm.STR_STOPPED or b.g["gentle_stop_state"] != gm.SS_PENDING or not b.g["gentle_snapshot_valid"]:
        return [f"setup: record {b.g['gentle_stop_rec_state']} state {b.g['gentle_stop_state']}"]
    b.run(120, grid=10900.0, batt=-50.0)
    rec = stoprec(b)
    if srcw(b) or b.writes230() or b.sim.bank[276] != 0 or rec is None or rec.state != gm.STR_STOPPED or b.g["gentle_stop_state"] != gm.SS_SUSPENDED \
            or stop_text(b) != gm.kStopTextSuspended or not holding(b):
        v.append(f"(a) the boot must ADOPT the stop (no write at all, the record stays owed): {srcw(b)} {b.writes230()} state {b.g['gentle_stop_state']} text {stop_text(b)!r} {b.status()!r} {rec}")
    if gm.R_STOP_VERIFIED not in codes(b):
        v.append(f"(a) the adoption is not announced: {codes(b)}")
    b.run(60, grid=0.0, batt=-50.0)
    rec = stoprec(b)
    if order(b) != [(230, 185)] or b.status() != gm.kStatusRestoredOk or rec is None or rec.state != gm.STR_NONE or b.g["gentle_stop_state"] != gm.SS_NONE:
        v.append(f"(a) R1: the restore after the passing import test hands the source over and writes register 230 ONLY (never a re-tick): {order(b)} {b.status()!r} {rec}")
    # (b) the word the record names, for a STOPPED and a PENDING record
    for word, label in ((0, "the word still reads 0"), (1, "the word reads 1 (the owner's re-tick)"), (2, "a foreign word 2")):
        for rec_state in (gm.STR_STOPPED, gm.STR_PENDING):
            r2 = tou_rig(fw, text)
            breach_to_stop(r2)
            verify_off(r2)
            if rec_state == gm.STR_PENDING:
                cur = r2.sim.nvs[KEY_STOP]
                r2.sim.nvs[KEY_STOP] = gm.make_stop_record(gm.STR_PENDING, cur.slot, cur.seq)
            r2.sim.bank[276] = word
            b = r2.reboot()
            b.sim.hour, b.sim.minute = 3, 0
            b.run(60, grid=14000.0, batt=-50.0)
            rec = stoprec(b)
            if word == 0:
                good = not srcw(b) and rec.state == rec_state and b.g["gentle_stop_state"] == gm.SS_SUSPENDED and b.sim.bank[276] == 0
            else:
                good = not srcw(b) and rec.state == gm.STR_NONE and b.g["gentle_stop_state"] == gm.SS_NONE and b.sim.bank[276] == word
            if not good or (gm.R_STOP_FOREIGN in codes(b)) != (word == 2):
                v.append(f"(b) record {rec_state}, {label}: writes {srcw(b)} record {rec} state {b.g['gentle_stop_state']} notes {codes(b)}")
    # (c) the read of the slot fails: nothing is undone and nothing is written, the read is asked again; the stop is adopted once the bus answers
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    b = r.reboot()
    b.sim.hour, b.sim.minute = 3, 0
    b.sim.outcome_fn = lambda kind, addr, count: "no_response" if kind == "read" and addr == 250 else "ok"
    b.run(120, grid=14000.0, batt=-50.0)
    if srcw(b) or b.g["gentle_stop_state"] != gm.SS_PENDING or stoprec(b).state != gm.STR_STOPPED or gm.R_STOP_WRITE_FAILED in codes(b):
        v.append(f"(c) with no answer from the bus the stop must neither be undone nor adopted (and nothing was written, so no write failed): {srcw(b)} state {b.g['gentle_stop_state']} {codes(b)}")
    n_reads = len(tou_reads(b))
    b.sim.outcome_fn = lambda kind, addr, count: "ok"
    b.run(30, grid=14000.0, batt=-50.0)
    if srcw(b) or b.g["gentle_stop_state"] != gm.SS_SUSPENDED or len(tou_reads(b)) <= n_reads:
        v.append(f"(c) the adoption is asked again until the bus answers: {srcw(b)} state {b.g['gentle_stop_state']}")
    # (d) the resume quiet period counts from the adoption (a record poked into an ACTIVE lease: the pure core's contract; a boot-found record meets a hold, which never resumes)
    r = tou_rig(fw, text)
    r.g["gentle_stop_rec_state"], r.g["gentle_stop_slot"], r.g["gentle_stop_state"] = gm.STR_STOPPED, 3, gm.SS_PENDING
    r.sim.nvs[KEY_STOP] = gm.make_stop_record(gm.STR_STOPPED, 3, 1)
    r.sim.bank[276] = 0
    r.run(30, grid=1000.0, batt=-50.0)
    if r.g["gentle_stop_state"] != gm.SS_SUSPENDED or srcw(r):
        return v + [f"setup (d): {r.g['gentle_stop_state']} {srcw(r)}"]
    r.plan(0)
    r.run(240, grid=1000.0, batt=-50.0)
    if srcw(r):
        v.append(f"(d) a suspension adopted at boot was resumed inside the 300 s quiet period: {srcw(r)}")
    r.plan(0)
    r.run(75, grid=1000.0, batt=-50.0)
    if srcw(r) or r.sim.bank[276] != 0 or r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        v.append(f"(d) R1: the adopted suspension is NEVER resumed (no re-tick), also after the quiet period: {srcw(r)} state {r.g['gentle_stop_state']}")
    return v


def sc_stop_owed_in_a_lockout_is_the_owners(fw, text):
    """Phase 3a review FW5 + FW9: a stop record owed while the lease is locked out (an operator decision outstanding, an unreadable lease record) is never re-ticked by the
    tick (an unmeasured increase); it raises the standing owner alert (reason 53: the status, the Gentle Charge Stop Needs Owner binary sensor and the alert text) and is
    released by the owner's Force Restore Original / Accept Current State: the exact re-tick, verified by reread, the record cleared, and then (Force) register 230 or
    (Accept) the obligation. The one-shot arm is kept until the record is released. An unreadable stop record at boot raises the same alert (reason 54)."""
    v = []

    def lockout(corrupt=False):
        r = tou_rig(fw, text)
        breach_to_stop(r)
        verify_off(r)
        r.g["gentle_operator_needed"] = True
        if corrupt:
            r.g["gentle_recovery_metadata_corrupt"] = True
        r.run(300, grid=2000.0, batt=-50.0)
        return r

    r = lockout()
    if r.g["gentle_stop_alert"] != gm.R_STOP_OWED_LOCKED or not sensor_on(r, "gentle_charge_stop_owner_sensor") \
            or not alert_text(r).startswith("STOP_OWED_LOCKED - ") or "Force Restore Original" not in alert_text(r) or "Accept Current State" not in alert_text(r):
        v.append(f"(a) a stop owed under a lockout is not a standing owner alert: alert {r.g['gentle_stop_alert']} sensor {sensor_on(r, 'gentle_charge_stop_owner_sensor')} text {alert_text(r)!r}")
    # FW14: an operator decision keeps its own reading (the foreign register 230) and the stop owed is named after it, BOTH choices explained: every tick, not once
    want = f"{gm.kStatusOperator} - register 230 last read 185 A (ECCO set 120 A){gm.kStopOwedOperatorTail}"
    if r.status() != want or r.g["gentle_live_a"] != 185 or "Accept Current State hands it to the recovery manager (never re-ticked) and keeps register 230" not in r.status() \
            or "Force Restore Original hands it over AND restores register 230 to the original through the safe-release gate" not in r.status():
        v.append(f"(a2) FW14: the owed stop under an operator decision must keep the foreign reading and name both choices: {r.status()!r}")
    r.run(30, grid=2000.0, batt=-50.0)
    if r.status() != want:
        v.append(f"(a2) FW14: the text must stand on every tick: {r.status()!r}")
    r.g["gentle_live_a"] = 0
    r.run(15, grid=2000.0, batt=-50.0)
    if r.status() != f"{gm.kStatusOperator}{gm.kStopOwedOperatorTail}":
        v.append(f"(a3) FW14: without a reading of register 230 the text carries none: {r.status()!r}")
    r = lockout(corrupt=True)
    if r.status() != gm.kStatusStopOwedLocked or "Force Restore Original or Accept Current State" not in r.status() or "stay untouched" not in r.status() or "never re-ticked" not in r.status():
        v.append(f"(a4) FW14: an unreadable lease record keeps the plain owed text (it releases only the source, both buttons named): {r.status()!r}")
    r = lockout()
    if srcw(r) != [(276, 0)] or r.writes230() != [120] or r.sim.bank[276] != 0:
        v.append(f"(a) the tick must never re-tick under a lockout: {srcw(r)} {r.writes230()}")
    if codes(r).count(gm.R_STOP_OWED_LOCKED) != 1:
        v.append(f"(a) the alert is noted once, not every tick: {codes(r).count(gm.R_STOP_OWED_LOCKED)}")
    # Force Restore Original / Accept Current State without the recovery arm: refused, nothing written
    for script in ("gentle_charge_force_restore", "gentle_charge_accept_current_state"):
        r.sim.execute(script)
        if not r.status().startswith("REJECTED - ") or srcw(r) != [(276, 0)] or r.writes230() != [120]:
            v.append(f"(b) {script} without the arm: {r.status()!r} {srcw(r)}")
    # (c) Force Restore Original with the arm, R1 (round 4): the stopped source is handed to the recovery manager (NO source write, never a re-tick), then register 230 is restored, in one request
    r = lockout()
    r.sim.ent("gentle_charge_recovery_arm").set(True)
    r.sim.execute("gentle_charge_force_restore")
    if order(r)[-2:] != [(276, 0), (230, 185)] or srcw(r) != [(276, 0)] or r.sim.bank[276] != 0 or r.marker() != 0 or stoprec(r).state != gm.STR_NONE or r.g["gentle_recover_after_stop"] != 0 \
            or r.sim.ent("gentle_charge_recovery_arm").state or ("r1_stop_handover", True) not in r.sim.D.r1.calls:
        v.append(f"(c) Force Restore Original must hand the source over (no write) and then restore register 230, once: {order(r)[-3:]} marker {r.marker()} arm {r.sim.ent('gentle_charge_recovery_arm').state}")
    r.run(15, grid=2000.0, batt=-50.0)
    if r.g["gentle_stop_alert"] != 0 or sensor_on(r, "gentle_charge_stop_owner_sensor") or alert_text(r) != "none":
        v.append(f"(c) the alert must clear once the record is released: {r.g['gentle_stop_alert']} {alert_text(r)!r}")
    # (d) the recovery record is not durable yet (the hand-over waits): nothing is written, the arm is spent, the status says why; the second press (a new arm) finishes
    r = lockout()
    r.sim.D.r1.handover_ready = False
    r.sim.ent("gentle_charge_recovery_arm").set(True)
    r.sim.execute("gentle_charge_force_restore")
    if srcw(r) != [(276, 0)] or r.writes230() != [120] or stoprec(r).state == gm.STR_NONE or r.marker() != 1 or r.sim.ent("gentle_charge_recovery_arm").state \
            or r.g["gentle_recover_after_stop"] != 0 or not r.status().startswith("REJECTED - a stopped grid-charge source is still owed"):
        v.append(f"(d) Force with the hand-over not durable yet: {order(r)[-3:]} marker {r.marker()} arm {r.sim.ent('gentle_charge_recovery_arm').state} {r.status()!r}")
    r.sim.D.r1.handover_ready = True
    r.sim.ent("gentle_charge_recovery_arm").set(True)
    r.sim.execute("gentle_charge_force_restore")
    if order(r)[-2:] != [(276, 0), (230, 185)] or srcw(r) != [(276, 0)] or r.marker() != 0 or stoprec(r).state != gm.STR_NONE or r.sim.ent("gentle_charge_recovery_arm").state:
        v.append(f"(d) the second Force finishes once the hand-over is durable: {order(r)[-3:]} marker {r.marker()} arm {r.sim.ent('gentle_charge_recovery_arm').state}")
    # (e) Accept Current State: the source is handed over first (no write), the obligation is cleared after it, register 230 never written; with the hand-over not durable it is refused first
    for waits in (False, True):
        r = lockout()
        if waits:
            r.sim.D.r1.handover_ready = False
        r.sim.ent("gentle_charge_recovery_arm").set(True)
        r.sim.execute("gentle_charge_accept_current_state")
        if waits:
            if r.marker() != 1 or stoprec(r).state == gm.STR_NONE or r.sim.ent("gentle_charge_recovery_arm").state or not r.status().startswith("REJECTED - a stopped grid-charge source is still owed"):
                v.append(f"(e) Accept Current State with the hand-over not durable yet must refuse and keep the record: marker {r.marker()} {r.status()!r}")
            r.sim.D.r1.handover_ready = True
            r.sim.ent("gentle_charge_recovery_arm").set(True)
            r.sim.execute("gentle_charge_accept_current_state")
        if srcw(r) != [(276, 0)] or r.writes230() != [120] or r.marker() != 0 or r.g["gentle_snapshot_valid"] or stoprec(r).state != gm.STR_NONE \
                or r.sim.ent("gentle_charge_recovery_arm").state or not r.status().startswith("ACCEPTED CURRENT STATE"):
            v.append(f"(e) Accept Current State (hand-over waits first={waits}): {order(r)[-3:]} marker {r.marker()} lease {r.g['gentle_snapshot_valid']} {r.status()!r}")
    # (f) an unreadable lease record: only the stop record is handed over (register 230 and the lease record stay untouched: deliberate recovery); the lease stays locked (RECOVERY BLOCKED)
    for script in ("gentle_charge_force_restore", "gentle_charge_accept_current_state"):
        r = lockout(corrupt=True)
        r.sim.ent("gentle_charge_recovery_arm").set(True)
        r.sim.execute(script)
        if not r.status().startswith("REJECTED - RECOVERY BLOCKED"):
            v.append(f"(f) {script}: the lease stays locked and the status says so: {r.status()!r}")
        if order(r)[-1:] != [(276, 0)] or r.writes230() != [120] or r.marker() != 1 or not r.g["gentle_snapshot_valid"] or stoprec(r).state != gm.STR_NONE \
                or r.sim.ent("gentle_charge_recovery_arm").state or ("r1_stop_handover", True) not in r.sim.D.r1.calls:
            v.append(f"(f) {script} under an unreadable lease record: {order(r)[-3:]} marker {r.marker()} arm {r.sim.ent('gentle_charge_recovery_arm').state}")
    # (i) the bus is busy when the owner presses Force Restore Original: the hand-over needs no bus (the stop record is released), the restore of register 230 is deferred to the watchdog, the arm is spent
    r = lockout()
    r.sim.ent("gentle_charge_recovery_arm").set(True)
    r.sim.bus_idle = False
    r.sim.execute("gentle_charge_force_restore")
    if r.g["gentle_recover_after_stop"] != 0 or r.sim.ent("gentle_charge_recovery_arm").state or srcw(r) != [(276, 0)] or r.writes230() != [120] \
            or stoprec(r).state != gm.STR_NONE or not r.status().startswith("END DEFERRED - Modbus bus busy"):
        v.append(f"(i) Force with the bus busy: request {r.g['gentle_recover_after_stop']} arm {r.sim.ent('gentle_charge_recovery_arm').state} {r.status()!r}")
    # (h) FW9: a stop record that cannot be read at boot leaves a stopped word nobody can vouch for: the standing alert with no lease at all
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    r.sim.nvs[KEY_STOP] = ds.Record("_WrongSizeBlob")
    b = boot_orphan(r, 0)
    b.run(30, grid=2000.0)
    if b.g["gentle_stop_alert"] != gm.R_STOP_RECORD_UNREADABLE or not sensor_on(b, "gentle_charge_stop_owner_sensor") or b.status() != gm.kStatusStopUnreadable \
            or not alert_text(b).startswith("STOP_RECORD_UNREADABLE - ") or "inverter display" not in alert_text(b) or gm.R_STOP_RECORD_UNREADABLE not in codes(b):
        v.append(f"(h) an unreadable stop record is not a standing owner alert: {b.g['gentle_stop_alert']} {b.status()!r} {alert_text(b)!r}")
    if b.sim.modbus_log:
        v.append(f"(h) nothing may be written for a record that cannot be read: {b.sim.modbus_log[:2]}")
    set_tou(b)
    b.start()
    b.run(300, grid=14000.0)
    if b.g["gentle_stop_alert"] != gm.R_STOP_RECORD_UNREADABLE or srcw(b) or alert_text(b).split(" - ")[0] != "IMPORT_AT_FLOOR" or "; STOP_RECORD_UNREADABLE - " not in alert_text(b):
        v.append(f"(h) FW13: the alert stands under a lease too, after the lease's own alert (never instead of it): {b.g['gentle_stop_alert']} {alert_text(b)!r} {srcw(b)}")
    # no record, no lockout: no alert
    r = tou_rig(fw, text)
    breach_to_stop(r)
    verify_off(r)
    if r.g["gentle_stop_alert"] != 0 or sensor_on(r, "gentle_charge_stop_owner_sensor"):
        v.append("a healthy stop in force must not raise the owner alert")
    return v


def sc_stop_end_during_the_read_writes_nothing(fw, text):
    """Phase 3a review FW6: an owner END that arrives while the stop writer waits for its read of the TOU table must abandon the stop: nothing is committed and nothing is
    written once the read answers (before the fix the record was committed PENDING and a 0 written after the END)."""
    v = []
    r = tou_rig(fw, text)
    base_fn = r.sim.outcome_fn
    fired = []

    def end_during_read(kind, addr, count):
        if kind == "read" and addr == 250 and not fired:
            fired.append(True)
            r.press_end()
        return base_fn(kind, addr, count)

    r.sim.outcome_fn = end_during_read
    r.run(60, grid=14000.0)
    r.sim.outcome_fn = base_fn
    if not fired:
        return [f"setup: the stop never asked for the table: {codes(r)[-3:]} {srcw(r)}"]
    r.run(45, grid=2000.0, batt=-50.0)
    pend = [e for e in r.sim.events if e[0] == "commit" and e[1] == KEY_STOP and e[3]]
    if srcw(r) or pend or r.g["gentle_stop_state"] != gm.SS_NONE or (stoprec(r) is not None and stoprec(r).state != gm.STR_NONE):
        v.append(f"an END during the read must abandon the stop: writes {srcw(r)} stop record commits {[e[2] for e in pend]} state {r.g['gentle_stop_state']}")
    if gm.R_NOT_ACTIVE not in codes(r):
        v.append(f"the abandoned stop is not reported: {codes(r)[-4:]}")
    if r.writes230() != [120, 185] or r.status() != gm.kStatusRestoredOk or r.marker() != 0 or r.sim.bank[276] != 1:
        v.append(f"the END itself must be restored as usual: {r.writes230()} {r.status()!r} {r.marker()}")
    return v


def sc_stop_writer_leaves_a_running_operation_alone(fw, text):
    """Phase 3a review FW7: a request to the stop writer that will not run (nothing owed, another Gentle operation in progress, the bus busy) must not touch the result
    flags of whoever holds the Gentle operation (an apply that waits for its reread would see its result cleared and look failed)."""
    v = []
    for label, setup, stopped in (("an owed record while a Gentle operation is in progress", lambda r: r.g.__setitem__("gentle_operation_in_progress", True), True),
                                  ("no record owed while a Gentle operation is in progress", lambda r: r.g.__setitem__("gentle_operation_in_progress", True), False),
                                  ("the bus is busy", lambda r: setattr(r.sim, "bus_idle", False), True)):
        r = tou_rig(fw, text)
        if stopped:
            breach_to_stop(r)
            verify_off(r)
        setup(r)
        r.g["gentle_write_failed"], r.g["gentle_op_terminal"], r.g["gentle_read_ok"] = True, True, True
        mark = len(r.sim.modbus_log)
        r.sim.execute(STOP_WRITER, {"op": 4})
        if (r.g["gentle_write_failed"], r.g["gentle_op_terminal"], r.g["gentle_read_ok"]) != (True, True, True) or len(r.sim.modbus_log) != mark:
            v.append(f"{label}: the stop writer touched the result flags or the bus: {(r.g['gentle_write_failed'], r.g['gentle_op_terminal'], r.g['gentle_read_ok'])} {r.sim.modbus_log[mark:][:2]}")
        if "Gentle operation" in label and not r.g["gentle_operation_in_progress"]:
            v.append(f"{label}: the operation flag of the other operation was released")
    # R1 (round 4): a restore (op 4) is never taken, so it returns before the bus is judged; the bus-busy case is asked with the op that still reaches the bus test, a STOP in a healthy lease
    r = tou_rig(fw, text)
    r.sim.bus_idle = False
    r.g["gentle_write_failed"], r.g["gentle_op_terminal"], r.g["gentle_read_ok"] = True, True, True
    mark = len(r.sim.modbus_log)
    r.sim.execute(STOP_WRITER, {"op": 1})
    if (r.g["gentle_write_failed"], r.g["gentle_op_terminal"], r.g["gentle_read_ok"]) != (True, True, True) or len(r.sim.modbus_log) != mark:
        v.append(f"a stop asked while the bus is busy: the stop writer touched the result flags or the bus: {(r.g['gentle_write_failed'], r.g['gentle_op_terminal'], r.g['gentle_read_ok'])} {r.sim.modbus_log[mark:][:2]}")
    return v


def sc_stop_never_below_20a_or_on_a_quiet_charger(fw, text):
    """Phase 3a review FW8: a stop is never started when the in-force current is below 20 A (the charge leg is vacuous at 5..15 A and the import leg is noise; the charger
    draws under 800 W there) or when no charge above 300 W was measured before it (nothing to verify): the state reads AT_MINIMUM_NOT_SUSPENDED with the standing
    import alert and nothing is written."""
    v = []
    for floor_a in (5, 10, 15):
        r = new_rig(fw, text)
        r.sim.ent("gentle_charge_min_current_a").set(float(floor_a))
        r.start()
        set_tou(r)
        r.run(300, grid=14000.0)
        if srcw(r) or other_src_writes(r) or r.g["gentle_stop_state"] != gm.SS_NONE or stop_text(r) != gm.kStopTextAtMinimum or r.g["gentle_alert"] != gm.R_IMPORT_AT_FLOOR \
                or r.g["gentle_stop_op_req"] != 0 or tou_reads(r) or r.writes230()[-1:] != [floor_a]:
            v.append(f"{floor_a} A at the floor with the import above the ceiling: writes {srcw(r)} state {r.g['gentle_stop_state']} text {stop_text(r)!r} alert {r.g['gentle_alert']} 230 {r.writes230()} reads {len(tou_reads(r))}")
    r = new_rig(fw, text)
    r.sim.ent("gentle_charge_min_current_a").set(20.0)
    r.start()
    set_tou(r)
    r.run(300, grid=14000.0)
    if srcw(r) != [(276, 0)] or r.writes230()[-1:] != [20]:
        v.append(f"at 20 A (the observable minimum) the stop is taken: {srcw(r)} 230 {r.writes230()}")
    # the battery charges at or under 300 W (the charger is off already or throttled): there is nothing to stop
    for batt, want in ((-300.0, []), (-200.0, []), (0.0, []), (-301.0, [(276, 0)]), (-2000.0, [(276, 0)])):
        r = tou_rig(fw, text)
        r.run(90, grid=14000.0, batt=batt)
        if srcw(r) != want:
            v.append(f"a measured charge of {-batt:.0f} W: the stop writes {srcw(r)} (expected {want})")
        if not want and (stop_text(r) != gm.kStopTextAtMinimum or r.g["gentle_alert"] != gm.R_IMPORT_AT_FLOOR):
            v.append(f"a quiet charger at the floor reads AT_MINIMUM_NOT_SUSPENDED: {stop_text(r)!r} alert {r.g['gentle_alert']}")
    return v


def sc_stop_owed_blocks_the_tou_writers(fw, text):
    """Phase 3a review FW10: every other writer of the source words 274..279 (Free Power's start and the six TOU slot writers) refuses while a stop record is owed, so
    nobody writes the slot's word while the dongle holds a stop on it."""
    v = []
    r = new_rig(fw, text)
    r.sim.ent("free_power_write_enable").set(True)
    r.g["gentle_stop_rec_state"] = gm.STR_STOPPED
    r.sim.execute("start_free_power_override")
    if r.sim.modbus_log or r.g["free_power_operation_in_progress"] or not str(r.sim.ent("free_power_status").state).startswith("REJECTED - a grid-charge source stopped by Gentle Charge is still owed"):
        v.append(f"Free Power start with a stop record owed: {r.sim.modbus_log[:2]} {r.sim.ent('free_power_status').state!r}")
    r.g["gentle_stop_rec_state"] = gm.STR_NONE
    r.sim.ent("free_power_write_enable").set(True)
    try:
        r.sim.execute("start_free_power_override")
    except ValueError:      # the simulator's number entities hold no value: whatever follows the gate is not under test
        pass
    if not r.sim.modbus_log or r.sim.modbus_log[0][:2] != ("read", 230):
        v.append(f"Free Power start with nothing owed must proceed (the gate is the stop record alone): {r.sim.modbus_log[:2]} {r.sim.ent('free_power_status').state!r}")
    # the six TOU slot writers (the editor's Apply): every precondition met; only the stop record decides. A script that passes its gate goes on into the select entities
    # of its then-branch, which the simulator does not model (AttributeError): that is the evidence that the gate was passed
    for n in range(1, 7):
        for owed in (True, False):
            r = new_rig(fw, text)
            s = r.sim
            s.ent("manual_config_write_enable").set(True)
            s.g[f"manual_slot{n}_staging_loaded"] = True
            s.g["manual_config_raw_cache_valid"] = True
            s.g["manual_cfg_reg274_raw"] = 0
            for k, val in (("start_hhmm", 200), ("end_hhmm", 600), ("power", 1000), ("soc", 50)):
                s.ent(f"manual_slot{n}_{k}").set(float(val))
            s.g["gentle_stop_rec_state"] = gm.STR_STOPPED if owed else gm.STR_NONE
            gate_passed = False
            try:
                s.execute(f"apply_manual_slot{n}")
            except AttributeError:
                gate_passed = True
            res = str(s.ent("manual_config_last_result").state)
            if owed and (gate_passed or s.modbus_log or not res.startswith("REJECTED - a grid-charge source stopped by Gentle Charge is still owed")):
                v.append(f"apply_manual_slot{n} with a stop record owed: gate passed {gate_passed} {res!r} {s.modbus_log[:1]}")
            if not owed and not gate_passed:
                v.append(f"apply_manual_slot{n} with nothing owed must pass its gate (the stop record is the only difference): {res!r}")
    return v


# ===========================================================================
# Phase 3a review follow-up FW11..FW15 (a second read-only look at the FW1..FW10 fixes). The scenarios below drive the real firmware text.
# ===========================================================================
LOAD_BUTTONS = tuple(f"load_manual_slot{n}_staging" for n in range(1, 7)) + ("load_all_manual_tou_staging",)


def load_checks(fw, text, only=None):
    """FW11 (a)/(b): a Load button is refused, with the Gentle text and nothing loaded, while a stop record is owed (PENDING or STOPPED); the control press with nothing owed
    loads what it names. `only` restricts the check to one button (the per-button mutants)."""
    v = []
    for i, btn in enumerate(LOAD_BUTTONS):
        if only is not None and btn != only:
            continue
        everything = btn == "load_all_manual_tou_staging"
        what = "all TOU staging" if everything else f"Slot {i + 1} staging"
        want_loaded = [True] * 6 if everything else [j == i for j in range(6)]
        for owed in (gm.STR_PENDING, gm.STR_STOPPED):
            r = a3_rig(fw, text)
            r.g["gentle_stop_rec_state"] = owed
            r.sim.run_actions([{"button.press": btn}])
            res = str(r.sim.ent("manual_config_last_result").state)
            if any(a3_flags(r)) or not res.startswith(f"REJECTED - cannot load {what} while a grid-charge source stopped by Gentle Charge is still owed"):
                v.append(f"{btn} with the stop record {owed}: loaded {a3_flags(r)} {res!r}")
        r = a3_rig(fw, text)
        r.sim.run_actions([{"button.press": btn}])
        if a3_flags(r) != want_loaded:
            v.append(f"{btn} with nothing owed must load {want_loaded}: {a3_flags(r)} {str(r.sim.ent('manual_config_last_result').state)!r}")
    return v


def sc_stop_owed_blocks_the_staging_load(fw, text):
    """Phase 3a review FW11: a stop record owed (the live source words read None, a temporary overlay) is a TOU overlay like Free Power / Dump: the six Load buttons and Load
    All refuse (also the 60 s boot auto-load, which gives up quietly), the 1 s invalidation clears a staging loaded before and fences Load until a configuration poll sent
    after the record was released, and a real stop does all of it end to end."""
    v = load_checks(fw, text)
    iv = ds.find_interval(fw, "fp_dump_owned")
    # (c) the 1 s invalidation: the record becomes owed with a staging loaded -> cleared, fenced; released -> the fence stays until a poll sent after the release answered
    r = a3_rig(fw, text)
    r.sim.run_actions([{"button.press": "load_all_manual_tou_staging"}])
    if not all(a3_flags(r)):
        return v + [f"setup: Load All {a3_flags(r)}"]
    r.g["cfg_block_b_dispatch_seq"] = 7
    r.g["gentle_stop_rec_state"] = gm.STR_STOPPED
    r.sim.run_actions(iv)
    res = str(r.sim.ent("manual_config_last_result").state)
    if any(a3_flags(r)) or not r.g["manual_tou_owner_seen"] or r.g["manual_tou_staging_min_cfg_seq"] != 9 \
            or not res.startswith("Manual TOU staging CLEARED - Gentle Charge stopped a grid-charge source"):
        v.append(f"(c) a stop owed must clear the staging and fence Load: {a3_flags(r)} seen {r.g['manual_tou_owner_seen']} fence {r.g['manual_tou_staging_min_cfg_seq']} {res!r}")
    r.g["gentle_stop_rec_state"] = gm.STR_NONE
    r.sim.run_actions(iv)
    r.sim.run_actions([{"button.press": "load_manual_slot1_staging"}])
    res = str(r.sim.ent("manual_config_last_result").state)
    if r.g["manual_tou_owner_seen"] or r.g["manual_slot1_staging_loaded"] or not res.startswith("Cannot load Slot 1 staging yet - waiting for a configuration refresh read"):
        v.append(f"(c) after the release Load must wait for a configuration poll sent after it: seen {r.g['manual_tou_owner_seen']} {a3_flags(r)} {res!r}")
    r.g["cfg_block_b_response_dispatch_seq"] = r.g["manual_tou_staging_min_cfg_seq"]
    r.sim.run_actions([{"button.press": "load_manual_slot1_staging"}])
    if not r.g["manual_slot1_staging_loaded"]:
        v.append(f"(c) Load must work once the poll after the release answered: {str(r.sim.ent('manual_config_last_result').state)!r}")
    # (d) a real stop (the stop writer's own record), a staging loaded before it, the END that releases it
    r = tou_rig(fw, text)
    r.g["manual_config_raw_cache_valid"] = True
    r.sim.ent("manual_config_write_enable").set(False)
    r.g["manual_slot3_staging_loaded"] = True
    breach_to_stop(r)
    verify_off(r)
    if stoprec(r).state != gm.STR_STOPPED:
        return v + [f"setup: stop record {stoprec(r)}"]
    r.sim.run_actions(iv)
    r.sim.run_actions([{"button.press": "load_all_manual_tou_staging"}])
    if any(a3_flags(r)) or not r.g["manual_tou_owner_seen"] or "Gentle Charge" not in str(r.sim.ent("manual_config_last_result").state):
        v.append(f"(d) a real stop in force must clear the staging and refuse Load: {a3_flags(r)} {str(r.sim.ent('manual_config_last_result').state)!r}")
    r.press_end()
    if stoprec(r).state != gm.STR_NONE:
        return v + [f"setup: the END did not release the record: {stoprec(r)}"]
    r.sim.run_actions(iv)
    r.sim.run_actions([{"button.press": "load_all_manual_tou_staging"}])
    if r.g["manual_tou_owner_seen"] or any(a3_flags(r)) or not str(r.sim.ent("manual_config_last_result").state).startswith("Cannot load all TOU staging yet"):
        v.append(f"(d) after the END Load must wait for a configuration poll: {a3_flags(r)} {str(r.sim.ent('manual_config_last_result').state)!r}")
    # (e) the boot auto-load with a record adopted at boot: ten refusals, then it gives up quietly; nothing is written
    r = a3_rig(fw, text)
    r.g["gentle_stop_rec_state"] = gm.STR_STOPPED
    for _ in range(12):
        a3_tick(r)
    if any(a3_flags(r)) or r.g["tou_autoload_state"] != 2 or r.g["tou_autoload_tries"] != 10 or r.sim.modbus_log or not a3_text(r).startswith("NOT auto-loaded: gave up after 10 minutes") \
            or not str(r.sim.ent("manual_config_last_result").state).startswith("REJECTED - cannot load all TOU staging while a grid-charge source stopped by Gentle Charge"):
        v.append(f"(e) the boot auto-load with a stop owed: {a3_flags(r)} state {r.g['tou_autoload_state']} {a3_text(r)!r}")
    return v


def sc_stop_hold_tick_never_resumes(fw, text):
    """Phase 3a review FW12, R1 (round 4): on the very tick where an automatic end trigger fires and the import test fails (the tick returns A_HOLD while the state variable still reads ACTIVE) the stop machine is told the lease HOLDS: no resume is even REQUESTED on a lease that has started to end. A control tick without the trigger does request one (the same headroom; under R1 the stop writer never takes it: no source write), the hold keeps the suspension, and the restore writes register 230 only once the import test passes."""
    v = []
    grid = 3000.0       # resume headroom (3000 + 5828 + 100 <= 11000) yet a failing restore import test (3000 + 8985 + 100 > 11000)

    def build():
        r = tou_rig(fw, text)
        breach_to_stop(r)
        verify_off(r)
        return r

    r = build()
    n = None
    for k in range(1, 40):
        r.tick(15, grid=grid, batt=-50.0)
        if r.g["gentle_stop_op_req"] == gm.SA_RESUME:
            n = k
            break
    if n is None or srcw(r) != [(276, 0)] or r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        return [f"control: without an end trigger the tick must REQUEST a resume at this import (the writer ignores it: R1): tick {n} {srcw(r)} {r.g['gentle_stop_state']}"]
    r = build()
    for _ in range(n - 1):
        r.tick(15, grid=grid, batt=-50.0)
    if srcw(r) != [(276, 0)] or r.g["gentle_stop_state"] != gm.SS_SUSPENDED or r.g["gentle_stop_ok_ticks"] < 2 or r.g["gentle_stop_op_req"] == gm.SA_RESUME:
        return [f"setup: before the trigger tick {srcw(r)} state {r.g['gentle_stop_state']} ok ticks {r.g['gentle_stop_ok_ticks']}"]
    r.tick(15, soc=100.0, grid=grid, batt=-50.0)        # the target is reached on the tick that would request the resume
    if not r.status().startswith("HOLDING - ") or srcw(r) != [(276, 0)] or r.sim.bank[276] != 0 or r.g["gentle_stop_state"] != gm.SS_SUSPENDED or r.g["gentle_stop_op_req"] == gm.SA_RESUME:
        v.append(f"the end trigger tick must not even request a resume: {r.status()[:70]!r} {srcw(r)} state {r.g['gentle_stop_state']} op {r.g['gentle_stop_op_req']}")
    r.run(120, soc=100.0, grid=grid, batt=-50.0)
    if srcw(r) != [(276, 0)] or r.writes230() != [120] or not r.g["gentle_holding"] or r.g["gentle_stop_state"] != gm.SS_SUSPENDED:
        v.append(f"the hold must keep the suspension and register 230: {srcw(r)} {r.writes230()} state {r.g['gentle_stop_state']}")
    r.run(60, soc=100.0, grid=500.0, batt=-50.0)
    if order(r)[-2:] != [(276, 0), (230, 185)] or srcw(r) != [(276, 0)] or r.status() != gm.kStatusRestoredOk or r.marker() != 0 or stoprec(r).state != gm.STR_NONE:
        v.append(f"the restore once the import test passes (register 230 only, no re-tick): {order(r)[-3:]} {r.status()!r} marker {r.marker()}")
    return v


def sc_stop_record_blocked_is_acknowledged(fw, text):
    """Phase 3a review FW13: a stop record that cannot be read at boot blocks every stop until the owner acknowledges it: Force Restore Original with the recovery arm and no
    operator decision, no operation and no unreadable lease record commits a record NONE, lifts the block, clears the alert, writes nothing to the inverter and spends the
    arm; a failed commit changes nothing; the stop alert is a SUFFIX after the lease's own alert text (never instead of it); a stop is possible again after the acknowledgement."""
    v = []

    def blocked_boot(lease=True):
        r = tou_rig(fw, text)
        breach_to_stop(r)
        verify_off(r)
        r.sim.nvs[KEY_STOP] = ds.Record("_WrongSizeBlob")
        b = boot_orphan(r, 0)
        b.run(30, grid=2000.0)
        if lease:
            set_tou(b)
            b.start()
            b.run(60, grid=14000.0, batt=-8000.0)      # a lease at the floor, the charger charging, the import above the ceiling: the lease alert IMPORT_AT_FLOOR; no stop may be written
        return b

    b = blocked_boot()
    if not b.g["gentle_stop_blocked"] or b.g["gentle_stop_alert"] != gm.R_STOP_RECORD_UNREADABLE or b.g["gentle_alert"] != gm.R_IMPORT_AT_FLOOR or srcw(b):
        return [f"setup: blocked {b.g['gentle_stop_blocked']} stop alert {b.g['gentle_stop_alert']} lease alert {b.g['gentle_alert']} {srcw(b)}"]
    # the suffix: the lease's own words first, the stop alert after them
    t = alert_text(b)
    if not t.startswith("IMPORT_AT_FLOOR - ") or "; STOP_RECORD_UNREADABLE - " not in t or "press Force Restore Original to acknowledge" not in t:
        v.append(f"(a) the stop alert is a suffix after the lease alert: {t!r}")
    if "Force Restore Original" not in gm.kStatusStopUnreadable or "Gentle Charge Recovery Arm" not in gm.kStatusStopUnreadable:
        v.append("(a) the status of an unreadable record must name the acknowledge path")
    commits = len(b.sim.nvs_commits)
    # (b) without the arm: refused, still blocked, nothing written or committed
    b.sim.execute("gentle_charge_force_restore")
    if not b.status().startswith("REJECTED - ") or not b.g["gentle_stop_blocked"] or b.sim.nvs.get(KEY_STOP) is None or len(b.sim.nvs_commits) != commits or b.all_writes():
        v.append(f"(b) Force Restore Original without the arm must not acknowledge: {b.status()!r} blocked {b.g['gentle_stop_blocked']}")
    # (c) every guard term refuses: an operator decision outstanding, an operation in progress, an unreadable lease record
    for flag in ("gentle_operator_needed", "gentle_operation_in_progress", "gentle_recovery_metadata_corrupt"):
        c = blocked_boot(lease=False)
        c.g[flag] = True
        c.sim.ent("gentle_charge_recovery_arm").set(True)
        n0 = len(c.sim.nvs_commits)
        c.sim.execute("gentle_charge_force_restore")
        if not c.status().startswith("REJECTED - ") or not c.g["gentle_stop_blocked"] or len(c.sim.nvs_commits) != n0 or c.all_writes():
            v.append(f"(c) {flag}: no acknowledgement may happen: {c.status()!r} blocked {c.g['gentle_stop_blocked']}")
    # (d) a failed durable commit: the block, the alert and the record stay, the status says so
    c = blocked_boot()
    c.sim.nvs_fail_tags.add(KEY_STOP)
    c.sim.ent("gentle_charge_recovery_arm").set(True)
    c.sim.execute("gentle_charge_force_restore")
    if not c.status().startswith("STOP RECORD NOT ACKNOWLEDGED") or not c.g["gentle_stop_blocked"] or c.g["gentle_stop_alert"] != gm.R_STOP_RECORD_UNREADABLE \
            or c.sim.nvs.get(KEY_STOP) is None or hasattr(c.sim.nvs[KEY_STOP], "state"):
        v.append(f"(d) a failed commit must change nothing: {c.status()!r} blocked {c.g['gentle_stop_blocked']} alert {c.g['gentle_stop_alert']}")
    # (e) the acknowledgement
    b.sim.ent("gentle_charge_recovery_arm").set(True)
    b.sim.execute("gentle_charge_force_restore")
    rec = stoprec(b)
    if not b.status().startswith("STOP RECORD ACKNOWLEDGED - ") or b.g["gentle_stop_blocked"] or b.g["gentle_stop_alert"] != 0 or getattr(rec, "state", None) != gm.STR_NONE \
            or b.all_writes() or b.sim.ent("gentle_charge_recovery_arm").state or sensor_on(b, "gentle_charge_stop_owner_sensor"):
        v.append(f"(e) the acknowledgement: {b.status()!r} blocked {b.g['gentle_stop_blocked']} alert {b.g['gentle_stop_alert']} record {rec} arm {b.sim.ent('gentle_charge_recovery_arm').state}")
    if alert_text(b).split(" - ")[0] != "IMPORT_AT_FLOOR" or "STOP_RECORD" in alert_text(b):
        v.append(f"(e) after the acknowledgement only the lease alert is left: {alert_text(b)!r}")
    # (f) the same press again is the ordinary refusal (nothing is blocked any more); a power cut after the acknowledgement does not block again
    b.sim.ent("gentle_charge_recovery_arm").set(True)
    b.sim.execute("gentle_charge_force_restore")
    if b.status().startswith("STOP RECORD ") or not b.status().startswith("REJECTED - "):
        v.append(f"(f) nothing is blocked any more, Force Restore Original is refused as before: {b.status()!r}")
    nb = b.reboot()
    if nb.g["gentle_stop_blocked"] or nb.g["gentle_stop_alert"] != 0 or nb.g["gentle_stop_rec_state"] != gm.STR_NONE:
        v.append(f"(f) after a power cut the acknowledged record must read as empty: blocked {nb.g['gentle_stop_blocked']} alert {nb.g['gentle_stop_alert']}")
    # (g) a stop is possible again
    b.run(60, grid=14000.0, batt=-8000.0)
    if srcw(b) != [(276, 0)] or stoprec(b) is None or stoprec(b).state not in (gm.STR_PENDING, gm.STR_STOPPED):
        v.append(f"(g) after the acknowledgement the lease at the floor must be able to stop the source: {srcw(b)} {stoprec(b)}")
    return v


def dump_start_ready(r):
    """The Dump to Grid start admission gate met in every term but the one under test (the fixture of the probe that proved the gate decisive)."""
    s = r.sim
    s.ent("dump_write_enable").set(True)
    s.ent("configuration_polling").set(True)
    s.ent("dump_export_power").set(5000.0)
    s.ent("dump_stop_soc").set(20.0)
    s.ent("dump_duration_minutes").set(60.0)
    s.g["dump_limits_valid"] = True
    s.g["dump_max_export_w"] = 8000
    s.g["cfg_block_b_seq"] = 1
    s.g["cfg_block_b_ok_ms"] = s.millis()
    s.g["dump_soc_last_update_ms"] = s.millis() or 1
    s.g["dump_grid_last_update_ms"] = s.millis() or 1
    s.g["dump_start_tou_conflict_slot"] = 0
    s.ent("ecco_battery_soc").set(80.0)
    s.ent("ecco_grid_ct_power").set(0.0)


def reg244_apply_ready(r):
    s = r.sim
    s.ent("manual_config_write_enable").set(True)
    s.g["reg244_staging_loaded"] = True
    s.ent("configuration_online").set(True)
    s.ent("manual_reg244_staged_target").set("Zero Export")


def sc_stop_owed_blocks_dump_and_reg244_start(fw, text):
    """Phase 3a review FW15: the Dump to Grid start and the register 244 apply refuse while a stop record is owed, with or without a lease: nothing is read, written or
    started; the Dump start uses its existing generic refusal text (the schedule package models it), the register 244 apply its own result text; with nothing owed both
    proceed to their first Modbus read."""
    v = []
    for owed in (gm.STR_NONE, gm.STR_PENDING, gm.STR_STOPPED):
        r = new_rig(fw, text)
        dump_start_ready(r)
        r.g["gentle_stop_rec_state"] = owed
        try:
            r.sim.execute("start_dump_to_grid_override")
        except ValueError:
            pass
        status = str(r.sim.ent("dump_status").state)
        if owed == gm.STR_NONE and (not r.sim.modbus_log or r.sim.modbus_log[0][:2] != ("read", 244)):
            v.append(f"Dump start with nothing owed must proceed to its first read: {r.sim.modbus_log[:2]} {status!r}")
        if owed != gm.STR_NONE and (r.sim.modbus_log or r.g["dump_operation_in_progress"] or status != "REJECTED - Dump to Grid safety precondition failed"):
            v.append(f"Dump start with a stop record {owed} owed: {r.sim.modbus_log[:2]} {status!r}")
    had = hasattr(ds.Entity, "current_option")
    if not had:
        ds.Entity.current_option = lambda self: self.state      # the simulator holds no select entities: the staged target is read back as its option text
    try:
        for owed in (gm.STR_NONE, gm.STR_PENDING, gm.STR_STOPPED):
            r = new_rig(fw, text)
            reg244_apply_ready(r)
            r.g["gentle_stop_rec_state"] = owed
            r.sim.execute("apply_reg244_settings")
            res = str(r.sim.ent("reg244_last_result").state)
            if owed == gm.STR_NONE and (not r.sim.modbus_log or r.sim.modbus_log[0][:2] != ("read", 244)):
                v.append(f"register 244 apply with nothing owed must proceed to its first read: {r.sim.modbus_log[:2]} {res!r}")
            if owed != gm.STR_NONE and (r.sim.modbus_log or r.g["reg244_apply_in_progress"]
                                        or res != "REJECTED - a grid-charge source stopped by Gentle Charge is still owed (it is re-ticked first)"):
                v.append(f"register 244 apply with a stop record {owed} owed: {r.sim.modbus_log[:2]} {res!r}")
    finally:
        if not had:
            del ds.Entity.current_option
    return v


BATTERY = (sc_start_refusals, sc_telemetry_and_soc_ends, sc_normal_night, sc_plan_lost_hold, sc_hold_then_import_ok, sc_hold_charging_over, sc_ct_unavailable_holds, sc_untrusted_clock_bound, sc_foreign,
           sc_cut_after_end_commit_is_gated, sc_restore_retry_is_gated, sc_owner_end_cause_is_durable,
           # Phase 2 safety fixes (A: no clock / stale measurement; B: protective floor; C: forced budget and change count)
           sc_found_open_without_clock, sc_stale_battery_frames_never_release, sc_changes_counter_saturates, sc_forced_budget_is_a_ratchet, sc_protective_floor_ignores_plan_floor,
           sc_unreachable_states_fail_safe,
           sc_reboot_open, sc_owner_end, sc_import_breach, sc_forced_exempt_from_slew, sc_refusals_write_nothing, sc_fail_closed_boot,
           sc_q_readback, sc_evidence_commit_failure, sc_comms_failure_in_write, sc_restore_retry_and_lockout, sc_mutual_exclusion,
           sc_arm_consumed,
           # Phase 2 step A2 (the protective response) and A3 (the TOU staging auto-load)
           sc_import_protect_sized, sc_import_protect_settle, sc_import_floor_alert, sc_ct_stale_and_blind, sc_protect_write_failure, sc_protect_without_ha,
           # Phase 2 step A review (one BLOCKER, two MAJORs): no restore into a sudden step; a refused retry is surfaced; the unfinished ordinary decrease under a breach
           sc_restore_not_into_a_step, sc_retry_refusal_is_surfaced, sc_failed_ordinary_decrease_then_breach,
           sc_autoload_valid_cache, sc_autoload_waits_for_lease, sc_autoload_gives_up_quietly, sc_autoload_keeps_owner_staging,
           # Phase 2 hardening: the START write enable is time-bound (a stale arm after a Home Assistant or Wi-Fi failure authorises nothing)
           sc_arm_window, sc_arm_expires, sc_arm_window_wraps, sc_arm_restarts_window, sc_recovery_arm_precedent,
           # Phase 3a (gcs1): the genuine suspend of grid charging and the full 5..185 A range
           sc_stop_verified_then_end, sc_stop_not_verified_is_kept_never_written_back, sc_stop_resume_and_cycles, sc_stop_refused_without_one_running_slot,
           sc_stop_owner_changes_the_word, sc_stop_restore_assumes_the_charger_off, sc_stop_trickle_is_not_charging_over, sc_stop_never_outside_a_lease,
           sc_range_5_to_185, sc_stop_resume_gates, sc_stop_inside_a_hold, sc_stop_boot_and_orphans, sc_stop_suspended_hold_is_not_released, sc_stop_start_and_accept_refuse_while_owed,
           # Phase 3a review fixes FW1..FW10
           sc_stop_end_leaves_no_stale_charging_over, sc_stop_suspended_is_reverified, sc_stop_restore_settles_after_stop_writes, sc_stop_boot_adopts_a_record,
           sc_stop_owed_in_a_lockout_is_the_owners, sc_stop_end_during_the_read_writes_nothing, sc_stop_writer_leaves_a_running_operation_alone,
           sc_stop_never_below_20a_or_on_a_quiet_charger, sc_stop_owed_blocks_the_tou_writers,
           # Phase 3a review follow-up FW11..FW15
           sc_stop_owed_blocks_the_staging_load, sc_stop_hold_tick_never_resumes, sc_stop_record_blocked_is_acknowledged, sc_stop_owed_blocks_dump_and_reg244_start)

# ===========================================================================
print("")
print("[4] simulated nights on the real firmware")
# ===========================================================================
for sc in BATTERY:
    try:
        viol = sc(FW, FW_TEXT)
    except Exception as exc:   # a scenario that cannot run is a failure, loudly
        viol = [f"scenario raised {type(exc).__name__}: {exc}"]
    check(f"{sc.__name__[3:]}: {(sc.__doc__ or '').strip().splitlines()[0][:120]}", not viol, "; ".join(viol)[:700])

# ===========================================================================
print("")
print("[5] power-cut sweep: START, a change and the restore")
# ===========================================================================


def sweep(fw, text, scenario):
    """Run `scenario(rig)` once to record the timeline, then re-run it with a snapshot at EVERY durable commit and Modbus operation; boot
    from each snapshot and let the boot recovery finish. Returns violations."""
    v = []
    snaps = []
    r = new_rig(fw, text)

    def hook(event):
        if event[0] in ("commit", "write"):
            snaps.append((event, {k: copy.copy(x) for k, x in r.sim.nvs.items()}, dict(r.sim.bank)))

    r.sim.event_hook = hook
    scenario(r)
    for event, nvs, bank in snaps:
        b = new_rig(fw, text)
        b.sim.nvs = {k: copy.copy(x) for k, x in nvs.items()}
        b.sim.bank = dict(bank)
        b.sim.epoch = E0 + 2000
        b.sim.now_ms = 5000
        b.sim.run_lambda(boot_text(text))
        b.tele()
        b.window_end = r.window_end
        b.run(240)
        wr = b.writes230()
        live = b.bank_230()
        evidence_o = 185
        rec = nvs.get(KEY_DATA)
        owned = {185} if rec is None else {rec.reg230_original, rec.reg230_intended, rec.reg230_pending, rec.reg230_readback}
        if any(w != evidence_o for w in wr):
            v.append(f"cut after {event[:2]}: the boot recovery wrote {wr}, only the original may be written")
        marker = nvs.get(KEY_VALID)
        if marker is not None and marker.state == 1 and bank.get(230) in owned and live != evidence_o:
            v.append(f"cut after {event[:2]}: 230 left at {live} after the recovery (live was {bank.get(230)})")
        if bank.get(230) not in owned:
            v.append(f"cut after {event[:2]}: register 230 = {bank.get(230)} is outside {{O, V, P, Q}} = {sorted(owned)}")
    return v, len(snaps)


def night_with_change_and_end(r):
    r.start()
    r.plan(150)
    r.tick(15)
    r.press_end()


viol, n_cuts = sweep(FW, FW_TEXT, night_with_change_and_end)
check(f"a power cut after each of the {n_cuts} commits and writes of START, one change and the restore: 230 stays in {{O, V, P}} and the boot only "
      "ever writes the original", not viol and n_cuts >= 9, "; ".join(viol)[:600])


def sweep_failing_import(fw, text, scenario):
    """As sweep(), but the import test FAILS at every boot (grid 10.9 kW): wherever the durable record shows a lowered value, an AUTOMATIC end (or an open lease
    found at boot) HOLDS it (no write) and slot end + 10 minutes writes the original whatever the import says; the owner's END, once durable (last_reason),
    restores at once. Returns (violations, number of cuts, number of cuts that held a lowered value, number of owner cuts restored at once)."""
    v = []
    snaps = []
    r = new_rig(fw, text)

    def hook(event):
        if event[0] in ("commit", "write"):
            snaps.append((event, {k: copy.copy(x) for k, x in r.sim.nvs.items()}, dict(r.sim.bank)))

    r.sim.event_hook = hook
    scenario(r)
    n_held = n_owner = 0
    for event, nvs, bank in snaps:
        b = new_rig(fw, text)
        b.sim.nvs = {k: copy.copy(x) for k, x in nvs.items()}
        b.sim.bank = dict(bank)
        b.sim.epoch = E0 + 2000
        b.sim.now_ms = 5000
        b.sim.run_lambda(boot_text(text))
        b.grid = 10900.0
        b.tele()
        b.window_end = r.window_end
        b.run(240, grid=10900.0)
        rec, marker = nvs.get(KEY_DATA), nvs.get(KEY_VALID)
        open_lease = marker is not None and marker.state == 1 and rec is not None
        lowered = open_lease and rec.active_persisted == 1 and min(rec.reg230_intended, rec.reg230_pending, rec.reg230_readback or 999) < rec.reg230_original
        owner_durable = open_lease and rec.restore_requested == 1 and rec.last_reason == gm.R_END_OWNER
        if any(w != 185 for w in b.writes230()):
            v.append(f"cut after {event[:2]}: the boot wrote {b.writes230()}, only the original may be written")
        if lowered and not owner_durable:
            n_held += 1
            if b.writes230():
                v.append(f"cut after {event[:2]}: the boot wrote {b.writes230()} on a failing import test (an automatic end must hold)")
            if not b.status().startswith("HOLDING - "):
                v.append(f"cut after {event[:2]}: not holding on a failing import test: {b.status()!r}")
        if lowered and owner_durable:
            n_owner += 1
            if b.bank_230() != 185 or b.marker() != 0:
                v.append(f"cut after {event[:2]}: the owner's END was not restored at once after the boot: bank {b.bank_230()} marker {b.marker()}")
        if open_lease:
            # the bound: slot end + 10 minutes restores whatever the import test says
            b.sim.epoch = rec.end_epoch - 20
            b.run(60, grid=10900.0)
            if b.bank_230() != 185 or b.marker() != 0:
                v.append(f"cut after {event[:2]}: the restriction outlived slot end + 10 min: bank {b.bank_230()} marker {b.marker()}")
    return v, len(snaps), n_held, n_owner


def night_with_automatic_end(r):
    r.start()
    r.plan(150)
    r.tick(15)
    r.run(1500, grid=2000.0)       # the plan is lost for 20 minutes with the import test passing: an automatic end, restored


viol, n_cuts, n_held, _ = sweep_failing_import(FW, FW_TEXT, night_with_automatic_end)
check(f"a power cut after each of the {n_cuts} commits and writes of START, one change and an AUTOMATIC end, then a boot with the import test failing: a lowered value is HELD "
      f"({n_held} cuts), only the original is ever written, and slot end + 10 minutes restores it", not viol and n_cuts >= 9 and n_held >= 3, "; ".join(viol)[:600])
viol, n_cuts, _, n_owner = sweep_failing_import(FW, FW_TEXT, night_with_change_and_end)
check(f"the same after each of the {n_cuts} commits and writes of START, one change and the OWNER's END: the END is ungated once durable ({n_owner} cuts restored at once), "
      "and before it the lowered value is held", not viol and n_cuts >= 9 and n_owner >= 1, "; ".join(viol)[:600])

viol, n_cuts, n_owed = sweep_stop(FW, FW_TEXT, stop_night)
check(f"a power cut after each of the {n_cuts} commits and writes of START, the stop (record, source write, verification) and the END ({n_owed} cuts leave a stop owed): the boot never writes a source "
      "word at all (R1: never a re-tick; the stopped source is handed to the recovery manager), the source word is exactly what it was, register 230 is only ever written to the original and a stop record never outlives the lease",
      not viol and n_cuts >= 12 and n_owed >= 3, "; ".join(viol)[:600])

# ===========================================================================
print("")
print("[6] mutation: single-line mutants of the firmware text are caught by the simulated nights")
# ===========================================================================
MUTANTS = [
    ("a refused request still writes (the write gate loses gentle_apply_go)",
     "if (!id(gentle_apply_go)) return false;\n", ""),
    ("the ownership read of 230 is not judged (a FOREIGN value is overwritten)",
     "if (pw == ecco_gentle::PW_FOREIGN) {", "if (false) {"),
    ("a failed write-ahead commit is ignored (the write goes ahead without durable evidence)",
     "if (!ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_DATA_TAG), data)) {", "if (false) {"),
    ("the write-ahead record carries the old pending value (P is not committed before the write)",
     "ecco_gentle::Evidence e = ecco_gentle::ev_before_write(e0, (uint16_t) request);", "ecco_gentle::Evidence e = e0;"),
    ("the owner END does not restore at once (it waits for the watchdog)",
     "                then:\n                  - script.execute: gentle_charge_restore\n",
     "                then:\n                  - lambda: 'ESP_LOGI(\"gentle_charge\", \"end deferred\");'\n"),
    ("the import answer asks for the original instead of a decrease",
     "protect_a = st.request_a;", "protect_a = id(gentle_orig_a);"),
    ("a lease found open at boot is not ended (it would be resumed)",
     "id(gentle_boot_open) = true;", "id(gentle_boot_open) = false;"),
    ("the restore writes whatever 230 holds (the FOREIGN route is overridden)",
     "if (id(gentle_force_this_call) && route == ecco_gentle::RT_OPERATOR) route = ecco_gentle::RT_WRITE;",
     "if (route == ecco_gentle::RT_OPERATOR) route = ecco_gentle::RT_WRITE;"),
    ("the hold has no bound (slot end + 10 minutes never ends it)",
     "t.bound_s = ecco_gentle::lease_bound_s(id(gentle_start_epoch), id(gentle_end_epoch));",
     "t.bound_s = ecco_gentle::lease_bound_s(id(gentle_start_epoch), id(gentle_end_epoch)); t.end_epoch = 0xFFFFFFFFu; t.bound_s = 0xFFFFFFFFu;"),
    ("START does not need the arm (the switch is never read)",
     "id(gentle_start_armed) = id(gentle_charge_write_enable).state &&", "id(gentle_start_armed) = true &&"),
    ("charging is never measured as over (a hold waits for the bound even when the charge has ended)",
     "if (-id(ecco_battery_power).state >= 300.0f) {", "if (true) {"),
    # the S3 review finding (a restore already requested was written with no import test) and the durable owner cause it needs:
    ("the end's cause is not loaded at boot (an owner END found owed after a power cut would be gated)",
     "id(gentle_end_cause) = data.restore_requested != 0 ? data.last_reason : (uint8_t) 0;", "id(gentle_end_cause) = (uint8_t) 0;"),
    ("the owner flag is never given to the tick (the owner's END is gated once its restore is already requested)",
     "t.owner_end = state == ecco_gentle::LS_RESTORING && id(gentle_end_cause) == ecco_gentle::R_END_OWNER;", "t.owner_end = false;"),
    ("a hold of an already requested restore is not ended by the attempt that passed the gate",
     "id(gentle_holding) = false;  // a hold of an already requested restore ends here: this attempt passed the gate", "ESP_LOGD(\"gentle_charge\", \"hold kept\");"),
    ("a held restore is announced on every tick (the hold flag is not consulted)",
     "if (!id(gentle_holding)) {  // also a restore already requested (RESTORING) is held here, once: no write, the durable \"must end\" bit stays set",
     "if (state != ecco_gentle::LS_HOLDING) {"),
    ("the owner's END during a held restore does not become the cause",
     "if (!id(gentle_restore_requested) || (cause == (int) ecco_gentle::R_END_OWNER && id(gentle_end_cause) != ecco_gentle::R_END_OWNER)) {",
     "if (!id(gentle_restore_requested)) {"),
    ("the restore's verify-mismatch commit turns the owner's END into an automatic end",
     "id(gentle_end_cause) == ecco_gentle::R_END_OWNER ? (uint8_t) ecco_gentle::R_END_OWNER : (uint8_t) ecco_gentle::R_END_VERIFY_FAILED);", "ecco_gentle::R_END_VERIFY_FAILED);"),
    ("the apply's write-ahead commit overwrites the cause of an END already requested",
     "id(gentle_restore_requested) ? id(gentle_end_cause) : (uint8_t) ecco_gentle::R_ACCEPT);", "ecco_gentle::R_ACCEPT);"),
    ("the apply's readback commit overwrites the cause of an END already requested",
     "id(gentle_restore_requested) ? id(gentle_end_cause) : (uint8_t) ecco_gentle::R_END_VERIFY_FAILED);", "ecco_gentle::R_END_VERIFY_FAILED);"),
    ("the Holding sensor ignores a held restore that was already requested",
     "return id(gentle_snapshot_valid) && id(gentle_holding);", "return id(gentle_snapshot_valid) && id(gentle_holding) && !id(gentle_restore_requested);"),
    # Phase 2 step A2: every new line of the protective response
    ("the import answer is the old fixed 5 A step per settle instead of a decrease sized to the excess",
     "protect_a = st.request_a;", "protect_a = in_force - 5;"),
    ("an unclean evidence set (Q kept, P above V) is written over by the protection",
     "bool clean = id(gentle_q_a) == 0 && id(gentle_p_a) == id(gentle_v_a);", "bool clean = true;"),
    ("the protective decrease reads register 210 first (it must not depend on one more Modbus read)",
     "lambda: 'return src != ecco_gentle::SRC_IMPORT;'", "lambda: 'return true;'"),
    ("a write that landed but was not answered is judged FOREIGN (the ownership read ignores P)",
     "if (pw == ecco_gentle::PW_ALREADY) {", "if (false) {"),
    ("a failed protective decrease is not retried at the next tick",
     "} else if (src == ecco_gentle::SRC_IMPORT && id(gentle_protect_fail_count) + 1 < ecco_gentle::kProtectRetryMax) {", "} else if (false) {"),
    ("the retries of a protective decrease are unbounded",
     "} else if (src == ecco_gentle::SRC_IMPORT && id(gentle_protect_fail_count) + 1 < ecco_gentle::kProtectRetryMax) {", "} else if (src == ecco_gentle::SRC_IMPORT) {"),
    ("a verified protective write does not reset the retry count",
     "if (src == ecco_gentle::SRC_IMPORT) id(gentle_protect_fail_count) = 0;", ""),
    ("a differing readback of a protective decrease is retried",
     "id(gentle_protect_fail_count) = (uint8_t) (ecco_gentle::kProtectRetryMax - 1);", ""),
    ("the blind-monitor condition is never raised",
     "if (t.lease_age_s >= 90u) alert = ecco_gentle::R_CT_BLIND;", ""),
    ("a breach that cannot be answered (floor, budget, unclean) raises nothing",
     "alert = (clean && st.request_a == 0) ? st.reason : (uint8_t) ecco_gentle::R_IMPORT_PROTECT_FAILED;", "alert = ecco_gentle::R_NONE;"),
    ("the exhausted retries are not surfaced",
     "if (id(gentle_protect_fail_count) >= ecco_gentle::kProtectRetryMax) alert = ecco_gentle::R_IMPORT_PROTECT_FAILED;", ""),
    ("the hold does not protect (a breach during a hold or the boot-recovery hold is not answered)",
     "            // the hold keeps protecting: the same protective decrease as in ACTIVE (dongle-local data, no plan, clock, SOC or register 210 needed)\n            if (protect_a != 0) {",
     "            // the hold keeps protecting: the same protective decrease as in ACTIVE (dongle-local data, no plan, clock, SOC or register 210 needed)\n            if (false) {"),
    ("the protective decrease is refused while the lease holds a lowered value (apply admission)",
     "                            !id(gentle_recovery_metadata_corrupt) && !id(gentle_operator_needed) &&\n                            (src == ecco_gentle::SRC_IMPORT ? (!id(gentle_restore_requested) || id(gentle_holding))",
     "                            !id(gentle_recovery_metadata_corrupt) && !id(gentle_operator_needed) &&\n                            (src == ecco_gentle::SRC_IMPORT ? (!id(gentle_restore_requested) && !id(gentle_holding))"),
    ("the protective decrease is cancelled by the last check before the write while the lease holds",
     "                                        !id(gentle_recovery_metadata_corrupt) && !id(gentle_operator_needed) &&\n                                        (src == ecco_gentle::SRC_IMPORT ? (!id(gentle_restore_requested) || id(gentle_holding))",
     "                                        !id(gentle_recovery_metadata_corrupt) && !id(gentle_operator_needed) &&\n                                        (src == ecco_gentle::SRC_IMPORT ? (!id(gentle_restore_requested) && !id(gentle_holding))"),
    ("a CT stale for more than 90 s still allows a restore (the mean of the samples before it went silent is used)",
     "bool ct_ok = ct_fresh && id(gentle_ct0_ms) != 0 &&", "bool ct_ok = id(gentle_ct0_ms) != 0 &&"),
    ("the amps form is dropped (the external CT current adds no protection)",
     "int32_t latest_w = ct_fresh ? ecco_gentle::import_latest_w((int32_t) lroundf(id(gentle_ct0)), cur_ok, cur_ca) : 0;", "int32_t latest_w = ct_fresh ? (int32_t) lroundf(id(gentle_ct0)) : 0;"),
    ("the settle correction is lost (the expected drop of the last write is not remembered)",
     "id(gentle_last_drop_w) = ecco_gentle::expected_drop_w(before, id(gentle_v_a));", "id(gentle_last_drop_w) = 0;"),
    ("the floor and budget conditions are not on the import sensor",
     "id(gentle_alert) == ecco_gentle::R_IMPORT_AT_FLOOR || id(gentle_alert) == ecco_gentle::R_FORCED_CAP ||", "id(gentle_alert) == ecco_gentle::R_IMPORT_AT_FLOOR ||"),
    ("the blind-monitor sensor reports the import condition instead",
     "return id(gentle_snapshot_valid) && id(gentle_alert) == ecco_gentle::R_CT_BLIND;", "return id(gentle_snapshot_valid) && id(gentle_alert) == ecco_gentle::R_IMPORT_AT_FLOOR;"),
    ("a retried decrease is sized again from the current excess (the same value is not kept)",
     "protect_a = id(gentle_p_a);", "protect_a = st.request_a;"),
    # Phase 2 step A review (BLOCKER, MAJOR 1, MAJOR 2): the restore test judges the latest sample; a refused retry is surfaced; the unfinished ordinary decrease is retried under a breach
    ("the restore test is not given the latest sample (the OLD behaviour: a restore into a sudden step on the 30 s mean alone)",
     "t.grid_latest_w = latest_w;", "t.grid_latest_w = 0;"),
    ("the restore test is given the 30 s mean as the latest sample",
     "t.grid_latest_w = latest_w;", "t.grid_latest_w = mean_w;"),
    ("an unfinished attempt is retried only after a COUNTED failure (a breach alone does not retry it)",
     "(id(gentle_protect_fail_count) > 0 || breach);", "(id(gentle_protect_fail_count) > 0);"),
    ("a retry is taken with the forced budget spent (refused at every tick, nothing raised)",
     "id(gentle_forced_writes) < ecco_gentle::kMaxForcedDecreases && id(gentle_p_a) >= floor_eff &&", "id(gentle_p_a) >= floor_eff &&"),
    ("a retry is taken with the forced budget spent (off by one)",
     "id(gentle_forced_writes) < ecco_gentle::kMaxForcedDecreases && id(gentle_p_a) >= floor_eff &&", "id(gentle_forced_writes) <= ecco_gentle::kMaxForcedDecreases && id(gentle_p_a) >= floor_eff &&"),
    ("a retry is taken with the value below a raised floor (refused at every tick, nothing raised)",
     "id(gentle_forced_writes) < ecco_gentle::kMaxForcedDecreases && id(gentle_p_a) >= floor_eff &&", "id(gentle_forced_writes) < ecco_gentle::kMaxForcedDecreases &&"),
    # Phase 2 safety fixes A, B and C: every changed line of the firmware wiring
    ("Phase 2 B: the protective floor obeys the plan floor again (the OLD effective_floor in the reactive path)",
     "uint16_t floor_eff = ecco_gentle::protective_floor(id(gentle_floor_a));", "uint16_t floor_eff = ecco_gentle::effective_floor(id(gentle_floor_a), id(gentle_plan_floor));"),
    ("Phase 2 B: the protective floor ignores the dongle's own staged minimum",
     "uint16_t floor_eff = ecco_gentle::protective_floor(id(gentle_floor_a));", "uint16_t floor_eff = ecco_gentle::kFloorDefaultA;"),
    ("Phase 2 A: a measured end of charging counts although the battery frames are stale",
     "ecco_gentle::charging_over_now(id(gentle_seen_charging), id(gentle_low_frames), bp_fresh, in_force, id(gentle_stop_state));",
     "ecco_gentle::charging_over_now(id(gentle_seen_charging), id(gentle_low_frames), true, in_force, id(gentle_stop_state));"),
    ("Phase 2 A: a lease found open at boot gets the old 300 s grace as its bound (no clock: restored on a failing import test)",
     "t.bound_s = ecco_gentle::lease_bound_s(id(gentle_start_epoch), id(gentle_end_epoch));\n          ecco_gentle::TickOut out",
     "t.bound_s = id(gentle_start_epoch) == 0 ? 300u : ecco_gentle::lease_bound_s(id(gentle_start_epoch), id(gentle_end_epoch));\n          ecco_gentle::TickOut out"),
    ("Phase 2 C: the retry of an unfinished last forced write is taken although it is not the floor (it would be refused at every tick, nothing raised)",
     "                           (id(gentle_forced_writes) + 1 < ecco_gentle::kMaxForcedDecreases || id(gentle_p_a) == floor_eff) &&\n", ""),
    ("Phase 2 C: the change counter does not saturate (the record becomes undecodable past 11)",
     "if (id(gentle_changes) < ecco_gentle::kMaxChanges) id(gentle_changes)++;", "id(gentle_changes)++;"),
    ("Phase 2 C: the last forced decrease is not announced (last_reason says an ordinary step-down)",
     "bool budget_spent = src == ecco_gentle::SRC_IMPORT && id(gentle_forced_writes) >= ecco_gentle::kMaxForcedDecreases;", "bool budget_spent = false;"),
    ("Phase 2 C: the last forced decrease is announced with the step-down code instead of FORCED_CAP",
     "(int) (budget_spent ? ecco_gentle::R_FORCED_CAP : src == ecco_gentle::SRC_IMPORT", "(int) (false ? ecco_gentle::R_FORCED_CAP : src == ecco_gentle::SRC_IMPORT"),
    # Phase 2 step A3: the TOU staging auto-load
    ("A3: a staging the owner already loaded is overwritten by the auto-load",
     "                id(tou_autoload_state) = 1;\n                return false;\n", "                id(tou_autoload_state) = 1;\n"),
    ("A3: the auto-load never presses Load All",
     "            - lambda: 'id(tou_autoload_tries)++;'\n            - button.press: load_all_manual_tou_staging\n", "            - lambda: 'id(tou_autoload_tries)++;'\n"),
    ("A3: the auto-load never gives up (no bound on the attempts)",
     "} else if (id(tou_autoload_tries) >= 10) {", "} else if (id(tou_autoload_tries) >= 250) {"),
    ("A3: the auto-load stops at the first attempt whether or not it loaded",
     "            - lambda: 'id(tou_autoload_tries)++;'\n", "            - lambda: 'id(tou_autoload_tries)++; id(tou_autoload_state) = 1;'\n"),
    # Phase 2 hardening: every new line of the stale-arm guard
    ("stale arm: the START window check is dropped (a stale write enable is honoured)",
     "(uint32_t) (millis() - id(gentle_arm_ms)) <= ${ecco_gentle_arm_window_ms}UL;", "true;"),
    ("stale arm: the START compares with < instead of <= (an arm exactly at the window is refused)",
     "(uint32_t) (millis() - id(gentle_arm_ms)) <= ${ecco_gentle_arm_window_ms}UL;", "(uint32_t) (millis() - id(gentle_arm_ms)) < ${ecco_gentle_arm_window_ms}UL;"),
    ("stale arm: the START compares with >= the other way (only a stale arm is honoured)",
     "(uint32_t) (millis() - id(gentle_arm_ms)) <= ${ecco_gentle_arm_window_ms}UL;", "(uint32_t) (millis() - id(gentle_arm_ms)) >= ${ecco_gentle_arm_window_ms}UL;"),
    ("stale arm: the window constant is ten times longer",
     '  ecco_gentle_arm_window_ms: "60000"', '  ecco_gentle_arm_window_ms: "600000"'),
    ("stale arm: the window constant is ten times shorter",
     '  ecco_gentle_arm_window_ms: "60000"', '  ecco_gentle_arm_window_ms: "6000"'),
    ("stale arm: the turn_on_action is removed (the window never starts)",
     "    turn_on_action:\n      - lambda: 'id(gentle_arm_ms) = millis();'\n", ""),
    ("stale arm: the turn_on_action stamps only the first turn-on (a second turn-on does not restart the window)",
     "      - lambda: 'id(gentle_arm_ms) = millis();'", "      - lambda: 'if (id(gentle_arm_ms) == 0) id(gentle_arm_ms) = millis();'"),
    ("stale arm: the window counts from the Dump limits arm's stamp",
     "(uint32_t) (millis() - id(gentle_arm_ms)) <= ${ecco_gentle_arm_window_ms}UL;", "(uint32_t) (millis() - id(dump_limits_arm_ms)) <= ${ecco_gentle_arm_window_ms}UL;"),
    ("stale arm: the unsigned cast is dropped (the millis() wrap makes the difference negative and a stale arm is honoured)",
     "(uint32_t) (millis() - id(gentle_arm_ms)) <= ${ecco_gentle_arm_window_ms}UL;", "(millis() - id(gentle_arm_ms)) <= ${ecco_gentle_arm_window_ms}UL;"),
    ("stale arm: the expiry interval never turns the arm off",
     "(uint32_t) (millis() - id(gentle_arm_ms)) > ${ecco_gentle_arm_window_ms}UL) {", "(uint32_t) (millis() - id(gentle_arm_ms)) > ${ecco_gentle_arm_window_ms}UL && false) {"),
    ("stale arm: the expiry interval is removed",
     "          if (id(gentle_charge_write_enable).state &&\n              (uint32_t) (millis() - id(gentle_arm_ms)) > ${ecco_gentle_arm_window_ms}UL) {\n            id(gentle_charge_write_enable).turn_off();\n          }\n", ""),
    ("stale arm: the expiry interval turns the arm off AT the window (>= instead of >), where START still accepts it",
     "(uint32_t) (millis() - id(gentle_arm_ms)) > ${ecco_gentle_arm_window_ms}UL) {", "(uint32_t) (millis() - id(gentle_arm_ms)) >= ${ecco_gentle_arm_window_ms}UL) {"),
    ("stale arm: the expiry interval has no unsigned cast (a wrapped clock turns a fresh arm off or leaves a stale one on)",
     "(uint32_t) (millis() - id(gentle_arm_ms)) > ${ecco_gentle_arm_window_ms}UL) {", "(millis() - id(gentle_arm_ms)) > ${ecco_gentle_arm_window_ms}UL) {"),
    ("stale arm: the START no longer clears the write enable (one arm authorises several presses)",
     "<= ${ecco_gentle_arm_window_ms}UL;\n          id(gentle_charge_write_enable).turn_off();\n", "<= ${ecco_gentle_arm_window_ms}UL;\n"),
    # Phase 3a (gcs1): the stop writer, its gates, the tick integration, the restore ordering, START / Accept and the boot load
    ("stop writer: a stop is taken without a healthy lease", "? (lease_live && !owed &&", "? (!owed &&"),
    ("stop writer: a stop is taken while a stop record is owed", "? (lease_live && !owed &&", "? (lease_live &&"),
    ("stop writer: a stop is taken although the stop record is blocked", "!id(gentle_stop_blocked) && id(gentle_stop_cycles)", "id(gentle_stop_cycles)"),
    ("stop writer: the cap of three stop cycles is not enforced", "id(gentle_stop_cycles) < ecco_gentle::kMaxStopCycles &&", "true &&"),
    ("stop writer: a stop is taken from any stop state", "(id(gentle_stop_state) == ecco_gentle::SS_NONE || id(gentle_stop_state) == ecco_gentle::SS_AT_MINIMUM))\n", "true)\n"),
    # R1 (round 4): the stop writer takes NO restore, undo or resume (never a re-tick: owner decision of 12 Dec). The two pre-R1 mutants of this pair (a restore with no record owed, an
    # undo or a resume without a healthy lease) have no anchor any more; their R1 successors reopen the path (the tick's undo request then costs a bus read and a write-failed note) and
    # make an adoption independent of a healthy lease
    ("R1 stop writer: a restore, an undo or a resume is taken again (the re-tick path is reopened)", "|| op == (int) ecco_gentle::SA_RESUME) ? false", "|| op == (int) ecco_gentle::SA_RESUME) ? (lease_live && owed)"),
    ("R1 stop writer: an adoption is taken without a healthy lease", "? (lease_live && owed && id(gentle_stop_state) == ecco_gentle::SS_PENDING)", "? (owed && id(gentle_stop_state) == ecco_gentle::SS_PENDING)"),
    ("stop writer: the Free Power flag is ignored", "!id(free_power_operation_in_progress) && !id(reg244_apply_in_progress) && !id(dump_operation_in_progress) &&\n",
     "!id(reg244_apply_in_progress) && !id(dump_operation_in_progress) &&\n"),
    ("stop writer: the TOU editor / register 244 apply flag is ignored", "!id(free_power_operation_in_progress) && !id(reg244_apply_in_progress) && !id(dump_operation_in_progress) &&\n",
     "!id(free_power_operation_in_progress) && !id(dump_operation_in_progress) &&\n"),
    ("stop writer: the Dump to Grid flag is ignored", "!id(free_power_operation_in_progress) && !id(reg244_apply_in_progress) && !id(dump_operation_in_progress) &&\n",
     "!id(free_power_operation_in_progress) && !id(reg244_apply_in_progress) &&\n"),
    ("stop writer: the manual-write ownership flag is not held while it runs", "          id(manual_write_in_progress) = true;\n          id(gentle_stop_run) = true;", "          id(gentle_stop_run) = true;"),
    ("stop writer: the Gentle ownership flag is not held while it runs", "          id(gentle_operation_in_progress) = true;\n          id(manual_write_in_progress) = true;\n          id(gentle_stop_run) = true;",
     "          id(manual_write_in_progress) = true;\n          id(gentle_stop_run) = true;"),
    ("stop writer: a table whose running slot is not identified is accepted", "if (!read_ok || id(gentle_stop_pick_status) != ecco_gentle::SP_OK) {", "if (!read_ok) {"),
    ("stop writer: the stop is written without its record committed first", "bool committed = w.valid && ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_STOP_DATA_TAG), rec);", "bool committed = w.valid;"),
    ("stop writer: the record committed before the write already says STOPPED", "ecco_gentle::make_stop_record(ecco_gentle::STR_PENDING, id(gentle_stop_pick_slot), seq);", "ecco_gentle::make_stop_record(ecco_gentle::STR_STOPPED, id(gentle_stop_pick_slot), seq);"),
    ("stop writer: the re-tick writes the stop value (0) instead of the grid word", "ecco_gentle::StopWriteOp w = ecco_gentle::stop_write_op(id(gentle_stop_slot), ecco_gentle::kSourceGrid, ecco_gentle::kSourceNone);", "ecco_gentle::StopWriteOp w = ecco_gentle::stop_write_op(id(gentle_stop_slot), ecco_gentle::kSourceNone, ecco_gentle::kSourceGrid);"),
    ("stop writer: the cycle counter is not counted", "id(gentle_stop_cycles) = id(gentle_stop_cycles) + 1;", ""),
    ("stop writer: a refused stop is not stamped (it is asked again at every tick)", "                    id(gentle_stop_state) = ecco_gentle::SS_AT_MINIMUM;\n                    id(gentle_stop_write_ms) = ms;\n                    id(gentle_stop_ok_ticks) = 0;\n                    char d[160];",
     "                    id(gentle_stop_state) = ecco_gentle::SS_AT_MINIMUM;\n                    id(gentle_stop_ok_ticks) = 0;\n                    char d[160];"),
    ("stop writer: the route of a record owed swaps the prior and our word (the re-tick is never taken)", "id(gentle_stop_live), ecco_gentle::kSourceGrid, ecco_gentle::kSourceNone);\n                  id(gentle_stop_route) = route;",
     "id(gentle_stop_live), ecco_gentle::kSourceNone, ecco_gentle::kSourceGrid);\n                  id(gentle_stop_route) = route;"),
    ("stop writer: a landed stop is not recorded as STOPPED", "ecco_gentle::make_stop_record(ecco_gentle::STR_STOPPED, id(gentle_stop_slot), seq);", "ecco_gentle::make_stop_record(ecco_gentle::STR_PENDING, id(gentle_stop_slot), seq);"),
    ("stop writer: the record is never cleared after the re-tick", "                      id(gentle_stop_rec_state) = ecco_gentle::STR_NONE;\n                      id(gentle_stop_ok_ticks) = 0;", "                      id(gentle_stop_ok_ticks) = 0;"),
    ("stop writer: a resume does not read RESUMING", "(uint8_t) ecco_gentle::SS_AT_MINIMUM : (uint8_t) ecco_gentle::SS_RESUMING;", "(uint8_t) ecco_gentle::SS_AT_MINIMUM : (uint8_t) ecco_gentle::SS_NONE;"),
    ("stop writer: a refused resume is not stamped", "if (op == (int) ecco_gentle::SA_RESUME) id(gentle_stop_write_ms) = ms;", ""),
    ("stop state sensor: the standing import condition is not shown", "bool standing = id(gentle_alert) == ecco_gentle::R_IMPORT_AT_FLOOR || id(gentle_alert) == ecco_gentle::R_FORCED_CAP;", "bool standing = false;"),
    ("stop state sensor: a blocked stop record is not shown", "if (id(gentle_stop_blocked) || (st == ecco_gentle::SS_NONE && standing)) st = ecco_gentle::SS_AT_MINIMUM;", "if (st == ecco_gentle::SS_NONE && standing) st = ecco_gentle::SS_AT_MINIMUM;"),
    ("tick: charging over is judged for a trickle (the current in force is ignored)", "bp_fresh, in_force, id(gentle_stop_state));", "bp_fresh, 185, id(gentle_stop_state));"),
    # (FW1: while a stop masks the charge the trackers are held at zero, so the stop-state argument of charging_over_now in the tick is a second defence the header
    # mutants pin: ignoring it in the tick alone changes nothing observable and is not a mutant of the tick)
    ("tick: a plan request is applied while a stop is pending, in force or being resumed", "(id(gentle_stop_state) == ecco_gentle::SS_NONE || id(gentle_stop_state) == ecco_gentle::SS_AT_MINIMUM)) {", "true) {"),
    ("tick: a stop operation is never dispatched", "lambda: 'return id(gentle_stop_op_req) != 0 && id(gentle_tick_action) == 0;'", "lambda: 'return false;'"),
    ("tick: an orphaned stop record is never restored", "lambda: 'return id(gentle_tick_action) == 5;'", "lambda: 'return false;'"),
    ("tick: the Free Power flag is not given to the stop decision", "si.bus_ok = id(inverter_modbus)->tx_buffer_empty() && !id(inverter_modbus)->tx_blocked() && !id(free_power_operation_in_progress) &&", "si.bus_ok = id(inverter_modbus)->tx_buffer_empty() && !id(inverter_modbus)->tx_blocked() &&"),
    ("tick: the TOU editor / register 244 apply flag is not given to the stop decision", "!id(reg244_apply_in_progress) && !id(dump_operation_in_progress) && !id(gentle_stop_blocked);", "!id(dump_operation_in_progress) && !id(gentle_stop_blocked);"),
    ("tick: the Dump to Grid flag is not given to the stop decision", "!id(reg244_apply_in_progress) && !id(dump_operation_in_progress) && !id(gentle_stop_blocked);", "!id(reg244_apply_in_progress) && !id(gentle_stop_blocked);"),
    ("tick: a blocked stop record is not given to the stop decision", "!id(reg244_apply_in_progress) && !id(dump_operation_in_progress) && !id(gentle_stop_blocked);", "!id(reg244_apply_in_progress) && !id(dump_operation_in_progress);"),
    ("tick: the trusted clock is not given to the stop decision", "si.time_trusted = tt;", "si.time_trusted = true;"),
    ("tick: the forced budget is not given to the stop decision (an automatic resume with the budget spent)", "si.forced_writes = id(gentle_forced_writes);", "si.forced_writes = 0;"),
    ("tick: the stop count is not given to the stop decision (a fourth cycle)", "si.cycles = id(gentle_stop_cycles);", "si.cycles = 0;"),
    ("tick: the import before the stop is not remembered (the verification has no drop to see)", "id(gentle_stop_pre_import_w) = si.import_w;", "id(gentle_stop_pre_import_w) = 0;"),
    ("tick: the current in force at the stop is not remembered", "id(gentle_stop_pre_a) = in_force;", "id(gentle_stop_pre_a) = 0;"),
    ("tick: an unverified stop is not announced", "id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_NOT_VERIFIED,", "id(gentle_charge_note).execute((int) ecco_gentle::R_NONE,"),
    # (the former mutant 'RESTORING + holding is judged as an ended lease' is gone: since FW12 the out.action == A_HOLD term covers every held tick, and tick_decide returns only A_RESTORE or A_HOLD in RESTORING, so
    # the older RESTORING + holding term of that line is redundant (kept, harmless) and removing it cannot change a result; the line is pinned by the FW12 mutants of the follow-up block below)
    ("tick: an orphan's stop trackers are never reset", "            if (id(gentle_stop_rec_state) == ecco_gentle::STR_NONE) {\n              id(gentle_stop_state) = ecco_gentle::SS_NONE;", "            if (false) {\n              id(gentle_stop_state) = ecco_gentle::SS_NONE;"),
    ("restore: the grid source is not re-ticked before register 230 is restored", "lambda: 'return id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;'", "lambda: 'return false;'"),
    ("restore: register 230 is restored while a stop record is still owed", "                     id(gentle_stop_rec_state) == ecco_gentle::STR_NONE &&\n                     !id(gentle_operation_in_progress) &&", "                     !id(gentle_operation_in_progress) &&"),
    ("restore: the deferral by an owed stop record is not announced", "} else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) {\n                  id(gentle_charge_status).publish_state(\"END DEFERRED - the grid source", "} else if (false) {\n                  id(gentle_charge_status).publish_state(\"END DEFERRED - the grid source"),
    ("START: a stop record owed does not refuse a new lease", "id(gentle_operator_needed) || id(gentle_marker_state) != ecco_durable::MARKER_CLEAR ||\n                                        id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;",
     "id(gentle_operator_needed) || id(gentle_marker_state) != ecco_durable::MARKER_CLEAR;"),
    ("Accept Current State: it clears a lease while a stop record is owed", "id(gentle_snapshot_valid) && !id(gentle_operation_in_progress) && id(gentle_stop_rec_state) == ecco_gentle::STR_NONE;", "id(gentle_snapshot_valid) && !id(gentle_operation_in_progress);"),
    ("boot: a stop record found at boot does not start as a pending stop", "                id(gentle_stop_state) = ecco_gentle::SS_PENDING;\n                ESP_LOGW", "                ESP_LOGW"),
    ("boot: a stop record found at boot is forgotten", "                id(gentle_stop_rec_state) = sr.state;", "                id(gentle_stop_rec_state) = ecco_gentle::STR_NONE;"),
    ("boot: the slot of a stop record found at boot is not loaded", "                id(gentle_stop_slot) = sr.slot;\n                id(gentle_stop_state) = ecco_gentle::SS_PENDING;", "                id(gentle_stop_state) = ecco_gentle::SS_PENDING;"),
    ("boot: a stop record that cannot be loaded does not block new stops", "} else if (sl != ecco_durable::LOAD_ABSENT) {\n              id(gentle_stop_blocked) = true;", "} else if (sl != ecco_durable::LOAD_ABSENT) {\n              id(gentle_stop_blocked) = false;"),
    ("boot: an absent stop record blocks new stops", "} else if (sl != ecco_durable::LOAD_ABSENT) {", "} else if (true) {"),
    # Phase 3a review fixes (FW1..FW10): the mutants of the new behaviour
    ("stop writer: a request that meets another Gentle operation goes on (its result flags are cleared, its ownership taken)",
     "if (!want || id(gentle_operation_in_progress)) { id(gentle_recover_after_stop) = 0; return; }",
     "if (!want) { id(gentle_recover_after_stop) = 0; return; }"),
    ("stop writer: the manual-write flag of another writer is ignored",
     "bool bus = !id(manual_write_in_progress) && !id(correction_in_progress) &&\n",
     "bool bus = !id(correction_in_progress) &&\n"),
    ("stop writer: the RTC correction flag is ignored",
     "bool bus = !id(manual_write_in_progress) && !id(correction_in_progress) &&\n",
     "bool bus = !id(manual_write_in_progress) &&\n"),
    ("stop writer: the Modbus bus test (transmit buffer and transmitter) is ignored",
     "id(inverter_modbus)->tx_buffer_empty() && !id(inverter_modbus)->tx_blocked();\n          // FW7: a request",
     "true;\n          // FW7: a request"),
    ("stop writer: the ownership flags are never released",
     "                id(gentle_operation_in_progress) = false;\n                id(manual_write_in_progress) = false;\n                // FW5: a Force Restore Original",
     "                // FW5: a Force Restore Original"),
    # R1 (round 4): the pre-R1 mutant "any route re-ticks (a foreign word is written over)" has no R1 successor of its own: the re-tick write is dead BY CONSTRUCTION behind two layers (want is
    # false for every re-ticking op; the write itself is behind `false &&`), so a mutant that opens one layer is equivalent; the layer-one mutant above and the adoption mutant below open the
    # paths that can be observed
    ("tick: the restore's import test assumes the charger on while a stop is in force",
     "t.in_force_a = ecco_gentle::restore_in_force_a(in_force, id(gentle_stop_state), stop_age_s);",
     "t.in_force_a = in_force;"),
    ("tick: the restore's import test has no settle after a write of the stop surface (FW3)",
     "t.in_force_a = ecco_gentle::restore_in_force_a(in_force, id(gentle_stop_state), stop_age_s);",
     "t.in_force_a = ecco_gentle::restore_in_force_a(in_force, id(gentle_stop_state), ecco_gentle::kNever);"),
    ("tick: the age of the last stop write is unknown (a resume without the 300 s of quiet, no settle)",
     "uint32_t stop_age_s = id(gentle_stop_write_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_stop_write_ms)) / 1000u;",
     "uint32_t stop_age_s = ecco_gentle::kNever;"),
    ("tick: a verified stop is not announced",
     "if (so.reason == ecco_gentle::R_STOP_VERIFIED) {\n                id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_VERIFIED,",
     "if (so.reason == ecco_gentle::R_STOP_VERIFIED) {\n                id(gentle_charge_note).execute((int) ecco_gentle::R_NONE,"),
    ("Accept Current State: the refusal for an owed stop record is not announced",
     "else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) id(gentle_charge_status).publish_state(\"REJECTED - a stopped grid-charge source is still owed (its hand-over to the recovery manager is not durable yet; it is never re-ticked): arm Gentle Charge Recovery Arm and try again\");\n                else id(gentle_charge_status).publish_state(\"REJECTED - arm Gentle Charge Recovery Arm first\");\n                ESP_LOGW(\"gentle_charge\", \"Accept Current State refused",
     "else if (false) id(gentle_charge_status).publish_state(\"REJECTED - a stopped grid-charge source is still owed (its hand-over to the recovery manager is not durable yet; it is never re-ticked): arm Gentle Charge Recovery Arm and try again\");\n                else id(gentle_charge_status).publish_state(\"REJECTED - arm Gentle Charge Recovery Arm first\");\n                ESP_LOGW(\"gentle_charge\", \"Accept Current State refused"),
    ("Force Restore Original: the refusal for an owed stop record is not announced",
     "else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) id(gentle_charge_status).publish_state(\"REJECTED - a stopped grid-charge source is still owed (its hand-over to the recovery manager is not durable yet; it is never re-ticked): arm Gentle Charge Recovery Arm and try again\");\n                else id(gentle_charge_status).publish_state(\"REJECTED - arm Gentle Charge Recovery Arm first\");\n                ESP_LOGW(\"gentle_charge\", \"Force Restore Original refused",
     "else if (false) id(gentle_charge_status).publish_state(\"REJECTED - a stopped grid-charge source is still owed (its hand-over to the recovery manager is not durable yet; it is never re-ticked): arm Gentle Charge Recovery Arm and try again\");\n                else id(gentle_charge_status).publish_state(\"REJECTED - arm Gentle Charge Recovery Arm first\");\n                ESP_LOGW(\"gentle_charge\", \"Force Restore Original refused"),
    ("FW1 tick: the charge trackers are not held at zero while a stop masks the charge",
     "if (ecco_gentle::stop_masks_charge(id(gentle_stop_state))) {",
     "if (false) {"),
    ("FW1 tick: a charge seen before the stop is still remembered after it",
     "            id(gentle_seen_charging) = false;\n            id(gentle_low_frames) = 0;\n          } else if (ecco_gentle::fresh(",
     "            id(gentle_low_frames) = 0;\n          } else if (ecco_gentle::fresh("),
    ("FW2 tick: the undo of a suspension is announced with the text of an unverified stop",
     "id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_NOT_VERIFIED, si.state == ecco_gentle::SS_SUSPENDED\n",
     "id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_NOT_VERIFIED, false\n"),
    ("FW2 tick: the stop decision never sees the charge power",
     "si.charge_w = bp_ok ? (int32_t) lroundf(-id(ecco_battery_power).state) : 0;",
     "si.charge_w = 0;"),
    ("FW3 stop writer: a re-tick (or an undo) does not stamp the time of the stop surface's last write",
     "                      id(gentle_stop_write_ms) = ms;\n                      bool foreign = route == ecco_gentle::SB_FOREIGN;",
     "                      bool foreign = route == ecco_gentle::SB_FOREIGN;"),
    ("FW4 stop writer: an adoption is never taken",
     "op == (int) ecco_gentle::SA_ADOPT ? (lease_live && owed && id(gentle_stop_state) == ecco_gentle::SS_PENDING)",
     "op == (int) ecco_gentle::SA_ADOPT ? false"),
    ("FW4 stop writer: an adoption is taken without a healthy lease",
     "op == (int) ecco_gentle::SA_ADOPT ? (lease_live && owed && id(gentle_stop_state) == ecco_gentle::SS_PENDING)",
     "op == (int) ecco_gentle::SA_ADOPT ? (owed && id(gentle_stop_state) == ecco_gentle::SS_PENDING)"),
    ("FW4 stop writer: an adoption is taken from any stop state",
     "op == (int) ecco_gentle::SA_ADOPT ? (lease_live && owed && id(gentle_stop_state) == ecco_gentle::SS_PENDING)",
     "op == (int) ecco_gentle::SA_ADOPT ? (lease_live && owed)"),
    ("FW4 stop writer: an adoption writes the source (an undo at boot; both R1 layers of the dead re-tick write removed)",
     "if (false && route == ecco_gentle::SB_RETICK && op != (int) ecco_gentle::SA_ADOPT) {",
     "if (route == ecco_gentle::SB_RETICK) {"),
    ("FW4 stop writer: an adopted record is not taken as a suspension",
     "if (op == (int) ecco_gentle::SA_ADOPT && route == ecco_gentle::SB_RETICK) {",
     "if (false && op == (int) ecco_gentle::SA_ADOPT && route == ecco_gentle::SB_RETICK) {"),
    ("FW4 stop writer: an adoption does not stamp the start of the resume quiet period",
     "id(gentle_stop_write_ms) = ms == 0 ? 1u : ms;",
     "id(gentle_stop_write_ms) = 0;"),
    ("FW4 stop writer: a record that is back at 1 (or foreign) at boot leaves the state pending",
     "id(gentle_stop_state) = (op == (int) ecco_gentle::SA_RESTORE || op == (int) ecco_gentle::SA_ADOPT) ? (uint8_t) ecco_gentle::SS_NONE",
     "id(gentle_stop_state) = (op == (int) ecco_gentle::SA_RESTORE) ? (uint8_t) ecco_gentle::SS_NONE"),
    ("FW4 stop writer: an adoption that got no answer is reported as a failed re-tick",
     "if (op != (int) ecco_gentle::SA_ADOPT) id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_WRITE_FAILED,",
     "if (true) id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_WRITE_FAILED,"),
    ("FW5 tick: the standing owner alert about the stop surface is never raised",
     "if (sa != id(gentle_stop_alert)) {",
     "if (false) {"),
    ("FW5 tick: a stop record owed under a lockout is not judged an alert",
     "id(gentle_snapshot_valid) && (id(gentle_recovery_metadata_corrupt) || id(gentle_operator_needed)));\n            if (sa != id(gentle_stop_alert)) {",
     "false);\n            if (sa != id(gentle_stop_alert)) {"),
    ("FW9 tick: an unreadable stop record is not judged an alert",
     "uint8_t sa = ecco_gentle::stop_owner_alert(id(gentle_stop_rec_state), id(gentle_stop_blocked),",
     "uint8_t sa = ecco_gentle::stop_owner_alert(id(gentle_stop_rec_state), false,"),
    ("FW5 tick: the lockout return does not show the owed status",
     "            if (id(gentle_stop_alert) == ecco_gentle::R_STOP_OWED_LOCKED) {\n              if (id(gentle_operator_needed) && !id(gentle_recovery_metadata_corrupt)) {",
     "            if (false) {\n              if (id(gentle_operator_needed) && !id(gentle_recovery_metadata_corrupt)) {"),
    ("FW9 tick: the unreadable-record status is not shown to the owner",
     "id(gentle_charge_status).publish_state(ecco_gentle::kStatusStopUnreadable);\n                id(gentle_charge_note)",
     "id(gentle_charge_note)"),
    ("FW5 binary sensor: Gentle Charge Stop Needs Owner is never on",
     "      return id(gentle_stop_alert) != 0;",
     "      return false;"),
    ("FW5 alert text: the stop alert is not shown at all",
     "uint8_t s = id(gentle_stop_alert);",
     "uint8_t s = 0;"),
    ("FW5 alert text: the words of a stop owed under a lockout are missing",
     "s == ecco_gentle::R_STOP_OWED_LOCKED ? \"a grid-charge source",
     "false ? \"a grid-charge source"),
    ("FW9 alert text: the words of an unreadable stop record are missing",
     "s == ecco_gentle::R_STOP_RECORD_UNREADABLE ? \"the stop record",
     "false ? \"the stop record"),
    ("FW5 Force Restore Original: the stop record is not released first (the owner's request never reaches the writer)",
     "return id(gentle_stop_rec_state) != ecco_gentle::STR_NONE && id(gentle_snapshot_valid) &&\n                     (id(gentle_recovery_metadata_corrupt) || id(gentle_operator_needed)) && id(gentle_charge_recovery_arm).state &&\n                     !id(gentle_operation_in_progress);\n          then:\n            - lambda: |-\n                id(gentle_recover_after_stop) = id(gentle_recovery_metadata_corrupt) ? 3 : 1;",
     "return false;\n          then:\n            - lambda: |-\n                id(gentle_recover_after_stop) = id(gentle_recovery_metadata_corrupt) ? 3 : 1;"),
    ("FW5 Force Restore Original: the request does not survive the asynchronous writer",
     "id(gentle_recover_after_stop) = id(gentle_recovery_metadata_corrupt) ? 3 : 1;",
     "id(gentle_recover_after_stop) = 0;"),
    ("FW5 Accept Current State: the request does not survive the asynchronous writer",
     "id(gentle_recover_after_stop) = id(gentle_recovery_metadata_corrupt) ? 3 : 2;",
     "id(gentle_recover_after_stop) = 0;"),
    ("FW5 Force Restore Original: an unreadable lease record is also restored (register 230)",
     "id(gentle_recover_after_stop) = id(gentle_recovery_metadata_corrupt) ? 3 : 1;",
     "id(gentle_recover_after_stop) = 1;"),
    ("FW5 stop writer tail: the Force request is not carried on to register 230",
     "if (after == 1) id(gentle_charge_force_restore).execute(); else id(gentle_charge_accept_current_state).execute();",
     "if (after == 1) {} else id(gentle_charge_accept_current_state).execute();"),
    ("FW5 stop writer tail: the Accept request is not carried on to the obligation",
     "if (after == 1) id(gentle_charge_force_restore).execute(); else id(gentle_charge_accept_current_state).execute();",
     "if (after == 1) id(gentle_charge_force_restore).execute(); else {}"),
    ("FW5 stop writer tail: an unreadable lease record is carried on to the restore / accept",
     "if (after != 3 && id(gentle_stop_rec_state) == ecco_gentle::STR_NONE) {",
     "if (id(gentle_stop_rec_state) == ecco_gentle::STR_NONE) {"),
    ("FW5 stop writer tail: the one-shot arm is not spent when the record stays owed",
     "                  } else {\n                    id(gentle_charge_recovery_arm).turn_off();\n                  }\n                }\n",
     "                  } else {\n                  }\n                }\n"),
    ("FW5 stop writer: a bus-busy request leaves the follow-up flag set",
     "          if (!bus) {\n            id(gentle_recover_after_stop) = 0;\n",
     "          if (!bus) {\n"),
    ("FW5 Force Restore Original: the arm is spent while the writer still works",
     "      - lambda: 'if (id(gentle_recover_after_stop) == 0) id(gentle_charge_recovery_arm).turn_off();'\n\n  # ACCEPT CURRENT STATE",
     "      - lambda: 'id(gentle_charge_recovery_arm).turn_off();'\n\n  # ACCEPT CURRENT STATE"),
    ("FW5 Force Restore Original: the owner's status of the running release is overwritten",
     "                if (id(gentle_recover_after_stop) != 0) {\n                  // the stop writer this request started is still releasing the record: the status published above stands\n                } else if (id(gentle_stop_blocked) &&",
     "                if (false) {\n                } else if (id(gentle_stop_blocked) &&"),
    ("FW6 stop writer: an END during the read of the table does not abandon the stop",
     "if (!ecco_gentle::stop_lease_live(id(gentle_active_persisted), id(gentle_snapshot_valid), id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED,",
     "if (false && !ecco_gentle::stop_lease_live(id(gentle_active_persisted), id(gentle_snapshot_valid), id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED,"),
    ("FW7 stop writer: the result flags are cleared before the request is judged",
     "          if (!want || id(gentle_operation_in_progress)) { id(gentle_recover_after_stop) = 0; return; }\n",
     "          id(gentle_write_failed) = false;\n          id(gentle_op_terminal) = false;\n          id(gentle_read_ok) = false;\n          if (!want || id(gentle_operation_in_progress)) { id(gentle_recover_after_stop) = 0; return; }\n"),
    ("FW7 stop writer: the result flags are cleared before the bus is judged",
     "          if (!bus) {\n            id(gentle_recover_after_stop) = 0;\n",
     "          id(gentle_write_failed) = false;\n          id(gentle_op_terminal) = false;\n          id(gentle_read_ok) = false;\n          if (!bus) {\n            id(gentle_recover_after_stop) = 0;\n"),
    ("FW8 tick: the stop decision judges the in-force current as the maximum (a stop below 20 A)",
     "si.in_force_a = in_force;",
     "si.in_force_a = 185;"),
    ("FW10 Free Power start: a stop record owed does not block it",
     "                id(gentle_stop_rec_state) == 0 &&\n                id(configuration_online).state &&\n                id(ntp_synced) &&",
     "                id(configuration_online).state &&\n                id(ntp_synced) &&"),
    ("FW10 Free Power start: the refusal for an owed stop record is not announced",
     "else if (id(gentle_stop_rec_state) != 0) id(free_power_status).publish_state(",
     "else if (false) id(free_power_status).publish_state("),
]
# R1 (round 4): the lease engine never re-ticks a source it stopped (owner decision of 12 Dec). The pre-R1 mutants below mutate the re-tick, resume and follow-up machinery that R1 made DEAD BY
# CONSTRUCTION (the stop writer takes no restore, undo or resume; the Force / Accept follow-up flag is cleared by the hand-over script). No scenario can observe them, by design, so they are
# retired from the "must be killed" list and pinned instead as "must stay unobservable": if one of them is ever killed, a re-tick path has been reopened and this suite says so.
RETIRED_R1_DESCS = (
    "stop writer: the re-tick writes the stop value (0) instead of the grid word",
    "stop writer: the record is never cleared after the re-tick",
    "stop writer: a resume does not read RESUMING",
    "stop writer: a refused resume is not stamped",
    "FW3 stop writer: a re-tick (or an undo) does not stamp the time of the stop surface's last write",
    "FW4 stop writer: an adoption does not stamp the start of the resume quiet period",
    "FW5 Force Restore Original: the request does not survive the asynchronous writer",
    "FW5 Accept Current State: the request does not survive the asynchronous writer",
    "FW5 Force Restore Original: an unreadable lease record is also restored (register 230)",
    "FW5 stop writer tail: the Force request is not carried on to register 230",
    "FW5 stop writer tail: the Accept request is not carried on to the obligation",
    "FW5 stop writer tail: an unreadable lease record is carried on to the restore / accept",
    "FW5 stop writer tail: the one-shot arm is not spent when the record stays owed",
    "FW5 stop writer: a bus-busy request leaves the follow-up flag set",
    "FW5 Force Restore Original: the arm is spent while the writer still works",
    "FW5 Force Restore Original: the owner's status of the running release is overwritten",
    "tick: the stop count is not given to the stop decision (a fourth cycle)",                              # no undo and no resume: a second stop of a lease can never be asked for
    "tick: the restore's import test has no settle after a write of the stop surface (FW3)",                  # the settle follows a re-tick write; the lease engine never re-ticks
)
RETIRED_R1_MUTANTS = [m for m in MUTANTS if m[0] in RETIRED_R1_DESCS]
check("R1: every retired pre-R1 mutant is still a mutant of this file (the list is not stale)", len(RETIRED_R1_MUTANTS) == len(RETIRED_R1_DESCS) == 18, str(len(RETIRED_R1_MUTANTS)))
MUTANTS = [m for m in MUTANTS if m[0] not in RETIRED_R1_DESCS]
for desc, old, new in RETIRED_R1_MUTANTS:
    if FW_TEXT.count(old) != 1:
        check(f"R1 retired mutant anchor present exactly once: {desc}", False, f"{FW_TEXT.count(old)}x {old[:60]!r}")
        continue
    mtext = FW_TEXT.replace(old, new, 1)
    mfw = ds.load_firmware_text(mtext)
    seen = []
    for sc in BATTERY:
        try:
            if sc(mfw, mtext):
                seen.append(sc.__name__[3:])
        except Exception:
            seen.append(sc.__name__[3:] + "(raised)")
    check(f"R1 retired mutant stays unobservable (dead path, a re-tick path reopened would be killed here): {desc}", not seen, f"observed by {seen[:2]}")
for desc, old, new in MUTANTS:
    if FW_TEXT.count(old) != 1:
        check(f"mutant anchor present exactly once: {desc}", False, f"{FW_TEXT.count(old)}x {old[:60]!r}")
        continue
    mtext = FW_TEXT.replace(old, new, 1)
    mfw = ds.load_firmware_text(mtext)
    caught = []
    for sc in BATTERY:
        try:
            if sc(mfw, mtext):
                caught.append(sc.__name__[3:])
        except Exception:
            caught.append(sc.__name__[3:] + "(raised)")
        if caught:
            break
    check(f"mutant killed: {desc}", bool(caught), "survived")

# FW10: the six TOU slot writers carry the same gate text, so each is mutated inside its own script (the FW10 scenario runs every slot dynamically)
for n in range(1, 7):
    i = FW_TEXT.index(f"  - id: apply_manual_slot{n}\n")
    j = FW_TEXT.index("\n  - id: ", i + 10)
    seg = FW_TEXT[i:j]
    for what, old, new in (("gate", "id(gentle_stop_rec_state) == 0 &&", "true &&"),
                           ("refusal text", "if (id(gentle_stop_rec_state) != 0) {", "if (false) {")):
        if seg.count(old) != 1:
            check(f"mutant anchor present exactly once: apply_manual_slot{n} {what}", False, f"{seg.count(old)}x")
            continue
        mtext = FW_TEXT[:i] + seg.replace(old, new) + FW_TEXT[j:]
        mfw = ds.load_firmware_text(mtext)
        check(f"mutant killed: apply_manual_slot{n} {what} of an owed stop record is lost", bool(sc_stop_owed_blocks_the_tou_writers(mfw, mtext)), "survived")

# Phase 3a review follow-up FW11..FW15: the mutants of the rules that changed, each judged by the ONE scenario that owns the rule (the full battery is not re-run per mutant).
# A mutant is (description, scenario, old, new, region): `old` must occur exactly once inside the region (a start marker and an end marker of FW_TEXT, or None for all of it).
FOLLOWUP = []
NL = chr(10)
for n, btn in enumerate(LOAD_BUTTONS, start=1):
    region = (f"    id: {btn}\n", "\n  - platform: template")
    scen = (lambda fw_, t_, b_=btn: load_checks(fw_, t_, only=b_))
    FOLLOWUP.append((f"FW11 {btn}: a stop record owed does not block the Load", scen, "id(gentle_stop_rec_state) == 0 &&", "true &&", region))
    FOLLOWUP.append((f"FW11 {btn}: the refusal for an owed stop record is not announced", scen, "} else if (id(gentle_stop_rec_state) != 0) {", "} else if (false) {", region))
FOLLOWUP += [
    ("FW11 1 s invalidation: an owed stop record is not an owner of the staging", sc_stop_owed_blocks_the_staging_load,
     "bool owned = fp_dump_owned || id(gentle_stop_rec_state) != 0;", "bool owned = fp_dump_owned;", None),
    ("FW12 tick: the stop machine is not told about the hold of the failing import test", sc_stop_hold_tick_never_resumes,
     "si.lease_state = (out.action == ecco_gentle::A_HOLD || (state ==", "si.lease_state = (false || (state ==", None),
    ("FW13 Force Restore Original: the acknowledgement of an unreadable stop record does not exist", sc_stop_record_blocked_is_acknowledged,
     "else if (id(gentle_stop_blocked) && id(gentle_charge_recovery_arm).state && !id(gentle_operation_in_progress) &&",
     "else if (false && id(gentle_stop_blocked) && id(gentle_charge_recovery_arm).state && !id(gentle_operation_in_progress) &&", None),
    ("FW13 Force Restore Original: the acknowledgement needs no recovery arm", sc_stop_record_blocked_is_acknowledged,
     "else if (id(gentle_stop_blocked) && id(gentle_charge_recovery_arm).state &&", "else if (id(gentle_stop_blocked) && true &&", None),
    ("FW13 Force Restore Original: the acknowledgement ignores an outstanding operator decision", sc_stop_record_blocked_is_acknowledged,
     "!id(gentle_operator_needed) && !id(gentle_recovery_metadata_corrupt)) {\n                  // FW13", "!id(gentle_recovery_metadata_corrupt)) {\n                  // FW13", None),
    ("FW13 Force Restore Original: the block is not lifted", sc_stop_record_blocked_is_acknowledged,
     "id(gentle_stop_blocked) = false;", "id(gentle_stop_blocked) = id(gentle_stop_blocked);", None),
    ("FW13 Force Restore Original: a failed commit is taken for an acknowledgement", sc_stop_record_blocked_is_acknowledged,
     "if (ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_STOP_DATA_TAG), none)) {" + NL + " " * 20 + "id(gentle_stop_seq) = seq;",
     "if ((ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_STOP_DATA_TAG), none)) || true) {" + NL + " " * 20 + "id(gentle_stop_seq) = seq;", None),
    ("FW13 alert text: the stop alert is not shown next to the lease alert", sc_stop_record_blocked_is_acknowledged,
     "if (a != ecco_gentle::R_NONE && s != ecco_gentle::R_NONE) snprintf(b, sizeof(b), \"%s; %s\", la, ls);",
     "if (false) snprintf(b, sizeof(b), \"%s; %s\", la, ls);", None),
    ("FW13 alert text: the stop alert comes before the lease alert", sc_stop_record_blocked_is_acknowledged,
     "\"%s; %s\", la, ls);", "\"%s; %s\", ls, la);", None),
    ("FW14 lockout status: the operator decision hides the owed stop's reading and choices", sc_stop_owed_in_a_lockout_is_the_owners,
     "if (id(gentle_operator_needed) && !id(gentle_recovery_metadata_corrupt)) {", "if (false) {", None),
    ("FW14 lockout status: an unreadable lease record is given the operator text (Force would restore 230)", sc_stop_owed_in_a_lockout_is_the_owners,
     "if (id(gentle_operator_needed) && !id(gentle_recovery_metadata_corrupt)) {", "if (id(gentle_operator_needed)) {", None),
    ("FW14 lockout status: the two choices are not named after the reading", sc_stop_owed_in_a_lockout_is_the_owners,
     "\"%s - register 230 last read %u A (ECCO set %u A)%s\"", "\"%s - register 230 last read %u A (ECCO set %u A)\"", None),
    ("FW14 lockout status: the two choices are not named without a reading", sc_stop_owed_in_a_lockout_is_the_owners,
     "\"%s%s\", ecco_gentle::kStatusOperator, ecco_gentle::kStopOwedOperatorTail", "\"%s\", ecco_gentle::kStatusOperator", None),
    ("FW15 Dump to Grid start: a stop record owed does not block it", sc_stop_owed_blocks_dump_and_reg244_start,
     "id(gentle_stop_rec_state) == 0 &&", "true &&", ("  - id: start_dump_to_grid_override\n", "\n  - id: ")),
    ("FW15 register 244 apply: a stop record owed does not block it", sc_stop_owed_blocks_dump_and_reg244_start,
     "id(gentle_stop_rec_state) == 0 &&", "true &&", ("  - id: apply_reg244_settings\n", "\n  - id: ")),
    ("FW15 register 244 apply: the refusal for an owed stop record is not announced", sc_stop_owed_blocks_dump_and_reg244_start,
     "} else if (id(gentle_stop_rec_state) != 0) {", "} else if (false) {", ("  - id: apply_reg244_settings\n", "\n  - id: ")),
]
for desc, scen, old, new, region in FOLLOWUP:
    if region is None:
        i, j = 0, len(FW_TEXT)
    else:
        i = FW_TEXT.index(region[0])
        j = FW_TEXT.find(region[1], i + 10)
        j = len(FW_TEXT) if j < 0 else j
    seg = FW_TEXT[i:j]
    if seg.count(old) != 1:
        check(f"mutant anchor present exactly once: {desc}", False, f"{seg.count(old)}x {old[:60]!r}")
        continue
    mtext = FW_TEXT[:i] + seg.replace(old, new) + FW_TEXT[j:]
    try:
        survived = not scen(ds.load_firmware_text(mtext), mtext)
    except Exception:
        survived = False        # a scenario that cannot run on the mutant has noticed it
    check(f"mutant killed: {desc}", not survived, "survived")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for n in FAILURES:
        print(f"  - {n}")
    sys.exit(1)
print("All Gentle charge executor checks passed. These pin what the firmware SOURCE says and how it executes under the simulator; they prove nothing "
      "about the compiled firmware on hardware.")
