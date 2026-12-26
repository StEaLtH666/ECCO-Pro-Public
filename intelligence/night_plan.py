"""The one energy plan record for tonight and tomorrow (coordination piece; ADVICE ONLY, never applied).

Today the charge target, the sun forecast, the solar confidence, the Dump advice, the tariff and any free session are separate advice with
separate wording. Gentle Charging, the dashboards and the (parked) session arranger would each have to read all of them and could read them
differently. This module builds ONE record from the same inputs, so they all read the same plan:

    night charge   what the intelligence advises, the level the morning needs, the level a headroom plan would charge to, and whether the
                   plan is "refill full" (the slot's own target: nothing lowered)
    solar          the sun of the day the plan spends (cautious and middle; tomorrow's, except from midnight to the end of the charge window,
                   when it is today's: the keys keep the names tomorrow_p10_kwh and tomorrow_p50_kwh), and whether it has earned HIGH
                   confidence (the strict test) for that same day, with the first thing that is not met
    surplus        the genuine surplus the sun is expected to leave, the room in the battery, and the sun that would be wasted
    headroom       the room the plan wants to make by charging less (kWh and battery points); zero unless HIGH
    dump           what an automatic Dump would do (always advice: it can only say no, or a small amount)
    free session   the plan for an announced free session, if any
    confidence     HIGH, MEDIUM or LOW, the reasons in plain English, and how old the data is

THE RULES (the 23 Dec surplus-first design, section 4.2, with its review):
  * Only ever LOWER than the slot's own target, never higher. The plan never edits a slot or a profile; it is a number to read.
  * REFILL_FULL (the slot's own target, nothing lowered) whenever the sun is not HIGH, a needed figure is missing, the advice is not OK, or
    the record would be stale. A plan that cannot be trusted charges as it always did.
  * The plan target is never below ANY floor: the advice target (which already counts the morning gap), the level the morning needs
    (reserve + margin + the largest running shortfall), that level plus the house use until the window ends, and the owner's lowest accepted
    morning level. It is as low as those floors and the room for the expected surplus allow.
  * Charging less comes before selling: the headroom wanted is the expected genuine surplus, in battery points, taken off the slot's target.
    The surplus is the one expected when tonight charges to the slot's OWN target (the no-plan case), never from a level that has already made room.
  * Nothing here reads the cheap import price to decide a sale (a Dump is judged by surplus.py, which does not read it either).

Pure: no clock, no file, no network. The wiring that fills the inputs from a cycle is intelligence/shadow_cycle.py (flag, default OFF); the
read-only fan-out to Home Assistant sensors is home-assistant/packages/ecco_night_plan.yaml.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Mapping

SCHEMA = "ecco-night-plan/1"
PLAN_VERSION = "intel-night-plan-0.1.0"

ST_REFILL_FULL = "REFILL_FULL"      # the slot's own target: nothing is lowered
ST_PROPOSED = "PROPOSED"            # a lower target is proposed (HIGH sun, everything fresh)
ST_NO_PLAN = "NO_PLAN"              # nothing readable: no number at all
STATES = (ST_REFILL_FULL, ST_PROPOSED, ST_NO_PLAN)

HIGH = "HIGH"
MEDIUM = "MEDIUM"
LOW = "LOW"

PROPOSED_VALIDITY_S = 1800.0        # PROPOSED: a plan is valid this long after its data was read (one slot cycle), then it reads STALE downstream
PROPOSED_MAX_DATA_AGE_S = 1800.0    # PROPOSED: data older than this is not a plan
GS_SHARE = 0.9                      # the share of the expected genuine surplus the plan makes room for (the same share the Dump uses)


def _num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _aware(t: object) -> bool:
    return isinstance(t, datetime) and t.tzinfo is not None and t.tzinfo.utcoffset(t) is not None


def _r(v, n=2):
    return round(float(v), n) if _num(v) else None


@dataclass(frozen=True)
class NightPlanInputs:
    now: datetime
    data_asof: datetime | None                    # when the inputs were read (the cycle time)
    # the night charge
    advice_target_pct: float | None               # the charge-target advice (strict when the strict option is on)
    advice_status: str | None                     # OK | INSUFFICIENT | BLOCKED ...
    slot_target_pct: float | None                 # the slot's own target: what REFILL_FULL means
    effective_reserve_pct: float | None
    margin_pct: float | None
    capacity_kwh: float | None
    eta_one_way: float | None
    morning_level_pct: float | None               # surplus.needed_level_pct over the period
    use_until_window_end_kwh: float | None
    owner_min_morning_pct: float | None = None    # the owner's lowest accepted morning level (None = none set)
    # the sun
    pv_tomorrow_p10_kwh: float | None = None
    pv_tomorrow_p50_kwh: float | None = None
    trust_label: str | None = None                # HIGH only from the strict test (solar_trust.py)
    trust_first_blocker: str | None = None
    trust_weak_sources: tuple[str, ...] = ()      # P96SF-6: counted forecast sources whose freshness rests only on a state's write time (names only); shown, never a gate
    # the surplus and the Dump (from surplus.evaluate)
    genuine_surplus_kwh: float | None = None
    room_kwh: float | None = None
    waste_kwh: float | None = None
    dump_would_run: bool | None = None
    dump_amount_kwh: float | None = None
    dump_stop_level_pct: float | None = None
    dump_first_blocker: str | None = None
    export_value: str | None = None               # the tariff verdict word of ecco_auto_value.yaml
    # a free session
    free_status: str | None = None                # NO_SOURCE | NONE_AHEAD | PLANNED | NO_RUN
    free_start: datetime | None = None
    free_end: datetime | None = None
    free_power_w: float | None = None
    free_energy_kwh: float | None = None
    free_first_blocker: str | None = None


def _text_for(code: str) -> str:
    return _TEXT.get(code, code.lower().replace("_", " ") + ".")


_TEXT = {
    "NO_DATA": "Nothing needed for a plan can be read, so there is no plan.",
    "ADVICE_NOT_OK": "The charge advice is not available, so tonight charges to the slot's own target.",
    "SLOT_TARGET_UNKNOWN": "The slot's own target cannot be read, so no lower target is proposed.",
    "DATA_OLD": "The data behind the plan is too old, so tonight charges to the slot's own target.",
    "SUN_NOT_HIGH": "The solar forecast has not earned HIGH confidence, so tonight charges to the slot's own target.",
    "FLOORS_UNKNOWN": "A level the morning needs cannot be worked out, so tonight charges to the slot's own target.",
    "NO_SURPLUS_EXPECTED": "Even from the slot's own target no genuine solar surplus is expected, so there is nothing to make room for.",
    "FLOOR_AT_SLOT": "The level the morning needs is as high as the slot's own target, so there is no room to make.",
    "ROOM_MADE": "Charging a little less tonight leaves room for the sun that would otherwise be wasted.",
    "FLOOR_BINDS": "The level the morning needs is higher than the room-making level, so that level is used.",
    "AT_SLOT_TARGET": "The plan equals the slot's own target.",
}


def build_plan(i: NightPlanInputs) -> dict:
    """The record. Never raises for a value: every unusable input moves the plan towards REFILL_FULL or NO_PLAN, never towards a lower target."""
    reasons: list[str] = []
    codes: list[str] = []

    def note(code: str) -> None:
        codes.append(code)
        reasons.append(_text_for(code))

    if not _aware(i.now):
        raise ValueError("a plan needs an aware time")
    age = None
    if _aware(i.data_asof):
        age = max(0.0, (i.now - i.data_asof).total_seconds())
    fresh = age is not None and age <= PROPOSED_MAX_DATA_AGE_S
    slot = float(i.slot_target_pct) if _num(i.slot_target_pct) and 0 < i.slot_target_pct <= 100 else None
    cap_ok = _num(i.capacity_kwh) and i.capacity_kwh > 0 and _num(i.eta_one_way) and 0 < i.eta_one_way <= 1
    adv_ok = i.advice_status == "OK" and _num(i.advice_target_pct) and 0 <= i.advice_target_pct <= 100
    high = i.trust_label == HIGH
    # a morning level above 100 means the battery alone cannot carry the house to the next cheap window on the cautious path: it is reported as
    # 100 with the flag, never as a number a battery cannot hold
    m_ok = _num(i.morning_level_pct) and i.morning_level_pct >= 0
    out_night: dict = {"advice_target_pct": _r(i.advice_target_pct) if adv_ok else None, "slot_target_pct": slot,
                       "morning_level_pct": _r(min(100.0, i.morning_level_pct)) if m_ok else None,
                       "morning_level_exceeds_battery": bool(m_ok and i.morning_level_pct > 100.0),
                       "use_until_window_end_kwh": _r(i.use_until_window_end_kwh, 3),
                       "plan_target_pct": None, "state": ST_NO_PLAN, "refill_full": False}
    floors: list[float] = []
    state = ST_NO_PLAN
    plan_target = None
    headroom_pct = headroom_kwh = 0.0
    if slot is None:
        note("SLOT_TARGET_UNKNOWN")
        if not adv_ok and not _num(i.morning_level_pct):
            codes.insert(0, "NO_DATA")
            reasons.insert(0, _text_for("NO_DATA"))
    else:
        state, plan_target = ST_REFILL_FULL, slot                               # the default: charge as the slot always did
        if not fresh:
            note("DATA_OLD")
        elif not adv_ok:
            note("ADVICE_NOT_OK")
        elif not high:
            note("SUN_NOT_HIGH")
        elif not cap_ok or not _num(i.morning_level_pct) or not _num(i.use_until_window_end_kwh) or i.use_until_window_end_kwh < 0:
            note("FLOORS_UNKNOWN")
        else:
            floors = [float(i.advice_target_pct), float(i.morning_level_pct),
                      float(i.morning_level_pct) + float(i.use_until_window_end_kwh) / i.eta_one_way / i.capacity_kwh * 100.0]
            if _num(i.owner_min_morning_pct):
                floors.append(float(i.owner_min_morning_pct))
            floor = min(max(floors), slot)
            gs = float(i.genuine_surplus_kwh) if _num(i.genuine_surplus_kwh) and i.genuine_surplus_kwh > 0 else 0.0
            headroom_kwh = round(GS_SHARE * gs, 3)
            # the sun is absorbed by CHARGING: x kWh from the house side fills x * eta of the battery, so that is the room (in battery points) to make.
            # (The first version divided by eta, which made about 18 percent too much room.)
            headroom_pct = headroom_kwh * i.eta_one_way / i.capacity_kwh * 100.0
            room_target = slot - headroom_pct
            plan_target = float(math.ceil(min(slot, max(floor, room_target)) - 1e-9))
            plan_target = min(plan_target, slot)
            if gs <= 0 or plan_target >= slot:
                note("NO_SURPLUS_EXPECTED" if gs <= 0 else ("FLOOR_AT_SLOT" if max(floors) >= slot - 1e-9 else "AT_SLOT_TARGET"))
                state, plan_target = ST_REFILL_FULL, slot
                headroom_pct = headroom_kwh = 0.0
            else:
                state = ST_PROPOSED
                note("FLOOR_BINDS" if floor > room_target + 1e-9 else "ROOM_MADE")
                headroom_pct = max(0.0, slot - plan_target)
                headroom_kwh = round(headroom_pct / 100.0 * i.capacity_kwh / i.eta_one_way, 3)
    out_night["plan_target_pct"] = _r(plan_target)
    out_night["state"] = state
    out_night["refill_full"] = state == ST_REFILL_FULL
    # the confidence
    if state == ST_PROPOSED:
        conf = HIGH
    elif state == ST_REFILL_FULL and adv_ok and fresh:
        conf = MEDIUM
    else:
        conf = LOW
    # review SC-8: valid_until is never before the record's own time and never more than one slot cycle after it (a reader holds the record to
    # that span). A record made from old data is born stale: it is valid for no time at all, never for a time that has already passed.
    valid_until = (min(i.now + timedelta(seconds=PROPOSED_VALIDITY_S),
                       max(i.now, i.data_asof + timedelta(seconds=PROPOSED_VALIDITY_S))) if _aware(i.data_asof) else None)
    free = {"status": i.free_status if isinstance(i.free_status, str) else "NO_SOURCE",
            "start": i.free_start.isoformat() if _aware(i.free_start) else None, "end": i.free_end.isoformat() if _aware(i.free_end) else None,
            "power_w": _r(i.free_power_w, 0), "energy_kwh": _r(i.free_energy_kwh, 3),
            "first_blocker": i.free_first_blocker if isinstance(i.free_first_blocker, str) else None}
    dump_run = bool(i.dump_would_run) and state == ST_PROPOSED and high
    dump = {"would_run": dump_run, "amount_kwh": _r(i.dump_amount_kwh, 3) if dump_run else 0.0,
            "stop_level_pct": _r(i.dump_stop_level_pct) if dump_run else None,
            "first_blocker": None if dump_run else (i.dump_first_blocker if isinstance(i.dump_first_blocker, str) else "MODEL_NOT_RUN")}
    solar = {"tomorrow_p10_kwh": _r(i.pv_tomorrow_p10_kwh, 2), "tomorrow_p50_kwh": _r(i.pv_tomorrow_p50_kwh, 2),
             "confidence": HIGH if high else "NOT_HIGH", "first_blocker": None if high else (i.trust_first_blocker if isinstance(i.trust_first_blocker, str) else None)}
    # P96SF-6: a plan that rests on a forecast source whose freshness is only the time its state was written looks different from one that does not: the names of those sources, one field,
    # present ONLY when there are any (a record without weak sources has exactly the keys it always had). It never changes the label, the status or any number.
    weak = [n for n in (i.trust_weak_sources if isinstance(i.trust_weak_sources, (tuple, list)) else ()) if isinstance(n, str) and n][:8]
    if weak:
        solar["weak_freshness_sources"] = weak
    return {
        "schema": SCHEMA, "version": PLAN_VERSION, "status": state, "generated_at": i.now.isoformat(),
        "valid_until": valid_until.isoformat() if valid_until else None, "data_age_s": _r(age, 0), "confidence": conf,
        "night_charge": out_night,
        "solar": solar,
        "surplus": {"genuine_kwh": _r(i.genuine_surplus_kwh, 3), "room_kwh": _r(i.room_kwh, 3), "waste_kwh": _r(i.waste_kwh, 3)},
        "headroom": {"wanted_pct": _r(headroom_pct), "wanted_kwh": _r(headroom_kwh, 3)},
        "dump": dump, "free_session": free, "export_value": i.export_value if isinstance(i.export_value, str) else None,
        "reason_codes": codes[:12], "reasons": reasons[:12], "applies_nothing": True,
    }


def valid_plan(rec: object) -> bool:
    """True for a record of this schema that cannot claim more than the rules allow (used by readers and by the Home Assistant fan-out test)."""
    if not isinstance(rec, Mapping) or rec.get("schema") != SCHEMA or rec.get("applies_nothing") is not True or rec.get("status") not in STATES:
        return False
    n = rec.get("night_charge")
    if not isinstance(n, Mapping):
        return False
    slot, plan = n.get("slot_target_pct"), n.get("plan_target_pct")
    if rec["status"] == ST_NO_PLAN:
        return plan is None
    if not _num(slot) or not _num(plan) or plan > slot + 1e-9:
        return False                                              # a plan is never above the slot's own target
    if rec["status"] == ST_REFILL_FULL and abs(plan - slot) > 1e-9:
        return False
    if rec["status"] == ST_PROPOSED and (rec.get("confidence") != HIGH or (rec.get("solar") or {}).get("confidence") != HIGH or not plan < slot):
        return False
    d = rec.get("dump")
    if not isinstance(d, Mapping) or (d.get("would_run") is True and rec["status"] != ST_PROPOSED):
        return False
    return True
