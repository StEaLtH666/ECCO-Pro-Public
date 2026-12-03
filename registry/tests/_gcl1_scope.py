"""gcl1 (Gentle Smart Charging: the register-230 executor `gentle_charge`, steps S1 and S3) change scope: exactly what gcl1 adds, and exactly what it
changes in firmware/ecco_clock_dongle_stage3_4_free_power.yaml, with its exact inverse.

The post-export chain entry `gcl1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES, appended last after epc4; registry/tests/_pex.py)
declares (1) the files gcl1 ADDS (S1: the pure core header, its Python mirror, vectors, host harness, mutants and suite; S3: the executor
suite and the simulator it drives), (2) the three durable preference tags the new header declares, and (3) the verbatim EDITS of the firmware
YAML, held HERE as the single source of truth as exact (before, after) pairs (same technique as _g1p1_scope.py / _fcp2_scope.py): the reverter
raises unless every edit is present exactly once, and reproduces the firmware of public main @ BASE_COMMIT byte for byte (BASE_FW_SHA).

WHAT gcl1 IS. The dongle executor `gentle_charge` that owns register 230 (grid charge current, amps) for a night and NOTHING else: it
never writes 210, 211, a TOU register or any other register (the write surface gains exactly two paths, gentle_charge_apply and
gentle_charge_restore, each one FC16 of ONE word at register 230; START writes nothing). Every decision is made by the pure core
firmware/include/ecco_gentle_charge.h (ecco_gentle::), whose Python mirror is registry/gentle_charge_model.py. The edits fall in four groups:

  new items    the Gentle globals (RAM only), two request numbers (staging, restore_value), two switches (write enable and recovery arm, both
               restore_mode ALWAYS_OFF; the write enable is also time-bound: ecco_gentle_arm_window_ms, 60 s, expired by the existing 5 s interval), six binary sensors, three text sensors, eight sensors, four buttons, the API action
               gentle_charge_set_plan (it writes nothing: it stores a plan the core accepted), the scripts (note, start, apply, tick, request
               end, restore, clear marker, force restore, accept) and ONE 15 s watchdog interval; the boot recovery block inside the existing
               on_boot lambda (load only, fail closed, an open lease is never resumed); the esphome.includes entry for the new header
  supervision  the safety census (Safe To Flash gate), the stuck-lock escalation and the lock age, and the RTC lease predicate each learn the
               Gentle flags: a Gentle obligation blocks a flash, restarts the device on a stuck lock and holds non-large RTC corrections
  gate terms   mutual exclusion both ways: the Free Power START, the Dump to Grid START, the six manual TOU applies (script gate and in-script
               re-check message), the register 244 proof apply and the seven Apply buttons refuse while Gentle owns register 230; the Gentle
               START refuses while any other lease or restore is owed (that side is inside the new START script)
  nothing else no change to any existing Modbus operation, durable tag, substitution, sensor or script body beyond the terms above

Everything is OFF by default: the write enable and the recovery arm are ALWAYS_OFF, START writes nothing, the plan action writes nothing. Not for
flashing without the owner's separate authorisation.

This module imports no other scope module and not _scope_chain (the chain imports it). No I/O.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

# Public main the change is based on (Gentle Smart Charging night planner, PR 68).
BASE_COMMIT = "3488084e5e020b369fdad1946195397d5be76a0b"
FIRMWARE_REL = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"
# sha256 (LF) of the firmware YAML at BASE_COMMIT (= the chain's fcp2 checkpoint): what pre_gcl1_firmware() must reproduce.
BASE_FW_SHA = "9cb4bd6c4f4d2dc9a95af8a7a4af2fa770c582d62a7545649dff0895ffef9b8d"
# sha256 (LF) of the firmware YAML after gcl1 (the chain checkpoint).
NEW_FW_SHA = "e31735fa3c8170e80cdf0752c5dbe0908f725912466309ab8a17d582806b6f2c"

# esphome.includes entry added (appended, in order).
INCLUDE_ENTRY = "include/ecco_gentle_charge.h"

# The ONE substitution gcl1 adds (key -> EXACT value; added by the stale-arm guard of Phase 2): how long, in ms, the Gentle Charge Write Enable
# stays valid for ONE START (the Dump limits arm's own 60 s window, same shape).
SUBSTITUTIONS = {
    "ecco_gentle_arm_window_ms": "60000",
}

ADDED_FILES = frozenset({
    "firmware/include/ecco_gentle_charge.h",
    "registry/gentle_charge_model.py",
    "registry/tests/_gcl1_scope.py",
    "registry/tests/_gentle_charge_mutants.py",
    "registry/tests/_gentle_charge_vectors.py",
    "registry/tests/gentle_charge_harness.cpp",
    "registry/tests/test_gentle_charge_core.py",
    "registry/tests/test_gentle_charge_executor.py",
    "registry/tests/_gentle_sim.py",
})

TAGS_DECLARED = frozenset({
    "ecco_gentle_charge_data_v1",
    "ecco_gentle_charge_valid_v1",
    "ecco_gentle_charge_retry_v1",
})

# The two write paths gcl1 adds to the analyzer's write surface (each: ONE FC16 of ONE word at register 230) and the one read-only path.
WRITE_PATHS = ("gentle_charge_apply", "gentle_charge_restore")
READ_ONLY_PATHS = ("gentle_charge_start",)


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


# 42 exact (before, after) pairs, in firmware order. Every `before` is unique in the base text and every `after` is unique in the
# new text (each carries enough unchanged context lines to be).
EDITS = (
    Edit(1, 'hunk 1: base lines 260-260: ecco_dump_limits_arm_window_ms: "60000"',
         _blk(r"""
  ecco_dump_limits_arm_window_ms: "60000"
  # fcp2 (SG-14 / SG-42): the bound past which an inverter transaction lock (the
"""),
         _blk(r"""
  ecco_dump_limits_arm_window_ms: "60000"
  # Gentle Smart Charging: how long, in ms, the "Gentle Charge Write Enable" arm stays valid for ONE START GENTLE CHARGE press (it turns
  # itself off after that press or after this window, so a stale arm - Home Assistant or Wi-Fi lost between the arm and the press - never
  # lingers). Same shape as the Dump limits arm above.
  ecco_gentle_arm_window_ms: "60000"
  # fcp2 (SG-14 / SG-42): the bound past which an inverter transaction lock (the
""")),
    Edit(2, 'hunk 2: base lines 466-466: - include/ecco_rtc_policy.h',
         _blk(r"""
    - include/ecco_rtc_policy.h
"""),
         _blk(r"""
    - include/ecco_rtc_policy.h
    - include/ecco_gentle_charge.h
""")),
    Edit(3, 'hunk 3: base lines 956-957: }',
         _blk(r"""
          }
          // SG-06: unreadable = UNKNOWN, wrong size = malformed - see the
"""),
         _blk(r"""
          }
          // Gentle Smart Charging (gentle_charge): the same fail-closed marker / data / retry loading as Free Power and Dump to Grid above,
          // decided by the pure core (boot_decide). LOAD ONLY: boot commits nothing and writes nothing to the inverter. An open lease is NEVER
          // resumed: it is ended by the end rule (restore only when the import allows it, else hold; slot end + 10 minutes at the latest).
          {
            ecco_durable::ValidMarker marker{};
            uint8_t marker_load = ecco_durable::load_record_status(
              ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_VALID_TAG), marker);
            ecco_gentle::GentleChargeData data{};
            uint8_t data_load = ecco_durable::load_record_status(
              ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_DATA_TAG), data);
            ecco_gentle::GentleChargeRetryState retry{};
            bool have_retry = ecco_durable::load_record(
              ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_RETRY_TAG), retry);
            ecco_gentle::BootIn b{};
            b.marker_load = marker_load;
            b.marker_magic = marker.magic;
            b.marker_state = marker.state;
            b.data_load = data_load;
            b.data_status = data_load == ecco_gentle::LOAD_OK ? ecco_gentle::validate(data) : (uint8_t) ecco_gentle::DEC_WRONG_SIZE;
            b.retry_operator_needed = have_retry && retry.operator_needed != 0;
            uint8_t act = ecco_gentle::boot_decide(b);
            id(gentle_marker_boot_load) = marker_load;
            if (act == ecco_gentle::BOOT_NONE) {
              id(gentle_snapshot_valid) = false;
            } else if (act == ecco_gentle::BOOT_CLEAR_ONLY) {
              id(gentle_snapshot_valid) = true;
              id(gentle_marker_state) = ecco_durable::MARKER_RESTORE_VERIFIED_PENDING_CLEAR;
              id(gentle_active_persisted) = false;
            } else if (act == ecco_gentle::BOOT_BLOCKED) {
              id(gentle_snapshot_valid) = true;
              id(gentle_recovery_metadata_corrupt) = true;
              ESP_LOGE("gentle_charge", "RECOVERY BLOCKED - the durable marker or its record is unreadable or malformed; inverter writes locked");
            } else {
              id(gentle_snapshot_valid) = true;
              id(gentle_marker_state) = ecco_durable::MARKER_RESTORE_REQUIRED;
              id(gentle_active_persisted) = data.active_persisted != 0;
              id(gentle_restore_requested) = data.restore_requested != 0;
              id(gentle_end_epoch) = data.end_epoch;
              ecco_gentle::Evidence e = ecco_gentle::evidence_of(data);
              id(gentle_orig_a) = e.o;
              id(gentle_v_a) = e.v;
              id(gentle_p_a) = e.p;
              id(gentle_q_a) = e.q;
              id(gentle_changes) = data.changes;
              id(gentle_last_reason) = data.last_reason;
              // the cause of an end already requested is DURABLE (last_reason): the owner's END stays ungated after a power cut, an automatic end stays gated
              id(gentle_end_cause) = data.restore_requested != 0 ? data.last_reason : (uint8_t) 0;
              id(gentle_start_epoch) = 0;
              id(gentle_lease_start_ms) = millis();
              id(gentle_import_ceiling_w) = ecco_gentle::kImportCeilingDefaultW;
              id(gentle_operator_needed) = act == ecco_gentle::BOOT_OPERATOR;
              if (id(gentle_active_persisted)) {
                id(gentle_boot_open) = true;
                ESP_LOGW("gentle_charge", "Gentle Charge was ACTIVE at last shutdown - ending it by the hold rule on this boot rather than resuming");
              } else {
                // an interrupted START wrote nothing to the inverter: the restore classifies live == original and clears it
                id(gentle_restore_requested) = true;
              }
            }
            // One lease at a time: a genuine RESTORE_REQUIRED obligation of Free Power (it restores register 230 too) and of Gentle Charge at
            // once fails closed for BOTH domains (neither record is touched; an operator reconciles which one is genuine).
            if (!id(gentle_recovery_metadata_corrupt) && !id(free_power_recovery_metadata_corrupt) &&
                id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED &&
                id(free_power_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED) {
              id(gentle_recovery_metadata_corrupt) = true;
              id(free_power_recovery_metadata_corrupt) = true;
              ESP_LOGE("ecco", "DUAL DURABLE OBLIGATION (Free Power/Gentle Charge, register 230) - both hold a genuine RESTORE_REQUIRED obligation over register 230 at once; automatic recovery and new transactions in EITHER domain are blocked until an operator manually reconciles them");
            }
            if (id(gentle_recovery_metadata_corrupt)) {
              id(gentle_charge_status).publish_state("RECOVERY BLOCKED - the durable Gentle Charge record cannot be trusted (unreadable, malformed or in conflict with another lease); inverter writes locked");
            } else if (id(gentle_operator_needed)) {
              id(gentle_charge_status).publish_state("OPERATOR DECISION REQUIRED - use Force Restore Original or Accept Current State");
            } else if (id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_VERIFIED_PENDING_CLEAR) {
              id(gentle_charge_status).publish_state("RECOVERY OBLIGATION RESOLVED - durable clear pending (will retry automatically)");
            } else if (id(gentle_snapshot_valid)) {
              id(gentle_charge_status).publish_state("RESTORE DEFERRED - an open Gentle Charge lease was found at boot (never resumed); the watchdog ends it by the hold rule");
            } else {
              id(gentle_charge_status).publish_state("Inactive");
            }
          }

          // SG-06: unreadable = UNKNOWN, wrong size = malformed - see the
""")),
    Edit(4, 'hunk 4: base lines 1663-1663: id: fallback_profile_save',
         _blk(r"""
                  id: fallback_profile_save
"""),
         _blk(r"""
                  id: fallback_profile_save

    # Gentle Smart Charging (gentle_charge): the plan Home Assistant sends every 5 minutes. It writes NOTHING: the pure core
    # (plan_check) judges it, and only an accepted plan is stored in RAM; the lease's own tick judges the request it carries
    # (check_request) and the executor alone decides whether register 230 is written. Arguments outside what the core's unsigned types
    # hold are refused before any cast, so a negative value can never wrap into a plausible one.
    - action: gentle_charge_set_plan
      variables:
        target_soc: int
        aim_epoch: int
        window_end_epoch: int
        ceiling_a: int
        floor_a: int
        request_current_a: int
        plan_seq: int
        import_ceiling_w: int
      then:
        - lambda: |-
            uint8_t reason = ecco_gentle::R_ACCEPT;
            if (plan_seq < 0) reason = ecco_gentle::R_PLAN_SEQ;
            else if (target_soc < 0 || target_soc > 255) reason = ecco_gentle::R_PLAN_BAD_TARGET;
            else if (aim_epoch < 0 || window_end_epoch < 0) reason = ecco_gentle::R_PLAN_BAD_TIME;
            else if (ceiling_a < 0 || ceiling_a > 65535 || floor_a < 0 || floor_a > 65535 || request_current_a < 0 || request_current_a > 65535)
              reason = ecco_gentle::R_PLAN_BAD_LIMITS;
            else if (import_ceiling_w < 0) reason = ecco_gentle::R_PLAN_BAD_IMPORT;
            bool tt = id(ntp_synced) && id(ntp_time).now().is_valid();
            ecco_gentle::PlanIn p{};
            if (reason == ecco_gentle::R_ACCEPT) {
              p.target_soc = (uint8_t) target_soc;
              p.aim_epoch = (uint32_t) aim_epoch;
              p.window_end_epoch = (uint32_t) window_end_epoch;
              p.ceiling_a = (uint16_t) ceiling_a;
              p.floor_a = (uint16_t) floor_a;
              p.request_a = (uint16_t) request_current_a;
              p.seq = (uint32_t) plan_seq;
              p.import_ceiling_w = (uint32_t) import_ceiling_w;
              p.time_trusted = tt;
              p.now_epoch = tt ? (uint32_t) id(ntp_time).now().timestamp : 0u;
              p.last_seq = id(gentle_plan_have) ? id(gentle_plan_seq) : 0u;
              p.latched_window_end = id(gentle_snapshot_valid) ? id(gentle_latched_window_end) : 0u;
              reason = ecco_gentle::plan_check(p);
            }
            if (reason != ecco_gentle::R_ACCEPT) {
              id(gentle_charge_note).execute((int) reason, std::string("plan refused; the previous plan stays in force and keeps ageing"));
              return;
            }
            id(gentle_plan_have) = true;
            id(gentle_plan_seq) = p.seq;
            id(gentle_plan_last_ms) = millis();
            id(gentle_plan_target) = p.target_soc;
            id(gentle_plan_aim) = p.aim_epoch;
            id(gentle_plan_window_end) = p.window_end_epoch;
            id(gentle_plan_ceiling) = p.ceiling_a;
            id(gentle_plan_floor) = p.floor_a;
            id(gentle_plan_request) = p.request_a;
            id(gentle_plan_import_w) = p.import_ceiling_w;
""")),
    Edit(5, 'hunk 5: base lines 5283-5286: restore_value: no',
         _blk(r"""
    restore_value: no
    initial_value: '0'

