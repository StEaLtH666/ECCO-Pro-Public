"""Cumulative change-scope chain (FB-T0).

WHY. Older suites (SG-01 Phase 0/3-4/5, SG-06, PR-A supervision, Manual TOU
Phase 1, Dump V2, FB-A) each prove "nothing outside my change sites moved" by
pinning a pre-existing artifact byte-for-byte (sha256), or by pinning a count
measured on it. Every later PR necessarily edits some of those artifacts.
Re-hashing the pins would "silently widen what they accept" and is FORBIDDEN
(see _sg06_scope.py). The technique used so far is a per-feature *exact-match
reverter*: the current text with exactly that feature's edits undone, which
must reproduce the feature's base byte-for-byte. Chaining those reverters by
hand inside every older suite costs O(N^2) test edits.

THE CHAIN. One ordered list of ENTRIES, in MERGE order on main, one per PR that
edits a pinned artifact or that older pins must be told about:

    root (main @ 004040b) -> fba (#54) -> mtou1 (#53) -> dump_v2 (#52) -> fbc1 (#57) -> fbb0 (FB-B0) -> fbb1 (FB-B1) -> fbb2 (FB-B2) -> fbb3 (FB-B3) -> fbc2 (FB-C2) -> fbc3 (FB-C3) -> fbd1 (FB-D1) -> lic0 (v0.9.0 licence alignment)
    [-> pub0 (the public-export sanitisation: in CHAIN only in the exported tree; see PUB0 below and _pub0_scope.py)
     -> pex0 -> dtgp1 (configurable Dump-to-Grid ceiling) -> ... (the POST-EXPORT EDIT LAYER, schema ecco-pex/1: declared changes made ON the
        export; POST_EXPORT_ENTRIES, _pex.py)]

Each entry carries
  * `reverts`     exact-match reverters, one per edited artifact (each raises
                  AssertionError unless every edit it undoes is present exactly
                  the expected number of times - so any OTHER change still
                  breaks the pins that use it);
  * `checkpoints` the sha256 of each edited artifact right AFTER the PR (the
                  content of that merge commit on main, verifiable with
                  `git show <commit>:<path>`); an entry that edits nothing has
                  no reverters and no checkpoints and inherits the previous
                  state;
  * declared deltas: the measured change in every counted quantity (scripts,
                  globals, Modbus reads/writes, durable call sites ...), the
                  Modbus paths whose op list changed, added `esphome.includes`,
                  added substitutions, and the files allowed to carry the FB-A
                  banned tokens / to include the FB-A header.

`as_of(path, entry_id, live_text)` undoes every entry NEWER than `entry_id`,
newest first, and returns the artifact exactly as it was right after that PR.
An older suite calls `as_of(..., "<its own anchor>")` ONCE and keeps every
pin it already had, unchanged; later PRs never touch it again. test_scope_chain
proves, for every entry, that as_of() reproduces the recorded checkpoint, that
the declared deltas equal the measured differences between consecutive states,
and that live == root + the sum of every declared delta.

ADDING A PR (FB-C1, FB-B0, ...). Append ONE `Entry` at the END of ENTRIES:
  1. write that PR's exact-match reverters (before/after text pairs, generated
     from the real diff and verified by round trip, as _sg06_scope /
     _dump_v2_scope do) in its own `_<name>_scope.py`;
  2. `reverts={FIRMWARE: <fn>, ...}` for each pinned artifact it edits, and
     `checkpoints={FIRMWARE: <sha256 after the PR>, ...}`;
  3. declare its deltas (only non-zero metrics), `op_paths_changed`,
     `includes_added`, `subst_added` ({key: EXACT value}; `subst_changed` / `subst_removed` for edits to existing
     ones), `fbh_includers`, `banned_fw_added`, `banned_files`, `added_files`, `tags_declared` (the EXACT durable tag
     strings its added headers declare) and `tags_promoted`;
  4. do NOT edit any older suite - their anchors are fixed entry ids.
     (Recorded exception, FB-B1 / D14: four older suites carry minimal, commented edits - see the fbb1 Entry.
     Recorded exception, FB-B2: a short list of older pins is narrowed to the new exact truth, each edit commented
     `FB-B2:` (the D8 ones `FB-B2 (D8):`) - see the fbb2 Entry and test_fallback_save_scope.py [6].)
An edit that is not declared, or a declaration the measurement contradicts,
fails test_scope_chain.py. No older suite is re-hashed, ever.

ADDING A POST-EXPORT CHANGE (the public tree; PEX, registry/tests/_pex.py). The public tree IS the pub0 export: its 57 pub0 targets
are frozen at pub0's result hashes (registry/tests/fixtures/pub0_manifest.json), and ENTRIES above are closed. A change made on the
export is ONE Entry appended at the END of POST_EXPORT_ENTRIES (merge order on the public main), after pub0:
  1. its exact-match reverters in its own `_<id>_scope.py` (generated from the real diff, verified by round trip): `reverts` /
     `checkpoints` for the chain-pinned artifacts it edits (exactly as above), and `frozen_reverts` / `frozen_checkpoints` for the
     frozen files it edits (_pex.FROZEN: the pub0 targets that are not chain-pinned, plus _pex.ENROLLED). Every frozen reverter
     exposes its exact (before, after) pairs as `.edits`;
  2. its declared deltas etc., as above (test_scope_chain measures the chain-pinned ones);
  3. its `fingerprint`: _pex.fingerprint() of the entry, which hashes its parent's fingerprint (pub0's manifest fingerprint for the
     first) - so an older entry can never be rewritten without changing every later one;
  4. an older suite that pins the pub0-era state of a file the entry edits reads it through _pex.as_of_pub0() (a declared,
     commented `PEX` edit, counted by test_pex_transition.py's ledger); live safety invariants keep reading the live file.
test_pex_transition.py proves every post-export entry (exactness, checkpoints, live == newest, privacy, the deny-list, the
fingerprint links, the ledger); test_pub0_transition.py proves the pub0 export on the files AS OF pub0.

No I/O except reading repo files and a TemporaryDirectory for analyzer runs.
"""

from __future__ import annotations

