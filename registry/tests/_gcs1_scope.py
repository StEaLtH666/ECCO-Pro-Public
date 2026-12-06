"""gcs1 (Gentle Smart Charging Phase 3a: the full 5..185 A range and the genuine suspend) change scope: exactly what gcs1 changes in
firmware/ecco_clock_dongle_stage3_4_free_power.yaml and registry/inverter_capabilities.yaml, and its exact inverses.

The post-export chain entry `gcs1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES, appended last after gcl2; registry/tests/_pex.py) declares the verbatim
EDITS of the firmware YAML and CAP_EDITS of the capability registry, held HERE as the single source of truth as exact (before, after) pairs (same technique as
_gcl2_scope.py): the reverters raise unless every edit is present exactly once, and reproduce the firmware as it stood after gcl2 (BASE_FW_SHA) and the registry
as it stood after gcr1 (BASE_CAP_SHA) byte for byte. gcl1, gha1, gcr1 and gcl2 stay sealed and are not edited: this entry undoes ITSELF first when the chain
looks back at them.

WHAT gcs1 IS (owner directive of 6 Dec 2026; the decisions live in the pure core firmware/include/ecco_gentle_charge.h, an added file of gcl1, and its mirror):

  1  the full range 5..185 A in 5 A steps in code: the dongle number `gentle_charge_min_current_a` accepts 5 (the live minimum stays 120 A until the owner
     lowers it: initial 120, restored), the tick's trickle trap (charging over is never judged below 20 A and never while a stop is pending or in force) and the
     restore's import test, which assumes the charger OFF while a stop is pending or in force
  2  the genuine suspend: a NEW write surface, the running TOU slot's grid-charge SOURCE word (registers 274..279, six literal one-word writes, 0 = none, 1 = grid)
     in ONE script `gentle_stop_source_write`, taken only inside a Gentle lease, only when the protective answer is at its floor and the import is still above the
     ceiling, only to the one slot the dongle identified itself from a fresh read, with a durable 8-byte STOP RECORD (tag ecco_gentle_stop_v1) committed BEFORE the
     write; verified by measurement (3 ticks within 90 s on two legs) or written back; restored first (source, then register 230) by every end; a stop never
     outlives the lease; boot loads the record and re-ticks or clears it; plus the globals, the one text sensor `ecco_gentle_stop_state` and the gates (START and
     Accept Current State refuse while a stop record is owed; no plan request while a stop is pending, in force or being resumed)
  3  the capability record: the register-230-only claim of `gentle_charge_transaction` becomes register 230 plus the source words 274..279, with the floor
     (5 A hard floor, 120 A live minimum) and the new write surface stated, and the shared_with lines the registry validator requires on the six words

Register 230 is NEVER written to 0 and nothing assumes that 0 stops the charger. NOT INSTALLED, never armed by this change; not for flashing without the
owner's separate authorisation.

This module imports no other scope module and not _scope_chain (the chain imports it). No I/O.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

FIRMWARE_REL = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"
CAPABILITIES_REL = "registry/inverter_capabilities.yaml"
# sha256 (LF) of the firmware YAML before gcs1 (the chain checkpoint of gcl2: what pre_gcs1_firmware() must reproduce) and after it (the chain checkpoint).
BASE_FW_SHA = "64c823a53beebd19721e04053ffd2294073e7714b6e795ee878024b48d495009"
NEW_FW_SHA = "62d6aa924bac15422e82679a34df7bdb419cffd7fcb245c532de3dc9944f4e1a"
# sha256 (LF) of the capability registry before gcs1 (the chain checkpoint of gcr1) and after it.
BASE_CAP_SHA = "a492b728d6f8180061b3878864b4ab2314b378ed1a3b04c74bbaa6bc66b3342e"
NEW_CAP_SHA = "9718e27288cc9eb87c84ae26bceab2ddd0e18fe9a75fc50b52e3759000f825b5"

ADDED_FILES = frozenset({
    "registry/tests/_gcs1_scope.py",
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


# 22 exact (before, after) firmware pairs, in firmware order. Every `before` is unique in the base text and every `after` is unique in the new text.
EDITS = (
    Edit(1, 'base lines 1037-1042: }',
         _blk(r"""
              id(gentle_charge_status).publish_state("RESTORE DEFERRED - an open Gentle Charge lease was found at boot (never resumed); the watchdog ends it by the hold rule");
            } else {
              id(gentle_charge_status).publish_state("Inactive");
            }
          }

"""),
         _blk(r"""
              id(gentle_charge_status).publish_state("RESTORE DEFERRED - an open Gentle Charge lease was found at boot (never resumed); the watchdog ends it by the hold rule");
            } else {
              id(gentle_charge_status).publish_state("Inactive");
            }
          }

          // Phase 3a: the durable STOP record (LOAD ONLY: boot writes nothing). A record that says a stop may be in force is never forgotten: the state starts as a
          // pending stop (its age is unknown, so the first tick undoes it) and the stop writer re-ticks the exact slot, whatever the lease does. A record that cannot
          // be loaded, or is not exactly what this firmware writes, blocks every new stop (never a guess about which slot to touch).
          {
            ecco_gentle::GentleStopData sr{};
            uint8_t sl = ecco_durable::load_record_status(
              ecco_durable::key_for(ecco_gentle::GENTLE_STOP_DATA_TAG), sr);
            if (sl == ecco_durable::LOAD_OK && ecco_gentle::stop_record_ok(sr)) {
              id(gentle_stop_seq) = sr.seq;
              if (sr.state != ecco_gentle::STR_NONE) {
                id(gentle_stop_rec_state) = sr.state;
                id(gentle_stop_slot) = sr.slot;
                id(gentle_stop_state) = ecco_gentle::SS_PENDING;
                ESP_LOGW("gentle_charge", "A stop record of the grid-charge source of slot %u was found at boot - it is re-ticked first", (unsigned) sr.slot);
              }
            } else if (sl != ecco_durable::LOAD_ABSENT) {
              id(gentle_stop_blocked) = true;
              ESP_LOGE("gentle_charge", "The stop record is unreadable or malformed - no new stop will be written");
            }
          }

""")),
    Edit(2, 'base lines 5739-5744: # Phase 3a (owner directive 6 Dec 2026): the genuine suspend. RAM only',
         _blk(r"""
    type: bool
    restore_value: no
    initial_value: 'false'
  # Phase 2 step A3: the TOU staging auto-load after a boot (0 pending, 1 loaded, 2 gave up). RAM only: nothing loads staging at boot by itself.
  - id: tou_autoload_state
    type: uint8_t
"""),
         _blk(r"""
    type: bool
    restore_value: no
    initial_value: 'false'
  # Phase 3a (owner directive 6 Dec 2026): the genuine suspend. RAM only, except that the durable truth is the 8-byte stop record (tag ecco_gentle_stop_v1) which
  # the boot loads into gentle_stop_rec_state / gentle_stop_slot / gentle_stop_seq. gentle_stop_state is an ecco_gentle::StopState, gentle_stop_rec_state an
  # ecco_gentle::StopRecordState; gentle_stop_op_req is the tick's request to the stop writer (an ecco_gentle::StopAction, 0 = none).
  - id: gentle_stop_state
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_rec_state
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_slot
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_seq
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_cycles
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_breach_ticks
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_ok_ticks
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_write_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_pre_import_w
    type: int
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_pre_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_op_req
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_run
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_stop_go
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_stop_wslot
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_wvalue
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_wexpect
    type: uint16_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_pick_status
    type: uint8_t
    restore_value: no
    initial_value: '2'
  - id: gentle_stop_pick_slot
    type: uint8_t
    restore_value: no
    initial_value: '0'
  - id: gentle_stop_live
    type: uint16_t
    restore_value: no
    initial_value: '65535'
  - id: gentle_stop_blocked
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: gentle_stop_route
    type: uint8_t
    restore_value: no
    initial_value: '0'
  # Phase 2 step A3: the TOU staging auto-load after a boot (0 pending, 1 loaded, 2 gave up). RAM only: nothing loads staging at boot by itself.
  - id: tou_autoload_state
    type: uint8_t
""")),
    Edit(3, 'base lines 5808-5814: min_value: 60',
         _blk(r"""
    optimistic: true
    restore_value: true
    initial_value: 120
    min_value: 60
    max_value: 185
    step: 5
    unit_of_measurement: "A"
"""),
         _blk(r"""
    optimistic: true
    restore_value: true
    initial_value: 120
    min_value: 5
    max_value: 185
    step: 5
    unit_of_measurement: "A"