number:
"""),
         _blk(r"""
    restore_value: no
    initial_value: '0'
  # ---------------------------------------------------------------------------------------------------------------------------
  # Gentle Smart Charging (gentle_charge): the dongle executor of register 230 (grid charge current, amps) and NOTHING else - a
  # sibling of Free Power and Dump to Grid, built from their patterns (durable two-phase commit, 15 s watchdog, boot recovery,
  # write mutex, bounded waits, exact reread). Every decision is made by the pure core firmware/include/ecco_gentle_charge.h
  # (ecco_gentle::), whose Python mirror is registry/gentle_charge_model.py. RAM mirrors only: the durable record
  # (ecco_gentle_charge_data_v1 + the marker ecco_gentle_charge_valid_v1 + ecco_gentle_charge_retry_v1) is the only persistent
  # state and is reloaded at boot, where an open lease is NEVER resumed. Never armed by default (write enable and recovery arm
  # are ALWAYS_OFF).
  # ---------------------------------------------------------------------------------------------------------------------------
  - id: gentle_snapshot_valid
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_active_persisted
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_restore_requested
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_holding
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_recovery_metadata_corrupt
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_operator_needed
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_operation_in_progress
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_write_failed
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_op_terminal
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_read_ok
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_verify_failed
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_boot_open
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_seen_charging
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_plan_have
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_apply_go
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_write_cancelled
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_foreign
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_evidence_commit_failed
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_pending_forced
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_start_armed
    type: bool
    restore_value: no
    initial_value: 'false'
  # millis() when the START write enable was last turned ON (its turn_on_action). START honours the arm only within
  # ecco_gentle_arm_window_ms of it (same shape as dump_limits_arm_ms). RAM only.
  - id: gentle_arm_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_force_bypass
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_force_this_call
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_restore_wrote
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_marker_state
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_marker_boot_load
    type: uint8_t
    restore_value: no
    initial_value: '255'
  - id: gentle_last_reason
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_changes
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_ordinary_writes
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_forced_writes
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_low_frames
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_prev_soc
    type: uint8_t
    restore_value: no
    initial_value: '255'
  - id: gentle_tick_action
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_tick_cause
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_tick_src
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_end_cause
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_restore_route
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_restore_verify
    type: uint8_t
    restore_value: no
    initial_value: '3'
  - id: gentle_comms_restore_attempts
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_verify_mismatch_count
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_target
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_orig_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_v_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_p_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_q_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_max_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_floor_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_ceiling
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_floor
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_request
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_tick_req
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_live_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_live210
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_readback_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_writes_total
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_end_epoch
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_start_epoch
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_latched_window_end
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_lease_start_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_last_write_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_last_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_seq
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_eval_seq
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_aim
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_window_end
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_plan_import_w
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_import_ceiling_w
    type: uint32_t
    restore_value: no
    initial_value: '11000'
  - id: gentle_restore_next_attempt_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_ct0_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_ct1_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_ct0
    type: float
    restore_value: no
    initial_value: '0.0'
  - id: gentle_ct1
    type: float
    restore_value: no
    initial_value: '0.0'
  # Phase 2 step A2: the protective answer to an import above the ceiling. RAM only (a reboot ends the lease by the hold rule and starts clean).
  - id: gentle_last_drop_w
    type: int
    restore_value: no
    initial_value: '0'
  - id: gentle_protect_fail_count
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_alert
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_skip_write
    type: bool
    restore_value: no
    initial_value: 'false'
  # Phase 2 step A3: the TOU staging auto-load after a boot (0 pending, 1 loaded, 2 gave up). RAM only: nothing loads staging at boot by itself.
  - id: tou_autoload_state
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: tou_autoload_tries
    type: uint8_t
    restore_value: no
    initial_value: '0'

number:
""")),
    Edit(6, 'hunk 6: base lines 5321-5324: unit_of_measurement: "W"',
         _blk(r"""
    unit_of_measurement: "W"
    icon: "mdi:flash"

  # Manual Dump-to-Grid V1 controls. Staging only - these values are never
"""),
         _blk(r"""
    unit_of_measurement: "W"
    icon: "mdi:flash"

  # Gentle Smart Charging controls (gentle_charge). Staging only: they write nothing; START latches them for the lease. The
  # maximum current is the highest value a request may ask for (also capped by the original, register 210 and the plan's
  # ceiling); the minimum current is the floor (default 120 A for the first commissioning, never below 60 A).
  - platform: template
    name: "Gentle Charge Maximum Current"
    id: gentle_charge_max_current_a
    optimistic: true
    restore_value: true
    initial_value: 185
    min_value: 60
    max_value: 185
    step: 5
    unit_of_measurement: "A"
    icon: "mdi:current-ac"

  - platform: template
    name: "Gentle Charge Minimum Current"
    id: gentle_charge_min_current_a
    optimistic: true
    restore_value: true
    initial_value: 120
    min_value: 60
    max_value: 185
    step: 5
    unit_of_measurement: "A"
    icon: "mdi:current-ac"

  # Manual Dump-to-Grid V1 controls. Staging only - these values are never
""")),
    Edit(7, 'hunk 7: base lines 5909-5910: # Gentle Smart Charging: the arm for STARTING a lease. Writes nothing ',
         _blk(r"""

  # fcp2 (SG-36): the deliberate override for the gated "Restart" button - one
"""),
         _blk(r"""

  # Gentle Smart Charging: the arm for STARTING a lease. Writes nothing by itself and is turned off by the START (success or
  # rejection). restore_mode ALWAYS_OFF: never armed after a reboot. It is also TIME-BOUND (same shape as the Dump limits arm above):
  # valid for ONE START within ecco_gentle_arm_window_ms of being turned on, and turned off by the 5 s interval once that window has
  # passed, so a write enable left on by a Home Assistant or Wi-Fi failure (or a lost START press) can never authorise a later START.
  # turn_on_action only stamps the time the window counts from (a second turn-on restarts it).
  - platform: template
    name: "Gentle Charge Write Enable"
    id: gentle_charge_write_enable
    optimistic: true
    restore_mode: ALWAYS_OFF
    icon: "mdi:shield-key-outline"
    turn_on_action:
      - lambda: 'id(gentle_arm_ms) = millis();'

  # Gentle Smart Charging: the arm of the two operator recovery actions (Accept Current State / Force Restore Original). One
  # attempt per arm: every recovery press turns it off again. restore_mode ALWAYS_OFF.
  - platform: template
    name: "Gentle Charge Recovery Arm"
    id: gentle_charge_recovery_arm
    optimistic: true
    restore_mode: ALWAYS_OFF
    icon: "mdi:shield-key-outline"

  # fcp2 (SG-36): the deliberate override for the gated "Restart" button - one
""")),
    Edit(8, 'hunk 8: base lines 6281-6282: # Gentle Smart Charging (gentle_charge) flags. Read-only mirrors of th',
         _blk(r"""

text_sensor:
"""),
         _blk(r"""

  # Gentle Smart Charging (gentle_charge) flags. Read-only mirrors of the lease state.
  - platform: template
    name: "Gentle Charge Active"
    id: gentle_charge_active_sensor
    icon: "mdi:current-ac"
    lambda: |-
      return id(gentle_active_persisted);

  - platform: template
    name: "Gentle Charge Snapshot Valid"
    id: gentle_charge_snapshot_valid_sensor
    entity_category: diagnostic
    lambda: |-
      return id(gentle_snapshot_valid);

  - platform: template
    name: "Gentle Charge Operation In Progress"
    id: gentle_charge_operation_in_progress_sensor
    entity_category: diagnostic
    lambda: |-
      return id(gentle_operation_in_progress);

  - platform: template
    name: "Gentle Charge Operator Needed"
    id: gentle_charge_operator_needed_sensor
    entity_category: diagnostic
    lambda: |-
      return id(gentle_operator_needed) || id(gentle_recovery_metadata_corrupt);

  - platform: template
    name: "Gentle Charge Plan Lost"
    id: gentle_charge_plan_lost_sensor
    entity_category: diagnostic
    lambda: |-
      if (!id(gentle_snapshot_valid)) return false;
      uint32_t age = id(gentle_plan_last_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (millis() - id(gentle_plan_last_ms)) / 1000u;
      return ecco_gentle::plan_lost(age);

  - platform: template
    name: "Gentle Charge Holding"
    id: gentle_charge_holding_sensor
    icon: "mdi:timer-sand"
    lambda: |-
      return id(gentle_snapshot_valid) && id(gentle_holding);

  # Phase 2 step A2: standing conditions of the protective response (RAM only; the 15 s tick sets gentle_alert). ON = Home Assistant should alert.
  - platform: template
    name: "Gentle Charge Import Above Ceiling"
    id: gentle_charge_import_alert_sensor
    icon: "mdi:flash-alert"
    lambda: |-
      return id(gentle_snapshot_valid) && (id(gentle_alert) == ecco_gentle::R_IMPORT_AT_FLOOR || id(gentle_alert) == ecco_gentle::R_FORCED_CAP ||
                                           id(gentle_alert) == ecco_gentle::R_IMPORT_PROTECT_FAILED);

  - platform: template
    name: "Gentle Charge Monitor Blind"
    id: gentle_charge_monitor_blind_sensor
    icon: "mdi:eye-off-outline"
    lambda: |-
      return id(gentle_snapshot_valid) && id(gentle_alert) == ecco_gentle::R_CT_BLIND;

text_sensor:
""")),
    Edit(9, 'hunk 9: base lines 6488-6489: icon: "mdi:restart-alert"',
         _blk(r"""
    icon: "mdi:restart-alert"

"""),
         _blk(r"""
    icon: "mdi:restart-alert"

  # Gentle Smart Charging (gentle_charge). The status text keeps the closed vocabulary of Free Power / Dump to Grid (Inactive,
  # STARTING, ACTIVE - VERIFIED OK, HOLDING - , RESTORING, END REQUESTED, RESTORED OK - ..., OPERATOR DECISION REQUIRED,
  # RECOVERY BLOCKED, REJECTED - ); the readers match on the prefix.
  - platform: template
    name: "Gentle Charge Status"
    id: gentle_charge_status
    update_interval: never
    icon: "mdi:current-ac"

  # Restore due: the lease's own absolute timer (slot end + 10 minutes), independent of Home Assistant.
  - platform: template
    name: "Gentle Charge Ends At"
    id: gentle_charge_ends_at
    update_interval: 10s
    icon: "mdi:timer-sand"
    lambda: |-
      if (!id(gentle_snapshot_valid) || id(gentle_end_epoch) == 0) return std::string("Inactive");
      time_t raw = (time_t) id(gentle_end_epoch);
      struct tm tm_buf;
      localtime_r(&raw, &tm_buf);
      char b[32];
      strftime(b, sizeof(b), "%Y-%m-%d %H:%M:%S", &tm_buf);
      return std::string(b);

  # The last decision with its reason code, in the `CODE: text` format.
  - platform: template
    name: "Gentle Charge Last Reason"
    id: gentle_charge_last_reason_text
    update_interval: never
    icon: "mdi:message-text-outline"

  # Phase 2 step A2: the standing condition in words, the reason name first; "none" when nothing is raised.
  - platform: template
    name: "Gentle Charge Alert"
    id: gentle_charge_alert_text
    update_interval: 10s
    entity_category: diagnostic
    icon: "mdi:alert-outline"
    lambda: |-
      uint8_t a = id(gentle_snapshot_valid) ? id(gentle_alert) : (uint8_t) 0;
      if (a == ecco_gentle::R_NONE) return std::string("none");
      char b[200];
      snprintf(b, sizeof(b), "%s - %s", ecco_gentle::reason_name(a),
               a == ecco_gentle::R_IMPORT_AT_FLOOR ? "import above the ceiling at the floor current; register 230 cannot reduce it further" :
               a == ecco_gentle::R_FORCED_CAP ? "import above the ceiling and the budget of forced decreases is spent" :
               a == ecco_gentle::R_IMPORT_PROTECT_FAILED ? "a protective decrease failed or cannot be made safely; import may stay above the ceiling" :
               a == ecco_gentle::R_CT_BLIND ? "the grid CT has been stale for more than 90 s while the lease holds a value; import is not monitored" :
               "unknown condition");
      return std::string(b);

  # Phase 2 step A3: whether the TOU staging was loaded after this boot (read-only; the Apply guard is unchanged: it needs a Load first).
  - platform: template
    name: "TOU Staging Auto Load"
    id: tou_staging_autoload_status
    update_interval: 10s
    entity_category: diagnostic
    icon: "mdi:tray-arrow-down"
    lambda: |-
      // the real state of the six slot flags is shown with the auto-load result: Free Power / Dump to Grid clear them when they take the TOU table
      unsigned n = (id(manual_slot1_staging_loaded) ? 1u : 0u) + (id(manual_slot2_staging_loaded) ? 1u : 0u) + (id(manual_slot3_staging_loaded) ? 1u : 0u) +
                   (id(manual_slot4_staging_loaded) ? 1u : 0u) + (id(manual_slot5_staging_loaded) ? 1u : 0u) + (id(manual_slot6_staging_loaded) ? 1u : 0u);
      char b[160];
      if (id(tou_autoload_state) == 1) {
        snprintf(b, sizeof(b), "Loaded since boot - %u of 6 TOU slots are in manual staging now", n);
      } else if (id(tou_autoload_state) == 2) {
        snprintf(b, sizeof(b), "NOT auto-loaded: gave up after 10 minutes (see Manual Config Last Result); %u of 6 slots in staging - press Load All Current TOU Slots To Manual Staging", n);
      } else {
        snprintf(b, sizeof(b), "Pending - staging not loaded since boot (attempt %u of 10)", (unsigned) id(tou_autoload_tries));
      }
      return std::string(b);

""")),
    Edit(10, 'hunk 10: base lines 7366-7366: return (float) id(free_power_recovery_accept_successes);',
         _blk(r"""
      return (float) id(free_power_recovery_accept_successes);
"""),
         _blk(r"""
      return (float) id(free_power_recovery_accept_successes);

  # Gentle Smart Charging (gentle_charge) measurements of the lease (NaN while no lease is owed).
  - platform: template
    name: "Gentle Charge Commanded Current"
    id: gentle_charge_commanded_a_sensor
    unit_of_measurement: "A"
    accuracy_decimals: 0
    update_interval: 10s
    lambda: |-
      if (!id(gentle_snapshot_valid)) return NAN;
      return (float) id(gentle_v_a);

  - platform: template
    name: "Gentle Charge Original Current"
    id: gentle_charge_original_a_sensor
    unit_of_measurement: "A"
    accuracy_decimals: 0
    update_interval: 10s
    lambda: |-
      if (!id(gentle_snapshot_valid)) return NAN;
      return (float) id(gentle_orig_a);

  - platform: template
    name: "Gentle Charge Pending Current"
    id: gentle_charge_pending_a_sensor
    unit_of_measurement: "A"
    accuracy_decimals: 0
    update_interval: 10s
    lambda: |-
      if (!id(gentle_snapshot_valid)) return NAN;
      return (float) id(gentle_p_a);

  - platform: template
    name: "Gentle Charge Changes This Lease"
    id: gentle_charge_changes_sensor
    accuracy_decimals: 0
    update_interval: 10s
    entity_category: diagnostic
    lambda: |-
      return (float) id(gentle_changes);

  - platform: template
    name: "Gentle Charge Forced Decreases"
    id: gentle_charge_forced_sensor
    accuracy_decimals: 0
    update_interval: 10s
    entity_category: diagnostic
    lambda: |-
      return (float) id(gentle_forced_writes);

  - platform: template
    name: "Gentle Charge Writes Tonight"
    id: gentle_charge_writes_tonight_sensor
    accuracy_decimals: 0
    update_interval: 10s
    entity_category: diagnostic
    lambda: |-
      return (float) id(gentle_writes_total);

  - platform: template
    name: "Gentle Charge Plan Age"
    id: gentle_charge_plan_age_sensor
    unit_of_measurement: "s"
    accuracy_decimals: 0
    update_interval: 10s
    entity_category: diagnostic
    lambda: |-
      if (id(gentle_plan_last_ms) == 0) return NAN;
      return (float) ((uint32_t) (millis() - id(gentle_plan_last_ms)) / 1000u);

  - platform: template
    name: "Gentle Charge Import Ceiling In Force"
    id: gentle_charge_import_ceiling_sensor
    unit_of_measurement: "W"
    accuracy_decimals: 0
    update_interval: 10s
    entity_category: diagnostic
    lambda: |-
      if (!id(gentle_snapshot_valid)) return NAN;
      return (float) id(gentle_import_ceiling_w);
""")),
    Edit(11, 'hunk 11: base lines 8852-8853: !id(free_power_recovery_metadata_corrupt) &&',
         _blk(r"""
                !id(free_power_recovery_metadata_corrupt) &&
                id(configuration_online).state &&
"""),
         _blk(r"""
                !id(free_power_recovery_metadata_corrupt) &&
                // gcl1 (Gentle Smart Charging): register 230 is owned by the Gentle lease or its restore.
                !id(gentle_active_persisted) &&
                !id(gentle_snapshot_valid) &&
                !id(gentle_operation_in_progress) &&
                id(configuration_online).state &&
""")),
    Edit(12, 'hunk 12: base lines 13724-13725: !id(inverter_modbus)->tx_blocked() &&',
         _blk(r"""
                !id(inverter_modbus)->tx_blocked() &&
                valid_hhmm(start) &&
"""),
         _blk(r"""
                !id(inverter_modbus)->tx_blocked() &&
                // gcl1 (Gentle Smart Charging): register 230 is owned by the Gentle lease or its restore.
                !id(gentle_active_persisted) &&
                !id(gentle_snapshot_valid) &&
                !id(gentle_operation_in_progress) &&
                !id(gentle_recovery_metadata_corrupt) &&
                valid_hhmm(start) &&
""")),
    Edit(13, 'hunk 13: base lines 14102-14121: - if:',
         _blk(r"""
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) {
"""),
         _blk(r"""
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(gentle_active_persisted) || id(gentle_snapshot_valid) || id(gentle_operation_in_progress) ||
                    id(gentle_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Gentle Charge lease/recovery owns inverter register 230");
                } else
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) {
""")),
    Edit(14, 'hunk 14: base lines 14206-14215: !id(dump_operation_in_progress) &&',
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot2_start_hhmm).state);
"""),
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     // gcl1 (Gentle Smart Charging): register 230 is owned by the Gentle lease or its restore.
                     !id(gentle_active_persisted) &&
                     !id(gentle_snapshot_valid) &&
                     !id(gentle_operation_in_progress) &&
                     !id(gentle_recovery_metadata_corrupt) &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot2_start_hhmm).state);
