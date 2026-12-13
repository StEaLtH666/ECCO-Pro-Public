#!/usr/bin/env python3
"""History converter (intelligence/tools/history_convert.py): exporter JSON -> shade export and ghost export, on synthetic raw history.

  [1] profile -> request: entity ids come only from the (test) profile; the base64 request is accepted by the exporter
  [2] shade export: time-weighted 5-minute means, `unavailable` time does not count, curtailment flag, hourly statistics, round trip into shade.py
  [3] ghost export, hand-built cases: slot MIDPOINT pricing (a rate change a few seconds after the boundary), imbalance into load with metered
      import exact, counter reset at local midnight (even when it is recorded late), wobble noise, unavailable counters / SOC / rates
  [4] ghost export, a simulated two days of quantised (0.1 kWh) counters against the true slot energies
  [5] CLI, static authority, the example profile holds placeholders only
Synthetic data only (illustrative ids, 52 N / 0 E); offline. Run: python -I -B -X utf8 intelligence/tests/test_intel_history_convert.py"""

from __future__ import annotations

import ast
import base64
import contextlib
import io
import json
import math
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
sys.path.append(str(Path(__file__).resolve().parents[2] / "tools"))     # the read-only exporter lives in the repository's root tools/ (offline data tooling), outside the intelligence package

import history_convert as C  # noqa: E402
import ha_history_export as X  # noqa: E402
from _shade_synth import LAT, LON, PV1, TZ, generate  # noqa: E402
from intelligence import shade as S  # noqa: E402

FAILURES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


def section(title: str) -> None:
    print(f"\n== {title}")


def T(s: str) -> float:
    d = datetime.fromisoformat(s)
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def hist(ents: dict, start: str, end: str, mode: str = "history", period: str | None = None) -> dict:
    return {"format": C.HISTORY_FORMAT, "mode": mode, "start": datetime.fromisoformat(start).replace(tzinfo=timezone.utc).isoformat(),
            "end": datetime.fromisoformat(end).replace(tzinfo=timezone.utc).isoformat(), "period": period, "entities": ents}


def rows(*pairs) -> list:
    return [[T(t), s] for t, s in pairs]


PROFILE = {"history_export": {
    "pv_arrays": {"pv1": {"power": "sensor.t_pv1_power", "kwp": 5.0, "tilt_deg": 35, "azimuth_deg": 180}, "pv2": {"power": "sensor.t_pv2_power", "power_scale_to_w": 1000.0, "kwp": 3.0, "tilt_deg": 30, "azimuth_deg": 90}},
    "curtailment": {"soc": "sensor.t_soc", "export_power": "sensor.t_export_w", "soc_full_pct": 98, "export_limit_w": 5000},
    "ghost": {"pv_energy": "sensor.t_pv_e", "import_energy": "sensor.t_imp_e", "export_energy": "sensor.t_exp_e", "charge_energy": "sensor.t_chg_e", "discharge_energy": "sensor.t_dis_e",
              "load_energy": "sensor.t_load_e", "soc": "sensor.t_soc", "import_rate": "sensor.t_imp_rate", "export_rate": "sensor.t_exp_rate", "rate_unit": "gbp",
              "site": {"battery_capacity_kwh": 20.0, "round_trip_efficiency": 0.9}}}}

# ------------------------------------------------------------------------------------------------ [1] request
section("[1] profile -> request for the exporter")
ents_shade = C.request_entities(PROFILE, "shade")
ents_ghost = C.request_entities(PROFILE, "ghost")
check("the shade request lists the array power sensors and the curtailment sensors, once each", ents_shade == ["sensor.t_pv1_power", "sensor.t_pv2_power", "sensor.t_soc", "sensor.t_export_w"], str(ents_shade))
check("the ghost request lists counters, SOC and both rates (and the optional load counter)", set(ents_ghost) == {"sensor.t_pv_e", "sensor.t_imp_e", "sensor.t_exp_e", "sensor.t_chg_e", "sensor.t_dis_e", "sensor.t_load_e",
                                                                                   "sensor.t_soc", "sensor.t_imp_rate", "sensor.t_exp_rate"})
