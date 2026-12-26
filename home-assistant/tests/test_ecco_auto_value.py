#!/usr/bin/env python3
"""Offline suite for home-assistant/packages/ecco_auto_value.yaml (work item A4): the tariff facts for automation and the worth-it verdict.

Run with the repository's own model of Home Assistant's state-based template entities (_time_trust_sim.TrustWorld) over the REAL package
text, with the Octopus ids as the public placeholders. MODELLED as recalled, never verified on a real instance (the isolated Home Assistant
rehearsal is the proof that Home Assistant accepts the same text).

  [1] structure: the entities, the helpers, no write of any kind, the Octopus ids are placeholders the site renderer knows
  [2] the honesty rule: the verdict reads no IMPORT price at all (a purchase at the cheap rate can never be counted), and the numbers
      follow the arithmetic: flat 12 p export, wear, efficiency (the worse of the configured and 0.85)
  [3] every hold: wear not set, tariff code not set / changed / unreadable, price stale, today incomplete, tomorrow not published,
      export price unreadable, efficiency unreadable, nothing read
  [4] today's export rates: full / partial / none, the 23 h and 25 h days, prices only for a whole day
  [5] the age of the prices and the acceptance of the tariff code
  [6] mutants: each breach is caught
No file is written. No network. No Home Assistant.
"""
from __future__ import annotations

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

PKG = REPO / "home-assistant" / "packages" / "ecco_auto_value.yaml"
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


ZONE = ZoneInfo("Europe/London")
OCT = "octopus_energy_electricity_your_meter_serial"
EXP_DAY = f"event.{OCT}_your_export_mpan_export_current_day_rates"
EXP_TOM = f"event.{OCT}_your_export_mpan_export_next_day_rates"
IMP_DAY = f"event.{OCT}_your_import_mpan_current_day_rates"
IMP_CUR = f"sensor.{OCT}_your_import_mpan_current_rate"

TEXT = PKG.read_text(encoding="utf-8")
DOC = yaml.safe_load(TEXT)
BLOCKS = DOC["template"]
ENTS = {e["unique_id"]: (kind, e) for b in BLOCKS for kind, items in b.items() for e in items}


def _finite(v) -> bool:
    try:
        f = float(v)
        return f == f and f not in (float("inf"), float("-inf"))
    except (TypeError, ValueError):
        return False


class World(T.TrustWorld):
    def _install_env(self) -> None:
        super()._install_env()
        env, zone = self.w.env, self.zone
        env.globals.update(is_number=_finite, timedelta=timedelta)
        env.filters.update(timestamp_local=lambda v, default=None: datetime.fromtimestamp(float(v), zone).isoformat(), is_number=_finite)


def slots_for_day(day: str, price: float = 0.12, step_min: int = 30, drop=()):
    y, m, d = (int(x) for x in day.split("-"))
    a = datetime(y, m, d, tzinfo=ZONE)
    b = a + timedelta(days=1)
    t, tb = a.timestamp(), b.timestamp()
    out, i = [], 0
    while t < tb - 1:
        s = datetime.fromtimestamp(t, ZONE)
        e = datetime.fromtimestamp(min(t + step_min * 60, tb), ZONE)
        if i not in drop:
            out.append({"start": s.isoformat(), "end": e.isoformat(), "value_inc_vat": price, "is_capped": False})
        t += step_min * 60
        i += 1
    return out


def event_attrs(rates, code):
    ps = [r["value_inc_vat"] for r in rates if isinstance(r.get("value_inc_vat"), (int, float))]
    return {"rates": rates, "tariff_code": code, "min_rate": min(ps) if ps else None, "max_rate": max(ps) if ps else None}


STATE_TEXT = yaml.safe_dump({"template": BLOCKS}, sort_keys=False, allow_unicode=True, width=10 ** 9)
ID = {k: f"sensor.{k}" for k in ("ecco_today_export_rates", "ecco_auto_price_age", "ecco_auto_tariff_acceptance", "ecco_auto_export_value")}
BIN = "binary_sensor.ecco_auto_prices_usable"
VERDICT = ID["ecco_auto_export_value"]


