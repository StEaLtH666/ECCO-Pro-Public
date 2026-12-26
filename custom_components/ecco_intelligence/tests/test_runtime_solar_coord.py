#!/usr/bin/env python3
"""runtime/solar_coord.py: the coordination wiring, every switch OFF by default. SYNTHETIC values only (the fictional year 2030); a real store in a
temporary directory, no Home Assistant.

  [1] OFF: all three switches are False, build() gives None, nothing is set in the engine, no notebook file is made
  [2] the optional hourly forecast block of the site file: absent means disabled; a bad block is refused by field path only
  [3] reading a forecast from a state view: both formats; an unavailable state or a bad value is never read
  [4] the would-have-dumped inputs from a real cycle: what the cycle knows, and what it honestly does not (INPUTS_ONLY, MISSING)
  [5] the notebook step with a real store: the sample every cycle, the forecasts at the evening and dawn slots only, the record once a day, the grade
      once a day (MODEL records only; no measured actual day means UNGRADED), the retention, and every failure isolated
  [6] the strict test on the stored days (read only): the days as scored, a forecast as issued only, a day with a hole not scored, the cache, the
      decision day, the provider's switch in the engine and its removal
"""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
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
from custom_components.ecco_intelligence.runtime import plan_link, solar_feed  # noqa: E402
from custom_components.ecco_intelligence.runtime import solar_coord as SC  # noqa: E402
from custom_components.ecco_intelligence.runtime import store as S  # noqa: E402
from intelligence import night_plan as NP  # noqa: E402
from intelligence import shadow_cycle as sc  # noqa: E402
from intelligence import solar_record as sr  # noqa: E402
from intelligence import solar_trust as ST  # noqa: E402
from intelligence import would_dump as wd  # noqa: E402
from intelligence.config import SiteConfig  # noqa: E402
from intelligence.timeutil import local_wall, zone  # noqa: E402

UTC = timezone.utc
TZ = "Europe/London"


def make_store(tmp: Path) -> S.RuntimeStateStore:
    (tmp / "ecco" / "intelligence").mkdir(parents=True)
    st = S.RuntimeStateStore(str(tmp))
    ok, why = st.try_open()
    assert ok, why
    return st


def tree(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): p.stat().st_size for p in sorted(root.rglob("*")) if p.is_file()}


class Switches:
    """Set the three module switches for a block and restore them (the defaults are all False)."""

    def __init__(self, record=False, plan=False, strict=False):
        self.want = (record, plan, strict)

    def __enter__(self):
        self.saved = (solar_feed.SOLAR_RECORD_ENABLED, plan_link.PLAN_ENABLED_DEFAULT, SC.STRICT_TRUST_ENABLED_DEFAULT, sc.STRICT_TRUST_PROVIDER)
        solar_feed.SOLAR_RECORD_ENABLED, plan_link.PLAN_ENABLED_DEFAULT, SC.STRICT_TRUST_ENABLED_DEFAULT = self.want
        return self

    def __exit__(self, *a):
        solar_feed.SOLAR_RECORD_ENABLED, plan_link.PLAN_ENABLED_DEFAULT, SC.STRICT_TRUST_ENABLED_DEFAULT, sc.STRICT_TRUST_PROVIDER = self.saved


PROFILE = {"solar_forecast_hourly": {"sources": {"forecast_b": {"entity": "sensor.test_forecast_b", "attribute": "wh_period", "format": "wh_period"},
                                                   "forecast_a": {"entity": "sensor.test_forecast_a", "attribute": "detailedForecast", "format": "solcast_periods"}}}}

# ---------------------------------------------------------------------------------------------------------------------
section("[1] OFF: nothing is switched on, nothing is set, nothing is made")
check("the three switches are False", solar_feed.SOLAR_RECORD_ENABLED is False and plan_link.PLAN_ENABLED_DEFAULT is False
      and SC.STRICT_TRUST_ENABLED_DEFAULT is False and SC.flags() == {"record": False, "plan": False, "strict_trust": False})
