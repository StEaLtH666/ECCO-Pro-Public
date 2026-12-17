"""fixfw6 (the firmware lane, round 6: the part H review findings of 16 Dec 2026; chain entry after fixfw5). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML, exact (before, after) pairs generated from the real diff and round-trip checked:
  (a) FW6-05 / VF-05 the sentence the six TOU apply scripts and the register 244 apply publish under the recovery states is true in the latch state AND in the owed-stop state (restore the saved profile if latched, or wait for the owed stop), at most 119 characters;
  (b) FW6-04 / VF-04 the six apply scripts pass the staged Generator source bit to the editor guard (an apply that introduces it is refused: the saved profile has no Generator source);
  (c) FW6-03 / VF-03 the Dump restore held ONLY for the unknown battery reading restores register 244 first and contains the slot powers at the floor (never a raise): one RAM flag, its use in the powers plan, the outcome and the status;
  (d) FW6-07 / VF-07 the armed Restart override says "a restart LOSES it" once when the reason already names the record.
One RAM global (r1_dump_raise_held) is added (measured by the seal helper); no script, sensor, interval, durable commit or Modbus operation is added or removed. ZERO Modbus operation is performed by this module; nothing is installed. The T-008
compile of the firmware must be regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'fixfw6'

ADDED_FILES = frozenset({
    'registry/tests/_fixfw6_scope.py',
    'registry/tests/test_fixfw6_behaviour.py',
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
                    "REJECTED - load current Slot 1 values into staging first"
                  );
                } else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) {
                  id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
"""),
     _blk(r"""
                    "REJECTED - load current Slot 1 values into staging first"
                  );
                } else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) {
                  id(manual_config_last_result).publish_state("REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait");
""")),
    (_blk(r"""
                else if (!id(manual_slot2_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 2 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
"""),
     _blk(r"""
                else if (!id(manual_slot2_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 2 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait");
""")),
    (_blk(r"""
                else if (!id(manual_slot3_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 3 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
"""),
     _blk(r"""
                else if (!id(manual_slot3_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 3 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait");
""")),
    (_blk(r"""
                else if (!id(manual_slot4_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 4 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
"""),
     _blk(r"""
                else if (!id(manual_slot4_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 4 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait");
""")),
    (_blk(r"""
                else if (!id(manual_slot5_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 5 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
"""),
     _blk(r"""
                else if (!id(manual_slot5_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 5 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait");
""")),
    (_blk(r"""
                else if (!id(manual_slot6_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 6 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
"""),
     _blk(r"""
                else if (!id(manual_slot6_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 6 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait");
""")),
    (_blk(r"""
                } else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) {
                  id(reg244_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
"""),
     _blk(r"""
                } else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) {
                  id(reg244_last_result).publish_state("REJECTED - recovery is open (latch, pending, owed stop); nothing written. Latched: Restore the saved profile; else wait");
""")),
    (_blk(r"""
                !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 0, start, end, power, soc, (id(manual_slot1_charge_source).current_option() == "Grid" || id(manual_slot1_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot1_mode).current_option() == "General" ? 0x04 : id(manual_slot1_mode).current_option() == "Backup" ? 0x08 : id(manual_slot1_mode).current_option() == "Charge" ? 0x10 : 0));  // round 4 (FW4-11): the staged mode bits go to the guard too: a mode change on a live slot is refused
"""),
     _blk(r"""
                !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 0, start, end, power, soc, (id(manual_slot1_charge_source).current_option() == "Grid" || id(manual_slot1_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot1_mode).current_option() == "General" ? 0x04 : id(manual_slot1_mode).current_option() == "Backup" ? 0x08 : id(manual_slot1_mode).current_option() == "Charge" ? 0x10 : 0), (id(manual_slot1_charge_source).current_option() == "Generator" || id(manual_slot1_charge_source).current_option() == "Grid + Generator") ? 1 : 0);  // round 4 (FW4-11): the staged mode bits go to the guard too: a mode change on a live slot is refused - round 6 (FW6-04): the staged Generator bit goes to the guard too (the saved profile has no Generator source)
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 1, start, end, power, soc, (id(manual_slot2_charge_source).current_option() == "Grid" || id(manual_slot2_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot2_mode).current_option() == "General" ? 0x04 : id(manual_slot2_mode).current_option() == "Backup" ? 0x08 : id(manual_slot2_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 1, start, end, power, soc, (id(manual_slot2_charge_source).current_option() == "Grid" || id(manual_slot2_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot2_mode).current_option() == "General" ? 0x04 : id(manual_slot2_mode).current_option() == "Backup" ? 0x08 : id(manual_slot2_mode).current_option() == "Charge" ? 0x10 : 0), (id(manual_slot2_charge_source).current_option() == "Generator" || id(manual_slot2_charge_source).current_option() == "Grid + Generator") ? 1 : 0);  // WS-02: see apply_manual_slot1 - round 6 (FW6-04): the staged Generator bit goes to the guard too (the saved profile has no Generator source)
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 2, start, end, power, soc, (id(manual_slot3_charge_source).current_option() == "Grid" || id(manual_slot3_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot3_mode).current_option() == "General" ? 0x04 : id(manual_slot3_mode).current_option() == "Backup" ? 0x08 : id(manual_slot3_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 2, start, end, power, soc, (id(manual_slot3_charge_source).current_option() == "Grid" || id(manual_slot3_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot3_mode).current_option() == "General" ? 0x04 : id(manual_slot3_mode).current_option() == "Backup" ? 0x08 : id(manual_slot3_mode).current_option() == "Charge" ? 0x10 : 0), (id(manual_slot3_charge_source).current_option() == "Generator" || id(manual_slot3_charge_source).current_option() == "Grid + Generator") ? 1 : 0);  // WS-02: see apply_manual_slot1 - round 6 (FW6-04): the staged Generator bit goes to the guard too (the saved profile has no Generator source)
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 3, start, end, power, soc, (id(manual_slot4_charge_source).current_option() == "Grid" || id(manual_slot4_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot4_mode).current_option() == "General" ? 0x04 : id(manual_slot4_mode).current_option() == "Backup" ? 0x08 : id(manual_slot4_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 3, start, end, power, soc, (id(manual_slot4_charge_source).current_option() == "Grid" || id(manual_slot4_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot4_mode).current_option() == "General" ? 0x04 : id(manual_slot4_mode).current_option() == "Backup" ? 0x08 : id(manual_slot4_mode).current_option() == "Charge" ? 0x10 : 0), (id(manual_slot4_charge_source).current_option() == "Generator" || id(manual_slot4_charge_source).current_option() == "Grid + Generator") ? 1 : 0);  // WS-02: see apply_manual_slot1 - round 6 (FW6-04): the staged Generator bit goes to the guard too (the saved profile has no Generator source)
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 4, start, end, power, soc, (id(manual_slot5_charge_source).current_option() == "Grid" || id(manual_slot5_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot5_mode).current_option() == "General" ? 0x04 : id(manual_slot5_mode).current_option() == "Backup" ? 0x08 : id(manual_slot5_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 4, start, end, power, soc, (id(manual_slot5_charge_source).current_option() == "Grid" || id(manual_slot5_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot5_mode).current_option() == "General" ? 0x04 : id(manual_slot5_mode).current_option() == "Backup" ? 0x08 : id(manual_slot5_mode).current_option() == "Charge" ? 0x10 : 0), (id(manual_slot5_charge_source).current_option() == "Generator" || id(manual_slot5_charge_source).current_option() == "Grid + Generator") ? 1 : 0);  // WS-02: see apply_manual_slot1 - round 6 (FW6-04): the staged Generator bit goes to the guard too (the saved profile has no Generator source)
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 5, start, end, power, soc, (id(manual_slot6_charge_source).current_option() == "Grid" || id(manual_slot6_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot6_mode).current_option() == "General" ? 0x04 : id(manual_slot6_mode).current_option() == "Backup" ? 0x08 : id(manual_slot6_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 5, start, end, power, soc, (id(manual_slot6_charge_source).current_option() == "Grid" || id(manual_slot6_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot6_mode).current_option() == "General" ? 0x04 : id(manual_slot6_mode).current_option() == "Backup" ? 0x08 : id(manual_slot6_mode).current_option() == "Charge" ? 0x10 : 0), (id(manual_slot6_charge_source).current_option() == "Generator" || id(manual_slot6_charge_source).current_option() == "Grid + Generator") ? 1 : 0);  // WS-02: see apply_manual_slot1 - round 6 (FW6-04): the staged Generator bit goes to the guard too (the saved profile has no Generator source)
""")),
    (_blk(r"""
                    (ecco_r1::r1_census_loses(ecco_r1::r1_rt()) ? "; an R1 record is not stored yet or a request is waiting: a restart LOSES it" : "; the boot path re-opens it from the durable markers"));
"""),
     _blk(r"""
                    (ecco_r1::r1_census_loses(ecco_r1::r1_rt()) ? (ecco_r1::r1_census_reason_names_loss(id(ecco_unsafe_reason).c_str()) ? "; a restart LOSES it" : "; an R1 record is not stored yet or a request is waiting: a restart LOSES it") : "; the boot path re-opens it from the durable markers"));  // round 6 (FW6-07): the short suffix when the reason already names the record
""")),
    (_blk(r"""
  - id: r1_dump_hold
    type: uint8_t
    restore_value: no
    initial_value: '0'
"""),
     _blk(r"""
  - id: r1_dump_hold
    type: uint8_t
    restore_value: no
    initial_value: '0'
  # round 6 (FW6-03): the Dump end raise of the slot powers was held ONLY because the battery reading (register 190) is not known (frozen, missing or stale): register 244 is still restored first and the powers are CONTAINED at the floor, never raised
  # (RAM only; set by the first lambda of restore_dump_to_grid_snapshot, read by the powers step, the outcome and the status)
  - id: r1_dump_raise_held
    type: bool
    restore_value: no
    initial_value: 'false'
""")),
    (_blk(r"""
          id(r1_dump_hold) = 0;
          if (id(dump_snapshot_valid) && id(dump_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED && !id(dump_recovery_metadata_corrupt)) {
"""),
     _blk(r"""
          id(r1_dump_hold) = 0;
          id(r1_dump_raise_held) = false;
          if (id(dump_snapshot_valid) && id(dump_marker_state) == ecco_durable::MARKER_RESTORE_REQUIRED && !id(dump_recovery_metadata_corrupt)) {
""")),
    (_blk(r"""
            if (!lr.allowed) {
              id(r1_dump_hold) = lr.reason;
              char hm[200];
"""),
     _blk(r"""
            if (!lr.allowed && lr.battery_unknown_only) {
              // round 6 (FW6-03, review VF-03): held ONLY because the battery reading is not known (it would pass with the battery taken as known): the restrictive part of the restore goes on (register 244 first, the powers contained at
              // the floor: never a raise); only the raise waits for the reading. A latch, a running F4, a CT that is not fresh or a house without room still hold the whole attempt (below)
              id(r1_dump_raise_held) = true;
              ESP_LOGW("dump_to_grid", "The battery reading is not known: register 244 is restored first and the slot powers are contained at the floor (not raised) until it is known again");
            } else if (!lr.allowed) {
              id(r1_dump_hold) = lr.reason;
              char hm[200];
""")),
    (_blk(r"""
                bool contain = !id(dump_restore_244_ok);
"""),
     _blk(r"""
                // round 6 (FW6-03): ... or the raise of the powers is held only for the unknown battery reading: the powers are contained (min(original, floor): never above what the lease left), register 244 was restored first
                bool contain = !id(dump_restore_244_ok) || id(r1_dump_raise_held);
""")),
    (_blk(r"""
                if (contain) ESP_LOGW("dump_to_grid", "244 NOT proven out of Allow Export - containing ECCO's TOU power registers at the floor (mask 0x%02X)", (unsigned) m);
"""),
     _blk(r"""
                if (contain && id(dump_restore_244_ok)) ESP_LOGW("dump_to_grid", "Battery reading not known - containing ECCO's TOU power registers at the floor, no raise (mask 0x%02X)", (unsigned) m);
                else if (contain) ESP_LOGW("dump_to_grid", "244 NOT proven out of Allow Export - containing ECCO's TOU power registers at the floor (mask 0x%02X)", (unsigned) m);
""")),
    (_blk(r"""
                  id(dump_restore_foreign_this_attempt) = true;
                  id(dump_write_failed) = true;
                }
            - if:
                condition:
                  lambda: 'return !id(dump_write_failed);'
                then:
                  - lambda: |-
                      ecco_durable::ValidMarker pending{};
"""),
     _blk(r"""
                  id(dump_restore_foreign_this_attempt) = true;
                  id(dump_write_failed) = true;
                }
                // round 6 (FW6-03): a restore whose raise was held for the unknown battery reading is a PARTIAL one (244 restored, powers contained): never a success; the snapshot, the marker and the retries stay
                if (id(r1_dump_raise_held) && id(dump_restore_pre_ok) && !id(dump_write_failed)) id(dump_write_failed) = true;
            - if:
                condition:
                  lambda: 'return !id(dump_write_failed);'
                then:
                  - lambda: |-
                      ecco_durable::ValidMarker pending{};
""")),
    (_blk(r"""
                        id(dump_status).publish_state(
                          std::string("RESTORE WRITE FAILED - inverter did not respond or refused; snapshot retained; will retry automatically with backoff") + contained
                        );
"""),
     _blk(r"""
                        id(dump_status).publish_state(
                          id(r1_dump_raise_held) ?
                            std::string("RESTORE DEFERRED - register 244 is restored (no export); the slot powers stay at the 500 W floor until the battery reading is known; will retry automatically") :
                            std::string("RESTORE WRITE FAILED - inverter did not respond or refused; snapshot retained; will retry automatically with backoff") + contained
                        );
""")),
    )


def pre_fixfw6_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly fixfw6's edits undone (a reverter of chain entry fixfw6): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_fixfw6_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_fixfw6_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
