#!/usr/bin/env python3
"""Gentle Smart Charging, step S1: the pure core of the dongle executor `gentle_charge` (register 230 only).

Header firmware/include/ecco_gentle_charge.h, Python mirror registry/gentle_charge_model.py, shared vectors
registry/tests/_gentle_charge_vectors.py, host harness registry/tests/gentle_charge_harness.cpp, mutants
registry/tests/_gentle_charge_mutants.py.

  [1] a GCC C++ compiler that can also RUN executables must exist (fails, never skips: $ECCO_CXX, else g++ / c++ on PATH; on the
      Windows development PC set ECCO_CXX to the WinLibs g++);
  [2] the header compiles alone, twice, under -std=gnu++17 / gnu++20 / c++17 with -Wall -Wextra -Wpedantic -Werror, and the
      harness builds with -Werror;
  [3] the contract: every constant, enumerator, struct field (name, order, default), function and string of the header exists in the
      model with the same value; the harness reads every struct in the header's field order and types; marker / load-status numbers
      and the 90 s freshness bound equal the existing durable header / firmware substitution; the three tags are new and collide
      with no other durable key; the record's byte image equals the struct layout; the header is pure (no ESPHome, no state, no
      register number but 230);
  [4] the model meets every hand-computed (golden) expectation, the vector set is the pinned one, and the C++ header replays the
      golden, generated and trajectory vectors line for line identically to the model;
  [5] explicit property tests on the C++ answers, with independent predicates (no call into the model): a request is never
      applied outside its limits, nothing but register 230 (one word) is ever addressed, a forced decrease is a reduction, the
      restore is never gated for the owner, a hold never outlives slot end + 10 minutes (by the trusted clock, or by the lease's own
      uptime bound end - start while the clock is untrusted; the slot end is the ONLY ungated release: a reboot with an open lease and no
      clock, and the 21000 s uptime cap, restore only through the import test),
      a restore on an automatic end passes the import test or one of the allowed releases (target reached is NOT one: only a measured
      charging_over is), a forced decrease is only a 210 fall or the import step-down, the classifier never writes over a
      foreign value, boot never trusts an unreadable record, the state machine has no way into ACTIVE except a verified START or
      a boot with an open lease; closed-loop trajectories end in IDLE no later than the bound;
  [6] UBSan (trap mode where the runtime library is not shipped) replay;
  [7] MUTATION: every single-line mutant of a private copy of the header must be killed (compile error, vector mismatch or a
      failed property), survivors are listed;
  [8] optional: the ESP32 cross compiler (when ESPHome has installed it) accepts the header under -Werror.

Writes only to a temporary directory; no hardware, no network.
"""

from __future__ import annotations

import ast
import glob
import hashlib
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import gentle_charge_model as M  # noqa: E402
import _gentle_charge_vectors as V  # noqa: E402
import _gentle_charge_mutants as MU  # noqa: E402

HEADER = ROOT / "firmware" / "include" / "ecco_gentle_charge.h"
HARNESS = HERE / "gentle_charge_harness.cpp"
DURABLE_H = ROOT / "firmware" / "include" / "ecco_durable_snapshot.h"
FW = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
HEADER_TEXT = HEADER.read_text(encoding="utf-8")
HARNESS_TEXT = HARNESS.read_text(encoding="utf-8")

# The pinned vector set: sha256 over every (input line, expected line) of golden + generated + trajectories. A change to the
# vectors or to the model's answers on them changes this value: update it only together with a reviewed vector change.
# RE-PINNED DELIBERATELY (supply limit change, 21 Dec 2026): PlanIn gained a last field supply_cap_w (the LIVE cap of the supply limit, default 11000 W), so every plan vector has one more token, and the
# plan vectors gained the cap sweeps (caps 3000, 11000, 12000, 19000, above the envelope, corrupt) and the envelope values 18999, 19000, 19001. The old pin (fda0953d...) covered the 11000 W-only plan set; every
# old plan vector is still in the set with its old answer (supply_cap_w = 11000 explicit and by default).
PINNED_VECTOR_DIGEST = "01f83a036f5995268f3f725c3bdf2dd06862b9acd4ba9bf379c8c154aaa609d5"
GOLDEN_COUNT_FLOOR = 560

FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


# ===========================================================================================================
# Compiler
# ===========================================================================================================
def find_compiler() -> str | None:
    env = os.environ.get("ECCO_CXX")
    if env:
        return env
    for name in ("g++", "c++"):
        found = shutil.which(name)
        if found:
            return found
    return None


def find_xtensa() -> str | None:
    pats = []
    local = os.environ.get("LOCALAPPDATA")
    if local:
        pats.append(os.path.join(local, "esphome", "Cache", "idf", "tools", "xtensa-esp-elf", "*", "xtensa-esp-elf", "bin",
                                 "xtensa-esp32-elf-g++*"))
    home = Path.home()
    pats += [str(home / ".platformio" / "packages" / "toolchain-xtensa*" / "bin" / "xtensa-esp32-elf-g++*"),
             str(home / ".esphome" / "**" / "xtensa-esp32-elf-g++*")]
    for pat in pats:
        hits = sorted(glob.glob(pat, recursive=True))
        if hits:
            return hits[-1]
    return None


def child_env(cxx: str) -> dict:
    env = dict(os.environ)
    d = str(Path(cxx).parent)
    env["PATH"] = d + os.pathsep + env.get("PATH", "")
    return env


def run_cmd(cmd, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, timeout=900, **kw)


def run_harness(exe: Path, lines: list[str], env: dict) -> tuple[int, list[str], str]:
    data = ("\n".join(lines) + "\n").encode("ascii")
    p = subprocess.run([str(exe)], input=data, capture_output=True, timeout=900, env=env)
    out = p.stdout.decode("ascii", "replace").split("\n")
    if out and out[-1] == "":
        out.pop()
    out = [x[:-1] if x.endswith("\r") else x for x in out]
    return p.returncode, out, p.stderr.decode("utf-8", "replace")[-400:]


def first_diff(got: list[str], want: list[str]) -> int:
    """Index of the first differing line, or -1."""
    if got == want:
        return -1
    for k in range(max(len(got), len(want))):
        if k >= len(got) or k >= len(want) or got[k] != want[k]:
            return k
    return -1


# ===========================================================================================================
# Header parsing helpers (the contract between header, model, harness)
# ===========================================================================================================
def strip_comments(text: str) -> str:
    return re.sub(r"//[^\n]*", "", text)


def header_consts(text: str) -> dict:
    """{name: value} of `constexpr <int type> kName = expr;` evaluated in order (expressions use earlier constants)."""
    env: dict = {}
    for m in re.finditer(r"^constexpr\s+(?:u?int(?:8|16|32)_t|int)\s+(k\w+)\s*=\s*([^;]+);", strip_comments(text), re.M):
        expr = re.sub(r"\b(0[xX][0-9a-fA-F]+|\d+)[uU]\b", r"\1", m.group(2))
        env[m.group(1)] = eval(expr, {"__builtins__": {}}, dict(env))  # noqa: S307 - own header text, integer expressions only
    return env


def header_enums(text: str) -> dict:
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"\b((?:R|LS|EV|DEC|MK|LOAD|BOOT|CL|RT|SRC|PW|VF|RV|G|A|SS|SA|STR|SP|SB)_[A-Z0-9_]+) = (\d+)", text)}


def header_strings(text: str) -> dict:
    return dict(re.findall(r'^constexpr const char \*(\w+) = "([^"]*)";', text, re.M))


def header_struct(text: str, name: str) -> list[tuple[str, str, str | None]]:
    body = re.search(r"struct\s+" + name + r"\s*\{(.*?)\n\};", strip_comments(text), re.S)
    out = []
    for line in body.group(1).splitlines():
        m = re.match(r"\s*([\w:]+)\s+(\w+)(?:\s*=\s*([^;]+))?;", line)
        if m:
            out.append((m.group(1), m.group(2), m.group(3)))
    return out


TYPE_CODE = {"bool": "b", "uint8_t": "8", "uint16_t": "h", "uint32_t": "w", "int32_t": "i"}
READ_CODE = {"B": "b", "U8": "8", "U16": "h", "U32": "w", "I32": "i"}


def eval_default(expr: str | None) -> object:
    if expr is None:
        return None
    ns = {k: getattr(M, k) for k in dir(M) if not k.startswith("_")}
    ns.update({"true": True, "false": False})
    e = re.sub(r"\b(0[xX][0-9a-fA-F]+|\d+)[uU]\b", r"\1", expr.strip())
    return eval(e, {"__builtins__": {}}, ns)  # noqa: S307


# ===========================================================================================================
# Independent predicates (they never call the model; they restate the contract)
# ===========================================================================================================
def indep_charger(a: int) -> int:
    return (a * 8985 + 92) // 185


def indep_import_ok(ct_ok: int, mean: int, ceiling: int, orig: int, in_force: int) -> bool:
    if not (ct_ok and -30000 < mean < 30000):
        return False
    rise = indep_charger(orig) - indep_charger(in_force) if orig > in_force else 0
    return mean + rise + 100 <= ceiling


def indep_slot_end(trusted, now: int, end: int, age: int, bound_s: int) -> bool:
    """The ONLY ungated release: slot end + 10 min by a trusted clock, or (clock NOT trusted) the lease's own uptime bound. No outer cap here."""
    return bool((trusted and now >= end) or ((not trusted) and age >= bound_s))


def indep_bound(trusted, now: int, end: int, age: int, bound_s: int) -> bool:
    """The cause of an automatic end: the slot end, or kMaxLeaseS (21000 s) of uptime as an outer cap (the cap is gated by the import test)."""
    return bool(indep_slot_end(trusted, now, end, age, bound_s) or age >= 21000)


