"""ECCO R1: F4 "STOP GRID CHARGING": the Python mirror of firmware/include/ecco_f4.h (same names, same integer arithmetic, same phase machine).

registry/tests/test_f4_core.py drives this model and the C++ header step by step through a simulated inverter with injected faults and requires identical
actions, phases and states at every step. Pure Python 3, standard library only. Contract: ecco-contract/1 1.0.0, R1_CONTRACT 4.3, FW-001..FW-005, SV-001.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import ecco_r1_contract as K
from ecco_r1_contract import elapsed_ms, kF4Attempts, kF4AttemptGapS, kF4BusWaitS, kF4ConfirmGapS, kF4RetryTickS, kRegSourceFirst, kF4ClearMask, kSlotCount

F4_NONE, F4_PENDING, F4_VERIFIED, F4_UNCONFIRMED = range(4)
F4P_IDLE, F4P_WAIT_BUS, F4P_READ_PLAN, F4P_WRITE, F4P_VERIFY1, F4P_GAP, F4P_VERIFY2, F4P_ATTEMPT_WAIT, F4P_RETRY_WAIT = range(9)
FA_NONE, FA_WAIT, FA_READ, FA_WRITE = range(4)
F4R = {name: i for i, name in enumerate(K.F4_REASON)}
F4R_NONE = F4R["NONE"]


def f4_grid_bit(word: int) -> bool:
    return (word & 1) != 0


def f4_plan(words) -> list[tuple[int, int]]:
    return [(kRegSourceFirst + i, words[i] & kF4ClearMask) for i in range(kSlotCount) if f4_grid_bit(words[i])]


def f4_all_clear(words) -> bool:
    return all(not f4_grid_bit(w) for w in words[:kSlotCount])


def f4_slot_mask(words) -> int:
    return sum(1 << i for i in range(kSlotCount) if f4_grid_bit(words[i]))


def planned_owed_mask(cleared_mask: int, profile_grid_mask: int) -> int:
    return cleared_mask & profile_grid_mask


def slot_mask_count(m: int) -> int:
    return sum((m >> i) & 1 for i in range(kSlotCount))


@dataclass
class F4Action:
    kind: int = FA_NONE
    reg: int = 0
    value: int = 0


@dataclass
class F4Run:
    phase: int = F4P_IDLE
    state: int = F4_NONE
    reason: int = F4R_NONE
    attempts: int = 0
    write_index: int = 0
    plan: list = field(default_factory=list)
    phase_ms: int = 0
    first_clear_ms: int = 0
    run_slots: int = 0
    episode_slots: int = 0
    latch_ram: bool = False
    runs: int = 0
    unconfirmed: int = 0


def f4_trigger(r: F4Run, reason: int, now_ms: int) -> bool:
    planned = K.f4_reason_planned(reason)
    if not planned:
        r.latch_ram = True
    if r.phase != F4P_IDLE:
        if not planned and K.f4_reason_planned(r.reason):
            r.reason = reason
        return False
    r.phase = F4P_WAIT_BUS
    r.state = F4_PENDING
    r.reason = reason
    r.attempts = 0
    r.write_index = 0
    r.plan = []
    r.phase_ms = now_ms
    r.run_slots = 0
    r.runs += 1
    return True


def f4_pending(r: F4Run) -> bool:
    return r.phase != F4P_IDLE


def f4_clear_latch(r: F4Run) -> None:
    r.latch_ram = False
    r.episode_slots = 0


def f4_fail(r: F4Run, now_ms: int) -> None:
    if r.attempts < 255:
        r.attempts += 1
    r.phase_ms = now_ms
    if r.state == F4_UNCONFIRMED:
        r.phase = F4P_RETRY_WAIT
    elif r.attempts >= kF4Attempts:
        r.state = F4_UNCONFIRMED
        r.unconfirmed += 1
        r.phase = F4P_RETRY_WAIT
    else:
        r.phase = F4P_ATTEMPT_WAIT


def f4_step(r: F4Run, now_ms: int, bus_free: bool) -> F4Action:
    a = F4Action()
    if r.phase == F4P_WAIT_BUS:
        if bus_free or elapsed_ms(now_ms, r.phase_ms) >= kF4BusWaitS * 1000:
            r.phase, r.phase_ms, a.kind = F4P_READ_PLAN, now_ms, FA_READ
        else:
            a.kind = FA_WAIT
    elif r.phase == F4P_ATTEMPT_WAIT:
        if elapsed_ms(now_ms, r.phase_ms) >= kF4AttemptGapS * 1000:
            r.phase, r.phase_ms, a.kind = F4P_READ_PLAN, now_ms, FA_READ
        else:
            a.kind = FA_WAIT
    elif r.phase == F4P_RETRY_WAIT:
        if elapsed_ms(now_ms, r.phase_ms) >= kF4RetryTickS * 1000:
            r.phase, r.phase_ms, a.kind = F4P_READ_PLAN, now_ms, FA_READ
        else:
            a.kind = FA_WAIT
    elif r.phase in (F4P_READ_PLAN, F4P_VERIFY1):
        a.kind = FA_READ
    elif r.phase == F4P_GAP:
        if elapsed_ms(now_ms, r.first_clear_ms) >= kF4ConfirmGapS * 1000:
            r.phase = F4P_VERIFY2
            a.kind = FA_READ
        else:
            a.kind = FA_WAIT
    elif r.phase == F4P_VERIFY2:
        a.kind = FA_READ
    elif r.phase == F4P_WRITE:
        if r.write_index < len(r.plan):
            a.kind, a.reg, a.value = FA_WRITE, r.plan[r.write_index][0], r.plan[r.write_index][1]
        else:
            r.phase = F4P_VERIFY1
            a.kind = FA_READ
    return a


def f4_on_read(r: F4Run, ok: bool, words, now_ms: int) -> None:
    if r.phase not in (F4P_READ_PLAN, F4P_VERIFY1, F4P_VERIFY2):
        return
    if not ok:
        f4_fail(r, now_ms)
        return
    if r.phase == F4P_READ_PLAN:
        r.plan = f4_plan(words)
        r.write_index = 0
        if not r.plan:
            r.first_clear_ms, r.phase, r.phase_ms = now_ms, F4P_GAP, now_ms
        else:
            m = f4_slot_mask(words)
            r.run_slots |= m
            r.episode_slots |= m
            r.phase, r.phase_ms = F4P_WRITE, now_ms
        return
    if not f4_all_clear(words):
        f4_fail(r, now_ms)
        return
    if r.phase == F4P_VERIFY1:
        r.first_clear_ms, r.phase, r.phase_ms = now_ms, F4P_GAP, now_ms
        return
    if elapsed_ms(now_ms, r.first_clear_ms) < kF4ConfirmGapS * 1000:
        r.first_clear_ms, r.phase, r.phase_ms = now_ms, F4P_GAP, now_ms
        return
    r.state = F4_VERIFIED
    r.phase = F4P_IDLE
    r.attempts = 0
    r.phase_ms = now_ms


def f4_on_write(r: F4Run, ok: bool, now_ms: int) -> None:
    if r.phase != F4P_WRITE:
        return
    if not ok:
        f4_fail(r, now_ms)
        return
    r.write_index += 1
    if r.write_index >= len(r.plan):
        r.phase, r.phase_ms = F4P_VERIFY1, now_ms