""")),
    Edit(4, 'base lines 7113-7118: # Phase 3a: the genuine suspend in ONE word: NONE / SUSPENDED / AT_MIN',
         _blk(r"""
               a == ecco_gentle::R_CT_BLIND ? "the grid CT has been stale for more than 90 s while the lease holds a value; import is not monitored" :
               "unknown condition");
      return std::string(b);

  # Phase 2 step A3: whether the TOU staging was loaded after this boot (read-only; the Apply guard is unchanged: it needs a Load first).
  - platform: template
"""),
         _blk(r"""
               a == ecco_gentle::R_CT_BLIND ? "the grid CT has been stale for more than 90 s while the lease holds a value; import is not monitored" :
               "unknown condition");
      return std::string(b);

  # Phase 3a: the genuine suspend in ONE word: NONE / SUSPENDED / AT_MINIMUM_NOT_SUSPENDED / RESUMING (NONE while idle and while a stop is only pending
  # its verification). AT_MINIMUM_NOT_SUSPENDED also reads for a stop record that could not be loaded at boot (no stop is ever written then).
  - platform: template
    name: "ECCO Gentle Stop State"
    id: ecco_gentle_stop_state
    update_interval: 10s
    icon: "mdi:pause-circle-outline"
    lambda: |-
      if (!id(gentle_snapshot_valid)) return std::string(ecco_gentle::kStopTextNone);
      // at the minimum, NOT suspended: no stop can be written (blocked record), or the standing import condition is raised (at the floor current, or the forced budget
      // spent) while no stop is pending, in force or being resumed
      uint8_t st = id(gentle_stop_state);
      bool standing = id(gentle_alert) == ecco_gentle::R_IMPORT_AT_FLOOR || id(gentle_alert) == ecco_gentle::R_FORCED_CAP;
      if (id(gentle_stop_blocked) || (st == ecco_gentle::SS_NONE && standing)) st = ecco_gentle::SS_AT_MINIMUM;
      return std::string(ecco_gentle::stop_state_text(st));

  # Phase 2 step A3: whether the TOU staging was loaded after this boot (read-only; the Apply guard is unchanged: it needs a Load first).
  - platform: template
""")),
    Edit(5, 'base lines 22170-22176: id(gentle_operator_needed) || id(gentle_marker_state) != ecco_durable:',
         _blk(r"""
                    id(reg244_snapshot_valid) || id(reg244_apply_in_progress) || id(reg244_recovery_metadata_corrupt) ||
                    id(correction_in_progress);
                s.gentle_restore_owed = id(gentle_snapshot_valid) || id(gentle_active_persisted) || id(gentle_recovery_metadata_corrupt) ||
                                        id(gentle_operator_needed) || id(gentle_marker_state) != ecco_durable::MARKER_CLEAR;
                s.time_trusted = tt;
                s.telemetry_fresh = tele;
                s.grid_connected = id(ecco_grid_connected).has_state() && id(ecco_grid_connected).state;
"""),
         _blk(r"""
                    id(reg244_snapshot_valid) || id(reg244_apply_in_progress) || id(reg244_recovery_metadata_corrupt) ||
                    id(correction_in_progress);
                s.gentle_restore_owed = id(gentle_snapshot_valid) || id(gentle_active_persisted) || id(gentle_recovery_metadata_corrupt) ||
                                        id(gentle_operator_needed) || id(gentle_marker_state) != ecco_durable::MARKER_CLEAR ||
                                        id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;
                s.time_trusted = tt;
                s.telemetry_fresh = tele;
                s.grid_connected = id(ecco_grid_connected).has_state() && id(ecco_grid_connected).state;
""")),
    Edit(6, 'base lines 22676-22681: id(gentle_stop_op_req) = 0;',
         _blk(r"""
    then:
      - lambda: |-
          id(gentle_tick_action) = 0;
          if (!id(gentle_snapshot_valid)) {
            // nothing owed: the trackers rest
            id(gentle_ct0_ms) = 0;
"""),
         _blk(r"""
    then:
      - lambda: |-
          id(gentle_tick_action) = 0;
          id(gentle_stop_op_req) = 0;
          if (!id(gentle_snapshot_valid)) {
            // nothing owed: the trackers rest
            id(gentle_ct0_ms) = 0;
""")),
    Edit(7, 'base lines 22686-22691: // Phase 3a: a stop never outlives the lease. With no lease the stop t',
         _blk(r"""
            id(gentle_alert) = 0;
            id(gentle_protect_fail_count) = 0;
            id(gentle_last_drop_w) = 0;
            return;
          }
          uint32_t ms = millis();
"""),
         _blk(r"""
            id(gentle_alert) = 0;
            id(gentle_protect_fail_count) = 0;
            id(gentle_last_drop_w) = 0;
            // Phase 3a: a stop never outlives the lease. With no lease the stop trackers rest; a stop record still owed (the lease cleared before the source was
            // re-ticked: an orphan) is restored by the stop writer whatever else happens (action 5).
            id(gentle_stop_breach_ticks) = 0;
            id(gentle_stop_ok_ticks) = 0;
            if (id(gentle_stop_rec_state) == ecco_gentle::STR_NONE) {
              id(gentle_stop_state) = ecco_gentle::SS_NONE;
              id(gentle_stop_cycles) = 0;
            } else {
              id(gentle_tick_action) = 5;
            }
            return;
          }
          uint32_t ms = millis();