check("the engine has no strict provider and the strict night advice is off", sc.STRICT_TRUST_PROVIDER is None and sc.STRICT_NIGHT_ADVICE_DEFAULT is False)
with tempfile.TemporaryDirectory() as d:
    store0 = make_store(Path(d))
    before = tree(Path(d))
    check("build() gives None while every switch is off, even with a forecast block in the site file", SC.build(SimpleNamespace(profile=PROFILE), store0, TZ) is None
          and tree(Path(d)) == before and sc.STRICT_TRUST_PROVIDER is None)
    for flags_on, name in (((True, False, False), "the notebook switch"), ((False, True, False), "the plan switch"), ((False, False, True), "the strict test switch")):
        with Switches(*flags_on):
            c = SC.build(SimpleNamespace(profile=PROFILE), store0, TZ)
            check(f"{name} alone builds a coordination with only its own part", c is not None and (c.record, c.plan, c.strict) == flags_on
                  and (c.capture is not None) == flags_on[1] and (c.provider is not None) == flags_on[2]
                  and (sc.STRICT_TRUST_PROVIDER is not None) == flags_on[2] and (not flags_on[2] or sc.STRICT_TRUST_PROVIDER is c.provider), str((c and (c.record, c.plan, c.strict))))
            if c is not None:
                c.close()
            check(f"{name}: after close() the engine is back to no provider", sc.STRICT_TRUST_PROVIDER is None)
    check("the switches are back to False and building a coordination wrote nothing", SC.flags() == {"record": False, "plan": False, "strict_trust": False}
          and tree(Path(d)) == before)

# ---------------------------------------------------------------------------------------------------------------------
section("[2] the optional hourly forecast block (absent means disabled)")
check("no block, no profile, a profile that is not an object: disabled, no problem", all(SC.parse_forecast_sources(p) == SC.ForecastMap() and not SC.parse_forecast_sources(p).enabled
                                                                                       for p in ({}, {"shadow_runtime": {}}, None, "x", [], 5)))
fm = SC.parse_forecast_sources(PROFILE)
check("a good block: two sources sorted by name, the first name is the planning source, the entities are listed",
      fm.enabled and [s.name for s in fm.sources] == ["forecast_a", "forecast_b"] and fm.planning == "forecast_a" and fm.problem is None
      and fm.entity_ids() == ("sensor.test_forecast_a", "sensor.test_forecast_b") and fm.sources[0].attribute == "detailedForecast" and fm.sources[0].fmt == "solcast_periods")
fm2 = SC.parse_forecast_sources({"solar_forecast_hourly": {**PROFILE["solar_forecast_hourly"], "planning_source": "forecast_b", "_comment": "doc keys are ignored"}})
check("an explicit planning source and a documentation key", fm2.planning == "forecast_b" and fm2.enabled and fm2.problem is None)


def bad(block):
    return SC.parse_forecast_sources({"solar_forecast_hourly": block})


good_spec = {"entity": "sensor.test_forecast_a", "attribute": "detailedForecast", "format": "solcast_periods"}
cases = {
    "not an object": "x", "an unknown key": {"sources": {"forecast_a": good_spec}, "other": 1}, "no sources key": {},
    "sources not an object": {"sources": []}, "no source named": {"sources": {}}, "a bad source name": {"sources": {"Forecast A!": good_spec}},
    "a source that is not an object": {"sources": {"forecast_a": "x"}}, "an unknown spec key": {"sources": {"forecast_a": {**good_spec, "extra": 1}}},
    "a placeholder entity": {"sources": {"forecast_a": {**good_spec, "entity": "sensor.<your entity>"}}},
    "no entity": {"sources": {"forecast_a": {k: v for k, v in good_spec.items() if k != "entity"}}},
    "a bad attribute": {"sources": {"forecast_a": {**good_spec, "attribute": "bad name"}}},
    "a bad format": {"sources": {"forecast_a": {**good_spec, "format": "csv"}}},
    "the same entity and attribute twice": {"sources": {"forecast_a": good_spec, "forecast_b": good_spec}},
    "five sources": {"sources": {f"forecast_{c}": {**good_spec, "entity": f"sensor.test_{c}"} for c in "abcde"}},
    "a planning source that is not one": {"sources": {"forecast_a": good_spec}, "planning_source": "other"},
}
for name, block in cases.items():
    r = bad(block)
    check(f"refused, disabled and named by path only: {name}", not r.enabled and isinstance(r.problem, str) and r.problem.startswith("solar_forecast_hourly")
          and "sensor.test" not in r.problem and "<your" not in r.problem and "Forecast A" not in r.problem and "csv" not in r.problem, str(r.problem))
