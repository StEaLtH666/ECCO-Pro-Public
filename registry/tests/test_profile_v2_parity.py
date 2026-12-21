#!/usr/bin/env python3
"""R1 D3, T-004: Profile V2 and Recovery Record V2 byte layouts: the C++ header and the Python mirror agree, byte for byte.

Header firmware/include/ecco_urm_records.h, mirror registry/fallback_profile_v2.py, layouts from registry/ecco_entity_contract.json (an independent third source),
interactive host harness registry/tests/records_harness.cpp.

  [1] the header compiles under three standards with -Werror, the harness builds;
  [2] the layouts: a golden profile and a golden recovery record are assembled from the CONTRACT's offset tables (not from the mirror), and the mirror's bytes
      and the C++ round trip equal them; the bindings equal an FNV-1a-64 computed here independently over the contract's domain strings;
  [3] every profile defect in precedence order (magic, schema, size, binding, reserved, flags, generation, domain) and every domain bound, C++ equals mirror;
      the owner's TOU decision: targets 0..100 are all valid (no minimum), reg230 120..185 in steps of 5 only, powers 500..8000, source words 0 or 1;
  [4] every recovery defect and the published state of every (state, result) the contract maps; the latch fails CLOSED for every load result that is not a
      proven absence; the CLEAR record carries only the two counters;
  [5] 600 random byte corruptions of sealed records: defect, class, published state, latch and recomputed binding identical in C++ and the mirror, round trip lossless;
  [6] the new preference keys are pinned, distinct, and collide with no existing tag, retired tag or FB-A prospective tag; the helper replicas equal the FB-A mirror;
  [7] MUTATION: single-line mutants of the header are each killed.

Writes only below the temporary directory. No hardware, no network.
"""

from __future__ import annotations

import random
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import ecco_r1_contract as K  # noqa: E402
import fallback_profile as FB  # noqa: E402  (the FB-A mirror: V1)
import fallback_profile_v2 as P  # noqa: E402

CHK = H.Checker()
check = CHK.check
CONTRACT = K.load_contract()
RE, RR, RS, PS = P.RE, P.RR, P.RS, P.PS


def fnv1a64_indep(data: bytes) -> int:
    h = 0xCBF29CE484222325
    for byte in data:
        h ^= byte
        h = (h * 0x100000001B3) % (1 << 64)
    return h


def build_from_layout(layout: list, values: dict) -> bytes:
    """Assemble bytes from the contract's (offset, size, name, note) rows and a name -> int | list mapping. Arrays split size evenly; reserved is bytes."""
    total = max(o + s for o, s, _, _ in layout)
    buf = bytearray(total)
    for off, size, name, _ in layout:
        v = values.get(name, 0 if name != "reserved" else [0] * size)
        if isinstance(v, list):
            width = size // len(v)
            for i, x in enumerate(v):
                buf[off + i * width: off + (i + 1) * width] = int(x).to_bytes(width, "little")
        else:
            buf[off: off + size] = int(v).to_bytes(size, "little")
    return bytes(buf)


def layout_rows(key: str) -> list:
    rows = []
    for r in CONTRACT[key]:
        rows.append((int(r[0]), int(r[1]), r[2], r[3]))
    return rows


def hexb(b: bytes) -> str:
    return b.hex()


def golden_profile_values() -> dict:
    return {"magic": 0x45434650, "schema": 2, "size": 112, "generation": 3, "captured_epoch": 1797000000, "flags": 0, "reg244": 2,
            "reg256_261": [3000, 3000, 3000, 3000, 3000, 3000], "reg268_273": [100, 5, 0, 5, 5, 5], "reg274_279": [1, 0, 0, 1, 0, 0], "reg232": 1, "reg243": 0, "reg248": 1,
            "reg250_255": [30, 530, 1130, 1430, 1830, 2230], "reg230": 185, "reg245": 8000, "reg247": 1, "reg210": 185, "reg211": 185, "save_nonce": 0xA1B2C3D4,
            "reserved": [0] * 16}


def golden_profile_bytes() -> bytes:
    body = build_from_layout(layout_rows("profile_v2_layout"), golden_profile_values())
    binding = fnv1a64_indep(b"ECCO-FALLBACK-PROFILE-v2" + body[:104])
    return body[:104] + binding.to_bytes(8, "little")


def golden_recovery_values() -> dict:
    return {"magic": 0x45434642, "schema": 2, "size": 128, "state": RS["LATCHED_COMPLETE"], "reason": RR["SUPERVISION_LOST"], "result": RE["PROTECTED_COMPLETE"],
            "flags": 0x08 | 0x02 | 0x01, "event_seq": 4, "event_epoch": 1797003600, "profile_generation": 3, "apply_attempts": 0, "verify_mismatches": 0, "from_244": 2,
            "from_256_261": [3000] * 6, "from_268_279": [100, 5, 0, 5, 5, 5, 1, 0, 0, 1, 0, 0], "profile_binding": 0x1122334455667788, "from_230": 120, "from_232": 1,
            "f4_slots": 0b1001, "feature_mask": 1, "last_step": 0, "fault_code": 0, "held_back_mask": 0, "latched_ceiling_w": 11000, "unexplained_changes": 2,
            "last_step_reg": 0, "last_step_readback": 0, "mode_at_event": 0, "reserved": [0] * 3}


