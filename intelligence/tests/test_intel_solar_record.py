#!/usr/bin/env python3
"""D2 (and the storage of D13): intelligence/solar_record.py: forecasts as issued, the 5-minute solar record and the would-have-dumped log, over an
in-memory SQL connection. Synthetic values only (the fictional year 2030).

  [4] parsers: Solcast-style periods and Forecast.Solar-style Wh periods give hourly rows; any bad value refuses the WHOLE payload
  [5] the notebook: forecasts as issued (never a later forecast), idempotent, a 5-minute running mean, held-back share,
      the once-per-day log and once-only grade, shape checks, retention
"""

from __future__ import annotations

import math
import sqlite3
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from intelligence import solar_record as sr  # noqa: E402
from intelligence import would_dump as wd  # noqa: E402

FAILURES: list[str] = []
UTC = timezone.utc
TZ = "Europe/London"
DAY = date(2030, 6, 12)
NOW = datetime(2030, 6, 11, 20, 0, tzinfo=UTC)


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def raises(fn, exc=Exception) -> bool:
    try:
        fn()
    except exc:
        return True
    return False


GO = {"run": True, "amount_kwh": 2.5, "stop_level_pct": 55.0, "net_benefit_p": 14.0, "first_blocker": None}


def full_inputs(**kw) -> wd.WouldDumpInputs:
    base = dict(day=DAY, asof_utc=NOW, soc_pct=70.0, effective_reserve_pct=20.0, capacity_kwh=30.0, permitted_export_kw=3.0,
                solar_p10_kwh=22.0, solar_p50_kwh=30.0, house_p90_kwh=16.0, trust_label="HIGH", export_price_p=12.0,
                wear_p_per_kwh=1.5, night_plan_state="ELIGIBLE", bought_last_night_kwh=0.0)
    base.update(kw)
    return wd.WouldDumpInputs(**base)


def act(**kw):
    base = dict(day=DAY, wasted_solar_kwh=0.0, day_import_before_cheap_kwh=0.0, night_bought_kwh=0.0, min_soc_pct=30.0,
                effective_reserve_pct=20.0, soc_refilled_by_sun_kwh=2.5)
    base.update(kw)
    return wd.ActualDay(**base)


r0 = wd.build_record(full_inputs())
r1 = wd.build_record(full_inputs(), GO)

section("[4] parsers")
def solcast(day, hours, kw=2.0, lo=1.0, hi=3.0, step_min=30):
    out = []
    t = datetime(2030, 6, 12, hours[0] - 1, 0, tzinfo=UTC)         # 06:00 UTC = 07:00 BST
    n = int((hours[1] - hours[0]) * 60 / step_min)
    for i in range(n):
        out.append({"period_start": (t + timedelta(minutes=step_min * i)).isoformat(), "pv_estimate": kw, "pv_estimate10": lo,
                    "pv_estimate90": hi})
    return out
rows, bad_ = sr.parse_solcast_periods(solcast(DAY, (7, 10)), TZ)
check("Solcast half-hour periods give 3 hourly rows of 2 kWh with 1 / 3 kWh bounds",
      not bad_ and len(rows) == 3 and all(r["kwh"] == 2.0 and r["kwh_low"] == 1.0 and r["kwh_high"] == 3.0 for r in rows)
      and rows[0]["hour_local"] == 7 and rows[0]["target_day"] == "2030-06-12", str(rows))
rows60, bad60 = sr.parse_solcast_periods(solcast(DAY, (7, 10), step_min=60), TZ)
check("hourly periods work too", not bad60 and len(rows60) == 3 and rows60[0]["kwh"] == 2.0)
check("no bounds: low and high are None, not zero", sr.parse_solcast_periods([{k: v for k, v in p.items() if k == "period_start" or k == "pv_estimate"}
                                                                                 for p in solcast(DAY, (7, 9), step_min=60)], TZ)[0][0]["kwh_low"] is None)
p_bad = solcast(DAY, (7, 10))
p_bad[2] = {**p_bad[2], "pv_estimate": -0.1}
check("one negative value refuses the whole payload", sr.parse_solcast_periods(p_bad, TZ) == ([], ["VALUE_INVALID"]))
p_nan = solcast(DAY, (7, 10))
p_nan[1] = {**p_nan[1], "pv_estimate": float("nan")}
check("a NaN refuses the whole payload", sr.parse_solcast_periods(p_nan, TZ)[0] == [])
p_gap = solcast(DAY, (7, 10))
del p_gap[2]
check("a gap in the periods refuses the payload", sr.parse_solcast_periods(p_gap, TZ) == ([], ["PERIODS_NOT_REGULAR"]))
p_naive = solcast(DAY, (7, 9))
p_naive[0] = {**p_naive[0], "period_start": "2030-06-12T06:00:00"}
check("a naive time refuses the payload", sr.parse_solcast_periods(p_naive, TZ) == ([], ["TIME_NOT_AWARE"]))
check("empty, wrong type and too many are refused", sr.parse_solcast_periods([], TZ)[1] == ["PERIODS_MISSING"]
      and sr.parse_solcast_periods("x", TZ)[1] == ["PERIODS_MISSING"]
      and sr.parse_solcast_periods([{"period_start": "2030-06-12T06:00:00+00:00", "pv_estimate": 1}] * 601, TZ)[1] == ["PERIODS_TOO_MANY"])
