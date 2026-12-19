"""lnk1 (the inverter link flag, FW-075; chain entry after ha7). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML, ONE exact (before, after) pair generated from the real diff and round-trip checked:
  (a) the success of the legacy telemetry read (registers 150..196, every 10 s) reports a Modbus answer to the runtime through ecco_r1::r1_legacy_modbus_ok(ecco_r1::r1_rt(), millis()), just before it publishes
      telemetry_online ON. The configuration read (every 60 s, longer than the flag's 30 s window) is deliberately NOT reported.
The runtime header (firmware/include/ecco_r1_runtime.h: r1_purpose_is_modbus, r1_legacy_modbus_ok, the I/O result counts only the operations that went over the Modbus bus), the harness, the wiring suite and the simulator are not chain-pinned.
No global, script, sensor, interval, durable commit or Modbus operation is added or removed (measured by the seal helper). ZERO Modbus operation is performed by this module; nothing is installed. The T-008 compile of the firmware must
be regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'lnk1'

ADDED_FILES = frozenset({
    'registry/tests/_lnk1_scope.py',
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
                        id(telemetry_online).publish_state(true);
                        auto now = id(ntp_time).now();
"""),
     _blk(r"""
                        ecco_r1::r1_legacy_modbus_ok(ecco_r1::r1_rt(), millis());  // FW-075: a legacy telemetry answer is a Modbus answer (the poll runs every 10 s: three tries inside the 30 s window); no new bus traffic
                        id(telemetry_online).publish_state(true);
                        auto now = id(ntp_time).now();
""")),
    )


def pre_lnk1_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly lnk1's edits undone (a reverter of chain entry lnk1): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_lnk1_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_lnk1_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