""")),
    Edit(8, 'base lines 22711-22716: uint16_t in_force = std::min(id(gentle_v_a), id(gentle_p_a));',
         _blk(r"""
                        id(ecco_grid_external_current_l2).has_state() && !std::isnan(id(ecco_grid_external_current_l2).state);
          int32_t cur_ca = cur_ok ? (int32_t) lroundf(std::max(id(ecco_grid_external_current_l1).state, id(ecco_grid_external_current_l2).state) * 100.0f) : 0;
          int32_t latest_w = ct_fresh ? ecco_gentle::import_latest_w((int32_t) lroundf(id(gentle_ct0)), cur_ok, cur_ca) : 0;
          // charging over = MEASURED: the battery was seen charging and its charge power has stayed under 300 W for 3 ticks
          if (ecco_gentle::fresh(ms, id(dump_bp_last_ms), ecco_gentle::kTelemetryMaxAgeMs) && id(ecco_battery_power).has_state() &&
              !std::isnan(id(ecco_battery_power).state)) {
"""),
         _blk(r"""
                        id(ecco_grid_external_current_l2).has_state() && !std::isnan(id(ecco_grid_external_current_l2).state);
          int32_t cur_ca = cur_ok ? (int32_t) lroundf(std::max(id(ecco_grid_external_current_l1).state, id(ecco_grid_external_current_l2).state) * 100.0f) : 0;
          int32_t latest_w = ct_fresh ? ecco_gentle::import_latest_w((int32_t) lroundf(id(gentle_ct0)), cur_ok, cur_ca) : 0;
          uint16_t in_force = std::min(id(gentle_v_a), id(gentle_p_a));
          if (id(gentle_q_a) != 0) in_force = std::min(in_force, id(gentle_q_a));
          // charging over = MEASURED: the battery was seen charging and its charge power has stayed under 300 W for 3 ticks
          if (ecco_gentle::fresh(ms, id(dump_bp_last_ms), ecco_gentle::kTelemetryMaxAgeMs) && id(ecco_battery_power).has_state() &&
              !std::isnan(id(ecco_battery_power).state)) {
""")),
    Edit(9, 'base lines 22722-22729: bool charging_over = id(gentle_seen_charging) && id(gentle_low_frames)',
         _blk(r"""
            }
          }
          // (Phase 2 fix A: a measured end of charging counts only while the battery frames are still fresh; a stale count never releases a lowered value)
          bool charging_over = id(gentle_seen_charging) && id(gentle_low_frames) >= 3 &&
                               ecco_gentle::fresh(ms, id(dump_bp_last_ms), ecco_gentle::kTelemetryMaxAgeMs);
          bool soc_ok = ecco_gentle::fresh(ms, id(dump_soc_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                        id(ecco_battery_soc).has_state() && !std::isnan(id(ecco_battery_soc).state);
          bool tele_ok = soc_ok && ecco_gentle::fresh(ms, id(dump_grid_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
"""),
         _blk(r"""
            }
          }
          // (Phase 2 fix A: a measured end of charging counts only while the battery frames are still fresh; a stale count never releases a lowered value)
          // Phase 3a: never judged for a commanded current below 20 A (a trickle of 5..15 A stays under 300 W whatever the charger does), nor while a stop is
          // pending, in force or being resumed (the charge is low because the dongle made it so)
          bool bp_fresh = ecco_gentle::fresh(ms, id(dump_bp_last_ms), ecco_gentle::kTelemetryMaxAgeMs);
          bool charging_over = ecco_gentle::charging_over_now(id(gentle_seen_charging), id(gentle_low_frames), bp_fresh, in_force, id(gentle_stop_state));
          bool soc_ok = ecco_gentle::fresh(ms, id(dump_soc_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
                        id(ecco_battery_soc).has_state() && !std::isnan(id(ecco_battery_soc).state);
          bool tele_ok = soc_ok && ecco_gentle::fresh(ms, id(dump_grid_last_update_ms), ecco_gentle::kTelemetryMaxAgeMs) &&
""")),
    Edit(10, 'base lines 22742-22749: uint16_t in_force = std::min(id(gentle_v_a), id(gentle_p_a));',
         _blk(r"""
          uint8_t state = id(gentle_restore_requested) ? ecco_gentle::LS_RESTORING
                          : id(gentle_holding) ? ecco_gentle::LS_HOLDING
                          : id(gentle_active_persisted) ? ecco_gentle::LS_ACTIVE : ecco_gentle::LS_STARTING;
          uint16_t in_force = std::min(id(gentle_v_a), id(gentle_p_a));
          if (id(gentle_q_a) != 0) in_force = std::min(in_force, id(gentle_q_a));
          ecco_gentle::TickIn t{};
          t.state = state;
          // an end already requested (RESTORING): owner_end = its durable cause is the owner's END (kept in last_reason, loaded at boot); the owner's END is
"""),
         _blk(r"""
          uint8_t state = id(gentle_restore_requested) ? ecco_gentle::LS_RESTORING
                          : id(gentle_holding) ? ecco_gentle::LS_HOLDING
                          : id(gentle_active_persisted) ? ecco_gentle::LS_ACTIVE : ecco_gentle::LS_STARTING;
          ecco_gentle::TickIn t{};
          t.state = state;
          // an end already requested (RESTORING): owner_end = its durable cause is the owner's END (kept in last_reason, loaded at boot); the owner's END is
""")),
    Edit(11, 'base lines 22765-22771: t.in_force_a = in_force;',
         _blk(r"""
          t.grid_latest_w = latest_w;
          t.ceiling_w = id(gentle_import_ceiling_w);
          t.orig_a = id(gentle_orig_a);
          t.in_force_a = in_force;
          t.bound_s = ecco_gentle::lease_bound_s(id(gentle_start_epoch), id(gentle_end_epoch));
          ecco_gentle::TickOut out = ecco_gentle::tick_decide(t);
          // A2 - the protective answer to an import above the ceiling, and the standing conditions. Judged EVERY tick in every state that holds a value
"""),
         _blk(r"""
          t.grid_latest_w = latest_w;
          t.ceiling_w = id(gentle_import_ceiling_w);
          t.orig_a = id(gentle_orig_a);
          // the restore's import test assumes the charger OFF while a stop is pending or in force (the source is re-ticked first, then register 230)
          t.in_force_a = ecco_gentle::restore_in_force_a(in_force, id(gentle_stop_state));
          t.bound_s = ecco_gentle::lease_bound_s(id(gentle_start_epoch), id(gentle_end_epoch));
          ecco_gentle::TickOut out = ecco_gentle::tick_decide(t);
          // A2 - the protective answer to an import above the ceiling, and the standing conditions. Judged EVERY tick in every state that holds a value
""")),
    Edit(12, 'base lines 22776-22781: bool stop_breach = false;',
         _blk(r"""
          // act, the reason is raised as a standing condition (gentle_alert) instead of staying silent.
          uint8_t alert = ecco_gentle::R_NONE;
          uint16_t protect_a = 0;
          if (state != ecco_gentle::LS_STARTING && out.action != ecco_gentle::A_RESTORE) {
            if (!ct_fresh) {
              // blind monitor: the CT is older than 90 s while the lease owns a value. Never an increase (the restore stays held: its import test fails
"""),
         _blk(r"""
          // act, the reason is raised as a standing condition (gentle_alert) instead of staying silent.
          uint8_t alert = ecco_gentle::R_NONE;
          uint16_t protect_a = 0;
          bool stop_breach = false;
          if (state != ecco_gentle::LS_STARTING && out.action != ecco_gentle::A_RESTORE) {
            if (!ct_fresh) {
              // blind monitor: the CT is older than 90 s while the lease owns a value. Never an increase (the restore stays held: its import test fails
""")),
    Edit(13, 'base lines 22790-22795: // Phase 3a: the protective answer is at the floor (or its forced budg',
         _blk(r"""
                                                                       id(gentle_forced_writes), since_write_s, id(gentle_last_drop_w));
              bool breach = st.request_a != 0 || st.reason == ecco_gentle::R_IMPORT_AT_FLOOR || st.reason == ecco_gentle::R_FORCED_CAP;
              bool clean = id(gentle_q_a) == 0 && id(gentle_p_a) == id(gentle_v_a);
              // An attempt of ours that did not complete (P below V: its write may have landed, its answer was lost) is finished first with the SAME value:
              // the ownership read then finds V or P, never a foreign value. Bounded; then the common end path takes over. Only while the apply can ACCEPT
              // it: with the forced budget spent (R_FORCED_CAP), a value below the protective floor, or the LAST permitted forced decrease with an unfinished value
"""),
         _blk(r"""
                                                                       id(gentle_forced_writes), since_write_s, id(gentle_last_drop_w));
              bool breach = st.request_a != 0 || st.reason == ecco_gentle::R_IMPORT_AT_FLOOR || st.reason == ecco_gentle::R_FORCED_CAP;
              bool clean = id(gentle_q_a) == 0 && id(gentle_p_a) == id(gentle_v_a);
              // Phase 3a: the protective answer is at the floor (or its forced budget is spent) and the import is still above the ceiling
              stop_breach = clean && st.request_a == 0 && (st.reason == ecco_gentle::R_IMPORT_AT_FLOOR || st.reason == ecco_gentle::R_FORCED_CAP);
              // An attempt of ours that did not complete (P below V: its write may have landed, its answer was lost) is finished first with the SAME value:
              // the ownership read then finds V or P, never a foreign value. Bounded; then the common end path takes over. Only while the apply can ACCEPT
              // it: with the forced budget spent (R_FORCED_CAP), a value below the protective floor, or the LAST permitted forced decrease with an unfinished value
""")),
    Edit(14, 'base lines 22826-22831: }',
         _blk(r"""
              snprintf(am, sizeof(am), "import is above the %u W ceiling at the floor current: nothing more can be reduced through register 230; holding %u A", (unsigned) id(gentle_import_ceiling_w), (unsigned) in_force);
            }
            id(gentle_charge_note).execute((int) alert, std::string(am));
          }
          if (out.action == ecco_gentle::A_RESTORE) {
            if (state == ecco_gentle::LS_RESTORING) {
"""),
         _blk(r"""
              snprintf(am, sizeof(am), "import is above the %u W ceiling at the floor current: nothing more can be reduced through register 230; holding %u A", (unsigned) id(gentle_import_ceiling_w), (unsigned) in_force);
            }
            id(gentle_charge_note).execute((int) alert, std::string(am));
          }
          // Phase 3a: the genuine suspend (owner directive 6 Dec 2026), decided by the pure core (stop_decide) from dongle-local data only. The stop writer
          // (gentle_charge_stop_source) is started by the dispatch at the end of this script; the states and counters the tick owns change here.
          {
            bool bp_ok = bp_fresh && id(ecco_battery_power).has_state() && !std::isnan(id(ecco_battery_power).state);
            ecco_gentle::StopIn si{};
            si.state = id(gentle_stop_state);
            si.lease_state = (state == ecco_gentle::LS_RESTORING && id(gentle_holding)) ? (uint8_t) ecco_gentle::LS_HOLDING : state;
            si.ending = out.action == ecco_gentle::A_RESTORE;
            si.bus_ok = id(inverter_modbus)->tx_buffer_empty() && !id(inverter_modbus)->tx_blocked() && !id(free_power_operation_in_progress) &&
                        !id(reg244_apply_in_progress) && !id(dump_operation_in_progress) && !id(gentle_stop_blocked);
            si.ct_ok = ct_ok;
            si.time_trusted = tt;
            si.bp_fresh = bp_ok;
            si.breach = stop_breach;
            si.forced_writes = id(gentle_forced_writes);
            si.cycles = id(gentle_stop_cycles);
            si.breach_ticks = id(gentle_stop_breach_ticks);
            si.ok_ticks = id(gentle_stop_ok_ticks);
            si.age_s = id(gentle_stop_write_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_stop_write_ms)) / 1000u;
            si.charge_w = bp_ok ? (int32_t) lroundf(-id(ecco_battery_power).state) : 0;
            si.import_w = ct_ok ? std::max(mean_w, latest_w) : 0;
            si.pre_import_w = id(gentle_stop_pre_import_w);
            si.pre_a = id(gentle_stop_pre_a);
            si.in_force_a = in_force;
            si.ceiling_w = id(gentle_import_ceiling_w);
            ecco_gentle::StopOut so = ecco_gentle::stop_decide(si);
            id(gentle_stop_breach_ticks) = so.breach_ticks;
            id(gentle_stop_ok_ticks) = so.ok_ticks;
            if (so.next_state != si.state) {
              id(gentle_stop_state) = so.next_state;
              if (so.reason == ecco_gentle::R_STOP_VERIFIED) {
                id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_VERIFIED, std::string("the charge is verified OFF on two legs (battery charge power and import drop); the stop holds"));
              } else if (si.state == ecco_gentle::SS_RESUMING && so.next_state == ecco_gentle::SS_NONE) {
                id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_RESUMED, std::string("charging has resumed (or the watch ended); the stop is over"));
              }
            }
            if (so.action != ecco_gentle::SA_NONE) {
              if (so.action == ecco_gentle::SA_STOP) {
                id(gentle_stop_pre_import_w) = si.import_w;
                id(gentle_stop_pre_a) = in_force;
              } else if (so.action == ecco_gentle::SA_UNDO) {
                id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_NOT_VERIFIED, std::string("the stop could not be verified within 90 s (the charge is not measured off on both legs); the grid source is written back"));
              }
              id(gentle_stop_op_req) = so.action;
            }
          }
          if (out.action == ecco_gentle::A_RESTORE) {
            if (state == ecco_gentle::LS_RESTORING) {
""")),
    Edit(15, 'base lines 22872-22878: if (id(gentle_plan_request) != 0 && id(gentle_plan_seq) > id(gentle_pl',
         _blk(r"""
            id(gentle_tick_src) = ecco_gentle::SRC_IMPORT;
            return;
          }
          if (id(gentle_plan_request) != 0 && id(gentle_plan_seq) > id(gentle_plan_eval_seq) && id(gentle_plan_have) && id(gentle_p_a) == id(gentle_v_a)) {
            id(gentle_tick_action) = 3;
            id(gentle_tick_req) = id(gentle_plan_request);
            id(gentle_tick_src) = ecco_gentle::SRC_PLAN;
"""),
         _blk(r"""
            id(gentle_tick_src) = ecco_gentle::SRC_IMPORT;
            return;
          }
          if (id(gentle_plan_request) != 0 && id(gentle_plan_seq) > id(gentle_plan_eval_seq) && id(gentle_plan_have) && id(gentle_p_a) == id(gentle_v_a) &&
              (id(gentle_stop_state) == ecco_gentle::SS_NONE || id(gentle_stop_state) == ecco_gentle::SS_AT_MINIMUM)) {
            id(gentle_tick_action) = 3;
            id(gentle_tick_req) = id(gentle_plan_request);
            id(gentle_tick_src) = ecco_gentle::SRC_PLAN;
""")),
    Edit(16, 'base lines 22902-22907: - if:',
         _blk(r"""
            lambda: 'return id(gentle_tick_action) == 4;'
          then:
            - script.execute: gentle_charge_clear_verified_marker

  - id: gentle_charge_request_end
    mode: single
"""),
         _blk(r"""
            lambda: 'return id(gentle_tick_action) == 4;'
          then:
            - script.execute: gentle_charge_clear_verified_marker
      - if:
          condition:
            lambda: 'return id(gentle_tick_action) == 5;'
          then:
            - script.execute:
                id: gentle_charge_stop_source
                op: 4
      - if:
          condition:
            lambda: 'return id(gentle_stop_op_req) != 0 && id(gentle_tick_action) == 0;'
          then:
            - script.execute:
                id: gentle_charge_stop_source
                op: !lambda 'return id(gentle_stop_op_req);'

  - id: gentle_charge_request_end
    mode: single
""")),
    Edit(17, 'base lines 22952-22957: # Phase 3a: a grid-charge source the dongle stopped is re-ticked FIRST',
         _blk(r"""
      - lambda: |-
          id(gentle_force_this_call) = id(gentle_force_bypass);
          id(gentle_force_bypass) = false;
      - if:
          condition:
            lambda: |-
"""),
         _blk(r"""
      - lambda: |-
          id(gentle_force_this_call) = id(gentle_force_bypass);
          id(gentle_force_bypass) = false;
      # Phase 3a: a grid-charge source the dongle stopped is re-ticked FIRST (exact re-tick, reread); register 230 is restored only once no stop record is owed.
      - if:
          condition:
            lambda: 'return id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;'
          then:
            - script.execute:
                id: gentle_charge_stop_source
                op: 4
      - if:
          condition:
            lambda: |-
""")),
    Edit(18, 'base lines 22959-22964: id(gentle_stop_rec_state) == ecco_gentle::STR_NONE &&',
         _blk(r"""
                     id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED &&
                     !id(gentle_recovery_metadata_corrupt) &&
                     (!id(gentle_operator_needed) || id(gentle_force_this_call)) &&
                     !id(gentle_operation_in_progress) &&
                     !id(manual_write_in_progress) &&
                     !id(correction_in_progress) &&
"""),
         _blk(r"""
                     id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED &&
                     !id(gentle_recovery_metadata_corrupt) &&
                     (!id(gentle_operator_needed) || id(gentle_force_this_call)) &&
                     id(gentle_stop_rec_state) == ecco_gentle::STR_NONE &&
                     !id(gentle_operation_in_progress) &&
                     !id(manual_write_in_progress) &&
                     !id(correction_in_progress) &&
""")),
    Edit(19, 'base lines 23218-23223: } else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) {',
         _blk(r"""
                  id(gentle_charge_status).publish_state("RESTORE VERIFIED - durable clear pending; will retry automatically");
                } else if (id(gentle_operator_needed) && !id(gentle_force_this_call)) {
                  id(gentle_charge_status).publish_state("OPERATOR DECISION REQUIRED - use Force Restore Original or Accept Current State");
                } else if (id(gentle_operation_in_progress) || id(manual_write_in_progress)) {
                  id(gentle_charge_status).publish_state("END DEFERRED - another inverter write is active; the watchdog will retry");
                } else if (id(correction_in_progress)) {
"""),
         _blk(r"""
                  id(gentle_charge_status).publish_state("RESTORE VERIFIED - durable clear pending; will retry automatically");
                } else if (id(gentle_operator_needed) && !id(gentle_force_this_call)) {
                  id(gentle_charge_status).publish_state("OPERATOR DECISION REQUIRED - use Force Restore Original or Accept Current State");
                } else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) {
                  id(gentle_charge_status).publish_state("END DEFERRED - the grid-charge source Gentle Charge stopped is re-ticked first; the restore of register 230 follows");
                } else if (id(gentle_operation_in_progress) || id(manual_write_in_progress)) {
                  id(gentle_charge_status).publish_state("END DEFERRED - another inverter write is active; the watchdog will retry");
                } else if (id(correction_in_progress)) {
""")),
    Edit(20, 'base lines 23229-23234: # ====================================================================',
         _blk(r"""
                } else {
                  id(gentle_charge_status).publish_state("END DEFERRED - previous restore attempt failed; waiting out the retry backoff; the watchdog will retry automatically");
                }

  # Clear-only completion of an already-verified restore (Phase D). ZERO Modbus I/O, one synchronous lambda.
  - id: gentle_charge_clear_verified_marker
