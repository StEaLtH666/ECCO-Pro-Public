#!/usr/bin/env python3
"""R1 D3d: the small durable records, the inhibits, the START gate, the planned-stop timing and the published text formats: C++ header and Python model agree.

Header firmware/include/ecco_r1_small.h, model registry/r1_small_model.py, interactive host harness registry/tests/r1_small_harness.cpp.

  [1] the header compiles under three standards with -Werror and the harness builds;
  [2] the three 16-byte records: golden bytes assembled HERE with an independent FNV-1a-64 (binding = low 32 bits over the domain string and the first 12 bytes),
      every defect, 600 random corruptions C++ versus model, the mode that a missing or defective settings record yields (never FULL by accident);
  [3] the planned stop: the owed mask is only what the saved profile ticks, an EMERGENCY reason owes nothing, the not-before time is slot end + 300 s or 0 without a
      clock, due and overdue (30 minutes) with and without a clock;
  [4] the inhibits: unreadable, untrusted clock, future, expired, with and without Home Assistant contact (fail closed for 10 minutes), 3000 random C++ versus model;
  [5] the START gate over the WHOLE input space (4096 combinations): C++ equals the model and an independent priority table written here; Skip tonight, Hold battery and
      Prepare for power cut ALWAYS refuse; the recovery latch always reads R_START_RECOVERY_REQUIRED; a START goes through only when every condition holds;
  [6] the published texts: golden strings, the token vocabulary, bounded length for every capacity 1..220, never a half item, 800 random C++ versus model;
  [7] MUTATION: single-line mutants of the header are each killed.

Writes only below the temporary directory. No hardware, no network.
"""

from __future__ import annotations

import itertools
import random
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import ecco_r1_contract as K  # noqa: E402
import fallback_profile_v2 as P  # noqa: E402
import r1_small_model as M  # noqa: E402

CHK = H.Checker()
check = CHK.check
R = M.R
F4R = M.F4R


def fnv(data: bytes) -> int:
    h = 0xCBF29CE484222325
    for b in data:
        h ^= b
        h = (h * 0x100000001B3) % (1 << 64)
    return h


def bind(domain: bytes, first12: bytes) -> int:
    return fnv(domain + first12) & 0xFFFFFFFF


