#!/usr/bin/env python3
"""fixfw6 (round 6 of the firmware lane): the firmware glue of the part H review fixes, pinned against the REAL firmware text and run in the repository's simulator
(registry/tests/_dump_sim.py, with its transparent `ecco_r1::` stubs). The arithmetic and the state machines themselves are proven by registry/tests/r1_runtime_harness.cpp (test_r1_runtime.py,
scenarios s_fw6_*), by the gate vectors (test_safe_release_core.py, rows I01 .. I19) and by the lockstep suite (test_urm_core.py S1e); this suite proves that the firmware gives them the right inputs and
publishes the right words.

  [1] FW6-05 / VF-05 the sentence of the recovery states is true in the latch state AND in the owed-stop state, at all seven apply sites, at most 119 characters (ED-01, extended);
  [2] FW6-04 / VF-04 the six apply scripts pass the staged Generator source bit to the editor guard (the saved profile has no Generator source);
  [3] FW6-03 / VF-03 the Dump restore: held ONLY for the unknown battery reading it restores register 244 first and CONTAINS the slot powers (never a raise), the attempt is a PARTIAL one (the obligation and the
      retries stay), and it completes when the reading is back; every other hold still holds the whole attempt;
  [4] FW6-07 / VF-07 the armed Restart override says "a restart LOSES it" once when the reason already names the record;
  [5] the header facts the glue relies on (VF-01 .. VF-04, VF-07).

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

if not hasattr(ds.Entity, "current_option"):
    ds.Entity.current_option = lambda self: self.state  # a select keeps its option in .state (the Manual TOU suites do the same)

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
GATE_H = (ROOT / "firmware" / "include" / "ecco_safe_release.h").read_text(encoding="utf-8")
URM_H = (ROOT / "firmware" / "include" / "ecco_urm.h").read_text(encoding="utf-8")
SCRIPTS = {s["id"]: s for s in FW["script"]}
HA_EDITOR = (ROOT / "home-assistant" / "packages" / "ecco_tou_target_soc_edit.yaml").read_text(encoding="utf-8")
SUBS = FW["_substitutions"]


def lambdas(node):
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


def find_lambda(tree, needle):
    for lam in lambdas(tree):
        if needle in lam:
            return lam
    return None


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [1] FW6-05 / VF-05: the sentence of the recovery states
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[1] the sentence of the recovery states is true in the latch state and in the owed-stop state, at all seven sites (FW6-05)")
NEW_LATCH = "REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait"
FW5_LATCH = "REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first"
check("the sentence is at most 119 characters (the editor keeps 120), starts REJECTED and keeps 'nothing written'", len(NEW_LATCH) <= 119 and NEW_LATCH.startswith("REJECTED - ") and "nothing written" in NEW_LATCH, str(len(NEW_LATCH)))
check("it says what to do in BOTH states: restore the saved profile when an emergency latched, wait when only the planned stop is owed (the FW5 sentence advised a restore that is refused NOT_TERMINAL in the owed-stop state)",
      "Latched: Restore the saved profile" in NEW_LATCH and NEW_LATCH.endswith("; else wait") and "profile first" not in NEW_LATCH and all(w in NEW_LATCH for w in ("latch", "pending", "owed stop", "recovery is open")))
check("the FW5 sentence is gone from the firmware, and the new one stands at exactly seven sites (six apply scripts and the register 244 apply)", FW5_LATCH not in TEXT and TEXT.count(f'publish_state("{NEW_LATCH}");') == 7)
check("... each published right after the guard asks r1_editor_blocked (the same state, the same sentence)", len(re.findall(r"r1_editor_blocked\(ecco_r1::r1_rt\(\), ecco_r1::r1_facts\(\)\)\)[^\n]*\n?[^\n]*" + re.escape(NEW_LATCH), TEXT)) == 7)
LINES = TEXT.split("\n")
starts = [i for i, l in enumerate(LINES) if re.match(r"\s*- id: apply_manual_slot\d", l)]
RESULT_LITERAL = re.compile(r'manual_config_last_result\)\.publish_state\(\s*"((?:[^"\\]|\\.)*)"')
longest = 0
n_lit = 0
too_long = []
for s0 in starts:
    e0 = s0 + 1
    while e0 < len(LINES) and not re.match(r"\s*- id: ", LINES[e0]):
        e0 += 1
    for m in RESULT_LITERAL.finditer("\n".join(LINES[s0:e0])):
        n_lit += 1
        longest = max(longest, len(m.group(1)))
        if len(m.group(1)) > 119:
            too_long.append((s0 + 1, len(m.group(1)), m.group(1)[:60]))
check("ED-01 (extended): every literal sentence a slot apply script publishes into the editor's result is still at most 119 characters (110+ literals)", n_lit >= 110 and not too_long and longest <= 119, str(too_long[:3]))
r244 = [m.group(1) for m in re.finditer(r'reg244_last_result\)\.publish_state\("((?:[^"\\]|\\.)*)"\);', TEXT) if m.group(1).startswith("REJECTED - recovery is open")]
check("the register 244 apply's sentence is the same one", r244 == [NEW_LATCH])
mx = re.search(r"fw_result: \"\{\{ states\('sensor\.ecco_clock_dongle_manual_configuration_last_result'\)\[:(\d+)\] \}\}\"", HA_EDITOR)
check("the Home Assistant editor still copies the first 120 characters of the firmware's result (fw_result[:120]): the sentence fits it whole", mx is not None and int(mx.group(1)) == 120 and len(NEW_LATCH) < int(mx.group(1)))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [2] FW6-04 / VF-04: the staged Generator source bit goes to the guard
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[2] the staged Generator source bit goes to the editor guard (FW6-04)")
BANK_A = {232: 1, 244: 2, 250: 100, 251: 200, 252: 300, 253: 400, 254: 500, 255: 600, 256: 3000, 257: 3000, 258: 3000, 259: 3000, 260: 3000, 261: 3000,
          268: 80, 269: 5, 270: 5, 271: 5, 272: 5, 273: 5, 274: 1, 275: 0, 276: 0, 277: 0, 278: 0, 279: 0}
STAGED = {1: (100, 200, 3000, 80), 2: (200, 300, 3000, 5), 3: (300, 400, 3000, 5), 4: (400, 500, 3000, 5), 5: (500, 600, 3000, 5), 6: (600, 100, 3000, 5)}


def apply_sim(n, source="Grid", mode="General", grid_enable=True, armed=True, **knobs):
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


def gen_note(sim):
    return [c for c in sim.D.r1.calls if c[0] == "r1_editor_hold_gen"]


for n in range(1, 7):
    notes = {src: gen_note(apply_sim(n, source=src)) for src in ("None", "Grid", "Generator", "Grid + Generator")}
    check(f"slot {n}: the guard is told the staged Generator bit (Generator and Grid + Generator: 1; Grid and None: 0), with the slot index {n - 1}",
          notes["Generator"] == [("r1_editor_hold_gen", n - 1, 1)] and notes["Grid + Generator"] == [("r1_editor_hold_gen", n - 1, 1)]
          and notes["Grid"] == [("r1_editor_hold_gen", n - 1, 0)] and notes["None"] == [("r1_editor_hold_gen", n - 1, 0)], str(notes))
calls = [c for c in apply_sim(4).D.r1.calls if c[0] in ("r1_editor_hold", "r1_editor_commit", "r1_editor_take_hold")]
check("the older shape of the call is unchanged (the slot, the times, the power, the target, the Grid bit, the global enable, the mode bits): the new argument is the last one", calls == [("r1_editor_hold", 3, 400, 500, 3000, 5, True, True, 4), ("r1_editor_commit",)], str(calls))
held = apply_sim(4, source="Grid + Generator", editor_hold=True, editor_take=True)
check("a refusal of the guard (the Generator bit introduced) writes nothing and spends the arm, exactly as every other refusal of the guard",
      not [e for e in held.modbus_log if e[0] == "write"] and held.ent("manual_config_write_enable").state is False and not held.g["manual_write_in_progress"])
check("the reason is one of the editor's own (below 128: bit 7 of rt.editor_reason is the 'a step' flag) and the header publishes its sentence, ED-01 (at most 119 characters, nothing written): the harness pins it",
      "constexpr uint8_t kEditorSourceOutside = 125;" in HEADER and "if (reason == kEditorSourceOutside) {  // FW6-04" in HEADER and "kEditorModeOutside, kEditorSourceOutside};" in (ROOT / "registry" / "tests" / "r1_runtime_harness.cpp").read_text(encoding="utf-8"))
check("the six call sites end with the staged Generator bit (one per slot)", all(
    TEXT.count(f'(id(manual_slot{k}_charge_source).current_option() == "Generator" || id(manual_slot{k}_charge_source).current_option() == "Grid + Generator") ? 1 : 0);') == 1 for k in range(1, 7)))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [3] FW6-03 / VF-03: the Dump restore held only for the unknown battery reading
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[3] the Dump restore held ONLY for the unknown battery reading restores register 244 first and contains the powers (FW6-03)")
CAP = int(SUBS["ecco_dump_capability_w"])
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


def lease_at(c, target=1000):
    """A lease whose controller has walked every slot to c W (the shape of test_dump_safety_fcp2.py lease_at)."""
    s = ds.Sim(FW)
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


# (a) the gate says that ONLY the battery reading holds the raise
s = lease_at(6000, target=5500)
s.D.r1.restore_allowed = False
s.D.r1.restore_reason = 100            # R_RAISE_CT_UNTRUSTED
s.D.r1.restore_battery_only = True
n_log = len(s.modbus_log)
end_dump(s)
block = [s.bank[r] for r in range(256, 262)]
check("held ONLY for the unknown battery reading: register 244 is restored FIRST (2: no export), the slot powers are CONTAINED at the 500 W floor (never above what the lease left, never the saved 8000 W), the restore is NOT declared done",
      s.bank[244] == 2 and block == [500] * 6 and s.g["dump_snapshot_valid"] and s.g["r1_dump_hold"] == 0 and s.g["r1_dump_raise_held"] is True, f"244={s.bank[244]} block={block} hold={s.g['r1_dump_hold']} raise_held={s.g['r1_dump_raise_held']}")
check("... the status says what happened (a PARTIAL restore: 244 restored, the powers at the floor, retried), not 'RESTORED OK' (it says what was done; it keeps the prefix of the DEFERRED family that the control state read model knows); at most 240 characters (Home Assistant keeps 255)",
      status(s).startswith("RESTORE DEFERRED - register 244 is restored") and "500 W floor" in status(s) and "RESTORED OK" not in status(s) and len(status(s)) <= 240, status(s))
check("... the obligation stays: the durable marker still says RESTORE_REQUIRED, the snapshot is kept, the attempt counts as a failed one with its backoff (retried automatically)",
      s.g["dump_marker_state"] == 1 and s.g["dump_comms_restore_attempts"] >= 1 and s.g["dump_failures"] >= 1 and not s.g["dump_operator_needed"], f"{s.g['dump_marker_state']} {s.g['dump_comms_restore_attempts']} {s.g['dump_operator_needed']}")
w256 = [e for e in s.modbus_log[n_log:] if e[0] == "write" and e[1] == 256]
check("... the powers were written as the floor only (500 W): no write of a power above it, anywhere in the attempt (the writes after the End)", all(v <= 500 for e in w256 for v in e[2]) and w256 != [], str(w256))
w244 = [e for e in s.modbus_log[n_log:] if e[0] == "write" and e[1] == 244]
first = next(i for i, e in enumerate(s.modbus_log[n_log:]) if e[0] == "write" and e[1] in (244, 256))
check("... register 244 is written BEFORE any power (the order of the restore: the export enable first)", w244 != [] and s.modbus_log[n_log:][first][1] == 244, str(s.modbus_log[n_log:][first]))
retry(s, 2)
check("while the battery reading stays unknown the retries stay partial: 244 stays restored, the powers stay at the floor, nothing is cleared", s.bank[244] == 2 and [s.bank[r] for r in range(256, 262)] == [500] * 6 and s.g["dump_snapshot_valid"] and status(s).startswith("RESTORE DEFERRED - register 244 is restored"), status(s))
s.D.r1.restore_allowed = True
s.D.r1.restore_battery_only = False
retry(s, 3)
check("the reading is back: the next attempt restores the whole snapshot (the original powers), verifies it and clears the obligation", s.bank[244] == 2 and [s.bank[r] for r in range(256, 262)] == [8000, 8000, 7000, 8000, 8000, 5000]
      and not s.g["dump_snapshot_valid"] and s.g["r1_dump_raise_held"] is False and status(s).startswith("RESTORED OK"), status(s))

# (b) any other hold still holds the WHOLE attempt: nothing is written, 244 stays
s = lease_at(6000, target=5500)
s.D.r1.restore_allowed = False
s.D.r1.restore_reason = 100
s.D.r1.restore_battery_only = False   # the CT, the latch, F4 or the room hold it (the runtime says the battery is not the only reason)
end_dump(s)
check("held for ANY other reason (a CT that is not fresh, the latch, a running F4, a house without room): the whole attempt waits as before, nothing written, 244 stays on export, the gate's own status was published",
      s.bank[244] == 0 and [s.bank[r] for r in range(256, 262)] == [6000] * 6 and s.g["r1_dump_hold"] == 100 and s.g["r1_dump_raise_held"] is False
      and any(str(x).startswith("RESTORE DEFERRED") for x in s.ent("dump_status").published), status(s))
# (c) allowed: the ordinary restore, untouched
s = lease_at(6000, target=5500)
end_dump(s)
check("allowed: the ordinary restore (every original written back and verified) is untouched", s.bank[244] == 2 and [s.bank[r] for r in range(256, 262)] == [8000, 8000, 7000, 8000, 8000, 5000] and not s.g["dump_snapshot_valid"] and status(s).startswith("RESTORED OK"), status(s))

dump_gate = find_lambda(SCRIPTS["restore_dump_to_grid_snapshot"], "r1_dump_hold) = 0;")
check("the gate lambda clears the flag together with the hold at every call, and the attempt's admission is still the pure term id(r1_dump_hold) == 0 (an attempt held only for the battery is NOT held by it)",
      dump_gate is not None and "id(r1_dump_raise_held) = false;" in dump_gate and dump_gate.index("id(r1_dump_raise_held) = false;") < dump_gate.index("r1_legacy_restore_gate(") and "id(r1_dump_hold) == 0;" in TEXT)
check("the new global is RAM only (restore_value no) and boolean, declared next to the hold", re.search(r"- id: r1_dump_raise_held\n    type: bool\n    restore_value: no\n    initial_value: 'false'", TEXT) is not None)
check("the flag is set only for 'not allowed AND battery_unknown_only' and the other holds keep their branch", "if (!lr.allowed && lr.battery_unknown_only) {" in TEXT and "} else if (!lr.allowed) {\n              id(r1_dump_hold) = lr.reason;" in TEXT)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [4] FW6-07 / VF-07: the armed Restart override
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[4] the armed Restart override does not repeat the clause when the reason already names the record (FW6-07)")


def restart(s, armed):
    s.ent("ecco_restart_arm").state = armed
    s.g["ecco_restart_arm_ms"] = s.millis()
    n = len(s.pressed)
    s.execute("ecco_restart_request")
    return len(s.pressed) > n, str(s.ent("ecco_restart_status").state)


r = ds.Sim(FW)
r.D.r1.census_owed = "an R1 record is not stored yet"
r.D.r1.census_loses = True
r.D.r1.census_names_loss = True
did, st = restart(r, True)
check("a record that is not stored yet: the override says it ONCE: 'RESTARTING (override) - an R1 record is not stored yet; a restart LOSES it' (it repeated 'an R1 record is not stored yet or a request is waiting')",
      did and st == "RESTARTING (override) - an R1 record is not stored yet; a restart LOSES it", st)
r = ds.Sim(FW)
r.D.r1.census_owed = "a recovery episode is open (the recovery latch is set)"
r.D.r1.census_loses = True
r.D.r1.census_names_loss = False
did, st = restart(r, True)
check("an episode that is open while a record is ALSO not stored: the reason does not name the record, so the long suffix stays", did and st.endswith("; an R1 record is not stored yet or a request is waiting: a restart LOSES it"), st)
r = ds.Sim(FW)
r.D.r1.census_owed = "a recovery episode is open (the recovery latch is set)"
r.D.r1.census_loses = False
did, st = restart(r, True)
check("a state that the boot path re-opens: the old words stay", did and st.endswith("; the boot path re-opens it from the durable markers"), st)
check("the glue asks the runtime with the reason text it is about to show, at the moment of the restart", find_lambda(SCRIPTS["ecco_restart_request"], "r1_census_reason_names_loss(id(ecco_unsafe_reason).c_str())") is not None)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [5] the header facts the glue relies on
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[5] the header facts the glue relies on (VF-01 .. VF-04, VF-07)")
check("VF-01: the idle flag exists in the gate input and is honoured for the re-tick of a source word only; the planned charge is the one term dropped (the house import is judged alone)",
      "bool idle_slot = false;" in GATE_H and "(g.idle_slot && g.kind == RK_RETICK_SOURCE) ? 0 : delta_ac_w(" in GATE_H)
check("VF-01: the URM states it for a tickable slot only when the inverter's own clock was read (UrmEnv.clock_view_ok, taken from the facts by r1_env), and the baseline re-tick does the same from the facts",
      "g.idle_slot = e.clock_view_ok;" in URM_H and "e.clock_view_ok = f.inv_view_ok && f.profile_class == PC_VALID && r1_times_equal(f.profile.reg250_255, f.slot_time);" in HEADER and "g.idle_slot = f.inv_view_ok && r1_times_equal(b.times, f.slot_time);" in HEADER and "bool clock_view_ok = true;" in URM_H)   # fixfw7 (FW7-03): changed deliberately: the same two statements, each with the slot-times condition the part I review (F2-03) asked for
check("VF-01: the glue already states the clock read of the 1 s tick (f.inv_view_ok from r1_inverter_clock_fresh, at most 90 s old: the RTC is read every 60 s)", "f.inv_view_ok = ecco_r1::r1_inverter_clock_fresh(rt, ms, f.utc_offset_s);" in TEXT and "- interval: 60s\n    startup_delay: 30s\n    then:\n      - if:\n          condition:\n            lambda: |-\n              return !id(correction_in_progress) && !id(manual_write_in_progress);\n          then:\n            - button.press:\n                id: read_inverter_clock" in TEXT)
check("VF-02: the small records are served only while the manager is idle or holding (r1_next_io), and the census says the same", "inline bool r1_small_commit_servable(const R1Runtime &rt) { return !f4_pending(rt.urm.f4) && (!urm_active(rt.urm) || rt.urm.stage == UST_HOLD); }" in HEADER
      and "if (f4_pending(rt.urm.f4) || (urm_active(rt.urm) && rt.urm.stage != UST_HOLD)) return r1_make_io(IO_WAIT, IP_NONE, 0, 0, 0);" in HEADER)
check("VF-03: the Dump end states DR_ALWAYS and the probe is the same gate with the battery taken as known (0 W)", "if (ends_discharge) g.discharge_rule = DR_ALWAYS;" in HEADER and "gate_decide(gate_with_battery(pg, true, 0)).decision == GD_ALLOW;" in HEADER)

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  " + f)
    sys.exit(1)
print("PASS: the firmware glue of the part H review fixes (FW6)")
