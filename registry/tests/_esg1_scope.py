"""esg1 (EXPORT START THROUGH THE SHARED GATE: the guarded Dump to Grid start is bound to the Export start gate and to an independent confirmation that charging is not active, slice S-C1 of the shared
control integration, owner requirement R-D11; offline, nothing installed). ADDED: the suite and this scope module. CHAIN-PINNED edit: the deployment manifest (one comment block, no stanza). ZERO firmware,
registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation; the guarded start still makes the same calls as before (the two last-result and notification calls and the ONE press of the
existing dongle start button), no staging, no arm, no new service. Existing files edited (none of them chain-pinned or frozen, so no reverter is needed; each is named so a reviewer sees it):
home-assistant/packages/ecco_dump_to_grid_guarded_start.yaml (the binding), home-assistant/tests/_plan_sim.py (a `strptime` function for templates and the healthy facts the guarded start now reads),
home-assistant/tests/test_ecco_plan_enforcement.py and home-assistant/tests/test_ecco_start_bypass_detector.py (the worlds that run the guarded start give it those facts; in the first the pin on what the
guarded start reads is widened to exactly the listed set), and home-assistant/tests/test_ecco_start_gate.py (the gate READERS list gains the guarded Dump start for the EXPORT gate only, in both of its
copies: the one deliberate pin widening this slice makes, as the design names it; the placeholder mutant for it becomes the list-without-it mutant and four more mutants are added).

Same technique as the earlier post-export scope modules: the verbatim manifest edit is held HERE as an exact (before, after) pair, round-trip-checked, and the reverter raises unless the edit is present
exactly once. The post-export chain entry `esg1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES; registry/tests/_pex.py) carries it; its fingerprint is sealed with _pex.sealed and must be sealed
again if another entry merges first (and its manifest checkpoint recomputed if that entry edits the manifest). The entries must be re-sealed in merge order when main's chain moves: 70, 72, 74, csm1,
this one, then the reserve branch.

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

ID = 'esg1'

ADDED_FILES = frozenset({
    'home-assistant/tests/test_ecco_export_start_gated.py',
    'registry/tests/_esg1_scope.py',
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
    restart_required: false

dashboard:
"""),
     _blk(r"""
    restart_required: false

  # Export Start through the shared gate - esg1 (slice S-C1 of the shared control integration, owner requirement R-D11; NOT installed, NOT LIVE-PROVEN). A CHANGE to the guarded Dump to Grid start listed above, not a new file:
  # the same script now refuses, pressing nothing, unless binary_sensor.ecco_export_start_allowed reads on (its FIRST check: GATE_BLOCKED, naming the gate's own blocked_by codes), refuses for 60 s after a Home Assistant start
  # (the start time the Export schedule package captures), keeps its own checks (hold, effective reserve, staged Stop SOC) and, before the press, requires TWO independent readings that charging is not active
  # (CHARGE_NOT_CONFIRMED_OFF: the dongle's three Free Power flags all off, and the measured battery power, whose own unit_of_measurement must read exactly W, not charging by more than 100 W, from a poll no older than 120 s); a reading that cannot be read, is in another unit than W, is stale or contradicts
  # the other refuses (an unreadable Free Power status is never permission to start exporting). THE GATE IS SOFT: the dongle's own Start button bypasses it. Install = replace /config/packages/ecco_dump_to_grid_guarded_start.yaml, check
  # the configuration and reload the scripts (Developer tools, YAML; scripts only; no restart; never while a guarded start runs); it needs ecco_start_gate.yaml, the Export schedule package (R9, for the start time) and
  # ecco_plan_helpers.yaml installed, the owner's go, and its proof card (a refusal run, then one short Start) needs its own go. Nothing but the one script changes. Put the previous file back and reload the scripts to remove it.

dashboard:
""")),
)


def pre_esg1_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly esg1's edit undone (a reverter of chain entry esg1, PEX): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_esg1_manifest.edits = MANIFEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_esg1_manifest(text: str) -> str:
    """Applies esg1's edit to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned file this entry edits, with its reverter (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_esg1_manifest,
}