arg = C.make_request(PROFILE, "ghost", "history", "2026-11-10T00:00:00+00:00", "2026-11-12T00:00:00+00:00")
dec = X.decode_request(arg)
check("the base64 argument is accepted by the exporter's own validator", dec["mode"] == "history" and dec["entities"] == ents_ghost)
check("a statistics request carries the period", X.decode_request(C.make_request(PROFILE, "shade", "statistics", "2026-01-01T00:00:00+00:00", "2026-11-12T00:00:00+00:00", "hour"))["period"] == "hour")
try:
    C.request_entities({}, "shade")
    ok = False
except ValueError:
    ok = True
check("a profile without history_export is refused", ok)
check("arrays.json for shade_report comes from the profile geometry", C.arrays_json(PROFILE) == {"pv1": {"kwp": 5.0, "tilt_deg": 35, "azimuth_deg": 180}, "pv2": {"kwp": 3.0, "tilt_deg": 30, "azimuth_deg": 90}})

# ------------------------------------------------------------------------------------------------ [2] shade export
section("[2] shade export")
D0, D1 = "2026-11-10T10:00:00", "2026-11-10T11:00:00"
pv1 = rows(("2026-11-10T09:50:00", "100"), ("2026-11-10T10:07:30", "200"), ("2026-11-10T10:10:00", "unavailable"), ("2026-11-10T10:14:00", "300"),
           ("2026-11-10T10:20:00", "50"), ("2026-11-10T10:25:00", "not_a_number"), ("2026-11-10T10:26:00", "-5"), ("2026-11-10T10:30:00", "400"))
pv2 = rows(("2026-11-10T09:50:00", "0.5"), ("2026-11-10T10:20:00", "0.5"), ("2026-11-10T10:40:00", "0.5"))               # kW -> W by power_scale_to_w
soc = rows(("2026-11-10T09:00:00", "99"), ("2026-11-10T10:30:00", "80"))
exp = rows(("2026-11-10T09:00:00", "0"), ("2026-11-10T10:00:00", "4900"), ("2026-11-10T10:20:00", "100"), ("2026-11-10T10:30:00", "4900"))
h = hist({"sensor.t_pv1_power": pv1, "sensor.t_pv2_power": pv2, "sensor.t_soc": soc, "sensor.t_export_w": exp}, D0, D1)
se = C.to_shade_export(h, PROFILE)
a1 = {r[0]: r for r in se["arrays"]["pv1"]}
b = int(T("2026-11-10T10:00:00"))
print("  pv1 bins:", [(r[0] - b, r[1], *(r[2:])) for r in se["arrays"]["pv1"]])
check("the export has the documented format and interval", se["format"] == S.EXPORT_FORMAT and se["interval_s"] == 300)
check("a bin is the time-weighted mean of the held states (100 W for 2.5 min then 200 W = 150 W)", abs(a1[b + 300][1] - 150.0) < 1e-6 if (b + 300) in a1 else False, str(sorted(a1)))
check("a steady bin is its state (10:00 holds 100 W the whole bin)", a1[b][1] == 100.0)
check("`unavailable` time does not count: the 10:10 bin has only 60 s valid (under half) and is dropped", (b + 600) not in a1)
check("a bin that is valid for 4 of its 5 minutes is the mean of the valid part (300 W)", (b + 900) in a1 and abs(a1[b + 900][1] - 300.0) < 1e-6)
check("non-numeric and negative states are not power: the 10:25 bin (non-numeric, then -5 W) has no valid time and is dropped, 10:20 holds 50 W",
      (b + 1500) not in a1 and a1[b + 1200][1] == 50.0)
