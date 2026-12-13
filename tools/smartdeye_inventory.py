#!/usr/bin/env python3
"""READ-ONLY SmartDeye inventory from Home Assistant exports (WP4, contract test T-016; offline, no network, writes nothing but --out).

SmartDeye (the legacy DeyeInverterMaster ESPHome entry and its automations) is a second Modbus master and a latent writer of the
inverter. Before anything is disconnected, disabled or removed, the owner needs a concrete list of what it is, and the three
conditions that the ECCO readiness model (LEGACY_WRITERS_RETIRED, stages 1 to 3) is built on, measured from the same data the
Home Assistant package `ecco_legacy_inventory.yaml` reads live. This tool makes that list from EXPORTS taken by the owner (or by an
approved read-only package), so nothing here talks to Home Assistant, the dongle or the inverter.

    python tools/smartdeye_inventory.py --states states.json [--registry registry.json] [--automations automations.yaml]
           [--energy-prefs energy.json] [--scan PATH ...] [--marker TEXT ...] [--now ISO] [--json] [--out FILE]
           [--require-stage N] [--fail-on-unclassified]

INPUTS (every one is a file the caller already has; nothing is fetched)
  --states         JSON: the list `GET /api/states` returns (or {"states": [...]}).                                REQUIRED
  --registry       JSON: the entity registry (`.storage/core.entity_registry`, or the `config/entity_registry/list` result).
                   Needed for a truthful stage 3 verdict: a DISABLED entity has no state at all.                   needed for `complete`
  --automations    JSON or YAML list of automation configurations (`automations.yaml`); gives the services and entities each one
                   calls, so a writer is found by what it does and not only by its name.                           optional
  --energy-prefs   JSON: the Energy dashboard preferences (`.storage/energy`, or the `energy/get_prefs` result).    optional
  --scan PATH      a file or folder of exported configuration text: reports file, line and marker (never the line itself).

WHAT IT REPORTS (schema ecco-smartdeye-inventory/1): the SmartDeye entities (by domain, availability and age), the writable
controls among them and whether each could still be pressed, the time sensors (is the second Modbus reader still polling), the
legacy automations (on or off, and what they would write), the six legacy `input_datetime.timezone*_time` helpers, the Energy
dashboard sources that still point at legacy entities, a function class for every entity (the parity matrix row it belongs to,
or UNCLASSIFIED), the three stage conditions, and one compact record line for the HA inventory-status helper.

PRIVACY. Output never carries the site's device prefix or an IPv4 address (both are masked), and a --scan reports positions only.

THE SILENCE RULE (F-HA051, owner 13 Dec 2026). Stage 2 asks whether the legacy DEVICE is gone, not whether every Home Assistant object that carries its name is quiet. Only the
entities of the SmartDeye ESPHome config entry count for the silence test and for "a writable control that could still be pressed": registry platform `esphome` (an entity with no
registry entry, and the platforms template, input_number, input_datetime, input_boolean, input_select and device_tracker, are Home Assistant-side objects: they stay in the stage 3
existence test only). An ESPHome entity is silent when it is unavailable (or disabled, or absent) or when it is the connectivity status sensor reading off; anything else is not
silent (an unknown state is not silent). "Younger than 24 h" is the newest change, update or report of the ESPHome entities only. A re-plug (any ESPHome entity reporting again)
turns stage 2 false at once. Without a registry the platform is unknown: every entity of a domain that can be an ESPHome entity counts (fail closed). The Home Assistant twin
(`ecco_legacy_inventory.yaml`) uses integration_entities('esphome') for the same membership, and the two are pinned equal by their suites.

Exit codes: 0 report written; 2 an input could not be read; 3 --require-stage not met; 4 --fail-on-unclassified and something is
UNCLASSIFIED. Standard library (PyYAML only to read a YAML automation file). No network, no subprocess, no write except --out.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "ecco-smartdeye-inventory/1"
# The names the legacy ESPHome entry and its Home Assistant entities carry (entity-id and friendly-name substrings, case-insensitive).
DEFAULT_MARKERS = ("deyeinvertermaster", "smartdeye")
LEGACY_HELPER = re.compile(r"^input_datetime\.timezone[1-6]_time$")
# Names of the old charge/export automations (tools/audit_home_assistant_smartdeye.sh, "InverterConfig Update Times"); lower case.
LEGACY_AUTOMATION_NAMES = ("inverterconfig", "update times", "energy start charge", "energy start export", "stop charge", "stop export",
                           "update charge current", "update discharge rates")
ECCO_AUTOMATION_PREFIX = "automation.ecco_"
ECCO_OBJECT_PREFIX = "ecco_"
SILENT_S = 24 * 3600          # stage 2: no SmartDeye ESPHome entity has been anything but silent for this long (HA-051)
ESPHOME_PLATFORM = "esphome"
# domains whose entities are Home Assistant helpers or trackers, never part of the SmartDeye ESPHome config entry (used when no registry is supplied; with a registry the platform decides)
NOT_ESPHOME_DOMAINS = frozenset({"input_number", "input_datetime", "input_boolean", "input_select", "input_text", "input_button", "device_tracker"})
WRITABLE_DOMAINS = frozenset({
    "switch", "number", "select", "button", "text", "time", "date", "datetime", "input_boolean", "input_number", "input_select",
    "input_text", "input_datetime", "input_button", "light", "climate", "cover", "fan", "lock", "valve", "siren", "humidifier",
    "water_heater", "vacuum", "media_player", "remote", "scene", "script", "update", "alarm_control_panel", "lawn_mower",
})
SERVICE_WRITES = re.compile(r"^(switch|number|select|button|text|time|date|datetime|input_[a-z]+|script|esphome|homeassistant)\.", re.I)

# Function classes: the SmartDeye function a legacy entity belongs to. The ids are the ledger's parity rows (P01..P23); the first
# pattern that matches the object id (the part after the domain) wins, so the order is part of the table. UNCLASSIFIED means the
# parity matrix has no row for it yet, which is a build item, never a silent pass.
AREAS = (
    ("P22", r"^timezone[1-6]_time$", "legacy TOU time helper"),
    ("P19", r"grid_?charg\w*_?(current|amp)|charg\w*_?current_?grid|charging_?current", "grid charge current (register 230)"),
    ("P18", r"gen\w*_?charg\w*_?(enable|on|switch)|generator_?charge$", "generator charge enable"),
    ("P17", r"grid_?charg\w*_?(enable|on|switch)|allow_?grid|grid_?charge$", "global grid charge enable"),
    ("P09", r"(timezone|tou|slot)_?[1-6]?_?volt", "TOU slot voltage"),
    ("P08", r"time_?of_?use|timezone|tou|time_?zone|slot", "TOU table (times, power, source, SOC, master enable)"),
    ("P15", r"peak_?shav", "peak shaving"),
    ("P14", r"grid_?(max|min)_?(volt|freq)|grid_?protect|over_?(volt|freq)|under_?(volt|freq)", "grid protection thresholds"),
    ("P13", r"export_?limit|max_?sell|solar_?sell|sell|energy_?manage|work_?mode|zero_?export|aux|smart_?load|load_?first|battery_?first|export_?solar|load_?limit|on_?grid_?always|priority_?(charge|load)", "export limit, work mode, AUX, smart load"),
    ("P12", r"gen(erator)?_?(run|down|start|charge|time)|force_?gen|generator_?signal", "generator settings"),
    ("P11", r"shutdown|restart_?soc|batt\w*_?restart|low_?warn|cut_?off|reserve", "battery SOC thresholds"),
    ("P10", r"equaliz|absorp|float_?v|capacity_?ah|max_?(dis)?charge|batt\w*_?type|charge_?curve|bms|lithium|wake_?up|batt\w*_?mode", "battery charge-curve configuration"),
    ("P20", r"time_?sync|sync_?time|beep|clock|inverter_?time|(^|_)time$", "time sync, beep, inverter clock"),
    ("P16", r"fault|warning|alarm|error|system_?state|inverter_?state|status", "inverter state, warning and fault text"),
    ("P06", r"daily|today|day_?(pv|load|batt|grid|energy)|total_?(pv|load|batt|grid|energy)|lifetime|_kwh|energy|summary_(month|year)", "energy counters"),
    ("P03", r"pv_?[1-4]|pv_?string|mppt", "PV strings"),
    ("P07", r"dc_?temp|ac_?temp|transformer|heat_?sink|radiator|inverter_?temp|gen\w*_?port", "transformer temperatures, generator port"),
    ("P02", r"batt\w*_?(volt|curr|power|temp)|bat_?(v|i|p|t)\b|battery_?(control|status)", "battery voltage, current, power, temperature"),
    ("P05", r"inverter_?(out|power|volt|curr|freq)|output_?(power|volt|curr|freq)|load_?(volt|curr|freq)|ac_?out|(non_)?essential_?load|mid_?relay", "inverter output and load"),
    ("P04", r"grid_?(volt|curr|freq|power|load|ct)|frequency|ct_?(power|clamp)|meter|grid_?external", "grid voltage, current, frequency, CT"),
    ("P01", r"soc|state_of_charge|house|load_?power|pv_?power|grid_?power|battery|solar_?power", "core live values"),
    # rows for the entities the real export of 13 Dec 2026 left UNCLASSIFIED (F-HA051 part 2): P23 to P26 are the matrix's own "anything else" and candidate rows, matched by the exact
    # name of what the export showed (never a catch-all, so an unknown new entity is still UNCLASSIFIED); P30 and P31 are NEW rows for the coordinator to add to the parity matrix
    ("P23", r"(^|_)10x_?fix$", "other SmartDeye option with no ECCO equivalent (10X fix)"),
    ("P24", r"protocol", "protocol version (no register identified)"),
    ("P25", r"rated_?power|serial_?number", "rated power, serial number (no register identified)"),
    ("P26", r"remote_?lock|island|grid_?signal", "remote lock, island mode and grid signal (research)"),
    ("P30", r"wifi_?(logger|ip|mdns)", "Wi-Fi logger details and restart (the legacy dongle's own network module)"),
    ("P31", r"^smartdeye_?dongle$", "presence tracker of the legacy dongle (network presence only)"),
)
_AREA_RE = tuple((i, re.compile(p, re.I), label) for i, p, label in AREAS)
UNCLASSIFIED = "UNCLASSIFIED"

_PREFIX = re.compile(r"[A-Za-z0-9]{2,40}(?=_ecco_clock_dongle)")
_IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")


def mask(text) -> str:
    """The text with the site device prefix and any IPv4 address masked (every string the tool prints passes through here)."""
    return _IPV4.sub("<ip>", _PREFIX.sub("<s>", str(text)))


# ---------------------------------------------------------------------------------------------------------------------------
# Reading (the only I/O of the library: open a named file for reading)
# ---------------------------------------------------------------------------------------------------------------------------
class InputError(Exception):
    pass


def read_text(path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"cannot read {mask(path)}: {type(exc).__name__}") from None


def load_json(path):
    text = read_text(path)
    try:
        return json.loads(text)
    except ValueError as exc:
        raise InputError(f"{mask(path)} is not JSON: {str(exc)[:80]}") from None


def load_structured(path):
    """JSON, or YAML when the file is not JSON (an automations.yaml)."""
    text = read_text(path)
    try:
        return json.loads(text)
    except ValueError:
        pass
    try:
        import yaml
    except ImportError:
        raise InputError(f"{mask(path)} is not JSON and PyYAML is not installed") from None
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise InputError(f"{mask(path)} is neither JSON nor YAML: {str(exc)[:80]}") from None


def normalise_states(raw) -> list:
    if isinstance(raw, dict):
        raw = raw.get("states", raw.get("data"))
    if not isinstance(raw, list):
        raise InputError("states: expected the list that GET /api/states returns")
    out = []
    for s in raw:
        if isinstance(s, dict) and isinstance(s.get("entity_id"), str) and "." in s["entity_id"]:
            attrs = s.get("attributes") if isinstance(s.get("attributes"), dict) else {}
            out.append({"entity_id": s["entity_id"].lower(), "state": str(s.get("state", "")), "attributes": attrs,
                        "last_changed": s.get("last_changed"), "last_updated": s.get("last_updated"),
                        "last_reported": s.get("last_reported")})
    return out


def normalise_registry(raw) -> dict:
    if isinstance(raw, dict):
        raw = (raw.get("data") or {}).get("entities", raw.get("entities", raw.get("result")))
    if not isinstance(raw, list):
        raise InputError("registry: expected a list of entity registry entries (or a core.entity_registry document)")
    return {e["entity_id"].lower(): e for e in raw if isinstance(e, dict) and isinstance(e.get("entity_id"), str)}


def normalise_automations(raw) -> list:
    if isinstance(raw, dict):
        raw = raw.get("automations", raw.get("result"))
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise InputError("automations: expected a list of automation configurations")
    return [a for a in raw if isinstance(a, dict)]


def parse_time(value):
    """Epoch seconds of an ISO 8601 text (Z or an offset; a naive time is UTC) or a number; None when there is none."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt).timestamp()


