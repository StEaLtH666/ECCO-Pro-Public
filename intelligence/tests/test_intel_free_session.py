#!/usr/bin/env python3
"""A12: free-electricity sessions as a plan source: the tariff helpers (intelligence/tariff.py) and the planner and cancellation guard
(intelligence/free_session.py). Synthetic values only (the fictional year 2030).

  [1] reading the list: now, next, only free sessions, an unreadable list is unknown (never "none")
  [2] continuity of an announced session: continues, extended, shortened, cancelled, moved, unknown
  [3] the plan: a run inside a confirmed session; every blocker; shortening to the battery room; the supply ceiling is read live
  [4] the guard: a cancelled, moved or cut session ends the run; a briefly unreadable list does not, a long one does
  [5] nothing raises and nothing is invented
"""

from __future__ import annotations

import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import free_session as F  # noqa: E402
from intelligence import tariff as tf  # noqa: E402

FAILURES: list[str] = []
UTC = timezone.utc
NOW = datetime(2030, 3, 5, 9, 0, tzinfo=UTC)


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def ev(start_min, end_min, kind=tf.FREE_KIND):
    return tf.TariffEvent(kind, NOW + timedelta(minutes=start_min), NOW + timedelta(minutes=end_min))


ETA = math.sqrt(0.85)


def req(**kw):
    base = dict(now=NOW, events=(ev(120, 240),), events_fresh=True, soc_pct=40.0, capacity_kwh=30.0, eta_one_way=ETA, max_soc_pct=100.0,
                supply_ceiling_w=9000.0, house_w=800.0, request_w=3000.0)
    base.update(kw)
    return F.FreeRunRequest(**base)


section("[1] reading the list")
evs = (ev(120, 240), ev(-30, 30), ev(400, 500), ev(60, 90, tf.EVENT_KINDS[0]))
check("only the free sessions are listed, soonest first", [e.start for e in tf.free_sessions(evs)] == [NOW + timedelta(minutes=m) for m in (-30, 120, 400)])
check("the session running now", tf.free_session_now(evs, NOW) == ev(-30, 30) and tf.free_session_now(evs, NOW + timedelta(minutes=30)) is None)
check("the next session starts after now and inside the horizon", tf.next_free_session(evs, NOW) == ev(120, 240)
      and tf.next_free_session(evs, NOW, horizon_h=1) is None and tf.next_free_session(evs, NOW + timedelta(minutes=121)) == ev(400, 500))
check("a Saving Session is not a free session", tf.free_sessions((ev(60, 90, tf.EVENT_KINDS[0]),)) == ())
check("an unreadable list gives no session, and a bad time or horizon gives None", tf.free_sessions(None) == () and tf.free_session_now(None, NOW) is None
      and tf.free_session_now(evs, datetime(2030, 3, 5)) is None and tf.next_free_session(evs, NOW, horizon_h=-1) is None
      and tf.next_free_session(evs, NOW, horizon_h=float("nan")) is None)

section("[2] continuity of an announced session")
ann = ev(120, 240)
C = tf.session_continuity
check("the same session continues", C(ann, (ev(120, 240),), NOW) == tf.CONT_CONTINUES)
check("a start within a minute still counts as the same session", C(ann, (tf.TariffEvent(tf.FREE_KIND, ann.start + timedelta(seconds=40), ann.end),), NOW) == tf.CONT_CONTINUES)
check("a later end is EXTENDED", C(ann, (ev(120, 300),), NOW) == tf.CONT_EXTENDED)
check("an earlier end is SHORTENED", C(ann, (ev(120, 200),), NOW) == tf.CONT_SHORTENED)
check("no free session in the window is CANCELLED", C(ann, (), NOW) == tf.CONT_CANCELLED and C(ann, (ev(400, 500),), NOW) == tf.CONT_CANCELLED)
check("a Saving Session in the window is not the free session: CANCELLED", C(ann, (ev(120, 240, tf.EVENT_KINDS[0]),), NOW) == tf.CONT_CANCELLED)
check("another start is MOVED", C(ann, (ev(150, 240),), NOW) == tf.CONT_MOVED)
check("a longer session that started earlier and covers the window is EXTENDED, not moved", C(ann, (ev(60, 300),), NOW) == tf.CONT_EXTENDED)
check("an unreadable list is UNKNOWN, never CANCELLED and never CONTINUES", C(ann, None, NOW) == tf.CONT_UNKNOWN)
check("bad arguments are UNKNOWN", C("x", (ann,), NOW) == tf.CONT_UNKNOWN and C(ann, (ann,), datetime(2030, 1, 1)) == tf.CONT_UNKNOWN)

