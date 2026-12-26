#!/usr/bin/env python3
"""fw25, item D7: the planned stop at the plan target gets its chance (the lease waits for it: 60 s per stay at the target, 16 lease ticks per lease), joined end to end.

THE DEFECT (spec AUTO_DUMP_SURPLUS_FIRST.md 1.2 and 4.4, read in the code first): at a night target BELOW the slot's own target the runtime asks F4 (a planned stop of the Grid charge) only after the
battery has been at the target for 20 s while the lease is active (r1_target_stop_tick). The lease's own tick, every 15 s, ends the lease on the first reading at the target; the lease is then no longer
active and the 20 s start over. So the stop was never asked and the slot (Grid tick, target 100) charged on.

THE FIX: the lease holds that one end (r1_target_stop_wait, firmware/include/ecco_r1_runtime.h, called by the lease tick in the firmware YAML) until F4 is VERIFIED or 60 s of one continuous stay at the target
have passed (and never for more than 16 lease ticks in all, round 3). Not verified: the lease ends as before and one event is written ("NOT_VERIFIED"); F4 carries on. Where the stop does not apply, nothing waits.

REVIEW FIXES (26 Dec, independent review of the first build): FW-R1 the slot table of the poll cache is unknown for about 6 s of every minute (the settings poll), and a lease tick in that window saw "the stop does
not apply" and ended the lease; the runtime now remembers (90 s at most, same plan target) that the stop applied on the last fresh table, and still asks F4 only on a fresh table. FW-R2 the target was noted as seen only by
the 1 s pass; the lease tick now notes it itself (r1_target_stop_mark), so a battery frame between the last pass and the tick is not missed. FW-R5 the 60 s bound counts from the first second of the lease at which the
target was seen, not from the last fresh sighting, so a reading that flaps around the target cannot hold the lease longer. FW-R6 the "before the fix" check asserted nothing; it now does.

ROUND 3 (26 Dec), FW-R7: that clock was never restarted, so ONE early reading at the target followed by a dip of about 45 s or more used the 60 s up and, when the battery really arrived, the lease ended at once and
D7 was back (reproduced with dips of 55, 70 and 300 s). The 60 s now count only a CONTINUOUS stay at the target (the clock restarts when the reading leaves the target). The total is bounded by lease ticks: the
lease tick's mark counts every tick that read the battery at the target and the wait answers "no" from the 17th such tick on (16 ticks = 4 minutes in all, whatever the reading does); a wait that ran out
unverified is written once and is over for the lease. This suite proves the dips (55, 70, 300 s), the flapping bound, the counted ticks, the one-time event, and each line of the change by a broken copy.

ROUND 4 (26 Dec), FW-R10: the 60 s NOT_VERIFIED event could be lost when the lease tick, not the one-second pass, was the first to see the 60 s of the stay (the mark had opened the stay, or the pass had not run yet in
that second): the wait answered false, the lease ended and the next pass cleared the state with no event. The lease tick's mark writes the event now, once, under the pass's own conditions (direct cases B3, the joined
night J10 and ten broken copies).

ROUND 5 (26 Dec, independent review of the residual commits), P96FW-3: an older narrow path also lost the event. When the plan target changed AFTER the stop was asked (the new target still at or below the battery
level) the mark returned before a new stay was opened, target_wait_plan no longer matched, the wait answered false and neither writer could ever write: the lease ended with the stop asked and not verified and no
event. The mark writes it now (direct case B4: asked, plan changed, one event; no event for a verified stop, a recovery latch or an unchanged plan target; and a broken copy per condition of the new block, except that the two recovery checks (no latch, idle stage) were removed only as a pair: see ROUND 6, P96FW2-2).

ROUND 5, P96FW-5: a second narrow path. When a FRESH slot table says after the stop was asked that it no longer applies (the Grid source read off after F4 cleared it but before F4 verified, or the slot's own target
fell to the plan target) the wait ended and no event was written. The mark writes it now, once (direct case B5, with a verified stop, a recovery latch, a table that is only unknown for a moment and a stop that was
never asked as the cases that write nothing). The old case of B3 that expected no event after the stop was asked is moved to the unasked stop: it encoded this gap.

ROUND 5, P96FW-4: a gap of the tests. Putting the fresh table alone (r1_planned_stop_applies) in the mark's 60 s event left every behaviour check green and only the text match of the broken copies failed, so nothing
proved the event when the 60 s of the stay fall in the seconds of every minute in which the slot table is unknown (the case FW-R1 exists for). Direct cases B6 (the 60 s event) and B7 (the event of the 17th lease tick: the budget of 16 is spent)
prove it, with three more broken copies (the 60 s event of the mark, the 16-tick event of the mark and the 60 s event of the one-second pass each on the fresh table alone).

ROUND 6 (26 Dec, second independent review), P96FW2-1: a gap of the tests of P96FW-3. Direct case B4 changed the plan target downwards only (60 to 58), so a copy that wrote the plan-change event only for a LOWERED plan
target passed every case, although a RAISED plan target that is still at or below the battery level (60 to 62 with the battery at 63) is the same lost-event path. Direct case B4b (the stop asked, the plan raised to 62,
the battery at 63: the wait is over and one event is written) and two broken copies (event only for a lowered target, event only for a raised target) close it. Test only: the header and the firmware text are unchanged.

ROUND 6, P96FW2-2: the builder text of round 5 said one broken copy per condition of the new blocks (the plan-change event and the table-change event of the mark). That was not exact: the latch check and the
idle-stage check beside it were only ever removed TOGETHER, as a pair, because an owner stop sets both. Removing either one alone survived (four copies). Read in the code, the two are not equal: the latch of the
recovery machine (urm_latch) is true for an open stage, for a lost durable store and for the RAM latch of F4, so the idle-stage test is already inside it. Removing the idle-stage test alone changes nothing at all
(an equivalent copy: no case can prove it, and a text guard in the mutation part fails if urm_latch ever stops containing it). The latch check is a real check: a lost recovery store (a boot that could not read the
recovery record) sets the latch while the stage stays IDLE. Direct case B8 uses exactly that state (new harness commands DURLOST and STAGE) and proves, each alone, the latch check of the plan-change event, of the
table-change event and of the wait; three broken copies (the latch check removed alone from each) are added. One more copy named by the review, an event of the table change written only while F4 still runs, is
not told apart here and is not claimed: F4 returns to idle only when it is verified (ecco_f4.h), so an asked stop that is neither verified nor running needs a second planned F4 run with another reason inside the
same lease (read in the code, not a case of a normal lease); the event is diagnostic only. Test only: the header and the firmware text are unchanged.

ROUND 6, P96FW2-4: the text of round 5 called case B7 the event of the 16th lease tick. The code writes that event on the 17th lease tick (the hold count is greater than 16: the budget of 16 is spent), as the case
itself and its commit message say. The words are corrected; no behaviour and no case changed.

WHAT THIS PROVES, in four parts (nothing is installed, flashed or run live):
  [1] the REAL runtime in a host harness (registry/tests/fw25_target_stop_harness.cpp), second by second: the timeline of the wait, the unchanged 20 s debounce, the 60 s bound, the event, the cases that
      must NOT wait (target not below the slot's, lease not active or locked, slot table unknown, SOC below the target, a recovery latch), and the register 230 raise of a restore HELD while F4 runs;
  [2] the REAL lease tick of the firmware YAML (registry/tests/_gentle_sim.py) JOINED to that runtime in lockstep (the two calls the tick makes into the runtime are answered by the C++ process): a
      healthy night at a lowered target ends only after the Grid tick is cleared and VERIFIED; a slow F4 holds the lease 60 s, the lease then ends as before, its restore is HELD by the gate while F4 runs
      and completes after F4 is verified; the firmware before the fix ends at the first reading and the Grid tick stays; an owner END is never held; where the stop does not apply nothing changes;
  [3] MUTATION: single-line mutants of the runtime header and of the lease tick are each caught.
It proves the firmware SOURCE and the runtime header, not ESPHome timing, the compiled binary or the inverter. Stricter only: the change delays one end by at most 60 s and adds no write.
Writes only below the temporary directory. No hardware, no network.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "registry"))
import _r1_host as H  # noqa: E402
import _dump_sim as ds  # noqa: E402
import _gentle_sim as gs  # noqa: E402
import gentle_charge_model as gm  # noqa: E402

CHK = H.Checker()
check = CHK.check

FW_PATH = ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml"
LIVE_TEXT = FW_PATH.read_text(encoding="utf-8")

# the names of the runtime the lease tick calls and this suite answers from the real C++ process
# (the re-raise of item RR1 is in the same lease tick: its names are answered transparently here; its own suite test_fw25_reraise.py joins the real functions)
ds._R1_NAMES = ds._R1_NAMES | frozenset({"r1_target_stop_wait", "r1_target_stop_mark", "r1_reraise_track", "r1_reraise_request", "r1_reraise_target", "kReraiseStepA", "kReraiseStableTicks"})

WAIT_BLOCK = '''          // fw25 (D7): at a plan target below the running slot's own target the planned stop (F4) is asked 20 s after the target is met. The lease used to end on the first reading at the
          // target and so beat that stop. Now this ONE end waits until the stop is VERIFIED: for at most 60 s of one continuous stay at the target (the clock restarts when the reading leaves the
          // target) and for at most 16 lease ticks (4 minutes) at the target in all per lease (ecco_r1::r1_target_stop_wait); every other end is untouched, and where the stop does not apply nothing
          // waits. A stop not verified in time is written to the event line once by the runtime and the lease ends as before. Review fixes: this tick first notes the target as seen and counts itself
          // (ecco_r1::r1_target_stop_mark: a battery frame can land between the last 1 s pass and this tick; the mark also writes the 60 s event when it is the first to see the 60 s), and the runtime
          // remembers that the stop applied on the last fresh slot table (the table is unknown for about 6 s of every minute while the settings poll runs).
          if (t.target_reached) {
            ecco_r1::R1Facts &r1w = ecco_r1::r1_facts();
            r1w.now_ms = ms;
            ecco_r1::r1_target_stop_mark(ecco_r1::r1_rt(), r1w);
            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) t.target_reached = false;
          }
'''
WAIT_CALL = "            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) t.target_reached = false;\n"
MARK_CALL = "            ecco_r1::r1_target_stop_mark(ecco_r1::r1_rt(), r1w);\n"


# ---------------------------------------------------------------------------------------------------------------------------------------
# [1] the runtime alone
# ---------------------------------------------------------------------------------------------------------------------------------------
def direct(exe: Path) -> list[str]:
    """Every direct scenario against one build of the harness; returns the list of failed expectations (empty = all hold)."""
    bad: list[str] = []
    c = H.Interactive(exe)
    try:
        def ask(s: str) -> str:
            return c.ask(s)

        def state() -> dict:
            v = ask("STATE").split()
            return dict(f4=int(v[0]), pending=int(v[1]), done=int(v[2]), seen=int(v[3]), noted=int(v[4]), verified=int(v[5]), reg274=int(v[6]), events=int(v[7]), latch=int(v[8]), wait_have=int(v[9]), applies_have=int(v[10]), hold=int(v[11]))

        def expect(name: str, cond: bool, detail: str = "") -> None:
            if not cond:
                bad.append(name + (f" [{detail}]" if detail else ""))

        # A: the timeline
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 1")
        expect("A: waits from the first second at the target", ask("WAIT") == "1" and state()["seen"] == 1)
        ask("RUN 17")
        expect("A: the 20 s debounce is unchanged: the stop is not asked after 18 s", ask("WAIT") == "1" and state()["done"] == 0 and state()["reg274"] == 1, str(state()))
        ask("RUN 4")
        s = state()
        expect("A: the stop is asked after 21 s and runs (F4 pending), the Grid tick is still set until it clears it", s["done"] == 1 and s["pending"] == 1, str(s))
        expect("A: a restore raise of register 230 is HELD while F4 runs", ask("RAISE 150 185 1").split()[0] == "0")
        expect("A: still waiting while F4 runs", ask("WAIT") == "1")
        ask("RUN 20")
        s = state()
        expect("A: F4 VERIFIED, the Grid tick of slot 1 is cleared, nothing noted", s["verified"] == 1 and s["pending"] == 0 and s["reg274"] == 0 and s["noted"] == 0 and s["events"] == 0, str(s))
        expect("A: the wait is over once the stop is verified", ask("WAIT") == "0")
        expect("A: the restore raise passes the gate once F4 has verified (import has room)", ask("RAISE 150 185 1").split()[0] == "1")
        # B: a slow F4 (8 failed reads): the bound
        ask("INIT 60 100 8"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 59")
        expect("B: still waiting at 59 s", ask("WAIT") == "1" and state()["verified"] == 0, str(state()))
        ask("RUN 2")
        s = state()
        expect("B: the wait ends at 60 s although F4 is not verified; the event is written once", ask("WAIT") == "0" and s["verified"] == 0 and s["noted"] == 1 and s["events"] == 1, str(s))
        ask("RUN 120")
        s = state()
        expect("B: F4 carries on and verifies later; the event was written once only", s["verified"] == 1 and s["events"] == 1 and s["reg274"] == 0, str(s))
        # B2: the time bound of the stay is enforced by the wait itself, not only by the one-second pass that writes the event (the lease tick can fall in the second before the pass)
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 59")
        w59 = ask("WAIT")
        ask("SKIP 2000")
        expect("B2: 60 s into the stay the wait is over even before the one-second pass has run (nothing written yet)", w59 == "1" and ask("WAIT") == "0" and state()["events"] == 0 and state()["noted"] == 0, f"{w59} {state()}")
        # B3 (review FW-R10): the lease tick (its mark) can be the FIRST to see the 60 s of the stay: the mark itself opened the stay, or the one-second pass had not run yet in that second. The mark writes
        # the NOT_VERIFIED event then (once), from the same facts and under the same conditions as the pass; before FW-R10 the wait answered false, the lease ended and the next pass cleared the state with no event
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 59")
        s59 = state()
        w59 = ask("WAIT")
        ask("MARK")
        s59m = state()
        ask("SKIP 1500"), ask("MARK")
        w60 = ask("WAIT")
        s60 = state()
        expect("B3: 59 s into a stay that the mark opened: still held, nothing written, also not by the mark", s59["events"] == 0 and w59 == "1" and s59m["events"] == 0 and s59m["noted"] == 0, f"{s59} {w59} {s59m}")
        expect("B3: the lease tick that is the first to see 60 s writes the event itself, once, and the wait is over", w60 == "0" and s60["events"] == 1 and s60["noted"] == 1 and s60["verified"] == 0 and s60["done"] == 1, f"{w60} {s60}")
        ask("MARK"), ask("RUN 5"), ask("MARK")
        expect("B3: the event stays one (noted once for the lease, by the mark or the pass)", state()["events"] == 1, str(state()))
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 59")
        ask("SKIP 1500"), ask("MARK")
        s = state()
        expect("B3: a stop that is VERIFIED writes no event, even when the lease tick is the first to see 60 s", s["verified"] == 1 and s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "0", str(s))
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 10"), ask("SLOTTARGET 60"), ask("SKIP 50000"), ask("MARK")
        s = state()
        expect("B3: a fresh table that says the stop does not apply before the stop was asked: no event (nothing was waited for; after the stop was asked it is case B5)", s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "0", str(s))
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 10"), ask("PLAN 70"), ask("SKIP 55000"), ask("MARK")
        s = state()
        expect("B3: the plan target changed (the stop not yet asked): the old stay is no stay of the new target, no event, a new stay starts and holds", s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "1", str(s))
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("LOCKED 1"), ask("SOC 60"), ask("RUN 59"), ask("SKIP 2500"), ask("MARK")
        s = state()
        expect("B3: a locked lease: the mark writes nothing", s["events"] == 0 and s["noted"] == 0, str(s))
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("SKIP 59999"), ask("MARK")
        s = state()
        expect("B3: one millisecond short of 60 s the mark writes nothing", s["events"] == 0 and s["noted"] == 0, str(s))
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("SKIP 60000"), ask("MARK")
        s = state()
        expect("B3: at exactly 60 s the mark writes the event", s["events"] == 1 and s["noted"] == 1, str(s))
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 5"), ask("SOC 59"), ask("RUN 70"), ask("SOC 60"), ask("MARK")
        s = state()
        expect("B3: a dip below the target ended the old stay: the mark after the dip writes no event (the stay is new, with its own 60 s) and holds", s["events"] == 0 and s["noted"] == 0 and s["wait_have"] == 1 and ask("WAIT") == "1", str(s))
        # B4 (review P96FW-3): the plan target changes AFTER the stop was asked (the new target is still at or below the battery level). The stay of the old target is no stay of the new one, the wait ends at once (the
        # lease ends with the stop asked and not verified) and, before this fix, no writer could ever write the NOT_VERIFIED event (the mark and the 1 s pass both need the same plan target). The mark writes it now, once
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25")
        s_asked = state()
        ask("PLAN 58"), ask("MARK")
        w_changed = ask("WAIT")
        s = state()
        expect("B4: the stop was asked and is not verified (F4 slow), nothing written yet", s_asked["done"] == 1 and s_asked["pending"] == 1 and s_asked["verified"] == 0 and s_asked["events"] == 0 and s_asked["noted"] == 0, str(s_asked))
        expect("B4: the plan target changed after the stop was asked: the wait is over and the lease tick writes the event itself, once", w_changed == "0" and s["events"] == 1 and s["noted"] == 1 and s["verified"] == 0 and s["done"] == 1, f"{w_changed} {s}")
        ask("MARK"), ask("RUN 60"), ask("MARK")
        expect("B4: the event stays one (noted once for the lease, 60 s later and at every later tick)", state()["events"] == 1, str(state()))
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 50")
        s_ok = state()
        ask("PLAN 58"), ask("MARK")
        s = state()
        expect("B4: a stop that is VERIFIED writes no event when the plan target changes afterwards", s_ok["verified"] == 1 and s["verified"] == 1 and s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "0", f"{s_ok} {s}")
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25"), ask("LATCH"), ask("RUN 1"), ask("PLAN 58"), ask("MARK")
        s = state()
        expect("B4: under a recovery latch (an owner stop) the recovery machine owns the stop: the plan change writes no event", s["latch"] == 1 and s["done"] == 1 and s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "0", str(s))
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25"), ask("MARK")
        s = state()
        expect("B4: the plan target did not change: 25 s into the stay the stop is asked and still waited for, no event", s["done"] == 1 and s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "1", str(s))
        # B4b (review P96FW2-1): the plan target RAISED after the stop was asked, still at or below the battery level (60 to 62 with the battery at 63), is the same lost-event path as the lowered target of B4: the stay of
        # the old target is no stay of the new one, the wait is over and the lease ends with the stop asked and not verified. The event must be written when the plan target DIFFERS, in either direction (a copy that
        # wrote it only for a lowered target passed every case above)
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25")
        s_asked = state()
        ask("PLAN 62"), ask("SOC 63"), ask("MARK")
        w_raised = ask("WAIT")
        s = state()
        expect("B4b: the stop was asked and is not verified (F4 slow), nothing written yet", s_asked["done"] == 1 and s_asked["pending"] == 1 and s_asked["verified"] == 0 and s_asked["events"] == 0 and s_asked["noted"] == 0, str(s_asked))
        expect("B4b: the plan target was RAISED after the stop was asked (62, the battery at 63): the wait is over and the lease tick writes the event itself, once", w_raised == "0" and s["events"] == 1 and s["noted"] == 1 and s["verified"] == 0 and s["done"] == 1, f"{w_raised} {s}")
        ask("MARK"), ask("RUN 60"), ask("MARK")
        expect("B4b: the event stays one (noted once for the lease, 60 s later and at every later tick)", state()["events"] == 1, str(state()))
        # B5 (review P96FW-5): the stop was asked and a FRESH slot table then says that it no longer applies (for example the settings poll reads the Grid source off after F4 cleared it and before F4 verified):
        # the wait is over at once and the lease ends with the stop asked and not verified. Before this fix no writer wrote the event on that end. The mark writes it now, once; the wait is not lengthened
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25")
        s_asked = state()
        ask("SLOTTARGET -1"), ask("MARK")
        w_off = ask("WAIT")
        s = state()
        expect("B5: the stop was asked and is not verified (F4 slow), nothing written yet", s_asked["done"] == 1 and s_asked["pending"] == 1 and s_asked["verified"] == 0 and s_asked["events"] == 0 and s_asked["noted"] == 0, str(s_asked))
        expect("B5: a fresh table without a running Grid slot after the stop was asked: the wait is over and the lease tick writes the event itself, once", w_off == "0" and s["events"] == 1 and s["noted"] == 1 and s["verified"] == 0 and s["done"] == 1, f"{w_off} {s}")
        ask("MARK"), ask("RUN 60"), ask("MARK")
        expect("B5: the event stays one (noted once for the lease)", state()["events"] == 1, str(state()))
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25"), ask("SLOTTARGET 60"), ask("MARK")
        s = state()
        expect("B5: the slot's own target fell to the plan target after the stop was asked (the stop no longer applies): the same, one event", ask("WAIT") == "0" and s["events"] == 1 and s["noted"] == 1 and s["done"] == 1, str(s))
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 50")
        s_ok = state()
        ask("SLOTTARGET -1"), ask("MARK")
        s = state()
        expect("B5: a stop that is VERIFIED writes no event, although the table now shows no Grid slot (the normal end of a night)", s_ok["verified"] == 1 and s["verified"] == 1 and s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "0", f"{s_ok} {s}")
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25"), ask("LATCH"), ask("RUN 1"), ask("SLOTTARGET -1"), ask("MARK")
        s = state()
        expect("B5: under a recovery latch (an owner stop) the recovery machine owns the stop: the table change writes no event", s["latch"] == 1 and s["done"] == 1 and s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "0", str(s))
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25"), ask("SLOTOK 0"), ask("MARK")
        s = state()
        expect("B5: a table that is only unknown for a moment (the settings poll runs) changes nothing: still waited for, no event", s["done"] == 1 and s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "1", str(s))
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 10"), ask("SLOTTARGET -1"), ask("MARK")
        s = state()
        expect("B5: the stop was never asked (10 s into the stay) and the table says it does not apply: nothing was waited for, no event", s["done"] == 0 and s["events"] == 0 and s["noted"] == 0 and ask("WAIT") == "0", str(s))
        # B6 (review P96FW-4): the 60 s of the stay can fall in the seconds of every minute in which the slot table of the poll cache is unknown (the settings poll runs, about 6 s). The memory of the last fresh
        # table carries the mark's event then (FW-R1 exists for exactly this case); before this case nothing proved it: the mark could use the fresh table alone and every behaviour check still passed
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 57"), ask("SLOTOK 0"), ask("SKIP 3500"), ask("MARK")
        s = state()
        w_unknown = ask("WAIT")
        expect("B6: the 60 s of the stay fall in the unknown-table seconds: the memory of the last fresh table carries the event, the mark writes it once and the wait is over", w_unknown == "0" and s["events"] == 1 and s["noted"] == 1 and s["done"] == 1 and s["verified"] == 0, f"{w_unknown} {s}")
        ask("MARK"), ask("SLOTOK 1"), ask("RUN 5"), ask("MARK")
        expect("B6: ... and the event stays one when the table is back", state()["events"] == 1, str(state()))
        # B7 (review P96FW-4): the same for the event of the 17th lease tick (the budget of 16 is spent): sixteen short stays (the stop is never asked), then the 17th lease tick falls in the unknown-table seconds
        ask("INIT 60 100 30"), ask("ACTIVE 1")
        for _c in range(16):
            ask("SOC 60"), ask("RUN 10"), ask("MARK")
            ask("SOC 59"), ask("RUN 5")
        s16 = state()
        ask("SOC 60"), ask("RUN 2"), ask("SLOTOK 0"), ask("RUN 1"), ask("MARK")
        s = state()
        w17 = ask("WAIT")
        expect("B7: sixteen lease ticks at the target write no event yet", s16["hold"] == 16 and s16["events"] == 0 and s16["noted"] == 0, str(s16))
        expect("B7: the 17th lease tick falls in the unknown-table seconds: the memory carries the event of the spent budget, once, and the wait is over", w17 == "0" and s["hold"] == 17 and s["events"] == 1 and s["noted"] == 1 and s["done"] == 0, f"{w17} {s}")
        # B8 (review P96FW2-2): a LATCH WITH AN IDLE STAGE. The latch of the recovery machine (urm_latch) is true for an open stage, for a lost durable store and for the RAM latch of F4. An owner stop (the LATCH cases
        # of B4 and B5) sets the stage AND the latch together, so those cases cannot tell the latch check from the idle-stage check, and removing either one alone survived. A lost recovery store (a boot that could not
        # read the record) sets the latch while the stage stays IDLE: that alone proves the latch check of each block. The idle-stage check cannot be proven alone: urm_latch already contains "the stage is not IDLE",
        # so the check beside it is redundant by construction (guarded as text in main())
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25"), ask("DURLOST"), ask("PLAN 58"), ask("MARK")
        s = state()
        expect("B8: a lost recovery store (latch set, stage IDLE) after the stop was asked: the plan change writes no event", ask("STAGE") == "0" and s["latch"] == 1 and s["done"] == 1 and s["events"] == 0 and s["noted"] == 0, str(s))
        ask("INIT 60 100 90"), ask("ACTIVE 1"), ask("SOC 60"), ask("MARK"), ask("RUN 25"), ask("DURLOST"), ask("SLOTTARGET -1"), ask("MARK")
        s = state()
        expect("B8: ... and a fresh table that says the stop no longer applies writes no event", ask("STAGE") == "0" and s["latch"] == 1 and s["done"] == 1 and s["events"] == 0 and s["noted"] == 0, str(s))
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 5")
        w_before = ask("WAIT")
        ask("DURLOST")
        expect("B8: a lost recovery store releases the wait at once, as an owner stop does (case D): held before, released after, stage still IDLE", w_before == "1" and ask("STAGE") == "0" and state()["latch"] == 1 and ask("WAIT") == "0", f"{w_before} {state()}")
        # C: the stop does not apply (plan target at the slot's own target)
        ask("INIT 100 100 0"), ask("ACTIVE 1"), ask("SOC 100")
        ask("RUN 1")
        w1 = ask("WAIT")
        ask("RUN 40")
        s = state()
        expect("C: plan target equal to the slot's: nothing waits, F4 is never asked", w1 == "0" and ask("WAIT") == "0" and s["done"] == 0 and s["reg274"] == 1, str(s))
        # D: a recovery latch
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 10")
        w1 = ask("WAIT")
        ask("LATCH"), ask("RUN 1")
        expect("D: an owner stop (the latch) releases the wait at once", w1 == "1" and ask("WAIT") == "0" and state()["latch"] == 1)
        # E: no active lease / a locked lease
        ask("INIT 60 100 0"), ask("SOC 60")
        ask("RUN 5")
        expect("E: no active lease: nothing waits", ask("WAIT") == "0")
        ask("ACTIVE 1"), ask("LOCKED 1"), ask("RUN 2")
        expect("E: a locked lease: nothing waits", ask("WAIT") == "0")
        # F: SOC below the target / the target lost
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 59")
        ask("RUN 30")
        expect("F: below the target: nothing waits, nothing is asked", ask("WAIT") == "0" and state()["done"] == 0)
        ask("SOC 60"), ask("RUN 3")
        w1 = ask("WAIT")
        ask("SOC 58"), ask("RUN 2")
        expect("F: at the target it waits; a reading below it releases the wait", w1 == "1" and ask("WAIT") == "0")
        # G: slot table unknown
        ask("INIT 60 100 0"), ask("SLOTOK 0"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 30")
        expect("G: an unknown slot table: the stop does not apply, nothing waits, nothing is asked", ask("WAIT") == "0" and state()["done"] == 0)
        # H (review FW-R1): the slot table is unknown for a few seconds (the 60 s settings poll): the wait goes on the memory of the last fresh table, F4 is asked only on a fresh table
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60")
        ask("RUN 5")
        expect("H: the stop applied on a fresh table: remembered", state()["applies_have"] == 1)
        ask("SLOTOK 0"), ask("RUN 3")
        expect("H: the table unknown for 3 s: the wait holds on the memory", ask("WAIT") == "1", str(state()))
        ask("RUN 20")
        s = state()
        expect("H: the stop is NOT asked on the memory (28 s seen, table unknown for 23 s): F4 needs a fresh table", s["done"] == 0 and s["reg274"] == 1 and s["pending"] == 0, str(s))
        expect("H: ... and the wait still holds (60 s bound not reached)", ask("WAIT") == "1")
        ask("SLOTOK 1"), ask("RUN 2")
        expect("H: the table is back: the stop is asked now", state()["done"] == 1, str(state()))
        # H2: the memory ages out after 90 s
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 59")
        ask("RUN 5"), ask("SLOTOK 0"), ask("RUN 100"), ask("SOC 60"), ask("RUN 2")
        expect("H2: a memory older than 90 s is not believed: nothing waits", ask("WAIT") == "0", str(state()))
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 59")
        ask("RUN 5"), ask("SLOTOK 0"), ask("RUN 80"), ask("SOC 60"), ask("RUN 2")
        expect("H2: a memory 82 s old is still believed", ask("WAIT") == "1", str(state()))
        # H3: a fresh table that says "does not apply" is believed at once and erases the memory
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 5")
        ask("SLOTTARGET 60")
        expect("H3: a fresh table that says the stop does not apply is believed at once, even before the next one-second pass has erased the memory", ask("WAIT") == "0" and state()["applies_have"] == 1, str(state()))
        ask("RUN 2")
        expect("H3: ... and the next pass erases the memory", ask("WAIT") == "0" and state()["applies_have"] == 0, str(state()))
        ask("SLOTTARGET 100"), ask("SLOTOK 0"), ask("RUN 2")
        expect("H3: ... and when the table is unknown again the old memory is gone: nothing waits", ask("WAIT") == "0", str(state()))
        # H4: the lease closes: the memory goes with it
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 5")
        ask("ACTIVE 0"), ask("RUN 2")
        expect("H4: a closed lease keeps no memory and no wait clock", state()["applies_have"] == 0 and state()["wait_have"] == 0 and state()["seen"] == 0 and ask("WAIT") == "0", str(state()))
        ask("SOC 55"), ask("ACTIVE 1"), ask("SLOTOK 0"), ask("RUN 2"), ask("SOC 60"), ask("RUN 2")
        expect("H4: ... and the next lease starts with a clean slate (the old memory does not carry over: nothing waits on an unknown table)", state()["applies_have"] == 0 and ask("WAIT") == "0", str(state()))
        # I (review FW-R2): the lease tick notes the target as seen itself
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 55"), ask("RUN 3")
        expect("I: below the target the runtime has not seen it", state()["seen"] == 0)
        ask("MARK")
        expect("I: the lease tick's mark notes the target as seen at once and the wait holds", state()["seen"] == 1 and state()["wait_have"] == 1 and ask("WAIT") == "1", str(state()))
        ask("INIT 60 100 0"), ask("ACTIVE 0"), ask("SOC 60"), ask("RUN 2"), ask("MARK")
        expect("I: no active lease: the mark notes nothing", state()["seen"] == 0 and state()["wait_have"] == 0, str(state()))
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("LOCKED 1"), ask("SOC 55"), ask("RUN 2"), ask("MARK")
        expect("I: a locked lease: the mark notes nothing", state()["seen"] == 0 and state()["wait_have"] == 0, str(state()))
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 55"), ask("RUN 3"), ask("MARK"), ask("SOC 60")
        ask("RUN 56")
        w_a = ask("WAIT")
        ask("RUN 6")
        w_b = ask("WAIT")
        expect("I2: the 60 s bound counts from the mark (held at 59 s, released at 65 s)", w_a == "1" and w_b == "0", f"{w_a} {w_b} {state()}")
        # J (review FW-R5 and FW-R7): a reading that flaps around the target. Every stay at the target has its own 60 s (these are 10 s long, so the stop is never asked), and the lease ticks (every 15 s: MARK, then
        # WAIT) are held only 16 times in all: the 17th lease tick at the target ends the lease, whatever the reading does, and the event is written once
        ask("INIT 60 100 30"), ask("ACTIVE 1")
        waits, evs = [], []
        for _c in range(20):
            ask("SOC 60"), ask("RUN 10")
            ask("MARK")
            waits.append(ask("WAIT"))
            evs.append(state()["events"])
            ask("SOC 59"), ask("RUN 5")
        s = state()
        expect("J: flapping 10 s at the target, 5 s below: the lease is held at 16 lease ticks, then released for good, the event is written at the 17th tick (once), every tick counted", waits == ["1"] * 16 + ["0"] * 4 and evs == [0] * 16 + [1] * 4 and s["events"] == 1 and s["hold"] == 20 and s["noted"] == 1, f"{waits} {evs} {s}")
        # J1: stays of 1 s only (the stop is never asked): the same bound
        ask("INIT 60 100 30"), ask("ACTIVE 1")
        waits = []
        for _c in range(20):
            ask("SOC 60"), ask("RUN 1"), ask("MARK")
            waits.append(ask("WAIT"))
            ask("SOC 59"), ask("RUN 14")
        expect("J1: a one second stay at the target at every lease tick (the pass sees it for one second only) is held at 16 ticks and not at the 17th", waits == ["1"] * 16 + ["0"] * 4 and state()["events"] == 1, f"{waits} {state()}")
        # J2 (review FW-R7): ONE early stay at the target (15 s, so the 20 s debounce is not reached), a dip of 55, 70 or 300 s, then the battery really arrives: the lease is held again and the stop happens
        for dip in (55, 70, 300):
            ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 15"), ask("MARK")
            w_early = ask("WAIT")
            ask("SOC 59"), ask("RUN " + str(dip))
            expect(f"J2 dip {dip}: the dip released the stay (nothing is asked, the wait clock is gone)", state()["done"] == 0 and state()["wait_have"] == 0 and state()["seen"] == 0, str(state()))
            ask("SOC 60"), ask("RUN 15"), ask("MARK")
            w_arrive = ask("WAIT")
            held = []
            for _k in range(8):
                ask("RUN 15"), ask("MARK")
                held.append((ask("WAIT"), state()["verified"]))
                if state()["verified"]:
                    break
            s = state()
            expect(f"J2 dip {dip}: held at the early reading and held again when the battery arrives (a new stay with its own 60 s), the stop is asked and VERIFIED, nothing noted",
                   w_early == "1" and w_arrive == "1" and s["verified"] == 1 and s["reg274"] == 0 and s["events"] == 0 and s["noted"] == 0 and all(w == "1" for w, v in held if not v), f"{w_early} {w_arrive} {held} {s}")
        # J3 (review FW-R7): a wait that ran out unverified is over for the lease: a later stay does not wait again (the table is unknown, so the stop was never asked and the 60 s of the stay ran out)
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 3"), ask("SLOTOK 0"), ask("RUN 60")
        s = state()
        expect("J3: the first stay ran out unverified (60 s, the stop could not be asked on an unknown table): the event is written once and the wait is over", s["noted"] == 1 and s["events"] == 1 and s["done"] == 0 and ask("WAIT") == "0", str(s))
        ask("SOC 59"), ask("RUN 2"), ask("SOC 60"), ask("RUN 1"), ask("MARK")
        expect("J3: ... a new stay does not wait again (the NOT_VERIFIED of the lease was written; the lease ends as before)", ask("WAIT") == "0" and state()["events"] == 1 and state()["wait_have"] == 1, str(state()))
        # J4: every lease tick at the target is counted, also after the stop was asked
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60")
        for _k in range(6):
            ask("RUN 15"), ask("MARK")
        s = state()
        expect("J4: six lease ticks at the target are six counts, also after the stop was asked (the bound of 16 holds whatever the state of the stop)", s["hold"] == 6 and s["done"] == 1, str(s))
        # J5: the counter is per lease: it is cleared when the lease closes, so the next lease gets its own 16 ticks
        ask("ACTIVE 0"), ask("RUN 2")
        expect("J5: the lease closes: the counter and the stay are cleared", state()["hold"] == 0 and state()["wait_have"] == 0, str(state()))
        ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 3"), ask("MARK")
        expect("J5: the next lease counts from one again and waits", state()["hold"] == 1 and ask("WAIT") == "1", str(state()))
        # J7: the count saturates at 255 (it never wraps round to a small number that would hold the lease again)
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 2")
        for _k in range(300):
            ask("MARK")
        expect("J7: 300 lease ticks at the target: the count stops at 255 and the wait is over", state()["hold"] == 255 and ask("WAIT") == "0", str(state()))
        # J8: the bound of 16 lease ticks does not depend on the event: when the 17th tick finds the stop not applicable (the table unknown for longer than its memory) no event is written, and the wait is
        # nevertheless over once the table is back
        ask("INIT 60 100 30"), ask("ACTIVE 1")
        for _c in range(16):
            ask("SOC 60"), ask("RUN 10"), ask("MARK")
            ask("SOC 59"), ask("RUN 5")
        ask("SLOTOK 0"), ask("RUN 100")
        ask("SOC 60"), ask("RUN 3"), ask("MARK")
        w17 = ask("WAIT")
        ask("SLOTOK 1"), ask("RUN 3")
        expect("J8: the 17th lease tick at the target with an unknown table writes no event, and the wait is still over when the table is back (the count is the bound, not the event)",
               w17 == "0" and state()["hold"] == 17 and state()["events"] == 0 and state()["noted"] == 0 and ask("WAIT") == "0", f"{w17} {state()}")
        # J6: the mark counts only a tick of an open, unlocked lease with a plan target
        ask("INIT 60 100 0"), ask("ACTIVE 0"), ask("SOC 60"), ask("RUN 2"), ask("MARK")
        expect("J6: no active lease: the mark counts nothing", state()["hold"] == 0, str(state()))
        ask("INIT 60 100 0"), ask("ACTIVE 1"), ask("LOCKED 1"), ask("SOC 60"), ask("RUN 2"), ask("MARK")
        expect("J6: a locked lease: the mark counts nothing", state()["hold"] == 0, str(state()))
        ask("INIT 0 100 0"), ask("ACTIVE 1"), ask("SOC 60"), ask("RUN 2"), ask("MARK")
        expect("J6: no plan target: the mark counts nothing", state()["hold"] == 0, str(state()))
        # K: a change of the plan's target restarts the wait
        ask("INIT 60 100 30"), ask("ACTIVE 1"), ask("SOC 80")
        ask("RUN 10")
        ask("PLAN 70"), ask("RUN 52")
        w_b = ask("WAIT")
        ask("RUN 15")
        w_c = ask("WAIT")
        expect("K: a new plan target (before the stop is asked) restarts the 60 s wait: still held 62 s after the first sighting, released 77 s after it", w_b == "1" and w_c == "0", f"{w_b} {w_c} {state()}")
    finally:
        c.close()
    return bad


# ---------------------------------------------------------------------------------------------------------------------------------------
# [2] the joined chain: the real lease tick (YAML source, _gentle_sim) + the real runtime (C++ process) in lockstep
# ---------------------------------------------------------------------------------------------------------------------------------------
E0 = 1_790_000_000
WINDOW_S = 5 * 3600
F4_VERIFIED_STATE = 2  # F4_STATE = NONE, PENDING, VERIFIED, UNCONFIRMED (registry/ecco_r1_contract.py); read AFTER the lease closed, when the runtime's own once-per-lease flags are reset


class RealR1(ds.R1PassThrough):
    """The transparent runtime of the legacy scenarios, except the two calls this suite joins to the real runtime."""

    kReraiseStepA = 20
    kReraiseStableTicks = 20

    def __init__(self, cosim):
        super().__init__()
        self.cosim = cosim
        self.raise_log = []  # (allowed, F4 pending at that moment) of every register 230 raise the lease asked the real gate for

    def r1_reraise_track(self, ok, ct_ok, mean_w, latest_w, ceiling_w, rise_w, since_s):
        return 0

    def r1_reraise_target(self, plan, v, floor):
        return 0

    def r1_reraise_request(self, plan, v, forced, ok, floor):
        return int(plan)  # transparent: the plan's request goes to check_request exactly as before RR1

    def r1_target_stop_mark(self, rt, f):
        self._note("r1_target_stop_mark")
        self.cosim.ask("MARK")

    def r1_target_stop_wait(self, rt, f):
        self._note("r1_target_stop_wait")
        return self.cosim.ask("WAIT") == "1"

    def r1_legacy_raise_230(self, rt, f, live_a, target_a, restore_path, grid_active=True):
        self._note("r1_legacy_raise_230", int(live_a), int(target_a), bool(restore_path))
        allowed, reason = self.cosim.ask(f"RAISE {int(live_a)} {int(target_a)} {1 if restore_path else 0}").split()
        self.raise_log.append((allowed == "1", self.cosim.ask("STATE").split()[1] == "1"))
        bag = self._Bag()
        bag.allowed = allowed == "1"
        bag.reason = int(reason)
        return bag


class Rig:
    """One simulated dongle + inverter (the shape of test_gentle_charge_executor.Rig, which runs on import and so cannot be imported) with the real runtime process attached."""

    def __init__(self, fw: dict, exe: Path, plan_target: int, slot_target: int, fail_reads: int = 0):
        self.sim = gs.GentleSim(fw)
        s = self.sim
        s.bank.update({210: 185, 230: 185})
        s.epoch = E0
        s.g["ntp_synced"] = True
        for n, v in dict(configuration_online=True, ecco_grid_connected=True).items():
            s.ent(n).set(v)
        s.ent("gentle_charge_write_enable").set(False)
        s.ent("gentle_charge_recovery_arm").set(False)
        s.ent("ecco_inverter_warning").set(ds.CStr("00000000"))
        s.ent("ecco_inverter_fault").set(ds.CStr("0000000000000000"))
        s.ent("ecco_battery_voltage").set(52.0)
        for n in fw["number"]:
            if n.get("id") in ("gentle_charge_max_current_a", "gentle_charge_min_current_a"):
                s.ent(n["id"]).set(float(n["initial_value"]))
        self.soc, self.grid, self.batt = 30.0, 2000.0, -8000.0
        self.seq = 0
        self.window_end = E0 + WINDOW_S
        self.aim = self.window_end - 3600
        self.plan_target = plan_target
        self.cosim = H.Interactive(exe)
        self.cosim.ask(f"INIT {plan_target} {slot_target} {fail_reads}")
        s.D.r1 = RealR1(self.cosim)
        self.tele()

    def close(self):
        self.cosim.close()

    def tele(self, soc=None):
        self.soc = self.soc if soc is None else soc
        s = self.sim
        s.ent("ecco_battery_soc").set(self.soc)
        s.ent("ecco_grid_ct_power").set(self.grid)
        s.ent("ecco_battery_power").set(self.batt)
        ms = s.millis()
        s.g["dump_soc_last_update_ms"] = ms or 1
        s.g["dump_grid_last_update_ms"] = ms or 1
        s.g["dump_bp_last_ms"] = ms or 1

    def lease_active(self) -> bool:
        g = self.sim.g
        return bool(g["gentle_snapshot_valid"] and g["gentle_active_persisted"] and not g["gentle_restore_requested"] and not g["gentle_holding"])

    def plan(self, req=0):
        self.seq += 1
        self.sim.run_api_action("gentle_charge_set_plan", target_soc=self.plan_target, aim_epoch=self.aim, window_end_epoch=self.window_end, ceiling_a=0, floor_a=0,
                                request_current_a=req, plan_seq=self.seq, import_ceiling_w=0)

    def start(self):
        self.plan(0)
        self.sim.turn_on_switch("gentle_charge_write_enable")
        self.sim.execute("gentle_charge_start")

    def step(self, seconds=15, soc=None, late_soc=None, table_unknown_s=0, skip_s=0):
        """One lease tick: the runtime runs `seconds` one-second ticks first (facts from the lease), then the real lease tick runs against the same clock.
        late_soc: a battery frame that lands AFTER the runtime's last one-second pass and before the lease tick (review FW-R2); the runtime does not see it, the lease tick does.
        table_unknown_s: the slot table of the poll cache is unknown for the last that many seconds before the lease tick and at the tick itself (the 60 s settings poll, review FW-R1).
        skip_s: the clock runs on for the last that many seconds WITHOUT a one-second pass of the runtime (the lease tick can fall in the second before the pass, review FW-R10)."""
        if soc is not None:
            self.soc = soc
        self.cosim.ask(f"SOC {int(round(self.soc))}")
        self.cosim.ask(f"ACTIVE {1 if self.lease_active() else 0}")
        self.cosim.ask(f"RUN {seconds - table_unknown_s - skip_s}")
        if table_unknown_s:
            self.cosim.ask("SLOTOK 0")
            self.cosim.ask(f"RUN {table_unknown_s}")
        if skip_s:
            self.cosim.ask(f"SKIP {skip_s * 1000}")
        self.sim.now_ms += int(seconds * 1000)
        self.sim.epoch += int(seconds)
        if late_soc is not None:
            self.soc = late_soc
        self.tele()
        self.sim.execute("gentle_charge_tick")
        if table_unknown_s:
            self.cosim.ask("SLOTOK 1")

    def state(self) -> dict:
        v = self.cosim.ask("STATE").split()
        return dict(f4=int(v[0]), pending=int(v[1]), done=int(v[2]), seen=int(v[3]), noted=int(v[4]), verified=int(v[5]), reg274=int(v[6]), events=int(v[7]), latch=int(v[8]), wait_have=int(v[9]), applies_have=int(v[10]), hold=int(v[11]))

    def writes230(self):
        return [v[0] for k, a, v, o in self.sim.modbus_log if k == "write" and a == 230]

    def status(self) -> str:
        return str(self.sim.ent("gentle_charge_status").state)

    @property
    def g(self):
        return self.sim.g


def night(fw, exe, plan_target=60, slot_target=100, fail_reads=0, max_ticks=14, unknown_ticks=(), late_first=False):
    """A started lease; 30 % for a minute, then the battery reaches the plan target. Returns the rig and a log of (tick index, lease active, status, runtime state) per tick.
    unknown_ticks: the lease ticks (1 = the first at the target) at which the slot table is unknown for the last 6 s (review FW-R1); late_first: the first reading at the target lands after the
    runtime's last pass and before the first lease tick (review FW-R2)."""
    r = Rig(fw, exe, plan_target, slot_target, fail_reads)
    pre = float(plan_target - 5)   # the battery climbs by 5 points at most between two ticks: a bigger jump would end the lease as a SOC JUMP, which is a different end
    r.tele(soc=pre)
    r.start()
    assert r.g["gentle_active_persisted"], r.status()
    r.plan(150)          # the plan lowers register 230 to 150 A: the end of the lease must raise it back to the original 185 A through the gate
    r.step(15, soc=pre)
    assert r.writes230() == [150], r.writes230()
    r.step(15, soc=pre)
    log = []
    for i in range(max_ticks):
        if late_first and i == 0:
            r.step(15, soc=pre, late_soc=float(plan_target))
        else:
            r.step(15, soc=float(plan_target), table_unknown_s=6 if (i + 1) in unknown_ticks else 0)
        st = r.state()
        log.append((i + 1, r.lease_active(), r.status(), st, bool(r.g["gentle_restore_requested"]), bool(r.g["r1_gate_held"])))
        if not r.g["gentle_snapshot_valid"]:
            break
    # the lease is closed: the runtime's one-second tick goes on without an active lease (nothing may be asked for a lease that no longer exists)
    r.cosim.ask("ACTIVE 0")
    r.cosim.ask("RUN 60")
    return r, log


