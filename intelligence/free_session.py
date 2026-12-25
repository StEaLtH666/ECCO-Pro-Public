"""Plan a Free Power run inside an announced free-electricity session (work item A12; ADVICE ONLY, never applied).

Free Power charges the battery (and carries the house) from the grid for nothing. The ONLY triggers an automatic run may use are an import
price at or below zero for the whole run, or one confirmed, announced free session that contains the whole run. Not the cheap night rate,
not solar, not a forecast. Today the price never reaches zero, so a free session is the realistic trigger, and whether this account can see
one is unproven: with no source the answer is simply "no session", and nothing here ever invents one.

This module answers two questions, both pure arithmetic (no clock, no file, no network, no setting changed):

  plan_free_run(request)        given a confirmed session and the battery, how large and how long a run would fit, or why none does
  guard_decision(run, events)   while a run is going, whether its session still stands (cancellation: the run must END at once)

Rules built in (AUTO_PATH_SPEC gates G12, G15, G20):
  * the session must be CONFIRMED: listed in a fresh, readable event list; an unreadable list, an old one or no session is "no run";
  * the run starts a few minutes after the session starts and ends a few minutes before it ends, so a late start or a shifted end never
    leaves the run outside the session;
  * the supply ceiling is READ live (watts): unreadable, zero or negative means no ceiling is known and so no run (a readable 0 is NO,
    unlike today's Home Assistant gate); the request power is limited to the headroom left after the house and a margin;
  * the battery needs room: the planned energy plus a safety margin of percentage points must fit below 100 percent; a run that does not
    fit is shortened, and under the minimum length there is no run;
  * a cancelled, moved or unreadable session ends a running run after a short grace for a list that is only briefly unreadable; a
    shortened session cuts the run to the new end.
Solar confidence never blocks Free Power; it plays no part here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Sequence

from . import tariff as tf

PLAN_VERSION = "intel-free-session-0.1.0"

# PROPOSED tolerances (engineering proposals, not owner values; each can only make the answer more cautious)
START_DELAY_MIN = 5.0          # the run starts at least this long after the session starts
END_MARGIN_MIN = 10.0          # and ends at least this long before it ends
MIN_RUN_MIN = 15.0             # a run shorter than this is not worth starting (spec G20: under 15 minutes, no run)
MIN_LEAD_MIN = 30.0            # the run is planned at least this long before it starts (spec: a notice of at least 30 minutes)
ROOM_MARGIN_PCT = 5.0          # the planned energy plus this many percentage points must fit below the top of the battery
HEADROOM_MARGIN_W = 500.0      # the request plus the house plus this must fit under the supply ceiling
UNREADABLE_GRACE_S = 300.0     # a running run survives a list that is unreadable for at most this long (the dongle still ends it on time)

B_NO_SESSION = "NO_CONFIRMED_SESSION"
B_EVENTS = "EVENTS_UNREADABLE_OR_OLD"
B_TOO_LATE = "SESSION_TOO_SOON_OR_OVER"
B_CEILING = "SUPPLY_CEILING_UNKNOWN"
B_HEADROOM = "NO_HEADROOM_UNDER_CEILING"
B_BATTERY = "BATTERY_STATE_UNREADABLE"
B_ROOM = "NO_ROOM_IN_THE_BATTERY"
B_TOO_SHORT = "RUN_TOO_SHORT"
B_REQUEST = "REQUEST_UNUSABLE"
ORDER = (B_EVENTS, B_NO_SESSION, B_TOO_LATE, B_CEILING, B_BATTERY, B_REQUEST, B_HEADROOM, B_ROOM, B_TOO_SHORT)
TEXT = {
    B_EVENTS: "The list of free-electricity sessions cannot be read or is out of date, so nothing is confirmed.",
    B_NO_SESSION: "No free-electricity session is announced.",
    B_TOO_LATE: "The session starts too soon, or is nearly over, to plan a run inside it.",
    B_CEILING: "The supply ceiling cannot be read, so no run is planned.",
    B_BATTERY: "The battery level or size cannot be read.",
    B_REQUEST: "The requested power or the house load is not a usable number.",
    B_HEADROOM: "The house and the request would not fit under the supply ceiling.",
    B_ROOM: "The battery has no room for a worthwhile run.",
    B_TOO_SHORT: "The run that fits is shorter than the minimum.",
}

END_NOW = "END_NOW"
KEEP = "KEEP"
KEEP_BRIEFLY = "KEEP_FOR_NOW"


def _num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _aware(t: object) -> bool:
    return isinstance(t, datetime) and t.tzinfo is not None and t.tzinfo.utcoffset(t) is not None


@dataclass(frozen=True)
class FreeRunRequest:
    now: datetime
    events: tuple[tf.TariffEvent, ...] | None      # the parsed event list (tariff.parse_events), None when it could not be read
    events_fresh: bool | None                      # the list is fresh under its own limit
    soc_pct: float | None
    capacity_kwh: float | None
    eta_one_way: float | None
    max_soc_pct: float | None                      # the top the battery may be charged to (the owner's own figure; never assumed)
    supply_ceiling_w: float | None                 # the live ceiling in watts; None, 0 or negative = unknown = no run
    house_w: float | None                          # the house load to carry besides the charge (a planning figure)
    request_w: float | None                        # the power the owner's schedule would ask for
    session: tf.TariffEvent | None = None          # the session to plan in; None = the next one listed


@dataclass(frozen=True)
class FreeRunAdvice:
    run: bool
    start: datetime | None
    end: datetime | None
    power_w: float | None
    energy_kwh: float | None
    first_blocker: str | None
    blockers: tuple[str, ...]
    reasons: tuple[str, ...]
    session: tf.TariffEvent | None
    version: str = PLAN_VERSION


def _no(blockers: list[str], session: tf.TariffEvent | None = None) -> FreeRunAdvice:
    ordered = tuple(b for b in ORDER if b in blockers)
    return FreeRunAdvice(False, None, None, None, None, ordered[0], ordered, tuple(TEXT[b] for b in ordered), session)


def plan_free_run(req: FreeRunRequest) -> FreeRunAdvice:
    """The run that would fit, or the first reason none does. Never raises for any value: an unusable input is a blocker."""
    bl: list[str] = []
    if not _aware(req.now):
        return _no([B_EVENTS])
    if req.events is None or req.events_fresh is not True:
        return _no([B_EVENTS])
    sess = req.session if isinstance(req.session, tf.TariffEvent) else None
    if sess is None:
        sess = tf.free_session_now(req.events, req.now) or tf.next_free_session(req.events, req.now)
    elif tf.session_continuity(sess, req.events, req.now) not in (tf.CONT_CONTINUES, tf.CONT_EXTENDED):
        sess = None                                                        # an announced session that is no longer listed is not a session
    if sess is None or sess.kind != tf.FREE_KIND:
        return _no([B_NO_SESSION])
    start = max(sess.start + timedelta(minutes=START_DELAY_MIN), req.now + timedelta(minutes=MIN_LEAD_MIN))
    end = sess.end - timedelta(minutes=END_MARGIN_MIN)
    if end - start < timedelta(minutes=MIN_RUN_MIN):
        bl.append(B_TOO_LATE)
    if not (_num(req.supply_ceiling_w) and req.supply_ceiling_w > 0):
        bl.append(B_CEILING)
    if not (_num(req.soc_pct) and 0 <= req.soc_pct <= 100 and _num(req.capacity_kwh) and req.capacity_kwh > 0 and _num(req.eta_one_way)
            and 0 < req.eta_one_way <= 1 and _num(req.max_soc_pct) and 0 < req.max_soc_pct <= 100):
        bl.append(B_BATTERY)
    if not (_num(req.request_w) and req.request_w > 0 and _num(req.house_w) and req.house_w >= 0):
        bl.append(B_REQUEST)
    if bl:
        return _no(bl, sess)
    power = min(float(req.request_w), float(req.supply_ceiling_w) - float(req.house_w) - HEADROOM_MARGIN_W)
    if power <= 0:
        return _no([B_HEADROOM], sess)
    room_pct = req.max_soc_pct - ROOM_MARGIN_PCT - req.soc_pct
    if room_pct <= 0:
        return _no([B_ROOM], sess)
    room_kwh_ac = room_pct / 100.0 * req.capacity_kwh / req.eta_one_way        # AC kWh the battery can still take, with the margin kept free
    minutes_fit = room_kwh_ac / (power / 1000.0) * 60.0
    minutes = min((end - start).total_seconds() / 60.0, minutes_fit)
    if minutes < MIN_RUN_MIN - 1e-9:
        return _no([B_TOO_SHORT if minutes_fit >= MIN_RUN_MIN else B_ROOM], sess)
    minutes = math.floor(minutes)                                                  # whole minutes, rounded DOWN
    run_end = start + timedelta(minutes=minutes)
    energy = round(power / 1000.0 * minutes / 60.0, 3)
    return FreeRunAdvice(True, start, run_end, round(power, 1), energy, None, (), (), sess)


@dataclass(frozen=True)
class RunningFreeRun:
    session: tf.TariffEvent          # the session the run was planned in
    planned_end: datetime            # the run's own end


def guard_decision(run: RunningFreeRun, events: Sequence[tf.TariffEvent] | None, now: datetime, unreadable_for_s: float | None = None,
                   grace_s: float = UNREADABLE_GRACE_S) -> tuple[str, str]:
    """(decision, reason) for a running Free Power run. END_NOW when its session is cancelled, moved or cut below the run's end; KEEP when it
    stands; KEEP_FOR_NOW while the list is unreadable for no longer than the grace (the dongle still ends the run on time, so this never
    extends anything). A list that stays unreadable past the grace ends the run. Advice only: ending is the guard's, and End is never delayed."""
    c = tf.session_continuity(run.session, events, now)
    if c in (tf.CONT_CANCELLED, tf.CONT_MOVED):
        return END_NOW, "the free session was " + ("cancelled" if c == tf.CONT_CANCELLED else "moved")
    if c == tf.CONT_SHORTENED:
        cur = [e for e in tf.free_sessions(events) if e.end > run.session.start and e.start < run.session.end]
        if cur and min(e.end for e in cur) - timedelta(minutes=END_MARGIN_MIN) < run.planned_end:
            return END_NOW, "the free session now ends before the run does"
        return KEEP, "the session was shortened but still covers the run"
    if c == tf.CONT_UNKNOWN:
        if _num(unreadable_for_s) and 0 <= unreadable_for_s <= grace_s:
            return KEEP_BRIEFLY, "the session list is briefly unreadable"
        return END_NOW, "the session list is unreadable and cannot confirm the session"
    return KEEP, "the session still stands"
