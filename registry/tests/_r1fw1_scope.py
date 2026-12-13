"""r1fw1 (ECCO R1 firmware wiring, step D4a: the runtime bound into the firmware) change scope: exactly what r1fw1 changes in
firmware/ecco_clock_dongle_stage3_4_free_power.yaml, and its exact inverse.

The post-export chain entry `r1fw1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES, appended last after rrb1; registry/tests/_pex.py) declares the verbatim EDITS of the
firmware YAML, held HERE as the single source of truth as exact (before, after) pairs (same technique as _gcs1_scope.py): the reverter raises unless every edit is present
exactly once and reproduces the firmware as it stood before this entry (BASE_FW_SHA) byte for byte.

WHAT r1fw1 IS (R1 integration contract ecco-r1/1.0, WP1; the decisions live in the pure cores firmware/include/ecco_f4.h, ecco_safe_release.h, ecco_urm*.h, ecco_r1_small.h and
in the runtime that binds them, firmware/include/ecco_r1_runtime.h, all added files of this entry):

  1  the eight R1 headers in esphome.includes; the boot step that loads the four R1 records (the recovery record V2, the URM mode, the start inhibits, the owed planned stop) with
     the load STATUS (an unreadable store is never read as absent) and boots the runtime
  2  one new script, the PUMP `r1_pump`: ONE operation per run asked of the runtime (F4's single-word clears of registers 274..279 and its verifying reads, the Universal Recovery
     Manager's lowering and restore writes, the decrease-only protective step-down of register 230, the durable commits), twenty LITERAL single-register writes (230, 244, 256..261,
     268..273, 274..279), four read shapes that the firmware already uses, its own ownership flag, never the shared write mutex (an emergency stop must not queue behind another
     transaction), no arm
  3  one 1 s interval: the facts, the runtime tick (dead-man, protection-data trust, post-raise watch, grid loss, owed planned stop), the published values (changed values only),
     the pump start
  4  the new entities of the contract (24 text sensors, 18 sensors, 13 binary sensors, the recovery arm switch, the STOP GRID CHARGING button), three API actions
     (stop_grid_charging, recovery_execute, set_start_inhibit), eight RAM globals, two RAM-only hooks (the supervision heartbeat and the grid CT sample feed the runtime)

NOT YET WIRED (listed in registry/tests/test_r1_firmware_wiring.py PENDING and in docs/dev/R1_WIRING.md): the renamed END and the safe END (FW-006, FW-007), terminate-in-place for
Gentle, Free Power and Dump (the pump reports "nothing changed" for R2), the routing of the ungated increase paths through the gate, the reboot policy, Force and Accept, the Profile
V2 Review and Save flow (until then the runtime sees no valid V2 profile: the URM only protects, every START refuses with PROFILE_NOT_VALID).
NOT INSTALLED, never armed by this change; not for flashing without the owner's separate authorisation.

This module imports no other scope module and not _scope_chain (the chain imports it). No I/O.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

FIRMWARE_REL = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"
# sha256 (LF) of the firmware YAML before r1fw1 (the chain checkpoint of the previous entry: what pre_r1fw1_firmware() must reproduce) and after it (the chain checkpoint).
BASE_FW_SHA = "7801cc27ad68cd294256aac5eeaa4b047b0fd875b11f0bad4b3228ec3f01d662"
NEW_FW_SHA = "3f7f09720bf5f3365569b205d81e41315ea054e136e9ae01392468d9eb54dab4"

ADDED_FILES = frozenset({
    "firmware/include/ecco_r1_contract.h",
    "firmware/include/ecco_f4.h",
    "firmware/include/ecco_safe_release.h",
    "firmware/include/ecco_urm_records.h",
    "firmware/include/ecco_urm_plan.h",
    "firmware/include/ecco_urm.h",
    "firmware/include/ecco_r1_small.h",
    "firmware/include/ecco_r1_runtime.h",
    "registry/tests/_r1fw1_scope.py",
})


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


# 13 exact (before, after) firmware pairs, in firmware order. Every `before` is unique in the base text and every `after` is unique in the new text.
EDITS = (
    Edit(1, 'esphome.includes',
         _blk(r"""
    - include/ecco_gentle_charge.h
"""),
         _blk(r"""
    - include/ecco_gentle_charge.h
    - include/ecco_r1_contract.h
    - include/ecco_f4.h
    - include/ecco_safe_release.h
    - include/ecco_urm_records.h
    - include/ecco_urm_plan.h
    - include/ecco_urm.h
    - include/ecco_r1_small.h
    - include/ecco_r1_runtime.h
""")),
    Edit(2, 'api.actions',
         _blk(r"""
            id(gentle_plan_import_w) = p.import_ceiling_w;

ota:
"""),
         _blk(r"""
            id(gentle_plan_import_w) = p.import_ceiling_w;

    # ECCO R1 (WP1, contract SV-001): STOP GRID CHARGING (F4). For the owner, for Home Assistant hazard automations and for the runner. reason: OWNER_STOP, HA_HAZARD or RUNNER_HAZARD;
    # any other text is mapped to HA_HAZARD. No arm, no phrase, no confirmation, never refused; idempotent (a second call coalesces into the open run). It only RECORDS the request
    # in the runtime (RAM) and sets the RAM latch; the pump script performs the single-word clears of registers 274..279 within the next second.
    - action: stop_grid_charging
      variables:
        reason: string
      then:
        - lambda: |-
            ecco_r1::R1Facts &f = ecco_r1::r1_facts();
            f.now_ms = millis();
            ecco_r1::r1_stop_grid_charging(ecco_r1::r1_rt(), f, reason.str().c_str());

    # ECCO R1 (WP1, contract SV-002): the OPERATOR actions of the Universal Recovery Manager: RESTORE_PROFILE, REACTIVATE, ACCEPT, SET_MODE (case-sensitive tokens, typed confirmation
    # phrases; see ecco_r1::r1_recovery_execute). Never from an automation, a schedule or a bridge. Every refusal and acceptance is published in the request ack and the event line.
    - action: recovery_execute
      variables:
        action: string
        target_id: string
        confirmation: string
      then:
        - lambda: |-
            ecco_r1::R1Facts &f = ecco_r1::r1_facts();
            f.now_ms = millis();
            f.arm_on = id(ecco_recovery_arm).state;
            uint8_t refusal = 0;
            uint8_t res = ecco_r1::r1_recovery_execute(ecco_r1::r1_rt(), f, action.str().c_str(), target_id.str().c_str(), confirmation.str().c_str(), &refusal);
            if (res != ecco_r1::EX_OK) ESP_LOGW("ecco_r1", "recovery_execute refused: result %u, recovery manager code %u", (unsigned) res, (unsigned) refusal);
            if (id(ecco_recovery_arm).state) id(ecco_recovery_arm).turn_off();  // one attempt per arm

    # ECCO R1 (WP1, contract SV-003): the start inhibits, RESTRICTIVE ONLY. kind SKIP_TONIGHT, HOLD_BATTERY or PREPARE_POWER_CUT; until_epoch 0 clears. Stored durably by the pump
    # (a 16 byte record); an inhibit never ends a lease that is already running. RAM only here.
    - action: set_start_inhibit
      variables:
        kind: string
        until_epoch: int
      then:
        - lambda: |-
            ecco_r1::R1Facts &f = ecco_r1::r1_facts();
            f.now_ms = millis();
            if (until_epoch < 0 || !ecco_r1::r1_set_inhibit(ecco_r1::r1_rt(), f, kind.str().c_str(), (uint32_t) until_epoch)) {
              ESP_LOGW("ecco_r1", "set_start_inhibit refused: unknown kind or a negative time");
            }

ota:
""")),
    Edit(3, 'sensor.ecco_grid_ct_power.on_value',
         _blk(r"""
        - lambda: 'id(dump_grid_last_update_ms) = millis();'
"""),
         _blk(r"""
        - lambda: 'id(dump_grid_last_update_ms) = millis();'
        - lambda: 'if (!std::isnan(x)) ecco_r1::r1_ct_sample(ecco_r1::r1_rt(), millis(), (int32_t) lroundf(x));'  # R1: the CT trust and the 30 s mean (RAM only)
""")),
    Edit(4, 'globals',
         _blk(r"""

number:
"""),
         _blk(r"""

  # ===========================================================================================================================
  # ECCO R1 (contract ecco-r1/1.0, WP1): the hand-over between the pump script and the runtime (firmware/include/ecco_r1_runtime.h). RAM only. The runtime itself, its facts
  # and its published values live in function-local statics of that header (ecco_r1::r1_rt(), r1_facts(), r1_pub()): the header is emitted AFTER the globals.
  # ===========================================================================================================================
  - id: r1_io_kind
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: r1_io_reg
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: r1_io_value
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: r1_io_count
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: r1_io_done
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: r1_io_ok
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: r1_op_in_progress
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: r1_arm_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  # D4c: a legacy raise site (the Gentle restore or plan write) was refused by the safe-release gate T_cur: nothing is written, the lease is HELD (RAM only)
  - id: r1_gate_held
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: r1_gate_reason
    type: uint8_t
    restore_value: no
    initial_value: '0'
  # D4h: the reason a Free Power or Dump START was refused by a firmware inhibit (0 = none; RAM only; set by the admission lambda, read by its refusal text)
  - id: r1_start_refusal
    type: uint8_t
    restore_value: no
    initial_value: '0'
  # D4h: the safe-release gate held a Dump restore that would raise slot powers (the reason code; 0 = none; RAM only; set by the first lambda of restore_dump_to_grid_snapshot, read by its admission)
  - id: r1_dump_hold
    type: uint8_t
    restore_value: no
    initial_value: '0'
  # D4j: the Profile V2 sidecar of the V1 Review and Save flow (RAM only; the V1 generation of this boot, the review id sampled while a Save runs, the V1 generation the sidecar has settled)
  - id: r1_v1_gen_known
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: r1_v1_gen_boot
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: r1_v2_nonce
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: r1_v2_done_gen
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: r1_v2_tries
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: r1_v2_next_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'

number:
""")),
    Edit(5, 'switch',
         _blk(r"""

select:
"""),
         _blk(r"""

  # ECCO R1 (WP1, contract FW-035): the arm of recovery_execute SET_MODE and ACCEPT. Turning it on writes nothing. Self-off after 60 s (the 1 s interval at the end of this file) and after one
  # recovery_execute call. restore_mode ALWAYS_OFF.
  - platform: template
    name: "ECCO Recovery Arm"
    id: ecco_recovery_arm
    optimistic: true
    restore_mode: ALWAYS_OFF
    icon: "mdi:shield-key-outline"
    turn_on_action:
      - lambda: 'id(r1_arm_ms) = millis();'

select:
""")),
    Edit(6, 'binary_sensor',
         _blk(r"""

text_sensor:
"""),
         _blk(r"""

  # ===========================================================================================================================
  # ECCO R1 (contract ecco-r1/1.0, WP1): binary sensor entities of the runtime (13)
  # Published by the 1 s interval at the end of this file from the runtime (firmware/include/ecco_r1_runtime.h); a value is published only when it changed.
  # ===========================================================================================================================
  - platform: template
    name: "ECCO Recovery Required"
    id: ecco_recovery_required
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Recovery Unresolved Fault"
    id: ecco_recovery_unresolved_fault
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Recovery Ready"
    id: ecco_recovery_ready
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO URM Ready"
    id: ecco_urm_ready
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Fallback Profile Valid"
    id: ecco_fallback_profile_valid
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Fallback Live Match"
    id: ecco_fallback_live_match
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Post Raise Watch"
    id: ecco_post_raise_watch
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Deadman Armed"
    id: ecco_deadman_armed
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO CT Fresh"
    id: ecco_ct_fresh
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Import Data Trusted"
    id: ecco_import_data_trusted
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Inverter Link Ok"
    id: ecco_inverter_link_ok
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Planned Stop Owed"
    id: ecco_planned_stop_owed
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

  - platform: template
    name: "ECCO Baseline Tick Overdue"
    id: ecco_baseline_tick_overdue
    entity_category: diagnostic
    icon: "mdi:shield-alert-outline"

text_sensor:
""")),
    Edit(7, 'text_sensor',
         _blk(r"""

sensor:
"""),
         _blk(r"""

  # ===========================================================================================================================
  # ECCO R1 (contract ecco-r1/1.0, WP1): text sensor entities of the runtime (24)
  # Published by the 1 s interval at the end of this file from the runtime (firmware/include/ecco_r1_runtime.h); a value is published only when it changed.
  # ===========================================================================================================================
  - platform: template
    name: "ECCO F4 State"
    id: ecco_f4_state
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO F4 Last Reason"
    id: ecco_f4_last_reason
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO F4 Last Slots"
    id: ecco_f4_last_slots
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Recovery State"
    id: ecco_recovery_state
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Reason"
    id: ecco_recovery_reason
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Result"
    id: ecco_recovery_result
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Held Back"
    id: ecco_recovery_held_back
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Fault Code"
    id: ecco_recovery_fault_code
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Step"
    id: ecco_recovery_step
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Mode"
    id: ecco_recovery_mode
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Readiness"
    id: ecco_recovery_readiness
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Status"
    id: ecco_recovery_status
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Fallback Profile Targets"
    id: ecco_fallback_profile_targets
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Fallback Profile Version"
    id: ecco_fallback_profile_version
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Gate Last Decision"
    id: ecco_gate_last_decision
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Gate Last Reason"
    id: ecco_gate_last_reason
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO CT State"
    id: ecco_ct_state
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Protection Response"
    id: ecco_protection_response
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Request Ack"
    id: ecco_request_ack
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Start Inhibit"
    id: ecco_start_inhibit
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Planned Stop Owed Slots"
    id: ecco_planned_stop_owed_slots
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Lease Adjustments"
    id: ecco_lease_adjustments
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO Last Event"
    id: ecco_last_event
    icon: "mdi:shield-check-outline"
    update_interval: never

  - platform: template
    name: "ECCO R1 Contract"
    id: ecco_r1_contract
    entity_category: diagnostic
    icon: "mdi:shield-check-outline"
    update_interval: never

sensor:
""")),
    Edit(8, 'sensor',
         _blk(r"""

script:
"""),
         _blk(r"""

  # ===========================================================================================================================
  # ECCO R1 (contract ecco-r1/1.0, WP1): sensor entities of the runtime (18)
  # Published by the 1 s interval at the end of this file from the runtime (firmware/include/ecco_r1_runtime.h); a value is published only when it changed.
  # ===========================================================================================================================
  - platform: template
    name: "ECCO F4 Last Epoch"
    id: ecco_f4_last_epoch
    unit_of_measurement: "s"
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Event Seq"
    id: ecco_recovery_event_seq
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Recovery Event Epoch"
    id: ecco_recovery_event_epoch
    unit_of_measurement: "s"
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Fallback Profile Normal Current"
    id: ecco_fallback_profile_normal_current
    unit_of_measurement: "A"
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Gate Headroom (W)"
    id: ecco_gate_headroom_w
    unit_of_measurement: "W"
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Gate Safe Current (A)"
    id: ecco_gate_safe_current_a
    unit_of_measurement: "A"
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Gate Import Estimate (W)"
    id: ecco_gate_import_estimate_w
    unit_of_measurement: "W"
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Deadman Remaining (s)"
    id: ecco_deadman_remaining_s
    unit_of_measurement: "s"
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Supervision Supervised (s)"
    id: ecco_supervision_supervised_s
    unit_of_measurement: "s"
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO CT Age (s)"
    id: ecco_ct_age_s
    unit_of_measurement: "s"
    accuracy_decimals: 0
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Counter F4 Runs"
    id: ecco_counter_f4_runs
    accuracy_decimals: 0
    state_class: total_increasing
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Counter F4 Unconfirmed"
    id: ecco_counter_f4_unconfirmed
    accuracy_decimals: 0
    state_class: total_increasing
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Counter Recoveries"
    id: ecco_counter_recoveries
    accuracy_decimals: 0
    state_class: total_increasing
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Counter Gate Allowed"
    id: ecco_counter_gate_allowed
    accuracy_decimals: 0
    state_class: total_increasing
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Counter Gate Held"
    id: ecco_counter_gate_held
    accuracy_decimals: 0
    state_class: total_increasing
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Counter Unexplained Changes"
    id: ecco_counter_unexplained_changes
    accuracy_decimals: 0
    state_class: total_increasing
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Counter Start Inhibits"
    id: ecco_counter_start_inhibits
    accuracy_decimals: 0
    state_class: total_increasing
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

  - platform: template
    name: "ECCO Counter Protection Untrusted"
    id: ecco_counter_protection_untrusted
    accuracy_decimals: 0
    state_class: total_increasing
    entity_category: diagnostic
    icon: "mdi:counter"
    update_interval: never