"""),
         _blk(r"""
                } else {
                  id(gentle_charge_status).publish_state("END DEFERRED - previous restore attempt failed; waiting out the retry backoff; the watchdog will retry automatically");
                }

  # ===========================================================================================================================
  # Phase 3a (owner directive 6 Dec 2026): the genuine SUSPEND of grid charging. Register 230 can only LOWER the charger's current (it is never written to 0
  # here: whether 0 stops the charger is unknown). The PROVEN stop is the running TOU slot's grid-charge SOURCE word (registers 274..279, slot n = 273 + n:
  # 0 = none, 1 = grid). This is a NEW write surface and exists ONLY inside a Gentle lease (or to undo what a lease did): six LITERAL writes of ONE word,
  # one per slot, taken only with every writer's ownership flag clear, after a fresh read of 250..279 in which the dongle itself identified the running slot
  # (the pure core, pick_running_slot: exactly one slot whose window holds now with a margin and whose source is exactly the grid word), with the intention
  # committed durably BEFORE the write (the 8-byte stop record), and always followed by a reread. op (ecco_gentle::StopAction): 1 stop, 2 undo (an unverified
  # stop), 3 resume, 4 restore (an end of the lease, the owner's END, a boot, an orphaned record). Ops 2, 3 and 4 are the same exact re-tick of the word
  # (0 -> 1, only over a found 0); they differ in the state that follows. A live word that is neither 0 nor 1 is NEVER written over (the owner changed it).
  # ===========================================================================================================================
  - id: gentle_charge_stop_source
    mode: single
    parameters:
      op: int
    then:
      - lambda: |-
          id(gentle_stop_run) = false;
          id(gentle_stop_go) = false;
          id(gentle_write_failed) = false;
          id(gentle_op_terminal) = false;
          id(gentle_read_ok) = false;
          id(gentle_stop_route) = ecco_gentle::SB_NONE;
          id(gentle_stop_pick_status) = ecco_gentle::SP_NO_READ;
          id(gentle_stop_pick_slot) = 0;
          id(gentle_stop_live) = 0xFFFF;
          // A stop or its undo / resume is taken only inside a healthy Gentle lease (ACTIVE or HOLDING); a restore of an owed record needs no lease (it is the safe direction).
          bool lease_live = id(gentle_active_persisted) && id(gentle_snapshot_valid) && id(gentle_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED &&
                            !id(gentle_recovery_metadata_corrupt) && !id(gentle_operator_needed) && (!id(gentle_restore_requested) || id(gentle_holding));
          bool owed = id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;
          bool want = op == (int) ecco_gentle::SA_STOP
                          ? (lease_live && !owed && !id(gentle_stop_blocked) && id(gentle_stop_cycles) < ecco_gentle::kMaxStopCycles &&
                             (id(gentle_stop_state) == ecco_gentle::SS_NONE || id(gentle_stop_state) == ecco_gentle::SS_AT_MINIMUM))
                      : op == (int) ecco_gentle::SA_RESTORE ? owed
                      : (op == (int) ecco_gentle::SA_UNDO || op == (int) ecco_gentle::SA_RESUME) ? (lease_live && owed)
                      : false;
          // every writer's ownership flag must be clear (Free Power, Dump to Grid, the TOU editor / register 244 apply, the RTC correction, another Gentle operation)
          bool bus = !id(gentle_operation_in_progress) && !id(manual_write_in_progress) && !id(correction_in_progress) &&
                     !id(free_power_operation_in_progress) && !id(reg244_apply_in_progress) && !id(dump_operation_in_progress) &&
                     id(inverter_modbus)->tx_buffer_empty() && !id(inverter_modbus)->tx_blocked();
          if (!want) return;
          if (!bus) {
            id(gentle_charge_note).execute((int) ecco_gentle::R_BUS_BUSY, std::string("the inverter bus or a write lock is busy; the stop surface will ask again"));
            return;
          }
          id(gentle_operation_in_progress) = true;
          id(manual_write_in_progress) = true;
          id(gentle_stop_run) = true;
      - if:
          condition:
            lambda: 'return id(gentle_stop_run);'
          then:
            - modbus_client.read_holding_registers:
                modbus_id: inverter_modbus
                address: 0x01
                start_address: 250
                count: 30
                on_response:
                  then:
                    - lambda: |-
                        id(gentle_op_terminal) = true;
                        if (!id(gentle_operation_in_progress)) return;
                        if (values.size() < 30) { id(gentle_write_failed) = true; return; }
                        // registers 250..279: the six start times (HHMM decimal) and, from 274, the six source words. The running slot is identified HERE from this
                        // one read (the pure core decides), and the live word of the slot a record names is kept for the route / the verification.
                        ecco_gentle::SlotTable tb{};
                        tb.t1 = values[0];
                        tb.t2 = values[1];
                        tb.t3 = values[2];
                        tb.t4 = values[3];
                        tb.t5 = values[4];
                        tb.t6 = values[5];
                        tb.s1 = values[24];
                        tb.s2 = values[25];
                        tb.s3 = values[26];
                        tb.s4 = values[27];
                        tb.s5 = values[28];
                        tb.s6 = values[29];
                        bool tt = id(ntp_synced) && id(ntp_time).now().is_valid();
                        auto now = id(ntp_time).now();
                        uint16_t now_min = tt ? (uint16_t) (now.hour * 60 + now.minute) : (uint16_t) 0;
                        ecco_gentle::SlotPick pk = ecco_gentle::pick_running_slot(true, tt, now_min, tb);
                        id(gentle_stop_pick_status) = pk.status;
                        id(gentle_stop_pick_slot) = pk.slot;
                        id(gentle_stop_live) = ecco_gentle::slot_source(tb, id(gentle_stop_slot));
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
                  ESP_LOGE("gentle_charge", "Stop surface: the read of registers 250-279 did not reach a terminal state");
                }
            - lambda: |-
                // DECIDE. A stop needs the pick of exactly one running slot and its record committed BEFORE the write; an undo / resume / restore needs the
                // record's slot and the one classifier of the live word (0 = ours: re-tick; 1 = already back or never landed: clear; anything else: foreign).
                uint32_t ms = millis();
                bool read_ok = id(gentle_read_ok) && !id(gentle_write_failed);
                id(gentle_op_terminal) = false;
                id(gentle_stop_go) = false;
                if (op == (int) ecco_gentle::SA_STOP) {
                  if (!read_ok || id(gentle_stop_pick_status) != ecco_gentle::SP_OK) {
                    id(gentle_stop_state) = ecco_gentle::SS_AT_MINIMUM;
                    id(gentle_stop_write_ms) = ms;
                    id(gentle_stop_ok_ticks) = 0;
                    char d[160];
                    snprintf(d, sizeof(d), "no stop written: the running slot could not be identified (read %s, pick %u); holding the floor current, import stays above the ceiling",
                             read_ok ? "ok" : "failed", (unsigned) id(gentle_stop_pick_status));
                    id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_NO_SLOT, std::string(d));
                  } else {
                    ecco_gentle::StopWriteOp w = ecco_gentle::stop_write_op(id(gentle_stop_pick_slot), ecco_gentle::kSourceNone, ecco_gentle::kSourceGrid);
                    uint8_t seq = (uint8_t) (id(gentle_stop_seq) + 1);
                    ecco_gentle::GentleStopData rec = ecco_gentle::make_stop_record(ecco_gentle::STR_PENDING, id(gentle_stop_pick_slot), seq);
                    bool committed = w.valid && ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_STOP_DATA_TAG), rec);
                    if (!committed) {
                      id(gentle_stop_state) = ecco_gentle::SS_AT_MINIMUM;
                      id(gentle_stop_write_ms) = ms;
                      id(gentle_stop_ok_ticks) = 0;
                      id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_WRITE_FAILED, std::string("no stop written: the stop record could not be committed durably first"));
                    } else {
                      id(gentle_stop_rec_state) = ecco_gentle::STR_PENDING;
                      id(gentle_stop_slot) = id(gentle_stop_pick_slot);
                      id(gentle_stop_seq) = seq;
                      id(gentle_stop_cycles) = id(gentle_stop_cycles) + 1;
                      id(gentle_stop_state) = ecco_gentle::SS_PENDING;
                      id(gentle_stop_ok_ticks) = 0;
                      id(gentle_stop_write_ms) = ms;
                      id(gentle_stop_wslot) = w.slot;
                      id(gentle_stop_wvalue) = w.value;
                      id(gentle_stop_wexpect) = ecco_gentle::kSourceGrid;
                      id(gentle_stop_go) = true;
                    }
                  }
                } else {
                  uint8_t route = ecco_gentle::stop_boot_route(id(gentle_stop_rec_state), read_ok, id(gentle_stop_live), ecco_gentle::kSourceGrid, ecco_gentle::kSourceNone);
                  id(gentle_stop_route) = route;
                  if (route == ecco_gentle::SB_RETICK) {
                    ecco_gentle::StopWriteOp w = ecco_gentle::stop_write_op(id(gentle_stop_slot), ecco_gentle::kSourceGrid, ecco_gentle::kSourceNone);
                    if (w.valid) {
                      id(gentle_stop_wslot) = w.slot;
                      id(gentle_stop_wvalue) = w.value;
                      id(gentle_stop_wexpect) = ecco_gentle::kSourceNone;
                      id(gentle_stop_go) = true;
                    }
                  }
                }
            - if:
                condition:
                  lambda: 'return id(gentle_stop_go);'
                then:
                  - if:
                      condition:
                        lambda: 'return id(gentle_stop_wslot) == 1;'
                      then:
                        - modbus_client.write_multiple_registers:
                            modbus_id: inverter_modbus
                            address: 0x01
                            start_address: 274
                            values: !lambda |-
                              uint16_t v = ecco_gentle::stop_write_op(1, id(gentle_stop_wvalue), id(gentle_stop_wexpect)).value;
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
                  - if:
                      condition:
                        lambda: 'return id(gentle_stop_wslot) == 2;'
                      then:
                        - modbus_client.write_multiple_registers:
                            modbus_id: inverter_modbus
                            address: 0x01
                            start_address: 275
                            values: !lambda |-
                              uint16_t v = ecco_gentle::stop_write_op(2, id(gentle_stop_wvalue), id(gentle_stop_wexpect)).value;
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
                  - if:
                      condition:
                        lambda: 'return id(gentle_stop_wslot) == 3;'
                      then:
                        - modbus_client.write_multiple_registers:
                            modbus_id: inverter_modbus
                            address: 0x01
                            start_address: 276
                            values: !lambda |-
                              uint16_t v = ecco_gentle::stop_write_op(3, id(gentle_stop_wvalue), id(gentle_stop_wexpect)).value;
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
                  - if:
                      condition:
                        lambda: 'return id(gentle_stop_wslot) == 4;'
                      then:
                        - modbus_client.write_multiple_registers:
                            modbus_id: inverter_modbus
                            address: 0x01
                            start_address: 277
                            values: !lambda |-
                              uint16_t v = ecco_gentle::stop_write_op(4, id(gentle_stop_wvalue), id(gentle_stop_wexpect)).value;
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
                  - if:
                      condition:
                        lambda: 'return id(gentle_stop_wslot) == 5;'
                      then:
                        - modbus_client.write_multiple_registers:
                            modbus_id: inverter_modbus
                            address: 0x01
                            start_address: 278
                            values: !lambda |-
                              uint16_t v = ecco_gentle::stop_write_op(5, id(gentle_stop_wvalue), id(gentle_stop_wexpect)).value;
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
                  - if:
                      condition:
                        lambda: 'return id(gentle_stop_wslot) == 6;'
                      then:
                        - modbus_client.write_multiple_registers:
                            modbus_id: inverter_modbus
                            address: 0x01
                            start_address: 279
                            values: !lambda |-
                              uint16_t v = ecco_gentle::stop_write_op(6, id(gentle_stop_wvalue), id(gentle_stop_wexpect)).value;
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
                      // the REREAD below is the truth, whatever this write reported: only its own result is judged
                      id(gentle_op_terminal) = false;
                      id(gentle_write_failed) = false;
                      id(gentle_read_ok) = false;
                      id(gentle_stop_live) = 0xFFFF;
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 250
                      count: 30
                      on_response:
                        then:
                          - lambda: |-
                              id(gentle_op_terminal) = true;
                              if (!id(gentle_operation_in_progress)) return;
                              if (values.size() < 30) { id(gentle_write_failed) = true; return; }
                              // registers 250..279: the six start times (HHMM decimal) and, from 274, the six source words. The running slot is identified HERE from this
                              // one read (the pure core decides), and the live word of the slot a record names is kept for the route / the verification.
                              ecco_gentle::SlotTable tb{};
                              tb.t1 = values[0];
                              tb.t2 = values[1];
                              tb.t3 = values[2];
                              tb.t4 = values[3];
                              tb.t5 = values[4];
                              tb.t6 = values[5];
                              tb.s1 = values[24];
                              tb.s2 = values[25];
                              tb.s3 = values[26];
                              tb.s4 = values[27];
                              tb.s5 = values[28];
                              tb.s6 = values[29];
                              bool tt = id(ntp_synced) && id(ntp_time).now().is_valid();
                              auto now = id(ntp_time).now();
                              uint16_t now_min = tt ? (uint16_t) (now.hour * 60 + now.minute) : (uint16_t) 0;
                              ecco_gentle::SlotPick pk = ecco_gentle::pick_running_slot(true, tt, now_min, tb);
                              id(gentle_stop_pick_status) = pk.status;
                              id(gentle_stop_pick_slot) = pk.slot;
                              id(gentle_stop_live) = ecco_gentle::slot_source(tb, id(gentle_stop_slot));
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
                        ESP_LOGE("gentle_charge", "Stop surface: the reread of registers 250-279 did not reach a terminal state");
                      }
            - lambda: |-
                // FINALIZE: the record, the state and the note follow from the live word of the slot (the reread after a write, else the pre-read).
                uint32_t ms = millis();
                bool read_ok = id(gentle_read_ok) && !id(gentle_write_failed);
                bool wrote = id(gentle_stop_go);
                uint8_t route = wrote ? ecco_gentle::stop_boot_route(op == (int) ecco_gentle::SA_STOP ? (uint8_t) ecco_gentle::STR_PENDING : id(gentle_stop_rec_state),
                                                                      read_ok, id(gentle_stop_live), ecco_gentle::kSourceGrid, ecco_gentle::kSourceNone)
                                      : id(gentle_stop_route);
                if (op == (int) ecco_gentle::SA_STOP) {
                  if (wrote) {
                    if (route == ecco_gentle::SB_RETICK) {
                      // the word reads 0: the stop landed. The record becomes STOPPED; the verification (3 ticks, 90 s) decides SUSPENDED.
                      uint8_t seq = (uint8_t) (id(gentle_stop_seq) + 1);
                      ecco_gentle::GentleStopData rec = ecco_gentle::make_stop_record(ecco_gentle::STR_STOPPED, id(gentle_stop_slot), seq);
                      if (ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_STOP_DATA_TAG), rec)) {
                        id(gentle_stop_rec_state) = ecco_gentle::STR_STOPPED;
                        id(gentle_stop_seq) = seq;
                      }
                      id(gentle_stop_write_ms) = ms;
                      char d[120];
                      snprintf(d, sizeof(d), "the grid source of slot %u is stopped; verifying that the charge is off (3 ticks within 90 s)", (unsigned) id(gentle_stop_slot));
                      id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_REQUESTED, std::string(d));
                    } else if (route == ecco_gentle::SB_BACKOFF) {
                      // no answer to the reread: the record stays PENDING (the undo / restore path classifies the live word again); the state stays PENDING
                      id(gentle_stop_write_ms) = ms;
                      id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_WRITE_FAILED, std::string("the stop write is unconfirmed (no reread); it will be undone if it cannot be verified"));
                    } else {
                      // the word still reads 1 (the stop never landed) or something we did not write: nothing to undo, the record is cleared (a foreign word is not touched)
                      ecco_gentle::GentleStopData none = ecco_gentle::make_stop_record(ecco_gentle::STR_NONE, 0, id(gentle_stop_seq));
                      if (ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_STOP_DATA_TAG), none)) id(gentle_stop_rec_state) = ecco_gentle::STR_NONE;
                      id(gentle_stop_state) = ecco_gentle::SS_AT_MINIMUM;
                      id(gentle_stop_write_ms) = ms;
                      id(gentle_charge_note).execute(route == ecco_gentle::SB_FOREIGN ? (int) ecco_gentle::R_STOP_FOREIGN : (int) ecco_gentle::R_STOP_WRITE_FAILED,
                                                     std::string(route == ecco_gentle::SB_FOREIGN ? "the source word is neither 0 nor 1 after the stop write: left alone, no stop in force"
                                                                                                  : "the stop write did not land; no stop in force, holding the floor current"));
                    }
                  }
                } else {
                  if (route == ecco_gentle::SB_CLEAR || route == ecco_gentle::SB_FOREIGN) {
                    // back in place (our re-tick, or the owner's) or a word we did not write: the record is done, nothing more is written over it
                    ecco_gentle::GentleStopData none = ecco_gentle::make_stop_record(ecco_gentle::STR_NONE, 0, id(gentle_stop_seq));
                    if (ecco_durable::commit_record(ecco_durable::key_for(ecco_gentle::GENTLE_STOP_DATA_TAG), none)) {
                      id(gentle_stop_rec_state) = ecco_gentle::STR_NONE;
                      id(gentle_stop_ok_ticks) = 0;
                      id(gentle_stop_breach_ticks) = 0;
                      id(gentle_stop_write_ms) = ms;
                      bool foreign = route == ecco_gentle::SB_FOREIGN;
                      id(gentle_stop_state) = op == (int) ecco_gentle::SA_RESTORE ? (uint8_t) ecco_gentle::SS_NONE
                                              : op == (int) ecco_gentle::SA_UNDO || foreign ? (uint8_t) ecco_gentle::SS_AT_MINIMUM : (uint8_t) ecco_gentle::SS_RESUMING;
                      id(gentle_charge_note).execute(foreign ? (int) ecco_gentle::R_STOP_FOREIGN : op == (int) ecco_gentle::SA_RESUME ? (int) ecco_gentle::R_STOP_RESUMED : (int) ecco_gentle::R_STOP_SOURCE_RESTORED,
                                                     std::string(foreign ? "the source word is neither 0 nor 1: left alone, the stop record is cleared"
                                                                         : op == (int) ecco_gentle::SA_RESUME ? "the grid source is back on; charging may resume"
                                                                         : "the grid source is back on"));
                    }
                  } else {
                    // still 0 after the write, or no answer: the obligation stays (the next tick / restore asks again); a refused resume is stamped so it is not hammered
                    if (op == (int) ecco_gentle::SA_RESUME) id(gentle_stop_write_ms) = ms;
                    id(gentle_charge_note).execute((int) ecco_gentle::R_STOP_WRITE_FAILED, std::string("the grid source could not be re-ticked yet; the stop record stays owed"));
                  }
                }
                id(gentle_stop_go) = false;
                id(gentle_stop_run) = false;
                id(gentle_operation_in_progress) = false;
                id(manual_write_in_progress) = false;

  # Clear-only completion of an already-verified restore (Phase D). ZERO Modbus I/O, one synchronous lambda.
  - id: gentle_charge_clear_verified_marker
