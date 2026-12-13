#!/usr/bin/env python3
"""Offline suite for influxdb/legacy_include_plan.yaml and influxdb/ecco_influxdb_options_v1_4.yaml (WP4, sdp1): the InfluxDB include plan is a PLAN.

  [1] the plan is a plan: status PLAN_ONLY, applied false, and nothing live names v1.4 (manifest, VERSION.yaml)
  [2] the rollback file is untouched: v1.3 is byte for byte the file pub0 froze (sha256), and still the configuration the manifest and VERSION.yaml name
  [3] v1.4 is v1.3 minus exactly ONE include (the six legacy helpers) and the explanatory header, line by line; every other include and exclude is identical
  [4] the six helpers: the include's glob matches exactly timezone1_time .. timezone6_time (and the inventory tool's list), and nothing else
  [5] the new canonical parity entities stay exported by the existing globs (no new include is needed)
  [6] the Energy dashboard repoint: every target is a real canonical entity, total_increasing kWh; the decision table has all three branches
  [7] every file the plan names exists; no site value in the plan or v1.4

Synthetic values only. No I/O beyond reading local files; it does not connect to InfluxDB.
"""
from __future__ import annotations

import fnmatch
import hashlib
import re
import sys
from pathlib import Path

import yaml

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


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


PLAN = yaml.safe_load(read("influxdb/legacy_include_plan.yaml"))
V13, V14 = read("influxdb/ecco_influxdb_options_v1_3.yaml"), read("influxdb/ecco_influxdb_options_v1_4.yaml")
INC = "input_datetime.timezone*_time"

print("[1] a plan, not a change")
check("status PLAN_ONLY and applied false", PLAN["status"] == "PLAN_ONLY" and PLAN["applied"] is False and PLAN["schema"] == "ecco-influx-include-plan/1")
live_texts = {rel: read(rel) for rel in ("deployment/ha-manifest.yaml", "VERSION.yaml")}
check("neither the manifest nor VERSION.yaml names v1.4 (nothing promotes it)", all("options_v1_4" not in t for t in live_texts.values()))
check("v1.4 says in its first lines that it is plan only", V14.startswith("# ECCO Data Layer - InfluxDB export options v1.4  (PLAN ONLY"))

print("[2] the rollback file")
check("v1.3 is byte for byte what pub0 froze (sha256 of the LF text)", hashlib.sha256(V13.encode("utf-8")).hexdigest() == "5d79544d5ca8b43a82ac0c15695de7fd8d296b9ba975d716e1bc2ef74c745efc")
check("the manifest and VERSION.yaml still name v1.3 as the export configuration", "influxdb/ecco_influxdb_options_v1_3.yaml" in live_texts["deployment/ha-manifest.yaml"] and "export_config: influxdb/ecco_influxdb_options_v1_3.yaml" in live_texts["VERSION.yaml"])
check("the plan names v1.3 as both the current and the rollback file", PLAN["helper_export"]["current_file"] == PLAN["helper_export"]["rollback_file"] == "influxdb/ecco_influxdb_options_v1_3.yaml")

print("[3] v1.4 is v1.3 minus one include")
marker = "# (v1.3 header follows, kept as it was)\n"
check("v1.4 carries its own header, then v1.3's header", V14.count(marker) == 1)
body = V14.split(marker, 1)[1]
removed = """    # ---------------------------------------------------------
    # INVERTER TOU CONFIGURATION HELPERS
    # ---------------------------------------------------------

    # Existing SmartDeye package TOU time helpers.
    # Useful later for auditing requested values versus inverter readback.
    - input_datetime.timezone*_time

"""
check("the include block (its comment and the glob) occurs once in v1.3 and not in v1.4", V13.count(removed) == 1 and removed not in V14 and INC not in V14.split(marker, 1)[1] and V13.count(INC) == 1)
check("v1.4 below its header equals v1.3 with exactly that block removed, line by line", body == V13.replace(removed, ""))
d13, d14 = yaml.safe_load(V13), yaml.safe_load(V14)
check("the parsed difference is exactly the one glob in include.entity_globs", [g for g in d13["include"]["entity_globs"] if g not in d14["include"]["entity_globs"]] == [INC]
      and [g for g in d14["include"]["entity_globs"] if g not in d13["include"]["entity_globs"]] == []
      and {k: v for k, v in d13.items() if k != "include"} == {k: v for k, v in d14.items() if k != "include"}
      and d13["include"]["entities"] == d14["include"]["entities"])
check("the exclusions of v1.3 are all still there", d14["exclude"] == d13["exclude"] and len(d14["exclude"]["entities"]) == 2)

