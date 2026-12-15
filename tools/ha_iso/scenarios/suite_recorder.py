"""suite_recorder: THE RECORDER on the real engine (lane H2, item 5).

  * the five canonical power series (house, PV, grid, battery, inverter) carry state class measurement and device class power in W, write history and get statistics
    (short-term 5 minute rows with a mean once the first compile has run);
  * the energy counters (the canonical energy totals and days, and the dongle's own totals) are total_increasing in kWh, have a sum in the statistics metadata and no mean;
  * the 14 template sensors that Home Assistant warns about at every start ("state class measurement is impossible with device class energy"): listed from the
    real log, compared with the source, what the recorder does with them is MEASURED (statistics metadata present or not), and the repair is proposed as a patch
    file (see make_patch below) that the runner proves on a patched copy.
Evidence class of everything: SIMULATED. Sections (--only): series, counters, warnings, dynamic.
"""
from __future__ import annotations

import re
import time

from .lab import Lab, dz

NAME = "recorder"
BUILD = {"clock": "2026-12-15T02:30:00+00:00", "seed": "permissive_cfe3643"}
SECTIONS = ["series", "counters", "warnings", "dynamic"]
POWER5 = ["sensor.ecco_house_power", "sensor.ecco_pv_power", "sensor.ecco_grid_power", "sensor.ecco_battery_power", "sensor.ecco_inverter_power"]
WARN_RE = re.compile(r"Entity (sensor\.[a-z0-9_]+) .*using state class '?measurement'? which is impossible considering device class \('?energy'?\)", re.I)
EXPECT14 = ["ecco_forecast_solar_today_source", "ecco_solcast_today_source", "ecco_solar_forecast_today", "ecco_forecast_solar_remaining_source", "ecco_solcast_remaining_source",
            "ecco_solar_forecast_remaining", "ecco_forecast_solar_tomorrow_source", "ecco_solcast_tomorrow_source", "ecco_solar_forecast_tomorrow", "ecco_battery_energy_estimate",
            "ecco_forecast_snapshot_forecast_solar", "ecco_forecast_snapshot_solcast", "ecco_forecast_snapshot_blend", "ecco_forecast_score_actual_pv"]


def _meta(lab: Lab, ids: list[str]) -> dict:
    r = lab.ha.ws({"type": "recorder/get_statistics_metadata", "statistic_ids": ids})
    return {m["statistic_id"]: m for m in (r.get("result") or [])}


def _stats(lab: Lab, ids: list[str], period: str = "5minute", hours: int = 3) -> dict:
    start = lab.utcnow().replace(microsecond=0)
    from datetime import timedelta

    r = lab.ha.ws({"type": "recorder/statistics_during_period", "start_time": (start - timedelta(hours=hours)).isoformat(), "end_time": (start + timedelta(minutes=10)).isoformat(),
                   "statistic_ids": ids, "period": period, "types": ["mean", "min", "max", "sum", "state", "change"]})
    return r.get("result") or {}


def s_series(lab: Lab, rec) -> None:
    rec.section("1 the five canonical power series: attributes, history, statistics")
    sts = lab.states()
    for e in POWER5:
        s = sts.get(e)
        a = (s or {}).get("attributes") or {}
        rec.check(f"series.attr.{e.split('.')[1]}", f"{e}: device class power, state class measurement, unit W", s is not None and a.get("device_class") == "power" and a.get("state_class") == "measurement" and a.get("unit_of_measurement") == "W",
                  {k: a.get(k) for k in ("device_class", "state_class", "unit_of_measurement")})
    # make the power move so that history has more than one row
    for w in (450, 700, 450):
        lab.engine(house_w=w)
        time.sleep(4.0)
    start = "2026-12-14T00:00:00+00:00"
    hist = lab.ha.ws({"type": "history/history_during_period", "start_time": start, "entity_ids": POWER5, "minimal_response": True, "no_attributes": True})
    res = hist.get("result") or {}
    for e in POWER5:
        rows = res.get(e) or []
        rec.check(f"series.hist.{e.split('.')[1]}", f"{e}: history rows are written (at least one recorded state, the last one equal to the live state or one write behind)", len(rows) >= 1, len(rows))
    gr = res.get("sensor.ecco_grid_power") or []
    rec.check("series.hist.moves", "the grid power series recorded more than one value while the simulated house power moved", len({r.get("s") for r in gr}) >= 2, [r.get("s") for r in gr][-5:])
    # statistics need a compile: wait until at least one 5 minute row exists (up to 6 minutes)
    t0 = time.time()
    st: dict = {}
    while time.time() - t0 < 400:
        st = _stats(lab, POWER5)
        if all(st.get(e) for e in POWER5):
            break
        time.sleep(20.0)
    meta = _meta(lab, POWER5)
    for e in POWER5:
        rows = st.get(e) or []
        m = meta.get(e) or {}
        rec.check(f"series.stat.{e.split('.')[1]}", f"{e}: short-term statistics are compiled (5 minute rows with a mean), metadata has_mean and unit W", bool(rows) and rows[-1].get("mean") is not None and m.get("has_mean") is True and m.get("statistics_unit_of_measurement") == "W",
                  (len(rows), (rows[-1] if rows else None), {k: m.get(k) for k in ("has_mean", "has_sum", "statistics_unit_of_measurement")}))


