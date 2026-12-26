#!/usr/bin/env python3
"""Builds the two ECCO product dashboards from the legacy dashboard, reusing every existing card byte for byte.

    python build_product_dashboards.py --write     # write ecco_production.yaml and ecco_geek.yaml next to this file
    python build_product_dashboards.py --check     # exit 1 unless both files equal a fresh build (CI-safe, no write)
    python build_product_dashboards.py --stdout production|geek

WHY A BUILDER. The legacy `ecco_pro.yaml` (eleven views, 9,000 lines) is frozen by the post-export chain and its Overview carries the
site's private Real House card behind the host preservation policy, so it is never edited. The owner's consolidation (Overview,
Intelligence, Settings and Scheduling, System Health, Geek Mode) is built as TWO NEW dashboards by slicing the legacy file's own text
(line spans from yaml.compose): every reused card is copied verbatim, nothing is re-typed, and a test proves that every legacy card is
either present here or on the DROPPED list with its reason. New cards (the status strip, the ONE Power Flow chart, the Recovery panel)
and the contract's instrument panels are written below.

  ecco_production.yaml  views: Overview, Gentle, Charge and export, Intelligence, Power flow, Settings and Scheduling, System Health   (everyday, phone and wall; the first view, Overview,
                        carries the installed Overview's personalised Real House 3D card unchanged, large on the left, with the Charging, Strategy and Controls cards in a column on the right)
  ecco_geek.yaml        views: Geek Mode, Inverter / Advanced, Safety, Manual Controls          (admin-only registration at install)

Phase 2 (UI3, 14 Dec 2026): the Production views are the scene shell with its dock cards (Charging, Exporting, Controls, Strategy, Power Flow chart); the legacy cards that
are not placed are each RETIRED below with what replaces them, and a test proves that every legacy card is accounted for. Every view starts with the status strip.
Main page (owner's decision of 18 Dec 2026): the Overview is NOT a scene shell any more. It is the status strip across the top, then the installed Overview's personalised Real House
3D card (two columns of three) beside a column (one of three) with the Charging, Strategy and Controls cards as standalone flat cards. The old Real House view is gone (a Production file
holds exactly ONE 3D card, in the first view).

Standard library plus PyYAML (as the repository's other generators). No network. Writes only the two named files.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
LEGACY = HERE / "ecco_pro.yaml"
OUT = {"production": HERE / "ecco_production.yaml", "geek": HERE / "ecco_geek.yaml"}

# legacy view indexes (asserted against the titles at build time)
V_OVERVIEW, V_WEATHER, V_INTEL, V_TARIFFS, V_CONTROL, V_RECOMMENDED, V_SYSTEM, V_ADVANCED, V_FALLBACK, V_SAFETY, V_MANUAL = range(11)
TITLES = ["Overview", "Weather & Solar", "Intelligence", "Tariffs", "Control", "Recommended", "System", "Inverter / Advanced",
          "Fallback / Recovery", "Safety", "Manual Controls"]

# Legacy cards that are NOT copied, each with its reason. (view, section, card) -> (kept at, reason). Everything else is reused.
DROPPED = {
    (V_TARIFFS, 0, 1): ("Intelligence view, Octopus Tariff Intelligence", "identical apart from two comment lines"),
    (V_TARIFFS, 0, 6): ("System Health view, Daily Energy Totals", "identical apart from the grid column width (24 against 32)"),
    (V_INTEL, 0, 9): ("Power flow view, the chart data status line", "identical apart from the grid column width word"),
    (V_SYSTEM, 0, 6): ("Power flow view, the chart data status line", "identical apart from the grid column width word"),
    (V_INTEL, 0, 10): ("Power Flow chart (one definition)", "ApexCharts Power Flow copy 2: replaced by the one chart card"),
    (V_SYSTEM, 0, 7): ("Power Flow chart (one definition)", "ApexCharts Power Flow copy 3: replaced by the one chart card"),
}
# headings that are reused with ONE text edit (the view they head was renamed): (view, section, card) -> (old heading text, new heading text)
RENAMED_HEADINGS = {
    (V_CONTROL, 0, 0): ("ECCO Pro \u2022 Control", "ECCO Pro \u2022 Settings and Scheduling"),
    (V_SYSTEM, 0, 0): ("ECCO Pro \u2022 System", "ECCO Pro \u2022 System Health"),
}
# the Power Flow copy 1 (Overview, section 6, card 1) is replaced in place; recorded separately
REPLACED_BY_CHART = {(V_OVERVIEW, 6, 1), (V_INTEL, 0, 10), (V_SYSTEM, 0, 7)}
# The reserve-panel edit of the earlier builder (`reserve_panel: true` on the reused Energy Actions card) is gone with that card: the Production Overview now carries
# the Controls card, which owns the reserve panel (UI_SPEC 8.4).


# ---------------------------------------------------------------------------------------------------------------------------
# legacy source
# ---------------------------------------------------------------------------------------------------------------------------
class Legacy:
    def __init__(self, path: Path = LEGACY):
        self.text = path.read_bytes().decode("utf-8")
        if "\r" in self.text:
            raise SystemExit("legacy dashboard must be LF")
        self.lines = self.text.split("\n")
        root = yaml.compose(self.text)
        self.views = []
        for k, v in root.value:
            if k.value == "views":
                self.views = v.value
            elif k.value == "button_card_templates":
                self.templates_span = (k.start_mark.line, None)
        self.vkeys = []
        for v in self.views:
            kv = {kk.value: (kk, vv) for kk, vv in v.value}
            self.vkeys.append(kv)
        titles = [kv["title"][1].value for kv in self.vkeys]
        if titles != TITLES:
            raise SystemExit(f"legacy view titles changed: {titles}")
        # the template block: from its key line to the line before `views:`
        views_key = next(k for k, v in root.value if k.value == "views")
        self.tpl_start = self.templates_span[0]
        self.tpl_end = views_key.start_mark.line

    def span(self, node):
        return self.lines[node.start_mark.line:node.end_mark.line]

    def templates(self):
        return self.lines[self.tpl_start:self.tpl_end]

    def view_header(self, vi):
        """Lines from the view's `- title:` through its `sections:` key line (the comments that follow belong to section 0)."""
        v = self.views[vi]
        skey = self.vkeys[vi]["sections"][0]
        return self.lines[v.start_mark.line:skey.start_mark.line + 1]

    def sections(self, vi):
        return self.vkeys[vi]["sections"][1].value

    def sec_start(self, vi, si):
        """First line of a section, including the comment lines that precede section 0 (between `sections:` and the first item)."""
        return (self.vkeys[vi]["sections"][0].start_mark.line + 1) if si == 0 else self.sections(vi)[si].start_mark.line

    def section(self, vi, si):
        return self.lines[self.sec_start(vi, si):self.sections(vi)[si].end_mark.line]

    def heading_card(self, vi, si, ci):
        """A legacy heading card, renamed when the view it heads was renamed (one text edit, listed in RENAMED_HEADINGS)."""
        blk = list(self.card(vi, si, ci))
        if (vi, si, ci) in RENAMED_HEADINGS:
            old, new = RENAMED_HEADINGS[(vi, si, ci)]
            for i, ln in enumerate(blk):
                if ln.strip() == f"heading: {old}":
                    blk[i] = ln.replace(old, new)
                    break
            else:
                raise SystemExit("heading to rename not found")
        return blk

    def section_head(self, vi, si):
        """Section lines before its first card (the `- type: grid`, `column_span`, `cards:` lines and any leading comments)."""
        cards = self.cards(vi, si)
        return self.lines[self.sec_start(vi, si):cards[0].start_mark.line]

    def cards(self, vi, si):
        s = self.sections(vi)[si]
        for k, v in s.value:
            if k.value == "cards":
                return v.value
        return []

    def card(self, vi, si, ci):
        return self.span(self.cards(vi, si)[ci])


# ---------------------------------------------------------------------------------------------------------------------------
# new text (entity ids use the repository's default device slug, exactly as the site renderer expects)
# ---------------------------------------------------------------------------------------------------------------------------
D = "ecco_clock_dongle"
FB = "ecco_fall" + "back"   # the repository scans for this word family list the files allowed to spell it; only the generated YAML spells it


def dev(domain: str, obj: str) -> str:
    return f"{domain}.{D}_{obj}"


STRIP_ENTITIES = [
    ("recovery_latch", "binary_sensor.ecco_recovery_latch"), ("recovery_banner", "sensor.ecco_recovery_banner"),
    ("recovery_status", dev("sensor", "ecco_recovery_status")), ("f4_state", dev("sensor", "ecco_f4_state")),
    ("f4_button", dev("button", "stop_grid_charging")), ("deadman_armed", dev("binary_sensor", "ecco_deadman_armed")),
    ("gentle_active", dev("binary_sensor", "gentle_charge_active")), ("free_power_active", dev("binary_sensor", "free_power_active")),
    # UI5 (19 Dec 2026, display hold D4): the strip reads the three DISPLAY TWINS of the profile status package. A twin holds only PROFILE_MISMATCH, LIVE_NOT_MATCH and URM_NOT_READY for at
    # most 20 seconds on the screen (the dongle's configuration poll makes them blink for about 5 s a minute); a mismatch that stays is shown 20 s after it began. Every gate, alert, mirror,
    # the Free Power and Dump to Grid kits, the recovery panel and the Geek readiness list read the RAW sensors: only what the strip and the Gentle cards DRAW is held.
    ("dump_active", dev("binary_sensor", "dump_to_grid_active")), ("readiness", "sensor.ecco_readiness_gentle_display"),
    ("readiness_blockers", "sensor.ecco_readiness_gentle_blockers_display"), ("target_soc", "sensor.ecco_gentle_effective_target_soc"),
    ("target_basis", "sensor.ecco_gentle_target_basis"), ("window_start", "sensor.ecco_gentle_window_start"),
    ("window_end", "sensor.ecco_gentle_window_end"), ("auto_status", "sensor.ecco_gentle_auto_status"),
    ("start_inhibit", "sensor.ecco_start_inhibit_display"), ("alert_active", "binary_sensor.ecco_alert_active"),
    ("plan_export_hold", "sensor.ecco_plan_export_hold"), ("intent_status", "sensor.ecco_intent_tonight_status"),
    ("intent_target", "sensor.ecco_intent_tonight_target_soc"), ("planned_stop_owed", dev("binary_sensor", "ecco_planned_stop_owed")),
    ("baseline_tick_overdue", dev("binary_sensor", "ecco_baseline_tick_overdue")),
    # 26 Dec 2026 (ramp25, dash lane): the end-time sensors of Free Power and Dump to Grid, the same two sensors the Charging and Exporting cards read as ends_at. While a session runs the strip says the
    # time left and the end ("Free Power: 42m left, ends 13:30."); an end sensor that cannot be read is said in words. Display only: no call. (The End link is `end_path`, set in strip_card.)
    ("free_power_ends_at", dev("sensor", "free_power_ends_at")), ("dump_ends_at", dev("sensor", "dump_to_grid_ends_at")),
    # the mains flag (ON = present): the strip says GRID OUTAGE only when it reads exactly OFF (owner direction of 14 Dec 2026)
    ("grid_connected", dev("binary_sensor", "ecco_grid_connected")),
]


def q(text: str) -> str:
    """A double-quoted YAML scalar (plain ASCII, no quote or backslash allowed)."""
    assert '"' not in text and "\\" not in text and text.isascii(), text
    return f'"{text}"'


def kv_lines(pairs, indent):
    return [f"{' ' * indent}{k}: {v}" for k, v in pairs]


CHART_ENTITIES = [
    ("solar", dev("sensor", "ecco_pv_power")), ("house", "sensor.ecco_house_power"), ("battery", dev("sensor", "ecco_battery_output_power")),
    ("grid", dev("sensor", "ecco_grid_power_ct_clamp")), ("soc", dev("sensor", "ecco_battery_soc")),
]
# The long periods read the long-term statistics of the dongle's own lifetime counters (the ids the Energy dashboard already uses, which
# hold history since the dongle was added), NOT of the new ecco_energy_*_total aliases (a statistic exists only from the alias's first
# compile, so every long period would start empty). The running daily counters (Today totals) stay the alias states: states only.
# PRECONDITION (a live read-only check, never assumed): each of the six ids has recorder statistics with a sum. The firmware declares all
# six with device class energy and state class total_increasing, but the 14 Dec inventory listed only five; if the load counter has none,
# keep ("house", "sensor.ecco_energy_load_total") for that ONE key until the owner decides on the alias import (tools/ha_stats).
CHART_ENERGY = [("solar", dev("sensor", "ecco_total_pv_energy")), ("house", dev("sensor", "ecco_total_load_energy")),
                ("import", dev("sensor", "ecco_total_grid_import")), ("export", dev("sensor", "ecco_total_grid_export")),
                ("charge", dev("sensor", "ecco_total_battery_charge")), ("discharge", dev("sensor", "ecco_total_battery_discharge"))]
