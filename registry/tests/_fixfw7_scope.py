"""fixfw7 (the firmware lane, round 7: the part I review findings of 16 Dec 2026; chain entry after fixfw6). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML, exact (before, after) pairs generated from the real diff and round-trip checked:
  (a) FW7-01 / F2-01 the partial Dump restore (the raise held only for the unknown battery reading) publishes "RESTORE DEFERRED - register 244 is restored" only when it is true (the pre-read succeeded, register 244 is proven out of
      Allow Export, no block write failed); every other failure keeps the "RESTORE WRITE FAILED" text with its containment suffix;
  (b) FW7-02 / F2-02 a restore whose raise is held for the unknown battery reading decides no FOREIGN value (no lockout, the retries go on); the full attempt that follows decides it; an external change found on the way is named in the status;
  (c) FW7-04 / F2-04 the read of the inverter clock states the UTC offset of the dongle's clock it was taken under and the 1 s tick states the offset now and asks the view with it (a DST step then drops the view for the rest of the 90 s).
No global, script, sensor, interval, durable commit or Modbus operation is added or removed (measured by the seal helper). ZERO Modbus operation is performed by this module; nothing is installed. The T-008 compile of the firmware must be
regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'fixfw7'

ADDED_FILES = frozenset({
    'registry/tests/_fixfw7_scope.py',
    'registry/tests/test_fixfw7_behaviour.py',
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
                  id(clock_difference_valid) = true;
                  ecco_r1::r1_note_inverter_clock(ecco_r1::r1_rt(), millis(), difference);
"""),
     _blk(r"""
                  id(clock_difference_valid) = true;
                  // round 7 (FW7-04, part I review F2-04): the read is a view only under the UTC offset of the dongle's clock it was taken under (a DST step moves the local time by an hour; the inverter does not follow)
                  ecco_r1::r1_note_inverter_clock(ecco_r1::r1_rt(), millis(), difference, ecco_r1::r1_utc_offset_s(ntp_seconds, (uint32_t) now.timestamp));
""")),
    (_blk(r"""
            f.inv_view_ok = ecco_r1::r1_inverter_clock_fresh(rt, ms);
            f.inv_view_diff_s = rt.inv_clock_diff_s;
"""),
     _blk(r"""
            f.utc_offset_s = wall.is_valid() ? ecco_r1::r1_utc_offset_s((int32_t) (wall.hour * 3600 + wall.minute * 60 + wall.second), (uint32_t) wall.timestamp) : 0;  // round 7 (FW7-04): the dongle's UTC offset now
            f.inv_view_ok = ecco_r1::r1_inverter_clock_fresh(rt, ms, f.utc_offset_s);  // ... a read of the inverter clock is a view only under the offset it was taken under (a DST step)
            f.inv_view_diff_s = rt.inv_clock_diff_s;
""")),
    (_blk(r"""
                if (id(dump_restore_pre_ok) && !id(dump_write_failed) &&
                    (id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2)) {
"""),
     _blk(r"""
                // round 7 (FW7-02, part I review F2-02): a restore whose raise is held for the unknown battery reading is a PARTIAL one and decides no FOREIGN value (no lockout, no "restored and verified"): the powers stay contained, the retries go on, and the full attempt that follows decides
                if (id(dump_restore_pre_ok) && !id(dump_write_failed) && !id(r1_dump_raise_held) &&
                    (id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2)) {
""")),
    (_blk(r"""
                        id(dump_status).publish_state(
                          id(r1_dump_raise_held) ?
                            std::string("RESTORE DEFERRED - register 244 is restored (no export); the slot powers stay at the 500 W floor until the battery reading is known; will retry automatically") :
                            std::string("RESTORE WRITE FAILED - inverter did not respond or refused; snapshot retained; will retry automatically with backoff") + contained
                        );
"""),
     _blk(r"""
                        // round 7 (FW7-01, part I review F2-01): the DEFERRED text says what it says only when it is true: the pre-read succeeded, register 244 is proven out of Allow Export (export_unverified false) and no block write failed;
                        // every other failure keeps the WRITE FAILED text with its containment suffix. FW7-02: an external value found on the way is named, not hidden (it is decided by the full attempt that follows)
                        const bool deferred_ok = id(r1_dump_raise_held) && id(dump_restore_pre_ok) && !id(dump_export_unverified) && !id(dump_restore_block_failed);
                        const bool external = id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2;
                        id(dump_status).publish_state(
                          deferred_ok ?
                            (external ?
                              std::string("RESTORE DEFERRED - an external change was found and is NOT overwritten; ECCO's own slot powers stay at the 500 W floor until the battery reading is known; will retry automatically") :
                              std::string("RESTORE DEFERRED - register 244 is restored (no export); the slot powers stay at the 500 W floor until the battery reading is known; will retry automatically")) :
                            std::string("RESTORE WRITE FAILED - inverter did not respond or refused; snapshot retained; will retry automatically with backoff") + contained
                        );
""")),
    )


def pre_fixfw7_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly fixfw7's edits undone (a reverter of chain entry fixfw7): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_fixfw7_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_fixfw7_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
