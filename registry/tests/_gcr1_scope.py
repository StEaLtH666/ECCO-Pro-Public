"""gcr1 (the capability-registry record of the Gentle charge executor `gentle_charge_transaction`) change scope: exactly what gcr1
changes in the chain-pinned registry/inverter_capabilities.yaml, and its exact inverse.

The post-export chain entry `gcr1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES, appended last after gcl1; registry/tests/_pex.py)
declares (1) the files gcr1 ADDS (this module and the suite test_gentle_capability_record.py) and (2) the verbatim EDITS of the registry,
held HERE as the single source of truth as exact (before, after) pairs (same technique as _gcl1_scope.py): the reverter raises unless every
edit is present exactly once, and reproduces the registry as it stood before gcr1 byte for byte (BASE_SHA = the chain checkpoint as of gcl1
= as of pub0: no earlier entry edits this file).

WHAT gcr1 IS. The capability record the schema (docs/INVERTER_CAPABILITY_REGISTRY.md) requires for the dongle executor `gentle_charge` of
draft PR 82 (gcl1): ONE new record, `gentle_charge_transaction` (register 230 only; W2; read_write; live_proof_status
documented_not_live_proven; recovery_implementation_status implemented_not_live_proven), and the two `shared_with` entries the validator
requires on the two records that already claim register 230 (`grid_charge_current`, `free_power_transaction`) so that the sharing is declared
on all three sides. No existing record's evidence, policy, bounds or text changes. The record claims the executor's SOURCE shape and its
offline validation only; it claims no live behaviour (the executor has never been flashed or armed).

  hunk 1, 2  one added line each: `- gentle_charge_transaction` under the register 230 shared_with of the two existing records
  hunk 3     the new record, inserted between dump_to_grid_transaction and battery_soc

ZERO firmware, Home Assistant package, dashboard, deployment, Intelligence or ecco_core byte changes in this entry; ZERO Modbus operation
(the write surface is unchanged: register 230 already has its two Gentle writers from gcl1). The generated catalogue of the read-only Advanced
Configuration card lists every registry record and is regenerated from this file; that is an ordinary edit (neither frozen nor
chain-pinned), not a declaration (the one scope module that names that card is acfg1's).

NOT frozen (ordinary edits, nothing to declare): docs/INVERTER_CAPABILITY_REGISTRY.md and the other documents that state the record count,
CHANGELOG.md, docs/dev/post-export-edit-layer.md, the card's generated catalogue, its bundle and suites, and the catalogue generator's suite.
Added: this module and registry/tests/test_gentle_capability_record.py.

This module imports no other scope module and not _scope_chain (the chain imports it). No I/O.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

CAPABILITIES_REL = "registry/inverter_capabilities.yaml"
# sha256 (LF) of the registry before gcr1 (the chain checkpoint as of gcl1, equal to its pub0 checkpoint) and after it (the chain checkpoint).
BASE_SHA = "efc8bc7e5b7a086ce42c01b7bcedcb62114afcf1e99feecba0d49b7a98a89ca5"
NEW_SHA = "a492b728d6f8180061b3878864b4ab2314b378ed1a3b04c74bbaa6bc66b3342e"

ADDED_FILES = frozenset({
    "registry/tests/_gcr1_scope.py",
    "registry/tests/test_gentle_capability_record.py",
})

RECORD_ID = "gentle_charge_transaction"
# Every record that claims register 230 after gcr1: the new record and the two it is declared as sharing the register with.
REGISTER_230_CLAIMANTS = ("grid_charge_current", "free_power_transaction", "gentle_charge_transaction")


def _blk(s: str) -> str:
    """A raw triple-quoted literal that starts on the line after the opening quotes: drops that first newline."""
    assert s.startswith("\n") and s.endswith("\n") and "\r" not in s
    return s[1:]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Edit:
    n: int
    region: str
    before: str
    after: str


# 3 exact (before, after) pairs, in file order. Every `before` is unique in the base text and every `after` is unique in the new text.
EDITS = (
    Edit(1, 'hunk 1: grid_charge_current, register 230 shared_with: + gentle_charge_transaction',
         _blk(r"""
    - address: 230
      shared_with:
      - free_power_transaction
    register_width_words: 1
"""),
         _blk(r"""
    - address: 230
      shared_with:
      - free_power_transaction
      - gentle_charge_transaction
    register_width_words: 1