check("a repeated period is refused", sr.parse_solcast_periods([solcast(DAY, (7, 9))[0]] * 2, TZ)[1] == ["PERIOD_REPEATED"])
wh = {"2030-06-12T07:00:00+01:00": 1500, "2030-06-12T08:00:00+01:00": 2500, "2030-06-12T09:00:00+01:00": 0}
rows_wh, bad_wh = sr.parse_wh_period(wh, TZ)
check("Forecast.Solar Wh periods give kWh by local hour", not bad_wh and [r["kwh"] for r in rows_wh] == [1.5, 2.5, 0.0]
      and [r["hour_local"] for r in rows_wh] == [7, 8, 9])
check("a negative Wh refuses the payload", sr.parse_wh_period({**wh, "2030-06-12T10:00:00+01:00": -5}, TZ) == ([], ["VALUE_INVALID"]))
check("an unparseable key refuses the payload", sr.parse_wh_period({"soon": 5}, TZ) == ([], ["TIME_UNPARSEABLE"]))
check("30-minute Wh periods sum into the hour", sr.parse_wh_period({"2030-06-12T07:00:00+01:00": 400, "2030-06-12T07:30:00+01:00": 600,
                                                                     "2030-06-12T08:00:00+01:00": 0, "2030-06-12T08:30:00+01:00": 0}, TZ)[0][0]["kwh"] == 1.0)

section("[5] the sqlite notebook")
db = sqlite3.connect(":memory:")
ev = datetime(2030, 6, 11, 20, 0, tzinfo=UTC)
dawn = datetime(2030, 6, 12, 4, 0, tzinfo=UTC)
res = sr.record_forecast(db, ev, "solcast", rows)
check("a part day (3 flat hours) is stored hour by hour, NO day total is written for it, and it is reported as partial (review SC-9)",
      res == {"hours": 3, "days": 1, "partial_days": ["2030-06-12"]}
      and db.execute("SELECT COUNT(*) FROM forecast_issued_day").fetchone()[0] == 0 and db.execute("SELECT COUNT(*) FROM forecast_issued").fetchone()[0] == 3)
BELL = (0.1, 0.4, 1.0, 2.0, 3.0, 3.8, 4.2, 3.8, 3.0, 2.0, 1.0, 0.4, 0.1)           # 06:00 to 18:00, a whole summer-ish day
def whole(first=6, vals=BELL, day="2030-06-12"):
    return [{"target_day": day, "hour_local": first + i, "kwh": v, "kwh_low": round(v * 0.5, 4), "kwh_high": round(v * 1.5, 4)} for i, v in enumerate(vals)]
dbw = sqlite3.connect(":memory:")
rw = sr.record_forecast(dbw, ev, "solcast", whole())
check("a whole day is stored by hour and by day, with its total, bounds and hour count", rw == {"hours": 13, "days": 1}
      and dbw.execute("SELECT day_kwh, day_low, day_high, hours FROM forecast_issued_day").fetchone() == (round(sum(BELL), 4), round(sum(BELL) * 0.5, 4), round(sum(BELL) * 1.5, 4), 13))
check("day_is_partial: a whole bell is not partial", sr.day_is_partial(whole()) is False)
check("day_is_partial: a list that starts part-way through the sun (from 14:00) is partial", sr.day_is_partial(whole(14, (3.8, 3.0, 2.0, 1.0, 0.4, 0.1))) is True)
check("day_is_partial: a list cut off part-way through the sun (ends at the peak) is partial", sr.day_is_partial(whole(6, BELL[:8])) is True)
check("day_is_partial: a list with a gap in the hours is partial", sr.day_is_partial([r for r in whole() if r["hour_local"] != 11]) is True)
check("day_is_partial: too few rows are partial even when the shape looks whole", sr.day_is_partial(whole(9, (0.1, 1.0, 3.0, 1.0, 0.1))) is True)
check("day_is_partial: six rows that begin and end near zero are whole, and a whole 24-hour day of no sun is whole (R3B-SC-3: a short all-zero list is not, see [5d])",
      sr.day_is_partial(whole(9, (0.1, 1.0, 3.0, 3.0, 1.0, 0.1))) is False and sr.day_is_partial(whole(0, (0.0,) * 24)) is False)
check("day_is_partial: junk rows are partial, never an exception", sr.day_is_partial([{"x": 1}]) is True and sr.day_is_partial([]) is True)

