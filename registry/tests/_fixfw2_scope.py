"""fixfw2 (the release-candidate fixes of the firmware lane, round 2; chain entry after fixfw1). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML (registry/tests/_scope_chain.py FIRMWARE), exact (before, after) pairs generated from the real diff and round-trip checked:
  (a) owner direction 5: the Free Power START runs at the largest power that fits the import headroom instead of being refused (ecco_r1::r1_fp_start_check; the commit uses the power the check granted);
  (b) WS-02 / owner direction 6: an apply of the TOU editor that would start or raise grid charging on a slot that runs now passes the safe-release gate and the post-raise watch, or is refused
        (ecco_r1::r1_editor_hold, r1_editor_commit, r1_editor_take_hold, r1_editor_hold_text; the R1 latch refusal of WS-01 now has its owner text); the register 244 apply is refused while a Grid charge slot
        runs (ecco_r1::r1_grid_charge_live); the 1 s tick hands the guard the slot powers, register 232 and register 230 of the poll cache;
  (c) HA-05, the firmware half: the Gentle START counts the native charge that already runs (ecco_r1::r1_gentle_start_safe_a);
  (d) F-16: R2 terminate-in-place also retires an open register 244 proof transaction (the pump's terminate branch gains ONE durable commit site: the marker clear);
  (e) WS-10: the plan hand-over is refused under the recovery latch; WS-09 and WS-11: four stale comments and the wording of the start-inhibit action.
No global, script, sensor, interval or Modbus operation is added or removed and exactly ONE durable commit site is added (the register 244 marker clear of F-16); the deltas are measured by the seal helper, not declared here. ZERO Modbus operation is performed
by this module; nothing is installed. The T-008 compile of the firmware must be regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'fixfw2'

ADDED_FILES = frozenset({
    'registry/tests/_fixfw2_scope.py',
    'registry/tests/test_fixfw2_behaviour.py',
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
            ecco_r1::StartOut r1o = ecco_r1::r1_start_check(ecco_r1::r1_rt(), r1f, false,
                                                             ecco_r1::r1_fp_start_safe_a(ecco_r1::r1_rt(), r1f, ecco_r1::r1_fp_start_w(id(free_power_max_power).state),
                                                                                         ecco_r1::r1_fp_start_amps(id(free_power_max_power).state, id(ecco_battery_voltage).state)), false);
"""),
     _blk(r"""
            // round 2 (owner direction 5): where it is safe the START runs at the LARGEST power that fits (whole 100 W steps below the request, never above it, not below 1,000 W) instead of being refused; below that floor it is
            // refused with the plain reason R_START_NO_HEADROOM. The power granted stays in the runtime (rt.fp_granted_w, 0 after a refusal): the commit below uses it for the slot powers and for register 230, and a
            // reduction is logged once and shown in the status.
            ecco_r1::StartOut r1o = ecco_r1::r1_fp_start_check(ecco_r1::r1_rt(), r1f, id(free_power_max_power).state, id(ecco_battery_voltage).state);
""")),
    (_blk(r"""
                      float watts = id(free_power_max_power).state;
                      uint16_t amps = (uint16_t) lroundf(watts / volts);
"""),
     _blk(r"""
                      float watts = id(free_power_max_power).state;
                      // round 2 (owner direction 5): the power the START check granted when it is below the request (the reduced lease): the slot powers, the current of register 230 and the intended values
                      // of the durable snapshot below all follow it. 0 = no grant (never after an accepted START): the request stays as it is.
                      if (ecco_r1::r1_rt().fp_granted_w != 0 && (float) ecco_r1::r1_rt().fp_granted_w < watts) watts = (float) ecco_r1::r1_rt().fp_granted_w;
                      uint16_t amps = (uint16_t) lroundf(watts / volts);
""")),
    (_blk(r"""
                            snprintf(msg, sizeof(msg), "SNAPSHOT DURABLY COMMITTED - %.0fW at %.1fV -> %uA grid charge target", watts, volts, amps);
                            id(free_power_status).publish_state(msg);
"""),
     _blk(r"""
                            snprintf(msg, sizeof(msg), "SNAPSHOT DURABLY COMMITTED - %.0fW at %.1fV -> %uA grid charge target", watts, volts, amps);
                            if (ecco_r1::r1_rt().fp_granted_w != 0 && ecco_r1::r1_rt().fp_granted_w < ecco_r1::r1_rt().fp_requested_w) {
                              snprintf(msg, sizeof(msg), "SNAPSHOT DURABLY COMMITTED - REDUCED to %.0fW (requested %uW) for import headroom, at %.1fV -> %uA grid charge target", watts, (unsigned) ecco_r1::r1_rt().fp_requested_w, volts, amps);
                            }
                            id(free_power_status).publish_state(msg);
""")),
    (_blk(r"""
                                      snprintf(msg, sizeof(msg), "ACTIVE - VERIFIED OK; %uA grid charge; automatic restore armed", id(free_power_target_reg230));
"""),
     _blk(r"""
                                      snprintf(msg, sizeof(msg), "ACTIVE - VERIFIED OK; %uA grid charge; automatic restore armed", id(free_power_target_reg230));
                                      if (ecco_r1::r1_rt().fp_granted_w != 0 && ecco_r1::r1_rt().fp_granted_w < ecco_r1::r1_rt().fp_requested_w) {
                                        snprintf(msg, sizeof(msg), "ACTIVE - VERIFIED OK; REDUCED to %uW (requested %uW) for import headroom; %uA grid charge; automatic restore armed",
                                                 (unsigned) id(free_power_target_tou_power), (unsigned) ecco_r1::r1_rt().fp_requested_w, (unsigned) id(free_power_target_reg230));
                                      }
""")),
    (_blk(r"""
                  ecco_r1::StartOut r1o = ecco_r1::r1_start_check(ecco_r1::r1_rt(), r1f, s.other_lease_or_owed, ecco_r1::r1_start_safe_a(ecco_r1::r1_rt(), r1f));
"""),
     _blk(r"""
                  // round 2 (HA-05, firmware half): sized like the Home Assistant readiness (sensor ecco_readiness_start_headroom): the native slot charge that already runs is inside the import estimate and is NOT new import
                  // (this START writes nothing and the plan only lowers register 230), so it is counted when a Grid slot runs now and the battery measures it; the largest fitting current must reach the lease's own minimum
                  ecco_r1::StartOut r1o = ecco_r1::r1_start_check(ecco_r1::r1_rt(), r1f, s.other_lease_or_owed,
                                                                  ecco_r1::r1_gentle_start_safe_a(ecco_r1::r1_rt(), r1f, id(gentle_live_a), id(ecco_battery_power).state,
                                                                                                  id(ecco_pv_power).has_state() ? id(ecco_pv_power).state : NAN, id(gentle_charge_min_current_a).state));
""")),
    (_blk(r"""
                 (id(manual_cfg_reg274_raw) & 0x001C) == 0x10);
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot1_start_hhmm).state);
"""),
     _blk(r"""
                 (id(manual_cfg_reg274_raw) & 0x001C) == 0x10) &&
                // WS-02 (round 2, owner direction 6): an apply that would start or raise grid charging on a slot that runs now (or starts within 5 minutes) passes the safe-release gate on trusted import data, and an allowed raise starts the 10 minute post-raise watch; otherwise it is refused and nothing is written. Evaluated last, once per press (it counts and logs).
                !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 0, start, end, power, soc, (id(manual_slot1_charge_source).current_option() == "Grid" || id(manual_slot1_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);
          then:
            - lambda: |-
                ecco_r1::r1_editor_commit(ecco_r1::r1_rt(), millis());  // WS-02: an allowed raise starts the 10 minute post-raise watch
                int start = (int) lroundf(id(manual_slot1_start_hhmm).state);
""")),
    (_blk(r"""
                } else {
                  id(manual_config_last_result).publish_state(
                    "REJECTED - staged Slot 1 values failed safety validation"
                  );
                }
"""),
     _blk(r"""
                } else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) {
                  id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
                } else if (ecco_r1::r1_editor_take_hold(ecco_r1::r1_rt())) {
                  char hb[201];
                  ecco_r1::r1_editor_hold_text(ecco_r1::r1_rt().editor_reason, hb, sizeof(hb));
                  id(manual_config_last_result).publish_state(hb);
                } else {
                  id(manual_config_last_result).publish_state(
                    "REJECTED - staged Slot 1 values failed safety validation"
                  );
                }
""")),
    (_blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot2_start_hhmm).state);
