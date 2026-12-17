#!/usr/bin/env python3
"""R1 D4n: RecoveryRingV2 (S-003), the last 8 episodes: C++ header and Python model agree.

Header firmware/include/ecco_r1_small.h, model registry/r1_small_model.py, interactive host harness registry/tests/r1_ring_harness.cpp.

  [1] the harness builds with -Wall -Wextra -Wpedantic -Werror (the header is compiled under three standards by test_r1_small.py);
  [2] golden bytes assembled HERE with an independent FNV-1a-64 (the check of an entry = the low 16 bits over the domain and its first 14 bytes): the layout, the sealed entry,
      an empty ring, a damaged entry read as empty without hiding the others, 400 random corruptions C++ versus model;
  [3] pushing: the newest entry in front, the oldest falls off after eight, 300 random push sequences C++ versus model, the pushed entry is always sealed;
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
    ("the check covers 13 bytes only", "  for (size_t i = 0; i < 14; i++) h = fnv1a64_step(h, b[off + i]);", "  for (size_t i = 0; i < 13; i++) h = fnv1a64_step(h, b[off + i]);"),
    ("the domain string is wrong", 'constexpr char RING_ENTRY_DOMAIN[] = "ECCO-RING-v2";', 'constexpr char RING_ENTRY_DOMAIN[] = "ECCO-RING-v1";'),
    ("the check keeps 8 bits", "  return (uint16_t) (h & 0xFFFFull);", "  return (uint16_t) (h & 0xFFull);"),
    ("an entry with a damaged check is accepted", "    if (e.event_seq != 0 && e.check == ring_check(b, o)) r.e[i] = e;", "    if (e.event_seq != 0) r.e[i] = e;"),
    ("an entry with no event sequence is accepted", "    if (e.event_seq != 0 && e.check == ring_check(b, o)) r.e[i] = e;", "    if (e.check == ring_check(b, o)) r.e[i] = e;"),
    ("the epoch is stored at offset 8", "    put_le(b, o + 4, r.e[i].epoch, 4);", "    put_le(b, o + 8, r.e[i].epoch, 4);"),
    ("the held-back mask is stored in one byte", "    put_le(b, o + 12, r.e[i].held_back_low, 2);", "    put_le(b, o + 12, r.e[i].held_back_low, 1);"),
    ("the oldest entry does not fall off (the newest replaces the last)", "  for (size_t i = 1; i < RING_ENTRIES; i++) n.e[i] = r.e[i - 1];", "  for (size_t i = 1; i < RING_ENTRIES; i++) n.e[i] = r.e[i];"),
    ("the newest entry is put at the back", "  n.e[0] = e;\n", "  n.e[RING_ENTRIES - 1] = e;\n"),
    ("the pushed entry is not sealed", "  e.check = ring_check(encode_ring(probe), 0);\n", ""),
]


def fnv(data: bytes) -> int:
    h = 0xCBF29CE484222325
    for b in data:
        h ^= b
        h = (h * 0x100000001B3) % (1 << 64)
    return h


def entry(seq, epoch, reason, result, state, f4, held) -> bytes:
    body = struct.pack("<IIBBBBH", seq, epoch, reason, result, state, f4, held)
    return body + struct.pack("<H", fnv(b"ECCO-RING-v2" + body) & 0xFFFF)


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("r1_ring_")
    try:
        print("[1] the harness builds")
        exe = tmp / "r1_ring_harness.exe"
        r = H.build(cxx, HERE / "r1_ring_harness.cpp", [H.INCLUDE], exe)
        check("the host harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:800])
        if r.returncode != 0:
            CHK.finish("r1 ring")
        cpp = H.Interactive(exe)

        def ring_cpp(b: bytes) -> str:
            return cpp.ask("RING " + b.hex())

        def ring_py(b: bytes) -> str:
            return " | ".join(f"{e.event_seq} {e.epoch} {e.reason} {e.result} {e.state} {e.f4_slots} {e.held_back_low} {e.check}" for e in M.decode_ring(b))

        print("[2] the ring: golden bytes, a damaged entry, random corruption")
        e1 = entry(7, 1797000000, 3, 5, 2, 0b000001, 0x0003)
        e2 = entry(6, 0, 4, 1, 1, 0, 0)
        gold = e1 + e2 + bytes(16 * 6)
        check("golden: two entries and six empty slots, 128 bytes; the model decodes and re-encodes the independent bytes", len(gold) == 128 and M.encode_ring(M.decode_ring(gold)) == gold and M.RING_SIZE == 128 and M.RING_ENTRY_DOMAIN == b"ECCO-RING-v2")
        check("golden: C++ decodes the same two entries with their checks, the other six are empty", ring_cpp(gold) == ring_py(gold) and ring_cpp(gold).startswith("7 1797000000 3 5 2 1 3 ") and " | 6 0 4 1 1 0 0 " in ring_cpp(gold), ring_cpp(gold)[:120])
        empty = bytes(128)
        check("an empty ring decodes to eight empty entries", ring_cpp(empty) == " | ".join(["0 0 0 0 0 0 0 0"] * 8) == ring_py(empty))
        bad = bytearray(gold)
        bad[3] ^= 0x01  # one flipped bit in the FIRST entry's sequence number: its check fails
        check("a damaged entry reads as empty and does NOT hide the next one", ring_cpp(bytes(bad)) == ring_py(bytes(bad)) and ring_cpp(bytes(bad)).startswith("0 0 0 0 0 0 0 0 | 6 0 4 1 1 0 0 "))
        noseq = bytearray(entry(0, 5, 1, 1, 1, 1, 1))
        check("an entry that was sealed with sequence 0 is empty (0 means no episode)", ring_cpp(bytes(noseq) + bytes(112)).startswith("0 0 0 0 0 0 0 0"))
        rng = random.Random(20261213)
        badl = []
        pool = [gold, empty, bytes(bad)]
        for _ in range(400):
            b = bytearray(rng.choice(pool))
            for _k in range(rng.randrange(1, 5)):
                b[rng.randrange(128)] ^= 1 << rng.randrange(8)
            bb = bytes(b)
            if ring_cpp(bb) != ring_py(bb):
                badl.append(bb.hex())
        check("400 random corruptions: every entry decodes the same in C++ and the model", not badl, str(badl[:1]))

        print("[3] pushing")
        ring = empty
        model = [M.RingEntryRec() for _ in range(8)]
        ok = True
        for n in range(1, 13):
            args = (n, 1797000000 + n, n % 8, (n * 3) % 7, n % 5, n % 64, (n * 1999) % 65536)
            ring = bytes.fromhex(cpp.ask("RPUSH " + ring.hex() + " " + " ".join(str(a) for a in args)))
            model = M.ring_push(model, M.RingEntryRec(*args))
            if ring != M.encode_ring(model):
                ok = False
        check("twelve pushes: C++ equals the model byte for byte after every one (newest first, the oldest four fell off)", ok)
        seqs = [e.event_seq for e in M.decode_ring(ring)]
        check("the ring holds the last eight episodes, newest first (12, 11, 10, 9, 8, 7, 6, 5)", seqs == [12, 11, 10, 9, 8, 7, 6, 5], str(seqs))
        check("every pushed entry is sealed: it survives a decode (its check is right)", all(e.event_seq != 0 for e in M.decode_ring(ring)))
        badp = []
        for _ in range(300):
            b = bytearray(rng.choice(pool))
            if rng.random() < 0.5:
                b[rng.randrange(128)] ^= 1 << rng.randrange(8)
            args = (rng.randrange(1, 1 << 32), rng.randrange(1 << 32), rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(65536))
            c = bytes.fromhex(cpp.ask("RPUSH " + bytes(b).hex() + " " + " ".join(str(a) for a in args)))
            p = M.encode_ring(M.ring_push(M.decode_ring(bytes(b)), M.RingEntryRec(*args)))
            if c != p:
                badp.append(bytes(b).hex())
        check("300 random pushes onto random rings: C++ equals the model", not badp, str(badp[:1]))
        cpp.close()

        print("[4] mutation")
        survivors = []
        src = (H.INCLUDE / "ecco_r1_small.h").read_text(encoding="utf-8")
        probes = [("RING", gold), ("RING", bytes(bad)), ("RING", empty), ("RING", bytes(noseq) + bytes(112))]
        for i, (desc, old, new) in enumerate(MUTANTS):
            if src.count(old) != 1:
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            inc = H.private_copy(tmp, f"mut{i}")
            H.mutate(inc, "ecco_r1_small.h", old, new)
            mexe = tmp / f"mut{i}.exe"
            r = H.build(cxx, HERE / "r1_ring_harness.cpp", [inc], mexe)
            if r.returncode != 0:
                H.cleanup(inc)
                continue
            killed = False
            try:
                mc = H.Interactive(mexe)
                try:
                    for _cmd, b in probes:
                        if mc.ask("RING " + b.hex()) != ring_py(b):
                            killed = True
                            break
                    if not killed:
                        r_ = empty
                        m_ = [M.RingEntryRec() for _ in range(8)]
                        for n in range(1, 11):
                            a = (n, 1797000000 + n, n % 8, (n * 3) % 7, n % 5, n % 64, (n * 1999) % 65536)
                            r_ = bytes.fromhex(mc.ask("RPUSH " + r_.hex() + " " + " ".join(str(x) for x in a)))
                            m_ = M.ring_push(m_, M.RingEntryRec(*a))
                            if r_ != M.encode_ring(m_):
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
    CHK.finish("the recovery ring V2 (S-003): the C++ codec and the Python model agree")


if __name__ == "__main__":
    main()
