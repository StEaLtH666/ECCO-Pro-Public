#!/usr/bin/env python3
"""The solar coordination in the coordinator: the BUILT kit under the stand-in Home Assistant, the real vendored engine, owner-record decisions
(synthetic test values). Every switch is OFF by default; this suite turns them on only inside a scenario and restores them.

  A  all three switches OFF (the default): no coordination object, no new entity, no new counter, no notebook file, no diagnostics block, no provider
  B  all three ON, with the optional forecast block: the plan source sensor exists and follows the envelope; the 5-minute record, the forecasts as issued
     and the would-have-dumped record are written in the slot cycle; the strict provider is connected and is removed on unload; every contract entity is
     byte-identical to A (nothing the coordination does can change a published value)
  C  as B, but the notebook step raises: isolated and counted, the published entities identical to A, the self-test untouched
  D  as B without the forecast block (absent means disabled) and with the pause helper turned on: no forecast is stored, the plan sensor says NO_PLAN
  E  as B with a refused forecast block: disabled by field path only, the rest of the coordination works
  H  as B but the forecast entities stopped refreshing ten days ago (their state still reads): nothing is stored as a forecast, the refusals are counted,
     the rest still works and every published entity is identical to A (round 3, review SC-3)
Plain script; exits 1 on any failure. Synthetic data only; no network.
"""

from __future__ import annotations

import importlib
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))

import _harness as H  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


UTC = timezone.utc
NOW = datetime(2030, 1, 15, 21, 25, tzinfo=UTC)          # the 21:30 slot is five minutes away (Europe/London is UTC in January)
PREFIX = "ecco_intel_solar_coord_"
root = H.mktemp(PREFIX)
kit = root / "kit"
b = H.build_kit(kit)
if b.returncode != 0:
    print(b.stdout, b.stderr)
    sys.exit(1)
h = H.Harness(kit)
PKG = "custom_components.ecco_intelligence"
STORE = importlib.import_module(f"{PKG}.runtime.store")
FEED = importlib.import_module(f"{PKG}.runtime.solar_feed")
PLAN = importlib.import_module(f"{PKG}.runtime.plan_link")
COORD = importlib.import_module(f"{PKG}.runtime.solar_coord")
V_SC = importlib.import_module(f"{PKG}._vendor.intelligence.shadow_cycle")
V_NP = importlib.import_module(f"{PKG}._vendor.intelligence.night_plan")
V_WD = importlib.import_module(f"{PKG}._vendor.intelligence.would_dump")
PLAN_ENTITY = "sensor.ecco_energy_plan_record"
BLOCK = {"sources": {"forecast_a": {"entity": "sensor.test_forecast_a", "attribute": "detailedForecast", "format": "solcast_periods"},
                     "forecast_b": {"entity": "sensor.test_forecast_b", "attribute": "wh_period", "format": "wh_period"}}}
TOMORROW = date(2030, 1, 16)


class Switches:
    def __init__(self, on: bool):
        self.on = on

    def __enter__(self):
        self.saved = (FEED.SOLAR_RECORD_ENABLED, PLAN.PLAN_ENABLED_DEFAULT, COORD.STRICT_TRUST_ENABLED_DEFAULT)
        FEED.SOLAR_RECORD_ENABLED = PLAN.PLAN_ENABLED_DEFAULT = COORD.STRICT_TRUST_ENABLED_DEFAULT = self.on

    def __exit__(self, *a):
        FEED.SOLAR_RECORD_ENABLED, PLAN.PLAN_ENABLED_DEFAULT, COORD.STRICT_TRUST_ENABLED_DEFAULT = self.saved


def seed_forecasts(states, now, age=timedelta(hours=1)):
    periods = [{"period_start": f"2030-01-16T{hh:02d}:{mm:02d}:00+00:00", "pv_estimate": 1.0, "pv_estimate10": 0.6, "pv_estimate90": 1.4} for hh in range(8, 16) for mm in (0, 30)]
    # the stand-in moves last_reported to NOW on a re-seed of an unchanged state (as Home Assistant does on a write), so the refresh time is given
    states.seed("sensor.test_forecast_a", "8.0", {"detailedForecast": periods}, changed_at=now - age, reported_at=now - age)
    states.seed("sensor.test_forecast_b", "7.5", {"wh_period": {f"2030-01-16T{hh:02d}:00:00+00:00": 900 for hh in range(8, 16)}}, changed_at=now - age, reported_at=now - age)