""")),
    Edit(15, 'hunk 15: base lines 14516-14538: ESP_LOGE("manual_config", "Slot 2 verification read got a non-standard',
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 2 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
"""),
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 2 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(gentle_active_persisted) || id(gentle_snapshot_valid) || id(gentle_operation_in_progress) ||
                    id(gentle_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Gentle Charge lease/recovery owns inverter register 230");
                } else
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
""")),
    Edit(16, 'hunk 16: base lines 14596-14605: !id(dump_operation_in_progress) &&',
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot3_start_hhmm).state);
"""),
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     // gcl1 (Gentle Smart Charging): register 230 is owned by the Gentle lease or its restore.
                     !id(gentle_active_persisted) &&
                     !id(gentle_snapshot_valid) &&
                     !id(gentle_operation_in_progress) &&
                     !id(gentle_recovery_metadata_corrupt) &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot3_start_hhmm).state);
""")),
    Edit(17, 'hunk 17: base lines 14906-14928: ESP_LOGE("manual_config", "Slot 3 verification read got a non-standard',
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 3 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
"""),
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 3 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(gentle_active_persisted) || id(gentle_snapshot_valid) || id(gentle_operation_in_progress) ||
                    id(gentle_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Gentle Charge lease/recovery owns inverter register 230");
                } else
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
""")),
    Edit(18, 'hunk 18: base lines 14986-14995: !id(dump_operation_in_progress) &&',
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot4_start_hhmm).state);
"""),
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     // gcl1 (Gentle Smart Charging): register 230 is owned by the Gentle lease or its restore.
                     !id(gentle_active_persisted) &&
                     !id(gentle_snapshot_valid) &&
                     !id(gentle_operation_in_progress) &&
                     !id(gentle_recovery_metadata_corrupt) &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot4_start_hhmm).state);
""")),
    Edit(19, 'hunk 19: base lines 15296-15318: ESP_LOGE("manual_config", "Slot 4 verification read got a non-standard',
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 4 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
"""),
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 4 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(gentle_active_persisted) || id(gentle_snapshot_valid) || id(gentle_operation_in_progress) ||
                    id(gentle_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Gentle Charge lease/recovery owns inverter register 230");
                } else
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
""")),
    Edit(20, 'hunk 20: base lines 15376-15385: !id(dump_operation_in_progress) &&',
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot5_start_hhmm).state);
"""),
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     // gcl1 (Gentle Smart Charging): register 230 is owned by the Gentle lease or its restore.
                     !id(gentle_active_persisted) &&
                     !id(gentle_snapshot_valid) &&
                     !id(gentle_operation_in_progress) &&
                     !id(gentle_recovery_metadata_corrupt) &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot5_start_hhmm).state);