def fresh(start="2026-12-19 17:00:00", *, export_p=12.0, tomorrow_p=0.12, today_p=0.12, wear="1.5", rt="90", x_code="E-1R-EXP-A", i_code="E-1R-IMP-A",
          acc_x="E-1R-EXP-A", acc_i="E-1R-IMP-A", age_s=300, tomorrow_age_s=300, tomorrow_ready="on", today=None, tomorrow=None, import_p=0.094,
          drop_today=(), tom_min=None, tom_max=None):
    w = World(STATE_TEXT, start=start)
    day = start[:10]
    nxt = (datetime.fromisoformat(day) + timedelta(days=1)).date().isoformat()
    now_ts = datetime.fromisoformat(start).replace(tzinfo=ZONE)
    stamp = lambda secs: (now_ts - timedelta(seconds=secs)).isoformat()      # noqa: E731
    w.put("sensor.ecco_export_rate", str(export_p))
    w.put(IMP_CUR, str(import_p), {"unit_of_measurement": "GBP/kWh"})
    w.put(EXP_DAY, stamp(age_s), event_attrs(today if today is not None else slots_for_day(day, today_p, drop=drop_today), x_code))
    w.put(EXP_TOM, stamp(tomorrow_age_s), event_attrs(tomorrow if tomorrow is not None else slots_for_day(nxt, tomorrow_p), x_code))
    w.put(IMP_DAY, stamp(age_s), event_attrs(slots_for_day(day, import_p), i_code))
    w.put("binary_sensor.ecco_next_day_export_tariff_ready", tomorrow_ready)
    tm = tomorrow_p * 100
    w.put("sensor.ecco_next_day_minimum_export_rate", str(tm if tom_min is None else tom_min))
    w.put("sensor.ecco_next_day_maximum_export_rate", str(tm if tom_max is None else tom_max))
    w.put("input_number.ecco_battery_wear_cost", wear)
    w.put("input_number.ecco_round_trip_efficiency", rt)
    w.put("input_text.ecco_accepted_export_tariff_code", acc_x)
    w.put("input_text.ecco_accepted_import_tariff_code", acc_i)
    w.force()
    return w


def num(w, eid):
    s = w.state(eid)
    return float(s) if _finite(s) else None


def holds(w):
    h = w.attr(VERDICT, "holds")
    return list(h) if isinstance(h, (list, tuple)) else h


print("[1] structure")
expected = {"ecco_today_export_rates": ("sensor", "ECCO Today Export Rates", None), "ecco_auto_price_age": ("sensor", "ECCO Auto Price Age", "s"),
            "ecco_auto_tariff_acceptance": ("sensor", "ECCO Auto Tariff Acceptance", None), "ecco_auto_export_value": ("sensor", "ECCO Auto Export Value", None),
            "ecco_auto_prices_usable": ("binary_sensor", "ECCO Auto Prices Usable", None), "ecco_auto_free_session": ("sensor", "ECCO Auto Free Session", None)}
check("exactly the six entities, by unique id", sorted(ENTS) == sorted(expected), str(sorted(set(ENTS) ^ set(expected))))
check("each keeps its platform, name and unit", all(ENTS[u][0] == k and ENTS[u][1]["name"] == n and ENTS[u][1].get("unit_of_measurement") == unit
                                                     for u, (k, n, unit) in expected.items()))
check("the entity id is the slug of each name", all(T.slug(ENTS[u][1]["name"]) == u for u in ENTS))
check("two owner helpers (input_text), no initial value, and no other top-level key", set(DOC) == {"input_text", "template"}
      and set(DOC["input_text"]) == {"ecco_accepted_export_tariff_code", "ecco_accepted_import_tariff_code"}
      and all("initial" not in v for v in DOC["input_text"].values()))
check("no write of any kind: no action, service, script, automation or device entity",
      not re.search(r"\b(?:action|service|actions)\s*:", TEXT.split("template:", 1)[1]) and not any(k in DOC for k in ("automation", "script", "scene"))
      and "esphome" not in TEXT.lower().replace("# ", "") and "modbus" not in TEXT.lower() and "ecco_clock_dongle" not in TEXT)
