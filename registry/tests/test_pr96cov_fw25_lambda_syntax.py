#!/usr/bin/env python3
"""pull request 96 coverage gap FW-G5: the C++ of the edited firmware lambdas is well formed (re-raise tracker, planned-stop hold, raise request, three Dump latch conditions).

THE GAP. The edited lambdas of the lease tick and of the Dump controller run offline only through a Python translation (registry/tests/_gentle_sim.py, _dump_sim.py), which knows no types, no const and no
references: a typing slip (a const reference that is assigned to, a missing argument, a misspelt function) would pass every behavioural suite and would only be found by the hosted compile job after a
push. This suite closes that gap as far as it can be closed without the ESPHome toolchain: it cuts the six edited blocks out of the firmware text by their exact anchors, turns each id(name) into a
variable of the type the YAML global declares, declares the few locals the blocks use (ms, in_force, ct_ok, mean_w, latest_w, t) with the types of the lambda, wraps every block in its own function and
compiles the lot with the compiler of ECCO_CXX, -std=gnu++17 -fsyntax-only -Wall -Wextra -Werror, against the REAL firmware/include/ecco_r1_runtime.h and ecco_gentle_charge.h (the marker states the Dump sites compare with come from ecco_durable_snapshot.h, which needs the ESPHome toolchain: a stand-in of its enum, proved equal to the real text).

  [1] the cut      each of the six blocks occurs exactly once in the firmware text and uses only globals that the YAML declares with a plain C type
  [2] the compile  the six blocks compile clean (also as gnu++20)
  [3] mutation     three broken copies are each refused by the compiler: a const reference that the next line assigns through (hold block), a missing argument (tracker) and a misspelt function (raise request)

What it does NOT prove: ESPHome's generated glue, link-time or run-time behaviour, or the ESP-IDF API surface. The full local compile (T-008) or the hosted compile job must pass on the exact tip before any
flash; nothing is flashed without the owner. Writes only below the temporary directory. No hardware, no network.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import _dump_sim as ds  # noqa: E402
import test_fw25_dump_latch as DL  # noqa: E402
import test_fw25_reraise as RR  # noqa: E402
import test_fw25_target_stop as TS  # noqa: E402

CHK = H.Checker()
check = CHK.check

LIVE = TS.LIVE_TEXT
TRACK_FROM = "          // fw25 (RR1): the stable-margin tracker"
TRACK_TO = "          // An operator lockout, an unreadable record or a transaction in flight: no decision this tick."
ID = re.compile(r"\bid\(\s*([A-Za-z_]\w*)\s*\)")
# ecco_durable_snapshot.h itself needs the ESPHome preferences header, which exists only in the ESPHome toolchain: the Dump sites need just the marker states, stood in here and proved equal to the real header's enum
MARKER_STANDIN = "namespace ecco_durable { enum MarkerState : uint8_t { MARKER_CLEAR = 0, MARKER_RESTORE_REQUIRED = 1, MARKER_RESTORE_VERIFIED_PENDING_CLEAR = 2 }; }"
PLAIN_C = {"bool", "uint8_t", "uint16_t", "uint32_t", "int", "int8_t", "int16_t", "int32_t", "float"}


def blocks(text: str) -> dict[str, tuple[str, str]]:
    """name -> (the C++ of the block cut out of the firmware text, the parameters of the function it is wrapped in)."""
    i, j = text.index(TRACK_FROM), text.index(TRACK_TO)
    hold = TS.WAIT_BLOCK[TS.WAIT_BLOCK.index("          if (t.target_reached) {"):]
    out = {
        "tracker": (text[i:j], "uint32_t ms, uint16_t in_force, bool ct_ok, int32_t mean_w, int32_t latest_w"),
        "hold": (hold, "uint32_t ms, ecco_gentle::TickIn &t"),
        "request": (RR.REQ_NEW, "void"),
    }
    # the three Dump latch sites: each is the end of an if condition, cut from the fixed text of test_fw25_dump_latch.py (its own anchors); wrapped in an if of its own
    wraps = ("if (", "if (", "if (!(")
    for (label, new, _old), w in zip(DL.SITES, wraps):
        frag = new.rstrip()
        close = "" if frag.endswith("}") else "\n}"
        out["dump " + label] = (w + frag.lstrip() + close + "\n", "void")
    return out


def source(parts: dict[str, tuple[str, str]], globals_: dict[str, str]) -> str:
    names = sorted({n for code, _p in parts.values() for n in ID.findall(code)})
    lines = ["#include <algorithm>", "#include <cmath>", "#include <cstdint>", "#include <cstdio>", '#include "ecco_gentle_charge.h"', '#include "ecco_r1_runtime.h"', "", MARKER_STANDIN, ""]
    for n in names:
        lines.append(f"{globals_[n]} g_{n};")
    lines.append("")
    for k, (code, params) in parts.items():
        fn = re.sub(r"\W+", "_", k)
        body = ID.sub(lambda m: "g_" + m.group(1), code)
        lines.append(f"void site_{fn}({'' if params == 'void' else params}) {{\n{body}\n}}\n")
    lines.append("int main() { return 0; }")
    return "\n".join(lines) + "\n"


def compile_src(cxx: str, tmp: Path, name: str, src: str, std: str):
    p = tmp / f"{name}.cpp"
    p.write_text(src, encoding="utf-8", newline="\n")
    return H.run_cmd([cxx, f"-std={std}", "-fsyntax-only", "-Wall", "-Wextra", "-Werror", "-I", str(H.INCLUDE), str(p)])


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("pr96cov_fw25_lam_")
    try:
        print("[1] the cut")
        fw = ds.load_firmware_text(LIVE)
        gtypes = {g["id"]: str(g["type"]) for g in fw["globals"]}
        parts = blocks(LIVE)
        check("the tracker, the hold and the raise request block each occur exactly once in the firmware text", LIVE.count(TRACK_FROM) == 1 and LIVE.count(TRACK_TO) == 1 and LIVE.count(TS.WAIT_BLOCK) == 1 and LIVE.count(RR.REQ_NEW) == 1,
              f"{LIVE.count(TRACK_FROM)} {LIVE.count(TRACK_TO)} {LIVE.count(TS.WAIT_BLOCK)} {LIVE.count(RR.REQ_NEW)}")
        check("the three Dump latch sites each occur exactly once (their own anchors from test_fw25_dump_latch.py)", all(LIVE.count(new) == 1 for _l, new, _o in DL.SITES), "")
        check("six blocks were cut (tracker, hold, request, three Dump latch sites)", len(parts) == 6, str(list(parts)))
        used = sorted({n for code, _p in parts.values() for n in ID.findall(code)})
        check("every id(...) of the six blocks is a global the YAML declares, with a plain C type", all(n in gtypes and gtypes[n] in PLAIN_C for n in used), str([(n, gtypes.get(n)) for n in used if n not in gtypes or gtypes[n] not in PLAIN_C]))
        if len(parts) != 6 or not all(n in gtypes for n in used):
            CHK.finish("pr96cov fw25 lambda syntax")
        snap = (H.INCLUDE / "ecco_durable_snapshot.h").read_text(encoding="utf-8")
        enum = re.search(r"enum MarkerState : uint8_t \{\s*MARKER_CLEAR = 0,\s*MARKER_RESTORE_REQUIRED = 1,\s*MARKER_RESTORE_VERIFIED_PENDING_CLEAR = 2,\s*\};", snap)
        check("the marker states that the stand-in declares are exactly the real header's (ecco_durable_snapshot.h)", enum is not None and "namespace ecco_durable" in snap, "")
        good = source(parts, gtypes)

        print("[2] the compile")
        for std in ("gnu++17", "gnu++20"):
            r = compile_src(cxx, tmp, "good_" + std.replace("+", "p"), good, std)
            check(f"the six blocks compile clean with -std={std} -fsyntax-only -Wall -Wextra -Werror against the real headers", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:900])

        print("[3] mutation: three broken copies are each refused by the compiler")
        mutants = [
            ("a const reference that the next line assigns through (the hold block)", "hold", "ecco_r1::R1Facts &r1w = ecco_r1::r1_facts();", "const ecco_r1::R1Facts &r1w = ecco_r1::r1_facts();"),
            ("a missing argument of the stable-margin tracker call", "tracker", ", id(gentle_import_ceiling_w), rr_rise_w, rr_since_write_s)", ", id(gentle_import_ceiling_w), rr_rise_w)"),
            ("a misspelt function in the raise request", "request", "ecco_r1::r1_reraise_request(", "ecco_r1::r1_reraise_requst("),
        ]
        for label, key, old, new in mutants:
            code, params = parts[key]
            check(f"the mutation text occurs exactly once in the {key} block: {label}", code.count(old) == 1, str(code.count(old)))
            broken = dict(parts)
            broken[key] = (code.replace(old, new), params)
            r = compile_src(cxx, tmp, "bad_" + key, source(broken, gtypes), "gnu++17")
            check(f"the compiler refuses: {label}", r.returncode != 0 and b"error" in r.stderr, r.stderr.decode("utf-8", "replace")[:300])
        CHK.finish("pr96cov fw25: the edited lambdas are well-formed C++ (six blocks, real headers, three broken copies refused)")
    finally:
        H.cleanup(tmp)


if __name__ == "__main__":
    main()
