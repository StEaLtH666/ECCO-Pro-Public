#!/usr/bin/env python3
"""Supply limit (21 Dec 2026): the incoming supply limit is ONE persisted owner setting in AMPS on the dongle (factory 63 A, 25 to 100 A), so the planned 100 A supply needs no new firmware.

Header firmware/include/ecco_r1_contract.h (the pure functions), mirror registry/ecco_r1_contract.py, the firmware glue in firmware/ecco_clock_dongle_stage3_4_free_power.yaml (number Supply Limit,
switch Supply Limit Write Enable, text sensor Supply Limit Status, sensor Supply Import Cap W, the validator at the top of r1_boot, the START latch, the plan ingest line, the boot restore and
facts, the 1 s facts and clamp, the lease sidecar line). Host harnesses: registry/tests/supply_limit_harness.cpp (pure functions) and registry/tests/supply_limit_glue_harness.tpl (the REAL lambda
text extracted from the YAML and compiled against a mock of the ESPHome surface; it proves the firmware SOURCE's control flow, not ESPHome timing, the compiled binary or the inverter).

  [1] the contract header compiles under three standards with -Werror and the harness builds;
  [2] the pure functions: hand-written goldens (written HERE), C++ equals the Python mirror over sweeps (every amps value 0..130 and beyond, every cap, every decision input);
      the 11 kW limit at the factory 63 A does NOT rest on the envelope: ceiling_in_force_w and ceiling_fact_w carry the live cap as an argument;
  [3] MUTATION of the header: single-line mutants of the supply functions are each killed (compiler or probe);
  [4] the glue: the extracted YAML text equals what the YAML parser reads; the validator (VALID, INVALID for a corrupt integrity value / out-of-range / unreadable flash: the factory 63 A cap,
      never a larger value; published in the status text); the set_action (refusals, the arm and its 60 s window, nothing-open for a raise, a reduction always accepted and lowering the open
      Gentle latch, the checked flash sync, the integrity value written last, a power cut mid-flush, leaving INVALID needs the arm); the plan ingest refusing above the cap; the START latch
      min(); the boot restore min(); the facts; the standing clamp; the lease sidecar bound;
  [5] MUTATION of the glue: a missing min(), a raise without the arm, an invalid value that does not fall back to 63 A, a sync that is not checked, ... each killed.
  [6] the LAYERING inventory: every code line of the firmware and its mirrors that names the compile-time envelope (kImportCeilingMaxW, kLeaseCeilingMaxW) is listed with its reason; a new user must be
      bounded by the LIVE cap and added here (the 11 kW limit at the factory 63 A must not rest on the envelope or on a single min() in the glue).

Writes only below the temporary directory. No hardware, no network.
"""

from __future__ import annotations

import math
import re
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import ecco_r1_contract as K  # noqa: E402

CHK = H.Checker()
check = CHK.check