"""),
     _blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode &&
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 1, start, end, power, soc, (id(manual_slot2_charge_source).current_option() == "Grid" || id(manual_slot2_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
          then:
            - lambda: |-
                ecco_r1::r1_editor_commit(ecco_r1::r1_rt(), millis());  // WS-02: an allowed raise starts the 10 minute post-raise watch
                int start = (int) lroundf(id(manual_slot2_start_hhmm).state);
""")),
    (_blk(r"""
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 2 values or source/mode safety check failed");
"""),
     _blk(r"""
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
                else if (ecco_r1::r1_editor_take_hold(ecco_r1::r1_rt())) {
                  char hb[201];
                  ecco_r1::r1_editor_hold_text(ecco_r1::r1_rt().editor_reason, hb, sizeof(hb));
                  id(manual_config_last_result).publish_state(hb);
                }
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 2 values or source/mode safety check failed");
""")),
    (_blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot3_start_hhmm).state);
"""),
     _blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode &&
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 2, start, end, power, soc, (id(manual_slot3_charge_source).current_option() == "Grid" || id(manual_slot3_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
          then:
            - lambda: |-
                ecco_r1::r1_editor_commit(ecco_r1::r1_rt(), millis());  // WS-02: an allowed raise starts the 10 minute post-raise watch
                int start = (int) lroundf(id(manual_slot3_start_hhmm).state);
""")),
    (_blk(r"""
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 3 values or source/mode safety check failed");
"""),
     _blk(r"""
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
                else if (ecco_r1::r1_editor_take_hold(ecco_r1::r1_rt())) {
                  char hb[201];
                  ecco_r1::r1_editor_hold_text(ecco_r1::r1_rt().editor_reason, hb, sizeof(hb));
                  id(manual_config_last_result).publish_state(hb);
                }
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 3 values or source/mode safety check failed");
""")),
    (_blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot4_start_hhmm).state);
