"""ECCO R1: the safe-release gate T_cur, the protection-data trust rule, the post-raise watch and the dead-man edge: the Python mirror.

The executable specification of firmware/include/ecco_safe_release.h: same names, same integer arithmetic, same fail-closed defaults.
registry/tests/test_safe_release_core.py replays the golden vectors (registry/tests/fixtures/ecco_gate_vectors.json) through this model AND through the
C++ header (host harness) and requires identical answers, then runs the property tests on the C++ answers.

Pure Python 3, standard library only. Contract: ecco-contract/1 1.0.0, R1_CONTRACT sections 4.4 and 5.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import ecco_r1_contract as K
from ecco_r1_contract import (  # noqa: F401  (re-exported: the mirror and the model share one vocabulary)
    CT_STATE, GATE_DECISION, PROTECTION_RESPONSE, elapsed_ms, charger_ac_w, effective_ceiling_w, kGateMarginW, kPostRaiseWatchS, kPostRaiseCycles,
    kGridPlausibleW, kCtFreshNewestMaxS, kCtFreshPairMaxS, kCtUntrustedAgeS, kCtFrozenS, kProtectGraceS, kSupervisionSuspectMs, kSupervisionLostMs,
    kReasonNone, kReasonBusBusy, kReasonForeign, kChargerPlateauW,
)

# the numbers of the header's enumerators
GD_NONE, GD_ALLOW, GD_SIZED, GD_HOLD, GD_REFUSE = range(5)
CT_FRESH, CT_AGING, CT_STALE, CT_IMPLAUSIBLE, CT_FROZEN, CT_UNKNOWN = range(6)
PR_NONE, PR_RAISES_BLOCKED, PR_STEPPED_DOWN, PR_F4_PENDING, PR_F4_DONE = range(5)
F4_NONE, F4_PENDING, F4_VERIFIED, F4_UNCONFIRMED = range(4)
RK_RAISE_230, RK_RETICK_SOURCE, RK_RAISE_POWER, RK_RAISE_TARGET_GRID, RK_RAISE_TARGET_FLOOR = range(5)
WA_NONE, WA_STEP_DOWN, WA_F4 = range(3)
SUP_STARTUP, SUP_SUPERVISED, SUP_SUSPECT, SUP_LOST = range(4)
R_F4_LATCHED = K.REASON_R1_BY_NAME["R_F4_LATCHED"]
R_RAISE_NO_HEADROOM = K.REASON_R1_BY_NAME["R_RAISE_NO_HEADROOM"]
R_RAISE_CT_UNTRUSTED = K.REASON_R1_BY_NAME["R_RAISE_CT_UNTRUSTED"]
kStepA = 5
kMaxCurrentA = 185


def raise_counts_discharge(kind: int) -> bool:
    """FW4-02: the raise kinds that start or resume grid charging, or raise a discharge floor: the battery stops discharging, so its discharge is import afterwards (the caller adds the fresh measured discharge)."""
    return kind in (RK_RETICK_SOURCE, RK_RAISE_TARGET_GRID, RK_RAISE_TARGET_FLOOR)


# FW5-01 / FW5-06: whether the caller adds the battery discharge for THIS step is not a function of the kind alone (see the header): DR_NEVER for the re-tick of a slot that is not running now (a tickable slot),
# DR_ALWAYS for the Dump end, DR_BY_KIND (FW4's rule) otherwise; a value that is not known counts (the safe direction).
DR_BY_KIND, DR_NEVER, DR_ALWAYS = range(3)


def delta_ac_w(kind: int, live_a: int, target_a: int, power_old_w: int, power_new_w: int, grid_active: bool) -> int:
    if kind == RK_RAISE_230:
        return max(0, charger_ac_w(target_a) - charger_ac_w(live_a)) if grid_active else 0
    if kind == RK_RETICK_SOURCE:
        return charger_ac_w(live_a)
    if kind == RK_RAISE_POWER:
        if not grid_active:
            return 0
        ac = charger_ac_w(live_a)
        return max(0, min(power_new_w, ac) - min(power_old_w, ac))
    if kind == RK_RAISE_TARGET_GRID:
        return charger_ac_w(live_a) if grid_active else 0
    if kind == RK_RAISE_TARGET_FLOOR:
        return 0
    return kChargerPlateauW


def import_estimate_w(mean30_w: int, latest_w: int) -> int:
    return max(mean30_w, latest_w)


def gate_headroom_w(est_w: int, latched_w: int) -> int:
    return effective_ceiling_w(latched_w) - (est_w + kGateMarginW)


def safe_current_a(est_w: int, latched_w: int, live_a: int, target_a: int) -> int:
    top = target_a - target_a % kStepA
    if top > kMaxCurrentA:
        top = kMaxCurrentA
    i = top
    while i >= kStepA:
        if est_w + (charger_ac_w(i) - charger_ac_w(live_a)) + kGateMarginW <= effective_ceiling_w(latched_w):
            return i
        i -= kStepA
    return 0


@dataclass
class GateIn:
    kind: int = RK_RAISE_230
    discharge_rule: int = DR_BY_KIND
    idle_slot: bool = False  # FW6-01: the re-tick of a slot that cannot start charging now (see the header): the planned charge is not added, the house import is judged alone; ignored for every other kind
    live_a: int = 0
    target_a: int = 0
    power_old_w: int = 0
    power_new_w: int = 0
    grid_active: bool = False
    latch_set: bool = False
    latch_exempt: bool = False
    f4_pending: bool = False
    ct_fresh: bool = False
    bus_quiet: bool = False
    ownership_ok: bool = False
    import_latest_w: int = 0
    import_mean30_w: int = 0
    ceiling_latched_w: int = 0


def gate_counts_discharge(g: GateIn) -> bool:
    """The discharge rule of one gate input: the callers add the fresh measured discharge to the import estimate when this is true, and hold the step when the reading is not known."""
    if g.discharge_rule == DR_NEVER:
        return False
    if g.discharge_rule == DR_BY_KIND:
        return raise_counts_discharge(g.kind)
    return True


def gate_with_battery(g: GateIn, batt_ok: bool, discharge_w: int) -> GateIn:
    """FW5-09 (F7): the ONE composition of the discharge rule with the gate's input (the callers hold the battery facts; the gate itself never adds the battery): the fresh measured discharge is added to the mean AND the
    latest sample for a step that counts it, and a reading that is not known holds the step (ct_fresh false). Returns a new input."""
    g = replace(g)
    if gate_counts_discharge(g):
        if not batt_ok:
            g.ct_fresh = False
        else:
            g.import_latest_w += discharge_w
            g.import_mean30_w += discharge_w
    return g


@dataclass
class GateOut:
    decision: int = GD_REFUSE
    reason: int = R_RAISE_CT_UNTRUSTED
    allowed_a: int = 0
    estimate_w: int = 0
    headroom_w: int = 0
    headroom_valid: bool = False
    safe_a: int = 0


def gate_decide(g: GateIn) -> GateOut:
    o = GateOut()
    if g.kind == RK_RAISE_230 and g.target_a != 0 and g.target_a <= g.live_a:
        return replace(o, decision=GD_ALLOW, reason=kReasonNone, allowed_a=g.target_a)
    if g.f4_pending or (g.latch_set and not g.latch_exempt):
        return replace(o, decision=GD_REFUSE, reason=R_F4_LATCHED, allowed_a=g.live_a)
    if not g.ownership_ok:
        return replace(o, decision=GD_REFUSE, reason=kReasonForeign, allowed_a=g.live_a)
    if not g.ct_fresh:
        return replace(o, decision=GD_HOLD, reason=R_RAISE_CT_UNTRUSTED, allowed_a=g.live_a)
    if not g.bus_quiet:
        return replace(o, decision=GD_HOLD, reason=kReasonBusBusy, allowed_a=g.live_a)
    est = import_estimate_w(g.import_mean30_w, g.import_latest_w)
    cap = effective_ceiling_w(g.ceiling_latched_w)
    o.estimate_w = est
    o.headroom_w = cap - (est + kGateMarginW)
    o.headroom_valid = True
    o.safe_a = safe_current_a(est, g.ceiling_latched_w, g.live_a, kMaxCurrentA if g.target_a == 0 else g.target_a)
    if g.kind == RK_RAISE_230:
        top = g.target_a - g.target_a % kStepA
        if top > kMaxCurrentA:
            top = kMaxCurrentA
        i = top
        while i > g.live_a:
            d = delta_ac_w(RK_RAISE_230, g.live_a, i, 0, 0, g.grid_active)
            if est + d + kGateMarginW <= cap:
                full = i == g.target_a
                return replace(o, decision=GD_ALLOW if full else GD_SIZED, reason=kReasonNone if full else R_RAISE_NO_HEADROOM, allowed_a=i)
            i -= kStepA
        return replace(o, decision=GD_HOLD, reason=R_RAISE_NO_HEADROOM, allowed_a=g.live_a)
    d = 0 if (g.idle_slot and g.kind == RK_RETICK_SOURCE) else delta_ac_w(g.kind, g.live_a, g.target_a, g.power_old_w, g.power_new_w, g.grid_active)
    if est + d + kGateMarginW <= cap:
        return replace(o, decision=GD_ALLOW, reason=kReasonNone, allowed_a=g.live_a)
    return replace(o, decision=GD_HOLD, reason=R_RAISE_NO_HEADROOM, allowed_a=g.live_a)


# ---------------------------------------------------------------------------------------------------------------------
# post-raise watch
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class PostRaiseWatch:
    active: bool = False
    start_ms: int = 0
    f4_cycles: int = 0


def watch_on_raise(w: PostRaiseWatch, now_ms: int) -> None:
    w.active = True
    w.start_ms = now_ms


def watch_active(w: PostRaiseWatch, now_ms: int) -> bool:
    return w.active and elapsed_ms(now_ms, w.start_ms) < kPostRaiseWatchS * 1000


def watch_expire(w: PostRaiseWatch, now_ms: int) -> None:
    if w.active and not watch_active(w, now_ms):
        w.active = False
        w.f4_cycles = 0


def watch_decide(w: PostRaiseWatch, now_ms: int, breach: bool, at_floor: bool) -> int:
    watch_expire(w, now_ms)
    if not w.active or not breach:
        return WA_NONE
    if not at_floor:
        return WA_STEP_DOWN
    if w.f4_cycles < kPostRaiseCycles:
        w.f4_cycles += 1
        return WA_F4
    return WA_NONE


# ---------------------------------------------------------------------------------------------------------------------
# CT trust
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class CtTrust:
    have: bool = False
    have_prev: bool = False
    last_ms: int = 0
    prev_ms: int = 0
    last_w: int = 0
    same_since_ms: int = 0
    last_plausible: bool = True
    prev_plausible: bool = True
    implausible_run: int = 0


def ct_plausible(w: int) -> bool:
    return -kGridPlausibleW < w < kGridPlausibleW


def ct_observe(c: CtTrust, now_ms: int, w: int) -> None:
    c.have_prev = c.have
    c.prev_ms = c.last_ms
    c.prev_plausible = c.last_plausible
    if not c.have or w != c.last_w:
        c.same_since_ms = now_ms
    c.last_ms = now_ms
    c.last_w = w
    c.last_plausible = ct_plausible(w)
    c.implausible_run = 0 if c.last_plausible else min(255, c.implausible_run + 1)
    c.have = True


def ct_classify(c: CtTrust, now_ms: int, charge_open: bool) -> int:
    age = elapsed_ms(now_ms, c.last_ms) if c.have else now_ms
    if not c.have:
        return CT_STALE if age > kCtUntrustedAgeS * 1000 else CT_UNKNOWN
    if age > kCtUntrustedAgeS * 1000:
        return CT_STALE
    if c.implausible_run >= 2:
        return CT_IMPLAUSIBLE
    if charge_open and elapsed_ms(now_ms, c.same_since_ms) >= kCtFrozenS * 1000:
        return CT_FROZEN
    return CT_FRESH if age <= kCtFreshNewestMaxS * 1000 else CT_AGING


def ct_fresh_for_raise(c: CtTrust, now_ms: int, charge_open: bool) -> bool:
    return (ct_classify(c, now_ms, charge_open) == CT_FRESH and c.have_prev and elapsed_ms(now_ms, c.prev_ms) <= kCtFreshPairMaxS * 1000
            and c.last_plausible and c.prev_plausible)


def import_data_trusted(ct_state: int, telemetry_online: bool, grid_connected_known: bool) -> bool:
    return ct_state in (CT_FRESH, CT_AGING) and telemetry_online and grid_connected_known


def ct_age_s(c: CtTrust, now_ms: int) -> int:
    return elapsed_ms(now_ms, c.last_ms) // 1000 if c.have else 0


# ---------------------------------------------------------------------------------------------------------------------
# protection response
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class ProtectionState:
    onset: bool = False
    onset_ms: int = 0
    f4_requested: bool = False


@dataclass
class ProtectionOut:
    response: int = PR_NONE
    block_raises: bool = False
    step_down: bool = False
    request_f4: bool = False


def protection_tick(s: ProtectionState, obligation_open: bool, untrusted: bool, stepdown_done: bool, f4_state: int, now_ms: int) -> ProtectionOut:
    o = ProtectionOut()
    if not obligation_open:
        s.onset, s.onset_ms, s.f4_requested = False, 0, False
        return o
    if s.f4_requested:
        o.block_raises = True
        o.response = PR_F4_DONE if f4_state == F4_VERIFIED else PR_F4_PENDING
        return o
    if not untrusted:
        s.onset = False
        return o
    if not s.onset:
        s.onset = True
        s.onset_ms = now_ms
    o.block_raises = True
    if elapsed_ms(now_ms, s.onset_ms) >= kProtectGraceS * 1000:
        s.f4_requested = True
        o.request_f4 = True
        o.response = PR_F4_PENDING
        return o
    o.step_down = not stepdown_done
    o.response = PR_STEPPED_DOWN if stepdown_done else PR_RAISES_BLOCKED
    return o


# ---------------------------------------------------------------------------------------------------------------------
# dead man
# ---------------------------------------------------------------------------------------------------------------------
def dead_man_due(armed: bool, latch_set: bool, have_valid: bool, now_ms: int, last_valid_ms: int, boot_origin_ms: int, lost_ms: int) -> bool:
    return armed and not latch_set and elapsed_ms(now_ms, last_valid_ms if have_valid else boot_origin_ms) >= lost_ms


def deadman_remaining_s(armed: bool, have_valid: bool, now_ms: int, last_valid_ms: int, boot_origin_ms: int, lost_ms: int) -> int:
    if not armed:
        return -1
    age = elapsed_ms(now_ms, last_valid_ms if have_valid else boot_origin_ms)
    return 0 if age >= lost_ms else (lost_ms - age + 999) // 1000


def supervision_state(have_valid: bool, age_ms: int) -> int:
    if not have_valid:
        return SUP_LOST if age_ms >= kSupervisionLostMs else SUP_STARTUP
    if age_ms >= kSupervisionLostMs:
        return SUP_LOST
    return SUP_SUSPECT if age_ms >= kSupervisionSuspectMs else SUP_SUPERVISED