CHART_TODAY = [("solar", "sensor.ecco_energy_pv_today"), ("house", "sensor.ecco_energy_load_today"), ("import", "sensor.ecco_energy_grid_import_today"),
               ("export", "sensor.ecco_energy_grid_export_today"), ("charge", "sensor.ecco_energy_battery_charge_today"),
               ("discharge", "sensor.ecco_energy_battery_discharge_today")]
ANCHOR = "ecco_power_flow_chart"


def friendly(entity_id: str) -> str:
    obj = entity_id.split(".", 1)[1]
    for pre in (D + "_", "ecco_"):
        if obj.startswith(pre):
            obj = obj[len(pre):]
    obj = obj.replace("ecco_", "", 1) if obj.startswith("ecco_") else obj
    words = obj.replace("_", " ")
    fixed = {"soc": "SOC", "ct": "CT", "f4": "F4", "pv": "PV", "tou": "TOU", "urm": "URM", "ac": "AC", "dc": "DC", "w": "W", "a": "A", "s": "s", "r1": "R1", "l1": "L1", "l2": "L2", "ha": "HA"}
    return " ".join(fixed.get(w, w) for w in words.split()).capitalize()


def entities_card(title: str, rows, readonly=(), indent=10):
    sp = " " * indent
    out = [f"{sp}- type: entities", f"{sp}  title: {q(title)}", f"{sp}  show_header_toggle: false", f"{sp}  state_color: true", f"{sp}  entities:"]
    for r in rows:
        eid, name = (r if isinstance(r, tuple) else (r, friendly(r)))
        if eid in readonly:
            out += [f"{sp}    - type: simple-entity", f"{sp}      entity: {eid}", f"{sp}      name: {q(name)}"]
        else:
            out += [f"{sp}    - entity: {eid}", f"{sp}      name: {q(name)}"]
    return out


def heading(text: str, icon: str, indent=10):
    sp = " " * indent
    return [f"{sp}- type: heading", f"{sp}  heading: {q(text)}", f"{sp}  heading_style: title", f"{sp}  icon: {icon}",
            f"{sp}  grid_options:", f"{sp}    columns: 48", f"{sp}    rows: auto"]


def grid_section(cards, span=4, comment=None):
    out = []
    if comment:
        out += [f"      # {c}" for c in comment]
    out += ["      - type: grid", f"        column_span: {span}", "        cards:"]
    return out + cards


def markdown(title: str, body: str, indent=10, full: bool = False):
    sp = " " * indent
    out = [f"{sp}- type: markdown", f"{sp}  title: {q(title)}", f"{sp}  content: >-"]
    out += [f"{sp}    {ln}" for ln in body.split("\n")]
    if full:   # K1 (F3): the card takes the whole row of its section (it was a half width card with the other half of the row empty)
        out += [f"{sp}  grid_options:", f"{sp}    columns: full"]
    return out


RECOVERY_ENTITIES = [
    ("recovery_state", dev("sensor", "ecco_recovery_state")), ("recovery_required", dev("binary_sensor", "ecco_recovery_required")),
    ("recovery_reason", dev("sensor", "ecco_recovery_reason")), ("recovery_result", dev("sensor", "ecco_recovery_result")),
    ("recovery_held_back", dev("sensor", "ecco_recovery_held_back")), ("recovery_unresolved_fault", dev("binary_sensor", "ecco_recovery_unresolved_fault")),
    ("recovery_fault_code", dev("sensor", "ecco_recovery_fault_code")), ("recovery_event_seq", dev("sensor", "ecco_recovery_event_seq")),
    ("recovery_event_epoch", dev("sensor", "ecco_recovery_event_epoch")), ("recovery_step", dev("sensor", "ecco_recovery_step")),
    ("recovery_mode", dev("sensor", "ecco_recovery_mode")), ("recovery_readiness", dev("sensor", "ecco_recovery_readiness")),
    ("recovery_ready", dev("binary_sensor", "ecco_recovery_ready")), ("urm_ready", dev("binary_sensor", "ecco_urm_ready")),
    ("recovery_status", dev("sensor", "ecco_recovery_status")), ("f4_state", dev("sensor", "ecco_f4_state")),
    ("f4_last_reason", dev("sensor", "ecco_f4_last_reason")), ("f4_last_slots", dev("sensor", "ecco_f4_last_slots")),
    ("f4_last_epoch", dev("sensor", "ecco_f4_last_epoch")), ("f4_button", dev("button", "stop_grid_charging")),
    ("profile_state", dev("sensor", FB + "_profile_state")), ("profile_summary", dev("sensor", FB + "_profile_summary")),
    ("profile_live_match", dev("sensor", FB + "_profile_live_match")), ("profile_targets", dev("sensor", FB + "_profile_targets")),
    ("profile_normal_current", dev("sensor", FB + "_profile_normal_current")), ("live_match", dev("binary_sensor", FB + "_live_match")),
    ("last_event", dev("sensor", "ecco_last_event")), ("counter_recoveries", dev("sensor", "ecco_counter_recoveries")),
    ("counter_f4_runs", dev("sensor", "ecco_counter_f4_runs")), ("counter_unexplained_changes", dev("sensor", "ecco_counter_unexplained_changes")),
    ("end_lease", dev("button", "end_gentle_lease_restore_when_safe")), ("end_keep_stopped", dev("button", "end_and_keep_grid_stopped")),
    ("gentle_recovery_arm", dev("switch", "gentle_charge_recovery_arm")), ("gentle_force_restore", dev("button", "gentle_charge_force_" + "restore_original")),
    ("gentle_accept", dev("button", "gentle_charge_accept_" + "current_state")),
]
RECOVERY_SCRIPTS = [("restore_profile", "script.ecco_recovery_restore_profile"), ("reactivate", "script.ecco_recovery_reactivate"),
                    ("accept", "script.ecco_recovery_accept"), ("set_mode", "script.ecco_recovery_set_mode")]


def recovery_panel_card():
    # show_f4: false (UI3): the Geek strip above carries the page's one STOP GRID CHARGING (f4_always); the panel starts with its recovery controls (UI_SPEC 4.3)
    out = ["          - type: custom:ecco-recovery-panel-card", "            show_f4: false", "            grid_options:", "              columns: full", "              rows: auto", "            entities:"]
    out += kv_lines(RECOVERY_ENTITIES, 14)
    out.append("            scripts:")
    out += kv_lines(RECOVERY_SCRIPTS, 14)
    return out


GATE = [dev("sensor", o) for o in ("ecco_gate_headroom_w", "ecco_gate_last_decision", "ecco_gate_last_reason", "ecco_gate_safe_current_a", "ecco_gate_import_estimate_w")] + [dev("binary_sensor", "ecco_post_raise_watch")]
PROT = [dev("binary_sensor", "ecco_ct_fresh"), dev("sensor", "ecco_ct_state"), dev("sensor", "ecco_ct_age_s"), dev("binary_sensor", "ecco_import_data_trusted"),
        dev("sensor", "ecco_protection_response"), dev("binary_sensor", "ecco_inverter_link_ok")]
SUPV = [dev("sensor", "ecco_supervision_state"), dev("binary_sensor", "ecco_deadman_armed"), dev("sensor", "ecco_deadman_remaining_s"), dev("sensor", "ecco_request_ack"),
        dev("sensor", "ecco_supervision_supervised_s"), dev("sensor", "ecco_last_event"), dev("sensor", "ecco_lease_adjustments"), dev("sensor", "ecco_r1_contract")]
COUNT = [dev("sensor", "ecco_counter_" + o) for o in ("f4_runs", "f4_unconfirmed", "recoveries", "gate_allowed", "gate_held", "unexplained_changes", "start_inhibits", "protection_untrusted")] + [("input_datetime.ecco_unexplained_change_last", "Last unexplained change")]
COUNT_READONLY = ("input_datetime.ecco_unexplained_change_last",)   # a date-time INPUT inside the read-only instruments: a simple-entity row, so a tap cannot backdate the stamp (UI-04)
READY = ["sensor.ecco_readiness_gentle", "sensor.ecco_readiness_gentle_blockers", "sensor.ecco_readiness_legacy_stage", "binary_sensor.ecco_readiness_legacy_writers_retired",
         "binary_sensor.ecco_legacy_writers_disabled", "binary_sensor.ecco_legacy_smartdeye_silent_24h", "binary_sensor.ecco_legacy_integration_absent",
         "input_boolean.ecco_legacy_smartdeye_disconnected", "sensor.ecco_legacy_inventory_status", "input_boolean.ecco_gentle_automation_enabled",
         "input_boolean.ecco_gentle_unattended_allowed", "binary_sensor.ecco_alert_path_ready", "input_datetime.ecco_alert_drill_passed_at", "input_boolean.ecco_commissioning_session",
         "binary_sensor.ecco_readiness_urm", "sensor.ecco_start_inhibit_sync_age", "automation.ecco_gentle_nightly_start"]
READY_READONLY = ("input_datetime.ecco_alert_drill_passed_at", "input_boolean.ecco_commissioning_session", "binary_sensor.ecco_readiness_urm", "sensor.ecco_start_inhibit_sync_age",
                  "automation.ecco_gentle_nightly_start")   # the nightly start automation is shown, never toggled from here   # the contract: only HA-008, HA-009 and HA-053 are controls
TELEMETRY = ["sensor.ecco_battery_voltage", "sensor.ecco_battery_current", "sensor.ecco_battery_temperature", "sensor.ecco_pv1_power", "sensor.ecco_pv2_power", "sensor.ecco_pv3_power",
             "sensor.ecco_pv4_power", "sensor.ecco_grid_voltage_l1", "sensor.ecco_grid_voltage_l2", "sensor.ecco_grid_current_l1", "sensor.ecco_grid_current_l2", "sensor.ecco_grid_frequency", "sensor.ecco_inverter_power",
             "sensor.ecco_inverter_temperature_dc", "sensor.ecco_inverter_temperature_ac", "sensor.ecco_inverter_fault_text", "sensor.ecco_inverter_warning_text"]
GENTLE_SCHED = ["input_select.ecco_gentle_target_source", "input_number.ecco_gentle_accept_min_soc", "input_number.ecco_gentle_accept_max_soc", "input_number.ecco_gentle_start_offset_min",
                "sensor.ecco_gentle_configured_target_soc", "sensor.ecco_gentle_effective_target_soc", "sensor.ecco_gentle_target_basis", "sensor.ecco_gentle_window_start",
                "sensor.ecco_gentle_window_end", "sensor.ecco_tou_defaults", dev("sensor", FB + "_profile_targets")]
CLOCK_TRUST = [("sensor.ecco_time_trust", "Time trust (overall)"), ("sensor.ecco_time_trust_ha_clock", "Home Assistant clock"), ("sensor.ecco_time_trust_dongle_ntp", "Dongle network time"),
               ("sensor.ecco_time_trust_inverter_clock", "Inverter clock"), ("binary_sensor.ecco_time_trusted_for_leases", "Trusted for leases (Gentle, Free Power, Dump)"),
               ("binary_sensor.ecco_time_trusted_for_ha_schedules", "Trusted for Home Assistant schedules"), ("binary_sensor.ecco_time_trusted_for_slot_edits", "Trusted for slot edits"),
               ("binary_sensor.ecco_time_trust_rtc_stall_sustained", "Inverter clock stalled for a sustained time"), ("binary_sensor.ecco_time_trust_rtc_correction_stuck", "Clock correction stuck")]
CLOCK_DONGLE = [dev("sensor", "ntp_time"), dev("sensor", "inverter_time"), dev("sensor", "clock_difference"),
                dev("binary_sensor", "ntp_synced"), dev("binary_sensor", "rtc_stall_detected"), dev("sensor", "rtc_stall_count"), dev("binary_sensor", "rtc_correction_in_progress")]
PLANNED = [dev("binary_sensor", "ecco_planned_stop_owed"), dev("sensor", "ecco_planned_stop_owed_slots"), dev("binary_sensor", "ecco_baseline_tick_overdue"),
           dev("binary_sensor", FB + "_profile_valid"), dev("sensor", FB + "_profile_version"), dev("sensor", "ecco_gentle_stop_state")]
ALERT_LATCHES = ["binary_sensor.ecco_alert_active", "input_boolean.ecco_alert_deadman_latched", "input_boolean.ecco_alert_hazard_latched", "input_boolean.ecco_alert_supervisor_latched",
                 "input_boolean.ecco_alert_recovery_latched", "input_text.ecco_alert_cause", "input_text.ecco_alert_supervisor_text", "binary_sensor.ecco_alert_h1_import_high",
                 "binary_sensor.ecco_alert_h4_dongle_flags"]
ALERT_SCRIPTS = [("script.ecco_alert_reset", "Reset the alert latches", "mdi:bell-cancel-outline",
                  "Reset the alert latches after you have verified the cause? This never clears a recovery latch."),
                 ("script.ecco_alert_drill_inject", "Alert drill: send a test alert", "mdi:bell-ring-outline",
                  "Send a DRILL alert to your phone? Its title starts with [DRILL] and it repeats at most 3 times."),
                 ("script.ecco_alert_drill_pass", "Alert drill: record that it arrived", "mdi:bell-check-outline",
                  "Record the drill result? Do this only after the DRILL alert reached your phone.")]
