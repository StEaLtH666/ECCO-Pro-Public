#!/usr/bin/env python3
"""The scoring block of the diagnostics download (WP6): the PV forecast against what the roof made, and the logged advice against the
level each night ended at, in the BUILT kit under the stand-in Home Assistant. SYNTHETIC data, fictional 2030, nothing live.

The wiring is APPLIED to this tree (coordinator.async_scoring_diagnostics, diagnostics.py, runtime/scoring_link.py; the vendor roots of
tools/build_ha_integration.py list intelligence.solar_input and intelligence.advice_vs_ran). The Ghost block is untouched; `scoring` is its
sibling at the top level of the download.

Scenarios: no cycle yet; a normal download (both sub-blocks, every figure recomputed independently from the synthetic recorder table, the
forecast sources labelled by position, nothing leaking); no forecast statistics; no advice logged; an advice log of another shape; a failure
inside the block, outside it, an import-time fault of the scoring code, a failure before the job is submitted; the time budget and the
one-job-at-a-time rule; computed on request only; the Ghost block and the rest of the download unchanged by it; nothing written; the
imports are lazy (static); the kit carries the new files; the documents say what the block is.
Plain script; exits 1 on any failure. No network.
"""

from __future__ import annotations

import ast
import asyncio
import importlib
import json
import re
import sys
import threading
import time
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
NOW = datetime(2030, 1, 15, 20, 5, tzinfo=UTC)
PREFIX = "ecco_intel_scoring_diag_"
CHG_ID, DIS_ID = H.eid("sensor", "total_battery_charge"), H.eid("sensor", "total_battery_discharge")
FORECAST_ID = "sensor.test_solar_forecast_today"          # the harness site file's forecast statistic (position label FORECAST_1)
FORECAST_KWH = 12.0
LATITUDE, LONGITUDE = 51.123456, -1.654321
root = H.mktemp(PREFIX)
b = H.build_kit(root / "kit")
if b.returncode != 0:
    print(b.stdout, b.stderr)
    sys.exit(1)
h = H.Harness(root / "kit")
C = h.contract
DIAG = importlib.import_module("custom_components.ecco_intelligence.diagnostics")
LINK = importlib.import_module("custom_components.ecco_intelligence.runtime.scoring_link")
COORD = importlib.import_module("custom_components.ecco_intelligence.coordinator")
VEN_SC = importlib.import_module("custom_components.ecco_intelligence._vendor.intelligence.scorecard")
VEN_SI = importlib.import_module("custom_components.ecco_intelligence._vendor.intelligence.solar_input")
VEN_AV = importlib.import_module("custom_components.ecco_intelligence._vendor.intelligence.advice_vs_ran")
KIT_PKG = root / "kit" / "custom_components" / "ecco_intelligence"


def statistics(now: datetime, days: int = 30, forecast: bool = True) -> tuple[dict, dict, dict]:
    """(recorder statistics, {hour start ts: (mean SOC, highest SOC)}, {local date: PV kWh}) of a synthetic house with a 20 kWh battery that charges to
    80 % in the cheap hours 01:00-04:59 and otherwise self-uses down to 25 %, ending at the last complete hour before `now`; with
    `forecast` the day-ahead forecast statistic holds FORECAST_KWH for every hour."""
    end = now.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    cap, eta, soc = 20.0, 0.96, 70.0
    cum = dict.fromkeys(("load", "pv", "imp", "exp", "chg", "dis"), 0.0)
    ids = {"load": H.SOURCE_ENTITIES["load_energy"], "pv": H.SOURCE_ENTITIES["pv_energy"], "imp": H.SOURCE_ENTITIES["imp_energy"],
           "exp": H.SOURCE_ENTITIES["exp_energy"], "chg": CHG_ID, "dis": DIS_ID}
    out: dict[str, list[dict]] = {v: [] for v in H.SOURCE_ENTITIES.values()}
    out.update({CHG_ID: [], DIS_ID: []})
    if forecast:
        out[FORECAST_ID] = []
    empty = {"mean": None, "min": None, "max": None, "state": None, "sum": None}
    soc_by_start: dict[int, tuple[float, float]] = {}
    pv_by_day: dict[date, float] = {}
    for k in range(days * 24, 0, -1):
        start = end - timedelta(hours=k)
        hr = start.hour
        load = 0.4 + (0.9 if 17 <= hr <= 21 else 0.0) + 0.05 * ((start.day * 7 + hr) % 5)
        pv = max(0.0, 1.6 - abs(hr - 12) * 0.3) if 8 <= hr <= 16 else 0.0
        stored = soc / 100.0 * cap
        chg = dis = 0.0
        if 1 <= hr < 5 and soc < 80.0:
            chg = min(3.0, (0.8 * cap - stored) / eta)
        elif pv > load:
            chg = min(pv - load, (cap - stored) / eta)
        else:
            dis = min(load - pv, max(0.0, stored - 0.25 * cap) * eta)
        new = stored + chg * eta - dis / eta
        grid = load + chg - pv - dis
        imp, exp = max(0.0, grid), max(0.0, -grid)
        soc_end = new / cap * 100.0
        soc_mean = (soc + soc_end) / 2.0
        soc_lo, soc_hi = min(soc, soc_end), max(soc, soc_end)             # the hour's minimum and maximum, as the recorder keeps them
        soc = soc_end
        for f, v in zip(("load", "pv", "imp", "exp", "chg", "dis"), (load, pv, imp, exp, chg, dis)):
            cum[f] += v
        ts = start.timestamp()
        soc_by_start[int(ts)] = (soc_mean, soc_hi)
        pv_by_day[start.date()] = pv_by_day.get(start.date(), 0.0) + pv
        rows = {ids[f]: {"state": round(cum[f], 4)} for f in cum}
        rows.update({H.SOURCE_ENTITIES["load_power"]: {"mean": load * 1000, "min": load * 900, "max": load * 1100},
                     H.SOURCE_ENTITIES["pv_power"]: {"mean": pv * 1000, "min": 0.0, "max": pv * 1200},
                     H.SOURCE_ENTITIES["batt_power"]: {"mean": (dis - chg) * 1000, "min": -3000.0, "max": 3000.0},
                     H.SOURCE_ENTITIES["soc"]: {"mean": soc_mean, "min": soc_lo, "max": soc_hi}})
        if forecast:
            rows[FORECAST_ID] = {"state": FORECAST_KWH}
        for sid, r in rows.items():
            out[sid].append({**empty, "start": ts, **r})
    return out, soc_by_start, pv_by_day