section("[3] the plan")
a = F.plan_free_run(req())
check("a confirmed session two hours ahead gives a run inside it", a.run and a.first_blocker is None and a.session == ev(120, 240))
check("it starts five minutes after the session starts and ends ten minutes before it ends at the latest",
      a.start == NOW + timedelta(minutes=125) and a.end <= NOW + timedelta(minutes=230), f"{a.start} {a.end}")
check("the power is the request, under the ceiling less the house and the margin", a.power_w == 3000.0 and a.energy_kwh == round(3.0 * (a.end - a.start).total_seconds() / 3600, 3))
check("a lower ceiling lowers the power", F.plan_free_run(req(supply_ceiling_w=3500.0)).power_w == 2200.0)
check("a ceiling too low for the house and the margin is no run", F.plan_free_run(req(supply_ceiling_w=1200.0)).first_blocker == F.B_HEADROOM)
check("the ceiling is read live: unknown, zero and negative are all no run", all(F.plan_free_run(req(supply_ceiling_w=c)).first_blocker == F.B_CEILING
                                                                              for c in (None, 0.0, -5.0, float("nan"))))
short = F.plan_free_run(req(soc_pct=88.0))
check("a nearly full battery shortens the run (room 7 points less a 5 point margin)", short.run is False or (short.end - short.start) < timedelta(minutes=105))
room_ac = (100.0 - 5.0 - 80.0) / 100 * 30.0 / ETA
check("the energy never exceeds the room with the margin kept free", F.plan_free_run(req(soc_pct=80.0)).energy_kwh <= round(room_ac, 3) + 1e-9
      and F.plan_free_run(req(soc_pct=80.0)).run)
check("a full battery is no room", F.plan_free_run(req(soc_pct=96.0)).first_blocker == F.B_ROOM and F.plan_free_run(req(soc_pct=100.0)).first_blocker == F.B_ROOM)
check("room for under the minimum is no run", F.plan_free_run(req(soc_pct=94.0)).run is False)
check("the top of the battery is the owner's figure, never assumed", F.plan_free_run(req(max_soc_pct=None)).first_blocker == F.B_BATTERY
      and F.plan_free_run(req(max_soc_pct=90.0, soc_pct=80.0)).energy_kwh < F.plan_free_run(req(max_soc_pct=100.0, soc_pct=80.0)).energy_kwh)
check("no free session listed: no run", F.plan_free_run(req(events=())).first_blocker == F.B_NO_SESSION
      and F.plan_free_run(req(events=(ev(120, 240, tf.EVENT_KINDS[0]),))).first_blocker == F.B_NO_SESSION)
check("an unreadable or stale list is no run", F.plan_free_run(req(events=None)).first_blocker == F.B_EVENTS and F.plan_free_run(req(events_fresh=False)).first_blocker == F.B_EVENTS
      and F.plan_free_run(req(events_fresh=None)).first_blocker == F.B_EVENTS)
check("a session starting in 20 minutes is too soon to plan", F.plan_free_run(req(events=(ev(20, 240),))).run is False
      or F.plan_free_run(req(events=(ev(20, 240),))).start >= NOW + timedelta(minutes=30))
