#!/usr/bin/env python3
"""Offline structural invariants over EVERY firmware write path.

No I/O, no hardware, no ESPHome toolchain. Uses tools/analyze_write_surface.py
to parse the firmware into a structured model once, then asserts
properties over all eleven write paths uniformly instead of grepping for
C++ string literals in two of them.

Relationship to registry/tests/test_reg244_proof_harness_logic.py
-----------------------------------------------------------------
That file proved structural facts CAN be asserted offline, and it remains
the deeper check for register 244 specifically. This file is the
breadth complement: it asserts the properties every write path must have,
and - importantly - it RECORDS the places where the live firmware does
not have them, as explicit expected-deviation entries rather than as
silence. A deviation disappearing is a test failure, so nobody can fix
one of these without the test noticing.

What this cannot prove
----------------------
That the firmware compiles, that ESPHome schedules these actions in the
order the source implies, or that the inverter does anything in
particular. It reports structure. See
docs/SAFE_TRANSACTION_ENGINE_AUDIT_2026-09-21.md for what the structure
means.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from analyze_write_surface import (  # noqa: E402
    DEFAULT_FIRMWARE,
    OWNERSHIP_FLAGS,
    analyze,
    conflict_matrix,
    lock_taken_without_check,
    ownership_blind_spots,
    unguarded_write_paths,
    write_surface,
)

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


if not DEFAULT_FIRMWARE.is_file():
    print(f"  FAIL  firmware not found at {DEFAULT_FIRMWARE}")
    sys.exit(1)

result = analyze(DEFAULT_FIRMWARE)
paths = result["paths"]
writers = sorted((p for p in paths if p.kind == "script" and p.writes), key=lambda p: p.name)
by_name = {p.name: p for p in writers}

# ---------------------------------------------------------------------------
# The eleven write paths this firmware has, as of main @ aa492b9. A new
# write path appearing is a safety-relevant event and must not slip in
# unremarked, so the set is pinned.
# ---------------------------------------------------------------------------
EXPECTED_WRITE_PATHS = {
    "write_inverter_rtc",
    "start_free_power_override",
    # 2026-09-22 Free Power firmware hardening: restore_free_power_snapshot
    # is now a thin public wrapper (retry/backoff gate, target 5; durable
    # END-request commit, target 2) that never issues Modbus itself - the
    # actual write/verify body was factored out into
    # restore_free_power_snapshot_dispatch. See that script's own header
    # comment for why calling it directly instead of through the wrapper
    # is documented as unsupported, and for the redundant mutex
    # re-acquisition it performs anyway as defence in depth.
    "restore_free_power_snapshot_dispatch",
    # PR 2 of 3 - Free Power operator recovery: FORCE RESTORE ORIGINAL.
    # free_power_recovery_force_restore (the public wrapper reachable only
    # from the free_power_recovery_execute API action) issues zero Modbus
    # ops itself - see registry/tests/test_free_power_recovery_force_restore.py -
    # so only its dispatch counterpart appears here, exactly like
    # restore_free_power_snapshot / restore_free_power_snapshot_dispatch
    # above.
    "free_power_recovery_force_restore_dispatch",
    "apply_manual_slot1",
    "apply_manual_slot2",
    "apply_manual_slot3",
    "apply_manual_slot4",
    "apply_manual_slot5",
    "apply_manual_slot6",
    "apply_reg244_settings",
    "restore_reg244_snapshot",
    # Manual Dump-to-Grid V1 (2026-09-26) - see docs/DUMP_TO_GRID_V1.md.
    # restore_dump_to_grid_snapshot is a single script (no separate public
    # wrapper/dispatch split like Free Power's) - request_dump_end is a
    # thin durable-annotation helper that itself issues zero Modbus ops, so
    # only the worker it delegates to appears here.
    "start_dump_to_grid_override",
    "restore_dump_to_grid_snapshot",
    # Dump-to-Grid V1.1 closed-loop export controller (2026-09-26): a THIRD
    # writer of {256-261} (never 244) - see docs/DUMP_TO_GRID_V1.md
    # "Closed-loop export controller (V1.1)". Runs from the 15s watchdog
    # while ACTIVE, adjusting the battery discharge ceiling towards a
    # measured grid-export target using the same write/verify/mutex
    # discipline as start_dump_to_grid_override.
    "dump_controller_tick",
    # SG-02 corrupt-lockout export CONTAINMENT (fix/sg02-dump-lockout-containment):
    # a FOURTH Dump writer, of register 244 ONLY (already in Dump's write
    # surface - the register set below is unchanged). Writes the literal
    # value 2 (Zero Export) only when a fresh read shows 244 = 0 under a
    # corrupt/disputed Dump obligation; never 256-261, never durable state.
    # See registry/tests/test_dump_lockout_containment_sg02.py.
    "dump_lockout_containment",
    # gcl1 (Gentle Smart Charging, step S3) - DELIBERATE PIN CHANGE, owner-visible: the register-230 executor `gentle_charge` adds TWO write
    # paths, both a single FC16 of ONE word at register 230 (a fifth and sixth writer of 230 beside Free Power's three; 210, 211 and the TOU
    # table are never written - the register set below is UNCHANGED). gentle_charge_apply is the in-lease change (the Dump V2 write sequence:
    # fresh read of 210, write-ahead evidence commit {V, P}, ownership read of 230, ONE write, exact reread); gentle_charge_restore is the ONE
    # exact write of the original from the durable snapshot. gentle_charge_start writes NOTHING (a read of 210-230 and the durable snapshot) and
    # so is not a write path. See registry/tests/test_gentle_charge_executor.py and registry/tests/_gcl1_scope.py.
    "gentle_charge_apply",
    "gentle_charge_restore",
    # gcs1 (Gentle Smart Charging Phase 3a, owner directive 6 Dec 2026) - DELIBERATE PIN CHANGE, owner-visible: the genuine suspend adds ONE write path,
    # gentle_charge_stop_source: SIX literal one-word writes (registers 274..279, the TOU slots' grid-charge source words, 0 = none, 1 = grid), one per slot,
    # of which only the ONE running slot identified by the dongle itself from a fresh read is ever written; taken only inside a Gentle lease (or to undo what
    # a lease did), with the Gentle and the shared write ownership flags held, a durable 8-byte stop record committed before the write and a reread after it.
    # It never writes register 230 (0 is never written there: whether 0 stops the charger is unknown). The register set below is UNCHANGED (274..279 were
    # already written by the TOU slot writers and Free Power). See registry/tests/test_gentle_charge_executor.py and registry/tests/_gcs1_scope.py.
    "gentle_charge_stop_source",
    # r1fw1 (ECCO R1, the dongle is the sole authority) - DELIBERATE PIN CHANGE, owner-visible: the PUMP `r1_pump` performs whatever the R1 runtime asks, ONE operation per run:
    # F4 STOP GRID CHARGING (single-word clears of the Grid bit of 274..279), the Universal Recovery Manager's lowering and restore steps (230, 244, 256..261, 268..273, 274..279; every
    # raise passes the safe-release gate inside the runtime), the decrease-only protective step-down of 230 and the durable commits of the R1 records. Twenty LITERAL single-register
    # writes, four read shapes the firmware already uses, its own ownership flag r1_op_in_progress, a bounded 3 s wait per step. It is the ONE writer that does not take the shared write
    # mutex and does not check the other writers' flags in its own body: an emergency stop must not queue behind another transaction (the 3 s bus wait is inside the F4 core, the free-bus
    # fact is computed by the 1 s interval from every ownership flag). The register set below is UNCHANGED. See registry/tests/test_r1_firmware_wiring.py and test_r1_runtime.py.
    "r1_pump",
}

# The complete set of registers this firmware can write. This is the
# claim docs/INVERTER_CAPABILITY_REGISTRY.md's "Full write surface"
# section and registry/inverter_capabilities.yaml's header comment both
# make; pinning it here means a future firmware change that widens the
# write surface fails a test instead of silently invalidating both
# documents.
EXPECTED_WRITTEN_REGISTERS = (
    {22, 23, 24}  # RTC
    | {230, 232}  # grid charge current, grid charge enable bit
    | set(range(244, 245))  # Load/Export Mode
    | set(range(250, 262))  # TOU slot start/end times and powers
    | set(range(268, 280))  # TOU slot target SOC and source/mode flags
)

print("[1] The set of write paths is exactly the sixteen that are documented")
check(
    "no write path has appeared or disappeared",
    set(by_name) == EXPECTED_WRITE_PATHS,
    f"unexpected={sorted(set(by_name) - EXPECTED_WRITE_PATHS)} "
    f"missing={sorted(EXPECTED_WRITE_PATHS - set(by_name))}",
)

print("")
print("[2] The full write surface is exactly the documented register set")
actual_registers = set(write_surface(paths))
check(
    "no register outside the documented write surface is ever written",
    actual_registers == EXPECTED_WRITTEN_REGISTERS,
    f"unexpected={sorted(actual_registers - EXPECTED_WRITTEN_REGISTERS)} "
    f"missing={sorted(EXPECTED_WRITTEN_REGISTERS - actual_registers)}",
)
check(
    "register 245 (Export Limit) is never written - no control path exists for it",
    245 not in actual_registers,
)
print("")
print("[2b] Manual Dump-to-Grid V1's forbidden registers are never written")
# docs/DUMP_TO_GRID_V1.md's explicit write-surface contract: 243, 245, 248
# and 250-255 must never be written by ANY path this feature adds. 250-255
# are already written by the pre-existing TOU slot writers (unrelated to
# Dump), so this checks the GLOBAL write surface for 243/245/248
# specifically (245 also re-checked just above) and separately confirms
# neither Dump script's OWN written-register set includes any of them.
for addr in (243, 245, 248):
    check(f"register {addr} is never written by any path at all", addr not in actual_registers)
p = by_name["dump_lockout_containment"]
check(
    "dump_lockout_containment (SG-02): write surface is exactly {244} - never 256-261",
    p.written_addresses == {244},
    f"actual={sorted(p.written_addresses)}",
)
for name in ("start_dump_to_grid_override", "restore_dump_to_grid_snapshot"):
    p = by_name[name]
    check(
        f"{name}: write surface is exactly {{244, 256-261}}",
        p.written_addresses == {244, 256, 257, 258, 259, 260, 261},
        f"actual={sorted(p.written_addresses)}",
    )
    check(
        f"{name}: touches none of the forbidden registers (243, 245, 248, 250-255)",
        not (p.written_addresses & ({243, 245, 248} | set(range(250, 256)))),
    )

print("")
print("[3] Every write path that writes also reads back")
for p in writers:
    if p.name == "write_inverter_rtc":
        # RTC verifies via a separate scheduled read (button.read_inverter_clock,
        # 10s after the write) rather than inline, so it legitimately has
        # no read of its own. Recorded, not silently skipped.
        check(
            f"{p.name}: verified out-of-band by a scheduled read (known deviation)",
            not p.reads,
        )
        continue
    check(f"{p.name}: performs at least one read", bool(p.reads))

print("")
print("[4] Every write path requires an explicit arm switch")
EXPECTED_UNARMED = {
    # RTC correction is deliberately unattended - `automatic_clock_sync`
    # is a standing enable, not a per-write arm. Documented as an
    # intentional difference in docs/RTC_ARCHITECTURE_AUDIT.md.
    "write_inverter_rtc",
    # Restore is the safe direction and must stay reachable without an
    # arm; the firmware comment states this explicitly. (The public
    # restore_free_power_snapshot wrapper gates on a retry/backoff decision
    # instead of an arm switch - see hardening target 5 - and
    # restore_free_power_snapshot_dispatch, which actually writes, inherits
    # the same "no arm, always reachable" property.)
    "restore_free_power_snapshot_dispatch",
    # PR 2 of 3 - Force Restore Original's arm (free_power_recovery_arm) is
    # checked in the WRAPPER (free_power_recovery_force_restore), not in
    # this dispatch script - and by design cannot ALSO be re-checked here:
    # the wrapper's one-shot semantics deliberately turn the arm back OFF
    # (see free_power_recovery_force_restore's own header comment) BEFORE
    # ever calling this dispatch, so by the time this script runs the arm
    # is always already off. Requiring it to still read ON here would be
    # self-contradictory with that one-shot design, not a gap - the real
    # gate this dispatch depends on is free_power_recovery_force_gate_ok,
    # decided entirely by the wrapper.
    "free_power_recovery_force_restore_dispatch",
    # Manual Dump-to-Grid V1 (2026-09-26): same "restore is always the safe
    # direction, no arm required" reasoning as restore_free_power_snapshot_dispatch
    # above.
    "restore_dump_to_grid_snapshot",
    # Dump-to-Grid V1.1 closed-loop controller (2026-09-26): dump_controller_tick
    # is driven entirely by the ACTIVE lease state (dump_active_persisted) and
    # measured grid error - there is no separate arm switch for a routine
    # in-lease ceiling correction, same "always reachable while the
    # governing state permits it" reasoning as the restore paths above.
    "dump_controller_tick",
    # SG-02 containment: a fail-safe action (turns export OFF, never on),
    # driven entirely by the corrupt-lockout state - same "no arm, always
    # reachable while the governing state permits it" reasoning as the
    # restore paths above.
    "dump_lockout_containment",
    # gcl1 (Gentle Smart Charging): the arm (gentle_charge_write_enable) is checked and consumed by gentle_charge_start; the in-lease change is
    # driven by the ACTIVE lease state and the plan (same reasoning as dump_controller_tick) and the restore is the safe direction (same
    # reasoning as the restore paths above): neither can be re-armed per write.
    "gentle_charge_apply",
    "gentle_charge_restore",
    # gcs1: the stop writer acts only inside the lease that gentle_charge_start opened (the arm is consumed there) or to undo what a lease did; like the
    # restore it is the safe direction and cannot be re-armed per write.
    "gentle_charge_stop_source",
    # r1fw1: F4 needs no arm by design (one press, never refused); the recovery manager's steps are driven by the durable episode record and the owner's typed actions (recovery_execute
    # has its own arm), the restore direction is the safe direction and nothing it raises passes without the gate: none of its writes can be armed per write.
    "r1_pump",
}
for p in writers:
    if p.name in EXPECTED_UNARMED:
        check(f"{p.name}: intentionally requires no per-write arm (known deviation)", not p.arms_checked)
    else:
        check(f"{p.name}: checks an arm switch before writing", bool(p.arms_checked))

print("")
print("[5] Every write path acquires the shared write mutex before its first write")
unguarded = {row["script"]: row["reason"] for row in unguarded_write_paths(paths)}
# THE finding. `write_inverter_rtc` writes registers 22-24 without ever
# setting or consulting manual_write_in_progress, so it is outside the
# arbitration every other path participates in. Pinned as a KNOWN,
# documented deviation so that (a) it cannot be forgotten and (b) fixing
# it fails this test, forcing the fix to be acknowledged.
# r1_pump (r1fw1): F4 must not wait for, set or release the shared write mutex (it would stomp or queue behind another transaction): it uses its OWN flag r1_op_in_progress.
KNOWN_UNGUARDED = {"write_inverter_rtc", "r1_pump"}
check(
    "the set of write paths outside the shared mutex is exactly the known one",
    set(unguarded) == KNOWN_UNGUARDED,
    f"actual={sorted(unguarded)} expected={sorted(KNOWN_UNGUARDED)}",
)
for p in writers:
    if p.name in KNOWN_UNGUARDED:
        continue
    acq = p.acquires.get("manual_write_in_progress")
    fw = p.first_write_offset
    check(
        f"{p.name}: sets manual_write_in_progress before its first write",
        acq is not None and fw is not None and acq < fw,
    )

print("")
print("[5b] Every write path that takes the shared mutex first verifies it was free")
# 2026-09-26 adversarial review (M2): unlike check [5] above, this proves
# the script actually GATES on the flag being free before taking it, not
# merely that it sets the flag before its first write - a script could set
# manual_write_in_progress=true unconditionally and still stomp a lock
# another transaction already holds.
lock_without_check = {row["script"]: row["reason"] for row in lock_taken_without_check(paths)}
# Pre-existing, out-of-scope deviations (not part of this review): both
# dispatch scripts are internal workers whose PUBLIC wrapper
# (restore_free_power_snapshot / free_power_recovery_force_restore) already
# gates on !manual_write_in_progress before calling them - the dispatch
# script's own unconditional acquire is documented, deliberate defence in
# depth (see EXPECTED_UNARMED's own comment on
# free_power_recovery_force_restore_dispatch above), not an unreviewed gap.
KNOWN_LOCK_TAKEN_WITHOUT_CHECK = {
    "restore_free_power_snapshot_dispatch",
    "free_power_recovery_force_restore_dispatch",
}
check(
    "the set of scripts that take the mutex without checking it first is exactly the known one",
    set(lock_without_check) == KNOWN_LOCK_TAKEN_WITHOUT_CHECK,
    f"actual={sorted(lock_without_check)} expected={sorted(KNOWN_LOCK_TAKEN_WITHOUT_CHECK)}",
)
check(
    "dump_controller_tick (M2 fix) verifies manual_write_in_progress is free before taking it",
    "dump_controller_tick" not in lock_without_check,
)

print("")
print("[6] Every write path releases every mutex it acquires, on every exit")
for p in writers:
    for flag in sorted(p.acquires):
        check(f"{p.name}: releases {flag}", flag in p.releases)

print("")
print("[7] Ownership blind spots are exactly the ones the audit recorded")
# A write path that never consults an ownership flag cannot defer to the
# transaction holding it. These are the current, real gaps.
blind = {row["script"]: set(row["does_not_check"]) for row in ownership_blind_spots(paths)}
EXPECTED_BLIND = {
    # 2026-09-22 hardening (target 8 / audit finding F1): write_inverter_rtc
    # now re-checks manual_write_in_progress at its own final dispatch
    # point and defers if a hardened transaction owns the bus - see its
    # header comment. It still does not consult
    # correction_in_progress/free_power_operation_in_progress/
    # reg244_apply_in_progress directly (manual_write_in_progress is set by
    # every one of those transactions before their first write, so it is
    # the one flag that actually matters here - see OWNERSHIP_FLAGS'
    # "most-shared first" ordering).
    "write_inverter_rtc": set(OWNERSHIP_FLAGS) - {"manual_write_in_progress"},
    # Free Power never consults the register 244 transaction's own flag, or
    # (2026-09-26) Dump-to-Grid's - in practice both also hold
    # manual_write_in_progress, so the bus is still arbitrated, but the
    # dependency is implicit, not stated.
    "start_free_power_override": {"reg244_apply_in_progress", "dump_operation_in_progress"},
    # restore_free_power_snapshot_dispatch also doesn't re-check
    # correction_in_progress itself (only its public wrapper,
    # restore_free_power_snapshot, does, as part of the same precondition
    # re-check documented on the _dispatch script) - same class of
    # "checked one layer up" gap as reg244_apply_in_progress/
    # dump_operation_in_progress above.
    "restore_free_power_snapshot_dispatch": {"correction_in_progress", "reg244_apply_in_progress", "dump_operation_in_progress", "gentle_operation_in_progress"},
    # PR 2 of 3 - same class of "checked one layer up" gap as
    # restore_free_power_snapshot_dispatch immediately above: these two
    # are checked in free_power_recovery_force_restore's own precondition
    # gate, not re-checked in this dispatch script.
    "free_power_recovery_force_restore_dispatch": {"correction_in_progress", "reg244_apply_in_progress", "dump_operation_in_progress", "gentle_operation_in_progress"},
    # Manual TOU Phase 1 (2026-09-29): the six apply_manual_slotN scripts
    # used to be listed here (they never consulted Free Power's / Dump's
    # in-progress flags or reg244_apply_in_progress, and Free Power's and
    # Dump's PERSISTED ownership was checked only in the button handler).
    # Each script now checks every OWNERSHIP_FLAGS entry in its own
    # admission gate, so none of them has a blind spot any more - see
    # registry/tests/test_manual_tou_phase1_ownership_gates.py.
    "apply_reg244_settings": {"free_power_operation_in_progress", "dump_operation_in_progress"},
    "restore_reg244_snapshot": {"free_power_operation_in_progress", "dump_operation_in_progress", "gentle_operation_in_progress"},
    # Manual Dump-to-Grid V1 (2026-09-26): restore_dump_to_grid_snapshot
    # never consults Free Power's or reg244's own in-progress flags - same
    # "implicit via manual_write_in_progress" class of gap as
    # restore_free_power_snapshot_dispatch above. Unlike every other script
    # here, start_dump_to_grid_override has NO blind spots at all (it
    # explicitly checks every OWNERSHIP_FLAGS entry) and so does not appear
    # in this map.
    "restore_dump_to_grid_snapshot": {"free_power_operation_in_progress", "reg244_apply_in_progress", "gentle_operation_in_progress"},
    # Dump-to-Grid V1.1 closed-loop controller (2026-09-26): same class of
    # gap as restore_dump_to_grid_snapshot above (implicit via
    # manual_write_in_progress, which every one of those transactions sets
    # before its own first write) - but this script DOES check
    # correction_in_progress explicitly, since RTC correction is the one
    # transaction that writes the bus without ever setting
    # manual_write_in_progress (see write_inverter_rtc's own KNOWN_UNGUARDED
    # entry above).
    "dump_controller_tick": {"free_power_operation_in_progress", "reg244_apply_in_progress", "gentle_operation_in_progress"},
    # gcl1 (Gentle Smart Charging): SG-02 containment (a fail-safe that only ever turns export OFF) checks every other transaction's flag but,
    # like the other pre-existing writers above, not the new gentle_operation_in_progress one (the shared mutex arbitrates).
    "dump_lockout_containment": {"gentle_operation_in_progress"},
    # gcl1 (Gentle Smart Charging): the two new writers take gentle_operation_in_progress AND the shared write mutex before their first
    # operation and check manual_write_in_progress and correction_in_progress explicitly (the same class of "implicit via
    # manual_write_in_progress" gap as the Dump scripts for the other three transactions' own flags). The analyzer's OWNERSHIP_FLAGS gained
    # gentle_operation_in_progress, so every EXISTING writer that does not consult it joins its own blind-spot set below (same class of gap
    # as for dump_operation_in_progress: those transactions never consult it directly; the mutex arbitrates, and the START gates of Free Power,
    # Dump, the manual TOU applies and the register 244 proof test the Gentle OBLIGATION flags).
    "gentle_charge_apply": {"free_power_operation_in_progress", "reg244_apply_in_progress", "dump_operation_in_progress"},
    "gentle_charge_restore": {"free_power_operation_in_progress", "reg244_apply_in_progress", "dump_operation_in_progress"},
    # r1fw1: the pump's own body checks no other writer's flag (the free-bus fact comes from the 1 s interval, which checks all six, and the F4 core waits at most 3 s for it): a
    # DELIBERATE, pinned blind spot of all six flags. The other writers do not check r1_op_in_progress yet (the next wiring step routes them through the gate: PENDING).
    # D4h: the pump's R2 terminate branch DECLINES (it retires nothing and does not report) while a Free Power or Dump transaction is on the bus, so it now consults those two flags:
    # the blind spot is the other four (the bus-arbitration flags the F4 core deliberately does not wait for).
    # fixfw2 (F-16, DELIBERATE PIN CHANGE): the terminate branch now also retires an open register 244 proof transaction, so it also DECLINES while that transaction is on the bus and consults reg244_apply_in_progress:
    # the blind spot is the other three.
    "r1_pump": set(OWNERSHIP_FLAGS) - {"free_power_operation_in_progress", "dump_operation_in_progress", "reg244_apply_in_progress"},
    # gcs1: gentle_charge_stop_source has NO blind spot (it checks all six OWNERSHIP_FLAGS entries and the transmit buffer in one gate) and so does not appear here.
}
check(
    "the ownership blind-spot map matches the audit exactly",
    blind == EXPECTED_BLIND,
    f"actual={ {k: sorted(v) for k, v in sorted(blind.items())} }",
)

print("")
print("[8] Free Power ownership is enforced in the button handlers AND (Manual TOU Phase 1) in the TOU write scripts")
# This is a structural fact with a real consequence, so it gets its own
# check rather than a comment: the guard that stops a TOU write during an
# active Free Power override used to live ONLY in the BUTTON handler, not
# in the script, so a script invoked by any other means was not protected.
buttons = {p.name: p for p in paths if p.kind == "button"}
guarded_buttons = [
    name
    for name, b in buttons.items()
    if "free_power_active_persisted" in b.body and "free_power_snapshot_valid" in b.body
]
check(
    "several button handlers carry the Free Power persisted-ownership guard",
    len(guarded_buttons) >= 8,
    f"found {len(guarded_buttons)}: {sorted(guarded_buttons)}",
)
# Manual TOU Phase 1 (2026-09-29) closed the layering gap this section
# used to pin ("apply_manual_slotN itself does NOT check
# free_power_active_persisted"): the script itself now refuses too, so a
# caller that bypasses the button is still protected. The button guard
# stays as a second layer. The gate's exact shape (first action, pure
# conjunction, every term, mutation-tested) is pinned in
# registry/tests/test_manual_tou_phase1_ownership_gates.py.
for n in list(range(1, 7)):
    script = by_name[f"apply_manual_slot{n}"]
    check(
        f"apply_manual_slot{n} itself checks free_power_active_persisted and dump_active_persisted "
        f"(Manual TOU Phase 1 - the button is no longer the only layer)",
        "free_power_active_persisted" in script.body and "dump_active_persisted" in script.body,
    )

print("")
print("[9] Shared registers are declared, and match the capability registry's view")
conflicts = {row["address"]: set(row["writers"]) for row in conflict_matrix(paths)}
# PR 2 of 3 added a NINTH writer of register 232 (free_power_recovery_force_restore_dispatch,
# Phase 1 of Force Restore Original) - was eight before this PR.
check("register 232 is written by all nine TOU/Free Power/Force Restore paths", len(conflicts.get(232, ())) == 9)
check(
    "register 250 is written by both slot 1 and slot 6 (the TOU boundary wrap)",
    conflicts.get(250) == {"apply_manual_slot1", "apply_manual_slot6"},
)
check(
    "register 244 is contended between reg244's own two paths and the three Dump-to-Grid 244 writers "
    "(start, restore, SG-02 containment)",
    conflicts.get(244) == {
        "apply_reg244_settings",
        "restore_reg244_snapshot",
        "start_dump_to_grid_override",
        "restore_dump_to_grid_snapshot",
        "dump_lockout_containment",
        "r1_pump",
    },
    f"{sorted(conflicts.get(244, ()))}",
)
# 2026-09-23: registers 256-261 (TOU Power) joined 268-279 as Free-Power-owned
# (previously only their own TOU slot writer touched them) - see
# registry/tests/test_free_power_tou_power_ownership_2026_09_23.py for the
# behavioural proof; this is the structural write-surface consequence.
# PR 2 of 3 added a FOURTH writer of these same registers
# (free_power_recovery_force_restore_dispatch) - was three before this PR.
# 2026-09-26: Manual Dump-to-Grid V1 added a FIFTH and SIXTH writer of
# 256-261 specifically (its own start/restore paths) - 268-279 are
# unaffected (Dump-to-Grid deliberately does not touch them, see
# docs/DUMP_TO_GRID_V1.md "Why 268-279 is untouched"), so the two ranges'
# contention counts now genuinely differ.
# 2026-09-26 V1.1: the closed-loop controller (dump_controller_tick) added a
# SEVENTH writer of 256-261 only - 244 and 268-279 are unaffected.
for addr in range(256, 262):
    check(
        f"register {addr} is contended between a TOU slot writer, both Free Power paths, Force Restore, and all three Dump-to-Grid paths",
        len(conflicts.get(addr, ())) == 8 and "r1_pump" in conflicts.get(addr, ()),   # r1fw1: the R1 pump is the EIGHTH writer of 256-261
        f"{sorted(conflicts.get(addr, ()))}",
    )
# gcs1: the six source words 274..279 gain the Gentle stop writer as a FIFTH writer each (and only that one, and only the word of its own slot); 268-273 (the floors) stay at four
for addr in range(268, 280):
    check(
        f"register {addr} is contended between a TOU slot writer and both Free Power paths (plus Force Restore)"
        + (" and (gcs1) the Gentle stop writer" if addr >= 274 else "") + " - Dump-to-Grid does not touch it",
        len(conflicts.get(addr, ())) == (6 if addr >= 274 else 5) and ("gentle_charge_stop_source" in conflicts.get(addr, ())) == (addr >= 274) and "r1_pump" in conflicts.get(addr, ()),  # r1fw1: +1 (the R1 pump)
        f"{sorted(conflicts.get(addr, ()))}",
    )
check(
    "the Gentle stop writer writes ONLY the six source words 274..279 (never register 230, 210, 211, 232, 244 or any other TOU word)",
    set(by_name["gentle_charge_stop_source"].written_addresses) == set(range(274, 280)),
    f"{sorted(by_name['gentle_charge_stop_source'].written_addresses)}",
)

print("")
print("[10] Multi-register transactions durably commit a snapshot before writing")
# A path that writes more than one register and cannot be re-derived must
# have somewhere to roll back to. Free Power and Register 244 do. The TOU
# slot writers do NOT - they write five/six registers with no persisted
# pre-write state at all, which is the audit's second-highest finding.
#
# 2026-09-21 durability/sequencing hotfix: "sets the flag, then waits
# >=1000ms" was never a durability proof (a plain global assignment does
# not reach ESPHome's preferences pending-save queue by itself - see
# docs/research/esphome-2026.9.0-durability-modbus-sequencing-audit-2026-09-21.md).
# Both paths now call ecco_durable::commit_record() twice before their
# first write (Phase A: snapshot data: Phase B: a separate valid marker,
# committed only if Phase A's own sync() succeeded) and use its checked
# boolean result to gate the write, with zero fixed `delay:` steps
# anywhere in either script.
PERSISTED_SNAPSHOT_PATHS = {
    "start_free_power_override": "free_power_snapshot_valid",
    "apply_reg244_settings": "reg244_snapshot_valid",
    "start_dump_to_grid_override": "dump_snapshot_valid",
}
for name, flag in PERSISTED_SNAPSHOT_PATHS.items():
    p = by_name[name]
    idx_flag = p.body.find(f"id({flag}) = true")
    fw = p.first_write_offset
    check(f"{name}: sets {flag} before its first write", idx_flag != -1 and fw is not None and idx_flag < fw)
    check(
        f"{name}: commits a durable record at least twice (data + valid marker) before its first write",
        p.durable_commits_before(fw) >= 2,
        f"durable commits before first write: {p.durable_commits_before(fw)}",
    )
    check(
        f"{name}: has NO fixed delay: step anywhere (sequencing is completion-driven, not time-based)",
        not p.delays_ms,
        f"delays found: {p.delays_ms}",
    )
for n in range(1, 7):
    p = by_name[f"apply_manual_slot{n}"]
    check(
        f"apply_manual_slot{n}: writes {len(p.written_addresses)} registers with NO persisted "
        f"snapshot (known gap, see audit finding F2)",
        not any("snapshot" in f for f in p.obligations_set),
    )

print("")
print("[11] Transaction sequencing: time-based (TOU slots) vs completion-based (hotfixed paths)")
# The six TOU slot writers still pace themselves with fixed delays -
# unchanged, out of scope for the 2026-09-21 durability/sequencing
# hotfix (see docs/research/esphome-2026.9.0-durability-modbus-sequencing-audit-2026-09-21.md
# Part 4 for why scope stayed tight). Free Power and Register 244 (both
# Apply/Start and Restore) were hardened: their progression now depends
# on a wait_until awaiting a terminal flag set by the operation's own
# on_response/on_error/on_no_response/on_not_sent callback, never on a
# fixed delay elapsing.
COMPLETION_DRIVEN_PATHS = {
    "start_free_power_override",
    "restore_free_power_snapshot_dispatch",
    "apply_reg244_settings",
    "restore_reg244_snapshot",
    # PR 2 of 3 - Force Restore Original's confirm-read/write/verify
    # sequence is entirely wait_until-driven, with zero fixed delay: steps,
    # exactly like the restore path it reuses the write form from.
    "free_power_recovery_force_restore_dispatch",
    # Manual Dump-to-Grid V1 (2026-09-26) - built on the same wait_until/
    # ecco_durable::commit_record() pattern from the start, never on fixed
    # delays.
    "start_dump_to_grid_override",
    "restore_dump_to_grid_snapshot",
    # Dump-to-Grid V1.1 closed-loop controller (2026-09-26): same
    # wait_until/commit_record discipline, zero fixed delays.
    "dump_controller_tick",
    # SG-02 containment: wait_until-driven read/write/reread, zero delays.
    "dump_lockout_containment",
    # gcl1 (Gentle Smart Charging): wait_until-driven read / write / reread with a bounded 3 s wait per step, zero fixed delays.
    "gentle_charge_apply",
    "gentle_charge_restore",
    # gcs1: wait_until-driven read / write / reread with a bounded 3 s wait per step, zero fixed delays.
    "gentle_charge_stop_source",
    # r1fw1: one operation per run, a wait_until on the operation's own terminal flag bounded to 3 s, zero fixed delays.
    "r1_pump",
}
for p in writers:
    if p.name == "write_inverter_rtc":
        continue
    if p.name in COMPLETION_DRIVEN_PATHS:
        check(
            f"{p.name}: sequences with wait_until on a terminal flag, not fixed delays",
            bool(p.wait_until_offsets) and not p.delays_ms,
            f"wait_until={len(p.wait_until_offsets)} delays={p.delays_ms}",
        )
    else:
        check(f"{p.name}: paces its Modbus sequence with fixed delays (known, unchanged)", bool(p.delays_ms))

print("")
print("[12] gcs1: the Gentle stop writer exists only inside a lease, and every other writer of the source words refuses while a lease or a stop is owed")
stop = by_name["gentle_charge_stop_source"]
first_lambda = stop.body.split("- if:", 1)[0]
check(
    "the stop writer's first action decides from the lease alone (healthy lease for a stop / undo / resume; an owed record for a restore) before any bus access",
    all(t in first_lambda for t in ("gentle_active_persisted", "gentle_snapshot_valid", "gentle_recovery_metadata_corrupt", "gentle_operator_needed", "gentle_stop_rec_state"))
    and stop.first_write_offset is not None and stop.body.find("gentle_active_persisted") < stop.first_write_offset,
)
check(
    "the stop writer takes both the Gentle and the shared write ownership flags and checks all six ownership flags and the transmit buffer before it acquires them",
    all(f in first_lambda for f in OWNERSHIP_FLAGS if f != "gentle_operation_in_progress") and "tx_buffer_empty" in first_lambda and "tx_blocked" in first_lambda
    and set(stop.acquires) >= {"gentle_operation_in_progress", "manual_write_in_progress"},
    f"acquires={sorted(stop.acquires)}",
)
# every OTHER writer that STARTS a write of 274..279 (the six TOU slot writers and Free Power's start) refuses while a Gentle lease, operation or stop is owed, so the
# stop writer's slot cannot be written by anyone else while it holds a stop; the only other writers are Free Power's two restore paths, which run only for a Free Power
# lease, and a Gentle lease cannot start while any Free Power lease or obligation is owed (gentle_charge_start's other_lease_or_owed)
others = sorted({w for a in range(274, 280) for w in conflicts.get(a, ())} - {"gentle_charge_stop_source"})
starters = [n for n in others if n.startswith("apply_manual_slot") or n == "start_free_power_override"]
check("the other writers of the source words are the six TOU slot writers, Free Power's start and its two restore paths, and (r1fw1) the R1 pump",
      others == sorted([f"apply_manual_slot{n}" for n in range(1, 7)] + ["start_free_power_override", "restore_free_power_snapshot_dispatch", "free_power_recovery_force_restore_dispatch", "r1_pump"]),   # r1fw1: F4 only CLEARS the Grid bit
      str(others))
for name in starters:
    check(
        f"{name} refuses while a Gentle lease is owed or a Gentle operation (including the stop writer) is in progress",
        "gentle_snapshot_valid" in by_name[name].body and "gentle_operation_in_progress" in by_name[name].body,
        f"{name} does not consult the Gentle obligation flags",
    )
    check(
        f"{name} also refuses while a grid-charge source that Gentle Charge stopped is owed (its stop record is not cleared)",
        "gentle_stop_rec_state" in by_name[name].body,
        f"{name} does not consult the Gentle stop record",
    )
# Phase 3a review follow-up FW15: the Dump to Grid start and the register 244 apply are writers of other registers, but they run under the same stop: a stopped source is a
# temporary overlay of the TOU table and a stop owed is re-ticked first, so they refuse while the record is owed, with or without a lease. The record is compared with its
# literal 0 (the generic simulators of the Dump / Free Power / TOU suites do not model the ecco_gentle namespace).
for name in ("start_dump_to_grid_override", "apply_reg244_settings"):
    check(
        f"{name} (FW15) refuses while a grid-charge source that Gentle Charge stopped is owed: the literal stop-record term is in its gate",
        "id(gentle_stop_rec_state) == 0" in by_name[name].body and "ecco_gentle::" not in by_name[name].body,
        f"{name} does not compare the Gentle stop record with its literal 0",
    )
# Phase 3a review follow-up FW11: the six Load buttons, Load All and the 1 s staging invalidation consult the record as well (Load is no Modbus writer, so the analyzer does
# not list it; the pin reads the firmware text): a staging loaded while a source is stopped would carry the source None and a later Apply would write it back after the re-tick
FW_SRC = DEFAULT_FIRMWARE.read_text(encoding="utf-8")
for button in [f"load_manual_slot{n}_staging" for n in range(1, 7)] + ["load_all_manual_tou_staging"]:
    start = FW_SRC.index(f"    id: {button}\n")
    seg = FW_SRC[start:FW_SRC.index("\n  - platform: template", start)]
    check(
        f"{button} (FW11) refuses while a stop record is owed: the gate and the refusal both consult it by its literal 0",
        seg.count("id(gentle_stop_rec_state) == 0 &&") == 1 and seg.count("else if (id(gentle_stop_rec_state) != 0) {") == 1 and "ecco_gentle::" not in seg,
        f"{button} does not consult the Gentle stop record",
    )
owned_at = FW_SRC.index("bool fp_dump_owned =")
check(
    "the 1 s staging invalidation (FW11) counts an owed stop record as an owner of the TOU staging (cleared, Load fenced until a configuration poll after the release)",
    "bool owned = fp_dump_owned || id(gentle_stop_rec_state) != 0;" in FW_SRC[owned_at:owned_at + 1500],
)
start_body = str(next(p for p in paths if p.name == "gentle_charge_start").body)
check(
    "a Gentle lease cannot start while a Free Power lease or obligation is owed (so a Free Power restore never meets a stop)",
    all(t in start_body for t in ("free_power_active_persisted", "free_power_snapshot_valid", "free_power_operation_in_progress", "free_power_restore_requested")),
)

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for name in FAILURES:
        print(f"  - {name}")
else:
    print("All write-surface invariant tests PASSED.")

print("")
print("These are STRUCTURAL facts about the firmware source file, pinned so that")
print("a change to the inverter write surface or its ownership model cannot land")
print("unnoticed. They prove nothing about hardware behaviour.")

if FAILURES:
    sys.exit(1)