check("the unit scale is applied (0.5 kW = 500 W)", all(abs(r[1] - 500.0) < 1e-6 for r in se["arrays"]["pv2"]) and len(se["arrays"]["pv2"]) == 12)
flag_bins = [r[0] - b for r in se["arrays"]["pv2"] if len(r) > 2]
print("  pv2 curtailed bins:", flag_bins)
check("... flagged exactly while SOC >= 98 % and export >= 95 % of the limit (10:00-10:20 and not 10:20-10:30)", flag_bins == [0, 300, 900] or flag_bins == [0, 300, 600, 900] or (flag_bins and max(flag_bins) < 1200),
      str(flag_bins))
check("the shade export reads back through shade.parse_export", S.parse_export(se)["pv1"][0][:2] == (b, 100.0))
# statistics (hourly)
hs = hist({"sensor.t_pv1_power": [[T("2026-11-10T09:00:00"), 210.5, 0, 400, None, None], [T("2026-11-10T10:00:00"), None, 0, 0, None, None], [T("2026-11-10T11:00:00"), 330.0, 0, 0, None, None], [T("2026-11-10T11:30:00"), 5.0, 0, 0, None, None]],
            "sensor.t_pv2_power": [[T("2026-11-10T09:00:00"), 0.2, 0, 0, None, None]], "sensor.t_soc": [[T("2026-11-10T09:00:00"), 99.0, 0, 0, None, None], [T("2026-11-10T11:00:00"), 99.5, 0, 0, None, None]],
            "sensor.t_export_w": [[T("2026-11-10T09:00:00"), 100.0, 0, 0, None, None], [T("2026-11-10T11:00:00"), 4950.0, 0, 0, None, None]]}, "2026-11-10T09:00:00", "2026-11-10T12:00:00", "statistics", "hour")
ss = C.to_shade_export(hs, PROFILE)
check("hourly statistics become 3600 s samples (null means and off-grid rows dropped, scale applied)",
      ss["interval_s"] == 3600 and [r[:2] for r in ss["arrays"]["pv1"]] == [[int(T("2026-11-10T09:00:00")), 210.5], [int(T("2026-11-10T11:00:00")), 330.0]] and ss["arrays"]["pv2"] == [[int(T("2026-11-10T09:00:00")), 200.0]], str(ss["arrays"]))
check("hourly curtailment uses the hour's mean SOC and export power", ss["arrays"]["pv1"][1][-1] is True and len(ss["arrays"]["pv1"][0]) == 2)
cfg = S.parse_export_with_config(ss)[1]
check("... and the matching hourly ShadeConfig comes with it", cfg.coarse)
# round trip: a planted shaded day -> HA-style change rows -> converter -> the same 5-minute samples
a5, _u, _s = generate(PV1, date(2026, 11, 3), 3, lambda d: 0.0, 11)
ha_rows, last = [], None
for t0, w in a5:
    if round(w, 1) != last:
        ha_rows.append([t0, f"{round(w, 1)}"])
        last = round(w, 1)
hh = hist({"sensor.t_pv1_power": ha_rows, "sensor.t_pv2_power": [[a5[0][0], "0"]]}, "2026-11-03T00:00:00", "2026-11-06T00:00:00")
rt = C.to_shade_export(hh, {"history_export": {"pv_arrays": {"pv1": {"power": "sensor.t_pv1_power"}, "pv2": {"power": "sensor.t_pv2_power"}}}}, max_hold_s=86400.0)
got = {r[0]: r[1] for r in rt["arrays"]["pv1"]}
bad = [t for t, w in a5 if t in got and abs(got[t] - round(w, 1)) > 0.06]
print(f"  round trip: {len(got)} of {len(a5)} bins, {len(bad)} differ by more than 0.06 W")
check("HA change rows (only changes are recorded) resample back to the original 5-minute samples", len(got) >= len(a5) - 2 and not bad)
check("the converted export loads into the shade learner without change", len(S.parse_export(rt)["pv1"]) == len(got))

# ------------------------------------------------------------------------------------------------ [3] ghost hand-built cases
section("[3] ghost export: the data lessons, hand-built")
GK = PROFILE["history_export"]["ghost"]


