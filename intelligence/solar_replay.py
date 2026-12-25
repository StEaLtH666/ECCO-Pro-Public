"""Replay the would-have-dumped log over a run of days (work items D13, D3, D4; offline, advice only, nothing applied).

Real stored days do not exist yet (the forecast-as-issued record starts with this work), so the replay runs on SYNTHETIC days, generated here from a
seed: a seasonal sun, a house with seasonal use, a weather that comes in spells, and a forecast that is right on average with an honest error. It is a
test of the machinery (surplus.py, solar_trust.py, would_dump.py) on a whole year: does the model say "keep the energy" in winter, does the strict test
withhold HIGH until enough same-season days exist, is a graded wrong "go" ever missed, and does an untrusted day never become a run. It is NOT evidence
about the real house: the real record must replace the synthetic days as it grows. It never touches the offline evidence and reads no file.

Each day is judged on its own: the battery starts the Dump morning at `soc_start_pct` (a parameter: 100 stands for a night that refilled it), the day is
simulated twice with what REALLY happened (with and without the sale), and the evening record made from the FORECAST is graded against that.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Sequence

from . import solar_trust as st
from . import surplus as sp
from . import would_dump as wd
from .timeutil import zone

UTC = timezone.utc
TZ = "Europe/London"
LOAD_SHAPE = (0.5, 0.45, 0.4, 0.4, 0.4, 0.45, 0.8, 1.2, 1.0, 0.8, 0.8, 0.9, 1.0, 0.9, 0.8, 0.8, 1.0, 1.5, 1.8, 1.6, 1.3, 1.0, 0.8, 0.6)   # 24 local hours, sums to ~21.5


@dataclass(frozen=True)
class ReplayDay:
    day: date
    pv_actual: tuple[float, ...]       # 24 local hours, kWh in the hour
    pv_forecast: tuple[float, ...]     # the middle forecast AS ISSUED the evening before
    load_actual: tuple[float, ...]
    load_forecast: tuple[float, ...]   # the middle house-use forecast
    cloud_forecast: float              # forecast transmission 0..1 (a low one is rain or heavy cloud)


@dataclass(frozen=True)
class ReplayParams:
    capacity_kwh: float = 30.0
    round_trip: float = 0.85
    reserve_pct: float = 20.0
    margin_pct: float = 5.0
    export_kw: float = 2.5             # the permitted export (a parameter of the replay, as it is of the real model)
    export_price_p: float = 12.0
    import_day_p: float = 34.8
    wear_p: float = 1.5
    pv_lo: float = 0.70                # cautious / middle sun
    load_hi: float = 1.30              # planning / middle house use
    power_kw: float = 2.5
    duration_min: float = 120.0
    daily_cap_kwh: float = 5.0
    soc_start_pct: float = 100.0


def synthetic_days(start: date, n: int, seed: int, kwp: float = 9.5, forecast_noise: float = 0.10, load_noise: float = 0.08,
                   oracle: bool = False) -> list[ReplayDay]:
    """n consecutive synthetic days from `start`. Deterministic for a seed. `oracle` makes the forecast exactly what happened (a test of the
    machinery alone: with no forecast error a graded go must never be wrong)."""
    if not (isinstance(n, int) and 0 < n <= 800) or not isinstance(seed, int):
        raise ValueError("n is 1..800 and the seed an integer")
    rng = random.Random(seed)
    out: list[ReplayDay] = []
    weather = 0.6
    for k in range(n):
        d = start + timedelta(days=k)
        doy = d.timetuple().tm_yday
        season = math.cos(2 * math.pi * (doy + 10) / 365.0)               # +1 at midwinter, -1 at midsummer
        day_len = 12.2 - 4.4 * season
        k_clear = 3.5 - 2.5 * season                                      # clear-day kWh per kWp: 1.0 in December, 6.0 in June
        # weather in spells: it tends to stay as it was
        weather = min(0.97, max(0.12, 0.7 * weather + 0.3 * rng.choice((0.2, 0.6, 0.95)) + rng.uniform(-0.08, 0.08)))
        sunrise, sunset = 13.0 - day_len / 2.0, 13.0 + day_len / 2.0
        shape = []
        for h in range(24):
            mid = h + 0.5
            shape.append(math.sin(math.pi * (mid - sunrise) / day_len) ** 2 if sunrise < mid < sunset else 0.0)
        tot = sum(shape) or 1.0
        clear_day = kwp * k_clear
        actual = tuple(clear_day * weather * s / tot for s in shape)
        fc_cloud = min(0.97, max(0.08, weather * (1.0 + rng.gauss(0.0, forecast_noise))))
        forecast = tuple(clear_day * fc_cloud * s / tot for s in shape)
        day_load = 22.0 + 12.0 * (1 + season) / 2.0
        scale = day_load / sum(LOAD_SHAPE)
        load_f = tuple(scale * x for x in LOAD_SHAPE)
        wobble = 1.0 + rng.gauss(0.0, load_noise)
        load_a = tuple(max(0.05, x * wobble * (1.0 + rng.gauss(0.0, 0.05))) for x in load_f)
        if oracle:
            forecast, load_f = actual, load_a
        out.append(ReplayDay(d, actual, forecast, load_a, load_f, fc_cloud))
    return out


def _steps(day: ReplayDay, which: str, p: ReplayParams, tz) -> tuple[sp.HourStep, ...]:
    """06:00 on the day to 00:30 the next: the horizon of a morning Dump, from the forecast ('forecast') or from what happened ('actual')."""
    pv = day.pv_forecast if which == "forecast" else day.pv_actual
    ld = day.load_forecast if which == "forecast" else day.load_actual
    out = []
    for h in range(6, 24):
        t = datetime(day.day.year, day.day.month, day.day.day, h, tzinfo=tz).astimezone(UTC)
        if which == "forecast":
            out.append(sp.HourStep(t, 1.0, ld[h], ld[h] * p.load_hi, pv[h] * p.pv_lo, pv[h], p.export_price_p))
        else:
            out.append(sp.HourStep(t, 1.0, ld[h], ld[h], pv[h], pv[h], p.export_price_p))
    t0 = datetime(day.day.year, day.day.month, day.day.day, 0, tzinfo=tz) + timedelta(days=1)
    last_ld = ld[0] * 0.5
    out.append(sp.HourStep(t0.astimezone(UTC), 0.5, last_ld, last_ld * (p.load_hi if which == "forecast" else 1.0), 0.0, 0.0, p.export_price_p))
    return tuple(out)


def _path(steps: Sequence[sp.HourStep]) -> list[tuple[float, float, float, float | None]]:
    """What really happened: the middle values of an 'actual' step list are the real ones."""
    return [(s.hours, s.load_p50, s.pv_p50, s.export_p) for s in steps]


def replay(days: Sequence[ReplayDay], p: ReplayParams | None = None, force_trust: bool | None = None) -> list[dict]:
    """One row per day, judged in order. `force_trust` None: the strict test (solar_trust.assess) on the days before; True or False: that answer."""
    p = p or ReplayParams()
    tz = zone(TZ)
    eta = sp.eta_one_way_for(p.round_trip)
    bp = sp.BatteryParams(p.capacity_kwh, eta, 100.0, p.reserve_pct, p.margin_pct, p.export_kw)
    if not bp.valid():
        raise ValueError("battery parameters are not usable")
    scored: list[st.ScoredDay] = []
    rows: list[dict] = []
    prev_actual = None
    for d in days:
        today = d.day
        fc_total, act_total = sum(d.pv_forecast), sum(d.pv_actual)
        decision = st.DecisionDay(season=st.leaf_season_of(today), forecast_age_h=9.0, sources_kwh=(fc_total, fc_total * 0.97),
                                  rain_or_heavy_cloud=d.cloud_forecast < 0.35, shade_no_change=True, path_coverage=0.95)
        verdict = st.assess(scored, today, decision) if force_trust is None else None
        high = (verdict.label == st.HIGH) if verdict is not None else bool(force_trust)
        fsteps = _steps(d, "forecast", p, tz)
        req = sp.DumpRequest(soc_start_pct=p.soc_start_pct, steps=fsteps, battery=bp, export_price_now_p=p.export_price_p, import_day_p=p.import_day_p,
                             wear_p_per_kwh=p.wear_p, trust_high=high, prices_ok=True, night_charge_planned=False, bought_last_night_kwh=0.0,
                             sun_pool_kwh=p.capacity_kwh, power_kw=p.power_kw, duration_min=p.duration_min, daily_cap_kwh=p.daily_cap_kwh)
        v = sp.evaluate(req)
        asof = datetime(today.year, today.month, today.day, 20, tzinfo=tz).astimezone(UTC) - timedelta(days=1)
        winp = wd.WouldDumpInputs(day=today, asof_utc=asof, soc_pct=p.soc_start_pct, effective_reserve_pct=p.reserve_pct, capacity_kwh=p.capacity_kwh,
                                  permitted_export_kw=p.export_kw, solar_p10_kwh=fc_total * p.pv_lo, solar_p50_kwh=fc_total,
                                  house_p90_kwh=sum(d.load_forecast) * p.load_hi, trust_label=st.HIGH if high else st.NOT_HIGH,
                                  trust_first_blocker=None if verdict is None or high else verdict.first_blocker, export_price_p=p.export_price_p,
                                  wear_p_per_kwh=p.wear_p, bought_last_night_kwh=0.0)
        rec = wd.build_record(winp, v.as_record_verdict())
        # what really happened, with and without the sale of the MODEL's amount (the question that is graded)
        asteps = _steps(d, "actual", p, tz)
        base = sp.simulate(p.soc_start_pct, _path(asteps), bp)
        amount = rec["verdict"]["model_amount_kwh"] if rec["verdict"]["model_run"] else 0.0
        if amount > 0:
            s0 = p.soc_start_pct - amount / eta / p.capacity_kwh * 100.0
            dump = sp.simulate(s0, _path(asteps), bp)
            gap = max(0.0, (base.end_stored_kwh - dump.end_stored_kwh) * eta)
            actual = wd.ActualDay(day=today, wasted_solar_kwh=base.wasted_kwh, day_import_before_cheap_kwh=max(0.0, dump.import_kwh - base.import_kwh),
                                  night_bought_kwh=gap, min_soc_pct=dump.min_soc_pct, effective_reserve_pct=p.reserve_pct,
                                  soc_refilled_by_sun_kwh=max(0.0, amount - gap))
        else:
            actual = wd.ActualDay(day=today, wasted_solar_kwh=base.wasted_kwh)
        grade = wd.grade_record(rec, actual)
        daylight = [h for h in range(24) if d.pv_actual[h] > 0.05]
        # the share of daylight hours with solar held back, from the real day's own hours (a stand-in for the 5-minute held-back signal)
        held = 0
        if daylight:
            s_hour = _hourly_waste(d, p, bp, eta, tz)
            held = sum(1 for h in daylight if s_hour.get(h, 0.0) > 0.05)
        scored.append(st.ScoredDay(day=today, leaf_season=st.leaf_season_of(today), forecast_p50_kwh=fc_total, forecast_p10_kwh=fc_total * p.pv_lo,
                                   actual_kwh=act_total, persistence_kwh=prev_actual, curtailed_share=(held / len(daylight)) if daylight else 0.0,
                                   go=rec["verdict"]["model_run"] or None, go_wrong=(True if grade["wrong_go"] else False) if rec["verdict"]["model_run"] else None,
                                   load_p90_kwh=sum(d.load_forecast) * p.load_hi, load_actual_kwh=sum(d.load_actual)))
        prev_actual = act_total
        rows.append({"day": today.isoformat(), "trust": st.HIGH if high else st.NOT_HIGH, "trust_blocker": None if verdict is None else verdict.first_blocker,
                     "run": v.run, "run_amount_kwh": v.amount_kwh, "model_run": v.model_run, "model_amount_kwh": v.model_amount_kwh,
                     "first_blocker": v.first_blocker, "grade": grade["grade"], "wrong_go": grade["wrong_go"], "missed_benefit": grade["missed_benefit"],
                     "wasted_kwh": round(base.wasted_kwh, 3), "pv_forecast_kwh": round(fc_total, 2), "pv_actual_kwh": round(act_total, 2)})
    return rows


def _hourly_waste(d: ReplayDay, p: ReplayParams, bp: sp.BatteryParams, eta: float, tz) -> dict[int, float]:
    """Sun wasted per local hour on the real day with no sale (battery from the start level), by running the simulation one step at a time."""
    steps = _steps(d, "actual", p, tz)
    soc = p.soc_start_pct
    out: dict[int, float] = {}
    for s in steps:
        r = sp.simulate(soc, [(s.hours, s.load_p50, s.pv_p50, s.export_p)], bp)
        out[s.start.astimezone(tz).hour] = r.wasted_kwh
        soc = r.end_soc_pct
    return out


def summarise(rows: Sequence[dict]) -> dict:
    """Counts over a replay, and the first day the strict test said HIGH (None when it never did)."""
    first_high = next((r["day"] for r in rows if r["trust"] == st.HIGH), None)
    return {"days": len(rows), "model_go": sum(1 for r in rows if r["model_run"]), "runs": sum(1 for r in rows if r["run"]),
            "wrong_go": sum(1 for r in rows if r["wrong_go"]), "missed_benefit": sum(1 for r in rows if r["missed_benefit"]),
            "first_high": first_high, "high_days": sum(1 for r in rows if r["trust"] == st.HIGH),
            "run_kwh": round(sum(r["run_amount_kwh"] for r in rows if r["run"]), 3)}