def clean_night(r, lg) -> bool:
    """A night that ends as designed: the lease ended, the Grid tick of slot 1 was cleared and F4 is VERIFIED (the charge stopped at the target), register 230 came back exactly, nothing noted."""
    first_end = next((i for i, a, st_, s, rr, gh in lg if not a), None)
    if first_end is None:
        return False
    s = next(s for i, a, st_, s, rr, gh in lg if i == first_end)
    return s["verified"] == 1 and s["reg274"] == 0 and r.status() == gm.kStatusRestoredOk and r.g["gentle_snapshot_valid"] is False and r.writes230() == [150, 185] and r.state()["events"] == 0


def dip_night(fw, exe, dip_steps, plan_target=60, slot_target=100, fail_reads=0, max_ticks=14):
    """The night of review FW-R7: ONE early lease tick at the target (the battery reads at the target for 15 s: the 20 s debounce is not reached), then the battery reads one point below it for the lease ticks of
    dip_steps (seconds each), then it really arrives and stays. Returns the rig and the log of the ticks after the dip, like night()."""
    r = Rig(fw, exe, plan_target, slot_target, fail_reads)
    pre = float(plan_target - 5)
    r.tele(soc=pre)
    r.start()
    assert r.g["gentle_active_persisted"], r.status()
    r.plan(150)
    r.step(15, soc=pre)
    assert r.writes230() == [150], r.writes230()
    r.step(15, soc=pre)
    r.step(15, soc=float(plan_target))
    assert r.lease_active() and r.state()["seen"] == 1 and r.state()["done"] == 0, (r.lease_active(), r.state())   # the early reading is held, the stop is not yet asked
    for s in dip_steps:
        r.step(s, soc=float(plan_target - 1))
        assert r.lease_active(), (s, r.status())
    log = []
    for i in range(max_ticks):
        r.step(15, soc=float(plan_target))
        st = r.state()
        log.append((i + 1, r.lease_active(), r.status(), st, bool(r.g["gentle_restore_requested"]), bool(r.g["r1_gate_held"])))
        if not r.g["gentle_snapshot_valid"]:
            break
    r.cosim.ask("ACTIVE 0")
    r.cosim.ask("RUN 60")
    return r, log