print("[4] the six helpers")
helpers = PLAN["helper_export"]["entities"]
check("the plan lists exactly timezone1_time .. timezone6_time", helpers == [f"input_datetime.timezone{n}_time" for n in range(1, 7)])
check("the include's glob matches all six and nothing else of the form input_datetime.*", all(fnmatch.fnmatch(h, INC) for h in helpers) and not fnmatch.fnmatch("input_datetime.ecco_unexplained_change_last", INC)
      and not fnmatch.fnmatch("input_datetime.timezone7_time", INC.replace("*", "[1-6]")) and PLAN["helper_export"]["include"] == INC)
check("the inventory tool names the same six helpers", all(T.LEGACY_HELPER.match(h) for h in helpers) and not T.LEGACY_HELPER.match("input_datetime.timezone7_time"))
check("the `input_datetime.ecco_*` include stays (ECCO's own helpers are still exported)", "input_datetime.ecco_*" in d14["include"]["entity_globs"])

print("[5] the parity entities stay exported")
ids = re.findall(r"unique_id: (ecco_(?:battery_voltage|battery_current|battery_power|battery_temperature|pv[1-4]_power|grid_voltage_l[12]|grid_frequency|grid_current_l[12]|inverter_[a-z_0-9]+|load_(?:voltage|current|power)_l[12]|load_frequency|generator_power|energy_[a-z_]+_(?:today|total)))\n", read("home-assistant/packages/ecco_canonical_telemetry.yaml"))
check("46 parity entities (the contract's 30 and the 16 extras) are defined by the canonical package", len(set(ids)) == 46, str(len(set(ids))))
globs = d14["include"]["entity_globs"]
check("each one is matched by an include glob of v1.4 (the sensor.ecco_* glob) and by no exclude", all(any(fnmatch.fnmatch(f"sensor.{i}", g) for g in globs) for i in set(ids)) and not any(fnmatch.fnmatch(f"sensor.{i}", e) for i in set(ids) for e in d14["exclude"]["entities"]))

print("[6] the Energy dashboard repoint")
canon_text = read("home-assistant/packages/ecco_canonical_telemetry.yaml")
rp = PLAN["energy_dashboard"]["repoint"]
check("five repoint targets, all ECCO totals", set(rp) == {"grid_consumption", "grid_return", "solar_production", "battery_charge", "battery_discharge"} and all(v.startswith("sensor.ecco_energy_") and v.endswith("_total") for v in rp.values()))
check("each target is defined by the canonical package as a total_increasing kWh energy sensor", all(re.search(r"unique_id: " + v.split(".", 1)[1] + r"\n        unit_of_measurement: kWh\n        device_class: energy\n        state_class: total_increasing\n", canon_text) for v in [*rp.values(), PLAN["energy_dashboard"]["also_available"]["home_consumption"]]))
check("grid consumption is import and grid return is export (not swapped)", rp["grid_consumption"].endswith("grid_import_total") and rp["grid_return"].endswith("grid_export_total") and rp["battery_charge"].endswith("battery_charge_total") and rp["battery_discharge"].endswith("battery_discharge_total"))
check("the helper decision table covers the three branches (only the legacy package; another consumer; an incomplete inventory)", len(PLAN["helper_export"]["decision"]) == 3 and any("INCOMPLETE" in d["when"] for d in PLAN["helper_export"]["decision"]) and any("keep v1.3" in d["do"] for d in PLAN["helper_export"]["decision"]))
check("nothing is changed automatically: the energy decision is the owner's", any("owner" in s.lower() and "Nothing is changed automatically" in s or "owner chooses" in s.lower() for s in PLAN["energy_dashboard"]["decision"]))
check("the preconditions name the inventory status and stage 1 input by their real entity ids", any("binary_sensor.ecco_legacy_writers_disabled" in s for s in PLAN["helper_export"]["preconditions"]) and any("sensor.ecco_legacy_inventory_status" in s for s in PLAN["helper_export"]["preconditions"]))
check("the entity ids the plan names exist in the legacy inventory package", all(e in read("home-assistant/packages/ecco_legacy_inventory.yaml") for e in ("ecco_legacy_writers_disabled", "ecco_legacy_inventory_status")))

print("[7] files and privacy")
for rel in (PLAN["helper_export"]["current_file"], PLAN["helper_export"]["planned_file"], PLAN["helper_export"]["rollback_file"], "tools/smartdeye_inventory.py", "docs/dev/acs-stage1-local-candidate.md"):
    check(f"{rel} exists", (ROOT / rel).is_file())
blob = read("influxdb/legacy_include_plan.yaml") + V14
check("no IP address, password, e-mail or site prefix in the plan or v1.4", not re.search(r"\d+\.\d+\.\d+\.\d+|password|@|[A-Za-z0-9]{2,}_ecco_clock_dongle", blob), "")
check("plain ASCII", blob.isascii())

print("")
if FAILURES:
    print(f"{len(FAILURES)} FAILED: {FAILURES}")
    sys.exit(1)
print("ALL PASS")
