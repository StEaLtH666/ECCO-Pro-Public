"""fw25 (pull request 96, the firmware candidate: the Dump loop silent after the recovery latch DUMP-7, the planned stop at a lowered night target D7 and the bounded re-raise after a forced decrease RR1; chain entry after rmp26c). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML, eight exact (before, after) pairs generated from the real diff against the merge of pull request 94 (26d0ce63, the base of the whole lane) and round-trip checked. The entry covers the WHOLE RANGE of the lane, from that merge to the
final firmware text of pull request 96 (the eight commits of the lane, the three residual commits and every later commit that edits the firmware YAML); it names the range and never copies a count from an older note (registry/tests/test_fw25_scope_delta.py pins the delta below):
  (a) TWO RAM-only globals (restore_value: no, initial 0): gentle_rr_ok_ticks and gentle_rr_step_a (RR1 and its review fix FW-R8);
  (b) the Dump controller's entry script returns early while the recovery latch is set (DUMP-7), and (c) and (d) the two checks "the lease is no longer live" of the Dump loop read the same latch (stricter only: the recovery manager owns every inverter write while the latch is set);
  (e) the Gentle tick clears gentle_rr_ok_ticks when it resets its counters, (f) keeps the stable-margin tracker of the bounded re-raise, (g) waits for the planned stop to be VERIFIED before a lease ends at a lowered plan target (D7, at most 60 s of one stay and 16 lease ticks),
  and (h) asks a raise after a forced decrease only when the import has had its margin for 300 s and then by at most 20 A (RR1); every other request goes to check_request() as before.
The measured counts of the chain (scripts, sensors, buttons, intervals, Modbus reads and writes, durable call sites, substitutions, includes, banned tokens) are declared by the chain entry: only the two globals are new. The runtime header firmware/include/ecco_r1_runtime.h changed too; it is not a chain-pinned artifact
(its eight new RAM-only fields and eight new constants are pinned by registry/tests/test_fw25_scope_delta.py). ZERO Modbus operation is performed by this module; nothing is installed. The T-008 compile of the firmware must be regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'fw25'

ADDED_FILES = frozenset({
    'registry/tests/_fw25_scope.py',
    'registry/tests/fw25_latch_window_harness.cpp',
    'registry/tests/fw25_reraise_harness.cpp',
    'registry/tests/fw25_target_stop_harness.cpp',
    'registry/tests/test_fw25_comments.py',
    'registry/tests/test_fw25_dump_latch.py',
    'registry/tests/test_fw25_reraise.py',
    'registry/tests/test_fw25_scope_delta.py',
    'registry/tests/test_fw25_target_stop.py',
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
  - id: gentle_protect_fail_count
    type: uint8_t
    restore_value: no
    initial_value: '0'
"""),
     _blk(r"""
  - id: gentle_protect_fail_count
    type: uint8_t
    restore_value: no
    initial_value: '0'
  # fw25 (RR1): consecutive 15 s ticks with a fresh CT and import margin since the last write of register 230 (see ecco_r1::r1_reraise_track). RAM only: a reboot ends the lease by the hold rule.
  - id: gentle_rr_ok_ticks
    type: uint8_t
    restore_value: no
    initial_value: '0'
  # fw25 (FW-R8): the size of the step (amps) the margin of the last tick was tested for; a count earned on a smaller step starts again when the tested step grows. RAM only, 0 when nothing is owed.
  - id: gentle_rr_step_a
    type: uint16_t
    restore_value: no
    initial_value: '0'
""")),
    (_blk(r"""
          // Defensive - mirrors the watchdog's own outer guard, so this
          // script is also safe to call directly (e.g. from tests).
          if (!id(dump_active_persisted) || id(dump_restore_requested) ||
              id(dump_operation_in_progress) || id(dump_recovery_metadata_corrupt)) {
            return;
          }
"""),
     _blk(r"""
          // Defensive - mirrors the watchdog's own outer guard, so this
          // script is also safe to call directly (e.g. from tests).
          // fw25 (DUMP-7): and never while the recovery latch is set. The recovery manager owns every inverter write from the moment the latch is
          // set until it closes this lease (a few seconds, longer when reads fail): the lease flags above are still true in that gap, so without
          // this term the controller could raise or lower the battery ceiling after the owner's STOP or an emergency stop. Stricter only.
          if (!id(dump_active_persisted) || id(dump_restore_requested) ||
              id(dump_operation_in_progress) || id(dump_recovery_metadata_corrupt) ||
              ecco_r1::urm_latch(ecco_r1::r1_rt().urm)) {
            return;
          }
""")),
    (_blk(r"""
                      // evidence commit, no R3 read, no write - the controller never writes
                      // once a lease is ending, restoring or stopped.
                      if (!id(dump_active_persisted) || id(dump_restore_requested) || id(dump_operation_in_progress) ||
                          id(dump_recovery_metadata_corrupt) || !id(dump_snapshot_valid) ||
                          id(dump_marker_state) != ecco_durable::MARKER_RESTORE_REQUIRED) {
                        id(dump_controller_write_cancelled) = true;
                        return;
"""),
     _blk(r"""
                      // evidence commit, no R3 read, no write - the controller never writes
                      // once a lease is ending, restoring or stopped.
                      // fw25 (DUMP-7): the recovery latch is part of "the lease is no longer live" (see the entry of this script).
                      if (!id(dump_active_persisted) || id(dump_restore_requested) || id(dump_operation_in_progress) ||
                          id(dump_recovery_metadata_corrupt) || !id(dump_snapshot_valid) ||
                          id(dump_marker_state) != ecco_durable::MARKER_RESTORE_REQUIRED ||
                          ecco_r1::urm_latch(ecco_r1::r1_rt().urm)) {
                        id(dump_controller_write_cancelled) = true;
                        return;
""")),
    (_blk(r"""
                              (!id(dump_active_persisted) || id(dump_restore_requested) || id(dump_operation_in_progress) ||
                               id(dump_recovery_metadata_corrupt) || !id(dump_snapshot_valid) ||
                               id(dump_marker_state) != ecco_durable::MARKER_RESTORE_REQUIRED)) {
                            id(dump_controller_write_cancelled) = true;
                          }
"""),
     _blk(r"""
                              (!id(dump_active_persisted) || id(dump_restore_requested) || id(dump_operation_in_progress) ||
                               id(dump_recovery_metadata_corrupt) || !id(dump_snapshot_valid) ||
                               id(dump_marker_state) != ecco_durable::MARKER_RESTORE_REQUIRED ||
                               ecco_r1::urm_latch(ecco_r1::r1_rt().urm))) {
                            id(dump_controller_write_cancelled) = true;
                          }
""")),
    (_blk(r"""
            id(gentle_alert) = 0;
            id(gentle_protect_fail_count) = 0;
            id(gentle_last_drop_w) = 0;
            // Phase 3a: a stop never outlives the lease. With no lease the stop trackers rest; a stop record still owed (the lease cleared before the source was
"""),
     _blk(r"""
            id(gentle_alert) = 0;
            id(gentle_protect_fail_count) = 0;
            id(gentle_rr_ok_ticks) = 0;
            id(gentle_last_drop_w) = 0;
            // Phase 3a: a stop never outlives the lease. With no lease the stop trackers rest; a stop record still owed (the lease cleared before the source was
""")),
    (_blk(r"""
          bool jump = soc_ok && id(gentle_prev_soc) != 255 && ecco_gentle::soc_jump(id(gentle_prev_soc), soc);
          if (soc_ok) id(gentle_prev_soc) = soc;
          // An operator lockout, an unreadable record or a transaction in flight: no decision this tick.
          if (id(gentle_recovery_metadata_corrupt) || id(gentle_operator_needed)) {
"""),
     _blk(r"""
          bool jump = soc_ok && id(gentle_prev_soc) != 255 && ecco_gentle::soc_jump(id(gentle_prev_soc), soc);
          if (soc_ok) id(gentle_prev_soc) = soc;
          // fw25 (RR1): the stable-margin tracker of the bounded re-raise (ecco_r1::r1_reraise_track). One count per 15 s tick, kept BEFORE any early return below so that a busy tick still
          // looks at the CT; only an ACTIVE lease counts, and a stale CT, a failed margin test or a write of register 230 in the last 90 s starts the count again.
          {
            bool rr_active = id(gentle_active_persisted) && !id(gentle_restore_requested) && !id(gentle_holding);
            uint32_t rr_since_write_s = id(gentle_last_write_ms) == 0 ? ecco_gentle::kNever : (uint32_t) (ms - id(gentle_last_write_ms)) / 1000u;
            // review FW-R3 and FW-R8: the margin is tested for the step the raise would really take (the plan's request, at most 20 A, but at least up to the effective floor) and NEVER for less than the ordinary
            // 20 A step: a count earned on a 5 A step proves nothing for the 20 A step that a later, larger plan then takes. The count also starts again when the tested step GROWS from one tick to the next
            // (a plan floor that rises during the count): the steps tested in a running count never grow, so the count has been earned on the step that is taken.
            uint16_t rr_to = ecco_r1::r1_reraise_target(id(gentle_plan_request), id(gentle_v_a), ecco_gentle::effective_floor(id(gentle_floor_a), id(gentle_plan_floor)));
            uint16_t rr_step_to = (uint16_t) (in_force + ecco_r1::kReraiseStepA);
            if (rr_to > rr_step_to) rr_step_to = rr_to;
            uint16_t rr_step_cap = (uint16_t) std::min((int) rr_step_to, (int) id(gentle_orig_a));
            int32_t rr_rise_w = ecco_gentle::expected_drop_w(rr_step_cap, in_force);
            uint8_t rr_ok = (rr_active && rr_step_to <= id(gentle_rr_step_a)) ? id(gentle_rr_ok_ticks) : (uint8_t) 0;
            id(gentle_rr_step_a) = rr_active ? rr_step_to : (uint16_t) 0;
            id(gentle_rr_ok_ticks) = rr_active ? ecco_r1::r1_reraise_track(rr_ok, ct_ok, mean_w, latest_w, id(gentle_import_ceiling_w), rr_rise_w, rr_since_write_s) : (uint8_t) 0;
          }
          // An operator lockout, an unreadable record or a transaction in flight: no decision this tick.
          if (id(gentle_recovery_metadata_corrupt) || id(gentle_operator_needed)) {
""")),
    (_blk(r"""
          t.soc_jump = jump;
          t.target_reached = soc_ok && id(gentle_plan_target) != 0 && soc >= id(gentle_plan_target);
          t.charging_over = charging_over;
          t.verify_failed = id(gentle_verify_failed);
"""),
     _blk(r"""
          t.soc_jump = jump;
          t.target_reached = soc_ok && id(gentle_plan_target) != 0 && soc >= id(gentle_plan_target);
          // fw25 (D7): at a plan target below the running slot's own target the planned stop (F4) is asked 20 s after the target is met. The lease used to end on the first reading at the
          // target and so beat that stop. Now this ONE end waits until the stop is VERIFIED: for at most 60 s of one continuous stay at the target (the clock restarts when the reading leaves the
          // target) and for at most 16 lease ticks (4 minutes) at the target in all per lease (ecco_r1::r1_target_stop_wait); every other end is untouched, and where the stop does not apply nothing
          // waits. A stop not verified in time is written to the event line once by the runtime and the lease ends as before. Review fixes: this tick first notes the target as seen and counts itself
          // (ecco_r1::r1_target_stop_mark: a battery frame can land between the last 1 s pass and this tick; the mark also writes the 60 s event when it is the first to see the 60 s), and the runtime
          // remembers that the stop applied on the last fresh slot table (the table is unknown for about 6 s of every minute while the settings poll runs).
          if (t.target_reached) {
            ecco_r1::R1Facts &r1w = ecco_r1::r1_facts();
            r1w.now_ms = ms;
            ecco_r1::r1_target_stop_mark(ecco_r1::r1_rt(), r1w);
            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) t.target_reached = false;
          }
          t.charging_over = charging_over;
          t.verify_failed = id(gentle_verify_failed);
""")),
    (_blk(r"""
          if (id(gentle_plan_request) != 0 && id(gentle_plan_seq) > id(gentle_plan_eval_seq) && id(gentle_plan_have) && id(gentle_p_a) == id(gentle_v_a) &&
              (id(gentle_stop_state) == ecco_gentle::SS_NONE || id(gentle_stop_state) == ecco_gentle::SS_AT_MINIMUM)) {
            id(gentle_tick_action) = 3;
            id(gentle_tick_req) = id(gentle_plan_request);
            id(gentle_tick_src) = ecco_gentle::SRC_PLAN;
          }
      - if:
"""),
     _blk(r"""
          if (id(gentle_plan_request) != 0 && id(gentle_plan_seq) > id(gentle_plan_eval_seq) && id(gentle_plan_have) && id(gentle_p_a) == id(gentle_v_a) &&
              (id(gentle_stop_state) == ecco_gentle::SS_NONE || id(gentle_stop_state) == ecco_gentle::SS_AT_MINIMUM)) {
            // fw25 (RR1): after a forced decrease in this lease a RAISE is asked only when the import has had its margin for 300 s, and then by at most 20 A (more only where the effective floor needs it,
            // never beyond the ordinary 40 A; ecco_r1::r1_reraise_request). Until the margin is proven nothing is asked this tick (0) and the plan stays unjudged, so the next tick looks again. Where no
            // step can be made at all (the step the plan needs is more than the ordinary 40 A above the current) the plan's own request goes to check_request() as before, which refuses it and logs the
            // reason (FW-R9). A request that is not a raise, or any request in a lease with no forced decrease, goes to check_request() exactly as before.
            uint16_t rr_req = ecco_r1::r1_reraise_request(id(gentle_plan_request), id(gentle_v_a), id(gentle_forced_writes), id(gentle_rr_ok_ticks),
                                                          ecco_gentle::effective_floor(id(gentle_floor_a), id(gentle_plan_floor)));
            if (rr_req != 0) {
              id(gentle_tick_action) = 3;
              id(gentle_tick_req) = rr_req;
              id(gentle_tick_src) = ecco_gentle::SRC_PLAN;
            }
          }
      - if:
""")),
)


def pre_fw25_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly fw25's edits undone (a reverter of chain entry fw25): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_fw25_firmware.edits = FIRMWARE_EDITS


def add_fw25_firmware(text: str) -> str:
    """Applies fw25's edits to the firmware YAML as of the entry before (the round trip)."""
    return _apply(text, FIRMWARE_EDITS, FIRMWARE_REL)


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_fw25_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