def _iso(epoch):
    return None if epoch is None else datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------------------------------------------------------
def classify(entity_id: str, name: str = "") -> str:
    domain, _, obj = entity_id.partition(".")
    if domain == "input_datetime" and LEGACY_HELPER.match(entity_id):
        return "P22"
    for aid, rx, _label in _AREA_RE:
        if aid != "P22" and rx.search(obj):
            return aid
    return UNCLASSIFIED


def area_label(aid: str) -> str:
    return next((label for i, _rx, label in _AREA_RE if i == aid), "no parity matrix row yet")


def is_esphome(domain: str, reg: dict, registry_supplied: bool) -> bool:
    """True when the entity belongs to the SmartDeye ESPHome config entry (F-HA051). With a registry: platform esphome (no entry = a template or other Home Assistant-side object).
    Without one the platform is unknown, so every entity of a domain that can be an ESPHome entity counts (fail closed)."""
    if registry_supplied:
        return str(reg.get("platform") or "").lower() == ESPHOME_PLATFORM
    return domain not in NOT_ESPHOME_DOMAINS


def is_status_sensor(domain: str, obj: str, attrs: dict) -> bool:
    """The ESPHome connectivity status sensor: a binary sensor whose device class is connectivity, or whose object id has the word status and not the word connected (the inverter's own
    `grid_connected_status` and `generator_connected_status` are not the device's link). Reading off it is silence."""
    toks = obj.split("_")
    return domain == "binary_sensor" and (attrs.get("device_class") == "connectivity" or ("status" in toks and "connected" not in toks))