"""),
     _blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode &&
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 3, start, end, power, soc, (id(manual_slot4_charge_source).current_option() == "Grid" || id(manual_slot4_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
          then:
            - lambda: |-
                ecco_r1::r1_editor_commit(ecco_r1::r1_rt(), millis());  // WS-02: an allowed raise starts the 10 minute post-raise watch
                int start = (int) lroundf(id(manual_slot4_start_hhmm).state);
""")),
    (_blk(r"""
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 4 values or source/mode safety check failed");
"""),
     _blk(r"""
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
                else if (ecco_r1::r1_editor_take_hold(ecco_r1::r1_rt())) {
                  char hb[201];
                  ecco_r1::r1_editor_hold_text(ecco_r1::r1_rt().editor_reason, hb, sizeof(hb));
                  id(manual_config_last_result).publish_state(hb);
                }
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 4 values or source/mode safety check failed");
""")),
    (_blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot5_start_hhmm).state);
"""),
     _blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode &&
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 4, start, end, power, soc, (id(manual_slot5_charge_source).current_option() == "Grid" || id(manual_slot5_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
          then:
            - lambda: |-
                ecco_r1::r1_editor_commit(ecco_r1::r1_rt(), millis());  // WS-02: an allowed raise starts the 10 minute post-raise watch
                int start = (int) lroundf(id(manual_slot5_start_hhmm).state);
""")),
    (_blk(r"""
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 5 values or source/mode safety check failed");
"""),
     _blk(r"""
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
                else if (ecco_r1::r1_editor_take_hold(ecco_r1::r1_rt())) {
                  char hb[201];
                  ecco_r1::r1_editor_hold_text(ecco_r1::r1_rt().editor_reason, hb, sizeof(hb));
                  id(manual_config_last_result).publish_state(hb);
                }
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 5 values or source/mode safety check failed");
""")),
    (_blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode;
          then:
            - lambda: |-
                int start = (int) lroundf(id(manual_slot6_start_hhmm).state);
"""),
     _blk(r"""
                     power >= 0 && power <= ${ecco_inverter_tou_power_ceiling_w} && soc >= 0 && soc <= 100 && known_mode &&
                     !ecco_r1::r1_editor_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts(), 5, start, end, power, soc, (id(manual_slot6_charge_source).current_option() == "Grid" || id(manual_slot6_charge_source).current_option() == "Grid + Generator"), id(manual_stage_grid_charge_enabled).state);  // WS-02: see apply_manual_slot1
          then:
            - lambda: |-
                ecco_r1::r1_editor_commit(ecco_r1::r1_rt(), millis());  // WS-02: an allowed raise starts the 10 minute post-raise watch
                int start = (int) lroundf(id(manual_slot6_start_hhmm).state);