script:
""")),
    Edit(9, 'script r1_boot and r1_pump (before the Fallback Profile REVIEW banner: the legacy INVALIDATE suite needs the invalidate script to stay the LAST script)',
         _blk(r"""
  # =====================================================================
  # Fallback Profile REVIEW (FB-B1) - read-only "Review Current Configuration"
"""),
         _blk(r"""
  # ===========================================================================================================================
  # ECCO R1 (WP1): the BOOT of the runtime. It runs ONCE, from the first 1 s tick (never from on_boot: the legacy fallback harness transpiles every on_boot lambda and does not model ecco_r1). It loads the
  # stored R1 records (the recovery record, the URM mode, the start inhibits, the owed planned stop) and boots the runtime. A record that cannot be read is NEVER taken as absent: the load status goes to
  # r1_boot, which treats a defective record as a latch and an unreadable store as DURABLE_LOST. Reads and RAM only. Until it has run the tick and the pump do nothing.
  # ===========================================================================================================================
  - id: r1_boot
    mode: single
    then:
      - lambda: |-
          ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          f.now_ms = millis();
          ecco_r1::R1BootIn b;
          ecco_r1::RecoveryV2Bytes rb{};
          b.rec_load = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagRecoveryV2), rb);
          if (b.rec_load == ecco_r1::RL_OK) b.rec = ecco_r1::decode_recovery_v2(rb);
          ecco_r1::SmallBytes sb{};
          b.settings_load = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagUrmSettingsV1), sb);
          if (b.settings_load == ecco_r1::RL_OK) b.settings = ecco_r1::decode_settings(sb);
          ecco_r1::SmallBytes ib{};
          b.inhibit_load = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagInhibitV1), ib);
          if (b.inhibit_load == ecco_r1::RL_OK) b.inhibit = ecco_r1::decode_inhibit(ib);
          ecco_r1::SmallBytes pb{};
          b.planned_load = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagPlannedStopV1), pb);
          if (b.planned_load == ecco_r1::RL_OK) b.planned = ecco_r1::decode_planned(pb);
          b.ring_load = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagRecoveryRingV2), b.ring);  // D4n (S-003): the ring of the last 8 episodes (history only)
          ecco_r1::ProfileV2Bytes v2b{};
          ecco_r1::r1_profile_set_loaded(ecco_r1::r1_profile_cache(), (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagProfileV2), v2b), v2b);
          // D4m (N1, L2): the lease record V2 puts the latched import ceiling of an open Gentle lease back (the legacy boot reset it to 11,000 W): only the SAME lease (the original current equals),
          // only a readable undamaged record, never above 11,000 W
          ecco_r1::LeaseBytes lb{};
          const uint8_t lease_load = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagLeaseV2), lb);
          ecco_r1::r1_lease_set_loaded(ecco_r1::r1_lease_cache(), lease_load, lb);
          {
            const uint32_t restored = ecco_r1::lease_restore_ceiling(lease_load, ecco_r1::r1_lease_cache().rec, id(gentle_snapshot_valid) && !id(gentle_recovery_metadata_corrupt), id(gentle_orig_a));
            if (restored != 0) id(gentle_import_ceiling_w) = restored;
          }
          // the lease and snapshot flags were loaded by the on_boot steps (this script runs from the first 1 s tick, after them)
          const bool r1_stop_owed = id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;  // an owed stopped source is an open obligation (D4c)
          f.obligation_open = id(gentle_snapshot_valid) || id(gentle_active_persisted) || r1_stop_owed || id(free_power_snapshot_valid) || id(free_power_active_persisted) ||
                              id(dump_snapshot_valid) || id(dump_active_persisted) || id(reg244_snapshot_valid);
          f.feature_mask = (uint8_t) ((id(gentle_snapshot_valid) || id(gentle_active_persisted) || r1_stop_owed ? ecco_r1::kFeatureGentle : 0) |
                                      (id(free_power_snapshot_valid) || id(free_power_active_persisted) ? ecco_r1::kFeatureFreePower : 0) |
                                      (id(dump_snapshot_valid) || id(dump_active_persisted) ? ecco_r1::kFeatureDump : 0) |
                                      (id(reg244_snapshot_valid) ? ecco_r1::kFeatureReg244 : 0));
          f.ceiling_latched_w = (id(gentle_snapshot_valid) || id(gentle_active_persisted) || r1_stop_owed) ? (int32_t) id(gentle_import_ceiling_w) : 0;  // the episode a boot opens records THIS ceiling
          ecco_r1::r1_boot(rt, f, b);
          ESP_LOGI("ecco_r1", "R1 runtime booted: record load %u, mode %s, latch %s", (unsigned) b.rec_load, ecco_r1::urm_mode_text(rt.urm.mode), ecco_r1::urm_latch(rt.urm) ? "SET" : "clear");

  # ===========================================================================================================================
  # ECCO R1 (WP1, D4j, SV-006): the PROFILE V2 SIDECAR of the V1 Review and Save flow. The V1 flow (arm, the review, 'SAVE <review id>', the two-pass read, the V1 transaction) is unchanged and is the
  # only way an owner saves a profile. A Save (or an Invalidate) that commits during THIS boot raises the V1 generation; the sidecar then stores the V2 record built from the very 31 words the owner
  # reviewed (never a default, never an interpretation) or refuses it BEFORE anything is stored when the V2 domain cannot hold it (the reason is the event line). An older V1 record is NEVER converted
  # at boot (the contract: it reads PROFILE_STALE until the owner saves). A refused Save invalidates the previous V2 profile (the owner replaced it; the old one must not be restored). One durable
  # commit per attempt, reread before the RAM copy changes, at most 6 attempts 10 s apart. It never touches the inverter and never takes a bus flag.
  # ===========================================================================================================================
  - id: r1_profile_v2_sync
    mode: single
    then:
      - lambda: |-
          // 9.4 (owner amendment b): the V2 verdict on the CURRENT review candidate of the V1 flow, published with the profile version (FW-047) BEFORE the owner types SAVE (OK, NOT_ELIGIBLE or the
          // refusal and its reason). It only reads the candidate and writes the facts: nothing is stored, the V1 gate is not touched.
          {
            ecco_r1::R1Facts &vf = ecco_r1::r1_facts();
            ecco_r1::r1_candidate_verdict(id(fallback_profile_cand_valid), id(fallback_profile_cand_saveable), id(fallback_profile_cand_words).data(), vf.cand_verdict, sizeof(vf.cand_verdict));
          }
          if (!id(fallback_profile_boot_loaded)) return;
          if (id(fallback_profile_save_ctx_valid) && id(fallback_profile_save_ctx_id) != 0) id(r1_v2_nonce) = (uint32_t) id(fallback_profile_save_ctx_id);  // the review id the owner confirmed
          if (id(fallback_profile_op_in_progress)) return;  // a V1 operation is running: look again when it has finished
          const ecco_fallback::FallbackProfileV1 v1 = ecco_fallback::decode_profile(id(fallback_profile_bytes));
          const uint8_t v1_cls = ecco_fallback::classify_profile(id(fallback_profile_load), v1);
          const bool v1_known = v1_cls == ecco_fallback::PROFILE_VALID || v1_cls == ecco_fallback::PROFILE_INVALIDATED;
          const uint32_t v1_gen = v1_known ? v1.generation : 0u;
          {  // D7 (contract 8.1, FW-040): a VALID V2 record older (or otherwise different) than the V1 record is STALE (the sidecar commit of the newest Save never happened, or an older firmware saved a V1 record after a rollback): the facts read INVALIDATED, nothing is restored from it
            ecco_r1::R1ProfileCache &sc = ecco_r1::r1_profile_cache();
            const bool was_stale = sc.stale;
            sc.stale = ecco_r1::r1_profile_stale(sc, v1_known, v1_gen);
            sc.v1_only = ecco_r1::r1_profile_v1_only(sc, v1_cls == ecco_fallback::PROFILE_VALID);
            if (sc.stale && !was_stale) ecco_r1::r1_event(ecco_r1::r1_rt(), millis(), "PROFILE", "V2_STALE", "DEMOTED", "the Profile V2 record is not the generation of the saved V1 profile: Review and Save again");
          }
          if (!id(r1_v1_gen_known)) {  // the first look of this boot: the generation the stored V1 record already has is NOT a Save of this boot
            id(r1_v1_gen_boot) = v1_gen;
            id(r1_v1_gen_known) = true;
            return;
          }
          if (v1_gen == 0 || v1_gen <= id(r1_v1_gen_boot) || v1_gen == id(r1_v2_done_gen) || id(fallback_profile_save_unconfirmed)) return;
          const uint32_t ms = millis();
          if (id(r1_v2_tries) > 0 && (int32_t) (ms - id(r1_v2_next_ms)) < 0) return;
          ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
          ecco_r1::R1ProfileCache &pc = ecco_r1::r1_profile_cache();
          ecco_r1::FallbackProfileV2 p2{};
          bool settle = false;  // true: this V1 generation is decided (stored, refused or invalidated)
          char why[160];
          why[0] = 0;
          if (v1_cls == ecco_fallback::PROFILE_VALID) {
            const ecco_fbcap::CaptureWords words = ecco_fbcap::words_of(v1);
            if (!ecco_r1::r1_profile_v2_storable(words.data(), why, sizeof(why))) {
              // the V2 domain cannot hold this Save: nothing new is stored and the previous V2 profile is invalidated (it must not be restored over the owner's newer decision)
              ecco_r1::r1_event(rt, millis(), "PROFILE", "V2_NOT_STORED", "REFUSED", why);
              ESP_LOGW("ecco_r1", "Profile V2 not stored: %s", why);
              if (pc.cls == ecco_r1::PC_VALID) p2 = ecco_r1::r1_profile_v2_invalidated(pc.p, v1_gen);
              else settle = true;
            } else {
              p2 = ecco_r1::r1_profile_v2_from_words(words.data(), v1_gen, v1.captured_epoch, id(r1_v2_nonce), (uint16_t) 0, (uint16_t) 0);  // registers 210 and 211 are information only (shown, never written): 0 here
            }
          } else if (pc.cls == ecco_r1::PC_VALID) {
            p2 = ecco_r1::r1_profile_v2_invalidated(pc.p, v1_gen);  // the owner invalidated the V1 profile this boot: the V2 profile goes with it
          } else {
            settle = true;
          }
          if (!settle) {
            const ecco_r1::ProfileV2Bytes bytes = ecco_r1::encode_profile_v2(p2);
            bool ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_r1::kTagProfileV2), bytes);
            ecco_r1::ProfileV2Bytes back{};
            const uint8_t ld = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagProfileV2), back);
            ecco_r1::R1ProfileCache fresh;
            ecco_r1::r1_profile_set_loaded(fresh, ld, back);
            const bool want_valid = !(p2.flags & ecco_r1::PROFILE_V2_FLAG_INVALIDATED);
            ok = ok && ld == ecco_r1::RL_OK && back == bytes && (want_valid ? fresh.cls == ecco_r1::PC_VALID : fresh.cls == ecco_r1::PC_INVALIDATED);
            if (ok) {
              pc = fresh;
              settle = true;
              ecco_r1::r1_event(rt, millis(), "PROFILE", want_valid ? "V2_STORED" : "V2_INVALIDATED", "OK", why[0] != 0 ? why : "the Profile V2 record was committed and read back");  // a refused Save keeps its reason in the line
              ESP_LOGW("ecco_r1", "Profile V2 %s (generation %u)", want_valid ? "stored" : "invalidated", (unsigned) v1_gen);
            } else {
              id(r1_v2_tries) = (uint8_t) (id(r1_v2_tries) + 1);
              id(r1_v2_next_ms) = ms + 10000u;
              if (id(r1_v2_tries) >= 6) {
                ecco_r1::r1_event(rt, millis(), "PROFILE", "V2_NOT_STORED", "FAILED", "the Profile V2 record could not be committed after 6 attempts; the previous profile state stands");
                settle = true;
              }
            }
          }
          if (settle) {
            id(r1_v2_done_gen) = v1_gen;
            id(r1_v2_tries) = 0;
          }

  # ===========================================================================================================================
  # ECCO R1 (WP1, D4m, S-004, N1, L2): the LEASE RECORD V2 SIDECAR. The Gentle lease engine latches the plan's import ceiling at START but kept it in RAM and reset it to 11,000 W at every boot
  # (the plan's own, lower ceiling was forgotten). This keeps a 32-byte record of the lease's extras (the latched ceiling, the forced-decrease budget used, the staged floor and maximum, the
  # lease bound, the adjusted-register and planned-owed masks) NEXT TO the lease engine's own record (which is not replaced): once per second it builds the wanted record from the lease engine's
  # globals and commits it, read back, when it differs (not for the change counter alone; one attempt per 10 s; six failures in a row stop the attempts of this boot). r1_boot puts the ceiling back.
  # RAM and the one durable record only: no Modbus, no bus flag, nothing written to the lease engine.
  # ===========================================================================================================================
  - id: r1_lease_sync
    mode: single
    then:
      - lambda: |-
          ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
          if (!rt.booted) return;
          if (id(gentle_snapshot_valid) && id(gentle_recovery_metadata_corrupt)) return;  // the lease record cannot be trusted: the stored extras are left as they are
          ecco_r1::R1LeaseCache &lc = ecco_r1::r1_lease_cache();
          ecco_r1::R1LeaseIn in;
          in.open = id(gentle_snapshot_valid);
          in.original_a = id(gentle_orig_a);
          in.floor_a = id(gentle_floor_a);
          in.max_a = id(gentle_max_a);
          in.forced = id(gentle_forced_writes);
          in.changes = id(gentle_changes);
          in.ceiling_w = id(gentle_import_ceiling_w);
          in.bound_s = (id(gentle_start_epoch) != 0 && id(gentle_end_epoch) > id(gentle_start_epoch)) ? (uint32_t) (id(gentle_end_epoch) - id(gentle_start_epoch)) : 0u;  // the length of the lease window (informational)
          in.end_epoch = id(gentle_end_epoch);
          in.start_epoch = id(gentle_start_epoch);
          in.adjusted = id(gentle_v_a) != id(gentle_orig_a);
          in.planned_owed = rt.planned.state == ecco_r1::PSS_OWED ? rt.planned.owed_mask : (uint8_t) 0;
          const ecco_r1::LeaseRecordV2 want = ecco_r1::r1_lease_want(in);
          const uint32_t ms = millis();
          if (!ecco_r1::r1_lease_commit_due(lc, want, ms)) return;
          const ecco_r1::LeaseBytes bytes = ecco_r1::encode_lease(want);
          bool ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_r1::kTagLeaseV2), bytes);
          ecco_r1::LeaseBytes back{};
          const uint8_t ld = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagLeaseV2), back);
          ok = ok && ld == ecco_r1::RL_OK && back == bytes;
          ecco_r1::r1_lease_commit_result(lc, want, ok, ms);
          if (!ok) ESP_LOGW("ecco_r1", "the lease record V2 could not be committed (attempt %u of %u)", (unsigned) lc.fails, (unsigned) ecco_r1::kLeaseMaxFails);

  # ===========================================================================================================================
  # ECCO R1 (contract ecco-r1/1.0, WP1): THE PUMP. One operation per run, asked of the runtime (ecco_r1::r1_next_io) and reported back (r1_io_result). The runtime decides EVERYTHING:
  # F4 (STOP GRID CHARGING: single-word clears of the Grid bit of registers 274..279, verified by two reads at least 2 s apart), the Universal Recovery Manager's lowering and restore
  # writes (registers 230, 244, 256..261, 268..273, 274..279; every raise passes the safe-release gate T_cur inside the runtime), the protective step-down of register 230 (a
  # decrease-only write after a read that showed a higher value) and the durable commits of the R1 records. This script only performs what it is told, one literal write per register
  # so the write-surface analyser can pin each, and reports the result.
  # F4 NEEDS no clock, no lease, no arm, no plan and no Home Assistant, and it does NOT wait for the other writers' flags beyond the 3 s the core allows (an emergency stop must not
  # queue behind a slow transaction): it sets its OWN flag r1_op_in_progress while an operation is in flight. The OTHER writers do not check that flag yet (the next wiring step adds it to
  # their bus checks: registry/tests/test_r1_firmware_wiring.py PENDING); until then the Modbus client serialises the frames. It never takes manual_write_in_progress: a held lock of another
  # transaction is not released or overwritten by it.
  # ===========================================================================================================================
  - id: r1_pump
    mode: single
    then:
      - lambda: |-
          ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          f.now_ms = millis();
          ecco_r1::R1Io io = ecco_r1::r1_next_io(rt, f);
          id(r1_io_kind) = io.kind;
          id(r1_io_reg) = io.reg;
          id(r1_io_value) = io.value;
          id(r1_io_count) = io.count;
          id(r1_io_done) = false;
          id(r1_io_ok) = false;
          id(r1_op_in_progress) = io.kind == ecco_r1::IO_READ || io.kind == ecco_r1::IO_WRITE;
      - if:
          condition:
            lambda: 'return id(r1_io_kind) == ecco_r1::IO_COMMIT_RECORD;'
          then:
            - lambda: |-
                ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
                ecco_r1::R1Facts &f = ecco_r1::r1_facts();
                ecco_r1::RecoveryV2Bytes rb = ecco_r1::encode_recovery_v2(rt.urm.rec);
                bool ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_r1::kTagRecoveryV2), rb);
                f.now_ms = millis();
                ecco_r1::r1_io_result(rt, f, ok, nullptr, 0);
      - if:
          condition:
            lambda: 'return id(r1_io_kind) == ecco_r1::IO_COMMIT_SMALL;'
          then:
            - lambda: |-
                ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
                ecco_r1::R1Facts &f = ecco_r1::r1_facts();
                bool ok = false;
                if (id(r1_io_reg) == ecco_r1::SMALL_PLANNED) ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_r1::kTagPlannedStopV1), ecco_r1::encode_planned(rt.planned));
                else if (id(r1_io_reg) == ecco_r1::SMALL_INHIBIT) ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_r1::kTagInhibitV1), ecco_r1::encode_inhibit(rt.inhibit));
                else if (id(r1_io_reg) == ecco_r1::SMALL_SETTINGS) ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_r1::kTagUrmSettingsV1), ecco_r1::encode_settings(rt.settings));
                else if (id(r1_io_reg) == ecco_r1::SMALL_RING) ok = ecco_durable::commit_record(ecco_durable::key_for(ecco_r1::kTagRecoveryRingV2), ecco_r1::encode_ring(rt.recovery_ring));  // D4n (S-003): the last 8 episodes
                f.now_ms = millis();
                ecco_r1::r1_io_result(rt, f, ok, nullptr, 0);
      - if:
          condition:
            lambda: 'return id(r1_io_kind) == ecco_r1::IO_TERMINATE;'
          then:
            - lambda: |-
                // R2 TERMINATE IN PLACE: every automation is ended where it stands; NOTHING is raised and nothing is written to the inverter; END, Force, Accept and a lease's own raising restore
                // are never called.
                //   Gentle: the lease goes to HOLDING under the latch (no plan input, no raise, the protective step-down continues).
                //   Free Power and Dump: the lease is closed and its obligation retired as "ended by recovery": the durable marker is cleared (then the RAM flags follow), the START arm is off, the
                //   values the inverter holds are KEPT (F4 has stopped the grid charge; the recovery manager lowers them and later restores toward the SAVED PROFILE, never toward the lease's snapshot).
                // A Free Power or Dump transaction that is on the bus (a START or a restore) is not interrupted, and a durable clear that fails is not reported either: this lambda then DECLINES (it
                // does not call r1_terminated) and the runtime asks again after its 8 s result timeout, so an obligation is never reported as retired while its marker still stands.
                if (id(free_power_operation_in_progress) || id(dump_operation_in_progress)) {
                  ESP_LOGW("ecco_r1", "R2 terminate-in-place deferred: a Free Power or Dump transaction is on the bus");
                  return;
                }
                bool changed = false;
                bool declined = false;
                if (id(gentle_snapshot_valid) && id(gentle_active_persisted) && !id(gentle_restore_requested) && !id(gentle_holding)) {
                  id(gentle_holding) = true;
                  changed = true;
                  id(gentle_charge_status).publish_state("HOLDING - ended in place by the recovery manager; no plan input and no raise; the lease ends at its window end or by END");
                  id(gentle_charge_note).execute((int) ecco_gentle::R_NOT_ACTIVE, std::string("terminated in place by the recovery manager (HOLDING)"));
                }
                if ((id(free_power_snapshot_valid) || id(free_power_active_persisted) || id(free_power_marker_state) != ecco_durable::MARKER_CLEAR) && !id(free_power_recovery_metadata_corrupt)) {
                  ecco_durable::ValidMarker cleared{ecco_durable::VALID_MARKER_MAGIC, ecco_durable::MARKER_CLEAR};
                  if (ecco_durable::commit_record(ecco_durable::key_for(ecco_durable::FREE_POWER_VALID_TAG), cleared)) {
                    id(free_power_marker_state) = ecco_durable::MARKER_CLEAR;
                    id(free_power_snapshot_valid) = false;
                    id(free_power_active_persisted) = false;
                    id(free_power_restore_requested) = false;
                    id(free_power_end_epoch) = 0;
                    id(free_power_write_enable).turn_off();
                    id(free_power_status).publish_state("ENDED IN PLACE by the recovery manager - the Free Power lease is closed and nothing was raised; the inverter values are kept until the saved profile is restored");
                    changed = true;
                  } else {
                    declined = true;
                  }
                }
                if ((id(dump_snapshot_valid) || id(dump_active_persisted) || id(dump_marker_state) != ecco_durable::MARKER_CLEAR) && !id(dump_recovery_metadata_corrupt)) {
                  ecco_durable::ValidMarker cleared{ecco_durable::VALID_MARKER_MAGIC, ecco_durable::MARKER_CLEAR};
                  if (ecco_durable::commit_record(ecco_durable::key_for(ecco_durable::DUMP_TO_GRID_VALID_TAG), cleared)) {
                    id(dump_marker_state) = ecco_durable::MARKER_CLEAR;
                    id(dump_snapshot_valid) = false;
                    id(dump_active_persisted) = false;
                    id(dump_restore_requested) = false;
                    id(dump_end_epoch) = 0;
                    id(dump_write_enable).turn_off();
                    id(dump_controller_state) = "IDLE";
                    id(dump_controller_state_sensor).publish_state("IDLE");
                    id(dump_status).publish_state("ENDED IN PLACE by the recovery manager - the Dump to Grid lease is closed and nothing was raised; the inverter values are kept until the saved profile is restored");
                    changed = true;
                  } else {
                    declined = true;
                  }
                }
                if (declined) {
                  ESP_LOGW("ecco_r1", "R2 terminate-in-place deferred: the durable clear of a Free Power or Dump marker failed; the runtime asks again");
                  return;
                }
                ESP_LOGW("ecco_r1", "R2 terminate-in-place: %s", changed ? "a lease was ended in place" : "no lease was open");
                ecco_r1::R1Facts &f = ecco_r1::r1_facts();
                f.now_ms = millis();
                ecco_r1::r1_terminated(ecco_r1::r1_rt(), f, changed);
      - if:
          condition:
            lambda: 'return id(r1_io_kind) == ecco_r1::IO_READ;'
          then:
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 274 && id(r1_io_count) == 6;'
                then:
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 274
                      count: 6
                      on_response:
                        then:
                          - lambda: |-
                              uint16_t *buf = ecco_r1::r1_io_buf();
                              for (size_t i = 0; i < values.size() && i < 64; i++) buf[i] = values[i];
                              id(r1_io_ok) = values.size() >= 6;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 230 && id(r1_io_count) == 3;'
                then:
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      count: 3
                      on_response:
                        then:
                          - lambda: |-
                              uint16_t *buf = ecco_r1::r1_io_buf();
                              for (size_t i = 0; i < values.size() && i < 64; i++) buf[i] = values[i];
                              id(r1_io_ok) = values.size() >= 3;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 241 && id(r1_io_count) == 53;'
                then:
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 241
                      count: 53
                      on_response:
                        then:
                          - lambda: |-
                              uint16_t *buf = ecco_r1::r1_io_buf();
                              for (size_t i = 0; i < values.size() && i < 64; i++) buf[i] = values[i];
                              id(r1_io_ok) = values.size() >= 53;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 230 && id(r1_io_count) == 1;'
                then:
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      count: 1
                      on_response:
                        then:
                          - lambda: |-
                              uint16_t *buf = ecco_r1::r1_io_buf();
                              for (size_t i = 0; i < values.size() && i < 64; i++) buf[i] = values[i];
                              id(r1_io_ok) = values.size() >= 1;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
      - if:
          condition:
            lambda: 'return id(r1_io_kind) == ecco_r1::IO_WRITE;'
          then:
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 230;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 244;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 244
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 256;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 256
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 257;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 257
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 258;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 258
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 259;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 259
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 260;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 260
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 261;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 261
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 268;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 268
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 269;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 269
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 270;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 270
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 271;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 271
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 272;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 272
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 273;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 273
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 274;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 274
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 275;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 275
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 276;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 276
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 277;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 277
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 278;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 278
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
            - if:
                condition:
                  lambda: 'return id(r1_io_reg) == 279;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 279
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: |-
                              id(r1_io_ok) = true;
                              id(r1_io_done) = true;
                      on_error:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_no_response:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
                      on_not_sent:
                        then:
                          - lambda: 'id(r1_io_done) = true;'
      - wait_until:
          condition:
            lambda: 'return id(r1_io_done) || (id(r1_io_kind) != ecco_r1::IO_READ && id(r1_io_kind) != ecco_r1::IO_WRITE);'
          timeout: 3000ms
      - lambda: |-
          if (id(r1_io_kind) == ecco_r1::IO_READ || id(r1_io_kind) == ecco_r1::IO_WRITE) {
            ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
            ecco_r1::R1Facts &f = ecco_r1::r1_facts();
            bool ok = id(r1_io_done) && id(r1_io_ok);
            f.now_ms = millis();
            ecco_r1::r1_io_result(rt, f, ok, ecco_r1::r1_io_buf(), id(r1_io_count));
            id(r1_op_in_progress) = false;
          }

  # =====================================================================
  # Fallback Profile REVIEW (FB-B1) - read-only "Review Current Configuration"