""")),
    Edit(2, 'hunk 2: free_power_transaction, register 230 shared_with: + gentle_charge_transaction',
         _blk(r"""
    - address: 230
      shared_with:
      - grid_charge_current
    - address: 232
"""),
         _blk(r"""
    - address: 230
      shared_with:
      - grid_charge_current
      - gentle_charge_transaction
    - address: 232
""")),
    Edit(3, 'hunk 3: the new record gentle_charge_transaction, between dump_to_grid_transaction and battery_soc',
         _blk(r"""
    plan" for the conservative staged sequence a future task should follow before any real activation.'
- id: battery_soc
"""),
         _blk(r"""
    plan" for the conservative staged sequence a future task should follow before any real activation.'
- id: gentle_charge_transaction
  name: Gentle Charge (time-limited register 230 lease)
  category: grid_charge
  description: >-
    Gentle Smart Charging executor (gentle_charge): a dongle-side, time-limited LEASE on register 230 (grid
    charge current, in amps) and on no other register. IMPLEMENTED IN SOURCE AND VALIDATED OFFLINE ONLY (host
    simulator, a mutation-tested pure decision core, ESPHome configuration validation and compile) - NEVER
    FLASHED, NEVER ARMED and NOT LIVE-PROVEN: no controller has run it and it has never written register 230 on
    an inverter (the live proofs recorded for register 230 belong to Free Power, see grid_charge_current and
    free_power_transaction; they are not evidence for this executor).
    START writes nothing: it reads registers 210-230 fresh, requires the original value O of register 230 to
    read 120 to 185 A in 5 A steps and takes a durable snapshot of O, and only if the Gentle Charge Write Enable
    arm was turned on no more than 60 s earlier (ecco_gentle_arm_window_ms; one arm authorises exactly one START;
    the switch is ALWAYS_OFF at boot and is cleared by the START whatever its outcome).
    Inside the lease the only inverter write is ONE FC16 of ONE word at register 230 (gentle_charge_apply for a
    change, gentle_charge_restore for the exact restore of O); no other register is ever written, in particular
    not 210, 211, 232, 244 or the TOU table.
    Every change is judged by the pure core (check_request) and a request outside its limits is REFUSED, never
    clamped: 5 A steps; a floor of 120 A (the first-commissioning default; the hard design floor in the firmware
    is 60 A and is reachable only through an explicit staged minimum current); a ceiling of min(staged maximum, O,
    register 210 read fresh, the plan ceiling), rounded down to 5 A and never above 185 A; at most 40 A per
    change; at least 10 minutes between ordinary changes; at most 8 ordinary and 3 forced changes per lease; no
    ordinary reduction in the last hour before the plan aim time and no ordinary change within 2 SOC points of
    the target; a plan no older than 20 minutes.
    The dongle itself enforces a grid import limit of 11 kW (a plan value above it is refused, never clamped):
    import above the limit is answered, at the first detecting 15 s tick and from dongle-local data, by a
    decrease of register 230 sized to the excess - never an increase and never below the floor.
    Evidence {original, verified, pending, owned readback} is committed durably BEFORE every write, so a power cut
    can leave register 230 only at one of those values. The lease is bounded in time even when the clock is not
    trusted (the plan window end, at most 5 h 40 min ahead, plus a hold of at most 10 minutes), and an open lease
    found at boot is never resumed.
    The owner END (RESTORE NOW) is never gated; an automatic end restores O only when the import after the
    restore stays within the limit and otherwise holds the lowered value until the bound.
    Recovery is by the operator: Force Restore Original writes the durable O (one word, exact reread) and Accept
    Current State performs no inverter I/O; both need the one-shot recovery arm.
    Mutually exclusive, in both directions, with Free Power, Dump to Grid, the register 244 transaction, the
    manual TOU writers and RTC correction (the shared write mutex and the obligation flags). The only Home
    Assistant facing input is the API action gentle_charge_set_plan, which stores a plan the core accepted and
    writes nothing.
  entity_ha_raw:
  - switch.ecco_clock_dongle_gentle_charge_write_enable
  - button.ecco_clock_dongle_start_gentle_charge
  - button.ecco_clock_dongle_end_gentle_charge_restore_now
  - number.ecco_clock_dongle_gentle_charge_maximum_current
  - number.ecco_clock_dongle_gentle_charge_minimum_current
  - text_sensor.ecco_clock_dongle_gentle_charge_status
  - text_sensor.ecco_clock_dongle_gentle_charge_ends_at
  - text_sensor.ecco_clock_dongle_gentle_charge_last_reason
  - text_sensor.ecco_clock_dongle_gentle_charge_alert
  - binary_sensor.ecco_clock_dongle_gentle_charge_active
  - binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid
  - binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress
  - binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed
  - binary_sensor.ecco_clock_dongle_gentle_charge_plan_lost
  - binary_sensor.ecco_clock_dongle_gentle_charge_holding
  - binary_sensor.ecco_clock_dongle_gentle_charge_import_above_ceiling
  - binary_sensor.ecco_clock_dongle_gentle_charge_monitor_blind
  - sensor.ecco_clock_dongle_gentle_charge_commanded_current
  - sensor.ecco_clock_dongle_gentle_charge_original_current
  - sensor.ecco_clock_dongle_gentle_charge_pending_current
  - sensor.ecco_clock_dongle_gentle_charge_changes_this_lease
  - sensor.ecco_clock_dongle_gentle_charge_forced_decreases
  - sensor.ecco_clock_dongle_gentle_charge_writes_tonight
  - sensor.ecco_clock_dongle_gentle_charge_plan_age
  - sensor.ecco_clock_dongle_gentle_charge_import_ceiling_in_force
  - switch.ecco_clock_dongle_gentle_charge_recovery_arm
  - button.ecco_clock_dongle_gentle_charge_force_restore_original
  - button.ecco_clock_dongle_gentle_charge_accept_current_state
  esphome_component:
  - script.gentle_charge_start
  - script.gentle_charge_apply
  - script.gentle_charge_tick
  - script.gentle_charge_request_end
  - script.gentle_charge_restore
  - script.gentle_charge_clear_verified_marker
  - script.gentle_charge_force_restore
  - script.gentle_charge_accept_current_state
  - script.gentle_charge_note
  - api.gentle_charge_set_plan
  - switch.gentle_charge_write_enable (arm)
  - switch.gentle_charge_recovery_arm (operator recovery arm)
  modbus:
    registers:
    - address: 230
      shared_with:
      - grid_charge_current
      - free_power_transaction
    register_width_words: 1
    datatype: uint16
    signed: false
    byte_order: n/a
    scale: 1
    unit: A
  current_access: read_write
  firmware_evidence: >-
    firmware/ecco_clock_dongle_stage3_4_free_power.yaml scripts gentle_charge_start (a fresh read of registers
    210-230, writes nothing, consumes the write enable and takes the durable snapshot), gentle_charge_apply (the
    only in-lease writer: fresh read of 210, durable evidence {verified, pending} committed before the write,
    ownership read of 230, ONE write_multiple_registers of ONE word at start_address 230, exact reread),
    gentle_charge_restore (ONE exact write of the original from the durable snapshot, exact reread),
    gentle_charge_tick (the 15 s watchdog), gentle_charge_request_end (the owner END, never gated),
    gentle_charge_force_restore and gentle_charge_accept_current_state (operator recovery). Decision core:
    firmware/include/ecco_gentle_charge.h (kOriginalMinA / kOriginalMaxA / kFloorDefaultA / kHardFloorA / kStepA
    / kSlewA / kDwellS, check_request, write_op, restore_gate, import_protect), whose exact Python mirror is
    registry/gentle_charge_model.py. Write surface mechanically confirmed by tools/analyze_write_surface.py and
    pinned in registry/tests/test_write_surface_invariants.py (gentle_charge_apply and gentle_charge_restore are
    two more writers of register 230; the set of written registers is unchanged) and in ecco_core/authority.py
    (feature gentle_charge). Offline evidence only: registry/tests/test_gentle_charge_core.py (shared vectors,
    properties, header mutants) and registry/tests/test_gentle_charge_executor.py (the firmware source executed
    by a simulator against an in-memory inverter, firmware mutants). None of this is hardware evidence.
  safe_min: 120
  safe_max: 185
  bounds_note: >-
    safe_min 120 A is the first-commissioning floor (ecco_gentle::kFloorDefaultA, the lowest point measured so
    far on the reference installation; nothing below it has been measured). The firmware hard design floor is 60
    A (kHardFloorA), reachable only through an explicit staged Gentle Charge Minimum Current, and is NOT
    validated on hardware. safe_max 185 A is the executor own ceiling (kOriginalMaxA: the original must read 120
    to 185 A and no request exceeds the original): an ECCO operating limit, not an inverter maximum. The absolute
    physical range of register 230 is UNKNOWN; no value in this repository establishes it, and none is invented
    here. The executor only writes values between the effective floor and the original value O, so it can lower
    the charge current and restore it, never raise it above what the register held when the lease started.
  limits:
    hardware:
      source: >-
        ABSOLUTE HARDWARE MAXIMUM NOT ESTABLISHED - the 185 A in operating.value is ECCO own ceiling for this
        executor, not a verified inverter maximum (the same distinction grid_charge_current records for its
        observed 185 A snapshot).
    operating:
      value: 185
      unit: A
      source: >-
        firmware constant ecco_gentle::kOriginalMaxA in firmware/include/ecco_gentle_charge.h (the original must
        read 120 to 185 A and no request exceeds it; the staged Gentle Charge Maximum Current number can only
        lower it further)
    effective:
      rule: operating_only
      note: >-
        The effective ceiling of a request is min(staged maximum, original O, register 210 read fresh, plan
        ceiling) rounded down to 5 A (ecco_gentle::effective_ceiling) and the effective floor is the staged
        minimum (default 120 A) raised by the plan floor, never below 60 A (ecco_gentle::effective_floor); a
        request outside them is refused, never clamped.
  transaction_limit:
    rule: >-
      floor5(min(staged maximum current, original value O snapshotted at START, register 210 read fresh, plan
      ceiling)), never below the effective floor (default 120 A); a request outside the limits is refused, not
      clamped
    original_value_accepted:
      min: 120
      max: 185
      unit: A
      source: >-
        ecco_gentle::start_check (R_START_ORIGINAL_RANGE): START refuses unless the live register 230 reads a
        multiple of 5 A from 120 to 185 A
  exact_reread_verification_possible: true
  verification_tolerance: >-
    exact: the word just written is read back and must equal the value written (restore: equal to O); there is
    no tolerance. A readback that differs is kept as the owned readback and sends the lease to the restore
    path; a second mismatch while restoring requires an operator decision (Force Restore Original or Accept
    Current State). A write whose answer was lost but whose value landed is recognised as the executor own
    pending value and not repeated. A third party (the inverter front panel, SmartDeye, another Modbus master)
    CAN still change register 230 mid-lease: the ownership read before every write refuses to write over a
    foreign value, and the restore classifier fails closed on a value that matches none of the recorded
    evidence.
  multi_register_write: false
  snapshot_required: true
  restoration_possible: yes_via_dedicated_persisted_snapshot
  recovery_implementation_status: implemented_not_live_proven
  safety_impact: >-
    Controls the grid-charge current of the battery for a night by LOWERING, and later restoring, the value
    register 230 held when the lease started; it never writes a value above that original or above 185 A.
    Intended effect: a slower, gentler charge that still reaches the plan target. Consequences if it goes wrong:
    (1) a value left lowered after a failed or blocked restore slows every later grid charge below the owner
    normal setting until it is restored, and a value left lowered (for example after an operator Accept Current
    State) would be snapshotted by Free Power as its pre-transaction cap; (2) restoring the original raises the
    grid import by the charger power difference, so an automatic end restores only when the measured import
    allows it (otherwise it holds the lowered value until the bound), while the owner END is never gated and can
    raise the import; (3) a charge that is too gentle can miss the target state of charge by the deadline - the
    executor never raises the current above the original to compensate. Guarded by: the 60 s one-START write
    enable, an original of 120 to 185 A, plan age and sequence, a trusted clock, fresh SOC / grid CT / register
    210 reads, the enforced 11 kW import limit with a protective decrease, change budget, dwell and slew limits,
    durable evidence before every write, an exact reread after every write, mutual exclusion with every other
    inverter writer, a bounded lease that is never resumed after a reboot and a 15 s watchdog. All of these are
    proven by source, host simulation and mutation tests only; none has run on hardware, and the supply, grid
    voltage and CT calibration behind the 11 kW figure are not independently verified
    (docs/dev/gentle-charge-import-limit.md).
  dependencies:
    capabilities:
    - grid_charge_current
    - free_power_transaction
    - dump_to_grid_transaction
    - grid_export_policy
    - battery_max_charge_current
    - battery_soc
    - battery_power
    - battery_voltage
    - grid_power_ct_clamp
    - grid_external_current_l1
    - grid_external_current_l2
    - grid_connected_status
    - inverter_warning_flags
    - inverter_fault_flags
    flags:
    - gentle_operation_in_progress
    - gentle_snapshot_valid
    - gentle_active_persisted
    - gentle_restore_requested
    - manual_write_in_progress
    - correction_in_progress
    - free_power_operation_in_progress
    - dump_operation_in_progress
    - reg244_apply_in_progress
  implementation_status: implemented
  live_proof_status: documented_not_live_proven
  write_policy: W2
  write_policy_reason: >-
    W2, not W1: although it writes one word of one register, it is a lease with a mandatory durable snapshot, an
    exact restore of the original, a protective response and gated end rules, coordinated with the other owners
    of register 230 by mutual exclusion - the W2 definition (a mandatory snapshot/restore sequence), the same
    reasoning as grid_charge_current. Not W3: the write path exists in the firmware source (two writers, pinned by
    the write-surface suite), so it cannot honestly be recorded as having none. current_access: read_write states
    that a write path EXISTS in the source, as for dump_to_grid_transaction; it does not say that it is enabled,
    installed or has ever worked, and live_proof_status stays documented_not_live_proven.
  notes: >-
    NOT CLAIMED by this record: any live behaviour of this executor (it has never been flashed or armed and no
    register 230 write by it has ever been observed); any hardware range of register 230 beyond what is
    recorded for Free Power; that 120 A or 185 A are inverter limits (they are ECCO limits, and 120 A is the
    lowest measured point, not a verified safe minimum); that the 11 kW import limit is a verified supply limit
    (the electrical verification of the supply, the grid voltage range and the CT calibration are open - see
    docs/dev/gentle-charge-import-limit.md); that the protective import response, the restore gate, the boot
    recovery or the operator recovery work against a real inverter (offline fault injection only); that a Home
    Assistant side exists in this repository (the plan hand-over, the guarded start and the alerts are separate
    changes that are not part of it). This record changes the evidence of no other record: the live proofs of
    grid_charge_current and free_power_transaction are Free Power evidence and stay as they are. Register 230 is
    claimed here with the same whole-register shape as grid_charge_current and free_power_transaction (mutual
    shared_with on all three). To move this record to live_proven_write, a supervised live round trip of the
    executor itself (a START, at least one lowered write with exact reread, the owner END and an exact restore
    of O, then the protective responses) has to be recorded, and this record updated in its own change; until
    then no field here may be read as proof. recovery_implementation_status is implemented_not_live_proven for
    a mechanism that is implemented in source and validated offline but has not been flashed (the same use as
    for dump_to_grid_transaction).
