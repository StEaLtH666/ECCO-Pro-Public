#!/usr/bin/env python3
"""Regression suite: tools/run_offline_tests.py (the CI test runner) fails closed and never silently runs nothing.

Covers the roots file (missing / empty / comment-only / absolute / backslash / '..' / drive / odd characters / duplicate /
nested / not a directory / symlinked), roots with no tests, `--root` naming an unlisted root, a run in which an early suite
fails or times out (later suites must still run, exit 1), and the real repository's own roots. Throw-away directories only.

Also the shards of a slow root (--shard K/N, --list-matrix-json, tools/offline_test_weights.json): the greedy split maths, the
fail-closed cases of the weights file and of the command line, a run of exactly one shard, N=1 equal to the old behaviour, the
default weight of an unknown suite, and, on the REAL repository, that every root's shards are an exact partition of its
discovered suites and that the three home-assistant/tests shards are balanced within 15 percent.
"""

from __future__ import annotations

import json
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import run_offline_tests as rot  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


PASS_SUITE = "import sys\nprint('hello')\nsys.exit(0)\n"
FAIL_SUITE = "import sys\nprint('BOOM-OUTPUT')\nsys.exit(3)\n"
HANG_SUITE = "import time\ntime.sleep(60)\n"


class Tree:
    def __init__(self, roots_text: str | None, files: dict[str, str] | None = None):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name).resolve()
        (self.repo / "tools").mkdir()
        if roots_text is not None:
            (self.repo / "tools" / "offline_test_roots.txt").write_text(roots_text, encoding="utf-8", newline="")
        for rel, text in (files or {}).items():
            p = self.repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        (self.repo / "tools" / "run_offline_tests.py").write_text((ROOT / "tools" / "run_offline_tests.py").read_text(encoding="utf-8"), encoding="utf-8")

    def cli(self, *args: str, timeout: int = 120) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", str(self.repo / "tools" / "run_offline_tests.py"), *args], cwd=self.repo,
                              capture_output=True, text=True, timeout=timeout)

    def close(self) -> None:
        self.tmp.cleanup()


def load_error(roots_text: str | None, files: dict[str, str] | None = None) -> str | None:
    t = Tree(roots_text, files)
    try:
        rot.load_roots(t.repo)
        return None
    except rot.RootsError as exc:
        return str(exc)
    finally:
        t.close()


GOOD = {"a/tests/test_one.py": PASS_SUITE, "a/tests/sub/test_two.py": PASS_SUITE, "a/tests/helper.py": "x = 1\n", "b/test_three.py": PASS_SUITE}

# ---------------------------------------------------------------------------
print("[1] The roots file fails closed")
# ---------------------------------------------------------------------------
check("missing roots file", load_error(None, GOOD) is not None)
check("empty roots file", load_error("", GOOD) is not None)
check("comment/blank-only roots file", load_error("# nothing\n\n   \n# more\n", GOOD) is not None)
for label, line in [("absolute path", "/etc"), ("Windows drive", "C:/x"), ("backslash", "a\\tests"), ("'..' component", "a/../b"),
                    ("leading '..'", "../a"), ("'.' component", "./a"), ("trailing slash", "a/tests/"), ("shell metacharacters", "a/tests; rm -rf x"),
                    ("command substitution", "$(id)"), ("space", "a tests"), ("leading dash", "-rf"), ("glob", "a/*"), ("double slash", "a//tests")]:
    check(f"bad root rejected: {label}", load_error(line + "\n", GOOD) is not None, line)
check("duplicate root rejected", load_error("a/tests\na/tests\n", GOOD) is not None)
check("nested roots rejected (suites would run twice)", load_error("a\na/tests\n", GOOD) is not None)
check("nested roots rejected in the other order", load_error("a/tests\na\n", GOOD) is not None)
check("sibling roots sharing a name prefix are NOT nested", load_error("a/tests\na/tests2\n", {**GOOD, "a/tests2/test_x.py": PASS_SUITE}) is None)
check("root that does not exist", load_error("nope\n", GOOD) is not None)
check("root that is a file", load_error("a/tests/helper.py\n", GOOD) is not None)

t = Tree("# comment\r\n\r\na/tests\r\n  b  \r\n", GOOD)
try:
    check("CRLF line endings, comments, blank lines and padding are accepted", rot.load_roots(t.repo) == ["a/tests", "b"], str(rot.load_roots(t.repo)))
finally:
    t.close()

LINKS = True
t = Tree("link\n", GOOD)
try:
    target = t.repo / "b"
    link = t.repo / "link"
    try:
        os.symlink(target, link, target_is_directory=True)
    except OSError:
        LINKS = False
        if os.name == "nt":
            LINKS = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True).returncode == 0
    if LINKS:
        try:
            rot.load_roots(t.repo)
            check("a symlinked/junctioned root is rejected", False)
        except rot.RootsError:
            check("a symlinked/junctioned root is rejected", True)
    else:
        print("  SKIP  no symlink/junction privilege here; the Linux CI runner exercises this case")
        if os.name == "posix":
            check("symlinks can be created on this POSIX host", False)
