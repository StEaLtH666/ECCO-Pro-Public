"""ui3 (the dashboard phase 2 of the v1 release candidate, lane UI3; chain entry after fixfw1). Read only, offline, nothing installed.
CHAIN-PINNED edit: deployment/ha-manifest.yaml (registry/tests/_scope_chain.py HA_MANIFEST), exact (before, after) pairs generated from the real diff and round-trip checked:
  the dashboards comment now describes the seven Production views, the registration path (ecco-production) and the absence of the Real House 3D card in Production;
  five frontend_assets entries (resource registration stays manual): the scene shell, the Charging, Exporting, Controls and Strategy cards (committed esbuild bundles).
FROZEN edit (PEX): registry/tests/test_fallback_recovery_dashboard.py, two declarations: the generated Production dashboard leaves the declared holders of the reserved entity-id tokens (it no longer
carries the retired legacy Overview cards that held them; nothing is weakened: the list only shrinks to the files that really hold them, and the holder scan itself is untouched); and the one sentence the
suite pins about the Saved profile card follows the card's PC-03 wording (the same check, the same card, the V1 name removed).
PART E (integration round 2) adds two further FROZEN edits for the same reason as the first: registry/tests/test_fallback_profile_schema.py and registry/tests/test_fallback_save_scope.py pin the
declared holders of the reserved words and int1's declaration of the generated Production dashboard (a holder only while it reused the legacy cards); the regenerated dashboard holds none, so the
pins follow (the list shrinks to the files that really hold them; the live-equals-declared leak equality is untouched). int1's own banned_files shrinks with them (_int1_scope.py).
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


# ---- (PEX frozen edit, part E) registry/tests/test_fallback_profile_schema.py ----
FPS_REL = 'registry/tests/test_fallback_profile_schema.py'
FPS_EDITS = (
    (_blk(r"""
check("FB-B3 / FB-C3 / acs0 / int1: frontend/ carries no reserved token at all, and the declared allowlist is exactly the thirteen named files (exact paths, no directory "
      "exemption; the eighth is FB-C3's HA suite, which spells ecco_fallback entity ids; the next three are acs0's editor package, model and suite, "
      "which read six reserved ids; the last two are int1's generated Geek and Production dashboards, which reuse the legacy Overview's cards byte for byte)",
      not [l for l in leaks if l.startswith("frontend/")] and sorted(CH.declared_banned_files()) == sorted([
          "deployment/ha-manifest.yaml", "home-assistant/dashboards/ecco_pro.yaml",
          "home-assistant/packages/ecco_fallback_profile_actions.yaml", "home-assistant/packages/ecco_fallback_status.yaml",
          "home-assistant/packages/ecco_system_health.yaml", "home-assistant/tests/test_ecco_fallback_packages.py",
          "home-assistant/tests/test_ecco_system_health_package.py", "home-assistant/tests/test_ecco_shadow_check_ux.py",
          "home-assistant/packages/ecco_tou_target_soc_edit.yaml", "home-assistant/tests/_manual_tou_sim.py",
          "home-assistant/tests/test_ecco_tou_target_soc_edit.py",
          "home-assistant/dashboards/ecco_geek.yaml", "home-assistant/dashboards/ecco_production.yaml"])
      and CH.entry("acs0").banned_files == ACS0_FILES
      and CH.entry("int1").banned_files == {"home-assistant/dashboards/ecco_geek.yaml", "home-assistant/dashboards/ecco_production.yaml"}, str(sorted(CH.declared_banned_files())))
"""),
     _blk(r"""
# UI3 (dashboard phase 2, part E): the generated Production dashboard no longer carries the legacy Overview cards that spelled the reserved words, so int1's declaration of it is retired and the
# list shrinks to the files that really hold them (the live-equals-declared leak check [9] is unchanged and still exact).
check("FB-B3 / FB-C3 / acs0 / int1: frontend/ carries no reserved token at all, and the declared allowlist is exactly the twelve named files (exact paths, no directory "
      "exemption; the eighth is FB-C3's HA suite, which spells ecco_fallback entity ids; the next three are acs0's editor package, model and suite, "
      "which read six reserved ids; the last is int1's generated Geek dashboard, which reuses the legacy Overview's cards byte for byte; the generated Production dashboard of the dashboard phase 2 holds no token and is not declared)",
      not [l for l in leaks if l.startswith("frontend/")] and sorted(CH.declared_banned_files()) == sorted([
          "deployment/ha-manifest.yaml", "home-assistant/dashboards/ecco_pro.yaml",
          "home-assistant/packages/ecco_fallback_profile_actions.yaml", "home-assistant/packages/ecco_fallback_status.yaml",
          "home-assistant/packages/ecco_system_health.yaml", "home-assistant/tests/test_ecco_fallback_packages.py",
          "home-assistant/tests/test_ecco_system_health_package.py", "home-assistant/tests/test_ecco_shadow_check_ux.py",
          "home-assistant/packages/ecco_tou_target_soc_edit.yaml", "home-assistant/tests/_manual_tou_sim.py",
          "home-assistant/tests/test_ecco_tou_target_soc_edit.py",
          "home-assistant/dashboards/ecco_geek.yaml"])
      and CH.entry("acs0").banned_files == ACS0_FILES
      and CH.entry("int1").banned_files == {"home-assistant/dashboards/ecco_geek.yaml"}, str(sorted(CH.declared_banned_files())))
""")),
)


def pre_ui3_fps(text: str) -> str:
    """registry/tests/test_fallback_profile_schema.py with exactly ui3's edit undone (the exact-match reverter of the frozen edit)."""
    return _revert(text, FPS_EDITS, FPS_REL)


pre_ui3_fps.edits = FPS_EDITS


def add_ui3_fps(text: str) -> str:
    return _apply(text, FPS_EDITS, FPS_REL)


# ---- (PEX frozen edit, part E) registry/tests/test_fallback_save_scope.py ----
FSS_REL = 'registry/tests/test_fallback_save_scope.py'
FSS_EDITS = (
    (_blk(r"""
          # int1 (R1 integration, WP7 CCR-3): its entry declares exactly the two generated dashboards (Geek, Production), nothing else
          and set(CH.entry("int1").banned_files) == {"home-assistant/dashboards/ecco_geek.yaml", "home-assistant/dashboards/ecco_production.yaml"}
"""),
     _blk(r"""
          # int1 (R1 integration, WP7 CCR-3): its entry declares exactly the generated Geek dashboard, nothing else (UI3, part E: the generated Production dashboard of the dashboard phase 2 holds
          # no reserved word, so its declaration is retired; the equality with the live scan below is unchanged)
          and set(CH.entry("int1").banned_files) == {"home-assistant/dashboards/ecco_geek.yaml"}
""")),
)


def pre_ui3_fss(text: str) -> str:
    """registry/tests/test_fallback_save_scope.py with exactly ui3's edit undone (the exact-match reverter of the frozen edit)."""
    return _revert(text, FSS_EDITS, FSS_REL)


pre_ui3_fss.edits = FSS_EDITS


def add_ui3_fss(text: str) -> str:
    return _apply(text, FSS_EDITS, FSS_REL)


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_ui3_manifest,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    FRD_REL: pre_ui3_frd,
    FPS_REL: pre_ui3_fps,
    FSS_REL: pre_ui3_fss,
}