""")),
    Edit(10, 'button',
         _blk(r"""

interval:
"""),
         _blk(r"""

  # ECCO R1 (WP1, contract FW-001): STOP GRID CHARGING (F4). One press, no arm, no confirmation, never refused. It clears the Grid bit of every ticked slot (registers 274..279) and only that;
  # it never raises or re-ticks anything and is never placed beside an END or RESTORE control (the dashboard keeps them apart). It needs no clock, no lease and no Home Assistant.
  - platform: template
    name: "STOP GRID CHARGING"
    id: stop_grid_charging_button
    icon: "mdi:flash-off"
    on_press:
      - lambda: |-
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          f.now_ms = millis();
          ecco_r1::r1_stop_grid_charging(ecco_r1::r1_rt(), f, "OWNER_STOP");

interval:
""")),
    Edit(11, 'interval',
         _blk(r"""
            }
          } else {
            id(manual_tou_owner_seen) = false;
            id(manual_config_last_result).publish_state("Manual TOU staging invalidated - Free Power / Dump to Grid released TOU settings; Load is available again after the next configuration refresh");
            ESP_LOGI("manual_config", "TOU ownership ended - Manual TOU staging invalidated; Load fenced until a post-release configuration refresh");
          }
"""),
         _blk(r"""
            }
          } else {
            id(manual_tou_owner_seen) = false;
            id(manual_config_last_result).publish_state("Manual TOU staging invalidated - Free Power / Dump to Grid released TOU settings; Load is available again after the next configuration refresh");
            ESP_LOGI("manual_config", "TOU ownership ended - Manual TOU staging invalidated; Load fenced until a post-release configuration refresh");
          }

  # ECCO R1 (contract ecco-r1/1.0, WP1): the 1 s tick. Gathers the facts, runs the runtime (the dead-man, the protection-data trust, the post-raise watch, the grid-loss and the owed
  # planned stop are all decided there), publishes what changed and starts the pump when it is not running. RAM only: no Modbus operation and no durable access here.
  - interval: 1s
    then:
      - lambda: |-
          ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          uint32_t ms = millis();
          f.now_ms = ms;
          // the runtime is booted by the script r1_boot from the first tick (the stored records are read there, not in on_boot); until then nothing else happens
          if (!rt.booted) {
            id(r1_boot).execute();
            return;
          }
          // the supervision heartbeat reaches the runtime from the globals the legacy heartbeat action already maintains (that lambda is pinned by the supervision suites and stays untouched)
          if (id(supervision_valid_count) > 0 && (!rt.hb_have || rt.hb_last_ms != id(supervision_last_valid_ms))) ecco_r1::r1_heartbeat(rt, id(supervision_last_valid_ms));
          auto wall = id(ntp_time).now();
          f.clock_trusted = id(ntp_synced) && wall.is_valid();
          f.epoch = f.clock_trusted ? (uint32_t) wall.timestamp : 0u;
          f.telemetry_online = id(telemetry_online).has_state() && id(telemetry_online).state;
          f.grid_known = id(ecco_grid_connected).has_state();
          f.grid_connected = f.grid_known && id(ecco_grid_connected).state;
          f.bus_free = !id(manual_write_in_progress) && !id(correction_in_progress) && !id(free_power_operation_in_progress) && !id(reg244_apply_in_progress) &&
                       !id(dump_operation_in_progress) && !id(gentle_operation_in_progress) && !id(r1_op_in_progress) &&
                       id(inverter_modbus)->tx_buffer_empty() && !id(inverter_modbus)->tx_blocked();
          bool gentle_open = id(gentle_snapshot_valid) || id(gentle_active_persisted) || id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;  // an owed stopped source is an open obligation
          bool fp_open = id(free_power_snapshot_valid) || id(free_power_active_persisted);
          bool dump_open = id(dump_snapshot_valid) || id(dump_active_persisted);
          bool r244_open = id(reg244_snapshot_valid);
          f.obligation_open = gentle_open || fp_open || dump_open || r244_open;
          f.feature_mask = (uint8_t) ((gentle_open ? ecco_r1::kFeatureGentle : 0) | (fp_open ? ecco_r1::kFeatureFreePower : 0) | (dump_open ? ecco_r1::kFeatureDump : 0) |
                                      (r244_open ? ecco_r1::kFeatureReg244 : 0));
          f.ceiling_latched_w = gentle_open ? (int32_t) id(gentle_import_ceiling_w) : 0;
          bool mean_ok = false;
          int32_t mean = ecco_r1::r1_ct_mean30(rt, ms, &mean_ok);
          f.import_latest_w = rt.ct.have ? rt.ct.last_w : 0;
          f.import_mean30_w = mean_ok ? mean : f.import_latest_w;
          f.protective_floor_a = ecco_gentle::protective_floor(id(gentle_floor_a));
          f.supervision_stable = id(supervision_stable);
          f.arm_on = id(ecco_recovery_arm).state;
          // D4j: the saved profile is the V2 record (loaded at the boot, written only by the sidecar of an owner Save): no valid V2 profile means the URM only protects (it never restores)
          // and every START refuses with PROFILE_NOT_VALID. The live compare (FW-044) reads the poll cache: valid, online, polled at most 90 s ago and not in the middle of a poll
          id(r1_profile_v2_sync).execute();
          id(r1_lease_sync).execute();  // D4m: the latched ceiling of the lease survives a reboot (S-004)
          {
            ecco_r1::R1ProfileCache &pc = ecco_r1::r1_profile_cache();
            f.profile_class = ecco_r1::r1_profile_class(pc);
            f.profile_stale = ecco_r1::r1_profile_stale_shown(pc);
            f.profile = pc.p;
            ecco_r1::UrmLive lv;
            lv.r244 = id(manual_cfg_reg244_raw);
            lv.power[0] = id(manual_cfg_reg256_raw);
            lv.power[1] = id(manual_cfg_reg257_raw);
            lv.power[2] = id(manual_cfg_reg258_raw);
            lv.power[3] = id(manual_cfg_reg259_raw);
            lv.power[4] = id(manual_cfg_reg260_raw);
            lv.power[5] = id(manual_cfg_reg261_raw);
            lv.target[0] = id(manual_cfg_reg268_raw);
            lv.target[1] = id(manual_cfg_reg269_raw);
            lv.target[2] = id(manual_cfg_reg270_raw);
            lv.target[3] = id(manual_cfg_reg271_raw);
            lv.target[4] = id(manual_cfg_reg272_raw);
            lv.target[5] = id(manual_cfg_reg273_raw);
            lv.source[0] = id(manual_cfg_reg274_raw);
            lv.source[1] = id(manual_cfg_reg275_raw);
            lv.source[2] = id(manual_cfg_reg276_raw);
            lv.source[3] = id(manual_cfg_reg277_raw);
            lv.source[4] = id(manual_cfg_reg278_raw);
            lv.source[5] = id(manual_cfg_reg279_raw);
            lv.r232 = id(manual_cfg_reg232_raw);
            lv.r243 = id(fbc_raw_243);
            lv.r248 = id(fbc_raw_248);
            lv.times[0] = id(manual_cfg_reg250_raw);
            lv.times[1] = id(manual_cfg_reg251_raw);
            lv.times[2] = id(manual_cfg_reg252_raw);
            lv.times[3] = id(manual_cfg_reg253_raw);
            lv.times[4] = id(manual_cfg_reg254_raw);
            lv.times[5] = id(manual_cfg_reg255_raw);
            lv.r230 = id(fbc_raw_230);
            const bool fresh = id(manual_config_raw_cache_valid) && id(fbc_raw_filled) && id(configuration_online).state && id(cfg_block_b_ok_ms) != 0 &&
                               (uint32_t) (ms - id(cfg_block_b_ok_ms)) <= 90000u && !id(poll_inverter_configuration_dispatch).is_running();
            f.profile_live_match = ecco_r1::r1_profile_live_match(pc, lv, fresh);
            // D4k: the slot facts (which slot runs, which slots may be re-ticked, when the Grid slot ends) from the same poll cache and the local time; fail closed (r1_slot_facts_apply)
            f.slot_table_ok = fresh && f.clock_trusted && wall.is_valid();
            for (uint8_t i = 0; i < 6; i++) {
              f.slot_time[i] = lv.times[i];
              f.slot_source[i] = lv.source[i];
              f.slot_target[i] = lv.target[i];
            }
            f.minute_of_day = wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0;
            f.second_of_minute = wall.is_valid() ? (uint8_t) wall.second : (uint8_t) 0;
            ecco_r1::r1_slot_facts_apply(f);
            // D4k (FW-095): the unexplained-change detector reads THIS poll cache (no bus read of its own, so no coordination with the other writers is needed). Every ECCO writer is reported for as
            // long as its ownership flag is set (a transaction lasts seconds; the runtime's own writes and the Gentle writer report themselves); each NEW poll is then compared with the one before.
            f.unexplained_enabled = true;
            if (id(manual_write_in_progress) || id(correction_in_progress) || id(free_power_operation_in_progress) || id(reg244_apply_in_progress) || id(dump_operation_in_progress) ||
                id(gentle_operation_in_progress)) ecco_r1::r1_note_write(rt, ms);
            ecco_r1::r1_observe_poll(rt, f, lv, (uint32_t) id(cfg_block_b_seq), fresh);
          }
          // D4k (OP-09): STOP AT TARGET. The facts of the Gentle lease and plan; the runtime asks F4 ONCE for this lease (a PLANNED stop, no latch) when the battery has met the plan target for 20 s and
          // the plan target is below the running Grid slot's own target. The lease ends through its own gated end; the owed Grid ticks come back as the baseline re-tick after the slot ends.
          f.gentle_active = id(gentle_snapshot_valid) && id(gentle_active_persisted) && !id(gentle_restore_requested) && !id(gentle_holding);
          f.soc_ok = ecco_r1::r1_reading_fresh(ms, id(dump_soc_last_update_ms)) && id(ecco_battery_soc).has_state() && !std::isnan(id(ecco_battery_soc).state);
          f.soc = f.soc_ok ? (uint8_t) lroundf(std::min(100.0f, std::max(0.0f, id(ecco_battery_soc).state))) : (uint8_t) 0;
          f.plan_target = id(gentle_plan_target);
          ecco_r1::r1_target_stop_tick(rt, f);
          // D4l (N3 over-import trip, N6 / C8 "protection never pauses"): the runtime's import governor (the post-raise watch: a breach steps register 230 down and, at the floor, asks F4, at most twice)
          // is kept alive for as long as a Free Power lease is open and while a Gentle lease sits in a lockout (an operator decision or an unreadable lease record: the legacy tick returns before its
          // own protective answer then). Only raises are blocked there; the protection keeps running.
          if (fp_open || (gentle_open && (id(gentle_operator_needed) || id(gentle_recovery_metadata_corrupt)))) ecco_r1::r1_note_raise(rt, ms);
          // 9.4: the V2 verdict on the review candidate is built by the script r1_profile_v2_sync (an interval that names the candidate globals is taken for the housekeeping tick by the fallback harness)
          ecco_r1::r1_tick(rt, f);
          ecco_r1::R1Pub &p = ecco_r1::r1_pub();
          ecco_r1::r1_publish(rt, f, p);
          ecco_r1::pub_text(id(ecco_f4_state), p.f4_state);
          ecco_r1::pub_text(id(ecco_f4_last_reason), p.f4_last_reason);
          ecco_r1::pub_text(id(ecco_f4_last_slots), p.f4_last_slots);
          ecco_r1::pub_num(id(ecco_f4_last_epoch), p.f4_last_epoch);
          ecco_r1::pub_text(id(ecco_recovery_state), p.recovery_state);
          ecco_r1::pub_bool(id(ecco_recovery_required), p.recovery_required);
          ecco_r1::pub_text(id(ecco_recovery_reason), p.recovery_reason);
          ecco_r1::pub_text(id(ecco_recovery_result), p.recovery_result);
          ecco_r1::pub_text(id(ecco_recovery_held_back), p.recovery_held_back);
          ecco_r1::pub_bool(id(ecco_recovery_unresolved_fault), p.unresolved_fault);
          ecco_r1::pub_text(id(ecco_recovery_fault_code), p.recovery_fault_code);
          ecco_r1::pub_num(id(ecco_recovery_event_seq), p.recovery_event_seq);
          ecco_r1::pub_num(id(ecco_recovery_event_epoch), p.recovery_event_epoch);
          ecco_r1::pub_text(id(ecco_recovery_step), p.recovery_step);
          ecco_r1::pub_text(id(ecco_recovery_mode), p.recovery_mode);
          ecco_r1::pub_text(id(ecco_recovery_readiness), p.recovery_readiness);
          ecco_r1::pub_bool(id(ecco_recovery_ready), p.recovery_ready);
          ecco_r1::pub_bool(id(ecco_urm_ready), p.urm_ready);
          ecco_r1::pub_text(id(ecco_recovery_status), p.recovery_status);
          ecco_r1::pub_bool(id(ecco_fallback_profile_valid), p.fallback_valid);
          ecco_r1::pub_bool(id(ecco_fallback_live_match), p.fallback_live_match);
          ecco_r1::pub_text(id(ecco_fallback_profile_targets), p.profile_targets);
          ecco_r1::pub_num(id(ecco_fallback_profile_normal_current), p.profile_normal_current);
          ecco_r1::pub_text(id(ecco_fallback_profile_version), p.profile_version);
          ecco_r1::pub_num(id(ecco_gate_headroom_w), p.gate_headroom_w);
          ecco_r1::pub_text(id(ecco_gate_last_decision), p.gate_last_decision);
          ecco_r1::pub_text(id(ecco_gate_last_reason), p.gate_last_reason);
          ecco_r1::pub_num(id(ecco_gate_safe_current_a), p.gate_safe_current_a);
          ecco_r1::pub_num(id(ecco_gate_import_estimate_w), p.gate_import_estimate_w);
          ecco_r1::pub_bool(id(ecco_post_raise_watch), p.post_raise_watch);
          ecco_r1::pub_bool(id(ecco_deadman_armed), p.deadman_armed);
          ecco_r1::pub_num(id(ecco_deadman_remaining_s), p.deadman_remaining_s);
          ecco_r1::pub_num(id(ecco_supervision_supervised_s), p.supervised_s);
          ecco_r1::pub_bool(id(ecco_ct_fresh), p.ct_fresh);
          ecco_r1::pub_text(id(ecco_ct_state), p.ct_state);
          ecco_r1::pub_num(id(ecco_ct_age_s), p.ct_age_s);
          ecco_r1::pub_bool(id(ecco_import_data_trusted), p.import_trusted);
          ecco_r1::pub_text(id(ecco_protection_response), p.protection_response);
          ecco_r1::pub_bool(id(ecco_inverter_link_ok), p.inverter_link_ok);
          ecco_r1::pub_text(id(ecco_request_ack), p.request_ack);
          ecco_r1::pub_text(id(ecco_start_inhibit), p.start_inhibit);
          ecco_r1::pub_bool(id(ecco_planned_stop_owed), p.planned_stop_owed);
          ecco_r1::pub_text(id(ecco_planned_stop_owed_slots), p.planned_owed_slots);
          ecco_r1::pub_bool(id(ecco_baseline_tick_overdue), p.baseline_overdue);
          ecco_r1::pub_text(id(ecco_lease_adjustments), p.lease_adjustments);
          ecco_r1::pub_text(id(ecco_last_event), p.last_event);
          ecco_r1::pub_text(id(ecco_r1_contract), p.r1_contract);
          ecco_r1::pub_num(id(ecco_counter_f4_runs), (int32_t) p.c_f4_runs);
          ecco_r1::pub_num(id(ecco_counter_f4_unconfirmed), (int32_t) p.c_f4_unconfirmed);
          ecco_r1::pub_num(id(ecco_counter_recoveries), (int32_t) p.c_recoveries);
          ecco_r1::pub_num(id(ecco_counter_gate_allowed), (int32_t) p.c_gate_allowed);
          ecco_r1::pub_num(id(ecco_counter_gate_held), (int32_t) p.c_gate_held);
          ecco_r1::pub_num(id(ecco_counter_unexplained_changes), (int32_t) p.c_unexplained);
          ecco_r1::pub_num(id(ecco_counter_start_inhibits), (int32_t) p.c_start_inhibits);
          ecco_r1::pub_num(id(ecco_counter_protection_untrusted), (int32_t) p.c_protection_untrusted);
          if (id(ecco_recovery_arm).state && (uint32_t) (ms - id(r1_arm_ms)) > ecco_r1::kArmWindowMs) id(ecco_recovery_arm).turn_off();
          // D4l (N4): every other dongle arm expires 60 s after it was turned on too: the TOU editor arm, the Free Power and Dump START arms and the three legacy recovery arms (the Gentle START arm,
          // the Dump limits arm and the restart arm expire in their own code, the profile SAVE arm keeps its V1 window). All of them are one-shot: an expired arm only means "arm again".
          if (ecco_r1::r1_arm_expired(rt.arm_watch[0], id(manual_config_write_enable).state, ms)) id(manual_config_write_enable).turn_off();
          if (ecco_r1::r1_arm_expired(rt.arm_watch[1], id(free_power_write_enable).state, ms)) id(free_power_write_enable).turn_off();
          if (ecco_r1::r1_arm_expired(rt.arm_watch[2], id(dump_write_enable).state, ms)) id(dump_write_enable).turn_off();
          if (ecco_r1::r1_arm_expired(rt.arm_watch[3], id(free_power_recovery_arm).state, ms)) id(free_power_recovery_arm).turn_off();
          if (ecco_r1::r1_arm_expired(rt.arm_watch[4], id(gentle_charge_recovery_arm).state, ms)) id(gentle_charge_recovery_arm).turn_off();
          if (ecco_r1::r1_arm_expired(rt.arm_watch[5], id(dump_recovery_arm).state, ms)) id(dump_recovery_arm).turn_off();
      - if:
          condition:
            and:
              - lambda: 'return ecco_r1::r1_rt().booted;'
              - not:
                  script.is_running: r1_pump
          then:
            - script.execute: r1_pump
      # D4c: END AND KEEP GRID STOPPED (FW-007): once F4 has VERIFIED every Grid bit off, the Gentle lease ends (the restore of register 230 is the neutral, gated step; nothing is
      # re-ticked). A Free Power or Dump lease is ended in place by the recovery manager's R2 of the SAME episode (the pump, reason OWNER_END_KEEP): its obligation is retired, nothing is raised.
      - if:
          condition:
            lambda: 'return ecco_r1::r1_end_keep_due(ecco_r1::r1_rt(), ecco_r1::r1_facts()) && id(gentle_snapshot_valid);'
          then:
            - script.execute:
                id: gentle_charge_request_end
                cause: 70
      # an orphaned stop record (no lease any more) is handed to the recovery manager, never re-ticked
      - if:
          condition:
            lambda: 'return id(gentle_stop_rec_state) != ecco_gentle::STR_NONE && !id(gentle_snapshot_valid) && !id(gentle_operation_in_progress);'
          then:
            - script.execute: r1_stop_handover
      # D4h: the REBOOT POLICY (contract 4.5): ESPHome's api and wifi reboot timers are off (reboot_timeout: 0); the device reboots only after 900 s without an API client, only when nothing is owed
      # (no lease, obligation, owed stop, recovery record or latch, no F4, no operation in flight, a clear safety census) and only when that still holds after a 5 s re-check. The reboot is the
      # existing internal restart primitive: the boot path re-opens everything from the durable markers. Any open obligation keeps the device running.
      - if:
          condition:
            lambda: |-
              ecco_r1::R1Facts &rf = ecco_r1::r1_facts();
              rf.now_ms = millis();
              return ecco_r1::r1_rt().booted && ecco_r1::r1_reboot_due(ecco_r1::r1_rt(), rf, id(api_client_connected_sensor).state, id(ecco_unsafe_reason).empty() && !id(ecco_unsafe_busy));
          then:
            - lambda: 'ESP_LOGW("ecco_r1", "reboot policy: no API client for 900 s and nothing is owed - restarting; the boot path re-opens everything from the durable markers");'
            - button.press: ecco_restart_internal