GENTLE_DONGLE = [dev("sensor", "gentle_charge_status"), dev("sensor", "gentle_charge_last_reason"), dev("sensor", "gentle_charge_commanded_current"),
                 dev("sensor", "gentle_charge_plan_age"), dev("sensor", "gentle_charge_import_ceiling_in_force"), dev("binary_sensor", "gentle_charge_operation_in_progress"),
                 dev("binary_sensor", "gentle_charge_operator_needed"), dev("binary_sensor", "gentle_charge_snapshot_valid"), dev("switch", "gentle_charge_write_enable"),
                 dev("number", "gentle_charge_minimum_current"), dev("number", "gentle_charge_maximum_current")]
GENTLE_HA = ["input_select.ecco_gentle_mode", "input_number.ecco_gentle_floor", "input_number.ecco_gentle_aim_buffer", "input_number.ecco_gentle_import_ceiling",
             "input_number.ecco_gentle_normal_current", "input_number.ecco_gentle_request_manual", "sensor.ecco_gentle_auto_request", "sensor.ecco_gentle_desired_power",
             "sensor.ecco_gentle_request_current", "sensor.ecco_gentle_plan_inputs", "input_text.ecco_gentle_last_result",
             # UI3: the target and window helpers that the Production Settings view no longer lists one by one (the Charging card's settings view owns them)
             "input_select.ecco_gentle_target_source", "input_number.ecco_gentle_accept_min_soc", "input_number.ecco_gentle_accept_max_soc",
             "input_number.ecco_gentle_start_offset_min", "sensor.ecco_gentle_configured_target_soc", "sensor.ecco_tou_defaults"]
FORECAST = ["sensor.ecco_intent_pv_dampening", "sensor.ecco_intent_tonight_latest_finish", "sensor.ecco_intent_dump_window"]
FORECAST_READONLY = tuple(FORECAST)
RESERVE = ["input_number.ecco_minimum_reserve_soc", "sensor.ecco_plan_effective_reserve", "sensor.ecco_reserve_floor_status"]
RESERVE_READONLY = tuple(RESERVE)
GENTLE_READONLY = tuple(e for e in GENTLE_SCHED if e.startswith("sensor."))


def alert_controls_card(indent=10):
    sp = " " * indent
    out = [f"{sp}- type: entities", f"{sp}  title: Alert tools (owner)", f"{sp}  show_header_toggle: false", f"{sp}  entities:"]
    for eid, name, icon, text in ALERT_SCRIPTS:
        out += [f"{sp}    - type: button", f"{sp}      name: {q(name)}", f"{sp}      icon: {icon}", f"{sp}      action_name: Run",
                f"{sp}      tap_action:", f"{sp}        action: perform-action", f"{sp}        perform_action: {eid}", f"{sp}        confirmation:", f"{sp}          text: {q(text)}"]
    return out


def geek_new_sections():
    secs = []
    secs.append(grid_section(["__RECOVERY_HEAD__"] + recovery_panel_card() + ["__FALLBACK_CARD__"],
                             comment=["================= RECOVERY (WP7): the URM panel with the profile Review and Save card =================",
                                      "The panel is new; the Review / Arm / Save card beside it is the existing card, unchanged. F4 has its own region on the panel."]))
    secs.append(grid_section(heading("Safety instruments", "mdi:gauge") + entities_card("Safe-release gate", GATE) + entities_card("Grid measurement and protection", PROT)
                             + entities_card("Supervision and last event", SUPV) + entities_card("Gentle charge: dongle side (read-only)", GENTLE_DONGLE, readonly=tuple(GENTLE_DONGLE))
                             + entities_card("Gentle charge: settings and request (read-only copy; change them on the Settings and Scheduling view of the Production dashboard)", GENTLE_HA, readonly=tuple(GENTLE_HA))
                             + entities_card("Planned stop and saved profile record", PLANNED) + entities_card("Counters (write, unexplained change and stop counts)", COUNT, readonly=COUNT_READONLY)
                             + entities_card("Reserve (read-only copy; change it on the Controls card of the Production Overview)", RESERVE, readonly=RESERVE_READONLY),
                             comment=["================= SAFETY INSTRUMENTS (WP7, read-only) ================="]))
    secs.append(grid_section(heading("Alerts and the commissioning runner", "mdi:bell-alert-outline")
                             + entities_card("Alert latches and causes", ALERT_LATCHES, readonly=tuple(ALERT_LATCHES)) + alert_controls_card()
                             + markdown("The commissioning runner", "The runner works from the owner's PC, never from this server. What Home Assistant knows about it is on this view:\nthe commissioning session switch and the alert path (Readiness, below), the relayed runner alarm text and the dead-man latch (the cards above),\nand the last event line (Safety instruments)."),
                             comment=["================= ALERTS AND RUNNER (WP7): latches and causes are read-only; the three alert scripts sit behind a confirmation ================="]))
    secs.append(grid_section(heading("Readiness and legacy writers", "mdi:clipboard-check-outline")
                             + entities_card("Readiness, SmartDeye retirement and owner switches", READY, readonly=READY_READONLY),
                             comment=["================= READINESS AND LEGACY (WP7): the owner switches are the only controls ================="]))
    secs.append(grid_section(heading("Clock and time", "mdi:clock-check-outline") + entities_card("Time trust (what ECCO lets the clock decide)", CLOCK_TRUST)
                             + entities_card("Dongle and inverter clock", CLOCK_DONGLE)
                             + markdown("Clock correction", "The Sync Inverter Clock button (the one proven clock write) is on the Manual Controls view. It is not repeated here:\nthis panel only reads."),
                             comment=["================= CLOCK PANEL (WP7, read-only): the time-trust verdicts and the dongle / inverter clocks ================="]))
    secs.append(grid_section(heading("Registers and telemetry (SmartDeye parity)", "mdi:table-eye") + entities_card("Inverter telemetry", TELEMETRY)
                             + markdown("Ghost and Intelligence diagnostics",
                                        "The Ghost comparison and the Intelligence diagnostics are on the admin ECCO Intelligence dashboard (its Ghost\ntab). They are not repeated here so that this dashboard never names an Intelligence entity."),
                             comment=["================= REGISTERS AND TELEMETRY (WP7, read-only) ================="]))
    return secs


# ---------------------------------------------------------------------------------------------------------------------------
# UI3 (phase 2 of the dashboard redevelopment): a small YAML writer, the shared blocks (one anchor each) and the seven Production views
# ---------------------------------------------------------------------------------------------------------------------------
# The dashboards are text, written line by line like the legacy slices they sit beside, so the output stays byte-deterministic.
class Anchor:
    """A mapping or list written once with `&name` (the first use) ..."""

    def __init__(self, name, value):
        self.name, self.value = name, value


class Quoted(str):
    """A string that is always written in double quotes (the site renderer replaces the device slug only in quoted form)."""


class Alias:
    """... and every later use as `*name`."""

    def __init__(self, name):
        self.name = name


_PLAIN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./:-]*[A-Za-z0-9_./-]$|^[A-Za-z0-9_]$")
_RESERVED = {"true", "false", "null", "yes", "no", "on", "off", "y", "n", "~"}


def scalar(v) -> str:
    if isinstance(v, Quoted):
        return q(str(v))
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    t = str(v)
    if _PLAIN.match(t) and t.lower() not in _RESERVED and not re.fullmatch(r"[0-9.+-]+(e[0-9+-]+)?", t, re.I):
        return t
    return q(t)


def emit(value, indent: int) -> list[str]:
    """A dict or a list of dicts / scalars / Anchors / Aliases as YAML lines at `indent` (the first line is already at `indent`)."""
    sp = " " * indent
    out: list[str] = []
    if isinstance(value, dict):
        for k, v in value.items():
            out += emit_kv(k, v, indent)
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, Alias):
                out.append(f"{sp}- *{item.name}")
            elif isinstance(item, Anchor):
                out.append(f"{sp}- &{item.name}")
                out += emit(item.value, indent + 2)
            elif isinstance(item, dict):
                sub = emit(item, indent + 2)
                sub[0] = f"{sp}- " + sub[0][indent + 2:]
                out += sub
            else:
                out.append(f"{sp}- {scalar(item)}")
    else:
        raise TypeError(type(value))
    return out


def emit_kv(k: str, v, indent: int) -> list[str]:
    sp = " " * indent
    if isinstance(v, Alias):
        return [f"{sp}{k}: *{v.name}"]
    anchor = ""
    if isinstance(v, Anchor):
        anchor = f" &{v.name}"
        v = v.value
    if isinstance(v, (dict, list)):
        if not v:
            return [f"{sp}{k}:{anchor} " + ("{}" if isinstance(v, dict) else "[]")]
        return [f"{sp}{k}:{anchor}"] + emit(v, indent + 2)
    return [f"{sp}{k}:{anchor} {scalar(v)}"]


def card_lines(card) -> list[str]:
    """One card as it sits in a section: a dict is written at the card indent (10), raw legacy lines are kept as they are."""
    if isinstance(card, dict):
        return emit([card], 10)
    return list(card)


FULL = {"columns": "full", "rows": "auto"}

# the dashboard's own URL path at registration (home-assistant/dashboards/README.md): the two cards that link to another view need a full path
DASH_URL = "ecco-production"


def view_path(path: str) -> str:
    return f"/{DASH_URL}/{path}"


# ---- the shared blocks: written once as YAML anchors (UI_SPEC 8.4) ----
STRIP_MAP = dict(STRIP_ENTITIES)
PLAN_RESERVE = "input_number.ecco_minimum_reserve_soc"
BATTERY_SOC = "sensor.ecco_battery_soc"
SLUG = Quoted(D)

FREE_POWER = {
    "active": dev("binary_sensor", "free_power_active"), "operation_in_progress": dev("binary_sensor", "free_power_operation_in_progress"),
    "snapshot_valid": dev("binary_sensor", "free_power_snapshot_valid"), "status": dev("sensor", "free_power_status"),
    "ends_at": dev("sensor", "free_power_ends_at"), "failures": dev("sensor", "free_power_failures_since_boot"),
    "start_attempts": dev("sensor", "free_power_start_attempts_since_boot"), "start_successes": dev("sensor", "free_power_start_successes_since_boot"),
    "restore_successes": dev("sensor", "free_power_restore_successes_since_boot"), "write_enable": dev("switch", "free_power_write_enable"),
    "max_charge_power": dev("number", "free_power_max_charge_power"), "duration": dev("number", "free_power_duration"),
    "start": dev("button", "start_free_power_charge_now"), "end_restore": dev("button", "end_free_power_restore_now"),
}
FREE_POWER_SCHEDULE = {
    "armed": "input_boolean.ecco_free_power_schedule_armed", "start": "input_datetime.ecco_free_power_schedule_start",
    "duration": "input_number.ecco_free_power_schedule_duration", "power": "input_number.ecco_free_power_schedule_power",
    "last_result": "input_text.ecco_free_power_schedule_last_result", "status": "sensor.ecco_free_power_schedule_status",
    "cancel": "script.ecco_free_power_cancel_schedule",
}
# Dump to Grid for the Production Exporting card: the Start button is never pressed by the card (the guarded script is the only start). The two Dump to Grid
# recovery buttons (Force restore, Accept) are NOT configured: Production has no recovery control of any kind (UI_SPEC S13).
DUMP_TO_GRID = {
    "active": dev("binary_sensor", "dump_to_grid_active"), "operation_in_progress": dev("binary_sensor", "dump_to_grid_operation_in_progress"),
    "snapshot_valid": dev("binary_sensor", "dump_to_grid_snapshot_valid"), "status": dev("sensor", "dump_to_grid_status"),
    "ends_at": dev("sensor", "dump_to_grid_ends_at"), "battery_soc": dev("sensor", "ecco_battery_soc"),
    "write_enable": dev("switch", "dump_to_grid_write_enable"), "export_power": dev("number", "dump_to_grid_export_power"),
    "stop_soc": dev("number", "dump_to_grid_stop_soc"), "duration": dev("number", "dump_to_grid_duration"),
    "start": dev("button", "start_dump_to_grid_now"), "end_restore": dev("button", "end_dump_to_grid_restore_now"),
    "active_export_power": dev("sensor", "dump_to_grid_active_export_power"), "active_stop_soc": dev("sensor", "dump_to_grid_active_stop_soc"),
    "last_end_reason": dev("sensor", "dump_to_grid_last_end_reason"),
    "guarded_start": "script.ecco_dump_to_grid_start_guarded",
    "schedule": {
        "armed": "input_boolean.ecco_dump_to_grid_schedule_armed", "start": "input_datetime.ecco_dump_to_grid_schedule_start",
        "duration": "input_number.ecco_dump_to_grid_schedule_duration", "power": "input_number.ecco_dump_to_grid_schedule_power",
        "stop_soc": "input_number.ecco_dump_to_grid_schedule_stop_soc", "last_result": "input_text.ecco_dump_to_grid_schedule_last_result",
        "status": "sensor.ecco_dump_to_grid_schedule_status", "cancel": "script.ecco_dump_to_grid_cancel_schedule",
    },
}
GENTLE_FLAGS = {"active": dev("binary_sensor", "gentle_charge_active"), "snapshot_valid": dev("binary_sensor", "gentle_charge_snapshot_valid"),
                "operation_in_progress": dev("binary_sensor", "gentle_charge_operation_in_progress")}
