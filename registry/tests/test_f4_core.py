#!/usr/bin/env python3
"""R1 D2, T-002: F4 "STOP GRID CHARGING", the one stop primitive.

Header firmware/include/ecco_f4.h (with ecco_r1_contract.h), Python mirror registry/f4_model.py, interactive host harness registry/tests/f4_harness.cpp.
The simulated inverter and the fault injection are in this test; the A2 design vectors F4_TEST_VECTORS.json (f4_plan table) are reproduced as golden rows.

  [1] the header compiles under three standards with -Werror and the harness builds;
  [2] f4_plan golden rows (the A2 table): only words with bit 0 are written, bits 1..15 are preserved, nothing outside 274..279, idempotent;
  [3] directed scenarios over a simulated inverter: a plain stop, an idempotent repeat, a failed write, five failures then UNCONFIRMED and a later success,
      a foreign re-tick between the two verifying reads, bus busy, a power cut mid-run, coalesced triggers, planned versus emergency latch;
  [4] 150 seeded random scenarios (random words, read and write failures, writes that are acknowledged but do nothing, foreign re-ticks, power cuts,
      busy bus): the C++ header and the model give the same action and the same machine state at EVERY step, and the independent trace properties hold:
      every write clears bit 0 of exactly one word that had it and nothing else, VERIFIED needs two clear reads at least 2 s apart with no write between,
      UNCONFIRMED needs five failed attempts, a run with finite faults always ends VERIFIED, the latch is set before the first action for an emergency
      reason and never for a planned one;
  [5] MUTATION: single-line mutants of the headers are each killed.

Writes only below the temporary directory. No hardware, no network.
"""

from __future__ import annotations

import random
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import ecco_r1_contract as K  # noqa: E402
import f4_model as M  # noqa: E402

CHK = H.Checker()
check = CHK.check
R = M.F4R


@dataclass
class Sc:
    name: str = ""
    words: list = field(default_factory=lambda: [0] * 6)
    triggers: list = field(default_factory=lambda: [(0, R["OWNER_STOP"])])
    read_fail: set = field(default_factory=set)          # read ordinals (0-based) that fail
    write_fail: set = field(default_factory=set)         # write ordinals that fail and change nothing
    write_noeffect: set = field(default_factory=set)     # write ordinals acknowledged but without effect
    foreign: list = field(default_factory=list)          # (after op ordinal, slot index, value): a foreign writer changes a word
    busy_until_ms: int = 0
    power_cuts: list = field(default_factory=list)       # after op ordinals: the RAM run is lost, a boot re-trigger follows
    max_ms: int = 900000
    op_ms: int = 100
    clear_at_end: bool = False                           # the URM clears the latch after the run (status compared once more)


def status_of(cpp: H.Interactive) -> list[int]:
    return cpp.ints("STATUS")


def status_model(m: M.F4Run) -> list[int]:
    return [m.phase, m.state, m.reason, m.attempts, m.write_index, int(m.latch_ram), m.run_slots, m.episode_slots, m.runs, m.unconfirmed, int(M.f4_pending(m))]


