"""rmp26a (pull request 95 integrate stage, 26 Dec 2026: the three reviewed wave-2 lanes gentle-ha, defects and dashboards merged onto public main f883c100; chain entry after rmp23). Read only, offline, nothing installed.
CHAIN-PINNED edit: deployment/ha-manifest.yaml, nine exact (before, after) pairs generated from the real diff and round-trip checked. Every pair only ADDS comment lines above an existing stanza (no key, no value, no stanza is added, removed or changed;
every restart_required stays as it was):
  (a) the dongle-lost notice package: the notice sends the owner to the inverter display, not the vendor app (the exact menu words are DRAFT);
  (b) the alert helpers and the alert scripts: the start-up resync turns a still-true ALARM or CRITICAL latch back on, the owner's reset refuses while a Dump to Grid is not ended, four new alarm keys in the reset list;
  (c) the alerts package: four new phone ALARMS (DRAFT words), the persist automation for the alert latches and the owner permissions, the readiness-lost line reads the tonight sensor;
  (d) the session outcome alerts package: a standing restore-owed notice is kept through a REJECTED status or a link drop;
  (e) the readiness package: the unattended-only blocker RESTORE_MODE_NOT_FULL;
  (f) the Gentle nightly package: the tonight sensor, the night note and outcome automations, the ASKED text and its cleanup automation;
  (g) the Production dashboard stanza (Morning report and Tonight list on the Gentle page, the End link of the status strip) and the card bundle comment (five rebuilt bundles).
FROZEN (pub0 target) edits: NONE. None of the files the three lanes changed is a pub0 target or an enrolled file.
ADDED: the Gentle unattended night suite, the Strategy card Morning and Tonight modules, examples and tests, the status strip session test, the scene shell pin test and this module (listed in ADDED_FILES).
ZERO firmware, registry data, ecco_core or Modbus operation; no write of any kind; nothing installed. Not edited here: the Real House card and artwork, any alert level (the 11 kW import alert stays a WARNING), every safety gate
only stays the same or gets stricter.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'rmp26a'

ADDED_FILES = frozenset({
    'frontend/ecco-scene-shell/test/pinsClearAnchor.test.ts',
    'frontend/ecco-status-strip-card/test/session.test.mjs',
    'frontend/ecco-strategy-card/examples/morning.yaml',
    'frontend/ecco-strategy-card/examples/road.yaml',
    'frontend/ecco-strategy-card/examples/solar-trust.yaml',
    'frontend/ecco-strategy-card/examples/tonight.yaml',
    'frontend/ecco-strategy-card/src/model/panels.ts',
    'frontend/ecco-strategy-card/src/model/tonight.ts',
    'frontend/ecco-strategy-card/src/view/panels.ts',
    'frontend/ecco-strategy-card/src/view/tonight.ts',
    'frontend/ecco-strategy-card/test/panels.test.ts',
    'frontend/ecco-strategy-card/test/tonight.test.ts',
    'home-assistant/tests/test_ecco_gentle_unattended_night.py',
    'registry/tests/_rmp26a_scope.py',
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
  # configuration and RELOAD the Automations; no restart, which is why restart_required is false here.
  - source: home-assistant/packages/ecco_dongle_lost_alert.yaml
"""),
     _blk(r"""
  # configuration and RELOAD the Automations; no restart, which is why restart_required is false here.
  # Ramp25 round 3 (26 Dec 2026; still NOT installed): the notice now sends the owner to the inverter DISPLAY, no longer to the vendor app (the logger stick that served the app was retired and ECCO is the only external manager).
  # The words that name the export setting on the display are DRAFT: the exact on-screen menu words are still to be confirmed with the owner, so the wording is not final. Nothing else changes: read-only, a reload, no restart.
  - source: home-assistant/packages/ecco_dongle_lost_alert.yaml
""")),
    (_blk(r"""
  # Alert path helpers and timers - wp2a (helpers only; the latches, the drill record and the runner dead-man timers; no initial values).
  - source: home-assistant/packages/ecco_alert_helpers.yaml
"""),
     _blk(r"""
  # Alert path helpers and timers - wp2a (helpers only; the latches, the drill record and the runner dead-man timers; no initial values).
  # Ramp25 round 3 (26 Dec 2026): a comment only. It says why a power cut can bring a latch back from an old copy of Home Assistant's state file and how ecco_alerts.yaml now closes that gap. No helper is added or changed.
  - source: home-assistant/packages/ecco_alert_helpers.yaml
""")),
    (_blk(r"""
  # The audible device and the second contact are inert until the owner names them. Calls no dongle service.
  - source: home-assistant/packages/ecco_alert_scripts.yaml
"""),
     _blk(r"""
  # The audible device and the second contact are inert until the owner names them. Calls no dongle service.
  # Ramp25 (25 and 26 Dec 2026): the quiet re-list of the start-up resync also turns the latch of a still-true ALARM or CRITICAL on again (it only ever turns a latch on); the owner's reset also refuses while a Dump to Grid is still
  # on more than 15 minutes after its planned end; the reset list names the four new alarm keys. The escalation loop cap (240 repeats, about 2 hours) is unchanged and stays an owner decision.
  - source: home-assistant/packages/ecco_alert_scripts.yaml
""")),
    (_blk(r"""
  # acknowledgement and the 60 s resync. Calls no dongle service.
  - source: home-assistant/packages/ecco_alerts.yaml
"""),
     _blk(r"""
  # acknowledgement and the 60 s resync. Calls no dongle service.
  # Ramp25 (25 and 26 Dec 2026; NOT installed, NOT LIVE-PROVEN): four new phone ALARMS: ALR_DUMP_NOT_ENDED (a Dump to Grid still on 15 minutes after its planned end), ALR_DUMP_DONGLE_LOST and ALR_FREE_POWER_DONGLE_LOST (the dongle lost
  # for 5 minutes while a Dump or a Free Power lease was reported on) and ALR_NIGHT_CHARGE_OFF (tonight's cheap charge stays switched off after a stop). Their words are DRAFT and the owner has not seen them. A new automation,
  # ecco_alert_latch_persist, asks Home Assistant to write its own state file one second after an alert latch or an owner permission changes, and the start-up resync turns the latch of a still-true ALARM or CRITICAL back on after a
  # power cut (it never turns one off). ALR_READINESS_LOST also reads sensor.ecco_gentle_tonight: it stays quiet while tonight reads READY or IDLE, while the Gentle charge runs and while a supervised Free Power or Dump to Grid
  # run is the only blocker, and its message names the real tonight blockers. The 11 kW import alert stays a WARNING. Calls no dongle service.
  - source: home-assistant/packages/ecco_alerts.yaml
""")),
    (_blk(r"""
  # reload Template entities and Automations; it needs no restart of its own (the bundled install restarts Home Assistant once for the other packages).
  - source: home-assistant/packages/ecco_session_outcome_alerts.yaml
"""),
     _blk(r"""
  # reload Template entities and Automations; it needs no restart of its own (the bundled install restarts Home Assistant once for the other packages).
  # Ramp25 round 3 (26 Dec 2026): the two restore-owed sensors keep a notice that already stands when a button press leaves a REJECTED status or the link to the dongle drops; they never START a notice on such a text, and an
  # unreadable flag never starts one either. Still read-only, still INFO and WARN only, still no restart of its own.
  - source: home-assistant/packages/ecco_session_outcome_alerts.yaml
""")),
    (_blk(r"""
  # Gentle readiness and LEGACY_WRITERS_RETIRED - wp2a: replaces the per-session arm and the legacy-writer acknowledgement as the START precondition (the old helpers stay, deprecated). Read-only.
  - source: home-assistant/packages/ecco_readiness.yaml
"""),
     _blk(r"""
  # Gentle readiness and LEGACY_WRITERS_RETIRED - wp2a: replaces the per-session arm and the legacy-writer acknowledgement as the START precondition (the old helpers stay, deprecated). Read-only.
  # Ramp25 round 3 (26 Dec 2026): a new blocker, RESTORE_MODE_NOT_FULL, on the UNATTENDED list only (listed last): an unattended night is not ready unless the dongle's restore mode reads FULL (stop-only, unreadable and anything else fail).
  # It only adds a refusal: the attended list, every older blocker and their order are unchanged. A start by hand with the commissioning session off and the unattended switch on reads the unattended list, so it is refused too until the mode is FULL.
  - source: home-assistant/packages/ecco_readiness.yaml
""")),
    (_blk(r"""
  # Home Assistant restart: the R9 capture of the start time runs on the start event only.
  - source: home-assistant/packages/ecco_gentle_nightly.yaml
"""),
     _blk(r"""
  # Home Assistant restart: the R9 capture of the start time runs on the start event only.
  # Ramp25 (gentle-ha, 25 and 26 Dec 2026): sensor.ecco_gentle_tonight answers 'is tonight ready?' at any hour (READY, NOT_READY, ASKED, IDLE, with the blockers, the window, the target, the dongle's restore mode and one plain sentence;
  # DECISION_OPEN means a Gentle stop or restore waits for the owner). Two automations note the start of the night's lease and report how it ended (FINISHED, ENDED EARLY, ENDED, ENDED NOT SEEN) in input_text.ecco_nightly_last_result;
  # the result reads ASKED while ECCO is checking, and a third automation, ecco_nightly_pending_cleanup, turns an ASKED that nothing replaced for 30 minutes into SKIPPED INTERRUPTED. All of it only reads and tells: the nightly request, its refusals
  # and its gates are unchanged and nothing new is asked of the dongle. Install is still a full Home Assistant restart.
  - source: home-assistant/packages/ecco_gentle_nightly.yaml
""")),
    (_blk(r"""
# is a decision recorded in the UI3 handover.
production_dashboard:
"""),
     _blk(r"""
# is a decision recorded in the UI3 handover.
# Ramp25 (26 Dec 2026): the Gentle page gains the Morning report and the Tonight list (two flat Strategy cards at the top) and the status strip links to the End page while a Free Power or Dump to Grid run is on; both only read. Nothing on the main
# page moved and the Real House view is untouched.
production_dashboard:
""")),
    (_blk(r"""
  # resources stay deliberate manual steps (content-addressed names are the deploy tooling's).
  - source: frontend/ecco-scene-shell/dist/ecco-scene-shell.js
"""),
     _blk(r"""
  # resources stay deliberate manual steps (content-addressed names are the deploy tooling's).
  # Ramp25 (26 Dec 2026): the scene shell, Charging, Exporting, Strategy and TOU Settings bundles were rebuilt from their final sources (the Controls bundle is unchanged; the status strip is plain JS and changed in place). The Strategy card gains
  # the Morning report and the Tonight list; the Charging card and the status strip have a plain sentence for the restore-mode blocker. Copy the new files and refresh the resources as before.
  - source: frontend/ecco-scene-shell/dist/ecco-scene-shell.js
""")),
)


def pre_rmp26a_manifest(text: str) -> str:
    """deployment/ha-manifest.yaml with exactly rmp26a's edits undone (a reverter of chain entry rmp26a): its text as of the entry before."""
    return _revert(text, MANIFEST_EDITS, MANIFEST_REL)


pre_rmp26a_manifest.edits = MANIFEST_EDITS


def add_rmp26a_manifest(text: str) -> str:
    """Applies rmp26a's edits to deployment/ha-manifest.yaml as of the entry before (the round trip)."""
    return _apply(text, MANIFEST_EDITS, MANIFEST_REL)


# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    MANIFEST_REL: pre_rmp26a_manifest,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS: dict = {}
