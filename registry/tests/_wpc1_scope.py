"""wpc1 (work package WP5, integrated control: the Gentle nightly scheduler, the configured target and window, the display-only TOU defaults and the start-inhibit sync; offline, nothing installed).
ADDED: the two Home Assistant packages (ecco_gentle_nightly.yaml, ecco_start_inhibit_sync.yaml), the TOU defaults data file (registry/tou_defaults.yaml), the shared test rig and the two suites, and this
module. CHAIN-PINNED edit: the deployment manifest (two stanzas with their comment blocks). ZERO firmware, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation. The packages REQUEST only:
the nightly scheduler asks the guarded Gentle start script once per window; the sync calls the restrictive-only ESPHome action set_start_inhibit (added by the firmware work package; until then every call
fails and nothing else happens); neither writes an inverter register, a TOU slot target or any dongle number, switch or button. The TOU defaults are data for display, never written, never a recovery value.

Same technique as the earlier post-export scope modules: the verbatim manifest edit is held HERE as an exact (before, after) pair, round-trip-checked, and the reverter raises unless the edit is
present exactly once. The post-export chain entry `wpc1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES; registry/tests/_pex.py) carries it; its fingerprint is sealed with _pex.sealed and must be
sealed again (registry/tests/_scope_chain.py, the `fingerprint` literal of WPC1) if another entry merges first, and its manifest checkpoint recomputed if that entry edits the manifest. Its parent is
rpn1 on this branch (the integrator re-links it behind whatever the integrated tree holds and re-seals it: scratch/reseal.py of the baseline).

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

ID = 'wpc1'

ADDED_FILES = frozenset({
    'home-assistant/packages/ecco_gentle_nightly.yaml',
    'home-assistant/packages/ecco_start_inhibit_sync.yaml',
    'registry/tou_defaults.yaml',
    'home-assistant/tests/_wp5_sim.py',
    'home-assistant/tests/test_ecco_gentle_nightly.py',
    'home-assistant/tests/test_ecco_start_inhibit_sync.py',
    'registry/tests/_wpc1_scope.py',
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

  # Gentle nightly scheduler - wpc1 (NOT installed, NOT LIVE-PROVEN). The configured Gentle target and window from the live TOU table (HA-100 to HA-102), the effective target that is never above the configured target (HA-107, HA-108),
  # the display-only TOU defaults entity 100,5,5,5,5,5 (HA-109: never written, never a recovery value, never an enforced minimum) and the nightly start request (HA-112): ONE request per window to the guarded Gentle start script, refused by the
  # recovery latch, readiness, an override, an open lease, a missed run (R9) and a clock change. It REQUESTS only: no register, no dongle button, no END, Force, Accept or recovery call. Needs the Gentle package, ecco_plan_helpers.yaml,
  # ecco_time_trust.yaml and the safety package of work package WP2 (latch HA-001, readiness HA-005, the automation switch and the commissioning session switch); without them every condition reads unavailable and nothing is asked. Install with a FULL
  # Home Assistant restart: the R9 capture of the start time runs on the start event only.
  - source: home-assistant/packages/ecco_gentle_nightly.yaml
    destination: /config/packages/ecco_gentle_nightly.yaml
    method: ssh_file_copy
    restart_required: true

  # Start-inhibit sync - wpc1 (NOT installed, NOT LIVE-PROVEN; safety-critical choice SC-7). Tells the dongle which start overrides (Hold battery, Prepare for power cut, Skip tonight) are running, through the restrictive-only ESPHome action
  # set_start_inhibit(kind, until_epoch) that the firmware package adds; the dongle then refuses a START from any caller while the inhibit holds and never ends a lease that is already running. Needs ecco_plan_helpers.yaml and a firmware that declares
  # that action (until then every call fails, the sync age grows and nothing else happens). Install with a Home Assistant restart.
  - source: home-assistant/packages/ecco_start_inhibit_sync.yaml
    destination: /config/packages/ecco_start_inhibit_sync.yaml
    method: ssh_file_copy
    restart_required: true

dashboard:
""")),
)


def pre_wpc1_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly wpc1's edit undone (a reverter of chain entry wpc1, PEX): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_wpc1_manifest.edits = MANIFEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_wpc1_manifest(text: str) -> str:
    """Applies wpc1's edit to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned file this entry edits, with its reverter (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_wpc1_manifest,
}