""")),
    Edit(21, 'hunk 21: base lines 15686-15708: ESP_LOGE("manual_config", "Slot 5 verification read got a non-standard',
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 5 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
"""),
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 5 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(gentle_active_persisted) || id(gentle_snapshot_valid) || id(gentle_operation_in_progress) ||
                    id(gentle_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Gentle Charge lease/recovery owns inverter register 230");
                } else
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
""")),
    Edit(22, 'hunk 22: base lines 15766-15775: !id(dump_operation_in_progress) &&',
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot6_start_hhmm).state);
"""),
         _blk(r"""
                     !id(dump_operation_in_progress) &&
                     !id(dump_recovery_metadata_corrupt) &&
                     !id(reg244_apply_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked() &&
                     // gcl1 (Gentle Smart Charging): register 230 is owned by the Gentle lease or its restore.
                     !id(gentle_active_persisted) &&
                     !id(gentle_snapshot_valid) &&
                     !id(gentle_operation_in_progress) &&
                     !id(gentle_recovery_metadata_corrupt) &&
                     valid_hhmm(start) && valid_hhmm(end) && start != end &&
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot6_start_hhmm).state);
""")),
    Edit(23, 'hunk 23: base lines 16103-16125: ESP_LOGE("manual_config", "Slot 6 verification read got a non-standard',
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 6 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
"""),
         _blk(r"""
                              ESP_LOGE("manual_config", "Slot 6 verification read got a non-standard reply (on_custom_response)");
                  - delay: 900ms
                  - if:
                      condition:
                        lambda: |-
                          return !id(manual_write_in_progress);
                      then:
                        - script.execute:
                            id: poll_inverter_configuration
          else:
            - lambda: |-
                bool was_armed = id(manual_config_write_enable).state;
                if (id(gentle_active_persisted) || id(gentle_snapshot_valid) || id(gentle_operation_in_progress) ||
                    id(gentle_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Gentle Charge lease/recovery owns inverter register 230");
                } else
                if (id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt)) {
                  id(manual_config_last_result).publish_state("REJECTED - Free Power or Dump to Grid override/recovery owns TOU settings");
                } else if (id(reg244_apply_in_progress)) {
                  id(manual_config_last_result).publish_state("REJECTED - Register 244 proof transaction in progress");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(manual_config_last_result).publish_state("REJECTED - Modbus bus busy with another transaction; try again shortly");
                }
                else if (!id(manual_config_raw_cache_valid)) id(manual_config_last_result).publish_state("REJECTED - no fresh configuration raw cache; refresh configuration first");
                else if (!id(configuration_online).state) id(manual_config_last_result).publish_state("REJECTED - inverter configuration is offline");
""")),
    Edit(24, 'hunk 24: base lines 17041-17042: !id(dump_snapshot_valid) &&',
         _blk(r"""
                !id(dump_snapshot_valid) &&
                // Bus quiescence gate: refuse to start a fresh transaction
"""),
         _blk(r"""
                !id(dump_snapshot_valid) &&
                !id(gentle_active_persisted) &&
                !id(gentle_snapshot_valid) &&
                !id(gentle_operation_in_progress) &&
                // Bus quiescence gate: refuse to start a fresh transaction
""")),
    Edit(25, 'hunk 25: base lines 18053-18055: !id(dump_snapshot_valid) &&',
         _blk(r"""
                !id(dump_snapshot_valid) &&
                !id(dump_operation_in_progress) &&
                !id(manual_write_in_progress) &&
"""),
         _blk(r"""
                !id(dump_snapshot_valid) &&
                !id(dump_operation_in_progress) &&
                !id(gentle_active_persisted) &&
                !id(gentle_snapshot_valid) &&
                !id(gentle_operation_in_progress) &&
                !id(manual_write_in_progress) &&
""")),
    Edit(26, 'hunk 26: base lines 18071-18072: !id(dump_recovery_metadata_corrupt) &&',
         _blk(r"""
                !id(dump_recovery_metadata_corrupt) &&
                id(configuration_online).state &&
"""),
         _blk(r"""
                !id(dump_recovery_metadata_corrupt) &&
                !id(gentle_recovery_metadata_corrupt) &&
                id(configuration_online).state &&
""")),
    Edit(27, 'hunk 27: base lines 20647-20647: r = "a Dump to Grid transaction is in progress";',
         _blk(r"""
            r = "a Dump to Grid transaction is in progress";
"""),
         _blk(r"""
            r = "a Dump to Grid transaction is in progress";
          } else if (id(gentle_operation_in_progress)) {
            r = "a Gentle Charge transaction is in progress";
""")),
    Edit(28, 'hunk 28: base lines 20668-20668: r = "a Free Power recovery decision is outstanding";',
         _blk(r"""
              r = "a Free Power recovery decision is outstanding";
"""),
         _blk(r"""
              r = "a Free Power recovery decision is outstanding";
            } else if (id(gentle_snapshot_valid) || id(gentle_marker_state) != ecco_durable::MARKER_CLEAR) {
              r = (id(gentle_active_persisted) && !id(gentle_restore_requested)) ? "a Gentle Charge lease is active" : "a Gentle Charge restore is owed";
            } else if (id(gentle_operator_needed) || id(gentle_recovery_metadata_corrupt)) {
              r = "a Gentle Charge recovery decision is outstanding";
""")),
    Edit(29, 'hunk 29: base lines 20733-20733: id(free_power_snapshot_valid) || id(free_power_marker_state) != ecco_d',
         _blk(r"""
                     id(free_power_snapshot_valid) || id(free_power_marker_state) != ecco_durable::MARKER_CLEAR ||
"""),
         _blk(r"""
                     id(free_power_snapshot_valid) || id(free_power_marker_state) != ecco_durable::MARKER_CLEAR ||
                     id(gentle_snapshot_valid) || id(gentle_marker_state) != ecco_durable::MARKER_CLEAR ||
""")),
    Edit(30, 'hunk 30: base lines 21257-21259: id(dump_operation_in_progress) = false;',
         _blk(r"""
                id(dump_operation_in_progress) = false;
                id(manual_write_in_progress) = false;

"""),
         _blk(r"""
                id(dump_operation_in_progress) = false;
                id(manual_write_in_progress) = false;

  # ===========================================================================================================================
  # Gentle Smart Charging (gentle_charge): register 230 ONLY. The scripts below are adapted from the Dump to Grid transaction
  # (start, tick, restore, end request, recovery) and its Dump V2 write-ahead evidence; every decision is made by the pure core
  # ecco_gentle:: (firmware/include/ecco_gentle_charge.h). The only inverter write is ONE FC16 of ONE word at register 230 (never
  # 210, 211, a TOU register or any other register); START writes nothing; the restore is ONE exact write of the original.
  # Never armed by default: START needs gentle_charge_write_enable (ALWAYS_OFF).
  # ===========================================================================================================================

  # `CODE: text` decision log: the last-reason sensor, the durable record's last_reason byte (at the next commit) and the log.
  - id: gentle_charge_note
    mode: queued
    parameters:
      code: int
      detail: string
    then:
      - lambda: |-
          id(gentle_last_reason) = (uint8_t) code;
          std::string t = std::string(ecco_gentle::reason_name((uint8_t) code)) + ": " + detail;
          id(gentle_charge_last_reason_text).publish_state(t);
          ESP_LOGI("gentle_charge", "%s", t.c_str());

  # START GENTLE CHARGE. The arm is the write enable AND its time window: the switch must be on and must have been turned on no more than
  # ecco_gentle_arm_window_ms ago (the Dump limits arm's own check: (uint32_t) (millis() - stamp) <= window, wrap-safe). The switch is cleared
  # first, whatever the outcome, so one arm authorises one START; a START past the window is refused through the same not-armed path.
  - id: gentle_charge_start
    mode: single
    then:
      - lambda: |-
          id(gentle_start_armed) = id(gentle_charge_write_enable).state &&
                                   (uint32_t) (millis() - id(gentle_arm_ms)) <= ${ecco_gentle_arm_window_ms}UL;
          id(gentle_charge_write_enable).turn_off();
      - if:
          condition:
            lambda: |-
              return id(gentle_start_armed) &&
                     !id(gentle_operation_in_progress) &&
                     !id(manual_write_in_progress) &&
                     !id(correction_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked();
          then:
            - lambda: |-
                id(gentle_operation_in_progress) = true;
                id(manual_write_in_progress) = true;
                id(gentle_write_failed) = false;
                id(gentle_op_terminal) = false;
                id(gentle_read_ok) = false;
                id(gentle_live210) = 0;
                id(gentle_live_a) = 0;
                id(gentle_charge_status).publish_state("STARTING - reading registers 210 and 230");
                ESP_LOGW("gentle_charge", "Starting Gentle Charge: fresh read of registers 210 and 230");
            - modbus_client.read_holding_registers:
                modbus_id: inverter_modbus
                address: 0x01
                start_address: 210
                count: 21
                on_response:
                  then:
                    - lambda: |-
                        id(gentle_op_terminal) = true;
                        if (!id(gentle_operation_in_progress)) return;
                        id(gentle_live210) = values[0];
                        id(gentle_live_a) = values[20];
                        id(gentle_read_ok) = true;
                on_error:
                  then:
                    - lambda: |-
                        id(gentle_op_terminal) = true;
                        if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                on_no_response:
                  then:
                    - lambda: |-
                        id(gentle_op_terminal) = true;
                        if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                on_not_sent:
                  then:
                    - lambda: |-
                        id(gentle_op_terminal) = true;
                        if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
            - wait_until:
                condition:
                  lambda: 'return id(gentle_op_terminal);'
                timeout: 3000ms
            - lambda: |-
                if (!id(gentle_op_terminal)) {
                  id(gentle_write_failed) = true;
                  ESP_LOGE("gentle_charge", "Start read of registers 210-230 did not reach a terminal state");
                }
            - lambda: |-
                // START decision: the pure core decides (start_check); this lambda only gathers its inputs, then snapshots durably.
                uint32_t ms = millis();
                bool tt = id(ntp_synced) && id(ntp_time).now().is_valid();
                uint32_t now_ep = tt ? (uint32_t) id(ntp_time).now().timestamp : 0u;
                uint32_t plan_age = id(gentle_plan_last_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_plan_last_ms)) / 1000u;
                bool tele = ecco_gentle::fresh(ms, id(dump_soc_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                            ecco_gentle::fresh(ms, id(dump_grid_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                            ecco_gentle::fresh(ms, id(dump_bp_last_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                            id(ecco_battery_soc).has_state() && id(configuration_online).state &&
                            id(ecco_battery_voltage).state >= 40.0f && id(ecco_battery_voltage).state <= 65.0f;
                // the warning word is published as 8 hex digits and the fault word as 16 (poll_inverter_telemetry): all zero = none
                bool warn_clear = id(ecco_inverter_warning).has_state() && id(ecco_inverter_warning).state == "00000000";
                bool fault_clear = id(ecco_inverter_fault).has_state() && id(ecco_inverter_fault).state == "0000000000000000";
                ecco_gentle::StartIn s{};
                s.armed = id(gentle_start_armed);
                s.other_lease_or_owed =
                    id(free_power_active_persisted) || id(free_power_snapshot_valid) || id(free_power_operation_in_progress) ||
                    id(free_power_recovery_metadata_corrupt) || id(free_power_restore_requested) ||
                    id(free_power_recovery_force_in_progress) || id(free_power_recovery_accept_in_progress) ||
                    id(dump_active_persisted) || id(dump_snapshot_valid) || id(dump_operation_in_progress) ||
                    id(dump_recovery_metadata_corrupt) ||
                    id(reg244_snapshot_valid) || id(reg244_apply_in_progress) || id(reg244_recovery_metadata_corrupt) ||
                    id(correction_in_progress);
                s.gentle_restore_owed = id(gentle_snapshot_valid) || id(gentle_active_persisted) || id(gentle_recovery_metadata_corrupt) ||
                                        id(gentle_operator_needed) || id(gentle_marker_state) != ecco_durable::MARKER_CLEAR;
                s.time_trusted = tt;
                s.telemetry_fresh = tele;
                s.grid_connected = id(ecco_grid_connected).has_state() && id(ecco_grid_connected).state;
                s.inverter_fault = !(warn_clear && fault_clear);
                s.reg210_fresh = id(gentle_read_ok) && !id(gentle_write_failed);
                s.reg230_fresh = id(gentle_read_ok) && !id(gentle_write_failed);
                s.reg230_a = id(gentle_live_a);
                s.plan_valid = id(gentle_plan_have) && !ecco_gentle::plan_lost(plan_age);
                uint8_t verdict = ecco_gentle::start_check(s);
                if (verdict != ecco_gentle::R_ACCEPT) {
                  id(gentle_operation_in_progress) = false;
                  id(manual_write_in_progress) = false;
                  id(gentle_charge_status).publish_state(std::string(ecco_gentle::kStatusRejected) + ecco_gentle::reason_name(verdict));
                  id(gentle_charge_note).execute((int) verdict, std::string("START refused; nothing written"));
                  ESP_LOGW("gentle_charge", "START refused: %s", ecco_gentle::reason_name(verdict));
                  return;
                }
                // Phase A / B: the retry reset, the snapshot record (data) and the RESTORE_REQUIRED marker, BEFORE anything else. START writes NOTHING
                // to the inverter, so a failure here leaves no obligation and no inverter change.
                ecco_gentle::Evidence e = ecco_gentle::ev_start(id(gentle_live_a));
                uint32_t end_epoch = id(gentle_plan_window_end) + ecco_gentle::kHoldGraceS;
                ecco_gentle::GentleChargeRetryState clean_retry{};
                clean_retry.operator_needed = 0;
                bool ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_RETRY_TAG), clean_retry);
                ecco_gentle::GentleChargeData data = ecco_gentle::make_record(end_epoch, false, false, e, 0, ecco_gentle::R_NONE);
                ok = ok && ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_DATA_TAG), data);
                ecco_durable::ValidMarker marker{};
                marker.magic = ecco_durable::VALID_MARKER_MAGIC;
                marker.state = ecco_durable::MARKER_RESTORE_REQUIRED;
                ok = ok && ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_VALID_TAG), marker);
                if (!ok) {
                  id(gentle_operation_in_progress) = false;
                  id(manual_write_in_progress) = false;
                  id(gentle_charge_status).publish_state("START FAILED - could not durably commit the snapshot; nothing written");
                  ESP_LOGE("gentle_charge", "Durable snapshot commit FAILED - aborting before any inverter write");
                  return;
                }
                id(gentle_snapshot_valid) = true;
                id(gentle_marker_state) = ecco_durable::MARKER_RESTORE_REQUIRED;
                id(gentle_orig_a) = e.o;
                id(gentle_v_a) = e.v;
                id(gentle_p_a) = e.p;
                id(gentle_q_a) = e.q;
                id(gentle_end_epoch) = end_epoch;
                id(gentle_start_epoch) = now_ep;
                id(gentle_lease_start_ms) = ms;
                id(gentle_latched_window_end) = id(gentle_plan_window_end);
                id(gentle_max_a) = (uint16_t) lroundf(id(gentle_charge_max_current_a).state);
                id(gentle_floor_a) = (uint16_t) lroundf(id(gentle_charge_min_current_a).state);
                id(gentle_import_ceiling_w) = ecco_gentle::import_ceiling_latch(id(gentle_plan_import_w));
                id(gentle_changes) = 0;
                id(gentle_ordinary_writes) = 0;
                id(gentle_forced_writes) = 0;
                id(gentle_writes_total) = 0;
                id(gentle_last_write_ms) = 0;
                id(gentle_plan_eval_seq) = id(gentle_plan_seq);
                id(gentle_holding) = false;
                id(gentle_boot_open) = false;
                id(gentle_verify_failed) = false;
                id(gentle_restore_requested) = false;
                id(gentle_operator_needed) = false;
                id(gentle_ct0_ms) = 0;
                id(gentle_ct1_ms) = 0;
                id(gentle_low_frames) = 0;
                id(gentle_seen_charging) = false;
                id(gentle_prev_soc) = 255;
                id(gentle_comms_restore_attempts) = 0;
                id(gentle_verify_mismatch_count) = 0;
                id(gentle_restore_next_attempt_ms) = 0;
                id(gentle_end_cause) = 0;
                id(gentle_protect_fail_count) = 0;
                id(gentle_last_drop_w) = 0;
                id(gentle_alert) = 0;
                // Phase C: the ACTIVE re-commit. If it fails the lease never ran: the restore path (live == original) clears it.
                data = ecco_gentle::make_record(end_epoch, true, false, e, 0, ecco_gentle::R_ACCEPT);
                bool active_ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_DATA_TAG), data);
                id(gentle_operation_in_progress) = false;
                id(manual_write_in_progress) = false;
                if (active_ok) {
                  id(gentle_active_persisted) = true;
                  char msg[96];
                  snprintf(msg, sizeof(msg), "%s; holding %u A", ecco_gentle::kStatusActive, (unsigned) id(gentle_orig_a));
                  id(gentle_charge_status).publish_state(msg);
                  id(gentle_charge_note).execute((int) ecco_gentle::R_ACCEPT, std::string("lease started; nothing written to the inverter"));
                  ESP_LOGI("gentle_charge", "Gentle Charge lease started: original %u A, restore due epoch %u", (unsigned) id(gentle_orig_a), (unsigned) end_epoch);
                } else {
                  id(gentle_restore_requested) = true;
                  id(gentle_charge_status).publish_state("START FAILED - could not durably activate the lease; nothing written, clearing the snapshot");
                  ESP_LOGE("gentle_charge", "Durable activation commit FAILED - the restore path clears the snapshot (nothing was written)");
                }
          else:
            - lambda: |-
                if (!id(gentle_start_armed)) {
                  id(gentle_charge_status).publish_state(std::string(ecco_gentle::kStatusRejected) + ecco_gentle::reason_name(ecco_gentle::R_START_NOT_ARMED) + " - turn on Gentle Charge Write Enable first");
                  id(gentle_charge_note).execute((int) ecco_gentle::R_START_NOT_ARMED, std::string("START refused; arm Gentle Charge Write Enable first"));
                } else {
                  id(gentle_charge_status).publish_state(std::string(ecco_gentle::kStatusRejected) + ecco_gentle::reason_name(ecco_gentle::R_BUS_BUSY) + " - another inverter operation or write is active");
                  id(gentle_charge_note).execute((int) ecco_gentle::R_BUS_BUSY, std::string("START refused; the bus or the write lock is busy"));
                }
                ESP_LOGW("gentle_charge", "START refused at the gate");

  - id: gentle_charge_apply
    mode: single
    parameters:
      request: int
      src: int
    then:
      - lambda: |-
          // One change of register 230. Taken only when the lease is live, the shared write mutex is free and the bus is quiet (as every
          // other writer); otherwise nothing happens (a plan request is asked again by Home Assistant with the next plan).
          id(gentle_apply_go) = false;
          id(gentle_write_failed) = false;
          id(gentle_foreign) = false;
          id(gentle_write_cancelled) = false;
          id(gentle_evidence_commit_failed) = false;
          id(gentle_read_ok) = false;
          id(gentle_op_terminal) = false;
          id(gentle_live210) = 0;
          id(gentle_skip_write) = false;
          // A PLAN change needs a healthy lease (ACTIVE: not ending, not holding). The dongle's own PROTECTIVE decrease (src = IMPORT) also runs while the
          // lease holds a lowered value: HOLDING, and a restore that the import test holds back (restore requested AND holding); never while a restore runs.
          bool lease_live = id(gentle_active_persisted) && id(gentle_snapshot_valid) && id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED &&
                            !id(gentle_recovery_metadata_corrupt) && !id(gentle_operator_needed) &&
                            (src == ecco_gentle::SRC_IMPORT ? (!id(gentle_restore_requested) || id(gentle_holding))
                                                            : (!id(gentle_restore_requested) && !id(gentle_holding)));
          bool bus = !id(gentle_operation_in_progress) && !id(manual_write_in_progress) && !id(correction_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() && !id(inverter_modbus)->tx_blocked();
          if (!lease_live) {
            id(gentle_charge_note).execute((int) ecco_gentle::R_NOT_ACTIVE, std::string("no live lease; nothing written"));
            return;
          }
          if (!bus) {
            id(gentle_charge_note).execute((int) ecco_gentle::R_BUS_BUSY, std::string("the inverter bus or the write lock is busy; will ask again"));
            return;
          }
          id(gentle_operation_in_progress) = true;
          id(manual_write_in_progress) = true;
          id(gentle_apply_go) = true;
      - if:
          condition:
            lambda: 'return id(gentle_apply_go);'
          then:
            # The protective source (src = IMPORT) never consults register 210: its answer is a decrease of the value in force and must not depend on
            # one more Modbus read. A plan change still reads 210 fresh just before (check_request).
            - if:
                condition:
                  lambda: 'return src != ecco_gentle::SRC_IMPORT;'
                then:
                - modbus_client.read_holding_registers:
                    modbus_id: inverter_modbus
                    address: 0x01
                    start_address: 210
                    count: 1
                    on_response:
                      then:
                        - lambda: |-
                            id(gentle_op_terminal) = true;
                            if (!id(gentle_operation_in_progress)) return;
                            id(gentle_live210) = values[0];
                            id(gentle_read_ok) = true;
                    on_error:
                      then:
                        - lambda: |-
                            id(gentle_op_terminal) = true;
                            if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                    on_no_response:
                      then:
                        - lambda: |-
                            id(gentle_op_terminal) = true;
                            if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                    on_not_sent:
                      then:
                        - lambda: |-
                            id(gentle_op_terminal) = true;
                            if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                - wait_until:
                    condition:
                      lambda: 'return id(gentle_op_terminal);'
                    timeout: 3000ms
                - lambda: |-
                    if (!id(gentle_op_terminal)) {
                      id(gentle_write_failed) = true;
                      ESP_LOGE("gentle_charge", "Read of register 210 did not reach a terminal state");
                    }
            - lambda: |-
                // The pure core judges the request with register 210 read fresh just before (check_request). A refused request writes NOTHING and
                // leaves register 230 unchanged; it is never clamped.
                uint32_t ms = millis();
                bool tt = id(ntp_synced) && id(ntp_time).now().is_valid();
                uint32_t now_ep = tt ? (uint32_t) id(ntp_time).now().timestamp : 0u;
                bool soc_ok = ecco_gentle::fresh(ms, id(dump_soc_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                              id(ecco_battery_soc).has_state() && !std::isnan(id(ecco_battery_soc).state);
                float socf = soc_ok ? id(ecco_battery_soc).state : 0.0f;
                ecco_gentle::RequestIn r{};
                // a plan change is judged on an ACTIVE lease (an END that lands while 210 is read is caught by the last check before the write); the
                // dongle's own protective decrease is also admitted while the lease holds a lowered value (HOLDING, or a restore held back)
                r.lease_state = src != ecco_gentle::SRC_IMPORT ? ecco_gentle::LS_ACTIVE
                                : id(gentle_restore_requested) ? ecco_gentle::LS_RESTORING : id(gentle_holding) ? ecco_gentle::LS_HOLDING : ecco_gentle::LS_ACTIVE;
                r.src = (uint8_t) src;
                r.request_a = (uint16_t) request;
                r.orig_a = id(gentle_orig_a);
                r.v_a = id(gentle_v_a);
                r.max_a = id(gentle_max_a);
                r.floor_a = id(gentle_floor_a);
                r.plan_ceiling_a = id(gentle_plan_ceiling);
                r.plan_floor_a = id(gentle_plan_floor);
                r.reg210_fresh = id(gentle_read_ok) && !id(gentle_write_failed);
                r.reg210_a = id(gentle_live210);
                r.time_trusted = tt;
                r.soc_fresh = soc_ok;
                r.bus_ok = true;
                r.plan_age_s = id(gentle_plan_last_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_plan_last_ms)) / 1000u;
                r.plan_seq = id(gentle_plan_seq);
                r.last_eval_seq = id(gentle_plan_eval_seq);
                r.since_last_write_s = id(gentle_last_write_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_last_write_ms)) / 1000u;
                r.ordinary_writes = id(gentle_ordinary_writes);
                r.forced_writes = id(gentle_forced_writes);
                r.now_epoch = now_ep;
                r.aim_epoch = id(gentle_plan_aim);
                r.soc = (uint8_t) lroundf(socf);
                r.target_soc = id(gentle_plan_target) == 0 ? (uint8_t) 100 : id(gentle_plan_target);
                ecco_gentle::RequestOut out = ecco_gentle::check_request(r);
                if (src == ecco_gentle::SRC_PLAN) id(gentle_plan_eval_seq) = id(gentle_plan_seq);
                if (out.reason != ecco_gentle::R_ACCEPT) {
                  char d[120];
                  snprintf(d, sizeof(d), "request %u A refused with %u A in force; nothing written, register 230 unchanged", (unsigned) request, (unsigned) id(gentle_v_a));
                  id(gentle_charge_note).execute((int) out.reason, std::string(d));
                  id(gentle_write_failed) = false;
                  id(gentle_apply_go) = false;
                  id(gentle_operation_in_progress) = false;
                  id(manual_write_in_progress) = false;
                  return;
                }
                id(gentle_pending_forced) = out.forced;
                // Write-ahead evidence (Dump V2): {V, P} is committed durably BEFORE the ownership read and the write. If the commit fails neither
                // the read nor the write is issued. A power cut can then only leave register 230 at O, V or P (or Q).
                ecco_gentle::Evidence e0{};
                e0.o = id(gentle_orig_a);
                e0.v = id(gentle_v_a);
                e0.p = id(gentle_p_a);
                e0.q = id(gentle_q_a);
                ecco_gentle::Evidence e = ecco_gentle::ev_before_write(e0, (uint16_t) request);
                id(gentle_p_a) = e.p;
                // an END that arrived while the 210 read was in flight keeps its cause durable (last_reason): this commit must not turn it into R_ACCEPT
                ecco_gentle::GentleChargeData data = ecco_gentle::make_record(id(gentle_end_epoch), id(gentle_active_persisted), id(gentle_restore_requested), e, id(gentle_changes), id(gentle_restore_requested) ? id(gentle_end_cause) : (uint8_t) ecco_gentle::R_ACCEPT);
                if (!ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_DATA_TAG), data)) {
                  id(gentle_evidence_commit_failed) = true;
                  id(gentle_write_failed) = true;
                  ESP_LOGE("gentle_charge", "Could not durably record the next register-230 value before writing it - no read, no write");
                }
            - if:
                condition:
                  lambda: 'return id(gentle_apply_go) && !id(gentle_write_failed);'
                then:
                  - lambda: |-
                      id(gentle_op_terminal) = false;
                      id(gentle_read_ok) = false;
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      count: 1
                      on_response:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (!id(gentle_operation_in_progress)) return;
                              id(gentle_live_a) = values[0];
                              id(gentle_read_ok) = true;
                      on_error:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                      on_no_response:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                      on_not_sent:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                  - wait_until:
                      condition:
                        lambda: 'return id(gentle_op_terminal);'
                      timeout: 3000ms
                  - lambda: |-
                      if (!id(gentle_op_terminal)) {
                        id(gentle_write_failed) = true;
                        ESP_LOGE("gentle_charge", "Ownership read of register 230 did not reach a terminal state");
                      }
                  - lambda: |-
                      if (!id(gentle_op_terminal)) id(gentle_write_failed) = true;
                      uint8_t pw = ecco_gentle::prewrite_check(id(gentle_read_ok) && !id(gentle_write_failed), id(gentle_live_a), id(gentle_v_a), id(gentle_p_a));
                      if (pw == ecco_gentle::PW_ALREADY) {
                        // an earlier attempt of ours at this same value already landed (its answer was lost): nothing to write, the exact reread below confirms it
                        id(gentle_skip_write) = true;
                        ESP_LOGW("gentle_charge", "Ownership read: register 230 already reads %u A, the pending value of an earlier attempt - not written again, verified by reread", (unsigned) id(gentle_live_a));
                      } else if (pw == ecco_gentle::PW_FOREIGN) {
                        id(gentle_foreign) = true;
                        id(gentle_write_failed) = true;
                        ESP_LOGE("gentle_charge", "Ownership read: register 230 reads %u A, ECCO set %u A - FOREIGN, nothing written", (unsigned) id(gentle_live_a), (unsigned) id(gentle_v_a));
                      } else if (pw == ecco_gentle::PW_ABORT) {
                        id(gentle_write_failed) = true;
                      }
            - if:
                condition:
                  lambda: |-
                      // fcp2 (SG-40) form: the LAST check before the write, in the same synchronous step that issues it. A lease that is ending (an END
                      // arrived while the ownership read was in flight) or a write descriptor the core does not accept cancels the write. Nothing is written
                      // unless the request was accepted by check_request() (gentle_apply_go): a refused request must never reach this write.
                      if (!id(gentle_apply_go)) return false;
                      bool lease_live = id(gentle_active_persisted) && id(gentle_snapshot_valid) && id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED &&
                                        !id(gentle_recovery_metadata_corrupt) && !id(gentle_operator_needed) &&
                                        (src == ecco_gentle::SRC_IMPORT ? (!id(gentle_restore_requested) || id(gentle_holding))
                                                                        : (!id(gentle_restore_requested) && !id(gentle_holding)));
                      ecco_gentle::WriteOp w = ecco_gentle::write_op(id(gentle_p_a), id(gentle_orig_a));
                      if (!id(gentle_write_failed) && (!lease_live || !w.valid)) id(gentle_write_cancelled) = true;
                      return !id(gentle_write_failed) && !id(gentle_write_cancelled) && !id(gentle_skip_write);
                then:
                  - lambda: 'id(gentle_op_terminal) = false;'
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      values: !lambda |-
                        uint16_t v = ecco_gentle::write_op(id(gentle_p_a), id(gentle_orig_a)).value;
                        return std::vector<uint16_t>{v};
                      on_response:
                        then:
                          - lambda: 'id(gentle_op_terminal) = true;'
                      on_error:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                      on_no_response:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                      on_not_sent:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                  - wait_until:
                      condition:
                        lambda: 'return id(gentle_op_terminal);'
                      timeout: 3000ms
                  - lambda: |-
                      if (!id(gentle_op_terminal)) {
                        id(gentle_write_failed) = true;
                        ESP_LOGE("gentle_charge", "Write of register 230 did not reach a terminal state");
                      }
            - if:
                condition:
                  lambda: 'return id(gentle_apply_go) && !id(gentle_write_failed) && !id(gentle_write_cancelled);'
                then:
                  - lambda: |-
                      id(gentle_op_terminal) = false;
                      id(gentle_read_ok) = false;
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      count: 1
                      on_response:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (!id(gentle_operation_in_progress)) return;
                              id(gentle_readback_a) = values[0];
                              id(gentle_read_ok) = true;
                      on_error:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                      on_no_response:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                      on_not_sent:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                  - wait_until:
                      condition:
                        lambda: 'return id(gentle_op_terminal);'
                      timeout: 3000ms
                  - lambda: |-
                      if (!id(gentle_op_terminal)) {
                        id(gentle_write_failed) = true;
                        ESP_LOGE("gentle_charge", "Verify reread of register 230 did not reach a terminal state");
                      }
                  - lambda: |-
                      uint8_t vf = ecco_gentle::verify_check(id(gentle_read_ok) && id(gentle_op_terminal) && !id(gentle_write_failed), id(gentle_readback_a), id(gentle_p_a));
                      if (vf != ecco_gentle::VF_OK) {
                        id(gentle_write_failed) = true;
                        ESP_LOGE("gentle_charge", "VERIFY FAILED reread of register 230 after the write (read %u A, wrote %u A)", (unsigned) id(gentle_readback_a), (unsigned) id(gentle_p_a));
                        if (vf == ecco_gentle::VF_MISMATCH) {
                          // The inverter answered with another value (not a comms failure): a protective decrease is NOT retried (the next attempt would meet the
                          // readback as a foreign value); the failure takes the common end path at once.
                          id(gentle_protect_fail_count) = (uint8_t) (ecco_gentle::kProtectRetryMax - 1);
                          // An owned differing readback is kept as Q (committed) BEFORE the restore path, so the restore classifies it as ours.
                          ecco_gentle::Evidence e0{};
                          e0.o = id(gentle_orig_a);
                          e0.v = id(gentle_v_a);
                          e0.p = id(gentle_p_a);
                          e0.q = id(gentle_q_a);
                          ecco_gentle::Evidence e = ecco_gentle::ev_readback(e0, id(gentle_readback_a));
                          id(gentle_q_a) = e.q;
                          ecco_gentle::GentleChargeData data = ecco_gentle::make_record(id(gentle_end_epoch), id(gentle_active_persisted), id(gentle_restore_requested), e, id(gentle_changes), id(gentle_restore_requested) ? id(gentle_end_cause) : (uint8_t) ecco_gentle::R_END_VERIFY_FAILED);
                          ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_DATA_TAG), data);
                        }
                      }
            - if:
                condition:
                  lambda: 'return id(gentle_apply_go);'
                then:
                  - if:
                      condition:
                        lambda: 'return !id(gentle_write_failed);'
                      then:
                        - lambda: |-
                            id(gentle_operation_in_progress) = false;
                            id(manual_write_in_progress) = false;
                            if (id(gentle_write_cancelled)) {
                              id(gentle_charge_note).execute((int) ecco_gentle::R_NOT_ACTIVE, std::string("write cancelled - the lease is ending; nothing written"));
                              ESP_LOGW("gentle_charge", "Write cancelled - the lease is ending; nothing written");
                              return;
                            }
                            uint16_t before = id(gentle_v_a);
                            ecco_gentle::Evidence e0{};
                            e0.o = id(gentle_orig_a);
                            e0.v = id(gentle_v_a);
                            e0.p = id(gentle_p_a);
                            e0.q = id(gentle_q_a);
                            ecco_gentle::Evidence e = ecco_gentle::ev_after_verify(e0);
                            id(gentle_v_a) = e.v;
                            id(gentle_changes)++;
                            id(gentle_writes_total)++;
                            if (id(gentle_pending_forced)) id(gentle_forced_writes)++; else id(gentle_ordinary_writes)++;
                            id(gentle_last_write_ms) = millis();
                            // the import reduction this write is expected to bring (for the settle of the NEXT protective decrease), and a verified protective write ends the retry count
                            id(gentle_last_drop_w) = ecco_gentle::expected_drop_w(before, id(gentle_v_a));
                            if (src == ecco_gentle::SRC_IMPORT) id(gentle_protect_fail_count) = 0;
                            if (!id(gentle_restore_requested) && !id(gentle_holding)) {
                              char msg[96];
                              snprintf(msg, sizeof(msg), "%s; holding %u A", ecco_gentle::kStatusActive, (unsigned) id(gentle_v_a));
                              id(gentle_charge_status).publish_state(msg);
                            }
                            char d[120];
                            snprintf(d, sizeof(d), "register 230 set to %u A (was %u A, %s), verified by exact reread", (unsigned) id(gentle_v_a), (unsigned) before, id(gentle_pending_forced) ? "forced decrease" : "ordinary change");
                            id(gentle_charge_note).execute((int) (src == ecco_gentle::SRC_IMPORT ? ecco_gentle::R_IMPORT_STEPDOWN : ecco_gentle::R_ACCEPT), std::string(d));
                      else:
                        - lambda: |-
                            id(gentle_operation_in_progress) = false;
                            id(manual_write_in_progress) = false;
                            if (id(gentle_foreign)) {
                              // FOREIGN (the owner or an installer changed register 230): nothing is written over it. Durable operator lockout; the owner
                              // decides with Accept Current State or Force Restore Original (recovery arm), as for Free Power and Dump to Grid.
                              ecco_gentle::GentleChargeRetryState retry{};
                              retry.operator_needed = 1;
                              if (!ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_RETRY_TAG), retry)) {
                                ESP_LOGW("gentle_charge", "Could not durably record the operator-needed lockout - enforced for this runtime only");
                              }
                              id(gentle_operator_needed) = true;
                              char msg[200];
                              snprintf(msg, sizeof(msg), "%s - register 230 reads %u A, not the %u A ECCO set; nothing written; use Force Restore Original or Accept Current State",
                                       ecco_gentle::kStatusOperator, (unsigned) id(gentle_live_a), (unsigned) id(gentle_v_a));
                              id(gentle_charge_status).publish_state(msg);
                              id(gentle_charge_note).execute((int) ecco_gentle::R_FOREIGN, std::string(msg));
                            } else if (src == ecco_gentle::SRC_IMPORT && id(gentle_protect_fail_count) + 1 < ecco_gentle::kProtectRetryMax) {
                              // A protective decrease that failed (no answer, write lost, reread lost, evidence not recorded): retried at the NEXT tick with the SAME
                              // value (the evidence {V, P} is already committed, so a write that landed is recognised as ours), not gated by any settle or dwell
                              // (no write was verified), bounded; the lease keeps running.
                              id(gentle_protect_fail_count) = (uint8_t) (id(gentle_protect_fail_count) + 1);
                              char fm[160];
                              snprintf(fm, sizeof(fm), "protective decrease to %u A failed (attempt %u of %u); retrying at the next tick", (unsigned) id(gentle_p_a),
                                       (unsigned) id(gentle_protect_fail_count), (unsigned) ecco_gentle::kProtectRetryMax);
                              id(gentle_charge_note).execute((int) ecco_gentle::R_IMPORT_PROTECT_FAILED, std::string(fm));
                            } else {
                              // Any other failure goes to the common end path: the next watchdog tick ends the lease through the end rule (restore only when
                              // the import allows it, else hold). A protective decrease that failed its last attempt is surfaced (standing condition 88).
                              if (src == ecco_gentle::SRC_IMPORT) id(gentle_protect_fail_count) = ecco_gentle::kProtectRetryMax;
                              id(gentle_verify_failed) = true;
                              id(gentle_charge_note).execute((int) (src == ecco_gentle::SRC_IMPORT ? ecco_gentle::R_IMPORT_PROTECT_FAILED : ecco_gentle::R_END_VERIFY_FAILED), std::string(id(gentle_evidence_commit_failed) ? "could not record the next value durably; nothing written; ending" : "the write or its exact reread failed; ending"));
                            }

  - id: gentle_charge_tick
    mode: single
    then:
      - lambda: |-
          id(gentle_tick_action) = 0;
          if (!id(gentle_snapshot_valid)) {
            // nothing owed: the trackers rest
            id(gentle_ct0_ms) = 0;
            id(gentle_ct1_ms) = 0;
            id(gentle_low_frames) = 0;
            id(gentle_seen_charging) = false;
            id(gentle_prev_soc) = 255;
            id(gentle_alert) = 0;
            id(gentle_protect_fail_count) = 0;
            id(gentle_last_drop_w) = 0;
            return;
          }
          uint32_t ms = millis();
          bool tt = id(ntp_synced) && id(ntp_time).now().is_valid();
          uint32_t now_ep = tt ? (uint32_t) id(ntp_time).now().timestamp : 0u;
          // 30 s mean of the grid CT: the last two samples, one per tick (15 s apart); both must be recent, else the mean is unavailable.
          bool ct_fresh = ecco_gentle::fresh(ms, id(dump_grid_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                          id(ecco_grid_ct_power).has_state() && !std::isnan(id(ecco_grid_ct_power).state);
          if (ct_fresh) {
            id(gentle_ct1) = id(gentle_ct0);
            id(gentle_ct1_ms) = id(gentle_ct0_ms);
            id(gentle_ct0) = id(ecco_grid_ct_power).state;
            id(gentle_ct0_ms) = ms;
          }
          // a mean from samples taken before the CT went silent is NOT usable once the CT frame is older than 90 s: a stale CT never allows a restore
          bool ct_ok = ct_fresh && id(gentle_ct0_ms) != 0 && id(gentle_ct1_ms) != 0 &&
                       (uint32_t) (ms - id(gentle_ct0_ms)) <= 20000u && (uint32_t) (ms - id(gentle_ct1_ms)) <= 40000u;
          int32_t mean_w = ct_ok ? (int32_t) lroundf((id(gentle_ct0) + id(gentle_ct1)) / 2.0f) : 0;
          // the latest estimate of the import: the newest CT sample, or its amps form (the external CT current x the lowest plausible voltage: the same 10 s frame, no extra
          // Modbus read) when that is larger. The SAME estimate feeds the restore test (an automatic end must not raise a step the 30 s mean has not shown yet) and the
          // protective answer (a sudden step is answered at the first tick that sees it).
          bool cur_ok = ct_fresh && id(ecco_grid_external_current_l1).has_state() && !std::isnan(id(ecco_grid_external_current_l1).state) &&
                        id(ecco_grid_external_current_l2).has_state() && !std::isnan(id(ecco_grid_external_current_l2).state);
          int32_t cur_ca = cur_ok ? (int32_t) lroundf(std::max(id(ecco_grid_external_current_l1).state, id(ecco_grid_external_current_l2).state) * 100.0f) : 0;
          int32_t latest_w = ct_fresh ? ecco_gentle::import_latest_w((int32_t) lroundf(id(gentle_ct0)), cur_ok, cur_ca) : 0;
          // charging over = MEASURED: the battery was seen charging and its charge power has stayed under 300 W for 3 ticks
          if (ecco_gentle::fresh(ms, id(dump_bp_last_ms), ecco_gentle::kTelemetryMaxAgeMs) && id(ecco_battery_power).has_state() &&
              !std::isnan(id(ecco_battery_power).state)) {
            if (-id(ecco_battery_power).state >= 300.0f) {
              id(gentle_seen_charging) = true;
              id(gentle_low_frames) = 0;
            } else if (id(gentle_low_frames) < 255) {
              id(gentle_low_frames)++;
            }
          }
          bool charging_over = id(gentle_seen_charging) && id(gentle_low_frames) >= 3;
          bool soc_ok = ecco_gentle::fresh(ms, id(dump_soc_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                        id(ecco_battery_soc).has_state() && !std::isnan(id(ecco_battery_soc).state);
          bool tele_ok = soc_ok && ecco_gentle::fresh(ms, id(dump_grid_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                         ecco_gentle::fresh(ms, id(dump_bp_last_ms), ecco_gentle::kTelemetryMaxAgeMs);
          uint8_t soc = soc_ok ? (uint8_t) lroundf(std::min(100.0f, std::max(0.0f, id(ecco_battery_soc).state))) : (uint8_t) 0;
          bool jump = soc_ok && id(gentle_prev_soc) != 255 && ecco_gentle::soc_jump(id(gentle_prev_soc), soc);
          if (soc_ok) id(gentle_prev_soc) = soc;
          // An operator lockout, an unreadable record or a transaction in flight: no decision this tick.
          if (id(gentle_recovery_metadata_corrupt) || id(gentle_operator_needed)) return;
          if (id(gentle_operation_in_progress) || id(manual_write_in_progress) || id(correction_in_progress)) return;
          if (id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_VERIFIED_PENDING_CLEAR) {
            id(gentle_tick_action) = 4;
            return;
          }
          if (id(gentle_marker_state) != ecco_durable::MARKER_RESTORE_REQUIRED) return;
          uint8_t state = id(gentle_restore_requested) ? ecco_gentle::LS_RESTORING
                          : id(gentle_holding) ? ecco_gentle::LS_HOLDING
                          : id(gentle_active_persisted) ? ecco_gentle::LS_ACTIVE : ecco_gentle::LS_STARTING;
          uint16_t in_force = std::min(id(gentle_v_a), id(gentle_p_a));
          if (id(gentle_q_a) != 0) in_force = std::min(in_force, id(gentle_q_a));
          ecco_gentle::TickIn t{};
          t.state = state;
          // an end already requested (RESTORING): owner_end = its durable cause is the owner's END (kept in last_reason, loaded at boot); the owner's END is
          // never gated, an automatic end is gated again on every attempt (a retry after a comms failure, a restore found owed at boot)
          t.owner_end = state == ecco_gentle::LS_RESTORING && id(gentle_end_cause) == ecco_gentle::R_END_OWNER;
          t.reboot_open = id(gentle_boot_open) && state == ecco_gentle::LS_ACTIVE;
          t.time_trusted = tt;
          t.now_epoch = now_ep;
          t.end_epoch = id(gentle_end_epoch);
          t.lease_age_s = (uint32_t) (ms - id(gentle_lease_start_ms)) / 1000u;
          t.plan_age_s = id(gentle_plan_last_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_plan_last_ms)) / 1000u;
          t.telemetry_ok = tele_ok;
          t.soc_jump = jump;
          t.target_reached = soc_ok && id(gentle_plan_target) != 0 && soc >= id(gentle_plan_target);
          t.charging_over = charging_over;
          t.verify_failed = id(gentle_verify_failed);
          t.ct_ok = ct_ok;
          t.grid_mean_w = mean_w;
          t.grid_latest_w = latest_w;
          t.ceiling_w = id(gentle_import_ceiling_w);
          t.orig_a = id(gentle_orig_a);
          t.in_force_a = in_force;
          t.bound_s = ecco_gentle::lease_bound_s(id(gentle_start_epoch), id(gentle_end_epoch));
          ecco_gentle::TickOut out = ecco_gentle::tick_decide(t);
          // A2 - the protective answer to an import above the ceiling, and the standing conditions. Judged EVERY tick in every state that holds a value
          // (ACTIVE, HOLDING, a held RESTORING, the boot-recovery hold), from dongle-local data only: the grid CT (power and current), the lease's own
          // latched ceiling, timers and counters. No Home Assistant, API, Wi-Fi, clock, SOC, register 210 or plan input, so it keeps protecting when any
          // of them is lost. The answer is a forced DECREASE sized to the excess (never a restore, never an increase, never below the floor, exempt from
          // dwell, slew, last hour, taper and the ordinary budget); the 90 s settle only delays a SECOND decrease (import_protect()). When it cannot
          // act, the reason is raised as a standing condition (gentle_alert) instead of staying silent.
          uint8_t alert = ecco_gentle::R_NONE;
          uint16_t protect_a = 0;
          if (state != ecco_gentle::LS_STARTING && out.action != ecco_gentle::A_RESTORE) {
            if (!ct_fresh) {
              // blind monitor: the CT is older than 90 s while the lease owns a value. Never an increase (the restore stays held: its import test fails
              // without a CT), a lowered value stays lowered, the hold still ends at the first of slot end + 10 minutes or the lease timer.
              if (t.lease_age_s >= 90u) alert = ecco_gentle::R_CT_BLIND;
            } else {
              uint16_t floor_eff = ecco_gentle::effective_floor(id(gentle_floor_a), id(gentle_plan_floor));
              uint32_t since_write_s = id(gentle_last_write_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_last_write_ms)) / 1000u;
              ecco_gentle::ImportStep st = ecco_gentle::import_protect(ct_ok, mean_w, latest_w, id(gentle_import_ceiling_w), in_force, floor_eff,
                                                                       id(gentle_forced_writes), since_write_s, id(gentle_last_drop_w));
              bool breach = st.request_a != 0 || st.reason == ecco_gentle::R_IMPORT_AT_FLOOR || st.reason == ecco_gentle::R_FORCED_CAP;
              bool clean = id(gentle_q_a) == 0 && id(gentle_p_a) == id(gentle_v_a);
              // An attempt of ours that did not complete (P below V: its write may have landed, its answer was lost) is finished first with the SAME value:
              // the ownership read then finds V or P, never a foreign value. Bounded; then the common end path takes over. Only while the apply can ACCEPT
              // it: with the forced budget spent (R_FORCED_CAP), or a value now below the floor (a later plan raised it: R_BELOW_FLOOR), it would be refused at
              // every tick and nothing would be raised, so those cases fall to the alert branch below (a breach that cannot be answered is surfaced, never silent).
              bool retry = id(gentle_q_a) == 0 && id(gentle_p_a) < id(gentle_v_a) && id(gentle_protect_fail_count) < ecco_gentle::kProtectRetryMax &&
                           id(gentle_forced_writes) < ecco_gentle::kMaxForcedDecreases && id(gentle_p_a) >= floor_eff &&
                           (id(gentle_protect_fail_count) > 0 || breach);
              if (retry) {
                protect_a = id(gentle_p_a);
              } else if (clean && st.request_a != 0 && id(gentle_protect_fail_count) < ecco_gentle::kProtectRetryMax) {
                protect_a = st.request_a;
              } else if (breach) {
                // nothing can be written: at the floor, the forced budget spent, or the ownership of register 230 is not clean (an unresolved earlier
                // write, a kept differing readback, the retries used up): surfaced, never silent
                alert = (clean && st.request_a == 0) ? st.reason : (uint8_t) ecco_gentle::R_IMPORT_PROTECT_FAILED;
              }
            }
            if (id(gentle_protect_fail_count) >= ecco_gentle::kProtectRetryMax) alert = ecco_gentle::R_IMPORT_PROTECT_FAILED;
          }
          if (alert != id(gentle_alert)) {
            id(gentle_alert) = alert;
            char am[220];
            if (alert == ecco_gentle::R_NONE) {
              snprintf(am, sizeof(am), "the import condition cleared");
            } else if (alert == ecco_gentle::R_CT_BLIND) {
              snprintf(am, sizeof(am), "the grid CT is stale for more than 90 s while the lease holds %u A: import is NOT monitored; the value is held, never raised", (unsigned) in_force);
            } else if (alert == ecco_gentle::R_IMPORT_PROTECT_FAILED) {
              snprintf(am, sizeof(am), "a protective decrease failed or cannot be made safely with %u A in force; import may stay above the %u W ceiling", (unsigned) in_force, (unsigned) id(gentle_import_ceiling_w));
            } else if (alert == ecco_gentle::R_FORCED_CAP) {
              snprintf(am, sizeof(am), "import is above the %u W ceiling and the budget of forced decreases is spent; holding %u A", (unsigned) id(gentle_import_ceiling_w), (unsigned) in_force);
            } else {
              snprintf(am, sizeof(am), "import is above the %u W ceiling at the floor current: nothing more can be reduced through register 230; holding %u A", (unsigned) id(gentle_import_ceiling_w), (unsigned) in_force);
            }
            id(gentle_charge_note).execute((int) alert, std::string(am));
          }
          if (out.action == ecco_gentle::A_RESTORE) {
            if (state == ecco_gentle::LS_RESTORING) {
              id(gentle_holding) = false;  // a hold of an already requested restore ends here: this attempt passed the gate
              id(gentle_tick_action) = 2;
            } else {
              id(gentle_tick_action) = 1;
              // the cause that started the end (kept for the status of a hold) else the gate's own reason
              id(gentle_tick_cause) = out.gate_reason;
              if (out.cause != ecco_gentle::R_NONE) id(gentle_end_cause) = out.cause;
            }
            return;
          }
          if (out.action == ecco_gentle::A_HOLD) {
            // HOLD: no restore; the lowered value stays until the first of: the import test passes, charging is over, slot end + 10 min.
            if (out.cause != ecco_gentle::R_NONE) id(gentle_end_cause) = out.cause;
            if (!id(gentle_holding)) {  // also a restore already requested (RESTORING) is held here, once: no write, the durable "must end" bit stays set
              id(gentle_holding) = true;
              char msg[200];
              if (state == ecco_gentle::LS_RESTORING) {
                // the durable cause of an automatic end is the gate's own reason of its first pass, not why the lease ended: say what is true now
                snprintf(msg, sizeof(msg), "%srestore already requested; holding %u A until the restore is safe or slot end + 10 min (%s)", ecco_gentle::kStatusHolding,
                         (unsigned) in_force, ecco_gentle::reason_name(out.gate_reason));
              } else {
                snprintf(msg, sizeof(msg), "%s%s; holding %u A until the restore is safe or slot end + 10 min (%s)", ecco_gentle::kStatusHolding,
                         ecco_gentle::reason_name(id(gentle_end_cause)), (unsigned) in_force, ecco_gentle::reason_name(out.gate_reason));
              }
              id(gentle_charge_status).publish_state(msg);
              id(gentle_charge_note).execute((int) out.gate_reason, std::string(msg));
            }
            // the hold keeps protecting: the same protective decrease as in ACTIVE (dongle-local data, no plan, clock, SOC or register 210 needed)
            if (protect_a != 0) {
              id(gentle_tick_action) = 3;
              id(gentle_tick_req) = protect_a;
              id(gentle_tick_src) = ecco_gentle::SRC_IMPORT;
            }
            return;
          }
          // A healthy lease (ACTIVE, nothing ends it): the protective answer first (a forced step DOWN, never a restore), then the plan's request.
          if (state != ecco_gentle::LS_ACTIVE) return;
          if (protect_a != 0) {
            id(gentle_tick_action) = 3;
            id(gentle_tick_req) = protect_a;
            id(gentle_tick_src) = ecco_gentle::SRC_IMPORT;
            return;
          }
          if (id(gentle_plan_request) != 0 && id(gentle_plan_seq) > id(gentle_plan_eval_seq) && id(gentle_plan_have) && id(gentle_p_a) == id(gentle_v_a)) {
            id(gentle_tick_action) = 3;
            id(gentle_tick_req) = id(gentle_plan_request);
            id(gentle_tick_src) = ecco_gentle::SRC_PLAN;
          }
      - if:
          condition:
            lambda: 'return id(gentle_tick_action) == 1;'
          then:
            - script.execute:
                id: gentle_charge_request_end
                cause: !lambda 'return id(gentle_tick_cause);'
      - if:
          condition:
            lambda: 'return id(gentle_tick_action) == 2;'
          then:
            - script.execute: gentle_charge_restore
      - if:
          condition:
            lambda: 'return id(gentle_tick_action) == 3;'
          then:
            - script.execute:
                id: gentle_charge_apply
                request: !lambda 'return id(gentle_tick_req);'
                src: !lambda 'return id(gentle_tick_src);'
      - if:
          condition:
            lambda: 'return id(gentle_tick_action) == 4;'
          then:
            - script.execute: gentle_charge_clear_verified_marker

  - id: gentle_charge_request_end
    mode: single
    parameters:
      cause: int
    then:
      - lambda: |-
          if (id(gentle_snapshot_valid) && id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED && !id(gentle_recovery_metadata_corrupt)) {
            // The durable "this lease must end" bit is committed BEFORE the restore is attempted, with the evidence {O, V, P, Q} carried
            // forward from its RAM mirrors (never reset): on the boot after a power cut this re-commit must not drop a possibly-landed P.
            ecco_gentle::Evidence e{};
            e.o = id(gentle_orig_a);
            e.v = id(gentle_v_a);
            e.p = id(gentle_p_a);
            e.q = id(gentle_q_a);
            ecco_gentle::GentleChargeData data = ecco_gentle::make_record(id(gentle_end_epoch), id(gentle_active_persisted), true, e, id(gentle_changes), (uint8_t) cause);
            ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_DATA_TAG), data);
          }
          if (!id(gentle_snapshot_valid)) {
            id(gentle_charge_status).publish_state("END IGNORED - no Gentle Charge lease or restore is owed");
            return;
          }
          // The owner's END while an automatic end is already requested (a held restore) turns the cause into the owner's: never gated, durable (committed above).
          if (!id(gentle_restore_requested) || (cause == (int) ecco_gentle::R_END_OWNER && id(gentle_end_cause) != ecco_gentle::R_END_OWNER)) {
            id(gentle_end_cause) = (uint8_t) cause;
            id(gentle_charge_note).execute(cause, std::string("end requested; the exact restore of the original follows"));
          }
          id(gentle_restore_requested) = true;
          id(gentle_holding) = false;
      - if:
          condition:
            lambda: |-
              return id(gentle_snapshot_valid) &&
                     id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_VERIFIED_PENDING_CLEAR &&
                     !id(gentle_recovery_metadata_corrupt);
          then:
            - script.execute: gentle_charge_clear_verified_marker
          else:
            - if:
                condition:
                  lambda: 'return id(gentle_snapshot_valid);'
                then:
                  - script.execute: gentle_charge_restore

  - id: gentle_charge_restore
    mode: single
    then:
      - lambda: |-
          id(gentle_force_this_call) = id(gentle_force_bypass);
          id(gentle_force_bypass) = false;
      - if:
          condition:
            lambda: |-
              return id(gentle_snapshot_valid) &&
                     id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED &&
                     !id(gentle_recovery_metadata_corrupt) &&
                     (!id(gentle_operator_needed) || id(gentle_force_this_call)) &&
                     !id(gentle_operation_in_progress) &&
                     !id(manual_write_in_progress) &&
                     !id(correction_in_progress) &&
                     (id(gentle_force_this_call) || id(gentle_restore_next_attempt_ms) == 0 ||
                      (int32_t) (millis() - id(gentle_restore_next_attempt_ms)) >= 0) &&
                     id(inverter_modbus)->tx_buffer_empty() &&
                     !id(inverter_modbus)->tx_blocked();
          then:
            - lambda: |-
                id(gentle_operation_in_progress) = true;
                id(manual_write_in_progress) = true;
                id(gentle_write_failed) = false;
                id(gentle_op_terminal) = false;
                id(gentle_read_ok) = false;
                id(gentle_live_a) = 0;
                id(gentle_readback_a) = 0;
                id(gentle_restore_wrote) = false;
                id(gentle_restore_verify) = ecco_gentle::RV_NO_ANSWER;
                id(gentle_restore_route) = ecco_gentle::RT_BACKOFF;
                id(gentle_charge_status).publish_state("RESTORING - writing back the original register 230 value");
                ESP_LOGW("gentle_charge", "Restoring register 230 to the original %u A", (unsigned) id(gentle_orig_a));
            - modbus_client.read_holding_registers:
                modbus_id: inverter_modbus
                address: 0x01
                start_address: 230
                count: 1
                on_response:
                  then:
                    - lambda: |-
                        id(gentle_op_terminal) = true;
                        if (!id(gentle_operation_in_progress)) return;
                        id(gentle_live_a) = values[0];
                        id(gentle_read_ok) = true;
                on_error:
                  then:
                    - lambda: |-
                        id(gentle_op_terminal) = true;
                        if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                on_no_response:
                  then:
                    - lambda: |-
                        id(gentle_op_terminal) = true;
                        if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                on_not_sent:
                  then:
                    - lambda: |-
                        id(gentle_op_terminal) = true;
                        if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
            - wait_until:
                condition:
                  lambda: 'return id(gentle_op_terminal);'
                timeout: 3000ms
            - lambda: |-
                if (!id(gentle_op_terminal)) {
                  id(gentle_write_failed) = true;
                  ESP_LOGE("gentle_charge", "Restore ownership read of register 230 did not reach a terminal state");
                }
            - lambda: |-
                // Fresh read (never the config-poll cache) classified against {O, V, P, Q}: ORIGINAL -> nothing to write; ours -> write O; anything
                // else is FOREIGN: nothing written, durable operator lockout. The owner's Force Restore Original writes O whatever it reads.
                if (!id(gentle_op_terminal)) id(gentle_write_failed) = true;
                ecco_gentle::Evidence e{};
                e.o = id(gentle_orig_a);
                e.v = id(gentle_v_a);
                e.p = id(gentle_p_a);
                e.q = id(gentle_q_a);
                uint8_t cl = ecco_gentle::classify_restore(id(gentle_read_ok) && !id(gentle_write_failed), id(gentle_live_a), e);
                uint8_t route = ecco_gentle::restore_route(cl);
                if (id(gentle_force_this_call) && route == ecco_gentle::RT_OPERATOR) route = ecco_gentle::RT_WRITE;
                id(gentle_restore_route) = route;
                ESP_LOGI("gentle_charge", "Restore pre-read: register 230 reads %u A -> %s", (unsigned) id(gentle_live_a),
                         route == ecco_gentle::RT_SKIP_WRITE ? "ORIGINAL" : route == ecco_gentle::RT_WRITE ? "OWNED" : route == ecco_gentle::RT_OPERATOR ? "FOREIGN" : "NO ANSWER");
            - if:
                condition:
                  lambda: 'return id(gentle_restore_route) == ecco_gentle::RT_WRITE;'
                then:
                  - lambda: |-
                      id(gentle_op_terminal) = false;
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      values: !lambda |-
                        uint16_t v = ecco_gentle::write_op(id(gentle_orig_a), id(gentle_orig_a)).value;
                        return std::vector<uint16_t>{v};
                      on_response:
                        then:
                          - lambda: 'id(gentle_op_terminal) = true;'
                      on_error:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                      on_no_response:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                      on_not_sent:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                  - wait_until:
                      condition:
                        lambda: 'return id(gentle_op_terminal);'
                      timeout: 3000ms
                  - lambda: |-
                      if (!id(gentle_op_terminal)) {
                        id(gentle_write_failed) = true;
                        ESP_LOGE("gentle_charge", "Restore write of register 230 did not reach a terminal state");
                      }
                  - lambda: |-
                      if (!id(gentle_write_failed)) id(gentle_restore_wrote) = true;
                      id(gentle_op_terminal) = false;
                      id(gentle_read_ok) = false;
                  - if:
                      condition:
                        lambda: 'return !id(gentle_write_failed);'
                      then:
                        - modbus_client.read_holding_registers:
                            modbus_id: inverter_modbus
                            address: 0x01
                            start_address: 230
                            count: 1
                            on_response:
                              then:
                                - lambda: |-
                                    id(gentle_op_terminal) = true;
                                    if (!id(gentle_operation_in_progress)) return;
                                    id(gentle_readback_a) = values[0];
                                    id(gentle_read_ok) = true;
                            on_error:
                              then:
                                - lambda: |-
                                    id(gentle_op_terminal) = true;
                                    if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                            on_no_response:
                              then:
                                - lambda: |-
                                    id(gentle_op_terminal) = true;
                                    if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                            on_not_sent:
                              then:
                                - lambda: |-
                                    id(gentle_op_terminal) = true;
                                    if (id(gentle_operation_in_progress)) { id(gentle_write_failed) = true; }
                        - wait_until:
                            condition:
                              lambda: 'return id(gentle_op_terminal);'
                            timeout: 3000ms
                        - lambda: |-
                            if (!id(gentle_op_terminal)) {
                              id(gentle_write_failed) = true;
                              ESP_LOGE("gentle_charge", "Restore verify reread of register 230 did not reach a terminal state");
                            }
                        - lambda: |-
                            uint8_t rv = ecco_gentle::restore_verify(id(gentle_read_ok) && id(gentle_op_terminal) && !id(gentle_write_failed), id(gentle_readback_a), id(gentle_orig_a), id(gentle_verify_mismatch_count));
                            id(gentle_restore_verify) = rv;
                            if (rv == ecco_gentle::RV_RETRY || rv == ecco_gentle::RV_LOCKOUT) {
                              // a differing readback after our own write is OURS: keep it as Q (committed) so the retry classifies it, never as FOREIGN
                              ecco_gentle::Evidence e0{};
                              e0.o = id(gentle_orig_a);
                              e0.v = id(gentle_v_a);
                              e0.p = id(gentle_p_a);
                              e0.q = id(gentle_q_a);
                              ecco_gentle::Evidence e = ecco_gentle::ev_readback(e0, id(gentle_readback_a));
                              id(gentle_q_a) = e.q;
                              // the owner's END stays the durable cause of this end (last_reason): a verify failure must not turn it into an automatic one
                              ecco_gentle::GentleChargeData data = ecco_gentle::make_record(id(gentle_end_epoch), id(gentle_active_persisted), true, e, id(gentle_changes), id(gentle_end_cause) == ecco_gentle::R_END_OWNER ? (uint8_t) ecco_gentle::R_END_OWNER : (uint8_t) ecco_gentle::R_END_VERIFY_FAILED);
                              ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_DATA_TAG), data);
                              ESP_LOGE("gentle_charge", "RESTORE VERIFY FAILED on register 230 (read %u A, expected %u A)", (unsigned) id(gentle_readback_a), (unsigned) id(gentle_orig_a));
                            }
            - lambda: |-
                uint8_t route = id(gentle_restore_route);
                uint8_t rv = id(gentle_restore_verify);
                bool success = route == ecco_gentle::RT_SKIP_WRITE || (route == ecco_gentle::RT_WRITE && rv == ecco_gentle::RV_OK && id(gentle_restore_wrote));
                if (success) {
                  // Phase C (RESTORE_VERIFIED_PENDING_CLEAR) then Phase D (CLEAR), as every restore of the engine.
                  ecco_durable::ValidMarker pending{};
                  pending.magic = ecco_durable::VALID_MARKER_MAGIC;
                  pending.state = ecco_durable::MARKER_RESTORE_VERIFIED_PENDING_CLEAR;
                  bool pending_ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_VALID_TAG), pending);
                  if (pending_ok) id(gentle_marker_state) = ecco_durable::MARKER_RESTORE_VERIFIED_PENDING_CLEAR;
                  ecco_durable::ValidMarker clear{};
                  clear.magic = ecco_durable::VALID_MARKER_MAGIC;
                  clear.state = ecco_durable::MARKER_CLEAR;
                  bool clear_ok = pending_ok && ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_VALID_TAG), clear);
                  if (clear_ok) {
                    id(gentle_marker_state) = ecco_durable::MARKER_CLEAR;
                    id(gentle_snapshot_valid) = false;
                    id(gentle_active_persisted) = false;
                    id(gentle_restore_requested) = false;
                    id(gentle_holding) = false;
                    id(gentle_boot_open) = false;
                    id(gentle_verify_failed) = false;
                    id(gentle_end_epoch) = 0;
                    id(gentle_start_epoch) = 0;
                    id(gentle_latched_window_end) = 0;
                    id(gentle_comms_restore_attempts) = 0;
                    id(gentle_restore_next_attempt_ms) = 0;
                    id(gentle_verify_mismatch_count) = 0;
                    if (id(gentle_operator_needed)) {
                      ecco_gentle::GentleChargeRetryState retry{};
                      retry.operator_needed = 0;
                      ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_RETRY_TAG), retry);
                      id(gentle_operator_needed) = false;
                    }
                    id(gentle_charge_status).publish_state(ecco_gentle::kStatusRestoredOk);
                    int note_code = id(gentle_end_cause) == ecco_gentle::R_END_OWNER ? (int) ecco_gentle::R_RESTORE_OWNER : (int) ecco_gentle::R_ACCEPT;
                    id(gentle_charge_note).execute(note_code, std::string("register 230 is back at the original value, verified"));
                    ESP_LOGW("gentle_charge", "Gentle Charge RESTORED OK");
                  } else {
                    id(gentle_charge_status).publish_state("RESTORE VERIFIED - durable clear pending; will retry automatically");
                    ESP_LOGE("gentle_charge", "Hardware restored but the durable clear commit failed - will retry");
                  }
                } else if (route == ecco_gentle::RT_OPERATOR) {
                  // FOREIGN: nothing was written; the obligation stays and automatic retries stop (durable operator lockout).
                  ecco_gentle::GentleChargeRetryState retry{};
                  retry.operator_needed = 1;
                  if (!ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_RETRY_TAG), retry)) {
                    ESP_LOGW("gentle_charge", "Could not durably record the operator-needed lockout - enforced for this runtime only");
                  }
                  id(gentle_operator_needed) = true;
                  char msg[200];
                  snprintf(msg, sizeof(msg), "%s - register 230 reads %u A (original %u A); not overwritten; use Force Restore Original or Accept Current State",
                           ecco_gentle::kStatusOperator, (unsigned) id(gentle_live_a), (unsigned) id(gentle_orig_a));
                  id(gentle_charge_status).publish_state(msg);
                  id(gentle_charge_note).execute((int) ecco_gentle::R_FOREIGN, std::string(msg));
                } else if (route == ecco_gentle::RT_WRITE && (rv == ecco_gentle::RV_RETRY || rv == ecco_gentle::RV_LOCKOUT)) {
                  id(gentle_verify_mismatch_count)++;
                  if (rv == ecco_gentle::RV_LOCKOUT) {
                    ecco_gentle::GentleChargeRetryState retry{};
                    retry.operator_needed = 1;
                    if (!ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_RETRY_TAG), retry)) {
                      ESP_LOGW("gentle_charge", "Could not durably record the operator-needed lockout - enforced for this runtime only");
                    }
                    id(gentle_operator_needed) = true;
                    id(gentle_charge_status).publish_state("OPERATOR DECISION REQUIRED - repeated verify mismatch restoring register 230; use Force Restore Original or Accept Current State");
                  } else {
                    id(gentle_charge_status).publish_state("RESTORE VERIFY FAILED - snapshot retained; the watchdog will retry once automatically");
                  }
                } else {
                  // comms failure: the restore is the safe direction, so it keeps retrying under the bounded backoff (15 s .. 300 s)
                  id(gentle_comms_restore_attempts)++;
                  id(gentle_restore_next_attempt_ms) = millis() + ecco_durable::comms_backoff_ms(id(gentle_comms_restore_attempts));
                  id(gentle_charge_status).publish_state("RESTORE WRITE FAILED - the inverter did not respond or refused; snapshot retained; will retry automatically with backoff");
                  ESP_LOGW("gentle_charge", "Restore attempt failed (comms) - the watchdog will retry with backoff");
                }
                id(gentle_operation_in_progress) = false;
                id(manual_write_in_progress) = false;
          else:
            - lambda: |-
                if (id(gentle_recovery_metadata_corrupt)) {
                  id(gentle_charge_status).publish_state("RECOVERY BLOCKED - durable recovery marker exists but its snapshot data cannot be trusted");
                } else if (id(gentle_snapshot_valid) && id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_VERIFIED_PENDING_CLEAR) {
                  id(gentle_charge_status).publish_state("RESTORE VERIFIED - durable clear pending; will retry automatically");
                } else if (id(gentle_operator_needed) && !id(gentle_force_this_call)) {
                  id(gentle_charge_status).publish_state("OPERATOR DECISION REQUIRED - use Force Restore Original or Accept Current State");
                } else if (id(gentle_operation_in_progress) || id(manual_write_in_progress)) {
                  id(gentle_charge_status).publish_state("END DEFERRED - another inverter write is active; the watchdog will retry");
                } else if (id(correction_in_progress)) {
                  id(gentle_charge_status).publish_state("END DEFERRED - RTC correction active; the watchdog will retry");
                } else if (!id(inverter_modbus)->tx_buffer_empty() || id(inverter_modbus)->tx_blocked()) {
                  id(gentle_charge_status).publish_state("END DEFERRED - Modbus bus busy with another transaction; the watchdog will retry");
                } else if (!id(gentle_snapshot_valid)) {
                  id(gentle_charge_status).publish_state("END IGNORED - no saved Gentle Charge snapshot");
                } else {
                  id(gentle_charge_status).publish_state("END DEFERRED - previous restore attempt failed; waiting out the retry backoff; the watchdog will retry automatically");
                }

  # Clear-only completion of an already-verified restore (Phase D). ZERO Modbus I/O, one synchronous lambda.
  - id: gentle_charge_clear_verified_marker
    mode: single
    then:
      - lambda: |-
          if (!id(gentle_snapshot_valid) || id(gentle_marker_state) != ecco_durable::MARKER_RESTORE_VERIFIED_PENDING_CLEAR ||
              id(gentle_recovery_metadata_corrupt) || id(gentle_operation_in_progress)) {
            return;
          }
          ecco_durable::ValidMarker cleared{};
          cleared.magic = ecco_durable::VALID_MARKER_MAGIC;
          cleared.state = ecco_durable::MARKER_CLEAR;
          if (ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_VALID_TAG), cleared)) {
            id(gentle_marker_state) = ecco_durable::MARKER_CLEAR;
            id(gentle_snapshot_valid) = false;
            id(gentle_active_persisted) = false;
            id(gentle_restore_requested) = false;
            id(gentle_holding) = false;
            id(gentle_boot_open) = false;
            id(gentle_verify_failed) = false;
            id(gentle_end_epoch) = 0;
            id(gentle_start_epoch) = 0;
            id(gentle_latched_window_end) = 0;
            id(gentle_comms_restore_attempts) = 0;
            id(gentle_restore_next_attempt_ms) = 0;
            id(gentle_verify_mismatch_count) = 0;
            if (id(gentle_operator_needed)) {
              ecco_gentle::GentleChargeRetryState retry{};
              retry.operator_needed = 0;
              ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_RETRY_TAG), retry);
              id(gentle_operator_needed) = false;
            }
            id(gentle_charge_status).publish_state("RECOVERY RESOLVED OK - durable recovery marker cleared (restore was already verified)");
            ESP_LOGI("gentle_charge", "Durable recovery marker cleared (deferred clear-only step succeeded)");
          } else {
            id(gentle_charge_status).publish_state("RESTORE VERIFIED - durable clear still pending; will retry automatically");
            ESP_LOGW("gentle_charge", "Durable recovery-marker clear still failing - will retry");
          }

  # FORCE RESTORE ORIGINAL: re-asserts the one unambiguous original, whatever register 230 holds now (the owner's deliberate act,
  # recovery arm required, one attempt). Reuses the restore worker through the one-shot bypass flag.
  - id: gentle_charge_force_restore
    mode: single
    then:
      - if:
          condition:
            lambda: |-
              return id(gentle_operator_needed) && id(gentle_charge_recovery_arm).state && id(gentle_snapshot_valid) &&
                     !id(gentle_recovery_metadata_corrupt) && !id(gentle_operation_in_progress);
          then:
            - lambda: |-
                id(gentle_force_bypass) = true;
                ESP_LOGW("gentle_charge", "Force Restore Original requested by the operator");
            - script.execute: gentle_charge_restore
          else:
            - lambda: |-
                if (!id(gentle_operator_needed)) id(gentle_charge_status).publish_state("REJECTED - Force Restore is only available while an operator decision is required");
                else if (id(gentle_recovery_metadata_corrupt)) id(gentle_charge_status).publish_state("REJECTED - RECOVERY BLOCKED: the durable record cannot be trusted; deliberate recovery required");
                else if (!id(gentle_snapshot_valid)) id(gentle_charge_status).publish_state("REJECTED - no Gentle Charge snapshot to restore");
                else if (id(gentle_operation_in_progress)) id(gentle_charge_status).publish_state("REJECTED - a Gentle Charge operation is in progress; wait for it to finish");
                else id(gentle_charge_status).publish_state("REJECTED - arm Gentle Charge Recovery Arm first");
                ESP_LOGW("gentle_charge", "Force Restore Original refused - preconditions not met");
      - lambda: 'id(gentle_charge_recovery_arm).turn_off();'

  # ACCEPT CURRENT STATE: ZERO Modbus I/O. Durably clears the obligation and accepts whatever register 230 holds as the new normal
  # (the owner's explicit, informed choice). Recovery arm required, one attempt.
  - id: gentle_charge_accept_current_state
    mode: single
    then:
      - if:
          condition:
            lambda: |-
              return id(gentle_operator_needed) && !id(gentle_recovery_metadata_corrupt) && id(gentle_charge_recovery_arm).state &&
                     id(gentle_snapshot_valid) && !id(gentle_operation_in_progress);
          then:
            - lambda: |-
                ecco_durable::ValidMarker clear{};
                clear.magic = ecco_durable::VALID_MARKER_MAGIC;
                clear.state = ecco_durable::MARKER_CLEAR;
                bool clear_ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_VALID_TAG), clear);
                if (clear_ok) {
                  ecco_gentle::GentleChargeRetryState retry{};
                  retry.operator_needed = 0;
                  ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_CHARGE_RETRY_TAG), retry);
                  id(gentle_marker_state) = ecco_durable::MARKER_CLEAR;
                  id(gentle_snapshot_valid) = false;
                  id(gentle_active_persisted) = false;
                  id(gentle_restore_requested) = false;
                  id(gentle_holding) = false;
                  id(gentle_boot_open) = false;
                  id(gentle_verify_failed) = false;
                  id(gentle_operator_needed) = false;
                  id(gentle_end_epoch) = 0;
                  id(gentle_start_epoch) = 0;
                  id(gentle_latched_window_end) = 0;
                  id(gentle_comms_restore_attempts) = 0;
                  id(gentle_restore_next_attempt_ms) = 0;
                  id(gentle_verify_mismatch_count) = 0;
                  id(gentle_charge_status).publish_state("ACCEPTED CURRENT STATE - the Gentle Charge obligation is cleared; no inverter write performed");
                  ESP_LOGW("gentle_charge", "Accept Current State - obligation cleared, zero Modbus I/O");
                } else {
                  id(gentle_charge_status).publish_state("ACCEPT FAILED - durable clear commit failed; obligation retained, try again");
                  ESP_LOGE("gentle_charge", "Accept Current State - durable clear commit failed, obligation retained");
                }
          else:
            - lambda: |-
                if (id(gentle_recovery_metadata_corrupt)) id(gentle_charge_status).publish_state("REJECTED - RECOVERY BLOCKED: the durable record cannot be trusted; Accept Current State cannot clear it");
                else if (!id(gentle_operator_needed)) id(gentle_charge_status).publish_state("REJECTED - Accept Current State is only available while an operator decision is required");
                else if (!id(gentle_snapshot_valid)) id(gentle_charge_status).publish_state("REJECTED - no Gentle Charge snapshot to clear");
                else if (id(gentle_operation_in_progress)) id(gentle_charge_status).publish_state("REJECTED - a Gentle Charge operation is in progress; wait for it to finish");
                else id(gentle_charge_status).publish_state("REJECTED - arm Gentle Charge Recovery Arm first");
                ESP_LOGW("gentle_charge", "Accept Current State refused - preconditions not met");
      - lambda: 'id(gentle_charge_recovery_arm).turn_off();'