section("[5b] SC-9 (round 3): the edge rule judges only a day that is also short for its date, on realistic winter, spring and summer shapes")
DEC, JAN, OCT = "2030-12-21", "2031-01-15", "2030-10-01"


def old_rule(rows):
    """The round-2 rule, kept here as a reference: the edge test on every day, whatever its length."""
    by = {int(r["hour_local"]): float(r["kwh"]) for r in rows}
    hs = sorted(by)
    if len(hs) < sr.MIN_WHOLE_DAY_HOURS or any(b - a != 1 for a, b in zip(hs, hs[1:])):
        return True
    pk = max(by.values())
    return pk > 0 and (by[hs[0]] > sr.PARTIAL_EDGE_SHARE * pk or by[hs[-1]] > sr.PARTIAL_EDGE_SHARE * pk)


DULL = (0.04, 0.06, 0.08, 0.10, 0.10, 0.08, 0.06, 0.04)                 # the review's probe: a whole, flat, dull winter day, 08:00 to 15:00
CLEAR_DEC = (0.05, 0.45, 0.90, 1.20, 1.25, 1.00, 0.50, 0.08)             # a clear 21 December, 08:00 to 15:00
check("the review's probe: the old rule calls a whole dull winter day partial", old_rule(whole(8, DULL, day=DEC)) is True)
check("a whole, flat, dull winter day (08:00 to 15:00, edges at 40 percent of its peak) is NOT partial", sr.day_is_partial(whole(8, DULL, day=DEC)) is False)
check("a clear winter day is not partial", sr.day_is_partial(whole(8, CLEAR_DEC, day=DEC)) is False)
check("a flat day of 8 equal hours (edges at 100 percent of the peak) is not partial in December", sr.day_is_partial(whole(8, (0.05,) * 8, day=DEC)) is False
      and sr.day_is_partial(whole(8, (0.05,) * 8, day=JAN)) is False)
check("a dull whole January day of 8 rows and a 7-row dull December day are not partial", sr.day_is_partial(whole(8, DULL, day=JAN)) is False
      and sr.day_is_partial(whole(9, DULL[1:], day=DEC)) is False)
check("a dull winter day stored through record_forecast has its total and is not reported partial, and reads back as whole",
      (lambda d: sr.record_forecast(d, ev, "solcast", whole(8, DULL, day=DEC)) == {"hours": 8, "days": 1}
       and d.execute("SELECT day_kwh, hours FROM forecast_issued_day").fetchone() == (round(sum(DULL), 4), 8)
       and all(g["partial_day"] is False for g in sr.forecast_as_issued(d, "solcast", date(2030, 12, 21), before_utc=datetime(2030, 12, 21, 3, 0, tzinfo=UTC))))(sqlite3.connect(":memory:")))
# a list that starts or ends part-way through the sun is still partial in winter: too few rows, or short with a big edge
check("winter: a list that starts at 10:00 (6 rows, the first at 72 percent of the peak) is partial", sr.day_is_partial(whole(10, CLEAR_DEC[2:], day=DEC)) is True)
check("winter: a list from 11:00 (5 rows) or from 13:00 (3 rows) is partial by its length", sr.day_is_partial(whole(11, CLEAR_DEC[3:], day=DEC)) is True
      and sr.day_is_partial(whole(13, CLEAR_DEC[5:], day=DEC)) is True)
check("winter: a list cut off at 13:00 (6 rows, the last at 80 percent of the peak) is partial", sr.day_is_partial(whole(8, CLEAR_DEC[:6], day=DEC)) is True)
check("winter: a 4-row morning (08:00 to 11:00) is partial", sr.day_is_partial(whole(8, CLEAR_DEC[:4], day=DEC)) is True)
SUMMER_FULL = (0.0,) * 4 + (0.05,) + BELL + (0.05,) + (0.0,) * 3
check("summer: a whole day listed from 04:00 to 20:00 (17 rows) and a whole Solcast-style 24-hour day are not partial", sr.day_is_partial(whole(4, SUMMER_FULL[:17], day="2030-06-21")) is False
      and sr.day_is_partial(whole(0, (0.0,) * 5 + BELL + (0.0,) * 6, day="2030-06-21")) is False)
check("summer: a 9-row list that starts at 10:00 on the way up (71 percent of the peak), a list from noon and a list cut at the peak are partial",
      sr.day_is_partial(whole(10, BELL[4:], day="2030-06-21")) is True and sr.day_is_partial(whole(12, BELL[6:], day="2030-06-21")) is True
      and sr.day_is_partial(whole(6, BELL[:8], day="2030-06-21")) is True)