YAML_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
TEXT = YAML_PATH.read_text(encoding="utf-8")
SUBS = {"ecco_supply_limit_arm_window_ms": "60000", "ecco_supply_limit_default_check": "63012534"}
INF = math.inf


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# independent hand-written reference of the pure functions (NOT the model, NOT the header)
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def ref_cap(amps: int) -> int:
    w = min(amps, 100) * 216 - 2000
    return 0 if w < 1000 else (w // 1000) * 1000


def ref_bounded(cap: int) -> int:
    return max(3000, min(cap, 19000))


def ref_eff(latched: int) -> int:
    return 11000 if latched <= 0 else min(latched, 19000)


def ref_inforce(latched: int, cap: int) -> int:
    return min(ref_eff(latched), ref_bounded(cap))


def ref_fact(open_: bool, latched: int, cap: int) -> int:
    return ref_inforce(latched, cap) if open_ else (ref_bounded(cap) if ref_bounded(cap) < 11000 else 0)


def ref_live(valid: bool, amps: int) -> int:
    return ref_cap(amps if (valid and 25 <= amps <= 100) else 63)


def ref_decide(is_num: bool, req: int, cur: int, cur_valid: bool, armed: bool, idle: bool) -> int:
    if not is_num or not (25 <= req <= 100):
        return 1
    if req > cur or not cur_valid:
        return 2 if not armed else (3 if not idle else 0)
    return 0


def ref_check(amps: int) -> int:
    return (amps * 1000003 + 12345) & 0xFFFFFFFF


def ref_defect(amps: int, check_v: int) -> int:
    if not (25 <= amps <= 100):
        return 1
    return 2 if check_v != ref_check(amps) else 0


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [3] the header mutants (single line, exactly once in ecco_r1_contract.h)
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
HDR_MUTANTS = [
    ("cap: the margin is not subtracted", "const int64_t w = a * (int64_t) kSupplyMinVoltageV - (int64_t) kSupplyMarginW;", "const int64_t w = a * (int64_t) kSupplyMinVoltageV;"),
    ("cap: the margin is 1000 W", "const int64_t w = a * (int64_t) kSupplyMinVoltageV - (int64_t) kSupplyMarginW;", "const int64_t w = a * (int64_t) kSupplyMinVoltageV - (int64_t) 1000;"),
    ("cap: rounded to the nearest kilowatt", "return w < 1000 ? 0 : (int32_t) ((w / 1000) * 1000);", "return w < 1000 ? 0 : (int32_t) (((w + 500) / 1000) * 1000);"),
    ("cap: not rounded to whole kilowatts", "return w < 1000 ? 0 : (int32_t) ((w / 1000) * 1000);", "return w < 1000 ? 0 : (int32_t) w;"),
    ("cap: not saturated at the hard maximum", "const int64_t a = (int64_t) (amps > kSupplyLimitHardMaxA ? kSupplyLimitHardMaxA : amps);", "const int64_t a = (int64_t) amps;"),
    ("range: the lowest accepted setting is excluded", "return amps >= (int32_t) kSupplyLimitMinA && amps <= (int32_t) kSupplyLimitHardMaxA;", "return amps > (int32_t) kSupplyLimitMinA && amps <= (int32_t) kSupplyLimitHardMaxA;"),
    ("range: the highest accepted setting is excluded", "return amps >= (int32_t) kSupplyLimitMinA && amps <= (int32_t) kSupplyLimitHardMaxA;", "return amps >= (int32_t) kSupplyLimitMinA && amps < (int32_t) kSupplyLimitHardMaxA;"),
    ("range: no upper bound", "return amps >= (int32_t) kSupplyLimitMinA && amps <= (int32_t) kSupplyLimitHardMaxA;", "return amps >= (int32_t) kSupplyLimitMinA;"),
    ("range: no lower bound", "return amps >= (int32_t) kSupplyLimitMinA && amps <= (int32_t) kSupplyLimitHardMaxA;", "return amps <= (int32_t) kSupplyLimitHardMaxA;"),
    ("integrity: the offset is dropped", "return (uint32_t) amps * kSupplyLimitCheckMul + kSupplyLimitCheckAdd;", "return (uint32_t) amps * kSupplyLimitCheckMul;"),
    ("integrity: the multiplier is dropped", "return (uint32_t) amps * kSupplyLimitCheckMul + kSupplyLimitCheckAdd;", "return (uint32_t) amps + kSupplyLimitCheckAdd;"),
    ("defect: the integrity value is not compared", "(check != supply_limit_check(amps) ? kSupplyLimitDefectCheck : kSupplyLimitOk)", "kSupplyLimitOk"),
    ("defect: the range is not checked", "return !supply_limit_amps_ok(amps) ? kSupplyLimitDefectRange : (check != supply_limit_check(amps)", "return false ? kSupplyLimitDefectRange : (check != supply_limit_check(amps)"),
    ("defect: the integrity check wins over the range", "return !supply_limit_amps_ok(amps) ? kSupplyLimitDefectRange : (check != supply_limit_check(amps) ? kSupplyLimitDefectCheck : kSupplyLimitOk);",
     "return check != supply_limit_check(amps) ? kSupplyLimitDefectCheck : (!supply_limit_amps_ok(amps) ? kSupplyLimitDefectRange : kSupplyLimitOk);"),
    ("live cap: the valid flag is ignored (INVALID keeps the stored amps)", "return supply_cap_w(valid && supply_limit_amps_ok(amps) ? (uint32_t) amps : kSupplyLimitFactoryA);", "return supply_cap_w(supply_limit_amps_ok(amps) ? (uint32_t) amps : kSupplyLimitFactoryA);"),
    ("live cap: the range is ignored (out-of-range amps are used)", "return supply_cap_w(valid && supply_limit_amps_ok(amps) ? (uint32_t) amps : kSupplyLimitFactoryA);", "return supply_cap_w(valid ? (uint32_t) amps : kSupplyLimitFactoryA);"),
    ("live cap: the fallback is the hard maximum, not the factory 63 A", "return supply_cap_w(valid && supply_limit_amps_ok(amps) ? (uint32_t) amps : kSupplyLimitFactoryA);",
     "return supply_cap_w(valid && supply_limit_amps_ok(amps) ? (uint32_t) amps : kSupplyLimitHardMaxA);"),
    ("bounded cap: no floor", "return cap_w < kImportCeilingFloorW ? kImportCeilingFloorW : (cap_w > kImportCeilingMaxW ? kImportCeilingMaxW : cap_w);", "return cap_w > kImportCeilingMaxW ? kImportCeilingMaxW : cap_w;"),
    ("bounded cap: no ceiling", "return cap_w < kImportCeilingFloorW ? kImportCeilingFloorW : (cap_w > kImportCeilingMaxW ? kImportCeilingMaxW : cap_w);", "return cap_w < kImportCeilingFloorW ? kImportCeilingFloorW : cap_w;"),
    ("effective: zero means the envelope", "return latched_w <= 0 ? kImportCeilingDefaultW :", "return latched_w <= 0 ? kImportCeilingMaxW :"),
    ("effective: not clamped at the envelope", "(latched_w < kImportCeilingMaxW ? latched_w : kImportCeilingMaxW);", "latched_w;"),
    ("in force: the cap is ignored", "return effective_ceiling_w(latched_w) < bounded_cap_w(cap_w) ? effective_ceiling_w(latched_w) : bounded_cap_w(cap_w);", "return effective_ceiling_w(latched_w);"),
    ("in force: the cap wins (the latch is ignored)", "return effective_ceiling_w(latched_w) < bounded_cap_w(cap_w) ? effective_ceiling_w(latched_w) : bounded_cap_w(cap_w);", "return bounded_cap_w(cap_w);"),
    ("in force: the larger of latch and cap", "return effective_ceiling_w(latched_w) < bounded_cap_w(cap_w) ? effective_ceiling_w(latched_w) : bounded_cap_w(cap_w);",
     "return effective_ceiling_w(latched_w) > bounded_cap_w(cap_w) ? effective_ceiling_w(latched_w) : bounded_cap_w(cap_w);"),
    ("in force: the cap is not bounded (a corrupt cap passes)", "return effective_ceiling_w(latched_w) < bounded_cap_w(cap_w) ? effective_ceiling_w(latched_w) : bounded_cap_w(cap_w);",
     "return effective_ceiling_w(latched_w) < cap_w ? effective_ceiling_w(latched_w) : cap_w;"),
    ("fact: nothing open below the default cap gives 0", "(bounded_cap_w(cap_w) < kImportCeilingDefaultW ? bounded_cap_w(cap_w) : 0)", "0"),
    ("fact: nothing open always gives the cap", "(bounded_cap_w(cap_w) < kImportCeilingDefaultW ? bounded_cap_w(cap_w) : 0)", "bounded_cap_w(cap_w)"),
    ("fact: a lease open gives the raw latch", "return lease_open ? ceiling_in_force_w(latched_w, cap_w) :", "return lease_open ? latched_w :"),
    ("fact: a lease open ignores the cap", "return lease_open ? ceiling_in_force_w(latched_w, cap_w) :", "return lease_open ? effective_ceiling_w(latched_w) :"),
    ("decide: the range is not checked", "return (!is_number || !supply_limit_amps_ok(req)) ? kSupplyRefuseRange", "return (false) ? kSupplyRefuseRange"),
    ("decide: a NaN request is a number", "return (!is_number || !supply_limit_amps_ok(req)) ? kSupplyRefuseRange", "return (!supply_limit_amps_ok(req)) ? kSupplyRefuseRange"),
    ("decide: a raise needs no arm", "(req > cur || !cur_valid) ? (!armed ? kSupplyRefuseNotArmed : (!idle ? kSupplyRefuseBusy : kSupplyRefuseNone))", "(req > cur || !cur_valid) ? (!idle ? kSupplyRefuseBusy : kSupplyRefuseNone)"),
    ("decide: a raise needs no idle system", "(req > cur || !cur_valid) ? (!armed ? kSupplyRefuseNotArmed : (!idle ? kSupplyRefuseBusy : kSupplyRefuseNone))", "(req > cur || !cur_valid) ? (!armed ? kSupplyRefuseNotArmed : kSupplyRefuseNone)"),
    ("decide: leaving INVALID is free", "(req > cur || !cur_valid) ? (!armed", "(req > cur) ? (!armed"),
    ("decide: a reduction needs the arm", "(req > cur || !cur_valid) ? (!armed", "(req != cur || !cur_valid) ? (!armed"),
    ("decide: the same value needs the arm", "(req > cur || !cur_valid) ? (!armed", "(req >= cur || !cur_valid) ? (!armed"),
    ("decide: busy is reported before not armed", "(!armed ? kSupplyRefuseNotArmed : (!idle ? kSupplyRefuseBusy : kSupplyRefuseNone))", "(!idle ? kSupplyRefuseBusy : (!armed ? kSupplyRefuseNotArmed : kSupplyRefuseNone))"),
    ("constants: the hard maximum 100 -> 101 A", "constexpr uint32_t kSupplyLimitHardMaxA = 100;", "constexpr uint32_t kSupplyLimitHardMaxA = 101;"),
    ("constants: the lowest setting 25 -> 24 A", "constexpr uint32_t kSupplyLimitMinA = 25;", "constexpr uint32_t kSupplyLimitMinA = 24;"),
    ("constants: the factory value 63 -> 64 A", "constexpr uint32_t kSupplyLimitFactoryA = 63;", "constexpr uint32_t kSupplyLimitFactoryA = 64;"),
    ("constants: the voltage 216 -> 217 V", "constexpr int32_t kSupplyMinVoltageV = 216;", "constexpr int32_t kSupplyMinVoltageV = 217;"),
    ("constants: the margin 2000 -> 1999 W", "constexpr int32_t kSupplyMarginW = 2000;", "constexpr int32_t kSupplyMarginW = 1999;"),
    ("constants: the integrity multiplier", "constexpr uint32_t kSupplyLimitCheckMul = 1000003;", "constexpr uint32_t kSupplyLimitCheckMul = 1000033;"),
    ("constants: the default ceiling 11000 -> 12000 W", "constexpr int32_t kImportCeilingDefaultW = 11000;", "constexpr int32_t kImportCeilingDefaultW = 12000;"),
    ("constants: the envelope 19000 -> 18000 W", "constexpr int32_t kImportCeilingMaxW = 19000;", "constexpr int32_t kImportCeilingMaxW = 18000;"),
    ("constants: the plan floor 3000 -> 2000 W", "constexpr int32_t kImportCeilingFloorW = 3000;", "constexpr int32_t kImportCeilingFloorW = 2000;"),
]


def probes() -> list[tuple[str, int]]:
    """Commands with the expected answer of the independent reference: every probe the unmutated header must pass; a mutant is killed by the first that differs."""
    out: list[tuple[str, int]] = []
    for a in list(range(0, 131)) + [200, 1000, 4294967295]:
        out.append((f"CAP {a}", ref_cap(a)))
    for a in (-1, 0, 24, 25, 26, 62, 63, 64, 99, 100, 101, 2147483647, -2147483647):
        out.append((f"AMPSOK {a}", 1 if 25 <= a <= 100 else 0))
        out.append((f"CHECK {a}", ref_check(a & 0xFFFFFFFF)))
    for a in (24, 25, 63, 64, 100, 101, 0, -1):
        for c in (ref_check(a & 0xFFFFFFFF), ref_check(a & 0xFFFFFFFF) + 1, 0, 63012534, ref_check(63)):
            out.append((f"DEFECT {a} {c & 0xFFFFFFFF}", ref_defect(a, c & 0xFFFFFFFF)))
    for v in (0, 1):
        for a in (0, 24, 25, 40, 59, 63, 64, 65, 80, 99, 100, 101, -5):
            out.append((f"LIVE {v} {a}", ref_live(bool(v), a)))
    for c in (-2147483647, -1, 0, 2999, 3000, 3001, 10999, 11000, 11001, 18999, 19000, 19001, 100000, 2147483647):
        out.append((f"BCAP {c}", ref_bounded(c)))
    for l in (-5, -1, 0, 1, 2999, 3000, 8000, 10999, 11000, 11001, 15000, 18999, 19000, 19001, 25000, 99999, 2147483647):
        out.append((f"EFF {l}", ref_eff(l)))
        for c in (-1, 0, 2999, 3000, 5000, 6000, 10999, 11000, 11001, 12000, 15000, 19000, 19001, 100000):
            out.append((f"INFORCE {l} {c}", ref_inforce(l, c)))
            for o in (0, 1):
                out.append((f"FACT {o} {l} {c}", ref_fact(bool(o), l, c)))
    for is_num in (0, 1):
        for req in (-1, 24, 25, 62, 63, 64, 100, 101):
            for cur in (25, 63, 100):
                for cv in (0, 1):
                    for armed in (0, 1):
                        for idle in (0, 1):
                            out.append((f"DECIDE {is_num} {req} {cur} {cv} {armed} {idle}", ref_decide(bool(is_num), req, cur, bool(cv), bool(armed), bool(idle))))
    return out


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# [4] extraction of the real firmware text
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def substitute(code: str) -> str:
    return re.sub(r"\$\{(\w+)\}", lambda m: SUBS[m.group(1)], code)


def extract_pieces(text: str) -> dict[str, str]:
    """The lambda text of every piece the harness runs, copied verbatim (dedented, substitutions applied). Raises when an anchor is missing or ambiguous (a stale test, never a silent skip)."""
    pieces: dict[str, str] = {}

    def once(hay: str, needle: str, what: str) -> int:
        if hay.count(needle) != 1:
            raise SystemExit(f"FAIL: the anchor for {what} occurs {hay.count(needle)} times (expected once): {needle[:80]!r}")
        return hay.index(needle)

    i = once(text, "    id: supply_limit_number\n", "the Supply Limit number")
    a = text.index("    set_action:\n      - lambda: |-\n", i) + len("    set_action:\n      - lambda: |-\n")
    b = text.index("\n  - platform: template", a)
    pieces["SET_ACTION"] = substitute(textwrap.dedent(text[a:b].rstrip("\n")))
    i = once(text, "  - id: r1_boot\n", "the r1_boot script")
    a = text.index("          {\n            static_assert(${ecco_supply_limit_default_check}u", i)
    b = text.index("          ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();", a)
    pieces["BOOT_VALIDATOR"] = substitute(textwrap.dedent(text[a:b].rstrip("\n")))
    lines = text.split("\n")

    def line_with(prefix: str, what: str) -> str:
        hits = [ln for ln in lines if ln.strip().startswith(prefix)]
        if len(hits) != 1:
            raise SystemExit(f"FAIL: {what}: {len(hits)} lines start with {prefix!r} (expected one)")
        return hits[0].strip()

    pieces["PLAN_CAP"] = line_with("p.supply_cap_w = ", "the plan ingest cap line")
    pieces["START_LATCH"] = line_with("id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::ceiling_in_force_w((int32_t) ecco_gentle::import_ceiling_latch(", "the START latch")
    k = [n for n, ln in enumerate(lines) if ln.strip().startswith("const uint32_t restored = ecco_r1::lease_restore_ceiling(")]
    if len(k) != 1:
        raise SystemExit("FAIL: the boot restore block is not found exactly once")
    pieces["BOOT_RESTORE"] = "\n".join(ln.strip() for ln in lines[k[0]:k[0] + 3])
    pieces["BOOT_FACTS"] = line_with("f.ceiling_latched_w = ecco_r1::ceiling_fact_w(id(gentle_snapshot_valid)", "the boot facts line")
    pieces["TICK_FACTS"] = line_with("f.ceiling_latched_w = ecco_r1::ceiling_fact_w(gentle_open,", "the 1 s facts line")
    pieces["CLAMP"] = line_with("if ((int32_t) id(gentle_import_ceiling_w) > ecco_r1::bounded_cap_w(", "the 1 s standing clamp")
    pieces["SIDECAR"] = line_with("in.cap_w = ", "the sidecar cap line")
    return pieces


def render(pieces: dict[str, str]) -> str:
    tpl = (HERE / "supply_limit_glue_harness.tpl").read_text(encoding="utf-8")
    for k, v in pieces.items():
        marker = f"@@{k}@@"
        if tpl.count(marker) != 1:
            raise SystemExit(f"FAIL: the marker {marker} is not in the harness template exactly once")
        tpl = tpl.replace(marker, v)
    if "@@" in tpl:
        raise SystemExit("FAIL: an unfilled marker remains in the harness template")
    return tpl


# the 8 pieces of the glue and the mutants of each (name, piece, old, new): each `old` must occur exactly once in its piece
GLUE_MUTANTS = [
    # ---- set_action ----
    ("set_action: a raise without the arm", "SET_ACTION", "const bool armed = id(supply_limit_arm).state && (uint32_t) (millis() - id(supply_limit_arm_ms)) <= 60000UL;", "const bool armed = true;"),
    ("set_action: the arm never expires", "SET_ACTION", " && (uint32_t) (millis() - id(supply_limit_arm_ms)) <= 60000UL;", ";"),
    ("set_action: the arm window is 120 s", "SET_ACTION", "<= 60000UL;", "<= 120000UL;"),
    ("set_action: the switch is not read (an arm turned on once, 60 s ago, still counts)", "SET_ACTION", "id(supply_limit_arm).state && (uint32_t)", "true && (uint32_t)"),
    ("set_action: no idle check for a raise", "SET_ACTION", "const uint8_t why = ecco_r1::supply_limit_decide(is_num, req, cur, was_valid, armed, idle);", "const uint8_t why = ecco_r1::supply_limit_decide(is_num, req, cur, was_valid, armed, true);"),
    ("set_action: a Gentle lease does not block a raise", "SET_ACTION", "const bool idle = !id(gentle_active_persisted) && !id(gentle_snapshot_valid) &&", "const bool idle = !id(gentle_snapshot_valid) &&"),
    ("set_action: an open Gentle snapshot does not block a raise", "SET_ACTION", "&& !id(gentle_snapshot_valid) &&", "&&"),
    ("set_action: a Free Power lease does not block a raise", "SET_ACTION", "!id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&", "!id(free_power_snapshot_valid) &&"),
    ("set_action: a Dump lease does not block a raise", "SET_ACTION", "!id(dump_active_persisted) && !id(dump_snapshot_valid) &&", "!id(dump_snapshot_valid) &&"),
    ("set_action: the register 244 snapshot does not block a raise", "SET_ACTION", "!id(reg244_snapshot_valid) && ", ""),
    ("set_action: an owed stop record does not block a raise", "SET_ACTION", "id(gentle_stop_rec_state) == ecco_gentle::STR_NONE && ", ""),
    ("set_action: an open R1 obligation does not block a raise", "SET_ACTION", "!ecco_r1::r1_facts().obligation_open && ", ""),
    ("set_action: the recovery latch does not block a raise", "SET_ACTION", "!ecco_r1::urm_latch(srt.urm) && ", ""),
    ("set_action: an owed planned stop does not block a raise", "SET_ACTION", " && srt.planned.state != ecco_r1::PSS_OWED;", ";"),
    ("set_action: the decision is replaced by a range check only", "SET_ACTION", "const uint8_t why = ecco_r1::supply_limit_decide(is_num, req, cur, was_valid, armed, idle);",
     "const uint8_t why = (is_num && ecco_r1::supply_limit_amps_ok(req)) ? ecco_r1::kSupplyRefuseNone : ecco_r1::kSupplyRefuseRange;"),
    ("set_action: leaving INVALID is judged as a valid setting (no arm needed)", "SET_ACTION", "const bool was_valid = id(supply_limit_valid);", "const bool was_valid = true;"),
    ("set_action: NaN is a number", "SET_ACTION", "const bool is_num = !std::isnan(x) && std::fabs(x) < 100000.0f;", "const bool is_num = true;"),
    ("set_action: a huge value is a number", "SET_ACTION", "const bool is_num = !std::isnan(x) && std::fabs(x) < 100000.0f;", "const bool is_num = !std::isnan(x);"),
    ("set_action: the integrity value is not stored", "SET_ACTION", "id(supply_limit_check) = ecco_r1::supply_limit_check(req);\n", ""),
    ("set_action: the integrity value is stored for the old setting", "SET_ACTION", "id(supply_limit_check) = ecco_r1::supply_limit_check(req);", "id(supply_limit_check) = ecco_r1::supply_limit_check(cur);"),
    ("set_action: the integrity value is not queued for the flash", "SET_ACTION", "supply_limit_check->update();\n", ""),
    ("set_action: the setting is not queued for the flash", "SET_ACTION", "supply_limit_a->update();\n", ""),
    ("set_action: the integrity value is queued FIRST (the value follows it)", "SET_ACTION", "supply_limit_a->update();\nsupply_limit_check->update();", "supply_limit_check->update();\nsupply_limit_a->update();"),
    ("set_action: the flash sync is not checked", "SET_ACTION", "const bool saved = global_preferences->sync();", "global_preferences->sync();\n          const bool saved = true;"),
    ("set_action: the flash sync is not called", "SET_ACTION", "const bool saved = global_preferences->sync();", "const bool saved = true;"),
    ("set_action: a failed sync keeps the setting VALID", "SET_ACTION", "id(supply_limit_valid) = saved;", "id(supply_limit_valid) = true;"),
    ("set_action: a failed sync keeps the requested cap", "SET_ACTION", "id(supply_cap_w) = ecco_r1::live_cap_w(saved, req);", "id(supply_cap_w) = ecco_r1::live_cap_w(true, req);"),
    ("set_action: the cap is not updated", "SET_ACTION", "id(supply_cap_w) = ecco_r1::live_cap_w(saved, req);", ""),
    ("set_action: the cap follows the old setting", "SET_ACTION", "id(supply_cap_w) = ecco_r1::live_cap_w(saved, req);", "id(supply_cap_w) = ecco_r1::live_cap_w(saved, cur);"),
    ("set_action: the arm stays on after a raise (more than one change per arm)", "SET_ACTION", "if (req > cur || !was_valid) id(supply_limit_arm).turn_off();", ""),
    ("set_action: a reduction does not lower the open Gentle latch", "SET_ACTION",
     "if ((int32_t) id(gentle_import_ceiling_w) > id(supply_cap_w)) id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));\n", ""),
    ("set_action: a reduction lowers the latch to the default, not to the cap", "SET_ACTION",
     "id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));", "id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::kImportCeilingDefaultW;"),
    ("set_action: a raise lifts the Gentle latch to the new cap", "SET_ACTION", "if ((int32_t) id(gentle_import_ceiling_w) > id(supply_cap_w)) id(gentle_import_ceiling_w)", "if ((int32_t) id(gentle_import_ceiling_w) != id(supply_cap_w)) id(gentle_import_ceiling_w)"),
    ("set_action: the status says VALID after a failed flush", "SET_ACTION", "if (!saved) {", "if (false) {"),
    # ---- the validator ----
    ("boot: the setting is always VALID", "BOOT_VALIDATOR", "id(supply_limit_valid) = (defect == ecco_r1::kSupplyLimitOk);", "id(supply_limit_valid) = true;"),
    ("boot: an INVALID setting does not fall back to the factory 63 A (the stored amps are used)", "BOOT_VALIDATOR", "id(supply_cap_w) = ecco_r1::live_cap_w(id(supply_limit_valid), amps);", "id(supply_cap_w) = ecco_r1::supply_cap_w((uint32_t) amps);"),
    ("boot: the cap is the stored amps whatever the validity", "BOOT_VALIDATOR", "id(supply_cap_w) = ecco_r1::live_cap_w(id(supply_limit_valid), amps);", "id(supply_cap_w) = ecco_r1::live_cap_w(true, amps);"),
    ("boot: the integrity value is not compared (it is recomputed from the amps)", "BOOT_VALIDATOR", "ecco_r1::supply_limit_defect(amps, id(supply_limit_check))", "ecco_r1::supply_limit_defect(amps, ecco_r1::supply_limit_check(amps))"),
    ("boot: the stored amps are not range checked", "BOOT_VALIDATOR", "ecco_r1::supply_limit_defect(amps, id(supply_limit_check))", "ecco_r1::supply_limit_defect(63, id(supply_limit_check))"),
    ("boot: the status is not published", "BOOT_VALIDATOR", "id(supply_limit_status).publish_state(msg);", ""),
    ("boot: the Gentle latch is not bounded by the cap", "BOOT_VALIDATOR",
     "if ((int32_t) id(gentle_import_ceiling_w) > id(supply_cap_w)) id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));", ""),
    ("boot: the status always says VALID", "BOOT_VALIDATOR", "if (defect == ecco_r1::kSupplyLimitOk) {", "if (true) {"),
    # ---- plan ingest, START latch, restore, facts, clamp, sidecar ----
    ("plan: the live cap is not handed to plan_check (the factory default 11000 W stays)", "PLAN_CAP", "p.supply_cap_w = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));", ""),
    ("plan: the envelope is handed instead of the live cap", "PLAN_CAP", "ecco_r1::bounded_cap_w(id(supply_cap_w))", "ecco_r1::kImportCeilingMaxW"),
    ("plan: the cap is not bounded (a corrupt RAM value passes)", "PLAN_CAP", "(uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w))", "(uint32_t) id(supply_cap_w)"),
    ("START: the live cap is missing from the latch (a missing min)", "START_LATCH", "ecco_r1::ceiling_in_force_w((int32_t) ecco_gentle::import_ceiling_latch(id(gentle_plan_import_w)), id(supply_cap_w));",
     "ecco_gentle::import_ceiling_latch(id(gentle_plan_import_w));"),
    ("START: the envelope is the bound, not the live cap", "START_LATCH", "id(gentle_plan_import_w)), id(supply_cap_w));", "id(gentle_plan_import_w)), ecco_r1::kImportCeilingMaxW);"),
    ("START: the default 11000 W follows the cap (a plan without a ceiling latches the cap)", "START_LATCH", "ecco_r1::ceiling_in_force_w((int32_t) ecco_gentle::import_ceiling_latch(id(gentle_plan_import_w)), id(supply_cap_w))",
     "ecco_r1::bounded_cap_w(id(supply_cap_w))"),
    ("boot restore: the live cap is not passed (the restore keeps the factory default)", "BOOT_RESTORE", "id(gentle_orig_a), (uint32_t) id(supply_cap_w));", "id(gentle_orig_a));"),
    ("boot restore: the final bound is missing (the lease engine's default 11000 W stays above a lower cap)", "BOOT_RESTORE",
     "id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::ceiling_in_force_w((int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));", ""),
    ("boot facts: the raw latch is the fact", "BOOT_FACTS", "ecco_r1::ceiling_fact_w(id(gentle_snapshot_valid) || id(gentle_active_persisted) || r1_stop_owed, (int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));",
     "(id(gentle_snapshot_valid) || id(gentle_active_persisted) || r1_stop_owed) ? (int32_t) id(gentle_import_ceiling_w) : 0;"),
    ("boot facts: the live cap is the envelope", "BOOT_FACTS", "(int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));", "(int32_t) id(gentle_import_ceiling_w), ecco_r1::kImportCeilingMaxW);"),
    ("tick facts: the raw latch is the fact", "TICK_FACTS", "ecco_r1::ceiling_fact_w(gentle_open, (int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));", "gentle_open ? (int32_t) id(gentle_import_ceiling_w) : 0;"),
    ("tick facts: the live cap is the envelope", "TICK_FACTS", "(int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));", "(int32_t) id(gentle_import_ceiling_w), ecco_r1::kImportCeilingMaxW);"),
    ("tick facts: a lease is always taken as open", "TICK_FACTS", "ecco_r1::ceiling_fact_w(gentle_open,", "ecco_r1::ceiling_fact_w(true,"),
    ("clamp: the standing clamp is missing", "CLAMP", "if ((int32_t) id(gentle_import_ceiling_w) > ecco_r1::bounded_cap_w(id(supply_cap_w))) id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));", ""),
    ("clamp: the clamp never lowers (the comparison is reversed)", "CLAMP", "if ((int32_t) id(gentle_import_ceiling_w) > ecco_r1::bounded_cap_w(", "if ((int32_t) id(gentle_import_ceiling_w) < ecco_r1::bounded_cap_w("),
    ("clamp: the clamp is to the default, not the cap", "CLAMP", "id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));", "id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::kImportCeilingDefaultW;"),
    ("sidecar: the live cap is not given (the default 11000 W stays)", "SIDECAR", "in.cap_w = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));", ""),
    ("sidecar: the envelope is given instead of the live cap", "SIDECAR", "ecco_r1::bounded_cap_w(id(supply_cap_w))", "ecco_r1::kImportCeilingMaxW"),
]


class Glue:
    def __init__(self, exe: Path) -> None:
        self.p = H.Interactive(exe)
        self.ask("RESET")

    def ask(self, line: str) -> str:
        return self.p.ask(line)

    def state(self) -> dict:
        s = self.ask("STATE")
        head, _, status = s.partition(" status=")
        d = dict(kv.split("=", 1) for kv in head.split())
        d["status"] = status
        for k in ("a", "check", "valid", "cap", "arm", "latch", "flash_a", "flash_check"):
            d[k] = int(d[k])
        d["number"] = float(d["number"])
        return d  # d["order"]: the sequence of the last flush ("ac" = the setting, then the integrity value LAST)

    def boot(self) -> dict:
        self.ask("BOOT")
        return self.state()

    def reboot(self) -> dict:
        self.ask("REBOOT")
        return self.state()

    def close(self) -> None:
        self.p.close()


def busy_names(set_action: str) -> list[str]:
    """Every state the extracted idle expression reads, from the extracted text itself."""
    names = re.findall(r"!id\((\w+)\)", set_action[set_action.index("const bool idle"):set_action.index("const bool armed")])
    return names + ["gentle_marker_state", "gentle_stop_rec_state", "obligation_open", "urm_latch", "planned_owed"]


def scenarios(g: Glue, names: list[str]) -> list[tuple[str, bool, str]]:
    """Every behavioural check of the glue as (name, ok, detail); used for the real text and for each mutant (a mutant is killed by the first failing one)."""
    res: list[tuple[str, bool, str]] = []

    def ck(name: str, cond: bool, detail: str = "") -> None:
        res.append((name, bool(cond), detail))

    def fresh(a: int | None = None, valid_check: bool = True) -> dict:
        g.ask("RESET")
        if a is not None:
            g.ask(f"FLASH {a} {ref_check(a) if valid_check else (ref_check(a) + 7) & 0xFFFFFFFF}")
            return g.reboot()
        return g.boot()

    # ---- the validator ----
    s = fresh()
    ck("boot at the factory value: VALID, 63 A, cap 11000 W, operating ceiling 11000 W, published", s["valid"] == 1 and s["a"] == 63 and s["cap"] == 11000 and s["status"] == "VALID - supply limit 63 A, import cap 11000 W, operating ceiling 11000 W", str(s))
    s = fresh(100)
    ck("boot with a stored 100 A and a matching integrity value: VALID, cap 19000 W, the operating ceiling stays 11000 W (Option Y)", s["valid"] == 1 and s["cap"] == 19000 and s["status"] == "VALID - supply limit 100 A, import cap 19000 W, operating ceiling 11000 W", str(s))
    for a in (25, 40, 63, 64, 80, 99):
        s = fresh(a)
        ck(f"boot with a stored {a} A (matching): VALID, cap {ref_cap(a)} W", s["valid"] == 1 and s["cap"] == ref_cap(a) and s["a"] == a, str(s))
    s = fresh(100, valid_check=False)
    ck("boot with a stored 100 A whose integrity value does not match (an incomplete or corrupt save): INVALID and the FACTORY 63 A cap of 11000 W, never 19000 W", s["valid"] == 0 and s["cap"] == 11000 and s["status"].startswith("INVALID - integrity check failed")
       and "the factory 63 A applies (import cap 11000 W, operating ceiling 11000 W)" in s["status"], str(s))
    s = fresh(40, valid_check=False)
    ck("boot with a stored 40 A that fails the integrity check: INVALID, the factory cap 11000 W (not the 6000 W of 40 A, not a silent old value)", s["valid"] == 0 and s["cap"] == 11000, str(s))
    for a in (24, 101, 0, -1, 200, 2147483647):
        g.ask("RESET")
        g.ask(f"FLASH {a} {ref_check(a & 0xFFFFFFFF)}")
        s = g.reboot()
        ck(f"boot with a stored {a} A (out of range, matching integrity value): INVALID (range), the factory cap 11000 W", s["valid"] == 0 and s["cap"] == 11000 and "stored supply limit out of range" in s["status"], str(s))
    g.ask("RESET")
    g.ask("FLASH 0 0")
    s = g.reboot()
    ck("boot with an erased flash image (0 and 0): INVALID, the factory cap 11000 W", s["valid"] == 0 and s["cap"] == 11000, str(s))
    g.ask("RESET")
    g.ask("FLASH 40 %d" % ref_check(40))
    g.ask("GENT 11000")
    s = g.reboot()
    ck("boot at a stored 40 A (cap 6000 W): the boot default of the Gentle latch (11000 W) is lowered to the cap at once", s["cap"] == 6000 and s["latch"] == 6000 and "operating ceiling 6000 W" in s["status"], str(s))

    # ---- set_action: refusals ----
    s = fresh()
    g.ask("SET 64")
    s = g.state()
    ck("a raise without the arm is refused: nothing changes, nothing is written, and the status says to arm first", s["a"] == 63 and s["cap"] == 11000 and s["flash_a"] == 63 and "REFUSED - supply limit 64 A: arm Supply Limit Write Enable first; kept 63 A" in s["status"] and s["number"] == 63.0, str(s))
    g.ask("ARM 61000")
    g.ask("SET 64")
    s = g.state()
    ck("an arm that is 61 s old does not authorise a raise (the window is 60 s)", s["a"] == 63 and "arm Supply Limit Write Enable first" in s["status"], str(s))
    g.ask("ARM 60000")
    g.ask("SET 64")
    s = g.state()
    ck("an arm that is exactly 60 s old still authorises one raise (inclusive)", s["a"] == 64 and s["valid"] == 1 and s["cap"] == 11000, str(s))
    for x, why in (("nan", "NaN"), ("inf", "infinity"), ("-inf", "minus infinity"), ("24", "24"), ("24.4", "24.4"), ("101", "101"), ("100.6", "100.6"), ("0", "0"), ("-5", "-5"), ("1000000000", "1e9"), ("99999.9", "99999.9"), ("100000", "100000")):
        s = fresh()
        g.ask("ARM 1000")
        g.ask(f"SET {x}")
        s = g.state()
        not_number = x in ("nan", "inf", "-inf", "1000000000", "100000")
        ck(f"a request of {why} is refused for its range (even armed and idle): nothing changes, the arm is kept" + (", and it is read as NOT A NUMBER (the status names it as -1, no conversion of NaN or of a huge value is attempted)" if not_number else ""),
           s["a"] == 63 and s["flash_a"] == 63 and s["arm"] == 1 and "outside the allowed range" in s["status"] and ("supply limit -1 A:" in s["status"] if not_number else "supply limit -1 A:" not in s["status"]), str(s))
    s = fresh()
    g.ask("ARM 1000")
    g.ask("SET 63.4")
    s = g.state()
    ck("63.4 rounds to 63 (the same value: accepted, no raise, the arm is not consumed)", s["a"] == 63 and s["status"].startswith("VALID - supply limit 63 A (was 63 A)") and s["arm"] == 1, str(s))
    g.ask("SET 70.5")
    s = g.state()
    ck("70.5 rounds to 71 (a raise, armed and idle: accepted, cap 13000 W) and consumes the arm", s["a"] == 71 and s["cap"] == ref_cap(71) == 13000 and s["arm"] == 0, str(s))
    # ---- a raise needs nothing open: each state, one by one ----
    for name in names:
        fresh()
        g.ask("ARM 1000")
        r = g.ask(f"BUSY {name} 1")
        g.ask("SET 80")
        s = g.state()
        ck(f"a raise is refused while '{name}' is open: nothing changes, the arm is kept, and the status names the open state", r == "ok" and s["a"] == 63 and s["flash_a"] == 63 and s["arm"] == 1 and s["cap"] == 11000
           and "a raise is only accepted while no lease, snapshot or owed stop is open" in s["status"], f"{r} {s}")
        g.ask(f"BUSY {name} 0")
        g.ask("SET 80")
        s = g.state()
        ck(f"... and the same raise is accepted once '{name}' is closed (armed, idle)", s["a"] == 80 and s["valid"] == 1 and s["cap"] == 15000 and s["arm"] == 0, str(s))
    # ---- a raise: accepted, persisted, survives a reboot, the arm is consumed ----
    s = fresh()
    g.ask("ARM 1000")
    g.ask("SET 100")
    s = g.state()
    ck("an armed raise to 100 A on an idle system: VALID, cap 19000 W, the status says so, the arm is consumed, the flash holds the amps and the integrity value of 100",
       s["a"] == 100 and s["valid"] == 1 and s["cap"] == 19000 and s["arm"] == 0 and s["flash_a"] == 100 and s["flash_check"] == ref_check(100) and s["number"] == 100.0
       and s["status"] == "VALID - supply limit 100 A (was 63 A), import cap 19000 W, operating ceiling 11000 W", str(s))
    ck("the flush wrote the setting first and the integrity value LAST (a cut anywhere in between leaves a value that disagrees with its integrity value: INVALID, never a silent old or new value)", s["order"] == "ac", str(s))
    g.ask("SET 90")
    s = g.state()
    ck("the arm was consumed: a second change within the window is a reduction (free) and a second RAISE would need a new arm", s["a"] == 90, str(s))
    g.ask("SET 95")
    s = g.state()
    ck("a raise from 90 to 95 without a new arm is refused", s["a"] == 90 and "arm Supply Limit Write Enable first" in s["status"], str(s))
    s = g.reboot()
    ck("a reboot after the change: the setting and its integrity value come back VALID at 90 A (cap 17000 W), the arm is off", s["a"] == 90 and s["valid"] == 1 and s["cap"] == 17000 and s["arm"] == 0, str(s))
    g.ask("SET 100")
    s = g.state()
    ck("after a reboot the arm is OFF: a raise is refused until the owner arms again", s["a"] == 90 and s["valid"] == 1, str(s))
    # ---- the Gentle latch: a reduction lowers it at once, nothing here raises it ----
    s = fresh(100)
    g.ask("GENT 15000")
    g.ask("SET 63")
    s = g.state()
    ck("a reduction 100 -> 63 A (no arm, a lease open) is accepted and lowers the open Gentle latch 15000 -> 11000 W at once", s["a"] == 63 and s["cap"] == 11000 and s["latch"] == 11000 and s["valid"] == 1, str(s))
    s = fresh(100)
    g.ask("GENT 15000")
    g.ask("BUSY gentle_snapshot_valid 1")
    g.ask("BUSY obligation_open 1")
    g.ask("SET 40")
    s = g.state()
    ck("a reduction is accepted even while a Gentle lease is open and a recovery obligation is open; the latch goes to the new cap 6000 W", s["a"] == 40 and s["cap"] == 6000 and s["latch"] == 6000 and s["flash_a"] == 40, str(s))
    s = fresh(100)
    g.ask("GENT 5000")
    g.ask("SET 70")
    s = g.state()
    ck("a reduction leaves a latch that is already below the new cap alone (5000 W stays 5000 W at 13000 W)", s["cap"] == 13000 and s["latch"] == 5000, str(s))
    s = fresh()
    g.ask("GENT 11000")
    g.ask("ARM 1000")
    g.ask("SET 100")
    s = g.state()
    ck("a raise never lifts the Gentle latch (11000 W stays 11000 W at the new cap 19000 W)", s["cap"] == 19000 and s["latch"] == 11000, str(s))
    # ---- the checked flash sync ----
    s = fresh()
    g.ask("ARM 1000")
    g.ask("SYNCFAIL 1")
    g.ask("SET 100")
    s = g.state()
    ck("a flash sync that FAILS leaves the setting INVALID now: the factory cap 11000 W (never 19000 W), the status says it could not be saved, the arm is consumed, the flash is unchanged",
       s["valid"] == 0 and s["cap"] == 11000 and s["flash_a"] == 63 and s["flash_check"] == ref_check(63) and "INVALID - supply limit 100 A could NOT be saved to flash" in s["status"] and "the factory 63 A applies" in s["status"], str(s))
    s = g.reboot()
    ck("... and after a reboot the previous flash value is read back VALID (63 A): never a half-saved 100 A", s["a"] == 63 and s["valid"] == 1 and s["cap"] == 11000, str(s))
    for cut in (0, 1):
        s = fresh()
        g.ask("ARM 1000")
        g.ask(f"CUT {cut}")
        g.ask("SET 100")
        s = g.reboot()
        want_valid = 1 if cut == 0 else 0
        ck(f"a power cut after {cut} queued item(s) of the flush: the next boot is {'VALID at the old 63 A (nothing was written)' if cut == 0 else 'INVALID (the setting reached the flash without its integrity value)'}; the cap is never 19000 W",
           s["valid"] == want_valid and s["cap"] == 11000 and (s["a"] == 63 if cut == 0 else True), str(s))
    s = fresh()
    g.ask("ARM 1000")
    g.ask("SET 100")
    s = g.reboot()
    ck("an uninterrupted raise to 100 A and a reboot: VALID at 100 A, cap 19000 W (the integrity value reached the flash with the setting)", s["a"] == 100 and s["valid"] == 1 and s["cap"] == 19000 and s["flash_check"] == ref_check(100), str(s))
    # ---- leaving INVALID needs the arm and an idle system ----
    s = fresh(100, valid_check=False)
    g.ask("SET 63")
    s = g.state()
    ck("an INVALID setting: even re-entering the factory 63 A needs the arm", s["valid"] == 0 and "arm Supply Limit Write Enable first" in s["status"] and s["cap"] == 11000, str(s))
    g.ask("ARM 1000")
    g.ask("BUSY dump_snapshot_valid 1")
    g.ask("SET 63")
    s = g.state()
    ck("... and an idle system", s["valid"] == 0 and "a raise is only accepted" in s["status"], str(s))
    g.ask("BUSY dump_snapshot_valid 0")
    g.ask("SET 63")
    s = g.state()
    ck("... then it is accepted: VALID again at 63 A, the integrity value written, the arm consumed", s["valid"] == 1 and s["a"] == 63 and s["cap"] == 11000 and s["arm"] == 0 and s["flash_check"] == ref_check(63), str(s))
    s = fresh(100, valid_check=False)
    g.ask("ARM 1000")
    g.ask("SET 80")
    s = g.state()
    ck("an INVALID setting set again to a LOWER value than the stored one is still a re-set (needs and uses the arm): VALID 80 A", s["valid"] == 1 and s["a"] == 80 and s["arm"] == 0 and s["cap"] == 15000, str(s))

    # ---- plan ingest ----
    def plan(a: int | None, w: int) -> int:
        fresh(a)
        return int(g.ask(f"PLAN {w}"))

    R_OK, R_BAD = 1, 64
    for a, cases in ((None, ((0, R_OK), (3000, R_OK), (11000, R_OK), (11001, R_BAD), (15000, R_BAD), (19000, R_BAD), (2999, R_BAD))),
                     (100, ((0, R_OK), (11000, R_OK), (11001, R_OK), (15000, R_OK), (19000, R_OK), (19001, R_BAD), (65535, R_BAD), (2999, R_BAD))),
                     (65, ((12000, R_OK), (12001, R_BAD))), (40, ((6000, R_OK), (6001, R_BAD), (3000, R_OK))), (25, ((3000, R_OK), (3001, R_BAD)))):
        for w, want in cases:
            got = plan(a, w)
            ck(f"plan ingest at {'the factory 63 A' if a is None else str(a) + ' A'} (cap {ref_cap(63 if a is None else a)} W): a plan ceiling of {w} W is {'accepted' if want == R_OK else 'REFUSED, never clamped (R_PLAN_BAD_IMPORT)'}", got == want, str(got))
    got = plan(100, 15000)
    g.ask("FLASH 100 1")
    g.reboot()
    got2 = int(g.ask("PLAN 15000"))
    ck("plan ingest with an INVALID 100 A (integrity mismatch): the factory cap, a plan ceiling of 15000 W is refused", got == R_OK and got2 == R_BAD, str((got, got2)))
    # a corrupted RAM cap (negative, zero, huge): every call site brings it into 3000 W .. the envelope; nothing can disable the bound or exceed the envelope
    for cap, w, want in ((-1, 15000, R_BAD), (-1, 3000, R_OK), (0, 15000, R_BAD), (0, 3000, R_OK), (0, 3001, R_BAD), (2999, 3000, R_OK), (100000, 19000, R_OK), (100000, 19001, R_BAD), (-2147483647, 11000, R_BAD)):
        fresh()
        g.ask(f"CORRUPTCAP {cap}")
        got = int(g.ask(f"PLAN {w}"))
        ck(f"plan ingest with a corrupted RAM cap of {cap} W (brought into 3000 W .. 19000 W): a plan ceiling of {w} W is {'accepted' if want == R_OK else 'REFUSED'}", got == want, str(got))
    # ---- the START latch ----
    for a, cases in ((None, ((0, 11000), (8000, 8000), (11000, 11000), (15000, 11000), (19000, 11000), (3000, 3000))), (100, ((0, 11000), (8000, 8000), (11000, 11000), (15000, 15000), (19000, 19000), (25000, 19000))),
                     (40, ((0, 6000), (8000, 6000), (5000, 5000), (6000, 6000), (15000, 6000))), (65, ((0, 11000), (12000, 12000), (15000, 12000)))):
        for w, want in cases:
            fresh(a)
            got = int(g.ask(f"START {w}"))
            ck(f"the START latch at {'the factory 63 A' if a is None else str(a) + ' A'}: a plan ceiling of {w} W (0 = none) latches {want} W", got == want, str(got))
    # ---- the boot restore ----
    for a, stored, snap, want in ((None, 15000, 1, 11000), (None, 11000, 1, 11000), (None, 8000, 1, 8000), (None, 0, 1, 11000), (None, 15000, 0, 11000), (100, 15000, 1, 15000), (100, 19000, 1, 19000), (100, 0, 1, 11000),
                                   (100, 8000, 1, 8000), (65, 15000, 1, 12000), (40, 15000, 1, 6000), (40, 0, 1, 6000), (40, 8000, 1, 6000), (40, 5000, 1, 5000), (40, 15000, 0, 6000)):
        fresh(a)
        got = int(g.ask(f"RESTORE {stored} {snap}"))
        ck(f"the boot restore at {'the factory 63 A' if a is None else str(a) + ' A'}: a stored latch of {stored} W ({'lease open' if snap else 'no lease open'}) gives {want} W (never above the live cap, a latch above it is brought down, not dropped)", got == want, str(got))
    # ---- the facts ----
    for a, o, latch, owed, want in ((None, 0, 11000, 0, 0), (None, 0, 15000, 0, 0), (None, 1, 11000, 0, 11000), (None, 1, 15000, 0, 11000), (None, 0, 15000, 1, 11000), (100, 0, 11000, 0, 0), (100, 1, 15000, 0, 15000), (100, 1, 11000, 0, 11000),
                                    (100, 0, 15000, 1, 15000), (40, 0, 11000, 0, 6000), (40, 1, 15000, 0, 6000), (40, 1, 5000, 0, 5000), (40, 0, 11000, 1, 6000)):
        fresh(a)
        got = int(g.ask(f"FACTS_BOOT {o} {latch} {owed}"))
        ck(f"the boot facts at {'the factory 63 A' if a is None else str(a) + ' A'}: lease {'open' if (o or owed) else 'closed'}, latch {latch} W -> fact {want} W (0 = the 11000 W default)", got == want, str(got))
    for a, o, latch, want in ((None, 0, 11000, 0), (None, 0, 15000, 0), (None, 1, 15000, 11000), (None, 1, 0, 11000), (100, 0, 15000, 0), (100, 1, 15000, 15000), (100, 1, 19000, 19000), (100, 1, 0, 11000),
                              (40, 0, 11000, 6000), (40, 1, 15000, 6000), (40, 1, 0, 6000), (40, 1, 4000, 4000)):
        fresh(a)
        got = int(g.ask(f"FACTS_TICK {o} {latch}"))
        ck(f"the 1 s facts at {'the factory 63 A' if a is None else str(a) + ' A'}: lease {'open' if o else 'closed'}, latch {latch} W -> fact {want} W (never 0 while a lease is open)", got == want and (want != 0 or not o), str(got))
    # ---- the standing clamp ----
    for a, latch, want in ((None, 11000, 11000), (None, 15000, 11000), (None, 8000, 8000), (100, 15000, 15000), (100, 19000, 19000), (65, 15000, 12000), (40, 11000, 6000), (40, 5000, 5000)):
        fresh(a)
        got = int(g.ask(f"CLAMP {latch}"))
        ck(f"the 1 s clamp at {'the factory 63 A' if a is None else str(a) + ' A'}: a latch of {latch} W becomes {want} W (never raised)", got == want, str(got))
    fresh(100, valid_check=False)
    ck("the 1 s clamp with an INVALID 100 A (integrity mismatch): a latch of 15000 W is brought to 11000 W", int(g.ask("CLAMP 15000")) == 11000)
    # ---- the sidecar ----
    for a, latch, want in ((None, 11000, 11000), (None, 15000, 0), (None, 8000, 8000), (100, 15000, 15000), (100, 19000, 19000), (65, 15000, 0), (65, 12000, 12000), (40, 8000, 0), (40, 5000, 5000), (40, 6000, 6000)):
        fresh(a)
        got = int(g.ask(f"SIDECAR {latch}"))
        ck(f"the lease sidecar at {'the factory 63 A' if a is None else str(a) + ' A'}: a latch of {latch} W is stored as {want} W (0 = none, never above the live cap)", got == want, str(got))
    return res


# The inventory of the compile-time hard ENVELOPE (kImportCeilingMaxW, kLeaseCeilingMaxW). LAYERING: the 11 kW limit at the factory 63 A must not rest on the YAML min() alone, so no pure function may rely
# on the envelope for the limit in force: each user below either DEFINES it, ASSERTS it at compile time, is its LAST-RESORT clamp (the value was bounded by the live cap before it arrives), or bounds a RECORD (a
# record written under a raised limit must stay readable; the live cap bounds what is written and used). Counted over code lines (comments stripped).
ENVELOPE_USERS = {
    "firmware/include/ecco_r1_contract.h": (7, "the definition, effective_ceiling_w (last-resort clamp after the live cap), bounded_cap_w (the bound of a cap), and four compile-time asserts"),
    "firmware/include/ecco_gentle_charge.h": (5, "the definition, plan_check (min(live cap, envelope): the cap is an argument), three compile-time asserts"),
    "firmware/include/ecco_r1_small.h": (3, "the record bound kLeaseCeilingMaxW: its definition, the assert tying it to the envelope, and lease_defect (a record stays readable); lease_restore_ceiling brings the latch down to the live cap"),
    "firmware/include/ecco_r1_runtime.h": (1, "r1_lease_want: a stored latch must be within the record bound AND not above the live cap (cap_w argument)"),
    "firmware/include/ecco_urm_records.h": (1, "the recovery record domain check (an UPPER bound only; the file text is unchanged, it widens to the envelope through the shared constant; the live cap bounds what is written)"),
    "firmware/ecco_clock_dongle_stage3_4_free_power.yaml": (1, "a compile-time cross-check that the two headers agree on the envelope (no run-time use)"),
    "registry/ecco_r1_contract.py": (3, "the mirror: definition, effective_ceiling_w, bounded_cap_w"),
    "registry/fallback_profile_v2.py": (1, "the mirror of the recovery record domain check (upper bound = the envelope)"),
    "registry/gentle_charge_model.py": (2, "the mirror: definition and plan_check min(live cap, envelope)"),
    "registry/r1_small_model.py": (2, "the mirror of the record bound"),
}


def envelope_users() -> dict[str, int]:
    out: dict[str, int] = {}
    roots = [ROOT / "firmware", ROOT / "registry", ROOT / "tools", ROOT / "home-assistant", ROOT / "custom_components", ROOT / "intelligence", ROOT / "ecco_core", ROOT / "health"]
    for base in roots:
        for path in sorted(base.rglob("*")):
            rel = path.relative_to(ROOT).as_posix()
            if path.suffix not in (".h", ".cpp", ".py", ".yaml") or "/tests/" in rel or "/node_modules/" in rel or "/dist/" in rel or path.name.startswith("test_"):
                continue
            n = 0
            for ln in path.read_text(encoding="utf-8", errors="replace").split("\n"):
                code = re.sub(r"//.*$", "", ln) if path.suffix in (".h", ".cpp") else re.sub(r"#.*$", "", ln)
                if path.suffix == ".yaml" and ln.strip().startswith("#"):
                    code = ""
                if re.search(r"\bk(?:ImportCeiling|LeaseCeiling)MaxW\b", code):
                    n += 1
            if n:
                out[rel] = n
    return out


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("supply_limit_")
    try:
        print("[1] the contract header compiles and the harness builds")
        for std in ("c++14", "gnu++17", "c++20"):
            r = H.syntax_only(cxx, "ecco_r1_contract.h", H.INCLUDE, std, tmp)
            check(f"ecco_r1_contract.h compiles under {std} with -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:600])
        exe = tmp / "supply_limit_harness.exe"
        r = H.build(cxx, HERE / "supply_limit_harness.cpp", [H.INCLUDE], exe)
        check("the pure host harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:800])
        if r.returncode != 0:
            CHK.finish("supply limit")

        print("[2] the pure functions")
        cpp = H.Interactive(exe)
        ask = cpp.ask
        check("the constants: envelope 19000, default 11000, plan minimum 3000, 216 V, 2000 W margin, factory 63 A, 25 A, 100 A, integrity 1000003 / 12345", ask("CONST") == "19000 11000 3000 216 2000 63 25 100 1000003 12345")
        check("the mirror carries the same constants", (K.kImportCeilingMaxW, K.kImportCeilingDefaultW, K.kImportCeilingFloorW, K.kSupplyMinVoltageV, K.kSupplyMarginW, K.kSupplyLimitFactoryA, K.kSupplyLimitMinA, K.kSupplyLimitHardMaxA,
                                                                       K.kSupplyLimitCheckMul, K.kSupplyLimitCheckAdd) == (19000, 11000, 3000, 216, 2000, 63, 25, 100, 1000003, 12345))
        gold = [("63 A is today's 11,000 W", ask("CAP 63"), 11000), ("100 A is 19,000 W", ask("CAP 100"), 19000), ("25 A is 3,000 W (the plan minimum)", ask("CAP 25"), 3000), ("60 A is 10,000 W", ask("CAP 60"), 10000),
                ("61 A is 11,000 W", ask("CAP 61"), 11000), ("64 A is 11,000 W", ask("CAP 64"), 11000), ("65 A is 12,000 W", ask("CAP 65"), 12000), ("99 A is 19,000 W", ask("CAP 99"), 19000),
                ("101 A counts as 100 A", ask("CAP 101"), 19000), ("0 A has no cap", ask("CAP 0"), 0), ("14 A is 1,000 W", ask("CAP 14"), 1000), ("13 A is 0 (below the margin)", ask("CAP 13"), 0),
                ("the integrity value of 63 A is 63012534", ask("CHECK 63"), 63012534)]
        for name, got, want in gold:
            check(f"golden: {name}", int(got) == want, str(got))
        bad = [(c, got, want) for c, want in probes() for got in [int(ask(c))] if got != want]
        check(f"{len(probes())} probes: the C++ functions equal the independent hand-written reference (every amps value 0..130 and beyond, every cap, every decision input)", not bad, str(bad[:3]))
        mism = []
        for a in list(range(0, 131)) + [200, 4294967295]:
            if K.supply_cap_w(a) != ref_cap(a):
                mism.append(("cap", a))
        for l in (-5, 0, 3000, 11000, 11001, 15000, 19000, 19001, 99999):
            for c in (-1, 0, 3000, 6000, 11000, 12000, 19000, 100000):
                if K.ceiling_in_force_w(l, c) != ref_inforce(l, c) or K.ceiling_fact_w(True, l, c) != ref_fact(True, l, c) or K.ceiling_fact_w(False, l, c) != ref_fact(False, l, c):
                    mism.append(("force/fact", l, c))
        for v in (False, True):
            for a in (0, 24, 25, 63, 100, 101, -5):
                if K.live_cap_w(v, a) != ref_live(v, a):
                    mism.append(("live", v, a))
        check("the Python mirror equals the same reference (so the mirror, the header and the reference agree)", not mism, str(mism[:3]))
        check("the 11 kW limit at the factory does not rest on the envelope: ceiling_in_force_w(x, 11000) <= 11000 for every x, and ceiling_fact_w(any, x, 11000) <= 11000",
              all(int(ask(f"INFORCE {x} 11000")) <= 11000 and int(ask(f"FACT {o} {x} 11000")) <= 11000 for x in (-1, 0, 3000, 11000, 11001, 15000, 19000, 19001, 99999, 2147483647) for o in (0, 1)))
        check("the default stays 11000 W after the setting is raised: nothing latched gives 11000 W at every cap from 11000 W to the envelope and 0 as the fact",
              all(int(ask(f"INFORCE 0 {c}")) == 11000 and int(ask(f"FACT 0 0 {c}")) == 0 for c in range(11000, 19001, 500)))
        cpp.close()

        print("[3] mutation of the header (the supply functions)")
        src = (H.INCLUDE / "ecco_r1_contract.h").read_text(encoding="utf-8")
        battery = probes()
        survivors = []
        for i, (desc, old, new) in enumerate(HDR_MUTANTS):
            if src.count(old) != 1:
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            inc = H.private_copy(tmp, f"hm{i}")
            H.mutate(inc, "ecco_r1_contract.h", old, new)
            mexe = tmp / f"hm{i}.exe"
            r = H.build(cxx, HERE / "supply_limit_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue  # killed by the compiler (a static_assert, a type error)
            killed = False
            try:
                mc = H.Interactive(mexe)
                try:
                    if mc.ask("CONST") != "19000 11000 3000 216 2000 63 25 100 1000003 12345":
                        killed = True
                    for c, want in battery:
                        if killed:
                            break
                        if int(mc.ask(c)) != want:
                            killed = True
                finally:
                    mc.close()
            except Exception:  # noqa: BLE001 - a crashed or hung mutant is killed
                killed = True
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(HDR_MUTANTS)} single-line header mutants is killed by the compiler or by a probe", not survivors, "survivors: " + "; ".join(survivors))

        print("[4] the glue: the real YAML text in a mock of the ESPHome surface")
        pieces = extract_pieces(TEXT)
        check("every piece of the glue is found exactly once in the YAML (set_action, validator, plan ingest, START latch, boot restore, boot facts, 1 s facts, clamp, sidecar)", len(pieces) == 9 and all(pieces.values()))
        # the extracted set_action and validator equal what the YAML parser reads (so the extraction is the firmware's text, not a lookalike)
        import _dump_sim as ds  # noqa: E402

        fw = ds.load_firmware_text(TEXT)
        num = {n.get("id"): n for n in fw["number"]}["supply_limit_number"]
        lam = substitute(num["set_action"][0]["lambda"])
        boot = substitute({s["id"]: s for s in fw["script"]}["r1_boot"]["then"][0]["lambda"])
        check("the extracted set_action equals the lambda the YAML parser reads", lam.strip() == pieces["SET_ACTION"].strip())
        check("the extracted validator block is a verbatim part of the r1_boot lambda the YAML parser reads, before anything else uses the cap", pieces["BOOT_VALIDATOR"].strip() in textwrap.dedent(boot) or
              all(ln.strip() in boot for ln in pieces["BOOT_VALIDATOR"].split("\n") if ln.strip()))
        gexe = tmp / "glue.exe"
        (tmp / "glue.cpp").write_text(render(pieces), encoding="utf-8", newline="\n")
        r = H.run_cmd([cxx, "-std=gnu++17", "-O0", "-w", "-I", str(H.INCLUDE), "-I", str(HERE), str(tmp / "glue.cpp"), "-o", str(gexe)], timeout=900)
        check("the glue harness (the extracted firmware text and the mock) compiles against the real headers", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:1500])
        if r.returncode != 0:
            CHK.finish("supply limit")
        g = Glue(gexe)
        names = busy_names(pieces["SET_ACTION"])
        base = scenarios(g, names)
        g.close()
        for name, ok, detail in base:
            check(name, ok, detail)
        check(f"{len(base)} glue checks ran (a dropped scenario would lower the count)", len(base) >= 217, str(len(base)))

        print("[5] mutation of the glue (the extracted text)")
        survivors = []
        for i, (desc, piece, old, new) in enumerate(GLUE_MUTANTS):
            if pieces[piece].count(old) != 1:
                survivors.append(f"{desc}: the mutation text does not occur exactly once in {piece} (stale test)")
                continue
            mp = dict(pieces)
            mp[piece] = pieces[piece].replace(old, new)
            (tmp / f"gm{i}.cpp").write_text(render(mp), encoding="utf-8", newline="\n")
            mexe = tmp / f"gm{i}.exe"
            r = H.run_cmd([cxx, "-std=gnu++17", "-O0", "-w", "-I", str(H.INCLUDE), "-I", str(HERE), str(tmp / f"gm{i}.cpp"), "-o", str(mexe)], timeout=900)
            if r.returncode != 0:
                continue  # killed by the compiler
            killed = False
            try:
                gm = Glue(mexe)
                try:
                    got = scenarios(gm, names)
                    killed = any(not ok for _, ok, _ in got) or len(got) != len(base)
                finally:
                    gm.close()
            except Exception:  # noqa: BLE001 - a crashed or hung mutant is killed
                killed = True
            (tmp / f"gm{i}.exe").unlink(missing_ok=True)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(GLUE_MUTANTS)} single-line glue mutants is killed by the compiler or by a failing scenario", not survivors, "survivors: " + "; ".join(survivors))

        print("[6] every place that names the compile-time envelope (the layering inventory)")
        inventory = envelope_users()
        for rel, (want, why) in ENVELOPE_USERS.items():
            check(f"{rel}: {want} code line(s) name kImportCeilingMaxW / kLeaseCeilingMaxW - {why}", inventory.get(rel, 0) == want, str(inventory.get(rel, 0)))
        extra = sorted(set(inventory) - set(ENVELOPE_USERS))
        check("no other firmware, registry mirror or tool names the envelope (a new user of the envelope must be bounded by the LIVE cap and added to the inventory with its reason)", not extra, str(extra))

        print("[7] every reader of the ceiling HELD by the recovery record (the layering inventory of the recovery gate)")
        def code_lines(rel: str) -> list[str]:
            return [re.sub(r"//.*$", "", ln) for ln in (ROOT / rel).read_text(encoding="utf-8").split("\n")]
        urm = code_lines("firmware/include/ecco_urm.h")
        runtime = code_lines("firmware/include/ecco_r1_runtime.h")
        n_gate = sum(1 for ln in urm if re.search(r"\bm\.rec\.latched_ceiling_w\b", ln))
        check("ecco_urm.h reads the held record ceiling in exactly ONE place: the recovery gate (urm_gate_eval); it is byte-identical, so the bound is applied in the runtime before the gate runs", n_gate == 1, str(n_gate))
        n_def = sum(1 for ln in runtime if re.search(r"\binline RecoveryRecordV2 r1_bound_record_ceiling\(", ln))
        n_use = sum(1 for ln in runtime if re.search(r"\br1_bound_record_ceiling\(", ln)) - n_def
        check("ecco_r1_runtime.h: r1_bound_record_ceiling is defined once and used twice (r1_env_live and the boot, before the durable record reaches the machine)", n_def == 1 and n_use == 2, f"{n_def} {n_use}")
        n_live = sum(len(re.findall(r"\br1_env_live\(rt, f\)", ln)) for ln in runtime)
        n_raw = sum(len(re.findall(r"\br1_env\(rt, f\)", ln)) for ln in runtime)
        check("ecco_r1_runtime.h: every environment of the recovery machine built from a mutable runtime goes through r1_env_live (six call sites); the plain r1_env is only the body of r1_env_live and the boot (which bounds the record itself)", n_live == 6 and n_raw == 2, f"{n_live} {n_raw}")
    finally:
        H.cleanup(tmp)
    CHK.finish("the supply limit: the pure functions, the real YAML glue in a mock, and their mutants")


if __name__ == "__main__":
    main()