""")),
    Edit(12, 'script r1_stop_handover (new, before gentle_charge_request_end)',
         _blk(r"""
  - id: gentle_charge_request_end
    mode: single
"""),
         _blk(r"""
  # ===========================================================================================================================
  # R1 (L1, D02, D03, D09, D10, D22): HAND-OVER of a stopped grid source. The lease engine NEVER re-ticks a source it stopped (a re-tick raises the grid charge, and it was the unsafe
  # step of END, Force, Accept and the orphan restore). The owed stop passes to the recovery manager: ecco_r1::r1_stop_handover opens its record (the same F4 run as END AND KEEP GRID
  # STOPPED: a no-op on a source that is already off), and once that record is durable THIS script clears the lease engine's own stop record. NOTHING is written to the inverter here
  # (no Modbus operation at all); the profile's Grid slots are re-ticked later by the gated restore (the owner's Restore fallback profile). Synchronous: a Force Restore Original or
  # Accept Current State that called it carries on in the same run once the record is released.
  # ===========================================================================================================================
  - id: r1_stop_handover
    mode: single
    then:
      - lambda: |-
          id(gentle_recover_after_stop) = 0;
          if (id(gentle_stop_rec_state) == ecco_gentle::STR_NONE) return;
          if (id(gentle_operation_in_progress)) return;  // another Gentle operation holds the record: asked again by the watchdog
          ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          f.now_ms = millis();
          uint8_t h = ecco_r1::r1_stop_handover(rt, f, true);
          if (h != ecco_r1::HO_READY) {
            id(gentle_charge_status).publish_state("END DEFERRED - the grid source Gentle Charge stopped is handed to the recovery manager first (it is never re-ticked); waiting for its durable record");
            return;
          }
          uint8_t seq = (uint8_t) (id(gentle_stop_seq) + 1);
          ecco_gentle::GentleStopData none = ecco_gentle::make_stop_record(ecco_gentle::STR_NONE, 0, seq);
          if (ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_STOP_DATA_TAG), none)) {
            id(gentle_stop_rec_state) = ecco_gentle::STR_NONE;
            id(gentle_stop_seq) = seq;
            id(gentle_stop_state) = ecco_gentle::SS_NONE;
            id(gentle_stop_ok_ticks) = 0;
            id(gentle_stop_breach_ticks) = 0;
            id(gentle_stop_write_ms) = millis();
            id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_SOURCE_RESTORED, std::string("the stopped grid source was handed to the recovery manager; nothing was re-ticked"));
            ESP_LOGW("gentle_charge", "R1: the stopped grid source was handed to the recovery manager; the stop record is cleared and NOTHING was written to the inverter");
          } else {
            id(gentle_charge_status).publish_state("END DEFERRED - the stop record could not be cleared durably after the hand-over; asked again");
            ESP_LOGE("gentle_charge", "R1: the stop record clear could not be committed after the hand-over; it is asked again");
          }

  - id: gentle_charge_request_end
    mode: single