def run(name: str, *, on: bool, block=BLOCK, pause_at: int | None = None, patch=None, ticks: int = 12, forecast_age=timedelta(hours=1)):
    """One scenario: set up, run `ticks` minutes through the 21:30 slot, collect, unload. Returns a dict of what the checks need."""
    cfg = root / name
    cfg.mkdir()
    hass = h.new_hass(cfg, NOW)
    hass.states.events = False
    profile = H.site_profile(decisions=H.owner_decisions())
    if block is not None:
        profile["solar_forecast_hourly"] = block
    H.write_site(cfg, profile)
    H.seed_fresh_states(hass.states, NOW)
    seed_forecasts(hass.states, NOW, forecast_age)
    h.recorder().statistics = H.synthetic_statistics(NOW, days=30)
    entry = h.new_entry()
    out: dict = {"cfg": cfg}
    with Switches(on):
        h.setup(entry)
        c = h.coordinator(entry)
        c.grace_s = 120.0
        if patch is not None:
            patch(c)
        out["provider_after_setup"] = V_SC.STRICT_TRUST_PROVIDER
        plan_states = []
        for i in range(ticks):
            h.set_now(h.now + timedelta(seconds=60))
            H.seed_fresh_states(hass.states, h.now, pause="on" if (pause_at is not None and i >= pause_at) else "off")
            seed_forecasts(hass.states, h.now, forecast_age)
            h.tick(0, settle=20.0)
            st = hass.states._states.get(PLAN_ENTITY)
            plan_states.append(None if st is None else st.state)
        out["plan_states"] = plan_states
        out["plan_state"] = hass.states._states.get(PLAN_ENTITY)
        out["entities"] = {eid: (st.state, json.dumps(dict(st.attributes), sort_keys=True, default=str))
                           for eid, st in hass.states._states.items() if eid.startswith(("sensor.ecco_intel", "binary_sensor.ecco_intel"))}
        out["all_ids"] = sorted(hass.states._states)
        out["coord"] = c.coord
        out["counters"] = dict(c.counters)
        out["diag"] = c.diagnostics()
        out["selftest"] = dict(c.selftest.as_dict())
        out["failed"] = c.selftest.failed
        out["plan_entity_enabled"] = c.plan_entity_enabled
        out["provider_during"] = V_SC.STRICT_TRUST_PROVIDER
        out["coord_provider"] = None if c.coord is None else c.coord.provider
        h.unload(entry)
        out["provider_after_unload"] = V_SC.STRICT_TRUST_PROVIDER
    out["clean"] = not hass.violations and not hass.write_attempts
    out["violations"] = list(hass.violations) + [str(x) for x in hass.write_attempts]
    out["store"] = STORE.RuntimeStateStore(str(cfg))
    return out


