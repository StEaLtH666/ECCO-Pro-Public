"""gha1 (Gentle charge, Home Assistant side: plan hand-over, guarded start, alerts; Phase 2 step B; offline, nothing installed, nothing armed). ADDED: the package, its suite and the two integration suites (firmware contract, plan acceptance).
CHAIN-PINNED edit: the deployment manifest (one stanza with its comment block). FROZEN edit: the FB-B3 esphome-caller list of registry/tests/test_fallback_recovery_dashboard.py
(acs0 amended the same suite earlier: acs0's own round trip therefore reads it as of acs0, in test_ecco_tou_target_soc_edit.py). ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus
operation; the package writes no inverter register and no dongle number: its only device-side calls are the dongle's plan action, the dongle's own Gentle write-enable
switch, the dongle's own START button, helper writes and persistent notifications (the suite pins this); it never presses END.

Same technique as the earlier post-export scope modules: the verbatim manifest edit is held HERE as an exact (before, after) pair, round-trip-checked, and the reverter raises
unless the edit is present exactly once. The post-export chain entry `gha1` (registry/tests/_scope_chain.py POST_EXPORT_ENTRIES; registry/tests/_pex.py) carries it; its
fingerprint is sealed with _pex.sealed and must be sealed again if another entry merges first.

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

ID = 'gha1'

ADDED_FILES = frozenset({
    'home-assistant/packages/ecco_gentle_charge.yaml',
    'home-assistant/tests/test_ecco_gentle_charge_package.py',
    'home-assistant/tests/test_ecco_gentle_firmware_contract.py',
    'home-assistant/tests/test_ecco_gentle_plan_acceptance.py',
    'registry/tests/_gha1_scope.py',
})


def _blk(s: str) -> str:
    """A raw triple-quoted literal that starts on the line after the opening quotes: drops that first newline."""
    assert s.startswith("\n") and s.endswith("\n") and "\r" not in s
    return s[1:]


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


  # Gentle charge, Home Assistant side - gha1 (Phase 2 step B; NOT installed, NOT live-proven; source / simulator only). The plan hand-over, the guarded start,
  # the alerts and the helpers for the dongle's register-230 executor. Install ONLY after the Gentle firmware flash is proven on the bench and by the owner: every
  # dongle entity it reads is absent until then and an absent entity reads UNKNOWN, so before the flash it refuses to start anything, sends nothing and raises no
  # alert. It writes no inverter register and no dongle number: it sends the plan, arms the dongle's own Gentle write enable and presses the dongle's own START
  # (never END). It reads ecco_plan_helpers.yaml's override sensor (install in the SAME deployment as, or after, it) and the live TOU entities. Install with the
  # ONE full Home Assistant restart. No scheduler: the lease is armed and started by hand.
  - source: home-assistant/packages/ecco_gentle_charge.yaml
    destination: /config/packages/ecco_gentle_charge.yaml
    method: ssh_file_copy
    restart_required: true

dashboard:
""")),
)


def pre_gha1_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly gha1's edit undone (a reverter of chain entry gha1, PEX): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_gha1_manifest.edits = MANIFEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_gha1_manifest(text: str) -> str:
    """Applies gha1's edit to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned file this entry edits, with its reverter (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_gha1_manifest,
}

# ---- (PEX frozen edit) registry/tests/test_fallback_recovery_dashboard.py: the FB-B3 list of packages that call an esphome action ------------------
# That pin said "exactly two packages call an esphome action" (the supervision heartbeat and the fallback operator actions package). The Gentle charge package
# legitimately calls ONE more: the plan action gentle_charge_set_plan. The pin now names exactly three and also requires that the new package carries no fallback token,
# so the point of the pin (no fallback logic reaches a device action outside the two declared packages) is unchanged.
RECOVERY_DASHBOARD_TEST_REL = "registry/tests/test_fallback_recovery_dashboard.py"
RECOVERY_DASHBOARD_TEST_EDITS = (
    (_blk(r"""
    check("FB-B3: exactly two packages call an esphome action: the supervision heartbeat (unchanged) and the operator actions package",
          packages_calling_esphome == sorted([HB_PKG, ACTIONS_PKG]), str(packages_calling_esphome))
"""),
     _blk(r"""
    GENTLE_PKG = "home-assistant/packages/ecco_gentle_charge.yaml"   # gha1: the Gentle charge package's ONE esphome call is the plan action; it carries no fallback logic
    check("FB-B3: exactly three packages call an esphome action: the supervision heartbeat (unchanged), the operator actions package and (gha1) the Gentle charge package, "
          "which carries no fallback token",
          packages_calling_esphome == sorted([HB_PKG, ACTIONS_PKG, GENTLE_PKG])
          and not re.search(r"fallback_profile|ecco_fallback|failback_shadow", holders[GENTLE_PKG], re.I), str(packages_calling_esphome))
""")),
)


def pre_gha1_recovery_dashboard_test(text: str) -> str:
    """registry/tests/test_fallback_recovery_dashboard.py with gha1's edit undone (a frozen reverter of chain entry gha1, PEX): its text as of the entry before."""
    return _revert(text, RECOVERY_DASHBOARD_TEST_EDITS, RECOVERY_DASHBOARD_TEST_REL)


pre_gha1_recovery_dashboard_test.edits = RECOVERY_DASHBOARD_TEST_EDITS   # the PEX contract: exact (before, after) pairs


def add_gha1_recovery_dashboard_test(text: str) -> str:
    """Applies gha1's edit to registry/tests/test_fallback_recovery_dashboard.py as of the entry before (the round trip)."""
    return _apply(text, RECOVERY_DASHBOARD_TEST_EDITS, RECOVERY_DASHBOARD_TEST_REL)


# Every frozen file gha1 edits, with its reverter (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    RECOVERY_DASHBOARD_TEST_REL: pre_gha1_recovery_dashboard_test,
}
