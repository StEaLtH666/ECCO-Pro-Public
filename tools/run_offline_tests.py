#!/usr/bin/env python3
"""Discover and run the offline test suites listed in tools/offline_test_roots.txt. Standard library only.

    python tools/run_offline_tests.py --list-roots-json      # ["registry/tests", ...]  (the validated roots)
    python tools/run_offline_tests.py --list-matrix-json     # [{"root": ..., "shard": "K/N", "name": ...}, ...]  (CI matrix input)
    python tools/run_offline_tests.py --root registry/tests  # run every test_*.py under that ONE root
    python tools/run_offline_tests.py --root home-assistant/tests --shard 2/3   # run shard 2 of the 3 that root is split into
    python tools/run_offline_tests.py --all                  # run every root (whole roots, never shards)

A suite is one `test_*.py` file run as `python <file>` from the repository root and must exit 0.

Sharding. A slow root can be split into N shards (tools/offline_test_weights.json: {"shards": {"<root>": N},
"default_weight_s": S, "weights": {"<suite path>": seconds}}). The split is a pure function of the suite paths and
the weights: suites sorted by (weight descending, path) are each put into the currently lightest shard (ties: lowest
shard index); a suite without a weight gets default_weight_s, so a new suite lands in exactly one shard without anyone
editing the file. Inside a shard the suites run in path order. Without --shard the whole root runs (today's
behaviour); with --shard K/N, N must equal the count the weights file declares for that root (1 when it declares none).

Fail closed (exit 2, nothing run) when the roots file is missing/unreadable/empty, a root line is malformed
(absolute, backslash, drive colon, '..', odd characters), duplicated, nested inside another root, missing, a
symlink, or contains no test_*.py, or when --root names something the roots file does not list. The same for the
weights file whenever it is consulted (--list-matrix-json, --shard): missing, unreadable, not plain ASCII, not valid
JSON, a duplicate key, an unknown or missing top-level key, a malformed shard count or weight, a shard entry for a root
the roots file does not list, a shard count above the number of suites of the root, --shard not of the form K/N with
1 <= K <= N, N not the declared count, or --shard without --root. A weights entry that names no existing suite is
ignored (suites get deleted); a malformed weight is an error.
Every discovered suite is run to completion even if an earlier one fails; exit 1 if any failed or timed out.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parents[1]
ROOTS_FILE_REL = "tools/offline_test_roots.txt"
WEIGHTS_FILE_REL = "tools/offline_test_weights.json"
ROOT_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")
SHARD_RE = re.compile(r"([1-9][0-9]{0,3})/([1-9][0-9]{0,3})")
MAX_SHARDS = 64
MAX_WEIGHT_S = 1_000_000
WEIGHTS_KEYS = {"shards", "default_weight_s", "weights"}


class RootsError(Exception):
    """The roots file or the tree it points at cannot be trusted; nothing may run."""


class ShardError(RootsError):
    """The weights file, the shard spec or the shard count cannot be trusted; nothing may run (exit 2 like RootsError)."""


def _is_link(p: Path) -> bool:
    return p.is_symlink() or bool(getattr(os.path, "isjunction", lambda _p: False)(p))


def load_roots(repo: Path = REPO, roots_file: str = ROOTS_FILE_REL) -> list[str]:
    path = repo / roots_file
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RootsError(f"{roots_file} is missing or unreadable: {exc}") from exc
    roots: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not ROOT_RE.match(line) or line.endswith("/") or ".." in line.split("/") or "." in line.split("/") or "//" in line:
            raise RootsError(f"bad test root {line!r} in {roots_file}")
        if line in roots:
            raise RootsError(f"duplicate test root {line!r} in {roots_file}")
        d = repo / line
        if not d.is_dir():
            raise RootsError(f"test root {line!r} is not a directory")
        cur = repo
        for part in line.split("/"):
            cur = cur / part
            if _is_link(cur):
                raise RootsError(f"test root {line!r} passes through a symlink/junction ({part})")
        roots.append(line)
    if not roots:
        raise RootsError(f"{roots_file} lists no test roots")
    for a in roots:
        for b in roots:
            if a != b and (b + "/").startswith(a + "/"):
                raise RootsError(f"test root {b!r} is nested inside {a!r} (its suites would run twice)")
    return roots


def discover(root: str, repo: Path = REPO) -> list[str]:
    """Repo-relative POSIX paths of every test_*.py under `root`, sorted. Never follows links; none found is an error."""
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(repo / root, followlinks=False):
        for d in list(dirnames):
            if _is_link(Path(dirpath) / d):
                raise RootsError(f"{(Path(dirpath) / d).relative_to(repo).as_posix()} is a symlink/junction under {root}")
        for f in filenames:
            if f.startswith("test_") and f.endswith(".py"):
                p = Path(dirpath) / f
                if _is_link(p):
                    raise RootsError(f"{p.relative_to(repo).as_posix()} is a symlink")
                found.append(p.relative_to(repo).as_posix())
    if not found:
        raise RootsError(f"no test_*.py found under test root {root!r}")
    return sorted(found)


class ShardPlan(NamedTuple):
    """The validated content of tools/offline_test_weights.json."""

    shards: dict[str, int]  # root -> shard count (a root not named here has 1)
    default_weight_s: float  # weight of a suite the file does not name
    weights: dict[str, float]  # suite path -> seconds (entries naming no existing suite are simply never looked up)


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    out: dict[str, object] = {}
    for key, value in pairs:
        if key in out:
            raise ShardError(f"{WEIGHTS_FILE_REL} repeats the key {key!r}")
        out[key] = value
    return out


def _no_constant(name: str) -> object:
    raise ShardError(f"{WEIGHTS_FILE_REL} contains the non-finite number {name}")


def _valid_weight(value: object) -> bool:
    # bool is an int subclass; NaN fails the comparison chain; the upper bound keeps the file plain data.
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= MAX_WEIGHT_S


def load_weights(roots: list[str], repo: Path = REPO, weights_file: str = WEIGHTS_FILE_REL) -> ShardPlan:
    """Read and validate the weights file against the (already validated) list of roots. Any doubt is a ShardError."""
    path = repo / weights_file
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ShardError(f"{weights_file} is missing or unreadable: {exc}") from exc
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ShardError(f"{weights_file} is not plain ASCII: {exc}") from exc
    try:
        doc = json.loads(text, object_pairs_hook=_no_duplicate_keys, parse_constant=_no_constant)
    except ValueError as exc:
        raise ShardError(f"{weights_file} is not valid JSON: {exc}") from exc
    if not isinstance(doc, dict) or set(doc) != WEIGHTS_KEYS:
        found = sorted(doc) if isinstance(doc, dict) else type(doc).__name__
        raise ShardError(f"{weights_file} must be an object with exactly the keys {sorted(WEIGHTS_KEYS)}, found {found}")
    shards, default, weights = doc["shards"], doc["default_weight_s"], doc["weights"]
    if not isinstance(shards, dict):
        raise ShardError(f"{weights_file}: 'shards' must be an object mapping a root to its shard count")
    for root, count in shards.items():
        if root not in roots:
            raise ShardError(f"{weights_file}: 'shards' names the root {root!r}, which {ROOTS_FILE_REL} does not list")
        if not (isinstance(count, int) and not isinstance(count, bool) and 1 <= count <= MAX_SHARDS):
            raise ShardError(f"{weights_file}: shard count for {root!r} must be an integer in 1..{MAX_SHARDS}, got {count!r}")
    if not _valid_weight(default):
        raise ShardError(f"{weights_file}: 'default_weight_s' must be a number in (0, {MAX_WEIGHT_S}], got {default!r}")
    if not isinstance(weights, dict):
        raise ShardError(f"{weights_file}: 'weights' must be an object mapping a suite path to seconds")
    for suite, seconds in weights.items():
        if not ROOT_RE.fullmatch(suite):
            raise ShardError(f"{weights_file}: weight key {suite!r} is not a repo-relative POSIX path")
        if not _valid_weight(seconds):
            raise ShardError(f"{weights_file}: weight for {suite!r} must be a number in (0, {MAX_WEIGHT_S}], got {seconds!r}")
    return ShardPlan(dict(shards), default, dict(weights))


def weight_of(plan: ShardPlan, suite: str) -> float:
    return plan.weights.get(suite, plan.default_weight_s)


def assign_shards(suites: list[str], plan: ShardPlan, n: int) -> list[list[str]]:
    """Split `suites` into n shards (greedy longest-processing-time). Pure and deterministic: the result depends only on
    the suite paths and the plan, not on the order `suites` is given in. Each shard is returned in path order."""
    if n < 1 or n > len(suites):
        raise ShardError(f"cannot split {len(suites)} suite(s) into {n} shard(s)")
    loads: list[float] = [0] * n
    shards: list[list[str]] = [[] for _ in range(n)]
    for suite in sorted(suites, key=lambda s: (-weight_of(plan, s), s)):
        i = min(range(n), key=lambda j: (loads[j], j))  # lightest shard, lowest index on a tie
        shards[i].append(suite)
        loads[i] += weight_of(plan, suite)
    shards = [sorted(shard) for shard in shards]
    if any(not shard for shard in shards) or sorted(s for shard in shards for s in shard) != sorted(suites):
        raise ShardError("internal error: the shards are not an exact partition of the suites")  # cannot happen; fail closed
    return shards


def declared_shards(root: str, suites: list[str], plan: ShardPlan) -> int:
    """The shard count the weights file declares for `root` (1 when it declares none); never more than the suites."""
    n = plan.shards.get(root, 1)
    if n > len(suites):
        raise ShardError(f"{WEIGHTS_FILE_REL} declares {n} shards for {root!r}, which has only {len(suites)} suite(s)")
    return n


def parse_shard(spec: str) -> tuple[int, int]:
    m = SHARD_RE.fullmatch(spec)
    if not m or not 1 <= int(m.group(1)) <= int(m.group(2)):
        raise ShardError(f"--shard {spec!r} must look like K/N with 1 <= K <= N (for example 2/3)")
    return int(m.group(1)), int(m.group(2))


def select_shard(root: str, suites: list[str], plan: ShardPlan, k: int, n: int) -> list[str]:
    """The suites of shard k of n for `root`. n must be exactly the declared count, so a wrong command line cannot
    silently run a subset of the root."""
    declared = declared_shards(root, suites, plan)
    if n != declared:
        raise ShardError(f"--shard {k}/{n} does not match the {declared} shard(s) {WEIGHTS_FILE_REL} declares for {root!r}")
    return assign_shards(suites, plan, n)[k - 1]


def build_matrix(roots: list[str], plan: ShardPlan, repo: Path = REPO) -> list[dict[str, str]]:
    """One CI matrix leg per (root, shard), in roots-file order. Only [A-Za-z0-9_./ -] characters are ever emitted."""
    matrix: list[dict[str, str]] = []
    for root in roots:
        n = declared_shards(root, discover(root, repo), plan)
        for k in range(1, n + 1):
            matrix.append({"root": root, "shard": f"{k}/{n}", "name": root if n == 1 else f"{root} {k}/{n}"})
    return matrix


def _kill(proc: subprocess.Popen) -> None:
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)  # the suites spawn compilers; kill the whole group
        else:
            proc.kill()
    except OSError:
        pass


def run_one(test: str, timeout: int, repo: Path = REPO) -> tuple[str, int | str, float, str]:
    start = time.time()
    with tempfile.TemporaryFile() as out:  # a file, not a pipe: a surviving grandchild cannot wedge us after a kill
        proc = subprocess.Popen([sys.executable, test], cwd=repo, stdout=out, stderr=subprocess.STDOUT,
                                start_new_session=(os.name == "posix"))
        try:
            rc: int | str = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill(proc)
            proc.wait()
            rc = "TIMEOUT"
        out.seek(0)
        text = out.read().decode("utf-8", "replace")
    return test, rc, time.time() - start, text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list-roots-json", action="store_true", help="print the validated roots as a JSON array and exit")
    mode.add_argument("--list-matrix-json", action="store_true",
                      help="print the CI matrix (one {root, shard, name} object per root and shard) as a JSON array and exit")
    mode.add_argument("--root", help="run the suites under this one root (must be listed in the roots file)")
    mode.add_argument("--all", action="store_true", help="run every root")
    ap.add_argument("--shard", metavar="K/N",
                    help=f"with --root: run only shard K of the N shards {WEIGHTS_FILE_REL} declares for that root "
                         "(omitted: the whole root)")
    ap.add_argument("--parallel", type=int, default=1, help="suites run at once (default 1; suites use temp dirs)")
    ap.add_argument("--timeout", type=int, default=5400, help="seconds allowed per suite (default 5400)")
    args = ap.parse_args(argv)
    if args.parallel < 1 or args.timeout < 1:
        ap.error("--parallel and --timeout must be >= 1")
    if args.shard is not None and args.root is None:
        ap.error("--shard needs --root")
    shard_label = ""
    tests: list[str] | None = None  # set early only for a shard; otherwise every suite of every selected root
    try:
        roots = load_roots()
        if args.list_roots_json:
            for r in roots:
                discover(r)  # a root with no tests must fail here too, before a CI matrix is built
            print(json.dumps(roots))
            return 0
        if args.list_matrix_json:
            print(json.dumps(build_matrix(roots, load_weights(roots))))
            return 0
        if args.root is not None:
            if args.root not in roots:
                raise RootsError(f"--root {args.root!r} is not listed in {ROOTS_FILE_REL}")
            if args.shard is not None:
                k, n = parse_shard(args.shard)
                tests = select_shard(args.root, discover(args.root), load_weights(roots), k, n)
                shard_label = f" [shard {k}/{n}]"
            roots = [args.root]
        if tests is None:
            tests = [t for r in roots for t in discover(r)]
    except RootsError as exc:  # includes ShardError
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"Running {len(tests)} suite(s) under: {', '.join(roots)}{shard_label}", flush=True)
    results: list[tuple[str, int | str, float]] = []
    t0 = time.time()
    with ThreadPoolExecutor(args.parallel) as pool:
        for test, rc, secs, text in pool.map(lambda t: run_one(t, args.timeout), tests):
            print(f"{'ok  ' if rc == 0 else 'FAIL'} {secs:7.1f}s  {test}", flush=True)
            results.append((test, rc, secs))
            if rc != 0:
                print(f"::group::output of failing suite {test} (exit {rc})")
                print(text[-20000:])
                print("::endgroup::")
    failed = [r for r in results if r[1] != 0]
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"### Offline suites ({', '.join(roots)}{shard_label}): {len(results) - len(failed)}/{len(results)} passed, "
                     f"wall {time.time() - t0:.0f}s\n\n| suite | result | seconds |\n|---|---|---|\n")
            for test, rc, secs in sorted(results, key=lambda r: -r[2]):
                fh.write(f"| `{test}` | {'ok' if rc == 0 else 'FAIL ' + str(rc)} | {secs:.0f} |\n")
    print(f"{len(results) - len(failed)}/{len(results)} passed in {time.time() - t0:.0f}s; "
          f"failed: {[r[0] for r in failed] or 'none'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