check("autumn: a whole dull day of 11 rows is not partial, and a list of 8 rows from 10:00 is", sr.day_is_partial(whole(7, (0.2, 0.3, 0.4, 0.5, 0.5, 0.5, 0.5, 0.4, 0.3, 0.3, 0.2), day=OCT)) is False
      and sr.day_is_partial(whole(10, (1.6, 1.7, 1.4, 1.0, 0.7, 0.4, 0.2, 0.05), day=OCT)) is True)
check("without a date (none given, none on the rows) the edge rule always applies: the strict reading, only ever a withheld total",
      sr.day_is_partial([{"hour_local": 8 + i, "kwh": v} for i, v in enumerate(DULL)]) is True
      and sr.day_is_partial([{"hour_local": 8 + i, "kwh": v} for i, v in enumerate(DULL)], day=date(2030, 12, 21)) is False)
check("rows of two different days carry no single date: the strict reading", sr.day_is_partial(whole(8, DULL, day=DEC)[:4] + whole(12, DULL[4:], day="2030-12-22")) is True)
check("the day length is sane: 7 to 8.2 hours on 21 December, 16 to 17 on 21 June, about 12 at the equinox, 0 and 24 at the poles' extremes",
      7.0 < sr.daylight_hours(date(2030, 12, 21)) < 8.2 and 16.0 < sr.daylight_hours(date(2030, 6, 21)) < 17.0 and 11.5 < sr.daylight_hours(date(2030, 3, 20)) < 12.5
      and sr.daylight_hours(date(2030, 12, 21), 89.0) == 0.0 and sr.daylight_hours(date(2030, 6, 21), 89.0) == 24.0)
_real_daylight = sr.daylight_hours
sr.daylight_hours = lambda d, latitude_deg=0.0: 99.0                      # mutant: every day counts as short, so the edge rule judges all (the round-2 behaviour)
try:
    mutant_partial = sr.day_is_partial(whole(8, DULL, day=DEC))
finally:
    sr.daylight_hours = _real_daylight
check("mutant: with the length test removed the dull winter day is partial again (so the checks above need it)", mutant_partial is True and sr.day_is_partial(whole(8, DULL, day=DEC)) is False)

section("[5c] SC-4 (round 3 review): the dark zero rows at the ends of a list are not hours of sun, so a list cut at either end is partial even when it is 12 rows long")
MAR = "2030-03-20"
SPRING = (0.1, 0.5, 1.2, 2.0, 2.7, 3.1, 3.2, 3.0, 2.5, 1.8, 1.0, 0.4, 0.1)           # 06:00 to 18:00 on 20 March
JUN = "2030-06-21"


def listed(day, sun_first, vals, first=0, last=23):
    """A provider-style list of every hour from `first` to `last` with the dark hours as zeros and `vals` from `sun_first`; no row is skipped."""
    sun = {sun_first + i: v for i, v in enumerate(vals)}
    return [{"target_day": day, "hour_local": h, "kwh": sun.get(h, 0.0), "kwh_low": None, "kwh_high": None} for h in range(first, last + 1)]


def old_rule_r3(rows, day):
    """The round-3 builder's rule, kept as a reference: the length test counts EVERY row, dark zeros included."""
    by = {int(r["hour_local"]): float(r["kwh"]) for r in rows}
    hs = sorted(by)
    if len(hs) < sr.MIN_WHOLE_DAY_HOURS or any(b - a != 1 for a, b in zip(hs, hs[1:])):
        return True
    if not len(hs) < math.floor(sr.daylight_hours(day)):
        return False
    pk = max(by.values())
    return pk > 0 and (by[hs[0]] > sr.PARTIAL_EDGE_SHARE * pk or by[hs[-1]] > sr.PARTIAL_EDGE_SHARE * pk)


D21, M20, J21 = date(2030, 12, 21), date(2030, 3, 20), date(2030, 6, 21)
cut_cases = {
    "21 December from 11:00 (13 rows)": (DEC, D21, listed(DEC, 11, CLEAR_DEC[3:], first=11)),
    "21 December from 12:00 (12 rows)": (DEC, D21, listed(DEC, 12, CLEAR_DEC[4:], first=12)),
    "21 December from 00:00 to 11:00 (12 rows)": (DEC, D21, listed(DEC, 8, CLEAR_DEC[:4], last=11)),
    "20 March from 12:00 (12 rows)": (MAR, M20, listed(MAR, 12, SPRING[6:], first=12)),
    "20 March from 00:00 to 12:00 (13 rows)": (MAR, M20, listed(MAR, 6, SPRING[:7], last=12)),
    "21 June from 11:00 (13 rows)": (JUN, J21, listed(JUN, 11, BELL[5:], first=11)),
    "21 June from 00:00 to 12:00 (13 rows)": (JUN, J21, listed(JUN, 6, BELL[:7], last=12)),
}
for label, (dstr, dd, rws) in cut_cases.items():
    old_missed = not label.startswith("21 June")                      # in June 13 rows are still shorter than the day, so the round-3 rule caught those
    check(f"{label}: partial now ({len(rws)} rows)" + (", and the round-3 rule read it as whole (the review's probe)" if old_missed else ""),
          sr.day_is_partial(rws) is True and sr.day_is_partial(rws, day=dd) is True and old_rule_r3(rws, dd) is (not old_missed), f"{sr.day_is_partial(rws, day=dd)} {old_rule_r3(rws, dd)}")
