#!/usr/bin/env python3
"""End to end, offline: the solar coordination over a synthetic multi-day run, from the notebook to the read-only plan package.

A scratch store is filled the way the live run would fill it: a hundred days of forecasts as issued (two sources, evening before), the 5-minute solar
record with a held-back signal, would-have-dumped records with their grades; the last day goes through the REAL coordination steps (the 5-minute
samples one by one, the dawn slot that stores tomorrow's forecasts and grades the finished day). The REAL strict test (solar_trust through
runtime/solar_coord.StoredTrust, read only) scores the stored days, the REAL cycle builds the plan through PlanCapture and the coordination's own
plan_payload, and the REAL package home-assistant/packages/ecco_night_plan.yaml (the repository's template model, MODELLED as recalled, never verified
on a real instance) reads it:

  [1] the evidence is complete: the strict test says HIGH and the plan is PROPOSED, below the slot's own target, usable, read by the package
  [2] every missing piece of evidence gives NOT_HIGH and REFILL_FULL at the slot's own target: too few days, a wrong go decision, no held-back signal,
      no weather or shade reading, an old forecast, a day with a hole, a forecast only issued after the day began, two sources that disagree
  [3] the wiring: the switches OFF give no plan and no provider; the strict provider, the capture and the sensor payload are the ones build() makes
  [4] mutants: skipping the strict test, ignoring the stored days, dropping the wrong-go information and not connecting the provider each give another
      answer, so the checks above need the wiring
  [5] round 3 review: the strict test judges the day whose sun the plan spends (the day the charge window ends) at 15:00 as at 21:00, and a second
      forecast source that stopped updating cannot vouch for a fresh first one

Plain script; exits 1 on any failure. Synthetic data only (the fictional year 2030). Temporary directories are made and removed by this suite.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sqlite3
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(REPO))
sys.path.insert(2, str(REPO / "intelligence" / "tests"))
sys.path.insert(3, str(REPO / "custom_components" / "ecco_intelligence" / "tests"))
import _time_trust_sim as T  # noqa: E402

import _solar_coord_fixtures as fx  # noqa: E402
from custom_components.ecco_intelligence.runtime import plan_link, solar_feed  # noqa: E402
from custom_components.ecco_intelligence.runtime import solar_coord as SC  # noqa: E402
from custom_components.ecco_intelligence.runtime import store as S  # noqa: E402
from intelligence import night_plan as NP  # noqa: E402
from intelligence import shadow_cycle as sc  # noqa: E402
from intelligence import solar_record as sr  # noqa: E402
from intelligence import solar_trust as ST  # noqa: E402
from intelligence import would_dump as wd  # noqa: E402
from intelligence.timeutil import local_wall, zone  # noqa: E402

FAILURES: list[str] = []
UTC = timezone.utc
ZONE = ZoneInfo("Europe/London")
TZ = "Europe/London"
PKG = REPO / "home-assistant" / "packages" / "ecco_night_plan.yaml"
SRC = "sensor.ecco_energy_plan_record"
START = "2030-08-20 21:00:00"                                         # the evening cycle, local; 20:00 UTC
NOW = datetime.fromisoformat(START).replace(tzinfo=ZONE).astimezone(UTC)
TODAY = date(2030, 8, 20)
TOMORROW = date(2030, 8, 21)
FIRST = date(2030, 5, 1)


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def _finite(v) -> bool:
    try:
        f = float(v)
        return f == f and f not in (float("inf"), float("-inf"))
    except (TypeError, ValueError):
        return False


class World(T.TrustWorld):
    def _install_env(self) -> None:
        super()._install_env()
        env = self.w.env
        env.globals.update(is_number=_finite, timedelta=timedelta)
        env.filters.update(is_number=_finite, regex_match=lambda v, find="", ignorecase=False: re.match(find, str(v), re.I if ignorecase else 0) is not None)
        env.tests.update(number=lambda v: isinstance(v, (int, float)) and not isinstance(v, bool))


DOC = yaml.safe_load(PKG.read_text(encoding="utf-8"))
STATE_TEXT = yaml.safe_dump({"template": DOC["template"]}, sort_keys=False, allow_unicode=True, width=10 ** 9)
ID = {k: f"sensor.{k}" for k in ("ecco_night_plan_status", "ecco_night_plan_target", "ecco_night_plan_confidence", "ecco_night_plan_summary")}
BIN = "binary_sensor.ecco_night_plan_usable"


def package_reads(state: str, attrs: dict) -> World:
    w = World(STATE_TEXT, start=START)
    w.put(SRC, state, attrs)
    w.force()
    return w


def num(w, eid):
    s = w.state(eid)
    return float(s) if _finite(s) else None


# ---------------------------------------------------------------------------------------------------------------------
# the synthetic world
# ---------------------------------------------------------------------------------------------------------------------

PROFILE = {"solar_forecast_hourly": {"sources": {
    fx.SOURCE_A: {"entity": "sensor.test_forecast_a", "attribute": "detailedForecast", "format": "solcast_periods"},
    fx.SOURCE_B: {"entity": "sensor.test_forecast_b", "attribute": "wh_period", "format": "wh_period"}}}}
CLEAR_DAY = {"rain_or_heavy_cloud": False, "shade_no_change": True, "path_coverage": 0.95}


def solcast_periods(days: list, source_error) -> list[dict]:
    """The provider's CONTINUOUS 30-minute periods (kW means, the dark hours as zeros) for whole local days, from the hourly truth of the synthetic sun."""
    out = []
    for day in days:
        rows = {r["hour_local"]: r for r in fx.forecast_rows(day, fx.SOURCE_A, source_error(day))}
        for hour in range(24):
            r = rows.get(hour)
            for m in (0, 30):
                t = local_wall(day, hour * 60 + m, zone(TZ))
                out.append({"period_start": t.isoformat(), "pv_estimate": r["kwh"] if r else 0.0, "pv_estimate10": r["kwh_low"] if r else 0.0,
                            "pv_estimate90": r["kwh_high"] if r else 0.0})
    return out


