#!/usr/bin/env python3
"""fw25: the declared scope delta of the firmware candidate, pinned in the code (review FW-R11).

THE DEFECT: a hand-written declaration of what the firmware candidate adds said SEVEN RAM-only runtime fields. The diff against the base adds EIGHT: `target_stop_noted` was missing from the list, and the list of
constants covered only one round of the lane. The integration stage would have copied a wrong count into the frozen scope record (the chain entry `fw25`).

THE CURE: the delta is declared once, here and in docs/dev/R1_WIRING.md, and this suite reads the header, the firmware YAML and that document as text and fails when they disagree:
  - the runtime record R1Runtime has 118 declaration lines: 110 before the lane plus the EIGHT RAM-only fields below; its `target_*` fields are exactly the three old ones plus the eight of the lane;
  - the constants `kTarget*` and `kReraise*` of the header are exactly one old constant (kTargetStopDebounceS) plus the EIGHT of the lane, each with its value;
  - the firmware YAML declares exactly TWO globals named gentle_rr_*, both RAM-only (restore_value: no, initial 0);
  - docs/dev/R1_WIRING.md names every field, global and constant of the delta, with the words EIGHT, TWO and EIGHT;
  - the same section says that the chain entry covers the WHOLE RANGE of the lane (from the merge of pull request 94 to the final firmware text: the eight commits of the lane, the three residual commits and the later minors of the
    independent review), and no longer carries the bare count 'ALL EIGHT commits', which went stale when the residual commits were added (review P96FW-1).
Change the declared lists below, the document and the chain entry TOGETHER with the code, never one alone. Nothing here compiles anything: the checks are text checks, each proved by broken copies of the three inputs
(a ninth field, a missing field, a third global, a global that is saved, a changed constant, a document that forgets one name).
What this suite does NOT see: whether the lane adds a Modbus read or write, an operation path, an include, an entity or a setting. The measured deltas of the chain entry carry that; the lane declares none (the diff of the
firmware YAML against the base adds only the two globals and the edits of the lambdas).
Reads files only. No hardware, no network, nothing is written.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _r1_host as H  # noqa: E402

CHK = H.Checker()
check = CHK.check

HEADER = ROOT / "firmware" / "include" / "ecco_r1_runtime.h"
YAML = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
DOC = ROOT / "docs" / "dev" / "R1_WIRING.md"

# ---- THE DECLARED DELTA (the numbers the chain entry fw25 must carry) ------------------------------------------------------------------------------------------------------------------------------
RUNTIME_DECL_LINES_BEFORE = 110  # declaration lines of struct R1Runtime in the base (merge commit of pull request 94)
LANE_FIELDS = (  # EIGHT RAM-only runtime fields, none saved, none published
    "target_stop_noted", "target_wait_have", "target_wait_start_ms", "target_wait_plan", "target_hold_ticks", "target_applies_have", "target_applies_ms", "target_applies_plan",
)
OLD_TARGET_FIELDS = ("target_stop_done", "target_seen", "target_seen_ms")
OLD_CONSTANTS = {"kTargetStopDebounceS": "20"}
LANE_CONSTANTS = {  # EIGHT constants
    "kTargetStopWaitS": "60", "kTargetAppliesMemoryMs": "90000", "kTargetHoldMaxTicks": "16",
    "kReraiseStableTicks": "20", "kReraiseMarginW": "1000", "kReraiseStepA": "20", "kReraiseSettleS": "90", "kReraiseSlewA": "40",
}
LANE_GLOBALS = ("gentle_rr_ok_ticks", "gentle_rr_step_a")  # TWO RAM-only globals of the firmware YAML
SECTION_START = "## The fw25 firmware candidate: its declared scope delta"
SECTION_END = "## Extending the firmware wiring (the chain rule)"
# what the document must say about the commits the chain entry covers (review P96FW-1): the whole range, not a count that goes stale (eight commits of the lane, then three residual ones, then the review minors)
RANGE_WORDS = ("covers the whole range of the lane", "from the merge of pull request 94 to the final firmware text", "the eight commits of the lane", "the three residual commits", "never copies a count from an older note")


def runtime_decl_lines(src: str) -> list[str]:
    """The declaration lines of struct R1Runtime (two-space indent, a ';' before any comment)."""
    i = src.index("struct R1Runtime {")
    j = src.index("\n};", i)
    return [ln for ln in src[i:j].split("\n")[1:] if re.match(r"^  [A-Za-z_]", ln) and ";" in ln.split("//")[0]]


def field_name(line: str) -> str:
    m = re.search(r"(\w+)(?:\[[^\]]*\])?\s*(?:=|;|,)", line.split("//")[0])
    return m.group(1) if m else ""


def header_constants(src: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in re.finditer(r"^(?:inline )?constexpr\s+[\w:]+\s+(k(?:Target|Reraise)\w*)\s*=\s*([^;]+);", src, re.M):
        out[m.group(1)] = m.group(2).strip()
    return out


def yaml_globals(text: str) -> dict[str, tuple[str, str, str]]:
    out: dict[str, tuple[str, str, str]] = {}
    for m in re.finditer(r"^  - id: (gentle_rr_\w+)\n    type: (\w+)\n    restore_value: (\w+)\n    initial_value: '([^']*)'", text, re.M):
        out[m.group(1)] = (m.group(2), m.group(3), m.group(4))
    return out


def scope_problems(header: str, yaml: str, doc: str) -> list[str]:
    """Every way the three texts disagree with the declared delta (empty = they agree)."""
    bad: list[str] = []
    lines = runtime_decl_lines(header)
    names = [field_name(ln) for ln in lines]
    if len(lines) != RUNTIME_DECL_LINES_BEFORE + len(LANE_FIELDS):
        bad.append(f"R1Runtime has {len(lines)} declaration lines, the declaration says {RUNTIME_DECL_LINES_BEFORE} + {len(LANE_FIELDS)}")
    target_fields = sorted(n for n in names if n.startswith("target_"))
    if target_fields != sorted(OLD_TARGET_FIELDS + LANE_FIELDS):
        bad.append(f"the target_* fields are {target_fields}")
    for n in LANE_FIELDS:
        if names.count(n) != 1:
            bad.append(f"the lane field {n} occurs {names.count(n)} times in R1Runtime")
    consts = header_constants(header)
    want = dict(OLD_CONSTANTS)
    want.update(LANE_CONSTANTS)
    if consts != want:
        bad.append(f"the kTarget*/kReraise* constants are {consts}")
    globs = yaml_globals(yaml)
    if sorted(globs) != sorted(LANE_GLOBALS):
        bad.append(f"the gentle_rr_* globals are {sorted(globs)}")
    for n, (_t, restore, init) in globs.items():
        if restore != "no" or init != "0":
            bad.append(f"the global {n} is not RAM-only with initial 0 ({restore}, {init})")
    if len(re.findall(r"^  - id: gentle_rr_", yaml, re.M)) != len(LANE_GLOBALS):
        bad.append("a gentle_rr_* id occurs more often than declared")
    for n in list(LANE_FIELDS) + list(LANE_CONSTANTS) + list(LANE_GLOBALS):
        if n not in doc:
            bad.append(f"the document does not name {n}")
    for word in ("EIGHT RAM-only runtime fields", "TWO RAM-only globals", "EIGHT new constants"):
        if word not in doc:
            bad.append(f"the document lacks the words '{word}'")
    bad.extend(range_problems(doc))
    return bad


def section(doc: str) -> str:
    """The text of the scope-delta section of the document, as one line of words (empty when the section is missing)."""
    i = doc.find(SECTION_START)
    j = doc.find(SECTION_END, i + 1) if i >= 0 else -1
    return re.sub(r"\s+", " ", doc[i:j]) if 0 <= i < j else ""


def range_problems(doc: str) -> list[str]:
    """The chain entry covers the whole range of the lane (review P96FW-1): the section must say so and must not carry a bare count of commits that went stale when the residual commits were added."""
    bad: list[str] = []
    sec = section(doc)
    if not sec:
        return ["the scope-delta section of the document was not found"]
    for phrase in RANGE_WORDS:
        if phrase not in sec:
            bad.append(f"the section lacks '{phrase}'")
    if "ALL EIGHT" in sec or re.search(r"covers (?:all )?(?:eight|8) commits", sec, re.I):
        bad.append("the section still says that the chain entry covers all eight commits (it is eleven and more: the range is what counts)")
    return bad


def main() -> None:
    header = HEADER.read_text(encoding="utf-8")
    yaml = YAML.read_text(encoding="utf-8")
    doc = DOC.read_text(encoding="utf-8")
    print("[1] the declared scope delta against the header, the firmware YAML and the document")
    problems = scope_problems(header, yaml, doc)
    check("the live texts agree with the declared delta (EIGHT runtime fields, TWO globals, EIGHT constants)", not problems, "; ".join(problems))
    check("the declaration counts: eight lane fields, eight lane constants, two lane globals, no name twice", len(LANE_FIELDS) == 8 and len(set(LANE_FIELDS)) == 8 and len(LANE_CONSTANTS) == 8 and len(LANE_GLOBALS) == 2)
    check("the old fields and the lane fields do not overlap", not (set(OLD_TARGET_FIELDS) & set(LANE_FIELDS)))
    check("each of the eight lane fields is declared in the header with a default value (RAM only, nothing to restore)",
          all(re.search(r"^  \w+ " + n + r" = [^;]*;", header, re.M) for n in LANE_FIELDS))

    print("[2] broken copies of the three texts: each must be caught")
    broken: list[tuple[str, str, str, str]] = []
    anchor = "  bool target_stop_noted = false;"
    broken.append(("a ninth RAM-only field", header.replace(anchor, "  uint8_t target_extra = 0;\n" + anchor, 1), yaml, doc))
    broken.append(("a ninth RAM-only field that is not called target_*", header.replace(anchor, "  uint8_t something_extra = 0;\n" + anchor, 1), yaml, doc))
    broken.append(("a lane field removed", header.replace(anchor + "  // fw25 (D7)", "  // fw25 (D7)", 1), yaml, doc))
    broken.append(("a constant changed", header.replace("constexpr uint8_t kTargetHoldMaxTicks = 16;", "constexpr uint8_t kTargetHoldMaxTicks = 17;", 1), yaml, doc))
    broken.append(("a constant added", header.replace("constexpr uint8_t kTargetHoldMaxTicks = 16;", "constexpr uint8_t kTargetHoldMaxTicks = 16;\nconstexpr uint8_t kReraiseExtraA = 5;", 1), yaml, doc))
    broken.append(("a third RAM-only global", header, yaml.replace("  - id: gentle_rr_step_a\n", "  - id: gentle_rr_third\n    type: uint8_t\n    restore_value: no\n    initial_value: '0'\n  - id: gentle_rr_step_a\n", 1), doc))
    broken.append(("a global that is saved across a reboot", header, yaml.replace("  - id: gentle_rr_ok_ticks\n    type: uint8_t\n    restore_value: no\n", "  - id: gentle_rr_ok_ticks\n    type: uint8_t\n    restore_value: yes\n", 1), doc))
    for n in list(LANE_FIELDS)[:1] + list(LANE_CONSTANTS)[:1] + list(LANE_GLOBALS)[:1]:
        broken.append((f"the document forgets {n}", header, yaml, doc.replace(n, "x_removed")))
    broken.append(("the document says seven fields", header, yaml, doc.replace("EIGHT RAM-only runtime fields", "SEVEN RAM-only runtime fields")))
    sec = doc.find(SECTION_START)
    end = doc.find(SECTION_END)
    broken.append(("the document without the section (as before this change)", header, yaml, doc[:sec] + doc[end:] if 0 <= sec < end else doc))
    # review P96FW-1: the sentence as it stood (the chain entry covers ALL EIGHT commits), and each phrase of the range put away
    old_doc = re.sub(r"Its chain entry covers the whole range of the lane.*?\n(?=The delta it declares is exactly this \()The delta it declares", "Its chain entry covers ALL EIGHT commits of the lane, and the delta it declares", doc, count=1, flags=re.S)
    broken.append(("the document with the old sentence 'covers ALL EIGHT commits of the lane'", header, yaml, old_doc))
    for phrase in RANGE_WORDS:
        broken.append((f"the document without the words '{phrase}'", header, yaml, doc.replace(phrase, "x_removed", 1)))
    broken.append(("the document with a bare count back ('covers eight commits')", header, yaml, doc.replace("the eight commits of the lane", "covers eight commits of the lane", 1)))
    for name, h, y, d in broken:
        check(f"caught: {name}", bool(scope_problems(h, y, d)) and (h, y, d) != (header, yaml, doc))
    CHK.finish("fw25 FW-R11: the declared scope delta (eight fields, two globals, eight constants) is pinned")


if __name__ == "__main__":
    main()