try:
    print("== A: every switch OFF (the default)")
    A = run("a_off", on=False)
    check("A: no coordination, no plan entity, no new counter, no diagnostics block, no provider", A["coord"] is None and A["plan_entity_enabled"] is False
          and PLAN_ENTITY not in A["all_ids"] and "coord_steps" not in A["counters"] and "solar_coordination" not in A["diag"] and A["provider_during"] is None)
    check("A: the notebook file was never made, and nothing was written outside the scorecard's own state", not (A["cfg"] / "ecco" / "intelligence" / "state" / STORE.SOLAR_RECORD_FILE).exists())
    check("A: the cycle ran and published numbers (the checks below mean something)", A["failed"] is False and any(v[0] not in ("unknown", "unavailable", "None") for v in A["entities"].values())
          and len(A["entities"]) == 11, str(len(A["entities"])))
    check("A: no stand-in violation, no write attempt", A["clean"], str(A["violations"]))

    print("== B: every switch ON, with the forecast block")
    B = run("b_on", on=True)
    c = B["coord"]
    check("B: the coordination exists with all three parts, the capture is the cycle function, the provider is connected to the engine",
          c is not None and c.record and c.plan and c.strict and c.capture is not None and B["provider_during"] is c.provider and c.provider is not None
          and B["plan_entity_enabled"] is True)
    check("B: the strict provider is taken out of the engine when the entry is unloaded", B["provider_after_unload"] is None)
    check("B: every contract entity is byte-identical to A (nothing the coordination does can change a published value)", B["entities"] == A["entities"],
          str([k for k in A["entities"] if A["entities"][k] != B["entities"].get(k)][:3]))
    ps = B["plan_state"]
    plan = None if ps is None else ps.attributes.get("plan")
    check("B: the plan source sensor exists, its state is a plan status and its attributes say advice only", ps is not None and ps.state in ("NO_PLAN", "REFILL_FULL", "PROPOSED", "INVALID")
          and ps.attributes.get("advice_only") is True, str(ps and ps.state))
    check("B: after the cycles the plan is a real record that applies nothing, valid by the engine's own check, and the state is its status",
          isinstance(plan, dict) and V_NP.valid_plan(plan) and plan["applies_nothing"] is True and ps.state == plan["status"], str(B["plan_states"]))
    check("B: the plan sensor changed from NO_PLAN to the plan (it follows the published envelope)", B["plan_states"][0] in (None, "NO_PLAN") and B["plan_states"][-1] != "NO_PLAN"
          and B["counters"]["plan_entity_write_failures"] == 0, str(B["plan_states"]))
    st = B["store"]
    rows5 = st.solar_5min_rows(NOW - timedelta(hours=1), NOW + timedelta(hours=1))
    check("B: the 5-minute record holds the cycles' samples (solar, house, grid and battery level), every bucket with its own count, no held-back signal guessed",
          len(rows5) >= 2 and all(r["pv_n"] >= 1 and r["house_n"] >= 1 and r["soc_n"] >= 1 and r["held_known"] == 0 for r in rows5) and rows5[0]["soc_pct"] == 55.0, str(rows5[:1]))
    fa = st.forecast_issued_as_of("forecast_a", TOMORROW, NOW + timedelta(hours=1))
    fb = st.forecast_issued_as_of("forecast_b", TOMORROW, NOW + timedelta(hours=1))
    check("B: the 21:30 slot stored both forecasts as issued (8 whole winter hours each, not partial), with each entity's own refresh time (an hour earlier) as the issue time",
          fa is not None and len(fa) == 8 and fb is not None and len(fb) == 8 and fa[0]["issued_utc"] == "2030-01-15T20:30:00Z" and fb[0]["issued_utc"] == "2030-01-15T20:30:00Z"
          and not fa[0]["partial_day"]
          and abs(sum(r["kwh"] for r in fa) - 8.0) < 1e-6 and abs(sum(r["kwh"] for r in fb) - 7.2) < 1e-6, str(fa and fa[:1]))
    wrows = st.would_dump_rows(TOMORROW, TOMORROW + timedelta(days=1))
    check("B: the evening record for tomorrow's morning was made once: INPUTS_ONLY, the level from the sample, the reserve and capacity from the site, the live inputs missing",
          len(wrows) == 1 and wrows[0]["mode"] == V_WD.MODE_INPUTS_ONLY and wrows[0]["record"]["inputs"]["soc_pct"] == 55.0
          and wrows[0]["record"]["inputs"]["effective_reserve_pct"] is not None and wrows[0]["record"]["inputs"]["capacity_kwh"] is not None
          and "permitted_export_kw" in wrows[0]["record"]["missing_inputs"] and wrows[0]["record"]["applies_nothing"] is True, str(wrows[:1]))
    check("B: the diagnostics block holds counts and codes only: no entity id, no value, no path", "solar_coordination" in B["diag"]
          and "sensor." not in json.dumps(B["diag"]["solar_coordination"]) and str(B["cfg"]) not in json.dumps(B["diag"]["solar_coordination"])
          and B["diag"]["solar_coordination"]["forecast_sources"] == 2 and B["diag"]["solar_coordination"]["counters"]["samples"] >= 2, str(B["diag"]["solar_coordination"]))
    check("B: the counters show the steps and no failure", B["counters"]["coord_steps"] >= 2 and B["counters"]["coord_failures"] == 0 and B["counters"]["coord_timeouts"] == 0)
    check("B: the self-test is as in A (the coordination adds no check, no failure)", B["failed"] is False and sorted(B["selftest"]) == sorted(A["selftest"]), str(set(B["selftest"]) ^ set(A["selftest"])))
    check("B: no stand-in violation, no write attempt (the notebook is the store's own file, like the scorecard)", B["clean"], str(B["violations"]))

    print("== C: the notebook step raises")

    def boom(c_):
        def raiser(inp):
            raise RuntimeError("the notebook step failed")
        c_.coord.run_step = raiser
    C = run("c_boom", on=True, patch=boom)
    check("C: the failure is counted and nothing else changes: every contract entity equals A, the self-test is not failed", C["counters"]["coord_failures"] >= 1 and C["entities"] == A["entities"]
          and C["failed"] is False and C["clean"], str(C["counters"]))
    check("C: the failure text is not in any published state or attribute", "the notebook step failed" not in json.dumps(C["entities"]) and "the notebook step failed" not in json.dumps(C["diag"], default=str))

    print("== D: no forecast block (absent means disabled), the pause helper turned on")
    D = run("d_noblock", on=True, block=None, pause_at=7)
    check("D: the forecast part is disabled with no problem, the rest of the coordination works", D["coord"].forecast_map.enabled is False and D["coord"].forecast_map.problem is None
          and D["store"].forecast_issued_as_of("forecast_a", TOMORROW, NOW + timedelta(hours=1)) is None and len(D["store"].solar_5min_rows(NOW - timedelta(hours=1), NOW + timedelta(hours=1))) >= 1)
    check("D: while paused the envelope carries no number, so the plan sensor says NO_PLAN", D["plan_states"][-1] == "NO_PLAN" and D["plan_state"].state == "NO_PLAN" and "plan" not in D["plan_state"].attributes,
          str(D["plan_states"]))

    print("== E: a refused forecast block")
    E = run("e_badblock", on=True, block={"sources": {"forecast_a": {"entity": "sensor.test_forecast_a", "attribute": "detailedForecast", "format": "csv"}}})
    prob = E["coord"].forecast_map.problem
    check("E: the block is refused by field path only, nothing in the forecast part is stored, the samples still are",
          isinstance(prob, str) and "csv" not in prob and "sensor.test" not in prob and E["coord"].forecast_map.enabled is False
          and E["store"].forecast_issued_as_of("forecast_a", TOMORROW, NOW + timedelta(hours=1)) is None
          and len(E["store"].solar_5min_rows(NOW - timedelta(hours=1), NOW + timedelta(hours=1))) >= 1, str(prob))
    check("E: the problem text reaches the diagnostics but no entity id or site value does", E["diag"]["solar_coordination"]["forecast_block_problem"] == prob and "sensor.test" not in json.dumps(E["diag"]["solar_coordination"]))

    print("== H: the forecast entities stopped refreshing ten days ago")
    H_ = run("h_stale", on=True, forecast_age=timedelta(days=10))
    hc = H_["diag"]["solar_coordination"]["counters"]
    check("H: no forecast is stored from an entity whose last refresh is ten days old (its state still reads, so the old code stored it as new at 21:30), and the refusals are counted",
          H_["store"].forecast_issued_as_of("forecast_a", TOMORROW, NOW + timedelta(hours=1)) is None and H_["store"].forecast_issued_as_of("forecast_b", TOMORROW, NOW + timedelta(hours=1)) is None
          and hc["forecast_refusals"] >= 2 and hc["forecasts"] == 0, str(hc))
    check("H: the 5-minute record and the plan sensor still work, the published entities equal A, and nothing failed",
          len(H_["store"].solar_5min_rows(NOW - timedelta(hours=1), NOW + timedelta(hours=1))) >= 2 and H_["entities"] == A["entities"] and H_["counters"]["coord_failures"] == 0
          and H_["failed"] is False and H_["clean"], str(H_["counters"]))

    print("== F and G: mutants of the coordinator wiring")
    CM = importlib.import_module(f"{PKG}.coordinator")
    real_sync, real_nb = CM.EccoIntelCoordinator._plan_sync, CM.EccoIntelCoordinator._notebook_step

    async def skip_notebook(self, *a, **k):
        return None
    try:
        CM.EccoIntelCoordinator._plan_sync = lambda self, env: None
        F = run("f_no_plan_sync", on=True)
    finally:
        CM.EccoIntelCoordinator._plan_sync = real_sync
    check("F mutant: a coordinator that never tells the plan sensor leaves it at NO_PLAN for good, so the plan checks of B need the plan sync",
          set(F["plan_states"]) <= {"NO_PLAN", None} and B["plan_states"][-1] not in ("NO_PLAN", None), str((F["plan_states"][-3:], B["plan_states"][-3:])))
    try:
        CM.EccoIntelCoordinator._notebook_step = skip_notebook
        G = run("g_no_notebook", on=True)
    finally:
        CM.EccoIntelCoordinator._notebook_step = real_nb
    check("G mutant: a coordinator that skips the notebook step leaves the notebook empty, so the notebook checks of B need it",
          G["store"].solar_5min_rows(NOW - timedelta(hours=1), NOW + timedelta(hours=1)) == [] and G["store"].forecast_issued_as_of("forecast_a", TOMORROW, NOW + timedelta(hours=1)) is None
          and len(B["store"].solar_5min_rows(NOW - timedelta(hours=1), NOW + timedelta(hours=1))) >= 2)
    check("the coordinator class is back to its own methods", CM.EccoIntelCoordinator._plan_sync is real_sync and CM.EccoIntelCoordinator._notebook_step is real_nb)
finally:
    h.loop.close()
    H.rmtree_own(root, PREFIX)

check("the temporary directory is removed", not root.exists(), str(root))
print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the solar coordination L2 suite:")
    for f_ in FAILURES:
        print("  -", f_)
    sys.exit(1)
print("all solar coordination L2 checks passed")
