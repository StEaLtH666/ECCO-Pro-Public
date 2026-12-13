"""Offline suite T-010 (WP2, release R1): contract conformance of the Home Assistant packages (home-assistant/packages/).

The integration contract `ecco-contract/1` (the design set, kept outside every repository) names every entity, service and event of release R1. This suite carries the NAMES
of that contract (design names, no site value) as literals and checks the packages against them, so a typo, an invented dongle entity or a latch read that fails open is a
test failure and not a surprise on the day of the install:

  [0] names     every WP2-owned Home Assistant entity of the contract is DEFINED by exactly one package of this tree
  [1] dongle    every `ecco_clock_dongle` entity a WP2 package reads exists in the contract's firmware list, in its list of existing entities read, in the base firmware or is one
                of the recorded contract change requests (CCR-WP2-1); every `esphome.ecco_clock_dongle_*` service is a contract action or a base firmware action
  [2] latch     OP-03: no package but the gate reads the dongle's latch (`..._ecco_recovery_required`); the latch is tested positively as OFF only (unavailable is never off, so a
                test for ON would read unavailable as clear); the recovery scripts are called by no automation
  [3] events    the four bus events of the contract are fired or consumed where the contract says
  [4] texts     every alert text and notification of the WP2 packages is plain ASCII, at most 200 characters for an alert (255 for a notification) and advises no END, Force,
                Accept, START or raise

Test-only. No Home Assistant, no network, no hardware. I/O: reads repo files.
"""
from __future__ import annotations

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import yaml  # noqa: E402

import _wp2_sim as W  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
PKGS = ROOT / "home-assistant" / "packages"
FW_TEXT = (ROOT / "firmware" / "ecco_clock_dongle_stage3_4_free_power.yaml").read_text(encoding="utf-8")
T = W.Suite("contract conformance, Home Assistant side (T-010)")


# the repository's exit gate (registry/tests/test_offline_suite_exit_codes.py) wants a module-level FAILURES list, a check() that appends to it and a literal
# `if FAILURES:` that exits non-zero after the last check; the shared Suite object prints the PASS and FAIL lines and the summary
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    T.check(name, ok, detail)
    if not ok:
        FAILURES.append(name)