check("two entities may share a name only through the same attribute: a different attribute of one entity is allowed",
      bad({"sources": {"forecast_a": good_spec, "forecast_b": {**good_spec, "attribute": "detailedHourly"}}}).enabled)

# ---------------------------------------------------------------------------------------------------------------------
section("[3] reading a forecast from a state view")
A, B = fm.sources
periods = [{"period_start": f"2030-06-12T{h:02d}:{m:02d}:00+01:00", "pv_estimate": 2.0, "pv_estimate10": 1.0, "pv_estimate90": 3.0} for h in (9, 10, 11) for m in (0, 30)]
rows, probs = SC.read_forecast(A, {"state": "12.3", "attributes": {"detailedForecast": periods}}, TZ)
check("Solcast-style periods give 3 hourly rows of 2 kWh", not probs and len(rows) == 3 and all(r["kwh"] == 2.0 and r["kwh_low"] == 1.0 for r in rows), str((rows, probs)))
rows, probs = SC.read_forecast(B, {"state": "9.9", "attributes": {"wh_period": {"2030-06-12T09:00:00+01:00": 1500, "2030-06-12T10:00:00+01:00": 2500}}}, TZ)
check("Forecast.Solar-style Wh periods give kWh by hour", not probs and [r["kwh"] for r in rows] == [1.5, 2.5])
for label, view, code in (("an unavailable state", {"state": "unavailable", "attributes": {"detailedForecast": periods}}, "STATE_UNAVAILABLE"),
                          ("an unknown state", {"state": "unknown", "attributes": {"detailedForecast": periods}}, "STATE_UNAVAILABLE"),
                          ("no state at all", None, "STATE_MISSING"), ("a missing attribute", {"state": "1", "attributes": {}}, "ATTRIBUTE_MISSING"),
                          ("attributes that are not a mapping", {"state": "1", "attributes": 5}, "ATTRIBUTE_MISSING"),
                          ("a negative value (the whole payload is refused)", {"state": "1", "attributes": {"detailedForecast": [{**periods[0], "pv_estimate": -1.0}] + periods[1:]}}, "VALUE_INVALID"),
                          ("junk in the attribute", {"state": "1", "attributes": {"detailedForecast": "oops"}}, "PERIODS_MISSING")):
    r, p = SC.read_forecast(A, view, TZ)
    check(f"{label}: nothing is read ({code})", r == [] and p == [code], str((r, p)))

# ---------------------------------------------------------------------------------------------------------------------
section("[4] the would-have-dumped inputs from a real cycle")
CFG = SiteConfig(pv_array_kwp=fx.cf.FACTS.pv_array_kwp)
env, plan = sc.run_cycle_with_plan(fx.sunny_inputs())
pvf = next(f for f in env.forecasts if f.key == "pv_tomorrow")
loadf = next(f for f in env.forecasts if f.key == "predicted_day_load")
DAY = date(2030, 7, 16)
ASOF = datetime(2030, 7, 15, 20, 30, tzinfo=UTC)
wi = SC.would_dump_inputs(DAY, ASOF, env, plan, {"soc_pct": 55.0, "pv_w": 0.0}, CFG, None)
check("the sun and the house use come from the published forecasts, the level from the sample, the reserve and capacity from the configuration",
      pvf.status == "OK" and wi.solar_p10_kwh == pvf.p10 and wi.solar_p50_kwh == pvf.value and wi.house_p90_kwh == loadf.p90 and wi.soc_pct == 55.0
      and wi.capacity_kwh == CFG.battery_capacity_kwh and wi.effective_reserve_pct == CFG.effective_reserve(None, None).effective_pct, str(wi))