""")),
    Edit(13, 'tick action 5 (an orphaned stop record): hand-over instead of the re-tick',
         _blk(r"""
            lambda: 'return id(gentle_tick_action) == 5;'
          then:
            - script.execute:
                id: gentle_charge_stop_source
                op: 4
"""),
         _blk(r"""
            lambda: 'return id(gentle_tick_action) == 5;'
          then:
            # R1 (D22): an orphaned stop record is never re-ticked automatically; it passes to the recovery manager
            - script.execute: r1_stop_handover
""")),
    Edit(14, 'gentle_charge_restore: no re-tick (hand-over)',
         _blk(r"""
      # Phase 3a: a grid-charge source the dongle stopped is re-ticked FIRST (exact re-tick, reread); register 230 is restored only once no stop record is owed.
      - if:
          condition:
            lambda: 'return id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;'
          then:
            - script.execute:
                id: gentle_charge_stop_source
                op: 4
"""),
         _blk(r"""
      # R1 (L1, D02, D03): an END NEVER re-ticks a source the lease engine stopped (a re-tick raises the grid charge). The owed stop passes to the recovery manager (its record is
      # committed first; F4 is a no-op on a source that is already off), the lease engine clears its own stop record WITHOUT a write (r1_stop_handover), and register 230 is restored
      # once no stop record is owed, through the safe-release gate below.
      - if:
          condition:
            lambda: 'return id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;'
          then:
            - script.execute: r1_stop_handover
""")),
    Edit(15, 'gentle_charge_restore: the raise of register 230 passes the safe-release gate',
         _blk(r"""
                if (id(gentle_force_this_call) && route == ecco_gentle::RT_OPERATOR) route = ecco_gentle::RT_WRITE;
                id(gentle_restore_route) = route;
"""),
         _blk(r"""
                if (id(gentle_force_this_call) && route == ecco_gentle::RT_OPERATOR) route = ecco_gentle::RT_WRITE;
                // R1 (D01, D04, D08): the raise of register 230 back to the original passes the safe-release gate T_cur (ALL OR NOTHING: the restore verifies the exact original). A refusal
                // writes nothing, holds the lease and asks again every 15 s. Force Restore Original is gated too: it never re-ticks and never bypasses the gate.
                id(r1_gate_held) = false;
                if (route == ecco_gentle::RT_WRITE && id(gentle_orig_a) > id(gentle_live_a)) {
                  ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
                  r1f.now_ms = millis();
                  ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_raise_230(ecco_r1::r1_rt(), r1f, id(gentle_live_a), id(gentle_orig_a), true);
                  if (!lr.allowed) {
                    id(r1_gate_held) = true;
                    id(r1_gate_reason) = lr.reason;
                    route = ecco_gentle::RT_BACKOFF;
                  }
                }
                id(gentle_restore_route) = route;