def golden_recovery_bytes() -> bytes:
    vals = golden_recovery_values()
    rows = layout_rows("recovery_v2_layout")
    # the contract table lists two rows named "reserved" (3 bytes at 93, 24 bytes at 96): fill both with zeros
    body = bytearray(build_from_layout(rows, {k: v for k, v in vals.items() if k != "reserved"}))
    binding = fnv1a64_indep(b"ECCO-FAILBACK-STATE-v2" + bytes(body[:120]))
    body[120:128] = binding.to_bytes(8, "little")
    return bytes(body)


def pdec(cpp: H.Interactive, b: bytes) -> list:
    r = cpp.ask("PDEC " + hexb(b)).split()
    return [int(r[0]), int(r[1]), int(r[2]), r[3], int(r[4])]


def rdec(cpp: H.Interactive, b: bytes) -> list:
    r = cpp.ask("RDEC " + hexb(b)).split()
    return [int(r[0]), int(r[1]), int(r[2]), int(r[3]), r[4], int(r[5])]


def py_p(b: bytes) -> list:
    p = P.decode_profile_v2(b)
    return [P.profile_v2_defect(p), P.classify_profile_v2(P.LOAD_OK, p), P.profile_v2_binding(p), hexb(P.encode_profile_v2(p)), P.seal_profile_v2(p).binding]


def py_r(b: bytes) -> list:
    s = P.decode_recovery_v2(b)
    return [P.recovery_v2_defect(s), P.published_state_of(s), int(P.recovery_latch_from(P.LOAD_OK, s)), P.recovery_v2_binding(s), hexb(P.encode_recovery_v2(s)),
            P.seal_recovery_v2(s).binding]


def reseal_p(p: P.FallbackProfileV2) -> bytes:
    return P.encode_profile_v2(P.seal_profile_v2(p))