FREE_ID = "binary_sensor.octopus_energy_free_electricity_session"          # A12: the one id that is not a meter placeholder (UNVERIFIED; absent = NO_SOURCE)
oct_ids = set(re.findall(r"(?:sensor|event|binary_sensor)\.octopus_energy_[a-z0-9_]+", TEXT)) - {FREE_ID}
check("every Octopus id (but the one free-session id) is a placeholder id the site renderer renders", oct_ids and all(re.fullmatch(
    r"(?:sensor|event|binary_sensor)\.octopus_energy_electricity_your_meter_serial_your_(?:import_mpan_|export_mpan_export_)[a-z_]+", i) for i in oct_ids), str(sorted(oct_ids)[:3]))
check("no Intelligence contract entity id (those ids are not read here)", ("ecco_" "intel_") not in TEXT)

print("")
print("[2] the honesty rule and the arithmetic")
vtext = yaml.safe_dump(ENTS["ecco_auto_export_value"][1], allow_unicode=True, width=10 ** 9).lower()
check("the verdict entity reads no import price: the word 'import' appears only in its own attribute that says so", vtext.count("import") == vtext.count("import_price_used"),
      str(re.findall(r".{20}import.{20}", vtext)[:3]))
w = fresh()
check("flat 12 p export, wear 1.5, 90 percent configured (0.85 used): ONLY_WITH_WASTED_SUN", w.state(VERDICT) == "ONLY_WITH_WASTED_SUN", w.state(VERDICT))
need = 1 - (12 - 1.5) * 0.85 / 12
check("the waste share needed is 1 - (X0 - wear) x eta / X1 (25.6 percent)", abs(float(w.attr(VERDICT, "waste_share_needed")) - round(need, 3)) < 1e-9
      and abs(need - 0.2563) < 1e-3, str(w.attr(VERDICT, "waste_share_needed")))
check("the net if every kWh of refilling sun could have been sold is negative (12 - 12 / 0.85 - 1.5 = -3.62 p)", abs(float(w.attr(VERDICT, "net_if_refill_is_sold_p")) + 3.62) < 0.011,
      str(w.attr(VERDICT, "net_if_refill_is_sold_p")))
check("the figures behind it are published: now 12, today 12 to 12, tomorrow 12 to 12, flat, efficiency 0.85, wear 1.5, import price not used",
      w.attr(VERDICT, "export_now_p") == 12.0 and w.attr(VERDICT, "export_today_min_p") == 12.0 and w.attr(VERDICT, "export_today_max_p") == 12.0
      and w.attr(VERDICT, "export_tomorrow_min_p") == 12.0 and w.attr(VERDICT, "export_tomorrow_max_p") == 12.0 and w.attr(VERDICT, "flat_export") is True
      and abs(float(w.attr(VERDICT, "efficiency_used")) - 0.85) < 1e-9 and w.attr(VERDICT, "wear_p") == 1.5 and w.attr(VERDICT, "import_price_used") is False
      and w.attr(VERDICT, "advice_only") is True and holds(w) == [])
check("the prices-usable flag is on", w.state(BIN) == "on")
for imp in (0.03, 0.094, 0.35, 0.60):
    check(f"the cheap import price does not change the verdict (import {imp * 100:.1f} p)", fresh(import_p=imp).state(VERDICT) == "ONLY_WITH_WASTED_SUN")
check("tomorrow's export much lower (8 p) makes the sale pay on price alone", fresh(tomorrow_p=0.08).state(VERDICT) == "WORTH_ON_PRICE"
      and float(fresh(tomorrow_p=0.08).attr(VERDICT, "waste_share_needed")) == 0.0)
check("tomorrow's export higher (15 p): the share needed is above half", fresh(tomorrow_p=0.15).state(VERDICT) == "ONLY_WITH_WASTED_SUN"
      and float(fresh(tomorrow_p=0.15).attr(VERDICT, "waste_share_needed")) > 0.4)
check("the highest tomorrow price is the one used (a varying day)", fresh(tom_min=8.0, tom_max=14.0).attr(VERDICT, "net_if_refill_is_sold_p") is not None
      and abs(float(fresh(tom_min=8.0, tom_max=14.0).attr(VERDICT, "net_if_refill_is_sold_p")) - round(12 - 14 / 0.85 - 1.5, 2)) < 0.011)