import hashlib
import re
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for _p in (str(HERE), str(REPO / "tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _acfg1_scope as _acfg1  # noqa: E402
import _dtgp1_scope as _dtgp1  # noqa: E402
import _dump_v2_scope as _dv2  # noqa: E402
import _esb1_scope as _esb1  # noqa: E402
import _fba_scope as _fba  # noqa: E402
import _fbb1_scope as _fbb1  # noqa: E402
import _fbb2_scope as _fbb2  # noqa: E402
import _fbb3_scope as _fbb3  # noqa: E402
import _fbb_scope as _fbb  # noqa: E402
import _fbc2_scope as _fbc2  # noqa: E402
import _fbc3_scope as _fbc3  # noqa: E402
import _fbd1_scope as _fbd1  # noqa: E402
import _fbc_scope as _fbc  # noqa: E402
import _fbrp1_scope as _fbrp1  # noqa: E402
import _dgs1_scope as _dgs1  # noqa: E402
import _fcp1_scope as _fcp1  # noqa: E402
import _fcp2_scope as _fcp2  # noqa: E402
import _fcc1_scope as _fcc1  # noqa: E402
import _smr1_scope as _smr1  # noqa: E402
import _fe1_scope as _fe1  # noqa: E402
import _acs0_scope as _acs0  # noqa: E402
import _acs1_scope as _acs1  # noqa: E402
import _acu1_scope as _acu1  # noqa: E402
import _acs1c_scope as _acs1c  # noqa: E402
import _acs1x_scope as _acs1x  # noqa: E402
import _bpd1_scope as _bpd1  # noqa: E402
import _fps1_scope as _fps1  # noqa: E402
import _fsw1_scope as _fsw1  # noqa: E402
import _hd1_scope as _hd1  # noqa: E402
import _isp1_scope as _isp1  # noqa: E402
import _epc1_scope as _epc1  # noqa: E402
import _epc2_scope as _epc2  # noqa: E402
import _epc3_scope as _epc3  # noqa: E402
import _ecf1_scope as _ecf1  # noqa: E402
import _epc4_scope as _epc4  # noqa: E402
import _gcl1_scope as _gcl1  # noqa: E402
import _gha1_scope as _gha1  # noqa: E402
import _gcr1_scope as _gcr1  # noqa: E402
import _gcl2_scope as _gcl2  # noqa: E402
import _gcs1_scope as _gcs1  # noqa: E402
import _gac1_scope as _gac1  # noqa: E402
import _tsr1_scope as _tsr1  # noqa: E402
import _lic0_scope as _lic0  # noqa: E402
import _mtou1_scope as _mtou1  # noqa: E402
import _ovw1_scope as _ovw1  # noqa: E402
import _ovw2_scope as _ovw2  # noqa: E402
import _ovw3_scope as _ovw3  # noqa: E402
import _ovw4_scope as _ovw4  # noqa: E402
import _ovw5_scope as _ovw5  # noqa: E402
import _r9_scope as _r9  # noqa: E402
import _pex0_scope as _pex0  # noqa: E402
import _ptt1_scope as _ptt1  # noqa: E402
import _pub0_scope as _pub0  # noqa: E402
import _rrb1_scope as _rrb1  # noqa: E402
import _rrs1_scope as _rrs1  # noqa: E402
import _rsg1_scope as _rsg1  # noqa: E402
import _rpn1_scope as _rpn1  # noqa: E402
import _wpc1_scope as _wpc1  # noqa: E402
import _wpc2_scope as _wpc2  # noqa: E402
import _sdp1_scope as _sdp1  # noqa: E402
import _int1_scope as _int1  # noqa: E402
import _int2_scope as _int2  # noqa: E402
import _fixfw1_scope as _fixfw1  # noqa: E402
import _fixfw2_scope as _fixfw2  # noqa: E402
import _fixfw3_scope as _fixfw3  # noqa: E402
import _fixfw4_scope as _fixfw4  # noqa: E402
import _ui3_scope as _ui3  # noqa: E402
import _uifix_scope as _uifix  # noqa: E402
import _ui4_scope as _ui4  # noqa: E402
import _fixfw5_scope as _fixfw5  # noqa: E402
import _fixfw6_scope as _fixfw6  # noqa: E402
import _fixfw7_scope as _fixfw7  # noqa: E402
import _fixfw8_scope as _fixfw8  # noqa: E402
import _ha7_scope as _ha7  # noqa: E402
import _lnk1_scope as _lnk1  # noqa: E402
import _ui5e_scope as _ui5e  # noqa: E402
import _rsv1_scope as _rsv1  # noqa: E402
import _rtcf1_scope as _rtcf1  # noqa: E402
import _sgt1_scope as _sgt1  # noqa: E402
import _wp2a_scope as _wp2a  # noqa: E402
import _exc1_scope as _exc1  # noqa: E402
import _csm1_scope as _csm1  # noqa: E402
import _r1fw1_scope as _r1fw1  # noqa: E402
import _sup1_scope as _sup1  # noqa: E402
import _rmp23_scope as _rmp23  # noqa: E402
import _rmp26a_scope as _rmp26a  # noqa: E402
import _rmp26b_scope as _rmp26b  # noqa: E402
import _rmp26c_scope as _rmp26c  # noqa: E402
import _fw25_scope as _fw25  # noqa: E402
import _tag_inventory as _tags  # noqa: E402
import _ttr1_scope as _ttr1  # noqa: E402
import _wsc1_scope as _wsc1  # noqa: E402

FIRMWARE = "firmware/ecco_clock_dongle_stage3_4_free_power.yaml"
DURABLE_HEADER = "firmware/include/ecco_durable_snapshot.h"
EVIDENCE_HEADER = "firmware/include/ecco_recovery_evidence.h"
CAPABILITIES = "registry/inverter_capabilities.yaml"
STATE_MACHINE = "registry/transaction_state_machine.py"
HA_MANIFEST = "deployment/ha-manifest.yaml"
# Every artifact an entry may declare edits to (and that has a root hash).
PINNED = (FIRMWARE, DURABLE_HEADER, EVIDENCE_HEADER, CAPABILITIES, STATE_MACHINE, HA_MANIFEST)

ROOT_ID = "root"
ROOT_COMMIT = "004040b91b8fb94b783a6fbd40cae610c3316e08"
# sha256 (LF text, as Path.read_text returns it) of each pinned artifact on
# main @ 004040b. `git show 004040b:<path> | sha256sum`.
ROOT_SHA = {
    FIRMWARE: "934ba7ddd6806592b64d7cc63795aa0ee372238d2eaa314612565e2639cdd4d5",
    DURABLE_HEADER: "36c764bce649755c0865aad09f3669d56c64cef2bfd5edbd9252c9c735cfff01",
    EVIDENCE_HEADER: "c9b9b1d670ce8ef8ec33c5c1208326abd0213f042e8a69b1115b4ea85620875e",
    CAPABILITIES: "ea9a0bc97d6cbc593898631d3a20d85887e12a1839ec2dda651611287e68bf32",
    STATE_MACHINE: "50d1d54792403a0c41069c4f88c6144707aa93bacdd240dbf749128c99ceb4ce",
    HA_MANIFEST: "d582beb6b3873109365c9d901f3c9dfe6c26033e7c11551814179c953412815f",
}

# Counted quantities. Every Entry.deltas key must be one of these; a missing key
# means 0.
METRICS = (
    "scripts", "globals", "api_actions", "intervals", "sensors", "binary_sensors", "text_sensors",
    "switches", "buttons", "numbers", "selects",
    "commit_record", "load_record", "load_record_status",   # ecco_durable:: call sites in the firmware
    "modbus_writes", "modbus_reads",                         # analyzer ops
    "substitutions", "includes",                             # firmware YAML
    "durable_tag_strings",                                   # *_TAG declarations in the durable header
    "banned_fw",                                             # FB-A banned tokens in the firmware YAML
)

# The tokens FB-A reserved for itself; see test_fallback_profile_schema.py [9].
BANNED = re.compile(r"ecco_fallback|FALLBACK_PROFILE|FAILBACK_STATE|ecco_failback")

Reverter = Callable[[str], str]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_live(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


@dataclass(frozen=True)
class Entry:
    id: str
    pr: str
    commit: str                                  # main @ this merge: the state `checkpoints` describe
    reverts: Mapping[str, Reverter] = field(default_factory=dict)
    checkpoints: Mapping[str, str] = field(default_factory=dict)
    deltas: Mapping[str, int] = field(default_factory=dict)
    op_paths_changed: frozenset = frozenset()    # analyzer path names added or whose op list changed
    includes_added: tuple = ()                   # esphome.includes entries added (in order, appended)
    subst_added: Mapping[str, str] = field(default_factory=dict)   # substitution key -> EXACT value added
    subst_changed: Mapping[str, tuple] = field(default_factory=dict)  # existing key -> (old value, new value) changed
    subst_removed: tuple = ()                    # existing substitution keys removed
    fbh_includers: frozenset = frozenset()       # files that include the FB-A header (or name it in a YAML includes list)
    banned_fw_added: int = 0                     # FB-A banned-token occurrences added to the firmware YAML
    banned_files: frozenset = frozenset()        # home-assistant/ frontend/ deployment/ files allowed to carry them
    added_files: frozenset = frozenset()         # repo files the PR adds (not hashed; firmware/include/*.h entries are
                                                 # excluded from the pre-existing tag inventory, see declared_added_files)
    tags_declared: frozenset = frozenset()       # EXACT set of durable tag strings the headers this PR adds declare
                                                 # (any declaration style: see _tag_inventory.py)
    tags_promoted: frozenset = frozenset()       # subset of tags_declared that FB-A's model lists as PROSPECTIVE and this
                                                 # PR now declares for real (so they are not counted twice)
    note: str = ""
    # PEX (post-export entries only, _pex.py): exact-match reverters and the sha256 right AFTER the entry of each FROZEN file it edits
    # (a pub0 target that is not chain-pinned, or a _pex.ENROLLED file), and the entry's fingerprint (_pex.fingerprint: it hashes the
    # parent entry's fingerprint, so the post-export entries form one hash-linked, append-only sequence).
    frozen_reverts: Mapping[str, Reverter] = field(default_factory=dict)
    frozen_checkpoints: Mapping[str, str] = field(default_factory=dict)
    fingerprint: str = ""


# ---------------------------------------------------------------------------
# The chain, in MERGE order on main. APPEND new entries at the end.
# ---------------------------------------------------------------------------
ENTRIES: tuple[Entry, ...] = (
    Entry(
        id="fba", pr="#54", commit="97450aa",
        # FB-A edited NONE of the pinned artifacts: no reverters, no checkpoints.
        fbh_includers=_fba.HEADER_INCLUDERS,
        added_files=_fba.ADDED_FILES,
        note="fallback profile schema v1 - behaviour-free; adds a header, its Python model and two suites",
    ),
    Entry(
        id="mtou1", pr="#53", commit="37f9958",
        reverts={FIRMWARE: _mtou1.pre_mtou1_text},
        checkpoints={FIRMWARE: "943856c4ca46f652b34dffdb331955e8aac0d011e21cc23fac35b56b8f9c944e"},
        deltas={"globals": 2, "intervals": 1},
        note="Manual TOU Phase 1 ownership gates: six apply scripts, seven Load buttons, 2 RAM globals, 1 RAM-only interval",
    ),
    Entry(
        id="dump_v2", pr="#52", commit="ca7474e",
        reverts={FIRMWARE: _dv2.pre_dump_v2_firmware, DURABLE_HEADER: _dv2.pre_dump_v2_header},
        checkpoints={
            FIRMWARE: "9d09152744250623ec2f4e3e206a928f1251fb0b1dcf7b3ae1a858c5ae4ec314",
            DURABLE_HEADER: "d57cd3b5b951b97e45872be4485c63beec58f604db08ef33fb660b8251e871af",
        },
        deltas={"globals": 2, "commit_record": 2, "load_record": 1, "durable_tag_strings": 1},
        note="Dump V2 durable ownership evidence: three Dump scripts, on_boot, 2 RAM globals, durable header",
    ),
    Entry(
        # Not merged yet: the checkpoint is the firmware content this branch adds, which a merge leaves unchanged.
        id="fbc1", pr="FB-C1", commit="unmerged",
        reverts={FIRMWARE: _fbc.pre_fbc1_text},
        checkpoints={FIRMWARE: "dd9bc59890d6d514c8e60f6a6c6a48615192429f414df2c244c26b9d9950d6d3"},
        # Zero Modbus reads/writes, zero commit/load/status sites, zero durable tags, zero op paths, no include:
        # all measured by test_scope_chain.py / test_failback_shadow_core.py [S], none declared.
        deltas={"globals": 42, "intervals": 1, "text_sensors": 5, "substitutions": 5},
        subst_added={
            "ecco_failback_shadow_episode_close_ms": "300000",
            "ecco_failback_shadow_start_max_ms": "30000",
            "ecco_failback_shadow_assumed_reboot_timeout_ms": "900000",
            "ecco_failback_shadow_publish_min_ms": "10000",
            "ecco_failback_shadow_soak_publish_min_ms": "60000",
        },
        banned_fw_added=14,                      # 5 substitution keys + 9 ${ecco_failback_shadow_*} uses in the interval
        added_files=_fbc.ADDED_FILES,
        note="Failback Shadow instrumentation: RAM-only, zero-authority observer - 5 substitutions, 42 RAM globals, "
             "5 diagnostic text sensors, 1 RAM-only 1s interval; no Modbus, durable, NVS, script or control change",
    ),
    Entry(
        # Not merged yet: the checkpoint is the firmware content this branch produces, which a merge leaves unchanged.
        # FB-B0 was prepared on b3fcdfc (before FB-T0 / FB-C1); its reverter edits only the esphome: block, so it commutes
        # with fbc1's and, applied to the live firmware, reproduces fbc1's checkpoint (dd9bc598...) byte for byte.
        id="fbb0", pr="FB-B0", commit="unmerged",
        reverts={FIRMWARE: _fbb.pre_fbb0_firmware},
        checkpoints={FIRMWARE: "a61709c3fe42a8da60e16652891888988d96254be9f37e844ab665543d8c5881"},
        # The esphome: block only (min_version 2026.4.0 -> 2026.8.2 is not a counted quantity). Zero Modbus reads/writes,
        # zero commit/load/status sites, zero durable-header tag strings (the new tag lives in FB-B0's OWN header, see
        # tags_declared), zero op paths, zero entities / scripts / globals / intervals: measured, not declared.
        deltas={"includes": 4},
        includes_added=_fbb.ADDED_INCLUDES,
        # The ONLY files that include the FB-A header after FB-B0: the firmware YAML (its includes: list) and the model header.
        fbh_includers=frozenset(_fbb.FBA_INCLUDERS),
        banned_fw_added=4,                       # exactly the four `- include/ecco_fallback*` lines; no lambda, entity or substitution
        added_files=frozenset(_fbb.ADDED_FILES),
        # The FBW witness tag: FB-A reserved it as PROSPECTIVE (same exact string, same preference key); FB-B0 declares it.
        tags_declared=frozenset({"ecco_failback_provision_v1"}),
        tags_promoted=frozenset({"ecco_failback_provision_v1"}),
        note="Fallback durable foundation: witness-first direct NVS primitive compiled in via 4 esphome includes "
             "(min_version 2026.8.2), ZERO call sites, no runtime NVS write, no Modbus, no entity / script change",
    ),
    Entry(
        # Not merged yet: the checkpoints are the content this branch produces, which a merge leaves unchanged.
        # FB-B1 = the read-only "Review Current Configuration". It edits the firmware YAML in thirteen places (ten pure
        # insertions, three reworded operator texts; _fbb1_scope.HUNKS) and the deployment manifest in one (a frontend_assets
        # stanza). Its reverter applies to the live text FIRST (newest first), so fbb0's include-list reverter then sees the
        # include list ending in ecco_fallback_durable.h exactly as before. The new interval sits between the FP evidence-expiry
        # interval and FB-C1's, never last (the Manual TOU tick must stay the last interval).
        # Four OLDER suites could not be chain-scoped and carry minimal, commented FB-B1 / D14 edits (each keeps its assertions):
        # test_sg06_boot_durable_read_fail_closed (SG-06's exact reverter now gets the as-of-dump_v2 boot lambda),
        # test_fallback_durable_model (include-dir listing is chain-relative), test_sg01_phase0_harness (the FB lambdas are split
        # off the 'guard changes no parse' sweep and proven refused separately) and test_fallback_durable_harness ([6] FbbSim).
        id="fbb1", pr="FB-B1", commit="unmerged",
        reverts={FIRMWARE: _fbb1.pre_fbb1_firmware, HA_MANIFEST: _fbb1.pre_fbb1_manifest},
        checkpoints={
            FIRMWARE: "aa0d9f5286f8613d20957af1b561134007bfc69d8b50f0528295548b6e0d24de",
            HA_MANIFEST: "d15d8fd2781e43585ddb8829f5af4cfa34e3e8b0b62e67d37fd5656b398bb832",
        },
        # Zero Modbus WRITES, zero commit/load/status sites (the boot read goes through the direct primitive, never
        # ecco_durable::load_record*), zero durable-header tag strings, zero substitutions / API actions / switches / numbers /
        # selects / sensors: all measured by test_scope_chain.py / test_fallback_capture_scope.py [S], none declared.
        deltas={"scripts": 3, "globals": 46, "text_sensors": 9, "buttons": 1, "intervals": 1, "modbus_reads": 4, "includes": 1},
        # The three new paths: the capture dispatch (the only one with ops: FOUR FC03 reads 230/3, 241/53, 230/3, 241/53), the
        # synchronous review gate and the button that dispatches it (no ops of their own).
        op_paths_changed=frozenset({"fallback_profile_capture_dispatch", "fallback_profile_review",
                                    "fallback_profile_review_button"}),
        includes_added=_fbb1.ADDED_INCLUDES,
        banned_fw_added=9,
        banned_files=frozenset({"home-assistant/dashboards/ecco_pro.yaml"}),
        added_files=_fbb1.ADDED_FILES,
        note="Review Current Configuration: READ-ONLY review of the inverter fallback-profile registers (4 FC03 reads, zero "
             "Modbus writes, zero NVS writes, zero authority) - boot-time read-only load of the saved views, 3 scripts, 1 button, "
             "9 text sensors, 1 RAM-only 10 s interval, 3 boot-load retention globals, 3 reworded unreadable-marker texts",
    ),
    Entry(
        # Not merged yet: the checkpoint is the content this branch produces, which a merge leaves unchanged.
        # FB-B2 = Fallback Profile SAVE / REPLACE CORRUPT / INVALIDATE on the ESP NVS (witness FBW first, then profile FBP).
        # It edits the firmware YAML in twenty-one places (_fbb2_scope.HUNKS: fourteen pure insertions and seven one-line
        # replacements; fourteen of the twenty-one sit INSIDE FB-B1's own text), and nothing else that is chain-pinned.
        # Its reverter applies to the live text FIRST (newest first), so fbb1's reverter then finds its anchors again.
        # What does NOT move: the Modbus surface (SAVE re-reads through the EXISTING four FC03 reads of the
        # capture dispatch: reads 64 -> 64, writes 52 -> 52), commit_record / load_record / load_record_status stay 57 / 7 / 3,
        # no durable tag string, no substitution, no text sensor, no button, no interval (the arm lifetime is a second lambda of
        # the existing 10 s interval). The ONE new analyzer path is the SAVE gate (it only script.execute()s the dispatch); the
        # INVALIDATE script has no op and takes no lock. The FB durable call sites (commit_transition_t 0 -> 2, nvs_set_blob 1 -> 1,
        # write_one_ 2 -> 2) are not chain metrics: test_fallback_save_scope.py counts them.
        # Older suites edited by FB-B2 (every edit carries an `FB-B2:` or `FB-B2 (D8):` comment, none weakened). The COMPLETE ledger, each
        # entry with an exact-content check and a completeness check, is test_fallback_save_scope.py [6]:
        #   test_fallback_nvs_keyhash.py            switch count 9 -> 10 (the arm switch)
        #   test_fallback_durable_harness.py        the std::array global set 5 -> 6 (fallback_profile_save_ctx_words)
        #   test_fallback_profile_capture.py        D8: READY_B9 is the reworded CANDIDATE READY text (a Save exists now)
        #   test_fallback_capture_model.py          D8: capture-state group gains CAPTURE_SAVING, READY text, one new READY check
        #   test_fallback_capture_host_compile.py   D8: mutants 04 / 05 re-anchored to the new READY text, one SAVING-name mutant
        #   test_fallback_recovery_dashboard.py     the card's write surface (entity / service-domain / B2 werr-us / B3 SAVING / node-floor pins)
        #   support modules (additive)              _fbb_harness.py, _fbb1_engine.py, _fbb1_xpile.py, _fbb1_types.py, _fbb1_fbcap.py,
        #                                           _fbb1_lambda_compile.py (the D8 header + mirror edit ecco_fallback_capture.h / fallback_capture.py)
        # Every other firmware-count pin is chain-anchored and needed no edit (those suites carry no FB-B2 mention at all).
        id="fbb2", pr="FB-B2", commit="unmerged",
        reverts={FIRMWARE: _fbb2.pre_fbb2_firmware},
        checkpoints={FIRMWARE: "dd062d02310f3d28e0d5cfb1eb9dc398dd63cafee8b50669ea76f7bd48125f68"},
        deltas={"scripts": 2, "globals": 18, "api_actions": 1, "switches": 1, "includes": 1},
        op_paths_changed=frozenset({"fallback_profile_save"}),
        includes_added=_fbb2.ADDED_INCLUDES,
        banned_fw_added=12,
        added_files=_fbb2.ADDED_FILES,
        note="Fallback Profile SAVE / REPLACE CORRUPT / INVALIDATE: api action fallback_profile_execute + arm switch + SAVE gate "
             "script (dispatches the existing 4-read capture dispatch, SAVE_FINAL = verify + commit) + synchronous INVALIDATE "
             "script; ZERO new Modbus operation, ZERO inverter write, FBW then FBP via the single FB-B0 commit_transition_t "
             "(2 call sites), RAM-only state, no durable tag",
    ),
    Entry(
        # Not merged yet: the checkpoints are the content this branch produces, which a merge leaves unchanged.
        # FB-B3 = the COMPLETE final stage (Slices A + B + C + integration): the Live Match firmware foundation, the Home Assistant
        # status / operator-action / System Health layer, the dashboard + manifest + InfluxDB v1.3 + VERSION surfaces.
        # CHAIN-PINNED edits (exact-match reverters, checkpoints below):
        #   firmware YAML  _fbb3_scope.HUNKS - thirteen PURE INSERTIONS, no pre-existing line modified: ten RAM globals (six RAW_CACHE_EXT
        #                  + four fence scalars), RAW_CACHE_EXT assignments in the existing config-poll response handlers (Block A / B,
        #                  zero new Modbus operation), the B10 text sensor + boot seed, ONE lambda-only script `fallback_profile_live_refresh`
        #                  (fence tick + Live Match, synchronous), its execution from the 10 s housekeeping interval and from the five
        #                  runtime paths that publish B1 (so B10 never lags B1)
        #   ha-manifest    _fbb3_ha_scope.MANIFEST_HUNKS - two package entries, InfluxDB reference v1.3, firmware-first note, release stamp
        # NOT chain-pinned but exact-reverted by the same generated module (_fbb3_ha_scope): the dashboard (11 hunks -> main @ 87e6151 byte
        # for byte, proven by test_fallback_recovery_dashboard.py [15]) and VERSION.yaml (2 hunks).
        # Measured, not declared: zero Modbus reads / writes (64 / 52), zero commit / load / status / NVS sites, zero durable tags, no
        # substitution, no include, no api action, no switch / button / interval.
        # NEW files are listed in added_files (packages, HA suite, InfluxDB v1.3, notes, scope modules, the two FB-B3 suites). Older suites
        # edited by FB-B3 carry minimal commented `FB-B3` edits (test_fallback_recovery_dashboard, test_fallback_save_scope, the FB-B1
        # harness / invalidate-kit support modules and the HA / health suites); see FB_B3_IMPLEMENTATION_NOTES.md section 5.
        id="fbb3", pr="FB-B3", commit="unmerged",
        reverts={FIRMWARE: _fbb3.pre_fbb3_firmware, HA_MANIFEST: _fbb3.pre_fbb3_manifest},
        checkpoints={FIRMWARE: "645a297a009403fcf4092d930f8735f627294642c2934dcdde5caa756e37d65f", HA_MANIFEST: "3cebe846fa7ff6692b28ff850d799c0a56ce314499f03a3d8ed902df2c279757"},
        deltas={"scripts": 1, "globals": 10, "text_sensors": 1},
        banned_fw_added=_fbb3.BANNED_FW_ADDED,
        banned_files=_fbb3.BANNED_FILES,
        added_files=_fbb3.ADDED_FILES,
        note="FB-B3 complete: Live Match foundation (RAW_CACHE_EXT, RAM-only write fence, B10 + synchronous refresh script) + HA status / "
             "operator-action / System Health packages + Safety view / tile / chips / banner + InfluxDB v1.3 + manifest; ZERO Modbus "
             "operation, ZERO NVS access, ZERO inverter authority",
    ),
    Entry(
        # Not merged yet: the checkpoint is the content this branch produces, which a merge leaves unchanged.
        # FB-C2 = the real Failback Shadow EVALUATOR (shadow-only): ONE pure evaluator header (ecco_failback_shadow.h, a new
        # esphome include) called ONCE per 1 s tick (MODE_IF_LOST, the readiness plan = the Verdict) by the existing FB-C interval,
        # and the Verdict / Inputs / Episode / Soak publication that carries its plan. CHAIN-PINNED edit: firmware YAML
        # _fbc2_scope.EDITS - fourteen exact (before, after) edits
        # (one substitution, one include, 39 RAM globals, a comment, the cache-age static asserts of lambda 0 and the tick lambda's
        # evaluator block / edge freeze / close outcome / verdict counting / publication). Reverted FIRST, newest first, so the older
        # suites still see the FB-B3 firmware byte for byte; none of them was re-hashed.
        # Measured, not declared: ZERO Modbus reads / writes (64 / 52), zero commit / load / status / NVS sites, zero durable tags,
        # zero scripts / api actions / switches / buttons / numbers / selects / intervals / sensors / text sensors, no op path.
        id="fbc2", pr="FB-C2", commit="unmerged",
        reverts={FIRMWARE: _fbc2.pre_fbc2_firmware},
        checkpoints={FIRMWARE: "592c25a21095d63342b1ab08531af494db2ad04bb2df13c66f57f95bc45595d7"},
        deltas={"globals": len(_fbc2.NEW_GLOBAL_IDS), "includes": 1, "substitutions": 1},
        subst_added={_fbc2.SUBSTITUTION[0]: _fbc2.SUBSTITUTION[1]},
        includes_added=(_fbc2.INCLUDE_ENTRY,),
        banned_fw_added=_fbc2.BANNED_FW_ADDED,
        added_files=_fbc2.ADDED_FILES,
        note="FB-C2 shadow evaluator: pure header + mirror, the 1 s shadow tick gathers by value and publishes the deterministic plan "
             "(Verdict / Inputs / Episode kind + frozen edge plan / would-latched / Soak); ZERO Modbus operation, ZERO NVS access, ZERO "
             "inverter authority, nothing reads the shadow",
    ),
    Entry(
        # Not merged yet; replayed onto main @ 5e59d9c (fbc2 = FB-C2 merged as PR #63, remediated d172574; PR #64 is CI only) and
        # reconciled with the final FB-C2 contract (readiness Verdict, Inputs alt / pa). FB-C3 = the Home Assistant shadow UX (status row shadow_episode,
        # FAILBACK_SHADOW_EPISODE, the decoder sensor, the Safety-view line / banner / technical block). It edits NO chain-pinned
        # artifact: the firmware YAML, the shared headers and the deployment manifest are byte-identical to main / FB-C2 (so there is no reverter and
        # no checkpoint here) and every counted quantity (Modbus reads / writes, durable sites, scripts, entities, globals ...) is unchanged:
        # nothing is declared because nothing moved, and test_scope_chain measures that. Its one pre-existing non-pinned edit, the dashboard,
        # is undone exactly by _fbc3_scope.pre_fbc3_dashboard (applied before the FB-B3 reverter by test_fallback_recovery_dashboard.py).
        # BLK-46 token-ban amendment: the HA suite spells `ecco_fallback` entity ids (declared below); `ecco_failback` is spelled only as the
        # five existing shadow entity ids in the status package (test_fallback_profile_schema.py [FB-C3]).
        id="fbc3", pr="FB-C3", commit="unmerged",
        banned_files=_fbc3.BANNED_FILES,
        added_files=_fbc3.ADDED_FILES,
        note="FB-C3 shadow UX: HA-only (status row, decoder sensor, health reason / check, Safety view); ZERO firmware change, ZERO "
             "Modbus operation, ZERO NVS access, ZERO inverter authority, zero new control surface",
    ),
    Entry(
        # FB-D1 (RTC / polling / liveness hardening, branch feature/fbd1-rtc-liveness): edits the firmware YAML in twelve places -
        # _fbd1_scope.EDITS: the RTC write / read terminal handlers (on_not_sent, on_custom_response), the NTP-abort release,
        # the deadline breaker / invariant gate / lock-release edge in the 1 s RTC tick, the quiet-bus write dispatch, the
        # pure correction policy (include/ecco_rtc_policy.h) in the read handler, the telemetry / configuration poll
        # ownership re-checks before every delayed block with the unified invalidation handlers, and the configuration poll
        # catch-up interval. The reverter reproduces the FB-C2 firmware byte for byte (FB-C3 edits no firmware), so the older
        # suites still see it unchanged; none of them was re-hashed.
        # Measured, not declared: ZERO Modbus reads / writes (64 / 52), zero commit / load / status / NVS sites, zero durable
        # tags, zero scripts / api actions / switches / buttons / numbers / selects / sensors / text sensors, no op path.
        id="fbd1", pr="FB-D1", commit="unmerged",
        reverts={FIRMWARE: _fbd1.pre_fbd1_firmware},
        checkpoints={FIRMWARE: "104033c319d71f4d98ebcf8dc37fa2e4b6838a6597dec1da5eeb93c879a51aa2"},
        deltas={"globals": len(_fbd1.NEW_GLOBAL_IDS), "intervals": 1, "includes": 1},
        includes_added=(_fbd1.INCLUDE_ENTRY,),
        banned_fw_added=_fbd1.BANNED_FW_ADDED,
        added_files=_fbd1.ADDED_FILES,
        note="FB-D1 RTC / poll liveness: every RTC and poll Modbus action has all five terminal handlers, no RTC path can strand "
             "correction_in_progress (NTP-abort release + 90 s quiet-bus deadline breaker), polls re-check ownership before every "
             "delayed block and owe a catch-up instead of interleaving, and the pure ecco_rtc policy decides when an automatic "
             "correction may be queued; ZERO new Modbus operation, ZERO NVS access, ZERO new inverter authority",
    ),
    Entry(
        # lic0 (the v0.9.0 public-release licence alignment, _lic0_scope.py): the Energy Actions card becomes GPL-3.0-or-later and
        # its bundle is rebuilt from the UNCHANGED source with legalComments "eof", so Lit's BSD-3-Clause notices ship inside it
        # (the old bytes + one appended licence block). It edits no chain-pinned artifact: no reverter, no checkpoint, zero deltas
        # (measured by test_scope_chain.py). The three older suites that pin the card folder hash lic0's pre_lic0_bytes(...) of each
        # file (commented `LIC0:`), the exact pre-lic0 bytes, so none of them was re-hashed; test_lic0_transition.py proves it.
        id="lic0", pr="LIC0", commit="public-release-0.9.0",
        added_files=frozenset({"registry/tests/_lic0_scope.py", "registry/tests/test_lic0_transition.py"}),
        note="v0.9.0 licence alignment of frontend/ecco-energy-actions-card: GPL-3.0-or-later declared, Lit BSD-3-Clause notices kept "
             "at the end of the rebuilt bundle (code bytes identical); ZERO firmware change, ZERO Modbus operation, ZERO behaviour change",
    ),
)

# ---------------------------------------------------------------------------
# pub0: the PUBLIC-EXPORT transition (docs/public-release/PUBLIC_RELEASE_BUILD_SPEC.md C.3). Not a PR on main: the declared,
# exact, reversible sanitisation that turns this private tree into the public export (_pub0_scope.py; the manifest of every site is
# registry/tests/fixtures/pub0_manifest.json, fingerprint PUB0_FINGERPRINT). It is the NEWEST entry of the exported tree's chain and
# is in CHAIN only there (_pub0.EXPORTED, flipped by pub0 itself): in the private tree the live artifacts are pub0's SOURCE, so
# appending it would be a false claim. test_pub0_transition.py proves this entry in the private tree too, on the in-memory export.
# CHAIN-PINNED edit: registry/inverter_capabilities.yaml only (its device-slug entity ids; no entry before pub0 ever edited it, so
# its reverter returns the root file byte for byte). The firmware, both headers, the state machine and the manifest spell no pub0
# token: no reverter, no checkpoint, zero deltas, all measured by test_scope_chain.py.
# Older suites whose pins hash a pub0-edited file that is NOT chain-pinned (the dashboard, the Energy Actions frontend folder, the
# InfluxDB v1.2 options, the status / heartbeat packages) carry a minimal commented `PUB0:` edit: they hash _pub0.private_view(...)
# of the file - the identity in the private tree, the exact reverse in the export. The complete ledger is test_pub0_transition.py [6].
# FRESH-HISTORY (recorded exception, no pin touched): _fbb2_static_lib.base_text() now undoes only the fbb1..fbb2 entries from the
# as-of-fbb2 text it is handed (test_fresh_history_fallback.py), so test_fallback_save_static_pins passes without commit 65e4be5.
# ---------------------------------------------------------------------------
PUB0_FINGERPRINT = "921c3ffefb5b233ffc7fd4d579f1c710fa1278fde03f9567eff9bf61269f45d6"
PUB0 = Entry(
    id="pub0", pr="PUB0", commit="public-export",
    reverts={CAPABILITIES: _pub0.reverter(CAPABILITIES)},
    checkpoints={CAPABILITIES: "efc8bc7e5b7a086ce42c01b7bcedcb62114afcf1e99feecba0d49b7a98a89ca5"},
    note="public-export sanitisation: the private device slug -> the generic default slug, the Octopus meter serial / MPANs -> "
         "placeholders, the export flag, the register map's provenance wording and its six personal-name attributions; exact sites from the pub0 manifest, exact reverse for the proofs; ZERO firmware change, "
         "ZERO Modbus operation, ZERO behaviour change",
)
EXPORT_ENTRIES: tuple[Entry, ...] = (PUB0,)

# ---------------------------------------------------------------------------
# PEX: the POST-EXPORT EDIT LAYER (schema ecco-pex/1; registry/tests/_pex.py, docs/dev/post-export-edit-layer.md). The public tree is
# the pub0 export and the development base: every later change is made ON the export. Each one is ONE Entry appended here, in merge
# order on the public main, AFTER pub0 (never in ENTRIES, which are closed: test_pex_transition.py pins them). It declares its
# chain-pinned edits exactly as above, its edits to the files pub0 froze (frozen_reverts / frozen_checkpoints), and its hash-linked
# fingerprint. In CHAIN only in the export (like PUB0). _pex.as_of_pub0() undoes these entries newest first, sha256-checked at every
# step: test_pub0_transition.py proves pub0 on the tree AS OF pub0 (byte for byte the 57 manifest result hashes), and an older suite
# whose historical pin names a file a post-export entry may edit reads that file the same way (each such read is a commented `PEX`
# edit, counted by test_pex_transition.py [8]); its live safety invariants keep reading the live file.
# pex0 = the foundation: the layer itself and the routing of those historical pins (_pex0_scope.py). ZERO product / feature change:
# no firmware, Home Assistant package, dashboard, manifest or registry edit (no chain-pinned reverter, no delta).
# ---------------------------------------------------------------------------
PEX0 = Entry(
    id="pex0", pr="PEX0", commit="unmerged",
    frozen_reverts={rel: _pex0.reverter(rel) for rel in _pex0.FROZEN_EDITS},
    frozen_checkpoints={   # sha256 (LF) of each routed suite after pex0; as of pub0 each is its pub0 manifest result
        "home-assistant/tests/test_ecco_fallback_packages.py": "cf06781407ba89f83c52099b2fed4fe1dbd7e1d1071153023c45c9d5a08ec34e",
        "home-assistant/tests/test_ecco_shadow_check_ux.py": "8794ce164f410da7147466a77950b0e66b6e74515cc71a281463135f2502a632",
        "registry/tests/test_fallback_recovery_dashboard.py": "a14cbf4771491f58ee3c0eac0ab94202f553dbc2f9c6f46753b8c0717516d43a",
    },
    added_files=_pex0.ADDED_FILES,
    # _pex.fingerprint(PEX0): hashes its parent PUB0_FINGERPRINT and the before / after sha256 of the three routed suites
    fingerprint="c91d3a5834cef6b69f692bd8c301a478138ac7627b29c53a0a0e35cac29b36f8",
    note="PEX foundation (schema ecco-pex/1): the post-export edit layer and the routing of the historical pins of three older suites "
         "through _pex.as_of_pub0; ZERO firmware, Home Assistant, dashboard, manifest or registry change, ZERO behaviour change",
)
# dtgp1 (configurable Dump-to-Grid command ceiling; _dtgp1_scope.py, docs/dev/dump-to-grid-ceiling.md): the first product change made
# on the export after the foundation pex0. CHAIN-PINNED edit: the firmware YAML in seven places, _dtgp1_scope.EDITS - the source of
# truth's comment, one substitution (the runaway backstop floor), the command-relative absolute backstop in ecco_battery_power's
# on_value and its END text, a fifth compile-time-only on_boot lambda, one diagnostic read-back sensor and the REVIEW final lambda
# re-judging W2 against the configured ceiling after review_evaluate. No other firmware file changes (the W2 header keeps its generic
# 3000 W constant: test_failback_shadow_ha_contract.py pins every git-tracked firmware file except this YAML, and a firmware header is
# neither frozen nor chain-pinned). The reverter reproduces the FB-D1 firmware byte for byte (lic0, pub0 and pex0 edit no firmware),
# so every older suite still sees it unchanged; none of them was re-hashed.
# FROZEN edit (PEX): the dashboard's W2 wording, one line (_dtgp1_scope.DASHBOARD_EDITS: the recovery card's wording, no wattage); as
# of pub0 the dashboard is the export byte for byte.
# ONE older suite carries a minimal commented `DTGP1:` edit, no pin touched: test_fallback_durable_model.py takes the substitution keys
# it sets aside from the entries up to its own anchor fbb0 (exactly FB-C1's five) instead of from every entry, because dtgp1 is the
# first entry to declare a substitution outside the ecco_failback_shadow_* family. test_fbd1_liveness.py needs none: since pex0 it
# reads its FB-D1 baseline as of fbd1 through the chain.
# Measured, not declared: ZERO Modbus reads / writes (64 / 52), zero commit / load / status / NVS sites, zero durable tags, zero
# scripts / api actions / switches / buttons / numbers / selects / globals / intervals / text sensors, no op path.
DTGP1 = Entry(
    id="dtgp1", pr="DTGP1", commit="unmerged",
    reverts={FIRMWARE: _dtgp1.pre_dtgp1_firmware},
    checkpoints={FIRMWARE: "9e49b229b31568e059da353ef30fd7a3b8d8cf9af1068c3edb19b7cb0d044c55"},
    deltas={"sensors": 1, "substitutions": 1},
    subst_added={_dtgp1.SUBSTITUTION[0]: _dtgp1.SUBSTITUTION[1]},
    banned_fw_added=_dtgp1.BANNED_FW_ADDED,
    added_files=_dtgp1.ADDED_FILES,
    frozen_reverts={_dtgp1.DASHBOARD_REL: _dtgp1.pre_dtgp1_dashboard},
    frozen_checkpoints={   # sha256 (LF) of the dashboard after dtgp1; as of pub0 it is its pub0 manifest result
        _dtgp1.DASHBOARD_REL: "fa0efedfe686fcd9cf57adf7e4b5838987efa81929d966ffd945d37145b579c9",
    },
    # _pex.fingerprint(DTGP1): hashes its parent pex0's fingerprint and every declaration above
    fingerprint="313f73eadd0c104cd1e81f35690fac52e0b065b0eef3eed35c9718f965baeb6c",
    note="configurable Dump-to-Grid command ceiling: ecco_dump_controller_max_ceiling_w stays the one source of truth (default "
         "3000 W) with compile-time validation (decimal, above the floor, a rounding multiple, <= the site TOU ceiling, <= 8000 W); "
         "the absolute runaway backstop follows the current command above the live-validated 3000 W level (identical at or below "
         "it); W2 follows the configured ceiling; one read-back sensor; ZERO new Modbus operation, ZERO NVS access, ZERO new "
         "inverter authority",
)
# fbrp1 (public fallback records / design basis; _fbrp1_scope.py, docs/architecture/fallback/FALLBACK_DESIGN_BASIS.md): a records and
# documentation change made on the export after dtgp1. It publishes the fallback design basis and the stage status (FB-B3 closed;
# FB-C2 / FB-C3 / FB-D1 deployed and partially live-proven) and corrects public status text that still called the FB-C3 shadow display
# offline only. FROZEN edit (PEX): VERSION.yaml's 7.18.0 dashboard comment, one block (_fbrp1_scope.VERSION_EDITS);
# tested_in_home_assistant stays false; as of pub0 VERSION.yaml is the export byte for byte (its enrolled hash). README.md,
# SUPPORTED_HARDWARE.md, ARCHITECTURE.md and CHANGELOG.md are not frozen. No older suite is edited: the pub0-era VERSION.yaml pins
# already read the file through _pex.as_of_pub0 (pex0).
# Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, Home Assistant package,
# dashboard, frontend, deployment, registry, Intelligence or ecco_core byte; ZERO Modbus reads / writes (64 / 52).
FBRP1 = Entry(
    id="fbrp1", pr="FBRP1", commit="unmerged",
    added_files=_fbrp1.ADDED_FILES,
    frozen_reverts={_fbrp1.VERSION_REL: _fbrp1.pre_fbrp1_version},
    frozen_checkpoints={   # sha256 (LF) of VERSION.yaml after fbrp1; as of pub0 it is its enrolled hash
        _fbrp1.VERSION_REL: "73566c51c016734d251fc5da0794aa16c2e3abdc7362e2238925d616c2cde980",
    },
    # _pex.fingerprint(FBRP1): hashes its parent dtgp1's fingerprint and every declaration above
    fingerprint="46cf76256da78b24e2fd59692f0bf126eba059352c37006542708c64b38e8f8c",
    note="public fallback records / design basis: the fallback design basis and stage status published "
         "(docs/architecture/fallback/FALLBACK_DESIGN_BASIS.md) and the stale FB-C3 status corrected (VERSION.yaml comment; "
         "tested_in_home_assistant stays false); records and documentation only: ZERO firmware, Home Assistant package, dashboard, "
         "frontend, deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation, ZERO behaviour change",
)
# rtcf1 (FB-D1 follow-up: the RTC correction-failure health alert; _rtcf1_scope.py): a Home Assistant health change made on the export
# after fbrp1. sensor.ecco_health_rtc represents the designed check rtc_correction_failures_recent from the EXISTING firmware sensor
# "Failed Corrections Since Boot": WARNING / RTC_CORRECTION_FAILURES_RECENT for 1800 s after an observed numeric increase (never a
# reboot reset or a first value after unknown), UNKNOWN for an unreadable counter, with last_failure_at / last_result attributes; the
# other RTC checks, ranks, reason codes and presentation are unchanged. FROZEN edits (PEX): the health package, the check registry
# record (designed -> implemented_offline) and docs/SYSTEM_HEALTH_ARCHITECTURE.md (_rtcf1_scope.FROZEN_REVERTERS); as of pub0 each is
# the export byte for byte. CHANGELOG.md is not frozen. No older suite is edited.
# Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, frontend, dashboard,
# deployment, Intelligence or ecco_core byte; ZERO Modbus reads / writes (64 / 52); no HA control surface (template keys only).
RTCF1 = Entry(
    id="rtcf1", pr="RTCF1", commit="unmerged",
    added_files=_rtcf1.ADDED_FILES,
    frozen_reverts=dict(_rtcf1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after rtcf1; as of pub0 each is its pub0 manifest result
        _rtcf1.HEALTH_PKG_REL: "a76d43a598cf1ce1639c1a0f67b8cc47eb4a433169f61024c2dd74243e81a165",
        _rtcf1.CHECKS_REL: "12904c78b851923ad3252a4c2d7e9469538e0baf7381857f31865b5de2817855",
        _rtcf1.ARCH_DOC_REL: "6e3609c16aacc97e5e2396d9a112f3e049b5f111980b0ac12774eb4b2332858f",
    },
    # _pex.fingerprint(RTCF1): hashes its parent fbrp1's fingerprint and every declaration above
    fingerprint="02d4bf53955acc3788c9df5972327bb62d5af028d8b9e46e0aa872c4fc94b0a0",
    note="RTC correction-failure health alert (FB-D1 follow-up): sensor.ecco_health_rtc represents rtc_correction_failures_recent from "
         "the existing Failed Corrections Since Boot sensor (WARNING for 1800 s after an observed increase, reboot reset and Home "
         "Assistant restart never count, unreadable is UNKNOWN); Home Assistant health and records only: ZERO firmware, frontend, "
         "dashboard, deployment, Intelligence or ecco_core change, ZERO Modbus operation, no new control surface",
)
# esb1 (security maintenance: the Energy Actions card builds with esbuild 0.28.1, Dependabot PR #12, GHSA-67mh-4wv8-2f99;
# _esb1_scope.py): made on the export after rtcf1. The card's package.json / package-lock.json are PR #12's exact blobs and the bundle
# is rebuilt: its code bytes before the licence block are IDENTICAL (lic0's pre-lic0 bundle, the FB-B3 code), only the trailing Lit
# licence block is regrouped by the newer esbuild (the same files, the same BSD-3-Clause notices). FROZEN edits (PEX): the three card
# files, enrolled by the owner-approved O3 amendment (_pex.ENROLLED; their pub0 state is their 883068d hash), and the three suites
# that pin the card folder's FB-B3 state, whose folder pin now reads a frozen card file AS OF pub0 (the pin value is unchanged)
# (_esb1_scope.FROZEN_REVERTERS); as of pub0 each file is the export byte for byte. test_lic0_transition.py, test_pex_transition.py,
# _pex.py, THIRD_PARTY_NOTICES.md, CHANGELOG.md and docs/dev/post-export-edit-layer.md are not frozen.
# Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, Home Assistant package,
# dashboard, deployment, registry, Intelligence or ecco_core byte; ZERO Modbus reads / writes (64 / 52); ZERO behaviour change.
ESB1 = Entry(
    id="esb1", pr="ESB1", commit="unmerged",
    added_files=_esb1.ADDED_FILES,
    frozen_reverts=dict(_esb1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after esb1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _esb1.PACKAGE_JSON_REL: "045e797d225140538f6b357683d8e5bd0a81fc4b92e10279d6dbd5a77a43933c",
        _esb1.PACKAGE_LOCK_REL: "f7ca9d7f0e48cc1680e06fada91c84b6ba4285228d7bbe623bf61430f2f4b52d",
        _esb1.BUNDLE_REL: "7674bc1acc13b5a305d37b6e0055b200cbb86c172395e07cb286567a76c07d2d",
        _esb1.SUITE_FBP_REL: "eb774df00f1ef0c158bdb03c4e5f69068fea80cd23e88d3bf6774ab1aa3566b8",
        _esb1.SUITE_SCU_REL: "25d13a54fd0bda3a67ef2835e3da50f41a1f5f98b7b00e0142bdb166e35df4fe",
        _esb1.SUITE_FRD_REL: "436c177be2e8796d57559ea1378a258ac387e6f9008ca192894e07239bc5a029",
    },
    # _pex.fingerprint(ESB1): hashes its parent rtcf1's fingerprint and every declaration above
    fingerprint="ee161454359816ee40e44c04dd0c009d0b96838ba912bcf606975bcb0049d528",
    note="Energy Actions card esbuild 0.21.5 -> 0.28.1 (Dependabot PR #12, GHSA-67mh-4wv8-2f99): package.json / package-lock.json "
         "(esbuild only) and the rebuilt bundle, whose code bytes are identical (only the Lit licence block is regrouped); the three "
         "card files enrolled (O3 amendment) and the three FB-B3 / FB-C3 folder pins read them as of pub0 (pin unchanged): ZERO "
         "firmware, Home Assistant, dashboard, deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation",
)
# wsc1 (the ECCO Weather & Solar card on the dashboard; _wsc1_scope.py): a dashboard change made on the export after esb1. One new
# view, "Weather & Solar", immediately after Overview, holding the read-only custom:ecco-weather-solar-card (added earlier as new files
# under frontend/ecco-weather-solar-card). FROZEN edit (PEX): the dashboard, one inserted view block (_wsc1_scope.DASHBOARD_EDITS); as
# of pub0 the dashboard is the export. No manifest stanza, no VERSION.yaml change, no older suite edited.
# Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, Home Assistant package,
# deployment, registry, Intelligence or ecco_core byte; ZERO Modbus reads / writes (64 / 52).
WSC1 = Entry(
    id="wsc1", pr="WSC1", commit="unmerged",
    added_files=_wsc1.ADDED_FILES,
    frozen_reverts={_wsc1.DASHBOARD_REL: _wsc1.pre_wsc1_dashboard},
    frozen_checkpoints={   # sha256 (LF) of the dashboard after wsc1; as of pub0 it is its pub0 manifest result
        _wsc1.DASHBOARD_REL: "f5f66efca4057a1aced7d7cf301b2cb0907f9e3da50818d4fab2fd712d2b4362",
    },
    # _pex.fingerprint(WSC1): hashes its parent esb1's fingerprint and every declaration above
    fingerprint="462f44d25c0c5dc7aa9df86c8865f6474b56193d80553804daaf3e3ff34feb5d",
    note="the read-only ECCO Weather & Solar card on the dashboard: one new view immediately after Overview with "
         "custom:ecco-weather-solar-card (Met.no forecast, sun times, the ECCO blended solar forecast, an hourly Solcast / actual PV "
         "chart, the existing accuracy scorecard); ZERO firmware, Home Assistant package, deployment, registry, Intelligence or "
         "ecco_core change, ZERO Modbus operation, no manifest stanza, no VERSION.yaml change",
)
# acfg1 (the read-only Advanced Configuration card on the dashboard; _acfg1_scope.py): made on the export after wsc1. The card
# (frontend/ecco-advanced-config-card, new files of the Phase 1A change, which needed no entry) becomes section 13 of the Inverter /
# Advanced view and is listed for deployment. CHAIN-PINNED edit: the deployment manifest, one frontend_assets stanza
# (_acfg1_scope.PINNED_REVERTERS; copy and resource registration stay manual). FROZEN edits (PEX): the dashboard (the section and the
# v7.19.0 header note, which also records the Weather & Solar view of wsc1), VERSION.yaml (dashboard 7.19.0, staged) and the two older
# suites whose live "exactly two frontend assets" pins are pub0-era facts, which now read that count as of pub0 with every pinned
# value unchanged (_acfg1_scope.FROZEN_REVERTERS); as of pub0 each file is the export byte for byte. The card's suite and README,
# test_pex_transition.py, CHANGELOG.md and docs/dev/post-export-edit-layer.md are not frozen.
# Measured, not declared: no delta, no op path, no substitution, no banned token; ZERO firmware, Home Assistant package, registry,
# Intelligence or ecco_core byte; ZERO Modbus reads / writes (64 / 52); the card cannot write.
ACFG1 = Entry(
    id="acfg1", pr="ACFG1", commit="unmerged",
    reverts=dict(_acfg1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after acfg1
        HA_MANIFEST: "694f4a71b1f72089f64912c41e32d739ab9aaf3089e1c9785905b8c9dc6963c2",
    },
    added_files=_acfg1.ADDED_FILES,
    frozen_reverts=dict(_acfg1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after acfg1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _acfg1.DASHBOARD_REL: "afae2a2b2e206355474d553567127546568ece6c43df83dc3ea57a117b1d2cac",
        _acfg1.VERSION_REL: "f47a36ba97fa5869891872b7e563bdf7600983ed2befae2b7c6fc5cfcc9bd3f1",
        _acfg1.SUITE_FBP_REL: "97800ea41b530243922385b7193bf67c0fde051ad1235b2965da159d8c0c3301",
        _acfg1.SUITE_FRD_REL: "7fefccfd13dc31b85a2cc3245d4e4f7f8a7e3ab2cdd258449e42c85677a727ae",
    },
    # _pex.fingerprint(ACFG1): hashes its parent wsc1's fingerprint and every declaration above
    fingerprint="43331ffff6819253b6106e1af9056253aa5105cec3b77be0a2c3b6ccf9554286",
    note="read-only Advanced / Experimental Configuration card on the dashboard: section 13 of the Inverter / Advanced view (the "
         "card alone, quoted default device slug), dashboard 7.19.0 staged (also recording the Weather & Solar view of wsc1), one "
         "manual frontend_assets stanza in the manifest; the two older live 'exactly two frontend assets' pins read the pub0-era "
         "manifest (values unchanged): ZERO firmware, Home Assistant package, registry, Intelligence or ecco_core change, ZERO "
         "Modbus operation, the card cannot write",
)
# ovw1 (ECCO Overview V2: the dashboard's Overview view rebuilt as nine sections; _ovw1_scope.py): made on the export after acfg1. The
# Overview becomes nine `type: grid` sections (spans 4, 4, 3, 1, 2, 2, 3, 1, 4): the compact status banner (the hero's JavaScript state
# machine, pills and vocabulary kept verbatim, now also reading the Dump to Grid lease states), the Weather & Solar card's solar strip
# and compact daily layouts, the Energy Flow card beside a slim status column, the Energy Actions card in its new presentation-only
# `layout: tabbed` followed directly by the Known-Good Profile bar, decision support from existing entities, the Power Flow chart beside
# an electrical detail list and one merged System Health card. FROZEN edits (PEX): the dashboard (the v7.20.0 header note and the whole
# Overview block), VERSION.yaml (dashboard 7.20.0, staged), the Energy Actions card's source and config (NEW enrolments, the owner-
# approved O3 amendment of 2026-10-09: the FB-B3 / FB-C3 folder pins and the lic0 suite pin their pub0-era state), its README (a pub0
# target) and its rebuilt bundle (enrolled by esb1), and the three suites whose folder pin now skips the files a post-export entry added (the pin value is
# unchanged) (_ovw1_scope.FROZEN_REVERTERS); as of pub0 each file is the export byte for byte. The Weather & Solar card and its suite,
# test_lic0_transition.py, test_pex_transition.py, _pex.py, CHANGELOG.md and docs/dev/post-export-edit-layer.md are not frozen.
# Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, Home Assistant package,
# deployment, registry, Intelligence or ecco_core byte; ZERO Modbus reads / writes (64 / 52); no new service call (the card's
# callService sites and (domain, service) pairs are unchanged); no manifest stanza.
OVW1 = Entry(
    id="ovw1", pr="OVW1", commit="unmerged",
    added_files=_ovw1.ADDED_FILES,
    frozen_reverts=dict(_ovw1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after ovw1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _ovw1.DASHBOARD_REL: "8f0da9f9ed3597e3128325b04cd54ca11698512d7f52c6d9598ec1ff26ac5c2e",
        _ovw1.VERSION_REL: "04b7b66b85688f7a40ab0d893505de65e45a0d283a93eae80c3fcdab4aad9c7a",
        _ovw1.CARD_SRC_REL: "d8be18eea439db76badc0f3a25980b9582c6b971aa61fdc9548b6cd992bb35da",
        _ovw1.CARD_CONFIG_REL: "2e6d66839e7ac0a6714f2734a9287dffcc4835bc9c49983e1ab3496be40549a8",
        _ovw1.CARD_README_REL: "520c5f5f1ffa83d21af0a68e15eecfc5c4e062ed17e379276a79d8ade48a1adb",
        _ovw1.BUNDLE_REL: "2f5f6f9bbd8fa05347a7ca63a4dab94b6c533a69e01ad679dec4927c7952fa01",
        _ovw1.SUITE_FBP_REL: "969dd6fa2f20324f4d7022740a6d1c14b52af79247260a6bed084068553e526e",
        _ovw1.SUITE_SCU_REL: "ebc277766e17c57d599ba06a7a2193310261520f29bbb0648de2bc3c3d4e8340",
        _ovw1.SUITE_FRD_REL: "02f43e171584696e6749048d8e4add21fe0e80efb18a60ce8653b2adae54304b",
    },
    # _pex.fingerprint(OVW1): hashes its parent acfg1's fingerprint and every declaration above
    fingerprint="1a56962c110b98a28537a649998b40f9c2635176de756ac505eda0513a972f3a",
    note="ECCO Overview V2: the Overview view rebuilt as nine sections (compact status banner with the hero's state machine kept "
         "verbatim and the Dump to Grid lease states added, the Weather & Solar solar strip and compact daily layouts, Energy Flow "
         "beside a slim status column, the Energy Actions card in its presentation-only tabbed layout followed by the Known-Good "
         "Profile bar, decision support, the Power Flow chart beside an electrical detail list, one merged System Health card), "
         "dashboard 7.20.0 staged; the card's source and config enrolled (O3 amendment) and the FB-B3 / FB-C3 folder pins "
         "skip the two files it adds (pin unchanged): ZERO firmware, Home Assistant package, deployment, registry, Intelligence or "
         "ecco_core change, ZERO Modbus operation, no new service call, no manifest stanza",
)
# fe1 (FE-1: the batteries' time to reserve on the Energy Flow card; _fe1_scope.py): made on the export after ovw1. A new read-only
# Home Assistant package (home-assistant/packages/ecco_battery_runtime.yaml, template entities only) estimates how long the batteries can
# keep discharging before they reach the configured reserve (input_number.ecco_minimum_reserve_soc) from the existing battery power and
# SOC telemetry: a median-and-average discharge level plus a 3-hour spike allowance, the configured capacity until the energy per SOC
# percent has been measured, and explicit stale / insufficient-data / charging / holding / at-reserve states. The Energy Flow card's
# battery node shows it through its FE-0 hook (nodes.battery.time_to_reserve). CHAIN-PINNED edit: the deployment manifest, one package
# stanza (_fe1_scope.PINNED_REVERTERS). FROZEN edits (PEX): the dashboard (the v7.21.0 header note, the battery node's time_to_reserve
# line and the battery estimate card's line) and VERSION.yaml (dashboard 7.21.0, staged; the package path)
# (_fe1_scope.FROZEN_REVERTERS); as of pub0 each file is the export byte for byte. The card's source, README and bundle,
# test_ovw1_transition.py, test_pex_transition.py and CHANGELOG.md are not frozen.
# Measured, not declared: no delta, no op path, no substitution, no banned token; ZERO firmware, registry, Intelligence or ecco_core
# byte; ZERO Modbus reads / writes (64 / 52); no service call, script, automation or action in the package.
FE1 = Entry(
    id="fe1", pr="FE1", commit="unmerged",
    reverts=dict(_fe1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after fe1
        HA_MANIFEST: "15bb5c1ac247c519cf79d00e0cf1fc2c1133592333222bd2dd4754154f59b19c",
    },
    added_files=_fe1.ADDED_FILES,
    frozen_reverts=dict(_fe1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after fe1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _fe1.DASHBOARD_REL: "82469f9f06d7792d11bb7fc0d75bebb0bd1916573727e5a7f2c0baa3e62c8226",
        _fe1.VERSION_REL: "c4cf1288a3f37b9f06850009135337d2934c8f99cbe3fd8c34c7a2e24cfa3588",
    },
    # _pex.fingerprint(FE1): hashes its parent ovw1's fingerprint and every declaration above
    fingerprint="211221b095bcdb61b2e7a2cfdd38fb28c871319d46d9acaf6e4f315a690de57e",
    note="FE-1 battery time to reserve: a read-only Home Assistant estimate (template entities only) of the time until the batteries "
         "reach the configured reserve at recent usage, with stale / insufficient-data / charging / holding / at-reserve states, shown "
         "on the Energy Flow card's battery node (nodes.battery.time_to_reserve) and the battery estimate card; dashboard 7.21.0 "
         "staged, one package stanza in the manifest: ZERO firmware, registry, Intelligence or ecco_core change, ZERO Modbus "
         "operation, no service call, no new control surface",
)
# fps1 (scheduled Free Power reliability; the 11 Oct 2026 incident; _fps1_scope.py): made on the export after fe1. The 11:00 scheduled
# session never started: the firmware start gate refuses a press while any Modbus frame is queued or awaiting its reply, the routine
# 10 s telemetry poll keeps the bus busy about 20 % of the time, and the package's two presses (+2 s, +35 s) were locked to that cycle.
# fps1 changes only the Home Assistant scheduling layer: bounded, unevenly spaced retries of a transient start-gate refusal (a refusal
# has no side effect), never a retry once a start transaction began, positive confirmation, a start deadline and a duration clamp
# inside the authorised window, a readiness check and a missed-trigger watchdog, persistent notifications, richer status states.
# FROZEN edit (PEX): the scheduled Free Power package (_fps1_scope.FROZEN_REVERTERS); as of pub0 it is the export byte for byte.
# test_pex_transition.py and CHANGELOG.md are not frozen. No chain-pinned file.
# Measured, not declared: ZERO firmware, registry, dashboard, Intelligence or ecco_core byte; ZERO Modbus operation; the package's
# helper / script / automation counts unchanged; no register, ESPHome-action or Modbus service.
FPS1 = Entry(
    id="fps1", pr="FPS1", commit="unmerged",
    reverts={},
    checkpoints={},
    added_files=_fps1.ADDED_FILES,
    frozen_reverts=dict(_fps1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the file after fps1; as of pub0 it is its pub0 state (manifest result)
        _fps1.PACKAGE_REL: "b8734bd9e59333b47cafd12d36fef0e75b529a87562e3a81a21f5afcbcf7c949",
    },
    # _pex.fingerprint(FPS1): hashes its parent fe1's fingerprint and every declaration above
    fingerprint="1e8aa9e4fc0e5907ef7331003eb9cfb427dc0c6925bcb277c85b08e1c7798284",
    note="Scheduled Free Power reliability (11 Oct 2026 incident): bounded, unevenly spaced retries of a transient start-gate refusal, "
         "no retry once a start transaction began, positive confirmation, a start deadline and duration clamp inside the authorised "
         "window, a readiness check, a missed-trigger watchdog, persistent notifications and STARTING / FAILED / COMPLETED states: "
         "Home Assistant scheduling layer only, ZERO firmware, registry, dashboard, Intelligence or ecco_core change, ZERO Modbus "
         "operation, no new control surface",
)
# rsv1 (the first-run value of the battery reserve helper is 40 %, not 15 %; _rsv1_scope.py): a Home Assistant defaults change made on
# the export after fps1. input_number.ecco_minimum_reserve_soc stays the user's own, Home Assistant-editable reserve (0-80 %, no
# `initial`, so Home Assistant restores it across restarts and updates); the one-time defaults automation of the core package
# (gated on ecco_defaults_initialized) now starts a NEW installation at 40 % instead of 15 %, and says so in a comment. FROZEN edit
# (PEX): the core package (_rsv1_scope.FROZEN_REVERTERS); as of pub0 it is the export byte for byte. SAFETY.md, CHANGELOG.md and the reserve docs
# are not frozen. No older suite is edited.
# Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, dashboard, deployment,
# registry, Intelligence or ecco_core byte; ZERO Modbus reads / writes (64 / 52); nothing uses the helper as a limit.
RSV1 = Entry(
    id="rsv1", pr="RSV1", commit="unmerged",
    added_files=_rsv1.ADDED_FILES,
    frozen_reverts=dict(_rsv1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the file after rsv1; as of pub0 it is its pub0 manifest result
        _rsv1.PACKAGE_REL: "cea3d4b16e6844c2784540b743c16be057a9286ebba89a510551009cb6a8962e",
    },
    # _pex.fingerprint(RSV1): hashes its parent fps1's fingerprint and every declaration above
    fingerprint="85808fd4ea7af13a57737a12cdff92ab2cf568eab88a53463dec6e9228b3a590",
    note="first-run value of the battery reserve helper (input_number.ecco_minimum_reserve_soc) is 40 %, not 15 %: one line of the "
         "core package's one-time defaults automation, which never runs again once initialised, so an existing installation keeps "
         "its value; the helper stays user-editable and has no `initial`; Home Assistant defaults only: ZERO firmware, dashboard, "
         "deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation",
)
# dgs1 (scheduled Dump to Grid reliability; the review after the 11 Oct 2026 scheduled Free Power incident; _dgs1_scope.py): made on
# the export after rsv1 (which follows fps1). The Dump to Grid start gate is the same shape as Free Power's (one condition; a refusal has no side effect;
# its last test refuses while any Modbus frame is queued or awaiting its reply), and the scheduled Dump to Grid package used the same
# +2 s / +35 s timing fps1 proved locked to the 10 s telemetry poll; it also retried after a start transaction had begun, could leave
# the write enable on when the firmware dropped a press, and raised no alert. dgs1 mirrors fps1 in the Home Assistant scheduling
# layer only: bounded, unevenly spaced retries of a transient start-gate refusal, never a retry once a transaction began, all three
# staged values confirmed before each press, positive confirmation, a start deadline and a duration clamp inside the authorised
# window, a readiness check and a missed-trigger watchdog, persistent notifications, richer status states.
# FROZEN edits (PEX): the scheduled Dump to Grid package and its frozen package test (the service allowlist)
# (_dgs1_scope.FROZEN_REVERTERS); as of pub0 each is the export byte for byte. test_pex_transition.py and CHANGELOG.md are not frozen.
# No chain-pinned file. Measured, not declared: ZERO firmware, registry, dashboard, Intelligence or ecco_core byte; ZERO Modbus
# operation; the package's helper / script / automation counts unchanged; no register, ESPHome-action or Modbus service.
DGS1 = Entry(
    id="dgs1", pr="DGS1", commit="unmerged",
    reverts={},
    checkpoints={},
    added_files=_dgs1.ADDED_FILES,
    frozen_reverts=dict(_dgs1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after dgs1; as of pub0 each is its pub0 state (manifest result)
        _dgs1.PACKAGE_REL: "95c7ed6eeec8ed51b7b43fa0b34f5d3499c3074685af4d7734441be0e4447833",
        _dgs1.PKG_TEST_REL: "271f980ffd6ebf6c5492d01cb43564e03a33797154afd73fd455097b48938ec1",
    },
    # _pex.fingerprint(DGS1): hashes its parent rsv1's fingerprint and every declaration above
    fingerprint="65c52d137893cdde64c8d7a5cd850582093da5a39412a3e2e2d316e82b39bf36",
    note="Scheduled Dump to Grid reliability (review after the 11 Oct 2026 Free Power incident): bounded, unevenly spaced retries of "
         "a transient start-gate refusal, no retry once a start transaction began, all three staged values confirmed before each "
         "press, positive confirmation, a start deadline and duration clamp inside the authorised window, a readiness check, a "
         "missed-trigger watchdog, persistent notifications and STARTING / FAILED / COMPLETED states: Home Assistant scheduling "
         "layer only, ZERO firmware, registry, dashboard, Intelligence or ecco_core change, ZERO Modbus operation, no new control "
         "surface",
)
# fsw1 (the failed-start health warning; _fsw1_scope.py): a Home Assistant health, records and Overview-hero change made on the export
# after dgs1. A Free Power or Dump to Grid START that fails before it writes anything leaves the recovery state at NONE, so nothing on
# the Overview reported it. sensor.ecco_health_start_failures detects a genuine new failed start from four EXISTING firmware counters
# (start attempts and start successes, Free Power and Dump to Grid): a rise of unresolved attempts that is still there after the counters
# were quiet for 240 s (refusals are never counted; a nonzero count, a Home Assistant start, a reconnection and a counter reset only set the
# baseline) and reports WARNING with FREE_POWER_START_FAILED / DUMP_TO_GRID_START_FAILED for 1800 s, UNKNOWN (never HEALTHY) for an
# unreadable counter pair. Two registry checks and two reason codes record it; the Overview hero reads its reason_codes (structured, never
# the free-text status) and shows ATTENTION with its own subline and a START FAILED pill, every existing reason keeping its subline and
# priority. FROZEN edits (PEX): the health package, the check registry, the reason-code registry, docs/SYSTEM_HEALTH_ARCHITECTURE.md and the
# dashboard (_fsw1_scope.FROZEN_REVERTERS); as of pub0 each file is the export byte for byte. CHANGELOG.md
# is an ordinary edit.
# Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, frontend, deployment,
# Intelligence or ecco_core byte; ZERO Modbus reads / writes (64 / 52); no HA control surface (template keys only), automation, script
# or notification; no manifest stanza, no VERSION.yaml change.
FSW1 = Entry(
    id="fsw1", pr="FSW1", commit="unmerged",
    added_files=_fsw1.ADDED_FILES,
    frozen_reverts=dict(_fsw1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after fsw1; as of pub0 each is its pub0 state (manifest result)
        _fsw1.HEALTH_PKG_REL: "c1cdf33bdb874c3e5d7acb4cbb1344a3f10d4e1be7d989344690dae7b0fef430",
        _fsw1.CHECKS_REL: "fea61c01a8b8d3e10e7abef42efbafc0130129ca635a2805274aca3e98d81364",
        _fsw1.REASON_CODES_REL: "0da0cb11de790abf64df0fb95f11e18c993f094f7d4e97aaac22db37538f4091",
        _fsw1.ARCH_DOC_REL: "ecb161140f613a8c8e7af6b82d875afcac586fad8be3a1e483d525dba895cfa5",
        _fsw1.DASHBOARD_REL: "de1d291a4b610152b04371ddf049d691f56e1c763394a724934b833bf01ce6b5",
    },
    # _pex.fingerprint(FSW1): hashes its parent ovw1's fingerprint and every declaration above
    fingerprint="a380efdfa34b1acfc626ceaa47c8faf56347960d5603a9b98c47077ef7439db5",
    note="structured, time-limited failed-start health warning: sensor.ecco_health_start_failures detects a genuine new Free Power / "
         "Dump to Grid START failure from the existing start-attempt and start-success counters (unresolved attempts rising and "
         "settled; refusals, a nonzero count, a restart, a reconnection and a counter reset never count), WARNING for 1800 s with "
         "FREE_POWER_START_FAILED / DUMP_TO_GRID_START_FAILED, UNKNOWN for unreadable counters; two registry checks and two reason "
         "codes; the Overview hero shows ATTENTION and a START FAILED pill (existing reasons keep their priority): ZERO firmware, "
         "frontend, deployment, Intelligence or ecco_core change, ZERO Modbus operation, no new control surface, no manifest or "
         "VERSION.yaml change",
)
# acs0 (Advanced Configuration Stage 0; _acs0_scope.py): made on the export after fsw1. A Home Assistant package lets the owner change
# ONE TOU slot's target SOC through the EXISTING, verified manual TOU firmware path (Load -> Manual Configuration Write Enable ->
# Apply), after a review, a typed confirmation with a one-time code, a fresh configuration read and proof that every other staged
# value equals the live slot; success needs the firmware's VERIFIED OK plus an independent later read of every written register;
# fail-closed refusals; an uncertain outcome locks further edits until acknowledged. CHAIN-PINNED edit: the deployment manifest,
# one package stanza (_acs0_scope.PINNED_REVERTERS). THE TOKEN AMENDMENT (owner-approved Option A, 2026-10-12): the gate READS six
# reserved fallback / failback entity ids (_acs0_scope.RESERVED_IDS); acs0 declares exactly its three files as banned_files, and its
# FROZEN edits (PEX) amend three older suites' exact reserved-token allowlists so that exactly those six ids are exempt in exactly
# those files (_acs0_scope.FROZEN_REVERTERS: test_fallback_profile_schema.py, test_fallback_recovery_dashboard.py,
# test_fallback_save_scope.py); nothing is widened for any other file, id or operation. test_fallback_live_match.py (the B10 holder
# list, same exactness), _ha_script_sim.py, test_ecco_battery_runtime.py, test_pex_transition.py and CHANGELOG.md are not frozen.
# Measured, not declared: ZERO firmware byte; the firmware write surface is unchanged (no new register, no new path); no ESPHome
# action or Modbus service in the package.
ACS0 = Entry(
    id="acs0", pr="ACS0", commit="unmerged",
    reverts=dict(_acs0.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after acs0
        HA_MANIFEST: "6e4d2e9d8f4f1d20ac7e65ab9420ca4daa8c6267c403600d545beea5ed2cc870",
    },
    added_files=_acs0.ADDED_FILES,
    banned_files=_acs0.BANNED_FILES,
    frozen_reverts=dict(_acs0.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after acs0; as of pub0 each is its pub0 state (manifest result hash)
        _acs0.SUITE_PS_REL: "c15807408583008e1ce63d134c708c78797cb43dbd6774ba44f61dfbbc9cfbf2",
        _acs0.SUITE_RD_REL: "1a58c3917ab9b0a1d40e8775ade4b1cf9097c20ddce72022d58754325ab2a157",
        _acs0.SUITE_SS_REL: "aaf0de4ccd377f98631735144f76464b0d48b521829599a694eae8a8a78f2c99",
    },
    # _pex.fingerprint(ACS0): hashes its parent fsw1's fingerprint and every declaration above
    fingerprint="d1a56996a4f82cab796c6d01410630453517faca0131824c95f114f53d28253e",
    note="Advanced Configuration Stage 0: a guarded owner edit of one TOU slot's target SOC through the existing verified manual "
         "TOU firmware path (review, typed confirmation, fresh read, staged-equals-live proof, one Apply, firmware readback plus "
         "two later reads, fail-closed refusals, manual-review lock); one package stanza in the manifest; the owner-approved token "
         "amendment: exactly six reserved ids READ in exactly three declared files, five exact allowlist checks amended (three "
         "frozen suites by PEX): ZERO firmware change, unchanged write surface",
)
# ovw2 (ECCO Overview V2.1: the polish and accuracy pass over the V2 dashboard, dashboard 7.21.1; _ovw2_scope.py): re-chained on public main 451f0c24
# after acs0 (first made on f0ddeb4 after ovw1). DISPLAY ONLY. ECCO Today (Overview, Intelligence) and Smart Charge
# Strategy (Intelligence, Tariffs, Control, Recommended) count only the solar that can arrive BEFORE their target time, name the day of
# the target and show an unavailable state instead of NaN or an unsupported number (between 00:00 and the 00:30 target the SOC at the
# target had been overstated by about 25 points: the forecast is for the rest of the CURRENT day); the Overview's Battery estimate
# becomes Battery outlook (the learned load-only outlook and its accuracy), with new Today so far and Coming up cards from existing
# sensors, scheduled-session counters, and ECCO Today without the tariff figures the Tariff now card shows; the three Power Flow charts
# lose the dead "SOC Model" series (it read an undefined variable) and gain a chart data-status strip; the 7-day outlook score reads the
# entity ids that exist; the static "Suggested 15%" / "15% starting point" texts show the live ECCO reserve setting. FROZEN edits (PEX):
# the dashboard (the v7.21.1 header note and the card edits) and VERSION.yaml (dashboard 7.21.1, staged), both already frozen
# (_ovw2_scope.FROZEN_REVERTERS); as of acs0 each is the 451f0c24 blob byte for byte. Nothing is newly enrolled. Measured, not declared:
# no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, Home Assistant package, deployment, registry,
# Intelligence or ecco_core byte; ZERO Modbus reads / writes; no new service call, no new tap handler other than `action: none`; no
# manifest stanza; FE1's time_to_reserve configuration and the animated Energy Flow card, the status banner, the Energy Actions section and four views are byte-identical.
OVW2 = Entry(
    id="ovw2", pr="OVW2", commit="unmerged",
    added_files=_ovw2.ADDED_FILES,
    frozen_reverts=dict(_ovw2.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after ovw2; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _ovw2.DASHBOARD_REL: "7191ab0043e78f2c4a74f4e6f0aec3a382ea47de1166f2530b891b3f50157106",
        _ovw2.VERSION_REL: "3fae70d3e7cce2854d4b76be97ede7d9e8531f0a5e10a3b858d205254924894e",
    },
    # _pex.fingerprint(OVW2): hashes its parent acs0's fingerprint and every declaration above
    fingerprint="034edf1b9a62f36f034f9563988f9e6856c1850e5eb1c022aef630f270c8ac14",
    note="ECCO Overview V2.1: SOC projections (ECCO Today, Smart Charge Strategy) credit only solar that can arrive before the target "
         "and show an unavailable state instead of NaN, the Battery estimate becomes Battery outlook, new Today so far / Coming up "
         "cards and scheduled-session counters from existing sensors, the dead SOC Model chart series removed and a chart data-status "
         "strip added, the 7-day outlook score reads the entity ids that exist, reserve wording separates the ECCO setting from the "
         "modelled need, dashboard 7.21.1 staged: ZERO firmware, Home Assistant package, deployment, registry, Intelligence or "
         "ecco_core change, ZERO Modbus operation, no new service call, no manifest stanza",
)
# fcp1 (full-capability Dump-to-Grid foundation; _fcp1_scope.py): made on the export after fsw1. Owner decision 2026-10-13: ONE eventual
# firmware flash supporting the installed inverter's full validated capability, with power testing through Home Assistant settings,
# never by reflashing. The inverter capability becomes a PROFILE value (ecco_dump_capability_w; no global maximum - the reference
# profile's 8000 W is that profile's), and the Dump power ceiling and the maximum net grid export become separate run-time settings
# PERSISTED on the dongle (restore_value globals behind two validated number entities and one arm switch), validated at boot and
# enforced without Home Assistant: START refuses invalid / unconfigured limits or a target above the export limit; each lease latches
# its ceiling (a raise never reaches it, a reduction lowers it at once through the controller's own verified write); an in-lease net
# export guard ends the lease. Factory state: ceiling 3000 W, export NOT CONFIGURED (every START refused). The firmware is
# chain-pinned: pre_fcp1_firmware reproduces the dtgp1 firmware byte for byte (every entry between them edits no firmware).
# Measured, not declared: ZERO Modbus reads / writes (64 / 52) and no write-surface change (register 245 untouched); zero commit / load
# / status / NVS durable sites, zero durable tags, no header or other firmware file; no op path.
FCP1 = Entry(
    id="fcp1", pr="FCP1", commit="unmerged",
    reverts={FIRMWARE: _fcp1.pre_fcp1_firmware},
    checkpoints={FIRMWARE: "3101b8a921c8ac72cf42c8f95ae5b260e65d698f17c087bb5df3cb4510e11003"},
    deltas={"globals": 9, "intervals": 1, "sensors": 2, "text_sensors": 2, "switches": 1, "numbers": 2, "substitutions": 7},
    subst_added=dict(_fcp1.SUBSTITUTIONS),
    added_files=_fcp1.ADDED_FILES,
    frozen_reverts=dict(_fcp1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen suite after fcp1; as of pub0 each is its pub0 state
        _fcp1.SUPERVISION_TEST_REL: "fbbdd59bf047635fb23486ec46aaf5a9a7a9327bdab6f97e1534b3748604521f",
        _fcp1.SHADOW_EVALUATOR_TEST_REL: "c7da8a993126df7859952bf8c94f43fe50cbef228be0399ffbfd41a84dee4b68",
    },
    # _pex.fingerprint(FCP1): hashes its parent fsw1's fingerprint and every declaration above
    fingerprint="d2d3ba914523bdec6f796be116be8b089bbd6cfac119c4a5929da53af700d99c",
    note="full-capability Dump-to-Grid foundation: inverter capability profile (ecco_dump_capability_w, no global maximum), the "
         "Dump power ceiling and the maximum net grid export as separate settings persisted and enforced on the dongle (validated "
         "at boot, arm-gated raises only when idle, reductions always, a per-lease latched ceiling, a net export guard); factory "
         "ceiling 3000 W and export not configured (START refused); ZERO new Modbus operation or write domain, no durable record "
         "change",
)
# fcp2 (full-capability Dump-to-Grid phase 2, safety hardening; _fcp2_scope.py): made on the fcp1 candidate, appended after fcp1.
# SG-40 (no controller write once a lease is ending) and R-1 (a windowed, efficiency-aware runaway guard). Chain-pinned:
# pre_fcp2_firmware reproduces the fcp1 firmware byte for byte. RAM-only globals except ONE persisted (the final rework's
# dump_owed_stop_soc_rec, a new NVS key); no new write domain or durable record change.
FCP2 = Entry(
    id="fcp2", pr="FCP2", commit="unmerged",
    reverts={FIRMWARE: _fcp2.pre_fcp2_firmware},
    checkpoints={FIRMWARE: "9cb4bd6c4f4d2dc9a95af8a7a4af2fa770c582d62a7545649dff0895ffef9b8d"},
    deltas={"globals": 69, "substitutions": 17, "commit_record": 1, "modbus_reads": 1, "modbus_writes": 6, "intervals": 1,
            "scripts": 3, "binary_sensors": 1,
            "text_sensors": 3, "switches": 1, "buttons": 1},
    subst_added=dict(_fcp2.SUBSTITUTIONS),
    op_paths_changed=frozenset({"restore_dump_to_grid_snapshot",   # the ownership pre-read (one read of 244-261, no new write)
                                "ecco_lock_escalation"}),          # a STUCK lock's durable End request (reaches the existing restore)
    added_files=_fcp2.ADDED_FILES,
    frozen_reverts=dict(_fcp2.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen suite after fcp2 (the final rework's persisted Stop SOC record)
        _fcp2.SUPERVISION_TEST_REL: "3285b80f41c10b22c121e96f343ab41560d951648ba1a18ca0d6b1839c6b8c7b",
        _fcp2.SHADOW_EVALUATOR_TEST_REL: "a9023ffd14e90c5147b4796d8776f45b5c3cc3c6098273484eb683d503a2cd0d",
    },
    # _pex.fingerprint(FCP2): hashes its parent fcp1's fingerprint and every declaration above
    fingerprint="40060f7b76de9e688bd5fb1208d28aba2370d55c55a35584f50a375634161398",
    note="full-capability Dump-to-Grid phase 2 (safety hardening): no controller write once a lease is ending (SG-40: re-checked "
         "with the write mutex held and in the step that issues the write); a windowed, efficiency-aware runaway guard (R-1: "
         "k-of-8 history against the ordinary threshold, the backstop and a gross level, latched; the consecutive counters "
         "unchanged; the backstop margin grows by the profile's DC allowance above 3000 W only); the independent-audit rework "
         "and the FINAL rework (a battery-vs-grid cross-check, immediate limit persistence, a persisted Stop SOC for post-END "
         "supervision, the alternating-export rule, uncontained settings named); no new write domain, one persisted global, "
         "no durable record change",
)
# fcc1 (full-capability controls; _fcc1_scope.py): made on public main ef8c3177 after fcp2. The Home Assistant side of the merged
# fcp1 / fcp2 firmware: a package of template entities that DESCRIBE the dongle's Dump to Grid limits (VALID / NOT CONFIGURED /
# INVALID / AWAITING CONFIRMATION), the ceiling against the owner's supervised proven level (a helper record, first run 3000 W), the
# not-configured export and an attention flag, with one notification-only automation; and a separate administrator dashboard showing
# the limits, the firmware's own write-capable number boxes and arm (protected by the firmware; require_admin is not access control),
# and the restore / containment / lockout / readiness states. CHAIN-PINNED
# edit: the deployment manifest, one package stanza (_fcc1_scope.PINNED_REVERTERS). No frozen file. Measured, not declared: ZERO
# firmware byte; the package writes nothing to the dongle, the inverter or any helper (no number / switch / button / script /
# esphome action), no Modbus service; the dashboard defines no service call of its own.
FCC1 = Entry(
    id="fcc1", pr="FCC1", commit="unmerged",
    reverts=dict(_fcc1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after fcc1
        HA_MANIFEST: "2559c5c9ac2195c5a10e92f639db59d5e2e5602a5c25b1dceac0a8a9d7705c65",
    },
    added_files=_fcc1.ADDED_FILES,
    # _pex.fingerprint(FCC1): hashes its parent fcp2's fingerprint and every declaration above
    fingerprint="612133ed148ec71b8fc63db1aa346cc2b7340e67c4d535932cc35f365050178d",
    note="full-capability controls: a Home Assistant package of template entities describing the fcp1 / fcp2 Dump to Grid limits "
         "(state, ceiling against the owner's supervised proven level, export not configured, attention) with one "
         "notification-only automation, and a separate administrator dashboard of the limits, the firmware's own write-capable "
         "controls (protected by the firmware) and the restore / containment / lockout / readiness states; one package stanza in "
         "the manifest: ZERO firmware change, no automatic write to the dongle or the inverter",
)
# smr1 (restore the owner's manual request values after a scheduled start; _smr1_scope.py): made on public main a298e563 after
# fcc1 (FCC1 A10 readiness, finding F3). A scheduled Dump to Grid / Free Power start stages the schedule's values into the
# dongle's single set of request numbers that the owner's manual controls share, and nothing put the owner's values back. A
# Home Assistant package saves each value a running scheduled start replaces and, once nothing owns control (no lease,
# transaction, snapshot, recovery, write enable, manual write or scheduled start), restores it in one verified attempt - only a
# valid saved value, only where the number still holds the schedule's value (the owner's own later change wins); stale (> 24 h)
# or invalid records and failures are notified, never retried. CHAIN-PINNED edit: the deployment manifest, one package stanza
# (_smr1_scope.PINNED_REVERTERS). No frozen file; the schedule packages are unchanged. Measured, not declared: ZERO firmware byte;
# no Modbus service, no switch / button / script / esphome action; the only dongle writes are the five request numbers (staging
# values the firmware reads at START).
SMR1 = Entry(
    id="smr1", pr="SMR1", commit="unmerged",
    reverts=dict(_smr1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after smr1
        HA_MANIFEST: "53e29810221c46a2a34c6de7a32fdc8cfa165ff9d8c50135ce596a98c6a85a62",
    },
    added_files=_smr1.ADDED_FILES,
    # _pex.fingerprint(SMR1): hashes its parent fcc1's fingerprint and every declaration above
    fingerprint="79bdd41293c210c1394f2c58fc7ae49df210973b9a6da812f8055ab22bbd5478",
    note="restore the owner's manual Dump to Grid / Free Power request values after a scheduled start: a Home Assistant package "
         "that saves each value a running scheduled start replaces and restores it once, verified, when nothing owns control "
         "(valid saved values only, never over the owner's own later change; stale or invalid records and failures notified, "
         "never retried); one package stanza in the manifest: ZERO firmware change, the schedule packages unchanged, no write to "
         "the inverter",
)
# hd1 (derived house load; _hd1_scope.py): made on the export after smr1. The inverter's native load (register 178) reads 0 W in
# some states, notably during export, although the house still draws power; the Energy Flow card and the firmware's Dump
# feed-forward already resolve it, Home Assistant did not. sensor.ecco_house_power becomes DERIVED by the same rule (native when
# credible; inverter AC output + grid CT, import positive, clamped at 0, when the native load is unavailable or reads exactly 0 W
# while inverter + grid exceeds 150 W), never a guessed zero (an unconfirmable 0 W or non-fresh telemetry = unavailable), through
# a new model entity sensor.ecco_house_power_model in the same package; its consumers follow. FROZEN edits (PEX): the canonical
# package, the core package (House Load Snapshot, Model Inputs Ready), the dashboard (16 house-load reads), the Battery Outlook
# learning task (0 W samples excluded, no history rewrite) and the designed health-check record (_hd1_scope.FROZEN_REVERTERS); as
# of pub0 each is the export byte for byte. Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path;
# ZERO firmware byte, inverter write or write surface; no manifest stanza (the canonical package is already deployed); the FE-1
# package and the Energy Flow card are unchanged.
HD1 = Entry(
    id="hd1", pr="HD1", commit="unmerged",
    added_files=_hd1.ADDED_FILES,
    frozen_reverts=dict(_hd1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after hd1; as of pub0 each is its pub0 state (manifest result hash)
        _hd1.CANONICAL_REL: "3c092ec2be73bdd205c1d9726ab317e8655e2749f5030e4c633bbcf9632a55da",
        _hd1.CORE_REL: "c24c553f54f3f5f12297985d0ea45e9fbd413d503137ebac997901aa705724ff",
        _hd1.DASHBOARD_REL: "8a642e171bbbd9747fa617c92421ef33be1d6b8545783363d3acf586979600b0",
        _hd1.OUTLOOK_REL: "e3bea25c762f33eda8d3be86b0aca50c33f610cd3de9918100b1a270f46abdf2",
        _hd1.HEALTH_REL: "4b8e5adb68a37f3c11677c1c6840f9328ee561bdbd290326962cf8c10cd10fbb",
    },
    # _pex.fingerprint(HD1): hashes its parent smr1's fingerprint and every declaration above
    fingerprint="0986be0342fad759b6b500b2759233491ca3c52901120f00dfda17709029838e",
    note="derived house load: sensor.ecco_house_power is the native load when credible, inverter + grid CT when the native load "
         "is unavailable or falsely 0 W during export (the Energy Flow card's and the firmware's rule), unavailable - never 0 W - "
         "when it cannot be confirmed or telemetry is not fresh; a model entity in the canonical package; the snapshot, the "
         "learning gate, 16 dashboard house-load reads and the Battery Outlook learning follow: ZERO firmware, inverter write, "
         "write surface or manifest change",
)
# acs1 (Advanced Configuration Stage 1: the guarded TOU settings editor replaces the Stage 0 target-SOC editor; _acs1_scope.py): made on
# public main e7a265b8 after hd1. The acs0 package (home-assistant/packages/ecco_tou_target_soc_edit.yaml) is replaced, at the SAME path, by
# its Stage 1 successor: the same guarded flow (review, typed confirmation with a one-time code, fresh read, staged-equals-live proof, one
# Apply in a quiet gap of the Modbus poll cycle, VERIFIED OK plus two later reads, UNCERTAIN lock) for ONE setting of ONE slot: target SOC,
# power, start time or charge source (None / Grid), through the EXISTING verified manual TOU firmware path. OWNER RE-APPROVED 2026-10-21 (D1):
# the 2026-10-12 token amendment (Option A), first approved for a SOC-only editor, is re-approved for this wider editor; acs1 reads exactly
# the same six reserved ids in the same three declared files, byte for byte, and the declared package now does more. Also approved that day:
# this chain entry (D2), replacing ACS0 with the single Stage 1 editor (D3), and the policy values P1-P4 (power 500-8000 W in steps of 100;
# charge source None / Grid only, no generator connected; the start-time and inverter-clock rules; the clock-change-night guard, SOC edits
# included); N1 accepted, N2 approved. The DCO sign-off (D4) is the owner's. Declared: only the files it adds (not hashed) and its fingerprint.
# NO reverter and NO checkpoint, deliberately: the package is an `added_files` entry of acs0, neither chain-pinned nor frozen (the chain
# refuses a reverter for an unpinned artifact and _pex.report a frozen edit to a non-frozen file; PRs #31 and #32 edited it the same way);
# its exact record is the invertible transform (home-assistant/prototypes/acs-stage1/acs_stage1_transform.py: unrender_stage1(installed)
# is the Stage 0 text, sha256 pinned) proven by home-assistant/tests/test_ecco_tou_slot_settings_edit.py. No frozen file, no reserved-token
# allowlist and no older suite is edited; banned_files is empty (the holders stay acs0's three). Measured, not declared: ZERO firmware,
# registry YAML, deployment (the manifest stanza is unchanged: same source, same destination), dashboard, Intelligence or ecco_core byte; the
# firmware write surface is unchanged (no new register, no new path); no ESPHome action or Modbus service in the package.
ACS1 = Entry(
    id="acs1", pr="ACS1", commit="unmerged",
    added_files=_acs1.ADDED_FILES,
    # _pex.fingerprint(ACS1): hashes its parent hd1's fingerprint and every declaration above
    fingerprint="e0bb9298dbcdb84041abd25633d3305d2338cba92a88fcefe826e6ad587bc318",
    note="OWNER RE-APPROVED 2026-10-21: the 2026-10-12 token amendment (Option A), first approved for a SOC-only editor, is re-approved for the "
         "wider Stage 1 editor (D1; this chain entry D2; ACS0 replaced by the single Stage 1 editor D3; policy P1-P4 approved); acs1 widens what "
         "the declared package does (power, start time, charge source) while reading exactly the same six ids in the same three files. "
         "Advanced Configuration Stage 1: the guarded TOU editor replaces the Stage 0 target-SOC editor at the same package path (one "
         "setting of one slot per request: target SOC, power 500-8000 W in steps of 100, start time on the 5-minute grid, charge source "
         "None or Grid; the same review, typed confirmation, fresh read, staged-equals-live proof, one quiet-gap Apply, firmware readback "
         "plus two later reads and manual-review lock), through the existing verified manual TOU firmware path; the package edit is "
         "recorded by an invertible transform, not by a reverter (the package is neither chain-pinned nor frozen): ZERO firmware, "
         "registry, deployment, frozen-file or reserved-token-allowlist change, unchanged write surface",
)
# acu1 (ECCO TOU Settings card, frontend/ecco-tou-settings-card: the six live TOU slots and a guarded editor on the dashboard;
# _acu1_scope.py): made on public main
# a7235433 after acs1. OWNER-APPROVED 2026-10-25 (assignment A2 of the new Window A, decisions D1-D9 as recommended, D5 and D6 refined):
# a SEPARATE card (the read-only Advanced / Experimental Configuration card of section 13 is byte-identical), which calls ONLY the
# installed ACS1 editor scripts - script.ecco_cfg_review_tou_slot_setting, script.ecco_cfg_apply_tou_slot_setting and
# script.ecco_cfg_acknowledge_edit_review - each through script.turn_on, and reads the editor's helpers back. It holds no safety logic
# of its own (every gate stays in the scripts; the Review's refusal text is shown verbatim), reports success only on the editor's
# APPLIED AND VERIFIED, binds Apply to the slot, setting and value reviewed in that card (the one-time code is read from the live plan
# record), enforces a fixed 300 s spacing after every Apply that passed the editor's first gate, whatever its outcome (a REFUSED Apply adds
# none; provisional, not a firmware rule, not configurable), offers Undo only when the result text, the owner-edit record and a current live read agree, keeps
# start times display-only (the site's layout wraps midnight, L1) and explains the shadow latch only on the Review's own refusal (D3 as
# approved, reading the two FB-C3 display decoders, is pinned out of frontend/ by the FB-C3 suite and was not implemented). FROZEN edits (PEX): the dashboard (the v7.22.0 header note; section 7 of the Inverter / Advanced view keeps its heading and
# badge while its two read-only markdown cards become the card) and VERSION.yaml (dashboard 7.22.0, staged). CHAIN-PINNED edit: the
# deployment manifest, one frontend_assets stanza (copy and resource registration stay manual). Added: the card folder, its CI wrapper
# suite tools/tests/test_tou_settings_card.py and the scope module. Measured, not declared: ZERO firmware, Home Assistant package,
# registry, Intelligence or ecco_core byte; ZERO Modbus operation; no reserved-token holder (the card spells none); the write surface
# is unchanged.
ACU1 = Entry(
    id="acu1", pr="ACU1", commit="unmerged",
    reverts=dict(_acu1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after acu1
        HA_MANIFEST: "ca537531897fa73c3f61a7a5a151397643b1bb80764c8e8f689e0d3120a100cf",
    },
    added_files=_acu1.ADDED_FILES,
    frozen_reverts=dict(_acu1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after acu1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _acu1.DASHBOARD_REL: "01e6c2d42f022de0661b1394b4c96ae7ad7265a2954c98a2e2f0b6283171cd10",
        _acu1.VERSION_REL: "2c05d16b0fc8a63ccb119c4a1b382f2bcd155bc354984ac80062dcef43b560e6",
    },
    # _pex.fingerprint(ACU1): hashes its parent acs1's fingerprint and every declaration above
    fingerprint="352c542819485963e3b30be6dbefca189c04b8b6fdc9491fa6edc901548405b7",
    note="OWNER-APPROVED 2026-10-25 (A2; D1-D9, D5 and D6 refined): the ECCO TOU Settings card on section 7 of the Inverter / Advanced view "
         "(the six live TOU slots and a guarded editor for the target SOC, the power and the charge source of one slot) which calls only the "
         "three installed ACS1 editor scripts through script.turn_on and reads the editor's helpers back; no safety logic of its own, success "
         "only on the editor's APPLIED AND VERIFIED, Apply bound to the slot, setting and value reviewed in the card, a fixed provisional 300 s "
         "spacing after every Apply that passed the editor's first gate, Undo only with agreeing records and a current live read, start times display-only (L1), the shadow latch explained only on the Review's refusal (D3 "
         "not implementable: the FB-C3 suite pins the decoders out of frontend/); "
         "dashboard 7.22.0 staged (the section 7 heading kept, its two read-only markdown cards replaced), one manual frontend_assets stanza in "
         "the manifest; the read-only catalogue card of section 13 is unchanged: ZERO firmware, Home Assistant package, registry, Intelligence "
         "or ecco_core change, ZERO Modbus operation, no reserved-token holder, unchanged write surface",
)
# acs1c (Advanced Configuration Stage 1, cyclic TOU correction; _acs1c_scope.py): made on public main a7235433 after acs1, rebased onto
# 07b37c14 after acu1 on 2026-10-26. The acs1 editor
# refused every start-time Review of the owner's live layout (starts 00:30, 05:30, 12:00, 16:35, 22:00, 00:25: slot 5 runs past midnight,
# slot 6 lasts five minutes) as "not strictly ascending": a software limitation, not an invalid schedule (the inverter's six slots are a ring
# and the fallback capture's ring_valid already says so). acs1c replaces the ordering rule in the four copies of the gate by a cyclic one (one
# 24-hour cycle in slot order on the 5-minute grid, every slot at least 5 minutes, exactly one wrap; the new start strictly between its
# neighbours counted round the clock; the proposed layout itself one cycle; the active-slot-now guard in the same unwrapped minutes) and
# changes nothing else: every other guard, the staged-equals-live proof, the one quiet-window press, the readback, F1 / F2 and the lock are
# byte for byte acs1's; the written value is still the typed HH:MM on the grid. The exact record is a SECOND invertible transform layered on
# the Stage 1 text (home-assistant/prototypes/acs-stage1/acs1c_transform.py, 21 pairs; unrender_cyclic(installed) is the Stage 1 text of
# 2026-10-25, sha256 pinned, the rollback file of this correction), proven both ways by the Stage 1 suite; the acs1 transform, its pins and
# its declaration are unchanged. NO reverter and NO checkpoint (acs1's reasons); no frozen file, no reserved-token allowlist and no reserved
# id is edited (the gate lines that carry the six ids are inherited untouched); banned_files is empty. Measured, not declared: ZERO firmware,
# registry YAML, deployment, dashboard, Intelligence or ecco_core byte; the firmware write surface is unchanged. OWNER STATUS: offline
# implementation at the owner's direction of 2026-10-25 (Window C); independently reviewed offline (2026-10-25/26); not installed, not live-proven; policy P3 ("strictly ascending") is superseded only on the owner's approval after review.
ACS1C = Entry(
    id="acs1c", pr="ACS1C", commit="unmerged",
    added_files=_acs1c.ADDED_FILES,
    # _pex.fingerprint(ACS1C): hashes its parent acu1's fingerprint (acs1c was re-sealed on acu1, main 07b37c14, on 2026-10-26) and every declaration above
    fingerprint="9b4e5b349ef18de9c9ddf36bd61e98d85ac8da5443ce3240377cd370797aaffc",
    note="Advanced Configuration Stage 1, cyclic TOU correction (offline, at the owner's direction of 2026-10-25; independently reviewed "
         "offline on 2026-10-25/26; not installed, not live-proven): the start-time ordering rule of the guarded TOU editor becomes one 24-hour cycle in slot order (5-minute grid, every "
         "slot at least 5 minutes, exactly one wrap past midnight; the new start strictly between its neighbours round the clock, slot 6 before "
         "slot 1; the proposed layout itself one cycle; the active-slot-now guard in unwrapped minutes), so the owner's live layout can be edited; "
         "every other guard, proof, press, readback and lock unchanged; the written value is still HH:MM on the grid; recorded by a second "
         "invertible transform on the Stage 1 text (21 pairs), the acs1 record unchanged: ZERO firmware, registry, deployment, frozen-file or "
         "reserved-token-allowlist change, unchanged write surface",
)
# acs1x (Advanced Configuration Stage 1, midnight-crossing hold; _acs1x_scope.py): made on public main e97ba36c (the acs1c merge, PR #45).
# acs1c made every slot of the owner's layout start-time editable through the scripts, so a single edit could also move the midnight
# crossing (the one slot pair whose next start is earlier in raw HH:MM minutes; slot 5 -> 6 in the owner's layout) to another slot: a
# position the inverter's scheduler has not been observed with. The owner restricted that until a separately authorised supervised test,
# and on 2026-10-27 directed that the scripts enforce it, fail closed. acs1x adds to the four copies of the gate one check (`xw`: one raw
# decrease in the live and in the proposed layout, at the same index; anything unreadable refuses) and its refusal, right after acs1c's
# proposed-layout refusal, and rewrites four refusal texts, shorter and never truncated, so that every value written to the 255-character
# result helper fits (acs1c's cycle and neighbour refusals and acs1's power and fallback live match refusals did not fit the last check's
# frame); nothing else changes. The exact record is a THIRD invertible transform layered on the acs1c
# text (home-assistant/prototypes/acs-stage1/acs1x_transform.py, 12 pairs; unrender_crossing(installed) is the acs1c text of e97ba36c,
# sha256 pinned: provenance, not an installed rollback while the restriction stands), proven both ways by the Stage 1 suite; the acs1 and acs1c transforms,
# pins and declarations are unchanged. NO reverter and NO checkpoint (acs1's reasons); no frozen file, no reserved-token allowlist and no
# reserved id is edited; banned_files is empty. Measured, not declared: ZERO firmware, registry YAML, deployment, dashboard, frontend,
# Intelligence or ecco_core byte; the firmware write surface is unchanged. OWNER STATUS: offline implementation at the owner's direction
# of 2026-10-27, corrected for an independent review's findings; the correction awaits its own re-check; not installed; no relocated-crossing test is authorised.
ACS1X = Entry(
    id="acs1x", pr="ACS1X", commit="unmerged",
    added_files=_acs1x.ADDED_FILES,
    # _pex.fingerprint(ACS1X): hashes its parent acs1c's fingerprint (public main e97ba36c) and every declaration above
    fingerprint="775ddcd098a21f4971c594abf383af696fe40785654197b5916bd62c1ce2014f",
    note="Advanced Configuration Stage 1, midnight-crossing hold (offline, at the owner's direction of 2026-10-27, corrected for an "
         "independent review's findings, the correction awaiting its re-check; not installed): the guarded TOU editor's scripts refuse any "
         "start-time edit that would move the midnight crossing (the one slot pair whose next start is earlier in raw HH:MM minutes) to another "
         "slot boundary, in all four copies of the gate, fail closed on anything unreadable, until a separately authorised supervised "
         "relocated-crossing proof; four refusal texts rewritten, shorter and never truncated, so every value written to the result helper "
         "fits; target SOC, power and charge-source edits and every other guard, proof, press, readback and lock unchanged; recorded by a "
         "third invertible transform on the acs1c text (12 pairs), the acs1 and acs1c records unchanged: ZERO firmware, registry, deployment, frontend, frozen-file or "
         "reserved-token-allowlist change, unchanged write surface",
)
# ovw3 (the ECCO 3D Energy Flow card on the Overview; _ovw3_scope.py): made on public main 24506e36 (the 3D card V2 merge, PR #46) after
# acs1x. Section S3 of the Overview shows the read-only 3D card (frontend/ecco-flow-3d-card, V2; its sources and bundle unchanged) in place
# of the 2D Energy Flow card, configured as the ECCO 3D Preview dashboard serves it, in the dashboard's generic entity naming: the 2D card's
# nodes, today, format and grid layout settings kept (not its card_mod style), its grid voltage, connection and frequency moved to
# nodes.grid, and the 3D card's ECCO status block, scene pack and freshness settings added. FROZEN edits (PEX): the dashboard (the v7.23.0 header note and the S3 card) and
# VERSION.yaml (dashboard 7.23.0, staged), both already frozen (_ovw3_scope.FROZEN_REVERTERS); as of acs1x each is the 24506e36 blob byte
# for byte. Nothing is newly enrolled. Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware,
# Home Assistant package, deployment manifest, registry, Intelligence or ecco_core byte; ZERO Modbus operation; no new service call (the
# card only opens more-info); no manifest stanza (the card's Lovelace resource and bundle file are the ones the preview already loads);
# every other section and view is byte-identical. The FE-1 suite's dashboard wiring pin reads the dashboard as of acs1x (a commented PEX
# read) and keeps a live check on the Overview's flow card; the Stage 1 suite pins acs1x as followed by ovw3 (it pinned acs1x as the last).
OVW3 = Entry(
    id="ovw3", pr="OVW3", commit="unmerged",
    added_files=_ovw3.ADDED_FILES,
    frozen_reverts=dict(_ovw3.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after ovw3; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _ovw3.DASHBOARD_REL: "3786335fbbf7bfa4906d11b9b128101e87cd0b781cdc72076e4fbe890f840546",
        _ovw3.VERSION_REL: "0dddce0c82eee252f28b3a02a13782c69e9fc6a03b5874e8f9ddfc286db7cfb0",
    },
    # _pex.fingerprint(OVW3): hashes its parent acs1x's fingerprint and every declaration above
    fingerprint="42a7ad40caa587d7d2b8c5da732bd177d90a7259a865dc347cfcc94394b91a89",
    note="the read-only ECCO 3D Energy Flow card (V2, sources and bundle unchanged) on the Overview: section S3 shows it in place of the 2D "
         "Energy Flow card, configured as the ECCO 3D Preview serves it in generic entity naming (the 2D card's nodes, today, format and "
         "grid layout kept, grid voltage / connection / frequency read from nodes.grid, the ECCO status block, scene pack and freshness settings "
         "added); it loads through the Lovelace resource the preview already registered; dashboard 7.23.0 staged: ZERO firmware, Home "
         "Assistant package, deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation, no service call, no manifest stanza",
)
# isp1 (ECCO Intelligence SHADOW v0.1 in the release files; _isp1_scope.py): made on the export after ovw3, the newest entry when it was
# built (its fingerprint is sealed after ovw3's and is sealed again if another entry merges first). Three new Home Assistant packages:
# the presentation package (the pause helper input_boolean.ecco_intel_paused, the dead-man watchdog
# binary_sensor.ecco_intel_watchdog_fresh and three notification-only alerts that call persistent_notification.create with fixed
# ecco_intel_ ids), the raise-only advisory reserve helper (one input_number, no `initial`) and the standalone dashboard's
# registration (one YAML-mode lovelace dashboards entry, administrators only). CHAIN-PINNED edit: the deployment manifest, three package
# stanzas, a new top-level intelligence_dashboard mapping and one manual frontend_assets stanza for the card
# (_isp1_scope.PINNED_REVERTERS). FROZEN edits (PEX): VERSION.yaml (current.home_assistant.intelligence_package and a new
# current.intelligence block, version 0.1.0, SHADOW, applies_nothing, tested_in_home_assistant false; project_version and the dashboard
# version unchanged) and the V1 prototype suite's isolation pin (intelligence/tests/test_intelligence_dashboard_prototype.py: "no
# `intelligence` in the manifest" narrowed to no prototype file and no Intelligence path other than exactly isp1's eleven)
# (_isp1_scope.FROZEN_REVERTERS); as of pub0 each is the export byte for byte. Nothing is newly enrolled.
# Measured, not declared: no delta, no op path, no substitution, no banned token; ZERO firmware, registry data, Intelligence engine,
# runtime or ecco_core byte; ZERO Modbus operation; the production dashboard untouched; no service call other than
# persistent_notification.create, no script, no write of any entity.
ISP1 = Entry(
    id="isp1", pr="ISP1", commit="unmerged",
    reverts=dict(_isp1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after isp1
        HA_MANIFEST: "65136f935c12eabaf5c943a7a596bd3bb54ca17dae86be7344e818478d934492",
    },
    added_files=_isp1.ADDED_FILES,
    frozen_reverts=dict(_isp1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after isp1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _isp1.VERSION_REL: "29852433eb4e84a849a790ef2e9debde5a2145c417b1a5823f0ff8b7b7ef4d15",
        _isp1.PROTO_SUITE_REL: "a6110bfb9b5f06d7f62ce48f02817c37360de60bc1aa5a9033e048002b69868a",
    },
    # _pex.fingerprint(ISP1): hashes its parent ovw3's fingerprint and every declaration above
    fingerprint="ad3a192fb075d32b0b4bb1a36f687941091f49ceb8d9744dd0ba56cc538d0f8c",
    note="ECCO Intelligence SHADOW v0.1 in the release files: the presentation package (pause helper, dead-man watchdog, three "
         "notification-only alerts), the raise-only advisory reserve helper and the standalone dashboard's registration as three new "
         "packages; manifest stanzas for the three packages, the standalone dashboard and the card (manual resource registration); "
         "VERSION.yaml's intelligence block (0.1.0, SHADOW, applies nothing, not tested in Home Assistant); the V1 prototype suite's "
         "manifest isolation pin narrowed to exactly isp1's paths: ZERO firmware, registry data, "
         "Intelligence engine, runtime or ecco_core change, ZERO Modbus operation, no service call other than "
         "persistent_notification.create, the production dashboard untouched",
)
# r9 (no automatic start of a missed scheduled run after a Home Assistant restart; _r9_scope.py): the owner's requirement of 12 Nov 2026
# (docs/dev/grid-loss-interlock-spec.md section 5 R9), made on the export after isp1. FROZEN edits (PEX): the Export to Grid and the Charge
# Battery schedule packages (_r9_scope.FROZEN_REVERTERS); as of isp1 each is the isp1-state blob byte for byte. CHAIN-PINNED edit (owner
# decision of 18 Nov 2026, R9 first as its own pull request): the deployment manifest, COMMENTS ONLY, two short blocks above the two package
# stanzas stating that R9 needs a FULL Home Assistant restart, not a reload (_r9_scope.PINNED_REVERTERS), declared exactly as acfg1's and
# isp1's manifest edits are. Each package gains a
# captured-Home-Assistant-start helper written only by a new capture automation on the `homeassistant` start event, a fail-closed guard
# (`missed_run`) on both start paths (the schedule watchdog and the startup recovery), and a record / notification / disarm of a missed run in
# place of its start; future occurrences and the on-time start are unchanged. Measured, not declared: no delta, no op path; ZERO firmware,
# registry, dashboard or card byte and no manifest byte other than those two comment blocks (no stanza, key, value or order moves); no register
# and no dongle entity written that was not written before (the one new service call is input_datetime.set_datetime on the package's own helper).
R9 = Entry(
    id="r9", pr="R9", commit="unmerged",
    reverts=dict(_r9.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after r9 (the FULL-restart comment blocks)
        HA_MANIFEST: "0d844bf7f2c904b5f2db6e91f071657a3073edc97a05bc5bf28467ce24930d8f",
    },
    added_files=_r9.ADDED_FILES,
    frozen_reverts=dict(_r9.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after r9
        _r9.DUMP_REL: "97d1af088d9c8912e5098b98eadb5bdb1a48faa5808111d766174ac1ab0f58f3",
        _r9.FREE_REL: "e0917a5d43bdf68ab8a90aadc0bae0394d4c59f8181a5ad61858a4e002438249",
        _r9.PKGTEST_REL: "2e85448a97c195bbf8bf5c16621df81e9f077d5b673abc1324128b4f807dcfb1",
        _r9.SHADOW_REL: "3ab1fd78cbe9e29e85ab1d86b81ebcc7a57598eab5d9cd7b077fda92796bb423",
    },
    # _pex.fingerprint(R9): hashes its parent isp1's fingerprint and every declaration above
    fingerprint="d90142a0205112514b1d0f94402ca1e990327a323a4cb55bed0a7f1b5bb7b274",
    note="no automatic start of a missed scheduled Charge Battery or Export to Grid run after a Home Assistant restart (owner requirement "
         "R9 of 12 Nov 2026; offline, not installed): a captured Home Assistant start time, a fail-closed guard on the schedule "
         "watchdog and the startup recovery, a missed run recorded (MISSED - not started after a Home Assistant restart), notified and "
         "disarmed instead of started, future occurrences and the on-time start unchanged; the deployment manifest gains comments "
         "only (the FULL Home Assistant restart requirement on both package stanzas): ZERO firmware, registry, dashboard or card "
         "change, no new inverter or dongle write",
)
# epc1 (stage 2 of the two-master-card energy-control work: the read-only plan views in the Energy Actions card; _epc1_scope.py): made on
# the export after isp1. FROZEN edits (PEX): the card's README.md (a pub0 target) and its src/config.ts and src/ecco-energy-actions-card.ts
# (enrolled): the `show_plan` / `plan` configuration and the plan section under the two tiles. The card's tsconfig.json is NOT declared (it
# is neither frozen nor enrolled; enrolling it is an owner decision): the working tree keeps it at its export content. ADDED: the plan sources
# and tests of the card (the card folder's added files are what the three folder pins skip), the plan-core package and its tests.
# Measured, not declared: no chain-pinned reverter, no delta, no op path; ZERO firmware, Home Assistant package, deployment, registry,
# Intelligence or ecco_core byte; ZERO Modbus operation; no service call (the views display only).
EPC1 = Entry(
    id="epc1", pr="EPC1", commit="unmerged",
    added_files=_epc1.ADDED_FILES,
    frozen_reverts=dict(_epc1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after epc1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _epc1.README_REL: "08355cf94824817953b9781d0801844a341741f78e0e524d58a8088ac335562d",
        _epc1.CONFIG_REL: "ba00c1bd90b1b0187dec9718df6a1bd99b2e5546040efb74dc4bd8496fdd950d",
        _epc1.SRC_REL: "c5205c6cc04943e0082f53324205e9d613b93172daf6451a9a84c434a98d6986",
    },
    # _pex.fingerprint(EPC1): hashes its parent isp1's fingerprint and every declaration above
    fingerprint="0b6e38835e6d14ac831e18a01132366e2d2aae137f30fb2b23a39e5834953185",
    note="the read-only plan views in the Energy Actions card (Tomorrow's Plan, the six-slot TOU timeline, the override limits and running "
         "overrides, behind show_plan, default off): the card's README, config and source, plus the plan sources, tests and the plan-core "
         "package they use; the views display only (no service call); ZERO firmware, Home Assistant package, deployment, registry, "
         "Intelligence or ecco_core change, ZERO Modbus operation",
)
# epc2 (stage 3 of the same work: guarded overrides and their enforcement; offline, nothing installed; _epc2_scope.py): made on the export
# after epc1. FROZEN edits (PEX): the card's README.md, src/config.ts, src/ecco-energy-actions-card.ts and the rebuilt
# dist/ecco-energy-actions-card.js (the bundle was not rebuilt since the export: the rebuild carries every source change since), and the
# scheduled Dump to Grid package (it refuses during Hold battery / Skip tonight / Prepare for power cut, fails closed, and raises the
# Stop SOC it stages to the effective reserve). CHAIN-PINNED edit: the deployment manifest (the stanzas of the two new packages, and comments only above
# the changed scheduled Dump to Grid stanza: its helper dependency and the active-override warning).
# ADDED: the plan helper package (the owner's limits, the override records, two guarded scripts that write only those helpers, the
# export-hold and effective-reserve sensors) and the guarded start package, their suites and test support, the card's control sources
# and tests. Measured, not declared: no delta, no op path; ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte;
# ZERO Modbus operation; the new scripts call only helper setters and persistent notifications, and the guarded start presses the
# existing dongle start button once, as the card did before.
EPC2 = Entry(
    id="epc2", pr="EPC2", commit="unmerged",
    reverts=dict(_epc2.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after epc2
        HA_MANIFEST: "b6242191061aa705a3977bea9c4ab219febe614df617f9dfa396030b2ca35392",
    },
    added_files=_epc2.ADDED_FILES,
    frozen_reverts=dict(_epc2.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after epc2; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _epc2.README_REL: "67b3ad09c5f8e7242ee1fd726da48b46b0e29807aab5526b1ba65625c97160cf",
        _epc2.CONFIG_REL: "c854bc8e3c3436e643dcc31566b43eb6310599418c39b92cf852e05fc2cbad25",
        _epc2.SRC_REL: "076b03bbd039efb5472dd8ae3ce3147d9c6f361728e51eb8bcdcff45c4aa3579",
        _epc2.DIST_REL: "ae25c13deb315ac044ecd4b06ac2d7c2a2bb65c66236643a029d63651ceb8c06",
        _epc2.DUMP_REL: "1af5c0a51f540a7de4dcaa9effeb1cff95b789bc1219e06a36699309c4bdc2a6",
    },
    # _pex.fingerprint(EPC2): hashes its parent epc1's fingerprint and every declaration above
    fingerprint="54acc24b002c81219b84d70b2b2a9bfa39e6e6a1e0bfc4bc584c6606214124f4",
    note="guarded Hold battery / Skip tonight / Prepare for power cut overrides, offline and not installed: the plan helper package and "
         "its two guarded scripts (server-side limits, expiry, raise-only reserve, stable refusal codes; they write only plan helpers and "
         "never call a charge, discharge, TOU, inverter or dongle service), the guarded manual Dump to Grid start, the scheduled Dump to "
         "Grid start refusing during an override and raising its Stop SOC to the effective reserve, the card's start and cancel controls "
         "(script.turn_on on the guarded scripts only) and its rebuilt bundle, and the manifest stanzas of the two packages: ZERO firmware, "
         "registry data, Intelligence or ecco_core change, ZERO Modbus operation",
)
# epc3 (the Gentle Smart Charging controller MODEL: read only, offline, nothing installed or actuated; _epc3_scope.py): made on the export
# after epc2. ADDED files only: the pure controller model in the plan-core package, its closed-loop battery simulator and its suite. No
# frozen or chain-pinned edit (the plan-core README and index are epc1 added files). Measured, not declared: no reverter, no delta, no op
# path; ZERO firmware, Home Assistant package, deployment, registry, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation;
# no service call and no write: the model returns data labelled "model, not a command" with actuationSupported false.
EPC3 = Entry(
    id="epc3", pr="EPC3", commit="unmerged",
    added_files=_epc3.ADDED_FILES,
    # _pex.fingerprint(EPC3): hashes its parent epc2's fingerprint and every declaration above
    fingerprint="a9921068378e9d3957f3041eaccd72d87a8c6599f92b5477f476fdb3b90a3d76",
    note="the read-only Gentle Smart Charging controller model (dynamic charge-power setpoint from SOC, remaining time and the safe ceiling, "
         "with hysteresis, dwell and a changes budget), its closed-loop battery simulator and tests, in the plan-core package; data only, "
         "labelled model-not-a-command, actuationSupported false (today's firmware fixes the Free Power rate at START): ZERO firmware, "
         "Home Assistant package, deployment, registry data, Intelligence or ecco_core change, ZERO Modbus operation, no service call",
)
# bpd1 (the start bypass detector: DETECT AND ALERT ONLY, option O2 of the R9 / Stage 3 integration plan; offline, nothing installed; _bpd1_scope.py): made on the export
# after epc3. ADDED: the detector package and its suite. CHAIN-PINNED edit: the deployment manifest (one stanza with its comment block). Measured, not declared: no delta, no op
# path; ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation; the package calls only persistent_notification.create and the setters
# of its own helpers; it presses and writes nothing on the dongle, the inverter or any ECCO control, and prevents nothing.
BPD1 = Entry(
    id="bpd1", pr="BPD1", commit="unmerged",
    reverts=dict(_bpd1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after bpd1
        HA_MANIFEST: "99ba89d5e4f4a3d021d0917653e86633aed5c61043bc1f42227c94f3778be035",
    },
    added_files=_bpd1.ADDED_FILES,
    frozen_reverts=dict(_bpd1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the frozen suite after bpd1 (Z11 (vii): one declared read-only reader of the schedule result helpers)
        _bpd1.SHADOW_EVALUATOR_TEST_REL: "7c4665b15fb8d1681aa56795732aaef4f7af5711e1a4bc93a57d444398023a43",
    },
    # _pex.fingerprint(BPD1): hashes its parent epc3's fingerprint and every declaration above
    fingerprint="def05280a8cc233f0c3c61b35ad361bebabc7d27f8e2ae31f37f86a71ebebea8",
    note="the start bypass detector (detect and alert only): a package that notices a Dump to Grid or Charge Battery session that turned active without ECCO's own record "
         "of the start, always records an incident in its own helpers and raises a persistent notification (Charge Battery only with a fact true); it prevents nothing, writes nothing on the dongle, the inverter or "
         "any ECCO control, and is blind while Home Assistant is down; ZERO firmware, registry data, Intelligence or ecco_core change, ZERO Modbus operation",
)
# ptt1 (the Power Flow Today chart's tooltip stays inside the card and the viewport; _ptt1_scope.py): made on public main c6e5a588 after isp1, the
# newest entry when it was built (its fingerprint is sealed after isp1's and is sealed again if another entry merges first). The
# `Power Flow Today` chart (custom:apexcharts-card; the same chart three times, in the Overview, Intelligence and System views) shows a
# shared tooltip with five readings; ApexCharts places it from the plot grid only and the card's own `overflow: hidden` cuts it, so on
# the Overview chart the last reading (SOC) is cut off. ptt1 adds ONE key to each of the three charts, apex_config.chart.events.mounted,
# an EVAL string (the chart already uses EVAL strings for its TOU annotation) that moves the tooltip the shortest way inside the card
# and the viewport (a MutationObserver on the chart and one pure function; it writes only the tooltip's style.left and style.top, and
# cleans up when the chart is destroyed). FROZEN edit (PEX): the dashboard (_ptt1_scope.FROZEN_REVERTERS; as of isp1 it is the 7.23.0
# file, ovw3's checkpoint, byte for byte); the dashboard version is NOT bumped (the same precedent as wsc1; VERSION.yaml and the header
# notes are untouched, so the v7.23.0 pins stand). Nothing is newly enrolled. Measured, not declared: no chain-pinned reverter, no
# checkpoint, no delta, no op path; ZERO firmware, Home Assistant package, deployment manifest, registry, Intelligence or ecco_core byte;
# ZERO Modbus operation; no service call, no entity, no network access; every other section, view and chart value is byte-identical.
PTT1 = Entry(
    id="ptt1", pr="PTT1", commit="unmerged",
    added_files=_ptt1.ADDED_FILES,
    frozen_reverts=dict(_ptt1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the file after ptt1; as of pub0 it is its pub0 state (manifest result)
        _ptt1.DASHBOARD_REL: "4ced46e37d720744c1d7ea555bf363da1069899235814dddb9c2cc79bfa6a73e",
    },
    # _pex.fingerprint(PTT1): hashes its parent isp1's fingerprint and every declaration above
    fingerprint="83ff93b6873d6e5f8464601616b0a216379ee08aec571f134639906560e09faf",
    note="the Power Flow Today chart's shared tooltip stays inside the card and the viewport: one EVAL key (apex_config.chart.events.mounted) "
         "per chart, three identical charts; display only, the dashboard version is not bumped: ZERO firmware, Home Assistant package, "
         "deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation, no service call, no entity, no network access",
)
# ovw4 (the Overview's Energy Actions card carries the Stage 3 plan options; _ovw4_scope.py): made on public main after ptt1 (the newest entry
# when it was built; its fingerprint is sealed after ptt1's and is sealed again if another entry merges first). Stage 3 (PR 59) added three
# optional settings to the Energy Actions card: `show_plan`, `plan` (entity_prefix, reserve) and `dump_to_grid.guarded_start`. The repository's
# dashboard never set them, so a production Overview that uses them differed from a render of this repository (and a whole-file dashboard
# deploy would have removed them). ovw4 sets them on the ONE Energy Actions card of the Overview view in the dashboard's generic naming (the
# quoted default device slug, which tools/ecco_site_render.py renders per site exactly as it does for the TOU Settings cards). FROZEN edit
# (PEX): the dashboard (_ovw4_scope.FROZEN_REVERTERS; as of ptt1 it is ptt1's checkpoint, byte for byte); the dashboard version is NOT bumped
# (the precedent of wsc1 and ptt1). The site policy's protected layer (the Overview's flow card) is untouched. Nothing is newly enrolled.
# Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, Home Assistant package, deployment
# manifest, registry, Intelligence or ecco_core byte; ZERO Modbus operation; no service call of its own.
OVW4 = Entry(
    id="ovw4", pr="OVW4", commit="unmerged",
    added_files=_ovw4.ADDED_FILES,
    frozen_reverts=dict(_ovw4.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the file after ovw4; as of pub0 it is its pub0 state (manifest result)
        _ovw4.DASHBOARD_REL: "6959c967d5ce457a87e55ac947e48496c745277bef4f95d994b48426bec36d6c",
    },
    # _pex.fingerprint(OVW4): hashes its parent ptt1's fingerprint and every declaration above
    fingerprint="92f3ff54a3173c79199393cbd249f4629c08b5d29a5f34fd620989a5f9742acb",
    note="the Overview's Energy Actions card sets show_plan, the plan block (generic entity_prefix, the reserve helper) and "
         "dump_to_grid.guarded_start, as Stage 3's card supports them; display configuration only, the dashboard version is not bumped: "
         "ZERO firmware, Home Assistant package, deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation",
)
# ovw5 (the Solar series of each Power Flow Today chart carries its own group_by with fill last; _ovw5_scope.py): made on public main after ovw4
# (the newest entry when it was built; its fingerprint is sealed after ovw4's and is sealed again if another entry merges first). The chart
# (custom:apexcharts-card, three copies) shows its shared five-series tooltip only while every series has the same time points; with the
# empty-bucket fill `null` the Solar series ended one 5-minute bucket early whenever the PV reading had not changed, and the tooltip listed
# Solar alone. The SOC series already has its own group_by with fill last; ovw5 gives Solar the same (func avg, duration 5min, fill last: four
# lines per chart, twelve in all). It was applied to the production Overview first (25 Nov 2026); this entry records it so that a whole-file
# dashboard deployment cannot undo it. FROZEN edit (PEX): the dashboard (_ovw5_scope.FROZEN_REVERTERS; as of ovw4 it is ovw4's checkpoint,
# byte for byte); ONE exact pair found and made exactly three times (declared as three hunks, one per chart); the dashboard version is NOT
# bumped (the precedent of wsc1, ptt1 and ovw4). The trade-off (fill last has no age limit; an unavailable entity still draws a gap; no freshness
# limit is built) is recorded in docs/dev/post-export-edit-layer.md. The site policy's protected layer (the Overview's flow card) is untouched.
# Nothing is newly enrolled. Measured, not declared: no chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, Home Assistant
# package, deployment manifest, registry, Intelligence or ecco_core byte; ZERO Modbus operation; no service call, no entity, no network access.
OVW5 = Entry(
    id="ovw5", pr="OVW5", commit="unmerged",
    added_files=_ovw5.ADDED_FILES,
    frozen_reverts=dict(_ovw5.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the file after ovw5; as of pub0 it is its pub0 state (manifest result)
        _ovw5.DASHBOARD_REL: "2236750f709dd0ef4b15d708bfec3228856671efb982b0f0d6732cacb29deaee",
    },
    # _pex.fingerprint(OVW5): hashes its parent ovw4's fingerprint and every declaration above
    fingerprint="22fbad72a6b1ad72d0f0576deb98ab978d6d4957bb452efbe2cb9ed5e095e26e",
    note="the Solar series of each Power Flow Today chart gets its own group_by (func avg, duration 5min, fill last), as the SOC series "
         "already has, so the five-series tooltip stays whole when Solar has no reading change in the newest bucket; display configuration "
         "only, the dashboard version is not bumped: ZERO firmware, Home Assistant package, deployment, registry, Intelligence or ecco_core "
         "change, ZERO Modbus operation, no service call, no entity",
)
# ecf1 (the Energy Actions card corrections found on the first live install: the CURRENT backup reserve against the power-cut TARGET reserve, what
# "installed" means, the compact guarded view; offline, nothing installed by this entry; _ecf1_scope.py): made on the export after epc3. FROZEN edits
# (PEX): the card's README.md (one added paragraph) and the rebuilt dist/ecco-energy-actions-card.js. The src/plan files and the card tests that exist
# already are epc1 / epc2 ADDED files (no reverter needed). ADDED: the new card suite and its probe. Measured, not declared: no chain-pinned reverter,
# no delta, no op path; ZERO firmware, Home Assistant package, deployment, registry data, Intelligence, ecco_core, config.ts, ecco-energy-actions-card.ts
# or VERSION.yaml byte; ZERO Modbus operation; no new service call (the allow-list, the two click handlers and the three declared ids are unchanged).
ECF1 = Entry(
    id="ecf1", pr="ECF1", commit="unmerged",
    added_files=_ecf1.ADDED_FILES,
    frozen_reverts=dict(_ecf1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after ecf1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _ecf1.README_REL: "d799ff82d0a6227018a37bec59adb5a40e489cb9ac20d813de0fad8cfab3aa12",
        _ecf1.DIST_REL: "2270a0bec2ceda208c3d8677c7449d94d26615016b225de3b0be9137d7e8ccea",
    },
    # _pex.fingerprint(ECF1): hashes its parent epc3's fingerprint and every declaration above
    fingerprint="136ea0d788a86411cf1258b199ef3f109fb785578fd2ee9c6c389c289f2a51bd",
    note="the Energy Actions card corrections after the first install: the current backup reserve is read by the installed scripts' rule (a number from 0 "
         "to 100, so 5 percent is valid) and kept apart from the power-cut target (10 to 100, offered only while above the reserve now), installed is "
         "derived from the entities that exist instead of a static line (ready only when nothing is missing and the plan revision can be read), and the "
         "guarded Plan section is compact (folded text with one-line summaries); the owner's reserve is labelled apart from the reserve the plan uses, "
         "and a target must be above the owner's reserve rounded up; the card README and the rebuilt bundle: ZERO firmware, Home Assistant package, deployment, registry data, Intelligence or ecco_core change, "
         "ZERO Modbus operation, no new service call",
)
# epc4 (the Energy Actions card bundle rebuilt from the plan-core sources after the Gentle Smart Charging work: the model review fixes G1 to G7 and the model
# constraints from the offline limits and authority resolution; offline, nothing installed or actuated; _epc4_scope.py): made on the export after ecf1, so
# its parent is ecf1 (the card corrections) and the bundle it edits is ecf1's. ONE FROZEN edit (PEX): the card's rebuilt dist/ecco-energy-actions-card.js
# (enrolled by esb1; ecf1 declared its previous state). The card never calls the model, but plan-core's index re-exports it and the bundler keeps the
# model's top-level constants, which the Gentle work changed: 987 hunks, 12 of them in those constants (inert) and 975 the minifier's consistent renames
# (measured: with the one model source file put back to its text at ecf1's tip, the combined tree builds ecf1's bundle byte for byte). ADDED: its scope
# module. The plan-core files the Gentle work adds or edits are epc1 / epc3 added files or lie outside every pinned set (not declared). epc1 to epc3, ecf1,
# r9 and isp1 are untouched; undoing epc4 lands on ecf1's checkpoint. Measured, not declared: no chain-pinned reverter, no delta, no op path; ZERO
# firmware, Home Assistant package, deployment, registry, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation; no service call and no write
# of any kind.
EPC4 = Entry(
    id="epc4", pr="EPC4", commit="unmerged",
    added_files=_epc4.ADDED_FILES,
    frozen_reverts=dict(_epc4.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the bundle after epc4; as of ecf1 it is ecf1's checkpoint, as of pub0 its enrolled hash
        _epc4.DIST_REL: "8aa9e1365768cc0999c5c50fce8da9f25d911782785c456365f2539fdd6200f9",
    },
    # _pex.fingerprint(EPC4): hashes its parent ecf1's fingerprint and every declaration above
    fingerprint="8bc6a91946c97a87d6c340c4ccfc3248b749355eb292479ce69b2379374eb44c",
    note="the Energy Actions card bundle rebuilt from the plan-core sources after the Gentle model work (987 hunks: 12 in the controller "
         "model's constants, which the card never calls, and 975 minifier renames); the model stays read only: ZERO firmware, Home "
         "Assistant package, deployment, registry data, Intelligence or ecco_core change, ZERO Modbus operation, no service call",
)
# gcl1 (Gentle Smart Charging, steps S1 and S3: the register-230 executor `gentle_charge`; _gcl1_scope.py): made on public main 3488084 after epc4,
# the newest entry when it was built (its fingerprint is sealed after epc4's and is sealed again if another entry merges first). S1 ADDED the pure
# decision core firmware/include/ecco_gentle_charge.h (the 16-byte durable record, its three NEW preference tags, the constants and the constexpr
# decision functions), its Python mirror, the shared vectors, the host harness, the mutants and the suite test_gentle_charge_core.py. S3 integrates
# it into the firmware YAML, NEVER ARMED: 42 exact (before, after) hunks (_gcl1_scope.EDITS; pre_gcl1_firmware reproduces the fcp2 firmware byte for
# byte: every entry between fcp2 and gcl1 edits no firmware): the Gentle globals (RAM only), two request numbers, two switches (write enable and
# recovery arm, ALWAYS_OFF; the write enable is time-bound by the ONE substitution ecco_gentle_arm_window_ms, 60 s), binary sensors, text sensors, sensors, four buttons, the API action gentle_charge_set_plan (stores a plan the core
# accepted, writes nothing), nine scripts, ONE 15 s watchdog interval (plus, from Phase 2 step A, one 60 s TOU staging auto-load interval and the protective import response: two binary and two text sensors), the boot recovery block (load only, fail closed, an open lease is never
# resumed) and the include of the new header; the safety census, the lock escalation and lock age and the RTC lease predicate learn the Gentle flags;
# and the gate terms of the mutual exclusion (Free Power START, Dump START, the six manual TOU applies, the register 244 proof apply, the seven Apply
# buttons) plus two declarations in the chain-pinned registry/transaction_state_machine.py (gentle_charge_transaction: conflict domains GRID_CHARGE + TOU_SCHEDULE, safe direction RESTORE). WRITE SURFACE: register 230 gains exactly two writers, gentle_charge_apply and gentle_charge_restore (each ONE FC16 of ONE word); the set of
# 30 written registers is unchanged (210, 211 and the TOU table stay with none for this executor); START writes nothing. CHAIN-PINNED: the firmware YAML.
# Not for flashing or arming without the owner's separate authorisation.
GCL1 = Entry(
    id="gcl1", pr="GCL1", commit="unmerged",
    reverts={FIRMWARE: _gcl1.pre_gcl1_firmware, STATE_MACHINE: _gcl1.pre_gcl1_state_machine},
    checkpoints={FIRMWARE: "e31735fa3c8170e80cdf0752c5dbe0908f725912466309ab8a17d582806b6f2c", STATE_MACHINE: "fe06a9b00285ee80ca3353cc11a00baa0b4ba33b6fe11f89b1c1f203d46c62ed"},
    deltas={"scripts": 9, "globals": 78, "api_actions": 1, "intervals": 2, "sensors": 8, "binary_sensors": 8, "text_sensors": 5, "switches": 2, "buttons": 4, "numbers": 2, "substitutions": 1, "commit_record": 18, "load_record": 1, "load_record_status": 2, "modbus_writes": 2, "modbus_reads": 6, "includes": 1},
    op_paths_changed=frozenset({"end_gentle_charge_button", "gentle_accept_current_state_button", "gentle_charge_apply", "gentle_charge_restore", "gentle_charge_start", "gentle_charge_tick", "gentle_force_restore_button", "start_gentle_charge_button"}),
    includes_added=(_gcl1.INCLUDE_ENTRY,),
    subst_added=dict(_gcl1.SUBSTITUTIONS),
    added_files=_gcl1.ADDED_FILES,
    tags_declared=_gcl1.TAGS_DECLARED,
    # _pex.fingerprint(GCL1): hashes its parent epc4's fingerprint and every declaration above
    fingerprint="19d53638f79f80e7ff1f4339cda8bdf490c222d6bf4c99f06a6b65bcd23d7e63",
    note="Gentle charge executor S1+S3: the pure core and the firmware integration of the register-230 executor, never armed: 42 exact firmware hunks "
         "(RAM globals, two request numbers, write-enable and recovery-arm switches ALWAYS_OFF, entities, buttons, the plan API action, nine scripts, one "
         "15 s watchdog and one 60 s read-only TOU staging auto-load, the protective import response, boot recovery that never resumes, census / lock / RTC supervision, mutual-exclusion gate terms); register 230 gains two writers "
         "(apply, restore: one FC16 of one word each), no other register is written, START writes nothing",
)
# gha1 (Gentle charge, Home Assistant side: plan hand-over, guarded start, alerts; Phase 2 step B; _gha1_scope.py): made on the Gentle executor branch (draft PR 82, base 8460549) after gcl1, the
# newest entry when it was built (its fingerprint is sealed after gcl1's and is sealed again if another entry merges first). ADDED: the package home-assistant/packages/ecco_gentle_charge.yaml
# , its suite and the two integration suites (firmware contract, plan acceptance). CHAIN-PINNED edit: the deployment manifest (one stanza with its comment block). FROZEN edit: the FB-B3 esphome-caller list in test_fallback_recovery_dashboard.py (one declared
# reverter; acs0 amended the same suite earlier, so acs0's own round trip reads it as of acs0). Owner decision 8 (3 Dec 2026: Skip tonight must clearly prevent a Gentle charge start
# for that night) adds two FROZEN edits to this entry: the Energy Actions card README (one changed paragraph) and the card's rebuilt dist bundle (172 pairs: 16 changed texts, 156
# minifier renames; the model's logic is not in the bundle), declared as pairs from the state epc4 and ecf1 declare. The card sources, plan-core files, the plan helpers package
# and the Stage 3 suite that carry the new wording are epc1 / epc2 added files or lie outside every pinned set (no reverter). Measured, not declared: no delta, no op path; ZERO firmware, registry data, Intelligence,
# ecco_core or VERSION.yaml byte, and no existing package edited except the comment-only header of home-assistant/packages/ecco_plan_helpers.yaml (an epc2 package; its wording names the Gentle start; no logic changes); ZERO Modbus operation: the package writes no inverter register and no dongle number, its only
# device-side calls are the dongle's plan action, the dongle's own Gentle write enable and the dongle's own START button (never END). NOT INSTALLED, NOT LIVE-PROVEN, never armed.
GHA1 = Entry(
    id="gha1", pr="GHA1", commit="unmerged",
    reverts=dict(_gha1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after gha1
        HA_MANIFEST: "de9f148c4529f385b9e1768a7cfa9442929f8b4698b09929d13155d23623a60f",
    },
    added_files=_gha1.ADDED_FILES,
    frozen_reverts=dict(_gha1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen file after gha1 (FB-B3: three declared esphome-calling packages; the card README and bundle after owner decision 8)
        _gha1.RECOVERY_DASHBOARD_TEST_REL: "8a477bfa0afca5ea3ce6f632b83910d3109d0638d1a3f149af90e336dd512ce0",
        _gha1.README_REL: "ef3d49379631975fa342ce8e1e9f9d155c91cfef86d27cb32071f7e3dd89be81",
        _gha1.DIST_REL: "456ef2f161726abe44336d9af61a96fce9ca10ddb7f0b1aeaaef8304a2a83417",
    },
    # _pex.fingerprint(GHA1): hashes its parent gcl1's fingerprint and every declaration above
    fingerprint="6a1b584d7f42b8c526289fb4edc9518b19d000b1784117d44433567e348e0eab",
    note="the Gentle charge Home Assistant package (plan hand-over, guarded start, alerts, helpers): sends the plan, arms and presses the dongle's own START (never END), raises the "
         "alerts; writes no inverter register and no dongle number; no existing package edited except the comment-only header of ecco_plan_helpers.yaml; ZERO firmware, registry data, Intelligence or ecco_core change, ZERO Modbus operation; "
         "not installed, not live-proven, no scheduler; and (owner decision 8) the guarded start refuses while Skip tonight is active (reason SKIP_TONIGHT; it holds back a start only, the "
         "inverter's own time-of-use charging and a running lease are untouched): the card README paragraph and the rebuilt bundle (16 texts, 156 renames) are declared",
)
# gcr1 (the capability-registry record of the Gentle charge executor; _gcr1_scope.py): made after gcl1 (draft PR 82) and, in the merge order of the release
# candidate, after gha1, so its parent is gha1 and the registry it edits is the pub0 registry (no entry between pub0 and gcr1 edits it). It is the capability record the schema requires for the
# register-230 executor `gentle_charge` (owner decision 4 of 2 Dec 2026: a separate change from the lab re-record). CHAIN-PINNED edit: registry/
# inverter_capabilities.yaml, three exact hunks (_gcr1_scope.EDITS): the new record `gentle_charge_transaction` (W2, read_write, documented_not_live_proven,
# recovery implemented_not_live_proven; register 230 only) between dump_to_grid_transaction and battery_soc, and one `shared_with` line each on the two
# records that already claim register 230 (grid_charge_current, free_power_transaction), which the validator requires on every claimant of a register.
# No existing record's evidence, policy, bounds or text changes. The record claims the executor's source shape and offline validation only (it has
# never been flashed or armed). The reverter reproduces the registry as of gcl1 byte for byte (the pub0 checkpoint). ADDED: its scope module and its
# suite. Not frozen, not declared: the documents that state the record count, the card's generated catalogue and bundle and their suite.
# Measured, not declared: no firmware, header, state machine or manifest byte, hence no delta, no op path, no include, no substitution, no tag; ZERO
# Modbus operation (the write surface is gcl1's, unchanged).
GCR1 = Entry(
    id="gcr1", pr="GCR1", commit="unmerged",
    reverts={CAPABILITIES: _gcr1.pre_gcr1_capabilities},
    checkpoints={CAPABILITIES: _gcr1.NEW_SHA},
    added_files=_gcr1.ADDED_FILES,
    # _pex.fingerprint(GCR1): hashes its parent gha1's fingerprint and every declaration above
    fingerprint="a1c20d11929dce714027b72418731e860104013e6a6054aeb511891f48596385",
    note="capability-registry record of the Gentle charge executor: the new record gentle_charge_transaction (register 230 only, W2, read_write, "
         "documented_not_live_proven, recovery implemented_not_live_proven; the executor is source-only and offline-validated, never flashed or armed) "
         "and the shared_with line it needs on grid_charge_current and free_power_transaction; no existing record's evidence changes: ZERO firmware, "
         "Home Assistant, dashboard, deployment, Intelligence or ecco_core change, ZERO Modbus operation",
)
# gcl2 (Gentle Smart Charging Phase 2: four offline safety fixes of the installed 120..185 A controller; _gcl2_scope.py): made on public main ef8b337 (the code installed live) after gcr1, the
# newest entry when it was built (its fingerprint is sealed after gcr1's and is sealed again if another entry merges first). It edits ONE chain-pinned file, the firmware YAML, in four exact (before, after)
# hunks (_gcl2_scope.EDITS; pre_gcl2_firmware reproduces the firmware as of gcl1 byte for byte, and gcl1's own sealed hunks are untouched: the chain looks back at gcl1 THROUGH this entry's reverter): the
# change counter of the apply saturates at kMaxChanges and the last forced decrease is announced as FORCED_CAP (fix C), the tick's measured end of charging needs fresh battery frames (fix A), the protective
# answer's floor is protective_floor() and never the plan floor (fix B) and the retry term follows the last-forced-write rule (fix C). The decisions live in the header and its mirror (added files of gcl1); the
# Home Assistant notice texts (fix D) are in an added file of gha1. Measured, not declared: no global, entity, commit or load site, Modbus operation, op path, include, substitution or tag (ZERO deltas, the
# write surface is gcl1's, unchanged); ZERO registry, Home Assistant manifest, Intelligence or ecco_core byte. The range 120..185 A, kFloorDefaultA, kHardFloorA, the 16-byte record, kMaxChanges and the record
# format are unchanged. NOT INSTALLED, never armed by this change; not for flashing without the owner's separate authorisation.
GCL2 = Entry(
    id="gcl2", pr="GCL2", commit="unmerged",
    reverts={FIRMWARE: _gcl2.pre_gcl2_firmware},
    checkpoints={FIRMWARE: _gcl2.NEW_FW_SHA},
    added_files=_gcl2.ADDED_FILES,
    # _pex.fingerprint(GCL2): hashes its parent gcr1's fingerprint and every declaration above
    fingerprint="e63c76039524ffcbc6bb44a028cbb0da5c7f91ed856475eae4657befce7d5e5c",
    note="Gentle charge Phase 2 safety fixes (firmware wiring of four header decisions): the change counter saturates at the record's 11, the last forced decrease goes to the floor and "
         "is announced as FORCED_CAP, the measured end of charging needs fresh battery frames, the protective floor ignores the plan floor and the retry term follows the last-forced-write rule: "
         "four exact firmware hunks, ZERO deltas, ZERO new Modbus operation, no new entity, range and record format unchanged; not installed",
)
# gcs1 (Gentle Smart Charging Phase 3a: the full 5..185 A range and the genuine suspend; _gcs1_scope.py): made on the Gentle Phase 2 safety branch (dev/gentle-phase2-safety, the gcl2 state) after gcl2, the newest
# entry when it was built (its fingerprint is sealed after gcl2's and is sealed again if another entry merges first). It edits TWO chain-pinned files in exact (before, after) hunks (_gcs1_scope.EDITS and CAP_EDITS;
# pre_gcs1_firmware reproduces the firmware as of gcl2 and pre_gcs1_capabilities the registry as of gcr1 byte for byte; gcl1, gha1, gcr1 and gcl2 are not edited: the chain looks back at them THROUGH this entry's reverters).
# The firmware gains ONE new script, the stop writer `gentle_charge_stop_source`: six LITERAL one-word writes (registers 274..279, the TOU slots' grid-charge source words, 0 = none, 1 = grid) and two reads of 250..279,
# taken only inside a Gentle lease (or to undo what a lease did), with a durable 8-byte stop record (tag ecco_gentle_stop_v1) committed before the write; plus 23 RAM globals, one text sensor (ecco_gentle_stop_state), one binary sensor (Gentle Charge Stop Needs Owner: the standing owner alert of a stop record owed under a lockout or unreadable at boot), the
# 5 A minimum of the dongle number gentle_charge_min_current_a (the live minimum stays 120 A), the tick's integration (trickle trap, stop machine, dispatch), the restore ordering (source first, then register 230), the
# START / Accept Current State gates and the boot load of the stop record. The decisions live in the header and its mirror (added files of gcl1). Register 230 is never written to 0. NOT INSTALLED, never armed by this
# change; not for flashing without the owner's separate authorisation. Phase 3a review fixes (FW1..FW10, same unmerged entry, recomputed in place): the charge trackers are held at zero while a stop masks the charge, a suspension is
# re-verified every tick, the restore settles 90 s after any write of the stop surface and never resumes inside a hold, a boot ADOPTS a stop record instead of undoing it, a stop owed under a lockout or unreadable at boot raises the standing
# owner alert and Force Restore Original / Accept Current State release it first (so those two scripts, which start the stop writer, are changed op paths), an END during the writer's read abandons the stop, the writer leaves a
# running Gentle operation's flags alone, no stop below 20 A or without a measured charge, and the other writers of the source words refuse while a stop is owed. Review follow-up (FW11..FW15, the same entry, recomputed
# in place again): the six TOU staging Load buttons, Load All (and so the boot auto-load) refuse while a stop record is owed and the 1 s invalidation clears a staging loaded before and fences Load (the live source words read None
# while a source is stopped); the tick that fires an automatic end whose import test fails counts as a hold for the stop machine (no resume on it); an unreadable stop record is acknowledged by Force Restore Original with the
# recovery arm (a record NONE is committed, nothing is written to the inverter) and the stop alert is a suffix of the alert text; the lockout status keeps the foreign reading of register 230 and names both choices; the
# Dump to Grid start and the register 244 apply refuse while a stop record is owed. Accepted rare limit (BO4): the stop record holds only the slot, the prior word 1 and our word 0, so a slot Grid word that the owner
# un-ticks or re-times on the inverter display while a stop is owed cannot be told from our own stop and the re-tick that follows restores Grid over it; the record format is unchanged.
GCS1 = Entry(
    id="gcs1", pr="GCS1", commit="unmerged",
    reverts={FIRMWARE: _gcs1.pre_gcs1_firmware, CAPABILITIES: _gcs1.pre_gcs1_capabilities},
    checkpoints={FIRMWARE: _gcs1.NEW_FW_SHA, CAPABILITIES: _gcs1.NEW_CAP_SHA},
    deltas={"scripts": 1, "globals": 23, "binary_sensors": 1, "text_sensors": 1, "commit_record": 5, "load_record_status": 1, "modbus_writes": 6, "modbus_reads": 2},
    op_paths_changed=frozenset({"gentle_charge_stop_source", "gentle_charge_force_restore", "gentle_charge_accept_current_state"}),
    added_files=_gcs1.ADDED_FILES,
    tags_declared=frozenset({"ecco_gentle_stop_v1"}),
    # _pex.fingerprint(GCS1): hashes its parent gcl2's fingerprint and every declaration above
    fingerprint="80891578ca5f0750c711a1a7e30e7f58b8a7f7abec292c553f095608d627fed9",
    note="Gentle charge Phase 3a: the full 5..185 A range in code (live minimum stays 120 A) and the genuine suspend of grid charging through the running TOU slot's source word (registers 274..279): "
         "one new script with six literal one-word writes, a durable stop record, measured verification and re-verification, restore order source-then-230 with a 90 s settle, boot adoption instead of an unmeasured undo, "
         "a standing owner alert for a stop owed under a lockout, no stop outside a lease; not installed",
)
# gac1 (Gentle charge, automatic controller: the Auto / Manual selector, the adaptive kernel and the card's Gentle charging block; _gac1_scope.py): made on the automatic-controller branch
# (base ef8b337) after gcr1 in the merge order of the release candidate, so its parent is gcr1 (sealed after gcs1 at the merge) and it is the newest entry when built (its fingerprint is sealed after gcr1's and is sealed again
# if another entry merges first). ADDED: the card's two new modules (src/plan/gentleAuto.ts: the entities, the closed list of four settings-helper writes and the view model;
# src/plan/gentleControls.ts: the Lit block), the card's suite (test/planGentle.test.ts), the package suite (home-assistant/tests/test_ecco_gentle_auto_controller.py) and its scope module.
# FROZEN edit: the card's rebuilt dist bundle only (944 exact pairs from the bundle gha1 declares; the new modules and the minifier's renames of short names that the added code shifts).
# Measured, not declared: no chain-pinned artifact moves (no firmware, registry data, deployment manifest, Intelligence, ecco_core or VERSION.yaml byte); the package
# home-assistant/packages/ecco_gentle_charge.yaml (a gha1 added file) gains one input_select, the seam, a statistics sensor and four read-only template sensors and NO automation, script,
# switch or writer, the card edits planActions.ts, controls.ts and controlsModel.ts (not frozen) and the main card source, config.ts and README are untouched. ZERO Modbus operation.
# NOT INSTALLED, NOT LIVE-PROVEN, never armed.
GAC1 = Entry(
    id="gac1", pr="GAC1", commit="unmerged",
    added_files=_gac1.ADDED_FILES,
    frozen_reverts=dict(_gac1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the frozen file after gac1: the card bundle that carries the Gentle charging block
        _gac1.DIST_REL: "2345384a1563bef1858eee0ad314f10e73260bf701176737cbe156f6d130456a",
    },
    # _pex.fingerprint(GAC1): hashes its parent gcs1's fingerprint and every declaration above
    fingerprint="1f51084bcba2c0f61f74987836a361045a0f4f49ca2ba948182eaebe22fd727d",
    note="the Gentle charge automatic controller, offline: one Auto / Manual selector (default Manual), the request-source seam, the adaptive kernel as fail-closed read-only template sensors "
         "(desired power in watts, request current in 5 A steps from 5 A to 185 A, a plain status sentence) and the card's Gentle charging block (four settings-helper writes from a closed list, no "
         "script, button, switch or inverter entity); adds no writer, no automation and no scheduler (the plan hand-over stays the only path to the dongle); ZERO firmware, registry data, "
         "deployment manifest, Intelligence or ecco_core change, ZERO Modbus operation; the card's rebuilt bundle (944 pairs) is declared; not installed, not live-proven",
)
# tsr1 (the complete 0 to 100 % target SOC range of the guarded TOU editor and the TOU Settings card; _tsr1_scope.py): made on the Gentle full-range branch (dev/gentle-full-range at 1f0e52b1, the gac1 state) after
# gac1, the newest entry when it was built (its fingerprint is sealed after gac1's and is sealed again if another entry merges first). OWNER REQUIREMENT of 7 Dec 2026: the editor supports 0..100 % in 1 % steps on all six slots
# (5 % is a default, never a minimum), so that 0 % can be read, displayed, staged, applied and restored; the slot's target SOC stays SEPARATE from ECCO's battery reserve, the inverter's shutdown SOC and the battery's own protections.
# The floor (the greater of the shutdown SOC and the reserve) lived only in the editor package and in the card's model; the firmware numbers (0..100, step 1), the firmware apply gate (0 <= soc <= 100), the Manual Controls helpers,
# the capability registry and the fallback profile's domain already allow 0..100 and are NOT changed. The package edit is a FOURTH invertible transform on the acs1x text (home-assistant/prototypes/acs-stage1/tsr1_transform.py, 13
# pairs; unrender_tsr1(installed) is the acs1x text, sha256 pinned), proven both ways by the Stage 1 suite and used by the Stage 0 suite to reach its baseline; the acs1, acs1c and acs1x records are unchanged. NO reverter and NO
# checkpoint (acs1's reasons: the package and the card sources are added files of acs0 and acu1, neither chain-pinned nor frozen); no frozen file, no reserved-token allowlist and no reserved id is edited; banned_files is empty.
# Measured, not declared: ZERO firmware, registry data, deployment manifest, dashboard, Intelligence or ecco_core byte; the write surface is unchanged. OWNER STATUS: offline implementation; NOT installed, NOT live-proven.
TSR1 = Entry(
    id="tsr1", pr="TSR1", commit="unmerged",
    added_files=_tsr1.ADDED_FILES,
    # _pex.fingerprint(TSR1): hashes its parent gac1's fingerprint and every declaration above
    fingerprint="1a874727afaa968be7e8af73180e44eeef438009b18738bd5bbc3b956b74008e",
    note="the complete 0 to 100 % target SOC range of the guarded TOU editor and its card (offline, not installed, not live-proven; owner requirement of 7 Dec 2026): a target SOC edit is "
         "allowed for any whole number 0..100 on all six slots (5 % is a default, not a minimum), the bound no longer reads the inverter shutdown SOC or the ECCO reserve (separate settings that "
         "still apply elsewhere; the reserve helper stays unwritten), a fraction or false can never become an accepted 0, every other setting, gate, proof, press, readback and lock unchanged; recorded by a "
         "fourth invertible transform on the acs1x text (13 pairs), the acs1, acs1c and acs1x records unchanged: ZERO firmware, registry data, deployment, dashboard, frozen-file or "
         "reserved-token-allowlist change, unchanged write surface",
)
# ttr1 (time trust: THREE CLOCKS, ONE EXPLICIT TIMING-SAFETY INPUT, read only; offline, nothing installed; _ttr1_scope.py): made on the export after bpd1. ADDED: the package, its suite and the
# test support module of that suite. CHAIN-PINNED edit: the deployment manifest (one stanza with its comment block). Measured, not declared: no delta, no op path; ZERO firmware, registry data,
# Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation; the package is template entities only (no automation, helper, script, trigger, action or service call) and writes nothing.
TTR1 = Entry(
    id="ttr1", pr="TTR1", commit="unmerged",
    reverts=dict(_ttr1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after ttr1
        HA_MANIFEST: "72c58a81672aa056948716c419e7094d4d3e334b3587022f77746ce643e7f7e9",
    },
    added_files=_ttr1.ADDED_FILES,
    # _pex.fingerprint(TTR1): hashes its parent bpd1's fingerprint and every declaration above
    fingerprint="91b4b9e2e6cbc0c112d4c199332653f83b6f3b200786c7a2f8ae500a5acb82c9",
    note="the time trust inputs (read only): a trust state for each of three clocks (Home Assistant, the dongle's NTP time, the inverter's), the worst of the three and three yes/no consumers, as template "
         "entities that read eight entities the dongle already publishes and write nothing; an input that is missing, unavailable, unknown or not a finite number is never TRUSTED; nothing is wired to a "
         "gate yet; ZERO firmware, registry data, Intelligence or ecco_core change, ZERO Modbus operation, no service call",
)
# sgt1 (the shared START GATE for Charge Battery and Export to Grid, a GUARDED FREE POWER START and the IN-LEASE END GUARDS; offline, nothing installed, the gate is SOFT; _sgt1_scope.py): made on the export after
# ttr1. ADDED: the four packages (the gate and three lease guards, one file each), their suite and the test support module of that suite. CHAIN-PINNED edit: the deployment manifest (four stanzas with their comment blocks). Measured, not declared: no delta, no
# op path; ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; no existing package, card or dashboard is edited (the start bypass detector, smr1 and the schedules are untouched). The guarded
# start stages and presses the dongle's EXISTING Free Power start button as the scheduled start and the card do, and the guards only press the two EXISTING End buttons: no register operation of its own.
SGT1 = Entry(
    id="sgt1", pr="SGT1", commit="unmerged",
    reverts=dict(_sgt1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after sgt1
        HA_MANIFEST: "5d9de81bbc6577136ed0ce0c99fb171a6cab20f3818682c9b7bef9181a3a3a6e",
    },
    added_files=_sgt1.ADDED_FILES,
    # _pex.fingerprint(SGT1): hashes its parent ttr1's fingerprint and every declaration above
    fingerprint="1f249d7034f91e9f05f218f8b697ecd81b2a864dc3a055a56cc9cae68cbaf097",
    note="the shared start gate (two template binary sensors, the grid-import ceiling helper with no initial value, a guarded Free Power start script) and three in-lease END guards, each its own package file needing "
         "the owner's separate install authorisation (the Free Power guards press the operator's End only for a verified running lease, at most once per lease); the gate is soft (the dongle's own Start button bypasses it), the card is not changed, a missing or unreadable input closes the gate, the guards only press "
         "an existing End button and never act at a restart, a reload or a reconnect; ZERO firmware, registry data, Intelligence or ecco_core change, no register operation of its own",
)
# exc1 (the EXPORT COORDINATOR v0: a READ-ONLY SHADOW proposal for Export to Grid, item N3 of the architecture reconciliation; offline, nothing installed, the gates are SOFT; _exc1_scope.py): made on the export after
# sgt1. ADDED: the package, its suite and the test support module of that suite. CHAIN-PINNED edit: the deployment manifest (one stanza with its comment block). Measured, not declared: no delta, no op path;
# ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; no existing package, card or dashboard is edited (the start gate and the time trust package, whose suites pin who may read them,
# are not edited; since slice S-A2 of the shared control integration this package mentions exactly two of their entities, whole, the Export start gate and the leases consumer, under the reader lists of those
# suites that the control state commits widened deliberately, design decision D-PIN). ONE existing suite is edited, home-assistant/tests/test_ecco_start_gate.py, only so that its two pins on sgt1's own state (the last five manifest stanzas, and the entry's
# checkpoint and position) are read as of sgt1, with every later entry's manifest edit undone, as the older suites' pins are: every assertion is kept, only "sgt1 is the newest entry" is dropped, which no later
# entry can satisfy. The package is template entities only (no automation, helper, script, trigger, action or service call): no register operation, no write of any kind.
EXC1 = Entry(
    id="exc1", pr="EXC1", commit="unmerged",
    reverts=dict(_exc1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after exc1
        HA_MANIFEST: "89824472a18f77599df70a1d20bf2160e53a692ccf33a569597e07cefa2c4fab",
    },
    added_files=_exc1.ADDED_FILES,
    # _pex.fingerprint(EXC1): hashes its parent sgt1's fingerprint and every declaration above
    fingerprint="d0ab28be0a0cebb23119eafafd333d0081b68a53219d35384dc8094780f3ee3d",
    note="the export coordinator v0 (nine template sensors: a proposal for an Export to Grid start from measured values, a re-target shadow and a comparison with the running lease); a read-only shadow, "
         "only the control state read model reads it, the gates are soft, it reads the Export start gate and the leases consumer of the time trust package only as far as the two pinned reader lists (widened deliberately, D-PIN) allow, "
         "its model carries no time of its evaluation, every missing or implausible input makes it INVALID; "
         "ZERO firmware, registry data, Intelligence or ecco_core change, no register operation, no service call",
)
# csm1 (the CONTROL STATE read model: one display for Charge Battery and Export to Grid, slice S-A1 of the shared control integration; offline, nothing installed, the gates are SOFT; _csm1_scope.py): made on the export after
# exc1. ADDED: the package, its suite and the test support module of that suite. CHAIN-PINNED edit: the deployment manifest (one stanza with its comment block). Measured, not declared: no delta, no op path;
# ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; no existing package, card or dashboard is edited. TWO existing suites are edited, each only to widen a pinned list of the packages that
# may read a fact, DELIBERATELY and exactly as the design (decision D-PIN) names it: home-assistant/tests/test_ecco_start_gate.py (the gates' readers: the export gate by the export coordinator and the control state
# package, the charge gate by the control state package) and home-assistant/tests/test_ecco_time_trust.py (READERS and PINNED_READERS: the export coordinator and the control state package, for the leases consumer
# only); both widenings are pinned by mutants. The package is three template sensors only (no automation, helper, script, trigger, action or service call): no register operation, no write of any kind. The entries
# must be re-sealed in merge order when main's chain moves: 70, 72, 74, this one, then the reserve branch.
CSM1 = Entry(
    id="csm1", pr="CSM1", commit="unmerged",
    reverts=dict(_csm1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after csm1
        HA_MANIFEST: "1fadbb10ab5e42cb314405cff0056557fd3889c4851838ffcbd8c5d74aa99911",
    },
    added_files=_csm1.ADDED_FILES,
    # _pex.fingerprint(CSM1): hashes its parent exc1's fingerprint and every declaration above
    fingerprint="416dc1ceea8f10461fff35744e435617926807791da7b6af871486b6d16cce93",
    note="the control state read model (three template sensors: a lifecycle state, why, the next action, what blocks a start and what the lease holds for Charge Battery and for Export to Grid, and who holds the "
         "inverter settings); a display, never a gate, nothing may read it, the gates are soft, every unreadable input makes it UNKNOWN and never ready, no measurement and no moving time in an attribute; "
         "ZERO firmware, registry data, Intelligence or ecco_core change, no register operation, no service call",
)
# rrb1 (the battery reserve: the inverter-register READ-BACK and the dongle-LOST alert; offline, nothing installed; _rrb1_scope.py): made on the export after epc4 (the
# newest entry on main when it was written), so its parent is epc4; when another entry merges first this entry's fingerprint must be sealed again (registry/tests/_pex.py `sealed`, the tool
# reseal.py of the merge sequence) and, if that entry edits the manifest too, its manifest checkpoint recomputed. The id is rrb1, not rsv1: rsv1 is an older entry (the reserve helper's first-run
# value). ADDED: two Home Assistant packages (ecco_reserve_floor_status.yaml, ecco_dongle_lost_alert.yaml), a test model and a suite for each, and the scope module. The guarded reserve set
# script (reserve control) is NOT part of this entry: it is a second writer of the reserve helper and has its own entry (rrs1). CHAIN-PINNED edit: the deployment manifest (two stanzas with their
# comment blocks). Measured, not declared: no delta, no op path; ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation. Neither package writes
# anything but persistent notifications (no inverter, dongle, TOU slot, register or helper).
RRB1 = Entry(
    id="rrb1", pr="RRB1", commit="unmerged",
    reverts=dict(_rrb1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after rrb1
        HA_MANIFEST: "d93cd63d8b98009522f199c3d98a33b4ca86b311856aedbe077913ffc28d6657",
    },
    added_files=_rrb1.ADDED_FILES,
    # _pex.fingerprint(RRB1): hashes its parent epc4's fingerprint and every declaration above
    fingerprint="ae562b788b299f57c92f258bc6ccc94ba669b48a34d4f7d5fec5fc57d07dbe5e",
    note="the battery reserve, two packages: the read-back of what the inverter's registers say about the reserve (a floor from the non-charging TOU slots and the shutdown SOC, compared with the "
         "plan's effective reserve; a register is not behaviour, so no claim of enforcement, and no behavioural check), and a notice that no firmware guard may be running when the dongle is "
         "lost while a lease, or the restore a half-made start owes, is reported; ZERO firmware, registry data, Intelligence or ecco_core change, ZERO Modbus operation, no inverter, dongle or helper write",
)
# wp2a (WP2, round 1; _wp2a_scope.py): made on the export after rrb1 (the newest entry of the v1 release-candidate base), so its parent is rrb1; the integrator re-links and re-seals it in merge order
# (reseal.py of the merge sequence: the fingerprint and the manifest checkpoint). ADDED: five Home Assistant packages, the test model and four suites, the scope module. CHAIN-PINNED edit: the
# deployment manifest (five stanzas). FROZEN edits: the profile actions package (header comment and four operator-only recovery scripts), the system health package (L6 paused is UNKNOWN, L8 an
# ordinary manual write under 30 s is not a WARNING) and the fallback status package (L6 paused reads Unknown). Nothing is installed.
WP2A = Entry(
    id="wp2a", pr="WP2A", commit="unmerged",
    reverts=dict(_wp2a.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after wp2a
        HA_MANIFEST: "8263008d7499db50fe9455a1f3aa44d115df40359a5b43a68f041d3acd304941",
    },
    added_files=_wp2a.ADDED_FILES,
    frozen_reverts=dict(_wp2a.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen file after wp2a; as of pub0 each is its pub0 manifest result
        _wp2a.ACTIONS_REL: "c6e0de711a02c97d5cf56e82e25dc8858dc49de9203ca93338aa6dc3c9816385",
        _wp2a.HEALTH_REL: "d165cc4c3a2c3f9b2d4280c5b905aad7ea614869ac6dd64c22b25136a4b05e4b",
        _wp2a.FBSTATUS_REL: "68af027e9667872783f88dba880203397bfac4f98e03928f8af88c0eae3391ff",
        _wp2a.FBTEST_REL: "4fac8bb7ee566292fee569b483081a53dbf9ecb9d6edb9e894e019906939b4f5",
        _wp2a.SHADOWUX_REL: "8d86ed8a952718d742bab2e21a02df262f89da31de5b2a14114032814d3c5769",
        _wp2a.HACONTRACT_REL: "eeaaea9f72f8f3dc64f1ca24eccfe81cc6854d4ef1f1bf3c23bd6e5f5ed0dee8",
    },
    # _pex.fingerprint(WP2A): hashes its parent rrb1's fingerprint and every declaration above
    fingerprint="6ebf5a3daf0d9712225f48fa6c5815a2d3dd50979eea1572cdabc14b697d6e9f",
    note="the WP2 Home Assistant safety and notification package, round 1: the recovery latch gate (binary_sensor.ecco_recovery_latch, the one Home Assistant input for the dongle's latch, unavailable means blocked), the status banner, the dongle event relay, the alert path (conditions, escalation, channels, drill, runner dead-man), the Gentle readiness and legacy-writer stage that replace the arm and the acknowledgement as the START precondition, and four operator-only recovery scripts in the profile actions package; ZERO firmware, registry data, Intelligence or ecco_core change, no inverter, dongle or helper write from any new package except the operator scripts, which no automation calls",
)
# rrs1 (the battery reserve: ONE guarded SET script, split out of the first rrb1 draft; offline, nothing installed; _rrs1_scope.py): made on rrb1, so its parent is rrb1; when another entry merges first
# this entry's fingerprint must be sealed again (registry/tests/_pex.py `sealed`, the tool reseal.py of the merge sequence) and, if that entry edits the manifest too, its manifest checkpoint recomputed.
# ADDED: one Home Assistant package (ecco_reserve_control.yaml), its test model and suite, and the scope module. CHAIN-PINNED edit: the deployment manifest (one stanza with its comment block). Measured,
# not declared: no delta, no op path; ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation. The package writes only input_number.ecco_minimum_reserve_soc (a
# Home Assistant helper), its own result text and persistent notifications. It is a second writer of the reserve helper, which home-assistant/tests/test_ecco_reserve_default.py pinned at one: widening that
# pin was an OWNER DECISION (taken on 29 Nov 2026, as code only), kept as the one last separate commit of the branch (an ordinary edit of a test file added by rsv1; it changes no declaration of this entry).
RRS1 = Entry(
    id="rrs1", pr="RRS1", commit="unmerged",
    reverts=dict(_rrs1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after rrs1
        HA_MANIFEST: "0fbd92ae4d53a4d2dec13447808804f9567759ee0167f0faf47cb7c60280ac21",   # refreshed 29 Nov 2026: the manifest comment states the owner decision (was 9e374143176d)
    },
    added_files=_rrs1.ADDED_FILES,
    # _pex.fingerprint(RRS1): hashes its parent rrb1's fingerprint and every declaration above
    fingerprint="56a189597127102015ff745c181d9f12b4d5dca076fc7083ea88fc0eb60d5cc1",
    note="the battery reserve, ONE guarded script that sets the owner's reserve helper (and nothing else): validation, the helper's own range, a confirmation when the value is below the plan's reserve or "
         "the owner's own, a stamped WRITING text before the write and a read-back after it; a second writer of the helper, so the pinned one-writer suite needs the owner's decision (a separate commit); "
         "ZERO firmware, registry data, Intelligence or ecco_core change, ZERO Modbus operation, no inverter or dongle write",
)
# rsg1 (the first-run seed's RESERVE GUARD: the seed and the reserve control script cannot overwrite one another; offline, nothing installed; _rsg1_scope.py): made on rrs1, so its parent is rrs1; when another entry merges first this
# entry's fingerprint (and rrs1's) must be sealed again (registry/tests/_pex.py `sealed`, the tool reseal.py of the merge sequence). Owner decision of 29 Nov 2026: the second named writer of the reserve helper (the script of rrs1)
# is approved as code only on the condition that the seed and the script cannot overwrite one another, resolved before the script is installed. The one-time defaults automation of the core package used to write the starting
# reserve (40, rsv1) unconditionally; rsg1 moves that one write inside ONE `if` action whose template is true only while the reserve and the helper's own minimum are both numbers and equal (what Home Assistant gives a helper
# with nothing to restore). A reserve of 1 to 80 that was restored or written by the owner or the script is then never replaced by the seed whatever the first-run flag says, also not by a manual run; an unreadable state writes
# nothing; the one case NOT prevented (a reserve of exactly 0) is stated in the file, the README, the CHANGELOG and the PR. FROZEN edit (PEX): the core package (_rsg1_scope.FROZEN_REVERTERS); as of rsv1 and hd1 it is hd1's
# checkpoint, byte for byte. ADDED: the scope module. No chain-pinned reverter, no checkpoint, no delta, no op path; ZERO firmware, dashboard, deployment, registry, Intelligence or ecco_core byte; ZERO Modbus operation; the
# install of the package is a change of an automation only (reload Automations, no restart; not verified on a real instance).
RSG1 = Entry(
    id="rsg1", pr="RSG1", commit="unmerged",
    added_files=_rsg1.ADDED_FILES,
    frozen_reverts=dict(_rsg1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the file after rsg1; before it, hd1's checkpoint
        _rsg1.PACKAGE_REL: "77197e1ba4e98ac62526f6704097a395fc28cbb8f00703fcf1314e1950dc1356",
    },
    # _pex.fingerprint(RSG1): hashes its parent rrs1's fingerprint and every declaration above
    fingerprint="2879ded6c6023c009ac147ac383a4214c5ab34db11b58ddce884a9337b98a24d",
    note="the first-run seed writes its starting reserve (40) only while the reserve reads exactly the helper's own minimum (what a helper with nothing to restore reads), through one guarded action: a reserve restored or "
         "written by the owner or by the reserve script is never replaced by the seed (a flag turned off or lost, a restore case, a manual run), an unreadable state writes nothing, and a reserve of exactly 0 is the one case not "
         "prevented; Home Assistant defaults only: ZERO firmware, dashboard, deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation, no inverter or dongle write",
)
# rpn1 (the Energy Actions card's reserve panel: your reserve, the reserve ECCO's plan uses and what the inverter's floor registers read, with ONE guarded control that asks the reserve set script to change
# your reserve; offline, nothing installed; _rpn1_scope.py): made on rrs1 (the reserve set script), so its parent is rrs1; when another entry merges first this entry's fingerprint must be sealed again
# (registry/tests/_pex.py `sealed`, the tool reseal.py of the merge sequence). FOUR FROZEN edits (PEX): the card README.md, src/config.ts, src/ecco-energy-actions-card.ts and the rebuilt bundle (its pairs run from the
# bundle epc4 declares). ADDED: the panel's three sources, two suites, two support files and the scope module (declared so the card-folder pins do not read them as pub0-era files). ZERO chain-pinned edit, ZERO
# firmware, Home Assistant package, deployment, registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation; no write of any kind except that the one new control can ask the guarded reserve script
# (a closed allow-list of exactly one call) to write the owner's reserve helper, which the script and the reserve default suite already own and pin.
RPN1 = Entry(
    id="rpn1", pr="RPN1", commit="unmerged",
    added_files=_rpn1.ADDED_FILES,
    frozen_reverts=dict(_rpn1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after rpn1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _rpn1.README_REL: "b730b98ede5172a84b2f3f0e85366d8e5d3ca49f5e1cafdf400111ff668310a2",
        _rpn1.CONFIG_REL: "b69b5024e48b6e1ef01e72d6150ebf5c3737db87105209043e932a1d9e73dfe1",
        _rpn1.SRC_REL: "b75dcf4eb3301567caf6410687dd038e181228d5f9b443fbb642bcf1b9711e40",
        _rpn1.DIST_REL: "ea855c276fd4b81bf9e9f8a065f420ae774bde9287138797a9a3c1db626891dd",
    },
    # _pex.fingerprint(RPN1): hashes its parent rrs1's fingerprint and every declaration above
    fingerprint="e2ce2b6ad0f232b4583470abea1d8fc3ae902013f1358106f3cdd3b7063dfcc8",
    note="the Energy Actions card's reserve panel, opt-in (plan.reserve_panel): your reserve, the reserve the plan uses and what the inverter's floor registers read, in words that never say the inverter keeps the reserve, "
         "and one control that calls ONLY the guarded reserve set script (a closed allow-list of one call; the plan allow-list refuses it); a lowering needs a second, separate Confirm; the control is off, with the reason, "
         "when the script, your reserve or its range, the result text or the read-back cannot be read; ZERO firmware, Home Assistant package, deployment, registry data, Intelligence or ecco_core change, ZERO Modbus operation",
)
# wpc1 (work package WP5, integrated control: the Gentle nightly scheduler, the configured target and window, the display-only TOU defaults and the start-inhibit sync; offline, nothing installed;
# _wpc1_scope.py): made on rpn1 (this branch's last entry), so its parent is the entry before it in this tuple; the integrator re-links it behind the integrated tree's last entry and seals it again.
WPC1 = Entry(
    id="wpc1", pr="WPC1", commit="unmerged",
    reverts=dict(_wpc1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after wpc1
        HA_MANIFEST: "91d2727205c1652f5dd8bbd1b99d2d1473cf12bef6e8a857a95abe4c254be9fc",
    },
    added_files=_wpc1.ADDED_FILES,
    # _pex.fingerprint(WPC1): hashes its parent's fingerprint and every declaration above
    fingerprint="ac764921c1ac93adfb03deacc47c8ff74f3fc1c25129bfe9e0d7ba1cb6ef6726",
    note="the Gentle nightly scheduler and the configured target and window from the live TOU table, the effective target that is never above the configured one, the display-only TOU defaults "
         "(slot 1 = 100, slots 2 to 6 = 5: never written, never a recovery value, never an enforced minimum) and the start-inhibit sync that tells the dongle which start overrides run (restrictive only); "
         "the packages REQUEST only; ZERO firmware, Intelligence or ecco_core change, ZERO Modbus operation, no inverter register, slot target or dongle control written",
)
# wpc2 (work package WP5, the schedule gate: the recovery latch, other leases and the Dump power cap in front of the two scheduled starts; offline, nothing installed; _wpc2_scope.py): made on wpc1
# (this branch's last entry), so its parent is the entry before it in this tuple; the integrator re-links it behind the integrated tree's last entry and seals it again.
WPC2 = Entry(
    id="wpc2", pr="WPC2", commit="unmerged",
    reverts=dict(_wpc2.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after wpc2
        HA_MANIFEST: "015da066f4f0a2e09e5dac2374166c83fee7605967b688ec98de37a4cf146a94",
    },
    added_files=_wpc2.ADDED_FILES,
    # _pex.fingerprint(WPC2): hashes its parent's fingerprint and every declaration above
    fingerprint="f531848c690c3f99e1c034b966a43547057cb418dbbb01c5c5e0b2e316ac8645",
    note="the schedule gate: one restrictive layer in front of the scheduled Free Power and Dump to Grid starts (a set or unreadable recovery latch, another open lease, and for Dump a scheduled power above the "
         "cap of the owner's proven level and the firmware headroom turn the armed helper off); the two schedule packages and their suites are NOT edited; ZERO firmware, Intelligence or ecco_core change, "
         "ZERO Modbus operation, nothing is pressed, staged or written to the inverter or the dongle",
)
# sdp1 (SmartDeye parity, WP4: the legacy inventory package, the canonical parity telemetry and the InfluxDB include plan; read only, offline, nothing installed; _sdp1_scope.py): made on the export after rrb1
# (the newest entry of the v1 release-candidate base when it was written, so its parent is rrb1; the integrator re-links and seals it again in merge order if another entry merges first). ADDED: the legacy
# inventory package, the SmartDeye inventory tool, the package's simulator, the InfluxDB v1.4 options file and include plan, and the suites of all of them. CHAIN-PINNED edit: the deployment manifest (one
# stanza with its comment block). FROZEN edit: home-assistant/packages/ecco_canonical_telemetry.yaml gains ONE block at its end (forty-six alias template sensors: the SmartDeye parity telemetry); everything before
# it is the file as hd1 left it, byte for byte (sha256 pinned by home-assistant/tests/test_ecco_canonical_parity_telemetry.py). Measured, not declared: no delta, no op path; ZERO firmware, registry data,
# Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation; nothing here writes an inverter, a dongle, a TOU slot, a register or a helper (the two helpers of the inventory package are the owner's
# statement and a record line, written only by the owner or an approved package step).
SDP1 = Entry(
    id="sdp1", pr="SDP1", commit="unmerged",
    reverts=dict(_sdp1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after sdp1
        HA_MANIFEST: "a0f7fdbdd1f5f44312b06faf9a83381bcedcb05de8fb92c8c01aa839d6062a8d",
    },
    added_files=_sdp1.ADDED_FILES,
    frozen_reverts=dict(_sdp1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the canonical telemetry package after sdp1; as of pub0 it is its pub0 state (manifest result hash)
        _sdp1.CANONICAL_REL: "b67df0abcca0067436cd26034b97eb7b55dd64844b2386b4425489c427edd232",
    },
    # _pex.fingerprint(SDP1): hashes its parent rrb1's fingerprint and every declaration above
    fingerprint="1edfc8b84d1a4b58b903c30b1f0e2ca6cb17ff45aadae9e0a630fe9eb99a9bda",
    note="SmartDeye parity (read only): the stage inputs of the legacy-writer readiness (writers disabled, silent for 24 hours, integration absent, the owner's disconnected statement and the "
         "inventory record), the forty-six canonical parity sensors (battery, PV strings, grid, inverter, inverter output per phase, load port, generator port, fault and warning text, twelve energy counters) as aliases of raw dongle entities, a read-only "
         "SmartDeye inventory tool for Home Assistant exports and the InfluxDB include plan (v1.4 is v1.3 minus the six legacy helper includes; v1.3 stays the rollback); ZERO firmware, registry data, "
         "Intelligence or ecco_core change, ZERO Modbus operation, no service call",
)
# int1 (the coordinator's integration entry, part A of the v1 release candidate; _int1_scope.py): made after sdp1 (the last work-package entry merged), so its parent is sdp1. CHAIN-PINNED edit: the
# deployment manifest (the WP6 intent package stanza, the three WP7 card resources and the two WP7 generated dashboards: contract change requests WP6 section 4 and WP7 CCR-2). BANNED_FILES: the
# two GENERATED dashboards (home-assistant/dashboards/ecco_geek.yaml, ecco_production.yaml), which reuse the legacy Overview's cards byte for byte and so spell the same reserved fall-back ids as ecco_pro.yaml
# (WP7 CCR-3). FROZEN edits: the registry and Home Assistant suites whose exact allow-lists carry those holders, the esphome callers and the two Gentle recovery button ids (WP7 CCR-1, CCR-3; WP5 SV-003). ADDED: the scope module. Measured, not declared: no delta, no op path; ZERO firmware, registry data, Intelligence, ecco_core or VERSION.yaml byte; ZERO Modbus operation; nothing
# is installed. When another entry merges before it (WP1's, in part B) its fingerprint and manifest checkpoint are sealed again (the tool reseal2.py of the integration notes).
INT1 = Entry(
    id="int1", pr="INT1", commit="unmerged",
    reverts=dict(_int1.PINNED_REVERTERS),
    checkpoints={   # sha256 (LF) of the manifest after int1
        HA_MANIFEST: "3a84ddf66d549fa0fb822576aed1e8b469fff465bb6ff0ec0844f3a1291defc6",
    },
    banned_files=_int1.BANNED_FILES,
    added_files=_int1.ADDED_FILES,
    frozen_reverts=dict(_int1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen file after int1; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _int1.FPRE_REL: "ef199ab0796e7e7b082e158ff2c5b47b4cf410a11da35f73243976c5ca7d72f3",
        _int1.FRD_REL: "067415f4e8d54ba17a21285c705418616d3566d5d5c48b519427e9f557e69252",
        _int1.FPS_REL: "632ecff01099b3133c5fd950d26db1b8b394d53a191b9367e0e8f9a204cb9443",
        _int1.FSS_REL: "6d3ff19ba0e17282f6dd3a3e0dd69f282f0d3761b780df6c00da69d859faa063",
        _int1.FFP_REL: "0006dedb454814cf14971e5b9dd47feb98953c37f0ca02a685be9256937d01e1",
    },
    # _pex.fingerprint(INT1): hashes its parent sdp1's fingerprint and every declaration above
    fingerprint="02c8c1d763c4a5b0585b07660a3468d1da46bda8d4a14c48721d82dee0f5d7a7",
    note="the integration entry of part A: the deployment manifest stanzas of the Intent package, the status strip, Power Flow chart and Recovery panel cards and the Production and Geek dashboards, "
         "and the two generated dashboards declared as holders of the reserved fall-back words; ZERO firmware, registry data, Intelligence or ecco_core change, ZERO Modbus operation, nothing installed",
)
# r1fw1 (ECCO R1 firmware wiring, step D4a: the runtime that binds the pure cores of the firmware release R1 (F4, the safe-release gate, the Universal Recovery Manager, the protection-data trust,
# the start inhibits) into the firmware; _r1fw1_scope.py): made on the release-candidate branch dev/v1-wp1-firmware (base dev/v1-rc-base) after rrb1, the newest entry when it was built (its fingerprint is sealed
# after rrb1's and is sealed again if another entry merges first, and every later round of this work package that edits the firmware extends THIS entry's EDITS and recomputes its checkpoint,
# deltas and fingerprint in place). ADDED: eight headers (the contract constants, F4, the gate and the trust rules, the URM records, planner and machine, the small records and the runtime), their Python
# models, host harnesses and suites (registry/, not chain-pinned) and the scope module. CHAIN-PINNED edit: the firmware YAML (13 exact (before, after) hunks). The firmware gains ONE script, the pump `r1_pump`:
# twenty LITERAL single-register writes (230, 244, 256..261, 268..273, 274..279; F4's single-word clears of the Grid bit of 274..279 are four of its callers' decisions, the rest are the recovery
# manager's lowering and restore steps and the decrease-only step-down of 230) and four read shapes the firmware already uses; it holds its own ownership flag and never the shared write mutex. D4c adds the Gentle lease engine: the renamed END (FW-006) and END AND KEEP GRID STOPPED (FW-007), no re-tick by END, Force, Accept, undo, resume or the orphan restore (the owed stop is handed to the
# recovery manager), the safe-release gate at the Gentle restore and plan raises, the START inhibits in the Gentle START, terminate-in-place for a Gentle lease, the request acknowledgements. NOT YET WIRED
# (docs/dev/R1_WIRING.md): the Profile V2 Review and Save flow, terminate-in-place and the gate at the Free Power and Dump raise paths, the reboot policy. NOT INSTALLED, never armed, not for flashing
# without the owner's separate authorisation.
R1FW1 = Entry(
    id="r1fw1", pr="R1FW1", commit="unmerged",
    reverts={FIRMWARE: _r1fw1.pre_r1fw1_firmware, CAPABILITIES: _r1fw1.pre_r1fw1_capabilities},
    checkpoints={FIRMWARE: _r1fw1.NEW_FW_SHA, CAPABILITIES: _r1fw1.NEW_CAPS_SHA},
    frozen_reverts=dict(_r1fw1.FROZEN_REVERTERS),   # one FROZEN suite (the Z4b allowlist of the failback shadow evaluator suite names the R1 live compare as a reader of four poll-cache words)
    frozen_checkpoints={_r1fw1.FBS_EVALUATOR_REL: _r1fw1.FBS_EVALUATOR_NEW_SHA, _r1fw1.SUP_OBSERVE_REL: _r1fw1.SUP_OBSERVE_NEW_SHA, _r1fw1.FHC_REL: _r1fw1.FHC_NEW_SHA, _r1fw1.FRD_REL: _r1fw1.FRD_NEW_SHA, _r1fw1.FSS_REL: _r1fw1.FSS_NEW_SHA},
    deltas={"scripts": 5, "globals": 18, "api_actions": 3, "intervals": 1, "sensors": 18, "binary_sensors": 13, "text_sensors": 24, "switches": 1, "buttons": 2, "commit_record": 10, "load_record_status": 9, "modbus_writes": 20, "modbus_reads": 4, "includes": 8},
    op_paths_changed=frozenset({"r1_pump", "gentle_charge_force_restore", "gentle_charge_accept_current_state"}),
    includes_added=("include/ecco_r1_contract.h", "include/ecco_f4.h", "include/ecco_safe_release.h", "include/ecco_urm_records.h", "include/ecco_urm_plan.h", "include/ecco_urm.h",
                    "include/ecco_r1_small.h", "include/ecco_r1_runtime.h"),
    banned_fw_added=17,
    added_files=_r1fw1.ADDED_FILES,
    tags_declared=frozenset({"ecco_fallback_profile_v2", "ecco_failback_state_v2", "ecco_gentle_lease_v2", "ecco_inhibit_v1", "ecco_recovery_ring_v2", "ecco_urm_settings_v1", "ecco_planned_stop_v1"}),
    # _pex.fingerprint(R1FW1): hashes its parent rrb1's fingerprint and every declaration above
    fingerprint="26eb91787ec8d9cab072b70755cbca707f92166e01934b25862cef45fefaafa0",
    note="ECCO R1 firmware wiring D4a (offline, not installed): the runtime binds F4 (STOP GRID CHARGING), the Universal Recovery Manager (PROTECT_ONLY first release), the safe-release gate, the "
         "protection-data trust (a stale, implausible or frozen CT acts at once, independent of the 300 s dead-man) and the start inhibits into the firmware: 55 template entities, one switch, one button, "
         "three API actions, two pump-driven scripts, one 1 s tick; D4c: the renamed and safe END, no re-tick, the gate at the Gentle raise sites, the START inhibits in the Gentle START, terminate-in-place for "
         "Gentle; D4j: the Profile V2 sidecar of the V1 Review and Save flow (script r1_profile_v2_sync, tag ecco_fallback_profile_v2, the live compare); the Free Power and Dump paths and the reboot policy are NOT YET wired; ZERO registry data or Intelligence change here",
)
# int2 (the coordinator's integration entry, part B of the v1 release candidate; _int2_scope.py): made after r1fw1 (the firmware work package merged last), so its parent is r1fw1. CHAIN-PINNED edit: the
# firmware YAML gains ONE read-only template sensor (WP2 CCR-WP2-1, the minimum latched at the lease START; delta sensors +1) and the capability record lists it. FROZEN edits: the
# two registry suites whose exact lists the merge made stale (FW-043 as a firmware entity Home Assistant reads: test_fallback_ha_contract.py check [4]; the schedule gate as a declared third writer of
# the two schedule result helpers: test_failback_shadow_evaluator.py Z11 clause (vii)); nothing is weakened (new checks and controls added). ADDED: the scope module. Measured, not declared: no
# op path; ZERO registry data, Intelligence or ecco_core change, ZERO Modbus operation, nothing is installed.
INT2 = Entry(
    id="int2", pr="INT2", commit="unmerged",
    reverts=dict(_int2.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "6bf67a030f669765615b7096c449b7207e02b8da27b8b8e2d1019cccffe882ea", CAPABILITIES: "605d1f9e42cbc6fe4797b7e27602f8e0bba1feb7aa9a957fd194b67a747c8b4c"},   # sha256 (LF) of the firmware YAML and of the capability record after int2
    deltas={"sensors": 1},
    added_files=_int2.ADDED_FILES,
    frozen_reverts=dict(_int2.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen file after int2; as of pub0 each is its pub0 state (manifest result / enrolled hash)
        _int2.FHC_REL: "e66772a16bc7fd5d3e8d5812ba1af5e66caa94e2ec996b490d07712033e0125d",
        _int2.FBS_REL: "44afe7902d606237b98235e9d766a446cf6a0ecd89d88842c5bec6a9646373ff",
    },
    # _pex.fingerprint(INT2): hashes its parent r1fw1's fingerprint and every declaration above
    fingerprint="1bbd3cbc7f1931aa7014acf13a8645ef8df4caccc900a4356407313cee1b4ab0",
    note="the integration entry of part B: the merge of the firmware work package; two frozen registry suites gain the exact declarations the merge needs (FW-043 as a firmware entity that Home "
         "Assistant reads; the schedule gate as the third declared writer of the schedule result helpers); the firmware gains one read-only sensor (the minimum latched at the lease START, WP2 CCR-WP2-1); "
         "ZERO registry data, Intelligence or ecco_core change, ZERO Modbus operation, nothing installed",
)
# fixfw1 (the release-candidate review fixes of the firmware lane, round 1; _fixfw1_scope.py): made after int2, so its parent is int2. CHAIN-PINNED edit: the firmware YAML only (no global, script, sensor,
# interval, durable commit or Modbus operation is added or removed: the deltas are empty). WS-01 (BLOCKER): the six TOU editor apply scripts and both register 244 scripts refuse under the R1 recovery latch,
# a pending F4, an owed planned stop and an open recovery record; F-01 / WS-04: the Free Power START check is sized to the overlay; WS-06: the Force restore gate's live register 230; F-08 / RN-03: a reviewed
# profile candidate is not saveable while a lease, an owed stop or the latch exists; F-14: a verified Profile V2 commit clears DURABLE_LOST; F-06: the pump binds every Modbus reply to its operation.
FIXFW1 = Entry(
    id="fixfw1", pr="FIXFW1", commit="unmerged",
    reverts=dict(_fixfw1.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "a92d48ee7496a1677ba12d43075f955ecf135dafd0612ad63980abff3a99f0e8"},   # sha256 (LF) of the firmware YAML after fixfw1
    deltas={},
    added_files=_fixfw1.ADDED_FILES,
    frozen_reverts=dict(_fixfw1.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(FIXFW1): hashes its parent int2's fingerprint and every declaration above
    fingerprint="88ff83da1c5594f513c1936bb4b5db135a5d999de6092768ac911251680ac01d",
    note="the release-candidate review fixes of the firmware lane (round 1): the TOU editor and the register 244 harness refuse under the R1 latch (WS-01), the Free Power START is sized to the overlay (F-01), "
         "a reviewed candidate is not saveable under a lease or latch (F-08), DURABLE_LOST clears on a verified re-save (F-14), the pump binds every reply to its operation (F-06); no entity, global, script or "
         "Modbus operation is added; ZERO registry data, Intelligence or ecco_core change, nothing installed",
)
# fixfw2 (the release-candidate fixes of the firmware lane, round 2; _fixfw2_scope.py): made after fixfw1, so its parent is fixfw1. CHAIN-PINNED edit: the firmware YAML only. (a) Owner direction 5: the Free Power START
# runs at the largest power that fits the import headroom instead of being refused (the commit follows the power the check granted); (b) WS-02 / owner direction 6: an apply of the TOU editor that would start or raise
# grid charging on a slot that runs now passes the safe-release gate and starts the 10 minute watch, or is refused with an owner text, and the register 244 apply is refused while a Grid charge slot runs; (c) HA-05, the
# firmware half: the Gentle START counts the native charge that already runs. No global, script, sensor, interval or Modbus operation is added: the deltas are measured by the seal helper.
FIXFW2 = Entry(
    id="fixfw2", pr="FIXFW2", commit="unmerged",
    reverts=dict(_fixfw2.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "de56fc6c8473275fee672dd8982fd8924f505b7f173de2a5f13713c4240ec6ac"},   # sha256 (LF) of the firmware YAML after fixfw2
    deltas={"commit_record": 1},
    added_files=_fixfw2.ADDED_FILES,
    frozen_reverts=dict(_fixfw2.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(FIXFW2): hashes its parent fixfw1's fingerprint and every declaration above
    fingerprint="80bf92c8e5b292d8017315aec3e6205aadcc9be1ea6441b97e8954f415aa9130",
    note="the release-candidate fixes of the firmware lane (round 2): the Free Power START runs at the largest power that fits the import headroom (owner direction 5), the TOU editor is guarded like a guarded start "
         "for a change that would start or raise grid charging on a running slot and the register 244 apply is refused while a Grid charge slot runs (WS-02, owner direction 6), the Gentle START counts the native "
         "charge that already runs (HA-05, firmware half); ZERO registry data, Intelligence or ecco_core change, nothing installed",
)
# ui3 (the dashboard phase 2 of the v1 release candidate, lane UI3; _ui3_scope.py): made after fixfw1 on its lane; re-linked behind fixfw2 at the part E integration, so its parent is fixfw2. CHAIN-PINNED edit: the HA deployment manifest only (the
# dashboards comment now describes the seven Production views and the registration path, and five frontend_assets entries register the new card bundles: scene shell, Charging, Exporting,
# Controls, Strategy; resource registration stays manual); FROZEN edit: test_fallback_recovery_dashboard.py (the generated Production dashboard leaves its declared token holders). No global, script, sensor, interval, durable commit or Modbus operation is touched: the deltas are empty. ZERO registry data,
# Intelligence or ecco_core change; nothing is installed.
UI3 = Entry(
    id="ui3", pr="UI3", commit="unmerged",
    reverts=dict(_ui3.PINNED_REVERTERS),
    checkpoints={HA_MANIFEST: "ba98865aaa16b4858da5b13c0629becb6f57ed272247cb1dc29d49b171d062c4"},   # sha256 (LF) of the manifest after ui3
    deltas={},
    added_files=_ui3.ADDED_FILES,
    frozen_reverts=dict(_ui3.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen suite after ui3
        _ui3.FRD_REL: "b15c85646e888838e32aff953e23b5b83a7bc078418db0c8e341598443ba4943",
        _ui3.FPS_REL: "4180a959c5e0b1822f0d98df949c8b34f84b652f1019614619aaf8e178cf1e2f",
        _ui3.FSS_REL: "6bf8de00472106ad696813914bd7acac324138a8e85e0ea649b28b4aa447f929",
    },
    # _pex.fingerprint(UI3): hashes its parent fixfw2's fingerprint and every declaration above
    fingerprint="7ed54d9526ce8ac48b2917ceb4b17f5f755528faded12911bc6fda3cd2e7bb5e",
    note="the dashboard phase 2 of the release candidate (offline, not installed): the HA manifest registers the scene shell, the Charging, Exporting, Controls and Strategy card bundles and describes "
         "the seven Production views; no entity, global, script or Modbus operation is added; ZERO registry data, Intelligence or ecco_core change, nothing installed",
)
# fixfw4 (the firmware lane, round 4; _fixfw4_scope.py): made after fixfw3 on its lane; appended at the end of the merged chain, so its parent is fixfw3. CHAIN-PINNED edit: the firmware YAML only.
# fixfw3 (the release-candidate fixes of the firmware lane, round 3; _fixfw3_scope.py): made after fixfw2 and ui3 on their lanes; appended at the end of the merged chain, so its parent is ui3. CHAIN-PINNED edit: the firmware YAML only.
# Coordinator decision D4 of 15 Dec 2026 (owner direction 6): the MANUAL Sync Inverter Clock is not an unguarded route to grid charging: a manual sync that would make a Grid charge slot run (or start within 5 minutes) that is not
# running now is refused (the button's admission and the 1 s tick's dispatch of a queued retry of a manual correction ask ecco_r1::r1_sync_hold; the owner text is in Last Correction Result, one event line is logged); the RTC read
# reports every valid read of the inverter clock to the runtime. The AUTOMATIC corrector is not changed. No global, script, sensor, interval, durable commit or Modbus operation is added or removed: the deltas are empty.
FIXFW3 = Entry(
    id="fixfw3", pr="FIXFW3", commit="unmerged",
    reverts=dict(_fixfw3.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "0dcaf657b12cfdbb084fa628795e2c62624b2e3dc4933b9c93d61cb52fcaa529"},   # sha256 (LF) of the firmware YAML after fixfw3
    deltas={},
    added_files=_fixfw3.ADDED_FILES,
    frozen_reverts=dict(_fixfw3.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(FIXFW3): hashes its parent ui3's fingerprint and every declaration above
    fingerprint="472f9260441dd03c712f4909ac3c1ef05a9d87c2a7066fe96d1205b14c6356f2",
    note="the release-candidate fixes of the firmware lane (round 3): the MANUAL Sync Inverter Clock is refused when the new time would make a Grid charge slot run (or start within 5 minutes) that is not running now (decision D4, "
         "owner direction 6); the AUTOMATIC clock corrector is unchanged; the RTC read reports the offset of the inverter clock to the runtime; no entity, global, script or Modbus operation is added; ZERO registry data, "
         "Intelligence or ecco_core change, nothing installed",
)
FIXFW4 = Entry(
    id="fixfw4", pr="FIXFW4", commit="unmerged",
    reverts=dict(_fixfw4.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "cb7d04d4f36a7d50b66b237d01d7675c0e43dc669cb8f9dc8f7ec5178dcdd01b"},   # sha256 (LF) of the firmware YAML after fixfw4
    deltas={},
    added_files=_fixfw4.ADDED_FILES,
    frozen_reverts=dict(_fixfw4.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(FIXFW4): hashes its parent fixfw3's fingerprint and every declaration above
    fingerprint="e080cc5566aba5f16cd94077dc78232b6109cb13891df3b506e2797e928fd0b9",
    note="the firmware lane, round 4 (the independent verification findings of 15 Dec 2026): the 1 s tick states the battery discharge, the poll counter and the inverter-clock view; the boot fills the profile facts before the runtime "
         "boots; the six editor applies pass the staged mode bits to the guard; the safety census reads the R1 runtime (Safe To Flash and the gated Restart); a comment of the register 244 retire; no entity, global, script or Modbus "
         "operation is added; registry data changed only by the removal of the never-emitted readiness token FIRMWARE_IDENTITY; nothing installed",
)
# uifix (the dashboard fix lane of the v1 release candidate, round 3; _uifix_scope.py): made after ui3 on its lane; re-linked behind fixfw4 at the part F integration, so its parent is fixfw4. FROZEN edit (PEX): home-assistant/dashboards/ecco_pro.yaml, the installed Overview: ONE card, the Grid Status button-card, which
# read any state other than "on" of the grid-connection flag as an outage and so showed a false GRID OUTAGE when the flag was unavailable or unknown (owner direction 1 of 14 Dec 2026, isolated Home Assistant finding D2-28); it now says GRID STATUS UNKNOWN in
# amber for such a reading and GRID OUTAGE only for an exact "off". The rest of the file is byte-identical. Deploying a changed Overview is a separate, gated deployment (nothing is installed). No chain-pinned artifact, global, script, sensor, interval,
# durable commit or Modbus operation is touched: the deltas are empty. ZERO registry data, Intelligence or ecco_core change.
UIFIX = Entry(
    id="uifix", pr="UIFIX", commit="unmerged",
    added_files=_uifix.ADDED_FILES,
    frozen_reverts=dict(_uifix.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of the file after uifix
        _uifix.DASHBOARD_REL: "cca3080a8f57267ab52c5337a9871f2d9f95ceb2ee4b7a113ac28c6e7d31ceb8",
    },
    # _pex.fingerprint(UIFIX): hashes its parent fixfw4's fingerprint and every declaration above
    fingerprint="4ffe759bae157bead5b85da904f0f4a3c2f3ac7b2d9b97b8788da6fabcb9f6dd",
    note="the installed Overview's Grid Status card says GRID STATUS UNKNOWN (amber) for an unavailable or unknown grid-connection reading and GRID OUTAGE only for an exact off (owner direction 1, 14 Dec 2026; "
         "finding D2-28); display configuration only: ZERO firmware, Home Assistant package, deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation, nothing installed",
)
# ui4 (the dashboard phone-height lane of the v1 release candidate, round 4; _ui4_scope.py): made after uifix, so its parent is uifix. CHAIN-PINNED edit: the HA deployment manifest only (one frontend_assets entry registers the Fold card,
# frontend/ecco-fold-card/ecco-fold-card.js, a single dependency-free ES module with no build step that folds the READ-ONLY legacy display tiles of the Production dashboard behind one heading each; resource registration stays manual;
# the dashboards comment names it). No global, script, sensor, interval, durable commit or Modbus operation is touched: the deltas are empty. ZERO registry data, Intelligence or ecco_core change; nothing is installed.
UI4 = Entry(
    id="ui4", pr="UI4", commit="unmerged",
    reverts=dict(_ui4.PINNED_REVERTERS),
    checkpoints={HA_MANIFEST: "9e6f077d39c7cb2f4512efca0c71614c05db9cf8e517b43cd7145ad25c455810"},   # sha256 (LF) of the manifest after ui4
    deltas={},
    added_files=_ui4.ADDED_FILES,
    # _pex.fingerprint(UI4): hashes its parent uifix's fingerprint and every declaration above
    fingerprint="047c28a9fc6ae3d708db20e3137cad8164a4949de4d41678ea1d698f3cfd5b23",
    note="the Fold card (offline, not installed): the HA manifest registers frontend/ecco-fold-card, which folds the read-only legacy display tiles of the Production dashboard behind one heading each "
         "(a tile with any control is never folded); display only: ZERO firmware, Home Assistant package, registry, Intelligence or ecco_core change, ZERO Modbus operation, nothing installed",
)
# fixfw5 (the firmware lane, round 5, the part G review findings; _fixfw5_scope.py): made on its lane from dev/v1-rc 9a8ef71; appended at the end of the merged chain, so its parent is ui4. CHAIN-PINNED edit: the firmware YAML only (the
# recovery-state sentence of the seven apply scripts, the frozen rule of the battery reading, the shared slot model and the discharge rule of the restores, the words of the armed Restart override). No global, script, sensor, interval,
# durable commit or Modbus operation is added or removed (measured by the seal helper). The headers, the models, the harness and the registry tests are not chain-pinned. Nothing installed; ZERO Modbus operation.
FIXFW5 = Entry(
    id="fixfw5", pr="FIXFW5", commit="unmerged",
    reverts=dict(_fixfw5.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "cdfb5dbaf97e312da9eb895b28298d3e46eedf41071a6019c4a71e671e547d4a"},   # sha256 (LF) of the firmware YAML after fixfw5
    deltas={},
    added_files=_fixfw5.ADDED_FILES,
    frozen_reverts=dict(_fixfw5.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(FIXFW5): hashes its parent ui4's fingerprint and every declaration above
    fingerprint="9caad345dfc5cd0c0a34182fb63d653d7245ba31f4c80aaf9bd008a98370a9d2",
    note="the firmware lane, round 5 (the part G review findings of 15 Dec 2026): the recovery-state sentence of the six TOU applies and the register 244 apply fits the 119 characters the editor keeps; the battery reading of the 1 s tick is "
         "not known while register 190 is frozen; the restores state the seconds and the inverter-clock view of the shared slot model and the Dump end counts the discharge; the armed Restart override says what a restart loses; "
         "no global, script, sensor, interval, durable commit or Modbus operation is added or removed; nothing installed",
)
# fixfw6 (the firmware lane, round 6, the part H review findings; _fixfw6_scope.py): made on its lane from dev/v1-rc 4515eb5; appended at the end of the merged chain, so its parent is fixfw5. CHAIN-PINNED edit: the firmware YAML only (the
# recovery-state sentence of the seven apply scripts, the staged Generator source bit that the six apply scripts pass to the editor guard, the Dump restore held only for the unknown battery reading, the words of the armed Restart
# override). One RAM global is added (r1_dump_raise_held); no script, sensor, interval, durable commit or Modbus operation is added or removed (measured by the seal helper). The headers, the models, the harness and the registry
# tests are not chain-pinned. Nothing installed; ZERO Modbus operation.
FIXFW6 = Entry(
    id="fixfw6", pr="FIXFW6", commit="unmerged",
    reverts=dict(_fixfw6.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "45d1468d7558f25f79c87c391b7350382665ed2ea9e5a0086c44f4d18174523f"},   # sha256 (LF) of the firmware YAML after fixfw6
    deltas={"globals": 1},
    added_files=_fixfw6.ADDED_FILES,
    frozen_reverts=dict(_fixfw6.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(FIXFW6): hashes its parent fixfw5's fingerprint and every declaration above
    fingerprint="a1e36781910990c9418dc7f08ae913974aa627f0cbc87eccbee7bdf585f9304c",
    note="the firmware lane, round 6 (the part H review findings of 16 Dec 2026): the recovery-state sentence of the six TOU applies and the register 244 apply is true in the latch state and in the owed-stop state; the six applies pass the "
         "staged Generator source bit to the editor guard; the Dump restore held only for the unknown battery reading restores register 244 and contains the powers; the armed Restart override does not repeat the clause; "
         "one RAM global is added; no script, sensor, interval, durable commit or Modbus operation is added or removed; nothing installed",
)
# fixfw7 (the firmware lane, round 7, the part I review findings; _fixfw7_scope.py): made on its lane from dev/v1-rc e58d858; appended at the end of the merged chain, so its parent is fixfw6. CHAIN-PINNED edit: the firmware YAML only (the
# partial Dump restore says "register 244 is restored" only when it is true and decides no FOREIGN value while its raise is held for the unknown battery reading; the read of the inverter clock states the dongle's UTC offset and the 1 s tick
# asks the view with it). No global, script, sensor, interval, durable commit or Modbus operation is added or removed (measured by the seal helper). The headers, the models, the harness and the registry tests are not chain-pinned.
# Nothing installed; ZERO Modbus operation.
FIXFW7 = Entry(
    id="fixfw7", pr="FIXFW7", commit="unmerged",
    reverts=dict(_fixfw7.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "3a649cb903c793a9f8cb0725fbfab42ec3f4f0151837498bcab0417bef29d63c"},   # sha256 (LF) of the firmware YAML after fixfw7
    deltas={},
    added_files=_fixfw7.ADDED_FILES,
    frozen_reverts=dict(_fixfw7.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(FIXFW7): hashes its parent fixfw6's fingerprint and every declaration above
    fingerprint="f48446b96beafabbe15d0be0922abf8e610c48e9a6d98a16267abf5c4e2d2768",
    note="the firmware lane, round 7 (the part I review findings of 16 Dec 2026): the partial Dump restore says register 244 is restored only when it is true and decides no FOREIGN value while its raise is held for the unknown battery "
         "reading; the read of the inverter clock states the UTC offset of the dongle's clock and the 1 s tick asks the view with it; no global, script, sensor, interval, durable commit or Modbus operation is added or removed; nothing installed",
)
# fixfw8 (the firmware lane, round 8, the part J review finding V3-02; _fixfw8_scope.py): made on its lane from dev/v1-rc bb0a4f34; appended at the end of the merged chain, so its parent is fixfw7. CHAIN-PINNED edit: the firmware YAML only (the
# partial Dump restore says "register 244 is restored (no export)" only when the owner's original register 244 is not Allow Export; with an original of 0 it says that register 244 is back at the original Allow Export setting). No global,
# script, sensor, interval, durable commit or Modbus operation is added or removed (measured by the seal helper). The headers (FW8-01: the battery's discharge is not counted for a tickable slot only on the slot times of the fresh read), the
# models, the harness and the registry tests are not chain-pinned. Nothing installed; ZERO Modbus operation.
FIXFW8 = Entry(
    id="fixfw8", pr="FIXFW8", commit="unmerged",
    reverts=dict(_fixfw8.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "efd904655bf255ec11f97b032b51458bcc2ef1afc4bd7181ca77e9b5e71fe4ac"},   # sha256 (LF) of the firmware YAML after fixfw8
    deltas={},
    added_files=_fixfw8.ADDED_FILES,
    frozen_reverts=dict(_fixfw8.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(FIXFW8): hashes its parent fixfw7's fingerprint and every declaration above
    fingerprint="920443a9885b68a9c9e50b83842a9a95d034c99d4244a74d02d78b529ffe0b09",
    note="the firmware lane, round 8 (the part J review finding V3-02 of 17 Dec 2026): the partial Dump restore says register 244 is restored (no export) only when the owner's original register 244 is not Allow Export, and says it is back at the "
         "original Allow Export setting otherwise; no global, script, sensor, interval, durable commit or Modbus operation is added or removed; nothing installed",
)
# ha7 (the dashboard lane of the owner's final dashboard decisions of 16 Dec 2026, round 1; _ha7_scope.py): made on its lane from dev/v1-rc bb0a4f34; appended at the end of the merged chain, so its parent is fixfw8 (re-linked from fixfw7 when the integrator merged dev/v1-fw8 first). CHAIN-PINNED edit: the HA deployment
# manifest only (one frontend_assets entry registers the Phone Fold card, frontend/ecco-phone-fold-card, a card that hosts the weather card and the forecast dampening tile of the Production Intelligence view and folds them behind one heading
# on a phone; resource registration stays manual; the dashboards comment says eight views, names the card and says that the Production file needs one host preservation policy entry for its eighth view, Real House). No global, script, sensor,
# interval, durable commit or Modbus operation is touched: the deltas are empty. ZERO registry data, Intelligence or ecco_core change; nothing is installed.
HA7 = Entry(
    id="ha7", pr="HA7", commit="unmerged",
    reverts=dict(_ha7.PINNED_REVERTERS),
    checkpoints={HA_MANIFEST: "846412f0dc00bf2277d1b8d2ecb26fa4b736b8fb727ddb95cd27dae756743bad"},   # sha256 (LF) of the manifest after ha7
    deltas={},
    added_files=_ha7.ADDED_FILES,
    # _pex.fingerprint(HA7): hashes its parent fixfw8's fingerprint and every declaration above
    fingerprint="03f7d3fca246802b1a8c8fdbfa7efca3d395fe6af6104a4bb783532bd5e0202f",
    note="the Phone Fold card (offline, not installed) and the eighth Production view: the HA manifest registers frontend/ecco-phone-fold-card, which hosts the weather card and the forecast dampening tile behind one phone heading; "
         "the dashboards comment says eight views (Real House) and one more preservation policy entry; display only: ZERO firmware, Home Assistant package, registry, Intelligence or ecco_core change, ZERO Modbus operation, nothing installed",
)
# lnk1 (the inverter link flag, FW-075; _lnk1_scope.py): made on its own worktree from the v1 merge commit 217e4d92; appended at the end of the chain, so its parent is ha7. CHAIN-PINNED edit: the firmware YAML only (the success of the legacy
# telemetry read reports a Modbus answer to the runtime through r1_legacy_modbus_ok, so ecco_inverter_link_ok means "a Modbus answer within 30 s" while the legacy side, not the R1 pump, is on the bus). The runtime header (the I/O result counts
# only the operations that went over the bus, not the durable commits), the harness, the wiring suite and the simulator are not chain-pinned. No global, script, sensor, interval, durable commit or Modbus operation is added or removed
# (measured by the seal helper). Nothing installed; ZERO Modbus operation.
LNK1 = Entry(
    id="lnk1", pr="LNK1", commit="unmerged",
    reverts=dict(_lnk1.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "03139a08c110a30cc21cbcba2e7e0a903a13e2f8beb5055d76bf456f95acefe7"},   # sha256 (LF) of the firmware YAML after lnk1
    deltas={},
    added_files=_lnk1.ADDED_FILES,
    frozen_reverts=dict(_lnk1.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(LNK1): hashes its parent ha7's fingerprint and every declaration above
    fingerprint="cd7aa9432d3353f7e8ca841518f7c9df931de962137b0fdd7412061cae6c316e",
    note="the inverter link flag (FW-075): the success of the legacy telemetry read reports a Modbus answer, so the flag means a Modbus answer within 30 s; durable commits no longer count as answers (runtime header); "
         "no global, script, sensor, interval, durable commit or Modbus operation is added or removed; nothing installed",
)
# ui5e (ui5 lane E: the ECCO tariff layer reads the Octopus day events honestly; the 20 second DISPLAY hold of the profile-mismatch flicker; _ui5e_scope.py): made on its own worktree from the PR 90 branch d7dec753; appended at the end of
# the chain, so its parent is lnk1 (when another entry merges first, this entry's fingerprint must be sealed again: registry/tests/_pex.py `sealed`). FOUR FROZEN edits (PEX): the core package home-assistant/packages/ecco_pro.yaml (the 21
# tariff entities move to one STATE-BASED block with the same names, units and unique ids plus two new ones; coverage is contiguous from local midnight to local midnight, a partly published day prices nothing; the trigger block also renders at a
# template reload), the fallback status package (six display-hold entities) and test_ecco_fallback_packages.py and test_ecco_shadow_check_ux.py (the two locked unique-id lists name the six). ADDED: the two new suites and the scope module. ZERO chain-pinned edit, ZERO firmware,
# dashboard, deployment, registry data, Intelligence or ecco_core byte; ZERO Modbus operation; no write of any kind; nothing is installed (a template reload is a separate owner step).
UI5E = Entry(
    id="ui5e", pr="UI5E", commit="unmerged",
    added_files=_ui5e.ADDED_FILES,
    frozen_reverts=dict(_ui5e.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each file after ui5e; before it, lnk1's declared state (as of pub0 for the files no earlier entry edited)
        _ui5e.PACKAGE_REL: "7a77eb8b075ab05f9194b5e642ccbfffef290718728baff4bd6087a78c623c6c",
        _ui5e.STATUS_REL: "e148c93b5326fc3e01de7ff1e8cff918b0b175cf8441b192b3c8acd37cd7d727",
        _ui5e.FBTEST_REL: "4055900e9fd8321948444f3b3502e992eac33cf9e7310427d63fb1dc2bbeb1b8",
        _ui5e.SHTEST_REL: "0cc48e693b50487e74550e7ba258e89df65b29e3887d423423a9902ed0e1a351",
    },
    # _pex.fingerprint(UI5E): hashes its parent lnk1's fingerprint and every declaration above
    fingerprint="6ebc9054723a50e5f3706c3d3080c6ae68d55b0164ad5b82cfb44bfdba05ae2a",
    note="the ECCO tariff layer reads the Octopus day events: state-based entities (no five-minute wait after a start or reload), next rate / today's cheapest and dearest / band derived from the events, a day is full only when contiguous from one "
         "local midnight to the next (23, 24 or 25 hours), a partly published day prices nothing and an unreadable list is unavailable, never 0 slots; sensor.ecco_import_rates_ahead is the price contract of the Gentle charge cost (published "
         "slots; a labelled estimate from today's same hours only when today is complete, the tariff code is the same and the days are equally long); six display-hold entities hide the 5 s profile-mismatch flicker for at most 20 s; "
         "Home Assistant only: ZERO firmware, dashboard, deployment, registry, Intelligence or ecco_core change, ZERO Modbus operation, no inverter or dongle write, nothing installed",
)
# sup1 (the incoming supply limit in AMPS, ONE persisted owner setting on the dongle; _sup1_scope.py): made on its own worktree from the PR 91 merge c4cf44ed; appended at the end of the chain, so its parent is ui5e. CHAIN-PINNED edit: the firmware YAML only
# (persisted global supply_limit_a, factory 63 A, with its integrity value supply_limit_check written last, the Dump limits pattern; RAM globals supply_cap_w, supply_limit_valid and supply_limit_arm_ms; the validator at the top of r1_boot; the number Supply Limit,
# the switch Supply Limit Write Enable (60 s arm, one change per arm, ALWAYS_OFF at boot), the text sensor Supply Limit Status and the sensor Supply Import Cap W; the arm expiry in the existing 5 s interval; the live cap applied with min() at the lease latch of
# the 1 s tick facts, at the boot restore, at the plan ingest (an import ceiling above the cap is refused, never clamped) and at the START latch). The pure headers, their Python mirrors, the simulator and the tests are not chain-pinned. At the factory value the
# cap is 11000 W, exactly the old limit. TWO frozen test edits (PEX): the persisted-globals pins of test_failback_shadow_evaluator.py (Z6) and test_supervision_heartbeat_observe_only.py name the two new persisted globals. No script, interval, durable commit or Modbus operation is added or removed (measured by the seal helper). Nothing installed; ZERO Modbus operation.
SUP1 = Entry(
    id="sup1", pr="SUP1", commit="unmerged",
    reverts=dict(_sup1.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "ed881ac6a62cf6e4a8fe1cee6c77f2daf49da693be55e46402fd74b1f26dd9e6"},   # sha256 (LF) of the firmware YAML after sup1
    deltas={"globals": 5, "numbers": 1, "switches": 1, "text_sensors": 1, "sensors": 1, "substitutions": 2},
    subst_added={"ecco_supply_limit_arm_window_ms": "60000", "ecco_supply_limit_default_check": "63012534"},
    added_files=_sup1.ADDED_FILES,
    frozen_reverts=dict(_sup1.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen test after sup1 (the persisted-globals pins)
        _sup1.EVALTEST_REL: "5eaeeb94d2f6ce0126ec8beb5d349119f6204360a9c914bf0116f0c5c5828693",
        _sup1.SUPTEST_REL: "321d9d6bf1c45a27360f508fa604703cc9b2660e52663ad4474f3262bc2996c4",
    },
    # _pex.fingerprint(SUP1): hashes its parent ui5e's fingerprint and every declaration above
    fingerprint="08c56b2ebb40776fee4d7720bca74719ef760116212826a70077c6b5024d1e16",
    note="the incoming supply limit in amps: one persisted owner setting (factory 63 A, 25 to 100 A) with an integrity value, a 60 s write enable, a status text and a cap sensor; the live cap bounds the import ceiling "
         "(63 A gives the unchanged 11000 W; the default operating ceiling stays 11000 W); the recovery code, the F4 stop and the contract string are unchanged; no script, interval, durable commit or Modbus operation is added or removed; nothing installed",
)
# rmp23 (the ramp-up integration wave of 23 Dec 2026: the six reviewed lane branches ha-fixes, timed-sessions, session-cards, charging-card, strategy-card and solar-skill merged on public main e5367727; _rmp23_scope.py): appended at the end
# of the chain, so its parent is sup1. CHAIN-PINNED edit: deployment/ha-manifest.yaml only (one stanza for the new read-only package ecco_session_outcome_alerts.yaml, and the schedule gate's comment names the third figure of the Dump power
# cap). FIVE FROZEN edits (PEX): the Dump to Grid schedule package (two firmware-inhibit retries, the slot target arm check), the Free Power schedule package (three brief firmware refusals retried), the profile actions package (a whole-number event
# number such as 1.0 for Re-activate and Accept) test_ecco_dump_to_grid_schedule_package.py (the checks for the Dump retry text and the slot target check) and test_failback_shadow_evaluator.py (its Z11 proof declares a second class of read-only readers of the schedule result helpers); every edit is the lane's own reviewed edit and only ever refuses more, retries a brief
# refusal inside the same 10 minute limit or says it in plainer words. ADDED: the package ecco_session_outcome_alerts.yaml and its suite, the PV skill gate documents, tests and tool, the Exporting card limits module and the scope module. ZERO firmware,
# registry data, ecco_core, Modbus operation or write of any kind; nothing is installed.
RMP23 = Entry(
    id="rmp23", pr="RMP23", commit="unmerged",
    reverts=dict(_rmp23.PINNED_REVERTERS),
    checkpoints={HA_MANIFEST: "0bdc320fc1842e020bfb2cc5f04be6dd18a34d87f7f979daf9f8346dd10fae9c"},   # sha256 (LF) of the manifest after rmp23
    deltas={},
    added_files=_rmp23.ADDED_FILES,
    frozen_reverts=dict(_rmp23.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen file after rmp23; before it, sup1's declared state (as of its own last edit for the files no later entry edited)
        _rmp23.DUMP_REL: "234d3ebe2e5f4b767179d821df054fa7842f7f02257491543e447e8665446b5e",
        _rmp23.FREE_REL: "4b3d0c3c24305287a088b0c98b601af1062faf3d612deb214eb38fbdd481b6a8",
        _rmp23.ACTIONS_REL: "af8acff45498b7b0eeca51f696c93da5875581a8c27e901adc84660ad7c3a78d",
        _rmp23.PKGTEST_REL: "8fddf8890dcfff5142bcf1d8f7c24f325a3f97195bd5282887531ba95481cd16",
        _rmp23.EVALTEST_REL: "9ba21a3511060d49e57ca08abe75b6ec5c7f8ace4d0ddf1f3b092517fbbf8899",
    },
    # _pex.fingerprint(RMP23): hashes its parent sup1's fingerprint and every declaration above
    fingerprint="e922d51391f9378ca683e9f62e709727e667cb3e8815bc0d2d1c3aa2b5ba85cd",
    note="the ramp-up integration wave: phone messages for scheduled Free Power and Dump to Grid runs (a new read-only package, INFO and WARN only), the alert wording for an owner restore and the drill warning from day 23, the single safe retry of the nightly Gentle start, "
         "the scheduled Free Power and Dump retries of brief firmware refusals, the Dump power cap below the export limit and the slot target and slot gap refusals of the Dump arm check, a whole-number event number for Re-activate and Accept; "
         "every change only refuses more, retries inside the same limit or says it in plainer words; ZERO firmware, Modbus operation or write; nothing installed",
)
# rmp26a (pull request 95, integrate stage of 26 Dec 2026: the three reviewed wave-2 lane branches gentle-ha, defects and dashboards merged on public main f883c100; _rmp26a_scope.py): appended at the end of the chain, so its parent is rmp23.
# CHAIN-PINNED edit: deployment/ha-manifest.yaml only, nine pairs that ADD comment lines above existing stanzas (the dongle-lost notice, the alert helpers, scripts and alerts, the session outcome alerts, the readiness package, the Gentle nightly package,
# the Production dashboard and the rebuilt card bundles); no key, value or stanza changes. ZERO FROZEN edits: no file the three lanes changed is a pub0 target or an enrolled file. ADDED: the Gentle unattended night suite, the Strategy card Morning and Tonight
# modules, examples and tests, the status strip session test, the scene shell pin test and the scope module. ZERO firmware, registry data, ecco_core, Modbus operation or write of any kind; nothing is installed.
RMP26A = Entry(
    id="rmp26a", pr="RMP26A", commit="unmerged",
    reverts=dict(_rmp26a.PINNED_REVERTERS),
    checkpoints={HA_MANIFEST: "4b3974582198658c7221494182fad36c359b4b6b4b044f1b9f6ae178f8ac6417"},   # sha256 (LF) of the manifest after rmp26a
    deltas={},
    added_files=_rmp26a.ADDED_FILES,
    frozen_reverts=dict(_rmp26a.FROZEN_REVERTERS),
    frozen_checkpoints={},   # no frozen file is edited by this entry
    # _pex.fingerprint(RMP26A): hashes its parent rmp23's fingerprint and every declaration above
    fingerprint="960fdfb33919815aae24802151250696ee390f7b69314fcdf5d1ee6ed54737a4",
    note="the pull request 95 integrate stage: manifest comments for the Gentle unattended night (tonight sensor, morning report, ASKED text and its cleanup, the restore-mode blocker), the four new phone alarms with the persisted alert latches, the dongle-lost wording, "
         "the Morning and Tonight dashboard views and the rebuilt card bundles; comment lines only, no frozen file edited; every change only reads, tells or refuses more; ZERO firmware, Modbus operation or write; nothing installed",
)
# rmp26b (pull request 95, honest core re-seal of 26 Dec 2026: the text round that came after the rmp26a seal; _rmp26b_scope.py): appended at the end of the chain, so its parent is rmp26a.
# CHAIN-PINNED edit: deployment/ha-manifest.yaml only, six pairs that each replace ONE comment line with another comment line (the final inverter wording of the alarms and the dongle-lost notice, the quiet rule of the readiness-lost warning described
# as it now is, the word recovery mode); no key, value or stanza changes. THREE FROZEN edits (PEX, wording only): the fallback status package (the drift_export text says ECCO's own export setting in Manual Controls, not a box on the inverter screen) and the matching
# safe diagnostic step of registry/health_reason_codes.yaml, and the FB-B3 subline pin of home-assistant/tests/test_ecco_shadow_check_ux.py (it reads the status package as of pub0). ADDED: the scope module. ZERO firmware, ecco_core or Modbus operation (the only registry data touched is that one reason-code sentence) or write of any kind; nothing is installed.
RMP26B = Entry(
    id="rmp26b", pr="RMP26B", commit="unmerged",
    reverts=dict(_rmp26b.PINNED_REVERTERS),
    checkpoints={HA_MANIFEST: "10380509dd4f92cdcb2da6a03ffa8227d6ecb5c00e4c6559c6f52adfa6695e91"},   # sha256 (LF) of the manifest after rmp26b
    deltas={},
    added_files=_rmp26b.ADDED_FILES,
    frozen_reverts=dict(_rmp26b.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen file after rmp26b; before it, ui5e's declared state of the status package and fsw1's of the reason codes (as of rmp26a)
        _rmp26b.STATUS_REL: "4f2a4e748bfe74fb736335583fe964f0eab51b48b6bfaea1a43684ac1c8bf986",
        _rmp26b.REASON_CODES_REL: "71b407b35564173ef7c0a55ee1221a3500c633d65af28b3e7c411c586ed535fb",
        _rmp26b.SHTEST_REL: "0f8b4f1dae805b0713512746dc723cdb75b16710a44c3c65461b81fb58fe3036",
    },
    # _pex.fingerprint(RMP26B): hashes its parent rmp26a's fingerprint and every declaration above
    fingerprint="af3136a5c543abb76c56d7f1831377266da95dde58d15d86ed196172b230c3a1",
    note="the pull request 95 core re-seal for the text round: comment lines of the manifest (final inverter wording of the alarms and the dongle-lost notice, the readiness-lost quiet rule as it now is, the word recovery mode) and two sentences "
         "(the drift_export status text and its reason-code step say that the export mode is ECCO's own setting, not a box on the inverter screen); wording only, no frozen logic changed; ZERO firmware, Modbus operation or write; nothing installed",
)
# rmp26c (pull request 96 stacked on pull request 95, the honest re-seal of the stacked tree of 27 Dec 2026; _rmp26c_scope.py): appended at the end of the chain, so its parent is rmp26b. CHAIN-PINNED edit: deployment/ha-manifest.yaml, ONE exact pair (28 Dec 2026, the manifest re-seal: the deploy list gains the eight pull request 96 packages, which the schedule gate it already names needs, and its kit comment says the 69 files the kit tool builds; the firmware YAML is the entry fw25's).
# THREE FROZEN edits (PEX): the Free Power schedule package (the automatic booking arranger's origin check and the press identity: one comment block, one new helper input_text.ecco_free_power_start_press_context, one more press term and one clearing of the helper; stricter only),
# ONE line of the frozen suite home-assistant/tests/test_ecco_shadow_check_ux.py (its package-surface pin counts the new helper: input_text 2 in the Free Power schedule package, still an exact count)
# and ONE declaration of the frozen suite registry/tests/test_failback_shadow_evaluator.py (its Z11 proof lists the declared read-only readers of the schedule result helpers: the three automatic-path packages that read them join). ADDED: the new automatic-path packages (evidence, messages, permission, sessions,
# value, export permission, lease guard, night plan) and their suites, the intelligence modules and suites of the solar coordination and the night plan, the runtime modules, a document and the scope module. ZERO firmware (the entry fw25's), ecco_core, registry data or Modbus operation; nothing is installed.
RMP26C = Entry(
    id="rmp26c", pr="RMP26C", commit="unmerged",
    reverts=dict(_rmp26c.PINNED_REVERTERS),
    checkpoints={HA_MANIFEST: "817d1fc60d8c6a97c3ad5599f2ac5e415d3ee70409f9b84cdbe23daeb6df2f96"},   # sha256 (LF) of the manifest after rmp26c
    deltas={},
    added_files=_rmp26c.ADDED_FILES,
    frozen_reverts=dict(_rmp26c.FROZEN_REVERTERS),
    frozen_checkpoints={   # sha256 (LF) of each frozen file after rmp26c; before it, rmp23's declared state of the Free Power schedule package and rmp26b's of the shadow suite
        _rmp26c.FREE_REL: "2e27440704349047e2d6c46bb537477250f7bf4d4e4538d80261ad8feb9b2f20",
        _rmp26c.SHTEST_REL: "20ca60042a939abfa8158471808952d26790e8756c9fb75d3e71c859d4ed932e",
        _rmp26c.EVALTEST_REL: "8e50e00db70bda4a087e994050962e84a476b4fbbe010bc99e603c6bd6c97cb3",
    },
    # _pex.fingerprint(RMP26C): hashes its parent rmp26b's fingerprint and every declaration above
    fingerprint="e33e0b82630b904803e7b558970572cad14834a28b29c66103f465b98c174846",
    note="the pull request 96 stacked re-seal: the Free Power schedule package gets the automatic booking origin check and the press identity helper (stricter only), the frozen shadow suite's package-surface pin counts that helper and the frozen evaluator suite declares three read-only readers of the schedule result helpers; "
         "the new automatic-path and night plan packages, the solar coordination modules and their suites are declared as added; the deployment manifest lists the eight new packages and states the 69-file kit (one chain-pinned pair); ZERO firmware, Modbus operation or write; nothing installed",
)
# fw25 (pull request 96, the firmware candidate: the Dump loop silent after the recovery latch DUMP-7, the planned stop at a lowered night target D7, the bounded re-raise after a forced decrease RR1; _fw25_scope.py): appended after rmp26c, so its parent is rmp26c.
# CHAIN-PINNED edit: the firmware YAML only, eight exact pairs over the WHOLE RANGE of the lane (from the merge of pull request 94 to the final firmware text; no count of commits is copied from an older note): two RAM-only globals (gentle_rr_ok_ticks, gentle_rr_step_a), the recovery latch term in the Dump controller's entry
# and in its two lease-live checks, the clearing of the counter, the stable-margin tracker, the wait for the planned stop and the bounded raise request. The runtime header ecco_r1_runtime.h changed too and is not a chain-pinned artifact (test_fw25_scope_delta.py pins its eight fields and eight constants).
# ADDED: the five fw25 suites, their three C++ harnesses and the scope module. ZERO Modbus operation, no script, sensor, button, interval, substitution or include is added; nothing is installed.
FW25 = Entry(
    id="fw25", pr="FW25", commit="unmerged",
    reverts=dict(_fw25.PINNED_REVERTERS),
    checkpoints={FIRMWARE: "b4fcc786493db8b717e37e623c0b41c50d6ee56aa0e90916eda29ad7806ae723"},   # sha256 (LF) of the firmware YAML after fw25
    deltas={"globals": 2},
    added_files=_fw25.ADDED_FILES,
    frozen_reverts=dict(_fw25.FROZEN_REVERTERS),
    frozen_checkpoints={},
    # _pex.fingerprint(FW25): hashes its parent rmp26c's fingerprint and every declaration above
    fingerprint="95f32d53eb28cc7c752fff7c4a16cb53ee13d1d9ca3076569f63f8822781ae1e",
    note="the firmware candidate of pull request 96: the Dump loop stays silent while the recovery latch is set (DUMP-7), a lease at a lowered night target waits for the planned stop to be verified (D7) and a raise after a forced decrease needs the proven import margin and at most 20 A (RR1); "
         "two RAM-only globals; no script, sensor, button, interval, substitution, include or Modbus operation is added or removed; nothing installed",
)
POST_EXPORT_ENTRIES: tuple[Entry, ...] = (PEX0, DTGP1, FBRP1, RTCF1, ESB1, WSC1, ACFG1, OVW1, FE1, FPS1, RSV1, DGS1, FSW1, ACS0, OVW2, FCP1, FCP2, FCC1, SMR1, HD1, ACS1, ACU1, ACS1C, ACS1X, OVW3, ISP1, R9, EPC1, EPC2, EPC3, BPD1, PTT1, OVW4, OVW5, ECF1, EPC4, GCL1, GHA1, GCR1, GCL2, GCS1, GAC1, TSR1, TTR1, SGT1, EXC1, CSM1, RRB1, WP2A, RRS1, RSG1, RPN1, WPC1, WPC2, SDP1, INT1, R1FW1, INT2, FIXFW1, FIXFW2, UI3, FIXFW3, FIXFW4, UIFIX, UI4, FIXFW5, FIXFW6, FIXFW7, FIXFW8, HA7, LNK1, UI5E, SUP1, RMP23, RMP26A, RMP26B, RMP26C, FW25)

_SHA256 = re.compile(r"[0-9a-f]{64}")


class ChainError(AssertionError):
    pass


# ---- gcs1's stop-record extension of Manual TOU Phase 1's sites, for the suites that revert mtou1 on the LIVE text ------------------------------------------------------------
# While a grid-charge source that Gentle Charge stopped is owed, the live source words read None (a temporary overlay like Free Power's / Dump's), so gcs1 (the Phase 3a review
# follow-up FW11) adds a stop-record term to the seven Manual TOU Load gates, a matching refusal to their else bodies and the same owner to the 1 s staging invalidation tick.
# _mtou1_scope.py (a pinned file: it is byte-identical to the public export) finds mtou1's own edits as contiguous line runs, so a text that still carries gcs1's extension
# (the RELATIVE checks of the suites that revert mtou1 on the live text) is first stripped of it here: exactly once per site, or not at all. The chain-reverted text that every
# ABSOLUTE pin hashes never carries it (gcs1's own reverter has already taken it out). The extension's proofs: test_gentle_charge_executor.py, test_write_surface_invariants.py.
_GCS1_STOP_GATE = "id(gentle_stop_rec_state) == 0 &&"
_GCS1_STOP_REFUSAL = "} else if (id(gentle_stop_rec_state) != 0) {"
_GCS1_TICK_START = "bool fp_dump_owned ="
_GCS1_TICK_LAST = 'ESP_LOGI("manual_config", "TOU ownership ended'


def strip_gcs1_stop_record(text: str) -> str:
    """`text` without gcs1's stop-record extension of the Manual TOU Load gates, the Load refusals and the invalidation tick; unchanged if it carries none."""
    lines = text.split("\n")
    starts = [i for i, l in enumerate(lines) if l.strip() == _GCS1_TICK_START]
    if starts:
        if len(starts) != 1:
            raise ChainError(f"gcs1 invalidation tick found {len(starts)}x")
        a = starts[0]
        last = [i for i in range(a, len(lines)) if lines[i].strip().startswith(_GCS1_TICK_LAST)]
        if len(last) < 1 or lines[last[0] + 1].strip() != "}":
            raise ChainError("gcs1 invalidation tick end not found")
        lines[a:last[0] + 2] = _mtou1.NEW_INTERVAL[_mtou1.NEW_INTERVAL.index("          bool owned ="):]
    for bid in _mtou1.LOAD_BUTTONS:
        bi = lines.index(f"    id: {bid}")
        end = bi + 1
        while end < len(lines) and not lines[end].startswith("  - platform:"):
            end += 1
        refusals = [i for i in range(bi, end) if lines[i].strip() == _GCS1_STOP_REFUSAL]
        if refusals:
            if len(refusals) != 1:
                raise ChainError(f"{bid}: gcs1 refusal found {len(refusals)}x")
            del lines[refusals[0]:refusals[0] + 2]
            end -= 2
        gates = [i for i in range(bi, end) if lines[i].strip() == _GCS1_STOP_GATE]
        if gates:
            if len(gates) != 1:
                raise ChainError(f"{bid}: gcs1 gate found {len(gates)}x")
            s = gates[0]
            while s > bi and lines[s - 1].strip().startswith("//"):
                s -= 1
            del lines[s:gates[0] + 1]
    return "\n".join(lines)


def pre_mtou1_live(text: str) -> str:
    """Manual TOU Phase 1's exact reverter on the LIVE firmware text (gcs1's stop-record extension of the same sites is taken out first)."""
    return _mtou1.pre_mtou1_text(strip_gcs1_stop_record(text))


def _posix_relative_exact(p: str) -> bool:
    return (isinstance(p, str) and bool(p) and "\\" not in p and not p.startswith("/") and ":" not in p
            and ".." not in p.split("/") and not p.endswith("/") and not any(c in p for c in "*?[]{}"))


class Chain:
    def __init__(self, entries: tuple[Entry, ...] = ENTRIES):
        ids = [e.id for e in entries]
        if len(set(ids)) != len(ids) or ROOT_ID in ids:
            raise ChainError(f"chain ids must be unique and not 'root': {ids}")
        export_at = ids.index(PUB0.id) if PUB0.id in ids else None
        for i, e in enumerate(entries):
            # PEX: frozen edits and the fingerprint exist only AFTER pub0 (a change made on the export); every such entry is fingerprinted.
            if set(e.frozen_reverts) != set(e.frozen_checkpoints):
                raise ChainError(f"{e.id}: every frozen reverter needs its result sha256 and every frozen checkpoint its reverter")
            for p, h in e.frozen_checkpoints.items():
                if not _posix_relative_exact(p) or p in PINNED:
                    raise ChainError(f"{e.id}: frozen path {p!r} must be an exact repo-relative POSIX path that is NOT chain-pinned "
                                     "(a chain-pinned artifact is declared through reverts / checkpoints)")
                if not (isinstance(h, str) and _SHA256.fullmatch(h)):
                    raise ChainError(f"{e.id}: the frozen checkpoint of {p} must be a 64-hex sha256")
            if export_at is not None and i > export_at:
                if not (isinstance(e.fingerprint, str) and _SHA256.fullmatch(e.fingerprint)):
                    raise ChainError(f"{e.id}: a post-export entry carries its 64-hex PEX fingerprint (_pex.fingerprint)")
            elif e.frozen_reverts or e.fingerprint:
                raise ChainError(f"{e.id}: frozen edits and a PEX fingerprint belong to post-export entries only (after {PUB0.id!r})")
            for k in e.deltas:
                if k not in METRICS:
                    raise ChainError(f"{e.id}: unknown delta metric {k!r}")
            for p in e.reverts:
                if p not in PINNED:
                    raise ChainError(f"{e.id}: reverter for unpinned artifact {p!r}")
                if p not in e.checkpoints:
                    raise ChainError(f"{e.id}: reverter for {p} has no checkpoint (every declared edit needs an exact result hash)")
            for p in e.checkpoints:
                if p not in e.reverts:
                    raise ChainError(f"{e.id}: checkpoint for {p} has no reverter")
            for p in (*e.fbh_includers, *e.banned_files, *e.added_files):
                if not _posix_relative_exact(p):
                    raise ChainError(f"{e.id}: declared path {p!r} must be an exact repo-relative POSIX path (no backslash, "
                                     "drive, leading slash, '..' or glob characters) - prefix/glob exemptions are not allowed")
            if not e.tags_promoted <= e.tags_declared:
                raise ChainError(f"{e.id}: tags_promoted must be a subset of tags_declared")
            both = set(e.subst_added) & (set(e.subst_changed) | set(e.subst_removed))
            if both or set(e.subst_changed) & set(e.subst_removed):
                raise ChainError(f"{e.id}: a substitution may be declared added, changed or removed, not several")
            for k, v in (*e.subst_added.items(), *((k, nv) for k, (_ov, nv) in e.subst_changed.items())):
                if not isinstance(k, str) or not isinstance(v, str) or not k or "*" in k or "?" in k:
                    raise ChainError(f"{e.id}: substitution declarations are exact string key -> string value pairs, got {k!r}: {v!r}")
        self.entries = tuple(entries)

    # -- navigation ---------------------------------------------------------
    def ids(self) -> list[str]:
        return [e.id for e in self.entries]

    def entry(self, entry_id: str) -> Entry:
        for e in self.entries:
            if e.id == entry_id:
                return e
        raise ChainError(f"unknown chain entry {entry_id!r} (have {self.ids()})")

    def _index(self, entry_id: str) -> int:
        """Number of entries applied at `entry_id` (root = 0)."""
        return 0 if entry_id == ROOT_ID else self.ids().index(self.entry(entry_id).id) + 1

    def upto(self, entry_id: str) -> tuple[Entry, ...]:
        return self.entries[: self._index(entry_id)]

    def after(self, entry_id: str) -> tuple[Entry, ...]:
        return self.entries[self._index(entry_id):]

    def prev_id(self, entry_id: str) -> str:
        i = self._index(entry_id)
        return ROOT_ID if i <= 1 else self.entries[i - 2].id

    # -- exact reverts ------------------------------------------------------
    def as_of(self, path: str, entry_id: str, text: str) -> str:
        """`text` (the LIVE artifact) with every entry newer than `entry_id`
        reverted, newest first. Exact-match: raises if any reverter's edits are
        not present exactly as declared."""
        if path not in PINNED:
            raise ChainError(f"{path} is not a chain-pinned artifact")
        for e in reversed(self.after(entry_id)):
            fn = e.reverts.get(path)
            if fn is not None:
                text = fn(text)
        return text

    def as_of_all(self, entry_id: str, live: Mapping[str, str] | None = None) -> dict[str, str]:
        live = live or {}
        return {p: self.as_of(p, entry_id, live[p] if p in live else read_live(p)) for p in PINNED}

    def frozen_checkpoint(self, path: str, entry_id: str, base: str) -> str:
        """PEX: sha256 a frozen file must have at `entry_id`: the newest frozen checkpoint at or before it, else `base` (the file's
        pub0 state, _pex.base()). The exact, sha256-checked undo of the frozen reverters is _pex.as_of()."""
        sha_ = base
        for e in self.upto(entry_id):
            sha_ = e.frozen_checkpoints.get(path, sha_)
        return sha_

    def checkpoint(self, path: str, entry_id: str) -> str:
        """sha256 the artifact must have at `entry_id`: the newest checkpoint at
        or before it, else the root hash."""
        sha_ = ROOT_SHA[path]
        for e in self.upto(entry_id):
            sha_ = e.checkpoints.get(path, sha_)
        return sha_

    def touched_after(self, entry_id: str, path: str) -> bool:
        return any(path in e.reverts for e in self.after(entry_id))

    # -- declared (non-firmware) scope --------------------------------------
    def declared_includes(self, after: str = ROOT_ID) -> tuple:
        return tuple(i for e in self.after(after) for i in e.includes_added)

    def declared_subst(self, after: str = ROOT_ID) -> dict:
        """Substitution key -> value additions declared by the entries after `after`."""
        return {k: v for e in self.after(after) for k, v in e.subst_added.items()}

    def declared_tags(self) -> frozenset:
        return frozenset().union(frozenset(), *(e.tags_declared for e in self.entries))

    def declared_includers(self) -> frozenset:
        return frozenset().union(*(e.fbh_includers for e in self.entries))

    def declared_banned_files(self) -> frozenset:
        return frozenset().union(*(e.banned_files for e in self.entries))

    def declared_banned_fw(self, upto: str | None = None) -> int:
        return sum(e.banned_fw_added for e in (self.entries if upto is None else self.upto(upto)))

    def declared_delta(self, metric: str, upto: str | None = None) -> int:
        return sum(e.deltas.get(metric, 0) for e in (self.entries if upto is None else self.upto(upto)))

    def declared_added_files(self) -> frozenset:
        return frozenset().union(*(e.added_files for e in self.entries))

    def declared_promoted_tags(self) -> frozenset:
        return frozenset().union(*(e.tags_promoted for e in self.entries))

    def declared_since(self, metric: str, entry_id: str) -> int:
        """Sum of the deltas declared by every entry AFTER `entry_id`."""
        return sum(e.deltas.get(metric, 0) for e in self.after(entry_id))

    def declared_op_paths(self, after: str = ROOT_ID) -> frozenset:
        return frozenset().union(frozenset(), *(e.op_paths_changed for e in self.after(after)))

    # -- measurement --------------------------------------------------------
    def measure(self, texts: Mapping[str, str]) -> dict[str, int]:
        return measure(texts)

    def expected(self, entry_id: str, live: Mapping[str, str] | None = None) -> dict[str, int]:
        """Root measurements (computed from the exactly-reverted root artifacts,
        never typed) plus the sum of every declared delta up to `entry_id`."""
        root = measure(self.as_of_all(ROOT_ID, live))
        return {m: root[m] + self.declared_delta(m, entry_id) if m != "banned_fw"
                else root[m] + self.declared_banned_fw(entry_id) for m in METRICS}

    def analyze_as_of(self, entry_id: str, live_fw_text: str | None = None,
                      live: Mapping[str, str] | None = None) -> dict:
        """The write-surface analyzer run on the firmware AND its included headers
        as of `entry_id` (so findings are exactly that state's)."""
        live = dict(live or {})
        if live_fw_text is not None:
            live[FIRMWARE] = live_fw_text
        texts = self.as_of_all(entry_id, live)
        return analyze_text(texts[FIRMWARE], _headers_of(texts))


# ---------------------------------------------------------------------------
# Measurement helpers
# ---------------------------------------------------------------------------
_ANALYZE_CACHE: dict[str, dict] = {}


def analyze_text(fw_text: str, headers: Mapping[str, str] | None = None) -> dict:
    """tools/analyze_write_surface.analyze() on in-memory firmware text (cached
    by content hash). The analyzer resolves `esphome: includes:` relative to the
    firmware file and scans those headers for raw bus access, so they are
    materialised next to the temporary firmware file: `headers` maps a path
    relative to firmware/ (e.g. "include/ecco_durable_snapshot.h") to its text
    (pass the as-of headers); any other include the text lists is copied from
    the live firmware/ tree if present."""
    headers = dict(headers or {})
    key = sha(fw_text + "".join(f"\0{k}\0{sha(v)}" for k, v in sorted(headers.items())))
    if key not in _ANALYZE_CACHE:
        import analyze_write_surface as aws
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for rel in load_fw(fw_text)["esphome"].get("includes", []):
                dest = root / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                if rel in headers:
                    dest.write_text(headers[rel], encoding="utf-8", newline="\n")
                elif (REPO / "firmware" / rel).is_file():
                    dest.write_text((REPO / "firmware" / rel).read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
            p = root / "firmware.yaml"
            p.write_text(fw_text, encoding="utf-8", newline="\n")
            _ANALYZE_CACHE[key] = aws.analyze(p)
    return _ANALYZE_CACHE[key]


def _headers_of(texts: Mapping[str, str]) -> dict[str, str]:
    return {"include/ecco_durable_snapshot.h": texts[DURABLE_HEADER], "include/ecco_recovery_evidence.h": texts[EVIDENCE_HEADER]}


def per_path_ops(fw_text: str, headers: Mapping[str, str] | None = None) -> dict[str, tuple]:
    return {p.name: tuple((o.kind, o.start_address, o.count) for o in p.ops) for p in analyze_text(fw_text, headers)["paths"]}


_FW_CACHE: dict[str, dict] = {}


def load_fw(fw_text: str) -> dict:
    """_dump_sim.load_firmware_text() cached by content hash (parsing the
    firmware with the pure-Python YAML loader is the slow step)."""
    import _dump_sim as ds
    key = sha(fw_text)
    if key not in _FW_CACHE:
        _FW_CACHE[key] = ds.load_firmware_text(fw_text)
    return _FW_CACHE[key]


def measure(texts: Mapping[str, str]) -> dict[str, int]:
    fw_text = texts[FIRMWARE]
    fw = load_fw(fw_text)
    ops = [o.kind for p in analyze_text(fw_text, _headers_of(texts))["paths"] for o in p.ops]
    return {
        "scripts": len(fw["script"]),
        "globals": len(fw["globals"]),
        "api_actions": len(fw["api"].get("actions", [])),
        "intervals": len(fw.get("interval", [])),
        "sensors": len(fw.get("sensor") or []),
        "binary_sensors": len(fw.get("binary_sensor") or []),
        "text_sensors": len(fw.get("text_sensor") or []),
        "switches": len(fw.get("switch") or []),
        "buttons": len(fw.get("button") or []),
        "numbers": len(fw.get("number") or []),
        "selects": len(fw.get("select") or []),
        "commit_record": len(re.findall(r"ecco_durable::commit_record\s*\(", fw_text)),
        "load_record": len(re.findall(r"ecco_durable::load_record\s*\(", fw_text)),
        "load_record_status": len(re.findall(r"ecco_durable::load_record_status\s*\(", fw_text)),
        "modbus_writes": ops.count("write"),
        "modbus_reads": ops.count("read"),
        "substitutions": len(fw["_substitutions"]),
        "includes": len(fw["esphome"].get("includes", [])),
        "durable_tag_strings": len(_tags.inventory(texts[DURABLE_HEADER])),
        "banned_fw": len(BANNED.findall(fw_text)),
    }


def exact_reverter(edits, what: str) -> Reverter:
    """Build an exact-match reverter from (before, after) text pairs, the same
    contract as _sg06_scope / _dump_v2_scope: every `after` must occur EXACTLY
    once in the text handed in (else AssertionError), and is replaced by its
    `before`. Generate the pairs from the real diff and verify by round trip."""
    edits = tuple(edits)

    def revert(text: str) -> str:
        for before, after in reversed(edits):      # undo the newest edit first, so dependent edits revert cleanly
            n = text.count(after)
            if n != 1:
                raise AssertionError(f"{what}: expected exactly one occurrence of the edited text, found {n}: {after[:80]!r}")
            text = text.replace(after, before)
        return text

    return revert


def _includes(fw_text: str) -> list:
    return list(load_fw(fw_text)["esphome"].get("includes", []))


def _substitutions(fw_text: str) -> dict:
    return dict(load_fw(fw_text)["_substitutions"])


def integrity_report(chain: Chain, live: Mapping[str, str] | None = None) -> list[tuple[str, bool, str]]:
    """Machine-check a chain against the artifacts in `live` (default: the repo).
    Returns (name, ok, detail) rows; every row must be ok.

    For each entry E (previous state P): as_of(E) reproduces E's recorded
    checkpoints exactly; every declared reverter really changes the text; the
    declared deltas equal the measured difference between P and E; the declared
    op-path / include / substitution additions equal the measured ones. Finally
    live == root + the sum of every declared delta."""
    rows: list[tuple[str, bool, str]] = []
    live = dict(live) if live else {p: read_live(p) for p in PINNED}
    state: dict[str, dict[str, str]] = {}
    meas: dict[str, dict[str, int]] = {}
    for eid in [ROOT_ID, *chain.ids()]:
        try:
            state[eid] = chain.as_of_all(eid, live)
        except Exception as exc:  # noqa: BLE001 - a reverter that cannot apply is a FAILED proof, never a skipped one
            rows.append((f"{eid}: exact-match reverters apply to the live artifacts", False, f"{type(exc).__name__}: {str(exc)[:200]}"))
            return rows
        meas[eid] = measure(state[eid])
    rows.append(("root: every pinned artifact reverts to its main @ 004040b hash",
                 all(sha(state[ROOT_ID][p]) == ROOT_SHA[p] for p in PINNED),
                 str([p for p in PINNED if sha(state[ROOT_ID][p]) != ROOT_SHA[p]])))
    for e in chain.entries:
        prev = chain.prev_id(e.id)
        bad = [p for p in PINNED if sha(state[e.id][p]) != chain.checkpoint(p, e.id)]
        rows.append((f"{e.id}: as_of reproduces every recorded checkpoint ({e.commit}) byte-for-byte", not bad, str(bad)))
        vacuous = [p for p, fn in e.reverts.items() if fn(state[e.id][p]) == state[e.id][p]]
        rows.append((f"{e.id}: every declared reverter changes its artifact (none is an identity)", not vacuous, str(vacuous)))
        untouched = [p for p in PINNED if p not in e.reverts and state[e.id][p] != state[prev][p]]
        rows.append((f"{e.id}: artifacts it declares no edit to are identical to the previous state", not untouched, str(untouched)))
        want = {m: (e.banned_fw_added if m == "banned_fw" else e.deltas.get(m, 0)) for m in METRICS}
        got = {m: meas[e.id][m] - meas[prev][m] for m in METRICS}
        rows.append((f"{e.id}: declared deltas == measured difference from {prev}", want == got,
                     str({m: (want[m], got[m]) for m in METRICS if want[m] != got[m]})))
        fw_e, fw_p = state[e.id][FIRMWARE], state[prev][FIRMWARE]
        ops_e, ops_p = per_path_ops(fw_e, _headers_of(state[e.id])), per_path_ops(fw_p, _headers_of(state[prev]))
        changed = frozenset(n for n in set(ops_e) | set(ops_p) if ops_e.get(n) != ops_p.get(n))
        rows.append((f"{e.id}: op_paths_changed == the analyzer paths whose op list was added/removed/changed",
                     changed == e.op_paths_changed, f"measured {sorted(changed)} declared {sorted(e.op_paths_changed)}"))
        inc_e, inc_p = _includes(fw_e), _includes(fw_p)
        rows.append((f"{e.id}: esphome.includes == previous + includes_added", inc_e == inc_p + list(e.includes_added),
                     f"{inc_e} vs {inc_p} + {list(e.includes_added)}"))
        sub_e, sub_p = _substitutions(fw_e), _substitutions(fw_p)
        added = {k: v for k, v in sub_e.items() if k not in sub_p}
        removed = tuple(sorted(k for k in sub_p if k not in sub_e))
        changed = {k: (sub_p[k], sub_e[k]) for k in sub_e if k in sub_p and sub_p[k] != sub_e[k]}
        rows.append((f"{e.id}: substitutions added == declared subst_added key AND value (no undeclared key, none missing, "
                     "no wrong value)", added == dict(e.subst_added), f"measured {added} declared {dict(e.subst_added)}"))
        rows.append((f"{e.id}: existing substitutions removed / changed == declared subst_removed / subst_changed (none silently)",
                     removed == tuple(sorted(e.subst_removed)) and changed == {k: tuple(v) for k, v in e.subst_changed.items()},
                     f"removed {removed} vs {tuple(sorted(e.subst_removed))}; changed {changed} vs {dict(e.subst_changed)}"))
    last = chain.ids()[-1] if chain.entries else ROOT_ID
    exp = chain.expected(last, live)
    rows.append(("live == root + sum of every declared delta (computed root, not typed)", exp == meas[last],
                 str({m: (exp[m], meas[last][m]) for m in METRICS if exp[m] != meas[last][m]})))
    rows.append(("live pinned artifacts == the newest entry's checkpoints (no undeclared edit anywhere)",
                 all(sha(live[p]) == chain.checkpoint(p, last) for p in PINNED),
                 str([p for p in PINNED if sha(live[p]) != chain.checkpoint(p, last)])))
    return rows


# The export carries pub0 and then the post-export (PEX) entries; the private tree carries neither (PEX is public-tree-only).
CHAIN = Chain(ENTRIES + (EXPORT_ENTRIES + POST_EXPORT_ENTRIES if _pub0.EXPORTED else ()))