check("the trust label is NOT_HIGH while no strict test is connected, and it is never HIGH on a plan that says otherwise", wi.trust_label == "NOT_HIGH"
      and wi.night_plan_state == plan["status"])
rec = wd.build_record(wi)
check("without the owner's live settings the record is INPUTS_ONLY and names exactly what is missing (the export capacity and the two prices)",
      rec["mode"] == wd.MODE_INPUTS_ONLY and rec["missing_inputs"] == ["permitted_export_kw", "export_price_p", "wear_p_per_kwh"] and rec["verdict"]["run"] is False
      and rec["applies_nothing"] is True and wd.valid_record(rec), str(rec["missing_inputs"]))
extra = {"permitted_export_kw": 2.5, "export_price_p": 15.0, "wear_p_per_kwh": 1.5, "not_an_input": 99, "sun_pool_kwh": 3.0}
wi2 = SC.would_dump_inputs(DAY, ASOF, env, plan, {"soc_pct": 55.0}, CFG, extra)
check("the optional settings hook fills the live inputs (and only the known ones), so the record is complete", wi2.permitted_export_kw == 2.5 and wi2.export_price_p == 15.0
      and wi2.wear_p_per_kwh == 1.5 and wi2.sun_pool_kwh == 3.0 and wd.build_record(wi2)["inputs_complete"] is True)
high_plan = {**plan, "solar": {**plan["solar"], "confidence": "HIGH"}}
check("only a plan that says HIGH gives a HIGH label", SC.would_dump_inputs(DAY, ASOF, env, high_plan, {}, CFG, None).trust_label == "HIGH"
      and SC.would_dump_inputs(DAY, ASOF, env, None, {}, CFG, None).trust_label == "NOT_HIGH")
none_in = SC.would_dump_inputs(DAY, ASOF, env, None, {}, None, None)
check("nothing readable gives None for each input, never a default", none_in.soc_pct is None and none_in.effective_reserve_pct is None and none_in.capacity_kwh is None)

# ---------------------------------------------------------------------------------------------------------------------
section("[5] the notebook step with a real store")


def local_utc(day: date, hour: int, minute: int = 0) -> datetime:
    return local_wall(day, hour * 60 + minute, zone(TZ))


def step(co, kind, at, *, sample=None, views=None, env=None, plan_=None, cfg=None, extra=None, held=None, slot=None):
    return co.run_step(SC.StepInput(kind, slot or at, at, sample or {}, views or {}, env, plan_, cfg, extra or {}, held))