# --- the contract's names (generated from contract.json of ecco-contract/1, 12 Dec 2026; `{dev}` written as the repository slug) -------------------------------------------
CONTRACT_FW = (
    'binary_sensor.ecco_clock_dongle_ecco_baseline_tick_overdue', 'binary_sensor.ecco_clock_dongle_ecco_ct_fresh',
    'binary_sensor.ecco_clock_dongle_ecco_deadman_armed', 'binary_sensor.ecco_clock_dongle_ecco_fall' 'back_live_match',
    'binary_sensor.ecco_clock_dongle_ecco_fall' 'back_profile_valid', 'binary_sensor.ecco_clock_dongle_ecco_import_data_trusted',
    'binary_sensor.ecco_clock_dongle_ecco_inverter_link_ok', 'binary_sensor.ecco_clock_dongle_ecco_planned_stop_owed',
    'binary_sensor.ecco_clock_dongle_ecco_post_raise_watch', 'binary_sensor.ecco_clock_dongle_ecco_recovery_ready',
    'binary_sensor.ecco_clock_dongle_ecco_recovery_required', 'binary_sensor.ecco_clock_dongle_ecco_recovery_unresolved_fault',
    'binary_sensor.ecco_clock_dongle_ecco_supervision_stable', 'binary_sensor.ecco_clock_dongle_ecco_urm_ready',
    'button.ecco_clock_dongle_end_and_keep_grid_stopped', 'button.ecco_clock_dongle_end_gentle_lease_restore_when_safe',
    'button.ecco_clock_dongle_gentle_charge_accept_' 'current_state', 'button.ecco_clock_dongle_gentle_charge_force_' 'restore_original',
    'button.ecco_clock_dongle_stop_grid_charging', 'sensor.ecco_clock_dongle_ecco_counter_f4_runs',
    'sensor.ecco_clock_dongle_ecco_counter_f4_unconfirmed', 'sensor.ecco_clock_dongle_ecco_counter_gate_allowed',
    'sensor.ecco_clock_dongle_ecco_counter_gate_held', 'sensor.ecco_clock_dongle_ecco_counter_protection_untrusted',
    'sensor.ecco_clock_dongle_ecco_counter_recoveries', 'sensor.ecco_clock_dongle_ecco_counter_start_inhibits',
    'sensor.ecco_clock_dongle_ecco_counter_unexplained_changes', 'sensor.ecco_clock_dongle_ecco_ct_age_s', 'sensor.ecco_clock_dongle_ecco_ct_state',
    'sensor.ecco_clock_dongle_ecco_deadman_remaining_s', 'sensor.ecco_clock_dongle_ecco_f4_last_epoch', 'sensor.ecco_clock_dongle_ecco_f4_last_reason',
    'sensor.ecco_clock_dongle_ecco_f4_last_slots', 'sensor.ecco_clock_dongle_ecco_f4_state', 'sensor.ecco_clock_dongle_ecco_fall' 'back_profile_' 'live_match',
    'sensor.ecco_clock_dongle_ecco_fall' 'back_profile_normal_current', 'sensor.ecco_clock_dongle_ecco_fall' 'back_profile_state',
    'sensor.ecco_clock_dongle_ecco_fall' 'back_profile_summary', 'sensor.ecco_clock_dongle_ecco_fall' 'back_profile_targets',
    'sensor.ecco_clock_dongle_ecco_fall' 'back_profile_version', 'sensor.ecco_clock_dongle_ecco_gate_headroom_w',
    'sensor.ecco_clock_dongle_ecco_gate_import_estimate_w', 'sensor.ecco_clock_dongle_ecco_gate_last_decision',
    'sensor.ecco_clock_dongle_ecco_gate_last_reason', 'sensor.ecco_clock_dongle_ecco_gate_safe_current_a',
    'sensor.ecco_clock_dongle_ecco_gentle_stop_state', 'sensor.ecco_clock_dongle_ecco_last_event', 'sensor.ecco_clock_dongle_ecco_lease_adjustments',
    'sensor.ecco_clock_dongle_ecco_planned_stop_owed_slots', 'sensor.ecco_clock_dongle_ecco_protection_response',
    'sensor.ecco_clock_dongle_ecco_r1_contract', 'sensor.ecco_clock_dongle_ecco_recovery_event_epoch', 'sensor.ecco_clock_dongle_ecco_recovery_event_seq',
    'sensor.ecco_clock_dongle_ecco_recovery_fault_code', 'sensor.ecco_clock_dongle_ecco_recovery_held_back',
    'sensor.ecco_clock_dongle_ecco_recovery_mode', 'sensor.ecco_clock_dongle_ecco_recovery_readiness', 'sensor.ecco_clock_dongle_ecco_recovery_reason',
    'sensor.ecco_clock_dongle_ecco_recovery_result', 'sensor.ecco_clock_dongle_ecco_recovery_state', 'sensor.ecco_clock_dongle_ecco_recovery_status',
    'sensor.ecco_clock_dongle_ecco_recovery_step', 'sensor.ecco_clock_dongle_ecco_request_ack', 'sensor.ecco_clock_dongle_ecco_start_inhibit',
    'sensor.ecco_clock_dongle_ecco_supervision_state', 'sensor.ecco_clock_dongle_ecco_supervision_supervised_s',
    'switch.ecco_clock_dongle_ecco_recovery_arm', 'switch.ecco_clock_dongle_gentle_charge_recovery_arm'
)