check("whole days listed hour by hour with the dark hours as zeros are NOT partial: a clear December day, a dull December day, a spring day, a summer day",
      sr.day_is_partial(listed(DEC, 8, CLEAR_DEC)) is False and sr.day_is_partial(listed(DEC, 8, DULL)) is False and sr.day_is_partial(listed(MAR, 6, SPRING)) is False
      and sr.day_is_partial(listed(JUN, 6, BELL)) is False and sr.day_is_partial(listed(DEC, 8, (0.0,) * 8)) is False)
check("a dull whole winter day with an 8-hour sun span keeps its total whether the zeros are listed or not", sr.day_is_partial(listed(DEC, 8, DULL)) is False
      and sr.day_is_partial(whole(8, DULL, day=DEC)) is False and sr.day_is_partial(listed(DEC, 8, DULL), day=D21) is False)
dbc = sqlite3.connect(":memory:")
rc = sr.record_forecast(dbc, ev, "solcast", cut_cases["21 December from 11:00 (13 rows)"][2])
check("a truncated 21 December list is stored hour by hour but gets NO day total, and reads back as partial (the review's probe wrote 4.03 kWh as the day)",
      rc == {"hours": 13, "days": 1, "partial_days": [DEC]} and dbc.execute("SELECT COUNT(*) FROM forecast_issued_day").fetchone()[0] == 0
      and all(g["partial_day"] is True for g in sr.forecast_as_issued(dbc, "solcast", D21, before_utc=datetime(2030, 12, 22, 0, 0, tzinfo=UTC))))
rc2 = sr.record_forecast(sqlite3.connect(":memory:"), ev, "solcast", listed(DEC, 8, CLEAR_DEC))
check("the same day listed whole is stored with its total", rc2 == {"hours": 24, "days": 1})
_real_dl = sr.daylight_hours
sr.daylight_hours = lambda d, latitude_deg=0.0: 3.0                      # mutant: a day is never short, so the edge rule never fires
try:
    mut_edge = sr.day_is_partial(cut_cases["21 December from 11:00 (13 rows)"][2], day=D21)
finally:
    sr.daylight_hours = _real_dl
check("mutant: with the length test never firing the cut list reads as whole again (so the checks above need the sun-span count)", mut_edge is False
      and sr.day_is_partial(cut_cases["21 December from 11:00 (13 rows)"][2], day=D21) is True)

section("[5e] R3B-SC-3 (round 3, second review): a list that holds only dark hours is whole only when it covers the sun-up hours of its date")


def old_zero_rule(rows):
    """The rule before this fix, kept as a reference: an all-zero list with enough rows and no gap was whole, wherever in the day it lay."""
    by = {int(r["hour_local"]): float(r["kwh"]) for r in rows}
    hs = sorted(by)
    if len(hs) < sr.MIN_WHOLE_DAY_HOURS or any(b - a != 1 for a, b in zip(hs, hs[1:])):
        return True
    return False if not any(v > 0 for v in by.values()) else None


ZERO_PROBES = {"16:00 to 23:00": (16, 23), "17:00 to 23:00": (17, 23), "18:00 to 23:00": (18, 23),
               "00:00 to 05:00": (0, 5), "00:00 to 06:00": (0, 6), "00:00 to 07:00": (0, 7)}
for label, (a0, a1) in ZERO_PROBES.items():
    zl = listed(DEC, 99, (), first=a0, last=a1)
    check(f"21 December, only dark hours {label} ({len(zl)} rows, all zero): partial now (the review's probe read it whole and gave it a 0 kWh day)",
          old_zero_rule(zl) is False and sr.day_is_partial(zl) is True and sr.day_is_partial(zl, day=D21) is True, f"{sr.day_is_partial(zl, day=D21)}")
full_zero = listed(DEC, 99, (), first=0, last=23)
check("a full 24-hour all-zero day (a day of no sun at all) is still whole, with or without the date",
      sr.day_is_partial(full_zero) is False and sr.day_is_partial(full_zero, day=D21) is False and sr.day_is_partial(listed(JUN, 99, (), first=0, last=23), day=J21) is False)
check("an all-zero list that reaches over the whole sun-up span of its date is whole: 06:00 to 18:00 and 07:00 to 17:00 on 21 December",
      sr.day_is_partial(listed(DEC, 99, (), first=6, last=18), day=D21) is False and sr.day_is_partial(listed(DEC, 99, (), first=7, last=17), day=D21) is False)