def advice_payload(issued: datetime, target: float, status: str = "OK", window: tuple | None = None, reserve: float = 30.0) -> dict:
    w = window or (issued + timedelta(hours=2), issued + timedelta(hours=6))
    rec = {"kind": "charge_target", "status": status, "generated_at": issued.isoformat(),
           "valid_until": (issued + timedelta(minutes=10)).isoformat(), "reason_codes": []}
    unrec = {"advice": {"target_soc_pct": target, "effective_reserve_pct": reserve, "conservative_fallback": status != "OK",
                        "window": [w[0].isoformat(), w[1].isoformat()]}}
    return {"sensor.x": (status, rec, unrec)}


def log_advice(cfg_dir: Path, rows: list[tuple]) -> None:
    sc = VEN_SC.Scorecard(str(cfg_dir / "ecco" / "intelligence" / "state" / "scorecard.sqlite3"))
    try:
        for issued, target, status in rows:
            sc.record_advice(advice_payload(issued, target, status))
        check("the test's advice rows were written", sc.advice_write_failures == 0)
    finally:
        sc.db.close()


def nights(first_back: int, last_back: int, target: float, status: str = "OK") -> list[tuple]:
    """One charge-target advice per night, issued 23:00 the evening before, for the nights `first_back`..`last_back` days before now's
    date (window 01:00-05:00 UTC)."""
    out = []
    for back in range(first_back, last_back - 1, -1):
        day = datetime(NOW.year, NOW.month, NOW.day, tzinfo=UTC) - timedelta(days=back)
        out.append((day - timedelta(hours=1), target, status))
    return out


STATS, SOC_BY_START, PV_BY_DAY = statistics(NOW)
STATS_NOFC = statistics(NOW, forecast=False)[0]


class Scenario:
    def __init__(self, name: str, *, stats: dict | None = None, advice: list[tuple] | None = None, cycles: int = 3) -> None:
        self.cfg = root / name
        self.cfg.mkdir()
        self.hass = h.new_hass(self.cfg, NOW)
        self.hass.states.events = False
        H.write_site(self.cfg, self.profile())
        self.seed(NOW)
        h.recorder().statistics = stats if stats is not None else STATS
        self.entry = h.new_entry()
        h.setup(self.entry)
        self.c = h.coordinator(self.entry)
        self.c.grace_s = 120.0
        self.c.refresh_enabled = False
        if advice:
            log_advice(self.cfg, advice)
        for _ in range(cycles):
            h.set_now(h.now + timedelta(seconds=60))
            self.seed(h.now)
            h.tick(0, settle=20.0)

    @staticmethod
    def profile() -> dict:
        prof = H.site_profile(decisions=H.owner_decisions())
        ents = prof["sources"][0]["entities"]
        ents["chg_energy"], ents["dis_energy"] = {"id": CHG_ID}, {"id": DIS_ID}
        return prof

    def seed(self, now: datetime) -> None:
        H.seed_fresh_states(self.hass.states, now)
        self.hass.states.seed("event.test_your_import_rates", now.isoformat(), {}, changed_at=now - timedelta(minutes=5))

    def download(self) -> dict:
        return h.run(DIAG.async_get_config_entry_diagnostics(self.hass, self.entry), timeout=120.0)

    def close(self) -> None:
        h.unload(self.entry)


def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from ((f"{k}.{p}", x) for p, x in walk(v))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from ((f"[{i}].{p}", x) for p, x in walk(v))
    else:
        yield "", o


def size(o) -> int:
    return len(json.dumps(o, sort_keys=True, separators=(",", ":")).encode())


