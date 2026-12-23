#!/usr/bin/env python3
"""R1 D4m: LeaseRecordV2 (S-004), the persisted extras of a lease: C++ header and Python model agree.

Header firmware/include/ecco_r1_small.h, model registry/r1_small_model.py, interactive host harness registry/tests/r1_lease_harness.cpp.

  [1] the harness builds with -Wall -Wextra -Wpedantic -Werror (the header itself is compiled under three standards by test_r1_small.py);
  [2] golden bytes assembled HERE with an independent FNV-1a-64 (binding = low 32 bits over the domain string and the first 28 bytes), the layout offsets, every defect,
      600 random corruptions C++ versus model;
  [3] the latched ceiling put back at boot: only from a readable, undamaged, ACTIVE Gentle record of the SAME lease (the original current equals the lease engine's own) while the
      lease engine reports its lease open; never above the LIVE CAP of the supply limit (the default argument is the factory 63 A cap, 11,000 W; a stored latch above the cap is brought
      DOWN to it, not dropped); the RECORD itself may hold a latch up to the hard ENVELOPE (19,000 W; supply limit change of 21 Dec 2026), so a lease latched under a raised limit stays
      readable after the limit was reduced; nothing otherwise (the lease engine's default stands);
  [4] MUTATION: single-line mutants of the header are each killed.

Writes only below the temporary directory. No hardware, no network.
"""

from __future__ import annotations

import random
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import r1_small_model as M  # noqa: E402

CHK = H.Checker()
check = CHK.check

MUTANTS = [
    ("the binding covers 27 bytes only", "constexpr size_t LEASE_V2_BOUND_BYTES = 28;", "constexpr size_t LEASE_V2_BOUND_BYTES = 27;"),
    ("the domain string is wrong", 'constexpr char LEASE_V2_BINDING_DOMAIN[] = "ECCO-LEASE-v2";', 'constexpr char LEASE_V2_BINDING_DOMAIN[] = "ECCO-LEASE-v1";'),
    ("the latched ceiling is stored at offset 16", "  put_le(b, 12, r.latched_ceiling_w, 4);", "  put_le(b, 16, r.latched_ceiling_w, 4);"),
    ("the original current is decoded from the wrong offset", "  r.original_a = (uint16_t) get_le(b, 4, 2);", "  r.original_a = (uint16_t) get_le(b, 6, 2);"),
    ("a damaged binding is accepted", "  if (r.binding != lease_binding(encode_lease(r))) return SM_BINDING;\n  if (r.state == LV2_CLEAR) {", "  if (false) return SM_BINDING;\n  if (r.state == LV2_CLEAR) {"),
    ("a CLEAR record with a ceiling is accepted", "r.changes_used == 0 && r.latched_ceiling_w == 0 && r.bound_s == 0", "r.changes_used == 0 && r.bound_s == 0"),
    ("a CLEAR record with an original is accepted", "r.planned_owed_mask == 0 && r.original_a == 0 && r.staged_floor_a == 0", "r.planned_owed_mask == 0 && r.staged_floor_a == 0"),
    ("a state other than 0 and 1 is accepted", "  if (r.state != LV2_ACTIVE) return SM_CODES;", "  if (false) return SM_CODES;"),
    ("an unknown kind is accepted", "  if (r.kind < LVK_GENTLE || r.kind > LVK_DUMP ||", "  if (false ||"),
    ("an adjusted register other than 230 is accepted", "(r.adjusted_mask & ~1u) != 0 ||", "false ||"),
    ("a planned-owed mask above six slots is accepted", "(r.planned_owed_mask & ~0x3Fu) != 0) return SM_CODES;", "false) return SM_CODES;"),
    ("a ceiling below 3000 W is accepted", "r.latched_ceiling_w < kLeaseCeilingMinW ||", "false ||"),
    ("a ceiling above the 19000 W envelope is accepted", "|| r.latched_ceiling_w > kLeaseCeilingMaxW)) return SM_CODES;", "|| false)) return SM_CODES;"),
    ("the record bound is the 11000 W default, not the envelope", "constexpr uint32_t kLeaseCeilingMaxW = 19000;", "constexpr uint32_t kLeaseCeilingMaxW = 11000;"),
    ("the record bound excludes the envelope itself", "|| r.latched_ceiling_w > kLeaseCeilingMaxW)) return SM_CODES;", "|| r.latched_ceiling_w >= kLeaseCeilingMaxW)) return SM_CODES;"),
    ("the restore ignores the live cap", "  return r.latched_ceiling_w < cap ? r.latched_ceiling_w : cap;", "  return r.latched_ceiling_w;"),
    ("the restore is bounded by the envelope, not the live cap", "  const uint32_t cap = (uint32_t) bounded_cap_w((int32_t) cap_w);\n  return r.latched_ceiling_w < cap", "  const uint32_t cap = (uint32_t) kImportCeilingMaxW;\n  return r.latched_ceiling_w < cap"),
    ("a latch above the cap is dropped instead of brought down to it", "  return r.latched_ceiling_w < cap ? r.latched_ceiling_w : cap;", "  return r.latched_ceiling_w <= cap ? r.latched_ceiling_w : 0u;"),
    ("the restore returns the cap itself instead of the smaller of the latch and the cap", "  return r.latched_ceiling_w < cap ? r.latched_ceiling_w : cap;", "  return cap;"),
    ("the default cap is the envelope, not the factory 63 A cap", "uint16_t original_a, uint32_t cap_w = (uint32_t) kImportCeilingDefaultW) {", "uint16_t original_a, uint32_t cap_w = (uint32_t) kImportCeilingMaxW) {"),
    ("the live cap is not brought into the bounds (a corrupt RAM value passes)", "  const uint32_t cap = (uint32_t) bounded_cap_w((int32_t) cap_w);\n  return r.latched_ceiling_w < cap", "  const uint32_t cap = cap_w;\n  return r.latched_ceiling_w < cap"),
    ("an unreadable load still restores the ceiling", "  if (load != RL_OK || !lease_open ||", "  if (!lease_open ||"),
    ("a closed lease still restores the ceiling", "  if (load != RL_OK || !lease_open ||", "  if (load != RL_OK ||"),
    ("a damaged record still restores the ceiling", "lease_defect(r) != SM_NONE || r.state != LV2_ACTIVE ||", "r.state != LV2_ACTIVE ||"),
    ("a record of another kind restores the ceiling", "r.kind != LVK_GENTLE || r.original_a != original_a", "r.original_a != original_a"),
    ("a record of another lease (another original) restores the ceiling", "r.original_a != original_a || r.latched_ceiling_w == 0) return 0;", "r.latched_ceiling_w == 0) return 0;"),
]