def reseal_r(s: P.RecoveryRecordV2) -> bytes:
    return P.encode_recovery_v2(P.seal_recovery_v2(s))


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("r1rec_")
    try:
        print("[1] the header compiles")
        for std in ("gnu++17", "c++17", "gnu++20"):
            r = H.syntax_only(cxx, "ecco_urm_records.h", H.INCLUDE, std, tmp)
            check(f"ecco_urm_records.h compiles twice under -std={std} with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[-500:])
        exe = tmp / "rec.exe"
        r = H.build(cxx, HERE / "records_harness.cpp", [H.INCLUDE], exe)
        check("the host harness builds with -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[-600:])
        if r.returncode != 0:
            return
        cpp = H.Interactive(exe)

        print("[2] the layouts follow the contract's offset tables")
        gp = golden_profile_bytes()
        check("the golden profile is 112 bytes and the contract table ends at offset 112", len(gp) == 112 and layout_rows("profile_v2_layout")[-1][:2] == (104, 8))
        mirror_gp = P.encode_profile_v2(P.seal_profile_v2(P.decode_profile_v2(gp)))
        check("mirror: decode then seal then encode of the contract-built golden bytes reproduces them exactly (layout and binding)", mirror_gp == gp)
        res = pdec(cpp, gp)
        check("C++: the golden profile is clean (defect 0), VALID (class 5), its recomputed binding equals the stored one and the round trip is lossless",
              res[0] == 0 and res[1] == 5 and res[3] == hexb(gp) and res[2] == int.from_bytes(gp[104:], "little") == res[4], str(res))
        pv = P.decode_profile_v2(gp)
        check("the golden profile keeps the owner's values AS SAVED: targets 100,5,0,5,5,5 (a deliberate 0 % is a valid target), sources 1,0,0,1,0,0, 230 = 185",
              pv.reg268_273 == [100, 5, 0, 5, 5, 5] and pv.reg274_279 == [1, 0, 0, 1, 0, 0] and pv.reg230 == 185)
        gr = golden_recovery_bytes()
        check("the golden recovery record is 128 bytes and the contract table ends at offset 128", len(gr) == 128 and layout_rows("recovery_v2_layout")[-1][:2] == (120, 8))
        mirror_gr = P.encode_recovery_v2(P.seal_recovery_v2(P.decode_recovery_v2(gr)))
        check("mirror: the contract-built golden recovery record round-trips exactly (layout and binding)", mirror_gr == gr)
        res = rdec(cpp, gr)
        check("C++: the golden recovery record is clean, published PROTECTED (3), latched, binding equal, round trip lossless",
              res[0] == 0 and res[1] == PS["PROTECTED"] and res[2] == 1 and res[4] == hexb(gr) and res[3] == int.from_bytes(gr[120:], "little") == res[5], str(res))
        check("the CLEAR record is identical in C++ and the mirror and carries only the two counters",
              cpp.ask("CLEAR 7 3") == hexb(P.encode_recovery_v2(P.recovery_v2_clear_record(7, 3))) and not any(
                  getattr(P.recovery_v2_clear_record(7, 3), f) for f in ("reason", "result", "flags", "event_epoch", "profile_generation", "f4_slots", "feature_mask", "latched_ceiling_w")))
        check("the contract fixes the sizes: 112 bytes, 128 bytes, FNV-1a-64 domains of 24 and 22 characters",
              P.PROFILE_V2_SIZE == 112 and P.RECOVERY_V2_SIZE == 128 and len(P.PROFILE_V2_BINDING_DOMAIN) == 24 and len(P.RECOVERY_V2_BINDING_DOMAIN) == 22)

        print("[3] the profile: every defect, every bound")
        base = P.decode_profile_v2(gp)

        def vary(name: str, change) -> tuple[str, bytes, int]:
            p = P.decode_profile_v2(gp)
            change(p)
            return name, reseal_p(p), 0

        cases: list[tuple[str, bytes, int]] = []
        d = P.decode_profile_v2(gp)
        d.magic ^= 1
        cases.append(("magic", reseal_p(d), P.PV2_DEFECT_MAGIC))
        d = P.decode_profile_v2(gp)
        d.schema = 1
        cases.append(("schema 1 under the v2 tag (a corruption, never a migration)", reseal_p(d), P.PV2_DEFECT_SCHEMA))
        d = P.decode_profile_v2(gp)
        d.size = 96
        cases.append(("size", reseal_p(d), P.PV2_DEFECT_SIZE))
        cases.append(("binding", gp[:104] + bytes([gp[104] ^ 1]) + gp[105:], P.PV2_DEFECT_BINDING))
        d = P.decode_profile_v2(gp)
        d.reserved[5] = 1
        cases.append(("reserved byte", reseal_p(d), P.PV2_DEFECT_RESERVED))
        d = P.decode_profile_v2(gp)
        d.flags = 0x0002
        cases.append(("unknown flag", reseal_p(d), P.PV2_DEFECT_FLAGS))
        d = P.decode_profile_v2(gp)
        d.generation = 0
        cases.append(("generation 0", reseal_p(d), P.PV2_DEFECT_GENERATION))
        for label, field, idx, val in (("reg244 not 2", "reg244", None, 0), ("power 499", "reg256_261", 2, 499), ("power 8001", "reg256_261", 0, 8001), ("target 101", "reg268_273", 3, 101),
                                       ("source word 2 (generator bit)", "reg274_279", 1, 2), ("source word 3", "reg274_279", 1, 3), ("source word 0x8000", "reg274_279", 5, 0x8000),
                                       ("reg230 110 below the range", "reg230", None, 110), ("reg230 190 above the range", "reg230", None, 190), ("reg230 not a multiple of 5 (121)", "reg230", None, 121),
                                       ("reg230 0", "reg230", None, 0)):
            d = P.decode_profile_v2(gp)
            if idx is None:
                setattr(d, field, val)
            else:
                getattr(d, field)[idx] = val
            cases.append((label, reseal_p(d), P.PV2_DEFECT_DOMAIN))
        for label, bts, want in cases:
            c, m = pdec(cpp, bts), py_p(bts)
            check(f"profile defect {label}: mirror {want}, C++ equal", m[0] == want and c == m, f"cpp {c[:2]} mirror {m[:2]}")
        valid_variants = []
        for label, field, idx, val in (("target 0 (no minimum)", "reg268_273", 0, 0), ("target 5 (the default, never enforced)", "reg268_273", 2, 5), ("target 100", "reg268_273", 5, 100),
                                       ("power 500", "reg256_261", 0, 500), ("power 8000", "reg256_261", 1, 8000), ("source 0", "reg274_279", 0, 0), ("reg230 120", "reg230", None, 120),
                                       ("reg230 185", "reg230", None, 185), ("reg230 150", "reg230", None, 150)):
            d = P.decode_profile_v2(gp)
            if idx is None:
                setattr(d, field, val)
            else:
                getattr(d, field)[idx] = val
            valid_variants.append((label, reseal_p(d)))
        for label, bts in valid_variants:
            c, m = pdec(cpp, bts), py_p(bts)
            check(f"profile bound accepted: {label}", m[0] == 0 and m[1] == 5 and c == m, f"cpp {c[:2]} mirror {m[:2]}")
        d = P.decode_profile_v2(gp)
        d.flags = 1
        inv = reseal_p(d)
        check("an INVALIDATED profile classifies INVALIDATED (4) in both", pdec(cpp, inv)[1] == 4 == py_p(inv)[1])
        for load, want in ((1, 1), (2, 2), (3, 0), (4, 0), (7, 0)):
            r = cpp.ask(f"PLOAD {load} " + hexb(gp))
            check(f"profile load result {load}: class {want} (ABSENT -> NOT_CAPTURED, WRONG_SIZE -> CORRUPT, anything else unreadable)",
                  int(r) == want == P.classify_profile_v2(load, P.decode_profile_v2(gp)) or (load == 7 and int(r) == 0))
        check("the helper replicas equal the FB-A mirror: load results, profile classes, FNV constants and the key function",
              (P.LOAD_OK, P.LOAD_ABSENT, P.LOAD_WRONG_SIZE, P.LOAD_READ_ERROR, P.LOAD_STORAGE_UNAVAILABLE) == (FB.LOAD_OK, FB.LOAD_ABSENT, FB.LOAD_WRONG_SIZE, FB.LOAD_READ_ERROR,
                                                                                                         FB.LOAD_STORAGE_UNAVAILABLE)
              and P.FNV1A64_OFFSET == FB.FNV1A64_OFFSET_BASIS and P.FNV1A64_PRIME == FB.FNV1A64_PRIME and P.tag_key_fnv1_32("ecco_fallback_profile_v1") == 0x5FEE6196)

        print("[4] the recovery record: defects, published state, latch")
        rc = P.decode_recovery_v2(gr)
        rcases: list[tuple[str, bytes, int]] = []
        for label, change, want in (
            ("magic", lambda s: setattr(s, "magic", s.magic ^ 1), P.RV2_DEFECT_MAGIC), ("schema 1", lambda s: setattr(s, "schema", 1), P.RV2_DEFECT_SCHEMA),
            ("size", lambda s: setattr(s, "size", 80), P.RV2_DEFECT_SIZE), ("reserved0", lambda s: s.reserved0.__setitem__(1, 7), P.RV2_DEFECT_RESERVED),
            ("reserved1", lambda s: s.reserved1.__setitem__(20, 1), P.RV2_DEFECT_RESERVED), ("state 5", lambda s: setattr(s, "state", 5), P.RV2_DEFECT_CODES),
            ("reason 13", lambda s: setattr(s, "reason", 13), P.RV2_DEFECT_CODES), ("result 21", lambda s: setattr(s, "result", 21), P.RV2_DEFECT_CODES),
            ("mode 2", lambda s: setattr(s, "mode_at_event", 2), P.RV2_DEFECT_CODES), ("unknown flag 0x20", lambda s: setattr(s, "flags", s.flags | 0x20), P.RV2_DEFECT_CODES),
            ("feature mask bit 5", lambda s: setattr(s, "feature_mask", 0x20), P.RV2_DEFECT_CODES), ("f4 slots slot 7", lambda s: setattr(s, "f4_slots", 0x40), P.RV2_DEFECT_CODES),
            ("held-back bit 20", lambda s: setattr(s, "held_back_mask", 1 << 20), P.RV2_DEFECT_CODES),
            # supply limit (21 Dec 2026): the record's domain check has only an UPPER bound, the compile-time hard ENVELOPE (19,000 W), shared with the contract header. The 11 kW limit at the factory 63 A
            # does NOT rest on this check: the live cap bounds what is WRITTEN (ceiling_fact_w / ceiling_in_force_w, tested in the runtime harness), and the record check only has to keep a record that
            # was written under a raised supply limit readable. The file text of ecco_urm_records.h is unchanged; the domain check widens to the envelope through the shared constant.
            ("latched ceiling 11001 is inside the envelope (not a defect: a record written under a raised limit stays readable)", lambda s: setattr(s, "latched_ceiling_w", 11001), P.RV2_DEFECT_NONE),
            ("latched ceiling 11000 (the factory cap)", lambda s: setattr(s, "latched_ceiling_w", 11000), P.RV2_DEFECT_NONE),
            ("latched ceiling 18999 (inside the envelope)", lambda s: setattr(s, "latched_ceiling_w", 18999), P.RV2_DEFECT_NONE),
            ("latched ceiling 19000 (exactly the envelope)", lambda s: setattr(s, "latched_ceiling_w", 19000), P.RV2_DEFECT_NONE),
            ("latched ceiling 19001 (above the envelope)", lambda s: setattr(s, "latched_ceiling_w", 19001), P.RV2_DEFECT_DOMAIN),
            ("latched ceiling 65535 (the largest the field holds)", lambda s: setattr(s, "latched_ceiling_w", 65535), P.RV2_DEFECT_DOMAIN),
            ("profile bound without a generation", lambda s: setattr(s, "profile_generation", 0), P.RV2_DEFECT_INVARIANT),
            ("LATCHED_COMPLETE with result NONE", lambda s: setattr(s, "result", 0), P.RV2_DEFECT_INVARIANT),
            ("LATCHED_COMPLETE with a BLOCKED result", lambda s: setattr(s, "result", RE["BLOCKED_CONTEXT_MISMATCH"]), P.RV2_DEFECT_INVARIANT),
            ("a reason of NONE outside CLEAR", lambda s: setattr(s, "reason", 0), P.RV2_DEFECT_INVARIANT),
            ("FROM stored without the apply_committed flag", lambda s: (setattr(s, "flags", 0x08), setattr(s, "from_244", 2)), P.RV2_DEFECT_INVARIANT),
            ("FROM out of domain (power 100) with the flag", lambda s: (setattr(s, "flags", s.flags | 0x02), s.from_256_261.__setitem__(0, 100)), P.RV2_DEFECT_INVARIANT),
        ):
            s = P.decode_recovery_v2(gr)
            change(s)
            rcases.append((label, reseal_r(s), want))
        rcases.append(("binding", gr[:120] + bytes([gr[120] ^ 1]) + gr[121:], P.RV2_DEFECT_BINDING))
        for label, bts, want in rcases:
            c, m = rdec(cpp, bts), py_r(bts)
            check(f"recovery defect {label}: mirror {want}, C++ equal", m[0] == want and c == m, f"cpp {c[:3]} mirror {m[:3]}")

        def rec(state, result, reason="SUPERVISION_LOST", committed=False, **kw) -> bytes:
            s = P.RecoveryRecordV2(magic=P.RECOVERY_V2_MAGIC, schema=2, size=128, state=RS[state], reason=RR[reason], result=RE[result], event_seq=5, event_epoch=1,
                                   profile_generation=3, profile_binding=0xABCDEF, mode_at_event=0, latched_ceiling_w=11000)
            if committed:
                s.flags |= 0x02
                s.from_244 = 2
                s.from_256_261 = [3000] * 6
                s.from_268_279 = [5] * 6 + [0] * 6
            for k, v in kw.items():
                setattr(s, k, v)
            return reseal_r(s)

        table = [
            ("PREEMPT_REQUIRED", "NONE", PS["PROTECTING"], False), ("APPLY_IN_PROGRESS", "NONE", PS["RESTORING"], True),
            ("LATCHED_COMPLETE", "PROTECTED_COMPLETE", PS["PROTECTED"], False), ("LATCHED_COMPLETE", "PREEMPTED_ONLY", PS["PROTECTED"], False),
            ("LATCHED_COMPLETE", "PREEMPTED_NO_PROFILE", PS["PROTECTED"], False), ("LATCHED_COMPLETE", "APPLIED_VERIFIED", PS["RECOVERED"], True),
            ("LATCHED_COMPLETE", "ALREADY_AT_PROFILE", PS["RECOVERED"], False), ("LATCHED_COMPLETE", "PROTECTED_PARTIAL", PS["PROTECTIVE_HOLD"], False),
            ("LATCHED_COMPLETE", "PROTECTED_ONLY_BLOCKED_RAISE", PS["PROTECTIVE_HOLD"], False),
        ] + [("BLOCKED", n, PS["PROTECTIVE_HOLD"], False) for n in ("BLOCKED_LEASE_RESTORE_LOCKED", "BLOCKED_MARKER_DIVERGENCE", "BLOCKED_PROFILE_UNAVAILABLE", "BLOCKED_CONTEXT_MISMATCH",
                                                                    "BLOCKED_LIVE_OUT_OF_DOMAIN", "BLOCKED_SITE_CEILING", "BLOCKED_APPLY_FAILED", "BLOCKED_HEADROOM", "BLOCKED_CT",
                                                                    "BLOCKED_PROTECT_UNCONFIRMED", "BLOCKED_DUAL_OBLIGATION", "DURABLE_LOST")]
        bad = []
        for state, result, want, committed in table:
            b = rec(state, result, committed=committed)
            c, m = rdec(cpp, b), py_r(b)
            if c != m or m[0] != 0 or m[1] != want or m[2] != 1:
                bad.append((state, result, m[:3], c[:3]))
        check(f"published state and latch of {len(table)} (state, result) pairs equal the contract's mapping (9.2) in C++ and the mirror; every non-CLEAR record is a latch", not bad, str(bad[:2]))
        clear = P.encode_recovery_v2(P.recovery_v2_clear_record(9, 0))
        # defects the table above cannot reach: a CLEAR state that carries episode data, an APPLY_IN_PROGRESS record that never committed, a source word 2 in FROM
        clear_with_reason = P.decode_recovery_v2(clear)
        clear_with_reason.reason = RR["SUPERVISION_LOST"]
        extra_cases = [
            ("a CLEAR record that carries a reason", reseal_r(clear_with_reason), P.RV2_DEFECT_INVARIANT),
            ("APPLY_IN_PROGRESS that never committed", rec("APPLY_IN_PROGRESS", "NONE", committed=False), P.RV2_DEFECT_INVARIANT),
            ("a source word 2 in FROM", rec("APPLY_IN_PROGRESS", "NONE", committed=True, from_268_279=[5] * 6 + [2, 0, 0, 0, 0, 0]), P.RV2_DEFECT_INVARIANT),
        ]
        for label, bts, want in extra_cases:
            c, m = rdec(cpp, bts), py_r(bts)
            check(f"recovery defect {label}: mirror {want}, defective record latches and is PROTECTIVE_HOLD, C++ equal", m[0] == want and c == m and m[2] == 1 and m[1] == PS["PROTECTIVE_HOLD"],
                  f"cpp {c[:3]} mirror {m[:3]}")
        rcases.extend(extra_cases)
        check("the CLEAR record: published NONE, defect 0, not a latch", rdec(cpp, clear)[:3] == [0, PS["NONE"], 0] == py_r(clear)[:3])
        check("a defective record is PROTECTIVE_HOLD and a latch (fail closed)", rdec(cpp, rcases[0][1])[1:3] == [PS["PROTECTIVE_HOLD"], 1])
        for load in (1, 2, 3, 4):
            r = cpp.ask(f"RLOAD {load} " + hexb(clear)).split()
            want = 0 if load == 1 else 1
            check(f"load result {load} with a CLEAR image: latch {want} (only a PROVEN absence is no latch; an unreadable store or a wrong size fails closed)",
                  int(r[0]) == want == int(P.recovery_latch_from(load, P.decode_recovery_v2(clear))))

        print("[5] 600 random corruptions of sealed records")
        rng = random.Random(20261212)
        pool = [gp, inv] + [b for _, b in valid_variants] + [b for _, b, _ in cases]
        rpool = [gr, clear] + [rec(s, r, committed=c) for s, r, _, c in table] + [b for _, b, _ in rcases]
        bad_p, bad_r = [], []
        for _ in range(300):
            b = bytearray(rng.choice(pool))
            for _ in range(rng.randrange(1, 4)):
                b[rng.randrange(112)] ^= 1 << rng.randrange(8)
            if rng.random() < 0.5:
                b = bytearray(reseal_p(P.decode_profile_v2(bytes(b))))
            if pdec(cpp, bytes(b)) != py_p(bytes(b)):
                bad_p.append(hexb(bytes(b))[:40])
        for _ in range(300):
            b = bytearray(rng.choice(rpool))
            for _ in range(rng.randrange(1, 4)):
                b[rng.randrange(128)] ^= 1 << rng.randrange(8)
            if rng.random() < 0.5:
                b = bytearray(reseal_r(P.decode_recovery_v2(bytes(b))))
            if rdec(cpp, bytes(b)) != py_r(bytes(b)):
                bad_r.append(hexb(bytes(b))[:40])
        check("300 random profile corruptions: defect, class, binding and lossless round trip identical in C++ and the mirror", not bad_p, str(bad_p[:2]))
        check("300 random recovery corruptions: defect, published state, latch, binding and lossless round trip identical in C++ and the mirror", not bad_r, str(bad_r[:2]))

        print("[6] preference keys")
        pinned = {"ecco_fallback_profile_v2": 0x5FEE6195, "ecco_failback_provision_v2": 0x3BA3DF62, "ecco_failback_state_v2": 0x808485C0, "ecco_recovery_ring_v2": 0xCB3DF36F,
                  "ecco_gentle_lease_v2": 0x74181BCD, "ecco_inhibit_v1": 0xBEE41091, "ecco_urm_settings_v1": 0xA06D0BA8, "ecco_planned_stop_v1": 0xA4894ABD}
        check("the eight new tags have the pinned FNV-1 32-bit preference keys in the mirror and in C++",
              all(P.tag_key_fnv1_32(t) == k and int(cpp.ask("KEY " + t)) == k for t, k in pinned.items()) and set(pinned) == set(P.NEW_TAGS))
        text = (H.INCLUDE / "ecco_urm_records.h").read_text(encoding="utf-8")
        check("the pure header declares NO durable tag yet (they are declared with the wiring and the chain entry that accounts for them; the FB-A collision inventory is unchanged)",
              not re.findall(r'"ecco_[a-z0-9_]+_v[0-9]+"', re.sub(r"//[^\n]*", "", text)))
        rt_text = re.sub(r"//[^\n]*", "", (H.INCLUDE / "ecco_r1_runtime.h").read_text(encoding="utf-8"))
        rt_tags = set(re.findall(r'"(ecco_[a-z0-9_]+_v[0-9]+)"', rt_text))
        check("the runtime header (r1fw1, steps D4a, D4j, D4m and D4n) declares exactly the seven tags the firmware glue commits and loads (S-001 the profile V2 sidecar, S-002, S-003 the recovery ring, S-004 the lease record V2 sidecar, S-005, S-006, S-017); the other one (the profile witness) comes with the wiring that uses it",
              rt_tags == {"ecco_fallback_profile_v2", "ecco_failback_state_v2", "ecco_gentle_lease_v2", "ecco_inhibit_v1", "ecco_recovery_ring_v2", "ecco_urm_settings_v1", "ecco_planned_stop_v1"} and rt_tags <= set(P.NEW_TAGS), str(sorted(rt_tags)))
        check("the entity contract file lists the eight new tags", all(t in str(CONTRACT["schemas"]) for t in ("ecco_fallback_profile_v2", "ecco_failback_state_v2", "ecco_gentle_lease_v2",
                                                                                                          "ecco_inhibit_v1", "ecco_urm_settings_v1", "ecco_planned_stop_v1", "ecco_recovery_ring_v2")))
        existing: dict[str, str] = {}
        for hdr in sorted(H.INCLUDE.glob("*.h")):
            if hdr.name in ("ecco_urm_records.h", "ecco_r1_runtime.h"):  # r1fw1: the runtime header declares seven of the NEW tags (checked above), they are not "existing"
                continue
            for m in re.finditer(r'"(ecco_[a-z0-9_]+_v[0-9]+)"', hdr.read_text(encoding="utf-8")):
                existing[m.group(1)] = hdr.name
        existing_keys = {P.tag_key_fnv1_32(t): t for t in list(existing) + list(FB.PROSPECTIVE_TAGS)}
        clash = [(t, existing_keys[P.tag_key_fnv1_32(t)]) for t in P.NEW_TAGS if P.tag_key_fnv1_32(t) in existing_keys]
        check(f"none of the new tags equals or collides (32-bit key) with any of the {len(existing)} existing, retired or prospective tags", not clash, str(clash))
        check("the eight new keys are mutually distinct", len({P.tag_key_fnv1_32(t) for t in P.NEW_TAGS}) == 8)
        cpp.close()

        print("[7] mutation")
        mutants = [
            ("magic constant", "constexpr uint32_t PROFILE_V2_MAGIC = 0x45434650u;", "constexpr uint32_t PROFILE_V2_MAGIC = 0x45434651u;"),
            ("profile bound bytes 104 -> 103", "constexpr size_t PROFILE_V2_BOUND_BYTES = 104;", "constexpr size_t PROFILE_V2_BOUND_BYTES = 103;"),
            ("recovery bound bytes 120 -> 119", "constexpr size_t RECOVERY_V2_BOUND_BYTES = 120;", "constexpr size_t RECOVERY_V2_BOUND_BYTES = 119;"),
            ("binding domain", 'constexpr char PROFILE_V2_BINDING_DOMAIN[] = "ECCO-FALLBACK-PROFILE-v2";', 'constexpr char PROFILE_V2_BINDING_DOMAIN[] = "ECCO-FALLBACK-PROFILE-v1";'),
            ("normal current minimum 120 -> 100", "constexpr uint16_t kNormalCurrentMinA = 120;", "constexpr uint16_t kNormalCurrentMinA = 100;"),
            ("normal current maximum 185 -> 190", "constexpr uint16_t kNormalCurrentMaxA = 185;", "constexpr uint16_t kNormalCurrentMaxA = 190;"),
            ("multiple of 5 unchecked", "a % 5u == 0u; }", "true; }"),
            ("targets limited to 5 and above", "if (p.reg268_273[i] > kSocMax) return false;", "if (p.reg268_273[i] > kSocMax || p.reg268_273[i] < 5) return false;"),
            ("targets above 100 allowed", "if (p.reg268_273[i] > kSocMax) return false;", ""),
            ("source word 2 allowed", "if (p.reg274_279[i] > 1) return false;", "if (p.reg274_279[i] > 2) return false;"),
            ("power minimum 500 -> 100", "constexpr uint16_t kTouPowerMinW = 500;", "constexpr uint16_t kTouPowerMinW = 100;"),
            ("reg244 not required", "if (p.reg244 != 2 || !normal_current_valid(p.reg230)) return false;", "if (!normal_current_valid(p.reg230)) return false;"),
            ("reserved profile bytes ignored", "    if (p.reserved[i] != 0) return PV2_DEFECT_RESERVED;", ""),
            ("unknown profile flags ignored", "if ((p.flags & (uint16_t) ~PROFILE_V2_KNOWN_FLAGS) != 0) return PV2_DEFECT_FLAGS;", ""),
            ("generation 0 accepted", "if (p.generation == 0) return PV2_DEFECT_GENERATION;", ""),
            ("binding unchecked", "if (p.binding != profile_v2_binding(p)) return PV2_DEFECT_BINDING;", ""),
            ("domain precedes binding is not mutated; recovery binding unchecked", "if (s.binding != recovery_v2_binding(s)) return RV2_DEFECT_BINDING;", ""),
            ("an INVALIDATED profile reads VALID", "return (p.flags & PROFILE_V2_FLAG_INVALIDATED) ? (uint8_t) PC_INVALIDATED : (uint8_t) PC_VALID;", "return (uint8_t) PC_VALID;"),
            ("a wrong-size load is not corrupt", "if (load == RL_WRONG_SIZE) return PC_CORRUPT;", "if (load == RL_WRONG_SIZE) return PC_UNREADABLE;"),
            ("latch: an unreadable store is not a latch", "if (load != RL_OK) return true;       // unreadable or wrong size: fail closed", "if (load != RL_OK) return false;"),
            ("latch: a defective record is not a latch", "return recovery_v2_defect(s) != RV2_DEFECT_NONE || s.state != RS_CLEAR;", "return s.state != RS_CLEAR;"),
            ("latch: absence latches", "if (load == RL_ABSENT) return false;  // proven absent", "if (load == RL_ABSENT) return true;  // proven absent"),
            ("RECOVERED mapped to PROTECTED", "(s.result == RE_APPLIED_VERIFIED || s.result == RE_ALREADY_AT_PROFILE) ? (uint8_t) PS_RECOVERED : (uint8_t) PS_PROTECTED", "(uint8_t) PS_PROTECTED"),
            ("PROTECTED_PARTIAL not a hold", "if (s.result == RE_PROTECTED_PARTIAL || s.result == RE_PROTECTED_ONLY_BLOCKED_RAISE ||", "if (s.result == RE_PROTECTED_ONLY_BLOCKED_RAISE ||"),
            ("a defective record is not a hold", "  if (recovery_v2_defect(s) != RV2_DEFECT_NONE) return PS_PROTECTIVE_HOLD;\n  if (s.result", "  if (s.result"),
            ("latched ceiling above the envelope allowed", "if (s.latched_ceiling_w > kImportCeilingMaxW) return RV2_DEFECT_DOMAIN;", ""),
            ("latched ceiling bound is the 11 kW default, not the envelope", "if (s.latched_ceiling_w > kImportCeilingMaxW) return RV2_DEFECT_DOMAIN;", "if (s.latched_ceiling_w > kImportCeilingDefaultW) return RV2_DEFECT_DOMAIN;"),
            ("latched ceiling bound excludes the envelope itself", "if (s.latched_ceiling_w > kImportCeilingMaxW) return RV2_DEFECT_DOMAIN;", "if (s.latched_ceiling_w >= kImportCeilingMaxW) return RV2_DEFECT_DOMAIN;"),
            ("latched ceiling bound is one watt too wide", "if (s.latched_ceiling_w > kImportCeilingMaxW) return RV2_DEFECT_DOMAIN;", "if (s.latched_ceiling_w > kImportCeilingMaxW + 1) return RV2_DEFECT_DOMAIN;"),
            ("CLEAR may carry a reason", "return s.reason == RR_NONE && s.result == RE_NONE && s.flags == 0", "return s.result == RE_NONE && s.flags == 0"),
            ("APPLY_IN_PROGRESS without the committed flag", "return s.reason != RR_NONE && s.result == RE_NONE && committed;", "return s.reason != RR_NONE && s.result == RE_NONE;"),
            ("FROM zero rule dropped", "if (recovery_v2_from_all_zero(s) == committed) return false;", ""),
            ("a source word 2 allowed in FROM", "if (s.from_268_279[6 + i] > 1) return false;", ""),
            ("recovery reserved ignored", "    if (s.reserved1[i] != 0) return RV2_DEFECT_RESERVED;", ""),
            ("CLEAR record drops event_seq", "s.event_seq = event_seq;\n  s.unexplained_changes = unexplained_changes;", "s.unexplained_changes = unexplained_changes;"),
        ]
        survivors = []
        sample = [gp, inv] + [b for _, b in valid_variants] + [b for _, b, _ in cases]
        rsample = [gr, clear] + [rec(s, r, committed=c) for s, r, _, c in table] + [b for _, b, _ in rcases]
        for i, (desc, old, new) in enumerate(mutants):
            inc = H.private_copy(tmp, f"mut{i}")
            if not H.mutate(inc, "ecco_urm_records.h", old, new):
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            mexe = tmp / f"mut{i}.exe"
            r = H.build(cxx, HERE / "records_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue
            mc = H.Interactive(mexe)
            killed = False
            try:
                killed = any(pdec(mc, b) != py_p(b) for b in sample) or any(rdec(mc, b) != py_r(b) for b in rsample)
                if not killed:
                    for load in (1, 2, 3, 4):
                        if int(mc.ask(f"RLOAD {load} " + hexb(clear)).split()[0]) != int(P.recovery_latch_from(load, P.decode_recovery_v2(clear))):
                            killed = True
                        if int(mc.ask(f"PLOAD {load} " + hexb(gp))) != P.classify_profile_v2(load, P.decode_profile_v2(gp)):
                            killed = True
                    if mc.ask("CLEAR 7 3") != hexb(P.encode_recovery_v2(P.recovery_v2_clear_record(7, 3))):
                        killed = True
            except Exception:  # noqa: BLE001
                killed = True
            mc.close()
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(mutants)} single-line mutants is killed by the compiler or the C++ versus mirror comparison", not survivors, "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("Profile V2 and Recovery Record V2 are byte-for-byte identical in the C++ header, the mirror and the contract's tables")


if __name__ == "__main__":
    main()