def matches_marker(entity_id: str, name: str, markers) -> str | None:
    hay = f"{entity_id} {name}".lower()
    return next((m for m in markers if m in hay), None)


def _refs(node, markers, out: set) -> None:
    """Every string in an automation configuration that names a SmartDeye marker or a legacy helper, collected into `out`."""
    if isinstance(node, dict):
        for v in node.values():
            _refs(v, markers, out)
    elif isinstance(node, list):
        for v in node:
            _refs(v, markers, out)
    elif isinstance(node, str):
        low = node.lower()
        found = [tok for tok in re.findall(r"[a-z_]+\.[a-z0-9_]+", low) if any(m in tok for m in markers) or LEGACY_HELPER.match(tok)]
        out.update(found)
        if not found and any(m in low for m in markers):
            out.add("(text)")


def _calls_writer(node) -> bool:
    """True when the configuration contains a service call (action) that can change a device or helper."""
    if isinstance(node, dict):
        svc = node.get("service", node.get("action"))
        if isinstance(svc, str) and SERVICE_WRITES.match(svc):
            return True
        return any(_calls_writer(v) for v in node.values())
    if isinstance(node, list):
        return any(_calls_writer(v) for v in node)
    return False


def mask_list(items):
    return [mask(i) for i in items]


# ---------------------------------------------------------------------------------------------------------------------------
# The inventory
# ---------------------------------------------------------------------------------------------------------------------------
def inventory(states, registry=None, automations=None, energy_prefs=None, scan_hits=None, markers=DEFAULT_MARKERS, now=None) -> dict:
    markers = tuple(m.lower() for m in markers)
    stamps = [t for s in states for t in (parse_time(s["last_updated"]), parse_time(s["last_changed"]), parse_time(s["last_reported"])) if t is not None]
    now_t = parse_time(now) if now is not None else (max(stamps) if stamps else None)
    if now_t is None:
        raise InputError("no usable time: pass --now or supply states that carry last_updated")
    registry = registry or {}
    by_id = {s["entity_id"]: s for s in states}

    # --- SmartDeye entities (states AND registry, so a disabled entity is still found) ---
    items, seen = [], set()
    for eid in sorted(set(by_id) | set(registry)):
        st = by_id.get(eid)
        reg = registry.get(eid, {})
        name = str((st or {}).get("attributes", {}).get("friendly_name") or reg.get("name") or reg.get("original_name") or "")
        extra = " ".join(str(reg.get(k) or "") for k in ("platform", "device_id", "unique_id"))
        marker = matches_marker(eid, f"{name} {extra}", markers)
        if marker is None or eid.split(".", 1)[1].startswith(ECCO_OBJECT_PREFIX):
            continue                                   # an object id that starts with ecco_ is ECCO's own, never a SmartDeye entity
        domain = eid.split(".", 1)[0]
        if domain == "automation":
            continue                                   # automations are listed on their own, below
        state = st["state"] if st else None
        disabled = bool(reg.get("disabled_by"))
        changed = parse_time(st["last_changed"]) if st else None
        reported = parse_time(st["last_reported"]) if st else None
        updated = parse_time(st["last_updated"]) if st else None
        newest = max([t for t in (changed, reported, updated) if t is not None], default=None)
        aid = classify(eid, name)
        seen.add(eid)
        esp = is_esphome(domain, reg, bool(registry))
        status = is_status_sensor(domain, eid.split(".", 1)[1], (st or {}).get("attributes") or {})
        avail = "disabled" if disabled else ("absent" if st is None else ("unavailable" if state == "unavailable" else ("unknown" if state == "unknown" else "available")))
        items.append({
            "entity_id": eid, "domain": domain, "name": name, "state": ("disabled" if (st is None and disabled) else ("absent" if st is None else state)),
            "availability": avail, "esphome": esp, "status_sensor": status,
            "silent": avail in ("unavailable", "disabled", "absent") or (status and state == "off"),
            "disabled": disabled, "in_registry": eid in registry, "in_states": st is not None, "marker": marker,
            "last_changed": _iso(changed), "last_reported": _iso(reported),
            "unchanged_for_s": None if changed is None else max(0, int(now_t - changed)),
            "quiet_for_s": None if newest is None else max(0, int(now_t - newest)),
            "writable": domain in WRITABLE_DOMAINS, "function": aid, "function_label": area_label(aid),
        })
    for it in items:
        it["can_write_now"] = it["writable"] and it["esphome"] and it["availability"] in ("available", "unknown")
    writable = [i for i in items if i["writable"]]
    live_writers = [i for i in writable if i["can_write_now"]]
    time_sensors = [i for i in items if i["domain"] in ("sensor", "text") and re.search(r"(^|_)(inverter_)?time($|_)|clock", i["entity_id"].split(".", 1)[1])]

    # --- legacy helpers ---
    helpers = []
    for n in range(1, 7):
        eid = f"input_datetime.timezone{n}_time"
        helpers.append({"entity_id": eid, "present": eid in by_id or eid in registry, "state": by_id[eid]["state"] if eid in by_id else None})

    # --- automations ---
    cfg_by_id, cfg_by_alias = {}, {}
    for a in (automations or []):
        if a.get("id") is not None:
            cfg_by_id[str(a["id"])] = a
        if a.get("alias"):
            cfg_by_alias[str(a["alias"]).lower()] = a
    autos, legacy_autos = [], []
    for s in states:
        eid = s["entity_id"]
        if not eid.startswith("automation."):
            continue
        alias = str(s["attributes"].get("friendly_name") or "")
        cfg = cfg_by_id.get(str(s["attributes"].get("id"))) or cfg_by_alias.get(alias.lower())
        refs: set = set()
        if cfg is not None:
            _refs(cfg, markers, refs)
        low = f"{eid} {alias}".lower()
        by_name = next((m for m in LEGACY_AUTOMATION_NAMES if m in low), None) if not eid.startswith(ECCO_AUTOMATION_PREFIX) else None
        by_marker = None if eid.startswith(ECCO_AUTOMATION_PREFIX) else matches_marker(eid, alias, markers)
        reason = "references " + ",".join(sorted(refs)) if refs else (f"name {by_name}" if by_name else (f"name {by_marker}" if by_marker else None))
        rec = {"entity_id": eid, "alias": alias, "state": s["state"], "legacy": reason is not None, "reason": reason,
               "refs": sorted(refs), "config_supplied": cfg is not None, "writes": bool(cfg is not None and refs and _calls_writer(cfg)),
               "last_triggered": s["attributes"].get("last_triggered")}
        autos.append(rec)
        if rec["legacy"]:
            legacy_autos.append(rec)
    for a in (automations or []):                        # configured but not in the state machine (a removed or never loaded one)
        refs = set()
        _refs(a, markers, refs)
        alias = str(a.get("alias") or "")
        if refs and not any(r["alias"].lower() == alias.lower() for r in autos):
            legacy_autos.append({"entity_id": None, "alias": alias, "state": "not loaded", "legacy": True, "reason": "references " + ",".join(sorted(refs)),
                                 "refs": sorted(refs), "config_supplied": True, "writes": _calls_writer(a), "last_triggered": None})
    legacy_on = [a for a in legacy_autos if a["state"] == "on"]

    # --- Energy dashboard sources ---
    legacy_energy = []
    if energy_prefs is not None:
        prefs = energy_prefs.get("data", energy_prefs) if isinstance(energy_prefs, dict) else {}
        for hit in sorted(set(re.findall(r"[a-z_]+\.[a-z0-9_]+", json.dumps(prefs).lower()))):
            if any(m in hit for m in markers):
                legacy_energy.append(hit)

    # --- classification ---
    by_function: dict = {}
    for it in items:
        by_function[it["function"]] = by_function.get(it["function"], 0) + 1
    unclassified = [i["entity_id"] for i in items if i["function"] == UNCLASSIFIED]

    # --- the three stage conditions (the same rules as HA-050, HA-051, HA-052) ---
    unavailable = [i for i in items if i["availability"] in ("unavailable", "disabled", "absent")]
    members = [i for i in items if i["esphome"]]
    not_silent = [i for i in members if not i["silent"]]
    youngest = min([i["quiet_for_s"] for i in members if i["quiet_for_s"] is not None], default=None)   # age of the newest stamp (changed, updated, reported) of any SmartDeye ESPHome entity
    stage1_why = []
    if legacy_on:
        stage1_why.append(f"{len(legacy_on)} legacy automation(s) are on")
    if live_writers:
        stage1_why.append(f"{len(live_writers)} writable SmartDeye ESPHome control(s) are not unavailable or disabled")
    stage2_why = []
    if not_silent:
        stage2_why.append(f"{len(not_silent)} SmartDeye ESPHome entity(ies) are not unavailable (the connectivity status sensor counts as silent while it reads off)")
    elif youngest is not None and youngest < SILENT_S:
        stage2_why.append("the newest SmartDeye ESPHome state change is less than 24 h old")
    stage3_why = []
    if items:
        stage3_why.append(f"{len(items)} SmartDeye entity(ies) still exist")
    if any(h["present"] for h in helpers):
        stage3_why.append("legacy timezone helper(s) still exist")
    if legacy_autos:
        stage3_why.append(f"{len(legacy_autos)} legacy automation(s) still exist")
    stages = {
        "1": {"input": "HA-050 legacy_writers_disabled", "met": not stage1_why, "reasons": stage1_why},
        "2": {"input": "HA-051 legacy_smartdeye_silent_24h", "met": not stage2_why, "reasons": stage2_why},
        "3": {"input": "HA-052 legacy_integration_absent", "met": not stage3_why, "reasons": stage3_why},
    }
    missing = []
    if not registry:
        missing.append("entity registry not supplied (a disabled entity has no state and is invisible)")
    if not any(s["entity_id"].startswith("automation.") for s in states) and not automations:
        missing.append("no automations in the states export and no automation configuration supplied")
    if not states:
        missing.append("states export is empty")
    complete = not missing
    record = "|".join(["inv1", f"d={datetime.fromtimestamp(now_t, timezone.utc):%Y%m%d}", f"e={len(items)}", f"w={len(live_writers)}",
                       f"u={len(unavailable)}/{len(items)}", f"a={len(legacy_on)}/{len(legacy_autos)}",
                       f"h={sum(1 for h in helpers if h['present'])}", f"c={1 if complete else 0}"])
    report = {
        "schema": SCHEMA, "read_only": True, "now": _iso(now_t), "markers": list(markers),
        "inputs": {"states": len(states), "registry": len(registry) if registry else None, "automations": None if automations is None else len(automations),
                   "energy_prefs": energy_prefs is not None, "scan_hits": None if scan_hits is None else len(scan_hits)},
        "entities": {"count": len(items), "by_domain": _count(i["domain"] for i in items),
                     "by_availability": _count(i["availability"] for i in items), "items": items},
        "writable_controls": {"count": len(writable), "can_write_now": [i["entity_id"] for i in live_writers], "items": writable},
        "time_sensors": time_sensors,
        "automations": {"total_in_states": len(autos), "legacy": legacy_autos, "legacy_on": [a["alias"] or a["entity_id"] for a in legacy_on]},
        "helpers": {"legacy_timezone": helpers},
        "energy_dashboard": {"supplied": energy_prefs is not None, "legacy_references": legacy_energy},
        "scan": scan_hits or [],
        "classification": {"by_function": dict(sorted(by_function.items())), "unclassified": unclassified},
        "silence": {"esphome_entities": len(members), "esphome_silent": len(members) - len(not_silent), "youngest_quiet_s": youngest},
        "stages": stages, "complete": complete, "incomplete_reasons": missing, "record_line": record,
    }
    return _masked(report)


