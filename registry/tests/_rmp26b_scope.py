"""rmp26b (pull request 95, honest core re-seal of 26 Dec 2026: the text round that came after the rmp26a seal; chain entry after rmp26a). Read only, offline, nothing installed.
The text round changed the owner-readable WORDS in three files that an earlier record pins by sha256, so each change is declared here, once, as exact (before, after) pairs:
CHAIN-PINNED edit: deployment/ha-manifest.yaml, six pairs. Every pair replaces ONE comment line with another comment line (no key, no value, no stanza is added, removed or changed; every restart_required stays as it was):
  (a) the dongle-lost notice package: the comment now says the words are the final inverter wording of 26 Dec 2026, read from the owner's photographs of his own inverter (they were DRAFT in rmp26a);
  (b) the alerts package: the four new phone alarms carry the same final inverter words (they were DRAFT in rmp26a);
  (c) the alerts package: the quiet rule of the readiness-lost warning during a supervised Free Power or Dump to Grid run is described as it now is (exactly one lease flag on, the four Gentle flags off, the plan inputs
      read as numbers inside their ranges; an unreadable or impossible input still warns); it only makes the rule stricter, the text names the inputs the text round added;
  (d) the readiness package, (e) the Gentle nightly package and (f) the card bundle comment: the word is recovery mode (owner decision of 26 Dec 2026: the Recovery panel button reads Set recovery mode FULL);
      the token name RESTORE_MODE_NOT_FULL and every entity name stay as they are.
FROZEN (pub0 target) edits, one pair each, wording only:
  - home-assistant/packages/ecco_fallback_status.yaml: the text of the drift_export status says that the export mode named there is ECCO's own export setting in Manual Controls and not a box on the inverter screen;
  - home-assistant/tests/test_ecco_shadow_check_ux.py: ONE pair. The suite pins the subline template of the status package to its FB-B3 sha256; the sentence above moved that template on purpose, so the pin now reads the package AS OF pub0
    (_pex.as_of_pub0, the PEX way) and keeps its FB-B3 value; no check is loosened and no digest is changed;
  - registry/health_reason_codes.yaml: the safe diagnostic step of the matching reason code says the same. Neither sentence changes the status code, a reason code, a count or any logic; their first words and their meaning are as before.
ADDED: this module only (listed in ADDED_FILES).
ZERO firmware, ecco_core or Modbus operation (the only registry data touched is the one reason-code sentence above); no write of any kind; nothing installed. Not edited here: the Real House card and artwork, any alert level (the 11 kW import alert stays a WARNING), every safety gate
only stays the same or gets stricter.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair, generated from the real files by a script that printed every digest; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'rmp26b'

ADDED_FILES = frozenset({
    'registry/tests/_rmp26b_scope.py',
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
  # The words that name the export setting on the display are DRAFT: the exact on-screen menu words are still to be confirmed with the owner, so the wording is not final. Nothing else changes: read-only, a reload, no restart.
"""),
     _blk(r"""
  # The words are the final inverter wording of 26 Dec 2026, read from the owner's photographs of his own inverter (gear icon, SYSTEM MODE, then the System1 tab for a Dump or the System2 tab for Free Power). Nothing else changes: read-only, a reload, no restart.
""")),
    (_blk(r"""
  # for 5 minutes while a Dump or a Free Power lease was reported on) and ALR_NIGHT_CHARGE_OFF (tonight's cheap charge stays switched off after a stop). Their words are DRAFT and the owner has not seen them. A new automation,
"""),
     _blk(r"""
  # for 5 minutes while a Dump or a Free Power lease was reported on) and ALR_NIGHT_CHARGE_OFF (tonight's cheap charge stays switched off after a stop). Their inverter words are final (26 Dec 2026, from the owner's photographs); he is shown them before the supervised runs. A new automation,
""")),
    (_blk(r"""
  # run is the only blocker, and its message names the real tonight blockers. The 11 kW import alert stays a WARNING. Calls no dongle service.
"""),
     _blk(r"""
  # run is on (exactly one lease flag on, the four Gentle flags off) and the tonight record lists only blockers the lease itself causes while the plan inputs (registers 230 and 210, the import ceiling, the staged limits and the aim buffer) read as numbers inside their ranges (an unreadable or impossible input still warns); with no lease flag on it is also quiet for a busy house (NO_HEADROOM is the only blocker and the start headroom and the floor read as numbers; any other word or an unreadable input still warns), and its message names the real tonight blockers. The 11 kW import alert stays a WARNING. Calls no dongle service.
""")),
    (_blk(r"""
  # Ramp25 round 3 (26 Dec 2026): a new blocker, RESTORE_MODE_NOT_FULL, on the UNATTENDED list only (listed last): an unattended night is not ready unless the dongle's restore mode reads FULL (stop-only, unreadable and anything else fail).
"""),
     _blk(r"""
  # Ramp25 round 3 (26 Dec 2026): a new blocker, RESTORE_MODE_NOT_FULL, on the UNATTENDED list only (listed last): an unattended night is not ready unless the dongle's recovery mode reads FULL (stop-only, unreadable and anything else fail).
""")),
    (_blk(r"""
  # Ramp25 (gentle-ha, 25 and 26 Dec 2026): sensor.ecco_gentle_tonight answers 'is tonight ready?' at any hour (READY, NOT_READY, ASKED, IDLE, with the blockers, the window, the target, the dongle's restore mode and one plain sentence;
"""),
     _blk(r"""
  # Ramp25 (gentle-ha, 25 and 26 Dec 2026): sensor.ecco_gentle_tonight answers 'is tonight ready?' at any hour (READY, NOT_READY, ASKED, IDLE, with the blockers, the window, the target, the dongle's recovery mode and one plain sentence;
""")),
    (_blk(r"""
  # the Morning report and the Tonight list; the Charging card and the status strip have a plain sentence for the restore-mode blocker. Copy the new files and refresh the resources as before.
"""),
     _blk(r"""
  # the Morning report and the Tonight list; the Charging card and the status strip have a plain sentence for the recovery-mode blocker. Copy the new files and refresh the resources as before.
""")),
)