""")),
    Edit(21, 'base lines 23303-23309: id(gentle_snapshot_valid) && !id(gentle_operation_in_progress);',
         _blk(r"""
          condition:
            lambda: |-
              return id(gentle_operator_needed) && !id(gentle_recovery_metadata_corrupt) && id(gentle_charge_recovery_arm).state &&
                     id(gentle_snapshot_valid) && !id(gentle_operation_in_progress);
          then:
            - lambda: |-
                ecco_durable::ValidMarker clear{};
"""),
         _blk(r"""
          condition:
            lambda: |-
              return id(gentle_operator_needed) && !id(gentle_recovery_metadata_corrupt) && id(gentle_charge_recovery_arm).state &&
                     id(gentle_snapshot_valid) && !id(gentle_operation_in_progress) && id(gentle_stop_rec_state) == ecco_gentle::STR_NONE;
          then:
            - lambda: |-
                ecco_durable::ValidMarker clear{};
""")),
    Edit(22, 'base lines 23340-23345: else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) id(gentle',
         _blk(r"""
                else if (!id(gentle_operator_needed)) id(gentle_charge_status).publish_state("REJECTED - Accept Current State is only available while an operator decision is required");
                else if (!id(gentle_snapshot_valid)) id(gentle_charge_status).publish_state("REJECTED - no Gentle Charge snapshot to clear");
                else if (id(gentle_operation_in_progress)) id(gentle_charge_status).publish_state("REJECTED - a Gentle Charge operation is in progress; wait for it to finish");
                else id(gentle_charge_status).publish_state("REJECTED - arm Gentle Charge Recovery Arm first");
                ESP_LOGW("gentle_charge", "Accept Current State refused - preconditions not met");
      - lambda: 'id(gentle_charge_recovery_arm).turn_off();'
