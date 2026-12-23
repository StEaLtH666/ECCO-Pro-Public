"""sup1 (the incoming supply limit in amps, one persisted owner setting; chain entry after ui5e). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML, fifteen exact (before, after) pairs generated from the real diff and round-trip checked (HUNKS below). What they do:
  (a) the persisted global supply_limit_a (restore yes, factory 63 A) with its integrity value supply_limit_check, written last (the pattern of the Dump limits), and two RAM globals (supply_cap_w, supply_limit_valid);
  (b) the validator at the top of the r1_boot script (unreadable, integrity mismatch or out of range: the factory 63 A and INVALID), four new entities (number Supply Limit (A), switch Supply Limit Write Enable, text sensor
      Supply Limit Status, sensor Supply Import Cap W) and the 60 s arm expiry in the existing 5 s interval;
  (c) the live cap (min(), never above the cap) at the lease latch of the 1 s tick facts, at the boot restore, at the plan ingest (an import ceiling above the cap is refused, never clamped) and at the START latch.
The pure headers, their Python mirrors, the simulator and the tests are not chain-pinned (TWO frozen test edits, the persisted-globals pins of test_failback_shadow_evaluator.py and test_supervision_heartbeat_observe_only.py, declared below). The F4 stop, the recovery manager, the lease logic and the Gentle executor are not touched. At the factory value (63 A, 216 V, 2000 W margin) the cap is 11000 W,
exactly the old compile-time limit: today's behaviour is unchanged. No script, interval, durable commit or Modbus operation is added or removed (measured by the seal helper). ZERO Modbus operation is performed by this module; nothing is installed.
The T-008 compile of the firmware must be regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'sup1'

ADDED_FILES = frozenset({
    'registry/tests/_sup1_scope.py',
    'registry/tests/supply_limit_glue_harness.tpl',
    'registry/tests/supply_limit_harness.cpp',
    'registry/tests/test_supply_limit.py',
    'tools/ha_iso/tests/test_dongle_supply_cap.py',
})


def _blk(s: str) -> str:
    """A raw triple-quoted literal that starts on the line after the opening quotes: drops that first newline."""
    assert s.startswith("\n") and s.endswith("\n") and "\r" not in s
    return s[1:]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _swap(text: str, find: str, put: str, what: str, state: str) -> str:
    n = text.count(find)
    if n != 1:
        raise AssertionError(f"{ID} scope: {what} must be {state} exactly once, found {n}x: {find[:70]!r}")
    i = text.index(find)
    return text[:i] + put + text[i + len(find):]


def _revert(text: str, edits: tuple, what: str) -> str:
    out = text
    for k, (before, after) in reversed(list(enumerate(edits))):
        out = _swap(out, after, before, f"{what} edit {k}", "present")
    for k, (before, _after) in enumerate(edits):
        n = out.count(before)
        if n != 1:
            raise AssertionError(f"{ID} scope: {what} anchor {k} must be unique once the edits are removed, found {n}x")
    return out


def _apply(text: str, edits: tuple, what: str) -> str:
    out = text
    for k, (before, after) in enumerate(edits):
        if after in out:
            raise AssertionError(f"{ID} scope: {what} edit {k} is already present")
        out = _swap(out, before, after, f"{what} anchor {k}", "found")
    return out


# ---- (chain-pinned edit) firmware/ecco_clock_dongle_stage3_4_free_power.yaml ----
FIRMWARE_REL = 'firmware/ecco_clock_dongle_stage3_4_free_power.yaml'
FIRMWARE_EDITS = (
    (_blk(r"""
  # valid for ONE raise of a Dump operating limit (it turns itself off after
  # an accepted change or after this window).
  ecco_dump_limits_arm_window_ms: "60000"
  # Gentle Smart Charging: how long, in ms, the "Gentle Charge Write Enable" arm stays valid for ONE START GENTLE CHARGE press (it turns
  # itself off after that press or after this window, so a stale arm - Home Assistant or Wi-Fi lost between the arm and the press - never
  # lingers). Same shape as the Dump limits arm above.
"""),
     _blk(r"""
  # valid for ONE raise of a Dump operating limit (it turns itself off after
  # an accepted change or after this window).
  ecco_dump_limits_arm_window_ms: "60000"
  # Supply limit (the incoming supply in AMPS, ONE persisted owner setting, factory 63 A): how long, in ms, the "Supply Limit Write Enable" arm stays valid for ONE accepted
  # change (it turns itself off after that change or after this window; same shape as the Dump limits arm). Compile-time checked against ecco_r1::kArmWindowMs in r1_boot.
  ecco_supply_limit_arm_window_ms: "60000"
  # Supply limit: supply_limit_check's factory value, i.e. the integrity value of the factory setting (63 A): 63 * 1000003 + 12345. Compile-time checked against
  # ecco_r1::supply_limit_check(ecco_r1::kSupplyLimitFactoryA) in r1_boot.
  ecco_supply_limit_default_check: "63012534"
  # Gentle Smart Charging: how long, in ms, the "Gentle Charge Write Enable" arm stays valid for ONE START GENTLE CHARGE press (it turns
  # itself off after that press or after this window, so a stale arm - Home Assistant or Wi-Fi lost between the arm and the press - never
  # lingers). Same shape as the Dump limits arm above.