DIPS = {55: (15, 15, 15, 10), 70: (15, 15, 15, 15, 10), 300: tuple([15] * 20)}


def skip_night(fw, exe, plan_target=60, slot_target=100):
    """The night of review FW-R10: the first reading at the target lands after the runtime's last pass and before the first lease tick (the mark itself opens the stay), the stop is slow (F4 does not verify), and
    the lease tick 60 s into the stay is the first to see the 60 s: the clock of its last two seconds ran on without a one-second pass. Returns the rig, the lease state after each of the five ticks at the target
    and the number of NOT_VERIFIED events written before the fifth tick."""
    r = Rig(fw, exe, plan_target, slot_target, 40)
    pre = float(plan_target - 5)
    r.tele(soc=pre)
    r.start()
    assert r.g["gentle_active_persisted"], r.status()
    r.plan(150)
    r.step(15, soc=pre)
    r.step(15, soc=pre)
    ticks = []
    r.step(15, soc=pre, late_soc=float(plan_target))   # tick 1: the mark opens the stay (the pass did not see the target)
    ticks.append(r.lease_active())
    for _k in range(3):
        r.step(15, soc=float(plan_target))              # ticks 2 to 4: 15, 30 and 45 s into the stay
        ticks.append(r.lease_active())
    before = r.state()["events"]
    r.step(15, soc=float(plan_target), skip_s=2)        # tick 5: 60 s into the stay, no pass in the last two seconds
    ticks.append(r.lease_active())
    return r, ticks, before