finally:
    t.close()

# ---------------------------------------------------------------------------
print("[2] Discovery: only test_*.py, sorted, recursive; a root with no tests is an error")
# ---------------------------------------------------------------------------
t = Tree("a/tests\nb\n", GOOD)
try:
    check("discovers test_*.py recursively, sorted, repo-relative POSIX, ignoring helpers",
          rot.discover("a/tests", t.repo) == ["a/tests/sub/test_two.py", "a/tests/test_one.py"], str(rot.discover("a/tests", t.repo)))
finally:
    t.close()
t = Tree("empty\n", {"empty/readme.txt": "x", "empty/helper.py": "x=1\n"})
try:
    try:
        rot.discover("empty", t.repo)
        check("a root containing no test_*.py is an error", False)
    except rot.RootsError:
        check("a root containing no test_*.py is an error", True)
    p = t.cli("--root", "empty")
    check("CLI --root on a root with no tests exits 2 (not 0)", p.returncode == 2 and "no test_*.py" in p.stderr, f"{p.returncode} {p.stderr!r}")
    p = t.cli("--list-roots-json")
    check("CLI --list-roots-json also refuses a root with no tests (no empty CI matrix leg)", p.returncode == 2, f"{p.returncode}")
finally:
    t.close()

# ---------------------------------------------------------------------------
print("[3] CLI behaviour")
# ---------------------------------------------------------------------------
t = Tree("a/tests\nb\n", GOOD)
try:
    p = t.cli("--list-roots-json")
    check("--list-roots-json prints the roots as a JSON array of strings", p.returncode == 0 and json.loads(p.stdout) == ["a/tests", "b"], p.stdout)
    p = t.cli("--root", "c")
    check("--root naming an UNLISTED root exits 2", p.returncode == 2 and "not listed" in p.stderr, p.stderr)
    p = t.cli("--root", "../etc")
    check("--root '../etc' exits 2", p.returncode == 2)
    p = t.cli("--root", "b")
    check("--root b runs only b's suites and exits 0", p.returncode == 0 and "b/test_three.py" in p.stdout and "a/tests" not in p.stdout.split("Running", 1)[1].split("\n", 1)[1], p.stdout)
    p = t.cli("--all")
    check("--all runs every root's suites (3) and exits 0", p.returncode == 0 and "3/3 passed" in p.stdout, p.stdout)
finally:
    t.close()

t = Tree("s\n", {"s/test_a_fails.py": FAIL_SUITE, "s/test_b_passes.py": PASS_SUITE, "s/test_c_hangs.py": HANG_SUITE, "s/test_d_passes.py": PASS_SUITE})
try:
    p = t.cli("--root", "s", "--timeout", "3", "--parallel", "2", timeout=120)
    out = p.stdout
    check("a failing suite and a timing-out suite give exit 1", p.returncode == 1, f"{p.returncode} {out}")
    check("every suite still ran after the first failure (2 passed of 4)", "2/4 passed" in out and "ok" in out and "test_d_passes.py" in out, out)
    check("the failing suite's output is shown", "BOOM-OUTPUT" in out and "exit 3" in out, out)
    check("a hung suite is reported as TIMEOUT (and does not hang the runner)", "TIMEOUT" in out, out)
finally:
    t.close()

# ---------------------------------------------------------------------------
print("[4] The real repository")
# ---------------------------------------------------------------------------
roots = rot.load_roots(ROOT)
check("the real roots file loads", bool(roots), str(roots))
check("the real roots include the Intelligence and tools suites", "intelligence/tests" in roots and "tools/tests" in roots, str(roots))
counts = {r: len(rot.discover(r, ROOT)) for r in roots}
check("every real root has at least one suite", all(c >= 1 for c in counts.values()), str(counts))
check("this suite is discovered under the real tools/tests root", "tools/tests/test_run_offline_tests.py" in rot.discover("tools/tests", ROOT))
check("the real roots are valid CI-matrix strings", all(rot.ROOT_RE.match(r) for r in roots))

# ---------------------------------------------------------------------------
print("[5] Shard maths: greedy longest-processing-time, pure and deterministic")
# ---------------------------------------------------------------------------


def plan_of(shards: dict | None = None, default: float = 300, weights: dict | None = None) -> rot.ShardPlan:
    return rot.ShardPlan(dict(shards or {}), default, dict(weights or {}))


def loads_of(plan: rot.ShardPlan, shards: list[list[str]]) -> list[float]:
    return [sum(rot.weight_of(plan, s) for s in shard) for shard in shards]


def raises_shard_error(fn) -> bool:
    try:
        fn()
    except rot.ShardError:
        return True
    return False