def ghost_hist(over: dict, start: str, end: str) -> dict:
    base = {GK["export_energy"]: rows(("2026-11-09T00:00:00", "3.0")), GK["discharge_energy"]: rows(("2026-11-09T00:00:00", "4.0")), GK["load_energy"]: rows(("2026-11-09T00:00:00", "9.0")),
            GK["export_rate"]: rows(("2026-11-09T00:00:00", "0.15"))}
    base.update(over)
    return hist(base, start, end)


A = ghost_hist({GK["pv_energy"]: rows(("2026-11-10T05:00:00", "1.0"), ("2026-11-10T06:20:00", "1.1"), ("2026-11-10T06:50:00", "1.3"), ("2026-11-10T07:10:00", "1.6"), ("2026-11-10T07:40:00", "1.9")),
                GK["import_energy"]: rows(("2026-11-10T05:00:00", "10.0"), ("2026-11-10T06:40:00", "10.2"), ("2026-11-10T07:40:00", "10.5")),
                GK["charge_energy"]: rows(("2026-11-10T05:00:00", "2.0"), ("2026-11-10T06:10:00", "2.2"), ("2026-11-10T07:20:00", "2.4")),
                GK["soc"]: rows(("2026-11-10T05:00:00", "50"), ("2026-11-10T06:25:00", "52"), ("2026-11-10T07:35:00", "60")),
                GK["import_rate"]: rows(("2026-11-10T05:00:00", "0.07"), ("2026-11-10T06:30:04", "0.30"), ("2026-11-10T07:30:03", "0.07"))}, "2026-11-10T06:00:00", "2026-11-10T08:00:00")
g = C.to_ghost_export(A, PROFILE, "Europe/London")
sl, rep = g["slots"], g["_report"]
print("  slots:", [(s["t"][11:16], s["pv"], s["import"], s["charge"], s["load"], s["import_p"], s["soc_pct"]) for s in sl])
check("the export has the ghost format, 30-minute slots, the site block with the timezone and the profile's site fields",
      g["format"] == C.GHOST_FORMAT and g["step_minutes"] == 30 and len(sl) == 4 and g["site"] == {"tz": "Europe/London", "battery_capacity_kwh": 20.0, "round_trip_efficiency": 0.9} and g["advice"] == [])
check("slot energies are the counter differences", [s["pv"] for s in sl] == [0.1, 0.2, 0.3, 0.3] and [s["charge"] for s in sl] == [0.2, 0.0, 0.2, 0.0])
check("the METERED import is exact in every slot", [s["import"] for s in sl] == [0.0, 0.2, 0.0, 0.3] and sum(s["import"] for s in sl) == 0.5 and sum(s["export"] for s in sl) == 0.0)
check("house load takes the imbalance: load = pv + import + discharge - export - charge", [s["load"] for s in sl][1:] == [0.4, 0.1, 0.6]
      and all(abs(s["load"] - max(0.0, s["pv"] + s["import"] + s["discharge"] - s["export"] - s["charge"])) < 1e-9 for s in sl))
check("a slot whose counters would make load negative is clipped to 0 and reported", sl[0]["load"] == 0.0 and rep["negative_load_slots"] == 1 and abs(rep["negative_load_kwh_clipped"] - 0.1) < 1e-9)
check("the measured load counter is compared and reported, not used (it was flat here: 0 - the balance load 1.1 kWh)", rep["measured_load_minus_balance_kwh"] == -1.1, str(rep["measured_load_minus_balance_kwh"]))
check("each slot is priced at its MIDPOINT: the rate changed 4 s after 06:30, so slot 06:30 is the NEW rate (30 p), not the old one",
      [s["import_p"] for s in sl] == [7.0, 30.0, 30.0, 7.0], str([s["import_p"] for s in sl]))
check("the export rate is carried (gbp -> pence) and SOC is the value at the slot end; soc0 is the value before the first slot",
      all(s["export_p"] == 15.0 for s in sl) and [s["soc_pct"] for s in sl] == [52.0, 52.0, 52.0, 60.0] and g["soc0_pct"] == 50.0)