def wh_periods(days: list, source_error) -> dict:
    out = {}
    for day in days:
        rows = {r["hour_local"]: r for r in fx.forecast_rows(day, fx.SOURCE_B, source_error(day), 1.05)}
        for hour in range(24):
            out[local_wall(day, hour * 60, zone(TZ)).isoformat()] = rows[hour]["kwh"] * 1000.0 if hour in rows else 0.0
    return out


def err(day: date) -> float:
    return ((day.toordinal() * 13) % 7 - 3) / 100.0                    # -3 to +3 percent


def seed_base(tmp: Path) -> Path:
    """The notebook as it stands the evening of 20 August: the older days seeded straight into the file, the last day through the real steps."""
    store = make_store(tmp)
    path = store.root / S.SOLAR_RECORD_FILE
    db = sqlite3.connect(str(path))
    db.execute("PRAGMA synchronous=OFF")
    d = FIRST
    while d < TODAY:
        fx.seed_five_min(db, d, held_back=False)
        d += timedelta(days=1)
    d = FIRST
    while d <= TODAY:
        fx.seed_forecasts(db, d, error=err(d))
        d += timedelta(days=1)
    # records for the mornings of the last 62 days: a go on every fourth day (a clean one), a no otherwise; the last day's grade is still to come
    d = TODAY - timedelta(days=62)
    while d <= TODAY:
        go = d.toordinal() % 4 == 0 or d == TODAY - timedelta(days=1)
        fx.seed_would_dump(db, d, go=go, graded=d < TODAY - timedelta(days=1))
        d += timedelta(days=1)
    db.commit()
    db.close()
    # the real steps: tomorrow's forecasts at the dawn slot of 20 August (and the grade of the day before), then today's 5-minute samples one by one
    fmap = SC.parse_forecast_sources(PROFILE)
    hooks = SC.Hooks(actual_day=lambda row: fx.actual_day_for(date.fromisoformat(row["day"])))
    co = SC.Coordination(store=store, tz_name=TZ, record=True, plan=False, strict=False, forecast_map=fmap, hooks=hooks)
    dawn = local_wall(TODAY, 6 * 60, zone(TZ))
    views = {"sensor.test_forecast_a": {"state": "9.0", "last_reported": dawn, "attributes": {"detailedForecast": solcast_periods([TODAY, TOMORROW], err)}},
             "sensor.test_forecast_b": {"state": "9.5", "last_reported": dawn, "attributes": {"wh_period": wh_periods([TODAY, TOMORROW], err)}}}
    r = co.run_step(SC.StepInput("SLOT", dawn, dawn, {}, views, None, None, None, {}, None))
    assert r["forecasts"] == {fx.SOURCE_A: "ok", fx.SOURCE_B: "ok"} and r["graded"] == 1, r
    for t, h in fx.day_buckets(TODAY):
        if t >= NOW:
            break
        sample = {"pv_w": fx.pv_w_at(h, fx.day_factor(TODAY)), "house_w": fx.house_w_at(h), "grid_w": 0.0, "soc_pct": 60.0}
        co.run_step(SC.StepInput("REFRESH", t, t + timedelta(seconds=90), sample, {}, None, None, None, {}, False))
    return path


def make_store(tmp: Path) -> S.RuntimeStateStore:
    (tmp / "ecco" / "intelligence").mkdir(parents=True)
    st = S.RuntimeStateStore(str(tmp))
    ok, why = st.try_open()
    assert ok, why
    return st


