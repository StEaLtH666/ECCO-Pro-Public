"""ui3 (the dashboard phase 2 of the v1 release candidate, lane UI3; chain entry after fixfw1). Read only, offline, nothing installed.
CHAIN-PINNED edit: deployment/ha-manifest.yaml (registry/tests/_scope_chain.py HA_MANIFEST), exact (before, after) pairs generated from the real diff and round-trip checked:
  the dashboards comment now describes the seven Production views, the registration path (ecco-production) and the absence of the Real House 3D card in Production;
  five frontend_assets entries (resource registration stays manual): the scene shell, the Charging, Exporting, Controls and Strategy cards (committed esbuild bundles).
FROZEN edit (PEX): registry/tests/test_fallback_recovery_dashboard.py, two declarations: the generated Production dashboard leaves the declared holders of the reserved entity-id tokens (it no longer
carries the retired legacy Overview cards that held them; nothing is weakened: the list only shrinks to the files that really hold them, and the holder scan itself is untouched); and the one sentence the
suite pins about the Saved profile card follows the card's PC-03 wording (the same check, the same card, the V1 name removed).
No global, script, sensor, interval, durable commit or Modbus operation is touched: every metric of the chain is unchanged (the deltas are empty). ZERO Modbus operation is
performed by this module; nothing is installed. The firmware, the capability record and the three registry data files are untouched.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'ui3'

ADDED_FILES = frozenset({
    'registry/tests/_ui3_scope.py',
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
# Production and Geek dashboards - int1 (WP7; NOT installed, NOT LIVE-PROVEN). Both are GENERATED from ecco_pro.yaml by home-assistant/dashboards/build_product_dashboards.py
# (run it with --write after any change to ecco_pro.yaml), so every existing card is reused byte for byte; ecco_pro.yaml itself is not edited. Production is the everyday
# view (Overview, Intelligence, Settings and Scheduling, System Health); Geek is registered with "Require admin". Each destination needs its own host dashboard-guard policy
# entry (tools/ecco_dashboard_guard.py make-policy) and the three new card resources registered first; neither dashboard replaces the live one.
production_dashboard:
"""),
     _blk(r"""
# Production and Geek dashboards - int1 (WP7; NOT installed, NOT LIVE-PROVEN). Both are GENERATED from ecco_pro.yaml by home-assistant/dashboards/build_product_dashboards.py
# (run it with --write after any change to ecco_pro.yaml), so every kept card is reused byte for byte; ecco_pro.yaml itself is not edited. Production is the everyday
# dashboard (seven views: Overview, Gentle, Charge and export, Intelligence, Power flow, Settings and Scheduling, System Health; register it with the URL path ecco-production);
# Geek is registered with "Require admin". The new card resources (the frontend_assets below: status strip, scene shell, Charging, Exporting, Controls, Strategy, Power Flow
# chart, Recovery panel) are registered first; neither dashboard replaces the live one. Production has no Real House 3D card (the scene shell replaces it; the installed
# Overview keeps the card): the host dashboard-guard policy (tools/ecco_dashboard_guard.py make-policy) is made for the Overview file only, and any site layer of the shell's
# scene block (plate pack and routing) is a decision recorded in the UI3 handover.
production_dashboard:
""")),
    (_blk(r"""
    resource_url: /local/ecco/ecco-power-flow-chart-card.js
  # Recovery panel card - int1 (WP7; NOT installed, NOT LIVE-PROVEN): the Universal Recovery state, record, journal and readiness checks, and the operator controls (restore
"""),
     _blk(r"""
    resource_url: /local/ecco/ecco-power-flow-chart-card.js
  # Scene shell, Charging, Exporting, Controls and Strategy cards - UI3 (dashboard phase 2; NOT installed, NOT LIVE-PROVEN). Each is a built, dependency-free ES module
  # (esbuild bundle, committed dist) that registers one custom element. The scene shell hosts the others by tag name inside its own shadow root (Home Assistant's
  # loadCardHelpers), so all five must be registered as module resources before the Production dashboard is applied. Copying the files and registering the
  # resources stay deliberate manual steps (content-addressed names are the deploy tooling's).
  - source: frontend/ecco-scene-shell/dist/ecco-scene-shell.js
    destination: /config/www/ecco/ecco-scene-shell.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-scene-shell.js
  - source: frontend/ecco-charging-card/dist/ecco-charging-card.js
    destination: /config/www/ecco/ecco-charging-card.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-charging-card.js
  - source: frontend/ecco-exporting-card/dist/ecco-exporting-card.js
    destination: /config/www/ecco/ecco-exporting-card.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-exporting-card.js
  - source: frontend/ecco-controls-card/dist/ecco-controls-card.js
    destination: /config/www/ecco/ecco-controls-card.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-controls-card.js
  - source: frontend/ecco-strategy-card/dist/ecco-strategy-card.js
    destination: /config/www/ecco/ecco-strategy-card.js
    method: ssh_file_copy
    restart_required: false
    resource_registration: manual
    resource_url: /local/ecco/ecco-strategy-card.js
  # Recovery panel card - int1 (WP7; NOT installed, NOT LIVE-PROVEN): the Universal Recovery state, record, journal and readiness checks, and the operator controls (restore
""")),
)


def pre_ui3_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly ui3's edits undone (a reverter of chain entry ui3): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_ui3_manifest.edits = MANIFEST_EDITS


def add_ui3_manifest(text: str) -> str:
    """Applies ui3's edits to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# ---- (PEX frozen edit) registry/tests/test_fallback_recovery_dashboard.py ----
FRD_REL = 'registry/tests/test_fallback_recovery_dashboard.py'
FRD_EDITS = (
    (_blk(r"""
          banned_holders == sorted([dash_rel, GEEK_DASH_REL, PROD_DASH_REL, STATUS_PKG, ACTIONS_PKG, HEALTH_PKG]), str(banned_holders))
"""),
     _blk(r"""
          # UI3 (dashboard phase 2): the generated Production dashboard no longer carries the legacy Overview cards that held these tokens (the Known-Good Profile bar and the
          # Energy Actions card are retired there; the scene shell and the new cards name none), so it leaves the declared holders; ecco_pro.yaml and the generated Geek dashboard stay
          banned_holders == sorted([dash_rel, GEEK_DASH_REL, STATUS_PKG, ACTIONS_PKG, HEALTH_PKG]), str(banned_holders))
""")),
    # UI3 (COPY_AUDIT PC-03): the Saved profile card says "not restored from the saved profile" where it said "not restored by Fallback V1"; the one sentence this suite pins follows it
    (_blk(r"""
          inf["word"] == "MATCHES SAVED PROFILE" and "31 of 31" not in inf["c2"] and "Info-only values differ (not restored by Fallback V1)." in inf["c2"]
""") ,
     _blk(r"""
          inf["word"] == "MATCHES SAVED PROFILE" and "31 of 31" not in inf["c2"] and "Info-only values differ (not restored from the saved profile)." in inf["c2"]
""")),
)


def pre_ui3_frd(text: str) -> str:
    """registry/tests/test_fallback_recovery_dashboard.py with exactly ui3's edit undone (the exact-match reverter of the frozen edit)."""
    return _revert(text, FRD_EDITS, FRD_REL)


pre_ui3_frd.edits = FRD_EDITS


def add_ui3_frd(text: str) -> str:
    return _apply(text, FRD_EDITS, FRD_REL)


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_ui3_manifest,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    FRD_REL: pre_ui3_frd,
}