""")),
    (_blk(r"""
              p.request_a = (uint16_t) request_current_a;
              p.seq = (uint32_t) plan_seq;
              p.import_ceiling_w = (uint32_t) import_ceiling_w;
              p.time_trusted = tt;
              p.now_epoch = tt ? (uint32_t) id(ntp_time).now().timestamp : 0u;
              p.last_seq = id(gentle_plan_have) ? id(gentle_plan_seq) : 0u;
"""),
     _blk(r"""
              p.request_a = (uint16_t) request_current_a;
              p.seq = (uint32_t) plan_seq;
              p.import_ceiling_w = (uint32_t) import_ceiling_w;
              p.supply_cap_w = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));  // a plan ceiling above the LIVE cap of the supply limit is refused by plan_check (R_PLAN_BAD_IMPORT), never clamped
              p.time_trusted = tt;
              p.now_epoch = tt ? (uint32_t) id(ntp_time).now().timestamp : 0u;
              p.last_seq = id(gentle_plan_have) ? id(gentle_plan_seq) : 0u;
""")),
    (_blk(r"""
  # dump_target_export_power is the fixed, user-requested TARGET NET GRID
  # EXPORT for the lease (what "Dump to Grid Export Power" now means) - it
  # never changes once latched at START.
  # fcp1 (2026-10-13): the Dump operating limits, PERSISTED on the dongle
  # (ESPHome preferences / NVS) so they are enforced without Home Assistant.
  # dump_op_ceiling_w: the Dump to Grid Power Ceiling, W AC - the highest TOU
"""),
     _blk(r"""
  # dump_target_export_power is the fixed, user-requested TARGET NET GRID
  # EXPORT for the lease (what "Dump to Grid Export Power" now means) - it
  # never changes once latched at START.
  # Supply limit (21 Dec 2026): the incoming supply limit in AMPS, ONE persisted owner setting on the dongle (ESPHome preferences / NVS), so the owner's upgrade from a
  # 63 A to a 100 A supply (or an inverter change) needs no new firmware. supply_limit_a: the setting (25..100 A, factory 63). supply_limit_check: an integrity value written
  # with it, LAST (ecco_r1::supply_limit_check); a mismatch at boot (an incomplete or corrupt save) leaves the setting INVALID. Written ONLY by the number entity's validated
  # set_action. RAM state decided at boot and by each accepted change: supply_limit_valid, and supply_cap_w, the import CAP in force, ecco_r1::live_cap_w(): the cap of the
  # stored setting while it is VALID, the FACTORY 63 A cap (11,000 W) otherwise. The cap only BOUNDS the import ceiling (min(), see ecco_r1::ceiling_in_force_w): the DEFAULT
  # operating ceiling stays 11,000 W at every gate even after a raise. supply_limit_arm_ms: when the write enable was turned on.
  - id: supply_limit_a
    type: int
    restore_value: yes
    initial_value: '63'
  - id: supply_limit_check
    type: uint32_t
    restore_value: yes
    initial_value: '${ecco_supply_limit_default_check}'
  - id: supply_limit_valid
    type: bool
    restore_value: no
    initial_value: 'false'
  - id: supply_cap_w
    type: int
    restore_value: no
    initial_value: '11000'
  - id: supply_limit_arm_ms
    type: uint32_t
    restore_value: no
    initial_value: '0'
  # fcp1 (2026-10-13): the Dump operating limits, PERSISTED on the dongle
  # (ESPHome preferences / NVS) so they are enforced without Home Assistant.
  # dump_op_ceiling_w: the Dump to Grid Power Ceiling, W AC - the highest TOU
""")),
    (_blk(r"""
          id(dump_limits_status).publish_state(msg);
          id(dump_max_export_number).publish_state((float) req);

  - platform: template
    name: "Dump to Grid Duration"
    id: dump_duration_minutes
