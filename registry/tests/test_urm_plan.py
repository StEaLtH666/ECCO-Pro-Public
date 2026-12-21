#!/usr/bin/env python3
"""R1 D3b, T-003 (part 1): the Universal Recovery Manager's RESTORE PLANNER: C++ header, Python model and the contract's restore classes agree.

Header firmware/include/ecco_urm_plan.h, model registry/urm_model.py, interactive host harness registry/tests/urm_plan_harness.cpp.

  [1] the header compiles under three standards with -Werror and the harness builds;
  [2] DIRECTED scenarios with expectations written here by hand from the contract's restore table (4.2): the F4 aftermath, a lease aftermath, the owner's saved
      0 % targets restored AS SAVED, CTX and out-of-domain blocks, restrictive before raises, re-tick one slot at a time and only when allowed;
  [3] 4000 random (profile, live) pairs: every answer of the C++ header equals the model's;
  [4] PROPERTIES of the restore classes over a simulated inverter driven by the C++ planner to its end (800 random runs): only E1 registers are ever written; 244 only
      0 -> 2; a restrictive step never moves toward permissive; no write ever exceeds the saved profile; a source bit is set only by a gated re-tick of a profile
      Grid slot, one slot per step, and never on a slot that is not tickable; clears preserve bits 1..15; raises start only when no restrictive difference remains;
      the run ends DONE with the live state EQUAL to the saved profile (0 % targets included) or HELD / BLOCKED with the reason; at most 45 steps;
  [5] the verify and PROTECT_ONLY outcome, the hold-to-result table, the restore bound, the backoff table and the boot resume classifier;
  [6] MUTATION: single-line mutants of the header are each killed.

Writes only below the temporary directory. No hardware, no network.
"""

from __future__ import annotations

import random
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import ecco_r1_contract as K  # noqa: E402
import fallback_profile_v2 as P  # noqa: E402
import safe_release_model as G  # noqa: E402
import urm_model as U  # noqa: E402

CHK = H.Checker()
check = CHK.check
RE, R = U.RE, U.R
LIVE_PARAMS = ("r230", "r232", "r243", "r244", "r248")


def make_profile(sources=(1, 0, 0, 1, 0, 0), targets=(100, 5, 5, 5, 5, 5), powers=(3000,) * 6, r230=185, r232=1, r243=0, r248=1,
                 times=(30, 530, 1130, 1430, 1830, 2230), generation=3) -> P.FallbackProfileV2:
    p = P.FallbackProfileV2(magic=P.PROFILE_V2_MAGIC, schema=2, size=112, generation=generation, captured_epoch=1797000000, flags=0, reg244=2, reg256_261=list(powers),
                            reg268_273=list(targets), reg274_279=list(sources), reg232=r232, reg243=r243, reg248=r248, reg250_255=list(times), reg230=r230, reg245=8000,
                            reg247=1, reg210=185, reg211=185, save_nonce=0xA1B2C3D4)
    return P.seal_profile_v2(p)


def live_of(p: P.FallbackProfileV2, **kw) -> U.UrmLive:
    l = U.UrmLive(r230=p.reg230, r232=p.reg232, r243=p.reg243, r244=p.reg244, r248=p.reg248, power=list(p.reg256_261), target=list(p.reg268_273),
                  source=list(p.reg274_279), times=list(p.reg250_255))
    for k, v in kw.items():
        if k in ("power", "target", "source", "times"):
            setattr(l, k, list(v))
        else:
            setattr(l, k, v)
    return l


def live_args(l: U.UrmLive) -> str:
    return " ".join(str(x) for x in [l.r230, l.r232, l.r243, l.r244, l.r248] + l.power + l.target + l.source + l.times)


def phex(p: P.FallbackProfileV2) -> str:
    return P.encode_profile_v2(p).hex()


def cpp_next(cpp: H.Interactive, p, l, tick: int) -> tuple[list, list]:
    head, gate = cpp.ask(f"NEXT {phex(p)} {tick} {live_args(l)}").split("|")
    return [int(x) for x in head.split()], [int(x) for x in gate.split()]


def model_next(p, l, tick: int) -> tuple[list, list]:
    s = U.urm_next_step(p, l, tick)
    g = U.urm_gate_in(s, l)
    return list(s.key()), [g.kind, g.live_a, g.target_a, g.power_old_w, g.power_new_w, int(g.grid_active), int(g.latch_exempt)]


def cpp_facts(cpp, p, l) -> list:
    return [int(x) for x in cpp.ask(f"FACTS {phex(p)} {live_args(l)}").split()]


def model_facts(p, l) -> list:
    return [int(U.urm_ctx_equal(p, l)), int(U.urm_live_in_domain(l)), int(U.urm_e1_equal(p, l)), U.urm_diff_mask(p, l), int(U.urm_differs_raising(p, l)),
            int(U.urm_no_grid_bit(l)), U.urm_verify_result(p, l, True), U.urm_verify_result(p, l, False), U.urm_protect_only_result(p, l),
            U.urm_restrictive_step(p, l, False, False).index, U.urm_restrictive_step(p, l, True, True).index]