EVE_DAY = date(2030, 6, 11)
EVE = local_utc(EVE_DAY, 21, 30)                                  # the evening slot: 20:30 UTC in June
DAWN = local_utc(date(2030, 6, 12), 6, 0)
NOON = local_utc(EVE_DAY, 12, 0)
VIEWS = {"sensor.test_forecast_a": {"state": "12.3", "attributes": {"detailedForecast": [
    {"period_start": f"2030-06-12T{h:02d}:{m:02d}:00+01:00", "pv_estimate": 2.0, "pv_estimate10": 1.0, "pv_estimate90": 3.0} for h in range(5, 21) for m in (0, 30)]}},
         "sensor.test_forecast_b": {"state": "9.9", "attributes": {"wh_period": {f"2030-06-12T{h:02d}:00:00+01:00": 1800 for h in range(5, 21)}}}}
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    store = make_store(tmp)
    co = SC.Coordination(store=store, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=fm)
    check("the due slots are the evening and the dawn slot of the local day, both only for a SLOT cycle with forecast sources",
          co.issue_due(EVE) and co.issue_due(DAWN) and not co.issue_due(NOON) and not co.issue_due(EVE + timedelta(minutes=5))
          and not SC.Coordination(store=store, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=SC.ForecastMap()).issue_due(EVE)
          and not SC.Coordination(store=store, tz_name=TZ, record=False, plan=False, strict=False, forecast_map=fm).issue_due(EVE))
    r = step(co, "REFRESH", NOON + timedelta(seconds=130), sample={"pv_w": 3000.0, "house_w": 500.0, "soc_pct": 60.0, "grid_w": 0.0}, views=VIEWS)
    rows5 = store.solar_5min_rows(NOON, NOON + timedelta(hours=1))
    check("a refresh cycle records the sample into its 5-minute bucket and nothing else (no forecast, no record)", r["sample"] == "ok" and r["forecasts"] == {} and r["would_dump"] == "n/a"
          and len(rows5) == 1 and rows5[0]["pv_w"] == 3000.0 and rows5[0]["held_known"] == 0, str((r, rows5)))
    step(co, "REFRESH", NOON + timedelta(seconds=190), sample={"pv_w": 3600.0}, held=False)
    rows5 = store.solar_5min_rows(NOON, NOON + timedelta(hours=1))
    check("a second reading in the bucket is a running mean, and a held-back reading from the hook marks the bucket as known", rows5[0]["pv_w"] == 3300.0 and rows5[0]["held_known"] == 1
          and rows5[0]["held_back"] == 0)
    r = step(co, "SLOT", NOON, sample={}, views=VIEWS)
    check("a slot that is not an issue slot stores no forecast, and an empty sample stores nothing", r["forecasts"] == {} and r["sample"] == "none"
          and store.forecast_issued_as_of("forecast_a", date(2030, 6, 12), EVE + timedelta(hours=1)) is None)
    r = step(co, "SLOT", EVE, sample={"soc_pct": 61.0}, views=VIEWS, env=env, plan_=plan, cfg=CFG)
    fa = store.forecast_issued_as_of("forecast_a", date(2030, 6, 12), EVE + timedelta(hours=1))
    fb = store.forecast_issued_as_of("forecast_b", date(2030, 6, 12), EVE + timedelta(hours=1))
    check("the evening slot stores both forecasts as issued, by source, with the slot time as the issue time", r["forecasts"] == {"forecast_a": "ok", "forecast_b": "ok"}
          and fa is not None and len(fa) == 16 and fb is not None and len(fb) == 16 and fa[0]["issued_utc"] == EVE.strftime("%Y-%m-%dT%H:%M:%SZ")
          and fa[0]["kwh_low"] is not None and fb[0]["kwh_low"] is None and fa[0]["partial_day"] is False, str(r["forecasts"]))
    wrows = store.would_dump_rows(date(2030, 6, 12), date(2030, 6, 13))
    check("the evening slot also writes the would-have-dumped record, once, for tomorrow's morning, as INPUTS_ONLY (the model is not run)", r["would_dump"] == "written" and len(wrows) == 1
          and wrows[0]["day"] == "2030-06-12" and wrows[0]["mode"] == wd.MODE_INPUTS_ONLY and wrows[0]["would_run"] is False and wrows[0]["grade"] is None
          and wrows[0]["record"]["inputs"]["soc_pct"] == 61.0 and wrows[0]["record"]["inputs"]["permitted_export_kw"] is None, str(wrows[:1]))
    r2 = step(co, "SLOT", EVE, views=VIEWS, env=env, plan_=plan, cfg=CFG)
    check("the same slot again changes nothing: the record is once a day and the issue is idempotent", r2["would_dump"] == "already_recorded"
          and len(store.would_dump_rows(date(2030, 6, 12), date(2030, 6, 13))) == 1)
    bad_views = {**VIEWS, "sensor.test_forecast_a": {"state": "unavailable", "attributes": VIEWS["sensor.test_forecast_a"]["attributes"]}}
    r3 = step(co, "SLOT", DAWN, views=bad_views)
    check("at the dawn slot an unavailable source is refused by code and the other source is still stored", r3["forecasts"]["forecast_a"] == "STATE_UNAVAILABLE"
          and r3["forecasts"]["forecast_b"] == "ok" and co.counters["forecast_refusals"] >= 1)
    check("a REFRESH cycle at an issue time stores no forecast", step(co, "REFRESH", local_utc(date(2030, 6, 13), 6, 0), views=VIEWS)["forecasts"] == {})

    # the daily grade: MODEL records only; no measured actual day means UNGRADED, never a guess
    d1, d2, d3 = date(2030, 6, 14), date(2030, 6, 15), date(2030, 6, 16)
    db = sqlite3.connect(str(store.root / S.SOLAR_RECORD_FILE))
    for day, go in ((d1, True), (d2, False), (d3, True)):
        sr.record_would_dump(db, fx.would_dump_record(day, go=go, house_p90=16.8), local_utc(day - timedelta(days=1), 21, 30))
    db.close()
    before_grade = {r["day"]: r["grade"] for r in store.would_dump_rows(date(2030, 6, 12), date(2030, 6, 20))}
    check("before the daily step: no record has a grade", all(g is None for g in before_grade.values()) and len(before_grade) == 4)
    r4 = step(co, "SLOT", local_utc(date(2030, 6, 17), 6, 0), cfg=CFG)
    after = {r["day"]: (r["grade"], r["mode"]) for r in store.would_dump_rows(date(2030, 6, 12), date(2030, 6, 20))}
    check("the daily slot grades every MODEL record of the last days and leaves the INPUTS_ONLY record alone; with no measured day the grade is UNGRADED",
          r4["graded"] == 3 and after["2030-06-14"] == (wd.G_UNGRADED, wd.MODE_MODEL) and after["2030-06-15"] == (wd.G_UNGRADED, wd.MODE_MODEL)
          and after["2030-06-16"] == (wd.G_UNGRADED, wd.MODE_MODEL) and after["2030-06-12"] == (None, wd.MODE_INPUTS_ONLY) and r4["retention"] == "ok", str(after))
    check("the daily step is idempotent (a graded record is never graded again)", step(co, "SLOT", local_utc(date(2030, 6, 17), 6, 0), cfg=CFG)["graded"] == 0)

    # a measured actual day (the optional hook) gives the real grade; a wrong go is recorded as wrong
    store2dir = Path(d) / "second"
    store2dir.mkdir()
    store2 = make_store(store2dir)
    co2 = SC.Coordination(store=store2, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=fm,
                          hooks=SC.Hooks(actual_day=lambda row: fx.actual_day_for(date.fromisoformat(row["day"]), wrong=row["day"] == "2030-06-16")))
    db = sqlite3.connect(str(store2.root / S.SOLAR_RECORD_FILE))
    for day, go in ((d1, True), (d2, False), (d3, True)):
        sr.record_would_dump(db, fx.would_dump_record(day, go=go, house_p90=16.8), local_utc(day - timedelta(days=1), 21, 30))
    db.close()
    step(co2, "SLOT", local_utc(date(2030, 6, 17), 6, 0), cfg=CFG)
    g2 = {r["day"]: r["grade"] for r in store2.would_dump_rows(date(2030, 6, 12), date(2030, 6, 20))}
    check("with a measured actual day: a clean go is CORRECT_GO, a wrong go WRONG_GO, a no with no waste CORRECT_NO", g2["2030-06-14"] == wd.G_CORRECT_GO and g2["2030-06-16"] == wd.G_WRONG_GO
          and g2["2030-06-15"] in (wd.G_CORRECT_NO, wd.G_MISSED_BENEFIT, wd.G_NO_SIGNAL), str(g2))

    # every failure is isolated: hooks that raise, a closed store
    co3 = SC.Coordination(store=store, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=fm,
                          hooks=SC.Hooks(held_back=lambda s: 1 / 0, settings=lambda s: 1 / 0, verdict=lambda i: 1 / 0, actual_day=lambda r: 1 / 0))
    inp3 = co3.prepare("SLOT", local_utc(date(2030, 6, 18), 21, 30), local_utc(date(2030, 6, 18), 21, 30), {}, VIEWS, env, CFG, None)
    check("a reader hook that raises gives no signal, never an exception", inp3.held_back is None and inp3.extra == {})
    r5 = co3.run_step(inp3)
    check("a verdict hook that raises gives no record (NOT_BUILT), and the rest of the step still ran", r5["would_dump"] == "NOT_BUILT"
          and r5["forecasts"] == {"forecast_a": "ok", "forecast_b": "ok"}, str(r5))
    store.close()
    r6 = step(co, "SLOT", local_utc(date(2030, 6, 19), 21, 30), sample={"pv_w": 1.0}, views=VIEWS, env=env, plan_=plan, cfg=CFG)
    check("a closed store refuses every write by code and the step still returns", r6["sample"] == "closed" and all(v == "closed" for v in r6["forecasts"].values())
          and r6["would_dump"] == "closed")
    check("the step's diagnostics are counts and codes only (no entity, no value, no path)", "sensor." not in json.dumps(co.diagnostics()) and str(tmp) not in json.dumps(co.diagnostics())
          and co.diagnostics()["forecast_sources"] == 2)