"""),
     _blk(r"""
          id(dump_limits_status).publish_state(msg);
          id(dump_max_export_number).publish_state((float) req);

  # Supply limit (21 Dec 2026): the incoming supply limit in AMPS. The value lives in the persisted global supply_limit_a; this entity displays it and validates a change
  # request. A REDUCTION of a valid setting is always accepted (also during a lease) and lowers an open Gentle lease's latched ceiling at once. A RAISE (or leaving INVALID) needs
  # the "Supply Limit Write Enable" arm (ecco_supply_limit_arm_window_ms, one change) AND nothing open: no Gentle, Free Power or Dump lease, no register 244 snapshot, no
  # active flag, no owed stop record. A refused request changes nothing and says why in "Supply Limit Status". The decision itself is the pure ecco_r1::supply_limit_decide.
  # No Modbus I/O here.
  - platform: template
    name: "Supply Limit"
    id: supply_limit_number
    min_value: 25
    max_value: 100
    step: 1
    mode: box
    unit_of_measurement: "A"
    icon: "mdi:transmission-tower"
    update_interval: 10s
    lambda: |-
      return (float) id(supply_limit_a);
    set_action:
      - lambda: |-
          // NaN (and anything that no integer can hold) is refused before any conversion (lroundf(NaN) is undefined).
          const bool is_num = !std::isnan(x) && std::fabs(x) < 100000.0f;
          const int req = is_num ? (int) lroundf(x) : -1;
          const int cur = id(supply_limit_a);
          const bool was_valid = id(supply_limit_valid);
          ecco_r1::R1Runtime &srt = ecco_r1::r1_rt();
          const bool idle = !id(gentle_active_persisted) && !id(gentle_snapshot_valid) && !id(gentle_operation_in_progress) && !id(gentle_recovery_metadata_corrupt) &&
                            id(gentle_marker_state) == ecco_durable::MARKER_CLEAR && id(gentle_stop_rec_state) == ecco_gentle::STR_NONE && !id(gentle_restore_requested) &&
                            !id(gentle_operator_needed) &&
                            !id(free_power_active_persisted) && !id(free_power_snapshot_valid) && !id(free_power_operation_in_progress) && !id(free_power_recovery_metadata_corrupt) &&
                            !id(free_power_restore_requested) && !id(free_power_recovery_force_in_progress) && !id(free_power_recovery_accept_in_progress) &&
                            !id(dump_active_persisted) && !id(dump_snapshot_valid) && !id(dump_operation_in_progress) && !id(dump_recovery_metadata_corrupt) &&
                            !id(reg244_snapshot_valid) && !id(reg244_apply_in_progress) && !id(reg244_recovery_metadata_corrupt) && !id(correction_in_progress) &&
                            !ecco_r1::r1_facts().obligation_open && !ecco_r1::urm_latch(srt.urm) && srt.planned.state != ecco_r1::PSS_OWED;
          const bool armed = id(supply_limit_arm).state && (uint32_t) (millis() - id(supply_limit_arm_ms)) <= ${ecco_supply_limit_arm_window_ms}UL;
          const uint8_t why = ecco_r1::supply_limit_decide(is_num, req, cur, was_valid, armed, idle);
          char msg[200];
          if (why != ecco_r1::kSupplyRefuseNone) {
            const char* r = why == ecco_r1::kSupplyRefuseRange ? "outside the allowed range (25 to 100 A, whole amps)" :
                            why == ecco_r1::kSupplyRefuseNotArmed ? "arm Supply Limit Write Enable first" :
                                                                    "a raise is only accepted while no lease, snapshot or owed stop is open";
            snprintf(msg, sizeof(msg), "REFUSED - supply limit %d A: %s; kept %d A (%s, import cap %d W, operating ceiling %d W)", req, r, cur,
                     was_valid ? "VALID" : "INVALID, the factory 63 A applies", (int) id(supply_cap_w), (int) ecco_r1::ceiling_in_force_w(0, id(supply_cap_w)));
            id(supply_limit_status).publish_state(msg);
            id(supply_limit_number).publish_state((float) cur);
            return;
          }
          id(supply_limit_a) = req;
          id(supply_limit_check) = ecco_r1::supply_limit_check(req);
          if (req > cur || !was_valid) id(supply_limit_arm).turn_off();
          // IMMEDIATE, CHECKED persistence (the Dump limits pattern): the setting is queued, the integrity value LAST (the ESP32 backend writes its queue in order), and both are
          // flushed before anything is reported. An unchanged value is skipped (no flash write). A flush cut short leaves a value that disagrees with the integrity value it was
          // saved under: INVALID at boot (the factory 63 A), never the old value silently. A failed flush leaves the setting INVALID now (the factory 63 A cap).
          supply_limit_a->update();
          supply_limit_check->update();
          const bool saved = global_preferences->sync();
          id(supply_limit_valid) = saved;
          id(supply_cap_w) = ecco_r1::live_cap_w(saved, req);
          // A reduction during a lease lowers that lease's latched ceiling at once; nothing here ever raises it.
          if ((int32_t) id(gentle_import_ceiling_w) > id(supply_cap_w)) id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));
          const int op = ecco_r1::ceiling_in_force_w(0, id(supply_cap_w));
          if (!saved) {
            snprintf(msg, sizeof(msg), "INVALID - supply limit %d A could NOT be saved to flash (a power cut could restore the previous value); the factory %u A applies (import cap %d W, operating ceiling %d W); set it again",
                     req, (unsigned) ecco_r1::kSupplyLimitFactoryA, (int) id(supply_cap_w), op);
          } else {
            snprintf(msg, sizeof(msg), "VALID - supply limit %d A (was %d A), import cap %d W, operating ceiling %d W", req, cur, (int) id(supply_cap_w), op);
          }
          id(supply_limit_status).publish_state(msg);
          id(supply_limit_number).publish_state((float) req);

  - platform: template
    name: "Dump to Grid Duration"
    id: dump_duration_minutes
