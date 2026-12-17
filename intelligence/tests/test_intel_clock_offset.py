#!/usr/bin/env python3
"""Clock-offset two-read confirmation (intelligence/quality.py: confirm_clock_offset, ClockTracker).

  [1] the rule step by step: in bound, a first beyond-bound read (held or not), a confirming second read, the minimum gap, a reset
  [2] the edges: exactly at the bound, negative offsets, the gaps and the hold limit to the second
  [3] a long run beyond the bound is never hidden: it is confirmed within two reads and no stale value is ever held past the limit
  [4] malformed input never raises and never invents a reading
  [5] seeded random sequences against an independent model of the rule, and the invariants
  [6] nothing is read or written (static)
"""

from __future__ import annotations

import ast
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from types import SimpleNamespace  # noqa: E402

from intelligence import quality as _q  # noqa: E402

co = SimpleNamespace(Read=_q.ClockRead, Memory=_q.ClockMemory, Confirmation=_q.ClockConfirmation, Tracker=_q.ClockTracker,
                     confirm=_q.confirm_clock_offset, MIN_GAP_S=_q.CLOCK_CONFIRM_MIN_GAP_S, MAX_GAP_S=_q.CLOCK_CONFIRM_MAX_GAP_S,
                     HOLD_MAX_S=_q.CLOCK_HOLD_MAX_S, IN_BOUND=_q.CO_IN_BOUND, UNCONFIRMED_HELD=_q.CO_UNCONFIRMED_HELD,
                     UNCONFIRMED_NO_HOLD=_q.CO_UNCONFIRMED_NO_HOLD, CONFIRMED_OUT=_q.CO_CONFIRMED_OUT, NO_READING=_q.CO_NO_READING,
                     VERDICTS=_q.CLOCK_OFFSET_VERDICTS)

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


T0 = datetime(2030, 2, 1, 12, 0, 0, tzinfo=timezone.utc)
BOUND = 30.0


def at(s: float) -> datetime:
    return T0 + timedelta(seconds=s)


def rd(s: float, v: float) -> co.Read:
    return co.Read(at(s), v)


def step(mem, s, v, bound=BOUND):
    return co.confirm(mem, rd(s, v), at(s), bound)


# ---------------------------------------------------------------- [1] the rule
print("[1] the rule step by step")
c1 = step(None, 0, 4.0)
check("an in-bound reading is used and remembered as the good one", c1.verdict == co.IN_BOUND and c1.use == rd(0, 4.0) and c1.memory.good == rd(0, 4.0) and c1.memory.out is None)
c2 = step(c1.memory, 60, 120.0)
check("the first beyond-bound read after an in-bound one HOLDS the in-bound reading", c2.verdict == co.UNCONFIRMED_HELD and c2.use == rd(0, 4.0))
check("the first beyond-bound read is remembered as the start of the run", c2.memory.out == rd(60, 120.0) and c2.memory.good == rd(0, 4.0))
c3 = step(c2.memory, 120, 118.0)
check("a second beyond-bound read a minute later CONFIRMS: the reading stands", c3.verdict == co.CONFIRMED_OUT and c3.use == rd(120, 118.0))
check("the run keeps its first read while it goes on", c3.memory.out == rd(60, 120.0))
c4 = step(c3.memory, 180, 119.0)
check("a third read stays confirmed", c4.verdict == co.CONFIRMED_OUT and c4.use == rd(180, 119.0))
c5 = step(c4.memory, 240, 3.0)
check("an in-bound read ends the run: the good reading is the new one, the run is cleared", c5.verdict == co.IN_BOUND and c5.memory == co.Memory(good=rd(240, 3.0), out=None))
c6 = step(c2.memory, 80, 125.0)
check("a second read closer than the minimum gap is still ONE event: held again, the run keeps its first read",
      c6.verdict == co.UNCONFIRMED_HELD and c6.use == rd(0, 4.0) and c6.memory.out == rd(60, 120.0))
c7 = step(c2.memory, 60 + 45, 125.0)
check("a second read exactly the minimum gap later confirms (inclusive)", c7.verdict == co.CONFIRMED_OUT)
c8 = step(c2.memory, 60 + 44.9, 125.0)
check("a second read just under the minimum gap does not", c8.verdict == co.UNCONFIRMED_HELD)
spike = step(step(c1.memory, 60, 90.0).memory, 120, 2.0)
check("a one-read spike that is gone at the next read never blocked anything", spike.verdict == co.IN_BOUND and spike.use == rd(120, 2.0))
c9 = step(None, 0, 120.0)
check("a beyond-bound read with no earlier in-bound reading stands (fail closed, the old behaviour)", c9.verdict == co.UNCONFIRMED_NO_HOLD and c9.use == rd(0, 120.0))
check("... and is remembered as the start of a run", c9.memory.out == rd(0, 120.0) and c9.memory.good is None)
c10 = step(c9.memory, 60, 119.0)
check("... and the next beyond-bound read confirms it", c10.verdict == co.CONFIRMED_OUT)