""")),
    Edit(31, 'hunk 31: base lines 23051-23051: id(free_power_operation_in_progress) || id(dump_active_persisted) ||',
         _blk(r"""
                                    id(free_power_operation_in_progress) || id(dump_active_persisted) ||
"""),
         _blk(r"""
                                    id(free_power_operation_in_progress) || id(dump_active_persisted) ||
                                    id(gentle_active_persisted) || id(gentle_restore_requested) || id(gentle_operation_in_progress) ||
""")),
    Edit(32, 'hunk 32: base lines 23395-23401: condition:',
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot1
"""),
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid) &&
                     !id(gentle_active_persisted) && !id(gentle_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot1
""")),
    Edit(33, 'hunk 33: base lines 23483-23489: condition:',
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot2
"""),
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid) &&
                     !id(gentle_active_persisted) && !id(gentle_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot2
""")),
    Edit(34, 'hunk 34: base lines 23570-23576: condition:',
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot3
"""),
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid) &&
                     !id(gentle_active_persisted) && !id(gentle_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot3
""")),
    Edit(35, 'hunk 35: base lines 23657-23663: condition:',
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot4
"""),
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid) &&
                     !id(gentle_active_persisted) && !id(gentle_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot4
""")),
    Edit(36, 'hunk 36: base lines 23744-23750: condition:',
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot5
"""),
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid) &&
                     !id(gentle_active_persisted) && !id(gentle_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot5
""")),
    Edit(37, 'hunk 37: base lines 23831-23837: condition:',
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot6
"""),
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid) &&
                     !id(gentle_active_persisted) && !id(gentle_snapshot_valid);
          then:
            - script.execute:
                id: apply_manual_slot6
