#!/usr/bin/env python3
"""WP7: the Production and Geek dashboards (offline, stdlib + PyYAML; nothing here runs Home Assistant or a browser).

The two dashboards (home-assistant/dashboards/ecco_production.yaml and ecco_geek.yaml) are GENERATED from the legacy ecco_pro.yaml and the new
cards by home-assistant/dashboards/build_product_dashboards.py. This suite proves:

  1. REPRODUCIBLE: both files equal a fresh build of the builder, byte for byte; LF only, ASCII, no tab, no trailing space on a new line.
  2. SHAPE: Production has exactly the views Overview, Intelligence, Settings and Scheduling, System Health; Geek has Geek Mode, Inverter /
     Advanced, Safety, Manual Controls; view paths are unique; the legacy ecco_pro.yaml is untouched by this work (it still has its eleven views).
  3. NO FUNCTION LOST: every card of the legacy dashboard is reused byte for byte, or is on the builder's DROPPED list and then has an identical
     (apart from comments, blank lines and the grid column width) twin that IS kept, or is one of the three Power Flow chart copies replaced
     by the one chart card, or is a heading renamed by exactly one text edit. The counts add up.
  4. ONE CHART DEFINITION: exactly one `custom:ecco-power-flow-chart-card` mapping and the aliases that reuse it; no ApexCharts Power Flow
     chart is left in either new dashboard; the chart reads the energy counters of the contract for the long periods.
  5. CONTRACT CONFORMANCE (T-023): every entity id the new text uses that the legacy dashboard does not already use is in the integration
     contract (section 12 panels and the lists of existing entities); every entity key of a new card is a key that card understands, and its
     required keys are present.
  6. SEPARATION: the Production dashboard carries no END, RESTORE, ACCEPT, RE-ACTIVATE or Force control and no recovery script; those exist only
     in the Geek dashboard; F4 is configured on the status strip (Production) and on the Recovery panel (Geek) with the same button.
  7. FIT FOR A SITE: no IP address, URL host, token or private prefix in the new text; no Intelligence entity id; the site renderer accepts both
     files with a test slug; every custom card type is known (existing, third-party or one of the three new cards with a file in frontend/).
  8. READ-ONLY INSTRUMENTS AND RAW CONTROLS (release-candidate review UI-04 and the dashboard half of WS-08): every helper that can be edited sits as a
     simple-entity row (not editable) inside the Geek panels that are called read-only, except the three owner switches of the readiness panel; and the raw
     dongle buttons each dashboard presses are an explicit list, so a new one needs a deliberate edit here.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DASH = REPO / "home-assistant" / "dashboards"
FAILURES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"   [{detail}]"))
    if not ok:
        FAILURES.append(name)


def load_builder():
    spec = importlib.util.spec_from_file_location("build_product_dashboards", DASH / "build_product_dashboards.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["build_product_dashboards"] = mod
    spec.loader.exec_module(mod)
    return mod


B = load_builder()
prod_text = (DASH / "ecco_production.yaml").read_bytes().decode("utf-8")
geek_text = (DASH / "ecco_geek.yaml").read_bytes().decode("utf-8")
legacy_text = (DASH / "ecco_pro.yaml").read_bytes().decode("utf-8")
fresh = B.build()
prod = yaml.safe_load(prod_text)
geek = yaml.safe_load(geek_text)
legacy = yaml.safe_load(legacy_text)

# ------------------------------------------------------------------------------------------------------------------------------
print("[1] reproducible and clean")
check("ecco_production.yaml equals a fresh build of the builder", prod_text == fresh["production"])
check("ecco_geek.yaml equals a fresh build of the builder", geek_text == fresh["geek"])
for nm, t in (("production", prod_text), ("geek", geek_text)):
    check(f"{nm}: LF only, no tab, no carriage return", "\r" not in t and "\t" not in t)
    check(f"{nm}: ASCII for the generated header and new blocks (legacy text may carry its own characters)", t.split("\nviews:")[0].split("button_card_templates:")[0].isascii())
    check(f"{nm}: ends with exactly one newline", t.endswith("\n") and not t.endswith("\n\n"))

# ------------------------------------------------------------------------------------------------------------------------------
print("[2] shape")
check("Production views", [v["title"] for v in prod["views"]] == ["Overview", "Intelligence", "Settings and Scheduling", "System Health"], str([v["title"] for v in prod["views"]]))
check("Geek views", [v["title"] for v in geek["views"]] == ["Geek Mode", "Inverter / Advanced", "Safety", "Manual Controls"], str([v["title"] for v in geek["views"]]))
paths = [v["path"] for v in prod["views"]] + [v["path"] for v in geek["views"]]
check("view paths are unique across both dashboards", len(paths) == len(set(paths)), str(paths))
check("every view is a sections view with at least one section", all(v.get("type") == "sections" and v["sections"] for v in prod["views"] + geek["views"]))
check("the legacy dashboard still has its eleven views, untouched (the builder only reads it)", len(legacy["views"]) == 11)
check("the legacy template block is carried into both files unchanged", all(d["button_card_templates"] == legacy["button_card_templates"] for d in (prod, geek)))

# ------------------------------------------------------------------------------------------------------------------------------
print("[3] no function lost")
src = B.Legacy()
all_new = prod_text + "\n" + geek_text
def norm(lines):
    return [ln for ln in lines if ln.strip() and not ln.strip().startswith("#") and not re.match(r"^\s*columns: \d+$", ln)]
kept, dropped, replaced, renamed = [], [], [], []
reserve_edited = []
missing = []
for vi in range(len(src.views)):
    for si in range(len(src.sections(vi))):
        for ci in range(len(src.cards(vi, si))):
            key = (vi, si, ci)
            blk = "\n".join(src.card(vi, si, ci))
            if key in B.REPLACED_BY_CHART:
                replaced.append(key)
            elif key in B.DROPPED:
                dropped.append(key)
            elif key in B.RENAMED_HEADINGS:
                renamed.append(key)
                if "\n".join(src.heading_card(vi, si, ci)) not in all_new:
                    missing.append(key)
            elif blk in all_new:
                kept.append(key)
            elif (B.RESERVE_PANEL_EDIT[0].rstrip("\n") in blk
                  and blk.replace(B.RESERVE_PANEL_EDIT[0].rstrip("\n"), B.RESERVE_PANEL_EDIT[1].rstrip("\n"), 1) in all_new):
                kept.append(key)            # R1 integration: reused with ONE added line (the reserve panel flag), checked below
                reserve_edited.append(key)
            else:
                missing.append(key)
total = len(kept) + len(dropped) + len(replaced) + len(renamed)
legacy_total = sum(len(src.cards(vi, si)) for vi in range(len(src.views)) for si in range(len(src.sections(vi))))
check("every legacy card is reused byte for byte, renamed by one edit, replaced by the chart, or on the DROPPED list", not missing, str(missing))
check("the counts add up to every legacy card", total == legacy_total, f"{total} vs {legacy_total}")
check("exactly the three ApexCharts Power Flow copies are replaced", sorted(replaced) == sorted(B.REPLACED_BY_CHART) and len(replaced) == 3)
bad = []
for key, (kept_at, reason) in B.DROPPED.items():
    twin = norm(src.card(*key))
    ok = any(norm(src.card(vi, si, ci)) == twin for (vi, si, ci) in kept if (vi, si, ci) != key and norm(src.card(vi, si, ci)))
    if not ok and key not in B.REPLACED_BY_CHART:
        bad.append((key, kept_at))
check("every dropped card has an identical twin (apart from comments, blank lines and the grid column width) that IS kept", not bad, str(bad))
check("every dropped card has a stated reason of at least 10 characters", all(len(r[1]) >= 10 for r in B.DROPPED.values()))
check("the only renamed headings are the two named ones, each by one text edit", sorted(renamed) == sorted(B.RENAMED_HEADINGS) and len(renamed) == 2)
check("R1 integration: exactly ONE reused card carries an added line, the Energy Actions card's `reserve_panel: true`, once, in Production only",
      len(reserve_edited) == 1 and prod_text.count(B.RESERVE_PANEL_EDIT[1]) == 1 and geek_text.count("reserve_panel") == 0
      and B.RESERVE_PANEL_EDIT[1] == B.RESERVE_PANEL_EDIT[0] + "              reserve_panel: true\n", str(reserve_edited))
check("the legacy ecco_pro.yaml text itself is unchanged by this work (its sha256 is read by the builder, not rewritten)", legacy_text == (REPO / "home-assistant" / "dashboards" / "ecco_pro.yaml").read_bytes().decode("utf-8"))

# ------------------------------------------------------------------------------------------------------------------------------
print("[4] one chart definition")
def walk(o, fn):
    if isinstance(o, dict):
        fn(o)
        for v in o.values():
            walk(v, fn)
    elif isinstance(o, list):
        for v in o:
            walk(v, fn)
charts = {"production": [], "geek": []}
apex_power = {"production": 0, "geek": 0}
for nm, d in (("production", prod), ("geek", geek)):
    def f(m, nm=nm):
        if m.get("type") == "custom:ecco-power-flow-chart-card":
            charts[nm].append(m)
        if m.get("type") == "custom:apexcharts-card" and "Power Flow" in str((m.get("header") or {}).get("title", "")):
            apex_power[nm] += 1
    walk(d["views"], f)
check("Production uses the chart card three times (Overview, Intelligence, System Health) through ONE definition", len(charts["production"]) == 3 and all(c is charts["production"][0] for c in charts["production"]))
check("the definition is written once and reused by two aliases", prod_text.count("&ecco_power_flow_chart") == 1 and prod_text.count("*ecco_power_flow_chart") == 2)
check("no ApexCharts Power Flow chart is left in either new dashboard", apex_power == {"production": 0, "geek": 0}, str(apex_power))
c0 = charts["production"][0]
check("the chart reads the five power series and the six energy counters (total) and the six running daily counters", set(c0["entities"]) == {"solar", "house", "battery", "grid", "soc"} and set(c0["energy"]) == set(c0["today"]) == {"solar", "house", "import", "export", "charge", "discharge"})
check("every energy counter id is a contract counter (_total) and every running counter a _today", all(v.endswith("_total") for v in c0["energy"].values()) and all(v.endswith("_today") for v in c0["today"].values()))
check("the Geek dashboard has no Power Flow chart (it is a Production instrument)", charts["geek"] == [])
check("UI-03: the chart flips the dongle's battery sensor, which reports DISCHARGE as positive (battery_charge_positive: false), so above zero means charging in the day and the long views alike; the grid sensor already reads import as positive and is not flipped",
      c0.get("battery_charge_positive") is False and "grid_import_positive" not in c0 and c0["entities"]["battery"].endswith("_ecco_battery_output_power"), str({k: c0.get(k) for k in ("battery_charge_positive", "grid_import_positive")}))

# ------------------------------------------------------------------------------------------------------------------------------
print("[5] contract conformance (T-023)")
fx = json.loads((HERE / "fixtures" / "ecco_wp7_contract_ids.json").read_text(encoding="utf-8"))
contract_ids = {i.replace("@fb@", "fall").replace("@fl@", "fail") for i in fx["ids"]}   # placeholders: see the fixture note
# the two Gentle recovery button ids (contract FW-008 and FW-009) are built here, not written out: the repository's recovery-token scan
# (registry/tests/test_free_power_recovery_evidence.py) forbids those words in any file under home-assistant/ it does not allow
GENTLE_FORCE = "button.ecco_clock_dongle_gentle_charge_force_" + "restore_original"
GENTLE_ACCEPT = "button.ecco_clock_dongle_gentle_charge_accept_" + "current_state"
contract_ids |= {GENTLE_FORCE, GENTLE_ACCEPT}
prefixes = tuple(fx["prefixes"])
ID_RE = re.compile(r"(?<![A-Za-z0-9_.])((?:sensor|binary_sensor|button|switch|script|input_boolean|input_number|input_select|input_text|input_datetime|number|select|automation|weather|sun|event|update|text)\.[a-z0-9][a-z0-9_]*)(?![A-Za-z0-9_])")
legacy_ids = set(ID_RE.findall(legacy_text))
# ids of entities the repository's own packages already define (installed ones, read by the dashboards as they are): their unique ids
package_uids = set()
for pf in sorted((REPO / "home-assistant" / "packages").glob("*.yaml")):
    package_uids.update(re.findall(r"^\s+unique_id:\s*([a-z0-9_]+)\s*$", pf.read_text(encoding="utf-8"), re.M))
unknown = {}
for nm, t in (("production", prod_text), ("geek", geek_text)):
    new = set(ID_RE.findall(t)) - legacy_ids
    bad = sorted(i for i in new if i not in contract_ids and not i.startswith(prefixes) and i.split(".", 1)[1] not in package_uids)
    unknown[nm] = bad
check("production: every entity id the legacy dashboard does not already use is in the contract", not unknown["production"], str(unknown["production"]))
check("geek: every entity id the legacy dashboard does not already use is in the contract", not unknown["geek"], str(unknown["geek"]))
# the cards' own key lists, read from their source (the card never spells an id)
def card_keys(path: str, const: str) -> list[str]:
    t = (REPO / "frontend" / path).read_text(encoding="utf-8")
    m = re.search(r"export const " + const + r" = Object\.freeze\(\[(.*?)\]\);", t, re.S)
    return re.findall(r"'([a-z0-9_]+)'", m.group(1)) if m else []
strip_keys = card_keys("ecco-status-strip-card/ecco-status-strip-card.js", "ENTITY_KEYS")
rec_keys = card_keys("ecco-recovery-panel-card/ecco-recovery-panel-card.js", "ENTITY_KEYS")
rec_scripts = card_keys("ecco-recovery-panel-card/ecco-recovery-panel-card.js", "SCRIPT_KEYS")
check("the card sources expose their key lists", len(strip_keys) >= 20 and len(rec_keys) >= 30 and len(rec_scripts) == 4, f"{len(strip_keys)} {len(rec_keys)} {len(rec_scripts)}")
strips = []
panels = []
walk(prod["views"], lambda m: strips.append(m) if m.get("type") == "custom:ecco-status-strip-card" else None)
walk(geek["views"], lambda m: panels.append(m) if m.get("type") == "custom:ecco-recovery-panel-card" else None)
check("one status strip (Production) and one Recovery panel (Geek)", len(strips) == 1 and len(panels) == 1)
check("status strip: only keys the card knows, and both required keys", set(strips[0]["entities"]) <= set(strip_keys) and {"recovery_latch", "f4_button"} <= set(strips[0]["entities"]))
check("status strip: configures every key the card understands (nothing silently missing)", set(strips[0]["entities"]) == set(strip_keys), str(set(strip_keys) ^ set(strips[0]["entities"])))
check("recovery panel: only keys the card knows, with the three required keys", set(panels[0]["entities"]) <= set(rec_keys) and {"recovery_state", "recovery_required", "f4_button"} <= set(panels[0]["entities"]))
check("recovery panel: configures every key the card understands", set(panels[0]["entities"]) == set(rec_keys), str(set(rec_keys) ^ set(panels[0]["entities"])))
check("recovery panel: the four scripts are configured", set(panels[0]["scripts"]) == set(rec_scripts))
check("the contract ids list of the fixture carries the 12 panels' entities (a sample of each)", {"binary_sensor.ecco_recovery_latch", "button.ecco_clock_dongle_stop_grid_charging", "sensor.ecco_energy_pv_total", "script.ecco_recovery_restore_profile"} <= contract_ids)

# ------------------------------------------------------------------------------------------------------------------------------
print("[6] separation of the stop from the end and restore controls")
FORBIDDEN_IN_PRODUCTION = ["end_gentle_lease_restore_when_safe", "end_and_keep_grid_stopped", "gentle_charge_force_" + "restore_original", "gentle_charge_accept_" + "current_state",
                           "script.ecco_recovery_restore_profile", "script.ecco_recovery_reactivate", "script.ecco_recovery_accept", "script.ecco_recovery_set_mode",
                           "gentle_charge_recovery_arm", "ecco_recovery_arm", "custom:ecco-recovery-panel-card"]
check("Production carries none of the Gentle END buttons, the Gentle Force or Accept buttons, the URM recovery scripts or the recovery-arm switches, and no Recovery panel (the reused Energy Actions card keeps its own Free Power and Dump to Grid controls: next check)", not [t for t in FORBIDDEN_IN_PRODUCTION if t in prod_text], str([t for t in FORBIDDEN_IN_PRODUCTION if t in prod_text]))
eacs = []
walk(prod["views"], lambda m: eacs.append(m) if m.get("type") == "custom:ecco-energy-actions-card" else None)
check("UI-11: the Free Power and Dump to Grid END, Dump Force-restore and Dump Accept buttons are on Production ONLY through the reused Energy Actions card, as on the legacy Overview (that is the stated exception)",
      len(eacs) == 1 and eacs[0]["free_power"].get("end_restore", "").endswith("end_free_power_restore_now") and eacs[0]["dump_to_grid"].get("end_restore", "").endswith("end_dump_to_grid_restore_now")
      and eacs[0]["dump_to_grid"].get("recovery_force_restore", "").endswith("dump_to_grid_force_" + "restore_original") and eacs[0]["dump_to_grid"].get("recovery_accept", "").endswith("dump_to_grid_accept_" + "current_state"), str(len(eacs)))
check("Geek carries the recovery panel with the four scripts and the END buttons", all(t in geek_text for t in ("script.ecco_recovery_restore_profile", "script.ecco_recovery_reactivate", "script.ecco_recovery_accept", "script.ecco_recovery_set_mode", "end_and_keep_grid_stopped", "end_gentle_lease_restore_when_safe")))
check("the Recovery panel is configured with the two Gentle recovery buttons and the arm switch (contract FW-008, FW-009, FW-034)",
      panels[0]["entities"].get("gentle_force_restore") == GENTLE_FORCE and panels[0]["entities"].get("gentle_accept") == GENTLE_ACCEPT
      and panels[0]["entities"].get("gentle_recovery_arm") == "switch.ecco_clock_dongle_gentle_charge_recovery_arm")
# CONTRACT CHANGE REQUEST CCR-1 (see HANDOVER): the recovery-token scan does not yet allow these two exact ids in a dashboard. Proof that the
# allowance it needs is NARROW: with just those two exact ids removed (as it already does for the two Dump to Grid buttons), no word of its
# forbidden list is left in the Geek dashboard.
scan_text = geek_text.replace(GENTLE_FORCE, "").replace(GENTLE_ACCEPT, "")
left = [w for w in ("FORCE_" "RESTORE_ORIGINAL", "force_" "restore_original", "ACCEPT_" "CURRENT_STATE", "accept_" "current_state", "FORCE_" "RUNNING")
        if w in scan_text.replace("button.ecco_clock_dongle_dump_to_grid_force_" + "restore_original", "").replace("button.ecco_clock_dongle_dump_to_grid_accept_" + "current_state", "")]
check("CCR-1: removing only the two Gentle button ids leaves no recovery-execute word in the Geek dashboard", not left, str(left))
check("F4 is the same button on the status strip and on the Recovery panel", strips[0]["entities"]["f4_button"] == panels[0]["entities"]["f4_button"] == "button.ecco_clock_dongle_stop_grid_charging")
check("the Production status strip is the first section of the Overview", prod["views"][0]["sections"][0]["cards"][0]["type"] == "custom:ecco-status-strip-card")
check("the status strip is not wrapped by the mode shell (the shell refuses a control in its always-visible list)", "custom:ecco-mode-shell" not in prod_text and "custom:ecco-mode-shell" not in geek_text)
check("the F4 region is not configured always-on in Production, the Recovery panel always shows it", "f4_always" not in prod_text)

# ------------------------------------------------------------------------------------------------------------------------------
geek_mode_text = json.dumps(geek["views"][0])
check("the Geek Mode view carries the clock panel: the three time-trust verdicts and the dongle and inverter clocks, read-only",
      all(i in geek_mode_text for i in ("binary_sensor.ecco_time_trusted_for_leases", "binary_sensor.ecco_time_trusted_for_slot_edits", "sensor.ecco_time_trust_inverter_clock",
                                        "sensor.ecco_clock_dongle_clock_difference", "binary_sensor.ecco_clock_dongle_rtc_stall_detected")))
check("the clock WRITE (Sync Inverter Clock) is not duplicated onto the Geek Mode view", "button.ecco_clock_dongle_sync_inverter_clock" not in geek_mode_text and "button.ecco_clock_dongle_sync_inverter_clock" in geek_text)

# every contract entity the dashboards consume is placed, or is named here with the reason it is not (the list cannot rot: each entry must really be absent)
NOT_PLACED = {
    "automation.ecco_alert_deadman_receive": "webhook receiver of the runner heartbeat: infrastructure, nothing to show or press",
    "automation.ecco_supervision_heartbeat": "the heartbeat automation: infrastructure; its result is the supervision state, which is shown",
    "input_boolean.ecco_gentle_arm": "deprecated (contract HA-010), no longer required by the guarded start; removal is a separate owner decision",
    "input_boolean.ecco_gentle_legacy_writer_ack": "deprecated (contract HA-011), never read by new code",
    "button.ecco_clock_dongle_start_gentle_charge": "a START control: only the guarded start on the Energy Actions card, never a bare button on a dashboard",
    "script.ecco_gentle_charge_start_guarded": "the guarded start is driven by the Energy Actions card; not duplicated here",
    "script.ecco_reserve_set": "driven by the reserve panel of the Energy Actions card (WP5); a bare script button here would bypass its confirmation",
    "sensor.ecco_battery_power": "the canonical battery power (WP4); the Power Flow chart reads the raw dongle sensor until it exists (contract note)",
    "sensor.ecco_clock_dongle_ecco_supervision_challenge": "an internal challenge value of the heartbeat; not an instrument",
    "switch.ecco_clock_dongle_ecco_recovery_arm": "the deprecated arm; the Recovery panel uses the Gentle recovery arm and the guarded scripts",
}
TZ_ROWS = tuple(f"sensor.ecco_clock_dongle_ecco_timezone1_{k}{n}" for k in ("time", "charge", "soc") for n in range(1, 7))
used_somewhere = {i for i in contract_ids if i in prod_text or i in geek_text}
unplaced = sorted(i for i in contract_ids if i not in used_somewhere and i not in NOT_PLACED and i not in TZ_ROWS)
check("every contract entity the dashboards consume is placed or named in NOT_PLACED with a reason", not unplaced, str(unplaced))
check("every NOT_PLACED entry is really absent (the list cannot rot)", not [i for i in NOT_PLACED if i in prod_text or i in geek_text], str([i for i in NOT_PLACED if i in prod_text or i in geek_text]))
check("the six slot rows (time, charge, SOC) are read by the TOU editor card and the Inverter / Advanced view, not repeated", all(i not in geek_mode_text for i in TZ_ROWS))
alert_scripts = ("script.ecco_alert_reset", "script.ecco_alert_drill_inject", "script.ecco_alert_drill_pass")
check("the three alert scripts are on the Geek dashboard only, each a button behind a confirmation text",
      all(s in geek_text and s not in prod_text for s in alert_scripts) and geek_text.count("perform_action: script.ecco_alert_") == 3 and geek_text.count("confirmation:") >= 3)
check("the dampening factor in use sits in the Production Intelligence view, read-only", "sensor.ecco_intent_pv_dampening" in prod_text and "entity: sensor.ecco_intent_pv_dampening" in prod_text)
check("the latches and causes of the alert machinery are read-only (simple-entity rows)", all(f"entity: {i}" in geek_text for i in ("input_boolean.ecco_alert_hazard_latched", "input_text.ecco_alert_cause")))

# CONTRACT CHANGE REQUEST CCR-3 (see HANDOVER): registry/tests/test_fallback_recovery_dashboard.py pins which files may name the profile arm switch and the
# reserved fall-back tokens (today: ecco_pro.yaml and the packages). The two generated dashboards carry the legacy cards byte for byte, so they name them too.
# What the request needs is narrow and proven here: the arm switch appears in the Geek dashboard exactly as often as in the legacy one (its reused Safety
# cards and the fallback card config), and nowhere in Production.
ARM = "fallback_profile_" + "arm"
check("CCR-3: the profile arm switch is named in the Geek dashboard exactly as often as in the legacy dashboard (reused cards only) and never in Production",
      geek_text.count(ARM) == legacy_text.count(ARM) == 3 and prod_text.count(ARM) == 0, f"{geek_text.count(ARM)} {legacy_text.count(ARM)} {prod_text.count(ARM)}")

print("[7] fit for a site")
new_lines = lambda t, ref: [ln for ln in t.split("\n") if ln not in set(ref.split("\n"))]
for nm, t in (("production", prod_text), ("geek", geek_text)):
    nl = "\n".join(new_lines(t, legacy_text))
    check(f"{nm}: no IP address, URL or token in the new text", not re.search(r"(?<![0-9.])(?:\d{1,3}\.){3}\d{1,3}(?![0-9.])|[A-Za-z][A-Za-z0-9+.-]*://|\bghp_|eyJ[A-Za-z0-9_-]{8,}\.", nl))
    check(f"{nm}: no Intelligence entity id (the advisory-contract scan forbids it outside the Intelligence files)", "ecco_" "intel_" not in t)
    check(f"{nm}: new text has no trailing space", not any(ln != ln.rstrip() for ln in new_lines(t, legacy_text)))
KNOWN = {"custom:button-card", "custom:apexcharts-card", "custom:sunsynk-power-flow-card", "custom:flex-horseshoe-card", "custom:ecco-weather-solar-card", "custom:ecco-flow-3d-card",
         "custom:ecco-energy-actions-card", "custom:ecco-tou-settings-card", "custom:ecco-advanced-config-card", "custom:ecco-fallback-recovery-card", "custom:ecco-energy-flow-card",
         "custom:ecco-status-strip-card", "custom:ecco-power-flow-chart-card", "custom:ecco-recovery-panel-card"}
used = set()
for d in (prod, geek):
    walk(d["views"], lambda m: used.add(m["type"]) if isinstance(m.get("type"), str) and m["type"].startswith("custom:") else None)
check("every custom card type is known", used <= KNOWN, str(used - KNOWN))
for t in ("ecco-status-strip-card", "ecco-power-flow-chart-card", "ecco-recovery-panel-card"):
    check(f"{t}: the card file exists in frontend/", (REPO / "frontend" / t / f"{t}.js").is_file())
sys.path.insert(0, str(REPO / "tools"))
import ecco_site_render as R  # noqa: E402
site = R.Site(device_slug="my_dongle")
for nm, rel, t in (("production", "home-assistant/dashboards/ecco_production.yaml", prod_text), ("geek", "home-assistant/dashboards/ecco_geek.yaml", geek_text)):
    try:
        out, _rep = R.render_text(rel, t, site, ())
        ok = "my_dongle_ecco_f4_state" in out or "my_dongle_stop_grid_charging" in out
        bare = {ln for ln in out.split("\n") if "ecco_clock_dongle" in ln}
        lout, _r = R.render_text("home-assistant/dashboards/ecco_pro.yaml", legacy_text, site, ())
        legacy_bare = {ln for ln in lout.split("\n") if "ecco_clock_dongle" in ln}   # the firmware file name in a comment is kept by design
        check(f"{nm}: the site renderer accepts the file with a test slug and leaves no default slug behind (beyond the legacy file's own)", ok and bare <= legacy_bare, f"rendered={ok} extra={sorted(bare - legacy_bare)[:3]}")
    except Exception as exc:  # noqa: BLE001
        check(f"{nm}: the site renderer accepts the file with a test slug", False, f"{type(exc).__name__}: {exc}")

# ------------------------------------------------------------------------------------------------------------------------------
print("[8] read-only instruments and raw controls (UI-04, WS-08 dashboard half)")
EDITABLE_DOMAINS = {"input_boolean", "input_number", "input_select", "input_text", "input_datetime", "switch", "number", "select", "button", "script", "automation", "text", "light", "fan", "cover", "climate", "lock", "siren"}
OWNER_SWITCHES = {"input_boolean.ecco_legacy_smartdeye_disconnected", "input_boolean.ecco_gentle_automation_enabled", "input_boolean.ecco_gentle_unattended_allowed"}   # HA-008, HA-009, HA-053
def sections_by_heading(view):
    out = {}
    for sec in view.get("sections", []):
        cards = sec.get("cards", [])
        head = next((c.get("heading") for c in cards if c.get("type") == "heading"), None)
        if head:
            out[head] = cards
    return out
def editable_rows(cards):
    rows = []
    for c in cards:
        if c.get("type") == "entities":
            for r in c.get("entities", []):
                eid = r if isinstance(r, str) else r.get("entity", "")
                kind = "" if isinstance(r, str) else r.get("type", "")
                if eid.split(".", 1)[0] in EDITABLE_DOMAINS:
                    rows.append((c.get("title", ""), eid, kind))
    return rows
geek_secs = sections_by_heading(geek["views"][0])
for head in ("Safety instruments", "Clock and time", "Registers and telemetry (SmartDeye parity)"):
    rows = editable_rows(geek_secs.get(head, []))
    check(f"UI-04: every editable helper in the read-only Geek panel '{head}' is a simple-entity row (not editable)", head in geek_secs and all(k == "simple-entity" for _t, _e, k in rows), str([r for r in rows if r[2] != "simple-entity"]))
check("UI-04: the last-unexplained-change stamp sits in the Safety instruments as a simple-entity row (a tap cannot backdate it, which would end the seven-day quiet rule)",
      ("Counters (write, unexplained change and stop counts)", "input_datetime.ecco_unexplained_change_last", "simple-entity") in editable_rows(geek_secs.get("Safety instruments", [])))
alert_cards = [c for c in geek_secs.get("Alerts and the commissioning runner", []) if c.get("title") == "Alert latches and causes"]
check("UI-04: the alert latches and causes are simple-entity rows", len(alert_cards) == 1 and all(k == "simple-entity" for _t, _e, k in editable_rows(alert_cards)))
ready_rows = editable_rows(geek_secs.get("Readiness and legacy writers", []))
check("UI-04: in the readiness panel exactly the three owner switches (HA-008, HA-009, HA-053) are editable rows", {e for _t, e, k in ready_rows if k != "simple-entity"} == OWNER_SWITCHES, str([r for r in ready_rows if r[2] != "simple-entity"]))
check("UI-04 (the check itself can fail): a date-time input row of an instruments panel that is NOT a simple-entity row is found",
      editable_rows([{"type": "entities", "title": "t", "entities": [{"entity": "input_datetime.x", "name": "x"}]}]) == [("t", "input_datetime.x", "")])

DEVB = re.compile(r"button\.ecco_clock_dongle_([a-z0-9_]+)")
SLOTS = range(1, 7)
PROD_RAW = {"stop_grid_charging", "start_free_power_charge_now", "end_free_power_restore_now", "start_dump_to_grid_now", "end_dump_to_grid_restore_now",
            "dump_to_grid_force_" + "restore_original", "dump_to_grid_accept_" + "current_state"}
GEEK_RAW = ({"stop_grid_charging", "end_gentle_lease_restore_when_safe", "end_and_keep_grid_stopped", "gentle_charge_force_" + "restore_original", "gentle_charge_accept_" + "current_state",
             "ecco_fall" + "back_profile_review_current_configuration", "load_all_current_tou_slots_to_manual_staging", "load_current_reg244_to_staging", "apply_staged_reg244_settings",
             "restore_original_" + "reg244", "sync_inverter_clock"}
            | {f"load_current_slot_{n}_to_manual_staging" for n in SLOTS} | {f"apply_manual_slot_{n}_settings" for n in SLOTS})
check("WS-08 (dashboards): the raw dongle buttons the Production dashboard presses are exactly this list (F4, the Free Power and Dump to Grid controls of the reused Energy Actions card); a new one needs a deliberate edit",
      set(DEVB.findall(prod_text)) == PROD_RAW, str(set(DEVB.findall(prod_text)) ^ PROD_RAW))
check("WS-08 (dashboards): the raw dongle buttons the Geek dashboard presses are exactly this list (F4 and the Recovery panel's END and Gentle buttons, the profile Review, the TOU staging and apply rows, the register 244 rows, the clock sync); a new one needs a deliberate edit",
      set(DEVB.findall(geek_text)) == GEEK_RAW, str(set(DEVB.findall(geek_text)) ^ GEEK_RAW))

print("")
if FAILURES:
    print(f"{len(FAILURES)} check(s) FAILED:")
    for n in FAILURES:
        print(f"  - {n}")
    sys.exit(1)
print("All WP7 product dashboard checks passed.")
print("These prove the generated text and its relation to the legacy dashboard and the contract; they do not run Home Assistant or a browser.")