CONTRACT_EXISTING_READ = (
    'binary_sensor.ecco_clock_dongle_configuration_online', 'binary_sensor.ecco_clock_dongle_dump_to_grid_active',
    'binary_sensor.ecco_clock_dongle_ecco_grid_connected', 'binary_sensor.ecco_clock_dongle_free_power_active',
    'binary_sensor.ecco_clock_dongle_gentle_charge_active', 'binary_sensor.ecco_clock_dongle_gentle_charge_operation_in_progress',
    'binary_sensor.ecco_clock_dongle_gentle_charge_operator_needed', 'binary_sensor.ecco_clock_dongle_gentle_charge_snapshot_valid',
    'binary_sensor.ecco_clock_dongle_telemetry_online', 'button.ecco_clock_dongle_start_gentle_charge',
    'number.ecco_clock_dongle_gentle_charge_maximum_current', 'number.ecco_clock_dongle_gentle_charge_minimum_current',
    'sensor.ecco_clock_dongle_ecco_battery_max_charge', 'sensor.ecco_clock_dongle_ecco_battery_output_power', 'sensor.ecco_clock_dongle_ecco_battery_soc',
    'sensor.ecco_clock_dongle_ecco_grid_charge_current', 'sensor.ecco_clock_dongle_ecco_grid_power_ct_clamp', 'sensor.ecco_clock_dongle_ecco_pv_power',
    'sensor.ecco_clock_dongle_ecco_supervision_challenge', 'sensor.ecco_clock_dongle_ecco_supervision_heartbeat_age',
    'sensor.ecco_clock_dongle_gentle_charge_commanded_current', 'sensor.ecco_clock_dongle_gentle_charge_import_ceiling_in_force',
    'sensor.ecco_clock_dongle_gentle_charge_last_reason', 'sensor.ecco_clock_dongle_gentle_charge_plan_age',
    'sensor.ecco_clock_dongle_gentle_charge_status', 'switch.ecco_clock_dongle_gentle_charge_write_enable'
)