# ---------------------------------------------------------------- [2] the edges
print("[2] the edges")
check("exactly at the bound is inside", step(None, 0, 30.0).verdict == co.IN_BOUND and step(None, 0, -30.0).verdict == co.IN_BOUND)
check("just beyond the bound is not", step(None, 0, 30.001).verdict == co.UNCONFIRMED_NO_HOLD and step(None, 0, -30.001).verdict == co.UNCONFIRMED_NO_HOLD)
good = co.Memory(good=rd(0, 1.0))
check("a negative beyond-bound read is held like a positive one", step(good, 60, -200.0).verdict == co.UNCONFIRMED_HELD)
check("the hold limit is inclusive: a good reading exactly HOLD_MAX_S old is still held", step(good, co.HOLD_MAX_S, 200.0).verdict == co.UNCONFIRMED_HELD)
check("a good reading older than the hold limit is not held", step(good, co.HOLD_MAX_S + 1, 200.0).verdict == co.UNCONFIRMED_NO_HOLD
      and step(good, co.HOLD_MAX_S + 1, 200.0).use == rd(co.HOLD_MAX_S + 1, 200.0))
first = co.Memory(good=rd(0, 1.0), out=rd(100, 200.0))
check("a second read after MAX_GAP_S starts a new run (held again, the run restarts)",
      step(first, 100 + co.MAX_GAP_S + 1, 200.0).verdict in (co.UNCONFIRMED_HELD, co.UNCONFIRMED_NO_HOLD)
      and step(first, 100 + co.MAX_GAP_S + 1, 200.0).memory.out == rd(100 + co.MAX_GAP_S + 1, 200.0))
check("exactly MAX_GAP_S after the first read still confirms (inclusive)", step(first, 100 + co.MAX_GAP_S, 200.0).verdict == co.CONFIRMED_OUT)
check("a custom bound is honoured", step(None, 0, 50.0, bound=60.0).verdict == co.IN_BOUND and step(None, 0, 50.0, bound=40.0).verdict == co.UNCONFIRMED_NO_HOLD)

# ---------------------------------------------------------------- [3] a long run is never hidden
print("[3] a long run beyond the bound is never hidden")
mem, held_uses, verdicts = step(None, 0, 2.0).memory, [], []
for k in range(1, 61):                                   # one read a minute, beyond the bound from minute 1 on, for an hour
    c = step(mem, 60 * k, 75.0)
    mem = c.memory
    verdicts.append(c.verdict)
    if c.verdict == co.UNCONFIRMED_HELD:
        held_uses.append((60 * k, c.use))
check("only the very first read of the run is held", verdicts[0] == co.UNCONFIRMED_HELD and all(v != co.UNCONFIRMED_HELD for v in verdicts[1:16]), str(verdicts[:5]))
check("the second read already stands", verdicts[1] == co.CONFIRMED_OUT)
check("no held value is ever older than the hold limit", all(t - u.at.timestamp() + T0.timestamp() <= co.HOLD_MAX_S for t, u in held_uses))
check("after the run is old no reading is ever replaced by the old good one", all(v in (co.CONFIRMED_OUT, co.UNCONFIRMED_NO_HOLD, co.UNCONFIRMED_HELD) for v in verdicts)
      and verdicts[-1] in (co.CONFIRMED_OUT, co.UNCONFIRMED_NO_HOLD))
check("every read from the second on is used as read (the beyond-bound value reaches the quality layer)", all(
    step(co.Memory(good=rd(0, 2.0), out=rd(60, 75.0)), 60 + g, 75.0).use == rd(60 + g, 75.0) for g in (45, 100, 400, 900)))

# ---------------------------------------------------------------- [4] malformed input
print("[4] malformed input")
bad_reads = [None, co.Read(datetime(2030, 2, 1, 12), 5.0), co.Read(at(0), float("nan")), co.Read(at(0), float("inf")), co.Read(at(0), True),
             co.Read(at(0), "5"), "5", 5, {"at": at(0), "value": 5}]
check("a malformed reading is NO_READING, nothing is substituted, the memory is kept",
      all((lambda c: c.verdict == co.NO_READING and c.use is None and c.memory == co.Memory(good=rd(0, 1.0), out=None))(
          co.confirm(co.Memory(good=rd(0, 1.0)), r, at(10), BOUND)) for r in bad_reads))
check("a naive 'now' is NO_READING", co.confirm(None, rd(0, 5.0), datetime(2030, 2, 1, 12), BOUND).verdict == co.NO_READING)
for m in (5, "x", {"good": 1}, co.Memory(good=co.Read(datetime(2030, 1, 1), 1.0), out=co.Read(at(0), float("nan"))), co.Memory(good="g", out=3)):
    c = co.confirm(m, rd(0, 200.0), at(0), BOUND)
    check(f"a malformed memory ({type(m).__name__}) is no memory: the beyond-bound read stands", c.verdict == co.UNCONFIRMED_NO_HOLD and c.use == rd(0, 200.0))
for b in (0, -5, float("nan"), float("inf"), None, "30", True):
    c = co.confirm(co.Memory(good=rd(-10, 1.0)), rd(0, 5.0), at(0), b)
    check(f"an unusable bound ({b!r}) never substitutes and never raises: the reading stands", c.use == rd(0, 5.0) and c.verdict == co.UNCONFIRMED_NO_HOLD)