def P(name: str) -> str:
    return f"r/test_{name}.py"


plan = plan_of(weights={P("a"): 10, P("b"): 7, P("c"): 6, P("d"): 5, P("e"): 4})
suites5 = [P(x) for x in "abcde"]
shards = rot.assign_shards(suites5, plan, 2)
check("LPT by hand: weights 10,7,6,5,4 into 2 shards give {a,d} (15) and {b,c,e} (17)",
      shards == [[P("a"), P("d")], [P("b"), P("c"), P("e")]], str(shards))
check("the shard weights are summed as the plan says", loads_of(plan, shards) == [15, 17])
check("the same shards whatever order the suites are given in",
      all(rot.assign_shards(order, plan, 2) == shards
          for order in (suites5[::-1], suites5[2:] + suites5[:2], sorted(suites5, key=lambda s: rot.weight_of(plan, s)))))
check("repeated calls give identical shards", rot.assign_shards(suites5, plan, 2) == rot.assign_shards(suites5, plan, 2))
check("N=1 puts every suite in the one shard, in path order (the old behaviour)", rot.assign_shards(suites5, plan, 1) == [sorted(suites5)])

equal = [P(f"t{i}") for i in range(1, 6)]
shards = rot.assign_shards(equal, plan_of(weights={s: 1 for s in equal}), 2)
check("equal weights: ties go to the lowest shard index, then by path (t1,t3,t5 | t2,t4)",
      shards == [[P("t1"), P("t3"), P("t5")], [P("t2"), P("t4")]], str(shards))
check("shards come back in path order, not weight order", all(sh == sorted(sh) for sh in rot.assign_shards(suites5, plan, 3)))

plan = plan_of(default=300, weights={P("big"): 1000})
names = [P(x) for x in ("big", "x", "y", "z")]
shards = rot.assign_shards(names, plan, 2)
check("a suite without a weight weighs default_weight_s: big (1000) against x,y,z at 300 each",
      shards == [[P("big")], [P("x"), P("y"), P("z")]], str(shards))
check("an unknown suite and the same suite listed at the default weight are placed identically",
      rot.assign_shards(names, plan_of(default=300, weights={P("big"): 1000, P("x"): 300, P("y"): 300, P("z"): 300}), 2) == shards)
shards = rot.assign_shards(names, plan_of(default=500, weights={P("big"): 1000}), 2)
check("default_weight_s really drives the placement (500 each: big,z | x,y)", shards == [[P("big"), P("z")], [P("x"), P("y")]], str(shards))
check("a weights entry naming no suite of the list is simply ignored",
      rot.assign_shards(names, plan_of(default=300, weights={P("big"): 1000, P("gone"): 99999}), 2) == rot.assign_shards(names, plan, 2))

check("more shards than suites is an error", raises_shard_error(lambda: rot.assign_shards(suites5, plan, 6)))
check("zero shards is an error", raises_shard_error(lambda: rot.assign_shards(suites5, plan, 0)))
check("as many shards as suites gives every shard exactly one suite", [len(s) for s in rot.assign_shards(suites5, plan, 5)] == [1] * 5)

rng = random.Random(20261224)
bad_trial = ""
for trial in range(400):
    count = rng.randint(1, 40)
    trial_suites = [f"r/test_{i:02d}.py" for i in range(count)]
    trial_plan = plan_of(default=rng.choice([1, 300, 500]), weights={s: rng.choice([1, 2, 5, 30, 300, 1200, 4000]) for s in trial_suites if rng.random() < 0.8})
    n = rng.randint(1, count)
    got = rot.assign_shards(trial_suites, trial_plan, n)
    flat = [s for shard in got for s in shard]
    loads = loads_of(trial_plan, got)
    heaviest = max(rot.weight_of(trial_plan, s) for s in trial_suites)
    problems = []
    if len(got) != n or not all(got):
        problems.append("wrong shard count or an empty shard")
    if sorted(flat) != sorted(trial_suites) or len(set(flat)) != len(flat):
        problems.append("not an exact partition")
    if max(loads) > sum(loads) / n + heaviest:
        problems.append("heaviest shard beyond the greedy bound")
    if got != rot.assign_shards(trial_suites[::-1], trial_plan, n):
        problems.append("depends on input order")
    if problems:
        bad_trial = f"trial {trial} ({count} suites, {n} shards): {problems}"
        break
check("400 random cases: always an exact partition into n non-empty shards, within the greedy bound, independent of input order",
      not bad_trial, bad_trial)

decl_plan = plan_of(shards={"r": 3}, weights={P(x): 10 for x in "abcdef"})
r_suites = [P(x) for x in "abcdef"]
check("select_shard returns shard k of the declared n and the union of k=1..n is every suite exactly once",
      sorted(s for k in (1, 2, 3) for s in rot.select_shard("r", r_suites, decl_plan, k, 3)) == sorted(r_suites))