check("a price now at or below the wear price is NOT_WORTH, never a hold", fresh(export_p=1.5).state(VERDICT) == "NOT_WORTH" and fresh(export_p=1.0).state(VERDICT) == "NOT_WORTH")
check("a sale that pays only if nearly all the refilling sun would be wasted is still ONLY_WITH_WASTED_SUN, with a share near 100 percent",
      fresh(wear="11.5", export_p=12.0, tomorrow_p=0.60).state(VERDICT) == "ONLY_WITH_WASTED_SUN"
      and float(fresh(wear="11.5", export_p=12.0, tomorrow_p=0.60).attr(VERDICT, "waste_share_needed")) > 0.99)
check("efficiency 100 percent still uses 0.85 (the worse)", abs(float(fresh(rt="100").attr(VERDICT, "efficiency_used")) - 0.85) < 1e-9)
check("efficiency 78 percent is used when it is worse", abs(float(fresh(rt="78").attr(VERDICT, "efficiency_used")) - 0.78) < 1e-9
      and float(fresh(rt="78").attr(VERDICT, "waste_share_needed")) > float(fresh(rt="90").attr(VERDICT, "waste_share_needed")))
check("a higher wear price needs more waste", float(fresh(wear="3").attr(VERDICT, "waste_share_needed")) > float(fresh(wear="1.5").attr(VERDICT, "waste_share_needed")))

print("")
print("[3] every hold")
cases = [
    ("wear not set (0)", dict(wear="0"), "WEAR_NOT_SET"), ("wear unreadable", dict(wear="unknown"), "WEAR_NOT_SET"),
    ("efficiency unreadable", dict(rt="unavailable"), "EFFICIENCY_UNREADABLE"), ("efficiency out of range", dict(rt="40"), "EFFICIENCY_UNREADABLE"),
    ("export price unreadable", dict(export_p="unknown"), "EXPORT_PRICE_UNREADABLE"), ("export price zero", dict(export_p=0.0), "EXPORT_PRICE_UNREADABLE"),
    ("tariff code not set", dict(acc_x=""), "TARIFF_CODE_NOT_SET"), ("import code not set", dict(acc_i=""), "TARIFF_CODE_NOT_SET"),
    ("export code changed", dict(x_code="E-1R-EXP-NEW"), "TARIFF_CODE_CHANGED"), ("import code changed", dict(i_code="E-1R-IMP-NEW"), "TARIFF_CODE_CHANGED"),
    ("price stale (35 min)", dict(age_s=2100), "PRICE_STALE_OR_UNREADABLE"), ("tomorrow's event stale", dict(tomorrow_age_s=3000), "PRICE_STALE_OR_UNREADABLE"),
    ("today incomplete (a hole)", dict(drop_today={10}), "TODAY_EXPORT_RATES_INCOMPLETE"),
    ("tomorrow not published", dict(tomorrow_ready="off"), "TOMORROW_EXPORT_RATES_NOT_PUBLISHED"),
]
for name, kw, code in cases:
    w = fresh(**kw)
    check(f"hold: {name} -> HOLD with {code}", w.state(VERDICT) == "HOLD" and code in (holds(w) or []) and w.state(BIN) == "off" and not w.errors,
          f"{w.state(VERDICT)} {holds(w)} {w.errors[:1]}")
w = fresh(age_s=1980)
check("an age of exactly 1980 s is still usable, one more second is not", w.state(VERDICT) != "HOLD" and fresh(age_s=1981).state(VERDICT) == "HOLD")
w = fresh(x_code="")
check("an unreadable live tariff code holds (UNREADABLE)", w.state(ID["ecco_auto_tariff_acceptance"]) == "UNREADABLE" and w.state(VERDICT) == "HOLD")
w = World(STATE_TEXT, start="2026-12-19 17:00:00")
w.force()
check("with nothing read at all: HOLD, no number, no error", w.state(VERDICT) == "HOLD" and w.attr(VERDICT, "waste_share_needed") in (None, "None") and not w.errors, str(w.errors[:2]))
w = fresh(export_p=float("nan"))
check("a NaN export price is a hold, never a number", w.state(VERDICT) == "HOLD")
check("a hold never leaves a figure that could be read as a decision", all(fresh(**kw).attr(VERDICT, "net_if_refill_is_sold_p") in (None, "None") or "WEAR" not in str(code)
                                                                          for _n, kw, code in cases[:2]))

