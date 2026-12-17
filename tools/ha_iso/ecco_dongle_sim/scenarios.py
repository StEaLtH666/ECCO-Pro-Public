"""Scenario table of the dongle simulator: a named starting state (telemetry, flags) for every situation the packages must handle.

A scenario is {desc, set: {entity key: value}, flags: {...}}. `baseline(row)` gives every entity a neutral starting value first; `set`
overrides entity values, `flags` set engine state (see Dongle._apply_flag). Add a scenario by adding one entry; add an entity by adding it
to entities.json (tools/ha_iso/gen_dongle_entities.py regenerates the table from the firmware) and, if it needs a value, a `set` entry.
Every value here is SYNTHETIC. Labels: values are ASSUMED unless a comment says otherwise.
"""
from __future__ import annotations

import re

from .legacy import IDLE_TEXT

_NUM_RULES = [
    (r"^free_power_duration$", 60), (r"^free_power_max_charge_power$", 3000), (r"^dump_to_grid_duration$", 60), (r"^dump_to_grid_export_power$", 3000),
    (r"^dump_to_grid_stop_soc$", 30), (r"^dump_to_grid_power_ceiling$", 8000), (r"^dump_to_grid_max_grid_export$", 0), (r"^gentle_charge_maximum_current$", 185),
    (r"^gentle_charge_minimum_current$", 60), (r"^clock_correction_threshold$", 30),   # ASSUMED owner-style defaults; the ranges are the firmware's
    (r"^ecco_battery_soc$", 55), (r"^ecco_battery_voltage$", 52.4), (r"^ecco_battery_temperature$", 24.0), (r"^ecco_battery_capacity_ah$", 280),
    (r"^ecco_battery_max_charge$", 185), (r"^ecco_battery_max_discharge$", 185), (r"^ecco_grid_charge_current$", 185),
    (r"^ecco_battery_(low_warning)$", 20), (r"^ecco_battery_(restart|shutdown)$", 10),
    (r"^ecco_battery_(absorption|equalization|float)_voltage$", 56.0),
    (r"^ecco_(grid|load|inverter_output)_voltage_l[12]$", 230.0), (r".*voltage_l1_l2$", 460.0), (r".*_frequency$", 50.0),
    (r"^ecco_grid_(max|min)_voltage_protection$", 265.0), (r"^ecco_grid_(max|min)_frequency_protection$", 51.5),
    (r"^ecco_temperature_(ac|dc)_transformer$", 32.0), (r"^ecco_pv\d_voltage$", 0), (r"^ecco_total_.*", 1000.0),
    (r"^inverter_tou_power_ceiling$", 8000), (r"^dump_to_grid_capability$", 8000), (r"^ecco_export_limit$", 0),
    (r"^ecco_timezone1_soc$", 100), (r"^ecco_timezone[2-6]_soc$", 5),   # CODE-DERIVED: registry/tou_defaults.yaml slot_target_soc [100, 5, 5, 5, 5, 5] (r"^ecco_timezone\d_voltage$", 52.0), (r"^ecco_timezone\d_power$", 8000),
    (r"^gentle_charge_original_current$", 185), (r"^ecco_fallback_profile_normal_current$", 185),
]
_TEXT_DEFAULT = {
    "ecco_f4_state": "NONE", "ecco_f4_last_reason": "NONE", "ecco_f4_last_slots": "NONE", "ecco_recovery_state": "NONE",
    "ecco_recovery_reason": "NONE", "ecco_recovery_result": "NONE", "ecco_recovery_held_back": "NONE", "ecco_recovery_fault_code": "NONE",
    "ecco_recovery_step": "NONE", "ecco_recovery_mode": "FULL", "ecco_recovery_readiness": "READY", "ecco_recovery_status": "No recovery is needed.",
    "ecco_fallback_profile_state": "VALID", "ecco_fallback_profile_summary": "gen=2;slots=6;saved=1", "ecco_fallback_profile_live_match": "m=MATCH",
    "ecco_fallback_profile_targets": "100,0,5,0,0,0", "ecco_fallback_profile_version": "2", "ecco_gate_last_decision": "NONE", "ecco_gate_last_reason": "NONE",
    "ecco_protection_response": "NONE", "ecco_start_inhibit": "NONE", "ecco_request_ack": "NONE", "ecco_lease_adjustments": "NONE",
    "ecco_last_event": "NONE", "ecco_r1_contract": "ecco-r1/1.0", "ecco_supervision_state": "SUPERVISED", "ecco_ct_state": "FRESH",
    "ecco_planned_stop_owed_slots": "NONE", "ecco_gentle_stop_state": "NONE", "ecco_reset_reason": "Power-on Reset",   # ASSUMED text (ESP-IDF reset reason)
}
_BIN_ON = {"ecco_fallback_profile_valid", "ecco_fallback_live_match", "ecco_urm_ready", "ecco_ct_fresh", "ecco_import_data_trusted", "ecco_inverter_link_ok",
           "ecco_supervision_stable", "telemetry_online", "configuration_online", "ecco_api_client_connected", "ecco_grid_connected",
           "ecco_time_of_use_enabled", "ecco_battery_grid_charge_enabled", "ntp_synced", "manual_configuration_raw_cache_valid"}