check("select_shard refuses an N that differs from the declared count (3 declared, 2 asked)", raises_shard_error(lambda: rot.select_shard("r", r_suites, decl_plan, 1, 2)))
check("select_shard refuses N=1 for a root that declares 3 (no silent whole-root run in a shard job)", raises_shard_error(lambda: rot.select_shard("r", r_suites, decl_plan, 1, 1)))
check("select_shard refuses N=2 for a root that declares nothing (count 1)", raises_shard_error(lambda: rot.select_shard("other", r_suites, decl_plan, 1, 2)))
check("select_shard accepts 1/1 for a root that declares nothing and returns every suite in path order",
      rot.select_shard("other", r_suites[::-1], decl_plan, 1, 1) == sorted(r_suites))
check("a declared count above the number of suites is refused", raises_shard_error(lambda: rot.declared_shards("r", r_suites[:2], decl_plan)))
for spec, ok_ in [("1/3", True), ("3/3", True), ("2/3", True), ("0/3", False), ("4/3", False), ("1/0", False), ("1/", False), ("/3", False), ("1-3", False),
                  ("a/b", False), ("1/3 ", False), (" 1/3", False), ("1/3\n", False), ("01/3", False), ("-1/3", False), ("1/3/3", False), ("", False),
                  ("1.0/3", False), ("1/10000", False), ("\uff11/\uff13", False)]:
    try:
        parsed = rot.parse_shard(spec)
        good = ok_ and parsed == (int(spec.split("/")[0]), int(spec.split("/")[1]))
    except rot.ShardError:
        good = not ok_
    check(f"--shard spec {spec!r} is {'accepted' if ok_ else 'rejected'}", good)

# ---------------------------------------------------------------------------
print("[6] The weights file fails closed; a weight naming no suite is ignored")
# ---------------------------------------------------------------------------
WGOOD_DOC = {"shards": {"a/tests": 2}, "default_weight_s": 300, "weights": {"a/tests/test_one.py": 10, "a/tests/sub/test_two.py": 20}}
WGOOD = json.dumps(WGOOD_DOC)
WEIGHTS_REL = "tools/offline_test_weights.json"


def weights_error(text: str | None, roots_text: str = "a/tests\nb\n") -> str | None:
    files = dict(GOOD)
    if text is not None:
        files[WEIGHTS_REL] = text
    t = Tree(roots_text, files)
    try:
        rot.load_weights(rot.load_roots(t.repo), t.repo)
        return None
    except rot.ShardError as exc:
        return str(exc)
    finally:
        t.close()


def variant(**over) -> str:
    return json.dumps({**WGOOD_DOC, **over})


check("a well-formed weights file loads", weights_error(WGOOD) is None, str(weights_error(WGOOD)))
t = Tree("a/tests\nb\n", {**GOOD, WEIGHTS_REL: WGOOD.replace(",", ",\r\n")})
try:
    loaded = rot.load_weights(rot.load_roots(t.repo), t.repo)
    check("the loaded plan carries the declared counts, the default weight and the weights (CRLF is fine)",
          loaded == rot.ShardPlan({"a/tests": 2}, 300, {"a/tests/test_one.py": 10, "a/tests/sub/test_two.py": 20}), str(loaded))
finally:
    t.close()
check("an empty shards object and an empty weights object are valid", weights_error(variant(shards={}, weights={})) is None)
check("fractional and boundary weights are valid", weights_error(variant(weights={"a/tests/test_one.py": 0.5, "a/tests/sub/test_two.py": 1000000})) is None)
check("a weight (or a shard entry's weight) naming no existing suite is ignored without any error",
      weights_error(variant(weights={"a/tests/test_deleted.py": 5, "nowhere/test_x.py": 7})) is None)

