"""Advanced Configuration Stage 1, full target SOC range (post-export entry tsr1): the guarded TOU editor accepts a target SOC of 0 to 100 %
in whole 1 % steps on all six slots, as an exact, INVERTIBLE transformation layered on the acs1x text.

WHY. The editor refused every target SOC below max(the inverter's shutdown SOC, ECCO's minimum battery reserve): the owner's live floor
was 5 %, so a slot whose target SOC the owner wants at 0 % (for example when restoring a slot's original configuration after a
commissioning test) could not be edited, read back or restored through the scripts or the TOU Settings card. The floor was never a limit of
the slot itself: the firmware's `Manual Slot N Target SOC` numbers are 0..100 in steps of 1, the firmware's apply gate requires 0 <= soc <= 100,
the Manual Controls staging helpers are 0..100 in steps of 1 and the capability registry records `tou_slot_N_target_soc` with safe_min 0 and
safe_max 100. The slot's target SOC is a setting of its own and SEPARATE from ECCO's battery reserve, the inverter's shutdown SOC and the
battery's own protections, which are enforced elsewhere (the BMS, the inverter, ECCO's reserve logic) and are neither read nor changed here.

THE RULE THIS LAYER INSTALLS (the target_soc setting only; every other setting and every other guard is untouched):
  bound   A target SOC edit is allowed for a whole number 0..100 inclusive and refused otherwise (-1, 101, a fraction, a word, a blank or no
          value: the request parser yields -1 for anything that is not a whole number, and -1 is below the bound). A blank or missing value never
          becomes 0. The bound no longer reads the inverter shutdown SOC or the ECCO reserve at all: the three gate lines that did (shutdown
          unavailable, reserve unavailable, `want < lo`), the three variables behind them and the Review plan's `lo` are removed in every copy of
          the gate; the refusal reads "target SOC must be 0-100 % (whole numbers)" and the plan notice says what the range is and that the reserve,
          the shutdown SOC and the battery's own protections are separate and still apply.
  parse   The Review's request parser for a target SOC now refuses a fraction exactly as the power parser does (the value must equal its own
          integer part): with a floor at 0, the old parser would have turned "-0.5" or "0.4" into an accepted 0. It also refuses a boolean (false
          would read as 0 and true as 1): only a number or a numeric text is a request. Whole numbers parse as before.
  kept    Everything else byte for byte: the other three settings and their gates, the staged == live proof, the one quiet-window press, the
          firmware readback, the later reads, F1 / F2 and the lock on uncertainty. The reserve helper is never written (it is no longer even read).

WHAT THIS IS. render_tsr1() takes the acs1x package text (render_crossing(render_cyclic(render_stage1(<Stage 0 text>))), sha256 pinned here as
STAGE1X_BASE_SHA256 and in acs1x_transform.py as STAGE1X_SHA256) and applies an ordered list of EXACT (before, after, expected_count) text
replacements (TSR_PAIRS), the technique of acs_stage1_transform.py, acs1c_transform.py and acs1x_transform.py: each `before` must be present exactly
the declared number of times, otherwise ValueError names the pair. The result is the installed package (sha256 STAGE1T_SHA256). unrender_tsr1()
applies the pairs in reverse order as (after -> before) with the same exact counts and gives the acs1x text back. Every deletion is anchored on the
line that follows it, so the inverse is exact. The acs1x text is the rollback file of this change (it restores the old floor and keeps every other
gate); the acs1x notes about the crossing hold stand.

WHAT IT TOUCHES. Only: the four copies of the gate (three variable lines before `cur` and three refusal lines in each), the Review's target SOC
parse, the Review plan's `lo` variable and notice sentence, and the package header (the setting's description, the generation note, the Apply
description and the range note). Every pair anchors on lines that carry no reserved fallback / failback token, and this module spells none. No
firmware byte, no new register, no new write path, no new service call, no new entity. "The installed package" below means the package file at the
install path after this layer is installed; until then it is the candidate.

WHAT IT DOES NOT DO. No I/O (no file, no network, no Home Assistant, no hardware). It writes nothing. It does not change the firmware (whose
`Manual Slot N Target SOC` numbers and apply gate already accept 0..100), the capability registry (already 0..100), the Manual Controls helpers
(already 0..100) or any reserve, shutdown or BMS protection. Nothing is installed by this change and nothing is live-proven.
"""

