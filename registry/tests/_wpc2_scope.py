"""wpc2 (work package WP5, the schedule gate: the recovery latch, other leases and the Dump power cap in front of the two scheduled starts; offline, nothing installed).
ADDED: the Home Assistant package ecco_schedule_gate.yaml, its suite, the cross-package pins suite and this module. CHAIN-PINNED edit: the deployment manifest (one stanza with its comment block).
ZERO edit of the Free Power or Dump to Grid schedule packages or of any of their suites (the gate sits IN FRONT of them: it only turns an armed helper OFF and writes the last-result text), ZERO
firmware, Intelligence, ecco_core or VERSION.yaml byte, ZERO Modbus operation. The package is restrictive only: no button, number, switch or ESPHome call, no turn_on.

Same technique as the earlier post-export scope modules: the verbatim manifest edit is held HERE as an exact (before, after) pair, round-trip-checked, and the reverter raises unless the edit is
present exactly once. The post-export chain entry `wpc2` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES; registry/tests/_pex.py) carries it; its fingerprint is sealed with _pex.sealed and
must be sealed again (the `fingerprint` literal of WPC2) if another entry merges first, and its manifest checkpoint recomputed if that entry edits the manifest. Its parent is wpc1 on this branch
(the integrator re-links it behind whatever the integrated tree holds and re-seals it).

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

ID = 'wpc2'

ADDED_FILES = frozenset({
    'home-assistant/packages/ecco_schedule_gate.yaml',
    'home-assistant/tests/test_ecco_schedule_gate.py',
    'home-assistant/tests/test_ecco_wp5_control_pins.py',
    'registry/tests/_wpc2_scope.py',
})

import hashlib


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


# ---- (chain-pinned edit) deployment/ha-manifest.yaml -------------------------------------------------------------
MANIFEST_REL = 'deployment/ha-manifest.yaml'
MANIFEST_EDITS = (
    (_blk(r"""

dashboard:
"""),
     _blk(r"""

  # Schedule gate - wpc2 (NOT installed, NOT LIVE-PROVEN). One restrictive layer IN FRONT of the Free Power and Dump to Grid schedules, which are not edited: while a schedule is ARMED, a set, unknown or unavailable ECCO recovery latch (HA-001),
  # another open lease, or (Dump only) a scheduled power above the cap (the lower of the owner's supervised proven level and the firmware's headroom below its power ceiling: 7760 W at 8000 W) turns the armed helper OFF and writes why; the schedule scripts
  # treat that as a cancel, also in the middle of a retry. It never presses, stages, writes a register or turns anything on. The firmware's own refusal stays final. Needs ecco_free_power_schedule.yaml, ecco_dump_to_grid_schedule.yaml, ecco_dump_limits.yaml and the
  # safety package of work package WP2 (the latch); without the latch every armed schedule is disarmed (fail closed). Install with a Home Assistant restart.
  - source: home-assistant/packages/ecco_schedule_gate.yaml
    destination: /config/packages/ecco_schedule_gate.yaml
    method: ssh_file_copy
    restart_required: true

dashboard:
""")),
)


def pre_wpc2_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly wpc2's edit undone (a reverter of chain entry wpc2, PEX): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_wpc2_manifest.edits = MANIFEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_wpc2_manifest(text: str) -> str:
    """Applies wpc2's edit to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned file this entry edits, with its reverter (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_wpc2_manifest,
}