BAD_WEIGHTS: list[tuple[str, str | None]] = [
    ("missing file", None), ("empty file", ""), ("not JSON", "{"), ("trailing garbage", WGOOD + " x"), ("JSON array", "[]"), ("JSON string", '"x"'),
    ("JSON null", "null"), ("missing key 'weights'", json.dumps({"shards": {}, "default_weight_s": 300})),
    ("missing key 'shards'", json.dumps({"default_weight_s": 300, "weights": {}})),
    ("missing key 'default_weight_s'", json.dumps({"shards": {}, "weights": {}})),
    ("unknown extra key", variant(extra=1)), ("misspelt key", variant(shard={"a/tests": 2}).replace('"shards": {"a/tests": 2}, ', "")),
    ("non-ASCII character", variant(weights={"a/tests/test_\u00e9.py": 5})), ("UTF-8 byte order mark", "\ufeff" + WGOOD),
    ("duplicate top-level key", '{"shards": {}, "shards": {}, "default_weight_s": 300, "weights": {}}'),
    ("duplicate weight key", '{"shards": {}, "default_weight_s": 300, "weights": {"a/tests/test_one.py": 1, "a/tests/test_one.py": 2}}'),
    ("NaN weight", '{"shards": {}, "default_weight_s": 300, "weights": {"a/tests/test_one.py": NaN}}'),
    ("Infinity weight", '{"shards": {}, "default_weight_s": 300, "weights": {"a/tests/test_one.py": Infinity}}'),
    ("negative Infinity weight", '{"shards": {}, "default_weight_s": 300, "weights": {"a/tests/test_one.py": -Infinity}}'),
    ("NaN default", '{"shards": {}, "default_weight_s": NaN, "weights": {}}'),
    ("weight 0", variant(weights={"a/tests/test_one.py": 0})), ("negative weight", variant(weights={"a/tests/test_one.py": -5})),
    ("string weight", variant(weights={"a/tests/test_one.py": "10"})), ("boolean weight", variant(weights={"a/tests/test_one.py": True})),
    ("null weight", variant(weights={"a/tests/test_one.py": None})), ("list weight", variant(weights={"a/tests/test_one.py": [10]})),
    ("object weight", variant(weights={"a/tests/test_one.py": {"s": 10}})), ("absurdly large weight", variant(weights={"a/tests/test_one.py": 10 ** 9})),
    ("weights not an object", variant(weights=[])), ("weights null", variant(weights=None)),
    ("empty weight key", variant(weights={"": 5})), ("backslash weight key", variant(weights={"a\\tests\\test_one.py": 5})),
    ("absolute weight key", variant(weights={"/a/tests/test_one.py": 5})), ("padded weight key", variant(weights={" a/tests/test_one.py": 5})),
    ("weight key with a trailing newline", variant(weights={"a/tests/test_one.py\n": 5})),
    ("default weight 0", variant(default_weight_s=0)), ("negative default weight", variant(default_weight_s=-1)),
    ("string default weight", variant(default_weight_s="300")), ("boolean default weight", variant(default_weight_s=True)),
    ("null default weight", variant(default_weight_s=None)),
    ("shards not an object", variant(shards=[])), ("shards null", variant(shards=None)),
    ("shard count 0", variant(shards={"a/tests": 0})), ("negative shard count", variant(shards={"a/tests": -1})),
    ("fractional shard count", variant(shards={"a/tests": 2.5})), ("float shard count 2.0", variant(shards={"a/tests": 2.0})),
    ("string shard count", variant(shards={"a/tests": "2"})), ("boolean shard count", variant(shards={"a/tests": True})),
    ("null shard count", variant(shards={"a/tests": None})), ("shard count above the sane maximum", variant(shards={"a/tests": 65})),
    ("shards entry for a root the roots file does not list", variant(shards={"c/tests": 2})),
    ("shards entry with a misspelt root", variant(shards={"a/test": 2})),
]
for label, text in BAD_WEIGHTS:
    err = weights_error(text)
    check(f"weights file rejected: {label}", err is not None, "accepted")

# ---------------------------------------------------------------------------
print("[7] CLI: --shard runs exactly its shard; every wrong command line exits 2 with nothing run")
# ---------------------------------------------------------------------------
RAN_SUITE = "import os\nopen('ran_' + os.path.basename(__file__) + '.txt', 'w').write('x')\n"
SHARD_WEIGHTS = {"shards": {"s": 2}, "default_weight_s": 300, "weights": {"s/test_a.py": 100, "s/test_b.py": 60, "s/test_c.py": 50, "s/test_d.py": 40}}
SHARD_FILES = {"s/test_a.py": RAN_SUITE, "s/test_b.py": RAN_SUITE, "s/test_c.py": RAN_SUITE, "s/test_d.py": RAN_SUITE, "t/test_x.py": RAN_SUITE,
               WEIGHTS_REL: json.dumps(SHARD_WEIGHTS)}


def ran(t: Tree) -> list[str]:
    return sorted(p.name[len("ran_"):-len(".py.txt")] for p in t.repo.glob("ran_*.txt"))