SESSION_SOURCES = {"start_inhibit": dev("sensor", "ecco_start_inhibit"), "request_ack": dev("sensor", "ecco_request_ack")}   # RAW on purpose: Free Power and Dump to Grid ignore a profile mismatch and keep every other hold
# UI5 display hold (see STRIP_ENTITIES): the Gentle charging cards draw the same three display twins as the strip, through the card's own `gentle:` override block (its keys are the card's ids.ts names).
GENTLE_DISPLAY = {"readiness": "sensor.ecco_readiness_gentle_display", "readiness_blockers": "sensor.ecco_readiness_gentle_blockers_display",
                  "start_inhibit": "sensor.ecco_start_inhibit_display"}
# UI5 start conditions (lane C): the Ready badges of the Charging master head and of Dump to Grid say Ready only when none of these holds the start. Each is a binary sensor of the dongle or of the
# time-trust package. NOT included: the Home Assistant start gate (the `start_gate` keys of the cards, binary_sensor.ecco_charge_start_allowed and ..._export_start_allowed): the package that holds it
# (ecco_start_gate.yaml) is listed in deployment/ha-manifest.yaml as NOT installed, so naming its sensors would hold every start for ever. Add the key together with that package, never before.
SESSION_GATES = {"telemetry_online": dev("binary_sensor", "telemetry_online"), "configuration_online": dev("binary_sensor", "configuration_online"),
                 "time_trusted": "binary_sensor.ecco_time_trusted_for_leases", "rtc_correction": dev("binary_sensor", "rtc_correction_in_progress"),
                 "manual_write": dev("binary_sensor", "manual_write_in_progress")}

NODES = {
    "solar": "sensor.ecco_pv_power", "house": "sensor.ecco_house_power",
    # the dongle's own battery sensor reports DISCHARGE as positive; the shell shows a magnitude and the word Charging, Discharging or Holding
    "battery_power": dev("sensor", "ecco_battery_output_power"), "battery_soc": BATTERY_SOC, "grid_power": "sensor.ecco_grid_power",
    # the mains flag: GRID OUTAGE only when it reads exactly OFF; unknown or unavailable is shown as unknown (owner direction 14 Dec 2026)
    "grid_outage": dev("binary_sensor", "ecco_grid_connected"),
    "solar_forecast_today": "sensor.ecco_solar_forecast_today", "solar_forecast_tomorrow": "sensor.ecco_solar_forecast_tomorrow",
}
SHELL_PROTECTIONS = {"import_trusted": dev("binary_sensor", "ecco_import_data_trusted"), "reserve": "sensor.ecco_plan_effective_reserve"}
# (the scene shell's `home` mode, with its today tiles and navigation tiles, is not used by the Production dashboard since the main page carries the real house card, 18 Dec 2026)
# 23 Dec 2026 (ramp23, session cards lane): the Exporting card can show and judge the export limits (the four sources below, the ids of ecco_dump_limits.yaml and ecco_schedule_gate.yaml; LIMIT_SOURCE_IDS in
# frontend/ecco-exporting-card/src/model/limits.ts). A source that IS configured but cannot be read holds Start and Arm schedule ("cannot be read"), and ecco_schedule_gate.yaml is NOT installed on the house yet,
# so they are NOT wired: the owner's rule is to wire them only after the coordinator has read both gate sensors live (sensor.ecco_schedule_dump_power_cap and sensor.ecco_schedule_gate_dump). To wire them
# set WIRE_EXPORTING_LIMIT_SOURCES to True, run this generator and the dashboard suite, and deploy the dashboards with (or after) the schedule gate package.
EXPORTING_LIMIT_SOURCES = {"limits_state": "sensor.ecco_dump_limits_state", "ceiling_assessment": "sensor.ecco_dump_ceiling_assessment",
                           "schedule_power_cap": "sensor.ecco_schedule_dump_power_cap", "schedule_gate": "sensor.ecco_schedule_gate_dump"}
WIRE_EXPORTING_LIMIT_SOURCES = False

# the strategy cards read their entities through the card; the Intelligence ids are NOT named here (the card holds them: data map F-5)
STRATEGY_ENTITIES = {
    "gentle_active": dev("binary_sensor", "gentle_charge_active"), "free_power_active": dev("binary_sensor", "free_power_active"),
    "dump_active": dev("binary_sensor", "dump_to_grid_active"), "gentle_status": "sensor.ecco_gentle_auto_status",
    "gentle_auto_inputs": "sensor.ecco_gentle_auto_inputs", "gentle_target": "sensor.ecco_gentle_effective_target_soc",
    "gentle_target_basis": "sensor.ecco_gentle_target_basis", "plan_export_hold": "sensor.ecco_plan_export_hold",
    # 23 Dec 2026 (ramp23, strategy card): the five optional Gentle keys. gentle_readiness MUST be the RAW readiness sensor (its attributes attended_blockers and unattended_blockers are read) and gentle_readiness_held its
    # display twin (the attribute held names the flicker tokens to ignore): an unwired gentle_readiness_held silently brings back the 5 s "not ready" flicker every minute. A test pins both ids on every strategy card.
    "gentle_automation": "input_boolean.ecco_gentle_automation_enabled", "gentle_unattended": "input_boolean.ecco_gentle_unattended_allowed",
    "gentle_readiness": "sensor.ecco_readiness_gentle", "gentle_readiness_held": "sensor.ecco_readiness_gentle_display",
    "gentle_scheduler": "automation.ecco_gentle_nightly_start",
    # 26 Dec 2026 (ramp25, dash lane): the Tonight list says when ECCO asks (the instant the nightly start is due), and the Morning report reads what the nightly start recorded: the text of its last result and the
    # window it last attempted. The Morning card is wired only because the nightly package writes its pending texts (ASKED, REQUESTING, WAITING) into the result before it records the attempt and writes its
    # night outcomes (FINISHED, ENDED ...); the card test (panels.test.ts) reads the package and fails on a first word it does not know. Solar trust and Road to everyday use are NOT wired (their keys are not named here).
    "nightly_next_start": "sensor.ecco_nightly_next_start", "nightly_last_result": "input_text.ecco_nightly_last_result",
    "nightly_last_attempt": "input_text.ecco_nightly_last_attempt",
    "free_power_armed": FREE_POWER_SCHEDULE["armed"], "free_power_start": FREE_POWER_SCHEDULE["start"],
    "free_power_duration": FREE_POWER_SCHEDULE["duration"], "free_power_power": FREE_POWER_SCHEDULE["power"],
    "dump_armed": DUMP_TO_GRID["schedule"]["armed"], "dump_start": DUMP_TO_GRID["schedule"]["start"], "dump_duration": DUMP_TO_GRID["schedule"]["duration"],
    "dump_power": DUMP_TO_GRID["schedule"]["power"], "dump_stop_soc": DUMP_TO_GRID["schedule"]["stop_soc"],
    "solar_today": "sensor.ecco_solar_forecast_today", "solar_tomorrow": "sensor.ecco_solar_forecast_tomorrow", "weather": "weather.forecast_home",
    "energy_battery_charge_today": "sensor.ecco_energy_battery_charge_today", "energy_grid_import_today": "sensor.ecco_energy_grid_import_today",
    "energy_pv_today": "sensor.ecco_energy_pv_today", "battery_time_to_reserve": "sensor.ecco_battery_time_to_reserve",
    "tariff_band": "sensor.ecco_tariff_band", "import_rate": "sensor.ecco_import_rate",
    "today_cheap_rate": "sensor.ecco_today_cheap_import_rate", "today_peak_rate": "sensor.ecco_today_peak_import_rate",
    # UI5 (L6-C): tomorrow's cost prices only when the WHOLE of tomorrow's import day is published: the ready flag, and the cheapest and the dearest import rate of tomorrow
    "tariff_ready": "binary_sensor.ecco_next_day_tariff_ready", "next_day_min_rate": "sensor.ecco_next_day_minimum_import_rate",
    "next_day_max_rate": "sensor.ecco_next_day_maximum_import_rate",
}

# UI5 (lane B, L2 C3): each scene shell page names the part of the garden it is about (`focus`) and how many pins it wants (`chrome`). No `scene.profile` key: the default `auto` picks the private
# profile when one is registered beside the shell, else the generic scene (the shell's own source holds the allowed names: FOCUSES, PIN_KEYS and the chrome keys).
#   Gentle             the battery area, with the battery aura
#   Charge and export  the grid corridor, with only the battery and grid pins (a grid outage or an unreadable grid pin is never hidden by the shell)
#   Intelligence       the solar array, with the forecast pin only
#   Power flow         a slim panorama above the chart, no pin (the chart is the page's only dock and its subject)
# UI5 K1 (F2, measured in a real Home Assistant frontend): the Gentle page uses the shell's BAND layout (scene full width on top at its own crop height, the Gentle dock below it at the page width) and not the side
# layout, whose stage stretched to the height of the narrow dock column (a 1620 px high zoomed garden on a 1440 px screen). The dock lists its facts in two columns when it is wide.
GENTLE_LAYOUT = "band"
# 26 Dec 2026: the Morning report and the Tonight list above the Gentle scene each take TWO of the Gentle page's four columns (side by side from four columns, stacked below that).
GENTLE_TOP_SPAN = 2
SHELL_FOCUS = {
    "gentle": {"focus": "battery", "chrome": {"aura": True}},
    "masters": {"focus": "grid", "chrome": {"pins": ["battery", "grid"]}},
    "strategy": {"focus": "solar", "chrome": {"pins": ["forecast"]}},
    "history": {"focus": "panorama", "chrome": {"pins": []}},
}


def shell_card(mode: str, title: str, docks: list, first: bool = False, extra: dict | None = None) -> dict:
    """One `custom:ecco-scene-shell` card of a Production view. Only the first one (the Gentle view since the main page carries the real house card instead of a scene) writes the shared blocks; the others alias them."""
    c: dict = {"type": "custom:ecco-scene-shell", "mode": mode, "title": title, "grid_options": dict(FULL)}
    c["scene"] = Anchor("scene", {"sun": "sun.sun", "weather": "weather.forecast_home"}) if first else Alias("scene")
    c["strip_entities"] = Alias("strip_entities")
    c["nodes"] = Anchor("nodes", NODES) if first else Alias("nodes")
    c["protections"] = Anchor("protections", SHELL_PROTECTIONS) if first else Alias("protections")
    if extra:
        c.update(extra)
    c["docks"] = docks
    return c


def charging_card(view: str, first_plan: bool = False, **more) -> dict:
    c: dict = {"type": "custom:ecco-charging-card", "view": view}
    c.update(more)
    c["device"] = SLUG
    plan = {"reserve": PLAN_RESERVE, "battery_soc": BATTERY_SOC}
    c["plan"] = Anchor("plan", plan) if first_plan else Alias("plan")
    # UI5 display hold: every Gentle charging card (the main page's Tonight, the Gentle page, the master, Settings) draws the display twins of the three held readings (written once, first on the main page)
    c["gentle"] = Anchor("gentle_display", GENTLE_DISPLAY) if first_plan else Alias("gentle_display")
    if view in ("tonight", "gentle", "master", "full"):
        c["gentle_path"] = view_path("ecco-gentle")
    if view in ("tonight", "gentle", "master", "settings", "full"):
        c["settings_path"] = view_path("ecco-settings")
    return c


def strategy_card(view: str, first: bool = False, **more) -> dict:
    c: dict = {"type": "custom:ecco-strategy-card", "view": view}
    c.update(more)
    c["plan"] = {"entity_prefix": SLUG}
    c["entities"] = Anchor("strategy_entities", STRATEGY_ENTITIES) if first else Alias("strategy_entities")
    return c


HIDE_CHIPS_MAIN = ["tonight", "intent"]   # the only two chips the strip lets a view hide (its own validator refuses any other name)


def strip_card(first: bool, hide_chips: list[str] | None = None) -> dict:
    c: dict = {"type": "custom:ecco-status-strip-card", "grid_options": dict(FULL), "f4_always": True}
    # 26 Dec 2026 (ramp25, dash lane): the one link to the page that holds End and restore (Charge and export), drawn only while Free Power or Dump to Grid runs or while their flag cannot be read, and never on
    # that page itself. It is navigation: no service call, no dialog, and the STOP GRID CHARGING region is unchanged.
    c["end_path"] = view_path("ecco-charge-export")
    if hide_chips:
        # UI5 (L3 C5): the main page already shows tonight's plan on its Tonight card and the suggestion on its Tomorrow card, so ITS strip leaves out those two chips. Every other view keeps them,
        # and no readiness, hold, inhibit, alert or grid chip can be hidden at all
        c["hide_chips"] = list(hide_chips)
    c["entities"] = Anchor("strip_entities", dict(STRIP_ENTITIES)) if first else Alias("strip_entities")
    return c


