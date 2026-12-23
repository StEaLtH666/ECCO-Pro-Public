"""ECCO R1: FallbackProfileV2 and RecoveryRecordV2: the byte-for-byte Python mirror of firmware/include/ecco_urm_records.h.

Same field order, same little-endian layout, same FNV-1a-64 bindings, same defect precedence, same cross-field invariants. registry/tests/test_profile_v2_parity.py
proves equality with the C++ header on golden bytes, random records and every defect, and pins the preference keys of the new tags.
Pure Python 3, standard library only. Contract: R1_CONTRACT 8.1 and 8.2.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field, replace

import ecco_r1_contract as K

FNV1A64_OFFSET = 0xCBF29CE484222325
FNV1A64_PRIME = 0x100000001B3
FNV1_32_OFFSET = 0x811C9DC5
FNV1_32_PRIME = 0x01000193
MASK64 = (1 << 64) - 1


def fnv1a64(data: bytes, h: int = FNV1A64_OFFSET) -> int:
    for b in data:
        h = ((h ^ b) * FNV1A64_PRIME) & MASK64
    return h


def tag_key_fnv1_32(tag: str) -> int:
    h = FNV1_32_OFFSET
    for ch in tag.encode("ascii"):
        h = (h * FNV1_32_PRIME) & 0xFFFFFFFF
        h ^= ch
    return h


PROFILE_V2_TAG = "ecco_fallback_profile_v2"
PROFILE_V2_WITNESS_TAG = "ecco_failback_provision_v2"
RECOVERY_V2_TAG = "ecco_failback_state_v2"
RECOVERY_RING_V2_TAG = "ecco_recovery_ring_v2"
LEASE_V2_TAG = "ecco_gentle_lease_v2"
INHIBIT_V1_TAG = "ecco_inhibit_v1"
URM_SETTINGS_V1_TAG = "ecco_urm_settings_v1"
PLANNED_STOP_V1_TAG = "ecco_planned_stop_v1"
NEW_TAGS = (PROFILE_V2_TAG, PROFILE_V2_WITNESS_TAG, RECOVERY_V2_TAG, RECOVERY_RING_V2_TAG, LEASE_V2_TAG, INHIBIT_V1_TAG, URM_SETTINGS_V1_TAG, PLANNED_STOP_V1_TAG)

PROFILE_V2_MAGIC = 0x45434650
PROFILE_V2_SCHEMA = 2
PROFILE_V2_SIZE = 112
PROFILE_V2_BOUND_BYTES = 104
PROFILE_V2_FLAG_INVALIDATED = 0x0001
PROFILE_V2_KNOWN_FLAGS = PROFILE_V2_FLAG_INVALIDATED
kNormalCurrentMinA, kNormalCurrentMaxA = 120, 185
kTouPowerMinW, kTouPowerMaxW, kSocMax = 500, 8000, 100
PROFILE_V2_BINDING_DOMAIN = b"ECCO-FALLBACK-PROFILE-v2"

RECOVERY_V2_MAGIC = 0x45434642
RECOVERY_V2_SCHEMA = 2
RECOVERY_V2_SIZE = 128
RECOVERY_V2_BOUND_BYTES = 120
RECOVERY_V2_KNOWN_FLAGS = (K.kFlagLeasePreempted | K.kFlagApplyCommitted | K.kFlagDivergenceRebootUsed | K.kFlagF4Emergency | K.kFlagPlannedStopOwed)
RECOVERY_V2_BINDING_DOMAIN = b"ECCO-FAILBACK-STATE-v2"

PV2_DEFECT_NONE, PV2_DEFECT_MAGIC, PV2_DEFECT_SCHEMA, PV2_DEFECT_SIZE, PV2_DEFECT_BINDING, PV2_DEFECT_RESERVED, PV2_DEFECT_FLAGS, PV2_DEFECT_GENERATION, PV2_DEFECT_DOMAIN = range(9)
RV2_DEFECT_NONE, RV2_DEFECT_MAGIC, RV2_DEFECT_SCHEMA, RV2_DEFECT_SIZE, RV2_DEFECT_BINDING, RV2_DEFECT_RESERVED, RV2_DEFECT_CODES, RV2_DEFECT_INVARIANT, RV2_DEFECT_DOMAIN = range(9)
# the V1 class numbers (ecco_fallback::ProfileClass) and load results (ecco_fallback::RecordLoad)
PROFILE_UNREADABLE, PROFILE_NOT_CAPTURED, PROFILE_CORRUPT, PROFILE_CORRUPT_DOMAIN, PROFILE_INVALIDATED, PROFILE_VALID = range(6)
LOAD_OK, LOAD_ABSENT, LOAD_WRONG_SIZE, LOAD_READ_ERROR, LOAD_STORAGE_UNAVAILABLE = range(5)
RS = {n: i for i, n in enumerate(K.RECORD_STATE)}
RR = {n: i for i, n in enumerate(K.RECOVERY_REASON)}
RE = {n: i for i, n in enumerate(K.RECOVERY_RESULT)}
PS = {n: i for i, n in enumerate(K.PUBLISHED_STATE)}


def _six(v=0):
    return [v] * 6


@dataclass
class FallbackProfileV2:
    magic: int = 0
    schema: int = 0
    size: int = 0
    generation: int = 0
    captured_epoch: int = 0
    flags: int = 0
    reg244: int = 0
    reg256_261: list = field(default_factory=_six)
    reg268_273: list = field(default_factory=_six)
    reg274_279: list = field(default_factory=_six)
    reg232: int = 0
    reg243: int = 0
    reg248: int = 0
    reg250_255: list = field(default_factory=_six)
    reg230: int = 0
    reg245: int = 0
    reg247: int = 0
    reg210: int = 0
    reg211: int = 0
    save_nonce: int = 0
    reserved: list = field(default_factory=lambda: [0] * 16)
    binding: int = 0


_PROFILE_FMT = "<IHHIIHH" + "6H" + "6H" + "6H" + "HHH" + "6H" + "HHHHH" + "I" + "16B" + "Q"
assert struct.calcsize(_PROFILE_FMT) == PROFILE_V2_SIZE


def encode_profile_v2(p: FallbackProfileV2) -> bytes:
    return struct.pack(_PROFILE_FMT, p.magic, p.schema, p.size, p.generation, p.captured_epoch, p.flags, p.reg244, *p.reg256_261, *p.reg268_273, *p.reg274_279,
                       p.reg232, p.reg243, p.reg248, *p.reg250_255, p.reg230, p.reg245, p.reg247, p.reg210, p.reg211, p.save_nonce, *p.reserved, p.binding)


def decode_profile_v2(b: bytes) -> FallbackProfileV2:
    v = struct.unpack(_PROFILE_FMT, b)
    return FallbackProfileV2(v[0], v[1], v[2], v[3], v[4], v[5], v[6], list(v[7:13]), list(v[13:19]), list(v[19:25]), v[25], v[26], v[27], list(v[28:34]), v[34], v[35], v[36], v[37],
                             v[38], v[39], list(v[40:56]), v[56])


def profile_v2_binding(p: FallbackProfileV2) -> int:
    return fnv1a64(encode_profile_v2(p)[:PROFILE_V2_BOUND_BYTES], fnv1a64(PROFILE_V2_BINDING_DOMAIN))


def seal_profile_v2(p: FallbackProfileV2) -> FallbackProfileV2:
    return replace(p, binding=profile_v2_binding(p))


def normal_current_valid(a: int) -> bool:
    return kNormalCurrentMinA <= a <= kNormalCurrentMaxA and a % 5 == 0


def profile_v2_domain_valid(p: FallbackProfileV2) -> bool:
    if p.reg244 != 2 or not normal_current_valid(p.reg230):
        return False
    for i in range(6):
        if not (kTouPowerMinW <= p.reg256_261[i] <= kTouPowerMaxW) or p.reg268_273[i] > kSocMax or p.reg274_279[i] > 1:
            return False
    return True


def profile_v2_defect(p: FallbackProfileV2) -> int:
    if p.magic != PROFILE_V2_MAGIC:
        return PV2_DEFECT_MAGIC
    if p.schema != PROFILE_V2_SCHEMA:
        return PV2_DEFECT_SCHEMA
    if p.size != PROFILE_V2_SIZE:
        return PV2_DEFECT_SIZE
    if p.binding != profile_v2_binding(p):
        return PV2_DEFECT_BINDING
    if any(p.reserved):
        return PV2_DEFECT_RESERVED
    if p.flags & ~PROFILE_V2_KNOWN_FLAGS & 0xFFFF:
        return PV2_DEFECT_FLAGS
    if p.generation == 0:
        return PV2_DEFECT_GENERATION
    if not profile_v2_domain_valid(p):
        return PV2_DEFECT_DOMAIN
    return PV2_DEFECT_NONE


def classify_profile_v2(load: int, p: FallbackProfileV2) -> int:
    if load == LOAD_ABSENT:
        return PROFILE_NOT_CAPTURED
    if load == LOAD_WRONG_SIZE:
        return PROFILE_CORRUPT
    if load != LOAD_OK:
        return PROFILE_UNREADABLE
    d = profile_v2_defect(p)
    if d == PV2_DEFECT_DOMAIN:
        return PROFILE_CORRUPT_DOMAIN
    if d != PV2_DEFECT_NONE:
        return PROFILE_CORRUPT
    return PROFILE_INVALIDATED if p.flags & PROFILE_V2_FLAG_INVALIDATED else PROFILE_VALID


@dataclass
class RecoveryRecordV2:
    magic: int = 0
    schema: int = 0
    size: int = 0
    state: int = 0
    reason: int = 0
    result: int = 0
    flags: int = 0
    event_seq: int = 0
    event_epoch: int = 0
    profile_generation: int = 0
    apply_attempts: int = 0
    verify_mismatches: int = 0
    from_244: int = 0
    from_256_261: list = field(default_factory=_six)
    from_268_279: list = field(default_factory=lambda: [0] * 12)
    profile_binding: int = 0
    from_230: int = 0
    from_232: int = 0
    f4_slots: int = 0
    feature_mask: int = 0
    last_step: int = 0
    fault_code: int = 0
    held_back_mask: int = 0
    latched_ceiling_w: int = 0
    unexplained_changes: int = 0
    last_step_reg: int = 0
    last_step_readback: int = 0
    mode_at_event: int = 0
    reserved0: list = field(default_factory=lambda: [0] * 3)
    reserved1: list = field(default_factory=lambda: [0] * 24)
    binding: int = 0


_RECOVERY_FMT = "<IHHBBBBIIIBBH" + "6H" + "12H" + "Q" + "HH" + "BBBB" + "I" + "HHHH" + "B" + "3B" + "24B" + "Q"
assert struct.calcsize(_RECOVERY_FMT) == RECOVERY_V2_SIZE


def encode_recovery_v2(s: RecoveryRecordV2) -> bytes:
    return struct.pack(_RECOVERY_FMT, s.magic, s.schema, s.size, s.state, s.reason, s.result, s.flags, s.event_seq, s.event_epoch, s.profile_generation, s.apply_attempts,
                       s.verify_mismatches, s.from_244, *s.from_256_261, *s.from_268_279, s.profile_binding, s.from_230, s.from_232, s.f4_slots, s.feature_mask, s.last_step,
                       s.fault_code, s.held_back_mask, s.latched_ceiling_w, s.unexplained_changes, s.last_step_reg, s.last_step_readback, s.mode_at_event, *s.reserved0,
                       *s.reserved1, s.binding)


def decode_recovery_v2(b: bytes) -> RecoveryRecordV2:
    v = struct.unpack(_RECOVERY_FMT, b)
    return RecoveryRecordV2(v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], v[9], v[10], v[11], v[12], list(v[13:19]), list(v[19:31]), v[31], v[32], v[33], v[34], v[35], v[36],
                            v[37], v[38], v[39], v[40], v[41], v[42], v[43], list(v[44:47]), list(v[47:71]), v[71])


def recovery_v2_binding(s: RecoveryRecordV2) -> int:
    return fnv1a64(encode_recovery_v2(s)[:RECOVERY_V2_BOUND_BYTES], fnv1a64(RECOVERY_V2_BINDING_DOMAIN))


def seal_recovery_v2(s: RecoveryRecordV2) -> RecoveryRecordV2:
    return replace(s, binding=recovery_v2_binding(s))


def recovery_v2_clear_record(event_seq: int, unexplained_changes: int) -> RecoveryRecordV2:
    return seal_recovery_v2(RecoveryRecordV2(magic=RECOVERY_V2_MAGIC, schema=RECOVERY_V2_SCHEMA, size=RECOVERY_V2_SIZE, state=RS["CLEAR"], event_seq=event_seq,
                                             unexplained_changes=unexplained_changes))


def recovery_v2_from_all_zero(s: RecoveryRecordV2) -> bool:
    return not (s.from_244 or s.from_230 or s.from_232 or any(s.from_256_261) or any(s.from_268_279))


def recovery_v2_from_domain_valid(s: RecoveryRecordV2) -> bool:
    if s.from_244 not in (0, 2):
        return False
    for i in range(6):
        if not (kTouPowerMinW <= s.from_256_261[i] <= kTouPowerMaxW) or s.from_268_279[i] > kSocMax or s.from_268_279[6 + i] > 1:
            return False
    return True


def recovery_result_latched(r: int) -> bool:
    return r in (RE["PREEMPTED_ONLY"], RE["PREEMPTED_NO_PROFILE"], RE["ALREADY_AT_PROFILE"], RE["APPLIED_VERIFIED"], RE["PROTECTED_ONLY_BLOCKED_RAISE"],
                 RE["PROTECTED_COMPLETE"], RE["PROTECTED_PARTIAL"])


def recovery_result_blocked(r: int) -> bool:
    return RE["BLOCKED_LEASE_RESTORE_LOCKED"] <= r <= RE["PROTECTED_ONLY_BLOCKED_RAISE"] or RE["PROTECTED_PARTIAL"] <= r <= RE["DURABLE_LOST"]


def recovery_v2_invariants_hold(s: RecoveryRecordV2) -> bool:
    committed = bool(s.flags & K.kFlagApplyCommitted)
    if (s.profile_generation == 0) != (s.profile_binding == 0):
        return False
    if recovery_v2_from_all_zero(s) == committed:
        return False
    if committed and (s.profile_generation == 0 or not recovery_v2_from_domain_valid(s)):
        return False
    if s.state == RS["CLEAR"]:
        return (s.reason == RR["NONE"] and s.result == RE["NONE"] and s.flags == 0 and s.event_epoch == 0 and s.profile_generation == 0 and s.apply_attempts == 0
                and s.verify_mismatches == 0 and s.f4_slots == 0 and s.feature_mask == 0 and s.last_step == 0 and s.fault_code == 0 and s.held_back_mask == 0
                and s.latched_ceiling_w == 0 and s.last_step_reg == 0 and s.last_step_readback == 0 and s.mode_at_event == 0 and not committed)
    if s.state == RS["PREEMPT_REQUIRED"]:
        return s.reason != RR["NONE"] and s.result == RE["NONE"]
    if s.state == RS["APPLY_IN_PROGRESS"]:
        return s.reason != RR["NONE"] and s.result == RE["NONE"] and committed
    if s.state == RS["LATCHED_COMPLETE"]:
        return s.reason != RR["NONE"] and recovery_result_latched(s.result)
    if s.state == RS["BLOCKED"]:
        return s.reason != RR["NONE"] and recovery_result_blocked(s.result)
    return False


def recovery_v2_defect(s: RecoveryRecordV2) -> int:
    if s.magic != RECOVERY_V2_MAGIC:
        return RV2_DEFECT_MAGIC
    if s.schema != RECOVERY_V2_SCHEMA:
        return RV2_DEFECT_SCHEMA
    if s.size != RECOVERY_V2_SIZE:
        return RV2_DEFECT_SIZE
    if s.binding != recovery_v2_binding(s):
        return RV2_DEFECT_BINDING
    if any(s.reserved0) or any(s.reserved1):
        return RV2_DEFECT_RESERVED
    if (s.state > K.kRecordStateMax or s.reason > K.kRecoveryReasonMax or s.result > RE["DURABLE_LOST"] or s.mode_at_event > 1 or s.flags & ~RECOVERY_V2_KNOWN_FLAGS & 0xFF
            or s.feature_mask & ~0x1F & 0xFF or s.f4_slots & ~0x3F & 0xFF or s.held_back_mask & ~0xFFFFF & 0xFFFFFFFF):
        return RV2_DEFECT_CODES
    # the domain check follows the shared constant, which is now the compile-time hard ENVELOPE (19,000 W), not 11,000 W: the record is valid up to the envelope. The live cap of the supply limit
    # (63 A = 11,000 W at the factory value) bounds what is WRITTEN (ceiling_fact_w / ceiling_in_force_w), not what this check accepts; there is only an UPPER bound here (the 3,000 W floor belongs to the lease sidecar).
    if s.latched_ceiling_w > K.kImportCeilingMaxW:
        return RV2_DEFECT_DOMAIN
    return RV2_DEFECT_NONE if recovery_v2_invariants_hold(s) else RV2_DEFECT_INVARIANT


def published_state_of(s: RecoveryRecordV2) -> int:
    if recovery_v2_defect(s) != RV2_DEFECT_NONE:
        return PS["PROTECTIVE_HOLD"]
    r = s.result
    if (r == RE["PROTECTED_PARTIAL"] or r == RE["PROTECTED_ONLY_BLOCKED_RAISE"] or RE["BLOCKED_LEASE_RESTORE_LOCKED"] <= r <= RE["BLOCKED_APPLY_FAILED"]
            or RE["BLOCKED_HEADROOM"] <= r <= RE["DURABLE_LOST"]):
        return PS["PROTECTIVE_HOLD"]
    if s.state == RS["CLEAR"]:
        return PS["NONE"]
    if s.state == RS["PREEMPT_REQUIRED"]:
        return PS["PROTECTING"]
    if s.state == RS["APPLY_IN_PROGRESS"]:
        return PS["RESTORING"]
    if s.state == RS["LATCHED_COMPLETE"]:
        return PS["RECOVERED"] if r in (RE["APPLIED_VERIFIED"], RE["ALREADY_AT_PROFILE"]) else PS["PROTECTED"]
    return PS["PROTECTIVE_HOLD"]


def recovery_latch_from(load: int, s: RecoveryRecordV2) -> bool:
    if load == LOAD_ABSENT:
        return False
    if load != LOAD_OK:
        return True
    return recovery_v2_defect(s) != RV2_DEFECT_NONE or s.state != RS["CLEAR"]