class Switches:
    def __init__(self, on: bool):
        self.on = on

    def __enter__(self):
        self.saved = (solar_feed.SOLAR_RECORD_ENABLED, plan_link.PLAN_ENABLED_DEFAULT, SC.STRICT_TRUST_ENABLED_DEFAULT, sc.STRICT_TRUST_PROVIDER)
        solar_feed.SOLAR_RECORD_ENABLED = plan_link.PLAN_ENABLED_DEFAULT = SC.STRICT_TRUST_ENABLED_DEFAULT = self.on
        return self

    def __exit__(self, *a):
        solar_feed.SOLAR_RECORD_ENABLED, plan_link.PLAN_ENABLED_DEFAULT, SC.STRICT_TRUST_ENABLED_DEFAULT, sc.STRICT_TRUST_PROVIDER = self.saved


INPUTS = fx.sunny_inputs(now=NOW)


def decide(base_file: Path, *, hooks=None, edit=None, on=True, profile=PROFILE, inputs=None, day=TOMORROW):
    """A copy of the base notebook (edited by `edit(db)`), the coordination built from the switches, one real cycle through PlanCapture, the plan
    published as the source sensor would show it, and the package reading it. Returns a dict of what the checks need."""
    with tempfile.TemporaryDirectory() as d, Switches(on):
        store = make_store(Path(d))
        shutil.copyfile(base_file, store.root / S.SOLAR_RECORD_FILE)
        if edit is not None:
            db = sqlite3.connect(str(store.root / S.SOLAR_RECORD_FILE))
            try:
                edit(db)
                db.commit()
            finally:
                db.close()
        nb = store.root / S.SOLAR_RECORD_FILE
        before = hashlib.sha256(nb.read_bytes()).hexdigest()
        inp = INPUTS if inputs is None else inputs
        co = SC.build(SimpleNamespace(profile=profile), store, TZ, hooks if hooks is not None else SC.Hooks(decision_extras=lambda i_, d_: CLEAR_DAY))
        out: dict = {"coord": co}
        try:
            if co is None:
                env, plan = sc.run_cycle_with_plan(inp)
                out.update(env=env, plan=plan, payload=plan_link.source_payload(plan))
            else:
                runner = co.capture if co.capture is not None else sc.run_cycle
                env = runner(inp)
                out.update(env=env, payload=co.plan_payload(env) if co.capture is not None else ("NO_PLAN", {"advice_only": True}),
                           plan=co.capture.last_plan if co.capture is not None else None, provider=co.provider)
                try:
                    out["verdict"] = co.provider(inp, day) if co.provider is not None else None
                except Exception:  # noqa: BLE001 - the cycle above already took the failing test as NOT_HIGH
                    out["verdict"] = None
        finally:
            if co is not None:
                co.close()
        out["provider_after"] = sc.STRICT_TRUST_PROVIDER
        out["notebook_unchanged"] = hashlib.sha256(nb.read_bytes()).hexdigest() == before
        state, attrs = out["payload"]
        out["world"] = package_reads(state, attrs)
        return out


def status_of(r) -> str:
    return r["world"].state(ID["ecco_night_plan_status"])


# ---------------------------------------------------------------------------------------------------------------------
section("the synthetic run: a hundred days in the notebook, the last day through the real steps")
base_tmp = tempfile.TemporaryDirectory()
BASE = seed_base(Path(base_tmp.name))
db = sqlite3.connect(f"file:{BASE.as_posix()}?mode=ro", uri=True)
n_five = db.execute("SELECT COUNT(*) FROM solar_5min").fetchone()[0]
n_fc = db.execute("SELECT COUNT(DISTINCT target_day) FROM forecast_issued WHERE source=?", (fx.SOURCE_A,)).fetchone()[0]
grades = dict(db.execute("SELECT grade, COUNT(*) FROM would_dump_log GROUP BY grade").fetchall())
last_forecast = db.execute("SELECT MAX(issued_utc) FROM forecast_issued WHERE target_day=? AND source=?", (TOMORROW.isoformat(), fx.SOURCE_A)).fetchone()[0]
today_rows = db.execute("SELECT COUNT(*), SUM(held_known) FROM solar_5min WHERE bucket_utc>=? AND bucket_utc<?",
                        (local_wall(TODAY, 0, zone(TZ)).strftime("%Y-%m-%dT%H:%M:%SZ"), NOW.strftime("%Y-%m-%dT%H:%M:%SZ"))).fetchone()