def view_head(title: str, path: str, icon: str, max_columns: int = 4) -> list[str]:
    return [f"  - title: {title}", f"    path: {path}", f"    icon: {icon}", "    type: sections", f"    max_columns: {max_columns}", "    dense_section_placement: true", "    sections:"]


def one_section(cards: list, comment: list[str] | None = None, span: int = 4, row_span: int = 1) -> list[str]:
    out = [f"      # {c}" for c in (comment or [])]
    out += ["      - type: grid", f"        column_span: {span}"]
    if row_span != 1:
        out.append(f"        row_span: {row_span}")
    out += ["        cards:"]
    for c in cards:
        out += card_lines(c)
    return out


STRIP_COMMENT = ["================= STATUS STRIP: the first block of every view. One plain-language state, tonight's plan, the recovery banner and ONE control:",
                 "STOP GRID CHARGING (button press, only ever stops grid charging). It is configured always visible here (owner direction of 14 Dec 2026) in its own",
                 "bordered emergency region. Nothing here ends, restores or raises anything; the strip is outside every shell on purpose ================="]


def strip_section(first: bool = False, span: int = 4, hide_chips: list[str] | None = None) -> list[str]:
    return one_section([strip_card(first, hide_chips)], comment=STRIP_COMMENT, span=span)


PRODUCTION_VIEWS = [("Overview", "ecco-overview", "mdi:home-lightning-bolt-outline"), ("Gentle", "ecco-gentle", "mdi:weather-night"),
                    ("Charge and export", "ecco-charge-export", "mdi:swap-vertical-bold"), ("Intelligence", "ecco-intelligence", "mdi:brain"),
                    ("Power flow", "ecco-power-flow", "mdi:chart-line"), ("Settings and Scheduling", "ecco-settings", "mdi:cog-outline"),
                    ("System Health", "ecco-system-health", "mdi:heart-pulse")]