""")),
    Edit(16, 'gentle_charge_restore: the raise is reported when verified',
         _blk(r"""
                bool success = route == ecco_gentle::RT_SKIP_WRITE || (route == ecco_gentle::RT_WRITE && rv == ecco_gentle::RV_OK && id(gentle_restore_wrote));
                if (success) {
"""),
         _blk(r"""
                bool success = route == ecco_gentle::RT_SKIP_WRITE || (route == ecco_gentle::RT_WRITE && rv == ecco_gentle::RV_OK && id(gentle_restore_wrote));
                if (success && route == ecco_gentle::RT_WRITE) {  // R1: the write is reported (the unexplained-change detector); a raise also starts the 10 minute post-raise watch
                  if (id(gentle_orig_a) > id(gentle_live_a)) ecco_r1::r1_legacy_raise_done(ecco_r1::r1_rt(), millis());
                  else ecco_r1::r1_note_write(ecco_r1::r1_rt(), millis());
                }
                if (success) {
""")),
    Edit(17, 'gentle_charge_restore: the lease is cleared (END AND KEEP exemption ends)',
         _blk(r"""
                  if (clear_ok) {
                    id(gentle_marker_state) = ecco_durable::MARKER_CLEAR;
                    id(gentle_snapshot_valid) = false;
                    id(gentle_active_persisted) = false;
                    id(gentle_restore_requested) = false;
                    id(gentle_holding) = false;
                    id(gentle_boot_open) = false;
                    id(gentle_verify_failed) = false;
                    id(gentle_end_epoch) = 0;
"""),
         _blk(r"""
                  if (clear_ok) {
                    ecco_r1::r1_lease_cleared(ecco_r1::r1_rt());  // R1: the END AND KEEP GRID STOPPED exemption ends with the lease
                    id(gentle_marker_state) = ecco_durable::MARKER_CLEAR;
                    id(gentle_snapshot_valid) = false;
                    id(gentle_active_persisted) = false;
                    id(gentle_restore_requested) = false;
                    id(gentle_holding) = false;
                    id(gentle_boot_open) = false;
                    id(gentle_verify_failed) = false;
                    id(gentle_end_epoch) = 0;
""")),
    Edit(18, 'gentle_charge_restore: a gate refusal is a HOLD, not a comms failure',
         _blk(r"""
                } else {
                  // comms failure: the restore is the safe direction, so it keeps retrying under the bounded backoff (15 s .. 300 s)
"""),
         _blk(r"""
                } else if (id(r1_gate_held)) {
                  // R1: the safe-release gate refused the raise: nothing was written; the lease is HELD (not a comms failure: no attempt is counted) and the restore is asked again every 15 s
                  char hm[200];
                  ecco_r1::r1_hold_text(id(r1_gate_reason), hm, sizeof(hm));
                  id(r1_gate_held) = false;
                  id(gentle_restore_next_attempt_ms) = millis() + 15000;
                  if (id(gentle_restore_next_attempt_ms) == 0) id(gentle_restore_next_attempt_ms) = 1;
                  id(gentle_charge_status).publish_state(std::string("END ") + hm + "; the lease is held and the restore is asked again every 15 s");
                  id(gentle_charge_note).execute((int) ecco_gentle::R_HOLD_IMPORT_TEST, std::string(hm));
                } else {
                  // comms failure: the restore is the safe direction, so it keeps retrying under the bounded backoff (15 s .. 300 s)
""")),
    Edit(19, 'gentle_charge_stop_source: a restore, an undo and a resume are never taken (no re-tick)',
         _blk(r"""
                      : op == (int) ecco_gentle::SA_RESTORE ? owed
                      : (op == (int) ecco_gentle::SA_UNDO || op == (int) ecco_gentle::SA_RESUME) ? (lease_live && owed)
"""),
         _blk(r"""
                      // R1 (L1, D02, D09, D10, D22): the lease engine NEVER re-ticks a source it stopped (a re-tick raises the grid charge): a restore, an undo and a resume are not taken (no
                      // read, no write, no bus use). The owed stop passes to the recovery manager (r1_stop_handover); the profile's Grid slots are re-ticked by the gated restore.
                      : (op == (int) ecco_gentle::SA_RESTORE || op == (int) ecco_gentle::SA_UNDO || op == (int) ecco_gentle::SA_RESUME) ? false
""")),
    Edit(20, 'gentle_charge_stop_source: the re-tick write is dead by construction',
         _blk(r"""
                  if (route == ecco_gentle::SB_RETICK && op != (int) ecco_gentle::SA_ADOPT) {  // an adoption only READS the word: a stop still in place is kept, never written
"""),
         _blk(r"""
                  if (false && route == ecco_gentle::SB_RETICK && op != (int) ecco_gentle::SA_ADOPT) {  // R1: DEAD BY CONSTRUCTION (want is false for every op that could re-tick); an adoption only READS the word
""")),
    Edit(21, 'gentle_charge_force_restore: no re-tick (hand-over)',
         _blk(r"""
                id(gentle_recover_after_stop) = id(gentle_recovery_metadata_corrupt) ? 3 : 1;
                id(gentle_charge_status).publish_state(id(gentle_recovery_metadata_corrupt)
                    ? "FORCE RESTORE - the stopped grid-charge source is re-ticked (exact, verified by reread); the lease record is unreadable, so register 230 is NOT restored: deliberate recovery is still required"
                    : "FORCE RESTORE - the stopped grid-charge source is re-ticked first (exact, verified by reread); the restore of register 230 follows");
                ESP_LOGW("gentle_charge", "Force Restore Original: releasing the stopped grid-charge source first");
            - script.execute:
                id: gentle_charge_stop_source
                op: 4
"""),
         _blk(r"""
                id(gentle_recover_after_stop) = id(gentle_recovery_metadata_corrupt) ? 3 : 1;
                id(gentle_charge_status).publish_state(id(gentle_recovery_metadata_corrupt)
                    ? "FORCE RESTORE - the stopped grid-charge source is handed to the recovery manager (never re-ticked); the lease record is unreadable, so register 230 is NOT restored: deliberate recovery is still required"
                    : "FORCE RESTORE - the stopped grid-charge source is handed to the recovery manager first (never re-ticked); the gated restore of register 230 follows");
                ESP_LOGW("gentle_charge", "Force Restore Original: handing the stopped grid-charge source to the recovery manager first (R1: never re-ticked)");
            - script.execute: r1_stop_handover
""")),
    Edit(22, 'gentle_charge_accept_current_state: no re-tick (hand-over)',
         _blk(r"""
                id(gentle_recover_after_stop) = id(gentle_recovery_metadata_corrupt) ? 3 : 2;
                id(gentle_charge_status).publish_state(id(gentle_recovery_metadata_corrupt)
                    ? "ACCEPT CURRENT STATE - the stopped grid-charge source is re-ticked (exact, verified by reread); the lease record is unreadable, so the obligation is NOT cleared: deliberate recovery is still required"
                    : "ACCEPT CURRENT STATE - the stopped grid-charge source is re-ticked first (exact, verified by reread); the obligation is cleared after it");
                ESP_LOGW("gentle_charge", "Accept Current State: releasing the stopped grid-charge source first");
            - script.execute:
                id: gentle_charge_stop_source
                op: 4
"""),
         _blk(r"""
                id(gentle_recover_after_stop) = id(gentle_recovery_metadata_corrupt) ? 3 : 2;
                id(gentle_charge_status).publish_state(id(gentle_recovery_metadata_corrupt)
                    ? "ACCEPT CURRENT STATE - the stopped grid-charge source is handed to the recovery manager (never re-ticked); the lease record is unreadable, so the obligation is NOT cleared: deliberate recovery is still required"
                    : "ACCEPT CURRENT STATE - the stopped grid-charge source is handed to the recovery manager first (never re-ticked); the obligation is cleared after it");
                ESP_LOGW("gentle_charge", "Accept Current State: handing the stopped grid-charge source to the recovery manager first (R1: never re-ticked)");
            - script.execute: r1_stop_handover
""")),
    Edit(23, 'gentle_charge_apply: a plan raise passes the gate (reset)',
         _blk(r"""
          id(gentle_foreign) = false;
          id(gentle_write_cancelled) = false;
          id(gentle_evidence_commit_failed) = false;
"""),
         _blk(r"""
          id(gentle_foreign) = false;
          id(gentle_write_cancelled) = false;
          id(r1_gate_held) = false;
          id(gentle_evidence_commit_failed) = false;
""")),
    Edit(24, 'gentle_charge_apply: a plan raise passes the safe-release gate (the last check before the write)',
         _blk(r"""
                      ecco_gentle::WriteOp w = ecco_gentle::write_op(id(gentle_p_a), id(gentle_orig_a));
                      if (!id(gentle_write_failed) && (!lease_live || !w.valid)) id(gentle_write_cancelled) = true;
                      return !id(gentle_write_failed) && !id(gentle_write_cancelled) && !id(gentle_skip_write);
"""),
         _blk(r"""
                      ecco_gentle::WriteOp w = ecco_gentle::write_op(id(gentle_p_a), id(gentle_orig_a));
                      if (!id(gentle_write_failed) && (!lease_live || !w.valid)) id(gentle_write_cancelled) = true;
                      // R1 (the one gate for every raise): a plan raise of register 230 passes the safe-release gate T_cur (all or nothing); a refusal cancels the write (held; the request is asked
                      // again with the next plan). A decrease is never gated.
                      if (!id(gentle_write_failed) && !id(gentle_write_cancelled) && !id(gentle_skip_write) && w.valid && w.value > id(gentle_live_a)) {
                        ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
                        r1f.now_ms = millis();
                        ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_raise_230(ecco_r1::r1_rt(), r1f, id(gentle_live_a), w.value, false);
                        if (!lr.allowed) {
                          id(gentle_write_cancelled) = true;
                          id(r1_gate_held) = true;
                          id(r1_gate_reason) = lr.reason;
                        }
                      }
                      return !id(gentle_write_failed) && !id(gentle_write_cancelled) && !id(gentle_skip_write);
""")),
    Edit(25, 'gentle_charge_apply: a gate hold is reported, not a lease ending',
         _blk(r"""
                            if (id(gentle_write_cancelled)) {
                              id(gentle_charge_note).execute((int) ecco_gentle::R_NOT_ACTIVE, std::string("write cancelled - the lease is ending; nothing written"));
"""),
         _blk(r"""
                            if (id(r1_gate_held)) {
                              char hm[200];
                              ecco_r1::r1_hold_text(id(r1_gate_reason), hm, sizeof(hm));
                              id(r1_gate_held) = false;
                              id(gentle_charge_note).execute((int) ecco_gentle::R_HOLD_IMPORT_TEST, std::string(hm) + "; register 230 unchanged, the request is asked again");
                              return;
                            }
                            if (id(gentle_write_cancelled)) {
                              id(gentle_charge_note).execute((int) ecco_gentle::R_NOT_ACTIVE, std::string("write cancelled - the lease is ending; nothing written"));
""")),
    Edit(26, 'gentle_charge_apply: a verified write is reported (the unexplained-change detector, the post-raise watch)',
         _blk(r"""
                            id(gentle_last_write_ms) = millis();
                            // the import reduction this write is expected to bring (for the settle of the NEXT protective decrease), and a verified protective write ends the retry count
"""),
         _blk(r"""
                            id(gentle_last_write_ms) = millis();
                            ecco_r1::r1_note_write(ecco_r1::r1_rt(), millis());  // R1: an ECCO write (the unexplained-change detector)
                            if (id(gentle_v_a) > before) ecco_r1::r1_note_raise(ecco_r1::r1_rt(), millis());  // R1: the 10 minute post-raise watch
                            // the import reduction this write is expected to bring (for the settle of the NEXT protective decrease), and a verified protective write ends the retry count
""")),
    Edit(27, 'gentle_charge_start: the firmware START inhibits (closes the Start-button bypass)',
         _blk(r"""
                uint8_t verdict = ecco_gentle::start_check(s);
                if (verdict != ecco_gentle::R_ACCEPT) {
"""),
         _blk(r"""
                uint8_t verdict = ecco_gentle::start_check(s);
                // R1 (FW-081, FW-096; closes the Start-button bypass): the firmware's own START inhibits refuse here whatever Home Assistant says - the recovery latch, another lease, Skip tonight,
                // Hold battery, Prepare for a power cut, no valid or matching saved profile, the heartbeat not stable, the CT not trusted, no import headroom
                if (verdict == ecco_gentle::R_ACCEPT) {
                  ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
                  r1f.now_ms = ms;
                  ecco_r1::StartOut r1o = ecco_r1::r1_start_check(ecco_r1::r1_rt(), r1f, s.other_lease_or_owed, ecco_r1::r1_start_safe_a(ecco_r1::r1_rt(), r1f));
                  if (r1o.reason != ecco_r1::kReasonNone) {
                    id(gentle_operation_in_progress) = false;
                    id(manual_write_in_progress) = false;
                    ecco_r1::r1_set_request_ack(ecco_r1::r1_rt(), r1f, id(gentle_plan_seq), "GENTLE_START", false, r1o.reason);  // FW-080: the refusal is acknowledged within 2 s
                    id(gentle_charge_status).publish_state(std::string(ecco_gentle::kStatusRejected) + ecco_r1::reason_name_r1(r1o.reason));
                    id(gentle_charge_note).execute((int) ecco_gentle::R_NOT_ACTIVE, std::string("START refused by a firmware inhibit (") + ecco_r1::reason_name_r1(r1o.reason) + "); nothing written");
                    ESP_LOGW("gentle_charge", "START refused by an R1 inhibit: %s", ecco_r1::reason_name_r1(r1o.reason));
                    return;
                  }
                }
                if (verdict != ecco_gentle::R_ACCEPT) {
""")),
    Edit(28, 'buttons: FW-006 renamed END (held while a source is stopped) and FW-007 END AND KEEP GRID STOPPED',
         _blk(r"""
  - platform: template
    name: "END GENTLE CHARGE - RESTORE NOW"
    id: end_gentle_charge_button
    icon: "mdi:backup-restore"
    on_press:
      - script.execute:
          id: gentle_charge_request_end
          cause: 70
"""),
         _blk(r"""
  # R1 (contract FW-006; was "END GENTLE CHARGE - RESTORE NOW"): an ORDERLY end of the lease, not an emergency stop. Register 230 goes back to the original only through the safe-release
  # gate, and it is HELD (with its reason) while a grid source Gentle Charge stopped is still stopped: END never re-ticks a source. END AND KEEP GRID STOPPED is the end for that case.
  - platform: template
    name: "END GENTLE LEASE - RESTORE WHEN SAFE"
    id: end_gentle_charge_button
    icon: "mdi:backup-restore"
    on_press:
      - if:
          condition:
            lambda: |-
              if (id(gentle_snapshot_valid) && id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) {
                id(gentle_charge_status).publish_state("END HELD - a grid source Gentle Charge stopped is still stopped (it deviates from the saved profile) and END never re-ticks it; use END AND KEEP GRID STOPPED, or restore the fallback profile");
                id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_OWED_LOCKED, std::string("END held: a stopped grid source is owed; nothing written"));
                return false;
              }
              return true;
          then:
            - script.execute:
                id: gentle_charge_request_end
                cause: 70

  # R1 (contract FW-007): F4 FIRST (the Grid bit of every ticked slot is cleared and verified; the recovery latch is set with the reason OWNER_END_KEEP), then the lease ends: the stopped
  # source is handed to the recovery manager (never re-ticked) and register 230 goes back to the original as a neutral, gated step. The interval completes it (r1_end_keep_due).
  - platform: template
    name: "END AND KEEP GRID STOPPED"
    id: end_and_keep_grid_stopped_button
    icon: "mdi:stop-circle-outline"
    on_press:
      - lambda: |-
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          f.now_ms = millis();
          ecco_r1::r1_end_keep_stopped(ecco_r1::r1_rt(), f);
""")),
    Edit(29, 'api gentle_charge_set_plan: the request acknowledgement (FW-080)',
         _blk(r"""
            if (reason != ecco_gentle::R_ACCEPT) {
              id(gentle_charge_note).execute((int) reason, std::string("plan refused; the previous plan stays in force and keeps ageing"));
              return;
            }
            id(gentle_plan_have) = true;
"""),
         _blk(r"""
            {
              // R1 (FW-080): every plan request is acknowledged (accepted or refused with the reason) within 2 s; the ack line is published by the 1 s tick
              ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
              r1f.now_ms = millis();
              ecco_r1::r1_set_request_ack(ecco_r1::r1_rt(), r1f, (uint32_t) (plan_seq < 0 ? 0 : plan_seq), "GENTLE_PLAN", reason == ecco_gentle::R_ACCEPT,
                                          reason == ecco_gentle::R_ACCEPT ? ecco_r1::kReasonNone : reason);
            }
            if (reason != ecco_gentle::R_ACCEPT) {
              id(gentle_charge_note).execute((int) reason, std::string("plan refused; the previous plan stays in force and keeps ageing"));
              return;
            }
            id(gentle_plan_have) = true;
""")),
    Edit(37, 'the Gentle tick: an unverified or running stop is announced ONCE, never undone (no re-tick)',
         _blk(r"""
              } else if (so.action == ecco_gentle::SA_UNDO) {
                id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_NOT_VERIFIED, si.state == ecco_gentle::SS_SUSPENDED
                    ? std::string("the battery charges above 300 W on 3 ticks although the stop is in force (another slot, a re-tick or a lost resume); the grid source is checked and written back")
                    : std::string("the stop could not be verified within 90 s (the charge is not measured off on both legs); the grid source is written back"));
              }
""")
         ,
         _blk(r"""
              } else if (so.action == ecco_gentle::SA_UNDO) {
                // R1: an undo is never taken (it would re-tick the source: the stop writer ignores it), so the finding is announced ONCE and not on every 15 s tick; the stop stays in
                // force and stays owed (the lease's end hands it to the recovery manager)
                if (id(gentle_last_reason) != (uint8_t) ecco_gentle::R_STOP_NOT_VERIFIED)
                  id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_NOT_VERIFIED, si.state == ecco_gentle::SS_SUSPENDED
                      ? std::string("the battery charges above 300 W on 3 ticks although the stop is in force (another slot or a change by the owner); nothing is written back: the stop stays owed to the recovery manager")
                      : std::string("the stop could not be verified within 90 s (the charge is not measured off on both legs); it is NOT undone (never a re-tick): the stop stays owed to the recovery manager"));
              }
""")),
    Edit(38, 'the Gentle tick: the locked-out stop note names the hand-over, not a re-tick',
         _blk(r"""
                id(gentle_charge_note).execute((int) sa, std::string("a stopped grid-charge source is still owed and the lease is locked out; Accept Current State or Force Restore Original re-ticks it"));
""")
         ,
         _blk(r"""
                id(gentle_charge_note).execute((int) sa, std::string("a stopped grid-charge source is still owed and the lease is locked out; Accept Current State or Force Restore Original hands it to the recovery manager (it is never re-ticked)"));
""")),
    Edit(39, 'the Gentle restore: the END DEFERRED status names the hand-over, not a re-tick',
         _blk(r"""
                  id(gentle_charge_status).publish_state("END DEFERRED - the grid-charge source Gentle Charge stopped is re-ticked first; the restore of register 230 follows");
""")
         ,
         _blk(r"""
                  id(gentle_charge_status).publish_state("END DEFERRED - the grid source Gentle Charge stopped is handed to the recovery manager first (it is never re-ticked); the restore of register 230 follows");
""")),
    Edit(40, 'Force Restore Original: the owed-stop refusal names the hand-over, not a re-tick',
         _blk(r"""
                else if (!id(gentle_snapshot_valid)) id(gentle_charge_status).publish_state("REJECTED - no Gentle Charge snapshot to restore");
                else if (id(gentle_operation_in_progress)) id(gentle_charge_status).publish_state("REJECTED - a Gentle Charge operation is in progress; wait for it to finish");
                else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) id(gentle_charge_status).publish_state("REJECTED - a stopped grid-charge source is still owed and could not be re-ticked: arm Gentle Charge Recovery Arm and try again");
""")
         ,
         _blk(r"""
                else if (!id(gentle_snapshot_valid)) id(gentle_charge_status).publish_state("REJECTED - no Gentle Charge snapshot to restore");
                else if (id(gentle_operation_in_progress)) id(gentle_charge_status).publish_state("REJECTED - a Gentle Charge operation is in progress; wait for it to finish");
                else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) id(gentle_charge_status).publish_state("REJECTED - a stopped grid-charge source is still owed (its hand-over to the recovery manager is not durable yet; it is never re-ticked): arm Gentle Charge Recovery Arm and try again");
""")),
    Edit(41, 'Accept Current State: the owed-stop refusal names the hand-over, not a re-tick',
         _blk(r"""
                else if (!id(gentle_snapshot_valid)) id(gentle_charge_status).publish_state("REJECTED - no Gentle Charge snapshot to clear");
                else if (id(gentle_operation_in_progress)) id(gentle_charge_status).publish_state("REJECTED - a Gentle Charge operation is in progress; wait for it to finish");
                else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) id(gentle_charge_status).publish_state("REJECTED - a stopped grid-charge source is still owed and could not be re-ticked: arm Gentle Charge Recovery Arm and try again");
""")
         ,
         _blk(r"""
                else if (!id(gentle_snapshot_valid)) id(gentle_charge_status).publish_state("REJECTED - no Gentle Charge snapshot to clear");
                else if (id(gentle_operation_in_progress)) id(gentle_charge_status).publish_state("REJECTED - a Gentle Charge operation is in progress; wait for it to finish");
                else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) id(gentle_charge_status).publish_state("REJECTED - a stopped grid-charge source is still owed (its hand-over to the recovery manager is not durable yet; it is never re-ticked): arm Gentle Charge Recovery Arm and try again");
""")),
    Edit(42, 'start_free_power_override: the firmware START inhibits (FW-081, OP-11)',
         _blk(r"""
  - id: start_free_power_override
    mode: single
    then:
      - if:
""")
         ,
         _blk(r"""
  - id: start_free_power_override
    mode: single
    then:
      - lambda: |-
          // R1 (FW-081, FW-096, OP-11; closes the Start-button bypass): the firmware's own START inhibits refuse a START whatever Home Assistant says - the recovery latch, Skip tonight, Hold
          // battery, Prepare for a power cut, no valid saved profile (this START does NOT need the live match: it snapshots and restores its own changes), the heartbeat not stable, the CT not
          // trusted, no import headroom. The legacy admission below ends with the refusal reason (a pure term), so the gate stays one pure && conjunction. An unarmed press is refused by
          // the legacy terms: nothing is counted for it.
          id(r1_start_refusal) = 0;
          if (id(free_power_write_enable).state) {
            ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
            r1f.now_ms = millis();
            ecco_r1::StartOut r1o = ecco_r1::r1_start_check(ecco_r1::r1_rt(), r1f, false, ecco_r1::r1_start_safe_a(ecco_r1::r1_rt(), r1f), false);
            if (r1o.reason != ecco_r1::kReasonNone) {
              id(r1_start_refusal) = r1o.reason;
              ecco_r1::r1_set_request_ack(ecco_r1::r1_rt(), r1f, 0, "FREE_POWER", false, r1o.reason);  // FW-080: the refusal is acknowledged within 2 s
            }
          }
      - if:
""")),
    Edit(43, 'start_free_power_override: the admission ends with the inhibit reason (a pure term)',
         _blk(r"""
                id(inverter_modbus)->tx_buffer_empty() &&
                !id(inverter_modbus)->tx_blocked();
          then:
            - lambda: |-
                id(free_power_write_enable).turn_off();
                id(free_power_operation_in_progress) = true;
""")
         ,
         _blk(r"""
                id(inverter_modbus)->tx_buffer_empty() &&
                !id(inverter_modbus)->tx_blocked() &&
                // R1: no firmware START inhibit (the reason was computed by the lambda above)
                id(r1_start_refusal) == 0;
          then:
            - lambda: |-
                id(free_power_write_enable).turn_off();
                id(free_power_operation_in_progress) = true;
""")),
    Edit(44, 'start_free_power_override: the refusal text names the inhibit',
         _blk(r"""
                else id(free_power_status).publish_state("REJECTED - Free Power safety precondition failed");
""")
         ,
         _blk(r"""
                else if (id(r1_start_refusal) != 0) id(free_power_status).publish_state(std::string("REJECTED - START refused by a firmware inhibit (") + ecco_r1::reason_name_r1(id(r1_start_refusal)) + "); nothing written");
                else id(free_power_status).publish_state("REJECTED - Free Power safety precondition failed");
""")),
    Edit(45, 'start_free_power_override: a verified activation is a raise (the 10 minute watch)',
         _blk(r"""
                                    if (ok) {
                                      id(free_power_active_persisted) = true;
                                      id(free_power_start_successes)++;
""")
         ,
         _blk(r"""
                                    if (ok) {
                                      id(free_power_active_persisted) = true;
                                      id(free_power_start_successes)++;
                                      // R1: the activation is a verified RAISE of the grid charge (all slots Grid, the overlay current and power): reported to the runtime - an ECCO write for the unexplained-change
                                      // detector and the start of the 10 minute post-raise import watch (a breach steps register 230 down; at the floor F4 and terminate-in-place end this lease)
                                      ecco_r1::r1_legacy_raise_done(ecco_r1::r1_rt(), millis());
""")),
    Edit(46, 'start_dump_to_grid_override: the firmware START inhibits (FW-081, OP-11), at the end of the first (zero-I/O) lambda',
         _blk(r"""
          id(dump_start_tou_conflict_slot) = conflict;
      - if:
""")
         ,
         _blk(r"""
          id(dump_start_tou_conflict_slot) = conflict;
          // R1 (FW-081, FW-096, OP-11; closes the Start-button bypass): the firmware's own START inhibits refuse a START whatever Home Assistant says - the recovery latch, Skip tonight, Hold
          // battery, Prepare for a power cut, no valid saved profile (this START does NOT need the live match: it snapshots and restores its own changes), the heartbeat not stable, the CT not
          // trusted, no import headroom. The legacy admission below ends with the refusal reason (a pure term), so the gate stays one pure && conjunction. An unarmed press is refused by
          // the legacy terms: nothing is counted for it.
          id(r1_start_refusal) = 0;
          if (id(dump_write_enable).state) {
            ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
            r1f.now_ms = millis();
            ecco_r1::StartOut r1o = ecco_r1::r1_start_check(ecco_r1::r1_rt(), r1f, false, ecco_r1::r1_start_safe_a(ecco_r1::r1_rt(), r1f), false);
            if (r1o.reason != ecco_r1::kReasonNone) {
              id(r1_start_refusal) = r1o.reason;
              ecco_r1::r1_set_request_ack(ecco_r1::r1_rt(), r1f, 0, "DUMP", false, r1o.reason);  // FW-080: the refusal is acknowledged within 2 s
            }
          }
      - if:
""")),
    Edit(47, 'start_dump_to_grid_override: the admission ends with the inhibit reason (a pure term)',
         _blk(r"""
                id(inverter_modbus)->tx_buffer_empty() &&
                !id(inverter_modbus)->tx_blocked();
          then:
            - lambda: |-
                id(dump_write_enable).turn_off();
""")
         ,
         _blk(r"""
                id(inverter_modbus)->tx_buffer_empty() &&
                !id(inverter_modbus)->tx_blocked() &&
                // R1: no firmware START inhibit (the reason was computed by the lambda above)
                id(r1_start_refusal) == 0;
          then:
            - lambda: |-
                id(dump_write_enable).turn_off();
""")),
    Edit(48, 'start_dump_to_grid_override: the refusal text names the inhibit',
         _blk(r"""
                else id(dump_status).publish_state("REJECTED - Dump to Grid safety precondition failed");
""")
         ,
         _blk(r"""
                else if (id(r1_start_refusal) != 0) id(dump_status).publish_state(std::string("REJECTED - START refused by a firmware inhibit (") + ecco_r1::reason_name_r1(id(r1_start_refusal)) + "); nothing written");
                else id(dump_status).publish_state("REJECTED - Dump to Grid safety precondition failed");
""")),
    Edit(49, 'restore_free_power_snapshot: the safe-release gate before the first write of the restore (D15)',
         _blk(r"""
                          if (next_ms != 0 && (int32_t)(now_ms - next_ms) < 0) {
                            id(free_power_restore_gate_ok) = false;
                          }
                        }
                      }
                  - if:
                      condition:
                        lambda: 'return id(free_power_restore_gate_ok);'
""")
         ,
         _blk(r"""
                          if (next_ms != 0 && (int32_t)(now_ms - next_ms) < 0) {
                            id(free_power_restore_gate_ok) = false;
                          }
                        }
                      }
                      // R1 (D4h, architecture 6.3 D15 "Free Power end with a Grid slot running"): the restore raises register 230 and may raise the slot powers back to the saved originals. The raises
                      // are asked of the safe-release gate BEFORE the first write (the restore is all or nothing: its classifier and its final verify know no partial state): a refusal HOLDS this attempt
                      // (the watchdog asks again every 15 s; never a comms failure, never a lockout). A restore that raises nothing (restrictive values only) is not gated, EXCEPT that while the recovery latch
                      // is set or F4 runs every restore is held: the recovery manager owns the restore from there (it would re-tick the sources F4 cleared). The raises count only while a charge could draw.
                      if (id(free_power_restore_gate_ok)) {
                        ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
                        r1f.now_ms = millis();
                        const uint16_t saved_p[6] = {id(free_power_snapshot_reg256), id(free_power_snapshot_reg257), id(free_power_snapshot_reg258),
                                                     id(free_power_snapshot_reg259), id(free_power_snapshot_reg260), id(free_power_snapshot_reg261)};
                        const uint16_t slot_t[6] = {id(manual_cfg_reg250_raw), id(manual_cfg_reg251_raw), id(manual_cfg_reg252_raw),
                                                    id(manual_cfg_reg253_raw), id(manual_cfg_reg254_raw), id(manual_cfg_reg255_raw)};
                        const uint16_t slot_f[6] = {id(free_power_snapshot_reg274), id(free_power_snapshot_reg275), id(free_power_snapshot_reg276),
                                                    id(free_power_snapshot_reg277), id(free_power_snapshot_reg278), id(free_power_snapshot_reg279)};
                        auto wall = id(ntp_time).now();
                        const bool running = ecco_r1::r1_grid_slot_running(wall.is_valid() && id(manual_config_raw_cache_valid), wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0, slot_t, slot_f);
                        ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_restore_gate(ecco_r1::r1_rt(), r1f, id(free_power_target_reg230), id(free_power_snapshot_reg230), id(free_power_target_tou_power), saved_p, true, running);
                        if (!lr.allowed) {
                          id(free_power_restore_gate_ok) = false;
                          char hm[200];
                          ecco_r1::r1_hold_text(lr.reason, hm, sizeof(hm));
                          id(free_power_status).publish_state(std::string("END ") + hm + "; the lease is held and the restore is asked again every 15 s");
                          ESP_LOGW("free_power", "Restore held by the safe-release gate (reason %u): nothing written, asked again at the next attempt", (unsigned) lr.reason);
                        }
                      }
                  - if:
                      condition:
                        lambda: 'return id(free_power_restore_gate_ok);'