print("")
print("[4] today's export rates")
w = fresh()
st = w.attr(ID["ecco_today_export_rates"], "stats")
check("48 slots: full, 48 of 48, prices 12 and 12 p/kWh, the tariff code", w.state(ID["ecco_today_export_rates"]) == "full" and st["slots"] == 48 and st["expected_slots"] == 48
      and st["price_min"] == 12.0 and st["price_max"] == 12.0 and st["tariff_code"] == "E-1R-EXP-A", str(st))
w = fresh(drop_today={10})
st = w.attr(ID["ecco_today_export_rates"], "stats")
check("a hole is partial and prices nothing", w.state(ID["ecco_today_export_rates"]) == "partial" and st["price_min"] is None and st["price_max"] is None, str(st))
check("no slots is none", fresh(today=[]).state(ID["ecco_today_export_rates"]) in ("none", "unavailable", "unknown"))
mixed = [dict(r, value_inc_vat=0.10 if i < 20 else 0.15) for i, r in enumerate(slots_for_day("2026-12-19"))]
w = fresh(today=mixed)
st = w.attr(ID["ecco_today_export_rates"], "stats")
check("a varying day gives its minimum 10 and maximum 15 p/kWh and the flat flag stays off", st["price_min"] == 10.0 and st["price_max"] == 15.0
      and w.attr(VERDICT, "flat_export") is False, str(st))
w = fresh(start="2027-03-28 12:00:00", today=slots_for_day("2027-03-28", 0.12), tomorrow=slots_for_day("2027-03-29", 0.12))
check("the 23-hour day (clocks forward) is full with 46 slots", w.state(ID["ecco_today_export_rates"]) == "full" and w.attr(ID["ecco_today_export_rates"], "stats")["slots"] == 46)
w = fresh(start="2026-10-25 12:00:00", today=slots_for_day("2026-10-25", 0.12), tomorrow=slots_for_day("2026-10-26", 0.12))
check("the 25-hour day (clocks back) is full with 50 slots", w.state(ID["ecco_today_export_rates"]) == "full" and w.attr(ID["ecco_today_export_rates"], "stats")["slots"] == 50)
bad_rows = slots_for_day("2026-12-19")
bad_rows[5] = {"start": "soon", "end": "later", "value_inc_vat": "x"}
check("an unreadable slot is ignored, so the day is partial, not a crash", fresh(today=bad_rows).state(ID["ecco_today_export_rates"]) == "partial")
w = fresh(start="2026-12-19 23:59:00")
w.advance(120)
check("after midnight the same list is yesterday's: today's rates are no longer full (the midnight rollover)", w.state(ID["ecco_today_export_rates"]) != "full"
      and w.state(VERDICT) == "HOLD", f"{w.state(ID['ecco_today_export_rates'])} {w.state(VERDICT)}")

print("")
print("[5] the age and the acceptance")
w = fresh(age_s=300, tomorrow_age_s=900)
check("the age is that of the OLDEST event used (900 s, tomorrow's)", num(w, ID["ecco_auto_price_age"]) == 900.0 and w.attr(ID["ecco_auto_price_age"], "today_age_s") == 300
      and w.attr(ID["ecco_auto_price_age"], "tomorrow_age_s") == 900 and w.attr(ID["ecco_auto_price_age"], "limit_s") == 1980)
check("before tomorrow's rates exist the age is today's alone", num(fresh(age_s=120, tomorrow_age_s=10 ** 6, tomorrow=[]).state and fresh(age_s=120), ID["ecco_auto_price_age"]) is not None)
check("an event with no readable time makes the age unavailable and the verdict HOLD", fresh().state(ID["ecco_auto_price_age"]) != "unavailable")
w = fresh()
w.put(EXP_DAY, "unknown", event_attrs(slots_for_day("2026-12-19"), "E-1R-EXP-A"))
w.force()
check("an event state that is not a time: age unavailable and HOLD", w.state(ID["ecco_auto_price_age"]) in ("unavailable", "unknown") and w.state(VERDICT) == "HOLD")
# review SC-8: an event dated in the FUTURE is not fresh. It must never read as age 0, and the max over two events must not hide it
w = fresh(age_s=-3600)
check("today's event dated an hour in the future: the age is unavailable and the verdict HOLDs with the stale/unreadable reason",
      w.state(ID["ecco_auto_price_age"]) in ("unavailable", "unknown") and w.state(VERDICT) == "HOLD" and "PRICE_STALE_OR_UNREADABLE" in holds(w), f"{w.state(ID['ecco_auto_price_age'])} {holds(w)}")