t = Tree("s\nt\n", SHARD_FILES)
try:
    p = t.cli("--root", "s", "--shard", "1/2")
    check("--root s --shard 1/2 runs exactly the suites LPT puts there (a and d) and exits 0",
          p.returncode == 0 and ran(t) == ["test_a", "test_d"] and "2/2 passed" in p.stdout and "[shard 1/2]" in p.stdout, f"{p.returncode} {ran(t)} {p.stdout}")
    for f in t.repo.glob("ran_*.txt"):
        f.unlink()
    p = t.cli("--root", "s", "--shard", "2/2")
    check("--root s --shard 2/2 runs the other two (b and c) and exits 0", p.returncode == 0 and ran(t) == ["test_b", "test_c"], f"{p.returncode} {ran(t)} {p.stdout}")
    for f in t.repo.glob("ran_*.txt"):
        f.unlink()
    p = t.cli("--root", "s")
    check("--root s WITHOUT --shard still runs the whole root (the old behaviour), although the file declares 2 shards",
          p.returncode == 0 and ran(t) == ["test_a", "test_b", "test_c", "test_d"] and "[shard" not in p.stdout, f"{p.returncode} {ran(t)} {p.stdout}")
    for f in t.repo.glob("ran_*.txt"):
        f.unlink()
    p = t.cli("--root", "t", "--shard", "1/1")
    check("--root t --shard 1/1 on an unsplit root runs its one suite", p.returncode == 0 and ran(t) == ["test_x"], f"{p.returncode} {ran(t)} {p.stdout}")
    for f in t.repo.glob("ran_*.txt"):
        f.unlink()
    p_old = t.cli("--root", "t")
    old_lines = sorted(l.split()[-1] for l in p_old.stdout.splitlines() if l.startswith("ok"))
    p_new = t.cli("--root", "t", "--shard", "1/1")
    new_lines = sorted(l.split()[-1] for l in p_new.stdout.splitlines() if l.startswith("ok"))
    check("N=1 equals the old behaviour: same suites, same result, same summary", p_old.returncode == p_new.returncode == 0 and old_lines == new_lines == ["t/test_x.py"]
          and p_old.stdout.splitlines()[-1].split(" in ")[0] == p_new.stdout.splitlines()[-1].split(" in ")[0], f"{p_old.stdout!r} {p_new.stdout!r}")
    for f in t.repo.glob("ran_*.txt"):
        f.unlink()
    p = t.cli("--all")
    check("--all runs every suite of every root, whole (5 suites)", p.returncode == 0 and len(ran(t)) == 5 and "5/5 passed" in p.stdout, f"{p.returncode} {ran(t)}")
    for f in t.repo.glob("ran_*.txt"):
        f.unlink()

    WRONG = [
        ("--shard without --root (with --all)", ["--all", "--shard", "1/2"]),
        ("--shard with --list-roots-json", ["--list-roots-json", "--shard", "1/2"]),
        ("--shard with --list-matrix-json", ["--list-matrix-json", "--shard", "1/2"]),
        ("N=3 for a root that declares 2", ["--root", "s", "--shard", "1/3"]),
        ("N=1 for a root that declares 2 (would run a subset-sized job as if whole)", ["--root", "s", "--shard", "1/1"]),
        ("N=2 for a root that declares nothing", ["--root", "t", "--shard", "1/2"]),
        ("K=0", ["--root", "s", "--shard", "0/2"]), ("K above N", ["--root", "s", "--shard", "3/2"]), ("N=0", ["--root", "s", "--shard", "1/0"]),
        ("not K/N", ["--root", "s", "--shard", "first"]), ("dash instead of slash", ["--root", "s", "--shard", "1-2"]),
        ("padded spec", ["--root", "s", "--shard", "1/2 "]), ("leading zero", ["--root", "s", "--shard", "01/2"]), ("empty spec", ["--root", "s", "--shard", ""]),
        ("negative K", ["--root", "s", "--shard=-1/2"]), ("an unlisted root", ["--root", "nope", "--shard", "1/1"]),
    ]
    for label, argv in WRONG:
        p = t.cli(*argv)
        check(f"exit 2 and nothing run: {label}", p.returncode == 2 and not ran(t) and "Running" not in p.stdout, f"{p.returncode} {ran(t)} {p.stdout!r} {p.stderr!r}")
finally:
    t.close()

for label, files, whole_file_is_bad in [
    ("a missing weights file", {k: v for k, v in SHARD_FILES.items() if k != WEIGHTS_REL}, True),
    ("a malformed weights file", {**SHARD_FILES, WEIGHTS_REL: "{"}, True),
    ("a weights file with a bad weight", {**SHARD_FILES, WEIGHTS_REL: json.dumps({**SHARD_WEIGHTS, "weights": {"s/test_a.py": -1}})}, True),
    ("a shards entry for an unlisted root", {**SHARD_FILES, WEIGHTS_REL: json.dumps({**SHARD_WEIGHTS, "shards": {"s": 2, "u": 2}})}, True),
    # s asks for more shards than it has suites: every command about s and the matrix must refuse; root t (declares nothing) is unaffected
    ("a shard count above the number of suites", {**SHARD_FILES, WEIGHTS_REL: json.dumps({**SHARD_WEIGHTS, "shards": {"s": 5}})}, False),
]:
    t = Tree("s\nt\n", files)
    try:
        argvs = [["--root", "s", "--shard", "1/2"], ["--root", "s", "--shard", "1/5"], ["--list-matrix-json"]]
        if whole_file_is_bad:
            argvs.append(["--root", "t", "--shard", "1/1"])
        for argv in argvs:
            p = t.cli(*argv)
            check(f"exit 2, nothing run, with {label}: {' '.join(argv)}", p.returncode == 2 and not ran(t) and "Running" not in p.stdout and "ERROR" in p.stderr,
                  f"{p.returncode} {ran(t)} {p.stdout!r} {p.stderr!r}")
        p = t.cli("--list-roots-json")
        check(f"--list-roots-json and plain --root do not need the weights file ({label})",
              p.returncode == 0 and json.loads(p.stdout) == ["s", "t"] and t.cli("--root", "t").returncode == 0, f"{p.returncode} {p.stderr!r}")
    finally:
        t.close()