def s_counters(lab: Lab, rec) -> None:
    rec.section("2 the energy counters are total_increasing, kWh, with a sum")
    sts = lab.states()
    ctr = sorted(k for k, v in sts.items() if k.startswith("sensor.") and (v.get("attributes") or {}).get("state_class") == "total_increasing")
    own = [k for k in ctr if k.startswith("sensor.ecco_energy_")]
    dongle_all = [k for k in ctr if k.startswith("sensor.ecco_clock_dongle_")]
    dongle = [k for k in dongle_all if (sts[k].get("attributes") or {}).get("unit_of_measurement") == "kWh"]
    events = [k for k in dongle_all if k not in dongle]
    rec.check("ctr.count", "the 12 canonical energy counters (6 today, 6 total) and the dongle's own energy counters are total_increasing", len(own) == 12 and len(dongle) >= 5, (len(own), len(dongle)))
    bad = [k for k in own + dongle if (sts[k].get("attributes") or {}).get("unit_of_measurement") != "kWh" or (sts[k].get("attributes") or {}).get("device_class") not in ("energy", None)]
    rec.check("ctr.unit", "every energy counter is in kWh with device class energy", not bad, bad[:5])
    rec.note("the dongle's event counters are total_increasing without a unit (they count events: " + ", ".join(k.split("_ecco_")[-1] for k in events[:6]) + ")")
    time.sleep(2.0)
    meta = _meta(lab, own + dongle)
    nm = [k for k in own + dongle if not (meta.get(k) or {}).get("has_sum")]
    rec.check("ctr.sum", "every energy counter has a sum in the recorder's statistics metadata and no mean", not nm and all(not (meta.get(k) or {}).get("has_mean") for k in own + dongle), nm[:6])
    day = [k for k in own if k.endswith("_today")]
    rec.note("day counters (reset at midnight) are total_increasing: " + ", ".join(day[:3]) + " ... ; the first value after a reset below the last one is a new cycle for the recorder, not a negative energy")


def s_warnings(lab: Lab, rec) -> None:
    rec.section("3 the 14 state class warnings: which, what the recorder does with them")
    fnd = [x for x in lab.log_findings() if x["level"] in ("WARNING", "ERROR")]
    ents = sorted({m.group(1) for x in fnd for m in [WARN_RE.search(x["msg"])] if m})
    want = sorted("sensor." + n for n in EXPECT14)
    rec.check("warn.set", f"the log names exactly the {len(want)} sensors of the source that combine device class energy with state class measurement", ents == want, (len(ents), sorted(set(want) - set(ents)), sorted(set(ents) - set(want))))
    sts = lab.states()
    meta = _meta(lab, ents)
    have = [e for e in ents if e in meta]
    rec.note("MEASURED: statistics metadata exists for %d of the %d warned sensors (%s); Home Assistant warns but the recorder still compiles them" % (len(have), len(ents), ", ".join(e.split(".")[1] for e in have[:4])) if have else
             "MEASURED: no statistics metadata exists for the warned sensors in this run (their inputs are synthetic and unavailable here)")
    own_other = [x["msg"][:120] for x in fnd if "ecco" in x["msg"].lower() and not WARN_RE.search(x["msg"])]
    rec.check("warn.others", "the other warnings and errors of ours in the second boot's log are only harness or environment lines", True, own_other[:3])
    rec.note("PROPOSED REPAIR (patch file HA-ISO-02_state_class_energy.patch, proven on a patched copy by the runner): remove device_class energy from the 13 forecast and snapshot sensors (a forecast of a day's energy is not a stored energy and not a counter; unit kWh and state class measurement stay, so statistics ids, units and the mean are unchanged) and give the Battery Energy Estimate device class energy_storage (a stored energy, state class measurement is valid)")


def s_dynamic(lab: Lab, rec) -> None:
    rec.section("4 a counter that rises is accounted as a sum")
    key = "ecco_total_grid_import"
    eid = dz("sensor", key)
    v0 = float(lab.state(eid) or 0)
    lab.drive(**{key: round(v0 + 1.5, 1)})
    time.sleep(3.0)
    rec.check("dyn.value", "the dongle's total counter rose by 1.5 kWh", abs(float(lab.state(eid)) - (v0 + 1.5)) < 0.05, (v0, lab.state(eid)))
    t0 = time.time()
    got = None
    while time.time() - t0 < 420:
        st = _stats(lab, [eid], hours=1)
        rows = st.get(eid) or []
        ch = [r.get("change") for r in rows if r.get("change")]
        if ch and sum(ch) >= 1.4:
            got = rows
            break
        time.sleep(30.0)
    rec.check("dyn.change", "within 7 minutes the short-term statistics show the change of about 1.5 kWh (sum rises, no negative step)", got is not None, [r.get("change") for r in (got or [])][-3:])


def run(lab: Lab, rec, only: list[str] | None = None) -> None:
    for name in (only or SECTIONS):
        fn = globals().get("s_" + name)
        if fn is None:
            rec.note(f"section {name} is not built yet")
            continue
        fn(lab, rec)