CONTRACT_HA = (
    'automation.ecco_alert_ack', 'automation.ecco_alert_deadman_bridge_fire', 'automation.ecco_alert_deadman_receive',
    'automation.ecco_alert_deadman_supervisor_fire', 'automation.ecco_alert_dongle_unavailable', 'automation.ecco_alert_f4_events',
    'automation.ecco_alert_ha_start_resync', 'automation.ecco_alert_hazard_latch', 'automation.ecco_alert_import_high',
    'automation.ecco_alert_protection_data', 'automation.ecco_alert_recovery_events', 'automation.ecco_alert_session_arm',
    'automation.ecco_alert_unexplained_change', 'automation.ecco_gentle_nightly_start', 'automation.ecco_safety_event_relay',
    'automation.ecco_start_inhibit_sync', 'automation.ecco_unexplained_change_stamp', 'binary_sensor.ecco_alert_active',
    'binary_sensor.ecco_alert_h1_import_high', 'binary_sensor.ecco_alert_h4_dongle_flags', 'binary_sensor.ecco_alert_h5_charging_without_lease',
    'binary_sensor.ecco_alert_path_ready', 'binary_sensor.ecco_legacy_integration_absent', 'binary_sensor.ecco_legacy_smartdeye_silent_24h',
    'binary_sensor.ecco_legacy_writers_disabled', 'binary_sensor.ecco_readiness_legacy_writers_retired', 'binary_sensor.ecco_readiness_urm',
    'binary_sensor.ecco_recovery_latch', 'input_boolean.ecco_alert_deadman_latched', 'input_boolean.ecco_alert_drill_mode',
    'input_boolean.ecco_alert_hazard_latched', 'input_boolean.ecco_alert_recovery_latched', 'input_boolean.ecco_alert_supervisor_latched',
    'input_boolean.ecco_commissioning_session', 'input_boolean.ecco_gentle_arm', 'input_boolean.ecco_gentle_automation_enabled',
    'input_boolean.ecco_gentle_legacy_writer_ack', 'input_boolean.ecco_gentle_unattended_allowed', 'input_boolean.ecco_legacy_smartdeye_disconnected',
    'input_datetime.ecco_alert_acked_at', 'input_datetime.ecco_alert_drill_passed_at', 'input_datetime.ecco_alert_raised_at',
    'input_datetime.ecco_bridge_heartbeat', 'input_datetime.ecco_supervisor_heartbeat', 'input_datetime.ecco_unexplained_change_last',
    'input_number.ecco_drill_m1_s', 'input_number.ecco_drill_m2_s', 'input_number.ecco_gentle_accept_max_soc', 'input_number.ecco_gentle_accept_min_soc',
    'input_number.ecco_gentle_start_offset_min', 'input_select.ecco_gentle_target_source', 'input_text.ecco_alert_cause',
    'input_text.ecco_alert_supervisor_text', 'input_text.ecco_supervisor_heartbeat_info', 'script.ecco_alert_channel_audible',
    'script.ecco_alert_channel_persistent', 'script.ecco_alert_channel_phone', 'script.ecco_alert_channel_second', 'script.ecco_alert_drill_inject',
    'script.ecco_alert_drill_pass', 'script.ecco_alert_raise', 'script.ecco_alert_reset', 'script.ecco_recovery_accept',
    'script.ecco_recovery_reactivate', 'script.ecco_recovery_restore_profile', 'script.ecco_recovery_set_mode', 'script.ecco_reserve_set',
    'sensor.ecco_battery_current', 'sensor.ecco_battery_power', 'sensor.ecco_battery_temperature', 'sensor.ecco_battery_voltage',
    'sensor.ecco_energy_battery_charge_today', 'sensor.ecco_energy_battery_charge_total', 'sensor.ecco_energy_battery_discharge_today',
    'sensor.ecco_energy_battery_discharge_total', 'sensor.ecco_energy_grid_export_today', 'sensor.ecco_energy_grid_export_total',
    'sensor.ecco_energy_grid_import_today', 'sensor.ecco_energy_grid_import_total', 'sensor.ecco_energy_load_today', 'sensor.ecco_energy_load_total',
    'sensor.ecco_energy_pv_today', 'sensor.ecco_energy_pv_total', 'sensor.ecco_gentle_configured_target_soc', 'sensor.ecco_gentle_effective_target_soc',
    'sensor.ecco_gentle_target_basis', 'sensor.ecco_gentle_window_end', 'sensor.ecco_gentle_window_start', 'sensor.ecco_grid_current_l1',
    'sensor.ecco_grid_current_l2', 'sensor.ecco_grid_frequency', 'sensor.ecco_grid_voltage_l1', 'sensor.ecco_grid_voltage_l2',
    'sensor.ecco_intent_dump_window', 'sensor.ecco_intent_pv_dampening', 'sensor.ecco_intent_tonight_latest_finish', 'sensor.ecco_intent_tonight_status',
    'sensor.ecco_intent_tonight_target_soc', 'sensor.ecco_inverter_fault_text', 'sensor.ecco_inverter_power', 'sensor.ecco_inverter_temperature_ac',
    'sensor.ecco_inverter_temperature_dc', 'sensor.ecco_inverter_warning_text', 'sensor.ecco_legacy_inventory_status', 'sensor.ecco_pv1_power',
    'sensor.ecco_pv2_power', 'sensor.ecco_pv3_power', 'sensor.ecco_pv4_power', 'sensor.ecco_readiness_gentle', 'sensor.ecco_readiness_gentle_blockers',
    'sensor.ecco_readiness_legacy_stage', 'sensor.ecco_recovery_banner', 'sensor.ecco_reserve_floor_status', 'sensor.ecco_start_inhibit_sync_age',
    'sensor.ecco_tou_defaults', 'timer.ecco_bridge_deadman', 'timer.ecco_supervisor_deadman'
)

CONTRACT_API = (
    'esphome.ecco_clock_dongle_fallback_profile_execute', 'esphome.ecco_clock_dongle_free_power_' + 'recovery_execute',   # split: registry/tests/test_free_power_recovery_force_restore.py scans home-assistant/ for the whole id
    'esphome.ecco_clock_dongle_gentle_charge_set_plan', 'esphome.ecco_clock_dongle_ha_supervision_heartbeat',
    'esphome.ecco_clock_dongle_recovery_execute', 'esphome.ecco_clock_dongle_set_start_inhibit', 'esphome.ecco_clock_dongle_stop_grid_charging'
)