check("an all-zero list that stops short of the sun-up span, at either end, is partial: 10:00 to 17:00 and 06:00 to 14:00 on 21 December",
      sr.day_is_partial(listed(DEC, 99, (), first=10, last=17), day=D21) is True and sr.day_is_partial(listed(DEC, 99, (), first=6, last=14), day=D21) is True)
check("an all-zero list of 08:00 to 15:00 (8 rows, the list the old test called whole) is partial on 21 June and on 20 March, where the day is longer than the list",
      sr.day_is_partial(listed(JUN, 99, (), first=8, last=15), day=J21) is True and sr.day_is_partial(listed(MAR, 99, (), first=8, last=15), day=M20) is True)
check("without a date (none given, none on the rows) the longest day of the year is the measure, the stricter reading: 17 hours do not cover it, 24 do",
      sr.day_is_partial([{"hour_local": h, "kwh": 0.0} for h in range(4, 21)]) is True and sr.day_is_partial([{"hour_local": h, "kwh": 0.0} for h in range(0, 24)]) is False)
check("polar night has no sun-up hours to cover (a short all-zero list is whole there), midnight sun needs the whole day",
      sr.day_is_partial(listed(DEC, 99, (), first=10, last=15), day=D21, latitude_deg=89.0) is False
      and sr.day_is_partial(listed(JUN, 99, (), first=6, last=20), day=J21, latitude_deg=89.0) is True and sr.day_is_partial(full_zero, day=J21, latitude_deg=89.0) is False)
check("a list with a lit hour still follows the edge rule only (the clear December day listed 08:00 to 15:00 stays whole)", sr.day_is_partial(listed(DEC, 8, CLEAR_DEC, first=8, last=15), day=D21) is False)
dbz = sqlite3.connect(":memory:")
rz = sr.record_forecast(dbz, ev, "solcast", listed(DEC, 99, (), first=16, last=23))
check("a 16:00 to 23:00 list of 21 December is stored hour by hour but gets NO day total (never a 0 kWh day), is reported partial, and reads back as partial",
      rz == {"hours": 8, "days": 1, "partial_days": [DEC]} and dbz.execute("SELECT COUNT(*) FROM forecast_issued_day").fetchone()[0] == 0
      and dbz.execute("SELECT COUNT(*) FROM forecast_issued").fetchone()[0] == 8
      and all(g["partial_day"] is True for g in sr.forecast_as_issued(dbz, "solcast", D21, before_utc=datetime(2030, 12, 22, 0, 0, tzinfo=UTC))))
dbz2 = sqlite3.connect(":memory:")
rz2 = sr.record_forecast(dbz2, ev, "solcast", full_zero)
check("a full all-zero day is stored with its 0 kWh total (a real day of no sun)", rz2 == {"hours": 24, "days": 1}
      and dbz2.execute("SELECT day_kwh, hours FROM forecast_issued_day").fetchone() == (0.0, 24))
_real_dl2 = sr.daylight_hours
sr.daylight_hours = lambda d, latitude_deg=0.0: 0.0                      # mutant: no day has sun-up hours to cover, so every all-zero list is whole (the behaviour before the fix)
try:
    mut_zero = [sr.day_is_partial(listed(DEC, 99, (), first=a0, last=a1), day=D21) for (a0, a1) in ZERO_PROBES.values()]
finally:
    sr.daylight_hours = _real_dl2
check("mutant: with no sun-up hours to cover every probe list reads as whole again (so the checks above need the coverage rule)", mut_zero == [False] * 6
      and all(sr.day_is_partial(listed(DEC, 99, (), first=a0, last=a1), day=D21) is True for (a0, a1) in ZERO_PROBES.values()))

dbp = sqlite3.connect(":memory:")
rp = sr.record_forecast(dbp, ev, "solcast", whole() + whole(14, (3.8, 3.0, 2.0, 1.0, 0.4, 0.1), day="2030-06-13"))
check("a whole day and a part day in one payload: the part day has its hours but no total, only the whole day has a total",
      rp == {"hours": 19, "days": 2, "partial_days": ["2030-06-13"]}
      and dbp.execute("SELECT target_day FROM forecast_issued_day").fetchall() == [("2030-06-12",)]
      and dbp.execute("SELECT COUNT(*) FROM forecast_issued WHERE target_day='2030-06-13'").fetchone()[0] == 6)
got_whole = sr.forecast_as_issued(dbw, "solcast", DAY, before_utc=datetime(2030, 6, 12, 3, 0, tzinfo=UTC))
got_part = sr.forecast_as_issued(dbp, "solcast", date(2030, 6, 13), before_utc=datetime(2030, 6, 12, 3, 0, tzinfo=UTC))
check("a forecast read back says whether the day was partial, on every row, so a part day is never scored as a whole one",
      got_whole is not None and all(g["partial_day"] is False for g in got_whole) and got_part is not None and all(g["partial_day"] is True for g in got_part))