fut = co.confirm(co.Memory(good=rd(0, 1.0)), co.Read(at(100), 200.0), at(0), BOUND)
check("a reading from the future is never held over and never confirms anything (it stands)", fut.verdict == co.UNCONFIRMED_NO_HOLD and fut.use == co.Read(at(100), 200.0))
old = co.confirm(co.Memory(good=rd(100, 1.0)), co.Read(at(50), 200.0), at(200), BOUND)
check("a reading older than the held one is never substituted by the newer (it stands)", old.verdict == co.UNCONFIRMED_NO_HOLD and old.use == co.Read(at(50), 200.0))

# ---------------------------------------------------------------- [5] random sequences against an independent model
print("[5] seeded random sequences against an independent model")


def model(seq, bound=BOUND):
    """An independent restatement of the rule over a list of (t, v): returns the list of (verdict, used (t, v))."""
    good, first_out, res = None, None, []
    for t, v in seq:
        if abs(v) <= bound:
            good, first_out = (t, v), None
            res.append((co.IN_BOUND, (t, v)))
            continue
        if first_out is not None and t - first_out[0] > co.MAX_GAP_S:
            first_out = None
        if first_out is not None and t - first_out[0] >= co.MIN_GAP_S:
            res.append((co.CONFIRMED_OUT, (t, v)))
            continue
        if first_out is None:
            first_out = (t, v)
        if good is not None and t - good[0] <= co.HOLD_MAX_S:
            res.append((co.UNCONFIRMED_HELD, good))
        else:
            res.append((co.UNCONFIRMED_NO_HOLD, (t, v)))
    return res


rng = random.Random(20261213)
bad = 0
inv_bad = []
for trial in range(400):
    t, seq = 0.0, []
    for _ in range(rng.randint(5, 60)):
        t += rng.choice((10, 20, 30, 45, 50, 60, 60, 60, 120, 400, 1000))
        v = rng.choice((0.0, 5.0, -12.0, 29.9, 30.0, 31.0, -45.0, 90.0, 300.0, 2.0))
        seq.append((t, v))
    mem, got = None, []
    for t, v in seq:
        c = co.confirm(mem, rd(t, v), at(t), BOUND)
        mem = c.memory
        got.append((c.verdict, None if c.use is None else (c.use.at.timestamp() - T0.timestamp(), c.use.value)))
    want = model(seq)
    if got != want:
        bad += 1
        if bad == 1:
            print("   first mismatch:", seq[:12], got[:12], want[:12])
    # invariants
    run_len = 0
    for (verdict, used), (t, v) in zip(got, seq):
        if abs(v) > BOUND:
            run_len += 1
        else:
            run_len = 0
        if verdict == co.CONFIRMED_OUT and run_len < 2:
            inv_bad.append(("confirmed on the first read", trial))
        if verdict == co.IN_BOUND and abs(used[1]) > BOUND:
            inv_bad.append(("in bound with a beyond-bound value", trial))
        if verdict == co.UNCONFIRMED_HELD and (abs(used[1]) > BOUND or t - used[0] > co.HOLD_MAX_S):
            inv_bad.append(("held a bad or too old reading", trial))
        if verdict in (co.CONFIRMED_OUT, co.UNCONFIRMED_NO_HOLD) and used != (t, v):
            inv_bad.append(("a standing reading was altered", trial))
check("400 random sequences match the independent model exactly", bad == 0, f"{bad} mismatching sequences")
check("the invariants hold on every step of every sequence", not inv_bad, str(inv_bad[:3]))

# ---------------------------------------------------------------- [6] nothing is read or written
print("[6] static")
full = (ROOT / "intelligence" / "quality.py").read_text(encoding="utf-8")
text = full[full.index("# Clock-offset two-read confirmation"):]          # the rule's own section, to the end of the module
low = text.lower()
check("the section reads no clock and no file", all(w not in low for w in ("datetime.now", ".today(", "time.time", "utcnow", "open(", "write_text")))
check("it carries no control vocabulary", not any(w in low for w in ("write_register", "modbus", "call_service", "mqtt", "api/services", "esphome.", "set_value")))
check("the rule lives in quality.py, not in a module of its own (the kit's vendored file set is unchanged)", not (ROOT / "intelligence" / "clock_offset.py").exists())
check("quality.py imports no os, network, process, database or path module",
      not {(n.names[0].name if isinstance(n, ast.Import) else (n.module or "")).split(".")[0] for n in ast.walk(ast.parse(full)) if isinstance(n, (ast.Import, ast.ImportFrom))}
      & {"os", "sys", "socket", "http", "urllib", "subprocess", "sqlite3", "pathlib", "requests", "homeassistant", "shutil", "time"})
check("the section is plain ASCII", all(ord(ch) < 128 for ch in text))
check("every verdict the code can give is published", all(v in co.VERDICTS for v, _u in model([(0, 1.0), (10, 99.0), (80, 99.0)])))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the clock-offset suite:")
    for f_ in FAILURES:
        print("  -", f_)
    sys.exit(1)
print("all clock-offset checks passed")