def indep_lease_bound(start: int, end: int) -> int:
    if start == 0:
        return 0xFFFFFFFF          # found open at boot: no uptime bound (Phase 2 fix A)
    if end <= start:
        return 0
    return min(end - start, 21000)


def prop_request(t: list[int], reason: int, forced: int) -> str | None:
    d = dict(zip(M.RequestIn.__dataclass_fields__, t))
    if reason != 1:
        return "forced flag set on a refusal" if forced else None
    a, v, o = d["request_a"], d["v_a"], d["orig_a"]
    lo = max(5, d["floor_a"] or 120, d["plan_floor_a"])
    if d["src"] == 1:
        # the dongle's own protective answer: needs a lease that holds a value and the bus, nothing else (no clock, SOC, 210 or plan)
        if d["lease_state"] not in (2, 3, 4) or not d["bus_ok"]:
            return "an import answer applied without a lease that holds a value, or without the bus"
        pf = max(5, d["floor_a"] or 120)  # Phase 2 fix B + Phase 3a: the protective floor is the staged minimum (0 = 120 A), never the plan's floor, never below 5 A
        if a % 5 != 0 or a < pf or a >= v:
            return f"an import answer {a} that is not a multiple of 5, below the protective floor {pf}, or not a reduction of {v}"
        if d["forced_writes"] >= 3:
            return "an import answer beyond the cap of forced decreases"
        if d["forced_writes"] == 2 and a != pf:
            return f"the last permitted forced decrease went to {a}, not straight to the floor {pf}"
        return None if forced else "an import answer that is not flagged forced"
    if not (d["lease_state"] == 2 and d["bus_ok"] and d["time_trusted"] and d["soc_fresh"] and d["reg210_fresh"]):
        return "applied without a live lease, bus, time, telemetry or a fresh 210"
    if a % 5 != 0:
        return "applied a value that is not a multiple of 5"
    c = min(185, d["max_a"], o, d["reg210_a"])
    if d["plan_ceiling_a"]:
        c = min(c, d["plan_ceiling_a"])
    c -= c % 5
    if not lo <= a <= c:
        return f"applied {a} outside [{lo}, {c}]"
    if a == v:
        return "applied the value already in force"
    if not (120 <= o <= 185 and a <= o and o % 5 == 0):
        return "applied above the original or with an invalid original"
    c210 = min(185, o, d["reg210_a"])  # a FORCED plan request = the inverter's own ceiling min(O, 210) fell below V; NOT the plan's
    c210 -= c210 % 5                   # ceiling or the staged maximum (those are ordinary limits)
    want_forced = v > c210
    if bool(forced) != want_forced:
        return "forced flag wrong"
    if not (d["plan_age_s"] <= 1200 and d["plan_seq"] > d["last_eval_seq"]):
        return "applied a request of a stale or replayed plan"
    if want_forced:
        if not (a < v and d["since_last_write_s"] >= 90 and d["forced_writes"] < 2):
            return "forced decrease that is not a reduction, not settled, or beyond the cap (the last forced write is reserved for the protective answer)"
        if a != c:
            return f"forced decrease to {a}, not to its target {c} (the ceiling)"
        return None
    if a > v and d["forced_writes"] >= 3:
        return "an increase accepted after the forced budget was spent"
    if not (d["since_last_write_s"] >= 600 and d["ordinary_writes"] < 8 and (a - v) <= 40):
        return "ordinary change outside dwell, budget or slew (the slew limits increases only)"
    if a < v and d["now_epoch"] + 3600 >= d["aim_epoch"]:
        return "reduction in the last hour before the aim"
    if d["target_soc"] - d["soc"] <= 2:
        return "change within the taper"
    return None


def prop_import_protect(t: list[int], out: list[int]) -> str | None:
    """The protective answer, restated independently: decrease-only, never below the floor, answered at the FIRST detecting tick,
    sized to remove the excess, never silent at the floor or with the budget spent, the settle only corrects a second decrease."""
    ok, mean, latest, c, v, f, fw, since, drop = t
    req, why = out
    plaus = bool(ok) and -30000 < mean < 30000 and -30000 < latest < 30000
    trigger = plaus and (mean > c or latest > c + 500)
    settling = since < 90
    e = max(mean, latest) - (drop if settling else 0)
    acting = trigger and e > c + (100 if settling else 0)
    if not acting:
        return None if (req, why) == (0, 0) else "an answer without a detected breach (or one the settle explains away)"
    if v < f + 5:
        return None if (req, why) == (0, 31) else "a breach at the floor must raise the at-floor condition and write nothing"
    if fw >= 3:
        return None if (req, why) == (0, 25) else "a breach with the forced budget spent must raise the cap condition and write nothing"
    if why != 30 or req == 0:
        return "a detected breach with a free budget was not answered at this tick"
    if fw == 2 and req != f:
        return f"the last permitted forced decrease is {req}, not straight to the floor {f}"
    if req % 5 or req < f or req >= v:
        return f"answer {req} is not a multiple of 5, below the floor {f}, or not a reduction of {v}"
    start = min(v, 160)
    if req != f and (start - req) * 8985 < (e - c) * 185:
        return f"answer {req} does not remove the excess {e - c} W"
    if req != f and (start - (req + 5)) * 8985 >= (e - c) * 185 and req + 5 < v:
        return f"answer {req} is deeper than the excess {e - c} W needs"
    return None


def prop_prewrite(t: list[int], out: list[int]) -> str | None:
    ok, live, v, p = t
    (o,) = out
    want = 2 if not ok else (0 if live == v else (3 if (p != v and p >= 5 and live == p) else 1))
    return None if o == want else f"prewrite {o} want {want}"


def prop_decrease(t: list[int], out: list[int]) -> str | None:
    ex, v, f = t
    (r,) = out
    if ex <= 0 or v < f + 5:
        return None if r == 0 else "a decrease without an excess or room"
    if r == 0 or (r != f and r % 5) or r < f or r >= v:
        return f"decrease {r} is zero, not a multiple of 5 (the floor itself excepted), below the floor, or not a reduction of {v}"
    start = min(v, 160)
    if r != f and ((start - r) * 8985 < ex * 185 or (start - r - 5) * 8985 >= ex * 185):
        return f"decrease {r} is not the largest multiple of 5 that removes {ex} W from {start} A"
    return None


def prop_tick(t: list[int], out: list[int]) -> str | None:
    d = dict(zip(M.TickIn.__dataclass_fields__, t))
    nxt, act, cause, gate = out
    st = d["state"]
    if st not in (1, 2, 3, 4):
        return None if (nxt, act, cause, gate) == (st, 0, 0, 0) else "a state without a lease acted"
    if st == 4 and (act == 0 or nxt != 4):
        return "RESTORING must be asked for a restore or held, and stays RESTORING (the restore worker reports its own end)"
    if st in (3, 4) and cause != (70 if d["owner_end"] else 0):
        return "an end already in force carries the owner's cause or none"
    bound = indep_slot_end(d["time_trusted"], d["now_epoch"], d["end_epoch"], d["lease_age_s"], d["bound_s"])
    # the import test judges the larger of the 30 s mean and the latest sample (the mean lags a sudden step by half; Phase 2 step A review)
    est = max(d["grid_mean_w"], d["grid_latest_w"])
    if bound and (act, nxt) != (1, 4):
        return "the slot end (slot end + 10 min by the clock, or the lease's own bound while untrusted) did not restore"
    if d["owner_end"] and (act, nxt) != (1, 4):
        return "the owner's END was gated"
    if act == 2:
        if bound or d["owner_end"] or d["charging_over"]:
            return "held although a release applies"
        if d["orig_a"] != 0 and d["in_force_a"] >= d["orig_a"]:
            return "held a value that is not lowered"
        if indep_import_ok(d["ct_ok"], est, d["ceiling_w"], d["orig_a"], d["in_force_a"]):
            return "held although the import test passes"
        if nxt != (4 if st == 4 else 3):
            return "a hold must be the HOLDING state (a held restore stays RESTORING)"
    if act == 1:
        if nxt != 4:
            return "a restore must be the RESTORING state"
        if gate == 83 and not indep_import_ok(d["ct_ok"], est, d["ceiling_w"], d["orig_a"], d["in_force_a"]):
            return "restored on a failed import test"
        if gate == 83 and d["ct_ok"] and d["grid_latest_w"] + (indep_charger(d["orig_a"]) - indep_charger(d["in_force_a"]) if d["orig_a"] > d["in_force_a"] else 0) + 100 > d["ceiling_w"]:
            return "restored although the latest sample says the restore would raise the import above the ceiling (a sudden step)"
        if gate == 84 and not (d["orig_a"] != 0 and d["in_force_a"] >= d["orig_a"]):
            return "NO_RISE claimed for a lowered value"
        if gate == 82 and not d["charging_over"]:
            return "CHARGING_OVER claimed without a measured end of grid charging (the SOC reaching the target is not one)"
        if gate == 81 and not bound:
            return "HOLD_BOUND claimed before the slot end (the 21000 s cap and a found-open lease's missing clock never release by themselves)"
        if gate == 80 and not d["owner_end"]:
            return "OWNER claimed without the owner"
        if gate not in (80, 81, 82, 83, 84):
            return "a restore without a recognised release reason"
    return None


def prop_write_op(v: int, o: int, out: list[int]) -> str | None:
    valid, address, count, value = out
    ok = 5 <= v <= o <= 185 and o >= 120 and v % 5 == 0 and o % 5 == 0
    if bool(valid) != ok:
        return "write_op validity disagrees with [5, O]"
    if valid:
        return None if (address, count, value) == (230, 1, v) else "a valid write must be register 230, one word, the value"
    return None if (address, count, value) == (0, 0, 0) else "an invalid write carries an address"


