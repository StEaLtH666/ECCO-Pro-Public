#!/usr/bin/env python3
"""R1 D2, T-001: the safe-release gate T_cur, the protection-data trust rule SC-1, the post-raise watch and the dead-man edge.

Header firmware/include/ecco_safe_release.h (with ecco_r1_contract.h), Python mirror registry/safe_release_model.py, golden vectors
registry/tests/fixtures/ecco_gate_vectors.json (expectations computed BY HAND, not by the model), host harness registry/tests/safe_release_harness.cpp.

  [1] the headers compile alone and twice (-std=gnu++17 / c++17 / gnu++20, -Wall -Wextra -Wpedantic -Werror) and the harness builds;
  [2] the golden vectors: gate rows, i_safe, charger model, delta AC, CT trust sequences, protection response, post-raise watch, dead-man, supervision:
      the C++ header AND the model reproduce every hand-computed expectation;
  [3] C++ equals the model on 3000 seeded random gate inputs and 300 random CT sequences (the two implementations never disagree);
  [4] properties of the C++ answers, checked with an INDEPENDENT exact-fraction power model: an allowed or sized raise never exceeds the ceiling fact (0 = the 11000 W
      default, a value is kept up to the 19000 W hard ENVELOPE) with the 500 W margin, the sized current is the largest multiple of 5 A that fits (maximality), a HOLD
      means nothing fits, the latch / a running F4 / a foreign ownership / a stale CT / a busy bus never allow a raise, lowering is always allowed. Supply limit change
      (21 Dec 2026): the gate takes the ceiling FACT that the firmware glue has already bounded by the LIVE cap of the supply limit (ceiling_fact_w); the rows carry that
      cap, so the old 11000 pin is kept at the factory cap (a latch above 11000 W is the 11000 W ceiling there), the default stays 11000 W at a raised cap, a lower cap
      lowers the ceiling, and a raw fact above the envelope is clamped at 19000 W (the pure function's last resort, never the limit in force);
  [5] MUTATION: single-line mutants of the header are each killed by the vectors, the properties or the compiler.

Writes only below the temporary directory. No hardware, no network.
"""

from __future__ import annotations

import json
import random
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import ecco_r1_contract as K  # noqa: E402
import safe_release_model as M  # noqa: E402

VECTORS = json.loads((HERE / "fixtures" / "ecco_gate_vectors.json").read_text(encoding="utf-8"))
CHK = H.Checker()
check = CHK.check

GATE_FIELDS = ["kind", "live_a", "target_a", "power_old_w", "power_new_w", "grid_active", "latch_set", "latch_exempt", "f4_pending", "ct_fresh", "bus_quiet",
               "ownership_ok", "import_latest_w", "import_mean30_w", "ceiling_latched_w"]


def gate_line(i: dict) -> str:
    return "GATE " + " ".join(str(int(i[f]) if isinstance(i[f], bool) else i[f]) for f in GATE_FIELDS)


GATEB_FIELDS = GATE_FIELDS + ["discharge_rule", "batt_ok", "batt_discharge_w", "idle_slot"]


def gateb_line(i: dict) -> str:
    # FW6-01: idle_slot is the last field (the rows of FW5 do not state it: false)
    return "GATEB " + " ".join(str(int(i.get(f, False)) if isinstance(i.get(f, False), bool) else i[f]) for f in GATEB_FIELDS)


def model_gateb(i: dict) -> list[int]:
    """FW5-09 (F7): the gate with the battery composition (the one function the runtime and the recovery manager both call), through the model."""
    g = M.gate_with_battery(gate_in(i), bool(i["batt_ok"]), int(i["batt_discharge_w"]))
    o = M.gate_decide(g)
    return [o.decision, o.reason, o.allowed_a, o.estimate_w, o.headroom_w, int(o.headroom_valid), o.safe_a]


def gate_in(i: dict) -> M.GateIn:
    g = M.GateIn(**{f: (bool(i[f]) if isinstance(getattr(M.GateIn(), f), bool) else i[f]) for f in GATE_FIELDS})
    if "discharge_rule" in i:
        g.discharge_rule = i["discharge_rule"]
    g.idle_slot = bool(i.get("idle_slot", False))  # FW6-01
    return g


def model_gate(i: dict) -> list[int]:
    o = M.gate_decide(gate_in(i))
    return [o.decision, o.reason, o.allowed_a, o.estimate_w, o.headroom_w, int(o.headroom_valid), o.safe_a]


def ints(line: str) -> list[int]:
    return [int(x) for x in line.split()]


