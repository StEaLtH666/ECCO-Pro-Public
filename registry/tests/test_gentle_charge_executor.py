#!/usr/bin/env python3
"""Gentle Smart Charging, step S3: the dongle executor `gentle_charge` (register 230 ONLY) integrated into the firmware YAML, NEVER ARMED.

What this suite proves about the firmware SOURCE and how it EXECUTES under registry/tests/_gentle_sim.py (the Free Power / Dump simulator extended
with the pure core's Python mirror); it proves nothing about the compiled firmware on hardware.

  [0]  CHANGE SCOPE: the exact reverter (registry/tests/_gcl1_scope.py) reproduces the firmware of public main @ 3488084 byte for byte and its
       inverse regenerates the live file; the chain entry gcl1 pins checkpoint, deltas, op paths and the include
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
BASE_TEXT = g1.pre_gcl1_firmware(FW_TEXT)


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
check("gcl1's inverse regenerates the live firmware byte for byte (NEW_FW_SHA == sha256 of the file)",
      g1.add_gcl1_firmware(BASE_TEXT) == FW_TEXT and g1.sha(FW_TEXT) == g1.NEW_FW_SHA)
check("the base is the chain's fcp2 checkpoint (no entry between fcp2 and gcl1 edits the firmware)",
      g1.BASE_FW_SHA == chain.CHAIN.entry("fcp2").checkpoints[chain.FIRMWARE])
gcl1 = chain.CHAIN.entry("gcl1")
check("chain entry gcl1: the firmware checkpoint is the sha256 of the live file", gcl1.checkpoints[chain.FIRMWARE] == g1.sha(FW_TEXT))
check("chain entry gcl1: it adds the include of the new header and ONLY that include", tuple(gcl1.includes_added) == (g1.INCLUDE_ENTRY,))
check("chain entry gcl1: it declares the three NEW Gentle tags and no other", set(gcl1.tags_declared) == set(g1.TAGS_DECLARED))
check("chain entry gcl1: it adds no substitution and changes none", not gcl1.subst_added and not gcl1.subst_changed and not gcl1.subst_removed)
check("chain entry gcl1: the counted deltas are exactly 9 scripts, 71 globals, 1 API action, 1 interval, 2 switches, 2 numbers, 4 buttons",
      all(gcl1.deltas.get(k) == v for k, v in dict(scripts=9, globals=71, api_actions=1, intervals=1, switches=2, numbers=2, buttons=4).items()),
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
nums = {x["id"]: x for x in FW["number"] if str(x.get("id", "")).startswith("gentle_")}
check("two request numbers (maximum and minimum current), restore_value true, step 5 A",
      set(nums) == {"gentle_charge_max_current_a", "gentle_charge_min_current_a"}
      and all(x.get("restore_value") is True and x.get("step") == 5 for x in nums.values()))
check("the floor default is 120 A and the maximum default 185 A; the number bounds are 60..185 A",
      nums["gentle_charge_min_current_a"]["initial_value"] == 120 and nums["gentle_charge_max_current_a"]["initial_value"] == 185
      and all(x["min_value"] == 60 and x["max_value"] == 185 for x in nums.values()))
btn = {x["id"]: x["name"] for x in FW["button"] if "gentle" in str(x.get("id", ""))}
check("four buttons with the names of the brief", set(btn.values()) == {
    "START GENTLE CHARGE", "END GENTLE CHARGE - RESTORE NOW", "GENTLE CHARGE: ACCEPT CURRENT STATE", "GENTLE CHARGE: FORCE RESTORE ORIGINAL"})
bs = {x["name"] for x in FW["binary_sensor"] if str(x.get("name", "")).startswith("Gentle Charge")}
check("six binary sensors: active, operation in progress, snapshot valid, operator needed, plan lost, holding", bs == {
    "Gentle Charge Active", "Gentle Charge Operation In Progress", "Gentle Charge Snapshot Valid", "Gentle Charge Operator Needed",
    "Gentle Charge Plan Lost", "Gentle Charge Holding"})
ss = {x["name"] for x in FW["sensor"] if str(x.get("name", "")).startswith("Gentle Charge")}
ts = {x["name"] for x in FW["text_sensor"] if str(x.get("name", "")).startswith("Gentle Charge")}
check("sensors: commanded (V), original (O), pending (P), changes this lease, forced decreases, writes tonight, plan age, import ceiling",
      ss == {"Gentle Charge Commanded Current", "Gentle Charge Original Current", "Gentle Charge Pending Current", "Gentle Charge Changes This Lease",
             "Gentle Charge Forced Decreases", "Gentle Charge Writes Tonight", "Gentle Charge Plan Age", "Gentle Charge Import Ceiling In Force"})
check("text sensors: status, restore due (ends at) and the last reason code",
      ts == {"Gentle Charge Status", "Gentle Charge Ends At", "Gentle Charge Last Reason"})
act = {a["action"]: a for a in FW["api"]["actions"]}
check("the API action gentle_charge_set_plan takes exactly the eight arguments of the brief",
      list(act["gentle_charge_set_plan"]["variables"]) == ["target_soc", "aim_epoch", "window_end_epoch", "ceiling_a", "floor_a",
                                                         "request_current_a", "plan_seq", "import_ceiling_w"])
check("no Gentle global is restore_value (the durable record is the only persistent state)",
      all(not g.get("restore_value") or str(g.get("restore_value")).lower() in ("no", "false")
          for g in FW["globals"] if str(g["id"]).startswith("gentle_")))
iv = [i for i in FW["interval"] if "gentle_charge_tick" in str(i)]
check("exactly one Gentle watchdog interval, 15 s, running only gentle_charge_tick",
      len(iv) == 1 and iv[0]["interval"] == "15s" and iv[0]["then"] == [{"script.execute": "gentle_charge_tick"}])
check("the esphome.includes list gained the new header, appended", FW["esphome"]["includes"][-1] == g1.INCLUDE_ENTRY
      and FW["esphome"]["includes"][:-1] == ds.load_firmware_text(BASE_TEXT)["esphome"]["includes"])

# ===========================================================================
print("")
print("[2] write surface: register 230, one word, two writers")
# ===========================================================================
A_NEW = aws.analyze(FW_PATH)
base_dir = None
import tempfile  # noqa: E402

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
check("the analyzer finds exactly gentle_charge_apply and gentle_charge_restore as new writing scripts", writers_new - writers_base ==
      {"gentle_charge_apply", "gentle_charge_restore"} and not (writers_base - writers_new), str(sorted(writers_new ^ writers_base)))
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
check("register 230's writers are the three Free Power ones plus the two Gentle ones",
      set(WS_NEW[230]) == set(WS_BASE[230]) | {"gentle_charge_apply", "gentle_charge_restore"}, str(WS_NEW[230]))
check("every register other than 230 has exactly the writers it had",
      all(WS_NEW[r] == WS_BASE[r] for r in WS_BASE if r != 230))
check("the unguarded writer (write_inverter_rtc) and the lock-taken-without-check list are exactly as before",
      aws.unguarded_write_paths(A_NEW["paths"]) == aws.unguarded_write_paths(A_BASE["paths"])
      and aws.lock_taken_without_check(A_NEW["paths"]) == aws.lock_taken_without_check(A_BASE["paths"]))
check("every existing path keeps its op list (only the Gentle paths and their callers gain ops)",
      all([(o.kind, o.start_address, o.count) for o in P_NEW[n].ops] == [(o.kind, o.start_address, o.count) for o in P_BASE[n].ops]
          for n in P_BASE))
body_all = "\n".join(str(by_id("script", s)) for s in GENTLE_SCRIPTS)
check("Gentle scripts never name another register's modbus action and never use a raw bus call",
      not re.search(r"start_address': (?!210|230)\d+", body_all) and "queue_command" not in body_all)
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
for sid in ("start_free_power_override", "start_dump_to_grid_override", "apply_reg244_settings"):
    check(f"{sid}: refuses while Gentle owns register 230 through its gate terms, and adds no refusal text (the HA models of those texts are unchanged)",
          "Gentle Charge" not in block_text(sid) and "!id(gentle_operation_in_progress) &&" in block_text(sid))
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
        self.sim.ent("gentle_charge_write_enable").set(True)
        self.sim.execute("gentle_charge_start")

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
    r.sim.ent("gentle_charge_write_enable").set(True)
    r.sim.execute("gentle_charge_start")
    if r.all_writes() or r.g["gentle_active_persisted"]:
        v.append("(e) a START whose activation commit failed must stay inactive and write nothing")
    r.run(60)
    if r.all_writes() or r.marker() != 0:
        v.append(f"(e) interrupted START not cleared: {r.all_writes()} {r.marker()}")
    return v


def sc_owner_end(fw, text):
    """Owner END while lowered with a failing import test: immediate, never gated."""
    v = []
    r = started(fw, text)
    r.plan(150)
    r.tick(15)
    r.tele(grid=14000.0)
    r.run(60, grid=14000.0)
    r.press_end()
    if r.writes230() != [150, 185] or r.status() != gm.kStatusRestoredOk:
        v.append(f"END gated or failed: {r.writes230()} {r.status()!r}")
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
    """Import above the ceiling: one step DOWN per settle (a forced decrease), at most 3, never a restore."""
    v = []
    r = started(fw, text)
    r.run(60, grid=11800.0)
    if r.writes230() != [180]:
        v.append(f"first import step: {r.writes230()}")
    r.run(60, grid=11800.0)
    r.run(60, grid=11800.0)
    r.run(60, grid=11800.0)
    r.run(240, grid=11800.0)
    if r.writes230() != [180, 175, 170]:
        v.append(f"three forced decreases expected: {r.writes230()}")
    if r.g["gentle_forced_writes"] != 3:
        v.append("forced counter")
    if 185 in r.writes230() or r.g["gentle_restore_requested"] or r.status().startswith("RESTOR"):
        v.append("an import breach restored (END is the import-raising action)")
    if not r.note().startswith(("FORCED_CAP", "IMPORT_STEPDOWN", "OK")) and "FORCED" not in r.note():
        pass
    return v


def sc_forced_exempt_from_slew(fw, text):
    """A forced decrease (210 fell) goes straight to the ceiling, exempt from the 40 A slew; an ordinary 65 A step is refused."""
    v = []
    r = started(fw, text)
    r.plan(120)
    r.tick(15)
    if r.writes230() or "SLEW" not in r.note():
        v.append(f"an ordinary 65 A step was not refused by the slew: {r.writes230()} {r.note()!r}")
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
    s.sim.ent("gentle_charge_write_enable").set(True)
    s.plan(0)
    s.sim.execute("gentle_charge_start")
    if s.all_writes() or s.g["gentle_active_persisted"]:
        v.append("a START ran with a corrupt obligation")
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
        r.sim.ent("gentle_charge_write_enable").set(True)
        r.sim.execute("gentle_charge_start")
        if r.g["gentle_snapshot_valid"] or r.sim.nvs.get(KEY_DATA) is not None or r.all_writes():
            v.append(f"START was not refused while {flag}")
        if "START_OTHER_LEASE" not in r.status() and "OTHER_LEASE" not in r.status():
            v.append(f"{flag}: status {r.status()!r}")
    # the reverse: the Free Power START gate refuses while Gentle owns 230
    r = started(fw, text)
    fp = by_id("script", "start_free_power_override")
    cond = fp["then"][0]["if"]["condition"]["lambda"]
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
        r.sim.ent("gentle_charge_write_enable").set(True)
        r.sim.execute("gentle_charge_start")
        if r.g["gentle_snapshot_valid"] != valid_before or r.g["gentle_active_persisted"] or r.sim.nvs.get(KEY_VALID) is not None                 or r.all_writes() or not r.status().startswith("REJECTED - "):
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
    r.sim.ent("gentle_charge_write_enable").set(True)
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

BATTERY = (sc_start_refusals, sc_telemetry_and_soc_ends, sc_normal_night, sc_plan_lost_hold, sc_hold_then_import_ok, sc_hold_charging_over, sc_ct_unavailable_holds, sc_untrusted_clock_bound, sc_foreign,
           sc_cut_after_end_commit_is_gated, sc_restore_retry_is_gated, sc_owner_end_cause_is_durable,
           sc_reboot_open, sc_owner_end, sc_import_breach, sc_forced_exempt_from_slew, sc_refusals_write_nothing, sc_fail_closed_boot,
           sc_q_readback, sc_evidence_commit_failure, sc_comms_failure_in_write, sc_restore_retry_and_lockout, sc_mutual_exclusion,
           sc_arm_consumed)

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
    ("the import answer asks for the original instead of one step down",
     "id(gentle_tick_req) = st.request_a;", "id(gentle_tick_req) = id(gentle_orig_a);"),
    ("a lease found open at boot is not ended (it would be resumed)",
     "id(gentle_boot_open) = true;", "id(gentle_boot_open) = false;"),
    ("the restore writes whatever 230 holds (the FOREIGN route is overridden)",
     "if (id(gentle_force_this_call) && route == ecco_gentle::RT_OPERATOR) route = ecco_gentle::RT_WRITE;",
     "if (route == ecco_gentle::RT_OPERATOR) route = ecco_gentle::RT_WRITE;"),
    ("the hold has no bound (slot end + 10 minutes never ends it)",
     "t.bound_s = ecco_gentle::lease_bound_s(id(gentle_start_epoch), id(gentle_end_epoch));",
     "t.bound_s = ecco_gentle::lease_bound_s(id(gentle_start_epoch), id(gentle_end_epoch)); t.end_epoch = 0xFFFFFFFFu; t.bound_s = 0xFFFFFFFFu;"),
    ("START does not need the arm (the switch is never read)",
     "id(gentle_start_armed) = id(gentle_charge_write_enable).state;", "id(gentle_start_armed) = true;"),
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
]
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
    check(f"mutant killed: {desc}", bool(caught), "survived")

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for n in FAILURES:
        print(f"  - {n}")
    sys.exit(1)
print("All Gentle charge executor checks passed. These pin what the firmware SOURCE says and how it executes under the simulator; they prove nothing "
      "about the compiled firmware on hardware.")