from __future__ import annotations

import hashlib
import json

PACKAGE_REL = "home-assistant/packages/ecco_tou_target_soc_edit.yaml"
# sha256 (LF text) of the acs1x package the pairs apply to: acs1x_transform.STAGE1X_SHA256 (the package before tsr1).
STAGE1X_BASE_SHA256 = "850f10fda78071220521ab04d2ca46c43bbbed2649090502a0e9e82a02b71262"
# sha256 (LF text) of the installed package with the full target SOC range: render_tsr1(<the acs1x text>).
STAGE1T_SHA256 = "f52c77f3cfac7442b86dbe71c22f476c33e8ec2b8e029800ac423ee92ee9a35c"
# sha256 of the canonical serialisation of TSR_PAIRS (tsr_pairs_sha256()): a silent edit of any pair changes it.
TSR_PAIRS_SHA256 = "6fc54db937bd1eec749a697e88d940e4d12495135c86023b8920b57bf1abf1d1"

SOC_MIN = 0
SOC_MAX = 100
GATE_COPIES = ((12, 2), (16, 1), (24, 1))   # the four copies of the gate: Review and Apply (12 spaces), fresh read (16), last check (24)


def _ind(tmpl: str, spaces: int) -> str:
    """Fill the @I@ placeholders of a multi-line template with `spaces` spaces (the indent of the copy being edited)."""
    return tmpl.replace("@I@", " " * spaces)


# ---- the gate ----------------------------------------------------------------------------------------------------------------------
# The three variable lines the bound needed (the shutdown SOC, the reserve and their greater), followed by the `cur` line they sit before. Each
# anchor starts with the newline before the first line: a deeper-indented copy of the same line contains the shallower-indented text, the line
# start does not. The deletion is anchored on the start of the `cur` line, so the inverse (after -> before) is exact.
SHUTDOWN_LINE = "{% set shutdown = states('sensor.ecco_clock_dongle_ecco_battery_shutdown') | int(-1) %}"
RESERVE_LINE = "{% set reserve = states('input_number.ecco_minimum_reserve_soc') | int(-1) %}"
LO_LINE = "{% set lo = [shutdown, reserve] | max %}"
CUR_HEAD = "{% set cur = "
GATE_VARS_BEFORE = "\n@I@" + SHUTDOWN_LINE + "\n@I@" + RESERVE_LINE + "\n@I@" + LO_LINE + "\n@I@" + CUR_HEAD
GATE_VARS_AFTER = "\n@I@" + CUR_HEAD

# The refusal lines: two unavailable-input refusals and the range refusal that quoted both inputs; one range refusal remains.
REFUSE_SHUTDOWN = "inverter shutdown SOC unavailable"
REFUSE_RESERVE = "ECCO minimum battery reserve unavailable"
REFUSE_LO_OLD = "target SOC must be {{ lo }}-100 % (the greater of the inverter shutdown SOC {{ shutdown }} % and the ECCO reserve {{ reserve }} %)"
REFUSE_RANGE = "target SOC must be 0-100 % (whole numbers)"
GATE_REFUSE_BEFORE = ("\n@I@{% elif setting == 'target_soc' and shutdown < 0 %}" + REFUSE_SHUTDOWN
                      + "\n@I@{% elif setting == 'target_soc' and reserve < 0 %}" + REFUSE_RESERVE
                      + "\n@I@{% elif setting == 'target_soc' and (want < lo or want > 100) %}" + REFUSE_LO_OLD)
GATE_REFUSE_AFTER = "\n@I@{% elif setting == 'target_soc' and (want < 0 or want > 100) %}" + REFUSE_RANGE

# ---- the Review's request parser ------------------------------------------------------------------------------------------------------
# The target SOC branch of `want` read `value | int(-1)`, which Jinja's int filter extends to a float string (int(float('0.4')) is 0 and
# int(float('-0.5')) is 0). With the floor gone that would accept a fraction as 0: the branch now needs the value to equal its own integer part,
# as the power branch next to it does; a blank, a missing value and a word stay -1 (int and float both fall back to -1). A boolean is not a
# number either: int(False) is 0, so `false` would otherwise become an accepted 0 % (and `true` 1 %); it is refused like a word.
WANT_BEFORE = "{% if setting == 'target_soc' %}{{ value | int(-1) }}{% elif setting == 'power' %}"
WANT_AFTER = ("{% if setting == 'target_soc' %}{{ (value | int(-1)) if (value is not boolean and (value | float(-1)) == (value | int(-1))) else -1 }}"
              "{% elif setting == 'power' %}")