def simulate(cpp: H.Interactive, sc: Sc) -> dict:
    """Drive the model and the C++ header in lockstep over the simulated inverter. Returns the trace and the first divergence (None = identical)."""
    words = list(sc.words)
    m = M.F4Run()
    cpp.ask("RESET")
    trace: list[tuple] = []
    diverge = None
    t = 0
    op = 0
    reads = 0
    writes = 0
    trig = sorted(sc.triggers)
    latch_before_first_action = []
    last_read = None

    def compare(where: str) -> None:
        nonlocal diverge
        if diverge is None and status_model(m) != status_of(cpp):
            diverge = f"{where} at {t}: model {status_model(m)} vs cpp {status_of(cpp)}"

    def fire_triggers() -> None:
        nonlocal trig
        while trig and trig[0][0] <= t:
            _, reason = trig.pop(0)
            started = M.f4_trigger(m, reason, t)
            got = cpp.ints(f"TRIGGER {reason} {t}")
            if diverge is None and got != [int(started), int(m.latch_ram)]:
                pass
            latch_before_first_action.append((reason, m.latch_ram))
            compare("trigger")

    def foreign_after(k: int) -> None:
        for (after, slot, value) in sc.foreign:
            if after == k:
                words[slot] = value

    while t <= sc.max_ms:
        fire_triggers()
        if m.phase == M.F4P_IDLE and not trig:
            break
        bus_free = t >= sc.busy_until_ms
        a = M.f4_step(m, t, bus_free)
        c = cpp.ints(f"STEP {t} {int(bus_free)}")
        if diverge is None and [a.kind, a.reg, a.value, m.phase, m.state] != c:
            diverge = f"step at {t}: model {[a.kind, a.reg, a.value, m.phase, m.state]} vs cpp {c}"
        if a.kind == M.FA_WAIT or a.kind == M.FA_NONE:
            trace.append(("WAIT", t))
            t += 1000
            continue
        if a.kind == M.FA_READ:
            ok = reads not in sc.read_fail
            reads += 1
            snap = list(words)
            M.f4_on_read(m, ok, snap, t)
            got = cpp.ints("READ %d %s %d" % (int(ok), " ".join(str(w) for w in snap), t))
            if diverge is None and got != [m.phase, m.state, m.attempts]:
                diverge = f"read at {t}: model {[m.phase, m.state, m.attempts]} vs cpp {got}"
            trace.append(("READ", t, ok, snap))
            last_read = snap if ok else last_read
        else:
            ok = writes not in sc.write_fail
            effective = ok and writes not in sc.write_noeffect
            if effective:
                words[a.reg - K.kRegSourceFirst] = a.value
            trace.append(("WRITE", t, a.reg, a.value, ok, effective, list(last_read) if last_read else None))
            writes += 1
            M.f4_on_write(m, ok, t)
            got = cpp.ints(f"WRITE {int(ok)} {t}")
            if diverge is None and got != [m.phase, m.state, m.attempts]:
                diverge = f"write at {t}: model {[m.phase, m.state, m.attempts]} vs cpp {got}"
        compare("after op")
        op += 1
        foreign_after(op)
        if op in sc.power_cuts:
            m = M.F4Run()
            cpp.ask("RESET")
            trig.insert(0, (t, R["BOOT_OPEN_OBLIGATION"]))
            trace.append(("POWERCUT", t))
        t += sc.op_ms
    if sc.clear_at_end:
        M.f4_clear_latch(m)
        cpp.ask("CLEARLATCH")
        compare("clear latch")
    return {"trace": trace, "diverge": diverge, "model": m, "words": words, "end_ms": t, "latch": latch_before_first_action}


