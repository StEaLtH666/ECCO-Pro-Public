#!/usr/bin/env python3
"""Offline suite for tools/smartdeye_inventory.py (WP4, contract test T-016): the SmartDeye inventory is READ ONLY and tells the truth.

  [1] the function classes (the parity matrix rows): a table of object ids and the class each must get; UNCLASSIFIED is reported, never hidden
  [2] one synthetic export, SmartDeye CONNECTED with its writers on: entities, writable controls, the time sensor, the legacy automations
      (by name and by the entities their configuration names), the six legacy helpers, the ECCO automations left alone
  [3] the three stage conditions on four synthetic worlds: connected and writing, writers disabled, silent for 24 h, removed
  [4] a registry-only (disabled) entity is found; an export without a registry is INCOMPLETE; the Energy dashboard sources are found
  [5] privacy: the site prefix and any IPv4 address never reach the text or the JSON, and a scan reports positions only
  [6] the command line: exit codes, --out is the only file written, the YAML automation file, bad input is exit 2
  [7] read only by construction: standard-library imports only, no network or process names, exactly one write call
  [8] the record line is short ASCII and has the fixed keys

Synthetic values only (no real site value). The suite writes only under a temporary directory.
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import smartdeye_inventory as T  # noqa: E402

FAILURES: list = []


def check(name: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  PASS  {name}")
    else:
        FAILURES.append(name)
        print(f"  FAIL  {name}" + (f" - {detail}" if detail else ""))


NOW = "2026-12-12T12:00:00+00:00"


def st(eid, state="on", changed="2026-12-12T11:59:00+00:00", reported=None, **attrs):
    return {"entity_id": eid, "state": state, "attributes": attrs, "last_changed": changed, "last_updated": changed, "last_reported": reported or changed}


OLD = "2026-11-16T17:00:00+00:00"      # unavailable since (26 days before NOW)
FRESH = "2026-12-12T11:59:50+00:00"
SITE = "zzsite"                         # a made-up device prefix: the real one is never written in a repository


def world(connected: bool, writers_on: bool, helpers: bool = True, legacy_auto_on: bool = True, silent: bool = False):
    s = [
        st("sensor.deyeinvertermaster_battery_soc", "55" if connected else "unavailable", FRESH if connected else OLD),
        st("sensor.deyeinvertermaster_battery_voltage", "52.1" if connected else "unavailable", FRESH if connected else OLD),
        st("sensor.deyeinvertermaster_pv1_power", "100" if connected else "unavailable", FRESH if connected else OLD),
        st("sensor.deyeinvertermaster_total_pv_energy", "9000" if connected else "unavailable", FRESH if connected else OLD),
        st("sensor.deyeinvertermaster_time", "2026-12-12 12:00:03" if connected else "unavailable", FRESH if connected else OLD, friendly_name="Inverter time"),
        st("switch.deyeinvertermaster_time_of_use", "on" if writers_on else "unavailable", FRESH if writers_on else OLD),
        st("number.deyeinvertermaster_timezone1_power", "8000" if writers_on else "unavailable", FRESH if writers_on else OLD),
        st("number.deyeinvertermaster_grid_charge_current", "120" if writers_on else "unavailable", FRESH if writers_on else OLD),
        st("select.deyeinvertermaster_work_mode", "Zero export to CT" if writers_on else "unavailable", FRESH if writers_on else OLD),
        st("sensor.deyeinvertermaster_mystery_widget", "1" if connected else "unavailable", FRESH if connected else OLD),
        # ECCO's own entities and automations must never be counted as legacy
        st("sensor.ecco_clock_dongle_ecco_battery_soc", "55"),
        st("binary_sensor.ecco_legacy_smartdeye_silent_24h", "off", friendly_name="ECCO Legacy SmartDeye Silent 24h"),
        st("input_boolean.ecco_legacy_smartdeye_disconnected", "off", friendly_name="ECCO Legacy SmartDeye Disconnected"),
        st("automation.ecco_smartdeye_guard", "on", id="3", friendly_name="ECCO SmartDeye guard"),
        st("automation.ecco_gentle_charge_stop", "on", id="1", friendly_name="ECCO Gentle stop charge"),
        st("automation.ecco_unrelated", "on", id="2", friendly_name="ECCO unrelated"),
        st("automation.inverterconfig_update_times", "on" if legacy_auto_on else "off", id="a1", friendly_name="InverterConfig Update Times"),
        st("automation.energy_start_charge", "off", id="a2", friendly_name="Energy Start Charge"),
        st("automation.porch_light", "on", id="a3", friendly_name="Porch light"),
        st("automation.hidden_writer", "off", id="a4", friendly_name="Night tweak"),
    ]
    if helpers:
        s += [st(f"input_datetime.timezone{n}_time", "00:30:00") for n in range(1, 7)]
    return s


AUTOS = [
    {"id": "a1", "alias": "InverterConfig Update Times", "trigger": [{"platform": "time", "at": "00:20:00"}],
     "action": [{"service": "number.set_value", "target": {"entity_id": "number.deyeinvertermaster_grid_charge_current"}, "data": {"value": 185}}]},
    {"id": "a4", "alias": "Night tweak", "action": [{"service": "select.select_option", "target": {"entity_id": "select.deyeinvertermaster_work_mode"}, "data": {"option": "Zero export to CT"}}]},
    {"id": "a3", "alias": "Porch light", "action": [{"service": "light.turn_on", "target": {"entity_id": "light.porch"}}]},
]
REG = [{"entity_id": s["entity_id"], "platform": "esphome" if "deyeinvertermaster" in s["entity_id"] else "template", "disabled_by": None}
       for s in world(True, True)]

# ---------------------------------------------------------------------------------------------------------------------------
print("[1] function classes")
TABLE = {
    "sensor.deyeinvertermaster_battery_soc": "P01", "sensor.deyeinvertermaster_house_load_power": "P01",
    "sensor.deyeinvertermaster_battery_voltage": "P02", "sensor.deyeinvertermaster_battery_temperature": "P02", "sensor.deyeinvertermaster_battery_current": "P02",
    "sensor.deyeinvertermaster_pv1_power": "P03", "sensor.deyeinvertermaster_pv4_voltage": "P03",
    "sensor.deyeinvertermaster_grid_voltage_l1": "P04", "sensor.deyeinvertermaster_grid_frequency": "P04", "sensor.deyeinvertermaster_ct_power": "P04",
    "sensor.deyeinvertermaster_inverter_output_power": "P05", "sensor.deyeinvertermaster_load_frequency": "P05",
    "sensor.deyeinvertermaster_daily_pv_energy": "P06", "sensor.deyeinvertermaster_total_grid_import": "P06",
    "sensor.deyeinvertermaster_dc_transformer_temperature": "P07", "sensor.deyeinvertermaster_generator_port_power": "P07",
    "number.deyeinvertermaster_timezone1_power": "P08", "switch.deyeinvertermaster_time_of_use": "P08", "number.deyeinvertermaster_timezone3_soc": "P08",
    "sensor.deyeinvertermaster_timezone2_voltage": "P09",
    "number.deyeinvertermaster_battery_absorption_voltage": "P10", "number.deyeinvertermaster_battery_max_charge_current": "P10",
    "number.deyeinvertermaster_battery_shutdown_soc": "P11", "number.deyeinvertermaster_battery_low_warning": "P11",
    "number.deyeinvertermaster_generator_start_charge": "P12",
    "number.deyeinvertermaster_export_limit": "P13", "select.deyeinvertermaster_work_mode": "P13",
    "number.deyeinvertermaster_grid_max_voltage": "P14",
    "switch.deyeinvertermaster_grid_peak_shaving": "P15",
    "sensor.deyeinvertermaster_inverter_fault": "P16", "sensor.deyeinvertermaster_warning": "P16",
    "switch.deyeinvertermaster_grid_charge_enable": "P17",
    "switch.deyeinvertermaster_generator_charge_enable": "P18",
    "number.deyeinvertermaster_grid_charge_current": "P19",
    "sensor.deyeinvertermaster_time": "P20", "switch.deyeinvertermaster_sync_time": "P20", "switch.deyeinvertermaster_beep": "P20",
    "input_datetime.timezone4_time": "P22",
    "sensor.deyeinvertermaster_mystery_widget": T.UNCLASSIFIED,
}
bad = {k: (T.classify(k), v) for k, v in TABLE.items() if T.classify(k) != v}
check("every sample object id gets the parity row it belongs to (and the unknown one is UNCLASSIFIED)", not bad, str(bad))
check("the class table has unique ids and every pattern compiles", len({a[0] for a in T.AREAS}) == len(T.AREAS) and all(hasattr(r, "search") for _i, r, _l in T._AREA_RE))
check("an unknown id has a label that says there is no matrix row", "no parity matrix row" in T.area_label(T.UNCLASSIFIED))

# ---------------------------------------------------------------------------------------------------------------------------
print("[2] one export, SmartDeye connected and writing")
rep = T.inventory(T.normalise_states(world(True, True)), T.normalise_registry(REG), T.normalise_automations(AUTOS), None, None, T.DEFAULT_MARKERS, NOW)
ids = {i["entity_id"] for i in rep["entities"]["items"]}
check("exactly the ten SmartDeye entities are found (no ECCO entity, no automation)", len(ids) == 10 and all("deyeinvertermaster" in i for i in ids), str(sorted(ids)))
check("the four writable controls are listed and can still be pressed", rep["writable_controls"]["count"] == 4 and len(rep["writable_controls"]["can_write_now"]) == 4, str(rep["writable_controls"]["can_write_now"]))
check("the time sensor is found and is still polling (quiet for 10 s)", len(rep["time_sensors"]) == 1 and rep["time_sensors"][0]["quiet_for_s"] == 10, str(rep["time_sensors"]))
leg = {a["alias"]: a for a in rep["automations"]["legacy"]}
check("three legacy automations: the old names and the one found only by what its configuration touches", set(leg) == {"InverterConfig Update Times", "Energy Start Charge", "Night tweak"}, str(sorted(leg)))
check("the one that is on is reported on, and it is a writer of a SmartDeye control", leg["InverterConfig Update Times"]["state"] == "on" and leg["InverterConfig Update Times"]["writes"] is True)
check("a disabled-by-name-only automation is legacy but has no configuration to read", leg["Energy Start Charge"]["config_supplied"] is False and leg["Energy Start Charge"]["writes"] is False)
check("the automation with an unremarkable name is found by the entity it writes", leg["Night tweak"]["reason"].startswith("references") and leg["Night tweak"]["writes"] is True, str(leg["Night tweak"]))
check("ECCO's own automations (a SmartDeye name in them included) and an unrelated one are not legacy", not any("ecco" in (a["entity_id"] or "") or a["alias"] == "Porch light" for a in rep["automations"]["legacy"]))
check("ECCO's own helpers and sensors that carry the word SmartDeye (object id starts with ecco_) are never SmartDeye entities", not any(i["entity_id"].split(".")[1].startswith("ecco_") for i in rep["entities"]["items"]))
check("legacy automations on: exactly the one", rep["automations"]["legacy_on"] == ["InverterConfig Update Times"], str(rep["automations"]["legacy_on"]))
check("the six legacy timezone helpers are present", sum(1 for h in rep["helpers"]["legacy_timezone"] if h["present"]) == 6)
check("every entity has a function class; the unknown one is the only UNCLASSIFIED", rep["classification"]["unclassified"] == ["sensor.deyeinvertermaster_mystery_widget"], str(rep["classification"]))
check("domains and availability are counted", rep["entities"]["by_domain"] == {"number": 2, "select": 1, "sensor": 6, "switch": 1} and rep["entities"]["by_availability"] == {"available": 10}, str(rep["entities"]["by_domain"]))
check("the report says it is read only and complete (registry and automations supplied)", rep["read_only"] is True and rep["complete"] is True and rep["schema"] == T.SCHEMA)

# ---------------------------------------------------------------------------------------------------------------------------
print("[3] the three stage conditions")


def stages(states, registry=REG, autos=AUTOS):
    r = T.inventory(T.normalise_states(states), T.normalise_registry(registry) if registry is not None else None, T.normalise_automations(autos), None, None, T.DEFAULT_MARKERS, NOW)
    return {n: r["stages"][n]["met"] for n in "123"}, r


m, r = stages(world(True, True))
check("connected and writing: no stage input is met", m == {"1": False, "2": False, "3": False}, str(m))
check("the reasons name the automation and the live controls", any("automation" in x for x in r["stages"]["1"]["reasons"]) and any("writable" in x for x in r["stages"]["1"]["reasons"]))
m, r = stages(world(True, False, legacy_auto_on=False))
check("connected, automations off, writable controls unavailable: stage 1 input met, 2 and 3 not", m == {"1": True, "2": False, "3": False}, str(m))
check("a pressable control alone keeps stage 1 unmet (the TOU switch case of 11 Dec)", stages([*world(True, False, legacy_auto_on=False)[:0], *[x for x in world(True, False, legacy_auto_on=False) if x["entity_id"] != "switch.deyeinvertermaster_time_of_use"], st("switch.deyeinvertermaster_time_of_use", "off", FRESH)])[0]["1"] is False)
m, r = stages(world(False, False, legacy_auto_on=False))
check("all unavailable for 26 days: stage 1 and 2 inputs met, 3 not (entities and helpers still exist)", m == {"1": True, "2": True, "3": False}, str(m))
recent = [dict(x, last_changed="2026-12-12T00:00:00+00:00", last_updated="2026-12-12T00:00:00+00:00", last_reported="2026-12-12T00:00:00+00:00") if x["entity_id"].startswith(("sensor.deye", "switch.deye", "number.deye", "select.deye")) else x for x in world(False, False, legacy_auto_on=False)]
m, r = stages(recent)
check("unavailable for only 12 hours: stage 2 not met, and it says why", m["2"] is False and any("24 h" in x for x in r["stages"]["2"]["reasons"]), str(r["stages"]["2"]))
gone = [x for x in world(False, False, helpers=False, legacy_auto_on=False) if "deyeinvertermaster" not in x["entity_id"] and x["entity_id"] not in ("automation.inverterconfig_update_times", "automation.energy_start_charge", "automation.hidden_writer")]
m, r = stages(gone, registry=[e for e in REG if "deyeinvertermaster" not in e["entity_id"] and "timezone" not in e["entity_id"]], autos=[AUTOS[2]])
check("everything removed: all three stage inputs met", m == {"1": True, "2": True, "3": True}, str(m))
check("an unknown (not unavailable) SmartDeye state is NOT silent", stages([*world(False, False, legacy_auto_on=False)[:2], st("sensor.deyeinvertermaster_battery_soc", "unknown", OLD)])[0]["2"] is False)

# ---------------------------------------------------------------------------------------------------------------------------
print("[4] registry, completeness, Energy dashboard")
reg2 = REG + [{"entity_id": "switch.deyeinvertermaster_off_grid_mode", "platform": "esphome", "disabled_by": "user"}]
r = T.inventory(T.normalise_states(world(False, False, legacy_auto_on=False)), T.normalise_registry(reg2), T.normalise_automations(AUTOS), None, None, T.DEFAULT_MARKERS, NOW)
dis = [i for i in r["entities"]["items"] if i["entity_id"].endswith("off_grid_mode")]
check("a disabled entity that has no state is found through the registry", len(dis) == 1 and dis[0]["availability"] == "disabled" and dis[0]["in_states"] is False and dis[0]["can_write_now"] is False, str(dis))
check("a disabled entity still counts as present for stage 3", r["stages"]["3"]["met"] is False)
r = T.inventory(T.normalise_states(world(True, True)), None, T.normalise_automations(AUTOS), None, None, T.DEFAULT_MARKERS, NOW)
check("without a registry the inventory says INCOMPLETE and why", r["complete"] is False and any("registry" in x for x in r["incomplete_reasons"]) and r["record_line"].endswith("c=0"))
energy = {"data": {"energy_sources": [{"type": "grid", "flow_from": [{"stat_energy_from": "sensor.deyeinvertermaster_total_grid_import"}]},
                                      {"type": "solar", "stat_energy_from": "sensor.ecco_energy_pv_total"}]}}
r = T.inventory(T.normalise_states(world(True, True)), T.normalise_registry(REG), T.normalise_automations(AUTOS), energy, None, T.DEFAULT_MARKERS, NOW)
check("an Energy dashboard source that names a legacy entity is listed (the repoint plan needs it); an ECCO one is not", r["energy_dashboard"]["legacy_references"] == ["sensor.deyeinvertermaster_total_grid_import"], str(r["energy_dashboard"]))
check("registry input formats: a list, a core.entity_registry document, a websocket result", len(T.normalise_registry(REG)) == len(T.normalise_registry({"data": {"entities": REG}})) == len(T.normalise_registry({"result": REG})))
check("states input formats: a list or {states: [...]}", len(T.normalise_states(world(True, True))) == len(T.normalise_states({"states": world(True, True)})))
try:
    T.normalise_states({"nope": 1})
    bad_input = False
except T.InputError:
    bad_input = True
check("a states document of the wrong shape is an input error, not an empty inventory", bad_input)

# ---------------------------------------------------------------------------------------------------------------------------
print("[5] privacy")
leaky = world(True, True) + [st(f"sensor.{SITE}_ecco_clock_dongle_ecco_battery_soc", "55"), st("automation.leak", "on", id="l1", friendly_name=f"SmartDeye to {SITE}_ecco_clock_dongle at 192.0.2.33")]
leaky_autos = AUTOS + [{"id": "l1", "alias": f"SmartDeye to {SITE}_ecco_clock_dongle at 192.0.2.33", "action": [{"service": "number.set_value", "target": {"entity_id": f"number.deyeinvertermaster_x_{SITE}_ecco_clock_dongle_y"}}]}]
r = T.inventory(T.normalise_states(leaky), T.normalise_registry(REG), T.normalise_automations(leaky_autos), None, None, T.DEFAULT_MARKERS, NOW)
blob = json.dumps(r) + T.render_text(r)
check("the site prefix is masked everywhere", SITE not in blob and "<s>_ecco_clock_dongle" in blob)
check("an IPv4 address is masked everywhere", "192.0.2.33" not in blob and "<ip>" in blob)
check("mask() masks both and leaves other text alone", T.mask(f"{SITE}_ecco_clock_dongle 198.51.100.7 plain") == "<s>_ecco_clock_dongle <ip> plain")
with tempfile.TemporaryDirectory() as d:
    (Path(d) / "a.yaml").write_text("x: 1\nuse: switch.deyeinvertermaster_time_of_use  # token abc123\ny: input_datetime.timezone2_time\n", encoding="utf-8")
    (Path(d) / "b.bin").write_bytes(b"\x00deyeinvertermaster")
    hits = T.scan_paths([d])
    check("a scan reports file, line and marker for each match", [(h["file"], h["line"], h["marker"]) for h in hits] == [("a.yaml", 2, "deyeinvertermaster"), ("a.yaml", 3, "input_datetime.timezone")], str(hits))
    check("a scan never carries the line text (a token on that line stays out)", "abc123" not in json.dumps(hits))

# ---------------------------------------------------------------------------------------------------------------------------
print("[6] the command line")


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = T.main(args)
    return code, out.getvalue(), err.getvalue()


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "states.json").write_text(json.dumps(world(True, True)), encoding="utf-8")
    (d / "registry.json").write_text(json.dumps({"data": {"entities": REG}}), encoding="utf-8")
    import yaml  # PyYAML is a CI requirement
    (d / "automations.yaml").write_text(yaml.safe_dump(AUTOS), encoding="utf-8")
    before = sorted(p.name for p in d.iterdir())
    code, out, err = run(["--states", str(d / "states.json"), "--registry", str(d / "registry.json"), "--automations", str(d / "automations.yaml"), "--now", NOW])
    check("text report, exit 0, nothing written", code == 0 and "READ ONLY" in out and sorted(p.name for p in d.iterdir()) == before and not err, f"{code} {err}")
    check("the YAML automation file is read (the writer is found by its configuration)", "Night tweak" in out and "InverterConfig Update Times" in out)
    code, out, _ = run(["--states", str(d / "states.json"), "--registry", str(d / "registry.json"), "--automations", str(d / "automations.yaml"), "--now", NOW, "--json", "--out", str(d / "report.json")])
    check("--json prints the report and --out writes exactly that file", code == 0 and json.loads(out) == json.loads((d / "report.json").read_text(encoding="utf-8")) and sorted(p.name for p in d.iterdir()) == sorted(before + ["report.json"]))
    check("--require-stage 1 is exit 3 while the writers are on", run(["--states", str(d / "states.json"), "--registry", str(d / "registry.json"), "--now", NOW, "--require-stage", "1"])[0] == 3)
    check("--fail-on-unclassified is exit 4 for the mystery entity", run(["--states", str(d / "states.json"), "--registry", str(d / "registry.json"), "--now", NOW, "--fail-on-unclassified"])[0] == 4)
    check("a missing file is exit 2 with a message, not a traceback", run(["--states", str(d / "nope.json")])[0] == 2 and "cannot read" in run(["--states", str(d / "nope.json")])[2])
    (d / "bad.json").write_text("{not json", encoding="utf-8")
    check("a file that is not JSON is exit 2", run(["--states", str(d / "bad.json")])[0] == 2)
    (d / "nostamp.json").write_text(json.dumps([{"entity_id": "sensor.deyeinvertermaster_x", "state": "1"}]), encoding="utf-8")
    check("an export with no time and no --now is exit 2 (the tool never invents a time)", run(["--states", str(d / "nostamp.json")])[0] == 2)
    code, out, _ = run(["--states", str(d / "states.json"), "--registry", str(d / "registry.json"), "--now", NOW, "--marker", "porch", "--json"])
    check("--marker adds a name to look for (an automation whose name carries it becomes legacy)", code == 0 and "Porch light" in [a["alias"] for a in json.loads(out)["automations"]["legacy"]])
    default_now = json.loads(run(["--states", str(d / "states.json"), "--registry", str(d / "registry.json"), "--json"])[1])["now"]
    check("without --now the time is the newest stamp in the export (deterministic)", default_now == "2026-12-12T11:59:50Z", default_now)

# ---------------------------------------------------------------------------------------------------------------------------
print("[7] read only by construction")
src = (ROOT / "tools" / "smartdeye_inventory.py").read_text(encoding="utf-8")
tree = ast.parse(src)
imports = set()
for node in ast.walk(tree):
    if isinstance(node, ast.Import):
        imports |= {a.name.split(".")[0] for a in node.names}
    elif isinstance(node, ast.ImportFrom):
        imports.add((node.module or "").split(".")[0])
check("only standard-library modules (and PyYAML for a YAML file)", imports <= {"__future__", "argparse", "json", "re", "sys", "datetime", "pathlib", "yaml"}, str(sorted(imports)))
names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
check("no network, process, delete or shell name appears", not (names & {"socket", "urllib", "http", "requests", "subprocess", "os", "system", "popen", "unlink", "rmtree", "remove", "rename", "mkdir", "open_connection"}), str(sorted(names & {"socket", "urllib", "subprocess", "os", "unlink", "rmtree", "remove", "rename", "mkdir"})))
writes = [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr in ("write_text", "write_bytes", "write", "open", "touch")]
check("exactly one file write exists, the --out report (stdout writes aside)", sorted({n.attr for n in writes}) == ["write", "write_text"] and sum(1 for n in writes if n.attr == "write_text") == 1, str([n.attr for n in writes]))
check("no 'import socket' style dynamic import either", "__import__" not in src and "importlib" not in src and "eval(" not in src and "exec(" not in src)

# ---------------------------------------------------------------------------------------------------------------------------
print("[8] the record line")
line = T.inventory(T.normalise_states(world(False, False, legacy_auto_on=False)), T.normalise_registry(REG), T.normalise_automations(AUTOS), None, None, T.DEFAULT_MARKERS, NOW)["record_line"]
check("fixed keys, ASCII, at most 200 characters", re.fullmatch(r"inv1\|d=\d{8}\|e=\d+\|w=\d+\|u=\d+/\d+\|a=\d+/\d+\|h=\d\|c=[01]", line) is not None and line.isascii() and len(line) <= 200, line)
check("its numbers are the report's (10 entities, none writable now, all unavailable, 0 of 3 legacy automations on, 6 helpers)", line == "inv1|d=20261212|e=10|w=0|u=10/10|a=0/3|h=6|c=1", line)

print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASS")
