#!/usr/bin/env python3
"""Offline suite for the SmartDeye parity telemetry extension of home-assistant/packages/ecco_canonical_telemetry.yaml (WP4, HA-200 .. HA-217, HA-230 .. HA-241).

  [1] the extension: exactly the 30 contract entities plus the 16 BI-1 extras (inverter output per phase, load port, generator port), each an alias of
      ONE raw dongle entity that the firmware really publishes, with the unit, device class and state class the contract names (the extras: the raw
      entity's); the five older canonical entities and everything before the extension are untouched
  [2] values: a plain pass-through with rounding; unknown, unavailable, non-numeric and not-a-number are UNAVAILABLE, never 0; the battery sign
      convention is not inverted (positive = discharging, the ECCO convention of the raw entity)
  [3] the twelve energy counters are total_increasing kWh (long-term statistics for the Power Flow chart and the Energy dashboard)
  [4] the fault and warning text: no fault, the set bits named by register and bit, many bits capped at 12, a malformed word unavailable
  [5] no collision: every id and unique id is new across all packages; no write, no service, no moving time in an attribute

Synthetic values only. Model: the time trust sim (home-assistant/tests/_time_trust_sim.py). No I/O beyond reading files.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import _time_trust_sim as TT  # noqa: E402

PKG_REL = "home-assistant/packages/ecco_canonical_telemetry.yaml"
TEXT = (ROOT / PKG_REL).read_text(encoding="utf-8")
MARK = "\n  # ---- WP4 (sdp1): SmartDeye parity telemetry, READ ONLY"
FAILURES: list = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


D = "sensor.ecco_clock_dongle_ecco_"
# alias object id -> (raw dongle object, unit, device class, state class, decimals)
EXPECT = {
    "battery_voltage": ("battery_voltage", "V", "voltage", "measurement", 2),
    "battery_current": ("battery_output_current", "A", "current", "measurement", 2),
    "battery_power": ("battery_output_power", "W", "power", "measurement", 0),
    "battery_temperature": ("battery_temperature", "\u00b0C", "temperature", "measurement", 1),
    "pv1_power": ("pv1_power", "W", "power", "measurement", 0), "pv2_power": ("pv2_power", "W", "power", "measurement", 0),
    "pv3_power": ("pv3_power", "W", "power", "measurement", 0), "pv4_power": ("pv4_power", "W", "power", "measurement", 0),
    "grid_voltage_l1": ("grid_voltage_l1", "V", "voltage", "measurement", 1), "grid_voltage_l2": ("grid_voltage_l2", "V", "voltage", "measurement", 1),
    "grid_frequency": ("grid_frequency", "Hz", "frequency", "measurement", 2),
    "grid_current_l1": ("grid_current_l1", "A", "current", "measurement", 2), "grid_current_l2": ("grid_current_l2", "A", "current", "measurement", 2),
    "inverter_power": ("inverter_output_power", "W", "power", "measurement", 0),
    "inverter_temperature_dc": ("temperature_dc_transformer", "\u00b0C", "temperature", "measurement", 1),
    "inverter_temperature_ac": ("temperature_ac_transformer", "\u00b0C", "temperature", "measurement", 1),
}
EXTRA = {   # BI-1 (round 2): beyond the contract's 30 ids, same shape
    "inverter_voltage_l1": ("inverter_output_voltage_l1", "V", "voltage", "measurement", 1), "inverter_voltage_l2": ("inverter_output_voltage_l2", "V", "voltage", "measurement", 1),
    "inverter_voltage_l1_l2": ("inverter_output_voltage_l1_l2", "V", "voltage", "measurement", 1),
    "inverter_current_l1": ("inverter_output_current_l1", "A", "current", "measurement", 2), "inverter_current_l2": ("inverter_output_current_l2", "A", "current", "measurement", 2),
    "inverter_power_l1": ("inverter_output_power_l1", "W", "power", "measurement", 0), "inverter_power_l2": ("inverter_output_power_l2", "W", "power", "measurement", 0),
    "inverter_frequency": ("inverter_output_frequency", "Hz", "frequency", "measurement", 2),
    "load_voltage_l1": ("load_voltage_l1", "V", "voltage", "measurement", 1), "load_voltage_l2": ("load_voltage_l2", "V", "voltage", "measurement", 1),
    "load_current_l1": ("load_current_l1", "A", "current", "measurement", 2), "load_current_l2": ("load_current_l2", "A", "current", "measurement", 2),
    "load_power_l1": ("load_power_l1", "W", "power", "measurement", 0), "load_power_l2": ("load_power_l2", "W", "power", "measurement", 0),
    "load_frequency": ("load_frequency", "Hz", "frequency", "measurement", 2),
    "generator_power": ("generator_port_power", "W", "power", "measurement", 0),
}
ENERGY = {  # alias stem -> (raw day object, raw total object)
    "pv": ("day_pv_energy", "total_pv_energy"), "load": ("day_load_energy", "total_load_energy"),
    "battery_charge": ("day_battery_charge", "total_battery_charge"), "battery_discharge": ("day_battery_discharge", "total_battery_discharge"),
    "grid_import": ("day_grid_import", "total_grid_import"), "grid_export": ("day_grid_export", "total_grid_export"),
}
TEXTS = {"inverter_fault_text": ("inverter_fault", 16, 103), "inverter_warning_text": ("inverter_warning", 8, 101)}
for stem, (day, total) in ENERGY.items():
    EXPECT[f"energy_{stem}_today"] = (day, "kWh", "energy", "total_increasing", 1)
    EXPECT[f"energy_{stem}_total"] = (total, "kWh", "energy", "total_increasing", 1)

# ---------------------------------------------------------------------------------------------------------------------------
print("[1] the extension")
check("the extension is one block at the end of the file", TEXT.count(MARK) == 1 and TEXT.index(MARK) > 0)
before = TEXT[:TEXT.index(MARK)]
block = TEXT[TEXT.index(MARK) + 1:]
check("everything before the extension is byte for byte the file as it was after hd1 (sha256 pinned)",
      hashlib.sha256(before.encode("utf-8")).hexdigest() == "3c092ec2be73bdd205c1d9726ab317e8655e2749f5030e4c633bbcf9632a55da")
doc = yaml.safe_load(TEXT)
old = yaml.safe_load(before)
old_ids = [s["unique_id"] for b in old["template"] for s in b.get("sensor", [])]
check("the five older canonical entities are still there, unchanged in number", old_ids == ["ecco_battery_soc", "ecco_house_power_model", "ecco_house_power", "ecco_pv_power", "ecco_grid_power"], str(old_ids))
new = yaml.safe_load("template:\n" + block)["template"]
check("the extension is ONE state-based sensor block (no trigger, no binary sensor, no helper, no automation, no script)",
      len(new) == 1 and set(new[0]) == {"sensor"} and set(yaml.safe_load("template:\n" + block)) == {"template"})
ents = {s["unique_id"].replace("ecco_", "", 1): s for s in new[0]["sensor"]}
want = set(EXPECT) | set(TEXTS)
check("the 30 contract entities (HA-200..217 and HA-230..241) are all there", want <= set(ents) and len(want) == 30, str(sorted(want - set(ents))))
check("exactly 46 sensors: the 30 contract entities and the 16 BI-1 extras, nothing else", set(ents) == want | set(EXTRA) and len(new[0]["sensor"]) == 46 and not set(EXTRA) & want, str(sorted(set(ents) ^ (want | set(EXTRA)))))
check("each entity id is the contract's: the name slugs to the unique id", all(f"sensor.{TT.slug(s['name'])}" == f"sensor.{s['unique_id']}" for s in new[0]["sensor"]))
fw = (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")
fw_slugs = {TT.slug(m) for m in re.findall(r'^\s+name: "(ECCO [^"]+)"', fw, re.M)}
bad = {}
for oid, (raw, unit, dc, sc, dec) in {**EXPECT, **EXTRA}.items():
    s = ents[oid]
    ok = (D + raw).removeprefix("sensor.ecco_clock_dongle_") in fw_slugs
    ok = ok and s["attributes"]["source_entity"] == D + raw and s["unit_of_measurement"] == unit and s["device_class"] == dc and s["state_class"] == sc
    ok = ok and s["state"].count("states(") == 1 and f"states('{D + raw}')" in s["state"] and f"round({dec})" in s["state"]
    if not ok:
        bad[oid] = (raw, s.get("unit_of_measurement"), s.get("device_class"), s.get("state_class"))
check("each numeric alias (30 contract ids less the texts, plus the 16 extras) reads ONE raw entity that the firmware publishes, with the unit, device class, state class and rounding expected", not bad, str(bad))
check("no two aliases read the same raw entity", len({ents[o]["attributes"]["source_entity"] for o in ents}) == len(ents))
for oid, (raw, n, reg) in TEXTS.items():
    s = ents[oid]
    check(f"{oid}: reads the firmware's {raw} word only", s["attributes"]["source_entity"] == D + raw and (D + raw).removeprefix("sensor.ecco_clock_dongle_") in fw_slugs and s["state"].count("states(") == 1)

# ---------------------------------------------------------------------------------------------------------------------------
print("[2] values")


def world(**raw):
    w = TT.TrustWorld("template:\n" + block, start="2026-12-12 12:00:00")
    for k, v in raw.items():
        w.put(D + k, v)
    return w


w = world(battery_voltage="52.346", battery_output_power="-3412.4", battery_output_current="-65.234", battery_temperature="24.26", pv1_power="812.6",
          grid_voltage_l1="241.04", grid_frequency="50.014", inverter_output_power="3512.5", temperature_dc_transformer="41.04")
check("a value passes through and is rounded as the raw entity is shown", w.state("sensor.ecco_battery_voltage") == "52.35" and w.state("sensor.ecco_pv1_power") == "813" and w.state("sensor.ecco_grid_voltage_l1") == "241.0"
      and w.state("sensor.ecco_grid_frequency") == "50.01" and w.state("sensor.ecco_inverter_temperature_dc") == "41.0" and w.state("sensor.ecco_battery_temperature") == "24.3",
      str({e: w.state(e) for e in ("sensor.ecco_battery_voltage", "sensor.ecco_pv1_power", "sensor.ecco_grid_voltage_l1", "sensor.ecco_grid_frequency")}))
check("the battery sign is NOT inverted: raw charging power (negative) stays negative, discharging stays positive", w.state("sensor.ecco_battery_power") == "-3412" and w.state("sensor.ecco_battery_current") == "-65.23")
w.put(D + "battery_output_power", "1500")
check("discharging 1500 W reads +1500 W", w.state("sensor.ecco_battery_power") == "1500")
check("the sign convention is documented on the entity", "Positive = discharging" in w.attr("sensor.ecco_battery_power", "sign_convention") and "Positive = discharging" in w.attr("sensor.ecco_battery_current", "sign_convention"))
check("every unseeded alias is UNAVAILABLE, never 0", all(w.state(f"sensor.ecco_{o}") == "unavailable" for o in ("pv2_power", "grid_current_l1", "inverter_temperature_ac", "grid_voltage_l2")))
for bad_value in ("unknown", "unavailable", "none", "", "abc", "nan", "inf", "1e9"):
    w.put(D + "pv1_power", bad_value)
    check(f"raw {bad_value!r}: the alias is unavailable, not 0", w.state("sensor.ecco_pv1_power") == "unavailable", w.state("sensor.ecco_pv1_power"))
w.put(D + "pv1_power", "0")
check("a real 0 W is 0 (a measurement, not unavailable)", w.state("sensor.ecco_pv1_power") == "0")
w.put(D + "pv1_power", "-12")
check("a small negative (night-time offset) is kept as it is", w.state("sensor.ecco_pv1_power") == "-12")
w.put(D + "pv1_power", None)
check("a raw entity that does not exist at all: unavailable", w.state("sensor.ecco_pv1_power") == "unavailable")
w = world(inverter_output_voltage_l1="239.96", inverter_output_voltage_l2="240.04", inverter_output_voltage_l1_l2="480.0", inverter_output_current_l1="12.346", inverter_output_power_l1="-2951.6",
          inverter_output_frequency="50.004", load_voltage_l1="238.84", load_current_l2="4.0", load_power_l1="1203.4", load_power_l2="880", load_frequency="49.996", generator_port_power="0")
check("the BI-1 extras pass through with the raw entity's rounding", w.state("sensor.ecco_inverter_voltage_l1") == "240.0" and w.state("sensor.ecco_inverter_voltage_l2") == "240.0"
      and w.state("sensor.ecco_inverter_voltage_l1_l2") == "480.0" and w.state("sensor.ecco_inverter_current_l1") == "12.35" and w.state("sensor.ecco_inverter_frequency") == "50.0"
      and w.state("sensor.ecco_load_voltage_l1") == "238.8" and w.state("sensor.ecco_load_current_l2") == "4.0" and w.state("sensor.ecco_load_power_l1") == "1203" and w.state("sensor.ecco_load_power_l2") == "880"
      and w.state("sensor.ecco_load_frequency") == "50.0", str({e: w.state(e) for e in ("sensor.ecco_inverter_voltage_l1", "sensor.ecco_inverter_current_l1", "sensor.ecco_load_power_l1", "sensor.ecco_load_frequency")}))
check("the inverter AC power keeps its sign (negative = charging from AC) and a real 0 W generator port is 0", w.state("sensor.ecco_inverter_power_l1") == "-2952" and w.state("sensor.ecco_generator_power") == "0")
check("an unseeded extra is UNAVAILABLE, never 0", all(w.state(f"sensor.ecco_{o}") == "unavailable" for o in ("inverter_current_l2", "inverter_power_l2", "load_voltage_l2", "load_current_l1")))
for o, raw in (("inverter_voltage_l1", "inverter_output_voltage_l1"), ("load_power_l1", "load_power_l1"), ("generator_power", "generator_port_power"), ("load_frequency", "load_frequency")):
    for bad_value in ("unknown", "unavailable", "abc", "nan", "inf", "1e9"):
        w.put(D + raw, bad_value)
        check(f"extra {o}: raw {bad_value!r} is unavailable, not 0", w.state(f"sensor.ecco_{o}") == "unavailable", w.state(f"sensor.ecco_{o}"))
check("the load port notes point to the derived house power (the canonical load), not to a competing one", all("sensor.ecco_house_power" in ents[f"load_power_l{n}"]["attributes"]["note"] for n in (1, 2)))

# ---------------------------------------------------------------------------------------------------------------------------
print("[3] the energy counters")
w = world(day_pv_energy="12.34", total_pv_energy="9876.5", day_grid_import="3.0", total_grid_export="123.44")
check("daily and lifetime values pass through to one decimal", w.state("sensor.ecco_energy_pv_today") == "12.3" and w.state("sensor.ecco_energy_pv_total") == "9876.5"
      and w.state("sensor.ecco_energy_grid_import_today") == "3.0" and w.state("sensor.ecco_energy_grid_export_total") == "123.4")
check("all twelve are total_increasing, kWh, device class energy", all(ents[f"energy_{k}_{p}"]["state_class"] == "total_increasing" and ents[f"energy_{k}_{p}"]["unit_of_measurement"] == "kWh" and ents[f"energy_{k}_{p}"]["device_class"] == "energy" for k in ENERGY for p in ("today", "total")))
w.put(D + "day_pv_energy", "-0.1")
check("a negative energy counter is not a counter: unavailable", w.state("sensor.ecco_energy_pv_today") == "unavailable")
w.put(D + "day_pv_energy", "0.0")
check("a day counter back at zero (a new day) is 0.0, not unavailable", w.state("sensor.ecco_energy_pv_today") == "0.0")
check("the day notes say the counter resets at the inverter's midnight and the total only rises", "inverter's midnight" in ents["energy_pv_today"]["attributes"]["note"] and "only rising" in ents["energy_pv_total"]["attributes"]["note"])

# ---------------------------------------------------------------------------------------------------------------------------
print("[4] the fault and warning text")
w = world(inverter_fault="0000000000000000", inverter_warning="00000000")
check("an all-zero fault word reads No fault, an all-zero warning word No warning", w.state("sensor.ecco_inverter_fault_text") == "No fault" and w.state("sensor.ecco_inverter_warning_text") == "No warning")
w.put(D + "inverter_fault", "0000000000000011")
check("bits 0 and 4 of register 106 are named by register and bit", w.state("sensor.ecco_inverter_fault_text") == "Fault bits set: r106:b0, r106:b4", w.state("sensor.ecco_inverter_fault_text"))
w.put(D + "inverter_fault", "8000000000000000")
check("bit 15 of register 103", w.state("sensor.ecco_inverter_fault_text") == "Fault bits set: r103:b15", w.state("sensor.ecco_inverter_fault_text"))
w.put(D + "inverter_fault", "0100002000400008")
check("bits in four registers, in register order", w.state("sensor.ecco_inverter_fault_text") == "Fault bits set: r103:b8, r104:b5, r105:b6, r106:b3", w.state("sensor.ecco_inverter_fault_text"))
w.put(D + "inverter_warning", "00040001")
check("warning registers start at 101", w.state("sensor.ecco_inverter_warning_text") == "Warning bits set: r101:b2, r102:b0", w.state("sensor.ecco_inverter_warning_text"))
w.put(D + "inverter_fault", "ffffffffffffffff")
t = w.state("sensor.ecco_inverter_fault_text")
check("lower-case hex is read; 64 bits are capped at 12 and counted", t.startswith("Fault bits set: r103:b0, r103:b1") and t.endswith("(+52 more)") and len(t) <= 255 and t.isascii(), t)
check("the raw word is an attribute", w.attr("sensor.ecco_inverter_fault_text", "raw") == "FFFFFFFFFFFFFFFF")
for bad_value in ("0000", "000000000000000G", "unknown", "unavailable", "", "00000000000000000"):
    w.put(D + "inverter_fault", bad_value)
    check(f"a malformed fault word {bad_value!r} is unavailable (never 'No fault')", w.state("sensor.ecco_inverter_fault_text") == "unavailable", w.state("sensor.ecco_inverter_fault_text"))
w.put(D + "inverter_warning", "0000000000000000")
check("a warning word of the wrong length is unavailable", w.state("sensor.ecco_inverter_warning_text") == "unavailable")
check("the note says the vendor code table is not in the repository (no code name is guessed)", "vendor code table is not in this repository" in ents["inverter_fault_text"]["attributes"]["note"])

# ---------------------------------------------------------------------------------------------------------------------------
print("[5] no collision, no write, no moving time")
class _Loader(yaml.SafeLoader):
    """Reads the other packages: a Home Assistant tag such as !secret is not a value here."""


_Loader.add_multi_constructor("!", lambda loader, suffix, node: None)
all_ids, all_uids = {}, {}
for pkg in sorted((ROOT / "home-assistant" / "packages").glob("*.yaml")):
    if pkg.name == "ecco_canonical_telemetry.yaml":
        continue
    d = yaml.load(pkg.read_text(encoding="utf-8"), Loader=_Loader) or {}
    for b in d.get("template") or []:
        for kind, items in b.items():
            if kind in ("sensor", "binary_sensor") and isinstance(items, list):
                for s in items:
                    all_ids[f"{kind}.{TT.slug(s['name'])}"] = pkg.name
                    if s.get("unique_id"):
                        all_uids[s["unique_id"]] = pkg.name
new_ids = {f"sensor.{TT.slug(s['name'])}" for s in new[0]["sensor"]}
check("none of the 46 entity ids or unique ids exists in any other package", not (new_ids & set(all_ids)) and not ({s["unique_id"] for s in new[0]["sensor"]} & set(all_uids)), str(sorted(new_ids & set(all_ids))))
nocomment = re.sub(r"^\s*#.*$", "", block, flags=re.M)
check("the extension names no service, action, trigger or write", not re.search(r"\b(service|action|trigger|triggers|platform|event_type)\s*:|\.(turn_on|turn_off|set_value|press|select_option)\b", nocomment))
check("no moving time: no now() and no refreshed_at anywhere in the extension", "now()" not in nocomment and "refreshed_at" not in nocomment)
check("plain ASCII (the degree sign is the YAML escape)", block.isascii() and nocomment.count("\\u00B0C") == 3)
check("no template error over the whole run", not w.errors, str(w.errors[:3]))

print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASS")