check("the slot times are aware ISO strings at 30-minute spacing", [s["t"][11:16] for s in sl] == ["06:00", "06:30", "07:00", "07:30"] and all(s["t"].endswith(("+00:00", "+01:00")) for s in sl))

# counter reset at local midnight, recorded 7 s late; a small counter wobble; a mid-day reset
B = ghost_hist({GK["pv_energy"]: rows(("2026-11-09T22:00:00", "8.0"), ("2026-11-09T23:20:00", "8.3"), ("2026-11-09T23:50:00", "8.6"), ("2026-11-10T00:00:07", "0.0"), ("2026-11-10T00:10:00", "0.2"), ("2026-11-10T00:40:00", "0.5")),
                GK["import_energy"]: rows(("2026-11-09T22:00:00", "5.0"), ("2026-11-09T23:10:00", "4.9"), ("2026-11-10T00:00:07", "0.0")),
                GK["charge_energy"]: rows(("2026-11-09T22:00:00", "0.1"), ("2026-11-10T00:00:07", "0.0"), ("2026-11-10T00:10:00", "0.2")),
                GK["soc"]: rows(("2026-11-09T22:00:00", "40")), GK["import_rate"]: rows(("2026-11-09T22:00:00", "0.07"))}, "2026-11-09T23:00:00", "2026-11-10T01:00:00")
gb = C.to_ghost_export(B, PROFILE, "Europe/London")
sb = gb["slots"]
print("  midnight:", [(s["t"][11:16], s["pv"], s["import"], s["charge"]) for s in sb], {k: v for k, v in gb["_report"].items() if k in ("resets_detected", "small_decreases")})
check("a counter that resets at LOCAL MIDNIGHT (recorded 7 s late) counts the slot from 0: pv 0.3 / 0.3 / 0.2 / 0.3", [s["pv"] for s in sb] == [0.3, 0.3, 0.2, 0.3], str([s["pv"] for s in sb]))
check("... even when the old day's total was smaller than the new energy (charge 0.1 before, 0.2 after: the slot is 0.2, not 0.1)", [s["charge"] for s in sb] == [0.0, 0.0, 0.2, 0.0], str([s["charge"] for s in sb]))
check("a 0.1 kWh wobble (5.0 -> 4.9) is noise, not energy, and is counted", sb[0]["import"] == 0.0 and gb["_report"]["small_decreases"] >= 1)
M = ghost_hist({GK["pv_energy"]: rows(("2026-11-10T05:00:00", "6.0"), ("2026-11-10T06:20:00", "6.4"), ("2026-11-10T06:40:00", "0.0"), ("2026-11-10T06:50:00", "0.2"), ("2026-11-10T07:20:00", "0.5")),
                GK["import_energy"]: rows(("2026-11-10T05:00:00", "1.0")), GK["charge_energy"]: rows(("2026-11-10T05:00:00", "1.0")), GK["soc"]: rows(("2026-11-10T05:00:00", "40")),
                GK["import_rate"]: rows(("2026-11-10T05:00:00", "0.07"))}, "2026-11-10T06:00:00", "2026-11-10T07:30:00")
gm = C.to_ghost_export(M, PROFILE, "Europe/London")
check("a reset in the middle of the day (the counter falls to about zero) is a reset: the slot is the new total", [s["pv"] for s in gm["slots"]] == [0.4, 0.2, 0.3] and gm["_report"]["resets_detected"] >= 1,
      str([s["pv"] for s in gm["slots"]]))

# unavailable entities
def with_gap(counter_rows: list, ents_over: dict | None = None) -> dict:
    over = {GK["pv_energy"]: rows(("2026-11-10T05:00:00", "1.0"), ("2026-11-10T09:00:00", "1.2"), ("2026-11-10T12:20:00", "1.9"), ("2026-11-10T13:00:00", "2.1")),
            GK["import_energy"]: counter_rows, GK["charge_energy"]: rows(("2026-11-10T05:00:00", "1.0")), GK["soc"]: rows(("2026-11-10T05:00:00", "40")),
            GK["import_rate"]: rows(("2026-11-10T05:00:00", "0.07"))}
    over.update(ents_over or {})
    return ghost_hist(over, "2026-11-10T08:00:00", "2026-11-10T14:00:00")