"""),
         _blk(r"""
                else if (!id(gentle_operator_needed)) id(gentle_charge_status).publish_state("REJECTED - Accept Current State is only available while an operator decision is required");
                else if (!id(gentle_snapshot_valid)) id(gentle_charge_status).publish_state("REJECTED - no Gentle Charge snapshot to clear");
                else if (id(gentle_operation_in_progress)) id(gentle_charge_status).publish_state("REJECTED - a Gentle Charge operation is in progress; wait for it to finish");
                else if (id(gentle_stop_rec_state) != ecco_gentle::STR_NONE) id(gentle_charge_status).publish_state("REJECTED - a stopped grid-charge source is still owed (it is re-ticked first); wait for it");
                else id(gentle_charge_status).publish_state("REJECTED - arm Gentle Charge Recovery Arm first");
                ESP_LOGW("gentle_charge", "Accept Current State refused - preconditions not met");
      - lambda: 'id(gentle_charge_recovery_arm).turn_off();'
""")),
)
assert len(EDITS) == 22 and [e.n for e in EDITS] == list(range(1, 22 + 1))

# 7 exact (before, after) capability-registry pairs (the floor statement of the gentle_charge_transaction record and the new write surface).
CAP_EDITS = (
    Edit(1, 'base lines 2811-2822: Inside the lease the only inverter write is ONE FC16 of ONE word at re',
         _blk(r"""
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
"""),
         _blk(r"""
    read 120 to 185 A in 5 A steps and takes a durable snapshot of O, and only if the Gentle Charge Write Enable
    arm was turned on no more than 60 s earlier (ecco_gentle_arm_window_ms; one arm authorises exactly one START;
    the switch is ALWAYS_OFF at boot and is cleared by the START whatever its outcome).
    Inside the lease the inverter writes are ONE FC16 of ONE word at register 230 (gentle_charge_apply for a
    change, gentle_charge_restore for the exact restore of O) and, only for a genuine suspend (below), ONE FC16 of
    ONE word at the grid-charge source of the one running TOU slot (registers 274 to 279, gentle_charge_stop_source;
    0 = none, 1 = grid; its exact re-tick is the same single word). Register 230 is never written to 0 (whether 0
    stops the charger is unknown); no other register is ever written, in particular not 210, 211, 232, 244 or any
    other word of the TOU table.
    Every change is judged by the pure core (check_request) and a request outside its limits is REFUSED, never
    clamped: 5 A steps; a floor of 120 A (the first-commissioning default and the live minimum; the hard design
    floor in the firmware is 5 A and is reachable only through an explicit staged minimum current that the owner
    sets on the dongle; nothing below 120 A is validated on hardware); a ceiling of min(staged maximum, O,
    register 210 read fresh, the plan ceiling), rounded down to 5 A and never above 185 A; at most 40 A per
    change; at least 10 minutes between ordinary changes; at most 8 ordinary and 3 forced changes per lease; no
    ordinary reduction in the last hour before the plan aim time and no ordinary change within 2 SOC points of
