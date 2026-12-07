"""tsr1 (full 0 to 100 % target SOC range of the guarded TOU editor and its card) change scope: what tsr1 changes and what it deliberately does not,
plus the files it adds.

WHAT tsr1 IS. The owner's requirement (7 Dec 2026): the TOU editor must support the COMPLETE 0 to 100 % target SOC range in 1 % steps on all six slots,
5 % being a default and never a minimum, so that 0 % can be read, displayed, staged, applied and restored (for example when an original configuration is
restored after a commissioning test). The floor lived in the editor package home-assistant/packages/ecco_tou_target_soc_edit.yaml (max of the inverter
shutdown SOC and ECCO's minimum battery reserve, in the four copies of the gate and in the Review's plan and notice) and in the TOU Settings card's model,
which mirrors it. It was never a limit of the slot itself: the firmware's `Manual Slot N Target SOC` numbers are 0..100 in steps of 1 and its apply gate
requires 0 <= soc <= 100, the Manual Controls staging helpers are 0..100 in steps of 1, the capability registry records `tou_slot_N_target_soc` with safe_min 0
and safe_max 100, and the fallback profile's domain for registers 268..273 is 0..100. tsr1 therefore changes the package and the card ONLY.

The target SOC of a slot is a setting of its own. ECCO's minimum battery reserve, the inverter's shutdown SOC and the battery's own (BMS) protections are
separate, are enforced where they always were, and are neither read nor changed by this editor: the bound no longer reads the shutdown sensor or the reserve
helper at all, and the reserve helper stays unwritten. A 5 % default stays wherever a default or prefill already exists; it is no longer a minimum.

WHY A FOURTH LAYER. As acs1c and acs1x did, tsr1 keeps the acs1, acs1c and acs1x transforms, their pins and their declarations byte for byte and adds one more
invertible transform on top of the acs1x text (home-assistant/prototypes/acs-stage1/tsr1_transform.py: 13 exact (before, after, count) pairs;
render_tsr1(<the acs1x text>) is the installed package and unrender_tsr1(<installed>) is the acs1x text again). The two editor suites (the Stage 0 baseline
suite and the Stage 1 suite) un-render the installed package through it with ONE added step each, and prove all four layers both ways.

THE DECISION ON REVERTERS is acs1's, acs1c's and acs1x's: the package is neither chain-pinned nor frozen (it is an `added_files` entry of acs0), and the card's
sources and bundle are `added_files` of acu1, so tsr1 declares NO reverter and NO checkpoint and edits NO chain-pinned or frozen file; the package reads
exactly the same six reserved ids in the same three declared files (no tsr1 pair anchors on, spells or rewrites a line that carries one) and tsr1 declares no
new reserved-token holder. ZERO counted deltas: no firmware, registry data, deployment manifest, dashboard, Home Assistant package other than the editor, Intelligence
or ecco_core byte changes, no new register, write path, service call or entity.

WHAT tsr1 DOES declare: the files it adds (not hashed) and its fingerprint, which links it to gac1's and, through the chain, to pub0's.

ADDED FILES: the tsr1 transform (the provenance record) and this module. EDITED (not hashed): the editor package (through the transform), the two editor suites,
the card's model, renderer, tests, README and rebuilt bundle, CHANGELOG.md, docs/dev/post-export-edit-layer.md and the PEX ledger of
registry/tests/test_pex_transition.py. EDITED (chain): registry/tests/_scope_chain.py (this entry appended).

OWNER STATUS. Offline implementation at the owner's direction of 7 Dec 2026. NOT installed, NOT live-proven: no live write is needed or authorised, and no lower
value has been written through this path. Installing the package and the rebuilt card bundle, and any first write of a 0 % target, each need the owner's
separate approval.

MERGE ORDER. tsr1 is sealed to gac1. If another post-export entry merges first, tsr1 must be re-sealed on top of it: recompute the fingerprint with the sealed()
helper of _pex (the chain up to the new parent, then TSR1), then update, together, the fingerprint literal in _scope_chain.py, FINGERPRINT here, TSR1_FINGERPRINT in
the Stage 1 suite and the position of TSR1 in POST_EXPORT_ENTRIES.

FUTURE EDITS OF THE PACKAGE. The record is exact only while the package is render_tsr1(render_crossing(render_cyclic(render_stage1(<Stage 0 text>)))). A later edit
must APPEND pairs to the tsr1 transform (and update its pins STAGE1T_SHA256 / TSR_PAIRS_SHA256, the Stage 1 suite's pins and this module's) or declare a further layer
with its own chain entry. An unpinned edit fails the Stage 1 suite.

This module imports no other scope module, not _scope_chain (the chain imports it) and not _pex. No I/O.
"""

from __future__ import annotations

# Public branch the change is based on: dev/gentle-full-range at 1f0e52b1 (the gac1 state).
BASE_COMMIT = "1f0e52b1"

PACKAGE_REL = "home-assistant/packages/ecco_tou_target_soc_edit.yaml"

ADDED_FILES = frozenset({
    "home-assistant/prototypes/acs-stage1/tsr1_transform.py",
    "registry/tests/_tsr1_scope.py",
})

# sha256 (LF text) of the package before tsr1 (the acs1x text: acs1x's STAGE1X_PACKAGE_SHA256) and after it (the installed package). The Stage 1 suite proves
# that unrender_tsr1(<installed>) and the installed text hash to these, and that they equal the tsr1 transform's pins.
STAGE1X_PACKAGE_SHA256 = "850f10fda78071220521ab04d2ca46c43bbbed2649090502a0e9e82a02b71262"
STAGE1T_PACKAGE_SHA256 = "f52c77f3cfac7442b86dbe71c22f476c33e8ec2b8e029800ac423ee92ee9a35c"
# sha256 of the canonical serialisation of the tsr1 transform's 13 (before, after, count) pairs (tsr1_transform.tsr_pairs_sha256()).
TSR_PAIRS_SHA256 = "6fc54db937bd1eec749a697e88d940e4d12495135c86023b8920b57bf1abf1d1"
TSR_PAIR_COUNT = 13

# The fingerprint of this entry (the literal in _scope_chain.py; checked equal by the Stage 1 suite).
FINGERPRINT = "1a874727afaa968be7e8af73180e44eeef438009b18738bd5bbc3b956b74008e"

# The rule, as data (the Stage 1 suite reads the gate's own text; these name the policy for the record).
RULES = (
    "range: a target SOC edit is allowed for a whole number 0..100 inclusive on every slot, in 1 % steps; -1, 101, a fraction, a word, a blank and no value are refused",
    "separate: the bound reads neither the inverter shutdown SOC nor the ECCO reserve (no read, no unavailable refusal, no greater-of text); the reserve helper is never written",
    "parse: the Review's request parser for a target SOC refuses a fraction exactly as the power parser does, and a boolean, so that a fraction or false can never become an accepted 0",
    "kept: every other setting, gate, proof, press, readback, later read, F1 / F2 and the lock on uncertainty, byte for byte",
)
