"""ECCO R1: the small durable records, the START gate, the baseline timing and the published text formats: the Python model of firmware/include/ecco_r1_small.h.

Same names, same integer arithmetic, same text. registry/tests/test_r1_small.py drives this model and the header in lockstep through the host harness
registry/tests/r1_small_harness.cpp. Pure Python 3, standard library only. Contract: R1_CONTRACT 8.4 (records), 4.1 SV-003 (inhibits), 9.1 (START reasons), 3.7 (texts).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, replace

import ecco_r1_contract as K
import fallback_profile_v2 as P
import f4_model as F

SMALL_RECORD_SIZE = 16
SMALL_BOUND_BYTES = 12
INHIBIT_BINDING_DOMAIN = b"ECCO-INHIBIT-v1"
URM_SETTINGS_BINDING_DOMAIN = b"ECCO-URM-SETTINGS-v1"
PLANNED_STOP_BINDING_DOMAIN = b"ECCO-PLANNED-STOP-v1"
SM_NONE, SM_BINDING, SM_RESERVED, SM_CODES = range(4)
PSS_CLEAR, PSS_OWED = 0, 1
kInhibitFailClosedS = 600
MODE_PROTECT_ONLY, MODE_FULL = 0, 1
SUP_STARTUP, SUP_SUPERVISED, SUP_SUSPECT, SUP_LOST = range(4)
R = K.REASON_R1_BY_NAME
F4R = F.F4R
(ST_RECOVERY_LATCH, ST_SKIP_TONIGHT, ST_HOLD_BATTERY, ST_PREPARE_POWER_CUT, ST_PROFILE_NOT_VALID, ST_PROFILE_MISMATCH, ST_SUPERVISION_NOT_STABLE, ST_CT_UNTRUSTED, ST_OTHER_LEASE,
 ST_DEADMAN_SUSPECT) = [1 << i for i in range(10)]
START_TOKEN_NAMES = ("RECOVERY_LATCH", "SKIP_TONIGHT", "HOLD_BATTERY", "PREPARE_POWER_CUT", "PROFILE_NOT_VALID", "PROFILE_MISMATCH", "SUPERVISION_NOT_STABLE", "CT_UNTRUSTED",
                     "OTHER_LEASE", "DEADMAN_SUSPECT")


def small_binding(domain: bytes, b: bytes) -> int:
    return P.fnv1a64(b[:SMALL_BOUND_BYTES], P.fnv1a64(domain)) & 0xFFFFFFFF


# ---- InhibitRecordV1
@dataclass
class InhibitRecordV1:
    skip_until: int = 0
    hold_until: int = 0
    cut_until: int = 0
    binding: int = 0


def encode_inhibit(r: InhibitRecordV1) -> bytes:
    return struct.pack("<IIII", r.skip_until, r.hold_until, r.cut_until, r.binding)


def decode_inhibit(b: bytes) -> InhibitRecordV1:
    return InhibitRecordV1(*struct.unpack("<IIII", b))


def seal_inhibit(r: InhibitRecordV1) -> InhibitRecordV1:
    return replace(r, binding=small_binding(INHIBIT_BINDING_DOMAIN, encode_inhibit(r)))


def inhibit_defect(r: InhibitRecordV1) -> int:
    return SM_NONE if r.binding == small_binding(INHIBIT_BINDING_DOMAIN, encode_inhibit(r)) else SM_BINDING


# ---- UrmSettingsV1
@dataclass
class UrmSettingsV1:
    mode: int = MODE_PROTECT_ONLY
    reserved: tuple = (0,) * 11
    binding: int = 0


def encode_settings(r: UrmSettingsV1) -> bytes:
    return struct.pack("<B11BI", r.mode, *r.reserved, r.binding)


def decode_settings(b: bytes) -> UrmSettingsV1:
    v = struct.unpack("<B11BI", b)
    return UrmSettingsV1(v[0], tuple(v[1:12]), v[12])


def seal_settings(r: UrmSettingsV1) -> UrmSettingsV1:
    return replace(r, binding=small_binding(URM_SETTINGS_BINDING_DOMAIN, encode_settings(r)))


def settings_defect(r: UrmSettingsV1) -> int:
    if r.binding != small_binding(URM_SETTINGS_BINDING_DOMAIN, encode_settings(r)):
        return SM_BINDING
    if any(x != 0 for x in r.reserved):
        return SM_RESERVED
    return SM_CODES if r.mode > MODE_FULL else SM_NONE


def settings_mode_from(load: int, r: UrmSettingsV1) -> int:
    return MODE_FULL if (load == P.LOAD_OK and settings_defect(r) == SM_NONE and r.mode == MODE_FULL) else MODE_PROTECT_ONLY


# ---- PlannedStopRecordV1
@dataclass
class PlannedStopRecordV1:
    state: int = PSS_CLEAR
    owed_mask: int = 0
    reason: int = 0
    reserved0: int = 0
    not_before_epoch: int = 0
    reserved1: int = 0
    binding: int = 0


def encode_planned(r: PlannedStopRecordV1) -> bytes:
    return struct.pack("<BBBBIII", r.state, r.owed_mask, r.reason, r.reserved0, r.not_before_epoch, r.reserved1, r.binding)


def decode_planned(b: bytes) -> PlannedStopRecordV1:
    return PlannedStopRecordV1(*struct.unpack("<BBBBIII", b))


def seal_planned(r: PlannedStopRecordV1) -> PlannedStopRecordV1:
    return replace(r, binding=small_binding(PLANNED_STOP_BINDING_DOMAIN, encode_planned(r)))


def planned_defect(r: PlannedStopRecordV1) -> int:
    if r.binding != small_binding(PLANNED_STOP_BINDING_DOMAIN, encode_planned(r)):
        return SM_BINDING
    if r.reserved0 != 0 or r.reserved1 != 0:
        return SM_RESERVED
    if r.state == PSS_CLEAR:
        return SM_NONE if (r.owed_mask == 0 and r.reason == 0 and r.not_before_epoch == 0) else SM_CODES
    if r.state != PSS_OWED:
        return SM_CODES
    if r.owed_mask == 0 or (r.owed_mask & ~0x3F) != 0 or not K.f4_reason_planned(r.reason):
        return SM_CODES
    return SM_NONE


def planned_stop_make(cleared_mask: int, profile_grid_mask: int, reason: int, clock_trusted: bool, slot_end_epoch: int) -> PlannedStopRecordV1:
    r = PlannedStopRecordV1()
    owed = F.planned_owed_mask(cleared_mask, profile_grid_mask)
    if owed != 0 and K.f4_reason_planned(reason):
        r.state = PSS_OWED
        r.owed_mask = owed
        r.reason = reason
        r.not_before_epoch = (slot_end_epoch + K.kBaselineTickMarginS) & 0xFFFFFFFF if (clock_trusted and slot_end_epoch != 0) else 0
    return seal_planned(r)


def baseline_due(r: PlannedStopRecordV1, clock_trusted: bool, now_epoch: int, owed_uptime_s: int) -> bool:
    if r.state != PSS_OWED:
        return False
    if r.not_before_epoch != 0 and clock_trusted:
        return now_epoch >= r.not_before_epoch
    return owed_uptime_s >= K.kBaselineOverdueS


def baseline_overdue(r: PlannedStopRecordV1, clock_trusted: bool, now_epoch: int, owed_uptime_s: int) -> bool:
    if r.state != PSS_OWED:
        return False
    if r.not_before_epoch != 0 and clock_trusted:
        return now_epoch >= r.not_before_epoch + (K.kBaselineOverdueS - K.kBaselineTickMarginS)
    return owed_uptime_s >= K.kBaselineOverdueS


# ---- inhibits and the START gate
# ---- RecoveryRingV2 (S-003): the last 8 episodes, 8 entries of 16 bytes, newest first
RING_ENTRIES, RING_ENTRY_SIZE, RING_SIZE = 8, 16, 128
RING_ENTRY_DOMAIN = b"ECCO-RING-v2"


@dataclass
class RingEntryRec:
    event_seq: int = 0
    epoch: int = 0
    reason: int = 0
    result: int = 0
    state: int = 0
    f4_slots: int = 0
    held_back_low: int = 0
    check: int = 0


def ring_check(b: bytes) -> int:
    return P.fnv1a64(b[:14], P.fnv1a64(RING_ENTRY_DOMAIN)) & 0xFFFF


def encode_ring(entries) -> bytes:
    return b"".join(struct.pack("<IIBBBBHH", e.event_seq, e.epoch, e.reason, e.result, e.state, e.f4_slots, e.held_back_low, e.check) for e in entries)


def decode_ring(b: bytes) -> list:
    out = []
    for i in range(RING_ENTRIES):
        raw = b[i * RING_ENTRY_SIZE:(i + 1) * RING_ENTRY_SIZE]
        e = RingEntryRec(*struct.unpack("<IIBBBBHH", raw))
        out.append(e if (e.event_seq != 0 and e.check == ring_check(raw)) else RingEntryRec())
    return out


def ring_push(entries, e: RingEntryRec) -> list:
    raw = struct.pack("<IIBBBBHH", e.event_seq, e.epoch, e.reason, e.result, e.state, e.f4_slots, e.held_back_low, 0)
    sealed = replace(e, check=ring_check(raw))
    return [sealed] + list(entries[:RING_ENTRIES - 1])


# ---- LeaseRecordV2 (S-004): 32 bytes, the persisted extras of a lease
LEASE_V2_SIZE = 32
LEASE_V2_BOUND_BYTES = 28
LEASE_V2_BINDING_DOMAIN = b"ECCO-LEASE-v2"
LV2_CLEAR, LV2_ACTIVE = 0, 1
LVK_NONE, LVK_GENTLE, LVK_FREE_POWER, LVK_DUMP = range(4)
kLeaseCeilingMinW, kLeaseCeilingMaxW = 3000, 19000  # the sidecar record may hold a latch from the plan minimum to the hard ENVELOPE (NOT the limit in force); the live cap bounds what is used
RL_OK = 0


@dataclass
class LeaseRecordV2:
    state: int = 0
    kind: int = 0
    adjusted_mask: int = 0
    planned_owed_mask: int = 0
    original_a: int = 0
    staged_floor_a: int = 0
    staged_max_a: int = 0
    forced_used: int = 0
    changes_used: int = 0
    latched_ceiling_w: int = 0
    bound_s: int = 0
    end_epoch: int = 0
    start_epoch: int = 0
    binding: int = 0


def encode_lease(r: LeaseRecordV2) -> bytes:
    return struct.pack("<BBBBHHHBBIIIII", r.state, r.kind, r.adjusted_mask, r.planned_owed_mask, r.original_a, r.staged_floor_a, r.staged_max_a, r.forced_used, r.changes_used,
                       r.latched_ceiling_w, r.bound_s, r.end_epoch, r.start_epoch, r.binding)


def decode_lease(b: bytes) -> LeaseRecordV2:
    return LeaseRecordV2(*struct.unpack("<BBBBHHHBBIIIII", b))


def lease_binding(b: bytes) -> int:
    return P.fnv1a64(b[:LEASE_V2_BOUND_BYTES], P.fnv1a64(LEASE_V2_BINDING_DOMAIN)) & 0xFFFFFFFF


def seal_lease(r: LeaseRecordV2) -> LeaseRecordV2:
    return replace(r, binding=lease_binding(encode_lease(r)))


def lease_defect(r: LeaseRecordV2) -> int:
    if r.binding != lease_binding(encode_lease(r)):
        return SM_BINDING
    if r.state == LV2_CLEAR:
        z = (r.kind, r.adjusted_mask, r.planned_owed_mask, r.original_a, r.staged_floor_a, r.staged_max_a, r.forced_used, r.changes_used, r.latched_ceiling_w, r.bound_s, r.end_epoch, r.start_epoch)
        return SM_NONE if not any(z) else SM_CODES
    if r.state != LV2_ACTIVE:
        return SM_CODES
    if r.kind < LVK_GENTLE or r.kind > LVK_DUMP or (r.adjusted_mask & ~1) != 0 or (r.planned_owed_mask & ~0x3F) != 0:
        return SM_CODES
    if r.latched_ceiling_w != 0 and (r.latched_ceiling_w < kLeaseCeilingMinW or r.latched_ceiling_w > kLeaseCeilingMaxW):
        return SM_CODES
    return SM_NONE


def lease_restore_ceiling(load: int, r: LeaseRecordV2, lease_open: bool, original_a: int, cap_w: int = K.kImportCeilingDefaultW) -> int:
    """The latch to put back at boot, never above the LIVE cap (cap_w; the default is the factory 63 A cap of 11,000 W). A stored latch above the cap is brought down to it, not dropped."""
    if load != RL_OK or not lease_open or lease_defect(r) != SM_NONE or r.state != LV2_ACTIVE or r.kind != LVK_GENTLE or r.original_a != original_a or r.latched_ceiling_w == 0:
        return 0
    return min(r.latched_ceiling_w, K.bounded_cap_w(cap_w))


def inhibit_active(until: int, readable: bool, clock_trusted: bool, now_epoch: int, ha_lost: bool, ha_lost_s: int) -> bool:
    within_window = (not ha_lost) or ha_lost_s < kInhibitFailClosedS
    if not readable:
        return within_window
    if until == 0:
        return False
    if not clock_trusted:
        return within_window
    if until > now_epoch:
        return True
    return ha_lost and ha_lost_s < kInhibitFailClosedS


@dataclass
class StartIn:
    latch: bool = False
    other_lease: bool = False
    skip_active: bool = False
    hold_active: bool = False
    cut_active: bool = False
    profile_valid: bool = False
    live_match: bool = False
    supervision: int = SUP_STARTUP
    supervision_stable: bool = False
    ct_trusted: bool = False
    safe_start_a: int = 0


def start_decide(s: StartIn) -> tuple[int, int]:
    """(tokens, reason)"""
    t = 0
    if s.latch:
        t |= ST_RECOVERY_LATCH
    if s.skip_active:
        t |= ST_SKIP_TONIGHT
    if s.hold_active:
        t |= ST_HOLD_BATTERY
    if s.cut_active:
        t |= ST_PREPARE_POWER_CUT
    if not s.profile_valid:
        t |= ST_PROFILE_NOT_VALID
    elif not s.live_match:
        t |= ST_PROFILE_MISMATCH
    if s.supervision == SUP_SUSPECT:
        t |= ST_DEADMAN_SUSPECT
    elif s.supervision != SUP_SUPERVISED or not s.supervision_stable:
        t |= ST_SUPERVISION_NOT_STABLE
    if not s.ct_trusted:
        t |= ST_CT_UNTRUSTED
    if s.other_lease:
        t |= ST_OTHER_LEASE
    reason = K.kReasonNone
    if t & ST_RECOVERY_LATCH:
        reason = R["R_START_RECOVERY_REQUIRED"]
    elif t & ST_OTHER_LEASE:
        reason = R["R_START_OTHER_LATCH"]
    elif t & ST_SKIP_TONIGHT:
        reason = R["R_START_SKIP_TONIGHT"]
    elif t & (ST_HOLD_BATTERY | ST_PREPARE_POWER_CUT):
        reason = R["R_START_OVERRIDE_ACTIVE"]
    elif t & ST_PROFILE_NOT_VALID:
        reason = R["R_START_PROFILE_NOT_VALID"]
    elif t & ST_PROFILE_MISMATCH:
        reason = R["R_START_PROFILE_MISMATCH"]
    elif t & (ST_SUPERVISION_NOT_STABLE | ST_DEADMAN_SUSPECT):
        reason = R["R_START_SUPERVISION_NOT_STABLE"]
    elif t & ST_CT_UNTRUSTED:
        reason = R["R_START_CT_UNTRUSTED"]
    elif s.safe_start_a == 0:
        reason = R["R_START_NO_HEADROOM"]
    return t, reason


# ---- text
class TextOut:
    def __init__(self, cap: int) -> None:
        self.cap = cap
        self.s = ""

    def add(self, text: str) -> bool:
        if len(self.s) + len(text) + 1 > self.cap:
            return False
        self.s += text
        return True

    def add_uint(self, v: int) -> bool:
        return self.add(str(v))


def slots_text(mask: int, cap: int) -> str:
    t = TextOut(cap)
    any_ = False
    for i in range(K.kSlotCount):
        if (mask >> i) & 1:
            if any_:
                t.add(",")
            t.add_uint(i + 1)
            any_ = True
    if not any_:
        t.add("NONE")
    return t.s


def start_tokens_text(tokens: int, cap: int) -> str:
    t = TextOut(cap)
    any_ = False
    for i in range(10):
        if (tokens >> i) & 1:
            if any_:
                t.add(",")
            t.add(START_TOKEN_NAMES[i])
            any_ = True
    if not any_:
        t.add("NONE")
    return t.s


HOLD_REASON_SHORT = {R["R_RAISE_NO_HEADROOM"]: "NO_HEADROOM", R["R_RAISE_CT_UNTRUSTED"]: "CT_UNTRUSTED", R["R_F4_LATCHED"]: "F4_LATCHED", R["R_F4_UNCONFIRMED"]: "F4_UNCONFIRMED",
                     K.kReasonForeign: "FOREIGN", R["R_BASELINE_TICK_HELD"]: "TICK_HELD", R["R_URM_RESTORE_STEP_HELD"]: "STEP_HELD", R["R_URM_VERIFY_FAILED"]: "VERIFY_FAILED",
                     R["R_UNEXPLAINED_CHANGE"]: "UNEXPLAINED", R["R_START_PROFILE_NOT_VALID"]: "NO_PROFILE", R["R_URM_PROTECT_ONLY_HOLD"]: "PROTECT_ONLY"}


def hold_reason_short(code: int) -> str:
    return HOLD_REASON_SHORT.get(code, "HELD")


def _held_item(t: TextOut, state: list, prefix: str, num: int, suffix: str, why: str) -> None:
    u = TextOut(48)
    u.add(prefix)
    if num != 0:
        u.add_uint(num)
    u.add(suffix)
    u.add(":")
    u.add(why)
    save = len(t.s)
    if state[0] and not t.add(";"):
        return
    if not t.add(u.s):
        t.s = t.s[:save]
        return
    state[0] = True


def held_back_text(mask: int, fault_code: int, cap: int) -> str:
    t = TextOut(200 if cap > 200 else cap)
    why = hold_reason_short(fault_code)
    st = [False]
    if mask & 1:
        _held_item(t, st, "r230", 0, "", why)
    if mask & 2:
        _held_item(t, st, "r244", 0, "", why)
    for i in range(K.kSlotCount):
        if mask & (1 << (2 + i)):
            _held_item(t, st, "s", i + 1, "src", why)
    for i in range(K.kSlotCount):
        if mask & (1 << (8 + i)):
            _held_item(t, st, "s", i + 1, "pwr", why)
    for i in range(K.kSlotCount):
        if mask & (1 << (14 + i)):
            _held_item(t, st, "s", i + 1, "tgt", why)
    if not st[0]:
        t.add("NONE")
    return t.s


def event_line(seq: int, up_s: int, kind: str, reason: str, result: str, detail: str, cap: int) -> str:
    t = TextOut(200 if cap > 200 else cap)
    t.add("EV/1;seq=")
    t.add_uint(seq)
    t.add(";up=")
    t.add_uint(up_s)
    t.add(";k=")
    t.add(kind)
    t.add(";r=")
    t.add(reason)
    t.add(";x=")
    t.add(result)
    t.add(";d=")
    room = t.cap - len(t.s) - 1 if t.cap > len(t.s) + 1 else 0
    t.s += detail[:room]
    return t.s
