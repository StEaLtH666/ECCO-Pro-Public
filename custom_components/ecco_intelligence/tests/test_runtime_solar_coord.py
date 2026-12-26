#!/usr/bin/env python3
"""runtime/solar_coord.py: the coordination wiring, every switch OFF by default. SYNTHETIC values only (the fictional year 2030); a real store in a
temporary directory, no Home Assistant.

  [1] OFF: all three switches are False, build() gives None, nothing is set in the engine, no notebook file is made
  [2] the optional hourly forecast block of the site file: absent means disabled; a bad block is refused by field path only
  [3] reading a forecast from a state view: both formats; an unavailable state or a bad value is never read; the source's own refresh time is the
      issue time, and a source with no time, a future time or an old one is refused (round 3, review SC-3)
  [4] the would-have-dumped inputs from a real cycle: what the cycle knows, and what it honestly does not (INPUTS_ONLY, MISSING)
  [5] the notebook step with a real store: the sample every cycle, the forecasts at the evening and dawn slots only, the record once a day, the grade
      once a day (MODEL records only; no measured actual day means UNGRADED), the retention, and every failure isolated
  [6] the strict test on the stored days (read only): the days as scored, a forecast as issued only, a day with a hole not scored, the cache, the
      day the cycle names (never one guessed from the clock), the provider's switch in the engine and its removal
  [7] round 3 review: what counts as a measured day (SC-5, SC-6), only finished days and a cache that sees a new grade (SC-7), the forecast age is
      the oldest source (SC-2), a grade is retried while the actual day is missing (SC-8)
  [8] round 4, R3B-SC-2: a state's write time is weak proof of a fresh forecast; the weakness is shown in the trust verdict's notes and in the diagnostics
      (never hidden, never changing the label), and a source with the provider's own fetch time is not named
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
    "two attributes of one entity (one provider always agrees with itself, review SC-9)": {"sources": {"forecast_a": good_spec, "forecast_b": {**good_spec, "attribute": "detailedHourly"}}},
    "a bad fetched attribute": {"sources": {"forecast_a": {**good_spec, "fetched_attribute": "bad name"}}},
    "a fetched attribute that is not text": {"sources": {"forecast_a": {**good_spec, "fetched_attribute": 5}}},
    "five sources": {"sources": {f"forecast_{c}": {**good_spec, "entity": f"sensor.test_{c}"} for c in "abcde"}},
    "a planning source that is not one": {"sources": {"forecast_a": good_spec}, "planning_source": "other"},
}
for name, block in cases.items():
    r = bad(block)
    check(f"refused, disabled and named by path only: {name}", not r.enabled and isinstance(r.problem, str) and r.problem.startswith("solar_forecast_hourly")
          and "sensor.test" not in r.problem and "<your" not in r.problem and "Forecast A" not in r.problem and "csv" not in r.problem, str(r.problem))
check("two sources on two different entities are allowed, and an optional fetched attribute is read",
      bad({"sources": {"forecast_a": {**good_spec, "fetched_attribute": "last_fetch"}, "forecast_b": {**good_spec, "entity": "sensor.test_forecast_b"}}}).enabled
      and bad({"sources": {"forecast_a": {**good_spec, "fetched_attribute": "last_fetch"}}}).sources[0].fetched_attribute == "last_fetch"
      and fm.sources[0].fetched_attribute is None)
check("one source on its own is allowed (the agreement test then has too few sources and says so)", bad({"sources": {"forecast_a": good_spec}}).enabled)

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

NOW3 = datetime(2030, 6, 11, 20, 30, tzinfo=UTC)
ATTRS3 = {"detailedForecast": periods}


def view3(lr=None, lu=None, attrs=None, state="12.3"):
    return {"state": state, "attributes": attrs if attrs is not None else ATTRS3, "last_reported": lr, "last_updated": lu}


h1 = NOW3 - timedelta(hours=1)
t_ok, why = SC.state_time(A, view3(lr=h1), NOW3)
check("the source's own last_reported is the issue time (an hour ago), with no microseconds", t_ok == h1 and why is None, str((t_ok, why)))
t_lu, _w = SC.state_time(A, view3(lr=None, lu=NOW3 - timedelta(hours=2)), NOW3)
check("with no last_reported the last_updated is used", t_lu == NOW3 - timedelta(hours=2))
t_both, _w = SC.state_time(A, view3(lr=NOW3 - timedelta(minutes=5), lu=NOW3 - timedelta(hours=10)), NOW3)
check("last_reported is the proof of a refresh, a state that was only unchanged since ten hours is still fresh", t_both == NOW3 - timedelta(minutes=5))
for label, v in (("a state last reported 10 days ago (the review's probe: it was stored as new every slot)", view3(lr=NOW3 - timedelta(days=10), lu=NOW3 - timedelta(days=10))),
                 ("no refresh time at all", view3()), ("a naive time", view3(lr=datetime(2030, 6, 11, 19, 0))), ("a time that is not a time", view3(lr="yesterday")),
                 ("a time an hour in the future", view3(lr=NOW3 + timedelta(hours=1))), ("19 hours old, past the strict test's own age limit", view3(lr=NOW3 - timedelta(hours=19))),
                 ("no view", None), ("a view that is not a mapping", "x")):
    check(f"STATE_STALE: {label}", SC.state_time(A, v, NOW3) == (None, "STATE_STALE"), str(SC.state_time(A, v, NOW3)))
check("exactly 18 hours old is still fresh, one second more is stale",
      SC.state_time(A, view3(lr=NOW3 - timedelta(hours=18)), NOW3)[1] is None and SC.state_time(A, view3(lr=NOW3 - timedelta(hours=18, seconds=1)), NOW3)[1] == "STATE_STALE")
check("a time one minute ahead is a clock difference and is clipped to now; five minutes ahead is refused",
      SC.state_time(A, view3(lr=NOW3 + timedelta(seconds=60)), NOW3)[0] == NOW3 and SC.state_time(A, view3(lr=NOW3 + timedelta(minutes=5)), NOW3)[1] == "STATE_STALE")
AF = SC.ForecastSource("forecast_a", "sensor.test_forecast_a", "detailedForecast", "solcast_periods", "last_fetch")
fetch = (NOW3 - timedelta(hours=3)).isoformat()
check("with a fetched attribute the provider's own time is the issue time, even when last_reported is newer (a restart resets last_reported)",
      SC.state_time(AF, view3(lr=NOW3, attrs={**ATTRS3, "last_fetch": fetch}), NOW3) == (NOW3 - timedelta(hours=3), None))
check("a fetched attribute that is missing, old, naive or not a time is STATE_STALE and last_reported is NOT used instead (fail closed)",
      all(SC.state_time(AF, view3(lr=NOW3, attrs=at), NOW3) == (None, "STATE_STALE") for at in (ATTRS3, {**ATTRS3, "last_fetch": (NOW3 - timedelta(days=3)).isoformat()},
                                                                                          {**ATTRS3, "last_fetch": "2030-06-11T10:00:00"}, {**ATTRS3, "last_fetch": "soon"})))
rows_i, probs_i, iss = SC.read_issue(A, view3(lr=h1), TZ, NOW3)
check("read_issue gives the rows and the refresh time of a fresh source", not probs_i and len(rows_i) == 3 and iss == h1, str((probs_i, iss)))
check("read_issue on a stale source gives no rows, the code STATE_STALE and no time", SC.read_issue(A, view3(lr=NOW3 - timedelta(days=10)), TZ, NOW3) == ([], ["STATE_STALE"], None))
check("read_issue says the unavailable state first, never a stale time for an unreadable payload", SC.read_issue(A, view3(lr=h1, state="unavailable"), TZ, NOW3) == ([], ["STATE_UNAVAILABLE"], None)
      and SC.read_issue(A, view3(lr=h1, attrs={}), TZ, NOW3) == ([], ["ATTRIBUTE_MISSING"], None))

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
def views_at(t, age=timedelta(hours=1)):
    """The two forecast entities as the coordinator copies them at time `t`: refreshed `age` ago (the refresh time is the issue time that is stored)."""
    return {"sensor.test_forecast_a": {"state": "12.3", "last_reported": t - age, "last_updated": t - age, "attributes": {"detailedForecast": [
        {"period_start": f"2030-06-12T{h:02d}:{m:02d}:00+01:00", "pv_estimate": 2.0, "pv_estimate10": 1.0, "pv_estimate90": 3.0} for h in range(5, 21) for m in (0, 30)]}},
            "sensor.test_forecast_b": {"state": "9.9", "last_reported": t - age, "last_updated": t - age,
                                       "attributes": {"wh_period": {f"2030-06-12T{h:02d}:00:00+01:00": 1800 for h in range(5, 21)}}}}


VIEWS = views_at(EVE)
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    store = make_store(tmp)
    co = SC.Coordination(store=store, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=fm)
    check("the due slots are the evening and the dawn slot of the local day, both only for a SLOT cycle with forecast sources",
          co.issue_due(EVE) and co.issue_due(DAWN) and not co.issue_due(NOON) and not co.issue_due(EVE + timedelta(minutes=5))
          and not SC.Coordination(store=store, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=SC.ForecastMap()).issue_due(EVE)
          and not SC.Coordination(store=store, tz_name=TZ, record=False, plan=False, strict=False, forecast_map=fm).issue_due(EVE))
    r = step(co, "REFRESH", NOON + timedelta(seconds=130), sample={"pv_w": 3000.0, "house_w": 500.0, "soc_pct": 60.0, "grid_w": 0.0}, views=views_at(NOON))
    rows5 = store.solar_5min_rows(NOON, NOON + timedelta(hours=1))
    check("a refresh cycle records the sample into its 5-minute bucket and nothing else (no forecast, no record)", r["sample"] == "ok" and r["forecasts"] == {} and r["would_dump"] == "n/a"
          and len(rows5) == 1 and rows5[0]["pv_w"] == 3000.0 and rows5[0]["held_known"] == 0, str((r, rows5)))
    step(co, "REFRESH", NOON + timedelta(seconds=190), sample={"pv_w": 3600.0}, held=False)
    rows5 = store.solar_5min_rows(NOON, NOON + timedelta(hours=1))
    check("a second reading in the bucket is a running mean, and a held-back reading from the hook marks the bucket as known", rows5[0]["pv_w"] == 3300.0 and rows5[0]["held_known"] == 1
          and rows5[0]["held_back"] == 0)
    r = step(co, "SLOT", NOON, sample={}, views=views_at(NOON))
    check("a slot that is not an issue slot stores no forecast, and an empty sample stores nothing", r["forecasts"] == {} and r["sample"] == "none"
          and store.forecast_issued_as_of("forecast_a", date(2030, 6, 12), EVE + timedelta(hours=1)) is None)
    r = step(co, "SLOT", EVE, sample={"soc_pct": 61.0}, views=views_at(EVE), env=env, plan_=plan, cfg=CFG)
    fa = store.forecast_issued_as_of("forecast_a", date(2030, 6, 12), EVE + timedelta(hours=1))
    fb = store.forecast_issued_as_of("forecast_b", date(2030, 6, 12), EVE + timedelta(hours=1))
    check("the evening slot stores both forecasts as issued, by source, with each source's own refresh time (an hour before the slot) as the issue time (review SC-3)",
          r["forecasts"] == {"forecast_a": "ok", "forecast_b": "ok"}
          and fa is not None and len(fa) == 16 and fb is not None and len(fb) == 16 and fa[0]["issued_utc"] == (EVE - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
          and fb[0]["issued_utc"] == fa[0]["issued_utc"]
          and fa[0]["kwh_low"] is not None and fb[0]["kwh_low"] is None and fa[0]["partial_day"] is False, str(r["forecasts"]))
    wrows = store.would_dump_rows(date(2030, 6, 12), date(2030, 6, 13))
    check("the evening slot also writes the would-have-dumped record, once, for tomorrow's morning, as INPUTS_ONLY (the model is not run)", r["would_dump"] == "written" and len(wrows) == 1
          and wrows[0]["day"] == "2030-06-12" and wrows[0]["mode"] == wd.MODE_INPUTS_ONLY and wrows[0]["would_run"] is False and wrows[0]["grade"] is None
          and wrows[0]["record"]["inputs"]["soc_pct"] == 61.0 and wrows[0]["record"]["inputs"]["permitted_export_kw"] is None, str(wrows[:1]))
    r2 = step(co, "SLOT", EVE, views=views_at(EVE), env=env, plan_=plan, cfg=CFG)
    check("the same slot again changes nothing: the record is once a day and the issue is idempotent", r2["would_dump"] == "already_recorded"
          and len(store.would_dump_rows(date(2030, 6, 12), date(2030, 6, 13))) == 1)
    dawn_views = views_at(DAWN)
    bad_views = {**dawn_views, "sensor.test_forecast_a": {**dawn_views["sensor.test_forecast_a"], "state": "unavailable"}}
    r3 = step(co, "SLOT", DAWN, views=bad_views)
    check("at the dawn slot an unavailable source is refused by code and the other source is still stored", r3["forecasts"]["forecast_a"] == "STATE_UNAVAILABLE"
          and r3["forecasts"]["forecast_b"] == "ok" and co.counters["forecast_refusals"] >= 1)
    stale_views = {**dawn_views, "sensor.test_forecast_b": {**dawn_views["sensor.test_forecast_b"], "last_reported": DAWN - timedelta(days=10), "last_updated": DAWN - timedelta(days=10)}}
    n_before = len(store.forecast_issued_as_of("forecast_b", date(2030, 6, 12), DAWN + timedelta(hours=1)))
    r3b = step(co, "SLOT", DAWN, views=stale_views)
    check("a source that stopped refreshing ten days ago is refused as STATE_STALE and nothing of it is stored, though its state still reads (review SC-3); the fresh source is stored",
          r3b["forecasts"] == {"forecast_a": "ok", "forecast_b": "STATE_STALE"} and len(store.forecast_issued_as_of("forecast_b", date(2030, 6, 12), DAWN + timedelta(hours=1))) == n_before
          and store.forecast_issued_as_of("forecast_b", date(2030, 6, 12), DAWN + timedelta(hours=1))[0]["issued_utc"] != (DAWN - timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ"), str(r3b))
    check("a REFRESH cycle at an issue time stores no forecast", step(co, "REFRESH", local_utc(date(2030, 6, 13), 6, 0), views=views_at(local_utc(date(2030, 6, 13), 6, 0)))["forecasts"] == {})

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
    check("with no measured actual day the daily slot leaves a MODEL record's grade EMPTY, to be tried again tomorrow (review SC-8), and leaves the INPUTS_ONLY record alone",
          r4["graded"] == 0 and all(after[k] == (None, wd.MODE_MODEL) for k in ("2030-06-14", "2030-06-15", "2030-06-16"))
          and after["2030-06-12"] == (None, wd.MODE_INPUTS_ONLY) and r4["retention"] == "ok", str(after))
    check("UNGRADED is written only on the last morning of the look-back: 14 June is five days old on 19 June (still empty) and six on 20 June (UNGRADED)",
          SC.GRADE_DAYS_BACK == 6 and step(co, "SLOT", local_utc(date(2030, 6, 19), 6, 0), cfg=CFG)["graded"] == 0
          and step(co, "SLOT", local_utc(date(2030, 6, 20), 6, 0), cfg=CFG)["graded"] == 1)
    step(co, "SLOT", local_utc(date(2030, 6, 21), 6, 0), cfg=CFG)
    step(co, "SLOT", local_utc(date(2030, 6, 22), 6, 0), cfg=CFG)
    after = {r["day"]: (r["grade"], r["mode"]) for r in store.would_dump_rows(date(2030, 6, 12), date(2030, 6, 20))}
    check("each MODEL record ends UNGRADED on its own last morning, and the INPUTS_ONLY record is never graded",
          all(after[k] == (wd.G_UNGRADED, wd.MODE_MODEL) for k in ("2030-06-14", "2030-06-15", "2030-06-16")) and after["2030-06-12"] == (None, wd.MODE_INPUTS_ONLY), str(after))
    check("the daily step is idempotent (a graded record is never graded again)", step(co, "SLOT", local_utc(date(2030, 6, 22), 6, 0), cfg=CFG)["graded"] == 0)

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

    # SC-8: the actual day arrives a day late and shows a wrong go: the first morning leaves the grade empty, the second finds the wrong go
    store3dir = Path(d) / "third"
    store3dir.mkdir()
    store3 = make_store(store3dir)
    reading = {"arrived": False}
    co4 = SC.Coordination(store=store3, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=fm,
                          hooks=SC.Hooks(actual_day=lambda row: fx.actual_day_for(date.fromisoformat(row["day"]), wrong=True) if reading["arrived"] else None))
    db = sqlite3.connect(str(store3.root / S.SOLAR_RECORD_FILE))
    sr.record_would_dump(db, fx.would_dump_record(d1, go=True, house_p90=16.8), local_utc(d1 - timedelta(days=1), 21, 30))
    db.close()
    step(co4, "SLOT", local_utc(date(2030, 6, 15), 6, 0), cfg=CFG)
    g_first = store3.would_dump_rows(d1, d1 + timedelta(days=1))[0]["grade"]
    reading["arrived"] = True
    step(co4, "SLOT", local_utc(date(2030, 6, 16), 6, 0), cfg=CFG)
    g_second = store3.would_dump_rows(d1, d1 + timedelta(days=1))[0]["grade"]
    check("a wrong go whose actual day arrives one morning late is still found: empty the first morning, WRONG_GO the second (the old rule stored UNGRADED at once and never looked again)",
          g_first is None and g_second == wd.G_WRONG_GO, str((g_first, g_second)))
    store3.close()

    # every failure is isolated: hooks that raise, a closed store
    co3 = SC.Coordination(store=store, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=fm,
                          hooks=SC.Hooks(held_back=lambda s: 1 / 0, settings=lambda s: 1 / 0, verdict=lambda i: 1 / 0, actual_day=lambda r: 1 / 0))
    inp3 = co3.prepare("SLOT", local_utc(date(2030, 6, 18), 21, 30), local_utc(date(2030, 6, 18), 21, 30), {}, views_at(local_utc(date(2030, 6, 18), 21, 30)), env, CFG, None)
    check("a reader hook that raises gives no signal, never an exception", inp3.held_back is None and inp3.extra == {})
    r5 = co3.run_step(inp3)
    check("a verdict hook that raises gives no record (NOT_BUILT), and the rest of the step still ran", r5["would_dump"] == "NOT_BUILT"
          and r5["forecasts"] == {"forecast_a": "ok", "forecast_b": "ok"}, str(r5))
    store.close()
    r6 = step(co, "SLOT", local_utc(date(2030, 6, 19), 21, 30), sample={"pv_w": 1.0}, views=views_at(local_utc(date(2030, 6, 19), 21, 30)), env=env, plan_=plan, cfg=CFG)
    check("a closed store refuses every write by code and the step still returns", r6["sample"] == "closed" and all(v == "closed" for v in r6["forecasts"].values())
          and r6["would_dump"] == "closed")
    check("the step's diagnostics are counts and codes only (no entity, no value, no path)", "sensor." not in json.dumps(co.diagnostics()) and str(tmp) not in json.dumps(co.diagnostics())
          and co.diagnostics()["forecast_sources"] == 2)
    check("the coordination counts only what it sees: no failure or timeout counter that nothing raises (review SC-11; the coordinator counts coord_failures and coord_timeouts)",
          "step_failures" not in co.counters and "step_timeouts" not in co.counters and "step_failures" not in json.dumps(co.diagnostics()))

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
    sd = SC.scored_days(store, fm, TZ, TODAY, lookback_days=8, now=datetime(2030, 8, 20, 20, 0, tzinfo=UTC))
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
    DAY_E = date(2030, 8, 21)
    nameless = SC.StoredTrust(store, fm, TZ, SC.Hooks(decision_extras=lambda i, dd: {"rain_or_heavy_cloud": False, "shade_no_change": True, "path_coverage": 0.95}), lookback_days=8)
    v_none = nameless(inputs)
    check("the provider says it judges a named day, has no clock rule of its own, and without a day says NOT_HIGH and reads nothing (review SC-1)",
          prov.judges_a_day is True and not hasattr(prov, "decision_day") and not hasattr(SC, "DECISION_LEAD_H") and v_none.label == ST.NOT_HIGH
          and "not named" in (v_none.first_blocker_text or "") and nameless.scored_runs == 0 and nameless.calls == 1, str(v_none.first_blocker_text))
    asked = []
    askful = SC.StoredTrust(store, fm, TZ, SC.Hooks(decision_extras=lambda i, dd: asked.append(dd) or {}), lookback_days=8)
    askful(inputs, DAY_E)
    askful(inputs, date(2030, 8, 20))
    check("the weather and shade reader is asked about exactly the day the cycle names, not about the clock's day (clear today, rain tomorrow cannot be mixed up)",
          asked == [DAY_E, date(2030, 8, 20)], str(asked))
    v = prov(inputs, DAY_E)
    check("with this little evidence the verdict is NOT_HIGH, names what is not proven, and is a real TrustVerdict", isinstance(v, ST.TrustVerdict) and v.label == ST.NOT_HIGH
          and ST.CRITERIA[0] in v.not_proven and ST.CRITERIA[4] in v.not_proven and ST.CRITERIA[5] in v.not_proven)
    prov(inputs, DAY_E)
    prov(SimpleNamespace(now=datetime(2030, 8, 20, 21, 0, tzinfo=UTC)), DAY_E)
    check("the scored days are worked out once per decision day and kept (three calls, one scan)", prov.calls == 3 and prov.scored_runs == 1)
    prov(SimpleNamespace(now=datetime(2030, 8, 21, 20, 0, tzinfo=UTC)), date(2030, 8, 22))
    check("the next decision day scans again", prov.scored_runs == 2)
    store.close()
    check("a closed store still reads (the strict test is read only), and still says NOT_HIGH", SC.StoredTrust(store, fm, TZ, lookback_days=8)(inputs, DAY_E).label == ST.NOT_HIGH)

with tempfile.TemporaryDirectory() as d:
    empty = make_store(Path(d))
    v = SC.StoredTrust(empty, fm, TZ)(SimpleNamespace(now=datetime(2030, 8, 20, 20, 0, tzinfo=UTC)), date(2030, 8, 21))
    check("an empty notebook is NOT_HIGH, not an error, and the read made no file", v.label == ST.NOT_HIGH and not (empty.root / S.SOLAR_RECORD_FILE).exists())
    hooks = SC.Hooks(decision_extras=lambda inputs, day: {"rain_or_heavy_cloud": False, "shade_no_change": True, "path_coverage": 0.95})
    v2 = SC.StoredTrust(empty, fm, TZ, hooks)(SimpleNamespace(now=datetime(2030, 8, 20, 20, 0, tzinfo=UTC)), date(2030, 8, 21))
    check("the weather and shade hook only fills H6 and the weather part of H5; the forecast age and sources still come from the notebook",
          v2.criteria[ST.CRITERIA[5]]["status"] == ST.PASS and "forecast age not supplied" in v2.criteria[ST.CRITERIA[4]]["detail"])
    boom = SC.StoredTrust(empty, fm, TZ, SC.Hooks(decision_extras=lambda i, dday: 1 / 0))(SimpleNamespace(now=datetime(2030, 8, 20, 20, 0, tzinfo=UTC)), date(2030, 8, 21))
    check("a decision hook that raises proves nothing and is not an error", boom.label == ST.NOT_HIGH and boom.criteria[ST.CRITERIA[5]]["status"] == ST.INSUFFICIENT)

# ---------------------------------------------------------------------------------------------------------------------
section("[7] round 3 review: what is a measured day (SC-5, SC-6), finished days only and a cache that sees a new grade (SC-7), the oldest forecast (SC-2)")
AUG = date(2030, 8, 20)
TZL = zone(TZ)


def mk_rows(day, drop=None, only=None):
    out = []
    for t, h in fx.day_buckets(day):
        if (drop is not None and drop(t, h)) or (only is not None and not only(t, h)):
            continue
        out.append({"bucket_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "pv_w": fx.pv_w_at(h, fx.day_factor(day)), "pv_n": 1, "house_w": fx.house_w_at(h), "house_n": 1,
                    "grid_w": 0.0, "grid_n": 1, "soc_pct": 60.0, "soc_n": 1, "held_back": 0, "held_known": 1})
    return out


def kwh_of(day):
    return fx.actual_day_kwh(day), sum(fx.house_w_at(h) for _t, h in fx.day_buckets(day)) * 300.0 / 3600.0 / 1000.0


true_pv, true_house = kwh_of(AUG)
m = SC.day_measurement(mk_rows(AUG), AUG, TZL)
check("a whole recorded day is measured: the solar and the house totals equal the truth", m["pv_kwh"] is not None and abs(m["pv_kwh"] - true_pv) < 0.01
      and m["house_kwh"] is not None and abs(m["house_kwh"] - true_house) < 0.01, str(m))
only_mid = SC.day_measurement(mk_rows(AUG, only=lambda t, h: 9 <= h < 15), AUG, TZL)
check("SC-6: a summer day recorded only from 09:00 to 15:00 is NOT measured (the old fixed window counted it, with a total far below the truth)",
      only_mid["pv_kwh"] is None and only_mid["house_kwh"] is None, str(only_mid))
check("SC-6: a day missing the first two and a half hours of its daylight is not measured, nor is one missing its last evening hours",
      SC.day_measurement(mk_rows(AUG, drop=lambda t, h: 5.8 <= h < 8.3), AUG, TZL)["pv_kwh"] is None
      and SC.day_measurement(mk_rows(AUG, drop=lambda t, h: 17.5 <= h < 20.3), AUG, TZL)["pv_kwh"] is None)
small = SC.day_measurement(mk_rows(AUG, drop=lambda t, h: 12.5 <= h < 12.9), AUG, TZL)
check("a short hole (25 minutes at midday) is still measured and scaled up, within 5 percent of the truth", small["pv_kwh"] is not None and abs(small["pv_kwh"] / true_pv - 1.0) < 0.05
      and small["pv_kwh"] > sum(r["pv_w"] for r in mk_rows(AUG, drop=lambda t, h: 12.5 <= h < 12.9)) * 300.0 / 3.6e6, str(small))
check("SC-6: a 40-minute hole at midday is not measured (the longest run of missing buckets is limited)", SC.day_measurement(mk_rows(AUG, drop=lambda t, h: 12.5 <= h < 13.2), AUG, TZL)["pv_kwh"] is None)
peak_hole = SC.day_measurement(mk_rows(AUG, drop=lambda t, h: 18.0 <= h < 20.34), AUG, TZL)
check("SC-5: 28 missing buckets of the evening peak (the review's probe, 22 percent too low) make the house use NOT measured", peak_hole["house_kwh"] is None, str(peak_hole))
three = SC.day_measurement(mk_rows(AUG, drop=lambda t, h: 18.0 <= h < 18.25), AUG, TZL)
check("SC-5: a hole of three buckets in the evening peak is measured with the gap filled at the day's highest house power: never below the truth, within 2 percent",
      three["house_kwh"] is not None and three["house_kwh"] >= true_house - 1e-6 and abs(three["house_kwh"] / true_house - 1.0) < 0.02, str(three))
mid_gap = SC.day_measurement(mk_rows(AUG, drop=lambda t, h: 3.0 <= h < 3.25), AUG, TZL)
check("SC-5: a hole of three buckets in the quiet night is filled at the highest power too, so it errs high (never low)", mid_gap["house_kwh"] is not None and mid_gap["house_kwh"] > true_house,
      str((mid_gap, true_house)))
check("SC-5: a hole of four buckets in a row is not measured", SC.day_measurement(mk_rows(AUG, drop=lambda t, h: 18.0 <= h < 18.34), AUG, TZL)["house_kwh"] is None)
scatter5 = {int(h * 12) for h in (3.0, 7.0, 11.0, 15.0, 19.0)}
scatter6 = scatter5 | {int(2.0 * 12)}
check("SC-5: five scattered missing buckets (98.3 percent known) are measured, six (97.9 percent) are not",
      SC.day_measurement(mk_rows(AUG, drop=lambda t, h: int(h * 12) in scatter5), AUG, TZL)["house_kwh"] is not None
      and SC.day_measurement(mk_rows(AUG, drop=lambda t, h: int(h * 12) in scatter6), AUG, TZL)["house_kwh"] is None)
check("a day with no rows is not measured: nothing, never zero", SC.day_measurement([], AUG, TZL)["pv_kwh"] is None and SC.day_measurement([], AUG, TZL)["house_kwh"] is None)

with tempfile.TemporaryDirectory() as d:
    store = make_store(Path(d))
    db = sqlite3.connect(str(store.root / S.SOLAR_RECORD_FILE))
    db.execute("PRAGMA synchronous=OFF")
    for k in range(4, -1, -1):
        day_k = AUG - timedelta(days=k)
        fx.seed_five_min(db, day_k)
        fx.seed_forecasts(db, day_k, error=0.02)
    fx.seed_forecasts(db, AUG + timedelta(days=1), error=0.02)
    db.commit()
    db.close()
    eve = local_utc(AUG, 21, 0)
    sd7 = SC.scored_days(store, fm, TZ, AUG + timedelta(days=1), lookback_days=4, now=eve)
    check("SC-7: in the evening the decision day is tomorrow and today is still running: only the finished days are listed (the 17th to the 19th), not the 20th",
          [x.day for x in sd7] == [AUG - timedelta(days=k) for k in (3, 2, 1)], str([x.day for x in sd7]))
    sd7b = SC.scored_days(store, fm, TZ, AUG + timedelta(days=1), lookback_days=4, now=local_utc(AUG + timedelta(days=1), 0, 5))
    check("SC-7: five minutes after midnight the 20th has ended and is listed, scored from its forecast and its record", [x.day for x in sd7b][-1] == AUG and sd7b[-1].actual_kwh is not None
          and sd7b[-1].forecast_p50_kwh is not None, str(sd7b[-1]))
    prov7 = SC.StoredTrust(store, fm, TZ, lookback_days=4)
    inp7 = SimpleNamespace(now=eve)
    D7 = AUG + timedelta(days=1)
    prov7(inp7, D7)
    prov7(inp7, D7)
    check("SC-7: two calls in the same evening scan once", prov7.scored_runs == 1)
    rec7 = fx.would_dump_record(AUG - timedelta(days=1), go=True, house_p90=16.8)
    store.record_would_dump(rec7, local_utc(AUG - timedelta(days=2), 21, 30))
    prov7(inp7, D7)
    check("SC-7: a new would-have-dumped record is seen at once (the cache key holds what is in the log)", prov7.scored_runs == 2)
    store.record_would_dump_grade(AUG - timedelta(days=1), wd.grade_record(rec7, fx.actual_day_for(AUG - timedelta(days=1), wrong=True)), local_utc(AUG, 6, 0))
    prov7(inp7, D7)
    seen_wrong = [x for x in prov7._cache[1] if x.go_wrong is True]
    check("SC-7: a grade written afterwards (a wrong go graded at 06:00) is seen by the very next call, not at the next decision day", prov7.scored_runs == 3 and len(seen_wrong) == 1)
    prov7(SimpleNamespace(now=local_utc(AUG + timedelta(days=1), 0, 5)), D7)
    check("SC-7: the new local day rescans too (the day that just ended joins the list)", prov7.scored_runs == 4)

    # SC-2: the forecast age is the OLDEST of the sources, so a source that stopped updating cannot vouch for a fresh one
    db = sqlite3.connect(str(store.root / S.SOLAR_RECORD_FILE))
    day2 = date(2030, 8, 21)
    sr.record_forecast(db, datetime(2030, 8, 20, 5, 0, tzinfo=UTC), fx.SOURCE_A, fx.forecast_rows(day2, fx.SOURCE_A))
    sr.record_forecast(db, datetime(2030, 8, 15, 11, 0, tzinfo=UTC), fx.SOURCE_B, fx.forecast_rows(day2, fx.SOURCE_B))
    db.commit()
    db.close()
    now2 = datetime(2030, 8, 20, 20, 0, tzinfo=UTC)
    dd2 = prov7.decision(inp7, day2, now2)
    check("SC-2: the planning source is 15 hours old and the other was issued 5.4 days earlier: the decision day's forecast age is the oldest, 129 hours (the old code said 15)",
          abs(dd2.forecast_age_h - 129.0) < 1e-6 and len(dd2.sources_kwh) == 2, str(dd2))
    db = sqlite3.connect(str(store.root / S.SOLAR_RECORD_FILE))
    sr.record_forecast(db, datetime(2030, 8, 20, 11, 0, tzinfo=UTC), fx.SOURCE_B, fx.forecast_rows(day2, fx.SOURCE_B))
    db.commit()
    db.close()
    dd3 = prov7.decision(inp7, day2, now2)
    check("SC-2: when the other source is refreshed too the age is the older of the two (15 hours)", abs(dd3.forecast_age_h - 15.0) < 1e-6)
    dd4 = SC.StoredTrust(store, SC.ForecastMap(fm.sources, fx.SOURCE_B), TZ).decision(inp7, date(2030, 8, 25), now2)
    check("a decision day with no forecast of the planning source has no age at all (not supplied)", dd4.forecast_age_h is None and dd4.sources_kwh == ())

    # R3B-SC-2: the write time of a state is weak proof of a fresh forecast; the weakness is part of the trust output
    section("[8] R3B-SC-2: the weak proof of a fresh forecast is shown, not hidden")
    A_, B_ = fm.sources
    check("a source with no fetched attribute has the weak proof (the state's write time), one with it has the provider's own time",
          SC.proof_kind(A_) == SC.PROOF_STATE_WRITE and SC.proof_kind(B_) == SC.PROOF_STATE_WRITE and SC.proof_kind(SC.ForecastSource("forecast_a", "sensor.test_forecast_a", "detailedForecast", "solcast_periods", "last_fetch")) == SC.PROOF_PROVIDER
          and SC.PROOF_STATE_WRITE != SC.PROOF_PROVIDER)
    vw = prov7(inp7, day2)
    weak_notes = [n for n in vw.notes if n.startswith(SC.WEAK_PROOF_CODE)]
    check("both sources count for the decision day and rely on the state's write time only: ONE note names both, says why it is weak and what to do, and there is no entity id in it",
          len(weak_notes) == 1 and "forecast_a" in weak_notes[0] and "forecast_b" in weak_notes[0] and "fetched_attribute" in weak_notes[0] and "sensor." not in weak_notes[0]
          and prov7.weak_sources == ("forecast_a", "forecast_b"), str(vw.notes))
    fm_strong = SC.ForecastMap(tuple(SC.ForecastSource(s.name, s.entity, s.attribute, s.fmt, "last_fetch") for s in fm.sources), fm.planning)
    prov_s = SC.StoredTrust(store, fm_strong, TZ, lookback_days=4)
    vs = prov_s(inp7, day2)
    check("with the provider's own fetch time named for both sources nothing is weak: no note, and the verdict is the same in every other respect (the note never changes the label or a blocker)",
          not any(n.startswith(SC.WEAK_PROOF_CODE) for n in vs.notes) and prov_s.weak_sources == () and vs.label == vw.label and vs.failed == vw.failed and vs.not_proven == vw.not_proven
          and vs.first_blocker == vw.first_blocker and vs.first_blocker_text == vw.first_blocker_text and vs.criteria == vw.criteria and vw.notes == vs.notes + (weak_notes[0],), str((vs.notes, vw.notes)))
    fm_mixed = SC.ForecastMap((SC.ForecastSource(A_.name, A_.entity, A_.attribute, A_.fmt, "last_fetch"), B_), fm.planning)
    prov_m = SC.StoredTrust(store, fm_mixed, TZ, lookback_days=4)
    vm = prov_m(inp7, day2)
    note_m = [n for n in vm.notes if n.startswith(SC.WEAK_PROOF_CODE)]
    check("with only one source on the provider's own time, only the other is named", prov_m.weak_sources == ("forecast_b",) and len(note_m) == 1 and "forecast_b" in note_m[0] and "forecast_a" not in note_m[0], str(note_m))
    v_nofc = prov7(inp7, date(2030, 8, 25))
    check("a decision day on which no source has a forecast has nothing that counts, so nothing is named", prov7.weak_sources == () and not any(n.startswith(SC.WEAK_PROOF_CODE) for n in v_nofc.notes))
    v_noday = prov7(inp7)
    check("a call that names no day says NOT_HIGH and names nothing", v_noday.label == ST.NOT_HIGH and prov7.weak_sources == () and not any(n.startswith(SC.WEAK_PROOF_CODE) for n in v_noday.notes))
    co8 = SC.Coordination(store=store, tz_name=TZ, record=True, plan=False, strict=True, forecast_map=fm_mixed, provider=prov_m)
    d8 = co8.diagnostics()
    check("the diagnostics show, for every source, which proof of freshness it has, and which sources the last strict verdict named as weak (names and codes only)",
          d8["forecast_freshness_proof"] == {"forecast_a": SC.PROOF_PROVIDER, "forecast_b": SC.PROOF_STATE_WRITE} and d8["strict_trust_weak_proof"] == ["forecast_b"]
          and "sensor." not in json.dumps(d8), str(d8))
    d8b = SC.Coordination(store=store, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=fm).diagnostics()
    check("without the strict test connected the diagnostics still say which proof each source has, and the weak list is None", d8b["forecast_freshness_proof"] == {"forecast_a": SC.PROOF_STATE_WRITE, "forecast_b": SC.PROOF_STATE_WRITE}
          and d8b["strict_trust_weak_proof"] is None)
    mutant_note = SC.weak_proof_note
    SC.weak_proof_note = lambda names: "x"                                 # mutant: the note text is not the real one
    try:
        vmut = prov7(inp7, day2)
    finally:
        SC.weak_proof_note = mutant_note
    check("mutant: another note text is caught by the note checks above (the note is built by weak_proof_note and starts with the code)", not any(n.startswith(SC.WEAK_PROOF_CODE) for n in vmut.notes))
    sav_decision = SC.StoredTrust.decision
    SC.StoredTrust.decision = lambda self, inputs, day, now: ST.DecisionDay()           # the end-to-end mutants replace the decision hook: the verdict must follow it and name nothing stale
    try:
        vrep = prov7(inp7, day2)
    finally:
        SC.StoredTrust.decision = sav_decision
    check("a replaced decision hook is used by the verdict, and leaves no stale weak list or note behind", prov7.weak_sources == () and not any(n.startswith(SC.WEAK_PROOF_CODE) for n in vrep.notes)
          and SC.StoredTrust.decision is sav_decision)
    store.close()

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