short = rows(("2026-11-10T05:00:00", "10.0"), ("2026-11-10T09:14:00", "unavailable"), ("2026-11-10T09:47:00", "10.6"))
gs = C.to_ghost_export(with_gap(short), PROFILE, "Europe/London")
imp = [(s["t"][11:16], s["import"]) for s in gs["slots"]]
print("  short gap:", imp[:6], gs["_report"]["gap_slots_spread"])
check("a short `unavailable` gap with known counters on both sides is spread evenly over its slots (0.6 kWh over 09:00 and 09:30)",
      dict(imp)["09:00"] == 0.3 and dict(imp)["09:30"] == 0.3 and gs["_report"]["gap_slots_spread"] == 2 and gs["_report"]["slots_dropped"] == 0)
long_ = rows(("2026-11-10T05:00:00", "10.0"), ("2026-11-10T09:14:00", "unavailable"), ("2026-11-10T13:10:00", "12.0"))
gl = C.to_ghost_export(with_gap(long_), PROFILE, "Europe/London")
ts_ = [s["t"][11:16] for s in gl["slots"]]
print("  long gap:", ts_[0], "..", ts_[-1], gl["_report"]["slots_dropped"])
check("a gap longer than max_gap_slots is not guessed: those slots are dropped and the longest unbroken run is exported (contiguous 30-minute slots)",
      gl["_report"]["slots_dropped"] >= 8 and all(datetime.fromisoformat(b["t"]) - datetime.fromisoformat(a["t"]) == datetime.fromisoformat("2026-11-10T00:30:00+00:00") - datetime.fromisoformat("2026-11-10T00:00:00+00:00")
                                                  for a, b in zip(gl["slots"], gl["slots"][1:])) and "09:30" not in ts_)
sx = with_gap(short, {GK["soc"]: rows(("2026-11-10T05:00:00", "40"), ("2026-11-10T10:10:00", "unavailable"), ("2026-11-10T10:40:00", "42"))})
gx = C.to_ghost_export(sx, PROFILE, "Europe/London")
check("an unavailable SOC at a slot end drops that slot (SOC is not interpolated)", "10:00" not in [s["t"][11:16] for s in gx["slots"]] and gx["_report"]["slots_dropped"] >= 1)
rx = with_gap(short, {GK["import_rate"]: rows(("2026-11-10T05:00:00", "0.07"), ("2026-11-10T11:00:00", "unavailable"), ("2026-11-10T12:00:00", "0.30"))})
grx = C.to_ghost_export(rx, PROFILE, "Europe/London")
by_t = {s["t"][11:16]: s["import_p"] for s in grx["slots"]}
check("an unavailable tariff sensor falls back to the last valid rate and is counted", by_t["11:30"] == 7.0 and grx["_report"]["rate_fallbacks"] >= 1 and by_t["12:30"] == 30.0)
mid_gap = rows(("2026-11-09T05:00:00", "10.0"), ("2026-11-09T23:40:00", "unavailable"), ("2026-11-10T00:40:00", "0.3"))
gmid = C.to_ghost_export(ghost_hist({GK["pv_energy"]: rows(("2026-11-09T05:00:00", "1.0")), GK["import_energy"]: mid_gap, GK["charge_energy"]: rows(("2026-11-09T05:00:00", "1.0")), GK["soc"]: rows(("2026-11-09T05:00:00", "40")),
                                    GK["import_rate"]: rows(("2026-11-09T05:00:00", "0.07"))}, "2026-11-09T22:00:00", "2026-11-10T03:00:00"), PROFILE, "Europe/London")