def apply_step(l: U.UrmLive, s: U.UrmStep, written: int | None = None) -> U.UrmLive:
    """The simulated inverter takes a single-word write (written overrides the value, for a sized 230 raise)."""
    n = l.copy()
    v = s.value if written is None else written
    if s.reg == 230:
        n.r230 = v
    elif s.reg == 244:
        n.r244 = v
    elif 256 <= s.reg <= 261:
        n.power[s.reg - 256] = v
    elif 268 <= s.reg <= 273:
        n.target[s.reg - 268] = v
    elif 274 <= s.reg <= 279:
        n.source[s.reg - 274] = v
    else:
        raise AssertionError(f"write to a register outside the E1 set: {s.reg}")
    return n


def random_profile(rng: random.Random) -> P.FallbackProfileV2:
    return make_profile(sources=[rng.choice((0, 1)) for _ in range(6)], targets=[rng.choice((0, 0, 5, 20, 80, 100)) for _ in range(6)],
                        powers=[rng.choice((500, 1500, 3000, 8000)) for _ in range(6)], r230=rng.choice((120, 150, 185)), r232=rng.choice((0, 1)), r243=rng.choice((0, 1, 2)),
                        r248=rng.choice((0, 1)), times=[rng.choice((0, 30, 530, 1130, 2230)) for _ in range(6)])