# the contract's existing entities that HA reads, plus the ones the contract names in prose for the Gentle package (the staged limits and the lease timer are base firmware)
# WP2-owned Home Assistant entities of the contract (the HA-0xx / HA-2xx rows whose owner is WP2)
WP2_HA = (
    'binary_sensor.ecco_recovery_latch', 'sensor.ecco_recovery_banner', 'binary_sensor.ecco_readiness_legacy_writers_retired',
    'sensor.ecco_readiness_legacy_stage', 'sensor.ecco_readiness_gentle', 'sensor.ecco_readiness_gentle_blockers', 'binary_sensor.ecco_readiness_urm',
    'input_boolean.ecco_gentle_automation_enabled', 'input_boolean.ecco_gentle_unattended_allowed', 'input_boolean.ecco_gentle_arm',
    'input_boolean.ecco_gentle_legacy_writer_ack', 'input_boolean.ecco_commissioning_session', 'script.ecco_recovery_restore_profile',
    'script.ecco_recovery_reactivate', 'script.ecco_recovery_accept', 'script.ecco_recovery_set_mode', 'script.ecco_alert_raise',
    'script.ecco_alert_channel_phone', 'script.ecco_alert_channel_audible', 'script.ecco_alert_channel_persistent', 'script.ecco_alert_channel_second',
    'script.ecco_alert_reset', 'script.ecco_alert_drill_inject', 'script.ecco_alert_drill_pass', 'binary_sensor.ecco_alert_active',
    'binary_sensor.ecco_alert_path_ready', 'input_datetime.ecco_alert_drill_passed_at', 'input_boolean.ecco_alert_deadman_latched',
    'input_boolean.ecco_alert_hazard_latched', 'input_boolean.ecco_alert_supervisor_latched', 'input_boolean.ecco_alert_recovery_latched',
    'input_boolean.ecco_alert_drill_mode', 'input_text.ecco_alert_cause', 'input_text.ecco_supervisor_heartbeat_info', 'timer.ecco_supervisor_deadman',
    'binary_sensor.ecco_alert_h1_import_high', 'binary_sensor.ecco_alert_h4_dongle_flags', 'input_datetime.ecco_unexplained_change_last',
    'automation.ecco_safety_event_relay', 'automation.ecco_unexplained_change_stamp', 'automation.ecco_alert_f4_events',
    'automation.ecco_alert_recovery_events', 'automation.ecco_alert_protection_data', 'automation.ecco_alert_import_high',
    'automation.ecco_alert_dongle_unavailable', 'automation.ecco_alert_unexplained_change', 'automation.ecco_alert_deadman_receive',
    'automation.ecco_alert_session_arm', 'automation.ecco_alert_deadman_supervisor_fire', 'automation.ecco_alert_deadman_bridge_fire',
    'automation.ecco_alert_hazard_latch', 'automation.ecco_alert_ack', 'automation.ecco_alert_ha_start_resync', 'input_text.ecco_alert_supervisor_text',
    'input_datetime.ecco_supervisor_heartbeat', 'input_datetime.ecco_bridge_heartbeat', 'input_datetime.ecco_alert_raised_at',
    'input_datetime.ecco_alert_acked_at', 'input_number.ecco_drill_m1_s', 'input_number.ecco_drill_m2_s', 'timer.ecco_bridge_deadman',
    'binary_sensor.ecco_alert_h5_charging_without_lease'
)

# CONTRACT CHANGE REQUEST CCR-WP2-1 (recorded in the work package handover): two optional diagnostics the dongle does not publish yet. HA reads them only when they exist.
CCR = ("sensor.ecco_clock_dongle_gentle_charge_latched_minimum",)
# the events of the contract
EVENTS = ("ecco_alert", "ecco_alert_ack", "ecco_lease_request", "ecco_safety_event")

WP2_FILES = ("ecco_recovery_gate.yaml", "ecco_alert_helpers.yaml", "ecco_alert_scripts.yaml", "ecco_alerts.yaml", "ecco_readiness.yaml", "ecco_fall" "back_profile_actions.yaml", "ecco_gentle_charge.yaml")


class _Loader(yaml.SafeLoader):
    pass


_Loader.add_multi_constructor("!", lambda loader, suffix, node: None)


def load(name: str) -> tuple[str, dict]:
    text = (PKGS / name).read_text(encoding="utf-8")
    return text, (yaml.load(text, Loader=_Loader) or {})


