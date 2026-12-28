"""Shared helpers of the solar coordination suites (tests only; synthetic values, the fictional year 2030).

    sunny_inputs(now=..., slot_target=..., ...)   the fixed SHADOW cycle fixture moved to a sunny summer evening: a synthetic sunny history, forecasts that
                                                  agree with it, a TOU table with the given target on its one grid-charge slot, import and export rates
    NOW_SUNNY                                     21:00 local on 15 July 2030, the evening cycle
"""

from __future__ import annotations

import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _cycle_fixtures as cf  # noqa: E402

from intelligence.config import SiteConfig  # noqa: E402
from intelligence.synthetic import make_history, solcast_like  # noqa: E402

UTC = timezone.utc
NOW_SUNNY = datetime(2030, 7, 15, 20, 0, tzinfo=UTC)
CFG_SUNNY = SiteConfig(pv_array_kwp=cf.FACTS.pv_array_kwp)


def sunny_inputs(now=NOW_SUNNY, slot_target=100.0, current=20.0, tomorrow_kwh=45.0, rows=None, config_stale=False):
    """The fixed fixture moved to a sunny summer: see test_intel_solar_coord_wiring.py (the same construction, one copy for the later suites)."""
    hist = make_history((now - timedelta(days=60)).date(), 61, CFG_SUNNY, seed=7, clearness=0.9).truncated(now)
    pvh = {"synthetic_forecast": solcast_like(hist, CFG_SUNNY, over_factor=1.0, noise=0.05)}
    base_i = cf.cycle_inputs(synthetic_recorded=True, now=now)
    table = rows if rows is not None else [dict(r) for r in cf.TOU_TABLE_V2]
    if rows is None:
        table[1] = {**table[1], "target_soc_pct": slot_target}
    day = (now + timedelta(days=1)).date() if now.hour >= 12 else now.date()
    vals = {"pv.forecast_tomorrow_kwh": tomorrow_kwh, "pv.forecast_today_kwh": tomorrow_kwh, "tou.slot_table": table,
            "tou.current_target_soc_pct": current,
            "tariff.import_rates": [{"start": f"{day}T00:00:00+00:00", "end": f"{day}T03:30:00+00:00", "p_per_kwh": 7.5}],
            "tariff.export_rates": [{"start": f"{day}T00:00:00+00:00", "end": f"{day + timedelta(days=1)}T00:00:00+00:00", "p_per_kwh": 15.0}]}
    out = []
    for r in base_i.site_readings:
        if r.key in vals:
            r = replace(r, value=vals[r.key])
        if config_stale and r.key == "liveness.config_poll_changed_at":
            r = replace(r, value=now - timedelta(hours=2), observed_at=now - timedelta(hours=2))
        out.append(r)
    return replace(base_i, site_readings=tuple(out), history=hist, pv_forecast_history=pvh)


# ---------------------------------------------------------------------------------------------------------------------
# a synthetic notebook world (the fictional year 2030): forecasts as issued, the 5-minute record, would-have-dumped records and their grades
# ---------------------------------------------------------------------------------------------------------------------

import math  # noqa: E402
from datetime import date  # noqa: E402

from intelligence import solar_record as srec  # noqa: E402
from intelligence import would_dump as wd  # noqa: E402
from intelligence.timeutil import day_bounds, zone  # noqa: E402

TZ = "Europe/London"
SOURCE_A, SOURCE_B = "forecast_a", "forecast_b"


def day_factor(day: date) -> float:
    """A repeatable 'weather' of 0.45 to 1.0 for a day (a fixed scramble of the day number, no random generator)."""
    return 0.45 + 0.55 * (((day.toordinal() * 37 + 11) % 100) / 99.0)


def pv_w_at(local_hour: float, factor: float, peak_w: float = 6000.0) -> float:
    """Solar power in W: a bell between 05:00 and 21:00 local, scaled by the day factor."""
    if not 5.0 < local_hour < 21.0:
        return 0.0
    return peak_w * factor * math.sin(math.pi * (local_hour - 5.0) / 16.0) ** 1.5


def house_w_at(local_hour: float) -> float:
    return 380.0 + (900.0 if 17.0 <= local_hour < 21.0 else 0.0) + (350.0 if 7.0 <= local_hour < 9.0 else 0.0)


def day_buckets(day: date, tz_name: str = TZ):
    """[(bucket start UTC, local hour as a float)] for the 5-minute buckets of one local day."""
    tz = zone(tz_name)
    start, end = day_bounds(day, tz)
    out, t = [], start
    while t < end:
        loc = t.astimezone(tz)
        out.append((t, loc.hour + loc.minute / 60.0))
        t += timedelta(minutes=5)
    return out


def hourly_actual_kwh(day: date, tz_name: str = TZ) -> dict[int, float]:
    out: dict[int, float] = {}
    for _t, h in day_buckets(day, tz_name):
        out[int(h)] = out.get(int(h), 0.0) + pv_w_at(h, day_factor(day)) * 300.0 / 3600.0 / 1000.0
    return out