# ---------------------------------------------------------------------------
print("[8] --list-matrix-json: one leg per root, one per shard of a split root, in roots-file order")
# ---------------------------------------------------------------------------
STALE = variant(weights={"a/tests/test_one.py": 10, "a/tests/test_deleted.py": 5, "nowhere/test_x.py": 7})
t = Tree("a/tests\nb\n", {**GOOD, WEIGHTS_REL: STALE})
try:
    p = t.cli("--list-matrix-json")
    want =[{"root": "a/tests", "shard": "1/2", "name": "a/tests 1/2"}, {"root": "a/tests", "shard": "2/2", "name": "a/tests 2/2"},
            {"root": "b", "shard": "1/1", "name": "b"}]
    check("the matrix is [a/tests 1/2, a/tests 2/2, b] with names 'root K/N' (just 'root' when N is 1)", p.returncode == 0 and json.loads(p.stdout) == want, p.stdout)
    check("the matrix is one line of JSON", len(p.stdout.strip().splitlines()) == 1)
    check("every matrix value is restricted to [A-Za-z0-9_./ -]", all(re.fullmatch(r"[A-Za-z0-9_./ -]+", v) for leg in json.loads(p.stdout) for v in leg.values()))
    check("the legs' shard values are accepted by the runner's own parser", all(rot.parse_shard(leg["shard"]) for leg in json.loads(p.stdout)))
    check("a stale weights entry produces no warning on stderr", p.stderr == "", p.stderr)
    p = t.cli("--list-roots-json")
    check("--list-roots-json is unchanged beside it", p.returncode == 0 and json.loads(p.stdout) == ["a/tests", "b"], p.stdout)
finally:
    t.close()
t = Tree("b\na/tests\n", {**GOOD, WEIGHTS_REL: WGOOD})
try:
    p = t.cli("--list-matrix-json")
    check("roots-file order is kept (b first, then the two a/tests shards)", p.returncode == 0 and [leg["name"] for leg in json.loads(p.stdout)] == ["b", "a/tests 1/2", "a/tests 2/2"], p.stdout)
finally:
    t.close()
t = Tree("a/tests\nb\n", {**GOOD, WEIGHTS_REL: json.dumps({"shards": {}, "default_weight_s": 300, "weights": {}})})
try:
    p = t.cli("--list-matrix-json")
    check("with no split root every leg is root 1/1 named just the root", p.returncode == 0 and json.loads(p.stdout) ==
          [{"root": "a/tests", "shard": "1/1", "name": "a/tests"}, {"root": "b", "shard": "1/1", "name": "b"}], p.stdout)
finally:
    t.close()
t = Tree("empty\n", {"empty/readme.txt": "x", WEIGHTS_REL: json.dumps({"shards": {}, "default_weight_s": 300, "weights": {}})})
try:
    p = t.cli("--list-matrix-json")
    check("--list-matrix-json refuses a root with no tests (no empty CI leg)", p.returncode == 2 and "no test_*.py" in p.stderr, f"{p.returncode} {p.stderr!r}")
finally:
    t.close()
t = Tree(None, {**GOOD, WEIGHTS_REL: WGOOD})
try:
    p = t.cli("--list-matrix-json")
    check("--list-matrix-json refuses a missing roots file", p.returncode == 2, f"{p.returncode}")
finally:
    t.close()

# ---------------------------------------------------------------------------
print("[9] The real repository's shards")
# ---------------------------------------------------------------------------
real_plan = rot.load_weights(roots, ROOT)
check("the real weights file loads against the real roots", bool(real_plan.shards), str(real_plan.shards))
check("home-assistant/tests is split into three shards", real_plan.shards.get("home-assistant/tests") == 3, str(real_plan.shards))
check("every weight lies under a root the file splits (the file is plain data about the slow root only)",
      all(any(k.startswith(r + "/") for r in real_plan.shards) for k in real_plan.weights), str([k for k in real_plan.weights][:3]))
check("the weights are plain numbers in (0, 1000000] and the default is 300", real_plan.default_weight_s == 300
      and all(0 < v <= 1_000_000 for v in real_plan.weights.values()))