db.close()
check("the notebook holds 110 finished days of 5-minute buckets plus the last day's 252 (through the real step), and forecasts for 113 days", n_five > 110 * 280 + 250 and n_fc == 113, f"{n_five} {n_fc}")
check("the grades are there: clean go decisions, no decision, and no wrong go; the last real step graded the day before through the hook",
      grades.get(wd.G_CORRECT_GO, 0) >= 12 and grades.get(wd.G_WRONG_GO, 0) == 0 and grades.get(wd.G_CORRECT_NO, 0) >= 40 and grades.get(None, 0) == 1, str(grades))
check("tomorrow's forecast was stored by the real dawn step, 15 hours before the evening decision, and today's buckets by the real sample step with the held-back signal",
      last_forecast == "2030-08-20T05:00:00Z" and today_rows[0] == 252 and today_rows[1] == 252, str((last_forecast, today_rows)))

# ---------------------------------------------------------------------------------------------------------------------
section("[1] the evidence is complete: HIGH, and the plan is PROPOSED")
full = decide(BASE)
v = full["verdict"]
check("the strict test says HIGH, every one of the nine criteria passes, and 98 same-season days are counted", v.label == ST.HIGH and not v.failed and not v.not_proven
      and v.criteria[ST.CRITERIA[0]]["value"] >= 90, f"{v.label} {v.failed} {v.not_proven} {v.first_blocker_text}")
plan = full["plan"]
check("the cycle's plan is PROPOSED at HIGH confidence, a valid record that applies nothing, below the slot's own target", plan["status"] == NP.ST_PROPOSED and plan["confidence"] == NP.HIGH
      and NP.valid_plan(plan) and plan["applies_nothing"] is True and plan["night_charge"]["plan_target_pct"] < plan["night_charge"]["slot_target_pct"], str(plan["night_charge"]))
state, attrs = full["payload"]
check("the source sensor payload is the plan itself: its state is the plan's status and its attribute is the whole record", state == "PROPOSED" and attrs["plan"] == plan and attrs["advice_only"] is True)
w = full["world"]
check("the package reads it: PROPOSED, the plan target below the slot's 100, usable, HIGH confidence, no error", w.state(ID["ecco_night_plan_status"]) == "PROPOSED"
      and num(w, ID["ecco_night_plan_target"]) == plan["night_charge"]["plan_target_pct"] < 100.0 and w.state(BIN) == "on" and w.state(ID["ecco_night_plan_confidence"]) == "HIGH"
      and not w.errors, f"{w.state(ID['ecco_night_plan_status'])} {w.errors[:1]}")
check("the engine's strict switch is taken out again when the coordination is closed", full["provider_after"] is None and sc.STRICT_TRUST_PROVIDER is None)
check("the strict test and the plan only READ the notebook: its file is byte-identical after the whole cycle", full["notebook_unchanged"] is True)
check("the same cycle without the coordination (every switch OFF) is REFILL_FULL at the slot's own target: the coordination is what lowers it", decide(BASE, on=False)["plan"]["status"] == NP.ST_REFILL_FULL
      and decide(BASE, on=False)["plan"]["night_charge"]["plan_target_pct"] == 100.0)

# ---------------------------------------------------------------------------------------------------------------------
def with_patch(patches: dict, fn):
    saved = {(o, k): getattr(o, k) for o, ks in patches.items() for k in ks}
    for o, ks in patches.items():
        for k, v in ks.items():
            setattr(o, k, v)
    try:
        return fn()
    finally:
        for (o, k), v in saved.items():
            setattr(o, k, v)