try:
    print("== no cycle yet: the block says so, the download is intact")
    cfg0 = root / "nocycle"
    cfg0.mkdir()
    hass0 = h.new_hass(cfg0, NOW)
    hass0.states.events = False
    H.write_site(cfg0, H.site_profile(decisions=H.owner_decisions()))
    H.seed_fresh_states(hass0.states, NOW)
    h.recorder().statistics = STATS
    e0 = h.new_entry()
    h.setup(e0)
    dl0 = h.run(DIAG.async_get_config_entry_diagnostics(hass0, e0), timeout=60.0)
    sc0 = dl0.get("scoring", {})
    check("before the first cycle: scoring UNAVAILABLE / NO_CYCLE_YET, no sub-block", sc0.get("status") == "UNAVAILABLE"
          and sc0.get("reason") == "NO_CYCLE_YET" and sc0.get("solar_input") is None and sc0.get("advice_vs_ran") is None, str(sc0))
    check("... the flags say read-only, controlled nothing, applies nothing", sc0.get("schema") == "ecco-intel-scoring-diagnostics/1"
          and sc0.get("read_only") is True and sc0.get("intelligence_controlled_nothing") is True and sc0.get("applies_nothing") is True)
    check("... and the rest of the download is there, the Ghost block too", dl0.get("loaded") is True and "self_test" in dl0
          and "counters" in dl0 and dl0.get("ghost", {}).get("reason") == "NO_CYCLE_YET")
    h.unload(e0)

    print("== S1 a normal download: forecasts, actuals, advice logged")
    adv = nights(9, 1, 80.0) + nights(3, 3, 55.0)
    s1 = Scenario("normal", advice=adv)
    check("non-vacuity: a cycle ran and published", s1.c.counters["runs_published"] >= 1, str(s1.c.counters))
    before_states = {e: (st.state, json.dumps(dict(st.attributes), sort_keys=True, default=str)) for e, st in s1.hass.states._states.items()}
    t0 = time.perf_counter()
    dl1 = s1.download()
    dl_s = time.perf_counter() - t0
    sc1 = dl1.get("scoring", {})
    check("the download has a scoring block: schema, read-only, controlled nothing, applies nothing, status OK, as of the cycle's time",
          sc1.get("schema") == "ecco-intel-scoring-diagnostics/1" and sc1.get("read_only") is True and sc1.get("status") == "OK"
          and sc1.get("intelligence_controlled_nothing") is True and sc1.get("applies_nothing") is True
          and sc1.get("as_of") == s1.c._ghost_job.now.isoformat(), str({k: v for k, v in sc1.items() if k not in ("solar_input", "advice_vs_ran")}))
    check("the top-level keys of the download are the coordinator's own plus ghost and scoring",
          set(dl1) == {"loaded"} | set(s1.c.diagnostics()) | {"ghost", "scoring"}, str(set(dl1) ^ ({"loaded"} | set(s1.c.diagnostics()) | {"ghost", "scoring"})))
    si = sc1["solar_input"]
    check("solar input: schema, OK, read-only, changes nothing, the PV skill gate stays HELD, curtailment is NOT known",
          si.get("schema") == VEN_SI.SCHEMA and si.get("status") == "OK" and si.get("read_only") is True and si.get("changes_nothing") is True
          and si.get("pv_skill_gate") == "HELD" and si.get("curtailment_known") is False and si.get("primary_input") == "SOLCAST_AUTO_DAMPENED",
          str({k: v for k, v in si.items() if k != "sources"}))
    check("the forecast source is labelled by POSITION, never by the site file's name", [s["source"] for s in si["sources"]] == ["FORECAST_1"]
          and "test_forecast_day" not in json.dumps(sc1) and FORECAST_ID not in json.dumps(sc1))
    src = si["sources"][0]
    asof_day = date(2030, 1, 15)
    check("the block is as of the local day of the cycle and scores the 14 days before it", si["asof"] == asof_day.isoformat()
          and [r["day"] for r in src["days"]] == [(asof_day - timedelta(days=k)).isoformat() for k in range(14, 0, -1)] and src["summary"]["window_days"] == 14,
          str([r["day"] for r in src["days"]][:3]))
    exp_actual = {d: round(v, 2) for d, v in PV_BY_DAY.items()}
    rows_ok = all(r["scored"] and r["forecast_kwh"] == FORECAST_KWH and abs(r["actual_kwh"] - exp_actual[date.fromisoformat(r["day"])]) <= 0.02
                  and abs(r["error_kwh"] - (r["actual_kwh"] - FORECAST_KWH)) <= 0.011 and r["curtailed"] is False for r in src["days"])
    check("every day's actual is the synthetic table's PV (8.4 kWh), the forecast is the table's, the error is actual minus forecast", rows_ok,
          str(src["days"][0]))
    ratio_exp = round(exp_actual[asof_day - timedelta(days=1)] / FORECAST_KWH, 3)
    sm = src["summary"]
    check("summary recomputed independently: 14 used days, bias -3.6, MAE 3.6, MAPE 30 percent, nothing held, 14 over-forecast days, median ratio 0.7",
          sm["n_used"] == 14 and sm["n_curtailed"] == 0 and abs(sm["bias_kwh"] + 3.6) <= 0.02 and abs(sm["mae_kwh"] - 3.6) <= 0.02
          and abs(sm["mape_pct"] - 30.0) <= 0.2 and sm["held_share"] == 0.0 and sm["over_forecast_days"] == 14 and sm["under_forecast_days"] == 0
          and abs(sm["median_ratio"] - ratio_exp) <= 0.002 and abs(ratio_exp - 0.7) <= 0.002, str(sm))
    dp = src["dampening"]
    check("the factor in use is the model's ratio (the PvModel over the same history), capped at 1.00, and it matches the scored median",
          dp["state"] == "OVER_FORECASTING" and dp["factor_in_use"] == 0.7 and abs(dp["model_ratio"] - 0.7) <= 0.002 and dp["model_pairs"] == 7
          and dp["model_matches_scored"] is True and dp["boost_withheld"] is False and dp["primary_input"] == "SOLCAST_AUTO_DAMPENED", str(dp))
    check("the shade model's season call is not available here: the season check is NOT_ASSESSED and changes no factor",
          src["season_check"]["state"] == "NOT_ASSESSED" and src["season_check"]["changes_factor"] is False and src["season_check"]["shade_call"] is None)
    av = sc1["advice_vs_ran"]
    check("advice versus ran: schema, OK, read-only, controlled nothing, nine nights",
          av.get("schema") == VEN_AV.SCHEMA and av.get("status") == "OK" and av.get("read_only") is True
          and av.get("intelligence_controlled_nothing") is True and len(av["nights"]) == 9 and av["summary"]["nights"] == 9,
          str({k: v for k, v in av.items() if k != "nights"}))
    first_night = datetime(2030, 1, 6, tzinfo=UTC)
    exp_nights = [(first_night + timedelta(days=k)).date().isoformat() for k in range(9)]
    check("the nights are the nine local dates the advice log's windows open on, oldest first", [n["night"] for n in av["nights"]] == exp_nights,
          str([n["night"] for n in av["nights"]]))

    def soc_expect(t: datetime) -> tuple[float, float]:
        return SOC_BY_START[int(t.timestamp()) - int(t.timestamp()) % 3600]
    ends_ok, starts_ok = [], []
    for n in av["nights"]:
        d = datetime.fromisoformat(n["night"]).replace(tzinfo=UTC)
        starts_ok.append(abs(n["start_soc_pct"] - round(soc_expect(d + timedelta(hours=1))[0], 1)) <= 0.11)        # the mean of the opening hour
        ends_ok.append(abs(n["end_soc_pct"] - round(soc_expect(d + timedelta(hours=4))[1], 1)) <= 0.11)           # the highest SOC of the last hour inside
    check("every night's start is the mean SOC of the hour the window opened in and its end the highest SOC of the last hour inside it "
          "(01:00-05:00: the 04:00 hour), recomputed from the synthetic table", all(starts_ok) and all(ends_ok), str(av["nights"][0]))
    by_night = {n["night"]: n for n in av["nights"]}
    n55 = by_night["2030-01-12"]
    check("the night with two advice rows issued at the same minute uses the one logged LAST (55 percent; the id text advice_log:N is ordered as a number)",
          n55["advice_target_pct"] == 55.0 and n55["advice_rows"] == 2, str(n55))
    check("... that night's battery ended about 25 points above the advice (ENDED_ABOVE_ADVICE), the others reached the 80 percent advice",
          n55["reach_verdict"] == "ENDED_ABOVE_ADVICE" and abs(n55["delta_end_pct"] - (n55["end_soc_pct"] - 55.0)) <= 0.11
          and sum(1 for n in av["nights"] if n["advice_target_pct"] == 80.0 and n["reach_verdict"] == "ADVICE_REACHED") == 8,
          str([(n["night"], n["advice_target_pct"], n["end_soc_pct"], n["reach_verdict"]) for n in av["nights"]]))
    check("the target that ran is not known for a past night: TARGET_UNKNOWN, basis UNKNOWN, never guessed",
          all(n["target_verdict"] == "TARGET_UNKNOWN" and n["ran_target_pct"] is None and n["target_basis"] == "UNKNOWN" for n in av["nights"]))
    check("tonight's open window (the engine's own advice for the coming night) is not listed: only finished nights are",
          all(n["night"] <= "2030-01-14" for n in av["nights"]))
    check(f"both sub-blocks are bounded ({size(si)} and {size(av)} bytes)", size(si) <= VEN_SI.MAX_BYTES and size(av) <= VEN_AV.MAX_BYTES)
    check("the Ghost block is still there and unchanged in kind (schema, status OK)", dl1["ghost"].get("schema") == "ecco-intel-ghost-diagnostics/1"
          and dl1["ghost"].get("status") in ("OK", "UNAVAILABLE"))
    after_states = {e: (st.state, json.dumps(dict(st.attributes), sort_keys=True, default=str)) for e, st in s1.hass.states._states.items()}
    check("the download changed no state and no attribute in the state machine", before_states == after_states)
    check("nothing was written and no stand-in rule was broken (no service call, no state or bus write, no recorder write)",
          not s1.hass.violations and not s1.hass.write_attempts, str(s1.hass.violations[:2]) + str(s1.hass.write_attempts[:2]))
    check("the eleven contract entities are exactly the integration's (no twelfth entity)",
          sorted(e for e in s1.hass.states._states if e.startswith(("sensor.ecco_intel", "binary_sensor.ecco_intel")))
          == sorted(C.ENTITY_IDS[k] for k in C.INTEGRATION_ENTITY_KEYS) and len(C.INTEGRATION_ENTITY_KEYS) == 11)
    print(f"  INFO  the whole download with both blocks took {dl_s:.2f} s; scoring block {size(sc1)} bytes")

    print("== S1c redaction: nothing from the site, the entities or the advice reaches the block")
    text = json.dumps(sc1)
    ents = set(re.findall(r"\b(?:sensor|binary_sensor|input_number|input_boolean|event|number|switch|select)\.[a-z0-9_]+", text))
    check("no entity id appears in the block", not ents, str(sorted(ents)[:3]))
    site_ids = set(H.SOURCE_ENTITIES.values()) | {CHG_ID, DIS_ID, "sensor.x", FORECAST_ID}
    check("none of the site's statistic ids, the test slug, the test advice entity or an advice id appears",
          not any(i in text for i in site_ids) and "test_dongle" not in text and "advice_log" not in text and "test_forecast" not in text, "")
    check("no coordinates, time zone name or other site setting", str(LATITUDE)[:6] not in text and str(abs(LONGITUDE))[:6] not in text
          and "Europe/London" not in text and "config_hash" not in text and "git_sha" not in text)
    leaves = [x for _p, x in walk(sc1) if isinstance(x, str)]
    ok_re = re.compile(r"^[A-Za-z0-9 _:.,;()/+%'=<>&\-]+$")
    check("every string in the block is plain constant text, a label or a date / time (a fixed character set, nothing free-form)",
          all(ok_re.match(x) for x in leaves), str([x for x in leaves if not ok_re.match(x)][:3]))
    check("no non-finite number in the block (it is JSON-safe)", json.dumps(sc1, allow_nan=False) != "")

    print("== S1d the text renderers read this very block")
    r1, r2 = VEN_SI.render_text(si), VEN_AV.render_text(av)
    check("the solar input report names the gate, the label, the factor and that curtailment is not known",
          "PV skill gate HELD" in r1 and "FORECAST_1" in r1 and "factor in use 0.7" in r1 and "curtailment is NOT known" in r1, r1[:300])
    check("the advice-versus-ran report names the nights and the verdicts", "SHADOW" in r2 and "2030-01-12" in r2 and "ENDED_ABOVE_ADVICE" in r2, r2[:300])

    print("== S1e the block is the same twice, and the Ghost block does not change with it")
    dl1b = s1.download()
    check("a second download gives the same scoring block (deterministic, nothing consumed)", dl1b["scoring"] == sc1)
    s1.close()

    print("== S2 no forecast statistics: the solar sub-block says so, the advice sub-block is unaffected")
    s2 = Scenario("noforecast", stats=STATS_NOFC, advice=nights(9, 1, 80.0))
    d2 = s2.download()["scoring"]
    check("the solar input is NO_DATA / NO_FORECAST_SOURCE with no source", d2["solar_input"]["status"] == "NO_DATA"
          and d2["solar_input"]["reason"] == "NO_FORECAST_SOURCE" and d2["solar_input"]["sources"] == [], str(d2["solar_input"]))
    check("... the block itself is OK and the advice sub-block is a normal one", d2["status"] == "OK" and d2["advice_vs_ran"]["status"] == "OK"
          and len(d2["advice_vs_ran"]["nights"]) == 9)
    s2.close()

    print("== S3 no advice logged by the test: the engine's own rows are for the coming night only")
    s3 = Scenario("noadvice")
    d3 = s3.download()["scoring"]
    check("the advice sub-block lists no finished night (NO_DATA with a constant reason), the solar sub-block is a normal one",
          d3["advice_vs_ran"]["status"] == "NO_DATA" and d3["advice_vs_ran"]["reason"] in ("NO_ADVICE_LOGGED", "NO_RAN_RECORDS")
          and d3["advice_vs_ran"]["nights"] == [] and d3["solar_input"]["status"] == "OK", str(d3["advice_vs_ran"]))
    s3.close()

    print("== S4 an advice_log table of another shape: the sub-block says so, nothing raised")
    s4 = Scenario("oddtable", advice=nights(5, 1, 80.0))
    good4 = s4.download()
    dbp = s4.cfg / "ecco" / "intelligence" / "state" / "scorecard.sqlite3"
    import sqlite3
    con = sqlite3.connect(str(dbp))
    con.execute("DROP TABLE advice_log")
    con.execute("CREATE TABLE advice_log (foo TEXT, bar INTEGER)")
    con.commit()
    con.close()
    odd4 = s4.download()
    check("non-vacuity: with the proper table the advice sub-block was a real comparison", good4["scoring"]["advice_vs_ran"]["status"] == "OK")
    check("with a table of another shape the advice sub-block is UNAVAILABLE / ADVICE_LOG_UNREADABLE (an unreadable log is not an empty one)",
          odd4["scoring"]["advice_vs_ran"]["status"] == "UNAVAILABLE" and odd4["scoring"]["advice_vs_ran"]["reason"] == "ADVICE_LOG_UNREADABLE"
          and odd4["scoring"]["advice_vs_ran"]["nights"] == [], str(odd4["scoring"]["advice_vs_ran"]))
    check("... the solar sub-block and the block's own status are unaffected", odd4["scoring"]["solar_input"] == good4["scoring"]["solar_input"]
          and odd4["scoring"]["status"] == "OK")
    check("... and every other part of the download except the two blocks that read the log is the same",
          {k: v for k, v in odd4.items() if k not in ("ghost", "scoring")} == {k: v for k, v in good4.items() if k not in ("ghost", "scoring")})
    s4.close()

    print("== S5 a failure inside the block, outside it, before the job is submitted")
    s5 = Scenario("failures", advice=nights(5, 1, 80.0))
    good5 = s5.download()
    keep = lambda d: {k: v for k, v in d.items() if k != "scoring"}  # noqa: E731
    real_inner = LINK._block

    def boom(job, store):
        raise RuntimeError("SECRET-123 sensor.test_secret_entity")
    LINK._block = boom
    try:
        bad5 = s5.download()
    finally:
        LINK._block = real_inner
    b5 = bad5["scoring"]
    check("a failure inside the block is ERROR / EXCEPTION with the exception class only, no sub-block, no figure",
          b5["status"] == "ERROR" and b5["reason"] == "EXCEPTION" and b5["error_type"] == "RuntimeError" and b5["solar_input"] is None
          and b5["advice_vs_ran"] is None, str(b5))
    check("the exception message appears nowhere in the download", "SECRET-123" not in json.dumps(bad5, default=str)
          and "test_secret_entity" not in json.dumps(bad5, default=str))
    check("every other part of the download is the same as without the failure (the Ghost block included)", keep(good5) == keep(bad5),
          str(set(keep(good5)) ^ set(keep(bad5))))
    check("the cycle's own state is untouched by the failure", s5.c.counters["exceptions"] == 0 and good5["self_test"] == bad5["self_test"])
    real_m = COORD.EccoIntelCoordinator.async_scoring_diagnostics

    async def raising(self):
        raise OSError("boom")
    COORD.EccoIntelCoordinator.async_scoring_diagnostics = raising
    try:
        bad5b = s5.download()
    finally:
        COORD.EccoIntelCoordinator.async_scoring_diagnostics = real_m
    check("even a failure outside the executor job gives a small block and an intact download",
          bad5b["scoring"]["status"] == "UNAVAILABLE" and bad5b["scoring"]["reason"] == "EXCEPTION" and bad5b["loaded"] is True
          and bad5b["scoring"]["solar_input"] is None and keep(bad5b) == keep(good5), str(bad5b["scoring"]))
    real_submit = COORD.EccoIntelCoordinator._submit

    def no_submit(self, *a, **k):
        raise RuntimeError("cannot submit sensor.test_secret_entity")
    COORD.EccoIntelCoordinator._submit = no_submit
    try:
        bad5c = s5.download()
    finally:
        COORD.EccoIntelCoordinator._submit = real_submit
    check("a failure before the job is submitted is caught in the coordinator: ERROR with the class only, the busy flag is not left set",
          bad5c["scoring"]["status"] == "ERROR" and bad5c["scoring"]["error_type"] == "RuntimeError"
          and "test_secret_entity" not in json.dumps(bad5c, default=str) and s5.c._scoring_busy is False, str(bad5c["scoring"]))
    check("the next download computes again", s5.download()["scoring"]["status"] == "OK")
    real_solar = LINK.solar_input.build_block

    def bad_build(*a, **k):
        raise ValueError("solar fault")
    LINK.solar_input.build_block = bad_build
    try:
        part = s5.download()["scoring"]
    finally:
        LINK.solar_input.build_block = real_solar
    check("a fault of the solar scoring alone is a small ERROR sub-block; the advice sub-block and the block stand",
          part["status"] == "OK" and part["solar_input"]["status"] == "ERROR" and part["solar_input"]["reason"] == "EXCEPTION"
          and part["advice_vs_ran"]["status"] == "OK" and "solar fault" not in json.dumps(part), str(part["solar_input"]))
    real_nights = LINK.advice_vs_ran.nights_from_advice

    def bad_nights(*a, **k):
        raise ValueError("advice fault")
    LINK.advice_vs_ran.nights_from_advice = bad_nights
    try:
        part2 = s5.download()["scoring"]
    finally:
        LINK.advice_vs_ran.nights_from_advice = real_nights
    check("a fault of the advice comparison alone is a small ERROR sub-block; the solar sub-block and the block stand",
          part2["status"] == "OK" and part2["advice_vs_ran"]["status"] == "ERROR" and part2["solar_input"]["status"] == "OK"
          and "advice fault" not in json.dumps(part2), str(part2["advice_vs_ran"]))
    s5.close()

    print("== S6 the time budget and one job at a time")
    s6 = Scenario("budget", advice=nights(5, 1, 80.0))
    real_blk, gate = LINK.scoring_block, threading.Event()

    def slow(job, store):
        gate.wait(10.0)
        return real_blk(job, store)
    LINK.scoring_block = slow
    real_budget = LINK.PROPOSED_SCORING_BUDGET_S
    LINK.PROPOSED_SCORING_BUDGET_S = 0.3
    try:
        t0 = time.perf_counter()
        a = s6.download()["scoring"]
        waited = time.perf_counter() - t0
        bb = s6.download()["scoring"]                       # the first thread is still running
        gate.set()
        h.run(asyncio.sleep(0.8))
        c = s6.download()["scoring"]
    finally:
        LINK.PROPOSED_SCORING_BUDGET_S = real_budget
        LINK.scoring_block = real_blk
        gate.set()
    check("a job that outlives the budget gives TIME_BUDGET after about the budget, not after the job", a["reason"] == "TIME_BUDGET"
          and a["status"] == "UNAVAILABLE" and waited < 5.0, f"{a} {waited:.2f}")
    check("a request while the job still runs gets BUSY (one at a time)", bb["status"] == "UNAVAILABLE" and bb["reason"] == "BUSY", str(bb))
    check("once the thread has ended the next download computes again", c["status"] == "OK", str(c)[:200])
    s6.close()

    print("== S7 computed on request only: the cycle is the same with or without a download")
    calls: list[int] = []
    real_blk2 = LINK.scoring_block

    def counting(job, store):
        calls.append(1)
        return real_blk2(job, store)
    LINK.scoring_block = counting
    try:
        s7 = Scenario("ondemand", advice=nights(5, 1, 80.0))
        cycles_calls = len(calls)
        counters_before = dict(s7.c.counters)
        s7.download()
        s7.download()
    finally:
        LINK.scoring_block = real_blk2
    check("the scoring code did not run in any cycle (no call during setup and the three cycles), once per download afterwards",
          cycles_calls == 0 and len(calls) == 2, f"{cycles_calls} {len(calls)}")
    check("downloads started no cycle and changed no counter", dict(s7.c.counters) == counters_before)
    s7.close()

    print("== S8 an import-time fault of the scoring code only affects the download")
    s8 = Scenario("importfault", advice=nights(5, 1, 80.0))
    good8 = s8.download()
    RT = importlib.import_module("custom_components.ecco_intelligence.runtime")
    MISSING = object()
    modname, attr = "custom_components.ecco_intelligence.runtime.scoring_link", "scoring_link"
    saved_mod, saved_attr = sys.modules.get(modname, MISSING), getattr(RT, attr, MISSING)
    sys.modules[modname] = None
    if saved_attr is not MISSING:
        delattr(RT, attr)
    try:
        bad8 = s8.download()
    finally:
        if saved_mod is MISSING:
            sys.modules.pop(modname, None)
        else:
            sys.modules[modname] = saved_mod
        if saved_attr is not MISSING:
            setattr(RT, attr, saved_attr)
    b8 = bad8.get("scoring", {})
    check("runtime/scoring_link cannot be imported: the download still comes, the block is a small block with a class name only",
          bad8.get("loaded") is True and b8.get("status") in ("ERROR", "UNAVAILABLE") and b8.get("solar_input") is None
          and b8.get("reason") in ("IMPORT_FAULT", "EXCEPTION") and (b8.get("error_type") in (None, "ImportError", "ModuleNotFoundError")), str(b8))
    check("... and every other part of the download is the same as without the fault", keep(bad8) == keep(good8), str(set(keep(bad8)) ^ set(keep(good8))))
    check("... and the cycle's own state is untouched", s8.c.counters["exceptions"] == 0 and s8.c._scoring_busy is False)
    check("once the import works again the next download computes the block", s8.download()["scoring"]["status"] == "OK")
    fb = COORD._scoring_fallback("IMPORT_FAULT", "ImportError")
    ref = LINK.error_block(ImportError("x"))
    check("the hand-built fallback block (made without importing any scoring code) has the same schema, flags and keys as the real small block",
          fb["schema"] == ref["schema"] == "ecco-intel-scoring-diagnostics/1" and fb["status"] == ref["status"] == "ERROR"
          and all(fb[k] == ref[k] for k in ("read_only", "intelligence_controlled_nothing", "applies_nothing", "solar_input", "advice_vs_ran"))
          and set(fb) == set(ref) and fb["reason"] in LINK.REASONS and fb["error_type"] == "ImportError", f"{fb} {ref}")
    check("a hostile class name in the fallback is shown as UNKNOWN", COORD._scoring_fallback("IMPORT_FAULT", "sensor.x y")["error_type"] == "UNKNOWN")
    check("the reason words are constants", set(LINK.REASONS) == {"NO_CYCLE_YET", "NO_STATISTICS_READ", "BUSY", "TIME_BUDGET", "ADVICE_LOG_UNREADABLE",
                                                                  "IMPORT_FAULT", "EXCEPTION"} and LINK.unavailable("made up")["reason"] == "EXCEPTION")
    s8.close()

    print("== S9 a closed coordinator and a cycle that published nothing")
    s9 = Scenario("closed", advice=nights(5, 1, 80.0), cycles=0)
    s9.c._run_cycle = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("synthetic engine failure"))
    for _ in range(3):
        h.set_now(h.now + timedelta(seconds=60))
        s9.seed(h.now)
        h.tick(0, settle=20.0)
    check("a cycle whose engine failed leaves no job: the block says NO_CYCLE_YET", s9.c._ghost_job is None
          and s9.download()["scoring"].get("reason") == "NO_CYCLE_YET")
    s9.c._run_cycle = None
    s9.close()
    check("after unload the coordinator answers UNAVAILABLE and raises nothing",
          h.run(s9.c.async_scoring_diagnostics())["status"] == "UNAVAILABLE")

    print("== S10 the pure link on its own: no job, no statistics, hostile input")
    check("scoring_block(None, store) is NO_CYCLE_YET", LINK.scoring_block(None, None)["reason"] == "NO_CYCLE_YET")
    s10 = Scenario("pure", advice=nights(5, 1, 80.0))
    import dataclasses
    jobx = dataclasses.replace(s10.c._ghost_job, statistics=s10.c._hist["stats"])
    ok10 = LINK.scoring_block(jobx, s10.c.store)
    check("the link called directly gives the block of the download", ok10["status"] == "OK" and ok10["solar_input"]["status"] == "OK")
    nostats = LINK.scoring_block(dataclasses.replace(s10.c._ghost_job, statistics=None), s10.c.store)
    check("a job without statistics is UNAVAILABLE / NO_STATISTICS_READ", nostats["reason"] in ("NO_STATISTICS_READ", "EXCEPTION"), str(nostats))
    check("a store that cannot be read at all is an unreadable log, not a crash", LINK.scoring_block(jobx, object())["advice_vs_ran"]["reason"] == "ADVICE_LOG_UNREADABLE")
    s10.close()

    print("== S11 the wiring is lazy and the kit carries the new files (static)")
    pkg = H.REPO / "custom_components" / "ecco_intelligence"

    def import_names(path: Path) -> tuple[list[str], list[str]]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        top, deep = [], []

        def walk_ast(node, in_func: bool) -> None:
            for ch in ast.iter_child_nodes(node):
                now_in = in_func or isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
                if isinstance(ch, ast.Import):
                    (deep if in_func else top).extend(f":{a.name}" for a in ch.names)
                elif isinstance(ch, ast.ImportFrom):
                    (deep if in_func else top).extend(f"{'.' * ch.level}{ch.module or ''}:{a.name}" for a in ch.names)
                walk_ast(ch, now_in)
        walk_ast(tree, False)
        return top, deep
    words = ("scoring_link", "solar_input", "advice_vs_ran")
    for fn in ("coordinator.py", "diagnostics.py"):
        top, deep = import_names(pkg / fn)
        check(f"{fn}: no import-time import of scoring_link, solar_input or advice_vs_ran", not [x for x in top if any(w in x for w in words)], str(top))
    c_top, c_deep = import_names(pkg / "coordinator.py")
    d_top, d_deep = import_names(pkg / "diagnostics.py")
    check("non-vacuity: the coordinator and the diagnostics import scoring_link lazily, inside a function",
          any("scoring_link" in x for x in c_deep) and any("scoring_link" in x for x in d_deep), str(c_deep) + str(d_deep))
    link_top, _ = import_names(pkg / "runtime" / "scoring_link.py")
    check("the link imports the scoring modules and the engine link at module level, and no Home Assistant module",
          any("solar_input" in x for x in link_top) and any("advice_vs_ran" in x for x in link_top)
          and not [x for x in link_top if "homeassistant" in x], str(link_top))
    for rel in ("runtime/scoring_link.py", "_vendor/intelligence/solar_input.py", "_vendor/intelligence/advice_vs_ran.py"):
        check(f"the kit carries {rel}", (KIT_PKG / rel).is_file())
    link_text = (pkg / "runtime" / "scoring_link.py").read_text(encoding="utf-8")
    check("the link has no control vocabulary, no write, no clock read and is plain ASCII",
          not any(w in link_text.lower() for w in ("write_register", "call_service", "async_set", "mqtt", "modbus", "datetime.now", "utcnow", "time.time", "open("))
          and all(ord(c) < 128 for c in link_text))

    print("== S12 the documents say what the block is")

    def doc(rel: str) -> str:
        return " ".join((H.REPO / rel).read_text(encoding="utf-8").split())
    for rel in ("intelligence/README.md", "docs/intelligence/INTELLIGENCE_HA_RUNTIME.md"):
        t = doc(rel)
        miss = [w for w in ("`scoring`", "scoring_link", "FORECAST_1", "curtailment", "TARGET_UNKNOWN", "before sharing") if w not in t]
        check(f"{rel} describes the scoring block (the key, the link, the position labels, curtailment, the unknown target, the sharing warning)", not miss, str(miss))
    t = (pkg / "diagnostics.py").read_text(encoding="utf-8")
    check("diagnostics.py describes the scoring block and the sharing warning", "`scoring` block" in t and "before sharing" in t)
finally:
    h.loop.close()
    H.rmtree_own(root, PREFIX)

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED in the scoring diagnostics suite:")
    for f_ in FAILURES:
        print("  -", f_)
    sys.exit(1)
print("all scoring diagnostics checks passed")