# ---- the Review's plan (the bound variable and the notice) ----------------------------------------------------------------------------
# `lo` fed only the notice sentence below it. Anchored on the next action's start so that the inverse is exact.
LO_VAR_BEFORE = (
    "\n              lo: >-\n"
    "                {{ [states('sensor.ecco_clock_dongle_ecco_battery_shutdown') | int(-1), states('input_number.ecco_minimum_reserve_soc') | int(-1)] | max }}\n"
    "          - action: input_text.set_value\n"
    "            target:\n"
    "              entity_id: input_text.ecco_cfg_edit_review\n"
    "            data:\n"
    "              value: \"{{ n }}|")
LO_VAR_AFTER = (
    "\n"
    "          - action: input_text.set_value\n"
    "            target:\n"
    "              entity_id: input_text.ecco_cfg_edit_review\n"
    "            data:\n"
    "              value: \"{{ n }}|")
NOTICE_HEAD = "{% if setting == 'target_soc' %}Allowed range "
NOTICE_OLD = "{{ lo }}-100 % (inverter shutdown SOC and ECCO reserve, re-read before applying). The fallback profile will then differ (DRIFT) until you Review and Save it."
NOTICE_NEW = ("0-100 %. This is the slot's own target; ECCO's battery reserve, the inverter's shutdown SOC and the battery's own protections are "
              "separate and still apply. The fallback profile will then differ (DRIFT) until you Review and Save it.")

# ---- the header ----------------------------------------------------------------------------------------------------------------------
HDR_SOC_BEFORE = "#   target_soc     TOU slot N target SOC (inverter register 267+N, %), bound max(inverter shutdown SOC, ECCO reserve)..100\n"
HDR_SOC_AFTER = ("#   target_soc     TOU slot N target SOC (inverter register 267+N, %), 0..100 in whole 1 % steps (tsr1: no lower bound from the\n"
                 "#                  ECCO reserve or the inverter shutdown SOC; those and the battery's own protections are separate)\n")

HDR_GEN_HEAD = ("# acs1x (2026-10-27): home-assistant/prototypes/acs-stage1/acs1x_transform.py then adds the midnight-crossing hold to that text (the\n"
                "# same technique, its own pins): the installed text is render_crossing(render_cyclic(render_stage1(Stage 0))).\n")
HDR_GEN_TAIL = "#\n"
HDR_GEN_BEFORE = HDR_GEN_HEAD + HDR_GEN_TAIL
HDR_GEN_AFTER = (HDR_GEN_HEAD
    + "# tsr1 (2026-12-07): home-assistant/prototypes/acs-stage1/tsr1_transform.py then opens the target SOC range to 0..100 on that text (the\n"
    "# same technique, its own pins): the installed text is render_tsr1(render_crossing(render_cyclic(render_stage1(Stage 0)))).\n"
    + HDR_GEN_TAIL)

HDR_APPLY_BEFORE = ("#   APPLY    script.ecco_cfg_apply_tou_slot_setting - re-runs the gate; waits for a fresh configuration read; re-reads the shutdown SOC\n"
                    "#            and the reserve; Loads; waits until the Manual Controls helper sync is at a fixed point; stages only the edited field;\n")
HDR_APPLY_AFTER = ("#   APPLY    script.ecco_cfg_apply_tou_slot_setting - re-runs the gate; waits for a fresh configuration read; Loads; waits until the\n"
                   "#            Manual Controls helper sync is at a fixed point; stages only the edited field;\n")

HDR_RANGE_BEFORE = ("# The target SOC range is max(inverter shutdown SOC, ECCO minimum battery reserve) .. 100, read fresh before the Apply; the\n"
                    "# reserve helper is only read, never changed.\n")