def _count(values) -> dict:
    out: dict = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items()))


def _masked(node):
    if isinstance(node, dict):
        return {k: _masked(v) for k, v in node.items()}
    if isinstance(node, list):
        return [_masked(v) for v in node]
    return mask(node) if isinstance(node, str) else node


def scan_paths(paths, markers=DEFAULT_MARKERS) -> list:
    """Positions (file name, line, marker) of every marker in the given text files or folders; never the line itself."""
    markers = tuple(m.lower() for m in markers)
    hits = []
    for p in paths:
        root = Path(p)
        files = sorted(root.rglob("*")) if root.is_dir() else [root]
        for f in files:
            if not f.is_file() or f.suffix.lower() not in (".yaml", ".yml", ".json", ".txt", ".md", ".sh", ".cfg", ".conf", ".storage", ""):
                continue
            try:
                lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                raise InputError(f"cannot read {mask(f)}") from None
            for n, line in enumerate(lines, 1):
                low = line.lower()
                for m in markers + ("input_datetime.timezone",):
                    if m in low:
                        hits.append({"file": mask(f.name), "line": n, "marker": m})
    return hits


# ---------------------------------------------------------------------------------------------------------------------------
# Text report and command line
# ---------------------------------------------------------------------------------------------------------------------------
def render_text(r: dict) -> str:
    e, w, a = r["entities"], r["writable_controls"], r["automations"]
    out = [f"SmartDeye inventory ({r['schema']}), as of {r['now']}, READ ONLY",
           f"  inputs: states {r['inputs']['states']}, registry {r['inputs']['registry']}, automations {r['inputs']['automations']}, energy prefs {r['inputs']['energy_prefs']}",
           f"  SmartDeye entities: {e['count']}  by availability {e['by_availability']}  by domain {e['by_domain']}",
           f"  writable controls: {w['count']}; could still be pressed now: {len(w['can_write_now'])}",
           *[f"    - {x}" for x in w["can_write_now"]],
           f"  time sensors: {len(r['time_sensors'])}; quiet for (s): {[t['quiet_for_s'] for t in r['time_sensors']]}",
           f"  legacy automations: {len(a['legacy'])} (on: {len(a['legacy_on'])}) of {a['total_in_states']} automations",
           *[f"    - {x['alias'] or x['entity_id']}: {x['state']} ({x['reason']})" for x in a["legacy"]],
           f"  legacy timezone helpers present: {sum(1 for h in r['helpers']['legacy_timezone'] if h['present'])} of 6",
           f"  Energy dashboard sources that name legacy entities: {len(r['energy_dashboard']['legacy_references'])}",
           *[f"    - {x}" for x in r["energy_dashboard"]["legacy_references"]],
           f"  parity function classes: {r['classification']['by_function']}",
           f"  UNCLASSIFIED: {len(r['classification']['unclassified'])}",
           *[f"    - {x}" for x in r["classification"]["unclassified"]]]
    for n in ("1", "2", "3"):
        s = r["stages"][n]
        out.append(f"  stage {n} input ({s['input']}): {'MET' if s['met'] else 'NOT MET'}" + ("" if s["met"] else " - " + "; ".join(s["reasons"])))
    out.append(f"  complete: {r['complete']}" + ("" if r["complete"] else " - " + "; ".join(r["incomplete_reasons"])))
    out.append(f"  record line (for the HA inventory status helper): {r['record_line']}")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Read-only SmartDeye inventory from Home Assistant exports.")
    ap.add_argument("--states", required=True)
    ap.add_argument("--registry")
    ap.add_argument("--automations")
    ap.add_argument("--energy-prefs", dest="energy_prefs")
    ap.add_argument("--scan", nargs="*", default=None)
    ap.add_argument("--marker", action="append", default=[])
    ap.add_argument("--now")
    ap.add_argument("--json", action="store_true", help="print the JSON report instead of the text report")
    ap.add_argument("--out", help="also write the JSON report here (the only file this tool ever writes)")
    ap.add_argument("--require-stage", type=int, choices=(1, 2, 3))
    ap.add_argument("--fail-on-unclassified", action="store_true")
    args = ap.parse_args(argv)
    markers = DEFAULT_MARKERS + tuple(m.lower() for m in args.marker)
    try:
        states = normalise_states(load_json(args.states))
        registry = normalise_registry(load_json(args.registry)) if args.registry else None
        automations = normalise_automations(load_structured(args.automations)) if args.automations else None
        energy = load_json(args.energy_prefs) if args.energy_prefs else None
        hits = scan_paths(args.scan, markers) if args.scan else None
        report = inventory(states, registry, automations, energy, hits, markers, args.now)
    except InputError as exc:
        print(f"smartdeye_inventory: {mask(exc)}", file=sys.stderr)
        return 2
    if args.out:
        try:
            Path(args.out).write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"smartdeye_inventory: cannot write {mask(args.out)}: {type(exc).__name__}", file=sys.stderr)
            return 2
    sys.stdout.write((json.dumps(report, indent=1, sort_keys=True) + "\n") if args.json else render_text(report))
    if args.require_stage is not None and not all(report["stages"][str(n)]["met"] for n in range(1, args.require_stage + 1)):
        return 3
    if args.fail_on_unclassified and report["classification"]["unclassified"]:
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