def pre_rmp26b_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly rmp26b's edits undone (a reverter of chain entry rmp26b): its text as of rmp26a."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_rmp26b_manifest.edits = MANIFEST_EDITS


def add_rmp26b_manifest(text: str) -> str:
    """Applies rmp26b's edits to deployment/ha-manifest.yaml as of rmp26a (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# ---- (PEX frozen edit) home-assistant/packages/ecco_fallback_status.yaml ----
STATUS_REL = 'home-assistant/packages/ecco_fallback_status.yaml'
STATUS_EDITS = (
    (_blk(r"""
            {%- elif c == 'drift_export' -%}Export mode is Allow Export; your saved profile uses Zero Export. This setting cannot be saved as a fallback - change it back in Manual Controls.
"""),
     _blk(r"""
            {%- elif c == 'drift_export' -%}Export mode is Allow Export; your saved profile uses Zero Export. This setting cannot be saved as a fallback - change it back in Manual Controls (ECCO's own export setting, not a box on the inverter screen).
""")),
)


def pre_rmp26b_status(text: str) -> str:
    """home-assistant/packages/ecco_fallback_status.yaml with exactly rmp26b's edits undone (a frozen reverter of chain entry rmp26b, PEX): its text as of rmp26a."""
    return _revert(text, STATUS_EDITS, STATUS_REL)


pre_rmp26b_status.edits = STATUS_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rmp26b_status(text: str) -> str:
    """Applies rmp26b's home-assistant/packages/ecco_fallback_status.yaml edits to the text as of rmp26a (the round trip)."""
    return _apply(text, STATUS_EDITS, STATUS_REL)


# ---- (PEX frozen edit) registry/health_reason_codes.yaml ----
REASON_CODES_REL = 'registry/health_reason_codes.yaml'
REASONS_EDITS = (
    (_blk(r"""
    safe_diagnostic_step: "Change the export mode back in Manual Controls."
"""),
     _blk(r"""
    safe_diagnostic_step: "Change the export mode back in Manual Controls (ECCO's own export setting, not a box on the inverter screen)."
""")),
)


def pre_rmp26b_reason_codes(text: str) -> str:
    """registry/health_reason_codes.yaml with exactly rmp26b's edits undone (a frozen reverter of chain entry rmp26b, PEX): its text as of rmp26a."""
    return _revert(text, REASONS_EDITS, REASON_CODES_REL)


pre_rmp26b_reason_codes.edits = REASONS_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rmp26b_reason_codes(text: str) -> str:
    """Applies rmp26b's registry/health_reason_codes.yaml edits to the text as of rmp26a (the round trip)."""
    return _apply(text, REASONS_EDITS, REASON_CODES_REL)


# ---- (PEX frozen edit) home-assistant/tests/test_ecco_shadow_check_ux.py ----
SHTEST_REL = 'home-assistant/tests/test_ecco_shadow_check_ux.py'
SHTEST_EDITS = (
    (_blk(r"""
_b3_sub_private = template_entities(load_text(_pub0""" r""".private_view_edited(   # PUB0: the private template's pin, same line edit
    "home-assistant/packages/ecco_fallback_status.yaml", text, {SUB_LINE_ELIF[:-1]: None})))["ecco_fallback_status"]["attributes"]["subline"]
"""),
     _blk(r"""
_b3_sub_private = template_entities(load_text(_pub0""" r""".private_view_edited(   # PUB0: the private template's pin, same line edit
    "home-assistant/packages/ecco_fallback_status.yaml", _pex.as_of_pub0("home-assistant/packages/ecco_fallback_status.yaml", text),   # PEX (rmp26b): the FB-B3 subline pin reads the package AS OF pub0
    {SUB_LINE_ELIF[:-1]: None})))["ecco_fallback_status"]["attributes"]["subline"]
""")),
)


def pre_rmp26b_shtest(text: str) -> str:
    """home-assistant/tests/test_ecco_shadow_check_ux.py with exactly rmp26b's edit undone (a frozen reverter of chain entry rmp26b, PEX): its text as of rmp26a."""
    return _revert(text, SHTEST_EDITS, SHTEST_REL)


pre_rmp26b_shtest.edits = SHTEST_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs


def add_rmp26b_shtest(text: str) -> str:
    """Applies rmp26b's home-assistant/tests/test_ecco_shadow_check_ux.py edit to the text as of rmp26a (the round trip)."""
    return _apply(text, SHTEST_EDITS, SHTEST_REL)


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_rmp26b_manifest,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    STATUS_REL: pre_rmp26b_status,
    REASON_CODES_REL: pre_rmp26b_reason_codes,
    SHTEST_REL: pre_rmp26b_shtest,
}
