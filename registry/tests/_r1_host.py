"""Shared helpers of the R1 host-harness suites (T-001 .. T-004): find the C++ compiler, build a harness against a (possibly mutated) copy of the
headers, drive it over stdin and run a bounded single-line mutation pass.

Fails, never skips, when no compiler is found ($ECCO_CXX, else g++ / c++ on PATH). Writes only below the temporary directory ($TEMP / $TMP).
No hardware, no network. Standard library only.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INCLUDE = ROOT / "firmware" / "include"


class Checker:
    def __init__(self) -> None:
        self.failures: list[str] = []

    def check(self, name: str, condition: bool, detail: str = "") -> None:
        if condition:
            print(f"  PASS  {name}")
        else:
            self.failures.append(name)
            print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))

    def finish(self, label: str) -> None:
        print("")
        if self.failures:
            print(f"FAILED: {len(self.failures)} check(s)")
            sys.exit(1)
        print(f"PASS: {label}")


def find_cxx() -> str:
    env = os.environ.get("ECCO_CXX")
    if env and Path(env).exists():
        return env
    for name in ("g++", "c++"):
        found = shutil.which(name)
        if found:
            return found
    raise SystemExit("FAIL: no C++ compiler (set ECCO_CXX to a g++ that can also run executables)")


def run_cmd(cmd: list[str], data: str | None = None, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, input=None if data is None else data.encode("ascii"), capture_output=True, timeout=timeout)


def build(cxx: str, harness: Path, include_dirs: list[Path], out: Path, std: str = "gnu++17", extra: list[str] | None = None) -> subprocess.CompletedProcess:
    cmd = [cxx, f"-std={std}", "-O1", "-Wall", "-Wextra", "-Wpedantic", "-Werror"] + (extra or [])
    for inc in include_dirs:
        cmd += ["-I", str(inc)]
    cmd += [str(harness), "-o", str(out)]
    return run_cmd(cmd)


def syntax_only(cxx: str, header_name: str, include_dir: Path, std: str, tmp: Path) -> subprocess.CompletedProcess:
    probe = tmp / f"probe_{header_name}_{std.replace('+', 'p')}.cpp"
    probe.write_text(f'#include "{header_name}"\n#include "{header_name}"\nint main() {{ return 0; }}\n', encoding="utf-8", newline="\n")
    return run_cmd([cxx, f"-std={std}", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-fsyntax-only", "-I", str(include_dir), str(probe)])


def drive(exe: Path, lines: list[str]) -> list[str]:
    r = run_cmd([str(exe)], "\n".join(lines) + "\n")
    if r.returncode != 0:
        raise RuntimeError(f"harness exit {r.returncode}: {r.stderr.decode('utf-8', 'replace')[:300]}")
    return r.stdout.decode("ascii").replace("\r\n", "\n").split("\n")[: len(lines)]


def private_copy(tmp: Path, name: str) -> Path:
    """A private copy of firmware/include in which a mutant may be applied; returns its path."""
    dst = tmp / name
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(INCLUDE, dst)
    return dst


def mutate(include_copy: Path, header: str, old: str, new: str, count: int = 1) -> bool:
    p = include_copy / header
    text = p.read_text(encoding="utf-8")
    if text.count(old) != count:
        return False
    p.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    return True


def tmpdir(prefix: str) -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix))


def cleanup(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)


class Interactive:
    """A harness process that is driven one command line at a time (one reply line each, flushed)."""

    def __init__(self, exe: Path) -> None:
        self.proc = subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def ask(self, line: str) -> str:
        assert self.proc.stdin is not None and self.proc.stdout is not None
        self.proc.stdin.write((line + "\n").encode("ascii"))
        self.proc.stdin.flush()
        reply = self.proc.stdout.readline().decode("ascii").strip()
        if not reply:
            raise RuntimeError("harness closed: " + (self.proc.stderr.read().decode("utf-8", "replace")[:300] if self.proc.stderr else ""))
        return reply

    def ints(self, line: str) -> list[int]:
        return [int(x) for x in self.ask(line).split()]

    def close(self) -> None:
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
            self.proc.wait(timeout=10)
        except Exception:  # noqa: BLE001
            self.proc.kill()