# ---------------------------------------------------------------------------------------------------------------------
section("[6] the strict test on the stored days")
TODAY = date(2030, 8, 20)
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    store = make_store(tmp)
    db = sqlite3.connect(str(store.root / S.SOLAR_RECORD_FILE))
    db.execute("PRAGMA synchronous=OFF")
    days = [TODAY - timedelta(days=k) for k in range(5, 0, -1)]            # 15 to 19 August
    for dd in days:
        fx.seed_five_min(db, dd)
        fx.seed_forecasts(db, dd, error=0.02)
    fx.seed_would_dump(db, days[-2], go=True)
    fx.seed_would_dump(db, days[-1], go=False)
    # a day with a hole in the middle of the day, and a day with a forecast issued AFTER it started (only the later issue exists)
    hole = TODAY - timedelta(days=6)
    fx.seed_five_min(db, hole, gap_hours=(11, 13))
    fx.seed_forecasts(db, hole)
    late = TODAY - timedelta(days=7)
    fx.seed_five_min(db, late)
    sr.record_forecast(db, local_wall(late, 10 * 60, zone(TZ)), fx.SOURCE_A, fx.forecast_rows(late, fx.SOURCE_A))
    db.commit()
    db.close()
    before = tree(tmp)
    sd = SC.scored_days(store, fm, TZ, TODAY, lookback_days=8)
    by = {x.day: x for x in sd}
    check("every finished day of the look-back is listed, oldest first, one row each", [x.day for x in sd] == sorted(by) and len(sd) == 8 and TODAY not in by)
    x = by[days[2]]
    check("a whole day: the forecast as issued before the day (p50 and p10), the day's measured sun, the leaf season, a clean held-back share",
          abs(x.forecast_p50_kwh - fx.actual_day_kwh(days[2]) * 1.02) < 0.01 and abs(x.forecast_p10_kwh - 0.8 * x.forecast_p50_kwh) < 0.01
          and abs(x.actual_kwh - fx.actual_day_kwh(days[2])) < 0.01 and x.leaf_season == ST.LEAF_ON and x.curtailed_share == 0.0, str(x))
    check("persistence is yesterday's measured sun, and none after a day that was not measured (the day before 15 August has a hole)",
          abs(x.persistence_kwh - fx.actual_day_kwh(days[1])) < 0.01 and by[days[0]].persistence_kwh is None)
    check("the house use is measured only when almost every bucket is recorded", x.load_actual_kwh is not None and 10.0 < x.load_actual_kwh < 20.0)
    check("a day with a two-hour hole at noon is not scored: no solar total (never a low one), though the forecast exists",
          by[hole].actual_kwh is None and by[hole].forecast_p50_kwh is not None, str(by[hole]))
    check("a day whose only forecast was issued after the day began has no forecast as issued (never a later one)", by[late].forecast_p50_kwh is None and by[late].actual_kwh is not None)
    check("a day with no record at all is listed with nothing known, never zero", by[TODAY - timedelta(days=8)].actual_kwh is None and by[TODAY - timedelta(days=8)].forecast_p50_kwh is None
          and by[TODAY - timedelta(days=8)].go is None)
    check("the would-have-dumped record and its grade: go and not wrong, a no, and the house-use planning value of the record",
          by[days[3]].go is True and by[days[3]].go_wrong is False and by[days[4]].go is False and by[days[4]].go_wrong is None and abs(by[days[3]].load_p90_kwh - 16.8) < 1e-6
          and by[days[2]].go is None)
    check("reading the stored days creates and changes nothing", tree(tmp) == before)
    check("no held-back signal at all gives no share, never a clean day", SC.day_measurement([], TODAY, zone(TZ))["curtailed_share"] is None)
    prov = SC.StoredTrust(store, fm, TZ, SC.Hooks(), lookback_days=8)
    inputs = SimpleNamespace(now=datetime(2030, 8, 20, 20, 0, tzinfo=UTC))
    check("the decision day is the day that starts within four hours: tomorrow in the evening, today at two in the morning", prov.decision_day(inputs.now) == date(2030, 8, 21)
          and prov.decision_day(datetime(2030, 8, 21, 1, 0, tzinfo=UTC)) == date(2030, 8, 21) and prov.decision_day(datetime(2030, 8, 20, 15, 0, tzinfo=UTC)) == date(2030, 8, 20))
    v = prov(inputs)
    check("with this little evidence the verdict is NOT_HIGH, names what is not proven, and is a real TrustVerdict", isinstance(v, ST.TrustVerdict) and v.label == ST.NOT_HIGH
          and ST.CRITERIA[0] in v.not_proven and ST.CRITERIA[4] in v.not_proven and ST.CRITERIA[5] in v.not_proven)
    prov(inputs)
    prov(SimpleNamespace(now=datetime(2030, 8, 20, 21, 0, tzinfo=UTC)))
    check("the scored days are worked out once per decision day and kept (three calls, one scan)", prov.calls == 3 and prov.scored_runs == 1)
    prov(SimpleNamespace(now=datetime(2030, 8, 21, 20, 0, tzinfo=UTC)))
    check("the next decision day scans again", prov.scored_runs == 2)
    store.close()
    check("a closed store still reads (the strict test is read only), and still says NOT_HIGH", SC.StoredTrust(store, fm, TZ, lookback_days=8)(inputs).label == ST.NOT_HIGH)

