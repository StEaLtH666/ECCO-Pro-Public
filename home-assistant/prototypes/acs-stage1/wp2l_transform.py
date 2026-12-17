"""Advanced Configuration Stage 1, recovery latch refusal (work package WP2, chain entry wp2a): the guarded TOU editor refuses every edit while ECCO
is latched, as an exact, INVERTIBLE transformation layered on the tsr1 text. The same technique as acs_stage1_transform.py, acs1c_transform.py,
acs1x_transform.py and tsr1_transform.py.

WHY. The integration contract (R1, section 7.1 and the file list of work package WP2) makes `binary_sensor.ecco_recovery_latch` the ONE input
that every Home Assistant script, schedule and automation reads before it asks the dongle for a write, and says an unavailable latch means BLOCKED.
The TOU editor is a write path to the dongle (it presses the Manual Controls Apply once per edit), so it must read the same gate, and the owner
must be told why a refusal happens. The firmware refuses a TOU write under the latch on its own (contract 7.1); this layer is the Home Assistant
side of the same rule, so a latched ECCO is never even asked and the refusal text is honest.

THE RULE THIS LAYER INSTALLS.
  gate     A NEW FIRST refusal in every copy of the gate (the Review's, the Apply's, the fresh read's and the last check's):
           `binary_sensor.ecco_recovery_latch` is not off -> "ECCO is latched (the Recovery panel shows why): no TOU edit now". The test is
           for OFF (not for ON), so on, unknown, unavailable and a missing entity all refuse: an input that cannot be read is a closed gate.
           The earlier first branch (`{% if %}` on an earlier edit's outcome needing manual review) becomes the second (`{% elif %}`); every
           other line of the chain, in every copy, is untouched and keeps its order.
  offer    The success notice tells the owner what the edit did NOT do and what to do next: the saved fallback profile is unchanged (a
           recovery restores it as saved) and the way to make the new settings the saved ones is Review and Save in the admin Geek view.
  kept     Everything else byte for byte: the other gate lines, the staged == live proof, the one quiet-window press, the firmware readback,
           the later reads, F1 / F2, the lock on uncertainty and the 0..100 target SOC range of tsr1.

WHAT THIS IS. render_wp2l() takes the tsr1 package text (sha256 pinned here as STAGE1T_BASE_SHA256 and in tsr1_transform.py as STAGE1T_SHA256)
and applies an ordered list of EXACT (before, after, expected_count) text replacements (WPL_PAIRS): each `before` must be present exactly the
declared number of times, otherwise ValueError names the pair. The result is the installed package (sha256 STAGE1L_SHA256). unrender_wp2l()
applies the pairs in reverse order as (after -> before) with the same exact counts and gives the tsr1 text back; that text is the rollback file
of this change (it restores the editor of the live-equivalent release-candidate base). Every anchor starts at a line start, so a deeper-indented
copy of the same line never matches a shallower anchor and the inverse is exact.

WHAT IT DOES NOT DO. No I/O (no file, no network, no Home Assistant, no hardware). It writes nothing. It adds no register, no write path, no
service call and no entity of its own: it reads one entity that the recovery gate package defines. Nothing is installed by this change and
nothing is live-proven; the behaviour is proved offline by home-assistant/tests/test_ecco_tou_slot_settings_edit.py.
"""

from __future__ import annotations

import hashlib
import json

PACKAGE_REL = "home-assistant/packages/ecco_tou_target_soc_edit.yaml"
# sha256 (LF text) of the tsr1 package the pairs apply to: tsr1_transform.STAGE1T_SHA256 (the package before this layer).
STAGE1T_BASE_SHA256 = "f52c77f3cfac7442b86dbe71c22f476c33e8ec2b8e029800ac423ee92ee9a35c"
# sha256 (LF text) of the installed package with the recovery latch refusal: render_wp2l(<the tsr1 text>).
STAGE1L_SHA256 = "e0b49e129ee0c6c4068f7545dd2b2282de664d2dc5bee075cc2493c15d1ca8da"
# sha256 of the canonical serialisation of WPL_PAIRS (wpl_pairs_sha256()): a silent edit of any pair changes it.
WPL_PAIRS_SHA256 = "92720f47e65b1745b042a192415444e50a4e9218372d9e3ddb0a4278c3114d5c"