# --- independent power model (exact fractions): ceil(53.5 a) capped at the plateau ---------------------------------------------------------------------
def ac_exact(a: int) -> int:
    v = Fraction(107, 2) * a
    c = -((-v.numerator) // v.denominator)
    return min(int(c), 8985)


def fits(est: int, cap: int, live: int, i: int, grid: bool) -> bool:
    d = max(0, ac_exact(i) - ac_exact(live)) if grid else 0
    return est + d + 500 <= cap


def cap_of(latched: int) -> int:
    """The ceiling the gate uses for a ceiling FACT: 0 (or less) = the 11000 W default, otherwise the value up to the 19000 W compile-time envelope (independent of the model)."""
    return 11000 if latched <= 0 else min(latched, 19000)


def glue_fact(lease_open: bool, latched: int, live_cap: int) -> int:
    """What the firmware glue hands the gate (independent of the model and of ecco_r1_contract.py): the ceiling in force while a lease is open; nothing open is 0 unless the live cap is below the default."""
    cap = max(3000, min(live_cap, 19000))
    eff = 11000 if latched <= 0 else min(latched, 19000)
    return min(eff, cap) if lease_open else (cap if cap < 11000 else 0)


def run_all(exe: Path, cxx: str, tmp: Path, label: str) -> list[str]:
    """Every vector through the C++ harness; returns the list of mismatch descriptions (empty = all match the hand-computed expectations)."""
    bad: list[str] = []
    # gate rows
    lines = [gate_line(r["in"]) for r in VECTORS["gate"]]
    out = H.drive(exe, lines)
    for r, o in zip(VECTORS["gate"], out):
        got = ints(o)
        ex = r["expect"]
        want = {"decision": got[0], "reason": got[1], "allowed_a": got[2], "estimate_w": got[3], "headroom_w": got[4], "safe_a": got[6]}
        for k, v in ex.items():
            if want[k] != v:
                bad.append(f"{label} {r['name']}: {k} {want[k]} != {v}")
    # FW5-09 (F7): the gate with the battery composition (a discharge, a stale reading, the rule of the step)
    lines = [gateb_line(r["in"]) for r in VECTORS["gate_battery"]]
    for r, o in zip(VECTORS["gate_battery"], H.drive(exe, lines)):
        got = ints(o)
        want = {"decision": got[0], "reason": got[1], "allowed_a": got[2], "estimate_w": got[3], "headroom_w": got[4], "safe_a": got[6]}
        bad += [f"{label} {r['name']}: {k} {want[k]} != {v}" for k, v in r["expect"].items() if want[k] != v]
    # i_safe
    out = H.drive(exe, [f"SAFE {s['est']} {s['ceil']} {s['live']} {s['target']}" for s in VECTORS["safe"]])
    bad += [f"{label} {s['name']}: i_safe {o} != {s['expect']}" for s, o in zip(VECTORS["safe"], out) if int(o) != s["expect"]]
    out = H.drive(exe, [f"AC {a}" for a, _ in VECTORS["ac"]])
    bad += [f"{label} AC({a}) {o} != {w}" for (a, w), o in zip(VECTORS["ac"], out) if int(o) != w]
    out = H.drive(exe, ["DELTA " + " ".join(str(x) for x in row[:6]) for row in VECTORS["delta"]])
    bad += [f"{label} delta {row} -> {o}" for row, o in zip(VECTORS["delta"], out) if int(o) != row[6]]
    # CT sequences
    for seq in VECTORS["ct"]:
        lines = ["CT_RESET"]
        expect = []
        times = sorted({e[0] for e in seq["events"]} | {c[0] for c in seq["checks"]})
        for t in times:
            for e in seq["events"]:
                if e[0] == t:
                    lines.append(f"CT_OBS {e[0]} {e[1]}")
                    expect.append(None)
            for c in seq["checks"]:
                if c[0] == t:
                    lines.append(f"CT_Q {t} {int(seq['charge_open'])}")
                    expect.append(c)
        out = H.drive(exe, lines)
        for o, c in zip(out[1:], expect):
            if c is None:
                continue
            got = ints(o)
            if got != [c[1], int(c[2]), c[3], int(c[4])]:
                bad.append(f"{label} CT {seq['name']} at {c[0]}: {got} != {[c[1], int(c[2]), c[3], int(c[4])]}")
    # protection
    for seq in VECTORS["protection"]:
        lines = ["PROT_RESET"] + [f"PROT {t[0]} {t[1]} {t[2]} {t[3]} {t[4]}" for t in seq["ticks"]]
        out = H.drive(exe, lines)[1:]
        for t, o in zip(seq["ticks"], out):
            if ints(o) != t[5]:
                bad.append(f"{label} protection {seq['name']} at {t[0]}: {ints(o)} != {t[5]}")
    # watch
    for seq in VECTORS["watch"]:
        lines = ["WATCH_RESET"]
        steps = seq["steps"]
        for s in steps:
            if s[0] == "raise":
                lines.append(f"WATCH_RAISE {s[1]}")
            elif s[0] == "active":
                lines.append(f"WATCH_ACTIVE {s[1]}")
            else:
                lines.append(f"WATCH_DEC {s[1]} {s[2]} {s[3]}")
        out = H.drive(exe, lines)[1:]
        for s, o in zip(steps, out):
            if s[0] == "active" and int(o) != s[2]:
                bad.append(f"{label} watch {seq['name']} active at {s[1]}: {o} != {s[2]}")
            if s[0] == "dec" and ints(o) != [s[4], s[5]]:
                bad.append(f"{label} watch {seq['name']} dec at {s[1]}: {ints(o)} != {[s[4], s[5]]}")
    # dead man, remaining, supervision
    out = H.drive(exe, ["DEAD " + " ".join(str(x) for x in row[:7]) for row in VECTORS["dead_man"]])
    bad += [f"{label} dead_man {row} -> {o}" for row, o in zip(VECTORS["dead_man"], out) if int(o) != row[7]]
    out = H.drive(exe, ["REM " + " ".join(str(x) for x in row[:6]) for row in VECTORS["remaining"]])
    bad += [f"{label} remaining {row} -> {o}" for row, o in zip(VECTORS["remaining"], out) if int(o) != row[6]]
    out = H.drive(exe, [f"SUP {r[0]} {r[1]}" for r in VECTORS["supervision"]])
    bad += [f"{label} supervision {r} -> {o}" for r, o in zip(VECTORS["supervision"], out) if int(o) != r[2]]
    return bad


def model_all() -> list[str]:
    """The same hand-computed expectations through the Python model."""
    bad: list[str] = []
    for r in VECTORS["gate"]:
        got = model_gate(r["in"])
        want = {"decision": got[0], "reason": got[1], "allowed_a": got[2], "estimate_w": got[3], "headroom_w": got[4], "safe_a": got[6]}
        bad += [f"model {r['name']}: {k} {want[k]} != {v}" for k, v in r["expect"].items() if want[k] != v]
    for r in VECTORS["gate_battery"]:
        got = model_gateb(r["in"])
        want = {"decision": got[0], "reason": got[1], "allowed_a": got[2], "estimate_w": got[3], "headroom_w": got[4], "safe_a": got[6]}
        bad += [f"model {r['name']}: {k} {want[k]} != {v}" for k, v in r["expect"].items() if want[k] != v]
    bad += [f"model {s['name']}: i_safe" for s in VECTORS["safe"] if M.safe_current_a(s["est"], s["ceil"], s["live"], s["target"]) != s["expect"]]
    bad += [f"model AC({a})" for a, w in VECTORS["ac"] if K.charger_ac_w(a) != w]
    bad += [f"model delta {row}" for row in VECTORS["delta"] if M.delta_ac_w(row[0], row[1], row[2], row[3], row[4], bool(row[5])) != row[6]]
    for seq in VECTORS["ct"]:
        c = M.CtTrust()
        times = sorted({e[0] for e in seq["events"]} | {x[0] for x in seq["checks"]})
        for t in times:
            for e in seq["events"]:
                if e[0] == t:
                    M.ct_observe(c, e[0], e[1])
            for x in seq["checks"]:
                if x[0] == t:
                    st = M.ct_classify(c, t, seq["charge_open"])
                    got = [st, int(M.ct_fresh_for_raise(c, t, seq["charge_open"])), M.ct_age_s(c, t), int(M.import_data_trusted(st, True, True))]
                    if got != [x[1], int(x[2]), x[3], int(x[4])]:
                        bad.append(f"model CT {seq['name']} at {t}: {got}")
    for seq in VECTORS["protection"]:
        s = M.ProtectionState()
        for t in seq["ticks"]:
            o = M.protection_tick(s, bool(t[1]), bool(t[2]), bool(t[3]), t[4], t[0])
            if [o.response, int(o.block_raises), int(o.step_down), int(o.request_f4)] != t[5]:
                bad.append(f"model protection {seq['name']} at {t[0]}")
    for seq in VECTORS["watch"]:
        w = M.PostRaiseWatch()
        for s in seq["steps"]:
            if s[0] == "raise":
                M.watch_on_raise(w, s[1])
            elif s[0] == "active":
                if int(M.watch_active(w, s[1])) != s[2]:
                    bad.append(f"model watch {seq['name']} active {s[1]}")
            else:
                a = M.watch_decide(w, s[1], bool(s[2]), bool(s[3]))
                if [a, w.f4_cycles] != [s[4], s[5]]:
                    bad.append(f"model watch {seq['name']} dec {s[1]}: {[a, w.f4_cycles]}")
    bad += [f"model dead_man {r}" for r in VECTORS["dead_man"] if int(M.dead_man_due(bool(r[0]), bool(r[1]), bool(r[2]), r[3], r[4], r[5], r[6])) != r[7]]
    bad += [f"model remaining {r}" for r in VECTORS["remaining"] if M.deadman_remaining_s(bool(r[0]), bool(r[1]), r[2], r[3], r[4], r[5]) != r[6]]
    bad += [f"model supervision {r}" for r in VECTORS["supervision"] if M.supervision_state(bool(r[0]), r[1]) != r[2]]
    return bad


def random_gate(rng: random.Random) -> dict:
    kind = rng.choice([0, 0, 0, 1, 2, 3, 4, 7])
    live = rng.choice([5, 20, 60, 120, 150, 185, rng.randrange(5, 190, 5)])
    target = rng.choice([0, 60, 120, 185, rng.randrange(5, 190, 5), rng.randrange(5, 200)])
    est = rng.choice([0, 1400, 4600, 7000, 9000, 10500, rng.randrange(-2000, 14000)])
    latched = rng.choice([0, 0, 3000, 5000, 11000, 15000, 99999])
    live_cap = rng.choice([11000, 11000, 11000, 19000, 12000, 6000, 3000])
    if rng.random() < 0.65:
        fact, bound_by = glue_fact(rng.random() < 0.8, latched, live_cap), live_cap  # a fact bounded by the live cap, as the glue hands it over
    else:
        fact, bound_by = rng.choice([0, 0, 3000, 5000, 11000, 12000, 15000, 18999, 19000, 19001, 25000, 99999]), None  # a raw fact: only the envelope bounds it
    return {"kind": kind, "live_a": live, "target_a": target, "power_old_w": rng.choice([0, 500, 3000]), "power_new_w": rng.choice([500, 3000, 8000]),
            "grid_active": rng.random() < 0.7, "latch_set": rng.random() < 0.1, "latch_exempt": rng.random() < 0.3, "f4_pending": rng.random() < 0.05,
            "ct_fresh": rng.random() < 0.9, "bus_quiet": rng.random() < 0.9, "ownership_ok": rng.random() < 0.95, "import_latest_w": est,
            "import_mean30_w": rng.choice([est, est - 500, est + 500, rng.randrange(-2000, 14000)]),
            "ceiling_latched_w": fact, "_live_cap": bound_by, "_latched": latched}


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("r1gate_")
    try:
        print("[1] the headers compile")
        for std in ("gnu++17", "c++17", "gnu++20"):
            for hdr in ("ecco_r1_contract.h", "ecco_safe_release.h"):
                r = H.syntax_only(cxx, hdr, H.INCLUDE, std, tmp)
                check(f"{hdr} compiles twice under -std={std} with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[-400:])
        exe = tmp / "harness.exe"
        r = H.build(cxx, HERE / "safe_release_harness.cpp", [H.INCLUDE], exe)
        check("the host harness builds with -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[-600:])
        if r.returncode != 0:
            return

        print("[2] golden vectors (hand-computed expectations)")
        check(f"the golden file has {len(VECTORS['gate'])} gate rows, {len(VECTORS['ct'])} CT sequences, {len(VECTORS['protection'])} protection sequences, "
              f"{len(VECTORS['watch'])} watch sequences", len(VECTORS["gate"]) >= 30 and len(VECTORS["ct"]) >= 6 and len(VECTORS["protection"]) >= 4
              and len(VECTORS["watch"]) >= 4)
        bad = model_all()
        check("the Python model meets every golden expectation", not bad, "; ".join(bad[:6]))
        bad = run_all(exe, cxx, tmp, "cpp")
        check("the C++ header meets every golden expectation", not bad, "; ".join(bad[:6]))

        print("[3] C++ equals the model on random inputs")
        rng = random.Random(20261212)
        rows = [random_gate(rng) for _ in range(3000)]
        out = H.drive(exe, [gate_line(r) for r in rows])
        diff = [(r, o) for r, o in zip(rows, out) if ints(o) != model_gate(r)]
        check("3000 random gate inputs: identical decision, reason, allowed current, estimate, headroom and i_safe", not diff, str(diff[:1]))
        rows = []
        for _ in range(3000):
            r = random_gate(rng)
            r.update({"discharge_rule": rng.choice([0, 0, 1, 2, 9]), "batt_ok": rng.random() < 0.85, "batt_discharge_w": rng.choice([0, 500, 1515, 1516, 4000, rng.randrange(0, 12000)]),
                      "idle_slot": rng.random() < 0.4})  # FW6-01: the idle flag (honoured for the re-tick kind only: the C++ and the model must agree on every kind)
            rows.append(r)
        out = H.drive(exe, [gateb_line(r) for r in rows])
        diff = [(r, o) for r, o in zip(rows, out) if ints(o) != model_gateb(r)]
        check("FW5-09: 3000 random gate inputs WITH a battery reading, a discharge and a discharge rule (the composition the runtime and the recovery manager call): identical decision, reason, allowed current, estimate, headroom and i_safe in C++ and model", not diff, str(diff[:1]))
        seqs = []
        for _ in range(300):
            t = 0
            ev = []
            for _ in range(rng.randrange(1, 14)):
                t += rng.choice([1000, 5000, 10000, 10000, 20000, 41000, 50000])
                ev.append((t, rng.choice([1200, 1200, 1250, 31000, -35000, 29999, 30000, 5000])))
            seqs.append((ev, rng.choice([0, 1])))
        mism = 0
        for ev, open_ in seqs:
            lines = ["CT_RESET"]
            c = M.CtTrust()
            want = []
            for t, w in ev:
                lines.append(f"CT_OBS {t} {w}")
                M.ct_observe(c, t, w)
                for dt in (0, 5000, 20000, 20001, 45000, 45001, 100000):
                    lines.append(f"CT_Q {t + dt} {open_}")
                    st = M.ct_classify(c, t + dt, bool(open_))
                    want.append([st, int(M.ct_fresh_for_raise(c, t + dt, bool(open_))), M.ct_age_s(c, t + dt), int(M.import_data_trusted(st, True, True))])
            got = [ints(x) for x in H.drive(exe, lines) if len(x.split()) == 4]
            mism += got != want
        check("300 random CT sequences: identical state, fresh-for-raise, age and trusted flag at 7 query times each", mism == 0, f"{mism} differ")

        print("[4] properties of the C++ answers (independent exact power model)")
        rng = random.Random(7)
        rows = [random_gate(rng) for _ in range(4000)]
        out = [ints(o) for o in H.drive(exe, [gate_line(r) for r in rows])]
        viol: dict[str, list] = {}

        def v(name: str, row: dict, o: list[int]) -> None:
            viol.setdefault(name, []).append((row, o))

        for r, o in zip(rows, out):
            dec, reason, allowed, est, headroom, hv, safe = o
            raise_230 = r["kind"] == 0
            lowering = raise_230 and r["target_a"] != 0 and r["target_a"] <= r["live_a"]
            cap = cap_of(r["ceiling_latched_w"])
            e = max(r["import_mean30_w"], r["import_latest_w"])
            if lowering:
                if dec != M.GD_ALLOW or allowed != r["target_a"]:
                    v("a lowering is always allowed at the target", r, o)
                continue
            if dec in (M.GD_ALLOW, M.GD_SIZED):
                if r["f4_pending"] or (r["latch_set"] and not r["latch_exempt"]):
                    v("the latch or a running F4 never allows a raise", r, o)
                if not r["ownership_ok"]:
                    v("a foreign ownership never allows a raise", r, o)
                if not r["ct_fresh"]:
                    v("a stale CT never allows a raise", r, o)
                if not r["bus_quiet"]:
                    v("a busy bus never allows a raise", r, o)
                if est != e or headroom != cap - (e + 500):
                    v("the estimate is the larger of mean and latest, the headroom uses the ceiling fact (0 = 11000, up to 19000)", r, o)
                if e + 500 > cap:
                    v("est + 500 never exceeds the ceiling on an allowed step", r, o)
                if raise_230:
                    top = min(185, r["target_a"] - r["target_a"] % 5)
                    d = max(0, ac_exact(allowed) - ac_exact(r["live_a"])) if r["grid_active"] else 0
                    if not (r["live_a"] < allowed <= top) or allowed % 5 != 0:
                        v("a sized current is above the live value, a multiple of 5 and not above the target", r, o)
                    if e + d + 500 > cap:
                        v("an allowed or sized 230 raise never takes import + 500 W above the ceiling fact", r, o)
                    larger = [i for i in range(allowed + 5, top + 1, 5) if fits(e, cap, r["live_a"], i, r["grid_active"])]
                    if larger:
                        v("maximality: no larger multiple of 5 A fits", r, o)
                    if (dec == M.GD_ALLOW) != (allowed == r["target_a"]):
                        v("ALLOW means the full target, SIZED means less", r, o)
                else:
                    d = M.delta_ac_w(r["kind"], r["live_a"], r["target_a"], r["power_old_w"], r["power_new_w"], r["grid_active"])
                    if e + d + 500 > cap:
                        v("an allowed non-230 raise never takes import + delta + 500 W above the ceiling", r, o)
            elif dec == M.GD_HOLD and hv:
                if raise_230:
                    top = min(185, r["target_a"] - r["target_a"] % 5)
                    if any(fits(e, cap, r["live_a"], i, r["grid_active"]) for i in range(r["live_a"] + 5, top + 1, 5) if i > r["live_a"]):
                        v("a HOLD for 230 means nothing above the live value fits", r, o)
                else:
                    d = M.delta_ac_w(r["kind"], r["live_a"], r["target_a"], r["power_old_w"], r["power_new_w"], r["grid_active"])
                    if e + d + 500 <= cap:
                        v("a HOLD for another raise means it does not fit", r, o)
            if r["f4_pending"] or (r["latch_set"] and not r["latch_exempt"]):
                if dec != M.GD_REFUSE or reason != 91:
                    v("the latch refuses with R_F4_LATCHED (91)", r, o)
            if dec == M.GD_REFUSE or dec == M.GD_HOLD:
                if raise_230 and allowed != r["live_a"]:
                    v("a refused or held raise leaves the live value", r, o)
            fact = r["ceiling_latched_w"]
            if fact > 19000 and hv and headroom != 19000 - (e + 500):
                v("a raw fact above the 19000 W envelope is clamped at the envelope", r, o)
            if r["_live_cap"] == 11000 and r["_latched"] > 11000 and hv and headroom != 11000 - (e + 500):
                v("at the factory cap a latched ceiling above 11000 W is the 11000 W ceiling", r, o)
            if r["_live_cap"] is not None and r["_live_cap"] >= 11000 and r["_latched"] <= 0 and hv and headroom != 11000 - (e + 500):
                v("with nothing latched the default stays 11000 W at any cap of 11000 W or more", r, o)
            if r["_live_cap"] is not None and hv and headroom > max(3000, min(r["_live_cap"], 19000)) - (e + 500):
                v("the ceiling of the gate never exceeds the live cap of the supply limit", r, o)
        for name in ("a lowering is always allowed at the target", "the latch or a running F4 never allows a raise", "a foreign ownership never allows a raise",
                     "a stale CT never allows a raise", "a busy bus never allows a raise",
                     "the estimate is the larger of mean and latest, the headroom uses the ceiling fact (0 = 11000, up to 19000)", "est + 500 never exceeds the ceiling on an allowed step",
                     "a sized current is above the live value, a multiple of 5 and not above the target",
                     "an allowed or sized 230 raise never takes import + 500 W above the ceiling fact", "maximality: no larger multiple of 5 A fits",
                     "ALLOW means the full target, SIZED means less", "an allowed non-230 raise never takes import + delta + 500 W above the ceiling",
                     "a HOLD for 230 means nothing above the live value fits", "a HOLD for another raise means it does not fit",
                     "the latch refuses with R_F4_LATCHED (91)", "a refused or held raise leaves the live value", "a raw fact above the 19000 W envelope is clamped at the envelope",
                     "at the factory cap a latched ceiling above 11000 W is the 11000 W ceiling", "with nothing latched the default stays 11000 W at any cap of 11000 W or more",
                     "the ceiling of the gate never exceeds the live cap of the supply limit"):
            check(name + " (4000 random inputs)", name not in viol, str(viol.get(name, [])[:1]))
        # CT properties on the model sequences already compared with C++: a fresh-for-raise CT is FRESH, plausible and at most 20 s old
        ok = True
        rng = random.Random(3)
        for _ in range(200):
            c = M.CtTrust()
            t = 0
            for _ in range(rng.randrange(1, 12)):
                t += rng.choice([1000, 10000, 10000, 25000, 50000])
                M.ct_observe(c, t, rng.choice([1200, 31000, 1200, 1250]))
                for dt in (0, 10000, 20000, 20001, 45001):
                    now = t + dt
                    if M.ct_fresh_for_raise(c, now, True) and not (M.ct_classify(c, now, True) == M.CT_FRESH and M.elapsed_ms(now, c.last_ms) <= 20000 and c.last_plausible):
                        ok = False
                    if M.elapsed_ms(now, c.last_ms) > 45000 and M.ct_classify(c, now, False) != M.CT_STALE:
                        ok = False
        check("a CT that is fresh for a raise is FRESH, plausible and at most 20 s old; a sample older than 45 s is STALE whatever else is true", ok)

        print("[5] mutation")
        mutants = [
            ("margin 500 -> 100", "ecco_r1_contract.h", "constexpr int32_t kGateMarginW = 500;", "constexpr int32_t kGateMarginW = 100;"),
            ("envelope 19000 -> 20000", "ecco_r1_contract.h", "constexpr int32_t kImportCeilingMaxW = 19000;", "constexpr int32_t kImportCeilingMaxW = 20000;"),
            ("envelope 19000 -> 18000", "ecco_r1_contract.h", "constexpr int32_t kImportCeilingMaxW = 19000;", "constexpr int32_t kImportCeilingMaxW = 18000;"),
            ("default ceiling 11000 -> 12000", "ecco_r1_contract.h", "constexpr int32_t kImportCeilingDefaultW = 11000;", "constexpr int32_t kImportCeilingDefaultW = 12000;"),
            ("zero latched is the envelope, not the default", "ecco_r1_contract.h", "return latched_w <= 0 ? kImportCeilingDefaultW :", "return latched_w <= 0 ? kImportCeilingMaxW :"),
            ("charger 53.5 -> 48.57 W/A", "ecco_r1_contract.h", "constexpr int32_t kChargerMilliWPerA = 53500;", "constexpr int32_t kChargerMilliWPerA = 48570;"),
            ("plateau 8985 -> 9985", "ecco_r1_contract.h", "constexpr int32_t kChargerPlateauW = 8985;", "constexpr int32_t kChargerPlateauW = 9985;"),
            ("ceiling not capped", "ecco_r1_contract.h", "(latched_w < kImportCeilingMaxW ? latched_w : kImportCeilingMaxW)", "latched_w"),
            ("fit test < instead of <=", "ecco_safe_release.h", "if (est + d + kGateMarginW <= cap) {\n        o.decision = (i == g.target_a)", "if (est + d + kGateMarginW < cap) {\n        o.decision = (i == g.target_a)"),
            ("non-230 fit test < instead of <=", "ecco_safe_release.h", "if (est + d + kGateMarginW <= cap) {\n    o.decision = GD_ALLOW;", "if (est + d + kGateMarginW < cap) {\n    o.decision = GD_ALLOW;"),
            ("the mean is not used", "ecco_safe_release.h", "return imax32(mean30_w, latest_w);", "return latest_w;"),
            ("the latest sample is not used", "ecco_safe_release.h", "return imax32(mean30_w, latest_w);", "return mean30_w;"),
            ("latch does not refuse", "ecco_safe_release.h", "if (g.f4_pending || (g.latch_set && !g.latch_exempt)) {", "if (g.f4_pending) {"),
            ("an exempt step passes a running F4", "ecco_safe_release.h", "if (g.f4_pending || (g.latch_set && !g.latch_exempt)) {", "if (g.latch_set && !g.latch_exempt) {"),
            ("ownership ignored", "ecco_safe_release.h", "if (!g.ownership_ok) {", "if (false) {"),
            ("CT freshness ignored", "ecco_safe_release.h", "if (!g.ct_fresh) {", "if (false) {"),
            ("bus ignored", "ecco_safe_release.h", "if (!g.bus_quiet) {", "if (false) {"),
            ("sizing starts one step too high", "ecco_safe_release.h", "if (top > kMaxCurrentA) top = kMaxCurrentA;\n    for (uint16_t i = top; i > g.live_a;", "if (top > kMaxCurrentA) top = kMaxCurrentA;\n    for (uint16_t i = (uint16_t) (top + kStepA); i > g.live_a;"),
            ("neutral raise adds a delta", "ecco_safe_release.h", "return grid_active ? imax32(0, charger_ac_w(target_a) - charger_ac_w(live_a)) : 0;", "return imax32(0, charger_ac_w(target_a) - charger_ac_w(live_a));"),
            ("re-tick delta forgotten", "ecco_safe_release.h", "return charger_ac_w(live_a);\n    case RK_RAISE_POWER:", "return 0;\n    case RK_RAISE_POWER:"),
            ("floor target raise gets no CT test", "ecco_safe_release.h", "case RK_RAISE_TARGET_FLOOR:\n      return 0;", "case RK_RAISE_TARGET_FLOOR:\n      return -kGateMarginW;"),
            ("lowering needs a fresh CT", "ecco_safe_release.h", "g.target_a != 0 && g.target_a <= g.live_a", "false && g.target_a <= g.live_a"),
            ("CT stale at 46 s -> 60 s", "ecco_r1_contract.h", "constexpr uint32_t kCtUntrustedAgeS = 45;", "constexpr uint32_t kCtUntrustedAgeS = 60;"),
            ("CT freshness 20 s -> 40 s", "ecco_r1_contract.h", "constexpr uint32_t kCtFreshNewestMaxS = 20;", "constexpr uint32_t kCtFreshNewestMaxS = 40;"),
            ("frozen 90 s -> 120 s", "ecco_r1_contract.h", "constexpr uint32_t kCtFrozenS = 90;", "constexpr uint32_t kCtFrozenS = 120;"),
            ("frozen rule without the charge condition", "ecco_safe_release.h", "if (charge_open && elapsed_ms(now_ms, c.same_since_ms)", "if (elapsed_ms(now_ms, c.same_since_ms)"),
            ("implausible after one sample", "ecco_safe_release.h", "if (c.implausible_run >= 2) return CT_IMPLAUSIBLE;", "if (c.implausible_run >= 1) return CT_IMPLAUSIBLE;"),
            ("30000 W counts as plausible", "ecco_safe_release.h", "return w > -kGridPlausibleW && w < kGridPlausibleW;", "return w > -kGridPlausibleW && w <= kGridPlausibleW;"),
            ("pair window ignored", "ecco_safe_release.h", "c.have_prev && elapsed_ms(now_ms, c.prev_ms) <= kCtFreshPairMaxS * 1000u && c.last_plausible", "c.have_prev && c.last_plausible"),
            ("previous sample plausibility ignored", "ecco_safe_release.h", " &&\n         c.prev_plausible;", ";"),
            ("F4 grace 30 s -> 60 s", "ecco_r1_contract.h", "constexpr uint32_t kProtectGraceS = 30;", "constexpr uint32_t kProtectGraceS = 60;"),
            ("protection acts with no obligation", "ecco_safe_release.h", "  if (!obligation_open) {\n    s = ProtectionState{};\n    return o;\n  }", "  if (false) {\n    s = ProtectionState{};\n    return o;\n  }"),
            ("F4 request repeated", "ecco_safe_release.h", "    s.f4_requested = true;\n    o.request_f4 = true;", "    o.request_f4 = true;"),
            ("watch never expires", "ecco_safe_release.h", "return w.active && elapsed_ms(now_ms, w.start_ms) < kPostRaiseWatchS * 1000u;", "return w.active;"),
            ("watch F4 unlimited", "ecco_safe_release.h", "if (w.f4_cycles < kPostRaiseCycles) {", "if (true) {"),
            ("watch F4 cycles 2 -> 3", "ecco_r1_contract.h", "constexpr uint8_t kPostRaiseCycles = 2;", "constexpr uint8_t kPostRaiseCycles = 3;"),
            ("dead man fires when latched", "ecco_safe_release.h", "return armed && !latch_set && elapsed_ms", "return armed && elapsed_ms"),
            ("dead man ignores armed", "ecco_safe_release.h", "return armed && !latch_set && elapsed_ms", "return !latch_set && elapsed_ms"),
            ("dead man one tick early", "ecco_safe_release.h", "elapsed_ms(now_ms, have_valid ? last_valid_ms : boot_origin_ms) >= lost_ms;", "elapsed_ms(now_ms, have_valid ? last_valid_ms : boot_origin_ms) + 1 >= lost_ms;"),
            ("dead man ignores boot origin", "ecco_safe_release.h", "have_valid ? last_valid_ms : boot_origin_ms) >= lost_ms;", "last_valid_ms) >= lost_ms;"),
            ("suspect 90 s -> 120 s", "ecco_r1_contract.h", "constexpr uint32_t kSupervisionSuspectMs = 90000;", "constexpr uint32_t kSupervisionSuspectMs = 120000;"),
            ("lost 300 s -> 180 s", "ecco_r1_contract.h", "constexpr uint32_t kSupervisionLostMs = 300000;", "constexpr uint32_t kSupervisionLostMs = 180000;"),
            # FW5-09 (F7): the discharge rule and its composition (the golden rows B01..B15 and the 3000 random inputs with a battery reading)
            ("FW5-09: a re-tick stated idle (DR_NEVER) still counts the discharge", "ecco_safe_release.h", "  if (g.discharge_rule == DR_NEVER) return false;", "  if (false) return false;"),
            ("FW5-09: a discharge rule that is not known does not count", "ecco_safe_release.h", "  return true;  // DR_ALWAYS, and any value that is not known", "  return false;  // DR_ALWAYS, and any value that is not known"),
            ("FW5-09: every kind counts the discharge by default", "ecco_safe_release.h", "  if (g.discharge_rule == DR_BY_KIND) return raise_counts_discharge(g.kind);", "  if (g.discharge_rule == DR_BY_KIND) return true;"),
            ("FW5-09: a reading that is not known does not hold the step", "ecco_safe_release.h", "    if (!batt_ok) {\n      g.ct_fresh = false;", "    if (!batt_ok) {\n      (void) 0;"),
            ("FW5-09: the discharge is not added to the latest sample", "ecco_safe_release.h", "      g.import_latest_w = g.import_latest_w + discharge_w;", "      (void) 0;"),
            ("FW5-09: the discharge is not added to the mean", "ecco_safe_release.h", "      g.import_mean30_w = g.import_mean30_w + discharge_w;", "      (void) 0;"),
            ("FW5-09: the discharge is subtracted from the latest sample (a credit)", "ecco_safe_release.h", "      g.import_latest_w = g.import_latest_w + discharge_w;", "      g.import_latest_w = g.import_latest_w - discharge_w;"),
            ("FW5-09: the discharge is subtracted from the mean (a credit)", "ecco_safe_release.h", "      g.import_mean30_w = g.import_mean30_w + discharge_w;", "      g.import_mean30_w = g.import_mean30_w - discharge_w;"),
            # FW6-01: the idle re-tick (rows I01..I19 and the random comparison with the idle flag)
            ("FW6-01: an idle re-tick still adds the planned charge", "ecco_safe_release.h", "(g.idle_slot && g.kind == RK_RETICK_SOURCE) ? 0 :", "false ? 0 :"),
            ("FW6-01: the idle flag is honoured for every kind", "ecco_safe_release.h", "(g.idle_slot && g.kind == RK_RETICK_SOURCE) ? 0 :", "g.idle_slot ? 0 :"),
            ("FW6-01: the idle flag is honoured for the re-tick of a slot whether or not it is stated", "ecco_safe_release.h", "(g.idle_slot && g.kind == RK_RETICK_SOURCE) ? 0 :", "g.kind == RK_RETICK_SOURCE ? 0 :"),
            ("FW6-01: an idle re-tick is not judged against the house import at all", "ecco_safe_release.h", "(g.idle_slot && g.kind == RK_RETICK_SOURCE) ? 0 : delta_ac_w(g.kind, g.live_a, g.target_a, g.power_old_w, g.power_new_w, g.grid_active);  // FW6-01: a tick that cannot start a charge now adds nothing\n  if (est + d + kGateMarginW <= cap) {", "(g.idle_slot && g.kind == RK_RETICK_SOURCE) ? 0 : delta_ac_w(g.kind, g.live_a, g.target_a, g.power_old_w, g.power_new_w, g.grid_active);  // FW6-01: a tick that cannot start a charge now adds nothing\n  if (est + d + kGateMarginW <= cap || (g.idle_slot && g.kind == RK_RETICK_SOURCE)) {"),
            ("FW6-01: an idle re-tick is judged without the margin", "ecco_safe_release.h", "(g.idle_slot && g.kind == RK_RETICK_SOURCE) ? 0 : delta_ac_w(g.kind, g.live_a, g.target_a, g.power_old_w, g.power_new_w, g.grid_active);  // FW6-01: a tick that cannot start a charge now adds nothing\n  if (est + d + kGateMarginW <= cap) {", "(g.idle_slot && g.kind == RK_RETICK_SOURCE) ? 0 : delta_ac_w(g.kind, g.live_a, g.target_a, g.power_old_w, g.power_new_w, g.grid_active);  // FW6-01: a tick that cannot start a charge now adds nothing\n  if (est + d + (g.idle_slot ? 0 : kGateMarginW) <= cap) {"),
            ("FW6-01: an idle re-tick skips the CT freshness test", "ecco_safe_release.h", "  if (!g.ct_fresh) {\n    o.decision = GD_HOLD;", "  if (!g.ct_fresh && !g.idle_slot) {\n    o.decision = GD_HOLD;"),
            ("FW6-01: an idle re-tick skips the bus test", "ecco_safe_release.h", "  if (!g.bus_quiet) {\n    o.decision = GD_HOLD;", "  if (!g.bus_quiet && !g.idle_slot) {\n    o.decision = GD_HOLD;"),
            ("FW6-01: an idle re-tick skips the ownership test", "ecco_safe_release.h", "  if (!g.ownership_ok) {\n    o.decision = GD_REFUSE;", "  if (!g.ownership_ok && !g.idle_slot) {\n    o.decision = GD_REFUSE;"),
            ("FW6-01: an idle re-tick passes the latch", "ecco_safe_release.h", "  if (g.f4_pending || (g.latch_set && !g.latch_exempt)) {", "  if (g.f4_pending || (g.latch_set && !g.latch_exempt && !g.idle_slot)) {"),
            ("FW6-01: an idle re-tick passes a running F4", "ecco_safe_release.h", "  if (g.f4_pending || (g.latch_set && !g.latch_exempt)) {", "  if ((g.f4_pending && !g.idle_slot) || (g.latch_set && !g.latch_exempt)) {"),
        ]
        survivors = []
        for i, (desc, header, old, new) in enumerate(mutants):
            inc = H.private_copy(tmp, f"mut{i}")
            if not H.mutate(inc, header, old, new):
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            mexe = tmp / f"mut{i}.exe"
            r = H.build(cxx, HERE / "safe_release_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue  # a compile error kills it (static_asserts of the header)
            killed = False
            try:
                saved_exe = exe
                killed = bool(run_all(mexe, cxx, tmp, "mut"))
                if not killed:
                    # properties on a smaller random set
                    rr = random.Random(11)
                    rws = [random_gate(rr) for _ in range(1500)]
                    out = [ints(o) for o in H.drive(mexe, [gate_line(r_) for r_ in rws])]
                    base = [ints(o) for o in H.drive(saved_exe, [gate_line(r_) for r_ in rws])]
                    killed = out != base
            except Exception:  # noqa: BLE001 - a crash is a kill too
                killed = True
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(mutants)} single-line mutants is killed by the compiler, the golden vectors or the random comparison", not survivors,
              "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("the safe-release gate, CT trust, protection response, watch and dead man meet the golden vectors in C++ and Python")


if __name__ == "__main__":
    main()