def actual_day_kwh(day: date, tz_name: str = TZ) -> float:
    return sum(hourly_actual_kwh(day, tz_name).values())


def seed_five_min(db, day: date, *, held_back: bool | None = False, upto: datetime | None = None, gap_hours: tuple[int, int] | None = None,
                  tz_name: str = TZ) -> int:
    """Insert the whole 5-minute record of a day (every field known; `held_back` None = no held-back signal at all). `upto` stops at that UTC time,
    `gap_hours` leaves the buckets of that local hour range [from, to) out. Returns the buckets written."""
    srec.ensure(db, "solar_5min")
    rows = []
    for t, h in day_buckets(day, tz_name):
        if upto is not None and t >= upto:
            break
        if gap_hours is not None and gap_hours[0] <= h < gap_hours[1]:
            continue
        pv, hw = pv_w_at(h, day_factor(day)), house_w_at(h)
        rows.append((t.strftime("%Y-%m-%dT%H:%M:%SZ"), pv, 1, hw, 1, max(0.0, hw - pv), 1, 60.0, 1,
                     1 if held_back else 0, 0 if held_back is None else 1))
    db.executemany("INSERT OR REPLACE INTO solar_5min VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)
    db.commit()
    return len(rows)


def forecast_rows(day: date, source: str, error: float = 0.0, scale: float = 1.0) -> list[dict]:
    """The hourly rows a forecast issued the evening before would hold: the day's real hourly sun times (1 + error) times `scale`, with a cautious bound
    of 80 percent and an optimistic one of 120 percent; local hours 04 to 21 (18 rows, the edges are dark)."""
    act = hourly_actual_kwh(day)
    return [{"target_day": day.isoformat(), "hour_local": h, "kwh": round(act.get(h, 0.0) * (1 + error) * scale, 4),
             "kwh_low": round(act.get(h, 0.0) * (1 + error) * scale * 0.8, 4), "kwh_high": round(act.get(h, 0.0) * (1 + error) * scale * 1.2, 4)}
            for h in range(4, 22)]


def issue_time(day: date, tz_name: str = TZ) -> datetime:
    """The evening issue before `day`: 21:30 local of the day before, in UTC."""
    return _local_wall(day - timedelta(days=1), 21 * 60 + 30, zone(tz_name))


def _local_wall(day: date, minutes: int, tz) -> datetime:
    from intelligence.timeutil import local_wall
    return local_wall(day, minutes, tz)


def seed_forecasts(db, day: date, *, error: float = 0.0, with_b: bool = True) -> None:
    it = issue_time(day)
    srec.record_forecast(db, it, SOURCE_A, forecast_rows(day, SOURCE_A, error))
    if with_b:
        srec.record_forecast(db, it, SOURCE_B, forecast_rows(day, SOURCE_B, error, 1.05))


def would_dump_record(day: date, *, go: bool, house_p90: float, trust: str = "NOT_HIGH") -> dict:
    """A complete would-have-dumped record for the morning of `day` (every input present; the model's own answer go or no)."""
    asof = _local_wall(day - timedelta(days=1), 21 * 60 + 30, zone(TZ))
    inp = wd.WouldDumpInputs(day=day, asof_utc=asof, soc_pct=70.0, effective_reserve_pct=20.0, capacity_kwh=20.0, permitted_export_kw=2.5,
                             solar_p10_kwh=12.0, solar_p50_kwh=16.0, house_p90_kwh=house_p90, trust_label=trust, export_price_p=15.0,
                             wear_p_per_kwh=1.5, night_plan_state="REFILL_FULL", bought_last_night_kwh=0.0)
    verdict = {"run": go, "amount_kwh": 2.0 if go else 0.0, "stop_level_pct": 55.0, "net_benefit_p": 14.0, "first_blocker": None,
               "model_run": go, "model_amount_kwh": 2.0 if go else 0.0}
    return wd.build_record(inp, verdict)


def actual_day_for(day: date, *, wrong: bool = False) -> wd.ActualDay:
    """What really happened on `day`: a clean go (the room was refilled, nothing bought) or, with wrong=True, a day that bought energy by day."""
    return wd.ActualDay(day=day, wasted_solar_kwh=3.0, day_import_before_cheap_kwh=2.0 if wrong else 0.0, night_bought_kwh=0.0, min_soc_pct=40.0,
                        effective_reserve_pct=20.0, soc_refilled_by_sun_kwh=2.0)


def seed_would_dump(db, day: date, *, go: bool, graded: bool = True, wrong: bool = False) -> None:
    rec = would_dump_record(day, go=go, house_p90=round(1.2 * 14.0, 3))
    srec.record_would_dump(db, rec, _local_wall(day - timedelta(days=1), 21 * 60 + 30, zone(TZ)))
    if graded:
        srec.record_grade(db, day, wd.grade_record(rec, actual_day_for(day, wrong=wrong) if go else wd.ActualDay(day=day, wasted_solar_kwh=0.1)),
                          _local_wall(day + timedelta(days=1), 6 * 60, zone(TZ)))
