"""ui4 (the dashboard phone-height lane of the v1 release candidate, round 4; chain entry after uifix). Read only, offline, nothing installed.
CHAIN-PINNED edit: deployment/ha-manifest.yaml (registry/tests/_scope_chain.py HA_MANIFEST), exact (before, after) pairs generated from the real diff and round-trip checked:
  one frontend_assets entry registers the Fold card (frontend/ecco-fold-card/ecco-fold-card.js, a single dependency-free ES module with no build step; resource registration stays manual),
  and the dashboards comment names it among the card resources that are registered before the Production dashboard is applied.
The card folds the READ-ONLY legacy display tiles of the Production dashboard (the Intelligence tariff tiles; the System Health electrical detail and daily totals) behind one heading each, so the
phone pages are shorter. It reads no entity, calls no service and stores nothing; a tile with any control is never folded (the card refuses it by itself and a repository test runs that code over the
generated dashboards). Without its resource a folded tile would not be drawn, so the manifest must list it.
No global, script, sensor, interval, durable commit or Modbus operation is touched: every metric of the chain is unchanged (the deltas are empty). ZERO Modbus operation is performed by this module;
nothing is installed. The firmware, the capability record and the three registry data files are untouched.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'ui4'

ADDED_FILES = frozenset({
    'registry/tests/_ui4_scope.py',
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


# ---- (chain-pinned edit) deployment/ha-manifest.yaml ----
MANIFEST_REL = 'deployment/ha-manifest.yaml'
MANIFEST_EDITS = (
    (_blk(r"""
# chart, Recovery panel) are registered first; neither dashboard replaces the live one. Production has no Real House 3D card (the scene shell replaces it; the installed
"""),
     _blk(r"""
# chart, Recovery panel, Fold) are registered first; neither dashboard replaces the live one. Production has no Real House 3D card (the scene shell replaces it; the installed
""")),
    (_blk(r"""
    resource_url: /local/ecco/ecco-recovery-panel-card.js

firmware:
"""),
     _blk(r"""
    resource_url: /local/ecco/ecco-recovery-panel-card.js
  # Fold card - UI4 (dashboard phone-height lane; NOT installed, NOT LIVE-PROVEN; read-only): folds the READ-ONLY legacy display tiles of the Production dashboard (the Intelligence tariff tiles,
  # the System Health electrical detail and daily totals) behind one heading each, closed by default on a phone and a tablet. It hosts the tiles through Home Assistant's own card helper and so must be
  # registered as a module resource before the Production dashboard is applied; without it those tiles are not drawn. It reads no entity, calls no service and stores nothing; a tile with any control is
  # never folded. A single dependency-free ES module (no dist build step). Resource registration stays a manual step.
  - source: frontend/ecco-fold-card/ecco-fold-card.js
    destination: /config/www/ecco/ecco-fold-card.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-fold-card.js

firmware:
""")),
)


def pre_ui4_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly ui4's edits undone (a reverter of chain entry ui4): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_ui4_manifest.edits = MANIFEST_EDITS


def add_ui4_manifest(text: str) -> str:
    """Applies ui4's edits to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_ui4_manifest,
}