""")),
    Edit(50, 'free_power_recovery_force_restore: the Force Restore passes the safe-release gate (D08)',
         _blk(r"""
              if (id(free_power_recovery_force_confirmation) != expected_confirmation) {
                refusal = "refused: confirmation phrase mismatch";
              } else {
                id(free_power_recovery_force_gate_ok) = true;
              }
""")
         ,
         _blk(r"""
              if (id(free_power_recovery_force_confirmation) != expected_confirmation) {
                refusal = "refused: confirmation phrase mismatch";
              } else {
                // R1 (D4h, architecture 6.3 D08): a Force Restore raises register 230 and the slot powers back to the saved originals, so it passes the safe-release gate like every restore: a
                // refusal spends the arm and says so; the owner presses Review and Force again when there is headroom.
                ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
                r1f.now_ms = millis();
                const uint16_t saved_p[6] = {id(free_power_snapshot_reg256), id(free_power_snapshot_reg257), id(free_power_snapshot_reg258),
                                             id(free_power_snapshot_reg259), id(free_power_snapshot_reg260), id(free_power_snapshot_reg261)};
                const uint16_t slot_t[6] = {id(manual_cfg_reg250_raw), id(manual_cfg_reg251_raw), id(manual_cfg_reg252_raw),
                                            id(manual_cfg_reg253_raw), id(manual_cfg_reg254_raw), id(manual_cfg_reg255_raw)};
                const uint16_t slot_f[6] = {id(free_power_snapshot_reg274), id(free_power_snapshot_reg275), id(free_power_snapshot_reg276),
                                            id(free_power_snapshot_reg277), id(free_power_snapshot_reg278), id(free_power_snapshot_reg279)};
                auto wall = id(ntp_time).now();
                const bool running = ecco_r1::r1_grid_slot_running(wall.is_valid() && id(manual_config_raw_cache_valid), wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0, slot_t, slot_f);
                ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_restore_gate(ecco_r1::r1_rt(), r1f, id(free_power_target_reg230), id(free_power_snapshot_reg230), id(free_power_target_tou_power), saved_p, true, running);
                if (!lr.allowed) {
                  char hm[200];
                  ecco_r1::r1_hold_text(lr.reason, hm, sizeof(hm));
                  refusal = std::string("refused: ") + hm;
                } else {
                  id(free_power_recovery_force_gate_ok) = true;
                }
              }
""")),
    Edit(51, 'restore_dump_to_grid_snapshot: the safe-release gate for the slot power raise (D17), computed in the first lambda',
         _blk(r"""
      - lambda: |-
          id(dump_force_restore_this_call) = id(dump_force_restore_bypass);
          id(dump_force_restore_bypass) = false;
      - if:
""")
         ,
         _blk(r"""
      - lambda: |-
          id(dump_force_restore_this_call) = id(dump_force_restore_bypass);
          id(dump_force_restore_bypass) = false;
          // R1 (D4h, architecture 6.3 D17 "Dump end raising slot powers"): the restore writes the saved slot powers back; a raise is asked of the safe-release gate BEFORE the first write, only
          // while a charge slot runs (a Dump lease never starts inside one, so this is the late-restore case). A refusal HOLDS the attempt (the admission below ends with a pure term; the restore
          // is asked again by its callers; never a comms failure, never a lockout). The lease overlay is taken at its lowest possible value (the controller floor): the worst case. While the recovery latch
          // is set or F4 runs the restore is held whatever it raises (the recovery manager owns it; its terminate-in-place retires the lease).
          id(r1_dump_hold) = 0;
          if (id(dump_snapshot_valid) && id(dump_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED && !id(dump_recovery_metadata_corrupt)) {
            ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
            r1f.now_ms = millis();
            const uint16_t saved_p[6] = {id(dump_snapshot_reg256), id(dump_snapshot_reg257), id(dump_snapshot_reg258), id(dump_snapshot_reg259), id(dump_snapshot_reg260), id(dump_snapshot_reg261)};
            const uint16_t slot_t[6] = {id(manual_cfg_reg250_raw), id(manual_cfg_reg251_raw), id(manual_cfg_reg252_raw), id(manual_cfg_reg253_raw), id(manual_cfg_reg254_raw), id(manual_cfg_reg255_raw)};
            const uint16_t slot_f[6] = {id(manual_cfg_reg274_raw), id(manual_cfg_reg275_raw), id(manual_cfg_reg276_raw), id(manual_cfg_reg277_raw), id(manual_cfg_reg278_raw), id(manual_cfg_reg279_raw)};
            auto wall = id(ntp_time).now();
            const bool running = ecco_r1::r1_grid_slot_running(wall.is_valid() && id(manual_config_raw_cache_valid), wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0, slot_t, slot_f);
            ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_restore_gate(ecco_r1::r1_rt(), r1f, ecco_r1::kMaxCurrentA, ecco_r1::kMaxCurrentA, (uint16_t) ${ecco_dump_controller_min_ceiling_w}, saved_p, running, running);
            if (!lr.allowed) {
              id(r1_dump_hold) = lr.reason;
              char hm[200];
              ecco_r1::r1_hold_text(lr.reason, hm, sizeof(hm));
              id(dump_status).publish_state(std::string("RESTORE ") + hm + "; the lease is held and the restore is asked again");
              ESP_LOGW("dump_to_grid", "Restore held by the safe-release gate (reason %u): nothing written, asked again", (unsigned) lr.reason);
            }
          }
      - if:
""")),
    Edit(52, 'restore_dump_to_grid_snapshot: the admission ends with the gate hold (a pure term)',
         _blk(r"""
                id(inverter_modbus)->tx_buffer_empty() &&
                !id(inverter_modbus)->tx_blocked();
          then:
            - lambda: |-
                id(dump_operation_in_progress) = true;
                id(manual_write_in_progress) = true;
                id(dump_write_failed) = false;
                id(dump_restore_mismatch_this_attempt) = false;
""")
         ,
         _blk(r"""
                id(inverter_modbus)->tx_buffer_empty() &&
                !id(inverter_modbus)->tx_blocked() &&
                // R1: the safe-release gate did not hold this restore (the reason was computed by the lambda above)
                id(r1_dump_hold) == 0;
          then:
            - lambda: |-
                id(dump_operation_in_progress) = true;
                id(manual_write_in_progress) = true;
                id(dump_write_failed) = false;
                id(dump_restore_mismatch_this_attempt) = false;
""")),
    Edit(53, "api: ESPHome's reboot timer is off (the R1 reboot policy decides)",
         _blk(r"""
api:
  encryption:
    key: !secret ecco_api_key
""")
         ,
         _blk(r"""
api:
  # R1 reboot policy (contract 4.5): ESPHome's own 15 minute reboot timer is OFF; the quiescent reboot supervisor of the 1 s R1 tick decides (ecco_r1::r1_reboot_due)
  reboot_timeout: 0s
  encryption:
    key: !secret ecco_api_key
""")),
    Edit(54, "wifi: ESPHome's reboot timer is off (the R1 reboot policy decides)",
         _blk(r"""
wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password
""")
         ,
         _blk(r"""
wifi:
  # R1 reboot policy (contract 4.5): ESPHome's own 15 minute reboot timer is OFF (see the api: block)
  reboot_timeout: 0s
  ssid: !secret wifi_ssid
  password: !secret wifi_password
""")),
    Edit(55, 'ha_supervision_heartbeat: the comment about the reboot timer is current',
         _blk(r"""
    # Known interaction, deliberately NOT changed here: this api: block still
    # relies on ESPHome's default reboot_timeout (15 min with no API client).
    # Changing it belongs to the later automatic-pre-emption / reboot-policy
    # PR (PR C) - see the architecture document, section 8.3.
""")
         ,
         _blk(r"""
    # Reboot policy (R1, contract 4.5): this api: block no longer relies on
    # ESPHome's reboot_timeout (it is 0). The 1 s R1 tick reboots only after
    # 900 s without an API client and only when nothing is owed
    # (ecco_r1::r1_reboot_due).
""")),
    Edit(57, 'N9: the Dump START slot-conflict window ends 5 minutes later (the inverter clock runs fast)',
         _blk(r"""
              for (int k = 0; k <= dur && conflict == 0; k++) {
                int t = (m0 + k) % 1440;
""")
         ,
         _blk(r"""
              // N9 (R1, architecture 6.2 L13 "daytime fast clock"): the inverter's clock may run ahead of this one, so the window is widened by 5 minutes (300 s) at its END: a lease that
              // would run into a charge slot within 5 minutes of its end is refused too (the refusal text is the same overlap text; the reason R_DUMP_START_CLOCK_MARGIN is not published)
              for (int k = 0; k <= dur + 5 && conflict == 0; k++) {
                int t = (m0 + k) % 1440;
""")),
    Edit(60, 'N8: the manual Sync Inverter Clock button is refused during a lease, an obligation or the latch',
         _blk(r"""
              return
                !id(correction_in_progress) &&
                !id(manual_write_in_progress) &&
                id(ntp_synced) &&
                id(ntp_time).now().is_valid();
          then:
            - lambda: |-
                id(cooldown_until_ms) = 0;
                id(correction_in_progress) = true;
                id(correction_is_manual) = true;
                id(correction_attempt) = 1;
                id(rtc_txn_since_ms) = millis();
                id(last_correction_result).publish_state("Manual correction started");
            - script.execute:
                id: write_inverter_rtc
          else:
            - logger.log:
                level: WARN
                format: "Manual RTC sync unavailable - correction already active or NTP not ready"
""")
         ,
         _blk(r"""
              return
                !id(correction_in_progress) &&
                !id(manual_write_in_progress) &&
                id(ntp_synced) &&
                id(ntp_time).now().is_valid() &&
                // R1 (N8, R_SYNC_REFUSED_LEASE): a clock change moves every TOU slot window, so the manual sync is refused during any lease, any open obligation (an owed planned stop or a
                // recovery record too) and while the recovery latch is set
                !ecco_r1::r1_sync_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts());
          then:
            - lambda: |-
                id(cooldown_until_ms) = 0;
                id(correction_in_progress) = true;
                id(correction_is_manual) = true;
                id(correction_attempt) = 1;
                id(rtc_txn_since_ms) = millis();
                id(last_correction_result).publish_state("Manual correction started");
            - script.execute:
                id: write_inverter_rtc
          else:
            - lambda: |-
                if (ecco_r1::r1_sync_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(last_correction_result).publish_state("Manual sync REFUSED - a lease, an open obligation or the recovery latch is active (a clock change moves every slot window); try again when ECCO is idle");
            - logger.log:
                level: WARN
                format: "Manual RTC sync unavailable - correction already active, NTP not ready or a lease, obligation or latch is open"
""")),
)


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    k = text.count(find)
    if k != 1:
        raise AssertionError(f"r1fw1 scope: {what} must be {state} exactly once, found {k}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def _add(text: str, edits, label: str) -> str:
    out = text
    for e in edits:
        if e.after in out:
            raise AssertionError(f"r1fw1 scope: {label} edit {e.n} already present")
        out = _swap(out, e.before, e.after, f"{label} edit {e.n} anchor", "found")
    return out


def _pre(text: str, edits, label: str) -> str:
    out = text
    for e in reversed(edits):
        out = _swap(out, e.after, e.before, f"{label} edit {e.n}", "present")
    for e in edits:
        k = out.count(e.before)
        if k != 1:
            raise AssertionError(f"r1fw1 scope: the {label} edit {e.n} anchor must be unique once the edit is removed, found {k}x")
    return out


def add_r1fw1_firmware(text: str) -> str:
    """Applies r1fw1 to a firmware text that has none of it (generates the change; the suite's round trip)."""
    return _add(text, EDITS, "firmware")


def pre_r1fw1_firmware(text: str) -> str:
    """The firmware text with exactly r1fw1's edits undone (the exact-match reverter of chain entry r1fw1): reproduces the firmware as it stood before byte for byte
    (BASE_FW_SHA). Every edit must occur exactly once, in place, else AssertionError."""
    return _pre(text, EDITS, "firmware")


pre_r1fw1_firmware.edits = tuple((e.before, e.after) for e in EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# The capability registry (registry/inverter_capabilities.yaml, chain-pinned): the renamed END button entity of the Gentle record (contract FW-006: the old entity key
# button.<dev>_end_gentle_charge_restore_now becomes unavailable and is removed from the Home Assistant registry in the install package; the new key is
# button.<dev>_end_gentle_lease_restore_when_safe). ONE exact (before, after) pair; nothing else in the registry changes.
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
CAPABILITIES_REL = "registry/inverter_capabilities.yaml"
BASE_CAPS_SHA = "dd628d016561272a1187965d9cf6decfe03317958bca87f355032b04b9d70d58"
NEW_CAPS_SHA = "19e9614ad0e3f908bb05abd962649cb5e13a97a65c5f9af7bad0491f47e6f829"

CAPS_EDITS = (
    Edit(1, 'registry: the Gentle record lists the renamed END button entity (FW-006)',
         _blk(r"""
  - button.ecco_clock_dongle_end_gentle_charge_restore_now
"""),
         _blk(r"""
  - button.ecco_clock_dongle_end_gentle_lease_restore_when_safe
""")),
)


def add_r1fw1_capabilities(text: str) -> str:
    """Applies the r1fw1 registry edit to a registry text that has none of it."""
    return _add(text, CAPS_EDITS, "capabilities")


def pre_r1fw1_capabilities(text: str) -> str:
    """The registry text with exactly r1fw1's edit undone (the exact-match reverter): reproduces the registry as it stood before byte for byte (BASE_CAPS_SHA)."""
    return _pre(text, CAPS_EDITS, "capabilities")


pre_r1fw1_capabilities.edits = tuple((e.before, e.after) for e in CAPS_EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# A FROZEN file r1fw1 edits (PEX frozen edit): registry/tests/test_failback_shadow_evaluator.py. Its Z4b pin ("every fbc_raw_* occurrence is a declaration, a poll assignment, a B10 read or
# an FB-C tick read, exact count") now also allows the ONE new consumer the Profile V2 sidecar (D4j) adds: the R1 runtime's 1 s tick reads four of the six poll-cache words (230, 243,
# 248 and the filled flag) for the FW-044 live compare (START inhibits and the readiness text). Four READS, no assignment, and still no write basis: the allowlist names the consumer and
# its words exactly, the count rises from 25 to 29, and every negative control of the suite still fires. Nothing else in the suite changes.
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
FBS_EVALUATOR_REL = "registry/tests/test_failback_shadow_evaluator.py"
FBS_EVALUATOR_BASE_SHA = "7c4665b15fb8d1681aa56795732aaef4f7af5711e1a4bc93a57d444398023a43"
FBS_EVALUATOR_NEW_SHA = "347cdecbf08cfa822d067771ca6d216c5772b00ab1080ccb04b2a8f4354793b3"

FBS_EDITS = (
    Edit(1, 'Z4b allowlist: the R1 runtime tick reads four poll-cache words (the constant and the total, FW-044)',
         _blk(r"""
RAW_TOTAL = 6 + 7 + 6 + 6  # declarations + poll (6 assignments + the filled RHS) + B10 reads + FB-C reads (= FB-B3's 19 + 6)
"""),
         _blk(r"""
RAW_R1_WORDS = ("fbc_raw_230", "fbc_raw_243", "fbc_raw_248", "fbc_raw_filled")  # R1 (WP1 round 5, D4j): the 1 s interval of the R1 runtime reads these four for the FW-044 live compare
RAW_TOTAL = 6 + 7 + 6 + 6 + 4  # declarations + poll (6 assignments + the filled RHS) + B10 reads + FB-C reads (= FB-B3's 19 + 6) + the R1 live compare (4 reads, no assignment)
""")),
    Edit(2, 'Z4b allowlist: the R1 runtime tick is a declared reader of exactly those four words',
         _blk(r"""
            bad.append(f"{label} references {sorted(set(toks))}: an undeclared fbc_raw_* consumer")
    if total != RAW_TOTAL:
"""),
         _blk(r"""
            if section == "interval" and isinstance(item, dict) and "r1_profile_v2_sync" in yaml.dump(item.get("then")):
                # D4j (FW-044): the R1 runtime tick compares the poll cache with the saved profile for the START inhibits and the readiness text: four READS, no assignment, no write basis
                if sorted(toks) != sorted(RAW_R1_WORDS) or _raw_assigns(item):
                    bad.append(f"{label} (the R1 runtime tick): want exactly one read of each of {RAW_R1_WORDS} and no assignment, got {sorted(toks)}")
                continue
            bad.append(f"{label} references {sorted(set(toks))}: an undeclared fbc_raw_* consumer")
    if total != RAW_TOTAL:
""")),
    Edit(3, 'Z4b allowlist: the message names the R1 live compare',
         _blk(r"""
                   "(6 declarations + 7 poll + 6 B10 Live Match + 6 FB-C tick)")
"""),
         _blk(r"""
                   "(6 declarations + 7 poll + 6 B10 Live Match + 6 FB-C tick + 4 R1 live compare)")
""")),
)


def pre_r1fw1_fbs_evaluator(text: str) -> str:
    """The Z4b suite text with exactly r1fw1's edits undone (the exact-match reverter of the frozen edit)."""
    return _pre(text, FBS_EDITS, "failback shadow evaluator suite")


pre_r1fw1_fbs_evaluator.edits = tuple((e.before, e.after) for e in FBS_EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs
FROZEN_REVERTERS = {FBS_EVALUATOR_REL: pre_r1fw1_fbs_evaluator}


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# A second FROZEN file r1fw1 edits (PEX frozen edit): registry/tests/test_supervision_heartbeat_observe_only.py. Its two checks "api / wifi still have NO reboot_timeout (ESPHome default 15 min
# unchanged)" pinned PR A's observe-only promise; the R1 reboot policy (contract 4.5) switches both ESPHome timers off on purpose (reboot_timeout: 0s) and moves the unattended reboot to the
# quiescent supervisor of the R1 tick, so the same two checks now pin the deliberate value. Nothing else in the suite changes.
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
SUP_OBSERVE_REL = "registry/tests/test_supervision_heartbeat_observe_only.py"
SUP_OBSERVE_BASE_SHA = "3285b80f41c10b22c121e96f343ab41560d951648ba1a18ca0d6b1839c6b8c7b"
SUP_OBSERVE_NEW_SHA = "376a7f27f49923c5e945c9d2f9553d983e351d7c7c3a43207c0fe2fce3f51db9"

SUP_OBSERVE_EDITS = (
    Edit(1, 'the api and wifi reboot timers are pinned OFF (R1 reboot policy), not absent',
         _blk(r"""
    check("api: still has NO reboot_timeout (ESPHome default 15 min unchanged)", "reboot_timeout" not in FW["api"])
    check("wifi: still has NO reboot_timeout (ESPHome default 15 min unchanged)", "reboot_timeout" not in FW["wifi"])
"""),
         _blk(r"""
    # R1 (WP1 round 5, D4h; contract 4.5, architecture A4 O4-O8): the firmware NEVER relies on ESPHome's 15 minute reboot timers any more - both are switched off (reboot_timeout: 0s) and the
    # quiescent reboot supervisor of the R1 1 s tick (ecco_r1::r1_reboot_due: 900 s without an API client, nothing owed, a 5 s re-check) is the only unattended reboot. Pinned in
    # test_r1_firmware_wiring.py [12]. Before R1 these two checks pinned the ABSENCE of the key (PR A changed no reboot behaviour); they now pin the deliberate value.
    check("api: reboot_timeout is 0s (R1 reboot policy: ESPHome's 15 min timer is off)", str(FW["api"].get("reboot_timeout")) in ("0s", "0"))
    check("wifi: reboot_timeout is 0s (R1 reboot policy: ESPHome's 15 min timer is off)", str(FW["wifi"].get("reboot_timeout")) in ("0s", "0"))
""")),
)


def pre_r1fw1_sup_observe(text: str) -> str:
    """The supervision observe-only suite text with exactly r1fw1's edit undone (the exact-match reverter of the frozen edit)."""
    return _pre(text, SUP_OBSERVE_EDITS, "supervision observe-only suite")


pre_r1fw1_sup_observe.edits = tuple((e.before, e.after) for e in SUP_OBSERVE_EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs
FROZEN_REVERTERS = {**FROZEN_REVERTERS, SUP_OBSERVE_REL: pre_r1fw1_sup_observe}


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# A FROZEN file r1fw1 edits (PEX frozen edit): registry/tests/test_fallback_ha_contract.py. Its FB-B entity selections match the display prefix 'ECCO Fallback Profile'; the R1 contract (FW-040..FW-043) adds four entities with that prefix (valid, normal current, targets, version) that are not FB-B entities, so the selections skip them by their firmware ids. Nothing else in the suite changes.
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
FHC_REL = "registry/tests/test_fallback_ha_contract.py"
FHC_BASE_SHA = "eeaaea9f72f8f3dc64f1ca24eccfe81cc6854d4ef1f1bf3c23bd6e5f5ed0dee8"
FHC_NEW_SHA = "d1e3b0208c6fae6116b6ad8f7df49b867ba8990045af0847347067d12a0f920e"

FHC_EDITS = (
    Edit(1, 'FB-B entity set: the R1 profile summary entities are named and skipped',
         _blk(r"""
FB_IDS = {f"{dom}.{DEV}_{slug(name)}": (letter, name) for letter, name, dom, _fid in FB_ENTITIES}
"""),
         _blk(r"""
FB_IDS = {f"{dom}.{DEV}_{slug(name)}": (letter, name) for letter, name, dom, _fid in FB_ENTITIES}
# r1fw1 (ECCO R1, contract FW-040..FW-043): four R1 firmware entities carry the "ECCO Fallback Profile" display prefix but are NOT FB-B entities (the Profile V2 summary: valid, normal current, targets,
# version); they belong to the R1 contract and are pinned by test_r1_firmware_wiring.py. The FB-B selections below skip them by their firmware ids.
R1_PROFILE_IDS = frozenset({"ecco_fallback_profile_valid", "ecco_fallback_profile_normal_current", "ecco_fallback_profile_targets", "ecco_fallback_profile_version"})
""")),
    Edit(2, 'FB-B text sensor / button / switch selection skips the R1 entities',
         _blk(r"""
        if isinstance(e, dict) and str(e.get("name", "")).startswith("ECCO Fallback Profile"):
            found.append((e["name"], dom, e.get("id"), e.get("platform")))
"""),
         _blk(r"""
        if isinstance(e, dict) and str(e.get("name", "")).startswith("ECCO Fallback Profile") and e.get("id") not in R1_PROFILE_IDS:
            found.append((e["name"], dom, e.get("id"), e.get("platform")))
""")),
    Edit(3, 'FB-B other-section selection skips the R1 entities',
         _blk(r"""
    names = [e.get("name") for e in (fw.get(section) or []) if isinstance(e, dict) and str(e.get("name", "")).startswith("ECCO Fallback Profile")]
"""),
         _blk(r"""
    names = [e.get("name") for e in (fw.get(section) or []) if isinstance(e, dict) and str(e.get("name", "")).startswith("ECCO Fallback Profile") and e.get("id") not in R1_PROFILE_IDS]
""")),
)


def pre_r1fw1_fhc(text: str) -> str:
    """registry/tests/test_fallback_ha_contract.py with exactly r1fw1's edits undone (the exact-match reverter of the frozen edit)."""
    return _pre(text, FHC_EDITS, "registry/tests/test_fallback_ha_contract.py")


pre_r1fw1_fhc.edits = tuple((e.before, e.after) for e in FHC_EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs
FROZEN_REVERTERS = {**FROZEN_REVERTERS, FHC_REL: pre_r1fw1_fhc}


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# A FROZEN file r1fw1 edits (PEX frozen edit): registry/tests/test_fallback_recovery_dashboard.py. Its 'firmware FB-B names are exactly the contract names' check lists the named firmware-only extras; the R1 contract adds four with the 'ECCO Fallback Profile' prefix (the Profile V2 summary), named here. Nothing else changes.
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
FRD_REL = "registry/tests/test_fallback_recovery_dashboard.py"
FRD_BASE_SHA = "067415f4e8d54ba17a21285c705418616d3566d5d5c48b519427e9f557e69252"
FRD_NEW_SHA = "08bbc6322327290cb8414c9d97ba08456d4e7bb19fece24d4b375da3064561ea"

FRD_EDITS = (
    Edit(1, 'FB-B names: the four R1 profile summary entities are named firmware-only extras',
         _blk(r"""
    fb_names -= {"ECCO Fallback Profile Live Match"}
"""),
         _blk(r"""
    fb_names -= {"ECCO Fallback Profile Live Match"}
    # r1fw1 (ECCO R1, contract FW-040..FW-043): four more firmware-only entities carry this display prefix (the Profile V2 summary); they are not FB-B entities and not consumed by the card
    fb_names -= {"ECCO Fallback Profile Valid", "ECCO Fallback Profile Normal Current", "ECCO Fallback Profile Targets", "ECCO Fallback Profile Version"}
""")),
    Edit(2, 'FB-B mutants: the real-text target_id mutant names the fallback action (the R1 action recovery_execute has the same variables)',
         _blk(r"""
        ("the real action's target_id variable renamed", "        target_id: string\n", "        id: string\n"),
"""),
         _blk(r"""
        ("the real action's target_id variable renamed", "    - action: fallback_profile_execute\n      variables:\n        action: string\n        target_id: string\n", "    - action: fallback_profile_execute\n      variables:\n        action: string\n        id: string\n"),   # r1fw1: the R1 action recovery_execute has the same three variables, so the anchor names the action
""")),
)


def pre_r1fw1_frd(text: str) -> str:
    """registry/tests/test_fallback_recovery_dashboard.py with exactly r1fw1's edits undone (the exact-match reverter of the frozen edit)."""
    return _pre(text, FRD_EDITS, "registry/tests/test_fallback_recovery_dashboard.py")


pre_r1fw1_frd.edits = tuple((e.before, e.after) for e in FRD_EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs
FROZEN_REVERTERS = {**FROZEN_REVERTERS, FRD_REL: pre_r1fw1_frd}


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# A FROZEN file r1fw1 edits (PEX frozen edit): registry/tests/test_fallback_save_scope.py. Its section [6] ledger pins the exact text of test_fallback_nvs_keyhash.py's switch count; r1fw1 added one template switch (the ECCO Recovery Arm) and edited that pin deliberately (10 -> 11), so the ledger entry follows it (found by the round 7 sweep).
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
FSS_REL = "registry/tests/test_fallback_save_scope.py"
FSS_BASE_SHA = "6d3ff19ba0e17282f6dd3a3e0dd69f282f0d3761b780df6c00da69d859faa063"
FSS_NEW_SHA = "a29f7286c9842dd442fbdcc3a19b327f52504e3db1bf18e22a50a405fdb6f59c"

FSS_EDITS = (
    Edit(1, 'ledger of older pins: the switch count of test_fallback_nvs_keyhash.py is 11 (the R1 arm switch)',
         _blk(r"""
    check("test_fallback_nvs_keyhash.py: the entity-preference count pin is exactly `n_num == 6 and n_sw == 10` (was 9: the one new template switch) "
          "with an FB-B2 comment, and it still excludes selects", "n_num == 6 and n_sw == 10 and not any(p == \"select\" for p, _n in ENTITIES))" in nvs_src
          and "# FB-B2: n_sw 9 -> 10" in nvs_src and nvs_src.count("n_sw == ") == 1)
"""),
         _blk(r"""
    # r1fw1 (ECCO R1 firmware wiring): the pin follows the deliberate edit of test_fallback_nvs_keyhash.py (n_sw 10 -> 11: the one new template switch `ECCO Recovery Arm`); both comments must stay
    check("test_fallback_nvs_keyhash.py: the entity-preference count pin is exactly `n_num == 6 and n_sw == 11` (9 -> 10 by FB-B2: the Fallback Profile Arm; 10 -> 11 by r1fw1: the ECCO Recovery Arm) "
          "with both comments, and it still excludes selects", "n_num == 6 and n_sw == 11 and not any(p == \"select\" for p, _n in ENTITIES))" in nvs_src
          and "# FB-B2: n_sw 9 -> 10" in nvs_src and "# r1fw1 (ECCO R1 firmware wiring): n_sw 10 -> 11" in nvs_src and nvs_src.count("n_sw == ") == 1)
""")),
)


def pre_r1fw1_fss(text: str) -> str:
    """registry/tests/test_fallback_save_scope.py with exactly r1fw1's edits undone (the exact-match reverter of the frozen edit)."""
    return _pre(text, FSS_EDITS, "registry/tests/test_fallback_save_scope.py")


pre_r1fw1_fss.edits = tuple((e.before, e.after) for e in FSS_EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs
FROZEN_REVERTERS = {**FROZEN_REVERTERS, FSS_REL: pre_r1fw1_fss}