def fnv(data: bytes) -> int:
    h = 0xCBF29CE484222325
    for b in data:
        h ^= b
        h = (h * 0x100000001B3) % (1 << 64)
    return h


def body_of(state, kind, adj, pl, orig, floor, mx, forced, changes, ceil, bound, end, start) -> bytes:
    return struct.pack("<BBBBHHHBBIIII", state, kind, adj, pl, orig, floor, mx, forced, changes, ceil, bound, end, start)


def sealed(*fields) -> bytes:
    b = body_of(*fields)
    return b + struct.pack("<I", fnv(b"ECCO-LEASE-v2" + b) & 0xFFFFFFFF)


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("r1_lease_")
    try:
        print("[1] the harness builds")
        exe = tmp / "r1_lease_harness.exe"
        r = H.build(cxx, HERE / "r1_lease_harness.cpp", [H.INCLUDE], exe)
        check("the host harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:800])
        if r.returncode != 0:
            CHK.finish("r1 lease")
        cpp = H.Interactive(exe)

        def lease_cpp(b: bytes) -> list:
            return [int(x) for x in cpp.ask("LEASE " + b.hex()).split()]

        def lease_py(b: bytes) -> list:
            m = M.decode_lease(b)
            return [M.lease_defect(m), m.state, m.kind, m.adjusted_mask, m.planned_owed_mask, m.original_a, m.staged_floor_a, m.staged_max_a, m.forced_used, m.changes_used,
                    m.latched_ceiling_w, m.bound_s, m.end_epoch, m.start_epoch, m.binding, M.seal_lease(m).binding]

        def rest_cpp(b: bytes, load: int, open_: bool, orig: int, cap: int | None = None) -> int:
            return int(cpp.ask(f"LREST {b.hex()} {load} {int(open_)} {orig}" + ("" if cap is None else f" {cap}")))

        print("[2] the record: golden bytes, defects, random corruption")
        gold = sealed(1, 1, 1, 0b000001, 185, 120, 185, 1, 7, 8000, 21600, 1797010800, 1797000000)
        check("golden: 32 bytes, the independent encoder equals the model and the model decodes the fields", len(gold) == 32 and M.encode_lease(M.decode_lease(gold)) == gold
              and M.lease_defect(M.decode_lease(gold)) == 0 and M.LEASE_V2_SIZE == 32 and M.LEASE_V2_BOUND_BYTES == 28 and M.LEASE_V2_BINDING_DOMAIN == b"ECCO-LEASE-v2")
        got = lease_cpp(gold)
        check("golden: C++ decodes the same fields (state 1, GENTLE, adjusted 230, planned slot 1, O 185, floor 120, max 185, forced 1, changes 7, ceiling 8000, bound 21600, end, start) with defect 0",
              got[:14] == [0, 1, 1, 1, 1, 185, 120, 185, 1, 7, 8000, 21600, 1797010800, 1797000000] and got[14] == got[15] and got == lease_py(gold), str(got))
        check("the field offsets are the layout of the contract's field list (a field moved by one byte changes the bytes)",
              gold[0] == 1 and gold[1] == 1 and gold[2] == 1 and gold[3] == 1 and struct.unpack_from("<H", gold, 4)[0] == 185 and struct.unpack_from("<I", gold, 12)[0] == 8000
              and struct.unpack_from("<I", gold, 16)[0] == 21600 and struct.unpack_from("<I", gold, 20)[0] == 1797010800 and struct.unpack_from("<I", gold, 24)[0] == 1797000000)
        clear = sealed(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        cases = [("a clean CLEAR record", clear, 0), ("a clean ACTIVE record without a ceiling", sealed(1, 1, 0, 0, 185, 120, 185, 0, 0, 0, 21600, 1797010800, 1797000000), 0),
                 ("a Free Power ACTIVE record", sealed(1, 2, 0, 0, 120, 0, 0, 0, 0, 0, 7200, 1797010800, 1797000000), 0),
                 ("CLEAR with a ceiling", sealed(0, 0, 0, 0, 0, 0, 0, 0, 0, 8000, 0, 0, 0), 3), ("CLEAR with an original current", sealed(0, 0, 0, 0, 185, 0, 0, 0, 0, 0, 0, 0, 0), 3),
                 ("state 2", sealed(2, 1, 0, 0, 185, 0, 0, 0, 0, 0, 0, 0, 0), 3), ("kind 0 while ACTIVE", sealed(1, 0, 0, 0, 185, 0, 0, 0, 0, 0, 0, 0, 0), 3),
                 ("kind 4", sealed(1, 4, 0, 0, 185, 0, 0, 0, 0, 0, 0, 0, 0), 3), ("an adjusted bit other than register 230", sealed(1, 1, 2, 0, 185, 0, 0, 0, 0, 0, 0, 0, 0), 3),
                 ("a planned-owed mask above six slots", sealed(1, 1, 0, 0x40, 185, 0, 0, 0, 0, 0, 0, 0, 0), 3), ("a ceiling of 2999 W", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 2999, 0, 0, 0), 3),
                 ("a ceiling of 3000 W", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 3000, 0, 0, 0), 0), ("a ceiling of 11000 W", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 11000, 0, 0, 0), 0),
                 ("a ceiling of 11001 W (inside the envelope: readable)", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 11001, 0, 0, 0), 0),
                 ("a ceiling of 15000 W", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 15000, 0, 0, 0), 0), ("a ceiling of 18999 W", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 18999, 0, 0, 0), 0),
                 ("a ceiling of 19000 W (the envelope)", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 19000, 0, 0, 0), 0), ("a ceiling of 19001 W (above the envelope)", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 19001, 0, 0, 0), 3),
                 ("a damaged binding", gold[:31] + bytes([gold[31] ^ 1]), 1)]
        for label, b, want in cases:
            check(f"lease record, {label}: defect {want}, C++ equals the model", lease_py(b)[0] == want and lease_cpp(b) == lease_py(b), str((lease_cpp(b), lease_py(b))))
        rng = random.Random(20261213)
        bad = []
        pool = [gold, clear] + [c[1] for c in cases]
        for _ in range(600):
            b = bytearray(rng.choice(pool))
            for _k in range(rng.randrange(1, 4)):
                b[rng.randrange(32)] ^= 1 << rng.randrange(8)
            if rng.random() < 0.5:
                b = bytearray(M.encode_lease(M.seal_lease(M.decode_lease(bytes(b)))))
            bb = bytes(b)
            if lease_cpp(bb) != lease_py(bb):
                bad.append(bb.hex())
        check("600 random corruptions: defect, fields and binding equal in C++ and the model", not bad, str(bad[:2]))
        mk = cpp.ask("LMAKE 1 1 1 1 185 120 185 1 7 8000 21600 1797010800 1797000000")
        check("LMAKE (the firmware's own build + seal) equals the independent golden bytes", mk == gold.hex(), mk)

        print("[3] the latched ceiling put back at boot")
        want_ok = 8000
        check("an ACTIVE Gentle record of the same lease, lease open, load OK: the ceiling comes back", rest_cpp(gold, 0, True, 185) == want_ok == M.lease_restore_ceiling(0, M.decode_lease(gold), True, 185))
        rows = [("the load is not OK (wrong size)", gold, 2, True, 185), ("the load failed", gold, 3, True, 185), ("the lease engine reports no lease", gold, 0, False, 185),
                ("another original current (another lease)", gold, 0, True, 150), ("a damaged binding", gold[:31] + bytes([gold[31] ^ 1]), 0, True, 185),
                ("a CLEAR record", clear, 0, True, 185), ("a Free Power record", sealed(1, 2, 0, 0, 185, 0, 0, 0, 0, 8000, 0, 0, 0), 0, True, 185),
                ("an ACTIVE record with no ceiling", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 0, 0, 0, 0), 0, True, 185),
                ("a ceiling above the envelope (a damaged but re-sealed record)", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 19001, 0, 0, 0), 0, True, 185),
                ("a ceiling below 3000 W (a damaged but re-sealed record)", sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 2999, 0, 0, 0), 0, True, 185)]
        for label, b, load, op, orig in rows:
            check(f"restore: nothing is put back when {label}", rest_cpp(b, load, op, orig) == 0 == M.lease_restore_ceiling(load, M.decode_lease(b), op, orig))
        rec11, rec12, rec15, rec19 = (sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, w, 0, 0, 0) for w in (11000, 12000, 15000, 19000))
        check("restore (default cap = the factory 63 A cap): 11,000 W comes back as 11,000 W", rest_cpp(rec11, 0, True, 185) == 11000)
        check("restore (default cap): a stored 12,000 W is brought DOWN to 11,000 W (not dropped, not kept: the record is readable under a raised limit, the cap bounds the use)",
              rest_cpp(rec12, 0, True, 185) == 11000 == M.lease_restore_ceiling(0, M.decode_lease(rec12), True, 185))
        check("restore (default cap): a stored 15,000 W and a stored 19,000 W (the envelope) come back as 11,000 W", rest_cpp(rec15, 0, True, 185) == 11000 and rest_cpp(rec19, 0, True, 185) == 11000)
        cap_rows = [("11000 cap, record 15000", rec15, 11000, 11000), ("11000 cap, record 11000", rec11, 11000, 11000), ("12000 cap, record 15000", rec15, 12000, 12000), ("12000 cap, record 12000", rec12, 12000, 12000),
                    ("19000 cap, record 15000", rec15, 19000, 15000), ("19000 cap, record 19000", rec19, 19000, 19000), ("19000 cap, record 11000", rec11, 19000, 11000),
                    ("15000 cap, record 19000", rec19, 15000, 15000), ("5000 cap, record 8000", gold, 5000, 5000), ("8000 cap, record 8000", gold, 8000, 8000), ("9000 cap, record 8000 (never raised)", gold, 9000, 8000),
                    ("3000 cap, record 8000", gold, 3000, 3000), ("a corrupt cap of 0 is brought up to the 3000 W plan minimum", gold, 0, 3000), ("a corrupt cap of 2000 is brought up to 3000", gold, 2000, 3000),
                    ("a corrupt cap of 100000 is brought down to the 19000 W envelope", rec19, 100000, 19000), ("a corrupt cap of 100000 never lifts a record of 8000", gold, 100000, 8000)]
        for label, b, cap, want_w in cap_rows:
            got_w = rest_cpp(b, 0, True, 185, cap)
            check(f"restore at a live cap: {label} -> {want_w} W (C++ equals the model)", got_w == want_w == M.lease_restore_ceiling(0, M.decode_lease(b), True, 185, cap), str(got_w))
        check("restore at a live cap: nothing is restored from an unreadable load, a closed lease or another lease whatever the cap", all(rest_cpp(gold, ld, op, orig, 19000) == 0 for ld, op, orig in ((2, True, 185), (3, True, 185), (0, False, 185), (0, True, 150))))
        check("restore at a live cap: a record above the envelope (a defect) restores nothing even at the envelope cap", rest_cpp(sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 19001, 0, 0, 0), 0, True, 185, 19000) == 0)
        bad = []
        for _ in range(400):
            b = bytearray(rng.choice(pool))
            b[rng.randrange(32)] ^= 1 << rng.randrange(8)
            if rng.random() < 0.6:
                b = bytearray(M.encode_lease(M.seal_lease(M.decode_lease(bytes(b)))))
            bb = bytes(b)
            load, op, orig = rng.choice((0, 0, 0, 1, 2, 3)), rng.random() < 0.8, rng.choice((185, 185, 150, 0))
            cap = rng.choice((None, None, 11000, 12000, 15000, 19000, 3000, 5000, 0, 100000))
            want_r = M.lease_restore_ceiling(load, M.decode_lease(bb), op, orig) if cap is None else M.lease_restore_ceiling(load, M.decode_lease(bb), op, orig, cap)
            if rest_cpp(bb, load, op, orig, cap) != want_r:
                bad.append((bb.hex(), load, op, orig, cap))
        check("400 random restore decisions (with and without a live cap): C++ equals the model", not bad, str(bad[:2]))
        cpp.close()

        print("[4] mutation")
        survivors = []
        src = (H.INCLUDE / "ecco_r1_small.h").read_text(encoding="utf-8")
        for i, (desc, old, new) in enumerate(MUTANTS):
            if src.count(old) != 1:
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            inc = H.private_copy(tmp, f"mut{i}")
            H.mutate(inc, "ecco_r1_small.h", old, new)
            mexe = tmp / f"mut{i}.exe"
            r = H.build(cxx, HERE / "r1_lease_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue
            killed = False
            try:
                mc = H.Interactive(mexe)
                try:
                    probes = [("LEASE " + gold.hex(), None)] + [("LEASE " + c[1].hex(), None) for c in cases]
                    for line, _ in probes:
                        if [int(x) for x in mc.ask(line).split()] != lease_py(bytes.fromhex(line.split()[1])):
                            killed = True
                            break
                    if not killed:
                        for label, b, load, op, orig in [("ok", gold, 0, True, 185)] + rows:
                            if int(mc.ask(f"LREST {b.hex()} {load} {int(op)} {orig}")) != M.lease_restore_ceiling(load, M.decode_lease(b), op, orig):
                                killed = True
                                break
                    if not killed and mc.ask("LMAKE 1 1 1 1 185 120 185 1 7 8000 21600 1797010800 1797000000") != gold.hex():
                        killed = True
                    if not killed and mc.ask("LREST " + sealed(1, 1, 0, 0, 185, 0, 0, 0, 0, 11000, 0, 0, 0).hex() + " 0 1 185") != "11000":
                        killed = True
                    if not killed:
                        for label, b, cap, want_w in cap_rows:
                            if int(mc.ask(f"LREST {b.hex()} 0 1 185 {cap}")) != want_w:
                                killed = True
                                break
                    if not killed:
                        for b in (rec12, rec15, rec19):
                            if int(mc.ask(f"LREST {b.hex()} 0 1 185")) != 11000:
                                killed = True
                                break
                finally:
                    mc.close()
            except Exception:  # noqa: BLE001 - a crashed or hung mutant is killed
                killed = True
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(MUTANTS)} single-line mutants is killed", not survivors, "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("the lease record V2 (S-004): the C++ codec and the Python model agree")


if __name__ == "__main__":
    main()