# ===========================================================================================================
def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="gentle_core_"))
    try:
        run(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print()
    if FAILURES:
        print(f"{len(FAILURES)} check(s) FAILED:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("All Gentle charge core checks passed.")
    print("These prove the pure decision core and its C++ / Python agreement offline; they prove nothing about the inverter or the device.")
    return 0


def run(tmp: Path) -> None:
    t_start = time.time()
    print("[1] compiler")
    cxx = find_compiler()
    check("a C++ compiler exists (this check fails rather than skips; set ECCO_CXX)", cxx is not None)
    if cxx is None:
        return
    env = child_env(cxx)
    ver = run_cmd([cxx, "--version"], env=env).stdout.decode("utf-8", "replace").splitlines()[:1]
    print(f"        using: {cxx}  {ver[0] if ver else ''}")
    macros = run_cmd([cxx, "-x", "c++", "-dM", "-E", os.devnull], env=env).stdout.decode("utf-8", "replace")
    check("the compiler is GCC", "#define __GNUC__ " in macros and "__clang__" not in macros)
    exe_suffix = ".exe" if platform.system() == "Windows" else ""

    inc = tmp / "inc"
    inc.mkdir()
    (inc / HEADER.name).write_text(HEADER_TEXT, encoding="utf-8", newline="\n")

    print("[2] compile")
    twice = tmp / "twice.cpp"
    twice.write_text(f'#include "{HEADER.name}"\n#include "{HEADER.name}"\nint main() {{ return 0; }}\n', encoding="utf-8", newline="\n")
    for std in ("gnu++17", "gnu++20", "c++17"):
        r = run_cmd([cxx, f"-std={std}", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-fsyntax-only", "-I", str(inc), str(twice)], env=env)
        check(f"the header alone, included twice: -std={std} -Wall -Wextra -Wpedantic -Werror (golden static_asserts included)",
              r.returncode == 0, r.stderr.decode("utf-8", "replace")[-700:])
    exe = tmp / f"harness{exe_suffix}"
    r = run_cmd([cxx, "-std=gnu++17", "-O1", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-I", str(inc), str(HARNESS), "-o", str(exe)], env=env)
    check("the host harness builds with -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[-700:])
    if r.returncode != 0:
        return

    print("[3] the contract between header, model and harness")
    section_contract(tmp)
    section_supply(cxx, env, tmp)

    print("[4] vectors")
    ctx = section_vectors(exe, env)
    if ctx is None:
        return
    print("[5] properties")
    section_properties(ctx, exe, env)
    print("[6] sanitizer")
    section_sanitizer(cxx, env, inc, ctx, tmp, exe_suffix)
    print("[7] mutation")
    section_mutation(cxx, env, tmp, ctx, exe_suffix)
    print("[8] optional: the ESP32 cross compiler")
    xt = find_xtensa()
    if xt is None:
        print("  NOTE  [8] no xtensa cross compiler found under the user profile: the -Werror compile with the ESP32 integer types "
              "is unproven here (the S3 firmware compile covers it)")
    else:
        probe = tmp / "xt.cpp"
        probe.write_text(f'#include "{HEADER.name}"\nint gentle_probe() {{ return (int) ecco_gentle::check_request(ecco_gentle::golden_request()).reason; }}\n',
                         encoding="utf-8", newline="\n")
        r = run_cmd([xt, "-std=gnu++17", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", "-I", str(inc), str(probe)])
        check("the ESP32 cross compiler accepts the header (-Werror)", r.returncode == 0, r.stderr.decode("utf-8", "replace")[-600:])
    print(f"        total {time.time() - t_start:.0f} s")


# ===========================================================================================================
# [3]
# ===========================================================================================================
def section_contract(tmp: Path) -> None:
    consts = header_consts(HEADER_TEXT)
    py_consts = {k: v for k, v in vars(M).items() if re.fullmatch(r"k[A-Z]\w*", k) and isinstance(v, int)}
    missing = sorted(set(consts) - set(py_consts))
    extra = sorted(set(py_consts) - set(consts))
    diff = sorted(k for k in set(consts) & set(py_consts) if consts[k] != py_consts[k])
    check("every header constant exists in the model with the same value (and the model has no extra)",
          not missing and not diff and not extra, f"missing {missing} differ {diff} extra {extra}")
    enums = header_enums(HEADER_TEXT)
    bad = sorted(k for k, v in enums.items() if getattr(M, k, None) != v)
    check(f"every enumerator ({len(enums)}) has the model's number", bool(enums) and not bad, str(bad))
    names = {k for k in vars(M) if re.fullmatch(r"(?:R|LS|EV|DEC|MK|LOAD|BOOT|CL|RT|SRC|PW|VF|RV|G|A|SS|SA|STR|SP|SB)_[A-Z0-9_]+", k)}
    check("the model defines no enumerator the header lacks", names == set(enums), str(sorted(names ^ set(enums))))
    check("kReasonMax is the highest reason code and reason_name covers exactly the defined codes",
          M.kReasonMax == max(v for k, v in enums.items() if k.startswith("R_"))
          and {c for c in range(0, 256) if M.reason_name(c) != "UNKNOWN"} == {v for k, v in enums.items() if k.startswith("R_")})
    h_str = header_strings(HEADER_TEXT)
    py_str = {k: v for k, v in vars(M).items() if isinstance(v, str) and (k.startswith("kStatus") or k.startswith("kStopText") or k.startswith("kStopOwed") or k.endswith("_TAG"))}
    check("every header string (status prefixes, tags) equals the model's", h_str == py_str, str(h_str) + str(py_str))
    # structs
    problems = []
    for cname, pcls in (("StartIn", M.StartIn), ("PlanIn", M.PlanIn), ("RequestIn", M.RequestIn), ("RequestOut", M.RequestOut),
                        ("WriteOp", M.WriteOp), ("ImportStep", M.ImportStep), ("GateIn", M.GateIn), ("GateOut", M.GateOut),
                        ("TickIn", M.TickIn), ("TickOut", M.TickOut), ("BootIn", M.BootIn), ("GentleChargeData", M.GentleChargeData),
                        ("Evidence", M.Evidence), ("SlotTable", M.SlotTable), ("SlotPick", M.SlotPick), ("StopWriteOp", M.StopWriteOp),
                        ("GentleStopData", M.GentleStopData), ("StopIn", M.StopIn), ("StopOut", M.StopOut)):
        fields = header_struct(HEADER_TEXT, cname)
        pf = list(pcls.__dataclass_fields__)
        if [f[1] for f in fields] != pf:
            problems.append(f"{cname}: fields {[f[1] for f in fields]} vs {pf}")
            continue
        for ctype, fname, default in fields:
            if default is None:
                continue
            try:
                hv = eval_default(default)
            except Exception as exc:  # noqa: BLE001
                problems.append(f"{cname}.{fname}: cannot evaluate default {default!r}: {exc}")
                continue
            if hv != pcls.__dataclass_fields__[fname].default:
                problems.append(f"{cname}.{fname}: default {hv!r} vs {pcls.__dataclass_fields__[fname].default!r}")
    check("every struct has the model's fields in the same order and the same fail-closed defaults", not problems, "; ".join(problems))
    # the layout strings of the vectors and the harness's reads follow the header's field types
    problems = []
    for kind, cname, reader in (("StartIn", "StartIn", "read_start"), ("PlanIn", "PlanIn", "read_plan"), ("RequestIn", "RequestIn", "read_request"),
                                ("GateIn", "GateIn", "read_gate"), ("TickIn", "TickIn", "read_tick"), ("BootIn", "BootIn", "read_boot"),
                                ("Record", "GentleChargeData", "read_record"), ("SlotTable", "SlotTable", "read_slot_table"), ("StopIn", "StopIn", "read_stop_in"),
                                ("StopRec", "GentleStopData", "read_stop_record")):
        fields = header_struct(HEADER_TEXT, cname)
        want = "".join(TYPE_CODE[f[0]] for f in fields)
        layout = V.LAYOUT[kind][1]
        body = re.search(r"\b" + reader + r"\(Args &x\) \{(.*?)\n\}", HARNESS_TEXT, re.S).group(1)
        reads = re.findall(r"^\s*\w\.(\w+) = x\.(\w+)\(\);", body, re.M)
        got = "".join(READ_CODE[r[1]] for r in reads)
        if layout != want:
            problems.append(f"{kind}: vector layout {layout} vs header types {want}")
        if [r[0] for r in reads] != [f[1] for f in fields] or got != want:
            problems.append(f"{reader}: reads {[r[0] for r in reads]} {got} vs header {[f[1] for f in fields]} {want}")
    check("the vector layouts and the harness read every input struct in the header's field order and types", not problems, "; ".join(problems))
    # functions
    code = strip_comments(HEADER_TEXT)
    hfuncs = set(re.findall(r"^constexpr\s+[\w:<> \*&]+?[\s\*&](\w+)\s*\(", code, re.M))
    pfuncs = {n for n, v in vars(M).items() if callable(v) and not n.startswith("_") and not isinstance(v, type) and v.__module__ == M.__name__}
    only_header = sorted(hfuncs - pfuncs - {"put16", "get16"})
    only_model = sorted(pfuncs - hfuncs)
    check("the model defines every public function of the header (same names) and nothing else", not only_header and not only_model,
          f"header only {only_header}; model only {only_model}")
    # durable header pins
    dur = DURABLE_H.read_text(encoding="utf-8")
    check("the marker magic and states equal ecco_durable_snapshot.h (ValidMarker)",
          f"VALID_MARKER_MAGIC = 0x{M.kMarkerMagic:08X}u" in dur and "MARKER_CLEAR = 0" in dur and "MARKER_RESTORE_REQUIRED = 1" in dur
          and "MARKER_RESTORE_VERIFIED_PENDING_CLEAR = 2" in dur)
    check("the load-status numbers equal ecco_durable::LoadStatus (OK 0, ABSENT 1, WRONG_SIZE 2, READ_ERROR 3)",
          all(f"{n} = {v}," in dur for n, v in (("LOAD_OK", 0), ("LOAD_ABSENT", 1), ("LOAD_WRONG_SIZE", 2), ("LOAD_READ_ERROR", 3)))
          and (M.LOAD_OK, M.LOAD_ABSENT, M.LOAD_WRONG_SIZE, M.LOAD_READ_ERROR) == (0, 1, 2, 3))
    fw = FW.read_text(encoding="utf-8")
    stale = re.findall(r'ecco_dump_(?:grid|soc)_stale_ms: "(\d+)"', fw)
    check("the 90 s telemetry freshness bound equals the Dump grid and SOC substitutions", sorted(set(stale)) == [str(M.kTelemetryMaxAgeMs)], str(stale))
    # tags: new, distinct, no durable key collision (FNV-1 of ESPHome) with any other durable tag
    sys.path.insert(0, str(HERE))
    from _dump_v2_evidence_model import esphome_fnv1_hash  # noqa: E402
    ours = {M.GENTLE_CHARGE_DATA_TAG, M.GENTLE_CHARGE_VALID_TAG, M.GENTLE_CHARGE_RETRY_TAG, M.GENTLE_STOP_DATA_TAG}
    others: dict = {}
    for p in sorted((ROOT / "firmware" / "include").glob("*.h")):
        if p.name == HEADER.name:
            continue
        for lit in re.findall(r'"(ecco_[a-z0-9_]+_v[0-9]+)"', p.read_text(encoding="utf-8")):
            others[lit] = p.name
    keys = {esphome_fnv1_hash(t) for t in ours}
    clash = sorted(t for t in others if t in ours or esphome_fnv1_hash(t) in keys)
    check("the four tags (three lease tags and the Phase 3a stop record) are new strings, pairwise distinct keys, and collide with no other durable tag of firmware/include",
          len(ours) == 4 and len(keys) == 4 and not clash and bool(others)
          and all(re.fullmatch(r"ecco_gentle_(charge_(data|valid|retry)|stop)_v1", t) for t in ours), str(clash))
    # record layout vs an independent struct pack
    rnd = V.Lcg(99)
    ok = True
    for _ in range(300):
        d = M.GentleChargeData(rnd.next32(), rnd.below(256), rnd.below(256), rnd.below(65536), rnd.below(65536), rnd.below(65536),
                               rnd.below(65536), rnd.below(256), rnd.below(256))
        ok = ok and M.encode(d) == struct.pack("<IBBHHHHBB", d.end_epoch, d.active_persisted, d.restore_requested, d.reg230_original,
                                              d.reg230_intended, d.reg230_pending, d.reg230_readback, d.changes, d.last_reason)
        ok = ok and M.decode(M.encode(d))[1] == d
    check("the record is 16 bytes and its byte image equals an independent little-endian struct pack (300 random records round-trip)",
          ok and struct.calcsize("<IBBHHHHBB") == M.kRecordSize == 16)
    # header discipline
    includes = re.findall(r"^#include\s+<([^>]+)>", HEADER_TEXT, re.M)
    check("the header includes only <cstddef>, <cstdint> and <type_traits>", sorted(includes) == ["cstddef", "cstdint", "type_traits"], str(includes))
    banned = [t for t in ("esphome", "Arduino", "millis(", "nvs_", "commit_record", "load_record", "global_preferences", "make_preference",
                          ".save(", ".sync(", "modbus", "id(", "ESP_LOG", "malloc", "printf", "new ", "std::string", "std::vector")
              if t in code]
    check("no ESPHome, Arduino, Modbus, storage, heap or print token in the header", not banned, str(banned))
    check("no mutable state in the header (no static variable, no inline, no extern)",
          not re.search(r"^\s*(?:static\s+(?!assert)|inline\s|extern\s)", code, re.M))
    nums = {int(x) for x in re.findall(r"(?<![\w.])(\d{3})(?![\w.])", re.sub(r'"[^"]*"', "", code))}
    reg_like = sorted(n for n in nums if n in (210, 211, 232, 244) or 250 <= n <= 279)
    check("no register number but 230 appears in the header (210, 211, 232, 244, 250-279 never addressed)", not reg_like, str(reg_like))
    bare = re.sub(r'"[^"]*"', '""', code)
    check("register 230 appears only as the constant kRegister (and its static_assert), never as a literal elsewhere",
          re.findall(r"\bkRegister = 230;", bare) == ["kRegister = 230;"] and len(re.findall(r"(?<![\w])230(?![\w])", bare)) == 2,
          str(re.findall(r"(?<![\w])230(?![\w])", bare)))
    check("proof for the one equivalent mutant: (a * 8985 + 91) // 185 == (a * 8985 + 92) // 185 for every a = 0..65535",
          all((a * 8985 + 91) // 185 == (a * 8985 + 92) // 185 for a in range(65536)))
    gold = re.search(r"// ---- golden static_asserts.*?// ---- end golden static_asserts ----", HEADER_TEXT, re.S)
    check("the header carries a marked golden static_assert block (stripped for the mutation measurement)", gold is not None and "static_assert" in gold.group(0))


def section_supply(cxx: str, env: dict, tmp: Path) -> None:
    """The import limit in force, its hard ENVELOPE and the upgrade path, proven by compiling the header (golden asserts stripped) with edited constants.
    Supply limit change (21 Dec 2026): the limit in force is derived at run time from ONE persisted setting in amps (the factory 63 A gives the 11,000 W of 2 Dec 2026); the header carries only the
    bounds of that mechanism: the default operating ceiling (11,000 W, which must fit the factory 63 A), the compile-time hard ENVELOPE (19,000 W, which must fit the 100 A hard maximum) and the
    pinned supply constants. A careless edit of any of them fails to compile; the old 11 kW pin did not disappear, it is the DEFAULT and the cap of 63 A."""
    consts = header_consts(HEADER_TEXT)
    check("the default import ceiling is 11,000 W, the compile-time hard ENVELOPE is 19,000 W (named kImportCeilingMaxW, documented as NOT the limit in force), the factory supply is 63 A, the hard maximum 100 A",
          consts["kImportCeilingMaxW"] == 19000 and consts["kImportCeilingDefaultW"] == 11000 and consts["kImportCeilingMinW"] == 3000 and consts["kSupplyFuseFactoryA"] == 63 and consts["kSupplyFuseHardMaxA"] == 100
          and "kSupplyFuseA" not in HEADER_TEXT and "kImportCeilingMaxW" in HEADER_TEXT.split("namespace ecco_gentle")[0] + HEADER_TEXT[:HEADER_TEXT.index("kImportCeilingMinW")])
    check("the model carries the same constants (and no stale kSupplyFuseA)", all(getattr(M, k) == v for k, v in (("kImportCeilingMaxW", 19000), ("kImportCeilingDefaultW", 11000), ("kImportCeilingMinW", 3000),
          ("kSupplyFuseFactoryA", 63), ("kSupplyFuseHardMaxA", 100), ("kSupplyMinVoltageV", 216), ("kSupplyMarginW", 2000))) and not hasattr(M, "kSupplyFuseA"))
    check("the comments call the constant the ENVELOPE and never the enforced limit", "HARD ENVELOPE" in HEADER_TEXT and "NOT the enforced limit" in HEADER_TEXT and "THE ENFORCED LIMIT" not in HEADER_TEXT and "THE ENFORCED IMPORT LIMIT" not in HEADER_TEXT)
    stripped = strip_golden(HEADER_TEXT)

    def variant(name: str, edits: list) -> tuple[int, str]:
        d = tmp / f"supply_{name}"
        d.mkdir()
        txt = stripped
        for old, new in edits:
            assert txt.count(old) == 1, old
            txt = txt.replace(old, new)
        (d / HEADER.name).write_text(txt, encoding="utf-8", newline="\n")
        probe = d / "p.cpp"
        probe.write_text(f'#include "{HEADER.name}"\nint main() {{ return 0; }}\n', encoding="utf-8", newline="\n")
        r = run_cmd([cxx, "-std=gnu++17", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-fsyntax-only", "-I", str(d), str(probe)], env=env)
        return r.returncode, r.stderr.decode("utf-8", "replace")

    mx = ("constexpr uint32_t kImportCeilingMaxW = 19000;", "constexpr uint32_t kImportCeilingMaxW = 21000;")
    dflt = ("constexpr uint32_t kImportCeilingDefaultW = 11000;", "constexpr uint32_t kImportCeilingDefaultW = 13000;")
    volt = ("constexpr uint32_t kSupplyMinVoltageV = 216;", "constexpr uint32_t kSupplyMinVoltageV = 240;")
    marg = ("constexpr uint32_t kSupplyMarginW = 2000;", "constexpr uint32_t kSupplyMarginW = 100;")
    hmax = ("constexpr uint32_t kSupplyFuseHardMaxA = 100;", "constexpr uint32_t kSupplyFuseHardMaxA = 130;")
    rc, err = variant("careless", [mx])
    check("a careless edit of the ENVELOPE to 21,000 W alone fails to compile (100 A x 216 V less the 2,000 W margin is 19,600 W)",
          rc != 0 and "the hard ENVELOPE plus the stated margin must fit" in err, err[-300:])
    rc, err = variant("default", [dflt])
    check("a careless edit of the DEFAULT ceiling to 13,000 W fails to compile (63 A x 216 V less the 2,000 W margin is 11,608 W)",
          rc != 0 and "the default import ceiling (the factory cap) plus the stated margin must fit" in err, err[-300:])
    rc, err = variant("envelope_hmax", [mx, hmax])
    check("21,000 W with a 130 A hard maximum passes the capacity test but still fails the pinned supply constants (a reviewed change of the pins is the only way)", rc != 0 and "the supply constants: 63 A factory, 100 A hard maximum" in err
          and "the hard ENVELOPE plus the stated margin must fit" not in err, err[-300:])
    rc, err = variant("path_margin", [mx, volt])
    check("21,000 W with the 240 V figure and the old 2,000 W margin still fails the pinned constants (envelope 19,000 W)", rc != 0 and "envelope 19,000 W, default 11,000 W, plan minimum 3,000 W" in err, err[-300:])
    rc, err = variant("voltage_only", [volt, marg])
    check("a verified higher voltage and a smaller margin alone compile in this header (the cap formula pins live in the contract header and are proven in test_supply_limit.py)", rc == 0, err[-300:])
    rc, err = variant("fuse", [("constexpr uint32_t kSupplyFuseFactoryA = 63;", "constexpr uint32_t kSupplyFuseFactoryA = 80;")])
    check("a different factory fuse rating is refused at compile time (the supply today is the owner's verified 63 A single phase)", rc != 0, err[-200:])
    rc, err = variant("hardmax_low", [("constexpr uint32_t kSupplyFuseHardMaxA = 100;", "constexpr uint32_t kSupplyFuseHardMaxA = 90;")])
    check("a hard maximum below the envelope's capacity (90 A x 216 V less the margin is 17,440 W) is refused at compile time", rc != 0 and "the hard ENVELOPE plus the stated margin must fit" in err, err[-200:])
    rc, err = variant("voltage", [("constexpr uint32_t kSupplyMinVoltageV = 216;", "constexpr uint32_t kSupplyMinVoltageV = 250;")])
    check("a minimum voltage above 240 V is refused at compile time", rc != 0, err[-200:])


# ===========================================================================================================
# [4]
# ===========================================================================================================
class Ctx:
    pass


def section_vectors(exe: Path, env: dict):
    c = Ctx()
    golden = V.GOLDEN
    check(f"the golden set has at least {GOLDEN_COUNT_FLOOR} hand-computed vectors", len(golden) >= GOLDEN_COUNT_FLOOR, str(len(golden)))
    bad = []
    for lin, want in golden:
        parts = lin.split(" ")
        got = V.model_result(parts[0], [int(x) for x in parts[1:]])
        if got != want:
            bad.append(f"{lin} -> model '{got}' / literal '{want}'")
    check(f"the model meets every hand-computed expectation of the {len(golden)} golden vectors", not bad, "; ".join(bad[:3]))
    c.golden = golden
    t0 = time.time()
    c.generated = V.generated_cases()
    c.traj = V.trajectory_cases()
    digest = V.digest_lines(golden + c.generated + c.traj)
    print(f"        vectors: {len(golden)} golden + {len(c.generated)} generated + {len(c.traj)} trajectory lines "
          f"(built in {time.time() - t0:.1f} s), digest {digest[:16]}")
    check("the vector set is the pinned one (digest of every input and expected line)", digest == PINNED_VECTOR_DIGEST,
          f"digest is {digest}")
    # dedicated property sets (inputs are judged by independent predicates; the model's line rides along for equality)
    c.prop_tick = prop_tick_grid()
    c.prop_write = [(V.line("write_op", [v, o]), V.model_result("write_op", [v, o])) for v in range(0, 262) for o in range(0, 262, 1)]
    c.all = golden + c.generated + c.traj + c.prop_tick + c.prop_write
    c.inputs = [a for a, _ in c.all]
    c.expected = [b for _, b in c.all]
    t0 = time.time()
    rc, out, err = run_harness(exe, c.inputs, env)
    d = first_diff(out, c.expected)
    check(f"the C++ header answers {len(c.inputs)} vectors (golden, generated, trajectories, property grids) exactly as the model does "
          f"({time.time() - t0:.1f} s)", rc == 0 and d < 0,
          f"first difference at line {d}: '{c.inputs[d] if d >= 0 else ''}' header '{out[d] if 0 <= d < len(out) else '<missing>'}' model "
          f"'{c.expected[d] if 0 <= d < len(c.expected) else '<missing>'}' rc={rc} {err}")
    n_gold = len(golden)
    check(f"the C++ header answers the {n_gold} golden vectors with the hand-computed literals", out[:n_gold] == [b for _, b in golden])
    c.out = out
    return c


def prop_tick_grid() -> list[tuple[str, str]]:
    """The bounded-hold grid: every lease state with a lease, trusted or not, around the slot end and the lease bound, every
    release flag, CT available or not."""
    out = []
    base = M.golden_tick()
    for state in (1, 2, 3, 4):
        for trusted in (0, 1):
            for now_off in (-1, 0, 1, 600, 90000):
                for bound_s, age in ((21000, 0), (21000, 20999), (21000, 21000), (7800, 7799), (7800, 7800), (300, 299), (300, 300),
                                     (0xFFFFFFFF, 300), (0xFFFFFFFF, 21000)):
                    for flags in ((0, 1, 32, 62, 63) if state == 4 else range(64) if bound_s == 21000 else (0, 1, 2, 8, 16, 32, 48, 63)):
                        for ct_ok, mean, latest in ((1, 10000, 10000), (1, 2000, 2000), (0, 0, 0), (1, 30000, 30000), (1, 5000, 13000)):
                            t = M.TickIn(**{f: getattr(base, f) for f in M.TickIn.__dataclass_fields__})
                            t.state = state
                            t.time_trusted = bool(trusted)
                            t.now_epoch = (base.end_epoch + now_off) if trusted else base.end_epoch + now_off + 5000
                            t.end_epoch = base.end_epoch
                            t.lease_age_s = age
                            t.bound_s = bound_s
                            t.owner_end, t.reboot_open, t.verify_failed = bool(flags & 1), bool(flags & 2), bool(flags & 4)
                            t.soc_jump, t.target_reached, t.charging_over = bool(flags & 8), bool(flags & 16), bool(flags & 32)
                            t.ct_ok, t.grid_mean_w, t.grid_latest_w = bool(ct_ok), mean, latest
                            t.in_force_a = 150
                            toks = V.tokens(t)
                            out.append((V.line("tick", toks), V.model_result("tick", toks)))
    return out


# ===========================================================================================================
# [5]
# ===========================================================================================================
def parse_out(line: str) -> list[int]:
    return [int(x) for x in line.split(" ")[1:]]


def evaluate_properties(ctx: Ctx, out: list[str]) -> dict:
    """{property name: [violations]} over the answers `out` (the C++ header's, or a mutant's) for ctx.inputs."""
    viol: dict = {k: [] for k in ("request", "tick", "write_op", "import_protect", "prewrite", "decrease", "drop", "import_latest", "classify", "boot",
                                  "transition", "decode", "gate", "start", "bound", "slot_end", "prot_floor", "lease_bound")}
    for lin, got in zip(ctx.inputs, out):
        parts = lin.split(" ")
        name = parts[0]
        t = [int(x) for x in parts[1:]]
        try:
            if name == "request":
                r = parse_out(got)
                err = prop_request(t, r[0], r[1])
                if err:
                    viol["request"].append(f"{lin}: {err}")
            elif name == "tick":
                err = prop_tick(t, parse_out(got))
                if err:
                    viol["tick"].append(f"{lin}: {err}")
            elif name == "write_op":
                err = prop_write_op(t[0], t[1], parse_out(got))
                if err:
                    viol["write_op"].append(f"{lin}: {err}")
            elif name == "import_protect":
                err = prop_import_protect(t, parse_out(got))
                if err:
                    viol["import_protect"].append(f"{lin}: {err}")
            elif name == "prewrite":
                err = prop_prewrite(t, parse_out(got))
                if err:
                    viol["prewrite"].append(f"{lin}: {err}")
            elif name == "decrease":
                err = prop_decrease(t, parse_out(got))
                if err:
                    viol["decrease"].append(f"{lin}: {err}")
            elif name == "drop":
                (w,) = parse_out(got)
                a0, b0 = min(t[0], 160), min(t[1], 160)
                if w != (indep_charger(a0) - indep_charger(b0) if a0 > b0 else 0):
                    viol["drop"].append(lin)
            elif name == "import_latest":
                (w,) = parse_out(got)
                ct, ok, ca = t
                amps_w = ca * 216 // 100
                want = max(ct, amps_w) if (ok and 0 < ca < 12000) else ct
                if w != want or w < ct:
                    viol["import_latest"].append(lin)
            elif name == "classify":
                c, route = parse_out(got)
                ok, live, o, v, p, q = t
                owned = live in (v, p) or (q != 0 and live == q)
                want = 0 if not ok else (1 if live == o else (2 if owned else 3))
                if c != want or route != (0, 1, 2, 3)[want]:
                    viol["classify"].append(lin)
            elif name == "boot":
                (a,) = parse_out(got)
                ml, mg, ms, dl, ds, ro = t
                restore_ok = ml == 0 and mg == 0x45434356 and ms == 1 and dl == 0 and ds == 0
                if (a in (2, 3)) != restore_ok or (a == 3 and not ro) or (a == 2 and ro):
                    viol["boot"].append(lin)
                if ml in (2, 3) and a != 4:
                    viol["boot"].append(lin + " (an unreadable marker must be BLOCKED)")
            elif name == "transition":
                (to,) = parse_out(got)
                s, e = t
                if to == 2 and not ((s, e) in ((1, 1), (0, 10))):
                    viol["transition"].append(lin + " (ACTIVE only by a verified START or a boot with an open lease)")
                if s == 6 and to not in (6, 255):
                    viol["transition"].append(lin + " (BLOCKED must be absorbing)")
                if to == 0 and (s, e) not in ((4, 4), (5, 7)) and to != 255:
                    viol["transition"].append(lin + " (IDLE only after a verified restore or an accepted state)")
            elif name == "decode":
                r = parse_out(got)
                st, rec = r[0], r[1:]
                n = t[0]
                if st == 0:
                    b = bytes(t[1:])
                    if n != 16 or struct.pack("<IBBHHHHBB", *rec) != b or not (rec[1] <= 1 and rec[2] <= 1 and 120 <= rec[3] <= 185
                                                                               and rec[3] % 5 == 0 and 5 <= rec[4] <= rec[3] and 5 <= rec[5] <= rec[3]
                                                                               and rec[4] % 5 == 0 and rec[5] % 5 == 0 and rec[7] <= 11 and rec[8] <= 88 and rec[0] != 0):
                        viol["decode"].append(lin)
                elif n != 16 and (st != 1 or any(rec)):
                    viol["decode"].append(lin + " (a wrong size must give a zero record)")
            elif name == "gate":
                a, why = parse_out(got)
                owner, over, trusted, now, end, age, ctok, mean, latest, ceil, orig, inforce, bound_s = t
                if owner and (a, why) != (0, 80):
                    viol["gate"].append(lin + " (owner END gated)")
                if a == 0 and why == 83 and (not ctok or max(mean, latest) + (indep_charger(orig) - indep_charger(inforce) if orig > inforce else 0) + 100 > ceil):
                    viol["gate"].append(lin + " (an import-test restore although the larger of the mean and the latest sample fails it)")
                bound = indep_slot_end(trusted, now, end, age, bound_s)
                if bound and a != 0:
                    viol["gate"].append(lin + " (hold past the slot end)")
                if a == 0 and why == 81 and not bound:
                    viol["gate"].append(lin + " (an ungated release that is not the slot end: the 21000 s cap and a missing clock must go through the import test)")
                if a == 0 and why == 82 and not over:
                    viol["gate"].append(lin + " (CHARGING_OVER without a measured end of grid charging)")
            elif name == "bound":
                (got_b,) = parse_out(got)
                if bool(got_b) != indep_bound(*t):
                    viol["bound"].append(lin)
            elif name == "slot_end":
                (got_b,) = parse_out(got)
                if bool(got_b) != indep_slot_end(*t) or (got_b and indep_bound(*t) is False):
                    viol["slot_end"].append(lin)
            elif name == "prot_floor":
                (got_b,) = parse_out(got)
                if got_b != max(5, t[0] or 120):
                    viol["prot_floor"].append(lin)
            elif name == "lease_bound":
                (got_b,) = parse_out(got)
                st, en = t
                if got_b != indep_lease_bound(st, en):
                    viol["lease_bound"].append(lin)
                if st != 0 and 0 < en - st <= 21000 and st + got_b != en:
                    viol["lease_bound"].append(lin + " (a started lease must end exactly at slot end + 10 min counted from START)")
            elif name == "start":
                (why,) = parse_out(got)
                names = list(M.StartIn.__dataclass_fields__)
                d = dict(zip(names, t))
                good = (d["armed"] and not d["other_lease_or_owed"] and not d["gentle_restore_owed"] and d["time_trusted"] and d["telemetry_fresh"]
                        and d["grid_connected"] and not d["inverter_fault"] and d["reg210_fresh"] and d["reg230_fresh"]
                        and 120 <= d["reg230_a"] <= 185 and d["reg230_a"] % 5 == 0 and d["plan_valid"])
                if (why == 1) != bool(good):
                    viol["start"].append(lin)
        except Exception as exc:  # noqa: BLE001 - a malformed answer is a violation, never a crash of the test
            viol.setdefault("malformed", []).append(f"{lin}: {got!r} ({exc})")
    return viol


def section_properties(ctx: Ctx, exe: Path, env: dict) -> None:
    viol = evaluate_properties(ctx, ctx.out)
    counts = {k: sum(1 for a in ctx.inputs if a.startswith(k + " ")) for k in viol if k != "malformed"}
    labels = {
        "request": "a request is applied only inside every limit (floor, ceiling = min(max, O, 210, plan), step 5, slew 40, dwell 600 / settle 90, "
                   "budget 8 + cap 3, last hour, taper, plan age and sequence); a forced plan decrease is a reduction to the ceiling and only a 210 fall, and leaves the last forced write "
                   "to the protective answer; no increase after the forced budget is spent; the import answer needs only a lease holding a value and the bus and is a forced "
                   "reduction of any size down to the protective floor (never the plan's floor), the last permitted one straight to it",
        "write_op": "nothing but register 230, one word, a multiple of 5 within [5, O], is ever addressed (every value x every original 0..261)",
        "tick": "a hold never outlives slot end + 10 minutes (clock) or the lease's own bound (untrusted clock); the owner's END is never gated; a restore on an "
                "automatic end carries a recognised release (import test passes, MEASURED charging over, nothing lowered, bound, owner); target reached is no release; "
                "a restore already requested (RESTORING: a retry, or found owed at boot) is gated again on every attempt and a held one stays RESTORING",
        "import_protect": "the protective answer is decrease-only, never below the floor, made at the FIRST tick that detects the breach (30 s mean over the ceiling, or "
                          "the latest sample over it by 500 W), sized to remove the excess, corrected by the pending write's expected drop while it settles, and at "
                          "the floor or with the budget spent it writes nothing and says so; the last permitted forced decrease goes straight to the floor; never a restore",
        "prewrite": "the ownership read: write only over V, an exact earlier attempt of ours (P) is already in place, anything else is foreign, no answer aborts",
        "decrease": "the size is the largest multiple of 5 A that removes the excess, a reduction, never below the floor",
        "drop": "the expected drop of a decrease is the charger power difference counted from the plateau knee only",
        "import_latest": "the amps form only ever adds protection: max(CT power, current x 216 V), nothing for a missing, non-positive or implausible current",
        "classify": "a value that is not O, V, P or an owned readback is FOREIGN and is never written over; O needs no write",
        "boot": "an unreadable or malformed marker or record is BLOCKED; only a valid RESTORE_REQUIRED record restores",
        "transition": "ACTIVE is reachable only by a verified START or a boot with an open lease; BLOCKED is absorbing; IDLE only after a verified restore or an accepted state",
        "decode": "a record that decodes OK is exactly a valid one and re-encodes to the same bytes; a wrong size gives a zero record",
        "gate": "the gate restores at the SLOT END whatever the import test says, and always for the owner; the 21000 s uptime cap and a lease found open at boot with "
                "no clock are released only by the import test; CHARGING_OVER only from a measured end of grid charging; "
                "the import test judges the larger of the 30 s mean and the latest sample (never restores into a step the mean has not shown yet)",
        "bound": "the cause of an automatic end is the slot end (trusted clock, or the lease's own uptime bound while untrusted) or 21000 s of uptime",
        "slot_end": "the slot end is slot end + 10 min by a trusted clock or the lease's own uptime bound while untrusted: never the 21000 s cap, never a found-open lease's missing bound",
        "prot_floor": "the protective floor is the dongle's staged minimum (0 = the 120 A default), never below the 5 A hard floor and never the plan's floor",
        "lease_bound": "a lease that started with a trusted clock is bounded at exactly end - start of uptime (never the 21000 s cap); found open at boot: no uptime bound (kNever); capped",
        "start": "a start is allowed only when every gate term holds and the original is 120..185 A in 5 A steps",
    }
    for k, text in labels.items():
        check(f"property ({counts.get(k, 0)} answers): {text}", not viol[k], "; ".join(viol[k][:2]))
    check("no property predicate met a malformed answer", not viol.get("malformed"), "; ".join(viol.get("malformed", [])[:2]))
    # closed-loop trajectories (model-driven; the same tick lines were replayed on the C++ header in [4])
    n_hold = n_bound = n_owner = n_done = n_rhold = 0
    problems = []
    for s in range(400):
        ticks, f = V.trajectory(777000 + s)
        states = {o.next_state for _, o in ticks}
        n_hold += M.LS_HOLDING in states
        n_rhold += f["n_restoring_hold"] > 0
        n_bound += f["bound_tick"] is not None
        n_done += f["final_state"] == M.LS_IDLE
        if f["final_state"] != M.LS_IDLE:
            problems.append(f"seed {777000 + s}: ended in state {f['final_state']}")
        if f["first_restore_tick"] is None or (f["bound_tick"] is not None and f["first_restore_tick"] > f["bound_tick"]):
            problems.append(f"seed {777000 + s}: restore requested at tick {f['first_restore_tick']} after the bound at {f['bound_tick']}")
        if f["first_restore_tick"] is not None and f["first_restore_tick"] * V.TICK_S > M.kMaxLeaseS + V.TICK_S:
            problems.append(f"seed {777000 + s}: restore after the lease bound")
        if f["bound_tick"] is not None and f["bound_s"] > M.kMaxLeaseS and not f["found_open"]:
            problems.append(f"seed {777000 + s}: a lease bound beyond the outer cap")
    check(f"closed-loop executor trajectories (400 leases, {n_hold} of them held, {n_rhold} held again while RESTORING after a restore was already requested): "
          "every lease ends in IDLE and requests its restore no later than the bound",
          not problems and n_done == 400 and n_rhold > 5, "; ".join(problems[:3]) + f" rhold={n_rhold}")
    # hostile leases: nothing but the lease's own bound can end them (HA gone or alive, CT unavailable or the import test failing,
    # clock trusted or not, a reboot with an open lease): the restriction must end at the FIRST tick at or after the bound, and that
    # bound is SLOT END + 10 MINUTES in every started lease whatever the clock does (FINDING 3: it used to be up to 5 h 50 after START).
    # The one case no clock can bound is a reboot with an open lease AND no trusted clock. Phase 2 fix A (G14): it used to be restored at boot + 300 s
    # with no measurement at all; now it is NEVER restored without the import test (here the CT is never available or the import never passes): it holds.
    problems = []
    n_trusted = n_untrusted = n_held_before = n_found_open = n_found_open_untrusted = n_started_untrusted = 0
    for s in range(240):
        ticks, f = V.trajectory(888000 + s, hostile=True)
        k = f["first_restore_tick"]
        trusted = all(t[3] for t, _ in ticks)
        if f["found_open"] and not trusted:
            n_untrusted += 1
            n_found_open += 1
            n_found_open_untrusted += 1
            if (k is not None or f["bound_tick"] is not None or f["final_state"] != M.LS_HOLDING or any(o.action == M.A_RESTORE for _, o in ticks)
                    or f["bound_s"] != 0xFFFFFFFF):
                problems.append(f"seed {888000 + s}: a found-open lease with no clock and no passing import test was restored (restore tick {k}), "
                                f"bound {f['bound_s']}, final {f['final_state']}")
            n_held_before += any(o.next_state == M.LS_HOLDING for _, o in ticks)
            continue
        if k is None or k != f["bound_tick"] or f["final_state"] != M.LS_IDLE:
            problems.append(f"seed {888000 + s}: restore tick {k}, bound tick {f['bound_tick']}, final {f['final_state']}")
            continue
        end_after_t0 = f["end_epoch"] - f["t0"]  # seconds of uptime from the lease's first tick to slot end + 10 min
        if trusted:
            n_trusted += 1
            ok = f["t0"] + k * V.TICK_S >= f["end_epoch"] and (k == 0 or f["t0"] + (k - 1) * V.TICK_S < f["end_epoch"])
            if not ok:
                problems.append(f"seed {888000 + s}: trusted restore tick {k} is not the first tick at or after slot end + 10 min")
            n_found_open += bool(f["found_open"])
        else:
            n_untrusted += 1
            n_started_untrusted += 1
            # the tightened property: slot end + 10 min counted from START, with no trusted clock at all
            if not (k * V.TICK_S >= end_after_t0 and (k - 1) * V.TICK_S < end_after_t0):
                problems.append(f"seed {888000 + s}: untrusted restore tick {k} is not the first tick at slot end + 10 min "
                                f"({end_after_t0} s after START)")
            if f["bound_s"] != end_after_t0:
                problems.append(f"seed {888000 + s}: the lease bound {f['bound_s']} is not end - start {end_after_t0}")
        n_held_before += any(o.next_state == M.LS_HOLDING for _, o in ticks[:k])
    check(f"hostile leases (240: {n_trusted} with a trusted clock, {n_untrusted} without [{n_started_untrusted} started in this boot, {n_found_open_untrusted} "
          f"found open at boot]; {n_found_open} found open; {n_held_before} held first): the restriction ends at the first tick at or after slot end + 10 minutes "
          "(trusted clock, or the lease's own uptime bound end - start while untrusted); a reboot with an open lease and no clock is NEVER restored without a passing import test, nothing else",
          not problems and n_held_before > 40 and n_started_untrusted > 20 and n_found_open_untrusted > 5, "; ".join(problems[:3]) + f" held={n_held_before}")
    section_regressions(ctx, exe, env)
    section_power_cut()
    # the exhaustive small properties on the model itself
    ok = all(M.transition(6, e) in (6, 255) for e in range(0, 14)) and all(
        M.transition(s, e) != 2 for s in range(0, 8) for e in range(0, 14) if (s, e) not in ((1, 1), (0, 10)))
    check("exhaustive: the state machine has no other way into ACTIVE and BLOCKED is absorbing", ok)


def section_regressions(ctx: Ctx, exe: Path, env: dict) -> None:
    """The reviewer probes as named checks on the C++ header's answers. Each is a literal expectation of the corrected behaviour;
    each fails on the behaviour it replaces (the matching mutants in _gentle_charge_mutants.py re-introduce exactly that behaviour and
    must be killed)."""
    NOW = V.NOW
    # FINDING 1: target reached, the import after the restore would be 13,257 W against the 11,000 W ceiling: HOLD (import test), no restore
    t1 = V.with_(M.golden_tick(), target_reached=True, grid_mean_w=10000, in_force_a=120)
    # FINDING 1b: the same with a MEASURED end of grid charging: restore (CHARGING_OVER); and with no rise at all: restore (NO_RISE)
    t1b = V.with_(t1, charging_over=True)
    t1c = V.with_(t1, in_force_a=185)
    # FINDING 2: v 175, plan ceiling 120, request 120, aim in 60 s, SOC 99, ordinary budget spent, last write 100 s ago: refused (dwell), never forced
    r2 = V.with_(M.golden_request(), plan_ceiling_a=120, request_a=120, aim_epoch=NOW + 60, soc=99, ordinary_writes=8, since_last_write_s=100)
    r2b = V.with_(r2, since_last_write_s=700, ordinary_writes=2, aim_epoch=NOW + 7200, soc=50, plan_ceiling_a=0, v_a=120, request_a=175)  # slew +55 A: an increase is refused
    r2c = V.with_(r2b, plan_ceiling_a=0, reg210_a=120, v_a=185, request_a=120)                                      # a 210 fall: forced and exempt
    # FINDING 3: untrusted clock, slot end an hour ago, 20999 s of uptime, bound 7800 s, HOLDING: restore at the bound (was: HOLD until 21000 s)
    t3 = V.with_(M.golden_tick(), state=M.LS_HOLDING, time_trusted=False, end_epoch=NOW - 3600, lease_age_s=20999, bound_s=7800, grid_mean_w=10000)
    t3b = V.with_(t3, lease_age_s=7799, end_epoch=NOW + 600)                                         # one second before the bound: still held
    t3c = V.with_(M.golden_tick(), reboot_open=True, time_trusted=False, lease_age_s=300, bound_s=0xFFFFFFFF, grid_mean_w=10000)  # found open, no clock (Phase 2 fix A)
    t3d = V.with_(t3c, time_trusted=True)                                                             # the clock came back: the clock decides, hold
    t3e = V.with_(t3c, ct_ok=False, lease_age_s=0xFFFFFFFE)                                           # no measurement at any age: hold, never restore
    t3f = V.with_(t3c, grid_mean_w=2000)                                                              # the import test passes: restored by the test, not a timer
    t3g = V.with_(M.golden_tick(), time_trusted=True, lease_age_s=21000, bound_s=21000, grid_mean_w=10000)   # the 21000 s cap is gated by the import test
    t3h = V.with_(t3g, ct_ok=False)
    # FINDING 4 (S3 review): a restore ALREADY requested (found owed at boot after a power cut, or retried after a comms failure) skipped the import
    # test: the state RESTORING answered "restore" whatever the import was. Now every attempt is gated again, the owner's END (durable cause) is not.
    t4 = V.with_(M.golden_tick(), state=M.LS_RESTORING, grid_mean_w=10000)                            # automatic end, import test fails: HOLD, stays RESTORING
    t4b = V.with_(t4, owner_end=True)                                                                 # the owner's END is never gated
    t4c = V.with_(t4, now_epoch=NOW + 7200)                                                           # slot end + 10 min: the bound releases the hold
    t4d = V.with_(t4, grid_mean_w=2000)                                                               # the import test passes: restore
    # FINDING 5 (Phase 2 step A review, BLOCKER): an automatic end on the tick of a sudden import step. The 30 s mean (9,000 W) passed the import test, the
    # latest sample (13,000 W) was 2 kW over the ceiling, and the restore raised the import again with the lease over: HOLD (the larger of the two is judged)
    t5 = V.with_(M.golden_tick(), target_reached=True, grid_mean_w=9000, grid_latest_w=13000)
    t5b = V.with_(t5, target_reached=False, plan_age_s=1201)                                          # a lost plan on the same tick
    t5c = V.with_(t5, grid_latest_w=9000)                                                             # no step: the import test passes, restore
    t5d = V.with_(t5, owner_end=True)                                                                 # the owner's END is never gated
    t5e = V.with_(t5, state=M.LS_RESTORING)                                                           # a restore already requested is held too
    cases = [("tick", V.tokens(t1), "tick 3 2 78 85"), ("tick", V.tokens(t1b), "tick 4 1 78 82"), ("tick", V.tokens(t1c), "tick 4 1 78 84"),
             ("request", V.tokens(r2), "request 23 0"), ("request", V.tokens(r2b), "request 26 0"), ("request", V.tokens(r2c), "request 1 1"),
             ("tick", V.tokens(t3), "tick 4 1 0 81"), ("tick", V.tokens(t3b), "tick 3 2 0 85"), ("tick", V.tokens(t3c), "tick 3 2 73 85"),
             ("tick", V.tokens(t3d), "tick 3 2 73 85"), ("tick", V.tokens(t3e), "tick 3 2 71 86"), ("tick", V.tokens(t3f), "tick 4 1 73 83"),
             ("tick", V.tokens(t3g), "tick 3 2 71 85"), ("tick", V.tokens(t3h), "tick 3 2 71 86"),
             ("tick", V.tokens(t4), "tick 4 2 0 85"), ("tick", V.tokens(t4b), "tick 4 1 70 80"), ("tick", V.tokens(t4c), "tick 4 1 0 81"),
             ("tick", V.tokens(t4d), "tick 4 1 0 83"),
             ("tick", V.tokens(t5), "tick 3 2 78 85"), ("tick", V.tokens(t5b), "tick 3 2 77 85"), ("tick", V.tokens(t5c), "tick 4 1 78 83"),
             ("tick", V.tokens(t5d), "tick 4 1 70 80"), ("tick", V.tokens(t5e), "tick 4 2 0 85")]
    rc, out, err = run_harness(exe, [V.line(n, t) for n, t, _ in cases], env)
    bad = [f"{n}: got '{o}' want '{w}'" for (n, _t, w), o in zip(cases, out) if o != w]
    check("regression probes (C++ header): target reached holds on a failing import test and restores only on a measured end of charging or no rise; a "
          "plan-ceiling request is refused by the ordinary limits while a 210 fall stays forced; an untrusted clock restores at the lease's own bound; "
          "found open without a clock and the 21000 s uptime cap restore only through the import test (never on a timer); a restore already requested is gated again on every attempt (held on a failing import test, "
          "released by the owner's END, the bound or a passing test); an automatic end on the tick of a sudden import step (30 s mean passes, latest sample "
          "2 kW over the ceiling) holds and never restores into the step",
          rc == 0 and len(out) == len(cases) and not bad, "; ".join(bad[:3]) or f"rc={rc} {err}")


def section_power_cut() -> None:
    """The write-ahead evidence: a power cut at any boundary of a change (after the {V, P} commit, after the write landed, after the
    reread with V advanced in RAM only) leaves register 230 at a value the DURABLE evidence recognises, so the restore classifier can
    never call the lease's own residue FOREIGN. Negative controls: a write that lands before its commit, and a differing readback that
    is not kept as Q, ARE foreign. (The ev_* functions are the ones the C++ header proves equal to the model in [4].)"""
    rnd = V.Lcg(31337)
    bad = []
    n_cuts = n_foreign_wrong_order = n_foreign_no_q = 0
    for _run in range(400):
        o = rnd.pick([120, 150, 185])
        durable = M.ev_start(o)
        ram_v = o
        for _change in range(rnd.below(11) + 1):
            p = 5 + 5 * rnd.below((o - 5) // 5 + 1)
            if p == ram_v:
                continue
            previous = durable
            # 1. the write-ahead commit of {V, P} (V from RAM), BEFORE the ownership read and the write
            durable = M.ev_before_write(M.Evidence(o, ram_v, durable.p, durable.q), p)
            for live in (ram_v,):  # cut here: the write has not happened
                n_cuts += 1
                if M.classify_restore(True, live, durable) == M.CL_FOREIGN:
                    bad.append(f"cut after the commit: {live} {durable}")
            # 2. the write landed
            n_cuts += 1
            if M.classify_restore(True, p, durable) == M.CL_FOREIGN:
                bad.append(f"cut after the write: {p} {durable}")
            # the faulty order (write first, commit later): the durable evidence of the previous change does not know p
            if p not in (previous.o, previous.v, previous.p) and M.classify_restore(True, p, previous) == M.CL_FOREIGN:
                n_foreign_wrong_order += 1
            # 3. the reread matched: V := P in RAM only; the durable record still names V (old) and P (new)
            ram_v = M.ev_after_verify(M.Evidence(o, ram_v, p, durable.q)).v
            n_cuts += 1
            if M.classify_restore(True, ram_v, durable) == M.CL_FOREIGN or ram_v != p:
                bad.append(f"cut after the reread: {ram_v} {durable}")
        # an inverter that rounds: a differing readback is OWNED once kept as Q, FOREIGN if it is not
        q = 5 * (1 + rnd.below(30)) + 1
        kept = M.ev_readback(durable, q)
        if M.classify_restore(True, q, kept) != M.CL_OWNED:
            bad.append(f"a kept readback {q} is not owned")
        if q not in (durable.o, durable.v, durable.p) and M.classify_restore(True, q, durable) == M.CL_FOREIGN:
            n_foreign_no_q += 1
        # the restore: one exact write of O needs no further write
        if M.classify_restore(True, o, kept) != M.CL_ORIGINAL:
            bad.append("live == O must classify as ORIGINAL")
    check(f"power cut at every boundary of a change ({n_cuts} cuts over 400 leases): the durable evidence always recognises the live 230 "
          "(never FOREIGN), a differing readback is owned once kept as Q, the restored value classifies as ORIGINAL",
          not bad, "; ".join(bad[:2]))
    check(f"negative controls: a write that lands before its commit ({n_foreign_wrong_order} leases) and an unkept differing readback "
          f"({n_foreign_no_q}) ARE classified FOREIGN (so the check above can fail)", n_foreign_wrong_order > 50 and n_foreign_no_q > 50)


# ===========================================================================================================
# [6] and [7]
# ===========================================================================================================
def section_sanitizer(cxx: str, env: dict, inc: Path, ctx: Ctx, tmp: Path, suffix: str) -> None:
    exe_s = tmp / f"harness_san{suffix}"
    flavours = (["-fsanitize=address,undefined", "-fno-sanitize-recover=all"], ["-fsanitize=undefined", "-fsanitize-undefined-trap-on-error"])
    built = None
    for fl in flavours:
        r = run_cmd([cxx, "-std=gnu++17", "-O1", "-g"] + fl + ["-I", str(inc), str(HARNESS), "-o", str(exe_s)], env=env)
        if r.returncode == 0:
            built = " ".join(fl)
            break
    if built is None:
        check("the harness builds with a sanitizer (address,undefined, else undefined in trap mode)", False,
              r.stderr.decode("utf-8", "replace")[-400:])
        return
    rc, out, err = run_harness(exe_s, ctx.inputs, env)
    check(f"{len(ctx.inputs)} vectors replayed under {built}: no report (a trap or a report ends the run non-zero), identical answers",
          rc == 0 and out == ctx.expected, f"rc={rc} {err}")


def strip_golden(text: str) -> str:
    a = text.index("// ---- golden static_asserts")
    b = text.index("// ---- end golden static_asserts ----")
    return text[:a] + text[b:]


def section_mutation(cxx: str, env: dict, tmp: Path, ctx: Ctx, suffix: str) -> None:
    stripped = strip_golden(HEADER_TEXT)
    mdir = tmp / "mut"
    mdir.mkdir()
    # control: the stripped, unmutated header replays identically
    (mdir / HEADER.name).write_text(stripped, encoding="utf-8", newline="\n")
    exe = mdir / f"control{suffix}"
    r = run_cmd([cxx, "-std=gnu++17", "-O1", "-w", "-I", str(mdir), str(HARNESS), "-o", str(exe)], env=env)
    rc, out, _ = run_harness(exe, ctx.inputs, env) if r.returncode == 0 else (1, [], "")
    check("control: the header without its golden static_asserts replays identically (so a kill is the vectors or the properties, not a golden)",
          r.returncode == 0 and rc == 0 and out == ctx.expected)
    unique = True
    for name, old, new in MU.MUTANTS:
        if stripped.count(old) != 1 or "\n" in old or "\n" in new or old == new:
            unique = False
            print(f"        BAD MUTANT '{name}': old text occurs {stripped.count(old)} times / not single-line / unchanged")
    check(f"all {len(MU.MUTANTS)} mutants apply exactly once, on a single line", unique and len(MU.MUTANTS) >= 40)
    kills = {"compile": 0, "vectors": 0, "properties only": 0}
    survivors = []
    t0 = time.time()
    n_gold = len(ctx.golden)
    golden_kills = 0
    for k, (name, old, new) in enumerate(MU.MUTANTS):
        mtext = stripped.replace(old, new)
        d = mdir / f"m{k}"
        d.mkdir()
        (d / HEADER.name).write_text(mtext, encoding="utf-8", newline="\n")
        mexe = d / f"h{suffix}"
        r = run_cmd([cxx, "-std=gnu++17", "-O1", "-w", "-I", str(d), str(HARNESS), "-o", str(mexe)], env=env)
        if r.returncode != 0:
            kills["compile"] += 1
            print(f"        killed (compile): {name}")
            shutil.rmtree(d, ignore_errors=True)
            continue
        rc, out, _ = run_harness(mexe, ctx.inputs, env)
        diff = first_diff(out, ctx.expected)
        if diff >= 0 or rc != 0:
            kills["vectors"] += 1
            if first_diff(out[:n_gold], ctx.expected[:n_gold]) >= 0:
                golden_kills += 1
            print(f"        killed (vectors{', golden' if first_diff(out[:n_gold], ctx.expected[:n_gold]) >= 0 else ''}): {name}")
        else:
            viol = evaluate_properties(ctx, out)
            if any(viol.values()):
                kills["properties only"] += 1
                print(f"        killed (properties only): {name}")
            else:
                survivors.append(name)
                print(f"        SURVIVED: {name}")
        shutil.rmtree(d, ignore_errors=True)
    print(f"        {len(MU.MUTANTS)} mutants in {time.time() - t0:.0f} s: {kills}; {golden_kills} of the vector kills also by the {n_gold} golden vectors alone")
    unexplained = [s for s in survivors if s not in MU.EQUIVALENT]
    check(f"every one of {len(MU.MUTANTS)} single-line mutants is killed (survivors: {survivors or 'none'})", not unexplained, ", ".join(unexplained))
    for s in survivors:
        if s in MU.EQUIVALENT:
            print(f"        equivalent survivor: {s}: {MU.EQUIVALENT[s]}")


if __name__ == "__main__":
    sys.exit(main())