""")),
    (_blk(r"""
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 6 values or source/mode safety check failed");
"""),
     _blk(r"""
                else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(manual_config_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
                else if (ecco_r1::r1_editor_take_hold(ecco_r1::r1_rt())) {
                  char hb[201];
                  ecco_r1::r1_editor_hold_text(ecco_r1::r1_rt().editor_reason, hb, sizeof(hb));
                  id(manual_config_last_result).publish_state(hb);
                }
                else id(manual_config_last_result).publish_state("REJECTED - staged Slot 6 values or source/mode safety check failed");
""")),
    (_blk(r"""
                (target_raw == 0 || target_raw == 1 || target_raw == 2);
          then:
            - lambda: |-
                int target_raw = 0;
"""),
     _blk(r"""
                (target_raw == 0 || target_raw == 1 || target_raw == 2) &&
                // WS-02 (round 2): register 244 (Load/Export Mode) changes what TOU Power MEANS and its effect on a Grid charge that runs is not known: not while a Grid charge slot runs or starts within 5 minutes
                // (the owner's own restore of the original value stays allowed: restore_reg244_snapshot)
                !ecco_r1::r1_grid_charge_live(ecco_r1::r1_facts());
          then:
            - lambda: |-
                int target_raw = 0;
""")),
    (_blk(r"""
                } else {
                  id(reg244_last_result).publish_state("REJECTED - staged option failed validation");
                }
"""),
     _blk(r"""
                } else if (ecco_r1::r1_editor_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) {
                  id(reg244_last_result).publish_state("REJECTED - ECCO holds a recovery latch, a pending stop, an owed planned stop or an open recovery record: restore the saved profile or clear it first; nothing written");
                } else if (ecco_r1::r1_grid_charge_live(ecco_r1::r1_facts())) {
                  id(reg244_last_result).publish_state("REJECTED - a Grid charge slot runs now or starts within 5 minutes: register 244 is not changed while it can charge; try again when it has ended; nothing written");
                } else {
                  id(reg244_last_result).publish_state("REJECTED - staged option failed validation");
                }
""")),
    (_blk(r"""
            for (uint8_t i = 0; i < 6; i++) {
              f.slot_time[i] = lv.times[i];
              f.slot_source[i] = lv.source[i];
              f.slot_target[i] = lv.target[i];
            }
"""),
     _blk(r"""
            for (uint8_t i = 0; i < 6; i++) {
              f.slot_time[i] = lv.times[i];
              f.slot_source[i] = lv.source[i];
              f.slot_target[i] = lv.target[i];
              f.slot_power[i] = lv.power[i];  // WS-02 (round 2): the guard of the TOU editor compares the staged values with the live table (powers, register 232, register 230)
            }
            f.reg232 = lv.r232;
            f.reg230 = lv.r230;
""")),
    (_blk(r"""
              // the cause of an end already requested is DURABLE (last_reason): the owner's END stays ungated after a power cut, an automatic end stays gated
"""),
     _blk(r"""
              // the cause of an end already requested is DURABLE (last_reason): the owner's END is not held by the lease's own import test after a power cut, an automatic end is (the raise of register 230
              // itself passes the safe-release gate T_cur either way: WS-09)
""")),
    (_blk(r"""
          // an end already requested (RESTORING): owner_end = its durable cause is the owner's END (kept in last_reason, loaded at boot); the owner's END is
          // never gated, an automatic end is gated again on every attempt (a retry after a comms failure, a restore found owed at boot)
"""),
     _blk(r"""
          // an end already requested (RESTORING): owner_end = its durable cause is the owner's END (kept in last_reason, loaded at boot); the owner's END skips the lease's own import test (restore_gate),
          // an automatic end passes it again on every attempt (a retry after a comms failure, a restore found owed at boot). WS-09: since R1 the raise of register 230 passes the safe-release gate T_cur
          // for both (r1_legacy_raise_230), so even the owner's END is HELD when the import has no room for it
""")),
    (_blk(r"""
          // The owner's END while an automatic end is already requested (a held restore) turns the cause into the owner's: never gated, durable (committed above).
"""),
     _blk(r"""
          // The owner's END while an automatic end is already requested (a held restore) turns the cause into the owner's: it skips the lease's own import test (the safe-release gate T_cur still decides the raise of
          // register 230: WS-09), durable (committed above).
""")),
    (_blk(r"""
  # The owner's explicit end: immediate and never gated (it can raise the grid import by the difference of the charger power).
"""),
     _blk(r"""
  # The owner's explicit end: immediate, it skips the lease's own import test (it can raise the grid import by the difference of the charger power), but the raise of register 230 passes the safe-release gate
  # T_cur like every other raise (WS-09: the text of contract FW-006 says the same; there is no further END condition beyond the gate).
""")),
    (_blk(r"""
            else if (import_ceiling_w < 0) reason = ecco_gentle::R_PLAN_BAD_IMPORT;