""")),
    (_blk(r"""
    icon: "mdi:shield-key-outline"
    turn_on_action:
      - lambda: 'id(dump_limits_arm_ms) = millis();'

  # Gentle Smart Charging: the arm for STARTING a lease. Writes nothing by itself and is turned off by the START (success or
  # rejection). restore_mode ALWAYS_OFF: never armed after a reboot. It is also TIME-BOUND (same shape as the Dump limits arm above):
"""),
     _blk(r"""
    icon: "mdi:shield-key-outline"
    turn_on_action:
      - lambda: 'id(dump_limits_arm_ms) = millis();'

  # Supply limit (21 Dec 2026): the arm for RAISING the supply limit (or re-setting it after INVALID). One accepted change per arm, within ecco_supply_limit_arm_window_ms (the
  # 5 s interval turns an expired arm off); never needed to LOWER the limit. restore_mode ALWAYS_OFF: never armed after a reboot. Writes nothing to the inverter.
  - platform: template
    name: "Supply Limit Write Enable"
    id: supply_limit_arm
    optimistic: true
    restore_mode: ALWAYS_OFF
    icon: "mdi:shield-key-outline"
    turn_on_action:
      - lambda: 'id(supply_limit_arm_ms) = millis();'

  # Gentle Smart Charging: the arm for STARTING a lease. Writes nothing by itself and is turned off by the START (success or
  # rejection). restore_mode ALWAYS_OFF: never armed after a reboot. It is also TIME-BOUND (same shape as the Dump limits arm above):
""")),
    (_blk(r"""
  - platform: template
    name: "Dump Power Limits Status"
    id: dump_limits_status
    update_interval: never
    icon: "mdi:shield-check-outline"

"""),
     _blk(r"""
  - platform: template
    name: "Dump Power Limits Status"
    id: dump_limits_status
    update_interval: never
    icon: "mdi:shield-check-outline"

  # Supply limit (21 Dec 2026): VALID / INVALID state of the persisted supply limit (amps), the import cap and the default operating ceiling in W, and the outcome of the
  # last change request (published on boot and on each request).
  - platform: template
    name: "Supply Limit Status"
    id: supply_limit_status
    update_interval: never
    icon: "mdi:shield-check-outline"

""")),
    (_blk(r"""
    lambda: |-
      if (id(gentle_plan_last_ms) == 0) return NAN;
      return (float) ((uint32_t) (millis() - id(gentle_plan_last_ms)) / 1000u);

  - platform: template
    name: "Gentle Charge Import Ceiling In Force"
"""),
     _blk(r"""
    lambda: |-
      if (id(gentle_plan_last_ms) == 0) return NAN;
      return (float) ((uint32_t) (millis() - id(gentle_plan_last_ms)) / 1000u);

  # Supply limit (21 Dec 2026): the import CAP in force, in W (the cap of the stored supply limit while it is VALID, the factory 63 A cap of 11,000 W otherwise), so Home
  # Assistant can follow the setting later. Read only. The default operating ceiling is NOT this value: it stays 11,000 W (see "Supply Limit Status").
  - platform: template
    name: "Supply Import Cap W"
    id: supply_import_cap_sensor
    unit_of_measurement: "W"
    accuracy_decimals: 0
    update_interval: 10s
    entity_category: diagnostic
    lambda: |-
      return (float) id(supply_cap_w);

  - platform: template
    name: "Gentle Charge Import Ceiling In Force"
