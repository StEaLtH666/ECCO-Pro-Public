"""fixfw1 (the release-candidate review fixes of the firmware lane, round 1; chain entry after int2). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML (registry/tests/_scope_chain.py FIRMWARE), exact (before, after) pairs generated from the real diff and round-trip checked:
  WS-01 (BLOCKER): the six TOU editor apply scripts and both register 244 scripts refuse under the R1 recovery latch, a pending F4, an owed planned stop and an open recovery record
        (ecco_r1::r1_editor_blocked, contract FW-021);
  F-01 / WS-04: the Free Power START check is sized to the overlay (ecco_r1::r1_fp_start_safe_a);
  WS-06: the Free Power Force restore gate takes the register 230 value the review read when it is below the overlay (ecco_r1::r1_gate_live_a);
  F-08 / RN-03: a reviewed profile candidate is made not saveable while a lease, an owed planned stop, an open record or the latch exists (ecco_r1::r1_save_blocked);
  F-14: a verified Profile V2 commit clears DURABLE_LOST (ecco_r1::r1_durable_restored);
  F-06: the R1 pump binds every Modbus reply to the operation that waits for it (ecco_r1::R1IoWait: shape, order and exact count; the wait is 7000 ms).
No global, script, sensor, interval, durable commit or Modbus operation is added or removed: every metric of the chain is unchanged (the deltas are empty). ZERO Modbus operation is performed
by this module; nothing is installed. The T-008 compile of the firmware must be regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'fixfw1'

ADDED_FILES = frozenset({
    'registry/tests/_fixfw1_scope.py',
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
                id(manual_config_write_enable).state &&
                id(manual_slot1_staging_loaded) &&
"""),
     _blk(r"""
                id(manual_config_write_enable).state &&
                id(manual_slot1_staging_loaded) &&
                // WS-01 (contract FW-021): the firmware refuses a TOU editor apply while the R1 recovery latch is set, F4 is pending or unconfirmed, a planned stop is owed or a recovery record is open (the leases are refused by the terms below)
                !ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&
""")),
    (_blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot2_staging_loaded) &&
"""),
     _blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot2_staging_loaded) &&
                     !ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&  // WS-01: see apply_manual_slot1
""")),
    (_blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot3_staging_loaded) &&
"""),
     _blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot3_staging_loaded) &&
                     !ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&  // WS-01: see apply_manual_slot1
""")),
    (_blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot4_staging_loaded) &&
"""),
     _blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot4_staging_loaded) &&
                     !ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&  // WS-01: see apply_manual_slot1
""")),
    (_blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot5_staging_loaded) &&
"""),
     _blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot5_staging_loaded) &&
                     !ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&  // WS-01: see apply_manual_slot1
""")),
    (_blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot6_staging_loaded) &&
"""),
     _blk(r"""
              return id(manual_config_write_enable).state &&
                     id(manual_slot6_staging_loaded) &&
                     !ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&  // WS-01: see apply_manual_slot1
""")),
    (_blk(r"""
                id(manual_config_write_enable).state &&
                id(reg244_staging_loaded) &&
"""),
     _blk(r"""
                id(manual_config_write_enable).state &&
                id(reg244_staging_loaded) &&
                // WS-01 (FW-021): the register 244 harness is refused under the R1 latch, a pending F4, an owed planned stop and an open recovery record: its apply or its restore could put register 244 back
                // to 0 (export allowed) after the recovery manager set it to 2
                !ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&
""")),
    (_blk(r"""
                id(manual_config_write_enable).state &&
                id(reg244_snapshot_valid) &&
                !id(reg244_recovery_metadata_corrupt) &&
"""),
     _blk(r"""
                id(manual_config_write_enable).state &&
                id(reg244_snapshot_valid) &&
                !id(reg244_recovery_metadata_corrupt) &&
                !ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&  // WS-01: see apply_reg244_settings
