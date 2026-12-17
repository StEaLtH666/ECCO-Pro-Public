"""fixfw5 (the firmware lane, round 5: the part G review findings of 15 Dec 2026; chain entry after ui4). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML (registry/tests/_scope_chain.py FIRMWARE), exact (before, after) pairs generated from the real diff and round-trip checked:
  (a) FW5-04 / VC-08 the sentence the six TOU apply scripts and the register 244 apply publish under the recovery states fits the 119 characters the Home Assistant editor keeps (it was 165: "nothing written" was cut off);
  (b) FW5-07 / VC-07 the battery reading of the 1 s tick is not known when register 190 has repeated EXACTLY for the frozen number of samples of the Dump guard (SG-43);
  (c) FW5-13 / VC-10 the Free Power restores and the Dump restore state the seconds and the inverter-clock view of the shared slot model; FW5-06 / VC-06 the Dump end states that it ends a discharge (its battery discharge is counted);
  (d) FW5-08 / VC-04 the armed Restart override says what a restart LOSES (a record that is not stored yet, a request that is waiting) instead of claiming that the boot path re-opens it.
No global, script, sensor, interval, durable commit or Modbus operation is added or removed: the deltas are measured by the seal helper (see the entry). ZERO Modbus operation is performed by this module; nothing is installed. The T-008
compile of the firmware must be regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'fixfw5'

ADDED_FILES = frozenset({
    'registry/tests/_fixfw5_scope.py',
    'registry/tests/test_fixfw5_behaviour.py',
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
                  id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
"""),
     _blk(r"""
                    "REJECTED - load current Slot 1 values into staging first"
                  );
                } else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) {
                  id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
""")),
    (_blk(r"""
                else if (!id(manual_slot2_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 2 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
"""),
     _blk(r"""
                else if (!id(manual_slot2_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 2 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
""")),
    (_blk(r"""
                else if (!id(manual_slot3_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 3 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
"""),
     _blk(r"""
                else if (!id(manual_slot3_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 3 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
""")),
    (_blk(r"""
                else if (!id(manual_slot4_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 4 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
"""),
     _blk(r"""
                else if (!id(manual_slot4_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 4 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
""")),
    (_blk(r"""
                else if (!id(manual_slot5_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 5 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
"""),
     _blk(r"""
                else if (!id(manual_slot5_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 5 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
""")),
    (_blk(r"""
                else if (!id(manual_slot6_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 6 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
"""),
     _blk(r"""
                else if (!id(manual_slot6_staging_loaded)) id(manual_config_last_result).publish_state("REJECTED - load current Slot 6 values into staging first");
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
""")),
    (_blk(r"""
                } else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) {
                  id(reg244_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
"""),
     _blk(r"""
                } else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) {
                  id(reg244_last_result).publish_state("REJECTED - a stop or recovery is open (latch, pending or owed stop); nothing written. Restore the saved profile first");
""")),
    (_blk(r"""
          f.batt_ok = ecco_r1::r1_battery_fresh(ms, id(dump_bp_last_ms)) && id(ecco_battery_power).has_state() && !std::isnan(id(ecco_battery_power).state);
"""),
     _blk(r"""
          // round 5 (FW5-07, review VC-07 / F6): ... and a reading that has repeated EXACTLY for ${ecco_dump_frozen_samples} samples in a row (the frozen rule of the Dump guard, SG-43: dump_bp_same_count; an idle battery that the grid explains
          // is not counted there) is not a measurement either: a stuck register 190 can no longer silently remove the battery term of the guard
          f.batt_ok = ecco_r1::r1_battery_fresh(ms, id(dump_bp_last_ms)) && id(ecco_battery_power).has_state() && !std::isnan(id(ecco_battery_power).state) &&
                      !ecco_r1::r1_battery_frozen(id(dump_bp_same_count), ${ecco_dump_frozen_samples});
""")),
    (_blk(r"""
                        const bool running = ecco_r1::r1_grid_slot_running(wall.is_valid() && id(manual_config_raw_cache_valid), wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0, slot_t, slot_f);
                        ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_restore_gate(ecco_r1::r1_rt(), r1f, id(free_power_target_reg230), id(free_power_snapshot_reg230), id(free_power_target_tou_power), saved_p, true, running);
"""),
     _blk(r"""
                        // round 5 (FW5-13, review VC-10 / F5): the slot model of the restore is the SHARED one: the seconds and the inverter's own time of day (the FW3 reading, when it was read at most 90 s ago) are stated too
                        const bool running = ecco_r1::r1_grid_slot_running(wall.is_valid() && id(manual_config_raw_cache_valid), wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0, slot_t, slot_f,
                                                                           wall.is_valid() ? (uint8_t) wall.second : (uint8_t) 0, r1f.inv_view_ok, r1f.inv_view_diff_s);
                        ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_restore_gate(ecco_r1::r1_rt(), r1f, id(free_power_target_reg230), id(free_power_snapshot_reg230), id(free_power_target_tou_power), saved_p, true, running);
""")),
    (_blk(r"""
                const bool running = ecco_r1::r1_grid_slot_running(wall.is_valid() && id(manual_config_raw_cache_valid), wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0, slot_t, slot_f);
                // WS-06: the gate's "live" register 230 is the lower of the overlay and the value the review just READ (after a protective step-down the register is below the overlay)
"""),
     _blk(r"""
                const bool running = ecco_r1::r1_grid_slot_running(wall.is_valid() && id(manual_config_raw_cache_valid), wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0, slot_t, slot_f,
                                                                   wall.is_valid() ? (uint8_t) wall.second : (uint8_t) 0, r1f.inv_view_ok, r1f.inv_view_diff_s);  // FW5-13: the shared slot model (the seconds, the inverter's own clock)
                // WS-06: the gate's "live" register 230 is the lower of the overlay and the value the review just READ (after a protective step-down the register is below the overlay)
""")),
    (_blk(r"""
            const bool running = ecco_r1::r1_grid_slot_running(wall.is_valid() && id(manual_config_raw_cache_valid), wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0, slot_t, slot_f);
            ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_restore_gate(ecco_r1::r1_rt(), r1f, ecco_r1::kMaxCurrentA, ecco_r1::kMaxCurrentA, (uint16_t) ${ecco_dump_controller_min_ceiling_w}, saved_p, running, running);
"""),
     _blk(r"""
            // round 5 (FW5-13, FW5-06): the shared slot model (the seconds, the inverter's own clock); and the Dump end raise ENDS A DISCHARGE (the battery that exported stops when the slot power rises under a Grid source): its discharge is counted
            const bool running = ecco_r1::r1_grid_slot_running(wall.is_valid() && id(manual_config_raw_cache_valid), wall.is_valid() ? (uint16_t) (wall.hour * 60 + wall.minute) : (uint16_t) 0, slot_t, slot_f,
                                                               wall.is_valid() ? (uint8_t) wall.second : (uint8_t) 0, r1f.inv_view_ok, r1f.inv_view_diff_s);
            ecco_r1::LegacyRaise lr = ecco_r1::r1_legacy_restore_gate(ecco_r1::r1_rt(), r1f, ecco_r1::kMaxCurrentA, ecco_r1::kMaxCurrentA, (uint16_t) ${ecco_dump_controller_min_ceiling_w}, saved_p, running, running, true);
""")),
    (_blk(r"""
                id(ecco_restart_status).publish_state(std::string("RESTARTING (override) - ") + id(ecco_unsafe_reason) +
                    "; the boot path re-opens it from the durable markers");
"""),
     _blk(r"""
                // round 5 (FW5-08, review VC-04): the boot path re-opens a latch, an open record and an owed planned stop from the durable markers, but NOT a record that was never stored or an END AND KEEP request that waits for its F4 run
                id(ecco_restart_status).publish_state(std::string("RESTARTING (override) - ") + id(ecco_unsafe_reason) +
                    (ecco_r1::r1_census_loses(ecco_r1::r1_rt()) ? "; an R1 record is not stored yet or a request is waiting: a restart LOSES it" : "; the boot path re-opens it from the durable markers"));
""")),
    )


def pre_fixfw5_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly fixfw5's edits undone (a reverter of chain entry fixfw5): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_fixfw5_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_fixfw5_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