section("[2] every missing piece of evidence gives REFILL_FULL at the slot's own target")
SECOND_YEAR_CUT = (TODAY - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")


def not_high(name: str, *, why: str | None = None, **kw):
    r = decide(BASE, **kw)
    p, w = r["plan"], r["world"]
    ok = (r["verdict"].label == ST.NOT_HIGH and p["status"] == NP.ST_REFILL_FULL and p["night_charge"]["plan_target_pct"] == p["night_charge"]["slot_target_pct"] == 100.0
          and status_of(r) == "REFILL_FULL" and num(w, ID["ecco_night_plan_target"]) == 100.0 and w.state(BIN) == "on" and "SUN_NOT_HIGH" in p["reason_codes"]
          and (why is None or why in (r["verdict"].failed + r["verdict"].not_proven)))
    check(f"{name}: NOT_HIGH" + (f" ({why})" if why else "") + ", REFILL_FULL at 100, read as such by the package", ok,
          f"{r['verdict'].label} {r['verdict'].failed} {r['verdict'].not_proven} {p['status']}")
    return r


not_high("only 30 days of 5-minute record", why=ST.CRITERIA[0], edit=lambda db: db.execute("DELETE FROM solar_5min WHERE bucket_utc<?", (SECOND_YEAR_CUT,)))
wrong_day = TODAY - timedelta(days=20)
rec_row = None


def make_wrong(db):
    rec = json.loads(db.execute("SELECT record_json FROM would_dump_log WHERE day=?", (wrong_day.isoformat(),)).fetchone()[0])
    g = wd.grade_record(rec, fx.actual_day_for(wrong_day, wrong=True)) if rec["verdict"].get("model_run") else None
    if g is None:                                                     # the chosen day was a no: take the nearest go
        for k in range(1, 8):
            day = wrong_day - timedelta(days=k)
            rec = json.loads(db.execute("SELECT record_json FROM would_dump_log WHERE day=?", (day.isoformat(),)).fetchone()[0])
            if rec["verdict"].get("model_run"):
                g = wd.grade_record(rec, fx.actual_day_for(day, wrong=True))
                wrong_day_used = day
                break
        else:
            raise AssertionError("no go day to make wrong")
    else:
        wrong_day_used = wrong_day
    db.execute("UPDATE would_dump_log SET grade=?, grade_json=? WHERE day=?", (g["grade"], json.dumps(g, sort_keys=True), wrong_day_used.isoformat()))
    assert g["grade"] == wd.G_WRONG_GO


not_high("one wrong go decision in the last month", why=ST.CRITERIA[7], edit=make_wrong)
not_high("no held-back signal at all (the solar was never marked as throttled or clear)", why=ST.CRITERIA[6], edit=lambda db: db.execute("UPDATE solar_5min SET held_known=0, held_back=0"))
not_high("no weather or shade reading supplied", why=ST.CRITERIA[4], hooks=SC.Hooks())
not_high("rain expected", why=ST.CRITERIA[4], hooks=SC.Hooks(decision_extras=lambda i, d: {**CLEAR_DAY, "rain_or_heavy_cloud": True}))
not_high("a shade change flagged", why=ST.CRITERIA[5], hooks=SC.Hooks(decision_extras=lambda i, d: {**CLEAR_DAY, "shade_no_change": False}))
not_high("the forecast for tomorrow is 30 hours old", why=ST.CRITERIA[4], edit=lambda db: db.execute(
    "UPDATE forecast_issued SET issued_utc='2030-08-19T14:00:00Z' WHERE target_day=? AND issued_utc>'2030-08-20'", (TOMORROW.isoformat(),)))
not_high("the two sources disagree by half", why=ST.CRITERIA[4], edit=lambda db: db.execute("UPDATE forecast_issued SET kwh=kwh*1.8 WHERE source=? AND target_day=?", (fx.SOURCE_B, TOMORROW.isoformat())))
not_high("a forecast that is 40 percent too high every day", why=ST.CRITERIA[2], edit=lambda db: db.execute("UPDATE forecast_issued SET kwh=kwh*1.4, kwh_low=kwh_low*1.4 WHERE source=? AND target_day<?", (fx.SOURCE_A, TOMORROW.isoformat())))
not_high("a cautious bound that fails on a third of the days", why=ST.CRITERIA[1], edit=lambda db: db.execute(
    "UPDATE forecast_issued SET kwh_low=kwh*1.5 WHERE source=? AND target_day<? AND CAST(substr(target_day,9,2) AS INTEGER) % 3 = 0", (fx.SOURCE_A, TOMORROW.isoformat())))
not_high("the record stopped a month ago (67 good days, but none recent: the evidence is old)", why=ST.CRITERIA[3], edit=lambda db: db.execute("DELETE FROM solar_5min WHERE bucket_utc>=?", ("2030-07-21T00:00:00Z",)))
not_high("an empty notebook", edit=lambda db: [db.execute(f"DELETE FROM {t}") for t in ("solar_5min", "forecast_issued", "forecast_issued_day", "would_dump_log")])


def make_holes(db):
    d = FIRST
    while d <= TODAY:
        db.execute("DELETE FROM solar_5min WHERE bucket_utc>=? AND bucket_utc<?", (local_wall(d, 11 * 60, zone(TZ)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                                                                 local_wall(d, 13 * 60, zone(TZ)).strftime("%Y-%m-%dT%H:%M:%SZ")))
        d += timedelta(days=1)


not_high("every day has a two-hour hole at noon (no solar total is ever measured)", why=ST.CRITERIA[0], edit=make_holes)
def issue_after_day_began(db):
    """Move every forecast that was issued before its day to 09:00 UTC of that day (the notebook then holds no forecast as issued before any day)."""
    db.execute("INSERT OR REPLACE INTO forecast_issued SELECT substr(target_day,1,10)||'T09:00:00Z', source, target_day, hour_local, kwh, kwh_low, kwh_high "
               "FROM forecast_issued WHERE issued_utc < substr(target_day,1,10)||'T00:00:00Z'")
    db.execute("DELETE FROM forecast_issued WHERE issued_utc < substr(target_day,1,10)||'T00:00:00Z'")


not_high("every forecast was only issued after its day had begun (as issued before the day: none)", why=ST.CRITERIA[0], edit=issue_after_day_began)


def raising(*a, **k):
    raise RuntimeError("the scorer failed")


not_high("a weather reader that raises", why=ST.CRITERIA[4], hooks=SC.Hooks(decision_extras=lambda i, d: (_ for _ in ()).throw(RuntimeError("x"))))
r_fail = with_patch({SC: {"scored_days": raising}}, lambda: decide(BASE))
check("the strict test failing to run is NOT_HIGH too: REFILL_FULL at the slot's own target, and the plan says the test failed to run", r_fail["plan"]["status"] == NP.ST_REFILL_FULL
      and r_fail["plan"]["night_charge"]["plan_target_pct"] == 100.0 and "failed to run" in (r_fail["plan"]["solar"]["first_blocker"] or ""), str(r_fail["plan"]["solar"]))

# ---------------------------------------------------------------------------------------------------------------------
section("[3] the wiring: the switches, the provider, the capture and the sensor payload")
off = decide(BASE, on=False)
check("every switch OFF: no coordination, no provider connected, no capture, and the cycle's own plan is the plain one", off["coord"] is None and off["provider_after"] is None
      and off["plan"]["solar"]["confidence"] == "NOT_HIGH" and "no strict solar test is connected" in (off["plan"]["solar"]["first_blocker"] or ""))
only_plan = None
with Switches(False):
    plan_link.PLAN_ENABLED_DEFAULT = True
    with tempfile.TemporaryDirectory() as d:
        st_ = make_store(Path(d))
        shutil.copyfile(BASE, st_.root / S.SOLAR_RECORD_FILE)
        only_plan = SC.build(SimpleNamespace(profile=PROFILE), st_, TZ)
        env_p = only_plan.capture(INPUTS)
        pay = only_plan.plan_payload(env_p)
        only_plan.close()
check("only the plan switch: the plan is built and shown but no strict test is connected, so it is REFILL_FULL (the capture alone never lowers a target)",
      only_plan.provider is None and pay[0] == "REFILL_FULL" and pay[1]["plan"]["night_charge"]["plan_target_pct"] == 100.0 and sc.STRICT_TRUST_PROVIDER is None)
# the sensor payload follows the envelope: no number while the envelope has none, and a plan from another cycle is never shown
with Switches(True):
    with tempfile.TemporaryDirectory() as d:
        st_ = make_store(Path(d))
        shutil.copyfile(BASE, st_.root / S.SOLAR_RECORD_FILE)
        co = SC.build(SimpleNamespace(profile=PROFILE), st_, TZ, SC.Hooks(decision_extras=lambda i, dd: CLEAR_DAY))
        env_ok = co.capture(INPUTS)
        stale_env = fx.cf.cycle_inputs(synthetic_recorded=True)
        env_other = sc.run_cycle(stale_env)
        paused_env = sc.run_cycle(fx.cf.cycle_inputs(synthetic_recorded=True, paused=True))
        pay_ok, pay_other, pay_paused = co.plan_payload(env_ok), co.plan_payload(env_other), co.plan_payload(paused_env)
        co.close()
check("the payload is the plan while its own envelope is current; for an envelope of another cycle it is NO_PLAN; for a paused (null) envelope it is NO_PLAN with no record",
      pay_ok[0] == "PROPOSED" and "plan" in pay_ok[1] and pay_other == ("NO_PLAN", {"advice_only": True}) and pay_paused == ("NO_PLAN", {"advice_only": True}), str((pay_ok[0], pay_other, pay_paused)))
bad_payload = plan_link.source_payload({**full["plan"], "applies_nothing": False})
check("a record that does not say it applies nothing is never published as a plan (INVALID, no plan attribute), and the package refuses it too",
      bad_payload[0] == "INVALID" and "plan" not in bad_payload[1] and package_reads(*bad_payload).state(ID["ecco_night_plan_status"]) in ("INVALID", "NO_PLAN"))


# ---------------------------------------------------------------------------------------------------------------------
section("[4] mutants: the wiring is needed")


too_few = lambda db: db.execute("DELETE FROM solar_5min WHERE bucket_utc<?", (SECOND_YEAR_CUT,))  # noqa: E731
real = decide(BASE, edit=too_few)
check("the honest answer for 30 days of evidence is REFILL_FULL (the baseline of the mutants)", real["plan"]["status"] == NP.ST_REFILL_FULL)
m = with_patch({sc: {"_strict_trust_high": lambda i, day=None: (True, None)}}, lambda: decide(BASE, edit=too_few))
check("mutant: skipping the strict test (every day read as HIGH) makes the 30-day world PROPOSED, so the REFILL_FULL checks above catch it", m["plan"]["status"] == NP.ST_PROPOSED)
high_always = ST.TrustVerdict(ST.HIGH, 2, {}, (), (), None, None, (), 99)
m = with_patch({SC.StoredTrust: {"__call__": lambda self, inputs, day=None: high_always}}, lambda: decide(BASE, edit=too_few))
check("mutant: a provider that ignores the stored days and says HIGH makes the 30-day world PROPOSED", m["plan"]["status"] == NP.ST_PROPOSED)
m = with_patch({SC: {"scored_days": lambda *a, **k: []}}, lambda: decide(BASE))
check("mutant: scoring no stored days makes the complete world REFILL_FULL, so the PROPOSED check above needs the stored days", m["plan"]["status"] == NP.ST_REFILL_FULL)
real_scored = SC.scored_days


def forget_wrong(*a, **k):
    return [ST.ScoredDay(**{**x.__dict__, "go_wrong": False if x.go_wrong else x.go_wrong}) for x in real_scored(*a, **k)]


wrong_world = decide(BASE, edit=make_wrong)
check("the baseline: one wrong go makes the world REFILL_FULL", wrong_world["plan"]["status"] == NP.ST_REFILL_FULL)
m = with_patch({SC: {"scored_days": forget_wrong}}, lambda: decide(BASE, edit=make_wrong))
check("mutant: forgetting the wrong-go information makes that world PROPOSED, so the wrong-go check above needs it", m["plan"]["status"] == NP.ST_PROPOSED)


def not_connected(site, store, tz_name, hooks=None):
    co = real_build(site, store, tz_name, hooks)
    if co is not None and co.provider is not None:
        SC.install_trust_provider(None)
        co.provider = None
    return co


real_build = SC.build
m = with_patch({SC: {"build": not_connected}}, lambda: decide(BASE))
check("mutant: not connecting the provider to the engine makes the complete world REFILL_FULL, so the PROPOSED check above needs the connection", m["plan"]["status"] == NP.ST_REFILL_FULL)


def payload_for_other_cycle():
    with Switches(True), tempfile.TemporaryDirectory() as d:
        st_ = make_store(Path(d))
        shutil.copyfile(BASE, st_.root / S.SOLAR_RECORD_FILE)
        co = SC.build(SimpleNamespace(profile=PROFILE), st_, TZ, SC.Hooks(decision_extras=lambda i, dd: CLEAR_DAY))
        try:
            co.capture(INPUTS)
            return co.plan_payload(sc.run_cycle(fx.cf.cycle_inputs(synthetic_recorded=True)))
        finally:
            co.close()


check("the baseline: the envelope of another cycle never carries this cycle's plan", payload_for_other_cycle() == ("NO_PLAN", {"advice_only": True}))
m = with_patch({SC.Coordination: {"plan_for": lambda self, env: self.capture.last_plan}}, payload_for_other_cycle)
check("mutant: a plan_for that does not compare the cycle time shows a plan on the wrong envelope, so the check above needs it", m[0] == "PROPOSED" and "plan" in m[1])
check("the switches and the engine are back to their defaults", SC.flags() == {"record": False, "plan": False, "strict_trust": False} and sc.STRICT_TRUST_PROVIDER is None
      and sc.STRICT_NIGHT_ADVICE_DEFAULT is False and SC.scored_days is real_scored and SC.build is real_build)

# ---------------------------------------------------------------------------------------------------------------------
section("[5] round 3 review: the day judged is the day the plan spends, and every source must be fresh")
NOW15 = NOW - timedelta(hours=6)                                              # 15:00 local on 20 August
INPUTS15 = fx.sunny_inputs(now=NOW15)


def weather(clear_days):
    return SC.Hooks(decision_extras=lambda i_, d_: CLEAR_DAY if d_ in clear_days else {**CLEAR_DAY, "rain_or_heavy_cloud": True})


asked_days: list = []


def spying(clear_days):
    inner = weather(clear_days)
    return SC.Hooks(decision_extras=lambda i_, d_: (asked_days.append(d_), inner.decision_extras(i_, d_))[1])


r_a = decide(BASE, hooks=spying({TODAY}), inputs=INPUTS15)
p_a = r_a["plan"]
check("SC-1: at 15:00 with clear weather today and rain tomorrow the plan, which spends TOMORROW's sun, is REFILL_FULL at the slot's own target, and the weather was asked about tomorrow only",
      p_a["status"] == NP.ST_REFILL_FULL and p_a["night_charge"]["plan_target_pct"] == 100.0 and r_a["verdict"].label == ST.NOT_HIGH and ST.CRITERIA[4] in r_a["verdict"].failed
      and set(asked_days) == {TOMORROW}, f"{p_a['status']} {r_a['verdict'].failed} {set(asked_days)}")
r_b = decide(BASE, hooks=weather({TOMORROW}), inputs=INPUTS15)
check("SC-1: at 15:00 with rain today and clear weather tomorrow the plan is PROPOSED and below the slot's target (tomorrow's sun is what it spends)",
      r_b["plan"]["status"] == NP.ST_PROPOSED and r_b["plan"]["night_charge"]["plan_target_pct"] < r_b["plan"]["night_charge"]["slot_target_pct"] and r_b["verdict"].label == ST.HIGH,
      f"{r_b['plan']['status']} {r_b['verdict'].failed} {r_b['verdict'].not_proven}")
real_judged = sc._judged_day
sc._judged_day = lambda cw, tz: (NOW15 + timedelta(hours=4)).astimezone(ZONE).date()                         # mutant: now + 4 hours, as the round-3 builder did
try:
    m_a = decide(BASE, hooks=weather({TODAY}), inputs=INPUTS15)
finally:
    sc._judged_day = real_judged
check("mutant: a decision day taken from the clock (15:00 plus four hours is still today) makes the rainy tomorrow PROPOSED on today's sunshine, so the check above needs the window's own day",
      m_a["plan"]["status"] == NP.ST_PROPOSED and m_a["plan"]["solar"]["confidence"] == "HIGH", f"{m_a['plan']['status']}")
at_night = fx.sunny_inputs(now=NOW.replace(hour=1) + timedelta(days=1))                                       # 02:00 local on 21 August, inside the window
asked_days.clear()
r_n = decide(BASE, hooks=spying({TOMORROW}), inputs=at_night, day=TOMORROW)
check("SC-1: at 02:00 inside the charge window (it ends at 04:30 today) the day judged is that same day, 21 August, and only that day is asked about",
      set(asked_days) == {TOMORROW} and r_n["plan"] is not None and r_n["verdict"].label in (ST.HIGH, ST.NOT_HIGH), str(asked_days[-2:]))

OLD_B = "2030-08-15T05:00:00Z"
r_s = not_high("the second source stopped updating five days ago while the first is fresh (the review's probe: the whole verdict was HIGH)", why=ST.CRITERIA[4], edit=lambda db: [
    db.execute(f"UPDATE {t} SET issued_utc=? WHERE source=? AND target_day=? AND issued_utc>'2030-08-20'", (OLD_B, fx.SOURCE_B, TOMORROW.isoformat())) for t in ("forecast_issued", "forecast_issued_day")])
check("SC-2: the reason is the age of the forecast, not the sources: the decision day's forecast is read as old", "forecast 1" in (r_s["verdict"].criteria[ST.CRITERIA[4]]["detail"]) and "old" in r_s["verdict"].criteria[ST.CRITERIA[4]]["detail"],
      str(r_s["verdict"].criteria[ST.CRITERIA[4]]["detail"]))


def planning_only_decision(self, inputs, day, now):
    """The round-3 builder's rule: only the planning source's age is checked."""
    ages, kwh = [], []
    for s_ in self.fmap.sources:
        fc = SC._as_issued(self.store, s_.name, day, now)
        if fc is not None:
            kwh.append(fc["p50"])
            if s_.name == self.fmap.planning:
                ages.append((now - datetime.strptime(fc["issued"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)).total_seconds() / 3600.0)
    extra = self.hooks.decision_extras(inputs, day) or {}
    return ST.DecisionDay(season=ST.leaf_season_of(day), forecast_age_h=ages[0] if ages else None, sources_kwh=tuple(kwh),
                          rain_or_heavy_cloud=extra.get("rain_or_heavy_cloud"), shade_no_change=extra.get("shade_no_change"), path_coverage=extra.get("path_coverage"))


m_s = with_patch({SC.StoredTrust: {"decision": planning_only_decision}}, lambda: decide(BASE, edit=lambda db: [
    db.execute(f"UPDATE {t} SET issued_utc=? WHERE source=? AND target_day=? AND issued_utc>'2030-08-20'", (OLD_B, fx.SOURCE_B, TOMORROW.isoformat())) for t in ("forecast_issued", "forecast_issued_day")]))
check("mutant: checking only the planning source's age lets the stale second source vouch for the fresh one: HIGH and PROPOSED again, so the check above needs the oldest age",
      m_s["verdict"].label == ST.HIGH and m_s["plan"]["status"] == NP.ST_PROPOSED, f"{m_s['verdict'].label} {m_s['plan']['status']}")
check("the engine's hooks are back as they were", sc._judged_day is real_judged and sc.STRICT_TRUST_PROVIDER is None and SC.StoredTrust.decision is not planning_only_decision)
base_tmp.cleanup()

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