check("a session of 20 minutes is too short", F.plan_free_run(req(events=(ev(120, 140),))).first_blocker == F.B_TOO_LATE)
check("a session already running starts the plan no sooner than the lead time", F.plan_free_run(req(events=(ev(-30, 240),))).start == NOW + timedelta(minutes=30))
check("a session nearly over is no run", F.plan_free_run(req(events=(ev(-100, 20),))).first_blocker == F.B_TOO_LATE)
check("an announced session that is no longer listed is no session", F.plan_free_run(req(session=ev(120, 240), events=(ev(400, 500),))).first_blocker == F.B_NO_SESSION)
check("the request and the house must be numbers", F.plan_free_run(req(request_w=0.0)).first_blocker == F.B_REQUEST and F.plan_free_run(req(house_w=None)).first_blocker == F.B_REQUEST
      and F.plan_free_run(req(request_w=float("inf"))).first_blocker == F.B_REQUEST)
check("every blocker has a plain sentence and an order", set(F.ORDER) == set(F.TEXT) and all(t.endswith(".") for t in F.TEXT.values()))
check("the blockers are listed in the fixed order", F.plan_free_run(req(supply_ceiling_w=None, house_w=None, soc_pct=None)).blockers == (F.B_CEILING, F.B_BATTERY, F.B_REQUEST))
check("no built-in ceiling, power or price in the planner", all(w not in Path(F.__file__).read_text(encoding="utf-8") for w in ("11000", "63 A", "9.4", "3000", "5000")))

section("[4] the guard")
run = F.RunningFreeRun(ev(120, 240), NOW + timedelta(minutes=230))
G = F.guard_decision
check("a session that stands: keep", G(run, (ev(120, 240),), NOW)[0] == F.KEEP)
check("a cancelled session ends the run at once", G(run, (), NOW)[0] == F.END_NOW and G(run, (ev(400, 500),), NOW)[0] == F.END_NOW)
check("a moved session ends the run", G(run, (ev(150, 260),), NOW)[0] == F.END_NOW)
check("a session cut below the run's end ends the run", G(run, (ev(120, 200),), NOW)[0] == F.END_NOW)
check("a small cut that still covers the run keeps it", G(run, (ev(120, 241 - 0),), NOW)[0] == F.KEEP and
      G(F.RunningFreeRun(ev(120, 240), NOW + timedelta(minutes=200)), (ev(120, 225),), NOW)[0] == F.KEEP)
check("an extended session keeps the run", G(run, (ev(120, 300),), NOW)[0] == F.KEEP)
check("a list unreadable for a minute is kept for now", G(run, None, NOW, 60.0)[0] == F.KEEP_BRIEFLY)
check("a list unreadable past the grace ends the run", G(run, None, NOW, 301.0)[0] == F.END_NOW and G(run, None, NOW, None)[0] == F.END_NOW
      and G(run, None, NOW, float("nan"))[0] == F.END_NOW)
check("the guard only ever answers END_NOW, KEEP or KEEP_FOR_NOW, with a reason", all(G(run, e, NOW, u)[0] in (F.END_NOW, F.KEEP, F.KEEP_BRIEFLY) and G(run, e, NOW, u)[1]
                                                                                for e in (None, (), (ev(120, 240),), (ev(150, 200),)) for u in (None, 10.0, 999.0)))

section("[5] nothing raises")
never = True
for bad in (None, 3, "x", float("nan"), -1.0):
    for field in ("soc_pct", "capacity_kwh", "eta_one_way", "max_soc_pct", "supply_ceiling_w", "house_w", "request_w", "events_fresh", "now"):
        try:
            F.plan_free_run(req(**{field: bad}))
        except Exception as exc:  # noqa: BLE001
            never = False
            print("   raised", field, bad, type(exc).__name__)
check("garbage in any field never raises", never)
check("the planner never invents a session: with no source the answer is the plain 'none announced'", F.plan_free_run(req(events=())).run is False)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