""")),
    (_blk(r"""
                id(gentle_latched_window_end) = id(gentle_plan_window_end);
                id(gentle_max_a) = (uint16_t) lroundf(id(gentle_charge_max_current_a).state);
                id(gentle_floor_a) = (uint16_t) lroundf(id(gentle_charge_min_current_a).state);
                id(gentle_import_ceiling_w) = ecco_gentle::import_ceiling_latch(id(gentle_plan_import_w));
                id(gentle_changes) = 0;
                id(gentle_ordinary_writes) = 0;
                id(gentle_forced_writes) = 0;
"""),
     _blk(r"""
                id(gentle_latched_window_end) = id(gentle_plan_window_end);
                id(gentle_max_a) = (uint16_t) lroundf(id(gentle_charge_max_current_a).state);
                id(gentle_floor_a) = (uint16_t) lroundf(id(gentle_charge_min_current_a).state);
                id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::ceiling_in_force_w((int32_t) ecco_gentle::import_ceiling_latch(id(gentle_plan_import_w)), id(supply_cap_w));  // min(plan latch or the 11,000 W default, live cap of the supply limit)
                id(gentle_changes) = 0;
                id(gentle_ordinary_writes) = 0;
                id(gentle_forced_writes) = 0;
""")),
    (_blk(r"""
  - id: r1_boot
    mode: single
    then:
      - lambda: |-
          ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          f.now_ms = millis();
          ecco_r1::R1BootIn b;
"""),
     _blk(r"""
  - id: r1_boot
    mode: single
    then:
      - lambda: |-
          // Supply limit (21 Dec 2026): validate the PERSISTED incoming supply limit (amps) BEFORE anything below can use the import cap (the lease restore, the facts, the plan and START latches). It runs here,
          // not in on_boot: the R1 code (the pure ecco_r1 functions) is only ever named from the first 1 s tick on (the legacy fallback harness transpiles every on_boot lambda and cannot model it), and
          // until this runs the cap is the RAM initial value, the FACTORY 63 A cap of 11,000 W with the setting INVALID: the same fail-safe as an unreadable stored value. A value that is out of range
          // or fails the integrity check (an incomplete or corrupt save) leaves the setting INVALID: the dongle uses the FACTORY 63 A (an 11,000 W cap), exactly today's behaviour, and says so in
          // "Supply Limit Status". Nothing is ever silently replaced by a larger value. The cap only ever BOUNDS the import ceiling; it never writes to the inverter.
          // Supply limit: the factory integrity value and the arm window are the contract header's, and 63 A is today's 11,000 W (compile-time cross-checks of the substitutions and of the two headers).
          {
            static_assert(${ecco_supply_limit_default_check}u == ecco_r1::supply_limit_check(ecco_r1::kSupplyLimitFactoryA),
                          "supply limit: ecco_supply_limit_default_check must be the integrity value of the factory 63 A setting");
            static_assert(${ecco_supply_limit_arm_window_ms}UL == ecco_r1::kArmWindowMs,
                          "supply limit: the write enable expires after the contract's 60 s arm window");
            static_assert((uint32_t) ecco_r1::supply_cap_w(ecco_r1::kSupplyLimitFactoryA) == ecco_gentle::kImportCeilingDefaultW &&
                              (uint32_t) ecco_r1::kImportCeilingMaxW == ecco_gentle::kImportCeilingMaxW &&
                              (uint32_t) ecco_r1::kImportCeilingDefaultW == ecco_gentle::kImportCeilingDefaultW &&
                              (uint32_t) ecco_r1::kImportCeilingFloorW == ecco_gentle::kImportCeilingMinW &&
                              (uint32_t) ecco_r1::kSupplyMinVoltageV == ecco_gentle::kSupplyMinVoltageV &&
                              (uint32_t) ecco_r1::kSupplyMarginW == ecco_gentle::kSupplyMarginW &&
                              ecco_r1::kSupplyLimitFactoryA == ecco_gentle::kSupplyFuseFactoryA &&
                              ecco_r1::kSupplyLimitHardMaxA == ecco_gentle::kSupplyFuseHardMaxA,
                          "supply limit: the contract header and the Gentle header agree on the envelope, the default, the plan minimum, the voltage, the margin and the 63 A / 100 A bounds");
            const int amps = id(supply_limit_a);
            const uint8_t defect = ecco_r1::supply_limit_defect(amps, id(supply_limit_check));
            id(supply_limit_valid) = (defect == ecco_r1::kSupplyLimitOk);
            id(supply_cap_w) = ecco_r1::live_cap_w(id(supply_limit_valid), amps);
            if ((int32_t) id(gentle_import_ceiling_w) > id(supply_cap_w)) id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));  // the boot default of the latch never exceeds the live cap
            const int op = ecco_r1::ceiling_in_force_w(0, id(supply_cap_w));
            char msg[200];
            if (defect == ecco_r1::kSupplyLimitOk) {
              snprintf(msg, sizeof(msg), "VALID - supply limit %d A, import cap %d W, operating ceiling %d W", amps, (int) id(supply_cap_w), op);
            } else {
              const char* r = defect == ecco_r1::kSupplyLimitDefectRange ? "stored supply limit out of range" : "integrity check failed (incomplete or corrupt save)";
              snprintf(msg, sizeof(msg), "INVALID - %s; the factory %u A applies (import cap %d W, operating ceiling %d W); set the supply limit again (arm, idle)",
                       r, (unsigned) ecco_r1::kSupplyLimitFactoryA, (int) id(supply_cap_w), op);
            }
            id(supply_limit_status).publish_state(msg);
          }
          ecco_r1::R1Runtime &rt = ecco_r1::r1_rt();
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          f.now_ms = millis();
          ecco_r1::R1BootIn b;
