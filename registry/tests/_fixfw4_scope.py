"""fixfw4 (the firmware lane, round 4: the independent verification findings of 15 Dec 2026; chain entry after fixfw3). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML (registry/tests/_scope_chain.py FIRMWARE), exact (before, after) pairs generated from the real diff and round-trip checked:
  (a) FW4-09 the r1_boot script fills the profile facts from the V2 cache BEFORE ecco_r1::r1_boot (an episode opened at boot records the generation of the saved profile);
  (b) FW4-02 / FW4-01 / FW4-10 the 1 s tick states the battery discharge and its freshness (register 190, 20 s), the completed-poll counter and the inverter-clock view (the FW3 reading) before it ticks the runtime;
  (c) FW4-11 the six apply scripts pass the staged mode bits to the editor guard (a mode change on a live slot is refused);
  (d) FW4-07 the safety census behind Safe To Flash and the gated Restart reads the R1 runtime (a BUSY term: an F4 run or an R1 bus operation; an OWED term: the latch, an owed planned stop, a record not stored yet);
  (e) FW4-17 the comment of the register 244 retire says what the recovery manager does with register 244.
No global, script, sensor, interval, durable commit or Modbus operation is added or removed: the deltas are measured by the seal helper (see the entry). ZERO Modbus operation is performed by this module; nothing is installed. The T-008
compile of the firmware must be regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'fixfw4'

ADDED_FILES = frozenset({
    'registry/tests/_fixfw4_scope.py',
    'registry/tests/test_fixfw4_behaviour.py',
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
          ecco_r1::r1_profile_set_loaded(ecco_r1::r1_profile_cache(), (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagProfileV2), v2b), v2b);
"""),
     _blk(r"""
          ecco_r1::r1_profile_set_loaded(ecco_r1::r1_profile_cache(), (uint8_t) ecco_durable::load_record_status(ecco_durable::key_for(ecco_r1::kTagProfileV2), v2b), v2b);
          // round 4 (FW4-09, review VA-break F4): the episode a boot opens (a lease open at the boot) records the generation and the binding of the SAVED PROFILE it was opened under, so the facts of the profile are filled from the
          // V2 cache BEFORE the runtime boots (they were filled only at the first full tick: the record carried generation 0 and the readiness read PROFILE_GENERATION_CHANGED for ever)
          f.profile_class = ecco_r1::r1_profile_class(ecco_r1::r1_profile_cache());
          f.profile = ecco_r1::r1_profile_cache().p;
""")),
    (_blk(r"""
          f.protective_floor_a = ecco_gentle::protective_floor(id(gentle_floor_a));
"""),
     _blk(r"""
          f.protective_floor_a = ecco_gentle::protective_floor(id(gentle_floor_a));
          // round 4 (FW4-02): the battery output power (register 190, positive = discharge) is the reading of the same telemetry frame as the grid CT. A step that starts or resumes grid charging counts the discharge that STOPS when the
          // charge starts (the CT reads about 0 while the battery covers the house load); a reading that is missing, NaN or older than 20 s is not known, and those steps are held
          f.batt_ok = ecco_r1::r1_battery_fresh(ms, id(dump_bp_last_ms)) && id(ecco_battery_power).has_state() && !std::isnan(id(ecco_battery_power).state);
          f.batt_discharge_w = (f.batt_ok && id(ecco_battery_power).state > 0.0f) ? (int32_t) lroundf(std::min(id(ecco_battery_power).state, 30000.0f)) : 0;
""")),
    (_blk(r"""
            f.reg232 = lv.r232;
            f.reg230 = lv.r230;
"""),
     _blk(r"""
            f.reg232 = lv.r232;
            f.reg230 = lv.r230;
            // round 4: the completed-poll counter (FW4-01: the live match is believed again two polls after an F4 run in HOLD; FW4-10: so is register 230 after an ECCO write) and the offset of the last fresh read of the inverter
            // clock (FW4-10: the slot model also looks at the slots from the inverter's own time of day)
            f.poll_seq = (uint32_t) id(cfg_block_b_seq);
            f.inv_view_ok = ecco_r1::r1_inverter_clock_fresh(rt, ms);
            f.inv_view_diff_s = rt.inv_clock_diff_s;
""")),
    (_blk(r"""
                !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 0, start, end, power, soc, (id(manual_slot1_charge_source).current_option() == "Grid" || id(manual_slot1_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);
"""),
     _blk(r"""
                !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 0, start, end, power, soc, (id(manual_slot1_charge_source).current_option() == "Grid" || id(manual_slot1_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot1_mode).current_option() == "General" ? 0x04 : id(manual_slot1_mode).current_option() == "Backup" ? 0x08 : id(manual_slot1_mode).current_option() == "Charge" ? 0x10 : 0));  // round 4 (FW4-11): the staged mode bits go to the guard too: a mode change on a live slot is refused
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 1, start, end, power, soc, (id(manual_slot2_charge_source).current_option() == "Grid" || id(manual_slot2_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 1, start, end, power, soc, (id(manual_slot2_charge_source).current_option() == "Grid" || id(manual_slot2_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot2_mode).current_option() == "General" ? 0x04 : id(manual_slot2_mode).current_option() == "Backup" ? 0x08 : id(manual_slot2_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 2, start, end, power, soc, (id(manual_slot3_charge_source).current_option() == "Grid" || id(manual_slot3_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 2, start, end, power, soc, (id(manual_slot3_charge_source).current_option() == "Grid" || id(manual_slot3_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot3_mode).current_option() == "General" ? 0x04 : id(manual_slot3_mode).current_option() == "Backup" ? 0x08 : id(manual_slot3_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 3, start, end, power, soc, (id(manual_slot4_charge_source).current_option() == "Grid" || id(manual_slot4_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 3, start, end, power, soc, (id(manual_slot4_charge_source).current_option() == "Grid" || id(manual_slot4_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot4_mode).current_option() == "General" ? 0x04 : id(manual_slot4_mode).current_option() == "Backup" ? 0x08 : id(manual_slot4_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 4, start, end, power, soc, (id(manual_slot5_charge_source).current_option() == "Grid" || id(manual_slot5_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 4, start, end, power, soc, (id(manual_slot5_charge_source).current_option() == "Grid" || id(manual_slot5_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot5_mode).current_option() == "General" ? 0x04 : id(manual_slot5_mode).current_option() == "Backup" ? 0x08 : id(manual_slot5_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
""")),
    (_blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 5, start, end, power, soc, (id(manual_slot6_charge_source).current_option() == "Grid" || id(manual_slot6_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
"""),
     _blk(r"""
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 5, start, end, power, soc, (id(manual_slot6_charge_source).current_option() == "Grid" || id(manual_slot6_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state, (id(manual_slot6_mode).current_option() == "General" ? 0x04 : id(manual_slot6_mode).current_option() == "Backup" ? 0x08 : id(manual_slot6_mode).current_option() == "Charge" ? 0x10 : 0));  // WS-02: see apply_manual_slot1
""")),
    (_blk(r"""
          } else if (id(fallback_profile_op_in_progress)) {
            r = "a fallback profile operation is in progress";
          } else {
            busy = false;
"""),
     _blk(r"""
          } else if (id(fallback_profile_op_in_progress)) {
            r = "a fallback profile operation is in progress";
          } else if (ecco_r1::r1_census_is_busy(ecco_r1::r1_rt())) {
            r = ecco_r1::r1_census_busy(ecco_r1::r1_rt());  // round 4 (FW4-07): an F4 run or an R1 bus operation is writing now: never overridable
          } else {
            busy = false;
""")),
    (_blk(r"""
            } else if (id(reg244_snapshot_valid) || id(reg244_marker_state) != ecco_durable::MARKER_CLEAR) {
              r = "a register 244 restore is owed";
            }
          }
          id(ecco_unsafe_reason) = r;
"""),
     _blk(r"""
            } else if (id(reg244_snapshot_valid) || id(reg244_marker_state) != ecco_durable::MARKER_CLEAR) {
              r = "a register 244 restore is owed";
            } else if (ecco_r1::r1_census_is_owed(ecco_r1::r1_rt())) {
              r = ecco_r1::r1_census_owed(ecco_r1::r1_rt());  // round 4 (FW4-07): the recovery latch, an owed planned stop, an open recovery record, a record commit owed: a restart or a flash would lose them
            }
          }
          id(ecco_unsafe_reason) = r;
""")),
    (_blk(r"""
                // F-16 (round 2): an open register 244 proof transaction is retired the same way (the recovery manager has set register 244 to zero export; its restore to the snapshot is a raise of export that
                // the latch must not allow, and an open obligation would keep the re-activation readiness at OBLIGATION_OPEN while the latch refuses its restore)
"""),
     _blk(r"""
                // F-16 (round 2): an open register 244 proof transaction is retired the same way (its restore to the snapshot is a raise of export that the latch must not allow, and an open obligation would keep the
                // re-activation readiness at OBLIGATION_OPEN while the latch refuses its restore). Round 4 (FW4-17, review VA-spec F5): the recovery manager lowers register 244 to zero export ONLY when the saved profile
                // says zero export and the live value is 0 (allow export); in every other case it leaves register 244 as it is. The snapshot is deleted here, so ECCO keeps NO path back to the owner's earlier value (Allow
                // Export stays the owner's own decision: Review and Save on the Recovery panel); the saved profile is what a restore returns to.
""")),
    )


def pre_fixfw4_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly fixfw4's edits undone (a reverter of chain entry fixfw4): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_fixfw4_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_fixfw4_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
