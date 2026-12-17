"""The repository README names exactly the offline test roots of tools/offline_test_roots.txt (hafix round 3, item f).

The README used to describe the roots in prose and listed eight of the ten that the roots file holds (`tools/ha_stats/tests` and `tools/ui_rig/ecco_sim/tests` were added later), so a
reader who followed the README ran fewer suites than CI. The roots file is the ONE list (tools/run_offline_tests.py, CI and registry/tests/test_offline_suite_exit_codes.py read it); this suite
only proves that the README sentence that points at it names the same directories, the same number, and still names the file and the runner.

  [1] roots    the README sentence about the roots file lists exactly the directories of the file (no missing one, no extra one, no duplicate) and says how many there are
  [2] mutation the checker rejects a README sentence with one root dropped, one root invented and the number changed

Test-only. No Home Assistant, no network, no hardware. I/O: reads two repository files.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROOTS_FILE = ROOT / "tools" / "offline_test_roots.txt"
README = ROOT / "README.md"
FAILURES: list[str] = []
WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen"}


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def roots_of(text: str) -> list[str]:
    """The roots file's directories in file order (blank lines and whole-line comments ignored, the same rule as tools/run_offline_tests.py)."""
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]


def readme_problems(readme: str, roots: list[str]) -> list[str]:
    """What is wrong with the README sentence that points at tools/offline_test_roots.txt, judged against `roots`."""
    lines = [ln for ln in readme.splitlines() if "tools/offline_test_roots.txt" in ln]
    if len(lines) != 1:
        return [f"expected exactly one README line naming tools/offline_test_roots.txt, found {len(lines)}"]
    line = lines[0]
    m = re.search(r"\(([^()]*)\)", line)
    if not m:
        return ["the README line has no parenthesised list of the roots"]
    listed = re.findall(r"`([^`]+)`", m.group(1))
    bad = []
    if len(listed) != len(set(listed)):
        bad.append(f"a root is listed twice: {sorted(x for x in set(listed) if listed.count(x) > 1)}")
    if set(listed) != set(roots):
        bad.append(f"missing from the README: {sorted(set(roots) - set(listed))}; not in the roots file: {sorted(set(listed) - set(roots))}")
    word = WORDS.get(len(roots), str(len(roots)))
    if f"{word} directories" not in m.group(1):
        bad.append(f"the README does not say '{word} directories'")
    if "run_offline_tests.py" not in line:
        bad.append("the README line no longer names tools/run_offline_tests.py")
    return bad


roots = roots_of(ROOTS_FILE.read_text(encoding="utf-8"))
text = README.read_text(encoding="utf-8")
print("[1 roots]")
check("the roots file is not empty and holds no duplicate", len(roots) >= 10 and len(roots) == len(set(roots)), str(roots))
check("every root of the file exists as a directory", all((ROOT / r).is_dir() for r in roots), str([r for r in roots if not (ROOT / r).is_dir()]))
check("the README sentence names exactly the roots of tools/offline_test_roots.txt, says how many there are and still names the runner", not readme_problems(text, roots), str(readme_problems(text, roots)))
print("[2 mutation]")
line = next(ln for ln in text.splitlines() if "tools/offline_test_roots.txt" in ln)
drop = text.replace("`tools/ha_stats/tests`, ", "", 1)
check("the checker rejects a README with one root dropped", drop != text and bool(readme_problems(drop, roots)))
invent = text.replace("`ecco_core/tests`", "`ecco_core/tests`, `tools/not_a_root`", 1)
check("the checker rejects a README with an invented root", invent != text and bool(readme_problems(invent, roots)))
renum = text.replace(f"{WORDS[len(roots)]} directories", "eight directories", 1)   # the number the file holds now (eleven since the isolated Home Assistant harness root joined; it was the literal "ten")
check("the checker rejects a README that gives the wrong number", renum != text and bool(readme_problems(renum, roots)))
check("the checker rejects the OLD README sentence (eight roots, no count)", bool(readme_problems(text.replace(line, "- Test suites are plain `test_*.py` scripts. The directories to run are listed in one file, "
      "`tools/offline_test_roots.txt` (`registry/tests`, `home-assistant/tests`, `health/tests`, `influxdb`, `intelligence/tests`, `tools/tests`, `ecco_core/tests`, "
      "`custom_components/ecco_intelligence/tests`); `python tools/run_offline_tests.py --all` runs them all."), roots)))

if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print(f"  - {f}")
    sys.exit(1)
print(f"All checks passed (README test roots: {len(roots)} roots).")