""")),
    (_blk(r"""
          const uint8_t lease_load = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagLeaseV2), lb);
          ecco_r1::r1_lease_set_loaded(ecco_r1::r1_lease_cache(), lease_load, lb);
          {
            const uint32_t restored = ecco_r1::lease_restore_ceiling(lease_load, ecco_r1::r1_lease_cache().rec, id(gentle_snapshot_valid) && !id(gentle_recovery_metadata_corrupt), id(gentle_orig_a));
            if (restored != 0) id(gentle_import_ceiling_w) = restored;
          }
          // the lease and snapshot flags were loaded by the on_boot steps (this script runs from the first 1 s tick, after them)
          const bool r1_stop_owed = id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;  // an owed stopped source is an open obligation (D4c)
"""),
     _blk(r"""
          const uint8_t lease_load = (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagLeaseV2), lb);
          ecco_r1::r1_lease_set_loaded(ecco_r1::r1_lease_cache(), lease_load, lb);
          {
            const uint32_t restored = ecco_r1::lease_restore_ceiling(lease_load, ecco_r1::r1_lease_cache().rec, id(gentle_snapshot_valid) && !id(gentle_recovery_metadata_corrupt), id(gentle_orig_a), (uint32_t) id(supply_cap_w));
            if (restored != 0) id(gentle_import_ceiling_w) = restored;
            id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::ceiling_in_force_w((int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));  // never above the live cap of the supply limit (restore or boot default)
          }
          // the lease and snapshot flags were loaded by the on_boot steps (this script runs from the first 1 s tick, after them)
          const bool r1_stop_owed = id(gentle_stop_rec_state) != ecco_gentle::STR_NONE;  // an owed stopped source is an open obligation (D4c)
""")),
    (_blk(r"""
                                      (id(free_power_snapshot_valid) || id(free_power_active_persisted) ? ecco_r1::kFeatureFreePower : 0) |
                                      (id(dump_snapshot_valid) || id(dump_active_persisted) ? ecco_r1::kFeatureDump : 0) |
                                      (id(reg244_snapshot_valid) ? ecco_r1::kFeatureReg244 : 0));
          f.ceiling_latched_w = (id(gentle_snapshot_valid) || id(gentle_active_persisted) || r1_stop_owed) ? (int32_t) id(gentle_import_ceiling_w) : 0;  // the episode a boot opens records THIS ceiling
          ecco_r1::r1_boot(rt, f, b);
          ESP_LOGI("ecco_r1", "R1 runtime booted: record load %u, mode %s, latch %s", (unsigned) b.rec_load, ecco_r1::urm_mode_text(rt.urm.mode), ecco_r1::urm_latch(rt.urm) ? "SET" : "clear");

"""),
     _blk(r"""
                                      (id(free_power_snapshot_valid) || id(free_power_active_persisted) ? ecco_r1::kFeatureFreePower : 0) |
                                      (id(dump_snapshot_valid) || id(dump_active_persisted) ? ecco_r1::kFeatureDump : 0) |
                                      (id(reg244_snapshot_valid) ? ecco_r1::kFeatureReg244 : 0));
          f.ceiling_latched_w = ecco_r1::ceiling_fact_w(id(gentle_snapshot_valid) || id(gentle_active_persisted) || r1_stop_owed, (int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));  // the episode a boot opens records THIS ceiling, bounded by the live cap of the supply limit
          ecco_r1::r1_boot(rt, f, b);
          ESP_LOGI("ecco_r1", "R1 runtime booted: record load %u, mode %s, latch %s", (unsigned) b.rec_load, ecco_r1::urm_mode_text(rt.urm.mode), ecco_r1::urm_latch(rt.urm) ? "SET" : "clear");