sr.record_forecast(db, ev, "solcast", rows)
check("storing the same issue again changes nothing (idempotent)", db.execute("SELECT COUNT(*) FROM forecast_issued").fetchone()[0] == 3)
sr.record_forecast(db, ev, "forecast_solar", rows_wh)
rows_dawn = [{**r, "kwh": r["kwh"] + 1.0} for r in rows]
sr.record_forecast(db, dawn, "solcast", rows_dawn)
check("both sources and both issue times are kept apart", db.execute("SELECT COUNT(DISTINCT source) FROM forecast_issued").fetchone()[0] == 2
      and db.execute("SELECT COUNT(DISTINCT issued_utc) FROM forecast_issued").fetchone()[0] == 2)
a = sr.forecast_as_issued(db, "solcast", DAY, before_utc=datetime(2030, 6, 12, 3, 0, tzinfo=UTC))
b = sr.forecast_as_issued(db, "solcast", DAY, before_utc=datetime(2030, 6, 12, 5, 0, tzinfo=UTC))
check("a score sees the forecast as issued before the decision, never a later one",
      a is not None and a[0]["kwh"] == 2.0 and b is not None and b[0]["kwh"] == 3.0 and a[0]["issued_utc"] < b[0]["issued_utc"])
check("no forecast before the first issue", sr.forecast_as_issued(db, "solcast", DAY, before_utc=datetime(2030, 6, 11, 19, 0, tzinfo=UTC)) is None)
check("an unknown source or day gives None", sr.forecast_as_issued(db, "other", DAY, before_utc=dawn) is None)
check("a source name with odd characters is refused", raises(lambda: sr.record_forecast(db, ev, "Sol cast!", rows), sr.RecordError)
      and raises(lambda: sr.record_forecast(db, ev, "x" * 40, rows), sr.RecordError))
check("a naive issue time, no rows, a bad row are refused", raises(lambda: sr.record_forecast(db, datetime(2030, 6, 11), "solcast", rows), sr.RecordError)
      and raises(lambda: sr.record_forecast(db, ev, "solcast", []), sr.RecordError)
      and raises(lambda: sr.record_forecast(db, ev, "solcast", [{**rows[0], "kwh": float("nan")}]), sr.RecordError)
      and raises(lambda: sr.record_forecast(db, ev, "solcast", [rows[0], rows[0]]), sr.RecordError))
check("a refused write leaves nothing half-written", db.execute("SELECT COUNT(*) FROM forecast_issued").fetchone()[0] == 3 + 3 + 3)

t0 = datetime(2030, 6, 12, 10, 3, 20, tzinfo=UTC)
k1 = sr.record_sample(db, t0, pv_w=3000.0, house_w=500.0, soc_pct=60.0)
k2 = sr.record_sample(db, t0 + timedelta(seconds=60), pv_w=3600.0, house_w=700.0, held_back=False)
row = sr.five_min_rows(db, datetime(2030, 6, 12, 10, 0, tzinfo=UTC), datetime(2030, 6, 12, 10, 10, tzinfo=UTC))
check("two readings in one 5-minute bucket give their mean, with counts", k1 == k2 == "2030-06-12T10:00:00Z" and len(row) == 1
      and row[0]["pv_w"] == 3300.0 and row[0]["pv_n"] == 2 and row[0]["house_w"] == 600.0 and row[0]["soc_pct"] == 60.0 and row[0]["soc_n"] == 1
      and row[0]["grid_w"] is None, str(row))
sr.record_sample(db, t0 + timedelta(minutes=5), pv_w=3000.0, held_back=True)
sr.record_sample(db, t0 + timedelta(minutes=10), pv_w=10.0)
sr.record_sample(db, t0 + timedelta(minutes=15), pv_w=3000.0, held_back=False)
rows5 = sr.five_min_rows(db, datetime(2030, 6, 12, 10, 0, tzinfo=UTC), datetime(2030, 6, 12, 11, 0, tzinfo=UTC))
check("held-back share counts daylight buckets only (a short list needs its own small minimum)", sr.held_back_share(rows5, min_daylight_buckets=3) == 1 / 3, str(sr.held_back_share(rows5, min_daylight_buckets=3)))
check("the same three buckets are not a day under the default minimum: unknown, never a share", sr.held_back_share(rows5) is None)
def day_rows(n, known, held=0):
    """n daylight buckets, `known` of them with a held-back signal, `held` of those marked held back (the first ones)."""
    return [{"pv_w": 3000.0, "held_known": 1 if i < known else 0, "held_back": 1 if i < held else 0} for i in range(n)]
check("one known bucket among 144 is NOT a clean day: unknown (review SC-4)", sr.held_back_share(day_rows(144, 1)) is None)
check("half known is unknown", sr.held_back_share(day_rows(144, 72)) is None)
check("just below 90 percent known (129 of 144) is unknown, at 90 percent (130 of 144) it is a share over the known ones",
      sr.held_back_share(day_rows(144, 129)) is None and sr.held_back_share(day_rows(144, 130, held=13)) == 13 / 130)