""")),
    Edit(38, 'hunk 38: base lines 23970-23976: condition:',
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid);
          then:
            - script.execute:
                id: apply_reg244_settings
"""),
         _blk(r"""
          condition:
            lambda: |-
              return !id(free_power_active_persisted) && !id(free_power_snapshot_valid) &&
                     !id(dump_active_persisted) && !id(dump_snapshot_valid) &&
                     !id(gentle_active_persisted) && !id(gentle_snapshot_valid);
          then:
            - script.execute:
                id: apply_reg244_settings
""")),
    Edit(39, 'hunk 39: base lines 24034-24035: - platform: template',
         _blk(r"""

  # Fallback Profile REVIEW (FB-B1): read-only "Review Current Configuration".
"""),
         _blk(r"""

  - platform: template
    name: "START GENTLE CHARGE"
    id: start_gentle_charge_button
    icon: "mdi:current-ac"
    on_press:
      - script.execute:
          id: gentle_charge_start

  # The owner's explicit end: immediate and never gated (it can raise the grid import by the difference of the charger power).
  - platform: template
    name: "END GENTLE CHARGE - RESTORE NOW"
    id: end_gentle_charge_button
    icon: "mdi:backup-restore"
    on_press:
      - script.execute:
          id: gentle_charge_request_end
          cause: 70

  - platform: template
    name: "GENTLE CHARGE: FORCE RESTORE ORIGINAL"
    id: gentle_force_restore_button
    icon: "mdi:backup-restore"
    entity_category: diagnostic
    on_press:
      - script.execute:
          id: gentle_charge_force_restore

  - platform: template
    name: "GENTLE CHARGE: ACCEPT CURRENT STATE"
    id: gentle_accept_current_state_button
    icon: "mdi:check-circle-outline"
    entity_category: diagnostic
    on_press:
      - script.execute:
          id: gentle_charge_accept_current_state

  # Fallback Profile REVIEW (FB-B1): read-only "Review Current Configuration".
""")),
    Edit(40, 'hunk 40: base lines 24055-24055: }',
         _blk(r"""
            id(dump_limits_arm).turn_off();
          }
          // fcp2 (SG-36): the restart override arm also expires after 60 s.
"""),
         _blk(r"""
            id(dump_limits_arm).turn_off();
          }
          // Gentle Smart Charging: the START write enable expires the same way (a stale arm never lingers; writes nothing to the inverter).
          if (id(gentle_charge_write_enable).state &&
              (uint32_t) (millis() - id(gentle_arm_ms)) > ${ecco_gentle_arm_window_ms}UL) {
            id(gentle_charge_write_enable).turn_off();
          }
          // fcp2 (SG-36): the restart override arm also expires after 60 s.
""")),
    Edit(41, 'hunk 41: base lines 24066-24066: id(free_power_operation_in_progress) || id(reg244_apply_in_progress) |',
         _blk(r"""
                      id(free_power_operation_in_progress) || id(reg244_apply_in_progress);
"""),
         _blk(r"""
                      id(free_power_operation_in_progress) || id(reg244_apply_in_progress) ||
                      id(gentle_operation_in_progress);
""")),
    Edit(42, 'hunk 42: base lines 25586-25587: # Gentle Smart Charging (gentle_charge) watchdog: every 15 s one decis',
         _blk(r"""

  # Manual TOU Phase 1 (2026-09-29): Manual TOU staging invalidation on
"""),
         _blk(r"""

  # Gentle Smart Charging (gentle_charge) watchdog: every 15 s one decision of the pure core (end rule, hold, restore, the protective decrease,
  # the plan's request). The tick writes only through gentle_charge_apply / gentle_charge_restore (bounded, mutex, exact reread).
  - interval: 15s
    startup_delay: 15s
    then:
      - script.execute: gentle_charge_tick

  # Phase 2 step A3: TOU staging auto-load after a boot. The SAME logic as the Load All Current TOU Slots To Manual Staging button (its own guards:
  # configuration cache valid, no Free Power / Dump to Grid / register 244 ownership, no write in flight, the post-release refresh fence) is pressed
  # every 60 s, at most 10 times (about 10 minutes), while it keeps being refused (each refusal is that button's own status text), then given up
  # quietly. It writes NOTHING to the inverter (the load only copies the cached readback into the staging entities). The Apply guard is unchanged:
  # manual_slotN_staging_loaded is false at boot and the write enable switch is off by default. A staging the owner already loaded is never overwritten.
  - interval: 60s
    startup_delay: 40s
    then:
      - if:
          condition:
            lambda: |-
              if (id(tou_autoload_state) != 0) return false;
              if (id(manual_slot1_staging_loaded) || id(manual_slot2_staging_loaded) || id(manual_slot3_staging_loaded) ||
                  id(manual_slot4_staging_loaded) || id(manual_slot5_staging_loaded) || id(manual_slot6_staging_loaded)) {
                id(tou_autoload_state) = 1;
                return false;
              }
              return true;
          then:
            - lambda: 'id(tou_autoload_tries)++;'
            - button.press: load_all_manual_tou_staging
            - lambda: |-
                if (id(manual_slot1_staging_loaded) && id(manual_slot2_staging_loaded) && id(manual_slot3_staging_loaded) &&
                    id(manual_slot4_staging_loaded) && id(manual_slot5_staging_loaded) && id(manual_slot6_staging_loaded)) {
                  id(tou_autoload_state) = 1;
                  ESP_LOGI("manual_config", "TOU staging auto-loaded after boot (attempt %u)", (unsigned) id(tou_autoload_tries));
                } else if (id(tou_autoload_tries) >= 10) {
                  id(tou_autoload_state) = 2;
                  ESP_LOGW("manual_config", "TOU staging was not auto-loaded within 10 minutes of boot - giving up (Load All stays available)");
                }

  # Manual TOU Phase 1 (2026-09-29): Manual TOU staging invalidation on
""")),
)
assert len(EDITS) == 42 and [e.n for e in EDITS] == list(range(1, 42 + 1))


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    n = text.count(find)
    if n != 1:
        raise AssertionError(f"gcl1 scope: {what} must be {state} exactly once, found {n}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def add_gcl1_firmware(text: str) -> str:
    """Applies gcl1 to a firmware text that has none of it (generates the change; the suite's round trip). Every `before` must be unique
    and no `after` may already be present."""
    out = text
    for e in EDITS:
        if e.after in out:
            raise AssertionError(f"gcl1 scope: edit {e.n} already present")
        out = _swap(out, e.before, e.after, f"edit {e.n} anchor", "found")
    return out


def pre_gcl1_firmware(text: str) -> str:
    """The firmware text with exactly gcl1's edits undone (the exact-match reverter of chain entry gcl1). Every edit must occur exactly
    once, in place, else AssertionError; after the revert every base anchor must again be unique. Reproduces the firmware of public main
    @ BASE_COMMIT byte for byte (BASE_FW_SHA)."""
    out = text
    for e in reversed(EDITS):
        out = _swap(out, e.after, e.before, f"edit {e.n}", "present")
    for e in EDITS:
        n = out.count(e.before)
        if n != 1:
            raise AssertionError(f"gcl1 scope: the edit {e.n} anchor must be unique once the edit is removed, found {n}x")
    return out

# ---- the chain-pinned state machine (registry/transaction_state_machine.py): the conflict and recovery declarations of the Gentle transaction ------------
TSM_REL = "registry/transaction_state_machine.py"
# sha256 (LF) of the state machine AFTER gcl1 (the chain checkpoint); its BASE (before) is the chain's current checkpoint for it.
TSM_NEW_SHA = "fe06a9b00285ee80ca3353cc11a00baa0b4ba33b6fe11f89b1c1f203d46c62ed"
# 2 exact (before, after) pairs: the `gentle_charge_transaction` row of ECCO_CONFLICT_DECLARATIONS and of ECCO_RECOVERY_DECLARATIONS.
TSM_EDITS = (
    Edit(1, 'state machine hunk 1: base lines 884-885: ),',
         _blk(r"""
    ),
}
"""),
         _blk(r"""
    ),
    # Gentle Smart Charging (gcl1, steps S1 and S3; offline, never armed) - the dongle executor `gentle_charge`. It writes register 230
    # (grid charge current, amps) and NOTHING else: never 210, 211, a TOU register or any other register. It declares GRID_CHARGE (230 is
    # the charge-rate register Free Power also owns) and TOU_SCHEDULE (the lease depends on slot 1's window and target, so a manual TOU
    # write must not move them under it - the same reasoning as `grid_export_policy` and `free_power_transaction`). This is what makes the
    # model refuse, in both directions, the combinations the firmware refuses: gentle_charge_start / start_free_power_override /
    # start_dump_to_grid_override / apply_reg244_settings / apply_manual_slotN all cross-check the Gentle obligation flags
    # (gentle_active_persisted / gentle_snapshot_valid) and the Gentle START refuses while any other lease or restore is owed.
    "gentle_charge_transaction": (
        frozenset({230}),
        frozenset({ConflictDomain.TOU_SCHEDULE, ConflictDomain.GRID_CHARGE}),
    ),
}
""")),
    Edit(2, 'state machine hunk 2: base lines 1109-1109: "dump_to_grid_transaction": SafeDirection.RESTORE,',
         _blk(r"""
    "dump_to_grid_transaction": SafeDirection.RESTORE,
"""),
         _blk(r"""
    "dump_to_grid_transaction": SafeDirection.RESTORE,
    # Gentle Smart Charging (gcl1): the 15 s watchdog ends an open lease and restores register 230 to the durable original (exactly one write),
    # restoring at once only when the import allows it, else holding the lowered value (slot end + 10 minutes at the latest). A hold is the
    # SAFE direction for 230 only (it limits grid-sourced charge, never raises import); it must never be copied to a register whose benign
    # direction is higher.
    "gentle_charge_transaction": SafeDirection.RESTORE,
""")),
)


def pre_gcl1_state_machine(text: str) -> str:
    """The state machine text with exactly gcl1's two declarations undone (the exact-match reverter of chain entry gcl1 for this pinned artifact)."""
    out = text
    for k, e in enumerate(reversed(TSM_EDITS), 1):
        out = _swap(out, e.after, e.before, f"state machine edit {e.n}", "present")
    for e in TSM_EDITS:
        n = out.count(e.before)
        if n != 1:
            raise AssertionError(f"gcl1 scope: the state machine edit {e.n} anchor must be unique once the edit is removed, found {n}x")
    return out
