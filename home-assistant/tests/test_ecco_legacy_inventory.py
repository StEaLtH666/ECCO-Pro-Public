#!/usr/bin/env python3
"""Offline suite for home-assistant/packages/ecco_legacy_inventory.yaml (WP4, contract test T-017; HA-050 .. HA-054).

  [1] the package: its shape, exactly the contract's entities, no write of any kind, no initial value, the helper rules
  [2] the two halves agree: the package's marker, name, helper and writable lists equal tools/smartdeye_inventory.py's, and on the same
      synthetic export the package's live counts equal the tool's
  [3] HA-054 the inventory status: NOT_RUN, OK, INCOMPLETE, STALE, and the record line the tool prints is read back exactly
  [4] HA-050 stage 1 input: live AND record, the 10-minute hold, the 50-state and automation-visible fail-closed rules
  [5] HA-051 stage 2 input: 24 h of unavailable, an unknown state or any report is not silent, an empty set is silent; F-HA051: only the entities of the SmartDeye ESPHome
      entry count (template sensors, helpers and a tracker that carry the name do not), the connectivity status sensor reading off is silent, a re-plug turns it off at once,
      and the package and the tool agree on a battery of synthetic worlds and on a world built from the masked real export of 13 Dec 2026
  [6] HA-052 stage 3 input: live absence AND a record that saw the registry, helpers and legacy automations each keep it off
  [7] HA-053 the owner's statement: a restored helper with no initial value, and nothing in the package reads or writes it
  [8] stability: no moving time in an attribute, no template error, a long idle run changes nothing

Synthetic values only (no real site value). Model: home-assistant/tests/_legacy_inventory_sim.py (time trust sim, iterable states). No I/O beyond reading files.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
import _legacy_inventory_sim as SIM  # noqa: E402
import smartdeye_inventory as T  # noqa: E402

PKG_REL = "home-assistant/packages/ecco_legacy_inventory.yaml"
PKG_TEXT = (ROOT / PKG_REL).read_text(encoding="utf-8")
PKG = yaml.safe_load(PKG_TEXT)
FAILURES: list = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


E_MODEL = "sensor.ecco_legacy_inventory_model"
E_STATUS = "sensor.ecco_legacy_inventory_status"
E_050 = "binary_sensor.ecco_legacy_writers_disabled"
E_051 = "binary_sensor.ecco_legacy_smartdeye_silent_24h"
E_052 = "binary_sensor.ecco_legacy_integration_absent"
E_REC = "input_text.ecco_legacy_inventory_record"
E_DISC = "input_boolean.ecco_legacy_smartdeye_disconnected"
START = "2026-12-12 12:00:00"
DAY = 86400

# ---------------------------------------------------------------------------------------------------------------------------
print("[1] the package")
ents = {}
for block in PKG["template"]:
    for kind, items in block.items():
        for it in items:
            ents[f"{kind}.{SIM.TT.slug(it['name'])}"] = it
check("exactly the contract's template entities, plus the model they are built from",
      set(ents) == {E_MODEL, E_STATUS, E_050, E_051, E_052}, str(sorted(ents)))
check("every template entity has a unique_id equal to its object id", all(it["unique_id"] == eid.split(".", 1)[1] for eid, it in ents.items()))
check("the helpers are exactly HA-053 and the record line; neither has an initial value (restored across restarts)",
      set(PKG["input_boolean"]) == {"ecco_legacy_smartdeye_disconnected"} and set(PKG["input_text"]) == {"ecco_legacy_inventory_record"}
      and all("initial" not in v for v in (*PKG["input_boolean"].values(), *PKG["input_text"].values())))
check("the record helper holds a whole line (max 200)", PKG["input_text"]["ecco_legacy_inventory_record"]["max"] == 200)
check("no automation, script, service call, action, trigger or webhook anywhere (read only)",
      set(PKG) == {"input_boolean", "input_text", "template"} and not re.search(r"^\s*(-\s*)?(service|action|trigger|triggers|platform|event_type|webhook_id):", PKG_TEXT, re.M)
      and not re.search(r"\.(turn_on|turn_off|toggle|set_value|press|select_option|reload|restart)\b", re.sub(r"^\s*#.*$", "", PKG_TEXT, flags=re.M)))
check("no dongle entity, register, token, address or phone is named", "ecco_clock_dongle" not in PKG_TEXT and not re.search(r"\d+\.\d+\.\d+\.\d+|notify\.|password|api_key|secret", PKG_TEXT, re.I))
check("plain ASCII", PKG_TEXT.isascii())
check("the three stage inputs are binary sensors with the contract's names; the owner's statement and the status keep theirs",
      all(k.startswith("binary_sensor.") for k in (E_050, E_051, E_052)) and E_STATUS.startswith("sensor."))
check("the two inputs that could turn on by absence hold 10 minutes; the silence input needs no delay",
      ents[E_050]["delay_on"] == "00:10:00" and ents[E_052]["delay_on"] == "00:10:00" and "delay_on" not in ents[E_051])
check("each stage input is unavailable (never off or on) when the facts cannot be read: an availability template exists",
      all("availability" in ents[e] for e in (E_050, E_051, E_052)))

# ---------------------------------------------------------------------------------------------------------------------------
print("[2] the two halves agree")
model_tpl = ents[E_MODEL]["attributes"]["model"]
check("the marker list of the package equals the tool's", re.search(r"set markers = (\[[^\]]*\])", model_tpl) and eval(re.search(r"set markers = (\[[^\]]*\])", model_tpl).group(1)) == list(T.DEFAULT_MARKERS))
check("the legacy automation names equal the tool's", eval(re.search(r"set legacy_names = (\[[^\]]*\])", model_tpl).group(1)) == list(T.LEGACY_AUTOMATION_NAMES))
check("the writable domains equal the tool's", set(eval(re.search(r"set writable = (\[[^\]]*\])", model_tpl).group(1))) == set(T.WRITABLE_DOMAINS))
check("the legacy helpers are the tool's six", eval(re.search(r"set helpers = (\[[^\]]*\])", model_tpl).group(1)) == [f"input_datetime.timezone{n}_time" for n in range(1, 7)])
check("the ECCO automation prefix and the 24 h silence equal the tool's", "'automation.ecco_'" in model_tpl and T.ECCO_AUTOMATION_PREFIX == "automation.ecco_" and "86400" in ents[E_051]["state"] and T.SILENT_S == 86400)


def build(start=START, filler=60, connected=True, writers=True, legacy_on=True, helpers=True, extra_legacy_auto=False, record=None, age_s=30):
    w = SIM.LegacyWorld(PKG_TEXT, start=start)
    for i in range(filler):
        w.put(f"sensor.filler_{i}", str(i))
    sd = [("sensor.deyeinvertermaster_battery_soc", "55"), ("sensor.deyeinvertermaster_pv1_power", "100"), ("sensor.deyeinvertermaster_time", "2026-12-12 12:00:03"),
          ("sensor.deyeinvertermaster_total_pv_energy", "9000"), ("switch.deyeinvertermaster_time_of_use", "on"), ("number.deyeinvertermaster_timezone1_power", "8000"),
          ("number.deyeinvertermaster_grid_charge_current", "120"), ("select.deyeinvertermaster_work_mode", "Zero export to CT")]
    for eid, val in sd:
        writable = eid.split(".")[0] in ("switch", "number", "select")
        off = (not connected) if not writable else (not writers)
        w.put(eid, "unavailable" if off else val)
        w.age(eid, age_s if not off else 26 * DAY)
        w.register(eid, "esphome")
    w.put("automation.ecco_gentle_charge_stop", "on", {"friendly_name": "ECCO Gentle stop charge", "id": "1"})
    w.put("automation.ecco_other", "on", {"friendly_name": "ECCO other", "id": "2"})
    w.put("automation.porch_light", "on", {"friendly_name": "Porch light", "id": "3"})
    w.put("automation.inverterconfig_update_times", "on" if legacy_on else "off", {"friendly_name": "InverterConfig Update Times", "id": "a1"})
    w.put("automation.energy_start_charge", "off", {"friendly_name": "Energy Start Charge", "id": "a2"})
    if extra_legacy_auto:
        w.put("automation.stop_export", "off", {"friendly_name": "Stop Export", "id": "a3"})
    if helpers:
        for n in range(1, 7):
            w.put(f"input_datetime.timezone{n}_time", "00:30:00")
    if record is not None:
        w.put(E_REC, record)
    return w


def export_of(w) -> list:
    out = []
    for eid, (state, attrs) in sorted(w.w.states.items()):
        iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        ch = w.w.changed_at.get(eid, 0.0)
        up = w.w.updated_at.get(eid, ch)
        out.append({"entity_id": eid, "state": state, "attributes": {k: v for k, v in attrs.items() if k != "_model"},
                    "last_changed": iso(ch), "last_updated": iso(up), "last_reported": iso(max(w.reported.get(eid, up), up))})
    return out


def registry_of(w) -> dict:
    """The entity registry of the world as the tool reads it: one entry (with its platform) per registered entity, none for a template."""
    return T.normalise_registry([{"entity_id": e, "platform": p, "disabled_by": None} for e, p in sorted(w.platforms.items())])


def tool_report(w, registry=None):
    now = datetime.fromtimestamp(w.w.t + w.w.clock_offset, timezone.utc).isoformat()
    return T.inventory(T.normalise_states(export_of(w)), registry, None, None, None, T.DEFAULT_MARKERS, now)


def model(w):
    return w.attr(E_MODEL, "model")


for label, kw in (("connected and writing", {}), ("writers unavailable", {"writers": False, "legacy_on": False}),
                  ("all unavailable", {"connected": False, "writers": False, "legacy_on": False}), ("an extra legacy automation, no helpers", {"extra_legacy_auto": True, "helpers": False})):
    w = build(**kw)
    m, rep = model(w), tool_report(w)
    got = {"entities": m["entities"], "unavailable": m["unavailable"], "live_writers": m["live_writers"], "legacy_automations": m["legacy_automations"],
           "legacy_on": m["legacy_automations_on"], "helpers": m["legacy_helpers"]}
    want = {"entities": rep["entities"]["count"], "unavailable": sum(1 for i in rep["entities"]["items"] if i["availability"] == "unavailable"),
            "live_writers": len(rep["writable_controls"]["can_write_now"]), "legacy_automations": len(rep["automations"]["legacy"]),
            "legacy_on": len(rep["automations"]["legacy_on"]), "helpers": sum(1 for h in rep["helpers"]["legacy_timezone"] if h["present"])}
    check(f"{label}: the package's live counts equal the tool's on the same export", got == want, f"{got} vs {want}")
    rep2 = tool_report(w, registry_of(w))
    check(f"{label}: the package's ESPHome silence counts equal the tool's (with the registry, and without it: every entity here is an ESPHome entity)",
          (m["esphome_entities"], m["esphome_silent"]) == (rep2["silence"]["esphome_entities"], rep2["silence"]["esphome_silent"]) == (rep["silence"]["esphome_entities"], rep["silence"]["esphome_silent"]),
          f"{(m['esphome_entities'], m['esphome_silent'])} vs {rep2['silence']} / {rep['silence']}")
    check(f"{label}: the automation total counts every automation, ECCO's included", m["automations"] == sum(1 for e in w.w.states if e.startswith("automation.")))
    check(f"{label}: no template error", not w.errors, str(w.errors[:2]))

# ---------------------------------------------------------------------------------------------------------------------------
print("[3] HA-054 the inventory status")
w = build()
check("no record: NOT_RUN", w.state(E_STATUS) == "NOT_RUN")
good = "inv1|d=20261212|e=8|w=0|u=8/8|a=0/2|h=6|c=1"
w = build(writers=False, legacy_on=False, record=good)
check("a complete record from today: OK", w.state(E_STATUS) == "OK", w.state(E_STATUS))
rec = w.attr(E_STATUS, "record")
check("the record is read back field by field", rec == {"date": "20261212", "entities": 8, "live_writers": 0, "unavailable": 8, "entities_total": 8, "legacy_on": 0, "legacy_total": 2, "helpers": 6, "complete": 1}, str(rec))
check("an incomplete export (c=0) is INCOMPLETE", build(record=good.replace("c=1", "c=0")).state(E_STATUS) == "INCOMPLETE")
check("an unreadable line is INCOMPLETE", build(record="garbage").state(E_STATUS) == "INCOMPLETE" and build(record="inv1|d=20261212|e=8").state(E_STATUS) == "INCOMPLETE")
check("a record 31 days old is STALE; 30 days old is still OK", build(record=good.replace("d=20261212", "d=20261111")).state(E_STATUS) == "STALE" and build(record=good.replace("d=20261212", "d=20261112")).state(E_STATUS) == "OK")
check("a record dated in the future is INCOMPLETE (never evidence)", build(record=good.replace("d=20261212", "d=20270101")).state(E_STATUS) == "INCOMPLETE")
check("unknown or unavailable helper reads as NOT_RUN", build(record="unavailable").state(E_STATUS) == "NOT_RUN" and build(record="unknown").state(E_STATUS) == "NOT_RUN")
real = T.inventory(T.normalise_states(export_of(build(writers=False, legacy_on=False))), [{"entity_id": "x.y"}] and T.normalise_registry([{"entity_id": "switch.deyeinvertermaster_time_of_use"}]), [], None, None, T.DEFAULT_MARKERS, "2026-12-12T12:00:00+00:00")
w = build(record=real["record_line"])
check("the line the tool prints is accepted and parsed exactly as printed", w.state(E_STATUS) == "OK" and w.attr(E_STATUS, "record")["entities"] == real["entities"]["count"] and w.attr(E_STATUS, "record")["complete"] == 1, f"{real['record_line']} -> {w.state(E_STATUS)} {w.attr(E_STATUS, 'record')}")

# ---------------------------------------------------------------------------------------------------------------------------
print("[4] HA-050 stage 1 input")
ok_rec = "inv1|d=20261212|e=8|w=0|u=8/8|a=0/2|h=6|c=1"
w = build(writers=False, legacy_on=False)
check("live facts hold but there is no record: OFF", w.state(E_050) == "off", w.state(E_050))
w.put(E_REC, ok_rec)
check("the record arrives: still OFF for the first 9 minutes (the hold)", w.state(E_050) == "off")
w.advance(9 * 60)
check("at 9 minutes: OFF", w.state(E_050) == "off")
w.advance(61)
check("after 10 minutes: ON", w.state(E_050) == "on", w.state(E_050))
check("it carries which half it used and no live writer", w.attr(E_050, "live_writers") == [] and w.attr(E_050, "inventory_status") == "OK")
w.put("switch.deyeinvertermaster_time_of_use", "off")
w.age("switch.deyeinvertermaster_time_of_use", 5)
check("a SmartDeye control that can be pressed (the TOU switch is available) turns it OFF at once and is named", w.state(E_050) == "off" and w.attr(E_050, "live_writers") == ["switch.deyeinvertermaster_time_of_use"], str(w.attr(E_050, "live_writers")))
w2 = build(writers=False, legacy_on=True, record=ok_rec)
w2.advance(15 * 60)
check("a legacy automation that is on keeps it OFF, and names it", w2.state(E_050) == "off" and model(w2)["legacy_on_ids"] == ["automation.inverterconfig_update_times"], str(model(w2)))
w3 = build(writers=False, legacy_on=False, record="inv1|d=20261212|e=8|w=1|u=7/8|a=0/2|h=6|c=1")
w3.advance(15 * 60)
check("a record that says a writer was pressable keeps it OFF even if the live view is clean", w3.state(E_050) == "off")
w4 = build(writers=False, legacy_on=False, record="inv1|d=20261212|e=8|w=0|u=8/8|a=1/2|h=6|c=1")
w4.advance(15 * 60)
check("a record that says a legacy automation was on keeps it OFF", w4.state(E_050) == "off")
w5 = build(writers=False, legacy_on=False, record=good.replace("d=20261212", "d=20261001"))
w5.advance(15 * 60)
check("a stale record keeps it OFF", w5.state(E_050) == "off")
w6 = build(filler=20, writers=False, legacy_on=False, record=ok_rec)
w6.advance(15 * 60)
check("fewer than 50 states (Home Assistant still starting): UNAVAILABLE, never ON", w6.state(E_050) == "unavailable" and w6.state(E_051) == "unavailable" and w6.state(E_052) == "unavailable")
w7 = build(writers=False, legacy_on=False, record=ok_rec)
for e in [e for e in list(w7.w.states) if e.startswith("automation.")]:
    w7.put(e, None)
w7.advance(15 * 60)
check("no automation visible at all: UNAVAILABLE for stage 1 and stage 3", w7.state(E_050) == "unavailable" and w7.state(E_052) == "unavailable")
w8 = build(writers=False, legacy_on=False, record=ok_rec)
w8.advance(15 * 60)
w8.put("number.deyeinvertermaster_grid_charge_current", "unknown")
check("an UNKNOWN state of a writable control is pressable, not disabled: OFF", w8.state(E_050) == "off")

# ---------------------------------------------------------------------------------------------------------------------------
print("[5] HA-051 stage 2 input")
w = build(connected=False, writers=False, legacy_on=False)
check("every SmartDeye entity unavailable for 26 days: ON", w.state(E_051) == "on", w.state(E_051))
check("it carries the counts", w.attr(E_051, "entities") == 8 and w.attr(E_051, "unavailable") == 8)
w = build(connected=False, writers=False, legacy_on=False)
for e in [e for e in w.w.states if "deyeinvertermaster" in e]:
    w.age(e, 23 * 3600)
check("unavailable for 23 hours: OFF", w.state(E_051) == "off")
w.advance(3600 + 60)
check("one hour later (24 h): ON, by the passing of time alone", w.state(E_051) == "on", w.state(E_051))
w = build(connected=True, writers=False, legacy_on=False)
check("the device still answers (the time sensor is polling): OFF", w.state(E_051) == "off")
w = build(connected=False, writers=False, legacy_on=False)
w.put("sensor.deyeinvertermaster_time", "unknown")
check("one entity reads unknown instead of unavailable: OFF", w.state(E_051) == "off")
w = build(connected=False, writers=False, legacy_on=False)
w.put("sensor.deyeinvertermaster_time", "unavailable")
w.report("sensor.deyeinvertermaster_time")
check("a report from a device that is supposed to be gone moves the 24 hours: OFF", w.state(E_051) == "off", str(w.attr(E_051, "entities")))
w.advance(24 * 3600 + 120)
check("and is ON again 24 hours after that report", w.state(E_051) == "on")
w = build(connected=False, writers=False, legacy_on=False)
for e in [e for e in list(w.w.states) if "deyeinvertermaster" in e]:
    w.put(e, None)
check("no SmartDeye entity at all (removed): silent is vacuously ON; stage 3 decides absence", w.state(E_051) == "on")
check("ECCO's own unavailable entities are not counted", build(connected=False, writers=False, legacy_on=False).attr(E_051, "entities") == 8)

# ---------------------------------------------------------------------------------------------------------------------------
print("[5b] F-HA051: only the SmartDeye ESPHome entry is the device (the package and the tool agree)")
FX = json.loads((ROOT / "tools" / "tests" / "fixtures" / "smartdeye_export_20261213_masked.json").read_text(encoding="utf-8"))
STATUS = "binary_sensor.deyeinvertermaster_status_deyeinvertermaster"
HA_SIDE = (("sensor.deyeinvertermaster_ha_time", "2612121200", None), ("sensor.deyeinvertermaster_solar_power_used", "0.0", None),
           ("input_number.deyeinvertermaster_discharge_reserve", "0", "input_number"), ("device_tracker.smartdeyedongle", "not_home", "device_tracker"))


def agree(w, label):
    """The package's HA-051 and the tool's stage 2 on the same world (the tool reads the world's registry): same verdict, same counts."""
    rep = tool_report(w, registry_of(w))
    m = model(w)
    ok = (w.state(E_051) == "on") == rep["stages"]["2"]["met"] and (m["esphome_entities"], m["esphome_silent"]) == (rep["silence"]["esphome_entities"], rep["silence"]["esphome_silent"])
    check(f"{label}: the package and the tool agree (HA-051 {w.state(E_051)}, tool stage 2 {'met' if rep['stages']['2']['met'] else 'not met'}, ESPHome entities {m['esphome_entities']}/{m['esphome_silent']})", ok,
          f"{w.state(E_051)} {rep['stages']['2']} {rep['silence']} {m}")
    return rep


def gone_world(**kw):
    """SmartDeye unplugged: the entry's entities unavailable for 26 days, its status sensor off, and the Home Assistant-side objects that carry the name still reading."""
    w = build(connected=False, writers=False, legacy_on=False, **kw)
    w.put(STATUS, "off")
    w.age(STATUS, 26 * DAY)
    w.register(STATUS, "esphome")
    for eid, val, plat in HA_SIDE:
        w.put(eid, val)
        w.age(eid, 5 if plat is None else 26 * DAY)
        if plat:
            w.register(eid, plat)
    return w


w = gone_world()
rep = agree(w, "unplugged, template sensors, a helper and a tracker still reading")
check("the Home Assistant-side objects are not part of the entry: input ON, nine ESPHome entities (eight and the status sensor), all silent", w.state(E_051) == "on" and model(w)["esphome_entities"] == 9 and model(w)["esphome_silent"] == 9, str(model(w)))
check("they are still SmartDeye-named entities for the existence test (stage 3 sees all thirteen)", model(w)["entities"] == 13 and w.attr(E_051, "esphome_entities") == 9 and w.attr(E_051, "esphome_silent") == 9, str(model(w)))
check("the tool marks the same four as not ESPHome (and the nine as ESPHome)", sorted(i["entity_id"] for i in rep["entities"]["items"] if not i["esphome"]) == sorted(e for e, _v, _p in HA_SIDE)
      and sum(1 for i in rep["entities"]["items"] if i["esphome"]) == 9)
w = gone_world()
w.put(STATUS, "on")
agree(w, "the status sensor reads on (the device answers again)")
check("a status sensor that reads on is not silent: OFF at once", w.state(E_051) == "off")
w = gone_world()
w.put("binary_sensor.deyeinvertermaster_grid_connected_status", "off")
w.register("binary_sensor.deyeinvertermaster_grid_connected_status", "esphome")
w.age("binary_sensor.deyeinvertermaster_grid_connected_status", 26 * DAY)
agree(w, "the inverter's own grid_connected_status reads off")
check("the inverter's grid-connected status is not the device's link: reading off it is not silence (OFF)", w.state(E_051) == "off")
w = gone_world()
w.put("binary_sensor.deyeinvertermaster_link", "off", {"device_class": "connectivity"})
w.register("binary_sensor.deyeinvertermaster_link", "esphome")
w.age("binary_sensor.deyeinvertermaster_link", 26 * DAY)
agree(w, "a connectivity-class binary sensor reads off")
check("a binary sensor of device class connectivity reading off is silent (ON)", w.state(E_051) == "on")
w = gone_world()
w.put("sensor.deyeinvertermaster_battery_soc", "55")
agree(w, "re-plug: one ESPHome sensor reports a value again")
check("a re-plug turns the input OFF at once", w.state(E_051) == "off")
w = gone_world()
w.put(STATUS, "off")
w.age(STATUS, 5)
agree(w, "the status sensor changed to off five seconds ago")
check("the plug was pulled seconds ago: OFF now, ON 24 hours after the last stamp by the passing of time alone", w.state(E_051) == "off")
w.advance(24 * 3600 - 60)
check("23 h 59 min: still OFF", w.state(E_051) == "off")
w.advance(120)
check("24 h 1 min: ON", w.state(E_051) == "on")
agree(w, "24 hours after the status sensor changed")
w = gone_world()
w.unregister("sensor.deyeinvertermaster_battery_soc")
agree(w, "one SmartDeye-named sensor with no registry entry (a template) is unavailable and fresh")
check("an unavailable SmartDeye-named template with a fresh stamp does not move the 24 hours (it is not in the entry)", w.state(E_051) == "on")
w = gone_world()
for e in [e for e, p in list(w.platforms.items()) if p == "esphome"]:
    w.unregister(e)
agree(w, "the ESPHome entry removed (its entities no longer in the registry)")
check("no entity of the entry at all (the integration removed): silent is vacuously ON, stage 3 decides absence", w.state(E_051) == "on" and model(w)["esphome_entities"] == 0 and model(w)["entities"] == 13, str(model(w)))

print("   F-HA051 writers: a helper that carries the name is not a pressable writer")
okr = "inv1|d=20261212|e=13|w=0|u=9/13|a=0/2|h=6|c=1"
w = gone_world(record=okr)
w.advance(15 * 60)
check("stage 1 input ON: no ESPHome control can be pressed; the discharge-reserve helper (input_number, available) has no inverter path and does not count", w.state(E_050) == "on" and model(w)["live_writers"] == 0, str(model(w)))
rep = tool_report(w, registry_of(w))
check("the tool agrees: no pressable writer, the helper is in the list of writable controls but cannot write now", rep["writable_controls"]["can_write_now"] == []
      and any(i["entity_id"] == "input_number.deyeinvertermaster_discharge_reserve" and i["writable"] and not i["can_write_now"] for i in rep["entities"]["items"]))
w.put("switch.deyeinvertermaster_time_of_use", "on")
w.age("switch.deyeinvertermaster_time_of_use", 5)
check("an ESPHome switch that reads on can still be pressed: OFF and named", w.state(E_050) == "off" and w.attr(E_050, "live_writers") == ["switch.deyeinvertermaster_time_of_use"], str(w.attr(E_050, "live_writers")))

print("   F-HA051 on a world built from the masked real export of 13 Dec 2026 (13:48:55 UTC; unplugged at 13:38:10)")


def real_world(autos_on: bool = False):
    fx_now = datetime.strptime(FX["now"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    w = SIM.LegacyWorld(PKG_TEXT, start=fx_now.strftime("%Y-%m-%d %H:%M:%S"))
    stamp = lambda t: datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    for eid, state, changed, reported, in_reg in FX["entities"]:
        w.put(eid, state)
        w.age(eid, max(0.0, (fx_now - max(stamp(changed), stamp(reported))).total_seconds()))
        if in_reg:
            w.register(eid, "esphome" if eid.split(".")[0] not in ("device_tracker", "input_number") else eid.split(".")[0])
    for eid, alias, state in FX["legacy_automations"]:
        w.put(eid, state if autos_on else "off", {"friendly_name": alias, "id": eid})
    for n in range(1, 7):
        w.put(f"input_datetime.timezone{n}_time", "00:30:00")
    for i in range(10):
        w.put(f"sensor.filler_{i}", str(i))
    return w


w = real_world()
rep = agree(w, "real export at 13:48:55 (10 minutes after the plug was pulled)")
check("the real export: 198 SmartDeye-named entities, 176 of them in the ESPHome entry, all silent; 13 'available' ones were never part of it", model(w)["entities"] == 198 and model(w)["esphome_entities"] == 176 == model(w)["esphome_silent"], str(model(w)))
check("stage 2 is NOT MET for the first 24 hours after 13:38:10 UTC (10 minutes in)", w.state(E_051) == "off" and rep["stages"]["2"]["met"] is False and rep["silence"]["youngest_quiet_s"] == 645, str(rep["silence"]))
for k in range(1, 145):                                       # the clock template restamps every minute; ten-minute steps are enough to prove it moves nothing
    w.advance(600)
    w.put("sensor.deyeinvertermaster_ha_time", str(k))
    if k == 143:
        check("one minute before 24 hours after 13:38:10: still OFF", w.state(E_051) == "off", str(w.attr(E_051, "esphome_entities")))
w.advance(60 - 1)
rep = agree(w, "24 hours and a few minutes after the plug was pulled (the clock template kept restamping)")
check("stage 2 is MET afterwards (the restamping clock template and the other Home Assistant-side objects do not hold it back)", w.state(E_051) == "on" and rep["stages"]["2"]["met"] is True, str(rep["silence"]))
w.put("sensor.deyeinvertermaster_inverter_time", "2026-12-14 14:00:01")
agree(w, "re-plug on the real-export world: the inverter time sensor reports again")
check("a synthetic re-plug turns stage 2 false at once", w.state(E_051) == "off")
w = real_world()
w.put(STATUS, "on")
agree(w, "real export, status sensor reads on")
check("the status sensor reading on is not silent: OFF", w.state(E_051) == "off")
wr = real_world(autos_on=True)
wr.put(E_REC, tool_report(wr, registry_of(wr))["record_line"])
wr.advance(15 * 60)
check("stage 1 on the export as taken (the InverterConfig automation still on): OFF, and it is named", wr.state(E_050) == "off" and "automation.inverterconfig_update_times" in model(wr)["legacy_on_ids"], str(model(wr)["legacy_on_ids"]))
w1 = real_world()
w1.put(E_REC, tool_report(w1, registry_of(w1))["record_line"])
w1.advance(15 * 60)
check("stage 1 after the owner switched that automation off: ON (the discharge-reserve helper does not count; nothing of the entry can be pressed)", w1.state(E_050) == "on" and model(w1)["live_writers"] == 0, str(model(w1)))
check("no template error over the real-export world", not w.errors and not w1.errors and not wr.errors, str((w.errors + w1.errors + wr.errors)[:3]))

# ---------------------------------------------------------------------------------------------------------------------------
print("[6] HA-052 stage 3 input")
rec0 = "inv1|d=20261212|e=0|w=0|u=0/0|a=0/0|h=0|c=1"


def gone(**kw):
    w = build(connected=False, writers=False, legacy_on=False, helpers=kw.get("helpers", False), extra_legacy_auto=False, record=kw.get("record", rec0))
    for e in [e for e in list(w.w.states) if "deyeinvertermaster" in e]:
        w.put(e, None)
    if not kw.get("legacy_autos", False):
        for e in ("automation.inverterconfig_update_times", "automation.energy_start_charge"):
            w.put(e, None)
    return w


w = gone()
check("live absence AND a clean record: OFF for the first minutes (the hold)", w.state(E_052) == "off")
w.advance(11 * 60)
check("after 10 minutes: ON", w.state(E_052) == "on", w.state(E_052))
w = gone(record=None)
w.advance(15 * 60)
check("live absence alone, no record: OFF (a disabled entity cannot be seen live)", w.state(E_052) == "off")
w = gone(record="inv1|d=20261212|e=3|w=0|u=3/3|a=0/0|h=0|c=1")
w.advance(15 * 60)
check("the record saw disabled SmartDeye entities in the registry: OFF", w.state(E_052) == "off")
w = gone(record="inv1|d=20261212|e=0|w=0|u=0/0|a=0/1|h=0|c=1")
w.advance(15 * 60)
check("the record saw a legacy automation configuration: OFF", w.state(E_052) == "off")
w = gone(record="inv1|d=20261212|e=0|w=0|u=0/0|a=0/0|h=2|c=1")
w.advance(15 * 60)
check("the record saw legacy helpers: OFF", w.state(E_052) == "off")
w = gone(helpers=True)
w.advance(15 * 60)
check("live helpers still exist: OFF", w.state(E_052) == "off")
w = gone(legacy_autos=True)
w.advance(15 * 60)
check("a legacy automation still exists live: OFF", w.state(E_052) == "off")
w = gone()
w.advance(15 * 60)
w.put("sensor.deyeinvertermaster_battery_soc", "55")
check("one SmartDeye entity reappears: OFF at once (not held)", w.state(E_052) == "off")

# ---------------------------------------------------------------------------------------------------------------------------
print("[7] HA-053 the owner's statement")
text_wo_comments = re.sub(r"^\s*#.*$", "", PKG_TEXT, flags=re.M)
check("the package never reads the owner's statement (the readiness package composes it); it only defines it", not re.search(r"(states|is_state|state_attr)\(\s*'input_boolean\.ecco_legacy_smartdeye_disconnected", text_wo_comments))
check("the contract's name and type", "ecco_legacy_smartdeye_disconnected" in PKG["input_boolean"])

# ---------------------------------------------------------------------------------------------------------------------------
print("[8] stability")
w = build(writers=False, legacy_on=False, record=ok_rec)
w.advance(15 * 60)
before = {e: (w.state(e), json.dumps(w.attr(e, "model") if e == E_MODEL else None, sort_keys=True)) for e in (E_MODEL, E_STATUS, E_050, E_051, E_052)}
before_attr = {e: json.dumps({k: v for k, v in w.w.states[e][1].items() if k != "_model"}, sort_keys=True, default=str) for e in (E_MODEL, E_STATUS, E_050, E_051, E_052)}
w.advance(6 * 3600)
after_attr = {e: json.dumps({k: v for k, v in w.w.states[e][1].items() if k != "_model"}, sort_keys=True, default=str) for e in (E_MODEL, E_STATUS, E_050, E_051, E_052)}
check("six idle hours change no state and no attribute of any entity (no moving time, no churn)", before_attr == after_attr and all(w.state(e) == before[e][0] for e in before), str({e: (before_attr[e], after_attr[e]) for e in before_attr if before_attr[e] != after_attr[e]}))
check("no template error over the whole run", not w.errors, str(w.errors[:3]))
wc = build(connected=True, writers=False, legacy_on=False, record=ok_rec)
m0 = json.dumps(model(wc), sort_keys=True)
for k in range(30):                                  # the second Modbus reader polls its time sensor every 10 s for five minutes
    wc.advance(10)
    wc.put("sensor.deyeinvertermaster_time", f"2026-12-12 12:0{k % 10}:{k:02d}")
    wc.report("sensor.deyeinvertermaster_pv1_power")
check("a connected SmartDeye polling every 10 s does not change the model attribute (no recorder churn while it is connected)", json.dumps(model(wc), sort_keys=True) == m0, f"{m0} vs {json.dumps(model(wc), sort_keys=True)}")
check("the model state is constant (no logbook entries)", w.state(E_MODEL) == "model")

print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASS")