""")),
    Edit(2, 'base lines 2824-2829: GENUINE SUSPEND (offline only): when that answer is already at the flo',
         _blk(r"""
    The dongle itself enforces a grid import limit of 11 kW (a plan value above it is refused, never clamped):
    import above the limit is answered, at the first detecting 15 s tick and from dongle-local data, by a
    decrease of register 230 sized to the excess - never an increase and never below the floor.
    Evidence {original, verified, pending, owned readback} is committed durably BEFORE every write, so a power cut
    can leave register 230 only at one of those values. The lease is bounded in time even when the clock is not
    trusted (the plan window end, at most 5 h 40 min ahead, plus a hold of at most 10 minutes), and an open lease
"""),
         _blk(r"""
    The dongle itself enforces a grid import limit of 11 kW (a plan value above it is refused, never clamped):
    import above the limit is answered, at the first detecting 15 s tick and from dongle-local data, by a
    decrease of register 230 sized to the excess - never an increase and never below the floor.
    GENUINE SUSPEND (offline only): when that answer is already at the floor (or its forced budget is spent) and
    the import is still above the limit for two ticks, the dongle stops the charge through the running TOU slot's
    grid-charge source word: it reads registers 250 to 279 fresh, identifies the running slot itself (the window
    holds now on the trusted clock with a 2 minute margin, the source word is exactly 1, exactly one candidate;
    otherwise nothing is written and the state reads AT_MINIMUM_NOT_SUSPENDED), commits an 8-byte stop record
    durably BEFORE the write, writes 0 over a found 1, rereads, and claims SUSPENDED only when the charge is
    measured off on two legs (battery charge power at most 300 W and an import drop) on 3 ticks within 90 s;
    otherwise the word is written back. At most 3 stop cycles per lease; an automatic resume needs 3 ticks of
    headroom and 300 s of quiet. Every end restores the source first (exact re-tick over a found 0, reread) and
    only then register 230; a source word that is neither 0 nor 1 is never written over; a stop never outlives
    the lease (boot re-ticks or clears the record). The state is published as ecco_gentle_stop_state.
    Evidence {original, verified, pending, owned readback} is committed durably BEFORE every write, so a power cut
    can leave register 230 only at one of those values. The lease is bounded in time even when the clock is not
    trusted (the plan window end, at most 5 h 40 min ahead, plus a hold of at most 10 minutes), and an open lease