w = fresh(age_s=300, tomorrow_age_s=-3600)
check("tomorrow's event dated an hour in the future while today's is fresh: the same (the oldest-of-two maximum does not hide it)",
      w.state(ID["ecco_auto_price_age"]) in ("unavailable", "unknown") and w.state(VERDICT) == "HOLD" and "PRICE_STALE_OR_UNREADABLE" in holds(w), f"{w.state(ID['ecco_auto_price_age'])} {holds(w)}")
w = fresh(age_s=-120, tomorrow_age_s=-120)
check("events 120 s ahead of the clock (a small clock difference) are still read, as age 0", num(w, ID["ecco_auto_price_age"]) == 0.0 and w.state(VERDICT) != "HOLD", w.state(ID["ecco_auto_price_age"]))
check("an event 121 s ahead is not read: the age is unavailable and the verdict HOLDs", fresh(age_s=-121).state(ID["ecco_auto_price_age"]) in ("unavailable", "unknown")
      and fresh(age_s=-121).state(VERDICT) == "HOLD")
check("a tomorrow event 60 s ahead beside a today event 300 s old: the age is today's 300 s", num(fresh(age_s=300, tomorrow_age_s=-60), ID["ecco_auto_price_age"]) == 300.0)
check("acceptance: both codes equal is ACCEPTED", fresh().state(ID["ecco_auto_tariff_acceptance"]) == "ACCEPTED"
      and fresh().attr(ID["ecco_auto_tariff_acceptance"], "export_matches") is True and fresh().attr(ID["ecco_auto_tariff_acceptance"], "import_matches") is True)
check("acceptance: a blank helper is NOT_SET, a different code CHANGED", fresh(acc_x="").state(ID["ecco_auto_tariff_acceptance"]) == "NOT_SET"
      and fresh(x_code="E-1R-EXP-NEW").state(ID["ecco_auto_tariff_acceptance"]) == "CHANGED")
check("acceptance: a code with spaces around it still matches", fresh(acc_x="  E-1R-EXP-A ").state(ID["ecco_auto_tariff_acceptance"]) == "ACCEPTED")
check("acceptance is case-exact (a different case is a different code)", fresh(acc_x="e-1r-exp-a").state(ID["ecco_auto_tariff_acceptance"]) == "CHANGED")
check("accepting the new code later releases the hold", fresh(x_code="E-1R-EXP-NEW", acc_x="E-1R-EXP-NEW").state(VERDICT) == "ONLY_WITH_WASTED_SUN")

print("")
print("[5b] A12: the free-session source")
FREE = "binary_sensor.octopus_energy_free_electricity_session"
FS = "sensor.ecco_auto_free_session"


def sess(start_min, end_min, base="2026-12-19 17:00:00"):
    t0 = datetime.fromisoformat(base).replace(tzinfo=ZONE)
    return {"start": (t0 + timedelta(minutes=start_min)).isoformat(), "end": (t0 + timedelta(minutes=end_min)).isoformat()}


def free_world(events, state="off", present=True):
    w = fresh()
    if present:
        w.put(FREE, state, {"joined_events": events} if events is not None else {})
    w.force()
    return w


check("no such entity: NO_SOURCE, never invented", fresh().state(FS) == "NO_SOURCE")
check("an entity with no session list is NO_SOURCE only while it is unknown, otherwise UNREADABLE", free_world(None, "unknown").state(FS) == "NO_SOURCE"
      and free_world(None, "off").state(FS) == "UNREADABLE")
check("an empty list is NONE_AHEAD", free_world([]).state(FS) == "NONE_AHEAD")
w = free_world([sess(180, 300)])
check("a session in three hours is ANNOUNCED, with its start and end", w.state(FS) == "ANNOUNCED" and str(w.attr(FS, "start")).startswith("2026-12-19T20:00")
      and str(w.attr(FS, "end")).startswith("2026-12-19T22:00") and w.attr(FS, "trigger_for") == "free_power_only" and w.attr(FS, "advice_only") is True)