def main() -> None:
    cxx = H.find_cxx()
    tmp = H.tmpdir("fw25_tstop_")
    try:
        print("[1] the real runtime, second by second")
        exe = tmp / "fw25_target_stop_harness.exe"
        r = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [H.INCLUDE], exe)
        check("the harness builds with -Wall -Wextra -Wpedantic -Werror", r.returncode == 0, r.stderr.decode("utf-8", "replace")[:800])
        if r.returncode != 0:
            CHK.finish("fw25 target stop")
        bad = direct(exe)
        check("every direct scenario holds (timeline, 20 s debounce kept, 60 s bound, one event, held restore, latch, locked, unknown slot, below the target, not applicable)", not bad, "; ".join(bad))

        print("[2] the real lease tick joined to the real runtime")
        fix_fw = ds.load_firmware_text(LIVE_TEXT)
        assert LIVE_TEXT.count(WAIT_BLOCK) == 1, "the fix block of the lease tick must occur exactly once"
        old_text = LIVE_TEXT.replace(WAIT_BLOCK, "")
        old_fw = ds.load_firmware_text(old_text)

        # J1: a healthy night at a lowered target
        rf, lf = night(fix_fw, exe)
        first_end = next((i for i, a, st_, s, rr, gh in lf if not a), None)
        held = [i for i, a, st_, s, rr, gh in lf if a and s["seen"] == 1 and not s["verified"]]
        check("J1 fixed firmware: the lease is NOT ended while the stop is being asked and verified (ticks at 15 s and 30 s hold the lease ACTIVE)", len(held) >= 1 and first_end is not None and first_end > held[0],
              str([(i, a, s["done"], s["verified"]) for i, a, st_, s, rr, gh in lf]))
        end_state = next(s for i, a, st_, s, rr, gh in lf if i == first_end)
        check("J1 ...and when the lease ends the Grid tick of the slot is cleared and F4 is VERIFIED (the charge stops at the target, not at the slot's 100 %)", end_state["verified"] == 1 and end_state["reg274"] == 0, str(end_state))
        check("J1 ...the lease then restores register 230 exactly (150 A back to 185 A through the gate, which passed once F4 had verified) and closes cleanly", rf.status() == gm.kStatusRestoredOk and rf.g["gentle_snapshot_valid"] is False and rf.writes230() == [150, 185], f"{rf.status()} {rf.writes230()}")
        check("J1 ...the end cause is the plan target and nothing was noted as unverified", rf.state()["events"] == 0)
        rf.close()
        # the defect, reproduced on the firmware before the fix
        ro, lo = night(old_fw, exe)
        end_old = ro.state()
        check("J1 BEFORE the fix: the lease ends on the FIRST reading at the target (it is not active after the first tick, the lease is closed) and F4 is never asked: the Grid tick of slot 1 stays set (DUMP/Gentle: the slot would charge on to its own target)",
              len(lo) == 1 and lo[0][1] is False and ro.g["gentle_snapshot_valid"] is False, str([(i, a, s["done"]) for i, a, st_, s, rr, gh in lo]))
        check("J1 BEFORE the fix: no stop was asked at all and register 274 still holds the Grid tick", end_old["done"] == 0 and end_old["verified"] == 0 and end_old["reg274"] == 1, str(end_old))
        ro.close()

        # J2: a slow F4 (8 failed reads): the lease holds 60 s, ends as before, its restore is HELD by the gate while F4 runs, then completes
        rs, ls = night(fix_fw, exe, fail_reads=14, max_ticks=30)
        raises = rs.sim.D.r1.raise_log
        first_end = next((i for i, a, st_, s, rr, gh in ls if not a), None)
        held_ticks = [i for i, a, st_, s, rr, gh in ls if a]
        refused = [pend for ok_, pend in raises if not ok_]
        granted = [pend for ok_, pend in raises if ok_]
        check("J2 slow F4: the lease is held at least until 60 s after the target was first seen (ticks 1-4 at 15 s) and ends before 90 s", first_end is not None and 5 <= first_end <= 6 and held_ticks and held_ticks[-1] == first_end - 1,
              str([(i, a, s["done"], s["verified"], s["noted"]) for i, a, st_, s, rr, gh in ls]))
        check("J2 ...the event NOT_VERIFIED was written once when the wait ran out", rs.state()["events"] == 1)
        check("J2 ...the lease's restore is then HELD by the gate while F4 still runs (nothing written to register 230 meanwhile, asked again every 15 s), never forced", len(refused) >= 1 and all(refused) and granted == [False] and rs.writes230() == [150, 185],
              f"the gate's answers (allowed, F4 pending): {raises}; writes {rs.writes230()}")
        check("J2 ...and it completes only AFTER F4 is verified (Grid tick cleared first, then register 230 back to 185), with the exact restore", rs.state()["f4"] == F4_VERIFIED_STATE and rs.state()["pending"] == 0 and rs.state()["reg274"] == 0 and rs.status() == gm.kStatusRestoredOk and rs.g["gentle_snapshot_valid"] is False,
              f"{rs.state()} {rs.status()}")
        rs.close()

        # J3: the stop does not apply: nothing changes
        rc, lc = night(fix_fw, exe, plan_target=100, slot_target=100)
        check("J3 plan target equal to the slot's own: the lease ends at the first reading at the target exactly as before, no stop is asked", lc[0][0] == 1 and (not lc[0][1] or not rc.g["gentle_snapshot_valid"]) and rc.state()["done"] == 0, str([(i, a) for i, a, st_, s, rr, gh in lc]))
        rc.close()

        # J4: the owner's END is never held
        r4 = Rig(fix_fw, exe, 60, 100)
        r4.tele(soc=55.0)
        r4.start()
        r4.step(15, soc=55.0)
        r4.step(15, soc=60.0)
        was_active = r4.lease_active()
        r4.sim.execute("gentle_charge_request_end", {"cause": gm.R_END_OWNER})
        r4.step(15, soc=60.0)
        check("J4 the owner's END during the wait is not held: the lease ends and restores", was_active and not r4.g["gentle_snapshot_valid"] and r4.status() == gm.kStatusRestoredOk, f"{was_active} {r4.status()}")
        r4.close()

        # J5: a recovery latch (owner stop) during the wait: the wait is released at once
        r5 = Rig(fix_fw, exe, 60, 100)
        r5.tele(soc=55.0)
        r5.start()
        r5.step(15, soc=55.0)
        r5.step(15, soc=60.0)
        w_before = r5.cosim.ask("WAIT")
        r5.cosim.ask("LATCH")
        r5.cosim.ask("RUN 1")
        check("J5 an owner stop during the wait releases it at once (the recovery manager owns the machine)", w_before == "1" and r5.cosim.ask("WAIT") == "0", w_before)
        r5.close()

        # J6 (review FW-R1): the slot table is unknown (the 60 s settings poll) at the FIRST lease tick at the target, at the SECOND, and at both: the stop still happens
        # (an F4 that needs 6 failed reads before it works keeps the stop pending over the first three lease ticks, so that the second and third tick have something to hold)
        rb, lb = night(fix_fw, exe, fail_reads=6)
        base_active = [a for i, a, st_, s, rr, gh in lb]
        check("J6 baseline (table always known, slow F4): held over the first three lease ticks and ended cleanly at the fourth", base_active == [True, True, True, False] and clean_night(rb, lb), str([(i, a, s["done"], s["verified"], s["reg274"]) for i, a, st_, s, rr, gh in lb]))
        rb.close()
        for label, unk in (("first", (1,)), ("second", (2,)), ("third", (3,)), ("first and second", (1, 2)), ("first, second and third", (1, 2, 3))):
            r6, l6 = night(fix_fw, exe, fail_reads=6, unknown_ticks=unk)
            check(f"J6 the slot table is unknown at the {label} lease tick at the target: exactly the same night as with a known table (held while the stop runs, the Grid tick cleared and F4 verified, then the exact restore)",
                  [a for i, a, st_, s, rr, gh in l6] == base_active and clean_night(r6, l6), str([(i, a, s["done"], s["verified"], s["reg274"]) for i, a, st_, s, rr, gh in l6]))
            r6.close()
        r6, l6 = night(fix_fw, exe, unknown_ticks=(1,))
        check("J6 ...and with a quick F4 and an unknown table at the very first tick at the target the stop is still asked and verified (the first tick ended the lease before this fix)", clean_night(r6, l6) and l6[0][1] is True, str([(i, a, s["done"], s["verified"], s["reg274"]) for i, a, st_, s, rr, gh in l6]))
        r6.close()
        # the same night without the memory: the lease ends at the unknown table (the defect the review found)
        # J7 (review FW-R2): the first battery frame at the target lands between the runtime's last pass and the lease tick
        r7, l7 = night(fix_fw, exe, late_first=True)
        check("J7 the first frame at the target lands after the runtime's last pass and before the lease tick: the lease is held at that tick and the stop happens (the old text ended the lease there)",
              clean_night(r7, l7) and l7[0][1] is True, str([(i, a, s["done"], s["verified"], s["reg274"]) for i, a, st_, s, rr, gh in l7]))
        r7.close()
        # J8 (review FW-R5 and FW-R7, joined): the battery reads at the target, one point below it, at the target ... for ever: every stay is its own 60 s, and the lease is held for 16 lease ticks at the target in all
        # (32 ticks of the night here): the 17th tick at the target ends the lease, whatever the reading does (before FW-R7 the lease ended at the 4th tick of a flapping reading and, with a dip, at once)
        r8 = Rig(fix_fw, exe, 60, 100, 40)
        r8.tele(soc=55.0)
        r8.start()
        r8.plan(150)
        r8.step(15, soc=55.0)
        ends = []
        for k in range(40):
            r8.step(15, soc=60.0 if k % 2 == 0 else 58.0)
            ends.append(r8.lease_active())
            if not r8.g["gentle_snapshot_valid"]:
                break
        check("J8 a reading that flaps around the target (60, 58, 60, 58 ...) holds the lease for 16 lease ticks at the target and not one more: it is active up to the 32nd step and has ended at the 33rd (the 17th reading at the target); the NOT_VERIFIED event was written once",
              len(ends) >= 33 and all(ends[:32]) and ends[32] is False and r8.state()["events"] == 1, f"{ends} {r8.state()}")
        r8.close()
        # J9 (review FW-R7, joined): one early reading at the target, a dip of 55, 70 or 300 s, then the battery really arrives: the lease is held again, the stop happens, the night ends cleanly
        for dip, steps in DIPS.items():
            r9, l9 = dip_night(fix_fw, exe, steps)
            check(f"J9 early reading at the target, then a dip of {dip} s, then the battery arrives: the lease is held again at the first tick and ends only after the Grid tick is cleared and F4 is VERIFIED (the exact restore, nothing noted)",
                  clean_night(r9, l9) and l9[0][1] is True, str([(i, a, s["done"], s["verified"], s["reg274"], s["hold"]) for i, a, st_, s, rr, gh in l9]))
            r9.close()
        # J10 (review FW-R10, joined): the lease tick is the first to see the 60 s of the stay (the mark opened it, the last second had no pass): the lease ends as before and the event is written, once
        r10, ticks10, before10 = skip_night(fix_fw, exe)
        check("J10 the lease tick that is the first to see 60 s of the stay writes the NOT_VERIFIED event itself: held at 15, 30 and 45 s, ended at 60 s, one event (before FW-R10 the lease ended with no event)",
              ticks10 == [True, True, True, True, False] and before10 == 0 and r10.state()["events"] == 1 and r10.state()["noted"] == 1 and r10.state()["verified"] == 0, f"{ticks10} {before10} {r10.state()}")
        r10.close()

        print("[3] mutation")
        survivors = []
        # the lease tick: the wait removed
        mfw = ds.load_firmware_text(LIVE_TEXT.replace(WAIT_CALL, ""))
        rm, lm = night(mfw, exe)
        killed = not (rm.state()["f4"] == F4_VERIFIED_STATE and rm.state()["reg274"] == 0)
        rm.close()
        if not killed:
            survivors.append("the lease tick no longer calls the wait")
        # the lease tick: the wait result ignored
        mfw = ds.load_firmware_text(LIVE_TEXT.replace(WAIT_CALL, "            if (ecco_r1::r1_target_stop_wait(ecco_r1::r1_rt(), r1w)) t.target_reached = true;\n"))
        rm, lm = night(mfw, exe)
        killed = not (rm.state()["f4"] == F4_VERIFIED_STATE and rm.state()["reg274"] == 0)
        rm.close()
        if not killed:
            survivors.append("the lease tick ends the lease while it should wait (inverted)")
        # the lease tick: the mark removed (review FW-R2): the late frame is missed again
        mfw = ds.load_firmware_text(LIVE_TEXT.replace(MARK_CALL, ""))
        rm, lm = night(mfw, exe, late_first=True)
        killed = not clean_night(rm, lm)
        rm.close()
        if not killed:
            survivors.append("the lease tick no longer notes the target itself")
        src = (H.INCLUDE / "ecco_r1_runtime.h").read_text(encoding="utf-8")
        # review P96FW2-2: the idle-stage test beside each latch check of the mark and the wait is redundant by construction (urm_latch already contains it), so removing it alone cannot change any behaviour and
        # there is no case that could prove it alone. This guard fails when that stops being true; each of those checks would then need a case of its own
        urm_latch_def = "inline bool urm_latch(const UrmMachine &m) { return m.stage != UST_IDLE || m.durable_lost || m.f4.latch_ram; }"
        if (H.INCLUDE / "ecco_urm.h").read_text(encoding="utf-8").count(urm_latch_def) != 1:
            survivors.append("urm_latch no longer contains the idle-stage test, so the idle-stage checks beside the latch checks are no longer redundant and need cases of their own (stale test)")
        # the runtime without the memory of the slot table (review FW-R1): the joined night with an unknown table at the first tick must fail
        mem_old = "  return rt.target_applies_have && f.plan_target != 0 && rt.target_applies_plan == f.plan_target && elapsed_ms(f.now_ms, rt.target_applies_ms) <= kTargetAppliesMemoryMs;"
        if src.count(mem_old) != 1:
            survivors.append("the memory text does not occur exactly once (stale test)")
        else:
            inc = H.private_copy(tmp, "memj")
            H.mutate(inc, "ecco_r1_runtime.h", mem_old, "  return false;")
            mexe = tmp / "memj.exe"
            br = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [inc], mexe)
            if br.returncode == 0:
                rm, lm = night(fix_fw, mexe, unknown_ticks=(1,))
                killed = not clean_night(rm, lm)
                rm.close()
                if not killed:
                    survivors.append("the joined night with an unknown slot table at the first tick survives the removal of the memory")
                rm, lm = night(fix_fw, mexe, fail_reads=6, unknown_ticks=(2,))
                killed = [a for i, a, st_, s, rr, gh in lm] != base_active
                rm.close()
                if not killed:
                    survivors.append("the joined night with a slow stop and an unknown slot table at the second tick survives the removal of the memory")
            H.cleanup(inc)
        # the runtime that does not restart the stay when the reading leaves the target (the build before FW-R7): the joined dip nights must fail
        stay_old = "    rt.target_wait_have = false;  // FW-R7: the stay at the target is over: the next sighting starts a new stay with its own 60 s\n    rt.target_seen = false;\n    return false;\n  }\n  r1_target_note_seen(rt, f);"
        if src.count(stay_old) != 1:
            survivors.append("the stay-restart text does not occur exactly once (stale test)")
        else:
            inc = H.private_copy(tmp, "stayj")
            H.mutate(inc, "ecco_r1_runtime.h", stay_old, "    rt.target_seen = false;\n    return false;\n  }\n  r1_target_note_seen(rt, f);")
            sexe = tmp / "stayj.exe"
            br = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [inc], sexe)
            if br.returncode == 0:
                for dip, steps in DIPS.items():
                    rm, lm = dip_night(fix_fw, sexe, steps)
                    killed = not clean_night(rm, lm)
                    rm.close()
                    if not killed:
                        survivors.append(f"the joined dip night of {dip} s survives the removal of the stay restart")
            H.cleanup(inc)
        # the runtime whose mark writes no event (the build before FW-R10): the joined night with a lease tick that is the first to see 60 s must fail
        mark_event = '    r1_event(rt, f.now_ms, "F4", "TARGET_REACHED", "NOT_VERIFIED", "planned stop not verified within 60 s of one stay (seen by the lease tick): the lease ends as before");\n'
        if src.count(mark_event) != 1:
            survivors.append("the mark event text does not occur exactly once (stale test)")
        else:
            inc = H.private_copy(tmp, "markj")
            H.mutate(inc, "ecco_r1_runtime.h", mark_event, "    (void) 0;\n")
            kexe = tmp / "markj.exe"
            br = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [inc], kexe)
            if br.returncode == 0:
                rm, tk, bf = skip_night(fix_fw, kexe)
                killed = rm.state()["events"] != 1
                rm.close()
                if not killed:
                    survivors.append("the joined night with a late lease tick survives the removal of the mark's event")
            H.cleanup(inc)
        mutants = [
            ("a locked lease still waits", "  if (!f.gentle_active || f.gentle_locked) return false;\n  if (!r1_planned_stop_applies_or_remembered(rt, f)) return false;", "  if (!f.gentle_active) return false;\n  if (!r1_planned_stop_applies_or_remembered(rt, f)) return false;"),
            ("the wait ignores whether the stop applies", "  if (!r1_planned_stop_applies_or_remembered(rt, f)) return false;  // (a stay at the target is open exactly when target_wait_have is set: it is set and cleared together with target_seen)\n", ""),
            ("the wait holds under the recovery latch and episode", "  if (urm_latch(rt.urm) || rt.urm.stage != UST_IDLE) return false;\n  if (rt.target_stop_noted", "  if (rt.target_stop_noted"),
            ("the wait has no time bound", "  if (!rt.target_wait_have || rt.target_wait_plan != f.plan_target || elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u) return false;\n  return !r1_target_stop_verified(rt);", "  return !r1_target_stop_verified(rt);"),
            ("the bound counts from the last sighting, not the first (review FW-R5)", "elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u) return false;\n  return !r1_target_stop_verified(rt);", "elapsed_ms(f.now_ms, rt.target_seen_ms) >= kTargetStopWaitS * 1000u) return false;\n  return !r1_target_stop_verified(rt);"),
            ("the wait clock restarts at every sighting (review FW-R5)", "  if (!rt.target_wait_have || rt.target_wait_plan != f.plan_target) {\n    rt.target_wait_have = true;", "  if (true) {\n    rt.target_wait_have = true;"),
            ("a new plan target does not restart the wait clock", "  if (!rt.target_wait_have || rt.target_wait_plan != f.plan_target) {\n    rt.target_wait_have = true;", "  if (!rt.target_wait_have) {\n    rt.target_wait_have = true;"),
            ("the memory of the slot table is never believed (review FW-R1)", mem_old, "  return false;"),
            ("the memory never ages out", "rt.target_applies_plan == f.plan_target && elapsed_ms(f.now_ms, rt.target_applies_ms) <= kTargetAppliesMemoryMs;", "rt.target_applies_plan == f.plan_target;"),
            ("the memory lasts 15 minutes", "constexpr uint32_t kTargetAppliesMemoryMs = 90000;", "constexpr uint32_t kTargetAppliesMemoryMs = 900000;"),
            ("the memory lasts 60 s", "constexpr uint32_t kTargetAppliesMemoryMs = 90000;", "constexpr uint32_t kTargetAppliesMemoryMs = 60000;"),
            ("the memory beats a fresh table that says no", '  if (f.slot_table_ok) return false;  // a fresh table that says "no" is believed at once', "  if (false) return false;"),
            ("a fresh no does not erase the memory", "  } else if (f.slot_table_ok) {\n    rt.target_applies_have = false;\n  }", "  }"),
            ("a closed lease keeps its memory", "  if (!f.gentle_active) {\n    rt.target_applies_have = false;\n    return;\n  }", "  if (!f.gentle_active) {\n    return;\n  }"),
            ("a closed lease keeps its wait clock", "  if (!f.gentle_active) {\n    rt.target_wait_have = false;\n    rt.target_hold_ticks = 0;\n    rt.target_stop_done = false;", "  if (!f.gentle_active) {\n    rt.target_hold_ticks = 0;\n    rt.target_stop_done = false;"),
            ("F4 is asked on the memory of the table", "  if (!r1_planned_stop_applies(f)) return false;\n  rt.target_stop_done = true;", "  if (!r1_planned_stop_applies_or_remembered(rt, f)) return false;\n  rt.target_stop_done = true;"),
            ("the mark notes nothing", "  if (rt.target_stop_done) return;\n  r1_target_note_seen(rt, f);\n}", "  if (rt.target_stop_done) return;\n  (void) rt;\n}"),
            ("the mark works on a locked lease", "  if (!f.gentle_active || f.gentle_locked || f.plan_target == 0) return;\n  if (rt.target_hold_ticks < 255)", "  if (!f.gentle_active || f.plan_target == 0) return;\n  if (rt.target_hold_ticks < 255)"),
            ("the mark works without a lease", "  if (!f.gentle_active || f.gentle_locked || f.plan_target == 0) return;\n  if (rt.target_hold_ticks < 255)", "  if (f.gentle_locked || f.plan_target == 0) return;\n  if (rt.target_hold_ticks < 255)"),
            ("the mark works without a plan target", "  if (!f.gentle_active || f.gentle_locked || f.plan_target == 0) return;\n  if (rt.target_hold_ticks < 255)", "  if (!f.gentle_active || f.gentle_locked) return;\n  if (rt.target_hold_ticks < 255)"),
            ("the bound is ten minutes", "constexpr uint32_t kTargetStopWaitS = 60;", "constexpr uint32_t kTargetStopWaitS = 600;"),
            ("the wait goes on after the stop is verified", "  return !r1_target_stop_verified(rt);\n}\ninline bool r1_target_stop_tick", "  return true;\n}\ninline bool r1_target_stop_tick"),
            ("a stop that is not verified is not noted", "    rt.target_stop_noted = true;\n    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified in 60 s", "    rt.target_stop_noted = true;\n    if (false) r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified in 60 s"),
            ("the event is written on every second", "  if (rt.target_seen && !rt.target_stop_noted && r1_planned_stop_applies_or_remembered(rt, f)", "  if (rt.target_seen && r1_planned_stop_applies_or_remembered(rt, f)"),
            ("the debounce of the stop is two seconds", "constexpr uint32_t kTargetStopDebounceS = 20;", "constexpr uint32_t kTargetStopDebounceS = 2;"),
            ("a dip below the target does not restart the stay (review FW-R7)", "    rt.target_wait_have = false;  // FW-R7: the stay at the target is over: the next sighting starts a new stay with its own 60 s\n    rt.target_seen = false;", "    rt.target_seen = false;"),
            ("the mark does not count lease ticks (review FW-R7)", "  if (rt.target_hold_ticks < 255) rt.target_hold_ticks++;\n", ""),
            ("the count is not saturated", "  if (rt.target_hold_ticks < 255) rt.target_hold_ticks++;\n", "  rt.target_hold_ticks++;\n"),
            ("the mark counts only before the stop was asked", "  if (rt.target_hold_ticks < 255) rt.target_hold_ticks++;\n  if (rt.target_hold_ticks > kTargetHoldMaxTicks", "  if (!rt.target_stop_done && rt.target_hold_ticks < 255) rt.target_hold_ticks++;\n  if (rt.target_hold_ticks > kTargetHoldMaxTicks"),
            ("the total of held lease ticks is not bounded (review FW-R7)", "  if (rt.target_stop_noted || rt.target_hold_ticks > kTargetHoldMaxTicks) return false;", "  if (rt.target_stop_noted) return false;"),
            ("a wait that ran out unverified is not over for the lease (review FW-R7)", "  if (rt.target_stop_noted || rt.target_hold_ticks > kTargetHoldMaxTicks) return false;", "  if (rt.target_hold_ticks > kTargetHoldMaxTicks) return false;"),
            ("the budget is 17 lease ticks", "constexpr uint8_t kTargetHoldMaxTicks = 16;", "constexpr uint8_t kTargetHoldMaxTicks = 17;"),
            ("the budget is 15 lease ticks", "constexpr uint8_t kTargetHoldMaxTicks = 16;", "constexpr uint8_t kTargetHoldMaxTicks = 15;"),
            ("the budget is 100 lease ticks", "constexpr uint8_t kTargetHoldMaxTicks = 16;", "constexpr uint8_t kTargetHoldMaxTicks = 100;"),
            ("the budget is off by one (the 16th tick is not held)", "rt.target_hold_ticks > kTargetHoldMaxTicks) return false;", "rt.target_hold_ticks >= kTargetHoldMaxTicks) return false;"),
            ("the spent budget is not written (review FW-R7)", "    rt.target_stop_noted = true;\n    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified after 16", "    rt.target_stop_noted = true;\n    if (false) r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified after 16"),
            ("the spent budget is written one tick early", "  if (rt.target_hold_ticks > kTargetHoldMaxTicks && !rt.target_stop_noted", "  if (rt.target_hold_ticks >= kTargetHoldMaxTicks && !rt.target_stop_noted"),
            ("the mark never writes the 60 s event (review FW-R10)", '    rt.target_stop_noted = true;\n    r1_event(rt, f.now_ms, "F4", "TARGET_REACHED", "NOT_VERIFIED", "planned stop not verified within 60 s', '    rt.target_stop_noted = true;\n    if (false) r1_event(rt, f.now_ms, "F4", "TARGET_REACHED", "NOT_VERIFIED", "planned stop not verified within 60 s'),
            ("the mark writes the 60 s event after 55 s (review FW-R10)", "elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u && !r1_target_stop_verified(rt) &&\n      r1_planned", "elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= (kTargetStopWaitS - 5) * 1000u && !r1_target_stop_verified(rt) &&\n      r1_planned"),
            ("the mark writes the 60 s event only after more than 60 s (review FW-R10)", "elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u && !r1_target_stop_verified(rt) &&\n      r1_planned", "elapsed_ms(f.now_ms, rt.target_wait_start_ms) > kTargetStopWaitS * 1000u && !r1_target_stop_verified(rt) &&\n      r1_planned"),
            ("the mark writes the 60 s event for a verified stop (review FW-R10)", "!r1_target_stop_verified(rt) &&\n      r1_planned_stop_applies_or_remembered(rt, f)) {", "r1_planned_stop_applies_or_remembered(rt, f)) {"),
            ("the mark writes the 60 s event where the stop does not apply (review FW-R10)", "!r1_target_stop_verified(rt) &&\n      r1_planned_stop_applies_or_remembered(rt, f)) {", "!r1_target_stop_verified(rt)) {"),
            ("the mark writes the 60 s event twice (review FW-R10)", "  if (!rt.target_stop_noted && rt.target_wait_have && rt.target_wait_plan == f.plan_target && elapsed_ms", "  if (rt.target_wait_have && rt.target_wait_plan == f.plan_target && elapsed_ms"),
            ("the mark writes the 60 s event for the stay of another plan target (review FW-R10)", "rt.target_wait_have && rt.target_wait_plan == f.plan_target && elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u && !r1_target_stop_verified(rt) &&\n      r1_planned", "rt.target_wait_have && elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u && !r1_target_stop_verified(rt) &&\n      r1_planned"),
            ("the mark writes the 60 s event without a stay (review FW-R10)", "  if (!rt.target_stop_noted && rt.target_wait_have && rt.target_wait_plan == f.plan_target && elapsed_ms", "  if (!rt.target_stop_noted && rt.target_wait_plan == f.plan_target && elapsed_ms"),
            ("the mark writes the 60 s event only while the stop has not been asked (review FW-R10)", "  // fw25 (FW-R10): the stay at the target is already 60 s old", "  if (rt.target_stop_done) return;\n  // fw25 (FW-R10): the stay at the target is already 60 s old"),
            ("a closed lease keeps its tick count (review FW-R7)", "    rt.target_wait_have = false;\n    rt.target_hold_ticks = 0;\n", "    rt.target_wait_have = false;\n"),
            ("the mark writes the plan-change event although the stop was never asked (review P96FW-3)", "  if (rt.target_stop_done && !rt.target_stop_noted && rt.target_wait_plan != f.plan_target &&", "  if (!rt.target_stop_noted && rt.target_wait_plan != f.plan_target &&"),
            ("the mark writes the plan-change event at every tick (review P96FW-3)", "  if (rt.target_stop_done && !rt.target_stop_noted && rt.target_wait_plan != f.plan_target &&", "  if (rt.target_stop_done && rt.target_wait_plan != f.plan_target &&"),
            ("the mark writes the event for every asked stop, whether or not the plan target changed (review P96FW-3)", "  if (rt.target_stop_done && !rt.target_stop_noted && rt.target_wait_plan != f.plan_target &&", "  if (rt.target_stop_done && !rt.target_stop_noted &&"),
            ("the mark writes the plan-change event for a verified stop (review P96FW-3)", "rt.target_wait_plan != f.plan_target && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE) {", "rt.target_wait_plan != f.plan_target && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE) {"),
            ("the mark writes the plan-change event under a recovery latch (review P96FW-3)", "rt.target_wait_plan != f.plan_target && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE) {", "rt.target_wait_plan != f.plan_target && !r1_target_stop_verified(rt)) {"),
            ("the plan-change event is not written (review P96FW-3)", "    rt.target_stop_noted = true;\n    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified: the plan target changed", "    rt.target_stop_noted = true;\n    if (false) r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified: the plan target changed"),
            ("the plan-change end is not noted for the lease (review P96FW-3)", "    rt.target_stop_noted = true;\n    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified: the plan target changed", "    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified: the plan target changed"),
            ("the mark writes the plan-change event only when the plan target is LOWERED (review P96FW2-1: the reviewer's copy, it survived every case before B4b)", "  if (rt.target_stop_done && !rt.target_stop_noted && rt.target_wait_plan != f.plan_target &&", "  if (rt.target_stop_done && !rt.target_stop_noted && rt.target_wait_plan > f.plan_target &&"),
            ("the mark writes the plan-change event only when the plan target is RAISED (review P96FW2-1)", "  if (rt.target_stop_done && !rt.target_stop_noted && rt.target_wait_plan != f.plan_target &&", "  if (rt.target_stop_done && !rt.target_stop_noted && rt.target_wait_plan < f.plan_target &&"),
            ("the mark writes the plan-change event under a lost recovery store: the latch check removed ALONE, the idle-stage check kept (review P96FW2-2)", "rt.target_wait_plan != f.plan_target && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE) {", "rt.target_wait_plan != f.plan_target && !r1_target_stop_verified(rt) && rt.urm.stage == UST_IDLE) {"),
            ("the mark writes the table-change event under a lost recovery store: the latch check removed ALONE, the idle-stage check kept (review P96FW2-2)", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {"),
            ("the wait holds under a lost recovery store: the latch check removed ALONE, the idle-stage check kept (review P96FW2-2)", "  if (urm_latch(rt.urm) || rt.urm.stage != UST_IDLE) return false;\n  if (rt.target_stop_noted ||", "  if (rt.urm.stage != UST_IDLE) return false;\n  if (rt.target_stop_noted ||"),
            ("the mark writes the table-change event although the stop was never asked (review P96FW-5)", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {", "  if (!rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {"),
            ("the mark writes the table-change event at every tick (review P96FW-5)", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {", "  if (rt.target_stop_done && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {"),
            ("the mark writes the table-change event for a verified stop (review P96FW-5)", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {", "  if (rt.target_stop_done && !rt.target_stop_noted && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {"),
            ("the mark writes the table-change event under a recovery latch (review P96FW-5)", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !r1_planned_stop_applies_or_remembered(rt, f)) {"),
            ("the mark writes the table-change event while the stop still applies (review P96FW-5)", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE) {"),
            ("the mark treats a table that is unknown for a moment as the stop not applying (no memory, review P96FW-5)", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies_or_remembered(rt, f)) {", "  if (rt.target_stop_done && !rt.target_stop_noted && !r1_target_stop_verified(rt) && !urm_latch(rt.urm) && rt.urm.stage == UST_IDLE && !r1_planned_stop_applies(f)) {"),
            ("the table-change event is not written (review P96FW-5)", "    rt.target_stop_noted = true;\n    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified: the slot table says", "    rt.target_stop_noted = true;\n    if (false) r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified: the slot table says"),
            ("the table-change end is not noted for the lease (review P96FW-5)", "    rt.target_stop_noted = true;\n    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified: the slot table says", "    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified: the slot table says"),
            ("the mark's 60 s event uses only the fresh slot table, not its memory (review P96FW-4)", "elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u && !r1_target_stop_verified(rt) &&\n      r1_planned_stop_applies_or_remembered(rt, f)) {\n    rt.target_stop_noted = true;\n    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified within 60 s", "elapsed_ms(f.now_ms, rt.target_wait_start_ms) >= kTargetStopWaitS * 1000u && !r1_target_stop_verified(rt) &&\n      r1_planned_stop_applies(f)) {\n    rt.target_stop_noted = true;\n    r1_event(rt, f.now_ms, \"F4\", \"TARGET_REACHED\", \"NOT_VERIFIED\", \"planned stop not verified within 60 s"),
            ("the mark's 16-tick event uses only the fresh slot table, not its memory (review P96FW-4)", "  if (rt.target_hold_ticks > kTargetHoldMaxTicks && !rt.target_stop_noted && !r1_target_stop_verified(rt) && r1_planned_stop_applies_or_remembered(rt, f)) {", "  if (rt.target_hold_ticks > kTargetHoldMaxTicks && !rt.target_stop_noted && !r1_target_stop_verified(rt) && r1_planned_stop_applies(f)) {"),
            ("the one-second pass's 60 s event uses only the fresh slot table, not its memory (review P96FW-4)", "  if (rt.target_seen && !rt.target_stop_noted && r1_planned_stop_applies_or_remembered(rt, f) && rt.target_wait_have", "  if (rt.target_seen && !rt.target_stop_noted && r1_planned_stop_applies(f) && rt.target_wait_have"),
        ]
        for i, (desc, old, new) in enumerate(mutants):
            if src.count(old) != 1:
                survivors.append(f"{desc}: the mutation text does not occur exactly once (stale test)")
                continue
            inc = H.private_copy(tmp, f"mut{i}")
            H.mutate(inc, "ecco_r1_runtime.h", old, new)
            mexe = tmp / f"mut{i}.exe"
            br = H.build(cxx, HERE / "fw25_target_stop_harness.cpp", [inc], mexe)
            if br.returncode != 0:
                H.cleanup(inc)
                continue
            try:
                killed = bool(direct(mexe))
            except Exception:  # noqa: BLE001 - a crashed or hung mutant is killed
                killed = True
            H.cleanup(inc)
            if not killed:
                survivors.append(desc)
        check(f"every one of {len(mutants) + 5} single-line mutants (3 of the lease tick and the joined night, {len(mutants) + 2} of the runtime header) is killed", not survivors, "survivors: " + "; ".join(survivors))
    finally:
        H.cleanup(tmp)
    CHK.finish("fw25 D7: the planned stop at the target gets its chance (real runtime + real lease tick + held restore + mutants)")


if __name__ == "__main__":
    main()