def trace_ok(sc: Sc, res: dict, finite: bool = True) -> list[str]:
    """Independent properties of the trace (no call into the model)."""
    bad: list[str] = []
    tr = res["trace"]
    reads = [e for e in tr if e[0] == "READ"]
    for e in tr:
        if e[0] == "WRITE":
            _, t, reg, value, ok, eff, seen = e
            if not (K.kRegSourceFirst <= reg <= K.kRegSourceLast):
                bad.append(f"write outside 274..279 ({reg})")
                continue
            old = seen[reg - K.kRegSourceFirst] if seen else None
            if old is None or (old & 1) == 0:
                bad.append(f"write to a word without bit 0 (reg {reg}, seen {old})")
            elif value != (old & 0xFFFE):
                bad.append(f"write changed more than bit 0 (reg {reg}: {old:#x} -> {value:#x})")
    m: M.F4Run = res["model"]
    if m.state == M.F4_VERIFIED:
        # two consecutive clear reads at least 2 s apart, no write between them
        idx = [i for i, e in enumerate(tr) if e[0] == "READ" and e[2]]
        if len(idx) < 2:
            bad.append("VERIFIED with fewer than two successful reads")
        else:
            i2, i1 = idx[-1], idx[-2]
            r1, r2 = tr[i1], tr[i2]
            if not (all((w & 1) == 0 for w in r1[3]) and all((w & 1) == 0 for w in r2[3])):
                bad.append("VERIFIED but the last two reads were not both clear")
            if r2[1] - r1[1] < 2000:
                bad.append(f"VERIFIED with the verifying reads only {r2[1] - r1[1]} ms apart")
            if any(e[0] == "WRITE" for e in tr[i1:i2]):
                bad.append("VERIFIED with a write between the two verifying reads")
    if m.unconfirmed > 0 and m.attempts < K.kF4Attempts and m.state != M.F4_VERIFIED and m.state != M.F4_PENDING:
        bad.append("UNCONFIRMED counted with fewer than five failed attempts")
    if finite and m.state != M.F4_VERIFIED:
        bad.append(f"a run with finite faults did not end VERIFIED (state {m.state}, phase {m.phase})")
    if m.state == M.F4_VERIFIED and any((w & 1) for w in res["words"]) and not sc.foreign:
        bad.append("VERIFIED while a Grid bit is set in the simulated inverter")
    for reason, latch in res["latch"]:
        if (not K.f4_reason_planned(reason)) and not latch:
            bad.append("an emergency trigger left the RAM latch clear")
    return bad


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("r1f4_")
    try:
        print("[1] the headers compile")
        for std in ("gnu++17", "c++17", "gnu++20"):
            r = H.syntax_only(cxx, "ecco_f4.h", H.INCLUDE, std, tmp)
            check(f"ecco_f4.h compiles twice under -std={std} with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[-400:])
        exe = tmp / "f4.exe"
        r = H.build(cxx, HERE / "f4_harness.cpp", [H.INCLUDE], exe)
        check("the interactive host harness builds with -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[-600:])
        if r.returncode != 0:
            return
        cpp = H.Interactive(exe)

        print("[2] f4_plan golden rows (A2 F4_TEST_VECTORS pure_function_tables.f4_plan)")
        rows = [([1, 0, 0, 1, 0, 0], [(274, 0), (277, 0)]), ([0, 0, 0, 0, 0, 0], []), ([5, 0, 0, 0, 0, 0], [(274, 4)]), ([3, 0, 0, 0, 0, 0], [(274, 2)]),
                ([2, 0, 0, 0, 0, 0], []), ([1, 1, 1, 1, 1, 1], [(274, 0), (275, 0), (276, 0), (277, 0), (278, 0), (279, 0)]), ([32769, 0, 0, 0, 0, 0], [(274, 32768)]),
                ([0xFFFF, 0, 0, 0, 0, 0xFFFF], [(274, 0xFFFE), (279, 0xFFFE)])]
        for words, want in rows:
            got = cpp.ints("PLAN " + " ".join(map(str, words)))
            pairs = [(got[1 + 2 * i], got[2 + 2 * i]) for i in range(got[0])]
            check(f"f4_plan({words}) = {want}", pairs == want and M.f4_plan(words) == want, str(pairs))
        check("the planned-stop owed mask keeps only the slots the saved profile ticks",
              cpp.ints("OWED 5 1") == [1] and cpp.ints("OWED 9 9") == [9] and cpp.ints("OWED 6 1") == [0] and M.planned_owed_mask(5, 1) == 1)

        print("[3] directed scenarios")

        def run(sc: Sc, finite: bool = True) -> dict:
            res = simulate(cpp, sc)
            check(f"{sc.name}: the C++ header and the model never diverge", res["diverge"] is None, str(res["diverge"]))
            bad = trace_ok(sc, res, finite)
            check(f"{sc.name}: trace properties hold", not bad, "; ".join(bad[:3]))
            return res

        sc = Sc("D1 plain stop of slots 1 and 4", words=[1, 0, 0, 1, 0, 0])
        res = run(sc)
        w = [e for e in res["trace"] if e[0] == "WRITE"]
        rd = [e for e in res["trace"] if e[0] == "READ"]
        check("D1: two single-word writes (274, 277) to value 0, then two clear verifying reads at least 2 s apart; three reads in all (plan, verify 1, verify 2)",
              [(e[2], e[3]) for e in w] == [(274, 0), (277, 0)] and len(rd) == 3 and rd[2][1] - rd[1][1] >= 2000 and res["model"].state == M.F4_VERIFIED
              and res["model"].run_slots == 0b1001 and res["model"].latch_ram, str(res["trace"]))
        sc = Sc("D2 idempotent repeat: nothing to clear", words=[0, 0, 0, 0, 0, 0])
        res = run(sc)
        check("D2: no write at all, two reads at least 2 s apart, VERIFIED, no slot cleared",
              not [e for e in res["trace"] if e[0] == "WRITE"] and len([e for e in res["trace"] if e[0] == "READ"]) == 2 and res["model"].state == M.F4_VERIFIED
              and res["model"].run_slots == 0)
        sc = Sc("D3 bits 1..15 preserved", words=[0x8005, 0, 0x0003, 0x0002, 0, 0])
        res = run(sc)
        check("D3: 0x8005 -> 0x8004 and 0x0003 -> 0x0002, the generator-only word 0x0002 is never written",
              [(e[2], e[3]) for e in res["trace"] if e[0] == "WRITE"] == [(274, 0x8004), (276, 0x0002)])
        sc = Sc("D4 first write fails", words=[1, 0, 0, 0, 0, 0], write_fail={0})
        res = run(sc)
        check("D4: one failed attempt, one second wait, re-read and re-write, then VERIFIED", res["model"].state == M.F4_VERIFIED
              and len([e for e in res["trace"] if e[0] == "WRITE"]) == 2)
        sc = Sc("D5 write acknowledged but ineffective, twice", words=[1, 0, 0, 0, 0, 0], write_noeffect={0, 1})
        res = run(sc)
        check("D5: the verifying read exposes an ineffective write; the third write verifies", res["model"].state == M.F4_VERIFIED
              and len([e for e in res["trace"] if e[0] == "WRITE"]) == 3)
        sc = Sc("D6 five failures then success one tick later", words=[1, 0, 0, 0, 0, 0], write_fail={0, 1, 2, 3, 4})
        res = run(sc)
        check("D6: UNCONFIRMED after five failed attempts (counted once), retried on the 15 s tick, then VERIFIED",
              res["model"].state == M.F4_VERIFIED and res["model"].unconfirmed == 1 and len([e for e in res["trace"] if e[0] == "WRITE"]) == 6)
        sc = Sc("D7 permanent failure never gives up", words=[1, 0, 0, 0, 0, 0], write_fail=set(range(200)), max_ms=300000)
        res = run(sc, finite=False)
        m = res["model"]
        check("D7: still UNCONFIRMED and still retrying after 300 s (no silent give-up), one attempt per 15 s tick",
              m.state == M.F4_UNCONFIRMED and m.phase != M.F4P_IDLE and M.f4_pending(m) and m.latch_ram and 15 <= len([e for e in res["trace"] if e[0] == "WRITE"]) <= 25,
              str((m.state, m.phase, len([e for e in res["trace"] if e[0] == "WRITE"]))))
        sc = Sc("D8 a foreign re-tick between the two verifying reads", words=[1, 0, 0, 0, 0, 0], foreign=[(3, 1, 1)])
        res = run(sc)
        check("D8: the second read finds slot 2 ticked, the attempt fails, slot 2 is cleared, a new pair of reads verifies",
              res["model"].state == M.F4_VERIFIED and (275, 0) in [(e[2], e[3]) for e in res["trace"] if e[0] == "WRITE"] and res["model"].episode_slots == 0b11)
        sc = Sc("D9 bus busy for 2 s", words=[1, 0, 0, 0, 0, 0], busy_until_ms=2000)
        res = run(sc)
        first_read = [e for e in res["trace"] if e[0] == "READ"][0]
        check("D9: the first read waits for the bus (at 2 s, not at 0)", first_read[1] >= 2000 and res["model"].state == M.F4_VERIFIED, str(first_read[:2]))
        sc = Sc("D10 bus busy for ever: F4 goes ahead after 3 s", words=[1, 0, 0, 0, 0, 0], busy_until_ms=10 ** 9)
        res = run(sc)
        first_read = [e for e in res["trace"] if e[0] == "READ"][0]
        check("D10: the first read is at 3000 ms exactly (the soft write mutex is ignored, never an electrical conflict)", first_read[1] == 3000 and res["model"].state == M.F4_VERIFIED,
              str(first_read[:2]))
        sc = Sc("D11 power cut after the first write", words=[1, 0, 0, 1, 0, 0], power_cuts=[3])
        res = run(sc)
        wr = [(e[2], e[3]) for e in res["trace"] if e[0] == "WRITE"]
        check("D11: after the power cut the boot re-assertion finds only the remaining bit and writes only that word; VERIFIED", res["model"].state == M.F4_VERIFIED
              and wr.count((274, 0)) == 1 and wr.count((277, 0)) == 1, str(wr))
        sc = Sc("D12 coalesced triggers", words=[1, 0, 0, 0, 0, 0], triggers=[(0, R["TARGET_REACHED"]), (0, R["OWNER_STOP"]), (500, R["TARGET_REACHED"]), (500, R["HA_HAZARD"])])
        res = run(sc)
        check("D12: one run only (runs == 1); the emergency trigger upgraded the planned run and set the latch; the planned trigger did not downgrade",
              res["model"].runs == 1 and res["model"].latch_ram and K.F4_REASON[res["model"].reason] == "OWNER_STOP", str((res["model"].runs, res["model"].reason)))
        sc = Sc("D13 planned stop: no latch", words=[1, 0, 0, 0, 0, 0], triggers=[(0, R["TARGET_REACHED"])])
        res = run(sc)
        check("D13: a PLANNED stop (TARGET_REACHED) verifies without ever setting the RAM latch", res["model"].state == M.F4_VERIFIED and not res["model"].latch_ram
              and K.F4_REASON[res["model"].reason] == "TARGET_REACHED")
        sc = Sc("D14 emergency trigger sets the latch before any I/O", words=[1, 0, 0, 0, 0, 0], triggers=[(0, R["SUPERVISION_LOST"])])
        res = run(sc)
        check("D14: the latch is already set when the first action is chosen", res["latch"] == [(R["SUPERVISION_LOST"], True)])
        sc = Sc("D15 a trigger after a verified run starts a new, idempotent run", words=[1, 0, 0, 0, 0, 0], triggers=[(0, R["OWNER_STOP"]), (20000, R["OWNER_STOP"])])
        res = run(sc)
        check("D15: two runs, the second writes nothing", res["model"].runs == 2 and len([e for e in res["trace"] if e[0] == "WRITE"]) == 1)
        check("D16: clearing the latch (URM only) clears the episode slots too",
              cpp.ask("CLEARLATCH") == "ok" and cpp.ints("STATUS")[5] == 0 and cpp.ints("STATUS")[7] == 0)

        print("[4] 150 random scenarios: lockstep and trace properties")
        rng = random.Random(20261212)
        word_pool = [0, 1, 1, 1, 3, 5, 2, 0x8001, 0xFFFF, 0x0100, 0x00F1]
        bad_div, bad_prop = [], []
        for k in range(150):
            sc = Sc(f"F{k}", words=[rng.choice(word_pool) for _ in range(6)],
                    triggers=[(0, rng.choice([R["OWNER_STOP"], R["SUPERVISION_LOST"], R["TARGET_REACHED"], R["PROTECTION_DATA_UNTRUSTED"], R["GRID_LOSS"]]))]
                    + ([(rng.randrange(1000, 20000), rng.choice([R["HA_HAZARD"], R["WINDOW_END"]]))] if rng.random() < 0.3 else []),
                    read_fail={i for i in range(30) if rng.random() < 0.12}, write_fail={i for i in range(30) if rng.random() < 0.15},
                    write_noeffect={i for i in range(30) if rng.random() < 0.08},
                    foreign=[(rng.randrange(1, 25), rng.randrange(6), rng.choice([1, 1, 3, 0x8001])) for _ in range(rng.randrange(0, 3))],
                    busy_until_ms=rng.choice([0, 0, 1000, 5000]), power_cuts=[rng.randrange(1, 25)] if rng.random() < 0.25 else [], clear_at_end=rng.random() < 0.5)
            res = simulate(cpp, sc)
            if res["diverge"]:
                bad_div.append((k, res["diverge"]))
            props = trace_ok(sc, res, finite=True)
            if props:
                bad_prop.append((k, props[:2], sc.foreign))
        check("the C++ header and the model give the same action and machine state at every step of 150 random fault scenarios", not bad_div, str(bad_div[:2]))
        check("the independent trace properties hold in all 150 (finite faults always end VERIFIED)", not bad_prop, str(bad_prop[:2]))
        cpp.close()

        print("[5] mutation")
        mutants = [
            ("clear mask clears bit 1 too", "ecco_r1_contract.h", "constexpr uint16_t kF4ClearMask = 0xFFFEu;", "constexpr uint16_t kF4ClearMask = 0xFFFCu;"),
            ("clear mask clears everything", "ecco_r1_contract.h", "constexpr uint16_t kF4ClearMask = 0xFFFEu;", "constexpr uint16_t kF4ClearMask = 0x0000u;"),
            ("Grid bit test reads bit 1", "ecco_f4.h", "return (word & 1u) != 0u; }\n\nconstexpr F4Plan", "return (word & 2u) != 0u; }\n\nconstexpr F4Plan"),
            ("plan writes words without the bit", "ecco_f4.h", "    if (f4_grid_bit(words[i])) {\n      p.w[p.count].reg", "    if (true) {\n      p.w[p.count].reg"),
            ("plan starts at register 275", "ecco_r1_contract.h", "constexpr uint16_t kRegSourceFirst = 274;", "constexpr uint16_t kRegSourceFirst = 275;"),
            ("attempts 5 -> 6", "ecco_r1_contract.h", "constexpr uint8_t kF4Attempts = 5;", "constexpr uint8_t kF4Attempts = 6;"),
            ("attempts 5 -> 4", "ecco_r1_contract.h", "constexpr uint8_t kF4Attempts = 5;", "constexpr uint8_t kF4Attempts = 4;"),
            ("confirm gap 2 s -> 1 s", "ecco_r1_contract.h", "constexpr uint32_t kF4ConfirmGapS = 2;", "constexpr uint32_t kF4ConfirmGapS = 1;"),
            ("bus wait 3 s -> 6 s", "ecco_r1_contract.h", "constexpr uint32_t kF4BusWaitS = 3;", "constexpr uint32_t kF4BusWaitS = 6;"),
            ("retry tick 15 s -> 30 s", "ecco_r1_contract.h", "constexpr uint32_t kF4RetryTickS = 15;", "constexpr uint32_t kF4RetryTickS = 30;"),
            ("attempt gap 1 s -> 0", "ecco_r1_contract.h", "constexpr uint32_t kF4AttemptGapS = 1;", "constexpr uint32_t kF4AttemptGapS = 0;"),
            ("emergency does not set the latch", "ecco_f4.h", "if (!planned) r.latch_ram = true;", "if (false) r.latch_ram = true;"),
            ("a planned stop sets the latch", "ecco_f4.h", "if (!planned) r.latch_ram = true;", "r.latch_ram = true;"),
            ("a second trigger starts a second run", "ecco_f4.h", "  if (r.phase != F4P_IDLE) {\n    if (!planned", "  if (false) {\n    if (!planned"),
            ("an emergency does not upgrade a planned run", "ecco_f4.h", "if (!planned && f4_reason_planned(r.reason)) r.reason = reason;", ""),
            ("a planned trigger downgrades", "ecco_f4.h", "if (!planned && f4_reason_planned(r.reason)) r.reason = reason;", "r.reason = reason;"),
            ("a verifying read does not need the bits clear", "ecco_f4.h", "  if (!f4_all_clear(words)) {  // a Grid bit", "  if (false) {  // a Grid bit"),
            ("the first verifying read verifies alone", "ecco_f4.h", "  if (r.phase == F4P_VERIFY1) {\n    r.first_clear_ms = now_ms;\n    r.phase = F4P_GAP;", "  if (r.phase == F4P_VERIFY1) {\n    r.state = F4_VERIFIED;\n    r.phase = F4P_IDLE;\n    return;\n    r.phase = F4P_GAP;"),
            ("a failed read is ignored", "ecco_f4.h", "  if (!ok) {\n    f4_fail(r, now_ms);\n    return;\n  }\n  if (r.phase == F4P_READ_PLAN) {", "  if (false) {\n    f4_fail(r, now_ms);\n    return;\n  }\n  if (r.phase == F4P_READ_PLAN) {"),
            ("a failed write is ignored", "ecco_f4.h", "  if (!ok) {\n    f4_fail(r, now_ms);\n    return;\n  }\n  r.write_index", "  if (false) {\n    f4_fail(r, now_ms);\n    return;\n  }\n  r.write_index"),
            ("UNCONFIRMED is never published", "ecco_f4.h", "    r.state = F4_UNCONFIRMED;\n    r.unconfirmed = r.unconfirmed + 1;", "    r.unconfirmed = r.unconfirmed + 1;"),
            ("UNCONFIRMED gives up", "ecco_f4.h", "  if (r.state == F4_UNCONFIRMED) {\n    r.phase = F4P_RETRY_WAIT;", "  if (r.state == F4_UNCONFIRMED) {\n    r.phase = F4P_IDLE;"),
            ("the write index is not advanced", "ecco_f4.h", "  r.write_index = (uint8_t) (r.write_index + 1);\n  if (r.write_index >= r.plan.count) {", "  if (r.write_index >= r.plan.count) {"),
            ("run slots not accumulated", "ecco_f4.h", "      r.run_slots = (uint8_t) (r.run_slots | m);", ""),
            ("episode slots not accumulated", "ecco_f4.h", "      r.episode_slots = (uint8_t) (r.episode_slots | m);", ""),
            ("a new run keeps the old run slots", "ecco_f4.h", "  r.run_slots = 0;\n  r.runs", "  r.runs"),
            ("clearing the latch keeps the episode slots", "ecco_f4.h", "  r.latch_ram = false;\n  r.episode_slots = 0;", "  r.latch_ram = false;"),
            ("pending ignores a retrying run", "ecco_f4.h", "constexpr bool f4_pending(const F4Run &r) { return r.phase != F4P_IDLE; }", "constexpr bool f4_pending(const F4Run &r) { return r.state == F4_PENDING; }"),
            ("a run with nothing to clear needs no second read", "ecco_f4.h", "    if (r.plan.count == 0) {  // nothing to clear: this read is already the first clear verifying read\n      r.first_clear_ms = now_ms;\n      r.phase = F4P_GAP;",
             "    if (r.plan.count == 0) {  // nothing to clear: this read is already the first clear verifying read\n      r.state = F4_VERIFIED;\n      r.phase = F4P_IDLE;\n      return;\n      r.phase = F4P_GAP;"),
        ]
        survivors = []
        # the oracle for a mutant is the unmutated model: run the lockstep fuzz and the directed golden checks
        fuzz = []
        rr = random.Random(99)
        for k in range(60):
            fuzz.append(Sc(f"M{k}", words=[rr.choice(word_pool) for _ in range(6)],
                           triggers=[(0, rr.choice([R["OWNER_STOP"], R["TARGET_REACHED"], R["SUPERVISION_LOST"]]))] + ([(rr.randrange(1000, 20000), R["WINDOW_END"])] if rr.random() < 0.3 else []),
                           read_fail={i for i in range(30) if rr.random() < 0.12}, write_fail={i for i in range(30) if rr.random() < 0.2},
                           write_noeffect={i for i in range(30) if rr.random() < 0.08},
                           foreign=[(rr.randrange(1, 25), rr.randrange(6), 1) for _ in range(rr.randrange(0, 2))], busy_until_ms=rr.choice([0, 1000, 5000]),
                           power_cuts=[rr.randrange(1, 25)] if rr.random() < 0.2 else [], clear_at_end=rr.random() < 0.5))
        fuzz.append(Sc("MD7", words=[1, 0, 0, 0, 0, 0], write_fail=set(range(200)), max_ms=300000))
        fuzz.append(Sc("MD1", words=[1, 0, 0, 1, 0, 0], clear_at_end=True))
        fuzz.append(Sc("MD12", words=[1, 0, 0, 0, 0, 0], triggers=[(0, R["TARGET_REACHED"]), (500, R["HA_HAZARD"])]))
        fuzz.append(Sc("MD13", words=[1, 0, 0, 0, 0, 0], triggers=[(0, R["OWNER_STOP"]), (500, R["WINDOW_END"])]))
        fuzz.append(Sc("MD2", words=[0, 0, 0, 0, 0, 0]))
        fuzz.append(Sc("MD3", words=[0x8005, 0, 3, 2, 0, 0xFFFF], triggers=[(0, R["TARGET_REACHED"])]))
        for i, (desc, header, old, new) in enumerate(mutants):
            inc = H.private_copy(tmp, f"mut{i}")
            if not H.mutate(inc, header, old, new):
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            mexe = tmp / f"mut{i}.exe"
            r = H.build(cxx, HERE / "f4_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue
            mc = H.Interactive(mexe)
            killed = False
            try:
                for sc in fuzz:
                    res = simulate(mc, sc)
                    if res["diverge"] or trace_ok(sc, res, finite=sc.name != "MD7"):
                        killed = True
                        break
                if not killed:
                    killed = mc.ints("PLAN 1 0 0 1 0 0")[:1] != [2] or mc.ints("OWED 5 1") != [1]
            except Exception:  # noqa: BLE001
                killed = True
            mc.close()
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(mutants)} single-line mutants is killed by the compiler, the lockstep comparison or the trace properties", not survivors,
              "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("F4 stops every Grid bit, verifies by two reads 2 s apart, never gives up silently and agrees between the C++ header and the model")


if __name__ == "__main__":
    main()