""")),
    (_blk(r"""
          in.forced = id(gentle_forced_writes);
          in.changes = id(gentle_changes);
          in.ceiling_w = id(gentle_import_ceiling_w);
          in.bound_s = (id(gentle_start_epoch) != 0 && id(gentle_end_epoch) > id(gentle_start_epoch)) ? (uint32_t) (id(gentle_end_epoch) - id(gentle_start_epoch)) : 0u;  // the length of the lease window (informational)
          in.end_epoch = id(gentle_end_epoch);
          in.start_epoch = id(gentle_start_epoch);
"""),
     _blk(r"""
          in.forced = id(gentle_forced_writes);
          in.changes = id(gentle_changes);
          in.ceiling_w = id(gentle_import_ceiling_w);
          in.cap_w = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));  // the live cap of the supply limit bounds what the sidecar stores
          in.bound_s = (id(gentle_start_epoch) != 0 && id(gentle_end_epoch) > id(gentle_start_epoch)) ? (uint32_t) (id(gentle_end_epoch) - id(gentle_start_epoch)) : 0u;  // the length of the lease window (informational)
          in.end_epoch = id(gentle_end_epoch);
          in.start_epoch = id(gentle_start_epoch);
""")),
    (_blk(r"""
              (uint32_t) (millis() - id(dump_limits_arm_ms)) > ${ecco_dump_limits_arm_window_ms}UL) {
            id(dump_limits_arm).turn_off();
          }
          // Gentle Smart Charging: the START write enable expires the same way (a stale arm never lingers; writes nothing to the inverter).
          if (id(gentle_charge_write_enable).state &&
              (uint32_t) (millis() - id(gentle_arm_ms)) > ${ecco_gentle_arm_window_ms}UL) {
"""),
     _blk(r"""
              (uint32_t) (millis() - id(dump_limits_arm_ms)) > ${ecco_dump_limits_arm_window_ms}UL) {
            id(dump_limits_arm).turn_off();
          }
          // Supply limit: the write enable expires the same way (a stale arm never authorises a later raise).
          if (id(supply_limit_arm).state &&
              (uint32_t) (millis() - id(supply_limit_arm_ms)) > ${ecco_supply_limit_arm_window_ms}UL) {
            id(supply_limit_arm).turn_off();
          }
          // Gentle Smart Charging: the START write enable expires the same way (a stale arm never lingers; writes nothing to the inverter).
          if (id(gentle_charge_write_enable).state &&
              (uint32_t) (millis() - id(gentle_arm_ms)) > ${ecco_gentle_arm_window_ms}UL) {
""")),
    (_blk(r"""
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          uint32_t ms = millis();
          f.now_ms = ms;
          // the runtime is booted by the script r1_boot from the first tick (the stored records are read there, not in on_boot); until then nothing else happens
          if (!rt.booted) {
            id(r1_boot).execute();
"""),
     _blk(r"""
          ecco_r1::R1Facts &f = ecco_r1::r1_facts();
          uint32_t ms = millis();
          f.now_ms = ms;
          // supply limit: the Gentle latch is never above the live cap, every second (the lease tick, the START and END paths read the global directly; this is the standing bound behind the
          // START latch, the reduction of the setting and the boot restore, whatever order they ran in)
          if ((int32_t) id(gentle_import_ceiling_w) > ecco_r1::bounded_cap_w(id(supply_cap_w))) id(gentle_import_ceiling_w) = (uint32_t) ecco_r1::bounded_cap_w(id(supply_cap_w));
          // the runtime is booted by the script r1_boot from the first tick (the stored records are read there, not in on_boot); until then nothing else happens
          if (!rt.booted) {
            id(r1_boot).execute();
""")),
    (_blk(r"""
          f.obligation_open = gentle_open || fp_open || dump_open || r244_open;
          f.feature_mask = (uint8_t) ((gentle_open ? ecco_r1::kFeatureGentle : 0) | (fp_open ? ecco_r1::kFeatureFreePower : 0) | (dump_open ? ecco_r1::kFeatureDump : 0) |
                                      (r244_open ? ecco_r1::kFeatureReg244 : 0));
          f.ceiling_latched_w = gentle_open ? (int32_t) id(gentle_import_ceiling_w) : 0;
          bool mean_ok = false;
          int32_t mean = ecco_r1::r1_ct_mean30(rt, ms, &mean_ok);
          f.import_latest_w = rt.ct.have ? rt.ct.last_w : 0;
"""),
     _blk(r"""
          f.obligation_open = gentle_open || fp_open || dump_open || r244_open;
          f.feature_mask = (uint8_t) ((gentle_open ? ecco_r1::kFeatureGentle : 0) | (fp_open ? ecco_r1::kFeatureFreePower : 0) | (dump_open ? ecco_r1::kFeatureDump : 0) |
                                      (r244_open ? ecco_r1::kFeatureReg244 : 0));
          f.ceiling_latched_w = ecco_r1::ceiling_fact_w(gentle_open, (int32_t) id(gentle_import_ceiling_w), id(supply_cap_w));  // min(lease latch or the 11,000 W default, live cap of the supply limit), never 0 while a lease is open
          bool mean_ok = false;
          int32_t mean = ecco_r1::r1_ct_mean30(rt, ms, &mean_ok);
          f.import_latest_w = rt.ct.have ? rt.ct.last_w : 0;
""")),
    )


def pre_sup1_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly sup1's edits undone (a reverter of chain entry sup1): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_sup1_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_sup1_firmware,
}

# ---- (PEX frozen edit) registry/tests/test_failback_shadow_evaluator.py ----
# Z6 (RAM only) pins the exact set of persisted (restore_value: yes) globals; sup1 persists exactly two more, the supply limit in amps and its integrity value (the Dump limits pattern).
EVALTEST_REL = 'registry/tests/test_failback_shadow_evaluator.py'
EVALTEST_EDITS = (
    (_blk(r"""
    if yes != sorted(["reg244_last_applied_valid", "reg244_last_applied_value", "dump_op_ceiling_w", "dump_max_export_w",
                      "dump_limits_cap_w", "dump_limits_check", "dump_owed_stop_soc_rec"]):
"""),
     _blk(r"""
    # sup1: + the two persisted supply limit globals (the owner's incoming supply limit in amps and its integrity value; sup1's, not the shadow's)
    if yes != sorted(["reg244_last_applied_valid", "reg244_last_applied_value", "dump_op_ceiling_w", "dump_max_export_w",
                      "dump_limits_cap_w", "dump_limits_check", "dump_owed_stop_soc_rec", "supply_limit_a", "supply_limit_check"]):
""")),
)


def pre_sup1_evaltest(text: str) -> str:
    """registry/tests/test_failback_shadow_evaluator.py with exactly sup1's edits undone (a frozen reverter of chain entry sup1, PEX): its text as of the entry before."""
    return _revert(text, EVALTEST_EDITS, EVALTEST_REL)


pre_sup1_evaltest.edits = EVALTEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


# ---- (PEX frozen edit) registry/tests/test_supervision_heartbeat_observe_only.py ----
# The same pin in the supervision suite: the exact set of persisted (restore_value: yes) globals names sup1's two more.
SUPTEST_REL = 'registry/tests/test_supervision_heartbeat_observe_only.py'
SUPTEST_EDITS = (
    (_blk(r"""
    # fcp2 (final rework): + the persisted Stop SOC of an owed Dump restore - fcp2's, not supervision's.
    check("restore_value: yes globals are unchanged by supervision (exactly the 2 pre-existing reg244 drift guards, plus fcp1's "
          "4 persisted Dump operating limits and fcp2's persisted Dump Stop SOC record)",
          sorted(g["id"] for g in FW["globals"] if g.get("restore_value") in (True, "yes"))
          == sorted(["reg244_last_applied_valid", "reg244_last_applied_value", "dump_op_ceiling_w", "dump_max_export_w",
                     "dump_limits_cap_w", "dump_limits_check", "dump_owed_stop_soc_rec"]))
"""),
     _blk(r"""
    # fcp2 (final rework): + the persisted Stop SOC of an owed Dump restore - fcp2's, not supervision's.
    # sup1: + the two persisted supply limit globals (the incoming supply limit in amps and its integrity value) - sup1's, not supervision's.
    check("restore_value: yes globals are unchanged by supervision (exactly the 2 pre-existing reg244 drift guards, plus fcp1's "
          "4 persisted Dump operating limits, fcp2's persisted Dump Stop SOC record and sup1's 2 persisted supply limit globals)",
          sorted(g["id"] for g in FW["globals"] if g.get("restore_value") in (True, "yes"))
          == sorted(["reg244_last_applied_valid", "reg244_last_applied_value", "dump_op_ceiling_w", "dump_max_export_w",
                     "dump_limits_cap_w", "dump_limits_check", "dump_owed_stop_soc_rec", "supply_limit_a", "supply_limit_check"]))
""")),
)


def pre_sup1_suptest(text: str) -> str:
    """registry/tests/test_supervision_heartbeat_observe_only.py with exactly sup1's edits undone (a frozen reverter of chain entry sup1, PEX): its text as of the entry before."""
    return _revert(text, SUPTEST_EDITS, SUPTEST_REL)


pre_sup1_suptest.edits = SUPTEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    EVALTEST_REL: pre_sup1_evaltest,
    SUPTEST_REL: pre_sup1_suptest,
}
