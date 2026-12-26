#!/usr/bin/env python3
"""fw25: the comments of the firmware candidate say what the code now does (review FW-R12).

THE DEFECT (no behaviour effect): after round 3 three comments were stale. The lease tick said the end waits until the stop is VERIFIED "at most 60 s": it is now 60 s per continuous stay at the target and 16 lease
ticks (4 minutes) per lease. The request comment of the re-raise said "otherwise nothing is asked", and the FW-R3 bullet of the header ended with "no request": since FW-R9 a step that cannot be made hands the plan's own
request to the ordinary rule, which refuses it and logs the reason.
The wording is corrected BEFORE the lab corpus is re-recorded, because every later edit of this text changes the firmware hash and forces another re-record.

THE TEST: reads the firmware YAML and the runtime header as text (no compile, no network, nothing written) and fails when
  - the comment above the wait of the lease tick lacks "60 s of one continuous stay" or "16 lease ticks (4 minutes)" or still has the old "at most 60 s (ecco_r1::r1_target_stop_wait)", or its numbers differ from the
    constants kTargetStopWaitS and kTargetHoldMaxTicks (and 16 ticks of 15 s = 4 minutes);
  - the comment above the request of the re-raise still says "otherwise nothing is asked this tick" or lacks the FW-R9 sentence;
  - the FW-R3 bullet of the header block ends in "no request." or lacks FW-R9, or the line on the not stable case lacks "(and a step can be made)";
  - the comment of r1_target_stop_mark does not mention the 60 s event of FW-R10;
  - the comment of the constant kTargetStopWaitS (header) lacks 'for one continuous stay at the target' or 'kTargetHoldMaxTicks lease ticks per lease', or still says 'from the first second the target was seen'
    (review P96FW-2: that count was replaced by the count of one continuous stay, and the lease total is kTargetHoldMaxTicks lease ticks).
Each check is proved by a broken copy (the old wording put back). Reads files only.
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

LEASE_TICK_S = 15  # the Gentle lease tick runs every 15 s


def between(text: str, start: str, end: str) -> str:
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(end, i)
    return text[i:j] if j >= 0 else ""


def squash(s: str) -> str:
    """The comment as one line of words (the line breaks and the comment markers do not matter)."""
    return re.sub(r"\s+", " ", re.sub(r"^\s*//", " ", s, flags=re.M)).strip()


def constant(header: str, name: str) -> int:
    m = re.search(r"^constexpr\s+\w+\s+" + name + r"\s*=\s*(\d+)", header, re.M)
    return int(m.group(1)) if m else -1


def comment_problems(header: str, yaml: str) -> list[str]:
    bad: list[str] = []
    wait = squash(between(yaml, "// fw25 (D7): at a plan target below the running slot's own target", "if (t.target_reached) {"))
    if not wait:
        bad.append("the comment of the wait of the lease tick was not found")
    hold = constant(header, "kTargetHoldMaxTicks")
    wait_s = constant(header, "kTargetStopWaitS")
    if f"at most {wait_s} s of one continuous stay at the target" not in wait:
        bad.append("the lease tick comment does not say 'at most <kTargetStopWaitS> s of one continuous stay at the target'")
    if f"at most {hold} lease ticks ({hold * LEASE_TICK_S // 60} minutes) at the target in all per lease" not in wait:
        bad.append("the lease tick comment does not say 'at most <kTargetHoldMaxTicks> lease ticks (<n> minutes) at the target in all per lease'")
    if "at most 60 s (ecco_r1::r1_target_stop_wait)" in wait:
        bad.append("the lease tick comment still has the old bound 'at most 60 s (ecco_r1::r1_target_stop_wait)'")
    if "writes the 60 s event" not in wait:
        bad.append("the lease tick comment does not say that the mark writes the 60 s event")
    req = squash(between(yaml, "// fw25 (RR1): after a forced decrease in this lease a RAISE is asked", "uint16_t rr_req"))
    if not req:
        bad.append("the comment of the request of the re-raise was not found")
    if "otherwise nothing is asked this tick" in req:
        bad.append("the request comment still says 'otherwise nothing is asked this tick'")
    if "(FW-R9)" not in req or "refuses it and logs the reason" not in req or "Until the margin is proven nothing is asked this tick (0)" not in req:
        bad.append("the request comment lacks the FW-R9 sentence or the margin sentence")
    block = squash(between(header, "//   * FW-R3 (review):", "// FW-R9 (review of the second round)"))
    if not block:
        bad.append("the FW-R3 bullet was not found")
    if block.rstrip().endswith("no request."):
        bad.append("the FW-R3 bullet still ends with 'no request.'")
    if "since FW-R9 (below), the plan's own request goes to that rule" not in block:
        bad.append("the FW-R3 bullet lacks the FW-R9 sentence")
    if "Not stable yet (and a step can be made): no request is made at all (0)" not in squash(between(header, "// Not stable", "// FW-R9 (review")):
        bad.append("the not-stable line does not say '(and a step can be made)'")
    const_line = next((ln for ln in header.split("\n") if ln.startswith("constexpr uint32_t kTargetStopWaitS")), "")
    const_comment = squash("//" + const_line.split("//", 1)[1]) if "//" in const_line else ""
    if not const_comment:
        bad.append("the comment of the constant kTargetStopWaitS was not found")
    if "for at most this long for one continuous stay at the target" not in const_comment:
        bad.append("the comment of kTargetStopWaitS does not say 'for at most this long for one continuous stay at the target'")
    if "for at most kTargetHoldMaxTicks lease ticks per lease" not in const_comment:
        bad.append("the comment of kTargetStopWaitS does not say 'for at most kTargetHoldMaxTicks lease ticks per lease'")
    if "from the first second the target was seen" in const_comment:
        bad.append("the comment of kTargetStopWaitS still counts 'from the first second the target was seen'")
    mark = squash(between(header, "// The lease tick has just read the battery at the plan target", "inline void r1_target_stop_mark"))
    if "NOT_VERIFIED event when the stay is already 60 s old (FW-R10)" not in mark:
        bad.append("the comment of r1_target_stop_mark does not mention the 60 s event (FW-R10)")
    return bad


def main() -> None:
    header = HEADER.read_text(encoding="utf-8")
    yaml = YAML.read_text(encoding="utf-8")
    print("[1] the comments against the code")
    problems = comment_problems(header, yaml)
    check("the comments of the lease tick, the re-raise request and the header say what the code does", not problems, "; ".join(problems))
    check("the numbers in the words are the constants: 60 s per stay, 16 lease ticks of 15 s are 4 minutes", constant(header, "kTargetStopWaitS") == 60 and constant(header, "kTargetHoldMaxTicks") == 16 and 16 * LEASE_TICK_S == 240)

    print("[2] the old wording put back: each must be caught")
    copies: list[tuple[str, str, str]] = []
    y = yaml.replace("Now this ONE end waits until the stop is VERIFIED: for at most 60 s of one continuous stay at the target (the clock restarts when the reading leaves the\n          // target) and for at most 16 lease ticks (4 minutes) at the target in all per lease (ecco_r1::r1_target_stop_wait)",
                     "Now this ONE end waits until the stop is VERIFIED, at most 60 s (ecco_r1::r1_target_stop_wait)", 1)
    copies.append(("the lease tick comment as before round 4", header, y))
    y = yaml.replace("for at most 16 lease ticks (4 minutes) at the target in all per lease", "for at most 15 lease ticks (4 minutes) at the target in all per lease", 1)
    copies.append(("the lease tick comment with another number of ticks", header, y))
    y = yaml.replace("Until the margin is proven nothing is asked this tick (0) and the plan stays unjudged", "otherwise nothing is asked this tick (0) and the plan stays unjudged", 1)
    copies.append(("the request comment as before round 4", header, y))
    y = yaml.replace("which refuses it and logs the\n            // reason (FW-R9).", "which refuses it.", 1)
    copies.append(("the request comment without the FW-R9 sentence", header, y))
    h = header.replace("gives 0 and, since FW-R9 (below), the plan's own request goes to that rule, which refuses it and logs the reason.", "no request.", 1)
    copies.append(("the FW-R3 bullet as before round 4", h, yaml))
    h = header.replace("Not stable yet (and a step can be made): no request", "Not stable: no request", 1)
    copies.append(("the not-stable line as before round 4", h, yaml))
    h = header.replace("write the NOT_VERIFIED event when the stay is already 60 s old\n// (FW-R10) and note", "note", 1)
    copies.append(("the comment of the mark without the 60 s event", h, yaml))
    h = header.replace("for one continuous stay at the target (the clock restarts when the reading leaves the target) and for at most kTargetHoldMaxTicks lease ticks per lease, while", "(from the first second the target was seen) while", 1)
    copies.append(("the comment of kTargetStopWaitS as before (from the first second the target was seen)", h, yaml))
    h = header.replace("and for at most kTargetHoldMaxTicks lease ticks per lease", "and for ever", 1)
    copies.append(("the comment of kTargetStopWaitS without the lease total", h, yaml))
    for name, h, y in copies:
        check(f"caught: {name}", (h, y) != (header, yaml) and bool(comment_problems(h, y)))
    CHK.finish("fw25 FW-R12: the comments say what the code now does")


if __name__ == "__main__":
    main()
