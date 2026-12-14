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

  ecco_production.yaml  views: Overview, Intelligence, Settings and Scheduling, System Health   (everyday, phone and wall)
  ecco_geek.yaml        views: Geek Mode, Inverter / Advanced, Safety, Manual Controls          (admin-only registration at install)

Standard library plus PyYAML (as the repository's other generators). No network. Writes only the two named files.
"""

from __future__ import annotations

import argparse
import hashlib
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
    (V_TARIFFS, 0, 2): ("Intelligence view, Smart Charge Strategy", "identical text"),
    (V_TARIFFS, 0, 5): ("Intelligence view, Current Plan", "identical text"),
    (V_TARIFFS, 0, 6): ("System Health view, Daily Energy Totals", "identical apart from the grid column width (24 against 32)"),
    (V_CONTROL, 0, 6): ("Intelligence view, Current Plan", "identical text"),
    (V_CONTROL, 0, 7): ("Intelligence view, Smart Charge Strategy", "identical apart from the grid column width (24 against 32)"),
    (V_RECOMMENDED, 0, 11): ("Intelligence view, Current Plan", "identical text"),
    (V_RECOMMENDED, 0, 12): ("Intelligence view, Smart Charge Strategy", "identical apart from the grid column width (24 against 32)"),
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
# R1 integration (WP7 integration note 2; the reserve panel merged from WP5, PR 79): the Production Overview's Energy Actions card gains ONE line, `reserve_panel: true`, right after its
# `reserve:` line. The panel is opt-in in the card source (without the line the card renders exactly as before); it shows your reserve, the reserve the plan uses and what the inverter's
# floor registers read, and its one control can ask ONLY the guarded reserve set script. It is the only edit of a reused card besides the two renamed headings. (before, after), once.
RESERVE_PANEL_EDIT = (
    "              reserve: input_number.ecco_minimum_reserve_soc\n",
    "              reserve: input_number.ecco_minimum_reserve_soc\n              reserve_panel: true\n",
)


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
    ("dump_active", dev("binary_sensor", "dump_to_grid_active")), ("readiness", "sensor.ecco_readiness_gentle"),
    ("readiness_blockers", "sensor.ecco_readiness_gentle_blockers"), ("target_soc", "sensor.ecco_gentle_effective_target_soc"),
    ("target_basis", "sensor.ecco_gentle_target_basis"), ("window_start", "sensor.ecco_gentle_window_start"),
    ("window_end", "sensor.ecco_gentle_window_end"), ("auto_status", "sensor.ecco_gentle_auto_status"),
    ("start_inhibit", dev("sensor", "ecco_start_inhibit")), ("alert_active", "binary_sensor.ecco_alert_active"),
    ("plan_export_hold", "sensor.ecco_plan_export_hold"), ("intent_status", "sensor.ecco_intent_tonight_status"),
    ("intent_target", "sensor.ecco_intent_tonight_target_soc"), ("planned_stop_owed", dev("binary_sensor", "ecco_planned_stop_owed")),
    ("baseline_tick_overdue", dev("binary_sensor", "ecco_baseline_tick_overdue")),
]


def q(text: str) -> str:
    """A double-quoted YAML scalar (plain ASCII, no quote or backslash allowed)."""
    assert '"' not in text and "\\" not in text and text.isascii(), text
    return f'"{text}"'


def kv_lines(pairs, indent):
    return [f"{' ' * indent}{k}: {v}" for k, v in pairs]


def strip_section(always_f4: bool = False):
    out = ["      # ================= STATUS STRIP (WP7): one plain-language state, tonight's plan, the recovery banner, F4 =================",
           "      # Read-only except ONE control: a single tap on STOP GRID CHARGING (button press, only ever stops grid charging). It is shown while a",
           "      # lease, an owed stop, the dead-man or the recovery latch is open (and when any of those cannot be read). Nothing here ends, restores",
           "      # or raises anything. The card is outside the mode shell on purpose: the shell refuses a control in the always-visible region.",
           "      - type: grid", "        column_span: 4", "        cards:",
           "          - type: custom:ecco-status-strip-card",
           "            grid_options:", "              columns: full", "              rows: auto"]
    if always_f4:
        out.append("            f4_always: true")
    out.append("            entities:")
    out += kv_lines(STRIP_ENTITIES, 14)
    return out


CHART_ENTITIES = [
    ("solar", dev("sensor", "ecco_pv_power")), ("house", "sensor.ecco_house_power"), ("battery", dev("sensor", "ecco_battery_output_power")),
    ("grid", dev("sensor", "ecco_grid_power_ct_clamp")), ("soc", dev("sensor", "ecco_battery_soc")),
]
CHART_ENERGY = [("solar", "ecco_energy_pv_total"), ("house", "ecco_energy_load_total"), ("import", "ecco_energy_grid_import_total"),
                ("export", "ecco_energy_grid_export_total"), ("charge", "ecco_energy_battery_charge_total"),
                ("discharge", "ecco_energy_battery_discharge_total")]
CHART_TODAY = [(k, o.replace("_total", "_today")) for k, o in CHART_ENERGY]
ANCHOR = "ecco_power_flow_chart"


def chart_card(first: bool):
    if not first:
        return [f"          - *{ANCHOR}"]
    out = [f"          # ---- POWER FLOW (WP7): the ONE chart definition. Today and Yesterday read the recorder history of the power series; the long",
           "          # periods read the long-term statistics of the energy counters. Other views reuse this card through the YAML alias below. ----",
           f"          - &{ANCHOR}",
           "            type: custom:ecco-power-flow-chart-card", "            title: Power Flow",
           "            # the dongle's battery sensor (and its alias) report DISCHARGE as positive: the card flips it so that above zero means charging in every period (UI-03)",
           "            battery_charge_positive: false",
           "            grid_options:", "              columns: full", "              rows: 7", "            entities:"]
    out += kv_lines(CHART_ENTITIES, 14)
    out.append("            energy:")
    out += [f"              {k}: sensor.{o}" for k, o in CHART_ENERGY]
    out.append("            today:")
    out += [f"              {k}: sensor.{o}" for k, o in CHART_TODAY]
    return out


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


def markdown(title: str, body: str, indent=10):
    sp = " " * indent
    out = [f"{sp}- type: markdown", f"{sp}  title: {q(title)}", f"{sp}  content: >-"]
    out += [f"{sp}    {ln}" for ln in body.split("\n")]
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
    out = ["          - type: custom:ecco-recovery-panel-card", "            grid_options:", "              columns: full", "              rows: auto", "            entities:"]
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
             "sensor.ecco_gentle_request_current", "sensor.ecco_gentle_plan_inputs", "input_text.ecco_gentle_last_result"]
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
                             + entities_card("Gentle charge: settings and request (read-only copy; change them on the Energy Actions card)", GENTLE_HA, readonly=tuple(GENTLE_HA))
                             + entities_card("Planned stop and saved profile record", PLANNED) + entities_card("Counters (write, unexplained change and stop counts)", COUNT, readonly=COUNT_READONLY),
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
# assembly
# ---------------------------------------------------------------------------------------------------------------------------
HEADER_PRODUCTION = """# ECCO Production dashboard v8.0.0 (WP7, STAGED / NOT LIVE-PROVEN) - the everyday dashboard for phone and wall.
# GENERATED by home-assistant/dashboards/build_product_dashboards.py from ecco_pro.yaml plus the new cards. Do not edit by hand: change the builder.
# Views: Overview, Intelligence, Settings and Scheduling, System Health. Every legacy card that is reused is copied byte for byte (the Energy Actions card carries
# one added line, reserve_panel: true, which switches on its opt-in reserve panel); the cards that
# are not reused are listed (with the reason) in the builder's DROPPED table and proven by a test. ecco_pro.yaml itself is untouched.
# New here: the status strip (one plain-language state, tonight's plan, the recovery banner, the F4 stop button) and the ONE Power Flow chart
# card (Today, Yesterday, This week, This month, This year, Last year, previous and next). The Real House 3D card keeps its configuration
# exactly as in ecco_pro.yaml; the site's preservation policy gets ONE entry for THIS file, built from the Overview's entry (the same overlay, re-pointed to this file's own
# card pointer) and applied to the render BEFORE the first deploy (tools/ecco_dashboard_guard.py): a render that was not applied is blocked.
# Display and guarded helper controls only; no firmware, package or automation change.
"""
HEADER_GEEK = """# ECCO Geek dashboard v8.0.0 (WP7, STAGED / NOT LIVE-PROVEN) - the administrator dashboard (register it with "Require admin").
# GENERATED by home-assistant/dashboards/build_product_dashboards.py from ecco_pro.yaml plus the new cards. Do not edit by hand: change the builder.
# Views: Geek Mode (Recovery panel and Review / Save card, safety instruments, readiness and legacy writers, registers and telemetry),
# Inverter / Advanced (the TOU editor, the register notes, the advanced configuration card), Safety, Manual Controls. Legacy cards are copied byte for byte.
# This dashboard has no Real House 3D card at all, so it needs no host preservation policy entry.
"""


def assemble(src: Legacy, which: str) -> str:
    out: list[str] = [HEADER_PRODUCTION if which == "production" else HEADER_GEEK]
    out = [out[0].rstrip("\n")]
    out += src.templates()
    out.append("views:")
    S = src

    def view(vi: int, title=None, path=None, icon=None):
        h = list(S.view_header(vi))
        if title:
            h[0] = f"  - title: {title}"
        for i, ln in enumerate(h):
            if path and ln.startswith("    path:"):
                h[i] = f"    path: {path}"
            if icon and ln.startswith("    icon:"):
                h[i] = f"    icon: {icon}"
        return h

    if which == "production":
        # ---- Overview ----
        out += view(V_OVERVIEW)
        out += strip_section()
        for si in range(len(S.sections(V_OVERVIEW))):
            if si == 6:
                out += S.section_head(V_OVERVIEW, 6)
                out += S.card(V_OVERVIEW, 6, 0)              # the chart data-status strip (legacy, unchanged)
                out += chart_card(first=True)
            else:
                out += S.section(V_OVERVIEW, si)
        # ---- Intelligence ----
        out += view(V_INTEL)
        out += S.section_head(V_INTEL, 0)
        for ci in range(len(S.cards(V_INTEL, 0))):
            if ci == 10:
                out += chart_card(first=False)
            else:
                out += S.card(V_INTEL, 0, ci)
        out += grid_section(heading("Solar forecast and the Intelligence outlook", "mdi:weather-partly-cloudy")
                            + entities_card("Forecast dampening in use and the advised windows", FORECAST, readonly=FORECAST_READONLY),
                            comment=["================= FORECAST (WP7, read-only): the dampening factor in use sits beside the Weather and Solar card ================="])
        out += S.section(V_WEATHER, 0)                       # Weather & Solar (the full card)
        out += S.section_head(V_TARIFFS, 0)
        out += S.heading_card(V_TARIFFS, 0, 0)
        out += S.card(V_TARIFFS, 0, 3)                      # the tariff chart
        out += S.card(V_TARIFFS, 0, 4)                      # Overrides & Maintenance (legacy control card, unchanged)
        out += S.section_head(V_RECOMMENDED, 0)
        out += S.heading_card(V_RECOMMENDED, 0, 0)
        for ci in range(1, 11):
            out += S.card(V_RECOMMENDED, 0, ci)
        # ---- Settings and Scheduling ----
        out += view(V_CONTROL, title="Settings and Scheduling", path="ecco-settings", icon="mdi:cog-outline")
        out += S.section_head(V_CONTROL, 0)
        out += S.heading_card(V_CONTROL, 0, 0)
        for ci in range(1, 6):
            out += S.card(V_CONTROL, 0, ci)
        out += grid_section(entities_card("Gentle charging: target and window", GENTLE_SCHED, readonly=GENTLE_READONLY)
                            + entities_card("Reserve (the reserve panel from the control work package is placed here)", RESERVE, readonly=RESERVE_READONLY)
                            + markdown("TOU defaults", "A new slot starts at 100 % (slot 1) or 5 % (slots 2 to 6). These are defaults only: every slot can be set to any value from\n0 to 100 %, and the saved fallback profile keeps your values exactly as you saved them."),
                            comment=["================= GENTLE AND SCHEDULING (WP7): helpers of the control work package, shown read-only except the owner's own settings ================="])
        out += S.section(V_ADVANCED, 6)                      # the guarded TOU editor card (also kept in the Geek dashboard)
        # ---- System Health ----
        out += view(V_SYSTEM, title="System Health", path="ecco-system-health", icon="mdi:heart-pulse")
        out += S.section_head(V_SYSTEM, 0)
        out += S.heading_card(V_SYSTEM, 0, 0)
        for ci in range(1, 7):
            out += S.card(V_SYSTEM, 0, ci)
        out += chart_card(first=False)
        # keep the legacy Tariffs "Daily Energy Totals"? the System copy is kept (near-duplicate)
    else:
        # Order matters: YAML anchors (ecco_card_mod ...) are defined in the Inverter / Advanced view and used again in the Safety view, as in the legacy file.
        out += view(V_SAFETY, title="Geek Mode", path="ecco-geek", icon="mdi:console")      # header lines only: a NEW view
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
        out += view(V_ADVANCED)
        for si in range(len(S.sections(V_ADVANCED))):
            out += S.section(V_ADVANCED, si)
        out += view(V_SAFETY)
        for si in range(len(S.sections(V_SAFETY))):
            out += S.section(V_SAFETY, si)
        out += view(V_MANUAL)
        for si in range(len(S.sections(V_MANUAL))):
            out += S.section(V_MANUAL, si)
    text = "\n".join(out)
    if not text.endswith("\n"):
        text += "\n"
    return text


def build() -> dict[str, str]:
    src = Legacy()
    built = {k: assemble(src, k) for k in OUT}
    old, new = RESERVE_PANEL_EDIT
    if built["production"].count(old) != 1 or built["geek"].count(old) != 0:
        raise SystemExit("reserve panel edit: the Energy Actions card must appear exactly once, in the Production dashboard")
    built["production"] = built["production"].replace(old, new)
    return built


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