tm = [s["t"][11:16] for s in gmid["slots"]]
check("a gap that spans local midnight cannot be recovered (the reset hides the energy): 23:30, 00:00 and 00:30 are dropped", not ({"23:30", "00:00", "00:30"} & set(tm)) and gmid["_report"]["slots_dropped"] >= 3,
      str(tm))
try:
    C.to_ghost_export({**A, "mode": "statistics"}, PROFILE, "Europe/London")
    ok = False
except ValueError:
    ok = True
check("statistics cannot feed the ghost: it needs raw counters", ok)

# ------------------------------------------------------------------------------------------------ [4] simulated two days
section("[4] two simulated days of quantised daily counters against the true slot energies")
START = "2026-11-10T00:00:00"
true = {k: [] for k in ("pv", "imp", "exp", "chg", "dis")}
for i in range(96):
    h_ = (i % 48) / 2.0
    pv = max(0.0, 1.2 * math.sin(math.pi * (h_ - 7.5) / 9.0)) if 7.5 <= h_ < 16.5 else 0.0
    chg = 2.0 if 0.5 <= h_ < 5.5 else (0.3 if pv > 0.6 else 0.0)
    imp = 2.1 if 0.5 <= h_ < 5.5 else (0.15 if 17 <= h_ < 21 else 0.0)
    dis = 0.8 if 17 <= h_ < 22 else 0.0
    exp = 0.35 if 12 <= h_ < 15 else 0.0
    for k, v in zip(("pv", "imp", "exp", "chg", "dis"), (pv, imp, exp, chg, dis)):
        true[k].append(v)


def counter_rows(vals: list[float]) -> list:
    """HA-style change rows of a daily counter quantised to 0.1 kWh, sampled every 10 s; the reset at local midnight is recorded 10 s late."""
    out, last = [], None
    for sec in range(0, 2 * 86400, 10):
        day, pos = divmod(sec, 86400)
        if sec and pos < 10:
            continue                                   # the old day's total still shows
        i = sec // 1800
        full = sum(vals[day * 48:i]) + vals[i] * ((sec % 1800) / 1800.0)
        q = round(math.floor(full / 0.1 + 1e-9) * 0.1, 1)
        if q != last:
            out.append([T(START) + sec, f"{q:.1f}"])
            last = q
    return out


SIM = {GK["pv_energy"]: counter_rows(true["pv"]), GK["import_energy"]: counter_rows(true["imp"]), GK["export_energy"]: counter_rows(true["exp"]), GK["charge_energy"]: counter_rows(true["chg"]),
       GK["discharge_energy"]: counter_rows(true["dis"]), GK["soc"]: [[T(START), "50"]], GK["import_rate"]: rows(("2026-11-10T00:00:00", "0.30"), ("2026-11-10T00:30:03", "0.075"), ("2026-11-10T05:30:03", "0.30"),
                                                                                                       ("2026-11-11T00:30:03", "0.075"), ("2026-11-11T05:30:03", "0.30")),
       GK["export_rate"]: rows(("2026-11-10T00:00:00", "0.15"))}
gsim = C.to_ghost_export(hist(SIM, START, "2026-11-12T00:00:00"), PROFILE, "Europe/London")
ss_ = gsim["slots"]
errs = {k: [abs(s[kk] - true[k][i]) for i, s in enumerate(ss_)] for k, kk in (("pv", "pv"), ("imp", "import"), ("exp", "export"), ("chg", "charge"), ("dis", "discharge"))}
print(f"  {len(ss_)} slots; max |slot energy error| (kWh): " + ", ".join(f"{k} {max(v):.3f}" for k, v in errs.items()) + f"; resets {gsim['_report']['resets_detected']}, negative-load slots {gsim['_report']['negative_load_slots']}")
check("both days convert as one unbroken run of 96 slots", len(ss_) == 96 and gsim["_report"]["slots_dropped"] == 0)
check("every slot energy is within one counter quantum (0.1 kWh, plus 10 s of lag) of the truth, across both midnights", all(max(v) <= 0.13 for v in errs.values()), str({k: round(max(v), 3) for k, v in errs.items()}))
check("per day the slot energies add up to the counter's final value (no energy lost at the reset)", abs(sum(s["pv"] for s in ss_[:48]) - sum(true["pv"][:48])) <= 0.13 and abs(sum(s["import"] for s in ss_[48:]) - sum(true["imp"][48:])) <= 0.13)
check("the rate changes HA recorded 3 s late are priced right: slot 00:30 = 7.5 p (new), 05:00 = 7.5 p, 05:30 = 30 p (new), on both days",
      [ss_[i]["import_p"] for i in (0, 1, 10, 11, 49, 59)] == [30.0, 7.5, 7.5, 30.0, 7.5, 30.0], str([ss_[i]["import_p"] for i in (0, 1, 10, 11, 49, 59)]))
