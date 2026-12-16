#!/usr/bin/env python3
"""fixfw5 (round 5 of the firmware lane): the firmware glue of the part G review fixes, pinned against the REAL firmware text and run in the repository's simulator
(registry/tests/_dump_sim.py, with its transparent `ecco_r1::` stubs). The arithmetic and the state machines themselves are proven by registry/tests/r1_runtime_harness.cpp (test_r1_runtime.py,
scenarios s_fw5_*) and by the lockstep suites (test_urm_core.py S1c, S1d); this suite proves that the firmware gives them the right inputs and publishes the right words.

  [1] FW5-04 / VC-08 (ED-01, extended): EVERY sentence the six TOU apply scripts can publish into the result the Home Assistant editor copies (its first 120 characters) is at most 119 characters, and the sentence of the
      recovery states is the short one at all seven apply sites (six slots and register 244);
  [2] FW5-07 / VC-07 the battery reading of the 1 s tick is not known while register 190 is frozen (the exact-repeat rule of the Dump guard), and the runtime's tick feeds the 30 s mean;
  [3] FW5-13 / VC-10 and FW5-06 / VC-06 the three restores state the seconds and the inverter-clock view of the shared slot model; only the Dump end states that it ends a discharge;
  [4] FW5-08 / VC-04 the armed Restart override says what a restart LOSES (an unstored record, a waiting request) and keeps its old words for the states that the boot path re-opens;
  [5] the Home Assistant editor keeps 120 characters (the cut the sentences must fit).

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
import _gentle_sim as gs  # noqa: E402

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
SCRIPTS = {s["id"]: s for s in FW["script"]}
HA_EDITOR = (ROOT / "home-assistant" / "packages" / "ecco_tou_target_soc_edit.yaml").read_text(encoding="utf-8")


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
# [1] FW5-04 / VC-08: every editor sentence fits the 120 characters the Home Assistant editor keeps
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[1] every sentence of the six apply scripts fits the editor's 120 characters, the recovery sentence is the short one at all seven sites (FW5-04)")
LINES = TEXT.split("\n")
starts = [i for i, l in enumerate(LINES) if re.match(r"\s*- id: apply_manual_slot\d", l)]
check("there are six apply scripts", len(starts) == 6)
RESULT_LITERAL = re.compile(r'manual_config_last_result\)\.publish_state\(\s*"((?:[^"\\]|\\.)*)"')
longest = 0
n_literals = 0
too_long = []
for s0 in starts:
    e0 = s0 + 1
    while e0 < len(LINES) and not re.match(r"\s*- id: ", LINES[e0]):
        e0 += 1
    seg = "\n".join(LINES[s0:e0])
    for m in RESULT_LITERAL.finditer(seg):
        n_literals += 1
        longest = max(longest, len(m.group(1)))
        if len(m.group(1)) > 119:
            too_long.append((s0 + 1, len(m.group(1)), m.group(1)[:60]))
check("every literal sentence a slot apply script publishes into the editor's result is at most 119 characters, so the editor's first 120 characters keep ALL of it (the recovery sentence was 165: 'nothing written' was cut off)",
      n_literals >= 110 and not too_long and longest <= 119, str(too_long[:3]))
NEW_LATCH = "REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait"   # fixfw6 (FW6-05 / VF-05): changed deliberately, the FW5 sentence ("... Restore the saved profile first") advised a restore that is refused (NOT_TERMINAL) while only a planned stop is owed; the checks below (at most 119 characters, nothing written, seven sites) are unchanged
OLD_LATCH_WORDS = "ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record"
check("the sentence of the recovery states is the short one: it keeps the refusal, the reason and 'nothing written' within 119 characters", len(NEW_LATCH) <= 119 and "nothing written" in NEW_LATCH and NEW_LATCH.startswith("REJECTED - "))
check("... at the six slot apply scripts and at the register 244 apply: seven sites, none of them still the old 165 character sentence", TEXT.count(f'publish_state("{NEW_LATCH}");') == 7 and OLD_LATCH_WORDS not in TEXT)
check("... each published right after the guard asks r1_editor_blocked (the same state, the same sentence)", len(re.findall(r"r1_editor_blocked\(ecco_r1::r1_rt\(\), ecco_r1::r1_facts\(\)\)\)[^\n]*\n?[^\n]*" + re.escape(NEW_LATCH), TEXT)) == 7)
guard = [lam for s0 in SCRIPTS if s0.startswith("apply_manual_slot") for lam in lambdas(SCRIPTS[s0]) if "r1_editor_hold_text" in lam]
check("the dynamic sentences come from r1_editor_hold_text into a 201 character buffer (the harness pins every one of them at most 119)", len(guard) == 6 and all("char hb[201];" in lam for lam in guard))
mx = re.search(r"fw_result: \"\{\{ states\('sensor\.ecco_clock_dongle_manual_configuration_last_result'\)\[:(\d+)\] \}\}\"", HA_EDITOR)
check("[5] the Home Assistant editor copies the first 120 characters of the firmware's result (fw_result[:120]): the sentences above fit it whole", mx is not None and int(mx.group(1)) == 120 and longest < int(mx.group(1)))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [2] FW5-07 / VC-07: the battery reading of the 1 s tick
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[2] the battery reading is not known while register 190 is frozen; the tick feeds the 30 s mean (FW5-07)")
tick = next(lam for iv in FW["interval"] for lam in lambdas(iv) if "ecco_r1::r1_tick(rt, f);" in lam)
batt_i = tick.index("f.batt_ok = ecco_r1::r1_battery_fresh(")
batt_stmt = " ".join(tick[batt_i:tick.index("f.batt_discharge_w =")].split())
check("the battery reading counts as KNOWN only when it is fresh, present, a number and NOT frozen (the exact-repeat counter of the Dump guard against its frozen sample count)",
      batt_stmt == "f.batt_ok = ecco_r1::r1_battery_fresh(ms, id(dump_bp_last_ms)) && id(ecco_battery_power).has_state() && !std::isnan(id(ecco_battery_power).state) && "
                   "!ecco_r1::r1_battery_frozen(id(dump_bp_same_count), ${ecco_dump_frozen_samples});", batt_stmt)
check("the sample count is the Dump guard's own substitution, not a number of this lane", "!ecco_r1::r1_battery_frozen(id(dump_bp_same_count), ${ecco_dump_frozen_samples});" in TEXT and FW["substitutions"]["ecco_dump_frozen_samples"] == "6")
check("the counter is kept by the battery power sensor's own callback for every valid sample, whether or not a Dump lease is open (the guard's idle rule resets it for an idle battery that the grid explains)",
      TEXT.count("id(dump_bp_same_count)++;") == 1 and TEXT.count("if (x == id(dump_bp_last_w) && !idle) id(dump_bp_same_count)++;") == 1)
check("the discharge fact is stated after the reading and before the tick, and the runtime's own tick feeds the 30 s mean from it (one sample per tick, only while the reading is known)",
      tick.index("f.batt_discharge_w =") > batt_i and tick.index("f.batt_discharge_w =") < tick.index("ecco_r1::r1_tick(rt, f);")
      and "if (f.batt_ok) r1_batt_sample(rt, now, f.batt_discharge_w);" in HEADER)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [3] FW5-13 / VC-10 and FW5-06 / VC-06: the restores
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[3] the three restores state the seconds and the inverter-clock view; only the Dump end ends a discharge (FW5-13, FW5-06)")
VIEW_ARGS = "wall.is_valid() ? (uint8_t) wall.second : (uint8_t) 0, r1f.inv_view_ok, r1f.inv_view_diff_s);"
check("every call of the slot-running model by the restores names the seconds and the inverter-clock view (three calls)", TEXT.count("ecco_r1::r1_grid_slot_running(") == 3 and TEXT.count(VIEW_ARGS) == 3)
check("only the Dump restore passes ends_discharge: the two Free Power restores end a charge, not a discharge",
      TEXT.count("saved_p, running, running, true);") == 1 and TEXT.count("saved_p, true, running);") == 2)
fp_gate = find_lambda(SCRIPTS["restore_free_power_snapshot"], "Restore held by the safe-release gate")
dump_gate = find_lambda(SCRIPTS["restore_dump_to_grid_snapshot"], "r1_dump_hold) = 0;")


def gsim(**g):
    sim = gs.GentleSim(FW)
    for k, v in g.items():
        sim.set_global(k, v)
    sim.D.r1.calls.clear()
    return sim


def calls(sim, name):
    return [c for c in sim.D.r1.calls if c[0] == name]


sim = gsim(free_power_target_reg230=120, free_power_snapshot_reg230=185, free_power_target_tou_power=3000, free_power_snapshot_reg256=8000, free_power_restore_gate_ok=False)
sim.run_lambda(fp_gate)
check("Free Power restore (run for real): the slot model is asked with the seconds and the inverter-clock view, and the gate is NOT told that the raise ends a discharge", len(calls(sim, "r1_grid_slot_view")) == 1
      and len(calls(sim, "r1_legacy_restore_gate")) == 1 and not calls(sim, "r1_legacy_restore_gate_ends_discharge"))
sim = gsim(dump_snapshot_valid=True, dump_marker_state=1, dump_snapshot_reg256=8000)
sim.run_lambda(dump_gate)
check("Dump restore (run for real): the slot model is asked with the seconds and the view, and the gate IS told that the raise ends a discharge", len(calls(sim, "r1_grid_slot_view")) == 1
      and len(calls(sim, "r1_legacy_restore_gate")) == 1 and len(calls(sim, "r1_legacy_restore_gate_ends_discharge")) == 1)
check("the header: r1_legacy_restore_gate takes ends_discharge as its last, defaulted parameter and a Dump end states DR_ALWAYS", "bool ends_discharge = false) {" in HEADER and "if (ends_discharge) g.discharge_rule = DR_ALWAYS;" in HEADER)
check("the header: the tickable mask takes the inverter-clock view out, and the baseline re-tick asks the mask again at the gate",
      "f.tickable_mask = (uint8_t) (f.tickable_mask & ~r1_slot_view(start, t_inv, kSlotDueSoonS, nullptr));" in HEADER and "if (((f.tickable_mask >> b.slot) & 1u) != 0) {\n        g.discharge_rule = DR_NEVER;" in HEADER)   # fixfw6 (FW6-01): the same statement, now a block (the idle flag follows it)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [4] FW5-08 / VC-04: the armed Restart override
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
print("[4] the armed Restart override says what a restart LOSES (FW5-08)")


def restart(s, armed):
    s.ent("ecco_restart_arm").state = armed
    s.g["ecco_restart_arm_ms"] = s.millis()
    n = len(s.pressed)
    s.execute("ecco_restart_request")
    return len(s.pressed) > n, str(s.ent("ecco_restart_status").state)


r = ds.Sim(FW)
r.D.r1.census_owed = "a recovery episode is open (the recovery latch is set)"
r.D.r1.census_loses = False
did, st = restart(r, True)
check("an owed state that the boot path re-opens (the latch, an open record, an owed planned stop): the override still says so", did and st.startswith("RESTARTING (override) - a recovery episode is open") and st.endswith("the boot path re-opens it from the durable markers"), st)
r = ds.Sim(FW)
r.D.r1.census_owed = "an R1 record is not stored yet"
r.D.r1.census_loses = True
did, st = restart(r, True)
check("a record that is not stored yet (its commit failed): the override still works (a restart is the way out of a failing store) but it says that the restart LOSES it, and does NOT claim that the boot path re-opens it",
      did and "LOSES it" in st and "re-opens" not in st and st.startswith("RESTARTING (override) - an R1 record is not stored yet"), st)
r = ds.Sim(FW)
r.D.r1.census_owed = "an R1 record is not stored yet"
r.D.r1.census_loses = True
did, st = restart(r, False)
check("... and without the arm it is refused and says why", not did and st.startswith("REFUSED - an R1 record is not stored yet"), st)
r = ds.Sim(FW)
r.D.r1.census_busy = "an R1 record is being stored"
did, st = restart(r, True)
check("a record that is being stored right now (its commit has not failed) is BUSY: never overridable", not did and "never overridable" in st, st)
census_lam = lambdas(SCRIPTS["ecco_safety_census"])[0]
check("the census asks the runtime for busy terms before the owed ones, as before", census_lam.index("r1_census_is_busy") < census_lam.index("r1_census_is_owed"))
check("the override asks the runtime whether the restart loses state, at the moment of the restart", find_lambda(SCRIPTS["ecco_restart_request"], "r1_census_loses(ecco_r1::r1_rt())") is not None)

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print("  " + f)
    sys.exit(1)
print("PASS: the firmware glue of the part G review fixes (FW5)")