LATCH_ENTITY = "binary_sensor.ecco_recovery_latch"
GATE_COPIES = ((12, 2), (16, 1), (24, 1))   # the four copies of the gate: Review and Apply (12 spaces), fresh read (16), last check (24)
REFUSE_LATCH = "ECCO is latched (the Recovery panel shows why): no TOU edit now"


def _ind(tmpl: str, spaces: int) -> str:
    """Fill the @I@ placeholders of a multi-line template with `spaces` spaces (the indent of the copy being edited)."""
    return tmpl.replace("@I@", " " * spaces)


# ---- the gate ----------------------------------------------------------------------------------------------------------------------
LOCK_TEST = "is_state('input_boolean.ecco_cfg_edit_review_required', 'off') %}an earlier edit's outcome needs manual review first"
GATE_HEAD_BEFORE = "\n@I@{% if not " + LOCK_TEST
GATE_HEAD_AFTER = ("\n@I@{% if not is_state('" + LATCH_ENTITY + "', 'off') %}" + REFUSE_LATCH
                   + "\n@I@{% elif not " + LOCK_TEST)

# ---- the success notice --------------------------------------------------------------------------------------------------------------
OFFER_TAIL = "; until you do, the saved profile, which a recovery restores, is unchanged."
NOTICE_CTX_BEFORE = "if this is the new normal, Review and Save the fallback profile. {% if f1_ok %}"
NOTICE_CTX_AFTER = "if this is the new normal, Review and Save the fallback profile (admin Geek view)" + OFFER_TAIL + " {% if f1_ok %}"
NOTICE_DRIFT_BEFORE = "(Fallback status DRIFT): if this is the new normal, Review and Save the fallback profile.{% endif %}"
NOTICE_DRIFT_AFTER = "(Fallback status DRIFT): if this is the new normal, Review and Save the fallback profile (admin Geek view)" + OFFER_TAIL + "{% endif %}"

# ---- the header ----------------------------------------------------------------------------------------------------------------------
HDR_GEN_BEFORE = ("# tsr1 (2026-12-07): home-assistant/prototypes/acs-stage1/tsr1_transform.py then opens the target SOC range to 0..100 on that text (the\n"
                  "# same technique, its own pins): the installed text is render_tsr1(render_crossing(render_cyclic(render_stage1(Stage 0)))).\n"
                  "#\n")
HDR_GEN_AFTER = ("# tsr1 (2026-12-07): home-assistant/prototypes/acs-stage1/tsr1_transform.py then opens the target SOC range to 0..100 on that text (the\n"
                 "# same technique, its own pins): the installed text is render_tsr1(render_crossing(render_cyclic(render_stage1(Stage 0)))).\n"
                 "# wp2l (2026-12-13): home-assistant/prototypes/acs-stage1/wp2l_transform.py then adds the recovery latch refusal to every copy of\n"
                 "# the gate (the same technique, its own pins): the installed text is\n"
                 "# render_wp2l(render_tsr1(render_crossing(render_cyclic(render_stage1(Stage 0))))).\n"
                 "#\n")