def hx(b: bytes) -> str:
    return b.hex()


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("r1_small_")
    try:
        print("[1] the header compiles")
        for std in ("c++14", "gnu++17", "c++20"):
            r = H.syntax_only(cxx, "ecco_r1_small.h", H.INCLUDE, std, tmp)
            check(f"ecco_r1_small.h compiles under {std} with -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:400])
        exe = tmp / "r1_small_harness.exe"
        r = H.build(cxx, HERE / "r1_small_harness.cpp", [H.INCLUDE], exe)
        check("the host harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:800])
        if r.returncode != 0:
            CHK.finish("r1 small")
        cpp = H.Interactive(exe)

        print("[2] the three 16-byte records")
        body = struct.pack("<III", 1797000000, 0, 1797003600)
        gold_inh = body + struct.pack("<I", bind(b"ECCO-INHIBIT-v1", body))
        mi = M.decode_inhibit(gold_inh)
        reply = [int(x) for x in cpp.ask("INH " + hx(gold_inh)).split()]
        check("inhibit golden: the model re-encodes the independent bytes, defect 0, fields and sealed binding equal in C++", M.encode_inhibit(mi) == gold_inh and M.inhibit_defect(mi) == 0
              and reply == [0, 1797000000, 0, 1797003600, mi.binding, mi.binding] and M.seal_inhibit(mi).binding == mi.binding)
        body = bytes([1]) + bytes(11)
        gold_set = body + struct.pack("<I", bind(b"ECCO-URM-SETTINGS-v1", body))
        ms = M.decode_settings(gold_set)
        reply = [int(x) for x in cpp.ask("SET " + hx(gold_set) + " 0").split()]
        check("settings golden: mode FULL, defect 0, mode_from FULL for a good load", M.encode_settings(ms) == gold_set and M.settings_defect(ms) == 0 and reply[:2] == [0, 1] and reply[4] == 1 == M.settings_mode_from(0, ms))
        body = bytes([1, 0b001001, F4R["TARGET_REACHED"], 0]) + struct.pack("<II", 1797000300, 0)
        gold_pln = body + struct.pack("<I", bind(b"ECCO-PLANNED-STOP-v1", body))
        mp = M.decode_planned(gold_pln)
        reply = [int(x) for x in cpp.ask("PLN " + hx(gold_pln)).split()]
        check("planned-stop golden: OWED, slots 1 and 4, TARGET_REACHED, not before 1797000300, defect 0", M.encode_planned(mp) == gold_pln and M.planned_defect(mp) == 0 and reply[:5] == [0, 1, 9, 10, 1797000300])
        check("the three domain strings and the 12 byte bound area are pinned", M.INHIBIT_BINDING_DOMAIN == b"ECCO-INHIBIT-v1" and M.URM_SETTINGS_BINDING_DOMAIN == b"ECCO-URM-SETTINGS-v1"
              and M.PLANNED_STOP_BINDING_DOMAIN == b"ECCO-PLANNED-STOP-v1" and M.SMALL_BOUND_BYTES == 12 and len(gold_inh) == len(gold_set) == len(gold_pln) == 16)

        def pln_cpp(b: bytes) -> list:
            return [int(x) for x in cpp.ask("PLN " + hx(b)).split()]

        def pln_py(b: bytes) -> list:
            r_ = M.decode_planned(b)
            return [M.planned_defect(r_), r_.state, r_.owed_mask, r_.reason, r_.not_before_epoch, r_.binding, M.seal_planned(r_).binding]

        def set_cpp(b: bytes, load: int = 0) -> list:
            return [int(x) for x in cpp.ask(f"SET {hx(b)} {load}").split()]

        def set_py(b: bytes, load: int = 0) -> list:
            r_ = M.decode_settings(b)
            return [M.settings_defect(r_), r_.mode, r_.binding, M.seal_settings(r_).binding, M.settings_mode_from(load, r_)]

        def inh_cpp(b: bytes) -> list:
            return [int(x) for x in cpp.ask("INH " + hx(b)).split()]

        def inh_py(b: bytes) -> list:
            r_ = M.decode_inhibit(b)
            return [M.inhibit_defect(r_), r_.skip_until, r_.hold_until, r_.cut_until, r_.binding, M.seal_inhibit(r_).binding]

        def seal_planned_bytes(state, mask, reason, nb, r0=0, r1=0) -> bytes:
            return M.encode_planned(M.seal_planned(M.PlannedStopRecordV1(state, mask, reason, r0, nb, r1, 0)))

        cases = [("OWED with an empty mask", seal_planned_bytes(1, 0, 10, 5), M.SM_CODES), ("OWED with a mask above 6 bits", seal_planned_bytes(1, 0x41, 10, 5), M.SM_CODES),
                 ("OWED with an EMERGENCY reason", seal_planned_bytes(1, 1, F4R["OWNER_STOP"], 5), M.SM_CODES), ("state 2", seal_planned_bytes(2, 1, 10, 5), M.SM_CODES),
                 ("CLEAR with a mask", seal_planned_bytes(0, 1, 0, 0), M.SM_CODES), ("CLEAR with a not-before time", seal_planned_bytes(0, 0, 0, 7), M.SM_CODES),
                 ("reserved0", seal_planned_bytes(1, 1, 10, 5, r0=1), M.SM_RESERVED), ("reserved1", seal_planned_bytes(1, 1, 10, 5, r1=1), M.SM_RESERVED),
                 ("binding", gold_pln[:15] + bytes([gold_pln[15] ^ 1]), M.SM_BINDING), ("a clean CLEAR record", seal_planned_bytes(0, 0, 0, 0), M.SM_NONE),
                 ("OWED with no clock (not before 0)", seal_planned_bytes(1, 2, 11, 0), M.SM_NONE)]
        for label, b, want in cases:
            check(f"planned-stop record, {label}: defect {want}, C++ equals the model", pln_py(b)[0] == want and pln_cpp(b) == pln_py(b), str((pln_cpp(b), pln_py(b))))
        for label, bts, want in (("mode 2", M.encode_settings(M.seal_settings(M.UrmSettingsV1(2))), M.SM_CODES),
                                 ("reserved byte", M.encode_settings(M.seal_settings(M.UrmSettingsV1(0, (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5)))), M.SM_RESERVED),
                                 ("binding", gold_set[:15] + bytes([gold_set[15] ^ 0x80]), M.SM_BINDING)):
            check(f"settings record, {label}: defect {want}, C++ equals the model", set_py(bts)[0] == want and set_cpp(bts) == set_py(bts))
        check("the inhibit binding is the only defect an inhibit record can have", inh_py(gold_inh[:15] + bytes([gold_inh[15] ^ 1]))[0] == M.SM_BINDING and inh_cpp(gold_inh[:15] + bytes([gold_inh[15] ^ 1])) == inh_py(gold_inh[:15] + bytes([gold_inh[15] ^ 1])))
        full = gold_set
        check("settings mode: FULL only from a readable, defect-free FULL record; a load error, a wrong size, a defective record or PROTECT_ONLY give PROTECT_ONLY",
              [int(cpp.ask(f"SET {hx(full)} {ld}").split()[4]) for ld in (0, 1, 2, 3, 4)] == [1, 0, 0, 0, 0] == [M.settings_mode_from(ld, ms) for ld in (0, 1, 2, 3, 4)]
              and set_cpp(gold_set[:15] + bytes([gold_set[15] ^ 1]))[4] == 0 and set_cpp(M.encode_settings(M.seal_settings(M.UrmSettingsV1(0))))[4] == 0)
        rng = random.Random(20261213)
        bad = []
        pool = [gold_inh, gold_set, gold_pln] + [c[1] for c in cases]
        for n in range(600):
            b = bytearray(rng.choice(pool))
            for _ in range(rng.randrange(1, 4)):
                b[rng.randrange(16)] ^= 1 << rng.randrange(8)
            if rng.random() < 0.5:  # re-seal so the DOMAIN defects are reached
                kind = rng.choice(("i", "s", "p"))
                if kind == "i":
                    b = bytearray(M.encode_inhibit(M.seal_inhibit(M.decode_inhibit(bytes(b)))))
                elif kind == "s":
                    b = bytearray(M.encode_settings(M.seal_settings(M.decode_settings(bytes(b)))))
                else:
                    b = bytearray(M.encode_planned(M.seal_planned(M.decode_planned(bytes(b)))))
            bb = bytes(b)
            if inh_cpp(bb) != inh_py(bb) or set_cpp(bb, n % 5) != set_py(bb, n % 5) or pln_cpp(bb) != pln_py(bb):
                bad.append(hx(bb))
        check("600 random corruptions of the three records: defect, fields, binding and the settings mode equal in C++ and the model", not bad, str(bad[:2]))

        print("[3] the planned stop")

        def pmake_cpp(*a) -> str:
            return cpp.ask("PMAKE " + " ".join(str(int(x)) for x in a))

        def pmake_py(cl, gr, rs, tr, se) -> str:
            return hx(M.encode_planned(M.planned_stop_make(cl, gr, rs, bool(tr), se)))

        ok = []
        for cl, gr, rs, tr, se in ((0b1001, 0b0001, F4R["TARGET_REACHED"], 1, 1797000000), (0b1001, 0b0001, F4R["WINDOW_END"], 0, 1797000000), (0b1001, 0b0001, F4R["TARGET_REACHED"], 1, 0),
                                   (0b1001, 0b0110, F4R["TARGET_REACHED"], 1, 5), (0b0000, 0b1111, F4R["TARGET_REACHED"], 1, 5), (0b1001, 0b1001, F4R["OWNER_STOP"], 1, 5),
                                   (0b111111, 0b101010, F4R["WINDOW_END"], 1, 1797000000)):
            ok.append(pmake_cpp(cl, gr, rs, tr, se) == pmake_py(cl, gr, rs, tr, se))
        check("planned_stop_make: C++ equals the model for 7 directed inputs", all(ok))
        g = M.planned_stop_make(0b1001, 0b0001, F4R["TARGET_REACHED"], True, 1797000000)
        check("the owed mask is only the cleared slots the saved profile ticks (slot 1 of 1 and 4), the not-before time is slot end + 300 s",
              g.state == 1 and g.owed_mask == 0b0001 and g.not_before_epoch == 1797000300 and M.planned_defect(g) == 0)
        check("an untrusted clock records not-before 0 (the uptime bound applies); nothing owed is a CLEAR record; an EMERGENCY reason owes nothing (it sets the latch instead)",
              M.planned_stop_make(0b1001, 0b0001, F4R["WINDOW_END"], False, 1797000000).not_before_epoch == 0 and M.planned_stop_make(0b1000, 0b0001, F4R["TARGET_REACHED"], True, 5).state == 0
              and M.planned_stop_make(0b1001, 0b0001, F4R["OWNER_STOP"], True, 5).state == 0)
        owed = M.encode_planned(g)
        clear = M.encode_planned(M.seal_planned(M.PlannedStopRecordV1()))
        nb = 1797000300
        rows = [(owed, 1, nb - 1, 0, 0, 0), (owed, 1, nb, 0, 1, 0), (owed, 1, nb + 1499, 0, 1, 0), (owed, 1, nb + 1500, 0, 1, 1), (owed, 0, nb + 99999, 1799, 0, 0), (owed, 0, 0, 1800, 1, 1),
                (owed, 0, 0, 0, 0, 0), (clear, 1, nb + 99999, 99999, 0, 0)]
        dres = []
        for b, tr, now, up, want_due, want_over in rows:
            got = [int(x) for x in cpp.ask(f"DUE {hx(b)} {tr} {now} {up}").split()]
            exp = [int(M.baseline_due(M.decode_planned(b), bool(tr), now, up)), int(M.baseline_overdue(M.decode_planned(b), bool(tr), now, up))]
            dres.append(got == exp == [want_due, want_over])
        check("baseline due at the not-before time, overdue 1500 s later (30 minutes after the slot end); with no clock both at 1800 s of uptime; a CLEAR record is never due",
              all(dres), str(dres))

        print("[4] the inhibits")
        cases4 = [("unreadable, Home Assistant present", (0, 0, 1, 1000, 0, 0), 1), ("unreadable, HA lost 599 s", (0, 0, 1, 1000, 1, 599), 1), ("unreadable, HA lost 600 s", (0, 0, 1, 1000, 1, 600), 0),
                  ("none set (until 0), readable", (0, 1, 1, 1000, 0, 0), 0), ("until in the future", (2000, 1, 1, 1000, 0, 0), 1), ("until now (expired), HA present", (1000, 1, 1, 1000, 0, 0), 0),
                  ("expired, HA lost 599 s", (900, 1, 1, 1000, 1, 599), 1), ("expired, HA lost 600 s", (900, 1, 1, 1000, 1, 600), 0), ("clock untrusted, until set, HA present", (900, 1, 0, 1000, 0, 0), 1),
                  ("clock untrusted, until set, HA lost 600 s", (900, 1, 0, 1000, 1, 600), 0), ("clock untrusted, until 0", (0, 1, 0, 1000, 0, 0), 0)]
        for label, (until, readable, trusted, now, lost, lost_s), want in cases4:
            got = int(cpp.ask(f"IACT {until} {readable} {trusted} {now} {lost} {lost_s}"))
            check(f"inhibit {label}: {'ACTIVE' if want else 'inactive'}", got == want == int(M.inhibit_active(until, bool(readable), bool(trusted), now, bool(lost), lost_s)))
        bad = []
        for _ in range(3000):
            a = (rng.choice((0, 0, 500, 1000, 1001, 5000)), rng.randrange(2), rng.randrange(2), rng.choice((0, 1000)), rng.randrange(2), rng.choice((0, 1, 599, 600, 601, 100000)))
            if int(cpp.ask("IACT " + " ".join(str(x) for x in a))) != int(M.inhibit_active(a[0], bool(a[1]), bool(a[2]), a[3], bool(a[4]), a[5])):
                bad.append(a)
        check("3000 random inhibit queries: C++ equals the model", not bad, str(bad[:2]))

        print("[5] the START gate over the whole input space")

        def expected_reason(i: dict) -> int:
            """Independent priority table (written from the contract, not from the header)."""
            if i["latch"]:
                return 90
            if i["other"]:
                return 124
            if i["skip"]:
                return 92
            if i["hold"] or i["cut"]:
                return 93
            if not i["pvalid"]:
                return 94
            if not i["match"]:
                return 95
            if i["sup"] != 1 or not i["stable"] or i["sup"] == 2:
                return 96
            if not i["ct"]:
                return 97
            if i["safe"] == 0:
                return 98
            return 0

        mism = []
        prop = []
        n_ok = 0
        for combo in itertools.product((0, 1), (0, 1), (0, 1), (0, 1), (0, 1), (0, 1), (0, 1), (0, 1, 2, 3), (0, 1), (0, 1), (0, 60)):
            latch, other, skip, hold, cut, pvalid, match, sup, stable, ct, safe = combo
            i = dict(latch=latch, other=other, skip=skip, hold=hold, cut=cut, pvalid=pvalid, match=match, sup=sup, stable=stable, ct=ct, safe=safe)
            got = [int(x) for x in cpp.ask("START " + " ".join(str(x) for x in combo)).split()]
            m = M.start_decide(M.StartIn(*[bool(x) for x in combo[:7]], combo[7], bool(combo[8]), bool(combo[9]), combo[10]))
            if got != list(m) or got[1] != expected_reason(i):
                mism.append((combo, got, m, expected_reason(i)))
            if (skip or hold or cut) and got[1] == 0:
                prop.append(("an inhibit did not refuse", combo))
            if latch and got[1] != 90:
                prop.append(("the latch did not read R_START_RECOVERY_REQUIRED", combo))
            if got[1] == 0:
                n_ok += 1
                if not (not latch and not other and not skip and not hold and not cut and pvalid and match and sup == 1 and stable and ct and safe > 0):
                    prop.append(("a START passed with a condition false", combo))
        check("all 4096 START inputs: C++ equals the model and the independent priority table", not mism, str(mism[:2]))
        check("properties: Skip tonight, Hold battery and Prepare for power cut ALWAYS refuse, the latch reads R_START_RECOVERY_REQUIRED, a START passes only when every condition holds", not prop, str(prop[:2]))
        check("exactly one input combination class passes (every condition true, with and without the stable bit only where SUPERVISED is stable): 1 combination", n_ok == 1, str(n_ok))

        print("[6] the published texts")
        exp_slots = {0: "NONE", 0b001001: "1,4", 0b111111: "1,2,3,4,5,6", 0b100000: "6"}
        check("slot list golden strings", all(cpp.ask(f"SLOTS {m_} 64").split(" S:")[1] == t for m_, t in exp_slots.items()) and all(M.slots_text(m_, 64) == t for m_, t in exp_slots.items()))
        check("start inhibit tokens: NONE, one, several, all ten in the contract's order",
              cpp.ask("TOKS 0 200").split(" S:")[1] == "NONE" and cpp.ask("TOKS 3 200").split(" S:")[1] == "RECOVERY_LATCH,SKIP_TONIGHT"
              and cpp.ask("TOKS 1023 400").split(" S:")[1] == ",".join(M.START_TOKEN_NAMES) and M.start_tokens_text(1023, 400) == ",".join(M.START_TOKEN_NAMES)
              and ",".join(M.START_TOKEN_NAMES) == "RECOVERY_LATCH,SKIP_TONIGHT,HOLD_BATTERY,PREPARE_POWER_CUT,PROFILE_NOT_VALID,PROFILE_MISMATCH,SUPERVISION_NOT_STABLE,CT_UNTRUSTED,OTHER_LEASE,DEADMAN_SUSPECT")
        held_gold = [((1 | 4), R["R_RAISE_NO_HEADROOM"], "r230:NO_HEADROOM;s1src:NO_HEADROOM"), (1 << 5, R["R_RAISE_CT_UNTRUSTED"], "s4src:CT_UNTRUSTED"), (0, 0, "NONE"),
                     ((1 << 8) | (1 << 14), 0, "s1pwr:HELD;s1tgt:HELD"), (2, R["R_UNEXPLAINED_CHANGE"], "r244:UNEXPLAINED")]
        check("held-back list golden strings (register:reason pairs)", all(cpp.ask(f"HELD {m_} {f} 200").split(" S:")[1] == t == M.held_back_text(m_, f, 200) for m_, f, t in held_gold))
        ev = "EV/1;seq=7;up=120;k=F4;r=OWNER_STOP;x=VERIFIED;d=slots_1_4"
        check("event line golden", cpp.ask("EVENT 7 120 F4 OWNER_STOP VERIFIED slots_1_4 200").split(" S:")[1] == ev == M.event_line(7, 120, "F4", "OWNER_STOP", "VERIFIED", "slots_1_4", 200))
        bad = []
        for cap in range(1, 221):
            for cmd, py in (("SLOTS 63 %d" % cap, M.slots_text(63, cap)), ("TOKS 1023 %d" % cap, M.start_tokens_text(1023, cap)), ("HELD 1048575 %d %d" % (R["R_RAISE_NO_HEADROOM"], cap),
                                                                                                M.held_back_text(0xFFFFF, R["R_RAISE_NO_HEADROOM"], cap)),
                            ("EVENT 4000000000 4000000000 URM_TRANSITION PROTECTION_DATA_UNTRUSTED BLOCKED_PROTECT_UNCONFIRMED %s %d" % ("d" * 150, cap),
                             M.event_line(4000000000, 4000000000, "URM_TRANSITION", "PROTECTION_DATA_UNTRUSTED", "BLOCKED_PROTECT_UNCONFIRMED", "d" * 150, cap))):
                got = cpp.ask(cmd)
                n_s, _, txt = got.partition(" S:")
                if txt != py or int(n_s) != len(py) or len(py) > max(0, cap - 1) or not py.isascii() or (cmd.startswith("HELD") and (py.endswith(";") or ";;" in py or len(py) > 199)):
                    bad.append((cmd[:30], cap, txt[:30], py[:30]))
        check("for every capacity 1..220 and the four formatters at their worst case: C++ equals the model, never longer than cap - 1, ASCII, no half item, the held-back list at most 199 characters",
              not bad, str(bad[:3]))
        bad = []
        for _ in range(800):
            mk = rng.getrandbits(20)
            f = rng.choice(list(M.HOLD_REASON_SHORT) + [0, 7, 255])
            cp = rng.randrange(1, 260)
            if cpp.ask(f"HELD {mk} {f} {cp}").partition(" S:")[2] != M.held_back_text(mk, f, cp):
                bad.append((mk, f, cp))
        check("800 random held-back lists: C++ equals the model", not bad, str(bad[:2]))
        cpp.close()

        print("[7] mutation")
        mutants = [
            ("inhibit binding domain", 'constexpr char INHIBIT_BINDING_DOMAIN[] = "ECCO-INHIBIT-v1";', 'constexpr char INHIBIT_BINDING_DOMAIN[] = "ECCO-INHIBIT-v2";'),
            ("bound bytes 12 -> 11", "constexpr size_t SMALL_BOUND_BYTES = 12;", "constexpr size_t SMALL_BOUND_BYTES = 11;"),
            ("binding keeps 24 bits", "return (uint32_t) (h & 0xFFFFFFFFu);", "return (uint32_t) (h & 0x00FFFFFFu);"),
            ("settings reserved ignored", "    if (r.reserved[i] != 0) return SM_RESERVED;\n  }\n  return r.mode", "  }\n  return r.mode"),
            ("settings mode 2 accepted", "return r.mode > MODE_FULL ? (uint8_t) SM_CODES : (uint8_t) SM_NONE;", "return (uint8_t) SM_NONE;"),
            ("FULL from a defective record", "return (load == RL_OK && settings_defect(r) == SM_NONE && r.mode == MODE_FULL) ? (uint8_t) MODE_FULL : (uint8_t) MODE_PROTECT_ONLY;",
             "return (load == RL_OK && r.mode == MODE_FULL) ? (uint8_t) MODE_FULL : (uint8_t) MODE_PROTECT_ONLY;"),
            ("FULL from a failed load", "return (load == RL_OK && settings_defect(r) == SM_NONE && r.mode == MODE_FULL)", "return (settings_defect(r) == SM_NONE && r.mode == MODE_FULL)"),
            ("planned reserved ignored", "  if (r.reserved0 != 0 || r.reserved1 != 0) return SM_RESERVED;", ""),
            ("planned OWED with an emergency reason", "|| !f4_reason_planned(r.reason)) return SM_CODES;", ") return SM_CODES;"),
            ("planned mask above 6 bits", "(r.owed_mask & ~0x3Fu) != 0 ||", ""),
            ("planned CLEAR with a mask", "return (r.owed_mask == 0 && r.reason == F4R_NONE && r.not_before_epoch == 0) ? (uint8_t) SM_NONE : (uint8_t) SM_CODES;", "return SM_NONE;"),
            ("planned owes every cleared slot", "const uint8_t owed = planned_owed_mask(cleared_mask, profile_grid_mask);", "const uint8_t owed = cleared_mask;"),
            ("planned owes for an emergency", "if (owed != 0 && f4_reason_planned(reason)) {", "if (owed != 0) {"),
            ("not-before margin", "(uint32_t) (slot_end_epoch + kBaselineTickMarginS)", "(uint32_t) (slot_end_epoch + 60)"),
            ("not-before with an untrusted clock", "r.not_before_epoch = (clock_trusted && slot_end_epoch != 0)", "r.not_before_epoch = (slot_end_epoch != 0)"),
            ("due without the clock check", "if (r.not_before_epoch != 0 && clock_trusted) return now_epoch >= r.not_before_epoch;", "if (r.not_before_epoch != 0) return now_epoch >= r.not_before_epoch;"),
            ("due one second early", "return now_epoch >= r.not_before_epoch;", "return now_epoch + 1 >= r.not_before_epoch;"),
            ("overdue margin", "(kBaselineOverdueS - kBaselineTickMarginS)", "(kBaselineOverdueS)"),
            ("a CLEAR record can be due", "  if (r.state != PSS_OWED) return false;\n  if (r.not_before_epoch != 0 && clock_trusted) return now_epoch >= r.not_before_epoch;", "  if (r.not_before_epoch != 0 && clock_trusted) return now_epoch >= r.not_before_epoch;"),
            ("unreadable inhibit never blocks", "  if (!readable) return within_window;", "  if (!readable) return false;"),
            ("an untrusted clock never blocks", "  if (!clock_trusted) return within_window;", "  if (!clock_trusted) return false;"),
            ("an expired inhibit never lingers", "  return ha_lost && ha_lost_s < kInhibitFailClosedS;\n}", "  return false;\n}"),
            ("fail-closed window 600 -> 60", "constexpr uint32_t kInhibitFailClosedS = 600;", "constexpr uint32_t kInhibitFailClosedS = 60;"),
            ("until == now still blocks", "  if (until > now_epoch) return true;", "  if (until >= now_epoch) return true;"),
            ("the latch is not first", "  if (t & ST_RECOVERY_LATCH) o.reason = R_START_RECOVERY_REQUIRED;\n  else if (t & ST_OTHER_LEASE)", "  if (t & ST_OTHER_LEASE) o.reason = R_START_OTHER_LATCH;\n  else if (t & ST_RECOVERY_LATCH)"),
            ("Skip tonight does not refuse", "  else if (t & ST_SKIP_TONIGHT) o.reason = R_START_SKIP_TONIGHT;\n", ""),
            ("Hold battery does not refuse", "(t & (ST_HOLD_BATTERY | ST_PREPARE_POWER_CUT))", "(t & (ST_PREPARE_POWER_CUT))"),
            ("a mismatch is checked without a valid profile", "  if (!s.profile_valid) t |= ST_PROFILE_NOT_VALID;\n  else if (!s.live_match) t |= ST_PROFILE_MISMATCH;", "  if (!s.profile_valid) t |= ST_PROFILE_NOT_VALID;\n  if (!s.live_match) t |= ST_PROFILE_MISMATCH;"),
            ("SUSPECT is stable", "  else if (s.supervision != SUP_SUPERVISED || !s.supervision_stable) t |= ST_SUPERVISION_NOT_STABLE;", "  else if (s.supervision != SUP_SUPERVISED) t |= ST_SUPERVISION_NOT_STABLE;"),
            ("no headroom passes", "  else if (s.safe_start_a == 0) o.reason = R_START_NO_HEADROOM;", ""),
            ("an untrusted CT passes", "  if (!s.ct_trusted) t |= ST_CT_UNTRUSTED;", ""),
            ("slot list separator", '      if (any) t.add(",");\n      t.add_uint((uint32_t) (i + 1));', '      if (any) t.add(";");\n      t.add_uint((uint32_t) (i + 1));'),
            ("an empty held-back list", "  if (!any) t.add(\"NONE\");\n  return t.n;\n}\n\n// FW-086", "  return t.n;\n}\n\n// FW-086"),
            ("held-back cap 200 -> 300", "TextOut t(buf, cap > 200 ? 200 : cap);\n  const char *why", "TextOut t(buf, cap > 300 ? 300 : cap);\n  const char *why"),
            ("a half item is kept", "    t.n = save;\n    t.p[t.n] = '\\0';\n    return false;", "    return false;"),
            ("the event detail is not cut", "const size_t take = len < room ? len : room;", "const size_t take = len;"),
            ("reason short name", 'case R_RAISE_NO_HEADROOM: return "NO_HEADROOM";', 'case R_RAISE_NO_HEADROOM: return "HEADROOM";'),
        ]
        survivors = []
        # a fixed probe set covering every command
        probes = [f"INH {hx(gold_inh)}", f"SET {hx(gold_set)} 0", f"SET {hx(gold_set)} 3", f"SET {hx(M.encode_settings(M.seal_settings(M.UrmSettingsV1(2))))} 0",
                  f"SET {hx(M.encode_settings(M.seal_settings(M.UrmSettingsV1(0, (0,) * 10 + (3,)))))} 0", f"SET {hx(gold_set[:15] + bytes([gold_set[15] ^ 1]))} 0"] + [f"PLN {hx(c[1])}" for c in cases] + [
            f"PLN {hx(gold_pln)}", "PMAKE 9 1 10 1 1797000000", "PMAKE 9 1 11 0 1797000000", "PMAKE 9 9 6 1 5", "PMAKE 8 1 10 1 5", "PMAKE 9 1 10 1 0", "PMAKE 63 42 11 1 1797000000"]
        probes += [f"DUE {hx(b)} {tr} {now} {up}" for b, tr, now, up, _, _ in rows] + [f"DUE {hx(owed)} 0 {nb} 1799", f"DUE {hx(owed)} 1 {nb + 1499} 0", f"DUE {hx(owed)} 1 {nb + 1500} 0"]
        probes += ["IACT " + " ".join(str(x) for x in a) for _, a, _ in cases4]
        probes += ["IACT 1000 1 1 1000 0 0", "IACT 1001 1 1 1000 0 0", "IACT 999 1 1 1000 1 599"]
        rng2 = random.Random(5)
        for _ in range(250):
            probes.append("START " + " ".join(str(rng2.choice(o)) for o in ((0, 1),) * 7 + ((0, 1, 2, 3),) + ((0, 1),) * 2 + ((0, 60),)))
        probes += ["START " + " ".join(str(x) for x in c) for c in ((0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 60), (0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0), (0, 0, 0, 0, 0, 1, 1, 2, 1, 1, 60), (0, 0, 0, 0, 0, 1, 1, 1, 0, 1, 60),
                                                                          (0, 0, 0, 0, 0, 1, 0, 1, 1, 1, 60), (0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 60), (0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 60), (1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0))]
        for cap in (1, 2, 3, 5, 9, 17, 30, 64, 200, 210, 250):
            probes += [f"HELD 1048575 0 {cap}", f"SLOTS 63 {cap}", f"SLOTS 0 {cap}", f"TOKS 1023 {cap}", f"TOKS 0 {cap}", f"HELD 1048575 99 {cap}", f"HELD 1 99 {cap}", f"HELD 0 99 {cap}", f"HELD 5 100 {cap}",
                       f"EVENT 7 120 F4 OWNER_STOP VERIFIED {'x' * 190} {cap}", f"EVENT 7 120 F4 OWNER_STOP VERIFIED slots {cap}"]
        for code in list(M.HOLD_REASON_SHORT) + [1]:
            probes.append(f"HELD 4 {code} 200")
        want = []
        for pr in probes:
            want.append(None)
        base = H.Interactive(exe)
        want = [base.ask(pr) for pr in probes]
        base.close()
        for i, (desc, old, new) in enumerate(mutants):
            inc = H.private_copy(tmp, f"mut{i}")
            if not H.mutate(inc, "ecco_r1_small.h", old, new):
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            mexe = tmp / f"mut{i}.exe"
            r = H.build(cxx, HERE / "r1_small_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue
            mc = H.Interactive(mexe)
            killed = False
            try:
                for pr, w in zip(probes, want):
                    if mc.ask(pr) != w:
                        killed = True
                        break
            except Exception:  # noqa: BLE001
                killed = True
            mc.close()
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(mutants)} single-line mutants is killed by the compiler or by a probe whose answer the unmutated header gave (those answers equal the model's, checked above)",
              not survivors, "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("the small records, the START gate, the planned-stop timing and the texts: the C++ header, the model and the contract agree")


if __name__ == "__main__":
    main()