check("fully known is the plain share", sr.held_back_share(day_rows(144, 144, held=36)) == 0.25 and sr.held_back_share(day_rows(144, 144)) == 0.0)
check("fewer than 36 daylight buckets is not a day, at 36 it is", sr.held_back_share(day_rows(35, 35)) is None and sr.held_back_share(day_rows(36, 36)) == 0.0)
check("unknown buckets are not counted as 'not held back' in the share", sr.held_back_share(day_rows(144, 130, held=65)) == 0.5)
check("bad limits give unknown, never an exception", sr.held_back_share(day_rows(144, 144), min_known_share=0.0) is None
      and sr.held_back_share(day_rows(144, 144), min_daylight_buckets=0) is None and sr.held_back_share(day_rows(144, 144), min_known_share=float("nan")) is None)
check("no held-back signal at all is None, not zero", sr.held_back_share([{"pv_w": 3000.0, "held_known": 0, "held_back": 0}], min_daylight_buckets=1) is None
      and sr.held_back_share([]) is None)
check("an unread field adds nothing and is not stored as zero", sr.record_sample(db, t0 + timedelta(minutes=30), house_w=400.0) and
      sr.five_min_rows(db, datetime(2030, 6, 12, 10, 30, tzinfo=UTC), datetime(2030, 6, 12, 10, 35, tzinfo=UTC))[0]["pv_w"] is None)
check("bad readings are refused", raises(lambda: sr.record_sample(db, t0, pv_w=-5.0), sr.RecordError)
      and raises(lambda: sr.record_sample(db, t0, soc_pct=101.0), sr.RecordError)
      and raises(lambda: sr.record_sample(db, t0, pv_w=float("nan")), sr.RecordError)
      and raises(lambda: sr.record_sample(db, datetime(2030, 6, 12, 10, 0), pv_w=1.0), sr.RecordError)
      and raises(lambda: sr.record_sample(db, t0, held_back="yes"), sr.RecordError))

check("the first record of a day is stored, a second one is refused", sr.record_would_dump(db, r0, NOW) is True
      and sr.record_would_dump(db, r1, NOW) is False
      and db.execute("SELECT mode FROM would_dump_log WHERE day=?", (DAY.isoformat(),)).fetchone()[0] == wd.MODE_INPUTS_ONLY)
check("an invalid record is refused", raises(lambda: sr.record_would_dump(db, {"x": 1}, NOW), sr.RecordError)
      and raises(lambda: sr.record_would_dump(db, {**r1, "verdict": {**GO}, "inputs_complete": False}, NOW), sr.RecordError))
gr = wd.grade_record(r0, act(wasted_solar_kwh=3.0))
check("the grade is attached once", sr.record_grade(db, DAY, gr, NOW + timedelta(days=1)) is True
      and sr.record_grade(db, DAY, wd.grade_record(r0, act()), NOW + timedelta(days=2)) is False)
out = sr.would_dump_rows(db, DAY, DAY + timedelta(days=1))
check("the rows read back with record and grade", len(out) == 1 and out[0]["grade"] == wd.G_MISSED_BENEFIT and out[0]["record"]["day"] == DAY.isoformat()
      and out[0]["would_run"] is False and out[0]["first_blocker"] == wd.BLOCKER_MODEL_NOT_RUN)
check("an invalid grade is refused", raises(lambda: sr.record_grade(db, DAY, {"grade": "NICE"}, NOW), sr.RecordError))

db2 = sqlite3.connect(":memory:")
db2.execute("CREATE TABLE solar_5min (x INTEGER)")
check("a table of that name with another shape is refused, never altered", raises(lambda: sr.record_sample(db2, t0, pv_w=1.0), sr.RecordError)
      and [r[1] for r in db2.execute("PRAGMA table_info(solar_5min)").fetchall()] == ["x"])
check("readers return nothing for a missing or incompatible table", sr.five_min_rows(db2, t0, t0 + timedelta(hours=1)) == []
      and sr.would_dump_rows(sqlite3.connect(":memory:"), DAY, DAY + timedelta(days=1)) == []
      and sr.forecast_as_issued(sqlite3.connect(":memory:"), "solcast", DAY, before_utc=ev) is None)
check("retention deletes old forecast and 5-minute rows, keeps the log", sr.retention(db, datetime(2033, 1, 1, tzinfo=UTC)) > 0
      and db.execute("SELECT COUNT(*) FROM forecast_issued").fetchone()[0] == 0
      and db.execute("SELECT COUNT(*) FROM would_dump_log").fetchone()[0] == 1)
check("a retention under 30 days is refused", raises(lambda: sr.retention(db, NOW, 7), sr.RecordError))

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