HDR_REFUSED_BEFORE = "# Refused on every setting: 00:00-03:00 local on the last Sunday of March and of October (UK clock change nights).\n"
HDR_REFUSED_AFTER = (HDR_REFUSED_BEFORE
                     + "# Refused on every setting while ECCO is latched (wp2l): " + LATCH_ENTITY + " (the one latch input of Home Assistant\n"
                     "# code) is not off, so on, unknown and unavailable all refuse. Firmware guard: the firmware refuses an apply while the recovery latch is set,\n"
                     "# F4 is pending, a planned stop is owed or a recovery record is open; and an apply that would START or RAISE grid charging on a slot that runs\n"
                     "# now or starts within 5 minutes (a Grid tick, register 232 bit 0 while a Grid slot runs, a higher power or target of a running Grid slot) is\n"
                     "# asked of the safe-release gate on trusted import data and followed by the 10 minute post-raise watch, or refused with a reason (nothing\n"
                     "# written). An edit of a slot that is not running now is free: it takes effect at the slot start under the inverter's own behaviour and ECCO\n"
                     "# does not gate that start. The inverter's own display is not an ECCO route. (hafix round 3: the text of CONTRACT_TEXT_PATCH_fw2.md section 7.1)\n"
                     "# FW3 to FW6 (the firmware text of CONTRACT_TEXT_PATCH_fw4.md section 4.4.3): \"running\" means from 5 minutes before a slot's start to 5 minutes after its end, judged on the NTP time of day and, when\n"
                     "# the inverter clock was read at most 90 s ago, on the inverter's own time of day too; the guard judges EVERY state of the apply's write order (a step that would raise grid charging is refused as a step,\n"
                     "# nothing written); a change of the mode of a slot (General, Backup, Charge) is refused on a slot that is running before or after the apply, and any mode other than None on every slot (the saved profile\n"
                     "# needs mode None, and a restore stops at any other), and a Generator charge source that the slot does not have yet on every slot (the saved profile needs Grid or None); every refusal sentence the firmware\n"
                     "# publishes is at most 119 characters, so that the 120 this editor keeps show all of it; under a stop or recovery it says to restore the saved profile if latched, or to wait for the owed stop.\n")


def _pairs() -> "list[tuple[str, str, int]]":
    p: list[tuple[str, str, int]] = []
    p.append((HDR_GEN_BEFORE, HDR_GEN_AFTER, 1))
    p.append((HDR_REFUSED_BEFORE, HDR_REFUSED_AFTER, 1))
    for ind, count in GATE_COPIES:
        p.append((_ind(GATE_HEAD_BEFORE, ind), _ind(GATE_HEAD_AFTER, ind), count))
    p.append((NOTICE_CTX_BEFORE, NOTICE_CTX_AFTER, 1))
    p.append((NOTICE_DRIFT_BEFORE, NOTICE_DRIFT_AFTER, 1))
    return p


WPL_PAIRS: "list[tuple[str, str, int]]" = _pairs()


def render_wp2l(tsr1_text: str) -> str:
    """Apply WPL_PAIRS, in order, to the tsr1 package text. Raises ValueError naming the pair if any `before` is present a different number of
    times than declared (so a changed tsr1 text can never be silently half-transformed). Line ends are normalised to LF."""
    text = tsr1_text.replace("\r\n", "\n")
    for i, (before, after, count) in enumerate(WPL_PAIRS):
        found = text.count(before)
        if found != count:
            raise ValueError(f"wp2l pair {i}: expected {count} occurrence(s) of {before[:90]!r}, found {found}")
        text = text.replace(before, after)
    return text


def unrender_wp2l(installed_text: str) -> str:
    """The inverse of render_wp2l: apply WPL_PAIRS in REVERSE order as (after -> before), each with its declared count. Raises ValueError naming
    the pair on any mismatch. Line ends are normalised to LF. For the installed package the result is the tsr1 text (sha256
    STAGE1T_BASE_SHA256)."""
    text = installed_text.replace("\r\n", "\n")
    for i in range(len(WPL_PAIRS) - 1, -1, -1):
        before, after, count = WPL_PAIRS[i]
        found = text.count(after)
        if found != count:
            raise ValueError(f"wp2l unrender pair {i}: expected {count} occurrence(s) of {after[:90]!r}, found {found}")
        text = text.replace(after, before)
    return text


def wpl_pairs_sha256() -> str:
    """sha256 of the canonical serialisation of WPL_PAIRS (JSON, ASCII-escaped, no whitespace): pinned as WPL_PAIRS_SHA256."""
    blob = json.dumps([[b, a, c] for b, a, c in WPL_PAIRS], ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("ascii")).hexdigest()


# ---- a reference model of the rule (what the gate's first line computes; used by the suites) -------------------------------------------
def latch_refuses(state: "str | None") -> bool:
    """The first refusal of every copy of the gate: `not is_state(latch, 'off')`. Only the exact state off lets an edit through; on, unknown,
    unavailable, an empty text and a missing entity (None) all refuse."""
    return state != "off"