raw = (ROOT / WEIGHTS_REL).read_bytes()
check("the weights file is plain ASCII and parses as JSON", bool(raw.decode("ascii")) and isinstance(json.loads(raw), dict))

all_ok = True
detail = ""
for root_ in roots:
    root_suites = rot.discover(root_, ROOT)
    n_ = rot.declared_shards(root_, root_suites, real_plan)
    parts = [rot.select_shard(root_, root_suites, real_plan, k, n_) for k in range(1, n_ + 1)]
    flat = [s for part in parts for s in part]
    if sorted(flat) != sorted(root_suites) or len(set(flat)) != len(flat) or not all(parts):
        all_ok, detail = False, f"{root_}: {n_} shards do not partition its {len(root_suites)} suites"
        break
check("for EVERY real root the shards are an exact partition of the discovered suites: union = all, no overlap, none empty", all_ok, detail)

ha_suites = rot.discover("home-assistant/tests", ROOT)
ha_parts = rot.assign_shards(ha_suites, real_plan, real_plan.shards["home-assistant/tests"])
ha_loads = loads_of(real_plan, ha_parts)
check("home-assistant/tests: the union of its three shards is exactly the discovered suites, with no overlap",
      sorted(s for part in ha_parts for s in part) == ha_suites and len({s for part in ha_parts for s in part}) == len(ha_suites),
      str([len(x) for x in ha_parts]))
check("home-assistant/tests: summed shard weights are within 15 percent of each other", max(ha_loads) <= 1.15 * min(ha_loads), str(ha_loads))
check("home-assistant/tests: every shard is a real share (each at least 30 percent of the total weight)", min(ha_loads) >= 0.30 * sum(ha_loads), str(ha_loads))
check("the heaviest suite (the Gentle charge package suite) sits in exactly one shard",
      sum(1 for part in ha_parts if "home-assistant/tests/test_ecco_gentle_charge_package.py" in part) == 1)
unweighted = [s for s in ha_suites if s not in real_plan.weights]
print(f"  NOTE  {len(unweighted)} suite(s) of home-assistant/tests use the default weight" + (f": {unweighted}" if unweighted else ""))

new_suite = "home-assistant/tests/test_zz_a_brand_new_suite.py"
with_new = rot.assign_shards(ha_suites + [new_suite], real_plan, 3)
check("a NEW suite that is not in the weights file lands in exactly one shard (default weight) and every old suite is still in exactly one",
      sum(new_suite in part for part in with_new) == 1 and sorted(s for part in with_new for s in part) == sorted(ha_suites + [new_suite]))
check("it keeps the shards balanced to within 15 percent", max(loads_of(real_plan, with_new)) <= 1.15 * min(loads_of(real_plan, with_new)), str(loads_of(real_plan, with_new)))

p = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "tools" / "run_offline_tests.py"), "--list-matrix-json"], cwd=ROOT, capture_output=True, text=True, timeout=120)
real_matrix = json.loads(p.stdout) if p.returncode == 0 else []
check("the real --list-matrix-json succeeds and equals build_matrix()", p.returncode == 0 and real_matrix == rot.build_matrix(roots, real_plan, ROOT), f"{p.returncode} {p.stderr!r}")
check("the real matrix has one leg per root plus two extra legs for the split root, in roots-file order",
      [leg["root"] for leg in real_matrix] == [r for r in roots for _ in range(real_plan.shards.get(r, 1))] and len(real_matrix) == len(roots) + 2,
      str([leg["name"] for leg in real_matrix]))
check("the real matrix names the three shards of home-assistant/tests",
      [leg["name"] for leg in real_matrix if leg["root"] == "home-assistant/tests"] == ["home-assistant/tests 1/3", "home-assistant/tests 2/3", "home-assistant/tests 3/3"])
check("every real leg names its root as before when it is not split (name == root, shard 1/1)",
      all(leg["name"] == leg["root"] and leg["shard"] == "1/1" for leg in real_matrix if leg["root"] != "home-assistant/tests"))
check("every real matrix value is restricted to [A-Za-z0-9_./ -]", all(re.fullmatch(r"[A-Za-z0-9_./ -]+", v) for leg in real_matrix for v in leg.values()))
check("every real leg is accepted by the runner's selection (what CI will pass to --root/--shard)",
      all(bool(rot.select_shard(leg["root"], rot.discover(leg["root"], ROOT), real_plan, *rot.parse_shard(leg["shard"]))) for leg in real_matrix))
p = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "tools" / "run_offline_tests.py"), "--list-roots-json"], cwd=ROOT, capture_output=True, text=True, timeout=120)
check("the real --list-roots-json still prints exactly the roots", p.returncode == 0 and json.loads(p.stdout) == roots, p.stdout)

if FAILURES:
    print(f"\n{len(FAILURES)} FAILED:")
    for f in FAILURES:
        print(f" - {f}")
    sys.exit(1)
print("\nAll run_offline_tests checks passed")
