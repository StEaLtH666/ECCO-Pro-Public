"""uifix (the dashboard fix lane of the v1 release candidate, round 3; chain entry after ui3). Read only, offline, nothing installed.
FROZEN edit (PEX): home-assistant/dashboards/ecco_pro.yaml (the installed Overview, a pub0 target), TWO exact (before, after) pairs, round-trip checked, in ONE card, the "Grid Status"
button-card (the file's only reader of the grid-connection flag that turns it into a banner):
  the card read ANY state other than "on" of the grid-connection flag as an outage, so an unavailable or unknown flag (the dongle down, Home Assistant just restarted) showed a red
  GRID OUTAGE / "Mains supply lost" banner: a false power-cut alarm (isolated Home Assistant finding D2-28, lane D2, 14 Dec 2026). Owner direction 1 of 14 Dec 2026: GRID OUTAGE is shown
  only when an outage is positively established, and unknown or unavailable telemetry is shown as unknown, never as an outage. A reading of "off" is the only outage. The card gains one
  constant (`known`: the flag reads exactly "on" or "off") and one branch in front of the outage branch: GRID STATUS UNKNOWN in amber with the sentence "The grid connection reading is not
  available". Nothing else of the card or of the file moves; the chip row below it already says "Unknown" for such a reading.
The owner's direction 1 supersedes the freeze of the installed Overview (registry/tests/test_ovw1_transition.py and the Real House preservation pins) for THIS one card only; the rest of the
file is byte-identical. Deploying a changed Overview is a separate, gated deployment (the installed dashboard's own gate), which this entry does not perform.
The generated Production dashboard of the dashboard phase 2 carries no Grid Status card (the scene shell's Grid pin and the status strip replace it) and says GRID OUTAGE only on an exact "off"
(frontend/ecco-status-strip-card, frontend/ecco-scene-shell and home-assistant/tests/test_ecco_product_dashboards.py prove it). No global, script, sensor, interval, durable commit or Modbus
operation is touched: every metric of the chain is unchanged (the deltas are empty). ZERO Modbus operation is performed by this module; nothing is installed.

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'uifix'

ADDED_FILES = frozenset({
    'registry/tests/_uifix_scope.py',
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


# ---- (PEX frozen edit) home-assistant/dashboards/ecco_pro.yaml ----
DASHBOARD_REL = 'home-assistant/dashboards/ecco_pro.yaml'
DASHBOARD_EDITS = (
    # the constant: the flag reads exactly "on" or "off" (anything else is not a reading)
    (_blk(r"""
                  const on = gridState === 'on';
                  const n = id => {
"""),
     _blk(r"""
                  const on = gridState === 'on';
                  const known = gridState === 'on' || gridState === 'off';   // unavailable or unknown is NOT an outage
                  const n = id => {
""")),
    # the branch: an unreadable flag is GRID STATUS UNKNOWN in amber; only a flag that reads off is GRID OUTAGE
    (_blk(r"""
                  let flow, detail, colour, bg, border;
                  if (!on) {
                    flow = 'GRID OUTAGE';
"""),
     _blk(r"""
                  let flow, detail, colour, bg, border;
                  if (!known) {
                    flow = 'GRID STATUS UNKNOWN';
                    detail = 'The grid connection reading is not available';
                    colour = '#ffbd3d';
                    bg = 'rgba(255,189,61,.10)';
                    border = 'rgba(255,189,61,.30)';
                  } else if (!on) {
                    flow = 'GRID OUTAGE';
""")),
)


def pre_uifix_dashboard(text: str) -> str:
    """home-assistant/dashboards/ecco_pro.yaml with exactly uifix's edits undone (a frozen reverter of chain entry uifix, PEX): its state as of ui3."""
    return _revert(text, DASHBOARD_EDITS, DASHBOARD_REL)


pre_uifix_dashboard.edits = DASHBOARD_EDITS   # the PEX contract: a reverter exposes its exact (before, after) pairs as .edits


def add_uifix_dashboard(text: str) -> str:
    """Applies uifix's edits to home-assistant/dashboards/ecco_pro.yaml as of the entry before (the round trip)."""
    return _apply(text, DASHBOARD_EDITS, DASHBOARD_REL)


# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts).
FROZEN_REVERTERS = {
    DASHBOARD_REL: pre_uifix_dashboard,
}