""")),
    (_blk(r"""
          id(r1_start_refusal) = 0;
          if (id(free_power_write_enable).state) {
            ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
            r1f.now_ms = millis();
            ecco_r1::StartOut r1o = ecco_r1::r1_start_check(ecco_r1::r1_rt(), r1f, false, ecco_r1::r1_start_safe_a(ecco_r1::r1_rt(), r1f), false);
"""),
     _blk(r"""
          id(r1_start_refusal) = 0;
          if (id(free_power_write_enable).state) {
            ecco_r1::R1Facts &r1f = ecco_r1::r1_facts();
            r1f.now_ms = millis();
            // F-01 / WS-04: the check is sized to the OVERLAY this START writes (Grid on all six slots, the slot powers up to the requested watts, register 230 up to the current below): refused unless the house import
            // plus the charge the overlay can add plus the 500 W margin fits under the latched ceiling and 11,000 W (the generic "some headroom exists" test let a START through up to about 10.2 kW of house load)
            ecco_r1::StartOut r1o = ecco_r1::r1_start_check(ecco_r1::r1_rt(), r1f, false,
                                                             ecco_r1::r1_fp_start_safe_a(ecco_r1::r1_rt(), r1f, ecco_r1::r1_fp_start_w(id(free_power_max_power).state),
                                                                                         ecco_r1::r1_fp_start_amps(id(free_power_max_power).state, id(ecco_battery_voltage).state)), false);
""")),
    (_blk(r"""
                ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_restore_gate(ecco_r1::r1_rt(), r1f, id(free_power_target_reg230), id(free_power_snapshot_reg230), id(free_power_target_tou_power), saved_p, true, running);
                if (!lr.allowed) {
                  char hm[200];
"""),
     _blk(r"""
                // WS-06: the gate's "live" register 230 is the lower of the overlay and the value the review just READ (after a protective step-down the register is below the overlay)
                ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_restore_gate(ecco_r1::r1_rt(), r1f, ecco_r1::r1_gate_live_a(id(free_power_recovery_live_reg230), id(free_power_target_reg230)), id(free_power_snapshot_reg230), id(free_power_target_tou_power), saved_p, true, running);
                if (!lr.allowed) {
                  char hm[200];
""")),
    (_blk(r"""
            ecco_r1::R1Facts &vf = ecco_r1::r1_facts();
"""),
     _blk(r"""
            ecco_r1::R1Facts &vf = ecco_r1::r1_facts();
            // F-08 / RN-03 (contract 6.3, 6.4 (6), 8.1: a Save is refused while any lease or latch exists, so a lease value or the protective state is never captured): while a lease, an owed planned stop, an
            // open recovery record or the recovery latch is open the reviewed candidate is made NOT saveable (the V1 Save gate then refuses it; Review again when ECCO is idle)
            if (id(fallback_profile_cand_valid) && id(fallback_profile_cand_saveable) && ecco_r1::r1_save_blocked(ecco_r1::r1_rt(), vf)) {
              id(fallback_profile_cand_saveable) = false;
              ecco_r1::r1_event(ecco_r1::r1_rt(), millis(), "PROFILE", "SAVE_REFUSED", "R1_STATE", "a lease, an owed planned stop or the recovery latch is open: the reviewed candidate can no longer be saved; Review again when ECCO is idle");
            }
""")),
    (_blk(r"""
              pc = fresh;
              settle = true;
"""),
     _blk(r"""
              pc = fresh;
              settle = true;
              if (want_valid && rt.urm.durable_lost) ecco_r1::r1_durable_restored(rt, ecco_r1::r1_facts());  // F-14 (contract 4.5): the owner's re-save after a lost store proved the store works: the DURABLE_LOST latch clears
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 274 && id(r1_io_count) == 6;'
                then:
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 274
                      count: 6
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 274, 6, true, values.data(), values.size(), ecco_r1::r1_io_buf(), ecco_r1::kIoBufWords);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 274, 6, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 274, 6, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 274, 6, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 230 && id(r1_io_count) == 3;'
                then:
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      count: 3
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 230, 3, true, values.data(), values.size(), ecco_r1::r1_io_buf(), ecco_r1::kIoBufWords);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 230, 3, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 230, 3, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 230, 3, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 241 && id(r1_io_count) == 53;'
                then:
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 241
                      count: 53
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 241, 53, true, values.data(), values.size(), ecco_r1::r1_io_buf(), ecco_r1::kIoBufWords);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 241, 53, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 241, 53, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 241, 53, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 230 && id(r1_io_count) == 1;'
                then:
                  - modbus_client.read_holding_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      count: 1
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 230, 1, true, values.data(), values.size(), ecco_r1::r1_io_buf(), ecco_r1::kIoBufWords);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 230, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 230, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_READ, 230, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 230;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 230
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 230, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 230, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 230, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 230, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 244;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 244
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 244, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 244, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 244, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 244, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 256;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 256
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 256, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 256, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 256, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 256, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 257;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 257
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 257, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 257, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 257, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 257, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 258;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 258
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 258, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 258, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 258, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 258, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 259;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 259
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 259, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 259, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 259, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 259, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 260;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 260
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 260, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 260, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 260, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 260, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 261;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 261
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 261, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 261, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 261, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 261, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 268;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 268
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 268, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 268, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 268, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 268, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 269;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 269
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 269, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 269, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 269, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 269, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 270;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 270
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 270, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 270, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 270, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 270, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 271;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 271
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 271, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 271, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 271, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 271, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 272;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 272
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 272, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 272, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 272, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 272, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 273;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 273
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 273, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 273, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 273, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 273, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 274;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 274
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 274, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 274, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 274, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 274, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 275;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 275
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 275, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 275, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 275, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 275, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 276;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 276
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 276, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 276, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 276, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 276, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 277;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 277
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 277, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 277, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 277, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 277, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 278;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 278
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 278, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 278, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 278, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 278, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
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
"""),
     _blk(r"""
                  lambda: 'return id(r1_io_reg) == 279;'
                then:
                  - modbus_client.write_multiple_registers:
                      modbus_id: inverter_modbus
                      address: 0x01
                      start_address: 279
                      values: !lambda 'return std::vector<uint16_t>{(uint16_t) id(r1_io_value)};'
                      on_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 279, 1, true, nullptr, 0, nullptr, 0);'
                      on_error:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 279, 1, false, nullptr, 0, nullptr, 0);'
                      on_no_response:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 279, 1, false, nullptr, 0, nullptr, 0);'
                      on_not_sent:
                        then:
                          - lambda: 'ecco_r1::r1_wait_terminal(ecco_r1::r1_io_wait(), ecco_r1::IO_WRITE, 279, 1, false, nullptr, 0, nullptr, 0);'