"""),
     _blk(r"""
            else if (import_ceiling_w < 0) reason = ecco_gentle::R_PLAN_BAD_IMPORT;
            // WS-10 (contract FW-021): the plan hand-over is refused while the recovery latch is set (a terminated lease takes no plan input); the previous plan stays in force and keeps ageing
            else if (ecco_r1::urm_latch(ecco_r1::r1_rt().urm)) reason = ecco_r1::R_F4_LATCHED;
""")),
    (_blk(r"""
              id(gentle_charge_note).execute((int) reason, std::string("plan refused; the previous plan stays in force and keeps ageing"));
"""),
     _blk(r"""
              id(gentle_charge_note).execute(reason == ecco_r1::R_F4_LATCHED ? (int) ecco_gentle::R_NOT_ACTIVE : (int) reason,
                                             std::string(reason == ecco_r1::R_F4_LATCHED ? "plan refused (R_F4_LATCHED): the recovery latch is set; the previous plan stays in force and keeps ageing" : "plan refused; the previous plan stays in force and keeps ageing"));
""")),
    (_blk(r"""
    # ECCO R1 (WP1, contract SV-003): the start inhibits, RESTRICTIVE ONLY. kind SKIP_TONIGHT, HOLD_BATTERY or PREPARE_POWER_CUT; until_epoch 0 clears. Stored durably by the pump
    # (a 16 byte record); an inhibit never ends a lease that is already running. RAM only here.
"""),
     _blk(r"""
    # ECCO R1 (WP1, contract SV-003): the start inhibits, RESTRICTIVE OR CLEARING (WS-11): a call can only SET an inhibit that stops STARTs or CLEAR one (until_epoch 0 clears it; any caller may, there is no arm).
    # It can never start or raise anything: a cleared inhibit leaves every other START refusal and the safe-release gate in force. kind SKIP_TONIGHT, HOLD_BATTERY or PREPARE_POWER_CUT. Stored durably by the pump
    # (a 16 byte record); an inhibit never ends a lease that is already running. RAM only here.
""")),
    (_blk(r"""
                if (id(free_power_operation_in_progress) || id(dump_operation_in_progress)) {
                  ESP_LOGW("ecco_r1", "R2 terminate-in-place deferred: a Free Power or Dump transaction is on the bus");
                  return;
                }
"""),
     _blk(r"""
                if (id(free_power_operation_in_progress) || id(dump_operation_in_progress) || id(reg244_apply_in_progress)) {
                  ESP_LOGW("ecco_r1", "R2 terminate-in-place deferred: a Free Power, Dump or register 244 transaction is on the bus");
                  return;
                }
""")),
    (_blk(r"""
                if (declined) {
                  ESP_LOGW("ecco_r1", "R2 terminate-in-place deferred: the durable clear of a Free Power or Dump marker failed; the runtime asks again");
                  return;
                }
"""),
     _blk(r"""
                // F-16 (round 2): an open register 244 proof transaction is retired the same way (the recovery manager has set register 244 to zero export; its restore to the snapshot is a raise of export that
                // the latch must not allow, and an open obligation would keep the re-activation readiness at OBLIGATION_OPEN while the latch refuses its restore)
                if ((id(reg244_snapshot_valid) || id(reg244_marker_state) != ecco_durable::MARKER_CLEAR) && !id(reg244_recovery_metadata_corrupt)) {
                  ecco_durable::ValidMarker cleared{ecco_durable::VALID_MARKER_MAGIC, ecco_durable::MARKER_CLEAR};
                  if (ecco_durable::commit_record(ecco_durable::key_for(ecco_durable::REG244_VALID_TAG), cleared)) {
                    id(reg244_marker_state) = ecco_durable::MARKER_CLEAR;
                    id(reg244_snapshot_valid) = false;
                    id(reg244_last_applied_valid) = false;
                    id(manual_config_write_enable).turn_off();
                    id(reg244_last_result).publish_state("ENDED IN PLACE by the recovery manager - the register 244 proof transaction is closed and nothing was written; register 244 is kept as the recovery manager left it");
                    changed = true;
                  } else {
                    declined = true;
                  }
                }
                if (declined) {
                  ESP_LOGW("ecco_r1", "R2 terminate-in-place deferred: the durable clear of a Free Power, Dump or register 244 marker failed; the runtime asks again");
                  return;
                }
""")),
    )


def pre_fixfw2_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly fixfw2's edits undone (a reverter of chain entry fixfw2): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_fixfw2_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_fixfw2_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
