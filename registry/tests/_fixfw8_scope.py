"""fixfw8 (the firmware lane, round 8: the part J review finding V3-02 of 17 Dec 2026; chain entry after fixfw7). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML, ONE exact (before, after) pair generated from the real diff and round-trip checked:
  (a) FW8-02 / V3-02 the partial Dump restore (the raise held only for the unknown battery reading) says "register 244 is restored (no export)" only when the owner's ORIGINAL register 244 is not 0 (Allow Export); with an original of 0
      it says that register 244 is back at the original Allow Export setting (same family prefix RESTORE DEFERRED, same pins: at most 240 characters).
No global, script, sensor, interval, durable commit or Modbus operation is added or removed (measured by the seal helper). ZERO Modbus operation is performed by this module; nothing is installed. The T-008 compile of the firmware must be
regenerated after this edit (the generated source holds the YAML and the headers; the headers changed too: FW8-01).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'fixfw8'

ADDED_FILES = frozenset({
    'registry/tests/_fixfw8_scope.py',
    'registry/tests/test_fixfw8_behaviour.py',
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
                        const bool external = id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2;
                        id(dump_status).publish_state(
                          deferred_ok ?
                            (external ?
                              std::string("RESTORE DEFERRED - an external change was found and is NOT overwritten; ECCO's own slot powers stay at the 500 W floor until the battery reading is known; will retry automatically") :
                              std::string("RESTORE DEFERRED - register 244 is restored (no export); the slot powers stay at the 500 W floor until the battery reading is known; will retry automatically")) :
                            std::string("RESTORE WRITE FAILED - inverter did not respond or refused; snapshot retained; will retry automatically with backoff") + contained
                        );
"""),
     _blk(r"""
                        const bool external = id(dump_restore_foreign_mask) != 0 || id(dump_restore_244_action) == 2;
                        // round 8 (FW8-02, part J review V3-02): "no export" is true only when the owner's ORIGINAL register 244 is not Allow Export (not 0); with an original of 0 (Allow Export, accepted at START) register 244 is simply back at that original
                        id(dump_status).publish_state(
                          deferred_ok ?
                            (external ?
                              std::string("RESTORE DEFERRED - an external change was found and is NOT overwritten; ECCO's own slot powers stay at the 500 W floor until the battery reading is known; will retry automatically") :
                              (id(dump_snapshot_reg244) != 0 ?
                                std::string("RESTORE DEFERRED - register 244 is restored (no export); the slot powers stay at the 500 W floor until the battery reading is known; will retry automatically") :
                                std::string("RESTORE DEFERRED - register 244 is back at the original Allow Export setting; the slot powers stay at the 500 W floor until the battery reading is known; will retry automatically"))) :
                            std::string("RESTORE WRITE FAILED - inverter did not respond or refused; snapshot retained; will retry automatically with backoff") + contained
                        );
""")),
    )


def pre_fixfw8_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly fixfw8's edits undone (a reverter of chain entry fixfw8): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_fixfw8_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_fixfw8_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
