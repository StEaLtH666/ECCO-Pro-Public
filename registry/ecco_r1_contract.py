"""ECCO firmware release R1: the integration contract in Python (the mirror of firmware/include/ecco_r1_contract.h).

Same names and the same numbers as the C++ header, the closed token vocabularies of the entity contract and the loader of
registry/ecco_entity_contract.json. registry/tests/test_r1_contract_parity.py proves header, mirror and JSON agree.

Contract: ecco-contract/1, version 1.0.0 (12 Dec 2026). Pure Python 3, standard library only, no I/O at import time.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

REGISTRY_DIR = Path(__file__).resolve().parent
CONTRACT_JSON = REGISTRY_DIR / "ecco_entity_contract.json"

kContractIdentity = "ecco-r1/1.0"
CONTRACT_ID = "ecco-contract/1"
CONTRACT_VERSION = "1.0.0"
DEVICE_SLUG = "ecco_clock_dongle"

# ---------------------------------------------------------------------------------------------------------------------
# Frozen constants (the names and values of the header)
# ---------------------------------------------------------------------------------------------------------------------
# The incoming supply limit (owner setting in amps) and the import ceiling it bounds. kImportCeilingMaxW is the compile-time HARD ENVELOPE (NOT the limit in force): the limit in force is
# min(envelope, live cap of the stored setting), and the DEFAULT operating ceiling stays kImportCeilingDefaultW at every gate even after the setting is raised.
kImportCeilingMaxW = 19000
kImportCeilingDefaultW = 11000
kImportCeilingFloorW = 3000
kSupplyMinVoltageV = 216
kSupplyMarginW = 2000
kSupplyLimitFactoryA = 63
kSupplyLimitMinA = 25
kSupplyLimitHardMaxA = 100
kSupplyLimitCheckMul = 1000003
kSupplyLimitCheckAdd = 12345
kSupplyRefuseNone = 0
kSupplyRefuseRange = 1
kSupplyRefuseNotArmed = 2
kSupplyRefuseBusy = 3
kSupplyLimitOk = 0
kSupplyLimitDefectRange = 1
kSupplyLimitDefectCheck = 2
kGateMarginW = 500
kChargerMilliWPerA = 53500
kChargerPlateauW = 8985
kGridPlausibleW = 30000
kCtFreshNewestMaxS = 20
kCtFreshPairMaxS = 40
kCtUntrustedAgeS = 45
kCtFrozenS = 90
kProtectGraceS = 30
kSupervisionSuspectMs = 90000
kSupervisionLostMs = 300000
kSupervisionHeartbeatPeriodS = 30
kF4ConfirmGapS = 2
kF4Attempts = 5
kF4BusWaitS = 3
kF4RetryTickS = 15
kF4AttemptGapS = 1
kArmWindowMs = 60000
kPostRaiseWatchS = 600
kPostRaiseCycles = 2
kReadinessSupervisedS = 600
kR3SlotBoundS = 1800
kR3MaxBoundS = 21600
kGridLossTriggerS = 60
kUnexplainedWindowS = 30
kBaselineTickMarginS = 300
kBaselineOverdueS = 1800
kQuiescentRebootAfterS = 900
kLeaseBoundS = 21000
kPlanPeriodS = 300
kPlanMaxAgeS = 1200
kSlotCount = 6
kRegSourceFirst = 274
kRegSourceLast = 279
kRegCurrent = 230
kRegExportMode = 244
kF4ClearMask = 0xFFFE
kReasonNone = 0
kReasonBusBusy = 11
kReasonForeign = 29
kF4ReasonMax = 11
kRecordStateMax = 4
kRecoveryReasonMax = 12
kRecoveryResultMax = 20

# ---------------------------------------------------------------------------------------------------------------------
# Closed vocabularies: enumerator name -> number (the header's enumerators), plus the text of each number
# ---------------------------------------------------------------------------------------------------------------------
F4_STATE = ("NONE", "PENDING", "VERIFIED", "UNCONFIRMED")
F4_REASON = ("NONE", "OWNER_STOP", "SUPERVISION_LOST", "BOOT_OPEN_OBLIGATION", "BREACH_AT_FLOOR", "PROTECTION_DATA_UNTRUSTED", "HA_HAZARD",
             "RUNNER_HAZARD", "GRID_LOSS", "OWNER_END_KEEP", "TARGET_REACHED", "WINDOW_END")
F4_PLANNED_REASONS = ("TARGET_REACHED", "WINDOW_END")
F4_EMERGENCY_REASONS = tuple(r for r in F4_REASON if r != "NONE" and r not in F4_PLANNED_REASONS)
CT_STATE = ("FRESH", "AGING", "STALE", "IMPLAUSIBLE", "FROZEN", "UNKNOWN")
CT_UNTRUSTED_STATES = ("STALE", "IMPLAUSIBLE", "FROZEN")
GATE_DECISION = ("NONE", "ALLOW", "SIZED", "HOLD", "REFUSE")
PROTECTION_RESPONSE = ("NONE", "RAISES_BLOCKED", "STEPPED_DOWN", "F4_PENDING", "F4_DONE")
RECORD_STATE = ("CLEAR", "PREEMPT_REQUIRED", "APPLY_IN_PROGRESS", "LATCHED_COMPLETE", "BLOCKED")
PUBLISHED_STATE = ("NONE", "PROTECTING", "RESTORING", "PROTECTED", "PROTECTIVE_HOLD", "RECOVERED")
RECOVERY_REASON = ("NONE", "SUPERVISION_LOST", "OPERATOR_APPLY", "BOOT_OPEN_OBLIGATION", "PLAN_LOST", "SAFETY_TRIP", "OWNER_STOP",
                   "OWNER_RESTORE", "GRID_LOSS", "PROTECTION_DATA_UNTRUSTED", "OWNER_END_KEEP", "BREACH_AT_FLOOR", "HA_HAZARD")
RECOVERY_RESULT = ("NONE", "PREEMPTED_ONLY", "PREEMPTED_NO_PROFILE", "ALREADY_AT_PROFILE", "APPLIED_VERIFIED", "BLOCKED_LEASE_RESTORE_LOCKED",
                   "BLOCKED_MARKER_DIVERGENCE", "BLOCKED_PROFILE_UNAVAILABLE", "BLOCKED_CONTEXT_MISMATCH", "BLOCKED_LIVE_OUT_OF_DOMAIN",
                   "BLOCKED_SITE_CEILING", "BLOCKED_APPLY_FAILED", "PROTECTED_ONLY_BLOCKED_RAISE", "PROTECTED_COMPLETE", "PROTECTED_PARTIAL",
                   "BLOCKED_HEADROOM", "BLOCKED_CT", "BLOCKED_PROTECT_UNCONFIRMED", "BLOCKED_DUAL_OBLIGATION", "DURABLE_LOST", "ACCEPTED_BY_OWNER")
URM_MODE = ("PROTECT_ONLY", "FULL")
RECOVERY_EXECUTE_ACTIONS = ("RESTORE_PROFILE", "REACTIVATE", "ACCEPT", "SET_MODE")
# round 4 (FW4-16): the token FIRMWARE_IDENTITY of the first design was never emitted by the firmware and is gone (a firmware change between an episode and REACTIVATE is covered by the record's profile generation and binding, and by
# Home Assistant's own FIRMWARE_NOT_R1 check); the reason PLAN_LOST below stays in the closed vocabulary because its code (4) is part of the stored record format, but NO trigger emits it (the Gentle lease ends itself on a lost plan)
READINESS_FAIL_TOKENS = ("SUPERVISION_NOT_STABLE", "PROFILE_NOT_VALID", "PROFILE_GENERATION_CHANGED", "RESULT_NOT_VERIFIED", "OBLIGATION_OPEN",
                         "UNEXPLAINED_CHANGE", "CT_NOT_FRESH", "CLOCK_NOT_TRUSTED", "GRID_DISCONNECTED", "PROTECTION_UNTRUSTED")
START_INHIBIT_TOKENS = ("RECOVERY_LATCH", "SKIP_TONIGHT", "HOLD_BATTERY", "PREPARE_POWER_CUT", "PROFILE_NOT_VALID", "PROFILE_MISMATCH",
                        "SUPERVISION_NOT_STABLE", "CT_UNTRUSTED", "OTHER_LEASE", "DEADMAN_SUSPECT")
SUPERVISION_STATE = ("STARTUP", "SUPERVISED", "SUSPECT", "LOST")
PROFILE_STATE = ("NOT_CAPTURED", "VALID", "INVALIDATED", "CORRUPT", "CORRUPT_DOMAIN", "UNREADABLE", "PROFILE_LOST", "SAVE_UNCONFIRMED", "PROFILE_STALE")
LIVE_MATCH_M = ("MATCH", "DRIFT", "CONTEXT", "EXPORT", "OUT_OF_DOMAIN", "PAUSED", "PAUSED_IO", "UNKNOWN")
STOP_STATE = ("NONE", "PENDING", "SUSPENDED")
# Record flags and feature mask
kFlagLeasePreempted, kFlagApplyCommitted, kFlagDivergenceRebootUsed, kFlagF4Emergency, kFlagPlannedStopOwed = 0x01, 0x02, 0x04, 0x08, 0x10
kFeatureGentle, kFeatureFreePower, kFeatureDump, kFeatureTouEdit, kFeatureReg244 = 0x01, 0x02, 0x04, 0x08, 0x10


def _idx(tuple_, name):
    return tuple_.index(name)


# The enumerators of the header, as (name -> value), derived from the tuples so one edit cannot make them disagree.
ENUMS = {}
for _prefix, _tuple in (("F4_", F4_STATE), ("CT_", CT_STATE), ("GD_", GATE_DECISION), ("PR_", PROTECTION_RESPONSE), ("RS_", RECORD_STATE), ("PS_", PUBLISHED_STATE)):
    for _i, _n in enumerate(_tuple):
        ENUMS[_prefix + _n] = _i
for _i, _n in enumerate(F4_REASON):
    ENUMS["F4R_" + _n] = _i
for _i, _n in enumerate(RECOVERY_REASON):
    ENUMS["RR_" + _n] = _i
for _i, _n in enumerate(RECOVERY_RESULT):
    ENUMS["RE_" + _n] = _i
for _i, _n in enumerate(URM_MODE):
    ENUMS["MODE_" + _n] = _i

# The R1 reason codes (90..124)
REASON_R1 = {
    90: "R_START_RECOVERY_REQUIRED", 91: "R_F4_LATCHED", 92: "R_START_SKIP_TONIGHT", 93: "R_START_OVERRIDE_ACTIVE", 94: "R_START_PROFILE_NOT_VALID",
    95: "R_START_PROFILE_MISMATCH", 96: "R_START_SUPERVISION_NOT_STABLE", 97: "R_START_CT_UNTRUSTED", 98: "R_START_NO_HEADROOM",
    99: "R_RAISE_NO_HEADROOM", 100: "R_RAISE_CT_UNTRUSTED", 101: "R_RELEASE_HELD_GRID_ACTIVE", 102: "R_F4_REQUESTED", 103: "R_F4_VERIFIED",
    104: "R_F4_UNCONFIRMED", 105: "R_END_KEEP_STOPPED", 106: "R_PLANNED_STOP_AT_TARGET", 107: "R_PLANNED_STOP_OWED", 108: "R_BASELINE_TICK_DONE",
    109: "R_BASELINE_TICK_HELD", 110: "R_PROTECTION_DATA_UNTRUSTED", 111: "R_PROTECT_STEP_DOWN_BLIND", 112: "R_URM_TRIGGER_SUPERVISION_LOST",
    113: "R_URM_TRIGGER_BOOT_OPEN", 114: "R_URM_TRIGGER_GRID_LOSS", 115: "R_URM_PROTECT_ONLY_HOLD", 116: "R_URM_RESTORE_STEP_OK",
    117: "R_URM_RESTORE_STEP_HELD", 118: "R_URM_VERIFY_OK", 119: "R_URM_VERIFY_FAILED", 120: "R_UNEXPLAINED_CHANGE", 121: "R_ARM_EXPIRED",
    122: "R_SYNC_REFUSED_LEASE", 123: "R_DUMP_START_CLOCK_MARGIN", 124: "R_START_OTHER_LATCH",
}
REASON_R1_BY_NAME = {v: k for k, v in REASON_R1.items()}
kReasonFirstR1 = 90
kReasonMaxR1 = 124
for _c, _n in REASON_R1.items():
    ENUMS[_n] = _c


def reason_name_r1(code: int) -> str:
    return REASON_R1.get(code, "UNKNOWN")


def text_of(tuple_, number: int) -> str:
    return tuple_[number] if 0 <= number < len(tuple_) else "UNKNOWN"


def f4_reason_planned(r: int) -> bool:
    return F4_REASON[r] in F4_PLANNED_REASONS if 0 <= r < len(F4_REASON) else False


def ct_untrusted(s: int) -> bool:
    return CT_STATE[s] in CT_UNTRUSTED_STATES if 0 <= s < len(CT_STATE) else False


# ---------------------------------------------------------------------------------------------------------------------
# Shared pure helpers (the C++ ones, same integer arithmetic)
# ---------------------------------------------------------------------------------------------------------------------
def elapsed_ms(now_ms: int, then_ms: int) -> int:
    return (now_ms - then_ms) & 0xFFFFFFFF


def charger_ac_w(amps: int) -> int:
    return min((amps * kChargerMilliWPerA + 999) // 1000, kChargerPlateauW)


def effective_ceiling_w(latched_w: int) -> int:
    """0 (or less) = nothing latched = the 11,000 W DEFAULT (not the envelope); otherwise min(latched, the hard envelope). The value is already bounded by the LIVE cap (ceiling_in_force_w)."""
    return kImportCeilingDefaultW if latched_w <= 0 else min(latched_w, kImportCeilingMaxW)


# ---------------------------------------------------------------------------------------------------------------------
# The supply limit (the C++ functions of the same names, same integer arithmetic)
# ---------------------------------------------------------------------------------------------------------------------
def supply_cap_w(amps: int) -> int:
    """floor((amps x 216 V - 2000 W) / 1000) x 1000 W; amps above the hard maximum count as the hard maximum; 0 when the capacity does not cover the margin. amps is an unsigned 32-bit value."""
    a = min(amps & 0xFFFFFFFF, kSupplyLimitHardMaxA)
    w = a * kSupplyMinVoltageV - kSupplyMarginW
    return 0 if w < 1000 else (w // 1000) * 1000


def supply_limit_amps_ok(amps: int) -> bool:
    return kSupplyLimitMinA <= amps <= kSupplyLimitHardMaxA


def supply_limit_check(amps: int) -> int:
    return (amps * kSupplyLimitCheckMul + kSupplyLimitCheckAdd) & 0xFFFFFFFF


def supply_limit_defect(amps: int, check: int) -> int:
    if not supply_limit_amps_ok(amps):
        return kSupplyLimitDefectRange
    return kSupplyLimitDefectCheck if check != supply_limit_check(amps) else kSupplyLimitOk


def live_cap_w(valid: bool, amps: int) -> int:
    return supply_cap_w(amps if (valid and supply_limit_amps_ok(amps)) else kSupplyLimitFactoryA)


def bounded_cap_w(cap_w: int) -> int:
    return kImportCeilingFloorW if cap_w < kImportCeilingFloorW else (kImportCeilingMaxW if cap_w > kImportCeilingMaxW else cap_w)


def ceiling_in_force_w(latched_w: int, cap_w: int) -> int:
    """min(effective_ceiling_w(latched), the live cap); never 0."""
    return min(effective_ceiling_w(latched_w), bounded_cap_w(cap_w))


def ceiling_fact_w(lease_open: bool, latched_w: int, cap_w: int) -> int:
    """The latched-ceiling fact for the runtime: the ceiling in force while a lease is open; nothing open gives 0 unless the cap is below the 11,000 W default (then the cap)."""
    if lease_open:
        return ceiling_in_force_w(latched_w, cap_w)
    return bounded_cap_w(cap_w) if bounded_cap_w(cap_w) < kImportCeilingDefaultW else 0


def supply_limit_decide(is_number: bool, req: int, cur: int, cur_valid: bool, armed: bool, idle: bool) -> int:
    if not is_number or not supply_limit_amps_ok(req):
        return kSupplyRefuseRange
    if req > cur or not cur_valid:
        return kSupplyRefuseNotArmed if not armed else (kSupplyRefuseBusy if not idle else kSupplyRefuseNone)
    return kSupplyRefuseNone


# ---------------------------------------------------------------------------------------------------------------------
# The entity contract file
# ---------------------------------------------------------------------------------------------------------------------
def slugify(name: str) -> str:
    """Home Assistant's object id of an entity name: lower case, runs of other characters become one underscore."""
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def canonical_body(doc: dict) -> str:
    body = {k: v for k, v in doc.items() if k != "content_sha256"}
    return json.dumps(body, indent=1, sort_keys=True, ensure_ascii=True)


def load_contract(path: Path | None = None, verify: bool = True) -> dict:
    doc = json.loads((path or CONTRACT_JSON).read_text(encoding="utf-8"))
    if verify:
        if hashlib.sha256(canonical_body(doc).encode("ascii")).hexdigest() != doc["content_sha256"]:
            raise ValueError("registry/ecco_entity_contract.json does not match its content_sha256")
    return doc


def entity_id(template: str, dev: str = DEVICE_SLUG) -> str:
    """Replace the {dev} placeholder of a contract entity id with a device slug."""
    return template.replace("{dev}", dev)


def tolerate(token: str, known) -> str:
    """The consumer rule of the contract: an unknown token is treated as the most restrictive meaning, never as success."""
    return token if token in known else "UNKNOWN"
