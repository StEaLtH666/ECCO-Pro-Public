#!/usr/bin/env python3
"""runtime/solar_coord.py: a forecast list that covers only PART of a day is discarded, never scored and never counted as a fresh second source (pull request 96 coverage gap CI-G3).
SYNTHETIC values only (the fictional year 2030); a real store in a temporary directory, no Home Assistant.

A forecast that is stored as a part day (a list of the afternoon hours only) has a total far below the day's. If solar_coord._as_issued ignored the flag, the scorer would take that short total
for a whole day (the cautious bound would then look better than it was) and a part-day list would count as a fresh second source on the decision day. It matters only with the strict test
switched on, which is off by default. Both seeded-day suites use whole days only, so nothing could see the flag.

  [1] the scorer       day D1: the whole 5-minute record and a whole-day forecast issued the evening before: the day is scored with a p50 and a p10.
                       day D2: the whole record and a list of the hours 12 to 20 only (record_forecast reports it under partial_days): the forecast figures are None, the measured sun is still read
  [2] _as_issued       the same call directly: a whole-day forecast is read, the part-day list gives None
  [3] the decision day  a decision day whose planning source has only a part-day list: no forecast age, the source is absent from the sources and from the weak sources, H5 is not proven, NOT_HIGH;
                       the control (a whole-day list for another day) has all of them
  [4] mutation         a copy of solar_coord.py in which _as_issued reads the flag as absent is caught by [1] to [3]

Test-only. Reads no file but the module under test and writes only to a temporary directory.
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import types
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

TESTS = Path(__file__).resolve().parent
REPO = TESTS.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(1, str(TESTS))
sys.path.insert(2, str(REPO / "intelligence" / "tests"))

import _harness as H  # noqa: E402,F401

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


import _solar_coord_fixtures as fx  # noqa: E402
from custom_components.ecco_intelligence.runtime import solar_coord as REAL  # noqa: E402
from custom_components.ecco_intelligence.runtime import store as S  # noqa: E402
from intelligence import solar_record as sr  # noqa: E402
from intelligence import solar_trust as ST  # noqa: E402
from intelligence.timeutil import local_wall, zone  # noqa: E402

UTC = timezone.utc
TZ = "Europe/London"
D1, D2, D3, D4 = date(2030, 8, 18), date(2030, 8, 19), date(2030, 8, 21), date(2030, 8, 22)
SRC = (REPO / "custom_components" / "ecco_intelligence" / "runtime" / "solar_coord.py").read_text(encoding="utf-8")


def local_utc(day: date, hour: int, minute: int = 0) -> datetime:
    return local_wall(day, hour * 60 + minute, zone(TZ))


def make_store(tmp: Path) -> S.RuntimeStateStore:
    (tmp / "ecco" / "intelligence").mkdir(parents=True)
    st = S.RuntimeStateStore(str(tmp))
    ok, why = st.try_open()
    assert ok, why
    return st


def forecast_map(M):
    return M.ForecastMap((M.ForecastSource("forecast_a", "sensor.test_forecast_a", "detailedForecast", "solcast_periods"),
                          M.ForecastSource("forecast_b", "sensor.test_forecast_b", "wh_period", "wh_period")), "forecast_a")


def part_day(day: date, source: str, hours=range(12, 21)) -> list[dict]:
    return [r for r in fx.forecast_rows(day, source) if r["hour_local"] in hours]


def seeded_store(tmp: Path):
    """D1 and D2 have a whole record; D1 a whole-day forecast for both sources; D2 a list of the hours 12 to 20 only for the planning source; D3 has a part-day list from the planning source only,
    D4 a whole-day list from the planning source (the control)."""
    store = make_store(tmp)
    db = sqlite3.connect(str(store.root / S.SOLAR_RECORD_FILE))
    db.execute("PRAGMA synchronous=OFF")
    for d in (D1, D2):
        fx.seed_five_min(db, d)
    fx.seed_forecasts(db, D1, error=0.02)
    reported = sr.record_forecast(db, fx.issue_time(D2), fx.SOURCE_A, part_day(D2, fx.SOURCE_A))
    sr.record_forecast(db, local_utc(D3 - timedelta(days=1), 20, 0), fx.SOURCE_A, part_day(D3, fx.SOURCE_A))
    sr.record_forecast(db, local_utc(D4 - timedelta(days=1), 20, 0), fx.SOURCE_A, fx.forecast_rows(D4, fx.SOURCE_A))
    db.commit()
    db.close()
    return store, reported


def cases(M, emit, which=None):
    def on(n):
        return which is None or n in which
    with tempfile.TemporaryDirectory() as d:
        store, reported = seeded_store(Path(d))
        fm = forecast_map(M)
        if on("1"):
            emit("1: record_forecast reports the list of hours 12 to 20 as a partial day", reported.get("partial_days") == [D2.isoformat()], str(reported))
            sd = M.scored_days(store, fm, TZ, D3, lookback_days=3, now=local_utc(D3, 0, 5))
            by = {x.day: x for x in sd}
            emit("1: D1 (whole record, whole-day forecast issued the evening before) is scored with a p50 and a p10 from the forecast and a measured day", D1 in by and by[D1].forecast_p50_kwh is not None and by[D1].forecast_p10_kwh is not None and by[D1].actual_kwh is not None, str(by.get(D1)))
            emit("1: D2 (whole record, part-day forecast): the forecast p50 and p10 are None, the sun is still measured", D2 in by and by[D2].forecast_p50_kwh is None and by[D2].forecast_p10_kwh is None and by[D2].actual_kwh is not None, str(by.get(D2)))
            emit("1: the part-day list is a much shorter total than the day (so a scorer that took it would have scored a bad forecast as a good one)",
                 sum(r["kwh"] for r in part_day(D2, fx.SOURCE_A)) < 0.9 * sum(r["kwh"] for r in fx.forecast_rows(D2, fx.SOURCE_A)), "")
        if on("2"):
            start2 = M.day_bounds(D2, zone(TZ))[0]
            start1 = M.day_bounds(D1, zone(TZ))[0]
            emit("2: _as_issued gives the whole-day forecast of D1 (p50 and p10)", (lambda g: g is not None and g["p50"] > 0 and g["p10"] is not None)(M._as_issued(store, fx.SOURCE_A, D1, start1)), "")
            emit("2: _as_issued gives None for the part-day list of D2", M._as_issued(store, fx.SOURCE_A, D2, start2) is None, str(M._as_issued(store, fx.SOURCE_A, D2, start2)))
        if on("3"):
            now = local_utc(D3 - timedelta(days=1), 21, 0)
            inp = SimpleNamespace(now=now)
            prov = M.StoredTrust(store, fm, TZ, lookback_days=3)
            dd = prov.decision(inp, D3, now)
            emit("3: a decision day whose planning source has only a part-day list: no forecast age and no source counted", dd.forecast_age_h is None and dd.sources_kwh == (), str(dd))
            v = prov(inp, D3)
            emit("3: that source is not among the weak sources (it is not counted at all)", prov.weak_sources == () and not any(n.startswith(M.WEAK_PROOF_CODE) for n in v.notes), f"{prov.weak_sources} {v.notes}")
            emit("3: the verdict is NOT_HIGH and lists H5 (the forecast conditions) as not proven", v.label == ST.NOT_HIGH and ST.CRITERIA[4] in v.not_proven, f"{v.label} {v.not_proven}")
            now4 = local_utc(D4 - timedelta(days=1), 21, 0)
            prov4 = M.StoredTrust(store, fm, TZ, lookback_days=3)
            dd4 = prov4.decision(SimpleNamespace(now=now4), D4, now4)
            prov4(SimpleNamespace(now=now4), D4)
            emit("3: control: a whole-day list for D4 gives a forecast age (1 hour), counts as a source and is named as a weak one (state write time only)", dd4.forecast_age_h is not None and abs(dd4.forecast_age_h - 1.0) < 1e-6 and len(dd4.sources_kwh) == 1 and prov4.weak_sources == ("forecast_a",), f"{dd4} {prov4.weak_sources}")
        store.close()


print("[1] to [3] the real module")
for key in ("1", "2", "3"):
    section({"1": "[1] the scorer", "2": "[2] _as_issued", "3": "[3] the decision day"}[key])
    cases(REAL, check, which={key})

section("[4] mutation: a copy of solar_coord.py that ignores the part-day flag")
OLD = 'if not got or any(g.get("partial_day") for g in got):'
assert SRC.count(OLD) == 1
NEW = "if not got:"


def variant(old: str, new: str):
    name = "custom_components.ecco_intelligence.runtime._pr96cov_solar_coord_variant"
    mod = types.ModuleType(name)
    mod.__file__ = name
    mod.__package__ = "custom_components.ecco_intelligence.runtime"
    sys.modules[name] = mod
    exec(compile(SRC.replace(old, new), name, "exec"), mod.__dict__)
    return mod


ctl: list[str] = []
cases(variant("from . import plan_link", "from . import plan_link"), lambda n, ok, dtl="": ok or ctl.append(n))
check("control: an unchanged copy of the module passes every case", ctl == [], str(ctl[:3]))
got: list[str] = []
cases(variant(OLD, NEW), lambda n, ok, dtl="": ok or got.append(n))
check("mutant caught: _as_issued ignores the part-day flag", bool(got), "every case passed")
hit = {n[:1] for n in got}
check("the mutant is caught in the scorer, in _as_issued and on the decision day", hit == {"1", "2", "3"}, str(sorted(hit)))

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