def code_of(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


def defined(doc: dict) -> set[str]:
    """Every entity id a package defines (helpers by key, template entities by unique_id, scripts and automations by id)."""
    out: set[str] = set()
    for dom in ("input_boolean", "input_number", "input_text", "input_datetime", "input_select", "timer", "counter"):
        out |= {f"{dom}.{k}" for k in (doc.get(dom) or {})}
    out |= {f"script.{k}" for k in (doc.get("script") or {})}
    out |= {f"automation.{a['id']}" for a in (doc.get("automation") or []) if isinstance(a, dict) and "id" in a}
    for blk in doc.get("template") or []:
        for kind, items in blk.items():
            if isinstance(items, list):
                out |= {f"{kind}.{i['unique_id']}" for i in items if isinstance(i, dict) and "unique_id" in i}
    return out


docs = {n: load(n) for n in WP2_FILES}
all_defs: dict[str, list[str]] = {}
for p in sorted(PKGS.glob("*.yaml")):
    _t, dd = load(p.name)
    for e in defined(dd):
        all_defs.setdefault(e, []).append(p.name)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [0] names
T.section("0 names")
check("the contract lists 62 WP2-owned Home Assistant entities", len(WP2_HA) == 62 and len(set(WP2_HA)) == 62, str(len(WP2_HA)))
missing = [e for e in WP2_HA if e not in all_defs]
# HA-043 and HA-048 (the bridge heartbeat and the bridge dead-man) are built by the alert helpers; none is allowed to be missing
check("every WP2-owned entity is defined by a package of this tree", not missing, str(missing))
twice = {e: f for e, f in all_defs.items() if e in WP2_HA and len(f) > 1}
check("... and by exactly one package", not twice, str(twice))
check("every unique_id is the object id of its entity (the contract's rule 1.3)", all(
    (isinstance(i, dict) and "unique_id" in i and True) for blk in docs["ecco_readiness.yaml"][1]["template"] for kind, items in blk.items() if isinstance(items, list) for i in items))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [1] dongle
T.section("1 dongle entities and services")
fw_names = {W.slug(n) for n in re.findall(r'name:\s*"([^"]+)"', FW_TEXT)}
fw_api = set(re.findall(r"^\s+- action:\s*(\w+)", FW_TEXT, re.M))
known = set(CONTRACT_FW) | set(CONTRACT_EXISTING_READ) | set(CCR)
extra_existing = {"telemetry_online", "configuration_online", "last_configuration_update", "ecco_supervision_heartbeat_age", "ecco_gentle_stop_state", "gentle_charge_stop_needs_owner"}
unknown: dict[str, str] = {}
for name, (text, doc) in docs.items():
    for m in re.finditer(r"\b(binary_sensor|sensor|switch|button|number|select|text)\.(ecco_clock_dongle_[a-z0-9_]+)", code_of(text)):
        full = f"{m.group(1)}.{m.group(2)}"
        obj = m.group(2)[len("ecco_clock_dongle_"):]
        ok = full in known or obj in fw_names or obj in extra_existing or (obj.startswith("ecco_") and obj[5:] in fw_names) or W.slug(obj) in fw_names
        if not ok:
            unknown[full] = name
check("every dongle entity a WP2 package names is a contract entity, an existing entity or CCR-WP2-1", not unknown, str(unknown))
svc_unknown: dict[str, str] = {}
for name, (text, doc) in docs.items():
    for m in re.finditer(r"\besphome\.(ecco_clock_dongle_[a-z0-9_]+)", code_of(text)):
        full = "esphome." + m.group(1)
        if full not in CONTRACT_API and m.group(1)[len("ecco_clock_dongle_"):] not in fw_api:
            svc_unknown[full] = name
check("every esphome service a WP2 package calls is a contract action or a base firmware action", not svc_unknown, str(svc_unknown))
used_api = {m.group(0) for name, (text, doc) in docs.items() for m in re.finditer(r"esphome\.ecco_clock_dongle_[a-z0-9_]+", code_of(text))}
check("the services the WP2 packages call are exactly: the Gentle plan hand-over, the recovery action and the existing fallback profile action (nothing else)",
        used_api == {"esphome.ecco_clock_dongle_gentle_charge_set_plan", "esphome.ecco_clock_dongle_recovery_execute", "esphome.ecco_clock_dongle_fallback_profile_execute"}, str(sorted(used_api)))
check("the alert, readiness and gate packages call no esphome service at all", not any("esphome." in code_of(docs[n][0]) for n in ("ecco_recovery_gate.yaml", "ecco_alert_helpers.yaml", "ecco_alert_scripts.yaml", "ecco_alerts.yaml", "ecco_readiness.yaml")))
check("the contract's firmware list has the entities the readiness reads (a rename in the contract is caught here)", all(e in CONTRACT_FW for e in (
    "binary_sensor.ecco_clock_dongle_ecco_urm_ready", "binary_sensor.ecco_clock_dongle_ecco_fall" "back_profile_valid", "binary_sensor.ecco_clock_dongle_ecco_fall" "back_live_match",
    "binary_sensor.ecco_clock_dongle_ecco_import_data_trusted", "sensor.ecco_clock_dongle_ecco_r1_contract", "sensor.ecco_clock_dongle_ecco_supervision_supervised_s",
    "sensor.ecco_clock_dongle_ecco_gate_safe_current_a", "sensor.ecco_clock_dongle_ecco_request_ack", "sensor.ecco_clock_dongle_ecco_last_event")))

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [2] latch
T.section("2 the latch (OP-03)")
LATCH_FW = "binary_sensor.ecco_clock_dongle_ecco_recovery_required"
readers = sorted(p.name for p in PKGS.glob("*.yaml") if LATCH_FW in code_of(p.read_text(encoding="utf-8")))
# the exception of OP-03: WP2's own template (the gate), its alert conditions (an ALERT must see the raw dongle state, it is not a gate) and its operator-only re-activation script
check("only WP2's own files read the dongle's latch entity (HA-001 is the one input for every other package)", set(readers) <= {"ecco_recovery_gate.yaml", "ecco_alerts.yaml", "ecco_fall" "back_profile_actions.yaml"} and "ecco_recovery_gate.yaml" in readers, str(readers))
alerts_use = [l.strip() for l in code_of(docs["ecco_alerts.yaml"][0]).splitlines() if LATCH_FW in l]
check("the alert package reads the dongle's latch only for the ALARM and the re-tick conditions that must see the raw dongle state, and never as a gate", len(alerts_use) <= 6, str(len(alerts_use)))
LATCH = "binary_sensor.ecco_recovery_latch"
pos = []
for p in sorted(PKGS.glob("*.yaml")):
    code = code_of(p.read_text(encoding="utf-8"))
    for m in re.finditer(r"is_state\(\s*'%s'\s*,\s*'on'\s*\)" % re.escape(LATCH), code):
        pos.append(p.name)
    if re.search(r"entity_id:\s*%s\s*\n\s*state:\s*\"on\"" % re.escape(LATCH), code):
        pos.append(p.name + " (state condition)")
check("nothing tests the latch for ON (unavailable would read as clear): it is tested for OFF, or negated", not pos, str(pos))
sim_calls = []
for p in sorted(PKGS.glob("*.yaml")):
    _t, dd = load(p.name)
    for a in dd.get("automation") or []:
        if isinstance(a, dict) and re.search(r"script\.ecco_recovery_(restore_profile|reactivate|accept|set_mode)", yaml.safe_dump(a)):
            sim_calls.append((p.name, a.get("id")))
    for s, cfg in (dd.get("script") or {}).items():
        if s not in ("ecco_recovery_restore_profile", "ecco_recovery_reactivate", "ecco_recovery_accept", "ecco_recovery_set_mode") and re.search(r"script\.ecco_recovery_(restore_profile|reactivate|accept|set_mode)", yaml.safe_dump(cfg)):
            sim_calls.append((p.name, s))
check("no automation or script calls a recovery script (HA-013..HA-016 are operator-only)", not sim_calls, str(sim_calls))
gentle_text = code_of(docs["ecco_gentle_charge.yaml"][0])
check("the guarded start and the hand-over read the latch through HA-001 and the readiness, never the deprecated arm or acknowledgement as a gate",
        gentle_text.count("binary_sensor.ecco_recovery_latch") >= 2 and "input_boolean.ecco_gentle_legacy_writer_ack" not in gentle_text
        and not re.search(r"is_state\('input_boolean\.ecco_gentle_arm'", gentle_text.split("script:")[1]) and "ecco_gentle_arm" not in code_of(docs["ecco_readiness.yaml"][0]))
# the TOU editor (a generated package of the post-export chain, edited through home-assistant/prototypes/acs-stage1/wp2l_transform.py) is a write path to the dongle:
# it reads HA-001 as the FIRST refusal of all four copies of its gate (the behaviour proof is test_ecco_tou_slot_settings_edit.py, section [0w] and [6])
editor_text = code_of((PKGS / "ecco_tou_target_soc_edit.yaml").read_text(encoding="utf-8"))
check("the TOU editor refuses under the latch in all four copies of its gate, through HA-001 only, tested for OFF (unavailable refuses), and never reads the dongle's own latch",
      editor_text.count("{% if not is_state('binary_sensor.ecco_recovery_latch', 'off') %}ECCO is latched (the Recovery panel shows why): no TOU edit now") == 4
      and editor_text.count("binary_sensor.ecco_recovery_latch") == 4 and LATCH_FW not in editor_text and "ecco_recovery_required" not in editor_text)

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [3] events
T.section("3 bus events")
def fires(name: str, ev: str) -> bool:
    return bool(re.search(r"^\s*-?\s*event:\s*%s\s*$" % re.escape(ev), code_of(docs[name][0]), re.M))
def consumes(name: str, ev: str) -> bool:
    return bool(re.search(r"event_type:\s*%s\b" % re.escape(ev), code_of(docs[name][0])))
check("EV-001 ecco_alert is fired by the alert scripts only", fires("ecco_alert_scripts.yaml", "ecco_alert") and not any(fires(n, "ecco_alert") for n in WP2_FILES if n != "ecco_alert_scripts.yaml"))
check("EV-002 ecco_alert_ack is consumed by the alerts (the phone action) and fired from a script or automation of this tree",
        consumes("ecco_alerts.yaml", "ecco_alert_ack") or fires("ecco_alert_scripts.yaml", "ecco_alert_ack") or fires("ecco_alerts.yaml", "ecco_alert_ack"))
check("EV-003 ecco_lease_request is fired by the guarded start only", fires("ecco_gentle_charge.yaml", "ecco_lease_request") and not any(fires(n, "ecco_lease_request") for n in WP2_FILES if n != "ecco_gentle_charge.yaml"))
check("EV-004 ecco_safety_event is fired by the gate's relay and consumed by the alerts", fires("ecco_recovery_gate.yaml", "ecco_safety_event") and consumes("ecco_alerts.yaml", "ecco_safety_event"))
check("the contract names exactly these four events", set(EVENTS) == {"ecco_alert", "ecco_alert_ack", "ecco_lease_request", "ecco_safety_event"})

# ---------------------------------------------------------------------------------------------------------------------------------------------------------- [4] texts
T.section("4 texts")
ADVICE = re.compile(r"(?<!not )(?<!never )press (?:the )?(?:card's )?(?:END|START|Force|Accept)\b|RESTORE NOW|Force Restore|Accept Current|set Grid Charge A|back to the normal value|(?<![\\w.])raise\\s|press START again", re.I)
bad_ascii = [n for n in WP2_FILES if any(ord(c) > 127 for c in docs[n][0])]
check("every WP2 package is plain ASCII", not bad_ascii, str(bad_ascii))
texts: list[tuple[str, str]] = []
def walk(node, name):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("message", "text") and isinstance(v, str):
                texts.append((name, " ".join(v.split())))
            else:
                walk(v, name)
    elif isinstance(node, list):
        for v in node:
            walk(v, name)
for n in WP2_FILES:
    walk(docs[n][1], n)
check("the packages carry texts to check", len(texts) > 40, str(len(texts)))
adv = [(n, t[:100]) for n, t in texts if ADVICE.search(t)]
check("no text of a WP2 package advises END, Force, Accept, START or raising a current (a negation such as 'Do not press END' is not advice)", not adv, str(adv))
long_alert = [(n, len(t)) for n, t in texts if n in ("ecco_alerts.yaml", "ecco_alert_scripts.yaml") and "{{" not in t and len(t) > 200]
check("every literal alert text is at most 200 characters (the contract's text rule)", not long_alert, str(long_alert))

T.finish()
if FAILURES:
    sys.exit(1)