def baseline(row: dict):
    key, dom = row["key"], row["domain"]
    if dom == "sensor":
        if row["fw_platform"] == "text_sensor":
            if key in _TEXT_DEFAULT:
                return _TEXT_DEFAULT[key]
            if key in IDLE_TEXT:
                return IDLE_TEXT[key]
            m = re.match(r"^ecco_timezone(\d)_(time|charge|mode)$", key)
            if m:   # ASSUMED times (increasing, slot 1 = the cheap-rate window); slot 1 charges from the Grid (registry/tou_defaults.yaml: slot 1 is the charging window)
                i = int(m.group(1)) - 1
                return {"time": ("0030", "0530", "1000", "1500", "1900", "2300")[i], "charge": "Grid" if i == 0 else "None",
                        "mode": "Charge" if i == 0 else "General"}[m.group(2)]
            if key == "ecco_inverter_fault":
                return "0000000000000000"          # [CODE fw snprintf "%04X%04X%04X%04X" of registers 103..106] 16 hex digits = no fault bits
            if key == "ecco_inverter_warning":
                return "00000000"                  # [CODE fw snprintf "%04X%04X" of registers 101..102] 8 hex digits = no warning bits (and the firmware's own clear test)
            return ""
        for rx, v in _NUM_RULES:
            if re.match(rx, key):
                return v
        return 0
    if dom == "binary_sensor":
        return "on" if key in _BIN_ON else "off"
    if dom == "number":
        for rx, v in _NUM_RULES:
            if re.match(rx, key):
                return v
    return row.get("default")


SCENARIOS: dict[str, dict] = {
    "normal_night": {
        "desc": "02:00-style night, battery 55 percent, 450 W house, no PV, grid fine, supervised for over 10 minutes, profile valid, no lease. The baseline every other scenario starts from.",
        "set": {}, "flags": {"house_w": 450, "pv_w": 0, "soc": 55},
    },
    "normal_day": {
        "desc": "Midday, 3 kW PV, 600 W house, battery 70 percent, no lease.",
        "set": {}, "flags": {"house_w": 600, "pv_w": 3000, "soc": 70},
    },
    "supervision_startup": {
        "desc": "Dongle just booted: no valid heartbeat yet (STARTUP). Starts must be refused as SUPERVISION_NOT_STABLE.",
        "set": {}, "flags": {"supervision": "STARTUP"},
    },
    "supervision_suspect": {
        "desc": "No valid heartbeat for 120 s: SUSPECT. Starts refused (DEADMAN_SUSPECT).",
        "set": {}, "flags": {"supervision": "SUSPECT"},
    },
    "supervision_lost": {
        "desc": "No valid heartbeat for 400 s: LOST (no lease open, so no dead-man F4).",
        "set": {}, "flags": {"supervision": "LOST"},
    },
    "supervised_fresh": {
        "desc": "SUPERVISED for only 60 s: supervision not yet stable, so starts are refused as SUPERVISION_NOT_STABLE.",
        "set": {}, "flags": {"supervision": "SUPERVISED_FRESH"},
    },
    "native_charge_185": {
        "desc": "The inverter's own night charge: slot 1 Grid bit set, register 230 at 185 A (about 8985 W), house 450 W, no lease.",
        "set": {}, "flags": {"house_w": 450, "native_a": 185, "slots": [1, 0, 0, 0, 0, 0], "soc": 40},
    },
    "gentle_lease_120": {
        "desc": "A Gentle lease is open at 120 A, charging about 6.4 kW, house 450 W, supervised.",
        "set": {}, "flags": {"house_w": 450, "slots": [1, 0, 0, 0, 0, 0], "soc": 45, "lease": {"request_a": 120, "target_soc": 80, "window_h": 5}},
    },
    "ct_stale": {
        "desc": "CT data STALE (age 60 s): import data not trusted; headroom unknown; starts and raises held.",
        "set": {}, "flags": {"ct_state": "STALE", "ct_age_s": 60},
    },
    "clock_untrusted": {
        "desc": "The dongle clock is not trusted (no RTC sync): epoch values read 0, inhibits fail closed.",
        "set": {}, "flags": {"clock_trusted": False},
    },
    "grid_outage": {
        "desc": "Positive grid outage: grid voltage 0 V, grid not connected, battery supplies the house.",
        "set": {}, "flags": {"grid_connected": False, "house_w": 800, "pv_w": 0},
    },
    "profile_missing": {
        "desc": "No saved fallback profile (NOT_CAPTURED): starts refused (PROFILE_NOT_VALID), restore impossible.",
        "set": {}, "flags": {"profile_valid": False, "live_match": False},
    },
    "recovery_latched": {
        "desc": "An emergency F4 happened: the recovery latch is on (state PROTECTED), Grid bits clear. REACTIVATE needs readiness.",
        "set": {}, "flags": {"recovery_required": True, "slots": [0, 0, 0, 0, 0, 0]},
    },
    "telemetry_offline": {
        "desc": "The dongle is reachable but its inverter telemetry is offline (binary_sensor telemetry_online off): the dongle-unavailable alert path.",
        "set": {"telemetry_online": "off"}, "flags": {"telemetry_online": False},
    },
    "dongle_unavailable": {
        "desc": "The whole dongle is unavailable to Home Assistant (WiFi or API down): every entity unavailable.",
        "set": {}, "flags": {"ALL_UNAVAILABLE": True},
    },
}