HDR_RANGE_AFTER = ("# The target SOC range is 0..100 in whole 1 % steps (tsr1): the slot's own target, separate from ECCO's battery reserve, the\n"
                   "# inverter's shutdown SOC and the battery's own protections, which still apply and are neither read nor changed here (the\n"
                   "# reserve helper is never written).\n")


def _pairs() -> "list[tuple[str, str, int]]":
    p: list[tuple[str, str, int]] = []
    p.append((HDR_SOC_BEFORE, HDR_SOC_AFTER, 1))
    p.append((HDR_GEN_BEFORE, HDR_GEN_AFTER, 1))
    p.append((HDR_APPLY_BEFORE, HDR_APPLY_AFTER, 1))
    p.append((HDR_RANGE_BEFORE, HDR_RANGE_AFTER, 1))
    p.append((WANT_BEFORE, WANT_AFTER, 1))
    for ind, count in GATE_COPIES:
        p.append((_ind(GATE_VARS_BEFORE, ind), _ind(GATE_VARS_AFTER, ind), count))
        p.append((_ind(GATE_REFUSE_BEFORE, ind), _ind(GATE_REFUSE_AFTER, ind), count))
    p.append((LO_VAR_BEFORE, LO_VAR_AFTER, 1))
    p.append((NOTICE_HEAD + NOTICE_OLD, NOTICE_HEAD + NOTICE_NEW, 1))
    return p


TSR_PAIRS: "list[tuple[str, str, int]]" = _pairs()


def render_tsr1(stage1x_text: str) -> str:
    """Apply TSR_PAIRS, in order, to the acs1x package text. Raises ValueError naming the pair if any `before` is present a different number of
    times than declared (so a changed acs1x text can never be silently half-transformed). Line ends are normalised to LF."""
    text = stage1x_text.replace("\r\n", "\n")
    for i, (before, after, count) in enumerate(TSR_PAIRS):
        found = text.count(before)
        if found != count:
            raise ValueError(f"tsr1 pair {i}: expected {count} occurrence(s) of {before[:90]!r}, found {found}")
        text = text.replace(before, after)
    return text


def unrender_tsr1(installed_text: str) -> str:
    """The inverse of render_tsr1: apply TSR_PAIRS in REVERSE order as (after -> before), each with its declared count. Raises ValueError naming
    the pair on any mismatch. Line ends are normalised to LF. For the installed package the result is the acs1x text (sha256
    STAGE1X_BASE_SHA256)."""
    text = installed_text.replace("\r\n", "\n")
    for i in range(len(TSR_PAIRS) - 1, -1, -1):
        before, after, count = TSR_PAIRS[i]
        found = text.count(after)
        if found != count:
            raise ValueError(f"tsr1 unrender pair {i}: expected {count} occurrence(s) of {after[:90]!r}, found {found}")
        text = text.replace(after, before)
    return text


def tsr_pairs_sha256() -> str:
    """sha256 of the canonical serialisation of TSR_PAIRS (JSON, ASCII-escaped, no whitespace): pinned as TSR_PAIRS_SHA256."""
    blob = json.dumps([[b, a, c] for b, a, c in TSR_PAIRS], ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("ascii")).hexdigest()


# ---- a reference model of the rule (what the gate computes, in plain Python; used by the suites) ---------------------------------------
def parse_request(value) -> int:
    """The Review's `want` for a target SOC request, as the template computes it: the value's integer part when it equals the value itself, else
    -1 (a fraction, a word, a blank, no value and a boolean are -1). Jinja's int filter reads a decimal string through float, and True / False
    are refused by the template's `is not boolean` test, so the model mirrors the filter: int(value), else int(float(value)), else the default;
    float(value) else the default."""
    def jint(v, default=-1):
        try:
            return int(v)
        except (TypeError, ValueError):
            try:
                return int(float(v))
            except (TypeError, ValueError):
                return default

    def jfloat(v, default=-1.0):
        try:
            return float(v)
        except (TypeError, ValueError):
            return default
    if isinstance(value, bool):
        return -1
    return jint(value) if jfloat(value) == jint(value) else -1


def allowed(want: int) -> bool:
    """The range rule of the gate: a whole number 0..100 inclusive (a value the request parser could not read is -1 and so is refused)."""
    return SOC_MIN <= want <= SOC_MAX