""")),
    Edit(3, 'base lines 2846-2851: - text_sensor.ecco_clock_dongle_ecco_gentle_stop_state',
         _blk(r"""
  - text_sensor.ecco_clock_dongle_gentle_charge_ends_at
  - text_sensor.ecco_clock_dongle_gentle_charge_last_reason
  - text_sensor.ecco_clock_dongle_gentle_charge_alert
  - binary_sensor.ecco_clock_dongle_gentle_charge_active
  - binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid
  - binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress
"""),
         _blk(r"""
  - text_sensor.ecco_clock_dongle_gentle_charge_ends_at
  - text_sensor.ecco_clock_dongle_gentle_charge_last_reason
  - text_sensor.ecco_clock_dongle_gentle_charge_alert
  - text_sensor.ecco_clock_dongle_ecco_gentle_stop_state
  - binary_sensor.ecco_clock_dongle_gentle_charge_active
  - binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid
  - binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress
""")),
    Edit(4, 'base lines 2874-2879: - script.gentle_charge_stop_source',
         _blk(r"""
  - script.gentle_charge_clear_verified_marker
  - script.gentle_charge_force_restore
  - script.gentle_charge_accept_current_state
  - script.gentle_charge_note
  - api.gentle_charge_set_plan
  - switch.gentle_charge_write_enable (arm)
"""),
         _blk(r"""
  - script.gentle_charge_clear_verified_marker
  - script.gentle_charge_force_restore
  - script.gentle_charge_accept_current_state
  - script.gentle_charge_stop_source
  - script.gentle_charge_note
  - api.gentle_charge_set_plan
  - switch.gentle_charge_write_enable (arm)
""")),
    Edit(5, 'base lines 2898-2909: gentle_charge_force_restore and gentle_charge_accept_current_state (op',
         _blk(r"""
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
"""),
         _blk(r"""
    ownership read of 230, ONE write_multiple_registers of ONE word at start_address 230, exact reread),
    gentle_charge_restore (ONE exact write of the original from the durable snapshot, exact reread),
    gentle_charge_tick (the 15 s watchdog), gentle_charge_request_end (the owner END, never gated),
    gentle_charge_force_restore and gentle_charge_accept_current_state (operator recovery), and (Phase 3a)
    gentle_charge_stop_source (the genuine suspend: six literal one-word writes at 274 to 279, a durable stop
    record committed before the write, a reread after it). Decision core:
    firmware/include/ecco_gentle_charge.h (kOriginalMinA / kOriginalMaxA / kFloorDefaultA / kHardFloorA / kStepA
    / kSlewA / kDwellS, check_request, write_op, restore_gate, import_protect, protective_floor, pick_running_slot,
    stop_write_op, stop_decide), whose exact Python mirror is
    registry/gentle_charge_model.py. Write surface mechanically confirmed by tools/analyze_write_surface.py and
    pinned in registry/tests/test_write_surface_invariants.py (gentle_charge_apply and gentle_charge_restore are
    two more writers of register 230; gentle_charge_stop_source is the one writer of the source words 274 to 279
    inside a lease; the other claimants of those words keep their own records) and in ecco_core/authority.py
    (feature gentle_charge). Offline evidence only: registry/tests/test_gentle_charge_core.py (shared vectors,
    properties, header mutants) and registry/tests/test_gentle_charge_executor.py (the firmware source executed
    by a simulator against an in-memory inverter, firmware mutants). None of this is hardware evidence.
""")),
    Edit(6, 'base lines 2911-2919: far on the reference installation; nothing below it has been measured)',
         _blk(r"""
  safe_max: 185
  bounds_note: >-
    safe_min 120 A is the first-commissioning floor (ecco_gentle::kFloorDefaultA, the lowest point measured so
    far on the reference installation; nothing below it has been measured). The firmware hard design floor is 60
    A (kHardFloorA), reachable only through an explicit staged Gentle Charge Minimum Current, and is NOT
    validated on hardware. safe_max 185 A is the executor own ceiling (kOriginalMaxA: the original must read 120
    to 185 A and no request exceeds the original): an ECCO operating limit, not an inverter maximum. The absolute
    physical range of register 230 is UNKNOWN; no value in this repository establishes it, and none is invented
    here. The executor only writes values between the effective floor and the original value O, so it can lower
"""),
         _blk(r"""
  safe_max: 185
  bounds_note: >-
    safe_min 120 A is the first-commissioning floor (ecco_gentle::kFloorDefaultA, the lowest point measured so
    far on the reference installation; nothing below it has been measured). The firmware hard design floor is 5
    A (kHardFloorA), reachable only through an explicit staged Gentle Charge Minimum Current (the live minimum
    stays 120 A until the owner lowers it on the dongle), and is NOT validated on hardware. A commanded current
    below 20 A is a trickle that stays under 300 W whatever the charger does, so charging is never judged over
    there. safe_max 185 A is the executor own ceiling (kOriginalMaxA: the original must read 120
    to 185 A and no request exceeds the original): an ECCO operating limit, not an inverter maximum. The absolute
    physical range of register 230 is UNKNOWN; no value in this repository establishes it, and none is invented
    here. The executor only writes values between the effective floor and the original value O, so it can lower
""")),
    Edit(7, 'base lines 2936-2942: minimum (default 120 A) raised by the plan floor, never below 60 A (ec',
         _blk(r"""
      note: >-
        The effective ceiling of a request is min(staged maximum, original O, register 210 read fresh, plan
        ceiling) rounded down to 5 A (ecco_gentle::effective_ceiling) and the effective floor is the staged
        minimum (default 120 A) raised by the plan floor, never below 60 A (ecco_gentle::effective_floor); a
        request outside them is refused, never clamped.
  transaction_limit:
    rule: >-
"""),
         _blk(r"""
      note: >-
        The effective ceiling of a request is min(staged maximum, original O, register 210 read fresh, plan
        ceiling) rounded down to 5 A (ecco_gentle::effective_ceiling) and the effective floor is the staged
        minimum (default 120 A) raised by the plan floor, never below 5 A (ecco_gentle::effective_floor); a
        request outside them is refused, never clamped.
  transaction_limit:
    rule: >-
""")),
)
assert [e.n for e in CAP_EDITS] == list(range(1, len(CAP_EDITS) + 1))


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    k = text.count(find)
    if k != 1:
        raise AssertionError(f"gcs1 scope: {what} must be {state} exactly once, found {k}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def _add(text: str, edits, label: str) -> str:
    out = text
    for e in edits:
        if e.after in out:
            raise AssertionError(f"gcs1 scope: {label} edit {e.n} already present")
        out = _swap(out, e.before, e.after, f"{label} edit {e.n} anchor", "found")
    return out


def _pre(text: str, edits, label: str) -> str:
    out = text
    for e in reversed(edits):
        out = _swap(out, e.after, e.before, f"{label} edit {e.n}", "present")
    for e in edits:
        k = out.count(e.before)
        if k != 1:
            raise AssertionError(f"gcs1 scope: the {label} edit {e.n} anchor must be unique once the edit is removed, found {k}x")
    return out


def add_gcs1_firmware(text: str) -> str:
    """Applies gcs1 to a firmware text that has none of it (generates the change; the suite's round trip)."""
    return _add(text, EDITS, "firmware")


def pre_gcs1_firmware(text: str) -> str:
    """The firmware text with exactly gcs1's edits undone (the exact-match reverter of chain entry gcs1): reproduces the firmware as of gcl2 byte for byte
    (BASE_FW_SHA). Every edit must occur exactly once, in place, else AssertionError."""
    return _pre(text, EDITS, "firmware")


pre_gcs1_firmware.edits = tuple((e.before, e.after) for e in EDITS)   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_gcs1_capabilities(text: str) -> str:
    return _add(text, CAP_EDITS, "capabilities")


def pre_gcs1_capabilities(text: str) -> str:
    """The capability registry with exactly gcs1's edits undone: reproduces the registry as of gcr1 byte for byte (BASE_CAP_SHA)."""
    return _pre(text, CAP_EDITS, "capabilities")


pre_gcs1_capabilities.edits = tuple((e.before, e.after) for e in CAP_EDITS)
