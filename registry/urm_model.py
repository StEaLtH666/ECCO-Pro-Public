"""ECCO R1: the Universal Recovery Manager: the Python model of firmware/include/ecco_urm_plan.h (the restore planner) and, below it, of ecco_urm.h (the machine).

Same names, same integer arithmetic, same order of decisions as the C++ headers. registry/tests/test_urm_plan.py and test_urm_core.py drive this model and the
headers in lockstep through the host harnesses and require identical answers. Pure Python 3, standard library only.
Contract: ecco-contract/1 1.0.0, R1_CONTRACT 4.2 (restore classes), architecture 4.2 / 4.3.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import ecco_r1_contract as K
import f4_model as F
import fallback_profile_v2 as P
import safe_release_model as G
from ecco_r1_contract import kSlotCount, kRegSourceFirst, kRegCurrent, kRegExportMode, kF4ClearMask, kR3SlotBoundS, kR3MaxBoundS, kReasonForeign, elapsed_ms

RE = {n: i for i, n in enumerate(K.RECOVERY_RESULT)}
R = K.REASON_R1_BY_NAME

kRegPowerFirst = 256
kRegTargetFirst = 268
kRegTimeFirst = 250
kUrmStepCount = 46
US_DONE, US_WRITE, US_HELD, US_BLOCKED = range(4)
kMaxCurrentA = G.kMaxCurrentA


def held_bit_r230() -> int:
    return 1 << 0


def held_bit_r244() -> int:
    return 1 << 1


def held_bit_source(i: int) -> int:
    return 1 << (2 + i)


def held_bit_power(i: int) -> int:
    return 1 << (8 + i)


def held_bit_target(i: int) -> int:
    return 1 << (14 + i)


@dataclass
class UrmLive:
    r230: int = 0
    r232: int = 0
    r243: int = 0
    r244: int = 0
    r248: int = 0
    power: list = field(default_factory=lambda: [0] * kSlotCount)
    target: list = field(default_factory=lambda: [0] * kSlotCount)
    source: list = field(default_factory=lambda: [0] * kSlotCount)
    times: list = field(default_factory=lambda: [0] * kSlotCount)

    def copy(self) -> "UrmLive":
        return UrmLive(self.r230, self.r232, self.r243, self.r244, self.r248, list(self.power), list(self.target), list(self.source), list(self.times))


def urm_ctx_equal(p: P.FallbackProfileV2, l: UrmLive) -> bool:
    if ((p.reg232 ^ l.r232) & 1) != 0 or p.reg243 != l.r243 or ((p.reg248 ^ l.r248) & 1) != 0:
        return False
    return all(p.reg250_255[i] == l.times[i] for i in range(kSlotCount))


def urm_live_in_domain(l: UrmLive) -> bool:
    if not (l.r244 == 0 or l.r244 == 2):
        return False
    if l.r230 == 0 or l.r230 > kMaxCurrentA:
        return False
    return all(l.source[i] <= 1 and l.target[i] <= P.kSocMax for i in range(kSlotCount))


def urm_e1_equal(p: P.FallbackProfileV2, l: UrmLive) -> bool:
    if p.reg244 != l.r244 or p.reg230 != l.r230:
        return False
    return all(p.reg256_261[i] == l.power[i] and p.reg268_273[i] == l.target[i] and p.reg274_279[i] == l.source[i] for i in range(kSlotCount))


def urm_diff_mask(p: P.FallbackProfileV2, l: UrmLive) -> int:
    m = 0
    if p.reg230 != l.r230:
        m |= held_bit_r230()
    if p.reg244 != l.r244:
        m |= held_bit_r244()
    for i in range(kSlotCount):
        if p.reg274_279[i] != l.source[i]:
            m |= held_bit_source(i)
        if p.reg256_261[i] != l.power[i]:
            m |= held_bit_power(i)
        if p.reg268_273[i] != l.target[i]:
            m |= held_bit_target(i)
    return m


def urm_differs_raising(p: P.FallbackProfileV2, l: UrmLive) -> bool:
    if l.r244 == 0 and p.reg244 != 0:
        return True
    if l.r230 > p.reg230:
        return True
    for i in range(kSlotCount):
        if (l.source[i] & 1) != 0 and (p.reg274_279[i] & 1) == 0:
            return True
        if l.power[i] > p.reg256_261[i] or l.target[i] > p.reg268_273[i]:
            return True
    return False


def urm_no_grid_bit(l: UrmLive) -> bool:
    return all((l.source[i] & 1) == 0 for i in range(kSlotCount))


def urm_any_grid_bit(l: UrmLive) -> bool:
    return not urm_no_grid_bit(l)


@dataclass
class UrmStep:
    kind: int = US_BLOCKED
    gated: bool = False
    raise_kind: int = G.RK_RAISE_230
    reg: int = 0
    value: int = 0
    slot: int = 0
    live_a: int = 0
    power_old: int = 0
    power_new: int = 0
    index: int = 0
    result: int = 0
    reason: int = 0

    def key(self) -> tuple:
        return (self.kind, int(self.gated), self.raise_kind, self.reg, self.value, self.slot, self.live_a, self.power_old, self.power_new, self.index, self.result, self.reason)


def urm_blocked(result: int) -> UrmStep:
    return UrmStep(kind=US_BLOCKED, result=result, reason=R["R_URM_RESTORE_STEP_HELD"])


def urm_restrictive_step(p: P.FallbackProfileV2, l: UrmLive, include_sources: bool, include_targets: bool) -> UrmStep:
    s = UrmStep()
    if l.r244 == 0 and p.reg244 == 2:
        return UrmStep(kind=US_WRITE, reg=kRegExportMode, value=2, index=1)
    if include_sources:
        for i in range(kSlotCount):
            if (l.source[i] & 1) != 0 and (p.reg274_279[i] & 1) == 0:
                return UrmStep(kind=US_WRITE, reg=kRegSourceFirst + i, value=l.source[i] & kF4ClearMask, slot=i + 1, index=2 + i)
    for i in range(kSlotCount):
        if l.power[i] > p.reg256_261[i]:
            return UrmStep(kind=US_WRITE, reg=kRegPowerFirst + i, value=p.reg256_261[i], slot=i + 1, index=8 + i)
    if include_targets:
        for i in range(kSlotCount):
            if l.target[i] > p.reg268_273[i]:
                return UrmStep(kind=US_WRITE, reg=kRegTargetFirst + i, value=p.reg268_273[i], slot=i + 1, index=14 + i)
    if l.r230 > p.reg230:
        return UrmStep(kind=US_WRITE, reg=kRegCurrent, value=p.reg230, index=20)
    s.kind = US_DONE
    return s


def urm_next_step(p: P.FallbackProfileV2, l: UrmLive, tickable_mask: int) -> UrmStep:
    if not urm_live_in_domain(l):
        return urm_blocked(RE["BLOCKED_LIVE_OUT_OF_DOMAIN"])
    if not urm_ctx_equal(p, l):
        return urm_blocked(RE["BLOCKED_CONTEXT_MISMATCH"])
    s = urm_restrictive_step(p, l, True, True)
    if s.kind != US_DONE:
        return s
    for i in range(kSlotCount):
        if (p.reg274_279[i] & 1) == 0 and l.target[i] < p.reg268_273[i]:
            return UrmStep(kind=US_WRITE, gated=True, raise_kind=G.RK_RAISE_TARGET_FLOOR, reg=kRegTargetFirst + i, value=p.reg268_273[i], slot=i + 1, live_a=l.r230,
                           index=21 + i)
    if l.r230 < p.reg230:
        return UrmStep(kind=US_WRITE, gated=True, raise_kind=G.RK_RAISE_230, reg=kRegCurrent, value=p.reg230, live_a=l.r230, index=27)
    for i in range(kSlotCount):
        if l.power[i] < p.reg256_261[i]:
            return UrmStep(kind=US_WRITE, gated=True, raise_kind=G.RK_RAISE_POWER, reg=kRegPowerFirst + i, value=p.reg256_261[i], slot=i + 1, live_a=l.r230,
                           power_old=l.power[i], power_new=p.reg256_261[i], index=28 + i)
    for i in range(kSlotCount):
        if (p.reg274_279[i] & 1) != 0 and l.target[i] < p.reg268_273[i]:
            return UrmStep(kind=US_WRITE, gated=True, raise_kind=G.RK_RAISE_TARGET_GRID, reg=kRegTargetFirst + i, value=p.reg268_273[i], slot=i + 1, live_a=l.r230,
                           index=34 + i)
    any_retick = False
    for i in range(kSlotCount):
        if (p.reg274_279[i] & 1) != 0 and (l.source[i] & 1) == 0:
            any_retick = True
            if (tickable_mask >> i) & 1:
                return UrmStep(kind=US_WRITE, gated=True, raise_kind=G.RK_RETICK_SOURCE, reg=kRegSourceFirst + i, value=l.source[i] | 1, slot=i + 1, live_a=l.r230,
                               index=40 + i)
    if any_retick:
        return UrmStep(kind=US_HELD, reason=R["R_BASELINE_TICK_HELD"])
    return UrmStep(kind=US_DONE)


def urm_gate_in(s: UrmStep, l: UrmLive) -> G.GateIn:
    return G.GateIn(kind=s.raise_kind, live_a=l.r230, target_a=s.value if s.raise_kind == G.RK_RAISE_230 else l.r230, power_old_w=s.power_old, power_new_w=s.power_new,
                    grid_active=urm_any_grid_bit(l) or s.raise_kind == G.RK_RETICK_SOURCE, latch_exempt=True)


def urm_verify_result(p: P.FallbackProfileV2, l: UrmLive, wrote_any: bool) -> int:
    if not urm_ctx_equal(p, l) or not urm_e1_equal(p, l):
        return RE["NONE"]
    return RE["APPLIED_VERIFIED"] if wrote_any else RE["ALREADY_AT_PROFILE"]


def urm_protect_only_result(p: P.FallbackProfileV2, l: UrmLive) -> int:
    if urm_e1_equal(p, l) and urm_ctx_equal(p, l):
        return RE["ALREADY_AT_PROFILE"]
    if urm_differs_raising(p, l):
        return RE["PROTECTED_PARTIAL"]
    if not urm_e1_equal(p, l):
        return RE["PROTECTED_ONLY_BLOCKED_RAISE"]
    return RE["PROTECTED_COMPLETE"]


def urm_hold_result(last_reason: int) -> int:
    if last_reason == R["R_RAISE_NO_HEADROOM"]:
        return RE["BLOCKED_HEADROOM"]
    if last_reason == R["R_RAISE_CT_UNTRUSTED"]:
        return RE["BLOCKED_CT"]
    if last_reason == R["R_F4_LATCHED"]:
        return RE["BLOCKED_PROTECT_UNCONFIRMED"]
    if last_reason == kReasonForeign:
        return RE["BLOCKED_MARKER_DIVERGENCE"]
    return RE["BLOCKED_APPLY_FAILED"]


def urm_between(v: int, a: int, b: int) -> bool:
    return (a <= v <= b) if a <= b else (b <= v <= a)


def urm_resume_allowed(p: P.FallbackProfileV2, r: P.RecoveryRecordV2, l: UrmLive) -> bool:
    if not urm_between(l.r244, r.from_244, p.reg244) or not urm_between(l.r230, r.from_230, p.reg230):
        return False
    for i in range(kSlotCount):
        if not urm_between(l.power[i], r.from_256_261[i], p.reg256_261[i]):
            return False
        if not urm_between(l.target[i], r.from_268_279[i], p.reg268_273[i]):
            return False
        if not urm_between(l.source[i], r.from_268_279[6 + i], p.reg274_279[i]):
            return False
    return True


def urm_r3_bound_s(secs_to_slot_end: int) -> int:
    return min(secs_to_slot_end + kR3SlotBoundS, kR3MaxBoundS)


def urm_backoff_s(holds: int) -> int:
    return {0: 15, 1: 15, 2: 30, 3: 60, 4: 120}.get(holds, 300)


# =====================================================================================================================
# The machine (firmware/include/ecco_urm.h)
# =====================================================================================================================
(UST_IDLE, UST_COMMIT0, UST_P_READ, UST_P_F4, UST_P_LOWER_READ, UST_P_LOWER_WRITE, UST_TERMINATE, UST_FINAL_READ, UST_R3_READ, UST_R3_BEGIN, UST_R3_WRITE, UST_R3_CONFIRM,
 UST_R3_WAIT, UST_HOLD) = range(14)
UA_NONE, UA_WAIT, UA_COMMIT, UA_F4_READ, UA_F4_WRITE, UA_READ_FULL, UA_WRITE, UA_TERMINATE = range(8)
URF_OK, URF_NOT_TERMINAL, URF_NO_PROFILE, URF_NOT_READY, URF_NO_ATTEST, URF_F4_PENDING, URF_DURABLE_LOST = range(7)
RS, RR, PS = P.RS, P.RR, P.PS
F4R = F.F4R
PC_UNREADABLE, PC_NOT_CAPTURED, PC_CORRUPT, PC_CORRUPT_DOMAIN, PC_INVALIDATED, PC_VALID = range(6)
MODE_PROTECT_ONLY, MODE_FULL = 0, 1


@dataclass
class RingEntryV2:
    event_seq: int = 0
    epoch: int = 0
    reason: int = 0
    result: int = 0
    state: int = 0
    f4_slots: int = 0
    held_back_low: int = 0

    def key(self) -> tuple:
        return (self.event_seq, self.epoch, self.reason, self.result, self.state, self.f4_slots, self.held_back_low)


@dataclass
class UrmAction:
    kind: int = UA_NONE
    reg: int = 0
    value: int = 0

    def key(self) -> tuple:
        return (self.kind, self.reg, self.value)


@dataclass
class UrmEnv:
    now_ms: int = 0
    bus_free: bool = False
    obligation_open: bool = False
    profile_class: int = PC_NOT_CAPTURED
    profile: P.FallbackProfileV2 = field(default_factory=P.FallbackProfileV2)
    ct_fresh: bool = False
    ownership_ok: bool = True
    import_latest_w: int = 0
    import_mean30_w: int = 0
    tickable_mask: int = 0
    secs_to_slot_end: int = 0
    epoch: int = 0
    feature_mask: int = 0
    ceiling_latched_w: int = 0
    ready: bool = False
    attest: bool = False
    grid_lost: bool = False
    batt_ok: bool = True           # FW4-02: the battery discharge reading is known (the default says known and none, like the C++ default)
    batt_discharge_w: int = 0
    clock_view_ok: bool = True     # FW6-01: the inverter's own clock was read at most 90 s ago, so tickable_mask is proven on both clocks (the default says known, like batt_ok)
    times_view_ok: bool = True     # FW8-01: the slot times of the poll cache the tickable mask came from are the saved profile's (the default says known, like batt_ok and clock_view_ok)


@dataclass
class UrmMachine:
    f4: F.F4Run = field(default_factory=F.F4Run)
    rec: P.RecoveryRecordV2 = field(default_factory=lambda: P.recovery_v2_clear_record(0, 0))
    mode: int = MODE_PROTECT_ONLY
    stage: int = UST_IDLE
    durable_lost: bool = False
    commit_owed: bool = False
    commit_failed: bool = False
    commit_fail_ms: int = 0
    stage_ms: int = 0
    deferred_f4: bool = False
    settle_hold: bool = False
    f4_reason: int = 0
    f4_unconfirmed_recorded: bool = False
    live: UrmLive = field(default_factory=UrmLive)
    live_valid: bool = False
    step: UrmStep = field(default_factory=UrmStep)
    holds: int = 0
    last_hold_reason: int = 0
    mismatch: int = 0
    lower_tries: int = 0
    final_fails: int = 0
    r3_start_ms: int = 0
    r3_bound_s: int = 0
    r3_started: bool = False
    resuming: bool = False
    wrote_any: bool = False
    wrote_lower: bool = False
    terminated_any: bool = False
    raises: int = 0
    last_raise_ms: int = 0
    ring_ready: bool = False
    ring: RingEntryV2 = field(default_factory=RingEntryV2)
    f4_asked: bool = False   # WS-05: F4 was asked in this episode
    refires: int = 0         # WS-05: F4 runs repeated because a fresh read showed a Grid bit again after F4 verified (bounded)
    hold_reclass: int = 0    # FW4-01: how many times an F4 run in a terminal HOLD sent the machine back to one fresh classifying read


kF4RefireMax = 3


def urm_latch(m: UrmMachine) -> bool:
    return m.stage != UST_IDLE or m.durable_lost or m.f4.latch_ram


def urm_published_state(m: UrmMachine) -> int:
    if m.durable_lost:
        return PS["PROTECTIVE_HOLD"]
    return P.published_state_of(m.rec)


def urm_profile_valid(e: UrmEnv) -> bool:
    return e.profile_class == PC_VALID


def urm_reason_deferred(f4_reason: int) -> bool:
    return f4_reason == F4R["GRID_LOSS"]


def _seal(m: UrmMachine) -> None:
    m.rec = P.seal_recovery_v2(m.rec)


def urm_begin_record(m: UrmMachine, recovery_reason: int, emergency: bool, e: UrmEnv) -> None:
    seq = (m.rec.event_seq + 1) & 0xFFFFFFFF
    unexplained = m.rec.unexplained_changes
    s = P.RecoveryRecordV2(magic=P.RECOVERY_V2_MAGIC, schema=P.RECOVERY_V2_SCHEMA, size=P.RECOVERY_V2_SIZE, state=RS["PREEMPT_REQUIRED"], reason=recovery_reason,
                           result=RE["NONE"], flags=K.kFlagF4Emergency if emergency else 0, event_seq=seq, event_epoch=e.epoch)
    if urm_profile_valid(e):
        s.profile_generation = e.profile.generation
        s.profile_binding = e.profile.binding
    s.feature_mask = e.feature_mask & 0x1F
    s.latched_ceiling_w = K.effective_ceiling_w(e.ceiling_latched_w)
    s.unexplained_changes = unexplained
    s.mode_at_event = m.mode
    m.rec = s
    _seal(m)
    m.commit_owed = True


def urm_finish(m: UrmMachine, result: int, fault: int, e: UrmEnv) -> None:
    m.rec.result = result
    m.rec.state = RS["LATCHED_COMPLETE"] if P.recovery_result_latched(result) else RS["BLOCKED"]
    m.rec.fault_code = fault
    m.rec.f4_slots = m.f4.episode_slots & 0x3F
    m.rec.held_back_mask = (urm_diff_mask(e.profile, m.live) & 0xFFFFF) if (m.live_valid and urm_profile_valid(e)) else 0
    if result in (RE["ALREADY_AT_PROFILE"], RE["APPLIED_VERIFIED"], RE["PREEMPTED_NO_PROFILE"], RE["PREEMPTED_ONLY"]):
        m.rec.held_back_mask = 0
    _seal(m)
    m.commit_owed = True
    m.resuming = False  # FW4-12: no stale resume flag after a finished run
    m.stage = UST_HOLD
    m.stage_ms = e.now_ms


def urm_end_episode(m: UrmMachine, ring_result: int, e: UrmEnv) -> None:
    m.ring = RingEntryV2(m.rec.event_seq, m.rec.event_epoch, m.rec.reason, ring_result, m.rec.state, m.rec.f4_slots, m.rec.held_back_mask & 0xFFFF)
    m.ring_ready = True
    m.rec = P.recovery_v2_clear_record(m.rec.event_seq, m.rec.unexplained_changes)
    m.commit_owed = True
    F.f4_clear_latch(m.f4)
    m.stage = UST_IDLE
    m.stage_ms = e.now_ms
    m.live_valid = False
    m.holds = m.mismatch = m.lower_tries = m.final_fails = 0
    m.r3_started = m.resuming = m.wrote_any = m.wrote_lower = m.terminated_any = False
    m.f4_unconfirmed_recorded = m.deferred_f4 = m.settle_hold = False
    m.f4_asked = False
    m.refires = 0


def urm_trigger(m: UrmMachine, f4_reason: int, recovery_reason: int, e: UrmEnv) -> None:
    deferred = urm_reason_deferred(f4_reason)
    if m.stage == UST_IDLE and not m.durable_lost:
        if not deferred:
            F.f4_trigger(m.f4, f4_reason, e.now_ms)
        else:
            m.f4.latch_ram = True
        m.f4_reason = f4_reason
        m.deferred_f4 = deferred
        urm_begin_record(m, recovery_reason, True, e)
        m.stage = UST_COMMIT0
        m.stage_ms = e.now_ms
        m.holds = m.mismatch = m.lower_tries = m.final_fails = 0
        m.r3_started = m.resuming = m.wrote_any = m.wrote_lower = m.terminated_any = False
        m.f4_unconfirmed_recorded = m.settle_hold = False
        m.live_valid = False
        m.f4_asked = not deferred
        m.refires = 0
        return
    F.f4_trigger(m.f4, f4_reason, e.now_ms)
    m.f4_asked = True
    if UST_R3_READ <= m.stage <= UST_R3_WAIT:
        m.stage = UST_P_F4
        m.stage_ms = e.now_ms
        m.r3_started = False
    elif m.stage == UST_HOLD:
        m.settle_hold = True
        m.stage = UST_P_F4
        m.stage_ms = e.now_ms
    elif m.stage in (UST_FINAL_READ, UST_P_READ):
        m.stage = UST_P_F4
        m.stage_ms = e.now_ms


def urm_commit_due(m: UrmMachine, e: UrmEnv) -> bool:
    return m.commit_owed and (not m.commit_failed or elapsed_ms(e.now_ms, m.commit_fail_ms) >= K.kF4RetryTickS * 1000)


def urm_after_f4(m: UrmMachine, e: UrmEnv) -> None:
    if m.stage == UST_IDLE:
        return
    if m.f4.state == F.F4_UNCONFIRMED and not m.f4_unconfirmed_recorded:
        m.f4_unconfirmed_recorded = True
        m.rec.state = RS["BLOCKED"]
        m.rec.result = RE["BLOCKED_PROTECT_UNCONFIRMED"]
        m.rec.fault_code = R["R_F4_UNCONFIRMED"]
        m.rec.f4_slots = m.f4.episode_slots & 0x3F
        _seal(m)
        m.commit_owed = True
    elif m.f4.state == F.F4_VERIFIED and not F.f4_pending(m.f4):
        if m.f4_unconfirmed_recorded:
            m.f4_unconfirmed_recorded = False
            if m.rec.state == RS["BLOCKED"] and m.rec.result == RE["BLOCKED_PROTECT_UNCONFIRMED"]:
                m.rec.state = RS["PREEMPT_REQUIRED"]
                m.rec.result = RE["NONE"]
                m.rec.fault_code = 0
        m.rec.f4_slots = m.f4.episode_slots & 0x3F
        _seal(m)
        m.commit_owed = True


def urm_hold_step(m: UrmMachine, reason: int, e: UrmEnv) -> None:
    if m.holds < 255:
        m.holds += 1
    m.last_hold_reason = reason
    m.stage = UST_R3_WAIT
    m.stage_ms = e.now_ms


def urm_gate_eval(m: UrmMachine, s: UrmStep, e: UrmEnv) -> G.GateOut:
    g = urm_gate_in(s, m.live)
    g.latch_set = urm_latch(m)
    g.f4_pending = F.f4_pending(m.f4)
    g.ct_fresh = e.ct_fresh
    g.bus_quiet = e.bus_free
    g.ownership_ok = e.ownership_ok
    g.import_latest_w = e.import_latest_w
    g.import_mean30_w = e.import_mean30_w
    g.ceiling_latched_w = m.rec.latched_ceiling_w
    # FW5-01: the re-tick of a slot that is NOT running (tickable now) cannot stop the battery: its discharge is not counted
    if s.raise_kind == G.RK_RETICK_SOURCE and 1 <= s.slot <= 6 and (e.tickable_mask >> (s.slot - 1)) & 1:
        g.discharge_rule = G.DR_NEVER
        # FW6-01: ... and it cannot start the charger now either: the planned charge is not judged against the house load of this moment (only when the inverter's own clock was read too)
        g.idle_slot = e.clock_view_ok
        # FW8-01: ... and its discharge is not counted (nor the planned charge left out) only while the cache shows the saved profile's times (a cache that is behind leaves the rule of any other slot: the whole old test)
        if not e.times_view_ok:
            g.discharge_rule = G.DR_BY_KIND
            g.idle_slot = False
    # FW4-02: the battery discharge that stops when this step starts or resumes charging (or raises a floor) is import afterwards; an unknown reading holds the step (FW5-09: ONE composition)
    return G.gate_decide(G.gate_with_battery(g, e.batt_ok, e.batt_discharge_w))


def urm_step(m: UrmMachine, e: UrmEnv) -> UrmAction:
    a = UrmAction()
    if (m.stage == UST_R3_BEGIN or (m.stage == UST_R3_WRITE and m.commit_owed)) and m.r3_started and elapsed_ms(e.now_ms, m.r3_start_ms) >= m.r3_bound_s * 1000:
        urm_finish(m, RE["BLOCKED_APPLY_FAILED"], R["R_URM_RESTORE_STEP_HELD"], e)
        return UrmAction(UA_WAIT)
    if urm_commit_due(m, e):
        return UrmAction(UA_COMMIT)
    if F.f4_pending(m.f4):
        fa = F.f4_step(m.f4, e.now_ms, e.bus_free)
        if fa.kind == F.FA_READ:
            return UrmAction(UA_F4_READ)
        if fa.kind == F.FA_WRITE:
            return UrmAction(UA_F4_WRITE, fa.reg, fa.value)
        return UrmAction(UA_WAIT)
    st = m.stage
    if st == UST_COMMIT0:
        m.stage = UST_P_READ if m.deferred_f4 else UST_P_F4
        m.stage_ms = e.now_ms
        return UrmAction(UA_WAIT)
    if st in (UST_P_READ, UST_P_LOWER_READ, UST_FINAL_READ, UST_R3_READ, UST_R3_CONFIRM):
        if st == UST_R3_READ and e.grid_lost:
            return UrmAction(UA_WAIT)
        if st == UST_P_LOWER_READ and not urm_profile_valid(e):
            m.stage = UST_TERMINATE
            return UrmAction(UA_WAIT)
        return UrmAction(UA_READ_FULL) if e.bus_free else UrmAction(UA_WAIT)
    if st == UST_P_F4:
        if m.settle_hold and m.rec.state in (RS["LATCHED_COMPLETE"], RS["BLOCKED"]):
            m.settle_hold = False
            # FW4-01: an F4 run in a terminal HOLD that cleared a Grid bit undoes a verified result: classify it again from one fresh read (see ecco_urm.h)
            if m.f4.run_slots != 0 and m.rec.result in (RE["APPLIED_VERIFIED"], RE["ALREADY_AT_PROFILE"]) and urm_profile_valid(e):
                m.final_fails = 0
                m.hold_reclass += 1
                m.stage = UST_FINAL_READ
            else:
                m.stage = UST_HOLD
        else:
            m.settle_hold = False
            m.stage = UST_P_LOWER_READ
            m.lower_tries = 0
        m.stage_ms = e.now_ms
        return UrmAction(UA_WAIT)
    if st in (UST_P_LOWER_WRITE, UST_R3_WRITE):
        if not e.bus_free:
            return UrmAction(UA_WAIT)
        if st == UST_R3_WRITE and m.commit_owed:
            return UrmAction(UA_WAIT)
        if st == UST_R3_WRITE and m.step.gated and e.grid_lost:
            urm_hold_step(m, R["R_RAISE_CT_UNTRUSTED"], e)
            return UrmAction(UA_WAIT)
        if st == UST_R3_WRITE and m.step.gated:
            if m.step.raise_kind == G.RK_RETICK_SOURCE and ((e.tickable_mask >> (m.step.slot - 1)) & 1) == 0:
                urm_hold_step(m, R["R_BASELINE_TICK_HELD"], e)
                return UrmAction(UA_WAIT)
            o = urm_gate_eval(m, m.step, e)
            if o.decision not in (G.GD_ALLOW, G.GD_SIZED):
                urm_hold_step(m, o.reason, e)
                return UrmAction(UA_WAIT)
            if m.step.raise_kind == G.RK_RAISE_230:
                m.step.value = o.allowed_a
        return UrmAction(UA_WRITE, m.step.reg, m.step.value)
    if st == UST_TERMINATE:
        if m.commit_owed:
            return UrmAction(UA_WAIT)
        return UrmAction(UA_TERMINATE)
    if st == UST_R3_BEGIN:
        if m.commit_owed:
            return UrmAction(UA_WAIT)
        m.stage = UST_R3_READ
        m.stage_ms = e.now_ms
        return UrmAction(UA_WAIT)
    if st == UST_R3_WAIT:
        if elapsed_ms(e.now_ms, m.stage_ms) >= urm_backoff_s(m.holds) * 1000:
            m.stage = UST_R3_READ
            return UrmAction(UA_READ_FULL) if e.bus_free else UrmAction(UA_WAIT)
        return UrmAction(UA_WAIT)
    return a


def urm_on_commit(m: UrmMachine, ok: bool, e: UrmEnv) -> None:
    if ok:
        m.commit_owed = False
        m.commit_failed = False
    else:
        m.commit_failed = True
        m.commit_fail_ms = e.now_ms


def urm_on_f4_read(m: UrmMachine, ok: bool, words, e: UrmEnv) -> None:
    F.f4_on_read(m.f4, ok, words, e.now_ms)
    urm_after_f4(m, e)


def urm_on_f4_write(m: UrmMachine, ok: bool, e: UrmEnv) -> None:
    F.f4_on_write(m.f4, ok, e.now_ms)
    urm_after_f4(m, e)


def urm_r3_plan(m: UrmMachine, e: UrmEnv) -> None:
    s = urm_next_step(e.profile, m.live, e.tickable_mask)
    if s.kind not in (US_DONE, US_BLOCKED) and elapsed_ms(e.now_ms, m.r3_start_ms) >= m.r3_bound_s * 1000:
        urm_finish(m, urm_hold_result(m.last_hold_reason), m.last_hold_reason if m.last_hold_reason != 0 else R["R_URM_RESTORE_STEP_HELD"], e)
        return
    if s.kind == US_DONE:
        r = urm_verify_result(e.profile, m.live, m.wrote_any)
        if r == RE["NONE"]:
            urm_finish(m, RE["BLOCKED_APPLY_FAILED"], R["R_URM_VERIFY_FAILED"], e)
        else:
            urm_finish(m, r, 0, e)
        return
    if s.kind == US_BLOCKED:
        urm_finish(m, s.result, s.reason, e)
        return
    if s.kind == US_HELD:
        urm_hold_step(m, s.reason, e)
        return
    m.step = s
    if s.gated:
        o = urm_gate_eval(m, s, e)
        if o.decision not in (G.GD_ALLOW, G.GD_SIZED):
            urm_hold_step(m, o.reason, e)
            return
        if s.raise_kind == G.RK_RAISE_230:
            m.step.value = o.allowed_a
    m.stage = UST_R3_WRITE
    m.stage_ms = e.now_ms


def urm_from_capture(m: UrmMachine, e: UrmEnv) -> bool:
    import copy
    s = copy.deepcopy(m.rec)
    s.from_244 = m.live.r244
    for i in range(kSlotCount):
        s.from_256_261[i] = m.live.power[i]
        s.from_268_279[i] = m.live.target[i]
        s.from_268_279[6 + i] = m.live.source[i]
    s.from_230 = m.live.r230
    s.from_232 = m.live.r232
    s.profile_generation = e.profile.generation
    s.profile_binding = e.profile.binding
    s.flags = s.flags | K.kFlagApplyCommitted
    s.state = RS["APPLY_IN_PROGRESS"]
    s.result = RE["NONE"]
    s.apply_attempts = 0
    s.verify_mismatches = 0
    s.last_step = 0
    s.last_step_reg = 0
    s.last_step_readback = 0
    s.fault_code = 0
    s.held_back_mask = 0
    if not P.recovery_v2_from_domain_valid(s):
        return False
    m.rec = P.seal_recovery_v2(s)
    return True


def urm_lower_decide(m: UrmMachine, e: UrmEnv) -> None:
    if not urm_profile_valid(e):
        m.stage = UST_TERMINATE
        return
    s = urm_restrictive_step(e.profile, m.live, False, False)
    if s.kind == US_WRITE and m.lower_tries < 6:
        m.lower_tries += 1
        m.step = s
        m.stage = UST_P_LOWER_WRITE
    else:
        m.stage = UST_TERMINATE


def urm_refire_f4(m: UrmMachine, live: UrmLive, e: UrmEnv) -> bool:
    if not m.f4_asked or m.refires >= kF4RefireMax or not urm_any_grid_bit(live):
        return False
    m.refires += 1
    F.f4_trigger(m.f4, m.f4_reason, e.now_ms)
    m.stage = UST_P_F4
    m.stage_ms = e.now_ms
    return True


def urm_on_read(m: UrmMachine, ok: bool, live: UrmLive, e: UrmEnv) -> None:
    st = m.stage
    if st == UST_P_READ:
        if not ok:
            return
        m.live = live.copy()
        m.live_valid = True
        if e.obligation_open or (urm_profile_valid(e) and urm_differs_raising(e.profile, live)):
            F.f4_trigger(m.f4, m.f4_reason, e.now_ms)
            m.f4_asked = True
            m.stage = UST_P_F4
            m.stage_ms = e.now_ms
            return
        urm_lower_decide(m, e)
        return
    if st == UST_P_LOWER_READ:
        if not ok:
            return
        m.live = live.copy()
        m.live_valid = True
        if urm_refire_f4(m, live, e):
            return
        urm_lower_decide(m, e)
        return
    if st == UST_FINAL_READ:
        if not ok:
            m.final_fails += 1
            if m.final_fails >= 3:
                urm_finish(m, RE["PREEMPTED_ONLY"], 0, e)
            return
        m.live = live.copy()
        m.live_valid = True
        if urm_refire_f4(m, live, e):
            return
        if urm_profile_valid(e):
            r = urm_protect_only_result(e.profile, live)
            fault = R["R_URM_PROTECT_ONLY_HOLD"] if r == RE["PROTECTED_ONLY_BLOCKED_RAISE"] else R["R_URM_RESTORE_STEP_HELD"] if r == RE["PROTECTED_PARTIAL"] else 0
            urm_finish(m, r, fault, e)
            if r in (RE["ALREADY_AT_PROFILE"], RE["PROTECTED_COMPLETE"]) and not m.wrote_lower and not m.wrote_any and not m.terminated_any and m.f4.episode_slots == 0:
                urm_end_episode(m, r, e)
        elif e.profile_class == PC_NOT_CAPTURED:
            urm_finish(m, RE["PREEMPTED_NO_PROFILE"], 0, e)
        else:
            urm_finish(m, RE["BLOCKED_PROFILE_UNAVAILABLE"], R["R_START_PROFILE_NOT_VALID"], e)
        return
    if st == UST_R3_READ:
        if not ok:
            urm_hold_step(m, 0, e)
            return
        m.live = live.copy()
        m.live_valid = True
        if not m.r3_started:
            m.r3_started = True
            m.r3_start_ms = e.now_ms
            m.r3_bound_s = urm_r3_bound_s(e.secs_to_slot_end)
        if m.rec.state != RS["APPLY_IN_PROGRESS"]:
            if not urm_profile_valid(e):
                urm_finish(m, RE["BLOCKED_PROFILE_UNAVAILABLE"], R["R_START_PROFILE_NOT_VALID"], e)
                return
            if not urm_live_in_domain(live) or not urm_from_capture(m, e):
                urm_finish(m, RE["BLOCKED_LIVE_OUT_OF_DOMAIN"], R["R_URM_RESTORE_STEP_HELD"], e)
                return
            m.commit_owed = True
            m.stage = UST_R3_BEGIN
            m.stage_ms = e.now_ms
            return
        if m.resuming:
            m.resuming = False
            if (not urm_profile_valid(e) or e.profile.generation != m.rec.profile_generation or e.profile.binding != m.rec.profile_binding
                    or not urm_resume_allowed(e.profile, m.rec, live)):
                urm_finish(m, RE["BLOCKED_MARKER_DIVERGENCE"], R["R_UNEXPLAINED_CHANGE"], e)
                return
        urm_r3_plan(m, e)
        return
    if st == UST_R3_CONFIRM:
        if not ok:
            urm_hold_step(m, 0, e)
            return
        m.live = live.copy()
        m.live_valid = True
        reg = m.step.reg
        got = 0
        if reg == kRegCurrent:
            got = live.r230
        elif reg == kRegExportMode:
            got = live.r244
        elif kRegPowerFirst <= reg < kRegPowerFirst + kSlotCount:
            got = live.power[reg - kRegPowerFirst]
        elif kRegTargetFirst <= reg < kRegTargetFirst + kSlotCount:
            got = live.target[reg - kRegTargetFirst]
        elif kRegSourceFirst <= reg <= K.kRegSourceLast:
            got = live.source[reg - kRegSourceFirst]
        if got == m.step.value:
            m.wrote_any = True
            m.mismatch = 0
            m.holds = 0
            m.last_hold_reason = 0
            m.rec.last_step = m.step.index
            m.rec.last_step_reg = m.step.reg
            m.rec.last_step_readback = got
            if m.rec.apply_attempts < 255:
                m.rec.apply_attempts += 1
            _seal(m)
            m.commit_owed = True
            if m.step.gated:
                m.raises += 1
                m.last_raise_ms = e.now_ms
            urm_r3_plan(m, e)
            return
        if m.rec.verify_mismatches < 255:
            m.rec.verify_mismatches += 1
        m.mismatch += 1
        _seal(m)
        if m.mismatch >= 2:
            urm_finish(m, RE["BLOCKED_APPLY_FAILED"], R["R_URM_VERIFY_FAILED"], e)
            return
        urm_r3_plan(m, e)
        return


def urm_on_write(m: UrmMachine, ok: bool, e: UrmEnv) -> None:
    if m.stage == UST_P_LOWER_WRITE:
        if ok:
            m.wrote_lower = True
        m.stage = UST_P_LOWER_READ
        return
    if m.stage == UST_R3_WRITE:
        if not ok:
            if m.rec.apply_attempts < 255:
                m.rec.apply_attempts += 1
            _seal(m)
            urm_hold_step(m, 0, e)
            return
        m.stage = UST_R3_CONFIRM


def urm_on_terminated(m: UrmMachine, any_changed: bool, e: UrmEnv) -> None:
    if m.stage != UST_TERMINATE:
        return
    if any_changed:
        m.terminated_any = True
    if m.durable_lost or not urm_profile_valid(e):
        m.stage = UST_FINAL_READ
    elif m.mode == MODE_FULL:
        m.stage = UST_R3_READ
    else:
        m.stage = UST_FINAL_READ
    m.stage_ms = e.now_ms


def _lost_record(e: UrmEnv, result: int, fault: int) -> P.RecoveryRecordV2:
    s = P.RecoveryRecordV2(magic=P.RECOVERY_V2_MAGIC, schema=P.RECOVERY_V2_SCHEMA, size=P.RECOVERY_V2_SIZE, state=RS["BLOCKED"], reason=RR["BOOT_OPEN_OBLIGATION"],
                           result=result, fault_code=fault, latched_ceiling_w=K.effective_ceiling_w(e.ceiling_latched_w))
    return P.seal_recovery_v2(s)


def urm_boot(m: UrmMachine, rec_load: int, rec: P.RecoveryRecordV2, obligation_open: bool, e: UrmEnv) -> None:
    m.f4 = F.F4Run()
    m.stage = UST_IDLE
    m.durable_lost = False
    m.commit_owed = False
    m.commit_failed = False
    m.resuming = False
    m.live_valid = False
    m.holds = 0
    m.f4_asked = False
    m.refires = 0
    if rec_load == P.LOAD_ABSENT:
        m.rec = P.recovery_v2_clear_record(0, 0)
        if obligation_open:
            urm_trigger(m, F4R["BOOT_OPEN_OBLIGATION"], RR["BOOT_OPEN_OBLIGATION"], e)
        return
    if rec_load in (P.LOAD_READ_ERROR, P.LOAD_STORAGE_UNAVAILABLE):
        m.durable_lost = True
        m.rec = _lost_record(e, RE["DURABLE_LOST"], R["R_URM_RESTORE_STEP_HELD"])
        m.stage = UST_HOLD
        m.stage_ms = e.now_ms
        if obligation_open:
            F.f4_trigger(m.f4, F4R["BOOT_OPEN_OBLIGATION"], e.now_ms)
            m.f4_asked = True
        return
    bad = rec_load == P.LOAD_WRONG_SIZE or P.recovery_v2_defect(rec) != P.RV2_DEFECT_NONE
    if bad:
        m.rec = _lost_record(e, RE["BLOCKED_MARKER_DIVERGENCE"], R["R_UNEXPLAINED_CHANGE"])
        m.commit_owed = True
        F.f4_trigger(m.f4, F4R["BOOT_OPEN_OBLIGATION"], e.now_ms)
        m.f4_asked = True
        m.settle_hold = True
        m.stage = UST_P_F4
        m.stage_ms = e.now_ms
        return
    import copy
    m.rec = copy.deepcopy(rec)
    if rec.state == RS["CLEAR"]:
        if obligation_open:
            urm_trigger(m, F4R["BOOT_OPEN_OBLIGATION"], RR["BOOT_OPEN_OBLIGATION"], e)
        return
    m.f4.episode_slots = rec.f4_slots & 0x3F
    m.f4_reason = F4R["BOOT_OPEN_OBLIGATION"]
    F.f4_trigger(m.f4, F4R["BOOT_OPEN_OBLIGATION"], e.now_ms)
    m.f4_asked = True
    m.stage_ms = e.now_ms
    m.settle_hold = rec.state in (RS["LATCHED_COMPLETE"], RS["BLOCKED"])
    m.wrote_any = (rec.flags & K.kFlagApplyCommitted) != 0
    m.stage = UST_P_F4
    if rec.state == RS["APPLY_IN_PROGRESS"]:
        m.resuming = True


def urm_owner_restore(m: UrmMachine, e: UrmEnv) -> int:
    if m.durable_lost:
        return URF_DURABLE_LOST
    if m.stage != UST_HOLD:
        return URF_NOT_TERMINAL
    if not urm_profile_valid(e):
        return URF_NO_PROFILE
    if F.f4_pending(m.f4):
        return URF_F4_PENDING
    m.rec.state = RS["PREEMPT_REQUIRED"]
    m.rec.result = RE["NONE"]
    m.rec.reason = RR["OWNER_RESTORE"]
    m.rec.fault_code = 0
    m.rec.held_back_mask = 0
    _seal(m)
    m.commit_owed = True
    m.r3_started = False
    m.resuming = False  # FW4-12
    m.holds = 0
    m.mismatch = 0
    m.last_hold_reason = 0
    m.stage = UST_R3_READ
    m.stage_ms = e.now_ms
    return URF_OK


def urm_owner_reactivate(m: UrmMachine, e: UrmEnv) -> int:
    if m.durable_lost:
        return URF_DURABLE_LOST
    if m.stage != UST_HOLD:
        return URF_NOT_TERMINAL
    if not e.ready:
        return URF_NOT_READY
    if F.f4_pending(m.f4):
        return URF_F4_PENDING
    urm_end_episode(m, m.rec.result, e)
    return URF_OK


def urm_owner_accept(m: UrmMachine, e: UrmEnv) -> int:
    if m.durable_lost:
        return URF_DURABLE_LOST
    if m.stage != UST_HOLD:
        return URF_NOT_TERMINAL
    if not e.attest:
        return URF_NO_ATTEST
    if F.f4_pending(m.f4):
        return URF_F4_PENDING
    urm_end_episode(m, RE["ACCEPTED_BY_OWNER"], e)
    return URF_OK


def urm_set_mode(m: UrmMachine, mode: int) -> None:
    if mode in (MODE_PROTECT_ONLY, MODE_FULL):
        m.mode = mode
        # the owner switching to PROTECT_ONLY stops an AUTOMATIC restore (the owner's own RESTORE_PROFILE run goes on)
        if mode == MODE_PROTECT_ONLY and UST_R3_READ <= m.stage <= UST_R3_WAIT and m.rec.reason != RR["OWNER_RESTORE"]:
            m.stage = UST_FINAL_READ
            m.r3_started = False
            m.final_fails = 0


def urm_durable_restored(m: UrmMachine, e: UrmEnv) -> None:
    if not m.durable_lost:
        return
    m.durable_lost = False
    m.rec = P.recovery_v2_clear_record(m.rec.event_seq, m.rec.unexplained_changes)
    m.commit_owed = True
    F.f4_clear_latch(m.f4)
    m.stage = UST_IDLE
    m.stage_ms = e.now_ms


def urm_note_unexplained(m: UrmMachine) -> None:
    if m.rec.unexplained_changes < 65535:
        m.rec.unexplained_changes += 1
    _seal(m)
    m.commit_owed = True


def urm_snapshot(m: UrmMachine) -> list:
    """The numbers the host harness prints after every command (same order)."""
    f = m.f4
    return [m.stage, int(m.durable_lost), int(m.commit_owed), int(m.commit_failed), m.holds, m.last_hold_reason, m.mismatch, m.lower_tries, m.final_fails, int(m.r3_started),
            int(m.resuming), int(m.wrote_any), int(m.wrote_lower), int(m.terminated_any), m.raises, int(m.settle_hold), int(m.deferred_f4), int(m.f4_unconfirmed_recorded),
            m.mode, int(urm_latch(m)), urm_published_state(m), int(m.ring_ready), *m.ring.key(), f.phase, f.state, f.reason, f.attempts, f.write_index, int(f.latch_ram),
            f.episode_slots, f.runs, f.unconfirmed, m.step.reg, m.step.value, m.step.index, m.rec.state, m.rec.result, m.rec.reason, m.rec.event_seq, m.rec.f4_slots,
            m.rec.fault_code, m.rec.held_back_mask, m.rec.last_step, m.rec.apply_attempts, m.rec.verify_mismatches, m.rec.flags, m.rec.latched_ceiling_w,
            m.rec.unexplained_changes, m.rec.profile_generation, m.rec.mode_at_event, P.recovery_v2_defect(m.rec), int(m.f4_asked), m.refires]
