#!/usr/bin/env python3
"""pull request 96 coverage gap FW-G4: the broken header copies of the two fw25 suites that never ran, and proof that each of those breaks is caught once it is written so that it builds.

THE GAP. test_fw25_reraise.py and test_fw25_target_stop.py build each broken copy of firmware/include/ecco_r1_runtime.h with -Wall -Wextra -Wpedantic -Werror. A copy that does not build is skipped in
silence and counted as caught ("if br.returncode != 0: ... continue"; the two JOINED memory checks of the planned-stop suite sit under "if br.returncode == 0:" with no else). Eleven of those copies
never build (a twelfth, 'the step is 40 A', is refused by a static assertion of the harness, which is a real kill): ten of the re-raise rule (among them "the stable count is not needed" and "a lease with no forced decrease is gated too", the two core conditions of the permission to raise a current) and
the memory of the slot table. So the lines "every one of N single-line mutants is killed" overstate by eleven, and the joined proof of the slot-table memory never ran. This file does not change
either suite (they are frozen); it proves the missing part.

  [1] the census   the two suites' own lists of broken header copies are read from their source (ast, no suite is run); each copy is built with the suites' own flags. The copies that do NOT build are
                   EXACTLY the eleven known ones (pinned by name): a twelfth, or one that starts building, changes the census and fails here, so a copy can never again stop building unseen
  [2] rewritten    each of the eleven is written again so that it builds (the parameter stays in use: "false && ...", "+ 0 * ...") and the right detector must fail for it:
                   the pure-function reference of the re-raise suite (props) for the ten, and for the slot-table memory the direct cases of the planned-stop suite (direct) and the two joined nights
                   (an unknown slot table at the first lease tick and, with a slow stop, at the second)
  [3] controls     the unbroken header passes props, direct and both joined nights

Nothing is flashed or installed. Builds and runs only below the temporary directory ($TEMP). No hardware, no network.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import test_fw25_reraise as RR  # noqa: E402
import test_fw25_target_stop as TS  # noqa: E402

CHK = H.Checker()
check = CHK.check

HEADER = "ecco_r1_runtime.h"

# the eleven copies that never build today (descriptions as the two suites write them); the rewrites keep every parameter in use so that they build with -Wall -Wextra -Wpedantic -Werror
KNOWN_RR = {
    "a stale CT still counts": "  if ((false && !ct_ok) || since_write_s < kReraiseSettleS) return 0;",
    "a write in the last 90 s still counts": "  if (!ct_ok || (false && since_write_s < kReraiseSettleS)) return 0;",
    "only the mean is judged": "const int64_t est = (int64_t) mean_w + 0 * (int64_t) latest_w;",
    "the step's own power is not counted": "if (est + 0 * (int64_t) rise_w + (int64_t) kReraiseMarginW > (int64_t) ceiling_w) return 0;",
    "a lease with no forced decrease is gated too": "if ((false && forced_writes == 0) || plan_request_a <= v_a) return plan_request_a;",
    "the stable count is not needed": "if (false && ok_ticks < kReraiseStableTicks) return 0;",
    "the step is not limited": "  const uint16_t to = (uint16_t) (plan_request_a + 0 * want);",
    "the step ignores the floor (review FW-R3)": "  const uint16_t want = (uint16_t) (step_up + 0 * floor_up);",
    "the step ignores the 20 A step and goes to the floor": "  const uint16_t want = (uint16_t) (floor_up + 0 * step_up);",
    "the request ignores the floor": "  const uint16_t to = r1_reraise_target(plan_request_a, v_a, (uint16_t) (0 * floor_a));\n  if (to == 0)",
}
KNOWN_TS = {
    "the memory of the slot table is never believed (review FW-R1)": "  return false && rt.target_applies_have && f.plan_target != 0;",
}


def header_mutants(path: Path) -> list[tuple[str, str, str]]:
    """(description, old, new) of every broken header copy listed in main() of a suite, read from its source without running it."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    names: dict[str, str] = {}
    for n in ast.walk(main):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            names[n.targets[0].id] = n.value.value

    def ev(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return names[node.id]
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            return ev(node.left) + ev(node.right)
        if isinstance(node, ast.Tuple):
            return tuple(ev(e) for e in node.elts)
        raise ValueError(f"unexpected node {type(node).__name__} in a mutant list")
    for n in ast.walk(main):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "mutants" for t in n.targets) and isinstance(n.value, ast.List):
            return [ev(e) for e in n.value.elts]
    raise ValueError(f"no mutants list in {path.name}")


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("pr96cov_fw25_mb_")
    try:
        src = (H.INCLUDE / HEADER).read_text(encoding="utf-8")
        rr_list = header_mutants(HERE / "test_fw25_reraise.py")
        ts_list = header_mutants(HERE / "test_fw25_target_stop.py")
        print(f"[1] the census: {len(rr_list)} header copies of the re-raise suite and {len(ts_list)} of the planned-stop suite")
        check("the two lists were read from the suites' own source (26 and 70 copies at the time of writing, never fewer)", len(rr_list) >= 26 and len(ts_list) >= 70, f"{len(rr_list)} {len(ts_list)}")
        not_building: dict[str, list[str]] = {"rr": [], "ts": []}
        kills_at_compile: dict[str, list[str]] = {"rr": [], "ts": []}
        why: dict[str, bytes] = {}
        stale: list[str] = []
        exe0 = tmp / "base_rr.exe"
        r0 = H.build(cxx, HERE / "fw25_reraise_harness.cpp", [H.INCLUDE], exe0)
        r1 = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [H.INCLUDE], tmp / "base_ts.exe")
        check("the two harnesses build against the unbroken header with -Wall -Wextra -Wpedantic -Werror", r0.returncode == 0 and r1.returncode == 0, (r0.stderr + r1.stderr).decode("utf-8", "replace")[:500])
        if r0.returncode != 0 or r1.returncode != 0:
            CHK.finish("pr96cov fw25 mutants build")
        for key, lst, harness in (("rr", rr_list, "fw25_reraise_harness.cpp"), ("ts", ts_list, "fw25_target_stop_harness.cpp")):
            for i, (desc, old, new) in enumerate(lst):
                if src.count(old) != 1:
                    stale.append(f"{key}: {desc}")
                    continue
                inc = H.private_copy(tmp, f"c_{key}{i}")
                H.mutate(inc, HEADER, old, new)
                br = H.build(cxx, HERE / harness, [inc], tmp / f"c_{key}{i}.exe")
                H.cleanup(inc)
                if br.returncode != 0:
                    if b"static assertion failed" in br.stderr:
                        kills_at_compile[key].append(desc)          # the harness itself refuses this copy at compile time: a real kill, not a silent skip
                    else:
                        not_building[key].append(desc)
                        why[desc] = br.stderr
        check("every broken copy's old text still occurs exactly once in the header (no stale copy)", not stale, "; ".join(stale[:3]))
        want_rr, want_ts = sorted(KNOWN_RR), sorted(KNOWN_TS)
        check("the copies that the HARNESS refuses with a static assertion are a real kill at compile time: exactly 'the step is 40 A' (kReraiseStepA must stay under the ordinary slew)", kills_at_compile["rr"] == ["the step is 40 A"] and kills_at_compile["ts"] == [], str(kills_at_compile))
        check("every other copy that does not build fails on an unused parameter or variable (the ten of the re-raise rule and the slot-table memory), not on a real error", all(b"unused" in why[d] for d in why), str([d for d in why if b"unused" not in why[d]]))
        check("the re-raise suite's copies that do NOT build are exactly the ten known ones", sorted(not_building["rr"]) == want_rr, f"extra {sorted(set(not_building['rr']) - set(want_rr))} missing {sorted(set(want_rr) - set(not_building['rr']))}")
        check("the planned-stop suite's copies that do NOT build are exactly the one known one (the slot-table memory)", sorted(not_building["ts"]) == want_ts, f"extra {sorted(set(not_building['ts']) - set(want_ts))} missing {sorted(set(want_ts) - set(not_building['ts']))}")

        print("[2] the eleven, written so that they build")
        rr_old = dict((d, o) for d, o, _n in rr_list)
        ts_old = dict((d, o) for d, o, _n in ts_list)
        # [3] controls first: the unbroken header passes every detector
        print("[3] controls")
        bad_props = RR.props(exe0)
        check("control: the pure-function reference of the re-raise suite passes on the unbroken header", not bad_props, "; ".join(bad_props[:2]))
        exe_ts = tmp / "base_ts.exe"
        bad_direct = TS.direct(exe_ts)
        check("control: the direct cases of the planned-stop suite pass on the unbroken header", not bad_direct, "; ".join(bad_direct[:2]))
        fix_fw = TS.ds.load_firmware_text(TS.LIVE_TEXT)
        rb, lb = TS.night(fix_fw, exe_ts, fail_reads=6)
        base_active = [a for i, a, st_, s, rr, gh in lb]
        ok_base = base_active == [True, True, True, False] and TS.clean_night(rb, lb)
        rb.close()
        r1n, l1n = TS.night(fix_fw, exe_ts, unknown_ticks=(1,))
        ok_first = TS.clean_night(r1n, l1n)
        r1n.close()
        check("control: the joined nights (the slow-stop baseline and an unknown slot table at the first lease tick) are clean on the unbroken header", ok_base and ok_first, f"{base_active} {ok_first}")
        for i, (desc, new) in enumerate(sorted(KNOWN_RR.items())):
            old = rr_old[desc]
            inc = H.private_copy(tmp, f"w_rr{i}")
            ok = H.mutate(inc, HEADER, old, new)
            mexe = tmp / f"w_rr{i}.exe"
            br = H.build(cxx, HERE / "fw25_reraise_harness.cpp", [inc], mexe)
            H.cleanup(inc)
            check(f"rewritten copy builds: {desc}", ok and br.returncode == 0, br.stderr.decode("utf-8", "replace")[:300])
            if not (ok and br.returncode == 0):
                continue
            try:
                got = RR.props(mexe)
            except Exception as exc:  # noqa: BLE001 - a crashed or hung copy is caught too
                got = [f"crash {exc!r}"]
            check(f"caught by the pure-function reference of the re-raise suite: {desc}", bool(got), "the whole reference passed")
        for desc, new in sorted(KNOWN_TS.items()):
            old = ts_old[desc]
            inc = H.private_copy(tmp, "w_ts")
            ok = H.mutate(inc, HEADER, old, new)
            mexe = tmp / "w_ts.exe"
            br = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [inc], mexe)
            H.cleanup(inc)
            check(f"rewritten copy builds: {desc}", ok and br.returncode == 0, br.stderr.decode("utf-8", "replace")[:300])
            if not (ok and br.returncode == 0):
                continue
            got = TS.direct(mexe)
            check(f"caught by the direct cases of the planned-stop suite: {desc}", bool(got), "every direct case passed")
            rm, lm = TS.night(fix_fw, mexe, unknown_ticks=(1,))
            killed1 = not TS.clean_night(rm, lm)
            rm.close()
            check(f"caught by the joined night with an unknown slot table at the FIRST lease tick: {desc}", killed1, "the night was clean")
            rm, lm = TS.night(fix_fw, mexe, fail_reads=6, unknown_ticks=(2,))
            killed2 = [a for i, a, st_, s, rr, gh in lm] != base_active
            rm.close()
            check(f"caught by the joined slow-stop night with an unknown slot table at the SECOND lease tick: {desc}", killed2, "the night was as the baseline")
        CHK.finish("pr96cov fw25: the broken copies that never built are caught once they build")
    finally:
        H.cleanup(tmp)


if __name__ == "__main__":
    main()