""")),
    (_blk(r"""
          id(r1_io_done) = false;
          id(r1_io_ok) = false;
          id(r1_op_in_progress) = io.kind == ecco_r1::IO_READ || io.kind == ecco_r1::IO_WRITE;
"""),
     _blk(r"""
          id(r1_io_done) = false;
          id(r1_io_ok) = false;
          id(r1_op_in_progress) = io.kind == ecco_r1::IO_READ || io.kind == ecco_r1::IO_WRITE;
          // F-06: this operation is the one the reply binder waits for (a reply of any earlier operation that arrives now is ignored: ecco_r1::R1IoWait)
          if (io.kind == ecco_r1::IO_READ || io.kind == ecco_r1::IO_WRITE) ecco_r1::r1_wait_issue(ecco_r1::r1_io_wait(), io.kind, io.reg, io.kind == ecco_r1::IO_READ ? io.count : (uint16_t) 1, f.now_ms);
""")),
    (_blk(r"""
            lambda: 'return id(r1_io_done) || (id(r1_io_kind) != ecco_r1::IO_READ && id(r1_io_kind) != ecco_r1::IO_WRITE);'
          timeout: 3000ms
"""),
     _blk(r"""
            lambda: 'return ecco_r1::r1_io_wait().done || (id(r1_io_kind) != ecco_r1::IO_READ && id(r1_io_kind) != ecco_r1::IO_WRITE);'
          timeout: 7000ms   # F-06: longer than the hub's queue plus its 2000 ms send-wait for the request (and shorter than the runtime's own 8 s result timeout)
""")),
    (_blk(r"""
            bool ok = id(r1_io_done) && id(r1_io_ok);
            f.now_ms = millis();
            ecco_r1::r1_io_result(rt, f, ok, ecco_r1::r1_io_buf(), id(r1_io_count));
"""),
     _blk(r"""
            ecco_r1::R1IoWait &wt = ecco_r1::r1_io_wait();
            const uint16_t rx = wt.done ? wt.rx : (uint16_t) 0;  // the registers the ACCEPTED reply delivered (F-06: the runtime requires exactly the count it asked for)
            bool ok = ecco_r1::r1_wait_finish(wt);
            f.now_ms = millis();
            ecco_r1::r1_io_result(rt, f, ok, ecco_r1::r1_io_buf(), (size_t) rx);
""")),
    (_blk(r"""
  # queue behind a slow transaction): it sets its OWN flag r1_op_in_progress while an operation is in flight. The OTHER writers do not check that flag yet (the next wiring step adds it to
  # their bus checks: registry/tests/test_r1_firmware_wiring.py PENDING); until then the Modbus client serialises the frames. It never takes manual_write_in_progress: a held lock of another
  # transaction is not released or overwritten by it.
"""),
     _blk(r"""
  # queue behind a slow transaction): it sets its OWN flag r1_op_in_progress while an operation is in flight. The OTHER writers do not check that flag (an OPEN ITEM, review WS-05 / WS-V1, pinned by
  # registry/tests/test_r1_firmware_wiring.py OPEN_ITEMS): the Modbus client serialises the frames, and a transaction of another writer that was admitted BEFORE F4 started can still land after F4 verified;
  # the recovery manager then stops it again (ecco_urm.h urm_refire_f4: a fresh read that shows a Grid bit re-runs F4). Every reply is bound to the operation that waits for it (F-06, ecco_r1::R1IoWait: the
  # shape of the operation, the order of the requests of its class and the exact register count; a reply that arrives after the pump stopped waiting is ignored). It never takes manual_write_in_progress: a
  # held lock of another transaction is not released or overwritten by it.
""")),
    (_blk(r"""
          f.gentle_active = id(gentle_snapshot_valid) && id(gentle_active_persisted) && !id(gentle_restore_requested) && !id(gentle_holding);
"""),
     _blk(r"""
          f.gentle_active = id(gentle_snapshot_valid) && id(gentle_active_persisted) && !id(gentle_restore_requested) && !id(gentle_holding);
          f.gentle_locked = id(gentle_operator_needed) || id(gentle_recovery_metadata_corrupt);  // WS-03: the lease engine decides nothing in a lockout: R1's own step-down keeps governing register 230 there
""")),
)


def pre_fixfw1_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly fixfw1's edits undone (a reverter of chain entry fixfw1): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_fixfw1_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_fixfw1_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