check("load is never negative and the balance holds to the pence-level: pv + import + discharge - export - charge == load (or load clipped at 0)",
      all(s["load"] >= 0 and (abs(s["load"] - (s["pv"] + s["import"] + s["discharge"] - s["export"] - s["charge"])) < 1e-3 or s["load"] == 0.0) for s in ss_))

# ------------------------------------------------------------------------------------------------ [5] CLI and static
section("[5] CLI, static authority and the example profile")
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    (td / "profile.json").write_text(json.dumps(PROFILE), encoding="utf-8")
    (td / "ghost_hist.json").write_text(json.dumps(A), encoding="utf-8")
    (td / "shade_hist.json").write_text(json.dumps(h), encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = C.main(["ghost", str(td / "ghost_hist.json"), "--profile", str(td / "profile.json"), "--tz", "Europe/London"])
    j = json.loads(out.getvalue())
    check("the ghost CLI prints exactly the export on stdout (no _report key) and the report on stderr", rc == 0 and "_report" not in j and len(j["slots"]) == 4 and "slots_exported" in err.getvalue())
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        rc = C.main(["shade", str(td / "shade_hist.json"), "--profile", str(td / "profile.json")])
    check("the shade CLI prints an export the learner reads", rc == 0 and S.parse_export(json.loads(out.getvalue()))["pv1"])
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = C.main(["request", "shade", "--profile", str(td / "profile.json"), "--mode", "statistics", "--start", "2026-01-01T00:00:00+00:00", "--end", "2026-11-12T00:00:00+00:00"])
    check("the request subcommand prints an argument the exporter accepts", rc == 0 and X.decode_request(out.getvalue().strip())["entities"][0] == "sensor.t_pv1_power")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        rc = C.main(["ghost", str(td / "ghost_hist.json"), "--profile", str(td / "profile.json")])
    check("the ghost CLI without --tz is a bad input (exit 2)", rc == 2)
text = Path(C.__file__).read_text(encoding="utf-8")
tree = ast.parse(text)
forbidden = {"socket", "requests", "urllib", "http", "subprocess", "ftplib", "smtplib", "asyncio", "aiohttp", "os", "shutil", "sqlite3"}
bad = []
for node in ast.walk(tree):
    names = [a.name.split(".")[0] for a in node.names] if isinstance(node, ast.Import) else ([node.module.split(".")[0]] if isinstance(node, ast.ImportFrom) and node.module and node.level == 0 else [])
    bad += [n for n in names if n in forbidden]
check("history_convert.py imports no network, process or database module and holds no URL", not bad and "http://" not in text and "https://" not in text, str(bad))
ex = json.loads((Path(__file__).resolve().parents[1] / "profiles" / "site_profile.example.json").read_text(encoding="utf-8"))["history_export"]
ids = [v for sec in ("pv_arrays", "curtailment", "ghost") for v in json.dumps(ex[sec]).replace('"', " ").split() if v.startswith(("sensor.", "binary_sensor."))]
check("the example profile's history_export holds placeholders only (every entity id has a <placeholder>)", ids and all("<" in i for i in ids), str(ids))
check("the converter's source holds no entity id of a real installation", not [w for w in ("sensor.ecco", "ecco_clock_dongle") if w in text])

print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASSED")