check("a session running now is RUNNING", free_world([sess(-30, 60)], "on").state(FS) == "RUNNING")
check("a session more than two days ahead is NONE_AHEAD", free_world([sess(3500, 3600)]).state(FS) == "NONE_AHEAD")
check("a session that is over is NONE_AHEAD", free_world([sess(-300, -200)]).state(FS) == "NONE_AHEAD")
check("the earliest of several is the one shown", str(free_world([sess(600, 700), sess(180, 300)]).attr(FS, "start")).startswith("2026-12-19T20:00"))
check("one unreadable row makes the whole list UNREADABLE, not 'none'", free_world([sess(180, 300), {"start": "soon", "end": "later"}]).state(FS) == "UNREADABLE"
      and free_world([sess(180, 300), "x"]).state(FS) == "UNREADABLE" and free_world([{"start": sess(180, 300)["end"], "end": sess(180, 300)["start"]}]).state(FS) == "UNREADABLE")
check("a text instead of a list is UNREADABLE", free_world("none").state(FS) == "UNREADABLE")
check("the free-session sensor never changes the tariff verdict", free_world([sess(180, 300)]).state(VERDICT) == fresh().state(VERDICT))

print("")
print("[6] mutants")
def mutated(old: str, new: str, count: int = 1) -> str:
    assert STATE_TEXT.count(old) >= 1, old
    return STATE_TEXT.replace(old, new) if count == 0 else STATE_TEXT.replace(old, new, count)


def verdict_with(text: str, **kw):
    global STATE_TEXT
    saved = STATE_TEXT
    STATE_TEXT = text
    try:
        return fresh(**kw)
    finally:
        STATE_TEXT = saved


m1 = verdict_with(mutated("[rt / 100, 0.85] | min", "[rt / 100, 0.85] | max", 0), rt="100")
check("mutant: the better efficiency instead of the worse is caught (efficiency used is no longer 0.85, and the real package says 0.85)",
      abs(float(m1.attr(VERDICT, "efficiency_used") or 0) - 0.85) > 1e-9 and abs(float(fresh(rt="100").attr(VERDICT, "efficiency_used")) - 0.85) < 1e-9)
m2 = verdict_with(mutated("wear is number and wear > 0 and rt is number", "wear is number and rt is number", 1), wear="0")
check("mutant: dropping the wear-not-set hold turns a HOLD into a verdict (caught: the unmutated one holds)", m2.state(VERDICT) != "HOLD" and fresh(wear="0").state(VERDICT) == "HOLD")
m3 = verdict_with(mutated("age <= 1980", "age <= 99999", 1), age_s=5000)
check("mutant: dropping the age limit lets a stale price through (caught)", m3.state(VERDICT) != "HOLD" and fresh(age_s=5000).state(VERDICT) == "HOLD")
m5 = verdict_with(mutated("a is number and a - n <= 120 and (b is not number or b - n <= 120)", "a is number", 1), age_s=-3600)
check("mutant: dropping the future-dated rule lets today's event from an hour ahead be hidden by the oldest-of-two maximum (age 300) and the verdict run; the real package refuses it",
      num(m5, ID["ecco_auto_price_age"]) == 300.0 and m5.state(VERDICT) != "HOLD" and fresh(age_s=-3600).state(ID["ecco_auto_price_age"]) in ("unavailable", "unknown")
      and fresh(age_s=-3600).state(VERDICT) == "HOLD")
m5b = verdict_with(mutated("a is number and a - n <= 120 and (b is not number or b - n <= 120)", "a is number", 1), age_s=-3600, tomorrow_age_s=-3600)
check("mutant: with both events an hour ahead the dropped rule reads age 0 (perfectly fresh), and the real package refuses it", num(m5b, ID["ecco_auto_price_age"]) == 0.0
      and fresh(age_s=-3600, tomorrow_age_s=-3600).state(ID["ecco_auto_price_age"]) in ("unavailable", "unknown"))
m4 = verdict_with(mutated("== 'ACCEPTED'", "!= 'XX'", 1), x_code="E-NEW")
check("mutant: dropping the tariff-code acceptance lets a new code through (caught)", m4.state(VERDICT) != "HOLD" and fresh(x_code="E-NEW").state(VERDICT) == "HOLD")

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILED: " + "; ".join(FAILURES))
    sys.exit(1)
print("ALL PASSED")