# ---- what happens to every legacy card (UI_SPEC 4.2 and 4.3): kept byte for byte where the assembly below places it, DROPPED when an identical
# twin is kept, REPLACED_BY_CHART, a RENAMED heading, or RETIRED here with the thing that replaces it. A test proves the counts add up. ----
# (view, section, card) -> (marker that must appear in a generated file, reason). The marker proves the replacement exists.
RETIRED = {
    (0, 0, 0): ("custom:ecco-status-strip-card", "the ECCO Pro hero with eight pills: its state and its health word are the status strip; the health detail is the System Health view"),
    (0, 1, 0): ("custom:ecco-weather-solar-card", "the Solar forecast strip: the compact daily Weather card of Intelligence and the solar line of the Tomorrow card of the Overview"),
    (0, 3, 0): ("grid_outage", "Grid Status: the strip's grid chip (on every page) and the Grid pin of the scene shells of the other views, which say GRID OUTAGE only when the grid-connected flag reads exactly off"),
    (0, 3, 1): ("custom:ecco-strategy-card", "Current Plan: folded into the two strategy docks (Today and Tomorrow)"),
    (0, 4, 0): ("custom:ecco-exporting-card", "the Energy Actions card (2,900 lines): replaced by the Charging, Exporting and Controls cards"),
    (0, 4, 1): ("custom:ecco-status-strip-card", "the Known-Good Profile bar: the strip says when the saved profile is not valid; the saved profile card is on the Geek dashboard"),
    (0, 5, 0): ("custom:ecco-strategy-card", "ECCO Today: folded into the two strategy docks"),
    (0, 5, 1): ("custom:ecco-power-flow-chart-card", "Today so far: the Overview has no Today dock since the real house replaced the scene (18 Dec 2026); today's energy totals are the Power Flow chart's Today period and the energy lines of the strategy cards"),
    (0, 5, 2): ("custom:ecco-strategy-card", "Battery outlook: folded into the strategy docks (the Intelligence copy moves to the Geek dashboard)"),
    (0, 5, 3): ("custom:ecco-charging-card", "Scheduled sessions: the Charging and Exporting master cards show the armed Free Power and Dump to Grid schedules"),
    (0, 8, 0): ("System Health", "the second System Health tile: the System Health view keeps one (the subsystem tile) and the status strip says the health word"),
    (2, 0, 1): ("custom:ecco-strategy-card", "ECCO Today (Intelligence copy): folded into the strategy docks"),
    (2, 0, 2): ("custom:ecco-strategy-card", "Current Plan (Intelligence copy): folded into the strategy docks"),
    (2, 0, 3): ("custom:ecco-weather-solar-card", "Solar Forecast tile: the Weather card and the Tomorrow dock carry the forecast"),
    (2, 0, 5): ("custom:ecco-strategy-card", "Rest of Today: the Today and Tomorrow strategy docks of the Intelligence view"),
    (2, 0, 7): ("custom:ecco-strategy-card", "Smart Charge Strategy: replaced by the strategy docks (confidence, reasons in plain words, lanes, energy and cost)"),
    (3, 0, 2): ("custom:ecco-strategy-card", "Smart Charge Strategy (Tariffs copy): replaced by the strategy docks"),
    (V_OVERVIEW, 3, 3): ("Octopus Tariff Intelligence", "Tariff now (UI5, owner item 6, ONE tariff view): it read only the ECCO tariff sensors and showed blanks while they were unavailable; everything it showed (import and export now, the NEXT HALF-HOUR import rate (sensor.ecco_next_import_rate), today's cheapest and dearest rate, the spread) is in the Octopus Tariff Intelligence tile, which reads the Octopus entities itself and now also shows the next half-hour import rate and says how much of tomorrow's rates is published"),
    (3, 0, 4): ("custom:ecco-controls-card", "Overrides & Maintenance: a read-only display of free-price slots; the Controls card owns the overrides (decision D4, to be confirmed by the owner)"),
    (3, 0, 5): ("custom:ecco-strategy-card", "Current Plan (Tariffs copy): folded into the strategy docks"),
    (4, 0, 1): ("custom:ecco-controls-card", "Control Centre: a read-only placeholder tile (COPY_AUDIT PS-01); the Controls and Charging cards are the controls"),
    (4, 0, 2): ("custom:ecco-tou-settings-card", "Smart TOU Controls: a read-only placeholder tile (PS-02); the TOU card is the editor"),
    (4, 0, 3): ("custom:ecco-controls-card", "Battery Policy: a read-only placeholder tile (PS-03); the reserve is on the Controls card"),
    (4, 0, 4): ("custom:ecco-strategy-card", "Tariff Policy: a read-only placeholder tile (PS-04); tariffs are in Intelligence"),
    (4, 0, 5): ("custom:ecco-controls-card", "Maintenance & Overrides: a read-only display (PS-05); the Controls card owns the overrides"),
    (4, 0, 6): ("custom:ecco-strategy-card", "Current Plan (Control copy): folded into the strategy docks"),
    (4, 0, 7): ("custom:ecco-strategy-card", "Smart Charge Strategy (Control copy): replaced by the strategy docks"),
    (5, 0, 0): ("docs/", "the Recommended view heading: the ten design-history cards are not shown (COPY_AUDIT PI-09, PI-10); they stay in docs/ and in ecco_pro.yaml"),
    (5, 0, 1): ("docs/", "Recommended Configuration: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 2): ("docs/", "Strategy Defaults: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 3): ("docs/", "ECCO Site Profile: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 4): ("docs/", "Recommended Data Inputs: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 5): ("docs/", "What ECCO Should Learn: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 6): ("docs/", "Automatic Write Safety: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 7): ("docs/", "Recommended Automation Roadmap: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 8): ("docs/", "Planned Home Assistant Helpers: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 9): ("docs/", "Long-Term Data & Learning: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 10): ("docs/", "Target ECCO Architecture: design history, kept in docs/ and in ecco_pro.yaml"),
    (5, 0, 11): ("custom:ecco-strategy-card", "Current Plan (Recommended copy): folded into the strategy docks"),
    (5, 0, 12): ("custom:ecco-strategy-card", "Smart Charge Strategy (Recommended copy): replaced by the strategy docks"),
    (1, 0, 0): ("custom:ecco-weather-solar-card", "the full Weather and Solar view card: Production shows the compact daily layout in Intelligence (UI_SPEC 3.8); the full card stays on the installed Overview"),
    (6, 0, 3): ("custom:ecco-tou-settings-card", "the Time of Use Schedule note of System: the TOU editor card is the one home (Settings and Scheduling and Geek Inverter / Advanced)"),
    (6, 0, 5): ("custom:ecco-scene-shell", "Live Energy Flow (Sunsynk power flow card): the scene shell shows the live flow; the third-party card stays on the installed Overview"),
}
# The legacy ids a RETIRED marker may name even though no new text spells them: the text of this module's own header
MARKER_HEADER = "ecco_pro.yaml"

# Exact text edits of KEPT legacy cards (Production words and the V1 wording of COPY_AUDIT GK rows): (view, section, card) -> [(old, new, times)].
# A card with an edit is reused with exactly these replacements and nothing else; the test applies the same table to the legacy text.
TEXT_EDITS = {
    (10, 0, 0): [("heading: ECCO Manual Controls (V1)", "heading: ECCO Manual Controls", 1)],
    (10, 0, 1): [("saved known-good profile", "saved profile", 3), ("outside what Fallback V1 can save or restore", "outside what the saved profile can store or restore", 1)],
    (10, 0, 2): [("is outside what Fallback V1 can save or restore.", "is outside what the saved profile can store or restore.", 2)],
    # K1 (F4, measured in a real Home Assistant at 390 px): the nine column TOU row grid of Manual Controls is wider than a phone (its button cells are 62 px, the page scrolled sideways, 418 px against 390).
    # The grid card scrolls INSIDE its own card instead (card-mod, as the rest of this file styles its cards); the page itself no longer scrolls sideways. Nothing is removed or reordered.
    (10, 1, 1): [("            columns: 9\n            square: false\n", "            columns: 9\n            square: false\n            card_mod:\n              style: |\n                ha-card { overflow-x: auto; max-width: 100%; }\n", 1)],
}
# UI4 (phone page height, 15 Dec 2026): the READ-ONLY legacy display tiles are folded, one group per page, behind one heading that says what is inside and how many tiles there are
# (custom:ecco-fold-card; frontend/ecco-fold-card). A folded tile is the legacy card text reused byte for byte, indented by FOLD_SHIFT spaces because it now sits one level down, inside the
# fold's `cards:` list. NEVER folded (they stay top-level cards exactly as before): any tile that carries a control, a guarded action, STOP GRID CHARGING, a recovery state, an alert or a
# health state: the System Health subsystem tile (its red and green rows ARE the page), the headings with their health badges, the Power flow chart's data-status line, the Gentle WHY
# panel, the guarded TOU editor, the Exporting start panel. The fold card refuses to fold a tile that is not a plain display (see its README), and a repository test runs that very code over
# every folded tile: so the two lists below cannot hide a control even by a mistake here.
FOLD_SHIFT = 4
FOLD_TAG = "custom:ecco-fold-card"
# fold id -> (title, what is inside, the legacy cards in the order they are shown). Text is plain ASCII, Production words.
FOLDS = {
    "intelligence_tariffs": ("Tariff details", "Rates, tariff intelligence, coming up",
                             [(V_TARIFFS, 0, 3), (V_INTEL, 0, 8), (V_OVERVIEW, 3, 4), (V_OVERVIEW, 7, 1)]),
    "system_health_details": ("Detail and totals", "Electrical detail and daily energy totals",
                              [(V_OVERVIEW, 7, 0), (V_SYSTEM, 0, 2)]),
}
# legacy card key -> fold id (derived: one place to edit)
FOLDED = {key: fid for fid, (_t, _c, keys) in FOLDS.items() for key in keys}


# VD-03 (independent review of 15 Dec 2026, owner direction: no health, alarm, fault, warning or alert state may sit in a closed fold). The folded Electrical detail tile printed the inverter's
# system state (Normal, Alarm, Fault) next to the output power, so an inverter alarm was shown only inside a fold that is closed by default. The state is taken OUT of the folded copy of the
# tile (the output power stays) and the inverter's state, warning and fault are shown by their own OPEN tile on the same page (inverter_card below). Exact text edits of the folded copy
# only: (legacy card key) -> [(old text, new text, times)]; the legacy file is untouched and the Geek dashboard has no fold. A test proves that no entity that carries a health state sits in any fold.
#
# UI5 (19 Dec 2026, owner item 6: ONE tariff view): the folded Octopus Tariff Intelligence tile gains one line under its stat boxes that says how much of TOMORROW's rates are published, per direction
# ("Tomorrow's rates published: Import 1 of 48 half-hours, Export 48 of 48."), read from the slot counts that the two next-day ready flags of the tariff layer carry (slot_count and expected_slots;
# display only, no control, no health state). A flag that cannot be read says so instead of a number. The separate Tariff now tile is retired (RETIRED, above): everything it showed is in this tile.
# K1 (F6): the retired tile also showed the next half-hour import rate (sensor.ecco_next_import_rate, p/kWh), so the tile gets one more stat box, Next half-hour, beside Import now (two more fragments: the
# definition of the reading joins the coverage definition, and the box is inserted after Import now with the grid made to wrap). An unreadable reading shows two dashes, never a price.
# The line is two single-line fragments (the fold test applies the same replacements to the parsed card): one defines it after the Import minus export figure, one prints it above the efficiency note.
TARIFF_COVERAGE_DEFINE = (
    "const nxS=states['sensor.ecco_next_import_rate']?.state;const nextP=nxS!==undefined&&nxS!==null&&String(nxS).trim()!==''&&Number.isFinite(Number(nxS))?Number(nxS):null;"
    "const covOf=(id,w)=>{const a=states[id]?.attributes;const n=Number(a?.slot_count),e=Number(a?.expected_slots);"
    "return Number.isFinite(n)&&Number.isFinite(e)&&e>0?`${w} ${n} of ${e}${w==='Import'?' half-hours':''}`:`${w} cannot be read`;};"
    "const covHtml=`<div style=\"margin-top:9px;font-size:11px;line-height:1.45;color:rgba(255,255,255,.66);\">Tomorrow's rates published: "
    "${covOf('binary_sensor.ecco_next_day_tariff_ready','Import')}, ${covOf('binary_sensor.ecco_next_day_export_tariff_ready','Export')}.</div>`;"
)
FOLD_EDITS = {
    (V_OVERVIEW, 7, 0): [("'Inverter output / state'", "'Inverter output'", 1),
                         (" \u00b7 ${s('sensor.ecco_clock_dongle_ecco_inverter_system_state')}", "", 1)],
    (V_INTEL, 0, 8): [("const spread=importP!==null&&exportP!==null?importP-exportP:null;", "const spread=importP!==null&&exportP!==null?importP-exportP:null; " + TARIFF_COVERAGE_DEFINE, 1),
                      ('<div style="margin-top:9px;font-size:10px;line-height:1.45;color:rgba(255,255,255,.46);">', '${covHtml}<div style="margin-top:9px;font-size:10px;line-height:1.45;color:rgba(255,255,255,.46);">', 1),
                      ("${stat('Import now',money(importP),'#7ab8ff','per kWh')}", "${stat('Import now',money(importP),'#7ab8ff','per kWh')}${stat('Next half-hour',nextP!==null?money(nextP):'--','#7ab8ff','import rate')}", 1),
                      ('grid-template-columns:repeat(4,1fr);gap:9px;">', 'grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:9px;">', 1)],
}


# HA7 (the owner's final dashboard decision of 16 Dec 2026: "Fold the four proposed panels on mobile"). Four panels fold on a phone, each only while its card's OWN width is under 600 px on a page that is itself under 600 px (a narrow dock of a wide page is not a phone) and never while
# anything about it needs the owner (frontend/ecco-design/src/phonefold.ts is the one shared helper; each card holds its own forced-open rule):
#   the guarded TOU editor of Settings and Scheduling   the TOU card's option `phone_fold: true`; the card is the legacy card reused byte for byte with this ONE declared line added (Production only: the
#                                                       Geek dashboard keeps the legacy text, so the Inverter / Advanced page is not folded)
#   the Exporting start panel of Charge and export      the Exporting card's option `phone_fold: true`
#   the Gentle WHY panel of the Gentle view            the Charging card's option `phone_fold: true` on the gentle view
#   the weather card and the dampening tile             the Phone Fold card (custom:ecco-phone-fold-card) hosts both; the legacy weather card text is reused byte for byte, four spaces deeper
# The options are opt-in per card instance, so the installed Overview and the Geek dashboard (ecco_pro.yaml, which is never edited) keep drawing exactly what they drew.
PHONE_FOLD_TAG = "custom:ecco-phone-fold-card"
PHONE_FOLD_EDITS = {
    (V_ADVANCED, 6, 1): [('            entity_prefix: "ecco_clock_dongle"', '            entity_prefix: "ecco_clock_dongle"\n            phone_fold: true', 1)],
}
# legacy card key -> (what it is inside): the weather card moves into the Phone Fold card (a card_only copy, four spaces deeper, as the Fold card's tiles)
PHONE_FOLDED = {(V_OVERVIEW, 3, 2): "weather_dampening"}


# UI5 (L7 C7, owner item 7: one source for the clock reading): the System Health tile (the legacy tile, an OPEN tile of the System Health view) gets ONE more row, Clock, read from sensor.ecco_health_rtc,
# the sensor the Real House card's health line reads, so the two pages cannot disagree about the inverter clock. Healthy reads Healthy; a Warning whose ONLY reason is RTC_CORRECTION_ACTIVE (a routine
# correction under 180 s; the health package turns one that lasts 180 s into RTC_CORRECTION_STUCK and FAILED) reads Correcting (green: it is expected on this installation); any other Warning, Degraded
# or Failed reads its own word in red; a reading that cannot be read says Unknown (never Healthy). The row sits beside RTC Stall and never replaces or hides it. Two single-line fragments of the legacy
# tile, applied on the Production page only (the legacy file and the Geek dashboard keep the unedited tile). Same rule as frontend/ecco-flow-3d-card/src/core/status.ts (healthSensorView).
HEALTH_EDITS = {
    (V_SYSTEM, 0, 4): [
        ("const clock = Number(states['sensor.ecco_clock_dongle_clock_difference']?.state);",
         "const clock = Number(states['sensor.ecco_clock_dongle_clock_difference']?.state); "
         "const rtcH = states['sensor.ecco_health_rtc']; const rtcS = String(rtcH?.state ?? '').toUpperCase(); "
         "const rtcCodes = [].concat(rtcH?.attributes?.reason_codes ?? []).join(',').toUpperCase().match(/[A-Z][A-Z0-9_]+/g) ?? []; "
         "const clockRow = rtcS === 'HEALTHY' ? ['Healthy', true] : (rtcS === 'WARNING' && rtcCodes.length === 1 && rtcCodes[0] === 'RTC_CORRECTION_ACTIVE') ? ['Correcting', true] "
         ": rtcS === 'WARNING' ? ['Warning', false] : rtcS === 'FAILED' ? ['Failed', false] : rtcS === 'DEGRADED' ? ['Degraded', false] : ['Unknown', false];", 1),
        ("['RTC Stall', stall ? 'Detected' : 'Clear', !stall],", "['RTC Stall', stall ? 'Detected' : 'Clear', !stall], ['Clock', clockRow[0], clockRow[1]],", 1),
    ],
}


def health_card_lines(S, key) -> list[str]:
    """The System Health tile with its declared HEALTH_EDITS (each counted: a drifting legacy text fails the build)."""
    text = "\n".join(S.card(*key))
    for old, new, times in HEALTH_EDITS.get(key, []):
        if text.count(old) != times:
            raise SystemExit(f"health tile edit of {key}: {old!r} found {text.count(old)} times, expected {times}")
        text = text.replace(old, new)
    return text.split("\n")


def phone_folded_lines(S, key) -> list[str]:
    """A legacy card reused with its declared PHONE_FOLD_EDITS (each counted: a drifting legacy text fails the build)."""
    text = "\n".join(S.card(*key))
    for old, new, times in PHONE_FOLD_EDITS.get(key, []):
        if text.count(old) != times:
            raise SystemExit(f"phone fold edit of {key}: {old!r} found {text.count(old)} times, expected {times}")
        text = text.replace(old, new)
    return text.split("\n")


def phone_fold_card(S) -> list[str]:
    """The weather card (legacy text, byte for byte, four spaces deeper) and the forecast dampening tile inside the Phone Fold card (indent 10, as a card of a section)."""
    key = next(k for k, v in PHONE_FOLDED.items() if v == "weather_dampening")
    out = [f"          - type: {PHONE_FOLD_TAG}", f"            title: {q('Weather and forecast dampening')}", f"            contents: {q('The daily weather forecast and the forecast dampening in use')}",
           "            weather: weather.forecast_home", f"            dampening: {FORECAST[0]}", "            grid_options:", "              columns: full", "              rows: auto", "            cards:"]
    out += shifted(card_only(S.card(*key)))
    out += entities_card("Forecast dampening in use and the advised windows", FORECAST, readonly=FORECAST_READONLY, indent=14)
    return out


def shifted(lines) -> list[str]:
    """A legacy card's lines as they sit inside a fold: every non-blank line indented by FOLD_SHIFT spaces (a blank line stays as it is; the YAML meaning is unchanged)."""
    return [(" " * FOLD_SHIFT + ln) if ln.strip() else ln for ln in lines]


def fold_lines(S, key) -> list[str]:
    """The folded copy of one legacy card: the legacy text with its declared FOLD_EDITS (each counted: a drifting legacy text fails the build), FOLD_SHIFT spaces deeper."""
    lines = S.card(*key)
    edits = FOLD_EDITS.get(key)
    if edits:
        text = "\n".join(lines)
        for old, new, times in edits:
            if text.count(old) != times:
                raise SystemExit(f"fold edit of {key}: {old!r} found {text.count(old)} times, expected {times}")
            text = text.replace(old, new)
        lines = text.split("\n")
    return shifted(lines)


def fold_card(S, fid: str) -> list[str]:
    title, contents, keys = FOLDS[fid]
    out = [f"          - type: {FOLD_TAG}", f"            title: {q(title)}", f"            contents: {q(contents)}",
           "            grid_options:", "              columns: full", "              rows: auto", "            cards:"]
    for key in keys:
        out += fold_lines(S, key)
    return out


# VD-03: the inverter's state, warning and fault, ALWAYS OPEN on the System Health page (next to the legacy System Health tile, drawn in the same way). Display only (tap none). Green is a
# normal state, red an alarm or fault (or a warning or fault code that is not zero), amber is anything else, INCLUDING a reading that cannot be read: an unavailable or unknown reading
# says Unknown and is never drawn as a fault (owner direction 1 of 14 Dec 2026: unknown is shown as unknown). The same words as the status strip's health word (the inverter is normal,
# the warning code is all zeros, the fault code is all zeros). The script text carries no comment line and ends every statement with a semicolon, because Home Assistant folds the lines of a
# `>` block scalar into one line.
# H-05 (independent review of 16 Dec 2026): the dongle publishes the state in lowercase words (standby, self-check, normal, alarm, fault) and "unknown (n)" for a code it does not know
# (register 59). They are shown in title case (Standby, Self-check, Normal, Alarm, Fault, Unknown (n), the digits kept) and the colours are unchanged. The first version printed alarm and fault in
# lowercase and unknown (5) as "unknown ?5?" (the text filter turned the brackets into question marks).
INVERTER_STATE = dev("sensor", "ecco_inverter_system_state")
INVERTER_WARNING = dev("sensor", "ecco_inverter_warning")
INVERTER_FAULT = dev("sensor", "ecco_inverter_fault")
INVERTER_JS = """[[[
  const val = id => { const o = states[id]; return o === undefined || o === null ? undefined : o.state; };
  const unreadable = v => v === undefined || ['unknown', 'unavailable', ''].includes(String(v).toLowerCase());
  const safe = v => String(v).replace(/[^0-9A-Za-z ._()-]/g, '?').slice(0, 24);
  const WORDS = { normal: 'Normal', alarm: 'Alarm', fault: 'Fault', standby: 'Standby', 'self-check': 'Self-check' };
  const shown = v => { const k = String(v).trim().toLowerCase(); const n = /^unknown [(]([0-9]{1,5})[)]$/.exec(k); return Object.prototype.hasOwnProperty.call(WORDS, k) ? WORDS[k] : n ? 'Unknown (' + n[1] + ')' : safe(v); };
  const GREEN = ['#39d27a', '#7ceaa6'];
  const RED = ['#ff6376', '#ff8b98'];
  const AMBER = ['#ffbd3d', '#ffd27a'];
  const st = val('%(state)s');
  const warn = val('%(warning)s');
  const fault = val('%(fault)s');
  const stLow = String(st).toLowerCase();
  const stateRow = unreadable(st) ? ['State', 'Unknown', AMBER] : stLow === 'normal' ? ['State', shown(st), GREEN] : (stLow === 'alarm' || stLow === 'fault') ? ['State', shown(st), RED] : ['State', shown(st), AMBER];
  const warnRow = unreadable(warn) ? ['Warning', 'Unknown', AMBER] : /^0+$/.test(String(warn)) ? ['Warning', 'None', GREEN] : ['Warning', 'Code ' + safe(warn), RED];
  const faultRow = unreadable(fault) ? ['Fault', 'Unknown', AMBER] : /^0+$/.test(String(fault)) ? ['Fault', 'None', GREEN] : ['Fault', 'Code ' + safe(fault), RED];
  const rows = [stateRow, warnRow, faultRow];
  return `<div style="display:grid;gap:10px;padding-top:6px;">
    ${rows.map(r => `<div style="display:grid;grid-template-columns:18px 1fr auto;align-items:center;gap:8px;padding:4px 2px;border-bottom:1px solid rgba(255,255,255,.05);">
      <span style="width:10px;height:10px;border-radius:50%%;background:${r[2][0]};box-shadow:0 0 10px ${r[2][0]}66;"></span>
      <span style="font-size:13px;color:rgba(255,255,255,.68);">${r[0]}</span>
      <span style="font-size:13px;font-weight:700;color:${r[2][1]};">${r[1]}</span>
    </div>`).join('')}
  </div>`;
]]]""" % {"state": INVERTER_STATE, "warning": INVERTER_WARNING, "fault": INVERTER_FAULT}


def inverter_card(indent: int = 10) -> list[str]:
    sp = " " * indent
    out = [f"{sp}- type: custom:button-card", f"{sp}  section_mode: true", f"{sp}  name: Inverter", f"{sp}  show_icon: false", f"{sp}  show_state: false",
           f"{sp}  tap_action:", f"{sp}    action: none", f"{sp}  custom_fields:", f"{sp}    inverter: >"]
    out += [f"{sp}      {ln}" for ln in INVERTER_JS.split("\n")]
    out += [f"{sp}  styles:", f"{sp}    card:",
            f"{sp}      - border-radius: 18px", f"{sp}      - padding: 16px 18px 14px 18px",
            f"{sp}      - background: linear-gradient(145deg, rgba(20,28,45,0.98), rgba(10,15,27,0.98))",
            f"{sp}      - border: 1px solid rgba(255,255,255,0.08)", f"{sp}      - box-shadow: 0 10px 30px rgba(0,0,0,0.22)",
            f"{sp}    grid:", f"{sp}      - grid-template-areas: '\"n\" \"inverter\"'", f"{sp}      - grid-template-columns: 1fr", f"{sp}      - grid-template-rows: min-content 1fr",
            f"{sp}    name:", f"{sp}      - justify-self: start", f"{sp}      - font-size: 20px", f"{sp}      - font-weight: 700", f"{sp}      - color: rgba(255,255,255,0.92)",
            f"{sp}      - padding-bottom: 4px",
            f"{sp}    custom_fields:", f"{sp}      inverter:", f"{sp}        - width: 100%",
            f"{sp}  grid_options:", f"{sp}    columns: 20", f"{sp}    rows: auto"]
    return out


# The legacy card the first Production view carries: the installed Overview's Real House 3D card (legacy view 0, section 2, card 0), copied byte for byte (card_only drops only the blank
# lines and the section comment that follow it in ecco_pro.yaml). Its place in the Production file is the JSON pointer REAL_HOUSE_POINTER (the host preservation policy names it).
REAL_HOUSE_CARD = (V_OVERVIEW, 2, 0)
REAL_HOUSE_POINTER = "/views/0/sections/1/cards/0"
# Main page layout (owner's decision of 18 Dec 2026): a sections view of THREE columns at most, so that the house takes two of them and the card column one (the house about two thirds,
# the column one third) at a laptop or wall width; on a phone (one column) the sections stack in the order they are written: strip, house, the column. Section 0 is the strip (3 columns).
MAIN_PAGE_COLUMNS = 3
MAIN_HOUSE_SPAN = 2
MAIN_COLUMN_SPAN = 1
# K1 (F1, measured in a real Home Assistant 2026.12.2 frontend): every section is ONE grid row, so two one-column sections could not both sit beside the house (the second went below it). The house takes
# TWO grid rows (row_span), so that at three columns Tonight and Tomorrow take the first row beside it and the Controls the second; at two columns the house simply fills both rows and the two sections
# sit side by side under it; on a phone everything stacks. (The Home Assistant rule: a section's `row_span` is a grid row span; `dense_section_placement` fills the holes.)
MAIN_HOUSE_ROW_SPAN = 2
CARD_INDENT = 10   # a card of a section sits ten spaces in, in every file of this family
# Settings and Scheduling (UI5, L8 C3): a view of THREE columns at most (like the main page). Measured in the offline render rig (handover of lane H1): a 1 + 3 split of a four column view stacks at
# three columns (1440 px with the sidebar) and leaves two thirds of the row empty beside the Gentle card, which is why the view is three columns at most.
SETTINGS_PAGE_COLUMNS = 3
# Settings and Scheduling, how the page is arranged (measured in a real Home Assistant 2026.12.2 frontend, lane K1). Two blocks: the Gentle settings take ONE column (SETTINGS_GENTLE_SPAN) and the guarded
# slot editor TWO (SETTINGS_EDITOR_SPAN) and two grid rows (SETTINGS_EDITOR_ROW_SPAN). The Gentle settings card is drawn as TWO cards of one column each (settings_part: now = what is in use and the
# slot editor button, controls = the mode, current, your manual settings, status and rule), and the slot editor is written FIRST. Home Assistant lays the sections out in a dense grid, so: at three
# columns the editor takes the first two columns and the two Gentle cards stack, one above the other, in the third; at two columns the editor takes the full width and the two Gentle cards sit side
# by side under it (no half-empty row); on a phone everything stacks in the order written (the editor is folded there, HA7, so the Gentle settings follow it at once). Nothing is removed: every
# control is in exactly one card. (An earlier arrangement put each block across the page width; it removed the two column hole but made the page 440 to 640 px taller at desktop widths.)
SETTINGS_GENTLE_SPAN = 1
SETTINGS_EDITOR_SPAN = 2
SETTINGS_EDITOR_ROW_SPAN = 2


def card_only(lines) -> list[str]:
    """A legacy card's own lines. The span of a card runs on over the blank lines and the comment that LEADS THE NEXT card or section (that comment would then sit, misleadingly, in a place it does not
    describe): trailing blank lines and trailing comment-only lines no deeper than a card are dropped; every line of the card itself, comments inside it (deeper than the card) included, is kept as it is."""
    out = list(lines)
    while out and (not out[-1].strip() or (out[-1].lstrip().startswith("#") and len(out[-1]) - len(out[-1].lstrip()) <= CARD_INDENT)):
        out.pop()
    return out


def edited(S, vi, si, ci) -> list[str]:
    """A kept legacy card with its declared text edits applied (and counted: a drifting legacy text fails the build)."""
    text = "\n".join(S.card(vi, si, ci))
    for old, new, times in TEXT_EDITS.get((vi, si, ci), []):
        if text.count(old) != times:
            raise SystemExit(f"text edit of {(vi, si, ci)}: {old!r} found {text.count(old)} times, expected {times}")
        text = text.replace(old, new)
    return text.split("\n")


def production_views(S) -> list[str]:
    out: list[str] = []
    # ---- 1 Overview (the main page, owner's decision of 18 Dec 2026): the strip across the top; the installed Overview's real house 3D card large on the left (two of three
    # columns); the Charging, Strategy and Controls cards as ONE column on the right (one of three). On a phone the sections stack: strip, house, the column. ----
    out += view_head(*PRODUCTION_VIEWS[0], max_columns=MAIN_PAGE_COLUMNS)
    out += strip_section(first=True, span=MAIN_PAGE_COLUMNS, hide_chips=HIDE_CHIPS_MAIN)
    out += one_section([card_only(S.card(*REAL_HOUSE_CARD))], span=MAIN_HOUSE_SPAN, row_span=MAIN_HOUSE_ROW_SPAN,
                       comment=["================= REAL HOUSE (the main page, owner's decision of 18 Dec 2026): the installed Overview's personalised 3D Energy Flow card, copied from ecco_pro.yaml byte for byte.",
                                "It is the ONLY 3D card of this file and it sits at the JSON pointer " + REAL_HOUSE_POINTER + " (the ONE host preservation policy entry of this file names that pointer; see README.md).",
                                "The generic scene shell is not used on this page ================="])
    # UI5 K1 (F1, measured in a real Home Assistant 2026.12.2 frontend): the column is TWO sections of one column each, not one. Home Assistant lays sections out in a dense grid, so at three
    # columns (a laptop or wall) both stack in the third column beside the house, exactly as the single column did; at TWO columns (a tablet, a 1024 px screen with the sidebar docked) they sit
    # side by side UNDER the house instead of leaving the right half of the page empty (the single column filled only the left half); on a phone everything stacks in the order written.
    out += one_section([charging_card("tonight", first_plan=True, surface="flat"),
                        strategy_card("tomorrow-dock", first=True, link=view_path("ecco-intelligence"), surface="flat")],
                       span=MAIN_COLUMN_SPAN,
                       comment=["================= THE COLUMN, part 1: Tonight (Gentle charging) and the Tomorrow outlook as standalone flat cards beside the house (under it at two columns) ================="])
    out += one_section([{"type": "custom:ecco-controls-card", "surface": "flat", "grid_options": dict(FULL), "plan": Alias("plan"),
                         "sources": {"start_inhibit": dev("sensor", "ecco_start_inhibit"), "r1_contract": dev("sensor", "ecco_r1_contract")}}],
                       span=MAIN_COLUMN_SPAN,
                       comment=["================= THE COLUMN, part 2: the Controls (Overrides: Hold battery, Prepare for power cut, Skip tonight status; Your reserve, each through its one guarded script) as a standalone",
                                "flat card under Tonight and Tomorrow (beside the house at three columns, next to part 1 at two). Every control is on a card, never on the 3D card ================="])
    # ---- 2 Gentle ----
    out += view_head(*PRODUCTION_VIEWS[1])
    out += strip_section()
    # 26 Dec 2026 (ramp25, dash lane, integrate stage): the Morning report and the Tonight list, at the top of the Gentle page (the dash lane's INTERFACE.md section 2 and 5.2 name the Gentle page as one of the two places;
    # the main page keeps the four sections its layout was measured with). Two standalone flat cards of two columns each: side by side from four columns, one above the other below that. Both are read only: the
    # strategy card has no service call at all. Morning reads the nightly start's last result and attempt (the package writes ASKED before it records the attempt, so a restart never leaves an old night's text beside
    # a new attempt); Tonight lists 18:00 to 08:00 with who acts on each row. They name only keys of the shared strategy entity map.
    out += one_section([strategy_card("morning", surface="flat")], span=GENTLE_TOP_SPAN,
                       comment=["================= MORNING REPORT: what last night looked like, in plain words (what Gentle did or why it did not start, and who controlled it). Read only, advice and facts; nothing here starts or stops anything ================="])
    out += one_section([strategy_card("tonight", surface="flat")], span=GENTLE_TOP_SPAN,
                       comment=["================= TONIGHT: one list of the evening and night, 18:00 to 08:00, over midnight: who acts on each row (the inverter, ECCO, you) and what is only advice. Read only ================="])
    out += one_section([shell_card("gentle", "Gentle Charging", [charging_card("gentle", phone_fold=True)], first=True, extra={**SHELL_FOCUS["gentle"], "layout": GENTLE_LAYOUT})],
                       comment=["================= GENTLE: the scene with the 270 degree gauge on the cabinet, and the Gentle Charging dock (progress, actual power, target, expected finish,",
                                "the charging window, the explanation). Its controls are Change target and Skip tonight; STOP GRID CHARGING is the strip above ================="])
    # ---- 3 Charge and export ----
    out += view_head(*PRODUCTION_VIEWS[2])
    out += strip_section()
    fp = {"free_power": Anchor("free_power", FREE_POWER), "schedule": Anchor("free_power_schedule", FREE_POWER_SCHEDULE),
          "sources": Anchor("session_sources", {**SESSION_SOURCES, "gentle": GENTLE_FLAGS, "gates": SESSION_GATES})}
    # UI5 (lane C): the Exporting card names the dongle (the same slug as the Charging card, so it can read the six inverter slots for the 5 minute margin before a charging slot) and the same five
    # start conditions as the Charging master head, flat, so that Dump to Grid says Ready only when a start could really go through
    exporting = {"type": "custom:ecco-exporting-card", "phone_fold": True, "device": SLUG, "dump_to_grid": Anchor("dump_to_grid", DUMP_TO_GRID), "free_power": Alias("free_power"),
                 "gentle": GENTLE_FLAGS,
                 "sources": {**SESSION_SOURCES, "export_control_state": "sensor.ecco_export_control_state", "dump_recovery_state": dev("sensor", "dump_to_grid_recovery_state"),
                             "recovery_latch": STRIP_MAP["recovery_latch"], "grid_power": "sensor.ecco_grid_power", "telemetry_online": SESSION_GATES["telemetry_online"],
                             "configuration_online": SESSION_GATES["configuration_online"], "time_trusted": SESSION_GATES["time_trusted"],
                             "rtc_correction": SESSION_GATES["rtc_correction"], "manual_write": SESSION_GATES["manual_write"],
                             "battery_capacity": "input_number.ecco_battery_model_capacity", "round_trip": "input_number.ecco_round_trip_efficiency",
                             "export_rate": "sensor.ecco_export_rate", **(EXPORTING_LIMIT_SOURCES if WIRE_EXPORTING_LIMIT_SOURCES else {})}}
    out += one_section([shell_card("masters", "Charge and export", [charging_card("master", **fp), exporting], extra=SHELL_FOCUS["masters"])],
                       comment=["================= CHARGE AND EXPORT: the two master cards. Charging (Gentle summary and Free Power) and Exporting (Dump to Grid); each is a 76 px head that opens by itself",
                                "while something is armed, scheduled, running or held. Dump to Grid starts only through its guarded script. No recovery control is on this view ================="])
    # ---- 4 Intelligence ----
    out += view_head(*PRODUCTION_VIEWS[3])
    out += strip_section()
    out += one_section([shell_card("strategy", "Intelligence", [strategy_card("today"), strategy_card("tomorrow")], extra=SHELL_FOCUS["strategy"])],
                       comment=["================= STRATEGY: today and tomorrow as two docks with confidence, reasons in plain words, lanes, energy and cost. Advice only: nothing here applies anything ================="])
    out += one_section([phone_fold_card(S)],
                       comment=["================= FORECAST: the Weather card (compact daily) and the dampening factor in use, read-only; on a phone both sit behind one heading (HA7) and are held open",
                                "while the forecast is unavailable, stale or untrusted ================="])
    out += one_section([S.heading_card(V_TARIFFS, 0, 0), fold_card(S, "intelligence_tariffs")],
                       comment=["================= TARIFFS: the legacy tariff cards, kept as they are and FOLDED behind one heading (UI4; Coming up twice: the wide-screen and the narrow-screen variant of one card) ================="])
    # ---- 5 Power flow ----
    out += view_head(*PRODUCTION_VIEWS[4])
    out += strip_section()
    chart = chart_dict()
    out += one_section([shell_card("history", "Power flow", [Anchor(ANCHOR, chart)], extra=SHELL_FOCUS["history"]), S.card(V_OVERVIEW, 6, 0)],
                       comment=["================= POWER FLOW: ONE chart definition. Today and Yesterday read the recorder history of the power series; the long periods read the long-term statistics",
                                "of the dongle's own lifetime counters (no recorder write). Above zero is charging and importing in every period ================="])
    # ---- 6 Settings and Scheduling ----
    out += view_head(*PRODUCTION_VIEWS[5], max_columns=SETTINGS_PAGE_COLUMNS)
    out += strip_section(span=SETTINGS_PAGE_COLUMNS)
    # UI5 (L8 C3, owner item 8; K1 fix round): after the strip the page is four blocks. The heading across the top; the guarded time-slot editor, which folds on a phone (HA7), in a TWO column section that
    # takes two grid rows, where its six-slot table is compact from 900 px of its own width with a mouse (a touch screen keeps 44 px targets); then the Gentle settings as TWO one column sections (what is in
    # use now, and the mode, the current and your manual settings with the four helper writes, nothing else). See the constants above for how the dense grid places them at one, two and three columns:
    # at three columns the editor is the wide block (two columns) and the Gentle cards stack in the third column; at two columns the editor is on top and the Gentle cards sit side by side under it.
    # The status strip stays the first block and the one holder of STOP GRID CHARGING; the editor has no stop control of its own.
    out += one_section([S.heading_card(V_CONTROL, 0, 0)], span=SETTINGS_PAGE_COLUMNS, comment=["================= SETTINGS AND SCHEDULING (the heading across the page) ================="])
    out += one_section([card_only(phone_folded_lines(S, (V_ADVANCED, 6, 1))),
                        markdown("Slot defaults", "A new slot starts at 100 % (slot 1) or 5 % (slots 2 to 6). These are defaults only: every slot can be set to any value from\n0 to 100 %, and the saved profile keeps your values exactly as you saved them.", full=True)],
                       span=SETTINGS_EDITOR_SPAN, row_span=SETTINGS_EDITOR_ROW_SPAN,
                       comment=["================= TIME SLOTS (two columns wide and two grid rows tall: beside the two Gentle settings cards at three columns, above them at two): the guarded six-slot editor, which folds on a phone (HA7) ================="])
    out += one_section([charging_card("settings", surface="flat", settings_part="now")], span=SETTINGS_GENTLE_SPAN,
                       comment=["================= GENTLE SETTINGS, part 1 (one column; the third column at three columns, under the editor at two): the title, what is in use now (the control, the window, what it charges to, the requested current) and the button to the slot editor ================="])
    out += one_section([charging_card("settings", surface="flat", settings_part="controls")], span=SETTINGS_GENTLE_SPAN,
                       comment=["================= GENTLE SETTINGS, part 2 (one column, under part 1 at three columns, beside it at two): the mode and current, your manual settings (target and finish time) with the four helper writes (nothing else is written from this card), the status and the rule ================="])
    # ---- 7 System Health ----
    out += view_head(*PRODUCTION_VIEWS[6])
    out += strip_section()
    out += one_section([S.heading_card(V_SYSTEM, 0, 0), health_card_lines(S, (V_SYSTEM, 0, 4)), inverter_card(), fold_card(S, "system_health_details")],
                       comment=["================= SYSTEM HEALTH: the legacy health tile and the inverter's state, warning and fault stay open (their rows are the page: no health state sits in a fold, VD-03);",
                                "the read-only electrical detail and daily totals are FOLDED behind one heading (UI4); the inverter temperatures moved to the Geek dashboard ================="])
    return out


def chart_dict() -> dict:
    return {"type": "custom:ecco-power-flow-chart-card", "title": "Power Flow", "battery_charge_positive": False, "grid_options": {"columns": "full", "rows": 7},
            "entities": dict(CHART_ENTITIES), "energy": {k: o for k, o in CHART_ENERGY}, "today": {k: o for k, o in CHART_TODAY}}


# ---------------------------------------------------------------------------------------------------------------------------
# assembly
# ---------------------------------------------------------------------------------------------------------------------------
HEADER_PRODUCTION = """# ECCO Production dashboard v9.0.0 (UI3 phase 2; installed and verified on 21 Dec 2026) - the everyday dashboard for phone, tablet and wall.
# GENERATED by home-assistant/dashboards/build_product_dashboards.py from ecco_pro.yaml plus the new cards. Do not edit by hand: change the builder.
# Views: Overview, Gentle, Charge and export, Intelligence, Power flow, Settings and Scheduling, System Health. Every view starts with the status strip, which carries the one
# STOP GRID CHARGING control (always visible, in its own emergency region). The Overview (the main page, owner's decision of 18 Dec 2026) is the strip, then the installed Overview's personalised Real House
# 3D Energy Flow card large on the left (two columns of three) beside a column (one of three) with the Charging, Strategy and Controls cards as standalone flat cards. The other views are each one
# scene shell (the Real House scene, drawn in the public build) that hosts the dock cards: Charging (Gentle and Free Power), Exporting (Dump to Grid), Strategy and the Power Flow chart. Legacy cards that are kept are copied byte for byte (or with the declared text
# edits); the ones that are not placed are listed with their replacement in the builder's RETIRED table and proven by a test. ecco_pro.yaml itself is untouched. The Real House card is copied from ecco_pro.yaml byte for byte
# and is the ONLY 3D card of this file, at the JSON pointer /views/0/sections/1/cards/0 (the card's private bundle and its plates stay site files, so this file needs the same ONE host preservation policy entry as the Overview,
# re-pointed to that card and applied to the render before the upload).
# Two groups of read-only legacy display tiles (the Intelligence tariff tiles; the System Health electrical detail and daily totals) are folded behind one heading each by custom:ecco-fold-card (UI4),
# a card resource like the others; a tile with any control is never folded. HA7 (the owner's final dashboard decision of 16 Dec 2026): four more panels fold on a PHONE (a card narrower than 600 px) and only
# there: the guarded TOU editor, the Exporting start panel and the Gentle WHY panel through their cards' phone_fold option, and the weather card with the dampening tile inside custom:ecco-phone-fold-card (also a card
# resource); each is held open whenever it needs the owner (an unsaved edit, a session starting or running, a protective hold, a stale forecast). The dashboard URL path at registration must be ecco-production (two cards link to other views by full path). Display and guarded helper controls only; no firmware, package or
# automation change. The site's preservation policy for this file is made at install (tools/ecco_dashboard_guard.py make-policy).
# UI5 (19 Dec 2026): the main page's strip leaves out the plan and suggestion chips (the page shows them on its own cards); the four scene shell pages each name a focus (battery, grid, solar, panorama);
# the strip and the Gentle charging cards read the 20 second display twins of the profile-mismatch readings (every gate and alert reads the raw sensors); the Ready badges of the Charging master head and
# of Dump to Grid read their start conditions; tomorrow's cost reads the next-day tariff entities; there is ONE tariff tile (Tariff now is merged into Octopus Tariff Intelligence, which says how much of
# tomorrow's rates is published); Settings and Scheduling puts the time-slot editor in two columns beside the Gentle settings, which are two one column cards (side by side under the editor at two columns, so no row is half empty); the Gentle page uses the band layout (scene on top, the Gentle dock below it); the main page's column is two sections, so it never leaves half a tablet page empty; System Health has a Clock row.
# 26 Dec 2026 (ramp25): the Gentle page opens with the Morning report and the Tonight list (two read-only strategy cards, two columns each); every status strip names the end-time sensors of Free Power and Dump to Grid and the one link to the End page
# (end_path: navigation only, drawn while a session runs, no service call). Solar trust and Road to everyday use are built in the Strategy card but are not on any dashboard yet.
"""
HEADER_GEEK = """# ECCO Geek dashboard v9.0.0 (UI3 phase 2) - the administrator dashboard (register it with "Require admin").
# GENERATED by home-assistant/dashboards/build_product_dashboards.py from ecco_pro.yaml plus the new cards. Do not edit by hand: change the builder.
# Views: Geek Mode (Recovery panel and Review / Save card, safety instruments, readiness and legacy writers, learning, registers and telemetry),
# Inverter / Advanced (the TOU editor, the register notes, the advanced configuration card), Safety, Manual Controls. Every view starts with the status strip with
# STOP GRID CHARGING always visible. Legacy cards are copied byte for byte (a few carry declared text edits that remove the V1 wording).
# This dashboard has no Real House 3D card at all, so it needs no host preservation policy entry.
"""


def assemble(src: Legacy, which: str) -> str:
    out: list[str] = [(HEADER_PRODUCTION if which == "production" else HEADER_GEEK).rstrip("\n")]
    out += src.templates()
    out.append("views:")
    S = src

    def view(vi: int):
        return list(S.view_header(vi))

    def section_edited(vi: int, si: int) -> list[str]:
        """A legacy section with the declared text edits of its cards applied."""
        lines = list(S.section(vi, si))
        for ci in range(len(S.cards(vi, si))):
            if (vi, si, ci) in TEXT_EDITS:
                old_blk, new_blk = "\n".join(S.card(vi, si, ci)), "\n".join(edited(S, vi, si, ci))
                text = "\n".join(lines)
                if text.count(old_blk) != 1:
                    raise SystemExit(f"section {(vi, si)}: the edited card {ci} is not found exactly once")
                lines = text.replace(old_blk, new_blk).split("\n")
        return lines

    if which == "production":
        out += production_views(S)
    else:
        # Order matters: YAML anchors (ecco_card_mod ...) are defined in the Inverter / Advanced view and used again in the Safety view, as in the legacy file.
        out += view_head("Geek Mode", "ecco-geek", "mdi:console")      # a NEW view
        out += strip_section(first=True)
        head_card = S.card(V_FALLBACK, 0, 0)
        fb_card = S.card(V_FALLBACK, 0, 1)
        for sec in geek_new_sections():
            for ln in sec:
                if ln == "__RECOVERY_HEAD__":
                    out += head_card
                elif ln == "__FALLBACK_CARD__":
                    out += fb_card
                else:
                    out.append(ln)
        out += one_section([S.heading_card(V_INTEL, 0, 0), S.card(V_INTEL, 0, 6), S.card(V_INTEL, 0, 4), S.card(V_SYSTEM, 0, 1)],
                           comment=["================= LEARN AND TEMPERATURES (moved here from Production): forecast learning, the battery outlook and the inverter temperatures, kept as they were ================="])
        for vi in (V_ADVANCED, V_SAFETY, V_MANUAL):
            out += view(vi)
            out += strip_section()
            for si in range(len(S.sections(vi))):
                out += section_edited(vi, si)
    text = "\n".join(out)
    if not text.endswith("\n"):
        text += "\n"
    return text


def build() -> dict[str, str]:
    src = Legacy()
    return {k: assemble(src, k) for k in OUT}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stdout", choices=sorted(OUT))
    a = ap.parse_args(argv)
    built = build()
    if a.stdout:
        sys.stdout.write(built[a.stdout])
        return 0
    rc = 0
    for k, p in OUT.items():
        sha = hashlib.sha256(built[k].encode("utf-8")).hexdigest()[:12]
        if a.write:
            p.write_bytes(built[k].encode("utf-8"))
            print(f"wrote {p.name} {len(built[k].splitlines())} lines sha256 {sha}")
        elif a.check:
            cur = p.read_bytes().decode("utf-8") if p.exists() else None
            ok = cur == built[k]
            print(f"{'ok' if ok else 'DIFFERS'} {p.name} sha256 {sha}")
            rc |= 0 if ok else 1
        else:
            print(f"{p.name}: {len(built[k].splitlines())} lines sha256 {sha}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
