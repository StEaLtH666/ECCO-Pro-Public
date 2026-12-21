#!/usr/bin/env python3
"""Offline suite for the ECCO tariff layer of home-assistant/packages/ecco_pro.yaml (ui5 lane E, L6-B).

The layer is a set of STATE-BASED template entities that read the Octopus Energy day events (the `rates` list of {start, end, value_inc_vat})
and the integration's current-rate sensors. It is run here by the repository's own model of Home Assistant's state-based template entities
(_time_trust_sim.TrustWorld: dependency tracking, availability as a super template, a render each minute for a template that reads now()),
over the REAL package text, with the Octopus ids as the public placeholders. The model is MODELLED as recalled, never verified on a real
instance: the lane H rehearsal in the isolated Home Assistant is the proof that Home Assistant accepts and renders the same text.

  [1] structure: the entities of the layer, their ids / names / units, no trigger block holds a tariff entity any more, the old trigger
      block renders at a template reload, no `sampled_at` churn, every Octopus id is a placeholder id the site renderer knows
  [2] the live situation of 19 Dec 2026: export tomorrow complete (48 of 48), import tomorrow ONE slot -> partly published with counts,
      nothing priced, the next rate derived from the events although the integration's next-rate sensor is unknown
  [3] the full-day rule: contiguous coverage of the local day (a hole, a flat one-slot tariff, 23 h and 25 h days), not a slot count
  [4] today's cheapest / dearest / band from the day event, the dependent sensors, Unknown / unavailable rather than a guess
  [5] restart and reload: nothing waits for a five-minute tick; unreadable lists read unavailable, never 0 slots
  [6] the price contract for the Gentle charge cost (sensor.ecco_import_rates_ahead): published, estimated (labelled, only from a
      complete today with the same tariff code and equal day length), size
  [7] the midnight rollover and the unavailable current rate
  [8] mutants: each breach of the honesty rules is caught
No file is written. No network. No Home Assistant.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _time_trust_sim as T  # noqa: E402

PKG = REPO / "home-assistant" / "packages" / "ecco_pro.yaml"
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


ZONE = ZoneInfo("Europe/London")
OCT = "octopus_energy_electricity_your_meter_serial"
IMP_CUR = f"sensor.{OCT}_your_import_mpan_current_rate"
IMP_NEXT = f"sensor.{OCT}_your_import_mpan_next_rate"
EXP_CUR = f"sensor.{OCT}_your_export_mpan_export_current_rate"
IMP_DAY = f"event.{OCT}_your_import_mpan_current_day_rates"
IMP_TOM = f"event.{OCT}_your_import_mpan_next_day_rates"
EXP_TOM = f"event.{OCT}_your_export_mpan_export_next_day_rates"

ID = {k: f"sensor.{k}" for k in (
    "ecco_import_rate", "ecco_export_rate", "ecco_today_import_rates", "ecco_next_import_rate", "ecco_today_cheap_import_rate",
    "ecco_today_peak_import_rate", "ecco_import_export_spread", "ecco_cheap_energy_delivered_cost", "ecco_peak_avoidance_margin",
    "ecco_tariff_band", "ecco_next_day_import_slots", "ecco_next_day_minimum_import_rate", "ecco_next_day_maximum_import_rate",
    "ecco_next_day_export_slots", "ecco_next_day_minimum_export_rate", "ecco_next_day_maximum_export_rate", "ecco_import_rates_ahead")}
BID = {k: f"binary_sensor.{k}" for k in ("ecco_next_day_tariff_ready", "ecco_next_day_export_tariff_ready", "ecco_free_power_now",
                                         "ecco_tariff_charge_opportunity")}

# ---------------------------------------------------------------------------------------------------------------------------
# the real package, split into its trigger-based and its state-based template blocks
# ---------------------------------------------------------------------------------------------------------------------------
TEXT = PKG.read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
BLOCKS = DOC["template"]
TRIGGER_BLOCKS = [b for b in BLOCKS if "triggers" in b or "trigger" in b]
STATE_BLOCKS = [b for b in BLOCKS if "triggers" not in b and "trigger" not in b]
STATE_TEXT = yaml.safe_dump({"template": STATE_BLOCKS}, sort_keys=False, allow_unicode=True, width=10 ** 9)
ENTS = {e["unique_id"]: (kind, e) for b in STATE_BLOCKS for kind, items in b.items() for e in items}


def _finite(v) -> bool:
    try:
        f = float(v)
        return f == f and f not in (float("inf"), float("-inf"))
    except (TypeError, ValueError):
        return False


class World(T.TrustWorld):
    """The state-based template model with the Home Assistant functions the layer uses and the model does not have: is_number, timedelta
    and timestamp_local (ISO text in local time)."""

    def _install_env(self) -> None:
        super()._install_env()
        env, zone = self.w.env, self.zone
        env.globals.update(is_number=_finite, timedelta=timedelta)
        env.filters.update(timestamp_local=lambda v, default=None: datetime.fromtimestamp(float(v), zone).isoformat(), is_number=_finite)


def slots_for_day(day: str, price_of=None, step_min: int = 30, drop=(), as_text: bool = True):
    """The Octopus `rates` of ONE local day (YYYY-MM-DD): half-hours of ELAPSED time from local midnight to the next local midnight, so a
    23 h or 25 h day has 46 or 50 slots. price_of(local datetime) -> GBP/kWh. `drop` = slot indexes left out (a hole)."""
    y, m, d = (int(x) for x in day.split("-"))
    a = datetime(y, m, d, tzinfo=ZONE)
    b = datetime(y, m, d, tzinfo=ZONE) + timedelta(days=1)
    t, tb = a.timestamp(), b.timestamp()
    out, i = [], 0
    while t < tb - 1:
        s = datetime.fromtimestamp(t, ZONE)
        e = datetime.fromtimestamp(min(t + step_min * 60, tb), ZONE)
        if i not in drop:
            out.append({"start": s.isoformat() if as_text else s, "end": e.isoformat() if as_text else e,
                        "value_inc_vat": (price_of or default_price)(s), "is_capped": False})
        t += step_min * 60
        i += 1
    return out


def default_price(s: datetime) -> float:
    h = s.hour + s.minute / 60
    return 0.075 if 0.5 <= h < 5.5 else (0.35 if 16 <= h < 19 else 0.28)


def event_attrs(rates, code="E-1R-TEST-A"):
    ps = [r["value_inc_vat"] for r in rates if isinstance(r.get("value_inc_vat"), (int, float))]
    return {"rates": rates, "tariff_code": code, "min_rate": min(ps) if ps else None, "max_rate": max(ps) if ps else None}


def fresh(start="2026-12-19 08:00:00", today=None, tomorrow=None, export_tomorrow="full", cur=0.28, extra=None):
    w = World(STATE_TEXT, start=start)
    day = start[:10]
    nxt = (datetime.fromisoformat(day) + timedelta(days=1)).date().isoformat()
    w.put(IMP_CUR, str(cur), {"unit_of_measurement": "GBP/kWh"})
    w.put(EXP_CUR, "0.12")
    w.put(IMP_NEXT, "unknown")
    w.put("input_number.ecco_round_trip_efficiency", "90")
    w.put("input_number.ecco_free_power_threshold", "0")
    w.put("input_number.ecco_minimum_saving_threshold", "5")
    w.put("input_number.ecco_battery_wear_cost", "0")
    w.put("input_boolean.ecco_grid_charging_enabled", "on")
    w.put("input_boolean.ecco_defaults_initialized", "on")
    w.put(IMP_DAY, "2026-12-19T07:53:49+00:00", event_attrs(today if today is not None else slots_for_day(day)))
    w.put(IMP_TOM, "2026-12-19T07:53:49+00:00",
          event_attrs(tomorrow if tomorrow is not None else slots_for_day(nxt)[:1]))
    full = slots_for_day(nxt, lambda s: 0.12) if export_tomorrow == "full" else (export_tomorrow or [])
    w.put(EXP_TOM, "2026-12-19T07:41:51+00:00", event_attrs(full, "E-1R-EXP"))
    for k, v in (extra or {}).items():
        w.put(k, *v) if isinstance(v, tuple) else w.put(k, v)
    w.force()
    return w


def num(w, eid):
    s = w.state(eid)
    return float(s) if _finite(s) else None


def unknown(w, eid):
    return w.state(eid) in ("unknown", "None")


# ===========================================================================
print("[1] structure")
# ===========================================================================
expected = {
    "ecco_import_rate": ("sensor", "ECCO Import Rate", "p/kWh"), "ecco_export_rate": ("sensor", "ECCO Export Rate", "p/kWh"),
    "ecco_today_import_rates": ("sensor", "ECCO Today Import Rates", None), "ecco_next_import_rate": ("sensor", "ECCO Next Import Rate", "p/kWh"),
    "ecco_today_cheap_import_rate": ("sensor", "ECCO Today Cheap Import Rate", "p/kWh"),
    "ecco_today_peak_import_rate": ("sensor", "ECCO Today Peak Import Rate", "p/kWh"),
    "ecco_import_export_spread": ("sensor", "ECCO Import Export Spread", "p/kWh"),
    "ecco_cheap_energy_delivered_cost": ("sensor", "ECCO Cheap Energy Delivered Cost", "p/kWh"),
    "ecco_peak_avoidance_margin": ("sensor", "ECCO Peak Avoidance Margin", "p/kWh"), "ecco_tariff_band": ("sensor", "ECCO Tariff Band", None),
    "ecco_next_day_import_slots": ("sensor", "ECCO Next Day Import Slots", "slots"),
    "ecco_next_day_minimum_import_rate": ("sensor", "ECCO Next Day Minimum Import Rate", "p/kWh"),
    "ecco_next_day_maximum_import_rate": ("sensor", "ECCO Next Day Maximum Import Rate", "p/kWh"),
    "ecco_next_day_export_slots": ("sensor", "ECCO Next Day Export Slots", "slots"),
    "ecco_next_day_minimum_export_rate": ("sensor", "ECCO Next Day Minimum Export Rate", "p/kWh"),
    "ecco_next_day_maximum_export_rate": ("sensor", "ECCO Next Day Maximum Export Rate", "p/kWh"),
    "ecco_import_rates_ahead": ("sensor", "ECCO Import Rates Ahead", None),
    "ecco_next_day_tariff_ready": ("binary_sensor", "ECCO Next Day Tariff Ready", None),
    "ecco_next_day_export_tariff_ready": ("binary_sensor", "ECCO Next Day Export Tariff Ready", None),
    "ecco_free_power_now": ("binary_sensor", "ECCO Free Power Now", None),
    "ecco_tariff_charge_opportunity": ("binary_sensor", "ECCO Tariff Charge Opportunity", None),
}
check("the state-based layer holds exactly the 21 tariff entities (the 19 of the old trigger block, plus the two new: Today Import Rates, Import Rates Ahead), by unique id",
      sorted(ENTS) == sorted(expected), str(sorted(set(ENTS) ^ set(expected))))
check("every unique id keeps its platform, its name and its unit (the ids dashboards and the registry know do not move)",
      all(ENTS[u][0] == k and ENTS[u][1]["name"] == n and ENTS[u][1].get("unit_of_measurement") == unit for u, (k, n, unit) in expected.items()))
check("the entity ids the dashboards read are the slug of each name (sensor.ecco_import_rate ...)",
      all(T.slug(ENTS[u][1]["name"]) == u for u in ENTS))
old_trigger_ids = {e["unique_id"] for b in TRIGGER_BLOCKS for kind, items in b.items() if kind in ("sensor", "binary_sensor") for e in items}
check("no trigger-based block holds a tariff entity any more (a restart or a reload cannot leave them unknown until the next tick)",
      not (old_trigger_ids & set(expected)), str(sorted(old_trigger_ids & set(expected))))
check("the one trigger-based block that is left still holds the forecast learning and the Model Inputs Ready gate",
      {"ecco_model_inputs_ready", "ecco_forecast_best_source", "ecco_solar_forecast_today"} <= old_trigger_ids)
trig = TRIGGER_BLOCKS[0]["triggers"]
check("the trigger block renders at a template reload too (event_template_reloaded) as well as at start and every five minutes",
      {"event": "event_template_reloaded"} == {t["trigger"]: t.get("event_type") for t in trig if t["trigger"] == "event"}
      and any(t["trigger"] == "homeassistant" for t in trig) and any(t["trigger"] == "time_pattern" for t in trig))
check("the trigger block no longer lists the Octopus day events, next-rate or export sensors; the import current rate stays (the Model Inputs Ready gate reads it)",
      sum("octopus_energy" in str(t) for t in trig) == 1 and IMP_CUR in str(trig))
check("no state-based tariff entity writes a sampled_at attribute (it changed every minute and nothing reads it)",
      all("sampled_at" not in (e.get("attributes") or {}) for _k, e in ENTS.values()))
oct_ids = set(re.findall(r"(?:sensor|event|binary_sensor)\.octopus_energy_[a-z0-9_]+", TEXT))
check("every Octopus id of the package is a placeholder id the site renderer renders (your_meter_serial_your_import|export_mpan_...)",
      oct_ids and all(re.fullmatch(r"(?:sensor|event|binary_sensor)\.octopus_energy_electricity_your_meter_serial_your_(?:import_mpan_|export_mpan_export_)[a-z_]+", i) for i in oct_ids), str(sorted(oct_ids)[:3]))
check("the day events the layer reads exist in the placeholder form for both directions (current day import, next day import, next day export)",
      {IMP_DAY, IMP_TOM, EXP_TOM} <= oct_ids)
check("no tariff entity of the layer writes anything: no action, no service call, no inverter entity",
      not re.search(r"\b(?:action|service)\s*:", STATE_TEXT) and "esphome" not in STATE_TEXT and "modbus" not in STATE_TEXT.lower())

# ===========================================================================
print("")
print("[2] the live situation of 19 Dec 2026: export tomorrow 48 of 48, import tomorrow 1 slot")
# ===========================================================================
w = fresh()
check("ECCO Import Rate reads the integration's current rate in p/kWh (0.28 GBP -> 28)", num(w, ID["ecco_import_rate"]) == 28.0, w.state(ID["ecco_import_rate"]))
check("ECCO Export Rate reads 12 p/kWh", num(w, ID["ecco_export_rate"]) == 12.0)
check("import tomorrow: ONE slot is counted, not 0 and not 48", w.state(ID["ecco_next_day_import_slots"]) == "1", w.state(ID["ecco_next_day_import_slots"]))
st = w.attr(ID["ecco_next_day_import_slots"], "stats")
check("the import coverage reads partial, 1 of 48 half-hours, first start at local midnight of tomorrow, no price in the stats",
      isinstance(st, dict) and st["coverage"] == "partial" and st["slots"] == 1 and st["expected_slots"] == 48 and st["first_start"].startswith("2026-12-20T00:00")
      and st["price_min"] is None and st["price_max"] is None and st["covered_hours"] == 0.5, str(st))
check("partly published import PRICES NOTHING: the next-day minimum and maximum import rates are unknown (and available: the list is readable)",
      unknown(w, ID["ecco_next_day_minimum_import_rate"]) and unknown(w, ID["ecco_next_day_maximum_import_rate"]), f'{w.state(ID["ecco_next_day_minimum_import_rate"])} {w.state(ID["ecco_next_day_maximum_import_rate"])}')
check("the import ready flag is OFF, with the counts in plain words (only partly published: 1 of 48 half-hours)",
      w.state(BID["ecco_next_day_tariff_ready"]) == "off" and "only partly published: 1 of 48 half-hours" in str(w.attr(BID["ecco_next_day_tariff_ready"], "coverage_text"))
      and w.attr(BID["ecco_next_day_tariff_ready"], "slot_count") == 1 and w.attr(BID["ecco_next_day_tariff_ready"], "coverage") == "partial",
      str(w.attr(BID["ecco_next_day_tariff_ready"], "coverage_text")))
check("export tomorrow: 48 slots, full, minimum and maximum export 12 p/kWh, ready flag ON with its text",
      w.state(ID["ecco_next_day_export_slots"]) == "48" and w.attr(ID["ecco_next_day_export_slots"], "stats")["coverage"] == "full"
      and num(w, ID["ecco_next_day_minimum_export_rate"]) == 12.0 and num(w, ID["ecco_next_day_maximum_export_rate"]) == 12.0
      and w.state(BID["ecco_next_day_export_tariff_ready"]) == "on"
      and "published: 48 of 48 half-hours" in str(w.attr(BID["ecco_next_day_export_tariff_ready"], "coverage_text")))
check("the next import rate is DERIVED from the day events (28 p at 08:30) although the integration's own next-rate sensor is unknown; source events",
      num(w, ID["ecco_next_import_rate"]) == 28.0 and w.attr(ID["ecco_next_import_rate"], "source") == "events"
      and str(w.attr(ID["ecco_next_import_rate"], "start")).startswith("2026-12-19T08:30") and str(w.attr(ID["ecco_next_import_rate"], "end")).startswith("2026-12-19T09:00"),
      f'{w.state(ID["ecco_next_import_rate"])} {w.attr(ID["ecco_next_import_rate"], "start")}')
w2 = fresh(start="2026-12-19 23:45:00")
check("at 23:45 the next rate is the ONE published slot of tomorrow (00:00 to 00:30, 28 p), found across the day boundary",
      num(w2, ID["ecco_next_import_rate"]) == 28.0 and w2.attr(ID["ecco_next_import_rate"], "source") == "events", w2.state(ID["ecco_next_import_rate"]))
w3 = fresh(start="2026-12-19 23:45:00", tomorrow=[])
check("with no list for tomorrow the next rate at 23:45 is unknown: it is never read from the wrong day (source none)",
      unknown(w3, ID["ecco_next_import_rate"]) and w3.attr(ID["ecco_next_import_rate"], "source") == "none", w3.state(ID["ecco_next_import_rate"]))
w4 = fresh(extra={IMP_NEXT: "0.31"}, today=[])
check("with no events at all the integration's own next-rate sensor is the fallback (31 p, source sensor)",
      num(w4, ID["ecco_next_import_rate"]) == 31.0 and w4.attr(ID["ecco_next_import_rate"], "source") == "sensor", w4.state(ID["ecco_next_import_rate"]))
check("the layer rendered with no template error in the live situation", not w.errors and not w2.errors and not w3.errors and not w4.errors, str((w.errors + w2.errors + w3.errors + w4.errors)[:3]))

# ===========================================================================
print("")
print("[3] the full-day rule: contiguous coverage of the local day, not a count")
# ===========================================================================
full = fresh(tomorrow=slots_for_day("2026-12-20"))
check("a complete next day (48 slots): ready ON, 48 of 48, minimum 7.5 and maximum 35 p/kWh",
      full.state(BID["ecco_next_day_tariff_ready"]) == "on" and full.state(ID["ecco_next_day_import_slots"]) == "48"
      and num(full, ID["ecco_next_day_minimum_import_rate"]) == 7.5 and num(full, ID["ecco_next_day_maximum_import_rate"]) == 35.0, f'{full.state(ID["ecco_next_day_minimum_import_rate"])}')
hole = fresh(tomorrow=slots_for_day("2026-12-20", drop={20}))
sth = hole.attr(ID["ecco_next_day_import_slots"], "stats")
check("47 slots with a hole at 10:00 is NOT full (the old rule, at least 46 slots, called it ready): partial, covered 10 h, nothing priced",
      sth["coverage"] == "partial" and sth["slots"] == 47 and sth["covered_hours"] == 10.0 and hole.state(BID["ecco_next_day_tariff_ready"]) == "off"
      and unknown(hole, ID["ecco_next_day_minimum_import_rate"]), str(sth))
flat = fresh(tomorrow=[{"start": "2026-12-20T00:00:00+00:00", "end": "2026-12-21T00:00:00+00:00", "value_inc_vat": 0.25}])
check("a flat tariff of ONE slot that covers the whole day is full (the old rule needed 46 slots): ready ON, 1 of 48, minimum = maximum = 25 p",
      flat.state(BID["ecco_next_day_tariff_ready"]) == "on" and num(flat, ID["ecco_next_day_minimum_import_rate"]) == 25.0 == num(flat, ID["ecco_next_day_maximum_import_rate"]),
      str(flat.attr(ID["ecco_next_day_import_slots"], "stats")))
short = fresh(start="2027-03-27 12:00:00", today=slots_for_day("2027-03-27"), tomorrow=slots_for_day("2027-03-28"))
stt = short.attr(ID["ecco_next_day_import_slots"], "stats")
check("the clock-change day in spring is 23 h: 46 slots are full, expected 46 (ready ON)",
      stt["coverage"] == "full" and stt["slots"] == 46 and stt["expected_slots"] == 46 and short.state(BID["ecco_next_day_tariff_ready"]) == "on", str(stt))
long_ok = fresh(start="2027-10-30 12:00:00", today=slots_for_day("2027-10-30"), tomorrow=slots_for_day("2027-10-31"))
stl = long_ok.attr(ID["ecco_next_day_import_slots"], "stats")
check("the clock-change day in autumn is 25 h: 50 slots are full, expected 50 (ready ON)",
      stl["coverage"] == "full" and stl["slots"] == 50 and stl["expected_slots"] == 50 and long_ok.state(BID["ecco_next_day_tariff_ready"]) == "on", str(stl))
long_48 = fresh(start="2027-10-30 12:00:00", today=slots_for_day("2027-10-30"), tomorrow=slots_for_day("2027-10-31")[:48])
check("48 slots of that 25 h day are NOT full (the old rule, at least 46, called it ready): partial, 48 of 50, covered 24 h",
      long_48.state(BID["ecco_next_day_tariff_ready"]) == "off" and long_48.attr(ID["ecco_next_day_import_slots"], "stats")["coverage"] == "partial"
      and long_48.attr(ID["ecco_next_day_import_slots"], "stats")["covered_hours"] == 24.0 and long_48.attr(ID["ecco_next_day_import_slots"], "stats")["expected_slots"] == 50)
unsorted = slots_for_day("2026-12-20")
unsorted.reverse()
rev = fresh(tomorrow=unsorted)
check("a list in any order is read the same (sorted by start): reversed, still full", rev.state(BID["ecco_next_day_tariff_ready"]) == "on")
junk = slots_for_day("2026-12-20")
junk[3]["value_inc_vat"] = "n/a"
junk[4]["start"] = "not a time"
del junk[5]["end"]
bad = fresh(tomorrow=junk)
stb = bad.attr(ID["ecco_next_day_import_slots"], "stats")
check("slots with no readable price, start or end are ignored, not counted and not guessed: 45 valid slots, partial, nothing priced, no template error",
      stb["slots"] == 45 and stb["coverage"] == "partial" and unknown(bad, ID["ecco_next_day_minimum_import_rate"]) and not bad.errors, str(stb) + str(bad.errors[:2]))
dt = fresh(tomorrow=slots_for_day("2026-12-20", as_text=False))
check("slot times given as datetime objects (what the integration's state carries) are read like text: full", dt.state(BID["ecco_next_day_tariff_ready"]) == "on")
tz_off = slots_for_day("2026-12-20")
for r in tz_off:
    for k in ("start", "end"):
        r[k] = datetime.fromisoformat(r[k]).astimezone(ZoneInfo("Europe/Paris")).isoformat()
check("slot times with another UTC offset (the same instants) are read by instant: full", fresh(tomorrow=tz_off).state(BID["ecco_next_day_tariff_ready"]) == "on")
check("the export direction follows the same rule (a hole in tomorrow's export list: partial, off, no price)",
      (lambda x: x.state(BID["ecco_next_day_export_tariff_ready"]) == "off" and unknown(x, ID["ecco_next_day_minimum_export_rate"])
       and x.attr(ID["ecco_next_day_export_slots"], "stats")["coverage"] == "partial")(fresh(export_tomorrow=slots_for_day("2026-12-20", lambda s: 0.12, drop={7}))))

# ===========================================================================
print("")
print("[4] today's cheapest / dearest / band from the day event; Unknown or unavailable instead of a guess")
# ===========================================================================
w = fresh()
check("today's cheapest and dearest import rate come from the day list: 7.5 and 35 p/kWh (the integration's min_rate / max_rate attributes are not needed)",
      num(w, ID["ecco_today_cheap_import_rate"]) == 7.5 and num(w, ID["ecco_today_peak_import_rate"]) == 35.0)
check("the core says full with 48 of 48", w.state(ID["ecco_today_import_rates"]) == "full" and w.attr(ID["ecco_today_import_rates"], "stats")["slots"] == 48)
check("band at 08:00 (28 p) is Standard; the delivered cost is 7.5 / 0.9 = 8.3333 p; the margin is 35 - 8.3333 = 26.6667 p; the spread is 28 - 12 = 16 p",
      w.state(ID["ecco_tariff_band"]) == "Standard" and num(w, ID["ecco_cheap_energy_delivered_cost"]) == 8.3333 and num(w, ID["ecco_peak_avoidance_margin"]) == 26.6667
      and num(w, ID["ecco_import_export_spread"]) == 16.0, f'{w.state(ID["ecco_tariff_band"])} {w.state(ID["ecco_cheap_energy_delivered_cost"])} {w.state(ID["ecco_peak_avoidance_margin"])}')
for cur, band in ((0.075, "Cheap"), (0.35, "Peak"), (0.2, "Standard")):
    wb = fresh(cur=cur)
    check(f"band for a current rate of {cur * 100:g} p is {band}", wb.state(ID["ecco_tariff_band"]) == band, wb.state(ID["ecco_tariff_band"]))
check("Free Power Now is off at 28 p and ON at 0 p (threshold 0)", w.state(BID["ecco_free_power_now"]) == "off" and fresh(cur=0.0).state(BID["ecco_free_power_now"]) == "on")
check("Tariff Charge Opportunity is ON at 7.5 p now with a 35 p peak (35 - 8.33 >= 5 p) and OFF at 28 p now (35 - 31.1 < 5 p)",
      fresh(cur=0.075).state(BID["ecco_tariff_charge_opportunity"]) == "on" and w.state(BID["ecco_tariff_charge_opportunity"]) == "off")
check("Tariff Charge Opportunity stays OFF when grid charging is not allowed",
      fresh(cur=0.075, extra={"input_boolean.ecco_grid_charging_enabled": "off"}).state(BID["ecco_tariff_charge_opportunity"]) == "off")
gap_today = fresh(today=slots_for_day("2026-12-19", drop={30}))
check("a hole in TODAY's list: partial, no cheapest, no dearest (unavailable), band Unknown, delivered cost and margin unavailable, no charge opportunity; nothing guessed",
      gap_today.state(ID["ecco_today_import_rates"]) == "partial" and gap_today.state(ID["ecco_today_cheap_import_rate"]) == "unavailable"
      and gap_today.state(ID["ecco_today_peak_import_rate"]) == "unavailable" and gap_today.state(ID["ecco_tariff_band"]) == "Unknown"
      and gap_today.state(ID["ecco_cheap_energy_delivered_cost"]) == "unavailable" and gap_today.state(ID["ecco_peak_avoidance_margin"]) == "unavailable"
      and fresh(cur=0.075, today=slots_for_day("2026-12-19", drop={30})).state(BID["ecco_tariff_charge_opportunity"]) == "off")
no_eff = fresh(extra={"input_number.ecco_round_trip_efficiency": "unavailable"})
check("without the round-trip efficiency the delivered cost and the margin are unavailable, the band still reads",
      no_eff.state(ID["ecco_cheap_energy_delivered_cost"]) == "unavailable" and no_eff.state(ID["ecco_peak_avoidance_margin"]) == "unavailable" and no_eff.state(ID["ecco_tariff_band"]) == "Standard")

# ===========================================================================
print("")
print("[5] restart and reload: nothing waits for a tick; unreadable lists are unavailable, never 0 slots")
# ===========================================================================
w = World(STATE_TEXT, start="2026-12-19 08:00:00")
check("a start with NO Octopus entity at all: every entity of the layer reads unavailable or unknown, none reads a number, and the ready flags are off",
      all(w.state(i) in ("unavailable", "unknown", "Unknown", "None") for k, i in {**ID}.items() if k not in ("ecco_next_day_import_slots", "ecco_next_day_export_slots"))
      and w.state(ID["ecco_next_day_import_slots"]) == "unavailable" and w.state(ID["ecco_next_day_export_slots"]) == "unavailable"
      and w.state(BID["ecco_next_day_tariff_ready"]) == "off" and w.state(BID["ecco_next_day_export_tariff_ready"]) == "off", str({k: w.state(i) for k, i in ID.items()}))
check("... and the 0 slots reading of the old layer is gone: an unreadable list is unavailable, not 0", w.state(ID["ecco_next_day_export_slots"]) != "0")
w.put(IMP_CUR, "0.28")
check("the integration's current rate appears: the import rate reads at once (no five-minute tick)", num(w, ID["ecco_import_rate"]) == 28.0)
w.put(IMP_DAY, "2026-12-19T08:00:01+00:00", event_attrs(slots_for_day("2026-12-19")))
w.put(IMP_TOM, "2026-12-19T08:00:02+00:00", event_attrs(slots_for_day("2026-12-20")))
check("the day events appear: today's cheapest, dearest, band, tomorrow's minimum and maximum and the ready flag all follow at once",
      num(w, ID["ecco_today_cheap_import_rate"]) == 7.5 and w.state(ID["ecco_tariff_band"]) == "Standard" and num(w, ID["ecco_next_day_maximum_import_rate"]) == 35.0
      and w.state(BID["ecco_next_day_tariff_ready"]) == "on")
w.reload()
check("a template reload renders everything again from the states already there: nothing is left unknown", num(w, ID["ecco_today_peak_import_rate"]) == 35.0
      and w.state(BID["ecco_next_day_tariff_ready"]) == "on" and num(w, ID["ecco_import_rate"]) == 28.0)
w.put(IMP_TOM, "unavailable", {})
check("the integration's tomorrow event goes unavailable (no list): the slots entity is unavailable, the ready flag is off, minimum and maximum are unavailable",
      w.state(ID["ecco_next_day_import_slots"]) == "unavailable" and w.state(BID["ecco_next_day_tariff_ready"]) == "off"
      and w.state(ID["ecco_next_day_minimum_import_rate"]) == "unavailable")
check("no template error in any restart or reload scenario", not w.errors, str(w.errors[:3]))

# ===========================================================================
print("")
print("[6] the price contract for the Gentle charge cost: sensor.ecco_import_rates_ahead")
# ===========================================================================
w = fresh()
A = ID["ecco_import_rates_ahead"]
pub, est = w.attr(A, "published"), w.attr(A, "estimated")
check("state partial (today published, tomorrow one slot); the unit is p/kWh; counts say today 48, tomorrow 1 of 48",
      w.state(A) == "partial" and w.attr(A, "unit") == "p/kWh" and w.attr(A, "today_slots") == 48 and w.attr(A, "tomorrow_slots") == 1
      and w.attr(A, "tomorrow_expected_slots") == 48 and w.attr(A, "today_coverage") == "full" and w.attr(A, "tomorrow_coverage") == "partial")
check("published: 49 slots (today 48, tomorrow's one) as {s, e, p} in epoch seconds and p/kWh, ascending, 1800 s long, prices 7.5 / 28 / 35",
      isinstance(pub, list) and len(pub) == 49 and all(set(q) == {"s", "e", "p"} for q in pub) and [q["s"] for q in pub] == sorted(q["s"] for q in pub)
      and all(q["e"] - q["s"] == 1800 for q in pub) and {q["p"] for q in pub} == {7.5, 28.0, 35.0}, str(pub[:2]))
day0 = datetime(2026, 12, 19, tzinfo=ZONE).timestamp()
check("the first published slot starts at local midnight today and the last published slot is tomorrow 00:00 to 00:30",
      pub[0]["s"] == day0 and pub[-1]["s"] == day0 + 86400 and pub[-1]["e"] == day0 + 86400 + 1800)
check("estimated: the 47 half-hours of tomorrow that are NOT published (00:30 to 24:00), priced from TODAY's same hours, labelled",
      isinstance(est, list) and len(est) == 47 and est[0]["s"] == day0 + 86400 + 1800 and est[-1]["e"] == day0 + 2 * 86400
      and all(q["p"] == next(t["p"] for t in pub if t["s"] == q["s"] - 86400) for q in est)
      and w.attr(A, "estimate_reason") == "OK" and w.attr(A, "estimate_label") == "Estimate, today's rates")
check("an estimated slot is never also published (no half-hour is listed twice)", not ({q["s"] for q in est} & {q["s"] for q in pub}))
night = [q for q in est if day0 + 86400 + 1800 <= q["s"] < day0 + 86400 + 5.5 * 3600]
check("the night window of tomorrow 00:30 to 05:30 is ten estimated half-hours at 7.5 p (what the Gentle charge cost walks)", len(night) == 10 and {q["p"] for q in night} == {7.5})
size = len(json.dumps({"published": pub, "estimated": est}))
check("the two lists stay far below Home Assistant's 16 KB attribute limit (a 25 h day too)", size < 9000, str(size))
w = fresh(tomorrow=slots_for_day("2026-12-20"))
check("tomorrow complete: state complete, no estimate (reason NOT_NEEDED, label empty), 96 published slots",
      w.state(A) == "complete" and w.attr(A, "estimated") == [] and w.attr(A, "estimate_reason") == "NOT_NEEDED" and w.attr(A, "estimate_label") == ""
      and len(w.attr(A, "published")) == 96)
w = fresh(tomorrow=[])
check("tomorrow with NO slot: state partial, today published, the whole of tomorrow estimated (48 slots, tariff code of tomorrow unchecked)",
      w.state(A) == "partial" and len(w.attr(A, "estimated")) == 48 and w.attr(A, "tomorrow_coverage") == "none")
w = fresh(extra={IMP_TOM: ("2026-12-19T07:53:49+00:00", event_attrs(slots_for_day("2026-12-20")[:1], code="E-1R-TEST-B"))})
check("a DIFFERENT tariff code tomorrow: no estimate (a charge cost would be a guess), reason TARIFF_CODE_DIFFERS, label empty",
      w.attr(A, "estimated") == [] and w.attr(A, "estimate_reason") == "TARIFF_CODE_DIFFERS" and w.attr(A, "estimate_label") == "")
w = fresh(today=slots_for_day("2026-12-19", drop={44}))
check("TODAY incomplete: no estimate (the same hours cannot be read), reason TODAY_INCOMPLETE; today's published slots are still listed",
      w.attr(A, "estimated") == [] and w.attr(A, "estimate_reason") == "TODAY_INCOMPLETE" and len(w.attr(A, "published")) == 47 + 1)
w = fresh(start="2027-03-27 12:00:00", today=slots_for_day("2027-03-27"), tomorrow=slots_for_day("2027-03-28")[:1])
check("tomorrow is a different length (23 h against 24 h): no estimate, reason DAY_LENGTH_DIFFERS (wall-clock hours would not line up)",
      w.attr(A, "estimated") == [] and w.attr(A, "estimate_reason") == "DAY_LENGTH_DIFFERS")
w = fresh(today=[], tomorrow=[])
check("no rates at all: state none, nothing published, nothing estimated (Not available)",
      w.state(A) == "none" and w.attr(A, "published") == [] and w.attr(A, "estimated") == [] and w.attr(A, "estimate_reason") == "TODAY_INCOMPLETE")
w = World(STATE_TEXT, start="2026-12-19 08:00:00")
check("with neither event readable the contract sensor is unavailable (not 'none')", w.state(A) == "unavailable")
big = fresh(start="2027-10-30 12:00:00", today=slots_for_day("2027-10-30"), tomorrow=slots_for_day("2027-10-31"))
check("a 25 h tomorrow: 98 published slots in total, a complete day, JSON size of both lists under 9 KB",
      len(big.attr(A, "published")) == 48 + 50 and len(json.dumps(big.attr(A, "published"))) < 9000)

# ===========================================================================
print("")
print("[7] the midnight rollover and the unavailable current rate")
# ===========================================================================
w = fresh(start="2026-12-20 00:05:00", today=slots_for_day("2026-12-19"), tomorrow=slots_for_day("2026-12-20"))
check("just after midnight, with the integration still holding YESTERDAY's list as 'today': today's cheapest, dearest and band are not read from the wrong day (unavailable / Unknown)",
      w.state(ID["ecco_today_import_rates"]) == "none" and w.state(ID["ecco_today_cheap_import_rate"]) == "unavailable" and w.state(ID["ecco_tariff_band"]) == "Unknown")
check("... and tomorrow reads none, not the list that is really today's",
      w.state(ID["ecco_next_day_import_slots"]) == "0" and w.state(BID["ecco_next_day_tariff_ready"]) == "off")
w.put(IMP_DAY, "2026-12-20T00:06:00+00:00", event_attrs(slots_for_day("2026-12-20")))
w.put(IMP_TOM, "2026-12-20T00:06:00+00:00", event_attrs([]))
check("the integration refreshes: today's values return at once", num(w, ID["ecco_today_cheap_import_rate"]) == 7.5 and w.state(ID["ecco_tariff_band"]) == "Standard")
w = fresh(start="2026-12-19 18:00:00", cur=0.35)
check("at 18:00 with a 35 p current rate the band is Peak and the next import rate is the 18:30 slot (35 p)", w.state(ID["ecco_tariff_band"]) == "Peak"
      and num(w, ID["ecco_next_import_rate"]) == 35.0)
w.advance(60 * 60)              # 19:00: no change of any Octopus entity; the minute refresh alone moves the next rate (a template that reads now())
check("an hour later with NO Octopus change the next import rate follows the clock (19:30 slot, 28 p): the entity re-renders by time alone", num(w, ID["ecco_next_import_rate"]) == 28.0,
      w.state(ID["ecco_next_import_rate"]))
w.put(IMP_CUR, "unavailable")
check("the current rate goes unavailable: import rate, spread and the band read unavailable / Unknown, Free Power Now is off, no charge opportunity",
      w.state(ID["ecco_import_rate"]) == "unavailable" and w.state(ID["ecco_import_export_spread"]) == "unavailable" and w.state(ID["ecco_tariff_band"]) == "Unknown"
      and w.state(BID["ecco_free_power_now"]) == "off" and w.state(BID["ecco_tariff_charge_opportunity"]) == "off")
check("no template error in the whole suite", not w.errors, str(w.errors[:3]))

# ===========================================================================
print("")
print("[8] mutants: each breach of the honesty rules is caught by the behaviour checks (the suite is not vacuous)")
# ===========================================================================
def mutate_all(uid: str, find: str, put: str) -> str:
    """The state-based package text with `find` replaced by `put` in EVERY template of one entity (state, availability, attributes), made on the parsed document."""
    blocks = copy.deepcopy(STATE_BLOCKS)
    hits = 0

    def sub(v):
        nonlocal hits
        if isinstance(v, str) and find in v:
            hits += 1
            return v.replace(find, put)
        if isinstance(v, dict):
            return {k: sub(x) for k, x in v.items()}
        return v
    for blk in blocks:
        for items in blk.values():
            for i, e in enumerate(items):
                if e.get("unique_id") == uid:
                    items[i] = sub(e)
    assert hits >= 1, (uid, find)
    return yaml.safe_dump({"template": blocks}, sort_keys=False, allow_unicode=True, width=10 ** 9)


def behaviour(text: str) -> dict:
    """Six facts that make the layer honest, measured on a package text."""
    global STATE_TEXT
    saved, STATE_TEXT = STATE_TEXT, text
    try:
        out = {}
        h = fresh(tomorrow=slots_for_day("2026-12-20", drop={20}))
        out["hole_is_partial"] = h.state(BID["ecco_next_day_tariff_ready"]) == "off" and h.attr(ID["ecco_next_day_import_slots"], "stats")["coverage"] == "partial"
        w = fresh()
        out["partial_prices_nothing"] = unknown(w, ID["ecco_next_day_minimum_import_rate"]) and unknown(w, ID["ecco_next_day_maximum_import_rate"])
        d = fresh(start="2027-10-30 12:00:00", today=slots_for_day("2027-10-30"), tomorrow=slots_for_day("2027-10-31")[:48])
        out["long_day_needs_50"] = d.state(BID["ecco_next_day_tariff_ready"]) == "off"
        c = fresh(extra={IMP_TOM: ("2026-12-19T07:53:49+00:00", event_attrs(slots_for_day("2026-12-20")[:1], code="E-1R-TEST-B"))})
        out["code_differs_no_estimate"] = c.attr(ID["ecco_import_rates_ahead"], "estimated") == []
        g = fresh(start="2026-12-19 08:15:00", today=slots_for_day("2026-12-19", drop={17}))
        out["gap_gives_no_next_rate"] = unknown(g, ID["ecco_next_import_rate"])
        tdy = fresh(today=slots_for_day("2026-12-19", drop={44}))
        out["today_hole_no_cheapest"] = tdy.state(ID["ecco_today_cheap_import_rate"]) == "unavailable" and tdy.state(ID["ecco_tariff_band"]) == "Unknown"
        return out
    finally:
        STATE_TEXT = saved


good = behaviour(STATE_TEXT)
check("the real package has all six honesty properties", all(good.values()), str(good))
CONTIG = "{%- if s <= c.cur + 1 and e > c.cur -%}{%- set c.cur = e -%}{%- endif -%}"
MUT = {
    "coverage ignores holes (a gap is bridged)": (mutate_all("ecco_next_day_import_slots", CONTIG, "{%- set c.cur = e if e > c.cur else c.cur -%}"), "hole_is_partial"),
    "the next-day minimum is priced from a partial list": (mutate_all("ecco_next_day_import_slots", "(full and c.lo is number)", "(c.lo is number)"), "partial_prices_nothing"),
    "the day is assumed to be 24 h long": (mutate_all("ecco_next_day_import_slots", "{%- set t1 = as_timestamp(day0 + timedelta(days=1)) -%}", "{%- set t1 = t0 + 86400 -%}"), "long_day_needs_50"),
    "an estimate is made when the tariff code differs": (mutate_all("ecco_import_rates_ahead", "ca != cb", "False"), "code_differs_no_estimate"),
    "the next rate is the next published slot even across a gap": (mutate_all("ecco_next_import_rate", "((s - k.cur_end) | abs) <= 1", "(s - k.cur_end) >= -1"), "gap_gives_no_next_rate"),
    "today's cheapest is read from a list with a hole": (mutate_all("ecco_today_import_rates", "(full and c.lo is number)", "(c.lo is number)"), "today_hole_no_cheapest"),
}
for what, (mutated, prop) in MUT.items():
    got = behaviour(mutated)
    check(f"mutant caught: {what} (property {prop} is lost)", mutated != STATE_TEXT and not got[prop], str(got))

print("")
if FAILURES:
    print(f"FAILED: {len(FAILURES)} check(s)")
    for f in FAILURES:
        print(f"  - {f}")
    sys.exit(1)
print("All ECCO tariff layer checks passed.")
print("These prove the package against the offline model of Home Assistant in _time_trust_sim.py; nothing was installed and nothing was read from a real instance.")