def random_live(rng: random.Random, p: P.FallbackProfileV2, ctx_ok: bool = True, domain_ok: bool = True) -> U.UrmLive:
    l = live_of(p)
    for i in range(6):
        if rng.random() < 0.25:
            l.source[i] = rng.choice((0, 1))
        if rng.random() < 0.25:
            l.power[i] = rng.choice((500, 1500, 3000, 6000, 8000))
        if rng.random() < 0.25:
            l.target[i] = rng.choice((0, 5, 20, 80, 100))
    if rng.random() < 0.5:
        l.r230 = rng.choice((5, 60, 120, 150, 185))
    if rng.random() < 0.2:
        l.r244 = 0
    if not ctx_ok:
        which = rng.randrange(4)
        if which == 0:
            l.r232 ^= 1
        elif which == 1:
            l.r243 = (l.r243 + 1) % 3
        elif which == 2:
            l.r248 ^= 1
        else:
            l.times[rng.randrange(6)] += 1
    if not domain_ok:
        which = rng.randrange(4)
        if which == 0:
            l.r244 = 1
        elif which == 1:
            l.r230 = rng.choice((0, 200))
        elif which == 2:
            l.source[rng.randrange(6)] = rng.choice((2, 3, 0x8001))
        else:
            l.target[rng.randrange(6)] = 101
    return l


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("urm_plan_")
    try:
        print("[1] the header compiles")
        for std in ("c++14", "gnu++17", "c++20"):
            r = H.syntax_only(cxx, "ecco_urm_plan.h", H.INCLUDE, std, tmp)
            check(f"ecco_urm_plan.h compiles under {std} with -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:400])
        exe = tmp / "urm_plan_harness.exe"
        r = H.build(cxx, HERE / "urm_plan_harness.cpp", [H.INCLUDE], exe)
        check("the host harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:600])
        if r.returncode != 0:
            CHK.finish("urm plan")
        cpp = H.Interactive(exe)

        print("[2] directed scenarios (expectations written by hand from the contract's restore table)")
        p = make_profile()  # slots 1 and 4 are Grid slots, slot 1 target 100, slots 2-6 target 5, 230 = 185
        FULL = 0b111111

        def step(l, tick=FULL):
            c, _ = cpp_next(cpp, p, l, tick)
            m, _ = model_next(p, l, tick)
            return c, m

        c, m = step(live_of(p))
        check("live equals the profile: DONE", c[0] == U.US_DONE and c == m)
        c, m = step(live_of(p, r244=0))
        check("244 = 0 (export allowed) is written to 2 first (index 1), no gate", c[:6] == [U.US_WRITE, 0, 0, 244, 2, 0] and c[9] == 1 and c == m)
        c, m = step(live_of(p, source=[1, 0, 1, 1, 0, 0], r244=0))
        check("244 comes before a source clear", c[3] == 244 and c == m)
        c, m = step(live_of(p, source=[1, 0, 1, 1, 0, 0]))
        check("a Grid bit the profile does not have (slot 3) is cleared: word 276 written 0, no gate", c[:6] == [U.US_WRITE, 0, 0, 276, 0, 3] and c[9] == 4 and c == m)
        c, m = step(live_of(p, source=[1, 0, 0, 1, 0, 0], power=[3000, 3000, 6000, 3000, 3000, 3000]))
        check("a power above the profile is lowered to the profile (register 258)", c[:6] == [U.US_WRITE, 0, 0, 258, 3000, 3] and c[9] == 10 and c == m)
        c, m = step(live_of(p, target=[100, 5, 5, 40, 5, 5]))
        check("a target above the profile is lowered (register 271 to 5)", c[:6] == [U.US_WRITE, 0, 0, 271, 5, 4] and c[9] == 17 and c == m)
        p120 = make_profile(r230=120)
        c, _ = cpp_next(cpp, p120, live_of(p120, r230=185), 0)
        check("230 above the saved normal current is lowered to it (restrictive, no gate)", c[:6] == [U.US_WRITE, 0, 0, 230, 120, 0] and c[9] == 20)
        # the F4 aftermath: every Grid bit cleared, 230 as it was
        aft = live_of(p, source=[0] * 6)
        c, m = step(aft, 0)
        check("F4 aftermath, no slot tickable: HELD with R_BASELINE_TICK_HELD, nothing written", c[0] == U.US_HELD and c[11] == R["R_BASELINE_TICK_HELD"] and c == m)
        c, m = step(aft, 0b000001)
        check("F4 aftermath, slot 1 tickable: re-tick slot 1 (word 274 written 1) THROUGH THE GATE as RK_RETICK_SOURCE, grid_active", c[:6] == [U.US_WRITE, 1, G.RK_RETICK_SOURCE, 274, 1, 1]
              and c[9] == 40 and c == m)
        _, g = cpp_next(cpp, p, aft, 0b000001)
        check("the gate input of a re-tick carries the live 230 and latch_exempt", g[0] == G.RK_RETICK_SOURCE and g[1] == 185 and g[5] == 1 and g[6] == 1)
        c, m = step(aft, 0b001000)
        check("only the tickable slot is ticked: slot 4 (word 277) while slot 1 is not allowed", c[:6] == [U.US_WRITE, 1, G.RK_RETICK_SOURCE, 277, 1, 4] and c == m)
        c, m = step(live_of(p, source=[1, 0, 0, 0, 0, 0]), 0b000001)
        check("slot 1 already ticked, slot 4 not tickable: HELD, no write", c[0] == U.US_HELD and c == m)
        # the order of raises: floor target, then 230, then power, then Grid target, then re-tick
        low = live_of(p, source=[0] * 6, r230=60, power=[1000] * 6, target=[0] * 6)
        c, m = step(low, FULL)
        check("raises: the first is a non-Grid slot target (slot 2, register 269) as RK_RAISE_TARGET_FLOOR (delta 0, still gated)", c[:6] == [U.US_WRITE, 1, G.RK_RAISE_TARGET_FLOOR, 269, 5, 2]
              and c[9] == 22 and c == m)
        l2 = live_of(p, source=[0] * 6, r230=60, power=[1000] * 6, target=[0, 5, 5, 0, 5, 5])
        c, m = step(l2, FULL)
        check("then 230: the TARGET 185 is passed to the gate (it may size it down)", c[:6] == [U.US_WRITE, 1, G.RK_RAISE_230, 230, 185, 0] and c[9] == 27 and c[6] == 60 and c == m)
        l3 = live_of(p, source=[0] * 6, power=[1000] * 6, target=[0, 5, 5, 0, 5, 5])
        c, m = step(l3, FULL)
        check("then the slot powers (RK_RAISE_POWER with old 1000 and new 3000)", c[:3] == [U.US_WRITE, 1, G.RK_RAISE_POWER] and c[3] == 256 and c[7] == 1000 and c[8] == 3000 and c == m)
        l4 = live_of(p, source=[0] * 6, target=[0, 5, 5, 0, 5, 5])
        c, m = step(l4, FULL)
        check("then a Grid slot's target (slot 1, register 268 to 100) as RK_RAISE_TARGET_GRID... slot 4 is a Grid slot too, slot 1 first",
              c[:6] == [U.US_WRITE, 1, G.RK_RAISE_TARGET_GRID, 268, 100, 1] and c[9] == 34 and c == m)
        # the owner's saved 0 % targets are restored AS SAVED
        pz = make_profile(sources=(1, 0, 0, 0, 0, 0), targets=(100, 0, 0, 0, 0, 0))
        lz = live_of(pz, target=[100, 5, 5, 5, 5, 5])
        c, _ = cpp_next(cpp, pz, lz, FULL)
        check("the owner's saved 0 % target is restored as saved: the live 5 % is LOWERED to 0 (never kept, never raised to a default)", c[:6] == [U.US_WRITE, 0, 0, 269, 0, 2])
        lz2 = live_of(pz, target=[100, 0, 0, 0, 0, 0])
        c, _ = cpp_next(cpp, pz, lz2, FULL)
        check("a profile whose live state already holds the saved 0 % targets needs nothing", c[0] == U.US_DONE)
        # blocks
        c, m = step(live_of(p, r232=0))
        check("CTX mismatch (232 bit 0): BLOCKED_CONTEXT_MISMATCH, no write", c[0] == U.US_BLOCKED and c[10] == RE["BLOCKED_CONTEXT_MISMATCH"] and c == m)
        c, m = step(live_of(p, times=[30, 530, 1130, 1431, 1830, 2230]))
        check("a changed slot start time (250..255) is a CTX mismatch", c[0] == U.US_BLOCKED and c[10] == RE["BLOCKED_CONTEXT_MISMATCH"] and c == m)
        c, m = step(live_of(p, r244=1))
        check("244 = 1 is out of domain: BLOCKED_LIVE_OUT_OF_DOMAIN", c[0] == U.US_BLOCKED and c[10] == RE["BLOCKED_LIVE_OUT_OF_DOMAIN"] and c == m)
        c, m = step(live_of(p, source=[0x8001, 0, 0, 1, 0, 0]))
        check("a source word with a mode bit (0x8001) is out of domain: blocked, never written", c[0] == U.US_BLOCKED and c[10] == RE["BLOCKED_LIVE_OUT_OF_DOMAIN"] and c == m)
        c, m = step(live_of(p, r230=0))
        check("a live 230 of 0 is out of domain", c[0] == U.US_BLOCKED and c == m)
        c, m = step(live_of(p, r232=0, r244=0))
        check("a CTX mismatch blocks every restore write, restrictive ones included", c[0] == U.US_BLOCKED and c == m)
        # R1 PROTECT lowering
        c = U.urm_restrictive_step(p, live_of(p, r244=0, source=[1, 1, 1, 1, 1, 1], target=[100, 100, 5, 5, 5, 5]), False, False)
        check("R1 PROTECT: 244 first; sources and targets are NOT part of it (F4 does the sources)", c.kind == U.US_WRITE and c.reg == 244)
        c = U.urm_restrictive_step(p, live_of(p, source=[1, 1, 1, 1, 1, 1], target=[100, 100, 5, 5, 5, 5]), False, False)
        check("R1 PROTECT with only a Grid bit and a target above the profile: nothing (F4 and R3 own those)", c.kind == U.US_DONE)
        cpp_pr = cpp_facts(cpp, p, live_of(p, source=[1, 1, 1, 1, 1, 1], target=[100, 100, 5, 5, 5, 5]))
        check("the same case in C++: PROTECT index 0 (none), R3 first restrictive index 3 (source slot 2)", cpp_pr[9] == 0 and cpp_pr[10] == 3)

        print("[3] 4000 random (profile, live) pairs: C++ equals the model")
        rng = random.Random(20261213)
        bad = []
        for n in range(4000):
            pr = random_profile(rng)
            lv = random_live(rng, pr, ctx_ok=rng.random() < 0.9, domain_ok=rng.random() < 0.9)
            tick = rng.randrange(64)
            cn, gn = cpp_next(cpp, pr, lv, tick)
            mn, mg = model_next(pr, lv, tick)
            if cn != mn or gn != mg or cpp_facts(cpp, pr, lv) != model_facts(pr, lv):
                bad.append((n, cn, mn))
        check("4000 random pairs: step, gate input and facts identical in C++ and the model", not bad, str(bad[:2]))

        print("[4] properties of the restore classes over a simulated inverter")
        violations: list[str] = []
        ends = {"DONE": 0, "HELD": 0, "BLOCKED": 0}
        longest = 0
        for run in range(800):
            pr = random_profile(rng)
            lv = random_live(rng, pr, ctx_ok=rng.random() < 0.9, domain_ok=rng.random() < 0.9)
            tick_policy = rng.choice((0, 63, rng.randrange(64)))
            prev_index = 0
            restrictive_done = False
            steps = 0
            while True:
                head, _ = cpp_next(cpp, pr, lv, tick_policy)
                s = U.urm_next_step(pr, lv, tick_policy)
                if list(s.key()) != head:
                    violations.append(f"run {run}: C++ and model differ")
                    break
                if s.kind != U.US_WRITE:
                    ends[("DONE", "", "HELD", "BLOCKED")[s.kind] if s.kind != 1 else "DONE"] += 1
                    if s.kind == U.US_DONE and not (U.urm_e1_equal(pr, lv) and U.urm_ctx_equal(pr, lv)):
                        violations.append(f"run {run}: DONE although live != profile")
                    if s.kind == U.US_HELD and not all(((tick_policy >> i) & 1) == 0 for i in range(6) if pr.reg274_279[i] == 1 and lv.source[i] == 0):
                        violations.append(f"run {run}: HELD although a missing Grid slot is tickable")
                    break
                steps += 1
                if steps > 45:
                    violations.append(f"run {run}: more than 45 steps")
                    break
                if s.reg not in (230, 244) and not (256 <= s.reg <= 261 or 268 <= s.reg <= 273 or 274 <= s.reg <= 279):
                    violations.append(f"run {run}: wrote register {s.reg}")
                    break
                if s.reg == 244 and not (lv.r244 == 0 and s.value == 2):
                    violations.append(f"run {run}: 244 written other than 0 -> 2")
                if s.index < prev_index or (s.index == prev_index and s.index != 27):
                    violations.append(f"run {run}: step index {s.index} not above {prev_index} (only the sized 230 raise may repeat)")
                prev_index = s.index
                if s.gated:
                    if not restrictive_done and U.urm_restrictive_step(pr, lv, True, True).kind != U.US_DONE:
                        violations.append(f"run {run}: a raise while a restrictive difference remains")
                    restrictive_done = True
                if not s.gated and restrictive_done:
                    violations.append(f"run {run}: a restrictive step after a raise")
                if 256 <= s.reg <= 261:
                    ref, cur = pr.reg256_261[s.reg - 256], lv.power[s.reg - 256]
                    if s.value > ref:
                        violations.append(f"run {run}: power written above the profile")
                    if not s.gated and s.value >= cur:
                        violations.append(f"run {run}: a restrictive power write that does not lower")
                if 268 <= s.reg <= 273:
                    ref, cur = pr.reg268_273[s.reg - 268], lv.target[s.reg - 268]
                    if s.value > ref:
                        violations.append(f"run {run}: target written above the profile")
                    if not s.gated and s.value >= cur:
                        violations.append(f"run {run}: a restrictive target write that does not lower")
                if s.reg == 230:
                    if s.value > pr.reg230:
                        violations.append(f"run {run}: 230 written above the saved normal current")
                    if not s.gated and s.value >= lv.r230:
                        violations.append(f"run {run}: a restrictive 230 write that does not lower")
                if 274 <= s.reg <= 279:
                    i = s.reg - 274
                    if s.value & 1:
                        ok = s.gated and s.raise_kind == G.RK_RETICK_SOURCE and pr.reg274_279[i] == 1 and (tick_policy >> i) & 1 and (lv.source[i] & 1) == 0
                        if not ok:
                            violations.append(f"run {run}: a Grid bit set outside an allowed gated re-tick")
                    else:
                        if s.gated or (lv.source[i] & 1) == 0 or pr.reg274_279[i] == 1:
                            violations.append(f"run {run}: a source clear that is not a clear of a Grid bit the profile lacks")
                        if (s.value ^ lv.source[i]) != (lv.source[i] & 1):
                            violations.append(f"run {run}: a source clear changed bits other than bit 0")
                written = s.value
                if s.raise_kind == G.RK_RAISE_230 and s.gated and s.reg == 230:
                    top = s.value
                    written = max(lv.r230 + 5, top - 5 * rng.randrange(0, 3)) if top - lv.r230 > 5 else top  # the gate may size the raise down
                    written = min(written, top)
                lv = apply_step(lv, s, written)
            longest = max(longest, steps)
        check("800 simulated restore runs (including blocked and held ones): every class rule holds at every step", not violations, "; ".join(violations[:4]))
        check("the property runs cover DONE, HELD and BLOCKED ends", all(v > 0 for v in ends.values()), str(ends))
        # a run that converges: all slots tickable, no CTX or domain fault, gate always allows -> live equals the profile exactly
        conv_bad = []
        for run in range(400):
            pr = random_profile(rng)
            lv = random_live(rng, pr)
            for _ in range(46):
                s = U.urm_next_step(pr, lv, 63)
                if s.kind != U.US_WRITE:
                    break
                lv = apply_step(lv, s)
            else:
                conv_bad.append("no end")
            if not (U.urm_next_step(pr, lv, 63).kind == U.US_DONE and U.urm_e1_equal(pr, lv) and U.urm_ctx_equal(pr, lv)):
                conv_bad.append(run)
        check("400 convergent runs end with the live state EQUAL to the saved profile, the owner's 0 % targets included, in at most 45 steps", not conv_bad, str(conv_bad[:3]))

        print("[5] verify, PROTECT_ONLY outcome, hold table, bound, backoff, resume")
        facts_eq = cpp_facts(cpp, p, live_of(p))
        check("verify: equal state is ALREADY_AT_PROFILE (nothing written) or APPLIED_VERIFIED (wrote)", facts_eq[6] == RE["APPLIED_VERIFIED"] and facts_eq[7] == RE["ALREADY_AT_PROFILE"])
        facts_ne = cpp_facts(cpp, p, live_of(p, power=[1000] * 6))
        check("verify: a difference is not verified (0)", facts_ne[6] == 0 and facts_ne[7] == 0)
        po = {"equal": (live_of(p), RE["ALREADY_AT_PROFILE"]), "restrictive diff left (power above)": (live_of(p, power=[4000] * 6), RE["PROTECTED_PARTIAL"]),
              "only raises owed (Grid bits cleared)": (live_of(p, source=[0] * 6), RE["PROTECTED_ONLY_BLOCKED_RAISE"]),
              "E1 equal, CTX differs": (live_of(p, r243=2), RE["PROTECTED_COMPLETE"])}
        for name, (lv, want) in po.items():
            got = cpp_facts(cpp, p, lv)[8]
            check(f"PROTECT_ONLY outcome, {name}: {K.RECOVERY_RESULT[want]}", got == want == U.urm_protect_only_result(p, lv))
        table = {R["R_RAISE_NO_HEADROOM"]: "BLOCKED_HEADROOM", R["R_RAISE_CT_UNTRUSTED"]: "BLOCKED_CT", R["R_F4_LATCHED"]: "BLOCKED_PROTECT_UNCONFIRMED",
                 K.kReasonForeign: "BLOCKED_MARKER_DIVERGENCE", R["R_BASELINE_TICK_HELD"]: "BLOCKED_APPLY_FAILED", 0: "BLOCKED_APPLY_FAILED"}
        check("hold reason -> recovery result table", all(int(cpp.ask(f"HOLD {k}")) == RE[v] == U.urm_hold_result(k) for k, v in table.items()))
        check("restore bound: slot end + 1800 s, at most 21600 s", all(int(cpp.ask(f"BOUND {s}")) == U.urm_r3_bound_s(s) == min(s + 1800, 21600) for s in (0, 1, 1000, 19800, 19801, 90000)))
        check("backoff 15, 30, 60, 120, 300, 300", [int(cpp.ask(f"BACK {n}")) for n in (1, 2, 3, 4, 5, 9)] == [15, 30, 60, 120, 300, 300] == [U.urm_backoff_s(n) for n in (1, 2, 3, 4, 5, 9)])
        # the resume classifier
        frm = P.RecoveryRecordV2(magic=P.RECOVERY_V2_MAGIC, schema=2, size=128, state=P.RS["APPLY_IN_PROGRESS"], reason=P.RR["SUPERVISION_LOST"], flags=0x02, event_seq=5, profile_generation=3,
                                 profile_binding=7, from_244=2, from_230=60, from_256_261=[3000] * 6, from_268_279=[5, 5, 5, 5, 5, 5, 0, 0, 0, 0, 0, 0], latched_ceiling_w=11000)
        rh = P.encode_recovery_v2(P.seal_recovery_v2(frm)).hex()
        mid = live_of(p, r230=120, source=[1, 0, 0, 0, 0, 0], target=[5, 5, 5, 5, 5, 5])
        foreign = live_of(p, r230=185, target=[1, 5, 5, 5, 5, 5], source=[0] * 6)  # 1 % is outside [FROM 5, profile 100]
        for name, lv, want in (("between FROM and the profile (sized 230, one slot re-ticked)", mid, 1), ("a foreign target outside both", foreign, 0),
                               ("a power above both FROM and the profile", live_of(p, power=[4000] * 6), 0), ("a foreign source word", live_of(p, source=[1, 0, 0, 1, 0, 3]), 0)):
            got = int(cpp.ask(f"RESUME {phex(p)} {rh} {live_args(lv)}"))
            check(f"boot resume classifier, {name}: {'resume' if want else 'PROTECTIVE_HOLD'}", got == want == int(U.urm_resume_allowed(p, P.decode_recovery_v2(bytes.fromhex(rh)), lv)))
        # supply limit (21 Dec 2026): the resume classifier does not read the record's latched ceiling (it is not a domain input here): the same answer for a record written under the factory 63 A
        # cap (11,000 W) and one written under a raised limit up to the compile-time hard envelope (19,000 W). The record's own domain check (11001..19000 readable, 19001 a defect) is pinned in
        # test_profile_v2_parity.py and test_urm_core.py.
        for ceil_w in (0, 11000, 11001, 15000, 19000):
            rh_c = P.encode_recovery_v2(P.seal_recovery_v2(replace(frm, latched_ceiling_w=ceil_w))).hex()
            for name, lv, want in (("between FROM and the profile", mid, 1), ("a foreign target", foreign, 0)):
                got = int(cpp.ask(f"RESUME {phex(p)} {rh_c} {live_args(lv)}"))
                check(f"boot resume classifier with a record that holds a latched ceiling of {ceil_w} W, {name}: {'resume' if want else 'PROTECTIVE_HOLD'} (the ceiling is not an input)",
                      got == want == int(U.urm_resume_allowed(p, P.decode_recovery_v2(bytes.fromhex(rh_c)), lv)))
        resume_cases = [("between FROM and the profile (sized 230, one slot re-ticked)", mid, 1), ("a foreign target outside both", foreign, 0),
                        ("a power above both FROM and the profile", live_of(p, power=[4000] * 6), 0), ("a foreign source word", live_of(p, source=[1, 0, 0, 1, 0, 3]), 0),
                        ("230 above both FROM and the profile", live_of(p, r230=190), 0), ("244 outside FROM and the profile", live_of(p, r244=1), 0)]
        for name, lv, want in resume_cases[4:]:
            got = int(cpp.ask(f"RESUME {phex(p)} {rh} {live_args(lv)}"))
            check(f"boot resume classifier, {name}: PROTECTIVE_HOLD", got == want == int(U.urm_resume_allowed(p, P.decode_recovery_v2(bytes.fromhex(rh)), lv)))

        def restr_cpp(pr, lv, flags):
            return [int(x) for x in cpp.ask(f"RESTR {phex(pr)} {flags} {live_args(lv)}").split()] if cpp is not None else []

        def restr_model(pr, lv, flags):
            s = U.urm_restrictive_step(pr, lv, bool(flags & 1), bool(flags & 2))
            return [s.kind, s.reg, s.value, s.slot, s.index]

        pw = make_profile(sources=(0, 0, 0, 0, 0, 0))
        wild = live_of(pw, source=[0x8003, 0x0001, 0, 0xFFFF, 0, 0])  # undecoded bits set: the clear must preserve bits 1..15
        check("a Grid-bit clear preserves bits 1..15 (0x8003 -> 0x8002 for slot 1) in C++ and the model", restr_cpp(pw, wild, 1)[:3] == [U.US_WRITE, 274, 0x8002] == restr_model(pw, wild, 1)[:3])
        check("R1 PROTECT (flags 0) never writes a source word", restr_cpp(pw, wild, 0) == restr_model(pw, wild, 0) and restr_cpp(pw, wild, 0)[0] == U.US_DONE)
        rbad = []
        for n in range(600):
            pr = random_profile(rng)
            lv = random_live(rng, pr, ctx_ok=True, domain_ok=rng.random() < 0.5)
            if rng.random() < 0.3:
                lv.source[rng.randrange(6)] = rng.choice((0x8001, 0xFFFF, 3))
            fl = rng.randrange(4)
            if restr_cpp(pr, lv, fl) != restr_model(pr, lv, fl):
                rbad.append(n)
        check("600 random restrictive-step queries (out-of-domain words included): C++ equals the model", not rbad, str(rbad[:3]))
        cpp.close()

        print("[6] mutation")
        mutants = [
            ("244 written for 2 -> 0", "if (l.r244 == 0 && p.reg244 == 2) {", "if (l.r244 != p.reg244) {"),
            ("source clear drops the mask", "s.value = (uint16_t) (l.source[i] & kF4ClearMask);", "s.value = 0;"),
            ("a restrictive source clear for a profile Grid slot", "if ((l.source[i] & 1u) != 0 && (p.reg274_279[i] & 1u) == 0) {\n        s.kind = US_WRITE;\n        s.reg = (uint16_t) (kRegSourceFirst + i);",
             "if ((l.source[i] & 1u) != 0) {\n        s.kind = US_WRITE;\n        s.reg = (uint16_t) (kRegSourceFirst + i);"),
            ("power lowering to the wrong value", "s.value = p.reg256_261[i];\n      s.slot = (uint8_t) (i + 1);\n      s.index = (uint8_t) (8 + i);", "s.value = l.power[i];\n      s.slot = (uint8_t) (i + 1);\n      s.index = (uint8_t) (8 + i);"),
            ("target lowering skipped", "if (include_targets) {", "if (false) {"),
            ("230 lowering skipped", "if (l.r230 > p.reg230) {\n    s.kind = US_WRITE;\n    s.reg = kRegCurrent;", "if (false) {\n    s.kind = US_WRITE;\n    s.reg = kRegCurrent;"),
            ("domain check dropped", "  if (!urm_live_in_domain(l)) return urm_blocked(RE_BLOCKED_LIVE_OUT_OF_DOMAIN);\n", ""),
            ("CTX check dropped", "  if (!urm_ctx_equal(p, l)) return urm_blocked(RE_BLOCKED_CONTEXT_MISMATCH);\n", ""),
            ("floor raise not gated", "s.kind = US_WRITE;\n      s.gated = true;\n      s.raise_kind = RK_RAISE_TARGET_FLOOR;", "s.kind = US_WRITE;\n      s.gated = false;\n      s.raise_kind = RK_RAISE_TARGET_FLOOR;"),
            ("floor raise for a Grid slot", "if ((p.reg274_279[i] & 1u) == 0 && l.target[i] < p.reg268_273[i]) {", "if (l.target[i] < p.reg268_273[i]) {"),
            ("230 raise not gated", "s.gated = true;\n    s.raise_kind = RK_RAISE_230;", "s.gated = false;\n    s.raise_kind = RK_RAISE_230;"),
            ("230 raise goes past the profile", "    s.reg = kRegCurrent;\n    s.value = p.reg230;\n    s.live_a = l.r230;\n    s.index = 27;", "    s.reg = kRegCurrent;\n    s.value = kMaxCurrentA;\n    s.live_a = l.r230;\n    s.index = 27;"),
            ("power raise ungated", "s.gated = true;\n      s.raise_kind = RK_RAISE_POWER;", "s.gated = false;\n      s.raise_kind = RK_RAISE_POWER;"),
            ("Grid target raise ungated", "s.gated = true;\n      s.raise_kind = RK_RAISE_TARGET_GRID;", "s.gated = false;\n      s.raise_kind = RK_RAISE_TARGET_GRID;"),
            ("re-tick ignores the tickable mask", "if (((tickable_mask >> i) & 1u) != 0) {", "if (true) {"),
            ("re-tick ungated", "s.gated = true;\n        s.raise_kind = RK_RETICK_SOURCE;", "s.gated = false;\n        s.raise_kind = RK_RETICK_SOURCE;"),
            ("re-tick of a slot the profile does not tick", "if ((p.reg274_279[i] & 1u) != 0 && (l.source[i] & 1u) == 0) {\n      any_retick = true;", "if ((l.source[i] & 1u) == 0) {\n      any_retick = true;"),
            ("a held re-tick reads DONE", "  if (any_retick) {\n    s.kind = US_HELD;", "  if (false) {\n    s.kind = US_HELD;"),
            ("gate input without the latch exemption", "g.latch_exempt = true;", "g.latch_exempt = false;"),
            ("gate input without grid_active for a re-tick", "g.grid_active = urm_any_grid_bit(l) || s.raise_kind == RK_RETICK_SOURCE;", "g.grid_active = urm_any_grid_bit(l);"),
            ("verify ignores CTX", "if (!urm_ctx_equal(p, l) || !urm_e1_equal(p, l)) return RE_NONE;", "if (!urm_e1_equal(p, l)) return RE_NONE;"),
            ("verify mixes up written and not written", "return wrote_any ? (uint8_t) RE_APPLIED_VERIFIED : (uint8_t) RE_ALREADY_AT_PROFILE;", "return wrote_any ? (uint8_t) RE_ALREADY_AT_PROFILE : (uint8_t) RE_APPLIED_VERIFIED;"),
            ("protect-only: raising difference reads complete", "if (urm_differs_raising(p, l)) return RE_PROTECTED_PARTIAL;", ""),
            ("hold: no headroom maps to apply failed", "case R_RAISE_NO_HEADROOM: return RE_BLOCKED_HEADROOM;", "case R_RAISE_NO_HEADROOM: return RE_BLOCKED_APPLY_FAILED;"),
            ("resume interval ignores 230", "!urm_between(l.r230, r.from_230, p.reg230)", "false"),
            ("resume interval ignores sources", "if (!urm_between(l.source[i], r.from_268_279[6 + i], p.reg274_279[i])) return false;", ""),
            ("restore bound cap 21600 -> 30000", "constexpr uint32_t kR3MaxBoundS = 21600;", "constexpr uint32_t kR3MaxBoundS = 30000;"),
            ("backoff table", "holds == 3 ? 60u", "holds == 3 ? 30u"),
            ("differs_raising ignores 244", "if (l.r244 == 0 && p.reg244 != 0) return true;", ""),
            ("diff mask misses powers", "if (p.reg256_261[i] != l.power[i]) m |= held_bit_power(i);", ""),
            ("source clear index", "s.index = (uint8_t) (2 + i);", "s.index = (uint8_t) (3 + i);"),
        ]
        survivors = []
        pool = []
        prng = random.Random(77)
        for _ in range(600):
            pr = random_profile(prng)
            pool.append((pr, random_live(prng, pr, ctx_ok=prng.random() < 0.9, domain_ok=prng.random() < 0.9), prng.randrange(64)))
        for i, (desc, old, new) in enumerate(mutants):
            inc = H.private_copy(tmp, f"mut{i}")
            target_header = "ecco_urm_plan.h"
            if "kR3MaxBoundS" in old:
                target_header = "ecco_r1_contract.h"
            if not H.mutate(inc, target_header, old, new):
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            mexe = tmp / f"mut{i}.exe"
            r = H.build(cxx, HERE / "urm_plan_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue
            mc = H.Interactive(mexe)
            killed = False
            try:
                for pr, lv, tick in pool:
                    if cpp_next(mc, pr, lv, tick) != model_next(pr, lv, tick) or cpp_facts(mc, pr, lv) != model_facts(pr, lv):
                        killed = True
                        break
                if not killed:
                    for k in table:
                        if int(mc.ask(f"HOLD {k}")) != U.urm_hold_result(k):
                            killed = True
                    for s in (0, 1000, 19801, 90000):
                        if int(mc.ask(f"BOUND {s}")) != U.urm_r3_bound_s(s):
                            killed = True
                    for n in range(1, 8):
                        if int(mc.ask(f"BACK {n}")) != U.urm_backoff_s(n):
                            killed = True
                    for _name, lv, want in resume_cases:
                        if int(mc.ask(f"RESUME {phex(p)} {rh} {live_args(lv)}")) != want:
                            killed = True
                    for lv, tk in ((aft, 1), (aft, 8), (low, 63), (l2, 63), (l3, 63), (l4, 63)):
                        if cpp_next(mc, p, lv, tk) != model_next(p, lv, tk):
                            killed = True
                    for fl in range(4):
                        if [int(x) for x in mc.ask(f"RESTR {phex(pw)} {fl} {live_args(wild)}").split()] != restr_model(pw, wild, fl):
                            killed = True
            except Exception:  # noqa: BLE001
                killed = True
            mc.close()
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(mutants)} single-line mutants is killed by the compiler or the C++ versus model comparison", not survivors, "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("the URM restore planner: the C++ header, the model and the contract's restore classes agree")


if __name__ == "__main__":
    main()