- id: battery_soc
""")),
)
assert len(EDITS) == 3 and [e.n for e in EDITS] == [1, 2, 3]


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    n = text.count(find)
    if n != 1:
        raise AssertionError(f"gcr1 scope: {what} must be {state} exactly once, found {n}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def add_gcr1_capabilities(text: str) -> str:
    """Applies gcr1 to a registry text that has none of it (generates the change; the suite's round trip). Every `before` must be unique
    and no `after` may already be present."""
    out = text
    for e in EDITS:
        if e.after in out:
            raise AssertionError(f"gcr1 scope: edit {e.n} already present")
        out = _swap(out, e.before, e.after, f"edit {e.n} anchor", "found")
    return out


def pre_gcr1_capabilities(text: str) -> str:
    """The registry text with exactly gcr1's edits undone (the exact-match reverter of chain entry gcr1). Every edit must occur exactly once,
    in place, else AssertionError; after the revert every base anchor must again be unique. Reproduces the registry as of gcl1 byte for byte
    (BASE_SHA)."""
    out = text
    for e in reversed(EDITS):
        out = _swap(out, e.after, e.before, f"edit {e.n}", "present")
    for e in EDITS:
        n = out.count(e.before)
        if n != 1:
            raise AssertionError(f"gcr1 scope: the edit {e.n} anchor must be unique once the edit is removed, found {n}x")
    return out


pre_gcr1_capabilities.edits = tuple((e.before, e.after) for e in EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs
