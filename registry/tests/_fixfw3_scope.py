"""fixfw3 (the release-candidate fixes of the firmware lane, round 3; chain entry after ui3). Read only, offline, nothing installed.
CHAIN-PINNED edit: the firmware YAML (registry/tests/_scope_chain.py FIRMWARE), exact (before, after) pairs generated from the real diff and round-trip checked:
  (a) coordinator decision D4 of 15 Dec 2026, owner direction 6: the MANUAL Sync Inverter Clock is not an unguarded route to grid charging. The button's admission asks the guard ecco_r1::r1_sync_hold LAST (a sync that would
      make a Grid charge slot run, or start within 5 minutes, that is not running now is REFUSED, with its own owner text in Last Correction Result and one event line), and the 1 s tick asks it again before it dispatches a
      queued RETRY of a manual correction (ecco_r1::r1_sync_take_hold, r1_sync_hold_text). The AUTOMATIC corrector is not changed and never asks the guard;
  (b) the RTC read lambda reports every valid read of the inverter clock to the runtime (ecco_r1::r1_note_inverter_clock) and withdraws the previous one at the start of each read (r1_note_inverter_clock_invalid): the guard needs the
      offset of the inverter clock. The record lives in the runtime: NO global is added.
No global, script, sensor, interval, durable commit or Modbus operation is added or removed: the deltas are measured by the seal helper (they are empty). ZERO Modbus operation is performed by this module; nothing is installed. The T-008
compile of the firmware must be regenerated after this edit (the generated source holds the YAML and the headers).

Same technique as the earlier post-export scope modules: every verbatim edit is held HERE as an exact (before, after) pair; the reverter raises unless each of its edits is present exactly once.
This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

import hashlib

ID = 'fixfw3'

ADDED_FILES = frozenset({
    'registry/tests/_fixfw3_scope.py',
    'registry/tests/test_fixfw3_behaviour.py',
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


# ---- (chain-pinned edit) firmware/ecco_clock_dongle_stage3_4_free_power.yaml ----
FIRMWARE_REL = 'firmware/ecco_clock_dongle_stage3_4_free_power.yaml'
FIRMWARE_EDITS = (
    (_blk(r"""
              - lambda: |-
                  id(clock_difference_valid) = false;

                  int year = 2000 + ((values[0] >> 8) & 0xFF);
"""),
     _blk(r"""
              - lambda: |-
                  id(clock_difference_valid) = false;
                  // round 3 (FW3, decision D4): the runtime keeps the last VALID read of the inverter clock (the guard of the manual Sync Inverter Clock needs the offset); a read that is not valid withdraws it
                  ecco_r1::r1_note_inverter_clock_invalid(ecco_r1::r1_rt());

                  int year = 2000 + ((values[0] >> 8) & 0xFF);
""")),
    (_blk(r"""
                  id(latest_clock_difference) = difference;
                  id(clock_difference_valid) = true;
                  id(clock_difference).publish_state(difference);
"""),
     _blk(r"""
                  id(latest_clock_difference) = difference;
                  id(clock_difference_valid) = true;
                  ecco_r1::r1_note_inverter_clock(ecco_r1::r1_rt(), millis(), difference);
                  id(clock_difference).publish_state(difference);
""")),
    (_blk(r"""
                // R1 (N8, R_SYNC_REFUSED_LEASE): a clock change moves every TOU slot window, so the manual sync is refused during any lease, any open obligation (an owed planned stop or a
                // recovery record too) and while the recovery latch is set
                !ecco_r1::r1_sync_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts());
          then:
"""),
     _blk(r"""
                // R1 (N8, R_SYNC_REFUSED_LEASE): a clock change moves every TOU slot window, so the manual sync is refused during any lease, any open obligation (an owed planned stop or a
                // recovery record too) and while the recovery latch is set
                !ecco_r1::r1_sync_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts()) &&
                // round 3 (FW3, decision D4, owner direction 6): a manual sync that would make a Grid charge slot run (or start within 5 minutes) that is not running now is REFUSED: the inverter decides which slot runs from
                // ITS clock, so this write could start grid charging with none of the tests of a guarded start. Asked LAST, once per press. The AUTOMATIC corrector is not changed (it corrects towards true time).
                !ecco_r1::r1_sync_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts());
          then:
""")),
    (_blk(r"""
                if (ecco_r1::r1_sync_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(last_correction_result).publish_state("Manual sync REFUSED - a lease, an open obligation or the recovery latch is active (a clock change moves every slot window); try again when ECCO is idle");
            - logger.log:
                level: WARN
                format: "Manual RTC sync unavailable - correction already active, NTP not ready or a lease, obligation or latch is open"
"""),
     _blk(r"""
                if (ecco_r1::r1_sync_blocked(ecco_r1::r1_rt(), ecco_r1::r1_facts())) id(last_correction_result).publish_state("Manual sync REFUSED - a lease, an open obligation or the recovery latch is active (a clock change moves every slot window); try again when ECCO is idle");
                else if (ecco_r1::r1_sync_take_hold(ecco_r1::r1_rt())) {
                  char hb[201];
                  ecco_r1::r1_sync_hold_text(ecco_r1::r1_rt().sync_reason, ecco_r1::r1_rt().sync_slots, hb, sizeof(hb));
                  id(last_correction_result).publish_state(hb);
                }
            - logger.log:
                level: WARN
                format: "Manual RTC sync unavailable - correction already active, NTP not ready, a lease, obligation or latch is open, or the new time would make a grid charge slot run"
""")),
    (_blk(r"""
                    return
                      id(ntp_synced) &&
                      id(ntp_time).now().is_valid() &&
                      (id(correction_is_manual) || id(automatic_clock_sync).state);
                then:
                  - logger.log:
                      level: INFO
                      format: "Processing queued NTP clock correction"
"""),
     _blk(r"""
                    return
                      id(ntp_synced) &&
                      id(ntp_time).now().is_valid() &&
                      (id(correction_is_manual) || id(automatic_clock_sync).state) &&
                      // round 3 (FW3, decision D4): a queued retry of a MANUAL correction passes the guard of the manual sync again (the time, the table or the inverter clock may have moved since the press); the AUTOMATIC
                      // corrector is not asked (it corrects towards true time and is not changed)
                      (!id(correction_is_manual) || !ecco_r1::r1_sync_hold(ecco_r1::r1_rt(), ecco_r1::r1_facts()));
                then:
                  - logger.log:
                      level: INFO
                      format: "Processing queued NTP clock correction"
""")),
    (_blk(r"""
                      id(verification_pending) = false;
                      id(last_correction_result).publish_state("Correction cancelled");
"""),
     _blk(r"""
                      id(verification_pending) = false;
                      if (ecco_r1::r1_sync_take_hold(ecco_r1::r1_rt())) {
                        char hb[201];
                        ecco_r1::r1_sync_hold_text(ecco_r1::r1_rt().sync_reason, ecco_r1::r1_rt().sync_slots, hb, sizeof(hb));
                        id(last_correction_result).publish_state(hb);
                      } else {
                        id(last_correction_result).publish_state("Correction cancelled");
                      }
""")),
    )


def pre_fixfw3_firmware(text: str) -> str:
    """firmware/ecco_clock_dongle_stage3_4_free_power.yaml with exactly fixfw3's edits undone (a reverter of chain entry fixfw3): its text as of the entry before."""
    return _revert(text, FIRMWARE_EDITS, FIRMWARE_REL)


pre_fixfw3_firmware.edits = FIRMWARE_EDITS

# The chain-pinned files this entry edits, with their reverters (the chain entry's reverts).
PINNED_REVERTERS = {
    FIRMWARE_REL: pre_fixfw3_firmware,
}

# The frozen files this entry edits, with their reverters (the chain entry's frozen_reverts): none.
FROZEN_REVERTERS = {}
