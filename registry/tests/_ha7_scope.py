"""ha7 (the dashboard lane of the owner's final dashboard decisions of 16 Dec 2026, round 1; chain entry sealed on its lane after fixfw7 and re-linked after fixfw8 by the integrator of part M, when the firmware lane was merged first). Read only, offline, nothing installed.
CHAIN-PINNED edit: deployment/ha-manifest.yaml (registry/tests/_scope_chain.py HA_MANIFEST), exact (before, after) pairs generated from the real diff and round-trip checked:
  one frontend_assets entry registers the Phone Fold card (frontend/ecco-phone-fold-card/dist/ecco-phone-fold-card.js, built by esbuild; resource registration stays manual), and the dashboards comment
  now says eight views (the eighth is Real House, the installed Overview's personalised 3D card unchanged), names the Phone Fold card among the card resources and says that the Production file needs ONE
  host preservation policy entry as well as the Overview's.
The card hosts the weather card and the forecast dampening tile of the Production Intelligence view and folds them behind one heading on a phone (the card's own width under 600 px); it is held open while the
forecast is unavailable, stale or untrusted, calls no service and stores nothing. Without its resource the Intelligence weather section would not be drawn, so the manifest must list it.
No global, script, sensor, interval, durable commit or Modbus operation is touched: every metric of the chain is unchanged (the deltas are empty). ZERO Modbus operation is performed by this module;
nothing is installed. The firmware, the capability record and the three registry data files are untouched.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'ha7'

ADDED_FILES = frozenset({
    'registry/tests/_ha7_scope.py',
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
# dashboard (seven views: Overview, Gentle, Charge and export, Intelligence, Power flow, Settings and Scheduling, System Health; register it with the URL path ecco-production);
# Geek is registered with "Require admin". The new card resources (the frontend_assets below: status strip, scene shell, Charging, Exporting, Controls, Strategy, Power Flow
# chart, Recovery panel, Fold) are registered first; neither dashboard replaces the live one. Production has no Real House 3D card (the scene shell replaces it; the installed
# Overview keeps the card): the host dashboard-guard policy (tools/ecco_dashboard_guard.py make-policy) is made for the Overview file only, and any site layer of the shell's
# scene block (plate pack and routing) is a decision recorded in the UI3 handover.
"""),
     _blk(r"""
# dashboard (eight views: Overview, Gentle, Charge and export, Intelligence, Power flow, Settings and Scheduling, System Health, Real House; register it with the URL path ecco-production);
# Geek is registered with "Require admin". The new card resources (the frontend_assets below: status strip, scene shell, Charging, Exporting, Controls, Strategy, Power Flow
# chart, Recovery panel, Fold, Phone Fold) are registered first; neither dashboard replaces the live one. Production carries the installed Overview's personalised Real House 3D card
# unchanged as its eighth view, Real House (HA7, the owner's final dashboard decision of 16 Dec 2026): the host dashboard-guard policy (tools/ecco_dashboard_guard.py make-policy)
# needs ONE entry for the Production file as well as the Overview's, applied to the render BEFORE the first deploy; any site layer of the shell's scene block (plate pack and routing)
# is a decision recorded in the UI3 handover.
""")),
    (_blk(r"""
    resource_url: /local/ecco/ecco-fold-card.js

firmware:
"""),
     _blk(r"""
    resource_url: /local/ecco/ecco-fold-card.js
  # Phone Fold card - HA7 (the owner's final dashboard decision of 16 Dec 2026; NOT installed, NOT LIVE-PROVEN; read-only): hosts the weather card and the forecast dampening tile of the Production
  # Intelligence view and folds them behind one heading on a phone (the card's own width under 600 px), held open while the forecast is unavailable, stale or untrusted. It hosts the two cards through
  # Home Assistant's own card helper and so must be registered as a module resource before the Production dashboard is applied; without it the Intelligence weather section is not drawn. It calls no
  # service and stores nothing. Built by esbuild from frontend/ecco-phone-fold-card (deterministic, one file). Resource registration stays a manual step.
  - source: frontend/ecco-phone-fold-card/dist/ecco-phone-fold-card.js
    destination: /config/www/ecco/ecco-phone-fold-card.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-phone-fold-card.js

firmware:
""")),
)


def pre_ha7_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly ha7's edits undone (a reverter of chain entry ha7): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_ha7_manifest.edits = MANIFEST_EDITS


def add_ha7_manifest(text: str) -> str:
    """Applies ha7's edits to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_ha7_manifest,
}