with tempfile.TemporaryDirectory() as d:
    empty = make_store(Path(d))
    v = SC.StoredTrust(empty, fm, TZ)(SimpleNamespace(now=datetime(2030, 8, 20, 20, 0, tzinfo=UTC)))
    check("an empty notebook is NOT_HIGH, not an error, and the read made no file", v.label == ST.NOT_HIGH and not (empty.root / S.SOLAR_RECORD_FILE).exists())
    hooks = SC.Hooks(decision_extras=lambda inputs, day: {"rain_or_heavy_cloud": False, "shade_no_change": True, "path_coverage": 0.95})
    v2 = SC.StoredTrust(empty, fm, TZ, hooks)(SimpleNamespace(now=datetime(2030, 8, 20, 20, 0, tzinfo=UTC)))
    check("the weather and shade hook only fills H6 and the weather part of H5; the forecast age and sources still come from the notebook",
          v2.criteria[ST.CRITERIA[5]]["status"] == ST.PASS and "forecast age not supplied" in v2.criteria[ST.CRITERIA[4]]["detail"])
    boom = SC.StoredTrust(empty, fm, TZ, SC.Hooks(decision_extras=lambda i, dday: 1 / 0))(SimpleNamespace(now=datetime(2030, 8, 20, 20, 0, tzinfo=UTC)))
    check("a decision hook that raises proves nothing and is not an error", boom.label == ST.NOT_HIGH and boom.criteria[ST.CRITERIA[5]]["status"] == ST.INSUFFICIENT)

section("the engine's provider switch")
sentinel = object()
SC.install_trust_provider(sentinel)
check("install sets the engine switch", sc.STRICT_TRUST_PROVIDER is sentinel)
SC.install_trust_provider(None, expected=object())
check("clearing with the wrong expected provider leaves the engine alone", sc.STRICT_TRUST_PROVIDER is sentinel)
SC.install_trust_provider(None, expected=sentinel)
check("clearing with the right provider removes it", sc.STRICT_TRUST_PROVIDER is None)
check("the module switches are back to False", SC.flags() == {"record": False, "plan": False, "strict_trust": False} and sc.STRICT_NIGHT_ADVICE_DEFAULT is False)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
